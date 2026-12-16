"""De vergelijking die beide satellietproeven delen: water bij een punt tegen hetzelfde water
eromheen, op dezelfde afstand tot land. Werkt op een watermasker, los van de satelliet; de
uitleg van de keuzes staat in `warmte.py`, waar ze uit de warmteproef zijn ontstaan."""
import numpy as np

MIN_PER_NIVEAU = 5


def erodeer(basis: np.ndarray, marge_px: int) -> np.ndarray:
    """Water zonder land binnen `marge_px` pixels. De rand van het venster telt als land: wat
    erachter ligt, is onbekend."""
    basis = np.asarray(basis, dtype=bool)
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


def landafstand_masker(basis: np.ndarray, max_px: int = 8) -> np.ndarray:
    """Per waterpixel hoeveel pixels het minstens van land ligt, tot `max_px`; -1 voor land.
    Anders dan bij `erodeer` telt de rand van het venster hier niet als land: water dat tot de
    rand doorloopt, loopt daarbuiten meestal ook door."""
    basis = np.asarray(basis, dtype=bool)
    h, w = basis.shape
    niveau = np.where(basis, 0, -1)
    for k in range(1, max_px + 1):
        pad = np.pad(basis, k, mode="edge")
        over = np.ones_like(basis)
        for dr in range(2 * k + 1):
            for dc in range(2 * k + 1):
                over &= pad[dr:dr + h, dc:dc + w]
        niveau[over] = k
    return niveau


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


def vergelijk(temp, water, afstand, dichtbij_m, ring_m, min_dicht=3, min_ring=30,
              samenhang=None, landafstand=None, achtervoegsel: str = "_c",
              ruw: bool = False) -> dict | None:
    """Mediaan zuiver water binnen `dichtbij_m` min mediaan zuiver water in de ring; `None` als
    een van beide te weinig pixels heeft. Met `samenhang` (een watermasker) telt in de ring alleen
    water mee dat via dat masker met de pixels bij het punt verbonden is. Met `landafstand`
    (`landafstand_masker`) is de omgeving de mediaan, over de pixels bij het punt, van de ring op
    dezelfde afstand tot land; pixels op een afstand waarvoor de ring minder dan
    `MIN_PER_NIVEAU` pixels heeft, vallen weg. Met `ruw` staan de medianen er ook onafgerond bij
    (`dichtbij<achtervoegsel>_ruw`, `omgeving<achtervoegsel>_ruw`), zodat een drempel niet op een
    afgerond getal valt."""
    geldig = np.asarray(water, dtype=bool) & np.isfinite(temp)
    dicht = geldig & (afstand <= dichtbij_m)
    ring = geldig & (afstand > ring_m[0]) & (afstand <= ring_m[1])
    if samenhang is not None:
        ring &= verbonden_met(samenhang, dicht)
    if landafstand is not None:
        referentie = {}
        for niveau in np.unique(landafstand[dicht]):
            r = ring & (landafstand == niveau)
            if r.sum() >= MIN_PER_NIVEAU:
                referentie[int(niveau)] = (float(np.median(temp[r])), int(r.sum()))
        dicht = dicht & np.isin(landafstand, list(referentie))
        n_dicht = int(dicht.sum())
        n_ring = sum(n for _, n in referentie.values())
        if n_dicht < min_dicht or n_ring < min_ring:
            return None
        d = float(np.median(temp[dicht]))
        o = float(np.median([referentie[int(n)][0] for n in landafstand[dicht]]))
        return _uitkomst(d, o, n_dicht, n_ring, achtervoegsel, ruw)
    n_dicht, n_ring = int(dicht.sum()), int(ring.sum())
    if n_dicht < min_dicht or n_ring < min_ring:
        return None
    d = float(np.median(temp[dicht]))
    o = float(np.median(temp[ring]))
    return _uitkomst(d, o, n_dicht, n_ring, achtervoegsel, ruw)


def _uitkomst(d: float, o: float, n_dicht: int, n_ring: int, achtervoegsel: str,
              ruw: bool = False) -> dict:
    a = achtervoegsel
    uit = {f"dichtbij{a}": round(d, 1), f"omgeving{a}": round(o, 1),
           f"verschil{a}": round(d - o, 1), "n_dicht": n_dicht, "n_ring": n_ring}
    if ruw:
        uit.update({f"dichtbij{a}_ruw": round(d, 4), f"omgeving{a}_ruw": round(o, 4)})
    return uit


def reden_onbruikbaar(temp, water, afstand, basis, dichtbij_m, marge_m, min_dicht=3) -> str:
    """Waarom `vergelijk` voor deze opname `None` gaf, in woorden voor de pagina."""
    geldig = np.isfinite(temp)
    if not (np.asarray(basis, dtype=bool) & geldig & (afstand <= dichtbij_m)).any():
        return f"geen water binnen {dichtbij_m} m"
    if (np.asarray(water, dtype=bool) & geldig & (afstand <= dichtbij_m)).sum() < min_dicht:
        return f"geen water op {marge_m} m van land binnen {dichtbij_m} m"
    return "te weinig vergelijkbaar water eromheen"
