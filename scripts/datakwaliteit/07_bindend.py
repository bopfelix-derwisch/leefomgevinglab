"""Toets G: begrenst de vergunning werkelijk iets?

Per stof en meetpunt: de som van de vergunde vrachten bovenstrooms tegen de vracht die er
werkelijk door de rivier gaat (mediaanconcentratie x jaarafvoer). Twee uitkomsten die beide
een signaal zijn:

  * vergund >> gemeten -- het plafond ligt zó hoog boven de werkelijke belasting dat het niets
    begrenst. Niet verwijtbaar (een vergunning is een bovengrens voor álle bedrijfssituaties),
    maar het zegt wél dat "er is een vergunning" geen informatie is over de waterkwaliteit.
  * vergund in de orde van gemeten -- dan is het plafond betekenisvol, en dan doet de
    datakwaliteit van dat ene getal er ineens toe.

Plus de nauwkeurigheid erbij: het 95%-interval op de gemeten mediaan, doorgerekend naar de
vracht. Zonder dat interval is "21,2 procent" een getal met een valse precisie.
"""
import json, pickle, statistics
W = "/mnt/nvme/geluidsmeter/data/external/wkp"
ov = json.load(open(f"{W}/kmg_overzicht.json"))
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}
DEB = {"NL91BOM":230.,"NL91GM":240.,"NL91ZM":250.,"NL91BM":260.,
       "NL94_5":270.,"NL94_6":280.,"NL94_1":300.,"NL94_11":310.}
SEC = 31_536_000
PER_KG = {"mg/l": 1e3, "ug/l": 1e6}

print(f"{'punt':20} {'stof':16} {'hoed':5} {'vergund kg/jr':>14} {'gemeten kg/jr':>14} "
      f"{'vergund/gemeten':>16} {'aandeel%':>9} {'aandeel 95%-band':>20}")
rijen = []
for p in ov["punten"]:
    q = DEB.get(p.get("waterlichaam"), 250.0)
    for s in p["stoffen"]:
        if not s.get("posten") or s.get("aandeel_pct") is None:
            continue
        deler = PER_KG.get((s.get("eenheid") or "").strip())
        if not deler or not s.get("gemeten"):
            continue
        gem_kg = s["gemeten"] * q * SEC / deler
        ver_kg = (s.get("vergund") or 0) * q * SEC / deler
        r = reeksen.get((p["code"], s["code"], s.get("hoedanigheid") or ""))
        band = ""
        if r and r["ci"]:
            lo, hi, _ = r["ci"]
            # Het aandeel is vergund/gemeten; een hógere gemeten waarde geeft een lager aandeel.
            a_hi = 100 * s["vergund"] / lo if lo else None
            a_lo = 100 * s["vergund"] / hi if hi else None
            if a_lo is not None and a_hi is not None:
                band = f"[{min(a_lo,100):5.1f} – {min(a_hi,100):5.1f}]"
        rijen.append({"punt": p["code"], "naam": s["naam"], "hoed": s.get("hoedanigheid"),
                      "vergund_kg": ver_kg, "gemeten_kg": gem_kg,
                      "verhouding": ver_kg/gem_kg if gem_kg else None,
                      "aandeel": s["aandeel_pct"], "band": band, "n": (r or {}).get("n")})
for x in sorted(rijen, key=lambda r: -(r["verhouding"] or 0))[:14]:
    print(f"{x['punt'][:18]:20} {x['naam'][:14]:16} {str(x['hoed'] or ''):5} "
          f"{x['vergund_kg']:14.0f} {x['gemeten_kg']:14.0f} "
          f"{(x['verhouding'] or 0):16.2f} {x['aandeel']:9.2f} {x['band']:>20}")

v = [r["verhouding"] for r in rijen if r["verhouding"]]
print(f"\n  paren met een vergunde vracht bovenstrooms: {len(rijen)}")
print(f"  vergund/gemeten: mediaan {statistics.median(v):.3f}, "
      f"p90 {sorted(v)[int(.9*len(v))]:.3f}, max {max(v):.2f}")
print(f"  paren waar de vergunde ruimte de gemeten vracht overstijgt: "
      f"{sum(1 for x in v if x > 1)} van {len(v)}")
breed = [r for r in rijen if r["band"] and r["n"] and r["n"] <= 13]
print(f"\n  paren waarvan de mediaan op <=13 metingen rust: {len(breed)} van {len(rijen)}")
print("  de gepubliceerde aandelen met hun 95%-band (de tien hoogste):")
for x in sorted(rijen, key=lambda r: -r["aandeel"])[:10]:
    print(f"    {x['aandeel']:6.2f}%  band {x['band']:>18}  n={x['n']:>3}  "
          f"{x['naam'][:18]:20} {x['punt']}")
