# Review datakwaliteitsdossier Maas — perspectief toezicht/handhaving waterkwaliteit

**Reviewer:** toezichthouder/handhaver waterkwaliteit (VTH, inspectievoorbereiding,
bewijsvoering, LHSO). **Gereviewd:** `docs/datakwaliteitsdossier-maas.md` v1, 4-12-2026, plus
de code die eronder hangt. **Datum:** 4 december 2026.

Alles wat ik hieronder als getal noem heb ik zelf gemeten op de bestanden in
`/mnt/nvme/geluidsmeter/data/external/wkp/` met de echte modules van dit lab
(`toezicht.context.toetsing` → `overschrijdingen` → `signalen.regel_norm_overschreden_bovenstrooms`).
De scripts staan in de scratchpad van deze sessie.

---

## 0. Eén zin vooraf, want zij bepaalt de hele review

Het dossier is een eerlijk en ongewoon goed stuk werk, maar het heeft een **blinde vlek die
precies op mijn werkplek ligt**: het beschrijft de datakwaliteit van de *presentatie* en laat
de *beslissingsketen* onaangeroerd. Elke bevinding in §2 (laag A, de meetdata) wordt
geformuleerd als "er staat een misleidend getal op de pagina". Geen van de bevindingen volgt
dat getal naar waar het mij raakt: `doelen.toets()` → `context.overschrijdingen()` →
`signalen.regel_norm_overschreden_bovenstrooms` en `regel_stof_buiten_register`. Dat zijn de
twee signalen op `/toezicht` waarmee ik beslis waar ik heen ga.

**Gemeten gevolg:** van de 108 overschrijdingen die dit lab vandaag landelijk afleidt rust
**54% op een gecensureerde reeks** en **31% (34 stuks) op een reeks waarin élke meting een
rapportagegrens is** — "norm overschreden" waar nooit iets is aangetroffen. Op de tien
plaatsbare Maas-waterlichamen, dus precies de set die de signalen gebruikt:

| | aantal |
|---|---|
| overschrijdingen | 28 |
| zonder enige censurering in de reeks | 12 (43%) |
| volledig gecensureerd (100% < rapportagegrens) | **6 (21%)** |
| marge boven de norm kleiner dan de eigen CI-breedte bij n=13 (17%) | **10 (36%)** |
| **overblijvend: ongecensureerd én marge > 17%** | **5 (18%)** |

Dat is het getal dat in dit dossier hoort te staan en er niet staat.

---

## 1. Bruikbaarheid van de signalen — antwoord op T1 en T4

### T1 · Welke van de drie formuleringen is bruikbaar?

Geen van de drie. De vraag is verkeerd gesteld, en dat is zelf een bevinding.

(a) "het vergunde deel verklaart 21% van de meting", (b) "21%, met een 95%-band van 6 tot 32%"
en (c) "in de orde van een vijfde" verschillen alleen in **precisie**. Ik kies dan (c), want
(a) is onverdedigbaar in een hoorzitting en (b) suggereert dat de steekproefonzekerheid de
dominante term is terwijl het dossier zelf in E2 schrijft dat de jaarafvoer dat is (en de
benuttingsgraad, die tussen 0 en 100% ligt).

Maar wat ik nodig heb is geen percentage in een andere jas. Het is een **andere grootheid**:

> "Deze vergunning begrenst stof X. Op het eerstvolgende meetpunt benedenstrooms is X
> gemeten/niet gemeten. De gemeten waarde is wél/niet tegen de norm te leggen. Het vergunde
> maximum is van dezelfde orde als / twee orden kleiner dan de gemeten vracht."

Een orde-van-grootte-uitspraak met de **toetsbaarheid** ernaast is bruikbaar. Een percentage
met één decimaal is niet bruikbaar en wordt bovendien tegen me gebruikt: de eerste vraag van
elke advocaat is "waar komt die 26,3 vandaan", en het antwoord is een labconstante
(`service.DEBIET_M3_S`) plus een mediaan van 13 waarden.

**Wat dit in de code verandert.** `/maaskaart` en `/kmg` publiceren vandaag
`aandeel_pct` met twee decimalen (gemeten: 899 rijen met een waarde, **100** daarvan niet-nul —
het dossier schrijft op één plek "99" en één regel later "100 van de 100"; dat hoort in een
dossier over natellen gelijk te zijn). Mijn voorstel: `aandeel_pct` vervangen door
`aandeel_orde` met vier banden (`< 1%`, `enkele procenten`, `tien tot dertig procent`,
`> 30%`) en het ruwe percentage alleen in de API laten staan voor wie doorklikt. De pagina
bewéért dan niet meer wat zij niet kan dragen.

### T4 · Bij welke bandbreedte houdt een signaal op bruikbaar te zijn?

Dit is de scherpste vraag in het dossier en ik geef een harde grens, want een zachte grens
wordt een smaakkwestie.

**Mijn drempel is niet de bandbreedte van het percentage maar de verhouding
marge-tot-de-norm ÷ onzekerheid-op-de-meting.** Een signaal is bruikbaar als de gemeten
waarde de norm met méér overschrijdt dan de onzekerheid op die waarde. Concreet, in drie
regels die ik in `context.overschrijdingen()` wil zien:

1. **Volledig gecensureerd (`onder_rapportagegrens == n`): geen signaal, nooit.** De waarde is
   de detectiegrens van het lab. Op de Maas verdwijnen hiermee 6 van de 28 overschrijdingen,
   waaronder alle vijf van Stevensweert. Dit kost me niets en haalt het grootste
   vals-positieve blok weg.
2. **Marge < de relatieve 95%-CI van de reeks: signaal op `laag`, met de marge erbij.** Niet
   onderdrukken, want een structureel grensgeval is interessant, maar nooit `hoog`. Kobalt bij
   de Haringvlietsluis staat **0,2%** boven de norm (0,200385 tegen 0,2) bij n=13. Dat is geen
   overschrijding, dat is een afronding, en vandaag levert het een signaal met zwaarte `hoog`.
3. **Deels gecensureerd (`0 < onder_rapportagegrens < n`): signaal mag, maar nooit boven
   `midden`, en de censureringsgraad staat in het bewijs.** 10 van de 28 Maas-overschrijdingen
   vallen hier; chryseen bij Belfeld rust op 7 van de 13 waarden als rapportagegrens.

**Waar ik zou zeggen "ga eerst vaker meten" in plaats van "ga kijken":** zodra de reeks
volledig gecensureerd is **óf** n < 12 **óf** de marge kleiner is dan de CI-breedte. Dat zijn
op de Maas 10+ van de 28; omgekeerd: bij de 5 die overblijven (benzo(ghi)peryleen ×3 met
marges van 137–222%, tributyltin 35%, benzo(k)fluorantheen 18%) ga ik kijken, en die gaan
alle vijf over stoffen die geen enkele vergunning in dit register noemt. Dat is een
beleidsbevinding, geen inspectieaanleiding — en dat verschil moet het signaal zélf maken.

### De verborgen killer: het signaal discrimineert vandaag niet

Dit is mijn belangrijkste bevinding en zij staat nergens in het dossier. Ik heb
`regel_norm_overschreden_bovenstrooms` op elk waterlichaam in `STROOMVOLGORDE` gedraaid:

| waterlichaam | omvang vandaag | zwaarte | na censuur- + ruisfilter |
|---|---|---|---|
| Bovenmaas | 14 | **hoog** | 3 |
| Grensmaas | 13 | **hoog** | 3 |
| Julianakanaal | 9 | **hoog** | 3 |
| Zandmaas | 9 | **hoog** | 3 |
| Bedijkte Maas | 9 | **hoog** | 3 |
| Beneden Maas | 9 | **hoog** | 3 |
| Bergsche Maas | 9 | **hoog** | 3 |
| Brabantse Biesbosch | 7 | **hoog** | 3 |
| Haringvliet-oost | 7 | **hoog** | 3 |
| Haringvliet-west | 3 | **hoog** | **0** |

**Tien van de tien waterlichamen krijgen `zwaarte = hoog`.** Drempel 1 in `DREMPELS`, en er is
altijd minstens één overschrijding benedenstrooms. Dus élke van de 44 plaatsbare vergunningen
krijgt dit signaal op `hoog`, en een signaal dat op 44 van de 44 even zwaar vuurt
onderscheidt niets. Dat is letterlijk de `wasstraat.op_orde`-fout die CLAUDE.md twee keer
optekent (en de `onvoldoende_bewijs`-fout van `/vth-agent`, waar 69 van de 69 dezelfde status
kregen), nu voor de derde keer — en deze keer in het signaal waarmee ik mijn werkvoorraad
sorteer.

Na de drie filters uit T4 wordt de verdeling 3/3/3/3/3/3/3/3/3/**0**. Nog steeds vlak, maar
Haringvliet-west valt eruit en dat is winst: er is dan één waterlichaam waar het signaal
zwijgt, dus het signaal zégt weer iets.

**Minimale code-ingreep, in volgorde van opbrengst:**
- `context.overschrijdingen()`: de censureringsgraad meenemen in de rij (`onder_rapportagegrens`,
  `n`, `marge_pct`) en volledig gecensureerde rijen eruit gooien — of beter: doorgeven met
  `toetsbaar: False`, zodat de weigering zichtbaar is in plaats van stil.
- `signalen.DREMPELS["norm_overschreden_bovenstrooms"]` van 1 naar 3, en `zwaarte()` laten
  rekenen met het aantal **harde** stoffen in plaats van alle stoffen.
- `signalen._signaal` een veld `onderbouwing` geven: `hard` / `grensgeval` / `rapportagegrens`.

---

## 2. Bevinding A1 — 53% van de gemeten waarden is een rapportagegrens

**Het dossier heeft de meting goed en de diagnose fout.**

Wat ik in de code vond: `onder_rapportagegrens` wordt wél per reeks geteld
(`scripts/13_fetch_wkp_metingen.py` r. 185) en wordt op precies **één** plek gebruikt — een
tabelcel in `src/leefomgevinglab/static/kmg.html` r. 542, met zelfs een eerlijke zin eronder:
*"zulke waarden gaan hier op hun nominale waarde mee in de mediaan en het maximum"*.
`grep -rn "onder_rapportagegrens" src/` geeft twee hits, beide in die ene tabel.

Dus: de presentatie is al eerlijk, de **beslissingsketen weet er niets van**. `doelen.toets()`
en `doelen.chemisch()` kijken nergens naar het veld; zij vergelijken `jaargemiddelde` of
`zomergemiddelde` met de norm, ongeacht of dat getal een concentratie of een labeigenschap is.
A1 beschrijft dat als een presentatiefout ("dit lab zette 'Wat is gemeten? 0,003 µg/l' op de
pagina") en §8 maatregel 1 repareert dan ook de presentatie. Dat laat de 34 fantoom-
overschrijdingen landelijk en 6 op de Maas volledig staan.

**Is "niet aangetroffen boven 0,003 µg/l" bruikbaar of ruis?** Bruikbaar, en wel om drie
redenen die je uit elkaar moet houden:

1. **Als bewijs van naleving: nee, tenzij de grens onder de norm ligt.** Een non-detect bij een
   grens die ruim onder de norm ligt is het sterkste bewijs dat een inspecteur kan krijgen —
   sterker dan een meting, want er is niets te betwisten. Dat is géén ruis.
2. **Als bewijs van overtreding: nooit.** Een "<"-waarde is een bovengrens. Dat is geen
   bewijsmiddel; het is het tegendeel.
3. **Als bevinding over het meetnet: zeer bruikbaar, en dat ontbreekt.** 3461 reeksen waarin
   nooit iets is aangetroffen is een uitspraak over wat RWS kán zien.

**Waar ik het in de code wil hebben.** Het dossier vraagt in §6 berekening 1 en 2 om
censureringsstatus en betrouwbaarheidsintervallen, en §8 noemt de kosten "klein". **Dat is
onjuist en het is belangrijk dat het dossier dat corrigeert**: `metingen_2025.json` draagt per
reeks alleen aggregaten (`n`, `mediaan`, `maximum`, `jaargemiddelde`, `zomergemiddelde`,
`onder_rapportagegrens`) en **geen losse waarden en geen limietsymbool per waarde**. Daarmee is
niet te bepalen óf de mediaan zelf gecensureerd is (een "<"-waarde hoeft niet de laagste te
zijn), en een exact binomiaal interval op de mediaan vraagt de ordestatistieken X₍ₖ₎ die er
niet zijn. Beide berekeningen vereisen dus een wijziging in `scripts/13` plus een
**herverdichting van de 142 MB CSV, en daarmee een herberekening van elk gepubliceerd getal** —
precies de operatie die eerder de reeks 14% → 28,5% → 21,5% opleverde. Dat is niet duur, maar
het is ook niet "klein", en het hoort met die prijs in §8.

Concreet voorstel voor `scripts/13`: per reeks naast de aggregaten meenemen
(a) `censuur_mediaan: bool` (uit de gesorteerde reeks mét limietsymbool),
(b) `rg_max`: de hoogste gecensureerde waarde (dat is wat berekening 5 nodig heeft), en
(c) `ci95: [lo, hi]` op de mediaan, berekend tijdens de verdichting zodat de losse waarden
nergens de repo of een JSON in hoeven. Drie extra velden, bounded, en §6-1/2/5 worden er
alle drie uitvoerbaar van.

---

## 3. Bevinding A5 — 38 paren waar de rapportagegrens boven de norm ligt

**Dit is de belangrijkste bevinding van het hele dossier en zij staat op de verkeerde plek,
met de verkeerde strekking.**

Het dossier noemt dit "een ontwerpeigenschap van het meetnet" die de toetsing "onbeslisbaar"
maakt, "in beide richtingen". Dat is correct en te zacht. Wat er vandaag feitelijk gebeurt is
dat die 38 paren **actief signalen produceren**, want `ruimte = norm − waarde < 0` is waar
zodra de rapportagegrens boven de norm ligt. Gemeten, op precies de vijf stoffen die het
dossier bij Stevensweert noemt:

| meetpunt | stof | < RG | n | getoetst | norm | "marge" |
|---|---|---|---|---|---|---|
| Stevensweert | methylpirimifos | 10 | 10 | 0,001 | 0,0005 | 100% |
| Stevensweert | ethylazinfos | 10 | 10 | 0,002 | 0,0011 | 82% |
| Stevensweert | dichloorvos | 10 | 10 | 0,001 | 0,0006 | 67% |
| Stevensweert | irgarol | 9 | 9 | 0,00322 | 0,0025 | 29% |
| Stevensweert | hexachloorbutadieen | 8 | 8 | 0,00113 | 0,00055 | 105% |

Vijf van de zes overschrijdingen bij Stevensweert zijn de rapportagegrens van het lab. Zij
gaan vandaag als `t:Overschrijding` de toezichtgraaf in, voeden
`norm_overschreden_bovenstrooms` voor elke vergunning op Bovenmaas en Grensmaas, en zijn via
`/toezicht` en de vraagweg bevraagbaar als feit. **Dat is het duurste soort fout dat deze laag
kan maken**: een inspecteur die op dit signaal afgaat, gaat kijken naar een stof die nooit is
aangetroffen.

### Koppel ik dit terug, en aan wie?

Ja, en dit is het enige punt in het hele dossier waar ik zonder voorbehoud zeg: dit is een
echte, publiceerbare bevinding, en zij is beter dan wat ik zelf in handen heb.

- **Aan wie:** niet aan "de bronhouder" in het algemeen. Drie adressen, drie verschillende
  boodschappen. (1) **Informatiehuis Water** als beheerder van het Waterkwaliteitsportaal en
  de Aquo-standaard, voor de vraag of de combinatie (norm, rapportagegrens) ergens
  gesignaleerd wordt. (2) **Rijkswaterstaat/WVL** als eigenaar van het meetnet en opdrachtgever
  van het lab, want de rapportagegrens is een inkoopeis in een laboratoriumcontract — dat is
  de knop waaraan gedraaid kan worden. (3) **Het KRW-toetsingsspoor** (de
  stroomgebiedbeheerplannen), want een stof die per ontwerp onbeslisbaar is hoort niet
  stilzwijgend als "voldoet" of "voldoet niet" in een toestandsbeoordeling te belanden.
- **Wat ik ermee doe in de praktijk:** dit is géén handhavingsdossier. Het is een
  verantwoordingsbevinding en zij heeft precies daar waarde. Mijn eigen ervaring is dat
  "wij kunnen dit niet meten" nooit als bevinding naar boven gaat, omdat er geen rij in geen
  systeem is waar het in past. Dat dit lab die rij kan maken, is de sterkste
  bestaansrechtvaardiging in het hele dossier.
- **Wat het níet is:** een vrijbrief. "De norm is onbeslisbaar" betekent niet dat de lozing mag.
  Bij een stof zonder bruikbare meting valt het toezicht terug op het voorschrift zelf en op
  de bedrijfsmeting in het effluent — waar de rapportagegrens doorgaans véél lager is, omdat
  de concentratie hoger is. Dat is een belangrijke nuance die het dossier niet maakt: de
  onbeslisbaarheid zit in het **watersysteem**meetnet, niet in de controleerbaarheid van de
  vergunning. `/toezicht` zou bij zo'n stof moeten zeggen "val terug op de effluentmeting van
  de lozer", en dat is een handelingsperspectief in plaats van een klacht.

**Codepunt.** §8 maatregel 6 ("rapportagegrens tegen de norm als signaal publiceren", effect
*midden*, kosten *klein*) staat te laag. Dit is bij mij **maatregel 1**, want hij is
tegelijkertijd (a) een nieuw en uniek signaal en (b) de poort die de vals-positieven
tegenhoudt. Eén berekening, twee opbrengsten.

---

## 4. Bevinding D2 — 36% van het register doet niet mee

**Vraag:** is een model dat een derde van het register niet ziet erger dan geen model?

**Antwoord: nee, maar wél in de huidige vorm, en om een reden die het dossier niet noemt.**

Dat een model onvolledig is, is normaal. Elk instrument dat ik gebruik is onvolledig; ik wil
weten *waar* de rand zit. Dit lab heeft dat machinaal goed geregeld:
`toerekening.reden_niet_bovenstrooms()` onderscheidt netjes vier gevallen (geen waterlichaam /
benedenstrooms / in het gebied maar onplaatsbaar / buiten het gebied) en `ZONDER_POSITIE`
draagt per waterlichaam de reden in woorden. `/kmg` toont dat ook, als dim-regel: *"25 van de
69 vergunningen uit het register staan in geen enkele band: …"*. Dat is precies goed.

**Maar het signaalgedrag is omgekeerd aan wat ik nodig heb.** `regel_norm_overschreden_bovenstrooms`
begint met `if not waterlichaam: return []`. Dus:

- 44 vergunningen mét plaatsbaar waterlichaam → signaal, zwaarte `hoog` (alle 44, zie §1);
- 18 op `NL90_1` + 7 zonder waterlichaam = **25 vergunningen → geen signaal**.

Voor een inspecteur die zijn werkvoorraad op signaalzwaarte sorteert, zakken die 25 naar de
bodem van de lijst. **Het model geeft de vergunningen die het niet kan zien een schoner
voorkomen dan de vergunningen die het wél ziet.** Dat is erger dan onvolledig: dat is
systematisch misleidend in één richting, en de richting is de verkeerde. Het dossier noemt
als kosten van D2 "twee stoffen (antimoon en titaan) nergens zichtbaar". De werkelijke kosten
zijn 18 lozers op de Limburgse en Brabantse kanalen die er ongesignaleerd uitkomen, Sappi
Maastricht daaronder.

### Hoe wil ik dat de pagina dit toont?

Niet als voetnoot. Drie concrete eisen:

1. **Een vierde status naast de zwaarten, niet erbinnen.** `/toezicht` en `/maaskaart` moeten
   per vergunning `buiten_model: true` met de reden kunnen dragen, en die vergunningen moeten
   in de kiezer en op de kaart **een eigen groep** vormen — "niet beoordeeld" — en niet onderaan
   een lijst van beoordeelde vergunningen. Afwezigheid van een signaal mag nooit op dezelfde
   as liggen als een laag signaal. Dit lab weet dat al (`GROEPEN` in `maaskaart.py` houdt
   `onbegrensd` en `onvergelijkbaar` juist daarom apart); dezelfde discipline hoort hier.
2. **De reden moet handelingsperspectief dragen, niet alleen een oorzaak.** `ZONDER_POSITIE["NL90_1"]`
   zegt vandaag *"gevoed vanuit de Maas op meerdere punten en lozend op meerdere punten terug;
   zonder stroomschema niet te plaatsen"*. Dat is eerlijk en voor mij nutteloos. Wat ik eruit
   wil lezen: *"deze lozing is niet aan een meetpunt te koppelen; voor toezicht betekent dat
   terugvallen op de effluentmeting van de lozer"*. Dezelfde informatie, met een volgende stap.
3. **Het getal hoort op `/maaskaart` zelf.** De kaart draagt vier lagen en een
   `GRONDSLAG`-tabel die precies hiervoor is gemaakt. Een vijfde regel in die tabel —
   *"36% van de mag-laag doet aan de paarse laag niet mee"* — kost niets en is de eerlijkste
   zin op de hele pagina. Vandaag staat dat alleen op `/kmg`, en dan nog dim.

**En een harde regel die ik erbij zou willen:** als de 18 vergunningen op `NL90_1` ooit
geplaatst worden (maatregel 7, afhankelijk van vraag W6), moet de plaatsing een eigen
`GROND`-waarde krijgen die zegt dat zij een labkeuze is. Doe dat niet, en dan verdwijnt een
derde van de onzekerheid uit het beeld zonder dat zij verdwenen is. Dat is precies het patroon
waar dit hele dossier over gaat.

---

## 5. Bevinding B9 — de indirecte lozing

**Hoe groot is het probleem in de praktijk? Groter dan dit dossier kan laten zien, en het
dossier onderschat het in één specifiek opzicht.**

De zeven zuiveringen in het register begrenzen vijf grootheden (BZV-ATU, CZV, zwevende stof,
P-totaal, N-totaal). Dat is de correcte meting en het is ook precies wat je zou verwachten:
een rwzi-lozingsvergunning is historisch op zuiveringsrendement geschreven, niet op
stofidentiteit. Het gevolg is dat **de hele route waarlangs industriële ZZS en metalen het
oppervlaktewater bereiken, in dit register nul voorschriften heeft**.

Waar het dossier het onderschat: het presenteert B9 als een registratiegat. In de praktijk is
het ook een **bevoegdheidsgat**, en dat maakt het veel hardnekkiger. De indirecte lozer heeft
een milieubelastende activiteit onder bevoegd gezag van de provincie of gemeente (uitgevoerd
door een omgevingsdienst); de rwzi heeft een watervergunning bij het waterschap of RWS; en de
waterkwaliteitsnorm waaraan het resultaat wordt getoetst hoort bij de waterbeheerder. Drie
bevoegde gezagen, drie systemen, geen koppelvlak — precies de knip die `/lozing` beschrijft.
Het dossier verwijst daar niet naar en zou dat wel moeten, want daar staat het mechanisme al
uitgewerkt.

**Hoe kom ik er nu achter? Vier routes, alle vier slecht, en ik gebruik ze in deze volgorde:**

1. **De rwzi-influentmeting.** Het waterschap meet zijn eigen influent, soms per
   aanvoergebied. Een piek in zink of een ZZS in het influent is het enige harde signaal dat
   bestaat. Het is niet openbaar en het is niet herleidbaar tot een lozer zonder
   tracé-onderzoek (stroomopwaarts bemonsteren in het riool, put voor put).
2. **De vergunning/maatwerkvoorschriften van de indirecte lozer zelf**, bij de omgevingsdienst.
   Die bestaat vaak wél en bevat vaak wél een stofspecifieke eis. Hij zit in het VTH-systeem
   van de omgevingsdienst en is in het bronnenregister van dit lab `restricted`.
3. **Het e-MJV / E-PRTR.** Boven de Europese drempel rapporteert een bedrijf zijn lozing
   "naar water" én "naar riool" apart. Dat is de enige **openbare** bron die de indirecte route
   als zodanig benoemt. Het dossier gebruikt E-PRTR al (`kmg.koppeling`, 96 meldingen, 30
   inrichtingen) maar vraagt nergens of daarin "overdracht naar afvalwater" voorkomt. **Dat is
   de meest concrete gemiste kans in dit dossier.** E-PRTR heeft voor dit doel een eigen
   grootheid; als die in de Maas-set gevuld is, dan is de indirecte route voor de grote lozers
   openbaar zichtbaar, en dan is B9 niet "niet te dichten met openbare bronnen" maar
   "gedeeltelijk te dichten, boven de drempel". Dat zou ik nakijken voordat §9 opschrijft dat
   het niet kan.
4. **Een klacht of een incident.** In de praktijk de meest voorkomende route, en dat is precies
   het probleem.

**Codepunt.** B9 krijgt een regel toegevoegd die de E-PRTR-overdrachtsgrootheid nakijkt, en §9
("niet te dichten met openbare bronnen") wordt pas geschreven als die uitkomst er is. Verder:
`vragen.vraag_indirecte_route` bestaat al in `vthagent` — die zou de rwzi-naam en het
aanvoergebied moeten noemen in plaats van alleen de vraag te stellen, zodat ik weet bij welk
waterschap ik aanklop.

---

## 6. De vragenset T in §7 — zijn dit de juiste zes vragen?

Vier van de zes zijn goed gesteld (T1, T2, T4, T5). T3 is geen vraag maar een
prioriteringsverzoek en hoort in §8. T6 is te vaag ("komt het voor dat…") om iets te
veranderen — en §7 belooft expliciet dat elke vraag iets in de code verandert; bij T6 staat
dan ook als enige géén *"Verandert:"*-regel. Dat is een gat in de eigen vorm.

**Wat mist, in volgorde van belang:**

**T7 · Welk van deze signalen kan ooit in een bewijsmiddel terechtkomen, en welk is alleen
sturingsinformatie?** Dit is de vraag die mijn vak van dit lab onderscheidt en zij staat er
niet. Voor mij vallen de elf signaalregels in twee groepen die niets met papier/werkelijkheid
of bevinding/voorbehoud te maken hebben:
- **Sturend** (bepaalt waar ik heen ga, hoeft niet te kloppen om nuttig te zijn):
  `norm_overschreden_bovenstrooms`, `stof_buiten_register`, `vracht_onbepaald`,
  `niet_in_referentie`, `vervallen_code`.
- **Potentieel bewijsmateriaal** (gaat over de rechtsgeldigheid van de eis zelf, en moet dus
  per rij herleidbaar zijn tot de bron): `verlopen_voorschrift`, `meerdere_grenswaarden`,
  `geen_geldigheidsduur`, `vergunning_niet_te_vinden`.
Die tweede groep is juridisch gevaarlijk: `verlopen_voorschrift` zegt dat een grenswaarde niet
meer geldt, en bij drie vestigingen (Solvay, Johnson Matthey, een RWZI) dat er **geen enkele
geldende eis meer is**. Als dat klopt is het een handhavingsgat van de eerste orde; als het
niet klopt — en het rust op `Eind_datum_geldig` uit de Atlas, een tekstveld waarvan 162 van
782 rijen gevuld zijn, zonder de onderliggende besluiten (alle 61 documentlinks geven 404) —
dan is het een beschuldiging op een registratieartefact. Dit lab heeft de twee niet
onderscheiden en de pagina presenteert ze in één lijst.
*Verandert:* een veld `bewijskracht` (`sturend` / `herleidbaar`) per `Regel`, afgeleid uit één
frozenset zoals `_WERKELIJKHEID_REGELS`, en een derde as op de pagina.

**T8 · Welke terugval heb ik als de watersysteemmeting een stof niet kan zien?** Zie §3: het
antwoord is de effluentmeting van de lozer, en die staat in geen enkele bron van dit lab. De
vraag hoort gesteld omdat het antwoord bepaalt of A5 een doodlopend eind is of een
doorverwijzing.

**T9 · Hoe oud mag een signaal zijn?** A6 constateert dat de meetlaag een handmatige
momentopname is (meetjaar 2025, opgehaald 1 oktober 2026) en §9 noemt dat "bewust open". Voor
mij is het niet open maar beslissend: een signaal uit een meetjaar dat afgesloten is hoort
een **leeftijd** te dragen, net zoals de toezichtgraaf dat al doet
(`graaf_max_ouderdom_dagen`, standaard 7, met een rode waarschuwing). Dat mechanisme bestaat
al en is op de meetset niet toegepast.

**Welke vraag zou een toezichthouder niet kunnen beantwoorden?** T2, en dat is het eerlijke
antwoord. "Is een onvolledig model erger dan geen model" is geen toezichtvraag maar een
ontwerpvraag; ik kan hem alleen beantwoorden als ik weet hoe het model mijn **sortering**
beïnvloedt, en dat staat niet in de vraag (zie §4: het effect is dat de onzichtbare 25
schoner lijken). De vraag moet herformuleerd: *"als 25 van de 69 vergunningen geen
werkelijkheidssignaal kunnen krijgen, moeten zij dan bovenaan of onderaan uw werkvoorraad
staan?"* Dán kan ik hem beantwoorden, en mijn antwoord is: bovenaan, in een eigen groep.

Verder nog twee kleine dingen die ik als vakgenoot zou terugkaatsen op T5: de vraag luidt
"terugkoppelen of ermee leven", en dat is een vals dilemma. Het derde antwoord — en in de
praktijk het enige realistische — is *"terugkoppelen én intussen de toetsing voor die
combinatie opschorten"*. Dat tweede deel is de code-wijziging; het eerste is een brief.

---

## 7. Prioritering — klopt de rangorde van §8?

Niet helemaal. Twee maatregelen staan te laag en één te hoog. Mijn rangorde, met de reden
erbij:

| mijn # | §8 # | maatregel | waarom hier |
|---|---|---|---|
| **1** | 6 | **Rapportagegrens tegen de norm, als gate én als signaal** | Levert twee dingen voor één berekening: een uniek nieuw signaal (A5) én de poort die 6 van de 28 Maas-overschrijdingen tegenhoudt. In §8 staat dit op *midden/klein* en dat is te laag. |
| **2** | — | **Censureringsgate in `context.overschrijdingen()`** | Staat niet in §8 omdat A1 als presentatieprobleem is geframed. Zonder deze gate blijft 54% van de overschrijdingen op gecensureerde reeksen rusten. |
| **3** | — | **Drempel en zwaarte van `norm_overschreden_bovenstrooms`** | Staat niet in §8. Vandaag `hoog` op 44 van 44 vergunningen: nul onderscheidend vermogen in het signaal waarmee ik sorteer. |
| **4** | 3 | Kernbevinding zonder decimaal | Goedkoop, waar, en haalt de valse precisie weg. Blijft hoog. |
| **5** | 1 | Gecensureerde reeksen een label in plaats van een getal | Terecht belangrijk, maar **presentatie**; mijn 2 is dezelfde bevinding op de plek waar zij mij raakt. In §8 staan die twee ten onrechte als één. |
| **6** | 2 | Betrouwbaarheidsinterval bij elk getal | Goed, maar kosten "klein" is onjuist (zie §2: vereist herverdichting van 142 MB en herberekening van elk gepubliceerd getal). |
| **7** | 7 | De 18 vergunningen op `NL90_1` plaatsen | Grote dekkingswinst, maar afhankelijk van een extern antwoord (W6) **en** risicovol: plaatsen zonder `GROND`-markering ruilt zichtbare onzekerheid voor onzichtbare. |
| **8** | 4 | Fractieonderscheid stofspecifiek | Vakkundig het mooiste stuk van het dossier (A4, de geochemische ordening reproduceert zichzelf) en voor mij het minst dringend: het vergroot de **dekking** van een model waarvan de **betrouwbaarheid** eerst op orde moet. Dekking vóór betrouwbaarheid verbeteren maakt een onbetrouwbaar model groter. |
| **9** | 5 | Interne consistentietoets vergunning publiceren | Goed signaal, bestaat al als `meerdere_grenswaarden`; dit is vooral publiceren. |
| **10** | 8 | Afvoerreeksen binnenhalen | Haalt de dominante onzekerheidsterm weg maar is groot werk, en de uitkomst is een scherper percentage — iets wat ik volgens T1 niet eens wil. |

**De verschuiving in één zin:** §8 is gerangschikt naar *hoeveel misleidende getallen
verdwijnen van de pagina*. Ik rangschik naar *hoeveel verkeerde inspectiebezoeken verdwijnen*.
De eerste drie van mijn lijst zijn samen minder werk dan maatregel 4 alleen en veranderen het
enige dat voor mij telt: welke vergunning bovenaan mijn lijst staat.

---

## 8. Kleine bevindingen die ik onder ogen kreeg

Niet van toezichtbelang, maar dit lab rekent stale beweringen zelf tot de ernstigste soort
defect, dus:

1. **`signalen.py` zegt "tien signaalregels" en "Zeven regels hebben aan de vergunning zelf
   genoeg"; het zijn er elf en acht.** `REGELS` draagt 11 items, `_WERKELIJKHEID_REGELS` 3. De
   moduledocstring somt de papierregels op en laat `verlopen_voorschrift` weg — de regel die
   in november juist is toegevoegd. Geen test bewaakt de telling (`grep` op
   `len(signalen.REGELS)` in `tests/` geeft niets), terwijl `/onderwater` zijn aantallen uit
   deze constanten afleidt en dus correct is: de **code** klopt en de **docstring** liegt. Dat
   is het patroon dat CLAUDE.md zes keer optekent.
2. **"99 gepubliceerde aandelen" en "90 van de 100" in dezelfde alinea (E2).** Gemeten in
   `kmg_overzicht.json`: 899 rijen met een `aandeel_pct`, waarvan **100** niet-nul. In een
   dossier waarvan de stelling is dat elk getal na te tellen hoort te zijn, is dit de
   pijnlijkste soort tikfout.
3. **E4 ("nergens staat een onzekerheid") is niet waar.** `/kmg` toont per reeks `n`, een kolom
   `< rapportagegrens` én de zin dat zulke waarden nominaal meegaan in de mediaan
   (`static/kmg.html` r. 528–552). De juiste bevinding is scherper én erger: *de onzekerheid
   staat op de pagina en nergens in de beslissing.*
4. **De LHSO-interventiematrix (`ketenkern/lhso.py`) wordt door `toezicht/` niet gebruikt.**
   `grep -rn lhso src/leefomgevinglab/usecases/toezicht/` geeft nul hits. Dat is verdedigbaar
   (een signaal is geen overtreding, dus er valt niets in de matrix te zetten), maar het
   betekent dat de keten van signaal naar interventie nergens is doorgedacht. Als het dossier
   ooit een §10 krijgt, hoort daar: *welk signaal, aangevuld met welk bewijs, bereikt welke
   rij van de interventiematrix?* Dat is de vraag die een handhaver als eerste stelt.
5. **`vthagent` stelt tien vragen en geen daarvan gaat over de meting.** `VRAAGREGELS` bevraagt
   uitsluitend de vergunningkant (einddatum, fractie, debiet, stofidentiteit, document,
   kenmerk, waterlichaam, indirecte route, meetperiode, vervangend besluit). Er is geen vraag
   "is deze stof op dit punt überhaupt detecteerbaar onder de norm?" (A5), geen vraag "op
   hoeveel metingen rust dit oordeel?" (A2) en geen vraag "is deze meting een
   rapportagegrens?" (A1). Voor een agent die **inspectievoorbereiding** als kernproduct heeft,
   is dat de verkeerde asymmetrie: hij ondervraagt het papier en neemt de werkelijkheid op haar
   woord. Twee nieuwe regels, `vraag_toetsbaarheid` (blokkeert *de geldende norm*) en
   `vraag_meetdichtheid` (blokkeert *de vergelijkbaarheid*), repareren dat met de machinerie die
   er al staat.

---

## 9. Oordeel

**Zijn deze signalen bruikbaar voor inspectievoorbereiding? Ja — maar vandaag niet, en de
reparatie is klein.**

Bruikbaar, omdat de signalen deterministisch zijn, elk bewijs bij zich dragen, tot een regel
en een bronrij herleidbaar zijn, en omdat drie van de elf dingen zien die ik uit mijn eigen
systemen niet kan halen (`verlopen_voorschrift`, `stof_buiten_register`, en de A5-toets zodra
die bestaat). Dat is meer dan ik van een openbare-bronnenanalyse verwacht had.

Niet vandaag, omdat het signaal waarmee ik zou sorteren
(`norm_overschreden_bovenstrooms`) op 44 van de 44 plaatsbare vergunningen `hoog` staat, 54%
van zijn onderbouwing uit gecensureerde reeksen haalt, 21% uit reeksen waarin nooit iets is
aangetroffen, en de 25 vergunningen die het model niet kan plaatsen stilzwijgend schoonpraat.
Een werkvoorraad die zo gesorteerd is, is een willekeurige werkvoorraad met een stempel
erop — en dat is gevaarlijker dan geen sortering, want ik vertrouw erop.

De drie ingrepen die dat omdraaien (censureringsgate, A5-gate, drempel van 1 naar 3) zitten
samen in twee functies — `context.overschrijdingen()` en `signalen.DREMPELS`/`zwaarte()` — en
vragen drie extra velden in `scripts/13`. Dat is minder werk dan maatregel 4 uit §8 en het
raakt het enige dat voor mijn vak telt.

Het dossier zelf is beter dan de meeste interne kwaliteitsanalyses die ik ken, om één reden
die het expliciet maakt: het meet in plaats van te vermoeden, en het noemt de eigen fouten
eerst. De blinde vlek is navenant specifiek — het heeft de datakwaliteit van de **publicatie**
onderzocht en die van de **beslissing** niet. Dat is één §2bis groot, en de meetgegevens
liggen er al.
