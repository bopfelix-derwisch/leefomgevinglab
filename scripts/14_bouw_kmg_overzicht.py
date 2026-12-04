#!/usr/bin/env python3
"""Het overzicht over alle Maas-meetpunten voorberekenen tot een klein JSON-bestand.

Waarom voorberekend en niet live: één meetpunt kost koud ongeveer 166 seconden — de Atlas-bevraging
plus een KRW-opzoeking per unieke vergunningcoördinaat. Warm (binnen de cache-dag) is dat ruim 5
seconden. Negen punten live achter elkaar is dus 25 minuten koud, en dat kan geen pagina-aanroep
zijn; een eindpunt dat het parallel doet zou bovendien door de tunnel heen in een gateway-timeout
lopen én negen keer tegelijk op RWS en de Atlas inhakken.

Daarmee is dit overzicht een **momentopname**, net als de meetset zelf, en het draagt om die reden
een ophaaldatum die de pagina toont. Dat is eerlijker dan het lijkt: de metingen zijn al een
handmatige momentopname (de Digitale Delta geeft 401, de WKP-module komt begin 2027), dus een
voorberekend overzicht voegt geen nieuw soort onzekerheid toe.

Het bestand bevat per meetpunt alleen wat de strook nodig heeft: per stof de gemeten waarde, de
vergunde bovengrens en het aandeel. Geen namen van bedrijven — die horen bij het meetpunt zelf, en
een overzicht dat ze zou dupliceren loopt uit de pas zodra de Atlas wijzigt.

Draaien:

    PYTHONPATH=src GELUIDSMETER_CONFIG_PATH=$PWD/core/config.yaml \\
      .venv/bin/python scripts/14_bouw_kmg_overzicht.py \\
      --metingen /mnt/nvme/geluidsmeter/data/external/wkp/metingen_2025.json \\
      --uit /mnt/nvme/geluidsmeter/data/external/wkp/kmg_overzicht.json

Let op: `.env` moet geladen zijn (`set -a && . ./.env && set +a`) voor de DSO-sleutel. Zonder die
sleutel valt alleen de KAN-laag weg; het overzicht gebruikt die niet, dus het bestand blijft geldig.
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from leefomgevinglab.usecases.kmg import service, stroomgebied


def _stof_regel(bijdrage: dict) -> dict:
    """Eén stof op één punt, teruggebracht tot wat de strook toont."""
    som = bijdrage.get("som_bovengrens") or 0.0
    rest = bijdrage.get("restant") or 0.0
    gemeten = som + rest
    toerekenbaar = bijdrage.get("toerekenbaar") is not False
    return {
        "code": bijdrage.get("stof"),
        "naam": bijdrage.get("naam"),
        "hoedanigheid": bijdrage.get("hoedanigheid"),
        "hoedanigheid_naam": bijdrage.get("hoedanigheid_naam"),
        # De hoedanigheid in leesbare vorm, mét de brontekst erin. "Niet van toepassing" naast
        # een stofnaam leest als "deze stof is niet van toepassing"; zie lozingsmodel.
        "hoedanigheid_uitleg": bijdrage.get("hoedanigheid_uitleg"),
        "eenheid": bijdrage.get("eenheid"),
        "toerekenbaar": toerekenbaar,
        "reden": bijdrage.get("reden"),
        "gemeten": round(gemeten, 6),
        "vergund": round(som, 6),
        # Het aandeel is alleen zinvol bij een positieve meting en een niet-negatief restant. Een
        # negatief restant betekent dat de vergunde plafonds samen de meting overstijgen; dat is
        # geen fout maar ook geen percentage, en we verzinnen er dus geen.
        #
        # Een niet-toerekenbare reeks krijgt uitdrukkelijk `None` en niet 0,0 procent. Nul leest als
        # "er valt niets toe te rekenen", terwijl de waarheid is "deze twee grootheden zijn niet te
        # vergelijken" -- de vergunning begrenst de totale vracht, de meting betreft een fractie.
        # Dat onderscheid staat op de pagina en hoort dus ook in dit bestand.
        "aandeel_pct": (round(som / gemeten * 100, 2)
                        if toerekenbaar and gemeten > 0 and rest >= 0 else None),
        "posten": len(bijdrage.get("posten") or []),
        # Het KRW-oordeel hoort in de strook, want juist daar wordt duidelijk dat bijna de hele Maas
        # op dezelfde klasse uitkomt terwijl het vergunde aandeel sterk verschilt.
        "klasse": (bijdrage.get("doel") or {}).get("klasse"),
        "doel_soort": (bijdrage.get("doel") or {}).get("soort"),
        "doel_waarde": (bijdrage.get("doel") or {}).get("goed_tot"),
        # De ruimte tot het doel of de norm, in de eenheid van de meting. Positief is wat er nog
        # bij kan; negatief betekent dat de waarde er al boven zit en "wat kan hier nog" geen
        # hoeveelheid is maar een tekort.
        "ruimte": (bijdrage.get("doel") or {}).get("ruimte"),
        "doel_element": (bijdrage.get("doel") or {}).get("element_naam"),
        "getoetste_waarde": (bijdrage.get("doel") or {}).get("getoetste_waarde"),
        "doel_grondslag": (bijdrage.get("doel") or {}).get("grondslag"),
        # Waarom er géén meetlat is, als die er niet is. "Geen norm gevonden" en "er is een norm
        # maar op een andere fractie" zijn twee verschillende uitspraken, en de tweede is bij
        # elk metaal het geval.
        "doel_reden": (bijdrage.get("doel") or {}).get("reden"),
        "norm_andere_fracties": (bijdrage.get("doel") or {}).get("andere_fracties"),
        # **Waarop het oordeel rust**: een meting, de toetsconventie voor een niet-aangetroffen
        # stof, of een volledig niet-aantreffen. Zonder dit veld is "Voldoet" op grond van een
        # halve rapportagegrens niet te onderscheiden van "Voldoet" op grond van een gemeten
        # concentratie -- en dat verschil is de kern van bevinding A1 in het datakwaliteitsdossier.
        "toets_waarde": (bijdrage.get("doel") or {}).get("toets_waarde"),
        # De censurering van de méting, los van de toets: ook een stof zonder norm kan een
        # reeks hebben waarin niets boven de rapportagegrens uitkwam.
        "meting": bijdrage.get("meting"),
    }


def bouw(metingen_pad: str, straal_m: int = 250000, doelen_pad: str | None = None,
         parameters_pad: str | None = None, normen_pad: str | None = None,
         waterlichamen_pad: str | None = None) -> dict:
    punten = service.meetpunten(metingen_pad)
    # Het waterlichaamregister één keer, voor het watertype per punt. Zonder register blijft
    # `hoofdstroom` op None staan -- uitdrukkelijk niet op True, want dan zou de uitzondering
    # stil wegvallen juist waar het register ontbreekt.
    register_wl = stroomgebied.laad(waterlichamen_pad)
    uit = []
    for i, p in enumerate(punten, 1):
        t0 = time.time()
        b = service.beeld(p["code"], metingen_pad, live=True, straal_m=straal_m,
                          doelen_pad=doelen_pad, parameters_pad=parameters_pad,
                          normen_pad=normen_pad, waterlichamen_pad=waterlichamen_pad)
        reg = b["mag"].get("register") or []
        in_band = sum(len(band.get("vergunningen") or [])
                      for band in b["stroomprofiel"]["banden"])
        uit.append({
            "code": p["code"], "naam": p.get("naam"),
            "waterlichaam": p.get("waterlichaam"),
            "waterlichaam_naam": p.get("waterlichaam_naam"),
            # Het watertype uit het KRW-register, en daaruit of een eendimensionaal
            # verdunningsmodel hier geldig is. Vier van de negen punten liggen op zoet
            # getijdenwater (R8) of overgangswater (O2b) en dragen zes van de tien hoogste
            # aandelen -- zie `kmg/stroomgebied.is_hoofdstroom` en bevinding D3 in het
            # datakwaliteitsdossier.
            "watertype": stroomgebied.watertype(register_wl, p.get("waterlichaam")),
            "hoofdstroom": stroomgebied.is_hoofdstroom(register_wl, p.get("waterlichaam")),
            "register": len(reg),
            # Hoeveel registerposten een herleidbare vracht dragen. Dit is de maat voor hoe ver je
            # komt met vergunningen zoals ze nu zijn opgeslagen, en daarmee het cijfer waar het
            # informatiemodel-betoog op staat -- dus hoort het uit de data te komen en niet uit een
            # tekst die na de volgende verversing niet meer klopt.
            "met_vracht": sum(1 for p_ in reg if p_.get("vrachten")),
            # Wat het informatiemodel oplevert ten opzichte van de koppeling op Nederlandse naam:
            # hoeveel stoffen er uit hetzelfde register te halen zijn, en bij hoeveel vergunningen.
            "model": {
                **( (b["mag"].get("informatiemodel") or {}).get("telling") or {} ),
                "stoffen_oud": len({k for p_ in reg for k in (p_.get("vrachten") or {})}),
                "stoffen_aquo": len({k for p_ in reg for k in (p_.get("vrachten_aquo") or {})}),
                "posten_oud": sum(1 for p_ in reg if p_.get("vrachten")),
                "posten_aquo": sum(1 for p_ in reg if p_.get("vrachten_aquo")),
            },
            "in_band": in_band,
            "zonder_waterlichaam": len(b["stroomprofiel"].get("zonder_waterlichaam") or []),
            # Waarop de afbakening berust, nu het stroomgebied dat doet in plaats van de
            # zoekstraal: hoeveel vergunningen er meegerekend zijn en waarom de rest niet.
            "stroomgebied": b.get("stroomgebied") or {},
            "mag_status": b["mag"].get("status"),
            # De regelslaag erbij: hoeveel regelingen het DSO op dit punt teruggeeft en hoeveel
            # daarvan de waterkwaliteit raken. Op /waterverhaal stonden die twee hardgecodeerd, en
            # ze waren binnen drie weken achterhaald (6 werd 8 toen de Omgevingsregeling opdook).
            "kan": {"status": b["kan"].get("status"),
                    "regelingen": len(b["kan"].get("regelingen") or []),
                    "raakt": sum(1 for r in (b["kan"].get("regelingen") or [])
                                 if r.get("van_toepassing"))},
            "stoffen": [_stof_regel(x) for x in (b.get("bijdragen") or [])],
        })
        print(f"  [{i}/{len(punten)}] {p['code']:<22} {time.time() - t0:5.1f}s "
              f"· {len(reg)} vergunningen", flush=True)
    return {
        "opgehaald_op": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "straal_m": straal_m,
        "punten": uit,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--metingen", required=True, help="pad naar de verdichte meetset")
    ap.add_argument("--uit", required=True, help="pad voor het overzicht-JSON")
    ap.add_argument("--straal", type=int, default=250000,
                    help="ophaalstraal in meters; het district bepaalt wat meetelt")
    ap.add_argument("--waterlichamen", default=None,
                    help="pad naar krw_waterlichamen.json (scripts/18)")
    ap.add_argument("--doelen", default=None, help="pad naar de verdichte KRW-doelen")
    ap.add_argument("--parameters", default=None, help="pad naar de Aquo-parameterreferentie")
    ap.add_argument("--normen", default=None, help="pad naar de chemische KRW-normen")
    a = ap.parse_args()

    d = bouw(a.metingen, straal_m=a.straal, doelen_pad=a.doelen,
             waterlichamen_pad=a.waterlichamen,
             parameters_pad=a.parameters, normen_pad=a.normen)
    uit = Path(a.uit)
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    met = sum(1 for p in d["punten"] for s in p["stoffen"] if (s["aandeel_pct"] or 0) > 0)
    print(f"{len(d['punten'])} meetpunten, {met} stof-punt-combinaties met een vergund aandeel "
          f"-> {uit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
