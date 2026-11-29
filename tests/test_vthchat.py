"""De VTH-chat: de routering, de orkestratie en de taalmodelgrens.

Wat hier bewaakt wordt is niet of het antwoord mooi is, maar of de chat **kan zeggen waarlangs
zij eraan kwam** en of zij zwijgt waar zij niets weet. Drie dingen in het bijzonder:

1. **De routering is deterministisch.** Een taalmodel dat de bron kiest faalt stil: er komt een
   keurig antwoord uit de verkeerde werkelijkheid. Die keuze staat hier vast en wordt getoetst.
2. **Een ontbrekend vermogen is een mededeling.** Zonder die regel wordt het antwoord
   stilzwijgend kleiner en is "niets gevonden" niet van "niet gekeken" te onderscheiden.
3. **Het model staat buiten het feitenpad.** Zonder model, bij een fout, of bij een zin die de
   taalregel breekt, blijft de deterministische samenvatting staan.
"""
from leefomgevinglab.usecases import vthchat
from leefomgevinglab.usecases.toezicht import uitleg as toezicht_uitleg
from leefomgevinglab.usecases.vthchat import bronnen as bronnen_mod
from leefomgevinglab.usecases.vthchat import intenties as intenties_mod
from leefomgevinglab.usecases.vthchat import service as service_mod

NAMEN = {"KNPMAAS": "Sappi Maastricht B.V.", "NATRON": "Solvay Chemie B.V."}


def _treffer(tekst="iets", vindplaats="ergens"):
    return {"treffers": [{"tekst": tekst, "vindplaats": vindplaats}]}


# -- De routering -----------------------------------------------------------------------------

def test_een_vraag_kan_meerdere_vermogens_raken():
    """Kiezen zou hier verlies zijn: "wat zegt de ILT over Sappi" is een vraag over het
    register én over de rapporten."""
    r = vthchat.bepaal("Wat zegt de ILT over de vergunning van Sappi?", NAMEN)
    assert {i["vermogen"] for i in r["intenties"]} >= {"vergunning", "kennisbasis"}
    assert r["vestiging"] == ("KNPMAAS", "Sappi Maastricht B.V.")


def test_elke_intentie_zegt_waarom_zij_vuurde():
    for i in vthchat.bepaal("Hoeveel vergunningen zijn verlopen?", NAMEN)["intenties"]:
        assert i["waarom"], i["vermogen"]


def test_de_vestigingsmatch_gaat_niet_op_een_rechtsvorm():
    """Zou "B.V." meetellen, dan matcht het halve register op elke vraag."""
    assert vthchat.bepaal("Wat is er bekend over B.V.?", NAMEN)["vestiging"] is None


def test_de_vestigingsmatch_negeert_diakrieten_niet():
    r = vthchat.bepaal("wat speelt er bij sappi", NAMEN)
    assert r["vestiging"][0] == "KNPMAAS"


def test_trefwoorden_matchen_op_woordgrens():
    """`ilt` in 'filtratie' en `tel ` in 'tellurium' zijn precies de vals-positieven die
    `toezicht` met de bare Aquo-codes al eens opleverde."""
    r = vthchat.bepaal("Wat is de grenswaarde na filtratie voor tellurium?", {})
    assert "kennisbasis" not in {i["vermogen"] for i in r["intenties"]}


def test_een_vraag_zonder_route_levert_een_uitleg_en_geen_leeg_antwoord():
    d = vthchat.beantwoord("Hoe laat is het?")
    assert d["blokken"] == []
    assert d["geen_route"], "een lege reactie is niet van 'er is niets' te onderscheiden"


# -- De orkestratie ---------------------------------------------------------------------------

def test_een_niet_bekabeld_vermogen_staat_als_zodanig_in_het_antwoord():
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN)
    graaf = next(b for b in d["blokken"] if b["vermogen"] == "graaf")
    assert graaf["status"] == "niet_beschikbaar"
    assert graaf["reden"]


def test_een_vermogen_dat_struikelt_laat_de_chat_niet_vallen():
    def stuk(vraag, vestiging):
        raise RuntimeError("bron plat")
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN, haal_graaf=stuk)
    graaf = next(b for b in d["blokken"] if b["vermogen"] == "graaf")
    assert graaf["status"] == "fout"
    assert "RuntimeError" in graaf["reden"]


def test_een_leeg_resultaat_is_geen_bewijs_van_afwezigheid():
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {"treffers": []})
    graaf = next(b for b in d["blokken"] if b["vermogen"] == "graaf")
    assert graaf["status"] == "leeg"
    assert "geen bewijs van afwezigheid" in graaf["reden"]


def test_een_vermogen_kan_de_velden_van_het_blok_niet_kapen():
    """**Dit ging live mis.** Een haler die zelf een sleutel `status` teruggaf wierp een
    `TypeError` en gaf een HTTP 500. Het contract van het blok wint nu, en wat de haler onder
    die naam meegaf verdwijnt niet maar krijgt een voorvoegsel."""
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {**_treffer(), "status": "gekaapt",
                                                     "naam": "gekaapt"})
    graaf = next(b for b in d["blokken"] if b["vermogen"] == "graaf")
    assert graaf["status"] == "ok"
    assert graaf["naam"] == bronnen_mod.vermogen("graaf")["naam"]
    # Niet alleen "het contract wint" maar ook "de waarde verdwijnt niet": zonder het
    # voorvoegsel zou de haler zijn eigen status stil kwijt zijn.
    assert graaf["eigen_status"] == "gekaapt"
    assert graaf["eigen_naam"] == "gekaapt"
    assert set(service_mod.BLOKVELDEN) <= set(graaf), "elk contractveld hoort er te staan"


# -- De taalmodelgrens ------------------------------------------------------------------------

def test_zonder_taalmodel_komt_er_toch_een_antwoord():
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {**_treffer(), "rijen": 3})
    assert d["antwoord"]
    assert d["antwoord_herkomst"] == "deterministisch"


def test_een_model_dat_de_taalregel_breekt_wordt_verworpen_en_niet_opgeschoond():
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {**_treffer(), "rijen": 1},
                           llm=lambda p: "Hier is sprake van een overtreding.")
    assert d["antwoord_herkomst"] == "deterministisch"
    assert "overtreding" not in d["antwoord"].lower()


def test_een_model_dat_struikelt_laat_de_deterministische_zin_staan():
    def stuk(prompt):
        raise TimeoutError
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {**_treffer(), "rijen": 1}, llm=stuk)
    assert d["antwoord_herkomst"] == "deterministisch"
    assert d["antwoord"]


def test_een_bruikbare_modelzin_wordt_wel_overgenomen_en_als_zodanig_gemarkeerd():
    d = vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                           haal_graaf=lambda v, w: {**_treffer(), "rijen": 1},
                           llm=lambda p: "Drie vergunningen dragen geen geldende eis meer.")
    assert d["antwoord_herkomst"] == "taalmodel"


def test_het_model_krijgt_alleen_treffers_met_hun_vindplaats_te_zien():
    """Het mag niets toevoegen dat niet in de blokken staat; dan moet de prompt ook niets
    anders bevatten dan die blokken."""
    gezien = {}

    def vang(prompt):
        gezien["prompt"] = prompt
        return "ok"
    vthchat.beantwoord("Hoeveel vergunningen zijn verlopen?", namen=NAMEN,
                       haal_graaf=lambda v, w: {**_treffer("54 verlopen", "toezichtgraaf")},
                       llm=vang)
    assert "54 verlopen" in gezien["prompt"] and "toezichtgraaf" in gezien["prompt"]
    assert "overtreding" in gezien["prompt"], "de prompt verbiedt het woord expliciet"


# -- Het vermogensregister --------------------------------------------------------------------

def test_elk_vermogen_zegt_of_er_een_taalmodel_aan_te_pas_komt_en_waarvoor():
    for v in bronnen_mod.VERMOGENS:
        assert isinstance(v["taalmodel"], bool), v["id"]
        assert v["waarvoor"], v["id"]
        assert v["grens"], v["id"]
        assert v["bron"], v["id"]


def test_de_meerderheid_van_de_vermogens_draait_zonder_taalmodel():
    """Niet esthetisch maar inhoudelijk: zodra het model in het feitenpad zit, is de herkomst
    van een bewering niet meer na te lopen."""
    zonder = [v for v in bronnen_mod.VERMOGENS if not v["taalmodel"]]
    assert len(zonder) > len(bronnen_mod.VERMOGENS) / 2


def test_de_taalregel_is_dezelfde_als_die_van_toezicht():
    """Twee lijsten die uit elkaar lopen betekent dat één pagina iets toelaat wat de andere
    verbiedt, zonder dat iets omvalt."""
    assert set(service_mod.VERBODEN) == set(toezicht_uitleg._VERBODEN)


def test_de_module_doet_zelf_geen_netwerk():
    import pathlib
    basis = pathlib.Path(service_mod.__file__).parent
    for pad in sorted(basis.glob("*.py")):
        tekst = pad.read_text(encoding="utf-8")
        assert "httpx" not in tekst, pad.name
        assert "requests" not in tekst, pad.name


def test_intenties_kent_de_vermogens_alleen_bij_naam():
    """De routeringsmodule mag niet van de vermogens afhangen; anders kan zij er een aanroepen
    en is de injectie in `service` een schijnvertoning."""
    import pathlib
    tekst = pathlib.Path(intenties_mod.__file__).read_text(encoding="utf-8")
    assert "from .bronnen" not in tekst and "import bronnen" not in tekst
