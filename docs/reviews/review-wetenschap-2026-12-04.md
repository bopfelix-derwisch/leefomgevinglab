# Review — wetenschap (aquatische chemie, milieustatistiek, hydrologie)

**Reviewdatum 4 december 2026.** Gereviewd: `docs/datakwaliteitsdossier-maas.md` v1, de scripts
`01`–`08` in deze scratchpad, en de code `kmg/toerekening.py`, `kmg/service.py`,
`kmg/doelen.py`, `scripts/13_fetch_wkp_metingen.py`.

Alle scripts zijn opnieuw gedraaid; **elk getal in het dossier dat ik kon nalopen reproduceert**
(8666 reeksen, 53,3% gecensureerde medianen, 111 van 1494 nf>NVT, de fractietabel, de 38
RG-boven-norm-gevallen, 26,28% bij Brakel). Het dossier is feitelijk betrouwbaar; mijn kritiek
gaat over **estimand, onzekerheidsstructuur en hydrologische geldigheid**, en die kritiek is
zwaarder dan het dossier zelf vermoedt.

Mijn eigen narekeningen staan in `90_wetenschap.py`, `91_mixing.py`, `92_selectie.py` en
`93_cq.py` (zelfde map, zelfde aanroep).

---

## Samenvattend oordeel vooraf

Het dossier is een voorbeeldig stuk zelfkritiek op **laag A, B, C en D**. Op **laag E (het
model)** mist het de drie termen die de uitkomst werkelijk bepalen, en het publiceert een band
(11–66%) die daardoor niet alleen te breed is op de verkeerde plek, maar ook **de verkeerde
soort uitspraak**: hij suggereert symmetrische onzekerheid rond 26,3% terwijl de dominante
termen **eenzijdig** zijn en het getal naar beneden duwen.

Drie dingen die ik heb kunnen aantonen met de bestanden die er al staan:

1. **Vier van de negen meetpunten liggen op getijden- of overgangswater**, waaronder de twee
   punten met het hoogste gepubliceerde aandeel. Het waterlichaamregister dat het lab al
   inleest zégt dat (`categorie`, `watertype`), en het lab sluit om precies die reden al
   kustwater uit — maar niet `NL94_11` (**Overgangswater, O2b**). Chloride bewijst het
   onafhankelijk: bij Bovensluis/Stad/Haringvlietsluis ligt de mediaan (67/68/87 mg/l) **boven
   beide zoete eindleden** (Maas 43, Rijn 65), wat alleen met een zoute derde bron kan.
2. **Het meetpunt van de kernbevinding ligt niet in de hoofdstroom.** Brakel is de Afgedamde
   Maas. Chloride gedraagt zich daar conservatief (48, netjes tussen 43 en 65), maar
   fosfor **−37%**, zink **−59%**, lood **−56%** en chroom **−44%** liggen onder de laagste
   mengingswaarde. Dat kan geen verdunning zijn; het is bezinking/opname. Het aandeel is
   ∝ 1/C, dus het gepubliceerde 26,3% is daardoor alleen al **1,6× (P) tot 2,4× (Zn) te hoog**.
   Op de vier échte hoofdstroompunten komt er consequent **13–16%** uit.
3. **De grootheid is fout gekozen en de bias is stofspecifiek.** Voor zink, lood, chroom, kwik
   en stikstof is de winterconcentratie ~2× de zomerconcentratie (positieve C–Q-correlatie):
   mediaan(C) × gemiddelde(Q) onderschat de jaarvracht, dus het aandeel is **te hoog**. Voor
   chloride, molybdeen, arseen en fosfor is het omgekeerd (verdunning): het aandeel is **te
   laag**. De begroting in E2 kent aan deze term **nul** toe, terwijl zij van de orde ×2 is.

**Oordeel over de kernbevinding (vraag 8):** als uitspraak over het stelsel houdbaar, als
getal niet. "0 tot 26,3%" is niet alleen valse precisie — het is het **maximum over ~100
schattingen op het meetpunt waar de denominator het meest vervalst is**. Publiceer het niet
als percentage met dit getal erin. Zie §8 voor de formulering die ik wél verdedigbaar vind.

---

## 1 · Het betrouwbaarheidsinterval op de mediaan (A2, berekening 2)

### De implementatie is correct — en dat is het kleinste deel van het verhaal

`ci_mediaan` in `02_censuur_en_ci.py` klopt. P(X₍ₖ₎ ≤ m ≤ X₍ₙ₊₁₋ₖ₎) = 1 − 2·P(Bin(n,½) ≤ k−1),
de grootste *k* met dekking ≥ 0,95 geeft het nauwste conservatieve interval, en de 0-gebaseerde
indices `s[k-1]` / `s[n-k]` zijn de juiste ordestatistieken. Bij n = 13 kiest hij k = 3 met
dekking 0,9775; nagerekend: P(Bin(13,½) ≤ 2) = 91/8192 = 0,011230, dekking 0,97754. Correct.
De ondergrens n ≥ 6 is ook juist: bij n = 5 haalt k = 1 maar 0,9375.

Vier bezwaren, in volgorde van ernst.

### (a) 45% van de intervallen heeft breedte NUL, en 99,3% daarvan door censurering

Gemeten (`90_wetenschap.py` §1):

| | |
|---|---|
| reeksen met een CI (n ≥ 6) | 7731 |
| **CI-breedte exact 0** | **3483 (45,1%)** |
| waarvan de mediaan een rapportagegrens is | 3458 (99,3%) |
| reeksen (n ≥ 6) met ≥ 50% identieke waarden | 4011 |

Bij n = 13 is de ondergrens X₍₃₎ en de bovengrens X₍₁₁₎; staan er negen identieke waarden op
de rapportagegrens, dan vallen die samen. Maatregel 2 in §8 ("betrouwbaarheidsinterval bij elk
gepubliceerd getal") zou dus voor 3483 reeksen **"0,003 µg/l (95%: 0,003–0,003)"** op de pagina
zetten: maximale schijnprecisie op een getal dat geen concentratie is. Dat is erger dan geen
interval.

**Gevolg voor het dossier.** De kerncijfers van A2 en E2 — "relatieve breedte mediaan **0,17**,
p75 0,61" — zijn door die 3483 nullen naar beneden getrokken. Gesplitst:

| selectie | n | p25 | mediaan | p75 | p90 |
|---|---|---|---|---|---|
| alle reeksen met CI (**zoals gepubliceerd**) | 7731 | 0,00 | **0,17** | 0,61 | 1,18 |
| mediaan is géén rapportagegrens | 3811 | 0,33 | **0,56** | 0,96 | 1,61 |
| volledig ongecensureerd | 3077 | 0,30 | **0,50** | 0,84 | 1,36 |

De werkelijke steekproefprecisie van de getallen die het lab publiceert is dus **een factor
ruim twee breed (0,56), niet 17%**. Het dossier onderschat zijn eigen onzekerheid met een
factor drie, en wel in de bevinding die over onzekerheid gaat.

**Wat te veranderen.** In `02_censuur_en_ci.py` de breedtestatistiek uitsplitsen en in A2/E2
het getal 0,56 publiceren met de toelichting waarom 0,17 misleidt. In de code: een CI met
breedte 0 of met een gecensureerd eindpunt wordt **niet** als interval getoond maar als
"rapportagegrens, geen concentratie".

### (b) "Exact en verdelingsvrij — geen aannames" is onwaar: het interval veronderstelt onafhankelijkheid

Dit is de inhoudelijke fout. De ordestatistiek-CI is verdelingsvrij in de *vorm* van de
verdeling, maar vereist i.i.d.-steekproeven. Maandelijkse waterkwaliteit is dat niet. Gemeten
op alleen **volledig ongecensureerde** reeksen met n ≥ 12 (`92_selectie.py` §b):

* lag-1 autocorrelatie: **mediaan +0,388**, p25 +0,098, p75 +0,599, **82,3% positief** (n = 2867);
* effectieve steekproefgrootte bij n = 13: **n_eff ≈ 5,7**.

Met positieve seriële correlatie **ondergraaft** de nominale dekking: het "exacte 95%-interval"
op 13 maandwaarden is in werkelijkheid het interval van ~6 onafhankelijke waarnemingen. Dat is
geen detail: bij n = 6 is het interval simpelweg [min, max].

**Wat te veranderen.** (1) De tekst in A2, §6-berekening 2 en de docstring van `ci_mediaan`:
schrap "zonder enige aanname"; noem onafhankelijkheid expliciet. (2) Technisch: vervang de
binomiale CI door een **moving-block bootstrap** op de tijdreeks (blokken van 2–3 maanden), of
rapporteer het binomiale interval als wat het is — een **ondergrens** op de breedte. (3) Een
deel van die +0,39 is seizoen en geen ruis; dat is géén excuus maar een aanwijzing dat de
reeks eerst gedeseizoneerd of vrachtgewogen hoort te worden (zie §4).

### (c) De dekking is niet 95% en kan dat bij deze n niet zijn

Werkelijke dekking: 0,978 bij 4159 reeksen (n = 13), 0,961 bij 2295 (n = 12), 0,987/0,988 bij
n = 14/11. Schrijf dus **"≥ 95% (feitelijk 97,8%)"**, niet "95%". Bij een discreet interval
bestaat exact-95% niet, en dat hoort op de pagina want het interval is daarmee conservatief —
wat het énige punt is waarop het dossier zijn onzekerheid *over*schat.

### (d) De CI vangt geen uitschieters, en die zitten er

Bij n = 6 is het interval [min, max], dus één artefact bepaalt het. Chroom bij Bovensluis:
`[1,53 · 95,1 · 0,963 · 0,974 · 0,970 · 0,798]` → mediaan 0,972, 95%-CI **[0,798 – 95,1]**.
95,1 µg/l chroom in het Haringvliet is fysisch onmogelijk (KRW-norm ~2,5 µg/l) en de waarde
draagt `KwaliteitsoordeelCode` 00/03/90 — zij is dus goedgekeurd. Over de hele set:
**160 reeksen (n ≥ 6) met maximum > 10× de mediaan**, waaronder tolclofos-methyl bij Brakel met
factor 4104.

**Dit is een ontbrekende bevinding in laag A.** Het dossier heeft geen uitschiertoets. Voeg er
een toe (Rosner/Grubbs op log-schaal, of simpelweg "max > 10× mediaan" als signaal), en
publiceer de uitslag — want dit is nu precies de reden waarom het lab de mediaan gebruikt, en
dat is de verkeerde reparatie (zie §4).

### Is de mediaan überhaupt de juiste grootheid?

Nee. Zie §4. Kort: de mediaan is nergens in deze keten de grootheid die ergens tegen hoort te
worden gelegd — niet tegen een vracht (daarvoor is het vrachtgewogen jaargemiddelde nodig) en
niet tegen een norm (daarvoor schrijft de KRW het **rekenkundige jaargemiddelde** voor,
JG-MKN). De mediaan is gekozen om robuust te zijn tegen uitschieters. Dat probleem hoort met
een uitschiertoets te worden opgelost, niet met een andere grootheid.

---

## 2 · De onzekerheidsbegroting (E2, script 08)

**Oordeel: niet verdedigbaar. Zij mist drie termen, waarvan twee groter zijn dan de twee die
zij wél doorrekent, en alle drie eenzijdig.** Bovendien combineert zij de twee termen die zij
heeft op een manier die de band structureel overdrijft, wat de indruk wekt dat er niets mist.

### Wat zij doet, en wat daaraan methodisch mankeert

`08_onzekerheid.py` neemt het CI-eindpunt van de concentratie en vermenigvuldigt het met het
uiterste van een afvoerband (0,65–1,5). Dat is **interval-aritmetiek op worst-case-hoeken**:
het product van twee 95%-grenzen heeft een gecombineerde dekking van ruwweg 99%, niet 95%.
Gecombineerd horen onafhankelijke relatieve onzekerheden **in kwadratuur** (op log-schaal:
σ²_tot = σ²_C + σ²_Q). Nu wordt een factor 4,1 (mediaan) gerapporteerd waar een correcte
combinatie van dezelfde twee termen op ~2,8 uitkomt. De band is dus te breed om de verkeerde
reden en te smal om de goede.

### Ontbrekende term 1 — het estimand: mediaan in plaats van vrachtgewogen gemiddelde (eenzijdig, orde ×1,0–2,1)

De vracht is `mean(C·Q)`. Het lab rekent `median(C) · mean(Q)`. Er zitten twee stappen tussen:

* **median → arithmetisch gemiddelde.** Over 7731 reeksen: mediaan van gem/med = 1,005, maar
  p90 = 1,442 en 18,5% boven 1,2. Voor de tien gepubliceerde topaandelen specifiek:
  Ptot Brakel **1,377**, Zn Haringvlietsluis **1,490**, Hg Haringvlietsluis **2,068**,
  Hg Stad **1,445**, Zn Brakel 1,138, Ntot Brakel 1,082.
* **arithmetisch gemiddelde → vrachtgewogen gemiddelde.** Hiervoor is afvoer nodig; de
  **richting** is wél vast te stellen zonder afvoer, met het winter/zomer-contrast als proxy
  (Maas: hoogwater dec–mrt, laagwater jul–sep). `93_cq.py`, mediaan over 6–8 Maaspunten:

| stof | winter/zomer | gem/med | richting van de bias op het gepubliceerde aandeel |
|---|---|---|---|
| chroom | 2,19 | 1,73 | **te hoog** |
| zink | 2,06 | 1,15 | **te hoog** |
| lood | 2,04 | 1,36 | **te hoog** |
| kwik | 1,95 | 1,43 | **te hoog** |
| stikstof totaal | 1,84 | 1,04 | **te hoog** |
| nikkel | 1,23 | 1,06 | te hoog |
| koper / vanadium | 1,02 / 1,05 | 1,06 / 1,13 | geen richting |
| fosfor totaal | 0,84 | 1,04 | te laag |
| arseen | 0,66 | 1,06 | te laag |
| chloride | 0,60 | 1,02 | te laag |
| molybdeen | 0,47 | 1,00 | te laag |

Dit is precies de term die vraag **W7** stelt en die E3 "niet door dit lab te toetsen" noemt.
Zij is wél te toetsen: niet in grootte zonder afvoerreeks, maar **in teken en in orde** met de
data die er staan. De ordening is chemisch zoals het hoort: deeltjesgebonden metalen en N
komen mee met erosie en afspoeling (positieve C–Q), terwijl Cl, Mo, As en P in de Maas
puntbron-gedomineerd zijn en verdunnen (negatieve C–Q). Zink bij Haringvlietsluis maakt het
zichtbaar: jan–apr 18 · 10,6 · 6,86 · 9,36 µg/l, mei–dec 1,67–5,31. De mediaan (3,73) is een
laagwaterconcentratie, de vracht zit in het eerste kwartaal.

**Deze term is dus geen band maar een stofspecifieke, berekenbare correctie van orde ×2, en de
begroting kent haar nul toe.**

### Ontbrekende term 2 — retentie tussen lozingspunt en meetpunt (eenzijdig, orde ×1,1–2,4)

Vraag **W8** noemt dit "mogelijk onderschat"; E3 noemt het "met opzet niet gedaan". Het is wél
te meten, met een conservatieve tracer. Chloride is in zoet oppervlaktewater conservatief (geen
sorptie, geen afbraak, geen biologische opname). Elke stof die stroomafwaarts **onder de
laagste van de twee instromende eindleden** ligt, kan niet door menging verklaard zijn.

Eindleden: Maas bij Keizersveer (mediaan 2025) en Rijn bij Lobith (`NL80_LOBPTN`, zit in
hetzelfde bestand). `91_mixing.py`:

**Brakel — het meetpunt van de kernbevinding:**

| stof | Maas | Rijn | mengingsvloer | gemeten | tekort |
|---|---|---|---|---|---|
| chloride | 43 | 65 | 43 | 48 | — (conservatief, ≈23% Rijn) |
| fosfor totaal | 0,0919 | 0,0767 | 0,0767 | 0,0481 | **−37,2%** |
| zink | 11 | 8,94 | 8,94 | 3,70 | **−58,6%** |
| lood | 0,912 | 1,015 | 0,912 | 0,402 | **−55,9%** |
| chroom | 0,529 | 0,913 | 0,529 | 0,296 | **−44,0%** |
| kwik | 0,00274 | 0,00638 | 0,00274 | 0,00221 | **−19,3%** |
| vanadium | 1,07 | 1,36 | 1,07 | 0,891 | −16,7% |
| stikstof totaal | 3,1 | 2,55 | 2,55 | 2,35 | −7,8% |
| molybdeen / koper / arseen / nikkel / cadmium | | | | | binnen de mengingsrange |

Dit is een leerboekpatroon: **de conservatieve tracer gedraagt zich conservatief, de
deeltjesreactieve stoffen verliezen 37–59%.** Dat is bezinking en biologische opname in een
afgedamde, traag doorstroomde arm. (De toets is éénzijdig geldig: *onder* de vloer is bewijs
van verwijdering, *boven* de vloer bewijst niets — nikkel op −101% betekent alleen dat Brakel
dichter bij het Maas-eindlid ligt.)

Doorwerking: het lab vergelijkt een **onverminderde** vergunde vracht met een **verminderde**
gemeten vracht, dus het overdrijft met 1/(1−r):

| gepubliceerd | met de mengingsvloer | factor te hoog |
|---|---|---|
| fosfor totaal, Brakel **26,28%** | 16,49% | **1,59×** |
| zink, Brakel 18,33% | 7,59% | **2,42×** |
| zink, Haringvlietsluis 15,84% | 6,61% | **2,40×** |
| kwik, Haringvlietsluis 21,21% | 12,70% | 1,67× |
| kwik, Stad a/h Haringvliet 19,43% | 13,10% | 1,48× |
| stikstof totaal, Brakel 18,14% | 16,72% | 1,09× |

Molybdeen — een vrijwel conservatief oxyanion — verliest tussen Keizersveer en Haringvlietsluis
**15%**, en dat is de ondergrens voor wat het Haringvliet als bezinkingsbassin doet.

**Wat te veranderen.** Dit is een nieuwe **berekening 7** voor §6: de conservatieve-tracertoets.
Zij vraagt geen enkele externe bron, is exact in haar éénzijdige vorm, en zij **vernietigt de
uitspraak in E3 dat retentie niet te toetsen is**.

### Ontbrekende term 3 — de teller: de vergunde vracht is zelf niet eenduidig

B4 meet een interne spreiding binnen één vergunning tot **599×**, mediaan 1,3×, vier paren
boven 10×, en `atlas_register` neemt binnen een groep het **maximum**. De begroting in E2
behandelt de teller als exact. Dat is niet te verdedigen: bij elke stof waarvan de vracht uit
een concentratie × debiet volgt (102 van de 512 geldende voorschriften) is de teller een
bovengrens van onbekende scherpte. Zet die term in de begroting, al was het maar als
"éénzijdig, onbegrensd naar boven, bij X% van de posten".

### En de term die er wél staat, maar niet thuishoort

De **jaarafvoer is geen irreducibele onzekerheid**, het is een opzoeking. De band 0,65–1,5
komt uit het lab zelf en vervangt een getal dat gepubliceerd wordt. Ik heb nagekeken:
`waterwebservices.rijkswaterstaat.nl` (de oude DDL) is **uit bedrijf** (301 → 404), maar
`waterinfo.rws.nl` heeft een open, sleutelloze JSON-API: `GET /api/nav/downloadgroups` geeft
200 (336 kB) en bevat een parametergroep **"Waterafvoer"**; `/api/bulkdatadownload/post` is het
downloadeindpunt en `/api/locationslug/getall` de stationslijst (gevonden in de bundel
`main-7MMHFQP3.js`, dezelfde methode als bij de WKP-downloadmodule).

**Maatregel 8 in §8 is dus niet "kosten: groot" maar een middag werk**, en zij is de enige
maatregel die twee ontbrekende termen tegelijk wegneemt (de afvoerband én de vrachtweging).
Zet haar op plaats 1.

### Wat een eerlijke begroting zou zeggen

Ordegroottes, log-schaal, voor de kernbevinding (Ptot bij Brakel):

| term | soort | orde |
|---|---|---|
| steekproef op de mediaan (n = 13, n_eff ≈ 6) | tweezijdig | ×1,6 op/neer |
| estimand (median → vrachtgewogen gemiddelde) | **eenzijdig** | ×1,0–1,4 te hoog |
| retentie tussen bron en meetpunt | **eenzijdig** | ×1,6 te hoog |
| meetpunt niet in de hoofdstroom | **structureel** | zie §6 — het punt hoort hier niet |
| jaarafvoer | **oplosbaar** | nu ×2,3, kan ×1,05 worden |
| benuttingsgraad vergunning | **eenzijdig** | onbegrensd naar beneden |
| teller (interne inconsistentie vergunning) | **eenzijdig** | ×1–10 te hoog |

De uitkomst van zo'n begroting is niet "11–66%" maar: **"een bovengrens, met een centrale
waarde die eerder rond 10–15% ligt dan rond 26%, en waarvan de resterende onzekerheid
eenzijdig naar beneden werkt."**

---

## 3 · De fractie-analyse (A4, berekening 4)

### Geochemisch: volkomen plausibel, en het sterkste stuk van het dossier

De ordening is textbook en ik zou haar zelf zo voorspellen:

* **Lood 0,058 · kwik 0,096 · beryllium 0,152 · chroom 0,257** — hoge log Kd (Pb ~5,5), binden
  aan Fe/Mn-oxiden, kleimineralen en organische stof; in een rivier met noemenswaardig zwevend
  stof zit het grootste deel in de deeltjesfase. Kwik bovendien deels als methyl-Hg aan DOC.
* **Zink 0,430 · zilver 0,512 · kobalt 0,516 · vanadium 0,618 · cadmium 0,623 · koper 0,790** —
  intermediair; koper hoog omdat het sterk aan **opgelost** organisch koolstof complexeert en
  dat in de `nf`-fractie meekomt.
* **Nikkel 0,807 · arseen 0,812 · thallium 0,822 · seleen 0,899 · barium 0,934 · antimoon 0,953
  · molybdeen 0,986 · boor 0,992 · uranium 1,010** — oxyanionen en zwak sorberende kationen bij
  circumneutrale pH: molybdaat, boraat, selenaat, antimonaat, uranylcarbonaat. Die zitten
  nagenoeg volledig in oplossing.

Dat deze ordening uit de data valt zonder dat er chemie is ingevoerd, is een sterke validatie
van de hele verwerkingsketen (parameterkoppeling, hoedanigheidssleutel, mediaanberekening). Het
dossier mag dat met meer nadruk zeggen dan het doet.

### De drempel van 0,8 is fout geconstrueerd — op drie manieren

**(a) Categoriefout in de onzekerheid.** De 20% komt van twee onafhankelijke ICP-MS-bepalingen
(elk ~10–15%). Maar de getoetste grootheid is **de mediaan van 22–64 puntverhoudingen**, niet
één verhouding. De standaardfout van die mediaan is ruwweg σ/√n·1,25 ≈ 0,20/8·1,25 ≈ **0,03**,
niet 0,20. Nikkel op 0,807 met 64 punten is dus met ruime marge van 1 te onderscheiden; hetzelfde
geldt voor arseen (0,812), thallium (0,822) en seleen (0,899). Alleen barium, antimoon,
molybdeen, boor en uranium liggen werkelijk binnen de meetonzekerheid van 1. De drempel zoals
hij nu staat **verwerpt het onderscheid bij vier stoffen waar het statistisch aantoonbaar is.**

**(b) De drempel hoort uit de besluitrelevantie te komen, niet uit de analytische onzekerheid.**
De vraag is niet "wijkt de verhouding significant van 1 af" maar "is de bias die ik maak door
`nf` als `NVT` te behandelen klein tegenover de andere fouten in deze keten". Die andere fouten
zijn een factor 2–4 (zie §2). Een fractiebias van 20% is daartegen verwaarloosbaar; een
fractiebias van 17× (lood) is dat niet. Een besluitdrempel zou dus eerder op **0,5–0,67** liggen
dan op 0,8 — en dat is precies de omgekeerde richting van (a). Dat de twee overwegingen
tegengesteld uitpakken is het bewijs dat één drempel het verkeerde instrument is.

**(c) Een drempel is hier überhaupt het verkeerde instrument.** `nf/NVT` is een **schatbare
grootheid** met 22–64 replicaties per stof. Gebruik haar als **correctiefactor met interval** in
plaats van als binaire poort:

```
vergunde_vracht_opgelost = vergunde_vracht_totaal × f_stof        (f uit de data)
```

Dan verdwijnt de poort, komen **alle negentien** metalen binnen bereik in plaats van negen, en
draagt lood een expliciete factor 0,058 met zijn eigen interval in plaats van een weigering.
Dit is de enige wijziging in dit hele dossier die de dekking vergroot **en** de bewering
scherper maakt.

### En ja: de drempel hoort stofspecifiek te zijn — want f is geen constante

De spreiding per stof (p10–p90) zegt het al: zink 0,19–0,77, chroom 0,08–0,46, cadmium
0,26–0,90. Dat is geen ruis maar **Kd × zwevend stof**: f = 1/(1 + Kd·SPM). Bij gelijke Kd
daalt f als SPM stijgt. Een enkele drempel over alle punten negeert dat.

**En de data om dat te modelleren zitten in hetzelfde bestand.** Zwevend stof zelf zit níet in
de WKP-download 2025 (ik heb de ruwe CSV op `zwevend` en `onopgelost` gescand: nul rijen — dat
is op zichzelf een ontbrekende bevinding in laag A, want SPM is dé verklarende variabele voor
de halve metaalchemie). Maar **aluminium, titaan, ijzer en mangaan staan er in beide fracties**
(899 `nf` en 884 `NVT` rijen elk). Al en Ti zijn vrijwel volledig lithogeen, dus
`Al_NVT − Al_nf` is per monster een uitstekende **SPM-proxy**. Daarmee is per stof een
regressie `logit(f) ~ log(SPM_proxy)` te fitten en wordt f **punt- en monsterspecifiek** in
plaats van een landelijke mediaan achter een drempel.

**Wat te veranderen.** (1) In A4 en berekening 4: de drempel 0,8 vervangen door f als
correctiefactor met interval; de 20%-aanname verdwijnt daarmee als scharnier. (2) Vraag **D5**
("wat is de gecombineerde meetonzekerheid") is daarmee niet meer de bepalende vraag — hij blijft
nuttig maar hangt niet langer de hele dekking eraan op. (3) Voeg SPM als ontbrekende grootheid
toe aan laag A, met de Al/Ti-proxy als eigen oplossing.

---

## 4 · Welke grootheid hoort tegen een vergunde jaarvracht te worden gelegd?

**Antwoord: het vrachtgewogen jaargemiddelde**, `Σ(C_i·Q_i)/Σ(Q_i)` — want dat is per definitie
`jaarvracht / jaarvolume`, en de vergunning begrenst een jaarvracht. Elk ander kengetal
vergelijkt twee verschillende grootheden.

Daarmee is het huidige gebruik op twee plaatsen fout:

| gebruik | nu | hoort te zijn |
|---|---|---|
| toerekening (`service.py` r. 461/473: `stof["mediaan"]`) | mediaan | vrachtgewogen jaargemiddelde; bij ontbreken van Q het **rekenkundige** jaargemiddelde, met de C–Q-richting als benoemde restbias |
| chemische normtoets (JG-MKN) | `jaargemiddelde` ✔ | rekenkundig jaargemiddelde — **dit is al juist** |
| KRW-doel (klassengrens) | `zomergemiddelde` ✔ | zomerhalfjaargemiddelde — **ook juist** |

Dus: dat het dossier **twee** getallen voor één reeks gebruikt is géén fout — de wettelijke
grondslag van een norm is een eigenschap van de norm, en `scripts/13` berekent beide terecht
apart. De fout is dat er een **derde** getal is, de mediaan, dat bij geen van de twee vragen
hoort en alleen bij de toerekening wordt gebruikt.

De mediaan is binnengekomen als bescherming tegen uitschieters (`scripts/13` zegt dat expliciet:
"zink op Eijsden mediaan 4,54 en maximum 49,7"). Dat is de juiste zorg met het verkeerde
middel: wie de mediaan gebruikt tegen een vracht **verwerpt stelselmatig de hoogwaterpieken
waarin de vracht zit**. Het goede middel is een uitschiertoets plus een expliciete beslissing
per uitschieter (de 95,1 µg/l chroom hoort eruit; de 49,7 µg/l zink bij Eijsden op 7 januari
hoort er juist ín — dat is hoogwater, geen artefact).

**Wat te veranderen, concreet.**
1. `service.py`: `stof.get("mediaan")` → `stof.get("vrachtgewogen")`, met terugval op
   `jaargemiddelde` en een veld `grondslag` in de uitkomst zodat de pagina kan zeggen wélk
   getal zij gebruikt.
2. `scripts/13`: naast mediaan/maximum/zomergemiddelde/jaargemiddelde een
   **`vrachtgewogen_jaargemiddelde`** (zodra de afvoer binnen is) plus een
   `uitschieters`-veld (waarden > 10× mediaan, met datum).
3. De mediaan blijft gepubliceerd als beschrijvend kengetal — maar niet als rekengrootheid.
4. Op de pagina: bij elk aandeel vermelden dat het op het jaargemiddelde rust, en bij elke
   normuitspraak op de wettelijke grondslag. Dat is één extra woord per getal en haalt C2's
   verwarring definitief weg.

---

## 5 · De censurering (A1, berekening 1)

Het dossier stelt de censurering exact vast en dat is juist. Twee correcties en een advies.

### Wat de pijplijn nu feitelijk doet, is de slechtste van de drie opties

`scripts/13` telt `Limietsymbool = '<'` in `onder_rapportagegrens` **en neemt de waarde
vervolgens gewoon mee** in mediaan, maximum en jaargemiddelde. Dat is **substitutie op 1×RG** —
precies wat A1 als fout benoemt, maar het dossier beschrijft het als een presentatieprobleem
("een getal dat geen concentratie is") in plaats van als een **schatterprobleem**. Bij 1×RG
substitutie is elk gemiddelde opwaarts vertekend, bij 0 neerwaarts, bij RG/2 willekeurig.
Helsel's bevinding staat sinds 1990: substitutie is nooit verdedigbaar, ook niet met ½.

### Advies per censureringsgraad, bij n = 13

| censurering | schatter | waarom |
|---|---|---|
| **0%** | gewoon rekenen | — |
| **< 50%, alle RG's onder de steekproefmediaan** | **geen schatter nodig voor de mediaan**; voor het gemiddelde **ROS** | de mediaan is dan een echte waarneming; geen aanname nodig |
| **< 50%, RG's rond de mediaan** | **Kaplan-Meier** (links-gecensureerd = omgekeerde KM) voor het gemiddelde; mediaan als interval | KM is verdelingsvrij en verwerkt meerdere RG's |
| **50–80%** | **géén centrale maat**. Rapporteer: detectiefrequentie, de hoogste RG, en uitsluitend percentielen **boven** de hoogste RG | elke mediaan is dan een extrapolatie onder de data |
| **> 80%** | uitsluitend detectiefrequentie + RG | — |

Waarom **ROS en niet MLE** bij n = 13: de lognormale MLE is bij n < 20 en >30% censurering
merkbaar biased en instabiel; ROS (log-probability regression) is in simulaties van Helsel en
Shumway robuuster in precies dit bereik. Waarom **KM boven ROS** als er meerdere RG's zijn: KM
maakt geen verdelingsaanname. Nadeel van KM: het schat niets onder de laagste RG, dus bij
>50% censurering geeft het terecht geen mediaan.

**Grens "geen schatting beter dan een schatting": bij 50%**, en dat volgt hier uit de definitie
en niet uit een conventie — zodra meer dan de helft gecensureerd is, **ligt de mediaan onder de
hoogste RG en is zij niet meer uit de data te halen.** Dat maakt de vraag in **D3** scherper
dan hij gesteld is: de splitsing is niet "1160 waarvan de mediaan een grens is tegen 762" maar
"**> 50% gecensureerd → geen getal, < 50% → KM of ROS**". Gemeten: 4645 reeksen boven 50%
(53,6%), 3086 tussen 0 en 50%.

### Is er iets beleidsmatig zinvols te zeggen over de 91 niet-aangetroffen stoffen? Ja

Niet "de concentratie is X", maar een **éénzijdige bovengrens met expliciete
betrouwbaarheid**, en die is verdelingsvrij:

* bij 13 niet-detecties is de 95%-bovengrens op de overschrijdingskans van de RG
  `1 − 0,05^(1/13) = **20,6%**` (n = 12 → 22,1%; n = 52 → **5,6%**). Dus: *"de concentratie lag
  in geen van de 13 monsters boven 0,003 µg/l; met 95% zekerheid wordt die waarde in minder dan
  21% van de tijd overschreden."*
* een bovengrens op de **vracht**: `vracht ≤ RG × jaarvolume`, zuiver als bovengrens en
  optelbaar over stoffen. Dat is beleidsmatig het meest bruikbare getal dat uit een
  niet-detectie te halen is.
* en de **bruikbaarheid van die uitspraak hangt aan RG/norm**, wat volledig berekenbaar is.
  Gemeten over 1513 volledig niet-aangetroffen reeksen met een jaargemiddelde-norm
  (`90_wetenschap.py` §6):

| | aantal | aandeel |
|---|---|---|
| RG ≤ 10% van de norm → **harde schone-lei-uitspraak** | 1058 | **69,9%** |
| RG ≤ 50% van de norm → bruikbaar | 1388 | 91,7% |
| RG ≤ norm → net toetsbaar | 1478 | 97,7% |
| RG > norm → **onbeslisbaar** (A5) | 35 | 2,3% |

Dat is een **positieve bevinding die het dossier mist**: voor zeventig procent van de
niet-aangetroffen stof-puntcombinaties ligt de rapportagegrens op een tiende van de norm of
lager, en dáár is "niet aangetroffen" een inhoudelijk sterke uitspraak — "de belasting ligt
onder een tiende van wat is toegestaan". Het dossier presenteert de 91 stoffen nu uitsluitend
als een tekort (A1) en de 38 onbeslisbare gevallen als de bevinding (A5), terwijl de
verhouding 1058 : 35 is. **A1 en A5 horen één bevinding te worden met deze tabel erin.**

### Twee kleinere punten bij A1 en A3

* **A3 is grotendeels geen datakwaliteitsprobleem maar meetonzekerheid, en dat is uit de data
  te beslissen.** Bij volle reeksen is de overtreding 1,06–1,12 bij boor, uranium, molybdeen en
  antimoon — dus bij precies de stoffen waarvan f ≈ 1 (A4). Een verhouding van 1,00 ± 0,10
  tussen twee onafhankelijke bepalingen van dezelfde grootheid levert per definitie in ~50% van
  de gevallen nf > NVT. Die 111 zijn dus voor het overgrote deel **de verwachte helft**, geen
  anomalie. Toets dat: bij de stoffen met f ≥ 0,95 hoort het aandeel nf > NVT rond 50% te
  liggen, bij lood en kwik rond 0%. Wijkt dat af, dán is er een labelprobleem. Zoals A3 nu
  staat, meldt hij 111 "fysisch onmogelijke" gevallen terwijl de meeste statistisch verwacht
  zijn — en dat ondermijnt het signaal bij de gevallen die het wél zijn (de n = 2 tegen n = 4
  kustparen, factor 1,75).
* **A5 schrijft 38 van 2376 (1,6%)**, maar dat is over álle reeksen met een RG; over de
  volledig niet-aangetroffen reeksen is het 35 van 1513 (2,3%). Noem welke noemer bedoeld is.

---

## 6 · De hydrologie (D2) — en de ernstigste structurele vondst

### De uitsluiting van `NL90_1` is terecht, maar om de verkeerde reden

Het dossier zegt: "zonder stroomschema niet te plaatsen", en noemt dat een labkeuze.
Het **register dat het lab al inleest zegt het zelf**: `krw_waterlichamen.json` geeft voor
`NL90_1` → **categorie "Meer", watertype M6b** ("grote ondiepe kanalen"). Een kanaalsysteem dat
op meerdere punten uit de Maas wordt gevoed en op meerdere punten teruglost, heeft geen
jaarafvoer waarover je een vracht kunt verdelen — exact de reden waarom het lab `NL95_2A`
(Kustwater, K1) en `NL95_MAAS_TEW` (Territoriaal water, K0) al uitsluit.

**De uitsluiting is dus geen gat in de data maar een eigenschap van het waterlichaam, en zij
staat in een veld dat het lab al heeft.** Dat is een betere formulering van D2 en zij haalt de
suggestie weg dat er een bron bestaat die het probleem oplost.

### Maar het criterium wordt inconsistent toegepast, en dáár gaat het mis

| code | naam | categorie | type | in het model? |
|---|---|---|---|---|
| NL91BOM | Bovenmaas | Rivier | R7 | ja ✔ |
| NL91GM | Grensmaas | Rivier | R16 | ja ✔ |
| **NL91JK** | **Julianakanaal** | **Meer** | **M7b** | **ja** ✗ |
| NL91ZM | Zandmaas | Rivier | R7 | ja ✔ |
| NL91BM | Bedijkte Maas | Rivier | R7 | ja ✔ |
| **NL94_5** | **Beneden Maas** | Rivier | **R8 (getijde)** | **ja** ⚠ |
| **NL94_6** | **Bergsche Maas** | Rivier | **R8 (getijde)** | **ja** ⚠ |
| **NL94_10** | **Brabantse Biesbosch** | Rivier | **R8 (getijde)** | **ja** ⚠ |
| **NL94_1** | **Haringvliet-oost** | Rivier | **R8 (getijde)** | **ja** ⚠ |
| **NL94_11** | **Haringvliet-west** | **Overgangswater** | **O2b** | **ja** ✗✗ |
| NL90_1 | Limburgse/Brabantse kanalen | Meer | M6b | nee ✔ |
| NL89_VOLKERAK | Volkerak | Meer | M20 | nee ✔ |
| NL95_2A | Noordelijke Deltakust | Kustwater | K1 | nee ✔ |
| NL95_MAAS_TEW | Maas territoriaal water | Territoriaal water | K0 | nee ✔ |

Twee harde inconsistenties:

* **`NL91JK` (Julianakanaal) is categorie "Meer"** en staat wél in de stroomvolgorde, met
  `GROND` = "plaatsing door dit lab". Dat is dezelfde soort water als `NL90_1`, dat om die
  reden is uitgesloten. Eén van de twee is verkeerd behandeld.
* **`NL94_11` (Haringvliet-west) is categorie "Overgangswater", watertype O2b**, en staat in
  de stroomvolgorde. Het lab sluit kustwater uit met het argument *"het
  toerekeningsmodel deelt een vracht door een jaarafvoer; voor kustwater bestaat die grootheid
  niet"*. Dat argument geldt onverkort voor overgangswater: de verdunning wordt daar door getij
  en zoutgradiënt bepaald. **En dit is het meetpunt met het tweede hoogste gepubliceerde
  aandeel** (kwik 21,2%, zink 15,8% bij Haringvlietsluis).

### Chloride bewijst het onafhankelijk — en bewijst dat Brakel niet de hoofdstroom is

Medianen 2025, mg/l (`91_mixing.py`):

| punt | Cl |
|---|---|
| Eijsden (Maas in) | 34 |
| Keizersveer (Bergsche Maas, Maas-uitstroom) | 43 |
| **Lobith (Rijn in)** | **65** |
| Brakel (Afgedamde Maas) | 48 |
| Bovensluis | **67** |
| Stad a/h Haringvliet | **68** |
| Haringvlietsluis | **87** |

Chloride is conservatief, dus een mengsel van Maas (43) en Rijn (65) kan nooit boven 65 komen.
Bovensluis, Stad en Haringvlietsluis liggen erboven: **er is een zoute derde bron** (het
Haringvliet staat sinds het Kierbesluit op een kier). Bij 87 mg/l en een zeewater-eindlid van
~19.000 mg/l is dat ~0,14% zeewater — klein in volume, maar het bewijst dat er geen
zoetwaterdebietbalans geldt. Brakel (48) ligt netjes tussen de eindleden en is dus ~23% Rijnwater:
**de Afgedamde Maas is geen Maaswater maar een mengsel met Merwede-instroom**, in een arm met
een lange verblijftijd — en daar bovenop de 37–59% verwijdering uit §2.

### Gevolg voor de kernbevinding

Van de negen gepubliceerde meetpunten liggen er **vier** op getijden- of overgangswater
(Brakel, Bovensluis, Stad, Haringvlietsluis). Die vier dragen **zes van de tien hoogste
gepubliceerde aandelen, inclusief nummer 1 en nummer 2.** Op de vier onbetwiste
hoofdstroompunten komt er iets heel anders uit:

| punt | de vijf hoogste aandelen |
|---|---|
| Belfeld boven (Zandmaas, R7) | fosfor 14,8% · molybdeen 14,5% · stikstof 14,4% · kwik 14,1% · vanadium 8,4% |
| Heel (Zandmaas, R7) | kwik 16,3% · stikstof 15,9% · molybdeen 13,8% · fosfor 13,5% · zink 9,0% |
| Keizersveer (Bergsche Maas) | kwik 14,1% · stikstof 13,3% · fosfor 13,3% · molybdeen 13,1% · vanadium 7,9% |

**Dit is een veel sterkere bevinding dan het maximum.** Vier stoffen, drie onafhankelijke
punten, en een opmerkelijk consistente **13–16%**. Consistentie over punten en stoffen is
wetenschappelijk overtuigender dan één extreem, en zij is minder aanvechtbaar.

### Bestaat er een publieke bron voor de hydrologische ordening? (vraag W6)

Geen enkele bron geeft een machinaal bevraagbare "stroomt af naar"-relatie tussen
KRW-waterlichamen; `VoorgangerCode` is inderdaad versiehistorie. Wat wél bestaat:

1. **De KRW-factsheets per waterlichaam** (Waterkwaliteitsportaal / Informatiehuis Water,
   per SGBP-periode). Die noemen in proza de afwatering en de aangrenzende waterlichamen. Niet
   gestructureerd, maar wel gezaghebbend en citeerbaar — dus geschikt om `GROND` van
   "plaatsing door dit lab" naar "plaatsing volgens de factsheet" te promoveren.
2. **Het Stroomgebiedbeheerplan Maas 2022–2027** (bijlagen, kaarten): de officiële
   afwateringsstructuur van het district.
3. **`DAMO Watersysteem` / `Hydro-objecten` (NHI, Waterschapshuis)** en **NWB-Waterdelen**:
   een hydro-object-netwerk met topologie en, voor een deel, stromingsrichting. Daaruit is een
   gerichte graaf te bouwen; de koppeling hydro-object → KRW-waterlichaam kost werk maar is een
   ruimtelijke join.
4. **Het goedkoopste alternatief: de geometrie die het lab al heeft.** `krw_waterlichamen` komt
   als GeoPackage in EPSG:28992 binnen. Aangrenzendheid is daaruit direct te berekenen; richting
   volgt uit één extern gegeven (de uitstroomopening) plus de aanname dat water naar de zee
   stroomt. Voor een boomstructuur is dat genoeg; voor `NL90_1` juist niet, want dat is geen boom
   — en dat is dan een uitkomst van de berekening in plaats van een labvermoeden.

**Specifiek over `NL90_1`:** de Zuid-Willemsvaart wordt bij Maastricht uit de Maas gevoed en
loost via de Dieze bij 's-Hertogenbosch terug op de Bedijkte Maas; de Noordervaart en het
kanaal Wessem–Nederweert worden bij Panheel/Linne gevoed. Een lozing op dat systeem komt dus
**benedenstrooms van Belfeld/Heel en bovenstrooms van Keizersveer/Brakel/Haringvliet** weer in
de Maas. Dat is genoeg om Sappi Maastricht (antimoon, titaan) aan de benedenstroomse punten toe
te rekenen — maar het is nog steeds een redenering en geen bron, en het verdunningsgetal van de
kanalen zelf bestaat niet. **Mijn advies: plaats `NL90_1` wél, maar alleen voor de drie
benedenstroomse hoofdstroompunten, met `GROND` = "voedings- en lozingspunten volgens de
KRW-factsheet; plaatsing door dit lab".** Dat haalt 18 vergunningen binnen bereik zonder iets
te verzinnen over het kanaalsysteem zelf.

### En nog iets wat D2 niet ziet: `is_bovenstrooms(X, X) = True` is in dit stroomgebied niet onschuldig

Bij `NL91ZM` (Zandmaas) is dat een reeks van tientallen kilometers met vergunningen aan beide
kanten van het meetpunt. Belfeld boven en Heel liggen beide op `NL91ZM`, dus elke
Zandmaas-vergunning telt bij béíde mee, ook de benedenstroomse. De pagina zegt dat, maar
E3 noemt het een "grofmazigheid" terwijl het voor de drie R7-punten een **eenzijdige
overschatting** is. Zet het bij de eenzijdige termen in E2.

---

## 7 · De vragenset W in §7

De acht vragen zijn goed gesteld in de zin dat elk antwoord iets verandert. Mijn kritiek: **drie
van de acht vragen een specialist iets wat het lab zélf kan uitrekenen**, en de twee vragen die
er écht toe doen staan niet in de set.

### Per vraag

**W1 (niet-aangetroffen stoffen).** Goede vraag, en het antwoord is ja — maar het lab kan het
zelf, zie §5. Herformuleer naar de vraag die wél een specialist nodig heeft: *"is een
éénzijdige bovengrens op de vracht (`RG × jaarvolume`) in de KRW-praktijk een aanvaardbare
rapportagevorm, en bestaat daar een conventie voor?"*

**W2 (is de begroting verdedigbaar).** De juiste vraag, en het antwoord is nee — zie §2. Maar
hij is te open gesteld: *"mist zij een dominante term"* laat een reviewer de drie termen zelf
bedenken. Beter: de begroting opnieuw publiceren mét de drie ontbrekende termen erin benoemd
en dán vragen of de **grootte** van elke term redelijk is ingeschat.

**W3 (welke grootheid).** De belangrijkste vraag van de set, en het antwoord is eenduidig (§4).
Hij hoeft niet gevraagd te worden; hij hoort gerepareerd te worden.

**W4 (de drempel 0,8).** Goede vraag, verkeerd ingekaderd: hij vraagt naar een *drempel* terwijl
het probleem is dat er een drempel is (§3). Herformuleer: *"is het verantwoord de
fractieverhouding als correctiefactor met interval te gebruiken in plaats van als poort, en
hoort die factor dan op SPM te worden geconditioneerd?"*

**W5 (biobeschikbaarheid).** Goede vraag — en het lab heeft de ingrediënten al in huis zonder
het te weten. In dezelfde WKP-download staan **pH (1267 rijen), hardheid (894), calcium (894)
en organisch koolstof (2849)**. Dat zijn precies de drie invoeren van de Bio-met/BLM-correctie
die in Nederland voor **nikkel, koper en zink** gangbaar is (en voor cadmium en lood
hardheidsafhankelijk). Dus: de vraag "voor welke andere metalen is dat gangbaar" is op te
zoeken, maar de vervolgvraag "kan dit lab het zelf doen" is **ja**. Verandert de rangorde van
A4? Nee — biobeschikbaarheid corrigeert de **norm**, niet de fractieverhouding; de twee staan
los. Dat hoort in de vraag te staan, anders suggereert zij een verband dat er niet is.

**W6 (hydrologische ordening).** Goede vraag; zie §6 voor het antwoord en voor de vaststelling
dat het register het zelf al half beantwoordt via `categorie`/`watertype`.

**W7 (C–Q-correlatie).** Goede vraag, maar het dossier verklaart haar in E3 **onterecht
onbeantwoordbaar**. Richting en orde zijn berekenbaar met het winter/zomer-contrast (§2), en de
grootte is berekenbaar zodra de afvoer binnen is — wat een middag werk is. Deze vraag hoort
van de vragenlijst naar §6 (wat het lab zelf kan).

**W8 (retentie).** Idem: in E3 "met opzet niet gedaan", maar met een conservatieve tracer
meetbaar en gemeten (§2). Het antwoord op de letterlijke vraag — *"hoe groot voor een metaal
tegenover een nutriënt"* — is uit de eigen data: **zink −59%, lood −56%, chroom −44% tegenover
fosfor −37% en stikstof −8%** over het traject Keizersveer → Brakel, en moly (quasi-conservatief)
−15% over Keizersveer → Haringvlietsluis als ondergrens voor het bassineffect.

### Wat mist

1. **De meetpuntkeuze.** Geen enkele vraag gaat over de representativiteit van de negen punten,
   en dat is na §6 de belangrijkste. Nieuwe vraag: *"Zijn Brakel (Afgedamde Maas), Bovensluis,
   Stad a/h Haringvliet en Haringvlietsluis geschikt om een Maasvracht aan te toetsen, of horen
   alleen de R7-punten en Keizersveer daarvoor te worden gebruikt?"* Dat verandert welk getal
   het lab publiceert.
2. **De selectieregel voor het gepubliceerde getal.** "0 tot 26,3%" is het **maximum over 99
   schattingen**. Ik heb de selectiebias gemeten met een bootstrap over alle 99 paren
   (`92_selectie.py`, 4000 herhalingen): de bootstrapverdeling van het maximum is p05 23,5% ·
   mediaan 26,3% · p95 40,3%, en Ptot-Brakel blijft in **64%** van de herhalingen de winnaar.
   De selectiebias is dus **niet** de dominante term — dat moet ik eerlijk zeggen — maar het
   maximum is wel het instabielste kengetal dat je uit deze set kunt kiezen, en de bovenstaart
   loopt tot 40%. Nieuwe vraag aan de statistiekkant: *"hoort een stelselbevinding het maximum
   over alle punten te zijn, of het gewogen gemiddelde over de hoofdstroompunten met een
   spreiding?"*
3. **De uitschieters.** Geen vraag over de 160 reeksen met max > 10× mediaan en over de
   95,1 µg/l chroom die de kwaliteitscodefilter overleefde. *"Wat is de bedoelde betekenis van
   `KwaliteitsoordeelCode` 00/03/90, en hoort een gebruiker daarnaast zelf een uitschiertoets te
   doen?"* — dat is overigens eerder een D-vraag dan een W-vraag.
4. **Zwevend stof.** Het ontbreekt in de download en het is de verklarende variabele voor de
   halve metaalchemie (§3). Hoort in laag A en in vragenset D.

### Wat eruit kan

**W3, W7 en W8** horen niet in een vragenlijst aan een specialist maar in §6 als berekening 7,
8 en 9. Dat is geen bezuiniging op de vragenlijst maar de kern van wat dit dossier beweert te
zijn: *wat kan het lab zelf*. Nu staan er drie dingen onder "te vragen" die het lab vandaag
kan beantwoorden — en dat is precies de fout van bevinding B1, één laag hoger: een tekort van
de eigen vraag presenteren als een tekort van buiten.

---

## 8 · De fundamentele vraag

> Is "het vergunde deel verklaart X% van de gemeten concentratie" houdbaar als bovengrens, of
> is zij door de opeenstapeling van aannames zo zacht geworden dat zij beter niet als percentage
> gepubliceerd wordt?

**Als bovengrens: houdbaar. Als dít percentage: nee.** Drie afzonderlijke oordelen.

### (a) De *structuur* van de uitspraak is geldig en waardevol

`vergunde vracht / (concentratie × volume)` is een legitieme, navolgbare bovengrens, en de
uitkomst — dat de vergunde ruimte in de hoofdstroom van de Maas een klein deel van de gemeten
belasting dekt — is een echte stelselbevinding. Zij is bovendien **robuust tegen alle fouten die
ik hierboven vond**: elke correctie die ik kon narekenen duwt het getal naar **beneden**. Dat
maakt de conclusie *sterker*, niet zwakker: ruim driekwart van de belasting is in geen enkel
openbaar vergunningregister terug te vinden, en dat blijft staan of het nu 26% of 10% is.

### (b) Het *getal* 26,3% is niet houdbaar, en niet alleen door onzekerheid

Het is het maximum over 99 schattingen, op het meetpunt waar de noemer het meest vervalst is:

* 26,3% staat op **Brakel, de Afgedamde Maas** — geen hoofdstroom, R8-getijdenwater, met
  aantoonbaar 37% fosforverwijdering ten opzichte van de mengingsvloer (§2, §6);
* alleen díe correctie geeft 16,5%; met het rekenkundige jaargemiddelde in plaats van de
  mediaan 19,1%; de twee samen ruwweg **12%**;
* de hoofdstroompunten geven onafhankelijk van elkaar **13–16%**;
* en daar komen nog twee eenzijdige termen bij die naar beneden werken (benuttingsgraad,
  `is_bovenstrooms(X,X)`) en één die onbegrensd naar boven werkt in de teller (B4).

Dus: het probleem is niet dat 26,3% te precies is opgeschreven. Het probleem is dat **26,3% het
verkeerde getal is**, en dat de band 11–66% die eromheen staat die fout verbergt in plaats van
hem te laten zien. Een band die het juiste getal bevat om de verkeerde reden is geen
onzekerheidsmaat.

### (c) Wat ik zou publiceren

Niet "enkele tientallen procenten, band 10–65%" (E2's voorstel). Dat is een eerlijker vorm van
hetzelfde verkeerde getal. Wel:

> **Op de hoofdstroom van de Maas dekt de vergunde ruimte in dit register een orde van
> 10 tot 15 procent van de gemeten belasting, voor de vier stoffen waarvoor de vergelijking te
> maken is (fosfor, stikstof, kwik, molybdeen). Dat is een bovengrens: een vergunning wordt
> zelden volledig benut, en van wat wél geloosd wordt verdwijnt onderweg een deel door
> bezinking. Meer dan vier vijfde van de gemeten belasting is in geen enkel openbaar
> vergunningregister terug te vinden.**

Waarom dit beter is: het noemt **waar** het geldt (hoofdstroom), **waarvoor** (vier stoffen),
het rust op **drie onafhankelijke punten die hetzelfde zeggen** in plaats van op één maximum,
het zegt in welke **richting** de resterende onzekerheid werkt, en het legt het gewicht op de
bevinding die werkelijk houdbaar is — niet op het percentage maar op het complement.

**En één eis bij elke vorm die wordt gekozen:** publiceer bij het getal de **grondslag**
(welke grootheid uit de reeks) en de **plaats** (welk waterlichaam en welk watertype). Twee
woorden, en ze hadden de vier fouten in deze paragraaf voorkomen.

---

## Bijlage · Wat ik zou veranderen, naar effect

Ter vervanging van §8 van het dossier. "Eenzijdig" betekent: de term verandert het getal in een
bekende richting en is dus geen band.

| # | maatregel | effect op de uitkomst | kosten | bevinding |
|---|---|---|---|---|
| 1 | **Meetpunten op getijden-/overgangswater uit de toerekening halen** (`NL94_11` op grond van het eigen `ZONDER_POSITIE`-argument; `NL94_1`/`NL94_5`/`NL94_6`/`NL94_10` met een expliciet voorbehoud) | verwijdert 6 van de 10 hoogste aandelen; de kernbevinding verhuist naar de hoofdstroom | klein | nieuw (§6) |
| 2 | **Afvoerreeksen binnenhalen** via `waterinfo.rws.nl/api/nav/downloadgroups` + `/api/bulkdatadownload/post` (open, sleutelloos) | haalt de afvoerband (×2,3) weg **en** maakt het vrachtgewogen gemiddelde mogelijk | **klein**, niet groot | E2, W7 |
| 3 | **Grondslag veranderen**: `median` → vrachtgewogen jaargemiddelde (terugval rekenkundig jaargemiddelde), plus een uitschiertoets | eenzijdig; voor de topaandelen ×1,0–2,1 naar beneden | klein | nieuw (§4) |
| 4 | **Conservatieve-tracertoets** als berekening 7 (Cl tegen de Maas/Rijn-eindleden) | kwantificeert retentie; eenzijdig ×1,1–2,4 naar beneden | klein | E3, W8 |
| 5 | **Gecensureerde reeksen een label geven** + de 50%-regel voor schatters (KM/ROS onder 50%, geen getal erboven) | haalt 4645 misleidende getallen weg | klein | A1 |
| 6 | **Bovengrensuitspraak voor niet-aangetroffen stoffen** mét de RG/norm-tabel (1058 van 1513 op ≤10% van de norm) | maakt van een tekort een bevinding | klein | A1, A5, W1 |
| 7 | **CI's herzien**: niet publiceren bij een gecensureerde mediaan of n < 6, dekking als "≥95% (97,8%)", breedtestatistiek uitsplitsen (0,56 i.p.v. 0,17), blokbootstrap vanwege ρ ≈ 0,39 | maakt de gepubliceerde precisie eerlijk | klein | A2, E2 |
| 8 | **Fractieverhouding als correctiefactor** i.p.v. drempel 0,8; conditioneren op een SPM-proxy uit `Al_NVT − Al_nf` | alle 19 metalen binnen bereik i.p.v. 9 | midden | A4 |
| 9 | **`NL90_1` plaatsen** op de factsheet-voeding/lozing, alleen voor de benedenstroomse punten | 18 vergunningen binnen bereik | midden | D2 |
| 10 | **Uitschiertoets + publicatie** (160 reeksen met max > 10× mediaan; Cr 95,1 µg/l) | neemt de reden weg om de mediaan te gebruiken | klein | nieuw |
| 11 | **Teller-onzekerheid in de begroting** (B4: 599×, maximum binnen de groep) | maakt de bovengrens eerlijk eenzijdig | klein | B4, E2 |
| 12 | **De kernbevinding herformuleren** zoals in §8(c) | valse precisie én het verkeerde getal weg | nihil | E2 |

De maatregelen 1, 3, 4, 7 en 12 zijn vandaag te doen, kosten geen externe bron, en veranderen
het gepubliceerde getal van 26,3% naar iets in de orde van 13%. Dat is geen verzwakking van het
dossier maar de eerste keer dat het getal verdedigbaar is.

---

## Bijlage · Reproductie

```bash
cd /mnt/nvme/workspaces/LeefomgevingLab
R=".../scratchpad/review"
PYTHONPATH=src .venv/bin/python $R/01_lees_ruw.py          # /tmp/dq_ruw.pkl
PYTHONPATH=src .venv/bin/python $R/02_censuur_en_ci.py     # /tmp/dq_reeksen.pkl
PYTHONPATH=src .venv/bin/python $R/90_wetenschap.py        # CI-nullen, scheefheid, RG/norm
PYTHONPATH=src .venv/bin/python $R/91_mixing.py            # conservatieve-tracertoets
PYTHONPATH=src .venv/bin/python $R/92_selectie.py          # CI-breedte, autocorrelatie, bootstrap
PYTHONPATH=src .venv/bin/python $R/93_cq.py                # winter/zomer als C-Q-proxy
```

`06_vergunning.py` faalt in deze omgeving op `FileNotFoundError: src/core/config.yaml` —
`config.py` leidt het pad af uit `__file__` (`parent.parent.parent / "core" / "config.yaml"`),
wat met `PYTHONPATH=src` op `src/core/` uitkomt. Zet `GELUIDSMETER_CONFIG_PATH=core/config.yaml`
voor dat script. De cijfers van B2/B4/B5 in het dossier heb ik daarom **niet** zelf
gereproduceerd; alle overige wel.
