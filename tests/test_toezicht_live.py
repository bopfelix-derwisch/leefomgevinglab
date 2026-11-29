"""De live controle -- de tellingen van het plan tegen de echte Atlas.

Dit is de taak die in dit lab het meeste oplevert, dus hij komt vóór de pagina (`/toezicht`
bestaat nog niet). Hij legt de getallen van het plan vast tegen de bron, zodat een verschuiving
in de Atlas voor een Schone Maas, de Aquo-domeintabel of het Waterkwaliteitsportaal luid faalt in
plaats van stil de pagina te veranderen.

Vier bronnen, drie live en één lokaal bestand:
  * `SmwkAtlasConnector` -- het vergunningenregister, live opgehaald (geen kopie in de repo).
  * `lozingsmodel.laad_parameters` + `aquo.laad` -- de Aquo-domeintabel Parameter, lokaal op
    `/mnt/nvme/geluidsmeter/data/external/wkp/`.
  * de ruwe WKP-meetwaarden-CSV (142 MB), eveneens lokaal daar, nooit in de repo.

Alle tellingen zijn gemeten op 2026-11-13 tegen deze bronnen; zie de assert-boodschappen voor
wat te doen als een getal niet meer klopt.

Staat standaard uit (marker `live`, zie fix 3, live-fixes-report.md -- aanzetten met
`pytest --run-live`). **Niet elke test hier hoeft dat te zijn**: de configuratietest op
`_toezicht_normenset` raakt geen netwerk en hoort daarom niet in dit bestand, maar in
`tests/test_api_toezicht.py` (zie de toelichting daar, fix-ronde 3 van die taak -- hetzelfde
patroon als deze fix, één taak eerder al toegepast).
"""
import csv
import json
import tempfile
import time
from collections import Counter
from pathlib import Path

import pytest

from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
from leefomgevinglab.usecases.kmg import lozingsmodel
from leefomgevinglab.usecases.toezicht import aquo, dossier, signalen
from leefomgevinglab.usecases.toezicht import register as register_mod
from leefomgevinglab.usecases.wasstraat import dossier as wasstraat_dossier

pytestmark = pytest.mark.live

_WKP_DIR = "/mnt/nvme/geluidsmeter/data/external/wkp"
_RUWE_CSV = f"{_WKP_DIR}/WKP_Meetwaarden_Rijkswaterstaat_2025_20261001171800.csv"
_AQUO_JSON = f"{_WKP_DIR}/aquo_parameters.json"
_AQUO_CSV = f"{_WKP_DIR}/aquo_Parameter.csv"
_METINGEN_JSON = f"{_WKP_DIR}/metingen_2025.json"

# Hetzelfde punt en dezelfde straal als het plan: heel het Maasstroomgebied vanuit één centraal
# RD-punt, ruim binnen de grens van 5000 m die andere live-tests (`test_atlas_live.py`) gebruiken.
_PUNT = (170000.0, 390000.0)
_STRAAL_M = 250000


def test_het_register_heeft_de_omvang_die_de_pagina_noemt(tmp_path):
    c = SmwkAtlasConnector(cache_dir=str(tmp_path))
    alles = c.vergunningen_bij_punt(170000.0, 390000.0, straal_m=250000)
    assert len(alles) == 69, "aantal vestigingen gewijzigd -- pagina en plan bijwerken"
    assert sum(len(v["voorschriften"]) for v in alles) == 782, (
        "aantal voorschriften gewijzigd -- pagina en plan bijwerken"
    )
    leeg = {f: sum(1 for v in alles if not v.get(f)) for f in ("url", "kenmerk", "besluitdatum")}
    assert leeg == {"url": 8, "kenmerk": 6, "besluitdatum": 5}, (
        "aantal lege velden (url/kenmerk/besluitdatum) gewijzigd -- pagina en plan bijwerken"
    )


@pytest.fixture(scope="module")
def register():
    """Het hele Maas-register, één keer per testmodule opgehaald -- elke live-test hieronder
    bouwt op dezelfde 69 vestigingen / 782 voorschriften als de verbatim-test hierboven. Eigen
    tijdelijke cache-map, nooit de projectmap: de Atlas-lagen zijn publiek maar dragen geen
    expliciete licentie (zie `smwk_atlas.py`), dus geen kopie bewaren."""
    with tempfile.TemporaryDirectory() as td:
        c = SmwkAtlasConnector(cache_dir=td)
        yield c.vergunningen_bij_punt(*_PUNT, straal_m=_STRAAL_M)


@pytest.fixture(scope="module")
def vergunde_codes(register):
    """Elke Aquo-code die ergens in het register voorkomt, via `lozingsmodel.dataficeer` -- de
    publieke koppelfunctie die het model ook gebruikt, geen eigen normalisatie in deze test.
    56 distincte codes op 2026-11-13 (zie `test_de_aquo_koppeling_dekt_het_plan_percentage`)."""
    if not Path(_AQUO_JSON).exists():
        pytest.skip(f"geen parameterreferentie op {_AQUO_JSON}; bouw hem met scripts/16")
    ref = lozingsmodel.laad_parameters(_AQUO_JSON)
    codes = set()
    for v in register:
        for vs in v.get("voorschriften") or []:
            code = lozingsmodel.dataficeer(vs, ref)["parameter"]["waarde"]
            if code:
                codes.add(code)
    return codes


@pytest.fixture(scope="module")
def ruwe_wkp_csv(vergunde_codes):
    """Eén keer, streamend, door de 142 MB ruwe WKP-meetwaarden-CSV -- voor alle live-tests die
    hem nodig hebben, in plaats van per test opnieuw 384.259 rijen te lezen:

    - welke Aquo-codes op de 92 WKP-meetpunten (uit de verdichte set `metingen_2025.json`)
      daadwerkelijk gemeten worden (signaal 1);
    - of een meting op een vergunde stof ooit een bemonsteringsapparaat meldt (signaal 9).

    Beide in één leespas, want een tweede pas over hetzelfde bestand is nodeloos traag."""
    if not Path(_RUWE_CSV).exists():
        pytest.skip(f"ruwe WKP-CSV niet gevonden op {_RUWE_CSV}")
    if not Path(_METINGEN_JSON).exists():
        pytest.skip(f"verdichte meetset niet gevonden op {_METINGEN_JSON}")
    puntenset = json.loads(Path(_METINGEN_JSON).read_text(encoding="utf-8"))
    puntcodes = {p["code"] for p in puntenset["punten"]}

    gemeten_codes_op_punten = set()
    totaal_rijen = 0
    leeg_bemonsteringsapparaat = 0
    totaal_bij_vergunde_code = 0
    gevuld_bij_vergunde_code = 0
    with open(_RUWE_CSV, encoding="utf-8-sig", newline="") as f:
        for rij in csv.DictReader(f, delimiter=";"):
            totaal_rijen += 1
            bac = (rij.get("BemonsteringsapparaatCode") or "").strip()
            if not bac:
                leeg_bemonsteringsapparaat += 1
            pc = rij.get("ParameterCode")
            if pc and rij.get("MeetobjectCode") in puntcodes:
                gemeten_codes_op_punten.add(pc)
            if pc in vergunde_codes:
                totaal_bij_vergunde_code += 1
                if bac:
                    gevuld_bij_vergunde_code += 1
    return {
        "gemeten_codes_op_punten": gemeten_codes_op_punten,
        "totaal_rijen": totaal_rijen,
        "leeg_bemonsteringsapparaat": leeg_bemonsteringsapparaat,
        "totaal_bij_vergunde_code": totaal_bij_vergunde_code,
        "gevuld_bij_vergunde_code": gevuld_bij_vergunde_code,
    }


def test_de_aquo_koppeling_dekt_het_plan_percentage(register):
    """De koppeling die het plan noemt: 677 van de 782 voorschriften koppelen aan een geldige
    Aquo-code (56 distincte stoffen), de overige 105 (13 distincte namen) niet. Dit gebruikt
    `lozingsmodel.dataficeer`, dezelfde publieke functie als de signaal-1-test hieronder --
    geen losse herimplementatie van de normalisatie."""
    ref = lozingsmodel.laad_parameters(_AQUO_JSON)
    assert ref.get("beschikbaar"), f"geen parameterreferentie op {_AQUO_JSON}"

    gekoppeld = 0
    ongekoppeld = 0
    codes = set()
    namen_ongekoppeld = set()
    for v in register:
        for vs in v.get("voorschriften") or []:
            code = lozingsmodel.dataficeer(vs, ref)["parameter"]["waarde"]
            if code:
                gekoppeld += 1
                codes.add(code)
            else:
                ongekoppeld += 1
                namen_ongekoppeld.add(vs.get("parameter"))

    assert gekoppeld == 677, (
        f"{gekoppeld} voorschriften koppelen aan een Aquo-code i.p.v. 677 -- de Atlas of de "
        "parameterreferentie is gewijzigd; plan en pagina moeten dan mee"
    )
    assert len(codes) == 56, f"{len(codes)} distincte gekoppelde stoffen i.p.v. 56"
    assert ongekoppeld == 105, f"{ongekoppeld} voorschriften ongekoppeld i.p.v. 105"
    assert len(namen_ongekoppeld) == 13, f"{len(namen_ongekoppeld)} distincte namen i.p.v. 13"


def test_signaal_1_vindt_de_stoffen_zonder_onafhankelijke_meting(register, vergunde_codes,
                                                                   ruwe_wkp_csv):
    """Stap 3 van de taakbrief: van de 56 vergunde stoffen wordt er geen enkele van 18 gemeten op
    een van de 92 WKP-meetpunten, samen goed voor 274 voorschriften. Dit draait de echte
    `signalen.regel_geen_onafhankelijke_meting` tegen de echte Atlas plus de ruwe meet-CSV, geen
    losse herberekening -- zodat een wijziging in de regel zelf hier ook meetelt.

    De valkuil uit de taakbrief: de verdichte meetset (`metingen_2025.json`) draagt maar 3
    stoffen (dit lab volgt alleen stikstof, zink en PFOA); alleen de ruwe CSV (492 ParameterCodes
    in heel het bestand) laat zien wát er werkelijk op die 92 punten gemeten wordt. Met de
    verdichte set zelf zou dit bijna elke stof als 'ongemeten' melden -- fout, zoals de
    taakbrief vermeldt.

    De aggregaten (18 stoffen, 274 voorschriften) laten een verschuiving in de samenstelling
    onopgemerkt: gaat een WKP-export morgen Cl2 (5 voorschriften) wél meten en T (11) niet meer,
    dan blijven totaal én aantal gelijk terwijl de stoffen die de pagina noemt zijn veranderd.
    Daarom wordt hieronder de volledige verdeling per Aquo-code in één keer tegen de verwachting
    gehouden, niet alleen de twee totalen."""
    ref = lozingsmodel.laad_parameters(_AQUO_JSON)
    geannoteerd = []
    for v in register:
        nieuwe_voorschriften = []
        for vs in v.get("voorschriften") or []:
            code = lozingsmodel.dataficeer(vs, ref)["parameter"]["waarde"]
            nieuwe_voorschriften.append({**vs, "aquo": code})
        geannoteerd.append({**v, "voorschriften": nieuwe_voorschriften})

    context = {"gemeten_codes": ruwe_wkp_csv["gemeten_codes_op_punten"]}
    alle_signalen = []
    for v in geannoteerd:
        alle_signalen.extend(signalen.regel_geen_onafhankelijke_meting(v, context))

    # Eén code kan in meerdere vestigingen een eigen signaal opleveren (regel_geen_onafhankelijke_
    # meting vuurt per vestiging per code); de Counter telt hun omvang dus bij elkaar op tot één
    # totaal per stof, in plaats van alleen de laatste te onthouden.
    per_code = Counter()
    for s in alle_signalen:
        per_code[s["bewijs"][0]["aquo"]] += s["omvang"]
    totaal_voorschriften = sum(per_code.values())

    assert len(vergunde_codes) == 56, f"{len(vergunde_codes)} vergunde stoffen i.p.v. 56"
    assert len(per_code) == 18, (
        f"{len(per_code)} stoffen zonder meting i.p.v. 18 -- de Atlas, de WKP-CSV of de regel "
        "zelf is gewijzigd; plan §3/§6 en de pagina moeten dan mee"
    )
    assert totaal_voorschriften == 274, (
        f"{totaal_voorschriften} voorschriften zonder meting i.p.v. 274 -- zie vorige assert"
    )
    verwacht_per_code = {
        "pH": 88, "Q": 58, "minrlole": 47, "WARMTE": 26, "smetln6": 16, "T": 11, "Cl2": 5,
        "NKj": 4, "sVBCl": 4, "VERMGN": 2, "smetlglt": 2, "BZV5": 2, "OVERSFQTE": 2, "Bi": 2,
        "VERVLWDE": 2, "BZV1": 1, "smetln5": 1, "sMAK": 1,
    }
    assert dict(per_code) == verwacht_per_code, (
        f"de samenstelling van de 18 ongemeten stoffen is veranderd: {dict(per_code)} i.p.v. "
        f"{verwacht_per_code} -- de aantallen stoffen/voorschriften hierboven kunnen toevallig "
        "gelijk blijven terwijl de WKP een andere stof is gaan (of gestopt is met) meten, of "
        "terwijl het register een ander voorschrift heeft gekregen; loop in dat geval na welke "
        "stof(fen) van kant wisselden voordat je deze verwachting bijwerkt"
    )


def test_signaal_9_klopt_zolang_de_wkp_geen_regime_meldt(ruwe_wkp_csv):
    """Stap 4 van de taakbrief. `regel_niet_regime_zuiver` is een voorbehoud dat vuurt zodra een
    voorschrift een bemonsteringsregime draagt (13 varianten in het register, zie signalen.py):
    de aanname is dat een WKP-meting dat regime nooit meldt, dus een vergelijking van meting
    tegen grenswaarde nooit regime-zuiver kan zijn.

    Twee tellingen tegen de ruwe CSV, 2026-11-13: (a) van de metingen op een van de 56 vergunde
    stoffen meldt er niet één een bemonsteringsapparaat -- dat is de exacte voorwaarde waaronder
    signaal 9 een geldig voorbehoud is; (b) over het hele bestand is BemonsteringsapparaatCode
    leeg in 326.718 van de 384.259 rijen, gevuld uitsluitend bij biologische bemonstering (fuik,
    elektrisch schepnet, boomkor, ankerkuil, ...). Zodra (a) niet meer nul is, moet signaal 9 van
    de pagina af -- dat is wat deze test luid laat falen."""
    assert ruwe_wkp_csv["totaal_bij_vergunde_code"] == 55423, (
        f"{ruwe_wkp_csv['totaal_bij_vergunde_code']} metingen op een vergunde stof i.p.v. "
        "55.423 -- controleer of de rest van deze test nog van toepassing is"
    )
    assert ruwe_wkp_csv["gevuld_bij_vergunde_code"] == 0, (
        f"{ruwe_wkp_csv['gevuld_bij_vergunde_code']} metingen op een vergunde stof melden nu wél "
        "een bemonsteringsapparaat -- signaal 9 (niet_regime_zuiver) is geen geldig voorbehoud "
        "meer en moet van de pagina af, of de regel moet per stof gaan differentiëren"
    )
    assert ruwe_wkp_csv["totaal_rijen"] == 384259, (
        f"WKP-export telt nu {ruwe_wkp_csv['totaal_rijen']} rijen i.p.v. 384.259 -- nieuwe "
        "export opgehaald, loop deze test na"
    )
    assert ruwe_wkp_csv["leeg_bemonsteringsapparaat"] == 326718, (
        f"{ruwe_wkp_csv['leeg_bemonsteringsapparaat']} van {ruwe_wkp_csv['totaal_rijen']} rijen "
        "zonder bemonsteringsapparaat i.p.v. 326.718/384.259 -- de WKP-export is aangepast"
    )


def test_de_eenheden_in_het_register_zijn_volledig_gedekt(register):
    """Zorgpunt 1 uit de taakopdracht: `signalen.CONCENTRATIE_EENHEDEN` en `DEBIET_EENHEDEN` zijn
    met de hand overgenomen uit andere eenhedentabellen in dit lab (zie de docstring in
    signalen.py) en zouden kunnen achterlopen bij wat de Atlas werkelijk gebruikt -- de brief
    noemde al minstens acht distincte eenheden tegen zeven in de oorspronkelijke telling.

    Pin daarom het volledige eenhedenlandschap: 21 distincte spellingen op 782 voorschriften,
    gemeten op 2026-11-13. Komt er een 22e spelling bij, dan faalt dit luid in plaats van
    `regel_vracht_onbepaald` stil fout te laten lopen op een eenheid die hij niet kent."""
    eenheden = Counter()
    for v in register:
        for vs in v.get("voorschriften") or []:
            eenheden[vs.get("eenheid")] += 1
    verwacht = {
        "milligram per liter": 386, "dimensieloos": 90, "kilogram per dag": 76,
        "kilogram per jaar": 64, "microgram per liter": 59, "kubieke meter per uur": 21,
        "kubieke meter per dag": 21, "megajoule per seconde": 18, "kubieke meter per jaar": 12,
        "graad Celsius": 11, "kilogram per week": 4, "megajoule per dag": 4,
        "megajoule per jaar": 4, None: 2, "ton per jaar": 2, "aantal per jaar": 2,
        "megawatt elektrisch": 2, "kubieke met per etmaal": 1, "kubieke meter per week": 1,
        "kubieke meter per schoonmaakactie": 1, "kubieke meter per seconde": 1,
    }
    assert dict(eenheden) == verwacht, (
        "het eenhedenlandschap in de Atlas is gewijzigd t.o.v. 2026-11-13 -- controleer "
        "handmatig of signalen.CONCENTRATIE_EENHEDEN/DEBIET_EENHEDEN nog elke concentratie- en "
        "debiet-achtige spelling dekken voordat je deze verwachting bijwerkt"
    )

    # Elke eenheid die in het register werkelijk een concentratie is, moet signalen.py als
    # concentratie herkennen -- mist er één, dan ontstaat een vals-negatief "vracht wél te
    # bepalen" in regel_vracht_onbepaald.
    concentratie_in_register = {"milligram per liter", "microgram per liter"}
    ontbrekend = concentratie_in_register - signalen.CONCENTRATIE_EENHEDEN
    assert not ontbrekend, (
        f"concentratie-eenheden {ontbrekend} staan in het register maar niet in "
        "signalen.CONCENTRATIE_EENHEDEN -- meld dit als bevinding, pas signalen.py niet zelf aan "
        "(buiten deze taak)"
    )

    # Elke eenheid die werkelijk een doorlopend debiet is (dus géén 'per schoonmaakactie' -- dat
    # is met opzet geen debiet, zie de docstring bij DEBIET_EENHEDEN) moet signalen.py als debiet
    # herkennen.
    debiet_in_register = {"kubieke meter per uur", "kubieke meter per dag",
                           "kubieke meter per jaar", "kubieke met per etmaal",
                           "kubieke meter per week", "kubieke meter per seconde"}
    ontbrekend = debiet_in_register - signalen.DEBIET_EENHEDEN
    assert not ontbrekend, (
        f"debiet-eenheden {ontbrekend} staan in het register maar niet in "
        "signalen.DEBIET_EENHEDEN -- meld dit als bevinding, pas signalen.py niet zelf aan "
        "(buiten deze taak)"
    )


def test_vervallen_code_raakt_de_aantallen_die_het_plan_noemt(register):
    """Zorgpunt 2 uit de taakopdracht: het plan noemt 90 voorschriften op een ingetrokken code,
    waarvan 83 'Zwevende stof'. Gemeten op 2026-11-13 tegen de live Atlas plus de ruwe
    Aquo-domeintabel (niet de voorgefilterde JSON, die laat ingetrokken codes juist weg --
    zie aquo.py): dat klopt, dus hier wordt de 90/83 gepind in plaats van bijgesteld."""
    ref = aquo.laad(_AQUO_CSV)
    assert ref.get("beschikbaar"), f"Aquo-domeintabel niet leesbaar op {_AQUO_CSV}"

    totaal = 0
    per_naam = Counter()
    for v in register:
        verrijkt = aquo.verrijk(v, ref)
        for vs in verrijkt["voorschriften"]:
            if vs.get("aquo_status") == "Vervallen":
                totaal += 1
                per_naam[vs.get("parameter")] += 1

    assert totaal == 90, (
        f"{totaal} voorschriften op een vervallen code i.p.v. 90 -- plan §6 bijwerken als dit "
        "klopt, of signaal 2 (vervallen_code) nalopen als het een regressie is"
    )
    assert per_naam["Zwevende stof"] == 83, (
        f"'Zwevende stof' draagt {per_naam['Zwevende stof']} vervallen voorschriften i.p.v. 83 "
        "-- plan §6 bijwerken als dit klopt"
    )

# Fix-ronde 3 (R20-review): `test_de_normenset_is_echt_bereikbaar_via_de_configuratie` stond hier
# eerst, maar dit bestand draagt een module-brede `pytestmark` die alles skipt zonder
# `DSO_API_KEY` -- die test raakt geen netwerk en heeft die sleutel niet nodig (hij leest een
# lokaal JSON-bestand via `laad_normen`), dus zou in elke run zonder die sleutel stilzwijgend
# niet meelopen. Verplaatst naar `tests/test_api_toezicht.py`, dat geen skip-gate draagt.


# == Eindreview, bevinding 1: elke vestiging heeft een unieke identiteit, ook live ================

def test_elke_vestiging_in_het_live_register_krijgt_een_unieke_identiteit(register):
    """8 van de 69 locatiecodes dekken live twee vergunningen van dezelfde vestiging (o.a.
    CORUSNB/Tata Steel Nederland Tubes B.V.) -- `locatiecode` alleen is dus geen bruikbare
    sleutel voor `/api/toezicht/dossier`. `register.identiteiten` moet het hele register, zoals
    het vandaag uit de Atlas komt, nog steeds uniek kunnen identificeren."""
    ids = register_mod.identiteiten(register)
    assert len(ids) == len(register) == 69
    assert len(set(ids)) == 69, (
        f"{len(set(ids))} unieke identiteiten i.p.v. 69 -- een dubbele locatiecode wordt niet "
        "meer uniek gemaakt, of het aantal vestigingen is gewijzigd (zie de verbatim-test hierboven)"
    )


def test_corusnb_krijgt_live_twee_verschillende_identiteiten_voor_twee_echte_vergunningen(register):
    """Het concrete, gevonden geval: Tata Steel Nederland Tubes B.V. draagt onder locatiecode
    CORUSNB twee vergunningen (RWS-2015/19557, 118 voorschriften; RWS/DNB-2012/5083, 12
    voorschriften). Beide moeten een eigen, vindbare identiteit krijgen."""
    corusnb = [v for v in register if v.get("locatiecode") == "CORUSNB"]
    assert len(corusnb) == 2, f"{len(corusnb)} CORUSNB-entries i.p.v. 2 -- de Atlas is gewijzigd"
    ids = register_mod.identiteiten(register)
    corusnb_ids = [i for i, v in zip(ids, register) if v.get("locatiecode") == "CORUSNB"]
    assert len(set(corusnb_ids)) == 2


# == Eindreview, bevinding 3: ontdubbelen van letterlijk herhaalde voorschriften =================

def test_het_live_register_draagt_132_letterlijke_duplicaatvoorschriften(register):
    """Eén keer, bij de grens (`toezicht_register.voorbereid`), niet in elk van de tien regels.
    Live, 2026-11: 132 van de 782 voorschriften (17%) zijn een letterlijke herhaling (zelfde
    parameter, waarde, eenheid én bemonsteringswijze) van een eerdere rij in dezelfde vestiging --
    CORUSNB's eerste vergunning draagt er 118, waarvan maar 46 uniek."""
    voor = sum(len(v.get("voorschriften") or []) for v in register)
    na = sum(len(v["voorschriften"]) for v in register_mod.voorbereid(register))
    assert voor == 782, f"{voor} voorschriften vóór ontdubbelen i.p.v. 782 -- zie de verbatim-test"
    assert voor - na == 132, (
        f"{voor - na} duplicaatvoorschriften i.p.v. 132 -- de Atlas is gewijzigd of de "
        "ontdubbelsleutel is aangepast; plan en rapport moeten dan mee"
    )

    corusnb = next(v for v in register if v.get("kenmerk") == "RWS-2015/19557")
    gededupliceerd = register_mod.dedupliceer_voorschriften(corusnb)
    assert len(corusnb["voorschriften"]) == 118
    assert len(gededupliceerd["voorschriften"]) == 46, (
        f"{len(gededupliceerd['voorschriften'])} unieke voorschriften i.p.v. 46 voor CORUSNB's "
        "eerste vergunning"
    )


# == Eindreview, bevinding 2: eenheid moet meetellen, en pH is geen discrepantie =================

def test_regel_4_telt_live_114_gevallen_na_de_eenheden_en_ph_fix(register):
    """Vóór deze fix telde regel 4 (`meerdere_grenswaarden`) 164 gevallen, waarvan 53 (32%) een
    concentratiegrens tegen een vrachtgrens voor dezelfde stof zette (twee elkaar aanvullende
    voorwaarden, geen discrepantie) en 36 puur een pH-venster waren (altijd tweezijdig, nooit een
    echte tegenstrijdigheid) -- 54% van de 164 was dus een artefact van de regel zelf, niet van
    het register. Groeperen op `(parameter, eenheid)` i.p.v. alleen `parameter`, plus het
    uitsluiten van Zuurgraad, geeft op het ontdubbelde register geen van beide artefacten meer
    terug, en wel een paar sámengestelde groepen die ten onrechte in de oude, mixed-unit telling
    verdwenen waren -- vandaar dat de nieuwe telling niet simpelweg 164-53-36=75 is."""
    register_dedup = register_mod.voorbereid(register)
    totaal = 0
    mix_unit = 0
    zuurgraad = 0
    for v in register_dedup:
        for s in signalen.regel_meerdere_grenswaarden(v, {}):
            totaal += 1
            eenheden = {b.get("eenheid") for b in s["bewijs"]}
            if len(eenheden) > 1:
                mix_unit += 1
            if any((b.get("parameter") or "").strip().lower() == "zuurgraad" for b in s["bewijs"]):
                zuurgraad += 1

    assert totaal == 114, (
        f"{totaal} gevallen van regel 4 i.p.v. 114 -- de Atlas of de regel is gewijzigd; "
        "plan §3/§6 en de pagina moeten dan mee"
    )
    assert mix_unit == 0, "een gemengde-eenheid-groep vuurt nog steeds -- de groeperingsfix werkt niet"
    assert zuurgraad == 0, "Zuurgraad vuurt nog steeds -- de uitsluiting werkt niet"


# == Fix-ronde 3 (publieke review op /toezicht en /wasstraat): het echte vangnet =================
#
# De vorige versie van deze test stond in `tests/test_toezicht_dossier.py`, zonder de `live`-
# marker correct zichtbaar te maken en met een eigen `SmwkAtlasConnector`-aanroep naast de
# `register`-fixture die hier al bestaat -- een tweede Atlas-ophaling voor precies dezelfde 69
# vergunningen die de tests hierboven al gebruiken. Verplaatst naar dit bestand: hier hoort een
# lezer een `@pytest.mark.live`-test op het register te zoeken, en `register` (module-scoped)
# wordt dan gedeeld met alle andere tests hierboven in plaats van opnieuw opgehaald.

def test_geen_twee_signalen_in_een_dossier_delen_dezelfde_bewering_op_het_echte_register(register):
    """Het vangnet dat telt. Een fixture-test (`tests/test_toezicht_dossier.py`) bewaakt
    hetzelfde patroon op verzonnen data -- inclusief, sinds deze ronde, een parameter in twee
    eenheidsgroepen -- maar de live-bug bij Tata Steel (`Warmte` in megajoule per dag naast
    megajoule per jaar, beide toevallig afgerond op dezelfde factor) zat in een combinatie die
    geen eerdere fixture toevallig bouwde. Deze test stelt voor elke van de 69 echte vergunningen
    het volledige dossier samen (`dossier.dossier`, dezelfde functie als `/toezicht`/`/wasstraat`)
    en faalt luid zodra één dossier twee signalen met letterlijk dezelfde bewering draagt -- met
    de vergunning en de dubbele tekst(en) in de foutmelding, niet alleen "er is iets dubbel".

    Geen `context` nodig: `meerdere_grenswaarden` (het gevonden geval) is een papierregel en
    heeft geen meetdata of stroomrichting nodig om te vuren."""
    ref = aquo.laad(_AQUO_CSV)
    if not ref.get("beschikbaar"):
        pytest.skip(f"geen Aquo-domeintabel op {_AQUO_CSV}; haal hem op (zie aquo.py)")

    register_dedup = register_mod.voorbereid(register)
    begin = time.monotonic()
    fouten = []
    for v in register_dedup:
        verrijkt = aquo.verrijk(v, ref)
        d = dossier.dossier(verrijkt, {})
        beweringen = [s["bewering"] for s in d["signalen"]]
        if len(beweringen) != len(set(beweringen)):
            dubbel = sorted({b for b in beweringen if beweringen.count(b) > 1})
            fouten.append(f"{v.get('naam')} ({v.get('kenmerk') or v.get('locatiecode')}): "
                          f"{dubbel}")
    duur = time.monotonic() - begin
    print(f"\n{len(register_dedup)} dossiers samengesteld in {duur:.2f}s "
          f"({len(fouten)} met een dubbele bewering)")

    assert not fouten, (
        "dossiers met een dubbele bewering op het echte register:\n" + "\n".join(fouten)
    )


# -- De invariant waarop de twee publieke pagina's rusten (kleinere bevinding 2) ----------------

def test_de_papiersignalen_zijn_gelijk_onder_beide_contexten_op_het_echte_register(register):
    """`/toezicht` mag "13 bevindingen staan open op de wasstraat voor deze vergunning" alleen
    zeggen omdat de zeven papierregels geen contextsleutel lezen -- `api_wasstraat_dossier` draait
    de pijplijn met ÉÉN contextsleutel, `api_toezicht_dossier` met vijf, en beide routes tellen
    hun papiersignalen uit hun eigen run. Niets legde die aanname vast. Eén papierregel die ooit
    een contextsleutel leest, en de twee publieke pagina's noemen verschillende getallen voor
    hetzelfde feit zonder dat er iets omvalt (eindreview, kleinere bevinding 2).

    Vergeleken wordt niet alleen het aantal maar de hele papieruitkomst per vergunning (regel,
    bewering, omvang en de omvang van het bewijs), over alle 69 echte vergunningen. De
    werkelijkheidssignalen verschillen natuurlijk wél tussen de twee contexten -- dat is precies
    waarvoor die context bestaat -- en blijven hier dus buiten de vergelijking."""
    ref = aquo.laad(_AQUO_CSV)
    if not ref.get("beschikbaar"):
        pytest.skip(f"geen Aquo-domeintabel op {_AQUO_CSV}; haal hem op (zie aquo.py)")

    register_dedup = register_mod.voorbereid(register)
    verrijkt = [aquo.verrijk(v, ref) for v in register_dedup]

    # Context A: wat `api_wasstraat_dossier` meegeeft -- één sleutel.
    context_a = {"stoffen_met_norm": {"Zn"}}
    # Context B: dezelfde vijf sleutels als `api_toezicht_dossier`, allemaal gevuld. De waarden
    # zijn plausibel in plaats van live opgezocht (dat zou 69 coördinaatopzoekingen kosten voor
    # een invariant die juist zegt dat de papierregels er niets mee doen); wat deze test moet
    # uitsluiten is dat een papierregel ze *leest*, niet welke waarde ze hebben.
    context_b = {
        "stoffen_met_norm": {"Zn"},
        "gemeten_codes": aquo.register_codes(verrijkt),
        "waterlichaam": "NL91ZM",
        "overschrijdingen": [{"meetpunt": "NL80_BELFBVN", "waterlichaam": "NL91ZM", "stof": "Zn",
                              "gemeten": 10.0, "norm": 7.8, "eenheid": "ug/l"}],
        "register_codes": aquo.register_codes(verrijkt),
    }

    papier = {r.id for r in signalen.REGELS if r.laag == "papier"}

    def papieruitkomst(vestiging, context):
        d = dossier.dossier(vestiging, context)
        return sorted((s["regel"], s["bewering"], s["omvang"], len(s["bewijs"]))
                       for s in d["signalen"] if s["regel"] in papier)

    afwijkingen = []
    for v in verrijkt:
        a, b = papieruitkomst(v, context_a), papieruitkomst(v, context_b)
        if a != b:
            afwijkingen.append(f"{v.get('naam')} ({v.get('kenmerk') or v.get('locatiecode')}): "
                                f"{len(a)} vs {len(b)} papiersignalen")
    print(f"\n{len(verrijkt)} vergunningen vergeleken onder beide contexten "
          f"({len(afwijkingen)} afwijkingen)")
    assert not afwijkingen, (
        "een papierregel leest een contextsleutel -- /wasstraat en /toezicht noemen daardoor "
        "verschillende getallen voor hetzelfde feit:\n" + "\n".join(afwijkingen))


# -- De True-tak van `op_orde` op het echte register (eindreview, must-fix 5+6) ----------------

def test_op_orde_is_bereikbaar_op_het_echte_register(register):
    """**Waarom dit een live test is en geen fixture-test.**

    Vóór must-fix 5+6 stonden `niet_regime_zuiver` en `geen_geldigheidsduur` als bevinding in de
    bevindingenlijst van `/wasstraat`. Die twee zijn drempel-99-sentinels -- de eerste vuurt op 68
    van de 69 vergunningen, de tweede op 69 van de 69 -- dus het minimum aantal papiersignalen
    over het hele register was 1 en de tak "Het papier van deze vergunning is op orde volgens de
    wasstraat" op `/toezicht` was onbereikbaar. Geen enkele test merkte dat: de True-tak werd
    getoetst op een lege signaallijst, een toestand die het Maas-register niet kent.

    Dat is het patroon dat deze use-case het meeste heeft gekost -- een test die slaagt op een
    toestand die in werkelijkheid niet voorkomt -- en een fixture kan het per definitie niet
    vangen, want de fixture ís de verzonnen toestand. Alleen het echte register kan zeggen of de
    tak bereikbaar is.

    Gemeten op 2026-11-15, mét de Aquo-domeintabel geladen: **4 van de 69** vergunningen houden
    nul papierbevindingen over. Op 2026-11-29 zijn het er nog steeds vier, maar vier ándere
    (DLB2005/9319, RWS-2015/34641, RWS-2016/1220, RWS-2016/48175) -- de Atlas is live, dus
    *welke* vergunningen schoon zijn drijft mee met de bron. Nagemeten dat die verschuiving
    **niet** van de geldigheidsfilter komt: met en zonder `geldig_van`/`geldig_tot` levert
    dezelfde vier op. Daarom pint deze test de bereikbaarheid en niet de namen.
    Zonder die tabel zijn het 16 --
    `vervallen_code` vuurt dan nergens, want elke code lijkt geldig. Die 55 treffers zijn het
    verschil tussen de twee getallen, en dat is precies waarom deze test de tabel eist in plaats
    van zonder verder te gaan.
    """
    ref = aquo.laad(_AQUO_CSV)
    if not ref.get("beschikbaar"):
        pytest.skip(f"geen Aquo-domeintabel op {_AQUO_CSV}; haal hem op (zie aquo.py)")

    verrijkt = [aquo.verrijk(v, ref) for v in register_mod.voorbereid(register)]
    op_orde = []
    for v in verrijkt:
        papier = wasstraat_dossier.papier_dossier(dossier.dossier(v, {"stoffen_met_norm": set()}))
        if not papier["signalen"]:
            op_orde.append(v.get("kenmerk") or v.get("locatiecode"))

    print(f"\n{len(verrijkt)} vergunningen: {len(op_orde)} met nul papierbevindingen "
          f"({', '.join(sorted(op_orde)) or 'geen'})")
    assert op_orde, (
        "geen enkele vergunning haalt nul papierbevindingen -- de tak 'het papier is op orde' op "
        "/toezicht is daarmee weer dode code, zoals vóór must-fix 5+6. Controleer of er een regel "
        "bij is gekomen die op (bijna) het hele register vuurt; zo'n regel is een voorbehoud, "
        "geen bevinding (zie signalen.DREMPELS, drempel 99).")
    assert len(op_orde) < len(verrijkt), (
        "élke vergunning is op orde -- dan vuurt geen enkele papierregel meer en toetst "
        "/wasstraat niets")


# -- Bestand en live moeten dezelfde graaf zijn -------------------------------------------------

def test_de_opgebouwde_graaf_op_schijf_is_dezelfde_als_de_route_live_bouwt():
    """**Waarom dit een live test is, en het belangrijkste vangnet van de persistentie.**

    De vraagweg leest bij voorkeur het opgebouwde bestand (`scripts/22_bouw_toezichtgraaf.py`) en
    bouwt alleen live als dat ontbreekt. Lopen die twee uiteen, dan hangt het antwoord op een
    vraag af van of het bestand er die dag stond -- en dat is onzichtbaar, want beide paden
    antwoorden gewoon.

    Dit is één keer echt misgegaan, en precies daarom staat deze test er: het script bouwde op het
    **rauwe** Atlas-antwoord terwijl de route eerst ontdubbelt (`register.voorbereid` haalt 132
    letterlijk herhaalde voorschriften eruit, 17% van 782). Gemeten verschil: 75.190 tegen 72.682
    triples, en 782 tegen 650 voorschriften -- zonder dat er iets omviel.

    Vergeleken wordt de telling per klasse, niet de triples zelf: blank-node-id's verschillen per
    bouw, dus een letterlijke vergelijking zou altijd falen en niets zeggen.
    """
    import os

    from leefomgevinglab.geluidsmeter import api as api_mod
    from leefomgevinglab.geluidsmeter.config import load_config
    from leefomgevinglab.ld import store as ld_store
    from leefomgevinglab.usecases.toezicht import graafbouw

    api_mod._config.update(load_config())
    pad = api_mod._toezicht_graaf_cfg()["pad"]
    if not pad or not os.path.exists(pad):
        pytest.skip(f"geen opgebouwde graaf op {pad} -- bouw hem met scripts/22")

    van_schijf = ld_store.load_graph(os.path.dirname(pad), naam=os.path.basename(pad))
    assert van_schijf is not None and len(van_schijf), "het bestand levert een lege graaf"

    # **Eerst de bron polsen, en opgeven in plaats van hangen.** De live bouw doet een
    # coördinaatopzoeking per vergunning tegen de KRW-WFS van RWS. Normaal kost die reeks ~8 s
    # (parallel, ontdubbeld), maar als die dienst traag is loopt één opzoeking op tot tientallen
    # seconden -- op 2026-11-17 gemeten: 25,6 s voor één punt, waarmee deze test de hele suite
    # liet hangen in plaats van iets te zeggen. Een live test die een uur blijft staan is erger
    # dan een die zich overslaat met de reden erbij.
    from leefomgevinglab.usecases.kmg import service as kmg_service_mod
    t0 = time.perf_counter()
    kmg_service_mod._waterlichaam_opzoeken(190000.0, 350000.0)
    duur = time.perf_counter() - t0
    if duur > 5.0:
        pytest.skip(
            f"de KRW-WFS van RWS doet {duur:.1f}s over één opzoeking; een live bouw over het "
            "hele register zou minuten duren. Dit raakt de dienst zelf niet -- die leest het "
            "opgebouwde bestand (scripts/22) en is daar juist tegen beschermd.")

    live, telling_live = api_mod._bouw_toezicht_graaf_live()
    telling_schijf = graafbouw.telling(van_schijf)

    print(f"\nschijf: {telling_schijf}\nlive  : {telling_live}")
    assert telling_schijf == telling_live, (
        "het opgebouwde bestand en de live gebouwde graaf lopen uiteen -- de vraagweg geeft dan "
        "een ander antwoord afhankelijk van of het bestand er staat. Bouw opnieuw met "
        "scripts/22, en controleer of beide paden hetzelfde voorbewerkte register gebruiken "
        "(register.voorbereid).")


@pytest.mark.parametrize("beschrijving,query",
                          [(v[:45], q) for v, q in __import__(
                              "leefomgevinglab.usecases.toezicht.vraag",
                              fromlist=["VOORBEELDEN"]).VOORBEELDEN])
def test_elk_voorbeeld_in_de_grounding_levert_rijen_op_de_echte_graaf(beschrijving, query):
    """**De voorbeelden in de grounding zijn uitvoerbare documentatie, en dit is de test die dat
    waarmaakt.** Een voorbeeld dat op het echte register niets oplevert, onderwijst het model een
    patroon dat de lezer "Geen resultaten voor deze vraag" geeft -- en dat leest als "er is niets
    aan de hand" in plaats van "de vraag is verkeerd gesteld". Precies die verwisseling was de
    melding: de vraag leek stuk terwijl de query logisch leeg was.

    Daarom hier geen fixture: alleen het echte register kan zeggen of een voorbeeld rijen
    oplevert.
    """
    import os

    from leefomgevinglab.geluidsmeter import api as api_mod
    from leefomgevinglab.geluidsmeter.config import load_config
    from leefomgevinglab.ld import store as ld_store
    from leefomgevinglab.ld.store import run_sparql
    from leefomgevinglab.usecases.toezicht import graaf as graaf_mod

    api_mod._config.update(load_config())
    pad = api_mod._toezicht_graaf_cfg()["pad"]
    if not pad or not os.path.exists(pad):
        pytest.skip(f"geen opgebouwde graaf op {pad} -- bouw hem met scripts/22")
    g = ld_store.load_graph(os.path.dirname(pad), naam=os.path.basename(pad))

    volledig = f"PREFIX t: <{graaf_mod.T}>\n{query}"
    rijen = run_sparql(g, volledig)
    print(f"\n{beschrijving}: {len(rijen)} rijen")
    assert rijen, (
        f"het voorbeeld {beschrijving!r} levert niets op het echte register -- dan leert het "
        "model een patroon dat de lezer 'geen resultaten' geeft. Pas het voorbeeld aan, of de "
        "graaf mist iets wat het voorbeeld veronderstelt.")
