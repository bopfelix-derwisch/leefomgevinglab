"""De eigen lijst van wat open satellietdata kan zien (`usecases/satelliet/waarnemingen.py`)."""
from pathlib import Path

import pytest

from leefomgevinglab.usecases.satelliet import waarnemingen as m


def test_elke_waarneming_is_compleet_en_verwijst_naar_bestaande_bronnen():
    for w in m.WAARNEMINGEN:
        assert w["oordeel"] in {"ja", "deels", "nee"} and w["vraag"] in {"gebeurt", "gemeld"}
        assert w["waarom"] and w["wat"] and set(w["bronnen"]) <= set(m.BRONNEN)
        assert w["groep"] in {g["id"] for g in m.GROEPEN}
        assert w["bronnen"], w["id"]


def test_ids_zijn_uniek_en_elke_bron_is_compleet():
    ids = [w["id"] for w in m.WAARNEMINGEN]
    assert len(ids) == len(set(ids))
    for b in m.BRONNEN.values():
        assert b["naam"] and b["resolutie"] and b["herhaling"] and b["toegang"]
        assert b["url"].startswith("https://")


def test_telling_klopt():
    t = m.telling()
    assert t["totaal"] == len(m.WAARNEMINGEN) == 19
    assert t["ja"] + t["deels"] + t["nee"] == t["totaal"]
    assert sum(t["per_groep"].values()) == t["totaal"]


def test_de_warmteproef_staat_in_de_lijst():
    assert m.waarneming("warmte")["bronnen"] == ["landsat"]
    with pytest.raises(KeyError):
        m.waarneming("bestaat-niet")


def test_stikstofdioxide_is_de_gemeld_vraag():
    assert m.waarneming("no2")["vraag"] == "gemeld"


def test_geen_letterlijke_plaat_en_geen_vaststellingstaal():
    tekst = Path(m.__file__).read_text().lower()
    for verboden in ("wat zien we van bovenaf", "eerder zien", "68 signalen", "overtreding",
                     "in strijd met", ".pdf"):
        assert verboden not in tekst
