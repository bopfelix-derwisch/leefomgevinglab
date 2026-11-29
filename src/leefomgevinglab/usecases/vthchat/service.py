"""De VTH-chat: één vraag, meerdere vermogens, en altijd zichtbaar waarlangs het antwoord liep.

**Deze module doet zelf geen netwerk en leest zelf geen schijf.** Elk vermogen komt binnen als
een geïnjecteerde functie, net als `llm` bij `toezicht.uitleg.waarom` en `vraag.stel`. Dat is
hier geen nettigheid maar noodzaak: anders kan geen enkele test de orkestratie toetsen zonder
de Atlas, de graaf, de vectorindex én de Stelselcatalogus tegelijk op te hebben.

**Een ontbrekend vermogen is een mededeling, geen stilte.** Geeft de aanroeper geen
`haal_graaf` mee, dan staat er bij dat blok dat het vermogen niet beschikbaar was en waarom —
in plaats van dat het antwoord stilzwijgend kleiner wordt. Dat is dezelfde regel waarmee
`dossier()` een ontbrekende contextsleutel in een voorbehoud omzet, en de reden is dezelfde:
een lege uitkomst is niet van "er is niets gevonden" te onderscheiden.

**Het taalmodel schrijft hoogstens de openingszin.** De feiten staan in de blokken, met hun
bron. Komt er geen model, breekt het, of schrijft het iets dat de taalregel overtreedt, dan
blijft de deterministische samenvatting staan. Een chat die zonder model niets meer zegt, heeft
het model in het feitenpad staan, en daar hoort het niet.
"""
from .bronregister import doorverwijzing
from .bronnen import VERMOGENS, vermogen
from .intenties import bepaal

#: Dezelfde drie woorden als `toezicht/signalen.py` en `toezicht/uitleg.py`. Hier opnieuw
#: opgesomd en niet geïmporteerd uit een privénaam (`uitleg._VERBODEN`); een test houdt de twee
#: lijsten gelijk, zodat ze niet uit elkaar kunnen lopen zonder dat iets omvalt.
VERBODEN = ("overtreding", "veroorzaakt door", "in strijd met")

DISCLAIMER = ("Conceptantwoord voor menselijke validatie. Deze chat stelt geen overtreding "
              "vast, adviseert geen sanctie en neemt geen besluit.")

GEEN_INTENTIE = (
    "Deze vraag is niet naar een van de vermogens hieronder te routeren. De chat gokt dan "
    "liever niet: een antwoord uit de verkeerde bron is in dit domein duurder dan geen "
    "antwoord.")

NIETS_GEVONDEN = (
    "De geraadpleegde vermogens leverden niets op. Dat is geen bewijs dat er niets is — "
    "hieronder staat welke bronnen uit het MAAS-VTH-register bij deze vraag horen en welke "
    "daarvan hier zijn aangesloten.")


#: De sleutels die een blok altijd zelf bepaalt. Een vermogen dat er een teruggeeft kan de
#: contractvelden niet overschrijven: `_blok` zet `rest` eerst en de eigen velden erna. Zonder
#: die volgorde gaf een haler met een eigen `status` een `TypeError` (en, erger, zou hij bij een
#: andere aanroepvorm stil het blokstatus hebben vervangen door iets anders).
BLOKVELDEN = ("vermogen", "naam", "bron", "taalmodel", "waarom", "status")


def _blok(vermogen_id: str, waarom: str, status: str, **rest) -> dict:
    v = vermogen(vermogen_id)
    return {**rest,
            "vermogen": vermogen_id, "naam": v["naam"], "bron": v["bron"],
            "taalmodel": v["taalmodel"], "waarom": waarom, "status": status}


def toegestaan(tekst: str) -> bool:
    laag = (tekst or "").lower()
    return not any(w in laag for w in VERBODEN)


def _samenvatting(blokken: list[dict]) -> str:
    """De deterministische openingszin: wat is er gevonden, en waar. Geen duiding — die mag het
    model eroverheen leggen, maar deze zin moet ook zonder model kloppen."""
    gelukt = [b for b in blokken if b["status"] == "ok"]
    if not gelukt:
        return ("Geen van de geraadpleegde vermogens leverde een treffer op. Wat er is "
                "geprobeerd en waarom het niets opleverde, staat hieronder.")
    delen = []
    for b in gelukt:
        if b["vermogen"] == "vergunning":
            delen.append(f"het vergunningdossier van {b.get('vestiging_naam')} "
                         f"({b.get('aantal_vragen', 0)} openstaande vragen)")
        elif b["vermogen"] == "graaf":
            delen.append(f"een bevraging van de toezichtgraaf ({b.get('rijen', 0)} rijen)")
        elif b["vermogen"] == "kennisbasis":
            delen.append(f"{b.get('aantal', 0)} passages uit de VTH-rapporten")
        elif b["vermogen"] == "begrip":
            delen.append(f"{b.get('aantal', 0)} begrippen uit de Stelselcatalogus")
    return "Dit antwoord staat op " + ", ".join(delen) + "."


_PROMPT = """\
Je bent een adviseur vergunningverlening, toezicht en handhaving voor lozingen op de Maas.
Vat in maximaal drie zinnen samen wat de onderstaande bevindingen betekenen voor de vraag.
Gebruik UITSLUITEND die bevindingen. Verzin niets erbij, noem geen getal dat er niet staat,
trek geen conclusie over naleving, en gebruik nooit de woorden "overtreding", "veroorzaakt
door" of "in strijd met". Geven de bevindingen geen antwoord, zeg dat dan.

Vraag: {vraag}

Bevindingen:
{feiten}
"""


def _feiten(blokken: list[dict]) -> str:
    regels = []
    for b in blokken:
        if b["status"] != "ok":
            continue
        for t in b.get("treffers") or []:
            tekst = t.get("tekst") or t.get("vraag") or ""
            herkomst = t.get("vindplaats") or b["bron"]
            if tekst:
                regels.append(f"- {tekst} [{herkomst}]")
    return "\n".join(regels)


def beantwoord(vraag: str, *, namen=None, halers=None, bronregister=None, llm=None,
               **losse_halers) -> dict:
    """Routeer, raadpleeg, en breng samen.

    `halers` is `{vermogen_id: callable(vraag, vestiging) -> dict}`; een vermogen dat er niet
    in staat komt als `niet_beschikbaar` in het antwoord. Losse sleutelwoorden
    (`haal_graaf=...`) blijven werken omdat de tests en de oudere aanroepers die gebruiken.

    `bronregister` is de lijst uit `bronregister.laad()`. Zonder dat kan de chat nog steeds
    antwoorden, maar kan zij bij een vraag die zij niet bedient niet zeggen wáár het antwoord
    dan wél vandaan zou moeten komen — en dat was precies de klacht die deze module opleverde.
    """
    routering = bepaal(vraag, namen or {})
    vestiging = routering["vestiging"]
    alle_halers = {k.replace("haal_", ""): v for k, v in losse_halers.items()}
    alle_halers.update(halers or {})
    halers = alle_halers

    # **Het webvermogen hangt niet aan een trefwoord maar aan de doorverwijzing.** Welke
    # open bron bij deze vraag hoort is al bepaald door het bronnenregister; een eigen
    # trefwoordenlijst ernaast zou daarvan afdrijven. Het vuurt dus precies wanneer er een
    # open bron te raadplegen valt.
    kandidaten = [b for b in doorverwijzing(vraag, bronregister or [], maximaal=6)
                  if (b.get("toegang") or "").startswith("open") and b.get("url")]
    intenties = list(routering["intenties"])
    if kandidaten and "web" in (halers or {}):
        intenties.append({"vermogen": "web",
                          "waarom": "het bronnenregister wijst " + ", ".join(
                              b["id"] for b in kandidaten[:3]) + " aan als open bron hierover"})

    blokken: list[dict] = []
    for intentie in intenties:
        vid = intentie["vermogen"]
        haler = halers.get(vid)
        if haler is None:
            blokken.append(_blok(vid, intentie["waarom"], "niet_beschikbaar",
                                 reden="dit vermogen is in deze omgeving niet bekabeld"))
            continue
        try:
            uit = (haler(vraag, kandidaten) if vid == "web" else haler(vraag, vestiging))
        except Exception as exc:  # noqa: BLE001 — een vermogen mag de chat nooit laten vallen
            blokken.append(_blok(vid, intentie["waarom"], "fout",
                                 reden=f"de bron antwoordde niet ({type(exc).__name__})"))
            continue
        if not uit or not uit.get("treffers"):
            blokken.append(_blok(vid, intentie["waarom"], "leeg",
                                 reden=(uit or {}).get("reden")
                                 or "geen treffer; dat is geen bewijs van afwezigheid"))
            continue
        # Een haler mag de contractvelden van het blok niet overschrijven, maar wat hij onder
        # zo'n naam teruggeeft mag ook niet stil verdwijnen: het krijgt een voorvoegsel.
        veilig = {(f"eigen_{k}" if k in BLOKVELDEN else k): w for k, w in uit.items()}
        blokken.append(_blok(vid, intentie["waarom"], "ok", **veilig))

    tekst = _samenvatting(blokken)
    herkomst = "deterministisch"
    if llm is not None and any(b["status"] == "ok" for b in blokken):
        feiten = _feiten(blokken)
        if feiten:
            try:
                herschreven = (llm(_PROMPT.format(vraag=vraag, feiten=feiten)) or "").strip()
            except Exception:  # noqa: BLE001 — het model is een verfraaiing, geen schakel
                herschreven = ""
            if herschreven and toegestaan(herschreven):
                tekst, herkomst = herschreven, "taalmodel"

    # De doorverwijzing wordt altijd berekend maar alleen getoond als de chat zelf niets
    # opleverde: anders leidt zij af van een antwoord dat er gewoon is.
    verwijzingen = doorverwijzing(vraag, bronregister or [])
    iets_gevonden = any(b["status"] == "ok" for b in blokken)
    if not iets_gevonden and verwijzingen:
        tekst = NIETS_GEVONDEN

    return {
        "vraag": vraag,
        "antwoord": tekst,
        "doorverwijzing": verwijzingen if not iets_gevonden else [],
        "bronregister_geladen": bool(bronregister),
        "antwoord_herkomst": herkomst,
        "routering": intenties,
        "vestiging": {"id": vestiging[0], "naam": vestiging[1]} if vestiging else None,
        "blokken": blokken,
        "geen_route": GEEN_INTENTIE if not routering["intenties"] else None,
        "vermogens": [{k: v for k, v in w.items()} for w in VERMOGENS],
        "disclaimer": DISCLAIMER,
    }
