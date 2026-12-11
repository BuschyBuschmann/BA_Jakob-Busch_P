"""Regeln für den frei wählbaren Dateinamen einer Messung (R-026); nur Standardbibliothek."""

from __future__ import annotations

import unicodedata

_ENDUNG_MESSDATEI = ".svd"
MAX_DATEINAME = 100
"""Höchstlänge eines gewählten Dateinamens (Zeichen, ohne ``.svd``)."""
STANDARD_DATEINAME = "Messergebnis"
"""Standardname ohne Datum (R-026): ``JJJJ-MM-TT_Messergebnis``."""

_SONDERZEICHEN = frozenset(" _-.+(),")
_RESERVIERTE_NAMEN = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in "0123456789¹²³"}
    | {f"LPT{i}" for i in "0123456789¹²³"}
)


def pruefe_dateiname(text: str) -> str:
    """Prüft einen frei gewählten Dateinamen (R-026) und gibt den Basisnamen zurück.

    Der Name wird genau so verwendet (keine Umschreibung); Unicode wird nach NFC normalisiert
    (zerlegte Akzente sind zulässig). Führende und nachgestellte
    Leerzeichen sowie eine Endung ``.svd`` (Groß/Klein egal) werden entfernt. Erlaubt sind
    Buchstaben, Ziffern, Leerzeichen und ``_ - . + ( ) ,``; höchstens ``MAX_DATEINAME``
    Zeichen. Pfadtrenner, andere Sonderzeichen, ein Punkt am Ende und reservierte
    Windows-Gerätenamen (``CON``, ``NUL``, ``COM1``, ``COM¹`` …, auch mit Endung) werden abgewiesen.

    Raises
    ------
    ValueError
        Bei nicht-Text, leerem oder unzulässigem Namen (Meldung nennt den Grund).
    """
    if not isinstance(text, str):
        raise ValueError(f"Dateiname muss Text sein, erhalten {text!r}")
    name = unicodedata.normalize("NFC", text).strip()
    if name.lower().endswith(_ENDUNG_MESSDATEI):
        name = name[: -len(_ENDUNG_MESSDATEI)].strip()
    if not name:
        raise ValueError("Dateiname darf nicht leer sein")
    if any(c in name for c in "/\\:"):
        raise ValueError(f"Dateiname {name!r}: keine Pfadangaben (/ \\ :) erlaubt")
    falsch = sorted({c for c in name if not (c.isalnum() or c in _SONDERZEICHEN)})
    if falsch:
        raise ValueError(f"Dateiname {name!r}: unzulässige Zeichen {' '.join(map(repr, falsch))}")
    if len(name) > MAX_DATEINAME:
        raise ValueError(f"Dateiname ist länger als {MAX_DATEINAME} Zeichen")
    if name.endswith("."):
        raise ValueError(f"Dateiname {name!r} darf nicht mit einem Punkt enden")
    if name.split(".", 1)[0].strip().upper() in _RESERVIERTE_NAMEN:
        raise ValueError(f"Dateiname {name!r} ist ein reservierter Windows-Gerätename")
    return name
