"""De regel die bepaalt welke stoffen dit lab in de vier lagen volgt.

Tot 4 december 2026 stond die keuze als `LABSTOFFEN = {"Ntot", "Zn", "PFOA"}` in `scripts/13`,
en zij las jarenlang als een eigenschap van de bron. Deze tests bewaken de regel die haar
vervangt — en vooral de twee plekken waar zij stil te ruim of te krap kan worden.
"""
import pytest

from leefomgevinglab.usecases.kmg import stoffenkeuze as sk

#: Dezelfde map als `tests/test_toezicht_live.py`. Brondata staat op NVMe, nooit in de repo.
_WKP = "/mnt/nvme/geluidsmeter/data/external/wkp"
PADEN = {"aquo": f"{_WKP}/aquo_parameters.json",
         "normen": f"{_WKP}/krw_normen.json",
         "doelen": f"{_WKP}/krw_doelen_2025.json",
         "metingen": f"{_WKP}/metingen_2025.json"}


# ---------- de bouwstenen voor een nagemaakte referentie ----------

def _aquo(**codes):
    """Een Aquo-domeintabel met deze codes. De waarde is de namenlijst, canoniek eerst."""
    return {"beschikbaar": True, "parameters": dict(codes)}


def _normen(*rijen):
    return {"beschikbaar": True, "normen": {"NL80_X": list(rijen)}}


def _norm(code, hoed="nf", eenheid="ug/l", grondslag="jaargemiddelde", norm=1.0):
    return {"parameter": code, "hoedanigheid": hoed, "eenheid": eenheid,
            "grondslag": grondslag, "norm": norm}


def _doelen(**per_code):
    return {"beschikbaar": True,
            "waterlichamen": {"NL91BOM": {"doelen": {
                code: {"code": code, "naam": code, "eenheid": eenheid,
                       "grondslag": "zomergemiddelde", "goed_tot": 1.0}
                for code, eenheid in per_code.items()}}}}


def _metingen(*reeksen):
    """reeksen: (puntcode, stofcode, hoedanigheid, eenheid)."""
    punten = {}
    for punt, code, hoed, eenheid in reeksen:
        punten.setdefault(punt, {"code": punt, "stoffen": []})["stoffen"].append(
            {"code": code, "hoedanigheid": hoed, "eenheid": eenheid})
    return {"beschikbaar": True, "punten": list(punten.values())}


# ---------- criterium 1: een geldige Aquo-code ----------

def test_een_code_die_de_domeintabel_niet_kent_valt_af_met_reden():
    """`laad_parameters()` neemt vervallen codes niet op, dus een code die hier niet voorkomt is
    ingetrokken of onbekend. Dat sluit `Zwevende stof` uit — met 83 voorschriften de meest
    voorkomende parameter in het hele Maasregister, en toch geen sleutel."""
    k = sk.bepaal(_aquo(Zn=["zink"]), _normen(_norm("Zn"), _norm("ZS")), _doelen())
    assert k["codes"] == ["Zn"]
    afgewezen = {a["code"]: a for a in k["afgewezen"]}
    assert afgewezen["ZS"]["criterium"] == 1
    assert "ingetrokken" in afgewezen["ZS"]["reden"]


# ---------- criterium 2: een omrekenbare eenheid ----------

def test_een_toets_zonder_eenheid_is_een_maatlat_en_geen_stof():
    """**Deze eis is positief en dat is het punt.** Een eerste versie wees alleen eenheden af
    die niet in de tabel stonden, en liet daarmee elke biologische maatlat door: Fytoplankton-,
    Macrofauna- en Vis-kwaliteit, Doorzicht en Zuurgraad hebben in de bron geen eenheid. Een
    vracht doorzicht bestaat niet.

    Zet de voorwaarde terug naar `if eenheden and not (...)` en deze test valt om.
    """
    k = sk.bepaal(_aquo(Zn=["zink"], VIS=["Vis-kwaliteit"]),
                  _normen(_norm("Zn")), _doelen(VIS=""))
    assert k["codes"] == ["Zn"]
    vis = next(a for a in k["afgewezen"] if a["code"] == "VIS")
    assert vis["criterium"] == 2
    assert "maatlat" in vis["reden"]


def test_een_eenheid_die_geen_concentratie_is_valt_af():
    """Zuurstof in procenten en temperatuur in graden: toestanden, geen hoeveelheden stof.
    Somparameters in ug/kg zijn biota-metingen en gaan niet naar een vracht in water."""
    k = sk.bepaal(_aquo(Zn=["zink"], O2=["zuurstof"], T=["Temperatuur"],
                        sDOxns29=["som 29 dioxines"]),
                  _normen(_norm("Zn"), _norm("O2", eenheid="%"),
                          _norm("T", eenheid="°C"),
                          _norm("sDOxns29", eenheid="ug/kg")),
                  _doelen())
    assert k["codes"] == ["Zn"]
    # Alleen de afwijzingen op criterium 2 vergelijken: PFOA staat niet in deze nagemaakte
    # domeintabel en valt dus terecht op criterium 1 af, en dat is een andere uitspraak.
    assert {a["code"] for a in k["afgewezen"] if a["criterium"] == 2} == {"O2", "T", "sDOxns29"}


def test_de_eenheidstabel_komt_uit_de_toerekening_en_niet_uit_een_kopie():
    """Een tweede, overgetypte tabel zou hier een stof kunnen toelaten die in
    `toerekening.bijdragen()` luid omvalt op een onbekende eenheid."""
    from leefomgevinglab.usecases.kmg import toerekening
    assert sk.TOETSBARE_EENHEDEN == frozenset(toerekening.EENHEIDSFACTOR)


# ---------- criterium 3: een norm of een doel ----------

def test_norm_en_doel_zijn_twee_verschillende_meetlatten():
    """Een chemische norm is een landelijke omgevingswaarde per meetpunt, een KRW-doel een
    klassengrens per waterlichaam op het zomergemiddelde. Ze verwisselen zou de pagina laten
    beweren dat er op een punt gehandhaafd kan worden waar alleen een doel geldt."""
    k = sk.bepaal(_aquo(Zn=["zink"], Cl=["chloride"]),
                  _normen(_norm("Zn")), _doelen(Cl="mg/l"))
    per = {s["code"]: s for s in k["stoffen"]}
    assert per["Zn"]["toets"] == sk.NORM
    assert per["Cl"]["toets"] == sk.DOEL
    assert k["telling"]["met_norm"] == 1 and k["telling"]["met_doel"] == 1


def test_de_norm_draagt_de_hoedanigheid_waarop_hij_geldt_en_een_doel_niet():
    """Dit veld is de scherpste uitkomst van de verbreding: álle twaalf metaalnormen in de echte
    bron gelden op `nf`, terwijl een vergunning de totale vracht begrenst. Een doel gaat over het
    hele water en kent geen hoedanigheid."""
    k = sk.bepaal(_aquo(Zn=["zink"], Cl=["chloride"]),
                  _normen(_norm("Zn", hoed="nf")), _doelen(Cl="mg/l"))
    per = {s["code"]: s for s in k["stoffen"]}
    assert per["Zn"]["hoedanigheden"] == ["nf"]
    assert per["Cl"]["hoedanigheden"] == []


def test_pfoa_is_een_benoemde_uitzondering_met_een_reden():
    """PFOA heeft in de KRW-download geen norm en geen toetsresultaat, en juist dát is de
    bevinding — de stof komt ook in het vergunningregister niet voor. Hem laten afvallen op
    criterium 3 zou het gat onzichtbaar maken, dus staat hij met naam en reden in de code."""
    k = sk.bepaal(_aquo(PFOA=["PFOA", "perfluoroctaanzuur"]), _normen(), _doelen())
    pfoa = next(s for s in k["stoffen"] if s["code"] == "PFOA")
    assert pfoa["toets"] == sk.GEEN_TOETS
    assert pfoa["reden"] and "bevinding" in pfoa["reden"]
    assert "PFOA" in sk.ZONDER_TOETS


def test_zonder_referentiebestand_faalt_de_regel_luid_en_niet_leeg():
    """Een lege keuze zou de meetset tot nul verdichten. `beschikbaar: False` plus een reden
    waarin het ontbrekende bestand bij naam staat, zodat `scripts/13` het kan melden."""
    k = sk.bepaal({"beschikbaar": False}, _normen(_norm("Zn")), _doelen())
    assert k["beschikbaar"] is False
    assert "Aquo-domeintabel" in k["reden"]
    assert k["codes"] == []


# ---------- criterium 4: er is werkelijk gemeten ----------

def test_een_kandidaat_zonder_meting_blijft_zichtbaar_als_niet_gemeten():
    """Stil wegvallen zou "deze stof heeft geen norm" en "deze stof is hier niet gemeten"
    hetzelfde laten lijken, en dat zijn twee verschillende uitspraken over de keten."""
    k = sk.bepaal(_aquo(Zn=["zink"], Cd=["cadmium"]),
                  _normen(_norm("Zn"), _norm("Cd")), _doelen())
    g = sk.gevolgd(k, _metingen(("NL80_X", "Zn", "nf", "ug/l")))
    assert [s["code"] for s in g["gemeten"]] == ["Zn"]
    assert [s["code"] for s in g["niet_gemeten"]] == ["Cd"]
    assert "geen meting" in g["niet_gemeten"][0]["reden"]


def test_een_meting_in_een_onomrekenbare_eenheid_telt_niet_als_meting():
    """Criterium 2 nogmaals, nu op de méting: een biota-reeks in ug/kg naast een norm in µg/l is
    geen meting waar een vracht tegen te leggen valt."""
    k = sk.bepaal(_aquo(Zn=["zink"]), _normen(_norm("Zn")), _doelen())
    g = sk.gevolgd(k, _metingen(("NL80_X", "Zn", "nf", "ug/kg")))
    assert g["gemeten"] == []
    assert g["niet_gemeten"][0]["code"] == "Zn"


def test_de_meetpuntenlijst_begrenst_de_vraag():
    """De meetset is landelijk; de kaart volgt alleen de Maas. Zonder die begrenzing zou een
    stof "gemeten" heten op grond van een punt dat nergens op de pagina staat."""
    k = sk.bepaal(_aquo(Zn=["zink"]), _normen(_norm("Zn")), _doelen())
    binnen = sk.gevolgd(k, _metingen(("NL80_X", "Zn", "nf", "ug/l")), meetpunten=["NL80_X"])
    buiten = sk.gevolgd(k, _metingen(("NL80_X", "Zn", "nf", "ug/l")), meetpunten=["NL80_Y"])
    assert [s["code"] for s in binnen["gemeten"]] == ["Zn"]
    assert buiten["gemeten"] == []


def test_de_toets_en_de_gemeten_fractie_worden_naast_elkaar_gezet():
    """`toets_op_gemeten_fractie` is leeg zodra de norm op een andere hoedanigheid staat dan er
    gemeten is. Bij elk metaal is dat het geval voor de totaalreeks, en dat is precies waarom de
    vier lagen daar niet sluiten."""
    k = sk.bepaal(_aquo(Zn=["zink"]), _normen(_norm("Zn", hoed="nf")), _doelen())
    g = sk.gevolgd(k, _metingen(("NL80_X", "Zn", "NVT", "ug/l"),
                                ("NL80_X", "Zn", "nf", "ug/l")))
    zn = g["gemeten"][0]
    assert zn["gemeten_hoedanigheden"] == ["NVT", "nf"]
    assert zn["toets_op_gemeten_fractie"] == ["nf"], "alleen de opgeloste reeks heeft de norm"


# ---------- de crosswalk ----------

def test_de_crosswalk_dekt_elke_schrijfwijze_die_de_domeintabel_kent():
    """Dit is de winst boven de getypte tabel van vijf regels: de domeintabel kent 5760 namen
    voor 5630 codes, dus synonymen komen er gratis bij. Een Atlas die "perfluoroctaanzuur"
    schrijft waar de catalogus "PFOA" als canoniek heeft, koppelt zo alsnog."""
    cw = sk.crosswalk(_aquo(PFOA=["PFOA", "perfluoroctaanzuur"], Zn=["zink"]), ["PFOA", "Zn"])
    assert cw["pfoa"] == "PFOA" and cw["perfluoroctaanzuur"] == "PFOA"
    assert cw["zink"] == "zink"


def test_de_crosswalk_laat_alles_buiten_de_gevraagde_codes_weg():
    cw = sk.crosswalk(_aquo(Zn=["zink"], Cd=["cadmium"]), ["Zn"])
    assert cw == {"zink": "zink"}


def test_naam_per_code_is_de_omgekeerde_weg_en_blijft_consistent():
    """De **gemeld**-laag sleutelt op Aquo-code en het register op naam. Lopen die twee uiteen,
    dan staat een gemelde vracht naast de verkeerde vergunde — of naast niets."""
    aquo = _aquo(PFOA=["PFOA", "perfluoroctaanzuur"], Zn=["zink"])
    cw, nl = sk.crosswalk(aquo, ["PFOA", "Zn"]), sk.naam_per_code(aquo, ["PFOA", "Zn"])
    for code, naam in nl.items():
        assert cw[naam.lower()] == naam, f"{code}: naam_per_code en crosswalk zijn oneens"


def test_gemeten_codes_leest_de_codes_uit_de_meetset():
    s = _metingen(("NL80_X", "Zn", "nf", "ug/l"), ("NL80_X", "Cd", "nf", "ug/kg"),
                  ("NL80_Y", "Ntot", "N", "mg/l"))
    assert sk.gemeten_codes(s) == {"Zn", "Ntot"}, "ug/kg is geen omrekenbare eenheid"


# ---------- de echte referentie ----------

@pytest.mark.live
def test_de_regel_levert_op_de_echte_bronnen_ruim_honderd_stoffen():
    """**De ondergrens die een terugval naar drie stoffen luid laat omvallen.**

    Dit is geen smaakgetal: de ruwe WKP-download draagt per metaal ±1780 metingen over 70
    meetpunten, en 121 van de kandidaten halen criterium 1 tot 3. Zakt dit onder de honderd, dan
    is er iets met de referentiebestanden of met de regel — en dat moet luid gebeuren, want een
    stille terugval naar drie is precies de fout die hier is opgelost.
    """
    from leefomgevinglab.usecases.kmg import doelen as dm
    from leefomgevinglab.usecases.kmg import lozingsmodel as lm
    k = sk.bepaal(lm.laad_parameters(PADEN["aquo"]),
                  dm.laad_normen(PADEN["normen"]),
                  dm.laad(PADEN["doelen"]))
    assert k["beschikbaar"], k["reden"]
    assert k["telling"]["stoffen"] > 100, k["telling"]
    assert k["telling"]["met_norm"] > 100
    assert k["telling"]["met_doel"] >= 3, "stikstof, fosfor en chloride dragen een KRW-doel"
    assert "PFOA" in k["codes"]


@pytest.mark.live
def test_elke_metaalnorm_in_de_bron_geldt_op_de_opgeloste_fractie():
    """De uitkomst waar dit hele dossier scherper van wordt, als test.

    Twaalf metalen dragen een chemische KRW-norm en er is er geen waarvan die norm op de totale
    fractie staat. Een vergunning begrenst juist de totale vracht. Dus: per metaal is de fractie
    mét een norm niet toe te rekenen, en heeft de fractie die toe te rekenen is geen norm. Bij
    zink stond dat als losse observatie op /maaskaart; het is een eigenschap van de stofgroep.
    """
    from leefomgevinglab.usecases.kmg import doelen as dm
    from leefomgevinglab.usecases.kmg import lozingsmodel as lm
    from leefomgevinglab.usecases.vthagent import vragen as vragen_mod
    k = sk.bepaal(lm.laad_parameters(PADEN["aquo"]),
                  dm.laad_normen(PADEN["normen"]),
                  dm.laad(PADEN["doelen"]))
    metalen = {s["naam"] for s in k["stoffen"]
               if s["toets"] == sk.NORM and s["hoedanigheden"] == ["nf"]}
    assert vragen_mod.FRACTIE_BEPALEND <= metalen, (
        "FRACTIE_BEPALEND noemt een stof waarvan de norm niet (alleen) op `nf` staat: "
        f"{sorted(vragen_mod.FRACTIE_BEPALEND - metalen)}")
    # En geen enkele norm op de totaalfractie voor die stoffen.
    for s in k["stoffen"]:
        if s["naam"] in vragen_mod.FRACTIE_BEPALEND:
            assert "NVT" not in s["hoedanigheden"], s["naam"]


@pytest.mark.live
def test_de_verdichte_meetset_draagt_de_verbreding_werkelijk():
    """Een regel die ruim honderd stoffen oplevert is niets waard als `scripts/13` er drie
    wegschrijft. Dit pint het bestand zelf, plus dat de drie van vroeger erin blijven zitten."""
    from leefomgevinglab.usecases.kmg import metingen as mm
    s = mm.laad(PADEN["metingen"])
    assert s.get("beschikbaar"), s.get("reden")
    codes = sk.gemeten_codes(s)
    assert len(codes) > 100, f"de meetset draagt maar {len(codes)} stoffen"
    assert {"Ntot", "Zn", "PFOA"} <= codes, "de drie van vroeger horen erin te blijven"
    # En de keuze staat in het bestand, zodat een ontbrekende stof niet te verwarren is met een
    # niet-gevraagde stof.
    keuze = s.get("stoffenkeuze") or {}
    assert keuze.get("afgeleid") is True, keuze.get("reden")
