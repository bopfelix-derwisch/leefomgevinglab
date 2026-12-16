# Satelliet en toezicht — implementatieplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Een pagina `/satelliet` in de Water-tab die laat zien wat open satellietdata kan zien (eigen indeling) en een proef draait: is het water bij vergunde warmtelozingen op de Maas op Landsat-opnamen warmer dan de omgeving.

**Architecture:** Twee pure modules in `usecases/satelliet/` (de lijst met waarnemingen; de warmteanalyse op numpy-arrays), één script dat Landsat-vensters ophaalt via de STAC- en data-API van Planetary Computer en een JSON schrijft, en een route + statische pagina die alleen die JSON en de lijst lezen.

**Tech Stack:** Python 3, numpy, pyproj, FastAPI, vanilla JS; geen nieuwe afhankelijkheden.

**Spec:** `docs/superpowers/specs/2026-12-16-satelliet-design.md`

## Global Constraints
- Geen nieuwe afhankelijkheid (geen rasterio/GDAL); `.npy` lezen met `np.load(..., allow_pickle=False)`.
- De plaat van RWS niet letterlijk: geen "Wat zien we van bovenaf", geen "Eerder zien, gerichter inspecteren", geen "68 signalen", geen verwijzing naar de plaat.
- Signaaltaal: nooit "overtreding", "in strijd met" of "veroorzaakt door".
- Geen persoonsnamen, geen `.pdf`- of SharePoint-links; een in de bron gemaskeerde naam blijft gemaskeerd.
- Geen externe aanroep bij een pageview: de pagina leest de JSON van het script.
- Uitvoer van het script: config `leefomgevinglab.satelliet.warmte_pad`, standaard `/mnt/nvme/geluidsmeter/data/external/satelliet/warmte.json`; vensters in de map `vensters/` ernaast.
- Landsat: collectie `landsat-c2-l2`, platform landsat-8/9, `eo:cloud_cover < 15`, periode `2025-05-01/2026-09-30`, assets `lwir11` en `qa_pixel`; K = `lwir11 × 0.00341802 + 149.0`; `lwir11 == 0` is geen waarde.

## Review Focus
1. Oeverpixels: een venster waarin alleen oeverpixels warm zijn mag geen "warmer" opleveren (erosie van het watermasker).
2. Een lozingspunt zonder zuiver water in de buurt (smalle beek, kanaal): oordeel "te smal", geen fout.
3. Ontbrekende JSON (script nooit gedraaid): API en pagina tonen "nog niet opgehaald", geen 500.
4. Vulwaarden (`lwir11 == 0`, QA-fill) mogen niet als 149 K = −124 °C meetellen.
5. De gemaskeerde vestigingsnaam uit het register komt ongewijzigd op de pagina; geen naam wordt toegevoegd.

---

### Task 1: De lijst met waarnemingen

**Files:**
- Create: `src/leefomgevinglab/usecases/satelliet/__init__.py` (leeg), `src/leefomgevinglab/usecases/satelliet/waarnemingen.py`
- Test: `tests/test_satelliet_waarnemingen.py`

**Interfaces:**
- Produces: `BRONNEN: dict[str, dict]` (sleutels `naam, resolutie, herhaling, toegang, url`), `GROEPEN: list[dict]` (`id, kop`), `WAARNEMINGEN: list[dict]` (`id, groep, wat, bronnen: list[str], oordeel: "ja"|"deels"|"nee", waarom, vraag: "gebeurt"|"gemeld", tabs: list[str]`), `telling() -> dict` (`{"totaal": int, "ja": int, "deels": int, "nee": int, "per_groep": {groep: int}}`).

Inhoud, in eigen woorden (oordeel tussen haakjes):
- **Groepen:** water, bodem en dijken, ruimtegebruik, lucht, calamiteiten.
- **Bronnen:** `s1` Sentinel-1 radar (10–20 m, om de paar dagen, ziet door wolken), `s2` Sentinel-2 (10–20 m, 2–3 dagen, wolken), `s3` Sentinel-3 (300 m kleur, 1 km temperatuur, dagelijks), `s5p` Sentinel-5P (≈ 5 km, dagelijks), `landsat` Landsat 8/9 thermisch (100 m, 8 dagen), `egms` EGMS bodembeweging (meetpunten, jaarlijks, registratie), `ahn` AHN (PDOK, eens in de paar jaar), `luchtfoto` luchtfoto PDOK (jaarlijks, 8–25 cm), `nso` Satellietdataportaal NSO (50 cm, alleen na intake), `ems` Copernicus EMS (kaarten bij een ramp), `modis` MODIS actieve branden (1 km).
- **Water:** warm water bij een lozingspunt (landsat; deels), troebel of verkleurd water stroomafwaarts (s2; deels), algen in plassen en meren (s2, s3; ja), droogvallende oevers en watergangen (s1, s2; ja), olie op het water (s1; deels).
- **Bodem en dijken:** zakken of schuiven van dijken, wegen en tankparken (egms; ja), droogte en bodemvocht (s1, s2, landsat; ja), kwel achter een dijk (landsat, s2; deels), afkalvende oevers en verschuivende zandbanken (s2, ahn, luchtfoto; deels).
- **Ruimtegebruik:** nieuwe gronddepots en ophogingen (ahn, s2; deels), afval of opslag waar dat niet hoort (luchtfoto; deels), bouwen zonder bekende vergunning (luchtfoto, s2; deels), steigers, ligplaatsen, schepen en kampementen (nso, luchtfoto; nee), bomen en struiken op dijken en langs infrastructuur (luchtfoto, ahn, s2; deels).
- **Lucht:** stikstofdioxide boven industriegebieden (s5p; deels, vraag `gemeld`, tabs `water`, `ev`), grote methaanlekken (s5p, s2; nee).
- **Calamiteiten:** brandschade aan bermen en natuur (s2, modis; ja), overstroomd gebied (s1, ems; ja), stormschade en omgevallen bomen (luchtfoto, s2; deels).

Elke `waarom` noemt de beperking die het oordeel bepaalt (resolutie, herhaling, wolken, toegang).

- [ ] **Step 1: Write the failing tests**
```python
def test_elke_waarneming_is_compleet_en_verwijst_naar_bestaande_bronnen():
    for w in m.WAARNEMINGEN:
        assert w["oordeel"] in {"ja", "deels", "nee"} and w["vraag"] in {"gebeurt", "gemeld"}
        assert w["waarom"] and w["wat"] and set(w["bronnen"]) <= set(m.BRONNEN)
        assert w["groep"] in {g["id"] for g in m.GROEPEN}

def test_telling_klopt():
    t = m.telling()
    assert t["totaal"] == len(m.WAARNEMINGEN) == 19
    assert t["ja"] + t["deels"] + t["nee"] == t["totaal"]

def test_de_warmteproef_staat_in_de_lijst():
    assert m.waarneming("warmte")["bronnen"] == ["landsat"]

def test_geen_letterlijke_plaat_en_geen_vaststellingstaal():
    tekst = Path(m.__file__).read_text().lower()
    for verboden in ("wat zien we van bovenaf", "eerder zien", "68 signalen", "overtreding",
                     "in strijd met", ".pdf"):
        assert verboden not in tekst
```
- [ ] **Step 2: Run, expect FAIL** — `PYTHONPATH=src .venv/bin/python -m pytest tests/test_satelliet_waarnemingen.py -q` → ModuleNotFoundError.
- [ ] **Step 3: Implement** `waarnemingen.py` with the content above and `waarneming(id) -> dict` (KeyError bij onbekend id).
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** `feat: satelliet — wat open satellietdata kan zien, in eigen indeling`.

### Task 2: De warmteanalyse

**Files:**
- Create: `src/leefomgevinglab/usecases/satelliet/warmte.py`
- Test: `tests/test_satelliet_warmte.py`

**Interfaces:**
- Produces:
  - `temperatuur_c(lwir: np.ndarray) -> np.ndarray` (float, `nan` waar `lwir == 0`)
  - `zuiver_water(qa: np.ndarray, marge_px: int = 2) -> np.ndarray[bool]` (bit 7 water én bit 6 helder, daarna erosie met een vierkant van `2·marge_px+1`; randpixels van het venster tellen als land)
  - `afstanden_m(shape: tuple[int,int], bbox: tuple[float,float,float,float], punt: tuple[float,float]) -> np.ndarray` (bbox `minlon, minlat, maxlon, maxlat`, pixelmiddens, equirectangulair)
  - `vergelijk(temp, water, afstand, dichtbij_m=150, ring_m=(300, 1500), min_dicht=3, min_ring=30) -> dict | None` (`dichtbij_c, omgeving_c, verschil_c, n_dicht, n_ring`, medianen afgerond op 0,1; `None` als te weinig pixels)
  - `oordeel(verschillen: list[float]) -> str`: `"te smal"` bij < 3; `"warmer"` als mediaan ≥ `DREMPEL_C` (1,0) én ≥ de helft ≥ 1,0; anders `"niet te onderscheiden"`
  - `lozingspunten(register: list[dict], ids: list[str]) -> list[dict]` (per `(id, rd)` één punt: `id, naam, plaats, kenmerk, rd, voorschriften: list[str]` als "Warmte 2 megajoule per seconde"; alleen parameter Warmte of Temperatuur, rd niet leeg)
  - `samenvatting(punten: list[dict]) -> dict` (aantal per oordeel)
- Consumes: register zoals `api._toezicht_register()` en `toezicht.register.identiteiten()` hem leveren.

- [ ] **Step 1: Write the failing tests** (synthetische arrays):
  - `test_vulwaarde_is_geen_temperatuur`: `temperatuur_c(np.array([[0, 44457]]))` → `[nan, ≈27,8]`.
  - `test_oeverpixels_vallen_weg_door_erosie`: een 20×20-venster, water in kolom 5–14, één warme rij oeverpixels in kolom 5; `zuiver_water(..., 2)` houdt alleen kolom 7–12.
  - `test_alleen_warme_oever_geeft_geen_verschil`: water 20 °C midden, 32 °C op de oever, punt aan de oever → `vergelijk` geeft `verschil_c` ≈ 0 of `None`, nooit ≥ 1.
  - `test_warme_kern_bij_het_punt_geeft_verschil`: zuiver water 20 °C, 24 °C binnen 150 m → `verschil_c == 4.0`.
  - `test_te_weinig_water_geeft_none`.
  - `test_oordeel_drempels`: `[]`/`[3, 3]` → "te smal"; `[1.2, 1.5, 0.2]` → "warmer"; `[1.2, 0.1, 0.0, 0.3]` → "niet te onderscheiden".
  - `test_lozingspunten_uit_register`: twee vestigingen, één met Warmte en één met alleen Zink → één punt met de tekst "Warmte 2 megajoule per seconde"; twee voorschriften op hetzelfde `rd` → één punt; een leeg `rd` → overgeslagen.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `warmte.py` (constanten `SCHAAL = 0.00341802`, `OFFSET_K = 149.0`, `DREMPEL_C = 1.0`).
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** `feat: satelliet — warmteanalyse op Landsat-vensters`.

### Task 3: Het ophaalscript

**Files:**
- Create: `scripts/24_fetch_landsat_warmte.py`
- Test: `tests/test_satelliet_script.py`

**Interfaces:**
- Consumes: Task 2, `api._toezicht_register`, `toezicht.register.identiteiten`.
- Produces: JSON `{"gemaakt": "YYYY-MM-DD", "periode": "...", "bron": "...", "punten": [{id, naam, plaats, kenmerk, rd, lonlat, voorschriften, opnamen: [{item, datum, dichtbij_c, omgeving_c, verschil_c, n_dicht, n_ring}], n_opnamen, n_bruikbaar, mediaan_verschil_c, oordeel, kaart: {item, datum, bbox, punt_px, grid: list[list[float|None]]} | None}], "samenvatting": {...}}`.
- Pure helpers in het script, getest: `stac_query(lon, lat) -> dict`, `bbox_rond(lon, lat, halve_m=1500) -> tuple`, `punt_resultaat(punt, metingen) -> dict` (mediaan, oordeel; kaart = de bruikbare opname met de grootste `n_ring`, grid op 1 decimaal met `None` voor niet-water, elke 2e pixel).

- [ ] **Step 1: Failing tests** voor de drie helpers (query bevat collectie, platform, wolkfilter, periode en `intersects` Point; bbox is ±1500 m; `punt_resultaat` met drie bruikbare en één `None`-meting geeft `n_bruikbaar == 3` en het juiste oordeel).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**: per punt STAC-zoektocht (POST `https://planetarycomputer.microsoft.com/api/stac/v1/search`), per item venster via `.../api/data/v1/item/bbox/{bbox}.npy?collection=landsat-c2-l2&item=..&assets=lwir11&assets=qa_pixel`, cache per `item__id.npy`, `np.load(allow_pickle=False)`, `vergelijk`, `punt_resultaat`, JSON wegschrijven. `--max-opnamen` (standaard alle) voor een snelle proef.
- [ ] **Step 4: Run tests PASS**, dan live: `PYTHONPATH=src .venv/bin/python scripts/24_fetch_landsat_warmte.py --max-opnamen 3` — verwacht een JSON met 21 punten.
- [ ] **Step 5: Commit** `feat: satelliet — script dat Landsat-vensters bij warmtelozingen ophaalt`.

### Task 4: Route, pagina en plek in het dossier

**Files:**
- Modify: `src/leefomgevinglab/geluidsmeter/api.py` (routes `/satelliet`, `/api/satelliet`), `src/leefomgevinglab/usecases/water_hub.py` (lid `satelliet` na `toezicht`), `src/leefomgevinglab/usecases/structuur.py` (`BRONNEN["landsat"]`, `_WATER_BRON` `^Landsat`, `_WATER_SOORT["satelliet"] = "lab"`), `src/leefomgevinglab/static/toezicht.html` (zie-ook-regel naar `/satelliet`), `tests/test_water_hub.py` (20 → 21)
- Create: `src/leefomgevinglab/static/satelliet.html`
- Test: `tests/test_satelliet_pagina.py`

**Interfaces:**
- `/api/satelliet` → `{"groepen", "waarnemingen", "bronnen", "telling", "warmte"}`; `warmte` is de JSON van Task 3, of `{"beschikbaar": false}` als het bestand ontbreekt.
- water_hub-lid: `live: ["Landsat 8/9 via Planetary Computer (momentopname)", "Atlas voor een Schone Maas"]`, `synthetisch: []`.

- [ ] **Step 1: Failing tests**: route 200 met `__WATERNAV__` vervangen; API zonder bestand geeft `beschikbaar: false`; API met een kleine fixture-JSON geeft de punten door; pagina bevat "Geen opnamen" / "nog niet opgehaald"-teksten en `@media (max-width: 760px)`; esc-test zoals `test_vraagaanzicht`; geen plaatzinnen, geen `.pdf`, geen "overtreding"; `/satelliet` staat in `structuur.paginas()` en in `water_hub`; `/toezicht` linkt naar `/satelliet`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** routes, hub-lid, structuur, pagina: intro (wat het lab hier doet en niet doet), de proef (tabel per lozingspunt met oordeel; klik toont canvas-temperatuurkaart met het lozingspunt en de 150 m-cirkel), de lijst per groep met bron en oordeel, beperkingen, bronnen met item-id's.
- [ ] **Step 4: Run tests PASS, volledige suite groen.**
- [ ] **Step 5: Commit** `feat: satelliet — pagina in het waterdossier`.

### Task 5: Live draaien, controleren, vastleggen

- [ ] **Step 1:** Script volledig draaien; uitkomst per oordeel noteren.
- [ ] **Step 2:** Pagina renderen met de echte JSON (node-harnas of browser, desktop + 390 px).
- [ ] **Step 3:** `CLAUDE.md`: korte notitie (bron, script, methode, uitkomst, plaatbesluit).
- [ ] **Step 4:** Volledige suite; commit `docs: satelliet in CLAUDE.md`.
