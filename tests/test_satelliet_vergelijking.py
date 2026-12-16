"""De algemene vergelijking (`usecases/satelliet/vergelijking.py`): op een watermasker, los van
Landsat of Sentinel-2."""
import numpy as np

from leefomgevinglab.usecases.satelliet import vergelijking as v
from leefomgevinglab.usecases.satelliet import warmte


def test_erodeer_laat_alleen_water_ver_genoeg_van_land_over_en_de_rand_is_land():
    basis = np.zeros((14, 14), dtype=bool)
    basis[2:12, 2:12] = True
    uit = v.erodeer(basis, 2)
    assert uit.sum() == 36 and uit[4:10, 4:10].all()
    vol = np.ones((10, 10), dtype=bool)
    assert v.erodeer(vol, 2).sum() == 36                     # vensterrand telt als land


def test_landafstand_masker_telt_tot_land_en_de_rand_is_geen_land():
    basis = np.zeros((20, 20), dtype=bool)
    basis[:, 5:14] = True
    n = v.landafstand_masker(basis, max_px=6)
    assert n[10, 2] == -1 and n[10, 5] == 0 and n[10, 7] == 2 and n[10, 9] == 4
    assert n[0, 9] == n[10, 9]


def test_vergelijk_kan_een_andere_eenheid_dragen():
    water = np.zeros((40, 40), dtype=bool)
    water[:, 10:30] = True
    waarde = np.where(water, 5.0, np.nan)
    rr, cc = np.mgrid[0:40, 0:40]
    afstand = np.hypot(rr - 20, cc - 20) * 10.0
    uit = v.vergelijk(waarde, water, afstand, 50, (80, 200), achtervoegsel="_fnu")
    assert set(uit) == {"dichtbij_fnu", "omgeving_fnu", "verschil_fnu", "n_dicht", "n_ring"}
    assert uit["verschil_fnu"] == 0.0


def test_lozingspunten_kiest_de_gevraagde_parameters():
    reg = [{"naam": "A", "plaats": "P", "kenmerk": "K", "voorschriften": [
        {"parameter": "Zwevende stof", "waarde": 30, "eenheid": "milligram per liter", "rd": [1, 2]},
        {"parameter": "Warmte", "waarde": 2, "eenheid": "megajoule per seconde", "rd": [1, 2]}]}]
    zs = warmte.lozingspunten(reg, ["a"], ("zwevende stof",))
    assert len(zs) == 1 and zs[0]["voorschriften"] == ["Zwevende stof 30 milligram per liter"]
    assert warmte.lozingspunten(reg, ["a"])[0]["voorschriften"] == ["Warmte 2 megajoule per seconde"]
