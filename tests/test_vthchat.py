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
from pathlib import Path

from leefomgevinglab.usecases.vthchat import bronnen as bronnen_mod
from leefomgevinglab.usecases.vthchat import bronregister as bronregister_mod
from leefomgevinglab.usecases.vthchat import intenties as intenties_mod
from leefomgevinglab.usecases.vthchat import service as service_mod

NAMEN = {"KNPMAAS": "Sappi Maastricht B.V.", "NATRON": "Solvay Chemie B.V."}
BRONNEN = Path(__file__).resolve().parents[1] / "docs" / "maas-vth-bronnen.csv"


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


def test_alleen_webbron_mag_het_net_op_en_dan_nog_injecteerbaar():
    """**Deze test is bijgesteld, niet verzwakt.** Hij eiste eerst dat geen enkele module van
    dit package netwerk doet; sinds `webbron` de open websites uit het register ophaalt is dat
    niet meer waar, en een test die dan maar wordt geschrapt bewaakt niets.

    De grens die wél klopt: de orkestratie blijft netwerkvrij — anders kan geen test haar
    toetsen zonder vier bronnen tegelijk op te hebben — en `webbron` raakt het net uitsluitend
    via `_standaard_ophalen`, zodat een aanroeper die functie altijd kan vervangen.
    """
    import pathlib
    basis = pathlib.Path(service_mod.__file__).parent
    for pad in sorted(basis.glob("*.py")):
        tekst = pad.read_text(encoding="utf-8")
        if pad.name == "webbron.py":
            assert tekst.count("httpx.") == 1, "precies één plek waar het net wordt geraakt"
            assert "def _standaard_ophalen" in tekst
            assert "ophalen or _standaard_ophalen" in tekst, "altijd te vervangen"
            continue
        assert "httpx" not in tekst, pad.name
        assert "requests" not in tekst, pad.name


def test_intenties_kent_de_vermogens_alleen_bij_naam():
    """De routeringsmodule mag niet van de vermogens afhangen; anders kan zij er een aanroepen
    en is de injectie in `service` een schijnvertoning."""
    import pathlib
    tekst = pathlib.Path(intenties_mod.__file__).read_text(encoding="utf-8")
    assert "from .bronnen" not in tekst and "import bronnen" not in tekst


# -- Het bronnenregister: de doorverwijzing bij een vraag die hier niet thuishoort -------------

def test_de_doorverwijzing_noemt_een_bron_die_bij_de_vraag_hoort():
    """**De klacht die deze module opleverde:** op te veel vragen kwam geen antwoord, terwijl
    in het bronnenregister van het pakket wel degelijk een bron staat die erover gaat. Stilte
    is hier niet van "er is niets" te onderscheiden."""
    reg = bronregister_mod.laad(BRONNEN)
    uit = bronregister_mod.doorverwijzing("Hoe werkt de immissietoets?", reg)
    assert uit and uit[0]["id"] == "IMMISSIE"
    assert uit[0]["aangesloten_als"] is None, "deze bron is hier niet bekabeld"
    assert uit[0]["prioriteit"] and uit[0]["toegang"]


def test_een_aangesloten_bron_wordt_als_aangesloten_herkend():
    reg = bronregister_mod.laad(BRONNEN)
    atlas = next(r for r in reg if r["id"] == "ATLAS")
    assert atlas["aangesloten_als"] == "vergunning"


def test_elke_aangesloten_bron_wijst_naar_een_vermogen_dat_bestaat():
    """Een dode verwijzing is erger dan geen verwijzing. Zelfde regel als de doorkijk op
    `/maquette`."""
    ids = {v["id"] for v in bronnen_mod.VERMOGENS}
    for bron, vermogen_id in bronregister_mod.AANGESLOTEN.items():
        assert vermogen_id in ids, f"{bron} wijst naar onbekend vermogen {vermogen_id!r}"


def test_zonder_treffer_komt_er_geen_willekeurige_bron_bovendrijven():
    reg = bronregister_mod.laad(BRONNEN)
    assert bronregister_mod.doorverwijzing("Hoe laat is het?", reg) == []


def test_de_doorverwijzing_verdwijnt_zodra_de_chat_zelf_iets_vindt():
    """Anders leidt zij af van een antwoord dat er gewoon is."""
    reg = bronregister_mod.laad(BRONNEN)
    met = vthchat.beantwoord("Hoe werkt de immissietoets bij een lozing?", bronregister=reg,
                             haal_vergunning=lambda v, w: _treffer("iets", "ergens"))
    zonder = vthchat.beantwoord("Hoe werkt de immissietoets?", bronregister=reg)
    assert met["doorverwijzing"] == []
    assert zonder["doorverwijzing"]


def test_een_ontbrekend_bronregister_breekt_de_chat_niet(tmp_path):
    reg = bronregister_mod.laad(tmp_path / "bestaat-niet.csv")
    assert reg == []
    d = vthchat.beantwoord("Hoe werkt de immissietoets?", bronregister=reg)
    assert d["bronregister_geladen"] is False
    assert d["antwoord"]


# -- De dekking van de routering ----------------------------------------------------------------

#: Twintig vragen die een VTH'er werkelijk zou stellen. Geen van de twintig is op de
#: trefwoordenlijsten afgestemd -- dat is het punt: zij meten de dekking in plaats van haar te
#: bevestigen. Bij het bouwen kregen er **acht** geen enkele route; dat was de aanleiding om
#: vier vermogens bij te schakelen die dit lab allang had.
PROEFVRAGEN = (
    "Wat is de KRW-norm voor zink?",
    "Welke PFAS zitten er in de Maas?",
    "Hoeveel zink wordt er bij Eijsden gemeten?",
    "Wat is de achtergrondconcentratie van nikkel?",
    "Welke stof heeft CAS-nummer 335-67-1?",
    "Wie is bevoegd gezag voor een lozing bij Roermond?",
    "Wat is de ABM-score van benzeen?",
    "Mag ik 500 kubieke meter per dag lozen op de Grensmaas?",
    "Wat zijn de BBT-conclusies voor de papierindustrie?",
    "Welke waterschappen liggen in het Maasstroomgebied?",
    "Hoe werkt de immissietoets?",
    "Welke bedrijven lozen het meeste stikstof?",
    "Wat is het debiet van de Maas bij Venlo?",
    "Welke ZZS staan er in het register?",
    "Wat zegt de Rekenkamer over industriele lozingen?",
    "Geef me het inspectieplan voor Solvay",
    "Hoeveel vergunningen zijn verlopen?",
    "Wat is een zeer zorgwekkende stof?",
    "Welke overschrijdingen zijn er benedenstrooms gemeten?",
    "Welk waterlichaam hoort bij Sappi?",
)


def test_minstens_vier_vijfde_van_de_proefvragen_krijgt_een_route():
    """Bij het bouwen was dit 12 van de 20. De ondergrens staat hier zodat een herschrijving
    van de trefwoorden niet stil dekking kan inleveren."""
    met_route = [v for v in PROEFVRAGEN if vthchat.bepaal(v, NAMEN)["intenties"]]
    assert len(met_route) >= 16, (
        f"maar {len(met_route)} van de {len(PROEFVRAGEN)} vragen krijgen een route: "
        + ", ".join(v for v in PROEFVRAGEN if not vthchat.bepaal(v, NAMEN)["intenties"]))


def test_elke_vraag_krijgt_een_route_of_een_doorverwijzing():
    """De harde eis die uit de klacht volgt: **nergens stilte.** Een vraag die geen vermogen
    raakt moet minstens zeggen waar het antwoord dan wel leeft."""
    reg = bronregister_mod.laad(BRONNEN)
    stil = []
    for v in PROEFVRAGEN:
        d = vthchat.beantwoord(v, namen=NAMEN, bronregister=reg)
        if not d["blokken"] and not d["doorverwijzing"]:
            stil.append(v)
    assert not stil, "deze vragen leveren niets en verwijzen nergens heen: " + "; ".join(stil)


def test_de_meeste_proefvragen_bereiken_een_open_website_uit_het_register():
    """**De klacht die het webvermogen opleverde:** de bronnen van de agent zijn vrijwel
    allemaal websites, en die werden alleen genoemd, niet bevraagd. Gemeten: twaalf van de
    twintig proefvragen raken nu minstens één open bron uit het register."""
    reg = bronregister_mod.laad(BRONNEN)
    leeg = {k: (lambda v, w: {"treffers": []}) for k in
            ("vergunning", "graaf", "kennisbasis", "begrip", "meting", "norm", "stof",
             "regels", "web")}
    met_web = [v for v in PROEFVRAGEN
               if any(b["vermogen"] == "web" for b in
                      vthchat.beantwoord(v, namen=NAMEN, bronregister=reg,
                                         halers=leeg)["blokken"])]
    assert len(met_web) >= 10, (
        f"maar {len(met_web)} van de {len(PROEFVRAGEN)} vragen bereiken een open website")


def test_zonder_bronregister_vuurt_het_webvermogen_niet():
    """Geen register betekent geen allowlist, en zonder allowlist mag er niets opgehaald
    worden. Dat moet uit de code volgen en niet uit het toeval dat er geen kandidaten zijn."""
    d = vthchat.beantwoord("Hoe werkt de immissietoets?", bronregister=[],
                           halers={"web": lambda v, k: {"treffers": [{"tekst": "x",
                                                                      "vindplaats": "y"}]}})
    assert not any(b["vermogen"] == "web" for b in d["blokken"])
