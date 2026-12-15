# Vraagaanzicht: kan · mag · gebeurt · gemeld, doorvertaald naar de architectuur (`/vraagaanzicht`)

**Datum:** 2026-12-15
**Bouwt op:** de stelselmaquette (`usecases/stelselmaquette.py`: objecten, plekken per stap, rollen,
gebieden), de bronnencatalogus (`usecases/vth_bronnen.py`: houder per bron), `/kmg` (de vier
vragen en hun kleuren) en de indeling (`usecases/structuur.py`).
**Status:** ontwerp, ter goedkeuring.

---

## 1. Doel en waarom

Een aanzicht dat begint bij de vraag van een gebruiker: **kan het, mag het, gebeurt het, is het
gemeld?** Vanuit die vraag volg je welke informatieobjecten nodig zijn, in welke omgeving ze
staan, **wie erover beslist** en **wie de gegevens beheert**.

Het doel is de informatie- en data-architectuur zichtbaar maken, met de verbanden. De kern zit in
het gat tussen beslissen en beheren: de provincie beslist, de omgevingsdienst houdt het dossier,
RIVM heeft een kopie in het REV. Dat gat is de architectuurbevinding.

De zijkant van de 3D-maquette is hiervoor niet geschikt (bekeken met de gebruiker, 2026-12-15):
vanaf de vraagkant liggen aanbod, thema, proces en vraag achter elkaar, zodat juist de as wegvalt
die laat zien wáár iets staat, en de maquette kent geen bevoegd gezag.

## 2. Doelen, niet-doelen, anti-doelen

**Doelen**
- Per vraag zien welke objecten, omgevingen, beslissers en beheerders erbij horen.
- Per stap (nu, tussenbeeld 1, tussenbeeld 2, doelbeeld) zien hoe dat verschuift.
- Eén telling die de bevinding hard maakt: bij hoeveel objecten beheert niet wie beslist.

**Niet-doelen**
- Geen nieuwe 3D. Geen live ophalen van gegevens. Geen uitspraken over individuele bedrijven.
- Geen eigen objecten of plekken: alles komt uit de stelselmaquette.

**Anti-doelen** (dan is het mislukt, ook als het technisch werkt)
- Een bord spaghetti waarin je geen pad kunt volgen.
- Een toedeling van bevoegd gezag die als wet leest maar niet te herleiden is.
- Namen van personen, of links naar niet-openbare documenten.

## 3. Aanpakken

| | Aanpak | Plus | Min |
|---|---|---|---|
| **1 (gekozen)** | Stroombeeld van links naar rechts: vraag → object → omgeving → beslist → beheert, met een tabel eronder | Toont de verbanden direct | Spaghetti zonder filters |
| 2 | Alleen een matrix per vraag | Het meest leesbaar | Geen verbanden, en dat was het doel |
| 3 | Bevoegd gezag als extra laag in de 3D | Hergebruik | 3D is al vol; de zijkant bleek ongeschikt |

De gebruiker koos aanpak 1, en bij "bevoegd gezag" optie C: **wie beslist én wie beheert, als twee
stappen**.

## 4. Ontwerp

### 4.1 Gegevens: `usecases/vraagaanzicht.py`

**`VRAGEN`**: vier vragen, met de kleuren van `/kmg` (`kan #2ecc8f`, `mag #e8b84b`,
`gebeurt #4fc3f7`, `gemeld #b388ff`). Een object mag bij meer vragen horen; dat is een verband.
Voorstel (lezing van het lab, de gebruiker kan corrigeren):

| Vraag | Objecten |
|---|---|
| Kan: wat geldt hier? | regel, activiteit, locatie, begrip |
| Mag: wat is toegestaan? | besluit, voorschrift, aanvraag (incl. Bal-melding), activiteit, risicobron, bedrijf |
| Gebeurt: wat zien we? | meting, inspectie, maatregel, stof |
| Gemeld: wat zegt het bedrijf zelf? | emissie (e-MJV, E-PRTR), aanvraag (o.a. LMA-afvalmelding), stof, bedrijf |

`gezag` staat in geen enkele vraag: het is hier de kolom "beslist". Dat staat expliciet in een
`UITGESLOTEN`-lijst met reden, zodat een test kan eisen dat elk ander object ergens hoort.

**`SYSTEMEN`**: de stelselmaquette noemt ~54 systeemlabels ("REV: vergunningnummer",
"REV-geometrie", …). Die worden teruggebracht tot ~25 **omgevingen** met elk:
- `id`, `naam`, `match` (de labels die erbij horen; elk label hoort bij precies één omgeving),
- `beheert`: organisatie(s), elk met bestuurslaag (`rijk`, `provincie`, `waterschap`, `gemeente`,
  `uitvoerder`, `bedrijf`, `extern`),
- `bron`: waar dat vandaan komt. Waar `vth_bronnen.BRONNEN` een `houder` heeft, wordt die
  hergebruikt (BAG → Kadaster, REV → RIVM/IenW, LMA → Rijkswaterstaat, …); verder
  `modellen.py` (GIR), `imgeluid.py` (geluidregister: RIVM), `smwk_atlas.py` (Atlas: Schone
  Maaswaterketen).
- Zaaksystemen en toezichtsystemen krijgen twee beheerders: **het bevoegd gezag zelf** of **de
  omgevingsdienst namens het bevoegd gezag**; in de praktijk komen beide voor. *(Keuze bouwer,
  lezing van het lab.)*
- Toekomstige omgevingen (dataspaces, VTH-kerninformatie) krijgen `beheert: nog niet belegd`,
  tenzij de doelplaat het zegt. "Ontbreekt" (geen register lozingsactiviteiten, geen landelijk
  beeld) wordt één knoop **niemand**.

**`BESLIST`**: per object, met een standaard en afwijkingen per thema. Elke regel heeft een
`grondslag` (wetsartikel of registerdocumentatie) of het label **lezing van het lab**. Een
artikelnummer komt er alleen in als het tijdens de bouw is nagekeken (wetten.overheid.nl). Vijf
knopen: Rijk, provincie, waterschap, gemeente, en **niemand beslist** (waarneming, eigen opgave,
referentie). Startpunt, nog te verifiëren:

| Object | Beslist | Toelichting |
|---|---|---|
| regel | alle vier | omgevingsplan, waterschapsverordening, omgevingsverordening, rijksregels |
| activiteit | Rijk, gemeente, waterschap | rijksregels definiëren; decentrale regels vullen aan |
| besluit, voorschrift, aanvraag, inspectie, maatregel | bevoegd gezag per thema | water: waterschap of Rijk (RWS), indirect: gemeente; ev (Seveso): provincie; geluid en afval: gemeente, met uitzonderingen |
| risicobron | provincie (Seveso), gemeente | registratie door het bevoegd gezag |
| locatie | gemeente (BAG), diverse (BGT), Rijk/waterbeheerders (KRW) | BAG-besluiten zijn gemeentelijk |
| meting, emissie, stof, bedrijf, begrip | niemand beslist | waarneming, eigen opgave, referentie of registratie |

### 4.2 Paden

Het beeld is opgebouwd uit **paden**: (vraag, object, plek, beslist, beheert). Een plek is een
plaatsing uit de stelselmaquette (gebied, rij, rol, systeem) in de gekozen stap. Beslist hangt
af van object en thema: bij een plek in een thematische dataspace is het thema de rij; elders
geldt het gekozen thema, of bij "alle thema's" de vereniging.

`analyse(stop, vraag=None, thema=None)` geeft vijf kolommen knopen en de links tussen naburige
kolommen, opgeteld (dikte = aantal paden), plus per link de pad-id's voor het oplichten. Plus:
- `telling`: per stap het aantal plekken, omgevingen en beheerders, en **het gat**: het aantal
  plekken waar de beheerder niet hoort bij een bestuurslaag die over dat object beslist, en bij
  hoeveel objecten dat minstens één keer zo is. *(Keuze bouwer: per plek tellen, niet per
  object, anders verdwijnt het gat zodra één van de plekken bij het bevoegd gezag zelf ligt.)*
- `herkomst`: wat uit welke module komt, en wat lezing van het lab is.

### 4.3 Pagina `/vraagaanzicht`, API `/api/vraagaanzicht`

- **Bovenaan:** vier grote knoppen kan · mag · gebeurt · gemeld (plus "alle"), de stappen van
  de maquette, en het themafilter van de maquette. Beginstand: alle vragen, alle thema's, stap
  "nu". Blijkt dat in de browser onleesbaar, dan begint de pagina bij "mag". *(Keuze bouwer.)*
- Het vraag-gebied van de maquette (gebruikersgroepen) is geen kolom: de vier vragen nemen die
  plek in.
- **Stroombeeld (SVG, geen three.js):** kolommen Vraag · Object · Omgeving · Beslist · Beheert.
  Omgevingen gegroepeerd in banden per gebied (basis, aanbod, landelijke voorzieningen, thema,
  proces), met de gebiedskleuren van de maquette. De link object → omgeving toont de rol (bron,
  kopie, verwijzing, ontbreekt) in de rolkleuren van de maquette. Beheerders gekleurd per
  bestuurslaag, met dezelfde kleuren als de beslist-kolom, zodat het gat zichtbaar wordt.
- **Klik of hover** op een knoop licht alle paden erdoor op en opent een paneel: wat het is, de
  grondslag of herkomst, en een link naar de maquette of de bronpagina (`/rev`, `/digiv`, …).
- **Leesbare versie eronder:** per vraag een tabel object · omgeving (met rol) · beslist ·
  beheert · bron. Op mobiel is dit de hoofdweergave; het stroombeeld scrolt horizontaal.
- Selectie in de URL-hash (`#vraag=mag&stap=nu&knoop=obj:besluit`), met "Kopieer link".
- **Indeling:** tab "Eenheid van taal", soort `model`, label "Vraagaanzicht". Link vanuit de
  stelselmaquette; kaart op home.

## 5. Tests

- Elk systeemlabel uit de stelselmaquette hoort bij precies één omgeving.
- Elk object staat in minstens één vraag of in `UITGESLOTEN` met reden.
- Elke beslist-regel heeft een grondslag of het label "lezing van het lab".
- Per stap: links verwijzen naar bestaande knopen, geen lege kolom, telling klopt met de paden.
- Route en API geven 200; hoofdbalk en subtab aanwezig; escape van alle tekst; geen `.pdf`-links,
  geen persoonsnamen; pagina staat in `structuur.py`.
- Render-check van de pagina-JS op de echte API-uitvoer: geen `undefined` of lege waarden.

## 6. Aan de bouwer

- Volgorde van knopen binnen een kolom: groeperen (vraag, gebied, bestuurslaag) en daarbinnen
  sorteren op het gemiddelde van de buren om kruisingen te beperken. Geen layoutbibliotheek.
- Exacte maten, typografie en de tekst van de inleiding.
- Welke van de te verifiëren beslist-regels een artikelnummer krijgen: alleen wat nagekeken is.
