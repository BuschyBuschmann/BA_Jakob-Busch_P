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

import contextlib
import dataclasses
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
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
    pfad : Path or None
        Datei, aus der das Adressbuch geladen wurde (``None`` bei einem im Speicher gebauten);
        nur für :func:`speichere_standard`, kein Bestandteil von Protokollen.
    """

    eintraege: Mapping[str, Empfaenger]
    standard: tuple[str, ...]
    sha256: str | None = None
    pfad: Path | None = field(default=None, compare=False)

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
        buch = pruefe_adressbuch(daten, hashlib.sha256(roh).hexdigest())
    except AdressbuchFehler as fehler:
        raise AdressbuchFehler(f"Adressbuch {pfad}: {fehler}") from None
    return dataclasses.replace(buch, pfad=pfad)


def _wertbereich_standard(text: str) -> tuple[int | None, int | None, int]:
    """Findet den Wert von ``standard`` im obersten JSON-Objekt, ohne den Rest anzufassen.

    Returns
    -------
    tuple
        ``(anfang, ende, letztes_ende)``: Zeichenbereich des (letzten) Werts von ``standard``
        (``None``, wenn der Schlüssel fehlt) und Ende des letzten Wertes im Objekt.
    """
    dekoder = json.JSONDecoder()
    i = text.index("{") + 1
    anfang: int | None = None
    ende: int | None = None
    letztes = i
    while True:
        while text[i] in " \t\r\n,":
            i += 1
        if text[i] == "}":
            break
        schluessel, i = dekoder.raw_decode(text, i)
        while text[i] in " \t\r\n:":
            i += 1
        wert_anfang = i
        _wert, i = dekoder.raw_decode(text, i)
        letztes = i
        if schluessel == "standard":
            anfang, ende = wert_anfang, i
    return anfang, ende, letztes


def _os_grund(fehler: OSError) -> str:
    """Standardtext zur Fehlernummer (nie der Rohtext, der fremde Inhalte tragen kann)."""
    return os.strerror(fehler.errno) if fehler.errno else type(fehler).__name__


def _ohne_standard(daten: object) -> object:
    return {k: v for k, v in daten.items() if k != "standard"} if isinstance(daten, dict) else daten


def speichere_standard(pfad: Path, namen: Iterable[str], *, erwartet_sha256: str) -> str:
    """Schreibt die Standardempfänger (nur Namen) in die Adressbuchdatei.

    Nur der Wert des Schlüssels ``standard`` ändert sich; der übrige Dateitext (Adressen,
    ``art``, ``schema_version``, Einrückung, Zeilenenden) bleibt Byte für Byte erhalten. Ist die
    Wahl bereits der gespeicherte Standard, wird nichts geschrieben. Geschrieben wird atomar
    (temporäre Datei im selben Ordner, ``fsync``, ``os.replace``); bei jedem Fehler bleibt das
    Original unverändert. Die Datei wird nur geschrieben, wenn ihr SHA-256 dem Stand beim Laden
    entspricht (zwischen letzter Prüfung und Ersetzen bleibt ein kleines Zeitfenster, das nur
    ein gleichzeitiger fremder Schreibzugriff trifft).

    Parameters
    ----------
    pfad : Path
        Adressbuchdatei.
    namen : iterable of str
        Neue Standardempfänger (Namen aus dem Adressbuch, Reihenfolge erhalten, ohne Doppelte).
    erwartet_sha256 : str
        SHA-256 der Datei beim Laden.

    Returns
    -------
    str
        SHA-256 der Datei nach dem Speichern.

    Raises
    ------
    AdressbuchFehler
        Wenn die Datei fehlt, nicht lesbar oder nicht schreibbar ist, sich seit dem Laden
        geändert hat (dann wird nicht geschrieben), ungültig ist oder ein Name nicht im
        Adressbuch steht. Die Texte enthalten nie eine Adresse.
    """
    wahl = tuple(dict.fromkeys(namen))
    try:
        roh = pfad.read_bytes()
    except OSError as fehler:
        raise AdressbuchFehler(f"Adressbuch nicht lesbar: {pfad}: {_os_grund(fehler)}") from None
    stand = hashlib.sha256(roh).hexdigest()
    if stand != erwartet_sha256:
        raise AdressbuchFehler(
            "Adressbuch wurde seit dem Laden geändert und nicht überschrieben; "
            "Standard nicht gespeichert (Oberfläche neu starten)"
        )
    try:
        text = roh.decode("utf-8")
        daten = json.loads(text)
        buch = pruefe_adressbuch(daten, stand)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AdressbuchFehler(f"Adressbuch kein gültiges JSON: {pfad}") from None
    except AdressbuchFehler as fehler:
        raise AdressbuchFehler(f"Adressbuch {pfad}: {fehler}") from None
    unbekannt = [n for n in wahl if n not in buch.eintraege]
    if unbekannt:
        raise AdressbuchFehler(f"Standard nicht gespeichert: unbekannter Name {unbekannt}")
    if wahl == buch.standard:
        return stand
    liste = json.dumps(list(wahl), ensure_ascii=False)
    anfang, ende, letztes = _wertbereich_standard(text)
    if anfang is None or ende is None:
        neu = f'{text[:letztes]},\n  "standard": {liste}{text[letztes:]}'
    else:
        neu = text[:anfang] + liste + text[ende:]
    try:
        neue_daten = json.loads(neu)
        geprueft = pruefe_adressbuch(neue_daten)
    except (json.JSONDecodeError, AdressbuchFehler):
        raise AdressbuchFehler("Standard nicht gespeichert: Ergebnis wäre ungültig") from None
    if _ohne_standard(neue_daten) != _ohne_standard(daten) or geprueft.standard != wahl:
        raise AdressbuchFehler("Standard nicht gespeichert: Ergebnis wäre unerwartet verändert")
    neue_bytes = neu.encode("utf-8")
    _schreibe_atomar(pfad, neue_bytes, erwartet_sha256=stand)
    return hashlib.sha256(neue_bytes).hexdigest()


def _schreibe_atomar(pfad: Path, inhalt: bytes, *, erwartet_sha256: str) -> None:
    """Schreibt ``inhalt`` über eine temporäre Datei im selben Ordner und ersetzt ``pfad``.

    Ein symbolischer Link wird vorab aufgelöst: Der Link bleibt erhalten, sein Ziel wird ersetzt.
    Besitzer und ACLs der Datei bleiben nicht erhalten (nur die Dateirechte werden kopiert).
    """
    pfad = pfad.resolve()
    temp: str | None = None
    try:
        deskriptor, temp = tempfile.mkstemp(dir=pfad.parent, prefix=f".{pfad.name}.", suffix=".tmp")
        with os.fdopen(deskriptor, "wb") as datei:
            datei.write(inhalt)
            datei.flush()
            os.fsync(datei.fileno())
        with contextlib.suppress(OSError):
            shutil.copymode(pfad, temp)
        if hashlib.sha256(pfad.read_bytes()).hexdigest() != erwartet_sha256:
            raise AdressbuchFehler(
                "Adressbuch wurde während des Speicherns geändert und nicht überschrieben"
            )
        os.replace(temp, pfad)
        temp = None
    except OSError as fehler:
        raise AdressbuchFehler(
            f"Standard nicht gespeichert: Datei nicht schreibbar: {pfad}: {_os_grund(fehler)}"
        ) from None
    finally:
        if temp is not None:
            with contextlib.suppress(OSError):
                os.unlink(temp)
