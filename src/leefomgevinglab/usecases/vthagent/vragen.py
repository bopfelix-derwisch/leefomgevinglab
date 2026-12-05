"""Wat de agent nog niet weet — afgeleid uit de vergunning, niet bedacht.

Elke regel hieronder is een gewone functie `(vestiging, context) -> list[dict]` en vuurt alleen
op gegevens die er werkelijk zijn (of werkelijk ontbreken) bij déze vergunning. Dezelfde vorm
als `toezicht/signalen.py`, en om dezelfde reden: **geen taalmodel in de vraagbepaling.** Een
vraag die een model heeft bedacht is niet terug te voeren op een bronrij, en juist bij een
informatievraag is dat fataal — de hele waarde zit erin dat je kunt laten zien wáárom je het
niet weet.

**Een vraag is iets anders dan een signaal.** Een signaal zegt "hier is iets mee"; een vraag
zegt "dit moet ik weten voordat ik iets kan vinden". Ze overlappen deels — beide komen uit
dezelfde gaten — maar ze staan op een andere plek in het werk: het signaal is de aanleiding, de
vraag is de voorwaarde. `aanpak.py` gebruikt dat onderscheid om de volgorde te bepalen.

Elke vraag draagt `blokkeert`: wat er níet kan zolang het antwoord ontbreekt. Dat veld is geen
opsmuk maar de sorteersleutel van het advies — een vraag die de norm zelf blokkeert gaat vóór
een vraag die alleen een berekening blokkeert.
"""
from datetime import date

from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid
from leefomgevinglab.usecases.kmg.stroomgebied import GETIJDE_WATERTYPEN

#: Wat een openstaande vraag kan blokkeren, van zwaar naar licht. De volgorde ís de rangorde;
#: `aanpak.py` leest haar hieruit en nergens anders, zodat de twee niet uit de pas lopen.
BLOKKADES = ("de geldende norm", "de vergelijkbaarheid", "de vracht", "de herleidbaarheid",
             "de volledigheid van het beeld")

#: Stoffen waarvoor de gemeten fractie (totaal of opgelost) bepalend is voor het oordeel. Niet
#: elke stof: voor stikstof totaal is de vraag betekenisloos, voor zink beslist zij alles — de
#: KRW-norm geldt daar op de opgeloste fractie en een vergunning begrenst de totale vracht.
#:
#: **Dit zijn de twaalf metalen waarvan de chemische KRW-norm in `krw_normen.json` uitsluitend
#: op hoedanigheid `nf` staat.** Tot 4 december 2026 stonden er vijf, met de hand gekozen; de
#: verbreding van de meetset liet zien dat het er twaalf zijn en dat er geen enkele uitzondering
#: op is — élke metaalnorm in die bron geldt op de opgeloste fractie. Dat maakt dit geen
#: lijstje maar een eigenschap van de hele stofgroep.
#:
#: De lijst staat getypt omdat deze module een zuivere regelfunctie is zonder referentiebestanden.
#: `tests/test_vthagent_live.py::test_fractie_bepalend_dekt_precies_de_metalen_met_een_nf_norm`
#: leidt hem af uit de echte normbron en valt om zodra die uiteenloopt — een getypte lijst
#: zónder zo'n test is precies hoe de vijf hier jaren bleven staan.
FRACTIE_BEPALEND = {"zink", "koper", "chroom", "nikkel", "lood", "vanadium", "molybdeen",
                    "arseen", "kwik", "antimoon", "titaan", "cadmium"}

#: Hoedanigheidsteksten die géén antwoord geven op "totaal of opgelost". Ze komen letterlijk uit
#: de bron en zijn dus geen ontbrekend veld — ze zijn een gevuld veld dat de vraag niet
#: beantwoordt, en dat verschil hoort de lezer te zien.
GEEN_FRACTIE = {"niet van toepassing", "t.o.v. maatgevende afvoer"}


def _vraag(id_: str, vraag: str, waarom: str, aan: str, blokkeert: str,
           bewijs: list[dict] | None = None, omvang: int = 1,
           kennis: dict | None = None) -> dict:
    if blokkeert not in BLOKKADES:
        raise ValueError(f"onbekende blokkade {blokkeert!r}; kies uit {BLOKKADES}")
    return {"id": id_, "vraag": vraag, "waarom": waarom, "aan": aan, "blokkeert": blokkeert,
            "bewijs": bewijs or [], "omvang": omvang,
            # Waar de kennis achter deze vraag vandaan komt. Leeg voor de regels die er vanaf
            # het begin waren; gevuld voor de vier die op 5 december 2026 zijn toegevoegd uit
            # het datakwaliteitsonderzoek, en dan met de agent die die kennis draagt. Zonder
            # dit veld is "deze agent heeft die kennis" een bewering in plaats van een feit.
            "kennis": kennis}


def _bewijsrij(v: dict) -> dict:
    return {"parameter": v.get("parameter"), "waarde": v.get("waarde"),
            "eenheid": v.get("eenheid"), "geldig_tot": v.get("geldig_tot"),
            "hoedanigheid": v.get("hoedanigheid")}


def _voorschriften(vestiging: dict) -> list[dict]:
    return vestiging.get("voorschriften") or []


# -- De regels --------------------------------------------------------------------------------

def vraag_vervangend_besluit(vestiging: dict, context: dict) -> list[dict]:
    """De scherpste vraag die uit de geldigheidsvelden volgt."""
    peil = context.get("peildatum") or date.today()
    vs = _voorschriften(vestiging)
    verlopen = [v for v in vs if geldigheid.status(v, peil) == geldigheid.VERLOPEN]
    if not verlopen:
        return []
    alles = len(verlopen) == len(vs)
    laatste = max(v["geldig_tot"] for v in verlopen if v.get("geldig_tot"))
    waarom = (
        "Zonder geldende grenswaarde is er niets om een meting tegen te toetsen; een "
        "veldcontrole zou vergelijken met een eis die niet meer bindt."
        if alles else
        "Voor deze stoffen staat in dit register geen actuele grens meer, terwijl andere "
        "voorschriften van dezelfde vergunning wél doorlopen.")
    return [_vraag(
        "vervangend_besluit",
        ("Is er een besluit dat deze verlopen voorschriften vervangt, en zo ja: wat zijn de "
         f"actuele grenswaarden? De laatste einddatum in het register is {laatste}."),
        waarom, "bevoegd gezag (vergunningverlener)", "de geldende norm",
        [_bewijsrij(v) for v in verlopen[:5]], len(verlopen))]


def vraag_einddatum(vestiging: dict, context: dict) -> list[dict]:
    """Geen einddatum is geen onbeperkte geldigheid — de bron zegt er alleen niets over."""
    zonder = [v for v in _voorschriften(vestiging) if not v.get("geldig_tot")]
    if not zonder:
        return []
    return [_vraag(
        "einddatum_onbekend",
        "Tot wanneer gelden de voorschriften waar in het register geen einddatum bij staat?",
        ("Dat zij nog gelden is hier een aanname en geen vaststelling. Bij deze vergunning "
         "rust daar het grootste deel van het oordeel op."),
        # **Blokkeert niet de norm maar de herleidbaarheid.** Een voorschrift zonder einddatum
        # bindt vandaag gewoon, voor zover iemand weet; wat ontbreekt is de zekerheid daarover.
        # Zetten we dit op "de geldende norm", dan is élke vergunning in dit register
        # geblokkeerd (620 van de 782 rijen) en wordt `onvoldoende_bewijs` een stand die niets
        # meer onderscheidt. Het risico zit hier niet in de vraag maar in de aanname die het
        # lab maakt, en die staat als `geldt_nog_open` in `aannames.py`.
        "bronhouder van het register (Schone Maaswaterketen)", "de herleidbaarheid",
        [_bewijsrij(v) for v in zonder[:3]], len(zonder))]


def vraag_fractie(vestiging: dict, context: dict) -> list[dict]:
    """Totaal of opgelost — de vraag waar bij zink het hele oordeel aan hangt."""
    treffers = [v for v in _voorschriften(vestiging)
                if (v.get("parameter") or "").strip().lower() in FRACTIE_BEPALEND
                and (v.get("hoedanigheid") or "").strip().lower() in GEEN_FRACTIE]
    if not treffers:
        return []
    stoffen = sorted({(v.get("parameter") or "").strip().lower() for v in treffers})
    return [_vraag(
        "fractie_onbepaald",
        (f"Begrenst dit voorschrift voor {', '.join(stoffen)} de totale of de opgeloste "
         "fractie?"),
        ("Het hoedanigheidsveld is gevuld maar zegt het niet. De KRW-norm voor deze stoffen "
         "geldt op de opgeloste fractie, terwijl een vergunning doorgaans de totale vracht "
         "begrenst; zonder antwoord zijn de vergunde en de gemeten waarde niet dezelfde "
         "grootheid."),
        "bevoegd gezag (vergunningverlener)", "de vergelijkbaarheid",
        [_bewijsrij(v) for v in treffers[:5]], len(treffers))]


def vraag_debiet(vestiging: dict, context: dict) -> list[dict]:
    """Een concentratie-eis zonder debiet laat zich niet naar een vracht omrekenen."""
    vs = _voorschriften(vestiging)
    heeft_debiet = any((v.get("parameter") or "").strip().lower() == "debiet" for v in vs)
    concentraties = [v for v in vs if (v.get("eenheid") or "").strip().lower()
                     in ("milligram per liter", "microgram per liter")]
    if heeft_debiet or not concentraties:
        return []
    return [_vraag(
        "debiet_ontbreekt",
        "Wat is het vergunde of feitelijke lozingsdebiet op dit lozingspunt?",
        ("Deze vergunning begrenst concentraties maar draagt geen debietvoorschrift. Zonder "
         "debiet is er geen vracht, en dus ook geen bijdrage die met andere lozingen te "
         "vergelijken valt."),
        "vergunninghouder, via het bevoegd gezag", "de vracht",
        [_bewijsrij(v) for v in concentraties[:3]], len(concentraties))]


def vraag_stofidentiteit(vestiging: dict, context: dict) -> list[dict]:
    """Een naam zonder geldige code is geen sleutel."""
    vs = _voorschriften(vestiging)
    onbekend = [v for v in vs if "aquo" in v and v.get("aquo") is None]
    vervallen = [v for v in vs if (v.get("aquo_status") or "").strip().lower() == "vervallen"]
    treffers = onbekend + vervallen
    if not treffers:
        return []
    namen = sorted({(v.get("parameter") or "").strip() for v in treffers})[:4]
    return [_vraag(
        "stofidentiteit",
        f"Welke stof is hier precies bedoeld: {', '.join(namen)}?",
        ("De vergunning noemt een Nederlandse naam zonder geldige Aquo-code of CAS-nummer. "
         "Koppelen aan een meting gaat dan op naamvergelijking, en dat is geen identiteit."),
        "bevoegd gezag, met de Aquo-beheerder (IHW)", "de vergelijkbaarheid",
        [_bewijsrij(v) for v in treffers[:5]], len(treffers))]


def vraag_document(vestiging: dict, context: dict) -> list[dict]:
    """Het besluit zelf is in dit register niet op te halen."""
    url = (vestiging.get("url") or "").strip()
    if url:
        return [_vraag(
            "document_onbereikbaar",
            "Waar is de volledige tekst van dit besluit, inclusief bijlagen en wijzigingen?",
            ("Het register verwijst naar een pdf bij RIWA-Maas, maar die links geven alle 61 "
             "een HTTP 404 — de documenten zijn verplaatst. Een registerregel is geen "
             "vergunning: voorwaarden, uitzonderingen en meetvoorschriften staan in de tekst."),
            "bevoegd gezag (archief/bekendmaking)", "de herleidbaarheid",
            [{"url": url, "status": "404 op 2026-11-29"}], 1)]
    return [_vraag(
        "document_ontbreekt",
        "Welk besluit hoort bij deze registerregel?",
        "Zonder verwijzing naar het besluit is geen enkele grenswaarde hier te verifiëren.",
        "bevoegd gezag (archief/bekendmaking)", "de herleidbaarheid", [], 1)]


def vraag_kenmerk(vestiging: dict, context: dict) -> list[dict]:
    """Zonder kenmerk is de vergunning niet te identificeren, alleen de locatie."""
    if (vestiging.get("kenmerk") or "").strip():
        return []
    return [_vraag(
        "kenmerk_ontbreekt",
        "Onder welk kenmerk is deze lozing vergund?",
        ("Deze registerregel draagt geen vergunningkenmerk; hij is alleen op locatiecode te "
         "vinden. Acht van de 69 locatiecodes dekken twee verschillende vergunningen, dus de "
         "locatie alleen is geen identiteit."),
        "bronhouder van het register (Schone Maaswaterketen)", "de herleidbaarheid",
        [{"locatiecode": vestiging.get("locatiecode")}], 1)]


def vraag_waterlichaam(vestiging: dict, context: dict) -> list[dict]:
    """Het waterlichaam staat nooit in de bron en wordt uit de coördinaat afgeleid."""
    if context.get("waterlichaam"):
        return []
    return [_vraag(
        "waterlichaam_onbekend",
        "Op welk KRW-waterlichaam loost dit lozingspunt?",
        ("De Atlas draagt dat veld niet en de opzoeking op de coördinaat van het voorschrift "
         "leverde hier niets op. Zonder waterlichaam is niet te bepalen of deze lozing "
         "bovenstrooms van een meetpunt ligt, en valt zij buiten elke toerekening."),
        "waterbeheerder (RWS of waterschap)", "de volledigheid van het beeld", [], 1)]


def vraag_indirecte_route(vestiging: dict, context: dict) -> list[dict]:
    """Het register gaat alleen over directe lozingen; de andere route is per definitie blind."""
    return [_vraag(
        "indirecte_route",
        "Loost dit bedrijf daarnaast via het riool op een rioolwaterzuivering?",
        ("Dit register bevat uitsluitend directe lozingen. De zeven zuiveringen erin begrenzen "
         "samen vijf bulkgrootheden — geen metaal, geen PFAS, geen zeer zorgwekkende stof — "
         "dus een indirecte route is hier niet zichtbaar en ook niet uit te sluiten."),
        "omgevingsdienst / gemeente (bevoegd gezag indirecte lozing)",
        "de volledigheid van het beeld", [], 1)]


def vraag_meetperiode(vestiging: dict, context: dict) -> list[dict]:
    """Een maximumwaarde en een jaargemiddelde zijn niet dezelfde eis."""
    vs = _voorschriften(vestiging)
    zonder = [v for v in vs if not (v.get("bewerkingsmethode") or "").strip()]
    if not zonder:
        return []
    return [_vraag(
        "meetperiode_onbekend",
        "Over welke periode en met welke bewerking geldt deze grenswaarde?",
        ("Zonder bewerkingsmethode is niet te zeggen of een getal een momentane maximumwaarde "
         "is of een voortschrijdend gemiddelde. Een steekmonster boven een daggemiddelde is "
         "geen overschrijding van dat daggemiddelde."),
        "bevoegd gezag (vergunningverlener)", "de vergelijkbaarheid",
        [_bewijsrij(v) for v in zonder[:3]], len(zonder))]


# -- De vier regels uit het datakwaliteitsonderzoek ------------------------------------------
#
# Deze vier dragen geen eigen oordeel maar **kwalificeren het bewijs** onder een signaal. Zij
# komen uit de kennis die op 5 december 2026 aan de `signaalsteller` is toegevoegd (zie
# `toezicht/config/agents.yaml`, sleutel `kennis`) -- de enige agent die regels toepast én met
# opzet geen taalmodel draagt, want of een getal een meting is mag nooit worden "beoordeeld".
#
# `tests/test_vthagent_kennis.py` legt elke regel hieronder naast die configuratie: staat een
# regel niet in `toegepast_in`, of bestaat de genoemde functie niet, dan valt de suite om.

#: De agent wiens kennis deze vier regels uitvoeren. Eén constante, zodat de herkomst niet per
#: regel kan afwijken van wat er in `agents.yaml` staat.
KENNISAGENT = "signaalsteller"

#: Welke vraagregel op welke kennisregel van die agent rust. Een vraagregel die hier niet
#: in staat is er een van de tien die er vanaf het begin waren.
#:
#: Dit is een **tweede** vermelding naast de `_kennis(...)`-aanroep in de regel zelf, en dat is
#: met opzet: `/vth-config` moet de verbinding kunnen tonen zonder elke regel te hoeven
#: uitvoeren (daar is een vestiging mét context voor nodig). Twee vermeldingen kunnen uit de pas
#: lopen, dus `tests/test_vthagent_kennis.py` leest de broncode van elke regel en eist dat de
#: twee precies samenvallen -- in beide richtingen.
KENNISREGEL_PER_VRAAG = {
    "vraag_meting_is_grens": "meting_of_grens",
    "vraag_oordeel_op_conventie": "toetsconventie",
    "vraag_marge_binnen_ruis": "marge_binnen_de_ruis",
    "vraag_watertype": "watertype",
}


def _kennis(regel_id: str) -> dict:
    return {"agent": KENNISAGENT, "regel": regel_id,
            "bron": "docs/datakwaliteitsdossier-maas.md",
            "toegevoegd": "2026-12-05"}


def _overschrijdingen_hier(vestiging: dict, context: dict) -> list[dict]:
    """De overschrijdingen die bij het waterlichaam van déze vestiging horen."""
    owl = context.get("waterlichaam")
    if not owl:
        return []
    return [o for o in (context.get("overschrijdingen") or [])
            if o.get("waterlichaam") == owl]


def vraag_meting_is_grens(vestiging: dict, context: dict) -> list[dict]:
    """Rust een signaal op een reeks waarin de stof nooit is aangetroffen?

    Dan zegt het getal iets over de detectiegrens van het laboratorium en niets over het water.
    Dit lab meldde 31 van zulke "overschrijdingen" voordat deze kennis er was.
    """
    # **Niet uit `overschrijdingen` lezen.** Sinds de toetsconventie krijgen deze gevallen
    # terecht geen oordeel meer en vallen zij dus uit die lijst; een regel die daar kijkt kan
    # nooit vuren. Zij staan in `context["niet_toetsbaar"]`.
    owl = context.get("waterlichaam")
    treffers = [o for o in (context.get("niet_toetsbaar") or [])
                if owl and o.get("waterlichaam") == owl]
    if not treffers:
        return []
    stoffen = sorted({o.get("stof_naam") or o.get("stof") for o in treffers})
    return [_vraag(
        "meting_is_rapportagegrens",
        (f"Voor {', '.join(stoffen)} ligt de rapportagegrens boven de norm. Kan het "
         "laboratorium lager meten, of is dit de grens van de methode?"),
        ("Er is in geen enkele meting iets aangetroffen, en de detectiegrens ligt zelfs na "
         "toepassing van de toetsconventie boven de norm. Of de norm gehaald wordt is met dit "
         "meetnet niet vast te stellen — in geen van beide richtingen."),
        "de beheerder van het meetnet (Rijkswaterstaat)", "de geldende norm",
        [{"parameter": o.get("stof_naam"), "waarde": o.get("rapportagegrens"),
          "eenheid": o.get("eenheid"),
          "hoedanigheid": f"rapportagegrens boven de norm van {o.get('norm')} "
                          f"{o.get('eenheid')}; {o.get('n')} metingen, geen detectie"}
         for o in treffers[:3]], len(treffers),
        _kennis("meting_of_grens"))]


def vraag_oordeel_op_conventie(vestiging: dict, context: dict) -> list[dict]:
    """Rust het oordeel op de toetsconventie in plaats van op een meting?"""
    treffers = [o for o in _overschrijdingen_hier(vestiging, context)
                if (o.get("bewijs") or {}).get("herkomst") == "conventie"]
    if not treffers:
        return []
    stoffen = sorted({o.get("stof_naam") or o.get("stof") for o in treffers})
    return [_vraag(
        "oordeel_op_conventie",
        (f"Het oordeel over {', '.join(stoffen)} rust deels op de afspraak dat een "
         "niet-aangetroffen meting voor een halve rapportagegrens meetelt. Is dat hier "
         "aanvaardbaar als onderbouwing?"),
        ("Een deel van de waarnemingen bleef onder de rapportagegrens en telt mee volgens de "
         "conventie die Rijkswaterstaat zelf toepast. Dat is verdedigbaar voor een "
         "toestandsbeeld, maar het is geen gemeten concentratie."),
        "bevoegd gezag (toezichthouder)", "de herleidbaarheid",
        [{"parameter": o.get("stof_naam"), "waarde": o.get("gemeten"),
          "eenheid": o.get("eenheid"),
          "hoedanigheid": f"{(o.get('bewijs') or {}).get('gecensureerd')} van "
                          f"{(o.get('bewijs') or {}).get('n')} onder de grens"}
         for o in treffers[:3]], len(treffers),
        _kennis("toetsconventie"))]


def vraag_marge_binnen_ruis(vestiging: dict, context: dict) -> list[dict]:
    """Is de overschrijding kleiner dan de onzekerheid van haar eigen meetreeks?"""
    treffers = []
    for o in _overschrijdingen_hier(vestiging, context):
        b = o.get("bewijs") or {}
        marge = ((o.get("gemeten") or 0) - (o.get("norm") or 0))
        breedte = b.get("ci_breedte")
        if breedte and 0 < marge < breedte:
            treffers.append((o, marge, breedte))
    if not treffers:
        return []
    stoffen = sorted({o.get("stof_naam") or o.get("stof") for o, _m, _b in treffers})
    return [_vraag(
        "marge_binnen_ruis",
        (f"De overschrijding voor {', '.join(stoffen)} is kleiner dan het "
         "betrouwbaarheidsinterval van de meetreeks zelf. Is er een reeks met meer metingen?"),
        ("Met dertien metingen per jaar is het interval op de mediaan breed, en "
         "opeenvolgende metingen hangen samen — dus het interval is eerder te smal dan te "
         "breed. Een overschrijding binnen die band is met deze reeks niet vast te stellen."),
        "de beheerder van het meetnet (Rijkswaterstaat)", "de vergelijkbaarheid",
        [{"parameter": o.get("stof_naam"), "waarde": o.get("gemeten"),
          "eenheid": o.get("eenheid"),
          "hoedanigheid": f"marge {marge:.4g} tegen interval {breedte:.4g} "
                          f"(n={(o.get('bewijs') or {}).get('n')})"}
         for o, marge, breedte in treffers[:3]], len(treffers),
        _kennis("marge_binnen_de_ruis"))]


def vraag_watertype(vestiging: dict, context: dict) -> list[dict]:
    """Ligt het meetpunt op water waar het toerekeningsmodel niet geldt?"""
    # Het watertype hoort bij het **waterlichaam** en niet bij de losse overschrijding; de
    # meetpunten die hier meetellen liggen per definitie op het waterlichaam van deze
    # vestiging (zie `_overschrijdingen_hier`). Eén opzoeking dus, in de context.
    watertype = context.get("watertype")
    if watertype not in GETIJDE_WATERTYPEN:
        return []
    van_hier = _overschrijdingen_hier(vestiging, context)
    punten = sorted({o.get("meetpunt") for o in van_hier if o.get("meetpunt")})
    if not punten:
        return []
    return [_vraag(
        "meetpunt_getijdenwater",
        (f"Het bewijs komt van {', '.join(punten)}, op "
         f"{'overgangswater' if watertype == 'O2b' else 'zoet getijdenwater'} "
         f"({watertype}). Is "
         "een toerekening aan een lozing bovenstrooms daar te onderbouwen?"),
        ("Het model deelt een vergunde vracht door de jaarafvoer van het waterlichaam. Op "
         "getijdenwater is die grootheid niet eenduidig; bij de Haringvlietsluis ligt chloride "
         "op 87 mg/l, boven zowel de Maas als de Rijn, dus er mengt een zoute bron bij."),
        "waterbeheerder (hydrologie)", "de vergelijkbaarheid",
        [{"parameter": o.get("stof_naam"), "waarde": o.get("gemeten"),
          "eenheid": o.get("eenheid"), "hoedanigheid": watertype}
         for o in van_hier][:3],
        len(punten), _kennis("watertype"))]


#: De regels in vaste volgorde. Eén lijst, zodat `informatievragen()` nooit een regel kan
#: overslaan die wel in de tests staat.
VRAAGREGELS = (
    vraag_vervangend_besluit,
    vraag_fractie,
    vraag_einddatum,
    vraag_meetperiode,
    vraag_debiet,
    vraag_stofidentiteit,
    vraag_kenmerk,
    vraag_document,
    vraag_waterlichaam,
    vraag_indirecte_route,
    # De vier uit het datakwaliteitsonderzoek; zij kwalificeren het bewijs onder een signaal.
    vraag_meting_is_grens,
    vraag_oordeel_op_conventie,
    vraag_marge_binnen_ruis,
    vraag_watertype,
)


def informatievragen(vestiging: dict, context: dict | None = None) -> list[dict]:
    """Alle openstaande vragen bij deze vergunning, gerangschikt op wat zij blokkeren.

    De rangschikking komt uit `BLOKKADES` en daarbinnen uit de omvang. Dat is dezelfde logica
    als `toezicht.dossier` voor signalen gebruikt, en met opzet: een lezer die beide pagina's
    kent, leest ze op dezelfde manier.
    """
    ctx = context or {}
    uit: list[dict] = []
    for regel in VRAAGREGELS:
        uit.extend(regel(vestiging, ctx))
    return sorted(uit, key=lambda v: (BLOKKADES.index(v["blokkeert"]), -v["omvang"], v["id"]))
