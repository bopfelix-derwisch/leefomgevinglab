"""Digi-V naast CIM-VTH-Flo en het REV: klopt elke verwijzing naar het afgeleide model?

De pagina zegt telkens welke Digi-V-velden een uitspraak dragen. Die velden moeten in de
momentopname bestaan; anders beschrijft de pagina een model dat er niet is. En de herkomst moet
eerlijk blijven: een afgeleid API-model, niet bevraagd, geen open API.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import digiv as dv

STATIC = Path(__file__).parent.parent / "src" / "leefomgevinglab" / "static"


@pytest.fixture(scope="module")
def a():
    return dv.analyse()


def _client(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    return TestClient(app)


# --- elke verwijzing bestaat ------------------------------------------------------------------

def test_elk_genoemd_veld_bestaat_in_het_afgeleide_model(a):
    for r in a["vergelijking"] + a["actueel"]:
        assert r["velden"], r.get("begrip") or r.get("kop")
        for v in r["velden"]:
            assert dv.veld_bestaat(v), v


def test_de_kern_van_altijd_actueel_staat_in_het_model():
    """Lineage met vorige/volgende versie, stop en ontwerp: zonder deze vier geen consolidatie."""
    v = dv.MODEL["entiteiten"]["Voorschrift"]
    for veld in ("Lineage", "Vorig", "Volgend", "Stop_Lineage", "Ontwerp", "ObjectStatus"):
        assert veld in v
    assert set(dv.MODEL["enums"]["BesluitSchemaStatus"]) == {"Ontwerp", "Bevroren", "Opmerking",
                                                              "Publicatie"}


def test_zeven_objecten_dragen_een_versieketen(a):
    met = {n for n, v in dv.MODEL["entiteiten"].items() if "Lineage" in v}
    assert met == {"Bedrijf", "BevoegdGezag", "Besluit", "Hoofdstuk", "Paragraaf",
                   "Subparagraaf", "Voorschrift"}
    assert a["telling"]["met_lineage"] == 7


# --- de bevindingen houden stand ------------------------------------------------------------

def test_geen_stelselsleutel_in_het_model():
    """De bevinding 'geen enkele stelselsleutel' -- valt zodra een van deze velden verschijnt."""
    alle = {v.lower() for e in dv.MODEL["entiteiten"].values() for v in e}
    for sleutel in ("imow", "oin", "bag", "geometrie", "vestigingsnummer", "cas"):
        assert not any(sleutel in v for v in alle), sleutel


def test_kvk_is_de_enige_brug_en_optioneel():
    kvk = dv.MODEL["entiteiten"]["Bedrijf"]["KVKNummer"]
    assert kvk["nullable"]


def test_emissie_is_een_tekstveld():
    e = dv.MODEL["entiteiten"]["EmImIssie"]
    assert set(e) == {"ID", "Voorschrift", "Gegeven"}
    assert e["Gegeven"]["type"] == "string"


def test_de_brug_voorschrift_activiteit_installatie_bestaat():
    v = dv.MODEL["entiteiten"]["VoorschriftActiviteitInstallatie"]
    assert {"Voorschrift_lineage", "Bedrijf_activiteit", "Bedrijf_installatie"} <= set(v)


# --- eerlijk over de herkomst ---------------------------------------------------------------

def test_herkomst_zegt_afgeleid_en_niet_bevraagd(a):
    assert "afgeleid" in a["bronnen"]["digiv"]["soort"]
    assert "niet bevraagd" in a["api"]["niet_gedaan"]
    assert "geen open" in (STATIC / "digiv.html").read_text().lower() or \
           "geen open" in " ".join(b["kop"] for b in a["bevindingen"]).lower()


def test_gebruikersgegevens_staan_niet_in_het_model():
    """Het gebruikersobject is weggelaten; een verwijzing naar een gebruiker mag wel."""
    assert "Gebruiker" not in dv.MODEL["entiteiten"]
    velden = {v.lower() for e in dv.MODEL["entiteiten"].values() for v in e}
    assert "wachtwoord" not in velden and "email" not in velden
    assert "wachtwoord" not in json.dumps(dv.MODEL).lower()


# --- tellingen en pagina --------------------------------------------------------------------

def test_levert_telling_klopt_en_staat_op_home(a):
    t = a["telling"]
    assert t["levert_ja"] + t["levert_deels"] + t["levert_nee"] == t["levert"]
    kaart = (f'Van {t["levert"]} stelselgegevens: {t["levert_ja"]} levert Digi-V, '
             f'{t["levert_deels"]} deels, {t["levert_nee"]} niet')
    assert kaart in (STATIC / "index.html").read_text()


def test_parse_schemas_leest_orval_typen():
    ts = """export interface VoorschriftSchema {
  /** @nullable */
  Begin_Geldigheid?: string | null;
  ID: string;
}
export interface VoorschriftSchemaOptional {
  ID?: string;
}
export const BesluitSchemaStatus = {
  Publicatie: 'Publicatie',
  Ontwerp: 'Ontwerp',
} as const;
"""
    m = dv.parse_schemas(ts)
    assert set(m["entiteiten"]) == {"Voorschrift"}
    assert m["entiteiten"]["Voorschrift"]["ID"]["verplicht"]
    assert m["entiteiten"]["Voorschrift"]["Begin_Geldigheid"]["nullable"]
    assert m["enums"]["BesluitSchemaStatus"] == ["Publicatie", "Ontwerp"]


def test_pagina_en_api_zijn_bereikbaar(monkeypatch):
    c = _client(monkeypatch)
    r = c.get("/digiv")
    assert r.status_code == 200 and "/api/digiv" in r.text
    j = c.get("/api/digiv").json()
    assert j["telling"]["entiteiten"] == len(dv.MODEL["entiteiten"])


def test_pagina_is_vanuit_de_navigatie_bereikbaar():
    """Home linkt er zelf naar; elders doen de hoofdbalk en de subtabs het (geserveerde pagina)."""
    from fastapi.testclient import TestClient
    from leefomgevinglab.geluidsmeter.api import app
    assert 'href="/digiv"' in (STATIC / "index.html").read_text()
    c = TestClient(app)
    for pad in ('/modellen', '/vth', '/rmba'):
        assert 'href="/digiv"' in c.get(pad).text, pad


def test_pagina_ontsnapt_alle_tekst():
    html = (STATIC / "digiv.html").read_text()
    script = html[html.index("<script>"):]
    assert not re.findall(r"\$\{(?:r|s|b|e|v|a)\.\w+\}", script)
