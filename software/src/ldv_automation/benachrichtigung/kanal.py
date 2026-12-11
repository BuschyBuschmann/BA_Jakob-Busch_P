"""Kanäle der Benachrichtigung: Protokoll und Attrappe im Speicher (R-025).

Ein Kanal übergibt eine Nachricht an einen Empfänger. :meth:`Kanal.sende` darf blockieren oder
scheitern; der :class:`~.benachrichtiger.Benachrichtiger` ruft es nie im Geräte-Thread auf,
sondern in einem eigenen Thread mit Frist. Ein weiterer Kanal (z. B. Webex, W2 offen) braucht nur
dieses Protokoll.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, runtime_checkable

from ldv_automation.benachrichtigung.modell import Empfaenger, Nachricht


class ZustellFehler(Exception):  # noqa: N818  (fachlicher Name)
    """Ein Kanal konnte die Nachricht nicht übergeben (Text darf keine Adresse enthalten)."""


@runtime_checkable
class Kanal(Protocol):
    """Versandkanal (z. B. Outlook, später Webex)."""

    @property
    def name(self) -> str:
        """Kanalname; Schlüssel in ``Empfaenger.kennungen``."""
        ...

    def sende(self, nachricht: Nachricht, empfaenger: Empfaenger) -> None:
        """Übergibt die Nachricht an den Kanal.

        Raises
        ------
        ZustellFehler
            Wenn die Übergabe scheitert. Andere Ausnahmen behandelt der Benachrichtiger wie
            ``ZustellFehler`` (Text bereinigt).
        """
        ...


class AttrappenModus(Enum):
    """Verhalten der :class:`MailAttrappe`."""

    OK = "ok"
    FEHLER = "fehler"
    HAENGT = "haengt"
    LANGSAM = "langsam"


@dataclass(frozen=True)
class Gesendet:
    """Eine von der Attrappe angenommene Nachricht (nur Tests; enthält die Kennung)."""

    nachricht: Nachricht
    empfaenger: str
    kennung: str


class MailAttrappe:
    """Kanal ohne Außenwirkung: merkt Nachrichten im Speicher (Tests, Probebetrieb).

    Parameters
    ----------
    name : str
        Kanalname (Schlüssel der Kennungen im Adressbuch).
    modus : AttrappenModus
        ``OK``: nimmt an; ``FEHLER``: wirft :class:`ZustellFehler`; ``HAENGT``: blockiert, bis
        :meth:`gib_frei` gerufen wird (danach wie ``OK``); ``LANGSAM``: wartet ``verzoegerung_s``.
    verzoegerung_s : float
        Wartezeit im Modus ``LANGSAM`` in s.
    fehlertext : str
        Text des Fehlers im Modus ``FEHLER`` (Tests prüfen damit die Maskierung).
    """

    def __init__(
        self,
        name: str = "attrappe",
        *,
        modus: AttrappenModus = AttrappenModus.OK,
        verzoegerung_s: float = 0.0,
        fehlertext: str = "Attrappe: simulierter Fehler",
    ) -> None:
        self._name = name
        self.modus = modus
        self.verzoegerung_s = verzoegerung_s
        self.fehlertext = fehlertext
        self._sperre = threading.Lock()
        self._gesendet: list[Gesendet] = []
        self._freigabe = threading.Event()
        self._aufrufe = 0
        self.aufruf_beginn = threading.Event()  # gesetzt, sobald ein Aufruf begonnen hat

    @property
    def name(self) -> str:
        """Kanalname."""
        return self._name

    @property
    def gesendet(self) -> tuple[Gesendet, ...]:
        """Angenommene Nachrichten in Reihenfolge."""
        with self._sperre:
            return tuple(self._gesendet)

    @property
    def aufrufe(self) -> int:
        """Anzahl der Aufrufe von :meth:`sende` (auch fehlgeschlagene und hängende)."""
        with self._sperre:
            return self._aufrufe

    def gib_frei(self) -> None:
        """Löst hängende Aufrufe (Modus ``HAENGT``) und lässt weitere ohne Warten durch."""
        self._freigabe.set()

    def sende(self, nachricht: Nachricht, empfaenger: Empfaenger) -> None:
        """Nimmt die Nachricht gemäß Modus an, verzögert, lässt sie scheitern oder hängen."""
        with self._sperre:
            self._aufrufe += 1
        self.aufruf_beginn.set()
        modus = self.modus
        if modus is AttrappenModus.FEHLER:
            raise ZustellFehler(self.fehlertext)
        if modus is AttrappenModus.HAENGT:
            self._freigabe.wait()
        elif modus is AttrappenModus.LANGSAM:
            time.sleep(self.verzoegerung_s)
        kennung = empfaenger.kennungen.get(self._name)
        if kennung is None:
            raise ZustellFehler("keine Kennung für diesen Kanal im Adressbuch")
        with self._sperre:
            self._gesendet.append(Gesendet(nachricht, empfaenger.name, kennung))
