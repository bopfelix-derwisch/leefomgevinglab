"""De pure hulpfuncties van `scripts/24_fetch_landsat_warmte.py` (geen netwerk)."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

SPEC = Path(__file__).resolve().parents[1] / "scripts" / "24_fetch_landsat_warmte.py"
_spec = importlib.util.spec_from_file_location("landsat_warmte", SPEC)
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)


def test_stac_query_vraagt_heldere_landsat_8_9_opnamen_op_het_punt():
    q = s.stac_query(5.91, 51.16)
    assert q["collections"] == ["landsat-c2-l2"]
    assert q["intersects"] == {"type": "Point", "coordinates": [5.91, 51.16]}
    assert q["datetime"] == "2025-05-01T00:00:00Z/2026-09-30T23:59:59Z"
    assert q["query"]["eo:cloud_cover"] == {"lt": 15}
    assert q["query"]["platform"] == {"in": ["landsat-8", "landsat-9"]}


def test_bbox_is_anderhalve_kilometer_rond_het_punt_in_rd():
    assert s.bbox_rond([191583, 353012]) == (190083, 351512, 193083, 354512)


def test_venster_url_vraagt_een_vierkant_rd_raster():
    url = s.venster_url("LC08_X", (190083, 351512, 193083, 354512))
    assert "/bbox/190083,351512,193083,354512/100x100.npy?" in url
    assert "coord_crs=EPSG%3A28992" in url and "dst_crs=EPSG%3A28992" in url
    assert "assets=lwir11" in url and "assets=qa_pixel" in url and "item=LC08_X" in url


def test_kaartgrid_toont_water_en_markeert_zuiver_water():
    temp = np.array([[20.04, 30.0], [21.0, 22.0]])
    water = np.array([[True, False], [True, True]])
    zuiver = np.array([[False, False], [True, False]])
    t, z = s.kaartgrid(temp, water, zuiver, stap=1)
    assert t == [[20.0, None], [21.0, 22.0]] and z == [[0, 0], [1, 0]]


def _meting(item, datum, verschil, n_ring=50, reden="geen water binnen 300 m", temp=None):
    uitkomst = None if verschil is None else {
        "dichtbij_c": 20 + verschil, "omgeving_c": 20.0, "verschil_c": verschil,
        "n_dicht": 5, "n_ring": n_ring}
    return {"item": item, "datum": datum, "uitkomst": uitkomst,
            "reden": None if verschil is not None else reden,
            "kaart": {"bbox_rd": [0, 0, 1, 1], "punt_px": [1, 1], "stap": 2,
                      "temp": temp or [[20.0]], "zuiver": [[1]]}}


def test_punt_resultaat_vat_de_opnamen_samen():
    punt = {"id": "x", "naam": "X", "rd": [1, 2]}
    metingen = [_meting("a", "2026-08-10", 1.5, n_ring=40), _meting("b", "2026-07-25", 2.0, n_ring=90),
                _meting("c", "2026-05-22", 0.5), _meting("d", "2026-03-03", None)]
    r = s.punt_resultaat(punt, metingen)
    assert r["id"] == "x" and r["n_opnamen"] == 4 and r["n_bruikbaar"] == 3
    assert r["mediaan_verschil_c"] == 1.5 and r["oordeel"] == "warmer"
    assert [o["item"] for o in r["opnamen"]] == ["a", "b", "c"]
    assert r["kaart"]["item"] == "b" and r["kaart"]["datum"] == "2026-07-25"


def test_punt_resultaat_bewaart_ook_de_onbruikbare_opnamen():
    r = s.punt_resultaat({"id": "x"}, [_meting("a", "2026-08-10", 1.5),
                                       _meting("d", "2026-03-03", None, reden="te weinig vergelijkbaar water eromheen")])
    assert r["onbruikbaar"] == [{"item": "d", "datum": "2026-03-03",
                                 "reden": "te weinig vergelijkbaar water eromheen"}]
    assert r["kaart"]["bruikbaar"] is True


def test_punt_zonder_bruikbare_opname_krijgt_de_kaart_met_het_meeste_water():
    r = s.punt_resultaat({"id": "y"}, [
        _meting("a", "2026-08-10", None, temp=[[20.0, None], [None, None]]),
        _meting("b", "2026-07-25", None, temp=[[20.0, 21.0], [22.0, None]]),
        _meting("c", "2026-05-22", None, reden="geen water op 60 m van land binnen 300 m")])
    assert r["oordeel"] == "te smal" and r["mediaan_verschil_c"] is None
    assert r["kaart"]["item"] == "b" and r["kaart"]["bruikbaar"] is False
    assert r["reden"] == "geen water binnen 300 m"          # de meest voorkomende reden


def _item(id, platform, datum, wolk):
    return {"id": id, "properties": {"platform": platform, "datetime": datum + "T10:30:00Z",
                                     "eo:cloud_cover": wolk}}


def test_een_overkomst_telt_een_keer():
    # twee tegels van dezelfde overkomst (rij 024 en 025) zijn dezelfde waarneming
    items = [_item("LC09_197024", "landsat-9", "2025-05-11", 8.0),
             _item("LC09_197025", "landsat-9", "2025-05-11", 3.0),
             _item("LC08_197025", "landsat-8", "2025-05-10", 5.0)]
    uniek = s.uniek_per_overkomst(items)
    assert [i["id"] for i in uniek] == ["LC09_197025", "LC08_197025"]


def test_punt_resultaat_splitst_zomer_en_winter():
    metingen = [_meting("a", "2026-08-10", 1.6), _meting("b", "2026-07-25", 1.5),
                _meting("c", "2026-03-03", 0.2), _meting("d", "2026-03-19", 0.4),
                _meting("e", "2026-01-22", None)]
    r = s.punt_resultaat({"id": "x"}, metingen)
    assert r["seizoen"] == {"zomer": {"n": 2, "mediaan_c": 1.6}, "winter": {"n": 2, "mediaan_c": 0.3}}
