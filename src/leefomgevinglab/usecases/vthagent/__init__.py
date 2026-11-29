"""MAAS-VTH: de agent die zegt wat hij nog niet weet, en wat hij dan zou doen.

Uitwerking van het overdrachtspakket `MAAS-VTH v0.1` (29-11-2026). Dat pakket draagt een
agentprofiel, toolcontracten, een bronnenregister en een evidence-schema — maar geen uitwerking:
de twee producten die het profiel als kern noemt (§4 "Wat doen we?" en de workflow
*Toezichtvoorbereiding*) staan er als eis en worden nergens afgeleid. Dit package leidt ze af
uit de data die dit lab al heeft.

**Drie dingen maken deze agent anders dan een chatbot over hetzelfde dossier.**

1. **Hij stelt zijn vragen deterministisch.** Elke informatievraag komt uit een regel in
   `vragen.py` die op de gegevens van déze vergunning vuurt, met de rijen waaruit zij volgt als
   bewijs. Geen taalmodel in de vraagbepaling — dezelfde grens die `toezicht/signalen.py` voor
   de signalen trekt, en om dezelfde reden: een vraag die een model "bedacht" is niet
   navraagbaar, en juist de ontbrekende gegevens zijn hier het product.
2. **Hij voert zijn aannames mee in plaats van eronder.** `aannames.py` is de lijst keuzes
   waarop elke uitkomst van dit lab rust, elk met wat er gebeurt als zij onjuist is en hoe je
   dat zou toetsen. Een aanname staat er alleen als zij op dít dossier werkelijk drukt.
3. **Hij zet de volgorde van het werk vast, en die volgorde is het advies.** `aanpak.py` rangt
   papier vóór bron vóór veld: je bemonstert niet tegen een norm waarvan niet vaststaat dat zij
   geldt. Bij drie vergunningen in het Maasregister is elke grenswaarde verlopen; een
   veldcontrole daarop zou toetsen aan iets wat niet meer bindt.

**Wat deze agent niet doet**, conform het profiel §8 en de huisregel van `/toezicht`: geen
sanctieadvies, geen schuldvaststelling, geen formele handeling, geen oordeel over personen. Elk
product is een concept voor menselijke validatie, en elke stap draagt de rol die erover gaat.
"""
# De submodules blijven bereikbaar als module (`vthagent.aanpak.BANDEN`); alleen de drie
# ingangen komen als functie naar boven. Een functie `aanpak` naast een module `aanpak` zou de
# tweede overschrijven, en dan is `vthagent.aanpak.BANDEN` stil een AttributeError.
from . import aanpak, aannames, service, vragen
from .aannames import AANNAMES, actieve_aannames
from .service import advies
from .vragen import VRAAGREGELS, informatievragen

__all__ = ["AANNAMES", "VRAAGREGELS", "aanpak", "aannames", "actieve_aannames", "advies",
           "informatievragen", "service", "vragen"]
