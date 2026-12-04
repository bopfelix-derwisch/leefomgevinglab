import pytest

from leefomgevinglab.usecases.gebruiksruimte import atlas_register as ar


def _post(kenmerk="K1", **kw):
    return {"kenmerk": kenmerk, "naam": "Testfabriek BV", "plaats": "Maastricht",
            "locatie": None, "url": None, "besluitdatum": "2015-01-01",
            "locatiecode": kw.get("locatiecode"),
            "voorschriften": kw.get("voorschriften", [])}


def _v(parameter, waarde, eenheid):
    return {"parameter": parameter, "waarde": waarde, "eenheid": eenheid,
            "bemonstering": None, "rd": [None, None]}


# ---------- laag 1: de eenheid is al een vracht ----------

def test_vracht_in_kilogram_per_jaar_wordt_overgenomen():
    d = ar.naar_register([_post(voorschriften=[_v("zink", 120.0, "kilogram per jaar")])])
    assert d["register"][0]["vrachten"]["zink"] == pytest.approx(120.0)


def test_ton_per_jaar_wordt_omgerekend():
    d = ar.naar_register([_post(voorschriften=[_v("stikstof totaal", 1.2, "ton per jaar")])])
    assert d["register"][0]["vrachten"]["stikstof totaal"] == pytest.approx(1200.0)


def test_kilogram_per_dag_en_per_week():
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 1.0, "kilogram per dag"),
        _v("AOX", 1.0, "kilogram per week")])])
    v = d["register"][0]["vrachten"]
    assert v["zink"] == pytest.approx(365.0)
    assert v["AOX"] == pytest.approx(52.0)


# ---------- laag 2: concentratie × debiet ----------

def test_concentratie_maal_debiet_geeft_een_vracht():
    """0,3 mg/l bij 25 m3/uur = 0,3 * 25 * 24 * 365 / 1000 = 65,7 kg/jaar."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 25.0, "kubieke meter per uur")])])
    assert d["register"][0]["vrachten"]["zink"] == pytest.approx(65.7, rel=1e-3)


def test_microgram_per_liter_wordt_eerst_milligram():
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 300.0, "microgram per liter"),
        _v("Debiet", 25.0, "kubieke meter per uur")])])
    assert d["register"][0]["vrachten"]["zink"] == pytest.approx(65.7, rel=1e-3)


@pytest.mark.parametrize("eenheid,factor_naar_uur", [
    ("kubieke meter per uur", 1.0),
    ("kubieke meter per dag", 1 / 24),
    ("kubieke met per etmaal", 1 / 24),      # let op: tikfout staat zo in de bron
    ("kubieke meter per seconde", 3600.0),
])
def test_debiet_eenheden_worden_naar_m3_per_uur_gebracht(eenheid, factor_naar_uur):
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 1.0, "milligram per liter"), _v("Debiet", 24.0, eenheid)])])
    verwacht = 24.0 * factor_naar_uur * 24 * 365 / 1000.0
    assert d["register"][0]["vrachten"]["zink"] == pytest.approx(verwacht, rel=1e-3)


# ---------- laag 3: niet af te leiden ----------

def test_concentratie_zonder_debiet_levert_geen_vracht_maar_wel_een_reden():
    d = ar.naar_register([_post(voorschriften=[_v("zink", 0.3, "milligram per liter")])])
    post = d["register"][0]
    assert "zink" not in post["vrachten"]
    assert post["onbepaald"][0]["parameter"] == "zink"
    assert "debiet" in post["onbepaald"][0]["reden"].lower()


def test_onbruikbare_eenheid_bij_een_niet_gevolgde_parameter_telt_als_buiten_crosswalk():
    """Zuurgraad en Warmte zijn geen labparameters van dit lab — een zuurgraad in kg/jaar bestaat
    niet. 'onbepaald' is een bevinding over de vrácht van gevolgde parameters, geen verzamelbak
    voor alles wat toevallig geen vracht heeft; dus dit hoort bij buiten_crosswalk, niet
    onbepaald."""
    d = ar.naar_register([_post(voorschriften=[
        _v("Zuurgraad", 6.5, "dimensieloos"),
        _v("Warmte", 0.5, "megajoule per seconde")])])
    post = d["register"][0]
    assert post["vrachten"] == {}
    assert post["onbepaald"] == []
    assert d["telling"]["buiten_crosswalk"] == 2


def test_gevolgde_parameter_met_onbruikbare_eenheid_landt_in_onbepaald():
    """Komt in de huidige Atlas-data niet voor (alle 133 combinaties van parameter en eenheid
    zijn voor de gevolgde parameters een vracht of een concentratie), maar legt vast wat
    'onbepaald' betekent: een parameter die dit lab wél volgt (zink), met een eenheid die geen
    vracht en geen concentratie is."""
    d = ar.naar_register([_post(voorschriften=[_v("zink", 10.0, "graad Celsius")])])
    post = d["register"][0]
    assert post["vrachten"] == {}
    assert post["onbepaald"][0]["parameter"] == "zink"
    assert "geen vracht" in post["onbepaald"][0]["reden"].lower()
    assert d["telling"]["onbepaald"] == 1


def test_lege_waarde_knalt_niet():
    d = ar.naar_register([_post(voorschriften=[_v("zink", None, "kilogram per jaar")])])
    assert d["register"][0]["vrachten"] == {}


# ---------- crosswalk naar de labparameters ----------

def test_aox_synoniemen_landen_op_de_labparameter():
    for naam in ("som extraheerbare organische halogeenverbindingen",
                 "Extraheerbaar organisch chloor"):
        d = ar.naar_register([_post(voorschriften=[_v(naam, 10.0, "kilogram per jaar")])])
        assert "AOX" in d["register"][0]["vrachten"], naam


def test_parameters_buiten_de_crosswalk_tellen_niet_mee_in_de_som():
    d = ar.naar_register([_post(voorschriften=[_v("barium", 10.0, "kilogram per jaar")])])
    assert d["register"][0]["vrachten"] == {}
    assert d["telling"]["buiten_crosswalk"] >= 1


def test_pfoa_komt_niet_voor_in_de_atlas_en_dat_is_de_bevinding():
    assert "PFOA" not in ar.CROSSWALK.values() or ar.CROSSWALK_BEVINDING
    assert "PFOA" in ar.CROSSWALK_BEVINDING


# ---------- telling ----------

def test_telling_laat_zien_hoeveel_er_niet_af_te_leiden_was():
    d = ar.naar_register([
        _post("K1", voorschriften=[_v("zink", 120.0, "kilogram per jaar")]),
        _post("K2", voorschriften=[_v("zink", 0.3, "milligram per liter")]),
    ])
    assert d["telling"]["vracht_direct"] == 1
    assert d["telling"]["onbepaald"] == 1
    assert d["bron"]["naam"] == "Atlas voor een Schone Maas"


# ---------- controller-ruling 9: locatiecode blijft zichtbaar in het register ----------

def test_twee_naamgenoten_zonder_kenmerk_blijven_onderscheidbaar_via_locatiecode():
    """RWZIB en RWZIL bij Maastricht: zelfde naam, zelfde plaats, geen kenmerk — maar wél
    een verschillende locatiecode, en die moet ná naar_register nog terug te vinden zijn."""
    posten = [
        _post(kenmerk=None, locatiecode="RWZIB"),
        _post(kenmerk=None, locatiecode="RWZIL"),
    ]
    d = ar.naar_register(posten)
    locatiecodes = {p["locatiecode"] for p in d["register"]}
    assert locatiecodes == {"RWZIB", "RWZIL"}


# ---------- fix-ronde 2: meerdere grenswaarden per stof (Sappi-bevinding) ----------

def test_twee_concentraties_voor_dezelfde_stof_geven_het_maximum_niet_de_som():
    """Sappi Maastricht (DLB2007/11507): stikstof totaal met 10 én 15 mg/l, debiet 4000 en
    2000 m3/uur. Optellen gaf 876.000 kg/jaar; het maximum (15 mg/l x het hoogste debiet
    4000 m3/uur) is 525.600."""
    d = ar.naar_register([_post(voorschriften=[
        _v("stikstof totaal", 10.0, "milligram per liter"),
        _v("stikstof totaal", 15.0, "milligram per liter"),
        _v("Debiet", 4000.0, "kubieke meter per uur"),
        _v("Debiet", 2000.0, "kubieke meter per uur")])])
    post = d["register"][0]
    assert post["vrachten"]["stikstof totaal"] == pytest.approx(525_600.0)
    assert post["vrachten"]["stikstof totaal"] < 876_000.0


def test_identieke_voorschriftregels_tellen_als_een():
    """Een letterlijk gedupliceerde rij mag de kandidaat-vrachten niet verdubbelen."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 120.0, "kilogram per jaar"),
        _v("zink", 120.0, "kilogram per jaar")])])
    assert d["register"][0]["vrachten"]["zink"] == pytest.approx(120.0)
    assert d["register"][0]["meerdere_grenswaarden"] == []


def test_gelijktijdige_grenzen_leveren_de_strakste_jaarvracht_op():
    """Een concentratie-eis en een jaarvracht moeten béide gehaald worden, dus de jaarvracht
    die deze vergunning toestaat is de strakste van de twee.

    Een concentratiegrens begrenst een monster; zij wordt pas een jaarvracht onder de aanname
    dat er het hele jaar op het maximale debiet geloosd wordt. Noemt de vergunning een
    jaarvracht, dan spreekt zij die aanname zelf tegen.

    **Dit stond tot 4 december 2026 omgekeerd** — één plat maximum over alles — en dat viel niet
    op zolang de meetset drie stoffen had. Met 105 stoffen kwamen kwik en vanadium bovenaan de
    toerekening: Sitech mag 3,3 kg kwik per jaar en het model rekende met 35,8, omdat 0,7 µg/l
    bij 5834 m³/u dat oplevert.

    De getallen hieronder staan bewust zó dat het oude gedrag een ánder antwoord geeft: 65,7 is
    hoger dan 10, dus een terugkeer naar het maximum laat deze test omvallen.
    """
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 25.0, "kubieke meter per uur"),
        _v("zink", 10.0, "kilogram per jaar")])])
    post = d["register"][0]
    assert post["vrachten"]["zink"] == pytest.approx(10.0)
    # En wat de ruimere eis zou hebben opgeleverd blijft zichtbaar, zodat de keuze na te rekenen is.
    assert post["ruimere_eisen"]["zink"]["concentratie per monster"] == pytest.approx(65.7, rel=1e-3)


def test_een_weekgrens_wordt_niet_tot_een_jaargrens_opgeblazen_als_er_een_jaargrens_staat():
    """45 kg/week is 2340 per jaar — maar niet als dezelfde vergunning 750 kg/jaar noemt.

    Dit is hetzelfde onderscheid een trap lager, en het is geen bedacht geval: Sitech
    (2019-Z4532) draagt voor vanadium precies deze twee eisen naast elkaar.
    """
    # Vanadium zit niet in de illustratieve basis-crosswalk van `/gebruiksruimte`; voor het
    # échte Maasregister geeft `kmg/service.beeld()` een brede, afgeleide tabel mee. Hier wordt
    # die parameter gebruikt zoals hij bedoeld is.
    d = ar.naar_register([_post(voorschriften=[
        _v("vanadium", 45.0, "kilogram per week"),
        _v("vanadium", 750.0, "kilogram per jaar")])],
        crosswalk={"vanadium": "vanadium"})
    post = d["register"][0]
    assert post["vrachten"]["vanadium"] == pytest.approx(750.0)
    assert post["ruimere_eisen"]["vanadium"]["vracht per week"] == pytest.approx(2340.0)


def test_alternatieven_binnen_dezelfde_soort_eis_houden_het_maximum():
    """Twee jaarvrachten voor dezelfde stof zijn geen gelijktijdige grenzen maar alternatieven —
    andere bedrijfssituatie, ander lozingspunt — en dan is de ruimste bindend. Dat is de oude
    regel en die blijft staan; alleen het samenvoegen over soorten heen is veranderd."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 10.0, "kilogram per jaar"),
        _v("zink", 20.0, "kilogram per jaar")])])
    post = d["register"][0]
    assert post["vrachten"]["zink"] == pytest.approx(20.0)
    assert post["meerdere_grenswaarden"] == ["zink"]
    assert post["ruimere_eisen"] == {}


def test_zonder_tweede_soort_eis_blijft_de_concentratie_de_bron_van_de_vracht():
    """De minimumregel geldt alleen waar er iets te kiezen valt; anders verdwijnt de vracht."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 25.0, "kubieke meter per uur")])])
    post = d["register"][0]
    assert post["vrachten"]["zink"] == pytest.approx(65.7, rel=1e-3)
    assert post["ruimere_eisen"] == {}


def test_hoogste_debiet_wordt_gebruikt_niet_het_eerst_genoemde():
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 1.0, "milligram per liter"),
        _v("Debiet", 10.0, "kubieke meter per uur"),
        _v("Debiet", 40.0, "kubieke meter per uur")])])
    assert d["register"][0]["debiet_m3_per_uur"] == pytest.approx(40.0)


def test_telling_meerdere_grenswaarden_klopt():
    d = ar.naar_register([
        _post("K1", voorschriften=[
            _v("stikstof totaal", 10.0, "milligram per liter"),
            _v("stikstof totaal", 15.0, "milligram per liter"),
            _v("Debiet", 4000.0, "kubieke meter per uur")]),
        _post("K2", voorschriften=[_v("zink", 120.0, "kilogram per jaar")]),
    ])
    assert d["telling"]["meerdere_grenswaarden"] == 1
    assert d["register"][0]["meerdere_grenswaarden"] == ["stikstof totaal"]
    assert d["register"][1]["meerdere_grenswaarden"] == []


# ---------- fix-ronde 3: onherkende debiet-eenheid is geen ontbrekend debiet ----------

def test_debiet_met_onherkende_eenheid_krijgt_een_eigen_reden_geen_ontbrekend_debiet():
    """RWS-2016/22336 in de echte Atlas draagt 'Debiet 2700 kubieke meter per schoonmaakactie'.
    Er ís een debiet-voorschrift; het is alleen niet om te rekenen. Dat is iets anders dan
    'geen debiet-voorschrift', en moet ook zo gemeld worden."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 2700.0, "kubieke meter per schoonmaakactie")])])
    post = d["register"][0]
    assert "zink" not in post["vrachten"]
    reden = post["onbepaald"][0]["reden"]
    assert "kubieke meter per schoonmaakactie" in reden
    assert "niet-herkende eenheid" in reden
    assert "zonder debiet-voorschrift" not in reden


# ---------- fix-ronde 4: een lege debiet-eenheid mag de opbouw niet laten klappen ----------

def test_onherkende_debieteenheid_naast_een_lege_eenheid_knalt_niet():
    """Eén Debiet-rij met een echte (onherkende) eenheid en één met eenheid None: sorted() op
    een gemengde None/str-verzameling gaf voorheen een TypeError. De reden moet de wél gevulde
    eenheid noemen en geen exception geven."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 2700.0, "kubieke meter per schoonmaakactie"),
        _v("Debiet", 10.0, None)])])
    post = d["register"][0]
    assert "zink" not in post["vrachten"]
    reden = post["onbepaald"][0]["reden"]
    assert "kubieke meter per schoonmaakactie" in reden
    assert "niet-herkende eenheid" in reden


def test_alleen_lege_debieteenheden_geeft_geen_lege_quote():
    """Zijn álle onherkende Debiet-eenheden leeg, dan valt de reden terug op de algemene tekst
    in plaats van een lege quote ('') te tonen."""
    d = ar.naar_register([_post(voorschriften=[
        _v("zink", 0.3, "milligram per liter"),
        _v("Debiet", 10.0, None),
        _v("Debiet", 20.0, "")])])
    post = d["register"][0]
    reden = post["onbepaald"][0]["reden"]
    assert "''" not in reden
    assert "zonder debiet-voorschrift" in reden
