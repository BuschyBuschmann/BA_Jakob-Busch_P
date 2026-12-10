"""Austauschbares Fehlerverhalten der Ablaufsteuerung (R-019, O1 beantwortet in N6).

Wie die Software auf eine fehlgeschlagene Messung reagiert, legt das Kästchen „bei Fehler
überspringen“ fest (Betreuertermin N6, 03.12.). Ohne Haken gilt
:class:`PausierenUndNachfragen`: Der Durchgang hält an, keine weitere Messung startet, und
der Nutzer entscheidet zwischen Wiederholen, Überspringen und Abbrechen. Mit Haken gilt
:class:`UeberspringenBeiFehler`: Die fehlerhafte Messung wird übersprungen und die nächste
startet; die Arten in :data:`IMMER_ANHALTEN` halten den Durchgang trotzdem an.

Eine andere Strategie ist eine neue Klasse, die :class:`Fehlerstrategie` erfüllt. Die
Steuerung (``ablauf/steuerung.py``) ändert sich dafür nicht (Plan P2, 2.6).

Eine Strategie kann bewusst nicht automatisch "wiederholen": Ohne Obergrenze könnte das
in einer Endlosschleife enden. Wiederholen ist nur eine Entscheidung des Nutzers.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol, runtime_checkable

from ldv_automation.domaene.eintraege import Messung


class FehlerArt(Enum):
    """Art eines Fehlers einer Messung (Plan P2, 2.6)."""

    VORPRUEFUNG = "vorpruefung"
    """Zieldatei existiert, Einstellungsdatei fehlt, Parameter ungültig (ohne Gerätewirkung)."""
    GERAET_NICHT_BEREIT = "geraet_nicht_bereit"
    """Zustand ≠ gestoppt vor dem Start, also eine fremde Messung oder Aktivität."""
    GERAET = "geraet"
    """Fehler der Messsoftware bzw. COM-Ausnahme."""
    VERWEIGERT = "verweigert"
    """Operation wurde verweigert (Whitelist, Messfreigabe, vorhandene Datei)."""
    ABWEICHUNG = "abweichung"
    """Zurückgelesener Wert weicht vom Sollwert ab (z. B. eingerastete Bandbreite)."""
    ZEITLIMIT = "zeitlimit"
    """Zeitlimit der Messung überschritten; die eigene Messung wurde gestoppt."""
    KEINE_DATEI = "keine_datei"
    """Nach dem Scan existiert die Zieldatei nicht."""
    GERAET_UNKLAR = "geraet_unklar"
    """``Stop`` greift nicht in der Frist; Zustand des Geräts unklar."""
    ABGLEICH = "abgleich"
    """Prüfung des Abgleichstatus vor der Messung nicht bestanden (R-003b, Modus
    ``verweigern``); läuft nach ``Settings.Load``, also mit Gerätewirkung, kein Scan."""


@dataclass(frozen=True, kw_only=True)
class FehlerEreignis:
    """Beschreibung eines Fehlers für die Strategie.

    Parameters
    ----------
    art : FehlerArt
        Fehlerart.
    text : str
        Beschreibung für Nutzer und Protokoll.
    messung : Messung
        Die betroffene Messung (eingefrorene Kopie).
    gestartet : bool
        ``True``, wenn der Scan bereits gestartet wurde.
    """

    art: FehlerArt
    text: str
    messung: Messung
    gestartet: bool


class FehlerReaktion(Enum):
    """Antwort einer Strategie."""

    ANHALTEN_UND_FRAGEN = "anhalten_und_fragen"
    UEBERSPRINGEN = "ueberspringen"
    ABBRECHEN = "abbrechen"


IMMER_ANHALTEN: frozenset[FehlerArt] = frozenset(
    {
        FehlerArt.GERAET_UNKLAR,
        FehlerArt.GERAET_NICHT_BEREIT,
        FehlerArt.VERWEIGERT,
        FehlerArt.ABWEICHUNG,
        FehlerArt.ABGLEICH,
    }
)
"""Fehlerarten, bei denen nie automatisch weitergemessen wird (Sicherheit).

``GERAET_UNKLAR`` (Gerätehänger, unklarer Zustand), ``GERAET_NICHT_BEREIT`` (fremde Aktivität am
Gerät), ``VERWEIGERT`` (Whitelist, Messfreigabe, Sperre), ``ABWEICHUNG`` (zurückgelesener Wert
weicht ab) und ``ABGLEICH`` (Verweigerung des Abgleichs) sind keine gewöhnlichen Messfehler:
Dort entscheidet immer der Nutzer. Übersprungen wird nur bei ``VORPRUEFUNG``, ``GERAET``,
``ZEITLIMIT`` und ``KEINE_DATEI``."""


@runtime_checkable
class Fehlerstrategie(Protocol):
    """Entscheidet, wie der Durchgang nach einem Fehler weitergeht."""

    @property
    def bezeichnung(self) -> str:
        """Name für Protokollfeld ``fehlerstrategie`` und Statuszeile."""
        ...

    def entscheide(self, ereignis: FehlerEreignis) -> FehlerReaktion:
        """Liefert die Reaktion auf ``ereignis``."""
        ...


class PausierenUndNachfragen:
    """Strategie ohne Haken (R-019, O1/N6): immer anhalten und den Nutzer fragen.

    Der Nutzer wählt danach Wiederholen, Überspringen oder Durchgang abbrechen. Die Einstellung
    steht in :attr:`bezeichnung` und damit im Messprotokoll.
    """

    @property
    def bezeichnung(self) -> str:
        """``"PausierenUndNachfragen (R-019, bei Fehler überspringen: aus)"``."""
        return "PausierenUndNachfragen (R-019, bei Fehler überspringen: aus)"

    def entscheide(self, ereignis: FehlerEreignis) -> FehlerReaktion:
        """Gibt immer :attr:`FehlerReaktion.ANHALTEN_UND_FRAGEN` zurück."""
        return FehlerReaktion.ANHALTEN_UND_FRAGEN


class UeberspringenBeiFehler:
    """Strategie mit Haken „bei Fehler überspringen“ (R-019, O1/N6).

    Gewöhnliche Messfehler (alle Arten außer :data:`IMMER_ANHALTEN`) führen zu
    :attr:`FehlerReaktion.UEBERSPRINGEN`: Die Messung steht als übersprungen im Protokoll, die
    nächste startet. Alle Arten in :data:`IMMER_ANHALTEN` führen wie ohne Haken zu
    :attr:`FehlerReaktion.ANHALTEN_UND_FRAGEN`.
    """

    @property
    def bezeichnung(self) -> str:
        """``"UeberspringenBeiFehler (R-019, bei Fehler überspringen: an)"``."""
        return "UeberspringenBeiFehler (R-019, bei Fehler überspringen: an)"

    def entscheide(self, ereignis: FehlerEreignis) -> FehlerReaktion:
        """Überspringen, außer bei den Arten in :data:`IMMER_ANHALTEN`."""
        if ereignis.art in IMMER_ANHALTEN:
            return FehlerReaktion.ANHALTEN_UND_FRAGEN
        return FehlerReaktion.UEBERSPRINGEN
