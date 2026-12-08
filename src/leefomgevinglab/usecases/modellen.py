"""Drie modellen over hetzelfde onderwerp — en waarom een informatiemodel geen datamodel is.

Voor externe veiligheid liggen er drie modellen naast elkaar die alle drie over dezelfde
werkelijkheid gaan: een bedrijf dat een risicovolle activiteit uitvoert op een plek, onder
toezicht van een bevoegd gezag. Ze zijn geen varianten van elkaar maar **lagen van een andere
soort**, en de verwarring begint zodra je ze als wisselgeld behandelt.

* **CIM-VTH-Flo** (Geonovum, werkversie) is *conceptueel*: begrippen en hun relaties, zonder
  uitspraak over velden, sleutels of opslag. 7 views, ongeveer 34 kern-objecttypen.
* **IMEV** is het *informatiemodel* externe veiligheid: objecttypen, attributen en definities,
  gepubliceerd als begrippenkader op `definities.geostandaarden.nl/imev/`. Normatief, maar niet
  iets waar een bericht tegen valideert.
* **`imev30-schema.yaml`** is de *technische uitwerking* daarvan: dat model als JSON-schema.
  168 definities, ingedeeld volgens de regel hieronder. Hier valideert een bericht wél tegen.
* **`rev-v5-specification.yaml`** is de *API-specificatie* van het REV: 20 paden over twee
  resourcefamilies plus een conformiteitstoets. Zegt niets over betekenis, alleen over hoe je
  erbij komt.
* **Het GIR 2.0-databasemodel** (ICTU, v3.0 van 25 mei 2023) is *fysiek*: 38 tabellen met
  kolommen, datatypes en foreign keys, en per attribuut een kolom die zegt of het ook echt
  gebouwd is.

**Waarom dit document zo bruikbaar is.** Het GIR-stuk doet precies wat elders ontbreekt: het legt
het informatiemodel naast het datamodel en houdt per entiteit bij wat daarvan gerealiseerd is.
De groene entiteiten in het informatiemodel zijn definitief en zitten in de database; de rest
niet. Een aantal tabellen is wél ontworpen maar nooit gebouwd. Dat is geen slordigheid maar een
eerlijke boekhouding van de afstand tussen model en werkelijkheid — dezelfde gedachte als de
`zekerheid` per veld in het waterdossier, hier toegepast op realisatie in plaats van herkomst.

**Die drie zijn niet uitwisselbaar, en de taal op deze pagina houdt ze apart.** Dat klinkt als
muggenziften tot je ziet wat het kost: "IMEV ontsluit twee objecttypen" is onwaar en
"`rev-v5-specification.yaml` ontsluit twee resourcefamilies" is waar. De eerste formulering legt
een keuze van de API-ontwerper bij het informatiemodel. Hetzelfde geldt de andere kant op:
`Voidable` en de reguliere expressie op een CAS-nummer zijn *schema*-constructies — manieren om
iets uit het model afdwingbaar te maken — en niet zelf modelinhoud. `ARTEFACTEN` houdt die
scheiding vast, en de tests bewaken dat zij niet in de tekst terugglijdt.

**Het verschil is in de bron zelf te zien.** Het veld `info.version` van de API-specificatie is
letterlijk `IMEV 3.0.1`, terwijl de titel `REV API - v5` is: de API leent het versienummer van
het informatiemodel dat zij vervoert. Dat is precies de verwarring, vastgelegd in het bestand.

**De cijfers hier zijn nageteld**, niet overgenomen: de tellingen per bestand komen uit de
bestanden zelf, en de GIR-tellingen uit de inhoudsopgave en de entiteitparagrafen van het pdf.

**De indeling van de 168 definities is een regel, geen lijstje** (`INDELING`, en `indeling()`
past haar toe). Een definitie met `enum` is een enumeratie, met `oneOf` een keuzetype, met
`type: array` een verzameling; een objectvorm die een van de basisvelden `identificatie`,
`bronhouder`, `beginGeldigheid` of `bronobjectID` draagt is een objecttype, en een objectvorm
zonder die velden een structureel hulptype. Dat geeft 79 + 12 + 43 + 27 + 4 + 3 = 168, en
`tests/test_modellen_live.py` rekent het tegen het echte bestand na.

**Deze pagina noemde eerder 88 objecttypen en 41 referentietypen.** Die twee getallen zijn niet
te reproduceren: geen regel die op dit bestand toepasbaar is levert ze op, en samen dekken ze de
168 niet. Ze zijn vervangen door de indeling hierboven — zichtbaar in de tekst, waar "44 van de
88" nu "44 van de 79" is.

**De overlapvraag staat apart** (`OVERLAP`). Het REV en het GIR gaan over dezelfde
Seveso-bedrijven, dus de praktische vraag is niet of de modellen op elkaar lijken maar waarop je
ze kunt joinen. Dat antwoord is schraal: van twaalf gedeelde begrippen zijn er drie op een
sleutel te koppelen, en alle drie komen uit een basisregistratie buiten beide registers.

**De overlap is een 2x2** (`NIVEAUS`): per register een informatiemodel (niveau 1) en een
databasemodel (niveau 2), en alleen cellen op hetzelfde niveau worden vergeleken. Aan de
REV-kant is de referentie voor niveau 2 het **berichtschema**, aangevuld met de WFS-publicatie
`rev_public` (`REV_DB`), want het interne databasemodel is niet gepubliceerd; aan de GIR-kant
komen beide niveaus uit een document. De vulgraad staat er per begrip bij (`VULGRAAD`), apart van
de modelvergelijking. Het doel (`DOEL`): zien wat een toezichtstandaard en een
vergunningstandaard moeten dragen, en wat GIR uit de vergunning kan halen (`uit_vergunning`).

**Eén eerdere bewering op deze pagina was fout** en is hier gecorrigeerd. Er stond dat de
vergunning in IMEV niet voorkomt omdat het REV risico's registreert. Natellen in het schema wees
uit dat 44 van de 79 objecttypen `basisVergunningNummer`, `datumVergunningOfMelding` én
`vergunningsPlicht` dragen. IMEV maakt er geen entiteit van, maar bewaart de identificatie wel —
precies het tegendeel van wat hier eerst stond.
"""

BRONNEN = {
    "cim": {
        "naam": "CIM-VTH-Flo",
        "voluit": "Conceptueel Informatiemodel VTH Fysieke Leefomgeving",
        "houder": "Geonovum", "versie": "werkversie", "licentie": "CC BY 4.0",
        "url": "https://github.com/Geonovum/vth-cim-flo",
    },
    "imev": {
        "naam": "IMEV",
        "voluit": "Informatiemodel Externe Veiligheid — het model zelf, als begrippenkader",
        "houder": "Geonovum / Geostandaarden", "versie": "3.0",
        "licentie": "publiek",
        "url": "https://definities.geostandaarden.nl/imev/",
    },
    "schema": {
        "naam": "imev30-schema.yaml",
        "voluit": "IMEV als JSON-schema: de technische uitwerking waar een bericht tegen "
                  "valideert",
        "houder": "Register Externe Veiligheid (RWS)", "versie": "3.0",
        "licentie": "publiek",
        "url": "https://rev-portaal.nl/oas/imev30-schema.yaml",
    },
    "api": {
        "naam": "rev-v5-specification.yaml",
        "voluit": "OpenAPI-specificatie van de REV-API v5 — hoe je bij de gegevens komt",
        "houder": "Rijkswaterstaat", "versie": "v5 (info.version: IMEV 3.0.1)",
        "licentie": "publiek",
        "url": "https://rev-portaal.nl/oas/rev-v5-specification.yaml",
    },
    "gir": {
        "naam": "GIR 2.0 databasemodel",
        "voluit": "Databasemodel Register, de gezamenlijke inspectieruimte voor Seveso-toezicht",
        "houder": "ICTU", "versie": "3.0, 25 mei 2023", "licentie": "intern document",
        "url": None,
    },
}

# Wat het REV publiceert, bestand voor bestand. Dit staat apart omdat "IMEV" in de praktijk
# voor alle vier wordt gebruikt, en elk van de vier iets anders is. `verwijzingen` is het aantal
# $ref's uit de API-specificatie naar dat bestand -- geteld, niet geschat.
#: **Ook "GIR" is meer dan één ding -- dezelfde valkuil als bij IMEV, en deze pagina trapte er
#: zelf in.** Zij schreef "GIR 2.0 databasemodel" en zette daar uitspraken onder die over *GIR*
#: gaan. Toen de Projectstartarchitectuur van november 2023 erbij kwam, bleken twee van die
#: uitspraken onjuist voor dát artefact (zie `BEVINDINGEN`): de vergunning staat er wél in, en
#: "heeft als bevoegd gezag" is er wél een gemodelleerde relatie.
#:
#: Twee artefacten, twee lagen. Wat in het ene buiten scope valt, kan in het andere een klasse
#: zijn -- en een uitspraak over "GIR" zonder te zeggen welk artefact, is daarom niet te
#: controleren.
GIR_ARTEFACTEN = [
    {"bestand": "GIR 2.0 informatiemodellen (november 2023)",
     "soort": "informatiemodel",
     "wat": "drie UML-klassenmodellen in laag 3 'Informatie': Registers (rechtspersoon, "
            "vestiging, exploitant, milieubelastende activiteit, Seveso-inrichting, installatie, "
            "gevaarlijke stof, besluit, overheidsorganisatie), Inspectieresultaten "
            "(aandachtspunt, normenkader, oordeel, bevinding, wettelijke grondslag) en het "
            "RGBZ-zaakschema. Klassen met attributen, datatypen, multipliciteit en benoemde "
            "associaties.",
     "niet": "geen databaseontwerp -- geen tabellen, kolomtypen of indexen; en geen "
             "begrippenkader met juridische definities (dat is de begrippenlijst ernaast)",
     "houder": "GIR 2.0-programma (BRZO+), modelbeheer via Enterprise Architect",
     "vindplaats": "als modelset aangeleverd, geen publieke URL",
     "omvang": "3 klassenmodellen; Registers alleen draagt al ruim veertig klassen"},
    {"bestand": "GIR 2.0 architectuurviews + begrippenlijst (november 2023)",
     "soort": "architectuurviews",
     "wat": "tien ArchiMate-views om die informatiemodellen heen: grondslagen (wetgeving), "
            "actoren, producten, VTH-processen, de toezichthoudende instanties per soort, en de "
            "applicatiecomponenten van GIR 2.0. Plus een begrippenlijst die per begrip de "
            "definitie én de wettelijke vindplaats geeft (Awb art. 5:1 en 5:11, Arbowet, "
            "Brzo 2015).",
     "niet": "geen informatiemodel: hier staan actoren, processen en componenten, geen klassen "
             "met attributen",
     "houder": "GIR 2.0-programma (BRZO+), als Projectstartarchitectuur GIR 2.0",
     "vindplaats": "als modelset aangeleverd, geen publieke URL",
     "omvang": "10 views (3 business, 5 motivation, 1 application) plus de begrippenlijst"},
    {"bestand": "GIR 2.0 databasemodel (ICTU, v3.0 van 25 mei 2023)",
     "soort": "databasemodel",
     "wat": "het fysieke ontwerp: tabellen met reg_-prefix, kolommen, sleutels en de "
            "afstand tussen model en werkelijkheid per attribuut",
     "niet": "geen begrippenkader en geen architectuur -- het zegt hoe het opgeslagen wordt, "
             "niet waarom het zo heet",
     "houder": "ICTU, in opdracht van het GIR-programma",
     "vindplaats": "intern document, geen publieke URL",
     "omvang": "38 tabellen"},
]

ARTEFACTEN = [
    {"bestand": "IMEV (het informatiemodel)",
     "soort": "model",
     "wat": "objecttypen, attributen en definities van de externe-veiligheidswerkelijkheid, "
            "gepubliceerd als begrippenkader met eigen namespace",
     "niet": "geen bestand dat je kunt valideren of aanroepen",
     "houder": "Geonovum / Geostandaarden",
     "vindplaats": "definities.geostandaarden.nl/imev/",
     "omvang": "begrippen met definitie, ook te vinden via de Stelselcatalogus Omgevingswet",
     "verwijzingen": None},
    {"bestand": "imev30-schema.yaml",
     "soort": "berichtschema",
     "wat": "datzelfde model als JSON-schema: types, verplichte velden, enumeraties, patronen",
     "niet": "zegt niets over paden, methoden of autorisatie",
     "houder": "Register Externe Veiligheid (RWS)",
     "vindplaats": "rev-portaal.nl/oas/imev30-schema.yaml",
     "omvang": "168 definities: 79 objecttypen, 43 keuzetypen, 27 enumeraties, 12 hulptypen, "
               "4 eenvoudige typen, 3 verzamelingen",
     "verwijzingen": 8},
    {"bestand": "rev-v5-specification.yaml",
     "soort": "API-specificatie",
     "wat": "20 paden over twee resourcefamilies plus een conformiteitstoets, met oauth2 en "
            "paginering",
     "niet": "bevat zélf geen enkel inhoudelijk schema — components draagt alleen "
             "securitySchemes",
     "houder": "Rijkswaterstaat",
     "vindplaats": "rev-portaal.nl/oas/rev-v5-specification.yaml",
     "omvang": "20 paden, 2 resourcefamilies, 0 eigen schemas",
     "verwijzingen": None},
    {"bestand": "imev30-oas-schema.yaml",
     "soort": "envelop",
     "wat": "de verpakking van de API: LinksContainer, Link, Page, ValidationReport, "
            "OverdrachtResponse, FeatureTypes",
     "niet": "niets over externe veiligheid; dit is HAL, paginering en foutmelding",
     "houder": "Register Externe Veiligheid (RWS)",
     "vindplaats": "rev-portaal.nl/oas/imev30-oas-schema.yaml",
     "omvang": "25 schemas, geen ervan inhoudelijk",
     "verwijzingen": 43},
    {"bestand": "common-schema.yaml",
     "soort": "gedeelde types",
     "wat": "NEN3610ID en de GeoJSON-geometrieën: Point, Polygon, MultiPolygon en de rest",
     "niet": "domeinonafhankelijk; hier zit geen enkel begrip van externe veiligheid in",
     "houder": "Register Externe Veiligheid (RWS)",
     "vindplaats": "rev-portaal.nl/oas/common-schema.yaml",
     "omvang": "11 schemas",
     "verwijzingen": 7},
]

# Hoe de 168 definities van het berichtschema zijn ingedeeld. Dit staat hier als regel en niet
# als uitkomst, zodat de getallen op de pagina na te rekenen zijn tegen het bestand zelf -- en
# zodat een volgende schemaversie de tellingen meeneemt in plaats van ze stil te laten verouderen.
BASISVELDEN = ("identificatie", "bronhouder", "beginGeldigheid", "bronobjectID")

INDELING = [
    ("enumeraties", "heeft een enum: een gesloten lijst toegestane waarden", 27),
    ("keuzetypen", "heeft een oneOf: dit of dat, bijvoorbeeld een afstand of een geometrie", 43),
    ("verzamelingen", "is een array: de omhullende van een lijst resultaten", 3),
    ("objecttypen", "is een object dat een van de basisvelden draagt — dit zijn de echte "
                    "objecttypen van het model", 79),
    ("hulptypen", "is een object zonder basisveld: structureel, geen objecttype van het "
                  "model (Voidable, IdentificatieSchema, Stof)", 12),
    ("eenvoudige_typen", "is een string met een patroon, zoals CASNummer", 4),
]


def indeling(schemas: dict | None = None) -> dict:
    """Pas de indelingsregel toe. Zonder argument de vastgelegde uitkomst.

    Met een argument -- de `components.schemas` van een echt schemabestand -- wordt zij
    opnieuw uitgerekend. Zo kan een live test de getallen op de pagina natellen in plaats van
    ze te geloven. De som moet het totaal aantal definities zijn; een definitie die in geen
    bak valt, zou een stil gat in de telling zijn.
    """
    if schemas is None:
        return {naam: aantal for naam, _, aantal in INDELING}
    uit = {naam: 0 for naam, _, _ in INDELING}
    for v in schemas.values():
        if not isinstance(v, dict):
            continue
        if "enum" in v:
            uit["enumeraties"] += 1
        elif "oneOf" in v:
            uit["keuzetypen"] += 1
        elif v.get("type") == "array":
            uit["verzamelingen"] += 1
        elif "properties" in v or v.get("type") == "object":
            velden = set(v.get("properties") or {})
            sleutel = ("objecttypen" if any(b in velden for b in BASISVELDEN)
                       else "hulptypen")
            uit[sleutel] += 1
        else:
            uit["eenvoudige_typen"] += 1
    return uit


# De lagen naast elkaar. `soort` is het punt: deze modellen vervangen elkaar niet.
LAGEN = [
    {"id": "cim", "soort": "conceptueel",
     "legt_vast": "welke begrippen er zijn en hoe zij zich tot elkaar verhouden",
     "zegt_niets_over": "velden, datatypes, sleutels, opslag",
     "omvang": "7 views, ~34 kern-objecttypen",
     "vorm": "UML-achtige objecttypen met definities",
     "toetsbaar": "nee — je kunt er geen bericht tegen valideren",
     "kleur": "kan"},
    {"id": "imev", "soort": "informatiemodel",
     "legt_vast": "welke objecttypen en attributen de externe-veiligheidswerkelijkheid heeft, "
                  "met een definitie per begrip",
     "zegt_niets_over": "hoe dat in een bericht of een database terechtkomt",
     "omvang": "begrippenkader met eigen namespace op definities.geostandaarden.nl",
     "vorm": "objecttypen met definities, ook als SKOS-begrippen in de Stelselcatalogus",
     "toetsbaar": "nee — normatief, maar je valideert er geen bericht tegen",
     "kleur": "gebeurt"},
    {"id": "schema", "soort": "technische uitwerking",
     "legt_vast": "wat er precies over de koppeling gaat, met types, verplichtingen en "
                  "patronen",
     "zegt_niets_over": "waarom een veld bestaat, en hoe een register het intern opslaat",
     "omvang": "168 definities: 79 objecttypen, 43 keuzetypen, 27 enumeraties, 12 hulptypen, "
               "4 eenvoudige typen, 3 verzamelingen",
     "vorm": "JSON-schema in een losse components-bundel",
     "toetsbaar": "ja — een bericht valideert of het valideert niet",
     "kleur": "paars"},
    {"id": "api", "soort": "interface",
     "legt_vast": "welke paden er zijn, welke methoden, welke autorisatie, hoe paginering werkt",
     "zegt_niets_over": "de betekenis of de structuur van wat erover gaat — dat staat in de "
                        "schemabestanden waarnaar zij verwijst",
     "omvang": "20 paden, 2 resourcefamilies, 0 eigen schemas",
     "vorm": "OpenAPI 3.0.1 die naar drie externe schemabestanden verwijst",
     "toetsbaar": "ja, maar alleen op de vorm van het verzoek",
     "kleur": "teal"},
    {"id": "gir", "soort": "fysiek",
     "legt_vast": "kolommen, datatypes, foreign keys, locking, historie",
     "zegt_niets_over": "de betekenis van een begrip buiten deze database -- en let op: dit is "
                        "het GIR-databasemodel, niet 'GIR'. GIR heeft daarnáást een eigen "
                        "informatiemodel (zie de GIR-artefacten), en dat staat op dezelfde laag "
                        "als IMEV. Wie 'GIR' met deze rij gelijkstelt, verschuift uitspraken van "
                        "het ene artefact naar het andere.",
     "omvang": "38 tabellen, waarvan ongeveer 10 ontworpen maar nooit gebouwd",
     "vorm": "ER-diagram plus kolomtabellen, per attribuut een kolom 'gerealiseerd'",
     "toetsbaar": "ja, maar alleen binnen dit systeem",
     "kleur": "mag"},
]

# Hetzelfde begrip, drie keer anders gevangen. Dit is de kern van de analyse: geen van de drie
# is fout, en geen van de drie is door een van de andere te vervangen.
#
# De `imev`-kolom gaat over het REV-stelsel als geheel en benoemt zelf of een uitspraak over het
# **informatiemodel** of over het **berichtschema** gaat. Dat onderscheid wegpoetsen zou dezelfde
# fout zijn als die deze pagina aanwijst, één niveau lager.
VERTALINGEN = [
    {"begrip": "Wie voert de activiteit uit?",
     "cim": "BETROKKENE in een rol; een organisatie met een wettelijke VTH-taak is "
            "VTH-INSTANTIE",
     "imev": "het informatiemodel kent geen rol en geen eigen objecttype voor de exploitant; "
             "het berichtschema draagt drie losse velden op de activiteit: naamExploitant, "
             "kvkNummerExploitant, vestigingsnummerExploitant",
     "gir": "reg_exploitant als eigen tabel, met een FK naar reg_rechtspersoon en naar "
            "reg_mba; een MBA heeft precies één exploitant",
     "les": "Het CIM maakt er een rol van, IMEV drie attributen, GIR een koppeltabel. Alle "
            "drie juist binnen hun soort — en wie ze gelijkstelt, verliest de rol of de sleutel."},
    {"begrip": "Wat mag dit bedrijf?",
     "cim": "TOESTEMMING is een kern-objecttype van de Activiteit-view, naast ALGEMEEN "
            "VERBINDEND VOORSCHRIFT en SPECIFIEK VOORSCHRIFT",
     "imev": "geen eigen objecttype, maar in het berichtschema wél drie velden op 44 van de "
             "79 objecttypen: basisVergunningNummer, datumVergunningOfMelding en "
             "vergunningsPlicht",
     "gir": "hangt af van wélk GIR-artefact. In het databasemodel buiten scope gelaten; in het "
            "informatiemodel (november 2023) staan Omgevingsvergunning en "
            "Vergunninghouder als klasse, met een Besluit dat Besluitidentificatie, Url, "
            "Bestuursorgaan, ingangs- en vervaldatum draagt",
     "les": "Hier stond dat GIR de identificatie laat vallen. Dat gold voor het databasemodel, "
            "niet voor GIR — het informatiemodel legt besluit én nummer wél vast, via het "
            "zaakgerichte RGBZ-spoor. Koppelen blijft moeilijk, maar om een andere reden: twee "
            "identificaties uit twee stelsels zonder crosswalk, niet één ontbrekende."},
    {"begrip": "Wie is hier bevoegd gezag?",
     "cim": "VTH-INSTANTIE, een objecttype met een relatie naar de activiteit",
     "imev": "bevoegdGezag als veld op het object, in het schema een enumeratie van vier "
             "waarden — dus een bestuurslaag, geen organisatie",
     "gir": "in het informatiemodel een gemodelleerde associatie 'heeft als bevoegd "
            "gezag', naast 'is gelegen in werkgebied van' en een Overheidsorganisatie met "
            "'heeft werkgebied: vlakOfMultivlak'; in het databasemodel wordt zij als GEO-query "
            "opgelost in plaats van opgeslagen",
     "les": "Hier stond dat deze relatie in GIR niet als gegeven bestaat. In het informatiemodel "
            "bestaat zij wél — het is het databasemodel dat haar als vraag uitvoert in plaats "
            "van als feit bewaart. Dat verschil is precies het punt van deze pagina: een "
            "relatie in het model kan in de database een query zijn, en dan is het antwoord van "
            "gisteren niet reproduceerbaar."},
    {"begrip": "Welke eigenschappen heeft de activiteit?",
     "cim": "attributen van het objecttype, conceptueel benoemd",
     "imev": "het informatiemodel benoemt de eigenschappen per objecttype; het berichtschema "
             "maakt ze afdwingbaar — 79 objecttypen met echte velden, 27 enumeraties, en een "
             "CASNummer met een reguliere expressie erop",
     "gir": "een generieke sleutel-waardetabel: mba_type → attribuut_definitie → "
            "attribuut_waarde, waarbij elke waarde een varchar is en het type ernaast staat "
            "als enum (Tekst, Datum, Getal, Booleans, Lijst)",
     "les": "Hier lopen de twee uitersten uiteen. IMEV kiest specifiek: niets past wat er niet "
            "in staat, en alles is af te dwingen. GIR kiest generiek: alles past, en niets is "
            "af te dwingen — het datamodel kent de betekenis van zijn eigen inhoud niet."},
    {"begrip": "Op welke wet berust dit?",
     "cim": "ALGEMEEN VERBINDEND VOORSCHRIFT als objecttype",
     "imev": "BKLActiviteit als type in het schema, met verwijzing naar de activiteit uit het "
             "Bkl; daarnaast idActiviteitTR met een IMOW-identificatie uit het DSO",
     "gir": "wettelijke grondslag als Juriconnect-URI in een varchar, plus een reg_wet-tabel "
            "met BWB-nummer — die laatste is nooit gebouwd",
     "les": "Juriconnect is een resolvbare identificatie voor wetgeving. Dat is precies het "
            "soort sleutel dat het waterdossier bij vergunningvoorschriften mist, en hier "
            "staat hij gewoon in het model."},
]

# Wat de analyse oplevert. Elke bevinding wijst naar het document of de bron waar zij op berust.
BEVINDINGEN = [
    {"kop": "Een informatiemodel is niet te vervangen door een datamodel, en andersom ook niet",
     "wat": "De drie modellen staan niet op een schaal van abstract naar concreet waarop je "
            "een punt kunt kiezen. Zij beantwoorden verschillende vragen: wat betekent het, "
            "wat gaat er over de lijn, en hoe staat het op schijf. Een project dat er één "
            "kiest, verliest de vragen van de andere twee.",
     "bron": "de drie bronnen naast elkaar"},
    {"kop": "GIR houdt de afstand tussen model en werkelijkheid bij — per attribuut",
     "wat": "Het document heeft een kolom 'gerealiseerd' naast elk attribuut, en benoemt tien "
            "tabellen die wel ontworpen zijn maar nooit gebouwd: historie, besluit, wet, taak, "
            "domino-relatie, arboactiviteit, contactpersoon, SBI-activiteit. Dat is een "
            "eerlijke boekhouding, en zeldzaam.",
     "bron": "GIR 2.0 databasemodel, §1.2 en de entiteitparagrafen"},
    {"kop": "\"IMEV\" is vier bestanden en drie soorten ding",
     "wat": "Het informatiemodel staat bij Geonovum op definities.geostandaarden.nl. Het "
            "berichtschema (imev30-schema.yaml), de API-specificatie "
            "(rev-v5-specification.yaml), de envelop (imev30-oas-schema.yaml) en de gedeelde "
            "geotypes (common-schema.yaml) staan bij RWS op rev-portaal.nl. Vier bestanden, "
            "twee houders, en in het dagelijks gesprek heten ze alle vier IMEV. Daarmee "
            "verschuiven uitspraken ongemerkt van het model naar de interface en terug.",
     "bron": "de vier bestanden en hun vindplaatsen, elk apart opgehaald"},
    {"kop": "De API-specificatie ontsluit twee resourcefamilies — en dat is geen uitspraak over IMEV",
     "wat": "rev-v5-specification.yaml heeft 20 paden over LocatieEVActiviteiten en "
            "GebouwenOfLocaties, plus een conformiteitstoets. De 79 objecttypen hangen "
            "daaronder via twee ingangen: de spec verwijst precies acht keer naar het "
            "berichtschema, voor GebouwOfLocatie en LocatieEVActiviteit. Dat is een keuze van "
            "de API-ontwerper, niet een eigenschap van het informatiemodel — en wie het als "
            "'IMEV ontsluit er twee' opschrijft, legt haar bij de verkeerde partij.",
     "bron": "rev-v5-specification.yaml: 20 paden, 8 verwijzingen naar imev30-schema.yaml"},
    {"kop": "Het meeste van de API-specificatie gaat niet over externe veiligheid",
     "wat": "Van de 58 verwijzingen in de spec gaan er 43 naar de envelop "
            "(LinksContainer, Page, ValidationReport, OverdrachtResponse), 7 naar de gedeelde "
            "geotypes en 8 naar het inhoudelijke schema. De spec zelf draagt nul eigen "
            "schemas: haar components-blok bevat alleen securitySchemes. Een OpenAPI is "
            "overwegend verpakking, en dat is precies waarom zij het informatiemodel niet kan "
            "vervangen.",
     "bron": "58 $ref's in rev-v5-specification.yaml, geteld per doelbestand"},
    {"kop": "Een van de vier gepubliceerde bestanden parseert niet",
     "wat": "imev30-oas-schema.yaml bevat op regel 449 een regel met twee tabtekens. YAML "
            "verbiedt tabs voor indentatie, dus PyYAML weigert het hele bestand met "
            "'found character \\t that cannot start any token'. De regel is verder leeg — het is "
            "achtergebleven witruimte, geen inhoudelijke fout — maar het effect is dat een "
            "strikte parser bij de envelop van de REV-API afslaat. Dit lab vond het door het "
            "bestand te willen tellen; wie de spec alleen leest, ziet het niet.",
     "bron": "imev30-oas-schema.yaml regel 449, opgehaald 2026-11-12"},
    {"kop": "De sleutels die het waterdossier mist, staan hier gewoon in het schema",
     "wat": "kvkNummerExploitant, vestigingsnummerExploitant, idPandBAG, "
            "idNummeraanduidingBAG en CASNummer als eigen type. Precies de identificaties "
            "waar het waterdossier op vastliep. Het probleem is dus niet dat Nederland ze niet "
            "kan modelleren; het wordt per domein opnieuw besloten.",
     "bron": "imev30-schema.yaml, LocatieActiviteit (25 properties)"},
    {"kop": "Een relatie in het model kan in de database een query zijn",
     "wat": "'Heeft als bevoegd gezag' staat in de Projectstartarchitectuur als gewone "
            "associatie, naast een Overheidsorganisatie met een werkgebiedgeometrie. Het "
            "databasemodel lost diezelfde relatie op als ruimtelijke vraag in plaats van haar "
            "op te slaan. Dat is efficiënt en verdedigbaar, maar het betekent dat het antwoord "
            "van gisteren niet reproduceerbaar is. Een conceptueel model ziet dat verschil "
            "niet; een datamodel maakt het — en wie 'GIR' zegt zonder te zeggen welk artefact, "
            "kan beide kanten beweren.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), view 'Registers', tegenover het "
             "GIR 2.0 databasemodel §4.19.1"},
    {"kop": "GIR markeert zijn joinbare sleutels zélf als afgeleid — en bevestigt daarmee de "
            "conclusie van deze pagina",
     "wat": "Deze pagina concludeerde dat de drie joinbare begrippen allemaal op een sleutel van "
            "buiten leunen: KvK-nummer, vestigingsnummer en BAG-identificatie. Het "
            "GIR-informatiemodel zegt dat onafhankelijk hetzelfde, in notatie: /kvk-nummer, "
            "/vestigingsnummer, /rsin en /oin staan er met een schuine streep ervoor, en dat is "
            "in UML de aanduiding voor een afgeleid attribuut — niet zelf vastgelegd, maar "
            "overgenomen uit het object waar het thuishoort. Wat de twee registers verbindt, "
            "staat in het ene model dus letterlijk aangemerkt als niet-eigen.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), view 'Registers': Exploitant en "
             "Overheidsorganisatie"},
    {"kop": "De stof heeft in GIR geen CAS-nummer — in geen van beide artefacten",
     "wat": "IMEV valideert CASNummer als eigen type. Het GIR-informatiemodel identificeert een "
            "stof via Stofcategorie (code, gevaarsoort, lage en hoge drempelwaarde mét eenheid) "
            "en Gevaarlijke stof (hoeveelheid kennisgeving) — en nergens via een CAS-nummer. "
            "Dit was de enige van de twaalf begrippen waarvan de GIR-kant er in het "
            "informatiemodel niet beter uitkomt dan in het databasemodel: daar is een stof een "
            "vrije tekst in een sleutel-waardetabel, hier een klasse zonder stofidentificatie. "
            "Op stof koppelen kan dus aan geen van beide kanten.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), klassen Stofcategorie en Gevaarlijke stof, "
             "tegenover imev30-schema.yaml CASNummer"},
    {"kop": "Domino bestaat in het informatiemodel en niet in de database",
     "wat": "De domino-relatie — welk Seveso-bedrijf kan bij welk ander een zwaar ongeval "
            "veroorzaken — staat in het informatiemodel als datum dominoaanwijzing plus een "
            "afgeleid /domino blootgesteld vanuit [0..*], met een associatie 'domino "
            "veroorzakend naar'. In het databasemodel was reg_domino_relatie ontworpen maar "
            "nooit gebouwd, en inmiddels geschrapt. Hetzelfde begrip, in het ene artefact "
            "gemodelleerd en in het andere afwezig: dat is wat het scheiden van die twee "
            "artefacten oplevert.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), klasse Seveso-inrichting, tegenover het "
             "databasemodel"},
    {"kop": "GIR staat op twéé lagen van dit schema, en daardoor konden uitspraken verschuiven",
     "wat": "Deze pagina zette GIR op de fysieke laag: 38 tabellen, kolommen, sleutels. Dat is "
            "het databasemodel. Maar GIR heeft óók een informatiemodel -- drie UML-klassenmodellen "
            "met attributen, datatypen, multipliciteit en benoemde associaties -- en dat staat op "
            "dezelfde laag als IMEV, niet op de fysieke. Het schema van vijf lagen noemt per "
            "soort één voorbeeld; dat is bruikbaar, maar het verleidt tot 'GIR = fysiek'. En "
            "precies daardoor konden twee uitspraken over het databasemodel doorgaan voor "
            "uitspraken over GIR.",
     "bron": "GIR 2.0 informatiemodellen (nov 2023), laag 3 'Informatie' -- drie "
             "class-diagrammen, tegenover het ICTU-databasemodel v3.0"},
    {"kop": "Twee uitspraken over GIR op deze pagina waren onjuist, en het informatiemodel "
            "wees dat uit",
     "wat": "Deze pagina leert dat 'IMEV' vier bestanden en drie soorten ding is. Voor GIR "
            "deed zij datzelfde niet: zij schreef 'GIR 2.0 databasemodel' en hing daar "
            "uitspraken onder die over GIR gaan. Twee bleken onjuist zodra de "
            "Projectstartarchitectuur van november 2023 erbij lag: dat GIR de "
            "vergunningidentificatie laat vallen (de architectuur draagt Omgevingsvergunning "
            "plus een Besluit met Besluitidentificatie, Url en Bestuursorgaan) en dat 'heeft "
            "als bevoegd gezag' er niet als gegeven bestaat (het is er een associatie). Beide "
            "waren waar over het databasemodel en onwaar over GIR.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), view 'Registers'"},
    {"kop": "GIR modelleert een bevinding compléter dan dit lab",
     "wat": "De view 'Inspectieresultaten' legt per Aandachtspunt een normenkader, een "
            "stelling, een voorgesteld oordeel en een voorgestelde wettelijke grondslag van de "
            "overtreding vast; een Inspectieresultaat draagt daarnaast de bevinding, de "
            "motivatie, het oordeel, de wettelijke grondslag met juncto, de datum waarop "
            "herstel is geconstateerd en een begunstigingstermijn. De signalen van dit lab "
            "(/toezicht) hebben bewijs, herkomst en zwaarte — maar geen grondslag en geen "
            "termijn. Wat hier als eigen vondst is gebouwd, bestaat daar als model, en "
            "preciezer.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), view 'Inspectieresultaten'"},
    {"kop": "GIR heeft wél een eigen vorm voor onzekerheid, maar alleen voor datums",
     "wat": "Hier stond dat een ontbrekend gegeven aan de GIR-kant simpelweg NULL is, "
            "tegenover IMEV's Voidable met een verplichte geenWaardeReden. Dat is te kort door "
            "de bocht: de architectuur voert een eigen type DatumIncompleet voor elke datum, "
            "en multipliciteiten als [0..1] en [0..*] zeggen per attribuut of leeg mag. Wat "
            "GIR niet heeft, is een réden bij een leeg veld — en dat is het verschil dat "
            "overblijft.",
     "bron": "GIR 2.0 informatiemodel (nov 2023), type DatumIncompleet in de view 'Registers'"},
    {"kop": "Twee registers over dezelfde bedrijven, en één harde sleutel",
     "wat": "Van de twaalf begrippen die het REV en het GIR beide vastleggen, zijn er drie op "
            "een gedeelde sleutel te joinen — en alle drie komen van buiten: het KvK-nummer, "
            "het vestigingsnummer en de BAG-identificatie. Het bedrijf zelf, het bevoegd gezag, "
            "de vergunning en de stof hebben in elk register een eigen sleutel of geen. Wat de "
            "twee registers verbindt, is dus niet wat zij samen hebben afgesproken maar wat zij "
            "elk los van de ander uit een basisregistratie overnemen.",
     "bron": "12 begrippen naast elkaar: 3 joinbaar, 2 deels, 7 niet"},
    {"kop": "Het berichtschema dwingt af dat je zegt waarom een gegeven ontbreekt",
     "wat": "Elf velden zijn Voidable: zij mogen leeg zijn, maar dan is een "
            "geenWaardeReden verplicht — gegevenInTransitie, nietVanToepassing of "
            "waardeOnbekend. Het staat op 166 plekken in het schema, en precies op de "
            "identificaties: vergunningnummer, KvK-nummer, BAG-pand. Dat is de zekerheid per "
            "veld uit het waterdossier, maar als standaard in plaats van als labvinding. In het "
            "GIR-databasemodel is hetzelfde gegeven NULL; het GIR-informatiemodel kent "
            "DatumIncompleet en multipliciteit, maar geen reden.",
     "bron": "imev30-schema.yaml, Voidable + VoidReasonValue"},
    {"kop": "Bevoegd gezag is in het ene register een bestuurslaag en in het andere een organisatie",
     "wat": "Het berichtschema heeft bevoegdGezag als enumeratie van vier waarden: rijk, provincie, gemeente, "
            "gegevenInTransitie. GIR heeft reg_org met een OIN van Logius en leidt bevoegdheid af "
            "uit een ruimtelijke vraag op het werkgebied. Uit 'gemeente' volgt niet welke "
            "gemeente, en uit een OIN volgt geen bestuurslaag. Beide zijn juist binnen hun eigen "
            "systeem; samen leveren zij geen antwoord op dezelfde vraag.",
     "bron": "IMEV BevoegdGezag-enum tegenover GIR §4.19.1"},
    {"kop": "Allemaal leunen zij op andere standaarden, en geen van hen op elkaar",
     "wat": "GIR erft van RGBZ en ImZTC (zaakgericht werken) plus Juriconnect en BWB voor "
            "wetgeving. Het REV-stelsel erft van BAG, het handelsregister en NEN3610 — die "
            "laatste staat als NEN3610ID in common-schema.yaml, met zes verwijzingen uit de "
            "API-specificatie. CIM-VTH-Flo probeert er een laag overheen te leggen. In geen "
            "van de documenten wordt naar de andere verwezen.",
     "bron": "GIR §4.37/§4.38, common-schema.yaml, CIM-VTH-Flo"},
    {"kop": "De REV-publicatie draagt een gegeven dat het schema niet kent",
     "wat": "39 van de 45 rev_public-lagen dragen tijdstip_registratie: wanneer een gegeven "
            "in het register kwam. Het berichtschema heeft geen registratietijdstip -- alleen "
            "beginGeldigheid en eindGeldigheid. De afwijking gaat dus ook de andere kant op: "
            "niet alleen valt er tussen niveau 1 en 2 iets weg, er komt ook iets bij. Het "
            "laat ook zien dat het schema niet het hele databasemodel is.",
     "bron": "rev_public DescribeFeatureType, tegenover imev30-schema.yaml"},
    {"kop": "De WFS is geen databasemodel: zij publiceert een selectie, en zonder typen",
     "wat": "Een eerdere versie van deze 2x2 nam de WFS als databasemodel van het REV en "
            "concludeerde dat het REV vrijwel alles als tekst opslaat, en dus op niveau 2 op GIR "
            "lijkt. Het schema weerspreekt dat: werkdruk en werktemperatuur zijn number met een "
            "minimum en maximum, de vergunningdatum is een date, bevoegdGezag een enumeratie. In "
            "de WFS zijn ze alle vier tekst. En idActiviteitTR, verplicht in 44 objecttypen, wordt "
            "helemaal niet gepubliceerd. De referentie voor wat het REV opslaat is daarom het "
            "schema; de WFS laat alleen zien wat eruit komt.",
     "bron": "imev30-schema.yaml tegenover rev_public DescribeFeatureType"},
    {"kop": "Bevoegd gezag is in het schema nergens verplicht",
     "wat": "bevoegdGezag staat in 44 objecttypen en is in geen ervan verplicht; bronhoudercode "
            "is wel verplicht in alle 79. Het register weet dus altijd wie een gegeven aanleverde, "
            "maar niet altijd welke bestuurslaag bevoegd is. In de publicatie is het veld leeg "
            "bij 46% van de activiteiten -- dat is geen overtreding van het schema. Voor een "
            "vergunningstandaard is dit het punt: het besluit noemt het bestuursorgaan altijd.",
     "bron": "imev30-schema.yaml (required per objecttype), ev_activiteiten 2026-12-08"},
    {"kop": "Het CAS-nummer zit in het model, maar inrichtingen leveren het niet",
     "wat": "Het schema heeft een Stof met een CAS-nummer onder formaatcontrole. In de "
            "buisleidinglagen draagt 99% van de stoffen er een; in de inrichtingslagen 33 van "
            "156.382. Het model is het probleem niet. Een vergunningstandaard die het CAS-nummer "
            "uit de aanvraag meeneemt, zou het REV vullen -- en GIR een stofidentificatie geven "
            "die het nu in geen van beide artefacten heeft.",
     "bron": "maatgevende_stof in 29 rev_public-lagen, 2026-12-08 (ter informatie: vulgraad)"},
    {"kop": "Het meeste wat GIR en REV delen, kan uit het vergunningbesluit komen",
     "wat": "Van de twaalf begrippen kunnen er zeven naar verwachting rechtstreeks uit het besluit "
            "of de aanvraag komen: exploitant, vestiging, plek, bevoegd gezag, de vergunning "
            "zelf, de grondslag en de geldigheid. Drie deels: dat het een Seveso-inrichting is, "
            "de stof, en de historie via opeenvolgende besluiten. Wat "
            "echt bij toezicht hoort, is wat in GIR's view Inspectieresultaten staat -- "
            "aandachtspunt, oordeel, begunstigingstermijn -- en de domino-aanwijzing. Een "
            "vergunningstandaard die die zeven draagt, voedt beide registers uit één bron; een "
            "toezichtstandaard hoeft ze dan niet zelf te definiëren, alleen te verwijzen.",
     "bron": "uit_vergunning per begrip in de overlaptabel -- een voorstel, te toetsen"},
]

# De twee niveaus waarop het REV en het GIR naast elkaar worden gezet. Dit is een 2x2 en geen
# rij van drie: per register een **informatiemodel** (niveau 1: klassen/objecttypen met
# attributen) en een **databasemodel** (niveau 2: kolommen, kolomtypen, wat er werkelijk in
# staat). Alleen cellen op hetzelfde niveau worden met elkaar vergeleken.
#
# **De vier cellen hebben niet dezelfde herkomst, en dat moet zichtbaar blijven.** Het REV
# publiceert zijn interne databasemodel niet. De referentie voor niveau 2 is daarom het
# **berichtschema**: wat een bronhouder aanlevert valideert daartegen, dus de database moet
# minstens dát kunnen bevatten, met die typen en waardedomeinen. Het zegt niets over tabellen,
# sleutels of normalisatie. De WFS-publicatie `rev_public` vult aan waar het schema zwijgt (een
# registratietijd, één rij per activiteit) -- maar is een *selectie*: niet alles wordt
# gepubliceerd (idActiviteitTR niet), en wat wel gepubliceerd wordt verliest zijn type (een
# number in het schema is een xsd:string in de WFS). Een eerdere versie van deze 2x2 nam de WFS
# als databasemodel en concludeerde daaruit dat het REV "alles als tekst" opslaat; dat was een
# eigenschap van de publicatie, niet van het register.
NIVEAUS = [
    {"id": "im", "niveau": 1, "naam": "informatiemodel",
     "vraag": "welke objecttypen en attributen kent het register, en hoe verhouden zij zich",
     "rev": {"bron": "IMEV, zoals het berichtschema imev30-schema.yaml het uitschrijft",
             "herkomst": "live -- het schema is publiek en hier geteld"},
     "gir": {"bron": "GIR 2.0 informatiemodel (november 2023), drie UML-klassenmodellen",
             "herkomst": "document -- aangeleverd, geen publieke URL"}},
    {"id": "db", "niveau": 2, "naam": "databasemodel",
     "vraag": "in welke tabel, in welke kolom, met welk type en welk waardedomein",
     "rev": {"bron": "het berichtschema imev30-schema.yaml als referentie voor wat de "
                     "database moet kunnen bevatten (velden, typen, waardedomeinen, wat verplicht "
                     "is), aangevuld met de WFS-publicatie rev_public voor wat het schema niet "
                     "zegt. Het interne databasemodel van het REV is niet gepubliceerd: dit is "
                     "een benadering, geen tabelontwerp",
             "herkomst": "live -- het schema van rev-portaal.nl/oas en DescribeFeatureType op "
                         "de WFS, beide opgehaald op 2026-12-08"},
     "gir": {"bron": "GIR 2.0 databasemodel (ICTU, v3.0 van 25 mei 2023), 38 tabellen",
             "herkomst": "document -- intern, geen publieke URL"}},
]

# De structuur van de WFS-publicatie van het REV: lagen, kolommen, kolomtypen. Peildatum
# 2026-12-08; `tests/test_modellen_live.py` rekent ze na tegen DescribeFeatureType. Dit is de
# *publicatie*; de referentie voor niveau 2 is het schema (zie `NIVEAUS`).
REV_DB = {
    "peildatum": "2026-12-08",
    "lagen": 45,
    "kolommen": 806,
    "tekstkolommen": 709,
    "bevoegdgezag_lagen": 1,
    "bronhoudercode_lagen": 42,
    "vergunningnummer_lagen": 2,
    "stof_lagen": 29,
    "cas_kolommen": 0,
    "eind_geldigheid_lagen": 37,
    "registratietijd_lagen": 39,
}

# Waarom deze vergelijking er is. Niet om de twee registers te beoordelen, maar om te zien
# wat een **standaard voor GIR (toezicht)** en een **standaard voor de vergunning** -- die via het
# bevoegd gezag in het REV terechtkomt -- moeten dragen. Veel van wat GIR vastlegt komt
# waarschijnlijk uit het vergunningbesluit; `uit_vergunning` zegt dat per begrip, als voorstel.
DOEL = ("Vaststellen wat een standaard voor GIR (toezicht) en een standaard voor de vergunning "
        "die in het REV terechtkomt moeten dragen -- en welke GIR-gegevens uit de "
        "vergunningpublicatie kunnen komen in plaats van apart te worden vastgelegd.")

# De vulgraad staat per begrip in `vulgraad_rev`, **los van de modelvergelijking**: zij is
# datakwaliteit en geen eigenschap van een model, maar wel van belang voor de vraag of een
# standaard in de praktijk werkt. Alleen de REV-kant is te meten (de WFS-publicatie, hele laag,
# peildatum hieronder); GIR-gegevens zijn hier niet beschikbaar. Wat de WFS niet publiceert,
# kan intern wel gevuld zijn.
VULGRAAD = {
    "peildatum": "2026-12-08",
    "bron": "WFS rev_public, telling over de hele laag",
    "gir": "onbekend -- dit lab heeft geen toegang tot GIR-gegevens",
    "activiteiten": 30519,
    "locatierijen": 30519,
    "bevoegdgezag_leeg": 14145,
    "vergunningnummer_waarde": 14512,
    "vergunningnummer_json_reden": 14559,
    "vergunningnummer_losse_tekst": 1448,
    "datum_1901": 275,
    "kvk_gevuld": 11770,
    "vestiging_gevuld": 961,
    "bag_gevuld": 16132,
    "balactiviteit_gevuld": 83,
    "stof_ev_rijen": 156382,
    "stof_ev_cas": 33,
    "stof_bl_rijen": 109658,
    "stof_bl_cas": 108197,
    "eind_geldigheid_gevuld": 0,
}

UIT_VERGUNNING = {"ja": "komt uit het vergunningbesluit of de aanvraag",
                  "deels": "deels uit de vergunning, deels uit een ander stuk",
                  "nee": "hoort bij toezicht of een ander besluit",
                  "n.v.t.": "geen gegeven maar een afspraak voor de standaard zelf"}

# De overlap tussen het REV en het GIR, begrip voor begrip, op twee niveaus. Dit is de vraag die
# ertoe doet zodra iemand de twee registers wil koppelen: niet "lijken ze op elkaar" maar "waarop
# kun je joinen". `join` blijft daarom het belangrijkste veld, en het gaat over de **registers**,
# niet over de modellen.
#
# Per begrip vier cellen -- `rev_im` / `gir_im` (niveau 1) en `rev_db` / `gir_db` (niveau 2) --
# plus per niveau één zin die ze vergelijkt (`vgl_im`, `vgl_db`). Eerder stond hier één
# REV-kolom die informatiemodel en schema mengde, tegenover twee GIR-kolommen: scheef, en precies
# de verschuiving die deze pagina elders aanwijst. Een schemaconstructie (`Voidable`, de
# CAS-expressie) blijft in `rev_im` en zegt dat zelf; een API-pad hoort in geen van de vier.
OVERLAP = [
    {"begrip": "De Seveso-inrichting zelf",
     "rev_im": "SevesoInrichting als eigen objecttype, 19 properties -- alle basis- en "
               "vergunningvelden, niets Seveso-specifieks",
     "gir_im": "klasse Seveso-inrichting, een specialisatie van Milieubelastende activiteit, met "
               "hogedrempelinrichting: Boolean, industrietype (MARS) als enum, datum "
               "dominoaanwijzing en /domino blootgesteld vanuit [0..*]",
     "vgl_im": "Allebei een eigen type, maar alleen GIR geeft het Seveso-eigen kenmerken. IMEV "
               "erkent de inrichting en zegt er verder niets bijzonders over.",
     "rev_db": "schema: SevesoInrichting met 11 verplichte velden, waaronder identificatie, "
               "bronhoudercode, beginGeldigheid, basisVergunningNummer en idActiviteitTR (vast "
               "op nl.imow-mnre1034.activiteit.SevesoInrichting), plus minstens één verwijzing "
               "'heeft' naar onderdelen. Publicatie: geen eigen laag -- de inrichting is daar "
               "opgelost in activiteiten",
     "gir_db": "reg_mba met mba_soort = Seveso-inrichting, plus parent_mba_id voor "
               "subactiviteiten (niet geïmplementeerd)",
     "vgl_db": "Allebei een eigen eenheid met een eigen sleutel. GIR legt Seveso-kenmerken vast "
               "via de soort; het schema legt juist de vergunning en de Bkl-activiteit verplicht "
               "vast, die het GIR-databasemodel niet heeft.",
     "vulgraad_rev": "niet te meten: de publicatie heeft geen laag voor de inrichting zelf",
     "uit_vergunning": "deels",
     "uit_vergunning_toelichting": "Dát het een Seveso-inrichting is, volgt uit de vergunde "
             "activiteit: idActiviteitTR wijst naar de Bkl-activiteit Seveso-inrichting. Hoge of "
             "lage drempel en het industrietype volgen uit de kennisgeving en de stoffen, niet "
             "uit het besluit zelf.",
     "join": "nee", "waarom": "GIR sleutelt op een eigen uuid, IMEV op identificatie plus "
             "bronobjectID. Hetzelfde bedrijf, twee nummers, geen vertaling."},
    {"begrip": "Wie het uitvoert",
     "rev_im": "naamExploitant, kvkNummerExploitant en vestigingsnummerExploitant als "
               "attributen van de activiteit -- geen eigen objecttype",
     "gir_im": "klasse Exploitant met /kvk-nummer en /vestigingsnummer -- beide als afgeleid "
               "gemarkeerd -- plus datum ingang en datum einde; de identiteit zelf zit in "
               "Rechtspersoon en Vestiging",
     "vgl_im": "GIR maakt de exploitant een rol met een looptijd, IMEV drie velden. Wie wanneer "
               "exploitant was, is alleen in GIR te modelleren.",
     "rev_db": "schema: kvkNummerExploitant als lijst van KvkNummer (patroon van 8 cijfers, "
               "minstens één), verplicht in de 2 objecttypen die het dragen; naamExploitant als "
               "tekst. Publicatie: een tekstkolom met die lijst als JSON; in een andere laag heet "
               "de kolom kvknummerexploitant",
     "gir_db": "reg_exploitant → reg_rechtspersoon, met kvk en rsin uit het handelsregister",
     "vgl_db": "Beide met het KvK-nummer als sleutel. GIR met een foreign key naar een eigen "
               "rechtspersoontabel; het schema als lijst op de locatie, zodat er meer exploitanten "
               "kunnen zijn zonder dat de exploitant een eigen object wordt.",
     "vulgraad_rev": "KvK-nummer bij 11.770 van 30.519 locatierijen (39%); de rest draagt een "
                     "geenWaardeReden",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Aanvrager en vergunninghouder staan met KvK-nummer in de "
             "aanvraag en het besluit; het schema heeft er een eigen veld voor "
             "(kvkNummerAanvrager). Let op: exploitant en vergunninghouder zijn niet altijd "
             "dezelfde.",
     "join": "ja", "waarom": "Het KvK-nummer staat in beide. Dit is de enige harde join "
             "tussen de twee registers."},
    {"begrip": "De vestiging",
     "rev_im": "vestigingsnummerExploitant en vestigingsnummerAanvrager als attributen",
     "gir_im": "klasse Vestiging met vestigingsnummer, indicatie hoofdvestiging, en "
               "aandachtsbedrijf plus aandachtsbedrijf reden -- twee velden die IMEV niet kent",
     "vgl_im": "Klasse tegenover attribuut. GIR weet iets over de vestiging zelf, IMEV alleen "
               "haar nummer.",
     "rev_db": "schema: vestigingsnummerExploitant als vrije tekst (alleen: begint niet met een "
               "spatie) -- geen cijferpatroon zoals bij het KvK-nummer -- en niet verplicht. "
               "Publicatie: tekstkolom op de locatielaag",
     "gir_db": "reg_vestiging.vestigingsnummer, zoals door het KvK uitgegeven",
     "vgl_db": "GIR heeft een eigen tabel en waarschuwt voor dubbelingen; het schema legt het "
               "nummer niet eens op formaat vast.",
     "vulgraad_rev": "bij 961 van 30.519 locatierijen (3%)",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Het vestigingsnummer van de aanvrager hoort bij de "
             "aanvraag; het schema kent er een veld voor (vestigingsnummerAanvrager).",
     "join": "ja", "waarom": "Zelfde bron, zelfde nummer. Let op: GIR waarschuwt dat "
             "hetzelfde vestigingsnummer meermaals in de tabel kan staan, omdat vestigingen "
             "per rechtspersoon worden opgehaald."},
    {"begrip": "De plek",
     "rev_im": "idNummeraanduidingBAG, idPandBAG en een eigen geometrie op het objecttype",
     "gir_im": "klasse Adres met identificatie {id}, woonplaats, naam openbare ruimte, "
               "postcode, huisnummer met letter en toevoeging, en geometrie: puntOfVlak; "
               "daarnaast Locatie met locatienummer en aantal werkzame personen",
     "vgl_im": "Allebei via de BAG. IMEV legt de geometrie zelf vast, GIR ontleent haar aan het "
               "adres.",
     "rev_db": "schema: idNummeraanduidingBAG als IdentificatieBAG (16 cijfers, met patroon), "
               "niet verplicht, plus een eigen geometrie. Publicatie: tekstkolom en "
               "geometriekolom; de locatielaag heeft één rij per activiteit, dus een locatie met "
               "meer activiteiten staat er meer keren in",
     "gir_db": "reg_locatie met reg_adres; de geografische positie komt uit de BAG-adressen",
     "vgl_db": "GIR normaliseert (locatie, adres, historie apart) en leidt de positie af uit het "
               "adres; het REV slaat een eigen geometrie op naast de BAG-verwijzing.",
     "vulgraad_rev": "BAG-nummeraanduiding bij 16.132 van 30.519 locatierijen (53%)",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Een vergunning geldt voor een plek: het adres staat in de "
             "aanvraag, het werkingsgebied in de publicatie.",
     "join": "ja", "waarom": "Allebei via de BAG. IMEV draagt daarnaast zelf geometrie, GIR "
             "leidt die af uit het adres."},
    {"begrip": "Het bevoegd gezag",
     "rev_im": "bevoegdGezag als attribuut, in het schema een enumeratie van vier waarden -- "
               "rijk, provincie, gemeente, gegevenInTransitie -- plus bronhoudercode van 3 tot "
               "6 tekens",
     "gir_im": "klasse Overheidsorganisatie met /rsin en /oin (afgeleid) en heeft werkgebied: "
               "vlakOfMultivlak, plus Overheidsorganisatietype en een benoemde associatie "
               "'heeft als bevoegd gezag'",
     "vgl_im": "GIR modelleert een relatie naar een organisatie, IMEV een classificatie naar "
               "bestuurslaag. Het eerste zegt wélke, het tweede alleen wat voor soort.",
     "rev_db": "schema: bevoegdGezag als enumeratie in 44 objecttypen, in geen enkel verplicht; "
               "bronhoudercode wél verplicht in alle 79. Publicatie: bevoegdgezag als "
               "tekstkolom in 1 van de 45 lagen, bronhoudercode in 42",
     "gir_db": "reg_org met een OIN van Logius; welke organisatie bevoegd is volgt uit een "
               "GEO-query op het werkgebied, niet uit een opgeslagen verband",
     "vgl_db": "GIR slaat de relatie niet op maar rekent haar uit; het schema slaat de "
               "bestuurslaag op en laat haar optioneel. Geen van beide databases bewaart welke "
               "organisatie op een bepaald moment bevoegd was.",
     "vulgraad_rev": "leeg bij 14.145 van 30.519 activiteiten (46%) -- toegestaan, want het "
                     "schema stelt het niet verplicht",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Het besluit noemt het bestuursorgaan dat het nam. Dat is "
             "precies de organisatie die het REV mist -- het kent alleen de bestuurslaag -- en "
             "die GIR uit een ruimtelijke vraag afleidt. Vergunningverlening en toezicht liggen "
             "meestal bij hetzelfde bevoegd gezag, maar niet altijd.",
     "join": "nee", "waarom": "IMEV noemt de bestuurslaag, GIR de organisatie. Uit 'gemeente' "
             "volgt niet wélke gemeente, en uit een OIN volgt geen bestuurslaag."},
    {"begrip": "De vergunning",
     "rev_im": "basisVergunningNummer (1-50 tekens), datumVergunningOfMelding en "
               "vergunningsPlicht als attributen op 44 van de 79 objecttypen -- geen eigen "
               "objecttype",
     "gir_im": "klassen Omgevingsvergunning en Vergunninghouder, plus Besluit met "
               "Besluitidentificatie {id}, Url, Bestuursorgaan, Ingangsdatum, Vervaldatum en "
               "Vervalreden, en BesluitInformatieobject",
     "vgl_im": "Entiteit tegenover kenmerk. GIR maakt van het besluit een ding met een eigen "
               "identiteit; IMEV hangt het nummer als label aan het risico.",
     "rev_db": "schema: basisVergunningNummer verplicht in alle 44 objecttypen die het dragen -- "
               "maar met Voidable als toegestaan alternatief; datumVergunningOfMelding als date "
               "of Voidable; vergunningsPlicht als boolean. Publicatie: tekstkolommen in 2 van de "
               "45 lagen, de datum als tekst",
     "gir_db": "buiten scope gelaten -- geen Omgevingsvergunning-entiteit en geen "
               "vergunningnummer in de tabellen",
     "vgl_db": "Op niveau 1 is GIR rijker; op niveau 2 heeft alleen het REV een plek voor het "
               "vergunningnummer -- en het schema staat toe dat daar een reden staat in plaats "
               "van een nummer.",
     "vulgraad_rev": "van 30.519 activiteiten 14.512 een nummer, 14.559 een geenWaardeReden en "
                     "1.448 een losse tekst als 'onbekend' of '-' die het schema niet toestaat; "
                     "de datum 275 keer als 1901-01-01",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Per definitie: identificatie, datum, ingangs- en "
             "vervaldatum komen uit het besluit. Een gedeelde besluitidentificatie uit de "
             "publicatie is precies de crosswalk die nu ontbreekt.",
     "join": "nee", "waarom": "Niet eenzijdig, zoals hier eerder stond, maar onvergelijkbaar: "
             "een Besluitidentificatie is een zaaksleutel van de nemende organisatie en "
             "basisVergunningNummer is vrije tekst van maximaal vijftig tekens. Twee "
             "identificaties uit twee stelsels, zonder crosswalk ertussen."},
    {"begrip": "De wettelijke grondslag",
     "rev_im": "BKLActiviteit als type, balActiviteit als lijst, plus idActiviteitTR -- een "
               "IMOW-identificatie uit het DSO, bijvoorbeeld "
               "nl.imow-mnre1034.activiteit.KoelinstalKooldioKoolwstAmmo",
     "gir_im": "klasse Wet met titel en bwb-nummer; in de view Inspectieresultaten bovendien "
               "een eigen klasse Wettelijke grondslag met omschrijving en juriconnect",
     "vgl_im": "Twee stelsels: IMEV wijst naar de activiteit in het omgevingsrecht, GIR naar de "
               "wettekst. Allebei resolvbaar, geen van beide naar de ander.",
     "rev_db": "schema: idActiviteitTR verplicht in 44 objecttypen, als enumeratie van "
               "IMOW-identificaties; balActiviteit als lijst van teksten. Publicatie: "
               "balactiviteit als tekstkolom met een JSON-lijst; idActiviteitTR wordt niet "
               "gepubliceerd",
     "gir_db": "wettelijke grondslag als Juriconnect-URI in een varchar; reg_wet met "
               "BWB-nummer is ontworpen maar nooit gebouwd",
     "vgl_db": "GIR houdt een Juriconnect-URI in een varchar; het schema dwingt een "
               "IMOW-identificatie af uit een gesloten lijst. Het REV is hier strenger.",
     "vulgraad_rev": "balactiviteit bij 83 van 30.519 activiteiten; idActiviteitTR is niet "
                     "gepubliceerd en dus niet te meten",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "De vergunde activiteit en haar grondslag staan in het "
             "besluit; in het DSO heeft de activiteit een IMOW-identificatie.",
     "join": "deels", "waarom": "Beide verwijzen naar wetgeving, maar via verschillende "
             "stelsels: Juriconnect wijst naar de tekst, IMOW naar de activiteit in het "
             "omgevingsplan. Die twee zijn te verbinden, maar niet zonder tussentabel."},
    {"begrip": "De stof",
     "rev_im": "CASNummer als eigen type; de reguliere expressie die het formaat afdwingt is een "
               "constructie van het berichtschema, niet van het informatiemodel",
     "gir_im": "klasse Gevaarlijke stof met hoeveelheid kennisgeving, en Stofcategorie met code, "
               "gevaarsoort en lage/hoge drempelwaarde mét eenheid -- géén CAS-nummer, nergens",
     "vgl_im": "Het enige begrip waarop IMEV duidelijk preciezer is: een stof heeft er een "
               "identificatie, in GIR alleen een categorie.",
     "rev_db": "schema: maatgevendeStof verplicht in 8 objecttypen, als Stof (naam verplicht; "
               "CAS-nummer, UN-nummer en chemische naam optioneel, elk met een patroon), als "
               "StofCategorie, of als Voidable. Publicatie: een JSON-object in een tekstkolom, "
               "in 29 van de 45 lagen",
     "gir_db": "een waarde in de generieke attribuuttabel, opgeslagen als varchar",
     "vgl_db": "Het schema heeft een plek voor het CAS-nummer met formaatcontrole; GIR slaat een "
               "stof op als vrije tekst in een sleutel-waardetabel. Hier is het REV duidelijk "
               "preciezer.",
     "vulgraad_rev": "in de 15 inrichtingslagen (ev_) hebben 156.382 rijen een stof, en daarvan "
                     "33 een CAS-nummer; in de 10 buisleidinglagen (bl_) 108.197 van 109.658. "
                     "Het model maakt het mogelijk, bij inrichtingen wordt het vrijwel nooit "
                     "geleverd",
     "uit_vergunning": "deels",
     "uit_vergunning_toelichting": "Stoffen en hoeveelheden staan in de aanvraag en soms in de "
             "voorschriften. Of daar een CAS-nummer bij staat, hangt af van de aanvraag; de "
             "stofcategorie en drempelwaarden horen bij de kennisgeving.",
     "join": "nee", "waarom": "IMEV kan het CAS-nummer vastleggen, GIR kent het niet als "
             "begrip. Op stof koppelen kan dus niet."},
    {"begrip": "Geldigheid in de tijd",
     "rev_im": "beginGeldigheid en eindGeldigheid op alle 79 objecttypen die een levensloop "
               "hebben; geen registratietijdstip",
     "gir_im": "een eigen datatype DatumIncompleet op élke datum, plus datum begin/einde "
               "geldigheid op de typeklassen (Milieubelastende activiteittype, Risicotype)",
     "vgl_im": "GIR maakt een onvolledige datum expliciet, IMEV kent die precisie niet.",
     "rev_db": "schema: beginGeldigheid verplicht als dateTime in alle 79 objecttypen, "
               "eindGeldigheid optioneel; geen registratietijdstip. Publicatie: begin_geldigheid "
               "en eind_geldigheid als dateTime, plus tijdstip_registratie in 39 lagen -- een "
               "kolom die het schema niet kent",
     "gir_db": "datum_ingang en datum_einde, met een losse precision-kolom (1=jaar, 2=jaar en "
               "maand, 3=compleet) voor onvolledige datums uit het handelsregister",
     "vgl_db": "GIR legt de precisie van een datum vast in een eigen kolom; het REV heeft "
               "volledige tijdstippen, en in de publicatie een registratietijd die het schema "
               "niet kent.",
     "vulgraad_rev": "eind_geldigheid bij 0 van 30.519 locatierijen gevuld",
     "uit_vergunning": "ja",
     "uit_vergunning_toelichting": "Ingangs- en vervaldatum van het besluit.",
     "join": "deels", "waarom": "Hetzelfde begrip, andere omgang met onzekerheid. GIR maakt "
             "een onvolledige datum expliciet; IMEV kent die precisie niet."},
    {"begrip": "Een ontbrekende waarde",
     "rev_im": "Voidable in het berichtschema: het veld mag ontbreken, maar dan moet er een "
               "geenWaardeReden bij -- gegevenInTransitie, nietVanToepassing of waardeOnbekend",
     "gir_im": "multipliciteit per attribuut ([0..1], [0..*]) en DatumIncompleet voor een "
               "onvolledige datum -- maar nergens een reden bij een leeg veld",
     "vgl_im": "IMEV eist een reden, GIR alleen een toegestane leegte.",
     "rev_db": "schema: Voidable als alternatief op het veld zelf (oneOf: een waarde óf een "
               "geenWaardeReden), dus reden en waarde op dezelfde plek. Publicatie: de reden "
               "als JSON-tekst in dezelfde kolom als de waarde",
     "gir_db": "NULL",
     "vgl_db": "Het REV houdt de reden vast, maar op de plek van de waarde -- waarde en reden "
               "zijn alleen door de inhoud te ontleden uit elkaar te houden. In GIR is leeg "
               "gewoon leeg.",
     "vulgraad_rev": "bij het vergunningnummer 14.559 keer een reden volgens het schema en "
                     "1.448 keer een losse tekst die het schema niet toestaat",
     "uit_vergunning": "n.v.t.",
     "uit_vergunning_toelichting": "Geen gegeven maar een afspraak: een standaard voor de "
             "vergunning en een voor GIR moeten zelf bepalen of een lege waarde een reden "
             "vraagt.",
     "join": "nee", "waarom": "Dit is het scherpste verschil. IMEV dwingt af dat je zégt "
             "waarom iets leeg is; 11 velden mogen zo leeg, op 166 plekken in het schema. Een "
             "NULL in GIR zegt niets."},
    {"begrip": "Historie",
     "rev_im": "geen historieklassen; levensloop via beginGeldigheid en eindGeldigheid per "
               "objecttype",
     "gir_im": "geen historieklassen; geldigheid wordt per relatie en per type gedragen (datum "
               "ingang/einde op Exploitant, datum begin/einde geldigheid op de typeklassen)",
     "vgl_im": "Op niveau 1 gelijk: geen van beide modelleert historie als ding, allebei "
               "geldigheid als attribuut.",
     "rev_db": "schema: geen historietype, alleen begin- en eindgeldigheid op het object. "
               "Publicatie: geen historielaag onder de 45",
     "gir_db": "reg_locatie_historie bestaat; reg_mba_historie en "
               "reg_mba_attribuut_waarde_historie zijn ontworpen maar nooit gebouwd",
     "vgl_db": "GIR heeft historie voor één tabel; het schema en de publicatie voor geen enkele.",
     "vulgraad_rev": "niet van toepassing: historie is een vraag van structuur, niet van vulling",
     "uit_vergunning": "deels",
     "uit_vergunning_toelichting": "Opeenvolgende besluiten -- wijziging, revisie, intrekking "
             "-- geven een tijdlijn, mits de publicatie ze aan elkaar koppelt.",
     "join": "nee", "waarom": "De REV-API heeft een /historie-pad per resource; het schema, de "
             "publicatie en het GIR-databasemodel hebben de tijdlijn hooguit deels. Een "
             "vergelijking over de tijd is daarmee aan één kant onmogelijk."},
    {"begrip": "Domino-relaties tussen Seveso-bedrijven",
     "rev_im": "geen tegenhanger",
     "gir_im": "wél aanwezig: datum dominoaanwijzing en /domino blootgesteld vanuit [0..*] op "
               "Seveso-inrichting, met de associatie 'domino veroorzakend naar'",
     "vgl_im": "Alleen GIR modelleert het.",
     "rev_db": "schema: geen veld en geen type. Publicatie: geen kolom en geen laag",
     "gir_db": "reg_domino_relatie met veroorzaker en blootgestelde; nooit gebouwd, en nu "
               "vervangen door een losse boolean op de MBA",
     "vgl_db": "In geen van beide databases als relatie aanwezig.",
     "vulgraad_rev": "niet van toepassing: het REV kent het begrip niet",
     "uit_vergunning": "nee",
     "uit_vergunning_toelichting": "De domino-aanwijzing is een eigen besluit van het bevoegd "
             "gezag, geen onderdeel van de omgevingsvergunning. Dit hoort bij een "
             "toezichtstandaard.",
     "join": "nee", "waarom": "Een relatie die alleen in GIR bestaat, en daar als vlag in "
             "plaats van als relatie. Welk bedrijf welk ander blootstelt, is in geen van beide "
             "registers te bevragen."},
]

# Wat dit lab zelf kan nakijken, en wat uit de documenten komt. Zonder dat onderscheid leest een
# analyse als één geheel terwijl de helft niet te verifiëren is.
HERKOMST = {
    "live": ["alle vier de schemabestanden van rev-portaal.nl/oas, elk apart opgehaald en "
             "hier geteld — inclusief de tab op regel 449 die er één onparseerbaar maakt",
             "de 58 verwijzingen in de API-specificatie, per doelbestand geteld: 43 envelop, "
             "8 inhoud, 7 geotypes",
             "de velden per objecttype in het berichtschema: welke 44 een vergunningnummer "
             "dragen, welke 11 Voidable zijn, en wat de enumeratie BevoegdGezag bevat",
             "dat IMEV óók als begrippenkader bestaat: /api/begrippen vindt 'kwetsbaar gebouw' "
             "onder conceptschema IMEV op definities.geostandaarden.nl",
             "de REV-WFS, waarop /wfs-kwaliteit al een scan draait tegen IMEV 3.0.2",
             "niveau 2 aan de REV-kant: verplichte velden en typen uit imev30-schema.yaml, en "
             "de kolommen en kolomtypen van alle 45 rev_public-lagen via DescribeFeatureType, "
             "beide opgehaald op 2026-12-08",
             "de vulgraad per begrip (ter informatie): de WFS-lagen over hun volle lengte "
             "geteld, 2026-12-08"],
    "document": ["het GIR 2.0 databasemodel — een intern ICTU-document, niet publiek te "
                 "bevragen; alle GIR-cijfers komen uit het pdf",
                 "het GIR 2.0 informatiemodel (november 2023) — aangeleverde modelset, geen "
                 "publieke URL. Beide GIR-cellen van de 2x2 zijn dus niet na te kijken; beide "
                 "REV-cellen wel",
                 "CIM-VTH-Flo, een werkversie waarvan de views en objecttypen in /vth staan"],
}


def overlap_telling() -> dict:
    """Hoeveel van de twaalf begrippen zijn te joinen, en hoeveel niet."""
    uit = {"ja": 0, "deels": 0, "nee": 0}
    for o in OVERLAP:
        uit[o["join"]] += 1
    return uit


def verwijzingen() -> dict:
    """De $ref's uit de API-specificatie, per doelbestand. Geteld, niet geschat."""
    uit = {a["bestand"]: a["verwijzingen"] for a in ARTEFACTEN if a["verwijzingen"]}
    return {"per_bestand": uit, "totaal": sum(uit.values()),
            "aandeel_envelop": uit["imev30-oas-schema.yaml"] / sum(uit.values())}


def telling() -> dict:
    return {"lagen": len(LAGEN), "vertalingen": len(VERTALINGEN),
            "bevindingen": len(BEVINDINGEN), "overlap": len(OVERLAP),
            "artefacten": len(ARTEFACTEN),
            "gir_artefacten": len(GIR_ARTEFACTEN),
            "refs_totaal": verwijzingen()["totaal"],
            "refs_envelop": verwijzingen()["per_bestand"]["imev30-oas-schema.yaml"],
            "refs_inhoud": verwijzingen()["per_bestand"]["imev30-schema.yaml"],
            "api_eigen_schemas": 0,
            **{f"join_{k}": v for k, v in overlap_telling().items()},
            "schema_voidable_velden": 11, "schema_voidable_plekken": 166,
            "schema_met_vergunningnummer": 44,
            "schema_definities": 168,
            **{f"schema_{k}": v for k, v in indeling().items()},
            "api_resourcefamilies": 2, "api_paden": 20,
            "gir_tabellen": 38, "gir_niet_gebouwd": 10,
            "cim_views": 7,
            **{f"wfs_{k}": v for k, v in REV_DB.items() if k != "peildatum"},
            **{f"uit_vergunning_{k.replace('.', '')}": sum(o["uit_vergunning"] == k for o in OVERLAP)
               for k in UIT_VERGUNNING}}


def analyse() -> dict:
    return {"bronnen": BRONNEN, "artefacten": ARTEFACTEN,
            "gir_artefacten": GIR_ARTEFACTEN, "lagen": LAGEN,
            "niveaus": NIVEAUS, "rev_db": REV_DB, "vulgraad": VULGRAAD,
            "doel": DOEL, "uit_vergunning": UIT_VERGUNNING,
            "vertalingen": VERTALINGEN, "overlap": OVERLAP, "bevindingen": BEVINDINGEN,
            "herkomst": HERKOMST, "telling": telling()}
