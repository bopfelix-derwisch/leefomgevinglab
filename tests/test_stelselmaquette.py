"""De stelselmaquette: informatieobjecten op vier gebieden, van nu naar federatief.

Wat hier bewaakt wordt is vooral wat de maquette van elders leent: de plateaus en de fasetekst
uit de roadmap, en de oordelen uit /modellen, /digiv, /rmba en /imgeluid. Valt een van die
verwijzingen weg, dan moet dat hier opvallen en niet stil uit het paneel verdwijnen.
"""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import maquette
from leefomgevinglab.usecases import stelselmaquette as m

STATIC = Path(__file__).resolve().parents[1] / "src" / "leefomgevinglab" / "static"
PAGINA = STATIC / "stelselmaquette.html"


def test_vier_gebieden_en_vier_stappen():
    assert [z["id"] for z in m.ZONES] == ["aanbod", "thema", "proces", "vraag"]
    assert all(3 <= len(z["rijen"]) <= 4 for z in m.ZONES)
    assert m.STOP_IDS == ["nu", "portalen", "federeren", "doel"]
    assert set(m.PORTALEN) == set(m.STOP_IDS)


def test_stappen_lenen_hun_plateau_uit_de_roadmap():
    plateaus = {p["id"]: p for p in maquette.PLATEAUS}
    for s in m.STOPS:
        assert s["roadmap"]["naam"] == plateaus[s["plateau"]]["naam"]


def test_elk_object_staat_in_elke_stap_op_bestaande_plekken():
    rijen = {(z["id"], r["id"]) for z in [*m.ZONES, m.STELSEL, m.BASIS] for r in z["rijen"]}
    for o in m.OBJECTEN:
        assert set(o["plekken"]) == set(m.STOP_IDS), o["id"]
        for s, pl in o["plekken"].items():
            assert pl, (o["id"], s)
            for p in pl:
                assert (p["zone"], p["rij"]) in rijen, (o["id"], s, p)
                assert p["rol"] in m.ROLLEN and p["rol"] != "product", (o["id"], s, p)
            plekken = [(p["zone"], p["rij"]) for p in pl]
            assert len(plekken) == len(set(plekken)), f"{o['id']} staat in {s} twee keer op één plek"
            assert any(p["rol"] == "bron" for p in pl), f"{o['id']} heeft in {s} geen bron"


def test_een_rij_past_op_de_maquette():
    """Acht blokjes per rij (twee rijen van vier); daarboven schuiven ze over elkaar."""
    for s in m.STOP_IDS:
        tel = {}
        for o in m.OBJECTEN:
            for p in o["plekken"][s]:
                tel[(p["zone"], p["rij"])] = tel.get((p["zone"], p["rij"]), 0) + 1
        for p in m.PRODUCTEN:
            tel[("vraag", p["rij"])] = tel.get(("vraag", p["rij"]), 0) + 1
        assert max(tel.values()) <= 8, (s, max(tel.items(), key=lambda x: x[1]))


def test_het_doelbeeld_heeft_geen_portalen_en_bijna_geen_kopieen():
    t = m.telling()["per_stop"]
    assert t["doel"]["portalen"] == 0 and t["nu"]["portalen"] > t["portalen"]["portalen"]
    assert t["doel"]["kopie"] < t["nu"]["kopie"]
    # De enige kopie die blijft is de wettelijke bekendmaking van regels, en dat staat erbij.
    over = [o for o in m.OBJECTEN for p in o["plekken"]["doel"] if p["rol"] == "kopie"]
    assert all(o.get("noot") for o in over)


def test_landelijke_voorzieningen_zijn_geen_procesdataspace():
    """DSO-LV (LVBB, Ozon, Omgevingsloket, Stelselcatalogus) en IPLO staan op de plaat in het
    knooppunt als landelijke voorziening. Ze horen in de strook, nooit in een dataspace."""
    stelsel = re.compile(r"LVBB|DSO|Ozon|Omgevingsloket|Stelselcatalogus|IPLO")
    gezien = set()
    for o in m.OBJECTEN:
        for s, pl in o["plekken"].items():
            for p in pl:
                if stelsel.search(p["systeem"]):
                    assert p["zone"] == "stelsel", (o["id"], s, p)
                    gezien.add(o["id"])
    assert gezien == {"regel", "aanvraag", "begrip"}
    assert "stelsel" not in [z["id"] for z in m.ZONES]
    assert all(not str(g.get("voor") or "").startswith("stelsel") for st in m.PORTALEN.values() for g in st)


def test_basisregistraties_zijn_een_eigen_laag_die_niet_verandert():
    plekken = {s: sorted((o["id"], p["rij"], p["rol"], p["systeem"]) for o in m.OBJECTEN
                         for p in o["plekken"][s] if p["zone"] == "basis") for s in m.STOP_IDS}
    assert plekken["nu"] and all(v == plekken["nu"] for v in plekken.values())
    assert {x[0] for x in plekken["nu"]} == {"bedrijf", "locatie", "gezag", "stof", "meting"}
    assert all(x[2] == "bron" for x in plekken["nu"])
    assert "basis" not in [z["id"] for z in m.ZONES]


def test_een_basisregistratie_staat_nergens_anders_als_bron():
    basisreg = re.compile(r"Handelsregister|\bBAG\b|\bBGT\b|\bBRK\b|\bBRO\b|"
                          r"organisatieregister|Aquo-domeintabel")
    for o in m.OBJECTEN:
        for s, pl in o["plekken"].items():
            for p in pl:
                if p["rol"] == "bron" and basisreg.search(p["systeem"]):
                    assert p["zone"] == "basis", (o["id"], s, p)


def test_basislaag_heeft_ook_brk_bro_en_de_referentiegegevens():
    assert [r["id"] for r in m.BASIS["rijen"]] == ["hr", "bag", "brk", "bro", "oin", "aquo"]
    assert "referentie" not in [r["id"] for r in m.ZONE["aanbod"]["rijen"]]
    for obj, rij in [("gezag", "oin"), ("stof", "aquo"), ("locatie", "brk"), ("meting", "bro")]:
        for s in m.STOP_IDS:
            assert any(p["zone"] == "basis" and p["rij"] == rij and p["rol"] == "bron"
                       for p in m.OBJECT[obj]["plekken"][s]), (obj, s)
    assert not [p for o in m.OBJECTEN for pl in o["plekken"].values() for p in pl
                if p["zone"] == "aanbod" and p["rij"] == "referentie"]


def test_referentiegegevens_heten_geen_basisregistratie():
    """OIN en Aquo/CAS staan in de laag, maar zijn wettelijk geen basisregistratie."""
    rij = {r["id"]: r["naam"] for r in m.BASIS["rijen"]}
    assert "referentie" in rij["oin"] and "referentie" in rij["aquo"]
    assert "referentie" not in rij["brk"] and "referentie" not in rij["bro"]
    assert "geen basisregistratie" in m.BASIS["wat"]


def test_de_landelijke_voorzieningen_blijven_in_2037():
    for o in ("regel", "aanvraag", "begrip"):
        assert all(any(p["zone"] == "stelsel" for p in m.OBJECT[o]["plekken"][s]) for s in m.STOP_IDS)


def test_portalen_wijzen_naar_bestaande_rijen():
    rijen = {f'{z["id"]}:{r["id"]}' for z in m.ZONES for r in z["rijen"]}
    for g in m.PORTALEN["nu"]:
        assert "voor" in g and (g["voor"] is None or g["voor"] in rijen), g["id"]
    for s in ("portalen", "federeren"):
        assert all("voor" not in g for g in m.PORTALEN[s])
    assert all(g.get("afbouwend") for g in m.PORTALEN["federeren"])


def test_elke_bewijsverwijzing_bestaat_nog():
    """Hernoemt iemand een begrip op /modellen of /digiv, dan valt dat hier op."""
    for o in m.OBJECTEN:
        assert len(m.bewijs(o)) == len(o["bewijs"]), (o["id"], o["bewijs"])


def test_sleutelstatus_volgt_uit_de_oordelen():
    o = {"bewijs": [("modellen", "Wie het uitvoert"), ("modellen", "De vestiging")]}
    assert m.sleutelstatus(o)["status"] == "gedeeld"
    o = {"bewijs": [("modellen", "De stof"), ("digiv", "stof met CAS-nummer")]}
    assert m.sleutelstatus(o)["status"] == "ontbreekt"
    o = {"bewijs": [("modellen", "De plek"), ("digiv", "geometrie of BAG")]}
    assert m.sleutelstatus(o)["status"] == "deels"
    assert m.sleutelstatus({"bewijs": []})["status"] == "onbekend"


def test_producten_gebruiken_bestaande_objecten():
    rijen = {r["id"] for r in m.ZONE["vraag"]["rijen"]}
    for p in m.PRODUCTEN:
        assert p["rij"] in rijen and set(p["gebruikt"]) <= set(m.OBJECT), p["id"]


def test_verhalen_kiezen_iets_wat_bestaat():
    for v in m.VERHALEN:
        assert [s["stop"] for s in v["stappen"]] == m.STOP_IDS
        for s in v["stappen"]:
            assert s["kies"] in m.OBJECT or s["kies"] in m.PRODUCT


def test_het_risicobronverhaal_citeert_de_roadmap():
    fasen = next(v for v in maquette.VOORZIENINGEN if v["id"] == "rev")["fasen"]
    v = next(v for v in m.VERHALEN if v["id"] == "risicobron")
    for s, stap in zip(m.STOPS, v["stappen"]):
        assert stap["txt"] == fasen[s["plateau"]] + "."


def test_de_risicobron_verhuist_naar_de_bron():
    """De beweging die de roadmap voor het REV beschrijft, moet de maquette ook laten zien."""
    r = m.OBJECT["risicobron"]["plekken"]
    assert [p["zone"] for p in r["nu"] if p["rol"] == "bron"] == ["thema"]
    assert [p["zone"] for p in r["doel"] if p["rol"] == "bron"] == ["aanbod"]


def test_veranderingen_tussen_twee_stappen():
    v = {x["object"]: x for x in m.veranderingen("portalen", "federeren")}
    assert "besluit" in v and any("verwijzing" in z for z in v["besluit"]["zinnen"])
    assert m.veranderingen("nu", "nu") == []


def test_kaart_op_home_klopt_met_de_telling():
    s = m.telling()["sleutels"]
    kaart = (f'Van {len(m.OBJECTEN)} sleutels: {s["gedeeld"]} gedeeld, {s["deels"]} deels, '
             f'{s["ontbreekt"]} ontbreken, {s["onbekend"]} niet onderzocht')
    assert kaart in (STATIC / "index.html").read_text()


def test_route_en_api(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    c = TestClient(app)
    r = c.get("/stelselmaquette")
    assert r.status_code == 200 and "/api/stelselmaquette" in r.text
    d = c.get("/api/stelselmaquette").json()
    assert len(d["objecten"]) == len(m.OBJECTEN) and d["objecten"][0]["sleutelstatus"]["status"]
    assert set(d["veranderingen"]) == set(m.STOP_IDS[1:])


def test_pagina_is_te_vinden():
    """Home linkt er zelf naar; vanaf /maquette doen de subtabs het (geserveerde pagina)."""
    from fastapi.testclient import TestClient
    from leefomgevinglab.geluidsmeter.api import app
    assert 'href="/stelselmaquette"' in (STATIC / "index.html").read_text()
    assert 'href="/stelselmaquette"' in TestClient(app).get("/maquette").text


def test_pagina_ontsnapt_alle_tekst():
    html = PAGINA.read_text()
    script = html[html.rindex("const esc"):]
    assert not re.findall(r"\$\{(?:r|s|b|e|x|k|g|p|it|t|c|d|o|v|i|st|z|h)\.\w+(?:\.\w+)?\}", script)


def test_geen_persoonsnamen_of_documentlinks():
    """De platen zijn interne concepten: de pagina noemt ze, maar linkt er niet naar."""
    tekst = PAGINA.read_text() + Path(m.__file__).read_text()
    assert ".pdf" not in tekst.lower() and "sharepoint" not in tekst.lower()
