"""CIM-VTH-Flo, rMBA en REV naast elkaar: is elke uitspraak na te slaan, en blijft het eerlijk?

De pagina leunt op een aangeleverd document zonder publieke URL. Wat daaruit komt, moet dus een
paginanummer dragen; anders is het niet te controleren. Wat het lab erin leest, moet apart blijven
staan van wat het document zegt. En er komen geen namen van personen op een publieke pagina.
"""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import rmba as rm

STATIC = Path(__file__).parent.parent / "src" / "leefomgevinglab" / "static"
PAGINA = re.compile(r"^\d{1,2}(-\d{1,2})?(, \d{1,2}(-\d{1,2})?)*$")
PDF_PAGINAS = 63


@pytest.fixture(scope="module")
def a():
    return rm.analyse()


def _client(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    return TestClient(app)


def _paginas(s):
    for deel in s.split(", "):
        lo, _, hi = deel.partition("-")
        yield int(lo)
        if hi:
            yield int(hi)


# --- na te slaan ----------------------------------------------------------------------------

def test_elke_rmba_bewering_draagt_een_paginanummer_in_het_document(a):
    """Het document is niet publiek; zonder paginanummer is een bewering niet te controleren."""
    nummers = [r["rmba_p"] for r in a["vergelijking"]]
    nummers += [u["p"] for v in a["leervragen"] for u in v["uit_document"]]
    nummers += [k["p"] for k in a["valkuilen"] + a["goede_praktijken"]]
    for n in nummers:
        assert PAGINA.match(n), n
        assert all(1 <= x <= PDF_PAGINAS for x in _paginas(n)), n


def test_verwijzingen_in_lopende_tekst_vallen_binnen_het_document(a):
    tekst = " ".join(r["observatie"] for r in a["vergelijking"]) + " ".join(a["leervragen"][0]["lab"])
    for m in re.findall(r"\(p(\d+)", tekst):
        assert 1 <= int(m) <= PDF_PAGINAS


def test_cim_definities_zijn_letterlijk_en_volledig(a):
    """Overgenomen uit het begrippenkader, niet geparafraseerd: elke definitie is een hele zin."""
    d = a["cim_definities"]
    for begrip in ("Activiteit", "Activiteituitvoering", "VTH-object", "Geo-object",
                   "Betrokkene", "VTH-instantie", "Toestemming"):
        assert d[begrip].endswith("."), begrip
    # Het verschil tussen type en uitvoering is precies het woord 'Type van'.
    assert d["Activiteit"].startswith("Type van menselijk handelen")
    assert d["Activiteituitvoering"].startswith("Menselijk handelen")


def test_de_herkomst_van_het_rmba_document_staat_erbij(a):
    b = a["bronnen"]["rmba"]
    assert "geen publieke URL" in b["vindplaats"]
    assert "v1.0" in b["versie"] and "2026" in b["versie"]


# --- eerlijk --------------------------------------------------------------------------------

def test_document_en_lab_staan_apart(a):
    """Per leervraag een kolom 'uit het document' en een kolom 'lab'; beide gevuld."""
    assert len(a["leervragen"]) == 2
    for v in a["leervragen"]:
        assert v["uit_document"] and v["lab"]
        assert v["vraag"].endswith("?")
    # De tweede leervraag vat de valkuilen samen, dus moeten die één op één terugkomen.
    assert a["leervragen"][1]["lab"] == [k["kop"] for k in a["valkuilen"]]


def test_er_staan_ook_goede_praktijken_naast_de_valkuilen(a):
    """Zonder deze lijst leest de pagina als kritiek op één register."""
    assert len(a["goede_praktijken"]) >= 3


def test_geen_persoonsnamen_op_de_pagina(a):
    """Het document noemt auteurs en trekkers bij naam; die horen niet op een publieke pagina."""
    alles = str(a) + (STATIC / "rmba.html").read_text()
    for naam in ("Ivo", "de Waal"):
        assert naam not in alles


def test_bewerkingen_die_niet_in_het_document_staan_zijn_weg(a):
    """Twee eerdere formuleringen bleken niet onderbouwd; ze mogen niet terugkomen."""
    alles = str(a)
    assert "vorige verwijderd" not in alles
    assert "eigen gebruik" not in alles


# --- de tellingen ---------------------------------------------------------------------------

def test_landt_telling_klopt_met_de_tabel(a):
    t = a["telling"]
    assert t["landt_ja"] + t["landt_deels"] + t["landt_nee"] == t["rev_velden"]
    assert {r["landt"] for r in a["rev_naar_rmba"]} <= {"ja", "deels", "nee"}
    assert {r["landt"] for r in a["vergelijking"]} <= {"ja", "deels", "nee"}


def test_homekaart_noemt_dezelfde_telling(a):
    t = a["telling"]
    kaart = f'Van {t["rev_velden"]} REV-velden: {t["landt_ja"]} landen, {t["landt_deels"]} deels, {t["landt_nee"]} niet'
    assert kaart in (STATIC / "index.html").read_text()


def test_vergunningnummer_landt_niet(a):
    """De kernbevinding voor een vergunningstandaard: het nummer heeft in het rMBA geen plek."""
    r = next(r for r in a["rev_naar_rmba"] if r["rev"] == "basisVergunningNummer")
    assert r["landt"] == "nee"


# --- de pagina ------------------------------------------------------------------------------

def test_pagina_en_api_zijn_bereikbaar(monkeypatch):
    c = _client(monkeypatch)
    r = c.get("/rmba")
    assert r.status_code == 200 and "/api/rmba" in r.text
    j = c.get("/api/rmba").json()
    assert j["telling"]["begrippen"] == len(rm.VERGELIJKING)


def test_pagina_is_vanuit_de_navigatie_bereikbaar():
    """Home linkt er zelf naar; elders doen de hoofdbalk en de subtabs het (geserveerde pagina)."""
    from fastapi.testclient import TestClient
    from leefomgevinglab.geluidsmeter.api import app
    assert 'href="/rmba"' in (STATIC / "index.html").read_text()
    c = TestClient(app)
    for pad in ('/modellen', '/vth'):
        assert 'href="/rmba"' in c.get(pad).text, pad


def test_pagina_ontsnapt_alle_tekst():
    """Alle tekst komt via esc(); geen ruwe interpolatie van velden uit de API."""
    html = (STATIC / "rmba.html").read_text()
    script = html[html.index("<script>"):]
    ruw = re.findall(r"\$\{(?:r|u|k|b|v)\.\w+\}", script)
    assert not ruw, ruw
