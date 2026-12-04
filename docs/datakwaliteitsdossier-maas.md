# Datakwaliteitsdossier — de keten vergunning · norm · meting in het Maasstroomgebied

**Versie 1, 4 december 2026.** Opgesteld voor review door specialisten vergunningverlening,
toezicht, datakwaliteit en wetenschap.

---

## 0. Waarvoor dit dossier dient, en hoe het te lezen

Dit lab legt vier lagen over één stroomgebied: **kan** (de norm), **mag** (de vergunning),
**gebeurt** (de meting) en **gemeld** (wat bedrijven zelf rapporteren). De lagen bestaan, de
bronnen zijn openbaar, en de keten draait. De vraag van dit dossier is niet of het werkt maar
**hoe hard de uitkomst is** — en waar zij zachter is dan zij eruitziet.

Elke bevinding hieronder draagt vier dingen:

| | |
|---|---|
| **Meting** | het getal, met hoe het gemeten is. Geen enkele bevinding is een vermoeden. |
| **Gevolg** | wat er misgaat als je het niet weet. |
| **Zelf te doen** | de berekening die dit lab zonder enige externe vraag kan uitvoeren, met de nauwkeurigheid die zij levert. |
| **Te vragen** | wat een specialist moet beantwoorden, als concrete vraag. |

**Wat niet in dit dossier staat.** Verwijten. Elk van deze problemen heeft een begrijpelijke
oorzaak — een vergunning uit 2007 is niet geschreven voor een API, en een meetnet dat op de KRW
is ontworpen hoeft geen vergunningen te kunnen toetsen. Het dossier beschrijft wat de data
kunnen dragen, niet wie iets verkeerd deed.

**Twee eerlijkheidsregels die dit lab op zichzelf toepast.** De scherpste bevindingen hieronder
(A1, B1, E1) zijn fouten van dít lab, niet van de bronnen. En waar een getal een labkeuze is in
plaats van een brongegeven, staat dat erbij — want in dit dossier is juist dat het onderwerp.

### De bronnen

| bron | wat | ontsluiting |
|---|---|---|
| Atlas voor een Schone Maas | 69 vergunningen, 782 voorschriften | live ArcGIS FeatureServer, publiek, géén expliciete licentie |
| Waterkwaliteitsportaal (IHW) | 384.259 meetwaarden 2025, RWS-meetnet | handmatige download; **geen machine-ingang voor waarden** |
| KRW-toetsresultaten | 6143 normrijen, 47 meetpunten, 118 stoffen | download |
| KRW-doelen 2025 | 741 waterlichamen, 12 maatlatelementen | download |
| Aquo-domeintabel Parameter | 5630 geldige, 1479 vervallen codes | CSV van aquo.nl |
| E-PRTR | 96 meldingen, 30 inrichtingen, 20 stoffen (2019) | API |

---

## 1. De keten, en waar zij breekt

```
  KAN          MAG              GEBEURT            GEMELD
  norm/doel    vergunning       meting             e-MJV/E-PRTR
  118 stoffen  55 stoffen       105 stoffen        20 stoffen
      │            │                 │                 │
      │        ┌───┴───┐             │                 │
      │        │ 36%   │ valt buiten de toerekening (D2)
      │        └───┬───┘             │                 │
      └────────────┴────── 13 stoffen waar alle drie samenkomen ──┘
                                     │
                          en van die 13 rust het oordeel
                          op 13 metingen per jaar (A2)
```

Drie getallen die samen de hele spanning vatten:

* **105** stoffen kan dit lab naast een norm of doel én een meting leggen;
* **13** daarvan worden door een vergunning in dit register werkelijk begrensd;
* **44 van 69** vergunningen doet mee aan de toerekening.

---

## 2. Bevindingen — laag A: de meetdata

### A1 · De helft van de gepubliceerde "gemeten" waarden is een rapportagegrens

**Meting.** Over alle 8666 reeksen in de verdichte set: bij **4621 (53,3%)** is de mediaan zelf
een gecensureerde waarde (`Limietsymbool = '<'`), en **3461 (39,9%)** reeksen liggen vólledig
onder de rapportagegrens — geen enkele meting boven de detectiegrens. Op de negen Maas-punten
die op de kaart staan: **577 van 1105 stofrijen (52,2%)**.

De verdeling is niet toevallig. De **13 stoffen die een vergunning begrenst** zitten vrijwel
alle boven de grens (zink, koper, nikkel, vanadium, molybdeen, arseen, chloride: 0% gecensureerde
medianen), met drie uitzonderingen: **lood 21,6%**, **kwik 10,0%**, **chroom 8,6%**. De
censurering zit bijna volledig bij de 91 stoffen die géén vergunning noemt — bestrijdingsmiddelen,
PAK's, vluchtige organische stoffen. Voor 12 stoffen is élke reeks op élk punt een
rapportagegrens (o.a. methylazinfos, alachloor, aclonifen, DEHP).

**Gevolg.** Dit lab zette tot vandaag "Wat is gemeten? 0,003 µg/l" op de pagina voor stoffen die
nooit zijn aangetroffen. Dat is geen concentratie in de rivier maar een eigenschap van het
laboratorium, en als beleidsinformatie is het omgekeerd: hoe schoner het water, hoe hoger het
getal lijkt zodra een lab een ruimere grens hanteert. **Dit is een fout van dit lab**, binnengekomen
met de verbreding van 3 naar 105 stoffen op 4 december 2026; met drie stoffen bestond zij niet.

**Zelf te doen.** De censurering staat per meting in de bron (`Limietsymbool`) en is dus exact
vast te stellen, niet te schatten. Drie dingen volgen eruit:
1. een reeks met een gecensureerde mediaan krijgt geen getal maar het label *"niet aangetroffen
   boven de rapportagegrens (x van n metingen)"*;
2. voor reeksen met gedeeltelijke censurering is een zuivere schatter beschikbaar —
   **Kaplan-Meier** of **regression-on-order-statistics** — die de informatie uit de
   niet-gecensureerde waarden gebruikt zonder de grens als getal te behandelen;
3. de rapportagegrens zelf is een publiceerbaar gegeven: hij zegt wat het meetnet kán zien.

**Te vragen.** Zie §7, vragenset **D** (datakwaliteit) 1–3 en **W** (wetenschap) 1.

### A2 · De gepubliceerde mediaan rust op 13 metingen, en dat staat nergens

**Meting.** Verdeling van het aantal metingen per reeks: **n = 13 voor 4159 reeksen**, n = 12 voor
2077, n = 4 voor 451. Alleen enkele punten (Eijsden) hebben n = 52, dus wekelijks; de rest is
maandelijks.

Het exacte, verdelingsvrije 95%-betrouwbaarheidsinterval op een mediaan (via ordestatistieken,
binomiaal — geen normaliteitsaanname) is daarmee breed. Relatieve breedte (interval gedeeld door
de mediaan): **mediaan 0,17, p75 0,61**, en bij **985 reeksen (12,7%) is het interval breder dan
de mediaan zelf**. Concrete gevallen bij Belfeld boven (n = 13):

| stof | n | mediaan | 95% CI | breedte/mediaan |
|---|---|---|---|---|
| koper | 13 | 1,98 µg/l | [1,82 – 2,20] | 0,19 |
| zink | 13 | 12,3 µg/l | [7,65 – 16,5] | 0,72 |
| lood | 13 | 1,22 µg/l | [0,618 – 1,83] | 0,99 |
| cadmium | 13 | 0,0506 µg/l | [0,0406 – 0,105] | 1,27 |
| chroom | 13 | 0,427 µg/l | [0,284 – 1,04] | 1,77 |
| kwik | 6 | 0,00307 µg/l | [0,0015 – 0,0128] | 3,69 |

**Gevolg.** Elk oordeel "voldoet / voldoet niet" en elk toegerekend percentage erft deze
onzekerheid, en geen enkele pagina noemt haar. Bij kwik spant het interval een factor vier.

**Zelf te doen.** Het interval is exact berekenbaar uit de reeks, zonder enige aanname, en kan
naast elk getal staan. Dat is geen verfraaiing: het is het verschil tussen een getal en een
bevinding. Zie §6, berekening **2**.

**Te vragen.** Vragenset **W** 2–3, **T** (toezicht) 4.

### A3 · Opgelost groter dan totaal — 111 keer, en dat kan fysisch niet

**Meting.** De opgeloste fractie van een metaal is per definitie een deel van het totaal. Over
**1494 paren** (`nf` naast `NVT` op hetzelfde punt) is de opgeloste mediaan **111 keer (7,4%)
hoger dan de totaalmediaan**; bij 110 daarvan is géén van de twee een rapportagegrens, dus het is
geen artefact van detectiegrenzen.

Twee soorten geval, en ze vragen een ander antwoord. Bij kleine reeksen (n = 2 tegen n = 4, bij
kustpunten) loopt het op tot factor 1,75 — ruis. Bij volle reeksen (n = 13 tegen n = 13) gaat het
om factor **1,06–1,12** en dan systematisch bij dezelfde stoffen: boor, uranium, molybdeen,
antimoon.

**Gevolg.** Een interne consistentietoets die faalt, betekent dat de twee reeksen niet op dezelfde
monsters rusten, of dat het verschil onder de analytische onzekerheid ligt. Het eerste is een
datakwaliteitsprobleem, het tweede een meetkundig gegeven — en de bron maakt geen verschil.

**Zelf te doen.** Deze toets vraagt géén externe bron: zij is af te leiden uit de data zelf en
levert een signaal met een herleidbare grondslag. Zie §6, berekening **3**.

**Te vragen.** Vragenset **D** 4, **W** 4.

### A4 · Voor negen van de negentien metalen is het fractieonderscheid niet meetbaar

**Meting.** Dit lab weigert toe te rekenen zodra de meting een fractie is en de vergunning de
totale vracht begrenst. Maar hoe groot is dat verschil? Per stof de mediane verhouding
opgelost/totaal over alle meetpunten (alleen paren waarin géén van de twee een rapportagegrens
is, n ≥ 6 aan beide kanten):

| fractie beslissend | nf/NVT | | niet van 1 te onderscheiden | nf/NVT |
|---|---|---|---|---|
| lood | 0,058 | | nikkel | 0,807 |
| kwik | 0,096 | | arseen | 0,812 |
| beryllium | 0,152 | | thallium | 0,822 |
| chroom | 0,257 | | seleen | 0,899 |
| **zink** | **0,430** | | barium | 0,934 |
| zilver | 0,512 | | antimoon | 0,953 |
| kobalt | 0,516 | | molybdeen | 0,986 |
| vanadium | 0,618 | | boor | 0,992 |
| cadmium | 0,623 | | uranium | 1,010 |
| koper | 0,790 | | | |

De ordening is geochemisch volkomen coherent: lood en kwik binden aan deeltjes, molybdeen, boor
en uranium zijn opgeloste oxyanionen. Dat de uitkomst de chemie reproduceert zonder dat die ergens
is ingevoerd, is het sterkste argument dat deze analyse klopt.

De grens op 0,8 is een keuze van dit lab: twee onafhankelijke ICP-MS-bepalingen dragen samen
ruwweg 20% onzekerheid, dus een verhouding tussen 0,8 en 1,2 is niet van 1 te onderscheiden.
**Die 20% is een aanname en geen gemeten grootheid** — zie vragenset **D** 5.

**Gevolg.** Voor negen stoffen is de weigering om toe te rekenen over-voorzichtig: de twee
fracties vallen empirisch samen. Voor tien is zij beslissend, bij lood met een factor **17**. Nu
behandelt het lab alle negentien gelijk, en dat kost dekking waar het niet nodig is en geeft
valse zekerheid waar het wél nodig is — bij lood.

**Zelf te doen.** Zie §6, berekening **4**. Dit is de berekening met de grootste directe winst.

**Te vragen.** Vragenset **W** 4–5, **V** (vergunning) 3.

### A5 · Bij 38 combinaties ligt de rapportagegrens boven de norm

**Meting.** Over 2376 (stof, meetpunt)-paren met én een rapportagegrens én een
jaargemiddelde-norm ligt de grens **38 keer (1,6%) boven de norm**. Benzo(a)antraceen op vijf
punten: rapportagegrens 0,003 µg/l tegen een norm van 0,00064 µg/l — **factor 4,7**. Op
Stevensweert, een Maas-punt, geldt dit voor vijf stoffen; op Haringvlietsluis voor heptenofos.

**Gevolg.** Voor die combinaties kan geen enkele meting ooit aantonen dat de norm gehaald wordt.
Elke waarde is "< grens" en die grens ligt boven de norm. Dat is geen meetfout maar een
ontwerpeigenschap van het meetnet, en zij maakt de toetsing voor die stof op die plek
onbeslisbaar — in beide richtingen.

**Zelf te doen.** Volledig berekenbaar uit de gecensureerde waarden tegen het normbestand. Zie
§6, berekening **5**.

**Te vragen.** Vragenset **D** 6, **T** 5.

### A6 · Geen machine-ingang, dus elke meting is een momentopname

**Meting.** De Digitale Delta API van RWS geeft **401 op elk data-eindpunt**. De downloadmodule
van het Waterkwaliteitsportaal heeft wél een ongedocumenteerde open JSON-API (29 onderwerpen),
maar die levert bestanden en geen reeksen. De WKP-module die dit zou oplossen is aangekondigd voor
begin 2027.

**Gevolg.** De hele meetlaag is een handmatig opgehaald bestand met één peildatum. Een signaal uit
dit lab kan per definitie niet actueel zijn, en de vraag "is dit vandaag nog zo" is niet te
beantwoorden.

**Te vragen.** Vragenset **D** 7.

### A7 · Velden die leeg zijn waar je ze verwacht

**Meting.** `MonsterCompartimentCode` is bij chemische metingen leeg (filteren op `OW` geeft nul
stikstof- en zinkmetingen). `Monsterophaaldatum` is leeg; de datum staat in `Begindatum`.
`KwaliteitsoordeelCode = '99'` ("Hiaat waarde") draagt de sentinel `999999999999` in 3000 van de
384.259 rijen. Alle drie zijn te omzeilen zodra je ze kent, en alle drie kosten een dag als je ze
niet kent.

**Gevolg.** Een nieuwkomer die deze bron netjes gebruikt, krijgt stil een leeg of onzinnig
resultaat. Dit is het type fout dat niet luid faalt.

### A8 · Namespacebreuk tussen meting en toetsing

**Meting.** RWS publiceert meetwaarden onder `NL80_…` en toetsresultaten onder `NL91`/`NL94`.
Eijsden heet in de meetwaarden `NL80_EIJSDPTN` en in de monitoringlocaties `NL91_EIJSDPTN`. Drie
van de negen Maas-punten (Heel, Brakel, Stad aan 't Haringvliet) hebben in het normbestand géén
enkele rij — dus voor die punten is geen chemisch oordeel mogelijk, ongeacht de stof.

---

## 3. Bevindingen — laag B: de vergunningen

### B1 · Wij vroegen negen van de 33 kolommen op

**Meting.** `FeatureServer/2` heeft **33 kolommen**; de connector van dit lab vroeg er **negen**
op. Onder de niet-opgevraagde zaten `Hoedanigheid` (gevuld in 780 van 782 rijen),
`Begin_datum_geldig` (771), `Eind_datum_geldig` (162) en `Bewerkingsmethode` (778) — precies de
gegevens waarvan dit lab op **vijf** publieke plekken schreef dat de bron ze niet kent.

**Gevolg.** Een tekort van onze eigen vraag stond een jaar lang gepubliceerd als een tekort van
het stelsel. Daaruit volgde ook dat **116 verlopen voorschriften meetelden** in de vergunde vracht,
en dat bij een stof met een aanscherping in de tijd het maximum werd genomen — bij Sitech ampa de
oudste én ruimste waarde, een factor twaalf te hoog.

**De les is algemener dan deze bron.** "De bron kent het niet" is een bewering over de bron en
hoort dus net zo hard tegen de bron getoetst te worden als een getal — met de velddefinitie
ernaast, niet met de eigen querystring.

### B2 · Veldvulling: alles goed gevuld, behalve de einddatum

**Meting.** Over 782 ruwe voorschriften:

| veld | gevuld |
|---|---|
| `rd` (coördinaat) | 100,0% |
| `parameter` · `eenheid` · `bemonstering` · `hoedanigheid` | 99,6–99,9% |
| `bewerkingsmethode` | 99,5% |
| `geldig_van` | 98,6% |
| `zaaknummer` | 96,3% |
| `url` | 95,1% |
| **`geldig_tot`** | **20,7%** |

**Gevolg.** 620 van de 782 voorschriften dragen geen einddatum. "Geldt nog" is daar een aanname en
geen vaststelling, en zij werkt door in elke som over het register. Dit lab markeert die status
expliciet als `onbekend` naast `geldig`/`verlopen`/`nog_niet` — maar de aanname blijft.

**Te vragen.** Vragenset **V** 1.

### B3 · De hoedanigheid is gevuld en zegt niets

**Meting.** `Hoedanigheid` is gevuld in 780 van 782 rijen, maar bij zink staat er **32 van de 35
keer** "Niet van toepassing". Geen enkele parameternaam in het register zegt totaal of opgelost.

**Gevolg.** Dit is het scherpste gat in de keten, want het is de schakel waarop de vergelijking
met de norm rust (zie C2). Een gevuld veld dat de vraag niet beantwoordt is erger dan een leeg
veld: het haalt de controle "is dit veld gevuld" wél.

**Te vragen.** Vragenset **V** 2–3.

### B4 · Een vergunning kan intern een factor 599 uiteenlopen

**Meting.** 18 (vergunning, stof)-paren noemen méér dan één soort eis voor dezelfde stof. De
verhouding tussen de ruimste en de strakste eis, omgerekend naar kg/jaar:

| vergunning | stof | eisen | factor |
|---|---|---|---|
| O-I Manufacturing | minerale olie | 20 mg/l bij 8542 m³/u = 1.496.500 kg/jr · **2500 kg/jr** | **599×** |
| O-I Manufacturing | chloride, sulfaat | 150 mg/l = 11.223.750 kg/jr · **20.000 kg/jr** | **561×** |
| Sitech Services | kwik | 0,7 µg/l bij 5834 m³/u = 35,8 kg/jr · **3,3 kg/jr** | **10,8×** |
| PQ Silicas | zink | 3 kg/dag = 1095 kg/jr · **250 kg/jr** | 4,4× |
| Sitech Services | vanadium | 59,4 µg/l = 3036 · 45 kg/week = 2340 · **750 kg/jr** | 4,0× |

Mediaan over alle 18 paren: 1,3×; vier paren boven 10×.

**Gevolg.** Deze getallen kunnen niet alle twee hetzelfde jaar beschrijven. De meest waarschijnlijke
verklaring is dat het debietvoorschrift een **piekcapaciteit** is en de jaarvracht een
bedrijfsgemiddelde — maar dat staat nergens, en wie de concentratie met het debiet vermenigvuldigt
krijgt een getal dat de vergunning zelf tegenspreekt. **Dit lab deed dat tot 4 december 2026** en
publiceerde daardoor 58,8% waar 26,3% hoort.

De **verhouding zelf is een signaal**: hoe verder de eisen van één vergunning uiteenlopen, hoe
minder de losse getallen betekenen.

**Te vragen.** Vragenset **V** 4–5 — dit is de belangrijkste vraag van dit dossier aan een
vergunningverlener.

### B5 · De sleutel is een paar, niet een veld

**Meting.** 69 posten, **61** distincte locatiecodes, **64** distincte kenmerken, **69** distincte
paren `(locatiecode, kenmerk)`. Acht locatiecodes dekken twee verschillende vergunningen op
dezelfde locatie (Tata Steel: `RWS-2015/19557` met 118 rijen én `RWS/DNB-2012/5083` met 12). Zes
posten dragen géén kenmerk, waaronder vier rioolwaterzuiveringen.

**Gevolg.** Sleutelen op locatiecode maakte acht vergunningen onbereikbaar. Het paar is wél een
sleutel — maar dat is een eigenschap van deze momentopname en geen garantie van de bron.

### B6 · 132 van de 782 rijen zijn letterlijke duplicaten

**Meting.** 17% van de voorschriften is een identieke herhaling (zelfde parameter, waarde,
eenheid). Ontdubbelen mét het bemonsteringsregime in de sleutel geeft 650 rijen, zonder 621 —
en **beide getallen zijn juist**, want twee eisen voor dezelfde stof met een ander regime zijn voor
toezicht twee eisen en voor een vracht één.

### B7 · Parameters zonder sleutel

**Meting.** 74 geldige voorschriften dragen geen geldige Aquo-code. De grootste:
**`Zwevende stof`** is met **83 voorschriften de meest voorkomende parameter in het hele register**
en haar Aquo-code `ZS` is **vervallen**, zonder opvolger in het veld `Vervangen door`.

**Gevolg.** Een norm zonder geldige code is niet machinaal te toetsen. Dit is geen labkeuze maar
een gat in de standaard.

**Te vragen.** Vragenset **D** 8.

### B8 · Wat de bron niet heeft

Geen bevoegd-gezag-veld (afleidbaar uit de kenmerkreeks: `RWS-`, `DLB`, `DNB`, `NB`, `LB`, `HID`
zijn alle van Rijkswaterstaat). Geen CAS-nummer. Geen waterlichaam. Geen relatie tot andere
vergunningen. En **61 unieke documentlinks die alle 61 een HTTP 404 geven** — de pdf's stonden op
`riwa-maas.org/wp-content/uploads/2021/03/…` en die site is herbouwd.

### B9 · De indirecte lozing bestaat in geen enkel register

**Meting.** De zeven zuiveringen in het register dragen samen 30 voorschriften die precies **vijf**
grootheden begrenzen: BZV-ATU, CZV, zwevende stof, fosfor totaal, stikstof totaal. Geen metaal,
geen PFAS, geen ZZS.

**Gevolg.** Wie op het riool loost, staat niet in dit register. Een leeg veld is daar geen
toestemming maar een ontbrekend getal — en het is de route waarlangs een provincie via de
milieubelastende activiteit bevoegd is, precies de knip die dit dossier nergens kan dichten.

**Te vragen.** Vragenset **V** 6, **T** 6.

---

## 4. Bevindingen — laag C: normen en doelen

### C1 · Alle twaalf metaalnormen gelden op de opgeloste fractie

**Meting.** Van de twaalf metalen met een chemische KRW-norm in deze bron staat de norm **zonder
uitzondering** op hoedanigheid `nf`. Een vergunning begrenst de **totale** vracht (B3).

**Gevolg.** Per metaal is de fractie mét een norm niet toe te rekenen, en heeft de fractie die toe
te rekenen is geen norm. Bij zink stond dat als losse observatie op de kaart; het is een
eigenschap van de hele stofgroep. Daardoor vallen 206 van de 1105 stofrijen weg als
"niet te vergelijken" en staan er 95 rijen met *"wél een norm — andere fractie"*.

Bevinding A4 verzacht dit: voor negen stoffen vallen de fracties empirisch samen.

### C2 · Een doel is geen grenswaarde, en de pagina mag ze niet verwisselen

**Meting.** Twee meetlatten die beide "het doel" worden genoemd: een **chemische norm** (landelijk,
per meetpunt, gecorrigeerd voor biobeschikbaarheid, grondslag jaargemiddelde of maximum) en een
**KRW-doel** (per waterlichaam, een klassengrens op het **zomergemiddelde**). Op 13 van de 31
oorspronkelijke stofrijen wijkt de getoetste waarde af van de gemeten waarde, precies omdat de
grondslag verschilt.

**Gevolg.** Een doel is niet handhaafbaar en een norm wel. Wie ze verwisselt, suggereert dat er op
een plek gehandhaafd kan worden waar alleen een inspanningsverplichting geldt.

### C3 · Dekking: 118 genormeerd, 105 gemeten, 13 vergund

**Meting.** 118 stoffen met een chemische norm over 6143 normrijen en 47 meetpunten; 105 stoffen in
de verdichte meetset; **13** waarvoor een vergunning in dit register een grens stelt. Van de 899
toetsbare stof-puntcombinaties stelt er in **799 (89%)** géén enkele vergunning een grens.

**Gevolg.** "Er is een vergunning" is geen informatie over de waterkwaliteit van een stof. Voor
negen van de tien meetbare stoffen is er niets vergund om tegen te leggen.

---

## 5. Bevindingen — laag D: de koppeling, en laag E: het model

### D1 · Alleen de meetpunten koppelen op een code

**Meting.** Van de vier lagen hangt er één op een gedeelde sleutel (meetpunt → waterlichaam, uit
het meetobjectenbestand). De vergunningen liggen op een **coördinaat** — betrouwbaar voor een plek,
maar het zegt niets over identiteit. De E-PRTR-koppeling is een **heuristiek** op naam plus
afstand, met een krappe straal van 400 m omdat Sappi bij 1500 m de zinkmelding van een naburig
recyclingbedrijf kreeg toegewezen.

### D2 · 36% van het register doet niet mee aan de toerekening

**Meting.** Van de 69 vergunningen:

| | aantal |
|---|---|
| in de stroomvolgorde geplaatst, dus meegerekend | **44** |
| wél een waterlichaam, niet te plaatsen (`NL90_1`, Midden-Limburgse en Noord-Brabantse kanalen) | **18** |
| geen waterlichaam gevonden | **7** |

**Gevolg.** Ruim een derde van het register valt structureel buiten elke toerekening. Dat kostte
concreet twee stoffen: **antimoon en titaan** worden in het hele Maasregister door precies één
geldige vergunning begrensd — Sappi Maastricht, `DLB2007/11507` — en die loost op `NL90_1`.
Gemeten, genormeerd én vergund, en toch nergens zichtbaar.

**De oorzaak is een labkeuze, geen gat in de data.** Het waterlichaamregister kent 163
waterlichamen in district Maas en **géén enkele relatie ertussen**; `VoorgangerCode` lijkt erop
maar is versiehistorie, geen hydrologie. De stroomvolgorde van tien waterlichamen is door dit lab
opgeschreven.

**Te vragen.** Vragenset **W** 6, **T** 2.

### E1 · Drie modelfouten die alleen door verbreding zichtbaar werden

Alle drie van dit lab, alle drie gevonden op 4 december 2026 toen de meetset van 3 naar 105
stoffen ging en andere stoffen bovenaan de toerekening kwamen te staan:

1. **Dimensie- en periodevermenging.** Een jaarvracht en een concentratie-eis zijn *gelijktijdige*
   grenzen (minimum bindt), niet *alternatieven* (maximum bindt). Zie B4. Kostte een factor 10,8
   bij kwik en 4,0 bij vanadium; de kernbevinding stond kortstondig op 58,8% in plaats van 26,3%.
   Zink was al getroffen (AHC Benelux, factor 8) — een klein defect dat groot werd.
2. **Afronding die een hoeveelheid tot nul maakt.** 0,25 kg/jaar werd `0`, en nul leest als "hier
   kan niets bij".
3. **"Geen norm gevonden" waar er wél een norm is**, op de andere fractie. 95 stofrijen.

**De gemene deler**: geen van de drie was zichtbaar met drie stoffen. Een dataset verbreden is
daarmee zelf een kwaliteitsinstrument — het legt aannames bloot die in het kleine geval toevallig
klopten.

### E2 · Het gepubliceerde percentage heeft een band van een factor 4

**Meting.** Het aandeel is `vergunde vracht / (gemeten concentratie × jaarafvoer)`. Twee factoren
zijn door te rekenen:

| | bijdrage |
|---|---|
| steekproefonzekerheid op de mediaan (exact, uit de reeks) | relatief 0,17 mediaan, 0,61 p75 |
| **jaarafvoer** — een labconstante, geen meting; aandeel ∝ 1/afvoer | aangenomen band 0,65× – 1,5× |
| benuttingsgraad van de vergunning — onbekend tussen 0 en 100% | drukt de hele band naar beneden |
| plaatsing in het stroomgebied — binair | 36% van het register valt weg (D2) |

Uitkomst voor de tien hoogst gepubliceerde aandelen:

| gepubliceerd | alleen de meting | met de afvoer erbij | factor |
|---|---|---|---|
| fosfor totaal, Brakel **26,3%** | 17 – 43% | **11 – 66%** | 5,9× |
| kwik, Haringvlietsluis **21,2%** | 6,5 – 32% | **4,3 – 49%** | 11,3× |
| kwik, Stad aan 't Haringvliet 19,4% | 9,3 – 28% | 6,2 – 43% | 7,0× |
| zink, Brakel 18,3% | 15 – 21% | 9,7 – 32% | 3,3× |
| stikstof totaal, Brakel 18,1% | 15 – 27% | 9,8 – 41% | 4,2× |

Over alle 99 gepubliceerde aandelen: bandbreedte **mediaan 4,1×, p90 7,4×**. **90 van de 100**
aandelen rusten op een mediaan van ten hoogste 13 metingen.

**Gevolg.** De kernbevinding "0 tot 26,3%" suggereert met één decimaal een precisie die de data
niet dragen. De eerlijke uitspraak is: **"enkele tientallen procenten, met een plausibele band van
grofweg 10 tot 65 procent, en dat is nog steeds een bovengrens."** Dat is geen zwakkere bevinding —
het is dezelfde bevinding, zonder de valse precisie die haar aanvechtbaar maakt.

### E3 · Wat het model met opzet niet doet

Geen verblijftijd, geen menging, geen afbraak of bezinking, geen rekening met het moment van lozen
tegenover het moment van meten. `is_bovenstrooms(X, X)` is per definitie waar, dus een lozing op
hetzelfde waterlichaam telt mee ook als zij daarbinnen stroomafwaarts ligt. En de vergunde ruimte
wordt vergeleken met een gemeten mediaanconcentratie bij een gemiddelde afvoer, terwijl
concentratie en afvoer gecorreleerd zijn (verdunning).

Dat laatste is **niet** door dit lab te toetsen: er is geen afvoerreeks bij de meetpunten. Zie
vragenset **W** 7.

### E4 · Nergens staat een onzekerheid

**Meting.** Over alle publieke pagina's van dit lab: geen enkel getal draagt een
betrouwbaarheidsinterval, een detectiegrens of een onzekerheidsmarge. Het dossier draagt
`zekerheid` per **veld** (uit de bron, afgeleid, aangenomen, ontbrekend) — dat is herkomst, niet
nauwkeurigheid.

**Gevolg.** De twee soorten onzekerheid worden niet onderscheiden: *wisten wij het niet* en
*is het getal onscherp*. Voor een toezichthouder is dat het verschil tussen "ga vragen" en
"ga vaker meten".

---

## 6. Wat dit lab zelf kan uitrekenen, met welke nauwkeurigheid

Zes berekeningen, alle uitvoerbaar op de bestanden die er nu staan, zonder één externe vraag.
Voor elke berekening staat wat zij oplevert en wat haar **nauwkeurigheid** is — want een signaal
zonder nauwkeurigheid is een mening.

### 1 · Censureringsstatus per reeks
**Hoe.** `Limietsymbool` per meting; is de mediaan zelf gecensureerd?
**Levert.** Drie klassen: *kwantificeerbaar* (3283 reeksen, geen enkele meting onder de grens),
*gedeeltelijk gecensureerd* (1922, waarvan bij 1160 de mediaan zelf een grens is) en *nooit
aangetroffen* (3461).
**Nauwkeurigheid.** **Exact.** Dit is geen schatting; de bron zegt het per meting.
**Signaal.** "Deze stof is op dit punt niet aangetroffen boven 0,003 µg/l" in plaats van
"gemeten: 0,003 µg/l". Vervangt 4621 misleidende getallen door een juiste uitspraak.

### 2 · Betrouwbaarheidsinterval op de mediaan
**Hoe.** Ordestatistieken met de binomiale verdeling: de grootste *k* waarvoor
P(X₍ₖ₎ ≤ mediaan ≤ X₍ₙ₊₁₋ₖ₎) ≥ 0,95.
**Levert.** Een exact 95%-interval bij elke gepubliceerde mediaan.
**Nauwkeurigheid.** **Exact en verdelingsvrij** — geen normaliteitsaanname, wat bij
milieuconcentraties (scheef, gecensureerd) wezenlijk is. Werkt vanaf n ≥ 6; 935 reeksen vallen
daarbuiten en krijgen geen interval in plaats van een gegokt interval.
**Signaal.** "21,2%" wordt "21% (95%: 6,5–32%)". Zie §5, bevinding E2.

### 3 · Interne consistentietoets opgelost ≤ totaal
**Hoe.** Per (punt, stof) de mediaan van `nf` tegen die van `NVT`.
**Levert.** 111 schendingen van een fysische ongelijkheid, waarvan 110 niet door detectiegrenzen
te verklaren.
**Nauwkeurigheid.** De **toets** is exact; de **interpretatie** hangt aan de analytische
onzekerheid, en die is een aanname (zie **D** 5). Daarom twee klassen: schendingen boven de
aangenomen onzekerheid (signaal) en eronder (geen informatie).
**Signaal.** Een datakwaliteitsbevinding over de bron, met een grondslag die geen enkele externe
referentie nodig heeft. Terug te koppelen aan de bronhouder.

### 4 · Informatiewaarde van het fractieonderscheid per stof
**Hoe.** De mediane verhouding `nf/NVT` over alle meetpunten, alleen op niet-gecensureerde paren.
**Levert.** Tien stoffen waar de fractie beslissend is (lood 0,058), negen waar zij niet van 1 te
onderscheiden is (uranium 1,01).
**Nauwkeurigheid.** De verhouding per stof rust op 22–64 meetpunten en is daarmee robuust; de
**drempel** op 0,8 is de aanname.
**Signaal.** Dit is de berekening met de grootste directe winst: zij maakt de weigering om toe te
rekenen **stofspecifiek** in plaats van categorisch. Negen stoffen komen daarmee binnen bereik van
de toerekening, en bij lood wordt de weigering juist hard onderbouwd in plaats van beleden.

### 5 · Toetsbaarheid van de norm tegen de rapportagegrens
**Hoe.** De hoogste gecensureerde waarde per reeks tegen de jaargemiddelde-norm.
**Levert.** 38 (stof, punt)-paren waar de norm onbeslisbaar is.
**Nauwkeurigheid.** **Exact** waar een gecensureerde waarde voorkomt. Voor reeksen zónder
censurering is de rapportagegrens onbekend en doet deze toets geen uitspraak — expliciet, niet
stil.
**Signaal.** "Op dit punt kan voor deze stof niet worden aangetoond dat de norm gehaald wordt."
Een ontwerpbevinding over het meetnet, niet over het water.

### 6 · Interne consistentie van de vergunning
**Hoe.** Per (vergunning, stof) alle eisen naar kg/jaar omrekenen, groeperen op (dimensie,
periode), maximum binnen een groep, en de verhouding tussen de ruimste en de strakste groep.
**Levert.** 18 paren, factor 1,3 mediaan tot **599×** maximum.
**Nauwkeurigheid.** De omrekening is exact; de **interpretatie** hangt aan de vraag of het
debietvoorschrift een piek of een gemiddelde is — en dat is precies vraag **V** 4.
**Signaal.** "De eisen van deze vergunning voor deze stof lopen een factor X uiteen; de losse
getallen zijn zonder nadere grondslag niet tot één jaarvracht te herleiden."

### Wat bewust níet wordt uitgerekend

* **Een trend.** Er is één meetjaar. Een trend over één jaar is geen trend.
* **Een vrachtbalans over het stroomgebied.** Dat vraagt afvoerreeksen bij de meetpunten, en die
  zijn er niet.
* **Een schatting van de werkelijke lozing.** Dit lab kent alleen de vergunde ruimte. De
  benuttingsgraad verzinnen zou het hele betoog ondermijnen.
* **Een causale toerekening.** "Veroorzaakt door" komt in dit lab niet voor, en dat blijft zo.

---

## 7. Vragensets per specialisme

Elke vraag is zo gesteld dat het antwoord iets in de code of op de pagina verandert. Bij elke
vraag staat **wat het antwoord verandert**, zodat een specialist kan zien of zijn tijd ergens
toe leidt.

### V · Vergunningverlening (watervergunning, rijkswater)

1. **620 van 782 voorschriften dragen geen einddatum in de Atlas.** Betekent een ontbrekende
   einddatum in de praktijk "geldt tot wederopzegging", of is het een registratiekeuze waarachter
   wél een einddatum in het besluit zit?
   *Verandert:* of `onbekend` bij `TELT_MEE` hoort, en dus de vergunde som over het hele register.

2. **De hoedanigheid staat bij zink 32 van de 35 keer op "Niet van toepassing".** Wat is bij een
   lozingsvoorschrift voor een metaal de gangbare praktijk: begrenst een concentratie-eis de
   totale concentratie in het effluent, of de opgeloste fractie?
   *Verandert:* of de toerekening voor tien metalen mag doorgaan. Dit is de schakel waarop de
   hele vergelijking met de KRW-norm rust.

3. **De KRW-norm voor élk metaal geldt op de opgeloste fractie; een vergunning begrenst de
   totale vracht.** Wordt bij het stellen van een lozingseis rekening gehouden met die
   fractiebreuk, en zo ja hoe? (Bevinding A4: voor negen metalen vallen de fracties empirisch
   samen, voor lood verschillen ze een factor 17.)
   *Verandert:* of dit lab per stof mag toerekenen in plaats van categorisch te weigeren.

4. **De belangrijkste vraag van dit dossier.** O-I Manufacturing heeft voor minerale olie zowel
   "20 mg/l" als "2500 kg/jaar", bij een debietvoorschrift van 205.000 m³/dag. Die twee lopen een
   factor 599 uiteen. Is het debietvoorschrift een **piekcapaciteit** en de jaarvracht een
   **bedrijfsgemiddelde**, en zo ja: is er een vuistregel of een bedrijfstijd waarmee een
   concentratie-eis naar een jaarvracht te herleiden is?
   *Verandert:* de methode waarmee 102 van de 512 geldende voorschriften een vracht krijgen — en
   daarmee elk gepubliceerd percentage.

5. **Staan er binnen één vergunning eisen náást elkaar die voor verschillende lozingspunten of
   bedrijfssituaties gelden?** Zo ja, is dat uit het voorschrift zelf te zien?
   *Verandert:* of het maximum (alternatieven) of de som (gelijktijdige punten) de bovengrens is.
   Dit lab neemt nu het maximum.

6. **De zeven zuiveringen in het register begrenzen vijf grootheden; geen metaal, geen ZZS.**
   Waar wordt de indirecte lozing op een rwzi geregeld, en bestaat daarvoor een register dat
   ruimtelijk of op bedrijf te bevragen is?
   *Verandert:* of het gat van de indirecte lozingen te dichten is of blijvend benoemd moet worden.

### T · Toezicht (VTH, waterkwaliteit)

1. **Dit lab levert signalen, geen oordelen.** Welke van de volgende drie uitspraken is voor een
   inspectievoorbereiding het meest bruikbaar, en waarom?
   (a) "het vergunde deel verklaart 21% van de meting";
   (b) "21%, met een 95%-band van 6 tot 32%";
   (c) "de vergunde ruimte is in de orde van een vijfde van de gemeten vracht".
   *Verandert:* hoe elk getal op `/toezicht` en `/maaskaart` wordt gepresenteerd.

2. **36% van het register doet niet mee** aan de toerekening (18 vergunningen op een
   onplaatsbaar waterlichaam, 7 zonder waterlichaam). Is "deze vergunning valt buiten het model,
   met reden" een bruikbaar signaal, of is een onvolledig model erger dan geen model?
   *Verandert:* of `/maaskaart` de niet-toerekenbare vergunningen toont of verzwijgt.

3. **Welke van de zes berekeningen in §6 zou u als eerste op uw bureau willen hebben**, en wat
   zou u ermee doen? (Dit bepaalt de bouwvolgorde.)

4. **De mediaan rust op 13 metingen per jaar.** Bij welke bandbreedte houdt een signaal op
   bruikbaar te zijn — dus: wanneer zou u zeggen "ga eerst vaker meten" in plaats van "ga kijken"?
   *Verandert:* de drempel waarboven dit lab een signaal onderdrukt in plaats van toont.

5. **Bij 38 (stof, punt)-paren ligt de rapportagegrens boven de norm**, waaronder vijf stoffen op
   Stevensweert. Is dat een bevinding die u aan de bronhouder terugkoppelt, of een gegeven waar u
   mee leeft?
   *Verandert:* of de terugkoppelmodule van dit lab dit als signaal naar buiten brengt.

6. **De indirecte route is onzichtbaar.** Komt het in de praktijk voor dat een
   waterkwaliteitsprobleem aan een indirecte lozer wordt toegeschreven, en zo ja langs welk spoor
   komt die informatie bij u?

### D · Datakwaliteit (informatiemodellen, Aquo, meetnetten)

1. **53,3% van de reeksen heeft een mediaan die de rapportagegrens is.** Wat is bij het
   Waterkwaliteitsportaal de bedoelde interpretatie van `Numeriekewaarde` bij
   `Limietsymbool = '<'` — de rapportagegrens, de helft daarvan, of iets anders?
   *Verandert:* de verdichting in `scripts/13` en elk daaruit volgend getal.

2. **Is er een veld dat de rapportagegrens expliciet draagt**, los van de waarde? Zo niet: is de
   grens stabiel per (lab, stof, jaar) of per monster?
   *Verandert:* of berekening 5 (toetsbaarheid tegen de norm) volledig of slechts gedeeltelijk
   uitvoerbaar is.

3. **Welke schatter adviseert u voor een gedeeltelijk gecensureerde reeks** van 13 waarnemingen —
   Kaplan-Meier, regression-on-order-statistics, of substitutie? En vanaf welk
   censureringspercentage is géén schatting beter dan een schatting?
   *Verandert:* of dit lab de **1922 gedeeltelijk gecensureerde reeksen** een getal geeft of een
   label. Bij 1160 daarvan is de mediaan zelf een grens, bij 762 een echte meting — dus de vraag
   splitst zich.

4. **111 van 1494 paren hebben opgelost > totaal**, bij volle reeksen systematisch een factor
   1,06–1,12 (boor, uranium, molybdeen, antimoon). Rusten `nf` en `NVT` op hetzelfde monster, of
   zijn het aparte bemonsteringen?
   *Verandert:* of de toets een datakwaliteitssignaal is of een onzekerheidsmeting.

5. **Wat is de gangbare gecombineerde meetonzekerheid** van een metaalbepaling in
   oppervlaktewater (ICP-MS, totaal en na filtratie)? Dit lab neemt nu ruwweg 20% voor het
   verschil van twee bepalingen aan.
   *Verandert:* de drempel in berekening 4, en daarmee welke tien stoffen "fractie beslissend"
   heten.

6. **Is bekend bij hoeveel (stof, meetpunt)-combinaties landelijk de rapportagegrens boven de
   norm ligt?** Dit lab meet 38 van 2376 (1,6%) op het RWS-meetnet.
   *Verandert:* of dit een lokale eigenaardigheid is of een systeembevinding.

7. **De Digitale Delta geeft 401 op elk data-eindpunt; de WKP-module komt begin 2027.** Is er een
   tussenweg waarmee een meetreeks machinaal te volgen is?
   *Verandert:* of dit lab ooit iets anders dan een momentopname kan zijn.

8. **`Zwevende stof` is met 83 voorschriften de meest voorkomende parameter in het Maasregister
   en haar Aquo-code `ZS` is vervallen, zonder opvolger in `Vervangen door`.** Wat is de bedoelde
   migratieweg?
   *Verandert:* of 83 voorschriften een sleutel krijgen.

### W · Wetenschap (aquatische chemie, statistiek, hydrologie)

1. **Een gecensureerde mediaan is geen concentratie.** Is er een verantwoorde manier om over 91
   grotendeels niet-aangetroffen stoffen een uitspraak te doen die beleidsmatig iets betekent —
   bijvoorbeeld "de belasting ligt onder X" met een expliciete betrouwbaarheid?

2. **De gepubliceerde band is 11–66% voor het hoogste aandeel.** Is een
   onzekerheidsbegroting zoals in §5, bevinding E2 verdedigbaar, of mist zij een dominante term?

3. **Welke grootheid is de juiste om een vergunde jaarvracht tegen te leggen** — de mediaan, het
   jaargemiddelde, het zomergemiddelde, of een vrachtgewogen gemiddelde? Dit lab gebruikt nu de
   mediaan voor de toerekening en de grondslag van de norm voor de toetsing, en dat zijn twee
   verschillende getallen voor dezelfde reeks.

4. **De verhouding opgelost/totaal loopt van 0,058 (lood) tot 1,01 (uranium)**, en de ordening
   volgt de geochemie. Is 0,8 een verdedigbare drempel voor "het fractieonderscheid draagt geen
   informatie", of hoort die drempel stofspecifiek te zijn (afhankelijk van bijvoorbeeld de
   zwevendstofconcentratie)?

5. **Zink wordt per meetpunt gecorrigeerd voor biobeschikbaarheid** (3,99 bij de
   Haringvlietsluis tegen 7,80 als generieke norm). Voor welke andere metalen is zo'n correctie
   gangbaar, en verandert zij de rangorde van bevinding A4?

6. **Het waterlichaamregister kent 163 waterlichamen in district Maas en geen enkele relatie
   ertussen.** Bestaat er een publieke bron voor de hydrologische ordening — en specifiek: hoe
   verhoudt `NL90_1` (Midden-Limburgse en Noord-Brabantse kanalen, **18 vergunningen**) zich tot
   de hoofdstroom?
   *Verandert:* of 36% van het register binnen bereik komt.

7. **Concentratie en afvoer zijn gecorreleerd (verdunning).** Dit lab vermenigvuldigt een
   mediaanconcentratie met een gemiddelde jaarafvoer. Hoe groot is de bias die dat introduceert
   voor een rivier als de Maas, en in welke richting?

8. **Een factor die dit dossier mogelijk onderschat:** de vergunde ruimte wordt vergeleken met
   de belasting bíj het meetpunt, zonder retentie, bezinking of afbraak tussen lozingspunt en
   meetpunt. Over een traject van tientallen kilometers — hoe groot is dat effect voor een metaal
   tegenover een nutriënt?

---

## 8. Wat ik zou veranderen, naar effect en kosten

| # | maatregel | effect | kosten | bevinding |
|---|---|---|---|---|
| 1 | Gecensureerde reeksen een label geven in plaats van een getal | **groot** — haalt 4621 misleidende getallen weg | klein | A1 |
| 2 | Betrouwbaarheidsinterval bij elk gepubliceerd getal | **groot** — maakt de bevinding aanvechtbaar op de juiste grond | klein | A2, E2 |
| 3 | De kernbevinding herformuleren zonder decimaal | **groot** — valse precisie weg | nihil | E2 |
| 4 | Fractieonderscheid stofspecifiek maken | groot — negen stoffen komen binnen bereik | midden | A4 |
| 5 | Interne consistentietoets van de vergunning als signaal publiceren | midden | klein | B4 |
| 6 | Rapportagegrens tegen de norm als signaal publiceren | midden | klein | A5 |
| 7 | De 18 vergunningen op `NL90_1` plaatsen | groot — 36% → 10% | **hangt aan vraag W6** | D2 |
| 8 | Afvoerreeksen bij de meetpunten binnenhalen | groot — haalt de dominante onzekerheidsterm weg | groot | E2, W7 |

De eerste drie zijn vandaag te doen en veranderen niets aan de data — alleen aan wat dit lab
beweert te weten. Dat is de goedkoopste kwaliteitswinst die er is.

---

## 9. Wat bewust open blijft

* **De benuttingsgraad van vergunningen.** Zonder e-MJV-gegevens per bedrijf per stof is niet te
  zeggen hoeveel van de vergunde ruimte wordt gebruikt. Dit lab publiceert daarom alleen
  bovengrenzen, en noemt ze zo.
* **Causaliteit.** "Veroorzaakt door" staat niet op enige pagina en een test bewaakt dat.
* **De indirecte route.** Niet te dichten met openbare bronnen (B9).
* **Actualiteit.** Zolang er geen machine-ingang is, is elk getal een momentopname met een datum
  (A6).

---

## Bijlage · reproductie

De analyses van §2–§6 staan als losse scripts in de sessiescratchpad en lezen uitsluitend
bestanden die op NVMe staan (`/mnt/nvme/geluidsmeter/data/external/wkp/`). Brondata staat nooit
in de repo. De getallen in dit dossier zijn gemeten op 4 december 2026 tegen:

* `WKP_Meetwaarden_Rijkswaterstaat_2025_20261001171800.csv` (142 MB, 384.259 rijen)
* `metingen_2025.json` (de verdichte set, 8666 reeksen, 105 stoffen)
* `krw_normen.json` · `krw_doelen_2025.json` · `aquo_parameters.json` · `krw_waterlichamen.json`
* de Atlas voor een Schone Maas, live bevraagd (69 vergunningen, 782 voorschriften)
