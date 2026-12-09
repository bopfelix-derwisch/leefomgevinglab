"""Leest de Geonovum-catalogus van IMGeluid (ReSpec-HTML) uit naar een plat model.

Los van `imgeluid.py` gehouden zodat de momentopname (`imgeluid_model.json`) en de live test
dezelfde afleiding gebruiken. Alleen de standaardbibliotheek: de catalogus is één HTML-pagina
met per klasse en per attribuut een eigen `<section id=...>` en een tabel met
`<th scope="row">Naam</th><td>waarde</td>`.
"""
import html as _html
import re


def _schoon(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = _html.unescape(s).replace("­", "")  # zachte afbreekstreepjes in de koppen
    return re.sub(r"\s+", " ", s).strip()


def _rijen(sec: str) -> dict:
    return {_schoon(k): _schoon(v)
            for k, v in re.findall(r'<th scope="row">(.*?)</th><td>(.*?)</td>', sec, re.S)}


def _koppen(t: str, niveau: str, prefix: str) -> list[str]:
    """Namen onder koppen als '4.9.12 Naam' (prefix '4.9')."""
    uit = []
    for m in re.findall(rf"<{niveau}[^>]*>(.*?)</{niveau}>", t, re.S):
        s = _schoon(m)
        mm = re.match(rf"{re.escape(prefix)}\.\d+ (.+)$", s)
        if mm:
            uit.append(mm.group(1).replace("Gegevensgroep ", "").replace(" ", ""))
    return uit


def parse_catalogus(t: str) -> dict:
    titel = _schoon(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    objecttypen = _koppen(t, "h4", "4.9")
    gegevensgroepen = _koppen(t, "h4", "4.10")

    def klasse(naam):
        uit = {"definitie": "", "attributen": {}, "relaties": {}}
        m = re.search(r'<section id="global_class_IMGeluid_%s"' % naam, t)
        if m:
            sec = t[m.end():t.find("</table>", m.end())]
            uit["definitie"] = _rijen(sec).get("Definitie", "")
        for soort, sleutel in (("attribute", "attributen"), ("association", "relaties")):
            for mm in re.finditer(r'<section id="detail_%s_IMGeluid_%s_(\w+)">' % (soort, naam), t):
                r = _rijen(t[mm.end():t.find("</table>", mm.end())])
                if sleutel == "attributen":
                    uit[sleutel][mm.group(1)] = {"formaat": r.get("Formaat", ""),
                                                 "kardinaliteit": r.get("Kardinaliteit", "")}
                else:
                    uit[sleutel][mm.group(1)] = {"doel": r.get("Gerelateerd objecttype", ""),
                                                 "kardinaliteit": r.get("Kardinaliteit", "")}
        return uit

    # Enumeraties: hoofdstuk 5, elk een detail_class-sectie met een kolom 'Waarde'.
    enums = {}
    for m in re.finditer(r"<h3[^>]*>(.*?)</h3>", t, re.S):
        mm = re.match(r"5\.\d+ Enumeratie details (.+)$", _schoon(m.group(1)))
        if not mm:
            continue
        naam = mm.group(1).replace(" ", "")
        i = t.find('id="detail_class_IMGeluid_%s"' % naam)
        if i < 0:
            continue
        sec = t[i:t.find("</section>", i)]  # eerst de definitie, dan de tabel met waarden
        enums[naam] = [_schoon(w) for w in re.findall(r'<th scope="row">(.*?)</th>', sec, re.S)]

    # Pakketten (domeinen): de objecttypen waar elk overzicht naar linkt.
    pakketten = {}
    koppen = [(m.start(), _schoon(m.group(1))) for m in re.finditer(r"<h3[^>]*>(.*?)</h3>", t, re.S)]
    for i, (pos, kop) in enumerate(koppen):
        mm = re.match(r"4\.[1-7] (.+) - overzicht$", kop)
        if mm:
            eind = koppen[i + 1][0] if i + 1 < len(koppen) else len(t)
            links = set(re.findall(r'href="#global_class_IMGeluid_(\w+)"', t[pos:eind]))
            pakketten[mm.group(1)] = sorted(links & set(objecttypen))

    return {"titel": titel,
            "objecttypen": {n: klasse(n) for n in objecttypen},
            "gegevensgroepen": {n: klasse(n) for n in gegevensgroepen},
            "enums": enums,
            "pakketten": pakketten}
