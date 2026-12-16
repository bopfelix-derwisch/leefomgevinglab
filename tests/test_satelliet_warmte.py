"""De warmteanalyse op Landsat-vensters (`usecases/satelliet/warmte.py`), op kunstmatige arrays."""
import math

import numpy as np
import pytest

from leefomgevinglab.usecases.satelliet import warmte as m

WATER, LAND = 192, 64          # QA-bit 7 (water) + bit 6 (helder); alleen helder


def _rivier(kolommen, n=60):
    qa = np.full((n, n), LAND, dtype=np.uint16)
    qa[:, kolommen[0]:kolommen[1] + 1] = WATER
    return qa


def _afstand(n, r0, c0, px_m=30.0):
    rr, cc = np.mgrid[0:n, 0:n]
    return np.hypot(rr - r0, cc - c0) * px_m


def test_vulwaarde_is_geen_temperatuur():
    t = m.temperatuur_c(np.array([[0, 44457]], dtype=np.uint16))
    assert math.isnan(t[0, 0])
    assert t[0, 1] == pytest.approx(27.80, abs=0.01)


def test_oeverpixels_vallen_weg_door_erosie():
    qa = _rivier((5, 14), n=20)
    zuiver = m.zuiver_water(qa, 2)
    assert set(np.nonzero(zuiver.any(axis=0))[0]) == set(range(7, 13))
    # de rand van het venster telt als land
    assert not zuiver[0:2].any() and not zuiver[18:].any()


def test_bewolkt_water_telt_niet():
    qa = _rivier((5, 14), n=20)
    qa[:, :] &= ~np.uint16(1 << 6)          # helder-bit weg
    assert not m.zuiver_water(qa, 0).any()


def test_alleen_warme_oever_geeft_geen_verschil():
    qa = _rivier((20, 39))
    temp = np.full(qa.shape, 30.0)          # warm land
    temp[:, 20:40] = 20.0                   # water
    temp[:, 20:22] = 32.0                   # gemengde oeverpixels, door QA als water gezien
    uit = m.vergelijk(temp, m.zuiver_water(qa, 2), _afstand(60, 30, 20))
    assert uit is not None and uit["verschil_c"] < 1.0


def test_warme_kern_bij_het_punt_geeft_verschil():
    qa = _rivier((20, 39))
    temp = np.full(qa.shape, 30.0)
    temp[:, 20:40] = 20.0
    afstand = _afstand(60, 30, 30)
    temp[(afstand <= 300) & (qa == WATER)] = 24.0
    uit = m.vergelijk(temp, m.zuiver_water(qa, 2), afstand)
    assert uit["verschil_c"] == 4.0 and uit["dichtbij_c"] == 24.0 and uit["omgeving_c"] == 20.0
    assert uit["n_dicht"] >= 3 and uit["n_ring"] >= 30


def test_te_weinig_water_geeft_none():
    qa = _rivier((29, 30))                  # twee pixels breed: na erosie niets over
    temp = np.full(qa.shape, 20.0)
    assert m.vergelijk(temp, m.zuiver_water(qa, 2), _afstand(60, 30, 30)) is None


def test_afstanden_in_rd_meters():
    # venster van 3000 m in 100 pixels: pixelmiddens op 15, 45, ... m van de rand
    d = m.afstanden_rd((100, 100), (1000, 2000, 4000, 5000), (2500, 3500))
    assert d[50, 50] == pytest.approx(np.hypot(15, 15))
    assert d[50, 60] == pytest.approx(np.hypot(315, 15))
    # rij 0 ligt boven (noord), dus ver van een punt aan de zuidrand
    assert m.afstanden_rd((100, 100), (0, 0, 3000, 3000), (1500, 0))[99, 50] < 30


def test_standaard_vergelijking_is_300_m_tegen_450_tot_1500_m():
    assert (m.DICHTBIJ_M, m.RING_M) == (300, (450, 1500))


@pytest.mark.parametrize("verschillen, verwacht", [
    ([], "te smal"), ([3.0, 3.0], "te smal"),
    ([1.2, 1.5, 0.2], "warmer"),
    ([1.2, 0.1, 0.0, 0.3], "niet te onderscheiden"),
])
def test_oordeel_drempels(verschillen, verwacht):
    assert m.oordeel(verschillen) == verwacht


def _vestiging(naam, voorschriften):
    return {"naam": naam, "plaats": "Maastricht", "kenmerk": "RWS-1", "voorschriften": voorschriften}


def test_lozingspunten_uit_register():
    register = [
        _vestiging("A", [
            {"parameter": "Warmte", "waarde": 2.0, "eenheid": "megajoule per seconde", "rd": [1, 2]},
            {"parameter": "Temperatuur", "waarde": 32.9, "eenheid": "graad Celsius", "rd": [1, 2]},
            {"parameter": "Warmte", "waarde": 2.0, "eenheid": "megajoule per seconde", "rd": [1, 2]},
            {"parameter": "Warmte", "waarde": 1.0, "eenheid": "megajoule per seconde", "rd": None},
        ]),
        _vestiging("B", [{"parameter": "Zink", "waarde": 1, "eenheid": "mg/l", "rd": [3, 4]}]),
    ]
    punten = m.lozingspunten(register, ["a", "b"])
    assert len(punten) == 1
    p = punten[0]
    assert p["id"] == "a" and p["naam"] == "A" and p["rd"] == [1, 2]
    assert p["voorschriften"] == ["Warmte 2 megajoule per seconde",
                                  "Temperatuur 32,9 graad Celsius"]


def test_samenvatting_telt_elk_oordeel():
    s = m.samenvatting([{"oordeel": "warmer"}, {"oordeel": "te smal"}, {"oordeel": "te smal"}])
    assert s == {"warmer": 1, "niet te onderscheiden": 0, "te smal": 2}


def test_verbonden_met_volgt_alleen_aaneengesloten_water():
    water = np.zeros((10, 10), dtype=bool)
    water[:, 0:3] = True                    # rivier
    water[:, 6:9] = True                    # plas, door land gescheiden
    start = np.zeros_like(water)
    start[5, 1] = True
    v = m.verbonden_met(water, start)
    assert v[:, 0:3].all() and not v[:, 6:9].any()


def test_ander_water_in_de_ring_telt_niet_mee():
    # warm punt in een rivier (24 °C), een koude plas (16 °C) ernaast, gescheiden door land
    qa = np.full((60, 60), LAND, dtype=np.uint16)
    qa[:, 10:25] = WATER
    qa[:, 35:55] = WATER
    temp = np.full(qa.shape, 30.0)
    temp[:, 10:25] = 24.0
    temp[:, 35:55] = 16.0
    afstand = _afstand(60, 30, 17)
    zuiver = m.zuiver_water(qa, 2)
    zonder = m.vergelijk(temp, zuiver, afstand)
    met = m.vergelijk(temp, zuiver, afstand, samenhang=m.zuiver_water(qa, 0))
    assert zonder["verschil_c"] > 1.0
    assert met["verschil_c"] == 0.0


def test_landafstand_telt_pixels_tot_land_en_de_vensterrand_is_geen_land():
    qa = _rivier((10, 19), n=30)
    lvl = m.landafstand_px(qa, max_px=6)
    assert lvl[15, 5] == -1                                 # land
    assert lvl[15, 10] == 0 and lvl[15, 12] == 2 and lvl[15, 14] == 4
    assert lvl[0, 14] == lvl[15, 14]                        # bovenrand: zelfde als midden


def _geleidelijke_oever(n=60, a=10, b=49):
    qa = _rivier((a, b), n=n)
    temp = np.full(qa.shape, 30.0)
    for c in range(a, b + 1):
        d = min(c - a, b - c)
        temp[:, c] = 20.0 + 4.0 * np.exp(-d / 3.0)          # warmer bij de oever, zonder lozing
    return qa, temp


def test_geleidelijk_warme_oever_geeft_zonder_lozing_geen_verschil():
    qa, temp = _geleidelijke_oever()
    afstand = _afstand(60, 30, 10)                           # punt op de oever
    zuiver = m.zuiver_water(qa, 2)
    scheef = m.vergelijk(temp, zuiver, afstand, samenhang=m.zuiver_water(qa, 0))
    gelijk = m.vergelijk(temp, zuiver, afstand, samenhang=m.zuiver_water(qa, 0),
                         landafstand=m.landafstand_px(qa))
    assert scheef["verschil_c"] >= 0.5                       # de scheefheid die dit oplost
    assert abs(gelijk["verschil_c"]) < 0.3


def test_lozing_bij_de_oever_blijft_zichtbaar_met_gelijke_landafstand():
    qa, temp = _geleidelijke_oever()
    afstand = _afstand(60, 30, 10)
    temp[(afstand <= 300) & (qa == WATER)] += 2.0
    uit = m.vergelijk(temp, m.zuiver_water(qa, 2), afstand, samenhang=m.zuiver_water(qa, 0),
                      landafstand=m.landafstand_px(qa))
    assert uit["verschil_c"] == pytest.approx(2.0, abs=0.2)


@pytest.mark.parametrize("geval, verwacht", [
    ("geen water", "geen water binnen 300 m"),
    ("smal", "geen water op 60 m van land binnen 300 m"),
    ("geen ring", "te weinig vergelijkbaar water eromheen"),
])
def test_reden_onbruikbaar(geval, verwacht):
    n = 60
    qa = np.full((n, n), LAND, dtype=np.uint16)
    if geval == "smal":
        qa[:, 29:31] = WATER
    if geval == "geen ring":
        qa[22:38, 22:38] = WATER                             # een plasje rond het punt, verder land
    temp = np.full(qa.shape, 20.0)
    afstand = _afstand(n, 30, 30)
    zuiver, basis = m.zuiver_water(qa, 2), m.zuiver_water(qa, 0)
    assert m.vergelijk(temp, zuiver, afstand, samenhang=basis) is None
    assert m.reden_onbruikbaar(temp, zuiver, afstand, basis) == verwacht
