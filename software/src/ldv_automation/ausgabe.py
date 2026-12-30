r"""Robuste Textausgabe der mitgelieferten Startwege (Kommandozeile).

Windows gibt eine **umgeleitete** Ausgabe (``> datei.txt``, ``| more``) in der ANSI-Codepage aus,
meist cp1252. Zeichen wie „≥“ oder „→“ gibt es dort nicht, und ``print`` bricht mit
``UnicodeEncodeError`` ab. :func:`mache_ausgabe_robust` ersetzt solche Zeichen durch
``\u2265``-Schreibweise; Codierung und alle darstellbaren Zeichen bleiben, wie sie sind.

Nur die Startwege rufen die Funktion auf. Der Import des Pakets ändert ``stdout`` eines
Nutzerskripts nie (dort hilft ``PYTHONUTF8=1``, siehe ``docs/skript.md``).
"""

from __future__ import annotations

import io
import sys

ERSATZ = "backslashreplace"


def mache_ausgabe_robust() -> None:
    """Stellt ``stdout`` und ``stderr`` so ein, dass kein Zeichen die Ausgabe abbrechen kann.

    Ohne Wirkung, wenn der Strom fehlt (``pythonw``), kein Textstrom ist oder schon eine
    nicht abbrechende Fehlerbehandlung hat.
    """
    for strom in (sys.stdout, sys.stderr):
        if isinstance(strom, io.TextIOWrapper) and strom.errors in ("strict", "surrogateescape"):
            strom.reconfigure(errors=ERSATZ)


__all__ = ["ERSATZ", "mache_ausgabe_robust"]
