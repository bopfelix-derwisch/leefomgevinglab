"""De VTH-agent op het echte Maasregister (marker `live`, aan met `pytest --run-live`).

**Waarom dit een live test moet zijn.** De statusladder van `service.py` heeft vijf waarden, en
een ladder waarvan er in de praktijk maar één bereikbaar is, is geen ladder. Dat is in dit
project eerder gebeurd: `wasstraat.op_orde` was dode code omdat twee regels op élke vergunning
vuurden, en geen fixture kon dat vangen — de fixture ís de verzonnen toestand.

Bij het bouwen gebeurde het meteen opnieuw. De eerste versie liet "geen einddatum" de geldende
norm blokkeren; 620 van de 782 rijen dragen die niet, dus alle **69 van de 69** vergunningen
kwamen op `onvoldoende_bewijs` uit en onderscheidde de status niets. Na het herindelen (de
onzekerheid zit in de aanname, niet in de vraag) zijn alle vier de voorkomende statussen
bereikbaar. Deze test pint dat op het register, niet op een voorbeeld.
"""
from collections import Counter
from datetime import date

import pytest

pytestmark = pytest.mark.live

PEIL = date(2026, 11, 29)
PUNT, STRAAL = (170000.0, 390000.0), 250000


@pytest.fixture(scope="module")
def register(tmp_path_factory):
    from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
    cache = str(tmp_path_factory.mktemp("atlas"))
    return SmwkAtlasConnector(cache_dir=cache).vergunningen_bij_punt(*PUNT, STRAAL)


def test_de_statusladder_is_niet_een_stand_die_altijd_hetzelfde_zegt(register):
    from leefomgevinglab.usecases import vthagent
    tel = Counter(vthagent.advies(p, [], {"waterlichaam": "NL91BOM"},
                                  peildatum=PEIL)["conclusie"]["status"]
                  for p in register)
    print(f"\n{len(register)} vergunningen: {dict(tel)}")
    assert len(tel) >= 3, (
        f"maar {len(tel)} verschillende status(sen) over het hele register: {dict(tel)} -- "
        "controleer of een vraag of aanname op (bijna) elke vergunning vuurt en daardoor de "
        "ladder platdrukt, zoals 'einddatum_onbekend' dat deed toen hij de norm blokkeerde")
    for status in tel:
        assert tel[status] < len(register), f"élke vergunning is {status}"


def test_elke_vergunning_krijgt_minstens_een_vraag_of_een_veldstap(register):
    """Een advies dat niets vraagt én niets voorstelt is een lege pagina met een kop erboven."""
    from leefomgevinglab.usecases import vthagent
    for p in register:
        d = vthagent.advies(p, [], {"waterlichaam": "NL91BOM"}, peildatum=PEIL)
        assert d["vragen"] or [s for s in d["aanpak"]["stappen"] if s["band"] == "veld"], (
            p.get("kenmerk") or p.get("locatiecode"))


def test_de_drie_volledig_verlopen_vergunningen_krijgen_geen_veldstap(register):
    """De scherpste uitkomst van deze pagina, op het echte register: bij Solvay, Johnson
    Matthey en een RWZI van Waterschapsbedrijf Limburg is elke grenswaarde verlopen. Daar
    adviseert de agent géén veldwerk, en zegt hij waarom."""
    from leefomgevinglab.usecases import voorschrift_geldigheid as geldigheid
    from leefomgevinglab.usecases import vthagent
    volledig_verlopen = [p for p in register if (p.get("voorschriften") or []) and all(
        geldigheid.status(v, PEIL) == geldigheid.VERLOPEN for v in p["voorschriften"])]
    assert volledig_verlopen, "geen enkele vergunning is volledig verlopen -- is het register "\
                              "vernieuwd? werk dan deze test en /kwaliteit bij"
    for p in volledig_verlopen:
        d = vthagent.advies(p, [], {"waterlichaam": "NL91BOM"}, peildatum=PEIL)
        assert d["conclusie"]["status"] == "onvoldoende_bewijs", p.get("naam")
        assert not [s for s in d["aanpak"]["stappen"] if s["band"] == "veld"], p.get("naam")
        assert d["aanpak"]["onthouden"], p.get("naam")


def test_elke_vraag_op_het_echte_register_draagt_bewijs_of_zegt_waarom_niet(register):
    """Een vraag zonder bronrij mag, maar alleen als zij over een *ontbrekend* gegeven gaat —
    dan ís er niets om te tonen. Een vraag over bestaande rijen zonder bewijs is een bewering."""
    from leefomgevinglab.usecases import vthagent
    zonder_bewijs_toegestaan = {"indirecte_route", "waterlichaam_onbekend", "document_ontbreekt"}
    for p in register:
        for v in vthagent.informatievragen(p, {"peildatum": PEIL}):
            if not v["bewijs"]:
                assert v["id"] in zonder_bewijs_toegestaan, (p.get("naam"), v["id"])
