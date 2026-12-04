# Meer stoffen in de vier lagen — van 3 naar 16

> Plan, 4 december 2026. Aanleiding: *"er vallen wel heel veel stoffen af in de crosswalk"* en
> *"beter om door te ontwikkelen op het aantal stoffen in de vier lagen op een kaart"*.

**Doel.** `/maaskaart` toont vier lagen — kan · mag · gebeurt · gemeld — en kan per stof maar
over drie dingen iets zeggen. Dit plan brengt dat naar zestien, zonder één verzonnen getal en
zonder de bestaande uitspraken te breken.

**Kern in één zin.** De beperking zit niet in de crosswalk en niet in de vergunningen, maar in
de **meetset**: die is bij het inlezen verdicht tot drie stoffen terwijl de ruwe download de
rest gewoon bevat. Dit is daarom vooral een verbreding van `scripts/13`, met een rimpeling
door alles wat erop rust.

---

## 1. Wat we al weten (gemeten, niet aangenomen)

| | |
|---|---|
| Crosswalk | 5 regels → 3 stoffen (`gebruiksruimte/atlas_register.CROSSWALK`) |
| Geldige voorschriften buiten de crosswalk | 425, uitgesplitst: **103** kan nooit een vracht zijn · **19** somparameter · **74** geen geldige Aquo-code · **229** zou te volgen zijn |
| Stoffen in de vergunningen | 55 |
| Stoffen met een chemische KRW-norm | 118 (6143 normrijen, 47 meetpunten) |
| Maatlatelementen met een KRW-doel | 12, waaronder `Ntot`, `Ptot`, `Cl` |
| Stoffen in onze meetset | **3** (92 punten, 350 reeksen) |
| Stoffen in de ruwe WKP-download | tientallen; per metaal ±1783 metingen over **70 meetpunten** |
| Stoffen gemeld in E-PRTR (Maas) | 20, waarvan 11 aan een Aquo-code te koppelen |

**De keten sluit volledig** (geldige code + toetsbaar + omrekenbare eenheid) voor:

* **11 metalen met een chemische KRW-norm** — koper, chroom, nikkel, lood, vanadium,
  molybdeen, arseen, kwik, antimoon, titaan, cadmium
* **2 met een KRW-doel** — fosfor totaal, chloride

3 + 13 = **16**.

**En de hoedanigheid is al uitgezocht.** Elk metaal staat in de ruwe download in twee reeksen:
`nf` (na filtratie, opgelost; ±899 metingen) en `NVT` (totaal; ±884), over 70 meetpunten —
exact het zinkpatroon waar dit lab de verdichting al op heeft ingericht. `Ptot` heeft er drie
(`P` 1311, `Pnf` 631, `pg` 571) en vraagt dus een eigen keuze.

---

## 2. Scope: een regel, geen handlijst

Een stof gaat mee als zij **alle vier** heeft:

1. een geldige Aquo-code (geen ingetrokken code — dat sluit `Zwevende stof` uit),
2. een eenheid die naar een vracht is om te rekenen,
3. een KRW-norm óf een KRW-doel om tegen te toetsen,
4. een meting in de verdichte set op minstens één Maas-meetpunt.

Die regel staat in code en levert de lijst op; de lijst wordt niet getypt. Valt een stof
later af of komt er een bij, dan beweegt de pagina mee. **Buiten scope blijven** de 103
toestandsparameters (pH, warmte, temperatuur), de 19 somparameters (dubbeltelling) en de 74
zonder geldige code.

---

## 3. Wat er per laag verandert

| laag | nu | straks |
|---|---|---|
| **kan** — waterlichamen | norm/doel voor 3 stoffen | norm of doel per stof, voor alle 16; de laag wordt per stof doorbladerbaar |
| **mag** — vergunningen | vracht voor 3 stoffen | vracht voor 16; `meerdere_grenswaarden` en `onbepaald` gaan navenant omhoog |
| **gebeurt** — meetpunten | 3 reeksen per punt | tot 16, elk met hun eigen hoedanigheid |
| **gemeld** — zuiveringen + E-PRTR | 3 | de 11 koppelbare E-PRTR-stoffen worden zichtbaar naast de vergunde vracht |

Op de kaart zelf verandert de geometrie niet. Wat verandert is het **laagvenster** en het
stofpaneel: die krijgen een stofkiezer in plaats van een vaste drie.

---

## 4. Taken

### Taak 1 — de meetset verbreden
- [ ] `scripts/13_fetch_wkp_metingen.py`: `LABSTOFFEN` wordt een **afgeleide** set (regel uit
      §2) in plaats van `{"Ntot","Zn","PFOA"}`; de drie blijven er sowieso in zitten.
- [ ] Hoedanigheid blijft de sleutel van de verdichting (bestaand gedrag, niet aanraken):
      `nf` en `NVT` blijven gescheiden reeksen. **Nooit poolen** — dat gaf bij zink een
      mediaan van 4,54 die niemand gemeten heeft.
- [ ] Voor `Ptot` expliciet kiezen welke hoedanigheid tegen het KRW-doel gaat, en die keuze
      als `aanname` vastleggen (zie taak 5).
- [ ] Draaien, en `metingen_2025.json` opnieuw wegschrijven.
- **Check:** aantal reeksen en stoffen vóór en ná, en dat de drie bestaande reeksen
      byte-identiek blijven. Verandert zink hier, dan is er iets anders stuk.

### Taak 2 — de crosswalk verbreden
- [ ] `gebruiksruimte/atlas_register.CROSSWALK` uitbreiden volgens de regel uit §2.
- [ ] `test_atlas_register.py`: de bestaande vracht-tests blijven ongewijzigd groen.
- **Check:** de vergunde vracht van zink en stikstof verschuift **niet**; alleen er komen
      sleutels bij. Schuift zink wel, dan is de dedupe of de eenheidstabel geraakt.

### Taak 3 — de toerekening per stof
- [ ] `kmg/toerekening.py:88`: `EENHEIDSFACTOR` dekt vandaag `mg/l`, `ug/l` en `µg/l`;
      **controleren voor elk nieuw metaal** — een onbekende eenheid moet luid falen. Zonder die
      schaling stond zink ooit een factor 1000 te laag, en alle tests stonden groen omdat de
      fixtures in mg/l waren.
- [ ] `kmg/service.py:46`: `HOEDANIGHEID_VERGELIJKBAAR` (`{"NVT", "N", ""}`) blijft een
      toelatende lijst — let op, die staat in `service.py` en niet in `toerekening.py`. Voor
      metalen betekent dat:
      een vergunning begrenst de **totale** vracht, de KRW-norm geldt op de **opgeloste**
      fractie — die twee zijn niet vergelijkbaar. Per stof vastleggen of er wordt toegerekend
      of dat het bij `toerekenbaar: false` met reden blijft.
- **Check:** het aantal `toerekenbaar: false`-rijen met reden stijgt. Dat is de gewenste
      uitkomst, geen fout — bij zink is dat vandaag al zo.

### Taak 4 — de vier lagen op de kaart
- [ ] `usecases/maaskaart.py`: `MEETLATTEN` en `_stof()` over de volle stoffenset.
- [ ] `static/maaskaart.html`: stofkiezer in het paneel; het laagvenster toont per laag het
      aantal stoffen dat die laag dekt.
- [ ] De vier kleuren en de velden-per-laag blijven zoals ze zijn (daar staan tests op).
- **Check:** elk van de vier lagen noemt zijn eigen stoffenaantal, afgeleid.

### Taak 5 — de aannames bijwerken
- [ ] `vthagent/aannames.py`: `hoedanigheid_totaal` raakt nu 11 metalen in plaats van 1.
      Gevoeligheid blijft **hoog**; de tekst moet het bereik noemen.
- [ ] Nieuwe aanname voor de `Ptot`-hoedanigheidskeuze uit taak 1.
- **Check:** `/vth-agent` toont bij een metaalvergunning de fractievraag; dat deed hij al,
      maar nu voor meer stoffen.

### Taak 6 — de gepubliceerde getallen opnieuw afleiden
- [ ] `scripts/14_bouw_kmg_overzicht.py` opnieuw draaien (met álle referentiebestanden —
      vergeet `--doelen`/`--parameters` niet, dat ging eerder mis).
- [ ] `scripts/22_bouw_toezichtgraaf.py` opnieuw draaien.
- [ ] De kernbevinding bijwerken op de **drie** plekken in `test_kernbevinding.PLEKKEN`
      (`static/index.html`, `static/demo.html`, `kennisbasis/bevindingen.py` — die laatste
      draagt de zin tweemaal, regel 858 en 882). De tweede test eist dat de drie exact
      hetzelfde bereik noemen, dus half bijwerken valt om.
- [ ] `waterpresentatie.CIJFERS` en de dia's die eruit putten.
- **Check:** `pytest --run-live` groen; `test_kernbevinding` pint het nieuwe bereik.

---

## 5. Wat er gaat schuiven (het risico, expliciet)

De kernbevinding **0 tot 21,5%** is een maximum over stoffen en meetpunten. Met elf metalen
erbij komen er kandidaten met strenge normen — cadmium en kwik vooral — en het maximum kan
omhoog. Dat is geen fout maar een scherper beeld; het betekent wel dat vier publieke plekken
plus twee snapshots mee moeten, en dat is precies waarom dit **niet vlak voor een demo** moet
gebeuren. En let op het tweede getal: `test_de_gepubliceerde_kernbevinding_klopt_met_de_snapshot`
eist óók dat de **ondergrens nul blijft**. Komt er een stof bij die op elk punt een kleine maar
niet-nul bijdrage heeft, dan is "0 tot X%" niet langer de juiste zin en moet de formulering
mee — niet alleen het percentage.

Twee dingen schuiven zeker:
* de trechter op `/kwaliteit` (`buiten_crosswalk` daalt, `vracht af te leiden` stijgt),
* de uitsplitsing "zou te volgen zijn" (229 → ongeveer 229 − het aantal dat we opnemen).

---

## 6. Valkuilen, alle vier eerder in dit lab betaald

1. **Eenheden.** Stikstof in mg/l, metalen en PFOA in µg/l. Een onbekende eenheid moet luid
   falen, niet stil mg/l aannemen.
2. **Hoedanigheid.** Poolen van `nf` en `NVT` verzint een concentratie. Per stof gescheiden
   houden, ook in de verdichting.
3. **Somparameters.** `som 6 metalen (Zn, Cu, Pb, Ni, Cr, As)` naast de losse metalen is
   dubbeltellen. De stoffengraaf modelleert ze al mét hun delen — die gebruiken, niet opnieuw
   bedenken.
4. **Een groene test die je niet hebt zien falen.** Bij elke nieuwe telling: muteer hem. En
   let op de tests die een afgeleid getal met een even grote constante vergelijken — die
   bewaken niets zolang het toevallig klopt.

---

## 7. Wat we bewust niet doen

* De 103 toestandsparameters en de 74 zonder geldige code opnemen. Een vracht zuurstof of een
  vracht pH bestaat niet, en een stof zonder sleutel is niet aan een meting te leggen.
* De ±170 stoffen met een vracht maar zónder meetlat. Die kunnen wel in de gebruiksruimte-som,
  maar er is niets om ze tegen te toetsen; dat zou dekking suggereren die er niet is.
* Een nieuwe bron aanboren. Alles hierboven komt uit bestanden die we al hebben.

---

## 8. Omvang en go/no-go

Taak 1 t/m 3 zijn het echte werk; 4 t/m 6 is doorrimpelen en opnieuw publiceren. Het hangt
aan één scriptparameter en een tabel van zestien regels — de rest is verifiëren.

**Doen wanneer:** ná de demo, zodat de verschuivende percentages niet tijdens een presentatie
veranderen.
**Niet doen als:** er geen tijd is om `--run-live` te draaien en de drie publieke plekken bij
te werken. Half verbreden geeft vergunde vrachten zonder meting, en dat is slechter dan drie
stoffen die kloppen.
