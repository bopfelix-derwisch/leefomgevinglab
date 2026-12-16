"""FastAPI service op poort 8792."""
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv

# Laad .env (o.a. DSO_API_KEY) bij import — werkt voor systemd
# (WorkingDirectory=repo-root) en handmatige uvicorn-runs vanaf de repo-root.
load_dotenv()

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import geopandas as gpd
from shapely.geometry import Point as ShapelyPoint
from .config import load_config, load_private_location
from .aggregate import _round_location
from .source_match import get_rivm_lden
from leefomgevinglab.connectors.base import ConnectorError
from leefomgevinglab.connectors.rev import RevConnector
from leefomgevinglab.usecases.rev_viewer import service as rev_service
import os
import time
from leefomgevinglab.connectors.dso import DsoConnector
from leefomgevinglab.connectors.dso_zoek import ZoekConnector
from leefomgevinglab.usecases.vergunningen import service as vergunningen_service
from leefomgevinglab.usecases.vergunningen import resolver as vergunningen_resolver
from leefomgevinglab.usecases.vergunningen import omgevingsplan as omgevingsplan_mod
from leefomgevinglab.usecases.vergunningen import externe_veiligheid as externe_veiligheid_mod
from leefomgevinglab.connectors.externe_veiligheid import ExterneVeiligheidConnector
from leefomgevinglab.usecases import wfs_kwaliteit as wfs_kwaliteit_mod
from leefomgevinglab.usecases import vth_bronnen as vth_bronnen_mod
from leefomgevinglab.usecases import dvth as dvth_mod
from leefomgevinglab.usecases.dvth_keten import motor as dvth_keten_motor
from leefomgevinglab.usecases import lozing as lozing_mod
from leefomgevinglab.usecases import balo as balo_mod
from leefomgevinglab.usecases.gebruiksruimte import regels as gebruiksruimte_regels
from leefomgevinglab.usecases.gebruiksruimte import service as gebruiksruimte_service
from leefomgevinglab.usecases.evruimte import service as evruimte_service
from leefomgevinglab.usecases.lozing_keten import motor as lozing_keten_motor
from leefomgevinglab.connectors.ozon import OzonConnector
from leefomgevinglab.connectors.stelselcatalogus import StelselcatalogusConnector
from leefomgevinglab.usecases import begrippen as begrippen_mod
from leefomgevinglab.usecases import datakwaliteitsvragen as dkv_mod
from leefomgevinglab.usecases import herkomst as herkomst_mod
from leefomgevinglab.usecases import onderwater as onderwater_mod
from leefomgevinglab.usecases import vthagent as vthagent_mod
from leefomgevinglab.usecases import vthchat as vthchat_mod
from leefomgevinglab.usecases import vthconfig as vthconfig_mod
from leefomgevinglab.usecases import maquette as maquette_mod
from leefomgevinglab.usecases import eindbeeld_stelsel as eindbeeld_stelsel_mod
from leefomgevinglab.usecases import water_hub as water_hub_mod
from leefomgevinglab.usecases import waterpresentatie as waterpresentatie_mod
from leefomgevinglab.usecases import stoffengraaf as stoffengraaf_mod
from leefomgevinglab.usecases import eindbeeld as eindbeeld_mod
from leefomgevinglab.usecases import maaskaart as maaskaart_mod
from leefomgevinglab.usecases import modellen as modellen_mod
from leefomgevinglab.usecases import rmba as rmba_mod
from leefomgevinglab.usecases import digiv as digiv_mod
from leefomgevinglab.usecases import imgeluid as imgeluid_mod
from leefomgevinglab.usecases import waterkwaliteitsuitleg as waterkwaliteit_mod
from leefomgevinglab.usecases.kmg import service as kmg_service
from leefomgevinglab.usecases.kmg import doelen as kmg_doelen
from leefomgevinglab.usecases.kmg import lozingsmodel as kmg_lozingsmodel
from leefomgevinglab.usecases.kmg import metingen as kmg_metingen
from leefomgevinglab.usecases.kmg import stroomgebied as kmg_stroomgebied
from leefomgevinglab.usecases.kmg import toerekening as kmg_toerekening
from leefomgevinglab.usecases.toezicht import aquo as toezicht_aquo
from leefomgevinglab.usecases.toezicht import pijplijn as toezicht_pijplijn
from leefomgevinglab.usecases.toezicht import runlog as toezicht_runlog
from leefomgevinglab.usecases.toezicht import runner as toezicht_runner
from leefomgevinglab.usecases.toezicht import register as toezicht_register
from leefomgevinglab.usecases.toezicht import graaf as toezicht_graaf
from leefomgevinglab.usecases.toezicht import context as toezicht_context
from leefomgevinglab.usecases.toezicht import weergave as toezicht_weergave
from leefomgevinglab.usecases.toezicht import vraag as toezicht_vraag
from leefomgevinglab.usecases.toezicht import graafbouw as toezicht_graafbouw
from leefomgevinglab.usecases.wasstraat import dossier as wasstraat_dossier_mod
from leefomgevinglab.kennisbasis import dossier as kennisbasis_dossier
from leefomgevinglab.usecases import structuur as structuur_mod
from leefomgevinglab.usecases import stelselmaquette as stelselmaquette_mod
from leefomgevinglab.usecases import vraagaanzicht as vraagaanzicht_mod
from leefomgevinglab.usecases.satelliet import waarnemingen as satelliet_waarnemingen
from leefomgevinglab.kennisbasis import index as kennisbasis_index
import re
from functools import lru_cache, partial
from leefomgevinglab.rag.embed import embed_texts
from leefomgevinglab.rag.store import VectorStore
from leefomgevinglab.usecases.vergunningen import chatbot
from leefomgevinglab.semantiek import graph as semantiek_graph
from leefomgevinglab.ld import store as ld_store
from leefomgevinglab.usecases.datavraag import grounding as dv_grounding
from leefomgevinglab.usecases.datavraag import service as dv_service
from leefomgevinglab.usecases.afval import service as afval_service
from leefomgevinglab.usecases.afval import duiding as afval_duiding
from leefomgevinglab.usecases.afval import chat as afval_chat
from leefomgevinglab.afvaldb import store as afvaldb_store


class MobileSubmission(BaseModel):
    dba: float | None = None
    lat: float
    lon: float
    naam: str = "Mobiele meting"


def _location_entry(
    config: dict,
    pub_lat: float,
    pub_lon: float,
    rms_dba: float | None,
    rivm_lden: float | None,
) -> dict:
    norm_lden = 48
    norm_status = None
    if rms_dba is not None:
        norm_status = "binnen_norm" if rms_dba <= norm_lden else "boven_norm"
    loc_cfg = config.get("location", {})
    return {
        "id": loc_cfg.get("public_id", "meetlocatie"),
        "naam": loc_cfg.get("public_name", "Meetlocatie"),
        "lat": pub_lat,
        "lon": pub_lon,
        "precision_m": loc_cfg.get("public_location_precision_m", 100),
        "lden_gemeten": rms_dba,
        "rivm_lden": rivm_lden,
        "norm_lden": norm_lden,
        "norm_status": norm_status,
        "laatste_meting": datetime.now(timezone.utc).isoformat() if rms_dba is not None else None,
        "kwaliteit": config.get("project", {}).get("quality_label", "prototype_indicatief_niet_juridisch"),
        "source": "jetson",
    }


app = FastAPI(title="LeefomgevingLab API", version="0.1.0")
_static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")
_config: dict = {}


@app.middleware("http")
async def _hoofdbalk(request, call_next):
    """Zet de hoofdindeling (Home · Eenheid van taal · thema's · Kennisbasis) bovenaan elke HTML-pagina.

    De indeling staat op één plek, in `structuur.py`; de pagina's houden hun eigen nav als
    lokale navigatie. Alleen GET, alleen HTML, en niet onder /api of /static.
    """
    response = await call_next(request)
    pad = request.url.path
    if (request.method != "GET" or pad.startswith(("/api/", "/static/"))
            or not response.headers.get("content-type", "").startswith("text/html")
            or response.status_code != 200):
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
    from starlette.responses import Response as _Response
    return _Response(structuur_mod.met_hoofdbalk(body, pad), status_code=response.status_code,
                     headers=headers)


@app.on_event("startup")
def startup():
    global _config
    _config = load_config()


def _latest_feature() -> dict | None:
    raw_dir = Path(_config["outputs"]["raw_features_dir"])
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    fp = raw_dir / f"sound_features_{today}.jsonl"
    if not fp.exists():
        return None
    last_line = None
    with open(fp) as f:
        for line in f:
            last_line = line.strip()
    return json.loads(last_line) if last_line else None


def _mobile_location_entries(rivm_gdf=None) -> list[dict]:
    fp_str = _config.get("mobile", {}).get("measurements_file", "")
    if not fp_str:
        return []
    fp = Path(fp_str)
    if not fp.exists():
        return []
    norm_lden = 48
    entries = []
    with open(fp) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            try:
                dba = rec.get("dba")
                norm_status = None
                if dba is not None:
                    norm_status = "binnen_norm" if dba <= norm_lden else "boven_norm"
                rivm_lden = None
                if rivm_gdf is not None:
                    rivm_lden = get_rivm_lden(ShapelyPoint(rec["lon"], rec["lat"]), rivm_gdf)
                entries.append({
                    "id": rec["id"],
                    "naam": rec.get("naam", "Mobiele meting"),
                    "lat": rec["lat"],
                    "lon": rec["lon"],
                    "precision_m": 20,
                    "lden_gemeten": dba,
                    "rivm_lden": rivm_lden,
                    "norm_lden": norm_lden,
                    "norm_status": norm_status,
                    "laatste_meting": rec["ts"],
                    "kwaliteit": rec.get("kwaliteit", "prototype_indicatief_niet_juridisch"),
                    "source": "mobile",
                })
            except KeyError:
                continue
    return entries


@app.get("/", response_class=HTMLResponse)
def root():
    landing = Path(__file__).parent.parent / "static" / "index.html"
    return landing.read_text()


@app.get("/roadmap", response_class=HTMLResponse)
def roadmap_page():
    return (Path(__file__).parent.parent / "static" / "roadmap.html").read_text()


@app.get("/kwaliteit", response_class=HTMLResponse)
def kwaliteit_page():
    return (Path(__file__).parent.parent / "static" / "kwaliteit.html").read_text()


@app.get("/api/kwaliteit/waterdossier")
def api_kwaliteit_waterdossier():
    """Waarom het waterdossier moeilijk te doorgronden is, in getallen uit het echte register.

    Voedt de vier beelden op `/kwaliteit`: de vijf velden van een voorschrift, de trechter van
    voorschrift naar vracht, de stroomvolgorde, en het gat van de indirecte lozingen. Bevraagt
    de Atlas live (een dag gecachet); valt die weg, dan komt er `beschikbaar: false` met de
    reden in plaats van een plaat vol nullen."""
    ll = _config.get("leefomgevinglab", {})
    # De Aquo-referentie erbij: zonder die tabel valt "geen geldige code" niet te
    # onderscheiden van "zou te volgen zijn", en juist dat onderscheid is de uitsplitsing van
    # de crosswalk waard. Het antwoord zegt zelf of de tabel geladen is.
    return waterkwaliteit_mod.uitleg(
        cache_dir=ll.get("cache_dir", "/tmp"),
        parameters_pad=ll.get("kmg", {}).get("parameters_pad"),
        # De meetset erbij: zij bepaalt hoe breed de crosswalk is. Zonder haar toont deze
        # pagina de illustratieve basis van vijf regels, terwijl /kmg met 105 stoffen rekent.
        metingen_pad=ll.get("kmg", {}).get("metingen_pad"))


@app.get("/wfs-kwaliteit", response_class=HTMLResponse)
def wfs_kwaliteit_page():
    return (Path(__file__).parent.parent / "static" / "wfs-kwaliteit.html").read_text()


@app.get("/api/wfs-kwaliteit")
def api_wfs_kwaliteit(refresh: int = 0, bronhouder: str = "", activiteit: str = ""):
    import hashlib
    ll = _config.get("leefomgevinglab", {})
    cfg = ll.get("wfs_kwaliteit", {})
    wfs_url = cfg.get("wfs_url", "")
    cache_dir = Path(ll.get("cache_dir", "/tmp/llab_cache"))
    cache_dir.mkdir(parents=True, exist_ok=True)
    cql = wfs_kwaliteit_mod.bouw_cql(bronhouder or None, activiteit or None)
    sleutel = hashlib.sha256((cql or "basis").encode()).hexdigest()[:16]
    cache = cache_dir / f"wfs_kwaliteit_{sleutel}.json"
    ttl = cfg.get("cache_ttl_s", 86400)
    if not refresh and cache.exists() and (datetime.now(timezone.utc).timestamp() - cache.stat().st_mtime) < ttl:
        data = json.loads(cache.read_text())
        data["uit_cache"] = True
        return data
    lagen = cfg.get("lagen") or wfs_kwaliteit_mod.lagen_uit_capabilities(
        wfs_url, namespace=cfg.get("namespace", "rev_public:"))
    imev = cfg.get("imev_verplichte_velden") or wfs_kwaliteit_mod.IMEV_VERPLICHTE_VELDEN
    data = wfs_kwaliteit_mod.scan_lagen(wfs_url, lagen, sample_n=cfg.get("sample_n", 300),
                                        cql=cql, imev_velden=imev)
    data["filter"] = {"bronhouder": bronhouder, "activiteit": activiteit}
    cache.write_text(json.dumps(data))
    data["uit_cache"] = False
    return data


@app.get("/demo", response_class=HTMLResponse)
def demo_page():
    return (Path(__file__).parent.parent / "static" / "demo.html").read_text()


@app.get("/poc", response_class=HTMLResponse)
def poc_page():
    return (Path(__file__).parent.parent / "static" / "poc.html").read_text()


@app.get("/vth", response_class=HTMLResponse)
def vth_page():
    """Cim-VTH-Flo (Geonovum) als kapstok over de use-cases van het lab, met roadmapvoorstel."""
    return (Path(__file__).parent.parent / "static" / "vth.html").read_text()


@app.get("/vth-bronnen", response_class=HTMLResponse)
def vth_bronnen_page():
    return (Path(__file__).parent.parent / "static" / "vth-bronnen.html").read_text()


def _keten_tab(dossier: str) -> str:
    """Eén template voor alle doelbeeld-tabs; de dossiernaam bepaalt welke API hij bevraagt.

    /lozing hoort bij het waterdossier en krijgt de subnav; /dvth niet — daar wordt de
    placeholder leeg vervangen.

    De twee doelbeelden zijn elkaars spiegeldossier: /dvth wijst naar /lozing en
    andersom, nooit naar zichzelf. Die kruislink staat in een zie-ook-regel in de pagina
    (__KRUISNAV__), los van de waterspecifieke subnav. Een paginamenu is er niet meer: de
    hoofdbalk en de subtabs doen dat werk; deze verwijzing gaat over twee tabs heen.
    """
    sjabloon = (Path(__file__).parent.parent / "static" / "keten-tab.html").read_text()
    nav = water_hub_mod.subnav_html("keten") if dossier == "lozing" else ""
    tegenhanger = ('<a href="/lozing">Doelbeeld lozing</a>' if dossier == "dvth"
                   else '<a href="/dvth">Doelbeeld D-VTH</a>')
    # De maquette hoort bij de doelbeelden: /dvth en /lozing zijn één dossier door de keten, de
    # maquette is het stelsel eromheen in de tijd. Daarom staat zij in dezelfde kruisnav.
    kruisnav = (tegenhanger + '<a href="/maquette">Maquette 2037</a>'
                + '<a href="/kwaliteit">Kwaliteit</a>')
    return (sjabloon.replace("__DOSSIER__", dossier)
            .replace("__WATERNAV__", nav)
            .replace("__KRUISNAV__", kruisnav))


@app.get("/dvth", response_class=HTMLResponse)
def dvth_page():
    return _keten_tab("dvth")


@app.get("/maquette", response_class=HTMLResponse)
def maquette_page():
    """Het functioneel eindbeeld als doorsnede door een stuk leefomgeving, om te draaien en uit
    elkaar te trekken.

    Hoort bij de doelbeelden (`/dvth`, `/lozing`) maar stelt een andere vraag: niet hoe één
    dossier door de keten loopt, maar hoe het landschap eronder eruitziet. Geen eigen template --
    de vorm deelt niets met de ketenplaat."""
    return (Path(__file__).parent.parent / "static" / "maquette.html").read_text()


@app.get("/api/maquette")
def api_maquette():
    """Het **functioneel eindbeeld** als doorsnede door een stuk leefomgeving: het gebied
    bovenop, daaronder wat er met gegevens gebeurt, dan de standaarden die alles op elkaar laten
    passen, en onderin de stekkerdozen.

    Alleen het eindbeeld, met opzet. Een eerdere versie toonde ook de transitie — vijf plateaus
    door de tijd — en werd daarmee te druk om te lezen voor wie geen architect is. Die data is
    niet weg maar staat op `/api/maquette/transitie`.

    **Elk element draagt een uitlegveld en een doorkijk** (`architectuur` en `waar`), zodat de
    maquette geen vrijblijvende plaat is: wie doorklikt komt bij een pagina van dit lab uit waar
    het op echte data draait. Geen bron en geen netwerk hier — dit is een modelstuk uit BALO
    v1.0, zie `usecases/eindbeeld_stelsel.py`."""
    return eindbeeld_stelsel_mod.maquette()


@app.get("/api/maquette/transitie")
def api_maquette_transitie():
    """De weg naar het eindbeeld: vijf plateaus met hun beeld, de voorzieningen met hun gaps en
    de beslismomenten.

    Apart eindpunt zonder eigen pagina, en dat staat ook op `/maquette`. De data is echt en
    gecontroleerd (zie `usecases/maquette.py` en zijn tests); wat ontbreekt is een weergave die
    hem leesbaar maakt zonder het eindbeeld te verdringen."""
    return maquette_mod.maquette()


@app.get("/lozing", response_class=HTMLResponse)
def lozing_page():
    return _keten_tab("lozing")


def _stelselcatalogus() -> StelselcatalogusConnector:
    ll = _config.get("leefomgevinglab", {})
    sc = ll.get("stelselcatalogus", {})
    return StelselcatalogusConnector(
        base_url=sc.get("base_url", ""),
        api_key=os.environ.get("DSO_API_KEY_PROD") or os.environ.get("DSO_API_KEY"),
        api_key_header=sc.get("api_key_header", "x-api-key"),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
        cache_ttl=sc.get("cache_ttl_s", 86400),
    )


@app.get("/begrippen", response_class=HTMLResponse)
def begrippen_page():
    return (Path(__file__).parent.parent / "static" / "begrippen.html").read_text()


@app.get("/api/begrippen")
def api_begrippen():
    """De termen die dit lab gebruikt, opgezocht in de Stelselcatalogus Omgevingswet."""
    return begrippen_mod.los_op(_stelselcatalogus())


@app.get("/api/begrip")
def api_begrip(term: str):
    """Eén term opzoeken in de Stelselcatalogus."""
    try:
        treffers = _stelselcatalogus().zoek(term)
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"term": term, "treffers": treffers, "aantal": len(treffers),
            "bron": "Stelselcatalogus Omgevingswet"}


@app.get("/evruimte", response_class=HTMLResponse)
def evruimte_page():
    return (Path(__file__).parent.parent / "static" / "evruimte.html").read_text()


@app.get("/api/evruimte")
def api_evruimte(locatie: str = "botlek", live: int = 1):
    """Kan hier nog een Seveso-inrichting bij? Contouren, wat eronder valt, en wat er al ligt."""
    try:
        return evruimte_service.beeld(locatie, live=bool(live))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"onbekende locatie: {locatie}")


@app.get("/gebruiksruimte", response_class=HTMLResponse)
def gebruiksruimte_page():
    return _waterpagina("gebruiksruimte.html", "ruimte")


@app.get("/api/gebruiksruimte")
def api_gebruiksruimte(locatie: str = "brummen", debiet: float = 420, live: int = 1):
    """Wat kan hier nog? Regels live uit het DSO, vergunningen uit een synthetisch register."""
    try:
        return gebruiksruimte_service.beeld(locatie, debiet_m3_per_uur=debiet, live=bool(live))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"onbekende locatie: {locatie}")


# Ruime RD-bbox rond Nederland inclusief Noordzee-deel; daarbuiten is een prik een tikfout.
_RD_GRENZEN = (-7000.0, 300000.0, 289000.0, 629000.0)


@app.get("/waterruimte", response_class=HTMLResponse)
def waterruimte_page():
    return _waterpagina("waterruimte.html", "kaart")


@app.get("/api/waterruimte")
def api_waterruimte(x: float, y: float, debiet: float = 420, live: int = 1):
    """Wat kan hier nog, op dit punt? Regels en water live; vergunningen echt waar ze bestaan."""
    xmin, ymin, xmax, ymax = _RD_GRENZEN
    if not (xmin <= x <= xmax and ymin <= y <= ymax):
        raise HTTPException(status_code=400,
                            detail=f"RD-coördinaat buiten Nederland: ({x}, {y})")
    ll = _config.get("leefomgevinglab", {})
    straal = ll.get("smwk_atlas", {}).get("straal_m", 5000)
    return gebruiksruimte_service.beeld_op_punt(x, y, debiet_m3_per_uur=debiet,
                                                live=bool(live), straal_m=straal)


def _kmg_pad() -> str:
    return _config.get("leefomgevinglab", {}).get("kmg", {}).get(
        "metingen_pad", "/mnt/nvme/geluidsmeter/data/external/wkp/metingen_2025.json")


def _kmg_normen_pad() -> str | None:
    """Het pad naar de chemische KRW-normen voor `/api/kmg`.

    Staat NIET onder `leefomgevinglab.kmg` (die sectie kent geen `normen_pad`) maar onder
    `leefomgevinglab.waterpresentatie.normen_pad` -- zie `core/config.yaml` en
    `_toezicht_normenset`, die hetzelfde pad op dezelfde manier leest. Een eigen functie, zodat
    een test deze lezing apart tegen de echte configuratie kan bewijzen (zie
    `test_de_kmg_normen_pad_is_echt_bereikbaar_via_de_configuratie`)."""
    return _config.get("leefomgevinglab", {}).get("waterpresentatie", {}).get("normen_pad")


@app.get("/kmg", response_class=HTMLResponse)
def kmg_page():
    """Kan, mag en gebeurt op het water — de drie lagen over elkaar."""
    return _waterpagina("kmg.html", "kmg")


@app.get("/api/kmg/meetpunten")
def api_kmg_meetpunten():
    return kmg_service.meetpunten(_kmg_pad())


@app.get("/waterverhaal", response_class=HTMLResponse)
def waterverhaal_page():
    """Het waterdossier in vijf vragen — de korte doorloop, bedoeld als instap en voor een demo."""
    return _waterpagina("waterverhaal.html", "verhaal")


@app.get("/watermodel", response_class=HTMLResponse)
def watermodel_page():
    """Van vergunning naar vracht — wat een informatiemodel voor lozingen zou opleveren."""
    return _waterpagina("watermodel.html", "model")


@app.get("/waterpresentatie", response_class=HTMLResponse)
def waterpresentatie_page():
    """Het hele dossier in een kwartier, als zelflopende presentatie met spreektekst."""
    return _waterpagina("waterpresentatie.html", "presentatie")


@app.get("/api/waterpresentatie")
def api_waterpresentatie():
    """De dia's met hun duur, beeldspecificatie en spreektekst.

    Inclusief de vindplaats van het pptx, mét de wijzigingstijd in de URL. Die tijd is geen
    opsmuk: zij maakt van elke nieuwe versie een nieuwe cache-sleutel, zodat een tussenliggende
    cache niet de vorige presentatie kan blijven uitserveren.
    """
    ll = _config.get("leefomgevinglab", {})
    pad = Path(ll.get("waterpresentatie", {}).get(
        "pptx_pad", "/mnt/nvme/geluidsmeter/data/external/waterdossier.pptx"))
    pptx = None
    if pad.exists():
        st = pad.stat()
        pptx = {"url": f"/waterpresentatie.pptx?v={int(st.st_mtime)}",
                "bytes": st.st_size,
                "gebouwd_op": datetime.fromtimestamp(st.st_mtime, timezone.utc)
                                      .strftime("%Y-%m-%d %H:%M")}
    return {**waterpresentatie_mod.presentatie(), "pptx": pptx}


@app.get("/waterpresentatie.pptx")
def waterpresentatie_pptx(v: int | None = None):
    """De presentatie als PowerPoint, met de spreektekst in de notitieruimte.

    Het bestand wordt niet bij elke aanvraag gebouwd: dat kost seconden en de inhoud verandert
    alleen als `waterpresentatie.py` verandert. Verversen: scripts/19_bouw_waterpresentatie_pptx.py.

    **Zonder `v` volgt een doorverwijzing naar de versie van vandaag.** Dat is geen sierlijkheid.
    Cloudflare cachet een pptx vier uur op zijn extensie en negeert daarbij een `no-cache` van de
    oorsprong; het gevolg was dat iemand een presentatie van de vorige dag downloadde terwijl de
    site de nieuwe toonde. Een versie in de URL geeft elke nieuwe bouw een eigen cache-sleutel,
    en de kale URL wijst daar altijd naartoe.
    """
    from fastapi.responses import FileResponse

    ll = _config.get("leefomgevinglab", {})
    pad = Path(ll.get("waterpresentatie", {}).get(
        "pptx_pad", "/mnt/nvme/geluidsmeter/data/external/waterdossier.pptx"))
    if not pad.exists():
        raise HTTPException(
            status_code=404,
            detail="het pptx is nog niet gebouwd; draai scripts/19_bouw_waterpresentatie_pptx.py")
    mtime = int(pad.stat().st_mtime)
    if v != mtime:
        return RedirectResponse(f"/waterpresentatie.pptx?v={mtime}", status_code=302)
    return FileResponse(
        str(pad), filename="waterdossier.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        # Zonder dit cachet Cloudflare het bestand vier uur op zijn extensie, en dan downloadt
        # iemand een presentatie van gisteren terwijl de site de nieuwe toont. Dat is precies
        # gebeurd. `no-cache` laat de rand wél opslaan maar dwingt af dat hij elke keer
        # terugvraagt of de versie nog klopt.
        headers={"Cache-Control": "no-cache, must-revalidate"})


@app.get("/modellen", response_class=HTMLResponse)
def modellen_page():
    """CIM-VTH-Flo, IMEV 3.0 en het GIR-databasemodel naast elkaar."""
    return (Path(__file__).parent.parent / "static" / "modellen.html").read_text()


@app.get("/api/modellen")
def api_modellen():
    """De vergelijking van de drie modellen, met hun tellingen en herkomst."""
    return modellen_mod.analyse()


@app.get("/rmba", response_class=HTMLResponse)
def rmba_page():
    """CIM-VTH-Flo, het rMBA-gegevensmodel en het REV naast elkaar, met de leervragen."""
    return (Path(__file__).parent.parent / "static" / "rmba.html").read_text()


@app.get("/api/rmba")
def api_rmba():
    """De vergelijking CIM-VTH-Flo / rMBA / REV, de leervragen en de valkuilen."""
    return rmba_mod.analyse()


@app.get("/digiv", response_class=HTMLResponse)
def digiv_page():
    """Digi-V, de altijd actuele vergunning, naast CIM-VTH-Flo en het REV."""
    return (Path(__file__).parent.parent / "static" / "digiv.html").read_text()


@app.get("/api/digiv")
def api_digiv():
    """Het afgeleide Digi-V-model, de vergelijking en de eerste bevindingen."""
    return digiv_mod.analyse()


@app.get("/eenheid-van-taal", response_class=HTMLResponse)
@app.get("/geluid", response_class=HTMLResponse)
@app.get("/externe-veiligheid", response_class=HTMLResponse)
@app.get("/kennis", response_class=HTMLResponse)
def thema_hub_page():
    """Hub per hoofdtab; welke tab volgt uit het pad, de inhoud uit /api/structuur/{tab}."""
    return (Path(__file__).parent.parent / "static" / "thema.html").read_text()


@app.get("/stelselmaquette", response_class=HTMLResponse)
def stelselmaquette_page():
    """De informatieobjecten van de VTH-keten op de vier gebieden, van nu naar federatief (3D)."""
    return (Path(__file__).parent.parent / "static" / "stelselmaquette.html").read_text()


@app.get("/api/stelselmaquette")
def api_stelselmaquette():
    """Gebieden, stappen, portalen en informatieobjecten, met de sleutelstatus live uit de vergelijkingen."""
    return stelselmaquette_mod.analyse()


@app.get("/vraagaanzicht", response_class=HTMLResponse)
def vraagaanzicht_page():
    """Kan, mag, gebeurt, gemeld: van de vraag naar object, omgeving, beslisser en beheerder."""
    return (Path(__file__).parent.parent / "static" / "vraagaanzicht.html").read_text()


@app.get("/api/vraagaanzicht")
def api_vraagaanzicht(stop: str = "nu", vraag: str = "", thema: str = ""):
    """Paden, knopen en links van het vraagaanzicht; leeg of 'alle' betekent geen filter."""
    leeg = ("", "alle")
    try:
        return vraagaanzicht_mod.analyse(stop, None if vraag in leeg else vraag,
                                         None if thema in leeg else thema)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/uitleg")
def uitleg_oud():
    """De tab heette kort "Uitleg"; die link stond een dag live."""
    return RedirectResponse("/eenheid-van-taal", status_code=301)


@app.get("/api/structuur")
def api_structuur():
    """De indeling van het lab: tabs, pagina's, en de matrix van thema's tegen modellen, bronnen en kennis."""
    return structuur_mod.overzicht()


@app.get("/api/structuur/{tab}")
def api_structuur_tab(tab: str):
    try:
        return structuur_mod.tab_overzicht(tab)
    except KeyError:
        raise HTTPException(404, f"onbekende tab: {tab}")


@app.get("/imgeluid", response_class=HTMLResponse)
def imgeluid_page():
    """IMGeluid en het geluidregister (CVGG) naast REV, rMBA en Digi-V."""
    return (Path(__file__).parent.parent / "static" / "imgeluid.html").read_text()


@app.get("/api/imgeluid")
def api_imgeluid():
    """Het IMGeluid-model, de vergelijking, de toegang en de live registerfeed."""
    return imgeluid_mod.analyse()


@app.get("/api/imgeluid/meting")
def api_imgeluid_meting():
    """Voor de geluidspagina: meting, buurtreferentie en plafond naast elkaar, en het laatste uit het register."""
    return imgeluid_mod.meting_context()


@app.get("/maaskaart", response_class=HTMLResponse)
def maaskaart_page():
    """De vier lagen samen op het Maasstroomgebied, met de grondslag per koppeling."""
    return _waterpagina("maaskaart.html", "kaartvier")


@app.get("/api/maaskaart")
def api_maaskaart(live: int = 1):
    """Geometrie plus de vier lagen. De Atlas wordt live bevraagd en een dag gecachet."""
    ll = _config.get("leefomgevinglab", {})
    kmg = ll.get("kmg", {})
    return maaskaart_mod.beeld(
        kaart_pad=kmg.get("maaskaart_pad"),
        overzicht_pad=kmg.get("overzicht_pad", ""),
        metingen_pad=_kmg_pad(),
        straal_m=kmg.get("straal_m", 250000),
        live=bool(live))


@app.get("/eindbeeld", response_class=HTMLResponse)
def eindbeeld_page():
    """Hoe een informatieproduct eruitziet als de gaten dicht zijn — volledig synthetisch."""
    return _waterpagina("eindbeeld.html", "eindbeeld")


@app.get("/api/eindbeeld")
def api_eindbeeld():
    """Het synthetische eindbeeld, met zijn aannames en zijn afstand tot vandaag."""
    return eindbeeld_mod.product()


@app.get("/kennisgraaf", response_class=HTMLResponse)
def kennisgraaf_page():
    """De stoffen als graaf: wat relaties toevoegen bovenop het informatiemodel."""
    return _waterpagina("kennisgraaf.html", "kennisgraaf")


@app.get("/api/stoffengraaf")
def api_stoffengraaf():
    """E-PRTR-stoffen, hun CAS-nummers en de Aquo-parameters, met de herkomst per koppeling."""
    kmg = _config.get("leefomgevinglab", {}).get("kmg", {})
    return stoffengraaf_mod.bouw(kmg.get("aquo_csv_pad"))


@app.get("/api/stoffengraaf/controle")
def api_stoffengraaf_controle():
    """De graaf als kwaliteitscontrole over het echte Maas-register.

    Apart eindpunt en niet in `/api/stoffengraaf`: dit bevraagt de Atlas live, en de plaat op de
    pagina hoort niet op die bevraging te wachten.
    """
    ll = _config.get("leefomgevinglab", {})
    kmg = ll.get("kmg", {})
    try:
        register = kmg_service._atlas_standaard(
            *stoffengraaf_mod.MAASPUNT, kmg.get("straal_m", 250000))
    except Exception as exc:                        # noqa: BLE001 — bron mag wegvallen
        return {"beschikbaar": False,
                "reden": f"de Atlas was niet bereikbaar ({type(exc).__name__})"}
    return stoffengraaf_mod.controleer(register, kmg.get("aquo_csv_pad"))


@app.get("/api/kmg/overzicht")
def api_kmg_overzicht():
    """Het voorberekende overzicht over alle Maas-meetpunten.

    Zacht falen als het bestand er niet is: de pagina moet de rest kunnen tonen en zeggen waarom de
    strook ontbreekt, net zoals bij een ontbrekende meetset.
    """
    pad = Path(_config.get("leefomgevinglab", {}).get("kmg", {}).get(
        "overzicht_pad", "/mnt/nvme/geluidsmeter/data/external/wkp/kmg_overzicht.json"))
    if not pad.exists():
        return {"beschikbaar": False,
                "reden": "nog niet voorberekend; draai scripts/14_bouw_kmg_overzicht.py",
                "punten": []}
    try:
        return {"beschikbaar": True, **json.loads(pad.read_text(encoding="utf-8"))}
    except (ValueError, OSError) as exc:
        return {"beschikbaar": False,
                "reden": f"het overzichtsbestand is onleesbaar ({type(exc).__name__})",
                "punten": []}


@app.get("/api/kmg")
def api_kmg(meetpunt: str, live: int = 1):
    try:
        kmg = _config.get("leefomgevinglab", {}).get("kmg", {})
        return kmg_service.beeld(meetpunt, _kmg_pad(), live=bool(live),
                                 straal_m=kmg.get("straal_m", 250000),
                                 doelen_pad=kmg.get("doelen_pad"),
                                 parameters_pad=kmg.get("parameters_pad"),
                                 # Fix (taakrapport): `leefomgevinglab.kmg` draagt geen
                                 # `normen_pad` -- die sectie kent alleen aquo_csv_pad/
                                 # doelen_pad/maaskaart_pad/metingen_pad/overzicht_pad/
                                 # parameters_pad/straal_m/waterlichamen_pad. Het echte pad
                                 # staat onder `leefomgevinglab.waterpresentatie.normen_pad`
                                 # (zie `_kmg_normen_pad` en `core/config.yaml`); dezelfde
                                 # sleutel die `_toezicht_normenset` hieronder al gebruikt. De
                                 # oude lezing gaf altijd `beschikbaar: False` terug, dus de
                                 # chemische KRW-norm (zink, PFOA) bereikte deze route nooit.
                                 normen_pad=_kmg_normen_pad(),
                                 waterlichamen_pad=kmg.get("waterlichamen_pad"))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"onbekend meetpunt: {meetpunt}")


@app.get("/balo", response_class=HTMLResponse)
def balo_page():
    return _waterpagina("balo.html", "knelpunten")


@app.get("/api/balo/overzicht")
def api_balo_overzicht():
    """De twee casussen geplot op redeneerlijn 2 en 3 van de BALO-businessarchitectuur."""
    return balo_mod.overzicht()


def _waterpagina(bestand: str, actief: str | None) -> str:
    """Een waterpagina met de gedeelde subnav erin; zelfde truc als _keten_tab."""
    html = (Path(__file__).parent.parent / "static" / bestand).read_text()
    return html.replace("__WATERNAV__", water_hub_mod.subnav_html(actief))


# -- /toezicht: het signaaldossier op het Maas-lozingenregister (taak 8) -------------------------
#
# Hetzelfde middelpunt/straal als /maaskaart en de live-tests (`test_toezicht_live.py`): heel het
# Maasstroomgebied vanuit één RD-punt, niet de kleinere straal die /waterruimte en /gebruiksruimte
# rond een losse prik gebruiken.
_TOEZICHT_CONFIG_DIR = os.path.join(os.path.dirname(toezicht_runner.__file__), "config")
TOEZICHT_AGENTS_PAD = os.path.join(_TOEZICHT_CONFIG_DIR, "agents.yaml")
TOEZICHT_TASKS_PAD = os.path.join(_TOEZICHT_CONFIG_DIR, "tasks.yaml")
#: Het agentprofiel dat `/vth-config` toont. In de repo, niet op NVMe: het is de definitie
#: waartegen de pagina haar eigen beweringen legt, en die hoort dus mee te versiebeheren.
_AGENTPROFIEL_PAD = (Path(__file__).parent.parent.parent.parent
                     / ".claude" / "agents" / "maas-vth.md")
#: Het bronnenregister uit het MAAS-VTH-pakket (42 bronnen). In de repo, want het is
#: documentatie van wat de agent zou moeten kunnen bereiken, en de chat verwijst ernaar bij
#: een vraag die zij zelf niet bedient.
_VTH_BRONNEN_PAD = (Path(__file__).parent.parent.parent.parent / "docs"
                    / "maas-vth-bronnen.csv")


@lru_cache(maxsize=1)
def _vth_bronregister():
    return vthchat_mod.bronregister.laad(_VTH_BRONNEN_PAD)


def _vth_stofcodes(vraag: str) -> dict:
    """`{Aquo-code: naam}` voor elke parameternaam die letterlijk in de vraag staat.

    Eén plek, want `haal_stof` en `haal_norm` hebben allebei dezelfde opzoeking nodig en een
    tweede kopie zou kunnen afdrijven. Woordgrensmatching en minimaal vier letters: zonder dat
    matcht `Te` (tellurium) op het woord "te", precies de valkuil die `toezicht` al had.
    """
    kmg_cfg = _config.get("leefomgevinglab", {}).get("kmg", {})
    ref = kmg_lozingsmodel.laad_parameters(kmg_cfg.get("parameters_pad", ""))
    plat = (vraag or "").lower()
    uit = {}
    for naam, code in (ref.get("op_naam") or {}).items():
        if len(naam) >= 4 and re.search(r"\b" + re.escape(naam) + r"\b", plat):
            uit[code if isinstance(code, str) else code.get("code")] = naam
    return {k: v for k, v in uit.items() if k}


_TOEZICHT_PUNT = (170000.0, 390000.0)
_TOEZICHT_STRAAL_M = 250000


def _toezicht_register() -> list[dict]:
    """Het hele Maas-lozingenregister, live via de Atlas voor een Schone Maas, en al ontdubbeld
    (`toezicht_register.voorbereid`) -- zie die module voor waarom dat hier gebeurt, bij de grens
    waarop het register `toezicht` binnenkomt, en niet in elk van de tien signaalregels apart
    (eindreview, bevinding 3). Gecachet door de connector zelf (`smwk_atlas.cache_ttl_s`, zie
    `kmg_service._atlas_standaard`), dus niet bij elke pageview opnieuw over het netwerk. Een
    eigen, kleine functie (niet rechtstreeks `kmg_service._atlas_standaard` in de routes) zodat
    een test hem in één regel kan vervangen.

    Minor (R20-review): dit hergebruikt een functie van `kmg_service` met een voorloop-underscore
    -- een privé-functie van een andere module. Bewust zo gelaten: `maaskaart.py` doet exact
    hetzelfde (`_haal_atlas` → `kmg_service._atlas_standaard`), dus dit volgt een bestaand
    patroon in dit lab in plaats van er een eigen, derde manier naast te zetten om dezelfde
    connector (cache_dir, cache_ttl, base_url) op te bouwen. `_atlas_standaard` publiek maken zou
    verder dan deze taak reiken: dat is een keuze over de publieke interface van `kmg_service`,
    niet over `/toezicht`."""
    ruw = kmg_service._atlas_standaard(*_TOEZICHT_PUNT, _TOEZICHT_STRAAL_M)
    return toezicht_register.voorbereid(ruw)


def _toezicht_aquo_ref() -> dict:
    """De Aquo-domeintabel Parameter, geldig én vervallen -- dezelfde CSV en hetzelfde
    configuratiesleutel als `/kmg` (`kmg.aquo_csv_pad`), niet een eigen, tweede pad."""
    kmg_cfg = _config.get("leefomgevinglab", {}).get("kmg", {})
    return toezicht_aquo.laad(kmg_cfg.get("aquo_csv_pad", ""))


def _toezicht_normenset() -> dict:
    """De KRW-normen, via `kmg.doelen.laad_normen` -- dezelfde functie en hetzelfde bestand als
    de /kmg-pagina gebruikt voor de chemische norm per stof en meetpunt.

    Fix-ronde 1 (R20-review): het pad staat NIET onder `leefomgevinglab.kmg.normen_pad` (die
    sectie draagt alleen `aquo_csv_pad`/`doelen_pad`/`maaskaart_pad`/`metingen_pad`/
    `overzicht_pad`/`parameters_pad`/`straal_m`/`waterlichamen_pad` -- geen `normen_pad`), maar
    onder `leefomgevinglab.waterpresentatie.normen_pad` (zie `core/config.yaml`). De eerdere
    lezing haalde dus altijd een lege sectie op en gaf permanent `beschikbaar: False` terug --
    precies de KRW-norm-poot van R20 deed in de praktijk niets. Dezelfde foute sleutel stond ook
    op de bestaande `/api/kmg`-route (`api_kmg`); dat is inmiddels in een apart taakrapport
    rechtgezet (live-fixes-report.md, fix 2) -- beide routes lezen nu via `_kmg_normen_pad`
    hetzelfde echte pad."""
    normen_pad = _kmg_normen_pad()
    if not normen_pad:
        return {"beschikbaar": False, "normen": {}, "reden": "geen normen_pad geconfigureerd"}
    return kmg_doelen.laad_normen(normen_pad)


def _toezicht_metingen() -> dict:
    """De verdichte WKP-waardenset -- zelfde bestand en functie als `/kmg`
    (`kmg.metingen_pad`, `kmg_metingen.laad`)."""
    return kmg_metingen.laad(_kmg_pad())


def _toezicht_doelenset() -> dict:
    """De KRW-doelen per waterlichaam (ecologisch/fysisch-chemisch, o.a. Ntot) -- zelfde bestand
    als `/kmg` (`kmg.doelen_pad`), niet de chemische normen: die haalt `_toezicht_normenset`
    hierboven al op uit een ander bestand (`waterpresentatie.normen_pad`, zink/PFOA)."""
    kmg_cfg = _config.get("leefomgevinglab", {}).get("kmg", {})
    doelen_pad = kmg_cfg.get("doelen_pad", "")
    if not doelen_pad:
        return {"beschikbaar": False, "waterlichamen": {}, "reden": "geen doelen_pad geconfigureerd"}
    return kmg_doelen.laad(doelen_pad)


def _toezicht_gemeten_codes() -> set[str]:
    """`context["gemeten_codes"]` voor `signalen.regel_geen_onafhankelijke_meting` -- de
    Aquo-codes die ergens op de bekende meetpunten voorkomen (`scripts/
    21_fetch_wkp_gemeten_codes.py`). Zie `toezicht.context` voor waarom dit niet uit
    `_toezicht_metingen()` zelf komt (die draagt alleen de verdichte stoffen, zie die
    module)."""
    kmg_cfg = _config.get("leefomgevinglab", {}).get("kmg", {})
    gemeten_codes_pad = kmg_cfg.get("gemeten_codes_pad", "")
    if not gemeten_codes_pad:
        return set()
    return kmg_metingen.codes_set(kmg_metingen.laad_codes(gemeten_codes_pad))


@app.get("/toezicht", response_class=HTMLResponse)
def toezicht_page():
    """Signaaldossier voor de toezichthouder op het Maas-lozingenregister: niet het papier (dat
    is `/wasstraat`), maar waar in de werkelijkheid je moet gaan kijken -- de wasstraat-uitkomst
    van deze vergunning, de metingen bij haar waterlichaam, en de drie signalen die meetdata of
    stroomrichting nodig hebben. De configuratie (agents/taken) staat alleen nog op `/wasstraat`:
    één pijplijn, en de lezer die het papier controleert is ook de lezer die hoort te zien hoe
    dat proces zelf is opgebouwd."""
    return _waterpagina("toezicht.html", "toezicht")


@app.get("/satelliet", response_class=HTMLResponse)
def satelliet_page():
    """Wat open satellietdata bij een lozing kan zien, met de proef op de vergunde
    warmtelozingen op de Maas (`usecases/satelliet/`)."""
    return _waterpagina("satelliet.html", "satelliet")


def _satelliet_warmte_pad() -> Path:
    """De JSON van `scripts/24_fetch_landsat_warmte.py`; een eigen functie zodat een test hem
    kan vervangen."""
    cfg = _config.get("leefomgevinglab", {}).get("satelliet", {})
    return Path(cfg.get("warmte_pad", "/mnt/nvme/geluidsmeter/data/external/satelliet/warmte.json"))


def _satelliet_troebel_pad() -> Path:
    """De JSON van `scripts/25_fetch_sentinel2_troebel.py`."""
    cfg = _config.get("leefomgevinglab", {}).get("satelliet", {})
    return Path(cfg.get("troebel_pad", "/mnt/nvme/geluidsmeter/data/external/satelliet/troebel.json"))


def _satelliet_proef(pad: Path) -> dict:
    """Een proef van schijf; ontbreekt het bestand, is het onleesbaar of geen object, dan
    `beschikbaar: false`."""
    try:
        d = json.loads(pad.read_text())
    except (OSError, ValueError):
        return {"beschikbaar": False}
    return {"beschikbaar": True, **d} if isinstance(d, dict) else {"beschikbaar": False}


@app.get("/api/satelliet")
def api_satelliet():
    """De lijst met waarnemingen en de uitkomst van de twee proeven (warmte en troebel water).
    Een proef komt uit een momentopname op schijf, nooit live: ontbreekt die of is hij
    onleesbaar, dan zegt de API dat eerlijk (`beschikbaar: false`) in plaats van te falen, en
    de andere proef blijft staan."""
    return {"groepen": satelliet_waarnemingen.GROEPEN,
            "waarnemingen": satelliet_waarnemingen.WAARNEMINGEN,
            "bronnen": satelliet_waarnemingen.BRONNEN,
            "telling": satelliet_waarnemingen.telling(),
            "warmte": _satelliet_proef(_satelliet_warmte_pad()),
            "troebel": _satelliet_proef(_satelliet_troebel_pad())}


@app.get("/api/toezicht/vestigingen")
def api_toezicht_vestigingen():
    """De vestigingen in het register, voor de kiezer op de pagina -- alleen de velden die een
    keuze tonen, niet het volledige dossier per vestiging (dat is een afzonderlijke, zwaardere
    aanroep, zie `api_toezicht_dossier`).

    **Eindreview, bevinding 1.** `id` is niet `locatiecode`: 8 van de 69 locatiecodes dekken twee
    vergunningen van dezelfde vestiging (zie `toezicht_register.identiteiten`), en vóór deze fix
    loste `api_toezicht_dossier` zo'n dubbele code altijd naar de eerste op -- de andere, en elk
    signaal dat zij zou opleveren, was onbereikbaar, zonder dat ergens zichtbaar werd dat hij
    bestond. `id` is wat `api_toezicht_dossier` nu opzoekt; `kenmerk` staat erbij zodat de kiezer
    de twee vergunningen van zo'n vestiging ook echt als twee dingen kan tonen, niet als twee keer
    dezelfde regel."""
    try:
        register = _toezicht_register()
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    ids = toezicht_register.identiteiten(register)
    return [{"id": i, "locatiecode": v.get("locatiecode"), "naam": v.get("naam"),
             "plaats": v.get("plaats"), "kenmerk": v.get("kenmerk")}
            for i, v in zip(ids, register)]


def _toezicht_context(vestiging: str):
    """De vestiging plus de vijf contextsleutels die de signaalregels samen nodig hebben.

    Eén keer, want `/api/toezicht/dossier` en `/api/vth-agent` hebben exact dezelfde context
    nodig. Een tweede kopie zou betekenen dat de twee pagina's hun waterlichaam of hun
    overschrijdingen los van elkaar afleiden, en dan kunnen ze over hetzelfde feit iets anders
    zeggen -- precies de fout die `/wasstraat` en `/toezicht` eerder maakten over het
    waterlichaam.
    """
    try:
        register = _toezicht_register()
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    ids = toezicht_register.identiteiten(register)
    v = next((p for i, p in zip(ids, register) if i == vestiging), None)
    if v is None:
        raise HTTPException(status_code=404, detail=f"onbekende vestiging: {vestiging}")

    aquo_ref = _toezicht_aquo_ref()
    normenset = _toezicht_normenset()
    doelenset = _toezicht_doelenset()
    owl_id, wl_reden = toezicht_context.waterlichaam_van_vestiging(v, live=True)
    register_codes = toezicht_aquo.register_codes(
        [toezicht_aquo.verrijk(p, aquo_ref) for p in register])
    punten = kmg_metingen.punten(_toezicht_metingen())
    getoetst = toezicht_context.toetsing(punten, doelenset, normenset)
    # Het watertype van het waterlichaam waarop deze vestiging loost. Nodig voor de
    # kennisregel `watertype` van de signaalsteller: op zoet getijden- of overgangswater deelt
    # het toerekeningsmodel een vracht door een jaarafvoer die daar niet eenduidig is.
    register_wl = kmg_stroomgebied.laad(
        _config.get("leefomgevinglab", {}).get("kmg", {}).get("waterlichamen_pad", ""))
    context = {
        "stoffen_met_norm": toezicht_graaf.stoffen_met_norm(normenset),
        "gemeten_codes": _toezicht_gemeten_codes(),
        "waterlichaam": owl_id,
        "watertype": kmg_stroomgebied.watertype(register_wl, owl_id),
        "hoofdstroom": kmg_stroomgebied.is_hoofdstroom(register_wl, owl_id),
        "overschrijdingen": toezicht_context.overschrijdingen(getoetst),
        # De gevallen waar de rapportagegrens boven de norm ligt. Zij zijn géén overschrijding
        # (sinds de toetsconventie) maar wél een bevinding, en zonder deze sleutel zou de
        # kennisregel `meting_of_grens` nooit kunnen vuren -- dode code.
        "niet_toetsbaar": toezicht_context.niet_toetsbaar(getoetst),
        "register_codes": register_codes,
    }
    return {"vestiging": v, "context": context, "aquo_ref": aquo_ref,
            "normenset": normenset, "waterlichaam": owl_id, "waterlichaam_reden": wl_reden,
            "getoetst": getoetst}


@app.get("/vth-agent", response_class=HTMLResponse)
def vth_agent_page():
    """De VTH-agent: wat hij nog niet weet, en wat hij dan zou doen.

    Uitwerking van het overdrachtspakket MAAS-VTH v0.1. Dat pakket draagt een agentprofiel en
    toolcontracten maar geen uitwerking; deze pagina leidt de twee producten die het profiel
    als kern noemt af uit de data die dit lab al heeft -- de openstaande informatievragen en
    een toezichtsaanpak onder expliciet benoemde aannames."""
    return _waterpagina("vthagent.html", "vth-agent")


@app.get("/api/vth-agent")
def api_vth_agent(vestiging: str, peildatum: str | None = None):
    """Het conceptadvies voor één vergunning, in de zeven secties van het agentprofiel.

    Draait dezelfde pijplijn als `/api/toezicht/dossier` -- en met opzet niet een eigen
    afleiding: de signalen die het advies aanhaalt moeten dezelfde zijn als die op `/toezicht`
    staan, anders noemen twee pagina's een ander aantal voor hetzelfde dossier. `peildatum`
    (ISO) is optioneel; zonder is het vandaag.
    """
    from datetime import date as _date
    peil = None
    if peildatum:
        try:
            peil = _date.fromisoformat(peildatum)
        except ValueError:
            raise HTTPException(status_code=400,
                                detail=f"peildatum moet ISO zijn (JJJJ-MM-DD), niet {peildatum!r}")

    bouw = _toezicht_context(vestiging)
    crew = toezicht_runner.laad(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
    staat = crew.draai({"vestiging": bouw["vestiging"], "context": bouw["context"],
                        "aquo_ref": bouw["aquo_ref"], "normenset": bouw["normenset"],
                        "stelselcatalogus": _stelselcatalogus()},
                       llm=None, runlog=toezicht_runlog.Runlog())
    signalen = (staat["dossier"] or {}).get("signalen") or []
    uit = vthagent_mod.advies(bouw["vestiging"], signalen, bouw["context"], peildatum=peil)
    uit["scope"]["waterlichaam_reden"] = bouw["waterlichaam_reden"]
    return uit


@app.get("/datakwaliteit", response_class=HTMLResponse)
def datakwaliteit_page():
    """Wat het datakwaliteitsonderzoek opleverde en welke vragen er nog open staan, met per
    vraag wat het antwoord verandert en welke maatregel erop wacht."""
    return _waterpagina("datakwaliteit.html", "datakwaliteit")


@app.get("/api/datakwaliteit")
def api_datakwaliteit():
    """De stand van het onderzoek: de actie, de vier reviews, de maatregelen en de vragen.

    Alles telbaar wordt geteld en de controlegetallen komen uit de momentopnamen -- op een
    pagina over datakwaliteit hoort geen getypt getal te staan dat na de volgende verversing
    niet meer klopt. Geen netwerk, dus dit eindpunt blijft instant."""
    kmg = _config.get("leefomgevinglab", {}).get("kmg", {})
    return dkv_mod.overzicht(
        metingen_pad=kmg.get("metingen_pad", ""),
        overzicht_pad=kmg.get("overzicht_pad", ""))


@app.get("/herkomst", response_class=HTMLResponse)
def herkomst_page():
    """Waar de norm vandaan komt en wat de vergunning waard is -- het demo-overzicht naast
    `/wasstraat`, bedoeld voor wie het dossier niet dagelijks leest."""
    return _waterpagina("herkomst.html", "herkomst")


@app.get("/api/herkomst")
def api_herkomst():
    """Vijf bronnen naast elkaar: het DSO, de twee KRW-bestanden, het register, de meetset en
    de zelfgemelde emissies. Alles telbaar wordt geteld; een bron die wegvalt meldt zichzelf.

    De E-PRTR-bevraging is de enige live netwerkronde hier en mag mislukken: zonder meldingen
    staat die sectie op nul en blijft de rest overeind."""
    ll = _config.get("leefomgevinglab", {})
    kmg = ll.get("kmg", {})
    try:
        from leefomgevinglab.connectors import eprtr as _eprtr
        meldingen = _eprtr.EprtrConnector(
            cache_dir=ll.get("cache_dir", "/tmp/llab_cache")
        ).meldingen_bij_punt(*_TOEZICHT_PUNT, _TOEZICHT_STRAAL_M)
    except Exception:  # noqa: BLE001 -- E-PRTR mag wegvallen
        meldingen = []
    try:
        return herkomst_mod.overzicht(
            ll.get("cache_dir", "/tmp"),
            normen_pad=_kmg_normen_pad() or "", doelen_pad=kmg.get("doelen_pad", ""),
            metingen_pad=kmg.get("metingen_pad", ""),
            parameters_pad=kmg.get("parameters_pad", ""),
            waterlichamen_pad=kmg.get("waterlichamen_pad", ""),
            # De voorberekende momentopname erbij: daaruit leidt deze pagina af welke begrensde
            # stoffen geen enkel meetpunt bereiken, en dus waarom /maaskaart een lager aantal
            # noemt. Zonder dit bestand blijft dat verschil onverklaard staan.
            overzicht_pad=kmg.get("overzicht_pad", ""),
            _meldingen=meldingen)
    except ConnectorError as exc:
        return {"beschikbaar": False, "reden": f"het register antwoordde niet ({exc})"}


@app.get("/vth-chat", response_class=HTMLResponse)
def vth_chat_page():
    """De VTH-chat: één vraag langs alle vermogens die dit lab heeft, met per blok zichtbaar
    waaróm die bron is geraadpleegd. De routering is deterministisch; het taalmodel schrijft
    hoogstens de openingszin."""
    return _waterpagina("vthchat.html", "vth-chat")


@app.get("/vth-config", response_class=HTMLResponse)
def vth_config_page():
    """De volledige configuratie van de VTH-agent: profiel, vermogens, regels, aannames,
    banden, statussen, bronnen en grenzen -- alles afgeleid uit de code en het agentbestand."""
    return _waterpagina("vthconfig.html", "vth-config")


class VthChatVraag(BaseModel):
    vraag: str


@app.post("/api/vth-chat")
def api_vth_chat(req: VthChatVraag):
    """Routeer de vraag langs de vermogens en breng de treffers samen.

    Elk vermogen komt als geïnjecteerde functie binnen (`service.beantwoord` doet zelf geen
    netwerk). Een vermogen dat hier niet te bekabelen is -- geen index, geen graaf in het
    geheugen -- komt als `niet_beschikbaar` in het antwoord te staan en niet als stilte.
    """
    cfg = _llm_cfg()
    llm = toezicht_vraag.taalmodel(cfg["llm_base_url"], cfg["model"], cfg["timeout_s"])

    try:
        register = _toezicht_register()
        ids = toezicht_register.identiteiten(register)
        namen = {i: (p.get("naam") or "") for i, p in zip(ids, register)}
        per_id = dict(zip(ids, register))
    except ConnectorError:
        namen, per_id = {}, {}

    def haal_vergunning(vraag: str, vestiging):
        if not vestiging:
            return {"reden": "de vraag noemt geen vestiging uit dit register; zonder "
                             "vergunning is er geen dossier om te openen"}
        bouw = _toezicht_context(vestiging[0])
        crew = toezicht_runner.laad(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
        staat = crew.draai({"vestiging": bouw["vestiging"], "context": bouw["context"],
                            "aquo_ref": bouw["aquo_ref"], "normenset": bouw["normenset"],
                            "stelselcatalogus": _stelselcatalogus()},
                           llm=None, runlog=toezicht_runlog.Runlog())
        advies = vthagent_mod.advies(bouw["vestiging"], (staat["dossier"] or {}).get("signalen")
                                     or [], bouw["context"])
        treffers = [{"tekst": v["vraag"], "vindplaats": f"openstaande vraag '{v['id']}'"}
                    for v in advies["vragen"]]
        treffers += [{"tekst": f"Stap {s['nr']} ({s['band']}): {s['wat']}",
                      "vindplaats": "voorgestelde aanpak"} for s in advies["aanpak"]["stappen"]]
        return {"treffers": treffers, "vestiging_naam": vestiging[1],
                "aantal_vragen": len(advies["vragen"]),
                "status_advies": advies["conclusie"]["status"],
                "advies_link": f"/vth-agent?vestiging={vestiging[0]}"}

    def haal_graaf(vraag: str, vestiging):
        graaf, _meta = _toezicht_graaf()
        if graaf is None:
            return {"reden": "de toezichtgraaf staat niet in het geheugen; stel eerst een "
                             "vraag op /toezicht of bouw hem met scripts/22"}
        uit = toezicht_vraag.stel(vraag, graaf, llm)
        rijen = uit.get("rijen") or []
        return {"treffers": [{"tekst": " · ".join(str(w) for w in r.values()),
                              "vindplaats": "toezichtgraaf"} for r in rijen[:8]],
                "rijen": len(rijen), "sparql": uit.get("sparql"),
                "reden": None if rijen else "de query leverde geen rijen op"}

    def haal_kennisbasis(vraag: str, vestiging):
        store = kennisbasis_index.laad()
        if store is None:
            return {"reden": "de kennisbasis-index is nog niet gebouwd "
                             "(scripts/23_bouw_kennisbasis.py --index)"}
        rag = _config.get("leefomgevinglab", {}).get("rag", {})
        passages = kennisbasis_index.zoek(vraag, store, _rag_embed_fn(),
                                          top_k=rag.get("kennisbasis_top_k", 5))
        return {"treffers": [{"tekst": p.get("tekst", "")[:400],
                              "vindplaats": f"{p.get('bron_titel') or p.get('bron')}, "
                                            f"p. {p.get('pagina')}",
                              "link": p.get("deeplink")} for p in passages],
                "aantal": len(passages)}

    def haal_begrip(vraag: str, vestiging):
        """De Stelselcatalogus, bevraagd met een **term** en niet met de hele vraag.

        **Dit was de reden dat "wat is een ZZS" niets opleverde.** De hele zin ging als
        `zoekTerm` naar de catalogus, en daar matcht niets op. Bovendien kent de catalogus de
        afkorting niet: `term=ZZS` geeft nul treffers, `term=zeer zorgwekkende stof` geeft er
        één. `begrippen.TERMEN` is de lijst die dit lab daar al voor heeft, met per begrip de
        zoekterm die werkelijk werkt — die wordt hier hergebruikt in plaats van een tweede,
        afdrijvende lijst.
        """
        plat = (vraag or "").lower()
        zoektermen = []
        for t in begrippen_mod.TERMEN:
            for haak in (t["id"].replace("_", " "), t["term"].lower(), t["zoekterm"].lower()):
                if len(haak) >= 3 and re.search(r"\b" + re.escape(haak) + r"\b", plat):
                    zoektermen.append(t["zoekterm"])
                    break
        if not zoektermen:
            # Geen bekend begrip: val terug op de vraag zonder vraagwoorden, want een hele zin
            # als zoekterm levert gegarandeerd niets.
            kaal = re.sub(r"^(wat|wie|waar)\s+(is|zijn|betekent|betekenen)\s+(een|de|het)?\s*",
                          "", plat).strip(" ?.")
            zoektermen = [kaal] if 3 <= len(kaal) <= 60 else []
        if not zoektermen:
            return {"reden": "geen term in deze vraag om de Stelselcatalogus mee te bevragen"}
        treffers = []
        for term in dict.fromkeys(zoektermen):
            try:
                for t in _stelselcatalogus().zoek(term)[:3]:
                    treffers.append({
                        "tekst": f"{t.get('term')}: {t.get('definitie')}",
                        "vindplaats": t.get("vindplaats")
                        or "Stelselcatalogus Omgevingswet"})
            except ConnectorError as exc:
                return {"reden": f"de Stelselcatalogus antwoordde niet ({exc})"}
        return {"treffers": treffers[:4], "aantal": len(treffers),
                "gezocht_op": list(dict.fromkeys(zoektermen)),
                "reden": None if treffers else
                         f"de Stelselcatalogus kent geen begrip "
                         f"{', '.join(dict.fromkeys(zoektermen))!r}"}

    def haal_meting(vraag: str, vestiging):
        """De verdichte WKP-meetset: mediaan en maximum per meetpunt en stof."""
        set_ = _toezicht_metingen()
        plat = vraag.lower()
        punten = kmg_metingen.punten(set_)
        # Noemt de vraag een meetpunt, dan alleen dat punt; anders alle Maas-punten, zodat
        # "hoeveel zink wordt er gemeten" ook zonder plaatsnaam iets oplevert.
        gekozen = [p for p in punten if (p.get("naam") or "").lower().split()[0] in plat] or punten
        treffers = []
        for p in gekozen:
            for st in (kmg_metingen.punt(set_, p["code"]) or {}).get("stoffen", []):
                naam = (st.get("naam") or "").lower()
                if naam and naam.split()[0] in plat:
                    treffers.append({
                        "tekst": f"{p['naam']}: {st.get('naam')} mediaan {st.get('mediaan')} "
                                 f"{st.get('eenheid')} (maximum {st.get('maximum')}, "
                                 f"{st.get('aantal')} metingen, hoedanigheid "
                                 f"{st.get('hoedanigheid')})",
                        "vindplaats": f"Waterkwaliteitsportaal, meetjaar "
                                      f"{set_.get('meetjaar', '2025')}, punt {p['code']}"})
        return {"treffers": treffers[:8], "aantal": len(treffers),
                "reden": None if treffers else "geen meting voor deze stof op deze punten in "
                                               "de verdichte set"}

    def haal_norm(vraag: str, vestiging):
        """De KRW-normen, opgezocht via de Aquo-code van de genoemde stof.

        **De normen staan per meetpunt en op Aquo-code, niet op stofnaam** -- een eerdere
        versie zocht op naam en vond daardoor nooit iets. De naam wordt dus eerst opgelost in
        de domeintabel, precies zoals `toerekening.bijdragen` dat doet.
        """
        codes = _vth_stofcodes(vraag)
        if not codes:
            return {"reden": "geen van de genoemde woorden is een parameternaam in de "
                             "Aquo-domeintabel, dus er is geen code om een norm bij te zoeken"}
        normenset = _toezicht_normenset()
        gezien, treffers = set(), []
        for meetpunt, rijen in (normenset.get("normen") or {}).items():
            for rij in rijen:
                if rij.get("parameter") not in codes:
                    continue
                sleutel = (rij.get("parameter"), rij.get("hoedanigheid"),
                           rij.get("grondslag"), rij.get("norm"), rij.get("eenheid"))
                if sleutel in gezien:
                    continue
                gezien.add(sleutel)
                treffers.append({
                    "tekst": f"{codes[rij['parameter']]} ({rij['parameter']}, hoedanigheid "
                             f"{rij.get('hoedanigheid')}): {rij.get('symbool')} "
                             f"{rij.get('norm')} {rij.get('eenheid')} op het "
                             f"{rij.get('grondslag')}, normgroep {rij.get('normgroep')}",
                    "vindplaats": f"KRW-toetsresultaten (IHW), meetjaar {rij.get('meetjaar')}, "
                                  f"o.a. meetpunt {meetpunt}"})
        return {"treffers": treffers[:8], "aantal": len(treffers),
                "reden": None if treffers else
                         f"geen KRW-norm voor {', '.join(codes.values())} in de "
                         "toetsresultaten -- voor PFOA is dat een echt gat in de bron"}

    def haal_stof(vraag: str, vestiging):
        """Stofidentiteit uit de Aquo-domeintabel, plus of de code nog geldig is."""
        codes = _vth_stofcodes(vraag)
        if not codes:
            return {"reden": "geen van de genoemde woorden is een parameternaam in de "
                             "Aquo-domeintabel"}
        ingetrokken = _toezicht_aquo_ref().get("vervallen") or {}
        treffers = []
        for code, naam in codes.items():
            staat = ("ingetrokken -- geen bruikbare sleutel meer"
                     if code in ingetrokken else "geldig")
            treffers.append({"tekst": f"{naam}: Aquo-code {code} ({staat})",
                             "vindplaats": "Aquo-domeintabel Parameter (IHW)"})
        return {"treffers": treffers[:8], "aantal": len(treffers)}

    def haal_regels(vraag: str, vestiging):
        """Regels op een punt, live uit het DSO. Zonder coördinaat is er geen werkingsgebied."""
        if not vestiging:
            return {"reden": "zonder vestiging of coördinaat is er geen werkingsgebied om de "
                             "regels op te bevragen; noem een vestiging uit dit register"}
        bouw = _toezicht_context(vestiging[0])
        rd = next((v.get("rd") for v in (bouw["vestiging"].get("voorschriften") or [])
                   if v.get("rd") and v["rd"][0]), None)
        if not rd:
            return {"reden": "deze vergunning draagt geen bruikbare coördinaat"}
        uit = gebruiksruimte_regels.regels_op_locatie(rd[0], rd[1], live=True)
        if uit.get("status") != "ok":
            return {"reden": f"het DSO antwoordde niet ({uit.get('fout') or uit.get('status')})"}
        regelingen = uit.get("regelingen") or []
        return {"treffers": [{"tekst": f"{r.get('naam') or r.get('titel')} "
                                       f"({r.get('werking') or r.get('type')})".strip(),
                              "vindplaats": "DSO (Ozon), regelingen op dit punt"}
                             for r in regelingen[:6]],
                "aantal": len(regelingen)}

    def haal_web(vraag: str, kandidaten):
        """De open websites uit het bronnenregister, binnen de egress-allowlist.

        `kandidaten` komt uit de doorverwijzing en is dus al op relevantie gerangschikt;
        `webbron.raadpleeg` controleert daarnaast zélf of elke URL in het register staat --
        een tweede slot op dezelfde deur, omdat dit de enige plek in dit lab is waar een
        vrije website wordt opgehaald.
        """
        cache = _config.get("leefomgevinglab", {}).get("cache_dir", "/tmp/llab_cache")
        return vthchat_mod.webbron.raadpleeg(vraag, kandidaten, _vth_bronregister(), cache)

    return vthchat_mod.beantwoord(
        req.vraag, namen=namen,
        halers={"vergunning": haal_vergunning if per_id else None, "graaf": haal_graaf,
                "web": haal_web,
                "kennisbasis": haal_kennisbasis, "begrip": haal_begrip,
                "meting": haal_meting, "norm": haal_norm, "stof": haal_stof,
                "regels": haal_regels},
        bronregister=_vth_bronregister(), llm=llm)


@app.get("/api/vth-config")
def api_vth_config():
    """Alles wat de VTH-agent configureert, afgeleid uit de code en uit het agentbestand.

    Niets hier is getypt: de regels komen uit `vragen.VRAAGREGELS`, de aannames uit
    `aannames.AANNAMES`, de banden uit `aanpak.BANDEN`, de statussen uit `service.STATUSSEN`,
    de signalen uit `toezicht.signalen` en de frontmatter uit `.claude/agents/maas-vth.md`.
    Zelfde regel als `/onderwater`: een pagina die beweringen doet over andere code moet ze
    afleiden, anders gaat zij liegen zodra die code schuift.

    `TOEZICHT_AGENTS_PAD` gaat mee omdat de kennis die deze agent op 5 december 2026 kreeg in
    het `kennis:`-blok van één agent staat -- dezelfde YAML die de runner leest, zodat "deze
    agent weet dit" uit zijn eigen configuratie komt en niet uit een kopie op deze pagina."""
    return vthconfig_mod.configuratie(_AGENTPROFIEL_PAD, _vth_bronregister(),
                                      TOEZICHT_AGENTS_PAD)


@app.get("/api/toezicht/dossier")
def api_toezicht_dossier(vestiging: str):
    """Draait de standaardpijplijn (`lees_vergunning` -> `bepaal_signalen` ->
    `stel_dossier_samen` -> `leg_signalen_uit`) echt, met alle vijf contextsleutels bekabeld die
    de tien regels samen nodig hebben -- niet meer alleen `stoffen_met_norm`. Geen taalmodel hier
    (`llm=None`), zelfde reden als altijd: de deterministische treffers zijn al genoeg, en de
    pagina mag niet wachten op een externe aanroep naar het lokale model.

    `vestiging` is de `id` die `api_toezicht_vestigingen` teruggaf (`toezicht_register.
    identiteiten`), niet de rauwe `locatiecode` -- zie de moduledocstring van `register.py`.

    **De drie werkelijkheidssignalen krijgen hier voor het eerst een echte context** (plan,
    §"Wat je bouwt"), via `toezicht.context`:

    - `gemeten_codes` -- uit `scripts/21_fetch_wkp_gemeten_codes.py` (`_toezicht_gemeten_codes`),
      niet uit de drie-stoffen-waardenset: die zou bijna elke andere stof onterecht "nooit
      gemeten" noemen.
    - `waterlichaam` -- van déze vestiging, afgeleid uit haar eigen coördinaat
      (`toezicht_context.waterlichaam_van_vestiging`, hergebruikt `kmg_service.
      _waterlichaam_per_vergunning`).
    - `overschrijdingen` -- elke gemeten stof op elk meetpunt getoetst tegen haar norm
      (`toezicht_context.toetsing`/`overschrijdingen`, via `kmg.doelen.toets`); dezelfde tabel
      levert ook de metingensectie van de pagina (`toezicht_context.metingen_bij_waterlichaam`).
    - `register_codes` -- `toezicht_aquo.register_codes` over het **hele** register, elke
      vestiging eerst zelf verrijkt met `aquo_ref` (`stof_buiten_register` gaat over het register
      als geheel, niet over déze ene vestiging).
    - `stoffen_met_norm` -- ongewijzigd, `graaf.stoffen_met_norm(normenset)`.

    `dossier()` zet elke resterende ontbrekende contextsleutel zelf om in een expliciet
    voorbehoud (`d["voorbehouden"]`) -- een gat is hier een signaal, geen gebrek dat verstopt
    moet worden. Het antwoord wordt daarna door `toezicht_weergave.werkelijkheid_dossier`
    gefilterd naar de drie werkelijkheidssignalen en aangevuld met de wasstraat-uitkomst en de
    metingen (zie die module)."""
    bouw = _toezicht_context(vestiging)
    v, owl_id, wl_reden = bouw["vestiging"], bouw["waterlichaam"], bouw["waterlichaam_reden"]
    getoetst = bouw["getoetst"]

    crew = toezicht_runner.laad(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
    log = toezicht_runlog.Runlog()
    invoer = {
        "vestiging": v,
        "context": bouw["context"],
        "aquo_ref": bouw["aquo_ref"],
        "normenset": bouw["normenset"],
        "stelselcatalogus": _stelselcatalogus(),
    }
    staat = crew.draai(invoer, llm=None, runlog=log)
    volledig = dict(staat["dossier"])
    # Zelfde correctie als altijd: `dossier()` zet zelf al een `runlog`-sleutel, maar dat is een
    # foto vóór haar eigen stap en vóór de uitlegger erna. Vervang `stappen` door de volledige,
    # echte log; `uitgezet` komt uit `dossier()` zelf.
    bestaand_runlog = volledig.get("runlog") or {}
    volledig["runlog"] = {"uitgezet": bestaand_runlog.get("uitgezet", []),
                           "stappen": log.als_gegeven()}

    metingen_rijen = toezicht_context.metingen_bij_waterlichaam(getoetst, owl_id)
    dossier_uit = toezicht_weergave.werkelijkheid_dossier(
        volledig, waterlichaam=owl_id, waterlichaam_reden=wl_reden,
        metingen_rijen=metingen_rijen)
    # De agents die in DEZE run echt hebben gedraaid, met hun uitleg uit `agents.yaml`. De
    # runlog is de bron, niet de configuratie: zes agents staan erin, vier draaien hier, en
    # `vraagsteller`/`terugkoppelaar` hebben geen taak. `/wasstraat` toont de configuratie (wat
    # mág), deze pagina alleen wat werkelijk is gebeurd -- zie `pijplijn.gedraaide_agents`.
    dossier_uit["agents_gedraaid"] = toezicht_pijplijn.gedraaide_agents(
        dossier_uit["runlog"]["stappen"], TOEZICHT_AGENTS_PAD)
    return dossier_uit


# -- /api/toezicht/vraag: de bevraagbare laag over de toezichtgraaf -----------------------------
#
# De brug tussen de twee lezers. `/wasstraat` en `/toezicht` tonen elk hun eigen helft van
# dezelfde regelset; een vraag kan ze combineren ("welke vergunningen hebben een papierbevinding
# én een meting boven de norm"). Dat werkt alleen omdat `graaf.bouw` sinds deze taak ook de
# signalen als `t:Signaal` opneemt, met `t:laag` en `t:rol` als de twee assen.
#
# **Dit is de eerste plek in deze twee pagina's waar werkelijk een taalmodel draait.** Beide
# dossierroutes geven `llm=None` door en hun runlog meldt dat ook; die blijven zoals ze zijn. De
# `vraagsteller` is de agent die hier wél een model krijgt -- precies de agent die op
# `/onderwater` tot nu toe als "geen taak in de pijplijn" stond.
#
# De graaf wordt gecachet omdat hij duur is om te bouwen: niet de triples (0,5 s voor ~18.000),
# maar het waterlichaam per vergunning, dat uit de coördinaat van elke vergunning wordt opgezocht
# (~8 s over 62 vergunningen, al parallel en ontdubbeld in `kmg_service`). Zonder cache zou elke
# vraag die rekening opnieuw betalen.
_TOEZICHTGRAAF: dict = {"graaf": None, "gebouwd_op": 0.0, "bron": None, "telling": {}}
_TOEZICHTGRAAF_TTL_S = 86400


def _toezicht_graaf_cfg() -> dict:
    """Waar de opgebouwde graaf staat en vanaf welke ouderdom de pagina erover klaagt."""
    cfg = _config.get("leefomgevinglab", {}).get("toezicht", {})
    return {"pad": cfg.get("graaf_pad", ""),
            "max_ouderdom_s": float(cfg.get("graaf_max_ouderdom_dagen", 7)) * 86400}


def _bouw_toezicht_graaf_live():
    """De graaf live uit de bronnen, via de gedeelde bouwer die `scripts/22` ook gebruikt.

    Deze functie haalt alleen de bronnen op; het bouwen zelf staat in
    `toezicht.graafbouw` -- zodat het bestand op schijf niet stil een andere graaf kan zijn dan
    deze route in het geheugen heeft."""
    register = _toezicht_register()
    aquo_ref = _toezicht_aquo_ref()
    normenset = _toezicht_normenset()
    getoetst = toezicht_context.toetsing(
        kmg_metingen.punten(_toezicht_metingen()), _toezicht_doelenset(), normenset)

    def per_vergunning(reg):
        per_sleutel, _redenen = kmg_service._waterlichaam_per_vergunning(reg, True)
        uit = {}
        for i, post in enumerate(reg):
            sleutel = kmg_toerekening.sleutel_post(post, i)
            if sleutel in per_sleutel:
                uit[(post.get("kenmerk"), post.get("locatiecode"))] = per_sleutel[sleutel]
        return uit

    return toezicht_graafbouw.bouw_met_telling(
        register=register, metingen=_toezicht_metingen(), normen=normenset, aquo_ref=aquo_ref,
        overschrijdingen=toezicht_context.overschrijdingen(getoetst),
        gemeten_codes=_toezicht_gemeten_codes(),
        stoffen_met_norm=toezicht_graaf.stoffen_met_norm(normenset),
        waterlichaam_per_vergunning=per_vergunning)


def _toezicht_graaf(nu=None):
    """De register-brede toezichtgraaf, in drie trappen: geheugen, bestand, live.

    **Waarom een bestand de voorkeur heeft.** De vergunningen wijzigen zelden, en een opgebouwd
    bestand (`scripts/22_bouw_toezichtgraaf.py`) draagt een datum. Daarmee is een antwoord
    herleidbaar tot een versie van het register, en blijft de vraagweg werken als de Atlas
    onbereikbaar is -- de live-bouw heeft de Atlas plus een coördinaatopzoeking per vergunning
    nodig. De tijdwinst is bijzaak en is nagemeten: inlezen ~4 s tegen ~9 s live bouwen, op een
    vraag die ~10 s aan het taalmodel besteedt.

    **Verouderen mag niet stil gebeuren.** Een oud bestand wordt wél gebruikt (beter een
    herleidbaar antwoord van vorige week dan geen antwoord), maar `meta["verouderd"]` gaat aan en
    de pagina zegt het luid. Stil verouderen is het faalpatroon dat dit lab het meeste heeft
    gekost."""
    nu = nu if nu is not None else time.time()
    if (_TOEZICHTGRAAF["graaf"] is not None
            and nu - _TOEZICHTGRAAF["gebouwd_op"] < _TOEZICHTGRAAF_TTL_S):
        return _TOEZICHTGRAAF["graaf"], _graaf_meta(nu)

    cfg = _toezicht_graaf_cfg()
    pad = Path(cfg["pad"]) if cfg["pad"] else None
    if pad is not None and pad.exists():
        graaf = ld_store.load_graph(str(pad.parent), naam=pad.name)
        if graaf is not None and len(graaf):
            _TOEZICHTGRAAF.update({
                "graaf": graaf, "gebouwd_op": pad.stat().st_mtime, "bron": "bestand",
                "telling": toezicht_graafbouw.telling(graaf)})
            return graaf, _graaf_meta(nu)

    graaf, telling = _bouw_toezicht_graaf_live()
    _TOEZICHTGRAAF.update({"graaf": graaf, "gebouwd_op": nu, "bron": "live",
                            "telling": telling})
    return graaf, _graaf_meta(nu)


def _graaf_meta(nu=None) -> dict:
    """Wat de pagina over de graaf mag vertellen: waar hij vandaan komt, van wanneer hij is, en
    of hij oud is. Afgeleid, niet getypt -- de telling komt uit de graaf zelf."""
    nu = nu if nu is not None else time.time()
    gebouwd_op = _TOEZICHTGRAAF["gebouwd_op"]
    cfg = _toezicht_graaf_cfg()
    ouderdom_s = max(0.0, nu - gebouwd_op) if gebouwd_op else None
    return {
        **_TOEZICHTGRAAF["telling"],
        "bron": _TOEZICHTGRAAF["bron"],
        "gebouwd_op": gebouwd_op,
        "ouderdom_dagen": round(ouderdom_s / 86400, 1) if ouderdom_s is not None else None,
        "verouderd": bool(ouderdom_s is not None and ouderdom_s > cfg["max_ouderdom_s"]),
        "max_ouderdom_dagen": round(cfg["max_ouderdom_s"] / 86400, 1),
        "opnieuw_bouwen": "scripts/22_bouw_toezichtgraaf.py",
    }


class ToezichtVraagRequest(BaseModel):
    vraag: str


@app.post("/api/toezicht/vraag")
def api_toezicht_vraag(req: ToezichtVraagRequest):
    """Een vrije vraag over de toezichtgraaf: NL -> SPARQL -> **validatie** -> uitvoering.

    De validatie is niet-optioneel en strenger dan haar SQL-tegenhanger op `/afval`: alleen
    SELECT en ASK, een verplichte `LIMIT`, een te grote `LIMIT` geweigerd in plaats van
    herschreven, en geen `SERVICE`- of `FROM`-clause -- alles via de SPARQL-parseboom en niet via
    een patroon op tekst (zie `toezicht.vraag`). De uitgevoerde query gaat mee in het antwoord,
    zodat wat de lezer ziet letterlijk is wat er is uitgevoerd.

    Dit is een POST omdat er een vraag in de body gaat, niet omdat er iets wordt opgeslagen: de
    graaf is in het geheugen en wordt niet door een vraag gewijzigd. De read-only belofte van
    `/wasstraat` en `/toezicht` blijft dus staan."""
    if not (req.vraag or "").strip():
        raise HTTPException(status_code=422, detail="vraag mag niet leeg zijn")
    try:
        graaf, meta = _toezicht_graaf()
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    cfg = _llm_cfg()
    llm = toezicht_vraag.taalmodel(cfg["llm_base_url"], cfg["model"], cfg["timeout_s"])
    # Via de agent, niet om hem heen. `vraagsteller` heeft geen taak in `tasks.yaml` -- zijn werk
    # is een losse actie -- maar die actie loopt wél door dezelfde drie poorten als een
    # pijplijnstap: de tool komt uit zijn eigen `tools`-lijst, het taalmodel door de §4.4-grens
    # (geen `llm`-sleutel in de configuratie = geen model, ook hier), en de stap komt in de
    # runlog met `llm` op gebruik. Zou deze route `vraag.stel` rechtstreeks aanroepen, dan deed
    # zij het werk van een agent achter zijn rug om en bepaalde `agents.yaml` voor dit pad niets.
    crew = toezicht_runner.laad(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
    log = toezicht_runlog.Runlog()
    updates = crew.los_uitvoeren("vraagsteller", "vraag_stellen",
                                  {"vraag": req.vraag, "graaf": graaf}, llm=llm, runlog=log)
    uit = updates.get("antwoord") or {}
    stappen = log.als_gegeven()
    return {**uit, "graaf": meta, "runlog": {"uitgezet": [], "stappen": stappen},
            "agents_gedraaid": toezicht_pijplijn.gedraaide_agents(stappen,
                                                                   TOEZICHT_AGENTS_PAD)}


# -- /wasstraat: de papierbevindingen op het Maas-lozingenregister -------------------------------
#
# Splitsing van `/toezicht` (plan: `docs/superpowers/plans/2026-11-14-wasstraat-en-toezicht-
# splitsen.md`): zelfde register, zelfde standaardpijplijn, andere lezer. Deze route draait de
# pijplijn opnieuw in plaats van de uitkomst van `api_toezicht_dossier` te hergebruiken -- beide
# routes mogen onafhankelijk van elkaar blijven werken als de een ooit verandert, en `/toezicht`
# blijft daarmee letterlijk ongewijzigd (zie de taakbrief: "zorg alleen dat je wijziging aan
# signalen.py hem niet breekt"). Het echte hergebruik zit in `wasstraat_dossier_mod.
# papier_dossier()`, die op het volledige dossier van `toezicht.dossier.dossier()` filtert in
# plaats van er een tweede samensteller naast te zetten.

@app.get("/wasstraat", response_class=HTMLResponse)
def wasstraat_page():
    """Papierdossier voor de vergunningverlener op het Maas-lozingenregister: niet waar een
    toezichthouder moet gaan kijken, maar wat er aan de vergunning zelf moet rechtkomen."""
    return _waterpagina("wasstraat.html", "wasstraat")


@app.get("/api/wasstraat/pijplijn")
def api_wasstraat_pijplijn():
    """De configuratie van de ene, gedeelde pijplijn die ook `/toezicht` draait -- sinds de
    herbouw van `/toezicht` is dit de enige route die haar toont (die pagina liet haar eigen
    `/api/toezicht/pijplijn` en agententabel vervallen, zie `geluidsmeter.api.toezicht_page`).
    Geen crew gestart, geen validatie (R4): de pagina moet de configuratie kunnen tonen zonder
    het proces uit te voeren."""
    gegeven = toezicht_pijplijn.als_gegeven(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
    # Afgekort tot de laatste twee padsegmenten (eindreview, kleinere bevinding 7): hier stond
    # het absolute serverpad (`/mnt/nvme/workspaces/.../config/agents.yaml`) op een publiek
    # eindpunt. De pagina kortte het al af, de API niet -- en de volgende lezer van deze API
    # hoeft die afkorting dan niet opnieuw te bedenken.
    bron_kort = "/".join(TOEZICHT_AGENTS_PAD.split(os.sep)[-2:])
    return {**gegeven, "bron": bron_kort}


@app.get("/api/wasstraat/vestigingen")
def api_wasstraat_vestigingen():
    """Dezelfde vestigingenlijst als `/api/toezicht/vestigingen`, op dezelfde manier
    geïdentificeerd (`toezicht_register.identiteiten`, want `locatiecode` alleen is geen unieke
    sleutel -- zie die module)."""
    try:
        register = _toezicht_register()
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    ids = toezicht_register.identiteiten(register)
    return [{"id": i, "locatiecode": v.get("locatiecode"), "naam": v.get("naam"),
             "plaats": v.get("plaats"), "kenmerk": v.get("kenmerk")}
            for i, v in zip(ids, register)]


@app.get("/api/wasstraat/dossier")
def api_wasstraat_dossier(vergunning: str):
    """Draait de standaardpijplijn echt (`lees_vergunning` -> `bepaal_signalen` ->
    `stel_dossier_samen` -> `leg_signalen_uit`), met dezelfde drie bronnen voor de uitlegger als
    `/api/toezicht/dossier` -- en filtert de uitkomst daarna naar de zeven papiersignalen
    (`wasstraat_dossier_mod.papier_dossier`). Geen taalmodel hier (`llm=None`): dezelfde reden als
    bij `/toezicht` -- de deterministische treffers uit de drie bronnen zijn al genoeg, en de
    pagina mag niet op het lokale model wachten.

    `vergunning` is de `id` die `api_wasstraat_vestigingen` teruggaf, niet de rauwe
    `locatiecode` -- zelfde reden als bij `/toezicht` (zie `toezicht_register.identiteiten`)."""
    try:
        register = _toezicht_register()
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    ids = toezicht_register.identiteiten(register)
    v = next((p for i, p in zip(ids, register) if i == vergunning), None)
    if v is None:
        raise HTTPException(status_code=404, detail=f"onbekende vergunning: {vergunning}")

    crew = toezicht_runner.laad(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD)
    log = toezicht_runlog.Runlog()
    normenset = _toezicht_normenset()
    invoer = {
        "vestiging": v,
        "context": {"stoffen_met_norm": toezicht_graaf.stoffen_met_norm(normenset)},
        "aquo_ref": _toezicht_aquo_ref(),
        "normenset": normenset,
        "stelselcatalogus": _stelselcatalogus(),
    }
    staat = crew.draai(invoer, llm=None, runlog=log)
    volledig = dict(staat["dossier"])
    # Zelfde correctie als `api_toezicht_dossier`: `dossier()` zet zelf al een `runlog`-sleutel,
    # maar dat is een foto vóór haar eigen stap en vóór de uitlegger erna. Vervang `stappen` door
    # de volledige, echte log; `uitgezet` komt uit `dossier()` zelf.
    bestaand_runlog = volledig.get("runlog") or {}
    volledig["runlog"] = {"uitgezet": bestaand_runlog.get("uitgezet", []),
                           "stappen": log.als_gegeven()}
    return wasstraat_dossier_mod.papier_dossier(volledig)


# -- /onderwater: de technische anatomie van de twee signaalpagina's ----------------------------
#
# Deze pagina bestaat omdat in dit lab de gegevensherkomst zichtbaar is en de bewerking niet. Zij
# beweert dingen over andere code, en dat maakt haar een bijzonder soort pagina: een anatomie die
# haar getallen intypt gaat liegen zodra de code verschuift, en de lezer heeft niets anders om
# dat tegen te houden. `usecases/onderwater.py` leidt daarom alles af -- zie die moduledocstring.

@app.get("/onderwater", response_class=HTMLResponse)
def onderwater_page():
    """Wat er onder water gebeurt bij `/wasstraat` en `/toezicht`: de regels met hun drempels, de
    agents en taken, de taalmodelgrens, de bronnen en de configuratiesleutels."""
    return _waterpagina("onderwater.html", "onderwater")


@app.get("/api/onderwater/waterdossier")
def api_onderwater_waterdossier():
    """Het informatiemodel en de twee grafen van het waterdossier.

    **Apart eindpunt, en met opzet.** `/api/onderwater` is nu instant: het leest YAML en
    constanten. Deze sectie heeft bronnen nodig -- de Aquo-domeintabel voor de stoffengraaf, en
    voor de toezichtgraaf een bestand van 2,4 MB of een live bouw van ~9 s. Dat in de
    hoofdanatomie trekken zou de hele pagina laten wachten op iets wat onderaan staat.

    **De toezichtgraaf wordt hier niet geláden.** Alleen als hij al in het geheugen zit, gaan zijn
    tellingen mee; anders staat de sectie er met `nog_niet_geteld` aan. Een uitlegpagina mag geen
    graaf van 73.000 triples opbouwen omdat iemand haar opent -- dan is zij zelf het probleem dat
    zij beschrijft. Wie de cijfers wil, stelt een vraag op `/toezicht`; dan is de graaf warm."""
    kmg = _config.get("leefomgevinglab", {}).get("kmg", {})
    try:
        stoffen = stoffengraaf_mod.bouw(kmg.get("aquo_csv_pad"))
    except Exception as exc:                        # noqa: BLE001 -- bron mag wegvallen
        stoffen = None
        _ = exc
    # Niet `_toezicht_graaf()`: dat zou hem bouwen. Alleen wat er al staat.
    toezicht_telling = _TOEZICHTGRAAF["telling"] or None
    return {**onderwater_mod.waterdossier(stoffengraaf=stoffen,
                                           toezichtgraaf=toezicht_telling),
            "graaf_bron": _TOEZICHTGRAAF["bron"]}


@app.get("/api/onderwater")
def api_onderwater():
    """De hele anatomie in één gegeven. Leest dezelfde YAML als de runner en dezelfde
    configuratie als de twee dossierroutes -- geen tweede bron, want dan kon deze pagina iets
    anders vertellen dan er gebeurt.

    `_config` is de volledige geladen configuratie, maar `onderwater.CONFIGSLEUTELS` is een
    **witte lijst**: `core/config.yaml` draagt ook een `submit_token` en api-headernamen, en een
    publieke pagina die een hele sectie uitklapt neemt die mee."""
    return onderwater_mod.anatomie(TOEZICHT_AGENTS_PAD, TOEZICHT_TASKS_PAD, _config)


@app.get("/water", response_class=HTMLResponse)
def water_page():
    """Het waterdossier: één ingang voor wat over vier tabs verspreid stond."""
    return _waterpagina("water.html", "overzicht")


@app.get("/api/water/hub")
def api_water_hub():
    """De leden, gedeelde lijnen, dekking en Atlas-positionering van het waterdossier."""
    return water_hub_mod.overzicht()


@app.get("/api/lozing/architectuur")
def api_lozing_architectuur():
    """Doelarchitectuur voor één directe lozing op een rijkswater."""
    return lozing_mod.architectuur()


@app.get("/api/lozing/keten")
def api_lozing_keten(live: int = 1, straal: int = 1000):
    """Doorloop de lozingsketen op de synthetische casus; live bevraagt RWS-KRW en PDOK."""
    straal_m = max(100, min(int(straal), 5000))
    return lozing_keten_motor.run_keten(live=bool(live), straal_m=straal_m)


@app.get("/api/dvth/architectuur")
def api_dvth_architectuur():
    """Doelarchitectuur D-VTH voor één MBA Seveso: componenten, koppelvlakken, keten en roadmap."""
    return dvth_mod.architectuur()


@app.get("/api/dvth/keten")
def api_dvth_keten(live: int = 1, straal: int = 1000):
    """Doorloop de D-VTH-keten op de synthetische Seveso-casus.

    live=1 bevraagt de echte REV-WFS en BAG rond het RD-punt; live=0 slaat dat over.
    De straal is begrensd zodat de publieke bronnen niet onbeperkt bevraagd worden.
    """
    straal_m = max(100, min(int(straal), 5000))
    return dvth_keten_motor.run_keten(live=bool(live), straal_m=straal_m)


@app.get("/api/vth/bronnen")
def api_vth_bronnen():
    """Bronnenlandschap gemapt op de kern-objecttypen van het Cim-VTH-Flo."""
    return vth_bronnen_mod.catalogus()


@app.get("/api/vth/bronnen/check")
async def api_vth_bronnen_check():
    """Roep de endpoints van de catalogus live aan — maakt open/gesloten verifieerbaar."""
    res = await vth_bronnen_mod.check_endpoints()
    return {"gecontroleerd_op": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "resultaat": res}


@app.get("/health")
def health():
    return {"status": "ok", "project": "geluidsmeter", "ts": datetime.now(timezone.utc).isoformat()}


@app.get("/latest")
def latest():
    feature = _latest_feature()
    if not feature:
        return JSONResponse({"error": "geen data vandaag"}, status_code=404)
    return feature


@app.get("/metadata")
def metadata():
    return {
        "project": _config.get("project", {}),
        "measurement": {k: v for k, v in _config.get("measurement", {}).items() if k != "device_name"},
        "api_port": _config.get("api", {}).get("port", 8792),
    }


@app.get("/summary")
def summary():
    """Dagprofiel + laatste meting voor dashboard."""
    processed_dir = Path(_config["outputs"]["processed_dir"])
    today = datetime.now(timezone.utc).strftime("%Y%m%d")

    profile_path = processed_dir / f"daily_profile_{today}.json"
    profile = json.loads(profile_path.read_text()) if profile_path.exists() else {}

    offset = _config.get("measurement", {}).get("calibration_offset_db", 0)
    feature = _latest_feature()
    rms_dba = None
    if feature:
        rms_dba = round(feature["rms_dbfs"] + offset, 1)

    raw_dir = Path(_config["outputs"]["raw_features_dir"])
    history = []
    for fp in sorted(raw_dir.glob("sound_features_*.jsonl"))[-7:]:
        with open(fp) as f:
            for line in f:
                row = json.loads(line)
                history.append({"ts": row["ts"], "rms_dbfs": row["rms_dbfs"],
                                 "dba_est": round(row["rms_dbfs"] + offset, 1)})

    loc = load_private_location(_config)
    precision_m = _config.get("location", {}).get("public_location_precision_m", 100)
    pub_lat, pub_lon = _round_location(loc["lat"], loc["lon"], precision_m)

    rivm_lden = None
    rivm_path = Path(_config["outputs"]["external_dir"]) / "rivm" / "geluid_buurt.geojson"
    if rivm_path.exists():
        rivm_gdf = gpd.read_file(rivm_path)
        rivm_lden = get_rivm_lden(ShapelyPoint(loc["lon"], loc["lat"]), rivm_gdf)

    return {
        "today": today,
        "rms_dba_latest": rms_dba,
        "calibration_offset_db": offset,
        "calibrated": offset != 0,
        "profile": profile,
        "history": history[-10080:],
        "norm_lden": 48,
        "norm_lnight": 43,
        "rivm_lden": rivm_lden,
        "location": {"lat": pub_lat, "lon": pub_lon, "precision_m": precision_m},
    }


@app.get("/api/locations")
def api_locations():
    offset = _config.get("measurement", {}).get("calibration_offset_db", 0)
    feature = _latest_feature()
    # Zonder kalibratie (offset=0) is rms_dbfs negatief — niet vergelijkbaar met norm in dB(A)
    calibrated = offset != 0
    rms_dba = round(feature["rms_dbfs"] + offset, 1) if (feature and calibrated) else None

    loc = load_private_location(_config)
    precision_m = _config.get("location", {}).get("public_location_precision_m", 100)
    pub_lat, pub_lon = _round_location(loc["lat"], loc["lon"], precision_m)

    rivm_lden = None
    rivm_path = Path(_config["outputs"]["external_dir"]) / "rivm" / "geluid_buurt.geojson"
    if rivm_path.exists():
        rivm_gdf = gpd.read_file(rivm_path)
        rivm_lden = get_rivm_lden(ShapelyPoint(loc["lon"], loc["lat"]), rivm_gdf)

    return [_location_entry(_config, pub_lat, pub_lon, rms_dba, rivm_lden)] + _mobile_location_entries(rivm_gdf if rivm_path.exists() else None)


@app.post("/api/submit", status_code=201)
def api_submit(
    submission: MobileSubmission,
    authorization: str | None = Header(default=None),
):
    submit_token = _config.get("mobile", {}).get("submit_token", "")
    if not submit_token or authorization != f"Bearer {submit_token}":
        raise HTTPException(status_code=401, detail="Ongeldige token")

    record = {
        "id": str(uuid.uuid4()),
        "ts": datetime.now(timezone.utc).isoformat(),
        "lat": submission.lat,
        "lon": submission.lon,
        "naam": submission.naam,
        "dba": submission.dba,
        "source": "mobile",
        "kwaliteit": _config.get("project", {}).get(
            "quality_label", "prototype_indicatief_niet_juridisch"
        ),
    }

    fp = Path(_config["mobile"]["measurements_file"])
    fp.parent.mkdir(parents=True, exist_ok=True)
    with open(fp, "a") as f:
        f.write(json.dumps(record) + "\n")

    return {"id": record["id"], "accepted": True}


@app.get("/geodata/rivm")
def geodata_rivm():
    p = Path(_config["outputs"]["external_dir"]) / "rivm" / "geluid_buurt.geojson"
    if not p.exists():
        return JSONResponse({"type": "FeatureCollection", "features": []})
    return JSONResponse(json.loads(p.read_text()))


@app.get("/geodata/nwb")
def geodata_nwb():
    p = Path(_config["outputs"]["external_dir"]) / "atlas" / "nwb_wegvakken.geojson"
    if not p.exists():
        return JSONResponse({"type": "FeatureCollection", "features": []})
    return JSONResponse(json.loads(p.read_text()))


@app.get("/geodata/bgt")
def geodata_bgt():
    p = Path(_config["outputs"]["external_dir"]) / "bgt" / "bgt_wegdeel.geojson"
    if not p.exists():
        return JSONResponse({"type": "FeatureCollection", "features": []})
    return JSONResponse(json.loads(p.read_text()))


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return (_static_dir / "dashboard.html").read_text()


@app.get("/public", response_class=HTMLResponse)
def public_page():
    return (_static_dir / "public.html").read_text()


@app.get("/meten", response_class=HTMLResponse)
def meten_page():
    return (_static_dir / "meten.html").read_text()


def _rev_connector() -> RevConnector:
    ll = _config.get("leefomgevinglab", {})
    rev = ll.get("rev", {})
    return RevConnector(
        base_url=rev.get("ogc_base_url", ""),
        collections=rev.get("collections", []),
        max_features=rev.get("max_features", 500),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
    )


@app.get("/api/rev/features")
def api_rev_features(bbox: str):
    try:
        return _rev_connector().features(bbox)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


class DuidingRequest(BaseModel):
    properties: dict


@app.post("/api/duiding")
def api_duiding(req: DuidingRequest):
    ll = _config.get("leefomgevinglab", {})
    llm = ll.get("llm", {})
    try:
        return rev_service.duiding(
            req.properties,
            llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
            model=llm.get("model", "qwen2.5-32b"),
            timeout_s=llm.get("timeout_s", 60),
        )
    except ConnectorError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/viewer", response_class=HTMLResponse)
def viewer_page():
    viewer_html = Path(__file__).parent.parent / "viewer" / "static" / "viewer.html"
    return viewer_html.read_text()


def _dso_env_key(env: str) -> str | None:
    """Productie- of pre-key uit .env op basis van de gekozen omgeving."""
    return os.environ.get("DSO_API_KEY_PROD") if env == "prod" else os.environ.get("DSO_API_KEY")


def _dso_base_url(dso: dict, endpoint: str, env: str) -> str:
    """Base-URL voor een endpoint (zoek|rtr|uitvoeren) in de gekozen omgeving (pre|prod)."""
    return dso.get(env, {}).get(f"{endpoint}_base_url", "")


def _zoek_connector() -> ZoekConnector:
    ll = _config.get("leefomgevinglab", {})
    dso = ll.get("dso", {})
    env = dso.get("zoek_env", "pre")
    return ZoekConnector(
        base_url=_dso_base_url(dso, "zoek", env),
        api_key=_dso_env_key(env),
        api_key_header=dso.get("api_key_header", "x-api-key"),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
    )


def _dso_connector() -> DsoConnector:
    ll = _config.get("leefomgevinglab", {})
    dso = ll.get("dso", {})
    rtr_env = dso.get("rtr_env", "pre")
    uitv_env = dso.get("uitvoeren_env", "pre")
    return DsoConnector(
        rtr_base_url=_dso_base_url(dso, "rtr", rtr_env),
        uitvoeren_base_url=_dso_base_url(dso, "uitvoeren", uitv_env),
        rtr_api_key=_dso_env_key(rtr_env),
        uitvoeren_api_key=_dso_env_key(uitv_env),
        api_key_header=dso.get("api_key_header", "x-api-key"),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
    )


def _ozon_connector() -> OzonConnector:
    ll = _config.get("leefomgevinglab", {})
    ozon = ll.get("ozon", {})
    env = ozon.get("environment", "pre")
    return OzonConnector(
        base_url=ozon.get(env, {}).get("base_url", ""),
        api_key=_dso_env_key(env),
        api_key_header=ozon.get("api_key_header", "x-api-key"),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
    )


def _ev_connector() -> ExterneVeiligheidConnector:
    ll = _config.get("leefomgevinglab", {})
    ev = ll.get("externe_veiligheid", {})
    return ExterneVeiligheidConnector(
        wfs_url=ev.get("wfs_url", ""),
        cache_dir=ll.get("cache_dir", "/tmp/llab_cache"),
    )


def _llm_cfg() -> dict:
    llm = _config.get("leefomgevinglab", {}).get("llm", {})
    return {
        "llm_base_url": llm.get("base_url", "http://localhost:8080/v1"),
        "model": llm.get("model", "qwen2.5-32b"),
        "timeout_s": llm.get("timeout_s", 60),
    }


class RegelsRequest(BaseModel):
    activiteit: str
    locatie: dict | None = None


@app.post("/api/regels")
def api_regels(req: RegelsRequest):
    if not req.locatie or "lat" not in req.locatie or "lon" not in req.locatie:
        raise HTTPException(status_code=422, detail="locatie met lat en lon is verplicht")
    return vergunningen_service.regels_opzoeken(
        req.activiteit, req.locatie, _zoek_connector(), _dso_connector(), _llm_cfg()
    )


def _rag_embed_fn():
    rag = _config.get("leefomgevinglab", {}).get("rag", {})
    emb = rag.get("embed", {})
    return partial(embed_texts, base_url=emb.get("base_url", ""), model=emb.get("model", ""))


def _rag_store():
    rag = _config.get("leefomgevinglab", {}).get("rag", {})
    try:
        return VectorStore.load(rag.get("store_dir", ""))
    except FileNotFoundError:
        return None


class ChatRequest(BaseModel):
    vraag: str
    locatie: dict | None = None


@app.post("/api/chat")
def api_chat(req: ChatRequest):
    store = _rag_store()
    if store is None:
        return {
            "vraag": req.vraag, "antwoord": None, "bronnen": [], "regels": None, "omgevingsplan": None,
            "externe_veiligheid": None,
            "onzekerheid": True, "disclaimer": chatbot.DISCLAIMER, "vangnet": chatbot.VANGNET,
            "beschikbaar": False,
        }
    rag = _config.get("leefomgevinglab", {}).get("rag", {})
    llm = _config.get("leefomgevinglab", {}).get("llm", {})
    ozon_cfg = _config.get("leefomgevinglab", {}).get("ozon", {})

    def regels_fn(vraag: str, locatie: dict) -> dict:
        activiteit = vergunningen_resolver.extract_activiteit(
            vraag, llm.get("base_url", "http://localhost:8080/v1"),
            llm.get("model", "qwen2.5-32b"), llm.get("timeout_s", 60),
        )
        return vergunningen_service.regels_opzoeken(
            activiteit, locatie, _zoek_connector(), _dso_connector(), _llm_cfg()
        )

    def omgevingsplan_fn(locatie: dict):
        return omgevingsplan_mod.omgevingsplan_op_locatie(
            locatie, _ozon_connector(),
            max_regelingen=ozon_cfg.get("max_regelingen", 3),
            max_regelteksten=ozon_cfg.get("max_regelteksten", 5),
        )

    ev_cfg = _config.get("leefomgevinglab", {}).get("externe_veiligheid", {})

    def ev_fn(locatie: dict):
        return externe_veiligheid_mod.check_aandachtsgebieden(
            locatie, _ev_connector(), ev_cfg.get("lagen", {}), max_n=ev_cfg.get("max_features", 5))

    return chatbot.beantwoord(
        req.vraag, store, _rag_embed_fn(),
        llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
        model=llm.get("model", "qwen2.5-32b"),
        top_k=rag.get("top_k", 4), timeout_s=llm.get("timeout_s", 60),
        locatie=req.locatie, regels_fn=regels_fn, omgevingsplan_fn=omgevingsplan_fn,
        ev_fn=ev_fn,
    )


# -- Kennisbasis leefomgeving -------------------------------------------------------------------

@app.get("/kennisbasis", response_class=HTMLResponse)
def kennisbasis_page():
    """De kennisbasis leefomgeving, eerste dossier: **bevindingen VTH**.

    Vier openbare rapporten uit 2026 als één samenhangend dossier, met per bevinding een
    letterlijk citaat en de pagina waar het staat. De plaat eronder is de maquette van
    `/maquette`: elk blokje van het eindbeeld krijgt hier de bevindingen die erop van toepassing
    zijn, zodat "wat betekent dat blokje" een antwoord uit een rapport krijgt in plaats van een
    architectuurdefinitie."""
    return (Path(__file__).parent.parent / "static" / "kennisbasis.html").read_text()


@app.get("/api/kennisbasis")
def api_kennisbasis():
    """Het hele dossier: bronnen, thema's, bevindingen met vindplaats, verbanden, de
    graafvragen met hun uitkomst, en de gezondheid van de kennisbasis zelf.

    Raakt geen netwerk. De citaatcontrole en de indexstatus komen van schijf (NVMe), de rest uit
    `kennisbasis/`. Duurt onder een seconde, ook koud."""
    return kennisbasis_dossier.dossier()


class KennisbasisVraag(BaseModel):
    vraag: str
    bronnen: list[str] | None = None
    samenvatten: bool = True


@app.post("/api/kennisbasis/zoek")
def api_kennisbasis_zoek(req: KennisbasisVraag):
    """Zoeken in de vier documenten via de RAG-index, en de passages optioneel laten samenvatten.

    **De passages zijn het product, de samenvatting is een laag erbovenop.** Daarom staat
    `samenvatten=false` erin: dan komt er geen taalmodel aan te pas en zijn de treffers puur de
    uitkomst van de vectorzoekopdracht, elk met bron, pagina en een deeplink. Is de index niet
    gebouwd, dan zegt het antwoord dat -- in plaats van een leeg resultaat dat als "niets
    gevonden" leest."""
    store = kennisbasis_index.laad()
    if store is None:
        return {"vraag": req.vraag, "passages": [], "antwoord": None,
                "disclaimer": kennisbasis_index.DISCLAIMER,
                "reden": "de index is nog niet gebouwd "
                         "(scripts/23_bouw_kennisbasis.py --index)"}
    rag = _config.get("leefomgevinglab", {}).get("rag", {})
    top_k = rag.get("kennisbasis_top_k", 5)
    if not req.samenvatten:
        try:
            passages = kennisbasis_index.zoek(req.vraag, store, _rag_embed_fn(), top_k=top_k,
                                              bron_ids=req.bronnen)
        except ConnectorError as exc:
            return {"vraag": req.vraag, "passages": [], "antwoord": None,
                    "disclaimer": kennisbasis_index.DISCLAIMER,
                    "reden": f"de embedding-service antwoordde niet: {exc}"}
        return {"vraag": req.vraag, "passages": passages, "antwoord": None,
                "disclaimer": kennisbasis_index.DISCLAIMER, "reden": None}
    llm = _config.get("leefomgevinglab", {}).get("llm", {})
    return kennisbasis_index.beantwoord(
        req.vraag, store, _rag_embed_fn(),
        llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
        model=llm.get("model", "qwen2.5-32b"),
        top_k=top_k, timeout_s=llm.get("timeout_s", 60), bron_ids=req.bronnen,
    )


@app.get("/chatbot", response_class=HTMLResponse)
def chatbot_page():
    return (Path(__file__).parent.parent / "static" / "chat.html").read_text()


def _semantiek_graph():
    sem = _config.get("leefomgevinglab", {}).get("semantiek", {})
    return semantiek_graph.load_graph(sem.get("store_dir", ""))


@app.get("/api/semantiek/graph")
def api_semantiek_graph(zoekTerm: str | None = None, bron: str | None = None):
    graph = _semantiek_graph()
    if graph is None:
        return {"elements": {"nodes": [], "edges": []}, "bronnen": [], "beschikbaar": False}
    nodes, edges = graph["nodes"], graph["edges"]
    if bron:
        keep = {n["data"]["id"] for n in nodes if n["data"]["bron"] in (bron, "IMX-Geo")}
        nodes = [n for n in nodes if n["data"]["id"] in keep]
        edges = [e for e in edges if e["data"]["source"] in keep and e["data"]["target"] in keep]
    if zoekTerm:
        z = zoekTerm.lower()
        match = {n["data"]["id"] for n in nodes
                 if z in n["data"]["label"].lower() or z in (n["data"].get("definitie") or "").lower()}
        keep = set(match)
        for e in edges:
            if e["data"]["source"] in match:
                keep.add(e["data"]["target"])
            if e["data"]["target"] in match:
                keep.add(e["data"]["source"])
        nodes = [n for n in nodes if n["data"]["id"] in keep]
        edges = [e for e in edges if e["data"]["source"] in keep and e["data"]["target"] in keep]
    return {"elements": {"nodes": nodes, "edges": edges}, "bronnen": graph["bronnen"], "beschikbaar": True}


@app.get("/api/semantiek/node")
def api_semantiek_node(uri: str):
    graph = _semantiek_graph()
    if graph is None:
        raise HTTPException(status_code=404, detail="Geen graaf beschikbaar")
    by_id = {n["data"]["id"]: n for n in graph["nodes"]}
    node = by_id.get(uri)
    if node is None:
        raise HTTPException(status_code=404, detail="Node niet gevonden")
    buren = []
    for e in graph["edges"]:
        if e["data"]["source"] == uri and e["data"]["target"] in by_id:
            buren.append({"node": by_id[e["data"]["target"]], "relatie": e["data"]["relatie"]})
        elif e["data"]["target"] == uri and e["data"]["source"] in by_id:
            buren.append({"node": by_id[e["data"]["source"]], "relatie": e["data"]["relatie"]})
    return {"node": node, "buren": buren}


@app.get("/semantiek", response_class=HTMLResponse)
def semantiek_page():
    return (Path(__file__).parent.parent / "static" / "semantiek.html").read_text()


def _ld_graph():
    ld = _config.get("leefomgevinglab", {}).get("ld", {})
    return ld_store.load_graph(ld.get("store_dir", ""))


class LdSparqlRequest(BaseModel):
    query: str


@app.post("/api/ld/sparql")
def api_ld_sparql(req: LdSparqlRequest):
    g = _ld_graph()
    if g is None:
        return {"rows": [], "beschikbaar": False}
    try:
        return {"rows": ld_store.run_sparql(g, req.query), "beschikbaar": True}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Ongeldige SPARQL: {exc}")


def _dv_graph():
    ld = _config.get("leefomgevinglab", {}).get("ld", {})
    return ld_store.load_graph(ld.get("store_dir", ""))


def _dv_grounding():
    shapes = Path(__file__).parent.parent / "leefomgevinglab" / "ld" / "shapes.ttl"
    txt = shapes.read_text() if shapes.exists() else ""
    return dv_grounding.build_grounding(txt)


class DatavraagRequest(BaseModel):
    vraag: str


@app.post("/api/datavraag")
def api_datavraag(req: DatavraagRequest):
    g = _dv_graph()
    ll = _config.get("leefomgevinglab", {})
    llm = ll.get("llm", {})
    ld = ll.get("ld", {})
    return dv_service.beantwoord(
        req.vraag, g, _dv_grounding(),
        llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
        model=llm.get("model", "qwen2.5-32b"), timeout_s=llm.get("timeout_s", 60),
        kkg_endpoint=ld.get("kkg_endpoint", ""), provincie=ld.get("provincie", "Zuid-Holland"),
        straal_m=ld.get("nabijheid_straal_m", 500))


@app.get("/datavraag", response_class=HTMLResponse)
def datavraag_page():
    return (Path(__file__).parent.parent / "static" / "datavraag.html").read_text()


def _afval_data_dir() -> str:
    return _config.get("leefomgevinglab", {}).get("afval", {}).get(
        "data_dir", "/mnt/nvme/geluidsmeter/data/external/afval")


def _afvaldb_path() -> str:
    return _config.get("leefomgevinglab", {}).get("afvaldb", {}).get(
        "db_path", "/mnt/nvme/geluidsmeter/data/external/afval/afval.duckdb")


@app.get("/api/afval/forecast")
def api_afval_forecast(regio: str, afvalstroom: str):
    if not Path(_afvaldb_path()).exists():
        raise HTTPException(status_code=503, detail="Afval-database nog niet gevuld")
    return afval_service.forecast(_afvaldb_path(), regio, afvalstroom)


@app.get("/afval", response_class=HTMLResponse)
def afval_page():
    return (Path(__file__).parent.parent / "static" / "afval.html").read_text()


@app.get("/api/afval/meta")
def api_afval_meta():
    try:
        return afval_service.meta(_afval_data_dir())
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Afval-aggregaat nog niet ingeladen")


@app.get("/api/afval/choropleth")
def api_afval_choropleth(afvalstroom: str, jaar: int, indicator: str = "volume"):
    try:
        return afval_service.choropleth(_afval_data_dir(), afvalstroom, jaar, indicator)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Afval-aggregaat nog niet ingeladen")


@app.get("/api/afval/trend")
def api_afval_trend(regio: str, afvalstroom: str):
    try:
        return afval_service.trend(_afval_data_dir(), regio, afvalstroom)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Afval-aggregaat nog niet ingeladen")


class AfvalDuidingRequest(BaseModel):
    regio: str
    afvalstroom: str
    jaar: int


@app.post("/api/afval/duiding")
def api_afval_duiding(req: AfvalDuidingRequest):
    ll = _config.get("leefomgevinglab", {})
    llm = ll.get("llm", {})
    try:
        ctx = afval_service.stroom_context(_afval_data_dir(), req.regio, req.afvalstroom, req.jaar)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Afval-aggregaat nog niet ingeladen")
    if Path(_afvaldb_path()).exists():
        try:
            fc = afval_service.forecast(_afvaldb_path(), req.regio, req.afvalstroom)
            ctx["forecast"] = fc["forecast"][-1] if fc["forecast"] else None
            ctx["extra"] = afval_service.extra_context(_afvaldb_path(), req.afvalstroom)
        except Exception:
            ctx["forecast"] = None
            ctx["extra"] = None
    else:
        ctx["forecast"] = None
        ctx["extra"] = None
    try:
        out = afval_duiding.duiding(
            ctx["naam"], req.afvalstroom, req.jaar, ctx,
            llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
            model=llm.get("model", "qwen2.5-32b"),
            timeout_s=llm.get("timeout_s", 60),
        )
    except ConnectorError:
        # LLM offline: de kerncijfers blijven waardevol, dus context wél teruggeven.
        out = {"duiding": None, "bron": afval_duiding.BRON, "disclaimer": afval_duiding.DISCLAIMER}
    out["context"] = ctx
    return out


_AFVAL_BRON_OMSCHRIJVING = {
    "cbs-": "Gemeentelijke afvalstoffen per provincie en jaar (CBS StatLine 83558NED).",
    "clo-": "Huishoudelijk afval per inwoner, lange tijdreeks (Compendium voor de Leefomgeving).",
    "afvalfonds-": "Recyclingpercentages per verpakkingsmateriaal (Afvalfonds Verpakkingen/Verpact).",
    "lma-rws-": "Nationale afvalcijfers per Euralcode en verwerking (LMA/RWS, openbaar).",
}


def _afval_bron_omschrijving(bron_id: str) -> str:
    for prefix, tekst in _AFVAL_BRON_OMSCHRIJVING.items():
        if bron_id.startswith(prefix):
            return tekst
    return ""


@app.get("/api/afval/bronnen")
def api_afval_bronnen():
    if not Path(_afvaldb_path()).exists():
        raise HTTPException(status_code=503, detail="Afval-database nog niet gevuld")
    con = afvaldb_store.open_readonly(_afvaldb_path())
    try:
        rows = afvaldb_store.bronnen(con)
    finally:
        if hasattr(con, "close"):
            con.close()
    for r in rows:
        r["omschrijving"] = _afval_bron_omschrijving(r["bron_id"])
    return rows


class AfvalChatRequest(BaseModel):
    vraag: str


@app.post("/api/afval/chat")
def api_afval_chat(req: AfvalChatRequest):
    llm = _config.get("leefomgevinglab", {}).get("llm", {})
    return afval_chat.beantwoord(
        req.vraag, _afvaldb_path(),
        llm_base_url=llm.get("base_url", "http://localhost:8080/v1"),
        model=llm.get("model", "qwen2.5-32b"),
        timeout_s=llm.get("timeout_s", 60),
    )
