"""Verdicht de meetgegevens van het Waterkwaliteitsportaal tot een bruikbare set.

De downloadmodule van het Waterkwaliteitsportaal levert per waterbeheerder en meetjaar twee
CSV's: de meetobjecten (de punten) en de meetwaarden. Dat laatste bestand is voor één beheerder
al 142 MB — te groot om bij elke paginaweergave te lezen. Dit script maakt er één compact
bestand van: per meetpunt en stof het aantal metingen, de mediaan, het maximum en de periode.

De mediaan is de hoofdwaarde, niet het gemiddelde. Meetreeksen bevatten uitschieters — zink op
Eijsden heeft mediaan 4,54 en maximum 49,7 µg/l — en één piek mag het beeld niet bepalen. Het
maximum staat er apart bij, want dat is wat een normtoets interesseert.

Vier dingen die je bij deze bron moet weten, allemaal gemeten op 2026-10-01:

  * `MonsterCompartimentCode` is bij de chemische metingen **leeg**, niet `OW`. Wie daarop
    filtert houdt nul stikstof- en zinkmetingen over.
  * `KwaliteitsoordeelCode = '99'` betekent "Hiaat waarde" en draagt de sentinel
    999999999999 — 3000 van de 384.259 rijen, geteld over **alle** parameters in het bestand
    (niet beperkt tot de drie labstoffen; daarbinnen zijn het er maar 18). Zonder filter wordt
    het maximum onzin.
  * **`HoedanigheidCode` scheidt grootheden die er hetzelfde uitzien.** Zink staat op élk
    Maas-meetpunt in twee reeksen: `NVT` (totaal) en `nf` (opgelost, na filtratie). Bij Eijsden
    ponton is dat 52 metingen met mediaan 7,15 µg/l tegen 52 met mediaan 2,80. Sleutel je daar
    niet op, dan rolt er een mediaan van 4,54 uit — een concentratie die niemand heeft gemeten.
    De KRW-norm voor zink geldt bovendien voor de opgeloste fractie, dus poolen maakt ook het
    latere normoordeel onbruikbaar. Stikstof (`N`) en PFOA (`NVT`) zijn vandaag uniform, maar
    `Npg`/`Nnf` bestaan elders in dezelfde download.
  * `Monsterophaaldatum` is bij de chemische metingen eveneens **leeg**. De datum staat in
    `Begindatum` (en dezelfde waarde nogmaals in `Resultaatdatum`). Wie alleen op
    `Monsterophaaldatum` leest, houdt voor elk punt en elke stof een lege periode over. Dit
    hoort in dezelfde familie als de eerste valkuil: deze bron laat velden leeg waar je ze
    verwacht.

Er is geen machine-ingang: de Digitale Delta API van RWS geeft 401 op elk data-eindpunt, en de
WKP-module die metingen via die API gaat publiceren komt pas begin 2027. Dit blijft dus een
momentopname die een mens ophaalt.
"""
import argparse
import csv
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

# Kwaliteitsoordelen die we meetellen. '99' (Hiaat waarde) niet — zie de moduletekst.
GOEDE_OORDELEN = {"00", "03", "90"}

# De drie stoffen waarmee dit lab begon. **Geen scope meer, maar een ondergrens**: sinds
# 4 december 2026 wordt de stoffenlijst afgeleid uit de referentiebestanden met de regel in
# `kmg/stoffenkeuze.py`, en deze drie blijven er hoe dan ook in zitten zodat de gepubliceerde
# reeksen van vóór die verbreding vergelijkbaar blijven.
#
# Dat deze set jarenlang de hele scope wás, is de duurste soort fout die dit lab maakt: de ruwe
# download draagt de metalen gewoon (±1780 metingen per metaal over 70 meetpunten), en "wij
# volgen drie stoffen" las als een eigenschap van de bron terwijl het een eigenschap van onze
# vraag was. Precies de negen-van-de-33-kolommen uit de Atlas, nog een keer.
EERSTE_DRIE = {"Ntot", "Zn", "PFOA"}

#: Blijft bestaan als naam, maar is nu de ondergrens en niet de keuze.
LABSTOFFEN = EERSTE_DRIE

BRON = {
    "naam": "Waterkwaliteitsportaal",
    "houder": "Informatiehuis Water",
    "url": "https://wkp.rws.nl/downloadmodule",
    "informatiemodel": "Aquo IM Metingen",
}


def _getal(tekst: str) -> float | None:
    """De CSV gebruikt soms een komma als decimaalteken."""
    try:
        return float((tekst or "").strip().replace(",", "."))
    except ValueError:
        return None


def _lees_objecten(pad: str) -> dict:
    uit = {}
    with open(pad, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            code = (r.get("MeetobjectCode") or "").strip()
            if not code:
                continue
            x, y = _getal(r.get("GeometriePuntX_RD", "")), _getal(r.get("GeometriePuntY_RD", ""))
            uit[code] = {
                "code": code,
                "naam": (r.get("Omschrijving") or "").strip() or code,
                "rd": [x, y] if x is not None and y is not None else None,
                "waterlichaam": (r.get("HoortbijGeoobjectIdentificatie") or "").strip() or None,
            }
    return uit


#: De conventie die Rijkswaterstaat in haar eigen toetsresultaten toepast op een stof die niet
#: boven de rapportagegrens is aangetroffen. **Afgeleid uit `krw_normen.json`, niet aangenomen**:
#: de verhouding `getoetst / rapportagegrens` is daar bij grondslag *jaargemiddelde* exact 0,500
#: in 1026 van 1513 gevallen, en bij *maximum* exact 1,000 in 843 van 1156.
#:
#: Waarom dit erin moet: dit lab gebruikte de ruwe `<`-waarde en publiceerde daardoor **31
#: normoverschrijdingen die de bron zelf als `Voldoet` beoordeelt** -- alle vijf bij Stevensweert
#: bijvoorbeeld. Zie `docs/datakwaliteitsdossier-maas.md` bevinding A1 en A5.
#:
#: Let op wat dit *niet* is: een schatter voor de werkelijke concentratie. Substitutie is daar
#: ongeschikt voor (vragenset D3/W5 in het dossier). Dit is de conventie waarmee de **toets**
#: wordt uitgevoerd, en zij wordt als conventie gelabeld in plaats van als meting.
CONVENTIE_FACTOR = {"gemiddelde": 0.5, "maximum": 1.0}


def _ci_mediaan(ws: list[float], dekking: float = 0.95) -> dict | None:
    """Het exacte, verdelingsvrije betrouwbaarheidsinterval op de mediaan.

    Via ordestatistieken met de binomiale verdeling: zoek de grootste *k* waarvoor
    P(X₍ₖ₎ ≤ mediaan ≤ X₍ₙ₊₁₋ₖ₎) ≥ `dekking`. Geen normaliteitsaanname, wat bij
    milieuconcentraties (scheef en gecensureerd) wezenlijk is.

    **Vier eerlijkheidspunten, alle vier uit de wetenschapsreview van het datakwaliteitsdossier.
    Zonder deze vier is dit interval optimistischer dan het lijkt:**

    1. `dekking_werkelijk` staat erbij en is niet 0,95. Bij discrete ordestatistieken springt de
       dekking in stappen; de grootste *k* die 95% nog haalt komt doorgaans op 97,8% uit. Dat
       "95%" noemen is een afronding die niemand kan narekenen.
    2. `breedte_nul` markeert een interval van één punt. Dat komt bij 45% van de reeksen voor en
       in 99,3% daarvan door **censurering**: een reeks van identieke rapportagegrenzen geeft een
       interval zonder breedte. Dat is geen precisie maar afwezigheid van informatie.
    3. Het interval dekt alleen de **steekproefonzekerheid**. Opeenvolgende maandmetingen zijn
       gecorreleerd (lag-1 ρ ≈ +0,39 over deze set), dus de effectieve steekproefgrootte is
       kleiner dan n en het échte interval is **breder**. `autocorrelatie_lag1` staat er daarom
       per reeks bij, zodat de pagina het voorbehoud met een getal kan onderbouwen.
    4. Er is géén uitschietertoets. 160 reeksen dragen een maximum boven tienmaal hun mediaan.
       Dit interval is daar robuust tegen (het is een ordestatistiek), maar het gemiddelde dat
       elders wordt gebruikt niet.

    Levert `None` onder n = 6: daar bestaat geen interval met 95% dekking, en een gegokt
    interval is slechter dan geen interval. **Die ondergrens is documentatie en geen gedrag** --
    bij n = 5 haalt geen enkele *k* de dekking, dus de lus levert dan toch `None`. Een mutatie
    op `n < 6` verandert daarom niets, en dat is geen gat in de test maar een eigenschap van de
    binomiale verdeling.
    """
    import math
    n = len(ws)
    if n < 6:
        return None
    s = sorted(ws)
    beste = None
    for k in range(1, n // 2 + 1):
        staart = sum(math.comb(n, i) for i in range(k)) / 2 ** n
        dek = 1 - 2 * staart
        if dek >= dekking:
            beste = (s[k - 1], s[n - k], dek)
        else:
            break
    if beste is None:
        return None
    laag, hoog, dek = beste
    return {"laag": round(laag, 9), "hoog": round(hoog, 9),
            "dekking_werkelijk": round(dek, 4),
            "breedte_nul": laag == hoog}


def _autocorrelatie_lag1(paren: list[tuple]) -> float | None:
    """De lag-1 correlatie van de reeks in de tijd, als maat voor hoe onafhankelijk de
    waarnemingen zijn. Positief betekent dat het betrouwbaarheidsinterval te smal is: de
    effectieve steekproefgrootte is dan kleiner dan n."""
    import statistics as _st
    reeks = [w for d, w in sorted(paren, key=lambda t: (t[0] or "")) if d is not None]
    if len(reeks) < 8:
        return None
    a, b = reeks[:-1], reeks[1:]
    if len(set(a)) < 2 or len(set(b)) < 2:
        return None
    try:
        return round(_st.correlation(a, b), 4)
    except (ValueError, ZeroDivisionError):      # pragma: no cover -- degenererende reeks
        return None


def _censurering(v: dict, zomer: list[float]) -> dict:
    """De censureringsstatus van een reeks, plus de aggregaten volgens de toetsconventie.

    Vier velden die de verdichte set tot nu toe niet droeg, en zonder welke noch de
    nauwkeurigheid noch de toetsconventie buiten dit script te bepalen is:

    * `rapportagegrens` -- de hoogste gecensureerde waarde die in de reeks voorkomt;
    * `mediaan_is_rapportagegrens` -- of het getal dat dit lab publiceert een grens is en geen
      concentratie. Over de hele set geldt dat voor 4621 van de 8666 reeksen;
    * `volledig_onder_rapportagegrens` -- geen enkele meting boven de grens (3461 reeksen);
    * de aggregaten met de conventie toegepast, zodat `kmg/doelen.py` de toets kan uitvoeren
      zoals de bron haar uitvoert.
    """
    import statistics as _st
    ws, cs = v["waarden"], v["gecensureerd"]
    n = len(ws)
    paren = sorted(zip(ws, cs), key=lambda t: t[0])
    midden = [paren[n // 2]] if n % 2 else [paren[n // 2 - 1], paren[n // 2]]
    halve = [w * CONVENTIE_FACTOR["gemiddelde"] if c else w for w, c in zip(ws, cs)]
    # Het zomergemiddelde kent zijn eigen waardenlijst; de censureringsvlaggen staan in dezelfde
    # volgorde als `paren` in `v`, dus die moeten hier opnieuw worden gekoppeld.
    zomer_cens = [(w, c) for (d, w), c in zip(v["paren"], cs)
                  if d and d[5:7] in _ZOMERMAANDEN]
    zomer_halve = [w * CONVENTIE_FACTOR["gemiddelde"] if c else w for w, c in zomer_cens]
    return {
        "ci_mediaan": _ci_mediaan(ws),
        "autocorrelatie_lag1": _autocorrelatie_lag1(v["paren"]),
        "rapportagegrens": max((w for w, c in zip(ws, cs) if c), default=None),
        "mediaan_is_rapportagegrens": all(c for _w, c in midden),
        "volledig_onder_rapportagegrens": all(cs) if cs else False,
        "mediaan_conventie": round(_st.median(halve), 9),
        "jaargemiddelde_conventie": round(_st.fmean(halve), 9) if halve else None,
        "zomergemiddelde_conventie": (round(_st.fmean(zomer_halve), 9)
                                      if zomer_halve else None),
        # Het maximum krijgt de volle grens, precies zoals de bron doet -- dus gelijk aan het
        # gewone maximum. Het staat er expliciet bij zodat de conventie compleet af te lezen is.
        "maximum_conventie": round(max(ws), 9) if ws else None,
    }


# Het KRW-zomerhalfjaar voor de fysisch-chemische parameters: april tot en met september.
_ZOMERMAANDEN = {"04", "05", "06", "07", "08", "09"}


def labstoffen(aquo_pad: str | None, normen_pad: str | None,
               doelen_pad: str | None) -> dict:
    """De stoffen die verdicht worden, afgeleid met de regel uit `kmg/stoffenkeuze.py`.

    Criterium 1 tot 3 (geldige Aquo-code, omrekenbare eenheid, een norm of een doel) zijn hier
    te beantwoorden; criterium 4 — er is werkelijk een meting — beantwoordt de verdichting zelf
    door alleen weg te schrijven wat zij aantreft.

    Ontbreekt een referentiebestand, dan valt dit terug op `EERSTE_DRIE` en zegt dat **luid**:
    stil drie stoffen verdichten terwijl de bron er honderd draagt is hoe deze fout is ontstaan.
    """
    from leefomgevinglab.usecases.kmg import doelen as doelen_mod
    from leefomgevinglab.usecases.kmg import lozingsmodel, stoffenkeuze

    if not (aquo_pad and normen_pad and doelen_pad):
        return {"stoffen": set(EERSTE_DRIE), "afgeleid": False,
                "reden": "geen --aquo/--normen/--doelen meegegeven; teruggevallen op de drie "
                         "stoffen waarmee dit lab begon",
                "keuze": {}}
    keuze = stoffenkeuze.bepaal(lozingsmodel.laad_parameters(aquo_pad),
                                doelen_mod.laad_normen(normen_pad),
                                doelen_mod.laad(doelen_pad))
    if not keuze.get("beschikbaar"):
        return {"stoffen": set(EERSTE_DRIE), "afgeleid": False,
                "reden": keuze.get("reden"), "keuze": keuze}
    return {"stoffen": set(keuze["codes"]) | set(EERSTE_DRIE), "afgeleid": True,
            "reden": None, "keuze": keuze}


def verdicht(meetobjecten_pad: str, meetwaarden_pad: str,
             stoffen: set[str] | None = None, keuze: dict | None = None) -> dict:
    """Twee CSV's in, één compacte structuur uit.

    Boekhouding in `telling`: `meegeteld` telt de rijen die de inhoudelijke filters doorstaan
    (stof, kwaliteitsoordeel, leesbare waarde). Een deel daarvan valt daarna alsnog af omdat het
    meetobject niet voorkomt in het meetobjectenbestand — dat aantal staat apart in
    `onbekend_meetobject`, als deelverzameling van `meegeteld` (geen aftrek ervan). De som van
    alle `n` over `punten` plus `onbekend_meetobject` is dus gelijk aan `meegeteld`.
    """
    stoffen = stoffen or LABSTOFFEN
    objecten = _lees_objecten(meetobjecten_pad)
    telling = {"rijen": 0, "meegeteld": 0, "hiaatwaarden": 0, "onleesbaar": 0,
               "buiten_stoffen": 0, "onbekend_meetobject": 0, "gemengde_eenheid": 0}
    verzameld = {}          # (puntcode, stofcode, hoedanigheid) -> dict met waarden
    meetjaar = None

    with open(meetwaarden_pad, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            telling["rijen"] += 1
            meetjaar = meetjaar or (r.get("Meetjaar") or "").strip() or None
            par = (r.get("ParameterCode") or "").strip()
            if par not in stoffen:
                telling["buiten_stoffen"] += 1
                continue
            if (r.get("KwaliteitsoordeelCode") or "").strip() not in GOEDE_OORDELEN:
                # Code '99' = "Hiaat waarde": draagt de sentinel 999999999999 i.p.v. een
                # echte meting. Andere afgekeurde codes vallen hier ook onder.
                telling["hiaatwaarden"] += 1
                continue
            waarde = _getal(r.get("Numeriekewaarde", ""))
            if waarde is None:
                telling["onleesbaar"] += 1
                continue
            punt = (r.get("MeetobjectCode") or "").strip()
            hoed = (r.get("HoedanigheidCode") or "").strip()
            eenheid = (r.get("EenheidCode") or "").strip()
            # Sleutelen op hoedanigheid is niet optioneel: zink komt op élk Maas-meetpunt in twee
            # reeksen voor, totaal (NVT) en opgelost na filtratie (nf), met medianen die een
            # factor 2,5 verschillen. Zonder deze sleutel worden die tot één mediaan gepoold en
            # staat er een concentratie op de pagina die niemand gemeten heeft.
            sleutel = (punt, par, hoed)
            v = verzameld.setdefault(sleutel, {
                "code": par,
                "naam": (r.get("ParameterOmschrijving") or par).strip(),
                "eenheid": eenheid,
                "hoedanigheid": hoed,
                "hoedanigheid_naam": (r.get("HoedanigheidOmschrijving") or "").strip(),
                "waarden": [], "gecensureerd": [], "onder_rapportagegrens": 0,
                "data": [], "eenheden": set(), "paren": [],
            })
            v["eenheden"].add(eenheid)
            v["waarden"].append(waarde)
            # Of déze waarde een rapportagegrens is en geen meting. Nodig voor twee dingen die
            # zonder deze vlag niet te doen zijn: weten of de mediaan zelf een grens is, en de
            # toetsconventie toepassen (zie `_conventie` hieronder).
            v["gecensureerd"].append((r.get("Limietsymbool") or "").strip() == "<")
            # Datum bij de waarde bewaren: het KRW-oordeel voor de fysisch-chemische parameters
            # gaat over het **zomergemiddelde**, niet over een jaargemiddelde of -mediaan. Zonder
            # de maand bij elke waarde is dat achteraf niet meer te berekenen.
            v["paren"].append((None, waarde))
            if (r.get("Limietsymbool") or "").strip() == "<":
                v["onder_rapportagegrens"] += 1
            d = ((r.get("Monsterophaaldatum") or "").strip()
                 or (r.get("Begindatum") or "").strip()
                 or (r.get("Resultaatdatum") or "").strip())
            if d:
                v["data"].append(d)
            v["paren"][-1] = (d or None, waarde)
            telling["meegeteld"] += 1

    punten = {}
    for (puntcode, _par, _hoed), v in verzameld.items():
        # De eenheid werd van de eerste rij van de reeks genomen. Controleer dat de rest
        # dezelfde draagt: een reeks met twee eenheden levert een mediaan over twee
        # grootheden, en dat is precies de aanname die dit lab al een factor 1000 heeft gekost.
        if len(v["eenheden"]) > 1:
            telling["gemengde_eenheid"] += len(v["waarden"])
            continue
        obj = objecten.get(puntcode)
        if obj is None:
            # Meetwaarde verwijst naar een MeetobjectCode die niet in het meetobjectenbestand
            # staat — de twee WKP-bestanden passen dan niet bij elkaar. Niet stil laten vallen.
            telling["onbekend_meetobject"] += len(v["waarden"])
            continue
        p = punten.setdefault(puntcode, {**obj, "stoffen": []})
        data = sorted(v["data"])
        zomer = [w for d, w in v["paren"] if d and d[5:7] in _ZOMERMAANDEN]
        cens = _censurering(v, zomer)
        p["stoffen"].append({
            "code": v["code"], "naam": v["naam"], "eenheid": v["eenheid"],
            "hoedanigheid": v["hoedanigheid"], "hoedanigheid_naam": v["hoedanigheid_naam"],
            "n": len(v["waarden"]),
            "mediaan": round(statistics.median(v["waarden"]), 6),
            "maximum": round(max(v["waarden"]), 6),
            "onder_rapportagegrens": v["onder_rapportagegrens"],
            # Het zomergemiddelde is de grootheid waartegen de KRW-klassengrenzen gelden. Apart
            # van de mediaan, want die twee zijn niet uitwisselbaar en een pagina die ze door
            # elkaar haalt toetst tegen de verkeerde norm.
            "zomergemiddelde": round(statistics.fmean(zomer), 6) if zomer else None,
            "n_zomer": len(zomer),
            # Het jaargemiddelde hoort bij de chemische normen: de KRW-norm voor zink is een
            # JG-MKN (jaargemiddelde) naast een MAC-MKN (maximum). Dat staat met zoveel woorden
            # in de toetsresultaten -- WaardebewerkingsmethodeOmschrijving is "Jaargemiddelde"
            # respectievelijk "Maximum" -- dus beide grondslagen zijn hier nodig.
            "jaargemiddelde": round(statistics.fmean(v["waarden"]), 6) if v["waarden"] else None,
            "van": data[0] if data else None,
            "tot": data[-1] if data else None,
            **cens,
        })

    for p in punten.values():
        p["stoffen"].sort(key=lambda s: (s["code"], s["hoedanigheid"]))

    return {
        "meetjaar": meetjaar,
        "bron": BRON,
        "opgehaald_op": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "punten": sorted(punten.values(), key=lambda p: p["code"]),
        "telling": telling,
        # Waaróm deze stoffen. Zonder dit veld is uit het bestand niet op te maken of een
        # ontbrekende stof niet gemeten is of niet gevraagd -- en dat onderscheid is precies
        # waar dit lab eerder op is misgegaan.
        "stoffenkeuze": {
            "gevraagd": sorted(stoffen),
            "afgeleid": bool((keuze or {}).get("afgeleid")),
            "reden": (keuze or {}).get("reden"),
            "regel": "kmg/stoffenkeuze.py: geldige Aquo-code, omrekenbare eenheid, een norm of "
                     "een doel, en een meting in deze bron",
            "telling": ((keuze or {}).get("keuze") or {}).get("telling") or {},
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("meetobjecten", help="pad naar WKP_Meetobjecten_*.csv")
    ap.add_argument("meetwaarden", help="pad naar WKP_Meetwaarden_*.csv")
    ap.add_argument("--uit", required=True, help="pad voor het verdichte JSON-bestand")
    ap.add_argument("--aquo", help="pad naar aquo_parameters.json (criterium 1)")
    ap.add_argument("--normen", help="pad naar krw_normen.json (criterium 3, chemische norm)")
    ap.add_argument("--doelen", help="pad naar krw_doelen_2025.json (criterium 3, KRW-doel)")
    a = ap.parse_args()

    keuze = labstoffen(a.aquo, a.normen, a.doelen)
    if not keuze["afgeleid"]:
        print(f"LET OP: stoffenlijst niet afgeleid -- {keuze['reden']}", file=sys.stderr)
    else:
        t_ = keuze["keuze"]["telling"]
        print(f"stoffenkeuze: {t_['stoffen']} kandidaten "
              f"({t_['met_norm']} met een chemische norm, {t_['met_doel']} met een KRW-doel, "
              f"{t_['zonder_toets']} benoemde uitzondering); {t_['afgewezen']} afgewezen",
              file=sys.stderr)

    d = verdicht(a.meetobjecten, a.meetwaarden, stoffen=keuze["stoffen"], keuze=keuze)
    uit = Path(a.uit)
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    t = d["telling"]
    stoffen_uit = {s["code"] for p in d["punten"] for s in p["stoffen"]}
    reeksen = sum(len(p["stoffen"]) for p in d["punten"])
    print(f"{len(stoffen_uit)} stoffen gemeten van {len(keuze['stoffen'])} gevraagd, "
          f"{reeksen} reeksen (stof x hoedanigheid x punt)")
    print(f"meetjaar {d['meetjaar']}: {len(d['punten'])} punten, "
          f"{t['meegeteld']} metingen meegeteld van {t['rijen']} rijen "
          f"({t['hiaatwaarden']} hiaat, {t['onleesbaar']} onleesbaar, "
          f"{t['onbekend_meetobject']} onbekend meetobject, "
          f"{t['gemengde_eenheid']} gemengde eenheid) -> {uit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
