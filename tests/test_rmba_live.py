"""De REV-kant van /rmba tegen het echte berichtschema.

De pagina zegt bijvoorbeeld dat `idActiviteitTR` in 44 objecttypen verplicht is maar per
objecttype één vaste waarde heeft, en dat bevoegd gezag nergens verplicht is. Die tellingen
staan in `rmba.REV_SCHEMA`; deze test haalt ze opnieuw uit `imev30-schema.yaml`.

Staat standaard uit (marker `live`). Aanzetten met `pytest --run-live`.
"""
import re

import httpx
import pytest
import yaml

from leefomgevinglab.usecases import rmba as rm

pytestmark = pytest.mark.live

URL = "https://rev-portaal.nl/oas/imev30-schema.yaml"


@pytest.fixture(scope="module")
def s():
    with httpx.Client(timeout=60.0, follow_redirects=True) as c:
        r = c.get(URL)
    if r.status_code != 200:
        pytest.skip(f"schema geeft {r.status_code}")
    tekst = re.sub(r"^[ \t\r]+$", "", r.text, flags=re.M)
    return yaml.safe_load(tekst)["components"]["schemas"]


def _velden(s, naam):
    """Eigenschappen en verplichte velden van een schema, inclusief wat het via allOf erft."""
    sc = s.get(naam) or {}
    velden, verplicht = {}, set(sc.get("required") or [])
    for deel in sc.get("allOf") or []:
        if "$ref" in deel:
            v, r = _velden(s, deel["$ref"].split("/")[-1])
            velden.update(v)
            verplicht |= r
        else:
            velden.update(deel.get("properties") or {})
            verplicht |= set(deel.get("required") or [])
    velden.update(sc.get("properties") or {})
    return velden, verplicht


def _met(s, veld):
    alle = [n for n in s if veld in _velden(s, n)[0]]
    return alle, [n for n in alle if veld in _velden(s, n)[1]]


def test_activiteit_is_verplicht_en_per_objecttype_een_vaste_waarde(s):
    alle, verplicht = _met(s, "idActiviteitTR")
    assert len(alle) == len(verplicht) == rm.REV_SCHEMA["objecttypen_met_activiteit"]
    waarden = set()
    for n in alle:
        enum = _velden(s, n)[0]["idActiviteitTR"].get("enum") or []
        assert len(enum) == 1, n          # één vaste waarde, geen keuzelijst
        waarden |= set(enum)
    assert len(waarden) == rm.REV_SCHEMA["activiteit_waarden"]
    assert "Niet beschikbaar" in waarden


def test_exploitant_en_bag_zitten_in_maar_twee_objecttypen(s):
    kvk, kvk_v = _met(s, "kvkNummerExploitant")
    bag, bag_v = _met(s, "idNummeraanduidingBAG")
    assert len(kvk) == len(kvk_v) == rm.REV_SCHEMA["kvk_objecttypen"]
    assert len(bag) == rm.REV_SCHEMA["bag_objecttypen"] and not bag_v


def test_geometrie_en_stof(s):
    geo, _ = _met(s, "geometrie")
    stof, stof_v = _met(s, "maatgevendeStof")
    assert len(geo) == rm.REV_SCHEMA["geometrie_objecttypen"]
    assert len(stof) == len(stof_v) == rm.REV_SCHEMA["stof_objecttypen"]


def test_bevoegd_gezag_is_nergens_verplicht_en_een_bestuurslaag(s):
    _, verplicht = _met(s, "bevoegdGezag")
    assert len(verplicht) == rm.REV_SCHEMA["bevoegdgezag_verplicht"]
    assert set(s["BevoegdGezag"]["enum"]) >= {"rijk", "provincie", "gemeente"}


def test_begingeldigheid_gaat_over_de_werkelijkheid_en_niet_over_het_besluit(s):
    """De basis voor de valkuil 'dezelfde naam, een andere betekenis'."""
    v, _ = _velden(s, "SevesoInrichting")
    assert "werkelijkheid" in v["beginGeldigheid"]["description"]
    assert "datumVergunningOfMelding" in v
