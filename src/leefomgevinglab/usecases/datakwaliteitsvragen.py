"""Wat het datakwaliteitsonderzoek opleverde, en welke vragen er nog open staan.

Op 4 december 2026 is de hele keten vergunning · norm · meting op datakwaliteit onderzocht, in
een dossier gelegd en door vier specialisten nagelezen — vergunningverlening, toezicht,
datakwaliteit en wetenschap. Zij weerlegden vier bevindingen, vervingen één aanname door een
meting en corrigeerden zes getallen. Daarna is gebouwd wat zonder een extern antwoord te bouwen
was; hoeveel dat er zijn leidt `overzicht()` af uit `MAATREGELEN`.

**Waarom deze pagina bestaat.** Een onderzoek dat in een document eindigt, eindigt. Wat hier
staat is de stand: wat er is veranderd, wat dat opleverde, en — vooral — **welke vraag welke
maatregel blokkeert**. Dat laatste is de bruikbare helft: een vraag zonder gevolg is een
nieuwsgierigheid, een vraag die een maatregel tegenhoudt is een opdracht.

**Eén regel voor deze module.** Elke bewering die uit de data te halen is, draagt een
`controle`-sleutel waarmee `tests/test_datakwaliteitsvragen.py` haar tegen de werkelijke
bestanden legt. Een pagina die over datakwaliteit gaat en zelf getypte getallen toont die niet
meer kloppen, is het probleem dat zij beschrijft. Wat géén `controle` heeft is projectstatus
(wat is gebouwd, welke vraag staat open) en dat is niet uit code af te leiden.
"""
import json
from pathlib import Path

#: De vier invalshoeken waarlangs het dossier is gereviewd, met de reviewer die hem leverde.
DISCIPLINES = {
    "V": {"naam": "Vergunningverlening",
          "wie": "watervergunning op rijkswater — Bal/Bkl, ABM en immissietoets",
          "review": "docs/reviews/review-vergunning-2026-12-04.md"},
    "T": {"naam": "Toezicht",
          "wie": "VTH waterkwaliteit — inspectievoorbereiding, bewijsvoering, LHSO",
          "review": "docs/reviews/review-toezicht-2026-12-04.md"},
    "D": {"naam": "Datakwaliteit",
          "wie": "informatiemodellen, Aquo, meetnetbeheer",
          "review": "docs/reviews/review-datakwaliteit-2026-12-04.md"},
    "W": {"naam": "Wetenschap",
          "wie": "aquatische chemie, milieustatistiek, hydrologie",
          "review": "docs/reviews/review-wetenschap-2026-12-04.md"},
}

#: Wat er is gebeurd, in de orde waarin het gebeurde. `controle` verwijst naar een getal dat
#: `overzicht()` uit de echte bestanden haalt, zodat de stap niet kan gaan liegen.
ACTIE = [
    {"stap": "meten", "datum": "2026-12-04",
     "wat": "Zes analyses op de ruwe WKP-download (142 MB, 384.259 rijen) en het live "
            "vergunningregister. Geen enkele bevinding is een vermoeden.",
     "uitkomst": "8666 meetreeksen doorgerekend; censurering, betrouwbaarheidsintervallen, "
                 "fysische consistentie, toetsbaarheid tegen de norm en de interne "
                 "consistentie van vergunningen.",
     "controle": "reeksen"},
    {"stap": "dossier", "datum": "2026-12-04",
     "wat": "Een dossier van vijf lagen (meetdata, vergunningen, normen, koppeling, model), "
            "per bevinding met de meting, het gevolg, wat dit lab zelf kan uitrekenen en de "
            "concrete vraag aan een specialist.",
     "uitkomst": "docs/datakwaliteitsdossier-maas.md",
     "controle": None},
    {"stap": "review", "datum": "2026-12-04",
     "wat": "Vier specialisten lazen het dossier na met de scripts erbij, elk vanuit een "
            "eigen invalshoek.",
     "uitkomst": "Vier bevindingen weerlegd, één aanname door een meting vervangen, zes "
                 "getallen gecorrigeerd — en één bevinding toegevoegd die het dossier miste.",
     "controle": "reviews"},
    {"stap": "narekenen", "datum": "2026-12-04",
     "wat": "Elke claim van de reviewers is door dit lab zelf nagerekend voordat zij is "
            "overgenomen; waar een reviewer ernaast zat, staat dat er ook.",
     "uitkomst": "Zes verificatiescripts (09 tot 14 in scripts/datakwaliteit/).",
     "controle": "scripts"},
    {"stap": "bouwen", "datum": "2026-12-04/05",
     "wat": "De maatregelen uitgevoerd die zonder een extern antwoord te bouwen waren, elk "
            "met tests en mutatietests. Hoeveel dat er zijn staat hierboven, afgeleid — een "
            "getypt aantal loopt uit de pas zodra er een maatregel bij komt, en dát is de fout "
            "die deze pagina beschrijft.",
     "uitkomst": "31 vals-positieve normoverschrijdingen weg, de kernbevinding op het juiste "
                 "water, en bij elk gemeten getal een betrouwbaarheidsinterval.",
     "controle": "maatregelen_klaar"},
]

#: De maatregelen uit §8 van het dossier, met hun stand. `effect` is gemeten na de ingreep;
#: `blokkade` verwijst naar de vraag-id die hem tegenhoudt.
#:
#: `controle` mag alleen een sleutel noemen die `controlegetallen()` werkelijk oplevert — een
#: test dwingt dat af. Waar een effect niet uit die twee bestanden te halen is (het aantal
#: normoverschrijdingen vraagt ook de normen en de toetsing), staat `None` en rust de bewering
#: op het dossier en de commitgeschiedenis in plaats van op deze pagina.
MAATREGELEN = [
    {"nr": 1, "wat": "De toetsconventie toepassen: halve rapportagegrens bij een gemiddelde, "
                     "volle bij een maximum — zoals de bron zelf doet.",
     "status": "klaar",
     "effect": "Normoverschrijdingen 108 → 69; de 34 die op een reeks zonder één enkele "
               "detectie rustten, zijn er 0. Vier blijven over als *niet toetsbaar*.",
     "blokkade": None, "controle": None},
    {"nr": 2, "wat": "Het bindende jaarvolume gebruiken in plaats van de piekcapaciteit.",
     "status": "klaar",
     "effect": "Fosfor bij Brakel 26,3% → 22,8%. Bij het Ministerie van Defensie rekende dit "
               "lab met 1825 m³/jaar waar de vergunning 120 toestaat.",
     "blokkade": None, "controle": None},
    {"nr": 3, "wat": "De kernbevinding op de hoofdstroom publiceren en getijdenwater uitsluiten.",
     "status": "klaar",
     "effect": "0 tot 16,3% in plaats van 0 tot 26,3%; vier van de negen meetpunten liggen op "
               "zoet getijdenwater of overgangswater.",
     "blokkade": None, "controle": "kernbevinding_pct"},
    {"nr": 4, "wat": "Een label in plaats van een getal waar de mediaan een rapportagegrens is.",
     "status": "klaar",
     "effect": "De `<`-notatie, 63 keer op één /kmg-pagina; 4621 van de 8666 reeksen betreft "
               "het.",
     "blokkade": None, "controle": "mediaan_is_grens"},
    {"nr": 5, "wat": "Een betrouwbaarheidsinterval bij elk gemeten getal, met zijn werkelijke "
                     "dekking en de autocorrelatie als voorbehoud.",
     "status": "klaar",
     "effect": "Dekking 0,951–0,978; 45% van de intervallen heeft geen breedte, in 100% van "
               "die gevallen door censurering; lag-1 autocorrelatie mediaan +0,31.",
     "blokkade": None, "controle": "intervallen"},
    {"nr": 6, "wat": "Getijden- en overgangswater hun eigen behandeling geven in plaats van ze "
                     "uit de kernbevinding te laten — consistent met de uitsluiting van "
                     "kustwater.",
     "status": "wacht op antwoord", "effect": None, "blokkade": "W9", "controle": None},
    {"nr": 7, "wat": "De 18 vergunningen op NL90_1 in de stroomvolgorde plaatsen.",
     "status": "wacht op antwoord",
     "effect": "Zou het deel van het register dat buiten elke toerekening valt van 36% naar "
               "ongeveer 10% brengen.",
     "blokkade": "W6", "controle": None},
    {"nr": 8, "wat": "Het fractieonderscheid stofspecifiek maken in plaats van categorisch.",
     "status": "open",
     "effect": "Na de review drie stoffen in plaats van de negen die versie 1 beweerde — "
               "boor, uranium en molybdeen. Daarom onderaan.",
     "blokkade": None, "controle": None},
    {"nr": 9, "wat": "Afvoerreeksen bij de meetpunten binnenhalen; dat haalt de dominante "
                     "onzekerheidsterm uit elk percentage.",
     "status": "geblokkeerd",
     "effect": "Het eindpunt dat een reviewer voorstelde geeft HTTP 200, maar "
               "waterinfo.rws.nl/robots.txt zegt `Disallow: /` voor elke user-agent en "
               "`/api/` staat niet bij de uitzonderingen. Dit lab volgt robots.txt.",
     "blokkade": "D7", "controle": None},
    {"nr": 10, "wat": "De drempel van `norm_overschreden_bovenstrooms` zo zetten dat het "
                      "signaal onderscheidt.",
     "status": "wacht op antwoord",
     "effect": "De drempel staat op 1, dus zwaarte `hoog` op tien van de tien waterlichamen — "
               "ook ná maatregel 1. Het signaal waarmee een inspecteur sorteert, sorteert niet. "
               "Een nieuwe drempel kiezen is een oordeel over wat urgent is.",
     "blokkade": "T4", "controle": None},
]

#: De vragen. `status` is `open` of `beantwoord`; bij `beantwoord` staat erbij wie hem
#: beantwoordde en wat er daardoor is veranderd. `blokkeert` noemt het maatregelnummer dat op
#: dit antwoord wacht — dat is de reden om de vraag te stellen.
VRAGEN = [
    # ---- beantwoord tijdens de review, en elk antwoord heeft iets veranderd ----
    {"id": "D1", "discipline": "D", "status": "beantwoord",
     "vraag": "Wat is de bedoelde interpretatie van `Numeriekewaarde` bij `Limietsymbool = '<'` "
              "— de rapportagegrens, de helft daarvan, of iets anders?",
     "antwoord": "De bron zegt het zelf. In `krw_normen.json` is `getoetst / rapportagegrens` "
                 "bij grondslag jaargemiddelde exact 0,500 in 1026 van de 1513 gevallen en bij "
                 "maximum exact 1,000 in 843 van 1156. Rijkswaterstaat vult dus een halve "
                 "grens in; dit lab gebruikte de ruwe waarde.",
     "gevolg": "Maatregel 1. Haalde 31 normoverschrijdingen weg die de bron zelf als Voldoet "
               "beoordeelt, waaronder alle vijf bij Stevensweert.",
     "door": "de datakwaliteitsreview", "blokkeert": None},
    {"id": "D5", "discipline": "D", "status": "beantwoord",
     "vraag": "Wat is de gecombineerde meetonzekerheid van een metaalbepaling in "
              "oppervlaktewater? Dit lab nam 20% aan voor het verschil van twee bepalingen.",
     "antwoord": "Niet nodig om te vragen — hij is uit de data te meten. Gepaard per monster "
                 "is sd(ln nf/NVT) 0,046 tot 0,094, dus 5 tot 9 procent per monsterpaar.",
     "gevolg": "De drempel onder bevinding A4 ging van 0,8 naar ongeveer 0,97, en de "
               "splitsing van 10/9 naar 16/3 stoffen.",
     "door": "de datakwaliteits- en wetenschapsreview", "blokkeert": None},
    {"id": "D4", "discipline": "D", "status": "beantwoord",
     "vraag": "Rusten de reeksen `nf` en `NVT` op hetzelfde monster, of zijn het aparte "
              "bemonsteringen?",
     "antwoord": "Hetzelfde monster: 1353 van de 1494 paren delen alle meetdata, samen 18.992 "
                 "gepaarde waarnemingen.",
     "gevolg": "Bevinding A3 is daarmee grotendeels ingetrokken. Gepaard getoetst is het teken "
               "bij boor (47,0%) en uranium (45,2%) een muntworp, dus de ware verhouding is 1 "
               "en de 111 'fysisch onmogelijke' gevallen waren ruis.",
     "door": "de datakwaliteitsreview", "blokkeert": None},
    {"id": "V4a", "discipline": "V", "status": "beantwoord",
     "vraag": "Is een debietvoorschrift een piekcapaciteit of een bedrijfsgemiddelde?",
     "antwoord": "De bron antwoordt zelf: 54 van de 58 debietrijen dragen "
                 "`Bewerkingsmethode = \"Maximum waarde\"`. Dat veld werd opgehaald en in nul "
                 "berekeningen gebruikt.",
     "gevolg": "Maatregel 2, plus de weerlegging van bevinding B4 — de 'factor 599' bij O-I "
               "Manufacturing was ons eigen debietgetal, niet hun inconsistentie.",
     "door": "de vergunningreview", "blokkeert": None},

    # ---- open, en elk met wat het antwoord verandert ----
    {"id": "V1", "discipline": "V", "status": "open",
     "vraag": "620 van de 782 voorschriften dragen geen einddatum. Betekent dat in de praktijk "
              "'geldt tot wederopzegging', of zit er wél een einddatum in het besluit die niet "
              "in de Atlas staat?",
     "verandert": "Of de status `onbekend` meetelt in de vergunde som — en dus elk vergund "
                  "totaal in dit lab.", "blokkeert": None},
    {"id": "V2", "discipline": "V", "status": "open",
     "vraag": "Begrenst een concentratie-eis voor een metaal in een effluent de totale "
              "concentratie of de opgeloste fractie? Het veld `Hoedanigheid` staat bij zink 32 "
              "van de 35 keer op 'Niet van toepassing'.",
     "verandert": "Of de toerekening voor tien metalen mag doorgaan. Dit is de schakel waarop "
                  "de hele vergelijking met de KRW-norm rust.", "blokkeert": None},
    {"id": "V4b", "discipline": "V", "status": "open",
     "vraag": "Is er een vuistregel of bedrijfstijd waarmee een concentratie-eis naar een "
              "jaarvracht te herleiden is, nu vaststaat dat het debiet een piek is?",
     "verandert": "De methode waarmee 102 van de 512 geldende voorschriften een vracht "
                  "krijgen.", "blokkeert": None},
    {"id": "V5", "discipline": "V", "status": "open",
     "vraag": "Staan er binnen één vergunning eisen náást elkaar die voor verschillende "
              "lozingspunten of bedrijfssituaties gelden, en is dat uit het voorschrift te zien?",
     "verandert": "Of het maximum (alternatieven) of de som (gelijktijdige punten) de "
                  "bovengrens is. Dit lab neemt nu het maximum.", "blokkeert": None},
    {"id": "V6", "discipline": "V", "status": "open",
     "vraag": "Waar wordt de indirecte lozing op een rwzi geregeld, en bestaat daarvoor een "
              "register dat ruimtelijk of op bedrijf te bevragen is?",
     "verandert": "Of het gat van de indirecte lozingen te dichten is of blijvend benoemd moet "
                  "worden. De zeven zuiveringen in dit register begrenzen vijf grootheden — "
                  "geen metaal, geen ZZS.", "blokkeert": None},
    {"id": "V7", "discipline": "V", "status": "open",
     "vraag": "De eis '20 mg/l minerale olie' staat identiek in 22 van de 63 vergunningen. Is "
              "dat een BBT-waarde of een immissiegetoetste waarde?",
     "verandert": "Of de spreiding tussen vergunningen überhaupt informatie draagt.",
     "blokkeert": None},
    {"id": "V8", "discipline": "V", "status": "open",
     "vraag": "Begrenst de vergunning bij doorvoer (chloride) de netto toevoeging of de bruto "
              "lozing?",
     "verandert": "Of dit lab chloridevrachten dubbeltelt.", "blokkeert": None},

    {"id": "T1", "discipline": "T", "status": "open",
     "vraag": "Welke uitspraak is voor een inspectievoorbereiding het meest bruikbaar: '21% "
              "verklaard', '21% met een band van 6 tot 32%', of 'in de orde van een vijfde'?",
     "verandert": "Hoe elk getal op /toezicht en /maaskaart wordt gepresenteerd.",
     "blokkeert": None},
    {"id": "T2", "discipline": "T", "status": "open",
     "vraag": "36% van het register doet niet mee aan de toerekening. Is 'deze vergunning valt "
              "buiten het model, met reden' een bruikbaar signaal, of is een onvolledig model "
              "erger dan geen model?",
     "verandert": "Of /maaskaart de niet-toerekenbare vergunningen toont of verzwijgt.",
     "blokkeert": None},
    {"id": "T4", "discipline": "T", "status": "open",
     "vraag": "Bij welke bandbreedte houdt een signaal op bruikbaar te zijn — wanneer zou u "
              "zeggen 'ga eerst vaker meten' in plaats van 'ga kijken'? En welke omvang "
              "rechtvaardigt zwaarte `hoog`?",
     "verandert": "De drempel van `norm_overschreden_bovenstrooms`, die nu op 1 staat en "
                  "daardoor zwaarte `hoog` geeft op tien van de tien waterlichamen. Het "
                  "signaal waarmee een inspecteur sorteert, sorteert niet.",
     "blokkeert": 10},
    {"id": "T5", "discipline": "T", "status": "open",
     "vraag": "Bij vier combinaties ligt de rapportagegrens boven de norm, zodat niet is vast "
              "te stellen of de norm gehaald wordt. Koppelt u dat terug aan de bronhouder?",
     "verandert": "Of de terugkoppelmodule dit als signaal naar buiten brengt.",
     "blokkeert": None},
    {"id": "T6", "discipline": "T", "status": "open",
     "vraag": "Komt het voor dat een waterkwaliteitsprobleem aan een indirecte lozer wordt "
              "toegeschreven, en langs welk spoor komt die informatie bij u?",
     "verandert": "Of het gat uit V6 in de praktijk zo groot is als het in de data lijkt.",
     "blokkeert": None},
    {"id": "T7", "discipline": "T", "status": "open",
     "vraag": "Zou u per signaal willen zien waarop het rust — bron, conventie of aanname — en "
              "zou dat uw interventiekeuze veranderen?",
     "verandert": "Of de drie herkomsten die /maaskaart nu per stofrij toont, ook op /toezicht "
                  "per signaal moeten komen.", "blokkeert": None},
    {"id": "T8", "discipline": "T", "status": "open",
     "vraag": "Wat doet u als de rapportagegrens boven de norm ligt: een andere methode vragen, "
              "of de stof laten rusten?", "verandert": "De vervolgactie bij de vier onmeetbare "
     "combinaties.", "blokkeert": None},

    {"id": "D2", "discipline": "D", "status": "open",
     "vraag": "Is er een veld dat de rapportagegrens expliciet draagt, los van de waarde? En is "
              "die grens stabiel per lab, stof en jaar, of per monster?",
     "verandert": "Of de toetsbaarheid tegen de norm voor álle reeksen te bepalen is of alleen "
                  "voor de gecensureerde.", "blokkeert": None},
    {"id": "D3", "discipline": "D", "status": "open",
     "vraag": "Welke schatter adviseert u voor een gedeeltelijk gecensureerde reeks van 13 "
              "waarnemingen — Kaplan-Meier, regression-on-order-statistics of substitutie? En "
              "vanaf welk censureringspercentage is géén schatting beter dan een schatting?",
     "verandert": "Of dit lab de 1922 gedeeltelijk gecensureerde reeksen een getal geeft of een "
                  "label. Bij 1160 daarvan is de mediaan zelf een grens, bij 762 een echte "
                  "meting — dus de vraag splitst zich.", "blokkeert": None},
    {"id": "D6", "discipline": "D", "status": "open",
     "vraag": "Is bekend bij hoeveel stof-meetpuntcombinaties landelijk de rapportagegrens "
              "boven de norm ligt? Dit lab meet 38 van 2318 op het RWS-meetnet.",
     "verandert": "Of dit een lokale eigenaardigheid is of een systeembevinding.",
     "blokkeert": None},
    {"id": "D7", "discipline": "D", "status": "open",
     "vraag": "De Digitale Delta geeft 401 op elk data-eindpunt en de WKP-module komt begin "
              "2027. Bestaat er een open, gedocumenteerde ingang waarmee een meetreeks én een "
              "afvoerreeks machinaal te volgen is?",
     "verandert": "Of dit lab ooit iets anders dan een momentopname kan zijn — en maatregel 9, "
                  "want de route die een reviewer voorstelde is door robots.txt gesloten.",
     "blokkeert": 9},
    {"id": "D8", "discipline": "D", "status": "open",
     "vraag": "`Zwevende stof` is met 83 voorschriften de meest voorkomende parameter in het "
              "Maasregister en haar Aquo-code `ZS` is vervallen, zonder opvolger in `Vervangen "
              "door`. Wat is de bedoelde migratieweg? Een reviewer wees op de kolom `Groep`: "
              "`ZS` is een `Object` en geen `ChemischeStof`.",
     "verandert": "Of 83 voorschriften een sleutel krijgen.", "blokkeert": None},
    {"id": "D9", "discipline": "D", "status": "open",
     "vraag": "257 reeksen dragen meerdere rapportagegrenzen en 231 dezelfde waarde zowel als "
              "`<X` als als `X`. Is de analysemethode binnen een reeks homogeen?",
     "verandert": "Of een reeks als één grootheid mag worden behandeld — de dimensie "
                  "*vergelijkbaarheid*, die het dossier miste.", "blokkeert": None},
    {"id": "D10", "discipline": "D", "status": "open",
     "vraag": "`Limietsymbool = '>'` komt 942 keer voor en valt nu buiten elke behandeling. Wat "
              "betekent het hier?",
     "verandert": "Of er een derde censureringsvorm bij komt.", "blokkeert": None},

    {"id": "W1", "discipline": "W", "status": "open",
     "vraag": "Is er een verantwoorde manier om over 92 grotendeels niet-aangetroffen stoffen "
              "een uitspraak te doen die beleidsmatig iets betekent — 'de belasting ligt onder "
              "X' met een expliciete betrouwbaarheid?",
     "verandert": "Of de 3461 volledig gecensureerde reeksen iets kunnen zeggen of alleen "
                  "kunnen zwijgen.", "blokkeert": None},
    {"id": "W3", "discipline": "W", "status": "open",
     "vraag": "Welke grootheid hoort tegen een vergunde jaarvracht te worden gelegd — de "
              "mediaan, het jaargemiddelde of een vrachtgewogen gemiddelde? Dit lab gebruikt de "
              "mediaan voor de toerekening en de grondslag van de norm voor de toetsing.",
     "verandert": "De teller van elk gepubliceerd percentage; de wetenschapsreview schat de "
                  "bias op orde ×2.", "blokkeert": None},
    {"id": "W4", "discipline": "W", "status": "open",
     "vraag": "Hoort de drempel voor 'het fractieonderscheid draagt geen informatie' "
              "stofspecifiek te zijn — afhankelijk van de zwevendstofconcentratie of de Kd?",
     "verandert": "Hóe maatregel 8 wordt uitgevoerd — die kan ook met de huidige drempel, "
                  "maar dan blijft de keuze van 0,97 een labkeuze. Dit antwoord maakt haar een "
                  "stofeigenschap.",
     "blokkeert": None},
    {"id": "W5", "discipline": "W", "status": "open",
     "vraag": "Voor welke metalen naast zink is een biobeschikbaarheidscorrectie gangbaar, en "
              "verandert die de rangorde van de fractieverhoudingen?",
     "verandert": "Welke normen per meetpunt gecorrigeerd horen te worden in plaats van "
                  "generiek toegepast.", "blokkeert": None},
    {"id": "W6", "discipline": "W", "status": "open",
     "vraag": "Bestaat er een publieke bron voor de hydrologische ordening van "
              "KRW-waterlichamen? En specifiek: hoe verhoudt `NL90_1` — de Midden-Limburgse en "
              "Noord-Brabantse kanalen, met 18 vergunningen — zich tot de hoofdstroom?",
     "verandert": "Maatregel 7. Nu valt 36% van het register buiten elke toerekening, en "
                  "antimoon en titaan zijn daardoor nergens zichtbaar terwijl zij gemeten, "
                  "genormeerd én vergund zijn.", "blokkeert": 7},
    {"id": "W7", "discipline": "W", "status": "open",
     "vraag": "Hoe groot is de bias van een mediaanconcentratie maal een gemiddelde jaarafvoer "
              "voor een rivier als de Maas, gegeven dat concentratie en afvoer gecorreleerd "
              "zijn (verdunning), en in welke richting?",
     "verandert": "De dominante term in de onzekerheidsbegroting.", "blokkeert": None},
    {"id": "W8", "discipline": "W", "status": "open",
     "vraag": "Hoe groot is de retentie — bezinking, opname, afbraak — tussen een lozingspunt "
              "en een meetpunt tientallen kilometers verderop, voor een metaal tegenover een "
              "nutriënt?",
     "verandert": "Of een bovengrens zonder retentiecorrectie verdedigbaar blijft; de "
                  "wetenschapsreview schat ×1,1 tot ×2,4.", "blokkeert": None},
    {"id": "W9", "discipline": "W", "status": "open",
     "vraag": "Vier van de negen meetpunten liggen op zoet getijdenwater (R8) of overgangswater "
              "(O2b); chloride bij de Haringvlietsluis is 87 mg/l, boven zowel de Maas (34) als "
              "de Rijn (65). Geldt het argument waarmee dit lab kustwater uitsluit ook daar, en "
              "vanaf welk punt in de Maasdelta houdt een eendimensionaal verdunningsmodel op? "
              "En hoort het Julianakanaal (categorie Meer) er wél in terwijl NL90_1 — ook Meer "
              "— eruit is?",
     "verandert": "Maatregel 6, en daarmee op welke meetpunten dit lab überhaupt een percentage "
                  "mag publiceren.", "blokkeert": 6},
]


def _getal(pad: str, fn, standaard=None):
    """Een getal uit een momentopname, of `standaard` als het bestand er niet is."""
    p = Path(pad)
    if not p.exists():
        return standaard
    try:
        return fn(json.loads(p.read_text(encoding="utf-8")))
    except (ValueError, OSError, KeyError, TypeError):   # pragma: no cover — bron mag wegvallen
        return standaard


def controlegetallen(metingen_pad: str = "", overzicht_pad: str = "") -> dict:
    """De getallen die deze pagina over zichzelf beweert, uit de echte bestanden gehaald.

    Dit is de waarborg tegen het probleem dat deze pagina beschrijft: een tekst over
    datakwaliteit die zelf getypte getallen toont die niet meer kloppen. Wat hier niet uit te
    halen valt — welke maatregel gebouwd is, welke vraag open staat — is projectstatus en komt
    uit de constanten hierboven.
    """
    reeksen = _getal(metingen_pad,
                     lambda d: sum(len(p["stoffen"]) for p in d["punten"]))
    grens = _getal(metingen_pad,
                   lambda d: sum(1 for p in d["punten"] for s in p["stoffen"]
                                 if s.get("mediaan_is_rapportagegrens")))
    intervallen = _getal(metingen_pad,
                         lambda d: sum(1 for p in d["punten"] for s in p["stoffen"]
                                       if s.get("ci_mediaan")))
    hoofdstroom = _getal(overzicht_pad, lambda d: [
        s["aandeel_pct"] for p in d["punten"] if p.get("hoofdstroom") is True
        for s in p["stoffen"] if s.get("aandeel_pct") is not None])
    return {
        "reeksen": reeksen,
        "mediaan_is_grens": grens,
        "intervallen": intervallen,
        "stoffen": _getal(metingen_pad,
                          lambda d: len({s["code"] for p in d["punten"]
                                         for s in p["stoffen"]})),
        "kernbevinding_pct": (round(max(hoofdstroom), 1) if hoofdstroom else None),
        "reviews": len(DISCIPLINES),
        "scripts": len(list(Path("scripts/datakwaliteit").glob("*.py")))
        if Path("scripts/datakwaliteit").exists() else None,
        "maatregelen_klaar": sum(1 for m in MAATREGELEN if m["status"] == "klaar"),
    }


def overzicht(metingen_pad: str = "", overzicht_pad: str = "") -> dict:
    """Alles wat de pagina nodig heeft, met de tellingen afgeleid."""
    open_vragen = [v for v in VRAGEN if v["status"] == "open"]
    beantwoord = [v for v in VRAGEN if v["status"] == "beantwoord"]
    blokkerend = [v for v in open_vragen if v.get("blokkeert")]
    return {
        "disciplines": DISCIPLINES,
        "actie": ACTIE,
        "maatregelen": MAATREGELEN,
        "vragen": VRAGEN,
        "controle": controlegetallen(metingen_pad, overzicht_pad),
        "telling": {
            "vragen": len(VRAGEN),
            "open": len(open_vragen),
            "beantwoord": len(beantwoord),
            "blokkerend": len(blokkerend),
            "per_discipline": {d: sum(1 for v in open_vragen if v["discipline"] == d)
                               for d in DISCIPLINES},
            "maatregelen": len(MAATREGELEN),
            "klaar": sum(1 for m in MAATREGELEN if m["status"] == "klaar"),
            "wacht": sum(1 for m in MAATREGELEN if m["status"] == "wacht op antwoord"),
        },
        "dossier": "docs/datakwaliteitsdossier-maas.md",
    }
