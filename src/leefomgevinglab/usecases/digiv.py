"""Digi-V, de altijd actuele vergunning, naast CIM-VTH-Flo en het REV.

**Digi-V®** is de applicatie van het programma Altijd Actuele Digitale Vergunning (AADV) van de
provincie Zuid-Holland en DCMR. Er staan de geldende (milieu)vergunningvoorschriften per bedrijf
in, geconsolideerd over alle besluiten heen. DCMR en OZHZ werkten er als eersten mee.

**Waar het model vandaan komt.** Een gepubliceerd Digi-V-informatiemodel is niet gevonden. Het
model hieronder is afgeleid uit de **API-typen die Digi-V zelf publiek serveert**: de frontend op
digi-v.nl levert een source map mee met `src/api/generated/digiVAPI.schemas.ts`, door orval
gegenereerd uit de OpenAPI-specificatie van de Digi-V API (versie 1.0). Het is dus het
gegevensmodel van de **API**, niet een conceptueel informatiemodel, en het laat geen
databasetabellen zien. De Digi-V API zelf is niet bevraagd: toegang loopt via inlog per
omgevingsdienst (tenant).

`digiv_model.json` is een momentopname (2026-12-08) van dat afgeleide model: per entiteit de
velden met type en verplichting. Het gebruikersobject is weggelaten. `parse_schemas()` maakt die
momentopname; `tests/test_digiv_live.py` leidt haar opnieuw af uit de live frontend en laat zien
wanneer Digi-V het model wijzigt.

**Scheiding.** Wat in het model staat (`digiv`, met veldnamen) is na te slaan in de momentopname.
Wat het lab erin leest (`observatie`, `BEVINDINGEN`) staat apart.
"""
import json
import re
from pathlib import Path

MODEL = json.loads((Path(__file__).parent / "digiv_model.json").read_text())
PEILDATUM = "2026-12-08"

BRONNEN = {
    "digiv": {"naam": "Digi-V® -- API-gegevensmodel", "soort": "API-gegevensmodel (afgeleid)",
              "houder": "Provincie Zuid-Holland en DCMR (programma AADV)",
              "versie": f"Digi-V API, OpenAPI 1.0; frontend van digi-v.nl, peildatum {PEILDATUM}",
              "vindplaats": "digi-v.nl -- de door de frontend geserveerde API-typen "
                            "(digiVAPI.schemas.ts, gegenereerd door orval)",
              "rol": "de vergunning zelf: besluiten, voorschriften en overwegingen per bedrijf, "
                     "altijd actueel geconsolideerd"},
    "cim": {"naam": "CIM-VTH-Flo", "soort": "conceptueel informatiemodel", "houder": "Geonovum",
            "versie": "1.0, begrippenkader VTH",
            "vindplaats": "github.com/Geonovum/vth-cim-flo",
            "rol": "de kapstok: begrippen en relaties voor het hele VTH-domein"},
    "rev": {"naam": "REV -- IMEV-berichtschema", "soort": "informatiemodel + berichtschema",
            "houder": "Rijkswaterstaat / Geonovum", "versie": "IMEV 3.0",
            "vindplaats": "rev-portaal.nl/oas/imev30-schema.yaml",
            "rol": "themaregister externe veiligheid: risicobronnen, met een verwijzing naar de "
                   "vergunning maar zonder de vergunning zelf"},
}

# De API: wat er is, en wat bewust niet is gedaan.
API = {
    "basis": "https://digi-v.nl/api/v1.0",
    "groepen": {
        "fix": "de vaste structuur van de vergunning: bedrijf, bevoegd gezag, besluit, "
               "hoofdstuk, paragraaf, subparagraaf, voorschrift, met hun lineage en de "
               "koppeltabellen die de structuur per besluit vastleggen",
        "dyn": "beheerlijsten en koppelingen: activiteitcategorie, installatietype, labels, "
               "historische besluiten, bedrijfsactiviteit, bedrijfsinstallatie, "
               "voorschrift-activiteit-installatie, en de standaardteksten (std)",
        "oth": "overig: grondslag, besluittype, besluitgrondslag, hoofdstukreservering",
    },
    "spec": "/spec (de API publiceert haar eigen OpenAPI-specificatie)",
    "bevraging": "generiek: per resource een lijst met filter (eq, ilike, in, is_null, ...) en "
                 "sortering, plus ophalen, aanmaken, wijzigen en verwijderen per object",
    "toegang": "inlog per omgevingsdienst (tenant). Een publieke open-data-API voor de "
               "vergunningen is niet gevonden.",
    "niet_gedaan": "De Digi-V API is voor deze analyse niet bevraagd; het lab heeft geen "
                   "toegang en zoekt die ook niet langs een omweg.",
}


def parse_schemas(ts: str) -> dict:
    """Leid entiteiten en enums af uit door orval gegenereerde TypeScript-typen.

    Gebruikt voor de momentopname en door de live test. Laat `*Optional`-varianten (de
    PATCH-lichamen), filter/sortering en het gebruikersobject weg.
    """
    weg = {"FilterSchema", "SortSchema", "GebruikerSchema"}
    ent = {}
    for naam, body in re.findall(r"export (?:interface|type) (\w+Schema)\s*=?\s*\{(.*?)\n\}",
                                 ts, re.S):
        if naam in weg or naam.endswith("Optional"):
            continue
        velden = {}
        for veld, opt, typ in re.findall(r"^\s*(\w+)(\??):\s*(.+?);\s*$", body, re.M):
            velden[veld] = {"type": typ.replace(" | null", ""), "verplicht": not opt,
                            "nullable": "null" in typ}
        ent[naam[:-6]] = velden
    enums = {}
    for naam, body in re.findall(r"export const (\w+) = \{(.*?)\} as const", ts, re.S):
        if "Optional" not in naam:
            enums[naam] = re.findall(r":\s*'([^']+)'", body)
    return {"entiteiten": ent, "enums": enums}


# Hoe 'altijd actueel' in het model werkt. Elke stap noemt de velden waar hij op leunt.
ACTUEEL = [
    {"kop": "Elk object heeft een vaste identiteit en een keten van versies",
     "tekst": "Bedrijf, bevoegd gezag, besluit, hoofdstuk, paragraaf, subparagraaf en "
              "voorschrift hebben een Lineage: de identiteit die blijft. Elke wijziging is een "
              "nieuwe versie met een eigen ID, een verwijzing naar de vorige en de volgende, en "
              "een volgnummer.",
     "velden": ["Voorschrift.Lineage", "Voorschrift.Vorig", "Voorschrift.Volgend",
                "Voorschrift.Index"]},
    {"kop": "Vigerend is: geen opvolger, niet gestopt, geen ontwerp",
     "tekst": "Een voorschrift geldt als het geen volgende versie heeft, de keten niet is "
              "gestopt en het geen ontwerp is. Een ingetrokken voorschrift blijft bestaan met "
              "een eigen status. Zo is de geldende vergunning een vraag aan de data, geen "
              "document dat iemand bijhoudt.",
     "velden": ["Voorschrift.Volgend", "Voorschrift.Stop_Lineage", "Voorschrift.Ontwerp",
                "Voorschrift.ObjectStatus"]},
    {"kop": "Het besluit doorloopt ontwerp, bevroren, opmerking, publicatie",
     "tekst": "Een besluit heeft een status. Het laatst gepubliceerde besluit van een bedrijf is "
              "het vigerende. Een besluittype kan aangeven dat het een wijziging zonder besluit "
              "is.",
     "velden": ["Besluit.Status", "Besluit.Type", "BesluitType.Wijziging_zonder_besluit"]},
    {"kop": "De structuur ligt per besluit vast",
     "tekst": "Vier koppeltabellen leggen vast welk hoofdstuk, welke paragraaf, subparagraaf en "
              "welk voorschrift in welk besluit staat, in welke volgorde, en of het in dat "
              "besluit eigen is of uit een publicatie komt. Zo kan één voorschrift in meerdere "
              "besluiten terugkomen zonder gekopieerd te worden.",
     "velden": ["HB.Besluit", "PHB.Rang", "SPPB.Type", "VSPB.Voorschrift"]},
    {"kop": "Geldigheid per voorschrift, inclusief beroep",
     "tekst": "Een voorschrift heeft een eigen begin- en einddatum, en vlaggen voor een "
              "ingediend beroep en een voorlopige voorziening. Geldigheid is dus niet alleen "
              "een eigenschap van het besluit.",
     "velden": ["Voorschrift.Begin_Geldigheid", "Voorschrift.Eind_Geldigheid",
                "Voorschrift.Beroep_Ingediend", "Voorschrift.Voorlopige_Voorziening"]},
    {"kop": "Oude vergunningen gaan mee, met hun oorspronkelijke nummer",
     "tekst": "Besluiten van vóór Digi-V staan als historisch besluit met nummer, datum en "
              "omschrijving. Een voorschrift verwijst ernaar en bewaart zijn oorspronkelijke "
              "voorschriftnummer.",
     "velden": ["HistorischBesluit.Besluit_Nummer",
                "VoorschriftHistorischBesluit.Origineel_voorschriftnummer"]},
]

# Begrip voor begrip. `velden` zijn Digi-V-velden uit de momentopname; een test controleert ze.
# `naar_stelsel`: kan Digi-V dit gegeven leveren in de vorm die rMBA/REV/GIR nodig hebben?
VERGELIJKING = [
    {"begrip": "De vergunning als besluit",
     "cim": "TOESTEMMING en BESLUIT, elk met een eigen identiteit",
     "digiv": "Besluit met een vaste identiteit (Lineage) en versies, Besluit_Datum, begin- en "
              "einddatum, Status, Type, en vier kenmerken: Zaaknummer, Ons_Kenmerk, Uw_Kenmerk "
              "en OLO_Nummer",
     "velden": ["Besluit.Lineage", "Besluit.Besluit_Datum", "Besluit.Begin_Geldigheid",
                "Besluit.Zaaknummer", "Besluit.Ons_Kenmerk", "Besluit.OLO_Nummer"],
     "rev": "basisVergunningNummer (verplicht, maar mag een reden zijn) en "
            "datumVergunningOfMelding; geen besluit als object",
     "naar_stelsel": "ja",
     "observatie": "Digi-V draagt precies wat het rMBA mist: een identificatie van het besluit. "
                   "Maar er is er niet één, er zijn er vier, en het OLO-nummer stamt uit het "
                   "stelsel van vóór de Omgevingswet. Een veld voor het DSO-verzoeknummer is "
                   "er niet."},
    {"begrip": "Het voorschrift",
     "cim": "SPECIFIEK VOORSCHRIFT",
     "digiv": "Voorschrift met tekst, een nummer van maximaal 3 tekens, een eigen lineage en "
              "geldigheid; daaraan definities, emissie/immissie-gegevens, labels en koppelingen "
              "met andere voorschriften",
     "velden": ["Voorschrift.Voorschrift", "Voorschrift.Nummer", "Definitie.Definitie",
                "EmImIssie.Gegeven", "VoorschriftLabel.Label", "VoorschriftKoppeling.Voorschrift_1"],
     "rev": "geen: het REV kent geen voorschriften",
     "naar_stelsel": "ja",
     "observatie": "Het hart van Digi-V en het gat in de andere twee. Het voorschriftnummer is "
                   "maximaal 3 tekens en alleen uniek binnen zijn plek in het besluit: wie een "
                   "voorschrift van buiten wil aanwijzen, heeft de lineage nodig, niet het "
                   "nummer."},
    {"begrip": "De overweging",
     "cim": "OVERWEGING",
     "digiv": "inhoudelijke overweging per hoofdstuk, plus algemene en overige overweging, "
              "toetsingskader, begrippen en conclusie als tekst op het besluit",
     "velden": ["OverwegingHoofdstuk.InhoudelijkeOverweging", "Besluit.Algemene_Overweging",
                "Besluit.Toetsingskader", "Besluit.Conclusie"],
     "rev": "geen",
     "naar_stelsel": "ja",
     "observatie": "Gestructureerd per hoofdstuk, maar als tekst. Welke overweging bij welk "
                   "voorschrift hoort, ligt alleen vast via het hoofdstuk."},
    {"begrip": "Het type activiteit",
     "cim": "ACTIVITEIT",
     "digiv": "ActiviteitCategorie: een eigen lijst per omgevingsdienst met een vlag "
              "'landelijk', vrije tekst, zonder code",
     "velden": ["ActiviteitCategorie.Activiteit_Categorie", "ActiviteitCategorie.Landelijk",
                "ActiviteitCategorie.Tenant"],
     "rev": "idActiviteitTR: per objecttype één vaste IMOW-code",
     "naar_stelsel": "nee",
     "observatie": "Geen IMOW-code. Wat het rMBA en het REV als sleutel gebruiken, kent Digi-V "
                   "niet; de activiteit is een eigen label."},
    {"begrip": "Het uitvoeren van een activiteit, en waar het voorschrift over gaat",
     "cim": "ACTIVITEITUITVOERING, en de relatie van een voorschrift tot de activiteit",
     "digiv": "BedrijfActiviteit (een activiteitcategorie bij een bedrijf) en "
              "VoorschriftActiviteitInstallatie: de koppeling van een voorschrift aan een "
              "bedrijfsactiviteit én een installatie",
     "velden": ["BedrijfActiviteit.Activiteit_categorie",
                "VoorschriftActiviteitInstallatie.Bedrijf_activiteit",
                "VoorschriftActiviteitInstallatie.Bedrijf_installatie",
                "VoorschriftActiviteitInstallatie.Voorschrift_lineage"],
     "rev": "de activiteit zit in het objecttype; geen relatie naar voorschriften",
     "naar_stelsel": "deels",
     "observatie": "De brug die CIM en rMBA nodig hebben, bestaat in het API-model: welk "
                   "voorschrift geldt voor welke activiteit op welke installatie. In de "
                   "huidige app is ze nog niet in gebruik: het beheerscherm voor activiteiten is "
                   "leeg. Volgens de AADV-nieuwsbrief (oktober 2024) moet die koppeling uit de "
                   "gestructureerde aanvraag (AAGA) komen."},
    {"begrip": "De installatie",
     "cim": "VTH-OBJECT, een ruimtelijk object of samenstelling",
     "digiv": "InstallatieType (eigen lijst) en BedrijfInstallatie (naam en type bij een "
              "bedrijf); geen locatie, geen geometrie",
     "velden": ["InstallatieType.Installatie_Type", "BedrijfInstallatie.Naam",
                "BedrijfInstallatie.Installatie_type"],
     "rev": "een SevesoInrichting met onderdelen ('heeft'), elk met geometrie",
     "naar_stelsel": "deels",
     "observatie": "Digi-V kent de installatie bij naam, het REV bij plek. Zonder gedeelde "
                   "sleutel blijven het twee lijsten over hetzelfde terrein."},
    {"begrip": "Het bedrijf",
     "cim": "BETROKKENE, NIET-NATUURLIJK PERSOON, VESTIGING",
     "digiv": "Bedrijf met naam, adres als tekst, locatienummer, branche, en een KvK-nummer "
              "dat niet verplicht is; geen vestigingsnummer",
     "velden": ["Bedrijf.KVKNummer", "Bedrijf.Locatienummer", "Bedrijf.Straatnaam",
                "Bedrijf.Branche"],
     "rev": "kvkNummerExploitant en vestigingsnummerExploitant, in 2 objecttypen",
     "naar_stelsel": "deels",
     "observatie": "Het KvK-nummer is de enige sleutel naar de andere registers, en het is "
                   "optioneel. Het vestigingsnummer, dat het rMBA gebruikt, ontbreekt."},
    {"begrip": "De plek",
     "cim": "GEO-OBJECT",
     "digiv": "alleen het adres als tekst (straat, huisnummer, postcode, plaats); geen "
              "BAG-identificatie, geen geometrie",
     "velden": ["Bedrijf.Postcode", "Bedrijf.Huisnummer"],
     "rev": "eigen geometrie (verplicht in 24 objecttypen); BAG in 2",
     "naar_stelsel": "nee",
     "observatie": "Een vergunning die nergens op de kaart staat. Voor het rMBA, waar de "
                   "geometrie verplicht en leidend is, levert Digi-V niets."},
    {"begrip": "Het bevoegd gezag",
     "cim": "VTH-INSTANTIE",
     "digiv": "BevoegdGezag als eigen lijst: een naam van maximaal 100 tekens, met versies; "
              "geen OIN",
     "velden": ["BevoegdGezag.Naam", "BevoegdGezag.Landelijk", "Bedrijf.BevoegdGezag"],
     "rev": "bevoegdGezag als bestuurslaag, nergens verplicht",
     "naar_stelsel": "deels",
     "observatie": "Een naam in plaats van een sleutel. Het rMBA eist het OIN; dat moet bij "
                   "het overzetten worden opgezocht."},
    {"begrip": "De stof en de norm",
     "cim": "geen eigen begrip in het begrippenkader",
     "digiv": "EmImIssie: één tekstveld 'Gegeven' bij een voorschrift",
     "velden": ["EmImIssie.Gegeven", "EmImIssie.Voorschrift"],
     "rev": "maatgevendeStof met CAS-nummer of stofcategorie",
     "naar_stelsel": "nee",
     "observatie": "Emissie- en immissiegegevens staan bij het voorschrift, maar als vrije "
                   "tekst: geen stof, geen eenheid, geen waarde. Een norm uit Digi-V is te lezen, "
                   "niet te rekenen."},
    {"begrip": "De grondslag",
     "cim": "ALGEMEEN VERBINDEND VOORSCHRIFT (de regel waar het besluit op steunt)",
     "digiv": "Grondslag: een lijst van vijf domeinen (Bodem, Milieu, Natuur, Ruimtelijke "
              "ordening, Water), per hoofdstuk en per besluit",
     "velden": ["Grondslag.Naam", "Hoofdstuk.Grondslag", "BesluitGrondslag.Grondslag"],
     "rev": "geen",
     "naar_stelsel": "nee",
     "observatie": "'Grondslag' betekent hier het domein, niet het wetsartikel. Wie de naam "
                   "overneemt, neemt een andere betekenis over."},
    {"begrip": "Historie",
     "cim": "geen eigen begrip in het begrippenkader",
     "digiv": "volledig: elke versie blijft bestaan in de lineage-keten, met wie en wanneer "
              "op de meta-objecten, en historische besluiten voor wat ouder is",
     "velden": ["Voorschrift.Vorig", "VoorschriftOpmerking.Created_Date",
                "HistorischBesluit.Besluit_Datum"],
     "rev": "geen historie in het schema",
     "naar_stelsel": "ja",
     "observatie": "Wat het rMBA, de REV-publicatie en het GIR-databasemodel niet kunnen, kan "
                   "Digi-V wel: zeggen wat er op een bepaalde datum gold."},
]

# Kan Digi-V leveren wat het stelsel van de vergunning verwacht? De rijen volgen wat het rMBA en
# het REV aan generieke gegevens vragen (zie /rmba).
LEVERT = [
    {"gegeven": "identificatie van het besluit", "digiv": "Besluit.Lineage, Zaaknummer, "
     "Ons_Kenmerk, OLO_Nummer", "kan": "ja", "nodig_voor": "REV basisVergunningNummer; ontbreekt "
     "in rMBA"},
    {"gegeven": "datum van het besluit", "digiv": "Besluit.Besluit_Datum", "kan": "ja",
     "nodig_voor": "REV datumVergunningOfMelding"},
    {"gegeven": "begin- en einddatum", "digiv": "Besluit/Voorschrift.Begin_ en Eind_Geldigheid",
     "kan": "ja", "nodig_voor": "rMBA GereguleerdeBegin- en Einddatum"},
    {"gegeven": "de voorschriften zelf", "digiv": "Voorschrift", "kan": "ja",
     "nodig_voor": "GIR (toezicht toetst aan voorschriften); in REV en rMBA geen plek"},
    {"gegeven": "plicht: vergunning, melding, informatie", "digiv": "alleen via BesluitType "
     "(eigen lijst)", "kan": "deels", "nodig_voor": "rMBA Kwalificatie, REV vergunningsPlicht"},
    {"gegeven": "KvK-nummer", "digiv": "Bedrijf.KVKNummer (optioneel)", "kan": "deels",
     "nodig_voor": "rMBA Verantwoordelijke, REV kvkNummerExploitant"},
    {"gegeven": "bevoegd gezag als OIN", "digiv": "alleen een naam", "kan": "deels",
     "nodig_voor": "rMBA Bevoegd-Gezag-ID"},
    {"gegeven": "installatie", "digiv": "BedrijfInstallatie (naam, type)", "kan": "deels",
     "nodig_voor": "REV onderdelen van een inrichting"},
    {"gegeven": "vestigingsnummer", "digiv": "geen veld", "kan": "nee",
     "nodig_voor": "rMBA Verantwoordelijke"},
    {"gegeven": "activiteit als IMOW-code", "digiv": "eigen categorie, geen code", "kan": "nee",
     "nodig_voor": "rMBA Activiteit-ID, REV idActiviteitTR"},
    {"gegeven": "geometrie of BAG", "digiv": "adres als tekst", "kan": "nee",
     "nodig_voor": "rMBA Geometrie (verplicht), REV geometrie"},
    {"gegeven": "stof met CAS-nummer", "digiv": "vrije tekst bij het voorschrift", "kan": "nee",
     "nodig_voor": "REV maatgevendeStof"},
]

BEVINDINGEN = [
    {"kop": "Digi-V heeft wat de andere twee missen",
     "tekst": "De vergunning zelf, met besluitidentificatie, voorschriften, overwegingen en een "
              "volledige historie. Precies het gat dat bij /rmba en /modellen bleef: het "
              "vergunningnummer en het besluit."},
    {"kop": "Maar geen enkele stelselsleutel",
     "tekst": "Geen IMOW-code, geen OIN, geen BAG, geen geometrie, geen vestigingsnummer, geen "
              "CAS-nummer. Het KvK-nummer is de enige brug, en die is optioneel. Activiteit, "
              "installatie en bevoegd gezag zijn eigen lijsten per omgevingsdienst."},
    {"kop": "Het model volgt het document, niet de activiteit",
     "tekst": "Digi-V ordent naar besluit, hoofdstuk, paragraaf en voorschrift: de structuur "
              "van de beschikking. Het CIM en het rMBA ordenen naar activiteit. De koppeltabel "
              "voorschrift-activiteit-installatie is de brug tussen die twee, en bestaat al, "
              "maar wordt nog niet gevuld."},
    {"kop": "'Altijd actueel' is een eigenschap van de data",
     "tekst": "Wat geldt, volgt uit de versieketen: geen opvolger, niet gestopt, geen ontwerp. "
              "Dat is het patroon dat een vergunningstandaard kan overnemen, los van Digi-V als "
              "applicatie."},
    {"kop": "Normen zijn tekst",
     "tekst": "Emissie- en immissiegegevens horen bij het voorschrift, maar in één tekstveld. "
              "Voor toezicht op meetwaarden, en voor de koppeling met de stof in het REV, moet "
              "dat een gegeven worden: stof, grootheid, waarde, eenheid."},
    {"kop": "Een API, maar geen open API",
     "tekst": "Digi-V heeft een REST-API met een eigen OpenAPI-specificatie en een generieke "
              "bevraging per resource. Toegang loopt via inlog per omgevingsdienst; een "
              "publieke open-data-API voor de vergunningen is niet gevonden."},
]


def veld_bestaat(pad: str) -> bool:
    ent, _, veld = pad.partition(".")
    return veld in MODEL["entiteiten"].get(ent, {})


def telling() -> dict:
    ent = MODEL["entiteiten"]
    kan = {k: sum(r["kan"] == k for r in LEVERT) for k in ("ja", "deels", "nee")}
    return {"entiteiten": len(ent), "velden": sum(len(v) for v in ent.values()),
            "met_lineage": sum("Lineage" in v for v in ent.values()),
            "begrippen": len(VERGELIJKING), "levert": len(LEVERT),
            **{f"levert_{k}": v for k, v in kan.items()}, "bevindingen": len(BEVINDINGEN)}


def entiteiten_overzicht() -> list[dict]:
    """Per entiteit de velden, compact voor de pagina. Audit-velden apart geteld."""
    audit = {"Created_By", "Created_Date", "Modified_By", "Modified_Date"}
    uit = []
    for naam, velden in sorted(MODEL["entiteiten"].items()):
        uit.append({"naam": naam,
                    "velden": [{"naam": v, "verplicht": d["verplicht"] and not d["nullable"]}
                               for v, d in velden.items() if v not in audit],
                    "audit": bool(audit & set(velden))})
    return uit


def analyse() -> dict:
    return {"bronnen": BRONNEN, "api": API, "actueel": ACTUEEL, "vergelijking": VERGELIJKING,
            "levert": LEVERT, "bevindingen": BEVINDINGEN, "enums": MODEL["enums"],
            "entiteiten": entiteiten_overzicht(), "peildatum": PEILDATUM, "telling": telling()}
