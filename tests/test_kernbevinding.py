"""De kernbevinding staat op drie publieke plekken, en niets hield haar actueel.

"Het vergunde deel verklaart 0 tot 14%" stond op de homepagina, in de rondleiding en in de
kennisbasis. Het getal kwam uit een tijd waarin `toerekening` alleen binnen 50 km keek; sinds de
toerekening op het **stroomgebied** werkt telt het hele Maasdistrict mee en loopt het aandeel op
tot 28,5%. Niets viel om -- geen test raakte die zin aan, en de drie pagina's bleven een getal
tonen dat de data al een tijd tegensprak. Dat is precies de fout waarvoor dit lab bestaat.

Vandaar twee bewakers: één die het bereik uit de snapshot afleidt en tegen de gepubliceerde zin
legt, en één die zonder snapshot werkt en eist dat de drie plekken hetzelfde zeggen.
"""
import json
import re
from pathlib import Path

import pytest

OVERZICHT = Path("/mnt/nvme/geluidsmeter/data/external/wkp/kmg_overzicht.json")
STATIC = Path(__file__).resolve().parents[1] / "src" / "leefomgevinglab" / "static"
BEVINDINGEN = (Path(__file__).resolve().parents[1] / "src" / "leefomgevinglab"
               / "kennisbasis" / "bevindingen.py")
PLEKKEN = (STATIC / "index.html", STATIC / "demo.html", BEVINDINGEN)


def _bereik() -> tuple[float, float]:
    """Het laagste en hoogste toegerekende aandeel in de snapshot. Een stof zonder toerekening
    (`aandeel_pct is None`, bv. een opgeloste fractie tegen een totaalvergunning) telt niet mee:
    dat is geen nul maar een onvergelijkbaarheid."""
    d = json.loads(OVERZICHT.read_text(encoding="utf-8"))
    aandelen = [s["aandeel_pct"] for p in d["punten"] for s in p["stoffen"]
                if s.get("aandeel_pct") is not None]
    assert aandelen, "de snapshot draagt geen enkel toegerekend aandeel"
    return min(aandelen), max(aandelen)


def _nl(x: float) -> str:
    return f"{round(x, 1):.1f}".replace(".", ",")


def test_de_gepubliceerde_kernbevinding_klopt_met_de_snapshot():
    if not OVERZICHT.exists():
        pytest.skip(f"{OVERZICHT} ontbreekt; draai scripts/14_bouw_kmg_overzicht.py")
    laag, hoog = _bereik()
    zin = f"0 tot {_nl(hoog)}%"
    assert _nl(laag) == "0,0", f"de ondergrens is niet meer nul maar {laag}"
    for pad in PLEKKEN:
        assert zin in pad.read_text(encoding="utf-8"), f"{pad.name} zegt niet {zin!r}"


def test_de_drie_plekken_noemen_hetzelfde_bereik():
    """Werkt ook zonder snapshot: lopen de drie teksten uit elkaar, dan is er één bijgewerkt
    en twee vergeten -- en een lezer die er twee naast elkaar ziet weet niet welke geldt."""
    gevonden = set()
    for pad in PLEKKEN:
        treffers = re.findall(r"0 tot (\d+(?:,\d+)?)%", pad.read_text(encoding="utf-8"))
        assert treffers, f"{pad.name} draagt de kernbevinding niet meer"
        gevonden.update(treffers)
    assert len(gevonden) == 1, f"drie plekken, {len(gevonden)} verschillende bereiken: {gevonden}"
