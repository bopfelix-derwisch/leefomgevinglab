"""Twee toetsen die de verdichte set niet kan dragen.

1. **Censurering.** `Limietsymbool = '<'` betekent: de stof is niet aangetroffen boven de
   rapportagegrens, en de waarde ín het veld is die grens -- geen meting. Is meer dan de helft
   van een reeks gecensureerd, dan IS de mediaan de rapportagegrens en geen concentratie.
2. **Betrouwbaarheidsinterval op de mediaan**, exact en verdelingsvrij via ordestatistieken:
   P(X_(k) <= mediaan <= X_(n+1-k)) met de binomiale verdeling. Dit is de nauwkeurigheid
   waarmee dit lab een getal op een pagina zet, en zij staat nergens.
"""
import math, pickle, statistics
from collections import Counter

d = pickle.load(open("/tmp/dq_ruw.pkl", "rb"))
rij, eenheid, naam = d["rij"], d["eenheid"], d["naam"]

def ci_mediaan(ws, dekking=0.95):
    """Exacte verdelingsvrije CI op de mediaan via ordestatistieken.

    Zoek de grootste k waarvoor P(k <= aantal onder de mediaan <= n-k) >= dekking, met
    aantal ~ Binomiaal(n, 0.5). Levert (ondergrens, bovengrens, werkelijke dekking).
    """
    n = len(ws)
    if n < 6:
        return None
    s = sorted(ws)
    beste = None
    for k in range(1, n // 2 + 1):
        # P(X_(k) <= med <= X_(n+1-k)) = 1 - 2*P(Bin(n,.5) < k)
        staart = sum(math.comb(n, i) for i in range(k)) / 2 ** n
        dek = 1 - 2 * staart
        if dek >= dekking:
            beste = (s[k - 1], s[n - k], dek)
        else:
            break
    return beste

uit = []
for k, waarden in rij.items():
    punt, code, hoed = k
    ws = [w for w, _c, _dt in waarden]
    cens = [w for w, c, _dt in waarden if c]
    n, nc = len(ws), len(cens)
    med = statistics.median(ws)
    # Is de mediaan zélf een gecensureerde waarde? Dat is de harde vraag: dan is het getal op de
    # pagina de rapportagegrens van het laboratorium en niet een concentratie in de rivier.
    gesorteerd = sorted(waarden, key=lambda t: t[0])
    midden = [gesorteerd[n // 2]] if n % 2 else [gesorteerd[n // 2 - 1], gesorteerd[n // 2]]
    med_censored = all(m[1] for m in midden)
    ci = ci_mediaan(ws)
    uit.append({"punt": punt, "code": code, "hoed": hoed, "eenheid": eenheid[k],
                "naam": naam[code], "n": n, "n_censored": nc,
                "pct_censored": 100 * nc / n, "mediaan": med,
                "mediaan_is_rapportagegrens": med_censored,
                "ci": ci,
                "ci_breedte_relatief": (None if not ci or med == 0
                                        else (ci[1] - ci[0]) / med)})

pickle.dump(uit, open("/tmp/dq_reeksen.pkl", "wb"))

print(f"reeksen: {len(uit)}")
print(f"\n=== 1. CENSURERING ===")
vol = [r for r in uit if r["pct_censored"] == 100]
meer = [r for r in uit if r["pct_censored"] > 50]
med_rg = [r for r in uit if r["mediaan_is_rapportagegrens"]]
print(f"  volledig onder de rapportagegrens : {len(vol):5}  ({100*len(vol)/len(uit):.1f}%)")
print(f"  meer dan de helft gecensureerd    : {len(meer):5}  ({100*len(meer)/len(uit):.1f}%)")
print(f"  de MEDIAAN is de rapportagegrens  : {len(med_rg):5}  ({100*len(med_rg)/len(uit):.1f}%)")
print(f"  volledig boven de grens (0% cens) : {sum(1 for r in uit if r['pct_censored']==0):5}")
print("\n  per stof, aandeel reeksen waarvan de mediaan de rapportagegrens is (top 12):")
per = Counter(); tot = Counter()
for r in uit:
    tot[r["naam"]] += 1
    if r["mediaan_is_rapportagegrens"]: per[r["naam"]] += 1
rang = sorted(tot, key=lambda s: -(per[s]/tot[s]))
for s in rang[:12]:
    print(f"    {s[:42]:44} {per[s]:3}/{tot[s]:3}  {100*per[s]/tot[s]:5.1f}%")

print(f"\n=== 2. BETROUWBAARHEIDSINTERVAL OP DE MEDIAAN ===")
metci = [r for r in uit if r["ci"]]
print(f"  reeksen met n>=6 (CI berekenbaar) : {len(metci)} van {len(uit)}")
print(f"  reeksen met n<6                   : {len(uit)-len(metci)}")
nn = Counter(r["n"] for r in uit)
print("  verdeling van n (aantal metingen per reeks), top 10:",
      ", ".join(f"n={k}:{v}" for k, v in nn.most_common(10)))
br = sorted(r["ci_breedte_relatief"] for r in metci if r["ci_breedte_relatief"] is not None)
if br:
    print(f"  relatieve CI-breedte (CI-breedte / mediaan): "
          f"mediaan {statistics.median(br):.2f}, p25 {br[len(br)//4]:.2f}, p75 {br[3*len(br)//4]:.2f}")
    print(f"  reeksen met een CI breder dan de mediaan zelf: "
          f"{sum(1 for x in br if x > 1.0)} ({100*sum(1 for x in br if x > 1.0)/len(br):.1f}%)")
