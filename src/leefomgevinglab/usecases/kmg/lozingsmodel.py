"""Voorstel: een informatiemodel voor lozingsvoorschriften, en de dataficering van wat er ligt.

Dit is het model dat de memo op `/watermodel` bepleit, hier uitgevoerd op de echte Atlas-data. Het
doet twee dingen die uit elkaar gehouden moeten worden:

1. **Het legt vast wat een voorschrift als gegeven is** — welke stof, welke hoedanigheid, welke
   eenheid, welke grondslag, welke waarde, waar en wanneer geldig.
2. **Het legt vast hoe zeker we daarvan zijn.** Elk veld draagt een `zekerheid`: afkomstig uit de
   bron, afgeleid via een referentietabel, aangenomen, of ontbrekend. Dat tweede is het punt van de
   oefening. Een model dat alleen de velden vastlegt, maakt een onvolledige vergunning er netjes
   uitziend; een model dat de zekerheid meevoert, maakt zichtbaar wat er mist.

**⚠️ Wat de bron geeft — en wat dit lab tot 2026-11-29 ten onrechte 'ontbrekend' noemde.** Hier
stond dat een Atlas-voorschrift vijf velden heeft en dat hoedanigheid én geldigheidsperiode
volledig ontbreken. Allebei onwaar. De voorschriftentabel draagt **33 velden**; de connector
vroeg er negen op. `Hoedanigheid` is gevuld in **780 van de 782** rijen, `Begin_datum_geldig` in
771 en `Eind_datum_geldig` in 162. "De bron kent het niet" was in werkelijkheid "wij vroegen het
niet", en dat is een verschil dat dit model juist hoort te laten zien.

Wat er ná die correctie overblijft, is kleiner maar echt:

* **De hoedanigheid staat er, maar zegt voor zink niets.** Van de 35 zinkvoorschriften dragen er
  32 `Niet van toepassing` en 3 `t.o.v. maatgevende afvoer`; precies één rij in de hele tabel
  zegt `na filtratie (opgeloste fractie)`. De waarde komt dus uit de bron (`NVT` is een echte
  Aquo-hoedanigheid, dezelfde die de meetkant voert), maar de lézing ervan als *totale* fractie
  blijft een aanname van dit lab — zie `HOEDANIGHEID_AANNAME`, dat nu alleen nog geldt voor de
  twee rijen zonder waarde.
* **De geldigheidsperiode staat er, maar is meestal open.** 620 van de 782 rijen dragen geen
  einddatum, dus "geldt nog" is daar aangenomen en niet vastgesteld. Waar zij er wél staat is
  zij hard: 116 rijen waren op 2026-11-29 verlopen en telden tot die dag mee in de vergunde
  vracht. Zie `usecases/voorschrift_geldigheid`.

**De parameterreferentie komt uit Aquo zelf.** `scripts/16` leest de **Aquo-domeintabel
Parameter** — aquo.nl publiceert elke domeintabel als CSV — en houdt daaruit 5630 geldige codes
over; de 1479 vervallen codes gaan eruit, want koppelen aan een code die niet meer geldt levert
schijnzekerheid op. Alternatieve termen tellen mee als ingang, want daar zitten juist de
schrijfwijzen in die een vergunning gebruikt.

Dat is gemeten tegen de vorige aanpak, waarin de tabel werd afgeleid uit de WKP-meetwaarden: op
dezelfde 367 voorschriften gaat het van 210 bruikbaar (57%) naar 309 (84%). De winst zit in
alledaagse begrippen die Rijkswaterstaat niet als chemische meting publiceert maar die in elke
vergunning staan — `Zuurgraad` → `pH`, `Zwevende stof` → `ZS`, `Debiet` → `Q`, `stikstof Kjeldahl`
→ `NKj`. De afleiding uit een meetbestand blijft als terugval bestaan voor wie die tabel niet heeft.
"""
import json
from pathlib import Path

# Hoe zeker een veld is. De volgorde is die van afnemende betrouwbaarheid en wordt gebruikt om de
# zwakste schakel van een voorschrift te bepalen.
ZEKERHEDEN = ("uit de bron", "afgeleid", "aangenomen", "ontbreekt")

# De aanname over hoedanigheid, expliciet en op één plek, zodat zij aanvechtbaar is.
HOEDANIGHEID_AANNAME = {
    "code": "NVT",
    "zekerheid": "aangenomen",
    "herkomst": ("de bron noemt geen hoedanigheid; een effluentvoorschrift wordt hier gelezen als "
                 "de totale fractie, omdat daar in de praktijk op gehandhaafd wordt"),
}

#: De hoedanigheden zoals de Atlas ze schrijft, naar de Aquo-code die de meetkant ook voert.
#: Alleen wat eenduidig te vertalen is staat hier; de rest komt mét haar brontekst en zónder
#: code door, want een verzonnen code zou de vergelijking met een meting schijnbaar mogelijk
#: maken. `t.o.v. maatgevende afvoer` is met opzet niet gemapt: dat is geen fractie maar een
#: rekenconditie, en hem op `NVT` zetten zou hem vergelijkbaar maken met een totaalmeting.
HOEDANIGHEID_CODES = {
    "niet van toepassing": "NVT",
    "na filtratie (opgeloste fractie)": "nf",
    "uitgedrukt in stikstof": "N",
    "uitgedrukt als stikstof": "N",
    "uitgedrukt in fosfor": "P",
    "uitgedrukt als fosfor": "P",
}

#: Vrachteenheid → (factor naar kg/jaar, de periode waarover de eis geldt). De periode is niet
#: decoratie: twee vrachteisen over een verschíllende periode zijn gelijktijdige grenzen en geen
#: alternatieven, en dan is de strakste bindend. Zie `vrachten_op_code`.
VRACHT_NAAR_JAAR = {
    "kg/jaar": (1.0, "jaar"), "ton/jaar": (1000.0, "jaar"),
    "kg/week": (52.0, "week"),
    "kg/d": (365.0, "dag"), "g/d": (0.365, "dag"),
    "kg/u": (8760.0, "uur"),
}

#: Hoedanigheden waarvan een meting met een vergunde vracht te vergelijken is: de hele stof.
#: `NVT` = niet van toepassing (de stof zelf), `N` = uitgedrukt in stikstof, `P` = uitgedrukt in
#: fosfor. Alle drie zijn de héle stof, alleen in een andere rekeneenheid uitgedrukt.
#:
#: Alles daarbuiten is een **deelgrootheid** en daar rekenen we niet aan toe. De bron gebruikt er
#: vijf: `nf` (opgeloste fractie na filtratie), `pg` (particulair gebonden), en `Nnf`/`Npg`
#: respectievelijk `Pnf` voor diezelfde fracties uitgedrukt in stikstof of fosfor.
#:
#: Bewust een toelatende lijst en geen uitsluitende: een onbekende hoedanigheid levert dan géén
#: toerekening in plaats van een stille vergelijking van twee verschillende grootheden.
#:
#: **Staat hier en niet in `service.py`** (waar hij tot 4 december 2026 stond) omdat hij een
#: eigenschap van de hoedanigheid is en niet van die ene pagina — en omdat `hoedanigheid_leesbaar`
#: hieronder eruit afleidt of iets een fractie is. Twee lijstjes die dat los vastleggen gaan
#: uiteenlopen, en dan zegt de pagina "de hele stof" bij een reeks waaraan zij niet toerekent.
HOEDANIGHEID_VERGELIJKBAAR = {"NVT", "N", "P", ""}

#: Aquo-hoedanigheid → hoe de pagina haar noemt.
#:
#: **Waarom dit bestaat.** De Aquo-omschrijving van `NVT` is letterlijk "Niet van toepassing", en
#: die stond op `/kmg` in een kolom naast de stofnaam — 327 keer op één pagina, want 6791 van de
#: 8666 reeksen in de meetset dragen `NVT`. Voor een lezer leest dat als *"deze stof is niet van
#: toepassing"*, en dat is niet wat het zegt: het veld bedoelt dat er géén fractie is opgegeven,
#: dus dat de meting over de stof als zodanig gaat. Met drie stoffen in de meetset viel die
#: rariteit niet op; met 105 is het de meest voorkomende tekst op de pagina.
#:
#: De brontekst verdwijnt niet — `hoedanigheid_leesbaar()` geeft haar als `bron` terug en de
#: pagina's zetten haar in een `title`. Dit lab herschrijft geen bron, het legt hem uit.
HOEDANIGHEID_LABEL = {
    "NVT": "de hele stof",
    "N": "de hele stof, in stikstof",
    "P": "de hele stof, in fosfor",
    "nf": "opgelost",
    "pg": "particulair gebonden",
    "Nnf": "opgelost, in stikstof",
    "Pnf": "opgelost, in fosfor",
    "Npg": "particulair gebonden, in stikstof",
}


def hoedanigheid_leesbaar(code: str | None, naam_bron: str | None = None) -> dict:
    """De hoedanigheid zoals een lezer haar kan begrijpen, met de brontekst ernaast.

    Drie velden, en het derde is waar het dossier op rust:

    * `label` — hoe de pagina haar noemt. Onbekende code? Dan de brontekst, en als die ook
      ontbreekt de code zelf. Nooit een gok, nooit leeg waar de bron iets zei.
    * `bron` — wat de Aquo-domeintabel letterlijk schrijft, zodat de lezer kan nagaan dat het
      label een vertaling is en geen vervanging.
    * `fractie` — of dit een deelgrootheid is. **Afgeleid uit `HOEDANIGHEID_VERGELIJKBAAR`**, de
      set die ook bepaalt of er toegerekend wordt. Eén waarheid: een reeks die als "de hele stof"
      op de pagina staat is precies een reeks waaraan wordt toegerekend.
    """
    c = (code or "").strip()
    return {
        "code": c or None,
        "label": HOEDANIGHEID_LABEL.get(c) or (naam_bron or "").strip() or c or None,
        "bron": (naam_bron or "").strip() or None,
        "fractie": c not in HOEDANIGHEID_VERGELIJKBAAR,
        "bekend": c in HOEDANIGHEID_LABEL,
    }


# Eenheden zoals de Atlas ze schrijft, naar een code en een dimensie. De dimensie bepaalt wat je
# met de waarde kunt: een concentratie is pas een vracht als er een debiet bij staat.
EENHEDEN = {
    "milligram per liter": ("mg/l", "concentratie"),
    "microgram per liter": ("ug/l", "concentratie"),
    "nanogram per liter": ("ng/l", "concentratie"),
    "gram per liter": ("g/l", "concentratie"),
    "kilogram per jaar": ("kg/jaar", "vracht"),
    "kilogram per dag": ("kg/d", "vracht"),
    "kilogram per week": ("kg/week", "vracht"),
    "kilogram per uur": ("kg/u", "vracht"),
    "gram per dag": ("g/d", "vracht"),
    "ton per jaar": ("ton/jaar", "vracht"),
    "kubieke meter per uur": ("m3/u", "debiet"),
    "kubieke meter per dag": ("m3/d", "debiet"),
    "kubieke meter per jaar": ("m3/jaar", "debiet"),
    # De bron bevat deze schrijffout één keer. Hem stil herstellen zou de fout verbergen; hem
    # koppelen mét een notitie houdt het voorschrift bruikbaar en de fout zichtbaar.
    "kubieke met per etmaal": ("m3/d", "debiet"),
    "graad Celsius": ("oC", "fysisch"),
    "dimensieloos": ("DIMSLS", "fysisch"),
    "megajoule per seconde": ("MJ/s", "fysisch"),
    "megawatt elektrisch": ("MWe", "fysisch"),
}
_EENHEID_NOTITIE = {"kubieke met per etmaal": "schrijffout in de bron; gelezen als kubieke meter per etmaal"}

# `bemonstering` naar een grondslag. Dit is het veld dat bepaalt wélke grenswaarde geldt wanneer
# een stof er meerdere heeft -- zonder dit is optellen of maximaliseren een gok.
GRONDSLAGEN = {
    "verzamelmonster gedurende 24 uur": "etmaalgemiddelde",
    "verzamelmonster gedurende 1 uur": "uurgemiddelde",
    "weekmengmonster": "weekgemiddelde",
    "jaarvracht op basis van weekmengmonster": "jaarvracht",
    "steekmonster": "momentaan",
    "rechtstreekse meting": "momentaan",
    "tijdsproportioneel": "etmaalgemiddelde",
}


def _norm(s: str) -> str:
    return " ".join((s or "").lower().replace("-", " ").split())


def laad_parameters(pad: str) -> dict:
    """De parameterreferentie lezen. Zacht falen: zonder referentie blijft dataficeren mogelijk,
    alleen dan zonder code — en dat moet het model kunnen zeggen."""
    p = Path(pad)
    if not p.exists():
        return {"beschikbaar": False, "op_naam": {},
                "reden": f"geen parameterreferentie op {pad}; bouw hem met scripts/16"}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return {"beschikbaar": False, "op_naam": {},
                "reden": f"de parameterreferentie is onleesbaar ({type(exc).__name__})"}
    return {**d, "beschikbaar": True}


def _veld(waarde, zekerheid: str, herkomst: str = "", **extra) -> dict:
    return {"waarde": waarde, "zekerheid": zekerheid, "herkomst": herkomst, **extra}


def _hoedanigheid(voorschrift: dict) -> dict:
    """De hoedanigheid zoals de bron haar geeft, met de code waar die eenduidig is.

    Drie uitkomsten, en het onderscheid ertussen is de hele reden dat dit veld bestaat:
    de bron geeft een hoedanigheid die naar een Aquo-code te vertalen is (dan `uit de bron`),
    de bron geeft er een die dat niet is (dan óók `uit de bron`, maar zonder code — de tekst
    reist mee zodat niemand haar voor `NVT` aanziet), of de bron geeft er geen (dan pas de
    aanname die dit lab eerder op álle voorschriften toepaste).
    """
    ruw = (voorschrift.get("hoedanigheid") or "").strip()
    if not ruw:
        return _veld(HOEDANIGHEID_AANNAME["code"], HOEDANIGHEID_AANNAME["zekerheid"],
                     HOEDANIGHEID_AANNAME["herkomst"], naam_bron=None)
    code = HOEDANIGHEID_CODES.get(ruw.lower())
    if code:
        return _veld(code, "uit de bron", f"de bron noemt '{ruw}'", naam_bron=ruw)
    return _veld(None, "uit de bron",
                 f"de bron noemt '{ruw}'; daar hoort geen Aquo-hoedanigheid bij, dus is deze "
                 "grenswaarde niet zonder meer met een meting te vergelijken", naam_bron=ruw)


def _geldigheid(voorschrift: dict) -> dict:
    """Van wanneer tot wanneer dit voorschrift geldt.

    `ontbreekt` betekent hier echt ontbreken (11 van de 782 rijen dragen geen enkele datum).
    Staat er een begindatum maar geen einddatum, dan is de periode open: dat is `aangenomen`,
    niet `uit de bron` — de bron zegt niet dat het voorschrift onbeperkt geldt, zij zegt er
    niets over.
    """
    van, tot = voorschrift.get("geldig_van"), voorschrift.get("geldig_tot")
    if van and tot:
        return _veld([van, tot], "uit de bron", f"geldig van {van} tot en met {tot}")
    if van:
        return _veld([van, None], "aangenomen",
                     f"de bron geeft een begindatum ({van}) maar geen einddatum; dat het "
                     "voorschrift nog geldt is hier aangenomen")
    if tot:
        return _veld([None, tot], "uit de bron", f"geldig tot en met {tot}; begindatum ontbreekt")
    return _veld(None, "ontbreekt", "de bron geeft geen begin- en geen einddatum")


def dataficeer(voorschrift: dict, referentie: dict) -> dict:
    """Eén Atlas-voorschrift naar het voorgestelde model, met de zekerheid per veld.

    Het resultaat draagt altijd `volledigheid` en `ontbreekt`: die twee maken een voorschrift
    vergelijkbaar met een ander zónder dat je de velden zelf hoeft na te lopen.
    """
    naam_bron = (voorschrift.get("parameter") or "").strip()
    eenheid_bron = (voorschrift.get("eenheid") or "").strip()
    bem_bron = (voorschrift.get("bemonstering") or "").strip()

    op_naam = (referentie or {}).get("op_naam") or {}
    code = op_naam.get(_norm(naam_bron))
    if code:
        parameter = _veld(code, "afgeleid",
                          "gekoppeld op omschrijving in de parameterreferentie", naam_bron=naam_bron)
    elif not naam_bron:
        parameter = _veld(None, "ontbreekt", "de bron noemt geen parameter", naam_bron=None)
    else:
        parameter = _veld(None, "ontbreekt",
                          "deze naam komt niet voor in de parameterreferentie en is dus niet "
                          "eenduidig aan een Aquo-code te koppelen", naam_bron=naam_bron)

    eh = EENHEDEN.get(eenheid_bron)
    if eh:
        eenheid = _veld(eh[0], "afgeleid", _EENHEID_NOTITIE.get(eenheid_bron, "gekoppeld op de eenhedentabel"),
                        naam_bron=eenheid_bron, dimensie=eh[1])
    else:
        eenheid = _veld(None, "ontbreekt",
                        "deze eenheid staat niet in de eenhedentabel van dit model" if eenheid_bron
                        else "de bron noemt geen eenheid",
                        naam_bron=eenheid_bron or None, dimensie=None)

    grondslag_code = GRONDSLAGEN.get(_norm(bem_bron))
    if grondslag_code:
        grondslag = _veld(grondslag_code, "afgeleid", "afgeleid uit het bemonsteringsvoorschrift",
                          naam_bron=bem_bron)
    elif bem_bron:
        grondslag = _veld(None, "ontbreekt",
                          "het bemonsteringsvoorschrift is niet herkend", naam_bron=bem_bron)
    else:
        grondslag = _veld(None, "ontbreekt", "de bron noemt geen bemonstering", naam_bron=None)

    rd = voorschrift.get("rd")
    lozingspunt = (_veld(list(rd), "uit de bron", "coördinaat van het voorschrift")
                   if rd else _veld(None, "ontbreekt", "de bron geeft geen coördinaat"))

    velden = {
        "parameter": parameter,
        "hoedanigheid": _hoedanigheid(voorschrift),
        "eenheid": eenheid,
        "waarde": (_veld(voorschrift.get("waarde"), "uit de bron", "grenswaarde uit het voorschrift")
                   if voorschrift.get("waarde") is not None
                   else _veld(None, "ontbreekt", "de bron geeft geen waarde")),
        "grondslag": grondslag,
        "lozingspunt": lozingspunt,
        "geldigheid": _geldigheid(voorschrift),
    }

    ontbreekt = sorted(k for k, v in velden.items() if v["zekerheid"] == "ontbreekt")
    aangenomen = sorted(k for k, v in velden.items() if v["zekerheid"] == "aangenomen")
    # Toerekenbaar wil zeggen: er valt een getal mee te doen. Daarvoor zijn stof, eenheid en waarde
    # nodig; grondslag en geldigheid maken het oordeel beter maar zijn er niet voor nodig.
    toerekenbaar = all(velden[k]["waarde"] is not None for k in ("parameter", "eenheid", "waarde"))
    return {
        **velden,
        "toerekenbaar": toerekenbaar,
        "ontbreekt": ontbreekt,
        "aangenomen": aangenomen,
        "volledigheid": "volledig" if not ontbreekt else ("bruikbaar" if toerekenbaar else "onbruikbaar"),
    }


def dataficeer_post(post: dict, referentie: dict) -> dict:
    """Alle voorschriften van één vestiging, plus wat eruit te halen valt."""
    uit = [dataficeer(v, referentie) for v in (post.get("voorschriften") or [])]
    return {
        "naam": post.get("naam"), "kenmerk": post.get("kenmerk"),
        "locatiecode": post.get("locatiecode"), "plaats": post.get("plaats"),
        "voorschriften": uit,
        "telling": tel(uit),
    }


def tel(voorschriften: list[dict]) -> dict:
    """De maat waarmee twee registers te vergelijken zijn."""
    t = {"totaal": len(voorschriften), "volledig": 0, "bruikbaar": 0, "onbruikbaar": 0,
         "zonder_parameter": 0, "zonder_eenheid": 0, "zonder_grondslag": 0, "zonder_geldigheid": 0,
         "aangenomen_hoedanigheid": 0}
    for v in voorschriften:
        t[v["volledigheid"]] = t.get(v["volledigheid"], 0) + 1
        if v["parameter"]["waarde"] is None:
            t["zonder_parameter"] += 1
        if v["eenheid"]["waarde"] is None:
            t["zonder_eenheid"] += 1
        if v["grondslag"]["waarde"] is None:
            t["zonder_grondslag"] += 1
        if v["geldigheid"]["waarde"] is None:
            t["zonder_geldigheid"] += 1
        if v["hoedanigheid"]["zekerheid"] == "aangenomen":
            t["aangenomen_hoedanigheid"] += 1
    return t


def vrachten_op_code(gedataficeerd: dict, debiet_m3_per_uur: float | None) -> dict:
    """De vergunde jaarvracht per Aquo-parametercode, uit de gedataficeerde voorschriften.

    Dit is waar het model zijn winst oplevert: de sleutel is een code en geen Nederlandse naam,
    dus de koppeling met een meting kan niet stilvallen op een andere schrijfwijze.

    Komt een stof met meerdere grenswaarden voor, dan wordt het **maximum** genomen en niet de
    som — optellen zou de vergunde ruimte vermenigvuldigen met het aantal manieren waarop zij
    is opgeschreven.

    **Maar het maximum alleen binnen één soort eis, en dat is op 4 december 2026 gecorrigeerd.**
    Een vergunning stelt vaak meer grenzen voor dezelfde stof, en die vallen in twee soorten:

    * **Alternatieven** — dezelfde dimensie en dezelfde periode, twee waarden. Dat zijn eisen
      voor verschillende bedrijfssituaties of lozingspunten en daarvan is de ruimste bindend;
      hier geldt het maximum, net als voorheen.
    * **Gelijktijdige grenzen** — een andere dimensie of een andere periode. 59,4 µg/l, 45 kg per
      week en 750 kg per jaar moeten álle drie gehaald worden, dus de jaarvracht die deze
      vergunning toestaat is de **strakste** van de drie. Hier geldt het minimum.

    Dat onderscheid ontbrak, en dus gold overal het maximum. Hoe duur dat was bleek pas toen de
    meetset van drie naar 105 stoffen ging en kwik en vanadium bovenaan de toerekening kwamen:

    * Sitech (2019-Z4532) mag **3,3 kg kwik per jaar**; uit 0,7 µg/l bij 5834 m³/u rolde **35,8
      kg**, een factor 10,8.
    * Voor vanadium staat er **750 kg/jaar** naast 45 kg/week (= 2340 per jaar) en 59,4 µg/l
      (= 3036 per jaar). Het model nam 3036: een factor 4,0.

    Een concentratiegrens begrenst een monster en wordt pas een jaarvracht onder de aanname van
    lozen op het maximale debiet, het hele jaar door — en die aanname spreekt de vergunning zelf
    tegen zodra zij een jaarvracht noemt. Hetzelfde geldt een trap lager voor een weekgrens.

    De oude docstring beschreef hier overigens gedrag dat de code niet had ("per grondslag het
    maximum en daarna de strengste grondslag"): het was altijd één plat maximum. Dat is precies
    het soort tekst dat in dit lab al zes keer iets heeft laten wegglippen — code en tekst zeggen
    nu hetzelfde.
    """
    SECONDEN_PER_JAAR = 31_536_000
    # Per code één emmer per soort eis: (dimensie, periode). Binnen een emmer zijn de waarden
    # alternatieven (maximum), tussen de emmers zijn ze gelijktijdige grenzen (minimum).
    kandidaten: dict[str, dict[tuple, list[dict]]] = {}
    for v in gedataficeerd.get("voorschriften") or []:
        if not v["toerekenbaar"]:
            continue
        code = v["parameter"]["waarde"]
        dim = v["eenheid"]["dimensie"]
        waarde = float(v["waarde"]["waarde"])
        eh = v["eenheid"]["waarde"]
        if dim == "vracht":
            naar_jaar = VRACHT_NAAR_JAAR.get(eh)
            vracht = waarde * naar_jaar[0] if naar_jaar else None
            soort = ("vracht", naar_jaar[1]) if naar_jaar else None
        elif dim == "concentratie" and debiet_m3_per_uur:
            # mg/l × m3/u → kg/jaar: 1 mg/l op 1 m3 is 1 g, dus ×1e-3 kg per m3.
            mg_per_l = waarde * (1000.0 if eh == "g/l" else 1.0 if eh == "mg/l"
                                 else 1e-3 if eh == "ug/l" else 1e-6 if eh == "ng/l" else None)
            vracht = (mg_per_l * debiet_m3_per_uur * 8760.0 * 1e-3) if mg_per_l is not None else None
            soort = ("concentratie", "monster")
        else:
            vracht, soort = None, None
        if vracht is None or soort is None:
            continue
        kandidaten.setdefault(code, {}).setdefault(soort, []).append(
            {"kg_jaar": vracht, "grondslag": v["grondslag"]["waarde"], "uit_eenheid": eh,
             "hoedanigheid": v["hoedanigheid"]["waarde"],
             "hoedanigheid_zekerheid": v["hoedanigheid"]["zekerheid"],
             "soort": soort})

    per_code: dict[str, dict] = {}
    for code, emmers in kandidaten.items():
        ruimste = {soort: max(ks, key=lambda k: k["kg_jaar"]) for soort, ks in emmers.items()}
        gekozen = min(ruimste.values(), key=lambda k: k["kg_jaar"])
        per_code[code] = {
            **gekozen,
            "dimensie": gekozen["soort"][0],
            "periode": gekozen["soort"][1],
            # Wat de andere, ruimere eisen zouden hebben opgeleverd. Staat erbij zodat de keuze
            # na te rekenen is in plaats van te geloven.
            "ruimere_eisen": sorted(
                ({"soort": f"{s[0]} per {s[1]}", "kg_jaar": round(k["kg_jaar"], 6),
                  "uit_eenheid": k["uit_eenheid"]}
                 for s, k in ruimste.items() if k is not gekozen),
                key=lambda r: -r["kg_jaar"]),
        }
    return per_code
