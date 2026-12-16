"""De pure hulpfuncties van `scripts/25_fetch_sentinel2_troebel.py` (geen netwerk)."""
import importlib.util
import io
import json
from pathlib import Path

import numpy as np

SPEC = Path(__file__).resolve().parents[1] / "scripts" / "25_fetch_sentinel2_troebel.py"
_spec = importlib.util.spec_from_file_location("sentinel2_troebel", SPEC)
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)


def test_stac_query_vraagt_sentinel_2_l2a_met_minder_dan_40_procent_wolk():
    q = s.stac_query(5.70, 50.78)
    assert q["collections"] == ["sentinel-2-l2a"]
    assert q["intersects"] == {"type": "Point", "coordinates": [5.70, 50.78]}
    assert q["datetime"] == "2025-05-01T00:00:00Z/2026-09-30T23:59:59Z"
    assert q["query"]["eo:cloud_cover"] == {"lt": 40}


def test_venster_url_vraagt_vier_banden_op_10_m_in_rd():
    url = s.venster_url("S2A_X", (176221, 309250, 177721, 310750))
    assert "/bbox/176221,309250,177721,310750/150x150.npy?" in url
    for band in ("B03", "B04", "B08", "SCL"):
        assert f"assets={band}" in url
    assert "collection=sentinel-2-l2a" in url and "dst_crs=EPSG%3A28992" in url


def _item(i, datum, wolk):
    return {"id": i, "properties": {"datetime": f"{datum}T10:37:01Z", "eo:cloud_cover": wolk}}


def test_uniek_per_dag_houdt_de_minste_wolk():
    uit = s.uniek_per_dag([_item("a", "2026-09-15", 20), _item("b", "2026-09-15", 4),
                           _item("c", "2026-09-06", 30)])
    assert [i["id"] for i in uit] == ["b", "c"]


def test_rws_query_vraagt_troebelheid_in_oppervlaktewater_bij_eijsden():
    q = s.rws_query("eijsden", "2025-05-01T00:00:00.000+01:00", "2026-09-30T23:59:59.000+01:00")
    assert q["Locatie"] == {"Code": "eijsden"}
    meta = q["AquoPlusWaarnemingMetadata"]["AquoMetadata"]
    assert meta == {"Compartiment": {"Code": "OW"}, "Grootheid": {"Code": "TROEBHD"}}
    assert q["Periode"]["Begindatumtijd"].startswith("2025-05-01")


def _m(tijd, waarde, code="00"):
    return {"Tijdstip": tijd, "Meetwaarde": {"Waarde_Numeriek": waarde},
            "WaarnemingMetadata": {"Kwaliteitswaardecode": code}}


def test_rws_reeks_voegt_blokken_samen_en_laat_hiaten_weg():
    antwoord = {"Succesvol": True, "WaarnemingenLijst": [
        {"MetingenLijst": [_m("2026-01-02T00:00:00.000+01:00", 5.0),
                           _m("2026-01-01T12:00:00.000+01:00", 999999999999.0)]},
        {"MetingenLijst": [_m("2026-01-01T00:00:00.000+01:00", 3.0),
                           _m("2026-01-01T06:00:00.000+01:00", 4.0, code="99"),
                           _m("2026-01-01T07:00:00.000+01:00", None)]}]}
    assert s.rws_reeks(antwoord) == [("2026-01-01T00:00:00.000+01:00", 3.0),
                                     ("2026-01-02T00:00:00.000+01:00", 5.0)]
    assert s.rws_reeks({"Succesvol": False}) == []


def _npy(arr):
    b = io.BytesIO(); np.save(b, arr); return b.getvalue()


def test_kapot_cachebestand_wordt_opnieuw_opgehaald(tmp_path):
    arr = np.arange(5 * 4 * 4, dtype=np.uint16).reshape(5, 4, 4)
    bbox = (0, 0, 40, 40)
    pad = s.cachepad(tmp_path, "S2A_X", bbox)
    pad.write_bytes(b"half geschreven")
    opgehaald = []

    def haal(url):
        opgehaald.append(url)
        return _npy(arr)

    uit = s.venster("S2A_X", bbox, tmp_path, haal)
    assert (uit == arr).all() and len(opgehaald) == 1
    assert (s.venster("S2A_X", bbox, tmp_path, haal) == arr).all() and len(opgehaald) == 1
    assert not list(tmp_path.glob("*.tmp"))


def test_items_volgt_de_volgende_pagina():
    """Eindreview: bij vier tegels liep de zoekvraag over 200 resultaten heen."""
    pagina1 = {"features": [_item("a", "2026-09-01T10:40:00Z", 5)],
               "links": [{"rel": "next", "method": "POST", "href": "https://x/search",
                          "body": {"token": "next:1"}}]}
    pagina2 = {"features": [_item("b", "2025-06-01T10:40:00Z", 5)], "links": []}
    gevraagd = []

    def haal(url, data=None):
        gevraagd.append(json.loads(data))
        return json.dumps(pagina2 if gevraagd[-1].get("token") else pagina1).encode()

    items = s._items(6.0, 51.0, haal=haal)
    assert [it["id"] for it in items] == ["a", "b"]
    assert gevraagd[1] == {"token": "next:1"}


def test_analyse_noemt_wolk_bij_het_punt_bewolkt():
    arr = np.full((5, 150, 150), 1500, dtype=np.uint16)
    arr[3] = 9                                                   # SCL: wolk
    u = s.analyse(arr, (0, 0, 1500, 1500), (750, 750))
    assert u["uitkomst"] is None and u["reden"] == "bewolkt bij het punt"


def test_zonder_metingen_stopt_het_script():
    import pytest
    with pytest.raises(SystemExit):
        s.eis_metingen([])
    assert s.eis_metingen([("t", 1.0)]) == [("t", 1.0)]
