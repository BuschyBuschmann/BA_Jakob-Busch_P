"""Zahlen in Texten des Kerns mit Dezimalkomma (KONVENTIONEN, Zahlenformate).

Der Kern importiert ``darstellung`` nicht (Importrichtung). Für seine wenigen Meldetexte mit
Zahlen reichen diese beiden Funktionen; ein Test vergleicht :func:`prozent_text` mit der
Darstellung.
"""

from __future__ import annotations

import math

__all__ = ["prozent_text", "zahl_kurz"]


def zahl_kurz(wert: float, signifikant: int = 3) -> str:
    """Höchstens ``signifikant`` Stellen, ohne Nullen am Ende, ganze Stellen immer vollständig."""
    if not math.isfinite(wert):
        return "–"
    vor = math.floor(math.log10(abs(wert))) if wert else 0
    text = f"{wert:.{max(signifikant - 1 - vor, 0)}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace(".", ",")


def prozent_text(anteil: float) -> str:
    """Anteil in Prozent mit zwei Nachkommastellen; „< 0,01 %“ und „> 99,99 %“ statt 0 und 100."""
    if math.isnan(anteil):
        return "–"
    prozent = round(100.0 * anteil, 2)
    if anteil > 0.0 and prozent <= 0.0:
        return "< 0,01 %"
    if anteil < 1.0 and prozent >= 100.0:
        return "> 99,99 %"
    return f"{prozent:.2f} %".replace(".", ",")
