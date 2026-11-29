"""Waarom het waterdossier zo moeilijk te doorgronden is — in getallen in plaats van proza.

**Waarom dit een eigen module is en geen stuk tekst op `/kwaliteit`.** Die pagina beschreef acht
POC's in lappen tekst, en het waterdossier paste daar niet in: de drie dingen die het lastig
maken — hoe een bovenstroomse vergunning doorwerkt, dat de indirecte lozingen ontbreken, en wat
de datakwaliteit van de vergunningen zelf is — zijn geen opsomming maar een **keten**. Een lezer
moet zien waar onderweg iets wegvalt, en dat is een plaatje, geen alinea.

Alles hier wordt **uit de bron afgeleid**, niet getypt. Dat is geen principekwestie: de vorige
versie van deze tekst noemde getallen die inmiddels niet meer klopten (782 voorschriften terwijl
het er na ontdubbeling 621 zijn), en op een pagina die over datakwaliteit gáát is dat een
pijnlijke fout. `uitleg()` bevraagt daarom het echte register; `UITLEG` draagt alleen de woorden.

De vier beelden die de pagina tekent:

1. **De vergunning in vijf velden.** Een voorschrift in dit register is `parameter`, `waarde`,
   `eenheid`, `bemonstering` en een coördinaat. Meer niet. Wat eraan ontbreekt bepaalt vrijwel
   alles wat daarna misgaat, en dat is pas te zien als je de lege velden ernaast zet.
2. **De trechter.** Van alle voorschriften blijft maar een handvol over waaruit een vracht te
   berekenen valt. Waar de rest afvalt en waarom, is de kern van de datakwaliteit.
3. **De stroom.** Welke vergunningen meetellen bij een meetpunt hangt af van een volgorde die
   dit lab zelf heeft vastgelegd — de bron kent die niet.
4. **Het gat.** Wie op het riool loost staat niet in dit register. Zijn stoffen komen via de
   zuivering alsnog in de rivier, en de vergunning van die zuivering begrenst maar vijf
   bulkgrootheden.
"""
from leefomgevinglab.usecases.gebruiksruimte import atlas_register as atlas_register_mod
from leefomgevinglab.usecases.kmg import service as kmg_service
from leefomgevinglab.usecases.kmg import toerekening as toerekening_mod
from leefomgevinglab.usecases.maaskaart import _is_zuivering
from leefomgevinglab.usecases.toezicht import register as toezicht_register_mod

#: Het middelpunt en de straal waarmee het hele Maasregister wordt opgehaald. Dezelfde waarden
#: als `/maaskaart`: de straal is er alleen om álles binnen te halen, de afbakening gebeurt
#: daarna op stroomgebieddistrict.
MIDDEN = (170000.0, 390000.0)
STRAAL_M = 250000

#: De vijf velden die een voorschrift in dit register werkelijk draagt, en wat je eraan hebt.
VELDEN = [
    {"naam": "parameter", "wat": "de stof of grootheid, als Nederlandse naam",
     "voorbeeld": "zink"},
    {"naam": "waarde", "wat": "het getal waar de vergunning op begrenst", "voorbeeld": "0,3"},
    {"naam": "eenheid", "wat": "waarin dat getal staat", "voorbeeld": "milligram per liter"},
    {"naam": "bemonstering", "wat": "hoe er gemeten wordt",
     "voorbeeld": "Verzamelmonster gedurende 24 uur"},
    {"naam": "coördinaat", "wat": "waar het meetpunt van het voorschrift ligt",
     "voorbeeld": "178.500, 309.200"},
]

#: Wat een voorschrift **niet** draagt, en wat dat kost. Dit is de kern van de uitleg: elk gat
#: hieronder veroorzaakt verderop een stap in de trechter of een voorbehoud op de kaart.
GATEN = [
    {"veld": "geldigheidsperiode", "kost": "Je kunt niet zien of een voorschrift nog geldt. "
     "Actualiteit — precies waar de inspectie en de Rekenkamer over vallen — is in dit "
     "register geen vraag die je kúnt stellen.",
     "gevolg": "Signaal 'geen geldigheidsduur' vuurt op élke vergunning in het register."},
    {"veld": "hoedanigheid", "kost": "Totaal of opgelost? Bij zink scheelt dat een factor "
     "twee à drie, en de KRW-norm geldt juist voor de opgeloste fractie.",
     "gevolg": "Het lab neemt 'totaal' aan en markeert dat als aanname — een meting van de "
               "opgeloste fractie wordt daarom níet toegerekend."},
    {"veld": "stofidentificatie", "kost": "Alleen een Nederlandse naam, geen CAS-nummer en "
     "geen Aquo-code. Koppelen aan een meting is dus naamvergelijking.",
     "gevolg": "De Aquo-domeintabel brengt 84% thuis; 'Zwevende stof' — de meest voorkomende "
               "parameter — koppelt niet, want die code is ingetrokken."},
    {"veld": "debiet bij de eis", "kost": "Een concentratie-eis zonder debiet is geen vracht. "
     "Het debiet staat soms als apart voorschrift, soms helemaal niet.",
     "gevolg": "Zonder debiet-voorschrift valt een concentratie-eis uit de vrachtberekening."},
    {"veld": "waterlichaam", "kost": "Nergens staat op welk waterlichaam deze vergunning "
     "loost. Dat moet uit de coördinaat worden opgezocht.",
     "gevolg": "Een opzoeking per vergunning, parallel en gecachet; een vergunning waarvan het "
               "waterlichaam niet te vinden is valt met reden buiten de toerekening."},
    {"veld": "relatie tot andere vergunningen", "kost": "Niets verbindt twee vergunningen die "
     "op hetzelfde water lozen.",
     "gevolg": "Precies wat de Rekenkamer vaststelt: de vergunde ruimte is niet op te tellen."},
]

#: De woorden bij de vier beelden. De getallen komen uit `uitleg()`.
UITLEG = {
    "velden": (
        "Een vergunningvoorschrift is in dit register vijf velden. Dat is geen vereenvoudiging "
        "van de kaart — het is alles wat de bron publiceert. Wat eruit volgt is te berekenen; "
        "wat er niet in staat moet worden afgeleid, aangenomen of weggelaten, en dáár ontstaat "
        "vrijwel elke beperking van dit dossier."),
    "trechter": (
        "Van alle voorschriften blijft maar een deel over waaruit een vracht per jaar te "
        "berekenen valt. Elke stap hieronder is een gat uit de tabel hierboven dat zich wreekt. "
        "De grootste afval is geen fout maar een keuze: dit lab volgt drie stoffen, en alles "
        "wat daarbuiten valt telt als 'buiten de crosswalk' in plaats van stil mee te rekenen."),
    "stroom": (
        "Of een vergunning meetelt bij een meetpunt hangt af van de vraag of zij bovenstrooms "
        "ligt. De bron kent die volgorde niet: de waterlichamen staan er los van elkaar in. "
        "**De volgorde hieronder is een keuze van dit lab** en komt uit geen enkele bron — ook "
        "de jaarafvoer per waterlichaam en de zoekstraal zijn labkeuzes. Let op de grofmazigheid: "
        "een lozing op hetzelfde waterlichaam telt mee, ook als zij daarbinnen stroomafwaarts "
        "ligt; preciezer zou een stromingsmodel vergen."),
    "gat": (
        "Dit register gaat over directe lozingen: een pijp in de rivier. Wie op het riool loost "
        "staat er niet in. Zijn stoffen komen via de rioolwaterzuivering alsnog in het water, "
        "en de vergunning van die zuivering begrenst alleen bulkgrootheden. Geen metaal, geen "
        "PFAS, geen zeer zorgwekkende stof. Een leeg veld is hier dus geen toestemming — het is "
        "een onderwerp waar de vergunning niet over gaat."),
}

#: Waar deze uitleg op rust en wat ervan een keuze van dit lab is. Dezelfde scheiding als op de
#: andere pagina's van dit dossier.
HERKOMST = [
    {"van": "bron", "wat": "De vijf velden, de aantallen en de eenheden",
     "bron": "Live uit de Atlas voor een Schone Maas, bij elk verzoek opnieuw geteld."},
    {"van": "bron", "wat": "Wat de zuiveringen begrenzen",
     "bron": "De voorschriften van de zeven rioolwaterzuiveringen in hetzelfde register."},
    {"van": "lab", "wat": "De stroomvolgorde van de Maas",
     "bron": "Vastgelegd in `kmg/toerekening.STROOMVOLGORDE`; de bron kent geen volgorde "
             "tussen waterlichamen. `VoorgangerCode` lijkt erop maar is versiehistorie."},
    {"van": "lab", "wat": "De jaarafvoer per waterlichaam en de zoekstraal",
     "bron": "`kmg/service.DEBIET_M3_S` en `kmg.straal_m`; allebei labkeuzes, geen brongegeven."},
    {"van": "lab", "wat": "De indeling in 'gaten' en wat elk gat kost",
     "bron": "Een lezing van dit lab, afgeleid uit wat de velden wél en niet dragen."},
]


def _atlas(cache_dir: str):
    from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
    return SmwkAtlasConnector(cache_dir=cache_dir).vergunningen_bij_punt(*MIDDEN, STRAAL_M)


def uitleg(cache_dir: str, _posten=None) -> dict:
    """De vier beelden, met hun getallen uit het echte register.

    `_posten` is er voor de test: zo is de afleiding te controleren zonder de Atlas te
    bevragen. Valt de bron weg, dan komt er een antwoord met `beschikbaar: False` en de reden —
    een uitlegpagina die stilletjes nullen toont is erger dan een die zegt dat zij niets weet.
    """
    try:
        posten = _posten if _posten is not None else _atlas(cache_dir)
    except Exception as exc:                      # noqa: BLE001 — bron mag wegvallen
        return {"beschikbaar": False,
                "reden": f"de Atlas voor een Schone Maas antwoordde niet ({type(exc).__name__})"}

    ruw = [v for p in posten for v in (p.get("voorschriften") or [])]
    ontdubbeld = [v for p in posten
                  for v in atlas_register_mod._dedupe(p.get("voorschriften") or [])]
    # Hetzelfde register, een strengere sleutel: `toezicht` houdt het bemonsteringsregime erin,
    # want twee eisen voor dezelfde stof met een ander regime zijn daar twee eisen. Voor een
    # vracht maakt het regime niet uit. Dat levert twee verschillende aantallen op voor
    # hetzelfde register, en die staan elders in dit lab allebei op een pagina -- dus wordt het
    # hier geteld en uitgelegd in plaats van dat een lezer twee getallen tegenkomt die elkaar
    # lijken tegen te spreken.
    met_regime = [v for p in posten
                  for v in toezicht_register_mod.dedupliceer_voorschriften(p)["voorschriften"]]

    # De trechter: dezelfde telling die `atlas_register._post` bijhoudt, over het hele register.
    telling = {"vracht_direct": 0, "vracht_uit_concentratie": 0, "onbepaald": 0,
               "buiten_crosswalk": 0, "meerdere_grenswaarden": 0}
    met_debiet = 0
    for p in posten:
        rij = atlas_register_mod._post(p, telling)
        if rij.get("debiet_m3_per_uur") is not None:
            met_debiet += 1

    zuiveringen = [p for p in posten
                   if _is_zuivering(p.get("naam"), p.get("locatiecode"))]
    zuiv_vs = [v for p in zuiveringen
               for v in atlas_register_mod._dedupe(p.get("voorschriften") or [])]
    zuiv_parameters = sorted({v.get("parameter") for v in zuiv_vs if v.get("parameter")})

    def tel(veld, lijst):
        uit = {}
        for v in lijst:
            uit[v.get(veld)] = uit.get(v.get(veld), 0) + 1
        return sorted(uit.items(), key=lambda kv: -kv[1])

    codes = {p.get("locatiecode") for p in posten}
    return {
        "beschikbaar": True,
        "bron": {"naam": "Atlas voor een Schone Maas",
                 "url": "https://atlas-smwk.hub.arcgis.com/",
                 "houder": "Schone Maaswaterketen"},
        "register": {
            "vestigingen": len(posten),
            "locatiecodes": len(codes),
            "zonder_kenmerk": sum(1 for p in posten if not p.get("kenmerk")),
            "voorschriften_ruw": len(ruw),
            "voorschriften": len(ontdubbeld),
            "dubbel": len(ruw) - len(ontdubbeld),
            "voorschriften_met_regime": len(met_regime),
            "parameters": len({v.get("parameter") for v in ontdubbeld if v.get("parameter")}),
            "met_debiet": met_debiet,
        },
        "velden": VELDEN,
        "gaten": GATEN,
        "eenheden": tel("eenheid", ontdubbeld)[:8],
        "bemonstering": tel("bemonstering", ontdubbeld)[:6],
        "parameters_top": tel("parameter", ontdubbeld)[:8],
        # De trechter als stappen: elke stap zegt hoeveel er overblijft en waarom de rest afvalt.
        "trechter": [
            {"stap": "in het register", "n": len(ruw),
             "wat": "alle voorschriften zoals de bron ze levert"},
            {"stap": "na ontdubbelen", "n": len(ontdubbeld),
             "wat": f"{len(ruw) - len(ontdubbeld)} rijen zijn letterlijke herhalingen"},
            {"stap": "stof die dit lab volgt", "n": len(ontdubbeld) - telling["buiten_crosswalk"],
             "wat": f"{telling['buiten_crosswalk']} vallen buiten de crosswalk — geen fout maar "
                    "de keuze om drie stoffen te volgen"},
            {"stap": "vracht af te leiden",
             "n": telling["vracht_direct"] + telling["vracht_uit_concentratie"],
             "wat": f"{telling['onbepaald']} blijven onbepaald, vrijwel altijd omdat er geen "
                    "debiet-voorschrift bij staat"},
        ],
        "vracht": {
            "direct": telling["vracht_direct"],
            "uit_concentratie": telling["vracht_uit_concentratie"],
            "onbepaald": telling["onbepaald"],
            "buiten_crosswalk": telling["buiten_crosswalk"],
            "meerdere_grenswaarden": telling["meerdere_grenswaarden"],
        },
        "stroom": {
            "volgorde": [{"code": c, "naam": n} for c, n in toerekening_mod.STROOMVOLGORDE],
            "debiet": kmg_service.DEBIET_M3_S,
            "standaard_debiet": kmg_service.STANDAARD_DEBIET,
            "eenheidsfactor": toerekening_mod.EENHEIDSFACTOR,
        },
        "indirect": {
            "zuiveringen": len(zuiveringen),
            "voorschriften": len(zuiv_vs),
            "parameters": zuiv_parameters,
        },
        "uitleg": UITLEG,
        "herkomst": HERKOMST,
    }
