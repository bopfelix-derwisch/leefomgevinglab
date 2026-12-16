"""Troebelheid uit Sentinel-2 en de toets aan een meting (`usecases/satelliet/troebel.py`)."""
import math

import numpy as np
import pytest

from leefomgevinglab.usecases.satelliet import troebel as t


def test_constanten_uit_het_ontwerp():
    assert (t.A, t.C) == (228.1, 0.1641)
    assert (t.DICHTBIJ_M, t.RING_M, t.MARGE_PX, t.MIN_DICHT) == (150, (250, 750), 3, 5)
    assert (t.DREMPEL_FNU, t.DREMPEL_REL) == (1.0, 0.25)
    assert t.TOETS_M == 300                  # het meetpunt Eijsden ligt dicht bij de oever
    assert t.OORDELEN == ("troebeler", "niet te onderscheiden", "te smal")


def test_reflectie_kent_geen_waarde_en_geen_negatieve_reflectie():
    r = t.reflectie(np.array([0, 900, 1000, 1100], dtype=np.uint16))
    assert math.isnan(r[0]) and math.isnan(r[1]) and math.isnan(r[2])
    assert r[3] == pytest.approx(0.01)


def test_troebelheid_volgt_de_formule_en_blaast_niet_op():
    f = t.troebelheid_fnu(np.array([0.01, 0.17, np.nan, -0.01]))
    assert f[0] == pytest.approx(228.1 * 0.01 / (1 - 0.01 / 0.1641), rel=1e-6)
    assert f[0] == pytest.approx(2.43, abs=0.01)
    assert all(math.isnan(x) for x in f[1:])


@pytest.mark.parametrize("scl", [0, 3, 4, 8, 9, 10])
def test_alleen_scl_water_telt_als_water(scl):
    g = np.array([[1500]], dtype=np.uint16); n = np.array([[1100]], dtype=np.uint16)
    assert not t.watermasker(g, n, np.array([[scl]]))[0, 0]
    assert t.watermasker(g, n, np.array([[6]]))[0, 0]


def test_water_met_negatieve_ndwi_telt_niet():
    g = np.array([[1100]], dtype=np.uint16); n = np.array([[1500]], dtype=np.uint16)
    assert not t.watermasker(g, n, np.array([[6]]))[0, 0]


def _o(d, o):
    return {"dichtbij_fnu": d, "omgeving_fnu": o, "verschil_fnu": round(d - o, 1)}


def test_oordeel_vraagt_absoluut_en_relatief_verschil():
    weinig_relatief = [_o(22, 20)] * 6                               # +2 FNU, +10 %
    assert t.oordeel(weinig_relatief) == "niet te onderscheiden"
    genoeg = [_o(7, 5)] * 4 + [_o(5, 5)] * 2                          # +2 FNU, +40 % op 4 van 6
    assert t.oordeel(genoeg) == "troebeler"
    assert t.oordeel([_o(7, 5)] * 2) == "te smal"


def test_meting_bij_neemt_de_dichtstbijzijnde_binnen_een_uur():
    reeks = [("2026-09-15T10:00:00.000+01:00", 3.0), ("2026-09-15T11:30:00.000+01:00", 4.0),
             ("2026-09-15T12:00:00.000+01:00", 5.0)]
    m = t.meting_bij(reeks, "2026-09-15T10:37:01.024000Z")      # 11:37 in +01:00
    assert m == {"tijd": "2026-09-15T11:30:00.000+01:00", "waarde": 4.0}
    assert t.meting_bij(reeks[:1], "2026-09-15T10:01:00Z") is None    # 61 minuten ernaast


def test_spearman():
    assert t.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert t.spearman([1, 2, 3, 4], [40, 30, 20, 10]) == pytest.approx(-1.0)
    assert t.spearman([1, 2], [1, 2]) is None
    assert t.spearman([1, 2, 3], [5, 5, 5]) is None


def test_toets_telt_paren_en_mediane_verhouding():
    paren = [{"satelliet_fnu": 2.0, "meting_ntu": 4.0}, {"satelliet_fnu": 3.0, "meting_ntu": 5.0},
             {"satelliet_fnu": 6.0, "meting_ntu": 8.0}]
    uit = t.toets(paren)
    assert uit["n"] == 3 and uit["spearman"] == pytest.approx(1.0)
    assert uit["mediaan_verhouding"] == pytest.approx(0.6)
    assert t.toets([]) == {"n": 0, "spearman": None, "mediaan_verhouding": None}


def _meting(item, datum, d, o, reden=None):
    return {"item": item, "datum": datum, "uitkomst": None if d is None else _o(d, o),
            "reden": reden, "kaart": {"bbox_rd": [0, 0, 1, 1], "punt_px": [0, 0], "stap": 3,
                                      "waarde": [[1.0]], "zuiver": [[1]]}}


def test_punt_resultaat_voor_troebel():
    r = t.punt_resultaat({"id": "x"}, [
        _meting("a", "2026-07-01", 7, 5), _meting("b", "2026-08-01", 8, 5),
        _meting("c", "2026-01-10", 6, 5), _meting("d", "2026-02-01", None, None, "geen water binnen 150 m")])
    assert r["n_opnamen"] == 4 and r["n_bruikbaar"] == 3
    assert r["mediaan_verschil_fnu"] == 2.0 and r["mediaan_relatief"] == 40
    assert r["oordeel"] == "troebeler" and r["kaart"]["bruikbaar"] is True
    assert r["onbruikbaar"] == [{"item": "d", "datum": "2026-02-01", "reden": "geen water binnen 150 m"}]
    assert r["seizoen"]["zomer"] == {"n": 2, "mediaan_fnu": 2.5}


def test_samenvatting_telt_alle_oordelen():
    assert t.samenvatting([{"oordeel": "te smal"}] * 2) == {
        "troebeler": 0, "niet te onderscheiden": 0, "te smal": 2}


def test_oordeel_rekent_met_onafgeronde_waarden():
    """Eindreview: afgerond 5,0 tegen 4,0 haalt 25 %, onafgerond 5,04 tegen 4,04 (24,75 %) niet."""
    opname = {"dichtbij_fnu": 5.0, "omgeving_fnu": 4.0, "verschil_fnu": 1.0,
              "dichtbij_fnu_ruw": 5.04, "omgeving_fnu_ruw": 4.04}
    assert t.oordeel([dict(opname) for _ in range(4)]) == "niet te onderscheiden"


def test_vergelijk_geeft_op_verzoek_ook_onafgeronde_medianen():
    from leefomgevinglab.usecases.satelliet import vergelijking as v
    temp = np.full((40, 40), 4.04); temp[12:28, 12:28] = 5.04
    water = np.ones((40, 40), dtype=bool)
    afstand = v.afstanden_rd((40, 40), (0, 0, 400, 400), (200, 200))
    u = v.vergelijk(temp, water, afstand, 30, (60, 190), min_dicht=3, achtervoegsel="_fnu", ruw=True)
    assert u["dichtbij_fnu"] == 5.0 and u["dichtbij_fnu_ruw"] == 5.04
    assert u["omgeving_fnu_ruw"] == 4.04
    zonder = v.vergelijk(temp, water, afstand, 30, (60, 190), min_dicht=3, achtervoegsel="_fnu")
    assert "dichtbij_fnu_ruw" not in zonder


def test_bewolkt_bij_het_punt_vanaf_de_helft_wolk_of_schaduw():
    afstand = np.array([[10.0, 20.0, 30.0, 400.0]])
    assert t.bewolkt(np.array([[9, 3, 6, 9]]), afstand, 150)          # 2 van 3 binnen 150 m
    assert not t.bewolkt(np.array([[9, 6, 6, 9]]), afstand, 150)      # 1 van 3
    assert t.bewolkt(np.array([[8, 10, 6, 6]]), afstand, 150)
