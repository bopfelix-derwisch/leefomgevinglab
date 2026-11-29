"""Live smoke tegen de Atlas voor een Schone Maas. Staat standaard uit (marker `live`).

De Atlas vraagt zelf geen sleutel. Fix 3 (taakrapport): voorheen was `DSO_API_KEY` de generieke
vlag die live-tests aanzette, maar `geluidsmeter/api.py` zet die sleutel bij import al in
`os.environ` (`load_dotenv()`), dus stond hij altijd aan in een gewone testrun met `.env`
gesourcet. Deze marker is losgekoppeld van elke omgevingsvariabele; aanzetten met
`pytest --run-live` (zie `tests/conftest.py`)."""
import pytest

from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector

pytestmark = pytest.mark.live


def test_maastricht_geeft_echte_vergunningen(tmp_path):
    c = SmwkAtlasConnector(cache_dir=str(tmp_path))
    uit = c.vergunningen_bij_punt(177748.0, 321314.0, straal_m=5000)
    assert len(uit) >= 5, "verwacht ~11 vestigingen bij Maastricht"
    assert any(v["voorschriften"] for v in uit)
    # Niet elke vestiging heeft een vergunningkenmerk (bv. de RWZI's van Waterschapsbedrijf
    # Limburg, ontdubbeld op Locatiecode) — smwk_atlas.py laat dat bewust zichtbaar met
    # kenmerk: None in plaats van te filteren. Dus `any`, niet `all`.
    assert any(v["kenmerk"] for v in uit)


def test_deventer_ligt_buiten_het_maasstroomgebied(tmp_path):
    c = SmwkAtlasConnector(cache_dir=str(tmp_path))
    assert c.vergunningen_bij_punt(206800.0, 474000.0, straal_m=5000) == []


def test_de_velden_uit_de_spec_bestaan_nog(tmp_path):
    """Faalt luid als de Atlas zijn schema wijzigt."""
    c = SmwkAtlasConnector(cache_dir=str(tmp_path))
    uit = c.vergunningen_bij_punt(177748.0, 321314.0, straal_m=5000)
    v = next(v for v in uit if v["voorschriften"])["voorschriften"][0]
    assert {"parameter", "waarde", "eenheid"} <= set(v)


def test_posten_zonder_kenmerk_krijgen_hun_voorschriften_via_locatiecode(tmp_path):
    """Bevinding 1 van de eindreview: tabel 2 draagt 29 rijen met een leeg/NULL Kenmerk, verdeeld
    over zes Locatiecodes (HAVENS 7, RWZIB/RWZIL/RWZIW 5, RWZIV 4, JWMAAS 3) — geverifieerd
    2026-09-23. Zonder een koppeling op Locatiecode blijven die posten, waaronder vier
    rioolwaterzuiveringen, zonder voorschrift en dus zonder vracht."""
    c = SmwkAtlasConnector(cache_dir=str(tmp_path))
    uit = c.vergunningen_bij_punt(177748.0, 321314.0, straal_m=5000)
    gevonden = {v["locatiecode"] for v in uit if v["locatiecode"]}
    verwacht = {"HAVENS", "RWZIB", "RWZIL", "RWZIW", "RWZIV", "JWMAAS"}
    aanwezig = verwacht & gevonden
    assert aanwezig, "geen van de zes bekende locatiecodes binnen dit punt gevonden"
    for locatiecode in aanwezig:
        post = next(v for v in uit if v["locatiecode"] == locatiecode)
        assert post["voorschriften"], f"{locatiecode} heeft geen voorschriften gekregen"


def test_rwzib_en_rwzil_krijgen_een_stikstofmelding_in_plaats_van_stilzwijgend_niets():
    """De kernregressie uit de eindreview: RWZIB en RWZIL dragen een stikstof-grenswaarde van
    15 mg/l, maar zonder de Locatiecode-koppeling kregen ze helemaal geen voorschriften en dus
    ook geen 'onbepaald'-vermelding — ze telden stilzwijgend als 0 kg/jaar mee in
    `vergund_kg_jaar`. Geverifieerd 2026-09-23: geen van beide draagt een Debiet-voorschrift, dus
    een vracht is (terecht) niet te berekenen — maar dat moet nu als 'onbepaald' zichtbaar zijn,
    niet als niets."""
    import tempfile

    from leefomgevinglab.usecases.gebruiksruimte import atlas_register

    with tempfile.TemporaryDirectory() as td:
        c = SmwkAtlasConnector(cache_dir=td)
        posten = c.vergunningen_bij_punt(177748.0, 321314.0, straal_m=5000)
    d = atlas_register.naar_register(posten)
    register = {p["locatiecode"]: p for p in d["register"] if p["locatiecode"] in ("RWZIB", "RWZIL")}
    assert set(register) == {"RWZIB", "RWZIL"}, "RWZIB/RWZIL niet binnen dit punt gevonden"
    for locatiecode, post in register.items():
        stoffen_onbepaald = {o["parameter"] for o in post["onbepaald"]}
        heeft_vracht = "stikstof totaal" in post["vrachten"]
        heeft_onbepaald = "stikstof totaal" in stoffen_onbepaald
        assert heeft_vracht or heeft_onbepaald, (
            f"{locatiecode} draagt geen enkele stikstofmelding — nog steeds stilzwijgend 0")


def test_de_voorschriftentabel_heeft_nog_steeds_33_kolommen():
    """**De duurste bevinding van deze bron: wij vroegen negen van de 33 kolommen op.**

    Hoedanigheid, de twee geldigheidsparen en de bewerkingsmethode stonden er al die tijd in,
    terwijl dit lab op vier pagina's schreef dat de bron ze niet kent. `/kwaliteit` toont nu
    "33 kolommen, wij vragen er N op" — en dat eerste getal is een constante, dus hij hoort
    tegen de echte laagdefinitie gelegd te worden in plaats van geloofd.
    """
    import httpx

    from leefomgevinglab.connectors import smwk_atlas
    r = httpx.get(f"{smwk_atlas.BASIS}/2", params={"f": "json"}, timeout=30)
    r.raise_for_status()
    velden = {f["name"] for f in r.json()["fields"]}
    assert len(velden) == smwk_atlas.VOORSCHRIFT_KOLOMMEN_IN_BRON, sorted(velden)
    gevraagd = set(smwk_atlas._VOORSCHRIFT_VELDEN.split(","))
    assert gevraagd <= velden, f"opgevraagd maar niet in de bron: {sorted(gevraagd - velden)}"
    for naam in ("Hoedanigheid", "Begin_datum_geldig", "Eind_datum_geldig", "Bewerkingsmethode"):
        assert naam in gevraagd, f"{naam} hoort sinds 2026-11-29 te worden opgevraagd"


def test_de_vergunningdocumenten_zijn_nog_steeds_onbereikbaar():
    """De Atlas geeft bij 744 van de 782 voorschriften een link naar de vergunning-pdf, en alle
    61 unieke links gaven op 2026-11-29 een HTTP 404: de documenten stonden bij RIWA-Maas en die
    site is herbouwd.

    Deze test is met opzet omgekeerd geformuleerd. Komen ze terug, dan **faalt** hij, en dat is
    precies wat we willen weten: dan kan `/kwaliteit` het dode-linkverhaal intrekken en kan het
    lab de vergunningteksten zelf gaan lezen.
    """
    import httpx

    from leefomgevinglab.connectors.smwk_atlas import SmwkAtlasConnector
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        posten = SmwkAtlasConnector(cache_dir=d).vergunningen_bij_punt(170000.0, 390000.0, 250000)
    urls = sorted({p["url"] for p in posten if p.get("url")})
    assert urls, "de bron hoort een URL per vestiging te leveren"
    bereikbaar = []
    for u in urls[:8]:
        try:
            if httpx.get(u, timeout=20, follow_redirects=True).status_code == 200:
                bereikbaar.append(u)
        except httpx.HTTPError:
            pass
    assert not bereikbaar, f"de documenten zijn terug: {bereikbaar} — werk /kwaliteit bij"
