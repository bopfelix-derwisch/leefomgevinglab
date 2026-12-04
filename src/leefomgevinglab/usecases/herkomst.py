"""Waar de norm vandaan komt, en wat de vergunning waard is — het overzicht voor een manager.

Eén pagina die vier vragen beantwoordt die in de demo steeds terugkomen, en die elders in dit
lab wel beantwoord worden maar verspreid over zes pagina's:

1. **Wat kan** — waar komt een norm eigenlijk vandaan? Niet uit het DSO: dat levert wél welke
   regels op een punt gelden, maar geen enkel getal. De norm staat in de KRW-toetsresultaten.
2. **Wat biedt het Waterkwaliteitsportaal echt** — vier bestanden, en wat erin zit.
3. **Wat mag** — de kwaliteit van de vergunningen, en waarom deze proof of concept met drie
   stoffen werkt terwijl de normen er voor 118 zijn.
4. **Welke stoffen er nog meer zijn** — in de vergunningen, in de metingen en in wat bedrijven
   zelf melden, naast elkaar in één tabel.

**Alles telbaar wordt geteld.** Deze pagina doet beweringen over vijf bronnen tegelijk; typt
zij haar getallen, dan gaat zij liegen zodra er één schuift. De enige constanten hier zijn
teksten, en de enige lijst die met de hand is gemaakt (`kmg.koppeling.PRTR_NAAR_AQUO`) wordt
hergebruikt in plaats van overgetypt.
"""
import json
from collections import Counter
from datetime import date as _date
from pathlib import Path

from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid_mod
from leefomgevinglab.usecases import waterkwaliteitsuitleg as wk
from leefomgevinglab.usecases.gebruiksruimte import atlas_register as atlas_register_mod
from leefomgevinglab.usecases.gebruiksruimte import regels as regels_mod
from leefomgevinglab.usecases.kmg import doelen as doelen_mod
from leefomgevinglab.usecases.kmg import lozingsmodel as lozingsmodel_mod
from leefomgevinglab.usecases.kmg import stoffenkeuze as stoffenkeuze_mod
from leefomgevinglab.usecases.kmg import metingen as metingen_mod
from leefomgevinglab.usecases.kmg.koppeling import PRTR_NAAR_AQUO

#: De plekken waar je een norm zou zoeken, en wat elk ervan werkelijk teruggeeft. `levert` en
#: `levert_niet` zijn de kern: het verschil tussen "welke regel geldt hier" en "welk getal
#: geldt hier" is precies waar dit dossier steeds op vastloopt.
NORMBRONNEN = (
    {"id": "dso", "naam": "DSO / Ozon (Omgevingswet)", "soort": "live API",
     "levert": "wélke regels op dit punt van toepassing zijn, met werkingsgebied, "
               "bevoegd gezag en of zij direct of indirect werken",
     "levert_niet": "een getalsnorm. Geen van de velden die deze API per regeling teruggeeft "
                    "draagt een grenswaarde met een eenheid.",
     "gebruikt_op": "/gebruiksruimte, /kmg (de laag 'kan')"},
    {"id": "krw_normen", "naam": "KRW-toetsresultaten (Informatiehuis Water)",
     "soort": "download",
     "levert": "de chemische norm per stof én per meetpunt, met grondslag "
               "(jaargemiddelde of maximum), hoedanigheid en normgroep",
     "levert_niet": "een norm voor elke stof: PFOA heeft er geen, en de norm geldt per "
                    "meetpunt — zink is per punt gecorrigeerd voor biobeschikbaarheid.",
     "gebruikt_op": "/kmg, /maaskaart, /toezicht"},
    {"id": "krw_doelen", "naam": "KRW-doelen per waterlichaam", "soort": "download",
     "levert": "de fysisch-chemische maatlat per waterlichaam, in klassen "
               "(goed / matig / ontoereikend / slecht)",
     "levert_niet": "een grenswaarde per lozing. Een maatlat beoordeelt de toestand van het "
                    "water, niet wat één bedrijf mag lozen.",
     "gebruikt_op": "/kmg (stikstof), /maaskaart"},
    {"id": "catalogus", "naam": "Stelselcatalogus Omgevingswet", "soort": "live API",
     "levert": "de juridische definitie van een begrip en de wettelijke vindplaats",
     "levert_niet": "enig getal. Zij zegt wát een zeer zorgwekkende stof is, niet hoeveel "
                    "ervan in het water mag.",
     "gebruikt_op": "/begrippen, /vth-chat"},
    {"id": "abm", "naam": "ABM en immissietoets (IPLO)", "soort": "methode",
     "levert": "de methode om tot een grenswaarde te kómen: waterbezwaarlijkheid, "
               "saneringsinspanning, toetsing van de restlozing",
     "levert_niet": "een kant-en-klaar getal, en in dit lab is de methode niet "
                    "geïmplementeerd — een screening vervangt geen formele immissietoets.",
     "gebruikt_op": "nergens — alleen als doorverwijzing in /vth-chat"},
)

#: Wat de vier bestanden van het Waterkwaliteitsportaal dragen. De aantallen komen uit
#: `overzicht()`; hier staat alleen wat het ís en waar de grens zit.
WKP_BESTANDEN = (
    {"id": "normen", "naam": "KRW-toetsresultaten",
     "wat": "normen per stof en meetpunt, plus het oordeel",
     "grens": "alleen meetpunten waar ook getoetst is"},
    {"id": "doelen", "naam": "KRW-doelen",
     "wat": "de maatlatten per waterlichaam, in klassen",
     "grens": "fysisch-chemisch en biologisch, geen stofnormen"},
    {"id": "meetwaarden", "naam": "Meetwaarden",
     "wat": "de ruwe metingen per monster",
     "grens": "142 MB CSV, handmatig gedownload; dit lab verdicht ze tot mediaan en maximum"},
    {"id": "locaties", "naam": "Monitoringlocaties en waterlichamen",
     "wat": "waar gemeten wordt en bij welk waterlichaam dat hoort",
     "grens": "geen meetwaarden, alleen de plaatsbepaling"},
)

GEEN_MACHINE_INGANG = (
    "Voor de méétwaarden bestaat geen machine-ingang: de Digitale Delta van Rijkswaterstaat "
    "geeft 401 op elk data-eindpunt. De downloadmodule van het portaal heeft er wél een "
    "(een ongedocumenteerde maar open JSON-API), en daar haalt dit lab zijn bestanden mee op.")

#: ⚠️ Hier stond tot 4 december 2026 dat dit lab **drie** stoffen volgt, met als diagnose dat
#: de beperking in de meetset zat. Die diagnose was juist en de oorzaak lag een stap verder
#: terug: `scripts/13` verdichtte met een getypte set van drie terwijl de ruwe download er
#: honderden draagt. Sinds de stoffenlijst wordt afgeleid (`kmg/stoffenkeuze.py`) zijn het 105.
#: De tekst wordt daarom opgebouwd uit wat er werkelijk in het bestand staat — een vaste zin
#: over "drie stoffen" was precies het soort bewering dat deze pagina hoort te ontmaskeren.
def afbakening(meetstoffen: int, begrensd: int) -> str:
    return (
        f"Deze proof of concept volgt {meetstoffen} stoffen van norm tot meting. Dat was er tot "
        "4 december 2026 drie, en die drie leken een eigenschap van de bron: de meetset was bij "
        "het inlezen verdicht tot stikstof totaal, zink en PFOA. Het was een eigenschap van onze "
        "vraag — dezelfde download draagt alles waarvoor een norm of een KRW-doel bestaat. "
        f"Wat nú de bindende beperking is, staat een laag verder: voor {begrensd} van die "
        f"{meetstoffen} stoffen stelt een vergunning in dit register werkelijk een grens. De rest "
        "is gemeten en toetsbaar, maar door niemand begrensd.")


def beheer_per_district(waterlichamen_pad: str, district: str = "Maas") -> dict:
    """Wie beheert de waterlichamen in dit district, en hoeveel daarvan zijn rijkswater?

    **Dit getal zegt in één regel hoe smal de basis van dit lab is.** Het register dat hier
    wordt bevraagd gaat over directe lozingen op rijkswater; de rest van het watersysteem is
    van de waterschappen, en hun vergunningen zitten er niet in.
    """
    if not waterlichamen_pad:
        return {"beschikbaar": False, "reden": "geen waterlichamenbestand geconfigureerd"}
    pad = Path(waterlichamen_pad)
    if not pad.exists():
        return {"beschikbaar": False,
                "reden": f"waterlichamenbestand ontbreekt ({_kort(pad)}); draai scripts/18"}
    d = json.loads(pad.read_text(encoding="utf-8"))
    rijen = list((d.get("waterlichamen") or {}).values())
    in_district = [r for r in rijen if district.lower() in str(r.get("district") or "").lower()]
    tel = Counter(r.get("beheerder") or "onbekend" for r in in_district)
    rijk = sum(n for b, n in tel.items() if "rijkswaterstaat" in b.lower())
    return {"beschikbaar": True, "district": district, "totaal": len(in_district),
            "rijkswater": rijk, "regionaal": len(in_district) - rijk,
            "per_beheerder": [{"beheerder": b, "aantal": n} for b, n in tel.most_common()]}


def _kort(pad) -> str:
    delen = Path(str(pad)).parts
    return "/".join(delen[-2:]) if len(delen) >= 2 else str(pad)


def _dso_velden() -> list[str]:
    """De velden die het DSO per regeling oplevert, afgeleid uit de duidingsfunctie zelf —
    zonder netwerk, zodat deze pagina ook zonder DSO-sleutel klopt."""
    try:
        return sorted(regels_mod.duiding({}, True, None))
    except Exception:  # noqa: BLE001 — liever geen veldenlijst dan een verzonnen lijst
        return []


def overzicht(cache_dir: str, *, normen_pad: str = "", doelen_pad: str = "",
              metingen_pad: str = "", parameters_pad: str = "", locaties_pad: str = "",
              waterlichamen_pad: str = "", overzicht_pad: str = "",
              _posten=None, _meldingen=None,
              peildatum: _date | None = None, maximaal_stoffen: int = 16) -> dict:
    """Het hele overzicht in één antwoord. Elke bron die wegvalt meldt zichzelf."""
    peil = peildatum or _date.today()

    # -- wat kan: de normbronnen, met wat er werkelijk in de twee KRW-bestanden zit -----------
    normenset = doelen_mod.laad_normen(normen_pad) if normen_pad else {"normen": {}}
    normrijen = [r for v in (normenset.get("normen") or {}).values() for r in v]
    norm_codes = {r.get("parameter") for r in normrijen}
    doelenset = doelen_mod.laad(doelen_pad) if doelen_pad else {"waterlichamen": {}}
    doel_elementen = sorted({k for v in (doelenset.get("waterlichamen") or {}).values()
                             for k in (v.get("doelen") or {})})

    # -- wat de meetset draagt ---------------------------------------------------------------
    meetset = metingen_mod.laad(metingen_pad) if metingen_pad else {}
    punten = metingen_mod.punten(meetset) if meetset else []
    meet_stoffen, reeksen = set(), 0
    for p in punten:
        for st in (metingen_mod.punt(meetset, p["code"]) or {}).get("stoffen", []):
            reeksen += 1
            if st.get("naam"):
                meet_stoffen.add(st["naam"].strip().lower())

    # -- wat mag: het register --------------------------------------------------------------
    posten = _posten if _posten is not None else wk._atlas(cache_dir)
    ontdubbeld = [v for p in posten
                  for v in atlas_register_mod._dedupe(p.get("voorschriften") or [])]
    geldig = [v for v in ontdubbeld if geldigheid_mod.geldt_op(v, peil)]
    aquo = (lozingsmodel_mod.laad_parameters(parameters_pad) if parameters_pad else {})
    op_naam = aquo.get("op_naam") or {}

    # Dezelfde crosswalk als `kmg/service.beeld()` en `/kwaliteit` gebruiken, langs dezelfde weg.
    # Drie pagina's die elk hun eigen tabel afleiden gaan onvermijdelijk uiteenlopen, en deze
    # pagina gaat juist over herkomst.
    crosswalk = dict(atlas_register_mod.CROSSWALK)
    if aquo.get("beschikbaar") and meetset.get("beschikbaar"):
        crosswalk = stoffenkeuze_mod.crosswalk(
            aquo, stoffenkeuze_mod.gemeten_codes(meetset))
    # De stoffen waarvoor een geldig voorschrift in dít register een grens stelt én die in de
    # meetset zitten: de doorsnede waar de keten werkelijk sluit.
    begrensd_codes = {op_naam.get((v.get("parameter") or "").strip().lower())
                      for v in geldig
                      if crosswalk.get((v.get("parameter") or "").strip().lower())}
    begrensd_codes.discard(None)
    # **Twee getallen voor wat op het eerste gezicht hetzelfde is, en ze moeten niet
    # gladgestreken worden.** Deze pagina telt de stoffen waarvoor érgens in dit register een
    # geldige grens staat; `/maaskaart` telt die waarvoor een vergunning **bovenstrooms van een
    # meetpunt** een grens stelt. Dat laatste is strenger, en het verschil heeft één concrete
    # oorzaak: een vergunning op een waterlichaam dat dit lab niet in de stroomvolgorde kan
    # plaatsen (`toerekening.ZONDER_POSITIE`) bereikt geen enkel meetpunt.
    #
    # Op 4 december 2026 zijn dat antimoon en titaan: zij worden in het hele Maasregister door
    # precies één geldige vergunning begrensd — Sappi Maastricht, DLB2007/11507 — en die loost
    # op NL90_1, de Midden-Limburgse en Noord-Brabantse kanalen. Gemeten, genormeerd én
    # vergund, en toch buiten elke toerekening. De namen worden hier afgeleid uit de
    # momentopname en niet getypt.
    bereikt_meetpunt, buiten_stroomvolgorde = set(), set()
    if overzicht_pad and Path(overzicht_pad).exists():
        snap = json.loads(Path(overzicht_pad).read_text(encoding="utf-8"))
        for punt in snap.get("punten") or []:
            for s in punt.get("stoffen") or []:
                if (s.get("posten") or 0) > 0:
                    bereikt_meetpunt.add(s.get("code"))
        buiten_stroomvolgorde = begrensd_codes - bereikt_meetpunt

    # -- de stoffentabel: vergund, gemeten, genormeerd, gemeld -------------------------------
    gemeld_codes = set()
    meldingen = _meldingen if _meldingen is not None else []
    for m in meldingen:
        code = PRTR_NAAR_AQUO.get((m.get("pollutant") or "").upper())
        if code:
            gemeld_codes.add(code)
    per_stof = {}
    for v in geldig:
        naam = (v.get("parameter") or "").strip()
        if not naam or naam.lower() == "debiet":
            continue
        rij = per_stof.setdefault(naam, {"parameter": naam, "voorschriften": 0})
        rij["voorschriften"] += 1
    for naam, rij in per_stof.items():
        laag = naam.lower()
        code = op_naam.get(laag)
        rij.update({
            "aquo": code,
            "gevolgd": bool(crosswalk.get(laag)),
            "norm": bool(code and code in norm_codes),
            "doel": bool(code and code in doel_elementen),
            "gemeten": laag in meet_stoffen,
            "gemeld": bool(code and code in gemeld_codes),
            "soort": (None if crosswalk.get(laag)
                      else wk.soort_buiten_crosswalk(v, op_naam)),
        })
    # Eén keer de soort bepalen met een representatief voorschrift per stof.
    for v in geldig:
        naam = (v.get("parameter") or "").strip()
        if naam in per_stof and per_stof[naam].get("soort") is None \
                and not per_stof[naam]["gevolgd"]:
            per_stof[naam]["soort"] = wk.soort_buiten_crosswalk(v, op_naam)
    tabel = sorted(per_stof.values(), key=lambda r: (-r["voorschriften"], r["parameter"]))

    return {
        "beschikbaar": True,
        "peildatum": peil.isoformat(),
        "kan": {
            "bronnen": list(NORMBRONNEN),
            "dso_velden": _dso_velden(),
            "normen": {"meetpunten": len(normenset.get("normen") or {}),
                       "normrijen": len(normrijen),
                       "stoffen": len({c for c in norm_codes if c}),
                       "normgroepen": sorted({r.get("normgroep") for r in normrijen
                                              if r.get("normgroep")})},
            "doelen": {"waterlichamen": len(doelenset.get("waterlichamen") or {}),
                       "elementen": doel_elementen},
        },
        "wkp": {"bestanden": list(WKP_BESTANDEN),
                "geen_machine_ingang": GEEN_MACHINE_INGANG,
                "meetpunten": len(punten), "reeksen": reeksen,
                "meetstoffen": sorted(meet_stoffen)},
        "mag": {
            "vestigingen": len(posten),
            "voorschriften_ruw": sum(len(p.get("voorschriften") or []) for p in posten),
            "voorschriften": len(ontdubbeld),
            "geldig": len(geldig),
            "velden_in_bron": __import__(
                "leefomgevinglab.connectors.smwk_atlas", fromlist=["x"]
            ).VOORSCHRIFT_KOLOMMEN_IN_BRON,
            "crosswalk_regels": len(crosswalk),
            "crosswalk_stoffen": sorted(set(crosswalk.values())),
            "afbakening": afbakening(len(meet_stoffen), len(begrensd_codes)),
            "begrensd": sorted(begrensd_codes),
            # Zie de toelichting bij `bereikt_meetpunt` hierboven: dit is waarom /maaskaart een
            # lager aantal noemt, met de stoffen erbij in plaats van alleen een verschil.
            "bereikt_meetpunt": sorted(bereikt_meetpunt),
            "buiten_stroomvolgorde": sorted(buiten_stroomvolgorde),
            # Met naam, want "Sb, Ti" op een pagina voor niet-chemici zegt niets.
            "buiten_stroomvolgorde_namen": sorted(
                stoffenkeuze_mod.naam_per_code(aquo, buiten_stroomvolgorde).values()
                if aquo.get("beschikbaar") else buiten_stroomvolgorde),
            "buiten_stroomvolgorde_reden": (
                "Deze stoffen worden in dit register wél begrensd, maar door een vergunning op "
                "een waterlichaam dat dit lab niet in de stroomvolgorde kan plaatsen. Zij "
                "bereiken daarom geen enkel meetpunt en staan op /maaskaart als 'nergens "
                "begrensd'. Dat is een beperking van dit lab (geen stroomschema), geen gat in "
                "de data." if buiten_stroomvolgorde else None),
            "beheer": beheer_per_district(waterlichamen_pad),
            "afgegeven_door": (
                "De Atlas draagt géén bevoegd-gezag-veld. De kenmerken verraden het wel: "
                "RWS-, DLB-, DNB-, NB-, LB- en HID-nummers zijn alle van Rijkswaterstaat, "
                "inclusief de opgeheven directies Limburg en Noord-Brabant. Dit zijn dus "
                "rijkswatervergunningen. De vergunningen van de waterschappen staan hier "
                "niet in: die worden bekendgemaakt in het Waterschapsblad — landelijk "
                "vindbaar via de officiële bekendmakingen, maar als vrije tekst, zonder "
                "voorschriften als velden en zonder coördinaat. En een provincie geeft in "
                "het waterdomein doorgaans geen lozingsvergunning af: zij is bevoegd gezag "
                "voor de milieubelastende activiteit, en dáár wordt juist de indirecte "
                "lozing geregeld."),
        },
        "stoffen": tabel[:maximaal_stoffen],
        "stoffen_totaal": len(tabel),
        "meldingen": {
            "meldingen": len(meldingen),
            "inrichtingen": len({m.get("productionsite_name") for m in meldingen}),
            "stoffen": len({m.get("pollutant") for m in meldingen}),
            "jaren": sorted({m.get("year") for m in meldingen if m.get("year")}),
            "gekoppeld": len(gemeld_codes),
            "handtabel": len(PRTR_NAAR_AQUO),
        },
    }
