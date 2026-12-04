"""Claim 2: discrimineert `norm_overschreden_bovenstrooms` iets?"""
import pickle
from leefomgevinglab.usecases.kmg import metingen as mm, doelen as dm, toerekening
from leefomgevinglab.usecases.toezicht import context as ctx, signalen as sig

W = "/mnt/nvme/geluidsmeter/data/external/wkp"
set_ = mm.laad(f"{W}/metingen_2025.json")
getoetst = ctx.toetsing(set_["punten"], dm.laad(f"{W}/krw_doelen_2025.json"),
                        dm.laad_normen(f"{W}/krw_normen.json"))
over = ctx.overschrijdingen(getoetst)
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}

regel = next(r for r in sig.REGELS if "norm_overschreden" in r.id)
print(f"regel {regel.id!r}, drempel {sig.DREMPELS.get(regel.id)}\n")
print(f"{'waterlichaam':20} {'omvang':>7} {'zwaarte':>9} | {'ongecensureerd':>15}")
vest = {"naam": "Toetsvestiging", "voorschriften": []}
for code, naam in toerekening.STROOMVOLGORDE:
    s = regel.functie(vest, {"waterlichaam": code, "overschrijdingen": over})
    if not s:
        print(f"{code:20} {'-':>7} {'-':>9}")
        continue
    s = s[0] if isinstance(s, list) else s
    omvang = s.get("omvang")
    zw = sig.zwaarte(regel.id, omvang) if hasattr(sig, "zwaarte") else "?"
    rel = [o for o in over if toerekening.is_bovenstrooms(o["waterlichaam"] or "", code)]
    schoon = [o for o in rel
              if (reeksen.get((o["meetpunt"], o["stof"], o.get("hoedanigheid") or "")) or {})
              .get("pct_censored") == 0]
    print(f"{code:20} {omvang:7} {str(zw):>9} | {len(schoon):15}")
