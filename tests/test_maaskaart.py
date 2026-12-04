"""De kaart: klopt de geometrie, en blijft zichtbaar waaróp elke koppeling rust?

Het tweede is waarom deze pagina bestaat. Vier lagen op één kaart ziet er overtuigender uit dan
de werkelijkheid is; wat haar eerlijk houdt is dat elke stip meedraagt hoe zij aan haar plek en
haar identiteit komt.
"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import maaskaart as mk
from leefomgevinglab.usecases import water_hub as wh
from leefomgevinglab.usecases.kmg import toerekening

D = Path("/mnt/nvme/geluidsmeter/data/external/wkp")
# Grenzen van het RD-stelsel binnen Nederland; een coördinaat erbuiten is geen RD maar iets anders.
RD = (0, 280_000, 300_000, 630_000)


@pytest.fixture(scope="module")
def kaart():
    k = mk.laad_kaart()
    if not k.get("beschikbaar"):
        pytest.skip(k["reden"])
    return k


@pytest.fixture(scope="module")
def b(kaart):
    return mk.beeld(overzicht_pad=str(D / "kmg_overzicht.json"),
                    metingen_pad=str(D / "metingen_2025.json"))


def _client(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    return TestClient(app)


# --- de geometrie --------------------------------------------------------------------------

def test_de_kaart_ligt_in_rd_en_niet_in_graden(kaart):
    x0, y0, x1, y1 = kaart["bbox"]
    assert RD[0] <= x0 < x1 <= RD[1]
    assert RD[2] <= y0 < y1 <= RD[3]


def test_kust_en_territoriaal_water_staan_niet_op_de_kaart(kaart):
    """Met het territoriale water erbij wordt de rivier zelf een streepje: dat blok is
    tientallen kilometers breed en rekt het kader tot de kaart onleesbaar is."""
    categorieen = {str(w.get("categorie")) for w in kaart["vlakken"] + kaart["lijnen"]}
    assert not (categorieen & {"3", "5"})


def test_de_kaart_is_klein_genoeg_voor_een_browser():
    p = D / "maaskaart.json"
    if not p.exists():
        pytest.skip("kaartbestand ontbreekt")
    assert p.stat().st_size < 400_000, "de volle geometrie is ruim 10 MB; dit hoort vereenvoudigd"


def test_elke_vorm_draagt_haar_code_en_naam(kaart):
    for w in kaart["vlakken"] + kaart["lijnen"]:
        assert w["code"] and w["naam"]
        assert w["geometrie"]["type"] in (
            "Polygon", "MultiPolygon", "LineString", "MultiLineString")


# --- de stroomrichting ---------------------------------------------------------------------

def test_bovenstrooms_bevat_het_waterlichaam_zelf():
    """Een lozing op hetzelfde waterlichaam telt mee; dat is dezelfde grofmazigheid als in
    het toerekeningsmodel, en de kaart hoort hem niet stilletjes anders te doen."""
    assert "NL91ZM" in mk.bovenstrooms_van("NL91ZM")


def test_bovenstrooms_volgt_exact_het_toerekeningsmodel():
    for code, _naam in toerekening.STROOMVOLGORDE:
        verwacht = [c for c, _n in toerekening.STROOMVOLGORDE
                    if toerekening.is_bovenstrooms(c, code)]
        assert mk.bovenstrooms_van(code) == verwacht


def test_het_bovenste_waterlichaam_heeft_alleen_zichzelf():
    assert mk.bovenstrooms_van("NL91BOM") == ["NL91BOM"]


# --- de lagen en hun grondslag ----------------------------------------------------------------

def test_elke_stip_zegt_waarop_haar_koppeling_rust(b):
    for rij in b["meetpunten"] + b["vergunningen"] + b["zuiveringen"]:
        assert rij["grondslag"] in mk.GRONDSLAG, rij


def test_alleen_de_meetpunten_hangen_op_een_code(b):
    """Dat is de bevinding van dit hele dossier, hier als eigenschap van de kaart."""
    assert all(m["grondslag"] == "code" for m in b["meetpunten"])
    assert all(v["grondslag"] != "code" for v in b["vergunningen"] + b["zuiveringen"])


def test_zuiveringen_staan_apart_van_de_vergunningen(b):
    """Achter zo'n punt zit een hele lozingsroute die nergens geregistreerd staat."""
    assert b["zuiveringen"], "het Maasregister bevat rioolwaterzuiveringen"
    namen = " ".join(z["naam"] or "" for z in b["zuiveringen"]).upper()
    assert "WATERSCHAP" in namen
    assert not any("WATERSCHAPSBEDRIJF" in (v["naam"] or "").upper() for v in b["vergunningen"])


def test_de_meetpunten_dragen_een_coordinaat_en_hun_uitkomst(b):
    assert b["meetpunten"]
    for m in b["meetpunten"]:
        assert m["rd"] and RD[0] <= m["rd"][0] <= RD[1]
        assert m["waterlichaam"]
        assert isinstance(m["stoffen"], list)


def test_elke_vergunning_ligt_binnen_rd_of_heeft_geen_plek(b):
    for v in b["vergunningen"] + b["zuiveringen"]:
        if v["rd"] is None:
            assert v["grondslag"] == "geen"
        else:
            assert RD[0] <= v["rd"][0] <= RD[1] and RD[2] <= v["rd"][1] <= RD[3]


# --- wat de kaart over zichzelf zegt ------------------------------------------------------------

def test_het_voorbehoud_komt_uit_de_data_en_niet_uit_een_vaste_zin(b, kaart):
    v = b["voorbehoud"]
    assert str(kaart["telling"]["in_district"]) in v["geometrie"]
    assert str(kaart["telling"]["vlakken"] + kaart["telling"]["lijnen"]) in v["geometrie"]
    assert str(int(kaart["tolerantie_m"])) in v["vereenvoudigd"]


def test_de_kaart_zegt_dat_de_stroomvolgorde_een_labkeuze_is(b):
    assert "keuze van dit lab" in b["voorbehoud"]["stroomvolgorde"]


def test_het_dossier_verantwoordt_deze_pagina():
    lid = wh.lid("kaartvier")
    assert lid["pad"] == "/maaskaart"
    assert any("stroomvolgorde" in s for s in lid["synthetisch"])


# --- de pagina ---------------------------------------------------------------------------------

def test_de_pagina_geeft_200_met_de_subnav(monkeypatch):
    r = _client(monkeypatch).get("/maaskaart")
    assert r.status_code == 200
    assert 'class="waternav"' in r.text
    assert r.text.count('aria-current="page"') == 1
    assert "__WATERNAV__" not in r.text
    assert "/api/maaskaart" in r.text


def test_de_pagina_gebruikt_geen_achtergrondkaart(monkeypatch):
    """Alleen tekenen wat uit een benoemde bron komt: geen tegellaag, geen externe kaartscripts."""
    h = _client(monkeypatch).get("/maaskaart").text.lower()
    for vreemd in ("maplibre", "leaflet", "openstreetmap", "tile", "basemap"):
        assert vreemd not in h, f"onverwachte kaartafhankelijkheid: {vreemd}"


def test_een_ontbrekend_kaartbestand_zegt_hoe_je_het_bouwt():
    d = mk.beeld(kaart_pad="/bestaat/niet/maaskaart.json")
    assert d["beschikbaar"] is False and "scripts/20" in d["reden"]


# --- doel tegenover norm, en wat er nog kan -----------------------------------------------

def test_een_doel_en_een_norm_zijn_twee_verschillende_meetlatten(b):
    """De meest gestelde vraag bij dit dossier. Een waterlichaam heeft wél doelen, maar de norm
    voor zink is daar geen van: die is landelijk en geldt voor alle oppervlaktewater."""
    soorten = {s["doel_soort"] for m in b["meetpunten"] for s in m["stoffen"]}
    assert "doel per waterlichaam" in soorten
    assert "chemische norm" in soorten


def test_elke_meetlat_legt_uit_waar_zij_vandaan_komt(b):
    for sleutel, m in b["meetlatten"].items():
        assert m["kop"] and m["wat"] and m["let_op"] and m["waar"]
        assert sleutel in {s["doel_soort"] for mp in b["meetpunten"] for s in mp["stoffen"]}


def test_het_krw_doel_zegt_dat_het_geen_grenswaarde_is(b):
    """Anders leest een klassengrens als iets waarop gehandhaafd kan worden."""
    assert "géén grenswaarde" in b["meetlatten"]["doel per waterlichaam"]["let_op"]


def test_de_norm_zegt_dat_hij_per_punt_gecorrigeerd_is(b):
    t = b["meetlatten"]["chemische norm"]["let_op"]
    assert "biobeschikbaarheid" in t and "opgeloste" in t


def test_stikstof_toetst_tegen_een_doel_en_zink_tegen_een_norm(b):
    """Concreet, want zonder voorbeeld blijft het onderscheid abstract."""
    rijen = {(s["code"], s["doel_soort"]) for m in b["meetpunten"] for s in m["stoffen"]}
    assert ("Ntot", "doel per waterlichaam") in rijen
    assert ("Zn", "chemische norm") in rijen


def test_wat_kan_er_nog_staat_er_als_vracht_en_niet_als_concentratie(b):
    """Een afstand in µg/l zegt een beheerder niets; kilo's per jaar wel."""
    met = [s for m in b["meetpunten"] for s in m["stoffen"] if s["ruimte"] is not None]
    assert met
    for s in met:
        assert s["ruimte_kg_jaar"] is not None
        assert (s["ruimte"] > 0) == (s["ruimte_kg_jaar"] > 0), "teken moet meelopen"


def test_een_negatieve_ruimte_blijft_negatief(b):
    """Stikstof zit boven het doel; dat is geen hoeveelheid die erbij kan maar een tekort."""
    vol = [s for m in b["meetpunten"] for s in m["stoffen"]
           if s["ruimte"] is not None and s["ruimte"] < 0]
    assert vol, "op de Maas zit stikstof boven het doel"
    assert all(s["ruimte_kg_jaar"] < 0 for s in vol)


def test_een_onbekende_eenheid_levert_geen_vracht_op():
    """Liever niets dan mg/l aannemen: dat is bij zink een factor duizend."""
    assert mk._kg_jaar(1.0, "ppm", "NL91ZM") is None
    assert mk._kg_jaar(None, "mg/l", "NL91ZM") is None
    assert mk._kg_jaar(1.0, "mg/l", "NL91ZM") > 0


def test_de_omrekening_scheelt_een_factor_duizend_tussen_de_eenheden():
    mg = mk._kg_jaar(1.0, "mg/l", "NL91ZM")
    ug = mk._kg_jaar(1.0, "ug/l", "NL91ZM")
    assert mg == pytest.approx(ug * 1000, rel=0.001)


def test_de_pagina_legt_het_verschil_uit(monkeypatch):
    h = _client(monkeypatch).get("/maaskaart").text
    assert "Doel of norm?" in h
    assert "Wat kan er nog" in h or "wat er nog bij kan" in h


# --- de vier antwoorden per stof ---------------------------------------------------------
#
# De kaart beantwoordt per stof vier vragen: wat is de norm, wat dekken de vergunningen, wat is
# gemeten, en telt het op in het stroomgebied. Die vier stonden eerder als één blok met een
# percentage voorop, en drie van de vier getallen vielen onderweg uit het model. Een percentage
# zonder de getallen eronder is niet na te rekenen.

def test_elke_gemeten_stof_draagt_de_vier_antwoorden(b):
    gemeten = [s for m in b["meetpunten"] for s in m["stoffen"] if s["gemeten"] is not None]
    assert gemeten
    for s in gemeten:
        for veld in ("doel_waarde", "doel_soort",      # wat is de norm
                     "vergund", "posten", "toerekenbaar",   # wat dekken de vergunningen
                     "gemeten", "eenheid", "getoetste_waarde",  # wat is gemeten
                     "aandeel_pct", "onverklaard", "ruimte"):   # telt het op
            assert veld in s, (s["code"], veld)


def test_de_vergunde_vracht_staat_er_als_getal_en_niet_alleen_als_percentage(b):
    """**De reden dat dit veld is toegevoegd.** Het paneel toonde "0,1% verklaard" zonder de
    twee getallen waaruit dat percentage volgt. Dan kan een lezer het niet narekenen, en wordt
    een afgeleide de bewering."""
    met = [s for m in b["meetpunten"] for s in m["stoffen"]
           if s["aandeel_pct"] is not None]
    assert met
    for s in met:
        assert s["vergund"] is not None, s["code"]


def test_onverklaard_is_gemeten_min_vergund(b):
    """De boodschap van dit dossier staat hier als getal in plaats van als complement van een
    percentage: wat blijft er over als je alles wat vergund is ervan aftrekt?"""
    rijen = [s for m in b["meetpunten"] for s in m["stoffen"]
             if s["gemeten"] is not None and s["vergund"] is not None]
    assert rijen
    for s in rijen:
        assert s["onverklaard"] == pytest.approx(s["gemeten"] - s["vergund"], abs=1e-6)


def test_de_getoetste_waarde_mag_afwijken_van_de_gemeten_waarde(b):
    """**Zonder dit veld lijkt het oordeel over een ander getal te gaan dan het doet.** Een doel
    op het zomergemiddelde wordt niet tegen de losse meting gelegd maar tegen dat gemiddelde;
    bij stikstof op Eijsden is dat 3,03 tegen een meting van 3,3."""
    anders = [s for m in b["meetpunten"] for s in m["stoffen"]
              if s["getoetste_waarde"] is not None and s["gemeten"] is not None
              and abs(s["getoetste_waarde"] - s["gemeten"]) > 1e-9]
    assert anders, "als niets afwijkt is dit veld overbodig — controleer de momentopname"


def test_er_zijn_twee_soorten_nul_en_die_mogen_niet_samenvallen(b):
    """Een meting van de opgeloste fractie is niet met een vergunning te vergelijken (die
    begrenst de totale vracht); dat is iets anders dan een stof die in geen enkele vergunning
    voorkomt. Het eerste is een eigenschap van de grootheid, het tweede een bevinding over het
    register — en ze lopen allebei uit op nul."""
    rijen = [s for m in b["meetpunten"] for s in m["stoffen"]]
    niet_vergelijkbaar = [s for s in rijen if s["toerekenbaar"] is False]
    leeg_register = [s for s in rijen if s["toerekenbaar"] and not s["posten"]]
    assert niet_vergelijkbaar and leeg_register
    for s in niet_vergelijkbaar:
        assert s["reden"], "niet-vergelijkbaar hoort te zeggen waarom"
    for s in leeg_register:
        assert not s["reden"], "hier is niets mis met de grootheid; er is alleen geen vergunning"


def test_de_vracht_per_jaar_staat_bij_elke_concentratie_die_er_een_heeft(b):
    """Een beheerder rekent in kilo's per jaar. Elke concentratie die naar een vracht om te
    rekenen is, draagt die vracht; een onbekende eenheid levert `None` in plaats van een gok."""
    for m in b["meetpunten"]:
        for s in m["stoffen"]:
            for waarde, vracht in (("vergund", "vergund_kg_jaar"),
                                    ("onverklaard", "onverklaard_kg_jaar"),
                                    ("ruimte", "ruimte_kg_jaar")):
                if s[waarde] is None or s["eenheid"] not in mk._PER_KG:
                    continue
                assert s[vracht] is not None, (s["code"], vracht)
                assert (s[waarde] > 0) == (s[vracht] > 0) or s[waarde] == 0


# --- hoe het paneel die vier vragen toont -------------------------------------------------

def test_het_paneel_stelt_de_vier_vragen_elk_in_een_eigen_veld(monkeypatch):
    h = _client(monkeypatch).get("/maaskaart").text
    for vraag in ("Wat is de norm?", "Wat dekken de vergunningen?", "Wat is gemeten?",
                  "Telt het op in het stroomgebied?"):
        assert vraag in h, vraag
    for klasse in ("veld norm", "veld vergund", "veld gemeten", "veld optelling"):
        assert klasse in h, klasse


def test_de_vier_lagen_hebben_vier_verschillende_kleuren(monkeypatch):
    """**De legenda gaf twee lagen dezelfde kleur.** 'Kan — waterlichamen' en 'Gebeurt —
    meetpunten' stonden allebei op `--gebeurt`, en `--kan` werd nergens gebruikt. Op een kaart
    die haar hele betoog op vier lagen bouwt, is dat geen smaakkwestie: twee lagen die er
    hetzelfde uitzien zijn één laag."""
    import re
    h = _client(monkeypatch).get("/maaskaart").text
    blok = h.split("const LAGEN = [")[1].split("];")[0]
    kleuren = re.findall(r"kleur:\s*\"var\((--[a-z]+)\)\"", blok)
    assert len(kleuren) == 4, kleuren
    assert len(set(kleuren)) == 4, f"twee lagen delen een kleur: {kleuren}"


def test_de_velden_dragen_de_kleur_van_hun_laag(monkeypatch):
    """Het veld over de norm hoort de kleur van de 'kan'-laag te hebben, dat over de
    vergunningen die van 'mag', en dat over de meting die van 'gebeurt'. Anders zegt de kleur
    niets en is zij versiering."""
    h = _client(monkeypatch).get("/maaskaart").text
    for klasse, token in ((".veld.norm", "--kan"), (".veld.vergund", "--mag"),
                          (".veld.gemeten", "--gebeurt")):
        regel = h.split(klasse)[1].split("}")[0]
        assert token in regel, (klasse, token)


def test_de_balk_toont_de_verhouding_tussen_twee_lagen(monkeypatch):
    """De balk is geel (de vergunde vracht) in een blauwe baan (de meting). Dat maakt zichtbaar
    dat het getal een verhouding tussen twee lagen is en geen losse score."""
    h = _client(monkeypatch).get("/maaskaart").text
    baan = h.split(".spoor {")[1].split("}")[0]
    vulling = h.split(".spoor i {")[1].split("}")[0]
    assert "--gebeurt" in baan and "--mag" in vulling


# -- Het laagvenster: van aan/uit-knopje naar een laag die je kunt openen ----------------------

def test_elke_laag_draagt_een_eigen_vraag_en_duiding(monkeypatch):
    """Wie één laag openklapt moet zonder de rest te lezen weten wat hij ziet. Een laag zonder
    vraag levert een leeg venster op, en dat is erger dan geen venster."""
    h = _client(monkeypatch).get("/maaskaart").text
    blok = h.split("const LAGEN = [")[1].split("];")[0]
    assert blok.count("vraag:") == 4, "elke laag hoort een eigen vraag te hebben"
    assert blok.count("duiding:") == 4
    assert blok.count("?") >= 4, "een vraag eindigt op een vraagteken"


def test_alle_vier_de_lagen_doven_als_een_andere_in_focus_staat(monkeypatch):
    """De focus is alleen iets waard als álle andere lagen dimmen -- blijft er één op volle
    sterkte, dan lijkt die bij de geopende laag te horen."""
    h = _client(monkeypatch).get("/maaskaart").text
    for laag in ("regels", "vergunningen", "meetpunten", "zuiveringen"):
        assert f'buitenFocus("{laag}")' in h, laag
    assert "svg .wl.gedoofd" in h, "ook de vlakken en lijnen moeten kunnen doven"


def test_laag_meetpunt_en_stof_reizen_alle_drie_mee_in_de_url(monkeypatch):
    """Zelfde reden als `?vestiging=` op /toezicht: wie zijn scherm deelt, deelt dan ook
    werkelijk wat hij ziet -- en in een demo kun je rechtstreeks doorlinken.

    Sinds de meetset van drie naar 105 stoffen ging is dat geen gemak meer maar noodzaak: het
    paneel heeft een stofkiezer met drie groepen, en "kijk eens bij Brakel naar kwik" is dan
    niet meer in woorden door te geven.

    Deze test pint de **drie parameters**, niet de letterlijke regel waarin ze gelezen worden.
    Dat deed hij eerder wel (`new URLSearchParams(location.search).get("laag")`) en viel dus om
    op een herschrijving die niets aan het gedrag veranderde -- een test die de vorm bewaakt in
    plaats van de bedoeling.
    """
    h = _client(monkeypatch).get("/maaskaart").text
    assert "history.replaceState" in h
    for param in ("laag", "meetpunt"):
        assert f'searchParams.set("{param}"' in h, f"?{param}= wordt niet weggeschreven"
        assert f'searchParams.delete("{param}"' in h, f"?{param}= wordt nooit opgeruimd"
    for param in ("laag", "meetpunt", "stof"):
        assert f'q.get("{param}")' in h or f'.get("{param}")' in h, \
            f"?{param}= wordt bij het laden niet gelezen"


def test_het_oogje_opent_het_venster_niet(monkeypatch):
    """Twee handelingen op één knop: klikken opent de laag, het oogje zet haar alleen aan of
    uit. Zonder `stopPropagation` opent het oogje óók het venster van een laag die je net
    onzichtbaar maakte."""
    h = _client(monkeypatch).get("/maaskaart").text
    oogblok = h.split('querySelectorAll("[data-oog]")')[1].split('querySelectorAll("[data-laag]")')[0]
    assert "stopPropagation" in oogblok


def test_een_tekenfout_wordt_niet_als_een_onbereikbaar_eindpunt_gemeld(monkeypatch):
    """**Dit ging bij het bouwen mis.** Een `ReferenceError` in `tekenKaart` werd door de
    `.catch` op dezelfde keten gevangen en als "het eindpunt antwoordde niet" getoond -- een
    half uur zoeken in de verkeerde richting. De twee zijn nu uit elkaar gehouden."""
    h = _client(monkeypatch).get("/maaskaart").text
    catch = h.split(".catch(")[-1]
    assert "De kaart kon niet worden getekend" in catch
    assert "antwoordde niet" in catch, "het echte netwerkgeval moet ook nog genoemd worden"
