"""De drie lagen van de DSO-folder, samengevoegd voor één meetpunt.

Kan — de regelingen die op het meetpunt gelden, live uit het DSO.
Mag — de vergunningen op dit waterlichaam en bovenstrooms, live uit de Atlas.
Gebeurt — de gemeten waarden uit de verdichte WKP-set.

En daarna de vraag die de folder stelt: ligt het gemeten boven de norm, welke vergunningen
kunnen dan bijdragen? Het antwoord daarop is een bovengrens, geen vaststelling — zie
`toerekening.py`.
"""
from concurrent.futures import ThreadPoolExecutor

from leefomgevinglab.connectors import eprtr
from leefomgevinglab.usecases.gebruiksruimte import atlas_register, regels

from . import doelen as doelen_mod
from . import koppeling as kp_mod
from . import lozingsmodel
from . import duiding, metingen, proclaimer, stoffenkeuze, stroomgebied, toerekening

# Straal voor de KRW-opzoeking per vergunning: klein, want het gaat om het waterlichaam ván die
# ene coördinaat, niet om een omgeving. Los te zien van `straal_m` in `beeld()`, dat de Atlas
# afzoekt naar vergunningen in de buurt van het meetpunt.
_WATERLICHAAM_STRAAL_M = 250
# Afronding voor het ontdubbelen van vergunningcoördinaten vóór de opzoeking ("op een paar
# meter"): vergunningen die vrijwel dezelfde locatie delen, delen ook hun opzoeking.
_ONTDUBBEL_METER = 5.0

# Jaarafvoer per Maas-waterlichaam, m3/s. Keuze van dit lab: de KRW-service levert geen
# afvoergegevens. Orde van grootte van de Maas bij gemiddelde afvoer.
DEBIET_M3_S = {
    "NL91BOM": 230.0, "NL91GM": 240.0, "NL91ZM": 250.0, "NL91BM": 260.0,
    "NL94_5": 270.0, "NL94_6": 280.0, "NL94_1": 300.0, "NL94_11": 310.0,
}
STANDAARD_DEBIET = 250.0

# De Nederlandse naam waaronder `atlas_register` een vracht wegschrijft, per Aquo-code. Nodig om
# een gemelde vracht naast de vergunde te kunnen leggen zolang het register nog op naam sleutelt.
#
# **Terugval, geen tabel.** Sinds de verbreding van 4 december 2026 wordt deze afbeelding
# afgeleid uit de crosswalk die `beeld()` zelf opbouwt (`_nl_van_aquo()`); deze drie blijven
# staan voor het pad zonder parameterreferentie. Bleef het een tabel van drie, dan kon de
# **gemeld**-laag hoogstens drie stoffen naast de vergunde vracht leggen terwijl E-PRTR er
# twintig meldt — dezelfde fout als de meetset, één laag verder.
_NL_VAN_AQUO = {"Zn": "zink", "Ntot": "stikstof totaal", "PFOA": "perfluoroctaanzuur"}




# Welke hoedanigheden met een vergunde vracht te vergelijken zijn, staat sinds 4 december 2026
# in `lozingsmodel` — het is een eigenschap van de hoedanigheid en niet van deze pagina, en
# `lozingsmodel.hoedanigheid_leesbaar()` leidt eruit af of iets een fractie is. Hier alleen nog
# de naam waaronder de rest van dit lab hem kent.
HOEDANIGHEID_VERGELIJKBAAR = lozingsmodel.HOEDANIGHEID_VERGELIJKBAAR


def meetpunten(pad: str) -> list[dict]:
    """De beschikbare meetpunten, stroomafwaarts gesorteerd."""
    set_ = metingen.laad(pad)
    volgorde = {c: i for i, (c, _n) in enumerate(toerekening.STROOMVOLGORDE)}
    punten = metingen.punten(set_, waterlichamen=list(volgorde))
    namen = dict(toerekening.STROOMVOLGORDE)
    for p in punten:
        p["waterlichaam_naam"] = namen.get(p.get("waterlichaam"), "")
    punten.sort(key=lambda p: (volgorde.get(p.get("waterlichaam"), 99), p["code"]))
    return punten


def _atlas_standaard(x: float, y: float, straal_m: int):
    from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
    from leefomgevinglab.geluidsmeter.config import load_config
    cfg = load_config().get("leefomgevinglab", {})
    at = cfg.get("smwk_atlas", {})
    c = SmwkAtlasConnector(cache_dir=cfg.get("cache_dir", "/tmp/llab_cache"),
                           cache_ttl=at.get("cache_ttl_s", 86400),
                           base_url=at.get("base_url") or None)
    return c.vergunningen_bij_punt(x, y, straal_m=straal_m)


def _vergunning_coordinaat(post: dict) -> tuple[float, float] | None:
    """De coördinaat van één vergunning: het eerste voorschrift met een bruikbare `rd`.

    `SmwkAtlasConnector.vergunningen_bij_punt()` vraagt zelf `returnGeometry: "false"` op de
    vestiging, dus op het register is géén geometrie meer te vinden. De enige coördinaat die
    overblijft staat op de voorschriften (`meetpunt_X/Y_Coordinaat`), vandaar dat dit op de
    **ruwe** Atlas-post moet werken, vóór `atlas_register.naar_register()` de voorschriften
    weggooit.
    """
    for v in post.get("voorschriften") or []:
        rd = v.get("rd") or [None, None]
        x, y = (list(rd) + [None, None])[:2]
        if x is None or y is None:
            continue
        try:
            return float(x), float(y)
        except (TypeError, ValueError):
            continue
    return None


def _waterlichaam_opzoeken(x: float, y: float, haal=None) -> str | None:
    """Het owl_id van het KRW-waterlichaam op dit punt, via het bestaande, geteste ketenpad."""
    from leefomgevinglab.usecases.lozing_keten.bronnen import contextset
    return contextset(x, y, straal_m=_WATERLICHAAM_STRAAL_M, live=True, haal=haal).get("owl_id")


def _waterlichaam_per_vergunning(posten_ruw: list[dict], live: bool, haal=None,
                                  _haal_waterlichaam=None) -> tuple[dict, dict]:
    """Het KRW-waterlichaam van elke vergunning, uit haar eigen coördinaat.

    Levert (per_sleutel, redenen): per_sleutel mapt de sleutel uit `toerekening.sleutel_post`
    naar een owl_id, redenen mapt diezelfde sleutel naar een leesbare reden waarom er géén
    waterlichaam gevonden is. Zonder waterlichaam kan niet bepaald worden of een lozing
    bovenstrooms ligt, en dan hoort zij — met reden — buiten de toerekening te blijven: een
    mislukte of lege opzoeking is nooit een reden om te gokken, en nooit een reden om de post
    stilzwijgend weg te laten.

    `_haal_waterlichaam(x, y) -> str | None` is het injectiepunt voor tests: standaard wordt
    `lozing_keten.bronnen.contextset()` bevraagd, maar tests kunnen dit vervangen zonder zelf
    WFS-antwoorden te hoeven bouwen.
    """
    opzoeken = _haal_waterlichaam or (lambda x, y: _waterlichaam_opzoeken(x, y, haal))

    per_sleutel: dict[str, str] = {}
    redenen: dict[str, str] = {}

    if not live:
        for i, post in enumerate(posten_ruw):
            redenen[toerekening.sleutel_post(post, i)] = "niet opgezocht (live staat uit)"
        return per_sleutel, redenen

    coord_per_sleutel: dict[str, tuple[float, float]] = {}
    for i, post in enumerate(posten_ruw):
        sleutel = toerekening.sleutel_post(post, i)
        coord = _vergunning_coordinaat(post)
        if coord is None:
            redenen[sleutel] = "geen coördinaat in de bron"
        else:
            coord_per_sleutel[sleutel] = coord

    # Ontdubbelen op coördinaat vóór de opzoeking: meerdere vergunningen delen vaak eenzelfde
    # locatie, en elke opzoeking is een losse WFS-aanroep.
    def _rond(c: tuple[float, float]) -> tuple[float, float]:
        return (round(c[0] / _ONTDUBBEL_METER) * _ONTDUBBEL_METER,
                round(c[1] / _ONTDUBBEL_METER) * _ONTDUBBEL_METER)

    sleutels_per_punt: dict[tuple[float, float], list[str]] = {}
    for sleutel, coord in coord_per_sleutel.items():
        sleutels_per_punt.setdefault(_rond(coord), []).append(sleutel)

    def _per_punt(item: tuple[tuple[float, float], list[str]]):
        punt, sleutels = item
        x, y = coord_per_sleutel[sleutels[0]]
        try:
            owl_id = opzoeken(x, y)
        except Exception:                          # noqa: BLE001 — een storing is geen gok
            owl_id = None
        return sleutels, owl_id

    with ThreadPoolExecutor(max_workers=8) as pool:
        resultaten = list(pool.map(_per_punt, sleutels_per_punt.items()))

    for sleutels, owl_id in resultaten:
        for sleutel in sleutels:
            if owl_id:
                per_sleutel[sleutel] = owl_id
            else:
                redenen[sleutel] = "geen waterlichaam gevonden bij deze coördinaat"

    return per_sleutel, redenen


# Uitsluitingen die vanzelf spreken zodra je het lengteprofiel ziet, en die dus niet thuishoren
# in de lijst met uitsluitingen-met-reden. Zonder dit onderscheid zou die lijst bij het meest
# bovenstroomse meetpunt bijna het hele register bevatten, met zestig keer dezelfde zin — ruis
# waarin de paar uitsluitingen die er wél toe doen onvindbaar worden.
_VANZELFSPREKEND = "ligt benedenstrooms van dit meetpunt"


def _filter_op_stroomgebied(per_sleutel: dict[str, str], redenen: dict[str, str],
                            wl_meetpunt: str | None,
                            register_wl: dict) -> tuple[dict, dict, dict]:
    """Vergunningen die niet kunnen bijdragen eruit, mét reden — en geteld.

    Dit verving de zoekstraal als inhoudelijk filter. De straal in `beeld()` bepaalt sindsdien
    alleen nog wát er bij de Atlas wordt opgehaald; of een lozing kán bijdragen is een vraag over
    het stroomgebied, en die wordt hier gesteld.

    Levert (houden, redenen, telling). De redenen zijn verschillend van elkaar en worden
    uitdrukkelijk niet op één hoop gegooid: benedenstrooms, wél in dit stroomgebied maar niet te
    plaatsen, of buiten dit stroomgebied. Alleen de eerste blijft uit `redenen` — die is bij een
    bovenstrooms meetpunt het normale geval en staat al in het lengteprofiel. De telling houdt
    alle vier de categorieën bij, zodat de pagina kan zeggen hoeveel er zijn zonder ze op te
    sommen.
    """
    district_meetpunt = stroomgebied.district_van(register_wl, wl_meetpunt)
    houden, uit = {}, dict(redenen)
    telling = {"meegerekend": 0, "benedenstrooms": 0, "zonder_positie": 0,
               "buiten_stroomgebied": 0, "zonder_waterlichaam": len(redenen)}
    for sleutel, owl in per_sleutel.items():
        hoort_erbij = (stroomgebied.in_district(register_wl, owl, district_meetpunt)
                       if district_meetpunt else None)
        reden = toerekening.reden_niet_bovenstrooms(owl, wl_meetpunt, hoort_erbij)
        if reden is None:
            houden[sleutel] = owl
            telling["meegerekend"] += 1
        elif reden == _VANZELFSPREKEND:
            telling["benedenstrooms"] += 1
        else:
            uit[sleutel] = reden
            telling["buiten_stroomgebied" if hoort_erbij is False else "zonder_positie"] += 1
    return houden, uit, telling


def _buiten_toerekening(register: list[dict], redenen: dict[str, str]) -> list[dict]:
    """De posten zonder bekend waterlichaam, met hun reden — nooit stilzwijgend verdwenen."""
    uit = []
    for i, post in enumerate(register):
        reden = redenen.get(toerekening.sleutel_post(post, i))
        if reden:
            uit.append({"naam": post.get("naam"), "kenmerk": post.get("kenmerk"), "reden": reden})
    return uit


def stroomprofiel(register: list[dict], wl_per_vergunning: dict[str, str],
                  redenen: dict[str, str], wl_meetpunt: str | None) -> dict:
    """De Maas als reeks waterlichamen, met de vergunningen in de band waar zij liggen.

    De band is de eenheid waarop het toerekeningsmodel rekent, en daarom ook de eenheid van deze
    verbeelding: binnen een waterlichaam kent het model geen posities, dus de plaat mag die ook
    niet suggereren. Dat is geen vereenvoudiging maar de waarheid over wat wij weten — waar een
    lozing precies binnen een waterlichaam zit, zou een stromingsmodel vergen.

    Bovenstrooms staat vóór het meetpunt in de lijst, benedenstrooms erna; `bovenstrooms` zegt per
    band of de vergunningen erin meegerekend zijn. Let op dat de band van het meetpunt zelf
    bovenstrooms heet: een lozing op hetzelfde waterlichaam telt mee, ook als zij daarbinnen
    stroomafwaarts ligt (zie `toerekening.is_bovenstrooms`).

    Vergunningen zonder vindbaar waterlichaam horen in geen enkele band en komen apart terug, met
    hun reden: wie ze zou weglaten, laat de lezer een plaat zien die volledig lijkt.
    """
    in_band: dict[str, list[dict]] = {code: [] for code, _n in toerekening.STROOMVOLGORDE}
    zonder: list[dict] = []
    for i, post in enumerate(register):
        sleutel = toerekening.sleutel_post(post, i)
        wl = wl_per_vergunning.get(sleutel)
        item = {"naam": post.get("naam"), "kenmerk": post.get("kenmerk"),
                "plaats": post.get("plaats"), "vrachten": post.get("vrachten") or {}}
        if wl and wl in in_band:
            item["toegerekend"] = bool(wl_meetpunt) and toerekening.is_bovenstrooms(wl, wl_meetpunt)
            in_band[wl].append(item)
        else:
            zonder.append({**item,
                           "reden": redenen.get(sleutel) or "waterlichaam valt buiten de Maas-reeks"})

    banden = []
    for code, naam in toerekening.STROOMVOLGORDE:
        banden.append({
            "code": code, "naam": naam,
            "meetpunt": code == wl_meetpunt,
            "bovenstrooms": bool(wl_meetpunt) and toerekening.is_bovenstrooms(code, wl_meetpunt),
            "vergunningen": in_band[code],
        })
    return {"banden": banden, "zonder_waterlichaam": zonder,
            "waterlichaam_meetpunt": wl_meetpunt}


def _meldingen_bij_register(posten_ruw: list[dict], register: list[dict], live: bool,
                            _haal=None, straal_m: int = 400,
                            nl_van_aquo: dict | None = None) -> dict:
    """Per vergunning de gemelde emissies, met de kwaliteit van de koppeling erbij.

    Twee dingen die hier bewust zo staan. De bevraging gaat op álle media en pas `gemeld_per_stof`
    filtert op water: anders is "deze inrichting meldt niets naar water" niet te onderscheiden van
    "hier staat geen inrichting", en dat zijn verschillende uitspraken. En de zoekstraal is krap —
    met 1500 m kreeg Sappi de zinkmelding van een naburig recyclingbedrijf toegewezen.
    """
    if not live:
        return {"status": "overgeslagen", "bron": eprtr.BRON, "posten": [], "telling": {}}
    nl_van = _NL_VAN_AQUO if nl_van_aquo is None else nl_van_aquo
    haal = _haal or _meldingen_standaard
    uit, telling = [], {"gekoppeld": 0, "niets_in_de_buurt": 0, "naam_wijkt_af": 0,
                        "zonder_watermelding": 0}
    try:
        for i, post in enumerate(register):
            ruw = next((p for p in posten_ruw if p.get("naam") == post.get("naam")), None)
            rd = next((v.get("rd") for v in ((ruw or {}).get("voorschriften") or [])
                       if v.get("rd")), None)
            if rd is None:
                continue
            k = kp_mod.koppel(post.get("naam") or "", rd, haal(rd[0], rd[1], straal_m))
            stoffen = kp_mod.gemeld_per_stof(k)
            if not k.get("gekoppeld"):
                telling[k.get("soort", "").replace(" ", "_") or "onbekend"] = telling.get(
                    k.get("soort", "").replace(" ", "_") or "onbekend", 0) + 1
            elif not stoffen:
                telling["zonder_watermelding"] += 1
            else:
                telling["gekoppeld"] += 1
            uit.append({"sleutel": toerekening.sleutel_post(post, i),
                        "naam": post.get("naam"), "koppeling": k, "stoffen": stoffen,
                        "benutting": {
                            stof: kp_mod.benutting((post.get("vrachten") or {}).get(naam_nl), g["kg_jaar"])
                            for stof, g in stoffen.items()
                            for naam_nl in [nl_van.get(stof)] if naam_nl}})
    except Exception as exc:                 # noqa: BLE001 — bron mag wegvallen
        return {"status": "onbereikbaar", "fout": type(exc).__name__,
                "bron": eprtr.BRON, "posten": [], "telling": {}}
    return {"status": "ok", "bron": eprtr.BRON, "straal_m": straal_m,
            "posten": uit, "telling": telling}


def _meldingen_standaard(x: float, y: float, straal_m: int):
    from leefomgevinglab.geluidsmeter.config import load_config
    cfg = load_config().get("leefomgevinglab", {})
    c = eprtr.EprtrConnector(cache_dir=cfg.get("cache_dir", "/tmp/llab_cache"))
    return c.meldingen_bij_punt(x, y, straal_m=straal_m, alleen_water=False)


def beeld(code: str, pad: str, live: bool = True, straal_m: int = 250000,
          _haal_regels=None, _haal_atlas=None, _haal_waterlichaam=None,
          toestaan_zonder_meetpunt: bool = False, doelen_pad: str | None = None,
          parameters_pad: str | None = None, normen_pad: str | None = None,
          _haal_meldingen=None, meldingen: bool = True,
          waterlichamen_pad: str | None = None) -> dict:
    """Kan, mag en gebeurt op één meetpunt.

    `straal_m` bepaalt alleen nog wát er bij de Atlas wordt opgehaald, niet wat meetelt. Of een
    lozing kan bijdragen is een vraag over het stroomgebied, en die wordt beantwoord met het
    waterlichaamregister (`waterlichamen_pad`) — zie `stroomgebied.py`. Vandaar dat de straal nu
    ruim genoeg staat om het hele Maasdistrict in één greep te pakken, waar hij eerder op 50 km
    stond en bovenstroomse lozingen liet liggen.
    """
    set_ = metingen.laad(pad)
    if set_.get("beschikbaar"):
        punt = metingen.punt(set_, code)        # KeyError bij onbekende code
    elif toestaan_zonder_meetpunt:
        punt = {"code": code, "naam": "(geen meetset)", "rd": None,
                "waterlichaam": None, "stoffen": []}
    else:
        raise KeyError(code)

    x, y = (punt.get("rd") or [None, None])
    wl = punt.get("waterlichaam")
    register_wl = stroomgebied.laad(waterlichamen_pad)

    # Kan — de regels op het meetpunt
    if live and x is not None:
        # Eigen duidingstabel: de gedeelde tabel is voor een lozingsvoornemen geschreven, deze
        # pagina staat op een meetpunt in de rivier. Zie kmg/duiding.py.
        kan = duiding.duid_regelingen(regels.regels_op_locatie(
            x, y, rijkswater=True, live=True, _haal=_haal_regels, tabel=duiding.DUIDING_KMG))
    else:
        kan = {"live": False, "status": "overgeslagen", "regelingen": [],
               "bron": regels.BRON, "telling": {}}

    # De parameterreferentie staat hier en niet verderop, omdat de crosswalk eruit wordt
    # afgeleid en die vóór `naar_register()` nodig is. Stond hij later, dan rekende het register
    # nog met de illustratieve basis van vijf regels terwijl de meetset 105 stoffen draagt.
    ref = lozingsmodel.laad_parameters(parameters_pad) if parameters_pad else {
        "beschikbaar": False, "op_naam": {},
        "reden": "geen parameterreferentie meegegeven"}
    # De stoffen die naast een meting te leggen zijn, als vertaaltabel Atlas-naam -> canonieke
    # naam. Zonder referentie blijft de illustratieve basis over; dat is geen stille terugval
    # maar staat als `crosswalk_regels` in de telling en op de pagina.
    # Niet de illustratieve basis als startpunt: die draagt AOX, een parameter van
    # `/gebruiksruimte` waarvoor in de Maas geen norm en geen meting bestaat. Hem hier meenemen
    # zou hem als "gevolgd" laten meetellen in `buiten_crosswalk`, en dat is een getal dat dit
    # lab publiceert.
    gemeten_codes = stoffenkeuze.gemeten_codes(set_)
    cw = (stoffenkeuze.crosswalk(ref, gemeten_codes)
          if ref.get("beschikbaar") else dict(atlas_register.CROSSWALK))
    # De **gemeld**-laag sleutelt op Aquo-code en het register op naam; deze afbeelding verbindt
    # ze. Zonder referentie blijven de drie van vroeger over.
    nl_van_aquo = (stoffenkeuze.naam_per_code(ref, gemeten_codes)
                   if ref.get("beschikbaar") else dict(_NL_VAN_AQUO))

    # Mag — de vergunningen in de buurt, omgerekend naar vrachten
    if live and x is not None:
        try:
            posten = (_haal_atlas or _atlas_standaard)(x, y, straal_m)
            reg = atlas_register.naar_register(posten, crosswalk=cw)
            # Het informatiemodel naast het bestaande register: dezelfde voorschriften, maar
            # gecodificeerd, met de zekerheid per veld erbij. De vrachten op Aquo-code gaan mee op
            # de registerpost zodat `toerekening.bijdragen()` erop kan koppelen in plaats van op
            # de Nederlandse omschrijving.
            gedataficeerd = [lozingsmodel.dataficeer_post(p_, ref) for p_ in posten]
            model_per_sleutel = {toerekening.sleutel_post(g, i): g
                                 for i, g in enumerate(gedataficeerd)}
            for i, post in enumerate(reg["register"]):
                g = model_per_sleutel.get(toerekening.sleutel_post(post, i))
                if g is not None:
                    # Het **effectieve** debiet (jaarvolume / 8760) en niet de piek: een eis in
                    # m³/uur is een piekcapaciteit en niet het volume dat er een jaar door gaat.
                    # Zie `atlas_register.jaarvolume_m3()`.
                    post["vrachten_aquo"] = lozingsmodel.vrachten_op_code(
                        g, post.get("debiet_effectief_m3_per_uur")
                        or post.get("debiet_m3_per_uur"))
            wl_per_vergunning, redenen = _waterlichaam_per_vergunning(
                posten, live=True, _haal_waterlichaam=_haal_waterlichaam)
            # Het stroomgebied in plaats van de cirkel: wat niet kán bijdragen valt hier af, met
            # een reden die zegt wélke van de drie het is.
            wl_per_vergunning, redenen, telling_sg = _filter_op_stroomgebied(
                wl_per_vergunning, redenen, wl, register_wl)
            redenen_vergunning = redenen
            # Gemeld — wat de inrichting zelf rapporteert te lozen (E-PRTR). Als enige bron in
            # deze keten machinaal bevraagbaar. De koppeling is een heuristiek en draagt dat mee.
            gemeld = _meldingen_bij_register(
                posten, reg["register"], live=bool(meldingen), _haal=_haal_meldingen,
                nl_van_aquo=nl_van_aquo)
            mag = {"status": "ok", **reg,
                   "buiten_toerekening": _buiten_toerekening(reg["register"], redenen),
                   "gemeld": gemeld,
                   "informatiemodel": {
                       "referentie": bool(ref.get("beschikbaar")),
                       "reden": ref.get("reden"),
                       "telling": lozingsmodel.tel(
                           [v for g in gedataficeerd for v in g["voorschriften"]])}}
        except Exception as exc:                 # noqa: BLE001 — bron mag wegvallen
            mag = {"status": "onbereikbaar", "fout": type(exc).__name__,
                   "register": [], "telling": {}, "bron": {}, "echt": False,
                   "buiten_toerekening": []}
            wl_per_vergunning = {}
            redenen_vergunning = {}
            telling_sg = {}
    else:
        mag = {"status": "overgeslagen", "register": [], "telling": {},
               "bron": {}, "echt": False, "buiten_toerekening": []}
        telling_sg = {}
        wl_per_vergunning = {}
        redenen_vergunning = {}

    # Gebeurt — de metingen
    #
    # De hoedanigheid staat er in leesbare vorm bij; `metingen.laad()` zet die op elke reeks,
    # zodat /kmg, /maaskaart en /toezicht niet elk hun eigen vertaling maken.
    gebeurt = {"beschikbaar": bool(set_.get("beschikbaar")),
               "reden": set_.get("reden", ""), "meetjaar": set_.get("meetjaar"),
               "stoffen": punt.get("stoffen") or []}

    # De vraag: wie kan bijdragen? Alleen zinvol met een meting én vergunningen. Het
    # waterlichaam per vergunning komt uit haar eigen coördinaat (`wl_per_vergunning`
    # hierboven) — niet uit het waterlichaam van het meetpunt, anders is elke vergunning
    # binnen de zoekstraal per definitie "bovenstrooms".
    debiet = DEBIET_M3_S.get(wl, STANDAARD_DEBIET)
    doelenset = doelen_mod.laad(doelen_pad) if doelen_pad else {"beschikbaar": False,
                                                                "reden": "geen doelenpad meegegeven",
                                                                "waterlichamen": {}}
    normenset = doelen_mod.laad_normen(normen_pad) if normen_pad else {
        "beschikbaar": False, "normen": {}, "reden": "geen normenpad meegegeven"}
    vraag = []
    for stof in gebeurt["stoffen"]:
        naam = stof.get("naam")
        hoed = (stof.get("hoedanigheid") or "").strip()
        # De censurering hoort bij de **meting** en niet bij de toets: ook een stof zonder norm
        # kan een reeks hebben waarin geen enkele waarneming boven de rapportagegrens uitkwam,
        # en dan is het getal op de pagina de grens van het laboratorium. Zonder dit veld stond
        # "gemeten 0,0002 µg/l" bij stoffen die nooit zijn aangetroffen.
        meting = {"n": stof.get("n"),
                  "gecensureerd": stof.get("onder_rapportagegrens"),
                  "rapportagegrens": stof.get("rapportagegrens"),
                  "niet_aangetroffen": bool(stof.get("volledig_onder_rapportagegrens")),
                  "mediaan_is_rapportagegrens": bool(stof.get("mediaan_is_rapportagegrens")),
                  # De nauwkeurigheid van het getal zelf: het exacte verdelingsvrije interval op
                  # de mediaan, mét zijn wérkelijke dekking, en de autocorrelatie als maat voor
                  # hoe onafhankelijk de waarnemingen zijn. Dat laatste is geen detail: bij een
                  # positieve correlatie is het interval te smal.
                  "ci": stof.get("ci_mediaan"),
                  "autocorrelatie_lag1": stof.get("autocorrelatie_lag1")}
        basis = {"stof": stof.get("code"), "naam": naam,
                 "hoedanigheid": hoed, "hoedanigheid_naam": stof.get("hoedanigheid_naam") or "",
                 "hoedanigheid_uitleg": stof.get("hoedanigheid_uitleg")
                 or lozingsmodel.hoedanigheid_leesbaar(hoed, stof.get("hoedanigheid_naam")),
                 "meting": meting}
        if hoed not in HOEDANIGHEID_VERGELIJKBAAR:
            # Een vergunning begrenst de totale vracht van een stof. Een meting van een deel
            # daarvan — opgelost zink na filtratie bijvoorbeeld — is een andere grootheid, en de
            # vergunde vracht eraan toerekenen zou een bijdrage opleveren die groter is dan de
            # fractie zelf kan dragen. Dan rekenen we niet toe, en zeggen we waarom.
            vraag.append({**basis, "posten": [], "som_bovengrens": 0.0,
                          "restant": stof.get("mediaan") or 0.0,
                          "restant_label": "niet toe te rekenen",
                          "eenheid": stof.get("eenheid") or "mg/l",
                          "toerekenbaar": False,
                          "reden": (
                              f"de meting betreft "
                              f"{lozingsmodel.hoedanigheid_leesbaar(hoed, stof.get('hoedanigheid_naam'))['label']} "
                              f"(Aquo-hoedanigheid {hoed}), terwijl een vergunning de totale "
                              f"vracht begrenst; die twee zijn niet met elkaar te vergelijken"),
                          "voorbehoud": toerekening.VOORBEHOUD,
                          "doel": doelen_mod.toets(doelenset, wl, stof, normenset, code)})
            continue
        d = toerekening.bijdragen(stof.get("mediaan") or 0.0, naam,
                                  mag.get("register") or [], wl or "", wl_per_vergunning, debiet,
                                  eenheid=stof.get("eenheid") or "mg/l",
                                  parameter_code=stof.get("code"))
        vraag.append({**basis, "toerekenbaar": True, "reden": None, **d,
                      "doel": doelen_mod.toets(doelenset, wl, stof, normenset, code)})

    # Hoeveel van de meetset daadwerkelijk in deze keuzelijst staat (zie meetpunten()) — de
    # proclaimer mag niet een hoger aantal beweren dan wat er na filtering overblijft.
    in_beeld = len(metingen.punten(
        set_, waterlichamen=[c for c, _n in toerekening.STROOMVOLGORDE])
    ) if set_.get("beschikbaar") else 0

    return {
        "meetpunt": {**punt,
                     "waterlichaam_naam": dict(toerekening.STROOMVOLGORDE).get(wl, "")},
        "kan": kan,
        "mag": mag,
        "stroomprofiel": stroomprofiel(mag.get("register") or [], wl_per_vergunning,
                                       redenen_vergunning, wl),
        "gebeurt": gebeurt,
        # Waarop de afbakening berust. Stond er niet toen de zoekstraal die afbakening wás; nu
        # het district dat doet, hoort de pagina te kunnen zeggen welk district, hoe groot het is
        # en hoeveel daarvan dit lab kan plaatsen.
        "stroomgebied": {
            "register": bool(register_wl.get("beschikbaar")),
            "reden": register_wl.get("reden"),
            "district": stroomgebied.district_van(register_wl, wl),
            "waterlichamen_in_district": len(stroomgebied.codes_in_district(
                register_wl, stroomgebied.district_van(register_wl, wl) or "")),
            "geplaatst": len(toerekening.STROOMVOLGORDE),
            "zonder_positie": [{"code": c, "reden": r}
                               for c, r in sorted(toerekening.ZONDER_POSITIE.items())],
            "straal_m": straal_m,
            "opgehaald_op": register_wl.get("opgehaald_op"),
            "telling": telling_sg,
        },
        "bijdragen": vraag,
        "proclaimer": proclaimer.bouw(set_, mag, regels.BRON,
                                      doelen_beschikbaar=bool(doelenset.get("beschikbaar")
                                                              or normenset.get("beschikbaar")),
                                      punten_in_beeld=in_beeld,
                                      normen_beschikbaar=bool(normenset.get("beschikbaar"))),
    }
