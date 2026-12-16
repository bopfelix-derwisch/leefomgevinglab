"""Haalt Sentinel-2-opnamen op bij het RWS-meetpunt Eijsden en bij elk lozingspunt met een
voorschrift voor zwevende stof, en schrijft per punt of het water daar troebeler is dan het water
eromheen (`usecases/satelliet/troebel.py`).

Twee bronnen, allebei zonder account:

* **Sentinel-2 L2A** via Microsoft Planetary Computer. Per opname een venster van ±750 m in RD,
  150 bij 150 pixels van 10 m, met de banden B03, B04, B08 en SCL, als `.npy` van de data-API.
  Het venster gaat gecomprimeerd (`.npz`) de cache in; een half geschreven of kapot bestand wordt
  opnieuw opgehaald.
* **RWS WaterWebservices** (`ddapi20-waterwebservices.rijkswaterstaat.nl`). Bij Eijsden meet
  RWS elk halfuur de troebelheid. De status van die metingen is "ongecontroleerd".

Een momentopname die met de hand wordt gedraaid; de pagina `/satelliet` leest alleen de JSON.

    PYTHONPATH=src .venv/bin/python scripts/25_fetch_sentinel2_troebel.py [--max-opnamen N] [--max-punten N]
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
DATA = "https://planetarycomputer.microsoft.com/api/data/v1/item/bbox"
RWS = "https://ddapi20-waterwebservices.rijkswaterstaat.nl/ONLINEWAARNEMINGENSERVICES/OphalenWaarnemingen"
COLLECTIE = "sentinel-2-l2a"
PERIODE = "2025-05-01T00:00:00Z/2026-09-30T23:59:59Z"
RWS_VAN, RWS_TOT = "2025-05-01T00:00:00.000+01:00", "2026-09-30T23:59:59.000+01:00"
MAX_WOLK = 40
HALVE_M = 750
PIXELS = 150
STAP = 3
BANDEN = ("B03", "B04", "B08", "SCL")
STANDAARD_UIT = "/mnt/nvme/geluidsmeter/data/external/satelliet/troebel.json"
KOP = {"User-Agent": "LeefomgevingLab/1.0"}
EIJSDEN = {"code": "eijsden", "naam": "Eijsden", "lon": 5.6987, "lat": 50.7795}

BRON = {
    "naam": "Sentinel-2 L2A (ESA Copernicus)",
    "via": "Microsoft Planetary Computer, STAC- en data-API, zonder account",
    "url": "https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a",
    "banden": "B03 en B08 (water), B04 (rood, troebelheid), SCL (scèneclassificatie)",
}
BRON_MEETPUNT = {
    "naam": "RWS WaterWebservices, troebelheid (TROEBHD) bij Eijsden",
    "url": "https://rijkswaterstaatdata.nl/waterdata/",
    "status": "ongecontroleerd",
}


def stac_query(lon: float, lat: float) -> dict:
    return {"collections": [COLLECTIE],
            "intersects": {"type": "Point", "coordinates": [lon, lat]},
            "datetime": PERIODE, "limit": 200,
            "query": {"eo:cloud_cover": {"lt": MAX_WOLK}}}


def bbox_rond(rd: list, halve_m: int = HALVE_M) -> tuple:
    x, y = round(rd[0]), round(rd[1])
    return (x - halve_m, y - halve_m, x + halve_m, y + halve_m)


def venster_url(item_id: str, bbox_rd: tuple) -> str:
    q = urllib.parse.urlencode([("collection", COLLECTIE), ("item", item_id),
                                *[("assets", b) for b in BANDEN],
                                ("coord_crs", "EPSG:28992"), ("dst_crs", "EPSG:28992")])
    b = ",".join(str(int(v)) for v in bbox_rd)
    return f"{DATA}/{b}/{PIXELS}x{PIXELS}.npy?{q}"


def uniek_per_dag(items: list[dict]) -> list[dict]:
    """Eén opname per dag: bij twee tegels of twee satellieten op één dag die met de minste wolk."""
    beste: dict[str, dict] = {}
    volgorde: list[str] = []
    for it in items:
        p = it["properties"]
        k = p["datetime"][:10]
        if k not in beste:
            volgorde.append(k)
            beste[k] = it
        elif p.get("eo:cloud_cover", 100) < beste[k]["properties"].get("eo:cloud_cover", 100):
            beste[k] = it
    return [beste[k] for k in volgorde]


def rws_query(code: str, van: str, tot: str) -> dict:
    return {"Locatie": {"Code": code},
            "AquoPlusWaarnemingMetadata": {"AquoMetadata": {"Compartiment": {"Code": "OW"},
                                                            "Grootheid": {"Code": "TROEBHD"}}},
            "Periode": {"Begindatumtijd": van, "Einddatumtijd": tot}}


def rws_reeks(antwoord: dict) -> list[tuple[str, float]]:
    """Alle meetblokken samen, op tijd gesorteerd; zonder hiaatwaarden (code 99, ≥ 1e6)."""
    uit = []
    for w in antwoord.get("WaarnemingenLijst") or []:
        for m in w.get("MetingenLijst") or []:
            v = (m.get("Meetwaarde") or {}).get("Waarde_Numeriek")
            code = (m.get("WaarnemingMetadata") or {}).get("Kwaliteitswaardecode")
            if v is None or v >= 1e6 or code == "99":
                continue
            uit.append((m["Tijdstip"], float(v)))
    return sorted(uit)


def kaartgrid(waarde, water, zuiver, stap: int = STAP) -> tuple[list, list]:
    """Troebelheid van waterpixels (op 0,1 FNU, `None` voor land) en een 0/1-raster voor zuiver
    water, elke `stap`-de pixel."""
    t, z = [], []
    for r in range(0, waarde.shape[0], stap):
        t.append([round(float(waarde[r, c]), 1) if water[r, c] and np.isfinite(waarde[r, c]) else None
                  for c in range(0, waarde.shape[1], stap)])
        z.append([1 if zuiver[r, c] else 0 for c in range(0, waarde.shape[1], stap)])
    return t, z


def _get(url: str, data: bytes | None = None, pogingen: int = 3) -> bytes:
    kop = dict(KOP, **({"Content-Type": "application/json"} if data else {}))
    for i in range(pogingen):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=kop),
                                        timeout=120) as r:
                return r.read()
        except Exception:
            if i == pogingen - 1:
                raise
            time.sleep(3 * (i + 1))


def cachepad(cache: Path, item_id: str, bbox: tuple) -> Path:
    return cache / f"{item_id}__rd_{'_'.join(str(int(v)) for v in bbox)}.npz"


def venster(item_id: str, bbox: tuple, cache: Path, haal=_get) -> np.ndarray:
    """Het venster uit de cache, of opgehaald. Schrijven gaat via een tijdelijk bestand, zodat
    een afgebroken run geen half bestand achterlaat; een onleesbaar bestand wordt vervangen."""
    pad = cachepad(cache, item_id, bbox)
    if pad.exists():
        try:
            with np.load(pad, allow_pickle=False) as z:
                return z["a"]
        except Exception:
            pad.unlink()
    arr = np.load(io.BytesIO(haal(venster_url(item_id, bbox))), allow_pickle=False)
    tmp = pad.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        np.savez_compressed(f, a=arr)
    os.replace(tmp, pad)
    return arr


def _items(lon: float, lat: float, haal=_get, max_paginas: int = 20) -> list[dict]:
    """Alle opnamen boven het punt; volgt de `next`-link (op een tegelhoek lopen er meer dan 200)."""
    url, body, alle = STAC, stac_query(lon, lat), []
    for _ in range(max_paginas):
        j = json.loads(haal(url, json.dumps(body).encode()))
        alle += j.get("features", [])
        volgende = next((l for l in j.get("links", []) if l.get("rel") == "next"), None)
        if not volgende or not volgende.get("body"):
            break
        url, body = volgende.get("href") or STAC, volgende["body"]
    else:
        raise SystemExit(f"meer dan {max_paginas} pagina's opnamen bij {lon}, {lat}")
    items = sorted(alle, key=lambda it: it["properties"]["datetime"], reverse=True)
    return uniek_per_dag(items)


def eis_metingen(reeks: list) -> list:
    """Zonder metingen is er geen toets; dan liever stoppen dan een lege toets wegschrijven."""
    if not reeks:
        raise SystemExit("RWS gaf geen troebelheidsmetingen voor Eijsden; troebel.json blijft zoals hij was")
    return reeks


def analyse(arr: np.ndarray, bbox: tuple, rd) -> dict:
    """Eén venster: troebelheid, watermaskers, de vergelijking en de kaart."""
    from leefomgevinglab.usecases.satelliet import troebel, vergelijking as v

    fnu = troebel.troebelheid_fnu(troebel.reflectie(arr[1]))
    water = troebel.watermasker(arr[0], arr[2], arr[3])
    zuiver = v.erodeer(water, troebel.MARGE_PX)
    afstand = v.afstanden_rd(fnu.shape, bbox, rd)
    uitkomst = v.vergelijk(fnu, zuiver, afstand, troebel.DICHTBIJ_M, troebel.RING_M,
                           min_dicht=troebel.MIN_DICHT, samenhang=water,
                           landafstand=v.landafstand_masker(water), achtervoegsel="_fnu", ruw=True)
    if uitkomst:
        reden = None
    elif troebel.bewolkt(arr[3], afstand, troebel.DICHTBIJ_M):
        reden = "bewolkt bij het punt"
    else:
        reden = v.reden_onbruikbaar(fnu, zuiver, afstand, water, troebel.DICHTBIJ_M,
                                    troebel.MARGE_M, troebel.MIN_DICHT)
    r, c = np.unravel_index(int(np.argmin(afstand)), afstand.shape)
    w, z = kaartgrid(fnu, water, zuiver)
    dicht = zuiver & np.isfinite(fnu) & (afstand <= troebel.TOETS_M)
    return {"uitkomst": uitkomst, "reden": reden,
            "dichtbij_fnu": round(float(np.median(fnu[dicht])), 2) if dicht.sum() >= troebel.MIN_DICHT else None,
            "n_dicht": int(dicht.sum()),
            "kaart": {"bbox_rd": list(bbox), "punt_px": [int(r) // STAP, int(c) // STAP],
                      "stap": STAP, "waarde": w, "zuiver": z}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uit", default=None, help=f"pad voor de JSON (standaard config of {STANDAARD_UIT})")
    ap.add_argument("--max-opnamen", type=int, default=0, help="per punt hooguit zoveel opnamen (0 = alle)")
    ap.add_argument("--max-punten", type=int, default=0, help="hooguit zoveel punten (0 = alle)")
    a = ap.parse_args()

    from pyproj import Transformer
    from leefomgevinglab.geluidsmeter import api
    from leefomgevinglab.usecases.satelliet import troebel, warmte
    from leefomgevinglab.usecases.toezicht import register as toezicht_register

    uit = Path(a.uit or api._config.get("leefomgevinglab", {}).get("satelliet", {})
               .get("troebel_pad", STANDAARD_UIT))
    cache = uit.parent / "vensters_s2"
    cache.mkdir(parents=True, exist_ok=True)
    wgs_naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    rd_naar_wgs = Transformer.from_crs(28992, 4326, always_xy=True)

    # A. de toets bij Eijsden
    reeks = eis_metingen(rws_reeks(json.loads(_get(RWS, json.dumps(rws_query(EIJSDEN["code"], RWS_VAN, RWS_TOT)).encode()))))
    rd = list(wgs_naar_rd.transform(EIJSDEN["lon"], EIJSDEN["lat"]))
    bbox = bbox_rond(rd)
    items = _items(EIJSDEN["lon"], EIJSDEN["lat"])
    if a.max_opnamen:
        items = items[:a.max_opnamen]
    paren, zonder = [], 0
    for it in items:
        an = analyse(venster(it["id"], bbox, cache), bbox, rd)
        meting = troebel.meting_bij(reeks, it["properties"]["datetime"])
        if an["dichtbij_fnu"] is None or meting is None:
            zonder += 1
            continue
        paren.append({"datum": it["properties"]["datetime"][:10], "item": it["id"],
                      "overkomst": it["properties"]["datetime"], "satelliet_fnu": an["dichtbij_fnu"],
                      "n_pixels": an["n_dicht"], "meting_ntu": meting["waarde"],
                      "tijd_meting": meting["tijd"]})
    toets = {"locatie": EIJSDEN, "rd": [round(rd[0]), round(rd[1])], "n_metingen": len(reeks),
             "n_opnamen": len(items), "n_zonder_paar": zonder, **troebel.toets(paren),
             "paren": paren}
    print(f"Eijsden: {len(reeks)} metingen, {len(items)} opnamen, {toets['n']} paren, "
          f"spearman {toets['spearman']}, verhouding {toets['mediaan_verhouding']}")

    # B. de lozingspunten met een voorschrift voor zwevende stof
    reg = api._toezicht_register()
    punten = warmte.lozingspunten(reg, toezicht_register.identiteiten(reg), ("zwevende stof",))
    if a.max_punten:
        punten = punten[:a.max_punten]
    resultaten = []
    for n, punt in enumerate(punten, 1):
        lon, lat = rd_naar_wgs.transform(*punt["rd"])
        bbox = bbox_rond(punt["rd"])
        items = _items(lon, lat)
        if a.max_opnamen:
            items = items[:a.max_opnamen]
        metingen = []
        for it in items:
            an = analyse(venster(it["id"], bbox, cache), bbox, punt["rd"])
            metingen.append({"item": it["id"], "datum": it["properties"]["datetime"][:10],
                             "uitkomst": an["uitkomst"], "reden": an["reden"], "kaart": an["kaart"]})
        res = troebel.punt_resultaat({**punt, "lonlat": [round(lon, 6), round(lat, 6)]}, metingen)
        resultaten.append(res)
        print(f"[{n}/{len(punten)}] {punt['naam']} ({punt['plaats']}): {res['n_bruikbaar']}/"
              f"{res['n_opnamen']} bruikbaar, mediaan {res['mediaan_verschil_fnu']} FNU -> {res['oordeel']}")

    d = {"gemaakt": date.today().isoformat(), "periode": PERIODE, "max_wolk": MAX_WOLK,
         "bron": BRON, "bron_meetpunt": BRON_MEETPUNT,
         "methode": {"raster": f"RD, {PIXELS}x{PIXELS} pixels van {2 * HALVE_M // PIXELS} m",
                     "zuiver_water_marge_m": troebel.MARGE_M, "dichtbij_m": troebel.DICHTBIJ_M,
                     "ring_m": list(troebel.RING_M), "drempel_fnu": troebel.DREMPEL_FNU,
                     "drempel_relatief": troebel.DREMPEL_REL, "venster_halve_m": HALVE_M,
                     "formule": {"A": troebel.A, "C": troebel.C, "band": "B04"},
                     "toets_m": troebel.TOETS_M, "meting_binnen_min": 60, "zelfde_water": True, "zelfde_landafstand": True},
         "toets": toets, "punten": resultaten, "samenvatting": troebel.samenvatting(resultaten)}
    uit.parent.mkdir(parents=True, exist_ok=True)
    tmp = uit.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False))
    os.replace(tmp, uit)
    print(f"{len(resultaten)} punten, {d['samenvatting']} -> {uit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
