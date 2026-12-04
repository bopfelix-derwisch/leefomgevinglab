"""De claim van de toezicht-review zelf narekenen: rusten overschrijdingen op rapportagegrenzen?"""
import json, pickle
from leefomgevinglab.usecases.kmg import metingen as mm, doelen as dm, toerekening
from leefomgevinglab.usecases.toezicht import context as ctx

W = "/mnt/nvme/geluidsmeter/data/external/wkp"
set_ = mm.laad(f"{W}/metingen_2025.json")
punten = set_["punten"]
doelen = dm.laad(f"{W}/krw_doelen_2025.json")
normen = dm.laad_normen(f"{W}/krw_normen.json")

getoetst = ctx.toetsing(punten, doelen, normen)
over = ctx.overschrijdingen(getoetst)
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}

def cens(o):
    return reeksen.get((o["meetpunt"], o["stof"], (o.get("hoedanigheid") or "")))

print(f"overschrijdingen landelijk: {len(over)}")
met = [o for o in over if cens(o)]
rg_med = [o for o in met if cens(o)["mediaan_is_rapportagegrens"]]
vol = [o for o in met if cens(o)["pct_censored"] == 100]
deels = [o for o in met if 0 < cens(o)["pct_censored"] < 100]
schoon = [o for o in met if cens(o)["pct_censored"] == 0]
print(f"  reeks terug te vinden              : {len(met)}")
print(f"  mediaan is een rapportagegrens     : {len(rg_med)}  ({100*len(rg_med)/len(met):.0f}%)")
print(f"  VOLLEDIG gecensureerd (nooit aangetroffen): {len(vol)}  ({100*len(vol)/len(met):.0f}%)")
print(f"  gedeeltelijk gecensureerd          : {len(deels)}")
print(f"  geheel ongecensureerd              : {len(schoon)}")

geplaatst = {c for c, _ in toerekening.STROOMVOLGORDE}
maas = [o for o in met if o["waterlichaam"] in geplaatst]
print(f"\nop de tien plaatsbare Maas-waterlichamen: {len(maas)} overschrijdingen")
mvol = [o for o in maas if cens(o)["pct_censored"] == 100]
mschoon = [o for o in maas if cens(o)["pct_censored"] == 0]
print(f"  volledig gecensureerd : {len(mvol)}")
print(f"  ongecensureerd        : {len(mschoon)}")
# marge kleiner dan de eigen CI-breedte?
krap = []
for o in maas:
    r = cens(o)
    if not r or not r["ci"] or not o.get("norm") or o.get("gemeten") is None:
        continue
    marge = o["gemeten"] - o["norm"]
    ci_breedte = r["ci"][1] - r["ci"][0]
    if 0 < marge < ci_breedte:
        krap.append((o["stof_naam"], o["meetpunt"], marge, ci_breedte))
print(f"  marge kleiner dan de CI-breedte: {len(krap)}")
houdt_stand = [o for o in maas if cens(o)["pct_censored"] == 0
               and not any(o["stof_naam"] == k[0] and o["meetpunt"] == k[1] for k in krap)]
print(f"  ONGECENSUREERD EN RUIM BUITEN DE CI: {len(houdt_stand)}")
for o in houdt_stand:
    print(f"    {o['stof_naam'][:22]:24} {o['meetpunt'][:20]:22} "
          f"gemeten {o['gemeten']:.4g} tegen norm {o['norm']:.4g}")

print("\n=== Stevensweert, waar de rapportagegrens boven de norm ligt ===")
st = [o for o in met if o["meetpunt"] == "NL80_STEVWT"]
for o in st:
    r = cens(o)
    print(f"  {o['stof_naam'][:26]:28} {r['pct_censored']:5.0f}% gecensureerd  "
          f"gemeten {o['gemeten']:.5g} norm {o['norm']:.5g}  "
          f"{'<-- NOOIT AANGETROFFEN' if r['pct_censored']==100 else ''}")
