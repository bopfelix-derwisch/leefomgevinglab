"""De aannames waarop elke uitkomst van dit lab rust, met hun gevoeligheid.

Het agentprofiel vraagt een toezichtsaanpak "op basis van mogelijke aannames". Dat is pas iets
waard als de aannames erbij staan — en niet als een disclaimerblok maar per stuk, met **wat er
gebeurt als zij onjuist is** en **hoe je dat zou toetsen**. Een aanname zonder gevoeligheid is
een slag om de arm; een aanname mét gevoeligheid is een onderzoeksvraag met een prijskaartje.

Elke aanname hieronder is er een die dit lab werkelijk maakt, met de plek in de code waar zij
staat. Ze zijn niet voor deze pagina verzonnen: `herkomst` wijst naar de module die haar
toepast, zodat je kunt nagaan dat zij echt wordt gemaakt en niet alleen beleden.

`drukt_op` bepaalt of een aanname bij dít dossier hoort. Een aanname die altijd wordt getoond
wordt niet gelezen; een aanname die alleen verschijnt als zij werkelijk op de uitkomst drukt,
is een mededeling.
"""
from datetime import date

from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid
from leefomgevinglab.usecases.kmg import toerekening

#: De namen waaronder de Atlas een fosforeis schrijft. Kort en nagekeken: de Aquo-domeintabel
#: kent `Ptot` alleen als "fosfor totaal", maar een vergunning schrijft het ook voluit.
_FOSFOR = {"fosfor totaal", "fosfor", "fosfaat", "totaal fosfaat", "fosfor (totaal)"}

#: Drie niveaus, en het verschil zit in wat er omvalt. `hoog` = de uitkomst kántelt (een
#: oordeel wordt een ander oordeel), `midden` = de uitkomst schuift (een getal wordt een ander
#: getal), `laag` = de uitkomst blijft staan maar wordt minder scherp.
GEVOELIGHEDEN = ("hoog", "midden", "laag")


def _heeft_fractiegevoelige_stof(vestiging, context) -> bool:
    from .vragen import FRACTIE_BEPALEND, GEEN_FRACTIE
    return any((v.get("parameter") or "").strip().lower() in FRACTIE_BEPALEND
               and (v.get("hoedanigheid") or "").strip().lower() in GEEN_FRACTIE
               for v in (vestiging.get("voorschriften") or []))


def _ligt_in_de_toerekening(vestiging, context) -> bool:
    owl = context.get("waterlichaam")
    return bool(owl) and owl in dict(toerekening.STROOMVOLGORDE)


def _telt_binnen_eigen_waterlichaam(vestiging, context) -> bool:
    """De grofmazigheid bijt pas als er een overschrijding in hetzelfde waterlichaam staat."""
    owl = context.get("waterlichaam")
    if not owl:
        return False
    return any(o.get("waterlichaam") == owl for o in (context.get("overschrijdingen") or []))


def _heeft_meerdere_grenswaarden(vestiging, context) -> bool:
    gezien: dict[tuple, int] = {}
    for v in vestiging.get("voorschriften") or []:
        sleutel = ((v.get("parameter") or "").strip().lower(),
                   (v.get("eenheid") or "").strip().lower())
        gezien[sleutel] = gezien.get(sleutel, 0) + 1
    return any(n > 1 for n in gezien.values())


def _heeft_verlopen(vestiging, context) -> bool:
    peil = context.get("peildatum") or date.today()
    return geldigheid.telling(vestiging.get("voorschriften") or [], peil)[geldigheid.VERLOPEN] > 0


def _heeft_open_einde(vestiging, context) -> bool:
    peil = context.get("peildatum") or date.today()
    return geldigheid.telling(vestiging.get("voorschriften") or [], peil)[geldigheid.ONBEKEND] > 0


def _heeft_fosfor(vestiging, context) -> bool:
    """Drukt alleen als deze vergunning werkelijk een fosforeis draagt."""
    return any((v.get("parameter") or "").strip().lower() in _FOSFOR
               for v in (vestiging.get("voorschriften") or []))


def _altijd(vestiging, context) -> bool:
    return True


AANNAMES = (
    {
        "id": "hoedanigheid_totaal",
        "aanname": "Een hoedanigheid die geen fractie noemt wordt gelezen als de tótale fractie.",
        "nodig_voor": "het naast elkaar leggen van een vergunde grenswaarde en een KRW-meting",
        "als_onjuist": ("De toerekening voor deze stof vervalt. De KRW-norm geldt op de "
                        "opgeloste fractie; is het voorschrift óók op de opgeloste fractie "
                        "geschreven, dan vergelijkt dit lab twee verschillende grootheden en "
                        "is elk percentage betekenisloos. Dit raakt niet één stof maar "
                        "álle twaalf metalen met een chemische KRW-norm: er is er geen "
                        "waarvan die norm op de totale fractie staat."),
        "gevoeligheid": "hoog",
        "toetsen_met": "vraag `fractie_onbepaald`",
        "herkomst": "kmg/lozingsmodel.HOEDANIGHEID_AANNAME",
        "drukt_op": _heeft_fractiegevoelige_stof,
    },
    # Twee aannames over geldigheid en met opzet niet één: zij dragen een ander risico. Iets
    # uitsluiten dat tóch bindt verandert het oordeel; iets laten meetellen waarvan het einde
    # onbekend is maakt het oordeel ruimer maar niet anders. Samengevoegd zou élke vergunning
    # in dit register op "hoog" uitkomen, en dan onderscheidt de gevoeligheid niets meer.
    {
        "id": "geldt_nog_verlopen",
        "aanname": ("Een voorschrift waarvan de einddatum is gepasseerd telt niet meer mee in "
                    "de vergunde vracht."),
        "nodig_voor": "een som die zegt wat er vandaag vergund is",
        "als_onjuist": ("Is de eis stilzwijgend verlengd of vervangen door een gelijkluidende, "
                        "dan sluit dit lab hem ten onrechte uit en is de vergunde vracht te "
                        "laag. Bij drie vergunningen in dit register valt dan álles weg."),
        "gevoeligheid": "hoog",
        "toetsen_met": "vraag `vervangend_besluit`",
        "herkomst": "usecases/voorschrift_geldigheid.TELT_MEE",
        "drukt_op": _heeft_verlopen,
    },
    {
        "id": "geldt_nog_open",
        "aanname": "Een voorschrift zonder einddatum geldt op de peildatum nog.",
        "nodig_voor": "elke som over het register op een peildatum",
        "als_onjuist": ("De vergunde vracht is hier te hoog. Het oordeel kantelt er niet van — "
                        "een te ruime bovengrens blijft een bovengrens — maar hij wordt wel "
                        "minder scherp. Dit raakt 620 van de 782 rijen in het register."),
        "gevoeligheid": "midden",
        "toetsen_met": "vraag `einddatum_onbekend`",
        "herkomst": "usecases/voorschrift_geldigheid.ONBEKEND",
        "drukt_op": _heeft_open_einde,
    },
    {
        # Erbij gekomen met de verbreding van 4 december 2026. Fosfor totaal is de enige nieuwe
        # stof waarbij een kéuze nodig was in plaats van een regel: de bron draagt drie reeksen
        # en het KRW-doel zegt niet welke hij bedoelt.
        "id": "fosfor_hoedanigheid",
        "aanname": ("Van de drie fosforreeksen in de bron wordt `P` (uitgedrukt in fosfor) "
                    "tegen het KRW-doel gelegd, niet `Pnf` (opgelost) of `pg` (particulair "
                    "gebonden)."),
        "nodig_voor": "het toetsen van fosfor totaal aan het doel per waterlichaam",
        "als_onjuist": ("Het doel geldt op het zomergemiddelde van het hele water, dus `P` is "
                        "de reeks die erbij hoort — maar de bron zégt dat niet. Bedoelt het "
                        "waterprogramma de opgeloste fractie, dan toetst dit lab tegen een "
                        "systematisch hogere waarde en valt het oordeel te streng uit. Van de "
                        "1301 `P`-metingen tegen 630 `Pnf` is de eerste bovendien veel breder "
                        "gedekt (91 tegen 47 meetpunten)."),
        "gevoeligheid": "midden",
        "toetsen_met": ("de grondslag in het waterprogramma van de beheerder; de KRW-doelen in "
                        "het Waterkwaliteitsportaal dragen geen hoedanigheid"),
        "herkomst": "kmg/service.HOEDANIGHEID_VERGELIJKBAAR",
        "drukt_op": _heeft_fosfor,
    },
    {
        "id": "stroomvolgorde",
        "aanname": ("De volgorde waarin de Maaswaterlichamen op elkaar volgen is een keuze van "
                    "dit lab; geen bron legt haar vast."),
        "nodig_voor": "de vraag of deze lozing bovenstrooms van een meetpunt ligt",
        "als_onjuist": ("Een vergunning telt mee bij een meetpunt waar zij niet op uitkomt, of "
                        "andersom. Het Julianakanaal en de Midden-Limburgse kanalen staan er "
                        "niet in en vallen daarmee buiten elke toerekening."),
        "gevoeligheid": "midden",
        "toetsen_met": "bevestiging van de hydrologische volgorde bij de waterbeheerder",
        "herkomst": "kmg/toerekening.STROOMVOLGORDE",
        "drukt_op": _ligt_in_de_toerekening,
    },
    {
        "id": "jaarafvoer",
        "aanname": "De jaarafvoer per waterlichaam is een vaste labwaarde, geen gemeten reeks.",
        "nodig_voor": "het omrekenen van een vergunde vracht naar een concentratiebijdrage",
        "als_onjuist": ("De bijdrage schaalt recht evenredig mee: een afvoer die in "
                        "werkelijkheid de helft is, verdubbelt het toegerekende aandeel. Bij "
                        "laagwater is dat verschil het grootst, en dat is juist het moment "
                        "waarop een norm onder druk staat."),
        "gevoeligheid": "midden",
        "toetsen_met": "een afvoerreeks over dezelfde periode als de meting",
        "herkomst": "kmg/service.DEBIET_M3_S",
        "drukt_op": _ligt_in_de_toerekening,
    },
    {
        "id": "zelfde_waterlichaam",
        "aanname": ("Een lozing op hetzelfde waterlichaam als het meetpunt telt mee, ook als "
                    "zij daarbinnen stroomafwaarts ligt."),
        "nodig_voor": "een toerekening zonder stromingsmodel",
        "als_onjuist": ("Deze vestiging wordt meegeteld bij een overschrijding die zij "
                        "onmogelijk kan hebben beïnvloed. Binnen één waterlichaam is de "
                        "richting hier niet vastgesteld."),
        "gevoeligheid": "hoog",
        "toetsen_met": "de onderlinge ligging van lozingspunt en meetpunt langs de rivier",
        "herkomst": "kmg/toerekening.is_bovenstrooms",
        "drukt_op": _telt_binnen_eigen_waterlichaam,
    },
    {
        "id": "maximum_niet_som",
        "aanname": ("Staan er meerdere grenswaarden voor dezelfde stof, dan geldt de ruimste "
                    "als bovengrens — ze worden niet opgeteld."),
        "nodig_voor": "een bovengrens per stof per vergunning",
        "als_onjuist": ("Zijn het eisen voor verschillende lozingspunten die naast elkaar "
                        "gelden, dan is de werkelijke bovengrens hoger dan hier staat."),
        "gevoeligheid": "midden",
        "toetsen_met": "vraag `meetperiode_onbekend`, plus de vraag op welk punt elke eis slaat",
        "herkomst": "gebruiksruimte/atlas_register._post",
        "drukt_op": _heeft_meerdere_grenswaarden,
    },
    {
        "id": "peildatum_vandaag",
        "aanname": "De peildatum is de dag waarop deze pagina wordt opgevraagd.",
        "nodig_voor": "het bepalen welke voorschriften gelden",
        "als_onjuist": ("Wie een inspectie voorbereidt over een periode in het verleden moet "
                        "die datum opgeven; anders wordt een eis die tóen gold hier als "
                        "verlopen gepresenteerd."),
        "gevoeligheid": "laag",
        "toetsen_met": "de peildatum expliciet meegeven aan het eindpunt",
        "herkomst": "usecases/vthagent/service.advies",
        "drukt_op": _altijd,
    },
)


def actieve_aannames(vestiging: dict, context: dict | None = None) -> list[dict]:
    """De aannames die op dít dossier drukken, zwaarste gevoeligheid eerst.

    `drukt_op` gaat niet mee naar buiten: dat is een functie en geen gegeven, en de uitvoer van
    deze module moet als JSON over de lijn kunnen.
    """
    ctx = context or {}
    uit = [{k: v for k, v in a.items() if k != "drukt_op"}
           for a in AANNAMES if a["drukt_op"](vestiging, ctx)]
    return sorted(uit, key=lambda a: (GEVOELIGHEDEN.index(a["gevoeligheid"]), a["id"]))
