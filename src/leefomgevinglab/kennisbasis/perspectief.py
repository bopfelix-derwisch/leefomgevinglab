"""Wie leest dit, en wat betekent het voor hém — de lezerskant van de kennisbasis.

**Waarom dit bestand er is.** Het dossier modelleerde tot nu toe de *afzender*: elke bevinding
draagt een `adressant`, en daar staat in wie moet handelen — twaalf keer de minister van IenW,
acht keer de omgevingsdiensten. Nergens stond wie dit moet wéten. Een vergunningverlener, een
bedrijf, een planjurist of een financier kwam in het hele model niet voor, terwijl dat de mensen
zijn die er morgen iets mee moeten.

Drie objecten vullen dat gat:

* **`ROLLEN`** — met wie je te maken hebt, en de vraag waarmee die binnenkomt. Die vraag is de
  ingang van de pagina; "klik een van de dertig blokjes" was er geen.
* **`GEVOLGEN`** — wat een bevinding *voor die rol* betekent. Dit is het dragende stuk, en het
  is nadrukkelijk **niet de bevinding herschreven**. Dezelfde constatering heeft per rol een
  andere consequentie: dat de vergunde ruimte niet op te tellen is, betekent voor een
  vergunningverlener dat hij op een onvolledig beeld besluit, voor een bedrijf dat het niet kan
  aantonen binnen de ruimte te blijven, en voor een financier dat het risico niet te prijzen is.
* De afleidingen eronder (`per_rol`, `dekking`) zodat de pagina kan zeggen hoe volledig een rol
  bediend is in plaats van volledigheid te suggereren.

**Een gevolg is een lezing van dit lab en geen bronuitspraak.** Geen van de vijf rapporten zegt
wat zijn bevinding voor een bank betekent. Daarom draagt elk gevolg zijn rol én de bevinding
waaruit het volgt, staat het in de herkomsttabel als `lab`, en bewaakt een test dat het naar een
bestaande bevinding wijst. Een gevolg dat niet uit zijn bevinding te volgen is, is geen duiding
maar een mening.

**Bewust onvolledig, en zichtbaar.** Niet elke bevinding doet er voor elke rol toe, en waar de
consequentie niet scherp te maken is hoort er niets te staan — een verzonnen gevolg is erger dan
een leeg vak. `dekking()` telt daarom per rol hoeveel van de bevindingen geduid zijn, en de
pagina toont dat getal.
"""
from leefomgevinglab.kennisbasis import bevindingen as bevindingen_mod

#: De rollen. `vraag` is waarmee iemand binnenkomt — concreter dan een functietitel, en het is
#: wat de ingang van de pagina toont. `soort` scheidt wie binnen het stelsel werkt van wie
#: ermee te maken krijgt; dat onderscheid bepaalt hoe een gevolg geformuleerd hoort te zijn.
ROLLEN = [
    {"id": "vergunningverlener", "naam": "Vergunningverlener", "soort": "bevoegd gezag",
     "wie": "beoordeelt een aanvraag en stelt de voorschriften vast",
     "vraag": "Wat geldt hier, en wat kan er nog bij?"},
    {"id": "toezichthouder", "naam": "Toezichthouder", "soort": "bevoegd gezag",
     "wie": "controleert of een bedrijf zich aan zijn voorschriften houdt",
     "vraag": "Waar moet ik gaan kijken, en waarop?"},
    {"id": "bedrijf", "naam": "Bedrijf", "soort": "initiatiefnemer",
     "wie": "vraagt een vergunning aan en moet aantonen dat het binnen de regels blijft",
     "vraag": "Mag ik hier uitbreiden, en wat moet ik aantonen?"},
    {"id": "planjurist", "naam": "Planjurist", "soort": "bevoegd gezag",
     "wie": "onderbouwt een omgevingsplan of een afwijking daarvan",
     "vraag": "Kan ik dit besluit juridisch dragen?"},
    {"id": "financier", "naam": "Financier of verzekeraar", "soort": "derde",
     "wie": "prijst het risico van een locatie of een bedrijf",
     "vraag": "Wat is het risico van dit actief, en wie staat ervoor in?"},
    {"id": "omwonende", "naam": "Omwonende", "soort": "derde",
     "wie": "wil weten wat er in zijn omgeving gebeurt en mag",
     "vraag": "Wat gebeurt hier, en wie houdt dat in de gaten?"},
    {"id": "bestuurder", "naam": "Bestuurder", "soort": "opdrachtgever",
     "wie": "geeft opdracht, stelt prioriteiten en legt verantwoording af",
     "vraag": "Werkt dit, en waar moet ik bijsturen?"},
    {"id": "architect", "naam": "Informatiearchitect", "soort": "stelsel",
     "wie": "ontwerpt de registers, koppelvlakken en standaarden eronder",
     "vraag": "Waarop kan ik joinen, en wie staat ergens voor in?"},
]

OP_ID = {r["id"]: r for r in ROLLEN}

#: Wat een bevinding voor een rol betekent. Elke regel is `(bevinding, rol, gevolg)`.
#:
#: **Begonnen met drie rollen, met opzet.** De vergunningverlener, de toezichthouder en het
#: bedrijf zijn de drie waarvoor dit lab genoeg domeinkennis heeft om een consequentie te kunnen
#: verdedigen; bij de planjurist, de financier en de omwonende staan alleen de gevolgen die
#: rechtstreeks uit de bevinding volgen. De rest is bewust leeg. Honderd verzonnen zinnen zijn
#: erger dan twintig die kloppen, en `dekking()` maakt zichtbaar hoe ver het staat.
GEVOLGEN = [
    # -- Niemand weet precies wat er is ---------------------------------------------------
    ("ilt-zicht", "vergunningverlener",
     "Je weet van je eigen bestand niet welke vergunningen nog bij de tijd zijn. Prioriteren "
     "gebeurt daardoor op gevoel in plaats van op de actualiteitsgraad."),
    ("ilt-zicht", "bedrijf",
     "Dat jouw vergunning niet is herzien betekent niet dat zij goed is. Een actualisatie kan "
     "jaren later alsnog komen, met strengere eisen dan waarop je investeerde."),
    ("ilt-zicht", "financier",
     "De ouderdom van een vergunning is geen signaal dat je kunt uitlezen: het bevoegd gezag "
     "weet het zelf niet. Een actief met een 'geldige' vergunning kan een onbekend "
     "aanscherpingsrisico dragen."),

    ("ilt-seveso", "toezichthouder",
     "Bij de zwaarste bedrijven haalt geen enkele dienst de afgesproken actualiteit. Juist waar "
     "het risico het grootst is, toets je tegen voorschriften die achterlopen."),
    ("ilt-seveso", "bedrijf",
     "Hoor je bij de ongeveer 150 majeure risicobedrijven met een verouderde vergunning, dan "
     "staat een actualisatietraject je te wachten — plan dat in plaats van af te wachten."),
    ("ilt-seveso", "bestuurder",
     "Een afspraak van 100% waar niemand aan voldoet is geen norm maar een intentie. De vraag "
     "is of de afspraak of de capaciteit bijgesteld moet worden."),

    ("ilt-emissies", "omwonende",
     "Een bedrijf met een verouderde vergunning mag onder de oude, ruimere voorwaarden blijven "
     "produceren. Wat is toegestaan zegt dus niet wat met de huidige inzichten aanvaardbaar is."),
    ("ilt-emissies", "vergunningverlener",
     "Zolang je niet actualiseert houd je een ruimere emissieruimte in stand dan je vandaag zou "
     "vergunnen. Niets doen is hier ook een besluit."),

    ("ilt-meten", "toezichthouder",
     "Er is geen meetreeks waaraan je de gevolgen van de achterstand kunt aflezen. Je kunt niet "
     "onderbouwen hoe erg het is — en ook niet dat het meevalt."),
    ("ilt-meten", "bestuurder",
     "Zonder meetgegevens over emissies en milieukwaliteit is er geen grond om te kiezen tussen "
     "meer capaciteit en andere prioriteiten."),

    ("ilt-verdringing", "vergunningverlener",
     "Een aanvraag heeft een wettelijke termijn, een actualisatie niet. Zonder beschermde tijd "
     "verliest het bijwerken van oude vergunningen elke week opnieuw."),
    ("ilt-verdringing", "bestuurder",
     "Dit is geen motivatieprobleem maar een ontwerpprobleem in de werkvoorraad. Meer mensen "
     "zonder beschermde tijd levert meer aanvragen op, geen actualisaties."),

    ("ar-geenstelsel", "vergunningverlener",
     "Je kunt niet opzoeken wat er al vergund is op hetzelfde water. Een besluit over de "
     "resterende ruimte rust dus op een onvolledig beeld."),
    ("ar-geenstelsel", "toezichthouder",
     "Er is geen bestand waarin vergunde en feitelijke lozingen naast elkaar staan. Afwijkingen "
     "vind je alleen als je ze zelf gaat zoeken."),
    ("ar-geenstelsel", "bedrijf",
     "Je kunt niet aantonen dat je binnen de ruimte blijft die anderen al gebruiken, want "
     "niemand kan je vertellen hoeveel dat is."),
    ("ar-geenstelsel", "financier",
     "Het cumulatierisico van een locatie is niet te prijzen: geen bronhouder kan verklaren "
     "hoeveel ruimte er in totaal al vergund is."),
    ("ar-geenstelsel", "architect",
     "Het ontbrekende object is een register dat vergunning, stof, hoeveelheid en waterlichaam "
     "aan elkaar knoopt. Zonder dat blijft elke analyse een reconstructie."),

    ("ar-herziening", "bedrijf",
     "Van bijna de helft van de lozingsvergunningen is onbekend wanneer zij voor het laatst is "
     "bezien. Vraag die datum op voordat je op de huidige voorschriften investeert."),
    ("ar-herziening", "financier",
     "Een inbreukprocedure van de Europese Commissie over de evaluatietermijn is een "
     "voorzienbaar aanscherpingsrisico op de hele portefeuille, niet op één vergunning."),

    ("ar-emissies", "toezichthouder",
     "Dat een bedrijf niets meldde betekent niet dat het niets loosde: de meeste lozingen "
     "blijven onder de rapportagedrempel. Een lege regel is geen nul."),
    ("ar-emissies", "omwonende",
     "De openbare emissiecijfers dekken maar een klein deel van wat er werkelijk wordt geloosd. "
     "Wat je niet in de database ziet, is daarmee niet afwezig."),

    ("ar-helft", "toezichthouder",
     "De helft van de vergunninghouders is niet in de toezichtgegevens terug te vinden. Of zij "
     "bezocht zijn weet je niet uit het systeem, alleen uit mensen."),

    ("ilt-ab7", "bedrijf",
     "Transparantie over de actualiteit van vergunningen zou jou ook helpen: je weet dan welke "
     "van jouw vergunningen in de wachtrij staat."),

    # -- Het geheel valt in stukken ---------------------------------------------------------
    ("ar-geenoptelsom", "vergunningverlener",
     "De ruimte die je vergunt telt op bij wat anderen al vergunden, maar die optelsom kan "
     "niemand maken. Je besluit per aanvraag over iets wat alleen in totaal betekenis heeft."),
    ("ar-geenoptelsom", "bedrijf",
     "Je kunt niet laten zien dat jouw lozing past binnen wat het water aankan, want de "
     "gezamenlijke vergunde ruimte is niet bekend."),
    ("ar-geenoptelsom", "planjurist",
     "Cumulatie is niet te onderbouwen. Een besluit dat op de gezamenlijke belasting steunt "
     "mist de gegevens waarop die onderbouwing zou moeten rusten."),
    ("ar-geenoptelsom", "financier",
     "Normoverschrijding ontstaat uit de optelsom, niet uit één vergunning. Dat maakt het "
     "risico van een afzonderlijk actief niet los te beoordelen."),

    ("ec-confetti", "vergunningverlener",
     "Eén initiatief komt binnen als losse aanvragen. Of je het geheel beoordeelt hangt ervan "
     "af of je ziet dat ze bij elkaar horen — en daar is geen voorziening voor."),
    ("ec-confetti", "bedrijf",
     "Je mag onderdelen los aanvragen en daarmee sneller beginnen, maar je loopt het risico een "
     "vergunning of melding te vergeten. Een eerste vergunning is geen groen licht voor het "
     "geheel."),
    ("ec-confetti", "planjurist",
     "Bij bezwaar en beroep ontbreekt het totaalbeeld van het initiatief. Dat geeft "
     "gefragmenteerde rechtsbescherming en maakt finale geschilbeslechting moeilijker."),
    ("ec-confetti", "omwonende",
     "Je ziet losse aanvragen voorbijkomen zonder dat ergens staat dat ze bij hetzelfde plan "
     "horen. Of er iets ontbreekt is voor jou net zo bewerkelijk uit te zoeken als voor de "
     "overheid."),

    ("kab-complex", "bedrijf",
     "Eén beschikking dekt je hele installatie: elke wijziging raakt haar, en je kunt geen "
     "deelactiviteit langs een lichtere route regelen. Dat maakt je afhankelijk van één "
     "doorlooptijd — bij een dienst die achterloopt met actualiseren."),
    ("kab-inherent", "bestuurder",
     "Het kabinet noemt de versnippering een inherent gevolg van een gewilde keuze. Reken dus "
     "op mitigeren, niet op wegnemen."),

    ("rli-overzicht", "toezichthouder",
     "Je ziet losse activiteiten en geen samenhangend bedrijf. Welk risico uit de combinatie "
     "ontstaat, moet je zelf reconstrueren."),

    # -- De norm is minder hard geworden ----------------------------------------------------
    ("rli-houvast", "toezichthouder",
     "Bij een open norm of een zorgplicht moet je per geval onderbouwen dat er iets mis is. Dat "
     "kost tijd en maakt een handhavingsbesluit kwetsbaarder."),
    ("rli-houvast", "bedrijf",
     "Een doelvoorschrift geeft je ruimte en onzekerheid tegelijk: pas achteraf blijkt of jouw "
     "invulling voldoende was."),
    ("rli-houvast", "planjurist",
     "Een besluit op een open norm vraagt meer motivering dan een besluit op een grenswaarde. "
     "Reken op een zwaardere toets bij de rechter."),

    ("ar-inbreuk", "bestuurder",
     "Een lopende inbreukprocedure zet een termijn op iets wat tot nu toe een interne ambitie "
     "was. Dat verandert de urgentie van de actualisatieslag."),

    # -- Het verschilt per plek -------------------------------------------------------------
    ("rli-verschillen", "bedrijf",
     "Dezelfde activiteit kan in twee gemeenten anders worden beoordeeld. Voor wie op meerdere "
     "plekken zit is dat een planningsrisico, geen detail."),
    ("rli-verschillen", "toezichthouder",
     "Je bent vaker de frontlijn waar het verschil zichtbaar wordt. Reken op de vraag waarom "
     "het hier anders gaat dan verderop."),
    ("ec-ab3", "planjurist",
     "Zolang het omgevingsplan niet af is blijft de BOPA het instrument van voorkeur, met "
     "tijdelijk twee regimes op één locatie als gevolg."),
    ("ec-ab3", "financier",
     "Een locatie kan onder twee regimes tegelijk vallen tot het omgevingsplan is bijgewerkt. "
     "Wat er geldt is dan niet uit één document te lezen."),

    # -- Bijsturen gebeurt pas achteraf ------------------------------------------------------
    ("rli-achteraf", "bedrijf",
     "Minder toetsing vooraf betekent dat je eerder mag beginnen en later alsnog kunt moeten "
     "herstellen. De kans op voldongen feiten ligt bij jou."),
    ("rli-achteraf", "omwonende",
     "Dat iets is begonnen betekent niet dat het is getoetst. Een deel van de beoordeling komt "
     "pas als er al gebouwd of geloosd wordt."),
    ("ilt-buitenbeeld", "toezichthouder",
     "Zonder actuele vergunning is er niets om op te handhaven; het bedrijf valt daarmee uit je "
     "blikveld zonder dat iemand dat besluit."),
    ("ar-toezichtdata", "bestuurder",
     "Of er bij alle grote bedrijven is geïnspecteerd is niet vast te stellen. Daarmee is er ook "
     "geen grond om te zeggen dat het toezicht toereikend is."),
    ("ar-geenvooruitgang", "bestuurder",
     "Twaalf jaar meten laat op de meeste plekken geen verbetering zien. Dat is de uitkomst "
     "waartegen elk nieuw plan zich moet verhouden."),
    ("ar-geenvooruitgang", "omwonende",
     "Voor de meeste van deze stoffen is het water bij jou in de buurt sinds 2012 niet schoner "
     "geworden."),

    # -- De digitale basis knelt -------------------------------------------------------------
    ("ar-handmatig", "vergunningverlener",
     "Een vraag als 'wie mag hier nikkel lozen' kost een handmatige zoektocht door honderden "
     "vergunningen. Dat is de reden dat die vraag in de praktijk niet gesteld wordt."),
    ("ar-handmatig", "architect",
     "De voorschriften zitten wel in de vergunning maar niet in een bevraagbare vorm. Het "
     "ontbrekende stuk is codificatie, niet opslag."),
    ("ilt-archief", "vergunningverlener",
     "Een onleesbare pdf is in de praktijk een niet-bestaande vergunning: je kunt er niet op "
     "zoeken en dus niet op sturen."),
    ("ilt-archief", "architect",
     "Het dossier is wel bewaard en niet ontsloten. Digitalisering begint hier bij het archief, "
     "niet bij een nieuw systeem."),
    ("ec-bopa", "omwonende",
     "Je ziet in Regels op de kaart dát er een afwijking is verleend, maar niet wat erin staat. "
     "Wat er op die plek mag is daarmee niet na te lezen."),
    ("ec-bopa", "planjurist",
     "De inhoud van een verleende BOPA is niet in de viewer te raadplegen. Verwijzen naar het "
     "geldende regime vraagt dus altijd het onderliggende besluit."),
    ("ar-excel", "bestuurder",
     "Als inspecteurs in eigen bestanden werken is er geen stuurinformatie, hoe goed het "
     "zaaksysteem ook is. Het probleem zit in het gebruik, niet in de software."),
    ("ec-workaround", "bedrijf",
     "Een bevoegd gezag dat buiten het loket om werkt is dienstbaar, maar jouw aanvraag staat "
     "dan niet in het stelsel. Vraag waar hij wél geregistreerd staat."),

    # -- Kennis blijft hangen waar ze ontstaat ------------------------------------------------
    ("rli-ko1", "bedrijf",
     "De wet legt een centrale verantwoordelijkheid bij jou, maar wat die inhoudt is niet "
     "uitgewerkt. Dat je iets 'in de geest van de wet' doet, is achteraf te betwisten."),
    ("rli-ab1", "bedrijf",
     "Afspraken over wat eigen verantwoordelijkheid concreet betekent zijn in jouw belang: zij "
     "maken achteraf-discussie minder waarschijnlijk."),
    ("ar-rodedraad", "architect",
     "Hetzelfde gebrek in 54 onderzoeken wijst niet op losse systemen maar op een ontbrekende "
     "afspraak over uitwisseling. Dat is een stelselontwerp, geen implementatie."),
    ("ar-strategie", "bestuurder",
     "De kenmerken staan in een vastgesteld besluit en zijn in de praktijk niet terug te zien. "
     "Er is dus een meetlat; die wordt alleen niet gebruikt."),
    ("kab-ondersteuning", "vergunningverlener",
     "Er is een aanspreekpunt voor hoe je iets aanpakt, maar het neemt je werkvoorraad niet "
     "over. Reken hier niet op als antwoord op capaciteitsgebrek: het helpt bij de eerste keer, "
     "niet bij de honderdste."),
]


def rollen() -> list[dict]:
    """De rollen met hun dekking erbij — wat de ingang van de pagina nodig heeft."""
    telling = dekking()
    return [{**r, **telling[r["id"]]} for r in ROLLEN]


def per_rol(rol_id: str) -> list[dict]:
    """De bevindingen die voor deze rol geduid zijn, elk met het gevolg erbij.

    De volgorde volgt die van `BEVINDINGEN`, zodat de lijst stabiel blijft en niet per
    verzoek schuift."""
    gevolg_van = {b: g for b, r, g in GEVOLGEN if r == rol_id}
    uit = []
    for b in bevindingen_mod.bevindingen():
        if b["id"] in gevolg_van:
            uit.append({**b, "gevolg": gevolg_van[b["id"]]})
    return uit


def gevolgen_bij(bevinding_id: str) -> list[dict]:
    """Alle gevolgen van één bevinding, met de rol erbij. Dit is wat een geopende kaart toont:
    dezelfde constatering, en wat zij voor elk van de rollen betekent."""
    return [{"rol": r, "rol_naam": OP_ID[r]["naam"], "soort": OP_ID[r]["soort"], "wat": g}
            for b, r, g in GEVOLGEN if b == bevinding_id]


def dekking() -> dict:
    """Per rol: hoeveel bevindingen er geduid zijn, van hoeveel in totaal.

    **Dit getal hoort op de pagina.** Een rolfilter dat veertien van de vierenvijftig
    bevindingen laat zien, ziet er precies zo uit als een volledig gevulde rol — tenzij erbij
    staat hoe ver het is. Bewust onvolledig is iets anders dan stilletjes leeg."""
    totaal = len(bevindingen_mod.BEVINDINGEN)
    uit = {}
    for r in ROLLEN:
        n = sum(1 for _b, rol, _g in GEVOLGEN if rol == r["id"])
        uit[r["id"]] = {"geduid": n, "totaal": totaal}
    return uit


def telling() -> dict:
    """Alles geteld uit de lijsten, nooit getypt — dezelfde regel als elders in dit dossier."""
    gedekt = {b for b, _r, _g in GEVOLGEN}
    return {
        "rollen": len(ROLLEN),
        "gevolgen": len(GEVOLGEN),
        "rollen_met_gevolgen": sum(1 for r in ROLLEN
                                   if any(rol == r["id"] for _b, rol, _g in GEVOLGEN)),
        "bevindingen_geduid": len(gedekt),
        "bevindingen": len(bevindingen_mod.BEVINDINGEN),
    }
