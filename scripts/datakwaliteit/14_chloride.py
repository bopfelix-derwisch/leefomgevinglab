"""Chloride als conservatieve tracer: is er benedenstrooms een derde (zoute) bron?

Chloride bezinkt niet, breekt niet af en wordt niet opgenomen. Loopt het stroomafwaarts op
boven beide zoete eindleden, dan mengt er zout water bij -- en dan is een eendimensionaal
verdunningsmodel met één jaarafvoer daar niet geldig. Dat is precies het argument waarmee dit
lab kustwater uitsluit.
"""
import json, pickle
W = "/mnt/nvme/geluidsmeter/data/external/wkp"
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}
ov = json.load(open(f"{W}/kmg_overzicht.json"))
_wlraw = json.load(open(f"{W}/krw_waterlichamen.json"))
_wllist = _wlraw if isinstance(_wlraw, list) else (_wlraw.get("waterlichamen") or [])
if isinstance(_wllist, dict): _wllist = list(_wllist.values())
wl = {r["code"]: r for r in _wllist}

print(f"{'meetpunt':20} {'waterlichaam':14} {'cat/type':22} {'Cl mg/l':>8} {'max aandeel':>12}")
for p in ov["punten"]:
    r = reeksen.get((p["code"], "Cl", "NVT"))
    w = wl.get(p.get("waterlichaam") or "", {})
    a = [s["aandeel_pct"] for s in p["stoffen"] if s.get("aandeel_pct") is not None]
    print(f"  {p['code'][:18]:20} {str(p.get('waterlichaam'))[:12]:14} "
          f"{(str(w.get('categorie'))[:12]+'/'+str(w.get('watertype'))):22} "
          f"{(r['mediaan'] if r else float('nan')):8.1f} {(max(a) if a else 0):11.2f}%")

print("\n=== zoete eindleden, als referentie ===")
# Maas bij de grens (Eijsden) en Rijn bij Lobith -- beide in de landelijke set
for punt, naam in (("NL80_EIJSDPTN", "Maas bij Eijsden (grens)"),
                   ("NL80_LOBPTN", "Rijn bij Lobith"), ("NL80_LOBI", "Rijn bij Lobith (alt)"),
                   ("NL80_BIMMEN", "Rijn bij Bimmen")):
    r = reeksen.get((punt, "Cl", "NVT"))
    if r:
        print(f"  {naam:30} {r['mediaan']:8.1f} mg/l  (n={r['n']})")

print("\n=== de hoogste tien aandelen: op wat voor water staan ze? ===")
rijen = []
for p in ov["punten"]:
    w = wl.get(p.get("waterlichaam") or "", {})
    for s in p["stoffen"]:
        if s.get("aandeel_pct") is not None and s.get("posten"):
            rijen.append((s["aandeel_pct"], s["naam"], p["code"],
                          w.get("categorie"), w.get("watertype")))
getij = {"R8", "O2b", "K1", "K0"}
for a, naam, punt, cat, wt in sorted(rijen, reverse=True)[:10]:
    merk = "GETIJDE/OVERGANG" if wt in getij else "hoofdstroom"
    print(f"  {a:6.2f}%  {naam[:18]:20} {punt[:20]:22} {str(cat)[:12]:13} {str(wt):5} {merk}")
hoofd = [a for a,_,_,_,wt in rijen if wt not in getij]
tij = [a for a,_,_,_,wt in rijen if wt in getij]
print(f"\n  hoogste aandeel op de HOOFDSTROOM (R7/R16/M7b): {max(hoofd):.2f}%  (n={len(hoofd)})")
print(f"  hoogste aandeel op GETIJDE/OVERGANGSWATER      : {max(tij):.2f}%  (n={len(tij)})")
