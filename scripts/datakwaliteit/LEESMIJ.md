# Analyses onder het datakwaliteitsdossier

Deze scripts produceren elk getal in `docs/datakwaliteitsdossier-maas.md`. Zij lezen uitsluitend
bestanden op NVMe (`/mnt/nvme/geluidsmeter/data/external/wkp/`) en het live vergunningregister;
**brondata staat nooit in de repo**.

Draaien, in deze volgorde — `01` schrijft `/tmp/dq_ruw.pkl` waarop de rest leunt:

```bash
cd /mnt/nvme/workspaces/LeefomgevingLab
set -a && . ./.env && set +a
export PYTHONPATH=src GELUIDSMETER_CONFIG_PATH=$PWD/core/config.yaml
for s in scripts/datakwaliteit/[01]*.py; do echo "== $s"; .venv/bin/python "$s"; done
```

`GELUIDSMETER_CONFIG_PATH` is niet optioneel voor `06`, `09`, `11` en `14`: zonder die variabele
leidt `geluidsmeter/config.py` het pad uit `__file__` af en zoekt hij `src/core/config.yaml`.
Een reviewer liep daar op vast.

| script | bevinding in het dossier |
|---|---|
| `01_lees_ruw.py` | leest de ruwe WKP-CSV (142 MB) naar één pickle per reeks |
| `02_censuur_en_ci.py` | A1 (censurering) en A2 (betrouwbaarheidsinterval op de mediaan) |
| `03_impact.py` | A1 toegepast op de negen Maas-punten en de dertien vergunde stoffen |
| `04_fysisch.py` | A3 (opgelost ≤ totaal) en A5 (rapportagegrens tegen de norm) |
| `05_fractie.py` | A4, versie 1 — **de medianenverhouding; achterhaald door `13`** |
| `06_vergunning.py` | B2 (veldvulling), B5 (sleutels), B4 versie 1 — **ingetrokken** |
| `07_bindend.py` | E2 (vergund tegen gemeten) |
| `08_onzekerheid.py` | E2 (onzekerheidsbegroting) |
| `09_verifieer_toezicht.py` | A1 als beslissingsfout: overschrijdingen op gecensureerde reeksen |
| `10_verifieer_zwaarte.py` | `norm_overschreden_bovenstrooms` geeft zwaarte hoog op 10 van 10 |
| `11_verifieer_vergunning.py` | B4 **weerlegd**: het impliciete ontwerpdebiet per vergunning |
| `12_halve_rg.py` | de toetsconventie ½ RG, en de 31 vals-positieve overschrijdingen |
| `13_gepaarde_toets.py` | A3/A4 herzien: de gepaarde tekentoets en de gemeten meetonzekerheid |
| `14_chloride.py` | D3: chloride als conservatieve tracer, en de getijdenpunten |

De scripts `09` tot `14` zijn geschreven om de **reviewclaims te verifiëren** en niet om ze over
te nemen. Drie van de vier reviews droegen bevindingen aan die het dossier omgooiden; elk daarvan
is hier nagerekend voordat hij in versie 2 kwam.
