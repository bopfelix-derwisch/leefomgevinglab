"""Twee controles die dit lab zélf kan uitvoeren, zonder één vraag aan iemand.

**Toets A -- opgelost <= totaal.** De opgeloste fractie van een metaal is per definitie een
deel van het totaal. Is de mediaan van `nf` hoger dan die van `NVT`, dan is er iets mis met de
labels, de monsters of de bemonsteringsmomenten. Dit is een interne consistentietoets op de
bron die geen enkele externe referentie nodig heeft -- en hij levert dus een signaal op met een
herleidbare grondslag.

**Toets B -- kan de monitoring de norm aantoonbaar maken?** Ligt de rapportagegrens van het
laboratorium bóven de norm, dan kan geen enkele meting ooit aantonen dat de norm gehaald wordt.
Dat is geen meetfout maar een ontwerpfout in het meetnet, en hij is te berekenen uit de
gecensureerde waarden tegen de KRW-norm.
"""
import json, pickle, statistics
from collections import defaultdict

uit = pickle.load(open("/tmp/dq_reeksen.pkl", "rb"))
W = "/mnt/nvme/geluidsmeter/data/external/wkp"
normen = json.load(open(f"{W}/krw_normen.json"))["normen"]

idx = {(r["punt"], r["code"], r["hoed"]): r for r in uit}

print("=== TOETS A: is de opgeloste fractie ooit hoger dan het totaal? ===")
paren, fout = 0, []
for (punt, code, hoed), r in idx.items():
    if hoed != "nf":
        continue
    tot = idx.get((punt, code, "NVT"))
    if not tot:
        continue
    paren += 1
    if r["mediaan"] > tot["mediaan"]:
        fout.append({"punt": punt, "naam": r["naam"], "nf": r["mediaan"],
                     "nvt": tot["mediaan"], "factor": r["mediaan"] / tot["mediaan"]
                     if tot["mediaan"] else float("inf"),
                     "nf_rg": r["mediaan_is_rapportagegrens"],
                     "nvt_rg": tot["mediaan_is_rapportagegrens"],
                     "n_nf": r["n"], "n_nvt": tot["n"]})
print(f"  vergelijkbare paren (nf naast NVT op hetzelfde punt): {paren}")
print(f"  waarvan opgelost > totaal                            : {len(fout)} "
      f"({100*len(fout)/paren:.1f}%)")
echt = [f for f in fout if not f["nf_rg"] and not f["nvt_rg"]]
print(f"  waarvan géén van de twee een rapportagegrens is       : {len(echt)}")
print(f"\n  de scherpste gevallen (beide boven de rapportagegrens):")
for f in sorted(echt, key=lambda x: -x["factor"])[:12]:
    print(f"    {f['naam'][:18]:20} {f['punt'][:20]:22} opgelost {f['nf']:9.4g} > "
          f"totaal {f['nvt']:9.4g}  factor {f['factor']:5.2f}  (n={f['n_nf']}/{f['n_nvt']})")

print("\n=== TOETS B: ligt de rapportagegrens boven de norm? ===")
# De rapportagegrens per reeks: de hoogste gecensureerde waarde die we zien.
rg_per = {}
ruw = pickle.load(open("/tmp/dq_ruw.pkl", "rb"))["rij"]
for k, waarden in ruw.items():
    c = [w for w, cen, _d in waarden if cen]
    if c:
        rg_per[k] = max(c)

gevallen = []
for meetpunt, rijen in normen.items():
    for nr in rijen:
        if nr.get("grondslag") != "jaargemiddelde":
            continue
        k = (meetpunt, nr["parameter"], (nr.get("hoedanigheid") or "").strip())
        rg = rg_per.get(k)
        r = idx.get(k)
        if rg is None or r is None or not nr.get("norm"):
            continue
        gevallen.append({"punt": meetpunt, "naam": r["naam"], "rg": rg, "norm": nr["norm"],
                         "verhouding": rg / nr["norm"], "n": r["n"],
                         "pct_cens": r["pct_censored"],
                         "eenheid": nr.get("eenheid")})
boven = [g for g in gevallen if g["verhouding"] > 1]
print(f"  (stof, meetpunt)-paren met én een rapportagegrens én een jaargemiddelde-norm: "
      f"{len(gevallen)}")
print(f"  waarvan de rapportagegrens BOVEN de norm ligt: {len(boven)} "
      f"({100*len(boven)/len(gevallen) if gevallen else 0:.1f}%)")
print(f"\n  {'stof':26} {'punt':20} {'RG':>10} {'norm':>10} {'RG/norm':>8} {'%cens':>6}")
for g in sorted(boven, key=lambda x: -x["verhouding"])[:15]:
    print(f"  {g['naam'][:24]:26} {g['punt'][:18]:20} {g['rg']:10.4g} {g['norm']:10.4g} "
          f"{g['verhouding']:8.1f} {g['pct_cens']:6.0f}")
pickle.dump({"nf_boven_nvt": fout, "rg_boven_norm": boven, "rg_per": rg_per},
            open("/tmp/dq_fysisch.pkl", "wb"))
