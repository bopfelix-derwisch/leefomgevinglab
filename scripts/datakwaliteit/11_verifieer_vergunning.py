"""De vergunning-review narekenen: is de factor 599 een eigenschap van de bron of van ons?

De toets die de reviewer voorstelt is elegant en controleerbaar: deel per stof de expliciete
jaarvracht door de concentratie-eis. Dat levert het debiet dat de vergunningverlener impliciet
heeft gebruikt. Komen meerdere stoffen binnen één vergunning op hetzelfde debiet uit, dan is de
vergunning intern consistent en zit de fout bij ons.
"""
from datetime import date
from collections import defaultdict
from leefomgevinglab.usecases.kmg import service, lozingsmodel
from leefomgevinglab.usecases.gebruiksruimte import atlas_register as ar
from leefomgevinglab.usecases import voorschrift_geldigheid as geld

posten = service._atlas_standaard(176500.0, 425000.0, 250000)
peil = date.today()

# mg/l -> g/l ; kg/jaar -> g/jaar ; impliciet debiet in m3/jaar = (kg/jr * 1e3) / (mg/l * 1e-3) / 1e3
NAAR_MG_L = {"milligram per liter": 1.0, "microgram per liter": 1e-3,
             "gram per liter": 1000.0, "nanogram per liter": 1e-6}
NAAR_KG_JR = {"kilogram per jaar": 1.0, "ton per jaar": 1000.0,
              "kilogram per dag": 365.0, "kilogram per week": 52.0}

print("=== impliciet debiet per vergunning: jaarvracht / concentratie-eis ===")
print("(een consistente vergunning geeft voor meerdere stoffen hetzelfde debiet)\n")
for p in posten:
    dedupe = ar._dedupe(p.get("voorschriften") or [])
    geldig, _ = geld.splits(dedupe, peil)
    conc, vracht = defaultdict(list), defaultdict(list)
    for v in geldig:
        par = (v.get("parameter") or "").strip().lower()
        eh = (v.get("eenheid") or "").strip().lower()
        w = v.get("waarde")
        if w is None or par == "debiet":
            continue
        if eh in NAAR_MG_L:
            conc[par].append(float(w) * NAAR_MG_L[eh])
        elif eh in NAAR_KG_JR:
            vracht[par].append(float(w) * NAAR_KG_JR[eh])
    gedeeld = sorted(set(conc) & set(vracht))
    if len(gedeeld) < 2:
        continue
    impl = {}
    for par in gedeeld:
        # strakste van elk, want dat is het paar dat de verlener bedoeld zal hebben
        mg_l, kg_jr = min(conc[par]), min(vracht[par])
        if mg_l > 0:
            impl[par] = kg_jr * 1e6 / mg_l / 1000.0   # m3 per jaar
    if not impl:
        continue
    waarden = sorted(impl.values())
    spreiding = waarden[-1] / waarden[0] if waarden[0] else float("inf")
    deb_u = ar._debiet_m3_per_uur(geldig)
    deb_jr = deb_u * 8760 if deb_u else None
    print(f"{(p.get('naam') or '')[:34]:36} {p.get('kenmerk')}")
    for par, m3 in sorted(impl.items(), key=lambda kv: kv[1]):
        print(f"    {par[:26]:28} impliciet {m3:14,.0f} m3/jaar")
    print(f"    spreiding over de stoffen: {spreiding:.2f}x "
          f"{'<= INTERN CONSISTENT' if spreiding < 1.5 else '<= loopt uiteen'}")
    if deb_jr:
        print(f"    ons debietvoorschrift     : {deb_jr:14,.0f} m3/jaar "
              f"({deb_u:,.1f} m3/u)  => factor {deb_jr/waarden[0]:,.1f} te hoog")
    print()
