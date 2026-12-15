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
    "tno": {"naam": "TNO", "laag": "rijk", "bron": "bro"},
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
    _o("brk", "BRK", ["BRK"], ["kadaster"],
       "Basisregistratie Kadaster: kadastrale percelen. Het Kadaster is beheerder en bronhouder."),
    _o("bro", "BRO", ["BRO"], ["tno"],
       "Basisregistratie Ondergrond. TNO beheert de landelijke voorziening, aangewezen bij "
       "ministeriële regeling; bronhouders zijn de overheden die laten meten of boren."),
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


# -- wie beslist ------------------------------------------------------------------------------
# Een artikelnummer staat alleen in `grondslag` als het is nagekeken in de geldende tekst
# (Omgevingswet 2026-07-01, Omgevingsbesluit 2026-10-01, Bal; repository.officiele-
# overheidspublicaties.nl). Al het andere is `lezing`: hoe dit lab de regel toepast.

def _b(laag, toelichting, grondslag=None):
    return {"laag": laag, "grondslag": grondslag, "lezing": grondslag is None,
            "toelichting": toelichting}


_HOOFDREGEL = "Omgevingswet art. 5.8"
_SEVESO = "Omgevingsbesluit art. 4.6, eerste lid, onder c, met Bal art. 3.51, eerste lid"


def _vergunning(wat: str, grondslag_extra: str | None = None) -> dict:
    """Wie beslist over een besluit en alles wat erbij hoort, per thema."""
    def g(art):
        return f"{art}; {grondslag_extra}" if (art and grondslag_extra) else art
    return {
        "standaard": [_b("gemeente", f"{wat}: hoofdregel, het college van B&W.", g(_HOOFDREGEL))],
        "ev": [_b("provincie", f"{wat} bij een Seveso-inrichting: gedeputeerde staten.",
                  g(_SEVESO))],
        "water": [_b("waterschap", f"{wat} bij een lozing op regionaal water.",
                     g("Omgevingsbesluit art. 4.2, eerste lid, onder a")),
                  _b("rijk", f"{wat} bij een lozing op rijkswater: de Minister van IenW, "
                     "uitgevoerd door Rijkswaterstaat.",
                     g("Omgevingsbesluit art. 4.4, eerste lid, onder a")),
                  _b("gemeente", f"{wat} bij een indirecte lozing via het riool (hoofdregel, "
                     "met advies van de waterbeheerder).")],
        "geluid": [_b("gemeente", f"{wat} bij een industrieterrein of gemeentelijke weg."),
                   _b("provincie", f"{wat} bij een provinciale weg."),
                   _b("rijk", f"{wat} bij een rijksweg of spoorweg.")],
        "afval": [_b("gemeente", f"{wat}: hoofdregel, het college van B&W.", g(_HOOFDREGEL)),
                  _b("provincie", f"{wat} bij een grotere afvalverwerker.")],
    }


_HANDHAVING = "Omgevingswet art. 18.2 (handhaving ligt bij het bevoegd gezag)"

BESLIST = {
    "regel": {"standaard": [
        _b("gemeente", "De gemeenteraad stelt het omgevingsplan vast.", "Omgevingswet art. 2.4"),
        _b("waterschap", "Het algemeen bestuur stelt de waterschapsverordening vast.",
           "Omgevingswet art. 2.5"),
        _b("provincie", "Provinciale staten stellen de omgevingsverordening vast.",
           "Omgevingswet art. 2.6"),
        _b("rijk", "Het Rijk stelt algemene regels over activiteiten (Bal en Bbl).",
           "Omgevingswet art. 4.3")]},
    "activiteit": {"standaard": [
        _b("rijk", "Rijksregels wijzen de activiteiten aan, zoals milieubelastende activiteiten "
           "en lozingsactiviteiten.", "Omgevingswet art. 4.3"),
        _b("gemeente", "Decentrale regels over activiteiten in het omgevingsplan.",
           "Omgevingswet art. 4.1"),
        _b("waterschap", "Decentrale regels in de waterschapsverordening.", "Omgevingswet art. 4.1"),
        _b("provincie", "Decentrale regels in de omgevingsverordening.", "Omgevingswet art. 4.1")]},
    "besluit": _vergunning("Het besluit op de aanvraag"),
    "voorschrift": _vergunning("De voorschriften horen bij het besluit"),
    "aanvraag": _vergunning("De aanvraag of Bal-melding gaat naar het bevoegd gezag"),
    "inspectie": _vergunning("Toezicht", _HANDHAVING),
    "maatregel": _vergunning("Handhaving", _HANDHAVING),
    "risicobron": {"standaard": [
        _b("provincie", "Een Seveso-inrichting: gedeputeerde staten. Het bevoegd gezag levert de "
           "gegevens voor het REV (Omgevingsbesluit art. 10.27).", _SEVESO),
        _b("gemeente", "Andere risicobronnen, zoals een lpg-tankstation: meestal de gemeente.")]},
    "locatie": {"standaard": [
        _b("gemeente", "Adressen en gebouwen: de gemeente is bronhouder van de BAG."),
        _b("rijk", "KRW-waterlichamen in rijkswater: het Rijk."),
        _b("waterschap", "KRW-waterlichamen in regionaal water: het waterschap.")]},
    "meting": {"standaard": [_b("niemand", "Een meting is een waarneming, geen besluit.")]},
    "emissie": {"standaard": [_b("niemand", "Eigen opgave van het bedrijf; het bevoegd gezag "
                                 "beoordeelt het jaarverslag, maar besluit er niet over.")]},
    "stof": {"standaard": [_b("niemand", "Een stofcode is een referentie, geen besluit.")]},
    "bedrijf": {"standaard": [_b("niemand", "Inschrijving in het Handelsregister: een "
                                 "registratie, geen besluit.")]},
    "begrip": {"standaard": [_b("niemand", "Een begrip wordt uitgelegd, niet besloten; de "
                                "betekenis volgt uit de wet.")]},
}


# Uitzonderingen die aan één omgeving hangen, niet aan een heel thema.
UITZONDERINGEN = {
    ("aanvraag", "lma"): [_b("niemand", "Een afvalmelding bij het LMA is een meldplicht, geen "
                             "besluit.")],
}


def beslist_plek(obj: str, thema: str | None, omgeving: str) -> list[dict]:
    """Wie beslist over een object op één plek: eerst een uitzondering voor die omgeving."""
    return UITZONDERINGEN.get((obj, omgeving)) or beslist(obj, thema)


def beslist(obj: str, thema: str | None) -> list[dict]:
    """Wie over een object beslist. Zonder thema: alle thema's van het object samen."""
    per = BESLIST[obj]
    if thema:
        return per.get(thema, per["standaard"])
    gezien, uit = set(), []
    for sleutel in ["standaard", *sm.OBJECT[obj]["themas"]]:
        for r in per.get(sleutel, []):
            if r["laag"] not in gezien:
                gezien.add(r["laag"])
                uit.append(r)
    return uit


# -- paden ------------------------------------------------------------------------------------
# Een pad is één plek van één object, gezien vanuit één vraag. Hoort een object bij twee
# vragen, dan heeft elke plek twee paden; het gat telt de plek één keer.

THEMAS = [(r["id"], r["naam"]) for r in sm.ZONE["thema"]["rijen"]]
THEMA_IDS = [t for t, _ in THEMAS]


def controleer(stop: str, vraag: str | None, thema: str | None) -> None:
    """ValueError met de geldige waarden als een filter niet bestaat."""
    if stop not in sm.STOP_IDS:
        raise ValueError(f"onbekende stap '{stop}'; kies uit {', '.join(sm.STOP_IDS)}")
    if vraag is not None and vraag not in VRAAG_IDS:
        raise ValueError(f"onbekende vraag '{vraag}'; kies uit {', '.join(VRAAG_IDS)} of alle")
    if thema is not None and thema not in THEMA_IDS:
        raise ValueError(f"onbekend thema '{thema}'; kies uit {', '.join(THEMA_IDS)} of alle")


def paden(stop: str, vraag: str | None = None, thema: str | None = None) -> list[dict]:
    controleer(stop, vraag, thema)
    uit = []
    for v in VRAGEN:
        if vraag and v["id"] != vraag:
            continue
        for oid in v["objecten"]:
            obj = sm.OBJECT[oid]
            if thema and thema not in obj["themas"]:
                continue
            for p in obj["plekken"][stop]:
                if p["zone"] == "thema" and thema and p["rij"] != thema:
                    continue
                pt = p["rij"] if p["zone"] == "thema" else thema
                omg = omgeving_van(p["systeem"])
                uit.append({
                    "id": f"{v['id']}|{oid}|{p['zone']}:{p['rij']}|{p['systeem']}",
                    "vraag": v["id"], "object": oid, "zone": p["zone"], "rij": p["rij"],
                    "rol": p["rol"], "systeem": p["systeem"], "omgeving": omg["id"],
                    "thema": pt, "beslist": [r["laag"] for r in beslist_plek(oid, pt, omg["id"])],
                    "beheert": list(omg["beheert"]),
                })
    return uit


def _telt_mee(p: dict) -> bool:
    lagen = {BEHEERDERS[b]["laag"] for b in p["beheert"]}
    return p["beslist"] != ["niemand"] and not lagen <= {"onbekend", "niemand"}


def _is_gat(p: dict) -> bool:
    lagen = {BEHEERDERS[b]["laag"] for b in p["beheert"]}
    return "bevoegd_gezag" not in lagen and not (lagen & set(p["beslist"]))


def gat(stop: str, thema: str | None = None, vraag: str | None = None) -> dict:
    """Op hoeveel plekken beheert een ander dan wie beslist, elke plek één keer geteld."""
    plekken = {}
    for p in paden(stop, vraag, thema):
        if _telt_mee(p):
            plekken.setdefault((p["object"], p["zone"], p["rij"], p["systeem"]), p)
    gaten = [p for p in plekken.values() if _is_gat(p)]
    onbelegd = {(p["object"], p["zone"], p["rij"], p["systeem"]) for p in paden(stop, vraag, thema)
                if p["beheert"] == ["onbelegd"] and p["beslist"] != ["niemand"]}
    return {"plekken": len(plekken), "gat_plekken": len(gaten),
            "objecten": len({k[0] for k in plekken}),
            "gat_objecten": sorted({p["object"] for p in gaten}),
            "onbelegd_plekken": len(onbelegd)}


# -- analyse: knopen, links, tabel ------------------------------------------------------------

def _knoop(id_, naam, kolom, groep, kleur, info):
    return {"id": id_, "naam": naam, "kolom": kolom, "groep": groep, "kleur": kleur, "n": 0,
            "info": info}


def analyse(stop: str = "nu", vraag: str | None = None, thema: str | None = None) -> dict:
    ps = paden(stop, vraag, thema)
    kn: dict[str, dict] = {}
    door: dict[str, set] = {}
    links: dict[tuple, dict] = {}

    def knoop(k, pid):
        kn.setdefault(k["id"], k)
        door.setdefault(k["id"], set()).add(pid)
        return k["id"]

    def link(van, naar, pid, rol=None):
        l = links.setdefault((van, naar, rol), {"van": van, "naar": naar, "paden": [], "rol": rol})
        l["paden"].append(pid)

    for p in ps:
        v, obj, omg = VRAAG[p["vraag"]], sm.OBJECT[p["object"]], OMGEVING[p["omgeving"]]
        zone = sm.ZONE[p["zone"]]
        a = knoop(_knoop(f"vraag:{v['id']}", v["vraag"], "vraag", v["id"], v["kleur"],
                         {"wat": v["wat"]}), p["id"])
        b = knoop(_knoop(f"obj:{obj['id']}", obj["naam"], "object", v["id"], v["kleur"],
                         {"wat": obj["wat"], "vaktaal": obj.get("vaktaal"),
                          "sleutel": obj.get("sleutel"), "waar": obj.get("waar")}), p["id"])
        c = knoop(_knoop(f"omg:{omg['id']}", omg["naam"], "omgeving", p["zone"], zone["kleur"],
                         {"wat": omg["toelichting"], "gebied": zone["naam"],
                          "beheert": [BEHEERDERS[x]["naam"] for x in omg["beheert"]]}), p["id"])
        link(a, b, p["id"])
        link(b, c, p["id"], p["rol"])
        for laag in p["beslist"]:
            d = knoop(_knoop(f"laag:{laag}", BESTUURSLAGEN[laag]["naam"], "beslist", laag,
                             BESTUURSLAGEN[laag]["kleur"], {"wat": "Beslist over het object."}),
                      p["id"])
            link(c, d, p["id"])
            for org in p["beheert"]:
                bh = BEHEERDERS[org]
                e = knoop(_knoop(f"org:{org}", bh["naam"], "beheert", bh["laag"],
                                 BESTUURSLAGEN[bh["laag"]]["kleur"],
                                 {"wat": BESTUURSLAGEN[bh["laag"]]["naam"], "bron": bh["bron"]}),
                          p["id"])
                link(d, e, p["id"])

    for id_, k in kn.items():
        k["n"] = len(door[id_])
    kolommen = {k: [x for x in kn.values() if x["kolom"] == k]
                for k in ["vraag", "object", "omgeving", "beslist", "beheert"]}
    tabel = []
    for v in VRAGEN:
        rijen = [{"object": sm.OBJECT[p["object"]]["naam"], "omgeving": OMGEVING[p["omgeving"]]["naam"],
                  "gebied": sm.ZONE[p["zone"]]["naam"], "rol": p["rol"], "systeem": p["systeem"],
                  "beslist": [{"naam": BESTUURSLAGEN[r["laag"]]["naam"], "grondslag": r["grondslag"],
                               "lezing": r["lezing"], "toelichting": r["toelichting"]}
                              for r in beslist_plek(p["object"], p["thema"], p["omgeving"])],
                  "beheert": [BEHEERDERS[b]["naam"] for b in p["beheert"]]}
                 for p in ps if p["vraag"] == v["id"]]
        if rijen:
            tabel.append({"vraag": v["id"], "naam": v["vraag"], "kleur": v["kleur"], "rijen": rijen})

    regels = [r for per in BESLIST.values() for rs in per.values() for r in rs]
    return {
        "filter": {"stop": stop, "vraag": vraag, "thema": thema},
        "vragen": VRAGEN,
        "stappen": [{"id": s["id"], "label": s["label"], "jaren": s["jaren"]} for s in sm.STOPS],
        "themas": [{"id": t, "naam": n} for t, n in THEMAS],
        "bestuurslagen": BESTUURSLAGEN,
        "rollen": sm.ROLLEN,
        "gebieden": [{"id": z["id"], "naam": z["naam"], "kleur": z["kleur"]}
                     for z in [*sm.ZONES, sm.STELSEL, sm.BASIS]],
        "knopen": kolommen,
        "links": list(links.values()),
        "paden": ps,
        "tabel": tabel,
        "telling": {**gat(stop, thema, vraag), "paden": len(ps),
                    **{f"n_{k}": len(x) for k, x in kolommen.items()}},
        "herkomst": [
            {"wat": "Objecten en plekken",
             "tekst": "Uit de stelselmaquette: per stap waar elk object staat en in welke rol."},
            {"wat": "Omgevingen en beheerders",
             "tekst": f"{len(OMGEVINGEN)} omgevingen; beheerders waar mogelijk uit de "
                      "bronnencatalogus van het lab (vth_bronnen), verder uit de modelpagina's."},
            {"wat": "Het gat",
             "tekst": "Vergeleken op bestuurslaag, niet op organisatie: RIVM telt als Rijk. Een "
                      "zaaksysteem of toezichtsysteem telt als beheerd door het bevoegd gezag zelf, "
                      "ook als de omgevingsdienst het namens hem bijhoudt, en is dus nooit een gat. "
                      "Bij alle thema's tellen de beslissers van alle thema's samen, waardoor het "
                      "gat kleiner kan uitvallen dan per thema. Plekken zonder aangewezen "
                      "beheerder tellen apart."},
            {"wat": "Wie beslist",
             "tekst": f"{sum(1 for r in regels if r['grondslag'])} regels met een nagekeken "
                      f"wetsartikel, {sum(1 for r in regels if r['lezing'])} als lezing van het lab."},
        ],
    }
