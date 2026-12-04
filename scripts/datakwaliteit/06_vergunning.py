"""Datakwaliteit van het vergunningregister, gemeten op het echte register.

Vier toetsen:
  C. **Interne consistentie** -- noemt een vergunning zowel een concentratie als een vracht,
     welke benuttingsgraad impliceert dat dan? Een factor 30 verschil betekent dat één van de
     twee een andere grondslag heeft (piekdebiet tegen jaargemiddelde) en dat staat nergens.
  E. **Veldvulling** over alle 33 kolommen -- wat draagt de bron werkelijk?
  F. **Sleutels** -- is een vergunning eenduidig te identificeren?
  G. **Is de vergunning een bindende grens?** -- de vergunde vracht tegen de gemeten vracht in
     de rivier. Een plafond dat honderd keer boven de werkelijke belasting ligt, begrenst niets.
"""
import json, statistics
from collections import Counter, defaultdict
from datetime import date

from leefomgevinglab.usecases.kmg import service, lozingsmodel
from leefomgevinglab.usecases.gebruiksruimte import atlas_register as ar
from leefomgevinglab.usecases import voorschrift_geldigheid as geld

W = "/mnt/nvme/geluidsmeter/data/external/wkp"
posten = service._atlas_standaard(176500.0, 425000.0, 250000)
ref = lozingsmodel.laad_parameters(f"{W}/aquo_parameters.json")
peil = date.today()
alle_vs = [v for p in posten for v in (p.get("voorschriften") or [])]

print(f"=== E. VELDVULLING over {len(alle_vs)} ruwe voorschriften ===")
velden = Counter()
for v in alle_vs:
    for k, w in v.items():
        if w not in (None, "", [], {}):
            velden[k] += 1
for k, n in velden.most_common():
    print(f"  {k:26} {n:5} / {len(alle_vs)}  {100*n/len(alle_vs):5.1f}%")

print(f"\n=== F. SLEUTELS over {len(posten)} posten ===")
print(f"  distincte locatiecode            : {len({p.get('locatiecode') for p in posten})}")
print(f"  distincte kenmerk                : {len({p.get('kenmerk') for p in posten})}")
print(f"  distincte (locatiecode, kenmerk) : {len({(p.get('locatiecode'), p.get('kenmerk')) for p in posten})}")
print(f"  posten zonder kenmerk            : {sum(1 for p in posten if not p.get('kenmerk'))}")
print(f"  posten zonder vestigingsnummer   : {sum(1 for p in posten if not p.get('vestigingsnummer_kvk'))}")
lc = Counter(p.get("locatiecode") for p in posten)
print(f"  locatiecodes die >1 post dekken   : {[(k, n) for k, n in lc.items() if n > 1]}")

print(f"\n=== C. INTERNE CONSISTENTIE: concentratie x debiet tegen een expliciete vracht ===")
gevallen = []
for p in posten:
    dedupe = ar._dedupe(p.get("voorschriften") or [])
    geldig, _ = geld.splits(dedupe, peil)
    g = lozingsmodel.dataficeer_post({**p, "voorschriften": geldig}, ref)
    deb = ar._debiet_m3_per_uur(geldig)
    per = defaultdict(lambda: defaultdict(list))
    for v in g["voorschriften"]:
        if not v["toerekenbaar"]:
            continue
        dim, eh, w = v["eenheid"]["dimensie"], v["eenheid"]["waarde"], float(v["waarde"]["waarde"])
        code = v["parameter"]["waarde"]
        if dim == "vracht":
            f = lozingsmodel.VRACHT_NAAR_JAAR.get(eh)
            if f: per[code][("vracht", f[1])].append(w * f[0])
        elif dim == "concentratie" and deb:
            mg = {"g/l":1000.,"mg/l":1.,"ug/l":1e-3,"ng/l":1e-6}.get(eh)
            if mg: per[code][("concentratie","monster")].append(mg*w*deb*8760.0*1e-3)
    for code, emmers in per.items():
        if len(emmers) < 2:
            continue
        ruimste = {s: max(v) for s, v in emmers.items()}
        lo, hi = min(ruimste.values()), max(ruimste.values())
        gevallen.append({"naam": p.get("naam"), "kenmerk": p.get("kenmerk"), "code": code,
                         "strakste": lo, "ruimste": hi, "factor": hi/lo if lo else None,
                         "soorten": {f"{a} per {b}": round(v,1) for (a,b),v in ruimste.items()}})
print(f"  (vergunning, stof)-paren met meer dan één soort eis: {len(gevallen)}")
f = sorted((g["factor"] for g in gevallen if g["factor"]), reverse=True)
if f:
    print(f"  factor tussen de ruimste en de strakste eis: mediaan {statistics.median(f):.1f}x, "
          f"max {max(f):.0f}x; {sum(1 for x in f if x > 10)} paren boven 10x")
for g in sorted(gevallen, key=lambda x: -(x["factor"] or 0))[:10]:
    print(f"    {(g['naam'] or '')[:26]:28} {g['code']:8} {g['factor']:7.1f}x  {g['soorten']}")
json.dump(gevallen, open("/tmp/dq_vergunning_consistentie.json","w"), ensure_ascii=False)
