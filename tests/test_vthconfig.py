"""De configuratiepagina van de VTH-agent.

Deze pagina doet beweringen over andere code en draagt daarmee hetzelfde risico als
`/onderwater`: typt zij haar aantallen, dan gaat zij liegen zodra de catalogus schuift. Alles
telbare moet dus uit de catalogus komen, en de twee grenzen van `/onderwater` gelden ook hier —
geen configuratiedump en geen absoluut serverpad.
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.usecases import vthchat, vthconfig
from leefomgevinglab.usecases.toezicht import signalen as signalen_mod
from leefomgevinglab.usecases.vthagent import aanpak as aanpak_mod
from leefomgevinglab.usecases.vthagent import aannames as aannames_mod
from leefomgevinglab.usecases.vthagent import service as agent_service
from leefomgevinglab.usecases.vthagent import vragen as vragen_mod

PROFIEL = Path(__file__).resolve().parents[1] / ".claude" / "agents" / "maas-vth.md"


def _client():
    return TestClient(api_mod.app)


def _cfg():
    return vthconfig.configuratie(PROFIEL)


# -- Alles afgeleid ----------------------------------------------------------------------------

def test_elke_telling_komt_uit_de_catalogus_en_niet_uit_deze_module():
    c = _cfg()
    t = c["telling"]
    assert t["vraagregels"] == len(vragen_mod.VRAAGREGELS)
    assert t["aannames"] == len(aannames_mod.AANNAMES)
    assert t["signaalregels"] == len(signalen_mod.REGELS)
    assert t["signaalregels_papier"] == sum(1 for r in signalen_mod.REGELS if r.laag == "papier")
    assert t["signaalregels_voorbehoud"] == sum(
        1 for r in signalen_mod.REGELS if signalen_mod.is_voorbehoud(r.id))
    assert t["vermogens"] == len(vthchat.VERMOGENS)
    assert t["vermogens_met_taalmodel"] == len(vthchat.met_taalmodel())


def test_de_banden_en_statussen_komen_uit_de_modules_die_ze_bepalen():
    c = _cfg()
    assert [b["id"] for b in c["banden"]] == list(aanpak_mod.BANDEN)
    assert c["statussen"] == list(agent_service.STATUSSEN)
    assert c["blokkades"] == list(vragen_mod.BLOKKADES)


def test_elke_aanname_komt_mee_zonder_haar_functie():
    for a in _cfg()["aannames"]:
        assert "drukt_op" not in a
        assert a["gevoeligheid"] in aannames_mod.GEVOELIGHEDEN


def test_elke_signaalregel_draagt_laag_rol_en_drempel():
    for r in _cfg()["signaalregels"]:
        assert r["laag"] in ("papier", "werkelijkheid")
        assert isinstance(r["voorbehoud"], bool)
        assert r["omvang"], r["id"]


# -- De twee grenzen van /onderwater -------------------------------------------------------------

def test_er_staat_geen_absoluut_serverpad_in_het_antwoord():
    """Zelfde regel als `/onderwater`: een absoluut pad op een publieke pagina is een gratis
    hint voor wie het niet hoeft te weten."""
    c = _cfg()
    assert not c["profiel"]["pad"].startswith("/")
    assert "/mnt/" not in str(c)
    assert "/home/" not in str(c)


def test_de_frontmatter_is_een_witte_lijst(tmp_path):
    """Een profiel kan ooit een gevoelige sleutel krijgen; die hoort hier niet vanzelf in te
    rollen.

    **Op het echte profiel kan deze test niet falen** — dat draagt alleen toegestane sleutels,
    dus hij bleef groen toen de filterregel werd uitgeschakeld. Hij draait daarom op een
    profiel met een sleutel die er níet in hoort."""
    p = tmp_path / "profiel.md"
    p.write_text("---\nname: x\napi_token: geheim-abc123\n---\n# Grenzen\nx\n",
                 encoding="utf-8")
    fm = vthconfig.configuratie(p)["profiel"]["frontmatter"]
    assert "api_token" not in fm, "een sleutel buiten de witte lijst hoort niet getoond"
    assert "geheim-abc123" not in str(vthconfig.configuratie(p))
    assert fm.get("name") == "x", "de witte lijst mag niet alles wegfilteren"


def test_een_ontbrekend_profiel_wordt_als_ontbrekend_gemeld_en_niet_weggelaten(tmp_path):
    """Weglaten zou precies de misconfiguratie verbergen die deze pagina hoort te tonen -- dat
    is één keer echt gebeurd met `normen_pad`."""
    c = vthconfig.configuratie(tmp_path / "bestaat-niet.md")
    assert c["profiel"]["beschikbaar"] is False
    assert c["profiel"]["reden"]
    assert c["telling"]["vraagregels"] > 0, "de rest van de configuratie blijft gewoon staan"


def test_een_verdwenen_profielsectie_valt_op_in_plaats_van_weg(tmp_path):
    p = tmp_path / "half.md"
    p.write_text("---\nname: x\n---\n# Grenzen\nAlleen deze.\n", encoding="utf-8")
    secties = {s["kop"]: s for s in vthconfig.configuratie(p)["profiel"]["secties"]}
    assert secties["Grenzen"]["tekst"] == "Alleen deze."
    assert secties["Identiteit en opdracht"]["tekst"] is None
    assert secties["Identiteit en opdracht"]["reden"]


# -- De routes en de pagina ----------------------------------------------------------------------

def test_de_configuratiepagina_bestaat_en_hangt_in_het_waterdossier():
    r = _client().get("/vth-config")
    assert r.status_code == 200
    assert "__WATERNAV__" not in r.text


def test_de_chatpagina_bestaat():
    assert _client().get("/vth-chat").status_code == 200


def test_de_configuratieroute_geeft_alles_terug():
    d = _client().get("/api/vth-config").json()
    for sleutel in ("profiel", "vermogens", "vraagregels", "aannames", "banden", "statussen",
                    "signaalregels", "taalregel", "telling"):
        assert sleutel in d, sleutel


def test_de_pagina_typt_geen_aantal_en_geen_regelnaam():
    """Alles telbaars en elke regelnaam komt uit `/api/vth-config`."""
    h = _client().get("/vth-config").text
    zichtbaar = re.sub(r"/\*.*?\*/", " ", h, flags=re.S)
    zichtbaar = re.sub(r"^\s*//.*$", " ", zichtbaar, flags=re.M)
    for fragment in ("vervangend_besluit", "geldt_nog_verlopen", "verlopen_voorschrift",
                     "10 vraagregels", "acht aannames"):
        assert fragment not in zichtbaar, f"{fragment!r} hoort uit de API te komen"


def test_de_chatroute_weigert_een_lege_vraag():
    r = _client().post("/api/vth-chat", json={})
    assert r.status_code == 422


def test_de_chatpagina_zegt_dat_de_routering_niet_door_een_model_gebeurt():
    """De belangrijkste zin op die pagina en de makkelijkste om kwijt te raken."""
    h = " ".join(_client().get("/vth-chat").text.split())
    assert "kiest haar bron niet met een taalmodel" in h


def test_de_configuratiepagina_toont_backticks_als_code_en_niet_als_leesteken():
    """Dezelfde fout als eerder op `/kwaliteit`: de aannames verwijzen met `backticks` naar een
    regel-id, en die stonden daar letterlijk op het scherm."""
    h = _client().get("/vth-config").text
    assert "const metCode =" in h
    assert "${metCode(a.toetsen_met)}" in h
    assert "${esc(a.toetsen_met)}" not in h


# -- Het bronnenregister op de configuratiepagina ------------------------------------------------

def test_de_configuratie_toont_het_bronnenregister_met_wat_er_aangesloten_is():
    """De vraag "waarom krijg ik hierop geen antwoord" is meestal met dit register te
    beantwoorden: de bron staat erin maar is niet bekabeld."""
    from leefomgevinglab.usecases.vthchat import bronregister as br
    reg = br.laad(Path(__file__).resolve().parents[1] / "docs" / "maas-vth-bronnen.csv")
    c = vthconfig.configuratie(PROFIEL, reg)
    b = c["bronregister"]
    assert b["beschikbaar"] and b["telling"]["bronnen"] == len(reg)
    assert 0 < b["telling"]["aangesloten"] < b["telling"]["bronnen"], (
        "alles of niets aangesloten maakt de kolom betekenisloos")
    assert all("aangesloten_als" in r for r in b["bronnen"])


def test_een_ontbrekend_bronregister_wordt_gemeld_en_niet_weggelaten():
    c = vthconfig.configuratie(PROFIEL, [])
    assert c["bronregister"]["beschikbaar"] is False
    assert c["bronregister"]["reden"]
    assert c["telling"]["vraagregels"] > 0, "de rest van de configuratie blijft staan"
