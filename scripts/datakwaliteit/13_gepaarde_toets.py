"""Is A3 (opgelost > totaal) een bronsignaal of ruis? De gepaarde tekentoets beslist.

Mijn A3 vergeleek twee MEDIANEN. Als de ware verhouding 1 is, dan is de helft van de
medianenvergelijkingen hoger en de helft lager -- en dan heb ik de bovenste helft van een
symmetrische verdeling als 'fysisch onmogelijk' gepubliceerd. De juiste toets is per monster.
"""
import pickle, statistics, math
from collections import defaultdict

ruw = pickle.load(open("/tmp/dq_ruw.pkl", "rb"))
rij, naam = ruw["rij"], ruw["naam"]

# per (punt, code): de waarden per datum voor nf en NVT
paren = defaultdict(dict)
for (punt, code, hoed), waarden in rij.items():
    if hoed not in ("nf", "NVT"):
        continue
    for w, cens, dt in waarden:
        if dt:
            paren[(punt, code)].setdefault(dt, {})[hoed] = (w, cens)

per_stof = defaultdict(lambda: {"n": 0, "nf_hoger": 0, "gelijk": 0, "ln": []})
for (punt, code), op_datum in paren.items():
    for dt, d in op_datum.items():
        if "nf" not in d or "NVT" not in d:
            continue
        (a, ca), (b, cb) = d["nf"], d["NVT"]
        if ca or cb or b <= 0 or a <= 0:
            continue
        s = per_stof[code]
        s["n"] += 1
        if a > b: s["nf_hoger"] += 1
        elif a == b: s["gelijk"] += 1
        s["ln"].append(math.log(a / b))

print(f"{'stof':20} {'gepaard n':>10} {'nf>NVT':>9} {'%':>7} {'mediaan ratio':>14} "
      f"{'sd(ln)':>8} {'1sd in %':>9}  oordeel")
for code, s in sorted(per_stof.items(), key=lambda kv: -kv[1]["nf_hoger"] / max(1, kv[1]["n"])):
    if s["n"] < 30:
        continue
    pct = 100 * s["nf_hoger"] / s["n"]
    sd = statistics.stdev(s["ln"]) if len(s["ln"]) > 2 else float("nan")
    ratio = math.exp(statistics.median(s["ln"]))
    # Een tekenverhouding rond 50% betekent: ware verhouding is 1, het teken is een muntworp.
    oordeel = ("teken is een muntworp -> ware ratio = 1, RUIS" if pct > 35 else
               "nf duidelijk lager -> fractie beslissend" if pct < 10 else
               "tussengebied")
    print(f"{naam[code][:18]:20} {s['n']:10} {s['nf_hoger']:9} {pct:7.1f} {ratio:14.3f} "
          f"{sd:8.3f} {100*sd:8.1f}%  {oordeel}")

print("\n=== wat dit betekent voor mijn A3 en A4 ===")
ruis = [c for c, s in per_stof.items() if s["n"] >= 30 and 100*s["nf_hoger"]/s["n"] > 35]
print(f"  stoffen waarvan het teken een muntworp is: {len(ruis)} "
      f"({', '.join(naam[c] for c in ruis)})")
sds = [statistics.stdev(s['ln']) for c, s in per_stof.items()
       if s["n"] >= 30 and 100*s["nf_hoger"]/s["n"] > 35 and len(s['ln'])>2]
if sds:
    print(f"  hun sd(ln nf/NVT): {min(sds):.3f} tot {max(sds):.3f} "
          f"=> 1 sd = {100*min(sds):.1f}% tot {100*max(sds):.1f}% per monsterpaar")
    print(f"  MIJN AANNAME IN HET DOSSIER WAS 20% -- gemeten is het {100*statistics.median(sds):.0f}%")
