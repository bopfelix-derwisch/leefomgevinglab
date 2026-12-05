"""De kennis die de VTH-agent op 5 december 2026 kreeg, en de bewaking erop.

Deze kennis staat op **drie** plekken: als `kennis:`-blok in `agents.yaml` (wie haar draagt),
als `_kennis(...)`-aanroep in de vraagregel die haar uitvoert, en als `KENNISREGEL_PER_VRAAG`
zodat `/vth-config` de verbinding kan tonen zonder elke regel uit te voeren. Drie plekken
kunnen uit de pas lopen, en dan beweert een pagina een kennisoverdracht die er niet is.

Deze tests leggen de drie **tegen elkaar**, in beide richtingen -- hetzelfde patroon dat de
tegenstrijdigheid tussen W4 en maatregel 8 op `/datakwaliteit` ving. Een eenzijdige test (elke
yaml-regel bestaat in de code) laat een vraagregel die kennis claimt die de agent niet heeft
ongemoeid, en omgekeerd.
"""
import importlib
import inspect
import re

import pytest
import yaml

from leefomgevinglab.usecases import vthconfig
from leefomgevinglab.usecases.vthagent import vragen

AGENTS_PAD = "src/leefomgevinglab/usecases/toezicht/config/agents.yaml"


@pytest.fixture(scope="module")
def agents() -> dict:
    with open(AGENTS_PAD, encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def kennis(agents) -> dict:
    dragers = [(n, a["kennis"]) for n, a in agents.items() if a.get("kennis")]
    assert len(dragers) == 1, "de kennis hoort bij precies één agent te staan"
    return dict(dragers[0][1], agent=dragers[0][0])


def test_de_drager_is_een_agent_zonder_taalmodel(agents, kennis):
    """Dit is de hele reden dat juist deze agent haar draagt.

    Of een getal een meting, een toetsconventie of een detectiegrens is, is een vaststelling en
    geen weging. Krijgt deze agent ooit een `llm`-sleutel, dan valt deze test om -- en dat is
    precies het moment waarop iemand daar een besluit over moet nemen.
    """
    drager = agents[kennis["agent"]]
    assert "llm" not in drager, (
        f"{kennis['agent']} draagt de datakwaliteitskennis en heeft nu een llm-sleutel; "
        "dan kan een model gaan wegen of een getal een meting is")


def test_elke_toegepast_in_wijst_naar_een_functie_die_echt_bestaat(kennis):
    """`toegepast_in` is de belofte dat de kennis wordt uitgevoerd en niet alleen opgeschreven."""
    for regel in kennis["regels"]:
        pad = regel["toegepast_in"]
        modulenaam, _, functienaam = pad.rpartition(".")
        module = importlib.import_module(modulenaam)
        functie = getattr(module, functienaam, None)
        assert callable(functie), f"{pad} (kennisregel {regel['id']}) bestaat niet"
        assert functie in vragen.VRAAGREGELS, (
            f"{pad} bestaat wel maar staat niet in VRAAGREGELS, dus hij draait nooit")


def test_de_yaml_en_de_vraagregels_dekken_elkaar_precies(kennis):
    """Beide richtingen, want elke richting apart laat een halve breuk door."""
    uit_yaml = {r["id"] for r in kennis["regels"]}
    uit_code = set(vragen.KENNISREGEL_PER_VRAAG.values())
    assert uit_yaml == uit_code, (
        f"alleen in agents.yaml: {sorted(uit_yaml - uit_code)}; "
        f"alleen in de code: {sorted(uit_code - uit_yaml)}")


def test_de_tabel_en_de_aanroep_in_de_regel_zelf_zeggen_hetzelfde():
    """`KENNISREGEL_PER_VRAAG` is een tweede vermelding naast `_kennis("...")` in de functie.

    Deze test leest de broncode van elke vraagregel en eist dat de twee samenvallen, óók dat
    een regel die geen `_kennis` aanroept niet in de tabel staat. Zonder die tweede helft kan
    een vraagregel op `/vth-config` kennis claimen die zijn eigen vragen niet dragen.
    """
    gevonden = {}
    for functie in vragen.VRAAGREGELS:
        bron = inspect.getsource(functie)
        ids = re.findall(r'_kennis\(\s*"([a-z_]+)"\s*\)', bron)
        assert len(set(ids)) <= 1, f"{functie.__name__} roept _kennis met meerdere regels aan"
        if ids:
            gevonden[functie.__name__] = ids[0]
    assert gevonden == vragen.KENNISREGEL_PER_VRAAG


def test_de_kennis_komt_op_de_configuratiepagina_terecht():
    uit = vthconfig.configuratie(".claude/agents/maas-vth.md", None, AGENTS_PAD)
    k = uit["kennis"]
    assert k["beschikbaar"] and k["agent"] == "signaalsteller"
    assert k["mag_llm"] is False
    assert k["toegepast"] == len(k["regels"]) == uit["telling"]["kennisregels"]
    # Een blokstring uit YAML komt met harde regeleindes binnen; die horen niet in de JSON,
    # en de ASCII-streepjes uit het configuratiebestand horen op de pagina een gedachtestreep
    # te zijn -- de YAML blijft ASCII zodat zij in elke editor leesbaar is.
    assert all("\n" not in r["wat"] for r in k["regels"])
    assert any("\u2014" in r["wat"] for r in k["regels"])
    assert not any(" -- " in r["wat"] for r in k["regels"])
    assert " -- " not in k["aanleiding"]
    # En elke kennisregel wijst naar de vraagregel-id zoals de pagina die elders toont.
    ids = {r["id"] for r in uit["vraagregels"]}
    assert {r["vraagregel"] for r in k["regels"]} <= ids


def test_zonder_agents_pad_meldt_de_pagina_dat_in_plaats_van_te_zwijgen():
    """Een ontbrekende sleutel wordt als ontbrekend getoond -- zelfde regel als /onderwater.

    Zwijgen zou hier precies de misconfiguratie verbergen die deze pagina hoort te laten zien:
    een agent zonder kennisblok ziet er dan uit als een pagina zonder kennissectie.
    """
    uit = vthconfig.configuratie(".claude/agents/maas-vth.md", None, None)
    assert uit["kennis"]["beschikbaar"] is False
    assert uit["telling"]["kennisregels"] == 0
    # En de reden moet de juiste zijn. Zonder de eigen guard valt `None` door naar de
    # bestaanscontrole en meldt de pagina dat "het agentbestand ontbreekt" met een pad `None`
    # erbij -- een bestand dat niemand kan gaan zoeken. Dat de route geen YAML meekreeg is een
    # ander gebrek dan een YAML die weg is, en de lezer moet zien welk van de twee het is.
    assert "geen agents.yaml mee" in uit["kennis"]["reden"]
    assert "pad" not in uit["kennis"]


def test_een_agent_zonder_kennisblok_levert_geen_kennissectie(tmp_path):
    pad = tmp_path / "agents.yaml"
    pad.write_text("signaalsteller:\n  role: Signaalsteller\n", encoding="utf-8")
    uit = vthconfig.configuratie(".claude/agents/maas-vth.md", None, str(pad))
    assert uit["kennis"]["beschikbaar"] is False
    assert "geen enkele agent" in uit["kennis"]["reden"]
