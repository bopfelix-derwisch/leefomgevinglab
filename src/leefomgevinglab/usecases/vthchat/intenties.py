"""Welk vermogen hoort bij deze vraag — deterministisch bepaald, en zichtbaar.

**Waarom geen taalmodel kiest welke tool draait.** Dat is de gangbare oplossing (function
calling), en zij is hier verkeerd om twee redenen. Ten eerste is zij niet navraagbaar: een
gebruiker die een onverwacht antwoord krijgt kan niet zien waaróm de chat langs die weg ging.
Ten tweede faalt zij stil — kiest het model de verkeerde bron, dan komt er een keurig antwoord
uit de verkeerde werkelijkheid, en dat is in een VTH-context het duurste soort fout. Dezelfde
afweging als bij `toezicht/signalen.py`: het model legt uit, het bepaalt niet.

**Meerdere intenties mogen tegelijk vuren.** Een vraag als "wat zegt de ILT over de actualiteit
van vergunningen bij Sappi" raakt zowel de kennisbasis als het register, en dan hoort de chat
beide te tonen in plaats van te kiezen. Vuurt er niets, dan zegt de chat wat zij wél kan — een
lege reactie is in dit domein niet van "er is niets" te onderscheiden.
"""
import re
import unicodedata

#: Woorden die naar het register wijzen. Bewust ruim: liever een registerblok te veel dan een
#: vraag die alleen bij de rapporten belandt terwijl de echte vergunning het antwoord heeft.
_REGISTER = ("vergunning", "voorschrift", "grenswaarde", "lozing", "lozingen", "loost",
             "vestiging", "bedrijf", "bedrijven", "geldig", "verlopen", "vracht", "kenmerk",
             "vergunninghouder", "inspectieplan", "toezicht", "handhaving", "bevoegd gezag")
_GRAAF = ("hoeveel", "welke vergunningen", "hoe vaak", "aantal", "lijst", "alle vergunningen",
          "overzicht", "meeste", "gemiddeld", "welke bedrijven", "hoogste", "laagste",
          "top", "rangschik", "vergelijk")
_KENNISBASIS = ("rli", "ilt", "rekenkamer", "kabinet", "evaluatiecommissie", "advies",
                "rapport", "aanbeveling", "toezicht met vertrouwen", "basis moet op orde",
                "werk aan de winkel", "industriële lozingen", "beleid", "stelsel",
                "actualiteit", "capaciteit", "omgevingsdienst", "omgevingsdiensten",
                "evaluatie", "kamerbrief", "reflectie")
_BEGRIP = ("wat is een", "wat is de", "wat betekent", "definitie", "begrip", "wanneer heet",
           "waar staat", "juridische grondslag", "wettelijke")

#: De vier vermogens die dit lab al had maar waar de chat niet langs ging. Dat was de reden
#: dat acht van de twintig proefvragen geen enkele route kregen: de router kende alleen het
#: register, de graaf, de rapporten en de begrippencatalogus.
_METING = ("gemeten", "meting", "metingen", "meetpunt", "meetwaarde", "concentratie",
           "mediaan", "maximum", "waargenomen", "gehalte", "eijsden", "belfeld",
           "keizersveer", "brakel", "stevensweert", "bovensluis", "haringvliet", "debiet",
           "afvoer")
_NORM = ("norm", "normen", "krw-norm", "grenswaarde voor", "jg-mkn", "mac-mkn", "doel",
         "doelen", "toetsing", "overschrijding", "overschreden", "kaderrichtlijn", "krw")
_STOF = ("cas", "cas-nummer", "aquo", "aquo-code", "stof", "stoffen", "parameter", "zink",
         "pfas", "pfoa", "stikstof", "koper", "nikkel", "lood", "cadmium", "zzs",
         "zeer zorgwekkende", "chemische naam", "somparameter")
_REGELS = ("regel", "regels", "werkingsgebied", "omgevingsplan", "waterschapsverordening",
           "mag ik", "is het toegestaan", "welke regels", "activiteit", "bal", "bkl")


def _normaliseer(tekst: str) -> str:
    """Kleine letters, diakrieten weg. Zonder dat mist 'industriele lozingen' zijn trefwoord
    terwijl 'industriële lozingen' hem wel raakt, en dat verschil mag de route niet bepalen."""
    plat = unicodedata.normalize("NFKD", (tekst or "").lower())
    return "".join(c for c in plat if not unicodedata.combining(c))


def _raakt(vraag: str, termen) -> list[str]:
    """Welke termen voorkomen, op woordgrens. Zonder woordgrens matcht `tel ` in 'tellurium'
    en `ilt` in 'filtratie' — dezelfde valkuil die `toezicht` met de bare Aquo-codes had."""
    plat = _normaliseer(vraag)
    uit = []
    for term in termen:
        patroon = r"\b" + re.escape(_normaliseer(term).strip()) + (
            r"\b" if term.strip() == term else r"")
        if re.search(patroon, plat):
            uit.append(term.strip())
    return uit


def _vestigingstreffer(vraag: str, namen: dict[str, str]) -> tuple[str, str] | None:
    """De vestiging waarnaar de vraag verwijst, op naam of op kenmerk.

    `namen` is `{id: naam}`; de aanroeper levert het register, deze module laadt niets. De
    match gaat op het **langste** betekenisvolle woord uit de naam, niet op de hele naam: in
    de praktijk typt iemand "Sappi" en niet "Sappi Maastricht B.V.". Woorden korter dan vier
    letters en rechtsvormen tellen niet mee, anders matcht "B.V." op het halve register.
    """
    plat = _normaliseer(vraag)
    rechtsvormen = {"b.v.", "bv", "n.v.", "nv", "cv", "vof", "nederland", "services", "chemie"}
    beste = None
    for id_, naam in namen.items():
        woorden = [w for w in re.split(r"[^\w]+", _normaliseer(naam))
                   if len(w) >= 4 and w not in rechtsvormen]
        for w in woorden:
            if re.search(r"\b" + re.escape(w) + r"\b", plat):
                if beste is None or len(w) > len(beste[2]):
                    beste = (id_, naam, w)
    return (beste[0], beste[1]) if beste else None


def bepaal(vraag: str, namen: dict[str, str] | None = None) -> dict:
    """De intenties die deze vraag raakt, met per intentie waarom zij vuurde.

    Geeft altijd een dict met `intenties` (mogelijk leeg) en `vestiging` (mogelijk `None`).
    De aanroeper beslist wat hij daarmee doet; deze functie doet geen netwerk en kent de
    vermogens alleen bij naam.
    """
    treffers = []
    vestiging = _vestigingstreffer(vraag, namen or {})

    woorden_register = _raakt(vraag, _REGISTER)
    if vestiging or woorden_register:
        reden = (f"de vraag noemt {vestiging[1]}" if vestiging
                 else "de vraag gaat over " + ", ".join(woorden_register[:3]))
        treffers.append({"vermogen": "vergunning", "waarom": reden})

    woorden_graaf = _raakt(vraag, _GRAAF)
    if woorden_graaf:
        treffers.append({"vermogen": "graaf",
                         "waarom": "de vraag vraagt om een telling of een lijst over het hele "
                                   "register (" + ", ".join(woorden_graaf[:3]) + ")"})

    woorden_kennis = _raakt(vraag, _KENNISBASIS)
    if woorden_kennis:
        treffers.append({"vermogen": "kennisbasis",
                         "waarom": "de vraag raakt de rapporten (" +
                                   ", ".join(woorden_kennis[:3]) + ")"})

    woorden_meting = _raakt(vraag, _METING)
    if woorden_meting:
        treffers.append({"vermogen": "meting",
                         "waarom": "de vraag gaat over gemeten waarden (" +
                                   ", ".join(woorden_meting[:3]) + ")"})

    woorden_norm = _raakt(vraag, _NORM)
    if woorden_norm:
        treffers.append({"vermogen": "norm",
                         "waarom": "de vraag gaat over een norm of een doel (" +
                                   ", ".join(woorden_norm[:3]) + ")"})

    woorden_stof = _raakt(vraag, _STOF)
    if woorden_stof:
        treffers.append({"vermogen": "stof",
                         "waarom": "de vraag noemt een stof of een stofcode (" +
                                   ", ".join(woorden_stof[:3]) + ")"})

    woorden_regels = _raakt(vraag, _REGELS)
    if woorden_regels:
        treffers.append({"vermogen": "regels",
                         "waarom": "de vraag gaat over wat er op een plek geldt (" +
                                   ", ".join(woorden_regels[:3]) + ")"})

    woorden_begrip = _raakt(vraag, _BEGRIP)
    if woorden_begrip:
        treffers.append({"vermogen": "begrip",
                         "waarom": "de vraag vraagt naar de betekenis van een term"})

    return {"intenties": treffers, "vestiging": vestiging,
            "trefwoorden": {"vergunning": woorden_register, "graaf": woorden_graaf,
                            "kennisbasis": woorden_kennis, "meting": woorden_meting,
                            "norm": woorden_norm, "stof": woorden_stof,
                            "regels": woorden_regels, "begrip": woorden_begrip}}
