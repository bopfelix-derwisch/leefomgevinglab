"""Is de IMGeluid-momentopname nog actueel, en is de registerfeed er nog?

Haalt de vastgestelde catalogus IMGeluid 4.0 op, leidt het model opnieuw af met
`parse_catalogus()` en vergelijkt het met `imgeluid_model.json`. Faalt de vergelijking, dan is de
catalogus gewijzigd: werk de momentopname bij en kijk of de bevindingen nog kloppen. Daarnaast:
staat elke waarde in de live feed in de waardelijsten van het model?

Staat standaard uit (marker `live`). Aanzetten met `pytest --run-live`.
"""
import httpx
import pytest

from leefomgevinglab.usecases import imgeluid as ig
from leefomgevinglab.usecases.imgeluid_parse import parse_catalogus

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def live():
    r = httpx.get(ig.CATALOGUS_URL, timeout=120.0, follow_redirects=True)
    r.raise_for_status()
    return parse_catalogus(r.text)


def test_titel(live):
    assert live["titel"] == ig.MODEL["titel"]


def test_objecttypen_en_velden(live):
    assert set(live["objecttypen"]) == set(ig.MODEL["objecttypen"])
    for n, k in live["objecttypen"].items():
        assert k == ig.MODEL["objecttypen"][n], n


def test_waardelijsten_en_pakketten(live):
    assert live["enums"] == ig.MODEL["enums"]
    assert live["pakketten"] == ig.MODEL["pakketten"]
    assert live["gegevensgroepen"] == ig.MODEL["gegevensgroepen"]


def test_feed_past_in_het_model():
    ig._FEED["data"] = None
    f = ig.feed()
    assert not f.get("fout"), f.get("fout")
    assert f["aantal"] > 0
    for cat, t in f["toets"].items():
        assert t["afwijkend"] == [], (cat, t["afwijkend"])
