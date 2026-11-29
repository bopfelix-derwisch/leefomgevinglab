"""De VTH-chat: één vraag langs alle vermogens die dit lab heeft.

Vijfde toepassing van het huisstramien naast `/chatbot` (RAG), `/datavraag` en `/afval`
(NL→query) en de vraagweg op `/toezicht` — maar met één verschil dat haar bestaansreden is:
**deze chat kiest haar bron niet met een taalmodel.** De routering staat in `intenties.py` als
gewone regels, en het antwoord toont per blok waaróm dat vermogen is geraadpleegd. Een chat die
niet kan zeggen langs welke bron zij aan haar antwoord komt, is in een VTH-context onbruikbaar.

Het register van vermogens staat in `bronnen.py` en is tegelijk de inhoud van `/vth-config`:
wat elk vermogen beantwoordt, uit welke bron, of er een taalmodel aan te pas komt en waarvoor
dan precies. Bij drie van de vijf is dat antwoord "nergens".
"""
from . import bronnen, bronregister, intenties, service, webbron
from .bronnen import VERMOGENS, met_taalmodel, vermogen
from .intenties import bepaal
from .service import DISCLAIMER, VERBODEN, beantwoord

__all__ = ["DISCLAIMER", "VERBODEN", "VERMOGENS", "beantwoord", "bepaal", "bronnen",
           "bronregister", "intenties", "met_taalmodel", "service", "vermogen",
           "webbron"]
