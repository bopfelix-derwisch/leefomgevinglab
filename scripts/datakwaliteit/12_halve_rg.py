"""Spreken de twee reviews elkaar tegen over Stevensweert? Nee -- samen vormen zij de bevinding.

Toezicht vond: vijf 'overschrijdingen' op Stevensweert die 100% non-detect zijn.
Datakwaliteit vond: alle 38 A5-paren krijgen van de toetsing het oordeel 'Voldoet'.

Als RWS in haar eigen toetsresultaten een halve rapportagegrens invult en dit lab de ruwe
`<`-waarde gebruikt, zijn beide waar -- en dan spreekt dit lab de bron tegen over haar eigen
oordeel. Dat is veel scherper dan 'onbeslisbaar'.
"""
import json, pickle
W = "/mnt/nvme/geluidsmeter/data/external/wkp"
normen = json.load(open(f"{W}/krw_normen.json"))["normen"]
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}
rg_per = pickle.load(open("/tmp/dq_fysisch.pkl", "rb"))["rg_per"]

print("=== wat zegt RWS zelf over de vijf Stevensweert-stoffen? ===")
for r in normen.get("NL80_STEVWT", []):
    if r.get("parameter") in ("C1yprmfs", "C2yazfs", "DClvs", "HxClbtDen", "irgrl"):
        k = ("NL80_STEVWT", r["parameter"], (r.get("hoedanigheid") or "").strip())
        reeks = reeksen.get(k)
        rg = rg_per.get(k)
        onze = reeks["mediaan"] if reeks else None
        print(f"  {r['parameter']:10} {r['grondslag']:16} norm {r['norm']:9.5g} | "
              f"RWS getoetst {r.get('getoetst'):9.5g} -> {r.get('klasse')!r:12} | "
              f"onze reeks: RG {rg} mediaan {onze}  ({reeks['pct_censored']:.0f}% cens)")
        if rg and r.get("getoetst"):
            print(f"             verhouding RWS-getoetst / onze RG = {r['getoetst']/rg:.3f}")

print("\n=== is RWS' `getoetst` systematisch een halve rapportagegrens? ===")
uit = {"jaargemiddelde": [], "maximum": []}
for mp, rijen in normen.items():
    for r in rijen:
        k = (mp, r["parameter"], (r.get("hoedanigheid") or "").strip())
        rg, g = rg_per.get(k), r.get("getoetst")
        reeks = reeksen.get(k)
        if not rg or not g or not reeks or reeks["pct_censored"] != 100:
            continue
        if r.get("grondslag") in uit:
            uit[r["grondslag"]].append(g / rg)
import statistics
for grondslag, vs in uit.items():
    if not vs: continue
    rond = {}
    for v in vs:
        rond[round(v, 2)] = rond.get(round(v, 2), 0) + 1
    top = sorted(rond.items(), key=lambda kv: -kv[1])[:4]
    print(f"  {grondslag:16} n={len(vs):5} mediaan {statistics.median(vs):.3f} | "
          f"meest voorkomend: {top}")

print("\n=== gevolg: hoeveel van onze overschrijdingen verdwijnen met een halve RG? ===")
from leefomgevinglab.usecases.kmg import metingen as mm, doelen as dm
from leefomgevinglab.usecases.toezicht import context as ctx
set_ = mm.laad(f"{W}/metingen_2025.json")
getoetst = ctx.toetsing(set_["punten"], dm.laad(f"{W}/krw_doelen_2025.json"),
                        dm.laad_normen(f"{W}/krw_normen.json"))
over = ctx.overschrijdingen(getoetst)
blijft = 0
weg = 0
for o in over:
    k = (o["meetpunt"], o["stof"], o.get("hoedanigheid") or "")
    reeks = reeksen.get(k)
    if not reeks or not o.get("norm") or o.get("gemeten") is None:
        continue
    if reeks["pct_censored"] == 100:
        # met een halve rapportagegrens
        if o["gemeten"] * 0.5 > o["norm"]:
            blijft += 1
        else:
            weg += 1
print(f"  volledig gecensureerde overschrijdingen: {blijft+weg}")
print(f"    blijven staan met 1/2 RG : {blijft}")
print(f"    VERDWIJNEN met 1/2 RG    : {weg}")
