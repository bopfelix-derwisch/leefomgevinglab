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
from leefomgevinglab.usecases.kmg import lozingsmodel as kmg_lozingsmodel
from leefomgevinglab.usecases.kmg import metingen as kmg_metingen
from leefomgevinglab.usecases.kmg import stoffenkeuze as kmg_stoffenkeuze
from leefomgevinglab.usecases.kmg import service as kmg_service
from leefomgevinglab.usecases.kmg import toerekening as toerekening_mod
from datetime import date as _date

from leefomgevinglab.connectors import smwk_atlas
from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid_mod
from leefomgevinglab.usecases.maaskaart import _is_zuivering
from leefomgevinglab.usecases.toezicht import register as toezicht_register_mod

#: Het middelpunt en de straal waarmee het hele Maasregister wordt opgehaald. Dezelfde waarden
#: als `/maaskaart`: de straal is er alleen om álles binnen te halen, de afbakening gebeurt
#: daarna op stroomgebieddistrict.
MIDDEN = (170000.0, 390000.0)
STRAAL_M = 250000

#: De velden die een voorschrift in dit register draagt, en wat je eraan hebt.
#:
#: **⚠️ Hier stond tot 2026-11-29 "de vijf velden", en dat was een uitspraak over onze eigen
#: query.** De voorschriftentabel van de Atlas heeft er **33**; de connector vroeg er negen op.
#: Drie van de ontbrekende negen droegen precies de gegevens waarvan dit lab elders beweerde
#: dat de bron ze niet kent. De eerste vijf hieronder zijn wat het lab gebruikte, de laatste
#: vier wat het liet liggen.
VELDEN = [
    {"naam": "parameter", "wat": "de stof of grootheid, als Nederlandse naam",
     "voorbeeld": "zink"},
    {"naam": "waarde", "wat": "het getal waar de vergunning op begrenst", "voorbeeld": "0,3"},
    {"naam": "eenheid", "wat": "waarin dat getal staat", "voorbeeld": "milligram per liter"},
    {"naam": "bemonstering", "wat": "hoe er gemeten wordt",
     "voorbeeld": "Verzamelmonster gedurende 24 uur"},
    {"naam": "coördinaat", "wat": "waar het meetpunt van het voorschrift ligt",
     "voorbeeld": "178.500, 309.200"},
    {"naam": "hoedanigheid", "wat": "in welke vorm de stof begrensd is — pas sinds 2026-11-29 "
     "opgevraagd", "voorbeeld": "Niet van toepassing", "laat_liggen": True},
    {"naam": "geldig van / tot", "wat": "vanaf en tot wanneer deze grenswaarde geldt — pas "
     "sinds 2026-11-29 opgevraagd", "voorbeeld": "2023-01-01 .. 2027-12-31", "laat_liggen": True},
    {"naam": "bewerkingsmethode", "wat": "of het getal een maximum, een jaarvracht of een "
     "voortschrijdend gemiddelde is", "voorbeeld": "Maximum waarde", "laat_liggen": True},
    {"naam": "url", "wat": "een link naar het vergunningdocument zelf",
     "voorbeeld": "riwa-maas.org/…/Lawter-Maastricht-RWS-2015_38632.pdf", "laat_liggen": True},
]

#: Wat een voorschrift **niet** draagt, en wat dat kost. Dit is de kern van de uitleg: elk gat
#: hieronder veroorzaakt verderop een stap in de trechter of een voorbehoud op de kaart.
GATEN = [
    {"veld": "einddatum bij 620 van de 782", "kost": "Waar zij ontbreekt is 'dit voorschrift "
     "geldt nog' een aanname. Waar zij er wél staat is zij hard: 116 voorschriften waren op "
     "de peildatum verlopen.",
     "gevolg": "Drie vergunningen dragen geen enkele geldende eis meer — hun vracht is niet "
               "nul maar onbekend."},
    {"veld": "hoedanigheid die niets zegt", "kost": "Het veld is gevuld in 780 van de 782 "
     "rijen, maar zegt bij zink 32 van de 35 keer 'Niet van toepassing'. Totaal of opgelost "
     "blijft dus onbeantwoord, en de KRW-norm geldt juist voor de opgeloste fractie.",
     "gevolg": "Het lab leest 'Niet van toepassing' als de totale fractie en markeert dat als "
               "aanname — een meting van de opgeloste fractie wordt níet toegerekend."},
    {"veld": "een werkende link naar het besluit", "kost": "De bron geeft bij 744 van de 782 "
     "voorschriften een URL naar de vergunning-pdf. Alle 61 unieke links geven HTTP 404: de "
     "documenten stonden bij RIWA-Maas en die site is herbouwd.",
     "gevolg": "Het veld belooft bronmateriaal dat niet op te halen is; de pagina toont de link "
               "daarom als dood in plaats van als bron."},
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

#: **Wat "de crosswalk" is.** Een vertaaltabel die parameternamen uit de Atlas afbeeldt op de
#: stoffen die dit lab van norm tot meting volgt. Alles wat daar niet in staat telt als
#: `buiten_crosswalk`. Dat is een afbakening en geen fout — maar één emmer voor alles wat
#: erbuiten valt gooit vier heel verschillende dingen bij elkaar, en daardoor leest "322 vallen
#: buiten de crosswalk" als "322 stoffen die dit lab negeert". Dat is niet wat er staat.
#:
#: **Het aantal staat hier niet meer uitgetypt**, en dat is dezelfde les als op `/kennisbasis`
#: met "de vier bronnen": tot 4 december 2026 stond er "vijf regels en drie stoffen", en dat
#: werd onwaar op het moment dat de tabel afgeleid ging worden — op een pagina waarvan het hele
#: punt is dat haar beweringen controleerbaar zijn. De getallen komen uit `crosswalk.regels` en
#: `crosswalk.stoffen` in het antwoord, en die worden afgeleid.
CROSSWALK_UITLEG = (
    "Een *crosswalk* is hier niets anders dan een vertaaltabel: welke parameternaam uit de "
    "Atlas hoort bij welke stof die dit lab van norm tot meting volgt. Sinds 4 december 2026 "
    "wordt die tabel afgeleid uit de Aquo-domeintabel en de verdichte meetset — hiervoor "
    "stonden er vijf regels met de hand in, en dat las jarenlang als een eigenschap van de "
    "bron. Wat erbuiten valt wordt niet stilzwijgend meegerekend, maar ook niet genegeerd — het "
    "wordt geteld, en hieronder uitgesplitst. Want een pH en een metaal staan allebei 'buiten "
    "de crosswalk' en dat zijn twee totaal verschillende dingen.")

#: De vier soorten die samen `buiten_crosswalk` vormen, met de regel waarmee ze worden
#: herkend. Allemaal afgeleid uit het voorschrift zelf, zodat de uitsplitsing niet uit de pas
#: kan lopen met de telling waar zij bij hoort.
BUITEN_SOORTEN = (
    {"id": "geen_vracht",
     "kop": "kan nooit een vracht zijn",
     "wat": "De eenheid is geen massa per tijd en geen massa per volume. Een zuurgraad, een "
            "temperatuur of een warmtelozing is een toestand, geen hoeveelheid stof; daar "
            "valt niets van op te tellen en niets aan toe te rekenen.",
     "gevolg": "Deze horen niet thuis in dezelfde emmer als 'stof die dit lab niet volgt'."},
    {"id": "somparameter",
     "kop": "somparameter",
     "wat": "Een optelling van stoffen onder één naam, zoals 'som 6 metalen (Zn, Cu, Pb, Ni, "
            "Cr, As)'. Meetellen náást de losse stoffen zou dubbeltellen.",
     "gevolg": "De stoffengraaf modelleert somparameters al mét hun delen, juist om dat "
               "zichtbaar te maken in plaats van het te laten gebeuren."},
    {"id": "geen_code",
     "kop": "geen geldige Aquo-code",
     "wat": "De parameternaam koppelt niet aan een geldige code in de Aquo-domeintabel, of "
            "aan een code die is ingetrokken. Zonder sleutel is er geen meting om tegen te "
            "leggen.",
     "gevolg": "Hier valt 'Zwevende stof' onder — met afstand de meest voorkomende parameter "
               "in dit register, en precies daarom een bevinding en geen voetnoot."},
    {"id": "zou_te_volgen",
     "kop": "zou te volgen zijn",
     "wat": "Een echte stof, met een geldige Aquo-code en een eenheid die naar een vracht is "
            "om te rekenen. Dat deze niet wordt gevolgd is uitsluitend een afbakening van dit "
            "lab.",
     "gevolg": "Dit is het getal dat de vraag beantwoordt 'kunnen we niet meer stoffen "
               "volgen?' — het antwoord is ja, en dit is hoeveel."},
)

#: De woorden bij de vier beelden. De getallen komen uit `uitleg()`.
UITLEG = {
    "velden": (
        "Dit lab las een vergunningvoorschrift jarenlang als vijf velden, en schreef op dat de "
        "rest 'niet in de bron staat'. De tabel heeft er 33. Drie van de negen die wij lieten "
        "liggen — hoedanigheid, geldigheidsduur, bewerkingsmethode — droegen precies wat wij "
        "elders als ontbrekend presenteerden. Het grootste gat in dit dossier zat dus een tijd "
        "lang in de vraag, niet in het antwoord. Wat ná die correctie overblijft is kleiner, "
        "maar echt, en staat hiernaast."),
    "trechter": (
        "Van alle voorschriften blijft maar een deel over waaruit een vracht per jaar te "
        "berekenen valt. Elke stap hieronder is een gat uit de tabel hierboven dat zich wreekt. "
        "De grootste afval is geen fout maar een afbakening: wat buiten de crosswalk valt telt "
        "als zodanig in plaats van stil mee te rekenen. Hoe breed die afbakening is staat "
        "hierboven en wordt afgeleid — tot 4 december 2026 waren het drie stoffen, en dat leek "
        "een eigenschap van de bron."),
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


def soort_buiten_crosswalk(voorschrift: dict, aquo_op_naam: dict | None = None) -> str:
    """In welke van de vier soorten valt dit voorschrift dat buiten de crosswalk ligt?

    Volgorde is betekenisvol: een somparameter in graden Celsius bestaat niet, maar een
    parameter zonder geldige code kán best een somparameter zijn — en dan is 'somparameter'
    het informatievere antwoord. Daarom eerst de eenheid, dan de som, dan de code.
    """
    eenheid = (voorschrift.get("eenheid") or "").strip().lower()
    if eenheid not in atlas_register_mod._VRACHT and eenheid not in atlas_register_mod._CONCENTRATIE:
        return "geen_vracht"
    naam = (voorschrift.get("parameter") or "").strip().lower()
    if naam.startswith("som ") or naam.startswith("som-"):
        return "somparameter"
    if (aquo_op_naam or {}).get(naam) is None:
        return "geen_code"
    return "zou_te_volgen"


def _atlas(cache_dir: str):
    from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
    return SmwkAtlasConnector(cache_dir=cache_dir).vergunningen_bij_punt(*MIDDEN, STRAAL_M)


def uitleg(cache_dir: str, _posten=None, peildatum: _date | None = None,
           parameters_pad: str | None = None, metingen_pad: str | None = None) -> dict:
    """De vier beelden, met hun getallen uit het echte register.

    `_posten` is er voor de test: zo is de afleiding te controleren zonder de Atlas te
    bevragen. Valt de bron weg, dan komt er een antwoord met `beschikbaar: False` en de reden —
    een uitlegpagina die stilletjes nullen toont is erger dan een die zegt dat zij niets weet.
    `peildatum` bepaalt welke voorschriften gelden; standaard vandaag.

    `metingen_pad` bepaalt hoe bréed de crosswalk is. Tot 4 december 2026 las deze pagina
    `atlas_register.CROSSWALK` — vijf regels, drie stoffen — en publiceerde dus "425 vallen
    buiten de crosswalk" terwijl `/kmg` en `/maaskaart` intussen met 105 stoffen rekenden. Twee
    publieke pagina's die elkaar tegenspreken over hetzelfde register is precies wat dit dossier
    elders bestrijdt. Zonder meetset blijft de illustratieve basis over, en dat staat er dan bij.
    """
    peil = peildatum or _date.today()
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

    geldig_nu = [v for v in ontdubbeld if geldigheid_mod.geldt_op(v, peil)]

    # De uitsplitsing van `buiten_crosswalk`. Zonder de Aquo-referentie valt het onderscheid
    # tussen "geen geldige code" en "zou te volgen zijn" niet te maken; dan komt de hele rest
    # als `geen_code` door, en dat zegt de uitkomst er zelf bij.
    aquo_op_naam = {}
    aquo_geladen = False
    ref = {}
    if parameters_pad:
        ref = kmg_lozingsmodel.laad_parameters(parameters_pad)
        aquo_op_naam = ref.get("op_naam") or {}
        aquo_geladen = bool(ref.get("beschikbaar"))

    # Dezelfde crosswalk die `kmg/service.beeld()` opbouwt, langs dezelfde weg — niet een
    # tweede afleiding die ernaast kan gaan lopen.
    crosswalk = dict(atlas_register_mod.CROSSWALK)
    crosswalk_afgeleid = False
    if aquo_geladen and metingen_pad:
        gemeten = kmg_metingen.laad(metingen_pad)
        if gemeten.get("beschikbaar"):
            crosswalk = kmg_stoffenkeuze.crosswalk(
                ref, kmg_stoffenkeuze.gemeten_codes(gemeten))
            crosswalk_afgeleid = True

    buiten = []
    for v in geldig_nu:
        naam = (v.get("parameter") or "").strip().lower()
        if naam == "debiet" or crosswalk.get(naam):
            continue
        buiten.append(v)
    uitsplitsing = {s["id"]: 0 for s in BUITEN_SOORTEN}
    voorbeelden = {s["id"]: [] for s in BUITEN_SOORTEN}
    for v in buiten:
        soort = soort_buiten_crosswalk(v, aquo_op_naam)
        uitsplitsing[soort] += 1
        naam = (v.get("parameter") or "").strip()
        if naam and naam not in voorbeelden[soort] and len(voorbeelden[soort]) < 6:
            voorbeelden[soort].append(naam)

    # De trechter: dezelfde telling die `atlas_register._post` bijhoudt, over het hele register.
    telling = {"vracht_direct": 0, "vracht_uit_concentratie": 0, "onbepaald": 0,
               "buiten_crosswalk": 0, "meerdere_grenswaarden": 0}
    met_debiet = 0
    for p in posten:
        rij = atlas_register_mod._post(p, telling, peil, crosswalk)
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
            "geldig_op_peildatum": len(geldig_nu),
            "met_url": sum(1 for v in ruw if v.get("url")),
            "unieke_urls": len({v["url"] for v in ruw if v.get("url")}),
            "velden_in_bron": smwk_atlas.VOORSCHRIFT_KOLOMMEN_IN_BRON,
            "velden_opgevraagd": len(smwk_atlas._VOORSCHRIFT_VELDEN.split(",")),
            "velden_opgevraagd_voorheen": smwk_atlas.VOORSCHRIFT_VELDEN_VOORHEEN,
            "parameters": len({v.get("parameter") for v in ontdubbeld if v.get("parameter")}),
            "met_debiet": met_debiet,
        },
        "velden": VELDEN,
        "gaten": GATEN,
        # Wat "buiten de crosswalk" werkelijk is: vier verschillende dingen in één emmer.
        "crosswalk": {
            "uitleg": CROSSWALK_UITLEG,
            "regels": len(crosswalk),
            "stoffen": sorted(set(crosswalk.values())),
            # Of de tabel is afgeleid of op de illustratieve basis is teruggevallen. Een pagina
            # die 5 regels toont waar de rest van het lab met 105 stoffen rekent, hoort te
            # zeggen waarom.
            "afgeleid": crosswalk_afgeleid,
            "herkomst": ("afgeleid uit de Aquo-domeintabel en de verdichte meetset met de regel "
                         "in kmg/stoffenkeuze.py" if crosswalk_afgeleid else
                         "teruggevallen op de illustratieve basis van gebruiksruimte; geen "
                         "parameterreferentie of meetset meegegeven"),
            "buiten_totaal": len(buiten),
            "soorten": [{**s, "aantal": uitsplitsing[s["id"]],
                         "voorbeelden": voorbeelden[s["id"]]} for s in BUITEN_SOORTEN],
            "aquo_geladen": aquo_geladen,
            "reden": None if aquo_geladen else
                     "zonder de Aquo-domeintabel is 'geen geldige code' niet van 'zou te "
                     "volgen zijn' te onderscheiden; alles valt dan in de eerste",
        },
        "eenheden": tel("eenheid", ontdubbeld)[:8],
        "bemonstering": tel("bemonstering", ontdubbeld)[:6],
        "parameters_top": tel("parameter", ontdubbeld)[:8],
        # De trechter als stappen: elke stap zegt hoeveel er overblijft en waarom de rest afvalt.
        "trechter": [
            {"stap": "in het register", "n": len(ruw),
             "wat": "alle voorschriften zoals de bron ze levert"},
            {"stap": "na ontdubbelen", "n": len(ontdubbeld),
             "wat": f"{len(ruw) - len(ontdubbeld)} rijen zijn letterlijke herhalingen"},
            {"stap": "geldig op de peildatum", "n": len(geldig_nu),
             "wat": f"{len(ontdubbeld) - len(geldig_nu)} vallen af: de einddatum in de bron is "
                    "gepasseerd of de begindatum ligt nog in de toekomst"},
            {"stap": "stof die dit lab volgt", "n": len(geldig_nu) - telling["buiten_crosswalk"],
             # Het aantal gevolgde stoffen staat hier niet getypt maar komt uit de crosswalk
             # zelf. "De keuze om drie stoffen te volgen" stond er tot 4 december 2026, en was
             # vanaf de verbreding naar 105 onwaar op een pagina die over datakwaliteit gaat.
             "wat": f"{telling['buiten_crosswalk']} vallen buiten de crosswalk — geen fout maar "
                    f"de afbakening tot de {len(set(crosswalk.values()))} stoffen die dit lab "
                    "naast een norm of doel én een meting kan leggen"},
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
        # De geldigheid als eigen blok: 'geldig' betekent hier grotendeels 'geen einddatum',
        # en dat onderscheid wegpoetsen zou de aanname onzichtbaar maken.
        "geldigheid": {
            "peildatum": peil.isoformat(),
            "telling": geldigheid_mod.telling(ruw, peil),
            "reden": geldigheid_mod.REDEN,
            "volledig_verlopen": sorted(
                {(p.get("naam") or "") for p in posten
                 if (p.get("voorschriften") or [])
                 and all(geldigheid_mod.status(v, peil) == geldigheid_mod.VERLOPEN
                         for v in p["voorschriften"])}),
        },
        "uitleg": UITLEG,
        "herkomst": HERKOMST,
    }
