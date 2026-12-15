"""De routes `/maquette`, `/api/maquette` en `/api/maquette/transitie`.

De pagina toont **alleen het eindbeeld**, als gebouw. De eerste versie toonde ook de transitie
door de tijd en werd daarmee te druk voor wie geen architect is; die data is niet weg maar staat
op een eigen eindpunt. Deze tests bewaken dat onderscheid, en dat de pagina haar gebouw uit de
API haalt in plaats van het zelf te tekenen.
"""
import re

from fastapi.testclient import TestClient

from leefomgevinglab.geluidsmeter import api as api_mod
from leefomgevinglab.usecases import eindbeeld_stelsel as eb


def _client():
    return TestClient(api_mod.app)


def _plat(html: str) -> str:
    """Witruimte genormaliseerd -- de HTML breekt op leeslengte af, dus een zoekterm met enkele
    spaties matcht anders niets."""
    return re.sub(r"\s+", " ", html)


def test_de_api_levert_het_eindbeeld_als_doorsnede():
    d = _client().get("/api/maquette").json()
    for sleutel in ("lagen", "gebied", "processen", "handelingen", "aansluitingen", "bodem",
                     "stromen", "waarde", "herkomst", "telling"):
        assert d[sleutel], sleutel
    assert "plateaus" not in d, (
        "de pagina gaat over het eindbeeld; de transitie heeft een eigen eindpunt")


def test_de_transitie_heeft_een_eigen_eindpunt_en_is_niet_weggegooid():
    """De plateau-data is echt en gecontroleerd. Zij hoort alleen niet op dezelfde pagina, want
    dan wordt het geheel onleesbaar -- dat was de reden om te splitsen."""
    d = _client().get("/api/maquette/transitie").json()
    assert len(d["plateaus"]) == 5
    assert d["telling"]["voorzieningen_die_bewegen"] >= 3


def test_de_route_raakt_geen_bron_en_is_dus_snel():
    """Een modelstuk uit BALO; er is niets op te halen. Zou deze route een bron bevragen, dan
    hing een architectuurplaat af van de bereikbaarheid van een dienst."""
    import time
    t0 = time.perf_counter()
    assert _client().get("/api/maquette").status_code == 200
    assert time.perf_counter() - t0 < 1.0


def test_de_pagina_haalt_de_doorsnede_uit_de_api_en_typt_niets_zelf():
    """Geen laagnaam, geen handeling en geen standaard in de HTML. Zou dat wel zo zijn, dan kan
    de maquette iets anders tonen dan het model zegt."""
    r = _client().get("/maquette")
    assert r.status_code == 200
    assert "/api/maquette" in r.text
    # De hoofdbalk met de tabs wordt door de middleware ingevoegd en hoort niet bij de pagina:
    # een tab als "Vraagaanzicht" bevat toevallig het woord "Vraag".
    eigen = re.sub(r'<div id="lab-hoofdbalk">.*?</div>', "", r.text, count=1, flags=re.S)
    assert 'id="lab-hoofdbalk"' not in eigen
    for e in eb._alle_elementen():
        naam = e.get("naam") or e.get("object")
        assert naam not in eigen, f"{naam} hoort uit de API te komen"
        assert e["architectuur"] not in eigen, "ook de uitleg komt uit de API"
    for l in eb.LAGEN:
        assert l["wat"] not in eigen


def test_de_pagina_opent_in_gewone_woorden():
    """Het doel is dat iemand zonder architectuuropleiding het begrijpt. De inleiding noemt dus
    het gebied, de gegevens, de doorsnede en de stekkerdozen -- geen informatiefuncties."""
    plat = _plat(_client().get("/maquette").text)
    for woord in ("gebied", "gegevens", "doorsnede", "stekkerdozen"):
        assert woord in plat.lower(), woord
    assert "informatiefunctie" not in plat.lower().split("in architectuurtaal")[0], (
        "de vaktaal hoort in de uitlegvelden, niet in de inleiding")


def test_de_pagina_tekent_een_herkenbaar_gebied():
    """De bovenste laag is geen tekstpaneel maar een kaart: een bedrijf, een rivier, een
    woonwijk, een meetpunt. Dat is wat de maquette concreet maakt."""
    r = _client().get("/maquette")
    for ding in ("chemiebedrijf", "lozingspunt", "woonwijk", "meetpunt", "de rivier"):
        assert ding in r.text, f"{ding} ontbreekt op de kaart"
    assert "<svg" in r.text and "viewBox" in r.text


def test_het_blok_is_uit_elkaar_te_trekken():
    """De schuif is wat de doorsnede zichtbaar maakt -- zonder haar zie je alleen de buitenkant,
    en dan is de laag met de standaarden precies zo onzichtbaar als in de werkelijkheid."""
    r = _client().get("/maquette")
    assert 'id="uitelkaar"' in r.text and 'type="range"' in r.text
    assert "Toon de doorsnede" in r.text


def test_de_pagina_zegt_dat_dit_geen_vastgesteld_beleid_is():
    """BALO v1.0 draagt zelf de status concept en het eindbeeld is 'nog in bewerking'. Een plaat
    die dat weglaat leest als besloten beleid."""
    plat = _plat(_client().get("/maquette").text)
    assert "geen vastgesteld beleid" in plat.lower()
    assert "concept" in plat.lower()
    assert "nog in bewerking" in plat


def test_de_pagina_draagt_een_herkomsttabel_die_balo_en_lab_onderscheidt():
    r = _client().get("/maquette")
    assert 'id="herkomsttabel"' in r.text
    assert "h.van" in r.text, "de herkomst komt uit de API"
    plat = _plat(r.text)
    assert "Wat uit BALO komt, en wat dit lab erbij leest" in plat


def test_elke_doorkijk_op_de_pagina_wijst_naar_een_bestaande_route():
    """De pagina belooft dat elk ding naar werkende code leidt. Een dode link breekt die belofte
    stiller dan een foutmelding."""
    routes = {r.path for r in api_mod.app.routes if hasattr(r, "path")}
    dood = sorted({e["waar"] for e in eb._alle_elementen() if e["waar"] not in routes})
    assert not dood, dood


def test_het_blok_is_zonder_muis_te_draaien():
    """Draaien is de kern van deze pagina. Kan het alleen met slepen, dan is zij voor een
    toetsenbordgebruiker niet te bedienen."""
    r = _client().get("/maquette")
    assert "ArrowLeft" in r.text and "ArrowUp" in r.text
    assert 'tabindex="0"' in r.text, "de scène moet focus kunnen krijgen"
    assert "focus-visible" in r.text
    assert "prefers-reduced-motion" in r.text


def test_een_blik_is_deelbaar_via_de_url():
    """'Kijk eens naar de doorsnede' moet een link kunnen zijn -- anders moet je uitleggen welke
    knop iemand moet indrukken."""
    r = _client().get("/maquette")
    assert "blik" in r.text and "URLSearchParams" in r.text
    for blik in ("boven", "doorsnede"):
        assert _client().get(f"/maquette?blik={blik}").status_code == 200


def test_de_pagina_laadt_geen_3d_bibliotheek():
    """CSS-transforms in plaats van WebGL: de vlakken blijven echte DOM-elementen, dus de teksten
    blijven scherp en de vensters zijn met het toetsenbord te bereiken."""
    r = _client().get("/maquette")
    assert "<script src=" not in r.text
    assert "preserve-3d" in r.text and "perspective" in r.text


def test_de_doelbeelden_verwijzen_naar_de_maquette():
    for pad in ("/dvth", "/lozing"):
        assert "/maquette" in _client().get(pad).text, f"{pad} verwijst niet naar de maquette"


def test_een_klik_op_een_veld_wordt_niet_door_de_scene_afgevangen():
    """**De bug die alle velden stilletjes brak.** De scène riep bij elke `pointerdown` meteen
    `setPointerCapture` aan om te kunnen slepen. Met een actieve pointer-capture gaat óók het
    `click`-event naar het vangende element -- de scène -- en niet naar de tegel waarop je
    drukte. Gevolg: niets in de maquette reageerde, zonder enige foutmelding.

    Niet met een test te vangen die alleen HTML leest? Jawel, op de twee eigenschappen die de
    reparatie uitmaken: vangen gebeurt pas ná een sleepdrempel, en een pointerdown op iets
    klikbaars start helemaal geen sleep. Beide zijn in de bron te zien, en als iemand ze
    weghaalt valt dit om.
    """
    r = _client().get("/maquette")
    pointerdown = r.text.split('addEventListener("pointerdown"')[1].split("});")[0]
    assert "setPointerCapture" not in pointerdown, (
        "vangen in pointerdown stuurt de klik naar de scène; vang pas als er echt gesleept wordt")
    assert ".tegel" in pointerdown and "return" in pointerdown, (
        "een pointerdown op iets klikbaars hoort geen sleep te starten")
    assert "DREMPEL" in r.text, "er hoort een sleepdrempel te zijn"


def test_de_kanten_liggen_als_as_op_het_onderste_dek():
    """De drie kanten (wie levert, wie knoopt, wie haalt) zijn de breedte-as van het hele model.

    **Zij stonden op de linker- en rechterzijvlakken van elke plaat, en daar waren ze
    onleesbaar** — verticale, sterk vervormde tekst, in geen enkele stand te ontcijferen. Dat is
    in een browser nagekeken, niet beredeneerd. Met de trapvorm hebben de zijvlakken geen inhoud
    meer en liggen de kanten vooraan op het onderste dek: in het vlak, dus leesbaar, en op de
    plek waar de route ze ook gebruikt (`stap.kant`).

    Deze test is de vorige opgevolgd (`test_de_zijkanten_tonen_wie_levert_en_wie_haalt`). Die
    bleef groen na de verbouwing, terwijl haar beschrijving onwaar was geworden — zij keek
    alleen of `kantHtml` nog bestond, niet waar het terechtkwam."""
    r = _client().get("/maquette")
    assert "kantHtml" in r.text
    assert 'class="as"' in r.text, "de kanten horen als as op een dek te liggen"
    zij = r.text.split('function kantHtml')[1].split('\n    }')[0]
    assert "zij" not in zij and "rotateY(-90deg)" not in zij, (
        "de kanten horen niet meer op een zijvlak te staan")
    d = _client().get("/api/maquette").json()
    assert [k["id"] for k in d["kanten"]] == ["aanbod", "knooppunt", "vraag"]


def test_de_route_staat_als_profiel_voor_de_trap():
    """Hoe de stroompjes door de lagen gaan en waar de verbindingen liggen — nu als staande
    tekening vóór de trap in plaats van als snijvlak erbinnen.

    **Waarom het verhuisde.** Met vier gelijke dozen kon een vlak door het midden; met een trap
    niet, want dat vlak zit dan vóór de bovenste terrassen en áchter de onderste en is dus half
    verborgen. Het heet daarom geen `binnenvlak` meer: een naam die zegt dat iets binnenin zit
    terwijl het ervoor hangt, is precies het soort stille onwaarheid dat deze pagina elders
    bewaakt.

    **En wat het niet is**: een uitgelijnde doorsnede. Het profiel hangt aan de voorzijde, dus
    dezelfde hoogte projecteert op het scherm lager dan het dek waar zij bij hoort. De bron
    zegt dat ook, zodat niemand de uitlijning gaat geloven."""
    r = _client().get("/maquette")
    assert "profielHtml" in r.text and "binnenvlakHtml" not in r.text
    assert 'class="profiel"' in r.text
    assert "huidigeRoute" in r.text, "de route hangt aan het gekozen ding uit het gebied"
    assert "doorsnede door de trap" in r.text, (
        "de bron hoort te zeggen dat het profiel niet met de dekken uitlijnt")


def test_een_route_tilt_de_treden_uit_elkaar():
    """Met de treden dicht op elkaar liggen de vier lagen dertig pixels uit elkaar, en dan is
    het profiel een propje in plaats van een route. Kies je iets uit het gebied, dan gaat de
    trap dus vanzelf open. Gemeten in de browser: bij een dichte trap stonden alle zes stations
    binnen negentig pixels."""
    r = _client().get("/maquette")
    kies = r.text.split('querySelectorAll("[data-el]")')[1].split("};")[0]
    assert "huidigeRoute()" in kies and "spreiding" in kies, (
        "het kiezen van een ding met een route hoort de trap te openen")


def test_de_lagen_vormen_een_trap_en_geen_stapel_gelijke_dozen():
    """**De vormingreep.** Eerder lagen vier identieke platen op elkaar en stond de inhoud op de
    vóórkant: een strook van 460 bij 104, terwijl het dek van 460 bij 290 op drie van de vier
    lagen leeg bleef — de dingen stonden dus op het kleinste vlak. Nu krijgt elke laag een eigen
    diepte, hangen ze aan dezelfde achterrand, en houdt elke laag een vrij stuk dek."""
    r = _client().get("/maquette")
    assert 'class="terras' in r.text and 'class="dek' in r.text
    assert "function meetTrap" in r.text
    assert "rotateX(90deg)" in r.text, "de dekken horen plat te liggen"


def test_de_diepte_van_een_dek_wordt_gemeten_en_niet_geschat():
    """**De fout die de bodems deed 'omhoog krullen'.** Eerst stond er een tabel met een diepte
    per laag, met de hand ingeschat op het aantal blokjes. Zodra de inhoud niet paste liep de
    laatste rij vóór de tree uit — het dek heeft geen `overflow` — en hing daar in de lucht,
    alsof de onderkant omkrulde. Een geschatte maat over inhoud die je niet kent is een maat die
    ooit te klein is.

    De diepte komt nu uit `offsetHeight` van het dek zelf, en er mag geen tabel met vaste
    dieptes terugkomen."""
    r = _client().get("/maquette")
    assert "offsetHeight" in r.text, "de dekdiepte hoort gemeten te worden"
    assert "BANDEN" not in r.text, (
        "een vaste diepte per laag is precies wat de inhoud eruit liet lopen")
    meet = r.text.split("function meetTrap()")[1].split("\n    }")[0]
    assert "offsetHeight" in meet and "trapMaat" in meet


def test_elk_ding_is_een_blokje_met_volume():
    """Een maquette belooft dingen die je kunt oppakken; een gekanteld etiket levert dat niet.
    Elk ding is daarom een doosje: de knop is het bovenvlak, de twee pseudo-elementen zijn de
    voor- en de rechterzijde.

    **Let op `overflow`**: dat stond op de oude tegel (voor een ellipsis) en zou hier
    `preserve-3d` uitschakelen, waarmee de zijkanten stil plat zouden slaan."""
    r = _client().get("/maquette")
    tegel = r.text.split("    .tegel {")[1].split("}")[0]
    assert "preserve-3d" in tegel and "translateZ" in tegel
    assert "overflow" not in tegel, "overflow schakelt preserve-3d uit"
    assert ".tegel::before" in r.text and ".tegel::after" in r.text
    assert "rotateX(-90deg)" in r.text and "rotateY(90deg)" in r.text


def test_de_ingang_is_het_gebied():
    """"De ingang is het gebied, een van de blokjes." Het beginpaneel moet dus naar de kaart
    wijzen en niet naar een willekeurig onderdeel."""
    plat = _plat(_client().get("/maquette").text)
    assert "Begin op de kaart" in plat
    assert "bedrijf, het lozingspunt, het meetpunt" in plat


def test_de_stroom_beweegt_met_css_en_niet_met_smil():
    """**SMIL liep niet.** `animateMotion` met een `mpath` zette de eerste korrel wel op het
    beginpunt maar liet hem daar staan; de klok liep niet. CSS `offset-path` doet hetzelfde langs
    precies dezelfde padbeschrijving, draait op dezelfde motor als de zijbanden, en is te meten
    (`getAnimations()[0].currentTime` loopt op). Gemeten in een echte browser, niet aangenomen:
    de code zag er in beide gevallen goed uit."""
    r = _client().get("/maquette")
    assert "animateMotion" not in r.text and "mpath" not in r.text, (
        "SMIL is hier vervangen door CSS; terugzetten laat de korrels stilstaan")
    assert "offset-path" in r.text and "korrelLoopt" in r.text
    assert r.text.count('class="korrel') >= 1, "de korrels komen uit de tekenfunctie"
    assert "stroomOmhoog" in r.text and "stroomOmlaag" in r.text, (
        "de twee zijbanden stromen elk hun eigen kant op")


def test_wie_geen_beweging_wil_krijgt_de_volle_baan_in_plaats_van_een_puls():
    """De informatie mag niet aan de animatie hangen: zonder beweging wordt de baan juist beter
    zichtbaar (opacity omhoog) en verdwijnen de korrels.

    **Let op de specificiteit**, en dit is de fout die hier gemaakt werd: `.stroom { animation:
    none }` verliest het van `.stroom.omhoog { animation: ... }`, en dan bleven de banden
    doorlopen voor wie om stilstand had gevraagd. In de code zag het er goed uit; het bleek pas
    door het in een browser met `--force-prefers-reduced-motion` te meten."""
    r = _client().get("/maquette")
    blok = r.text.split("prefers-reduced-motion:reduce")[1].split("}\n  </style>")[0]
    assert ".stroom.omhoog" in blok and ".stroom.omlaag" in blok, (
        "een regel op `.stroom` alleen heeft te lage specificiteit en doet niets")
    assert ".korrel" in blok and "display:none" in blok
    assert ".baan { opacity:.85" in blok, "zonder puls hoort de hele baan zichtbaar te zijn"
