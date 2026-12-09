"""IMGeluid en het geluidregister (CVGG) naast de vergunningkant: REV, rMBA en Digi-V.

**IMGeluid** is het informatiemodel van de Centrale Voorziening Geluidgegevens (CVGG), het
geluidregister onder de Omgevingswet dat het RIVM in opdracht van IenW beheert. Bronhouders
(rijk, provincies, gemeenten, waterschappen) leveren er geluidproductieplafonds (GPP),
basisgeluidemissies (BGE), monitoringresultaten en de brongegevens daarachter aan.

**Waar het model vandaan komt.** `imgeluid_model.json` is een momentopname van de vastgestelde
catalogus IMGeluid 4.0 op docs.geostandaarden.nl, uitgelezen met `imgeluid_parse.parse_catalogus`.
`tests/test_imgeluid_live.py` leidt het model opnieuw af en laat zien wanneer het verandert.

**Wat live is.** Alleen de openbare RSS-feed met publicaties van het register (hergebruik
toegestaan volgens de feed zelf). Die wordt hier gelezen en getoetst aan de waardelijsten van het
model. Er zijn geen uitleverbestanden gedownload en geen API's aangeroepen.

**Scheiding.** Wat in het model of de uitwisselstandaard staat (`img`, met veldnamen en
vindplaats) is na te slaan. Wat het lab erin leest (`observatie`, `BEVINDINGEN`) staat apart.
"""
import json
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
from defusedxml import ElementTree as DET

MODEL = json.loads((Path(__file__).parent / "imgeluid_model.json").read_text())
PEILDATUM = "2026-12-09"
CATALOGUS_URL = "https://docs.geostandaarden.nl/cvgg/def-im-img-20261015/"
FEED_URL = "https://www.geluidgegevens.nl/cvgg-filedownloads/api/geluidregister/rss/publicaties.xml"
FEED_TTL_S = 6 * 3600  # de feed zelf geeft <ttl>345</ttl> minuten

BRONNEN = {
    "img": {"naam": "IMGeluid 4.0", "soort": "informatiemodel (vastgesteld)",
            "houder": "RIVM (CVGG), gepubliceerd door Geonovum",
            "versie": "4.0, vastgesteld 15 oktober 2026",
            "vindplaats": "docs.geostandaarden.nl/cvgg/def-im-img-20261015",
            "rol": "het geluidregister: vastgestelde plafonds en emissies, de brongegevens "
                   "waarmee ze berekend zijn, en de monitoring daarvan"},
    "uitwissel": {"naam": "Uitwisselstandaard CVGG", "soort": "uitwisselafspraken",
                  "houder": "RIVM (CVGG)", "versie": "0.6, 1 juni 2022, status concept",
                  "vindplaats": "github.com/rivm-syso/CVGG (documenten)",
                  "rol": "hoe bronhouders aanleveren: per bronhouder en geluidbron, de hele "
                         "juridische toestand in één GML-bestand, identificatie en versies"},
    "feed": {"naam": "Geluidregister -- Publicaties", "soort": "RSS-feed (live)",
             "houder": "RIVM (CVGG)", "versie": "live gelezen, gecachet 6 uur",
             "vindplaats": "geluidgegevens.nl -- RSS-feed onder Uitleveren",
             "rol": "elke publicatie in het register: bronhouder, geluidbron, systematiek, "
                    "type aanlevering"},
}

VERSIES = {
    "vastgesteld": "IMGeluid 4.0 is vastgesteld op 15 oktober 2026.",
    "vaste_link": "De vaste link docs.geostandaarden.nl/cvgg/img/ toont nog versie 3.1.1 "
                  "(22 augustus 2024).",
    "verschil": "Tussen 3.1.1 en 4.0 verschilt de set objecttypen en attributen op één punt: "
                "4.0 voegt bij Basisgeluidemissieobject de relatie verslagBGE toe.",
}

# Wat er open is, en wat niet. 'niet_gedaan' zegt wat het lab bewust niet deed.
TOEGANG = {
    "api": "Eén API: de Validatie-API. Die controleert aanleverbestanden. Er is een API-sleutel "
           "voor nodig die een organisatie aanmaakt na inloggen met eHerkenning (niveau 3), en hij "
           "draait alleen op de oefenomgeving. Gegevens opvragen kan er niet mee.",
    "uitleveren": "Openbare downloads op geluidgegevens.nl, zonder inlog: samengestelde bestanden "
                  "(geluidaandachtsgebieden, akoestisch onderzoek, referentiepunten GPP, "
                  "monitoringsgegevens, BGE), losse bestanden per publicatie en een selectie op de "
                  "kaart. GML in een ZIP; voldoet een aanlevering niet aan IMGeluid, dan zit er een "
                  "validatiemeldingen.csv bij.",
    "rss": "Een open RSS-feed met de publicaties. De feed zegt zelf: iedere vorm van hergebruik "
           "is toegestaan.",
    "github": "Op github.com/rivm-syso/CVGG: de uitwisselstandaard, een toelichting, de "
              "validatieregels en voorbeeldbestanden voor IMGeluid 3.1 en 4.0.",
    "geen": "Geen WFS of OGC API. Het register is niet live per locatie te bevragen; PDOK heeft "
            "alleen het 3D-geluidmodel van het Kadaster.",
    "niet_gedaan": "Het lab heeft geen bestanden gedownload en geen API aangeroepen. Alleen de "
                   "RSS-feed wordt live gelezen.",
}

# Begrip voor begrip. 'velden' zijn Klasse.attribuut in de momentopname (objecttype of
# gegevensgroep); de test eist dat ze bestaan. 'koppelt' = kan via dit begrip een koppeling met
# de vergunningkant (REV, rMBA, Digi-V) gemaakt worden?
VERGELIJKING = [
    {"begrip": "Wie levert: bronhouder en bevoegd gezag",
     "img": "De bronhouder is het bevoegd gezag (uitwisselstandaard §3.1, p9). Zijn KvK-nummer zit "
            "in de identificatie van elk object: het lokaalID begint met dat nummer (§5.2, p16-17). "
            "Daarnaast bestaat de gegevensgroep HerkomstCollectie met bronhouder en leverancier "
            "als KvK-nummer, maar in de catalogus hangt die aan geen enkel objecttype.",
     "velden": ["HerkomstCollectie.bronhouder", "HerkomstCollectie.leverancier",
                "Geluidgegevenscollectie.identificatie"],
     "andere": "REV: bevoegdGezag is een keuzelijst van bestuurslagen en nergens verplicht. "
               "Digi-V: een eigen entiteit BevoegdGezag, zonder KvK-nummer of OIN.",
     "koppelt": "deels",
     "observatie": "IMGeluid heeft de hardste sleutel van de vier: een KvK-nummer in elke "
                   "identificatie. Maar de andere kant heeft hem niet, dus koppelen kan alleen "
                   "op naam."},
    {"begrip": "Het besluit",
     "img": "Een Documentverwijzing met type (besluit, melding of monitoringrapportage), naam, "
            "een verplichte link naar het document en de begindatum van de geldigheid. Een "
            "plafond verwijst naar 0 tot 3 besluiten; een windturbine heeft een eigen link naar "
            "de melding of het besluit.",
     "velden": ["Documentverwijzing.type", "Documentverwijzing.linkNaarDocument",
                "Documentverwijzing.datumBeginGeldigheid", "Geluidproductieplafondobject.besluit",
                "Windturbine.linkNaarDocument", "GeluidcontourSet.cumulatiebesluit"],
     "andere": "REV: een vergunningnummer, verplicht, maar een reden mag in de plaats komen. "
               "Digi-V: het besluit zelf, met versieketen. rMBA: geen besluit.",
     "koppelt": "deels",
     "observatie": "De link naar het gepubliceerde besluit is precies de gedeelde "
                   "besluitverwijzing die tussen REV en GIR ontbreekt. Het model schrijft alleen "
                   "geen vorm voor: het is een URI, geen identificatie."},
    {"begrip": "Het bedrijf of de inrichting",
     "img": "GeluidbronIndustrie is een bron 'binnen een inrichting of industrieterrein', maar "
            "heeft geen veld en geen relatie voor het bedrijf, de vestiging of de inrichting. Het "
            "enige wat erboven hangt is het industrieterrein, via het plafond.",
     "velden": ["GeluidbronIndustrie.geometrie", "GeluidproductieplafondobjectIndustrie.industrieterrein",
                "Terrein.naam"],
     "andere": "REV: de inrichting, met KvK-nummer in 2 objecttypen. Digi-V: het bedrijf, KvK "
               "optioneel. rMBA: de uitvoering van een activiteit door een bedrijf.",
     "koppelt": "nee",
     "observatie": "Industriegeluid zonder bedrijf. Een geluidbron in het register is alleen "
                   "via de kaart aan een vergunning te koppelen."},
    {"begrip": "De activiteit",
     "img": "De waardelijst Geluidbron kent 10 domeinen (rijksweg tot schiet- of springterrein). "
            "Dat is de soort geluidbron, geen milieubelastende activiteit.",
     "velden": ["Geluidgegevenscollectie.geluidbron", "Geluidgegevenscollectie.systematiek"],
     "andere": "REV: idActiviteitTR, 30 vaste waarden. rMBA: de MBA uit het Bal.",
     "koppelt": "nee",
     "observatie": "Twee indelingen die elkaar niet raken: geluid ordent naar bron en "
                   "systematiek, de vergunningkant naar activiteit."},
    {"begrip": "De norm",
     "img": "Het geluidproductieplafond is een getal: dB Lden met één decimaal, voor industrie "
            "ook Lnight. Tijdelijke ontheffing en vrijstelling hebben een eigen waarde en "
            "datums. De basisgeluidemissie is ook een getal.",
     "velden": ["Geluidproductieplafondobject.geluidproductieplafond",
                "Geluidproductieplafondobject.tijdelijkeOntheffingswaarde",
                "Geluidproductieplafondobject.beginVrijstelling",
                "GeluidproductieplafondobjectIndustrie.geluidproductieplafondLnight",
                "Basisgeluidemissieobject.basisgeluidemissiewaarde"],
     "andere": "Digi-V: emissie- en immissiegegevens bij een voorschrift als vrije tekst. "
               "REV: geen geluid.",
     "koppelt": "nee",
     "observatie": "Hier is de norm wel gestructureerd, en dat kan omdat het plafond een "
                   "omgevingswaarde is op een vast referentiepunt. Een vergunningvoorschrift "
                   "voor geluid heeft die vorm (nog) niet."},
    {"begrip": "Locatie",
     "img": "Elk inhoudelijk object heeft geometrie, vaak 2.5D: het referentiepunt van een "
            "plafond is een punt met hoogte, een industriebron een multipunt, een "
            "aandachtsgebied een multivlak.",
     "velden": ["Geluidproductieplafondobject.geometrieReferentiepunt",
                "Geluidaandachtsgebied.geometrie", "Industrieterrein.geometrie"],
     "andere": "REV: geometrie in 27 van de 44 objecttypen. Digi-V: geen geometrie.",
     "koppelt": "deels",
     "observatie": "Ruimtelijk koppelen met het REV kan; met Digi-V niet, want daar ligt de "
                   "vergunning nergens."},
    {"begrip": "Historie",
     "img": "Elk object heeft een versienummer in zijn identificatie, verplicht vanaf de tweede "
            "versie, voor formele historie (§5.2, p17). Een collectie heeft tijdstipRegistratie "
            "en eindRegistratie. Een aanlevering vervangt de hele juridische toestand; de oude "
            "blijft bewaard (§3.2, p9-10).",
     "velden": ["Geluidgegevenscollectie.tijdstipRegistratie",
                "Geluidgegevenscollectie.eindRegistratie", "Geluidgegevenscollectie.identificatie"],
     "andere": "Digi-V: een versieketen per voorschrift (Lineage, Vorig, Volgend). REV: alleen "
               "een registratietijdstip in de WFS, niet in het schema.",
     "koppelt": "nee",
     "observatie": "Drie registers, drie manieren van historie, geen gedeelde sleutel om de "
                   "versies op elkaar te leggen."},
    {"begrip": "Toezicht: monitoring",
     "img": "Een Monitoringresultaat legt per jaar de monitoringwaarde vast bij het gemonitorde "
            "plafond of de basisgeluidemissie, met een verwijzing naar het monitoringsverslag. "
            "Het verwijst naar de juiste versie van het plafond (§5.2, p17).",
     "velden": ["Monitoringresultaat.monitoringwaarde", "Monitoringresultaat.gemonitordObject",
                "Monitoringresultaat.verslagMonitoring", "MonitoringresultaatIndustrie.monitoringwaardeLnight"],
     "andere": "REV en rMBA: geen naleving. GIR: het toezicht, in een eigen model naast de "
               "vergunning.",
     "koppelt": "deels",
     "observatie": "IMGeluid draagt in één model de vastgestelde norm én de naleving ervan. "
                   "Dat is precies wat de vergunningkant (REV) en de toezichtkant (GIR) nu "
                   "uit elkaar halen."},
]

# Wat dit lab ermee kan. status: live (staat er), volgende (concreet uitvoerbaar), idee.
TOEPASSINGEN = [
    {"kop": "De registerfeed tegen het model", "status": "live",
     "tekst": "Elke publicatie uit de RSS-feed getoetst aan de waardelijsten Geluidbron, "
              "Systematiek en Gegevenscollectietype. Staat op deze pagina."},
    {"kop": "De meting naast het register", "status": "live",
     "tekst": "Op de geluidspagina staat nu wat het register bij een meting kan zeggen, en "
              "waarom een gemeten waarde niet tegen een plafond te toetsen is."},
    {"kop": "Referentiepunten en aandachtsgebieden bij de meetlocatie", "status": "volgende",
     "tekst": "De uitleverbestanden 'referentiepunten GPP' en 'geluidaandachtsgebieden' "
              "downloaden (GML) en bij de meetlocatie het dichtstbijzijnde plafond en het "
              "aandachtsgebied tonen. Dat vervangt de geluidkaarten-WFS in "
              "03_fetch_external.py, die bij PDOK niet bestaat. Een download is een stap die "
              "jij moet goedkeuren."},
    {"kop": "Van windturbine naar besluit", "status": "idee",
     "tekst": "Windturbine.linkNaarDocument is de enige directe brug van een geluidbron naar "
              "een vergunningsdocument. Nagaan waar die links naartoe wijzen laat zien of het "
              "register de vergunning echt kan vinden."},
    {"kop": "Validatieregels als datakwaliteitscasus", "status": "idee",
     "tekst": "De CVGG-validatieregels op GitHub naast de kwaliteitsmeting van de REV-WFS: "
              "welke regels vangt een register af bij aanlevering, en welke niet."},
    {"kop": "Industriegeluid aan de vergunning", "status": "idee",
     "tekst": "Geluidbronnen op een industrieterrein ruimtelijk naast REV-inrichtingen en "
              "Digi-V-geluidvoorschriften. Laat zien hoe ver je komt met alleen geometrie."},
]

BEVINDINGEN = [
    {"kop": "Het KvK-nummer zit in de identificatie",
     "tekst": "Elk object draagt het KvK-nummer van de bronhouder in zijn lokaalID. Dat is een "
              "hardere sleutel dan het REV (bestuurslaag) en Digi-V (naam) hebben. Hij zit "
              "alleen in de identificatie, niet in een eigen veld: HerkomstCollectie hangt in de "
              "catalogus nergens aan."},
    {"kop": "De norm is een getal",
     "tekst": "Plafond, ontheffing en basisgeluidemissie zijn getallen in dB met één decimaal. "
              "In Digi-V staat een emissienorm bij een voorschrift als vrije tekst."},
    {"kop": "Norm en naleving in één model",
     "tekst": "Plafond en monitoringresultaat staan in hetzelfde model, met een verwijzing naar "
              "de juiste versie. De vergunning- en toezichtstandaard voor milieu splitsen dat."},
    {"kop": "Geen bedrijf in het model",
     "tekst": "Industriegeluid hangt aan een industrieterrein, niet aan een inrichting of "
              "bedrijf. Koppelen aan de vergunning kan alleen ruimtelijk."},
    {"kop": "Open, maar niet bevraagbaar",
     "tekst": "Downloads en een RSS-feed zijn openbaar. Een API om gegevens op te vragen is er "
              "niet; de enige API valideert aanleveringen."},
    {"kop": "Documentatie loopt achter",
     "tekst": "De vaste link naar IMGeluid toont nog 3.1.1, terwijl 4.0 is vastgesteld. De "
              "uitwisselstandaard is versie 0.6 uit 2022, met status concept."},
]

# Voor de geluidspagina: drie soorten getallen die op elkaar lijken.
METING_NAAST_REGISTER = [
    {"wat": "Gemeten", "bron": "eigen sensor",
     "maat": "dB(A) over een korte periode", "soort": "meting, indicatief",
     "zegt": "Hoe hard het hier nu is."},
    {"wat": "Referentie buurt", "bron": "RIVM",
     "maat": "Lden, jaargemiddeld", "soort": "modelschatting per buurt",
     "zegt": "Hoe hard het hier gemiddeld over een jaar is volgens een landelijk model."},
    {"wat": "Geluidproductieplafond", "bron": "geluidregister (CVGG)",
     "maat": "Lden, jaargemiddeld, op een referentiepunt", "soort": "vastgestelde omgevingswaarde, berekend",
     "zegt": "Hoeveel geluid één bron (weg, spoor, industrieterrein) daar maximaal mag "
             "produceren."},
]
METING_WAAROM_NIET = (
    "Een meting is niet tegen een plafond te toetsen. Het plafond is jaargemiddeld, berekend, "
    "voor één bron en op een vast referentiepunt; de meting is kort, gemeten, voor alle bronnen "
    "samen en op deze plek. Wat het register wel kan zeggen: of deze plek in een "
    "geluidaandachtsgebied ligt, en welk plafond in de buurt geldt.")


# --- model ----------------------------------------------------------------------------------

def veld_bestaat(pad: str) -> bool:
    klasse, attr = pad.split(".", 1)
    k = MODEL["objecttypen"].get(klasse) or MODEL["gegevensgroepen"].get(klasse)
    return bool(k) and (attr in k["attributen"] or attr in k["relaties"])


def gebruikt_door(groep: str) -> list[str]:
    """Objecttypen met een attribuut of relatie van dit formaat."""
    return sorted(n for n, k in MODEL["objecttypen"].items()
                  if any(a.get("formaat") == groep for a in k["attributen"].values())
                  or any(r.get("doel") == groep for r in k["relaties"].values()))


# --- feed -----------------------------------------------------------------------------------

# De RSS-categorie heet anders dan de waardelijst die erachter zit.
FEED_NAAR_ENUM = {"geluidbron": "Geluidbron", "systematiek": "Systematiek",
                  "type aanlevering": "Gegevenscollectietype"}


def feed_analyse(xml: bytes) -> dict:
    root = DET.fromstring(xml)
    items = []
    for it in root.iter("item"):
        cats = {c.get("domain"): (c.text or "").strip() for c in it.findall("category")}
        datum = it.findtext("pubDate")
        try:
            iso = parsedate_to_datetime(datum).astimezone(ZoneInfo("Europe/Amsterdam")).date().isoformat() if datum else None
        except (TypeError, ValueError):
            iso = None
        items.append({"datum": iso, "bronhouder": cats.get("bronhouder", ""),
                      "geluidbron": cats.get("geluidbron", ""),
                      "systematiek": cats.get("systematiek", ""),
                      "type": cats.get("type aanlevering", ""),
                      "terrein": cats.get("naam terrein", "")})
    toets = {}
    for cat, enum in FEED_NAAR_ENUM.items():
        sleutel = "type" if cat == "type aanlevering" else cat
        toegestaan = MODEL["enums"][enum]
        telling = {}
        for it in items:
            telling[it[sleutel]] = telling.get(it[sleutel], 0) + 1
        toets[cat] = {"waardelijst": enum, "waarden_in_model": len(toegestaan),
                      "telling": dict(sorted(telling.items(), key=lambda kv: -kv[1])),
                      "afwijkend": sorted(w for w in telling if w not in toegestaan),
                      "ongebruikt": [w for w in toegestaan if w not in telling]}
    datums = sorted(d for d in (i["datum"] for i in items) if d)
    return {"aantal": len(items), "bronhouders": len({i["bronhouder"] for i in items}),
            "van": datums[0] if datums else None, "tot": datums[-1] if datums else None,
            "toets": toets, "recent": items[:8]}


_FEED = {"t": 0.0, "data": None}


def _haal_feed() -> bytes:
    r = httpx.get(FEED_URL, timeout=20.0, follow_redirects=True)
    r.raise_for_status()
    return r.content


def feed() -> dict:
    """Live feed, gecachet; bij een fout de laatste goede versie met een melding."""
    nu = time.time()
    if _FEED["data"] and nu - _FEED["t"] < FEED_TTL_S:
        return _FEED["data"]
    try:
        data = feed_analyse(_haal_feed())
        data["opgehaald"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(nu))
        _FEED.update(t=nu, data=data)
        return data
    except (httpx.HTTPError, DET.ParseError, ValueError) as exc:
        if _FEED["data"]:
            return {**_FEED["data"], "fout": f"verversen mislukt ({type(exc).__name__}); oudere stand"}
        return {"fout": f"feed niet bereikbaar ({type(exc).__name__})", "aantal": 0}


# --- samen ----------------------------------------------------------------------------------

def telling() -> dict:
    ot = MODEL["objecttypen"]
    return {"objecttypen": len(ot),
            "attributen": sum(len(k["attributen"]) for k in ot.values()),
            "relaties": sum(len(k["relaties"]) for k in ot.values()),
            "waardelijsten": len(MODEL["enums"]),
            "pakketten": len(MODEL["pakketten"]),
            "begrippen": len(VERGELIJKING),
            **{f"koppelt_{w}": sum(r["koppelt"] == w for r in VERGELIJKING)
               for w in ("ja", "deels", "nee")}}


def meting_context(n: int = 5) -> dict:
    """Wat de geluidspagina (/public) toont: de drie soorten getallen en het laatste uit het register."""
    f = feed()
    return {"rijen": METING_NAAST_REGISTER, "waarom_niet": METING_WAAROM_NIET,
            "feed": {k: f.get(k) for k in ("aantal", "bronhouders", "van", "tot", "opgehaald", "fout")},
            "recent": f.get("recent", [])[:n]}


def analyse() -> dict:
    return {"peildatum": PEILDATUM, "titel": MODEL["titel"], "bronnen": BRONNEN,
            "versies": VERSIES, "toegang": TOEGANG, "telling": telling(),
            "pakketten": MODEL["pakketten"],
            "herkomst_gebruikt_door": gebruikt_door("HerkomstCollectie"),
            "vergelijking": VERGELIJKING, "toepassingen": TOEPASSINGEN,
            "bevindingen": BEVINDINGEN,
            "meting": {"rijen": METING_NAAST_REGISTER, "waarom_niet": METING_WAAROM_NIET},
            "objecttypen": [{"naam": n, "definitie": k["definitie"],
                             "attributen": sorted(k["attributen"]), "relaties": sorted(k["relaties"])}
                            for n, k in sorted(MODEL["objecttypen"].items())],
            "feed": feed()}
