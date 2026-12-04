# Review datakwaliteitsdossier Maas — perspectief datakwaliteit & informatiemodellen water

**Reviewer:** specialist datakwaliteit en informatiemodellen waterdomein (Aquo, IM Metingen,
meetnetbeheer, IHW, DQ-dimensies).
**Gereviewd:** `docs/datakwaliteitsdossier-maas.md`, versie 1, 4 december 2026.
**Werkwijze:** alle analyses zijn nagerekend. De scripts 01–08 zijn gedraaid (06 pas ná het
zetten van `GELUIDSMETER_CONFIG_PATH`, zie §0.1), en daarnaast heb ik een eigen tweede pass over
de 142 MB ruwe CSV gedaan om de dingen te toetsen die de scripts *niet* toetsen: de semantiek van
`Limietsymbool`, de monsterkoppeling achter `nf`/`NVT`, de eenheden in de normvergelijking, de
`Kwaliteitsoordeel`-politiek, en het meetjaar van het normbestand.

**Oordeel in één regel.** Het dossier is methodisch grotendeels houdbaar en op een niveau dat
ik in de sector weinig zie — maar drie dingen moeten eruit of om: **A3 is geen
datakwaliteitsbevinding maar ruis**, **de 20%-aanname onder A4 is door de data zelf weerlegd
(het is ~6%)** en **vier gepubliceerde getallen zijn onjuist** (§0.2). Daarnaast is één vraag uit
set D al beantwoord door een bestand dat het lab zelf in huis heeft.

---

## 0.1 · Reproduceerbaarheid — de bijlage klopt niet helemaal

`06_vergunning.py` valt om op `FileNotFoundError: .../src/core/config.yaml`.
`geluidsmeter/config.py` zet `_DEFAULT_CONFIG = Path(__file__).parent.parent.parent / "core" /
"config.yaml"`, en dat is vanaf `src/leefomgevinglab/geluidsmeter/` → `src/core/config.yaml`,
een pad dat niet bestaat. In productie werkt het alleen omdat de unit/`.env`
`GELUIDSMETER_CONFIG_PATH` zet. Dit is een echte latente fout (één `.parent` te weinig) én het
maakt de bewering in de bijlage — "de analyses staan als losse scripts en lezen uitsluitend
bestanden op NVMe" — onwaar voor script 06.

**Code:** `_DEFAULT_CONFIG` een niveau hoger leggen, of expliciet op de repo-root ankeren, en een
test die `load_config()` zonder environment aanroept.

## 0.2 · Getallen die onjuist zijn

| # | staat in het dossier | nagerekend | waar |
|---|---|---|---|
| 1 | "Voor **12 stoffen** is élke reeks op élk punt een rapportagegrens" | **35 stoffen** — een derde van de hele meetset | A1 |
| 2 | "de **91 stoffen** die géén vergunning noemt" | **92** (105 − 13) | A1 |
| 3 | "Van de **899 toetsbare** stof-puntcombinaties stelt er in **799 (89%)** géén vergunning een grens" | 899 is niet *toetsbaar* maar *toerekenbaar* (1105 − 206). Werkelijk **toetsbaar** (norm of doel aanwezig) zijn **561** combinaties, waarvan **547 (97,5%)** zonder vergunning | C3 |
| 4 | "2376 paren met én een rapportagegrens én een jaargemiddelde-norm" | **2318**; 58 van de 2376 vergelijken een **µg/l-meting met een µg/kg-norm** (biota/sediment). De 38 treffers blijven staan, de noemer niet | A5 |

Nummer 1 is een leesfout in de eigen uitvoer: script 02 print een **top-12**, geen volledige
lijst. De bevinding is dus sterker dan zij is opgeschreven — 35 van de 105 stoffen zijn in dit
meetnet in 2025 nergens aangetroffen. Nummer 3 is de ernstigste: zij verwart twee begrippen die
het dossier elders juist scherp scheidt, en zij maakt de bevinding zwakker (89%) dan zij is
(97,5%).

Alle overige getallen die ik heb nagerekend kloppen: 4621 / 53,3%, 3461 / 39,9%, 3283 / 1922 /
1160, 577 van 1105 (52,2%), n-verdeling 4159/2077/451, relatieve CI-breedte 0,17 / 0,61, 985
(12,7%), 111 van 1494, 110 zonder censurering, de hele A4-tabel, 38 van de paren, 782/69/61/64,
veldvulling incl. `geldig_tot` 20,7%, de 18 consistentieparen met 599× / 561× / 10,8× / 4,4× /
4,0×, en de E2-banden (26,3% → 17–43% → 11–66%; mediaan 4,1×, p90 7,4×). Twee kleine dingen:
E2's maximale bandbreedte is **275×**, niet gemeld; en A2 zet een rij met `n = 6` (kwik) onder een
kop die "(n = 13)" belooft.

---

## 1 · A1 — censurering. Methodisch juist, en de interpretatievraag is al beantwoord

**Is `Numeriekewaarde` bij een `<`-rij werkelijk de rapportagegrens? Ja.** Vier onafhankelijke
aanwijzingen, alle vier gemeten:

1. Over 384.259 rijen staan er in de `<`-rijen maar **60 distincte waarden**, met mantissen
   1, 3, 2, 5, 6 (14.027 / 11.039 / 10.121 / 5.462 / 4.222 keer). Een meetwaarde ziet er niet zo
   uit; een rapportagegrens wel.
2. Binnen een reeks is de `<`-waarde in **5126 van de 5383** reeksen constant (257 hebben er
   meer dan één, maximaal 6).
3. De export heeft **66 kolommen en geen daarvan draagt een detectie- of bepalingsgrens**. Er is
   dus geen alternatief veld dat het lab had moeten gebruiken — dat is nagekeken en het antwoord
   is "bestaat niet in dit product".
4. `WaardebewerkingsmethodeCode` — het veld waarvan je zou hopen dat het hier iets zegt — kent
   in dit bestand precies twee waarden: `NVT` (383.468) en `BER` (791, "Berekend"). Het scheidt
   gemeten van gerekend, niet gecensureerd van gekwantificeerd. **Binnen de 105 gevolgde stoffen
   staat geen enkele `BER`-rij**, dus hier verandert het niets — maar het is wél de kolom die je
   moet filteren zodra de stoffenkeuze wordt verbreed, want een berekende somparameter is geen
   meting.

**En nu het punt dat het dossier mist: de bedoelde interpretatie staat in een bestand dat het
lab al heeft.** Vraag **D1** ("de rapportagegrens, de helft daarvan, of iets anders?") is te
beantwoorden uit `krw_normen.json` zelf. Ik heb voor alle volledig gecensureerde reeksen met een
toetsing in meetjaar 2024 de verhouding `getoetst / rapportagegrens` uitgerekend, gesplitst naar
grondslag:

| grondslag | reeksen | dominante verhouding |
|---|---|---|
| jaargemiddelde | 1449 | **getoetst = 0,5 × RG** in 1008 gevallen |
| maximum | 1128 | **getoetst = 1,0 × RG** in 830 gevallen |

Dat is precies de conventie uit het KRW-protocol monitoring en toetsing: bij een jaargemiddelde
wordt `<RG` vervangen door **½RG**, bij een maximum/MAC door **RG**. De toetsing zegt dat dus
zelf, per rij, en reproduceerbaar.

**Wat daaruit volgt voor het lab, en het is scherper dan A1 nu zegt.** Het lab neemt de ruwe
`<`-waarde mee in de mediaan. Dat is géén van beide conventies: voor de 4621 reeksen met een
gecensureerde mediaan publiceert het lab systematisch **ongeveer tweemaal** de waarde die de
officiële toetsing voor dezelfde reeks zou rapporteren. De fout is dus niet alleen "een grens
gepresenteerd als concentratie", maar "een grens gepresenteerd als concentratie, in een vorm die
ook niet overeenkomt met hoe de bronhouder haar zelf behandelt".

**Eén verzachting die het dossier hoort te noemen en niet noemt.** Ik heb nagekeken welke van de
**100 gepubliceerde toerekeningspercentages** op een gecensureerde mediaan rusten: **nul**. De
kernbevinding "0 tot 26,3%" is dus níet besmet door A1. A1 raakt 4621 cellen "wat is gemeten" en
raakt de hoofdconclusie niet. Dat onderscheid hoort erbij, anders leest A1 als een intrekking van
het hele betoog.

**Twee rafels in de bron die A1 niet meldt en die bij berekening 5 gaan knellen.** In **134** van
de 1922 gedeeltelijk gecensureerde reeksen ligt de laagste *echte* waarde **onder** de
`<`-waarde (mediaan op 0,21 × RG) — in zo'n reeks is "de" rapportagegrens geen getal maar twee
methoden. En in **231** reeksen staat dezelfde waarde zowel als `<X` als los als `X` gerapporteerd.
Dat is een uniciteits-/vergelijkbaarheidsprobleem binnen één reeks, en het is de reden dat een
jaarmediaan over zo'n reeks een gemengde grootheid is.

**Code:**
- `metingen_2025.json` draagt `onder_rapportagegrens` al per reeks (5383 reeksen > 0). Het veld
  bestaat en wordt stroomafwaarts niet gebruikt. De goedkoopste fix in het hele dossier:
  `gemeten` onderdrukken zodra `onder_rapportagegrens` ≥ n/2, en het label zetten.
- `scripts/13`: naast de mediaan óók de **RG per reeks** (de modus van de `<`-waarden) en het
  **aantal distincte RG's** opslaan. Zonder dat tweede getal kan berekening 5 niet eerlijk zijn.
- `scripts/13`: `WaardebewerkingsmethodeCode == "BER"` expliciet uitsluiten of markeren.

## 2 · A2 / berekening 2 — het interval is niet "exact zonder aanname"

De binomiale ordestatistiek-CI is correct geïmplementeerd en de getallen reproduceren. Maar de
claim **"Exact en verdelingsvrij — geen normaliteitsaanname"** is te sterk, om één reden die
precies A1 is: voor 4621 reeksen bestaat de onderliggende steekproef deels of geheel uit
**rapportagegrenzen**. Het interval is dan exact voor de verdeling van de *gerapporteerde
waarden* en niet voor een concentratie. Bij kwik/Belfeld (n = 6, CI [0,0015 – 0,0128]) is de
ondergrens 0,0015 — een grens, geen meting.

Berekening 1 en 2 moeten dus **geordend** worden toegepast: eerst censureringsklasse, dan pas een
interval, en voor een gedeeltelijk gecensureerde reeks een interval dat uit een
censureringsschatter komt (Kaplan–Meier levert zelf een CI; dat maakt vraag D3 kleiner dan zij
nu is gesteld).

**Code:** `ci_mediaan()` een derde uitkomst geven — `None` met reden `"mediaan is een
rapportagegrens"` — in plaats van een interval dat er statistisch onberispelijk uitziet.

## 3 · A3 — de toets is correct opgezet, de **conclusie** is onhoudbaar

**Rusten `nf` en `NVT` op hetzelfde monster?** Dat staat niet in de export: voor alle
**314.943 NL80-rijen** zijn `MonsterIdentificatie` én `MonsterLokaalID` **leeg** (precies de
NL80-rijen; andere namespaces vullen ze wél). De monsterkoppeling, het hart van IM Metingen, is
in dit IHW-product voor het RWS-meetnet niet geëxporteerd.

Maar via `Begindatum` is zij te reconstrueren, en dan is het antwoord **ja**: van de 1494 paren
delen **1353 (90,6%)** álle meetdata, met een mediaan van 13 gedeelde datums. Er zijn **18.992
gepaarde waarnemingen**. De premisse van A3 houdt dus, en de toets is zinvol.

**Alleen: doe hem dan gepaard, en de bevinding verdampt.** Gepaard per monsterdatum:

| stof | gepaarde monsters | % waarbij nf > NVT | mediane ratio | sd(ln ratio) |
|---|---|---|---|---|
| lood | 512 | 0,2% | 0,061 | 1,12 |
| titaan | 121 | 0,0% | 0,085 | 1,09 |
| kwik | 375 | 0,0% | 0,105 | 1,02 |
| zink | 870 | 0,9% | 0,438 | 0,66 |
| koper | 864 | 5,4% | 0,781 | 0,32 |
| antimoon | 876 | 10,9% | 0,951 | 0,074 |
| molybdeen | 876 | **31,2%** | 0,988 | 0,043 |
| boor | 854 | **47,0%** | 0,997 | 0,094 |
| uranium | 876 | **45,2%** | 0,999 | 0,046 |

Bij boor en uranium is het **teken van het verschil een muntworp**. Dat is niet het beeld van een
labelverwisseling of een monsterbreuk; dat is exact wat je ziet wanneer de ware verhouding 1 is
en de analytische ruis symmetrisch is. De "systematische factor 1,06–1,12 bij boor, uranium,
molybdeen en antimoon" uit A3 is dus geen systematiek: het is de helft van een symmetrische
verdeling, waarvan het dossier alleen de bovenste helft ziet omdat hij alleen naar schendingen
kijkt. Van de 1494 medianenparen *moet* ongeveer de helft van de ratio-1-stoffen boven 1 landen;
dat zijn er 111 (7,4%) over álle stoffen, en dat is **minder** dan de 8,2% op waarnemingsniveau —
precies omdat medianen ruis uitmiddelen.

**Gevolg voor §6, berekening 3.** Daar staat: *"Een datakwaliteitsbevinding over de bron, met een
grondslag die geen enkele externe referentie nodig heeft. Terug te koppelen aan de bronhouder."*
Dat moet eruit. Teruggekoppeld zou hier ruis worden gemeld aan een bronhouder die het goed doet,
en dat kost dit lab precies het gezag waarop de rest van het dossier rust. Er blijft wél iets
over, maar iets anders: **zilver (8,7%) en thallium (17,2%)** hebben zowel een echt
fractieverschil (0,53 / 0,84) als een hoge schendingsgraad — dáár zit ruis dicht bij de
bepalingsgrens, en dát is een meetnetbevinding.

**Code:** `04_fysisch.py` toets A herschrijven naar een **gepaarde** toets op `Begindatum`, met
per stof (a) het aandeel monsters met nf > NVT en (b) een tekentoets tegen 50%. Signaal alleen
afgeven wanneer het aandeel significant **boven** 50% ligt (dan is er echt iets mis met de
labels) of wanneer het aandeel hoog is bij een mediane ratio duidelijk onder 1 (ruis bij de
grens). De huidige medianenvergelijking is geen van beide.

## 4 · A4 — de scherpste bevinding van het dossier, met de zwakste drempel

De ordening is correct en reproduceert, en de geochemische coherentie is een sterk argument. Twee
dingen moeten anders.

**(a) De 20% is niet alleen een aanname, zij is weerlegd — door dit dossier zelf.** De data
leveren de gecombineerde meetonzekerheid gratis: bij de stoffen waarvan de ware ratio 1 is, ís de
spreiding van de gepaarde ratio de gecombineerde onzekerheid van twee bepalingen. Gemeten:
sd(ln ratio) = **0,043 (molybdeen), 0,046 (uranium), 0,094 (boor)** → gemiddeld **~6% (1 sd)**,
dus een 95%-band van **±13% op één monsterpaar**. Niet 20%.

Voor de orde van grootte: expanded uncertainty (k=2) voor opgeloste metalen met ICP-MS volgens
NEN-EN-ISO 17294-2 is in de praktijk 10–20% ruim boven de LOQ en loopt naar 30–50% bij de LOQ;
bij **totaal**gehalten komt de destructie en vooral de **sub-bemonstering van het zwevend stof**
erbij, wat voor deeltjesreactieve metalen (Pb, Hg, Ti, Be) makkelijk 20–30% wordt. Die kennis
klopt met wat ik meet: de sd(ln) is 0,04–0,09 voor de opgeloste oxyanionen en 1,0–1,1 voor lood,
titaan en kwik. **Eén drempel over alle metalen is daarom principieel fout** — de onzekerheid
verschilt per stof met een factor 25.

**(b) De drempel staat op het verkeerde object.** 0,8 wordt toegepast op een **mediaan over
22–69 meetpunten**, waarvan de standaardfout sd/√n is — voor uranium ≈ 0,5%. Een drempel die een
meetonzekerheid per monster op een mediaan over honderden monsters legt, is per constructie veel
te ruim. Rekent men het netjes door, dan is "niet van 1 te onderscheiden" bij n ≥ 20 paren pas
onder **ratio > 0,974**, en dan vallen **koper (0,781), nikkel (0,819), thallium (0,839), arseen
(0,852), seleen (0,906), barium (0,942) en antimoon (0,951)** allemaal aan de *beslissende* kant.
De 10/9-verdeling wordt 16/3.

**Daarom is de hele binaire vraag de verkeerde vraag.** Het lab wil niet weten of het verschil
statistisch bestaat — bij n = 876 bestaat het altijd — maar of het verschil klein genoeg is om te
negeren. Dat is een **tolerantie**vraag, en de mediane ratio is daar het antwoord op: zij ís de
bias die je incasseert. Voor nikkel: `NVT` gebruiken waar de norm `nf` wil, overschat met
1/0,819 = **22%**, en die 22% is bekend met een standaardfout van ~1%.

**Dit is het belangrijkste punt van mijn hele review: de onzekerheidsbegroting van dit lab staat
op zijn kop.** Het weigert categorisch toe te rekenen vanwege een fractieverschil dat het op ±1–2%
kent, en publiceert tegelijk een percentage met een factor **4,1 (mediaan) tot 275 (max)** band
die vooral uit een *verzonnen* jaarafvoer komt. De fractie is de **best gekarakteriseerde term in
de hele keten** en wordt als knock-out gebruikt; de afvoer is de slechtst gekarakteriseerde en
wordt als constante gebruikt.

**Code:** in plaats van `oordeel = "beslissend" if med < 0.8` een functie die per stof
`(mediane ratio, sd(ln), n_paren)` teruggeeft en daaruit een **correctiefactor met interval**
levert. Toerekenen mág dan altijd, met een expliciete fractiecorrectie en haar onzekerheid in de
band — in plaats van 206 van de 1105 stofrijen weg te gooien.

**En een selectie-effect in A4 dat het dossier niet ziet.** `05_fractie.py` gooit elk paar weg
waarvan één van de twee medianen een rapportagegrens is. Dat filter correleert met de grootheid
die je meet: juist bij deeltjesreactieve metalen is de *opgeloste* reeks vaak gecensureerd. Zo
verdwijnt **titaan** (121 gepaarde monsters, ratio 0,085) volledig uit de tabel van 19 — terwijl
het na lood het sterkste geval is. Op waarnemingsniveau gepaard blijft titaan gewoon staan.
De kop "negen van de negentien metalen" is daarmee ook een gevolg van het filter, geen
eigenschap van de metalen.

## 5 · A5 — de bepaling van de rapportagegrens is robuust; de bevinding is te zwak geformuleerd

**Is "de hoogste gecensureerde waarde per reeks" verdedigbaar?** Ja, en ik heb het
gevoeligheidsalternatief doorgerekend: met de **laagste** `<`-waarde in plaats van de hoogste
worden het **37** in plaats van 38 paren. De keuze doet niets, omdat 95% van de reeksen maar één
RG heeft. Wel moet het label eerlijk zijn: wat gemeten wordt is niet "de rapportagegrens" maar
"de ruimste rapportagegrens die in 2025 op dit punt voor deze stof is gerapporteerd". En er zit
een eenheidsgat in de toets: de 2376 paren bevatten **58 vergelijkingen van een µg/l-meting met
een µg/kg-norm** (biota/sediment). Geen daarvan haalt de 38, dus de uitkomst is goed, maar de
toets mist een `if nr["eenheid"] != reeks["eenheid"]: continue` — en in dit lab is dat volgens
`CLAUDE.md` precies de fout die eerder zink een factor 1000 verkeerd zette.

**Twee dingen die de bevinding veel scherper maken, en die A5 nu laat liggen.**

1. **Alle 38 krijgen van de officiële toetsing het oordeel `Voldoet`.** Zonder uitzondering, met
   een `getoetst`-waarde onder de norm. Benzo(a)antraceen op Vrouwenzand: RG 0,003, norm 0,00064,
   getoetst 0,0005, klasse Voldoet. Dat is de bevinding: **de toetsing spreekt een
   conformiteitsoordeel uit over combinaties waar de meetinspanning het oordeel niet kan
   dragen**, door ½RG te substitueren. Dat is bestuurlijk veel relevanter dan "de norm is
   onbeslisbaar", en het is volledig uit de eigen bestanden af te leiden.
2. **Met de officiële ½RG-conventie blijven er 7 van de 38 over** (RG/2 > norm). Het dossier
   moet die twee getallen naast elkaar zetten: **38 analytisch onbeslisbaar, 7 ook na de
   protocol-substitutie onbeslisbaar, en 38 van 38 toch "Voldoet"**. Nu suggereert A5 dat niemand
   een oordeel geeft, terwijl het probleem is dat iedereen er wél een geeft.

**Eén meetjaar-vervuiling in A5.** Vijf van de 38 (de benzo(a)antraceen-rijen) en nog enkele
andere komen uit **meetjaar 2021**, niet 2024 — ik vergelijk daar een RG uit 2025 met een
toetsing van vier jaar eerder. Dat moet gefilterd of vermeld.

**Code:** eenheidsgelijkheid eisen; `meetjaar` meefilteren; de RG-definitie in het signaal
benoemen; naast `rg > norm` ook `rg/2 > norm` rapporteren; en `klasse` uit het normbestand
meenemen in het signaal, want dat is de clou.

## 6 · A7 / A8 — de observaties kloppen, maar missen de oplossing en één oorzaak

**A7, nagerekend.** Alle drie correct, en scherper te stellen:

* `MonsterCompartimentCode` is leeg in **314.943 rijen — exact het aantal NL80-rijen**. Het is
  dus geen eigenschap van "chemische metingen" maar van de **namespace**: voor het RWS-meetnet is
  dit veld in dit product niet gevuld, voor NL81/NL89/NL92/NL94 wél.
  **En de oplossing staat ernaast en wordt niet genoemd:** `AnalyseCompartimentCode` is gevuld
  in **377.926 van de 384.259 rijen** (`OW` 377.926, `SZ` 3426, `LM` 1944, `PM` 852, `OR` 111).
  Wie op compartiment wil filteren, filtert daarop. Dat hoort in A7 en in de docstring van
  `scripts/13`, die nu alleen zegt dát het leeg is.
* `Monsterophaaldatum` leeg in dezelfde 314.943 rijen; `Begindatum` is de juiste. Correct.
* `KwaliteitsoordeelCode = '99'` draagt `999999999999`, en het zijn er **exact 3000**. Correct.

**Drie valkuilen die A7 mist.**

1. **`MonsterIdentificatie` en `MonsterLokaalID` zijn leeg in alle 314.943 NL80-rijen.** De
   monsterkoppeling — het object waar IM Metingen op gebouwd is — is er niet. Dat is waarom A3
   via `Begindatum` moet. Dit is de duurste leemte in het hele product en zij staat niet in het
   dossier.
2. **Het lab heeft een stille validatiepolitiek.** `GOEDE_OORDELEN = {00, 03, 90}` neemt
   **24.440** rijen `03` ("Waarde heeft een grotere spreiding") en **376** rijen `90`
   ("Afwijkende waarde na validatie") mee — waarvan **144** binnen de 105 gevolgde stoffen. Code
   90 betekent dat de bronhouder de waarde ná validatie als afwijkend heeft gemarkeerd, en dit
   lab publiceert haar als meting. Dat is een keuze, zij is verdedigbaar (uitsluiten kan de
   staart wegsnijden), maar zij staat nergens — terwijl het dossier van elke andere keuze zegt
   dat zij een keuze is. Ik heb nagekeken of het de A3-uitkomst drijft: nee, 5 van de 1555.
3. **`Limietsymbool` heeft een derde waarde: `>` in 942 rijen.** Rechtscensurering. Ik heb het
   nagekeken: alle 942 zijn biologische tellingen (`n`, `n/ml`) en **nul** valt binnen de 105
   gevolgde stoffen, dus vandaag verandert het niets. Maar `scripts/13` behandelt een `>`-rij als
   gewone waarde, en zodra de stoffenkeuze verbreedt is dat een stille onderschatting. Eén regel.

**A8 conflateert twee dingen, en dat is geen detail.** De namespacebreuk is echt — en in
`krw_normen.json` **al opgelost**: alle 47 sleutels staan onder `NL80`. Maar de drie punten
zonder normrijen (Heel, Brakel, Stad aan 't Haringvliet) ontbreken níet door een namespace:
ik heb op lokaal-ID gezocht onder élke namespace en zij komen in het toetsbestand in geen enkele
vorm voor. Heel is een **innamewerk voor drinkwaterproductie**, geen KRW-toetspunt. De juiste
bevinding is dus structureel en interessanter: **het meetnet is groter dan het toetsnet**, en de
drie punten waar het lab niet kan toetsen zijn punten die de KRW nooit heeft willen toetsen. De
fix verschilt: een namespacebreuk is een mapping, een punt buiten het toetsnet is onoplosbaar en
hoort zo op de pagina.

**Code:** in `kmg`/`maaskaart` twee verschillende redenen onderscheiden — `"meetpunt niet in het
KRW-toetsnet"` versus `"stof zonder norm op dit punt"`. Nu leest allebei als "geen norm
gevonden" (442 rijen).

## 7 · B7 / Aquo — het lab zoekt in de verkeerde domeintabel

**Verificatie in `aquo_Parameter.csv`.** Twee rijen, beide `Vervallen`, `Vervangen door` leeg:

```
4850  ;"ZS";"Zwevende stof";"Object";"NVT";"";"2011-06-08";"2016-01-05";"Vervallen";"";"";""
999773;"ZS";"Zwevende stof";"Object";"NVT";"";"2016-01-06";"2016-01-08";"Vervallen";"";"";""
```

Bevinding B7 is dus letterlijk juist. Maar de kolom die het dossier **niet** leest is `Groep`, en
die geeft de migratieweg weg: ZS staat in groep **`Object`**, niet in `ChemischeStof`. Zwevende
stof is in Aquo geen *parameter* (geen stof die je bepaalt) maar een **object/matrix**; de
meetbare grootheid is de massaconcentratie ervan, en die hoort op de **Grootheid**-as. Daarom is
de Parameter-rij in januari 2016 ingetrokken **zonder opvolger**: het begrip is niet vervangen,
het is naar een andere as verhuisd. In dezelfde tabel staat `SLIB` ("Slib", groep `Object`) nog
wél geldig, en de tabel bevat 457 rijen met groep `Grootheid` en 289 met `Typering` — dus
`Parameter.csv` is in de praktijk een mengtabel, en dat is precies waarom `pH` en `Q` er wél in
gevonden werden (zie `CLAUDE.md`).

Nog een controle: **in de hele WKP-meetwaardenset van 2025 komt zwevende stof niet voor** — nul
rijen met `ParameterCode = ZS` of een omschrijving met "zwev". Het is dus niet alleen een
sleutelprobleem, de grootheid wordt in dit meetnet in 2025 niet eens gemeten. Een voorschrift op
zwevende stof is daarmee in deze keten op geen enkele manier te toetsen — nóg sterker dan B7 zegt.

**Code:** `lozingsmodel.laad_parameters()` leest één domeintabel. Zij moet er **twee** lezen
(`Parameter` én `Grootheid`, aquo.nl publiceert elke domeintabel als CSV op hetzelfde patroon) en
een voorschriftparameter op de juiste as sleutelen. Dat raakt niet alleen de 83 ZS-voorschriften
maar de hele categorie "103 voorschriften die nooit een vracht kunnen zijn" uit het
kwaliteitsdossier (zuurgraad, warmte, temperatuur, debiet): dat zijn geen stoffen, dat zijn
grootheden, en in Aquo hebben ze een eigen tabel. Een `Groep`-filter (`ChemischeStof` versus de
rest) geeft het lab bovendien gratis het onderscheid dat §kwaliteit nu met de hand maakt.

## 8 · C2 — de verklaring voor "getoetst ≠ gemeten" is onvolledig, en deels onjuist

C2 zegt: op 13 van de 31 oorspronkelijke stofrijen wijkt de getoetste waarde af van de gemeten,
*"precies omdat de grondslag verschilt"*. Twee correcties.

1. **Op de verbrede set zijn het 330 van de 561 rijen (58,8%)**, niet 13 van 31. Het dossier
   labelt zijn getal weliswaar als "oorspronkelijk", maar publiceert overal elders de verbrede
   cijfers; dit is het enige getal dat op de 3-stoffenwereld is blijven staan.
2. **De dominante oorzaak is niet de grondslag maar het jaar.** `krw_normen.json` is een
   *toetsresultaten*bestand, en elke rij draagt haar eigen `meetjaar`: **5882 van de 6143 rijen
   zijn 2024**, verder 113× 2023, 82× 2022, 29× 2021, 21× 2019, 15× 2020, 1× 2017. De metingen
   zijn 2025. Achter de 9 Maaspunten: 517 rijen met meetjaar 2024, 19 met 2023, 3 ouder. De
   `getoetst`-waarde en de klasse zijn dus **een ander meetjaar** dan de meting die ernaast op de
   pagina staat.

En dat werkt dóór in een getal dat het lab publiceert: in `kmg_overzicht.json` is `ruimte` =
`norm − getoetste_waarde` (nagerekend: 10 − 0,038462 = 9,961538 voor 1,2-dichloorethaan bij
Eijsden), terwijl `gemeten` 0,02 is. **De weergegeven meting en de berekende ruimte komen uit
verschillende jaren.** Verhouding `getoetst/gemeten` over 561 rijen: mediaan 1,00, p90 1,88,
max 19,0; **51 rijen wijken meer dan een factor 2 af**.

Dit is een echte dimensiefout — en hij ligt in de dimensie die het dossier het minst beheerst
(zie §10). Het mengt ook de **norm** (stabiel, regelgeving) met de **toetsing** (jaar- en
puntspecifiek). Voor zink is dat materieel: de biobeschikbaarheidsgecorrigeerde norm (3,99 bij de
Haringvlietsluis) wordt **per jaar** uit DOC/hardheid herleid, dus een 2024-correctie op een
2025-meting is niet zonder meer geldig.

**Code:** `meetjaar` uit `krw_normen.json` meevoeren tot op de pagina; de norm los van de
toetsing opslaan; en `ruimte` ofwel op de eigen meting berekenen ofwel expliciet labelen als
"ruimte volgens de toetsing van <jaar>".

## 9 · De vragenset D — drie vragen zijn al beantwoord, vijf missen

| vraag | oordeel |
|---|---|
| **D1** interpretatie van `Numeriekewaarde` bij `<` | **Vervalt.** Antwoord ligt in `krw_normen.json`: ½RG bij jaargemiddelde, RG bij maximum (§1). Vervang door: *"de toetsing substitueert ½RG en spreekt daarmee op 38 (stof,punt)-paren een `Voldoet` uit boven de eigen rapportagegrens — is dat oordeel bedoeld als conformiteitsuitspraak?"* |
| **D2** bestaat er een RG-veld | **Grotendeels zelf te beantwoorden.** In dit product niet (66 kolommen nagekeken); de RG is stabiel in 5126 van 5383 reeksen. Houd alleen het tweede deel over: *"is de RG per (lab, methode, jaar) uit een ander IHW-product te krijgen, of alleen uit de meetwaarden terug te lezen?"* |
| **D3** schatter voor gedeeltelijke censurering | **Goede vraag, maar te breed.** Splits: Kaplan–Meier levert zelf een CI, dus de echte vraag is bij welk censureringspercentage het lab moet zwijgen. Voeg 35 volledig gecensureerde **stoffen** toe als apart geval (daar helpt geen schatter). |
| **D4** rusten `nf` en `NVT` op hetzelfde monster | **Zelf beantwoord: ja**, 90,6% deelt alle data (§3). Vervang door de echte vraag: *"waarom draagt de NL80-export geen `MonsterIdentificatie`, en kan dat erin?"* |
| **D5** gecombineerde meetonzekerheid ~20% | **Vervalt als aanname.** De data geven ~6% (1 sd) uit de ratio-1-stoffen (§4). Vervang door: *"is een empirische schatting van u_c uit de nf/NVT-ratio van oxyanionen verdedigbaar, en hoe loopt u_c met de concentratie naar de LOQ?"* — dat is de term die het lab **niet** kan meten. |
| **D6** landelijk RG > norm | **Houden, goede vraag.** Noem er het `Voldoet`-oordeel bij. |
| **D7** machine-ingang | **Houden.** |
| **D8** migratieweg `ZS` | **Houden, maar verbreden**: niet "wat is de opvolger van ZS" (er is er geen en dat is juist het antwoord) maar *"welke domeintabel draagt grootheidachtige voorschriftparameters, en bestaat er een governance-crosswalk van vergunningtekst naar het Aquo-quadruple (Grootheid, Parameter, Hoedanigheid, Compartiment)?"* |

**Wat de set mist — vijf vragen die ik eraan toe zou voegen:**

1. **Validatiestatus.** *Is een waarde met `KwaliteitsoordeelCode = 03` ("grotere spreiding") of
   `90` ("afwijkende waarde na validatie") geschikt voor een gepubliceerd jaaraggregaat?* Dit lab
   neemt beide mee (24.440 + 376 rijen; 144 binnen de gevolgde stoffen) zonder dat te zeggen.
   *Verandert:* `GOEDE_OORDELEN` in `scripts/13`, en dus elke mediaan.
2. **Methodehomogeniteit binnen een reeks.** *Mag een jaarmediaan over een reeks met meerdere
   rapportagegrenzen (257 reeksen, tot 6 verschillende) als één grootheid worden gepubliceerd?*
   In 134 reeksen ligt een echte waarde op 0,21 × RG — dat zijn twee methoden in één reeks.
   *Verandert:* of de verdichting per methode moet splitsen.
3. **Meetjaar van de toetsing.** *Is een KRW-toetsing voor meetjaar 2025 beschikbaar, en is de
   biobeschikbaarheidsgecorrigeerde norm jaar- en puntspecifiek?* (§8)
   *Verandert:* of `ruimte` en `klasse` naast een 2025-meting mogen staan.
4. **Compartiment.** *Waarom is `MonsterCompartimentCode` voor de hele NL80-namespace leeg
   terwijl `AnalyseCompartimentCode` gevuld is — exportdefect of modelkeuze?*
   *Verandert:* op welk veld `scripts/13` filtert.
5. **Hoedanigheid als gedeelde sleutel.** `Hoedanigheid` is in Aquo **één** domeintabel die
   zowel de meting als het voorschrift kan annoteren. *Bestaat er een afspraak om een
   lozingsvoorschrift van een hoedanigheid te voorzien, en wat betekent `NVT` daar formeel?*
   Dit is nu alleen aan de vergunningverlener gevraagd (V2/V3), terwijl het een
   **standaardisatie**vraag is — en het is de schakel waarop C1 rust.

Over de andere sets, kort: **V4** is terecht als belangrijkste vraag aangemerkt en goed gesteld.
**W4** is nu overbodig geworden (§4 beantwoordt haar met data) en kan beter worden: *"hangt de
nf/NVT-verhouding af van de zwevendstofconcentratie, en moet de correctie dus per monster in
plaats van per stof?"* — dat is toetsbaar met de SPM-reeks van hetzelfde meetnet. **W5** is
deels bekend: bioavailability-genormaliseerde beoordeling is in NL/EU gangbaar voor Zn, Cu en Ni
(en in mindere mate Pb) via de Bio-met/PNEC-benadering; dat hoort als voorkennis in de vraag, niet
als onbekende.

## 10 · Mist het dossier een dimensie? Ja — twee, en één half

Langs de klassieke indeling:

| dimensie | waar gedekt | oordeel |
|---|---|---|
| volledigheid | A7, B2, B9, C3 | goed |
| juistheid | A1, A3, B1, E1 | goed |
| consistentie | A3, B4, A8, C1 | goed |
| actualiteit | A6, B2 | **half** |
| uniciteit | B5, B6 | goed |
| geldigheid | B7, voorschriftgeldigheid | goed |
| herleidbaarheid | E4, `zekerheid` per veld | **gat** |
| vergelijkbaarheid | — | **gat** |

**Gat 1 · Vergelijkbaarheid (comparability).** Voor monitoringdata is dit geen luxe-dimensie maar
de dimensie waarop elk aggregaat rust: mag je deze waarnemingen tot één getal samenvoegen? Het
dossier doet dat 8666 keer en toetst het nergens. De bron geeft er wél materiaal voor, en ik vond
er drie signalen in: 257 reeksen met meerdere rapportagegrenzen, 134 reeksen met een echte waarde
onder de eigen RG, en 231 reeksen waarin dezelfde waarde zowel gecensureerd als
niet-gecensureerd is gerapporteerd. De hoedanigheidsles uit `CLAUDE.md` ("zonder die sleutel
poolt de verdichting twee grootheden tot een concentratie die niemand gemeten heeft") is exact
deze dimensie — zij is één keer hard geleerd en nooit tot een dimensie gepromoveerd. Ook
`Waardebepalingsmethode` (leeg in 318.792 rijen) hoort hier.

**Gat 2 · Herleidbaarheid van de bronversie.** Het dossier heeft `zekerheid` per veld (herkomst)
en zegt zelf dat dat geen nauwkeurigheid is. Maar er is een derde ding dat ontbreekt: **welke
versie van welke bron heeft dit gepubliceerde getal voortgebracht?** De meetset is een bestand met
een tijdstempel in de naam, de Atlas wordt **live** bevraagd, en het normbestand draagt een
meetjaar dat niemand ziet. Een gepubliceerd percentage is daarmee na een Atlas-wijziging niet
meer te reproduceren. Het lab hééft dit patroon al goed opgelost voor de toezichtgraaf (een
Turtle-bestand met datum en `graaf_max_ouderdom_dagen`); dezelfde discipline ontbreekt voor de
vier lagen van `/maaskaart`. Dat is bovendien een **concrete code-wijziging**: een
`bronversie`-blok per gepubliceerd getal (bestandsnaam + mtime voor de downloads, ophaalmoment
voor de Atlas, `meetjaar` voor de toetsing).

**Half gat · Actualiteit** wordt alleen voor de meetlaag besproken (A6: momentopname). Dat de
*norm*laag van een ander jaar is dan de meting — en dat `ruimte` die twee jaren van elkaar
aftrekt — valt onder dezelfde dimensie en staat er niet (§8).

Eén dimensie die ik **niet** mis: nauwkeurigheid/precisie. Formeel hoort die niet in de klassieke
zeven, en het dossier behandelt haar (A2, E2, E4) beter dan de meeste meetnetrapportages die ik
ken.

---

## 11 · Prioriteiten, als ik de bouwvolgorde mocht bepalen

De tabel in §8 van het dossier is goed geprioriteerd. Twee wijzigingen:

1. **Maatregel 4 (fractieonderscheid stofspecifiek) hoort op 1 of 2**, niet op 4 — en anders dan
   voorgesteld. Niet "negen stoffen binnen bereik brengen" maar **de binaire weigering vervangen
   door een correctiefactor met interval**. Dat haalt tegelijk 206 weggegooide stofrijen terug en
   maakt de best gekende onzekerheidsterm expliciet (§4).
2. **Nieuw, en goedkoop: bronversie bij elk getal** (§10). Dit is dezelfde categorie als de
   eerste drie maatregelen — het verandert niets aan de data, alleen aan wat het lab beweert te
   weten — en het is de enige maatregel waarmee een bevinding over een jaar nog te verdedigen is.

En één ding dat **weg** moet in plaats van erbij: maatregel 5 ("interne consistentietoets van de
vergunning") is goed, maar de consistentietoets van de **meetdata** (§6, berekening 3, A3) mag
niet als signaal naar een bronhouder. Dat is de enige plek in dit dossier waar het lab ruis als
bevinding zou publiceren, en dat zou het de geloofwaardigheid kosten die de andere 25 bevindingen
hebben verdiend.
