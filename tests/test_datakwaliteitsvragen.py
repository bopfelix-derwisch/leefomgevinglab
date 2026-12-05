"""De pagina die zegt wat er is gedaan en wat er nog open staat, mag zelf niet gaan liegen.

Dit is een pagina óver datakwaliteit, dus zij draagt het strengste voorbehoud van dit lab: elk
getal dat uit de data te halen is, wordt eruit gehaald en niet getypt. Wat niet uit code af te
leiden is — welke maatregel gebouwd is, welke vraag open staat — is projectstatus, en dáárvoor
bewaken deze tests de interne consistentie.
"""
import pytest

from leefomgevinglab.usecases import datakwaliteitsvragen as dv

W = "/mnt/nvme/geluidsmeter/data/external/wkp"


def test_elke_vraag_heeft_een_bestaande_discipline_en_een_uniek_id():
    ids = [v["id"] for v in dv.VRAGEN]
    assert len(ids) == len(set(ids)), "dubbele vraag-id's"
    for v in dv.VRAGEN:
        assert v["discipline"] in dv.DISCIPLINES, v["id"]
        assert v["status"] in ("open", "beantwoord"), v["id"]


def test_een_open_vraag_zegt_wat_het_antwoord_verandert():
    """**Dit is de hele bedoeling van de pagina.** Een vraag zonder gevolg is een
    nieuwsgierigheid; een vraag die iets verandert is een opdracht. Zonder dit veld kan een
    specialist niet zien of zijn tijd ergens toe leidt."""
    for v in dv.VRAGEN:
        if v["status"] == "open":
            assert v.get("verandert"), f"{v['id']} zegt niet wat het antwoord verandert"
            assert len(v["verandert"]) > 30, f"{v['id']}: te vaag om iets te veranderen"


def test_een_beantwoorde_vraag_draagt_het_antwoord_en_het_gevolg():
    """Een vraag die als beantwoord staat maar niet zegt wat eruit volgde, is een afgevinkt
    vakje. Vier vragen zijn tijdens de review beantwoord en elk daarvan veranderde iets."""
    beantwoord = [v for v in dv.VRAGEN if v["status"] == "beantwoord"]
    assert len(beantwoord) >= 4
    for v in beantwoord:
        assert v.get("antwoord") and v.get("gevolg") and v.get("door"), v["id"]


def test_blokkade_en_blokkeert_wijzen_naar_elkaar():
    """**Beide richtingen, want één richting laat een weeskind toe.** Noemt een maatregel een
    vraag die niets blokkeert, dan wacht hij op iets wat niemand gaat beantwoorden; noemt een
    vraag een maatregel die niet op haar wacht, dan lijkt zij belangrijker dan zij is.

    Dit ving meteen een echte fout: W4 claimde maatregel 8 te blokkeren terwijl die maatregel
    gewoon uitvoerbaar is — het antwoord maakt hem alleen beter.
    """
    per_id = {v["id"]: v for v in dv.VRAGEN}
    per_nr = {m["nr"]: m for m in dv.MAATREGELEN}
    for m in dv.MAATREGELEN:
        if m["blokkade"]:
            assert m["blokkade"] in per_id, f"maatregel {m['nr']} noemt onbekende vraag"
            assert per_id[m["blokkade"]].get("blokkeert") == m["nr"], \
                f"maatregel {m['nr']} en vraag {m['blokkade']} zijn oneens"
            assert per_id[m["blokkade"]]["status"] == "open", \
                f"maatregel {m['nr']} wacht op een vraag die al beantwoord is"
    for v in dv.VRAGEN:
        if v.get("blokkeert"):
            assert v["blokkeert"] in per_nr, f"vraag {v['id']} noemt onbekende maatregel"
            assert per_nr[v["blokkeert"]]["blokkade"] == v["id"], \
                f"vraag {v['id']} en maatregel {v['blokkeert']} zijn oneens"


def test_een_maatregel_die_wacht_noemt_waarop():
    """`wacht op antwoord` zonder blokkade is een maatregel die niemand kan vrijgeven."""
    for m in dv.MAATREGELEN:
        if m["status"] == "wacht op antwoord":
            assert m["blokkade"], f"maatregel {m['nr']} wacht, maar niet op iets"
        if m["status"] == "klaar":
            assert m.get("effect"), f"maatregel {m['nr']} is klaar zonder gemeten effect"


def test_elke_controle_sleutel_bestaat_werkelijk():
    """Een `controle` die naar een niet-bestaand getal wijst, bewaakt niets — en dat zou op
    déze pagina het meest misstaan. Twee maatregelen hadden zo'n verwijzing en zijn op `None`
    gezet in plaats van op een verzonnen getal."""
    beschikbaar = set(dv.controlegetallen())
    for bron in (dv.ACTIE, dv.MAATREGELEN):
        for rij in bron:
            if rij.get("controle"):
                assert rij["controle"] in beschikbaar, rij.get("controle")


def test_de_tellingen_zijn_afgeleid_en_niet_getypt(monkeypatch):
    """Vergelijken met `len(VRAGEN)` bewaakt niets zolang een getypt getal toevallig gelijk is.
    Daarom verandert deze test de catalogus en eist dat de uitkomst meebeweegt — dezelfde les
    als bij `/herkomst`."""
    voor = dv.overzicht()["telling"]
    monkeypatch.setattr(dv, "VRAGEN", dv.VRAGEN + [
        {"id": "ZZ1", "discipline": "W", "status": "open", "vraag": "verzonnen",
         "verandert": "niets, dit is een test die de afleiding controleert", "blokkeert": None}])
    na = dv.overzicht()["telling"]
    assert na["vragen"] == voor["vragen"] + 1
    assert na["open"] == voor["open"] + 1
    assert na["per_discipline"]["W"] == voor["per_discipline"]["W"] + 1


@pytest.mark.live
def test_de_controlegetallen_kloppen_met_de_echte_momentopnamen():
    """De getallen die deze pagina over het onderzoek beweert, tegen de bestanden zelf."""
    c = dv.controlegetallen(f"{W}/metingen_2025.json", f"{W}/kmg_overzicht.json")
    assert c["reeksen"] == 8666, c["reeksen"]
    assert c["stoffen"] == 105, c["stoffen"]
    assert c["mediaan_is_grens"] == 4621, c["mediaan_is_grens"]
    assert c["intervallen"] == 7731, c["intervallen"]
    assert c["kernbevinding_pct"] == pytest.approx(16.3), c["kernbevinding_pct"]
    assert c["maatregelen_klaar"] == 5
    # En de vier reviews staan er echt.
    import pathlib
    wortel = pathlib.Path(__file__).resolve().parents[1]
    for d in dv.DISCIPLINES.values():
        assert (wortel / d["review"]).exists(), d["review"]


def test_de_pagina_en_het_eindpunt_bestaan_en_zijn_read_only():
    """De route draait, en net als de rest van dit dossier is zij alleen-lezen."""
    import leefomgevinglab.geluidsmeter.api as api
    from fastapi.testclient import TestClient
    c = TestClient(api.app)
    assert c.get("/datakwaliteit").status_code == 200
    d = c.get("/api/datakwaliteit").json()
    assert d["telling"]["vragen"] == len(dv.VRAGEN)
    # 405 en niet `in (404, 405)`: met 404 erbij slaagt deze test ook als de route weg is.
    for methode in ("post", "put", "patch", "delete"):
        assert getattr(c, methode)("/api/datakwaliteit").status_code == 405


def test_de_pagina_draagt_de_gedeelde_subnav_en_haar_opmaak():
    """**Gevonden op 400px en niet in de code.** Zonder eigen `.waternav`-regels staat de
    geïnjecteerde balk ongestyled: een rij losse onderstreepte links die buiten het scherm
    loopt en de hele pagina horizontaal laat scrollen."""
    import leefomgevinglab.geluidsmeter.api as api
    from fastapi.testclient import TestClient
    h = TestClient(api.app).get("/datakwaliteit").text
    assert 'class="waternav"' in h, "de subnav wordt niet geïnjecteerd"
    assert ".waternav{" in h or ".waternav {" in h, "de subnav heeft geen opmaak op deze pagina"
    assert "flex-wrap:wrap" in h, "zonder wrap loopt de balk buiten het scherm"
    # En de tabel scrollt in haar eigen container, niet met de hele pagina mee.
    assert 'class="tabelwrap"' in h and "overflow-x:auto" in h
