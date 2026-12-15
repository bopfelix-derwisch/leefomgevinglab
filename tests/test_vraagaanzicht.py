"""Het vraagaanzicht: kan · mag · gebeurt · gemeld, doorvertaald naar de architectuur.

Objecten en plekken komen uit de stelselmaquette. Wat hier bewaakt wordt zijn de drie eigen
tabellen (vragen, omgevingen met beheerders, beslissers) en dat ze op de maquette blijven
aansluiten: een nieuw systeemlabel of object in de maquette moet hier opvallen.
"""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import stelselmaquette as sm
from leefomgevinglab.usecases import structuur
from leefomgevinglab.usecases import vraagaanzicht as m
from leefomgevinglab.usecases import vth_bronnen

STATIC = Path(__file__).resolve().parents[1] / "src" / "leefomgevinglab" / "static"
PAGINA = STATIC / "vraagaanzicht.html"


# -- vragen, omgevingen en beheerders ---------------------------------------------------------

def test_vier_vragen_met_de_kleuren_van_kmg():
    assert m.VRAAG_IDS == ["kan", "mag", "gebeurt", "gemeld"]
    assert {v["id"]: v["kleur"] for v in m.VRAGEN} == {
        "kan": "#2ecc8f", "mag": "#e8b84b", "gebeurt": "#4fc3f7", "gemeld": "#b388ff"}


def test_indeling_per_vraag_zoals_in_het_ontwerp():
    per = {v["id"]: v["objecten"] for v in m.VRAGEN}
    assert per["kan"] == ["regel", "activiteit", "locatie", "begrip"]
    assert per["mag"] == ["besluit", "voorschrift", "aanvraag", "activiteit", "risicobron", "bedrijf"]
    assert per["gebeurt"] == ["meting", "inspectie", "maatregel", "stof"]
    assert per["gemeld"] == ["emissie", "aanvraag", "stof", "bedrijf"]


def test_elk_object_hoort_bij_een_vraag_of_is_uitgesloten_met_reden():
    in_vraag = {o for v in m.VRAGEN for o in v["objecten"]}
    assert in_vraag <= set(sm.OBJECT)
    assert set(m.UITGESLOTEN) == {"gezag"} and m.UITGESLOTEN["gezag"]
    assert in_vraag | set(m.UITGESLOTEN) == set(sm.OBJECT)


def test_elk_systeemlabel_hoort_bij_precies_een_omgeving():
    labels = {p["systeem"] for o in sm.OBJECTEN for pl in o["plekken"].values() for p in pl}
    for label in labels:
        treffers = [(len(x), o["id"]) for o in m.OMGEVINGEN for x in o["match"] if label.startswith(x)]
        assert treffers, label
        langste = max(treffers)[0]
        assert len([t for t in treffers if t[0] == langste]) == 1, label


def test_beheerders_bestaan_en_hebben_een_bron():
    for o in m.OMGEVINGEN:
        assert o["beheert"], o["id"]
        for b in o["beheert"]:
            assert m.BEHEERDERS[b]["laag"] in m.BESTUURSLAGEN and m.BEHEERDERS[b]["bron"]


def test_beheerders_uit_de_bronnencatalogus_zijn_hergebruikt():
    houder = {b["id"]: b["houder"] for b in vth_bronnen.BRONNEN}
    assert "Kadaster" in houder["bag"] and m.omgeving_van("BAG en BGT")["beheert"][0] == "kadaster"
    assert "RIVM" in houder["rev"] and m.omgeving_van("REV: vergunningnummer")["beheert"] == ["rivm"]
    assert m.omgeving_van("LMA: landelijke melding")["beheert"] == ["rws"]
    assert m.omgeving_van("geluidregister: plafond als getal")["beheert"] == ["rivm"]


# -- wie beslist ------------------------------------------------------------------------------

def test_elk_object_in_een_vraag_heeft_een_beslisser():
    for o in {o for v in m.VRAGEN for o in v["objecten"]}:
        assert m.BESLIST[o]["standaard"], o


def test_elke_beslisregel_heeft_een_grondslag_of_is_lezing():
    for o, per in m.BESLIST.items():
        assert set(per) <= {"standaard", "water", "ev", "geluid", "afval"}, o
        for regels in per.values():
            for r in regels:
                assert m.BESTUURSLAGEN[r["laag"]]["beslist"], (o, r)
                assert r["grondslag"] or r["lezing"], (o, r)
                assert r["toelichting"]


def test_brk_en_bro_hebben_een_omgeving_met_beheerder():
    assert m.omgeving_van("BRK (kadastrale percelen)")["beheert"] == ["kadaster"]
    assert m.omgeving_van("BRO (grondwater en bodem)")["beheert"] == ["tno"]
    assert m.BEHEERDERS["tno"]["laag"] == "rijk"
    assert m.BEHEERDERS["tno"]["bron"] in {b["id"] for b in vth_bronnen.BRONNEN}


def test_waarneming_eigen_opgave_en_referentie_beslist_niemand():
    for o in ["meting", "emissie", "stof", "bedrijf", "begrip"]:
        assert [r["laag"] for r in m.beslist(o, None)] == ["niemand"], o


def test_regels_komen_van_alle_vier_de_bestuurslagen():
    assert {r["laag"] for r in m.beslist("regel", None)} == {"rijk", "provincie", "waterschap", "gemeente"}


def test_seveso_bij_de_provincie():
    assert [r["laag"] for r in m.beslist("besluit", "ev")] == ["provincie"]


# -- paden, links en het gat ------------------------------------------------------------------

@pytest.mark.parametrize("stop", sm.STOP_IDS)
def test_links_verwijzen_naar_bestaande_knopen(stop):
    d = m.analyse(stop)
    ids = {k["id"] for kol in d["knopen"].values() for k in kol}
    assert all(kol for kol in d["knopen"].values())
    for l in d["links"]:
        assert l["van"] in ids and l["naar"] in ids and l["paden"]


def _telt(x):
    lagen = {m.BEHEERDERS[b]["laag"] for b in x["beheert"]}
    return x["beslist"] != ["niemand"] and not lagen <= {"onbekend", "niemand"}


def test_ontbrekende_plek_gaat_naar_niemand_en_telt_niet_in_het_gat():
    p = [p for p in m.paden("nu", "gebeurt") if p["object"] == "maatregel" and p["rol"] == "ontbreekt"]
    assert p and p[0]["omgeving"] == "niemand" and p[0]["beheert"] == ["niemand"] and not _telt(p[0])
    assert m.gat("nu")["plekken"] == len({(x["object"], x["zone"], x["rij"], x["systeem"])
                                          for x in m.paden("nu") if _telt(x)})


def test_object_buiten_het_thema_verdwijnt():
    ids = {k["id"] for k in m.analyse("nu", thema="water")["knopen"]["object"]}
    assert "obj:risicobron" not in ids


def test_gat_telt_een_plek_een_keer_ook_in_twee_vragen():
    aanvraag = [p for p in m.paden("nu") if p["object"] == "aanvraag" and _telt(p)]
    assert {p["vraag"] for p in aanvraag} == {"mag", "gemeld"}
    uniek = {(p["zone"], p["rij"], p["systeem"]) for p in aanvraag}
    assert len(aanvraag) == 2 * len(uniek)  # elke plek twee keer als pad ...
    assert m.gat("nu")["plekken"] < len([p for p in m.paden("nu") if _telt(p)])  # ... maar één keer geteld


def test_rev_kopie_van_seveso_besluit_is_een_gat():
    p = [p for p in m.paden("nu", "mag", "ev") if p["object"] == "besluit" and p["omgeving"] == "rev"]
    assert p[0]["beslist"] == ["provincie"] and p[0]["beheert"] == ["rivm"]
    assert "besluit" in m.gat("nu", "ev")["gat_objecten"]


def test_doelbeeld_heeft_minder_kopieen_dan_nu():
    kopie = lambda s: sum(1 for p in m.paden(s) if p["rol"] == "kopie")
    assert kopie("doel") < kopie("nu")


def test_niet_belegd_beheer_wordt_apart_geteld_en_niet_als_gesloten_gat():
    """In het doelbeeld staan veel plekken in dataspaces zonder aangewezen beheerder. Dat is
    geen gesloten gat, en de telling moet dat zeggen in plaats van het weg te laten."""
    nu, doel = m.gat("nu"), m.gat("doel")
    assert nu["onbelegd_plekken"] == 0
    assert doel["onbelegd_plekken"] > 0
    assert doel["onbelegd_plekken"] == len({(p["object"], p["zone"], p["rij"], p["systeem"])
                                            for p in m.paden("doel")
                                            if p["beheert"] == ["onbelegd"] and p["beslist"] != ["niemand"]})


# -- route, API, indeling ---------------------------------------------------------------------

def test_route_en_api(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    c = TestClient(app)
    r = c.get("/vraagaanzicht")
    assert r.status_code == 200 and "/api/vraagaanzicht" in r.text and 'id="lab-hoofdbalk"' in r.text
    d = c.get("/api/vraagaanzicht?stop=doel&vraag=mag&thema=alle").json()
    assert {k["id"] for k in d["knopen"]["vraag"]} == {"vraag:mag"}


@pytest.mark.parametrize("q,geldig", [("stop=xyz", "federeren"), ("vraag=foo", "gebeurt"),
                                     ("thema=lucht", "geluid")])
def test_ongeldige_parameter_geeft_400(q, geldig, monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    r = TestClient(app).get(f"/api/vraagaanzicht?{q}")
    assert r.status_code == 400 and geldig in r.json()["detail"]


def test_staat_in_de_indeling_onder_eenheid_van_taal():
    p = {x["pad"]: x for x in structuur._EIGEN}["/vraagaanzicht"]
    assert p["tab"] == "taal" and p["soort"] == "model" and p["label"] == "Vraagaanzicht"


def test_vindbaar_vanaf_home_en_de_maquette_en_kaart_klopt():
    home = (STATIC / "index.html").read_text()
    g = m.gat("nu")
    assert 'href="/vraagaanzicht"' in home and 'href="/vraagaanzicht"' in (STATIC / "stelselmaquette.html").read_text()
    assert f'Op {g["gat_plekken"]} van {g["plekken"]} plekken beheert een andere bestuurslaag dan die erover beslist' in home


# -- de pagina --------------------------------------------------------------------------------

def test_pagina_ontsnapt_alle_tekst():
    html = PAGINA.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:k|l|p|r|v|o|b|d|t|g|x)\.\w+(?:\.\w+)?\}", script)


def test_geen_persoonsnamen_of_documentlinks():
    tekst = PAGINA.read_text() + Path(m.__file__).read_text()
    assert ".pdf" not in tekst.lower() and "sharepoint" not in tekst.lower()


def test_pagina_kent_lege_combinaties_en_mobiel():
    html = PAGINA.read_text()
    assert "Geen paden voor deze combinatie" in html
    assert "@media (max-width: 760px)" in html and "overflow-x: auto" in html


def test_telling_volgt_het_vraagfilter():
    """Met een vraag gekozen telt het gat alleen de objecten van die vraag."""
    d = m.analyse("nu", "mag", "ev")
    mag = set(m.VRAAG["mag"]["objecten"])
    assert set(d["telling"]["gat_objecten"]) <= mag
    assert d["telling"]["plekken"] == m.gat("nu", "ev", "mag")["plekken"]



# -- eindcontrole -----------------------------------------------------------------------------

def test_herkomst_legt_de_regel_van_het_gat_uit():
    """De zin over het gat is grof: hij vergelijkt bestuurslagen, niet organisaties. Dat moet
    erbij staan, anders leest "de rest" als: daar beheert wie beslist."""
    h = {x["wat"]: x["tekst"] for x in m.analyse("nu")["herkomst"]}
    assert "Het gat" in h and "bestuurslaag" in h["Het gat"] and "zaaksysteem" in h["Het gat"]


def test_lma_uitzondering_geldt_alleen_op_de_lma_plek():
    ps = [p for p in m.paden("nu", "mag", "afval") if p["object"] == "aanvraag"]
    per = {p["omgeving"]: p["beslist"] for p in ps}
    assert per["lma"] == ["niemand"]
    assert "gemeente" in per["zaak"] and "niemand" not in per["zaak"]
    alle = {p["omgeving"]: p["beslist"] for p in m.paden("nu", "mag") if p["object"] == "aanvraag"}
    assert "niemand" not in alle["zaak"] and "niemand" not in alle["loket"]


def test_knoopgetal_is_het_aantal_paden_erdoor():
    d = m.analyse("nu")
    for kol in d["knopen"].values():
        for k in kol:
            door = {pid for l in d["links"] if k["id"] in (l["van"], l["naar"]) for pid in l["paden"]}
            assert k["n"] == len(door), k["id"]


def test_rijksregels_onder_ow_4_3_noemen_geen_bkl():
    r = [x for x in m.BESLIST["regel"]["standaard"] if x["grondslag"] == "Omgevingswet art. 4.3"]
    assert r and "Bkl" not in r[0]["toelichting"]


def test_geen_lezing_naast_een_wetsartikel():
    """Een toelichting met een artikel zegt alleen wat dat artikel zegt."""
    for per in m.BESLIST.values():
        for regels in per.values():
            for x in regels:
                if x["grondslag"]:
                    assert "lpg" not in x["toelichting"].lower() and "meestal" not in x["toelichting"], x
