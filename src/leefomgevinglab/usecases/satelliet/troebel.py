"""Troebel water uit Sentinel-2, en de toets aan de meting van RWS bij Eijsden.

**Wat de satelliet ziet.** Troebel water kaatst meer rood licht terug. Uit de rode band (B04,
665 nm) volgt een schatting van de troebelheid met de formule van Dogliotti e.a. (2015):
T = A·ρ / (1 − ρ/C), met A = 228,1 en C = 0,1641, in FNU. Dat is een **schatting**: de beelden
zijn met Sen2Cor gecorrigeerd voor de atmosfeer, en dat is niet voor water gemaakt. Land vlak
naast smal water straalt bovendien in. Daarom twee dingen: de toets bij Eijsden laat zien hoe
ver de schatting van een meting in het water af zit, en de vergelijking bij een lozingspunt is
dezelfde als bij de warmteproef (`vergelijking.py`): zuiver water bij het punt tegen hetzelfde
water eromheen, op dezelfde afstand tot land.

**Reflectie.** Sentinel-2 L2A geeft sinds processing baseline 04.00 (2022) getallen met een
verschuiving van 1000: reflectie = (DN − 1000) / 10000. DN 0 is geen waarde, en een DN onder de
1000 zou een negatieve reflectie geven; beide tellen niet.

**Water.** De scèneclassificatie van Sen2Cor (SCL) zegt water bij klasse 6. Over een rivier
twijfelt die soms, dus ook de NDWI (groen tegen nabij-infrarood) moet boven nul liggen. Wolk,
cirrus en schaduw (SCL 3, 8, 9, 10) zijn nooit water.

**Oordeel.** Een opname telt als "troebeler" als het water bij het punt minstens 1 FNU én 25 %
troebeler is dan het water eromheen. Beide, omdat 1 FNU bij hoog water niets is en 25 % bij
helder water binnen de meetfout valt. Een punt is "troebeler" als de mediaan over de opnamen
beide haalt en minstens de helft van de opnamen ook.

**De toets bij Eijsden** neemt het zuivere water binnen 300 m van het meetpunt, niet binnen
150 m. Het meetpunt ligt dicht bij de oever: binnen 150 m lag op vijf van zes proefopnamen geen
enkele pixel op 30 m van land, binnen 300 m 50 tot 90. Het is hetzelfde stuk rivier, en een
meetpunt meet de rivier, niet een pluim.
"""
from collections import Counter
from datetime import datetime

import numpy as np

A = 228.1
C = 0.1641
OFFSET_DN = 1000
SCHAAL = 1e-4
SCL_WATER = 6
SCL_WOLK = (3, 8, 9, 10)          # schaduw van wolken, wolk middel/hoog, cirrus
DICHTBIJ_M = 150
TOETS_M = 300          # toets bij Eijsden: het meetpunt ligt dicht bij de oever
RING_M = (250, 750)
MARGE_PX = 3
MARGE_M = 30
MIN_DICHT = 5
DREMPEL_FNU = 1.0
DREMPEL_REL = 0.25
OORDELEN = ("troebeler", "niet te onderscheiden", "te smal")
ZOMER = ("05", "06", "07", "08", "09")


def reflectie(dn: np.ndarray) -> np.ndarray:
    """Reflectie uit Sentinel-2 L2A; NaN voor geen waarde en voor niet-positieve reflectie."""
    dn = np.asarray(dn).astype(np.float64)
    rho = (dn - OFFSET_DN) * SCHAAL
    return np.where((dn > 0) & (rho > 0), rho, np.nan)


def troebelheid_fnu(rho: np.ndarray) -> np.ndarray:
    """Dogliotti e.a. (2015), rode band. Buiten 0 < ρ < C geeft de formule onzin: NaN."""
    rho = np.asarray(rho, dtype=np.float64)
    ok = np.isfinite(rho) & (rho > 0) & (rho < C)
    veilig = np.where(ok, rho, 0.0)
    return np.where(ok, A * veilig / (1 - veilig / C), np.nan)


def watermasker(b03: np.ndarray, b08: np.ndarray, scl: np.ndarray) -> np.ndarray:
    """SCL water én NDWI > 0."""
    g, n = reflectie(b03), reflectie(b08)
    with np.errstate(invalid="ignore", divide="ignore"):
        ndwi = (g - n) / (g + n)
    return (np.asarray(scl) == SCL_WATER) & (np.nan_to_num(ndwi, nan=-1.0) > 0)


def _medianen(o: dict) -> tuple[float, float]:
    """Dichtbij en omgeving, onafgerond als ze er zijn: een drempel mag niet op een afgerond
    getal vallen (eindreview: 24,7 % werd door afronding 25,2 % en dus "troebeler")."""
    return (o.get("dichtbij_fnu_ruw", o["dichtbij_fnu"]),
            o.get("omgeving_fnu_ruw", o["omgeving_fnu"]))


def _verschil(o: dict) -> float:
    d, om = _medianen(o)
    return d - om


def _relatief(o: dict) -> float | None:
    d, om = _medianen(o)
    return (d / om - 1) if om and om > 0 else None


def _haalt(o: dict) -> bool:
    rel = _relatief(o)
    return _verschil(o) >= DREMPEL_FNU and rel is not None and rel >= DREMPEL_REL


def bewolkt(scl: np.ndarray, afstand: np.ndarray, straal_m: float) -> bool:
    """Minstens de helft van de pixels binnen `straal_m` is wolk, cirrus of schaduw."""
    bij = np.asarray(afstand) <= straal_m
    if not bij.any():
        return False
    return bool(np.isin(np.asarray(scl)[bij], SCL_WOLK).mean() >= 0.5)


def oordeel(opnamen: list[dict]) -> str:
    if len(opnamen) < 3:
        return "te smal"
    verschil = float(np.median([_verschil(o) for o in opnamen]))
    rels = [r for r in (_relatief(o) for o in opnamen) if r is not None]
    rel = float(np.median(rels)) if rels else 0.0
    deel = sum(_haalt(o) for o in opnamen) / len(opnamen)
    if verschil >= DREMPEL_FNU and rel >= DREMPEL_REL and deel >= 0.5:
        return "troebeler"
    return "niet te onderscheiden"


def _tijd(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def meting_bij(reeks: list[tuple[str, float]], moment: str, max_min: int = 60) -> dict | None:
    """De meting die het dichtst bij `moment` ligt, als die er hooguit `max_min` minuten naast zit."""
    doel = _tijd(moment)
    beste = None
    for tijd, waarde in reeks:
        d = abs((_tijd(tijd) - doel).total_seconds())
        if d <= max_min * 60 and (beste is None or d < beste[0]):
            beste = (d, tijd, waarde)
    return {"tijd": beste[1], "waarde": beste[2]} if beste else None


def _rangen(x: list[float]) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    volgorde = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[volgorde[j + 1]] == x[volgorde[i]]:
            j += 1
        r[volgorde[i:j + 1]] = (i + j) / 2 + 1          # gedeelde plaatsen: het gemiddelde
        i = j + 1
    return r


def spearman(x: list[float], y: list[float]) -> float | None:
    """Rangcorrelatie; `None` bij minder dan drie paren of zonder spreiding."""
    if len(x) < 3 or len(x) != len(y):
        return None
    rx, ry = _rangen(x), _rangen(y)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def toets(paren: list[dict]) -> dict:
    """Satelliet tegen meting: aantal paren, rangcorrelatie en de mediane verhouding."""
    if not paren:
        return {"n": 0, "spearman": None, "mediaan_verhouding": None}
    s = [p["satelliet_fnu"] for p in paren]
    m = [p["meting_ntu"] for p in paren]
    rho = spearman(s, m)
    verh = [a / b for a, b in zip(s, m) if b > 0]
    return {"n": len(paren), "spearman": None if rho is None else round(rho, 2),
            "mediaan_verhouding": round(float(np.median(verh)), 2) if verh else None}


def _seizoen(bruikbaar: list[dict], zomer: bool) -> dict:
    v = [_verschil(m["uitkomst"]) for m in bruikbaar if (m["datum"][5:7] in ZOMER) == zomer]
    return {"n": len(v), "mediaan_fnu": round(float(np.median(v)), 1) if v else None}


def punt_resultaat(punt: dict, metingen: list[dict]) -> dict:
    """Alle opnamen van één punt samengevat, in dezelfde vorm als bij de warmteproef."""
    bruikbaar = [m for m in metingen if m["uitkomst"]]
    rest = [m for m in metingen if not m["uitkomst"]]
    opnamen = [m["uitkomst"] for m in bruikbaar]
    kaart = None
    if bruikbaar:
        beste = max(bruikbaar, key=lambda m: (m["uitkomst"].get("n_ring", 0), m["datum"]))
        kaart = {"item": beste["item"], "datum": beste["datum"], "bruikbaar": True, **beste["kaart"]}
    elif rest:
        def n_water(m):
            return sum(v is not None for rij in m["kaart"]["waarde"] for v in rij)
        beste = max(rest, key=lambda m: (n_water(m), m["datum"]))
        kaart = {"item": beste["item"], "datum": beste["datum"], "bruikbaar": False,
                 "reden": beste.get("reden"), **beste["kaart"]}
    redenen = Counter(m.get("reden") for m in rest if m.get("reden"))
    rels = [r for r in (_relatief(o) for o in opnamen) if r is not None]
    return {**punt,
            "opnamen": [{"item": m["item"], "datum": m["datum"], **m["uitkomst"]} for m in bruikbaar],
            "onbruikbaar": [{"item": m["item"], "datum": m["datum"], "reden": m.get("reden")} for m in rest],
            "reden": redenen.most_common(1)[0][0] if redenen and not bruikbaar else None,
            "n_opnamen": len(metingen), "n_bruikbaar": len(bruikbaar),
            "mediaan_verschil_fnu": round(float(np.median([_verschil(o) for o in opnamen])), 1)
            if opnamen else None,
            "mediaan_relatief": round(float(np.median(rels)) * 100) if rels else None,
            "oordeel": oordeel(opnamen), "kaart": kaart,
            "seizoen": {"zomer": _seizoen(bruikbaar, True), "winter": _seizoen(bruikbaar, False)}}


def samenvatting(punten: list[dict]) -> dict:
    c = Counter(p["oordeel"] for p in punten)
    return {o: c.get(o, 0) for o in OORDELEN}
