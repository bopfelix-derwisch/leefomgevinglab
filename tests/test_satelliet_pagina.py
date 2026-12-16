"""Route, API en plek in het dossier van `/satelliet`."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import leefomgevinglab.geluidsmeter.api as api
from leefomgevinglab.usecases import structuur
from leefomgevinglab.usecases import water_hub as wh

STATIC = Path(api.__file__).parent.parent / "static"
PAGINA = STATIC / "satelliet.html"


def _client(monkeypatch, pad, troebel=None):
    monkeypatch.setattr(api, "load_config", lambda *a, **k: api._config)
    monkeypatch.setattr(api, "_satelliet_warmte_pad", lambda: pad)
    troebel = troebel or pad.parent / "troebel-bestaat-niet.json"
    monkeypatch.setattr(api, "_satelliet_troebel_pad", lambda: troebel)
    return TestClient(api.app)


def test_route_geeft_200_met_de_waternav(monkeypatch, tmp_path):
    r = _client(monkeypatch, tmp_path / "x.json").get("/satelliet")
    assert r.status_code == 200 and "__WATERNAV__" not in r.text
    assert re.search(r'href="/satelliet"[^>]*aria-current', r.text)


def test_api_zonder_bestand_meldt_niet_opgehaald(monkeypatch, tmp_path):
    d = _client(monkeypatch, tmp_path / "bestaat-niet.json").get("/api/satelliet").json()
    assert d["warmte"] == {"beschikbaar": False}
    assert len(d["waarnemingen"]) == d["telling"]["totaal"] and d["groepen"] and d["bronnen"]


def test_api_met_kapot_bestand_meldt_niet_opgehaald(monkeypatch, tmp_path):
    pad = tmp_path / "warmte.json"
    pad.write_text("{kapot")
    assert _client(monkeypatch, pad).get("/api/satelliet").json()["warmte"] == {"beschikbaar": False}


def test_api_met_bestand_geeft_de_punten_door(monkeypatch, tmp_path):
    pad = tmp_path / "warmte.json"
    pad.write_text(json.dumps({"gemaakt": "2026-12-16", "punten": [{"id": "a", "oordeel": "te smal"}],
                               "samenvatting": {"warmer": 0, "niet te onderscheiden": 0, "te smal": 1}}))
    w = _client(monkeypatch, pad).get("/api/satelliet").json()["warmte"]
    assert w["beschikbaar"] is True and w["punten"][0]["id"] == "a"


def test_pagina_kent_lege_toestanden_en_mobiel():
    html = PAGINA.read_text()
    assert "nog niet opgehaald" in html and "Geen bruikbare opname" in html
    assert "@media (max-width: 760px)" in html and "overflow-x: auto" in html


def test_pagina_ontsnapt_alle_tekst():
    html = PAGINA.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:[a-z]|[a-z]{2})\.\w+(?:\.\w+)?\}", script)


def test_geen_plaat_geen_documentlinks_geen_vaststellingstaal():
    tekst = PAGINA.read_text().lower()
    for verboden in ("wat zien we van bovenaf", "eerder zien", "68 signalen", ".pdf", "sharepoint",
                     "overtreding", "in strijd met", "veroorzaakt door"):
        assert verboden not in tekst


def test_staat_in_het_waterdossier_en_de_indeling():
    assert wh.lid("satelliet")["pad"] == "/satelliet"
    assert "/satelliet" in [p["pad"] for p in structuur.paginas()]
    assert structuur.onbekende_water_bronnen() == []


def test_toezicht_verwijst_naar_satelliet():
    assert 'href="/satelliet"' in (STATIC / "toezicht.html").read_text()


def test_pagina_toont_zomer_en_winter_apart():
    html = PAGINA.read_text()
    assert "(p.seizoen || {}).zomer" in html and "(p.seizoen || {}).winter" in html
    assert "alleen in de zomer" in html


def test_pagina_toont_onbruikbare_opnamen_en_een_kaart_bij_te_smal():
    html = PAGINA.read_text()
    assert "Niet bruikbaar" in html and "met het meeste water" in html and "p.onbruikbaar" in html


def test_pagina_belooft_geen_zuiver_water_en_noemt_de_landafstand():
    html = PAGINA.read_text()
    assert "leest een pixel alleen water" not in html
    assert "dezelfde afstand tot land" in html


def test_troebel_ontbreekt_terwijl_warmte_er_is(monkeypatch, tmp_path):
    pad = tmp_path / "warmte.json"
    pad.write_text(json.dumps({"punten": [], "samenvatting": {}}))
    d = _client(monkeypatch, pad).get("/api/satelliet").json()
    assert d["warmte"]["beschikbaar"] is True and d["troebel"] == {"beschikbaar": False}


def test_json_die_geen_object_is_telt_als_niet_opgehaald(monkeypatch, tmp_path):
    w, t = tmp_path / "warmte.json", tmp_path / "troebel.json"
    w.write_text("[]"); t.write_text("[1, 2]")
    d = _client(monkeypatch, w, t).get("/api/satelliet").json()
    assert d["warmte"] == {"beschikbaar": False} and d["troebel"] == {"beschikbaar": False}


def test_api_geeft_de_troebelproef_door(monkeypatch, tmp_path):
    t = tmp_path / "troebel.json"
    t.write_text(json.dumps({"toets": {"n": 3}, "punten": [{"id": "z", "oordeel": "te smal"}]}))
    d = _client(monkeypatch, tmp_path / "w.json", t).get("/api/satelliet").json()
    assert d["troebel"]["beschikbaar"] is True and d["troebel"]["toets"]["n"] == 3


def test_pagina_heeft_de_tweede_proef():
    html = PAGINA.read_text()
    assert "Proef 2: troebel water" in html and "troebeler dan het water eromheen" in html
    assert "ongecontroleerd" in html and "scripts/25_fetch_sentinel2_troebel.py" in html
    assert "FNU" in html and 'id="t-toets"' in html and 'id="t-tabel"' in html


def test_lijst_spreekt_van_geprobeerd_en_niet_van_getoetst():
    from leefomgevinglab.usecases.satelliet import waarnemingen
    bron = Path(waarnemingen.__file__).read_text()
    assert "getoetst" not in bron
    assert "geprobeerd" in waarnemingen.waarneming("troebel")["waarom"]


def test_toets_noemt_oorzaken_als_mogelijk_en_niet_als_vastgesteld():
    """Bij een zwakke rangcorrelatie weet de proef niet waar het verschil vandaan komt.
    De pagina mag geen oorzaak als feit noemen, en moet zeggen dat ruis per opname niet wegvalt."""
    html = PAGINA.read_text()
    assert "het verschil komt vooral uit" not in html
    assert "Mogelijke oorzaken" in html
    assert "minstens de helft van de opnamen" in html


def test_pagina_noemt_de_overkomst_in_utc_en_de_factor_juist():
    """Eindreview: de overkomsttijd mengde tijdzones; een afwijking met een vaste factor valt
    alleen in het relatieve verschil weg, niet in het verschil in FNU."""
    html = PAGINA.read_text()
    assert "rond half elf of" not in html and "UTC" in html
    assert "valt een vaste afwijking weg" not in html and "dezelfde factor" in html
