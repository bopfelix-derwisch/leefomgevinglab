"""Welke stoffen dit lab in de vier lagen volgt — als regel, niet als lijst.

Tot 1 december 2026 stonden er drie: `scripts/13_fetch_wkp_metingen.py` verdichtte de ruwe
WKP-download met `LABSTOFFEN = {"Ntot", "Zn", "PFOA"}`. Dat leek een eigenschap van de bron en
was een eigenschap van onze vraag — dezelfde fout als de negen van de 33 Atlas-kolommen. De
ruwe CSV van 142 MB draagt de metalen gewoon: per metaal ±1780 metingen over 70 meetpunten.

**De regel, en zij staat hier zodat de lijst niet getypt hoeft te worden.** Een stof gaat mee
als zij alle vier heeft:

  1. een **geldige Aquo-code** — geen ingetrokken code. Dat sluit `Zwevende stof` uit (code
     `ZS`, beide rijen vervallen), met 83 voorschriften de meest voorkomende parameter in het
     hele Maasregister. Een ingetrokken code is geen sleutel.
  2. een **eenheid die naar een vracht is om te rekenen** — mg/l of µg/l. De tabel komt uit
     `toerekening.EENHEIDSFACTOR` en wordt hier niet herhaald: een tweede kopie zou een stof
     kunnen toelaten die dáár luid omvalt.
  3. een **norm of een doel** om tegen te toetsen. Twee verschillende dingen, en de pagina mag
     ze niet verwisselen: een chemische norm is een landelijke omgevingswaarde per meetpunt, een
     KRW-doel is een klassengrens per waterlichaam op het zomergemiddelde.
  4. een **meting** in de verdichte set op minstens één meetpunt dat dit lab volgt.

Criterium 1 tot 3 kan `bepaal()` beantwoorden met de referentiebestanden alleen — dat is wat
`scripts/13` nodig heeft, vóórdat de meetset bestaat. Criterium 4 komt er met `gevolgd()` bij,
voor de pagina's die de verdichte set al hebben.

**Wat de regel oplevert, gemeten op 4 december 2026: 121 kandidaten, waarvan 105 werkelijk
gemeten** — 116 met een chemische norm, 4 met een KRW-doel en PFOA als benoemde uitzondering;
10 afgewezen (zuurstof en temperatuur op hun eenheid, vijf biologische maatlatten en de
zuurgraad omdat zij er geen hebben, twee somparameters omdat zij in ug/kg biota staan).

**Let op het verschil met de zestien uit het plan van 4 december.** Dat getal was de doorsnede
met het vergunningregister: de stoffen waarvoor een Maas-vergunning werkelijk een grenswaarde
stelt, en dus de enige waarvoor de vraag "welk deel is vergund" te stéllen is. Die doorsnede is
een eigenschap van de **mag**-laag en niet van deze regel, die over **kan** en **gebeurt** gaat.
Beide getallen zijn waar en ze antwoorden op een andere vraag; `met_vergunning()` rekent de
tweede uit. Ze verwisselen zou een gat in het register als een gat in de meetset laten lezen.

**En de uitkomst die de verbreding zelf blootlegt: álle twaalf metaalnormen gelden op de
opgeloste fractie (`nf`).** Een vergunning begrenst de totale vracht. Dat betekent dat bij elk
metaal de fractie mét een norm niet toe te rekenen is, en de fractie die toe te rekenen is geen
norm heeft. Bij zink stond dat al als losse observatie op `/maaskaart`; het blijkt een
systematische eigenschap van de hele stofgroep en geen eigenaardigheid van één stof.
"""
from . import toerekening

#: Eenheden waarin een gemeten concentratie naar een vracht is om te rekenen. Afgeleid uit de
#: tabel die `toerekening.bijdragen()` werkelijk gebruikt — niet overgetypt.
TOETSBARE_EENHEDEN = frozenset(toerekening.EENHEIDSFACTOR)

#: Stoffen die dit lab volgt zónder norm of doel, met de reden. Een uitzondering op criterium 3,
#: en zij staat daarom met naam en reden in de code in plaats van verstopt in een uitkomst.
ZONDER_TOETS = {
    "PFOA": ("perfluoroctaanzuur: de KRW-download draagt er geen norm en geen toetsresultaat "
             "voor, en juist dát is hier de bevinding — de stof komt ook in het "
             "vergunningregister niet voor, terwijl haar achtergrondconcentratie elders in dit "
             "lab boven de norm ligt. Weglaten zou het gat onzichtbaar maken"),
}

#: De twee soorten meetlat, met de sleutel waaronder `maaskaart.MEETLATTEN` ze kent.
NORM = "chemische norm"
DOEL = "doel per waterlichaam"
GEEN_TOETS = "geen toets in de bron"


def _namen(aquo: dict) -> dict[str, list[str]]:
    """Per Aquo-code de namen waaronder de domeintabel haar kent, canonieke naam eerst."""
    rauw = aquo.get("parameters") or {}
    return {code: (namen if isinstance(namen, list) else [namen])
            for code, namen in rauw.items() if namen}


def _uit_normen(normenset: dict) -> dict[str, dict]:
    """Per Aquo-code de chemische norm: op welke hoedanigheid, in welke eenheid, hoe breed.

    De hoedanigheid gaat mee omdat zij beslissend is: elke metaalnorm in deze bron geldt op de
    opgeloste fractie, en een norm op een andere grootheid dan de meting is geen norm op die
    meting.
    """
    uit: dict[str, dict] = {}
    for meetpunt, rijen in (normenset.get("normen") or {}).items():
        for r in rijen:
            code = r.get("parameter")
            if not code:
                continue
            v = uit.setdefault(code, {"hoedanigheden": set(), "eenheden": set(),
                                      "grondslagen": set(), "meetpunten": set()})
            v["hoedanigheden"].add((r.get("hoedanigheid") or "").strip())
            v["eenheden"].add((r.get("eenheid") or "").strip())
            v["grondslagen"].add(r.get("grondslag"))
            v["meetpunten"].add(meetpunt)
    return uit


def _uit_doelen(doelenset: dict) -> dict[str, dict]:
    """Per Aquo-code het KRW-doel: eenheid, grondslag en het aantal waterlichamen."""
    uit: dict[str, dict] = {}
    for wl, w in (doelenset.get("waterlichamen") or {}).items():
        for code, r in ((w or {}).get("doelen") or {}).items():
            v = uit.setdefault(code, {"eenheden": set(), "grondslagen": set(),
                                      "waterlichamen": set()})
            v["eenheden"].add((r.get("eenheid") or "").strip())
            v["grondslagen"].add(r.get("grondslag"))
            v["waterlichamen"].add(wl)
    return uit


def bepaal(aquo: dict, normenset: dict, doelenset: dict) -> dict:
    """Criterium 1 tot 3: welke stoffen zijn in principe te volgen?

    Zacht falen op een ontbrekend referentiebestand, maar niet stil: `beschikbaar` wordt dan
    `False` en `reden` zegt welk bestand mist. Een aanroeper die daarop doorgaat met een lege
    keuze zou de meetset tot nul verdichten, en dat moet luid gebeuren — zie `scripts/13`.
    """
    ontbreekt = [naam for naam, d in (("de Aquo-domeintabel", aquo),
                                      ("de KRW-normen", normenset),
                                      ("de KRW-doelen", doelenset))
                 if not (d or {}).get("beschikbaar")]
    if ontbreekt:
        return {"beschikbaar": False, "stoffen": [], "codes": [], "afgewezen": [],
                "reden": f"referentie ontbreekt: {', '.join(ontbreekt)}",
                "telling": {}}

    namen = _namen(aquo)
    normen, doelen = _uit_normen(normenset), _uit_doelen(doelenset)
    stoffen, afgewezen = [], []

    for code in sorted(set(normen) | set(doelen) | set(ZONDER_TOETS)):
        naam = (namen.get(code) or [code])[0]
        # Criterium 1 — een geldige Aquo-code. `laad_parameters()` neemt vervallen codes niet op,
        # dus een code die hier niet voorkomt is ingetrokken of onbekend.
        if code not in namen:
            afgewezen.append({"code": code, "naam": naam, "criterium": 1,
                              "reden": "geen geldige Aquo-code in de domeintabel; een "
                                       "ingetrokken code is geen sleutel"})
            continue

        n, d = normen.get(code), doelen.get(code)
        eenheden = set()
        for bron in (n, d):
            if bron:
                eenheden |= {e for e in bron["eenheden"] if e}

        # Criterium 3 — een norm of een doel. De benoemde uitzondering komt hier langs.
        if n:
            toets, grondslagen = NORM, sorted(g for g in n["grondslagen"] if g)
            dekking = {"meetpunten": len(n["meetpunten"])}
            hoedanigheden = sorted(h for h in n["hoedanigheden"] if h)
        elif d:
            toets, grondslagen = DOEL, sorted(g for g in d["grondslagen"] if g)
            dekking = {"waterlichamen": len(d["waterlichamen"])}
            # Een KRW-doel kent geen hoedanigheid: het gaat over het hele water.
            hoedanigheden = []
        elif code in ZONDER_TOETS:
            toets, grondslagen, dekking, hoedanigheden = GEEN_TOETS, [], {}, []
        else:                                      # pragma: no cover — logisch onbereikbaar
            continue

        # Criterium 2 — een omrekenbare eenheid, en die eis is **positief**: er moet er één zijn.
        # Een eerste versie wees alleen eenheden af die niet in de tabel stonden, en liet
        # daarmee elke maatlat zónder eenheid door — Fytoplankton-kwaliteit, Macrofauna,
        # Doorzicht, Zuurgraad. Dat is precies de emmer "kan nooit een vracht zijn" die
        # `waterkwaliteitsuitleg` apart houdt: een vracht doorzicht bestaat niet.
        #
        # De benoemde uitzondering heeft geen normrij en dus geen eenheid om te lezen; daar komt
        # de eenheid uit de meting, en `gevolgd()` toetst haar daar.
        if code not in ZONDER_TOETS and not (eenheden & TOETSBARE_EENHEDEN):
            afgewezen.append({"code": code, "naam": naam, "criterium": 2,
                              "reden": (f"eenheid {sorted(eenheden)} is geen concentratie die "
                                        "naar een vracht is om te rekenen")
                                       if eenheden else
                                       "de toets kent geen eenheid; dit is een maatlat of een "
                                       "toestand, geen hoeveelheid stof"})
            continue

        stoffen.append({
            "code": code, "naam": naam, "toets": toets,
            "grondslagen": grondslagen,
            # De hoedanigheid waarop de toets geldt. Leeg bij een doel; bij een norm is dit het
            # veld dat bepaalt of de meting en de norm over dezelfde grootheid gaan.
            "hoedanigheden": hoedanigheden,
            "eenheden": sorted(eenheden & TOETSBARE_EENHEDEN) or sorted(eenheden),
            "dekking": dekking,
            "reden": ZONDER_TOETS.get(code),
        })

    return {"beschikbaar": True, "reden": None,
            "stoffen": stoffen,
            "codes": sorted(s["code"] for s in stoffen),
            "afgewezen": afgewezen,
            "telling": {"stoffen": len(stoffen),
                        "met_norm": sum(1 for s in stoffen if s["toets"] == NORM),
                        "met_doel": sum(1 for s in stoffen if s["toets"] == DOEL),
                        "zonder_toets": sum(1 for s in stoffen if s["toets"] == GEEN_TOETS),
                        "afgewezen": len(afgewezen)}}


def gevolgd(keuze: dict, metingenset: dict, meetpunten: list[str] | None = None) -> dict:
    """Criterium 4 erbij: welke van de kandidaten zijn werkelijk gemeten?

    `meetpunten` begrenst de vraag tot de punten die dit lab volgt; zonder die lijst telt de
    hele landelijke set mee. Een kandidaat zonder meting blijft zichtbaar in `niet_gemeten` —
    stil wegvallen zou "deze stof heeft geen norm" en "deze stof is hier niet gemeten"
    hetzelfde laten lijken.
    """
    if not keuze.get("beschikbaar"):
        return {**keuze, "gemeten": [], "niet_gemeten": []}
    toegestaan = set(meetpunten) if meetpunten else None
    reeksen: dict[str, list[dict]] = {}
    for p in (metingenset.get("punten") or []):
        if toegestaan is not None and p.get("code") not in toegestaan:
            continue
        for s in (p.get("stoffen") or []):
            # Criterium 2 nogmaals, nu op de méting: een reeks in een eenheid die niet naar een
            # vracht gaat (ug/kg bij biota bijvoorbeeld) telt niet mee, ook niet als de norm
            # ernaast in µg/l staat. Zo wordt de eenheid van de uitzondering hier getoetst in
            # plaats van helemaal niet.
            if (s.get("eenheid") or "").strip() not in TOETSBARE_EENHEDEN:
                continue
            reeksen.setdefault(s.get("code"), []).append(
                {"punt": p.get("code"), "hoedanigheid": s.get("hoedanigheid"),
                 "eenheid": s.get("eenheid")})

    gemeten, niet = [], []
    for s in keuze["stoffen"]:
        rs = reeksen.get(s["code"]) or []
        if not rs:
            niet.append({**s, "reden": "geen meting in een omrekenbare eenheid in de verdichte "
                                       "set op een gevolgd meetpunt"})
            continue
        gemeten.append({**s,
                        "meetpunten": len({r["punt"] for r in rs}),
                        "reeksen": len(rs),
                        "gemeten_hoedanigheden": sorted({r["hoedanigheid"] or "" for r in rs}),
                        # Of de toets en de meting over dezelfde grootheid gaan. Bij een metaal
                        # is dat precies waar het misgaat: de norm staat op `nf`, de vergunning
                        # op de hele stof.
                        "toets_op_gemeten_fractie": sorted(
                            set(s["hoedanigheden"]) & {r["hoedanigheid"] or "" for r in rs})
                        if s["hoedanigheden"] else None})
    return {**keuze, "gemeten": gemeten, "niet_gemeten": niet,
            "telling": {**keuze["telling"], "gemeten": len(gemeten),
                        "niet_gemeten": len(niet)}}


def gemeten_codes(metingenset: dict) -> set[str]:
    """De Aquo-codes die de verdichte meetset werkelijk draagt, in een omrekenbare eenheid.

    Dit is criterium 4 op zichzelf, los van de andere drie: het is de vraag "wat kunnen wij
    naast een meting leggen". `kmg/service.beeld()` bouwt hier de crosswalk van, zodat de
    vergunde vracht precies de stoffen dekt waarvoor er een meting is om haar tegen te houden.
    """
    return {s.get("code") for p in (metingenset.get("punten") or [])
            for s in (p.get("stoffen") or [])
            if s.get("code") and (s.get("eenheid") or "").strip() in TOETSBARE_EENHEDEN}


def naam_per_code(aquo: dict, codes) -> dict[str, str]:
    """Aquo-code → de canonieke Nederlandse naam. De omgekeerde weg van `crosswalk()`.

    `atlas_register` sleutelt zijn vrachten nog op naam; de **gemeld**-laag (E-PRTR) sleutelt op
    code. Deze afbeelding verbindt die twee, en zij komt uit dezelfde domeintabel als de
    crosswalk zodat de twee niet uiteen kunnen lopen.
    """
    wil = set(codes)
    return {code: alias[0] for code, alias in _namen(aquo).items() if code in wil}


def crosswalk(aquo: dict, codes) -> dict[str, str]:
    """De vertaaltabel Atlas-parameternaam → canonieke naam, voor deze codes.

    Dit is wat `atlas_register.CROSSWALK` met de hand deed voor drie stoffen. Afgeleid uit de
    Aquo-domeintabel dekt zij meteen elke schrijfwijze die de domeintabel kent (5760 namen voor
    5630 codes), en zij beweegt mee als de keuze verschuift.
    """
    wil = set(codes)
    namen = _namen(aquo)
    uit = {}
    for code, alias in namen.items():
        if code not in wil:
            continue
        canoniek = alias[0]
        for a in alias:
            uit[a.strip().lower()] = canoniek
    return uit
