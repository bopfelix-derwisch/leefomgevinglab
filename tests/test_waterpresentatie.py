"""De presentatie: klopt de timing, en kloppen de cijfers nog met de POC eronder?

Het tweede is waar deze testset om begonnen is. Een dia blijft een getal vertellen lang nadat de
onderliggende pagina veranderd is, en dat merk je pas met een publiek erbij. Daarom wordt elk
kerncijfer hier tegen dezelfde voorberekende momentopname gehouden die `/kmg` en `/watermodel`
gebruiken. Ontbreekt dat bestand, dan slaan die tests over in plaats van vals alarm te geven —
op een machine zonder de NVMe-data is er niets te vergelijken.
"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter.api import app
from leefomgevinglab.usecases import water_hub as wh
from leefomgevinglab.usecases import waterpresentatie as wp

MOMENTOPNAME = Path("/mnt/nvme/geluidsmeter/data/external/wkp/kmg_overzicht.json")


@pytest.fixture(scope="module")
def poc():
    if not MOMENTOPNAME.exists():
        pytest.skip(f"momentopname ontbreekt: {MOMENTOPNAME}")
    return json.loads(MOMENTOPNAME.read_text())


def _client(monkeypatch):
    monkeypatch.setattr("leefomgevinglab.geluidsmeter.api._config", {}, raising=False)
    return TestClient(app)


# --- timing -----------------------------------------------------------------------------

def test_de_presentatie_duurt_precies_tien_minuten():
    """Geen schatting maar een afspraak: de dia's lopen vanzelf door."""
    assert wp.duur_s() == wp.DUUR_S == 900


def test_elke_dia_krijgt_een_begintijd_die_op_de_vorige_aansluit():
    t = 0
    for d in wp.dias():
        assert d["start_s"] == t, f"dia {d['nr']} begint niet waar de vorige ophoudt"
        t += d["seconden"]
    assert t == 900


def test_geen_dia_vraagt_een_onhaalbaar_spreektempo():
    """Boven ongeveer 185 woorden per minuut wordt Nederlands voorlezen haasten.

    De ondergrens staat er ook: een dia die veertig seconden blijft staan met dertig woorden
    eronder laat een spreker in stilte wachten, en dat valt bij een demo net zo hard op.
    """
    for d in wp.DIAS:
        wpm = len(d["spreektekst"].split()) / (d["seconden"] / 60)
        assert 110 <= wpm <= 185, f"dia {d['nr']}: {wpm:.0f} woorden per minuut"


# --- vorm -------------------------------------------------------------------------------

def test_elke_dia_draagt_een_bron_en_een_vindplaats():
    """Een bewering zonder vindplaats hoort niet in een demo: na afloop wil iemand doorklikken."""
    for d in wp.DIAS:
        assert d["bron"], f"dia {d['nr']} noemt geen bron"
        assert d["link"].startswith("/"), f"dia {d['nr']} linkt niet naar een labpagina"


def test_elk_beeld_heeft_een_soort_die_de_pagina_kan_tekenen():
    getekend = {"lagen", "balken", "drieluik", "stappen", "chips", "rivier", "tijdlijn"}
    html = (Path(__file__).parent.parent / "src" / "leefomgevinglab" / "static"
            / "waterpresentatie.html").read_text()
    for soort in getekend:
        assert f"{soort}:" in html, f"de pagina kent geen tekenfunctie voor {soort}"
    for d in wp.DIAS:
        assert d["beeld"]["soort"] in getekend, f"dia {d['nr']}: onbekend beeldtype"


def test_de_nummering_loopt_door_en_de_kernpunten_blijven_leesbaar():
    assert [d["nr"] for d in wp.DIAS] == list(range(1, len(wp.DIAS) + 1))
    for d in wp.DIAS:
        assert 1 <= len(d["kern"]) <= 5, f"dia {d['nr']} heeft te veel of te weinig kernpunten"


# --- de cijfers, tegen de POC ------------------------------------------------------------

def test_de_voorschriftentelling_klopt_met_de_momentopname(poc):
    totaal = sum(p["model"]["totaal"] for p in poc["punten"])
    bruikbaar = sum(p["model"]["bruikbaar"] for p in poc["punten"])
    volledig = sum(p["model"]["volledig"] for p in poc["punten"])
    assert wp.CIJFERS["voorschriften_totaal"] == totaal
    assert wp.CIJFERS["voorschriften_bruikbaar"] == bruikbaar
    assert wp.CIJFERS["voorschriften_volledig"] == volledig
    # "Bruikbaar" in de presentatie betekent bruikbaar-of-beter: dat aandeel bewoog niet toen de
    # ontbrekende kolommen erbij kwamen (84,8%), maar verschoof wél van 'bruikbaar' naar
    # 'volledig'. De twee klassen apart optellen zou het percentage laten kelderen zonder dat er
    # iets aan het register veranderde.
    assert wp.CIJFERS["voorschriften_bruikbaar_pct"] == pytest.approx(
        round(100 * (bruikbaar + volledig) / totaal, 1))


def test_nul_volledig_was_onze_eigen_query_en_niet_de_bron(poc):
    """**Hier stond het omgekeerde, en dat was de duurste fout van dit dossier.**

    De oude test eiste `zonder_geldigheid == totaal`: geen enkel voorschrift zou een
    geldigheidsperiode dragen. Dat was waar over onze query (negen van de 33 kolommen) en
    onwaar over de bron. Nu draagt vrijwel elk voorschrift een begindatum, en pint deze test
    dat de presentatie niet terugvalt op de oude bewering."""
    assert wp.CIJFERS["voorschriften_zonder_geldigheid"] == sum(
        p["model"]["zonder_geldigheid"] for p in poc["punten"])
    assert wp.CIJFERS["voorschriften_zonder_geldigheid"] < wp.CIJFERS["voorschriften_totaal"] / 10
    assert wp.CIJFERS["voorschriften_volledig"] > 0, "'nul volledig' is weerlegd, niet hersteld"


def test_het_aandeel_dat_het_register_verklaart_klopt_met_de_momentopname(poc):
    """**Twee maxima, en ze mogen niet verwisseld worden.** `aandeel_max_pct` hoort bij de
    hoofdstroom — vier van de negen punten liggen op getijden- of overgangswater en daar geldt
    het verdunningsmodel niet (bevinding D3 in het datakwaliteitsdossier). `aandeel_gevallen` en
    `aandeel_nul` gaan over het **register** en tellen daarom wél alle punten."""
    alle = [s["aandeel_pct"] for p in poc["punten"] for s in (p.get("stoffen") or [])
            if s.get("aandeel_pct") is not None]
    hoofd = [s["aandeel_pct"] for p in poc["punten"] if p.get("hoofdstroom") is True
             for s in (p.get("stoffen") or []) if s.get("aandeel_pct") is not None]
    assert hoofd, "geen hoofdstroompunten in de momentopname"
    assert wp.CIJFERS["aandeel_gevallen"] == len(alle)
    assert wp.CIJFERS["aandeel_nul"] == sum(1 for a in alle if a == 0)
    assert wp.CIJFERS["aandeel_max_pct"] == pytest.approx(round(max(hoofd), 1))
    assert wp.CIJFERS["aandeel_max_pct_alle"] == pytest.approx(round(max(alle), 1))
    assert wp.CIJFERS["aandeel_max_pct"] < wp.CIJFERS["aandeel_max_pct_alle"], \
        "de getijdenpunten dragen de hoogste aandelen; zijn die twee gelijk, dan is het filter weg"


def test_het_aantal_meetpunten_klopt(poc):
    assert wp.CIJFERS["meetpunten"] == len(poc["punten"])


def test_de_dia_over_het_resultaat_noemt_hetzelfde_maximum_als_de_cijfers():
    """De plaat en de tekst mogen niet uit elkaar lopen: beide komen uit CIJFERS' bron.

    Sinds de getijdenpunten apart staan zijn er twee maxima, en de plaat draagt ze beide: het
    hoogste niet-getijdepunt hoort bij `aandeel_max_pct`, het hoogste van allemaal bij
    `aandeel_max_pct_alle`. De gesproken kern noemt het eerste, want dát is de kernbevinding.
    """
    dia = next(d for d in wp.DIAS if d["beeld"]["soort"] == "rivier")
    punten = dia["beeld"]["punten"]
    hoofd = [p for p in punten if not p.get("getijde")]
    assert hoofd, "de plaat onderscheidt geen hoofdstroompunten meer"
    assert max(p["pct"] for p in hoofd) == pytest.approx(wp.CIJFERS["aandeel_max_pct"])
    assert max(p["pct"] for p in punten) == pytest.approx(wp.CIJFERS["aandeel_max_pct_alle"])
    assert str(wp.CIJFERS["aandeel_max_pct"]).replace(".", ",") in " ".join(dia["kern"])


def test_de_rioolcijfers_zijn_onderling_consistent():
    """Zeven zuiveringsvergunningen met dertig voorschriften over vijf grootheden -- die drie
    getallen staan los van elkaar in de tekst en moeten elkaar niet tegenspreken."""
    c = wp.CIJFERS
    assert c["rwzi_in_register"] < c["register_maas"]
    assert c["rwzi_voorschriften"] >= c["rwzi_in_register"] * 1
    assert c["kvk_gevuld"] == c["register_maas"], "de claim is: gevuld in alle Maas-posten"
    dia = next(d for d in wp.DIAS if d["beeld"]["soort"] == "chips")
    assert len(dia["beeld"]["wel"]) == c["rwzi_grootheden"]


# --- de pagina --------------------------------------------------------------------------

def test_de_pagina_geeft_200_met_de_subnav(monkeypatch):
    r = _client(monkeypatch).get("/waterpresentatie")
    assert r.status_code == 200
    assert 'class="waternav"' in r.text
    assert r.text.count('aria-current="page"') == 1
    assert "__WATERNAV__" not in r.text
    assert "/api/waterpresentatie" in r.text


def test_het_eindpunt_levert_alle_dias_met_hun_duur(monkeypatch):
    d = _client(monkeypatch).get("/api/waterpresentatie").json()
    assert d["duur_s"] == 900
    assert d["aantal"] == len(d["dias"]) == len(wp.DIAS)
    assert d["dias"][0]["start_s"] == 0
    assert all("spreektekst" in x and "beeld" in x for x in d["dias"])


def test_de_presentatie_is_lid_van_het_waterdossier():
    lid = wh.lid("presentatie")
    assert lid["pad"] == "/waterpresentatie"
    assert lid["live"] == [], "een presentatie hoort niet op een trage bron te wachten"


def test_de_toerekening_wordt_ook_hier_als_bovengrens_gepresenteerd():
    """Dezelfde harde regel als op /kmg: dit lab stelt niet vast wie iets veroorzaakt.

    Op de bare term "veroorzaakt" toetsen kan niet: de spreektekst ontkent de bewering juist
    ("wij zeggen niet wie iets veroorzaakt"), en een ontkenning is met een deelstring niet van
    een bewering te onderscheiden. Daarom hetzelfde als op /kmg: de verboden formulering
    "veroorzaakt door", plus de eis dat het voorbehoud zélf wordt uitgesproken.
    """
    tekst = " ".join(d["spreektekst"] for d in wp.DIAS).lower()
    assert "veroorzaakt door" not in tekst
    assert "bovengrens" in tekst
    assert "nooit een vaststelling" in tekst


# --- de afbakening, sinds het stroomgebied de cirkel verving ------------------------------

def test_het_waterlichaamregister_klopt_met_de_presentatie():
    """163 Maas-waterlichamen is een brongegeven en hoort niet te verouderen in een dia."""
    from leefomgevinglab.usecases.kmg import stroomgebied

    r = stroomgebied.laad()
    if not r["beschikbaar"]:
        pytest.skip(r["reden"])
    assert wp.CIJFERS["waterlichamen_maas"] == len(stroomgebied.codes_in_district(r, "Maas"))


def test_wat_dit_lab_plaatst_en_wat_het_laat_liggen_klopt_met_de_code():
    from leefomgevinglab.usecases.kmg import toerekening

    assert wp.CIJFERS["waterlichamen_geplaatst"] == len(toerekening.STROOMVOLGORDE)
    assert wp.CIJFERS["waterlichamen_zonder_positie"] == len(toerekening.ZONDER_POSITIE)


def test_de_dia_over_hoe_verder_zegt_dat_de_cirkel_vervangen_is():
    """Een presentatie die een opgelost probleem als openstaand presenteert, is onwaar."""
    dia = next(d for d in wp.DIAS if d["beeld"]["soort"] == "tijdlijn")
    gedaan = [i for i in dia["beeld"]["items"] if i["jaar"] == "gedaan"]
    assert gedaan and "stroomgebieddistrict" in gedaan[0]["wat"]
    assert "cirkel van 50 km" not in " ".join(dia["kern"]), "dat staat niet meer op de lijst"


def test_de_stroomvolgorde_staat_wel_als_openstaand_punt():
    """Wat de download níét oploste hoort zichtbaar te blijven."""
    tekst = " ".join(" ".join(d["kern"]) + " " + d["spreektekst"] for d in wp.DIAS).lower()
    assert "stroomvolgorde" in tekst
    assert "geen relatie ertussen" in tekst or "geen enkele relatie ertussen" in tekst


# --- het hoofdstuk over de POC zelf --------------------------------------------------------

def _alle_tekst(dias) -> str:
    """Alles wat een kijker op de dia ziet, inclusief de labels in het beeld.

    De eerste versie van deze helper keek alleen naar `kern` en `spreektekst`, en miste daardoor
    wat er in de plaat staat -- terwijl dat net zo goed op het scherm komt.
    """
    uit = []
    for d in dias:
        uit += d["kern"] + [d["spreektekst"], d["titel"]]
        for sleutel in ("stappen", "kolommen", "lagen", "balken", "items", "punten"):
            for x in d["beeld"].get(sleutel) or []:
                uit += [str(v) for v in x.values()]
        uit += (d["beeld"].get("wel") or []) + (d["beeld"].get("niet") or [])
    return " ".join(uit).lower()


def test_de_presentatie_bevat_een_eerlijk_hoofdstuk_over_zichzelf():
    """Een demo die alleen de uitkomsten toont en niet de kwaliteit ervan, misleidt."""
    poc = [d for d in wp.DIAS if d["deel"] == "Over deze POC"]
    assert len(poc) >= 4, "wat dit is, wat het waard is, wat er kan, en wat ervoor nodig is"


def test_het_hoofdstuk_noemt_de_eigen_fouten_bij_naam():
    """Zonder concrete fouten is zelfkritiek een houding in plaats van informatie."""
    tekst = _alle_tekst(d for d in wp.DIAS if d["deel"] == "Over deze POC")
    for fout in ("factor 1000", "kustwater", "zwevende stof"):
        assert fout in tekst, f"de fout '{fout}' wordt niet genoemd"
    assert "geen enkele door een test" in tekst


def test_het_hoofdstuk_benoemt_wat_er_nu_al_kan_en_wat_niet():
    tekst = _alle_tekst(d for d in wp.DIAS if d["deel"] == "Over deze POC")
    assert "acht bronnen" in tekst
    assert "401" in tekst or "geen machine-ingang" in tekst
    assert "bestaat niet" in tekst or "bestaat domweg niet" in tekst


def test_het_hoofdstuk_zegt_wat_er_minimaal_nodig_is():
    dia = next(d for d in wp.DIAS if "minimaal nodig" in d["titel"])
    stappen = [s["naam"] for s in dia["beeld"]["stappen"]]
    assert "Domeinexpert in de lus" in stappen, "dat is de bindende beperking"
    assert len(stappen) >= 4


def test_het_aantal_bronnen_klopt_met_het_dossier():
    """Acht live bronnen is een telling, geen slagzin."""
    from leefomgevinglab.usecases import water_hub as wh

    live = set()
    for lid in wh.LEDEN:
        live |= set(lid["live"])
    assert len(live) >= 8


# --- het eindbeeld in de presentatie -----------------------------------------------------

def test_het_eindbeeld_zit_in_de_presentatie():
    """Het dossier eindigt niet op wat er mist, maar op wat je krijgt als het er is."""
    dias = [d for d in wp.DIAS if d["deel"] == "Het eindbeeld"]
    assert len(dias) == 2
    assert all(d["link"] == "/eindbeeld" for d in dias)


def test_de_eindbeeldcijfers_worden_afgeleid_en_niet_overgetypt():
    """Verandert een aanname in eindbeeld.py, dan verandert de dia mee in plaats van te liegen."""
    from leefomgevinglab.usecases import eindbeeld as eb

    p = eb.product()
    tekst = _alle_tekst(d for d in wp.DIAS if d["deel"] == "Het eindbeeld")
    for getal in (p["ruimte"]["vrij_kg"], p["ruimte"]["onbenut_kg"], p["balans"]["gemeten_kg"]):
        assert f"{getal:,.0f}".replace(",", ".") in tekst, f"{getal} staat niet op een dia"
    assert str(p["ruimte"]["onbenut_maal_vrij"]).replace(".", ",") in tekst


def test_de_eindbeelddias_zeggen_dat_zij_verzonnen_zijn():
    """Twee dia's met kloppende getallen over niet-bestaande bedrijven; dat moet erbij staan."""
    tekst = _alle_tekst(d for d in wp.DIAS if d["deel"] == "Het eindbeeld")
    assert "verzonnen" in tekst or "synthetisch" in tekst
    assert all("/eindbeeld" in d["bron"] for d in wp.DIAS if d["deel"] == "Het eindbeeld")


def test_geen_dia_draagt_een_kapotte_duizendtalnotatie():
    """Drie keer ging dit mis: `.replace(",", ".")` op een hele zin raakt ook de zinskomma.

    Het patroon dat overblijft is een punt tussen twee woorden zonder spatie erna -- "Zandmaas.
    één stof". Een getalscheiding staat altijd tussen cijfers.
    """
    import re

    for d in wp.DIAS:
        for regel in d["kern"] + [d["spreektekst"]]:
            fout = re.search(r"[a-zà-ÿ]\.[a-zà-ÿ]", regel)
            assert not fout, f"dia {d['nr']}: {regel[max(0, fout.start() - 30):fout.end() + 20]}"


def test_er_is_een_samenvatting_voor_datamensen():
    """Eén dia die zegt wat het hele project aantoont, met vier aanbevelingen eronder."""
    dia = next(d for d in wp.DIAS if d["deel"] == "Voor datamensen")
    assert len(dia["beeld"]["stappen"]) == 4
    assert all(s["actief"] for s in dia["beeld"]["stappen"]), \
        "dit zijn aanbevelingen, geen keten waarin er één geldt"
    tekst = _alle_tekst([dia])
    for bewijs in ("57", "84", "804", "69 van 69"):
        assert bewijs in tekst, f"aanbeveling zonder bewijs uit dit project: {bewijs} ontbreekt"


def test_de_samenvatting_noemt_de_kern_van_het_hele_dossier():
    dia = next(d for d in wp.DIAS if d["deel"] == "Voor datamensen")
    tekst = " ".join(dia["kern"]).lower()
    assert "nergens een gebrek aan data" in tekst
    assert "sleutel of een relatie" in tekst
    assert "nieuw stelsel" in tekst
