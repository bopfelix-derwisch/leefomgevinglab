"""IMGeluid naast de vergunningkant: klopt elke verwijzing naar het model, en de feedtoets?

De pagina noemt bij elk begrip de IMGeluid-velden waar de uitspraak op leunt. Die moeten in de
momentopname staan. De bevindingen moeten vallen zodra het model ze tegenspreekt. De feedtoets
draait hier op een vaste feed, zonder netwerk.
"""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import imgeluid as ig
from leefomgevinglab.usecases.imgeluid_parse import parse_catalogus

STATIC = Path(__file__).parent.parent / "src" / "leefomgevinglab" / "static"
PUBLIC = Path(__file__).parent.parent / "src" / "leefomgevinglab" / "geluidsmeter" / "static" / "public.html"

FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Geluidregister - Publicaties</title>
<item><title>a</title>
  <category domain="bronhouder">Gemeente A</category><category domain="geluidbron">windturbine</category>
  <category domain="systematiek">anders</category><category domain="type aanlevering">vaststelling</category>
  <pubDate>Tue, 08 Dec 2026 23:00:00 GMT</pubDate></item>
<item><title>b</title>
  <category domain="bronhouder">Provincie B</category><category domain="geluidbron">zeilboot</category>
  <category domain="systematiek">GPP</category><category domain="type aanlevering">monitoringresultaat</category>
  <pubDate>Mon, 01 Apr 2024 22:00:00 GMT</pubDate></item>
</channel></rss>"""


@pytest.fixture(autouse=True)
def geen_netwerk(monkeypatch):
    monkeypatch.setattr(ig, "_haal_feed", lambda: FEED)
    monkeypatch.setitem(ig._FEED, "data", None)


@pytest.fixture
def a():
    return ig.analyse()


# --- elke verwijzing bestaat ------------------------------------------------------------------

def test_elk_genoemd_veld_bestaat_in_het_model():
    for r in ig.VERGELIJKING:
        assert r["velden"], r["begrip"]
        for v in r["velden"]:
            assert ig.veld_bestaat(v), v


def test_het_model_is_compleet_uitgelezen(a):
    t = a["telling"]
    assert t["objecttypen"] == 44 and t["pakketten"] == 7
    assert t["attributen"] > 150 and t["waardelijsten"] >= 20
    assert all(k["definitie"] for n, k in ig.MODEL["objecttypen"].items() if n != "GemonitordObject")


def test_de_waardelijsten_achter_de_feed():
    e = ig.MODEL["enums"]
    assert len(e["Geluidbron"]) == 10 and "windturbine" in e["Geluidbron"]
    assert e["Systematiek"] == ["GPP", "BGE", "anders"]
    assert set(e["Documenttype"]) == {"besluit", "melding", "monitoringrapportage"}
    assert "monitoringresultaat" in e["Gegevenscollectietype"]


# --- de bevindingen houden stand ------------------------------------------------------------

def test_herkomstcollectie_hangt_nergens_aan(a):
    """Valt zodra een objecttype de gegevensgroep met de KvK-nummers gaat gebruiken."""
    assert set(ig.MODEL["gegevensgroepen"]["HerkomstCollectie"]["attributen"]) == {"bronhouder", "leverancier"}
    assert ig.MODEL["gegevensgroepen"]["HerkomstCollectie"]["attributen"]["bronhouder"]["formaat"] == "KvKNummer"
    assert a["herkomst_gebruikt_door"] == []


def test_geen_bedrijf_in_het_model():
    namen = " ".join(list(ig.MODEL["objecttypen"]) + [a for k in ig.MODEL["objecttypen"].values()
                                                       for a in list(k["attributen"]) + list(k["relaties"])]).lower()
    # 'bedrijfsduurcorrectie' is een geluidterm (correctie per dagdeel), geen bedrijf
    for w in ("bedrijf(?!sduur)", "vestiging", "inrichting", "kvk", "activiteit", "vergunning"):
        assert not re.search(w, namen), w


def test_de_norm_is_een_getal():
    gpp = ig.MODEL["objecttypen"]["Geluidproductieplafondobject"]["attributen"]
    assert gpp["geluidproductieplafond"]["formaat"] == "Decimal"
    assert gpp["geluidproductieplafond"]["kardinaliteit"] == "1"


def test_het_besluit_is_een_link():
    dv = ig.MODEL["objecttypen"]["Documentverwijzing"]["attributen"]
    assert dv["linkNaarDocument"]["formaat"] == "URI" and dv["linkNaarDocument"]["kardinaliteit"] == "1"


def test_norm_en_naleving_in_een_model():
    mr = ig.MODEL["objecttypen"]["Monitoringresultaat"]
    assert "monitoringwaarde" in mr["attributen"] and "gemonitordObject" in mr["relaties"]


# --- feed ------------------------------------------------------------------------------------

def test_feedtoets_vindt_afwijkende_waarden():
    f = ig.feed_analyse(FEED)
    assert f["aantal"] == 2 and f["bronhouders"] == 2
    assert f["toets"]["geluidbron"]["afwijkend"] == ["zeilboot"]
    assert f["toets"]["systematiek"]["afwijkend"] == []
    assert "BGE" in f["toets"]["systematiek"]["ongebruikt"]
    assert f["toets"]["type aanlevering"]["waardelijst"] == "Gegevenscollectietype"


def test_feeddatum_in_nederlandse_tijd():
    """23:00 GMT op 8 december is 9 december in Nederland."""
    f = ig.feed_analyse(FEED)
    assert f["recent"][0]["datum"] == "2026-12-09"
    assert (f["van"], f["tot"]) == ("2024-04-02", "2026-12-09")


def test_feed_valt_netjes_terug(monkeypatch):
    def stuk():
        raise ig.httpx.ConnectError("weg")
    monkeypatch.setattr(ig, "_haal_feed", stuk)
    f = ig.feed()
    assert f["aantal"] == 0 and "niet bereikbaar" in f["fout"]


def test_feed_houdt_laatste_goede_stand(monkeypatch):
    goed = ig.feed()
    monkeypatch.setitem(ig._FEED, "t", 0.0)  # verlopen
    monkeypatch.setattr(ig, "_haal_feed", lambda: b"<rss><kapot")
    f = ig.feed()
    assert f["aantal"] == goed["aantal"] and "oudere stand" in f["fout"]


def test_feed_weigert_entiteiten():
    bom = b"""<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss>&b;</rss>"""
    with pytest.raises(Exception):
        ig.feed_analyse(bom)


# --- eerlijk over de toegang ------------------------------------------------------------------

def test_toegang_zegt_wat_wel_en_niet(a):
    t = a["toegang"]
    assert "Validatie-API" in t["api"] and "niet" in t["api"].lower()
    assert "geen bestanden gedownload" in t["niet_gedaan"]
    assert "Geen WFS" in t["geen"]


def test_geen_persoonsnamen_uit_de_versiehistorie():
    """De uitwisselstandaard noemt reviewers bij naam; die horen niet op de pagina."""
    tekst = str(ig.analyse()) + (STATIC / "imgeluid.html").read_text()
    for naam in ("Skornsek", "Teeuwisse", "Lolkema", "Bakker", "Zwaansdijk", "de Vries"):
        assert naam not in tekst


# --- tellingen en pagina's --------------------------------------------------------------------

def test_telling_klopt_en_staat_op_home(a):
    t = a["telling"]
    assert t["koppelt_ja"] + t["koppelt_deels"] + t["koppelt_nee"] == t["begrippen"]
    kaart = (f'Van {t["begrippen"]} begrippen: {t["koppelt_ja"]} koppelbaar, '
             f'{t["koppelt_deels"]} deels, {t["koppelt_nee"]} niet')
    assert kaart in (STATIC / "index.html").read_text()


def test_parse_catalogus_leest_respec():
    html = """<title>IMGeluid 9</title>
<h4><bdi>4.9.1 </bdi>Geluid&shy;bron</h4>
<section id="global_class_IMGeluid_Geluidbron"><table><tr><th scope="row">Definitie</th><td><p>Een bron.</p></td></tr></table></section>
<section id="detail_attribute_IMGeluid_Geluidbron_sterkte"><table><tr><th scope="row">Formaat</th><td>Decimal</td></tr><tr><th scope="row">Kardinaliteit</th><td>1</td></tr></table></section>
<section id="detail_class_IMGeluid_Dagdeel"><h3>5.1 Enumeratie details Dagdeel</h3>
<table><tr><td>Dagdelen</td></tr></table><table><tr><th scope="col">Waarde</th></tr><tr><th scope="row">dag</th><td></td></tr><tr><th scope="row">nacht</th><td></td></tr></table></section>"""
    m = parse_catalogus(html)
    assert m["titel"] == "IMGeluid 9"
    assert m["objecttypen"]["Geluidbron"]["definitie"] == "Een bron."
    assert m["objecttypen"]["Geluidbron"]["attributen"]["sterkte"] == {"formaat": "Decimal", "kardinaliteit": "1"}
    assert m["enums"]["Dagdeel"] == ["dag", "nacht"]


def test_paginas_en_api_zijn_bereikbaar(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    c = TestClient(app)
    r = c.get("/imgeluid")
    assert r.status_code == 200 and "/api/imgeluid" in r.text
    j = c.get("/api/imgeluid").json()
    assert j["telling"]["objecttypen"] == 44 and j["feed"]["aantal"] == 2
    m = c.get("/api/imgeluid/meting").json()
    assert len(m["rijen"]) == 3 and len(m["recent"]) == 2 and m["feed"]["aantal"] == 2


def test_pagina_is_vanuit_de_navigatie_bereikbaar():
    """Home linkt er zelf naar; elders doen de hoofdbalk en de subtabs het (geserveerde pagina)."""
    from fastapi.testclient import TestClient
    from leefomgevinglab.geluidsmeter.api import app
    assert 'href="/imgeluid"' in (STATIC / "index.html").read_text()
    c = TestClient(app)
    for pad in ('/modellen', '/vth', '/rmba', '/digiv'):
        assert 'href="/imgeluid"' in c.get(pad).text, pad
    assert 'href="/imgeluid"' in PUBLIC.read_text()


@pytest.mark.parametrize("pad", [STATIC / "imgeluid.html", PUBLIC])
def test_paginas_ontsnappen_alle_tekst(pad):
    html = pad.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:r|s|b|e|x|i|f|d|t|a)\.\w+(?:\.\w+)?\}", script)


def test_geluidspagina_legt_uit_waarom_niet_te_toetsen():
    assert "/api/imgeluid/meting" in PUBLIC.read_text()
    assert "niet tegen een plafond te toetsen" in ig.METING_WAAROM_NIET
