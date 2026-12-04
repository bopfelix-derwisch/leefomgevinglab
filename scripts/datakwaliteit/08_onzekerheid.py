"""Onzekerheidsbegroting van het gepubliceerde percentage.

Het aandeel is  vergunde vracht / (gemeten concentratie x jaarafvoer).  Vier factoren dragen
onzekerheid bij, en zij zijn niet van gelijke orde:

  1. de **gemeten mediaan** -- steekproefonzekerheid, exact berekenbaar uit de reeks zelf;
  2. de **jaarafvoer** -- een labconstante, niet gemeten. Het aandeel is omgekeerd proportioneel
     aan de afvoer, dus dit werkt één-op-één door;
  3. de **benuttingsgraad** van de vergunning -- onbekend tussen 0 en 100 procent; het aandeel
     is een bovengrens en de werkelijke bijdrage ligt dáár weer onder;
  4. de **plaatsing in het stroomgebied** -- binair: 18 vergunningen op NL90_1 vallen volledig
     weg omdat dit lab dat waterlichaam niet kan plaatsen.

Deze begroting rekent 1 en 2 door en begrenst 3 en 4 kwalitatief. Wat eruit komt is niet een
preciezer getal maar een eerlijker getal.
"""
import json, pickle, statistics

W = "/mnt/nvme/geluidsmeter/data/external/wkp"
ov = json.load(open(f"{W}/kmg_overzicht.json"))
reeksen = {(r["punt"], r["code"], r["hoed"]): r
           for r in pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))}

# De Maas bij Borgharen: langjarig gemiddelde ~230 m3/s, maar het JAARgemiddelde schommelt
# sterk met de neerslag. Een band van 0,65x tot 1,5x rond de labwaarde is conservatief voor een
# regenrivier zonder stuwmeerberging. Dit is een AANNAME van deze begroting en geen brongegeven;
# zij staat hier zodat de lezer haar kan wegen.
AFVOER_ONDER, AFVOER_BOVEN = 0.65, 1.5

print(f"{'stof':16} {'punt':20} {'gepubl.':>8} {'alleen meting':>18} "
      f"{'+ afvoer':>20} {'factor':>7}")
regels = []
for p in ov["punten"]:
    for s in p["stoffen"]:
        if not s.get("posten") or s.get("aandeel_pct") is None or not s.get("gemeten"):
            continue
        r = reeksen.get((p["code"], s["code"], s.get("hoedanigheid") or ""))
        if not r or not r["ci"]:
            continue
        lo_c, hi_c, _ = r["ci"]
        a = s["aandeel_pct"]
        # aandeel ~ vergund / (concentratie * afvoer)
        a_meting = (100 * s["vergund"] / hi_c, 100 * s["vergund"] / lo_c)
        a_beide = (a_meting[0] / AFVOER_BOVEN, a_meting[1] / AFVOER_ONDER)
        regels.append({"naam": s["naam"], "punt": p["code"], "a": a, "n": r["n"],
                       "meting": a_meting, "beide": a_beide,
                       "factor": a_beide[1] / a_beide[0] if a_beide[0] else None})
for x in sorted(regels, key=lambda r: -r["a"])[:12]:
    print(f"{x['naam'][:14]:16} {x['punt'][:18]:20} {x['a']:7.1f}% "
          f"[{x['meting'][0]:6.1f} – {x['meting'][1]:6.1f}] "
          f"[{x['beide'][0]:7.1f} – {min(x['beide'][1],100):7.1f}] {x['factor']:7.1f}x")

f = [x["factor"] for x in regels if x["factor"]]
print(f"\n  gepubliceerde aandelen: {len(regels)}")
print(f"  breedte van de band (boven/onder), mediaan {statistics.median(f):.1f}x, "
      f"p90 {sorted(f)[int(.9*len(f))]:.1f}x, max {max(f):.1f}x")
top = max(regels, key=lambda r: r["a"])
print(f"\n  DE KERNBEVINDING: gepubliceerd '0 tot {top['a']:.1f}%'")
print(f"    alleen steekproefonzekerheid op de mediaan : {top['meting'][0]:.0f} – {top['meting'][1]:.0f}%")
print(f"    met de afvoeronzekerheid erbij             : {top['beide'][0]:.0f} – {min(top['beide'][1],100):.0f}%")
print(f"    en dat is nog steeds een BOVENGRENS, want de benuttingsgraad van de vergunning")
print(f"    is onbekend; de werkelijke bijdrage ligt onder de hele band.")
print(f"\n  conclusie: één decimaal op dit getal is valse precisie. De ordegrootte "
      f"(enkele tientallen procenten) is wat de data dragen.")
