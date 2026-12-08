"""CIM-VTH-Flo, het rMBA en het REV naast elkaar -- en de twee leervragen die daarbij horen.

Het **rMBA** (register milieubelastende activiteiten) is een generiek register: van iedere
toegestane activiteit-uitvoering tien gegevens, met een verwijzing naar themaregisters zoals het
REV voor de specifieke gegevens. Het zegt zelf aan te sluiten op **CIM-VTH-Flo 1.0**. Het REV
draagt nu nog generieke én specifieke gegevens; een deel van die generieke gegevens zou in het
rMBA landen. Deze module legt de drie naast elkaar op het niveau van het informatiemodel.

**Bronnen en hun herkomst.**

* CIM-VTH-Flo: het begrippenkader `VTH_CiM_Kader.ttl` uit de publieke Geonovum-repo
  `vth-cim-flo`. De definities hieronder zijn daaruit letterlijk overgenomen.
* rMBA: de *Solutionarchitectuur voor de tijdelijke voorziening*, versie 1.0 van 26 maart 2026,
  vastgesteld in het Kernberaad Digitalisering VTH. Aangeleverd document, geen publieke URL.
  Elke uitspraak draagt een paginanummer (`p`): het nummer in de PDF-viewer, niet het gedrukte
  slidenummer, zodat zij eenduidig na te slaan is. Namen van personen uit het document staan
  hier bewust niet.
* REV: het berichtschema `imev30-schema.yaml` (publiek, zie /modellen). De tellingen zijn
  daaruit afgeleid.

**Wat deze module níet doet:** de drie beoordelen als goed of fout. Het rMBA wijkt op een paar
punten bewust af van het CIM, en zegt dat ook. Wat het document zegt (`uit_document`) en wat het
lab erin ziet (`lab`, `observatie`, `VALKUILEN`) staan steeds apart.
"""

BRONNEN = {
    "cim": {"naam": "CIM-VTH-Flo", "soort": "conceptueel informatiemodel",
            "houder": "Geonovum", "versie": "1.0, begrippenkader VTH",
            "vindplaats": "github.com/Geonovum/vth-cim-flo -- begrippenkaders/VTH_CiM_Kader.ttl",
            "rol": "de kapstok: begrippen en hun relaties voor het hele VTH-domein, zonder "
                   "uitspraak over velden of opslag"},
    "rmba": {"naam": "rMBA -- logisch gegevensmodel", "soort": "logisch gegevensmodel",
             "houder": "Programma Digitalisering VTH",
             "versie": "Solutionarchitectuur tijdelijke voorziening v1.0, 26 maart 2026",
             "vindplaats": "aangeleverd document, geen publieke URL",
             "rol": "het generieke register: tien gegevens per toegestane activiteit-uitvoering, "
                    "met een verwijzing naar themaregisters voor de rest"},
    "rev": {"naam": "REV -- IMEV-berichtschema", "soort": "informatiemodel + berichtschema",
            "houder": "Rijkswaterstaat / Geonovum", "versie": "IMEV 3.0",
            "vindplaats": "rev-portaal.nl/oas/imev30-schema.yaml",
            "rol": "een themaregister: generieke én specifieke gegevens over externe "
                   "veiligheid, voor 30 van de 212 MBA's in het Bal (rMBA-document p53)"},
}

# De definities uit het CIM-begrippenkader, letterlijk. Alleen de begrippen die in de
# vergelijking terugkomen.
CIM_DEFINITIES = {
    "Activiteit": "Type van menselijk handelen (of menselijk nalaten) waarbij, of waardoor een "
                  "verandering of effect in de fysieke leefomgeving wordt of kan worden "
                  "bewerkstelligd.",
    "Activiteituitvoering": "Menselijk handelen (of menselijk nalaten) waarbij, of waardoor een "
                            "verandering of effect in de fysieke leefomgeving wordt of kan "
                            "worden bewerkstelligd.",
    "VTH-object": "Een ruimtelijk object of samenstelling daarvan waarvoor wet- en regelgeving "
                  "ten aanzien van de fysieke leefomgeving van toepassing is en dat relevant is "
                  "te onderscheiden vanuit het oogpunt van de uitvoering van vergunningverlening, "
                  "toezicht en/of handhaving.",
    "Geo-object": "Fenomeen in de werkelijkheid dat direct of indirect is geassocieerd met een "
                  "plaats relatief ten opzichte van de aarde.",
    "Betrokkene": "Een ieder die uit hoofde van taken, rechten en/of verplichtingen een rol "
                  "speelt in het VTH-domein Fysieke Leefomgeving.",
    "VTH-instantie": "Een Niet-natuurlijk persoon die op wettelijke grondslag "
                     "vergunningverlening-, toezicht- en/of handhavingstaken uitvoert.",
    "Toestemming": "Toestemming van een bevoegd gezag voor het uitoefenen van bepaalde "
                   "activiteiten op een specifieke locatie in de fysieke leefomgeving.",
    "Activiteitmelding": "Een Verzoek zijnde een melding aan een bevoegd gezag over het "
                         "voornemen tot het uitvoeren van bepaalde activiteiten op een "
                         "specifieke locatie in de fysieke leefomgeving.",
    "Activiteitinformatie": "Een Verzoek zijnde het voldoen aan een informatieplicht met "
                            "betrekking tot het uitvoeren van bepaalde activiteiten op een "
                            "specifieke locatie in de fysieke leefomgeving.",
}

# Tellingen uit het REV-berichtschema (imev30-schema.yaml), gecontroleerd 2026-12-08.
REV_SCHEMA = {
    "objecttypen_met_activiteit": 44,     # idActiviteitTR aanwezig én verplicht
    "activiteit_waarden": 30,             # verschillende vaste waarden, incl. 'Niet beschikbaar'
    "kvk_objecttypen": 2,                 # kvkNummerExploitant (verplicht in beide)
    "bag_objecttypen": 2,                 # idNummeraanduidingBAG (nergens verplicht)
    "geometrie_objecttypen": 27,          # verplicht in 24
    "stof_objecttypen": 8,                # maatgevendeStof, verplicht in alle 8
    "bevoegdgezag_verplicht": 0,
}

# De drie naast elkaar, begrip voor begrip. `rmba_p` is de pagina in de solutionarchitectuur.
# `landt` zegt of het REV-gegeven in het rMBA kan landen: ja / deels / nee.
VERGELIJKING = [
    {"begrip": "Het type activiteit",
     "cim": "ACTIVITEIT: het type handelen, los van wie het waar doet",
     "rmba": "object Activiteit met alleen Activiteit-ID: de IMOW-code uit het DSO. Naam, "
             "groep en regels worden in het DSO opgezocht, niet aangeleverd. Voor een "
             "detailactiviteit wordt de code uit de Detailactiviteit API gebruikt",
     "rmba_p": "12, 40, 42",
     "rev": "idActiviteitTR, verplicht in alle 44 objecttypen, maar per objecttype één vaste "
            "waarde (bijv. nl.imow-mnre1034.activiteit.SevesoInrichting); 30 verschillende "
            "waarden, waaronder 'Niet beschikbaar'. Daarnaast balActiviteit als lijst van teksten",
     "landt": "ja",
     "observatie": "Alle drie hetzelfde begrip, en rMBA en REV gebruiken allebei de IMOW-code. "
                   "Maar het REV legt de activiteit vast in het objecttype zelf: wie een "
                   "SevesoInrichting aanlevert, levert daarmee de activiteit. Het rMBA laat de "
                   "bronhouder de code per uitvoering aanleveren en zoekt de rest op in het DSO. "
                   "Bij het REV volgt de activiteit dus uit het model; bij het rMBA is ze een "
                   "gegeven."},
    {"begrip": "Het uitvoeren van een activiteit",
     "cim": "ACTIVITEITUITVOERING: één van de twee kernen van het model",
     "rmba": "object Activiteituitvoeringkwalificatie: één record per plicht per "
             "(detail)activiteit. Komt er een nieuwe aanvraag met een andere kwalificatie, dan "
             "is het een nieuwe uitvoering. Sleutel AUK-ID: uniek per bronhouder, met het OIN "
             "van de bronhouder als voorloopcode",
     "rmba_p": "12, 40, 43",
     "rev": "het EV-objecttype zelf (bijv. SevesoInrichting) met identificatie; één object per "
            "risicobron, niet per plicht",
     "landt": "deels",
     "observatie": "Drie korrelgroottes voor hetzelfde begrip: het CIM telt uitvoeringen, het "
                   "rMBA uitvoeringen maal plichten, het REV risicobronnen. Wie koppelt, krijgt "
                   "geen één-op-één maar een veel-op-veel. Het document noemt de afwijking van "
                   "het CIM zelf en voert er een eigen term voor in (p12, voetnoot 2; p40)."},
    {"begrip": "Vergunning, melding of informatieplicht",
     "cim": "drie eigen objecttypen: TOESTEMMING, ACTIVITEITMELDING en ACTIVITEITINFORMATIE",
     "rmba": "attribuut Kwalificatie, één van drie waarden: Vergunningplicht, Meldingsplicht, "
             "Informatieplicht. Zorgplicht valt erbuiten. Geen besluit- of "
             "vergunningidentificatie",
     "rmba_p": "10, 43",
     "rev": "vergunningsPlicht als boolean (verplicht), basisVergunningNummer (verplicht, maar "
            "met Voidable) en datumVergunningOfMelding",
     "landt": "deels",
     "observatie": "Het CIM maakt van elke plicht een ding met een eigen identiteit, het rMBA "
                   "een waarde in een lijst, het REV een ja/nee. Het vergunningnummer, dat in "
                   "het REV wel een plek heeft, heeft in het rMBA geen plek. 'Vergunningplichtig' "
                   "is uit het rMBA af te leiden, het nummer niet."},
    {"begrip": "De plek",
     "cim": "VTH-OBJECT (de tweede kern: een ruimtelijk object of samenstelling waarvoor "
            "regels gelden) en GEO-OBJECT (de verbinding met de basisregistraties)",
     "rmba": "alleen Geo-object, als samenvoeging van Geo-object en VTH-object; VTH-object is "
             "bewust niet gemodelleerd. Geo-object is een verwijzing (BAG, kadastraal perceel, "
             "BGT). De geometrie op de uitvoering is verplicht en leidend",
     "rmba_p": "40, 44",
     "rev": "een eigen geometrie (in 27 objecttypen, verplicht in 24); BAG-verwijzing in maar 2 "
            "objecttypen; een SevesoInrichting verwijst met 'heeft' naar haar onderdelen",
     "landt": "ja",
     "observatie": "Het rMBA laat de tweede kern van het CIM weg. Het REV heeft er juist iets "
                   "dat erop lijkt: een inrichting als samenstelling van onderdelen. Wat het "
                   "rMBA overslaat, is dus precies wat een themaregister als het REV nodig heeft. "
                   "Die samenstelling blijft dan in het themaregister in plaats van in het "
                   "gedeelde model."},
    {"begrip": "Wie het uitvoert",
     "cim": "BETROKKENE in een rol, met NIET-NATUURLIJK PERSOON en VESTIGING",
     "rmba": "Betrokkene in de rol Verantwoordelijke: één veld Verantwoordelijke-ID met 'KVK_' "
             "of 'VES_' voor het nummer; bij een particulier alleen de tekst 'Particulier', geen "
             "BSN",
     "rmba_p": "22, 41, 43, 44",
     "rev": "kvkNummerExploitant (lijst, verplicht) en vestigingsnummerExploitant als losse "
            "velden, maar in maar 2 van de objecttypen",
     "landt": "ja",
     "observatie": "Hetzelfde begrip, dezelfde bron (het Handelsregister). Maar het rMBA stopt "
                   "het soort sleutel in de tekst van de sleutel zelf: een voorvoegsel dat elke "
                   "afnemer moet ontleden. In het REV ontbreekt de exploitant in de meeste "
                   "objecttypen; daar is het rMBA voor het REV een winst."},
    {"begrip": "Het bevoegd gezag",
     "cim": "VTH-INSTANTIE: een organisatie met een wettelijke VTH-taak",
     "rmba": "Betrokkene in de rol bevoegd gezag, via het OIN; precies één per uitvoering, en "
             "getoetst tegen het COR",
     "rmba_p": "12, 22, 41",
     "rev": "bevoegdGezag als bestuurslaag (rijk, provincie, gemeente, gegevenInTransitie), in "
            "geen enkel objecttype verplicht; daarnaast een verplichte bronhoudercode van 3-6 "
            "tekens",
     "landt": "ja",
     "observatie": "Hier is het rMBA strenger én preciezer dan het REV: het noemt de "
                   "organisatie, niet de laag, en eist haar. Het document zegt zelf dat "
                   "themaregisters gegevens als bevoegd gezag, geometrie en begindatum in de "
                   "toekomst niet meer hoeven te registreren maar uit het rMBA kunnen betrekken "
                   "(p17)."},
    {"begrip": "Vanaf wanneer",
     "cim": "geen eigen begrip in het begrippenkader",
     "rmba": "GereguleerdeBegindatum: de datum waarop de kwalificatie van kracht werd; lag die "
             "vóór 2024, dan 1-1-2024. GereguleerdeEinddatum: leeg is actueel, gevuld is "
             "historisch",
     "rmba_p": "10, 43",
     "rev": "beginGeldigheid (verplicht): 'start van de periode gedurende welke deze instantie "
            "van het object geldig is in de werkelijkheid'; en apart datumVergunningOfMelding",
     "landt": "deels",
     "observatie": "Een valkuil bij het overzetten: het rMBA-begin is niet het REV-begin. "
                   "GereguleerdeBegindatum hoort bij datumVergunningOfMelding, niet bij "
                   "beginGeldigheid. En 1-1-2024 voor alles wat ouder is, is een afspraak die "
                   "eruitziet als een feit."},
    {"begrip": "Specifieke gegevens (zoals de stof)",
     "cim": "geen eigen begrip in het begrippenkader",
     "rmba": "bewust niet: alleen generieke gegevens. Specifieke gegevens blijven in "
             "themaregisters (REV, CVGG, ZZS, KRD); aanleveren daaraan blijft zoals het is",
     "rmba_p": "17",
     "rev": "maatgevendeStof (stof met CAS-nummer, of stofcategorie), verplicht in alle 8 "
            "objecttypen waar hij voorkomt; plus hoeveelheden en installatiekenmerken",
     "landt": "nee",
     "observatie": "Hier is de verdeling helder: wat per thema verschilt, blijft in het thema."},
    {"begrip": "De verbinding tussen de registers",
     "cim": "geen: het CIM spreekt niet over registers",
     "rmba": "object Thema-registratie: AUK-ID, Themaregistratie-Id (met voorvoegsel zoals "
             "'REV_') en Referentiebron (REV, CVGG, KRD of ZZS); een uitvoering kan in meer "
             "themaregisters voorkomen",
     "rmba_p": "17, 41, 44",
     "rev": "geen veld voor een rMBA-sleutel",
     "landt": "nee",
     "observatie": "De verbinding loopt nu één kant op: het rMBA kent het REV, het REV kent het "
                   "rMBA niet. Het document noemt de terugweg (de ID van de activiteit-uitvoering "
                   "registreren in het themaregister), maar zet die buiten scope (p17). Tot dan "
                   "staan de generieke gegevens in beide registers."},
    {"begrip": "Historie",
     "cim": "geen eigen begrip in het begrippenkader",
     "rmba": "de tijdelijke voorziening bouwt geen historie op; wel markeert een einddatum een "
             "uitvoering als historisch",
     "rmba_p": "18, 43",
     "rev": "geen historietype in het schema; de REV-API heeft wel een /historie-pad",
     "landt": "nee",
     "observatie": "Wie was op een bepaalde datum verantwoordelijk of bevoegd? Niet te "
                   "beantwoorden in het rMBA, net als in de REV-publicatie en het "
                   "GIR-databasemodel."},
]

# Wat van het REV in het rMBA zou landen, veld voor veld. Het REV draagt voor 30 van de 212
# MBA's generieke én specifieke gegevens (p53); de generieke zijn de kandidaten.
REV_NAAR_RMBA = [
    {"rev": "identificatie", "rmba": "AUK-ID, via Thema-registratie",
     "landt": "deels", "let_op": "geen gedeelde sleutel: het rMBA verwijst naar het REV, niet "
                                 "andersom"},
    {"rev": "idActiviteitTR", "rmba": "Activiteit-ID (IMOW-code)", "landt": "ja",
     "let_op": "zelfde soort code; in het REV vast per objecttype, in het rMBA per uitvoering "
               "aangeleverd"},
    {"rev": "bevoegdGezag", "rmba": "Bevoegd-Gezag-ID (OIN)", "landt": "ja",
     "let_op": "het rMBA is preciezer: organisatie in plaats van bestuurslaag"},
    {"rev": "bronhoudercode", "rmba": "OIN als voorloopcode in AUK-ID", "landt": "deels",
     "let_op": "twee sleutels voor dezelfde bronhouder: een code van 3-6 tekens tegenover een "
               "OIN"},
    {"rev": "geometrie", "rmba": "Geometrie op de uitvoering", "landt": "ja",
     "let_op": "in het rMBA verplicht en leidend"},
    {"rev": "idNummeraanduidingBAG", "rmba": "Geo-object, NEN3610-ID", "landt": "ja",
     "let_op": "het rMBA staat ook kadastraal perceel en BGT toe"},
    {"rev": "kvkNummerExploitant, vestigingsnummerExploitant",
     "rmba": "Verantwoordelijke-ID ('KVK_' of 'VES_' + nummer)", "landt": "ja",
     "let_op": "twee velden worden één veld met een voorvoegsel"},
    {"rev": "vergunningsPlicht", "rmba": "Kwalificatie", "landt": "ja",
     "let_op": "het rMBA onderscheidt ook melding en informatieplicht"},
    {"rev": "datumVergunningOfMelding", "rmba": "GereguleerdeBegindatum", "landt": "ja",
     "let_op": "niet te verwarren met beginGeldigheid; en het rMBA zet oudere data op 1-1-2024"},
    {"rev": "basisVergunningNummer", "rmba": "geen plek", "landt": "nee",
     "let_op": "de vergunningidentificatie verdwijnt bij de stap naar het rMBA"},
    {"rev": "maatgevendeStof, hoeveelheden, contouren", "rmba": "blijft in het REV",
     "landt": "nee", "let_op": "via de verwijzing te raadplegen, niet in het rMBA te bevragen"},
]

# Valkuilen die andere standaarden en registers kunnen meenemen. Observaties van het lab, elk
# met waar zij in het document zichtbaar is. `ook_bij` maakt het tot een patroon en niet tot
# kritiek op één register.
VALKUILEN = [
    {"kop": "Afwijken van het CIM zonder het CIM aan te passen",
     "wat": "Het rMBA voert 'activiteituitvoeringkwalificatie' in en laat VTH-object weg. Beide "
            "bewust en beargumenteerd. Maar de afwijking blijft in het rMBA; het CIM zegt nog "
            "steeds iets anders. Zo ontstaan er per register eigen varianten van één kapstok.",
     "p": "12, 40", "ook_bij": "GIR, dat naast het CIM een eigen informatiemodel heeft"},
    {"kop": "Het soort sleutel in de tekst van de sleutel",
     "wat": "'KVK_' of 'VES_' voor het nummer, 'REV_' voor de themaregistratie, een OIN voor de "
            "AUK-ID. Elke afnemer moet ontleden voordat hij kan koppelen, en een typefout in het "
            "voorvoegsel is een stille fout.",
     "p": "43, 44", "ook_bij": "de REV-publicatie, met JSON in een tekstkolom (/modellen)"},
    {"kop": "Een koppeling die maar één kant op loopt",
     "wat": "Het rMBA verwijst naar het REV, het REV niet naar het rMBA. De terugweg staat in "
            "het document, maar buiten scope. Tot dan staan de generieke gegevens dubbel en "
            "kunnen ze uit elkaar lopen.",
     "p": "17", "ook_bij": "REV en GIR, die alleen via KvK en BAG te koppelen zijn (/modellen)"},
    {"kop": "Een afspraak die eruitziet als een feit",
     "wat": "Alles wat vóór 2024 van kracht werd, krijgt 1-1-2024 als begindatum. Wie het "
            "register leest, ziet een datum, geen afspraak. IMEV heeft hiervoor een vorm: een "
            "verplichte reden bij een ontbrekende waarde (Voidable). Het rMBA niet.",
     "p": "10, 43", "ook_bij": "1901-01-01 als opvuldatum in de REV-publicatie"},
    {"kop": "Dezelfde naam, een andere betekenis",
     "wat": "rMBA-begindatum is 'van kracht geworden', REV-beginGeldigheid is 'geldig in de "
            "werkelijkheid'. Wie ze bij het overzetten gelijkstelt, krijgt een schoon register "
            "met de verkeerde datum.",
     "p": "43", "ook_bij": "'bevoegd gezag' als laag in het REV en als organisatie in het rMBA"},
    {"kop": "De vergunningidentificatie valt weg",
     "wat": "Het rMBA legt de plicht vast, maar niet het besluit en niet het nummer. Daarmee "
            "draagt geen van de registers in deze vergelijking de identificatie van het besluit "
            "betrouwbaar. Voor een vergunningstandaard is dat het eerste gat om te dichten.",
     "p": "43", "ook_bij": "GIR-databasemodel (vergunning buiten scope), REV (nummer of reden)"},
    {"kop": "Geen historie in een tijdelijke voorziening",
     "wat": "De tijdelijke voorziening bouwt geen historie op. Wat op een datum gold, is niet "
            "terug te vinden. Voor een tijdelijke voorziening verdedigbaar, maar tijdelijk duurt "
            "hier 2-3 jaar.",
     "p": "5, 18", "ook_bij": "REV-publicatie en GIR-databasemodel"},
    {"kop": "Criteria zonder modelcriterium",
     "wat": "De voorziening werd gekozen op robuustheid, tijd, geld en ETL. Een criterium als "
            "'past de voorziening bij het vastgestelde model' ontbrak, terwijl de gekozen "
            "voorziening het model wil overnemen.",
     "p": "25, 56", "ook_bij": None},
    {"kop": "Een positie die nog niet vastligt",
     "wat": "Het rMBA is een tijdelijke voorziening in afwachting van een stelselarchitectuur "
            "die nog in ontwikkeling is. Het document zegt zelf dat nog niet bekend is welke "
            "eisen het stelsel aan het rMBA gaat stellen. Wie nu op het rMBA bouwt, bouwt op "
            "een plek die nog kan verschuiven.",
     "p": "5", "ook_bij": None},
]

# Wat andere registers juist kunnen overnemen. Zonder deze lijst leest de pagina als kritiek,
# terwijl het document een paar dingen doet die elders ontbreken.
GOEDE_PRAKTIJKEN = [
    {"kop": "Een bron per attribuut",
     "wat": "Bijlage A zegt per attribuut waar het vandaan komt: aangeleverd door de "
            "bronhouder, uit het DSO, of afgeleid door het register.",
     "p": "42-44"},
    {"kop": "Model eerst, voorziening daarna",
     "wat": "De gegevensset werd vastgesteld (8 juli 2024) voordat de voorziening gekozen was. "
            "Daardoor kon de voorziening gewisseld worden zonder het model te heroverwegen.",
     "p": "5"},
    {"kop": "Toetsen tegen basisregistraties",
     "wat": "OIN tegen het COR, IMOW-code tegen het DSO, geometrie binnen Nederland. "
            "Kwaliteit als conformiteit met een externe bron, niet alleen als 'veld gevuld'.",
     "p": "22"},
    {"kop": "Grondslag en doelbinding",
     "wat": "Er is juridisch onderzocht op welke grondslag de gegevens worden uitgevraagd en "
            "met welk doel. Daardoor blijft het model klein, en is elke uitbreiding een "
            "besluit.",
     "p": "12"},
    {"kop": "De afwijking van het CIM benoemd",
     "wat": "Waar het rMBA afwijkt, staat het er met reden bij. Dat maakt de afwijking "
            "bespreekbaar in plaats van stil.",
     "p": "12, 40"},
]

# De twee leervragen van het VTH-leerspoor. `uit_document` is na te slaan; `lab` is een lezing.
LEERVRAGEN = [
    {"vraag": "Wat waren de behoeften van VTH, en hoe is bepaald hoe de voorzieningen daar "
              "invulling aan kunnen geven?",
     "uit_document": [
         {"kop": "De behoefte",
          "tekst": "Een definitiestudie (2023) bracht de behoefte aan een uniforme registratie "
                   "van MBA's en een landelijk register in beeld. Het register moet drie dingen "
                   "mogelijk maken: landelijke en bovenregionale overzichten van activiteiten en "
                   "hun impact, leren van ervaringen elders, en inzicht over de grenzen van de "
                   "eigen organisatie en het eigen werkgebied heen.",
          "p": "5, 9"},
         {"kop": "Waarom nu, en tijdelijk",
          "tekst": "De architectuur van het digitale VTH-stelsel is nog in ontwikkeling. "
                   "Bronhouders willen nu al ondersteuning bij kwaliteitsborging, en wachten is "
                   "niet wenselijk. Daarom een tijdelijke voorziening voor 2-3 jaar.",
          "p": "5"},
         {"kop": "Eerst het gegevensmodel, dan de voorziening",
          "tekst": "De gegevensset werd op 8 juli 2024 vastgesteld, het besluit tot een "
                   "tijdelijke voorziening viel op 4 september. De keuze voor de voorziening "
                   "volgde daarna, op vijf criteria van de stuurgroep (17 september 2024): "
                   "meerjarig robuust, binnen 3-6 maanden te realiseren, beperkte investering "
                   "voor de voorziening, beperkte investering voor bronhouders, en "
                   "ondersteuning van een ETL-proces.",
          "p": "5, 56"},
         {"kop": "De afweging",
          "tekst": "Vijf varianten: Inspectieview, I-GO, REV, REV met I-GO, en Inspectieview "
                   "met I-GO. De laatste scoorde het best. Doorslaggevend: alle "
                   "omgevingsdiensten en beide rijksinspecties leveren al geautomatiseerd aan "
                   "Inspectieview; het REV vroeg minstens een jaar en een factor 5 meer aan "
                   "ontwikkel- en beheerkosten; en 18 omgevingsdiensten leveren nog niet "
                   "geautomatiseerd aan het REV.",
          "p": "24, 62"},
     ],
     "lab": [
         "Geen van de vijf criteria gaat over het informatiemodel. Ze meten robuustheid, tijd, "
         "geld en ETL. Het REV scoorde laag op tijd en kosten, terwijl het voor 30 MBA's al het "
         "rijkste model heeft. Dat het model eerst werd vastgesteld en de voorziening daarna, "
         "maakt het model onafhankelijk van het gereedschap: een sterke keuze. Maar het "
         "document zegt ook dat Inspectieview het gegevensmodel van het rMBA wil overnemen "
         "(p25). Dan gaat het model met het gereedschap mee.",
         "De behoefte is geformuleerd als behoefte van gebruikers (overzicht, leren, over "
         "grenzen kijken). De criteria zijn die van de bouwers en de bronhouders. Of een "
         "voorziening de gebruikersbehoefte dient, wordt daarmee niet gemeten, alleen of zij "
         "snel en betaalbaar te vullen is.",
     ]},
    {"vraag": "Wat ga je dataficeren of registreren? Hoe ben je daar gekomen, welke keuzes en "
              "overwegingen waren er, en welke valkuilen kunnen andere standaarden en registers "
              "meenemen?",
     "uit_document": [
         {"kop": "Wat",
          "tekst": "Tien generieke gegevens per toegestane activiteit-uitvoering. Alleen wat "
                   "vergund, gemeld of informatieplichtig is (geen zorgplicht), en alleen wat "
                   "actueel is of na 1-1-2024 historisch werd. Geen specifieke gegevens, geen "
                   "BSN bij particulieren, geen historie.",
          "p": "10, 12, 18"},
         {"kop": "Hoe (proces)",
          "tekst": "Vijftien versies in ruim twee jaar (februari 2024 tot maart 2026): "
                   "projectteam, klankbordgroepen van bronhouders en gebruikers, stelsel- en "
                   "domeinarchitecten, de architectuurraad en de koepels, en een consultatie bij "
                   "omgevingsdiensten, leveranciers en koepels. Na die consultatie is het model "
                   "nog aangepast om beter op CIM-VTH-Flo aan te sluiten.",
          "p": "2, 3"},
         {"kop": "Keuzes en overwegingen",
          "tekst": "De activiteit als basis, omdat de Omgevingswet daar de regels aan "
                   "verbindt. Een eigen term (activiteituitvoeringkwalificatie) waar het CIM niet "
                   "paste. VTH-object weggelaten, Geo-object als verwijzing naar "
                   "basisregistraties. CSV-bestandsoverdracht, omdat bronhouders dat al aan "
                   "Inspectieview leveren. Een bron per attribuut, en grondslag en doelbinding "
                   "juridisch onderzocht. Open punten: de reikwijdte (informatieplichtige "
                   "activiteiten buiten hoofdstuk 3 van het Bal), de definitie van de "
                   "detailactiviteit, en de richtlijnen voor registratie van de uitvoering, die "
                   "bij het project Eenheid van Taal liggen.",
          "p": "6, 10, 12, 18, 40, 42"},
     ],
     "lab": [v["kop"] for v in VALKUILEN],
    },
]


def telling() -> dict:
    landt = {k: sum(r["landt"] == k for r in REV_NAAR_RMBA) for k in ("ja", "deels", "nee")}
    return {"begrippen": len(VERGELIJKING), "rev_velden": len(REV_NAAR_RMBA),
            **{f"landt_{k}": v for k, v in landt.items()},
            "valkuilen": len(VALKUILEN), "goede_praktijken": len(GOEDE_PRAKTIJKEN),
            "rmba_gegevens": 10, "rmba_objecten": 5, "cim_definities": len(CIM_DEFINITIES)}


def analyse() -> dict:
    return {"bronnen": BRONNEN, "cim_definities": CIM_DEFINITIES, "rev_schema": REV_SCHEMA,
            "vergelijking": VERGELIJKING, "rev_naar_rmba": REV_NAAR_RMBA,
            "leervragen": LEERVRAGEN, "valkuilen": VALKUILEN,
            "goede_praktijken": GOEDE_PRAKTIJKEN, "telling": telling()}
