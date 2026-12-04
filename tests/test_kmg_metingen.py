import json

import pytest

from leefomgevinglab.usecases.kmg import metingen

SET = {
    "meetjaar": "2025",
    "bron": {"naam": "Waterkwaliteitsportaal", "houder": "Informatiehuis Water"},
    "opgehaald_op": "2026-10-01",
    "punten": [
        {"code": "NL80_EIJSDPTN", "naam": "Eijsden ponton", "rd": [176000.0, 310000.0],
         "waterlichaam": "NL91BOM",
         "stoffen": [{"code": "Ntot", "naam": "stikstof totaal", "eenheid": "mg/l",
                      "n": 52, "mediaan": 3.3, "maximum": 20.0,
                      "onder_rapportagegrens": 0, "van": "2025-01-08", "tot": "2025-12-10"}]},
        {"code": "NL80_HEEL", "naam": "Heel", "rd": [190000.0, 350000.0],
         "waterlichaam": "NL91ZM",
         "stoffen": [{"code": "Zn", "naam": "zink", "eenheid": "ug/l",
                      "n": 26, "mediaan": 6.02, "maximum": 17.7,
                      "onder_rapportagegrens": 2, "van": "2025-02-01", "tot": "2025-11-01"}]},
    ],
    "telling": {"rijen": 100, "meegeteld": 78, "hiaatwaarden": 20, "onleesbaar": 2},
}


def test_laden_van_een_bestand(tmp_path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps(SET), encoding="utf-8")
    d = metingen.laad(str(p))
    assert d["meetjaar"] == "2025"
    assert len(d["punten"]) == 2


def test_ontbrekend_bestand_geeft_een_lege_set(tmp_path):
    """De pagina moet het zonder meetset ook doen, met opgaaf van reden."""
    d = metingen.laad(str(tmp_path / "bestaat-niet.json"))
    assert d["punten"] == []
    assert d["beschikbaar"] is False
    assert d["reden"]


def test_beschadigd_bestand_geeft_ook_een_lege_set(tmp_path):
    """Een kapot bestand is voor een bezoeker niet te onderscheiden van een ontbrekend bestand,
    maar de reden moet wél verschillen — anders kan hij niet zien of hij een download mist dan
    wel moet overdoen."""
    p = tmp_path / "kapot.json"
    p.write_text("{niet geldige json", encoding="utf-8")
    d = metingen.laad(str(p))
    assert d["punten"] == []
    assert d["beschikbaar"] is False
    assert d["reden"]
    assert str(p) in d["reden"]
    ontbrekend = metingen.laad(str(tmp_path / "bestaat-niet.json"))
    assert d["reden"] != ontbrekend["reden"]


def test_punten_filteren_op_waterlichaam():
    uit = metingen.punten(SET, waterlichamen=["NL91BOM"])
    assert [p["code"] for p in uit] == ["NL80_EIJSDPTN"]


def test_punten_zonder_filter_geeft_alles():
    assert len(metingen.punten(SET)) == 2


def test_een_punt_opzoeken():
    p = metingen.punt(SET, "NL80_HEEL")
    assert p["naam"] == "Heel"
    assert p["stoffen"][0]["code"] == "Zn"


def test_onbekend_punt_faalt_luid():
    with pytest.raises(KeyError):
        metingen.punt(SET, "NL80_BESTAATNIET")


# -- laad_codes/codes_set: de verzameling Aquo-codes die ergens voorkomt, niet hun waarden -------

CODES = {
    "beschikbaar": True, "codes": ["Zn", "Ntot", "pH"], "aantal_codes": 3,
    "aantal_meetpunten": 92, "meetjaar": "2025",
    "bron": {"naam": "Waterkwaliteitsportaal", "houder": "Informatiehuis Water"},
    "opgehaald_op": "2026-11-14",
}


def test_codes_laden_van_een_bestand(tmp_path):
    p = tmp_path / "codes.json"
    p.write_text(json.dumps(CODES), encoding="utf-8")
    d = metingen.laad_codes(str(p))
    assert d["beschikbaar"] is True
    assert set(d["codes"]) == {"Zn", "Ntot", "pH"}


def test_codes_ontbrekend_bestand_geeft_een_lege_set_met_reden(tmp_path):
    d = metingen.laad_codes(str(tmp_path / "bestaat-niet.json"))
    assert d["beschikbaar"] is False
    assert d["codes"] == []
    assert "scripts/21" in d["reden"]


def test_codes_beschadigd_bestand_geeft_ook_een_lege_set(tmp_path):
    p = tmp_path / "kapot.json"
    p.write_text("{niet geldige json", encoding="utf-8")
    d = metingen.laad_codes(str(p))
    assert d["beschikbaar"] is False
    assert d["codes"] == []
    assert d["reden"]


def test_codes_set_geeft_een_platte_set():
    assert metingen.codes_set(CODES) == {"Zn", "Ntot", "pH"}


def test_codes_set_zonder_codes_geeft_een_lege_set():
    assert metingen.codes_set({"beschikbaar": False}) == set()


def test_elke_reeks_krijgt_de_hoedanigheid_in_leesbare_vorm(tmp_path):
    """**Bij de bron en niet bij de aanroeper**, want er zijn er drie: `/kmg` via
    `service.beeld`, `/maaskaart` via de voorberekende momentopname en `/toezicht` via
    `toezicht.context`. Elk hun eigen vertaling laten maken is precies hoe twee pagina's ooit
    een ander label voor dezelfde reeks gingen tonen."""
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"punten": [{"code": "NL80_X", "stoffen": [
        {"code": "Zn", "hoedanigheid": "NVT", "hoedanigheid_naam": "Niet van toepassing"},
        {"code": "Zn", "hoedanigheid": "nf",
         "hoedanigheid_naam": "opgeloste fractie (bijv. na filtratie)"}]}]}),
        encoding="utf-8")
    s = metingen.laad(str(p))
    labels = [x["hoedanigheid_uitleg"]["label"] for x in s["punten"][0]["stoffen"]]
    assert labels == ["de hele stof", "opgelost"]
    # De brontekst blijft op haar eigen veld staan én in de uitleg.
    assert s["punten"][0]["stoffen"][0]["hoedanigheid_naam"] == "Niet van toepassing"
    assert s["punten"][0]["stoffen"][0]["hoedanigheid_uitleg"]["bron"] == "Niet van toepassing"


@pytest.mark.live
def test_de_labeltabel_dekt_elke_hoedanigheid_in_de_echte_meetset():
    """De ondergrens die een nieuwe hoedanigheid luid laat opvallen.

    Op 4 december 2026 draagt de meetset acht hoedanigheden: NVT (6791 reeksen), nf (1536), P,
    N, Pnf, Nnf, Npg en pg. Komt er een negende bij, dan valt deze test om in plaats van dat de
    pagina stil de ruwe Aquo-omschrijving gaat tonen — en dat laatste is precies wat hier is
    opgelost.
    """
    s = metingen.laad("/mnt/nvme/geluidsmeter/data/external/wkp/metingen_2025.json")
    assert s.get("beschikbaar"), s.get("reden")
    onbekend = {(x["hoedanigheid"], x.get("hoedanigheid_naam"))
                for q in s["punten"] for x in q["stoffen"]
                if not x["hoedanigheid_uitleg"]["bekend"]}
    assert not onbekend, f"geen leesbaar label voor {sorted(onbekend)}"
