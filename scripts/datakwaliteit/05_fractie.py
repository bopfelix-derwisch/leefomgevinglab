"""Voor welke stoffen draagt het onderscheid opgelost/totaal werkelijk informatie?

Dit lab weigert toe te rekenen zodra de meting een fractie is en de vergunning de totale vracht
begrenst. Die regel is juist -- maar hoe gróót is het verschil eigenlijk? Als `nf` en `NVT`
empirisch samenvallen binnen de analytische onzekerheid, dan is de weigering voor die stof
over-voorzichtig; valt zij uiteen (zink: factor 2,6), dan is zij beslissend.

Per stof over alle meetpunten: de verhouding opgelost/totaal, met spreiding. Alleen paren waarin
géén van de twee een rapportagegrens is -- een verhouding tussen twee detectiegrenzen zegt niets.
"""
import pickle, statistics
from collections import defaultdict

uit = pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))
idx = {(r["punt"], r["code"], r["hoed"]): r for r in uit}

per = defaultdict(list)
for (punt, code, hoed), r in idx.items():
    if hoed != "nf":
        continue
    tot = idx.get((punt, code, "NVT"))
    if not tot or r["mediaan_is_rapportagegrens"] or tot["mediaan_is_rapportagegrens"]:
        continue
    if tot["mediaan"] <= 0 or r["n"] < 6 or tot["n"] < 6:
        continue
    per[(code, r["naam"])].append(r["mediaan"] / tot["mediaan"])

print(f"{'stof':22} {'punten':>7} {'mediaan nf/NVT':>15} {'p10':>7} {'p90':>7}  oordeel")
rijen = []
for (code, naam), vs in sorted(per.items(), key=lambda kv: statistics.median(kv[1])):
    if len(vs) < 5:
        continue
    s = sorted(vs)
    med = statistics.median(s)
    p10, p90 = s[max(0, int(0.1 * len(s)) - 0)], s[min(len(s) - 1, int(0.9 * len(s)))]
    # Analytische onzekerheid op een ICP-MS-metaalbepaling is in de orde van 10-15 procent; twee
    # onafhankelijke bepalingen samen dus ruwweg 20 procent. Een verhouding tussen 0,8 en 1,2
    # is daarmee niet van 1 te onderscheiden -- dan meet de bron geen fractieverschil.
    oordeel = ("fractie beslissend" if med < 0.8 else
               "niet te onderscheiden van 1 -- geen fractieverschil meetbaar")
    rijen.append((code, naam, len(s), med, p10, p90, oordeel))
    print(f"{naam[:20]:22} {len(s):7} {med:15.3f} {p10:7.2f} {p90:7.2f}  {oordeel}")

print("\n=== wat dat betekent voor de weigering om toe te rekenen ===")
besl = [r for r in rijen if r[3] < 0.8]
geen = [r for r in rijen if r[3] >= 0.8]
print(f"  stoffen waarvoor de fractie werkelijk uitmaakt   : {len(besl)}  "
      f"({', '.join(r[1] for r in besl[:12])})")
print(f"  stoffen waarvoor zij niet meetbaar verschilt     : {len(geen)}  "
      f"({', '.join(r[1] for r in geen[:12])})")
