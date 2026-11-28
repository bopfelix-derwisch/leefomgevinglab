"""De routes `/kennisbasis`, `/api/kennisbasis` en `/api/kennisbasis/zoek`.

De pagina haalt *alles* uit de API en typt zelf geen bevinding, geen citaat en geen bronnaam.
Zou zij dat wel doen, dan kan de plaat iets anders tonen dan het dossier zegt -- en dan heeft de
citaatcontrole geen waarde meer, want zij controleert het model en niet de HTML.

De interactietests onderaan pinnen de drie fouten vast die deze vorm van plaat in dit lab eerder
heeft gemaakt: een pointer-capture die alle klikken opslokt, een hoek die de verkeerde kant op
kantelt, en een stapel die zichzelf niet inpast.
"""
import re

from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.kennisbasis import bevindingen as bv
from leefomgevinglab.kennisbasis import bronnen as br


def _client():
    return TestClient(api_mod.app)


def _plat(html: str) -> str:
    """Witruimte genormaliseerd -- de HTML breekt op leeslengte af, dus een zoekterm met enkele
    spaties matcht anders niets. Zie `tests/test_api_maquette.py`, waar dit eerder misging."""
    return re.sub(r"\s+", " ", html)


# -- De API -------------------------------------------------------------------------------------

def test_de_api_levert_het_hele_dossier():
    d = _client().get("/api/kennisbasis").json()
    for sleutel in ("dossier", "bronnen", "themas", "verbanden", "onbesproken", "herkomst",
                    "bouwstenen", "geschikt", "graafvragen", "graaf", "gezondheid", "telling"):
        assert d[sleutel], sleutel
    assert len(d["bronnen"]) == len(br.BRONNEN)
    assert d["telling"]["bevindingen"] == len(bv.BEVINDINGEN)


def test_de_route_raakt_geen_bron_en_is_dus_snel():
    """Een kennisbasis over vier pdf's mag niet afhangen van de bereikbaarheid van een dienst.
    De citaatcontrole leest van NVMe, de rest komt uit de code."""
    import time
    t0 = time.perf_counter()
    assert _client().get("/api/kennisbasis").status_code == 200
    assert time.perf_counter() - t0 < 2.5


def test_de_api_meldt_de_gezondheid_van_de_kennisbasis_zelf():
    """Dit dossier gaat over rapporten die zeggen dat niemand weet wat er is. Een pagina die dat
    behandelt en zelf niet zegt waar haar getallen op rusten, doet precies waar zij over
    klaagt."""
    g = _client().get("/api/kennisbasis").json()["gezondheid"]
    assert set(g) >= {"citaten_gecontroleerd", "citaten", "citaten_fout",
                      "documenten_op_schijf", "documenten", "index"}
    assert g["documenten"] == len(br.BRONNEN)


def test_elke_graafvraag_komt_met_haar_query_en_haar_uitkomst_mee():
    """De pagina toont de SPARQL achter een uitkomst. Zonder die query is de uitkomst een
    bewering, en dan had er net zo goed een getal kunnen staan."""
    for v in _client().get("/api/kennisbasis").json()["graafvragen"]:
        assert v["vraag"] and v["waarom"] and v["sparql"] and v["rijen"]
        assert "SELECT" in v["sparql"].upper()


# -- De zoekroute ---------------------------------------------------------------------------------

def test_zoeken_zonder_index_meldt_dat_in_plaats_van_niets_te_vinden(monkeypatch):
    """Een lege trefferlijst leest als 'hierover staat niets in de rapporten'. Dat is iets heel
    anders dan 'de index is niet gebouwd', en het verschil moet in het antwoord staan."""
    monkeypatch.setattr(api_mod.kennisbasis_index, "laad", lambda: None)
    d = _client().post("/api/kennisbasis/zoek", json={"vraag": "iets"}).json()
    assert d["passages"] == [] and d["antwoord"] is None
    assert "index" in d["reden"] and "23_bouw_kennisbasis" in d["reden"]


def test_zoeken_zonder_taalmodel_levert_nog_steeds_de_passages(monkeypatch):
    """De passages zijn het product; de samenvatting is een laag erbovenop. Valt het taalmodel
    weg, dan hoort de kennisbasis niet mee te vallen."""
    class NepStore:
        chunks = [{}]

        def search(self, q, k):
            return [{"text": "een passage", "bron": "ilt", "bron_titel": "De basis moet op orde",
                     "uitgever": "ILT", "pagina": 5, "deel": 0,
                     "url": "https://example.invalid#page=5", "score": 0.9}]

    monkeypatch.setattr(api_mod.kennisbasis_index, "laad", lambda: NepStore())
    monkeypatch.setattr(api_mod, "_rag_embed_fn", lambda: (lambda teksten: [[0.0, 1.0]]))
    d = _client().post("/api/kennisbasis/zoek",
                       json={"vraag": "iets", "samenvatten": False}).json()
    assert len(d["passages"]) == 1
    assert d["passages"][0]["pagina"] == 5 and d["antwoord"] is None
    assert d["reden"] is None


def test_een_passage_draagt_altijd_haar_vindplaats(monkeypatch):
    """Zonder bron en pagina is een opgehaald fragment niet na te lezen, en dan is de index een
    zoekmachine zonder bronvermelding."""
    from leefomgevinglab.kennisbasis import index as ix
    store = ix.laad()
    if store is None:
        import pytest
        pytest.skip("index niet gebouwd; scripts/23_bouw_kennisbasis.py --index")
    for c in store.chunks[:50]:
        assert c["bron"] in {b["id"] for b in br.BRONNEN}
        assert c["pagina"] >= 1 and c["url"].endswith(f"#page={c['pagina']}")


# -- De pagina ------------------------------------------------------------------------------------

def test_de_pagina_haalt_haar_inhoud_uit_de_api_en_typt_niets_zelf():
    """Geen citaat, geen bevindingskop en geen brontitel in de HTML. Zou dat wel zo zijn, dan
    kan de plaat iets anders tonen dan het dossier zegt en controleert de citaattest de
    verkeerde tekst."""
    r = _client().get("/kennisbasis")
    assert r.status_code == 200
    assert "/api/kennisbasis" in r.text
    plat = _plat(r.text)
    for b in bv.BEVINDINGEN:
        assert b["citaat"] not in plat, f"{b['id']}: het citaat hoort uit de API te komen"
        assert b["kop"] not in plat, f"{b['id']}: de kop hoort uit de API te komen"
    for bron in br.BRONNEN:
        assert bron["url"] not in r.text, f"{bron['id']}: de URL hoort uit de API te komen"
    for t in bv.THEMAS:
        assert t["naam"] not in plat



def test_de_pagina_noemt_zichzelf_geen_samenvatting():
    """Het onderscheid waar deze kennisbasis op rust: een citaat met vindplaats is iets anders
    dan een samenvatting."""
    plat = _plat(_client().get("/kennisbasis").text)
    assert "geen samenvatting" in plat.lower()
    assert "citaat" in plat.lower() and "pagina" in plat.lower()


def test_de_homepagina_draagt_een_ingang_naar_de_kennisbasis():
    r = _client().get("/")
    assert "/kennisbasis" in r.text
    assert "ennisbasis leefomgeving" in r.text


def test_de_maquette_en_de_kennisbasis_wijzen_naar_elkaar():
    """De plaat van de kennisbasis is dezelfde stapel als die van de maquette; wie de ene leest
    hoort de andere te kunnen vinden."""
    assert "/maquette" in _client().get("/kennisbasis").text


# -- De plaat: de fouten die deze vorm eerder maakte ------------------------------------------------








def test_de_pagina_laadt_geen_enkele_bibliotheek():
    """Geen externe scripts: alles wat deze pagina doet staat in de pagina zelf.

    Deze test eiste eerder óók `preserve-3d` en `perspective`, want toen was de vraag "CSS-3D
    in plaats van WebGL". Die vraag is vervallen met de plaat; de helft die ertoe doet — geen
    afhankelijkheid die stil kan verdwijnen — blijft staan."""
    r = _client().get("/kennisbasis")
    assert "<script src=" not in r.text
    assert "cdn" not in r.text.lower().split("<script")[-1]


def test_de_pagina_typt_het_aantal_bronnen_niet_uit(monkeypatch=None):
    """**De fout die de vijfde bron blootlegde.** De pagina schreef "De vier bronnen" en "Zoek
    in de vier documenten" als vaste tekst. Zodra er een bron bijkwam stond er een getal dat
    niet klopte, op een pagina waarvan het hele punt is dat haar beweringen controleerbaar zijn.

    Het aantal wordt nu afgeleid uit `D.bronnen`, en geen enkel telwoord mag nog naast het
    woord 'bronnen' of 'rapporten' in de HTML staan."""
    import re
    h = _client().get("/kennisbasis").text
    # Commentaar eerst weg: dat legt juist uit waaróm het aantal niet getypt mag worden, en
    # noemt daarbij het slechte voorbeeld. Scannen inclusief commentaar zou de uitleg verbieden.
    zichtbaar = re.sub(r"/\*.*?\*/", " ", h, flags=re.S)
    zichtbaar = re.sub(r"^\s*//.*$", " ", zichtbaar, flags=re.M)
    telwoorden = r"(twee|drie|vier|vijf|zes|zeven|acht|negen|tien)"
    fout = re.findall(rf"{telwoorden}\s+(?:bronnen|rapporten|documenten)", zichtbaar, re.I)
    assert not fout, f"uitgetypte aantallen in de HTML: {set(fout)}"
    assert "telwoord(" in h, "het aantal hoort uit de API te worden afgeleid"


def test_de_api_draagt_elke_bron_die_op_schijf_staat():
    """Een bron die wel is binnengehaald maar niet in de catalogus staat, is onzichtbaar — en
    een bron in de catalogus zonder bestand is een belofte. De gezondheidsregel telt beide."""
    d = _client().get("/api/kennisbasis").json()
    g = d["gezondheid"]
    assert g["documenten"] == len(d["bronnen"])
    assert g["documenten_op_schijf"] == g["documenten"], (
        "er staat een bron in de catalogus waarvan het document ontbreekt")

# --- De werkbank, die de 3D-plaat verving -----------------------------------------------------
#
# De plaat was een graph view: je moest al weten welk van de dertig blokjes je wilde, een kwart
# liep dood, en zeven blokjes openden één kaartje na een 3D-interactie. Hij staat nu op
# `/maquette`, waar hij het onderwerp is in plaats van de deur. Wat ervoor in de plaats kwam
# heeft eigen eigenschappen om te bewaken — anders ruilt de pagina één onbewaakt ontwerp voor
# het volgende.

def test_de_pagina_vraagt_eerst_wie_je_bent():
    """**De ingreep.** De oude plaat had twee ingangen: een blokje of een thema. Geen van beide
    vraagt waar je voor komt. De werkbank begint bij de rol, en elke rol draagt de vraag
    waarmee iemand binnenkomt — dat is concreter dan een functietitel."""
    h = _client().get("/kennisbasis").text
    assert 'id="rollen"' in h and 'role="radiogroup"' in h
    d = _client().get("/api/kennisbasis").json()
    assert len(d["rollen"]) >= 5
    for r in d["rollen"]:
        assert r["vraag"].endswith("?"), r["id"]
        assert r["wie"] and r["naam"]


def test_de_lijst_toont_het_gevolg_en_niet_de_samenvatting():
    """Waarvoor deze verbouwing is gedaan: met een rol gekozen staat in de lijst wat een
    bevinding **voor jou** betekent, niet wat het rapport in het algemeen zegt. Zou de lijst
    terugvallen op `wat`, dan is de rol een filter zonder inhoud."""
    h = _client().get("/kennisbasis").text
    lijst = h.split("function tekenLijst()")[1].split("\n    }")[0]
    assert "gevolgVan(b.id)" in lijst, "de lijst hoort het gevolg te tonen"
    assert "gev" in lijst


def test_een_verwijzing_schuift_een_kaart_aan_in_plaats_van_te_vervangen():
    """Het enige stuk second-brain-interactie dat hier echt iets oplost: een verband openen
    houdt de kaart waar je vandaan kwam zichtbaar. Vervangt hij in plaats van te schuiven, dan
    raak je bij de tweede klik je spoor kwijt — en dan is het alsnog een reeks losse pagina's."""
    h = _client().get("/kennisbasis").text
    assert "function openKaart" in h and "spoor" in h
    open_fn = h.split("function openKaart")[1].split("\n    }")[0]
    assert "spoor.slice(0, vanafIndex + 1)" in open_fn, (
        "een verwijzing hoort achter de huidige kaart te komen, niet ervoor in de plaats")
    assert 'class="panelen"' in h


def test_elke_bevinding_heeft_een_eigen_adres():
    """"Kijk hier eens naar" moet een link kunnen zijn. De oude plaat kon alleen naar een
    blokje verwijzen, niet naar een bevinding."""
    h = _client().get("/kennisbasis").text
    assert 'searchParams.set("bevinding"' in h and 'searchParams.set("rol"' in h
    for vraag in ("?rol=bedrijf", "?bevinding=ar-geenoptelsom",
                  "?rol=toezichthouder&bevinding=ilt-seveso"):
        assert _client().get(f"/kennisbasis{vraag}").status_code == 200


def test_de_pagina_zegt_hoe_ver_een_rol_gevuld_is():
    """**Bewust onvolledig is iets anders dan stilletjes leeg.** Een rolfilter dat veertien van
    de vierenvijftig bevindingen toont, ziet er precies zo uit als een volledig gevulde rol.
    Daarom staat de dekking erbij, en zegt de pagina ook waaróm de rest ontbreekt."""
    h = _client().get("/kennisbasis").text
    assert 'id="dekking"' in h
    assert "nog niet geschreven" in h, (
        "de pagina hoort te zeggen dat de rest ontbreekt, niet alleen een getal te tonen")
    d = _client().get("/api/kennisbasis").json()
    for r in d["rollen"]:
        assert 0 <= r["geduid"] <= r["totaal"]


def test_de_werkbank_bestaat_uit_echte_knoppen():
    """Alles in de werkbank is een `<button>` of een `<input>`, dus van zichzelf met het
    toetsenbord te bereiken. De oude plaat had een eigen toetsafhandeling nodig om draaibaar te
    zijn; die hele categorie fouten vervalt hiermee."""
    h = _client().get("/kennisbasis").text
    werkbank = h.split('id="werkbank"')[1].split("</section>")[0]
    assert werkbank.count("<button") >= 1
    assert 'type="search"' in werkbank
    assert "<div onclick" not in h and "<span onclick" not in h


def test_de_plaat_is_niet_stilletjes_blijven_staan():
    """Het oude ontwerp moet écht weg zijn, niet onzichtbaar meeliften. Dode CSS en dode
    JavaScript zijn de manier waarop een pagina langzaam onbegrijpelijk wordt."""
    h = _client().get("/kennisbasis").text
    for rest in ("tekenPlaat", "stapelOpElkaar", "BLIKKEN", 'class="tegel',
                 'class="stapel"', "data-blik"):
        assert rest not in h, f"restant van de oude plaat: {rest}"
    assert "/maquette" in h, "de stapel hoort wél vindbaar te blijven, op haar eigen pagina"
