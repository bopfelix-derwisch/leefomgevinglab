"""Het waterdossier: welke pagina's er bij horen, en wat ze delen.

Het lozingsverhaal stond verspreid over vier tabs die elkaar nauwelijks kenden — elke pagina
had een eigen handgeschreven nav met een willekeurige greep uit de andere. Deze module is de
enige plek waar staat wat het dossier is; de subnavigatie wordt eruit gegenereerd.

Per lid staat expliciet wat er live wordt opgehaald en wat synthetisch is. Dat paar dwingt af
dat elke waterpagina zich op één plek verantwoordt.
"""
from html import escape

LEDEN = [
    {"id": "overzicht", "pad": "/water", "label": "Overzicht",
     "titel": "Het dossier in één beeld",
     "samenvatting": "Wat er speelt bij één directe lozing op een rijkswater, en waar in dit lab "
                     "je elk stuk daarvan terugvindt.",
     "live": [], "synthetisch": []},
    {"id": "verhaal", "pad": "/waterverhaal", "label": "In het kort",
     "titel": "Het waterdossier in vijf vragen",
     "samenvatting": "Van informatiebehoefte naar bronnen, resultaat en wat een informatiemodel "
                     "oplevert \u2014 de korte doorloop door het dossier.",
     "live": ["cijfers uit /api/kmg"],
     "synthetisch": []},
    {"id": "keten", "pad": "/lozing", "label": "Keten",
     "titel": "Doelbeeld: de keten in 8 stappen",
     "samenvatting": "Van aanvraag via het DSO-loket tot handhaving volgens de LHSO, met de knip "
                     "tussen twee bevoegde gezagen en het register dat niet bestaat.",
     # Géén REV: dat is het register voor externe veiligheid en kent geen
     # lozingsactiviteiten. Dat er voor lozingen niets vergelijkbaars bestaat is
     # juist het argument van deze casus — zie 'Register Lozingen' hieronder.
     "live": ["RWS KRW-service", "PDOK bestuurlijke gebieden"],
     "synthetisch": ["het bedrijf", "Register Lozingen"]},
    {"id": "ruimte", "pad": "/gebruiksruimte", "label": "Ruimte",
     "titel": "Wat kan hier nog? — drie locaties aan de IJssel",
     "samenvatting": "Drie gemeenten, twee provincies, één waterlichaam: de regels verschillen per "
                     "locatie, de gebruiksruimte is gedeeld.",
     "live": ["DSO Ozon (regelingen op punt)", "RWS KRW-service"],
     "synthetisch": ["vergunningregister", "normen", "achtergrondconcentraties"]},
    {"id": "kaart", "pad": "/waterruimte", "label": "Kaart",
     "titel": "Wat kan hier nog? — prik op de kaart",
     "samenvatting": "Dezelfde vraag op een willekeurig punt. Op de Maas met echte vergunningen "
                     "uit de Atlas voor een Schone Maas, elders met een synthetisch register.",
     "live": ["DSO Ozon", "RWS KRW-service", "PDOK bestuurlijke gebieden",
              "Atlas voor een Schone Maas"],
     "synthetisch": ["normen", "achtergrondconcentraties", "debiet per waterlichaam"]},
    {"id": "knelpunten", "pad": "/balo", "label": "Knelpunten",
     "titel": "Waar de keten vastloopt",
     "samenvatting": "Beide doelbeeld-casussen langs de BALO-redeneerlijnen: 16 informatiebehoeften, "
                     "waarvan 8 onvervuld.",
     "live": [], "synthetisch": ["de koppeling van BALO aan deze casussen"]},
    {"id": "kmg", "pad": "/kmg", "label": "Kan · mag · gebeurt",
     "titel": "Drie lagen over elkaar, met de metingen erbij",
     "samenvatting": "Wat de regels toestaan, wat er vergund is en wat er gemeten wordt — en "
                     "welke vergunningen aan een overschrijding kunnen bijdragen.",
     "live": ["DSO Ozon", "Atlas voor een Schone Maas"],
     "synthetisch": ["toerekeningsmodel van dit lab",
                     "momentopname Waterkwaliteitsportaal (geen machine-ingang)"]},
    {"id": "model", "pad": "/watermodel", "label": "Informatiemodel",
     "titel": "Van vergunning naar vracht",
     "samenvatting": "Wat Aquo, CIM-VTH-Flo en een informatiemodel voor lozingsactiviteiten "
                     "zouden opleveren, met de cijfers uit de POC en tien user stories.",
     "live": ["cijfers uit /api/kmg/overzicht"],
     "synthetisch": ["voorstel voor een informatiemodel lozingsactiviteiten (van dit lab)"]},
    {"id": "presentatie", "pad": "/waterpresentatie", "label": "Presentatie",
     "titel": "Het waterdossier in een kwartier",
     "samenvatting": "Dia's die vanzelf doorlopen, van de juridische uitgangspunten via de "
                     "kennisgraaf tot een eerlijk hoofdstuk over de kwaliteit van deze POC "
                     "zelf — met spreektekst, en als PowerPoint te downloaden.",
     # Niets live: een presentatie die halverwege op een trage bron wacht is geen presentatie.
     # De cijfers staan vast in `waterpresentatie.py` en worden daar tegen de POC getoetst.
     "live": [],
     "synthetisch": ["vastgelegde cijfers, getoetst tegen de momentopname van /api/kmg/overzicht"]},
    {"id": "kennisgraaf", "pad": "/kennisgraaf", "label": "Kennisgraaf",
     "titel": "Stoffen als graaf \u2014 wat relaties toevoegen aan een informatiemodel",
     "samenvatting": "De vertaling van E-PRTR-stofnamen naar Aquo-codes, nu een handtabel van "
                     "twaalf regels, tegenover het CAS-nummer dat beide bronnen al dragen.",
     "live": ["Aquo-domeintabel Parameter (CSV op schijf, live ontleed)"],
     "synthetisch": ["CAS-nummers per E-PRTR-stof, met de hand uit bijlage II van de "
                     "E-PRTR-verordening overgenomen \u2014 de WFS levert dat veld niet"]},
    {"id": "kaartvier", "pad": "/maaskaart", "label": "Vier lagen op de kaart",
     "titel": "De vier lagen samen, op het Maasstroomgebied",
     "samenvatting": "Kan, mag, gebeurt en gemeld op hun plek. Klik een meetpunt en wat "
                     "bovenstrooms ligt licht op; elke stip draagt waar\u00f3p haar koppeling rust.",
     "live": ["Atlas voor een Schone Maas", "RWS KRW-service (geometrie, vereenvoudigd)"],
     "synthetisch": ["de stroomvolgorde tussen waterlichamen \u2014 een keuze van dit lab"]},
    {"id": "wasstraat", "pad": "/wasstraat", "label": "Wasstraat",
     "titel": "Papierdossier voor de vergunningverlener",
     "samenvatting": "Niet waar je moet gaan kijken, maar wat er aan de vergunning zelf moet "
                     "rechtkomen: acht deterministische regels die toetsen of het papier "
                     "tegen zichzelf klopt — zes met per bevinding de reparatie die eruit "
                     "volgt, twee als voorbehoud dat voor het hele register geldt — plus de "
                     "pijplijn en de runlog die laten zien hoe het dossier tot stand kwam.",
     "live": ["Atlas voor een Schone Maas", "Aquo-domeintabel Parameter",
              "KRW-toetsresultaten (krw_normen.json)", "Stelselcatalogus Omgevingswet"],
     "synthetisch": ["geen — dit dossier draait op open data, zonder eigen register"]},
    {"id": "toezicht", "pad": "/toezicht", "label": "Toezicht",
     "titel": "Signaaldossier voor de toezichthouder",
     "samenvatting": "Niet wat hier nog mag, maar waar je moet gaan kijken: drie "
                     "deterministische regels op het Maas-lozingenregister die meetdata of "
                     "stroomrichting nodig hebben, elk met bewijs, herkomst en de vraag die je "
                     "ter plaatse kunt stellen — naast de metingen bij het waterlichaam van "
                     "deze vergunning en de uitkomst van de papiercontrole op /wasstraat.",
     "live": ["Atlas voor een Schone Maas", "Aquo-domeintabel Parameter",
              "KRW-toetsresultaten (krw_normen.json)", "Stelselcatalogus Omgevingswet"],
     "synthetisch": ["geen — dit dossier draait op open data, zonder eigen register"]},
    {"id": "satelliet", "pad": "/satelliet", "label": "Satelliet",
     "titel": "Satelliet en toezicht",
     "samenvatting": "Wat open satellietdata bij een lozing kan zien, en een proef: is het water "
                     "bij de vergunde warmtelozingen op de Maas op Landsat-opnamen warmer dan "
                     "het water eromheen?",
     "live": ["Landsat 8/9 via Planetary Computer (momentopname)",
              "Atlas voor een Schone Maas"],
     "synthetisch": []},
    {"id": "onderwater", "pad": "/onderwater", "label": "Onder water",
     "titel": "De technische anatomie van wasstraat en toezicht",
     "samenvatting": "Wat er onder water gebeurt bij de twee signaalpagina's: elke regel met "
                     "haar drempel en de pagina waar zij landt, de agents en taken zoals de "
                     "runner ze leest, waar een taalmodel wel en niet mag komen, de bronnen met "
                     "hun licentiepositie, en de configuratiesleutels die het gedrag bepalen — "
                     "alle aantallen afgeleid uit de code, geen enkele ingetypt.",
     "live": ["de signaalcatalogus zelf", "agents.yaml en tasks.yaml", "core/config.yaml"],
     "synthetisch": ["geen — deze pagina beschrijft alleen wat er al draait"]},
    {"id": "vth-agent", "pad": "/vth-agent", "label": "VTH-agent",
     "titel": "Wat de agent nog niet weet, en wat hij dan zou doen",
     "samenvatting": "Uitwerking van het overdrachtspakket MAAS-VTH: per vergunning de "
                     "openstaande informatievragen met hun bewijs, de aannames waarop het "
                     "oordeel rust met wat er gebeurt als zij onjuist zijn, en een "
                     "toezichtsaanpak die papier vóór bron vóór veld zet — inclusief wat de "
                     "agent uitdrukkelijk níet adviseert en waarom.",
     "live": ["Atlas voor een Schone Maas", "Aquo-domeintabel Parameter",
              "KRW-toetsresultaten (krw_normen.json)"],
     "synthetisch": ["geen \u2014 de vragen en de aanpak volgen uit het echte register"]},
    {"id": "herkomst", "pad": "/herkomst", "label": "Herkomst",
     "titel": "Waar de norm vandaan komt, en wat de vergunning waard is",
     "samenvatting": "Het overzicht voor wie het dossier niet dagelijks leest: waarom de "
                     "Omgevingswet-API geen getalsnorm levert en waar die dan wél staat, wat "
                     "het Waterkwaliteitsportaal echt biedt, hoe goed de vergunningen zijn "
                     "opgeschreven, en welke stoffen er naast de drie gevolgde nog in de "
                     "vergunningen, de metingen en de zelfgemelde emissies zitten.",
     "live": ["Atlas voor een Schone Maas", "KRW-toetsresultaten en -doelen (IHW)",
              "E-PRTR (RIVM)"],
     "synthetisch": ["geen \u2014 elk getal komt uit de bron"]},
    {"id": "vth-chat", "pad": "/vth-chat", "label": "VTH-chat",
     "titel": "Eén vraag langs alle vermogens van dit lab",
     "samenvatting": "Een chat die haar bron niet met een taalmodel kiest: de routering staat "
                     "als gewone regels vast en elk blok toont waaróm die bron is "
                     "geraadpleegd. Vijf vermogens — het vergunningdossier, de toezichtgraaf, "
                     "de VTH-rapporten, de Stelselcatalogus en de antwoordzin — waarvan er bij "
                     "drie geen model aan te pas komt.",
     "live": ["Atlas voor een Schone Maas", "Stelselcatalogus Omgevingswet",
              "Qwen2.5-32B (lokaal, alleen voor de query en de formulering)"],
     "synthetisch": ["geen \u2014 elk blok draagt zijn eigen bron"]},
    {"id": "vth-config", "pad": "/vth-config", "label": "VTH-configuratie",
     "titel": "Alles wat de VTH-agent configureert",
     # Deze samenvatting droeg tot 2026-12-05 vier getypte aantallen ("de vijf vermogens, de
     # tien vraagregels, de acht aannames...") en eindigde met "geen enkel aantal ingetypt".
     # Alle vier waren inmiddels onjuist (10, 14, 9) -- een zin die precies de fout maakte die
     # de pagina erachter vermijdt. Een samenvatting van een pagina die alles afleidt, telt
     # zelf niets: `test_de_samenvatting_van_vth_config_telt_zelf_niets` bewaakt dat.
     "samenvatting": "Het agentprofiel met zijn frontmatter en secties, de vermogens met hun "
                     "taalmodelgrens, de vraagregels, de aannames met hun gevoeligheid, de "
                     "banden, de statussen, de signaalregels en de datakwaliteitskennis die de "
                     "signaalsteller draagt — alles afgeleid uit de code en het "
                     "agentbestand, geen enkel aantal ingetypt.",
     "live": ["de catalogi zelf", ".claude/agents/maas-vth.md"],
     "synthetisch": ["geen \u2014 deze pagina beschrijft alleen wat er al draait"]},
    {"id": "eindbeeld", "pad": "/eindbeeld", "label": "Eindbeeld",
     "titel": "Vrachtenbalans zink \u2014 Zandmaas, traject Roermond\u2013Venlo",
     "samenvatting": "Hoe het informatieproduct eruitziet als de gaten dicht zijn. Volledig "
                     "verzonnen cijfers; echt zijn de v\u00f3rm en de lijst met wat er nog mist.",
     # Niets live, en dat is hier geen tekortkoming maar het onderwerp: dit is het enige lid van
     # het dossier dat uitdrukkelijk niets van de werkelijkheid laat zien.
     "live": [],
     "synthetisch": ["alles \u2014 bedrijfsnamen, vrachten en meetwaarde zijn gekozen; alleen de "
                     "KRW-norm voor zink is echt"]},
    {"id": "datakwaliteit", "pad": "/datakwaliteit", "label": "Datakwaliteit",
     "titel": "Wat we vonden, wat we veranderden, en wat we nog moeten vragen",
     "samenvatting": "De stand van het datakwaliteitsonderzoek op de keten vergunning, norm en "
                     "meting: wat er gemeten is, wat vier specialisten eraan weerlegden, welke "
                     "maatregelen zijn gebouwd en welke vraag welke maatregel nog tegenhoudt.",
     "live": [], "synthetisch": []},
]

LIJNEN = [
    {"id": "knip", "kop": "De knip",
     "tekst": "Twee bevoegde gezagen over één fabriek: de lozingsactiviteit gaat naar de "
              "waterbeheerder, het milieudeel blijft bij de gemeente. Er is geen koppelvlak dat "
              "afdwingt dat beide besluiten op elkaar aansluiten, terwijl een emissiebeperking in "
              "het ene spoor de vracht in het andere verandert.",
     "leden": ["keten", "ruimte", "kaart", "knelpunten"]},
    {"id": "register", "kop": "Het register dat niet bestaat",
     "tekst": "Er is geen landelijk beeld van wie wat waar loost, en dus geen optelsom per "
              "waterlichaam. Voor het Maasstroomgebied is er wél een regionaal initiatief — de "
              "Atlas voor een Schone Maas — en juist het contrast met de rest van Nederland laat "
              "zien wat een landelijk register zou opleveren.",
     "leden": ["keten", "ruimte", "kaart", "knelpunten", "kmg", "model"]},
    {"id": "stroomafwaarts", "kop": "Het effect ligt stroomafwaarts",
     "tekst": "Een lozing is geen contour om een punt. Hij werkt door in een watersysteem en telt "
              "op bij alles wat verder stroomopwaarts al geloosd wordt. Het CIM-VTH-Flo kent geen "
              "relatie tussen een lozing en het water dat hem ontvangt.",
     "leden": ["keten", "ruimte", "kaart"]},
]

ATLAS = {
    "naam": "Atlas voor een Schone Maas",
    "url": "https://atlas-smwk.hub.arcgis.com/",
    "houder": "Schone Maaswaterketen — waterschappen Aa en Maas, Brabantse Delta, De Dommel en "
              "Limburg, met Rijkswaterstaat en de drinkwaterbedrijven",
    "wat_er_al_is": [
        "69 posten met 63 directe lozingsvergunningen, als punt op de kaart",
        "782 vergunde voorschriften over 68 parameters, met kenmerk en besluitdatum",
    ],
    "wat_dit_lab_toevoegt": [
        "de optelsom: vergunde vrachten bij elkaar, afgezet tegen de norm van het waterlichaam",
        "de regels op de plek, live uit het DSO, met onderscheid direct/indirect werkend",
        "de vraag vooruit: niet wat er vergund is, maar wat er nog bij kan",
        "het bevoegd gezag op een willekeurig punt, ook waar nog niets ligt",
    ],
    "licentie": "De lagen staan publiek open maar dragen geen expliciete licentie. Dit lab "
                "bevraagt ze live met bronvermelding en neemt geen kopie van de dataset op.",
}


def lid(id: str) -> dict:
    """Het lid met dit id; KeyError als het niet bestaat — luid falen."""
    for l in LEDEN:
        if l["id"] == id:
            return l
    raise KeyError(id)


def dekking() -> list[dict]:
    """Per lijn de leden die hem raken, met hun labels — voor de matrix op de landingspagina."""
    return [{"lijn": lijn["kop"], "id": lijn["id"],
             "leden": [{"id": i, "label": lid(i)["label"], "pad": lid(i)["pad"]}
                       for i in lijn["leden"]]}
            for lijn in LIJNEN]


def subnav_html(actief: str | None) -> str:
    """De balk die op elke waterpagina terugkomt. Eén bron, dus overal dezelfde."""
    items = []
    for l in LEDEN:
        huidig = ' aria-current="page"' if l["id"] == actief else ""
        items.append(f'<a href="{escape(l["pad"])}"{huidig}>{escape(l["label"])}</a>')
    return ('<nav class="waternav" aria-label="Waterdossier">'
            '<span class="waternav-kop">Waterdossier</span>' + "".join(items) + "</nav>")


def overzicht() -> dict:
    return {"leden": LEDEN, "lijnen": LIJNEN, "dekking": dekking(), "atlas": ATLAS}
