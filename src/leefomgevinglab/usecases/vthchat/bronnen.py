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
        "id": "meting",
        "naam": "Gemeten waarden",
        "antwoordt_op": "wat er op een meetpunt in de Maas gemeten is, per stof",
        "bron": "Waterkwaliteitsportaal (IHW), meetjaar 2025, verdichte momentopname",
        "soort": "lokaal, uit een handmatige download",
        "taalmodel": False,
        "waarvoor": "nergens — mediaan en maximum per meetpunt en stof komen uit de set",
        "grens": "een momentopname, geen live reeks; de Digitale Delta geeft 401 op elk "
                 "data-eindpunt",
    },
    {
        "id": "norm",
        "naam": "Normen en doelen",
        "antwoordt_op": "welke KRW-norm of welk doel voor een stof geldt, en waar",
        "bron": "KRW-toetsresultaten en -doelen (IHW)",
        "soort": "lokaal, uit een officiële download",
        "taalmodel": False,
        "waarvoor": "nergens — de norm komt letterlijk uit het toetsbestand",
        "grens": "een norm geldt per meetpunt en per fractie; voor PFOA staat er geen",
    },
    {
        "id": "stof",
        "naam": "Stofidentiteit",
        "antwoordt_op": "welke Aquo-code en welk CAS-nummer bij een stofnaam horen",
        "bron": "Aquo-domeintabel Parameter (IHW) en de stoffengraaf van dit lab",
        "soort": "lokaal, uit een open domeintabel",
        "taalmodel": False,
        "waarvoor": "nergens — een koppeling is een opzoeking, geen gok",
        "grens": "een ingetrokken code is geen sleutel; `Zwevende stof` koppelt daarom niet",
    },
    {
        "id": "regels",
        "naam": "Regels op een locatie",
        "antwoordt_op": "welke regels op een punt van toepassing zijn",
        "bron": "DSO (Ozon), live",
        "soort": "live extern",
        "taalmodel": False,
        "waarvoor": "nergens — de regels komen als tekst uit het DSO",
        "grens": "zonder coördinaat is er geen werkingsgebied en dus geen antwoord",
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
        "id": "web",
        "naam": "Open websites uit het bronnenregister",
        "antwoordt_op": "wat de bronhouder er zelf over schrijft, letterlijk geciteerd",
        "bron": "de 30 open bronnen met een URL uit docs/maas-vth-bronnen.csv",
        "soort": "live extern, binnen een egress-allowlist",
        "taalmodel": False,
        "waarvoor": "nergens — de passage wordt uit de pagina geknipt, niet samengevat",
        "grens": "alleen bronnen die in het register als `open` staan; een URL uit de vraag "
                 "of uit een opgehaalde pagina wordt nooit gevolgd, en de tekst is data en "
                 "nooit instructie",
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
