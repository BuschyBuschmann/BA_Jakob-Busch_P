"""Einträge der Warteschlange: Messungen und Pausenpunkte.

Beide Eintragsarten sind unveränderliche Datenklassen. Eine "Änderung" erzeugt eine neue
Instanz (``dataclasses.replace``), die Warteschlange tauscht sie unter ihrer Sperre aus.
Die Ablaufsteuerung arbeitet dadurch automatisch mit einer eingefrorenen Kopie der
Messdefinition (Plan P2, 2.4).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import Enum
from types import MappingProxyType
from typing import TypeAlias
from uuid import UUID, uuid4

from ldv_automation.domaene.dateiname import pruefe_dateiname
from ldv_automation.domaene.parameter import ParameterWert, pruefe_messparameter


class MessungZustand(Enum):
    """Zustand einer Messung (Plan P2, 2.1)."""

    WARTEND = "wartend"
    LAEUFT = "laeuft"
    FERTIG = "fertig"
    FEHLER = "fehler"
    ABGEBROCHEN = "abgebrochen"


class PausenpunktZustand(Enum):
    """Zustand eines Pausenpunkts (Plan P2, 2.2)."""

    WARTEND = "wartend"
    ERREICHT = "erreicht"
    ERLEDIGT = "erledigt"


_MESSUNG_UEBERGAENGE: Mapping[MessungZustand, frozenset[MessungZustand]] = {
    MessungZustand.WARTEND: frozenset({MessungZustand.LAEUFT}),
    MessungZustand.LAEUFT: frozenset(
        {MessungZustand.FERTIG, MessungZustand.FEHLER, MessungZustand.ABGEBROCHEN}
    ),
    # Wiederholen nach Fehler (Fehlerentscheidung); erhöht den Versuchszähler.
    MessungZustand.FEHLER: frozenset({MessungZustand.WARTEND}),
    MessungZustand.FERTIG: frozenset(),
    MessungZustand.ABGEBROCHEN: frozenset(),
}

_PAUSENPUNKT_UEBERGAENGE: Mapping[PausenpunktZustand, frozenset[PausenpunktZustand]] = {
    PausenpunktZustand.WARTEND: frozenset({PausenpunktZustand.ERREICHT}),
    # ERREICHT -> WARTEND: Rücksetzen, wenn der Durchgang am Pausenpunkt abgebrochen wird
    # (nicht gestartete Einträge bleiben WARTEND, Plan P2, 2.1).
    PausenpunktZustand.ERREICHT: frozenset(
        {PausenpunktZustand.ERLEDIGT, PausenpunktZustand.WARTEND}
    ),
    PausenpunktZustand.ERLEDIGT: frozenset(),
}


def _kurz(wert: object) -> str:
    """Kurzdarstellung für Fehlermeldungen (begrenzt, auch bei riesigen Ganzzahlen)."""
    text = repr(wert)
    return text if len(text) <= 30 else text[:27] + "..."


def pruefe_unicode(text: str, bezeichnung: str) -> None:
    """Weist Text ab, der sich nicht als UTF-8 schreiben lässt (einzelne Surrogate).

    Sonst scheitert erst das Schreiben des Protokolls, wenn die Messung schon gelaufen ist.

    Raises
    ------
    ValueError
        Meldung nennt ``bezeichnung`` und den Text als ASCII-Darstellung.
    """
    if not isinstance(text, str):
        raise ValueError(f"{bezeichnung}: muss Text sein, erhalten {type(text).__name__}")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{bezeichnung}: ungültiges Unicode in {ascii(text)[:80]}") from None


@dataclass(frozen=True, kw_only=True)
class Messung:
    """Definition und Zustand einer Messung.

    Parameters
    ----------
    name : str
        Anzeigename (nicht leer); bildet keinen Dateinamen (R-026).
    einstellungsdatei : str or None
        Pfad der in PSV vorbereiteten Einstellungsdatei (``.set``). Wird als Text
        gespeichert und hier nicht auf Existenz geprüft (Vorprüfung im Ablauf). ``None``
        (R-091, ADR-036): keine ``.set``; die Messung lädt nichts, Anfangszustand ist der
        aktuelle PSV-Stand (z. B. nach ``setze_einstellungen``).
    parameter : mapping
        Gegenüber der Einstellungsdatei geänderte Parameter (Schlüssel aus
        :data:`ldv_automation.domaene.parameter.KATALOG`). Zusätzlich die Anregung im Messweg des
        Skripts (``generator.amplitude_v``, ``generator.offset_v``, optional
        ``generator.signalform``, ``generator.einschwingzeit_s``; Katalog
        :data:`ldv_automation.domaene.parameter.ANREGUNGSKATALOG`, ADR-051). Werden beim Anlegen
        geprüft und normalisiert; das Ergebnis ist schreibgeschützt.
    zeitlimit_s : float or None
        Zeitlimit dieser Messung in s (Ganzzahlen werden zu ``float``); ``None`` bedeutet
        globales Zeitlimit.
    notiz : str
        Freitext.
    id : uuid.UUID
        Eindeutige Kennung (Standard: neue UUID4).
    zustand : MessungZustand
        Aktueller Zustand.
    versuch : int
        Versuchszähler, beginnt bei 1; steigt bei "Wiederholen".
    dateiname : str or None
        Frei gewählter Dateiname ohne Endung (R-026); ``None``: Standardname
        ``JJJJ-MM-TT_Messergebnis``. Wird beim Anlegen geprüft
        (:func:`ldv_automation.domaene.dateiname.pruefe_dateiname`); eine Endung ``.svd``
        wird entfernt.

    Raises
    ------
    ValueError
        Bei leerem Namen oder leerem Pfad der Einstellungsdatei (``None`` ist erlaubt),
        Text, der kein gültiges Unicode ist (Name, Notiz, Pfad, Textparameter),
        ungültigem Dateinamen, ungültigem Zeitlimit, ungültigem Versuchszähler oder
        ungültigem Parameter (Meldung nennt Schlüssel und Bereich).
    """

    name: str
    einstellungsdatei: str | None
    parameter: Mapping[str, ParameterWert] = field(default_factory=dict)
    zeitlimit_s: float | None = None
    notiz: str = ""
    id: UUID = field(default_factory=uuid4)
    zustand: MessungZustand = MessungZustand.WARTEND
    versuch: int = 1
    dateiname: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError(f"Messung: Name muss nicht leerer Text sein, erhalten {self.name!r}")
        pruefe_unicode(self.name, "Messung: name")
        if self.einstellungsdatei is not None and (
            not isinstance(self.einstellungsdatei, str) or not self.einstellungsdatei.strip()
        ):
            raise ValueError(
                f"Messung '{self.name}': Einstellungsdatei muss nicht leerer Text oder None sein"
            )
        if not isinstance(self.notiz, str):
            raise ValueError(f"Messung '{self.name}': notiz muss Text sein")
        pruefe_unicode(self.notiz, f"Messung '{self.name}': notiz")
        if self.einstellungsdatei is not None:
            pruefe_unicode(self.einstellungsdatei, f"Messung '{self.name}': einstellungsdatei")
        if self.dateiname is not None:
            try:
                object.__setattr__(self, "dateiname", pruefe_dateiname(self.dateiname))
            except ValueError as fehler:
                raise ValueError(f"Messung '{self.name}': {fehler}") from None
        if not isinstance(self.id, UUID):
            raise ValueError(f"Messung '{self.name}': id muss eine UUID sein")
        if not isinstance(self.zustand, MessungZustand):
            raise ValueError(f"Messung '{self.name}': zustand muss MessungZustand sein")
        if type(self.versuch) is not int or self.versuch < 1:
            raise ValueError(
                f"Messung '{self.name}': versuch muss eine Ganzzahl ≥ 1 sein, "
                f"erhalten {self.versuch!r}"
            )
        if self.zeitlimit_s is not None:
            limit = self.zeitlimit_s
            try:
                ok = (
                    not isinstance(limit, bool)
                    and isinstance(limit, int | float)
                    and math.isfinite(limit)
                    and limit > 0
                )
                zahl = float(limit) if ok else 0.0
            except OverflowError:
                ok = False
            if not ok:
                raise ValueError(
                    f"Messung '{self.name}': zeitlimit_s muss eine endliche Zahl > 0 oder "
                    f"None sein, erhalten {_kurz(limit)}"
                )
            object.__setattr__(self, "zeitlimit_s", zahl)
        geprueft = pruefe_messparameter(self.parameter)
        for schluessel, wert in geprueft.items():
            if isinstance(wert, str):  # z. B. generator.signalform
                pruefe_unicode(wert, f"Messung '{self.name}': {schluessel}")
        object.__setattr__(self, "parameter", MappingProxyType(geprueft))

    @property
    def bearbeitbar(self) -> bool:
        """``True``, solange die Messung noch nicht gestartet wurde (``WARTEND``)."""
        return self.zustand is MessungZustand.WARTEND

    def mit_zustand(self, neu: MessungZustand) -> Messung:
        """Gibt eine Kopie im neuen Zustand zurück.

        Raises
        ------
        ValueError
            Wenn der Übergang nicht erlaubt ist.
        """
        if not isinstance(neu, MessungZustand) or neu not in _MESSUNG_UEBERGAENGE[self.zustand]:
            name = neu.name if isinstance(neu, Enum) else repr(neu)
            raise ValueError(
                f"Messung '{self.name}': Übergang {self.zustand.name} -> {name} nicht erlaubt"
            )
        wiederholung = self.zustand is MessungZustand.FEHLER
        return replace(
            self, zustand=neu, versuch=self.versuch + 1 if wiederholung else self.versuch
        )


def wiederholung_text(versuch: int) -> str:
    """„Wiederholung k“ für ``versuch`` > 1 (k = versuch - 1), sonst leer.

    Der Zähler ``versuch`` zählt jeden Lauf einer Messung mit; ab dem zweiten heißt er in
    Anzeige und Meldungen „Wiederholung“ (Dateisuffix ``_v<versuch>`` bleibt, nie überschreiben).
    """
    return f"Wiederholung {versuch - 1}" if versuch > 1 else ""


@dataclass(frozen=True, kw_only=True)
class Pausenpunkt:
    """Pausenpunkt: Der Durchgang hält hier an, bis der Nutzer bestätigt (R-017).

    Parameters
    ----------
    text : str
        Hinweistext für den Nutzer (nicht leer).
    id : uuid.UUID
        Eindeutige Kennung.
    zustand : PausenpunktZustand
        Aktueller Zustand.
    """

    text: str
    id: UUID = field(default_factory=uuid4)
    zustand: PausenpunktZustand = PausenpunktZustand.WARTEND

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError(
                f"Pausenpunkt: Text muss nicht leerer Text sein, erhalten {self.text!r}"
            )
        pruefe_unicode(self.text, "Pausenpunkt: text")
        if not isinstance(self.id, UUID):
            raise ValueError("Pausenpunkt: id muss eine UUID sein")
        if not isinstance(self.zustand, PausenpunktZustand):
            raise ValueError("Pausenpunkt: zustand muss PausenpunktZustand sein")

    @property
    def bearbeitbar(self) -> bool:
        """``True``, solange der Pausenpunkt nicht erreicht wurde (``WARTEND``)."""
        return self.zustand is PausenpunktZustand.WARTEND

    def mit_zustand(self, neu: PausenpunktZustand) -> Pausenpunkt:
        """Gibt eine Kopie im neuen Zustand zurück.

        Raises
        ------
        ValueError
            Wenn der Übergang nicht erlaubt ist.
        """
        if (
            not isinstance(neu, PausenpunktZustand)
            or neu not in _PAUSENPUNKT_UEBERGAENGE[self.zustand]
        ):
            name = neu.name if isinstance(neu, Enum) else repr(neu)
            raise ValueError(
                f"Pausenpunkt '{self.text}': Übergang {self.zustand.name} -> {name} nicht erlaubt"
            )
        return replace(self, zustand=neu)


Eintrag: TypeAlias = Messung | Pausenpunkt
"""Ein Element der Warteschlange."""
