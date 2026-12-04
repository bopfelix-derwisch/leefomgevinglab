"""Wat de censurering betekent voor wat dit lab publiceert."""
import json, pickle, statistics
from collections import Counter, defaultdict

uit = pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))
W = "/mnt/nvme/geluidsmeter/data/external/wkp"
ov = json.load(open(f"{W}/kmg_overzicht.json"))

print("=== de drie stoffen van vroeger, en de 13 begrensde ===")
for code in ("Ntot", "Zn", "PFOA", "Cu", "Cr", "Ni", "Pb", "Cd", "Hg", "V", "Mo", "As", "Ptot", "Cl"):
    rs = [r for r in uit if r["code"] == code]
    if not rs: continue
    rg = sum(1 for r in rs if r["mediaan_is_rapportagegrens"])
    vol = sum(1 for r in rs if r["pct_censored"] == 100)
    print(f"  {code:6} {rs[0]['naam'][:20]:22} reeksen {len(rs):4} | mediaan=RG {rg:4} "
          f"({100*rg/len(rs):5.1f}%) | volledig onder RG {vol:4}")

print("\n=== de negen Maas-meetpunten op de kaart: hoeveel van hun stofrijen zijn een RG? ===")
maas = {p["code"] for p in ov["punten"]}
idx = {(r["punt"], r["code"], r["hoed"]): r for r in uit}
tot = rg = 0
rgmet_aandeel = []
for p in ov["punten"]:
    prg = pt = 0
    for s in p["stoffen"]:
        k = (p["code"], s["code"], s.get("hoedanigheid") or "")
        r = idx.get(k)
        if not r: continue
        pt += 1
        if r["mediaan_is_rapportagegrens"]:
            prg += 1
            if s.get("aandeel_pct") is not None:
                rgmet_aandeel.append((p["code"], s["naam"], s["aandeel_pct"]))
    tot += pt; rg += prg
    print(f"  {p['code']:22} {prg:4}/{pt:4} rijen is een rapportagegrens ({100*prg/pt:5.1f}%)")
print(f"  SAMEN {rg}/{tot} = {100*rg/tot:.1f}%")
print(f"\n  stofrijen met een gepubliceerd 'aandeel_pct' waarvan de meting een RG is: "
      f"{len(rgmet_aandeel)}")
hoog = sorted(rgmet_aandeel, key=lambda t: -t[2])[:8]
for p, n, a in hoog:
    print(f"    {a:6.2f}%  {n[:34]:36} {p}")

print("\n=== nauwkeurigheid: de 13 begrensde stoffen op de 9 punten ===")
print(f"  {'stof':22} {'punt':20} {'n':>4} {'mediaan':>10} {'95% CI':>22} {'breedte/med':>12}")
for p in ov["punten"][:3]:
    for s in p["stoffen"]:
        if (s.get("posten") or 0) > 0 and s.get("aandeel_pct") is not None:
            r = idx.get((p["code"], s["code"], s.get("hoedanigheid") or ""))
            if r and r["ci"]:
                lo, hi, dek = r["ci"]
                print(f"  {r['naam'][:20]:22} {p['code'][:18]:20} {r['n']:4} "
                      f"{r['mediaan']:10.4g} [{lo:9.4g}, {hi:9.4g}] "
                      f"{(r['ci_breedte_relatief'] or 0):12.2f}")
