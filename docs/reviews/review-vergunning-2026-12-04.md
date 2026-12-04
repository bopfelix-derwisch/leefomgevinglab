# Review · datakwaliteitsdossier Maas
## Vanuit de praktijk van vergunningverlening watervergunningen rijkswater

**Reviewdatum 4 december 2026.** Gereviewd: `docs/datakwaliteitsdossier-maas.md` v1, met
verificatie in `usecases/gebruiksruimte/atlas_register.py`, `usecases/kmg/lozingsmodel.py`,
`usecases/kmg/service.py`, `usecases/voorschrift_geldigheid.py`,
`connectors/smwk_atlas.py`, `usecases/kmg/stoffenkeuze.py`, en op een gecachete, volledige
Atlas-respons (`/mnt/nvme/geluidsmeter/data/cache/51c40c650a8365ca.json`, 753 voorschriften
over 63 kenmerken, mét alle 17 opgevraagde kolommen).

---

## 0. Oordeel in één alinea

Het dossier is als datakwaliteitsinventarisatie van hoge kwaliteit en op de meetlaag (A1–A8)
en de modellaag (E1–E4) naar mijn beste inschatting feitelijk juist. Maar de kern van laag B —
bevinding **B4**, die het dossier zelf "de belangrijkste vraag aan een vergunningverlener"
noemt — is **feitelijk onjuist**, en zij is onjuist op precies de manier die het dossier in B1
als zijn eigen duurste les beschrijft: de bron is bevraagd en niet gelezen. De twee velden die
B4's vraag beantwoorden (`Bewerkingsmethode` en de m³/jaar-debieteis) zijn sinds 29 november
2026 opgehaald en worden in geen enkele berekening gebruikt. Het aangehaalde vlaggenschipgeval
(O-I Manufacturing, "factor 599") is bij nameten een **intern volkomen consistente vergunning**;
de 599 is een artefact van dit lab. Daarnaast is B3 overdreven ("de hoedanigheid zegt niets" —
zij zegt precies wat een vergunningverlener verwacht) en B2 adresseert het verkeerde risico.
Vier van de zes vragen in set V zijn verkeerd gesteld of aan de verkeerde persoon gericht, en
twee vragen die dit dossier zou moeten stellen staan er niet in.

---

## 1. Bevinding B4 — "een vergunning kan intern een factor 599 uiteenlopen"

### 1.1 Vergunningtechnisch oordeel: de bevinding is onjuist en het vlaggenschipgeval weerlegt haar

Ik heb alle twaalf voorschriften van O-I Manufacturing (`DLB2007/12548`, Maastricht) uit de
bron gehaald. Mét de velden die het dossier niet gebruikt:

| parameter | waarde | eenheid | bemonstering | **bewerkingsmethode** |
|---|---|---|---|---|
| Debiet | 205.000 | m³/dag | verzamelmonster 24 u | **Maximum waarde** |
| minerale olie | 20 | mg/l | **steekmonster** | **Maximum waarde** |
| minerale olie | 2500 | kg/jaar | verzamelmonster 24 u | **Jaarvracht** |
| chloride | 150 | mg/l | steekmonster | Maximum waarde |
| chloride | 20.000 | kg/jaar | verzamelmonster 24 u | Jaarvracht |
| sulfaat | 150 | mg/l | steekmonster | Maximum waarde |
| sulfaat | 20.000 | kg/jaar | verzamelmonster 24 u | Jaarvracht |
| Zwevende stof | 30 | mg/l | steekmonster | Maximum waarde |
| Zwevende stof | 4000 | kg/jaar | verzamelmonster 24 u | Jaarvracht |
| Zuurgraad | 6,5 / 9,0 | – | steekmonster | **Minimum** / Maximum waarde |
| Warmte | 0,46 | MJ/s | steekmonster | Maximum waarde |

Deel nu per stof de jaarvracht door de concentratie-eis. Dat geeft het **jaarvolume dat de
vergunningverlener zelf heeft gebruikt** om die jaarvracht te stellen:

| stof | kg/jaar ÷ mg/l | impliciet jaarvolume |
|---|---|---|
| chloride | 20.000 / 150 | **133.333 m³/jr** |
| sulfaat | 20.000 / 150 | **133.333 m³/jr** |
| Zwevende stof | 4.000 / 30 | **133.333 m³/jr** |
| minerale olie | 2.500 / 20 | 125.000 m³/jr |

Vier stoffen, één en hetzelfde ontwerpvolume, spreiding **1,07** (gemeten: zie §1.5). Dit is
geen vergunning die intern een factor 599 uiteenloopt — dit is een vergunning waarin de
jaarvrachten regel voor regel uit de concentratie-eisen zijn afgeleid op een ontwerpdebiet van
ca. 133.000 m³/jaar (≈ 365 m³/etmaal, ≈ 15 m³/uur), consistent tot op 7%. Vergunningtechnisch
precies wat je verwacht: een concentratiegrens als emissie-eis per monster, en de jaarvracht als
de som daarvan over het ontwerpdebiet van de gereguleerde stroom.

De factor 599 ontstaat volledig in `atlas_register._debiet_m3_per_uur()` + de ×8760 in
`lozingsmodel.vrachten_op_code()`: de 20 mg/l (een **steekmonstermaximum** op de
afvalwaterstroom) wordt vermenigvuldigd met **205.000 m³/etmaal**, en dat debiet is bij een
glasfabriek met een lozing van deze omvang vrijwel zeker overwegend **koelwater** — een andere
stroom dan waar de olie-, chloride- en sulfaateis op zit. Factor tussen 205.000 m³/d en de
impliciete 365 m³/d: **561**. Dat is de 599 (respectievelijk 561) van het dossier, bijna tot op
de eenheid.

**De uitkomst waar dit op uitdraait moest de alarmbel zijn geweest:** het dossier publiceert dat
O-I 1.496.500 kg minerale olie per jaar mag lozen. Vijftienhonderd ton olie per jaar uit één
glasfabriek — dat is geen grenswaarde die ooit in een watervergunning heeft gestaan, en bij
chloride is het nog scherper: 11.224 ton per jaar uit één inrichting, ca. 3% van de totale
chloridevracht van de Maas. Een plausibiliteitstoets op de afgeleide vracht (orde van grootte
tegen de riviervracht) zou dit in één regel hebben gevangen.

**Concreet te veranderen:** de zin *"Deze getallen kunnen niet alle twee hetzelfde jaar
beschrijven"* moet eruit. Zij kunnen dat wél, en zij doen het. Wat niet hetzelfde jaar beschrijft
is de combinatie van de 20 mg/l met **ons** debiet. En de zin *"maar dat staat nergens"* is
onwaar: het staat in `Bewerkingsmethode`.

### 1.2 Is het debietvoorschrift een piekcapaciteit? Ja — en de bron zegt het

Vergunningtechnisch is dit geen open vraag. Een debietvoorschrift in een watervergunning is
standaard een **maximum**: "het te lozen debiet bedraagt niet meer dan X m³/uur en niet meer dan
Y m³/etmaal", gedimensioneerd op de installatiecapaciteit plus marge. Het is nooit een
verwachtingswaarde, en het is zeker geen bedrijfsgemiddelde.

Dat hoeft in dit geval ook niet door een specialist bevestigd te worden, want het staat in de
data die dit lab al heeft: van de **58 debietrijen dragen 54 `Bewerkingsmethode = "Maximum
waarde"`**. Eén rij is een uitzondering die de regel bewijst: `DLB 2004/2307` heeft 3250
m³/jaar met `Maximum kalenderjaargemiddelde` — dáár mag je annualiseren, en alleen dáár.

**Concreet:** vraag V4's eerste helft is beantwoord door de bron en hoort niet meer in de
vragenset; wat overblijft is de tweede helft (zie §4.4).

### 1.3 Het minimum tussen soorten is juist als nalevingslogica, met twee voorbehouden

Dat gelijktijdige grenzen álle gehaald moeten worden en de strakste dus bindt, is correct. Een
houder die 2500 kg/jaar heeft en 20 mg/l, moet beide halen; de jaarlijkse ruimte is 2500 kg.
`min` over de emmers is daarmee de juiste operator voor de vraag "hoeveel mag hier per jaar".
Twee voorbehouden:

**(a) De asymmetrie wordt niet gelabeld.** Zodra het minimum de *concentratie-afgeleide* waarde
is, publiceert het lab een plafond dat **geen vergunningwaarde is** maar zijn eigen afleiding —
en het stelt de vergunning dan strenger voor dan zij is. Nagemeten op het echte register: van de
35 (kenmerk, stof)-paren met meer dan één soort eis kiest het minimum **4 keer** de
concentratiekant, waaronder **lood (0,3 tegen 0,4 kg/jaar) en zink (0,6 tegen 0,7)** bij
`DLB 2004/2307` — precies twee metalen die in de publicatie meedoen. Daar verdwijnt de eigen
kg/dag-eis van de vergunning achter een getal van ons.

*Fix:* `vrachten_op_code` geeft al `dimensie`; zet er een expliciete vlag bij
(`uit_vergunningwaarde: bool`) en laat de pagina bij `dimensie == "concentratie"` zeggen: *"dit
plafond is door ons afgeleid uit een concentratie-eis en een debietvoorschrift, de vergunning
noemt dit getal niet."*

**(b) Erger: bij `DLB 2004/2307` gooit het lab de beste getallen weg.** Die vergunning draagt
voor lood, zink, koper, chroom, nikkel en aluminium kg/dag-eisen met hoedanigheid **"t.o.v.
maatgevende afvoer"** — dat is een immissie-gestuurde eis, het meest betekenisvolle getal in de
hele tabel voor wie vergunde ruimte tegen een riviernorm wil leggen. `dataficeer()` zet
`toerekenbaar` uitsluitend op parameter + eenheid + waarde (regel ~311), dus die rijen gaan mee
als platte kg/dag en de voorwaardelijkheid t.o.v. de afvoer verdwijnt stilzwijgend. Een eis die
alleen bij maatgevende afvoer geldt, ×365 annualiseren is onjuist in beide richtingen.

### 1.4 De echte fout zit in de **periode**, niet in de dimensie

Dit is het scherpste punt van deze review na §1.1. `concentratie × maximumdebiet` is géén
onzinnige bewerking — het is exact de rekensom die een vergunningverlener zelf maakt om een
**dagvracht** te stellen. Bewijs uit het register: bij `DLB 2004/2307` komen de
concentratie-afgeleide waarde en de kg/dag-eis van de vergunning voor sulfaat en aluminium op
**precies hetzelfde getal** uit (87.600 resp. 58,4). De vergunningverlener deed onze som, en
noemde het resultaat een **dagmaximum**.

`lozingsmodel.vrachten_op_code()` zet de concentratiekandidaat in de emmer
`("concentratie", "monster")` en annualiseert met ×8760. Daarmee neemt het lab stilzwijgend aan
dat **365 etmalen per jaar op het maximumdebiet en de maximale concentratie** worden geloosd.
Dat is geen conservatieve bovengrens, dat is een onhaalbaar scenario: het veronderstelt dat de
houder elke dag van het jaar precies op zijn steekmonsterplafond zit.

*Fix (klein, groot effect):* laat de concentratiekandidaat in de emmer
`("concentratie", "dag")` landen met waarde `mg/l × m³/u × 24 × 1e-3` kg/etmaal, en **weiger
hem te annualiseren** zolang er geen jaarvolume is. Wie toch een jaargetal wil, moet een
bedrijfstijd invoeren en die moet op de pagina staan. Dit alleen haalt de 599× en de 561× weg
én maakt vraag V4 overbodig.

### 1.5 Er staat vaak een jaarvolume in de vergunning, en het lab gooit het weg

`_debiet_m3_per_uur()` rekent élke debieteenheid naar m³/uur en neemt dan het **maximum**. Een
eis in m³/**jaar** wordt dus door 8760 gedeeld en verliest het vervolgens van de uurpiek. Terwijl
die jaareis precies het getal is dat je nodig hebt. Nagemeten over het register — vijf
vergunningen dragen zowel een m³/jaar-eis als een kortere:

| kenmerk | wat het lab annualiseert | **vergund per jaar** | overschatting |
|---|---|---|---|
| LB1994/11341 | 1.825 m³/jr | **120 m³/jr** | **15,2×** |
| DLB2007/10829 | 2.920.000 | **750.000** | 3,9× |
| RWS-2017/30711 | 1.752.000 | **800.000** | 2,2× |
| DLB 2004/2307 | 5.840 | **3.250** | 1,8× |
| RWS/DNB-2012/5083 | 1.541.760 | **1.257.000** | 1,2× |

Zeven van de 63 vergunningen dragen een m³/jaar-eis. Daar is de benuttingsgraad van het
piekdebiet **een vergunningfeit**: 800.000 / 1.752.000 = 46%. Dat is relevant voor §9, zie §5.3.

*Fix:* scheid in `_debiet_m3_per_uur()` een `debiet_jaarvolume_m3` van een
`debiet_piek_m3_per_uur`, gebruik het jaarvolume voor élke annualisering, en meld in de post
welke van de twee is gebruikt.

### 1.6 Het maximum binnen één soort is defensibel maar verkeerd gelabeld

De code en §6 noemen het maximum "de bovengrens". Dat is het alleen als de meerdere waarden
*alternatieven* zijn. Zijn het eisen voor verschillende lozingspunten die gelijktijdig in gebruik
zijn, dan is de vergunde totaalvracht naar het waterlichaam de **som**, en onderschat het maximum.
Het dossier stelt dit terecht als vraag V5 — maar de docstring van `atlas_register` beweert het
antwoord al ("eisen voor verschillende bedrijfssituaties of lozingspunten, en daar is de ruimste
bindend"), zonder bewijs.

En dat bewijs is er niet te halen: ik heb per kenmerk de distincte
(`meetpunt_X_Coordinaat`, `meetpunt_Y_Coordinaat`) geteld — **1 van de 63 vergunningen heeft meer
dan één meetpunt** (`RWS-2016/27328`, vier). De Atlas platwalst lozingspunten dus. Daarmee is V5
niet uit de bron te beantwoorden en moet de code haar aanname **als aanname** labelen.

### 1.7 `Bewerkingsmethode` wordt in nul berekeningen gebruikt — dit is B1 opnieuw

Het veld is opgehaald en nergens toegepast (`grep` geeft alleen een "is het gevuld?"-check in
`vthagent/vragen.py` en wat prozatekst in `waterkwaliteitsuitleg.py`). Wat erin staat, geteld op
753 rijen:

| Bewerkingsmethode | n |
|---|---|
| Maximum waarde | 431 |
| Voortschrijdend rekenkundig gemiddelde | 115 |
| Jaarvracht | 67 |
| **Minimum waarde** | **49** |
| Dagvracht | 45 |
| Dagvracht voortschrijdend rekenkundig gemiddelde | 17 |
| Voortschrijdend gewogen gemiddelde | 14 |
| Maximum voortschrijdend rekenkundig jaargemiddelde | 7 |
| Niet van toepassing / leeg | 7 |
| Maximum kalenderjaargemiddelde | 1 |

Drie gevolgen, alle drie concreet:

**(a) 49 rijen zijn een ondergrens en worden als plafond gelezen.** Daarvan zijn er **6
`zuurstof` in milligram per liter** — een concentratie-dimensie, dus de pijplijn maakt er een
kandidaatvracht van. Op dit moment bijt dat niet, omdat `stoffenkeuze` zuurstof en temperatuur
afwijst, maar `waterkwaliteitsuitleg` rekent zuurstof wél mee in de 229 "zou te volgen zijn", en
CLAUDE.md noteert dat een handlijst met toestandsparameters "die ene rij niet waard" is. Die
afweging is achterhaald: de bron draagt de vlag zelf, en één regel —
`if r["bewerkingsmethode"] == "Minimum waarde": continue` — vangt alle 49.

**(b) `GRONDSLAGEN` legt een onjuist label op 159 rijen.** De tabel leidt de grondslag uitsluitend
uit `Bemonsteringswijze` af en zet alle 321 "Verzamelmonster gedurende 24 uur" op
*etmaalgemiddelde*. Maar die 321 splitsen in: 159 **Maximum waarde**, 66 voortschrijdend
rekenkundig gemiddelde, 44 Dagvracht, 21 Jaarvracht, 8 voortschrijdend gewogen gemiddelde, 7
Minimum waarde. Een 24-uursverzamelmonster met "Maximum waarde" is een **nooit te overschrijden
etmaalmaximum**, niet een gemiddelde — juridisch een ander voorschrift. Hetzelfde aan de
steekmonsterkant: 206 Maximum waarde (terecht "momentaan") naast 46 voortschrijdend gemiddelde
(niet momentaan). De docstring bij `GRONDSLAGEN` zegt letterlijk dat dit "het veld is dat bepaalt
wélke grenswaarde geldt wanneer een stof er meerdere heeft — zonder dit is optellen of
maximaliseren een gok". De grondslag is dus **het halve veld**, en het maximaliseren blijft een gok.

*Fix:* grondslag = (`Bemonsteringswijze`, `Bewerkingsmethode`) als paar, en gebruik dat paar als
emmersleutel in plaats van `(dimensie, periode)`. Dan vallen een steekmonstermaximum en een
jaarvracht per constructie in verschillende emmers, en komt de minimumregel pas aan bod waar hij
hoort.

**(c) Twee flow-afhankelijke bemonsteringen worden genegeerd:** `Steekmonster bij >130 m³/s
Maasdebiet` en `Steekmonster bij <130 m³/s Maasdebiet` (elk 1 rij). Een voorschrift dat alleen
bij een bepaalde Maasafvoer geldt, is niet vlak te annualiseren — net als de 33 rijen met
hoedanigheid "t.o.v. maatgevende afvoer".

### 1.8 De richting van de conservatisme is inconsistent

Het model maximaliseert het debiet (omhoog), maximaliseert binnen een emmer (omhoog), en
minimaliseert over de emmers (omlaag). Drie keuzes in twee richtingen, zonder dat ergens staat
wat het resultaat is: een bovengrens, een ondergrens of geen van beide. Voor een dossier dat
"bovengrens" als kernkwalificatie gebruikt, is dat de belangrijkste openstaande vraag over het
eigen model — en zij staat niet in §5 of §6.

### 1.9 Eén observatie die het dossier mist: 20 mg/l is geen maatwerk

Ik heb geteld hoe vaak de combinatie "minerale olie, 20 mg/l" voorkomt: in **22 van de 63
vergunningen**. Dat is de standaard-emissiegrenswaarde voor olie uit de algemene regels, als
boilerplate overgenomen. Vergunningtechnisch betekent dat: dit getal is nooit op de Maas
gedimensioneerd, het is een techniekvloer (BBT). Dezelfde vraag speelt bij elke recurrente
waarde in het register.

Dat raakt de kern van wat dit lab doet: **vergunde ruimte die uit BBT komt is niet commensurabel
met een gemeten rivierconcentratie.** Alleen immissie-gestuurde eisen (zoals de "t.o.v.
maatgevende afvoer"-rijen) zijn dat wel. Dit hoort als bevinding in §3 én als vraag in set V te
staan; nu staat het nergens.

---

## 2. Bevinding B3 / C1 — de hoedanigheid

### 2.1 Hoe een vergunningverlener dit leest: "Niet van toepassing" is het goede antwoord

B3 noemt dit "het scherpste gat in de keten" en stelt dat een gevuld veld dat de vraag niet
beantwoordt erger is dan een leeg veld. Dat is te streng. Vergunningtechnisch is dit geen gat:

* Een emissiegrenswaarde voor een metaal in een effluent geldt standaard op het **onverdeelde,
  gehomogeniseerde monster** — dus de totale gehalte, niet de filtraatfractie. Wordt filtratie
  bedoeld, dan staat dat expliciet in het voorschrift (en in de analysevoorschriften).
* Het register bevestigt dat door uitsluiting. Ik heb de hoedanigheden geteld: 672×"Niet van
  toepassing", 33×"t.o.v. maatgevende afvoer", 27+1×"uitgedrukt in Stikstof", 9×"uitgedrukt in
  Fosfor", 8×"uitgedrukt in Chloor", 1×"uitgedrukt in organochloor", **1×"na filtratie
  (opgeloste fractie)"**. En die ene rij is **`fosfor totaal`** — géén metaal. Er is in het hele
  Maasregister **geen enkel metaalvoorschrift op de opgeloste fractie.** Het register kán de
  uitzondering uitdrukken (het doet het één keer) en doet het bij metalen nooit. Dat is geen
  ontbrekend gegeven; dat is een eenduidige uitkomst.

**Concreet:** `HOEDANIGHEID_AANNAME` mag voor metalen van `zekerheid: "aangenomen"` naar
`"afgeleid"` met als herkomst: *"de bron drukt de opgeloste fractie expliciet uit waar zij bedoeld
is (1 rij, fosfor totaal); geen enkel metaalvoorschrift doet dat, dus een metaaleis betreft de
totale fractie."* B3's kop mag van "zegt niets" naar "zegt wat je verwacht, en het gevolg zit
elders".

### 2.2 Maar het lab controleert de hoedanigheid aan de verkeerde kant

Dit is de concrete fout die onder B3 verborgen zit. `HOEDANIGHEID_VERGELIJKBAAR` wordt op precies
één plek toegepast — `kmg/service.py:455` — en daar op de **meting**. De hoedanigheid van het
**voorschrift** wordt gedataficeerd, in de kandidaat meegegeven
(`"hoedanigheid": v["hoedanigheid"]["waarde"]`) en vervolgens in geen enkele beslissing gebruikt.
De commentaarregel die daar staat, *"Een vergunning begrenst de totale vracht van een stof"*, is
als blanco aanname in de code gezet terwijl het register 42 rijen draagt waarvoor zij niet geldt
(33 "t.o.v. maatgevende afvoer", 8 "uitgedrukt in Chloor", 1 "na filtratie").

*Fix:* dezelfde poort aan de vergunningkant. Rijen met een hoedanigheid buiten
`{NVT, N, P, leeg}` niet toerekenen, mét reden — en "uitgedrukt in Chloor" (AOX/vrij chloor,
8 rijen) toevoegen aan `HOEDANIGHEID_CODES` + `HOEDANIGHEID_VERGELIJKBAAR`, want dat is de héle
stof in een andere rekeneenheid, net als N en P.

### 2.3 De norm-op-opgelost is geen blokkade maar een bestaande rekenstap

C1 concludeert dat per metaal "de fractie mét een norm niet toe te rekenen is, en de fractie die
toe te rekenen is geen norm heeft", en het lab weigert daarop toe te rekenen. Dit is het punt waar
een vergunningverlener het dossier **tegenspreekt**.

Dit is dagelijks werk, en er is een voorgeschreven methode voor: de **ABM + immissietoets**. Daar
ga je van een effluentconcentratie (totaal) naar een toetsing op de opgeloste fractie via een
expliciete stap — achtergrondconcentratie, menging, en voor metalen een correctie naar de
opgeloste/biobeschikbare fractie (zwevendstofgehalte, partitie, en voor zink/koper/nikkel/lood een
biobeschikbaarheidscorrectie). Het dossier noemt die correctie wel bij zink (W5) maar presenteert
de fractiebreuk in C1 als een onoverbrugbare incommensurabiliteit. Dat is zij niet; zij is een
gereguleerde rekenstap die dit lab niet uitvoert. Dat is een eerlijker formulering en zij is ook
sterker: *"de brug bestaat en is voorgeschreven; wij leggen haar niet, en daarom weigeren wij."*

**En een waarschuwing bij maatregel 4 (§8).** A4 meet de verhouding opgelost/totaal in de
**rivier**. Die verhouding wordt gedragen door het zwevendstofgehalte en de chemie van de Maas.
Een effluent ná bezinking en filtratie heeft een volstrekt ander zwevendstofgehalte, en dus een
andere partitie — doorgaans een véél hogere opgeloste fractie. De riviergemeten 0,058 voor lood
mag dus **niet** worden gebruikt om een effluenttotaal naar een opgeloste vracht te verrekenen; dat
zou de vergunde opgeloste vracht met een factor 17 onderschatten. Maatregel 4 is bruikbaar om te
beslissen wáár het fractieverschil irrelevant is (uranium, boor, molybdeen), niet om de conversie
aan de vergunningkant te doen. Dat onderscheid staat nu niet in A4 en is een reëel risico zodra
maatregel 4 wordt uitgevoerd.

---

## 3. Bevinding B2 — 620 van 782 zonder einddatum

### 3.1 Vergunningtechnisch: een ontbrekende einddatum is de normaalsituatie

Een watervergunning voor een lozing wordt in beginsel **voor onbepaalde tijd** verleend. Zij geldt
tot zij wordt gewijzigd of ingetrokken; een looptijd staat er alleen bij specifieke gevallen
(proefnemingen, tijdelijke werken, een gefaseerde overgangstermijn). Dat 620 van 782 voorschriften
geen einddatum dragen is dus niet 79% ontbrekende informatie — het is 79% "geldt tot wederopzegging",
en dat is de juiste registratie. De keuze van `voorschrift_geldigheid.TELT_MEE` om `ONBEKEND` mee
te laten tellen is daarmee niet een noodgreep ("anders valt vier vijfde van het register weg") maar
**inhoudelijk correct**. Dat mag met meer zelfvertrouwen op de pagina.

### 3.2 Waar wél een einddatum staat, betekent zij meestal een aanscherping — en dat is een valkuil

De 162 gedateerde rijen zijn overwegend **gefaseerde aanscherpingen**: het Sitech-ampavoorbeeld
(120 → 85 → 10 µg/l) is het patroon, niet de uitzondering. Vergunningtechnisch gevolg: een
voorschrift dat op de peildatum "verlopen" is, is vaak niet *weggevallen* maar **vervangen** door
een strengere waarde die in het register staat of hoort te staan. `volledig_verlopen` behandelt dat
goed (vracht = onbekend, niet nul). Maar het gaat mis zodra het register de opvolger níet draagt:
dan leest "verlopen" als "geen eis", terwijl de werkelijkheid "een strengere eis die wij niet zien"
is. Dat verschil hoort als derde categorie in `voorschrift_geldigheid.REDEN`.

### 3.3 B2 adresseert het verkeerde risico

Het echte actualiteitsrisico in deze bron is niet de einddatum maar het **ontbreken van elke
wijzigings- of intrekkingsstatus**. Een watervergunning wordt ambtshalve gewijzigd (BBT-conclusies,
actualisatieplicht), gedeeltelijk ingetrokken, of vervangen door een revisievergunning — en de Atlas
heeft geen veld dat dat uitdrukt: geen `status`, geen `ingetrokken`, geen besluitketen, en de
`Zaaknummer`/`Besluitdatum` alleen van het oorspronkelijke besluit. Dat drie vergunningen (Solvay,
Johnson Matthey, een RWZI van WBL) **géén enkele geldende eis meer dragen** is daarvan het
duidelijkste symptoom: dat zijn vrijwel zeker inrichtingen die onder een nieuwere vergunning lozen
die de Atlas niet volgde. Dat is een eigen bevinding en zij staat niet in het dossier.

**Concreet:** B2 opsplitsen in B2 ("de einddatum ontbreekt meestal, en dat is juist") en een nieuwe
B10 ("het register draagt geen wijzigings- of intrekkingsstatus, en drie posten laten zien dat dat
bijt"). Vraag V1 herformuleren, zie §4.1.

---

## 4. De vragenset V in §7

Als geheel is de set goed opgezet (het "*Verandert:*"-veld maakt haar bruikbaar), maar vier van de
zes vragen zijn in de huidige vorm niet goed te beantwoorden — en twee vragen die dit dossier zou
moeten stellen staan er niet in.

### 4.1 V1 (einddatum) — aan de verkeerde persoon gesteld

De juridische helft kan ik beantwoorden (§3.1: onbepaalde tijd, dus "geldt tot wederopzegging"), en
daarmee is `onbekend ∈ TELT_MEE` beslist. De tweede helft — "of het een registratiekeuze is" — gaat
niet over vergunningverlening maar over de **vulling van de Atlas** door de Schone
Maaswaterketen-partners. Die vraag hoort naar de bronhouder, niet naar een vergunningverlener.

*Herformuleren naar:* "Wordt de Atlas gevuld uit het VTH-systeem van de bevoegde instantie, en
worden ambtshalve wijzigingen, gedeeltelijke intrekkingen en revisievergunningen doorgezet? Zo nee:
wat is de bedoelde levensduur van een registratie?" **Dit is de belangrijkste vraag die het dossier
nu niet stelt**, want zij bepaalt of de hele mag-laag een actueel of een historisch beeld is.

### 4.2 V2 (hoedanigheid metaal) — beantwoordbaar, en de bron antwoordt al mee

Antwoord: totaal, op het onverdeelde gehomogeniseerde monster (§2.1). Laat de vraag staan als
bevestiging, maar schrap de suggestie dat dit onbeslist is; zet erbij dat het register de
uitzondering één keer expliciet maakt (fosfor totaal, "na filtratie") en bij metalen nooit.

### 4.3 V3 (fractiebreuk bij het stellen van een eis) — goede vraag, te vaag gesteld

"Wordt er rekening gehouden met de fractiebreuk, en zo ja hoe" nodigt uit tot een algemeen
antwoord. Vraag wat je nodig hebt: *"Volgt de lozingseis uit een immissietoets, en zo ja: welk
zwevendstofgehalte, welke partitie- of opgelost-fractieaanname en welke biobeschikbaarheidscorrectie
zijn gebruikt om van een effluenttotaal naar de toetsing op de opgeloste fractie te komen?"* Dat is
beantwoordbaar uit de overwegingen van het besluit en het verandert of het lab de conversie zelf
mag maken.

### 4.4 V4 ("de belangrijkste vraag") — half al beantwoord, half onbeantwoordbaar

* Eerste helft (piek of gemiddelde): beantwoord door de bron, 54 van de 58 debietrijen dragen
  `Maximum waarde` (§1.2). Schrappen.
* Tweede helft (*"is er een vuistregel of een bedrijfstijd waarmee een concentratie-eis naar een
  jaarvracht te herleiden is"*): **deze vraag heeft geen antwoord, en een vergunningverlener die
  er een geeft, verzint een benuttingsgraad.** Er is geen vuistregel; er is per vergunning een
  ontwerpdebiet dat in de **overwegingen** van het besluit staat (de ABM/immissietoets), en er zijn
  de werkelijke debietmetingen uit de monitoringverplichting van de houder. Beide zijn documenten,
  geen vuistregel.

*Herformuleren naar drie beantwoordbare vragen:* (a) "Staat in de overwegingen van het besluit het
ontwerpdebiet waarop de jaarvracht is gebaseerd, en is dat opvraagbaar?" (b) "Als een vergunning
zowel een concentratie-eis als een jaarvracht voor dezelfde stof draagt, is de jaarvracht dan
afgeleid uit die concentratie en een ontwerpvolume?" (c) "Betreffen de concentratie-eis en het
debietvoorschrift dezelfde (deel)stroom, of kan het debietvoorschrift ook koelwater omvatten waar
de stofeis niet op zit?" — Vraag (b) kan het lab zelf al toetsen (§5.1) en vraag (c) is het echte
mechanisme achter de 599.

### 4.5 V5 (meerdere eisen naast elkaar) — juiste vraag, maar antwoord niet in de bron

De vraag is goed; wat ontbreekt is de constatering dat het antwoord **niet uit de Atlas te halen
is**: 1 van de 63 vergunningen heeft meer dan één voorschriftcoördinaat (§1.6). Zet dat erbij,
zodat de specialist weet dat "is dat uit het voorschrift zelf te zien" voor deze bron al met *nee*
is beantwoord, en dat de vraag dus over het **besluit** gaat en niet over het register.

### 4.6 V6 (indirecte lozing) — beantwoordbaar, maar vraagt naar het verkeerde

De indirecte lozing wordt geregeld bij de **milieubelastende activiteit** (bevoegd gezag gemeente of
provincie, uitvoering omgevingsdienst), met de algemene regels en de zorgplicht als basis. Wat het
dossier mist is de hefboom: de **waterbeheerder heeft een adviesrecht (met instemming) bij een
indirecte lozing die van belang is voor zijn watersysteem**. Dat is precies het spoor waarlangs deze
informatie bij een rijkswaterbeheerder terechtkomt, en het genereert documenten. Een landelijk
ruimtelijk bevraagbaar register bestaat niet, maar het DSO/Omgevingsloket draagt de besluiten en
e-MJV draagt vrachten van de grotere inrichtingen.

*Herformuleren naar:* "Langs welk spoor krijgt de rijkswaterbeheerder een indirecte lozing in beeld
— adviesrecht/instemming bij de MBA-vergunning, of alleen via de rwzi-exploitant — en zijn die
adviezen of de onderliggende vrachtgegevens per inrichting en stof opvraagbaar?"

### 4.7 Twee vragen die ontbreken

**V7 — BBT of immissie?** *"Is deze grenswaarde een standaard-emissiegrenswaarde uit de algemene
regels / BBT, of is zij op het ontvangende water gedimensioneerd? (20 mg/l minerale olie staat in 22
van de 63 vergunningen identiek.)"*
*Verandert:* of de vergunde ruimte van een stof überhaupt met een gemeten rivierconcentratie te
vergelijken is. Dit is de vraag die het hele toerekeningsbetoog schraagt, en zij staat er niet.

**V8 — netto of bruto?** *"Begrenzen de chloride-, sulfaat- en warmte-eisen de concentratie in het
geloosde water, of de toename ten opzichte van het ingenomen water?"*
*Verandert:* of de chloridetoerekening deugt. Een inrichting die 75 Mm³ Maaswater doorzet, loost het
chloride dat zij innam weer uit; dat als nieuwe belasting toerekenen is dubbeltellen. Chloride staat
in de dertien stoffen die het lab toerekent, dus dit is geen theoretisch punt.

Een derde kandidaat, lager in prioriteit: **de ZZS-route.** De `CROSSWALK_BEVINDING` in
`atlas_register.py` stelt dat "een register dat de ZZS niet kent, er ook niet op kan sturen". Dat is
te sterk: ZZS worden niet via een grenswaarde gestuurd maar via de **minimalisatieverplichting** en
de periodieke ZZS-rapportage/vermijdings- en reductieprogramma's. Dat PFOA geen grenswaarde heeft is
dus deels ontwerp en niet alleen verzuim — en dat zou een vergunningverlener tegenspreken zoals de
zin nu staat.

---

## 5. Wat het lab beweert te kunnen (§6)

### 5.1 De berekening die niet deugt zoals zij beschreven staat: berekening 6

De rekensom is uitvoerbaar, maar haar **signaaltekst** is een bewering over de vergunning die niet
waar is: *"De eisen van deze vergunning voor deze stof lopen een factor X uiteen."* Zij lopen niet
uiteen; onze afleidingen eruit lopen uiteen (§1.1). Zo gepubliceerd is dit een datakwaliteitsverwijt
aan een bronhouder op grond van een artefact van de analist — en dat is precies waar §0 van het
dossier zegt zich verre van te houden. Maatregel 5 in §8 ("interne consistentietoets van de
vergunning als signaal publiceren") moet **niet worden uitgevoerd** in deze vorm.

**Vervang haar door de berekening die er onder zit en die wél iets zegt: het impliciete
ontwerpvolume.** Per (vergunning, stof) met zowel een concentratie-eis als een jaarvracht:
`jaarvracht ÷ concentratie = het jaarvolume dat de vergunningverlener gebruikte`. Op het echte
register, vandaag:

| kenmerk | stoffen | impliciet volume (mediaan) | spreiding over de stoffen | debieteis geannualiseerd | factor |
|---|---|---|---|---|---|
| **DLB2007/12548** (O-I) | 4 | **133.333 m³/jr** | **1,07** | 74.825.000 | **561** |
| RWS-2015/27865 (Solvay) | 13 | 30.000 | 8,9 | 1.314.000 | 44 |
| RWS-2015/10061 (J. Matthey) | 1 | 66.667 | – | 700.800 | 10,5 |
| RWS-2015/19557 (Tata) | 7 | 250.000 | 66,7 | geen debieteis | – |
| 2019-Z4532 (Sitech) | 2 | 8.670.274 | 2,7 | 51.105.840 | 5,9 |

Dit levert drie dingen die berekening 6 niet levert: (1) een **vergunde jaarvracht voor elke
concentratie-eis van die vergunning**, afgeleid uit de vergunning zelf in plaats van uit ons
maximumdebiet; (2) een **interne-consistentiemaat die wél over de vergunning gaat** — de spreiding
van het impliciete volume over de stoffen (1,07 bij O-I = consistent; 66,7 bij Tata = daar is iets
aan de hand); en (3) het bewijs dat het debietvoorschrift een andere stroom dekt. Nauwkeurigheid:
exact waar beide eistypen voorkomen, en vandaag bij 5 van de 63 vergunningen bruikbaar — klein, maar
het zijn precies de vijf die de publicatie domineren.

### 5.2 Berekening 4 is niet de berekening met de grootste winst

§6 noemt berekening 4 (fractieonderscheid) "de berekening met de grootste directe winst". Dat is zij
niet, om twee redenen: zij lost een *weigering om toe te rekenen* op die conservatief is en niemand
misleidt, terwijl §1.1/§1.4 een factor 599 aan **overschatting** laten staan die wél wordt
gepubliceerd. En zij is niet zonder externe vraag uitvoerbaar in de richting die het lab wil (§2.3:
een riviergemeten fractie mag niet op een effluent worden toegepast). De bouwvolgorde hoort te zijn:
periode-correctie (§1.4) → jaarvolume uit de vergunning (§1.5 en §5.1) → `Bewerkingsmethode`
(§1.7) → fractie (berekening 4).

### 5.3 Een berekening die ontbreekt: de benuttingsgraad is deels wél te meten

§6 en §9 stellen beide dat de benuttingsgraad onbekend is en dat die verzinnen "het hele betoog zou
ondermijnen". Dat eerste is te absoluut, op twee punten die het lab zelf al in huis heeft:

* **Uit de vergunning:** waar een m³/jaar-eis naast een piekdebiet staat, is de benutting van het
  piekdebiet een vergunningfeit (§1.5: 46% bij RWS-2017/30711). 7 van de 63 vergunningen.
* **Uit E-PRTR:** de bronnentabel noemt 96 meldingen, 30 inrichtingen, 20 stoffen, en `/herkomst`
  koppelt al 11 van die 20 aan een Aquo-code. Gemelde werkelijke vracht ÷ vergunde vracht per
  (inrichting, stof) **is** een gemeten benuttingsgraad, op de overlap. Dat §9 zegt dat dit zonder
  e-MJV niet kan, terwijl §bronnen E-PRTR als API-ontsloten bron noemt, is een interne
  tegenspraak in het dossier.

Dit is bovendien de enige berekening die de dominante onzekerheidsterm in E2 (de benutting, die "de
hele band naar beneden drukt") van een aanname in een meting verandert — ook al is het maar voor een
handvol stoffen.

### 5.4 Een tweede ontbrekende berekening: de toets de andere kant op

Het lab rekent achterwaarts (meting → welk deel is vergund). Het wettelijke instrument rekent
**voorwaarts**: effluentconcentratie + lozingsdebiet + achtergrondconcentratie + rivierafvoer →
concentratietoename na menging → toetsen aan de norm. Het lab heeft alle vier de ingangen
(`service.DEBIET_M3_S`, de achtergrondconcentraties in `waterprofiel`, de normen, de vergunde
concentraties). Een vereenvoudigde immissietoets per vergunning geeft een uitspraak die een
vergunningverlener meteen herkent en die veel robuuster is dan een toerekening: *"past de som van de
vergunde ruimte op dit waterlichaam binnen de norm?"* Dat is precies de optelsom waarvan de
Algemene Rekenkamer vaststelt dat zij niet gemaakt kan worden, en zij is hier voor één stroomgebied
wél te maken.

### 5.5 Kleinere opmerkingen bij §6

* **Berekening 2** is statistisch in orde, maar hij zet een interval om een **mediaan van 13
  steekmonsters** terwijl de vergelijkingsgrootheid een **jaarvracht** is. W3 stelt die vraag goed;
  §6 zou bij berekening 2 moeten noteren dat het interval de steekproefonzekerheid van de mediaan
  dekt en niet het verschil tussen een mediaan en een vrachtgewogen jaargemiddelde. Dat tweede is
  bij de Maas (concentratie ~ 1/afvoer) systematisch en niet toevallig.
* **Berekening 5** gebruikt "de hoogste gecensureerde waarde per reeks" als rapportagegrens; bij
  wisselende grenzen binnen een jaar is dat de ruimste, dus de toets is conservatief. Staat er niet
  bij; hoort erbij.
* **Berekening 3** is netjes.

---

## 6. Overige punten, kort

* **§1 ketenplaatje.** "55 stoffen" in de vergunningkolom is het aantal parameters, niet het aantal
  *stoffen*: het register telt 67 distincte parameternamen inclusief Debiet, Zuurgraad, Warmte en
  somparameters. Een vergunningverlener leest "55 stoffen" als 55 stoffen. Noem het "parameters,
  waarvan X stoffen".
* **B8 is juist.** Ik heb de documentlink van O-I nagetrokken: HTTP 404, en `riwa-maas.org/` geeft
  301. Bevestigd.
* **B5, B6, B7, B9 houden stand** vergunningtechnisch; bij B9 zou ik alleen toevoegen dat de vijf
  grootheden bij een rwzi (BZV, CZV, zwevende stof, P-totaal, N-totaal) exact de grootheden zijn
  waarop een rwzi-effluent op grond van de algemene regels wordt begrensd — dus ook daar is het
  geen registratiegebrek maar het regime. Het gat zit in de indirecte lozer die op de rwzi loost,
  en dat zegt B9 goed.
* **E3** zou moeten melden dat er naast retentie en afbraak nog een vergeten term is: een deel van
  de vergunde vracht is **doorvoer** van stoffen die de inrichting met het ingenomen water
  binnenhaalde (§4.7, V8). Voor chloride en sulfaat is dat de dominante term.
* **§8 maatregel 5 niet uitvoeren** in de huidige vorm (§5.1). Maatregel 3 (de decimaal weghalen)
  onderschrijf ik volledig — maar doe eerst de periode-correctie, want anders wordt een onjuist
  getal onscherper gepubliceerd in plaats van gecorrigeerd.

---

## 7. Samengevat: wat ik morgen zou veranderen

| # | wijziging | plek | effect |
|---|---|---|---|
| 1 | Concentratiekandidaat naar emmer `("concentratie","dag")` en **niet** annualiseren zonder jaarvolume | `lozingsmodel.vrachten_op_code`, `atlas_register._post` | haalt de 599×/561× weg; raakt elk gepubliceerd percentage |
| 2 | `debiet_jaarvolume_m3` scheiden van het piekdebiet en voor annualisering gebruiken | `atlas_register._debiet_m3_per_uur` | tot 15,2× overschatting weg bij 5 vergunningen |
| 3 | `Bewerkingsmethode` in de emmersleutel; `Minimum waarde` uitsluiten | `lozingsmodel.GRONDSLAGEN`, `dataficeer`, `vrachten_op_code` | 49 ondergrenzen als plafond weg; 159 onjuiste grondslaglabels weg |
| 4 | Hoedanigheidspoort óók aan de vergunningkant; "uitgedrukt in Chloor" mappen | `kmg/service.py:455`, `lozingsmodel` | 42 rijen correct behandeld, waaronder 33 flow-voorwaardelijke |
| 5 | Flag `uit_vergunningwaarde` bij een concentratie-afgeleid plafond | `vrachten_op_code` + pagina | 4 paren waaronder lood en zink niet langer strenger voorgesteld dan vergund |
| 6 | Berekening 6 vervangen door het impliciete ontwerpvolume | nieuw, §6 | geeft 5 vergunningen een vergunde jaarvracht uit de vergunning zelf |
| 7 | B4 herschrijven; B3 afzwakken; B2 splitsen met een nieuwe B10 (geen intrekkingsstatus) | dossier §3 | haalt drie onjuiste beweringen weg |
| 8 | V1, V4, V5, V6 herformuleren; V7 (BBT of immissie) en V8 (netto of bruto) toevoegen | dossier §7 | maakt de set beantwoordbaar |

**Eindoordeel.** Het dossier is op laag A, C, D en E grondig en naar mijn beste inschatting juist,
en de zelfkritiek erin is ongebruikelijk eerlijk. Laag B is dat niet: B4 is onjuist, B3 is
overdreven, B2 kijkt naar het verkeerde risico, en §6 berekening 6 publiceert een verwijt op grond
van een eigen artefact. De oorzaak is in alle vier de gevallen dezelfde en het dossier benoemt haar
zelf in B1: er wordt met de eigen querystring over de bron geconcludeerd in plaats van met de
velddefinitie ernaast. B1 is opgeschreven als een afgesloten les; zij is dat niet.
