"""De demopagina: waar de norm vandaan komt, en wat de vergunning waard is.

Deze pagina zet vijf bronnen naast elkaar en is bedoeld voor wie het dossier niet dagelijks
leest. Juist dan telt dat geen enkel getal getypt is: een manager kan de bron niet nalopen, dus
moet de pagina dat zelf doen.
"""
import re

from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.usecases import herkomst
from leefomgevinglab.usecases import water_hub as wh
from leefomgevinglab.usecases.gebruiksruimte import atlas_register as ar
from leefomgevinglab.usecases.kmg.koppeling import PRTR_NAAR_AQUO
from tests.test_waterkwaliteitsuitleg import NEP


def _client():
    return TestClient(api_mod.app)


def _ov(**kw):
    return herkomst.overzicht("/tmp", _posten=NEP, _meldingen=[], **kw)


def test_de_pagina_bestaat_en_hangt_in_het_waterdossier():
    r = _client().get("/herkomst")
    assert r.status_code == 200 and "__WATERNAV__" not in r.text
    assert "/herkomst" in {lid["pad"] for lid in wh.LEDEN}


def test_de_dso_velden_komen_uit_de_duidingsfunctie_en_niet_uit_een_lijst():
    """De kernbewering van blok 1 — "het DSO levert geen getal" — rust op wélke velden die API
    teruggeeft. Die lijst hoort uit de code te komen die hem produceert, niet uit een kopie
    die stil kan verouderen. Afgeleid zonder netwerk, zodat de pagina ook zonder DSO-sleutel
    klopt."""
    velden = herkomst._dso_velden()
    assert velden, "zonder veldenlijst draagt de bewering niets"
    from leefomgevinglab.usecases.gebruiksruimte import regels
    assert set(velden) == set(regels.duiding({}, True, None))
    assert not any(v in ("norm", "grenswaarde", "waarde") for v in velden)


def test_elke_normbron_zegt_wat_zij_wel_en_niet_levert():
    """Het verschil tussen 'welke regel geldt hier' en 'welk getal geldt hier' is de hele
    boodschap van die sectie; een bron zonder `levert_niet` laat dat verschil weg."""
    for b in herkomst.NORMBRONNEN:
        assert b["levert"] and len(b["levert_niet"]) > 30, b["id"]
        assert b["soort"] in ("live API", "download", "methode"), b["id"]


def test_de_afbakening_tot_drie_stoffen_beweegt_mee_met_de_crosswalk(monkeypatch):
    """**Vergelijken met `len(ar.CROSSWALK)` bewaakt niets**: een getypte 5 is vandaag óók
    gelijk aan de echte waarde, dus die test bleef groen toen de afleiding werd vervangen
    door een constante. Daarom wordt de catalogus hier veranderd en moet de uitkomst volgen."""
    assert _ov()["mag"]["crosswalk_regels"] == len(ar.CROSSWALK)
    monkeypatch.setitem(ar.CROSSWALK, "verzonnen stof", "verzonnen")
    d = _ov()
    assert d["mag"]["crosswalk_regels"] == len(ar.CROSSWALK)
    assert "verzonnen" in d["mag"]["crosswalk_stoffen"]


def test_de_stoffentabel_markeert_welke_stof_gevolgd_wordt():
    d = _ov()
    per = {r["parameter"].lower(): r for r in d["stoffen"]}
    assert per["zink"]["gevolgd"] is True
    assert any(not r["gevolgd"] for r in d["stoffen"]), "er hoort ook ongevolgds te staan"


def test_een_stof_zonder_aquo_code_komt_er_als_zodanig_door():
    """`Zwevende stof` is het geval dat ertoe doet: veel voorschriften, ingetrokken code."""
    d = _ov()
    for r in d["stoffen"]:
        assert "aquo" in r and "norm" in r and "gemeten" in r and "gemeld" in r


def test_zonder_bronbestanden_blijft_de_pagina_overeind():
    """Een demo waarin één ontbrekend bestand de hele pagina leegtrekt is onbruikbaar."""
    d = _ov()
    assert d["beschikbaar"] is True
    assert d["kan"]["normen"]["stoffen"] == 0
    assert d["meldingen"]["meldingen"] == 0
    assert d["stoffen"], "het register levert nog steeds stoffen"


def test_de_prtr_koppeling_hergebruikt_de_bestaande_handtabel(monkeypatch):
    """Een tweede vertaaltabel naast `kmg.koppeling.PRTR_NAAR_AQUO` zou er stil van afdrijven.
    Ook hier: de tabel wordt veranderd, want een getypte 12 klopt vandaag toevallig ook."""
    assert _ov()["meldingen"]["handtabel"] == len(PRTR_NAAR_AQUO)
    monkeypatch.setitem(PRTR_NAAR_AQUO, "VERZONNENSTOF", "VZ")
    assert _ov()["meldingen"]["handtabel"] == len(PRTR_NAAR_AQUO)


def test_de_pagina_typt_geen_aantal_en_geen_stofnaam():
    h = _client().get("/herkomst").text
    zichtbaar = re.sub(r"/\*.*?\*/", " ", h, flags=re.S)
    zichtbaar = re.sub(r"^\s*//.*$", " ", zichtbaar, flags=re.M)
    for fragment in ("118", "6.143", "fosfor totaal", "ZNANDCOMPOUNDS", "92 meetpunten"):
        assert fragment not in zichtbaar, f"{fragment!r} hoort uit de API te komen"


def test_de_pagina_zegt_dat_de_meetset_de_beperking_is_en_niet_de_vergunning():
    """De conclusie waar de hele demo op uitkomt, en de makkelijkste om bij een herschrijving
    kwijt te raken."""
    h = " ".join(_client().get("/herkomst").text.split())
    assert "echte beperking van deze" in h and "niet de vergunning" in h
    # De afbakeningstekst wordt opgebouwd uit wat er werkelijk in de meetset staat. Een vaste
    # zin over "drie stoffen" stond hier tot 4 december 2026 en was onwaar zodra de meetset
    # verbreedde -- op een pagina die over herkomst gaat.
    tekst = herkomst.afbakening(105, 13)
    assert "105 stoffen" in tekst and "13 van die 105" in tekst
    assert "drie" in tekst, "de geschiedenis hoort erbij: dit waren er drie"
    assert herkomst.afbakening(3, 3) != tekst, "de tekst moet met de getallen meebewegen"


def test_het_beheer_van_de_waterlichamen_laat_zien_hoe_smal_de_basis_is(tmp_path):
    """**14 van de 163.** Het register gaat over directe lozingen op rijkswater; de rest van
    het Maassysteem is van de waterschappen en hun vergunningen zitten er niet in. Dat getal
    hoort afgeleid te worden uit het waterlichamenbestand, niet uitgetypt."""
    import json
    p = tmp_path / "wl.json"
    p.write_text(json.dumps({"waterlichamen": {
        "A": {"district": "Maas", "beheerder": "Rijkswaterstaat"},
        "B": {"district": "Maas", "beheerder": "Waterschap Limburg"},
        "C": {"district": "Maas", "beheerder": "Waterschap Limburg"},
        "D": {"district": "Rijn", "beheerder": "Rijkswaterstaat"}}}), encoding="utf-8")
    b = herkomst.beheer_per_district(str(p))
    assert b["totaal"] == 3, "alleen het Maasdistrict telt mee"
    assert b["rijkswater"] == 1 and b["regionaal"] == 2
    assert b["per_beheerder"][0] == {"beheerder": "Waterschap Limburg", "aantal": 2}


def test_een_ontbrekend_waterlichamenbestand_wordt_gemeld_en_niet_weggelaten(tmp_path):
    b = herkomst.beheer_per_district(str(tmp_path / "weg.json"))
    assert b["beschikbaar"] is False and b["reden"]
    assert "/mnt/" not in b["reden"] and "/home/" not in b["reden"], "geen absoluut pad"


def test_de_pagina_zegt_dat_de_atlas_geen_bevoegd_gezag_veld_heeft():
    """Dit is de nuance die de hele vraag 'waar staan de provincie- en
    waterschapsvergunningen' draagt: de bron zegt het niet, de kenmerken verraden het."""
    assert "géén bevoegd-gezag-veld" in herkomst.overzicht(
        "/tmp", _posten=NEP, _meldingen=[])["mag"]["afgegeven_door"]
    h = _client().get("/herkomst").text
    assert "${esc(d.mag.afgegeven_door)}" in h


def test_het_verschil_met_maaskaart_wordt_verklaard_en_niet_gladgestreken():
    """**Twee publieke pagina's noemen hier een ander aantal, en dat is geen fout.**

    `/herkomst` telt de stoffen waarvoor érgens in dit register een geldige grens staat;
    `/maaskaart` telt die waarvoor een vergunning **bovenstrooms van een meetpunt** een grens
    stelt. Het verschil heeft één oorzaak: een vergunning op een waterlichaam dat dit lab niet
    in de stroomvolgorde kan plaatsen (`toerekening.ZONDER_POSITIE`) bereikt geen enkel
    meetpunt.

    Op 4 december 2026 zijn dat antimoon en titaan: in het hele Maasregister begrensd door
    precies één geldige vergunning (Sappi Maastricht, DLB2007/11507), die op NL90_1 loost.
    Gemeten, genormeerd én vergund, en toch buiten elke toerekening.

    Dit lab heeft eerder twee pagina's gehad die elkaar over hetzelfde feit tegenspraken zonder
    dat iets omviel (het waterlichaam op /wasstraat tegen /toezicht). Daarom deze test: niet dat
    de getallen gelijk zijn, maar dat het verschil **benoemd** staat.
    """
    mag = _ov()["mag"]
    verschil = set(mag["begrensd"]) - set(mag["bereikt_meetpunt"])
    assert set(mag["buiten_stroomvolgorde"]) == verschil
    if verschil:
        assert mag["buiten_stroomvolgorde_reden"], "een onverklaard verschil mag niet blijven staan"
        assert "stroomvolgorde" in mag["buiten_stroomvolgorde_reden"]
        assert "beperking van dit lab" in mag["buiten_stroomvolgorde_reden"], \
            "de oorzaak is een labkeuze, geen gat in de data -- dat hoort er te staan"
    else:
        assert mag["buiten_stroomvolgorde_reden"] is None, \
            "geen verschil, dus ook geen uitleg die een verschil suggereert"
