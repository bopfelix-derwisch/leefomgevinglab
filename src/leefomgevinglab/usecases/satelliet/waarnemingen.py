"""Wat open satellietdata kan zien, in de indeling van dit lab.

Een eigen lijst, geordend naar de thema's van het lab, niet de opsomming van een ander. Per
waarneming staat welke open bron het zou kunnen zien, een oordeel (ja / deels / nee) en de
beperking die dat oordeel bepaalt: resolutie, herhaling, wolken of toegang. Het oordeel is de
lezing van dit lab, geen uitkomst van een proef -- behalve bij `warmte`, waar `/satelliet` de proef
zelf draait (`usecases/satelliet/warmte.py`).

`vraag` koppelt de waarneming aan het vraagaanzicht: bijna alles is "gebeurt" (wat er op de plek
te zien is). Stikstofdioxide is "gemeld", omdat het lab dat naast wat bedrijven zelf rapporteren
(E-PRTR) zou leggen. Een satellietwaarneming is een aanleiding om te gaan kijken, nooit een
vaststelling.
"""

BRONNEN = {
    "s1": {"naam": "Sentinel-1 (radar)", "resolutie": "10–20 m",
           "herhaling": "om de paar dagen tot 12 dagen", "toegang": "open; ziet door wolken heen",
           "url": "https://dataspace.copernicus.eu/"},
    "s2": {"naam": "Sentinel-2 (optisch)", "resolutie": "10–20 m", "herhaling": "2–3 dagen",
           "toegang": "open, ook zonder account (Earth Search); alleen bij helder weer",
           "url": "https://dataspace.copernicus.eu/"},
    "s3": {"naam": "Sentinel-3", "resolutie": "300 m (waterkleur), 1 km (temperatuur)",
           "herhaling": "dagelijks", "toegang": "open",
           "url": "https://dataspace.copernicus.eu/"},
    "s5p": {"naam": "Sentinel-5P (luchtkwaliteit)", "resolutie": "ongeveer 5 km",
            "herhaling": "dagelijks", "toegang": "open",
            "url": "https://dataspace.copernicus.eu/"},
    "landsat": {"naam": "Landsat 8/9 (thermisch)", "resolutie": "100 m",
                "herhaling": "8 dagen (twee satellieten samen)",
                "toegang": "open, zonder account (Planetary Computer)",
                "url": "https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2"},
    "egms": {"naam": "European Ground Motion Service", "resolutie": "losse meetpunten, mm/jaar",
             "herhaling": "jaarlijks bijgewerkt", "toegang": "open, downloaden na registratie",
             "url": "https://egms.land.copernicus.eu/"},
    "ahn": {"naam": "AHN (hoogtebestand, PDOK)", "resolutie": "0,5 m",
            "herhaling": "eens in de paar jaar", "toegang": "open",
            "url": "https://www.ahn.nl/"},
    "luchtfoto": {"naam": "Luchtfoto (PDOK)", "resolutie": "8–25 cm", "herhaling": "jaarlijks",
                  "toegang": "open", "url": "https://www.pdok.nl/"},
    "nso": {"naam": "Satellietdataportaal (NSO)", "resolutie": "50 cm",
            "herhaling": "ongeveer elke zes weken",
            "toegang": "alleen voor Nederlandse organisaties en inwoners, na een intake",
            "url": "https://spaceoffice.nl/en/satellite-data-portal/"},
    "ems": {"naam": "Copernicus Emergency Management Service", "resolutie": "kaarten per ramp",
            "herhaling": "alleen na activering", "toegang": "open",
            "url": "https://emergency.copernicus.eu/"},
    "modis": {"naam": "MODIS (actieve branden)", "resolutie": "1 km", "herhaling": "dagelijks",
              "toegang": "open",
              "url": "https://planetarycomputer.microsoft.com/dataset/modis-14A1-061"},
}

GROEPEN = [
    {"id": "water", "kop": "Water"},
    {"id": "bodem", "kop": "Bodem en dijken"},
    {"id": "ruimte", "kop": "Ruimtegebruik"},
    {"id": "lucht", "kop": "Lucht"},
    {"id": "calamiteit", "kop": "Calamiteiten"},
]


def _w(id, groep, wat, bronnen, oordeel, waarom, vraag="gebeurt", tabs=("water",)):
    return {"id": id, "groep": groep, "wat": wat, "bronnen": list(bronnen), "oordeel": oordeel,
            "waarom": waarom, "vraag": vraag, "tabs": list(tabs)}


WAARNEMINGEN = [
    _w("warmte", "water", "Warm water bij een lozingspunt", ["landsat"], "deels",
       "Pixels van 100 m: alleen op breed water en bij grote lozingen te onderscheiden. Eén "
       "opname rond half elf 's ochtends, terwijl een lozing kan wisselen. Op deze pagina "
       "geprobeerd."),
    _w("troebel", "water", "Troebel of verkleurd water stroomafwaarts van een lozing", ["s2"],
       "deels", "10–20 m is fijn genoeg voor de Maas, maar alleen op heldere dagen, en een "
       "pluim is pas zichtbaar als hij groter is dan een paar pixels. Op deze pagina "
       "geprobeerd, met een toets aan de meting van RWS bij Eijsden."),
    _w("algen", "water", "Algen in plassen en meren", ["s2", "s3"], "ja",
       "Bladgroen is goed te zien op open water; op een smalle rivier mengen oever en water."),
    _w("droogval", "water", "Droogvallende oevers en watergangen", ["s1", "s2"], "ja",
       "Het verschil tussen water en land is groot; radar ziet het ook bij bewolking."),
    _w("olie", "water", "Olie op het water", ["s1"], "deels",
       "Radar ziet een gladde olievlek op groot open water, zoals havens en de Noordzee; "
       "bij weinig of veel wind niet."),
    _w("bodembeweging", "bodem", "Zakken of schuiven van dijken, wegen en tankparken", ["egms"],
       "ja", "Millimeters per jaar per meetpunt, maar alleen waar de radar een vast punt vindt, "
             "zoals verharding of gebouwen; op gras en akkers zijn er weinig punten.",
       tabs=("water", "ev")),
    _w("droogte", "bodem", "Droogte en bodemvocht", ["s1", "s2", "landsat"], "ja",
       "Gebiedsdekkend en vaak herhaald; geschikt voor een beeld per gebied, niet per perceel."),
    _w("kwel", "bodem", "Kwel achter een dijk", ["landsat", "s2"], "deels",
       "Alleen indirect, via natte of koele plekken achter de dijk; een veldbezoek blijft nodig."),
    _w("oever", "bodem", "Afkalvende oevers en verschuivende zandbanken",
       ["s2", "ahn", "luchtfoto"], "deels",
       "Sentinel-2 ziet alleen verschuivingen van meters; het hoogtebestand en de luchtfoto zijn "
       "fijner, maar komen hooguit eens per jaar."),
    _w("grondverzet", "ruimte", "Nieuwe gronddepots en ophogingen", ["ahn", "s2"], "deels",
       "Sentinel-2 ziet kale grond maar geen hoogte; het hoogtebestand ziet hoogte, maar maar "
       "eens in de paar jaar.", tabs=("water", "afval")),
    _w("afval", "ruimte", "Afval of opslag op een plek waar dat niet hoort", ["luchtfoto"],
       "deels", "Op een luchtfoto te zien, maar die komt eens per jaar; satellietbeelden van "
                "10 m zijn te grof.", tabs=("afval",)),
    _w("bouw", "ruimte", "Bouwen zonder bekende vergunning", ["luchtfoto", "s2"], "deels",
       "Een grote bouwplaats valt op Sentinel-2 op, een schuur of aanbouw alleen op de "
       "luchtfoto. Of er een vergunning is, staat niet op het beeld."),
    _w("klein", "ruimte", "Steigers, ligplaatsen, schepen en kampementen",
       ["nso", "luchtfoto"], "nee",
       "Te klein en te tijdelijk voor open satellietdata. Een jaarlijkse luchtfoto mist het "
       "moment; beelden van 50 cm zijn er alleen na een intake bij NSO."),
    _w("begroeiing", "ruimte", "Bomen en struiken op dijken en langs infrastructuur",
       ["luchtfoto", "ahn", "s2"], "deels",
       "Losse bomen ziet alleen de luchtfoto of het hoogtebestand; Sentinel-2 ziet het verschil "
       "pas bij een strook van tientallen meters."),
    _w("no2", "lucht", "Stikstofdioxide boven industriegebieden", ["s5p"], "deels",
       "Pixels van ongeveer 5 km: een trend boven een industriegebied, nooit de uitstoot van "
       "één bedrijf. Te leggen naast wat bedrijven zelf melden.", vraag="gemeld",
       tabs=("water", "ev")),
    _w("methaan", "lucht", "Grote methaanlekken", ["s5p", "s2"], "nee",
       "De open satellieten zien alleen zeer grote lekken; bronnen in Nederland zijn daar "
       "meestal te klein voor.", tabs=("ev",)),
    _w("brand", "calamiteit", "Brandschade aan bermen en natuur", ["s2", "modis"], "ja",
       "Verbrand oppervlak is na de brand goed te zien; tijdens de brand ziet alleen de grove "
       "brandmelder van 1 km iets."),
    _w("overstroming", "calamiteit", "Overstroomd gebied", ["s1", "ems"], "ja",
       "Radar ziet water door wolken heen; bij een ramp maakt Copernicus EMS kaarten."),
    _w("storm", "calamiteit", "Stormschade en omgevallen bomen", ["luchtfoto", "s2"], "deels",
       "Alleen grote vlakken zijn op Sentinel-2 te zien; losse bomen niet."),
]


def waarneming(id: str) -> dict:
    for w in WAARNEMINGEN:
        if w["id"] == id:
            return w
    raise KeyError(id)


def telling() -> dict:
    t = {"totaal": len(WAARNEMINGEN), "ja": 0, "deels": 0, "nee": 0,
         "per_groep": {g["id"]: 0 for g in GROEPEN}}
    for w in WAARNEMINGEN:
        t[w["oordeel"]] += 1
        t["per_groep"][w["groep"]] += 1
    return t
