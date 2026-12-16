# Satelliet en toezicht, proef 2: troebel water — ontwerp

Datum: 2026-12-17 · Status: ter goedkeuring · Bouwt voort op `2026-12-16-satelliet-design.md`.

## Waarom

De warmteproef liet zien dat pixels van 100 m een lozing aan de oever van de Maas niet zien.
Sentinel-2 heeft pixels van 10 m en ziet de kleur van het water. Zwevende stof is bovendien
de meest voorkomende parameter in het lozingenregister. De vraag: ziet een satelliet troebeler
water bij een lozingspunt, en **hoe goed klopt wat hij ziet met een meting in het water?**
Dat tweede kon bij warmte niet. Hier wel, en het is wat deze proef sterker maakt.

## Wat er gebouwd wordt

Een tweede proef op `/satelliet` (zelfde pagina, nieuwe sectie, onder de warmteproef). Twee delen.

**A. Toets bij Eijsden.** RWS meet bij Eijsden elk halfuur de troebelheid (NTU,
`TROEBHD`, gemeten 2025-05 t/m 2026-09, ±490 dagen). Bron: RWS WaterWebservices
(`ddapi20-waterwebservices.rijkswaterstaat.nl`, anoniem; de oude dienst stuurt door). Status
van de meetwaarden is "ongecontroleerd" — dat staat op de pagina. Per heldere Sentinel-2-opname:
de satellietschatting in zuiver water binnen 150 m van het meetpunt, naast de meting die het
dichtst bij het overkomstmoment ligt (maximaal 60 minuten ernaast). Uitkomst: aantal paren,
rangcorrelatie (Spearman) en de mediane verhouding satelliet/meting, plus een spreidingsfiguur.

**B. De 54 lozingspunten met een voorschrift voor zwevende stof** (register, `rd` van het
voorschrift, één punt per vestiging en meetpunt). Zelfde methode als de warmteproef: zuiver
water bij het punt tegen hetzelfde aaneengesloten water op dezelfde afstand tot land.
Oordelen: **troebeler**, **niet te onderscheiden**, **te smal**. Per punt de opnamen met id,
de onbruikbare met reden, een kaart, en zomer/winter apart.

## Methode

- **Beelden:** Sentinel-2 L2A via Planetary Computer, anoniem, zelfde data-API als bij warmte
  (`.npy`-venster in RD). Banden B03, B04, B08 en SCL. Venster ±750 m, 150×150 pixels van 10 m.
  Periode mei 2025 – sep 2026, tegelwolk < 40 %, één opname per dag.
- **Reflectie:** (DN − 1000) / 10000 (L2A vanaf processing baseline 04.00; de beelden zijn 05.x).
- **Water:** SCL = water én NDWI (B03, B08) > 0. Zuiver water = minstens 3 pixels (30 m) van
  land. Wolk en schaduw tellen niet als water.
- **Troebelheid:** schatting uit de rode band met de formule van Dogliotti e.a. (2015),
  T = A·ρ / (1 − ρ/C), A = 228,1 en C = 0,1641, in FNU. Dat is een **schatting**; deel A laat
  zien hoe ver die van de meting af zit. Sen2Cor is niet voor water gemaakt en land straalt in
  (aangrenzingseffect); de vergelijking op dezelfde afstand tot land vangt het grootste deel.
- **Vergelijking:** dichtbij ≤ 150 m, omgeving 250–750 m, alleen verbonden water, per afstand
  tot land. Bruikbaar bij ≥ 5 pixels dichtbij en ≥ 30 in de omgeving.
- **Oordeel "troebeler":** de mediaan over de opnamen is minstens 1 FNU én 25 % hoger, en dat
  geldt op minstens de helft van de opnamen. Anders niet te onderscheiden; minder dan 3 bruikbare
  opnamen is te smal.
- **Hergebruik:** `warmte.vergelijk`, `verbonden_met` en de landafstand worden algemeen gemaakt
  (masker in plaats van Landsat-QA), zodat beide proeven dezelfde vergelijking gebruiken.

## Taal en grenzen

- Een signaal is "troebeler dan het water eromheen", nooit een overschrijding. De vergunning
  begrenst mg/l in het afvalwater vóór de lozing; de satelliet ziet het oppervlak van de rivier.
- Troebel water heeft ook andere oorzaken: scheepvaart, een zijbeek, opwerveling, een haven.
- De pagina doet bij bezoek geen externe aanroep; het script schrijft
  `/mnt/nvme/geluidsmeter/data/external/satelliet/troebel.json`.

## Kosten

- Geen nieuwe software. Ongeveer 3.300 vensters (55 plekken × ±60 opnamen); gecomprimeerd
  opgeslagen, verwacht 300–400 MB op de NVMe. Na afloop kan de cache weg; alleen de JSON is nodig.
- Live draaien duurt naar schatting een uur.

## Aanpakken die afvielen

- **ACOLITE** (atmosfeercorrectie voor water) is nauwkeuriger, maar vraagt de volledige
  Sentinel-2-scènes (honderden MB per stuk) en nieuwe software.
- **Alleen de 21 warmtepunten opnieuw**: kleiner, maar zwevende stof sluit beter aan op wat het
  register begrenst.
- **Eigen pagina**: de lezer zoekt "wat ziet een satelliet" op één plek; dus een tweede sectie.

## Aan de bouwer

Kleur- en figuurkeuze, de exacte tekst, en of de spreidingsfiguur canvas of SVG is.
