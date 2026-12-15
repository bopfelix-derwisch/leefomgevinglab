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


def test_waarneming_eigen_opgave_en_referentie_beslist_niemand():
    for o in ["meting", "emissie", "stof", "bedrijf", "begrip"]:
        assert [r["laag"] for r in m.beslist(o, None)] == ["niemand"], o


def test_regels_komen_van_alle_vier_de_bestuurslagen():
    assert {r["laag"] for r in m.beslist("regel", None)} == {"rijk", "provincie", "waterschap", "gemeente"}


def test_seveso_bij_de_provincie():
    assert [r["laag"] for r in m.beslist("besluit", "ev")] == ["provincie"]
