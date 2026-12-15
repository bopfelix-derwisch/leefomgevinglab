"""De indeling van het lab staat op één plek; deze tests houden haar volledig en consistent."""
import re
from pathlib import Path

import pytest
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import structuur as s

STATIC = Path(__file__).resolve().parents[1] / "src" / "leefomgevinglab" / "static"


@pytest.fixture
def c(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    return TestClient(app)


def _html_routes():
    return [r.path for r in app.routes
            if getattr(r, "response_class", None) is HTMLResponse and "{" not in r.path]


def test_elke_pagina_heeft_een_plek_in_de_indeling():
    """Een nieuwe pagina zonder plek valt hier op, in plaats van alleen op home te belanden."""
    bekend = {p["pad"] for p in s.paginas()} | {t["pad"] for t in s.TABS}
    zonder = [p for p in _html_routes() if p not in bekend]
    assert not zonder, f"pagina's zonder tab in structuur.py: {zonder}"


def test_elke_ingedeelde_pagina_bestaat():
    routes = set(_html_routes())
    assert not [p["pad"] for p in s.paginas() if p["pad"] not in routes]


def test_paden_zijn_uniek_en_sleutels_bestaan():
    ps = s.paginas()
    pads = [p["pad"] for p in ps]
    assert len(pads) == len(set(pads))
    for p in ps:
        assert p["tab"] in s.KOLOMMEN and p["soort"] in s.SOORTEN, p["pad"]
        assert set(p["ook"]) <= set(s.KOLOMMEN) and p["tab"] not in p["ook"], p["pad"]
        assert set(p["modellen"]) <= set(s.MODELLEN), p["pad"]
        assert set(p["bronnen"]) <= set(s.BRONNEN), p["pad"]
        assert set(p["kennis"]) <= set(s.KENNIS), p["pad"]


def test_elke_live_waterbron_is_vertaald_of_intern():
    assert s.onbekende_water_bronnen() == []


def test_waterbronnen_komen_uit_de_water_hub():
    kaart = next(p for p in s.paginas() if p["pad"] == "/waterruimte")
    assert {"atlas", "dso", "krw", "pdok"} <= set(kaart["bronnen"])
    assert kaart["herkomst"].startswith("bronnen uit water_hub")


def test_kennisbasisrapporten_komen_uit_de_kennisbasis():
    from leefomgevinglab.kennisbasis import bronnen
    assert s.KB_RAPPORTEN == [b["id"] for b in bronnen.BRONNEN]
    assert s.KENNIS["ar"]["thema"] == "water"


def test_matrix_telt_wat_de_paginas_zeggen():
    m = s.matrix()
    assert [k["id"] for k in m["kolommen"]] == s.KOLOMMEN
    rij = next(r for r in m["rijen"] if r["soort"] == "bronnen" and r["id"] == "rev")
    verwacht = {p["pad"] for p in s.paginas() if "rev" in p["bronnen"]}
    assert {x["pad"] for c in rij["cellen"].values() for x in c} == verwacht
    for r in m["rijen"]:
        assert r["brug"] == (len(r["themas"]) > 1)
    assert s.telling()["ongebruikt"] == []


def test_kennis_per_thema_toont_ook_lege_themas():
    k = s.tab_overzicht("kennis")["kennis_per_thema"]
    assert [g["thema"] for g in k] == ["overstijgend", *s.THEMAS]
    assert any(not g["items"] for g in k), "verwacht een leeg thema; zo niet, pas deze test aan"


def test_hoofdbalk_staat_er_een_keer_met_de_juiste_tab(c):
    r = c.get("/vth")
    assert r.text.count('id="lab-hoofdbalk"') == 1
    actief = re.search(r'<a href="([^"]+)" class="actief"', r.text).group(1)
    assert actief == "/eenheid-van-taal"
    assert re.search(r'<a href="/water" class="actief"', c.get("/maaskaart").text)


def test_hoofdbalk_niet_op_schermvullende_paginas_en_niet_in_json(c):
    assert 'lab-hoofdbalk' not in c.get("/semantiek").text
    assert c.get("/api/structuur").json()["telling"]["paginas"] == len(s.paginas())


def test_met_hoofdbalk_is_idempotent():
    eens = s.met_hoofdbalk(b"<html><body class='x'><p>a</p></body></html>", "/geluid")
    assert s.met_hoofdbalk(eens, "/geluid") == eens
    assert eens.count(b'id="lab-hoofdbalk"') == 1


@pytest.mark.parametrize("pad,tab", [("/eenheid-van-taal", "taal"), ("/geluid", "geluid"),
                                     ("/externe-veiligheid", "ev"), ("/kennis", "kennis")])
def test_hubs_en_hun_api(c, pad, tab):
    r = c.get(pad)
    assert r.status_code == 200 and "/api/structuur/" in r.text
    assert s.TAB[tab]["pad"] == pad
    d = c.get(f"/api/structuur/{tab}").json()
    assert d["groepen"] and d["tab"]["id"] == tab
    assert c.get("/api/structuur/bestaatniet").status_code == 404


def test_home_draagt_indeling_en_matrix():
    html = (STATIC / "index.html").read_text()
    assert 'id="matrix"' in html and 'fetch("/api/structuur")' in html
    for pad in ("/eenheid-van-taal", "/geluid", "/externe-veiligheid", "/kennis", "/water"):
        assert f'href="{pad}"' in html or pad in s.TAB.get("water", {}).get("pad", ""), pad
    assert "<nav>" not in html, "de hoofdbalk vervangt de nav van home"


@pytest.mark.parametrize("pad", [STATIC / "thema.html", STATIC / "index.html"])
def test_paginas_ontsnappen_alle_tekst(pad):
    html = pad.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:r|s|b|e|x|k|g|p|it|t|c|d)\.\w+(?:\.\w+)?\}", script)


def test_oude_uitleg_link_verwijst_door(c):
    r = c.get("/uitleg", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/eenheid-van-taal"


# --- subtabs binnen een hoofdtab ----------------------------------------------------------------

def _subtabs(html: str) -> str:
    m = re.search(r'<nav class="lsb"[^>]*>(.*?)</nav>', html, re.S)
    return m.group(1) if m else ""


def test_elke_eigen_pagina_heeft_een_kort_label():
    for tab in s.KOLOMMEN:
        labels = [p["label"] for p in s._EIGEN if p["tab"] == tab]
        assert len(labels) == len(set(labels)), tab
    for p in s._EIGEN:
        assert 0 < len(p["label"]) <= 22, p["pad"]


def test_subtabs_tonen_elke_pagina_van_de_tab():
    for tab in ("taal", "ev", "geluid", "kennis"):
        assert {p["pad"] for p in s.subtabs(tab)} == {p["pad"] for p in s._EIGEN if p["tab"] == tab}


@pytest.mark.parametrize("pad,actief", [("/rmba", "rMBA"), ("/stelselmaquette", "Stelselmaquette"),
                                        ("/eenheid-van-taal", "Overzicht"), ("/viewer", "REV-viewer"),
                                        ("/geluid", "Overzicht")])
def test_subtabs_met_de_huidige_pagina_gemarkeerd(c, pad, actief):
    sub = _subtabs(c.get(pad).text)
    assert sub.count('aria-current="page"') == 1
    assert re.search(r'aria-current="page">([^<]+)</a>', sub).group(1) == actief


def test_eenheid_van_taal_begint_met_de_kapstok(c):
    sub = _subtabs(c.get("/modellen").text)
    labels = re.findall(r'<a [^>]*>([^<]+)</a>', sub)
    assert labels[:3] == ["Overzicht", "Kapstok", "GIR en REV"]


@pytest.mark.parametrize("pad", ["/", "/maaskaart", "/water", "/afval"])
def test_geen_subtabs_op_home_water_en_tabs_met_een_pagina(c, pad):
    """Water heeft zijn eigen dossierbalk; twee balken onder elkaar zou dubbel zijn."""
    assert 'class="lsb"' not in c.get(pad).text


def test_paginas_met_hoofdbalk_hebben_geen_eigen_menu():
    """De hoofdbalk en de subtabs zijn de navigatie; een eigen menu bovenin dubbelt die."""
    met_menu = [f.name for f in sorted(STATIC.glob("*.html"))
                if "/" + f.stem not in s.ZONDER_BALK and "<nav" in f.read_text()]
    assert met_menu == []


def test_pagina_zonder_hoofdbalk_houdt_een_weg_terug():
    """Zonder hoofdbalk is het eigen menu de enige weg terug; dat menu blijft."""
    for pad in s.ZONDER_BALK:
        f = STATIC / (pad.strip("/") + ".html")
        if f.exists() and pad != "/semantiek":
            assert 'href="/"' in f.read_text(), pad
