"""Is het water bij een vergunde warmtelozing warmer dan het water eromheen?

Pure functies op numpy-arrays: geen netwerk, geen bestanden. Het ophalen van de Landsat-vensters
gebeurt in `scripts/24_fetch_landsat_warmte.py`; deze module rekent alleen.

**Wat dit wel en niet zegt.** Een voorschrift in het Maas-register geeft een warmtevracht (MJ/s,
MJ/dag) of een temperatuur op het meetpunt van het effluent. Landsat meet de temperatuur van het
wateroppervlak, één keer rond half elf 's ochtends, in pixels van 100 m. Dat is niet aan de
vergunning te toetsen. Wat wel kan: zien of het water bij het lozingspunt op heldere opnamen
warmer is dan het water eromheen. Dat is een aanleiding om te gaan kijken, nooit een
vaststelling.

**Oeverpixels.** Een pixel van 100 m op een rivier van 100–150 m mengt water en land. In de zomer
is land warmer dan water, dus zulke pixels lezen warm, en zonder correctie verschijnt bij elk
lozingspunt aan de oever een "warme pluim". `zuiver_water` houdt daarom alleen waterpixels over
die minstens `marge_px` pixels (standaard 2, ongeveer 60 m) van land liggen. Bij een proef op de
Clauscentrale (10 augustus 2026) lag de warmste "waterpixel" zonder die correctie aan de oever:
32 °C tegen 27–28 °C midden op het water.

**Waarom 300 m en niet 150 m.** Een lozingspunt ligt aan de oever. Met de marge van 60 m bleef
er bij alle 21 punten binnen 150 m geen zuiver water over (proef op drie opnamen per punt). Binnen
300 m valt het water mee waar een pluim de rivier in trekt; de omgeving is de ring van 450 tot
1500 m. Een pluim die kleiner is dan 300 m verdunt daardoor in de mediaan: het verschil is eerder
te klein dan te groot.

**Hetzelfde water.** De ring rond een punt kan ander water raken: een plas naast de rivier, een
haven, een kanaal. Dat water heeft een eigen temperatuur, en het verschil zegt dan iets over
rivier tegen plas, niet over de lozing. Bij Solvay in Herten gaf de ring zonder deze correctie
+1,1 °C (en het oordeel "warmer"); alleen binnen het water dat met het punt verbonden is +0,6 °C.
`vergelijk(..., samenhang=...)` telt daarom in de ring alleen water mee dat via water met de
pixels bij het punt verbonden is. De samenhang komt uit het niet-geërodeerde watermasker: de
marge van 60 m knipt een rivier anders op elke smalle plek door.

**Raster.** Het script vraagt het venster op in RD (EPSG:28992), 3000 bij 3000 m in 100 bij 100
pixels van 30 m. Afstanden zijn dan gewoon meters (`afstanden_rd`), en de marge van 2 pixels is
in elke richting 60 m.
"""
from collections import Counter

import numpy as np

SCHAAL = 0.00341802          # Landsat Collection 2 Level-2, band ST_B10 (lwir11)
OFFSET_K = 149.0
DREMPEL_C = 1.0
DICHTBIJ_M = 300
RING_M = (450, 1500)
OORDELEN = ("warmer", "niet te onderscheiden", "te smal")


def temperatuur_c(lwir: np.ndarray) -> np.ndarray:
    """Oppervlaktetemperatuur in °C; `nan` waar de band geen waarde heeft (0)."""
    lwir = np.asarray(lwir)
    t = lwir.astype(float) * SCHAAL + OFFSET_K - 273.15
    t[lwir == 0] = np.nan
    return t


def zuiver_water(qa: np.ndarray, marge_px: int = 2) -> np.ndarray:
    """Water (QA-bit 7) dat helder is (bit 6) en geen land binnen `marge_px` pixels heeft. De rand
    van het venster telt als land: wat erachter ligt, is onbekend."""
    qa = np.asarray(qa).astype(np.int64)
    basis = (((qa >> 7) & 1) == 1) & (((qa >> 6) & 1) == 1)
    if marge_px <= 0:
        return basis
    h, w = basis.shape
    k = marge_px
    pad = np.zeros((h + 2 * k, w + 2 * k), dtype=bool)
    pad[k:k + h, k:k + w] = basis
    uit = np.ones_like(basis)
    for dr in range(2 * k + 1):
        for dc in range(2 * k + 1):
            uit &= pad[dr:dr + h, dc:dc + w]
    return uit


def afstanden_rd(shape: tuple, bbox_rd: tuple, punt_rd: tuple) -> np.ndarray:
    """Afstand in meters van elk pixelmidden tot `punt_rd`; `bbox_rd` is minx, miny, maxx, maxy
    van het venster in RD. Rij 0 is de noordrand."""
    h, w = shape
    minx, miny, maxx, maxy = bbox_rd
    rr, cc = np.mgrid[0:h, 0:w]
    x = minx + (cc + 0.5) / w * (maxx - minx)
    y = maxy - (rr + 0.5) / h * (maxy - miny)
    return np.hypot(x - punt_rd[0], y - punt_rd[1])


def verbonden_met(water: np.ndarray, start: np.ndarray) -> np.ndarray:
    """De waterpixels die via water (boven, onder, links, rechts) met `start` verbonden zijn."""
    water = np.asarray(water, dtype=bool)
    bereikt = water & np.asarray(start, dtype=bool)
    while True:
        groei = bereikt.copy()
        groei[1:, :] |= bereikt[:-1, :]
        groei[:-1, :] |= bereikt[1:, :]
        groei[:, 1:] |= bereikt[:, :-1]
        groei[:, :-1] |= bereikt[:, 1:]
        groei &= water
        if (groei == bereikt).all():
            return bereikt
        bereikt = groei


def vergelijk(temp, water, afstand, dichtbij_m=DICHTBIJ_M, ring_m=RING_M, min_dicht=3,
              min_ring=30, samenhang=None) -> dict | None:
    """Mediaan zuiver water binnen `dichtbij_m` min mediaan zuiver water in de ring; `None` als
    een van beide te weinig pixels heeft. Met `samenhang` (een watermasker) telt in de ring alleen
    water mee dat via dat masker met de pixels bij het punt verbonden is."""
    geldig = np.asarray(water, dtype=bool) & np.isfinite(temp)
    dicht = geldig & (afstand <= dichtbij_m)
    ring = geldig & (afstand > ring_m[0]) & (afstand <= ring_m[1])
    if samenhang is not None:
        ring &= verbonden_met(samenhang, dicht)
    n_dicht, n_ring = int(dicht.sum()), int(ring.sum())
    if n_dicht < min_dicht or n_ring < min_ring:
        return None
    d = float(np.median(temp[dicht]))
    o = float(np.median(temp[ring]))
    return {"dichtbij_c": round(d, 1), "omgeving_c": round(o, 1), "verschil_c": round(d - o, 1),
            "n_dicht": n_dicht, "n_ring": n_ring}


def oordeel(verschillen: list[float]) -> str:
    if len(verschillen) < 3:
        return "te smal"
    mediaan = float(np.median(verschillen))
    deel = sum(1 for v in verschillen if v >= DREMPEL_C) / len(verschillen)
    if mediaan >= DREMPEL_C and deel >= 0.5:
        return "warmer"
    return "niet te onderscheiden"


def _getal(w) -> str:
    if isinstance(w, (int, float)):
        return str(int(w)) if float(w).is_integer() else str(w).replace(".", ",")
    return str(w)


def lozingspunten(register: list[dict], ids: list[str]) -> list[dict]:
    """Eén punt per vestiging en meetpunt (`rd`) met een voorschrift voor Warmte of Temperatuur."""
    punten: dict[tuple, dict] = {}
    for v, vid in zip(register, ids):
        for s in v.get("voorschriften", []):
            if (s.get("parameter") or "").strip().lower() not in ("warmte", "temperatuur"):
                continue
            rd = s.get("rd")
            if not rd or len(rd) != 2 or any(x in (None, "") for x in rd):
                continue
            sleutel = (vid, tuple(rd))
            p = punten.setdefault(sleutel, {
                "id": vid, "naam": v.get("naam"), "plaats": v.get("plaats"),
                "kenmerk": v.get("kenmerk"), "rd": list(rd), "voorschriften": []})
            tekst = f"{s['parameter'].strip()} {_getal(s.get('waarde'))} {s.get('eenheid') or ''}".strip()
            if tekst not in p["voorschriften"]:
                p["voorschriften"].append(tekst)
    return list(punten.values())


def samenvatting(punten: list[dict]) -> dict:
    c = Counter(p["oordeel"] for p in punten)
    return {o: c.get(o, 0) for o in OORDELEN}
