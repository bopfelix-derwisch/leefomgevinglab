"""Is het afgeleide Digi-V-model nog actueel?

Haalt de publieke frontend van digi-v.nl op (de pagina, de hoofdbundel en haar source map), leidt
het model opnieuw af met `digiv.parse_schemas()` en vergelijkt het met de momentopname
`digiv_model.json`. Faalt deze test, dan heeft Digi-V het API-model gewijzigd: werk de
momentopname bij en kijk of de bevindingen nog kloppen. De Digi-V API zelf wordt niet bevraagd.

Staat standaard uit (marker `live`). Aanzetten met `pytest --run-live`.
"""
import re

import httpx
import pytest

from leefomgevinglab.usecases import digiv as dv

pytestmark = pytest.mark.live
BASIS = "https://digi-v.nl"


@pytest.fixture(scope="module")
def live():
    with httpx.Client(timeout=90.0, follow_redirects=True) as c:
        html = c.get(BASIS + "/").text
        m = re.search(r'src="(/assets/index-[\w-]+\.js)"', html)
        if not m:
            pytest.skip("hoofdbundel niet gevonden op digi-v.nl")
        r = c.get(BASIS + m.group(1) + ".map")
        if r.status_code != 200:
            pytest.skip(f"source map geeft {r.status_code}")
        kaart = r.json()
    for bron, inhoud in zip(kaart["sources"], kaart.get("sourcesContent") or []):
        if bron.endswith("generated/digiVAPI.schemas.ts") and inhoud:
            return dv.parse_schemas(inhoud)
    pytest.skip("digiVAPI.schemas.ts staat niet (meer) in de source map")


def test_dezelfde_entiteiten(live):
    nu, toen = set(live["entiteiten"]), set(dv.MODEL["entiteiten"])
    assert nu == toen, {"erbij": sorted(nu - toen), "weg": sorted(toen - nu)}


def test_dezelfde_velden_per_entiteit(live):
    verschil = {}
    for naam, velden in dv.MODEL["entiteiten"].items():
        nu = live["entiteiten"].get(naam, {})
        if set(nu) != set(velden):
            verschil[naam] = {"erbij": sorted(set(nu) - set(velden)),
                              "weg": sorted(set(velden) - set(nu))}
    assert not verschil, verschil


def test_dezelfde_statuswaarden(live):
    for naam in ("BesluitSchemaStatus", "VoorschriftSchemaObjectStatus", "VSPBSchemaType"):
        assert live["enums"][naam] == dv.MODEL["enums"][naam], naam
