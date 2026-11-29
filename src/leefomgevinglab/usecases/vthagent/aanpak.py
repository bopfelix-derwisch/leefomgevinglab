"""De voorgestelde toezichtsaanpak — en de volgorde ís het advies.

**De kern van deze module is één regel: papier vóór bron vóór veld.** Je bemonstert niet tegen
een grenswaarde waarvan niet vaststaat dat zij vandaag bindt. Bij drie van de 69 vergunningen
in het Maasregister is élke grenswaarde verlopen; een inspectie daarop zou toetsen aan iets wat
niet meer geldt, en de uitkomst — welke kant hij ook op valt — is dan onbruikbaar.

Die volgorde wordt niet beweerd maar afgedwongen: `aanpak()` plaatst elke stap in een band
(`papier`, `bron`, `veld`, `review`) en nummert in bandvolgorde. Een test valt om zodra een
veldstap vóór een openstaande papierstap over dezelfde vergunning komt te staan.

**Wat de agent níet adviseert staat er ook**, in `onthouden`. Dat is geen bescheidenheid maar
het product: het acceptatiecriterium uit het overdrachtspakket eist onthouding bij ontbrekend
bewijs, en onthouding die je niet opschrijft is niet van vergeten te onderscheiden. Geen enkele
stap is een sanctie, een handhavingsbesluit of een oordeel over een persoon; elke stap draagt
de rol die erover gaat, en de laatste stap is altijd de menselijke review.
"""
from datetime import date

from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid

#: De banden in werkvolgorde. `aanpak()` nummert hieruit, dus dit tupel is de enige plek waar
#: de volgorde van het werk staat.
BANDEN = ("papier", "bron", "veld", "review")

BAND_UITLEG = {
    "papier": "vaststellen wat er geldt, voordat er iets gemeten wordt",
    "bron": "ontbrekende gegevens opvragen bij wie ze heeft",
    "veld": "pas hier gaat er iemand kijken of meten",
    "review": "een mens besluit wat hiermee gebeurt",
}


def _stap(id_: str, band: str, wat: str, waarom: str, wie: str, levert: str,
          volgt_uit: list[str]) -> dict:
    if band not in BANDEN:
        raise ValueError(f"onbekende band {band!r}; kies uit {BANDEN}")
    return {"id": id_, "band": band, "wat": wat, "waarom": waarom, "wie": wie,
            "levert": levert, "volgt_uit": sorted(volgt_uit)}


def _vraag_ids(vragen: list[dict]) -> set[str]:
    return {v["id"] for v in vragen}


def _signaal_ids(signalen: list[dict]) -> set[str]:
    return {s.get("regel") for s in signalen}


def _geldende_voorschriften(vestiging: dict, peil: date) -> list[dict]:
    return [v for v in (vestiging.get("voorschriften") or [])
            if geldigheid.geldt_op(v, peil)]


def aanpak(vestiging: dict, vragen: list[dict], signalen: list[dict],
           context: dict | None = None) -> dict:
    """De stappen, de onthoudingen en de reden waarom de volgorde zo is.

    Leest alleen wat er al afgeleid is — de vragen uit `vragen.py`, de signalen uit
    `toezicht/signalen.py` en de vergunning zelf. Geen netwerk, geen taalmodel: deze aanpak moet
    te herleiden zijn tot de regel die hem opriep, net als het signaal dat eraan ten grondslag
    ligt.
    """
    ctx = context or {}
    peil = ctx.get("peildatum") or date.today()
    vids, sids = _vraag_ids(vragen), _signaal_ids(signalen)
    geldend = _geldende_voorschriften(vestiging, peil)
    alles_verlopen = bool(vestiging.get("voorschriften")) and not geldend

    stappen: list[dict] = []
    onthouden: list[dict] = []

    # -- papier ---------------------------------------------------------------------------
    if "vervangend_besluit" in vids:
        stappen.append(_stap(
            "norm_vaststellen", "papier",
            "Stel vast welke grenswaarden vandaag binden en of er een vervangend besluit is.",
            ("De einddatum van een of meer voorschriften is gepasseerd. Zolang onduidelijk is "
             "wat ervoor in de plaats is gekomen, is er geen eis om aan te toetsen."),
            "vergunningverlener bij het bevoegd gezag",
            "een actuele, toetsbare set voorschriften", ["vervangend_besluit"]))
    if "fractie_onbepaald" in vids:
        stappen.append(_stap(
            "fractie_vastleggen", "papier",
            "Leg vast of de grenswaarde de totale of de opgeloste fractie begrenst.",
            ("Zonder dat antwoord zijn de vergunde en de gemeten waarde niet dezelfde "
             "grootheid, en is elke vergelijking — ook een gunstige — betekenisloos."),
            "vergunningverlener bij het bevoegd gezag",
            "een vergunde waarde die met een KRW-meting te vergelijken is", ["fractie_onbepaald"]))
    if "meetperiode_onbekend" in vids:
        stappen.append(_stap(
            "meetcondities_vastleggen", "papier",
            "Leg per grenswaarde de meetperiode en bewerkingswijze vast.",
            ("Een steekmonster boven een daggemiddelde is geen overschrijding van dat "
             "daggemiddelde. Zonder meetconditie is een afwijking niet vast te stellen en een "
             "inspectie niet te plannen."),
            "vergunningverlener bij het bevoegd gezag",
            "een toetsbare vergelijking tussen monster en eis", ["meetperiode_onbekend"]))
    if vids & {"document_onbereikbaar", "document_ontbreekt", "kenmerk_ontbreekt"}:
        stappen.append(_stap(
            "dossier_compleet_maken", "papier",
            "Haal het volledige besluit op, inclusief bijlagen en latere wijzigingen.",
            ("Een registerregel is geen vergunning. Uitzonderingen, meetvoorschriften en "
             "maatwerk staan in de tekst, en die is via dit register niet te bereiken."),
            "bevoegd gezag (archief of bekendmaking)",
            "de brontekst waartegen elke bewering te controleren is",
            sorted(vids & {"document_onbereikbaar", "document_ontbreekt", "kenmerk_ontbreekt"})))
    if "stofidentiteit" in vids:
        stappen.append(_stap(
            "stof_identificeren", "papier",
            "Leg per voorschrift de stofidentiteit vast met een geldige code of CAS-nummer.",
            ("De koppeling aan metingen gaat nu op de Nederlandse naam. Een naam is geen "
             "identiteit, en een ingetrokken code is geen sleutel."),
            "bevoegd gezag, met de Aquo-beheerder",
            "een koppeling die te verwerpen is in plaats van te geloven", ["stofidentiteit"]))

    # -- bron -----------------------------------------------------------------------------
    if "debiet_ontbreekt" in vids:
        stappen.append(_stap(
            "debiet_opvragen", "bron",
            "Vraag het lozingsdebiet op, of een recente debietmeting over dezelfde periode.",
            ("Zonder debiet blijft deze lozing een concentratie zonder vracht, en is zij niet "
             "te vergelijken met andere lozingen op hetzelfde water."),
            "vergunninghouder, via het bevoegd gezag",
            "een vracht per jaar die in de gebiedssom meetelt", ["debiet_ontbreekt"]))
    if "geen_onafhankelijke_meting" in sids:
        stappen.append(_stap(
            "zelfrapportage_opvragen", "bron",
            "Vraag de actuele zelfrapportage op voor de stoffen die nergens onafhankelijk "
            "gemeten worden.",
            ("Voor deze stoffen bestaat geen meting buiten de vergunninghouder om. Dat is geen "
             "verwijt maar een gat in het meetnet, en het bepaalt wat een inspectie kan "
             "opleveren."),
            "vergunninghouder, via het bevoegd gezag",
            "een vergelijkingsbasis naast de eigen opgave", ["geen_onafhankelijke_meting"]))
    if "indirecte_route" in vids:
        stappen.append(_stap(
            "indirecte_route_natrekken", "bron",
            "Ga bij de omgevingsdienst na of deze vestiging ook indirect loost.",
            ("Dit register kent alleen directe lozingen. Een indirecte route is hier niet "
             "zichtbaar en daarmee ook niet uit te sluiten."),
            "omgevingsdienst of gemeente",
            "een compleet beeld van de routes naar het water", ["indirecte_route"]))

    # -- veld -----------------------------------------------------------------------------
    blokkerend = sorted(v["id"] for v in vragen if v["blokkeert"] == "de geldende norm")
    if alles_verlopen:
        onthouden.append({
            "wat": "een veldcontrole of bemonstering bij deze vestiging",
            "waarom": ("Geen enkel voorschrift in dit register geldt op de peildatum. Een "
                       "monster zou worden getoetst aan een eis die niet meer bindt, en de "
                       "uitkomst is dan niet te gebruiken — ook niet als zij gunstig is."),
            "eerst": "stap 1"})
    elif blokkerend:
        onthouden.append({
            "wat": "een bemonsteringsplan voor de stoffen waarvan de eis nog niet vaststaat",
            "waarom": ("Er staan nog vragen open die de geldende norm zelf raken "
                       f"({', '.join(blokkerend)}). Een monster nemen voordat die beantwoord "
                       "zijn, levert een getal zonder meetlat op."),
            "eerst": "de papierstappen hierboven"})
    else:
        stappen.append(_stap(
            "bemonsteren", "veld",
            "Plan een bemonstering op het lozingspunt, in de matrix en periode die het "
            "voorschrift voorschrijft.",
            ("De eis staat vast en is te vergelijken met een meting; dit is het punt waarop "
             "veldwerk iets oplevert."),
            "toezichthouder", "een meting die tegen de eis te leggen is", []))
    if "norm_overschreden_bovenstrooms" in sids and not alles_verlopen:
        stappen.append(_stap(
            "lozingspunt_bezoeken", "veld",
            "Bezoek het lozingspunt en vraag naar de eigen cijfers over de laatste periode.",
            ("Benedenstrooms van deze vestiging staat een meting boven de norm. Dat zegt niet "
             "dat zij die veroorzaakt; het zegt dat zij in de keten ligt en dat haar eigen "
             "cijfers de volgende stap zijn."),
            "toezichthouder", "eigen lozingscijfers naast de gebiedsmeting",
            ["norm_overschreden_bovenstrooms"]))

    # -- review ---------------------------------------------------------------------------
    stappen.append(_stap(
        "menselijke_weging", "review",
        "Laat een bevoegd functionaris wegen wat hiermee gebeurt.",
        ("Dit is een concept. De agent stelt geen overtreding vast, adviseert geen sanctie en "
         "bepaalt geen prioritering van personen of bedrijven."),
        "bevoegd gezag", "een besluit dat buiten dit model wordt genomen en vastgelegd", []))

    stappen.sort(key=lambda s: BANDEN.index(s["band"]))
    for nr, s in enumerate(stappen, 1):
        s["nr"] = nr
    return {"stappen": stappen, "onthouden": onthouden, "banden": list(BANDEN),
            "band_uitleg": BAND_UITLEG,
            "volgorde": ("Papier vóór bron vóór veld: een monster is alleen iets waard tegen "
                         "een eis waarvan vaststaat dat zij geldt.")}
