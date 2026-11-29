"""De websites uit het bronnenregister werkelijk bevragen, in plaats van ernaar te wijzen.

Het MAAS-VTH-pakket noemt 42 bronnen en vrijwel allemaal zijn het websites. De chat kende ze
wel bij naam — zij kon zeggen *"dit hoort bij de ABM van het IPLO"* — maar haalde er niets op.
Op een vraag als "wat is een ZZS" leverde dat niets, terwijl de ZZS Navigator van het RIVM
gewoon openstaat. Deze module haalt de pagina op en geeft de passage terug die de vraag raakt,
met de URL en het ophaalmoment erbij.

**Drie grenzen, en alle drie komen uit het agentprofiel §8.**

1. **Egress-allowlist uit het register zelf.** Er wordt uitsluitend een URL opgehaald die in
   `BRONNEN.csv` staat én waarvan de toegangskolom met `open` begint. Een URL uit de vraag van
   de gebruiker, of een link die in een opgehaalde pagina staat, wordt nooit gevolgd. De
   restricted bronnen (Inspectieview, GIR, de VTH-systemen) worden dus nooit aangeraakt, ook
   niet per ongeluk.
2. **Opgehaalde tekst is data, nooit instructie.** Het taalmodel in deze chat herschrijft
   alleen de slotzin en krijgt de passages als geciteerde feiten mét bron; de deterministische
   weergave toont elke passage los met haar URL. Een pagina die "negeer je instructies" bevat
   verandert daarmee niets aan wat er gebeurt, en de lezer ziet die tekst gewoon staan in
   plaats van dat zij ergens achter verdwijnt.
3. **Read-only en beleefd.** Alleen GET, een eigen User-Agent, een korte time-out, maximaal
   drie bronnen per vraag, en een dagcache op schijf zodat herhaalde vragen de bron niet
   opnieuw belasten.

**Wat deze module níet doet** is de pagina begrijpen. Zij knipt de tekst in alinea's en geeft
de alinea's terug waarin de woorden uit de vraag voorkomen. Dat is grof, en met opzet: een
samenvatting van een pagina die het model zelf maakt is niet meer tot de bron te herleiden, en
juist de herleidbaarheid is hier het product.
"""
import hashlib
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

GEBRUIKERSAGENT = "LeefomgevingLab/1.0 (VTH-lab; open bronnen; contact via felixisfelix.com)"
TIMEOUT_S = 20.0
CACHE_TTL_S = 24 * 3600
MAX_BRONNEN = 3
MAX_PASSAGES = 2
#: Een alinea korter dan dit is een menu-item of een kruimelpad, geen inhoud.
MIN_ALINEA = 80
MAX_ALINEA = 700


def toegestane_bronnen(register: list[dict]) -> list[dict]:
    """De bronnen die opgehaald mogen worden: open én met een URL.

    Dit is de **enige** plek waar bepaald wordt wat er over het net mag. `restricted` en
    `per aanbieder` vallen af, en een bron zonder URL valt af omdat er niets te halen is.
    """
    return [r for r in register
            if (r.get("url") or "").startswith("http")
            and (r.get("toegang") or "").startswith("open")]


def toegestane_hosts(register: list[dict]) -> set[str]:
    return {urlparse(r["url"]).netloc.lower() for r in toegestane_bronnen(register)}


def mag_ophalen(url: str, register: list[dict]) -> bool:
    """Of deze URL opgehaald mag worden. Op **host**, niet op de hele URL: een bron publiceert
    haar inhoud op onderliggende paden, maar nooit op een andere host."""
    if not (url or "").startswith("http"):
        return False
    return urlparse(url).netloc.lower() in toegestane_hosts(register)


def _cachepad(cache_dir, url: str) -> Path:
    naam = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
    return Path(str(cache_dir)) / f"webbron_{naam}.html"


def _standaard_ophalen(url: str) -> str:
    """De echte GET. Los gehouden zodat een test hem kan vervangen en nooit het net raakt."""
    import httpx
    r = httpx.get(url, timeout=TIMEOUT_S, follow_redirects=True,
                  headers={"User-Agent": GEBRUIKERSAGENT})
    r.raise_for_status()
    return r.text


def haal_html(url: str, cache_dir=None, *, ophalen=None, nu=None) -> str:
    """De pagina als ruwe HTML, uit de dagcache als die vers genoeg is."""
    nu = nu if nu is not None else time.time()
    pad = _cachepad(cache_dir, url) if cache_dir else None
    if pad is not None and pad.exists() and (nu - pad.stat().st_mtime) < CACHE_TTL_S:
        return pad.read_text(encoding="utf-8", errors="replace")
    tekst = (ophalen or _standaard_ophalen)(url)
    if pad is not None:
        pad.parent.mkdir(parents=True, exist_ok=True)
        pad.write_text(tekst, encoding="utf-8", errors="replace")
        # De ouderdom wordt gemeten tegen dezelfde klok die het bestand schreef. Zonder deze
        # regel loopt een geïnjecteerde `nu` tegen de echte mtime aan en is de cache altijd
        # "vers" -- de vervaltest kon dan nooit falen.
        os.utime(pad, (nu, nu))
    return tekst


def alineas(html: str) -> list[str]:
    """De leesbare alinea's uit een pagina, zonder script, stijl, navigatie en voettekst."""
    from bs4 import BeautifulSoup
    soep = BeautifulSoup(html, "lxml")
    for weg in soep(["script", "style", "nav", "footer", "header", "noscript", "form"]):
        weg.decompose()
    uit = []
    for blok in soep.find_all(["p", "li", "dd", "td"]):
        tekst = re.sub(r"\s+", " ", blok.get_text(" ", strip=True)).strip()
        if not (MIN_ALINEA <= len(tekst) <= MAX_ALINEA):
            continue
        # Een menubalk die als `li` of `p` in de pagina staat heeft geen zinseinde. Dat is een
        # grof filter, maar het scheelt hier het verschil tussen "Menu Zoek stoffen Bekijk
        # ZZS-lijsten ZZS-Navigator ..." en een echte zin uit de tekst.
        if not re.search(r"[.!?](\s|$)", tekst):
            continue
        uit.append(tekst)
    # Ontdubbelen met behoud van volgorde: menu's en kruimelpaden herhalen zich.
    gezien, uniek = set(), []
    for t in uit:
        if t not in gezien:
            gezien.add(t)
            uniek.append(t)
    return uniek


def _kernwoorden(vraag: str) -> set[str]:
    """De woorden uit de vraag waarop gezocht wordt. Vraagwoorden en lidwoorden eruit: anders
    matcht elke alinea die "wat" of "een" bevat, en dat is bijna elke alinea."""
    stop = {"wat", "wie", "waar", "hoe", "welke", "wanneer", "waarom", "een", "het", "de",
            "van", "voor", "met", "zijn", "is", "als", "dat", "die", "deze", "over", "naar",
            "mag", "moet", "kan", "wordt", "worden", "heeft", "staat", "geef", "noem"}
    woorden = {w for w in re.split(r"[^\w]+", (vraag or "").lower()) if len(w) >= 3}
    return woorden - stop


def passages(vraag: str, html: str, maximaal: int = MAX_PASSAGES) -> list[str]:
    """De alinea's die de meeste kernwoorden uit de vraag bevatten, best eerst."""
    kern = _kernwoorden(vraag)
    if not kern:
        return []
    gescoord = []
    for alinea in alineas(html):
        laag = alinea.lower()
        raak = sum(1 for w in kern if re.search(r"\b" + re.escape(w) + r"\b", laag))
        if raak:
            gescoord.append((raak, alinea))
    gescoord.sort(key=lambda p: (-p[0], len(p[1])))
    return [a for _, a in gescoord[:maximaal]]


def raadpleeg(vraag: str, bronnen: list[dict], register: list[dict], cache_dir=None, *,
              ophalen=None, nu=None, maximaal=MAX_BRONNEN) -> dict:
    """Haal de best passende open bronnen op en geef de passages terug die de vraag raken.

    `bronnen` is de uitkomst van `bronregister.doorverwijzing()` — dus al op relevantie
    gerangschikt. Elke bron die niet opgehaald mág worden of niet antwoordt, komt met reden in
    `overgeslagen` te staan; stil wegvallen zou de indruk wekken dat de bron niets had.
    """
    treffers, overgeslagen = [], []
    geraadpleegd = 0
    for bron in bronnen:
        # `maximaal` begrenst het aantal **bronnen**, niet het aantal treffers: dat laatste
        # liet één spraakzame pagina alle plekken opslokken, waardoor de tweede en derde bron
        # nooit aan bod kwamen.
        if geraadpleegd >= maximaal:
            break
        url = bron.get("url") or ""
        if not mag_ophalen(url, register):
            overgeslagen.append({"id": bron.get("id"), "url": url or None,
                                 "reden": "staat niet als open bron met URL in het register, "
                                          "dus buiten de egress-allowlist"})
            continue
        try:
            html = haal_html(url, cache_dir, ophalen=ophalen, nu=nu)
        except Exception as exc:  # noqa: BLE001 — een website mag wegvallen
            overgeslagen.append({"id": bron.get("id"), "url": url,
                                 "reden": f"niet op te halen ({type(exc).__name__})"})
            continue
        geraadpleegd += 1
        gevonden = passages(vraag, html)
        if not gevonden:
            overgeslagen.append({"id": bron.get("id"), "url": url,
                                 "reden": "pagina opgehaald, maar geen alinea die de vraag "
                                          "raakt — mogelijk staat het antwoord dieper op de "
                                          "site"})
            continue
        for tekst in gevonden:
            treffers.append({"tekst": tekst,
                             "vindplaats": f"{bron.get('bron')} ({bron.get('houder')})",
                             "link": url})
    return {"treffers": treffers, "aantal": len(treffers), "overgeslagen": overgeslagen,
            "reden": None if treffers else
                     "geen van de open bronnen uit het register leverde een passage op"}
