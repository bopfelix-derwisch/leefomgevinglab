"""De route en de pagina van de VTH-agent.

Zonder netwerk: `/api/vth-agent` bevraagt de Atlas en kan hier dus niet draaien. Wat hier wél
te toetsen valt is alles wat daar niet van afhangt — dat de route bestaat, dat zij een onzinnige
peildatum weigert in plaats van er stil vandaag van te maken, en dat de pagina haar aantallen
uit de API haalt in plaats van ze te typen. De inhoudelijke afleiding staat in
`tests/test_vthagent.py`, op fixtures; de echte run in `tests/test_vthagent_live.py`.
"""
import re

from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.usecases import water_hub as wh


def _client():
    return TestClient(api_mod.app)


def test_de_pagina_bestaat_en_draagt_de_waternav():
    r = _client().get("/vth-agent")
    assert r.status_code == 200
    assert "__WATERNAV__" not in r.text, "de placeholder hoort vervangen te zijn"
    assert 'aria-current' in r.text


def test_de_pagina_is_lid_van_het_waterdossier():
    """Anders staat zij er wel maar vindt niemand haar; het lidmaatschap staat op één plek."""
    paden = {lid["pad"] for lid in wh.LEDEN}
    assert "/vth-agent" in paden


def test_de_route_weigert_een_peildatum_die_geen_datum_is():
    """Stil terugvallen op vandaag zou een advies opleveren over een andere dag dan gevraagd —
    en juist bij deze pagina bepaalt de peildatum wélke voorschriften gelden."""
    r = _client().get("/api/vth-agent", params={"vestiging": "X", "peildatum": "gisteren"})
    assert r.status_code == 400
    assert "JJJJ-MM-DD" in r.json()["detail"]


def test_de_route_eist_een_vestiging():
    assert _client().get("/api/vth-agent").status_code == 422


def test_de_pagina_typt_geen_aantal_en_geen_vraagtekst():
    """Alles telbaars en elke vraag komt uit `/api/vth-agent`. Een vraag die in de HTML staat
    zou blijven staan als de regel die haar oproept niet meer vuurt — en dan stelt de pagina
    een vraag die de agent niet heeft."""
    h = _client().get("/vth-agent").text
    zichtbaar = re.sub(r"/\*.*?\*/", " ", h, flags=re.S)
    zichtbaar = re.sub(r"^\s*//.*$", " ", zichtbaar, flags=re.M)
    for fragment in ("vervangend_besluit", "fractie_onbepaald", "Niet van toepassing",
                     "620 van de 782"):
        assert fragment not in zichtbaar, f"{fragment!r} hoort uit de API te komen"


def test_de_pagina_zegt_dat_het_een_concept_is_en_geen_vaststelling():
    """De belangrijkste zin op deze pagina, en de makkelijkste om te verliezen bij een
    herschrijving."""
    h = _client().get("/vth-agent").text
    genormaliseerd = " ".join(h.split())
    assert "concept voor menselijke validatie" in genormaliseerd
    assert "geen sanctieadvies" in genormaliseerd or "geen vaststelling" in genormaliseerd


def test_de_pagina_laat_de_identiteit_in_de_url_meereizen():
    """Zelfde fout als op `/toezicht` eerder: zonder dit leest iemand een advies over een
    andere vergunning dan hij denkt te hebben geopend."""
    h = _client().get("/vth-agent").text
    assert "history.replaceState" in h
    assert 'searchParams.set("vestiging"' in h


def test_de_route_hergebruikt_de_context_van_toezicht():
    """Twee pagina's die hun waterlichaam of hun overschrijdingen los van elkaar afleiden,
    kunnen over hetzelfde feit iets anders zeggen -- dat is bij `/wasstraat` en `/toezicht`
    eerder echt gebeurd."""
    bron = __import__("inspect").getsource(api_mod.api_vth_agent)
    assert "_toezicht_context(" in bron
    assert "waterlichaam_van_vestiging" not in bron, "niet opnieuw afleiden"


def test_de_route_geeft_geen_taalmodel_mee():
    bron = __import__("inspect").getsource(api_mod.api_vth_agent)
    assert "llm=None" in bron
