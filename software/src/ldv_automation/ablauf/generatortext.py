"""Meldungstexte zum Generator: Ursache im Klartext, Zahlen mit Dezimalkomma.

Gilt für Oberfläche, Skript und Probe. Die gelesenen Rohwerte stehen nicht in diesen Texten,
sondern im Ereignisprotokoll (:data:`ART_ROHWERTE`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Final

from ldv_automation.ablauf.geraetestand import GeneratorStand

ART_ROHWERTE: Final = "generator_rohwerte"
"""Art des Ereignisses mit den Rohwerten zu einer Verweigerung (nur im Ereignisprotokoll)."""

HINWEIS_SET: Final = "Scan verweigert. In PSV korrigieren, .set speichern, dann wiederholen"
"""Handlung, wenn der Generatorzustand aus der ``.set`` kommt (kurz: zwei Zeilen im Band)."""

HINWEIS_SKRIPT: Final = (
    "Scan verweigert. Generatorseite in PSV und Anregung im Skript prüfen; ein neuer Versuch "
    "hilft erst nach einer Änderung"
)
"""Handlung, wenn das Skript die Messung führt."""


def spannungen_text(*werte_v: float) -> tuple[str, ...]:
    """Spannungen mit Dezimalkomma; verschiedene Werte haben immer verschiedene Texte.

    Sechs signifikante Stellen, nur bei fast gleichen Werten mehr („10,0000001 V“ und „10 V“).
    """
    texte: tuple[str, ...] = ()
    for stellen in (6, 9, 17):
        texte = tuple(f"{w:.{stellen}g} V".replace(".", ",") for w in werte_v)
        if len(set(texte)) >= len(set(werte_v)):
            break
    return texte


def spannung_text(wert_v: float) -> str:
    """Eine Spannung für Meldungen, z. B. „0,5 V“."""
    return spannungen_text(wert_v)[0]


def ueber_grenze_text(amplitude_v: float, offset_v: float, grenze_v: float) -> str:
    """Amplitude plus Betrag des Offsets über der Grenze."""
    a, o, _summe, g = spannungen_text(
        amplitude_v, abs(offset_v), amplitude_v + abs(offset_v), grenze_v
    )
    return f"Amplitude {a} plus |Offset| {o} überschreitet die Grenze {g}"


def nicht_lesbar_text(**werte: float | None) -> str:
    """Nennt die nicht lesbaren Größen (Schlüssel = Anzeigename)."""
    namen = [n for n, w in werte.items() if w is None or not math.isfinite(w)]
    return f"{' und '.join(namen)} des Generators nicht lesbar"


def stand_text(generator: GeneratorStand) -> str:
    """Ursache, warum der gelesene Stand keinen Scan ohne Anregung erlaubt."""
    if generator.anzahl is not None and generator.anzahl > 1:
        return f"PSV meldet {generator.anzahl} Generatoren, zulässig ist genau einer"
    if generator.generatoren_an is True:
        return "Signalausgabe schon ein (GeneratorsOn)"
    if generator.aktiv is True:
        v = generator.amplitude_v
        amplitude = "nicht lesbar" if v is None else spannung_text(v)
        return f"Generator aktiv (Amplitude {amplitude}), Messung ohne Anregung"
    if generator.anzahl in (None, 0):
        return "PSV meldet keinen Generator, „aus“ nicht nachgewiesen"
    return "Generatorzustand (Active) nicht lesbar"


def anzahl_text(anzahl: int | None) -> str:
    """Anzahl der Generatoren ist nicht genau eins."""
    if anzahl is None or anzahl == 0:
        return "PSV meldet keinen Generator"
    return f"PSV meldet {anzahl} Generatoren, zulässig ist genau ein Generator"


def ausgabe_text(signalausgabe_ein: bool | None) -> str:
    """``GeneratorsOn`` ist vor der Anregung nicht als aus gelesen."""
    if signalausgabe_ein is None:
        return "Signalausgabe (GeneratorsOn) nicht lesbar"
    return "Signalausgabe schon ein (GeneratorsOn)"


def rohwerte(werte: Mapping[str, object]) -> dict[str, object]:
    """Rohwerte für das Ereignisprotokoll; NaN und Inf als Text (JSON kennt sie nicht)."""
    return {
        k: repr(w) if isinstance(w, float) and not math.isfinite(w) else w for k, w in werte.items()
    }
