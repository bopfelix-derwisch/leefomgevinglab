"""Eén pass over de ruwe WKP-meetwaarden: per (punt, stof, hoedanigheid) alle waarden bewaren.

Nodig voor de toetsen die de verdichte set niet kan dragen: betrouwbaarheidsintervallen op de
mediaan, censurering onder de rapportagegrens, en de fysische controle opgelost <= totaal.
"""
import csv, json, pickle, sys
from collections import defaultdict

W = "/mnt/nvme/geluidsmeter/data/external/wkp"
CSV = f"{W}/WKP_Meetwaarden_Rijkswaterstaat_2025_20261001171800.csv"
GOED = {"00", "03", "90"}

codes = set(json.load(open(f"{W}/metingen_2025.json"))["stoffenkeuze"]["gevraagd"])
rij = defaultdict(list)          # (punt, code, hoed) -> [(waarde, onder_rg, datum)]
eenheid = {}
naam = {}
telling = {"rijen": 0, "meegeteld": 0, "afgekeurd": 0, "onleesbaar": 0}

def getal(t):
    try: return float((t or "").strip().replace(",", "."))
    except ValueError: return None

with open(CSV, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f, delimiter=";"):
        telling["rijen"] += 1
        c = (r.get("ParameterCode") or "").strip()
        if c not in codes: continue
        if (r.get("KwaliteitsoordeelCode") or "").strip() not in GOED:
            telling["afgekeurd"] += 1; continue
        w = getal(r.get("Numeriekewaarde", ""))
        if w is None:
            telling["onleesbaar"] += 1; continue
        k = ((r.get("MeetobjectCode") or "").strip(), c, (r.get("HoedanigheidCode") or "").strip())
        rij[k].append((w, (r.get("Limietsymbool") or "").strip() == "<",
                       (r.get("Begindatum") or "").strip()))
        eenheid[k] = (r.get("EenheidCode") or "").strip()
        naam[c] = (r.get("ParameterOmschrijving") or c).strip()
        telling["meegeteld"] += 1

print(json.dumps(telling), file=sys.stderr)
print(f"reeksen: {len(rij)}", file=sys.stderr)
pickle.dump({"rij": dict(rij), "eenheid": eenheid, "naam": naam, "telling": telling},
            open("/tmp/dq_ruw.pkl", "wb"))
