"""Het bronnenregister uit het MAAS-VTH-pakket, als doorverwijzing bij een vraag die hier
niet te beantwoorden is.

**Waarom dit bestaat.** Het overdrachtspakket noemt 42 bronnen; dit lab heeft er een handvol
aangesloten. Een vraag die in het domein van zo'n niet-aangesloten bron valt kreeg daardoor
stilte — en stilte is hier niet van "er is niets" te onderscheiden. Terwijl het antwoord dat de
agent wél kan geven bruikbaar is: *"dit hoort bij de ABM van het IPLO, prioriteit P0, open
toegankelijk, hier niet aangesloten."* Dat is precies wat het acceptatiedocument van het pakket
vraagt — rapporteer welke bronnen werken en welke nog niet.

**De trefwoorden komen uit het register zelf.** Niet met de hand per bron verzonnen, maar uit de
kolommen `bron`, `informatie` en `ontsluiting`: dat zijn al de woorden waarmee de opsteller de
bron beschreef. Een eigen trefwoordenlijst zou een tweede waarheid naast het register zetten die
er stil van afdrijft.

**Aangesloten of niet is een feit over dit lab, niet over de bron.** `AANGESLOTEN` koppelt een
bron-id aan het vermogen dat haar werkelijk bevraagt; staat een id daar niet in, dan is de bron
bekend maar niet bekabeld, en zegt de doorverwijzing dat met zoveel woorden.
"""
import csv
import re
import unicodedata
from pathlib import Path

#: Bron-id uit het register → het vermogen in deze chat dat die bron werkelijk bevraagt. Alles
#: wat hier niet staat is bekend maar niet aangesloten; `/vth-config` toont dat onderscheid.
AANGESLOTEN = {
    "ATLAS": "vergunning",
    "AQUO": "stof",
    "KRW": "norm",
    "RWS-WATER": "meting",
    "DSO": "regels",
}

#: Woorden die in bijna elke bronbeschrijving voorkomen en dus niets onderscheiden. Zonder deze
#: lijst matcht "water" op de halve tabel en is elke doorverwijzing even relevant.
_STOPWOORDEN = {
    "water", "data", "en", "van", "de", "het", "een", "per", "voor", "api", "open", "website",
    "download", "nederland", "nederlandse", "gegevens", "informatie", "bron", "bronnen",
    "publicaties", "documenten", "kandidaat", "bevestigd", "gevonden", "getest", "niet",
    "nader", "verifieren", "verificatie", "delen", "dataset", "datasets", "service",
    "services", "portaal", "register", "registratie", "systemen", "nog",
}


#: Afkortingen die in dit vakgebied gangbaar zijn maar in het register voluit staan (of
#: andersom). Dit is de enige plek waar trefwoorden níet uit het register zelf komen, en dus
#: een expliciete labkeuze: zonder deze tabel vindt "BBT" de BREF-bron niet, want die heet daar
#: "beste beschikbare technieken". Klein en controleerbaar gehouden; elke regel is een
#: vakterm en zijn voluitvorm, geen interpretatie.
SYNONIEMEN = {
    "bbt": ("beste", "beschikbare", "technieken"),
    "bat": ("beste", "beschikbare", "technieken"),
    "bref": ("beste", "beschikbare", "technieken"),
    "zzs": ("zorgwekkende", "stoffen"),
    "krw": ("kaderrichtlijn", "toestand", "waterlichaam"),
    "rwzi": ("rwzi", "waterketen", "zuivering"),
    "abm": ("waterbezwaarlijkheid",),
    "waterschap": ("waterschappen", "beheergebied"),
    "waterschappen": ("beheergebied",),
    "omgevingswet": ("regels", "activiteiten", "werkingsgebieden", "landelijk", "recht"),
    "jurisprudentie": ("jurisprudentie",),
    "uitspraak": ("jurisprudentie",),
    "drinkwater": ("drinkwaterkwaliteit",),
    "grondwater": ("grondwater",),
    "bodem": ("bodem",),
    "afval": ("afvalstromen",),
    "seveso": ("seveso",),
    "inspectie": ("inspectiegegevens",),
}


def _normaliseer(tekst: str) -> str:
    plat = unicodedata.normalize("NFKD", (tekst or "").lower())
    return "".join(c for c in plat if not unicodedata.combining(c))


def _termen(rij: dict) -> set[str]:
    """De onderscheidende woorden van één bron, uit haar eigen kolommen."""
    ruw = " ".join(str(rij.get(k) or "")
                   for k in ("bron", "informatie", "ontsluiting", "houder"))
    # Drie letters en niet vier: de bron die "ZZS Navigator" heet verloor anders haar eigen
    # kenmerkende woord, en de vraag "wat is een ZZS" vond daardoor de RIVM-navigator niet.
    woorden = {w for w in re.split(r"[^\w]+", _normaliseer(ruw)) if len(w) >= 3}
    return woorden - _STOPWOORDEN


def laad(pad) -> list[dict]:
    """Het register als lijst. Ontbreekt het bestand, dan een lege lijst — de aanroeper meldt
    dat; een doorverwijzing is een extra, nooit een voorwaarde om te kunnen antwoorden."""
    p = Path(str(pad))
    if not p.exists():
        return []
    # `utf-8-sig`: het bestand begint met een BOM, en zonder dit staat die in de eerste
    # kolomnaam ("﻿id") waardoor elke opzoeking op `id` stil faalt.
    with p.open(encoding="utf-8-sig", newline="") as f:
        rijen = list(csv.DictReader(f, delimiter=";"))
    uit = []
    for r in rijen:
        if not (r.get("id") or "").strip():
            continue
        uit.append({**{k: (v or "").strip() for k, v in r.items()},
                    "aangesloten_als": AANGESLOTEN.get(r["id"].strip())})
    return uit


def doorverwijzing(vraag: str, register: list[dict], maximaal: int = 4) -> list[dict]:
    """De bronnen uit het register die bij deze vraag horen, best passend eerst.

    Scoort op het aantal onderscheidende woorden uit de bronbeschrijving dat in de vraag
    voorkomt. Geen treffer betekent geen doorverwijzing — een willekeurige bron noemen is
    erger dan toegeven dat je het niet weet.
    """
    plat = _normaliseer(vraag)
    woorden = {w for w in re.split(r"[^\w]+", plat) if len(w) >= 3}
    # Een afkorting uit de vraag telt als haar voluitvorm mee, en andersom: anders vindt "BBT"
    # de BREF-bron niet en "waterschappen" de beheergebieden niet.
    for w in list(woorden):
        woorden.update(SYNONIEMEN.get(w, ()))
    gescoord = []
    for rij in register:
        raak = woorden & _termen(rij)
        if not raak:
            continue
        gescoord.append({
            "id": rij["id"], "bron": rij["bron"], "houder": rij["houder"],
            "url": rij["url"] or None, "prioriteit": rij["prioriteit"],
            "toegang": rij["toegang"], "informatie": rij["informatie"],
            "aandachtspunt": rij["aandachtspunt"] or None,
            "aangesloten_als": rij["aangesloten_als"],
            "raakvlak": sorted(raak),
        })
    # Meer rakende woorden eerst, dan prioriteit (P0 vóór P2), dan alfabetisch — zodat de
    # volgorde reproduceerbaar is en niet van de rijvolgorde in het bestand afhangt.
    gescoord.sort(key=lambda b: (-len(b["raakvlak"]), b["prioriteit"], b["id"]))
    return gescoord[:maximaal]


def telling(register: list[dict]) -> dict:
    return {
        "bronnen": len(register),
        "aangesloten": sum(1 for r in register if r["aangesloten_als"]),
        "open": sum(1 for r in register if r["toegang"].startswith("open")),
        "restricted": sum(1 for r in register if r["toegang"] == "restricted"),
        "p0": sum(1 for r in register if r["prioriteit"] == "P0"),
    }
