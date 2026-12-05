"""De volledige configuratie van de VTH-agent, afgeleid in plaats van beschreven.

Deze module doet precies wat `/onderwater` voor de twee signaalpagina's doet, en draagt
hetzelfde risico: **zij doet beweringen over andere code.** Typt zij haar aantallen, dan gaat
zij liegen zodra de catalogus schuift en heeft de lezer niets om dat tegen te houden. Daarom
komt alles telbare uit de bron: de vraagregels uit `vragen.VRAAGREGELS`, de aannames uit
`aannames.AANNAMES`, de banden uit `aanpak.BANDEN`, de statussen uit `service.STATUSSEN`, de
signaalregels uit `toezicht.signalen`, de vermogens uit `vthchat.bronnen` en de frontmatter uit
`.claude/agents/maas-vth.md` zelf.

**Twee grenzen, overgenomen van `/onderwater`.** Geen configuratiesectie dumpen — `core/
config.yaml` draagt ook een `submit_token` en api-headernamen, dus wat hier van de configuratie
getoond wordt is een **witte lijst**. En geen absoluut serverpad: elk pad wordt tot zijn laatste
twee segmenten afgekort. Een ontbrekende sleutel wordt als *ontbrekend* getoond en niet
weggelaten; dat laatste zou precies de misconfiguratie verbergen die deze pagina hoort te
laten zien.
"""
import re
from pathlib import Path

import yaml

from leefomgevinglab.usecases import vthchat
from leefomgevinglab.usecases.vthchat import bronregister as bronregister_mod
from leefomgevinglab.usecases.toezicht import signalen as signalen_mod
from leefomgevinglab.usecases.vthagent import aanpak as aanpak_mod
from leefomgevinglab.usecases.vthagent import aannames as aannames_mod
from leefomgevinglab.usecases.vthagent import service as service_mod
from leefomgevinglab.usecases.vthagent import vragen as vragen_mod

#: Welke sleutels uit de frontmatter van het agentbestand getoond mogen worden. Witte lijst:
#: een profiel kan ooit iets gevoeligs krijgen, en dan hoort het hier niet vanzelf in te rollen.
FRONTMATTER_SLEUTELS = ("name", "description", "model", "permissionMode", "tools",
                        "disallowedTools")

#: De koppen uit het agentbestand die als sectie worden getoond, in de volgorde van het bestand.
#: Ook hier een witte lijst en geen "alles wat op `#` begint".
PROFIELKOPPEN = ("Identiteit en opdracht", "Werkwijze per vraag", "Wat in dit lab werkelijk draait",
                 "Wat de bronnen werkelijk deden", "Bronnenhiërarchie en output", "Grenzen")


def _kort_pad(pad) -> str:
    """Laatste twee segmenten, zelfde regel als `/onderwater`: een absoluut serverpad op een
    publieke pagina is een gratis hint voor wie het niet hoeft te weten."""
    delen = Path(str(pad)).parts
    return "/".join(delen[-2:]) if len(delen) >= 2 else str(pad)


def _zin(waarde) -> str | None:
    """Een YAML-blokstring (`>`) komt met harde regeleindes binnen; die horen niet in de JSON.

    De dubbele koppeltekens komen mee uit de YAML, waar dit lab ASCII aanhoudt zodat een
    configuratiebestand in elke editor leesbaar blijft. Op een pagina is dat een gedachtestreep
    en hoort hij er ook als één te staan, net als op de andere pagina's van dit dossier.
    """
    if waarde is None:
        return None
    return " ".join(str(waarde).replace(" -- ", " \u2014 ").split()) or None


def _frontmatter(tekst: str) -> dict:
    """De YAML-kop van het agentbestand, zonder YAML-parser: het zijn platte `sleutel: waarde`-
    regels, en een parser binnenhalen voor zes regels zou meer kunnen lezen dan bedoeld."""
    if not tekst.startswith("---"):
        return {}
    eind = tekst.find("\n---", 3)
    if eind < 0:
        return {}
    uit = {}
    for regel in tekst[3:eind].splitlines():
        if ":" not in regel:
            continue
        sleutel, waarde = regel.split(":", 1)
        sleutel = sleutel.strip()
        if sleutel in FRONTMATTER_SLEUTELS:
            uit[sleutel] = waarde.strip()
    return uit


def _secties(tekst: str) -> list[dict]:
    uit = []
    for kop in PROFIELKOPPEN:
        patroon = re.compile(rf"^#\s+{re.escape(kop)}\s*$(.*?)(?=^#\s|\Z)",
                             re.M | re.S)
        treffer = patroon.search(tekst)
        if treffer:
            uit.append({"kop": kop, "tekst": treffer.group(1).strip()})
        else:
            uit.append({"kop": kop, "tekst": None,
                        "reden": "deze sectie staat niet (meer) in het agentbestand"})
    return uit


def _kennisblok(agents_pad, vraagregels: list[dict]) -> dict:
    """Het `kennis:`-blok van de agent die de datakwaliteitskennis draagt.

    Deze pagina leidt alles af in plaats van het te typen, en dat geldt hier dubbel: de kennis
    is op 5 december 2026 aan één agent toegevoegd (`signaalsteller`, de enige die regels
    toepast én met opzet geen `llm`-sleutel draagt), en de bewering "die agent heeft die
    kennis" is alleen nakijkbaar als zij uit zijn eigen configuratie komt. Vandaar dezelfde
    YAML die de runner leest, niet een kopie hier.

    Per kennisregel wordt de vraagregel opgezocht die haar uitvoert, uit `toegepast_in`. Vindt
    die niets, dan staat er `vraagregel: None` en geen stilte: een kennisregel die nergens
    wordt toegepast is een folder, en dat moet te zien zijn.
    """
    if not agents_pad:
        return {"beschikbaar": False,
                "reden": "deze route kreeg geen agents.yaml mee, dus wat de agent weet is hier "
                         "niet na te kijken"}
    pad = Path(str(agents_pad))
    if not pad.exists():
        return {"beschikbaar": False, "pad": _kort_pad(pad),
                "reden": "het agentbestand ontbreekt"}
    agents = yaml.safe_load(pad.read_text(encoding="utf-8")) or {}
    dragers = [(naam, a["kennis"]) for naam, a in agents.items()
               if isinstance(a, dict) and a.get("kennis")]
    if not dragers:
        return {"beschikbaar": False, "pad": _kort_pad(pad),
                "reden": "geen enkele agent draagt een kennisblok"}
    naam, kennis = dragers[0]
    agent = agents[naam]
    op_functie = {r["functie"]: r["id"] for r in vraagregels}
    regels = []
    for r in kennis.get("regels") or []:
        toegepast = str(r.get("toegepast_in") or "")
        regels.append({
            "id": r.get("id"), "wat": _zin(r.get("wat")),
            "gevolg_voor_toezicht": _zin(r.get("gevolg_voor_toezicht")),
            "bron": r.get("bron"), "toegepast_in": toegepast or None,
            "vraagregel": op_functie.get(toegepast.rsplit(".", 1)[-1]),
        })
    return {
        "beschikbaar": True, "pad": _kort_pad(pad), "agent": naam,
        "rol": agent.get("role"),
        # Waarom juist deze agent: hij draagt geen `llm`-sleutel. Dat is hier geen detail maar
        # de hele reden -- kennis over wat een getal waard is mag niet door een model gewogen.
        "mag_llm": bool(agent.get("llm")),
        "herkomst": kennis.get("herkomst"), "toegevoegd": kennis.get("toegevoegd"),
        "aanleiding": _zin(kennis.get("aanleiding")), "regels": regels,
        "toegepast": sum(1 for r in regels if r["vraagregel"]),
    }


def configuratie(agentprofiel_pad, bronregister=None, agents_pad=None) -> dict:
    """Alles wat de agent configureert, in één antwoord.

    `bronregister` is de lijst uit `vthchat.bronregister.laad()` — de 42 bronnen uit het
    MAAS-VTH-pakket. Die hoort hier omdat de vraag "waarom krijg ik hierop geen antwoord"
    meestal met dat register te beantwoorden is: de bron staat erin, maar is niet aangesloten.
    """
    pad = Path(str(agentprofiel_pad))
    if pad.exists():
        tekst = pad.read_text(encoding="utf-8")
        profiel = {"beschikbaar": True, "pad": _kort_pad(pad),
                   "frontmatter": _frontmatter(tekst), "secties": _secties(tekst),
                   "regels": len(tekst.splitlines())}
    else:
        profiel = {"beschikbaar": False, "pad": _kort_pad(pad),
                   "reden": "het agentbestand ontbreekt; zonder profiel draait de agent op "
                            "niets wat een lezer kan nakijken",
                   "frontmatter": {}, "secties": []}

    # `kennis` is de regel in het kennisblok van de agent waar deze vraagregel op rust, of
    # None voor de tien regels die er vanaf het begin waren. Afgeleid uit `KENNISREGEL_PER_VRAAG`
    # in `vragen.py`, zodat de pagina niet zelf hoeft te weten welke vraag waarop leunt.
    vraagregels = [{"id": f.__name__.replace("vraag_", ""), "functie": f.__name__,
                    "uitleg": (f.__doc__ or "").strip().splitlines()[0] if f.__doc__ else None,
                    "kennis": vragen_mod.KENNISREGEL_PER_VRAAG.get(f.__name__)}
                   for f in vragen_mod.VRAAGREGELS]
    aannames = [{k: v for k, v in a.items() if k != "drukt_op"} for a in aannames_mod.AANNAMES]
    signaalregels = [{"id": r.id, "kop": r.kop, "laag": r.laag,
                      "voorbehoud": signalen_mod.is_voorbehoud(r.id),
                      "drempel": signalen_mod.DREMPELS[r.id][0],
                      "omvang": signalen_mod.DREMPELS[r.id][1]}
                     for r in signalen_mod.REGELS]

    kennis = _kennisblok(agents_pad, vraagregels)

    reg = list(bronregister or [])
    return {
        "profiel": profiel,
        "bronregister": {
            "beschikbaar": bool(reg),
            "telling": bronregister_mod.telling(reg) if reg else {},
            "bronnen": [{"id": r["id"], "bron": r["bron"], "houder": r["houder"],
                         "url": r["url"] or None, "prioriteit": r["prioriteit"],
                         "toegang": r["toegang"], "informatie": r["informatie"],
                         "aangesloten_als": r["aangesloten_als"],
                         "aandachtspunt": r["aandachtspunt"] or None} for r in reg],
            "reden": None if reg else "het bronnenregister (docs/maas-vth-bronnen.csv) is niet "
                                      "geladen; zonder dat kan de chat bij een vraag die zij "
                                      "niet bedient niet zeggen waar het antwoord wél leeft",
        },
        "vermogens": list(vthchat.VERMOGENS),
        "vermogens_met_taalmodel": list(vthchat.met_taalmodel()),
        "vraagregels": vraagregels,
        "blokkades": list(vragen_mod.BLOKKADES),
        "aannames": aannames,
        "gevoeligheden": list(aannames_mod.GEVOELIGHEDEN),
        "banden": [{"id": b, "uitleg": aanpak_mod.BAND_UITLEG[b]} for b in aanpak_mod.BANDEN],
        "volgorde": ("Papier vóór bron vóór veld: een monster is alleen iets waard tegen een "
                     "eis waarvan vaststaat dat zij geldt."),
        "statussen": list(service_mod.STATUSSEN),
        "signaalregels": signaalregels,
        "kennis": kennis,
        "taalregel": {"verboden": list(vthchat.VERBODEN),
                      "waar": "elke uitlegtekst en elke antwoordzin wordt hierop gepoort; een "
                              "zin die de regel breekt wordt niet opgeschoond maar verworpen"},
        "telling": {
            "vraagregels": len(vraagregels),
            "aannames": len(aannames),
            "aannames_hoog": sum(1 for a in aannames if a["gevoeligheid"] == "hoog"),
            "signaalregels": len(signaalregels),
            "signaalregels_papier": sum(1 for r in signaalregels if r["laag"] == "papier"),
            "signaalregels_voorbehoud": sum(1 for r in signaalregels if r["voorbehoud"]),
            "vermogens": len(vthchat.VERMOGENS),
            "vermogens_met_taalmodel": len(vthchat.met_taalmodel()),
            "kennisregels": len(kennis.get("regels") or []),
            "kennisregels_toegepast": kennis.get("toegepast") or 0,
            "vraagregels_met_kennis": sum(1 for r in vraagregels if r["kennis"]),
        },
    }
