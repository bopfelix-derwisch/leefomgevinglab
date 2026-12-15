"""De stelselmaquette: waar de informatieobjecten van de VTH-keten wonen, van nu naar federatief.

**Wat dit is.** Een maquette van het informatiestelsel, niet van de voorzieningen. Vier gebieden
liggen naast elkaar, zoals op de plaat van de doelarchitectuur: het **aanbod** (bronhouders), de
**thematische dataspaces**, de **procesdataspaces** (de VTH-keten over de thema's heen) en de
**vraag** (gebruikers). Daarop staan de belangrijkste informatieobjecten -- een bedrijf, een
activiteit, een besluit, een voorschrift, een meting, een inspectie -- en de tijdmachine laat
zien hoe zij verhuizen: van vijf kopieën achter vijf portalen, via twee rijksportalen, naar één
bron met verwijzingen.

**Waarom informatieobjecten en geen voorzieningen.** `/maquette` (de doorsnede) en
`/api/maquette/transitie` (de plateaus en voorzieningen uit de roadmap) laten zien wíé wat
doet. Wat een federatief stelsel laat slagen of vastlopen is iets anders: of een gegeven op één
plek staat en elders met een sleutel kan worden gevonden. Daarom heeft elk object hier een
**rol** per plek (bron, kopie, verwijzing, ontbreekt) en een **sleutel**, en die sleutel wordt
niet hier beoordeeld maar uit de vergelijkingen die het lab al heeft (`/modellen`, `/digiv`,
`/rmba`, `/imgeluid`) live opgehaald. Een verwijzing zonder gedeelde sleutel is geen verwijzing
maar een belofte -- en dat ziet de lezer aan de kleur van de draad.

**Wat uit een bron komt en wat van dit lab is.**

* De vier gebieden en hun rijen volgen de concept-doelarchitectuur 2037 (aanbod, knooppunt met
  thematische dataspaces, vraag) en de plaat *VTH-informatiestelsel: nu – transitie –
  federatief doelbeeld* (lokale bronnen, tijdelijke landelijke registratiefuncties, federatieve
  informatiediensten, taakgerichte informatieproducten, de vier afbouwcriteria). De splitsing
  van het knooppunt in thematische dataspaces en procesdataspaces is de vraag van de
  opdrachtgever; de plaat noemt daarnaast al "VTH-kerninformatie" en "toezicht en inspectie".
* Het **tussenbeeld met twee rijksportalen** -- één voor bronhouders, één voor afnemers -- is de
  opdracht zelf. Wat zo'n portaal doet komt uit de roadmapfase 2028-2030 (validatieframework,
  terugmeldvoorziening, catalogus met kwaliteitsinformatie, kaartlagen als OGC-diensten).
* **De plaatsing van elk object per stap is een lezing van dit lab.** Geen van de bronnen zegt
  per informatieobject waar het in 2031 staat. De plaatsing volgt de fasetekst uit de roadmap
  waar die er is (REV, GIR, LMA, rMBA) en het principe "data bij de bron" waar die er niet is.
* De **bevindingen** per object komen uit de pagina's van dit lab, live.

**Niets hiervan is vastgesteld beleid.** De doelarchitectuur noemt zichzelf een werkhypothese.
"""
from __future__ import annotations

from leefomgevinglab.usecases import digiv, imgeluid, maquette, modellen, rmba

# -- de vier gebieden --------------------------------------------------------------------------

ZONES = [
    {"id": "aanbod", "naam": "Aanbod", "kop": "Aanbod-ecosysteem", "wie": "bronhouders",
     "wat": "Waar gegevens ontstaan: bij het bevoegd gezag, de planmaker, de beheerder van een "
            "meetnet en de basisregistraties.",
     "doel_2037": "Geen aanleverportalen meer: de bron ontsluit zelf, met metadata, herkomst en "
                  "herstel na terugmelding.",
     "kleur": "#4fc3f7",
     "rijen": [{"id": "zaak", "naam": "VTH- en zaaksystemen"},
               {"id": "regels", "naam": "Plan- en regelsystemen"},
               {"id": "meet", "naam": "Meetnetten en geo-bronnen"}]},
    {"id": "thema", "naam": "Thematische dataspaces", "kop": "Dataspaces per milieuthema",
     "wie": "per thema",
     "wat": "Per milieuthema één plek die de kwaliteit borgt en informatieproducten maakt, "
            "zonder zelf de bron te zijn. Bodem en lucht horen hier ook; dit lab heeft daar "
            "nog niets over.",
     "doel_2037": "Kwaliteitsborging en informatieproducten, geen extra kopie van de data.",
     "kleur": "#b39ddb",
     "rijen": [{"id": "water", "naam": "Water en lozingen"},
               {"id": "ev", "naam": "Externe veiligheid"},
               {"id": "geluid", "naam": "Geluid"},
               {"id": "afval", "naam": "Afval en grondstoffen"}]},
    {"id": "proces", "naam": "Procesdataspaces", "kop": "Dataspaces voor procesinformatie",
     "wie": "de VTH-keten",
     "wat": "Wat over de thema's heen loopt: het vergunnen, het toezicht en de handhaving. Hier "
            "landt de VTH-kerninformatie.",
     "doel_2037": "Eén plek per stap in de keten, met verwijzingen naar de bron.",
     "kleur": "#e0a96d",
     "rijen": [{"id": "vergunnen", "naam": "Van aanvraag naar besluit"},
               {"id": "toezicht", "naam": "Van risicobeeld naar inspectie"},
               {"id": "handhaven", "naam": "Van signaal naar handhaving"}]},
    {"id": "vraag", "naam": "Vraag", "kop": "Vraag-ecosysteem", "wie": "gebruikers",
     "wat": "Wie de gegevens gebruikt: met taakgerichte informatieproducten en met eigen "
            "gereedschap.",
     "doel_2037": "Gebruikers combineren consumeerbare data zelf.",
     "kleur": "#2ecc8f",
     "rijen": [{"id": "vth", "naam": "Vergunningverleners en toezichthouders"},
               {"id": "beleid", "naam": "Beleid en waterbeheer"},
               {"id": "bedrijf", "naam": "Bedrijven en initiatiefnemers"},
               {"id": "burger", "naam": "Burgers en eigen (AI-)tools"}]},
]

# De landelijke voorzieningen van het stelsel: DSO-LV (met LVBB, Ozon, Omgevingsloket en
# Stelselcatalogus) en IPLO. Op de plaat staan ze in het knooppunt, naast de thematische
# dataspaces, maar ze zijn zelf geen dataspace en ook geen tijdelijke voorziening: het is de
# wettelijke route voor bekendmaken, beschikbaarstellen en aanvragen. Daarom geen vijfde gebied,
# maar een strook achter de twee dataspace-gebieden.
STELSEL = {"id": "stelsel", "naam": "Landelijke voorzieningen", "kop": "Landelijke voorzieningen",
           "wie": "DSO-LV en IPLO, in beheer bij het Rijk",
           "wat": "De infrastructuur van het stelsel onder de Omgevingswet: de LVBB maakt regels "
                  "en besluiten bekend, Ozon stelt ze beschikbaar, het Omgevingsloket ontvangt "
                  "aanvragen en meldingen, de Stelselcatalogus en IPLO leggen de begrippen uit. "
                  "Op de plaat staan ze in het knooppunt naast de thematische dataspaces, maar "
                  "het zijn geen dataspaces.",
           "doel_2037": "Blijft: de wettelijke route voor bekendmaken, beschikbaarstellen en "
                        "aanvragen. Geen tijdelijke voorziening, dus geen afbouw.",
           "kleur": "#7f8fa6",
           "rijen": [{"id": "regels", "naam": "Bekendmaken en beschikbaarstellen (LVBB, Ozon)"},
                     {"id": "loket", "naam": "Loket en begrippen (Omgevingsloket, "
                                             "Stelselcatalogus, IPLO)"}]}

# Het stelsel van basisregistraties: een eigen laag onder alles, die er nu al is en in geen van de
# stappen verandert. Wettelijk aangewezen, met een eigen beheerder en verplicht gebruik door de
# overheid. Alleen de basisregistraties die een informatieobject hier als bron heeft, plus twee
# referentiegegevens die even stabiel en gedeeld zijn (OIN, Aquo/CAS) -- als zodanig benoemd.
BASIS = {"id": "basis", "naam": "Basisregistraties", "kop": "Stelsel van basisregistraties",
         "wie": "beheerders: KvK, Kadaster, TNO; referentie: Logius, Informatiehuis Water",
         "wat": "De basisregistraties bestaan al en hebben een wettelijke beheerder. De overheid "
                "moet ze gebruiken, dus elke dataspace verwijst ernaar in plaats van zelf een "
                "bedrijf of adres bij te houden. Het OIN en de stofcodes van Aquo en CAS staan "
                "hier ook, omdat ze net zo stabiel zijn en net zo gedeeld worden, maar het is "
                "referentiedata en geen basisregistratie. In deze maquette verandert deze laag "
                "niet: wat verschuift, staat erboven.",
         "doel_2037": "Hetzelfde als nu. De doelarchitectuur vraagt hier niets nieuws.",
         "kleur": "#9fb3c8",
         "rijen": [{"id": "hr", "naam": "Handelsregister (KvK)"},
                   {"id": "bag", "naam": "BAG en BGT (Kadaster)"},
                   {"id": "brk", "naam": "BRK (Kadaster)"},
                   {"id": "bro", "naam": "BRO (TNO)"},
                   {"id": "oin", "naam": "OIN (Logius), referentie"},
                   {"id": "aquo", "naam": "Aquo en CAS, referentie"}]}
ZONE = {z["id"]: z for z in [*ZONES, STELSEL, BASIS]}

ROLLEN = {
    "bron": {"naam": "Bron", "wat": "Hier ontstaat het gegeven en hier wordt het bijgehouden."},
    "kopie": {"naam": "Kopie", "wat": "Aangeleverd en apart bijgehouden. Wijzigt de bron, dan "
                                      "moet de kopie opnieuw."},
    "verwijzing": {"naam": "Verwijzing", "wat": "De dataspace wijst naar de bron en zegt hoe "
                                                "goed het gegeven is, zonder het over te "
                                                "nemen."},
    "ontbreekt": {"naam": "Ontbreekt", "wat": "Hier hoort het gegeven, maar er is geen "
                                              "voorziening voor."},
    "product": {"naam": "Informatieproduct", "wat": "Samengesteld voor een taak, uit gegevens "
                                                    "die elders staan."},
}

# -- de tijdmachine ----------------------------------------------------------------------------

_PLATEAU = {p["id"]: p for p in maquette.PLATEAUS}

STOPS = [
    {"id": "nu", "label": "Nu", "jaren": "2026", "plateau": "p2026",
     "naam": "Elk register een eigen ingang",
     "wat": "Bronhouders leveren dezelfde gegevens aan meerdere registers, elk met een eigen "
            "aanleverportaal, en gebruikers zoeken elk register in een eigen viewer op. Een "
            "vergunning staat zo op meerdere plekken, en geen van de kopieën weet van de andere."},
    {"id": "portalen", "label": "Tussenbeeld 1", "jaren": "2027-2030", "plateau": "p2830",
     "naam": "Twee rijksportalen",
     "wat": "Het Rijk beheert één portaal voor bronhouders (aanleveren, valideren, terugmelden) "
            "en één voor afnemers (vinden, bekijken, ophalen). De registers blijven, maar achter "
            "dezelfde ingang en met dezelfde controle. Het zijn nog steeds kopieën."},
    {"id": "federeren", "label": "Tussenbeeld 2", "jaren": "2031-2033", "plateau": "p3133",
     "naam": "Bronnen leveren zelf",
     "wat": "Wie het kan, levert via een eigen gegevensdienst, en de dataspace houdt een "
            "verwijzing in plaats van een kopie. De portalen blijven alleen voor wie dat nog niet "
            "kan, en gaan per bron dicht zodra de vier afbouwcriteria gehaald zijn."},
    {"id": "doel", "label": "Doelbeeld", "jaren": "2037", "plateau": "p3437",
     "naam": "Federatief, met data bij de bron",
     "wat": "Geen aanleverportalen meer. Elk informatieobject heeft één bron, de dataspaces "
            "borgen de kwaliteit en maken informatieproducten, en gebruikers combineren zelf. "
            "Een fout gaat terug naar de bron, niet naar een kopie."},
]
STOP_IDS = [s["id"] for s in STOPS]
for _s in STOPS:
    _p = _PLATEAU[_s["plateau"]]
    _s["roadmap"] = {"fase": _p["label"], "naam": _p["naam"], "stand": _p["stelselstand"]}

# De vier afbouwcriteria voor tijdelijke functies (plaat "nu – transitie – federatief"), met de
# plek in dit lab waar zo'n criterium op echte data te zien is.
AFBOUWCRITERIA = [
    {"nr": 1, "naam": "Bron-API's gestandaardiseerd",
     "in_het_lab": "Welke registraties een bereikbare, beschreven ingang hebben.",
     "waar": "/vth-bronnen"},
    {"nr": 2, "naam": "Toegang en identiteit geregeld",
     "in_het_lab": "Het geluidregister: de enige API vraagt eHerkenning en valideert alleen; de "
                   "gegevens zelf zijn alleen als download te krijgen.",
     "waar": "/imgeluid"},
    {"nr": 3, "naam": "Datakwaliteit aantoonbaar op orde",
     "in_het_lab": "De live scan over het REV en het datakwaliteitsdossier van de Maas.",
     "waar": "/wfs-kwaliteit"},
    {"nr": 4, "naam": "Direct gebruik in toepassingen mogelijk",
     "in_het_lab": "Dit lab zelf: elke pagina draait rechtstreeks op een bron, of zegt waarom "
                   "dat niet kan.",
     "waar": "/roadmap"},
]

# -- de portalen ------------------------------------------------------------------------------
# `voor`: bij de kleine portalen van nu, het register (gebied:rij) waar het portaal naartoe of
# vandaan leidt; een kopie-draad gaat alleen door het portaal van zijn eigen register.
# `naad`: tussen welke gebieden het portaal staat. "aanbod" = tussen aanbod en de dataspaces,
# "vraag" = tussen de dataspaces en de vraagkant. De teksten per tijdelijke functie komen uit de
# fasetekst van de roadmap (`maquette.VOORZIENINGEN`), waar die er is.

_V = {v["id"]: v for v in maquette.VOORZIENINGEN}

PORTALEN = {
    "nu": [
        {"id": "rev-in", "voor": "thema:ev", "naad": "aanbod", "naam": "Aanleverportaal REV", "thema": "ev",
         "wat": _V["rev"]["fasen"]["p2026"]},
        {"id": "rmba-in", "voor": "proces:vergunnen", "naad": "aanbod", "naam": "Invoer rMBA", "thema": None,
         "wat": _V["tijdelijk"]["fasen"]["p2026"]},
        {"id": "lma-in", "voor": "thema:afval", "naad": "aanbod", "naam": "Meldingen LMA", "thema": "afval",
         "wat": _V["lma"]["fasen"]["p2026"]},
        {"id": "cvgg-in", "voor": "thema:geluid", "naad": "aanbod", "naam": "Aanlevering geluidregister", "thema": "geluid",
         "wat": "Elke aanlevering vervangt de hele juridische toestand van de bronhouder; de "
                "enige API valideert alleen (uitwisselstandaard CVGG)."},
        {"id": "rev-uit", "voor": "thema:ev", "naad": "vraag", "naam": "Kaarten en API's REV", "thema": "ev",
         "wat": "Het REV publiceert zijn gegevens zelf, als kaartlagen en als API."},
        {"id": "atlas", "voor": None, "naad": "vraag", "naam": "Atlas Leefomgeving", "thema": None,
         "wat": _V["atlas"]["fasen"]["p2026"]},
        {"id": "iv", "voor": "proces:toezicht", "naad": "vraag", "naam": "Inspectieview Milieu", "thema": None,
         "wat": "Een tijdelijke voorziening die inspectie-informatie uit meerdere bronnen "
                "bundelt; geen eigendom van RWS."},
        {"id": "cvgg-uit", "voor": "thema:geluid", "naad": "vraag", "naam": "Downloads geluidregister", "thema": "geluid",
         "wat": "Openbaar, als GML-bestanden en een RSS-feed; niet te bevragen."},
    ],
    "portalen": [
        {"id": "bronportaal", "naad": "aanbod", "naam": "Bronhoudersportaal (Rijk)", "thema": None,
         "wat": "Eén ingang om aan te leveren, te valideren en terugmeldingen te ontvangen. Volgens "
                "de roadmap komen eerst: " + _V["bouwstenen"]["fasen"]["p2830"].removeprefix(
                    "Eerst: ") + "."},
        {"id": "afnemersportaal", "naad": "vraag", "naam": "Afnemersportaal (Rijk)", "thema": None,
         "wat": "Eén plek om te vinden en op te halen. Volgens de roadmap: "
                + _V["ctd"]["fasen"]["p2830"].split(";")[0].lower()
                + "; " + _V["atlas"]["fasen"]["p2830"][0].lower()
                + _V["atlas"]["fasen"]["p2830"][1:] + "."},
    ],
    "federeren": [
        {"id": "bronportaal", "naad": "aanbod", "naam": "Bronhoudersportaal (Rijk)", "thema": None,
         "afbouwend": True,
         "wat": "Alleen nog voor bronhouders die niet zelf leveren. Per bron dicht zodra de vier "
                "afbouwcriteria gehaald zijn."},
        {"id": "afnemersportaal", "naad": "vraag", "naam": "Afnemersportaal (Rijk)", "thema": None,
         "afbouwend": True,
         "wat": "Wordt een catalogus: wie zelf combineert, haalt rechtstreeks bij de "
                "dataspaces."},
    ],
    "doel": [],
}

# -- de informatieobjecten ---------------------------------------------------------------------
# Per object: plain `wat`, `vaktaal`, de `sleutel` die het vindbaar maakt, de thema's (voor het
# filter), en per stap de plekken. Een plek is (gebied, rij, rol, systeem). `bewijs` wijst naar
# vergelijkingen die het lab al heeft; zij worden in `bewijs()` live opgehaald, en de
# sleutelstatus volgt daaruit -- niet uit wat hier staat.

FAMILIES = [
    {"id": "context", "naam": "Context en taal", "wat": "Wie, waar en in welke woorden."},
    {"id": "regels", "naam": "Regels en uitvoeren", "wat": "Wat er mag, en wat er besloten is."},
    {"id": "milieu", "naam": "Milieucontext", "wat": "Wat er in de omgeving gebeurt."},
    {"id": "toezicht", "naam": "Toezicht", "wat": "Wie gaat kijken, en wat er dan volgt."},
]


def _p(zone, rij, rol, systeem):
    return {"zone": zone, "rij": rij, "rol": rol, "systeem": systeem}


OBJECTEN = [
    # -- context en taal ----------------------------------------------------------------------
    {"id": "bedrijf", "naam": "Bedrijf en vestiging", "kort": "Bedrijf", "familie": "context",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wie de activiteit uitvoert, en op welk adres.",
     "vaktaal": "Betrokkene / organisatie en vestiging uit het Handelsregister",
     "sleutel": "KvK-nummer en vestigingsnummer",
     "plekken": {
         "nu": [_p("basis", "hr", "bron", "Handelsregister (KvK)"),
                _p("aanbod", "zaak", "kopie", "zaaksysteem bevoegd gezag"),
                _p("thema", "ev", "kopie", "REV"),
                _p("proces", "vergunnen", "kopie", "rMBA"),
                _p("proces", "toezicht", "kopie", "GIR")],
         "portalen": [_p("basis", "hr", "bron", "Handelsregister (KvK)"),
                      _p("aanbod", "zaak", "kopie", "zaaksysteem bevoegd gezag"),
                      _p("thema", "ev", "kopie", "REV, gecontroleerd tegen KvK"),
                      _p("proces", "vergunnen", "kopie", "rMBA"),
                      _p("proces", "toezicht", "kopie", "GIR")],
         "federeren": [_p("basis", "hr", "bron", "Handelsregister (KvK)"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                       _p("proces", "toezicht", "verwijzing", "dataspace toezicht")],
         "doel": [_p("basis", "hr", "bron", "Handelsregister (KvK)"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                  _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                  _p("proces", "toezicht", "verwijzing", "dataspace toezicht")]},
     "bewijs": [("modellen", "Wie het uitvoert"), ("modellen", "De vestiging"),
                ("digiv", "KvK-nummer"), ("digiv", "vestigingsnummer"),
                ("rmba", "kvkNummerExploitant"), ("imgeluid", "Het bedrijf of de inrichting")],
     "waar": "/modellen"},
    {"id": "gezag", "naam": "Bevoegd gezag", "kort": "Gezag", "familie": "context",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wie erover gaat: de gemeente, de provincie, het waterschap of het Rijk.",
     "vaktaal": "Bevoegd gezag / bronhouder, als organisatie met OIN",
     "sleutel": "OIN van de organisatie",
     "plekken": {
         "nu": [_p("basis", "oin", "bron", "organisatieregister (OIN)"),
                _p("thema", "ev", "kopie", "REV: alleen de bestuurslaag"),
                _p("proces", "vergunnen", "kopie", "rMBA"),
                _p("proces", "toezicht", "kopie", "GIR: afgeleid uit de plek")],
         "portalen": [_p("basis", "oin", "bron", "organisatieregister (OIN)"),
                      _p("thema", "ev", "kopie", "REV"),
                      _p("proces", "vergunnen", "kopie", "rMBA"),
                      _p("proces", "toezicht", "kopie", "GIR")],
         "federeren": [_p("basis", "oin", "bron", "organisatieregister (OIN)"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie")],
         "doel": [_p("basis", "oin", "bron", "organisatieregister (OIN)"),
                  _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie")]},
     "bewijs": [("modellen", "Het bevoegd gezag"), ("digiv", "bevoegd gezag als OIN"),
                ("rmba", "bevoegdGezag"), ("imgeluid", "Wie levert: bronhouder en bevoegd gezag")],
     "waar": "/modellen"},
    {"id": "locatie", "naam": "Locatie, gebouw en gebied", "kort": "Locatie", "familie": "context",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Waar het is: een adres, een pand, een punt op de kaart, een waterlichaam.",
     "vaktaal": "Locatie (NEN3610), BAG-object, KRW-waterlichaam",
     "sleutel": "BAG-identificatie, geometrie, waterlichaamcode",
     "plekken": {
         "nu": [_p("basis", "bag", "bron", "BAG en BGT"),
                _p("basis", "brk", "bron", "BRK (kadastrale percelen)"),
                _p("aanbod", "meet", "bron", "KRW-waterlichamen (RWS)"),
                _p("thema", "ev", "kopie", "REV-geometrie"),
                _p("thema", "water", "kopie", "Atlas voor een Schone Maas"),
                _p("thema", "geluid", "kopie", "geluidregister")],
         "portalen": [_p("basis", "bag", "bron", "BAG en BGT"),
                      _p("basis", "brk", "bron", "BRK (kadastrale percelen)"),
                      _p("aanbod", "meet", "bron", "KRW-waterlichamen (RWS)"),
                      _p("thema", "ev", "kopie", "REV-geometrie"),
                      _p("thema", "water", "kopie", "Atlas voor een Schone Maas"),
                      _p("thema", "geluid", "kopie", "geluidregister")],
         "federeren": [_p("basis", "bag", "bron", "BAG en BGT"),
                       _p("basis", "brk", "bron", "BRK (kadastrale percelen)"),
                       _p("aanbod", "meet", "bron", "KRW-waterlichamen (RWS)"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("thema", "water", "verwijzing", "dataspace water"),
                       _p("thema", "geluid", "kopie", "geluidregister")],
         "doel": [_p("basis", "bag", "bron", "BAG en BGT"),
                  _p("basis", "brk", "bron", "BRK (kadastrale percelen)"),
                  _p("aanbod", "meet", "bron", "KRW-waterlichamen (RWS)"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid")]},
     "bewijs": [("modellen", "De plek"), ("digiv", "geometrie of BAG"),
                ("rmba", "idNummeraanduidingBAG"), ("imgeluid", "Locatie")],
     "waar": "/evruimte"},
    {"id": "begrip", "naam": "Begrip en kennis", "kort": "Begrip", "familie": "context",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat een woord betekent, en welke uitleg erbij hoort.",
     "vaktaal": "Begrip in de Stelselcatalogus (SKOS); kennisdocument bij IPLO",
     "sleutel": "URI van het begrip",
     "plekken": {
         "nu": [_p("stelsel", "loket", "bron", "Stelselcatalogus en IPLO")],
         "portalen": [_p("stelsel", "loket", "bron", "Stelselcatalogus en IPLO")],
         "federeren": [_p("stelsel", "loket", "bron", "Stelselcatalogus en IPLO"),
                       _p("thema", "water", "verwijzing", "dataspace water"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid")],
         "doel": [_p("stelsel", "loket", "bron", "Stelselcatalogus en IPLO"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                  _p("thema", "afval", "verwijzing", "dataspace afval")]},
     "bewijs": [],
     "waar": "/begrippen"},
    # -- regels en uitvoeren ------------------------------------------------------------------
    {"id": "regel", "naam": "Omgevingsregel", "kort": "Regel", "familie": "regels",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat er op een plek mag: het omgevingsplan, de waterschapsverordening, de "
            "rijksregels.",
     "vaktaal": "Regeltekst en toepasbare regel (STOP/TPOD, STTR)",
     "sleutel": "IMOW-identificatie van de regel en de activiteit",
     "plekken": {s: [_p("aanbod", "regels", "bron", "plan- en regelsystemen"),
                     _p("stelsel", "regels", "kopie", "LVBB en Ozon (bekendmaking, toepasbare regels)")]
                 for s in STOP_IDS},
     "noot": "De uitzondering op 'data bij de bron': een regel geldt pas als zij bekendgemaakt "
             "is, en dat gebeurt landelijk via de LVBB. Die publicatie is dus geen tijdelijke "
             "kopie maar de wettelijke route, en zij blijft ook in 2037.",
     "bewijs": [("modellen", "De wettelijke grondslag")],
     "waar": "/herkomst"},
    {"id": "activiteit", "naam": "Activiteit", "kort": "Activiteit", "familie": "regels",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat een bedrijf doet dat gevolgen heeft voor de omgeving: lozen, opslaan, "
            "produceren.",
     "vaktaal": "Milieubelastende activiteit (Bal/Bkl), activiteit in de functionele structuur",
     "sleutel": "IMOW-activiteitcode",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                _p("thema", "ev", "kopie", "REV: één vaste code per objecttype"),
                _p("proces", "vergunnen", "kopie", "rMBA: per plicht"),
                _p("thema", "water", "ontbreekt", "geen register lozingsactiviteiten")],
         "portalen": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                      _p("thema", "ev", "kopie", "REV"),
                      _p("proces", "vergunnen", "kopie", "rMBA"),
                      _p("thema", "water", "ontbreekt", "geen register lozingsactiviteiten")],
         "federeren": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                       _p("thema", "water", "verwijzing", "dataspace water")],
         "doel": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "afval", "verwijzing", "dataspace afval"),
                  _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie")]},
     "bewijs": [("rmba", "idActiviteitTR"), ("digiv", "activiteit als IMOW-code"),
                ("imgeluid", "De activiteit")],
     "waar": "/rmba"},
    {"id": "aanvraag", "naam": "Aanvraag en melding", "kort": "Aanvraag", "familie": "regels",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat een bedrijf indient: een vergunningaanvraag, een melding, een "
            "informatieplicht.",
     "vaktaal": "Verzoek en zaak (W4, W6); de melding bij het LMA is een wettelijke landelijke "
                "taak",
     "sleutel": "verzoeknummer uit het Omgevingsloket, zaaknummer",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                _p("stelsel", "loket", "kopie", "Omgevingsloket: ontvangt en zet door"),
                _p("thema", "afval", "bron", "LMA: landelijke melding")],
         "portalen": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                      _p("stelsel", "loket", "kopie", "Omgevingsloket: ontvangt en zet door"),
                      _p("thema", "afval", "bron", "LMA: landelijke melding")],
         "federeren": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                       _p("stelsel", "loket", "kopie", "Omgevingsloket: ontvangt en zet door"),
                       _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                       _p("thema", "afval", "bron", "LMA: landelijke melding")],
         "doel": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                  _p("stelsel", "loket", "kopie", "Omgevingsloket: ontvangt en zet door"),
                  _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                  _p("thema", "afval", "bron", "LMA: landelijke melding")]},
     "noot": "Twee uitzonderingen op 'data bij de bron'. Het Omgevingsloket blijft: het is een "
             "landelijke voorziening van het stelsel, geen tijdelijk register, en zet de aanvraag "
             "door naar het bevoegd gezag. En volgens de roadmap blijft de wettelijke melding bij "
             "het LMA ook in 2037 landelijk ontvangen; alleen de overige data gaat federatief.",
     "bewijs": [("digiv", "plicht: vergunning, melding, informatie"),
                ("rmba", "vergunningsPlicht")],
     "waar": "/dvth"},
    {"id": "besluit", "naam": "Besluit en vergunning", "kort": "Besluit", "familie": "regels",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat het bevoegd gezag heeft besloten: de vergunning, met haar geschiedenis.",
     "vaktaal": "Besluit / toestemming (STOP-besluit); in Digi-V de geconsolideerde vergunning",
     "sleutel": "besluitidentificatie",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "zaaksysteem of Digi-V"),
                _p("thema", "ev", "kopie", "REV: vergunningnummer"),
                _p("thema", "water", "kopie", "Atlas voor een Schone Maas"),
                _p("thema", "geluid", "verwijzing", "geluidregister: link naar het besluit"),
                _p("proces", "vergunnen", "kopie", "rMBA"),
                _p("proces", "toezicht", "kopie", "GIR: eigen besluitnummer")],
         "portalen": [_p("aanbod", "zaak", "bron", "zaaksysteem of Digi-V"),
                      _p("thema", "ev", "kopie", "REV"),
                      _p("thema", "water", "kopie", "Atlas voor een Schone Maas"),
                      _p("thema", "geluid", "verwijzing", "geluidregister: link naar het besluit"),
                      _p("proces", "vergunnen", "kopie", "rMBA"),
                      _p("proces", "toezicht", "kopie", "GIR")],
         "federeren": [_p("aanbod", "zaak", "bron", "zaaksysteem of Digi-V"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("thema", "water", "verwijzing", "dataspace water"),
                       _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                       _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                       _p("proces", "toezicht", "verwijzing", "dataspace toezicht")],
         "doel": [_p("aanbod", "zaak", "bron", "zaaksysteem of Digi-V"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                  _p("proces", "vergunnen", "verwijzing", "VTH-kerninformatie"),
                  _p("proces", "toezicht", "verwijzing", "dataspace toezicht")]},
     "bewijs": [("modellen", "De vergunning"), ("digiv", "identificatie van het besluit"),
                ("rmba", "basisVergunningNummer"), ("imgeluid", "Het besluit")],
     "waar": "/digiv"},
    {"id": "voorschrift", "naam": "Voorschrift en norm", "kort": "Norm", "familie": "regels",
     "themas": ["water", "geluid", "ev"],
     "wat": "Waar het bedrijf zich aan moet houden: een grenswaarde per stof, een "
            "geluidplafond.",
     "vaktaal": "Voorschrift; grenswaarde; geluidproductieplafond (omgevingswaarde)",
     "sleutel": "voorschrift binnen het besluit, met parameter en eenheid",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "vergunningtekst (pdf of Digi-V)"),
                _p("thema", "water", "kopie", "Atlas voor een Schone Maas: per stof een grens"),
                _p("thema", "geluid", "kopie", "geluidregister: plafond als getal")],
         "portalen": [_p("aanbod", "zaak", "bron", "vergunningtekst (pdf of Digi-V)"),
                      _p("thema", "water", "kopie", "Atlas voor een Schone Maas"),
                      _p("thema", "geluid", "kopie", "geluidregister")],
         "federeren": [_p("aanbod", "zaak", "bron", "zaaksysteem, gestructureerd"),
                       _p("thema", "water", "verwijzing", "dataspace water"),
                       _p("thema", "geluid", "kopie", "geluidregister")],
         "doel": [_p("aanbod", "zaak", "bron", "zaaksysteem, gestructureerd"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                  _p("proces", "toezicht", "verwijzing", "dataspace toezicht")]},
     "bewijs": [("digiv", "de voorschriften zelf"), ("imgeluid", "De norm")],
     "waar": "/wasstraat"},
    # -- milieucontext ------------------------------------------------------------------------
    {"id": "stof", "naam": "Stof", "kort": "Stof", "familie": "milieu",
     "themas": ["water", "ev", "afval"],
     "wat": "Welke stof het is: zink, ammoniak, chloor.",
     "vaktaal": "Stof of stofcategorie; Aquo-parameter met hoedanigheid",
     "sleutel": "CAS-nummer of Aquo-code",
     "plekken": {
         "nu": [_p("basis", "aquo", "bron", "Aquo-domeintabel en CAS"),
                _p("thema", "ev", "kopie", "REV: maatgevende stof"),
                _p("thema", "water", "kopie", "Atlas voor een Schone Maas: stofnaam")],
         "portalen": [_p("basis", "aquo", "bron", "Aquo-domeintabel en CAS"),
                      _p("thema", "ev", "kopie", "REV"),
                      _p("thema", "water", "kopie", "Atlas voor een Schone Maas")],
         "federeren": [_p("basis", "aquo", "bron", "Aquo-domeintabel en CAS"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                       _p("thema", "water", "verwijzing", "dataspace water")],
         "doel": [_p("basis", "aquo", "bron", "Aquo-domeintabel en CAS"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "afval", "verwijzing", "dataspace afval")]},
     "bewijs": [("modellen", "De stof"), ("digiv", "stof met CAS-nummer"),
                ("rmba", "maatgevendeStof")],
     "waar": "/kennisgraaf"},
    {"id": "emissie", "naam": "Emissie en lozing", "kort": "Emissie", "familie": "milieu",
     "themas": ["water", "afval"],
     "wat": "Wat er werkelijk de lucht in of het water op gaat, volgens het bedrijf zelf.",
     "vaktaal": "Emissie; lozingsactiviteit; jaarvracht (E-PRTR)",
     "sleutel": "activiteit, stof en lozingspunt samen",
     "plekken": {
         "nu": [_p("aanbod", "meet", "bron", "jaarverslag bedrijf (e-MJV)"),
                _p("thema", "water", "kopie", "E-PRTR (RIVM): de grootste bedrijven, per jaar")],
         "portalen": [_p("aanbod", "meet", "bron", "jaarverslag bedrijf (e-MJV)"),
                      _p("thema", "water", "kopie", "E-PRTR (RIVM)")],
         "federeren": [_p("aanbod", "meet", "bron", "jaarverslag bedrijf (e-MJV)"),
                       _p("thema", "water", "verwijzing", "dataspace water en lozingen")],
         "doel": [_p("aanbod", "meet", "bron", "jaarverslag bedrijf (e-MJV)"),
                  _p("thema", "water", "verwijzing", "dataspace water en lozingen"),
                  _p("thema", "afval", "verwijzing", "dataspace afval")]},
     "bewijs": [],
     "waar": "/herkomst"},
    {"id": "meting", "naam": "Meting en waarneming", "kort": "Meting", "familie": "milieu",
     "themas": ["water", "geluid"],
     "wat": "Wat er gemeten is: in de rivier, bij een woning, bij het hek.",
     "vaktaal": "Waarneming (meetpunt, parameter, hoedanigheid, tijd); monitoringresultaat",
     "sleutel": "meetpunt, parameter, hoedanigheid en tijdstip",
     "plekken": {
         "nu": [_p("basis", "bro", "bron", "BRO (grondwater en bodem)"),
                _p("aanbod", "meet", "bron", "meetnetten waterbeheerders, geluidmeters"),
                _p("thema", "water", "kopie", "Waterkwaliteitsportaal (geen API)"),
                _p("thema", "geluid", "kopie", "geluidregister: monitoringresultaat")],
         "portalen": [_p("basis", "bro", "bron", "BRO (grondwater en bodem)"),
                      _p("aanbod", "meet", "bron", "meetnetten waterbeheerders, geluidmeters"),
                      _p("thema", "water", "kopie", "Waterkwaliteitsportaal"),
                      _p("thema", "geluid", "kopie", "geluidregister")],
         "federeren": [_p("basis", "bro", "bron", "BRO (grondwater en bodem)"),
                       _p("aanbod", "meet", "bron", "meetnetten waterbeheerders, geluidmeters"),
                       _p("thema", "water", "verwijzing", "dataspace water"),
                       _p("thema", "geluid", "kopie", "geluidregister")],
         "doel": [_p("basis", "bro", "bron", "BRO (grondwater en bodem)"),
                  _p("aanbod", "meet", "bron", "meetnetten waterbeheerders, geluidmeters"),
                  _p("thema", "water", "verwijzing", "dataspace water"),
                  _p("thema", "geluid", "verwijzing", "dataspace geluid"),
                  _p("proces", "toezicht", "verwijzing", "dataspace toezicht")]},
     "bewijs": [("imgeluid", "Toezicht: monitoring")],
     "waar": "/kmg"},
    {"id": "risicobron", "naam": "Risicobron en contour", "kort": "Risicobron",
     "familie": "milieu", "themas": ["ev"],
     "wat": "Een opslag, leiding of installatie met gevaarlijke stoffen, en tot hoever het "
            "gevaar reikt.",
     "vaktaal": "Risicobron, Seveso-inrichting, aandachtsgebied (IMEV)",
     "sleutel": "IMEV-identificatie met bronhoudercode",
     "plekken": {
         # Nu is het REV voor veel bronhouders zelf de registratie: zij voeren in via het
         # aanleverportaal. De roadmap laat die rol in 2031-2033 naar de bronhouders verhuizen.
         "nu": [_p("thema", "ev", "bron", "REV: ingevoerd via het aanleverportaal")],
         "portalen": [_p("thema", "ev", "bron", "REV, via het bronhoudersportaal")],
         "federeren": [_p("aanbod", "zaak", "bron", "eigen gegevensdienst bronhouder"),
                       _p("thema", "ev", "verwijzing", "dataspace externe veiligheid")],
         "doel": [_p("aanbod", "zaak", "bron", "eigen gegevensdienst bronhouder"),
                  _p("thema", "ev", "verwijzing", "dataspace externe veiligheid")]},
     "bewijs": [("modellen", "De Seveso-inrichting zelf")],
     "waar": "/wfs-kwaliteit"},
    # -- toezicht -----------------------------------------------------------------------------
    {"id": "inspectie", "naam": "Inspectie en bevinding", "kort": "Inspectie",
     "familie": "toezicht", "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat een toezichthouder heeft gezien, en wat daaruit volgde.",
     "vaktaal": "Inspectie / toezichtzaak, bevinding, overtreding",
     "sleutel": "inspectienummer, met het besluit en de activiteit waarop het slaat",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "toezichtsysteem omgevingsdienst"),
                _p("proces", "toezicht", "bron", "GIR (Seveso-inspecties)")],
         "portalen": [_p("aanbod", "zaak", "bron", "toezichtsysteem omgevingsdienst"),
                      _p("proces", "toezicht", "bron", "GIR (Seveso-inspecties)")],
         "federeren": [_p("aanbod", "zaak", "bron", "toezichtsystemen"),
                       _p("proces", "toezicht", "verwijzing", "dataspace toezicht")],
         "doel": [_p("aanbod", "zaak", "bron", "toezichtsystemen"),
                  _p("proces", "toezicht", "verwijzing", "dataspace toezicht")]},
     "bewijs": [("modellen", "Domino-relaties tussen Seveso-bedrijven")],
     "waar": "/toezicht"},
    {"id": "maatregel", "naam": "Handhaving en maatregel", "kort": "Maatregel",
     "familie": "toezicht", "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Wat er gebeurt als het niet goed gaat: een waarschuwing, een last onder dwangsom.",
     "vaktaal": "Handhavingsbesluit / maatregel volgens de LHSO",
     "sleutel": "maatregelnummer, met de bevinding en het besluit",
     "plekken": {
         "nu": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                _p("proces", "handhaven", "ontbreekt", "geen landelijk beeld")],
         "portalen": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                      _p("proces", "handhaven", "ontbreekt", "geen landelijk beeld")],
         "federeren": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                       _p("proces", "handhaven", "verwijzing", "dataspace toezicht")],
         "doel": [_p("aanbod", "zaak", "bron", "zaaksysteem bevoegd gezag"),
                  _p("proces", "handhaven", "verwijzing", "dataspace toezicht")]},
     "bewijs": [],
     "waar": "/dvth"},
]
OBJECT = {o["id"]: o for o in OBJECTEN}

# -- de informatieproducten aan de vraagkant ---------------------------------------------------
# Taakgericht, zoals op de plaat. `per_stop` zegt hoe het product in die stap ontstaat; de
# objecten die het gebruikt bepalen de draden in de maquette.

PRODUCTEN = [
    {"id": "dossier", "naam": "Dossier en signalen", "kort": "Dossier", "rij": "vth",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Eén beeld per bedrijf: vergunning, metingen en inspecties naast elkaar, met de "
            "vraag die je ter plaatse kunt stellen.",
     "gebruikt": ["bedrijf", "besluit", "voorschrift", "meting", "inspectie", "emissie"],
     "waar": "/toezicht"},
    {"id": "risicobeeld", "naam": "Risicobeeld", "kort": "Risicobeeld", "rij": "vth",
     "themas": ["ev"],
     "wat": "Welke risicobronnen er liggen, wie er in de buurt woont, en wanneer er voor het "
            "laatst gekeken is.",
     "gebruikt": ["risicobron", "locatie", "stof", "inspectie"],
     "waar": "/evruimte"},
    {"id": "ruimte", "naam": "Beeld vergunde ruimte", "kort": "Vergunde ruimte",
     "rij": "bedrijf", "themas": ["water", "geluid"],
     "wat": "Wat er hier al vergund is en hoeveel ruimte er nog over is.",
     "gebruikt": ["regel", "besluit", "voorschrift", "emissie", "meting", "locatie"],
     "waar": "/waterruimte"},
    {"id": "gebiedsbeeld", "naam": "Beleidsmonitoring en gebiedsbeeld", "kort": "Gebiedsbeeld",
     "rij": "beleid", "themas": ["water", "afval"],
     "wat": "Of de regel werkt, op uitvoeringsdata in plaats van op een uitvraag.",
     "gebruikt": ["meting", "emissie", "activiteit", "maatregel"],
     "waar": "/kmg"},
    {"id": "watgeldt", "naam": "Wat geldt hier?", "kort": "Wat geldt hier", "rij": "burger",
     "themas": ["water", "ev", "geluid", "afval"],
     "wat": "Voor een omwonende of een eigen AI-tool: welke regels gelden op deze plek, en wat "
            "betekenen de woorden.",
     "gebruikt": ["regel", "begrip", "locatie", "risicobron"],
     "waar": "/chatbot"},
]
PRODUCT = {p["id"]: p for p in PRODUCTEN}

PRODUCT_PER_STOP = {
    "nu": "met de hand samengesteld, uit losse viewers",
    "portalen": "uit het afnemersportaal, nog op kopieën",
    "federeren": "uit de dataspaces, deels via verwijzingen",
    "doel": "taakgericht samengesteld uit de bronnen, via de dataspaces",
}

# -- verhalen: volg één ding door de tijd ------------------------------------------------------

def _rev_fase(plateau: str) -> str:
    return _V["rev"]["fasen"][plateau]


VERHALEN = [
    {"id": "vergunning", "naam": "Volg een vergunning", "stappen": [
        {"stop": "nu", "kies": "besluit",
         "txt": "Een omgevingsdienst verleent een vergunning aan een chemiebedrijf aan de Maas. "
                "Het besluit staat in het eigen zaaksysteem, en daarna nog eens in het REV, het "
                "rMBA, het GIR en de Atlas voor een Schone Maas. Elk via een eigen ingang, elk "
                "met een eigen nummer."},
        {"stop": "portalen", "kies": "besluit",
         "txt": "In het eerste tussenbeeld levert de omgevingsdienst één keer aan, via het "
                "bronhoudersportaal van het Rijk, en de controle is overal dezelfde. Maar het "
                "blijven kopieën: wijzigt de vergunning, dan moet alles opnieuw."},
        {"stop": "federeren", "kies": "besluit",
         "txt": "In het tweede tussenbeeld zet het zaaksysteem de vergunning zelf klaar als "
                "gegevensdienst, en de dataspaces houden alleen een verwijzing. Dat werkt pas "
                "als iedereen hetzelfde besluitnummer gebruikt. Kijk naar de kleur van de "
                "draden: die sleutel is er nu niet."},
        {"stop": "doel", "kies": "dossier",
         "txt": "In 2037 vraagt de toezichthouder één dossier op. Het wordt samengesteld uit de "
                "bronnen: de vergunning uit het zaaksysteem, de metingen uit het meetnet, de "
                "inspecties uit het toezichtsysteem. Een fout gaat terug naar de bron, niet "
                "naar een kopie."}]},
    # Deze tekst is de fasetekst van de roadmap voor het REV, per plateau, woordelijk.
    {"id": "risicobron", "naam": "Volg een risicobron", "stappen": [
        {"stop": s["id"], "kies": "risicobron", "txt": _rev_fase(s["plateau"]) + ".",
         "geciteerd": True} for s in STOPS]},
]

# -- afgeleiden --------------------------------------------------------------------------------

_BRONNEN_VAN_BEWIJS = {"modellen": "/modellen", "digiv": "/digiv", "rmba": "/rmba",
                       "imgeluid": "/imgeluid"}


def _zoek_bewijs(bron: str, sleutel: str) -> dict | None:
    """Zoek een oordeel in een van de vergelijkingen van het lab. Geeft None als het weg is."""
    if bron == "modellen":
        for o in modellen.OVERLAP:
            if o["begrip"] == sleutel:
                return {"oordeel": o["join"], "vraag": "Kun je het REV en het GIR hierop "
                                                       "koppelen?",
                        "tekst": o["waarom"]}
    elif bron == "digiv":
        for l in digiv.LEVERT:
            if l["gegeven"] == sleutel:
                return {"oordeel": l["kan"], "vraag": "Levert Digi-V dit gegeven?",
                        "tekst": f"In Digi-V: {l['digiv']}."}
    elif bron == "rmba":
        for r in rmba.REV_NAAR_RMBA:
            if r["rev"].startswith(sleutel):
                tekst = f"In het rMBA: {r['rmba']}."
                if r.get("let_op"):
                    tekst += " " + r["let_op"]
                return {"oordeel": r["landt"], "vraag": "Landt dit REV-gegeven in het rMBA?",
                        "tekst": tekst}
    elif bron == "imgeluid":
        for v in imgeluid.VERGELIJKING:
            if v["begrip"] == sleutel:
                return {"oordeel": v["koppelt"], "vraag": "Koppelt het geluidregister hierop "
                                                          "met de vergunningkant?",
                        "tekst": v["observatie"]}
    return None


def bewijs(obj: dict) -> list[dict]:
    uit = []
    for bron, sleutel in obj["bewijs"]:
        b = _zoek_bewijs(bron, sleutel)
        if b is None:
            continue
        uit.append({"bron": bron, "pagina": _BRONNEN_VAN_BEWIJS[bron], "begrip": sleutel, **b})
    return uit


def sleutelstatus(obj: dict) -> dict:
    """Of de sleutel die een verwijzing nodig heeft, er vandaag al is.

    Afgeleid uit de oordelen, niet ingetypt: alles 'ja' is gedeeld, alles 'nee' ontbreekt,
    anders deels. Zonder oordeel in het lab is het onbekend -- en dat staat er dan ook.
    """
    oordelen = [b["oordeel"] for b in bewijs(obj)]
    if not oordelen:
        return {"status": "onbekend", "uitleg": "Dit lab heeft deze sleutel niet onderzocht."}
    if all(o == "ja" for o in oordelen):
        status = "gedeeld"
    elif all(o == "nee" for o in oordelen):
        status = "ontbreekt"
    else:
        status = "deels"
    tel = {k: oordelen.count(k) for k in ("ja", "deels", "nee")}
    return {"status": status, "telling": tel,
            "uitleg": f"Van {len(oordelen)} "
                      f"{'vergelijking' if len(oordelen) == 1 else 'vergelijkingen'} in dit lab: "
                      f"{tel['ja']} ja, "
                      f"{tel['deels']} deels, {tel['nee']} nee."}


def verloop(obj: dict) -> list[dict]:
    """Per stap: waar de bron staat, en hoeveel kopieën, verwijzingen en gaten er zijn."""
    uit = []
    for s in STOP_IDS:
        pl = obj["plekken"][s]
        uit.append({"stop": s,
                    "bron": [f'{ZONE[p["zone"]]["naam"]}: {p["systeem"]}' for p in pl
                             if p["rol"] == "bron"],
                    **{rol: sum(1 for p in pl if p["rol"] == rol)
                       for rol in ("kopie", "verwijzing", "ontbreekt")}})
    return uit


def veranderingen(van: str, naar: str) -> list[dict]:
    """Wat er tussen twee stappen verschuift, per object, in gewone zinnen."""
    uit = []
    for o in OBJECTEN:
        a = {(p["zone"], p["rij"]): p for p in o["plekken"][van]}
        b = {(p["zone"], p["rij"]): p for p in o["plekken"][naar]}
        zinnen = []
        for k in sorted(set(a) | set(b)):
            plek = f'{ZONE[k[0]]["naam"]} · {_rijnaam(*k)}'
            if k in a and k not in b:
                zinnen.append(f"{ROLLEN[a[k]['rol']]['naam'].lower()} verdwijnt uit {plek}")
            elif k in b and k not in a:
                zinnen.append(f"nieuw: {ROLLEN[b[k]['rol']]['naam'].lower()} in {plek}")
            elif a[k]["rol"] != b[k]["rol"]:
                zinnen.append(f"in {plek} wordt de {ROLLEN[a[k]['rol']]['naam'].lower()} een "
                              f"{ROLLEN[b[k]['rol']]['naam'].lower()}")
        if zinnen:
            uit.append({"object": o["id"], "naam": o["naam"], "zinnen": zinnen})
    return uit


def _rijnaam(zone: str, rij: str) -> str:
    return next(r["naam"] for r in ZONE[zone]["rijen"] if r["id"] == rij)


def telling() -> dict:
    per_stop = {}
    for s in STOP_IDS:
        pl = [p for o in OBJECTEN for p in o["plekken"][s]]
        per_stop[s] = {rol: sum(1 for p in pl if p["rol"] == rol)
                       for rol in ("bron", "kopie", "verwijzing", "ontbreekt")}
        per_stop[s]["portalen"] = len(PORTALEN[s])
    status = [sleutelstatus(o)["status"] for o in OBJECTEN]
    return {"objecten": len(OBJECTEN), "producten": len(PRODUCTEN), "per_stop": per_stop,
            "sleutels": {k: status.count(k) for k in ("gedeeld", "deels", "ontbreekt",
                                                       "onbekend")}}


HERKOMST = [
    {"wat": "De vier gebieden en hun rijen", "van": "bron",
     "bron": "Concept-doelarchitectuur stelsel leefomgeving 2037 (aanbod, knooppunt, vraag) en de "
             "plaat 'VTH-informatiestelsel: nu – transitie – federatief doelbeeld'. De splitsing "
             "van het knooppunt in thematische en procesdataspaces is de vraag van de "
             "opdrachtgever."},
    {"wat": "De basisregistraties als eigen laag, gelijk in alle stappen", "van": "bron",
     "bron": "Het stelsel van basisregistraties bestaat al, met wettelijke beheerders en "
             "verplicht gebruik. De keuze om het als aparte laag te tonen, die niet verandert, "
             "is de vraag van de opdrachtgever."},
    {"wat": "DSO-LV en IPLO als landelijke voorziening, niet als dataspace", "van": "bron",
     "bron": "De doelarchitectuur zet DSO-LV en IPLO in het knooppunt, naast de thematische "
             "dataspaces. Dat de LVBB, Ozon, het Omgevingsloket en de Stelselcatalogus daar "
             "onder vallen, volgt uit de opbouw van de landelijke voorziening onder de "
             "Omgevingswet."},
    {"wat": "De vier stappen en hun jaren", "van": "bron",
     "bron": "De plateaus uit de roadmap bij de doelarchitectuur (zie /maquette). Het "
             "tussenbeeld met twee rijksportalen is de opdracht zelf."},
    {"wat": "Wat een portaal doet, en de fasetekst bij 'Volg een risicobron'", "van": "bron",
     "bron": "De fasetekst per voorziening uit de roadmap, woordelijk."},
    {"wat": "De vier afbouwcriteria", "van": "bron",
     "bron": "De plaat 'nu – transitie – federatief doelbeeld'."},
    {"wat": "Waar elk informatieobject per stap staat, en met welke rol", "van": "lab",
     "bron": "Lezing van dit lab. Geen bron zegt per informatieobject waar het in 2031 staat; "
             "de plaatsing volgt de roadmap waar die iets zegt, en anders het principe 'data "
             "bij de bron'."},
    {"wat": "De sleutelstatus per object", "van": "lab",
     "bron": "Afgeleid uit de vergelijkingen op /modellen, /digiv, /rmba en /imgeluid, live."},
]


def analyse() -> dict:
    objecten = []
    for o in OBJECTEN:
        objecten.append({**{k: v for k, v in o.items() if k != "bewijs"},
                         "bewijs": bewijs(o), "sleutelstatus": sleutelstatus(o),
                         "verloop": verloop(o)})
    return {"zones": ZONES, "stelsel": STELSEL, "basis": BASIS, "rollen": ROLLEN, "stops": STOPS, "portalen": PORTALEN,
            "families": FAMILIES, "objecten": objecten, "producten": PRODUCTEN,
            "product_per_stop": PRODUCT_PER_STOP, "verhalen": VERHALEN,
            "afbouwcriteria": AFBOUWCRITERIA,
            "veranderingen": {STOP_IDS[i]: veranderingen(STOP_IDS[i - 1], STOP_IDS[i])
                              for i in range(1, len(STOP_IDS))},
            "telling": telling(), "herkomst": HERKOMST}
