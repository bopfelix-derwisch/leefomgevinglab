"""Atlas-voorschriften omzetten naar registerposten met een vracht in kg/jaar.

De rekensom in `ruimte.py` wil per vergunning weten hoeveel kilo per jaar er van een stof in
het water gaat. De Atlas geeft `Waarde` + `Eenheid` in 21 verschillende eenheden. Drie lagen,
in volgorde:

  1. de eenheid is al een vracht (kg/jaar, ton/jaar, kg/dag, kg/week) — direct omrekenen;
  2. de eenheid is een concentratie (mg/l, µg/l) — vracht = concentratie × debiet, mits bij
     hetzelfde kenmerk een bruikbaar Debiet-voorschrift staat. Dat is zo bij 28 van de 69
     posten (posten ná ontdubbeling, niet de 72 ruwe features uit de bron). Een Debiet-voorschrift in een eenheid die dit lab niet kent (bijvoorbeeld
     "kubieke meter per schoonmaakactie") is géén ontbrekend debiet — dat krijgt een eigen
     reden, niet 'geen debiet-voorschrift';
  3. anders — de vergunning wordt wél getoond, maar zonder vracht en mét een reden.

Die derde categorie is geen tekortkoming om weg te poetsen. Van een vergunning waarin alleen
een concentratie-eis staat en geen debiet, valt de vracht niet te bepalen — en dus valt hij
ook niet op te tellen. Precies het soort bevinding dat /wfs-kwaliteit voor het REV doet.

Eén stof heeft vaak méér dan één regel in de brontabel: 196 van de 368 combinaties kenmerk +
parameter dragen meer dan één waarde, soms met dooreenlopende eenheden (concentratie én vracht
voor dezelfde stof), soms met letterlijk gedupliceerde rijen. Sommeren zou dat allemaal als
losse, optelbare eisen behandelen — en dat is het niet: het zijn *alternatieve* grenswaarden
voor dezelfde vergunning (bijvoorbeeld voor verschillende bedrijfssituaties of lozingspunten).
Daarom wordt hier eerst ontdubbeld (een identieke rij — zelfde parameter, waarde én eenheid —
telt maar één keer) en wordt per stof niet gesommeerd maar het **maximum** genomen over alle
afleidbare kandidaat-vrachten, met steeds het hoogste bij de vergunning gevonden debiet voor de
concentratie-kandidaten. "Hoeveel staat hier al vergund" is een bovengrensvraag: de vergunning
staat toe wat de ruimste van haar eigen grenswaarden toestaat, niet de som van alle grenswaarden
die ooit voor die stof zijn opgeschreven. Waar dat maximum uit meerdere, onderling verschillende
grenswaarden komt, blijft dat zichtbaar via `meerdere_grenswaarden` — op de post en in de
telling — in plaats van stilzwijgend te worden gladgestreken.
"""
from datetime import date

from .. import voorschrift_geldigheid as geldigheid
from .gebied import vracht_kg_jaar

# De labparameters waar de rekensom mee werkt; alles daarbuiten telt niet mee in de som.
#
# **Dit is de basis, niet de hele tabel.** Zij dekt de vier illustratieve parameters van
# `/gebruiksruimte` — dat is een verzonnen register op de IJssel met eigen normen, en AOX hoort
# daar wél bij terwijl de Maas-keten hem niet kan volgen (geen KRW-norm, geen meting). Voor het
# échte Maasregister geeft `kmg/service.beeld()` een bréde crosswalk mee, afgeleid uit de
# Aquo-domeintabel met de regel in `kmg/stoffenkeuze.py`. Vandaar dat `naar_register()` er een
# parameter voor heeft in plaats van deze constante te lezen: één getypte tabel voor twee
# registers met een verschillende scope wordt onvermijdelijk voor één van de twee onwaar.
CROSSWALK = {
    "stikstof totaal": "stikstof totaal",
    "zink": "zink",
    "aox": "AOX",
    "som extraheerbare organische halogeenverbindingen": "AOX",
    "extraheerbaar organisch chloor": "AOX",
}

CROSSWALK_BEVINDING = (
    "PFOA komt in de Atlas niet voor als vergunde parameter. De opgenomen vergunningen dateren "
    "deels van vóór de aandacht voor deze stofgroep — kenmerken als DLB2006/8811 en "
    "DLB2007/10829 — terwijl PFOA juist de stof is waar de norm al overschreden wordt. "
    "Een register dat de ZZS niet kent, kan er ook niet op sturen."
)

# Eenheid → (factor naar kilogram per jaar, de periode waarover de eis geldt). De periode is
# niet decoratie: twee vrachteisen over een verschíllende periode zijn gelijktijdige grenzen en
# geen alternatieven. Zie het samenvoegen in `_post`.
_VRACHT = {
    "kilogram per jaar": (1.0, "jaar"),
    "ton per jaar": (1000.0, "jaar"),
    "kilogram per week": (52.0, "week"),
    "kilogram per dag": (365.0, "dag"),
}

# Eenheid → factor naar milligram per liter.
_CONCENTRATIE = {
    "milligram per liter": 1.0,
    "microgram per liter": 0.001,
}

# Eenheid → (factor naar kubieke meter per uur, de periode waarover de eis geldt). "kubieke met
# per etmaal" is een tikfout in de bron; hij staat er echt zo in, dus hij wordt hier ook zo
# herkend.
#
# **De periode is er op 4 december 2026 bij gekomen en zij is wezenlijk.** Een eis in m³/uur is
# een piekcapaciteit; een eis in m³/jaar is het jaarvolume. Beide naar m³/uur omrekenen en dan
# het maximum nemen — wat dit lab deed — levert bij het Ministerie van Defensie
# (`LB1994/11341`) een jaarvolume van 1825 m³ waar de vergunning 120 m³ toestaat: **15,2× te
# hoog**. Vijf vergunningen dragen debieteisen over meerdere perioden die een gepubliceerde
# vracht raken, waaronder Nutricia en Sitech, die beide de kernbevinding voeden.
_DEBIET_PERIODE = {
    "kubieke meter per uur": (1.0, "uur"),
    "kubieke meter per seconde": (3600.0, "uur"),
    "kubieke meter per dag": (1 / 24, "dag"),
    "kubieke met per etmaal": (1 / 24, "dag"),
    "kubieke meter per etmaal": (1 / 24, "dag"),
    "kubieke meter per week": (1 / 168, "week"),
    "kubieke meter per jaar": (1 / 8760, "jaar"),
}

#: Behouden onder de oude naam: `_debiet_m3_per_uur()` leest hem nog als eenheid → factor, en
#: dat getal is de **piekcapaciteit**, die de pagina ook hoort te tonen. De periode staat in
#: `_DEBIET_PERIODE` en wordt gebruikt door `jaarvolume_m3()`.
_DEBIET = {eenheid: factor for eenheid, (factor, _p) in _DEBIET_PERIODE.items()}


def _norm(s) -> str:
    return (s or "").strip().lower()


def _dedupe(voorschriften: list[dict]) -> list[dict]:
    """Een identieke regel (zelfde parameter, waarde én eenheid) telt als één voorschrift.

    De brontabel bevat letterlijke duplicaatrijen — dezelfde eis, tweemaal opgeslagen. Zonder
    ontdubbelen telt zo'n rij dubbel mee in de kandidaat-vrachten hieronder.
    """
    gezien, uniek = set(), []
    for v in voorschriften:
        sleutel = (_norm(v.get("parameter")), v.get("waarde"), _norm(v.get("eenheid")))
        if sleutel in gezien:
            continue
        gezien.add(sleutel)
        uniek.append(v)
    return uniek


def _debiet_m3_per_uur(voorschriften: list[dict]) -> float | None:
    """Het hoogste bruikbare debiet-voorschrift bij deze vergunning, in m³/uur.

    Eén vergunning draagt vaak meerdere Debiet-regels (andere bedrijfssituaties, andere
    lozingspunten). Voor de vracht is het hoogste bepalend: dat is de bovengrens die de
    vergunning toestaat.
    """
    waarden = []
    for v in voorschriften:
        if _norm(v.get("parameter")) == "debiet" and v.get("waarde") is not None:
            factor = _DEBIET.get(_norm(v.get("eenheid")))
            if factor:
                waarden.append(float(v["waarde"]) * factor)
    return max(waarden) if waarden else None


def jaarvolume_m3(voorschriften: list[dict]) -> dict:
    """Het **bindende jaarvolume** van deze vergunning, in m³ per jaar.

    `_debiet_m3_per_uur()` hierboven geeft de hóógste debieteis — de piekcapaciteit, en dat is
    een legitiem getal dat de pagina ook toont. Maar voor het omrekenen van een concentratie-eis
    naar een jaarvracht is de piek het verkeerde getal: alle debieteisen moeten **gelijktijdig**
    gehaald worden, dus het jaarvolume is het **minimum** van hun jaarequivalenten.

    Dezelfde regel als bij de vrachteisen in `_post()`, één laag lager toegepast. Zonder haar
    rekende dit lab bij het Ministerie van Defensie met 1825 m³/jaar waar de vergunning 120 m³
    toestaat (factor 15,2), en bij Bavaria met 1.752.000 waar 800.000 vergund is (factor 2,2).

    Levert ook `grondslag` — de periode van de eis die bindt — zodat op de pagina te zien is
    waaróp het volume rust, en `kandidaten` met alle jaarequivalenten erin.
    """
    kandidaten: dict[str, float] = {}
    for v in voorschriften:
        if _norm(v.get("parameter")) != "debiet" or v.get("waarde") is None:
            continue
        pp = _DEBIET_PERIODE.get(_norm(v.get("eenheid")))
        if not pp:
            continue
        factor, periode = pp
        jaar = float(v["waarde"]) * factor * 8760.0
        # Binnen één periode zijn twee eisen alternatieven (ander lozingspunt, andere
        # bedrijfssituatie); daar bindt de ruimste.
        kandidaten[periode] = max(kandidaten.get(periode, 0.0), jaar)
    if not kandidaten:
        return {"m3_jaar": None, "grondslag": None, "kandidaten": {}}
    grondslag = min(kandidaten, key=lambda pp: kandidaten[pp])
    return {"m3_jaar": kandidaten[grondslag], "grondslag": f"eis per {grondslag}",
            "kandidaten": {f"per {k}": round(v, 2) for k, v in sorted(
                kandidaten.items(), key=lambda kv: kv[1])}}


def _debiet_onherkende_eenheden(voorschriften: list[dict]) -> list[str]:
    """De originele eenheden van Debiet-voorschriften die er wél zijn, maar niet worden herkend.

    Onderscheidt 'geen debiet-voorschrift' van 'een debiet-voorschrift met een eenheid die dit
    lab niet kent' (bijvoorbeeld "kubieke meter per schoonmaakactie", zo aangetroffen bij
    RWS-2016/22336). Dat laatste is geen ontbrekend debiet — er ís een grens gesteld, hij is
    alleen niet om te rekenen — en verdient dus een andere reden dan 'geen debiet-voorschrift'.

    Een lege eenheid (None of "") gaat er hier al uit: die is inhoudelijk hetzelfde als 'geen
    bruikbaar debiet' en zou `sorted()` verderop laten klappen op een None-versus-str-vergelijking
    zodra ook maar één andere, wél gevulde onherkende eenheid meekomt. Het resultaat is al
    gesorteerd en ontdubbeld, zodat de aanroeper het zo in de meldingstekst kan zetten.
    """
    return sorted({v.get("eenheid") for v in voorschriften
                   if _norm(v.get("parameter")) == "debiet" and v.get("waarde") is not None
                   and _DEBIET.get(_norm(v.get("eenheid"))) is None and v.get("eenheid")})


def _post(post: dict, telling: dict, peildatum: date | None = None,
          crosswalk: dict | None = None) -> dict:
    """Eén registerpost met haar vracht per stof, op peildatum `peildatum` (standaard vandaag).

    **Voorschriften die op die datum niet gelden tellen niet mee** — niet in de vracht en niet
    in het debiet. Tot 2026-11-29 deed dit lab dat wel, omdat de connector de geldigheidsvelden
    niet opvroeg; zie `voorschrift_geldigheid`. Het effect is niet alleen dat verlopen eisen
    wegvallen, maar vooral dat een stof met een aanscherping in de tijd nog één geldende
    grenswaarde overhoudt in plaats van een reeks waaruit het maximum werd genomen.
    """
    peil = peildatum or date.today()
    cw = CROSSWALK if crosswalk is None else crosswalk
    alle = _dedupe(post.get("voorschriften") or [])
    voors, buiten = geldigheid.splits(alle, peil)
    for v in buiten:
        st = geldigheid.status(v, peil)
        telling[f"niet_geldig_{st}"] = telling.get(f"niet_geldig_{st}", 0) + 1
    # Twee debietgetallen, en ze betekenen iets anders. `debiet` is de **piekcapaciteit** (de
    # hoogste eis) en hoort op de pagina. `jv["m3_jaar"]` is het **bindende jaarvolume** (het
    # minimum over de perioden) en is het enige juiste getal om een concentratie-eis mee naar
    # een jaarvracht om te rekenen -- zie `jaarvolume_m3()`.
    debiet = _debiet_m3_per_uur(voors)
    jv = jaarvolume_m3(voors)
    debiet_eff = (jv["m3_jaar"] / 8760.0) if jv["m3_jaar"] else None
    debiet_onherkend = _debiet_onherkende_eenheden(voors) if debiet_eff is None else []
    # Twee emmers per stof, want een expliciete vrachteis en een concentratie-eis worden niet
    # tegen elkaar afgewogen maar geordend — zie de toelichting bij het samenvoegen hieronder.
    kandidaten: dict[str, dict[str, list[float]]] = {}
    onbepaald = []

    for v in voors:
        parameter, waarde, eenheid = v.get("parameter"), v.get("waarde"), _norm(v.get("eenheid"))
        if _norm(parameter) == "debiet":
            continue

        # Eerst de crosswalk: een parameter die dit lab niet volgt telt niet mee, ook niet als
        # 'onbepaald' — die emmer is een bevinding over de vrácht van gevolgde parameters, geen
        # verzamelbak voor alles wat geen kg/jaar heeft (een zuurgraad bijvoorbeeld nooit).
        lab = cw.get(_norm(parameter))
        if lab is None:
            telling["buiten_crosswalk"] += 1
            continue
        if waarde is None:
            onbepaald.append({"parameter": lab, "eenheid": v.get("eenheid"),
                              "reden": "geen waarde in de vergunning"})
            telling["onbepaald"] += 1
            continue

        if eenheid in _VRACHT:
            naar_jaar, periode = _VRACHT[eenheid]
            kandidaten.setdefault(lab, {}).setdefault(
                ("vracht", periode), []).append(float(waarde) * naar_jaar)
            telling["vracht_direct"] += 1
        elif eenheid in _CONCENTRATIE:
            if debiet_eff is None:
                if debiet_onherkend:
                    eenheden = ", ".join(debiet_onherkend)
                    reden = (f"debiet-voorschrift aanwezig maar in een niet-herkende eenheid "
                              f"('{eenheden}'); zonder een bruikbaar debiet is de vracht niet "
                              "te bepalen")
                else:
                    reden = ("concentratie-eis zonder debiet-voorschrift; zonder debiet is de "
                              "vracht niet te bepalen")
                onbepaald.append({"parameter": lab, "eenheid": v.get("eenheid"), "reden": reden})
                telling["onbepaald"] += 1
                continue
            mg_l = float(waarde) * _CONCENTRATIE[eenheid]
            kandidaten.setdefault(lab, {}).setdefault(
                ("concentratie", "monster"), []).append(vracht_kg_jaar(debiet_eff, mg_l))
            telling["vracht_uit_concentratie"] += 1
        else:
            onbepaald.append({"parameter": lab, "eenheid": v.get("eenheid"),
                              "reden": f"eenheid '{v.get('eenheid')}' is geen vracht en geen "
                                       "concentratie"})
            telling["onbepaald"] += 1

    # Per stof niet sommeren maar het maximum van de kandidaten: de bovengrens die de vergunning
    # zelf toestaat, niet de som van al haar (soms onderling verschillende) grenswaarden.
    #
    # **Maar het maximum alleen binnen één soort eis.** Een vergunning stelt vaak meer grenzen
    # voor dezelfde stof, en die vallen in twee soorten. Zelfde dimensie én zelfde periode, twee
    # waarden: dat zijn alternatieven voor verschillende bedrijfssituaties of lozingspunten, en
    # daar is de ruimste bindend (maximum). Een andere dimensie of een andere periode: dan
    # moeten ze álle twee gehaald worden en is de strakste bindend (minimum).
    #
    # Dat onderscheid ontbrak, en de kosten bleken pas bij 105 stoffen: Sitech mag 3,3 kg kwik
    # per jaar terwijl 0,7 µg/l bij 5834 m³/u op 35,8 kg uitkomt, en voor vanadium staat 750
    # kg/jaar naast 45 kg/week (2340) en 59,4 µg/l (3036). Zie `kmg/lozingsmodel.vrachten_op_code`.
    vrachten, meerdere_grenswaarden, ruimere = {}, [], {}
    for lab, emmers in kandidaten.items():
        ruimste = {soort: max(w) for soort, w in emmers.items()}
        soort_gekozen = min(ruimste, key=lambda s: ruimste[s])
        vrachten[lab] = ruimste[soort_gekozen]
        if len(emmers[soort_gekozen]) > 1:
            meerdere_grenswaarden.append(lab)
        anders = {s: v for s, v in ruimste.items() if s != soort_gekozen}
        if anders:
            ruimere[lab] = {f"{s[0]} per {s[1]}": v for s, v in sorted(
                anders.items(), key=lambda kv: -kv[1])}
    meerdere_grenswaarden.sort()
    telling["meerdere_grenswaarden"] += len(meerdere_grenswaarden)
    telling["ruimere_eis_genegeerd"] = telling.get("ruimere_eis_genegeerd", 0) + len(ruimere)

    return {"naam": post.get("naam"), "plaats": post.get("plaats"),
            "kenmerk": post.get("kenmerk"), "locatiecode": post.get("locatiecode"),
            "besluitdatum": post.get("besluitdatum"),
            "locatie": post.get("locatie"), "url": post.get("url"),
            "debiet_m3_per_uur": debiet,
            # Het bindende jaarvolume en waaróp het rust, naast de piek. Zonder dit onderscheid
            # rekende dit lab bij vijf vergunningen met een piekdebiet alsof dat het hele jaar
            # liep -- bij het Ministerie van Defensie een factor 15,2.
            "jaarvolume_m3": jv["m3_jaar"],
            "jaarvolume_grondslag": jv["grondslag"],
            "jaarvolume_kandidaten": jv["kandidaten"],
            "debiet_effectief_m3_per_uur": debiet_eff,
            "vrachten": vrachten,
            # Wat de andere, ruimere eisen zouden hebben opgeleverd. Staat erbij zodat de keuze
            # na te rekenen is in plaats van te geloven.
            "ruimere_eisen": ruimere,
            "meerdere_grenswaarden": meerdere_grenswaarden, "onbepaald": onbepaald,
            # Wat er op de peildatum buiten viel, met de reden erbij: een verlopen eis die
            # stilzwijgend verdwijnt is net zo misleidend als een verlopen eis die meetelt.
            "peildatum": peil.isoformat(),
            # **Alle** voorschriften verlopen is iets anders dan geen vracht. Solvay
            # (RWS-2015/27865, 57 regels tot 2025-06-01) en Johnson Matthey (RWS-2015/10061,
            # 51 regels tot 2025-03-01) staan nog in het register maar dragen geen enkele
            # geldende eis meer. Hun vracht als 0 presenteren leest als "hier mag niets",
            # terwijl het "dit register weet het niet meer" is -- of het bedrijf vandaag onder
            # een vernieuwde vergunning loost, is hieruit niet op te maken.
            "volledig_verlopen": bool(alle) and not voors
            and all(geldigheid.status(v, peil) == geldigheid.VERLOPEN for v in alle),
            "laatste_einddatum": max((v.get("geldig_tot") for v in alle
                                      if v.get("geldig_tot")), default=None),
            "buiten_geldigheid": [
                {"parameter": v.get("parameter"), "waarde": v.get("waarde"),
                 "eenheid": v.get("eenheid"), "geldig_van": v.get("geldig_van"),
                 "geldig_tot": v.get("geldig_tot"),
                 "status": geldigheid.status(v, peil),
                 "reden": geldigheid.REDEN[geldigheid.status(v, peil)]}
                for v in buiten],
            "geldigheid": geldigheid.telling(alle, peil)}


def naar_register(posten: list[dict], peildatum: date | None = None,
                  crosswalk: dict | None = None) -> dict:
    """De Atlas-posten als register, in het formaat dat `ruimte.bereken()` verwacht.

    `peildatum` bepaalt welke voorschriften gelden; standaard vandaag. Hij is een parameter en
    geen constante omdat een test anders met de kalender mee zou verschuiven: de zes
    vergunningen met een einddatum kruipen vanzelf van 'geldig' naar 'verlopen'.

    `crosswalk` bepaalt wélke parameters meetellen; standaard de illustratieve basis `CROSSWALK`.
    `kmg/service.beeld()` geeft er de brede, afgeleide tabel voor mee — zie de toelichting bij
    die constante. De telling draagt `crosswalk_regels` mee zodat uit de uitkomst af te lezen is
    met welke scope er gerekend is; een register dat niet zegt hoe breed het keek, ziet er
    completer uit dan het is.
    """
    cw = CROSSWALK if crosswalk is None else crosswalk
    telling = {"vestigingen": len(posten), "vracht_direct": 0, "vracht_uit_concentratie": 0,
               "onbepaald": 0, "buiten_crosswalk": 0, "meerdere_grenswaarden": 0,
               "niet_geldig_verlopen": 0, "niet_geldig_nog_niet": 0,
               "crosswalk_regels": len(cw), "crosswalk_stoffen": len(set(cw.values()))}
    peil = peildatum or date.today()
    register = [_post(p, telling, peil, cw) for p in posten]
    telling["volledig_verlopen"] = sum(1 for p in register if p["volledig_verlopen"])
    return {"register": register, "telling": telling, "echt": True,
            "peildatum": peil.isoformat(),
            "bevinding": CROSSWALK_BEVINDING,
            "bron": {"naam": "Atlas voor een Schone Maas",
                     "url": "https://atlas-smwk.hub.arcgis.com/",
                     "houder": "Schone Maaswaterketen",
                     "licentie": "publiek toegankelijk, geen expliciete licentie; live bevraagd "
                                 "met bronvermelding"}}
