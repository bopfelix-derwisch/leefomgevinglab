"""De VTH-agent: de vragen, de aannames en de volgorde van de aanpak.

Drie dingen worden hier bewaakt, en alle drie zijn precies de plek waar deze pagina stil zou
kunnen gaan liegen:

1. **De volgorde.** Papier vóór bron vóór veld is het hele advies. Draait die om, dan adviseert
   de agent een monster tegen een norm die niet vaststaat — en dat ziet er in de code uit als
   een onschuldige herschikking.
2. **De onthouding.** Wat de agent *niet* adviseert moet er staan, met reden. Verdwijnt dat
   blok, dan is "geen veldstap" niet van "vergeten" te onderscheiden.
3. **De taal.** Geen vaststelling, geen sanctie, geen schuld — dezelfde regel die `/kmg` en
   `/toezicht` al dragen, hier op een pagina die een *aanpak* voorstelt en daarmee dichter bij
   die grens komt dan welke andere pagina ook.
"""
from datetime import date

import pytest

from leefomgevinglab.usecases import vthagent
from leefomgevinglab.usecases.vthagent import aanpak as aanpak_mod
from leefomgevinglab.usecases.vthagent import aannames as aannames_mod
from leefomgevinglab.usecases.vthagent import service as service_mod
from leefomgevinglab.usecases.vthagent import vragen as vragen_mod

#: `vthagent.aanpak` is de module; de functie heet daarbinnen net zo.
_aanpak = aanpak_mod.aanpak

PEIL = date(2026, 11, 29)


def _v(parameter, waarde, eenheid="milligram per liter", **extra):
    return {"parameter": parameter, "waarde": waarde, "eenheid": eenheid,
            "bemonstering": "Steekmonster", "bewerkingsmethode": "Maximum waarde",
            "hoedanigheid": "Niet van toepassing", "geldig_van": "2015-01-01",
            "geldig_tot": "2030-01-01", "rd": [180000.0, 320000.0], **extra}


SCHOON = {
    "naam": "Proefbedrijf", "kenmerk": "AB-1", "locatiecode": "PROEF",
    "url": "https://example.org/besluit.pdf",
    "voorschriften": [_v("stikstof totaal", 10.0),
                      _v("Debiet", 100.0, "kubieke meter per uur")],
}
ALLES_VERLOPEN = {
    **SCHOON,
    "voorschriften": [_v("stikstof totaal", 10.0, geldig_tot="2025-06-01")],
}


# -- De vragen --------------------------------------------------------------------------------

def test_elke_vraag_draagt_een_geldige_blokkade_en_een_reden():
    """`blokkeert` is de sorteersleutel van het hele advies; een waarde die niet in `BLOKKADES`
    staat zou stil achteraan belanden in plaats van om te vallen."""
    uit = vthagent.informatievragen(ALLES_VERLOPEN, {"peildatum": PEIL})
    assert uit
    for v in uit:
        assert v["blokkeert"] in vragen_mod.BLOKKADES, v["id"]
        assert "?" in v["vraag"], f"{v['id']} is geen vraag"
        assert v["waarom"] and v["aan"], v["id"]
        assert v["omvang"] >= 1


def test_de_vragen_staan_op_volgorde_van_wat_zij_blokkeren():
    uit = vthagent.informatievragen(ALLES_VERLOPEN, {"peildatum": PEIL})
    posities = [vragen_mod.BLOKKADES.index(v["blokkeert"]) for v in uit]
    assert posities == sorted(posities)


def test_een_verlopen_voorschrift_levert_de_vraag_naar_een_vervangend_besluit():
    uit = {v["id"]: v for v in vthagent.informatievragen(ALLES_VERLOPEN, {"peildatum": PEIL})}
    assert "vervangend_besluit" in uit
    assert uit["vervangend_besluit"]["blokkeert"] == "de geldende norm"
    assert "2025-06-01" in uit["vervangend_besluit"]["vraag"], "de einddatum hoort in de vraag"


def test_geen_einddatum_blokkeert_de_norm_niet():
    """**Deze indeling is een keuze en zij is bijna fout gegaan.** Zet je 'geen einddatum' op
    'de geldende norm', dan is élke vergunning in dit register geblokkeerd — 620 van de 782
    rijen dragen er geen — en komt alles op `onvoldoende_bewijs` uit. Gemeten: 69 van de 69.
    Het risico zit in de aanname `geldt_nog_open`, niet in de vraag."""
    zonder = {**SCHOON, "voorschriften": [_v("zink", 1.0, geldig_tot=None)]}
    vraag = next(v for v in vthagent.informatievragen(zonder, {"peildatum": PEIL})
                 if v["id"] == "einddatum_onbekend")
    assert vraag["blokkeert"] != "de geldende norm"
    assert "geldt_nog_open" in {a["id"] for a in vthagent.actieve_aannames(
        zonder, {"peildatum": PEIL})}


def test_een_hoedanigheid_die_niets_zegt_levert_de_fractievraag_alleen_bij_de_juiste_stof():
    """Voor stikstof is 'totaal of opgelost' betekenisloos; voor zink beslist het alles."""
    met_zink = {**SCHOON, "voorschriften": [_v("zink", 1.0)]}
    zonder = {**SCHOON, "voorschriften": [_v("stikstof totaal", 10.0)]}
    assert any(v["id"] == "fractie_onbepaald"
               for v in vthagent.informatievragen(met_zink, {"peildatum": PEIL}))
    assert not any(v["id"] == "fractie_onbepaald"
                   for v in vthagent.informatievragen(zonder, {"peildatum": PEIL}))


def test_een_ingevulde_fractie_levert_geen_vraag():
    opgelost = {**SCHOON,
                "voorschriften": [_v("zink", 1.0, hoedanigheid="na filtratie (opgeloste fractie)")]}
    assert not any(v["id"] == "fractie_onbepaald"
                   for v in vthagent.informatievragen(opgelost, {"peildatum": PEIL}))


def test_een_debietvoorschrift_haalt_de_debietvraag_weg():
    assert not any(v["id"] == "debiet_ontbreekt"
                   for v in vthagent.informatievragen(SCHOON, {"peildatum": PEIL}))
    zonder = {**SCHOON, "voorschriften": [_v("zink", 1.0)]}
    assert any(v["id"] == "debiet_ontbreekt"
               for v in vthagent.informatievragen(zonder, {"peildatum": PEIL}))


# -- De aannames ------------------------------------------------------------------------------

def test_elke_aanname_zegt_wat_er_gebeurt_als_zij_onjuist_is_en_hoe_je_dat_toetst():
    """Een aanname zonder gevolg is een slag om de arm. Dit is het veld waar deze pagina om
    bestaat, dus het mag nergens leeg zijn — ook niet bij een aanname die vandaag nergens op
    drukt."""
    for a in aannames_mod.AANNAMES:
        assert a["gevoeligheid"] in aannames_mod.GEVOELIGHEDEN, a["id"]
        assert a["als_onjuist"] and len(a["als_onjuist"]) > 40, a["id"]
        assert a["toetsen_met"], a["id"]
        assert a["herkomst"], a["id"]
        assert callable(a["drukt_op"]), a["id"]


def test_een_aanname_komt_alleen_boven_als_zij_op_dit_dossier_drukt():
    """Anders wordt de lijst een disclaimerblok dat niemand leest."""
    zonder_zink = vthagent.actieve_aannames(SCHOON, {"peildatum": PEIL})
    assert "hoedanigheid_totaal" not in {a["id"] for a in zonder_zink}
    met_zink = vthagent.actieve_aannames({**SCHOON, "voorschriften": [_v("zink", 1.0)]},
                                         {"peildatum": PEIL})
    assert "hoedanigheid_totaal" in {a["id"] for a in met_zink}


def test_de_functie_drukt_op_gaat_niet_mee_naar_buiten():
    """De uitvoer moet als JSON over de lijn kunnen; een functie kan dat niet."""
    for a in vthagent.actieve_aannames(ALLES_VERLOPEN, {"peildatum": PEIL}):
        assert "drukt_op" not in a


def test_de_twee_geldigheidsaannames_zijn_apart_en_wegen_verschillend():
    """Samengevoegd zou élke vergunning op 'hoog' uitkomen en onderscheidt de gevoeligheid
    niets meer: iets ten onrechte uitsluiten verandert het oordeel, iets met onbekend einde
    laten meetellen maakt het alleen ruimer."""
    per_id = {a["id"]: a for a in aannames_mod.AANNAMES}
    assert per_id["geldt_nog_verlopen"]["gevoeligheid"] == "hoog"
    assert per_id["geldt_nog_open"]["gevoeligheid"] == "midden"


# -- De aanpak --------------------------------------------------------------------------------

def _plan(vestiging, signalen=(), context=None):
    ctx = {"peildatum": PEIL, **(context or {})}
    vragen = vthagent.informatievragen(vestiging, ctx)
    return _aanpak(vestiging, vragen, list(signalen), ctx)


def test_de_stappen_staan_in_bandvolgorde_en_zijn_doorlopend_genummerd():
    plan = _plan(SCHOON)
    banden = [aanpak_mod.BANDEN.index(s["band"]) for s in plan["stappen"]]
    assert banden == sorted(banden)
    assert [s["nr"] for s in plan["stappen"]] == list(range(1, len(plan["stappen"]) + 1))


def test_papier_staat_voor_veld_en_dat_wordt_niet_uit_de_constante_afgeleid():
    """**Deze test verving er een die niets bewaakte.** Die leidde de verwachte volgorde af uit
    `BANDEN` zelf en bleef dus groen toen een mutatie die constante omdraaide naar
    `("veld", "bron", "papier", ...)` — hij toetste de consistentie van de sortering, niet de
    bedoeling erachter. De bedoeling staat hier letterlijk."""
    assert aanpak_mod.BANDEN == ("papier", "bron", "veld", "review")
    # Een stofidentiteitsvraag (papier) naast een geldende norm (dus wél een veldstap).
    beide = {**SCHOON, "voorschriften": [
        _v("Onbekend sulfiet-mengsel", 1.0, aquo=None),
        _v("Debiet", 100.0, "kubieke meter per uur")]}
    plan = _plan(beide)
    per_band = {s["band"]: s["nr"] for s in plan["stappen"]}
    assert "papier" in per_band and "veld" in per_band, per_band
    assert per_band["papier"] < per_band["veld"] < per_band["review"]


def test_geen_veldstap_zolang_een_vraag_de_geldende_norm_blokkeert():
    """**De kern van deze module.** Een monster tegen een norm die niet vaststaat levert een
    getal zonder meetlat op; dat de agent dat niet adviseert mag niet van de volgorde van een
    if-tak afhangen."""
    plan = _plan(ALLES_VERLOPEN)
    assert not [s for s in plan["stappen"] if s["band"] == "veld"]
    assert plan["onthouden"], "wat niet geadviseerd wordt hoort er te staan"
    assert "niet meer bindt" in " ".join(o["waarom"] for o in plan["onthouden"])


def test_een_vergunning_met_een_geldende_norm_krijgt_wel_een_veldstap():
    """Anders is de veldtak dode code — dezelfde les als `wasstraat.op_orde`."""
    plan = _plan(SCHOON)
    assert [s for s in plan["stappen"] if s["band"] == "veld"]
    assert not plan["onthouden"]


def test_de_laatste_stap_is_altijd_de_menselijke_weging():
    for vestiging in (SCHOON, ALLES_VERLOPEN):
        plan = _plan(vestiging)
        assert plan["stappen"][-1]["band"] == "review"
        assert plan["stappen"][-1]["id"] == "menselijke_weging"


def test_elke_stap_draagt_een_rol_en_een_opbrengst():
    for s in _plan(ALLES_VERLOPEN)["stappen"]:
        assert s["wie"] and s["levert"] and s["waarom"], s["id"]


def test_elke_verwijzing_in_volgt_uit_bestaat_echt():
    """Een dode verwijzing is erger dan geen verwijzing, want hij belooft iets. Zelfde regel
    als de doorkijk op `/maquette`."""
    bekend = {f.__name__ for f in vragen_mod.VRAAGREGELS}
    vraag_ids = {v["id"] for v in vthagent.informatievragen(ALLES_VERLOPEN, {"peildatum": PEIL})}
    from leefomgevinglab.usecases.toezicht import signalen as sig_mod
    toegestaan = vraag_ids | set(sig_mod.DREMPELS)
    assert bekend, "er zijn vraagregels"
    for s in _plan(ALLES_VERLOPEN)["stappen"]:
        for ref in s["volgt_uit"]:
            assert ref in toegestaan, f"{s['id']} verwijst naar onbekende {ref!r}"


def test_de_aanpak_stelt_niets_vast_en_adviseert_geen_sanctie():
    """Dezelfde taalregel als `/kmg` en `/toezicht`, hier extra scherp: deze pagina stelt een
    handeling voor en komt daarmee het dichtst bij de grens."""
    verboden = ("overtreding", "veroorzaakt door", "in strijd met", "sanctie",
                "handhaven", "dwangsom", "schuldig")
    # Een ontkenning mag wél: "stelt geen overtreding vast" is precies de zin die hier hóórt te
    # staan. Die vorm wordt eerst weggestreept, zodat de test de bewering verbiedt en niet het
    # woord -- anders zou hij de disclaimer zelf afkeuren en zou de makkelijkste manier om hem
    # groen te krijgen zijn om die disclaimer te schrappen.
    import re
    for vestiging in (SCHOON, ALLES_VERLOPEN):
        plan = _plan(vestiging)
        tekst = " ".join(f"{s['wat']} {s['waarom']} {s['levert']}" for s in plan["stappen"])
        tekst += " ".join(f"{o['wat']} {o['waarom']}" for o in plan["onthouden"])
        kaal = re.sub(r"\b(geen|niet|nooit)\s+(\w+\s+){0,2}", " ", tekst.lower())
        for woord in verboden:
            assert woord not in kaal, woord


# -- Het advies als geheel ----------------------------------------------------------------------

def test_het_advies_draagt_de_zeven_secties_uit_het_agentprofiel():
    d = vthagent.advies(SCHOON, [], {}, peildatum=PEIL)
    for sleutel in ("conclusie", "scope", "feiten", "signalen", "vragen", "aannames",
                    "aanpak", "bronnen"):
        assert sleutel in d, sleutel
    assert d["conclusie"]["concept"], "elk product is een concept; dat hoort er te staan"


def test_de_status_komt_uit_de_vijf_waarden_van_het_profiel():
    d = vthagent.advies(ALLES_VERLOPEN, [], {}, peildatum=PEIL)
    assert d["conclusie"]["status"] in service_mod.STATUSSEN


def test_alles_verlopen_geeft_onvoldoende_bewijs():
    d = vthagent.advies(ALLES_VERLOPEN, [], {}, peildatum=PEIL)
    assert d["conclusie"]["status"] == "onvoldoende_bewijs"
    assert "peildatum" in d["conclusie"]["reden"]


def test_een_vergunning_zonder_voorschriften_is_niet_toepasselijk():
    d = vthagent.advies({**SCHOON, "voorschriften": []}, [], {}, peildatum=PEIL)
    assert d["conclusie"]["status"] == "niet_toepasselijk"


def test_twee_grenswaarden_die_een_factor_uiteenlopen_heten_tegenstrijdig():
    tweeslachtig = {**SCHOON, "voorschriften": [_v("nikkel", 1.0), _v("nikkel", 5.0),
                                                 _v("Debiet", 100.0, "kubieke meter per uur")]}
    d = vthagent.advies(tweeslachtig, [], {}, peildatum=PEIL)
    assert d["conclusie"]["status"] == "tegenstrijdig"
    assert d["feiten"]["tegenstrijdige_grenswaarden"][0]["verhouding"] == 5.0


def test_een_ph_venster_is_geen_tegenspraak():
    """Overgenomen uit `signalen._GEEN_DISCREPANTIE_PARAMETERS`: een pH-venster is de correcte
    vorm van zo'n voorschrift, en een verhouding tussen twee pH-waarden is betekenisloos."""
    venster = {**SCHOON, "voorschriften": [_v("Zuurgraad", 6.5, "dimensieloos"),
                                            _v("Zuurgraad", 9.0, "dimensieloos"),
                                            _v("Debiet", 100.0, "kubieke meter per uur")]}
    d = vthagent.advies(venster, [], {}, peildatum=PEIL)
    assert d["feiten"]["tegenstrijdige_grenswaarden"] == []


def test_een_hoge_aanname_maakt_het_advies_voorlopig_en_geen_onderbouwd():
    met_zink = {**SCHOON, "voorschriften": [_v("zink", 1.0),
                                             _v("Debiet", 100.0, "kubieke meter per uur")]}
    assert vthagent.advies(met_zink, [], {}, peildatum=PEIL)["conclusie"]["status"] == "voorlopig"
    assert vthagent.advies(SCHOON, [], {}, peildatum=PEIL)["conclusie"]["status"] == "onderbouwd"


def test_de_peildatum_bepaalt_wat_er_geldt_en_is_niet_de_kalender():
    """Met een peildatum vóór de einddatum geldt hetzelfde voorschrift nog wél; zonder die
    parameter zou elke uitkomst vanzelf met de tijd verschuiven en nooit reproduceerbaar zijn."""
    vroeg = vthagent.advies(ALLES_VERLOPEN, [], {}, peildatum=date(2024, 1, 1))
    assert vroeg["conclusie"]["status"] != "onvoldoende_bewijs"
    assert vroeg["feiten"]["geldig_op_peildatum"] == 1


def test_de_signalen_worden_overgenomen_en_niet_opnieuw_afgeleid():
    """Zou deze module zelf signalen bepalen, dan konden drie pagina's een ander aantal noemen
    voor hetzelfde dossier."""
    d = vthagent.advies(SCHOON, [{"regel": "vracht_onbepaald", "signaal": "x", "omvang": 2,
                                  "zwaarte": "laag", "bewering": "b"}], {}, peildatum=PEIL)
    assert [s["regel"] for s in d["signalen"]] == ["vracht_onbepaald"]


def test_geen_enkele_module_van_de_agent_roept_een_taalmodel_aan():
    """De vraagbepaling is deterministisch, net als de signaalbepaling. Dit is een
    importcontrole en geen belofte in proza."""
    import pathlib
    basis = pathlib.Path(service_mod.__file__).parent
    for pad in sorted(basis.glob("*.py")):
        tekst = pad.read_text(encoding="utf-8")
        for verdacht in ("import httpx", "openai", "llm", "chat("):
            assert verdacht not in tekst.lower().replace("llm-", ""), f"{pad.name}: {verdacht}"


# -- Het agentprofiel in de repo ----------------------------------------------------------------

def test_het_agentprofiel_noemt_de_aantallen_die_de_code_werkelijk_heeft():
    """`.claude/agents/maas-vth.md` doet beweringen over andere code, en dat is precies het
    risico dat `/onderwater` ook draagt: typt het zijn aantallen, dan gaat het liegen zodra de
    catalogus schuift, en de lezer heeft niets om dat tegen te houden."""
    import pathlib

    from leefomgevinglab.usecases.toezicht import signalen as sig_mod
    pad = pathlib.Path(__file__).resolve().parents[1] / ".claude" / "agents" / "maas-vth.md"
    tekst = pad.read_text(encoding="utf-8")
    papier = sum(1 for r in sig_mod.REGELS if r.laag == "papier")
    verwacht = {
        f"{len(vragen_mod.VRAAGREGELS)} regels": "vraagregels",
        f"{len(aannames_mod.AANNAMES)} aannames": "aannames",
        f"{len(sig_mod.REGELS)} deterministische regels": "signaalregels",
        f"{papier} papier": "papierregels",
    }
    for fragment, wat in verwacht.items():
        assert fragment in tekst, f"het profiel noemt een ander aantal {wat} dan de code heeft"


def test_het_agentprofiel_houdt_de_statusverdeling_bij_de_statussen_die_bestaan():
    import pathlib
    import re
    pad = pathlib.Path(__file__).resolve().parents[1] / ".claude" / "agents" / "maas-vth.md"
    tekst = pad.read_text(encoding="utf-8")
    genoemd = set(re.findall(r"`(onderbouwd|voorlopig|onvoldoende_bewijs|tegenstrijdig|"
                              r"niet_toepasselijk)`", tekst))
    assert genoemd, "het profiel noemt geen enkele status"
    assert genoemd <= set(service_mod.STATUSSEN)
