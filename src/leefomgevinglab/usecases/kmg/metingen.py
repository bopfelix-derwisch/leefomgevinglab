"""De verdichte meetset lezen en bevragen.

De set komt uit `scripts/13_fetch_wkp_metingen.py` en is een momentopname: er bestaat geen
machine-ingang bij het Waterkwaliteitsportaal. Ontbreekt het bestand, dan geeft `laad()` een
lege set met een reden in plaats van een exception — de pagina kan dan nog steeds de andere
twee lagen tonen en zeggen waarom de derde ontbreekt.
"""
import json
from pathlib import Path

from . import lozingsmodel


def laad(pad: str) -> dict:
    p = Path(pad)
    if not p.exists():
        return {"beschikbaar": False, "punten": [], "meetjaar": None, "bron": None,
                "opgehaald_op": None, "telling": {},
                "reden": f"geen meetset gevonden op {pad}; haal hem op met "
                         "scripts/13_fetch_wkp_metingen.py"}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        # Een half geschreven of anderszins onleesbaar bestand is voor een bezoeker niet te
        # onderscheiden van een ontbrekend bestand, maar de reden wél — dat scheelt tussen
        # "download ontbreekt" en "download overdoen".
        return {"beschikbaar": False, "punten": [], "meetjaar": None, "bron": None,
                "opgehaald_op": None, "telling": {},
                "reden": f"meetset op {pad} is onleesbaar ({exc}); haal hem opnieuw op met "
                         "scripts/13_fetch_wkp_metingen.py"}
    # beschikbaar/reden zijn namen die metingen.py zelf bezet; het verdichtingsscript levert ze
    # vandaag niet, maar mag ze in een latere versie niet stilzwijgend gaan overschrijven.
    d["beschikbaar"] = True
    d.setdefault("reden", "")
    # Elke reeks krijgt de hoedanigheid er in leesbare vorm bij, hier en niet bij de aanroepers.
    #
    # De Aquo-omschrijving van `NVT` is letterlijk "Niet van toepassing" en 6791 van de 8666
    # reeksen dragen die code. Naast een stofnaam leest dat als "deze stof is niet van
    # toepassing", terwijl het zegt dat er géén fractie is opgegeven — de meting gaat over de
    # stof als zodanig. Met drie stoffen in de set viel die rariteit niet op; met 105 was het
    # de meest voorkomende tekst op `/kmg`.
    #
    # **Bij de bron en niet bij de aanroeper**, want er zijn er drie: `/kmg` via `service.beeld`,
    # `/maaskaart` via de voorberekende momentopname en `/toezicht` via `toezicht.context`. Elk
    # hun eigen vertaling geven is precies hoe twee pagina's ooit een ander label voor dezelfde
    # reeks gingen tonen. De brontekst blijft staan in `hoedanigheid_naam` én in `uitleg.bron`.
    for q in d.get("punten") or []:
        for s in q.get("stoffen") or []:
            s["hoedanigheid_uitleg"] = lozingsmodel.hoedanigheid_leesbaar(
                s.get("hoedanigheid"), s.get("hoedanigheid_naam"))
    return d


def punten(set_: dict, waterlichamen: list[str] | None = None) -> list[dict]:
    """De meetpunten, eventueel beperkt tot een lijst waterlichamen."""
    alle = set_.get("punten") or []
    if waterlichamen is None:
        return list(alle)
    toegestaan = set(waterlichamen)
    return [p for p in alle if p.get("waterlichaam") in toegestaan]


def punt(set_: dict, code: str) -> dict:
    """Eén meetpunt; KeyError bij een onbekende code — luid falen."""
    for p in set_.get("punten") or []:
        if p["code"] == code:
            return p
    raise KeyError(code)


def laad_codes(pad: str) -> dict:
    """De verzameling Aquo-codes die ergens op de bekende meetpunten voorkomt (`scripts/
    21_fetch_wkp_gemeten_codes.py`) — voor `toezicht.signalen.regel_geen_onafhankelijke_meting`
    (`context["gemeten_codes"]`). Dit is iets anders dan `laad()` hierboven: dat bestand draagt
    de **waarden** van de stoffen die `scripts/13` verdicht heeft (sinds 4 december 2026 zijn dat
    er 105, afgeleid met de regel in `stoffenkeuze.py`, daarvoor drie); dit bestand draagt alleen
    *welke* codes ergens voorkomen, over het hele meetnet dat dit lab kent. Zacht falen, net als
    `laad()`."""
    p = Path(pad)
    if not p.exists():
        return {"beschikbaar": False, "codes": [],
                "reden": f"geen gemeten-codes gevonden op {pad}; haal ze op met "
                         "scripts/21_fetch_wkp_gemeten_codes.py"}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return {"beschikbaar": False, "codes": [],
                "reden": f"de gemeten-codes op {pad} zijn onleesbaar ({exc})"}
    d["beschikbaar"] = True
    d.setdefault("codes", [])
    return d


def codes_set(d: dict) -> set[str]:
    """`laad_codes()`'s uitkomst als platte set, voor `context["gemeten_codes"]`."""
    return set(d.get("codes") or [])
