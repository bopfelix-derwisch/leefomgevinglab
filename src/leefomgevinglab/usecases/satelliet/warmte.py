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

**Dezelfde afstand tot land.** Ook voorbij de marge is water in de zomer nog warmer naarmate het
dichter bij de oever ligt: in de opgehaalde vensters op 60 m van land mediaan +0,5 °C, op 150 m
nog +0,1 °C tegen het water midden op de rivier (eindreview). De pixels bij een lozingspunt liggen
juist bijna allemaal op die rand, de ring voor de helft verder weg. Met `landafstand` vergelijkt
`vergelijk` daarom gelijk met gelijk: de omgeving van elke pixel bij het punt is de mediaan van de
ring op dezelfde afstand tot land (`landafstand_px`, in pixels van 30 m).

**Raster.** Het script vraagt het venster op in RD (EPSG:28992), 3000 bij 3000 m in 100 bij 100
pixels van 30 m. Afstanden zijn dan gewoon meters (`afstanden_rd`), en de marge van 2 pixels is
in elke richting 60 m.
"""
from collections import Counter

import numpy as np

from .vergelijking import (MIN_PER_NIVEAU, afstanden_rd, erodeer, landafstand_masker,  # noqa: F401
                           verbonden_met)
from .vergelijking import reden_onbruikbaar as _reden
from .vergelijking import vergelijk as _vergelijk

SCHAAL = 0.00341802          # Landsat Collection 2 Level-2, band ST_B10 (lwir11)
OFFSET_K = 149.0
DREMPEL_C = 1.0
DICHTBIJ_M = 300
RING_M = (450, 1500)
MARGE_M = 60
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
    return erodeer((((qa >> 7) & 1) == 1) & (((qa >> 6) & 1) == 1), marge_px)


def landafstand_px(qa: np.ndarray, max_px: int = 8) -> np.ndarray:
    """`vergelijking.landafstand_masker` op het Landsat-watermasker (water en helder)."""
    return landafstand_masker(zuiver_water(qa, 0), max_px)


def vergelijk(temp, water, afstand, dichtbij_m=DICHTBIJ_M, ring_m=RING_M, min_dicht=3,
              min_ring=30, samenhang=None, landafstand=None) -> dict | None:
    """`vergelijking.vergelijk` met de afstanden van de warmteproef, in °C (`_c`)."""
    return _vergelijk(temp, water, afstand, dichtbij_m, ring_m, min_dicht, min_ring,
                      samenhang, landafstand, achtervoegsel="_c")


def reden_onbruikbaar(temp, water, afstand, basis, dichtbij_m=DICHTBIJ_M, min_dicht=3,
                      marge_m=MARGE_M) -> str:
    return _reden(temp, water, afstand, basis, dichtbij_m, marge_m, min_dicht)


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


def lozingspunten(register: list[dict], ids: list[str],
                  parameters: tuple = ("warmte", "temperatuur")) -> list[dict]:
    """Eén punt per vestiging en meetpunt (`rd`) met een voorschrift voor een van `parameters`
    (standaard Warmte of Temperatuur)."""
    punten: dict[tuple, dict] = {}
    for v, vid in zip(register, ids):
        for s in v.get("voorschriften", []):
            if (s.get("parameter") or "").strip().lower() not in parameters:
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
