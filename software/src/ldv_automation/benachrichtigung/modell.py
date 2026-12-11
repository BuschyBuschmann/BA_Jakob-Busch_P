"""Datenmodell der Benachrichtigung (R-025): Anlass, Nachricht, Empfänger, Zustellung.

Nur Standardbibliothek. Der Text einer Nachricht ist bewusst knapp (Plan A6, W3/W4): Messungsname,
Ereignis (fester Kurztext), Uhrzeit und Durchgangsname; **keine** Pfade, Messdaten, PSV-Fehlertexte
oder Fehlerarten. Adressen stehen nie in Texten, Protokollen oder ``repr``.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from types import MappingProxyType

NAME_MAX_ZEICHEN = 200
"""Längster Messungs- bzw. Durchgangsname in der Nachricht (Zeichen; Annahme, keine Vorgabe)."""

AUSNAHMETEXT_MAX_ZEICHEN = 200
"""Längster bereinigter Ausnahmetext eines Kanals im Protokoll (Zeichen; Annahme)."""


class Anlass(Enum):
    """Grund einer Benachrichtigung (R-025, R-019)."""

    MESSUNG_FERTIG = "messung_fertig"
    MESSUNG_FEHLGESCHLAGEN = "messung_fehlgeschlagen"
    MESSUNG_UEBERSPRUNGEN = "messung_uebersprungen"
    MESSUNG_ABGEBROCHEN = "messung_abgebrochen"
    PAUSENPUNKT = "pausenpunkt"
    DURCHGANG_FERTIG = "durchgang_fertig"
    DURCHGANG_ABGEBROCHEN = "durchgang_abgebrochen"
    GERAET_UNKLAR = "geraet_unklar"
    TEST = "test"


KURZTEXTE: Mapping[Anlass, str] = MappingProxyType(
    {
        Anlass.MESSUNG_FERTIG: "Messung fertig",
        Anlass.MESSUNG_FEHLGESCHLAGEN: "Messung fehlgeschlagen, Durchgang wartet auf Entscheidung",
        Anlass.MESSUNG_UEBERSPRUNGEN: "Messung fehlgeschlagen und übersprungen",
        Anlass.MESSUNG_ABGEBROCHEN: "Messung abgebrochen, Durchgang beendet",
        Anlass.PAUSENPUNKT: "Pausenpunkt erreicht, Durchgang wartet auf Bestätigung",
        Anlass.DURCHGANG_FERTIG: "Durchgang abgeschlossen",
        Anlass.DURCHGANG_ABGEBROCHEN: "Durchgang abgebrochen",
        Anlass.GERAET_UNKLAR: "Gerätezustand unklar, PSV am Gerät prüfen",
        Anlass.TEST: "Testnachricht",
    }
)
"""Feste Kurztexte je Anlass (kein freier Text, keine Fehlerart, kein Pfad)."""

_ZEILENENDEN_UND_STEUERZEICHEN = re.compile(r"\s+")
_EMAIL = re.compile(r"[^\s@<>\"']+@[^\s@<>\"']+")
_URL = re.compile(r"(?:[A-Za-z][A-Za-z0-9+.-]*://|www\.)\S+")
_TOKEN = re.compile(r"(?<![A-Za-z0-9_\-])[A-Za-z0-9_\-+/=]{24,}(?![A-Za-z0-9_\-])")


def bereinige_name(text: str, *, max_zeichen: int = NAME_MAX_ZEICHEN) -> str:
    """Befreit einen Namen von Steuerzeichen und Zeilenumbrüchen und kürzt ihn.

    Steuer-, Format- und Trennzeichen (Unicode-Kategorien ``C*``, ``Zl``, ``Zp``) werden zu
    einem Leerzeichen, Leerraum wird zusammengezogen (kein Einschleusen von Kopfzeilen oder
    Zeilen in den Betreff bzw. Text).

    Parameters
    ----------
    text : str
        Roher Name (Messungs- oder Durchgangsname).
    max_zeichen : int
        Höchstlänge in Zeichen (Standard :data:`NAME_MAX_ZEICHEN`).

    Returns
    -------
    str
        Bereinigter Name, höchstens ``max_zeichen`` Zeichen lang.
    """
    ohne = "".join(
        " " if unicodedata.category(z) in ("Zl", "Zp") or unicodedata.category(z)[0] == "C" else z
        for z in text
    )
    ohne = _ZEILENENDEN_UND_STEUERZEICHEN.sub(" ", ohne).strip()
    return ohne[:max_zeichen]


def bereinige_ausnahmetext(
    text: str, geheimnisse: tuple[str, ...] = (), *, max_zeichen: int = AUSNAHMETEXT_MAX_ZEICHEN
) -> str:
    """Macht den Text einer Ausnahme eines Kanals logfähig.

    Maskiert E-Mail-Adressen, URLs, lange zufällig wirkende Zeichenketten (Token) sowie die
    übergebenen ``geheimnisse`` (z. B. die Kennung des Empfängers, ohne Beachtung der Groß-/
    Kleinschreibung), entfernt Steuerzeichen und kürzt.

    Parameters
    ----------
    text : str
        Rohtext der Ausnahme.
    geheimnisse : tuple of str
        Weitere Zeichenketten, die nie im Log stehen dürfen.
    max_zeichen : int
        Höchstlänge in Zeichen.

    Returns
    -------
    str
        Bereinigter Text.
    """
    maskiert = text
    for geheimnis in geheimnisse:
        if geheimnis:
            maskiert = re.sub(re.escape(geheimnis), "<maskiert>", maskiert, flags=re.IGNORECASE)
    maskiert = _URL.sub("<url>", maskiert)
    maskiert = _EMAIL.sub("<adresse>", maskiert)
    maskiert = _TOKEN.sub("<geheim>", maskiert)
    return bereinige_name(maskiert, max_zeichen=max_zeichen)


@dataclass(frozen=True, kw_only=True)
class Nachricht:
    """Eine Benachrichtigung (ohne Empfänger).

    ``messungsname`` und ``durchgang`` werden beim Anlegen mit :func:`bereinige_name` bereinigt.

    Parameters
    ----------
    anlass : Anlass
        Grund.
    messungsname : str or None
        Name der betroffenen Messung (``None``: keine, z. B. Durchgang, Pausenpunkt, Test).
    durchgang : str
        Name des Durchgangs (leer erlaubt).
    zeitpunkt : datetime
        Zeitpunkt des Ereignisses (zeitzonenbehaftet, lokal; ``Uhr.jetzt()``).
    """

    anlass: Anlass
    messungsname: str | None
    durchgang: str
    zeitpunkt: datetime

    def __post_init__(self) -> None:
        if self.zeitpunkt.tzinfo is None:
            raise ValueError("Nachricht: Zeitpunkt muss zeitzonenbehaftet sein")
        if self.messungsname is not None:
            object.__setattr__(self, "messungsname", bereinige_name(self.messungsname))
        object.__setattr__(self, "durchgang", bereinige_name(self.durchgang))

    @property
    def betreff(self) -> str:
        """Betreffzeile: Kurztext, bei vorhandenem Messungsnamen mit Name (eine Zeile)."""
        teile = [f"LDV: {KURZTEXTE[self.anlass]}"]
        if self.messungsname:
            teile.append(self.messungsname)
        return bereinige_name(" - ".join(teile))

    @property
    def uhrzeit_text(self) -> str:
        """Lokale Uhrzeit ``JJJJ-MM-TT HH:MM:SS`` mit Abweichung von UTC (z. B. ``+0100``)."""
        return self.zeitpunkt.strftime("%Y-%m-%d %H:%M:%S %z")

    @property
    def text(self) -> str:
        """Text: Ereignis, Messung (falls vorhanden), Durchgang (falls vorhanden), Uhrzeit."""
        zeilen = [f"Ereignis: {KURZTEXTE[self.anlass]}"]
        if self.messungsname:
            zeilen.append(f"Messung: {self.messungsname}")
        if self.durchgang:
            zeilen.append(f"Durchgang: {self.durchgang}")
        zeilen.append(f"Uhrzeit: {self.uhrzeit_text}")
        return "\n".join(zeilen) + "\n"


@dataclass(frozen=True)
class Empfaenger:
    """Ein Empfänger mit Namen und Kennungen (Adressen) je Kanal.

    Die Kennungen stehen nie in ``repr``/``str``.

    Parameters
    ----------
    name : str
        Name im Adressbuch (z. B. ``"Daniel"``).
    kennungen : mapping
        Kanalname -> Kennung (z. B. ``{"outlook": "name@example.invalid"}``).
    """

    name: str
    kennungen: Mapping[str, str] = field(repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "kennungen", MappingProxyType(dict(self.kennungen)))

    def __repr__(self) -> str:
        return f"Empfaenger(name={self.name!r}, kanaele={tuple(sorted(self.kennungen))!r})"

    def __hash__(self) -> int:
        return hash(self.name)


class ZustellStatus(Enum):
    """Ergebnis einer Zustellung. ``UEBERGEBEN`` heißt nur: an den Kanal übergeben."""

    UEBERGEBEN = "uebergeben"
    FEHLER = "fehler"
    ZEITLIMIT = "zeitlimit"
    VERWORFEN = "verworfen"


@dataclass(frozen=True, kw_only=True)
class Zustellung:
    """Ergebnis eines Versandversuchs je Nachricht, Empfänger und Kanal (ohne Adresse).

    Parameters
    ----------
    nummer : int
        Laufende Nummer der Nachricht in der Sitzung (alle Zustellungen einer Nachricht teilen sie).
    anlass : Anlass
        Anlass der Nachricht.
    kanal : str
        Kanalname.
    empfaenger : str
        Empfängername (nie die Adresse).
    status : ZustellStatus
        Ergebnis.
    zeitpunkt : datetime
        Zeitpunkt des Ergebnisses (``uhr.jetzt()``).
    dauer_s : float
        Dauer des Versuchs in s (0 bei ``VERWORFEN``).
    detail : str
        Bereinigter Grund (leer bei ``UEBERGEBEN``).
    """

    nummer: int
    anlass: Anlass
    kanal: str
    empfaenger: str
    status: ZustellStatus
    zeitpunkt: datetime
    dauer_s: float = 0.0
    detail: str = ""

    def text(self) -> str:
        """Eine Zeile für Ereignisse und Meldungen (Wortwahl: „übergeben“, nicht „zugestellt“)."""
        was = {
            ZustellStatus.UEBERGEBEN: "an {kanal} übergeben",
            ZustellStatus.FEHLER: "Übergabe an {kanal} fehlgeschlagen",
            ZustellStatus.ZEITLIMIT: "Übergabe an {kanal}: Frist überschritten",
            ZustellStatus.VERWORFEN: "für {kanal} verworfen",
        }[self.status].format(kanal=self.kanal)
        text = f"Benachrichtigung '{KURZTEXTE[self.anlass]}' an {self.empfaenger}: {was}"
        return f"{text} ({self.detail})" if self.detail else text

    def als_dict(self) -> dict[str, object]:
        """Felder für ``SitzungsEreignis.daten`` und das Ereignisprotokoll (ohne Adresse)."""
        return {
            "nummer": self.nummer,
            "anlass": self.anlass.value,
            "kanal": self.kanal,
            "empfaenger": self.empfaenger,
            "status": self.status.value,
            "dauer_s": round(self.dauer_s, 3),
            "detail": self.detail,
        }
