"""Adressbuch der Benachrichtigung: eigene JSON-Datei auf dem Messrechner (R-025, W1/W5).

Die Adressen stehen **nicht** im Repository, nicht in der Messrechner-Konfiguration und nicht im
Messprotokoll, sondern nur in dieser Datei (Pfad: Konfigurationsschlüssel
``benachrichtigung_datei``). Im Protokoll erscheinen nur Kanäle, Empfängernamen und der SHA-256 der
Datei.

Format (UTF-8, Schema 1; Beispiel mit Platzhaltern:
``software/konfig/beispiel_benachrichtigung.json``)::

    {
      "art": "ldv-benachrichtigung",
      "schema_version": 1,
      "adressbuch": {
        "Daniel": {"outlook": "beispiel@example.invalid"},
        "Florian": {"outlook": "beispiel2@example.invalid"}
      },
      "standard": ["Daniel", "Florian"]
    }

Die Prüfung ist streng (unbekannte Schlüssel, Typen, leere Namen, ungültige Adressen); Fehlertexte
nennen den JSON-Pfad, nie eine Adresse.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from ldv_automation.benachrichtigung.modell import Empfaenger

ART = "ldv-benachrichtigung"
SCHEMA_VERSION = 1
KENNUNG_MAX_ZEICHEN = 254
"""Längste zulässige Adresse (RFC 5321: 254 Zeichen)."""

_ADRESSE = re.compile(r"[^\s@<>;,\"']+@[^\s@<>;,\"']+\.[^\s@<>;,\"']+")
_ERLAUBT = frozenset({"art", "schema_version", "adressbuch", "standard"})


class AdressbuchFehler(ValueError):  # noqa: N818  (fachlicher Name)
    """Die Adressbuchdatei ist nicht lesbar oder ungültig (Text ohne Adressen)."""


@dataclass(frozen=True)
class Adressbuch:
    """Adressbuch mit Standardempfängern.

    Parameters
    ----------
    eintraege : mapping
        Name -> Empfänger.
    standard : tuple of str
        Namen, die eine Sitzung zu Beginn benachrichtigt (alle im Adressbuch enthalten).
    sha256 : str or None
        SHA-256 des Dateiinhalts (``None`` bei einem im Speicher gebauten Adressbuch).
    """

    eintraege: Mapping[str, Empfaenger]
    standard: tuple[str, ...]
    sha256: str | None = None

    def __post_init__(self) -> None:
        fehlend = [n for n in self.standard if n not in self.eintraege]
        if fehlend:
            raise AdressbuchFehler(f"$.standard: Name nicht im Adressbuch: {fehlend}")

    @property
    def namen(self) -> tuple[str, ...]:
        """Alle Namen im Adressbuch."""
        return tuple(self.eintraege)

    def empfaenger(self, namen: Iterable[str]) -> tuple[Empfaenger, ...]:
        """Empfänger zu Namen (Reihenfolge erhalten, doppelte Namen einmal).

        Raises
        ------
        ValueError
            Bei einem Namen, der nicht im Adressbuch steht (keine freie Adresseneingabe).
        """
        ergebnis: dict[str, Empfaenger] = {}
        for name in namen:
            if not isinstance(name, str) or name not in self.eintraege:
                raise ValueError(
                    f"Unbekannter Empfänger {name!r}; bekannt: {', '.join(self.namen) or '(keine)'}"
                )
            ergebnis.setdefault(name, self.eintraege[name])
        return tuple(ergebnis.values())


def pruefe_adressbuch(daten: object, sha256: str | None = None) -> Adressbuch:
    """Prüft den Inhalt einer Adressbuchdatei streng.

    Raises
    ------
    AdressbuchFehler
        Bei jedem Verstoß, mit JSON-Pfad (nie mit Adresse).
    """
    if not isinstance(daten, dict):
        raise AdressbuchFehler("$: JSON-Objekt erwartet")
    unbekannt = sorted(set(daten) - _ERLAUBT)
    if unbekannt:
        raise AdressbuchFehler(f"$: unbekannte Schlüssel {unbekannt}")
    if daten.get("art") != ART:
        raise AdressbuchFehler(f"$.art: {ART!r} erwartet")
    version = daten.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        raise AdressbuchFehler(f"$.schema_version: {SCHEMA_VERSION} erwartet")
    buch = daten.get("adressbuch")
    if not isinstance(buch, dict) or not buch:
        raise AdressbuchFehler("$.adressbuch: nicht leeres Objekt Name -> Kanäle erwartet")
    eintraege: dict[str, Empfaenger] = {}
    for name, kanaele in buch.items():
        if not isinstance(name, str) or not name.strip() or name != name.strip():
            raise AdressbuchFehler(
                "$.adressbuch: Namen müssen nicht leer und ohne Randleerzeichen sein"
            )
        if not isinstance(kanaele, dict) or not kanaele:
            raise AdressbuchFehler(
                f"$.adressbuch.{name}: nicht leeres Objekt Kanal -> Adresse erwartet"
            )
        kennungen: dict[str, str] = {}
        for kanal, adresse in kanaele.items():
            stelle = f"$.adressbuch.{name}.{kanal}"
            if not isinstance(kanal, str) or not kanal:
                raise AdressbuchFehler(f"$.adressbuch.{name}: Kanalname muss Text sein")
            if (
                not isinstance(adresse, str)
                or len(adresse) > KENNUNG_MAX_ZEICHEN
                or _ADRESSE.fullmatch(adresse) is None
            ):
                raise AdressbuchFehler(f"{stelle}: gültige E-Mail-Adresse erwartet")
            kennungen[kanal] = adresse
        eintraege[name] = Empfaenger(name, kennungen)
    standard = daten.get("standard", [])
    if not isinstance(standard, list) or not all(isinstance(n, str) for n in standard):
        raise AdressbuchFehler("$.standard: Liste von Namen erwartet")
    return Adressbuch(eintraege, tuple(dict.fromkeys(standard)), sha256)


def lade_adressbuch(pfad: Path) -> Adressbuch:
    """Liest und prüft die Adressbuchdatei und merkt den SHA-256.

    Raises
    ------
    AdressbuchFehler
        Wenn die Datei fehlt, nicht lesbar, kein gültiges JSON oder inhaltlich ungültig ist (der
        Text nennt den Dateipfad, nie eine Adresse).
    """
    try:
        roh = pfad.read_bytes()
    except OSError as fehler:
        raise AdressbuchFehler(f"Adressbuch nicht lesbar: {pfad}: {fehler.strerror}") from None
    try:
        daten = json.loads(roh.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as fehler:
        # Der Text eines JSON-Fehlers enthält keinen Dateiinhalt, nur Zeile und Spalte.
        ort = f" (Zeile {fehler.lineno})" if isinstance(fehler, json.JSONDecodeError) else ""
        raise AdressbuchFehler(f"Adressbuch kein gültiges JSON: {pfad}{ort}") from None
    try:
        return pruefe_adressbuch(daten, hashlib.sha256(roh).hexdigest())
    except AdressbuchFehler as fehler:
        raise AdressbuchFehler(f"Adressbuch {pfad}: {fehler}") from None
