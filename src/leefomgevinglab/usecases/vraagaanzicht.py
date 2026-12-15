"""Het vraagaanzicht: kan · mag · gebeurt · gemeld, doorvertaald naar de architectuur.

Een gebruiker begint bij een vraag. Kan het hier (wat zeggen de regels)? Mag het (wat is
vergund of gemeld)? Gebeurt het (wat zien metingen en inspecties)? Is het gemeld (wat zegt het
bedrijf zelf)? Dit aanzicht volgt die vraag naar de informatieobjecten die ervoor nodig zijn,
naar de omgevingen waarin ze staan, naar wie erover beslist en naar wie de gegevens beheert.

Objecten en plekken komen uit de stelselmaquette (`stelselmaquette.OBJECTEN`); hier staat
niets eigens over waar iets woont. Wat deze module toevoegt zijn drie tabellen:

- `VRAGEN`: welk object bij welke vraag hoort (lezing van het lab);
- `OMGEVINGEN` en `BEHEERDERS`: de systeemlabels van de maquette, teruggebracht tot omgevingen
  met hun beheerder, waar mogelijk overgenomen uit de bronnencatalogus (`vth_bronnen`);
- `BESLIST`: wie over een object beslist, per thema, met de wettelijke grondslag als die is
  nagekeken en anders als lezing van het lab.

Het gat tussen beslissen en beheren is de bevinding: de provincie beslist, de omgevingsdienst
houdt het dossier, RIVM heeft een kopie in het REV.
"""
from __future__ import annotations

from leefomgevinglab.usecases import stelselmaquette as sm

# -- de vier vragen ---------------------------------------------------------------------------

VRAGEN = [
    {"id": "kan", "naam": "Kan", "vraag": "Kan het hier?", "kleur": "#2ecc8f",
     "wat": "Wat de regels op deze plek toestaan: omgevingsplan, verordeningen en rijksregels.",
     "objecten": ["regel", "activiteit", "locatie", "begrip"]},
    {"id": "mag", "naam": "Mag", "vraag": "Mag het?", "kleur": "#e8b84b",
     "wat": "Wat er vergund of gemeld is: het besluit, de voorschriften, de Bal-melding.",
     "objecten": ["besluit", "voorschrift", "aanvraag", "activiteit", "risicobron", "bedrijf"]},
    {"id": "gebeurt", "naam": "Gebeurt", "vraag": "Gebeurt het?", "kleur": "#4fc3f7",
     "wat": "Wat er werkelijk te zien is: metingen, inspecties en wat er daarna volgde.",
     "objecten": ["meting", "inspectie", "maatregel", "stof"]},
    {"id": "gemeld", "naam": "Gemeld", "vraag": "Is het gemeld?", "kleur": "#b388ff",
     "wat": "Wat het bedrijf zelf rapporteert: jaarverslag, emissies, afvalmeldingen.",
     "objecten": ["emissie", "aanvraag", "stof", "bedrijf"]},
]
VRAAG_IDS = [v["id"] for v in VRAGEN]
VRAAG = {v["id"]: v for v in VRAGEN}

UITGESLOTEN = {
    "gezag": "Het bevoegd gezag is in dit aanzicht geen object maar een kolom: wie beslist.",
}

# -- bestuurslagen en beheerders --------------------------------------------------------------

BESTUURSLAGEN = {
    "rijk": {"naam": "Rijk", "kleur": "#e06c75", "beslist": True},
    "provincie": {"naam": "Provincie", "kleur": "#e8b84b", "beslist": True},
    "waterschap": {"naam": "Waterschap", "kleur": "#4fc3f7", "beslist": True},
    "gemeente": {"naam": "Gemeente", "kleur": "#2ecc8f", "beslist": True},
    "niemand": {"naam": "Niemand beslist", "kleur": "#6b7785", "beslist": True},
    "bevoegd_gezag": {"naam": "Het bevoegd gezag zelf", "kleur": "#c3e88d", "beslist": False},
    "uitvoerder": {"naam": "Uitvoeringsorganisatie", "kleur": "#b388ff", "beslist": False},
    "extern": {"naam": "Buiten de overheid", "kleur": "#d4a373", "beslist": False},
    "bedrijf": {"naam": "Het bedrijf", "kleur": "#f78c6c", "beslist": False},
    "onbekend": {"naam": "Nog niet belegd", "kleur": "#4b5563", "beslist": False},
}

BEHEERDERS = {
    "kvk": {"naam": "KvK", "laag": "rijk", "bron": "nhr"},
    "kadaster": {"naam": "Kadaster", "laag": "rijk", "bron": "bag"},
    "gemeenten": {"naam": "Gemeenten (bronhouder BAG)", "laag": "gemeente", "bron": "bag"},
    "logius": {"naam": "Logius", "laag": "rijk", "bron": "roo"},
    "rws": {"naam": "Rijkswaterstaat", "laag": "rijk", "bron": "lma"},
    "koop": {"naam": "KOOP", "laag": "rijk", "bron": "bekendmakingen"},
    "rivm": {"naam": "RIVM", "laag": "rijk", "bron": "rev"},
    "rvo": {"naam": "RVO", "laag": "rijk", "bron": "emjv"},
    "waterschappen": {"naam": "Waterschappen", "laag": "waterschap",
                      "bron": "meetnetten van de waterbeheerders (stelselmaquette)"},
    "ihw": {"naam": "Informatiehuis Water", "laag": "uitvoerder",
            "bron": "Waterkwaliteitsportaal en Aquo (CLAUDE.md, /kmg)"},
    "geonovum": {"naam": "Geonovum", "laag": "uitvoerder", "bron": "stelselcatalogus"},
    "omgevingsdienst": {"naam": "Omgevingsdienst (namens het bevoegd gezag)", "laag": "uitvoerder",
                        "bron": "od_rev_aanlevering"},
    "gir2": {"naam": "GIR 2.0-programma (BRZO+)", "laag": "uitvoerder",
             "bron": "modellen.py: houder van het GIR-model"},
    "pdvth": {"naam": "Programma Digitalisering VTH", "laag": "uitvoerder",
              "bron": "rmba.py: houder van het rMBA-model"},
    "cas": {"naam": "Chemical Abstracts Service", "laag": "extern",
            "bron": "CAS-nummers worden buiten de overheid uitgegeven"},
    "smwk": {"naam": "Schone Maaswaterketen", "laag": "extern",
             "bron": "connectors/smwk_atlas.py"},
    "bedrijf": {"naam": "Het bedrijf zelf", "laag": "bedrijf", "bron": "emjv"},
    "bevoegd_gezag": {"naam": "Het bevoegd gezag zelf", "laag": "bevoegd_gezag",
                      "bron": "zaaksysteem van gemeente, provincie, waterschap of Rijk"},
    "onbelegd": {"naam": "Nog niet belegd", "laag": "onbekend",
                 "bron": "doelarchitectuur: de beheerder is nog niet aangewezen"},
    "niemand": {"naam": "Niemand", "laag": "niemand",
                "bron": "er is geen voorziening (rol 'ontbreekt' in de stelselmaquette)"},
}

# -- omgevingen: de systeemlabels van de maquette, teruggebracht -----------------------------

def _o(id_, naam, match, beheert, toelichting):
    return {"id": id_, "naam": naam, "match": match, "beheert": beheert, "toelichting": toelichting}


OMGEVINGEN = [
    _o("hr", "Handelsregister", ["Handelsregister"], ["kvk"],
       "Basisregistratie van bedrijven en vestigingen."),
    _o("bagbgt", "BAG en BGT", ["BAG en BGT"], ["kadaster", "gemeenten"],
       "Het Kadaster beheert de landelijke voorziening; de gemeente is bronhouder van de BAG."),
    _o("oin", "Organisatieregister (OIN)", ["organisatieregister"], ["logius"],
       "Identificatie van overheidsorganisaties."),
    _o("aquo", "Aquo en CAS", ["Aquo-domeintabel"], ["ihw", "cas"],
       "Stofcodes: Aquo bij Informatiehuis Water, CAS-nummers buiten de overheid."),
    _o("krw", "KRW-waterlichamen", ["KRW-waterlichamen"], ["rws"],
       "De waterlichamen van de Kaderrichtlijn Water."),
    _o("zaak", "Zaaksysteem of Digi-V", ["zaaksysteem", "vergunningtekst", "eigen gegevensdienst"],
       ["bevoegd_gezag", "omgevingsdienst"],
       "Lezing van het lab: het bevoegd gezag houdt het zelf bij, of de omgevingsdienst doet dat "
       "namens het. Digi-V is van de provincie Zuid-Holland en DCMR (programma AADV)."),
    _o("toezicht", "Toezichtsysteem", ["toezichtsysteem", "toezichtsystemen"],
       ["bevoegd_gezag", "omgevingsdienst"],
       "Lezing van het lab: meestal bij de omgevingsdienst, soms bij het bevoegd gezag zelf."),
    _o("plan", "Plan- en regelsystemen", ["plan- en regelsystemen"], ["bevoegd_gezag"],
       "De software waarin gemeente, waterschap, provincie en Rijk hun regels opstellen."),
    _o("lvbb", "LVBB en Ozon", ["LVBB en Ozon"], ["koop", "rws"],
       "KOOP maakt bekend (LVBB), Rijkswaterstaat beheert het DSO-LV met Ozon."),
    _o("loket", "Omgevingsloket", ["Omgevingsloket"], ["rws"],
       "Onderdeel van het DSO-LV, in beheer bij Rijkswaterstaat."),
    _o("stelselcat", "Stelselcatalogus en IPLO", ["Stelselcatalogus en IPLO"], ["geonovum", "rws"],
       "Stelselcatalogus: DSO-LV en Geonovum. IPLO is onderdeel van Rijkswaterstaat (iplo.nl)."),
    _o("rev", "REV", ["REV"], ["rivm"],
       "RIVM beheert het register in opdracht van IenW; de bevoegde gezagen leveren aan."),
    _o("atlas", "Atlas voor een Schone Maas", ["Atlas voor een Schone Maas"], ["smwk"],
       "Vergunde lozingen aan de Maas, verzameld door de Schone Maaswaterketen."),
    _o("geluidregister", "Geluidregister", ["geluidregister"], ["rivm"],
       "RIVM beheert het register (CVGG) in opdracht van IenW; bronhouders leveren aan."),
    _o("eprtr", "E-PRTR", ["E-PRTR"], ["rivm"],
       "De emissieregistratie, met de jaarlijkse opgave van de grootste bedrijven."),
    _o("emjv", "Milieujaarverslag (e-MJV)", ["jaarverslag bedrijf"], ["bedrijf", "rvo"],
       "Het bedrijf vult het in; RVO beheert de voorziening, het bevoegd gezag beoordeelt."),
    _o("wkp", "Waterkwaliteitsportaal", ["Waterkwaliteitsportaal"], ["ihw"],
       "Meetgegevens van de waterbeheerders, ontsloten door Informatiehuis Water."),
    _o("meetnet", "Meetnetten", ["meetnetten"], ["waterschappen", "rws"],
       "De eigen meetnetten van waterschappen en Rijkswaterstaat."),
    _o("lma", "LMA", ["LMA"], ["rws"],
       "Landelijk Meldpunt Afvalstoffen, in beheer bij Rijkswaterstaat."),
    _o("rmba", "rMBA", ["rMBA"], ["pdvth"],
       "Tijdelijke voorziening; het model is van het Programma Digitalisering VTH."),
    _o("gir", "GIR", ["GIR"], ["gir2"],
       "Gemeenschappelijke inspectieruimte voor Seveso-inspecties (BRZO+)."),
    _o("vthkern", "VTH-kerninformatie", ["VTH-kerninformatie"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("ds-water", "Dataspace water", ["dataspace water"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("ds-ev", "Dataspace externe veiligheid", ["dataspace externe veiligheid"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("ds-geluid", "Dataspace geluid", ["dataspace geluid"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("ds-afval", "Dataspace afval", ["dataspace afval"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("ds-toezicht", "Dataspace toezicht", ["dataspace toezicht"], ["onbelegd"],
       "Doelbeeld: de beheerder is nog niet aangewezen."),
    _o("niemand", "Geen voorziening", ["geen "], ["niemand"],
       "Hier hoort het gegeven, maar er is geen voorziening voor."),
]
OMGEVING = {o["id"]: o for o in OMGEVINGEN}


def omgeving_van(label: str) -> dict:
    """De omgeving waarvan een prefix het label het langst laat beginnen."""
    treffers = [(len(x), o) for o in OMGEVINGEN for x in o["match"] if label.startswith(x)]
    if not treffers:
        raise KeyError(label)
    return max(treffers, key=lambda t: t[0])[1]
