"""De indeling van het lab: hoofdtabs, pagina's, en wat elke pagina gebruikt.

Het lab groeide per vraag, en elke pagina kreeg een eigen handgeschreven nav. Met ruim veertig
pagina's was de enige plek waar alles bij elkaar stond de homepagina, en die zei niet hoe de
pagina's zich tot elkaar verhouden. Deze module is de enige plek waar de indeling staat; de
hoofdbalk bovenaan elke pagina, de thema-hubs en de matrix op home worden eruit gegenereerd.

Indeling, en waarom zo:

* **Eenheid van taal**: de VTH-kapstok, de modellen en de begrippen. Dat is wat de thema's
  delen, dus het staat vóór de thema's en niet erin.
* **Thema's**: water, geluid, externe veiligheid en afval, met daarbinnen de labs en de
  informatieproducten. Afval stond niet in de oorspronkelijke vraag, maar zonder dat thema
  heeft /afval geen plek.
* **Kennisbasis**: de documenten en regels, ingedeeld per thema. De meeste bronnen gaan over
  VTH als geheel, dus de eerste groep is "thema-overstijgend". Dat geluid en externe
  veiligheid daar (nog) leeg zijn, laat de hub zien in plaats van te verbergen.

Wat een pagina gebruikt (modellen, bronnen, kennis) is voor de waterpagina's afgeleid uit wat
`water_hub` als live opgehaald opgeeft; voor de rest is het de lezing van dit lab, per pagina
uitgeschreven. Dat onderscheid staat in `herkomst` per pagina.
"""
from __future__ import annotations

import re
from html import escape

from leefomgevinglab.kennisbasis import bronnen as kb_bronnen
from leefomgevinglab.usecases import water_hub

# -- hoofdtabs ---------------------------------------------------------------------------------

TABS = [
    {"id": "home", "pad": "/", "label": "Home", "groep": "home"},
    {"id": "taal", "pad": "/eenheid-van-taal", "label": "Eenheid van taal", "groep": "taal",
     "titel": "Eenheid van taal: kapstok, modellen en begrippen",
     "intro": "Wat de thema's gemeen hebben: de VTH-kapstok van Geonovum, de informatiemodellen "
              "die tegen elkaar en tegen de data worden gehouden, en de begrippen uit de "
              "Stelselcatalogus. Waar die taal niet eenduidig is, lopen de thema's uit elkaar. "
              "Plus hoe het lab zelf werkt."},
    {"id": "water", "pad": "/water", "label": "Water", "groep": "thema",
     "titel": "Water",
     "intro": "Wie mag wat lozen op de Maas, en hoeveel ruimte is er nog? Het grootste dossier "
              "van het lab, met een eigen overzichtspagina."},
    {"id": "geluid", "pad": "/geluid", "label": "Geluid", "groep": "thema",
     "titel": "Geluid",
     "intro": "Een eigen meetlocatie naast het geluidregister van RIVM. De meting en het "
              "register zeggen iets anders, en de pagina's laten zien waarom ze niet tegen "
              "elkaar te toetsen zijn."},
    {"id": "ev", "pad": "/externe-veiligheid", "label": "Externe veiligheid", "groep": "thema",
     "titel": "Externe veiligheid",
     "intro": "Risicovolle inrichtingen uit het REV op de kaart, de vraag of er nog een "
              "Seveso-inrichting bij kan, en de doelarchitectuur van de VTH-keten op één "
              "inrichting."},
    {"id": "afval", "pad": "/afval", "label": "Afval", "groep": "thema",
     "titel": "Afval en circulariteit",
     "intro": "Afvalindicatoren per provincie, met een chatbot op de database."},
    {"id": "kennis", "pad": "/kennis", "label": "Kennisbasis", "groep": "kennis",
     "titel": "Kennisbasis, per thema",
     "intro": "De rapporten, regels en standaarden waar het lab op leunt, ingedeeld per thema. "
              "Elke bron staat er met de pagina's die haar gebruiken."},
]
TAB = {t["id"]: t for t in TABS}
THEMAS = [t["id"] for t in TABS if t["groep"] == "thema"]
# Kolommen van de matrix: alles behalve home.
KOLOMMEN = [t["id"] for t in TABS if t["id"] != "home"]
# Nog geen pagina, wel aangekondigd op home.
GEPLAND = [{"thema": "Lucht", "tekst": "Burger- en gevalideerde luchtmetingen op de kaart, "
                                       "met trend.", "bron": "Samen Meten · Luchtmeetnet"}]

SOORTEN = {
    "model": "Model en vergelijking",
    "uitleg": "Uitleg",
    "kennis": "Kennis",
    "informatieproduct": "Informatieproduct",
    "lab": "Lab op live data",
    "instrument": "Instrument (chat, vraag)",
    "over": "Over het lab",
}

# -- wat pagina's gebruiken --------------------------------------------------------------------

MODELLEN = {
    "cim": "CIM-VTH-Flo",
    "imev": "IMEV / REV",
    "gir": "GIR",
    "rmba": "rMBA",
    "digiv": "Digi-V (AADV)",
    "imgeluid": "IMGeluid / CVGG",
    "aquo": "Aquo",
    "stop": "STOP/TPOD",
    "imx": "IMX-Geo",
    "lozing": "IM lozingen (voorstel lab)",
}

BRONNEN = {
    "rev": "REV (PDOK)",
    "dso": "DSO (Ozon, toepasbare regels)",
    "stelsel": "Stelselcatalogus Omgevingswet",
    "atlas": "Atlas voor een Schone Maas",
    "krw": "RWS KRW-service",
    "ihw": "KRW-toetsresultaten (IHW)",
    "wkp": "Waterkwaliteitsportaal",
    "eprtr": "E-PRTR (RIVM)",
    "aquodt": "Aquo-domeintabel",
    "pdok": "PDOK bestuurlijke gebieden",
    "bag": "BAG",
    "kkg": "Kadaster KKG (SPARQL)",
    "cvgg": "Geluidregister CVGG (feed)",
    "rivmgeluid": "RIVM geluidreferentie",
    "sensor": "Eigen geluidsensor",
    "cbs": "CBS afvalstatistiek",
    "landsat": "Landsat 8/9 (Planetary Computer)",
}

# Thema per kennisbron. De vijf kennisbasisrapporten komen uit `kennisbasis.bronnen`; alleen het
# Rekenkamerrapport gaat over één thema.
_KB_THEMA = {"ar": "water"}
KENNIS = {
    **{b["id"]: {"label": b["korte_naam"], "titel": b["titel"],
                 "thema": _KB_THEMA.get(b["id"], "overstijgend")}
       for b in kb_bronnen.BRONNEN},
    "balo": {"label": "BALO", "titel": "Redeneerlijnen beoordeling, advies en "
                                       "lastgeving", "thema": "overstijgend"},
    "iplo": {"label": "IPLO + toepasbare regels", "titel": "Informatiepunt Leefomgeving en de "
                                                          "regels uit het DSO",
             "thema": "overstijgend"},
    "rmbasa": {"label": "rMBA-solutionarchitectuur", "titel": "Solutionarchitectuur "
                                                             "tijdelijke voorziening rMBA",
               "thema": "overstijgend"},
    "cvggstd": {"label": "Uitwisselstandaard CVGG", "titel": "Uitwisselstandaard CVGG 0.6",
                "thema": "geluid"},
}
KB_RAPPORTEN = [b["id"] for b in kb_bronnen.BRONNEN]

# Wat `water_hub` als live opgeeft, vertaald naar een bronsleutel. Wat intern is (eigen catalogi,
# config, het taalmodel) staat apart, zodat een nieuwe live bron die nergens op past opvalt in
# `test_structuur.py` in plaats van stil weg te vallen.
_WATER_BRON = [
    (r"^Atlas voor een Schone Maas", "atlas"),
    (r"^RWS KRW-service", "krw"),
    (r"^DSO Ozon", "dso"),
    (r"^PDOK bestuurlijke gebieden", "pdok"),
    (r"^Aquo-domeintabel", "aquodt"),
    (r"^KRW-toetsresultaten", "ihw"),
    (r"^Stelselcatalogus Omgevingswet", "stelsel"),
    (r"^E-PRTR", "eprtr"),
    (r"^Landsat", "landsat"),
]
_WATER_INTERN = (r"^cijfers uit ", r"^de signaalcatalogus", r"^agents\.yaml", r"^core/config",
                 r"^de catalogi", r"^\.claude/agents", r"^Qwen")

# Wat de water-hub niet opgeeft maar wel op de pagina staat: de lezing van dit lab.
_WATER_EXTRA = {
    "keten": {"modellen": ["cim", "stop"]},
    "ruimte": {"modellen": ["stop"]},
    "kaart": {"modellen": ["stop"]},
    "knelpunten": {"kennis": ["balo"], "ook": ["ev", "kennis"]},
    "kmg": {"modellen": ["stop"], "bronnen": ["wkp"]},
    "model": {"modellen": ["aquo", "cim", "lozing"], "soort": "model", "ook": ["taal"]},
    "kennisgraaf": {"modellen": ["aquo"], "ook": ["kennis"]},
    "wasstraat": {"modellen": ["aquo"]},
    "toezicht": {"modellen": ["aquo"]},
    "vth-agent": {"modellen": ["aquo"]},
    "herkomst": {"modellen": ["aquo"], "ook": ["kennis"]},
    "vth-chat": {"kennis": KB_RAPPORTEN, "ook": ["kennis"]},
}
_WATER_SOORT = {
    "overzicht": "uitleg", "verhaal": "uitleg", "presentatie": "uitleg", "onderwater": "uitleg",
    "vth-config": "uitleg", "datakwaliteit": "informatieproduct", "knelpunten": "uitleg",
    "kennisgraaf": "lab", "kaart": "lab", "kaartvier": "lab", "kmg": "lab", "ruimte": "lab",
    "vth-chat": "instrument", "vth-agent": "informatieproduct", "wasstraat": "informatieproduct",
    "toezicht": "informatieproduct", "herkomst": "informatieproduct",
    "eindbeeld": "informatieproduct", "keten": "informatieproduct", "satelliet": "lab",
}

# Korte naam van een soort, als groepskop in de subtabs.
SOORT_KORT = {"model": "Modellen", "uitleg": "Uitleg", "informatieproduct": "Producten",
              "lab": "Labs", "instrument": "Instrumenten", "kennis": "Kennis", "over": "Over het lab"}

# `label` is de korte naam in de subtabs van de tab; `titel` staat op de overzichtspagina.
_EIGEN = [
    # -- eenheid van taal ---------------------------------------------------------------------------------
    {"pad": "/vth", "label": "Kapstok", "titel": "VTH-kapstok", "tab": "taal", "soort": "model",
     "kort": "CIM-VTH-Flo als kapstok over alle use-cases: welke views raken we met echte data?",
     "modellen": ["cim"], "ook": ["water", "ev"]},
    {"pad": "/modellen", "label": "GIR en REV", "titel": "Een informatiemodel is geen datamodel", "tab": "taal",
     "soort": "model", "kort": "CIM-VTH-Flo, IMEV en het GIR naast elkaar: waarop kun je joinen?",
     "modellen": ["cim", "imev", "gir"], "bronnen": ["rev"], "ook": ["ev"]},
    {"pad": "/rmba", "label": "rMBA", "titel": "CIM-VTH-Flo, het rMBA en het REV", "tab": "taal",
     "soort": "model", "kort": "Wat van het REV in het rMBA landt, en de twee leervragen.",
     "modellen": ["cim", "rmba", "imev"], "bronnen": ["rev"], "kennis": ["rmbasa"],
     "ook": ["ev"]},
    {"pad": "/digiv", "label": "Digi-V", "titel": "Digi-V: de altijd actuele vergunning", "tab": "taal",
     "soort": "model", "kort": "De vergunning zelf, met historie, maar zonder stelselsleutel.",
     "modellen": ["digiv", "cim", "imev"]},
    {"pad": "/imgeluid", "label": "IMGeluid", "titel": "IMGeluid en het geluidregister", "tab": "taal",
     "soort": "model", "kort": "De norm als getal, norm en naleving in één model, geen bedrijf.",
     "modellen": ["imgeluid", "imev", "rmba", "digiv"], "bronnen": ["cvgg"],
     "kennis": ["cvggstd"], "ook": ["geluid"]},
    {"pad": "/stelselmaquette", "label": "Stelselmaquette", "titel": "Stelselmaquette: waar de informatie woont",
     "tab": "taal", "soort": "model",
     "kort": "De informatieobjecten op aanbod, dataspaces en vraag, van nu via rijksportalen "
             "naar federatief, in 3D.",
     "modellen": ["cim", "imev", "gir", "rmba", "digiv", "imgeluid"],
     "bronnen": ["rev", "cvgg"], "kennis": ["rmbasa"], "ook": ["water", "geluid", "ev", "afval"]},
    {"pad": "/vraagaanzicht", "label": "Vraagaanzicht", "titel": "Vraagaanzicht: kan, mag, gebeurt, gemeld",
     "tab": "taal", "soort": "model",
     "kort": "Van de vraag van een gebruiker naar het informatieobject, de omgeving waarin het "
             "staat, wie erover beslist en wie het beheert.",
     "modellen": ["cim", "imev", "gir", "rmba", "digiv", "imgeluid"],
     "bronnen": ["rev", "cvgg"], "kennis": [], "ook": ["water", "geluid", "ev", "afval"]},
    {"pad": "/vth-bronnen", "label": "Bronnenkaart", "titel": "Bronnenkaart CIM-VTH", "tab": "taal", "soort": "lab",
     "kort": "34 registraties gekoppeld aan de objecttypen, met een live endpoint-check.",
     "modellen": ["cim"], "bronnen": ["rev", "dso"]},
    {"pad": "/begrippen", "label": "Begrippen", "titel": "Begrippen", "tab": "taal", "soort": "uitleg",
     "kort": "De termen van het lab live opgezocht in de Stelselcatalogus.",
     "bronnen": ["stelsel"], "ook": ["kennis"]},
    {"pad": "/semantiek", "label": "Semantiek", "titel": "Semantische browser", "tab": "taal", "soort": "uitleg",
     "kort": "IMX-Geo en IMEV en hun koppelingen als 3D-netwerk.",
     "modellen": ["imx", "imev"]},
    {"pad": "/maquette", "label": "Doorsnede", "titel": "Doorsnede van de leefomgeving", "tab": "taal",
     "soort": "uitleg", "kort": "De maquette van het eindbeeld, ook de plaat onder de "
                               "kennisbasis.", "kennis": KB_RAPPORTEN, "ook": ["kennis"]},
    {"pad": "/poc", "label": "POC linked data", "titel": "POC: datavragen op linked data", "tab": "taal",
     "soort": "uitleg", "kort": "Hoe RAG, LLM en SPARQL samen een informatievraag beantwoorden.",
     "modellen": ["imev"], "bronnen": ["rev", "kkg"]},
    {"pad": "/demo", "label": "Rondleiding", "titel": "Rondleiding", "tab": "taal", "soort": "over",
     "kort": "Twaalf stops door het lab, ongeveer tien minuten."},
    {"pad": "/roadmap", "label": "Roadmap", "titel": "Roadmap en stelselkwaliteit", "tab": "taal", "soort": "over",
     "kort": "Per bron wat schoon werkt en waar het schuurt."},
    {"pad": "/kwaliteit", "label": "Kwaliteit", "titel": "Kwaliteit per POC", "tab": "taal", "soort": "over",
     "kort": "Hoe zeker elke POC is, en waarop dat berust."},
    # -- externe veiligheid ---------------------------------------------------------------------
    {"pad": "/dvth", "label": "Doelbeeld D-VTH", "titel": "Doelbeeld D-VTH", "tab": "ev", "soort": "informatieproduct",
     "kort": "De doelketen op één Seveso-inrichting, van loket tot handhaving.",
     "modellen": ["cim", "imev", "stop"], "bronnen": ["rev", "bag"], "ook": ["water"]},
    {"pad": "/evruimte", "label": "Ruimte voor Seveso", "titel": "Kan hier nog een Seveso-inrichting bij?", "tab": "ev",
     "soort": "lab", "kort": "Aandachtsgebieden over bestaande contouren, gebouwen live geteld.",
     "modellen": ["imev"], "bronnen": ["rev", "bag", "dso"]},
    {"pad": "/viewer", "label": "REV-viewer", "titel": "REV-viewer", "tab": "ev", "soort": "lab",
     "kort": "Risicovolle productiefaciliteiten op de kaart, met AI-duiding.",
     "modellen": ["imev"], "bronnen": ["rev"]},
    {"pad": "/wfs-kwaliteit", "label": "Datakwaliteit REV", "titel": "Datakwaliteitsscan REV", "tab": "ev", "soort": "lab",
     "kort": "Live scan over alle REV-lagen, met conformiteit aan IMEV.",
     "modellen": ["imev"], "bronnen": ["rev"], "ook": ["taal"]},
    {"pad": "/datavraag", "label": "Datavraag", "titel": "Datavraag-chatbot", "tab": "ev", "soort": "instrument",
     "kort": "Een datavraag in taal, beantwoord met SPARQL op linked data.",
     "modellen": ["imev"], "bronnen": ["rev", "kkg"]},
    # -- geluid ---------------------------------------------------------------------------------
    {"pad": "/public", "label": "Geluidsmeter", "titel": "Geluidsmeter", "tab": "geluid", "soort": "informatieproduct",
     "kort": "Het geluidsprofiel bij de meetlocatie, naast wat het register zegt.",
     "modellen": ["imgeluid"], "bronnen": ["sensor", "rivmgeluid", "cvgg"]},
    {"pad": "/dashboard", "label": "Dashboard", "titel": "Geluid-dashboard", "tab": "geluid", "soort": "lab",
     "kort": "Dagprofiel en trend van de vaste meetlocatie.", "bronnen": ["sensor"]},
    {"pad": "/meten", "label": "Mobiel meten", "titel": "Mobiel meten", "tab": "geluid", "soort": "lab",
     "kort": "Een meting met de telefoon, alleen kenmerken en geen audio.",
     "bronnen": ["sensor"]},
    # -- afval ----------------------------------------------------------------------------------
    {"pad": "/afval", "label": "Afval", "titel": "Afval en circulariteit", "tab": "afval", "soort": "lab",
     "kort": "Afvalindicatoren per provincie, met een chatbot op de database.",
     "bronnen": ["cbs"]},
    # -- kennisbasis ----------------------------------------------------------------------------
    {"pad": "/kennisbasis", "label": "Bevindingen VTH", "titel": "Bevindingen VTH", "tab": "kennis", "soort": "kennis",
     "kort": "Vijf rapporten over VTH als één doorzoekbaar dossier, met citaat en pagina.",
     "kennis": KB_RAPPORTEN, "ook": ["water"]},
    {"pad": "/chatbot", "label": "Vergunningen-chatbot", "titel": "Vergunningen-chatbot", "tab": "kennis", "soort": "instrument",
     "kort": "Welke regels gelden voor activiteit X op locatie Y, met bronverwijzing.",
     "modellen": ["stop"], "bronnen": ["dso"], "kennis": ["iplo"]},
]


def _water_bronnen(live: list[str]) -> list[str]:
    uit = []
    for s in live:
        for patroon, sleutel in _WATER_BRON:
            if re.match(patroon, s) and sleutel not in uit:
                uit.append(sleutel)
    return uit


def onbekende_water_bronnen() -> list[str]:
    """Live bronnen uit de water-hub die nergens op passen: hoort leeg te zijn."""
    rest = []
    for l in water_hub.LEDEN:
        for s in l["live"]:
            if not any(re.match(p, s) for p, _ in _WATER_BRON) and \
               not any(re.match(p, s) for p in _WATER_INTERN):
                rest.append(s)
    return rest


def _waterpaginas() -> list[dict]:
    uit = []
    for l in water_hub.LEDEN:
        extra = _WATER_EXTRA.get(l["id"], {})
        uit.append({
            "pad": l["pad"], "titel": l["titel"], "tab": "water",
            "soort": extra.get("soort", _WATER_SOORT.get(l["id"], "informatieproduct")),
            "kort": l["samenvatting"],
            "modellen": extra.get("modellen", []),
            "bronnen": _water_bronnen(l["live"]) + [b for b in extra.get("bronnen", [])
                                                    if b not in _water_bronnen(l["live"])],
            "kennis": extra.get("kennis", []),
            "ook": extra.get("ook", []),
            "herkomst": "bronnen uit water_hub (live); modellen en kennis: lezing van het lab",
        })
    return uit


def paginas() -> list[dict]:
    uit = []
    for p in _EIGEN:
        uit.append({"modellen": [], "bronnen": [], "kennis": [], "ook": [],
                    "herkomst": "lezing van het lab", **p})
    return _waterpaginas() + uit


def tab_van(pad: str) -> str | None:
    if pad == "/":
        return "home"
    for t in TABS:
        if t["pad"] == pad:
            return t["id"]
    for p in paginas():
        if p["pad"] == pad:
            return p["tab"]
    return None


# -- matrix ------------------------------------------------------------------------------------

def _rij(soort: str, sleutel: str, label: str, ps: list[dict], extra: dict | None = None):
    cellen = {k: [] for k in KOLOMMEN}
    for p in ps:
        if sleutel in p[soort]:
            for kol in [p["tab"], *p["ook"]]:
                if kol in cellen and p["pad"] not in [x["pad"] for x in cellen[kol]]:
                    cellen[kol].append({"pad": p["pad"], "titel": p["titel"]})
    themas = [k for k in THEMAS if cellen[k]]
    return {"soort": soort, "id": sleutel, "label": label, "cellen": cellen,
            "themas": themas, "brug": len(themas) > 1,
            "paginas": len({x["pad"] for c in cellen.values() for x in c}), **(extra or {})}


def matrix() -> dict:
    ps = paginas()
    rijen = ([_rij("modellen", k, v, ps) for k, v in MODELLEN.items()]
             + [_rij("bronnen", k, v, ps) for k, v in BRONNEN.items()]
             + [_rij("kennis", k, v["label"], ps, {"thema": v["thema"]})
                for k, v in KENNIS.items()])
    return {"kolommen": [{"id": k, "label": TAB[k]["label"], "pad": TAB[k]["pad"]}
                         for k in KOLOMMEN],
            "rijen": rijen}


def telling() -> dict:
    ps = paginas()
    m = matrix()["rijen"]
    per_tab = {k: sum(1 for p in ps if p["tab"] == k) for k in KOLOMMEN}
    return {"paginas": len(ps), "per_tab": per_tab,
            "modellen": len(MODELLEN), "bronnen": len(BRONNEN), "kennis": len(KENNIS),
            "bruggen": sum(1 for r in m if r["brug"]),
            "ongebruikt": [r["label"] for r in m if r["paginas"] == 0]}


def tab_overzicht(tab: str) -> dict:
    """Alles wat een hub nodig heeft: eigen pagina's per soort, en wat van elders meeloopt."""
    if tab not in TAB or tab == "home":
        raise KeyError(tab)
    ps = paginas()
    eigen = [p for p in ps if p["tab"] == tab]
    ook = [p for p in ps if tab in p["ook"] and p["tab"] != tab]
    rijen = [r for r in matrix()["rijen"] if r["cellen"][tab]]
    uit = {"tab": TAB[tab], "soorten": SOORTEN,
           "groepen": [{"soort": s, "label": SOORTEN[s],
                        "paginas": [p for p in eigen if p["soort"] == s]}
                       for s in SOORTEN if any(p["soort"] == s for p in eigen)],
           "ook": ook,
           "gebruikt": rijen,
           "labels": {"modellen": MODELLEN, "bronnen": BRONNEN,
                      "kennis": {k: v["label"] for k, v in KENNIS.items()},
                      "tabs": {t["id"]: t["label"] for t in TABS}}}
    if tab == "kennis":
        groepen = []
        for thema in ["overstijgend", *THEMAS]:
            items = [{"id": k, **v} for k, v in KENNIS.items() if v["thema"] == thema]
            for it in items:
                it["paginas"] = [{"pad": p["pad"], "titel": p["titel"], "tab": p["tab"]}
                                 for p in ps if it["id"] in p["kennis"]]
            groepen.append({"thema": thema,
                            "label": ("Thema-overstijgend (VTH)" if thema == "overstijgend"
                                      else TAB[thema]["label"]),
                            "items": items})
        uit["kennis_per_thema"] = groepen
    return uit


def overzicht() -> dict:
    return {"tabs": TABS, "soorten": SOORTEN, "paginas": paginas(), "matrix": matrix(),
            "telling": telling(), "gepland": GEPLAND,
            "kennis": KENNIS, "modellen": MODELLEN, "bronnen": BRONNEN}


# -- de hoofdbalk ------------------------------------------------------------------------------

# Pagina's die het hele scherm zelf indelen; daar zou een extra balk de layout breken.
ZONDER_BALK = {"/semantiek", "/waterpresentatie", "/docs", "/redoc"}
# Water heeft een eigen dossierbalk (water_hub.subnav_html), die blijft daar de subtabs.
_ZONDER_SUBTABS = {"home", "water"}


def subtabs(tab: str) -> list[dict]:
    """De eigen pagina's van een tab, gegroepeerd in de volgorde van SOORTEN.

    Leeg als er niets te kiezen valt: bij home, bij water (eigen balk) en bij een tab met maar
    één pagina.
    """
    eigen = [p for p in _EIGEN if p["tab"] == tab]
    if tab in _ZONDER_SUBTABS or len(eigen) < 2:
        return []
    volgorde = list(SOORTEN)
    return sorted(eigen, key=lambda p: volgorde.index(p["soort"]))


def _subtabs_html(tab: str, pad: str) -> str:
    rij = subtabs(tab)
    if not rij:
        return ""
    huidig = ' class="actief" aria-current="page"'
    delen = [f'<a href="{escape(TAB[tab]["pad"])}"{huidig if pad == TAB[tab]["pad"] else ""}>'
             f'Overzicht</a>']
    # Een groep blijft bij elkaar: de rij breekt tussen groepen, niet na een losse groepskop.
    for soort in dict.fromkeys(p["soort"] for p in rij):
        links = "".join(f'<a href="{escape(p["pad"])}"{huidig if pad == p["pad"] else ""}>'
                        f'{escape(p["label"])}</a>' for p in rij if p["soort"] == soort)
        delen.append(f'<span class="g"><span class="grp">{escape(SOORT_KORT[soort])}</span>'
                     f'{links}</span>')
    return (f'<nav class="lsb" aria-label="Binnen {escape(TAB[tab]["label"])}">'
            + "".join(delen) + "</nav>")


_BALK_CSS = (
    "#lab-hoofdbalk{all:initial;display:block;background:#05080e;border-bottom:1px solid #1a3a5c;"
    "font-family:'Segoe UI',system-ui,sans-serif;position:relative;z-index:50}"
    "#lab-hoofdbalk .lhb{display:flex;align-items:center;gap:4px;flex-wrap:wrap;max-width:74rem;"
    "margin:0 auto;padding:5px 14px}"
    "#lab-hoofdbalk a{font-size:12.5px;color:#8aa0b2;text-decoration:none;padding:4px 10px;"
    "border-radius:12px;border:1px solid transparent;line-height:1.4}"
    "#lab-hoofdbalk a:hover{color:#2ecc8f;border-color:#1a3a5c}"
    "#lab-hoofdbalk a.actief{color:#2ecc8f;border-color:#26a69a;background:rgba(46,204,143,.08)}"
    "#lab-hoofdbalk .merk{font-weight:700;color:#2ecc8f;margin-right:6px}"
    "#lab-hoofdbalk .sep{width:1px;height:16px;background:#1a3a5c;margin:0 6px}"
    "#lab-hoofdbalk .lsb{display:flex;align-items:center;gap:2px 3px;flex-wrap:wrap;max-width:74rem;"
    "margin:0 auto;padding:3px 14px 6px;border-top:1px solid #0f2236}"
    "#lab-hoofdbalk .lsb a{font-size:12px;padding:2px 9px}"
    "#lab-hoofdbalk .lsb .g{display:inline-flex;align-items:center;gap:3px;flex-wrap:nowrap}"
    "#lab-hoofdbalk .lsb .grp{font-size:10.5px;text-transform:uppercase;letter-spacing:.6px;"
    "color:#5b7385;margin:0 2px 0 12px}"
    "@media (max-width:640px){#lab-hoofdbalk .lsb{flex-wrap:nowrap;overflow-x:auto;"
    "scrollbar-width:none}#lab-hoofdbalk .lsb a,#lab-hoofdbalk .lsb .g{flex:none}}"
)


def hoofdbalk_html(pad: str) -> str:
    actief = tab_van(pad)
    delen = ['<a class="merk" href="/" title="LeefomgevingLab, home">LeefomgevingLab</a>']
    vorige = None
    for t in TABS:
        if t["id"] == "home":
            continue
        if vorige and t["groep"] != vorige:
            delen.append('<span class="sep" aria-hidden="true"></span>')
        vorige = t["groep"]
        cls = ' class="actief" aria-current="true"' if t["id"] == actief else ""
        delen.append(f'<a href="{escape(t["pad"])}"{cls}>{escape(t["label"])}</a>')
    sub = _subtabs_html(actief, pad) if actief else ""
    return (f'<div id="lab-hoofdbalk"><style>{_BALK_CSS}</style>'
            f'<nav class="lhb" aria-label="Hoofdindeling">{"".join(delen)}</nav>{sub}</div>')


_BODY = re.compile(rb"<body[^>]*>", re.IGNORECASE)


def met_hoofdbalk(html: bytes, pad: str) -> bytes:
    """Zet de hoofdbalk direct na <body>. Eén keer: een pagina die hem al heeft blijft gelijk."""
    if pad in ZONDER_BALK or b'id="lab-hoofdbalk"' in html:
        return html
    m = _BODY.search(html)
    if not m:
        return html
    return html[:m.end()] + hoofdbalk_html(pad).encode() + html[m.end():]
