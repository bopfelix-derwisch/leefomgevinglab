"""Geldt dit voorschrift vandaag nog?

**Waarom dit een eigen module is.** Dit lab heeft tot 2026-11-29 volgehouden dat de Atlas geen
geldigheidsperiode per voorschrift kent — in `lozingsmodel.py`, op `/onderwater`, op
`/kwaliteit` en in CLAUDE.md. Dat was onwaar: de bron draagt `Begin_datum_geldig` (771 van de
782 rijen) en `Eind_datum_geldig` (162), en de connector vroeg die velden simpelweg niet op.
Gevolg: **116 voorschriften over 6 vergunningen waren op 2026-11-29 verlopen** en telden toch
mee in de vergunde vracht, inclusief zes zink- en vijf stikstofregels.

**De duurste consequentie zit niet in het aantal maar in de aanscherping.** Sitech
(`2019-Z4532`) schrijft per stof een reeks in de tijd: ampa 120 µg/l tot eind 2021, 85 µg/l in
2022, **10 µg/l** vanaf 2023. Zonder geldigheid is dat "één stof met meerdere grenswaarden" en
nam `atlas_register` er het maximum van — de ruimste én oudste waarde, hier een factor twaalf
te hoog. Met geldigheid blijft er per moment één over en is het maximum weer wat het hoort te
zijn: de bovengrens van wat vandaag mag.

**Vier uitkomsten, en 'onbekend' is er met opzet één van.** Een voorschrift zonder einddatum is
niet verlopen maar ook niet aantoonbaar geldig; 620 van de 782 rijen zitten in die categorie.
Ze meetellen is de enige werkbare keuze — anders valt vier vijfde van het register weg — maar
dat is een aanname en geen vaststelling, en zij hoort dus als eigen status zichtbaar te zijn in
plaats van samen te vallen met `geldig`.
"""
from datetime import date

#: De vier uitkomsten van `status()`. `onbekend` telt mee in de vracht, de andere twee niet.
GELDIG = "geldig"
VERLOPEN = "verlopen"
NOG_NIET = "nog_niet"
ONBEKEND = "onbekend"

STATUSSEN = (GELDIG, VERLOPEN, NOG_NIET, ONBEKEND)

#: Welke statussen meetellen als "dit voorschrift bindt vandaag". `onbekend` zit erbij omdat een
#: ontbrekende einddatum in deze bron de regel is en niet de uitzondering; zie moduletekst.
TELT_MEE = frozenset({GELDIG, ONBEKEND})

REDEN = {
    GELDIG: "geldig op de peildatum volgens de begin- en einddatum in de bron",
    VERLOPEN: "de einddatum in de bron ligt vóór de peildatum",
    NOG_NIET: "de begindatum in de bron ligt ná de peildatum",
    ONBEKEND: "de bron geeft geen einddatum, dus geldigheid is aangenomen en niet vastgesteld",
}


def _als_datum(s) -> date | None:
    """`"2025-06-01"` → `date`. Alles wat daar niet op lijkt wordt `None`, niet een uitzondering:
    een onleesbare datum mag een voorschrift niet uit het register laten vallen."""
    if not s:
        return None
    try:
        jaar, maand, dag = (int(d) for d in str(s).split("-"))
        return date(jaar, maand, dag)
    except (ValueError, TypeError):
        return None


def status(voorschrift: dict, op: date) -> str:
    """De geldigheid van één voorschrift op peildatum `op`.

    Leest **alleen** de voorschriftvelden (`geldig_van`/`geldig_tot`), niet de vergunningvelden
    eromheen. Die twee lopen op 81 rijen uiteen, en dan is de nauwste de juiste: een vergunning
    die tot eind 2027 loopt zegt niets over een grenswaarde die eind 2021 is vervangen.
    """
    begin = _als_datum(voorschrift.get("geldig_van"))
    eind = _als_datum(voorschrift.get("geldig_tot"))
    if eind is not None and eind < op:
        return VERLOPEN
    if begin is not None and begin > op:
        return NOG_NIET
    if eind is None:
        return ONBEKEND
    return GELDIG


def geldt_op(voorschrift: dict, op: date) -> bool:
    """Telt dit voorschrift mee in een som over peildatum `op`?"""
    return status(voorschrift, op) in TELT_MEE


def splits(voorschriften: list[dict], op: date) -> tuple[list[dict], list[dict]]:
    """`(meetellend, buiten)` — het tweede is nooit stilzwijgend weg: elke overgeslagen regel
    krijgt van de aanroeper een reden mee, afgeleid uit `status()`."""
    mee, buiten = [], []
    for v in voorschriften:
        (mee if geldt_op(v, op) else buiten).append(v)
    return mee, buiten


def telling(voorschriften: list[dict], op: date) -> dict:
    """Hoeveel voorschriften er per status staan — voor een pagina die wil laten zien dat
    'geldig' hier grotendeels 'geen einddatum' betekent."""
    uit = {s: 0 for s in STATUSSEN}
    for v in voorschriften:
        uit[status(v, op)] += 1
    return uit
