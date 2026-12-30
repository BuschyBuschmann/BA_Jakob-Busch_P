"""Jupyter-Bericht einer Messung (R-074).

Aus einer Messdatei entsteht ohne Handarbeit ein Notebook (``.ipynb``, nbformat 4.5) mit
Herkunft, Einstellungen, Annahmen, Spektren, Übertragungsfunktion, Kennwerten, Schwingformen,
Qualitätsmaßen und Prüfungen. Die Zellen rufen nur Funktionen dieses Pakets
auf; sie werden beim Erzeugen ausgeführt und ihre Ausgaben eingebettet. Zum Erzeugen wird kein
Jupyter gebraucht.

Module:

- :mod:`.notebook` – Zellen bauen, ausführen, schreiben; :func:`~.notebook.erzeuge_bericht`
- :mod:`.inhalt` – die Abschnitte des Berichts (von den Zellen aufgerufen)
- :mod:`.anzeige` – Ausgabeobjekte (Markdown, PNG) mit Maskierung von Fremdtext
- :mod:`.jobs` – Auftrag für den Hintergrundprozess
- :mod:`.kommandozeile` – ``bericht DATEI|ORDNER``

Abhängig nur von ``auswertung``, ``darstellung`` und ``protokoll.version``. ``matplotlib`` wird
erst beim Ausführen der Zellen geladen.
"""

from .notebook import BerichtErgebnis, BerichtFehler, erzeuge_bericht, erzeuge_berichte

__all__ = ["BerichtErgebnis", "BerichtFehler", "erzeuge_bericht", "erzeuge_berichte"]
