"""Haalt bij elk vergund warmtelozingspunt op de Maas de heldere Landsat-opnamen op en schrijft
per punt of het water daar warmer is dan het water eromheen (`usecases/satelliet/warmte.py`).

Bron: Landsat 8/9 Collection 2 Level-2 via Microsoft Planetary Computer, zonder account. De
STAC-API levert de opnamen; de data-API levert per opname een klein venster (±1,5 km, in RD,
100 bij 100 pixels van 30 m) als `.npy`-array met de banden `lwir11` (oppervlaktetemperatuur) en
`qa_pixel` (water, wolken). Dat
scheelt een zware afhankelijkheid (rasterio/GDAL) en hele scènes op schijf: een venster is
ongeveer 100 kB en blijft in de cache naast de uitvoer staan.

Net als scripts/13 en 21 een momentopname die met de hand wordt gedraaid; de pagina `/satelliet`
leest alleen de JSON die dit script schrijft, nooit live.

    PYTHONPATH=src .venv/bin/python scripts/24_fetch_landsat_warmte.py [--max-opnamen N]
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
DATA = "https://planetarycomputer.microsoft.com/api/data/v1/item/bbox"
COLLECTIE = "landsat-c2-l2"
PERIODE = "2025-05-01T00:00:00Z/2026-09-30T23:59:59Z"
MAX_WOLK = 15
HALVE_M = 1500
PIXELS = 100
STAP = 2
STANDAARD_UIT = "/mnt/nvme/geluidsmeter/data/external/satelliet/warmte.json"
KOP = {"User-Agent": "LeefomgevingLab/1.0"}

BRON = {
    "naam": "Landsat 8/9 Collection 2 Level-2 (USGS/NASA)",
    "via": "Microsoft Planetary Computer, STAC- en data-API, zonder account",
    "url": "https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2",
    "banden": "lwir11 (oppervlaktetemperatuur, 100 m), qa_pixel (water, wolken)",
}


def stac_query(lon: float, lat: float) -> dict:
    return {"collections": [COLLECTIE],
            "intersects": {"type": "Point", "coordinates": [lon, lat]},
            "datetime": PERIODE, "limit": 200,
            "query": {"eo:cloud_cover": {"lt": MAX_WOLK},
                      "platform": {"in": ["landsat-8", "landsat-9"]}}}


def bbox_rond(rd: list, halve_m: int = HALVE_M) -> tuple:
    x, y = round(rd[0]), round(rd[1])
    return (x - halve_m, y - halve_m, x + halve_m, y + halve_m)


def venster_url(item_id: str, bbox_rd: tuple) -> str:
    q = urllib.parse.urlencode([("collection", COLLECTIE), ("item", item_id),
                                ("assets", "lwir11"), ("assets", "qa_pixel"),
                                ("coord_crs", "EPSG:28992"), ("dst_crs", "EPSG:28992")])
    b = ",".join(str(int(v)) for v in bbox_rd)
    return f"{DATA}/{b}/{PIXELS}x{PIXELS}.npy?{q}"


def kaartgrid(temp, water, zuiver, stap: int = STAP) -> tuple[list, list]:
    """Temperatuur van waterpixels (op 0,1 °C, `None` voor land) en een 0/1-raster voor zuiver
    water, elke `stap`-de pixel: klein genoeg voor een JSON per punt."""
    t, z = [], []
    for r in range(0, temp.shape[0], stap):
        t.append([round(float(temp[r, c]), 1) if water[r, c] and np.isfinite(temp[r, c]) else None
                  for c in range(0, temp.shape[1], stap)])
        z.append([1 if zuiver[r, c] else 0 for c in range(0, temp.shape[1], stap)])
    return t, z


ZOMER = ("05", "06", "07", "08", "09")


def uniek_per_overkomst(items: list[dict]) -> list[dict]:
    """Eén opname per satelliet per dag. Bij één overkomst leveren twee aangrenzende tegels (rij
    024 en 025) dezelfde waarneming; zonder dit telt een punt op de rand die twee keer. Bij twee
    tegels blijft die met de minste bewolking; de volgorde van de eerste treffer blijft staan."""
    beste: dict[tuple, dict] = {}
    volgorde: list[tuple] = []
    for it in items:
        p = it["properties"]
        k = (p.get("platform"), p["datetime"][:10])
        if k not in beste:
            volgorde.append(k)
            beste[k] = it
        elif p.get("eo:cloud_cover", 100) < beste[k]["properties"].get("eo:cloud_cover", 100):
            beste[k] = it
    return [beste[k] for k in volgorde]


def _seizoen(bruikbaar: list[dict], zomer: bool) -> dict:
    v = [m["uitkomst"]["verschil_c"] for m in bruikbaar if (m["datum"][5:7] in ZOMER) == zomer]
    return {"n": len(v), "mediaan_c": round(float(np.median(v)), 1) if v else None}


def punt_resultaat(punt: dict, metingen: list[dict]) -> dict:
    from leefomgevinglab.usecases.satelliet import warmte

    from collections import Counter

    bruikbaar = [m for m in metingen if m["uitkomst"]]
    rest = [m for m in metingen if not m["uitkomst"]]
    verschillen = [m["uitkomst"]["verschil_c"] for m in bruikbaar]
    kaart = None
    if bruikbaar:
        beste = max(bruikbaar, key=lambda m: (m["uitkomst"]["n_ring"], m["datum"]))
        kaart = {"item": beste["item"], "datum": beste["datum"], "bruikbaar": True, **beste["kaart"]}
    elif rest:
        # geen bruikbare opname: laat dan de opname met het meeste water zien, zodat te zien is
        # waarom het punt te smal is
        def n_water(m):
            return sum(v is not None for rij in m["kaart"]["temp"] for v in rij)
        beste = max(rest, key=lambda m: (n_water(m), m["datum"]))
        kaart = {"item": beste["item"], "datum": beste["datum"], "bruikbaar": False,
                 "reden": beste.get("reden"), **beste["kaart"]}
    redenen = Counter(m.get("reden") for m in rest if m.get("reden"))
    return {**punt,
            "opnamen": [{"item": m["item"], "datum": m["datum"], **m["uitkomst"]} for m in bruikbaar],
            "onbruikbaar": [{"item": m["item"], "datum": m["datum"], "reden": m.get("reden")} for m in rest],
            "reden": redenen.most_common(1)[0][0] if redenen and not bruikbaar else None,
            "n_opnamen": len(metingen), "n_bruikbaar": len(bruikbaar),
            "mediaan_verschil_c": round(float(np.median(verschillen)), 1) if verschillen else None,
            "oordeel": warmte.oordeel(verschillen), "kaart": kaart,
            "seizoen": {"zomer": _seizoen(bruikbaar, True), "winter": _seizoen(bruikbaar, False)}}


def _get(url: str, data: bytes | None = None, pogingen: int = 3) -> bytes:
    kop = dict(KOP, **({"Content-Type": "application/json"} if data else {}))
    for i in range(pogingen):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=kop),
                                        timeout=90) as r:
                return r.read()
        except Exception:
            if i == pogingen - 1:
                raise
            time.sleep(3 * (i + 1))


def _items(lon: float, lat: float) -> list[dict]:
    j = json.loads(_get(STAC, json.dumps(stac_query(lon, lat)).encode()))
    items = sorted(j.get("features", []), key=lambda it: it["properties"]["datetime"], reverse=True)
    return uniek_per_overkomst(items)


def _venster(item_id: str, bbox: tuple, cache: Path) -> np.ndarray:
    pad = cache / f"{item_id}__rd_{'_'.join(str(int(v)) for v in bbox)}.npy"
    if not pad.exists():
        pad.write_bytes(_get(venster_url(item_id, bbox)))
    return np.load(pad, allow_pickle=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uit", default=None, help=f"pad voor de JSON (standaard config of {STANDAARD_UIT})")
    ap.add_argument("--max-opnamen", type=int, default=0, help="per punt hooguit zoveel opnamen (0 = alle)")
    ap.add_argument("--max-punten", type=int, default=0, help="hooguit zoveel punten (0 = alle)")
    a = ap.parse_args()

    from pyproj import Transformer
    from leefomgevinglab.geluidsmeter import api
    from leefomgevinglab.usecases.satelliet import warmte
    from leefomgevinglab.usecases.toezicht import register as toezicht_register

    uit = Path(a.uit or api._config.get("leefomgevinglab", {}).get("satelliet", {})
               .get("warmte_pad", STANDAARD_UIT))
    cache = uit.parent / "vensters"
    cache.mkdir(parents=True, exist_ok=True)

    reg = api._toezicht_register()
    punten = warmte.lozingspunten(reg, toezicht_register.identiteiten(reg))
    if a.max_punten:
        punten = punten[:a.max_punten]
    rd_naar_wgs = Transformer.from_crs(28992, 4326, always_xy=True)

    resultaten = []
    for n, punt in enumerate(punten, 1):
        lon, lat = rd_naar_wgs.transform(*punt["rd"])
        bbox = bbox_rond(punt["rd"])
        items = _items(lon, lat)
        if a.max_opnamen:
            items = items[:a.max_opnamen]
        metingen = []
        for it in items:
            arr = _venster(it["id"], bbox, cache)
            temp = warmte.temperatuur_c(arr[0])
            water = warmte.zuiver_water(arr[1], 0)
            zuiver = warmte.zuiver_water(arr[1], 2)
            afstand = warmte.afstanden_rd(temp.shape, bbox, punt["rd"])
            landafstand = warmte.landafstand_px(arr[1])
            r, c = np.unravel_index(int(np.argmin(afstand)), afstand.shape)
            t, z = kaartgrid(temp, water, zuiver)
            metingen.append({"item": it["id"], "datum": it["properties"]["datetime"][:10],
                             "uitkomst": (u := warmte.vergelijk(temp, zuiver, afstand, samenhang=water,
                                                                landafstand=landafstand)),
                             "reden": None if u else warmte.reden_onbruikbaar(temp, zuiver, afstand, water),
                             "kaart": {"bbox_rd": list(bbox),
                                       "punt_px": [int(r) // STAP, int(c) // STAP],
                                       "stap": STAP, "temp": t, "zuiver": z}})
        res = punt_resultaat({**punt, "lonlat": [round(lon, 6), round(lat, 6)]}, metingen)
        resultaten.append(res)
        print(f"[{n}/{len(punten)}] {punt['naam']} ({punt['plaats']}): {res['n_bruikbaar']}/"
              f"{res['n_opnamen']} bruikbaar, mediaan {res['mediaan_verschil_c']} °C -> {res['oordeel']}")

    d = {"gemaakt": date.today().isoformat(), "periode": PERIODE, "max_wolk": MAX_WOLK,
         "bron": BRON,
         "methode": {"raster": f"RD, {PIXELS}x{PIXELS} pixels van {2 * HALVE_M // PIXELS} m",
                     "zuiver_water_marge_m": 2 * (2 * HALVE_M // PIXELS),
                     "dichtbij_m": warmte.DICHTBIJ_M, "ring_m": list(warmte.RING_M),
                     "drempel_c": warmte.DREMPEL_C, "venster_halve_m": HALVE_M,
                     "zelfde_water": True, "zelfde_landafstand": True},
         "punten": resultaten, "samenvatting": warmte.samenvatting(resultaten)}
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(d, ensure_ascii=False))
    print(f"{len(resultaten)} punten, {d['samenvatting']} -> {uit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
