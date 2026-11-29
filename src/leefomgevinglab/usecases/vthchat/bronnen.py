"""Welke vermogens de VTH-chat heeft, en wat elk ervan wél en niet kan.

Dit is het register dat `/vth-config` toont en dat `intenties.py` aanroept. Eén lijst, want een
chat die niet kan zeggen wáárlangs zij aan haar antwoord komt, is in dit domein onbruikbaar —
het agentprofiel noemt dat als eis, en dit lab hanteert het al op `/wasstraat` en `/onderwater`.

**Twee velden dragen de hele verantwoording.** `taalmodel` zegt of er in dít vermogen een model
aan te pas komt, en `waarvoor` zegt waaraan dan precies. Bij drie van de vijf is het antwoord
"nergens": de treffers komen uit een index, een register of een opzoeking, en een model zou er
alleen onzekerheid aan toevoegen. Waar het model wél werkt, werkt het aan de *vorm* (een
query die daarna wordt gevalideerd, of een formulering die daarna wordt gecontroleerd) en
nooit aan het feit.
"""

#: De vermogens, in de volgorde waarin een antwoord ze toont: eigen register eerst, externe
#: opzoeking als laatste. Dezelfde rangorde als `toezicht.uitleg.zoek_bronnen`, en om dezelfde
#: reden: exacte structuurdata gaat voor op een vrije-tekst-zoekopdracht elders.
VERMOGENS = (
    {
        "id": "vergunning",
        "naam": "Vergunningdossier en VTH-advies",
        "antwoordt_op": "wat geldt er bij deze vestiging, wat weten we niet, en wat zou je doen",
        "bron": "Atlas voor een Schone Maas (live) via usecases/vthagent",
        "soort": "live extern register, lokaal afgeleid",
        "taalmodel": False,
        "waarvoor": "nergens — de vragen en de aanpak volgen uit deterministische regels",
        "grens": "geen oordeel over naleving; elk product is een concept",
    },
    {
        "id": "graaf",
        "naam": "Toezichtgraaf bevragen",
        "antwoordt_op": "tellingen en verbanden over het hele register",
        "bron": "lokale triple-store (~73.000 triples) via usecases/toezicht/vraag",
        "soort": "lokaal, opgebouwd uit de Atlas",
        "taalmodel": True,
        "waarvoor": "het schrijven van de SPARQL; de query wordt daarna door een "
                    "AST-validator gehaald en is op het scherm zichtbaar",
        "grens": "een geweigerde query levert nul rijen en wordt als geweigerd getoond",
    },
    {
        "id": "kennisbasis",
        "naam": "Kennisbasis VTH-rapporten",
        "antwoordt_op": "wat de Rli, de ILT, de Rekenkamer, de evaluatiecommissie en het "
                        "kabinet hierover schrijven",
        "bron": "vectorindex over vijf openbare rapporten van 2026",
        "soort": "lokaal, uit documenten op NVMe",
        "taalmodel": False,
        "waarvoor": "nergens — elke treffer is een letterlijke passage met bron en pagina",
        "grens": "een passage is geen juridisch oordeel en geen geldend recht",
    },
    {
        "id": "begrip",
        "naam": "Begrip opzoeken",
        "antwoordt_op": "wat een term betekent en waar zij juridisch vandaan komt",
        "bron": "Stelselcatalogus Omgevingswet (live)",
        "soort": "live extern",
        "taalmodel": False,
        "waarvoor": "nergens — de definitie komt letterlijk uit de catalogus",
        "grens": "de catalogus is normatief voor de term, niet voor het geval",
    },
    {
        "id": "samenvatting",
        "naam": "De antwoordzin",
        "antwoordt_op": "het bij elkaar brengen van wat de vermogens hierboven opleverden",
        "bron": "Qwen2.5-32B, lokaal",
        "soort": "lokaal taalmodel",
        "taalmodel": True,
        "waarvoor": "uitsluitend de formulering; valt de zin buiten de taalregel of mislukt "
                    "de aanroep, dan blijft de deterministische tekst staan",
        "grens": "voegt nooit een feit toe dat niet in de treffers staat",
    },
)

VERMOGEN_IDS = tuple(v["id"] for v in VERMOGENS)


def vermogen(id_: str) -> dict:
    for v in VERMOGENS:
        if v["id"] == id_:
            return v
    raise KeyError(f"onbekend vermogen: {id_}")


def met_taalmodel() -> tuple[str, ...]:
    """De vermogens waarin werkelijk een model draait. `/vth-config` leidt haar telling
    hieruit af en niemand typt dat getal."""
    return tuple(v["id"] for v in VERMOGENS if v["taalmodel"])
