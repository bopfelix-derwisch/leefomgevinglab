"""De drie reparaties uit het datakwaliteitsdossier, elk met de fout die zij wegneemt.

Alle drie zijn gevonden doordat vier specialisten versie 1 van
`docs/datakwaliteitsdossier-maas.md` nalazen, en alle drie waren fouten van dít lab — niet van
de bronnen. Deze tests pinnen de bedoeling vast, niet de vorm.
"""
import pytest

from leefomgevinglab.usecases.gebruiksruimte import atlas_register as ar
from leefomgevinglab.usecases.kmg import doelen as dm
from leefomgevinglab.usecases.kmg import stroomgebied


# ---------- 1. de toetsconventie voor niet-aangetroffen stoffen ----------

def _reeks(**kv):
    basis = {"n": 13, "jaargemiddelde": 0.002, "maximum": 0.002, "zomergemiddelde": 0.002,
             "jaargemiddelde_conventie": 0.001, "maximum_conventie": 0.002,
             "zomergemiddelde_conventie": 0.001, "onder_rapportagegrens": 13,
             "rapportagegrens": 0.002, "volledig_onder_rapportagegrens": True,
             "naam": "dichloorvos", "code": "DClvs"}
    return {**basis, **kv}


def test_een_niet_aangetroffen_stof_wordt_op_een_halve_rapportagegrens_getoetst():
    """**De reparatie van de duurste fout in het dossier.**

    Rijkswaterstaat vult in haar eigen toetsresultaten een halve rapportagegrens in bij een
    stof die niet is aangetroffen — in `krw_normen.json` is `getoetst / rapportagegrens` bij
    grondslag jaargemiddelde exact 0,500 in 1026 van de 1513 gevallen. Dit lab gebruikte de ruwe
    `<`-waarde en publiceerde daardoor **31 normoverschrijdingen die de bron zelf als `Voldoet`
    beoordeelt**, waaronder alle vijf bij Stevensweert.
    """
    u = dm.getoetste_waarde(_reeks(), "jaargemiddelde")
    assert u["waarde"] == pytest.approx(0.001), "de halve grens, niet de volle"
    assert u["herkomst"] == "niet aangetroffen"
    assert u["conventie"] == "halve rapportagegrens"
    assert u["ruw"] == pytest.approx(0.002), "wat de ruwe waarde was blijft zichtbaar"


def test_bij_een_maximum_geldt_de_volle_grens_en_niet_de_halve():
    """De conventie verschilt per grondslag, en de bron zegt dat zelf: bij grondslag *maximum*
    is `getoetst / rapportagegrens` exact 1,000 in 843 van de 1156 gevallen. Eén factor voor
    beide grondslagen zou de maximumtoets te mild maken."""
    u = dm.getoetste_waarde(_reeks(), "maximum")
    assert u["waarde"] == pytest.approx(0.002)
    assert u["conventie"] == "volle rapportagegrens"


def test_een_reeks_zonder_censurering_blijft_een_meting():
    """Geen conventie waar niets te converteren valt — en het label zegt dat ook."""
    u = dm.getoetste_waarde(_reeks(onder_rapportagegrens=0,
                                   volledig_onder_rapportagegrens=False), "jaargemiddelde")
    assert u["herkomst"] == "meting"
    assert u["waarde"] == pytest.approx(0.002), "de gemeten waarde, niet de conventiewaarde"
    assert "conventie" not in u


def test_gedeeltelijke_censurering_heet_conventie_en_niet_niet_aangetroffen():
    """Drie uitkomsten en niet twee. "Een deel van de metingen zat onder de grens" is iets
    anders dan "de stof is nooit aangetroffen", en op de pagina leest dat ook anders."""
    u = dm.getoetste_waarde(_reeks(onder_rapportagegrens=4,
                                   volledig_onder_rapportagegrens=False), "jaargemiddelde")
    assert u["herkomst"] == "conventie"
    assert u["niet_aangetroffen"] is False


def test_een_rapportagegrens_boven_de_norm_is_geen_overschrijding_maar_onmeetbaarheid():
    """**Het onderscheid dat 31 vals-positieve signalen wegneemt.**

    Ligt de rapportagegrens zó hoog dat zelfs de halve grens boven de norm uitkomt, dan kan met
    dit meetnet niet worden vastgesteld of de norm gehaald wordt — in geen van beide richtingen.
    Dat als overschrijding melden is wat dit lab deed; het is een eigenschap van het meetnet en
    verdient een eigen uitkomst, zodat `context.is_overschreden` er niet op aanslaat.
    """
    normen = {"beschikbaar": True, "normen": {"NL80_X": [
        {"parameter": "DClvs", "hoedanigheid": "NVT", "eenheid": "ug/l",
         "grondslag": "jaargemiddelde", "norm": 0.0006}]}}
    o = dm.chemisch(normen, "NL80_X", _reeks(hoedanigheid="NVT"))
    assert o["beschikbaar"] is False
    assert o["soort"] == "niet toetsbaar: rapportagegrens boven de norm"
    assert "niet vast te stellen" in o["reden"]

    from leefomgevinglab.usecases.toezicht import context
    assert context.is_overschreden(o) is False, "dit mag geen signaal meer opleveren"


def test_onder_de_norm_blijft_een_gewoon_oordeel():
    """De conventie mag geen oordelen wegnemen die er wél horen: ligt de halve grens onder de
    norm, dan is `Voldoet` het juiste antwoord — precies wat de bron zegt."""
    normen = {"beschikbaar": True, "normen": {"NL80_X": [
        {"parameter": "DClvs", "hoedanigheid": "NVT", "eenheid": "ug/l",
         "grondslag": "jaargemiddelde", "norm": 0.005}]}}
    o = dm.chemisch(normen, "NL80_X", _reeks(hoedanigheid="NVT"))
    assert o["beschikbaar"] is True
    assert o["klasse"] == "voldoet"
    assert o["toets_waarde"]["herkomst"] == "niet aangetroffen", \
        "het oordeel rust op een conventie en dat hoort zichtbaar te blijven"


# ---------- 2. het bindende jaarvolume ----------

def _debiet(waarde, eenheid):
    return {"parameter": "Debiet", "waarde": waarde, "eenheid": eenheid}


def test_het_jaarvolume_is_het_minimum_over_de_perioden_en_niet_de_piek():
    """**Alle debieteisen moeten gelijktijdig gehaald worden**, dus het jaarvolume is het
    minimum van hun jaarequivalenten — dezelfde regel als bij de vrachteisen, één laag lager.

    Dit lab nam het maximum en rekende bij het Ministerie van Defensie (`LB1994/11341`) met
    1825 m³/jaar waar de vergunning 120 m³ toestaat: een factor 15,2. De getallen hieronder
    staan bewust zó dat het oude gedrag een ánder antwoord geeft.
    """
    vs = [_debiet(5.0, "kubieke meter per dag"),      # = 1825 m³/jaar
          _debiet(120.0, "kubieke meter per jaar")]   # = 120 m³/jaar
    jv = ar.jaarvolume_m3(vs)
    assert jv["m3_jaar"] == pytest.approx(120.0)
    assert jv["grondslag"] == "eis per jaar"
    assert jv["kandidaten"]["per dag"] == pytest.approx(1825.0), \
        "wat de andere eis zou hebben opgeleverd blijft zichtbaar"


def test_binnen_een_periode_bindt_juist_de_ruimste_eis():
    """Twee eisen over dezelfde periode zijn alternatieven — ander lozingspunt, andere
    bedrijfssituatie — en dan geldt de ruimste. Alleen tússen perioden geldt het minimum."""
    jv = ar.jaarvolume_m3([_debiet(10.0, "kubieke meter per uur"),
                           _debiet(20.0, "kubieke meter per uur")])
    assert jv["m3_jaar"] == pytest.approx(20.0 * 8760)


def test_zonder_debieteis_is_er_geen_jaarvolume_en_wordt_er_niets_gegokt():
    jv = ar.jaarvolume_m3([{"parameter": "zink", "waarde": 1.0, "eenheid": "milligram per liter"}])
    assert jv["m3_jaar"] is None and jv["grondslag"] is None


def test_de_piekcapaciteit_blijft_apart_bestaan():
    """`_debiet_m3_per_uur()` geeft nog steeds de hóógste eis. Dat is een legitiem getal — het
    is wat de vergunning per uur toestaat — en het hoort op de pagina. Het mag alleen niet meer
    gebruikt worden om een concentratie naar een jaarvracht om te rekenen."""
    vs = [_debiet(5.0, "kubieke meter per dag"), _debiet(120.0, "kubieke meter per jaar")]
    assert ar._debiet_m3_per_uur(vs) == pytest.approx(5.0 / 24)


def test_de_vracht_uit_een_concentratie_gebruikt_het_jaarvolume_en_niet_de_piek():
    """De toets die telt: wat komt er uiteindelijk als vracht uit?"""
    post = {"naam": "Toets", "kenmerk": "K1", "voorschriften": [
        {"parameter": "zink", "waarde": 1.0, "eenheid": "milligram per liter"},
        _debiet(1000.0, "kubieke meter per uur"),     # piek: 8.760.000 m³/jaar
        _debiet(100000.0, "kubieke meter per jaar"),  # bindend: 100.000 m³/jaar
    ]}
    d = ar.naar_register([post])
    p = d["register"][0]
    # 1 mg/l op 100.000 m³ = 100 kg/jaar, niet 8760.
    assert p["vrachten"]["zink"] == pytest.approx(100.0)
    assert p["jaarvolume_m3"] == pytest.approx(100000.0)
    assert p["debiet_m3_per_uur"] == pytest.approx(1000.0), "de piek blijft gerapporteerd"


# ---------- 3. hoofdstroom tegenover getijdenwater ----------

def _register(**per_code):
    return {"beschikbaar": True,
            "waterlichamen": {c: {"watertype": wt} for c, wt in per_code.items()}}


@pytest.mark.parametrize("watertype,verwacht", [
    ("R7", True), ("R16", True), ("M7b", True),
    ("R8", False), ("O2b", False), ("K1", False), ("K0", False),
])
def test_getijden_en_overgangswater_tellen_niet_als_hoofdstroom(watertype, verwacht):
    """Dit lab sluit kustwater al uit omdat het toerekeningsmodel een vracht door een jaarafvoer
    deelt en die grootheid daar niet bestaat. Datzelfde argument geldt voor zoet getijdenwater
    (R8) en overgangswater (O2b), en werd daar niet toegepast — terwijl vier van de negen
    Maas-meetpunten daarop liggen en zij zes van de tien hoogste aandelen dragen."""
    r = _register(NLX=watertype)
    assert stroomgebied.is_hoofdstroom(r, "NLX") is verwacht


def test_een_onbekend_watertype_is_niet_stilzwijgend_hoofdstroom():
    """Drie uitkomsten en niet twee. Niet weten of het model hier geldt, is geen grond om een
    percentage te publiceren — `None` is daarom een eigen antwoord en geen `True`."""
    assert stroomgebied.is_hoofdstroom(_register(NLX="R7"), "NLONBEKEND") is None
    assert stroomgebied.is_hoofdstroom({"beschikbaar": False, "waterlichamen": {}}, "NLX") is None


# ---------- 1b. de conventie wordt werkelijk in de verdichting toegepast ----------

def _s13():
    """`scripts/13` als module laden — hij heeft geen pakketnaam."""
    import importlib.util
    import pathlib
    pad = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "13_fetch_wkp_metingen.py"
    spec = importlib.util.spec_from_file_location("s13", pad)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_de_verdichting_past_de_halve_grens_werkelijk_toe():
    """**Deze test ontbrak en dat bleek pas uit een mutatie.**

    De tests hierboven bouwen hun reeks met de hand en zetten `jaargemiddelde_conventie` er
    zelf in; zij raken `scripts/13` dus nooit. Zet je `CONVENTIE_FACTOR` daar terug op 1,0, dan
    bleven ze alle negentien groen terwijl elke gepubliceerde toets weer op de volle
    rapportagegrens zou rusten — precies de fout die 31 vals-positieve overschrijdingen gaf.
    """
    s13 = _s13()
    assert s13.CONVENTIE_FACTOR["gemiddelde"] == 0.5
    assert s13.CONVENTIE_FACTOR["maximum"] == 1.0

    # Vier metingen van 0,002 waarvan er drie een rapportagegrens zijn.
    v = {"waarden": [0.002, 0.002, 0.002, 0.004],
         "gecensureerd": [True, True, True, False],
         "paren": [("2025-05-01", 0.002), ("2025-06-01", 0.002),
                   ("2025-07-01", 0.002), ("2025-08-01", 0.004)]}
    zomer = [w for _d, w in v["paren"]]
    c = s13._censurering(v, zomer)
    # gemiddelde met de halve grens: (0,001 + 0,001 + 0,001 + 0,004) / 4 = 0,00175
    assert c["jaargemiddelde_conventie"] == pytest.approx(0.00175)
    assert c["maximum_conventie"] == pytest.approx(0.004), "het maximum houdt de volle waarde"
    assert c["rapportagegrens"] == pytest.approx(0.002)
    assert c["volledig_onder_rapportagegrens"] is False
    assert c["mediaan_is_rapportagegrens"] is True, "de twee middelste zijn beide een grens"


def test_een_volledig_gecensureerde_reeks_wordt_als_zodanig_gemarkeerd():
    s13 = _s13()
    v = {"waarden": [0.002, 0.002], "gecensureerd": [True, True],
         "paren": [("2025-05-01", 0.002), ("2025-06-01", 0.002)]}
    c = s13._censurering(v, [0.002, 0.002])
    assert c["volledig_onder_rapportagegrens"] is True
    assert c["jaargemiddelde_conventie"] == pytest.approx(0.001)
