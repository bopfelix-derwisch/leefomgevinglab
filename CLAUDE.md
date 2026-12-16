# LeefomgevingLab — Claude Code instructies

> **Machine-breed:** `~/.claude/CLAUDE.md` (gedeelde faciliteiten + valkuilen) en `ORIN3_SYSTEEM.md` — niet hier herhalen.
> **Domein:** Edge & Geo (deelt geo-basisdata met `waterlab`). **Start via** `orin3` → window `leefomgevinglab` (pad `/mnt/nvme/workspaces/LeefomgevingLab`) voor consistente memory.
> Voorheen het losse project *Geluidsmeter*; geluid is nu één use-case hierin. Paden/mappen die nog `geluidsmeter` heten (o.a. de NVMe-datadir) zijn **niet** fout — die naam is bewust niet meeverhuisd.

Lees altijd eerst: `CLAUDE_NOTES.md`
Dan: `core/config.yaml`

---

## ⚠️ Kritieke waarschuwingen

| # | Valkuil | Correct |
|---|---------|---------|
| 1 | `find ~` **bevriest** op orin3 | Gebruik `ls` of specifieke paden |
| 2 | Poort **8791** is bezet | Door `felix-nazaten/upload_server.py` — LeefomgevingLab gebruikt **8792** |
| 3 | NVMe data-dirs vereisen **sudo** | `sudo mkdir /mnt/nvme/geluidsmeter/... && sudo chown bob:bob` |
| 4 | C922 mic is **gedeeld** met Derwisch ritueel.py | Conflict als ritueel.py opneemt — check eerst |
| 5 | `core/location_private.yaml` **nooit committen** | Staat in .gitignore — bevat echte coördinaten |
| 6 | Data staat op **NVMe**, niet in de repo | `/mnt/nvme/geluidsmeter/data/` — staat ook in .gitignore |

---

## Pushen mag hier zelfstandig

**Afwijking van de machine-brede regel.** `~/.claude/CLAUDE.md` zegt "committen mag zelfstandig,
pushen nooit" — voor dít project heeft Bob dat op 2026-11-28 opgeheven: *"Push en doe dat
voortaan altijd hier."* Pushen naar `origin/master` hoeft dus niet meer per keer gevraagd te
worden.

Wat daarmee **niet** vervalt, want dat was de reden achter die regel en niet de regel zelf:
- Eerst de suite groen (en live geverifieerd waar dat kan), dan pas pushen.
- Alleen wat bij de taak hoort; geen ongerelateerde untracked bestanden meenemen.
- Nooit op `master` beginnen met werk — eerst een branch, dan mergen.
- De drie bestanden die nooit mee mogen: de twee `LeefomgevingLab architectuuropzet v0_*.md`
  en `notebooks/meting_vs_norm.png`.
- `core/location_private.yaml` blijft buiten elke commit.

Voor de andere projecten op orin3 geldt de machine-brede regel onverkort.

---

## Repo-locatie

| Repo | Pad | Remote |
|------|-----|--------|
| LeefomgevingLab | `/home/bob/LeefomgevingLab` (symlink → `/mnt/nvme/workspaces/LeefomgevingLab`) | https://github.com/bopfelix-derwisch/leefomgevinglab |

Push met: `git push origin master`
> Repo hernoemd `geluidsmeter` → `leefomgevinglab` (2026-07-29); `origin` bijgewerkt, oude URL redirect (301).

---

## Services (draaien — status 2026-08-31)

| Unit | Staat | Wat |
|---|---|---|
| `leefomgevinglab-api.service` | enabled + active | FastAPI op **8792** (`uvicorn leefomgevinglab.geluidsmeter.api:app --app-dir src`) |
| `leefomgevinglab-embed.service` | enabled + active | llama-server **bge-m3 embeddings op 8082** (voor de RAG) |
| `leefomgevinglab-capture.service` | geïnstalleerd, **disabled + inactive** | audio capture loop; bewust uit (C922 wordt gedeeld met Derwisch `ritueel.py`) |
| `leefomgevinglab-tunnel.service` | alleen in `systemd/`, **niet geïnstalleerd** | overbodig: de tunnel is dashboard-managed via de centrale `cloudflared` |

Unit-bronbestanden staan in `systemd/`; geïnstalleerd staan ze in `/etc/systemd/system/`.
Na wijziging: `sudo cp systemd/leefomgevinglab-*.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl restart leefomgevinglab-api`.
Ze worden bewaakt door **sysmonitor** (`~/sysmonitor/sysmonitor.py`, SERVICES + ENDPOINTS).

---

## Architectuur (kort)

```
C922 USB-mic (plughw:CARD=Webcam,DEV=0)
  → audio_capture.py (sounddevice, 60s frames)
  → feature_extract.py (RMS/Lmax/banden — géén ruwe audio)
  → JSONL → /mnt/nvme/geluidsmeter/data/raw_features/
  → aggregate.py → GeoParquet → /mnt/nvme/geluidsmeter/data/processed/
  → Portolan CLI → STAC catalogus
```

---

## Sprint status

- ✅ **Sprint 0:** structuur, config, code, systemd units, git init
- ✅ **Sprint 1:** NVMe dirs, venv, packages, C922 mic werkend (32kHz, gain 3/15)
- ✅ **Sprint 2:** aggregatie + GeoParquet
- ✅ **Sprint 3:** Portolan installeren + catalogus
- ✅ **Sprint 4:** bronnenmatch Atlas/CVGG/PDOK + dashboard
- ✅ **Sprint 5:** publieke demo via Cloudflare Tunnel — destijds `geluid.felixisfelix.com`, **nu `leefomgevinglab.felixisfelix.com`** (de oude hostname bestaat niet meer)
- ✅ **LeefomgevingLab fundering:** connector-laag (BaseConnector) + UC-04 REV-viewer met routes `/viewer`, `/api/rev/features` (PDOK OGC API), `/api/duiding` (lokale Qwen duiding). Code onder `src/leefomgevinglab/` (connectors/ + usecases/).
- ✅ **Geluid is nu één use-case** — niet meer gepland maar **live**: `/public` en `/dashboard` geven 200 (geverifieerd 2026-08-31). Let op de omgekeerde mapstructuur: de FastAPI-app van *alle* use-cases zit in `src/leefomgevinglab/geluidsmeter/api.py` — die modulenaam is historisch, het is niet alleen de geluidsmeter.
- 🚧 **UC-03b — RAG:** vergunningen-chatbot op `/chatbot` (`POST /api/chat`). RAG-pijplijn: IPLO/DSO-docs ingest → chunking → embeddings via llama.cpp `/v1/embeddings` (default poort 8082) → VectorStore (NVMe) → conversationele antwoorden met bronverwijzing, vangnet, no-hallucination-prompt. Index gebouwd via `scripts/07_build_rag_index.py`; embedding-server moet voor live gebruik actief zijn.
- 🚧 **UC-08 — Afval/circulair-dashboard:** provincie-choropleth + trend + Qwen-duiding op open CBS-afvalcijfers (83558NED, CC-BY 4.0) als open proxy voor het gesloten LMA/AMICE-aggregaat. Routes `/afval`, `/api/afval/{meta,choropleth,trend,duiding}`. Ingest via `scripts/11_fetch_afval_aggregaat.py` → `/mnt/nvme/geluidsmeter/data/external/afval/`. Code onder `src/leefomgevinglab/usecases/afval/` + `connectors/cbs_afval.py`.
- 🚧 **UC-08b — Afvaldatabase & doorkijk:** DuckDB-database (`afvaldb/`) met canoniek datamodel (CBS↔AMICE: `afval_feit` + `afvalstroom_crosswalk`), gevuld uit CBS (live) + CLO/Afvalfonds/LMA (snapshot: pdfplumber of curated CSV) via `scripts/12_fetch_afval_bronnen.py`. Holt-forecast (`afvaldb/forecast.py`) → `/api/afval/forecast` + doorkijk-grafiek en extra cijfers in de modal. DB op `/mnt/nvme/geluidsmeter/data/external/afval/afval.duckdb`.
- 🚧 **UC-08c — Brondata & data-chatbot:** linkerpaneel op `/afval` met brondata-uitleg (`GET /api/afval/bronnen`) en een NL→SQL-chatbot (`POST /api/afval/chat`, `usecases/afval/chat.py`) die read-only DuckDB-SELECT's genereert (Qwen), valideert (SELECT-only, verboden trefwoorden, LIMIT) en samenvat. Toont de uitgevoerde SQL + bron/disclaimer.
- ✅ **WFS-datakwaliteit (`/wfs-kwaliteit`, `/api/wfs-kwaliteit`):** live scan over álle REV-WFS-lagen — exacte tellingen via `resultType=hits` (+ CQL-filter per bronhouder/activiteit) en sample-metrics (geometrie, lege velden, IMEV 3.0.2). Code: `usecases/wfs_kwaliteit.py`. Cache per filtercombinatie in `cache_dir`, TTL 1 dag; koude scan duurt ~60-85s.
- ✅ **VTH-kapstok (`/vth`):** het Cim-VTH-Flo van Geonovum (Conceptueel Informatiemodel VTH Fysieke Leefomgeving, werkversie, CC BY 4.0) als kapstok over alle use-cases — 7 views met kern-objecttypen, een dekkingsmatrix (9 use-cases × 7 views), de witte vlekken en een roadmapvoorstel in twee sporen. Statische pagina (`static/vth.html`), mapping staat als JS-constante bovenin. Bron: github.com/Geonovum/vth-cim-flo.
- ✅ **Bronnenkaart CIM-VTH (`/vth-bronnen`, `/api/vth/bronnen`, `/api/vth/bronnen/check`):** 34 registraties bij rijk/RWS/provincies/waterschappen/omgevingsdiensten/gemeenten gemapt op de kern-objecttypen, met interactieve bipartiete SVG-kaart (filters, klik-focus, zoek), overlap-analyse, dekking per view en een **live endpoint-check**. Catalogus in `usecases/vth_bronnen.py` (single source of truth; de pagina haalt alles via de API). NB: `check_endpoints` gebruikt `AsyncHTTPTransport(retries=3)` — zonder retries meldt httpx vals-negatief 'onbereikbaar' op PDOK, omdat het IPv6-pad daarheen vanaf orin3 regelmatig stilvalt en httpx géén Happy-Eyeballs-fallback naar IPv4 doet (curl wel).
- ✅ **Modellen naast elkaar (`/modellen`, `/api/modellen`):** CIM-VTH-Flo, het **IMEV-stelsel** en het **GIR 2.0 databasemodel** (ICTU v3.0, 25 mei 2023, intern document — géén URL op de pagina) als lagen van een *andere soort*. Data in `usecases/modellen.py`: `ARTEFACTEN`, `LAGEN` (5), `INDELING` + `indeling()`, `VERTALINGEN` (5 begrippen), `OVERLAP` (12 begrippen REV ↔ GIR), `BEVINDINGEN` (12) en `HERKOMST`. **⚠️ "IMEV" is vier bestanden en drie soorten ding — houd ze in tekst én sleutelnamen apart:** (1) het **informatiemodel** staat bij **Geonovum** op `definities.geostandaarden.nl/imev/` (live bevestigd: `/api/begrippen` vindt 'kwetsbaar gebouw' onder conceptschema IMEV) en is normatief maar **niet toetsbaar** — je valideert er geen bericht tegen; (2) het **berichtschema** `imev30-schema.yaml` bij RWS is de technische uitwerking en wél toetsbaar; (3) de **API-specificatie** `rev-v5-specification.yaml` zegt alleen hóe je erbij komt en draagt **nul eigen schemas** (haar `components` bevat alleen `securitySchemes`); plus (4) de envelop `imev30-oas-schema.yaml` en (5) `common-schema.yaml` (NEN3610ID + GeoJSON). Van de **58 $ref's** in de spec gaan er **43 naar de envelop**, 7 naar de geotypes en maar **8 naar de inhoud** (alleen `GebouwOfLocatie` en `LocatieEVActiviteit`) — een OpenAPI is overwegend verpakking. Dus: "de API-specificatie ontsluit 2 resourcefamilies" is waar, "IMEV ontsluit 2 objecttypen" is onwaar; dat legt een keuze van de API-ontwerper bij het informatiemodel. Omgekeerd zijn `Voidable` en de CAS-regex **schema**constructies, geen modelinhoud. Tellingsleutels heten daarom `schema_*` / `api_*`, nooit `imev_*`; een test bewaakt dat, en een tweede test (`test_geen_enkele_tekst_schrijft_de_api_keuze_aan_het_informatiemodel_toe`) scant de teksten op de verschuiving. De spec zelf laat de verwarring zien: `info.version` is letterlijk `IMEV 3.0.1` terwijl de titel `REV API - v5` is. **Twee correcties (2026-11-11/12), beide gevonden door na te tellen:** de pagina beweerde eerst dat de vergunning in IMEV niet voorkomt — in werkelijkheid dragen **44 van de 79** objecttypen `basisVergunningNummer`, `datumVergunningOfMelding` én `vergunningsPlicht` (GIR laat het nummer juist vallen); en de eerder vermelde **88 objecttypen / 41 referentietypen waren niet te reproduceren**. `INDELING` is nu een regel in plaats van een lijstje: enum → enumeratie, oneOf → keuzetype, array → verzameling, object mét een van `identificatie`/`bronhouder`/`beginGeldigheid`/`bronobjectID` → objecttype, object zonder → hulptype. Dat geeft **79 + 12 + 43 + 27 + 4 + 3 = 168**. `tests/test_modellen_live.py` (marker `live`, staat standaard uit, aanzetten met `pytest --run-live` -- zie live-fixes-report.md fix 3) haalt alle vier de bestanden op en rekent élk getal na. **Valkuilen bij die bestanden:** ze hebben **CRLF**-regeleindes, dus `^[ \t]+$` schoont een witruimteregel níet — `\r` moet in de tekenklasse; en `imev30-oas-schema.yaml` bevat op **regel 449 een tab** en is daardoor **geen geldige YAML** (PyYAML weigert het hele bestand). GIR doet bevoegd gezag omgekeerd: `reg_org` met een OIN, bevoegdheid als **GEO-query** op het werkgebied (dus niet op historie te bevragen), terwijl het schema `bevoegdGezag` als enum van vier heeft — een **bestuurslaag, geen organisatie**; de organisatiesleutel is `bronhoudercode` (`^[A-Z,0-9]{3,6}$`). **De overlapsectie beantwoordt één vraag: waarop kun je joinen?** Van de 12 gedeelde begrippen zijn er **3 joinbaar, 2 deels, 7 niet** — en alle drie de joinbare leunen op een basisregistratie buiten beide registers (KvK-nummer, vestigingsnummer, BAG). Niets wat de twee registers zelf afspraken verbindt ze. Noemenswaardig voor de rest van dit lab: **`Voidable`** (11 velden, 166 plekken) eist bij een leeg veld een `geenWaardeReden` — `gegevenInTransitie`, `nietVanToepassing` of `waardeOnbekend`. Dat is de `zekerheid`-per-veld uit het waterdossier, maar als standaard; aan de GIR-kant is hetzelfde gegeven simpelweg NULL.
- **⚠️ "GIR" is óók meer dan één ding, en `/modellen` trapte daar zelf in.** De pagina leert dat
  IMEV vier bestanden en drie soorten ding is, maar schreef aan de andere kant "GIR 2.0
  databasemodel" en hing daar uitspraken onder die over *GIR* gaan. **GIR heeft óók een
  informatiemodel**, en dat staat op dezelfde laag als IMEV — niet op de fysieke. De set van
  november 2023 bestaat uit **13 views, waarvan 3 UML-klassenmodellen** (Enterprise Architect
  geeft die het diagramtype `class`: Registers, Inspectieresultaten, RGBZ-zaakschema) en 10
  architectuurviews (`business` ×3, `motivation` ×5, `application` ×1) plus een begrippenlijst met
  wettelijke vindplaats per begrip. `GIR_ARTEFACTEN` houdt die **drie** artefacten apart:
  informatiemodel, architectuurviews, databasemodel. Zodra je ze scheidt, blijken **twee
  uitspraken onjuist**:
  1. *"GIR laat de vergunningidentificatie vallen"* → de architectuur draagt
     **`Omgevingsvergunning`** en **`Vergunninghouder`** als klasse, met een **`Besluit`** dat
     `Besluitidentificatie {id}`, `Url`, `Bestuursorgaan`, ingangs- en vervaldatum voert (via het
     zaakgerichte RGBZ-spoor; er is ook een `BesluitInformatieobject`). De overlaprij zegt nu dat
     béide kanten een identificatie vastleggen maar uit twee stelsels zonder crosswalk — join
     blijft `nee`, om een andere reden. De kop **3 joinbaar / 2 deels / 7 niet** verschuift niet.
  2. *"'heeft als bevoegd gezag' bestaat in GIR niet als gegeven"* → in de view `Registers` is het
     een **gemodelleerde associatie**, naast `is gelegen in werkgebied van` en een
     `Overheidsorganisatie` met `heeft werkgebied: vlakOfMultivlak`. Het is hét **databasemodel**
     dat die relatie als GEO-query oplost in plaats van haar op te slaan.
  **De overlaptabel vergelijkt nu op gelijk niveau.** Zij zette IMEV tegenover het
  GIR-*databasemodel* — een berichtschema tegenover tabellen — en de moduledocstring zei dat zelf
  al ("een GIR-kolom en een IMEV-veld zijn niet dezelfde soort ding"), maar deed het toch omdat de
  informatiemodelkant ontbrak. Elke rij draagt nu `gir_im`, en de pagina toont **drie kolommen**:
  REV-informatiemodel + schema · GIR-informatiemodel · GIR-databasemodel. De eerste twee zijn van
  gelijke soort; het **joinoordeel blijft over de registers** gaan en niet over de modellen (3 ja /
  2 deels / 7 nee, ongewijzigd). Op twee van de twaalf begrippen lopen de twee GIR-artefacten
  uiteen, en dát is de opbrengst van het scheiden: **de vergunning** (informatiemodel:
  `Omgevingsvergunning` + `Besluit`; database: buiten scope) en de **domino-relatie**
  (informatiemodel: `datum dominoaanwijzing` + `/domino blootgesteld vanuit [0..*]` met associatie
  'domino veroorzakend naar'; database: `reg_domino_relatie` ontworpen maar nooit gebouwd).
  Twee dingen die de vergelijking op dit niveau opleverde:
  * **GIR markeert zijn joinbare sleutels zélf als afgeleid.** `/kvk-nummer`,
    `/vestigingsnummer`, `/rsin` en `/oin` staan met een schuine streep — in UML de notatie voor
    een afgeleid attribuut. De pagina concludeerde al dat de drie joinbare begrippen op een
    sleutel van buiten leunen; het GIR-informatiemodel zegt dat onafhankelijk, in notatie.
  * **De stof heeft in GIR nergens een CAS-nummer.** Niet in het databasemodel (vrije tekst in een
    sleutel-waardetabel) en niet in het informatiemodel (`Stofcategorie` met code, gevaarsoort en
    drempelwaarden; `Gevaarlijke stof` met hoeveelheid kennisgeving). IMEV valideert `CASNummer`
    als eigen type. Dit is het enige van de twaalf begrippen waarvan de GIR-kant er in het
    informatiemodel **niet** beter uitkomt.
  De `gir`-rij in `LAGEN` zegt nu zelf dat zij over het **databasemodel** gaat en niet over GIR —
  die gelijkstelling ("GIR = fysiek") is precies wat de twee uitspraken liet verschuiven. De
  pagina toont de drie artefacten met dezelfde opmaak als de IMEV-artefacten.
  **Twee andere dingen uit die set, inhoudelijk relevant voor dit lab:**
  * De view **`Inspectieresultaten`** modelleert een bevinding **compléter dan `/toezicht`**: een
    `Aandachtspunt` draagt normenkader, stelling, voorgesteld oordeel en voorgestelde wettelijke
    grondslag van de overtreding; een `Inspectieresultaat` daarnaast bevinding, motivatie,
    oordeel, grondslag mét juncto, datum herstel geconstateerd en **begunstigingstermijn**. De
    signalen hier hebben bewijs, herkomst en zwaarte — maar géén grondslag en géén termijn.
  * GIR heeft wél een eigen vorm voor onzekerheid, maar alleen voor datums: een **eigen type
    `DatumIncompleet`** plus multipliciteiten (`[0..1]`, `[0..*]`). "Aan de GIR-kant is het
    simpelweg NULL" was dus te kort door de bocht; wat GIR niet heeft is een **reden** bij een
    leeg veld, en dat is het verschil met IMEV's `Voidable` dat overblijft.
  **De modelset staat niet in de repo** — intern document zonder publieke URL, net als het
  ICTU-databasemodel; de pagina zegt bij beide artefacten expliciet "geen publieke URL", zodat zij
  niet suggereert dat een lezer het kan nakijken.
  **En een test die om de verkeerde reden groen bleef:**
  `test_de_vergunning_is_eenzijdig_vastgelegd` asserteerde `"buiten scope" in o["gir"]` — en de
  gecorrigeerde tekst bevat die woorden óók, nu over het databasemodel. De test keurde de
  correctie dus goed zonder haar te zien. Hij heet nu
  `test_de_vergunning_is_aan_beide_kanten_vastgelegd_maar_onvergelijkbaar` en pint de inhoudelijke
  positie.
- **`/modellen`-overlap is een 2x2 (2026-12-08).** **Doel (Bob):** zien wat een standaard voor
  GIR (toezicht) en een standaard voor de vergunning die in het REV komt moeten dragen — veel van
  GIR komt waarschijnlijk uit de vergunningpublicatie (`DOEL`, en per begrip `uit_vergunning`:
  7 ja / 3 deels / 1 nee / 1 n.v.t., als voorstel). Per begrip vier modelcellen `rev_im` /
  `gir_im` (niveau 1) en `rev_db` / `gir_db` (niveau 2) met `vgl_im` / `vgl_db`; de oude sleutels
  `imev`/`gir` bestaan in `OVERLAP` niet meer. **Niveau 2 REV = het berichtschema als referentie**
  (wat aanlevering valideert, moet de database kunnen bevatten), aangevuld met de WFS `rev_public`
  (`REV_DB`). **De WFS is géén databasemodel**: zij is een selectie (idActiviteitTR niet
  gepubliceerd) en verliest typen (schema `number`/`date`/enum → WFS `xsd:string`). Een eerdere
  versie trok uit de WFS de conclusie "REV slaat alles als tekst op, lijkt op niveau 2 op GIR" —
  vervallen. **Vulgraad** staat apart (`vulgraad_rev`, `VULGRAAD`, "ter informatie"), nooit in de
  modelcellen (test bewaakt dat); alleen REV meetbaar. Opvallend: `bevoegdGezag` is in het schema
  in **geen** objecttype verplicht (0/44; het commentaar in `wfs_kwaliteit.py` zegt van wel), en
  CAS-nummers zitten in de stof-JSON bij buisleidingen (99%) maar bij inrichtingen in 33 van
  156.382 rijen. Live tests (`--run-live`) tellen schema exact en vulgraad met 5% marge na.
- ✅ **CIM-VTH-Flo, rMBA en REV (`/rmba`, `/api/rmba`, 2026-12-08):** de drie naast elkaar op
  informatiemodelniveau, plus de twee leervragen van het VTH-leerspoor (behoeften en hoe de
  voorziening gekozen is; wat je dataficeert, proces, keuzes, valkuilen). Data in
  `usecases/rmba.py`: `VERGELIJKING` (10 begrippen), `REV_NAAR_RMBA` (11 velden: 7 landen, 2
  deels, 2 niet), `LEERVRAGEN`, `VALKUILEN` (9), `GOEDE_PRAKTIJKEN` (5), `CIM_DEFINITIES`
  (letterlijk uit `VTH_CiM_Kader.ttl` van Geonovum/vth-cim-flo) en `REV_SCHEMA`. **Bron rMBA:**
  *Solutionarchitectuur tijdelijke voorziening v1.0 (26-3-2026)*, intern document, **geen URL en
  geen persoonsnamen op de pagina** (test bewaakt de namen). **Paginanummers zijn die van de
  PDF-viewer** (63 pagina's), niet de gedrukte slidenummers — die lopen tot 6 achter. Elke
  rMBA-bewering draagt er één; een test eist dat. **Correcties bij het bouwen:** "de vorige
  aanlevering wordt verwijderd" en "Inspectieview wil het voor eigen gebruik" stonden niet in het
  document (test houdt ze weg); wél erin: "factor 5" kosten REV (p24), "geen historie" (p18),
  terugweg rMBA-ID in themaregister buiten scope (p17). In het REV is `idActiviteitTR` per
  objecttype **één vaste enum-waarde** (30 waarden, incl. 'Niet beschikbaar'), geen keuzelijst;
  KvK en BAG zitten in maar 2 objecttypen. Kernbevinding voor de vergunningstandaard:
  `basisVergunningNummer` heeft in het rMBA geen plek. `tests/test_rmba_live.py` telt de
  schema-getallen na.
- 🚧 **Digi-V naast CIM-VTH-Flo en REV (`/digiv`, `/api/digiv`, 2026-12-08, eerste resultaten):**
  Digi-V® = applicatie van AADV (provincie Zuid-Holland + DCMR) met de geconsolideerde
  vergunningvoorschriften per bedrijf. **Geen gepubliceerd informatiemodel gevonden**; het model
  is afgeleid uit `src/api/generated/digiVAPI.schemas.ts` in de **publieke source map** van de
  frontend (`digi-v.nl/assets/index-*.js.map`, orval uit OpenAPI 1.0). Momentopname in
  `usecases/digiv_model.json` (47 entiteiten, 345 velden; `GebruikerSchema` weggelaten),
  `parse_schemas()` in `usecases/digiv.py`; `tests/test_digiv_live.py` leidt opnieuw af en faalt
  bij een modelwijziging. **De Digi-V API zelf (`digi-v.nl/api/v1.0`, groepen fix/dyn/oth, `/spec`)
  is NIET bevraagd**: auto-mode blokkeerde dat als ongeautoriseerde toegang, en dat is terecht
  (inlog per tenant). Zoek geen omweg. Kern van "altijd actueel": 7 objecten met `Lineage` +
  `Vorig`/`Volgend`/`Index`/`Stop_Lineage`/`Ontwerp`/`ObjectStatus`; vigerend = geen opvolger,
  niet gestopt, geen ontwerp; besluitstatus Ontwerp/Bevroren/Opmerking/Publicatie; structuur per
  besluit via koppeltabellen HB/PHB/SPPB/VSPB (Type Eigen/Publicatie/MBIO). Bevindingen: Digi-V
  heeft de vergunning zelf + besluitidentificatie + volledige historie, maar **geen enkele
  stelselsleutel** (geen IMOW/OIN/BAG/geometrie/vestigingsnummer/CAS; KvK optioneel);
  `VoorschriftActiviteitInstallatie` bestaat in de API maar het beheerscherm activiteiten is leeg;
  emissie/immissie is één tekstveld; "Grondslag" = vijf domeinen, geen wetsartikel. `LEVERT`:
  4 ja / 4 deels / 4 nee. Elke vergelijkingsregel noemt Digi-V-velden; een test eist dat ze bestaan.
- 🚧 **Stelselmaquette (`usecases/stelselmaquette.py`, `/stelselmaquette`, `/api/stelselmaquette`,
  2026-12-14)**: 3D-maquette (three.js, patroon van de felixisfelix-labs-maquette) die 15
  informatieobjecten en 5 informatieproducten over de vier gebieden van de doelarchitectuur zet
  (aanbod · thematische dataspaces · procesdataspaces (3 rijen) · vraag), met een tijdmachine
  van 4 stappen: nu (8 losse portalen) → tussenbeeld 1 (twee rijksportalen: bronhouders en
  afnemers) → tussenbeeld 2 (portalen afbouwend, bronnen leveren zelf) → doelbeeld 2037 (geen
  portalen). Rol per plek: bron / kopie / verwijzing / ontbreekt / product.
  - **DSO-LV (LVBB, Ozon, Omgevingsloket, Stelselcatalogus) en IPLO zijn géén procesdataspace**
    (correctie van de gebruiker, 2026-12-15): ze staan in `STELSEL`, een strook achter de twee
    dataspace-gebieden ("Landelijke voorzieningen"), conform het knooppunt op de plaat. Geen
    aanleverportaal ervoor (draden gaan er niet door een rijksportaal) en geen afbouw in 2037.
    Bewaakt door `test_landelijke_voorzieningen_zijn_geen_procesdataspace`.
  - **Basisregistraties zijn een eigen laag** (gebruiker, 2026-12-15): `BASIS` met Handelsregister,
    BAG/BGT, BRK (locatie, kadastraal perceel) en BRO (meting: grondwater en bodem), plus — ook op
    verzoek van de gebruiker — OIN (Logius) en Aquo/CAS. Die twee zijn wettelijk géén
    basisregistratie: ze heten "…, referentie" in de rij en de laagtekst zegt het (test). Strook
    vooraan over de volle breedte. Geen aanbodrij "Sectorale en referentieregistraties" meer. De laag is in alle vier stappen gelijk
    (test). Draden van bedrijf, locatie, gezag, stof en meting vertrekken uit de basislaag. BRO:
    TNO beheert de landelijke voorziening; welk ministerie nu verantwoordelijk is, is niet
    nagekeken (`vth_bronnen` zegt "TNO / IenW").
  - **Grondslag**: twee conceptplaten van de gebruiker (doelarchitectuur 2037 "werkhypothese" en
    "NU – TRANSITIE – FEDERATIEF DOELBEELD", 2026-11/12). Niet in de repo; de pagina linkt er niet
    naar en noemt geen personen (test). Plateaus en REV-fasetekst komen uit `maquette.py`.
  - **Sleutelstatus is afgeleid, niet ingetypt**: `bewijs` per object verwijst naar
    `modellen.OVERLAP`, `digiv.LEVERT`, `rmba.REV_NAAR_RMBA` en `imgeluid.VERGELIJKING`; hernoem je
    daar een begrip, dan faalt `test_elke_bewijsverwijzing_bestaat_nog`. Stand: 0 gedeeld, 9 deels,
    3 ontbreken, 3 niet onderzocht — die zin staat ook op de homekaart (test).
  - De plaatsing per stap (welk object waar, welke rol) is de **lezing van het lab**, geen bron;
    `HERKOMST` houdt dat gescheiden. Max. 8 blokjes per rij (test), anders schuiven ze in 3D over
    elkaar. Kleine portalen van nu hebben `voor` (gebied:rij); een kopie-draad gaat alleen door het
    portaal van zijn eigen register.
  - Headless-check kan: `/usr/bin/chromium` + Python-Playwright in `~/.local` (niet in `.venv`),
    met `--use-angle=swiftshader`. Mobiel is de 3D klein; de plattegrond eronder is de leesbare versie.
- 🚧 **Vraagaanzicht (`usecases/vraagaanzicht.py`, `/vraagaanzicht`, `/api/vraagaanzicht?stop=&vraag=&thema=`,
  2026-12-15):** begint bij de vier vragen **kan · mag · gebeurt · gemeld** en volgt ze in een
  SVG-stroombeeld naar informatieobject → omgeving → **wie beslist** → **wie beheert**, met een
  tabel per vraag eronder (op mobiel eerst). Waarom geen zijaanzicht van de 3D: vanaf de vraagkant
  valt juist de as weg die laat zien wáár iets staat, en de maquette kende geen bevoegd gezag.
  **Objecten en plekken komen uit de stelselmaquette** — er staat hier niets eigens over waar iets
  woont; een nieuw systeemlabel in de maquette moet in `OMGEVINGEN` (prefixmatch, langste wint) een
  plek krijgen, anders faalt een test. Eigen tabellen: `VRAGEN` (lezing van het lab), `OMGEVINGEN` +
  `BEHEERDERS` (hergebruikt `vth_bronnen.houder` waar die er is), `BESLIST` per object en thema.
  **Regel voor `grondslag`:** alleen een artikelnummer dat in de geldende tekst is nagekeken (Ow
  2026-07-01, Ob 2026-10-01, Bal; repository.officiele-overheidspublicaties.nl — wetten.overheid.nl
  zelf blokkeert scripts); anders `lezing: True`. Nagekeken: Ow 2.4/2.5/2.6/4.1/4.3/5.8/18.2, Ob
  4.2 lid 1 a (waterschap), 4.4 lid 1 a (Minister IenW, rijkswater), 4.6 lid 1 c met Bal 3.51 lid 1
  (GS, Seveso), 10.27 (gegevens EV). Let op: Ob 4.12 is de Minister voor Natuur en Stikstof, níet
  Seveso. **Het gat** telt per plek (niet per pad of object): beheerder hoort niet bij een
  bestuurslaag die beslist; "bevoegd gezag zelf" sluit het gat altijd. Plekken met beheerder
  "nog niet belegd" (dataspaces in tussenbeeld 2 en doelbeeld) tellen apart als `onbelegd_plekken`,
  anders lijkt het gat in het doelbeeld gesloten. Vergelijking is op bestuurslaag: RIVM telt als Rijk.
  Kaart op home: "Op 9 van 26 plekken beheert een andere bestuurslaag dan die erover beslist" (test
  bewaakt het getal; bewust "bestuurslaag": de regel is grof, de herkomst legt hem uit). Een
  uitzondering die aan één omgeving hangt (aanvraag bij het LMA = meldplicht, niemand beslist) staat
  in `UITZONDERINGEN` via `beslist_plek`, niet als thema-override — anders geldt hij voor het hele thema.
- 🚧 **Satelliet en toezicht (`usecases/satelliet/`, `/satelliet`, `/api/satelliet`, Water-tab,
  2026-12-16).** Twee delen:
  - **Eigen lijst (`waarnemingen.py`)** van 19 soorten waarnemingen in vijf groepen, met open bron,
    oordeel ja/deels/nee en waarom. **Besluit Bob: een interne RWS-plaat over satellietsignalen
    niet letterlijk overnemen, wel in de geest** — geen lijst, telling, themanamen of kopregels van
    die plaat, geen verwijzing ernaar (tests op de kopregels).
  - **Proef warmtelozing (`warmte.py` + `scripts/24_fetch_landsat_warmte.py`).** De 21
    lozingspunten in het Maas-register met een voorschrift Warmte of Temperatuur (`rd` van het
    voorschrift). Landsat 8/9 C2 L2 via Planetary Computer, **anoniem en zonder rasterio**: de
    data-API levert een venster als `.npy` (`/item/bbox/{rd-bbox}/100x100.npy`,
    `coord_crs`/`dst_crs` EPSG:28992 → vierkante pixels van 30 m). Mei 2025 – sep 2026, tegelwolk
    < 15 %, één opname per overkomst (twee tegels van één overkomst telden eerst dubbel).
    Methode: zuiver water = QA water+helder, ≥ 60 m van land; mediaan binnen 300 m min de ring
    op 450–1500 m, **alleen binnen hetzelfde aaneengesloten water** (`verbonden_met`) en **op
    dezelfde afstand tot land** (`landafstand_px`). Per opname die niet bruikbaar is een reden
    (geen water / geen water op 60 m van land / te weinig vergelijkbaar water); bij "te smal"
    toont de pagina de opname met het meeste water.
    **Uitkomst: 0 warmer, 3 niet te onderscheiden (Solvay Herten +0,5 °C, twee punten
    Clauscentrale +0,2 en +0,5 °C), 18 te smal** (12× geen water op 60 m van land, 6× helemaal
    geen water binnen 300 m). Lessen die de methode vormden: oeverpixels lezen in de zomer warm
    (32 tegen 27–28 °C); ook voorbij de marge is water op 60 m van land 's zomers nog ~+0,5 °C
    (eindreview, gemeten in de vensters); binnen 150 m van een oeverlozing blijft na de marge
    niets over; en de ring nam bij Solvay een plas mee — zonder de samenhangregel +1,1 °C en
    "warmer".
    Zomer en winter staan apart op de pagina. JSON + vensters in
    `/mnt/nvme/geluidsmeter/data/external/satelliet/` (31 MB); de pagina leest alleen de JSON
    (config `leefomgevinglab.satelliet.warmte_pad`). Opnieuw draaien gaat snel: vensters zijn gecachet.
  - **Proef troebel water (`troebel.py` + `scripts/25_fetch_sentinel2_troebel.py`, 2026-12-16).**
    De gemeenschappelijke vergelijking staat in `vergelijking.py` (`vergelijk`, `erodeer`,
    `landafstand_masker`, `verbonden_met`); `warmte.py` is daar een dunne laag over. Sentinel-2 L2A
    via Planetary Computer, anoniem, venster `/item/bbox/{rd}/150x150.npy` met B03/B04/B08/SCL
    (10 m, ±750 m), tegelwolk < 40 %, één opname per dag. Reflectie = (DN − 1000)/10000 (baseline
    ≥ 04.00); water = SCL 6 én NDWI > 0, zuiver = 30 m van land; troebelheid uit rood volgens
    Dogliotti 2015 (A 228,1, C 0,1641, FNU). Vergelijking ≤ 150 m tegen 250–750 m, zelfde water en
    zelfde landafstand. "Troebeler" = mediaan ≥ 1 FNU én ≥ 25 % én op ≥ de helft van de opnamen,
    **gerekend op onafgeronde medianen** (`*_fnu_ruw`; eindreview: afgerond kantelde DGW&T Raamsdonk
    van 24,7 % naar 25,2 % en dus naar "troebeler"). De STAC-zoekvraag volgt de `next`-link: op een
    tegelhoek (Venlo, vier tegels) liep hij over de 200 en vielen mei–sep 2025 weg. Wolk of schaduw
    op ≥ de helft van de pixels binnen 150 m heet "bewolkt bij het punt" (815 opnamen). Zonder
    RWS-metingen stopt het script (`eis_metingen`) in plaats van een lege toets weg te schrijven.
    **Toets bij Eijsden** tegen de RWS-meting TROEBHD (elk halfuur, status ongecontroleerd), paar
    als er binnen 60 min een meting is. Besluit: zuiver water binnen **300 m** van het meetpunt in
    plaats van 150 m — het station ligt aan de oever, binnen 150 m bleef bijna nooit zuiver water.
    **Uitkomst toets: 42 paren uit 62 opnamen, Spearman 0,38, satelliet mediaan 1,3× de meting** —
    de satelliet volgt de meting hier nauwelijks; de pagina noemt oorzaken alleen als mogelijk.
    **Uitkomst 54 punten met een voorschrift zwevende stof: 4 troebeler (Gebr. Hofmans, Holcim
    — op 5 opnamen —, Kuypers, Schapers — op het randje, 24 van 48), 15 niet te onderscheiden,
    35 te smal** (23× geen water binnen 150 m, 10× geen water op 30 m van land,
    2× maar één bruikbare opname). JSON + vensters in `/mnt/nvme/geluidsmeter/data/external/satelliet/`
    (`troebel.json` 1,8 MB, `vensters_s2/` 375 MB, mag weg; opnieuw draaien haalt ze dan opnieuw
    op, ~1 uur). Config `leefomgevinglab.satelliet.troebel_pad`.
  - **RWS WaterWebservices zijn anoniem open** (2026-12-16): `POST
    https://ddapi20-waterwebservices.rijkswaterstaat.nl/ONLINEWAARNEMINGENSERVICES/OphalenWaarnemingen`
    met `Locatie.Code` + `AquoMetadata` (Compartiment, Grootheid), catalogus via
    `/METADATASERVICES/OphalenCatalogus`; de oude host geeft 301. Getest voor troebelheid
    (TROEBHD) bij Eijsden. Of de chemische WKP-meetwaarden er ook in zitten, is **niet** getest —
    de notities over "Digitale Delta geeft 401" hieronder gaan over die andere ingang.
  - Open punten: EGMS (bodembeweging, registratie nodig) en Sentinel-5P (NO₂ naast E-PRTR) zijn
    nog niet geprobeerd; een elfde signaalregel in `/toezicht` pas als een proef iets laat zien.
- 🚧 **Indeling van het lab (`structuur.py`, `/api/structuur`, hubs `/eenheid-van-taal` `/geluid`
  `/externe-veiligheid` `/kennis`, 2026-12-10):** één bron voor de hoofdindeling Home · Eenheid van taal ·
  Water · Geluid · Externe veiligheid · Afval · Kennisbasis. Een middleware in `api.py` zet de
  **hoofdbalk** direct na `<body>` op elke HTML-pagina (niet op `ZONDER_BALK`: semantiek,
  waterpresentatie, docs); pagina's houden hun eigen nav als lokale nav. De balk gebruikt
  `aria-current="true"`, niet `"page"` — de water-subnav telt `aria-current="page"` en mag er
  één houden. Home toont de indeling en een **matrix** tab × (modellen, bronnen, kennis); een
  rij die ≥2 thema's raakt is een "brug". Bronnen van waterpagina's komen uit
  `water_hub.LEDEN[*].live` (via `_WATER_BRON`), de rest is per pagina uitgeschreven.
  **Nieuwe pagina = ook een regel in `structuur.py`**, anders faalt
  `test_elke_pagina_heeft_een_plek_in_de_indeling`. Afval is als vierde thema toegevoegd (stond
  niet in de vraag, maar /afval had anders geen plek); geluid en externe veiligheid hebben in de
  kennisbasis nog (bijna) niets en de hub laat dat zien.
  - **Subtabs** (2026-12-15): de hoofdbalk krijgt een tweede rij met de eigen pagina's van de
    actieve tab, gegroepeerd per soort (`subtabs()`, korte `label` per pagina in `_EIGEN`). Niet
    bij home, niet bij water (dat heeft de dossierbalk uit `water_hub.subnav_html`; twee balken
    zou dubbel zijn) en niet bij een tab met één pagina (afval). Subtab-actief = `aria-current="page"`,
    hoofdtab-actief = `"true"` (waterpagina-tests tellen "page" == 1).
  - **Geen eigen paginamenu's meer** (gebruiker, 2026-12-15): de handgeschreven `<nav>` bovenin 34
    pagina's is weg; de hoofdbalk en de subtabs (water: de dossierbalk) zijn de navigatie. Test:
    geen `<nav` in een pagina met hoofdbalk. Uitzondering: `/waterpresentatie` (in `ZONDER_BALK`)
    houdt zijn menu als weg terug. De spiegellink `/dvth` ↔ `/lozing` (+ Maquette 2037, Kwaliteit)
    gaat over twee tabs heen en staat nu als `<p class="zie-ook">` in de hero van `keten-tab.html`.
    Bereikbaarheidstests kijken naar de geserveerde pagina (met subtabs), niet naar het ruwe bestand.
- 🚧 **IMGeluid en het geluidregister (`/imgeluid`, `/api/imgeluid`, `/api/imgeluid/meting`, 2026-12-09):**
  informatiemodel van de CVGG (RIVM) naast REV/rMBA/Digi-V. Momentopname van de **vastgestelde
  catalogus IMGeluid 4.0** (`docs.geostandaarden.nl/cvgg/def-im-img-20261015/`; de vaste link
  `cvgg/img/` toont nog 3.1.1) in `usecases/imgeluid_model.json` (44 objecttypen, 167 attributen,
  20 relaties, 22 waardelijsten, 7 domeinen), parser `usecases/imgeluid_parse.py`;
  `tests/test_imgeluid_live.py` leidt opnieuw af. **Toegang:** de enige API is de Validatie-API
  (API-key na eHerkenning, alleen oefenomgeving) — geen bevraging, geen WFS/OGC API; uitleverbestanden
  (GML/ZIP) openbaar te downloaden op geluidgegevens.nl; **RSS-feed
  `geluidgegevens.nl/cvgg-filedownloads/api/geluidregister/rss/publicaties.xml` is open (hergebruik
  toegestaan)** en wordt live gelezen (cache 6 u, defusedxml) en getoetst aan de waardelijsten
  Geluidbron/Systematiek/Gegevenscollectietype. Er is **niets gedownload en geen API aangeroepen**.
  Bevindingen: KvK-nummer bronhouder zit in elk NEN3610-lokaalID (uitwisselstandaard 0.6 §5.2,
  PDF p16-17), maar `HerkomstCollectie` hangt in de catalogus aan geen objecttype; norm is een getal
  (GPP dB Lden); norm + naleving (Monitoringresultaat) in één model; **geen bedrijf/inrichting** in
  het model (koppelen alleen ruimtelijk); besluit = `Documentverwijzing.linkNaarDocument` (URI).
  Koppelbaar: 0 ja / 4 deels / 4 nee. De geluidspagina `/public` heeft een blok "Wat zegt het
  geluidregister hier?" (meting vs RIVM-buurt vs GPP, en waarom niet te toetsen). Volgende stap
  (vraagt akkoord voor download): referentiepunten GPP + aandachtsgebieden bij de meetlocatie;
  vervangt de niet-bestaande PDOK-geluidkaarten-WFS in `scripts/03_fetch_external.py`.
- 🚧 **Doelbeeld D-VTH (`/dvth`, `/api/dvth/architectuur`):** doelarchitectuur voor één MBA Seveso-inrichting — DSO-loket → zaaksysteem OD → Data.OD → analyse/beoordeling → besluit als STOP/TPOD met uit IMEV afgeleid objectmodel → omgebouwd REV → GIR/LBR → LHSO, met CIM-VTH-Flo als informatiemodel. Interactieve architectuurplaat (17 componenten, 17 koppelvlakken), de keten in 8 stappen en een roadmap van 23 features. Data in `usecases/dvth.py`. **Het ketentje draait**: `GET /api/dvth/keten?live=1&straal=1000` doorloopt alle 8 stappen in ~1,4 s, met live bevraging van REV-WFS (DWITHIN) en BAG (bbox) op het RD-punt in stap 3; `live=0` slaat dat over en is reproduceerbaar. Code in `usecases/dvth_keten/` (casus, cim, bronnen, tpod, lbr, lhso, stappen, motor). Straal begrensd op 5000 m.
- ✅ **Maquette: een stuk leefomgeving, uit de grond gestoken (`/maquette`, `/api/maquette`):**
  het functioneel eindbeeld uit BALO als **doorsnede door een gebied**, te draaien en uit elkaar
  te trekken. Vier lagen: (1) **het gebied** — een echte kaart met een chemiebedrijf aan een
  rivier, een lozingspunt, een woonwijk en een meetpunt, plus wat er gebeurt (aanvragen,
  besluiten, melden, toezicht, oriënteren, verantwoorden); (2) **wat er met gegevens gebeurt** —
  binnenhalen, nakijken, bewaren, doorgeven, op de kaart zetten, opvallen, laten zien hoe het
  gaat, uitleggen, terugzeggen; (3) **waarop het past** — de doorsnede met informatieobjecten en
  standaarden; (4) **de bodem** — de stekkerdozen.
  **⚠️ Derde poging, en de twee eerdere faalden op abstractie.** Versie 1 toonde vijf plateaus
  door de tijd, versie 2 een gebouw met verdiepingen. Beide lezen alleen voor wie al architect
  is. Pas met de fysieke leefomgeving bovenop — iets wat je kunt aanwijzen — werkt het. Wie dit
  ooit herziet: **begin bij het gebied, niet bij het stelsel.**
  **De vaktaal staat er wél, maar niet op de voorgrond.** De negen handelingen zijn BALO's
  informatiefuncties F1–F9; die term staat met opzet niet in de naam (`test_de_handelingen_heten
  _in_gewone_woorden` verbiedt woorden als "valideren" en "registreren" in de naam), maar wel in
  het uitlegveld, mét de F-code. De processen dragen hun waardestroom, ook in de uitleg.
  **De doorkijk is de kern en wordt afgedwongen.** Elk van de **32 elementen** draagt
  `architectuur` (hoe het in vaktaal heet) én `waar` (een pagina in dit lab waar het op echte
  data draait) — samen **18 pagina's**. Drie tests bewaken dat: elk element heeft beide velden,
  en **elke doorkijk wijst naar een route die werkelijk bestaat** (`api.app.routes`). Een dode
  link is erger dan geen link, want hij belooft iets. Hernoem je een pagina, dan valt deze test
  om in plaats van de maquette stil te laten liegen.
  **De standaardenlaag zegt wat er zonder misgaat** — een standaard is onzichtbaar tot zij
  ontbreekt. Genoemd worden alleen standaarden die dit lab echt gebruikt (IMEV, Aquo, BAG/NEN3610,
  STOP/TPOD, Stelselcatalogus/SKOS, RGBZ, OGC API); een test houdt die lijst vast.
  **Data stroomt in twee richtingen.** Omhoog wordt een meting een signaal; omlaag gaat de
  correctie terug naar de bron. Die tweede wordt in platen bijna altijd vergeten, en zonder haar
  is het een fabriek in plaats van de leercyclus die BALO beschrijft. Een test eist beide.
  Vorm: CSS-3D, **geen WebGL** — de vlakken blijven DOM-elementen, dus alles blijft leesbaar,
  klikbaar en met het toetsenbord bereikbaar. Slepen draait, de schuif trekt de lagen uit elkaar,
  en `?blik=boven` of `?blik=doorsnede` opent meteen die weergave.
  **De ingang is het gebied.** Klik bovenop het blok een ding aan — het bedrijf, het
  lozingspunt, het meetpunt, de woonwijk of de rivier — en binnenin verschijnt de **route**: hoe
  dat ding door de lagen reist en wáár het aansluit. Vijf routes, 23 stappen; elke stap staat op
  een plek die een **kant** (aanbod · knooppunt · vraag, uit de doelarchitectuur) én een **laag**
  is, en dáár ligt de verbinding. De route dipt steevast naar de standaardenlaag en komt weer
  omhoog: dat is zichtbaar gemaakt, niet beweerd. De **zijkanten** dragen nu wie levert (links)
  en wie haalt (rechts), per laag één onderdeel uit slide 1 van de doelarchitectuur.
  **⚠️ Met een route actief worden de voorkanten doorzichtig** (`.blok.inkijk`). Zonder dat
  tekende de route achter een dichte wand: aanwezig in de DOM, onzichtbaar voor de lezer. Een
  doorsnede moet je ín kunnen kijken.
  **De stroom beweegt echt.** Drie korrels lopen de route af met CSS `offset-path`, en de twee
  zijbanden schuiven elk hun eigen kant op (omhoog groen, omlaag rood).
  **⚠️ SMIL werkte niet:** `animateMotion` met een `mpath` zette de eerste korrel wel op het
  beginpunt maar liet hem daar staan — de klok liep niet. CSS `offset-path` doet hetzelfde langs
  dezelfde padbeschrijving en is wél te meten (`getAnimations()[0].currentTime` loopt op).
  **⚠️ En let op de specificiteit bij `prefers-reduced-motion`:** `.stroom { animation:none }`
  verliest het van `.stroom.omhoog { animation:… }`, en dan blijven de banden doorlopen voor wie
  om stilstand heeft gevraagd. In de code zag het er goed uit; het bleek pas door het te meten
  met `chromium --force-prefers-reduced-motion`. Zonder beweging wordt de baan juist béter
  zichtbaar (opacity .35 → .85) en verdwijnen de korrels: de informatie hangt niet aan de
  animatie.
  **⚠️⚠️ De bug die alle velden stilbrak: `setPointerCapture` in `pointerdown`.** Om te kunnen
  slepen ving de scène elke pointer meteen af — en met een actieve pointer-capture gaat óók het
  `click`-event naar het vangende element in plaats van naar de tegel waarop je drukte. Niets
  reageerde, zonder enige foutmelding. Vangen gebeurt nu pas ná een sleepdrempel van vier
  pixels, en een pointerdown op iets klikbaars start helemaal geen sleep.
  `test_een_klik_op_een_veld_wordt_niet_door_de_scene_afgevangen` leest de pointerdown-tak en
  valt om als iemand het terugzet. **Dit patroon geldt voor elke 3D-pagina in dit lab.**
  **⚠️ Vormherziening (2026-11-22): van gestapelde dozen naar een trap.** Naar het voorbeeld van
  de maquette op `felixisfelix.com/labs-analyse.html` (een getrapt gebouw in isometrische SVG,
  met een three.js-variant ernaast). Wat die vorm beter doet en hier is overgenomen: **(a)** de
  inhoud stond op het kléínste vlak — de tegels lagen op de voorkant van 460×104 terwijl het dek
  van 460×290 op drie van de vier lagen leeg bleef; nu staat alles op het dek. **(b)** Elke laag
  krijgt een eigen diepte (`BANDEN`) en alle terrassen hangen aan dezelfde achterrand
  (`transform-origin:50% 0`), dus de onderste reikt het verst naar voren en het geheel is vanzelf
  een ziggurat waarin elke laag een vrij stuk dek houdt — alle vier tegelijk leesbaar, en de
  vrijgekomen tree draagt de laagnaam. **(c)** Elk ding is een **doosje** in plaats van een plat
  etiket: de knop is het bovenvlak (`translateZ`), `::before` en `::after` zijn de voor- en
  rechterzijde. Let op: `overflow:hidden` (stond er voor een ellipsis) schakelt `preserve-3d` uit
  en slaat die zijkanten stil plat. **(d)** De drie kanten uit de doelarchitectuur stonden op de
  linker- en rechterzijvlakken en waren daar in geen enkele stand leesbaar; zij liggen nu als as
  vooraan op het onderste dek. **(e)** `/maquette?blik=boven` is daardoor pas echt nuttig: een
  plattegrond waarin alle dertig blokjes leesbaar zijn.
  **De route heet geen `binnenvlak` meer maar `profiel`.** Met gelijke dozen kon een snijvlak door
  het midden; met een trap zit zo'n vlak vóór de bovenste terrassen en áchter de onderste en is
  het half verborgen. Het staat nu als staande tekening vóór de trap, mét eigen ondergrond (zonder
  die ondergrond lopen dunne lijnen en stationsnamen dwars door veertig bloknamen heen). **Het
  lijnt niet uit met de dekken** — het hangt aan de voorzijde, dus dezelfde hoogte projecteert op
  het scherm lager dan het dek waar zij bij hoort; de bron zegt dat expliciet en een test bewaakt
  die zin. Kiezen van een ding uit het gebied **tilt de treden vanzelf uit elkaar**: dicht op
  elkaar staan de vier lagen dertig pixels uit elkaar en is het profiel een propje.
  **⚠️ En de fout die de bodems 'omhoog deed krullen' (2026-11-22).** De diepte van elk dek
  stond eerst als tabel in de code, met de hand ingeschat op het aantal blokjes. Een dek heeft
  geen `overflow`, dus zodra de inhoud niet paste liep de laatste rij **vóór de tree uit** en
  hing daar in de lucht — precies het beeld van een onderkant die omkrult. Een geschatte maat
  over inhoud die je niet kent, is een maat die ooit te klein is. `meetTrap()` leest nu de
  `offsetHeight` van elk dek en bouwt de trap daaromheen; een test verbiedt dat er ooit weer een
  vaste dieptetabel komt.
  **⚠️ En de valkuil die deze verbouwing opleverde: `scale()` schaalt X en Y maar niet Z.** De
  trap bleef daardoor even diep terwijl hij smaller werd, het perspectief ging overheersen en de
  voorste trede blies op tot buiten de scène. Op een breed scherm viel dat niet op (daar wordt
  nauwelijks geschaald), op 430 pixels meteen. Gebruik `scale3d(s,s,s)`. De schaal rekent
  bovendien met de hóék die er nu staat (`ax`/`ay`) in plaats van met een worst case, dus de trap
  past in elke stand — ten koste van meeschalen tijdens het draaien.
  **⚠️⚠️ Het teken van de kijkhoek verschilt per pagina, en dat is meetkunde geen slordigheid.**
  Een positieve `rotateX` kantelt de bovenkant van een element **wég van de kijker** — je kijkt
  er dan dus van bovenaf op. Dat betekent:
  * **Staat je vlak rechtop** (de platen op `/kennisbasis`), dan is **positief** van boven.
  * **Ligt je vlak al plat** doordat het zélf `rotateX(90deg)` draagt (de dekken op
    `/maquette`), dan is **negatief** van boven — de eigen draaiing klapt het teken om.
  Op `/kennisbasis` stond aanvankelijk de maquette-hoek (negatief) overgenomen, en dus keek je
  tegen de **onderkant** van elke plaat: de diktestrook, die aan de onderrand zat, stak er als
  een flap onderuit. Gecorrigeerd op 2026-11-22: hoek positief, strook naar de **bovenrand**
  (van bovenaf is het bovenvlak wat je ziet). Twee tests pinnen beide kanten vast, inclusief de
  standen van de blikknoppen.
  **⚠️ Twee valkuilen bij het bewerken.** (1) In CSS kantelt een **positieve `rotateX` de
  bovenkant van je af** — zie de regel hierboven voor wat dat per pagina betekent. Stond die verkeerd, dan
  was de gebiedskaart op de bovenste laag onzichtbaar — en dat is juist de laag die het concreet
  maakt. (2) `chromium --window-size=400` geeft hier **geen viewport van 400 maar van 500**; een
  screenshot lijkt dan afgesneden terwijl de opmaak klopt. Meet eerst met een kale testpagina.
- 🚧 **Doelbeeld directe lozing (`/lozing`, `/api/lozing/{architectuur,keten}`):** spiegeldossier van D-VTH — één lozingsactiviteit op een rijkswater (IJssel bij Deventer), RWS namens de minister als bevoegd gezag. Kern: de **knip** (gemeente doet de MBA, waterbeheerder de lozing, geen koppelvlak ertussen), ABM + immissietoets i.p.v. afstandscirkels, **Aquo** i.p.v. IMEV als annotatiebron, en een **Register Lozingen dat niet bestaat**. Stap 2/3 leiden het bevoegd gezag **live** af: een treffer in de KRW-service van RWS (89 rijkswaterlichamen) betekent rijkswater → minister; PDOK bestuurlijke gebieden geeft de gemeente. Code: `usecases/lozing.py` + `usecases/lozing_keten/`.
- **Gedeelde ketenkern** (`usecases/ketenkern/`): `cim` (objectbibliotheek met validatie tegen het CIM), `lhso` (interventiematrix), `wfs` (WFS-helpers met retries) en `motor` (dossier-onafhankelijk; een dossier levert DOSSIER/CASUS/STAPPEN/ANNOTATIES). Beide tabs draaien op **één sjabloon** `static/keten-tab.html`; de route vervangt `__DOSSIER__` en alle teksten komen uit `PRESENTATIE` in het architectuurmodule. Een derde dossier kost daarmee alleen een architectuur- en een ketenmodule.
- ✅ **BALO-redeneerlijnen (`/balo`, `/api/balo/overzicht`):** beide doelbeeld-casussen geplot op het redeneermodel van de BALO-businessarchitectuur v0.9 (concept, RWS/WVL). Per ketenstap links **redeneerlijn 2** (waardestroom W1–W8 → informatiebehoefte → informatiefuncties uit de gesloten set van 9) en rechts **redeneerlijn 3** (informatieobjecten → registers, met status bestaat/moet om/bestaat niet). Plus de gedeelde knelpunten (stappen waar béíde ketens vastlopen), een besluitenkwadrant kosten × waarde met 7 besluiten, en de vijf vragen die BALO zelf aan management stelt. Kern van de pagina is de **informatiebehoefte als spil**: 16 behoeften (één per ketenstap), elk met eigenaar, waarde-als-het-lukt, kosten-als-het-niet-lukt en status (voldaan/deels/niet). Analysefuncties `behoeften()`, `cyclus()`, `waardeoverzicht()`, `besluitwaarde()` en `onbediend()`. Uitkomst: 2 voldaan / 6 deels / 8 niet; 5 van 8 waardestromen geraakt (W1, W3, W8 niet); W5 is het zwartste gat met 5 onvervulde behoeften. De waarde van een besluit is niet beweerd maar afgeleid uit de behoeften die het bedient — een test dwingt af dat waarde=hoog ≥2 behoeften betekent. Data in `usecases/balo.py`. NB: structuur en begrippen komen uit het document, de koppeling aan de casussen en de kosten-batenafweging zijn van dit lab — dat onderscheid staat ook op de pagina.
- ✅ **Gebruiksruimte (`/gebruiksruimte`, `/api/gebruiksruimte?locatie=&debiet=&live=`):** 'wat kan hier nog?' voor een lozing op de IJssel. Combineert (a) **regels op de locatie live uit het DSO** (Ozon `regelingen_op_punt`, ~20 per punt) geclassificeerd naar **direct werkend / indirect werkend / geldt hier maar raakt dit voornemen niet** — dat laatste is de waterschapsverordening op rijkswater; (b) een **synthetisch register** met 5 bestaande lozingsvergunningen op hetzelfde waterlichaam; (c) de rekensom ruimte-tot-de-norm per parameter. Drie locaties (Brummen/Deventer/Doesburg, 2 provincies) aan hetzelfde KRW-waterlichaam: de regels verschillen per locatie, de gebruiksruimte is gedeeld. Code: `usecases/gebruiksruimte/` (gebied, regels, ruimte, service). NB: de vergunde vracht zit al ín de achtergrondconcentratie en wordt dus **niet** van de ruimte afgetrokken — hij staat apart om te tonen hoeveel van de belasting in menselijke hand is. PFOA heeft per opzet géén ruimte (achtergrond > norm); stikstof kantelt om bij ~20.000 m³/u. Getallen illustratief, mechanisme echt.
- ✅ **EV-gebruiksruimte (`/evruimte`, `/api/evruimte?locatie=&live=`):** ruimtelijke tegenhanger van `/gebruiksruimte`, als **maplibre-kaart**. De drie aandachtsgebieden van een voorgenomen Seveso-inrichting (gifwolk 1500 m, brand 90 m, explosie 60 m) over de **bestaande REV-aandachtsgebieden** (live als GeoJSON), met de verblijfsobjecten eronder **live geteld in de BAG per gebruiksdoel** en ingedeeld naar zeer kwetsbaar / kwetsbaar / beperkt kwetsbaar. Vijf locaties: Europoort (ruim), Botlek en Gouda (vol), Zutphen, plus een illustratieve plek pal naast een school waar de harde grens wél optreedt. Code: `usecases/evruimte/`. **Cruciaal: PDOK negeert `cql_filter` volledig** (BAG én bestuurlijke gebieden) — een DWITHIN in CQL geeft stilzwijgend de héle dataset terug. Gebruik de standaard **FES-filter via POST** (`filter=<fes:Filter>` met `DWithin` + `PropertyIsLike` op `gebruiksdoel`); de REV-GeoServer accepteert `cql_filter` juist wél. BAG-tellingen draaien parallel (ThreadPoolExecutor, 8 workers): 13 s → 4-6 s.
- ✅ **Begrippen (`/begrippen`, `/api/begrippen`, `/api/begrip?term=`):** de 10 termen die dit lab hardgecodeerd gebruikte, live opgezocht in de **Stelselcatalogus Omgevingswet** — een federatieve SKOS-begrippengraaf (conceptschema's o.a. Regelgeving, Wetgeving, Activiteit, IMEV, IMAM). Alle 10 gevonden, met definitie en juridische vindplaats (Seveso-inrichting → bijlage I Bal; zeer kwetsbaar gebouw → bijlage VI onder E; ZZS → art. 5.22a). Connector `connectors/stelselcatalogus.py`, register + oplossing in `usecases/begrippen.py`. **Drie valkuilen van deze API**: (1) `Accept: application/json` geeft **406** — het moet `application/hal+json` zijn; (2) queryparameters die niet bij het endpoint horen geven een **400**, dus bij `/begrippen` alleen `zoekTerm` meesturen (géén `pageSize`); (3) er komt **geen RDF** uit (turtle/ld+json/rdf+xml → 406) en de SKOS-relaties zijn dun gevuld — aan de juridische kant ontbreken ze. Zelfde `DSO_API_KEY_PROD` als Ozon; opzoekingen draaien parallel en worden een dag gecachet. Op `/evruimte` staat de juridische definitie nu naast onze BAG-afleiding, met het verschil expliciet benoemd.
- ✅ **Waterdossier (`/water`, `/api/water/hub`):** de waterpagina's als één dossier met een
  gedeelde subnav-balk — **19 leden** vandaag (geen vier, zoals hier eerder stond; vraag
  `/api/water/hub` als je het actuele lidmaatschap wilt weten in plaats van het hier na te lezen).
  De samenvatting per lid in `LEDEN` is een **bewering over de pagina** en kan dus verouderen:
  de `toezicht`-samenvatting beloofde na de wasstraat-splitsing nog tien regels plus pijplijn en
  runlog, terwijl die pagina drie regels toont en geen van beide heeft. Een test in
  `tests/test_water_hub.py` controleert nu per lid dat zulke beweringen met de route kloppen.
  `usecases/water_hub.py` is de enige plek waar staat wat het dossier is; de balk wordt eruit
  gegenereerd en via een `__WATERNAV__`-placeholder geïnjecteerd (zelfde truc als `__DOSSIER__`
  in `_keten_tab`). NB: `keten-tab.html` bedient óók `/dvth` — daar wordt de placeholder leeg
  vervangen, want dat is geen waterpagina.
  **De homepagina mag géén tweede inhoudsopgave van het dossier worden:** `/` draagt precies één
  ingang (`/water`) en linkt niet naar de losse leden — anders staat het lidmaatschap op twee
  plekken en verouderen ze uit elkaar. `tests/test_api_water.py::test_de_homepagina_heeft_precies_een_ingang_naar_het_waterdossier`
  leidt die lijst uit `LEDEN` af, dus een nieuw dossierlid wordt automatisch meebewaakt. De
  **rondleiding** (`/demo`) valt hier bewust buiten: dat is een geleide wandeling langs concrete
  pagina's en juist wél bedoeld om diep te linken.
- ✅ **Prik op de kaart (`/waterruimte`, `/api/waterruimte?x=&y=&debiet=&live=`):** "wat kan hier
  nog" op een willekeurig RD-punt. `waterprofiel.py` maakt van een KRW-feature een profiel met
  echt (naam, `owl_id`, `wbhnaam`, `owltype`, `owlcat`, `owlstat`, omvang, `gemdiepte`) strikt
  gescheiden van afgeleid (debiet, achtergrondconcentraties) — elk afgeleid veld draagt een
  herkomstregel. `gemdiepte` staat in die opsomming maar is in de praktijk altijd leeg: de bron
  levert er een sentinel (-9999) voor in plaats van een meting (zie de valkuil hieronder), en
  `waterprofiel.profiel()` zet die sentinel om naar `None` in plaats van hem als echt getal door
  te geven. De waterbeheerder komt uit het KRW-veld `wbhnaam`, met de oude afleiding
  (rijkswater → RWS, anders het waterschap) als terugval wanneer dat veld leeg is. **Het register
  is echt waar het bestaat:** de Atlas voor een Schone Maas (`connectors/smwk_atlas.py`) levert
  voor het Maasstroomgebied 72 vestigingen en 782 vergunde voorschriften, ruimtelijk bevraagbaar
  op RD (`inSR=28992`); daarbuiten valt het lab terug op het synthetische register. Dat contrast
  is de boodschap. Vestigingen zonder vergunningkenmerk (o.a. de RWZI's van Waterschapsbedrijf
  Limburg) worden ontdubbeld op `Locatiecode` en blijven met `kenmerk: None` in het register staan
  in plaats van weggefilterd. Hun voorschriften worden **óók** op `Locatiecode` gekoppeld (naast
  de normale koppeling via `Kenmerk`): tabel 2 draagt 29 rijen met een leeg/NULL kenmerk, verdeeld
  over zes locatiecodes (`HAVENS` 7, `RWZIB`/`RWZIL`/`RWZIW` 5, `RWZIV` 4, `JWMAAS` 3) — zonder die
  tweede koppeling bleven precies de posten zonder kenmerk, waaronder vier rioolwaterzuiveringen,
  zonder voorschrift en dus zonder vracht. Vrachtafleiding in drie lagen (`atlas_register.py`):
  eenheid is al een vracht → direct; concentratie + debiet-voorschrift → berekend (28 van de 69
  posten); anders → getoond zonder vracht, met reden (`onbepaald`, voorbehouden aan de stoffen die
  dit lab volgt; wat erbuiten valt telt als `buiten_crosswalk`). Komt een stof met meerdere
  grenswaarden voor in dezelfde vergunning, dan wordt na ontdubbeling van identieke rijen het
  **maximum** genomen, niet de som. Twee getallen die je uit elkaar moet houden: **45 van de 64**
  vergunningen in de bron dragen (ná ontdubbeling van identieke rijen, exclusief het
  Debiet-voorschrift zelf) voor minstens één stof meer dan één grenswaarde — dáárom is optellen
  fout — terwijl het veld `meerdere_grenswaarden` er **9 van de 63** posten mét kenmerk mee
  markeert, omdat het alleen gaat over de drie stoffen die dit lab volgt. (De 64 is geen tikfout
  naast de 63: dat zijn de 63 kenmerken plus één emmer met de rijen zonder kenmerk.) Waar de
  vracht van sommige vergunningen niet te bepalen viel, is het vergunde totaal een **ondergrens**;
  `ruimte.bereken()` meldt dat expliciet in een kanttekening.
  Let op: de Atlas-lagen zijn publiek maar dragen **geen expliciete licentie** — live bevragen met
  bronvermelding, nooit kopiëren. PFOA komt er niet in voor, terwijl dat juist de stof is waarvan
  de achtergrond boven de norm ligt.
- ✅ **Kan · mag · gebeurt (`/kmg`, `/api/kmg?meetpunt=&live=`):** de drie lagen van de
  DSO-voorlichtingsfolder toegepast op water. **Kan** = de regels op het punt, live uit het DSO;
  **mag** = de vergunningen, live uit de Atlas voor een Schone Maas; **gebeurt** = de gemeten
  waarden uit het **Waterkwaliteitsportaal** van Informatiehuis Water (meetjaar 2025, Aquo IM
  Metingen). `scripts/13_fetch_wkp_metingen.py` verdicht 142 MB CSV naar mediaan en maximum per
  meetpunt en stof: **384.259 rijen → 4822 metingen op 92 meetpunten**, waarvan de pagina er **9**
  toont (de set is landelijk, de pagina volgt alleen de Maas). **Drie valkuilen van die bron:**
  `MonsterCompartimentCode` is bij chemische metingen leeg (filteren op `OW` geeft nul stikstof- en
  zinkmetingen); `KwaliteitsoordeelCode = '99'` ("Hiaat waarde") draagt de sentinel
  `999999999999` — 3000 van de 384.259 rijen, geteld over álle parameters in het bestand; en
  `Monsterophaaldatum` is leeg, de datum staat in `Begindatum`; en **`HoedanigheidCode`
  scheidt grootheden die hetzelfde heten** — zink staat op élk Maas-punt in twee reeksen, totaal
  (`NVT`) en opgelost na filtratie (`nf`), bij Eijsden 52 metingen met mediaan 7,15 µg/l tegen 52
  met 2,80. Zonder die sleutel poolt de verdichting ze tot 4,54: een concentratie die niemand
  gemeten heeft. De KRW-norm voor zink geldt juist voor de opgeloste fractie. **Geen machine-ingang
  voor de méétwaarden:** de Digitale Delta API van RWS geeft 401 op elk data-eindpunt en de
  WKP-module die dit oplost komt begin 2027, dus de meetset blijft een handmatige momentopname.
- **De WKP-downloadmodule heeft wél een open JSON-API** (gevonden 2026-10-29, `scripts/18`). De
  Angular-app waar je je doorheen klikt praat met `https://wkp.rws.nl/api/v1/data-downloads` —
  geen sleutel, geen login. De basis staat in de runtime-configuratie van de app zelf,
  `https://wkp.rws.nl/assets/config/config.json`, veld `backendUrl`; vraag je die op `/`, dan
  krijg je de SPA-fallback (200 met index.html) in plaats van 404, dus een pad "bestaat" daar
  altijd. Drie eindpunten: `GET /options/themes-and-subjects` (de catalogus, **29 onderwerpen** in
  vier thema's), `GET /options/filter-values?subject_id=N` (jaren, districten, beheerders per
  onderwerp) en `POST /download` (zip met csv of gpkg). **Het POST-verzoek is een lijst en het
  veld heet `subjectId`** — stuur je het `subject`-object dat de frontend intern doorgeeft, dan
  antwoordt de API `[0].SubjectId: Must not be null`. Niet officieel gepubliceerd, dus `scripts/18`
  zoekt de onderwerp-id's op naam op in plaats van ze hard te coderen; een verschoven catalogus
  valt dan luid om in plaats van stil het verkeerde bestand binnen te halen.
- **Twee registers die het locatieprobleem verkleinen** (`scripts/18_fetch_krw_registers.py` →
  `krw_monitoringlocaties.json` + `krw_waterlichamen.json`). `KRW-monitoringlocaties-geometrie`
  (id 9) is strikt beter dan het meetobjectenbestand per beheerder dat `scripts/13` gebruikt: dat
  dekt alleen Rijkswaterstaat (322 punten, 131 mét waterlichaam), dit dekt heel Nederland (**1571
  punten, alle 1571 mét `waterlichaamCode`**) en komt als GeoPackage al in EPSG:28992 binnen. Het
  overbrugt ook de namespacebreuk die `scripts/17` met de hand oplost: Eijsden heet in de
  meetwaarden `NL80_EIJSDPTN` en hier `NL91_EIJSDPTN`, mét `NL91BOM` erbij.
  `KRW-oppervlaktewaterlichamen` (id 17) geeft 745 waterlichamen met district en beheerder;
  **district Maas telt er 163**, waarvan 14 van Rijkswaterstaat, terwijl
  `toerekening.STROOMVOLGORDE` er **8** kent — het Julianakanaal (`NL91JK`) en de Midden-Limburgse
  en Noord-Brabantse kanalen (`NL90_1`) zijn rijkswater in de Maas en vallen vandaag buiten de hele
  toerekening. Hiermee kan de zoekcirkel van 50 km vervangen worden door een lidmaatschapsvraag
  ("ligt dit waterlichaam in district Maas?"). **Wat er in géén van de 29 onderwerpen staat** is de
  bovenstrooms-relatie tussen waterlichamen; `VoorgangerCode` lijkt erop maar is versiehistorie,
  geen hydrologie. De stroomvolgorde blijft dus een labkeuze.
  **Let op de eenheden** — dit is de duurste valkuil van deze use-case: stikstof staat in mg/l maar
  **PFOA en zink in µg/l**. `toerekening.bijdragen()` rekent intern in mg/l en schaalt de uitkomst
  naar de eenheid van de meting (`EENHEIDSFACTOR`); een onbekende eenheid faalt luid in plaats van
  stil mg/l aan te nemen. Zonder die schaling stond zink een factor 1000 te laag op de pagina —
  alle tests gebruikten mg/l-fixtures, dus dat kwam pas boven bij een live run.
  Het toerekeningsmodel (`usecases/kmg/toerekening.py`) deelt de vergunde vracht van bovenstroomse
  lozingen door de jaarafvoer en is **uitdrukkelijk een bovengrens, geen vaststelling** — de woorden
  "veroorzaakt door" staan niet op de pagina, en `tests/test_api_kmg.py` bewaakt dat op de HTML
  zelf — plus dat de pagina "bovengrens", "kan bijdragen" en "nooit een vaststelling" ook echt
  uitspreekt, want vermijden is niet genoeg. Een afvoer van nul werpt een
  `ValueError`: juist daar valt het model om, en een stille 0,0 zou "deze vergunning draagt niets
  bij" suggereren. **Drie getallen in dat model zijn labkeuzes en komen uit geen bron:** de
  stroomvolgorde van de Maas (Bovenmaas → Grensmaas → Zandmaas → Bedijkte Maas → Beneden Maas →
  Bergsche Maas → Haringvliet-oost → -west), de jaarafvoer per waterlichaam
  (`service.DEBIET_M3_S`) en de zoekstraal (`kmg.straal_m`, inmiddels **250 km** — ruim genoeg om
  het hele Maasdistrict in één greep te pakken; hij stond eerst op 50 km en liet bovenstroomse
  lozingen liggen). Alle drie staan nu in de proclaimer benoemd; eerder lazen ze als brongegeven.
  **De straal bepaalt alleen nog wát er bij de Atlas wordt opgehaald, niet wat meetelt** — of een
  lozing kan bijdragen is een vraag over het stroomgebied, en die beantwoordt `stroomgebied.py`
  met het waterlichaamregister (district Maas, 163 waterlichamen).
  **Het waterlichaam per vergunning wordt opgezocht uit haar eigen coördinaat**
  (`service._waterlichaam_per_vergunning()`, uit `voorschriften[].rd`, ontdubbeld en parallel), niet
  uit dat van het meetpunt. Dat ging eerder mis en maakte `is_bovenstrooms()` dode code: élke
  vergunning binnen de straal telde mee, ook benedenstroomse. Een vergunning waarvan het
  waterlichaam niet te vinden is, blijft met reden buiten de toerekening
  (`mag.buiten_toerekening`) in plaats van stil weg te vallen. **Let op de grofmazigheid:**
  `is_bovenstrooms(X, X)` is waar, dus een lozing op hetzelfde waterlichaam telt mee ook als zij
  daarbinnen stroomafwaarts ligt; preciezer zou een stromingsmodel vergen. Pagina en proclaimer
  zeggen dat nu expliciet.
  **Het informatiemodel lozingsvoorschriften** (`usecases/kmg/lozingsmodel.py`) codificeert elk
  Atlas-voorschrift en voert per veld een **zekerheid** mee: uit de bron, afgeleid, aangenomen of
  ontbrekend. Dat tweede is het punt — een model dat alleen velden vastlegt maakt een onvolledige
  vergunning er netjes uitzien. Uitkomst over de negen meetpunten: **84,8% bruikbaar of beter,
  waarvan 5454 van de 7038 volledig**. **⚠️ Hier stond tot 2026-11-29 "85% bruikbaar, nul
  volledig", met als bevinding dat geen enkel voorschrift een geldigheidsperiode draagt en dat de
  hoedanigheid altijd een aanname is. Beide onwaar** — zie de eigen rubriek hieronder: de
  connector vroeg negen van de 33 kolommen op. `HOEDANIGHEID_AANNAME` geldt nu alleen nog voor de
  twee rijen zonder waarde.
  De parameterreferentie is de **Aquo-domeintabel Parameter**, op te halen als CSV van
  `https://www.aquo.nl/images/aquo/a/a3/Parameter.csv` — aquo.nl is een wiki en publiceert elke
  domeintabel zo. 5630 geldige codes; de 1479 vervallen worden overgeslagen. Dat is gemeten tegen
  de vorige aanpak (afleiden uit de WKP-meetwaarden, 492 codes): **57% → 84% bruikbaar** op
  dezelfde 367 voorschriften, en de gekoppelde stoffen per register van **3 → 42**. De winst zit in
  alledaagse begrippen die RWS niet chemisch meet maar die in elke vergunning staan: `Zuurgraad` →
  `pH`, `Debiet` → `Q`. Ook `"som 6 metalen (Zn, Cu, Pb, Ni, Cr, As)"` heeft een code
  (`smetln6`) — dit lab nam eerst aan van niet.
  **Let op: `Zwevende stof` koppelt níét**, al stond dat hier eerder wel. De Aquo-code `ZS` is
  **vervallen** (beide rijen in de domeintabel), en `laad_parameters()` slaat vervallen codes
  over — terecht, want een ingetrokken code is geen sleutel. Gevolg: `op_naam["zwevende stof"]`
  is `None`, terwijl dit mét 83 voorschriften de **meest voorkomende parameter in het hele
  Maasregister** is. Geconstateerd 2026-10-29 door de kwaliteitscontrole op `/kennisgraaf`;
  `Vervangen door` is leeg, dus de bron biedt geen opvolger.
  `toerekening.bijdragen()` koppelt daardoor op Aquo-code (`vrachten_aquo`) met de Nederlandse
  omschrijving als terugval. **De chemische normen** komen uit `KRW-toetsresultaten`
  (`scripts/17`): zink ≤ 7,80 µg/l op het **jaargemiddelde** van de **opgeloste** fractie, per punt
  gecorrigeerd voor biobeschikbaarheid (3,99 bij de Haringvlietsluis). De koppeling meetpunt ↔
  toetsing gaat op `MeetobjectLokaalID` plus de stroomgebiedsnamespace van het waterlichaam, want
  RWS publiceert metingen onder `NL80` en toetsingen onder `NL91`/`NL94`. Let op: in datzelfde
  bestand staan ook klassengrenzen van de fysisch-chemische maatlatten, waar `Normwaarde` de grens
  is van de klasse waarin de waarde viel — die worden uitgesloten op het oordeel ("Voldoet" hoort
  bij een norm, een klassenaam bij een maatlat).
  **Een vergunning begrenst de totale vracht**, dus aan een meting van een deelgrootheid wordt
  níet toegerekend: `HOEDANIGHEID_VERGELIJKBAAR` is een toelatende lijst (`NVT`, `N`), zodat een
  onbekende hoedanigheid géén toerekening oplevert in plaats van een stille vergelijking van twee
  verschillende grootheden.
  **Wat eruit komt is de boodschap:** het vergunde deel van een gemeten waarde loopt van **0%** tot
  **21,5%** — 21,5% zink bij Brakel, 18,6% bij de Haringvlietsluis, 0,1% stikstof bij Eijsden
  ponton. (Vóór de geldigheidsfilter van 2026-11-29 stond daar 28,5%: verlopen voorschriften
  telden mee.) Ruim zeventig procent blijft op élk meetpunt onverklaard. PFOA staat overal op nul: die
  stof komt in het register niet voor.
  **⚠️ Hier stond tot 2026-11-29 "0% tot 14%", en dat was al een tijd onwaar.** Dat getal komt
  uit de tijd dat `toerekening` alleen binnen 50 km keek; sinds de toerekening op het
  **stroomgebied** werkt (`stroomgebied.py`, district Maas met 163 waterlichamen) telt het hele
  district mee en zien alle negen meetpunten hetzelfde register van 69 vergunningen. Daarmee
  vervielen ook de voorbeelden eromheen: "bij Keizersveer precies niets, 19 vergunningen in het
  register, geen ervan bovenstrooms" is nu 13,3% stikstof en 9,2% zink. **Niets viel om**, want
  geen enkele test raakte die zin aan — en de kennisbasis droeg intussen op één pagina zowel
  "0 tot 14%" als "0 tot 28%". De zin stond op vier plekken (`index.html`, `demo.html` en twee
  bevindingen); `tests/test_kernbevinding.py` leidt het bereik nu af uit
  `kmg_overzicht.json` en eist dat de vier plekken hetzelfde zeggen. Een gepubliceerd getal
  zonder test is een getal dat stil veroudert — `straal_m` (nu 250 km) bepaalt alleen nog wát er
  bij de Atlas wordt opgehaald, niet wat meetelt. **Gecorrigeerd (live-fixes-report.md, fix 2):** `/api/kmg` las
  het chemische-normenbestand via `leefomgevinglab.kmg.normen_pad`, een sleutel die niet bestaat
  — de normenset was daardoor altijd leeg en de pagina toonde alle stoffen zonder normoordeel,
  ook zink. Het echte pad staat onder `leefomgevinglab.waterpresentatie.normen_pad`
  (`_kmg_normen_pad` in `api.py`); nu die klopt, krijgt zink op elk meetpunt zijn echte KRW-norm
  (7,80 µg/l op de opgeloste fractie, zoals hierboven). PFOA blijft zonder normoordeel, maar dat
  is nu een echt gat in de bron (geen norm of toetsresultaat in de KRW-download), niet een
  configuratiefout. Terugvallen op de illustratieve normen die dit lab elders gebruikt blijft
  verboden — dat zou een echte meting tegen een verzonnen norm zetten. De pagina draagt een
  **proclaimer** die uit de data zelf wordt opgebouwd, zodat tekst en getallen niet uit de pas
  kunnen lopen met wat de lezer ziet.
- ✅ **De vier lagen op één kaart (`/maaskaart`, `/api/maaskaart`):** het Maasstroomgebied met
  de vier lagen van dit dossier over elkaar — waterlichamen (kan), vergunningen (mag),
  meetpunten (gebeurt) en zuiveringen (gemeld) — en per stip zichtbaar **waaróp haar koppeling
  rust** (`GRONDSLAG`: op een code, ruimtelijk, heuristiek, of niet gelegd). Dat laatste is de
  reden dat deze pagina bestaat: vier lagen op één kaart zien er overtuigender uit dan de
  werkelijkheid is. Alleen de meetpunten hangen op een code; de vergunningen liggen er op een
  coördinaat, wat betrouwbaar is voor een plek maar niets zegt over identiteit.
  **Het paneel beantwoordt per stof vier vragen, elk in een eigen veld met de kleur van zijn
  laag** (herzien 2026-11-22): *wat is de norm* (groen), *wat dekken de vergunningen* (geel),
  *wat is gemeten* (blauw), *telt het op in het stroomgebied* (paars). Daarvoor stond er één
  doorlopend blok met een percentage voorop, en **drie van de vier getallen vielen onderweg uit
  het model**: `_stof()` liet `vergund`, `getoetste_waarde` en het afgeleide `onverklaard`
  weg, terwijl de voorberekende momentopname ze wél draagt. Een percentage zonder de getallen
  waaruit het volgt is niet na te rekenen; die drie staan nu in de API.
  **Twee dingen die deze herziening zichtbaar maakte, en die de kern van het dossier zijn:**
  (1) `getoetste_waarde` wijkt op **13 van de 31** stofrijen af van de gemeten waarde — een doel
  op het zomergemiddelde wordt niet tegen de losse meting gelegd — en zonder dat veld lijkt het
  oordeel over een ander getal te gaan dan het doet. (2) **Er zijn twee soorten nul en ze mogen
  niet samenvallen:** op 9 rijen is de meting de *opgeloste* fractie en begrenst een vergunning
  de *totale* vracht, dus is de vraag niet te stellen (`toerekenbaar: false` mét reden); op 6
  rijen is de vraag wél te stellen en is het antwoord nul omdat geen enkele vergunning de stof
  noemt (PFOA). Het eerste is een eigenschap van de grootheid, het tweede een bevinding over het
  register. Bij zink staan ze naast elkaar op de pagina: de fractie mét norm is niet toe te
  rekenen, de fractie die toe te rekenen is heeft geen norm.
  **De vier knoppen zijn een laagvenster geworden (2026-12-03).** Een klik zet die laag in
  **focus**: de andere drie doven op de kaart, en eronder klapt een venster open met de vraag
  die de laag beantwoordt, de aantallen, **waarop haar koppeling rust** (uit `grondslag` per
  rij, niet uit een tabel ernaast) en de grootste posten. Het oogje in de knop blijft puur
  tonen/verbergen — twee handelingen, twee trefvlakken, met een `stopPropagation` ertussen:
  zonder dat opent het oogje óók het venster van een laag die je net onzichtbaar maakte. De
  geopende laag reist mee als `?laag=` in de URL, zodat je in een demo rechtstreeks naar één
  laag kunt doorlinken.
  **⚠️ Twee valkuilen uit die verbouwing.** (1) `const buitenFocus` stond ná de lus die hem
  gebruikt: een **temporal dead zone**, dus een `ReferenceError` op elke paginalading.
  (2) Erger was wat de lezer daarvan zag: de `.catch` op de fetch-keten vangt óók een fout in
  het **tekenen**, en meldde die als *"het eindpunt /api/maaskaart antwoordde niet"* — terwijl
  het eindpunt gewoon 200 gaf. Die twee zijn nu uit elkaar gehouden, met een test erop. Dit
  patroon zit in meer pagina's van dit lab: een `.then(...).catch(...)` die een renderfout als
  netwerkfout rapporteert stuurt je een half uur de verkeerde kant op.
  **⚠️ De legenda gaf twee lagen dezelfde kleur.** "Kan — waterlichamen" en "Gebeurt —
  meetpunten" stonden allebei op `--gebeurt` en `--kan` werd nergens gebruikt. Op een kaart die
  haar hele betoog op vier lagen bouwt zijn twee lagen die er hetzelfde uitzien één laag. De
  bovenstroomse oplichting van een waterlichaam is nu `--kan`; een test telt de vier kleuren en
  eist dat ze verschillen, en drie andere tests binden elk veld aan de kleur van zijn laag en
  de balk aan de twee lagen waaruit hij is opgebouwd (geel vergund in een blauwe baan gemeten).
- **⚠️⚠️ Van 3 naar 105 stoffen: "wij volgen drie stoffen" was onze vraag, niet de bron**
  (2026-12-04, plan `docs/superpowers/plans/2026-12-04-meer-stoffen-in-de-vier-lagen.md`).
  `scripts/13` verdichtte de ruwe WKP-download met een getypte `LABSTOFFEN = {"Ntot","Zn","PFOA"}`.
  Dezelfde download draagt **105** stoffen waarvoor een KRW-norm of een KRW-doel bestaat. Dit is
  letterlijk de negen-van-de-33-Atlas-kolommen nog een keer, één laag verder: een eigenschap van
  onze query stond jarenlang gepubliceerd als een eigenschap van het stelsel.
  **De keuze is nu een regel in plaats van een lijst** (`usecases/kmg/stoffenkeuze.py`): geldige
  Aquo-code · een eenheid die naar een vracht gaat · een norm **of** een doel · een meting in de
  verdichte set. Dat levert 121 kandidaten op, waarvan 105 werkelijk gemeten; 10 worden
  afgewezen (zuurstof op `%`, temperatuur op `°C`, twee somparameters op `ug/kg` biota, en vijf
  biologische maatlatten plus de zuurgraad omdat zij geen eenheid hebben). PFOA staat erin als
  **benoemde uitzondering mét reden**: geen norm en geen toetsresultaat in de bron, en juist dát
  is de bevinding. `TOETSBARE_EENHEDEN` is afgeleid uit `toerekening.EENHEIDSFACTOR` en niet
  overgetypt — een tweede tabel zou een stof toelaten die daar luid omvalt.
  **⚠️ Criterium 2 moet een pósitieve eis zijn.** De eerste versie wees alleen eenheden af die
  niet in de tabel stonden, en liet daarmee élke maatlat zónder eenheid door: Fytoplankton-,
  Macrofauna- en Vis-kwaliteit, Doorzicht, Zuurgraad. Een vracht doorzicht bestaat niet. Een
  mutatietest op die ene voorwaarde bewaakt het.
  **Het verschil tussen 105 en 13 ís de bevinding.** Van de 899 stof-puntcombinaties die te
  toetsen zijn, stelt er in **799** géén enkele vergunning in dit register een grens; **13**
  stoffen worden begrensd (As, Cd, Cl, Cr, Cu, Hg, Mo, Ni, Ntot, Pb, Ptot, V, Zn). PFOA was dus
  geen uitzondering maar de regel die wij niet zagen. Het plan voorspelde 16: antimoon, titaan
  en PFOA zijn gemeten en genormeerd maar door geen vergunning begrensd.
  **De kernbevinding ging van 0–21,5% naar 0–26,3%** (fosfor totaal bij Brakel). Onderweg stond
  hij op 58,8% en dát was een modelfout — zie de volgende rubriek. De zin staat op drie plekken
  (`test_kernbevinding.PLEKKEN`) plus `waterpresentatie.CIJFERS`; de trechter op `/kwaliteit`
  schoof mee (425 → **322** buiten de crosswalk, 87 → **190** gevolgd, 28 → **102** met een
  afleidbare vracht).
  **`HOEDANIGHEID_VERGELIJKBAAR` kreeg `"P"` erbij.** `P` is "uitgedrukt in fosfor" — de hele
  stof in een andere rekeneenheid, net als `N` — tegenover `Pnf` (opgelost) en `pg` (particulair
  gebonden), die fracties zijn. Zonder `P` was fosfor de enige nieuwe stof waarvan élke reeks
  onvergelijkbaar heette, terwijl het KRW-doel juist op het hele water geldt.
  **De scherpste uitkomst van de verbreding: álle twaalf metaalnormen in deze bron gelden op de
  opgeloste fractie (`nf`).** Een vergunning begrenst de totale vracht. Dus is per metaal de
  fractie mét een norm niet toe te rekenen, en heeft de fractie die toe te rekenen is geen norm.
  Bij zink stond dat als losse observatie op `/maaskaart`; het is een eigenschap van de hele
  stofgroep. `vragen.FRACTIE_BEPALEND` ging van 5 handgekozen stoffen naar die 12, met een live
  test die de lijst tegen `krw_normen.json` legt — een getypte lijst **zonder** zo'n test is
  precies hoe die vijf er jaren bleven staan.
  **En een nieuw veld dat een verkeerde conclusie weghaalt:** `doelen.norm_op_andere_fractie()`.
  De pagina zei bij de totaalreeks van arseen "geen norm gevonden", en dat leest als "voor
  arseen bestaat geen norm" — onwaar. Er zijn **95 stofrijen** waar wél een norm is, op een
  andere hoedanigheid; die staan nu als *"wél een norm — andere fractie"* met de waarde en de
  fractie erbij.
  **De crosswalk is afgeleid en wordt op drie plekken op dezelfde manier opgebouwd**
  (`kmg/service.beeld`, `/kwaliteit`, `/herkomst`): `stoffenkeuze.crosswalk(aquo, gemeten_codes)`.
  Hij dekt daardoor elke schrijfwijze die de Aquo-domeintabel kent (5760 namen voor 5630 codes).
  `atlas_register.CROSSWALK` blijft bestaan als **illustratieve basis** voor `/gebruiksruimte` —
  dat is een verzonnen register op de IJssel met AOX erin, waarvoor in de Maas geen norm en geen
  meting bestaat — en `naar_register()` heeft er nu een `crosswalk`-parameter voor. Eén getypte
  tabel voor twee registers met verschillende scope wordt onvermijdelijk voor één van de twee
  onwaar.
  **Het paneel op `/maaskaart` kreeg een stofkiezer in drie groepen** (`maaskaart.GROEPEN`):
  `begrensd` · `onbegrensd` · `onvergelijkbaar`. Die laatste twee zijn béide nul in de vergunde
  kolom en het verschil ertussen is het hele punt — bij `onvergelijkbaar` is de vráág niet te
  stellen, bij `onbegrensd` is zij te stellen en is het antwoord nul. Met 123 stofrijen per punt
  zou een doorlopende lijst de bevinding juist verbergen. `?meetpunt=` en `?stof=` reizen mee in
  de URL, naast `?laag=`.

- **⚠️ Twee publieke pagina's noemen hier een ander aantal, en het verschil is één vergunning.**
  `/herkomst` zegt **15** stoffen begrensd, `/maaskaart` zegt **13**. Beide kloppen en zij
  antwoorden op een andere vraag: de eerste telt waarvoor érgens in dit register een geldige
  grens staat, de tweede waarvoor een vergunning **bovenstrooms van een meetpunt** een grens
  stelt. Het verschil is **antimoon en titaan**, en die worden in het hele Maasregister door
  precies één geldige vergunning begrensd — Sappi Maastricht, `DLB2007/11507` — die loost op
  `NL90_1`, de Midden-Limburgse en Noord-Brabantse kanalen. Dat waterlichaam staat in
  `toerekening.ZONDER_POSITIE`: gevoed uit en lozend op de Maas op meerdere punten, zonder
  stroomschema niet te plaatsen. Dus: gemeten, genormeerd **én** vergund, en toch buiten elke
  toerekening — door een beperking van dit lab, niet door een gat in de data.
  `/herkomst` zegt dat zelf (`buiten_stroomvolgorde` + reden, met de namen erbij) en een test
  eist dat een verschil nooit onverklaard blijft staan. Dit lab heeft eerder twee pagina's gehad
  die elkaar over hetzelfde feit tegenspraken zonder dat iets omviel (het waterlichaam op
  `/wasstraat` tegen `/toezicht`) — dáárom staat die test er.
  **Dit sluit ook de voorspelling van het plan.** Dat rekende op 16 stoffen; het zijn 13 op de
  kaart. De drie die afvallen zijn nu elk met reden bekend: antimoon en titaan om de reden
  hierboven, en PFOA omdat geen enkele vergunning die stof noemt.

- **⚠️⚠️ De modelfout die de verbreding blootlegde: een jaarvracht en een concentratie-eis zijn
  gelijktijdige grenzen, geen alternatieven** (`kmg/lozingsmodel.vrachten_op_code` en
  `gebruiksruimte/atlas_register._post`, gecorrigeerd 2026-12-04).
  Een vergunning stelt vaak meer grenzen voor dezelfde stof, en die vallen in twee soorten.
  **Alternatieven** — zelfde dimensie én zelfde periode, twee waarden — zijn eisen voor
  verschillende bedrijfssituaties of lozingspunten, en daar is de ruimste bindend (maximum, de
  oude regel, ongewijzigd). **Gelijktijdige grenzen** — een andere dimensie of een andere
  periode — moeten álle gehaald worden, dus daar is de strakste bindend (minimum). Dat tweede
  ontbrekende onderscheid maakte van alles één plat maximum.
  Hoe duur dat was bleek pas bij 105 stoffen, toen kwik en vanadium bovenaan de toerekening
  kwamen: Sitech (`2019-Z4532`) mag **3,3 kg kwik per jaar**, en uit 0,7 µg/l bij 5834 m³/u rolde
  **35,8 kg** — een factor 10,8. Voor vanadium staat **750 kg/jaar** naast 45 kg/week (= 2340) en
  59,4 µg/l (= 3036); het model nam 3036. Daarmee stond de kernbevinding kortstondig op 58,8%
  in plaats van 26,3%.
  **Zink zat er al in** (AHC Benelux), dus dit was geen nieuw defect maar een klein defect dat
  groot werd. En de docstring van `vrachten_op_code` beschreef al gedrag dat de code niet had
  ("per grondslag het maximum en daarna de strengste grondslag") — het was altijd één plat
  maximum. Dat is in dit lab nu de zevende keer dat een tekst beweerde iets te bewaken.
  De keuze is na te rekenen in plaats van te geloven: elke post draagt `ruimere_eisen` met wat
  de andere soorten eis zouden hebben opgeleverd. Vier tests pinnen het, waarvan twee met de
  getallen bewust omgekeerd aan de intuïtieve "neem de bovengrens", zodat een terugkeer naar het
  maximum omvalt.

- ✅ **De stand van het datakwaliteitsonderzoek (`/datakwaliteit`, `/api/datakwaliteit`):**
  wat er is gemeten, wat vier specialisten eraan weerlegden, welke maatregelen zijn gebouwd en —
  de bruikbare helft — **welke vraag welke maatregel tegenhoudt**. 20e lid van het waterdossier.
  Data in `usecases/datakwaliteitsvragen.py`: 33 vragen over vier invalshoeken (29 open, 4
  tijdens de review beantwoord, 4 die een maatregel blokkeren) en 10 maatregelen waarvan 5
  gebouwd.
  **Een vraag zonder gevolg is een nieuwsgierigheid; een vraag die een maatregel tegenhoudt is
  een opdracht.** Elke open vraag draagt daarom `verandert` en een test eist dat dat veld er is
  en niet te vaag — zonder dat kan een specialist niet zien of zijn tijd ergens toe leidt.
  **`blokkade` en `blokkeert` wijzen naar elkaar, en een test controleert béide richtingen.**
  Eén richting laat een weeskind toe: een maatregel die wacht op een vraag die niets blokkeert
  wacht op iets wat niemand gaat beantwoorden. Dat ving meteen een echte fout — W4 claimde
  maatregel 8 tegen te houden terwijl die gewoon uitvoerbaar is.
  **Alles telbaar is afgeleid, en `controle` verwijst naar een getal uit de momentopnamen.** Een
  test eist dat elke `controle`-sleutel werkelijk bestaat; drie verwijzingen bungelden (waarvan
  één tikfout, `kernbevinding` in plaats van `kernbevinding_pct`) en zijn op `None` gezet in
  plaats van op een verzonnen getal. Op een pagina óver datakwaliteit is een getypt getal dat
  niet meer klopt het probleem dat zij beschrijft.
  **⚠️ Twee dingen gevonden op 400 pixels en niet in de code:** de pagina miste de eigen
  `.waternav`-regels, waardoor de geïnjecteerde balk ongestyled bleef en de héle pagina
  horizontaal scrollde; en de disciplinetabel liep buiten beeld tot zij een eigen
  `overflow-x:auto`-container kreeg. Elke nieuwe waterpagina moet die nav-opmaak zelf meenemen —
  `__WATERNAV__` levert alleen de HTML.

- **⚠️⚠️ De toetsconventie: dit lab publiceerde 31 normoverschrijdingen die de bron zelf
  `Voldoet` noemt** (gevonden en gerepareerd 2026-12-04; volledige analyse in
  `docs/datakwaliteitsdossier-maas.md`, reviews in `docs/reviews/`).
  **`Limietsymbool = '<'` betekent dat de stof niet boven de rapportagegrens is aangetroffen en
  dat de waarde ín het veld die grens is — geen meting.** Dat geldt voor **4621 van de 8666**
  reeksen (de mediaan zélf is daar een grens) en voor **3461** is élke waarneming dat. Op de
  negen Maas-punten: 577 van 1105 stofrijen.
  **Het was geen presentatiefout maar een beslissingsfout.** `doelen.toets()` kende
  `onder_rapportagegrens` niet, dus de censurering werkte door in de normtoetsing: van de 108
  berekende overschrijdingen rustten er 58 op een gecensureerde reeks en **34 op een reeks
  waarin élke meting een non-detect is**. Die gingen als `t:Overschrijding` de toezichtgraaf in.
  **En de conventie stond in een bestand dat dit lab al in huis had.** In `krw_normen.json` is
  `getoetst / rapportagegrens` bij grondslag **jaargemiddelde exact 0,500 in 1026 van de 1513**
  gevallen en bij **maximum exact 1,000 in 843 van 1156**. RWS vult dus een halve
  rapportagegrens in; dit lab gebruikte de ruwe waarde en kwam op het dubbele uit. Alle vijf
  "overschrijdingen" bij Stevensweert krijgen van RWS het oordeel **`Voldoet`**.
  Gerepareerd in `scripts/13` (`CONVENTIE_FACTOR`, plus `rapportagegrens`,
  `mediaan_is_rapportagegrens`, `volledig_onder_rapportagegrens` en de conventie-aggregaten per
  reeks) en `kmg/doelen.getoetste_waarde()`. Uitkomst: **108 → 69 overschrijdingen**, volledig
  gecensureerde van **34 → 0**.
  **Een rapportagegrens bóven de norm is geen overschrijding maar een onmeetbaarheid.** Blijft
  ook de halve grens boven de norm, dan kan met dit meetnet niet worden vastgesteld of de norm
  gehaald wordt — in geen van beide richtingen. Dat is nu een eigen uitkomst
  (`soort: "niet toetsbaar: rapportagegrens boven de norm"`, 4 gevallen) waarop
  `context.is_overschreden` niet aanslaat.
  **⚠️ Let op bij het testen hiervan.** Een test die zijn reeks met de hand bouwt en
  `jaargemiddelde_conventie` zelf invult, raakt `scripts/13` nooit — zet `CONVENTIE_FACTOR` daar
  terug op 1,0 en zo'n test blijft groen terwijl élke gepubliceerde toets weer op de volle grens
  rust. Dat gat bleek uit een mutatie en is gedicht met een test op `_censurering` zelf.
  **De verdeling die hieruit volgt is de eerlijkste uitspraak die dit lab over zijn eigen data
  doet:** van de 3498 chemische oordelen rusten er **866 op een meting**, 997 op de conventie en
  1635 op een niet-aantreffen. Dat staat per stofrij op `/maaskaart`.

- **⚠️ Het bindende jaarvolume: een piekdebiet is niet het volume dat er een jaar door gaat**
  (gerepareerd 2026-12-04, `atlas_register.jaarvolume_m3`).
  `_debiet_m3_per_uur()` nam het **maximum** over alle debieteisen en rekende dat ×8760. Alle
  debieteisen moeten echter **gelijktijdig** gehaald worden, dus het jaarvolume is het
  **minimum** van hun jaarequivalenten — dezelfde regel als bij de vrachteisen, één laag lager.
  Vijf vergunningen dragen eisen over meerdere perioden die een gepubliceerde vracht raken; bij
  het Ministerie van Defensie (`LB1994/11341`) rekende dit lab met 1825 m³/jaar waar de
  vergunning er 120 toestaat — **factor 15,2**. De piek blijft apart bestaan als
  `debiet_m3_per_uur` (dat is wat de vergunning per uur toestaat en hoort op de pagina); het
  nieuwe `jaarvolume_m3` is wat een concentratie naar een jaarvracht omrekent.
  **Dit kwam uit de weerlegging van een bevinding van dit lab zelf.** Het dossier meldde eerst
  dat één vergunning intern een factor 599 uiteenliep (O-I Manufacturing). Een reviewer stelde
  de toets voor die dat omkeerde: **deel de jaarvracht door de concentratie-eis en het bedoelde
  debiet valt eruit.** O-I geeft over vier stoffen 125.000 / 133.333 / 133.333 / 133.333
  m³/**jaar** — spreiding 1,07×, volkomen consistent. Het was óns debietgetal dat 598,6× te hoog
  stond. Die deling is nu `scripts/datakwaliteit/11_verifieer_vergunning.py` en zij hoort bij
  elke nieuwe vergunningbron als plausibiliteitstoets te draaien.
  **En het veld dat het antwoord al droeg:** 54 van de 58 debietrijen hebben
  `Bewerkingsmethode = "Maximum waarde"`. Dat veld wordt opgehaald en in nul berekeningen
  gebruikt — de negen-van-de-33-kolommen nog een keer, één laag dieper.

- **⚠️⚠️ Vier van de negen meetpunten liggen op water waar het eigen model niet geldt**
  (`kmg/stroomgebied.is_hoofdstroom`, 2026-12-04).
  Dit lab sluit kustwater uit met een expliciet argument: het toerekeningsmodel deelt een vracht
  door een jaarafvoer, en die grootheid bestaat daar niet. **Dat argument werd niet consistent
  toegepast.** `krw_waterlichamen.json` zegt zelf dat `NL94_11` (Haringvlietsluis) categorie
  **Overgangswater** is (type O2b) en dat `NL94_1/_5/_6/_10` type **R8** dragen — zoet
  getijdenwater — en alle vijf stonden in de stroomvolgorde. Omgekeerd zit `NL91JK`
  (Julianakanaal, categorie **Meer**) er wél in terwijl `NL90_1` (óók Meer, 18 vergunningen) er
  juist om die reden uit is.
  **Chloride bewijst het, als conservatieve tracer** — het bezinkt niet en breekt niet af.
  Mediaan: **34 mg/l** bij Eijsden (het zoete Maas-eindlid), 48 bij Brakel, 67 en 68 bij
  Bovensluis en Stad aan 't Haringvliet, **87 bij de Haringvlietsluis** — boven zowel de Maas
  (34) als de Rijn (65). Daar mengt een zoute derde bron bij.
  **Gevolg voor de kernbevinding:** zes van de tien hoogste toegerekende aandelen stonden op dat
  water, inclusief het hoogste. Hoogste op de **hoofdstroom** (R7/R16): **16,3%**; op
  getijdenwater 22,8%. De gepubliceerde zin is daarom **"op de hoofdstroom van de Maas verklaart
  het vergunde deel 0 tot 16,3%"**, en `test_kernbevinding` filtert op `hoofdstroom is True`.
  `is_hoofdstroom()` heeft **drie** uitkomsten: `None` bij een onbekend watertype is geen `True`
  — niet weten of het model geldt, is geen grond om te publiceren.

- **⚠️ Een drempel die iedereen haalt, sorteert niets — en dat staat nog open.**
  `signalen.DREMPELS["norm_overschreden_bovenstrooms"]` is 1, en `zwaarte()` geeft `hoog` zodra
  de drempel gehaald is. Omvang per waterlichaam is 9·8·8·8·7·7·7·5·5·2, dus **zwaarte `hoog` op
  tien van de tien** — het signaal waarmee een inspecteur sorteert onderscheidt niets. Dit is de
  `wasstraat.op_orde`-fout voor de derde keer, nu in de prioritering. Maatregel 1 haalde de
  vals-positieven eruit (omvang was 14–3) maar niet dit. **Een nieuwe drempel kiezen is een
  oordeel over wat urgent is en hoort bij een toezichthouder**, niet bij dit lab; de vraag staat
  als T4 in het dossier.

- **⚠️ "Niet van toepassing" stond 327 keer op één pagina** (gecorrigeerd 2026-12-04, naar aan
  leiding van Bobs vraag *"waarom staat overal niet van toepassing"*). De Aquo-omschrijving van
  `HoedanigheidCode = NVT` is letterlijk "Niet van toepassing", en **6791 van de 8666 reeksen**
  in de meetset dragen die code. Naast een stofnaam leest dat als *"deze stof is niet van
  toepassing"*, terwijl het veld zegt dat er géén fractie is opgegeven — de meting gaat over de
  stof als zodanig. Met drie stoffen was dat een rariteit; met 105 was het de meest voorkomende
  tekst op `/kmg`.
  `lozingsmodel.hoedanigheid_leesbaar()` geeft nu per hoedanigheid een `label`, de `bron` (de
  letterlijke Aquo-tekst, die de pagina's in een `title` zetten) en `fractie`. De acht
  hoedanigheden in de set: `NVT` → "de hele stof", `N`/`P` → "de hele stof, in stikstof/fosfor",
  `nf` → "opgelost", `pg` → "particulair gebonden", `Nnf`/`Pnf` → "opgelost, in …", `Npg` →
  "particulair gebonden, in stikstof".
  **`fractie` wordt afgeleid uit `HOEDANIGHEID_VERGELIJKBAAR`**, en daarvoor is die set van
  `kmg/service.py` naar `kmg/lozingsmodel.py` verhuisd — het is een eigenschap van de
  hoedanigheid, niet van één pagina. Eén waarheid: een reeks die op de pagina "de hele stof"
  heet is precies een reeks waaraan het model toerekent. Twee lijstjes die dat los vastleggen
  lopen uiteen, en dan spreekt de pagina het model tegen over de kern van dit dossier.
  **De verrijking gebeurt in `metingen.laad()`, bij de bron.** Drie pagina's lezen die set
  (`/kmg` via `service.beeld`, `/maaskaart` via de momentopname, `/toezicht` via
  `toezicht.context`) en elk hun eigen vertaling laten maken is hoe twee pagina's ooit een ander
  label voor dezelfde reeks gingen tonen.
  **⚠️ Twee plekken houden de letterlijke tekst met opzet.** Op `/toezicht` staat de ruwe
  Atlas-rij als bewijsregel (`hoedanigheid: Niet van toepassing · bewerkingsmethode: …`) — dat
  is een bewijsstuk en geen weergave, en hem relabelen zou het bewijs vervalsen. En op
  `/eindbeeld` staat de tekst **tussen aanhalingstekens** als bevinding over het
  vergunningveld: "gevuld in 780 van de 782 rijen, maar zegt bij zink 32 van de 35 keer 'Niet
  van toepassing'". Wie die twee ooit "ook nog opschoont", haalt juist de vindplaats en de
  bevinding weg.
  Een live test eist dat de labeltabel élke hoedanigheid in de echte meetset dekt
  (`hoedanigheid_uitleg.bekend`), zodat een negende code luid omvalt in plaats van stil als
  ruwe Aquo-tekst op de pagina te belanden.

- **⚠️ `maaskaart._kg_jaar` rondde een echte hoeveelheid tot nul af**, en dat kwam pas boven met
  105 stoffen. 3·10⁻⁵ µg/l ruimte bij 260 m³/s is 0,25 kg per jaar, en `round()` maakte daar 0
  van — en nul leest als "hier kan niets bij". Twee bestaande tests op `/maaskaart` die het teken
  van de vracht aan dat van de concentratie binden, vielen hierop om; die hadden gelijk. Onder
  één kilo wordt nu op drie decimalen afgerond.

- ✅ **Wasstraat & toezicht — één regelset, twee lezers (`/wasstraat` + `/toezicht`):** hetzelfde
  Maas-register, maar met de vraag van de **toezichthouder** in plaats van die van de
  vergunningverlener: niet "wat kan hier nog" maar **"waar moet ik gaan kijken"**. Een gat in de
  data is hier zélf een signaal, geen beperking. Elf **deterministische** signaalregels
  (`usecases/toezicht/signalen.py`), elk een gewone functie met een eigen test — **géén taalmodel
  in de signaalbepaling**, want een signaal dat een model "zag" is niet navraagbaar. Het model legt
  alleen uit, en **zwijgt zonder benoemde vindplaats**.
  **De elf regels staan op twee assen, en die twee zijn níet hetzelfde — houd ze apart:**
  * **`Regel.laag`** (één `frozenset` in `signalen.py`, nergens een tweede lijst) scheidt
    **papier** (8) van **werkelijkheid** (3): heeft deze regel meetdata of stroomrichting nodig?
    Dat bepaalt op wélke pagina zij landt — `/wasstraat` voor de vergunningverlener,
    `/toezicht` voor de toezichthouder. Beide filtermodules (`wasstraat.dossier._is_papier`,
    `toezicht.weergave._is_werkelijkheid`) lezen die ene eigenschap.
  * **`signalen.is_voorbehoud`** (afgeleid uit drempel ≥ 99 in `DREMPELS`) scheidt binnen het
    papier de **bevinding** (6) van het **voorbehoud** (2). `niet_regime_zuiver` en
    `geen_geldigheidsduur` zijn geen bevinding: de eerste vuurt op **68 van de 69**
    vergunningen (hij vuurt juist alléén als het regime er staat, dus "vermeld het regime" was
    een onuitvoerbare opdracht), de tweede op bijna het hele register omdat **620 van de 782**
    rijen geen einddatum dragen — een tekort in de dekking van de bron, niet in de vergunning.
    **⚠️ De motivering onder die tweede was tot 2026-11-29 zelf onjuist:** zij luidde dat de
    Atlas géén geldigheidsperiode per voorschrift kent, en de regel vuurde daarom op 69 van de
    69 zonder iets te meten. De bron kent die velden wél; de regel telt nu de voorschriften die
    werkelijk geen einddatum dragen en kán dus zwijgen. Uit diezelfde correctie kwam de achtste
    papierregel, **`verlopen_voorschrift`**, en dat is wél een bevinding: de einddatum in de
    bron ligt vóór de peildatum. Op het echte register vuurt hij bij **zes** vestigingen,
    waarvan er **drie** (Solvay, Johnson Matthey en een RWZI van Waterschapsbedrijf Limburg)
    geen enkele geldende eis meer dragen.
    Stonden ze als bevinding in de lijst, dan was het minimum aantal papiersignalen 1 en was
    `wasstraat.op_orde` **dode code**. Nu zijn ze een voorbehoud en haalt **4 van de 69**
    vergunningen nul bevindingen. **Let op bij dat getal:** zonder de Aquo-domeintabel zijn het
    16, want dan vuurt `vervallen_code` nergens (55 treffers) omdat elke code geldig lijkt.
    `tests/test_toezicht_live.py::test_op_orde_is_bereikbaar_op_het_echte_register` pint dit op
    het echte register — een fixture kán dit niet vangen, want de fixture is de verzonnen toestand.
  **`/wasstraat` (de vergunningverlener)** draagt per bevinding de reparatie die eruit volgt, de
  uitleg mét vindplaats (de vierde pijplijnstap kost **7,4 van de 7,4 seconden** en leverde eerder
  `waarom`/`waarom_vindplaatsen` op die de pagina niet toonde — dat was het bewijsstuk dat de
  reparatie onderbouwt, bijvoorbeeld *"'Zwevende stof' is in de Aquo-domeintabel ingetrokken (code
  ZS, status Vervallen)"*), en de pijplijn plus runlog. **Read-only, bewust**: geen POST/PUT/
  PATCH/DELETE op enige route, en de enige bezoeker-gestuurde invoer is de id-string, die
  uitsluitend in een opzoeking op het register wordt gebruikt. De tests eisen **405** en niet
  `in (404, 405)` — met 404 erbij slaagt zo'n test ook als de route helemaal weg is en bewaakt
  zij niets.
  **`/toezicht` (de toezichthouder)** draagt de drie werkelijkheidssignalen met bewijs en de vraag
  die je ter plaatse kunt stellen, de metingen bij het waterlichaam van deze vergunning (mét
  hoedanigheid en oordeel apart), en de uitkomst van de papiercontrole als context. Het
  waterlichaam staat **alleen hier** op de kaart, niet op `/wasstraat`: de Atlas draagt dat veld
  nooit, dus de papierkaart zette er een rood ontbrekend-signaal op terwijl de zusterpagina het
  uit een coördinaatopzoeking wél weet — twee publieke pagina's die elkaar tegenspraken over
  hetzelfde feit.
  **De identiteit reist mee in de URL** (`?vergunning=` op `/wasstraat`, `?vestiging=` op
  `/toezicht`, met `history.replaceState` bij wisselen in de kiezer). Zonder dat las een
  inspecteur bij Solvay "13 bevindingen staan open voor **deze** vergunning", klikte door, en
  kreeg de bevindingen van een andere vestiging te zien.
  **Twee voorbehouden die `/toezicht` expliciet uitspreekt** omdat `norm_overschreden_bovenstrooms`
  anders een richting beweert die zij niet heeft vastgesteld: (a) betreft een bewijsregel een
  meetpunt in hetzelfde waterlichaam als de vestiging, dan is de stroomrichting daar niet
  vastgesteld — `toerekening.is_bovenstrooms(X, X)` is per definitie waar (live op `HAVENS`:
  twee van de vier bewijsregels liggen stroomopwaarts van de vestiging); en (b) staat het
  waterlichaam niet in `toerekening.STROOMVOLGORDE` (`NL90_1` draagt **18** vergunningen), dan
  meldt het dossier dat via `toerekening.reden_niet_bovenstrooms()` in plaats van stil "geen
  signaal bovenstrooms" te laten lezen.
  **De invariant waarop de twee pagina's samen rusten** staat als live test vast: `/wasstraat`
  draait de pijplijn met één contextsleutel en `/toezicht` met vijf, dus "13 bevindingen staan
  open" is alleen waar zolang geen papierregel een contextsleutel leest. Over alle 69
  vergunningen: 0 afwijkingen. Eén regel die dat ooit doet, en de twee pagina's noemen
  verschillende getallen voor hetzelfde feit zonder dat er iets omvalt.
  Verder: `dossier.py` (de kaart met ontbrekende velden zichtbaar, de gerangschikte signalen, de
  voorbehouden), `rapport.py` (een `.xlsx`, een blad per signaal), `graaf.py`/`vraag.py` (lokale
  triple-store plus een **AST-gebaseerde** SPARQL-validator — regex op SPARQL is te omzeilen; een
  ontbrekende `LIMIT` wordt geweigerd en een te grote ook, zodat de uitgevoerde query nooit
  afwijkt van wat de lezer ziet), `aquo.py` (geldige **én ingetrokken** codes uit de ruwe CSV —
  zonder die tweede opzoektabel is signaal 2 dode code, want `lozingsmodel.laad_parameters()`
  levert alleen geldige codes), `uitleg.py`, `terugkoppeling.py`, `woordvorm.py` (de Nederlandse
  **ij-digraaf**: `.capitalize()` maakt van "ijzer" → "Ijzer"), `runner.py`/`runlog.py`/
  `pijplijn.py`, en `wasstraat/dossier.py` + `toezicht/weergave.py` voor de twee filters.
  **De agents staan in CrewAI-vorm in `config/agents.yaml`**, en dat is het punt en geen
  inrichtingsdetail: in dit lab is de gegevensherkomst zichtbaar en de **bewerking** niet. Drie van
  de zes agents dragen géén `llm`-sleutel — de grens "agents bepalen geen signalen" staat er als
  een *afwezig veld* in plaats van als een belofte in proza, en de runner geeft die agents nooit
  een model door, ook niet als `draai()` er een meekrijgt. **`mag_llm` ≠ gebruik:** die sleutel in
  `/api/wasstraat/pijplijn` meet *gerechtigdheid* (heet daarom niet meer `heeft_llm`); wat er in
  een run werkelijk is aangeroepen staat per stap in de runlog, via een tellende omhulling. De
  configuratiepagina is **read-only** — de reden staat als één zin bij de tabel, geen
  disclaimerblok. CrewAI zelf draait hier aantoonbaar (1.15.41, aarch64, tegen Qwen op `:8080`)
  maar past **niet in deze venv**: het eist `pydantic<2.13` en dit project draait op 2.13.4.
  Telemetrie staat er standaard aan, uit met één van `OTEL_SDK_DISABLED`,
  `CREWAI_DISABLE_TELEMETRY`, `CREWAI_DISABLE_TRACKING`.
  **Vier valkuilen die deze use-case duur heeft betaald**, alle vier gevonden door de **draaiende
  dienst** te bevragen en geen van de vier door code te lezen: (1) **`locatiecode` is géén
  sleutel** — 69 registerregels, 61 distincte codes, en de 8 dubbele dekken twéé verschillende
  vergunningen op dezelfde locatie (Tata Steel: `RWS-2015/19557` met 118 rijen én
  `RWS/DNB-2012/5083` met 12), dus acht vergunningen waren onbereikbaar; de identiteit is nu
  `locatiecode::kenmerk`. (2) **132 van de 782 voorschriften zijn identieke dubbele rijen** (17%) —
  `gebruiksruimte/atlas_register._dedupe()` bestond al met precies die reden in zijn docstring;
  `toezicht` ontdubbelt nu één keer, op de grens waar het register binnenkomt. (3) **grenswaarden
  in verschillende eenheden vergelijken** gaf "factor 35.704.419×" op Warmte (MJ/dag tegen
  MJ/seconde) — regel 4 groepeert nu op `(parameter, eenheid)` en sluit `Zuurgraad` uit, want een
  pH-venster is een correcte vergunning en een pH-verhouding is sowieso betekenisloos; de telling
  ging van 164 naar **114**, en 54% van die oude 164 was artefact. (4) **een bare Aquo-code matcht
  een gewoon Nederlands woord** — `Te` (tellurium) in "vracht niet **te** bepalen" gaf twee
  signalen een tellurium-norm mét bronvermelding. Codes matchen nu hoofdlettergevoelig op
  woordgrens.
  **En de les die boven die vier uitstijgt:** in élke reviewronde van deze use-case kwam iedere
  must-fix uit het **bevragen van de draaiende dienst**, en geen enkele uit het lezen van de diff.
  De ernstige defecten zaten bovendien niet in code die verkeerd rekende, maar in **tests, logs en
  docstrings die beweerden iets te bewaken** — zes keer. Bevraag dus de dienst, en wantrouw een
  groene test die je niet hebt zien falen.
  NB: een afwezige uitleg is zichtbaar als afwezig, mét de reden, en met onderscheid tussen "geen
  bron had iets" en "al eerder gegeven". Deel C (de `.xlsx`) en de bevraagbare laag zijn gebouwd en
  getest maar hebben nog géén route — eerlijk afwezig, niet beweerd. Plannen en beslissingen:
  `docs/superpowers/plans/2026-11-13-toezichtsignalen-agentic-maas.md` en
  `2026-11-14-wasstraat-en-toezicht-splitsen.md`.
- ✅ **Onder water (`/onderwater`, `/api/onderwater`):** de technische anatomie van `/wasstraat`
  en `/toezicht`, als 15e lid van het waterdossier. In dit lab is de gegevens*herkomst* zichtbaar
  en de *bewerking* niet; deze pagina brengt die bij elkaar: de twee pagina's met hun aantallen,
  de tien regels met drempel en wat `omvang` daar betekent, de agents en taken, de
  taalmodelgrens, de vijf bronnen met hun licentiepositie, en de configuratiesleutels.
  **Deze pagina doet beweringen over andere code, en dat is haar risico:** typt zij haar getallen,
  dan gaat zij liegen zodra de code schuift, en de lezer heeft niets anders om dat tegen te
  houden. Alles telbare is daarom afgeleid — regels uit `signalen.REGELS`, drempels uit
  `DREMPELS`, de twee assen uit `Regel.laag` en `is_voorbehoud`, agents en taken uit de YAML die
  de runner zelf leest. `tests/test_onderwater.py` scant de uitlegteksten op losse getallen en
  `tests/test_api_onderwater.py` eist dat géén regel-id en géén agentnaam in de HTML staat.
  **Twee harde grenzen:** geen configuratiesectie dumpen (`core/config.yaml` draagt ook
  `submit_token` en api-headernamen, dus `CONFIGSLEUTELS` is een **witte lijst**), en geen
  absoluut serverpad — paden worden tot hun laatste twee segmenten afgekort, dezelfde regel die
  de eindreview op `/api/wasstraat/pijplijn` oplegde. Een ontbrekende sleutel wordt als
  *ontbrekend* getoond en niet weggelaten: dat laatste zou precies de misconfiguratie verbergen
  die deze pagina hoort te laten zien, en dat is één keer echt gebeurd met `normen_pad`.
  **Bij de twee signaalpagina's horen twee aanvullingen:** op `/wasstraat` klappen de agentrijen
  open (`goal`, `backstory`, tools, taken en de `llm`-regel uit de YAML — die laatste werd tot
  één boolean platgeslagen terwijl zij model, endpoint en "geïnjecteerd door de runner" noemt);
  op `/toezicht` staan de agents die in **déze** run hebben gedraaid, via
  `pijplijn.gedraaide_agents`, dat de **runlog** als bron neemt en niet de configuratie — zes
  agents staan in de YAML, vier draaien, en `vraagsteller`/`terugkoppelaar` hebben geen taak.
  `mag_llm` (mocht) en `llm_aangeroepen` (deed) staan daar náást elkaar; bij Solvay mocht de
  uitlegger wel en deed hij niet. Alle drie gebruiken een `<details>` in plaats van eigen
  klikcode, zodat de rij van zichzelf toetsenbordbereikbaar is.
  **De proza is apart bewaakt** (`tests/test_paginaproza.py`): de twee signaalpagina's schrijven
  hun aantallen uitgeschreven ("Zeven deterministische regels … Vijf daarvan leveren een
  bevinding op"), en dat is precies waar een pagina stil kan gaan liegen — in de eindreview
  tweemaal gebeurd. Elke claim wordt tegen de catalogus gelegd (7 op `/wasstraat`, 3 op
  `/toezicht`). **Let op bij die test:** de HTML moet eerst op **witruimte genormaliseerd**
  worden, want de zinnen zijn op leeslengte afgebroken en zonder dat raakt geen enkel patroon
  iets — de bewaking is dan groen en leeg. Er staat ook een ondergrens op het aantal gevonden
  claims, en de niet-leegheid is met een mutatie op de echte pagina bewezen.
- ✅ **De vraagweg (`POST /api/toezicht/vraag`, chatbox op `/toezicht`):** een vrije vraag over
  de toezichtgraaf — NL → SPARQL → **validatie** → uitvoering, met de uitgevoerde query zichtbaar.
  Vierde toepassing van hetzelfde huisstramien naast `/chatbot` (RAG), `/datavraag` (NL→SPARQL) en
  `/afval` (NL→SQL). De machinerie (`graaf.py`, `vraag.py`) bestond al en getest; wat ontbrak was
  een route — en één inhoudelijk stuk.
  **Dat stuk is de brug: `graaf.bouw` neemt nu ook de signalen op als `t:Signaal`**, met `t:laag`
  (papier/werkelijkheid) en `t:rol` (bevinding/voorbehoud) als de twee assen. Zonder die klasse kon
  de graaf wél zeggen welke grenswaarde aangenomen is, maar niet welke vergunning een open
  wasstraatbevinding heeft — en juist de vraag die over de twee lezers heen loopt heeft waarde.
  Live geverifieerd: *"Welke vergunningen hebben een papierbevinding en ook een
  werkelijkheidssignaal?"* geeft **58 vergunningen** met naam, locatiecode en kenmerk.
  **`context` mag een functie `vestiging -> dict` zijn, en dat is noodzaak geen gemak:**
  `waterlichaam` wordt uit de eigen coördinaat van elke vergunning opgezocht. Eén waterlichaam aan
  het hele register toekennen zou `regel_norm_overschreden_bovenstrooms` laten vuren met een
  richting die voor vrijwel elke vergunning onjuist is.
  **De graaf wordt gecachet (TTL 1 dag), want hij is duur** — niet de triples (~72.000 in 0,5 s)
  maar het waterlichaam per vergunning (~8 s over 62, al parallel in `kmg_service`). Koud duurt
  een vraag ~38 s, warm ~10 s; dat laatste is vrijwel geheel het taalmodel.
  **De route loopt dóór de `vraagsteller`-agent, niet eromheen** (`runner.Crew.los_uitvoeren`).
  Die agent heeft geen taak in `tasks.yaml` — zijn werk is een losse actie — maar de actie gaat
  langs dezelfde drie poorten als een pijplijnstap: de tool komt uit zijn eigen `tools`-lijst, het
  taalmodel door de §4.4-grens, en de stap komt in de runlog met `llm` op **gebruik**. Haal de
  `llm`-sleutel bij `vraagsteller` weg en de vraagweg weigert, in plaats van stil toch een model te
  gebruiken; een test dwingt dat af. Zonder deze omweg deed de route het werk van een agent achter
  zijn rug om en bepaalde `agents.yaml` voor dit pad niets.
  **Dit is de eerste plek bij deze pagina's waar werkelijk een taalmodel draait** — beide
  dossierroutes geven `llm=None` door en blijven dat doen. De pagina zegt dat expliciet, en een
  test bewaakt die zin: anders wordt "geen taalmodel" stil onwaar.
  **Twee dingen die alleen uit het bevragen van de draaiende dienst kwamen:** (1) het model schreef
  een correcte brugvraag maar selecteerde het vestigingsknooppunt, en dat is een **blank node** —
  100 rijen met `Na5f43702f94c…`, onbruikbaar. De naam zat alleen drie stappen diep achter
  `t:heeftVeld` → Bewering → `t:waarde`. `naam`, `locatiecode` en `kenmerk` staan nu óók als
  gewone literal op de vestiging (`IDENTIFICERENDE_VELDEN`), met de Bewering ernaast voor de
  zekerheid; de grounding zegt expliciet die te selecteren. (2) Zonder `DISTINCT` levert een dubbel
  `t:heeftSignaal`-pad het kruisproduct op — 100 rijen over 69 vergunningen — dus de grounding
  schrijft `SELECT DISTINCT` voor bij twee paden. **En de validator bewees zich live:** gevraagd om
  alles te verwijderen schreef het model `DELETE WHERE { ?signaal a t:Signaal }. LIMIT 1000000`,
  en die is geweigerd, zichtbaar als geweigerde query, met nul rijen. De pagina labelt zo'n query
  dan ook als *"Geweigerde query — niet uitgevoerd"* en niet als uitgevoerd.
- ✅ **De graaf wordt opgebouwd en bewaard, niet elke keer opnieuw** (`scripts/22_bouw_toezicht
  graaf.py` → `leefomgevinglab.toezicht.graaf_pad`, Turtle op NVMe, **nooit in de repo**). De
  vraagweg leest dat bestand bij voorkeur en bouwt alleen live als het ontbreekt.
  **De reden is niet snelheid.** Nagemeten: inlezen ~4 s tegen ~9 s live bouwen, op een vraag die
  ~10 s aan het taalmodel besteedt — en de graaf stond al een dag in het geheugen. De winst is
  (a) **herleidbaarheid**: een bestand draagt een datum, dus een antwoord is te herleiden tot een
  versie van het register, en (b) **robuustheid**: live bouwen heeft de Atlas plús een
  coördinaatopzoeking per vergunning nodig, dus zonder bestand ligt de vraagweg eruit zodra de
  Atlas eruit ligt. Gemeten uitkomst: 69 vestigingen, 650 voorschriften, 598 signalen, **72.682
  triples, 2,4 MB**, bouwen in ~14 s.
  **Eén bouwer, twee aanroepers** (`usecases/toezicht/graafbouw.py`). De route bouwde de graaf
  eerst zelf en het script ook — en het script deed het **zonder context**, dus zonder
  `t:Signaal`, dus zonder de brug tussen de twee lezers. Een bestand met die halve graaf is erger
  dan geen bestand, want de route leest het bestand bij voorkeur.
  **⚠️ En de fout die daarna nog opdook, is precies de reden dat hier een live test op staat:**
  het script bouwde op het **rauwe** Atlas-antwoord terwijl de route eerst ontdubbelt
  (`register.voorbereid`, 132 letterlijk herhaalde voorschriften = 17% van 782). Verschil:
  **75.190 tegen 72.682 triples**, 782 tegen 650 voorschriften — en niets viel om. Sinds de fix
  zijn ze gelijk, en `tests/test_toezicht_live.py::test_de_opgebouwde_graaf_op_schijf_is_dezelfde
  _als_de_route_live_bouwt` vergelijkt de telling per klasse (niet de triples zelf: blank-node-
  id's verschillen per bouw).
  **Verouderen mag niet stil.** Een oud bestand wordt wél gebruikt — beter een herleidbaar
  antwoord van vorige week dan geen antwoord — maar `meta["verouderd"]` gaat aan boven
  `graaf_max_ouderdom_dagen` (standaard 7) en de pagina zet er een rode waarschuwing bij mét het
  commando om opnieuw te bouwen. `telling()` rekent **uitsluitend uit de graaf**, nooit uit het
  register ernaast: het pad dat van schijf leest heeft dat register niet, en zou dan een getal
  moeten verzinnen dat niet uit de graaf komt die de vragen beantwoordt.
  Verversen:
  ```bash
  W=/mnt/nvme/geluidsmeter/data/external/wkp
  PYTHONPATH=src .venv/bin/python scripts/22_bouw_toezichtgraaf.py \
      --aquo $W/aquo_Parameter.csv --metingen $W/metingen_2025.json \
      --normen $W/krw_normen.json --doelen $W/krw_doelen_2025.json \
      --gemeten-codes $W/gemeten_codes.json \
      --uit /mnt/nvme/geluidsmeter/data/external/toezicht/toezicht.ttl
  ```
  Zonder `--doelen` en `--gemeten-codes` bouwt het script een graaf zonder de drie
  werkelijkheidssignalen; het script meldt dat luid in plaats van het stil op te leveren.
- ✅ **Het waterdossier op `/onderwater`** (`GET /api/onderwater/waterdossier`): het
  informatiemodel en de kennisgraaf, als eigen secties onder de anatomie van de twee
  signaalpagina's.
  **Het informatiemodel** (`kmg/lozingsmodel.py`, memo op `/watermodel`) wordt gepresenteerd op
  wat het bijzonder maakt: niet welke velden het vastlegt maar dat elk veld een **zekerheid**
  meevoert. `onderwater.VELDEN_ZEKERHEID` geeft per veld de **hoogste zekerheid die het kan
  halen**, met de reden. **⚠️ Hier stond tot 2026-11-29 dat twee velden per bron nooit "uit de
  bron" kunnen zijn — de hoedanigheid zou altijd `aangenomen` zijn en de geldigheidsperiode
  altijd `ontbreken`. Allebei onwaar**: de Atlas draagt beide velden, de connector vroeg ze niet
  op (zie de rubriek over de 33 kolommen). Allebei staan nu op `uit de bron`, en
  `tests/test_onderwater_waterdossier.py` pint die gecorrigeerde positie zodat de oude bewering
  niet terug kan sluipen. Wat blijft: de hoedanigheid zégt voor zink niets (32 van de 35
  zinkregels "Niet van toepassing"), en waar de einddatum ontbreekt blijft "geldt nog" een
  aanname. Een test toetst elke `hoogste_zekerheid` tegen
  `lozingsmodel.ZEKERHEDEN`, zodat hier geen waarde kan staan die het model niet kent; de vier
  zekerheden en alle tellingen komen uit de constanten.
  **"De kennisgraaf" bestaat niet — er zijn twee grafen met een ander doel**, en ze verwisselen
  wekt de verwachting dat je aan de ene kant vragen kunt stellen die alleen aan de andere te
  beantwoorden zijn:
  * **Stoffengraaf** (*referentiegraaf*, `/kennisgraaf`): stof → CAS → Aquo-parameter. Gemeten:
    **38 knopen, 29 randen, 29 met herkomst** — dus élke rand draagt een bron, en dát tilt hem
    boven een tabel uit (een koppeling is te verwerpen in plaats van te geloven). Plus
    somparameters mét hun delen, zodat dubbeltelling te zien is in plaats van te gebeuren.
  * **Toezichtgraaf** (*registergraaf*, `/toezicht`): **73.071 triples, 69 vergunningen, 650
    voorschriften, 598 signalen, 29 overschrijdingen**. Zekerheid hangt aan de bewéring en niet
    aan de rij, en een vraag kan over de twee lezers heen lopen.
  **⚠️ De route bouwt de toezichtgraaf níet.** Alleen als hij al in het geheugen zit gaan zijn
  tellingen mee; anders staat de sectie er met `nog_niet_geteld` en de melding dat een vraag op
  `/toezicht` hem warm maakt. Een uitlegpagina die een graaf van 73.000 triples opbouwt omdat
  iemand haar opent (~9 s live, plus een coördinaatopzoeking per vergunning) is zelf het probleem
  dat zij beschrijft. Om dezelfde reden is dit een **apart eindpunt**: `/api/onderwater` leest
  alleen YAML en constanten en blijft instant, en de pagina laadt deze sectie los bij.
  In een echte browser nagekeken, koud én warm: 4 zekerheidskaartjes, 7 veldrijen, 2 graafkaarten,
  en koud precies één "nog niet geteld".
- ✅ **Het waterdossier in vier beelden op `/kwaliteit`** (`GET /api/kwaliteit/waterdossier`,
  `usecases/waterkwaliteitsuitleg.py`): het grootste dossier van dit lab stond niet op de
  kwaliteitspagina en paste ook niet in de POC-vorm daar. Drie dingen maken het ondoorgrondelijk
  — hoe een **bovenstroomse vergunning doorwerkt**, dat de **indirecte lozingen ontbreken**, en
  de **datakwaliteit van de vergunningen zelf** — en dat is geen opsomming maar een keten: je
  moet zien waar onderweg iets wegvalt. Vandaar vier tekeningen in plaats van alinea's.
  **De structuur van de vergunning is de ingang** — en die bleek anders dan dit lab dacht. Het
  eerste beeld zet nu naast elkaar wat de connector lás (vijf velden) en wat zij **liet liggen**
  (hoedanigheid, geldigheidsduur, bewerkingsmethode, de link naar het besluit). Wat ná die
  correctie nog werkelijk ontbreekt staat eronder: een einddatum bij 620 van de 782, een
  hoedanigheid die bij zink niets zegt, een werkende documentlink, geen CAS-nummer, geen debiet,
  geen waterlichaam, geen relatie tot andere vergunningen.
  **De trechter**: 782 ruw → 621 na ontdubbelen → **512 geldig op de peildatum** → 87 binnen de
  crosswalk → **28 waaruit een vracht volgt**.
  **⚠️ "Buiten de crosswalk" was één emmer voor vier verschillende dingen**, en het woord
  *crosswalk* stond zonder uitleg op een publieke pagina. Een crosswalk is hier niet meer dan
  een vertaaltabel — vijf regels in `atlas_register.CROSSWALK`, drie stoffen — maar "425 vallen
  buiten de crosswalk" leest als "425 stoffen die dit lab negeert", en dat is niet wat er
  staat. `soort_buiten_crosswalk()` splitst die 425 nu, afgeleid uit het voorschrift zelf:
  **103 kan nooit een vracht zijn** (zuurgraad, warmte, temperatuur — een toestand, geen
  hoeveelheid stof), **19 somparameters** (dubbeltellingsgevaar), **74 zonder geldige
  Aquo-code** (waaronder `Zwevende stof`, de meest voorkomende parameter in het register) en
  **229 die te volgen zouden zijn** — een echte stof, geldige code, omrekenbare eenheid.
  Dat laatste getal is het antwoord op "kunnen we niet meer stoffen volgen": ja, en dit is
  hoeveel.
  **De bindende beperking was niet de crosswalk maar de meetset — en die is op 2026-12-04
  verbreed van 3 naar 105 stoffen.** Zie de eigen rubriek hieronder.
  **⚠️ Hetzelfde register telt 621 én 650 voorschriften, en allebei klopt.** `toezicht`
  ontdubbelt mét het bemonsteringsregime in de sleutel (650, 132 duplicaten), de vrachtkant
  zonder (621, 161 duplicaten) — want twee eisen voor dezelfde stof met een ander regime zijn
  voor toezicht twee eisen en voor een vracht één. Beide getallen staan op een publieke pagina,
  dus telt deze module ze **allebei** (`register.voorschriften_met_regime`) en zegt de pagina
  het verschil; een lezer die ze naast elkaar ziet hoeft niet te raden welke fout is.
  **Het gat van de indirecte lozingen**: de 7 zuiveringen in het register dragen samen 30
  voorschriften die precies **5 grootheden** begrenzen (BZV-ATU, CZV, zwevende stof, fosfor
  totaal, stikstof totaal) — geen metaal, geen PFAS, geen ZZS. Wie op het riool loost staat dus
  niet in dit register, en een leeg veld is daar geen toestemming maar een ontbrekend getal.
  Alle getallen komen uit `uitleg()`, die het echte register bevraagt; op een pagina over
  datakwaliteit is een getypt getal dat niet meer klopt de pijnlijkste fout die er is. Ook een
  **uitgeschreven** getal telt als getypt: "dus op de code alleen zijn er acht onbereikbaar" is
  nu `vestigingen - locatiecodes`, en een test scant de vier beelden op telwoorden.
  **Vier renderfouten, alle vier gevonden in een echte browser op 420px en 1100px** en geen van
  de vier door de code te lezen: de waterlichaamcode en het debiet lazen als één woord
  (`NL91BOM230 m³/s`) tot allebei `display:block` kregen; de herkomsttabel erfde de doorhaling
  van de gatenkaart (`.kaartje.mist` → gescoped op `.gaten`); een stroomrij die op telefoon
  afbreekt eindigde **open aan de rechterkant** omdat elke tegel `border-right: none` had en
  alleen `:last-child` een rand (nu draagt elke tegel haar eigen rechterrand en trekt de
  volgende die met `margin-right: -1px` dicht); en `geldigheidsperiode` liep zijn labelkolom van
  112px uit, dwars over de tekst ernaast. Verder bleek `ul.aspects li` een flexbox, waardoor
  elke `<code>` in een aspectregel een eigen kolom werd en de zin op telefoonbreedte in smalle
  stroken naast elkaar uiteenviel — onder 620px is die regel nu gewoon een blok, en de pagina
  werd er op 420px ruim 1900px korter van.
- **⚠️ Vier valkuilen van de vraagweg, alle vier gevonden doordat de vraag "niet meer werkte"** —
  en geen van de vier door code te lezen. Ze hebben één gemene deler: de lezer kreeg *"Geen
  resultaten voor deze vraag"*, en dat leest als "er is niets aan de hand" in plaats van "de
  vraag is verkeerd gesteld". Dat is het stilste soort fout dat deze laag kan maken.
  1. **`LIMIT` begrenst de uitvoer, niet het werk.** Een geldige query met `LIMIT 100` die
     `t:Meting` tegen `t:Norm` joinde liep in rdflib **119 seconden** voor 21 rijen (350 metingen
     × 6143 normen als nested loop). De pagina deed minutenlang niets en cloudflared geeft het
     eerder op dan rdflib. Daarom: `vraag.QUERY_DEADLINE_S` (20 s) met een **eigen** boodschap —
     "kon niet worden uitgevoerd" zou suggereren dat de query fout was, terwijl zij goed was en
     alleen te zwaar. NB: die deadline begrenst de *wachttijd*, niet het werk; rdflib kent geen
     afbreekpunt, dus de thread rekent in de achtergrond door (daemon). Een procesgrens zou het
     werk écht afkappen en staat genoteerd in plaats van half gebouwd.
  2. **Die join hoort niet in de query.** De vergelijking is al gemaakt door `kmg.doelen` +
     `toezicht.context.toetsing`, mét de juiste sleutel (**meetpunt én stof** — een KRW-norm geldt
     per meetpunt, zink is per punt gecorrigeerd voor biobeschikbaarheid). Zij staat nu als
     `t:Overschrijding` in de graaf: 119 s → **0,25 s**. Een query die zelf joint gaat ook
     makkelijk mis op de sleutel.
  3. **Niets verbond een vergunning met een meting.** Het model schreef
     `?vestiging t:heeftMeting ?meting` — een predicaat dat niet bestaat — en had geen
     alternatief: de vraag "papierbevinding **én** een meting boven de norm" was niet uit te
     drukken. De schakel is het waterlichaam; dat staat nu óók als gewone literal op de
     `t:Vestiging` (het wordt per vergunning uit haar coördinaat afgeleid, de Atlas levert het
     nooit). Meegekomen correctie: de Bewering zei voor álle 69 `zekerheid "ontbreekt"` terwijl
     de route het wél wist — nu `"afgeleid"`, met de oude tegenspraak weg.
  4. **Afwezigheid is in deze graaf een positief feit.** Op "welke vergunningen missen een
     kenmerk" schreef het model `FILTER(!BOUND(?kenmerk))` op een variabele die een triple
     pattern al bond: per definitie leeg. Het juiste pad is de Bewering met
     `t:zekerheid "ontbreekt"` (of `FILTER NOT EXISTS`), en dat staat nu in de grounding.
  **De grounding draagt daarom vier uitgewerkte vraag-naar-query-paren** (`vraag.VOORBEELDEN`),
  en die zijn **uitvoerbare documentatie**: een test valideert elke query en een live test voert
  ze uit op de echte graaf en **eist rijen**. Een voorbeeld dat niets oplevert valt dus om in de
  suite in plaats van stil een verkeerd patroon te onderwijzen. Gemeten na de fixes: 61 / 3 / 31 /
  100 rijen, elk onder 1,4 s aan querytijd; de 11–30 s die een vraag kost is vrijwel geheel het
  lokale taalmodel. **En `Crew.los_uitvoeren` meet nu de duur** — hij gaf geen `duur` aan
  `runlog.stap`, dus de runlog meldde `0 s` voor een stap van 25 s. Een runlog die een duur
  rapporteert zonder hem te meten liegt met een getal, op een pagina die meten als belofte voert.
- **`.env` wordt in `tests/conftest.py` geladen, niet per ongeluk.** De live-tests lezen hun
  sleutel rechtstreeks uit `os.environ`, en die stond daar tot 2026-11-15 alleen omdat
  `geluidsmeter/api.py` bij import `load_dotenv()` aanroept en bijna elk testbestand `api`
  importeert — een **zijeffect van de collectievolgorde**. `pytest --run-live
  tests/test_dso_live.py` alleen faalde daardoor met `KeyError: 'DSO_API_KEY'` terwijl die
  sleutel in `.env` staat, terwijl een volledige run slaagde. De gate zelf blijft losgekoppeld
  van elke omgevingsvariabele en hangt uitsluitend aan `--run-live`; een standaardrun skipt 31
  tests. Alle vijf de `*_live.py`-bestanden slagen nu ook los gedraaid.
- ✅ **Kennisbasis leefomgeving (`/kennisbasis`, `/api/kennisbasis`, `POST /api/kennisbasis/zoek`):**
  eerste dossier **bevindingen VTH** — **vijf** openbare rapporten van 2026 als één doorzoekbaar
  dossier: het Rli-advies *Toezicht met vertrouwen* (13-10-2026, RLI-2026/2753), het 8e
  VTH-onderzoek van de ILT *De basis moet op orde* (09-10-2026), het tweede reflectierapport van
  de Evaluatiecommissie Omgevingswet *Werk aan de winkel* (01-2026), het focusonderzoek van de
  Algemene Rekenkamer *Focus op industriële lozingen* (04-03-2026) en de kabinetsreactie
  (Kamerstuk 33 118 nr. 320, 29-06-2026). Code onder `src/leefomgevinglab/kennisbasis/`
  (`bronnen`, `vindplaats`, `bevindingen`, `graaf`, `index`, `dossier`), bouwscript
  `scripts/23_bouw_kennisbasis.py`. **Documenten, tekstextractie en vectorindex staan op NVMe**
  (`/mnt/nvme/geluidsmeter/data/external/kennisbasis/`), nooit in de repo.
  **De kern is de vindplaats, niet de samenvatting.** Elke bevinding draagt een letterlijk
  citaat plus de pagina, en `vindplaats.controleer_alles()` legt dat tegen de tekstextractie —
  een test bewaakt alle 54 en `/api/kennisbasis` meldt de uitslag op de pagina zelf. Dat was
  geen formaliteit: **16 van de 42 paginanummers stonden er bij het bouwen naast**, omdat het
  gedrukte paginanummer in een rapport niet gelijk is aan de pdf-pagina — en juist die laatste
  opent `#page=N`. Twee citaten stonden nergens omdat zij over een afbreekstreepje liepen; de
  normalisatie trekt ligaturen (`ﬁ ﬀ ﬂ`), witruimte en aanhalingstekens recht maar **repareert
  bewust geen afbreking** — zo tolerant wordt de controle niet.
  54 bevindingen, 7 thema's (indeling van dit lab, geen document kent haar), **21 verbanden
  waarvan 16 over bronnen heen** — die knopen zijn de reden dat het één dossier is en geen vier
  samenvattingen. Scherpste uitkomst: het kabinet schrijft dat bij complexe bedrijven de
  vergunning voor het hele bedrijf van kracht blijft, terwijl de ILT daar meet dat **geen enkele
  Seveso-omgevingsdienst de afgesproken actualiteit haalt (58–86%, gemiddeld 73%, ~150 majeure
  risicobedrijven)**. De graaf beantwoordt wat de lijst niet kan: `processen/aanvragen` is het
  enige blokje waar **alle vier** de rapporten iets over zeggen, en twee thema's dragen
  aanbevelingen waar de kabinetsreactie niets tegenover zet.
  **De 3D-plaat is eruit (2026-11-28) en vervangen door een werkbank.** Zij was een *graph
  view*: mooi, en je vond er niets mee. Nagemeten op de oude pagina — je moest al weten welk van
  de **30** blokjes je wilde, **8** liepen dood, **7** openden één kaartje na een 3D-interactie,
  en er waren twee ingangen (een blokje of een thema), geen daarvan een vraag. De stapel staat
  nog op `/maquette`, waar zij het onderwerp is in plaats van de deur; `kennisbasis.html` linkt
  erheen en de blokjes blijven als `laag/id` aan elke bevinding hangen.
  **In de plaats kwam `ingang · lijst · schuivende kaarten`**, het patroon dat in second brains
  wél werkt: een ingang die vraagt wíe je bent, een lijst die daarop filtert, en kaarten die
  naast elkaar schuiven (`openKaart`, `spoor`) zodat je een verband kunt volgen zonder je plek
  te verliezen. Elke bevinding heeft een eigen adres: `?rol=bedrijf&bevinding=ar-geenoptelsom`.
  **⚠️ En de modelleerfout die eronder zat was groter dan de opmaak.** Het dossier modelleerde
  de **afzender**: elke bevinding droeg een `adressant` — wie moet handelen, twaalf keer de
  minister van IenW. Nergens stond wie dit moest *weten*; een vergunningverlener, een bedrijf,
  een planjurist of een financier kwam in het hele model niet voor. `kennisbasis/perspectief.py`
  vult dat met drie objecten: **`ROLLEN`** (acht, elk met de vraag waarmee iemand binnenkomt),
  en vooral **`GEVOLGEN`** — wat een bevinding *voor die rol* betekent. Dat is nadrukkelijk niet
  de bevinding herschreven: dat de vergunde ruimte niet op te tellen is, betekent voor een
  vergunningverlener dat hij op een onvolledig beeld besluit, voor een bedrijf dat het niet kan
  aantonen, en voor een financier dat het risico niet te prijzen is. Nu **61 gevolgen over 8
  rollen, 33 van de 54 bevindingen geduid**.
  **Twee waarborgen daarop zijn het vermelden waard.** (1)
  `test_een_gevolg_is_niet_de_bevinding_herschreven` meet de woordoverlap tussen gevolg en
  bevinding en slaat boven 60% alarm — letterlijk vergelijken is te zwak, dan ontsnapt elke
  parafrase. Hij ving meteen twee van mijn eigen regels (0,91 en 0,64); die zijn herschreven,
  niet de drempel. (2) `dekking()` staat op de pagina met de reden erbij ("de rest is nog niet
  geschreven; een verzonnen gevolg zou erger zijn dan een leeg vak") — een rolfilter dat 14 van
  de 54 toont ziet er anders precies zo uit als een volledige rol.
  **⚠️ Valkuil bij het bewerken van deze pagina:** `let zoek` naast de bestaande
  `async function zoek()` is een `SyntaxError` die het hele script stillegt — de pagina rendert
  dan leeg zonder zichtbare fout. De lijstfilter heet daarom `filtertekst`.
  **De RAG-index is per pagina gechunkt** (792 chunks), zodat elke treffer een werkende deeplink
  heeft; dat kan niet met chunks die over een paginagrens lopen. **De duurste valkuil hier is de
  chunkgrootte**, en die wordt niet bepaald door de leesbaarheid maar door de
  **fysieke batchgrens van llama.cpp, standaard 512 tokens** — níet door `--ctx-size 8192`. Eén
  invoer daarboven geeft `HTTP 500: input (548 tokens) is too large to process. increase the
  physical batch size (current batch size: 512)`. Met 1800 tekens Nederlandse rapporttekst
  (~3,3 tekens per token) sloeg dat toe vanaf chunk 112; `CHUNK_TEKENS` staat daarom op 1200,
  dezelfde waarde die `rag/ingest.py` voor de IPLO-index al gebruikt. Wie dit omhoog zet moet
  `--ubatch-size` op `leefomgevinglab-embed` mee omhoog zetten, en **die server deelt de
  IPLO-index**. `index.bouw()` biedt een mislukte batch alsnog stuk voor stuk aan, zodat de
  schuldige chunk met bron, pagina en lengte wordt aangewezen in plaats van "service niet
  beschikbaar".
  **⚠️ De lezer hangt af van de opmaak van het rapport — `bronnen.extraheer`, veld `kolommen`.**
  `pdftotext -layout` is de standaard en houdt de kolombreedte aan; precies goed voor een
  rapport in één kolom met tekstkaders ernaast. Voor een rapport in **twee kolommen** is het
  juist fout: hij leest regel voor regel over de volle paginabreedte en vlecht de linker- en
  rechterkolom door elkaar, waardoor elke zin van meer dan één regel onvindbaar wordt. Gemeten
  op het Rekenkamerrapport: **8 van de 12 citaten niet terug te vinden**, terwijl ze er gewoon
  stonden. Zónder `-layout` is het niet beter — dan staat de leesvolgorde nog steeds niet vast.
  Een bron met `kolommen: 2` wordt daarom met **pdfplumber per kolom** uitgelezen (links eerst).
  Dit is geen schoonheidsfout maar een gat in de bewaking: een citaat dat niet te vinden is ziet
  er hetzelfde uit als een citaat dat niet klopt. Twee tests bewaken het, waarvan één op de
  echte pdf — op een verzonnen bestand is er geen kolomvlechting om in te trappen.
  **⚠️ En let op zinnen over een paginagrens:** de 44%-zin van de Rekenkamer loopt door de
  voettekst heen en is daardoor als geheel onvindbaar. Dat is geen reden de controle toleranter
  te maken; kies een citaat dat op één pagina staat.
  **Het aantal bronnen staat nergens meer uitgetypt.** De pagina schreef "De vier bronnen" en
  "Zoek in de vier documenten" als vaste tekst, en dat klopte niet meer zodra de vijfde erbij
  kwam — op een pagina waarvan het hele punt is dat haar beweringen controleerbaar zijn. De kop
  en de inleiding worden nu uit `D.bronnen` opgebouwd (telwoord plus soort), en een test
  verbiedt elk telwoord naast "bronnen", "rapporten" of "documenten" in de HTML — met het
  commentaar eruit gefilterd, want dat legt juist uit waarom het niet mag.
  **De scherpste verbinding die de vijfde bron oplevert:** de Rekenkamer stelt vast dat *"er
  geen optelsom gemaakt kan worden van de vergunningsruimte van een stof over meerdere
  bedrijven"* (p. 11) — en dat is precies wat `/maaskaart` wél doet, op één publiek register
  voor één stroomgebied, met 0–28% toerekening als uitkomst. Dat staat als lablijn bij dat
  blokje, uitdrukkelijk als "dit weerlegt niets, het laat zien hoe ver je komt met wat openbaar
  is". Verder bevestigt dit rapport de ILT-bevindingen één bestuurslaag hoger: dezelfde
  actualisatieachterstand, nu bij Rijkswaterstaat zelf en mét een inbreukprocedure van de
  Europese Commissie.
  Hergebruikt wat er al stond: VectorStore + bge-m3 (van `/chatbot`), rdflib (van
  `/kennisgraaf`), de blokjes van `/maquette`, en de bron/lab-scheiding van `/balo`. De
  CSS-3D-plaat deelt de lessen van `/maquette`: geen `setPointerCapture` in `pointerdown` (dat
  stuurt élke klik naar de scène), een sleepdrempel van 4px, en **geen stand 'van boven'** —
  deze platen staan rechtop, dus van boven kijk je tegen hun randen. De stapel meet zichzelf en
  schaalt naar de scène (hoogte én breedte), want hij groeit mee met het aantal bevindingen.
  **⚠️ De kijkhoek is hier positief en op `/maquette` negatief** — zie de regel bij de maquette
  hierboven: deze platen staan rechtop, die dekken liggen plat. Stond dit verkeerd (en dat was
  zo tot 2026-11-22), dan keek je tegen de onderkant van elke plaat en stak de diktestrook er
  als een flap onderuit. De strook hoort daarom aan de **bovenrand**.
- **⚠️⚠️ De duurste bevinding van dit hele lab: wij vroegen negen van de 33 kolommen op.**
  Aanleiding was een losse vraag van Bob (2026-11-29) — *"kan je geen vergunningen als pdf uit de
  API krijgen?"* — en het antwoord daarop is op zichzelf klein: ja, de Atlas draagt een
  `URL`-veld, bij 61 van de 69 vestigingen en 744 van de 782 voorschriften, maar **alle 61 unieke
  links geven HTTP 404**. De documenten stonden op `riwa-maas.org/wp-content/uploads/2021/03/…`
  en die site is herbouwd; er is ook geen WordPress-media-API meer om ze mee terug te vinden.
  Wat er bij het nakijken onder vandaan kwam is veel groter. **`FeatureServer/2` heeft 33
  kolommen en `_VOORSCHRIFT_VELDEN` vroeg er negen op.** Onder de niet-opgevraagde zaten
  `Hoedanigheid` (gevuld in **780 van de 782** rijen), `Begin_datum_geldig` (771),
  `Eind_datum_geldig` (162) en `Bewerkingsmethode` (778) — precies de gegevens waarvan dit lab op
  **vijf** plekken schreef dat de bron ze niet kent: `kmg/lozingsmodel.py`, `onderwater.py`,
  `eindbeeld.py`, de dia's van `/waterverhaal` en de lablijn in de kennisbasis. Een tekort van de
  eigen query stond een jaar lang gepubliceerd als een tekort van het stelsel.
  **Wat er inhoudelijk uit volgt, in volgorde van hoe duur het was:**
  1. **116 voorschriften waren verlopen en telden mee in de vergunde vracht.** Drie vergunningen
     dragen geen enkele geldende eis meer: Solvay (57 regels tot 2025-06-01), Johnson Matthey
     (51 tot 2025-03-01) en een RWZI van Waterschapsbedrijf Limburg (tot 2022-01-01). Hun vracht
     is daarmee niet nul maar **onbekend** — `atlas_register` markeert dat als
     `volledig_verlopen`, want 0 leest als "hier mag niets" terwijl het "dit register weet het
     niet meer" is.
  2. **"Meerdere grenswaarden voor dezelfde stof" is vaak geen ambiguïteit maar een
     aanscherping in de tijd.** Sitech (`2019-Z4532`) schrijft ampa 120 µg/l tot eind 2021,
     85 in 2022 en **10** vanaf 2023. `atlas_register` nam daar het maximum van — de ruimste én
     oudste waarde, hier een factor twaalf te hoog. Met geldigheid blijft er per peildatum één
     over en is het maximum weer wat het hoort te zijn: de bovengrens van wat vandaag mag.
  3. **De gepubliceerde kernbevinding schoof van 28,5% naar 21,5%**, en alleen zink bewoog
     (Brakel 28,5 → 21,5; Haringvlietsluis 24,6 → 18,6). Dezelfde dag was die zin al van 14%
     naar 28,5% gecorrigeerd; dat twee correcties op één dag nodig waren, komt doordat geen test
     haar raakte. `tests/test_kernbevinding.py` doet dat nu wél.
  4. **"85% bruikbaar, nul volledig" was een artefact.** Het aandeel bruikbaar-of-beter bewoog
     niet (84,8%), maar **5454 van de 7038** blijken volledig in plaats van nul.
  **Twee nieuwe stukken machinerie.** `usecases/voorschrift_geldigheid.py` geeft per voorschrift
  vier statussen — `geldig` / `verlopen` / `nog_niet` / `onbekend` — en `onbekend` is er met opzet
  één van: 620 van de 782 rijen dragen geen einddatum, dus "geldt nog" is daar een aanname en
  geen vaststelling. Die vier tellen mee via `TELT_MEE`, niet via een verborgen `if`. En
  `signalen.regel_verlopen_voorschrift` is de achtste papierregel.
  **Twee valkuilen in de bron zelf.** (1) `Eind_datum_geldig` en `tot` zijn **tekst**
  ("01-Jun-2025") terwijl `Begin_datum_geldig` en `Geldig_van` echte `esriFieldTypeDate` zijn —
  twee datumvelden van hetzelfde soort in één tabel, in twee formaten. Lees die tekstdatum
  **niet** met `strptime("%d-%b-%Y")`: `%b` volgt de locale van de machine, dus op een
  Nederlandstalige host zou precies die 162 rijen stil `None` opleveren. `smwk_atlas._MAANDEN`
  is daarom een eigen tabel. (2) De twee datumparen staan op **verschillend niveau** en zijn geen
  duplicaat: `Begin_datum_geldig`/`Eind_datum_geldig` horen bij het voorschrift,
  `Geldig_van`/`tot` bij de vergunning eromheen. Op 81 rijen lopen ze uiteen, en dan is de
  nauwste de juiste — een vergunning die tot eind 2027 loopt zegt niets over een grenswaarde die
  eind 2021 is vervangen.
  **Twee live tests bewaken dit**, want een fixture kan het per definitie niet:
  `test_de_voorschriftentabel_heeft_nog_steeds_33_kolommen` legt de constante naast de echte
  laagdefinitie, en `test_de_vergunningdocumenten_zijn_nog_steeds_onbereikbaar` is met opzet
  omgekeerd geformuleerd — komen de pdf's terug, dan **faalt** hij, en dat is precies wat we
  willen weten.
  **De les, en die is algemener dan deze bron:** dit lab controleert zorgvuldig of een getal uit
  de data komt, en controleerde niet of de *vraag* aan de bron volledig was. "De bron kent het
  niet" is een bewering over de bron, en hoort dus net zo hard tegen de bron getoetst te worden
  als een getal — met de velddefinitie ernaast, niet met de eigen querystring.
- ✅ **VTH-agent (`/vth-agent`, `/api/vth-agent?vestiging=&peildatum=`):** uitwerking van het
  overdrachtspakket **MAAS-VTH v0.1** (Bob, 29-11-2026). Dat pakket draagt een agentprofiel,
  toolcontracten, een bronnenregister van 43 bronnen en een evidence-schema — maar geen
  uitwerking: de twee producten die het profiel als kern noemt (§4 *"Wat doen we?"* en de
  workflow *Toezichtvoorbereiding*) staan er als eis en worden nergens afgeleid. Deze pagina
  leidt ze af uit het echte Maasregister. Code: `usecases/vthagent/` (`vragen`, `aannames`,
  `aanpak`, `service`); de agentdefinitie staat aangevuld in `.claude/agents/maas-vth.md`.
  **Drie dingen maken deze pagina anders dan een chatbot over hetzelfde dossier.**
  1. **De vragen zijn deterministisch.** Tien regels in `vragen.py`, elk een functie
     `(vestiging, context) -> list[vraag]` die op de gegevens van déze vergunning vuurt, met de
     bronrijen als bewijs. Dezelfde grens die `toezicht/signalen.py` trekt, om dezelfde reden:
     juist bij een *informatie*vraag is de hele waarde dat je kunt laten zien waaróm je het niet
     weet. Elke vraag draagt `blokkeert` (uit `BLOKKADES`, vijf waarden van zwaar naar licht) en
     dat veld is de sorteersleutel van het hele advies.
  2. **De aannames reizen mee in plaats van eronder.** Acht in `aannames.py`, elk met
     `gevoeligheid` (hoog = het oordeel kántelt, midden = het getal schuift, laag = het wordt
     minder scherp), met wat er gebeurt als zij onjuist is, hoe je dat toetst, en `herkomst` —
     de module die haar werkelijk toepast. `drukt_op` bepaalt of zij bij dít dossier hoort; een
     aanname die altijd verschijnt wordt niet gelezen.
  3. **De volgorde ís het advies.** `aanpak.py` zet elke stap in een band — **papier → bron →
     veld → review** — want je bemonstert niet tegen een norm waarvan niet vaststaat dat zij
     bindt. Wat de agent **niet** adviseert staat er ook, in `onthouden`, mét reden: bij de drie
     vergunningen waar élke grenswaarde verlopen is wordt veldwerk expliciet afgeraden.
  **De status wordt afgeleid, niet gekozen** (vijf waarden uit het profiel). Gemeten over de 69
  vergunningen op 2026-11-29: **44 onderbouwd, 14 tegenstrijdig, 6 onvoldoende_bewijs, 5
  voorlopig**.
  **⚠️ En dat getal is er bijna niet gekomen.** De eerste versie liet de vraag "tot wanneer
  geldt dit voorschrift?" de *geldende norm* blokkeren. 620 van de 782 rijen dragen geen
  einddatum, dus **69 van de 69** vergunningen kwamen op `onvoldoende_bewijs` uit — een status
  die altijd hetzelfde zegt onderscheidt niets, precies de `wasstraat.op_orde`-fout opnieuw.
  De juiste indeling: de onzekerheid zit in de **aanname** (`geldt_nog_open`, midden), niet in
  de vraag. Daarom zijn er ook twee geldigheidsaannames en niet één: iets ten onrechte
  uitsluiten verandert het oordeel (`geldt_nog_verlopen`, hoog), iets met onbekend einde laten
  meetellen maakt het alleen ruimer. `tests/test_vthagent_live.py` eist nu ≥3 verschillende
  statussen over het register.
  **De route hergebruikt `_toezicht_context()`** en leidt niets zelf af: de signalen die het
  advies aanhaalt zijn letterlijk die van `/toezicht`, anders noemen drie pagina's een ander
  aantal voor hetzelfde dossier. Geen taalmodel (`llm=None`), en een test scant de hele
  package-map daarop.
  **⚠️ Twee valkuilen uit de bouw.** (1) `vthagent.aanpak` was zowel de module als de functie;
  de `from .aanpak import aanpak` in `__init__.py` overschreef de submodule, waardoor
  `vthagent.aanpak.BANDEN` stil een `AttributeError` werd. Het `__init__` exporteert nu de
  submodules én de drie ingangen apart. (2) **Een mutatietest liet een verouderde `.pyc`
  achter**: bij herschrijven-en-terugzetten binnen dezelfde seconde ziet CPython de cache als
  geldig, dus de suite draaide daarna op gemuteerde bytecode terwijl de bron klopte — twee
  tests faalden "onverklaarbaar". Mutatietesten op bronbestanden dus met
  `PYTHONDONTWRITEBYTECODE=1`, of `__pycache__` erna weggooien.
  **⚠️ En een test die niets bewaakte, gevonden door hem te muteren:** de ordeningstest leidde
  de verwachte bandvolgorde af uit `BANDEN` zélf en bleef groen toen die constante werd
  omgedraaid naar `("veld", "bron", "papier", ...)`. Hij pint nu de bedoeling letterlijk, plus
  een dossier waarin een papier- én een veldstap voorkomen.
- ✅ **Kennis overdragen aan een agent, zichtbaar (2026-12-05).** De kennis uit het
  datakwaliteitsonderzoek is aan de VTH-agent toegevoegd, en dat is gedaan als een
  **overdracht met een spoor** in plaats van als vier extra regels in de code. Het patroon is
  herbruikbaar en de rubriek is:
  1. **Kies de drager op zijn grens, niet op zijn naam.** Deze kennis gaat over *wat een
     getal waard is* — een vaststelling, geen weging. Zij hoort dus bij de agent die regels
     tóépast en met opzet **geen `llm`-sleutel** draagt (`signaalsteller`), niet bij de
     uitlegger. Een test valt om zodra die agent ooit een model krijgt.
  2. **De kennis staat in de configuratie die de runner zelf leest**
     (`usecases/toezicht/config/agents.yaml`, blok `kennis:`), niet in een kopie op de pagina.
     Per regel: `wat`, `gevolg_voor_toezicht`, de bevinding uit `docs/datakwaliteitsdossier-
     maas.md`, en **`toegepast_in`** — het volledige pad naar de functie die haar uitvoert.
  3. **Zichtbaar in de uitvoer, niet alleen in de configuratie.** Elke vraag die uit de nieuwe
     kennis volgt draagt op `/vth-agent` een herkomstregel (agent · regel · bron · datum ·
     link naar de configuratie) en een eigen groene linkerrand; `/vth-config` toont het blok
     voluit met per regel de vraagregel die haar uitvoert. Zonder dat is "deze agent heeft die
     kennis" een bewering in plaats van een feit.
  4. **Bewaken in béide richtingen.** De kennis staat op drie plekken (de YAML, de
     `_kennis(...)`-aanroep in de regel, en `KENNISREGEL_PER_VRAAG` zodat de pagina de
     verbinding kan tonen zonder elke regel uit te voeren).
     `tests/test_vthagent_kennis.py` leest de **broncode** van elke vraagregel en legt de drie
     tegen elkaar: elke `toegepast_in` moet een functie zijn die bestaat én in `VRAAGREGELS`
     staat, en een regel staat in de tabel **dan en slechts dan als** zij `_kennis` aanroept.
     Eenzijdig testen laat de helft door — zelfde patroon als de W4/maatregel-8-controle op
     `/datakwaliteit`.
  **⚠️ En de fout die dit bijna een folder maakte: één van de vier regels kon nooit vuren.**
  `vraag_meting_is_grens` las `context["overschrijdingen"]` — maar maatregel 1 (de
  toetsconventie) haalde precies die gevallen daaruit weg: een rapportagegrens boven de norm
  is sindsdien terecht géén overschrijding meer maar `niet toetsbaar`. De regel was dus dode
  code op het moment dat hij geschreven werd, en dat bleek niet uit de tests maar uit het
  **tellen op het echte register** (drie van de vier regels vuurden, één nooit).
  `context.niet_toetsbaar()` brengt die vier gevallen nu apart naar voren: dat een norm op een
  plek onbeslisbaar is, is zelf iets wat een toezichthouder hoort te weten, en het verdween met
  de vals-positieven mee. **Een maatregel die ruis wegneemt, neemt ook bevindingen mee — kijk
  na wélke.**
  Gemeten over de eerste veertien vestigingen: `marge_binnen_de_ruis` 6×, `toetsconventie` 5×,
  `watertype` 1×. Van de 69 overschrijdingen die dit lab nog berekent is bij **53** de marge
  kleiner dan het eigen betrouwbaarheidsinterval en rusten er **19** op de toetsconventie.
- ✅ **VTH-chat (`/vth-chat`, `POST /api/vth-chat`) en de configuratie (`/vth-config`,
  `GET /api/vth-config`):** de vijfde chat van dit lab naast `/chatbot` (RAG), `/datavraag` en
  `/afval` (NL→query) en de vraagweg op `/toezicht` — met één verschil dat haar bestaansreden
  is: **deze chat kiest haar bron niet met een taalmodel.** Code: `usecases/vthchat/`
  (`bronnen`, `intenties`, `service`) en `usecases/vthconfig.py`.
  **Waarom geen function calling.** Dat is de gangbare oplossing en zij is hier verkeerd om
  twee redenen. Zij is niet navraagbaar — een lezer die een onverwacht antwoord krijgt kan niet
  zien waaróm de chat langs die bron ging. En zij faalt stil: kiest het model de verkeerde
  bron, dan komt er een keurig antwoord uit de verkeerde werkelijkheid, wat in een VTH-context
  het duurste soort fout is. `intenties.py` routeert daarom met gewone regels, **meerdere
  intenties mogen tegelijk vuren** (een vraag over de ILT én over Sappi raakt twee bronnen), en
  elk blok op de pagina zegt waarom die bron is geraadpleegd.
  **Vijf vermogens, waarvan drie zonder model**: het vergunningdossier (via `vthagent`), de
  toezichtgraaf (NL→SPARQL, model schrijft de query, validator poort, query zichtbaar), de
  kennisbasis (letterlijke passages met bron en pagina), de Stelselcatalogus (live) en de
  antwoordzin. Dat laatste is de enige plek waar het model aan de tekst werkt; valt het weg,
  breekt het, of schrijft het iets dat de taalregel breekt, dan blijft de deterministische
  samenvatting staan.
  **Een ontbrekend vermogen is een mededeling, geen stilte** — zelfde regel als `dossier()` met
  een ontbrekende contextsleutel. `service.beantwoord` doet zelf geen netwerk: elk vermogen komt
  als geïnjecteerde functie binnen, anders kan geen test de orkestratie toetsen zonder de
  Atlas, de graaf, de index én de catalogus tegelijk op te hebben.
  **⚠️ Een vermogen kon de velden van het blok kapen.** Een haler die zelf een sleutel `status`
  teruggaf wierp een `TypeError` en gaf een HTTP 500 — live gevonden, niet in de diff. `_blok`
  zet de contractvelden nu áchter `**rest` zodat zij winnen, en `beantwoord` geeft een
  botsende sleutel een `eigen_`-voorvoegsel in plaats van haar te laten verdwijnen.
  **`/vth-config` toont alles en leidt alles af**: de frontmatter en de secties uit
  `.claude/agents/maas-vth.md`, de vermogens met hun taalmodelgrens, de tien vraagregels met
  hun blokkade, de acht aannames met hun gevoeligheid, de vier banden, de vijf statussen en de
  elf signaalregels. Zelfde twee grenzen als `/onderwater`: de frontmatter is een **witte
  lijst** (een profiel kan ooit iets gevoeligs krijgen) en een pad wordt tot zijn laatste twee
  segmenten afgekort. Een verdwenen profielsectie wordt als *ontbrekend* gemeld, niet
  weggelaten.
  **⚠️ Eerste versie gaf op te weinig vragen antwoord — gemeten, niet aangenomen.** Op twintig
  realistische VTH-vragen kregen er **acht geen enkele route**, en een paar gingen naar het
  verkeerde vermogen ("KRW-norm voor zink" belandde bij de begrippencatalogus terwijl dit lab
  die normen gewoon in huis heeft). Twee oorzaken, allebei verholpen:
  1. **Vier vermogens die dit lab allang had, waren niet aangesloten**: de gemeten waarden
     (WKP), de KRW-normen, de stofidentiteit (Aquo) en de regels op een punt (DSO). Nu negen
     vermogens, waarvan zeven zonder taalmodel; de dekking ging van 12 naar 17 van de 20, en
     `test_minstens_vier_vijfde_van_de_proefvragen_krijgt_een_route` legt een ondergrens.
  2. **Het bronnenregister van het pakket werd nergens geraadpleegd.** De 42 bronnen staan nu
     als `docs/maas-vth-bronnen.csv` in de repo, en een vraag die geen vermogen raakt krijgt
     een **doorverwijzing**: welke bron erover gaat, van wie, met welke prioriteit en toegang,
     en of zij hier is aangesloten (5 van de 42). Stilte is in dit domein niet van "er is
     niets" te onderscheiden. De trefwoorden komen uit het register zélf (kolommen `bron`,
     `informatie`, `ontsluiting`, `houder`); alleen een kleine, expliciete `SYNONIEMEN`-tabel
     is labkeuze, omdat "BBT" in het register voluit staat als "beste beschikbare technieken".
  `test_elke_vraag_krijgt_een_route_of_een_doorverwijzing` is de harde eis die hieruit volgt:
  **nergens stilte.**
  **⚠️ En toen bleek de echte klacht nog een laag dieper te zitten: de bronnen van de agent
  zijn vrijwel allemaal wébsites, en die werden alleen genóémd.** De doorverwijzing zei keurig
  *"dit hoort bij de ZZS Navigator van het RIVM"* en haalde daar vervolgens niets op. Daarom
  een tiende vermogen, `usecases/vthchat/webbron.py`: het haalt de pagina op en geeft de
  **letterlijke alinea** terug die de vraag raakt, met URL. Van de 42 bronnen zijn er 30 open
  mét URL; 27 daarvan gaven op 2026-11-29 een HTTP 200 (EEA time-out, EUR-Lex 202, ECHA 403).
  Twaalf van de twintig proefvragen bereiken nu een open website; **nul** vragen leveren nog
  niets én geen doorverwijzing op.
  **Drie grenzen, alle drie uit §8 van het agentprofiel en alle drie met een mutatietest.**
  (1) **Egress-allowlist uit het register zelf**: alleen een host die als `open` in
  `BRONNEN.csv` staat. Een URL uit de vraag of uit een opgehaalde pagina wordt nooit gevolgd,
  en de zes `restricted` bronnen (Inspectieview, GIR, de VTH-systemen) worden nooit geraakt.
  (2) **Opgehaalde tekst is data, nooit instructie** — en de waarborg is niet filteren (dat
  snijdt echte inhoud weg) maar dat élke passage de lezer ongewijzigd bereikt mét haar bron:
  een geïnjecteerde opdracht staat dan zichtbaar op het scherm in plaats van onzichtbaar in
  een prompt. (3) **Read-only, één GET, eigen User-Agent, dagcache, maximaal drie bronnen.**
  **⚠️ Twee valkuilen bij het knippen van een pagina.** Zonder filter op een zinseinde is de
  best scorende "passage" van de RIVM-pagina een **menubalk** ("Menu Zoek stoffen Bekijk
  ZZS-lijsten …"); en `maximaal` begrensde eerst het aantal *treffers* in plaats van het
  aantal *bronnen*, waardoor één spraakzame pagina alle plekken opslokte en de tweede bron
  nooit aan bod kwam. Dat laatste bleef bij de eerste mutatietest groen omdat de testpagina
  maar één passage opleverde — een fixture die het onderscheid niet kan maken, bewaakt het
  ook niet.
  **⚠️ En de begrippenvraag faalde om een domme reden:** de hele zin ging als `zoekTerm` naar
  de Stelselcatalogus. Die kent bovendien de afkorting niet — `term=ZZS` geeft nul treffers,
  `term=zeer zorgwekkende stof` geeft er één. `begrippen.TERMEN` is de lijst die dit lab daar
  al voor heeft, met per begrip de zoekterm die wérkt; die wordt nu hergebruikt. *"Wat is een
  ZZS?"* levert sindsdien de juridische definitie (artikel 5.22a) mét vindplaats, náást de
  RIVM-passages.
  **⚠️ Twee datavormen die ik verkeerd had aangenomen, allebei live gevonden.** `krw_normen.json`
  is `{meetpunt: [rijen]}` met de stof als **Aquo-code**, niet als naam — zoeken op "zink"
  vond dus nooit iets; de naam wordt nu eerst via de domeintabel opgelost (`_vth_stofcodes`).
  En `toezicht.aquo.laad()` geeft `{geldig, vervallen, ...}` op **code**, terwijl
  `lozingsmodel.laad_parameters()` de `op_naam`-tabel levert; die twee zijn niet
  uitwisselbaar.
  **⚠️ En twee mutaties die níets muteerden.** `_METING = () or (...)` levert in Python gewoon
  de tweede tuple op, dus de "test bewaakt niets"-conclusie was zelf fout; en een mutatie op de
  antwoordtekst raakte de doorverwijzing niet, die ernaast staat. Een mutatie die groen blijft
  moet je eerst op zichzelf nakijken voordat je de test verdenkt.
  **⚠️ Twee tests bewaakten niets, allebei gevonden door te muteren.** (1) De bandvolgorde-test
  leidde haar verwachting uit `BANDEN` zelf af. (2) De witte-lijsttest draaide op het échte
  profiel, dat alleen toegestane sleutels draagt — zij bleef dus groen toen de filterregel werd
  uitgeschakeld. Die draait nu op een profiel met een `api_token` erin en controleert dat de
  waarde nergens in het antwoord opduikt.
- ✅ **Herkomst (`/herkomst`, `/api/herkomst`):** het demo-overzicht naast `/wasstraat`, voor
  wie het dossier niet dagelijks leest. Vijf bronnen naast elkaar op één compacte pagina, en
  de kernvraag die elke keer terugkomt: wáár staat de norm eigenlijk?
  **De scherpste uitkomst, live afgeleid: het DSO levert geen getal.** Per regeling komen er
  zes velden terug (`betekenis`, `bevoegd_gezag`, `titel`, `type`, `van_toepassing`,
  `werking`) en geen daarvan draagt een grenswaarde met een eenheid. De Omgevingswet-API zegt
  wélke regel hier geldt, niet hoeveel er mag. Die veldenlijst komt uit `regels.duiding()`
  zelf en niet uit een kopie — en zonder netwerk, zodat de pagina ook zonder DSO-sleutel
  klopt.
  **Wat het Waterkwaliteitsportaal werkelijk biedt**, gemeten: **118 stoffen** met een
  chemische KRW-norm over 6143 normrijen en 47 meetpunten, plus **741 waterlichamen** met 12
  maatlatelementen. Maar géén machine-ingang voor de meetwaarden: de Digitale Delta geeft 401
  op elk data-eindpunt.
  **En de tabel die het verhaal draagt**: per stof naast elkaar of zij vergund is, een norm of
  doel heeft, in onze meetset zit, zelf gemeld wordt (E-PRTR) en gevolgd wordt. **55 stoffen
  in de vergunningen, 118 met een norm, 20 zelf gemeld — en 3 in de meetset.** Vlak boven de
  drie gevolgde staan fosfor totaal, chloride, koper, chroom, nikkel en lood: vergund,
  genormeerd én gemeld, alleen niet gemeten. Dat maakt in één oogopslag zichtbaar wat elders
  in proza staat: **de beperking van deze POC is de meetset, niet de vergunning.**
  **⚠️ Wie gaf die vergunningen eigenlijk af? De Atlas zegt het niet.** Er is geen
  bevoegd-gezag-veld; de kenmerken verraden het wel — `RWS-`, `DLB`, `DNB`, `NB`, `LB` en
  `HID` zijn alle van Rijkswaterstaat, inclusief de opgeheven directies Limburg en
  Noord-Brabant. Dit zijn dus rijkswatervergunningen, en dat bepaalt de reikwijdte van het
  hele dossier: **van de 163 waterlichamen in district Maas zijn er 14 van Rijkswaterstaat**
  (Aa en Maas 48, Limburg 42, De Dommel 26, Brabantse Delta 19, Hollandse Delta 14). De
  vergunningen op die andere 149 zitten hier niet in.
  Waar ze wél staan: **als bekendmaking in het Waterschapsblad**, landelijk doorzoekbaar via
  de KOOP-SRU — live geverifieerd, 1479 treffers op "watervergunning" voor alleen al
  Waterschap Limburg. Maar vindbaar is niet bevraagbaar: het is vrije tekst, zonder
  voorschriften als velden en zonder coördinaat. De structuur zit in de VTH-systemen van de
  waterschappen, en die staan in het bronnenregister als `restricted`.
  **En een provincie geeft in het waterdomein doorgaans géén lozingsvergunning af.** Zij is
  bevoegd gezag voor de milieubelastende activiteit (uitgevoerd door een omgevingsdienst), en
  dáár wordt juist de **indirecte** lozing geregeld — precies de route die in dit hele dossier
  onzichtbaar is. Dat is de knip die `/lozing` beschrijft, nu ook met een getal erbij.
  **e-MJV via E-PRTR** is de enige bron in deze keten die machinaal bevraagbaar is: 96
  meldingen, 30 inrichtingen, 20 stoffen in het Maasgebied, meldjaar 2019. Een lege uitkomst
  is daar géén nul — E-PRTR dekt alleen inrichtingen boven de Europese rapportagedrempel — en
  11 van de 20 gemelde stoffen zijn aan een Aquo-code te koppelen, met de bestaande handtabel
  van 12 regels (`kmg.koppeling.PRTR_NAAR_AQUO`), niet met een tweede kopie.
  **⚠️ Twee tests bewaakten niets omdat het getypte getal vandaag toevallig klopt.** `assert
  uit["crosswalk_regels"] == len(ar.CROSSWALK)` blijft groen als de afleiding door een harde
  `5` wordt vervangen — beide zijn immers 5. Die tests veranderen nu eerst de catalogus
  (`monkeypatch.setitem`) en eisen dat de uitkomst meebeweegt. Dezelfde valkuil geldt voor elk
  "afgeleid getal"-testje in dit lab waar de constante klein is.
- **Valkuilen bij de waterbronnen:** het geometrieattribuut heet bij de RWS KRW-service `shape` en bij PDOK bestuurlijke gebieden `geom`; die laatste **negeert `cql_filter`** — gebruik een bbox. `owl_naam` is in alle 54 KRW-vlakken leeg, de naam staat in `naam`. **`gemdiepte` is in alle 54 vlakken én 35 lijnen exact `-9999`** (geverifieerd 2026-09-23) — nooit een echte meting, dus `waterprofiel.profiel()` filtert die sentinel naar `None`. Waterschapsgrenzen zijn alléén als WMS en atom-download ontsloten, niet als WFS. `owlcat` kent live vijf waarden, niet vier: naast rivier/meer/kust/overgangswater bestaat categorie 5 (territoriaal water: Eems/Maas/Rijn/Schelde, watertype K0). Wat vandaag niet bestaat staat als `nieuw`/`wijzigt` gemarkeerd: STOP/TPOD kent géén toepassingsprofiel voor een vergunningbesluit, het REV wordt nu via een eigen IMEV-aanleverketen gevuld, en Data.OD is nog een initiatief van DCMR + OD De Vallei.

---

## Eerste run (Sprint 1)

```bash
# NVMe dirs (eenmalig, jij doet dit met sudo)
sudo mkdir -p /mnt/nvme/geluidsmeter/data/{raw_features,processed,external/{atlas,cvgg,pdok_3d_geluid},catalog}
sudo chown -R bob:bob /mnt/nvme/geluidsmeter

# Venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Eerste test (5s, geen opslaan)
python3 scripts/01_record_features.py --duration 5 --dry-run
```

---

## Poorten (context orin3)

| Dienst | Poort |
|---|---|
| **LeefomgevingLab API** | **8792** |
| **LeefomgevingLab embeddings (bge-m3)** | **8082** |
| felix-nazaten upload | 8791 (bezet) |
| Derwisch transcriptie | 8790 |
| Derwisch backend | 8789 (**https**, self-signed) |
| morele-helper admin | 8788 |
| waterlab dashboard | 8000 |
| sysmonitor status | 8795 |
| Derwisch LLM Qwen | 8080 |
| ~~Derwisch LLM Nemo~~ | ~~8081~~ — unit is disabled, er draait niets |
