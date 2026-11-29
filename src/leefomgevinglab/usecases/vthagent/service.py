"""Het advies als geheel: de zeven secties die het agentprofiel voorschrijft.

`advies()` zet de losse onderdelen in de vorm die `.claude/agents/maas-vth.md` eist — conclusie
en status, scope en bevoegdheid, feiten en bewijs, regels en analyse, onzekerheden, vervolg met
verantwoordelijke rol, en bronnen. De agent uit dat pakket beschrijft die vorm; hier wordt zij
gevuld uit de gegevens die dit lab echt heeft.

**De status is afgeleid, niet gekozen.** Vijf waarden uit het profiel, in deze volgorde van
zwaar naar licht:

* `onvoldoende_bewijs` — er is op de peildatum geen geldende grenswaarde, of een openstaande
  vraag raakt de norm zelf. Dan is er niets te toetsen en zegt de agent dat, in plaats van een
  aanpak te presenteren die op lucht staat.
* `tegenstrijdig` — twee grenswaarden voor dezelfde stof en eenheid gelden tegelijk en
  verschillen meer dan een factor twee. Welke bindt is dan een vraag aan het bevoegd gezag, niet
  iets om zelf te kiezen.
* `voorlopig` — er is een aanpak, maar hij rust op minstens één aanname waarvan de uitkomst
  kantelt als zij onjuist is.
* `onderbouwd` — geen hooggevoelige aanname nodig.
* `niet_toepasselijk` — deze vergunning draagt geen voorschriften; er valt niets over te zeggen.

De agent geeft nooit `onderbouwd` zonder dat de vraag-, aanname- en signaallijsten dat dragen:
elk van die drie is opnieuw af te leiden uit de vergunning, en de status volgt eruit.
"""
from datetime import date

from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid

from .aanpak import aanpak as _aanpak
from .aannames import actieve_aannames
from .vragen import informatievragen

STATUSSEN = ("onvoldoende_bewijs", "tegenstrijdig", "voorlopig", "onderbouwd",
             "niet_toepasselijk")

#: Vanaf welke verhouding twee gelijktijdig geldende grenswaarden voor dezelfde stof en eenheid
#: elkaar tegenspreken in plaats van een bandbreedte te vormen. Dezelfde drempel die
#: `toezicht.signalen.DREMPELS` voor `meerdere_grenswaarden` hanteert, zodat de twee pagina's
#: niet een ander getal "tegenstrijdig" noemen.
TEGENSTRIJDIG_FACTOR = 2.0

#: Parameters waarvoor twee waarden een toegestane bandbreedte zijn in plaats van een
#: tegenspraak. Overgenomen uit `signalen._GEEN_DISCREPANTIE_PARAMETERS`: een pH-venster is een
#: correcte vergunning, en een verhouding tussen twee pH-waarden is sowieso betekenisloos.
GEEN_TEGENSPRAAK = {"zuurgraad"}


def _tegenstrijdige_grenswaarden(geldend: list[dict]) -> list[dict]:
    per: dict[tuple, list[dict]] = {}
    for v in geldend:
        naam = (v.get("parameter") or "").strip().lower()
        if naam in GEEN_TEGENSPRAAK or v.get("waarde") in (None, 0):
            continue
        per.setdefault((naam, (v.get("eenheid") or "").strip().lower()), []).append(v)
    uit = []
    for (naam, eenheid), rijen in sorted(per.items()):
        waarden = [float(r["waarde"]) for r in rijen]
        if len(set(waarden)) > 1 and max(waarden) / min(waarden) >= TEGENSTRIJDIG_FACTOR:
            uit.append({"parameter": naam, "eenheid": eenheid,
                        "waarden": sorted(set(waarden)),
                        "verhouding": round(max(waarden) / min(waarden), 2)})
    return uit


def _status(vestiging, vragen, aannames, geldend, tegenstrijdig) -> tuple[str, str]:
    if not (vestiging.get("voorschriften") or []):
        return "niet_toepasselijk", ("Deze registerregel draagt geen voorschriften; er is geen "
                                     "eis om iets over te zeggen.")
    blokkerend = [v["id"] for v in vragen if v["blokkeert"] == "de geldende norm"]
    if not geldend:
        return "onvoldoende_bewijs", ("Geen enkel voorschrift geldt op de peildatum; er is "
                                      "niets om aan te toetsen.")
    if blokkerend:
        return "onvoldoende_bewijs", ("Er staan vragen open die de geldende norm zelf raken: "
                                      + ", ".join(blokkerend) + ".")
    if tegenstrijdig:
        namen = ", ".join(t["parameter"] for t in tegenstrijdig)
        return "tegenstrijdig", (f"Voor {namen} gelden tegelijk grenswaarden die meer dan een "
                                 "factor twee uiteenlopen; welke bindt is een vraag aan het "
                                 "bevoegd gezag.")
    hoog = [a["id"] for a in aannames if a["gevoeligheid"] == "hoog"]
    if hoog:
        return "voorlopig", ("De aanpak rust op aannames waarvan de uitkomst kantelt als zij "
                             "onjuist zijn: " + ", ".join(hoog) + ".")
    return "onderbouwd", ("Elke stap volgt uit een voorschrift of een signaal; er is geen "
                          "aanname nodig die de uitkomst kan kantelen.")


def advies(vestiging: dict, signalen: list[dict] | None = None,
           context: dict | None = None, peildatum: date | None = None) -> dict:
    """Het volledige conceptadvies voor één vergunning.

    `signalen` zijn de signalen uit `toezicht.dossier` (papier én werkelijkheid); die worden
    hier niet opnieuw berekend, want dan zouden twee pagina's hetzelfde feit los van elkaar
    afleiden. `context` is dezelfde contextdict die de signaalregels krijgen, aangevuld met
    `peildatum`.
    """
    peil = peildatum or (context or {}).get("peildatum") or date.today()
    ctx = {**(context or {}), "peildatum": peil}
    sig = list(signalen or [])

    vragen = informatievragen(vestiging, ctx)
    aannames = actieve_aannames(vestiging, ctx)
    vs = vestiging.get("voorschriften") or []
    geldend = [v for v in vs if geldigheid.geldt_op(v, peil)]
    tegenstrijdig = _tegenstrijdige_grenswaarden(geldend)
    status, reden = _status(vestiging, vragen, aannames, geldend, tegenstrijdig)
    plan = _aanpak(vestiging, vragen, sig, ctx)

    return {
        "peildatum": peil.isoformat(),
        # (1) conclusie en status
        "conclusie": {"status": status, "reden": reden,
                      "concept": ("Dit is een concept voor menselijke validatie. De agent "
                                  "stelt geen overtreding vast en adviseert geen sanctie.")},
        # (2) scope en bevoegdheid
        "scope": {
            "vestiging": vestiging.get("naam"),
            "kenmerk": vestiging.get("kenmerk"),
            "locatiecode": vestiging.get("locatiecode"),
            "plaats": vestiging.get("plaats"),
            "waterlichaam": ctx.get("waterlichaam"),
            "soort_lozing": "directe lozing op oppervlaktewater",
            "bevoegd_gezag": ("voorlopig afgeleid uit de ligging op rijkswater; bevestiging "
                              "bij de waterbeheerder is nodig voordat dit als grondslag geldt"),
            "buiten_scope": ("indirecte lozingen via het riool, en alles buiten het "
                             "Maasstroomgebied"),
        },
        # (3) feiten en bewijs
        "feiten": {
            "voorschriften": len(vs),
            "geldig_op_peildatum": len(geldend),
            "geldigheid": geldigheid.telling(vs, peil),
            "reden_per_status": geldigheid.REDEN,
            "tegenstrijdige_grenswaarden": tegenstrijdig,
        },
        # (4) regels en analyse -> de signalen die dit lab al afleidde
        "signalen": [{"regel": s.get("regel"), "signaal": s.get("signaal"),
                      "omvang": s.get("omvang"), "zwaarte": s.get("zwaarte"),
                      "bewering": s.get("bewering")} for s in sig],
        # (5) onzekerheden en ontbrekende gegevens
        "vragen": vragen,
        "aannames": aannames,
        # (6) vervolg
        "aanpak": plan,
        # (7) bronnen
        "bronnen": [
            {"naam": "Atlas voor een Schone Maas", "houder": "Schone Maaswaterketen",
             "wat": "de vergunde voorschriften en hun geldigheid",
             "url": "https://atlas-smwk.hub.arcgis.com/"},
            {"naam": "Aquo-domeintabel Parameter", "houder": "Informatiehuis Water",
             "wat": "de stofidentiteit achter de Nederlandse naam",
             "url": "https://www.aquo.nl/images/aquo/a/a3/Parameter.csv"},
            {"naam": "KRW-toetsresultaten", "houder": "Informatiehuis Water",
             "wat": "de normen en de gemeten toestand",
             "url": "https://www.waterkwaliteitsportaal.nl/download-data"},
        ],
    }
