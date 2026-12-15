# Vraagaanzicht Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Een pagina `/vraagaanzicht` die vanuit kan · mag · gebeurt · gemeld laat zien welke informatieobjecten, omgevingen, beslissers en beheerders erbij horen, per stap van nu naar doelbeeld.

**Architecture:** Een datamodule `usecases/vraagaanzicht.py` leest objecten en plekken uit `stelselmaquette.OBJECTEN`, voegt drie eigen tabellen toe (vragen, omgevingen met beheerders, beslissers per object en thema) en bouwt daaruit paden, knopen, opgetelde links, een tabel en een telling. Een statische pagina tekent dat als SVG-stroombeeld met een tabel eronder.

**Tech Stack:** Python 3.10, FastAPI, pytest; pagina in plain HTML/JS/SVG (geen bibliotheek, geen build).

**Spec:** `docs/superpowers/specs/2026-12-15-vraagaanzicht-design.md`

## Global Constraints

- Alle tekst op de pagina in het Nederlands; geen persoonsnamen; geen links naar `.pdf` of SharePoint.
- Geen eigen objecten of plekken: alles komt uit `stelselmaquette.OBJECTEN` en `stelselmaquette.STOP_IDS`.
- Vraagkleuren: `kan #2ecc8f`, `mag #e8b84b`, `gebeurt #4fc3f7`, `gemeld #b388ff`. Gebiedskleuren en rolkleuren uit de stelselmaquette.
- Een artikelnummer in `grondslag` alleen als het in deze bouw op wetten.overheid.nl is nagekeken; anders `lezing: True` zonder artikelnummer.
- Pagina-JS zonder `||=` en `??=` (de render-harness draait op Node 12).
- Committen per taak op branch `vraagaanzicht`; nooit pushen, de dienst niet herstarten.
- Commit-trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` en `Claude-Session: https://claude.ai/code/session_01S2tBnjZUSaMtGxRpoXBBqb`.
- Tests draaien met `.venv/bin/python -m pytest` vanuit `/mnt/nvme/workspaces/LeefomgevingLab`.

## Review Focus

1. **Plek met rol "ontbreekt"** (maatregel → "geen landelijk beeld" in stap nu): pad naar omgeving `niemand` en beheerder `niemand`, telt niet mee in het gat, geen crash. Test in Task 3.
2. **Thema waarin een object niet voorkomt** (risicobron bij thema water): object verdwijnt uit de knopen in plaats van als lege knoop te blijven; een combinatie zonder paden geeft een uitleg op de pagina, geen lege SVG. Tests in Task 3 en Task 5.
3. **Ongeldige parameters** (`stop=xyz`, `vraag=foo`, `thema=lucht`): API antwoordt 400 met de geldige waarden. Test in Task 4.
4. **Object in twee vragen bij "alle vragen"** (aanvraag in mag en gemeld): het gat telt elke plek één keer, niet per vraag. Test in Task 3.
5. **Hash met onbekende knoop** (`#knoop=obj:bestaatniet`): genegeerd, beginstand getoond. Check in de render-harness van Task 5.

---

### Task 1: Vragen, omgevingen en beheerders

**Files:**
- Create: `src/leefomgevinglab/usecases/vraagaanzicht.py`
- Test: `tests/test_vraagaanzicht.py`

**Interfaces:**
- Consumes: `stelselmaquette.OBJECTEN`, `stelselmaquette.OBJECT`, `stelselmaquette.STOP_IDS`; `vth_bronnen.BRONNEN` (`id`, `houder`).
- Produces:
  - `VRAGEN: list[dict]` met `id` (`kan|mag|gebeurt|gemeld`), `naam`, `vraag`, `wat`, `kleur`, `objecten: list[str]`
  - `VRAAG_IDS: list[str]`
  - `UITGESLOTEN: dict[str, str]` (object-id → reden); bevat precies `gezag`
  - `BESTUURSLAGEN: dict[str, dict]` met `naam`, `kleur`, `beslist: bool`; ids `rijk provincie waterschap gemeente niemand uitvoerder extern bedrijf bevoegd_gezag onbekend`
  - `BEHEERDERS: dict[str, dict]` met `naam`, `laag` (id uit `BESTUURSLAGEN`), `bron` (tekst of `vth_bronnen`-id)
  - `OMGEVINGEN: list[dict]` met `id`, `naam`, `match: list[str]` (prefixen), `beheert: list[str]` (beheerder-ids), `toelichting`
  - `omgeving_van(label: str) -> dict`: de omgeving met de langste prefix die `label` laat beginnen; `KeyError` als geen

- [ ] **Step 1: Write the failing tests**

```python
def test_vier_vragen_met_de_kleuren_van_kmg():
    assert m.VRAAG_IDS == ["kan", "mag", "gebeurt", "gemeld"]
    assert {v["id"]: v["kleur"] for v in m.VRAGEN} == {
        "kan": "#2ecc8f", "mag": "#e8b84b", "gebeurt": "#4fc3f7", "gemeld": "#b388ff"}

def test_indeling_per_vraag_zoals_in_het_ontwerp():
    per = {v["id"]: v["objecten"] for v in m.VRAGEN}
    assert per["kan"] == ["regel", "activiteit", "locatie", "begrip"]
    assert per["mag"] == ["besluit", "voorschrift", "aanvraag", "activiteit", "risicobron", "bedrijf"]
    assert per["gebeurt"] == ["meting", "inspectie", "maatregel", "stof"]
    assert per["gemeld"] == ["emissie", "aanvraag", "stof", "bedrijf"]

def test_elk_object_hoort_bij_een_vraag_of_is_uitgesloten_met_reden():
    in_vraag = {o for v in m.VRAGEN for o in v["objecten"]}
    assert in_vraag <= set(sm.OBJECT)
    assert set(m.UITGESLOTEN) == {"gezag"} and m.UITGESLOTEN["gezag"]
    assert in_vraag | set(m.UITGESLOTEN) == set(sm.OBJECT)

def test_elk_systeemlabel_hoort_bij_precies_een_omgeving():
    labels = {p["systeem"] for o in sm.OBJECTEN for pl in o["plekken"].values() for p in pl}
    for label in labels:
        treffers = [(len(x), o["id"]) for o in m.OMGEVINGEN for x in o["match"] if label.startswith(x)]
        assert treffers, label
        langste = max(treffers)[0]
        assert len([t for t in treffers if t[0] == langste]) == 1, label

def test_beheerders_bestaan_en_hebben_een_bron():
    for o in m.OMGEVINGEN:
        assert o["beheert"], o["id"]
        for b in o["beheert"]:
            assert m.BEHEERDERS[b]["laag"] in m.BESTUURSLAGEN and m.BEHEERDERS[b]["bron"]

def test_beheerders_uit_de_bronnencatalogus_zijn_hergebruikt():
    houder = {b["id"]: b["houder"] for b in vth_bronnen.BRONNEN}
    assert "Kadaster" in houder["bag"] and m.omgeving_van("BAG en BGT")["beheert"][0] == "kadaster"
    assert "RIVM" in houder["rev"] and m.omgeving_van("REV: vergunningnummer")["beheert"] == ["rivm"]
    assert m.omgeving_van("LMA: landelijke melding")["beheert"] == ["rws"]
    assert m.omgeving_van("geluidregister: plafond als getal")["beheert"] == ["rivm"]
```

- [ ] **Step 2: Run to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_vraagaanzicht.py -q`
Expected: FAIL, `ModuleNotFoundError: leefomgevinglab.usecases.vraagaanzicht`

- [ ] **Step 3: Implement the tables in `vraagaanzicht.py`**

Module-docstring: wat het aanzicht is en dat alles behalve de drie tabellen uit de stelselmaquette komt. Omgevingen (prefix → beheerders; bron tussen haken):

| id | match (prefixen) | beheert |
|---|---|---|
| hr | `Handelsregister` | kvk (`nhr`) |
| bagbgt | `BAG en BGT` | kadaster, gemeenten (`bag`, `bgt`: BAG-bronhouder is de gemeente) |
| oin | `organisatieregister` | logius (`roo`) |
| aquo | `Aquo-domeintabel` | ihw, cas (CAS: Chemical Abstracts Service, extern) |
| krw | `KRW-waterlichamen` | rws |
| zaak | `zaaksysteem`, `vergunningtekst`, `eigen gegevensdienst` | bevoegd_gezag, omgevingsdienst (lezing; Digi-V: `digiv.py`) |
| toezicht | `toezichtsysteem`, `toezichtsystemen` | bevoegd_gezag, omgevingsdienst |
| plan | `plan- en regelsystemen` | bevoegd_gezag |
| lvbb | `LVBB en Ozon` | koop, rws (`bekendmakingen`, `dso_ozon`) |
| loket | `Omgevingsloket` | rws (`dso_ozon`: DSO-LV) |
| stelselcat | `Stelselcatalogus en IPLO` | geonovum, rws (`stelselcatalogus`; IPLO: nakijken, anders lezing) |
| rev | `REV` | rivm (`rev`) |
| atlas | `Atlas voor een Schone Maas` | smwk (`connectors/smwk_atlas.py`) |
| geluidregister | `geluidregister` | rivm (`imgeluid.py`) |
| eprtr | `E-PRTR` | rivm (`emissieregistratie`) |
| emjv | `jaarverslag bedrijf` | bedrijf, rvo (`emjv`) |
| wkp | `Waterkwaliteitsportaal` | ihw |
| meetnet | `meetnetten` | waterschappen, rws |
| lma | `LMA` | rws (`lma`) |
| rmba | `rMBA` | uit `rmba.py`/HERKOMST als daar een beheerder staat, anders onbelegd |
| gir | `GIR` | gir2 (`modellen.py`: GIR 2.0-programma, BRZO+) |
| vthkern | `VTH-kerninformatie` | onbelegd |
| ds-water, ds-ev, ds-geluid, ds-afval, ds-toezicht | `dataspace water`, `dataspace externe veiligheid`, `dataspace geluid`, `dataspace afval`, `dataspace toezicht` | onbelegd |
| niemand | `geen ` | niemand |

Beheerders en hun laag: kvk, kadaster, logius, rws, koop, rivm, rvo → `rijk`; gemeenten → `gemeente`; waterschappen → `waterschap`; ihw, geonovum, omgevingsdienst, gir2 → `uitvoerder`; cas, smwk → `extern`; bedrijf → `bedrijf`; bevoegd_gezag → `bevoegd_gezag`; onbelegd → `onbekend`; niemand → `niemand`. Kleuren per bestuurslaag zelf kiezen, onderscheidbaar op donkere achtergrond.

- [ ] **Step 4: Run to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_vraagaanzicht.py -q`
Expected: 6 passed

- [ ] **Step 5: Commit** (`git add` de twee bestanden; bericht "Vraagaanzicht: vragen, omgevingen en beheerders")

---

### Task 2: Wie beslist, met nagekeken grondslag

**Files:**
- Modify: `src/leefomgevinglab/usecases/vraagaanzicht.py`
- Test: `tests/test_vraagaanzicht.py`

**Interfaces:**
- Produces:
  - `BESLIST: dict[str, dict[str, list[dict]]]`: object-id → `{"standaard": [...], "<thema>": [...]}`; elke regel `{"laag": str, "grondslag": str | None, "lezing": bool, "toelichting": str}`
  - `beslist(obj: str, thema: str | None) -> list[dict]`: de regels voor dat thema, anders `standaard`; bij `thema=None` de vereniging over `standaard` en alle thema's van het object, ontdubbeld op `laag`

- [ ] **Step 1: Write the failing tests**

```python
def test_elk_object_in_een_vraag_heeft_een_beslisser():
    for o in {o for v in m.VRAGEN for o in v["objecten"]}:
        assert m.BESLIST[o]["standaard"], o

def test_elke_beslisregel_heeft_een_grondslag_of_is_lezing():
    for o, per in m.BESLIST.items():
        assert set(per) <= {"standaard", "water", "ev", "geluid", "afval"}, o
        for regels in per.values():
            for r in regels:
                assert m.BESTUURSLAGEN[r["laag"]]["beslist"], (o, r)
                assert r["grondslag"] or r["lezing"], (o, r)
                assert r["toelichting"]

def test_waarneming_eigen_opgave_en_referentie_beslist_niemand():
    for o in ["meting", "emissie", "stof", "bedrijf", "begrip"]:
        assert [r["laag"] for r in m.beslist(o, None)] == ["niemand"], o

def test_regels_komen_van_alle_vier_de_bestuurslagen():
    assert {r["laag"] for r in m.beslist("regel", None)} == {"rijk", "provincie", "waterschap", "gemeente"}

def test_seveso_bij_de_provincie():
    assert [r["laag"] for r in m.beslist("besluit", "ev")] == ["provincie"]
```

- [ ] **Step 2: Run to verify they fail** (`AttributeError: BESLIST`)

- [ ] **Step 3: Verify the legal basis, then fill `BESLIST`**

Kijk elk artikel na op wetten.overheid.nl (Omgevingswet, Omgevingsbesluit) vóór het in `grondslag` komt. Startpunt uit de spec §4.1:
- regel: gemeente (omgevingsplan), waterschap (waterschapsverordening), provincie (omgevingsverordening), rijk (algemene rijksregels).
- activiteit: rijk, gemeente, waterschap — lezing.
- besluit, voorschrift, aanvraag, inspectie, maatregel: standaard gemeente; `ev` provincie (Seveso); `water` waterschap en rijk (RWS bij rijkswater), plus gemeente voor indirecte lozing; `geluid` en `afval` naar wat de bron zegt. Toezicht en handhaving volgen het bevoegd gezag (handhavingsartikel nakijken).
- risicobron: provincie en gemeente; buisleidingen nakijken.
- locatie: gemeente (BAG), rijk en waterschap (KRW-waterlichamen) — lezing.
- meting, emissie, stof, bedrijf, begrip: niemand, toelichting "waarneming", "eigen opgave", "referentie" of "registratie".

Niet nagekeken → `grondslag: None, lezing: True`.

- [ ] **Step 4: Run to verify they pass** (11 passed in totaal)

- [ ] **Step 5: Commit** ("Vraagaanzicht: wie beslist, met grondslag of als lezing")

---

### Task 3: Paden, knopen, links en het gat

**Files:**
- Modify: `src/leefomgevinglab/usecases/vraagaanzicht.py`
- Test: `tests/test_vraagaanzicht.py`

**Interfaces:**
- Produces:
  - `paden(stop: str, vraag: str | None = None, thema: str | None = None) -> list[dict]`: één pad per (vraag, object, plek). Velden `id` (`"{vraag}|{obj}|{zone}:{rij}|{systeem}"`), `vraag`, `object`, `zone`, `rij`, `rol`, `systeem`, `omgeving`, `thema` (rij bij zone `thema`, anders het filter), `beslist: list[str]`, `beheert: list[str]`. Filter `thema`: object moet het thema in `themas` hebben, plekken in zone `thema` alleen met `rij == thema`.
  - `gat(stop: str, thema: str | None = None) -> dict`: `{"plekken": int, "gat_plekken": int, "objecten": int, "gat_objecten": [obj-id]}`. Telt unieke (object, zone, rij, systeem), dus niet per vraag. Een plek telt niet mee als het object alleen `niemand` als beslisser heeft, of als alle beheerders laag `onbekend` of `niemand` hebben. Gat: geen beheerder met laag `bevoegd_gezag` of met een laag in de beslislagen.
  - `analyse(stop: str = "nu", vraag: str | None = None, thema: str | None = None) -> dict` met sleutels `vragen`, `stappen` (uit `sm.STOPS`: id, label, jaren), `themas`, `bestuurslagen`, `rollen` (`sm.ROLLEN`), `gebieden` (id, naam, kleur van `sm.ZONE`), `knopen` (vijf lijsten `vraag object omgeving beslist beheert`; elke knoop `id`, `naam`, `kolom`, `groep`, `kleur`, `n`, `info`), `links` (`van`, `naar`, `paden: [pad-id]`, `rol` alleen bij object→omgeving), `tabel` (per vraag rijen met object, omgeving, rol, systeem, beslist met grondslag, beheert), `telling` (`gat(stop, thema)` plus aantallen knopen), `herkomst`.
  - Knoop-id's: `vraag:<id>`, `obj:<id>`, `omg:<id>`, `laag:<id>`, `org:<id>`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("stop", sm.STOP_IDS)
def test_links_verwijzen_naar_bestaande_knopen(stop):
    d = m.analyse(stop)
    ids = {k["id"] for kol in d["knopen"].values() for k in kol}
    assert all(kol for kol in d["knopen"].values())
    for l in d["links"]:
        assert l["van"] in ids and l["naar"] in ids and l["paden"]

def _telt(x):
    lagen = {m.BEHEERDERS[b]["laag"] for b in x["beheert"]}
    return x["beslist"] != ["niemand"] and not lagen <= {"onbekend", "niemand"}

def test_ontbrekende_plek_gaat_naar_niemand_en_telt_niet_in_het_gat():
    p = [p for p in m.paden("nu", "gebeurt") if p["object"] == "maatregel" and p["rol"] == "ontbreekt"]
    assert p and p[0]["omgeving"] == "niemand" and p[0]["beheert"] == ["niemand"] and not _telt(p[0])
    assert m.gat("nu")["plekken"] == len({(x["object"], x["zone"], x["rij"], x["systeem"])
                                          for x in m.paden("nu") if _telt(x)})

def test_object_buiten_het_thema_verdwijnt():
    ids = {k["id"] for k in m.analyse("nu", thema="water")["knopen"]["object"]}
    assert "obj:risicobron" not in ids

def test_gat_telt_een_plek_een_keer_ook_in_twee_vragen():
    aanvraag = [p for p in m.paden("nu") if p["object"] == "aanvraag" and _telt(p)]
    assert {p["vraag"] for p in aanvraag} == {"mag", "gemeld"}
    uniek = {(p["zone"], p["rij"], p["systeem"]) for p in aanvraag}
    assert len(aanvraag) == 2 * len(uniek)  # elke plek twee keer als pad ...
    assert m.gat("nu")["plekken"] < len([p for p in m.paden("nu") if _telt(p)])  # ... maar één keer geteld

def test_rev_kopie_van_seveso_besluit_is_een_gat():
    p = [p for p in m.paden("nu", "mag", "ev") if p["object"] == "besluit" and p["omgeving"] == "rev"]
    assert p[0]["beslist"] == ["provincie"] and p[0]["beheert"] == ["rivm"]
    assert "besluit" in m.gat("nu", "ev")["gat_objecten"]

def test_doelbeeld_heeft_minder_kopieen_dan_nu():
    kopie = lambda s: sum(1 for p in m.paden(s) if p["rol"] == "kopie")
    assert kopie("doel") < kopie("nu")
```

- [ ] **Step 2: Run to verify they fail** (`AttributeError: analyse`)

- [ ] **Step 3: Implement `paden`, `gat`, `analyse`**

Links tussen naburige kolommen, opgeteld per (van, naar) en bij object→omgeving ook per rol: vraag→object, object→omgeving, omgeving→beslist (per laag van het pad), beslist→beheert (per paar laag × beheerder). Knoop `n` = aantal paden erdoor. `herkomst`: drie regels (stelselmaquette; omgevingen en beheerders, met de `vth_bronnen`-ids; beslissers, met het aantal regels met grondslag en het aantal als lezing).

- [ ] **Step 4: Run to verify they pass** (alle tests in het bestand groen)

- [ ] **Step 5: Commit** ("Vraagaanzicht: paden, links en het gat tussen beslissen en beheren")

---

### Task 4: Route, API, indeling en vindbaarheid

**Files:**
- Modify: `src/leefomgevinglab/geluidsmeter/api.py` (import bij regel 85; routes na `/api/stelselmaquette`, regel 624)
- Modify: `src/leefomgevinglab/usecases/structuur.py` (`_EIGEN`, na de stelselmaquette-regel 199)
- Modify: `src/leefomgevinglab/static/index.html` (kaart na de stelselmaquette-kaart, regel 178)
- Modify: `src/leefomgevinglab/static/stelselmaquette.html` (link in de inleiding)
- Create: `src/leefomgevinglab/static/vraagaanzicht.html` (geraamte: kop, `fetch("/api/vraagaanzicht...")`, lege containers `va-knoppen`, `va-stroom`, `va-paneel`, `va-tabel`, `va-telling`, `va-herkomst`)
- Test: `tests/test_vraagaanzicht.py`

**Interfaces:**
- Consumes: `analyse(stop, vraag, thema)`, `VRAAG_IDS`, `sm.STOP_IDS`, `gat`.
- Produces: `GET /vraagaanzicht` (HTML), `GET /api/vraagaanzicht?stop=&vraag=&thema=` (JSON van `analyse`; leeg of `alle` = geen filter; ongeldig → 400 met `detail` dat de geldige waarden noemt).

- [ ] **Step 1: Write the failing tests**

```python
def test_route_en_api(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    c = TestClient(app)
    r = c.get("/vraagaanzicht")
    assert r.status_code == 200 and "/api/vraagaanzicht" in r.text and 'id="lab-hoofdbalk"' in r.text
    d = c.get("/api/vraagaanzicht?stop=doel&vraag=mag&thema=alle").json()
    assert {k["id"] for k in d["knopen"]["vraag"]} == {"vraag:mag"}

@pytest.mark.parametrize("q,geldig", [("stop=xyz", "federeren"), ("vraag=foo", "gebeurt"),
                                     ("thema=lucht", "geluid")])
def test_ongeldige_parameter_geeft_400(q, geldig, monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    r = TestClient(app).get(f"/api/vraagaanzicht?{q}")
    assert r.status_code == 400 and geldig in r.json()["detail"]

def test_staat_in_de_indeling_onder_eenheid_van_taal():
    p = {x["pad"]: x for x in structuur._EIGEN}["/vraagaanzicht"]
    assert p["tab"] == "taal" and p["soort"] == "model" and p["label"] == "Vraagaanzicht"

def test_vindbaar_vanaf_home_en_de_maquette_en_kaart_klopt():
    home = (STATIC / "index.html").read_text()
    g = m.gat("nu")
    assert 'href="/vraagaanzicht"' in home and 'href="/vraagaanzicht"' in (STATIC / "stelselmaquette.html").read_text()
    assert f'Op {g["gat_plekken"]} van {g["plekken"]} plekken beheert een ander dan wie beslist' in home
```

- [ ] **Step 2: Run to verify they fail** (404 op `/vraagaanzicht`)

- [ ] **Step 3: Implement routes, `_EIGEN`-regel, kaart, link en geraamte**

`_EIGEN`-regel: `titel` "Vraagaanzicht: kan, mag, gebeurt, gemeld", `kort` één zin, `modellen` `["cim", "imev", "gir", "rmba", "digiv", "imgeluid"]`, `bronnen` `["rev", "cvgg"]`, `kennis` `[]`, `ook` `["water", "geluid", "ev", "afval"]`. Kaart met `pill nieuw` en de `src`-regel uit de test, met de getallen van `gat("nu")` ingevuld.

- [ ] **Step 4: Run to verify they pass**, plus `tests/test_structuur.py` (subtabs nemen de pagina vanzelf op).

- [ ] **Step 5: Commit** ("Vraagaanzicht: route, API, indeling en kaart op home")

---

### Task 5: Het stroombeeld en de tabel

**Files:**
- Modify: `src/leefomgevinglab/static/vraagaanzicht.html`
- Test: `tests/test_vraagaanzicht.py`; render-harness `/mnt/nvme/cache/claude-1001/-home-bob/714a189f-7db6-4b4b-a161-d0751601fd1b/scratchpad/render/va.js` (buiten de repo)

**Interfaces:**
- Consumes: de JSON van Task 4.
- Produces: in het `<script type="module">` de globale functies `start()` en `teken()` en de toestand `S = {stop, vraag, thema, knoop}`, zodat de harness ze kan aanroepen.

- [ ] **Step 1: Write the failing tests**

```python
def test_pagina_ontsnapt_alle_tekst():
    html = PAGINA.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:k|l|p|r|v|o|b|d|t|g|x)\.\w+(?:\.\w+)?\}", script)

def test_geen_persoonsnamen_of_documentlinks():
    tekst = PAGINA.read_text() + Path(m.__file__).read_text()
    assert ".pdf" not in tekst.lower() and "sharepoint" not in tekst.lower()

def test_pagina_kent_lege_combinaties_en_mobiel():
    html = PAGINA.read_text()
    assert "Geen paden voor deze combinatie" in html
    assert "@media (max-width: 760px)" in html and "overflow-x: auto" in html
```

- [ ] **Step 2: Run to verify they fail**

- [ ] **Step 3: Implement de pagina**

- Bovenaan: knoppen kan · mag · gebeurt · gemeld · alle (vraagkleuren), stappen, thema's. Beginstand alle/nu/alle. Elke wijziging haalt de API opnieuw op.
- SVG: vijf kolommen. Knoophoogte ∝ `n` (minimum 18 px). Volgorde binnen een kolom: eerst `groep` (vraagvolgorde, gebied, bestuurslaag), daarbinnen één barycenter-pass van links naar rechts. Links als kubische Bézier-banden, breedte ∝ `paden.length`; object→omgeving in rolkleur, ontbreekt gestippeld. Omgevingen in banden met gebiedskleur en gebiedsnaam.
- Klik of hover op een knoop: paden erdoor op volle sterkte, de rest op 0.12; paneel `va-paneel` toont `info`, grondslag of "lezing van het lab", en links naar de maquette (`/stelselmaquette`) en de bronpagina's. Selectie in de hash `#vraag=&stap=&thema=&knoop=`; onbekende waarden negeren. Knop "Kopieer link".
- Geen paden: in plaats van de SVG de tekst "Geen paden voor deze combinatie" met welke filters dat veroorzaken.
- Tabel per vraag: object · omgeving (rol) · beslist (met grondslag) · beheert. Op ≤760 px de tabel eerst, de SVG in een container met `overflow-x: auto`.
- `va-telling`: de gatzin uit Task 4 voor de gekozen stap en het thema. `va-herkomst`: de drie herkomstregels.

- [ ] **Step 4: Run de tests en de render-harness**

Run: `.venv/bin/python -m pytest tests/test_vraagaanzicht.py -q` → alles groen.
Schrijf de API-uitvoer voor alle stop × vraag × thema naar `render/va.json` en draai `node render/va.js src/leefomgevinglab/static/vraagaanzicht.html` (zelfde opzet als `render/sm.js`: fake DOM, `fetch` uit `va.json`, `??` vervangen). Elke combinatie en elke knoop selecteren; plus hash `#knoop=obj:bestaatniet`.
Expected: `controles N fout 0`.

- [ ] **Step 5: Kijk in een echte browser**

Tijdelijke server op poort 8899 op de achtergrond (`.venv/bin/uvicorn leefomgevinglab.geluidsmeter.api:app --port 8899`); screenshots met Playwright (`python3`, chromium met `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`) van desktop alle/nu, desktop mag/ev met `obj:besluit` geselecteerd, en mobiel 390 px. Controleer leesbaarheid; is alle/nu een bord spaghetti, zet de beginstand op `mag` (spec §4.3) en pas de test aan. Server weer stoppen.

- [ ] **Step 6: Commit** ("Vraagaanzicht: stroombeeld, tabel en paneel")

---

### Task 6: Notitie en volledige suite

**Files:**
- Modify: `CLAUDE.md` (project): onder de stelselmaquette-notitie een korte notitie over `/vraagaanzicht`: wat het toont, dat objecten en plekken uit de stelselmaquette komen, de regel over grondslag versus lezing, en de gat-telling per plek.

- [ ] **Step 1: Run de volledige suite**

Run: `timeout 900 .venv/bin/python -m pytest -q`
Expected: alles groen (minstens 1909 passed plus de nieuwe tests).

- [ ] **Step 2: Commit** ("Vraagaanzicht: notitie in CLAUDE.md")
