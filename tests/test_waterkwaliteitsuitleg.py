"""`/kwaliteit` — de vier beelden van het waterdossier.

Deze pagina beschreef acht POC's in lappen tekst en liet het grootste dossier weg. Drie dingen
maakten dat dossier ondoorgrondelijk: hoe een bovenstroomse vergunning doorwerkt, dat de
indirecte lozingen ontbreken, en wat de datakwaliteit van de vergunningen zelf is. Die drie
zijn geen opsomming maar een keten, en daarom vier tekeningen.

**Wat hier bewaakt wordt is vooral één ding: geen getypt getal.** Op een pagina die over
datakwaliteit gaat is een getal dat niet meer klopt de pijnlijkste fout die er is — en de
vorige tekst had er een (782 voorschriften, terwijl het er na ontdubbeling 621 zijn).
"""
import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.usecases import waterkwaliteitsuitleg as wk


def _client():
    return TestClient(api_mod.app)


#: Een klein, verzonnen register: genoeg om de afleiding te controleren zonder de Atlas te
#: bevragen. De getallen hieronder zijn met de hand na te rekenen, en dat is het punt.
NEP = [
    {"naam": "Proefbedrijf", "kenmerk": "AB-1", "locatiecode": "PROEF", "voorschriften": [
        {"parameter": "zink", "waarde": 0.3, "eenheid": "milligram per liter",
         "bemonstering": "Steekmonster", "rd": [180000.0, 320000.0]},
        {"parameter": "zink", "waarde": 0.3, "eenheid": "milligram per liter",
         "bemonstering": "Steekmonster", "rd": [180000.0, 320000.0]},   # letterlijk dubbel
        # Zelfde stof, zelfde grenswaarde, ánder regime: voor een vracht is dit een duplicaat,
        # voor toezicht een tweede eis. Hierop lopen de twee tellingen van hetzelfde register
        # uiteen.
        {"parameter": "zink", "waarde": 0.3, "eenheid": "milligram per liter",
         "bemonstering": "Verzamelmonster gedurende 24 uur", "rd": [180000.0, 320000.0]},
        {"parameter": "Debiet", "waarde": 100.0, "eenheid": "kubieke meter per uur",
         "bemonstering": "Rechtstreekse meting", "rd": [180000.0, 320000.0]},
        {"parameter": "ijzer", "waarde": 2.0, "eenheid": "milligram per liter",
         "bemonstering": "Steekmonster", "rd": [180000.0, 320000.0]},   # buiten de crosswalk
    ]},
    {"naam": "Rioolwaterzuivering Proefstad", "kenmerk": None, "locatiecode": "RWZIP",
     "voorschriften": [
        {"parameter": "stikstof totaal", "waarde": 10.0, "eenheid": "milligram per liter",
         "bemonstering": "Verzamelmonster gedurende 24 uur", "rd": [181000.0, 321000.0]},
     ]},
]


@pytest.fixture(scope="module")
def d():
    return wk.uitleg(cache_dir="/tmp", _posten=NEP)


# --- De afleiding ------------------------------------------------------------------------

def test_de_getallen_komen_uit_het_register_en_niet_uit_de_tekst(d):
    """Alles telbaars wordt geteld. Zou een getal hier hard staan, dan gaat de pagina liegen
    zodra het register verandert — en precies dat is er eerder gebeurd."""
    assert d["beschikbaar"]
    assert d["register"]["vestigingen"] == len(NEP)
    assert d["register"]["voorschriften_ruw"] == 6
    assert d["register"]["voorschriften"] == 4, "de letterlijke dubbele rij hoort eruit"
    assert d["register"]["dubbel"] == 2
    assert d["register"]["zonder_kenmerk"] == 1


def test_de_trechter_loopt_van_breed_naar_smal(d):
    """Een trechter die ergens breder wordt klopt niet. En elke stap moet zeggen waaróm er
    iets afvalt; een getal zonder reden is een bewering."""
    n = [t["n"] for t in d["trechter"]]
    assert n == sorted(n, reverse=True), f"de trechter loopt niet aflopend: {n}"
    for t in d["trechter"]:
        assert t["stap"] and t["wat"], t


def test_een_concentratie_met_debiet_levert_een_vracht_en_zonder_debiet_niet():
    """De kern van de datakwaliteit, en de reden dat `debiet bij de eis` als gat genoemd staat.
    Dezelfde eis met en zonder debiet-voorschrift, en de uitkomst hoort te verschillen."""
    met = wk.uitleg(cache_dir="/tmp", _posten=NEP)
    zonder = wk.uitleg(cache_dir="/tmp", _posten=[{
        **NEP[0],
        "voorschriften": [v for v in NEP[0]["voorschriften"] if v["parameter"] != "Debiet"],
    }])
    assert met["vracht"]["uit_concentratie"] >= 1
    assert zonder["vracht"]["uit_concentratie"] == 0
    assert zonder["vracht"]["onbepaald"] >= 1, (
        "zonder debiet hoort een concentratie-eis onbepaald te zijn, niet stil te verdwijnen")


def test_de_zuiveringen_worden_apart_geteld(d):
    """De indirecte lozingen zijn het vierde beeld. Welke grootheden een zuivering begrenst is
    de hele pointe: alles daarbuiten komt zonder norm in de rivier."""
    assert d["indirect"]["zuiveringen"] == 1
    assert d["indirect"]["parameters"] == ["stikstof totaal"]


def test_een_wegvallende_bron_zegt_dat_in_plaats_van_nullen_te_tonen():
    """Een uitlegpagina die stilletjes nullen toont is erger dan een die zegt dat zij niets
    weet — zeker deze, die over datakwaliteit gaat."""
    def stuk(*_a, **_k):
        raise RuntimeError("bron weg")
    import leefomgevinglab.usecases.waterkwaliteitsuitleg as mod
    oud = mod._atlas
    mod._atlas = stuk
    try:
        u = mod.uitleg(cache_dir="/tmp")
    finally:
        mod._atlas = oud
    assert u["beschikbaar"] is False and u["reden"]


# --- Wat de uitleg belooft ------------------------------------------------------------------

def test_elk_gat_zegt_wat_het_kost_en_wat_het_gevolg_is(d):
    """Een ontbrekend veld opsommen is niet genoeg: de lezer moet zien waar het zich verderop
    wreekt. Dat is precies wat de lappen tekst niet deden."""
    assert len(d["gaten"]) >= 5
    for g in d["gaten"]:
        assert g["veld"] and g["kost"] and g["gevolg"], g


def test_de_labkeuzes_staan_als_labkeuze(d):
    """De stroomvolgorde, de jaarafvoer en de zoekstraal komen uit geen enkele bron. Op een
    plaat die laat zien welke vergunningen meetellen is dat geen voetnoot."""
    lab = [h for h in d["herkomst"] if h["van"] == "lab"]
    bron = [h for h in d["herkomst"] if h["van"] == "bron"]
    assert lab and bron
    tekst = " ".join(h["wat"] + " " + h["bron"] for h in lab).lower()
    assert "stroomvolgorde" in tekst and "zoekstraal" in tekst


def test_de_uitleg_noemt_de_bovengrens_en_vermijdt_een_vaststelling(d):
    """Dezelfde regel als op `/kmg`: de toerekening is een bovengrens en nooit een uitspraak
    over wie een overschrijding veroorzaakt. Vermijden is niet genoeg — het moet er staan."""
    h = _client().get("/kwaliteit").text.lower()
    assert "bovengrens" in h
    assert "nooit een vaststelling" in h
    assert "veroorzaakt door" not in h


# --- De pagina -------------------------------------------------------------------------------

def test_de_pagina_haalt_de_uitleg_uit_de_api_en_typt_geen_aantal():
    """Geen aantal, geen parameternaam en geen waterlichaamcode in de HTML: alles komt uit
    `/api/kwaliteit/waterdossier`. Anders kan de plaat iets anders tonen dan het register zegt."""
    import re
    h = _client().get("/kwaliteit").text
    assert "/api/kwaliteit/waterdossier" in h
    zichtbaar = re.sub(r"/\*.*?\*/", " ", h, flags=re.S)
    zichtbaar = re.sub(r"^\s*//.*$", " ", zichtbaar, flags=re.M)
    for getal in ("621", "782", "518", "NL91BOM", "Bovenmaas"):
        assert getal not in zichtbaar, f"{getal!r} hoort uit de API te komen, niet uit de HTML"


def test_de_vier_beelden_staan_op_de_pagina():
    h = _client().get("/kwaliteit").text
    for fn in ("beeldVelden", "beeldTrechter", "beeldStroom", "beeldGat"):
        assert fn in h, fn
    assert "Waterdossier — waarom dit moeilijk te doorgronden is" in h


def test_de_code_en_het_debiet_staan_niet_aan_elkaar_geplakt():
    """**Een echte renderfout.** De waterlichaamcode en het debiet stonden als twee inline
    spans naast elkaar en lazen als één woord: `NL91BOM230 m³/s`. Allebei een eigen regel."""
    h = _client().get("/kwaliteit").text
    assert 'class="code"' in h and 'class="debiet"' in h
    for klasse in (".wl span.code", ".wl span.debiet"):
        regel = h.split(klasse)[1].split("}")[0]
        assert "display: block" in regel, f"{klasse} hoort blok te zijn, niet inline"


def test_alleen_een_ontbrekend_veld_is_doorgestreept():
    """De herkomsttabel hergebruikte de gele kop van de gatenkaart en kreeg de doorhaling er
    gratis bij. "De stroomvolgorde van de Maas" doorgestreept lezen betekent iets heel anders
    dan "dit is een keuze van dit lab"."""
    h = _client().get("/kwaliteit").text
    assert ".kaartje.mist.gaten .veldrij b { text-decoration: line-through" in h
    algemeen = h.split(".kaartje.mist .veldrij b {")[1].split("}")[0]
    assert "line-through" not in algemeen


def test_een_rij_waterlichamen_die_afbreekt_eindigt_niet_open():
    """Op telefoonbreedte breekt de stroomstrook in drie rijen. Met `border-right: none` op
    elke tegel en een rand alleen op `:last-child` eindigden de eerste twee rijen open aan de
    rechterkant — precies de kant waar de stroom verder gaat. Nu draagt elke tegel haar eigen
    rechterrand en trekt de volgende die met -1px weer dicht."""
    h = _client().get("/kwaliteit").text
    regel = h.split(".wl { flex:")[1].split("}")[0]
    assert "margin-right: -1px" in regel
    assert "border-right: none" not in regel


def test_de_herkomsttekst_toont_geen_backticks_maar_code():
    """De brontekst wijst modulenamen aan met accenten. Door ze met `esc()` te renderen stonden
    die accenten letterlijk op het scherm, en liep `kmg/toerekening.STROOMVOLGORDE` als één
    onbreekbaar woord de kaart uit."""
    h = _client().get("/kwaliteit").text
    assert "const metCode =" in h
    assert "${metCode(h.bron)}" in h
    assert "${esc(h.bron)}" not in h
    css = h.split(".veldrij span code {")[1].split("}")[0]
    assert "overflow-wrap: anywhere" in css


def test_elke_backtick_in_de_herkomst_is_een_paar():
    """`metCode` zet alleen gesloten paren om; een losse accent blijft als leesteken staan."""
    for h in wk.HERKOMST:
        assert h["bron"].count("`") % 2 == 0, h["wat"]


def test_een_aspectregel_valt_op_een_telefoon_niet_in_kolommen_uiteen():
    """`ul.aspects li` is een flexbox, dus elke `<code>` erin werd een eigen kolom: op 420px
    stond "Coördinaatstelsel is keer op keer de valkuil:" naast "EPSG:28992" naast de rest,
    elk in een strook van een paar woorden breed."""
    h = _client().get("/kwaliteit").text
    blok = h.split("@media (max-width: 620px) {")[1].split("\n    }")[0]
    assert "ul.aspects li { display: block; }" in blok


def test_hetzelfde_register_telt_621_en_650_en_de_pagina_zegt_waarom():
    """Twee pagina's in dit lab tellen hetzelfde Maasregister en komen op een ander aantal
    voorschriften uit: `toezicht` ontdubbelt mét het bemonsteringsregime in de sleutel (650),
    de vrachtkant zonder (621). Allebei goed, want het zijn andere vragen — maar een lezer die
    de twee getallen naast elkaar ziet moet niet hoeven raden. Dus telt deze module ze allebei
    en zegt de pagina het verschil."""
    r = wk.uitleg(cache_dir="/tmp", _posten=NEP)["register"]
    assert (r["voorschriften"], r["voorschriften_met_regime"]) == (4, 5), (
        "de regime-sleutel houdt de tweede zink-eis apart, de vrachtsleutel niet")
    h = _client().get("/kwaliteit").text
    assert "${nl(d.register.voorschriften_met_regime)}" in h
    assert "bemonsteringsregime in de sleutel" in h


def test_geen_uitgeschreven_aantal_in_de_vier_beelden():
    """"dus op de code alleen zijn er acht onbereikbaar" stond uitgetypt naast getallen die
    allemaal uit de API kwamen — het verschil tussen 69 vestigingen en 61 locatiecodes. Een
    uitgeschreven getal veroudert net zo stil als een cijfer."""
    h = _client().get("/kwaliteit").text
    beelden = h.split("function beeldVelden")[1].split("(async () =>")[0]
    for woord in ("acht", "negen", "zeven", "twaalf"):
        assert f" {woord} " not in beelden, f"{woord!r} hoort uit de API te komen"


def test_een_lang_veldlabel_botst_niet_met_de_tekst_ernaast():
    """De labelkolom is 112px breed en "geldigheidsperiode" past daar niet in; zonder afbreking
    liep het woord over de uitleg ernaast heen."""
    h = _client().get("/kwaliteit").text
    regel = h.split(".veldrij b { color:")[1].split("}")[0]
    assert "overflow-wrap: break-word" in regel


# --- Wat "buiten de crosswalk" eigenlijk is ----------------------------------------------------

def test_de_vier_soorten_tellen_samen_op_tot_het_getal_in_de_trechter():
    """De uitsplitsing mag niet naast de telling gaan zweven: wat de trechter als verlies
    noemt, moet hieronder precies verdeeld terugkomen."""
    d = wk.uitleg(cache_dir="/tmp", _posten=NEP)
    c = d["crosswalk"]
    assert sum(s["aantal"] for s in c["soorten"]) == c["buiten_totaal"]


def test_een_eenheid_die_geen_massa_is_kan_nooit_een_vracht_zijn():
    """Zuurgraad, warmte en temperatuur stonden in dezelfde emmer als 'stof die dit lab niet
    volgt'. Dat is een categoriefout: het zijn toestanden, geen hoeveelheden stof."""
    for eenheid in ("dimensieloos", "graad Celsius", "megajoule per seconde"):
        v = {"parameter": "Zuurgraad", "eenheid": eenheid, "waarde": 7.0}
        assert wk.soort_buiten_crosswalk(v, {"zuurgraad": "pH"}) == "geen_vracht"


def test_een_somparameter_wordt_als_zodanig_herkend():
    v = {"parameter": "som 6 metalen (Zn, Cu, Pb, Ni, Cr, As)",
         "eenheid": "milligram per liter", "waarde": 1.0}
    assert wk.soort_buiten_crosswalk(v, {}) == "somparameter"


def test_zonder_geldige_aquo_code_is_een_stof_niet_aan_een_meting_te_koppelen():
    """`Zwevende stof` is hiervan het geval dat ertoe doet: de meest voorkomende parameter in
    het register, met een ingetrokken code."""
    v = {"parameter": "Zwevende stof", "eenheid": "milligram per liter", "waarde": 30.0}
    assert wk.soort_buiten_crosswalk(v, {}) == "geen_code"
    assert wk.soort_buiten_crosswalk(v, {"zwevende stof": "ZS"}) == "zou_te_volgen"


def test_zonder_de_aquo_tabel_zegt_de_uitsplitsing_dat_zelf():
    """Anders valt alles in 'geen geldige code' en leest dat als een bevinding over de bron,
    terwijl het een ontbrekende referentie aan onze kant is."""
    d = wk.uitleg(cache_dir="/tmp", _posten=NEP)
    assert d["crosswalk"]["aquo_geladen"] is False
    assert d["crosswalk"]["reden"]


def test_de_pagina_legt_uit_wat_een_crosswalk_is():
    """Het woord stond op een publieke pagina zonder dat het ergens werd uitgelegd."""
    h = _client().get("/kwaliteit").text
    assert "beeldCrosswalk" in h
    assert "${esc(c.uitleg)}" in h
    assert "vertaaltabel" in wk.CROSSWALK_UITLEG


def test_elke_soort_zegt_wat_zij_is_en_wat_het_gevolg_is():
    for s in wk.BUITEN_SOORTEN:
        assert s["kop"] and len(s["wat"]) > 40 and len(s["gevolg"]) > 20, s["id"]
