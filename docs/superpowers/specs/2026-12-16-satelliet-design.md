# Satelliet en toezicht — open satellietdata voor toezichtsignalen (ontwerp)

## Waarom
Het lab kent voor een lozing wat **mag** (de vergunning in de Atlas voor een Schone Maas) en wat
is **gemeld** (E-PRTR), maar niet wat er **gebeurt** op het water zelf, behalve via meetpunten
van het waterkwaliteitsportaal. Rijkswaterstaat verkent hoe satellietbeelden en luchtfoto's beheer
en handhaving kunnen helpen; een interne plaat daarover was de aanleiding. De vraag: wat lukt met
**open** Copernicus- en Landsat-data, en levert dat een bruikbaar toezichtsignaal op?

**Besluit (Bob, 2026-12-16): de plaat niet letterlijk overnemen, wel in de geest.** De pagina
heeft een eigen indeling in eigen woorden, geordend naar de thema's van dit lab; geen lijst,
telling, themanamen of kopregels van de plaat, en geen verwijzing ernaar. Wel publieke bronnen van
Rijkswaterstaat over satellietgebruik.

## Doelen
1. **Wat de satelliet kan zien, in de indeling van dit lab.** Een eigen lijst van soorten
   waarnemingen, gegroepeerd naar de thema's van het lab (water, bodem en dijken, ruimtegebruik,
   lucht, calamiteiten). Per waarneming: welke open bron het zou kunnen zien (Sentinel-1/-2/-3/-5P,
   Landsat, EGMS, AHN/luchtfoto PDOK), een oordeel ja / deels / nee met de reden (resolutie,
   herhaling, wolken), en welke vraag van het vraagaanzicht het raakt (gebeurt / gemeld).
   Gemarkeerd als lezing van het lab.
2. **Proef warmtelozing.** Voor elk lozingspunt in het Maas-register met een voorschrift voor
   Warmte of Temperatuur (live: 21 punten, op het punt `rd` van het voorschrift): is het water
   daar op heldere Landsat-opnamen warmer dan het water eromheen?

## Niet-doelen
- Geen toetsing aan de vergunning: het voorschrift geeft MJ/s of °C op het meetpunt, de
  satelliet meet oppervlaktetemperatuur. Het signaal zegt "warmer dan de omgeving", nooit
  "overtreding" (zelfde taalregel als `toezicht.signalen` en `/kmg`).
- Nog geen elfde signaalregel in `/toezicht`; dat is de volgende stap als de proef iets laat zien.
- Geen commerciële of NSO-beelden, geen accounts (EGMS, Copernicus Data Space) in deze stap.

## Bron en werkwijze (proef warmte)
- **Opnamen:** Landsat 8/9 Collection 2 Level-2 (`landsat-c2-l2`) via de STAC-API van Microsoft
  Planetary Computer, anoniem; tegelbewolking < 15 %, periode 2025-05-01 t/m 2026-09-30.
  Proef bij de Clauscentrale: 32 opnamen.
- **Pixels:** de data-API van Planetary Computer levert een venster als `.npy` (band `lwir11` en
  `qa_pixel`), dus **geen nieuwe afhankelijkheid** (geen rasterio/GDAL); `numpy` en `pyproj` staan
  al in de omgeving. Temperatuur = `lwir11 × 0,00341802 + 149,0` K.
- **Zuiver water:** QA-bit water én helder, en geen land binnen 2 pixels (≈ 60 m). Zonder die
  erosie lezen oeverpixels warm in de zomer: bij de proef lag de warmste "waterpixel" aan de
  oever (32 °C tegen 27–28 °C midden op het water).
- **Vergelijking per opname:** mediaan zuiver water binnen 300 m van het lozingspunt min mediaan
  zuiver water op 450–1500 m. Bruikbaar als er ≥ 3 en ≥ 30 pixels zijn. *Gewijzigd tijdens de
  bouw:* eerst 150 m en 300–1500 m, maar een lozingspunt ligt aan de oever en binnen 150 m bleef
  bij alle 21 punten geen zuiver water over.
- **Raster:** het venster wordt in RD opgevraagd, 100 bij 100 pixels van 30 m, zodat de marge
  van 2 pixels in elke richting 60 m is (in graden waren de pixels ongeveer 24 bij 38 m).
- **Oordeel per lozingspunt** (keuze van het lab, vastgelegd in tests):
  - *te smal of geen zuiver water* — minder dan 3 bruikbare opnamen;
  - *warmer dan de omgeving* — mediaan verschil ≥ 1,0 °C én op minstens de helft van de
    bruikbare opnamen ≥ 1,0 °C;
  - *niet te onderscheiden* — anders.
- **Herkomst:** elk getal draagt de STAC-item-id's van de opnamen waarop het berust.
- **Ophalen:** `scripts/24_fetch_landsat_warmte.py`, met de hand gedraaid zoals scripts 13 en 21;
  vensters in de cache (~100 kB per venster, < 100 MB totaal), resultaat in een JSON die de
  pagina leest. Geen externe aanroep bij een pageview.

## Pagina
`/satelliet`, "Satelliet en toezicht", in de Water-tab (`water_hub`) met een link vanaf `/toezicht`.
1. De eigen lijst per labthema met bron en oordeel, en de telling.
2. De proef: tabel per lozingspunt (vestiging, vergunning, voorschrift, bruikbare opnamen,
   mediaan verschil, oordeel), plus een kleine temperatuurkaart van één opname voor het gekozen
   punt.
3. Beperkingen: wolken (34 bijna wolkenvrije dagen per jaar boven Maastricht), 100 m thermische
   resolutie tegen een Maas van 100–150 m, één opname rond 10:30 uur terwijl een lozing
   wisselt, absolute nauwkeurigheid 1–2 K.

## Randvoorwaarden
- Geen persoonsnamen op de pagina, geen verwijzing naar of citaat uit de plaat; een test bewaakt
  dat de kopregels van de plaat niet op de pagina staan.
- Een in de bron gemaskeerde vestigingsnaam blijft gemaskeerd.

## Overwogen aanpakken
- **rasterio installeren en COG's zelf lezen:** meer controle, maar een zware nieuwe
  afhankelijkheid op een volle schijf. Niet gekozen nu de data-API vensters als `.npy` levert.
- **Sentinel-3 SLSTR (1 km):** dagelijks, maar te grof voor de Maas. Niet gekozen.
- **Landsat via de data-API (gekozen):** 100 m thermisch, anoniem, klein.

## Aan de bouwer
Opzet van modules en tests volgt het bestaande patroon (`usecases/...`, pure functies zonder
netwerk, script voor het ophalen, route in `geluidsmeter/api.py`, entry in `water_hub` en
`structuur`).
