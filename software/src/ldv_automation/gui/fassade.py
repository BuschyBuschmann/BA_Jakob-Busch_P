"""Schnittstelle der Oberfläche zur Sitzung (Qt-frei).

Die Oberfläche spricht ausschließlich mit diesen Methoden der Sitzungsfassade
(:class:`ldv_automation.sitzung.Sitzung` erfüllt das Protokoll strukturell). Tests setzen
eine Attrappe ein, die ``Zustandsbild``-Attrappen liefert und Befehle aufzeichnet.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol, runtime_checkable
from uuid import UUID

from ldv_automation.domaene import Eintrag
from ldv_automation.gui.einstellungen_modell import ErgebnisBild, LesungBild
from ldv_automation.sitzung import (
    NICHT_UEBERGEBEN,
    AnregungsAuftrag,
    BenachrichtigungsBild,
    Betriebsart,
    Fehlerentscheidung,
    ProzessLeser,
    ProzessStand,
    SitzungsEreignis,
    Voraussetzung,
    Zustandsbild,
    Zustellung,
    _NichtUebergeben,
)


class SitzungsFassade(Protocol):
    """Von der Oberfläche benutzte Befehle und Abfragen der Sitzung."""

    def zustandsbild(self) -> Zustandsbild:
        """Aktuelles Zustandsbild."""

    def hole_ereignisse(self) -> list[SitzungsEreignis]:
        """Ereignisse seit dem letzten Abholen."""

    def einfuegen(self, position: int, eintrag: Eintrag) -> None:
        """Eintrag einfügen."""

    def bearbeiten(self, eintrag_id: UUID, **aenderungen: object) -> Eintrag:
        """Wartenden Eintrag ändern."""

    def entfernen(self, eintrag_id: UUID) -> Eintrag:
        """Wartenden Eintrag entfernen."""

    def verschieben(self, eintrag_id: UUID, neue_position: int) -> None:
        """Wartenden Eintrag verschieben."""

    def speichere_warteschlange(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        """Warteschlange speichern."""

    def lade_warteschlange(self, pfad: Path) -> tuple[str, ...]:
        """Warteschlange laden (ersetzt die aktuelle)."""

    def setze_messdaten_wurzel(self, pfad: Path) -> None:
        """Messdaten-Ordner setzen."""

    def messen_voraussetzungen(self) -> tuple[Voraussetzung, ...]:
        """Voraussetzungen für ``MESSEN``."""

    def setze_betriebsart(self, neu: Betriebsart) -> None:
        """Betriebsart wechseln."""

    def verbinde(self) -> None:
        """Mit dem Gerät verbinden."""

    def trenne(self) -> None:
        """Verbindung trennen."""

    def psv_prozess_pruefung(self) -> tuple[ProzessLeser, str] | None:
        """Leser und Prozessname der PSV-Prozessprüfung (R-002); ``None``: keine Prüfung.

        Die Oberfläche führt sie im Hintergrund aus und übergibt das Ergebnis an :meth:`starte`.
        """

    def starte(
        self,
        name: str,
        *,
        messen_bestaetigt: bool = False,
        erwartete_betriebsart: Betriebsart | None = None,
        erwartete_kennung: str | None = None,
        bei_fehler_ueberspringen: bool = False,
        psv_prozesse: ProzessStand | _NichtUebergeben | None = NICHT_UEBERGEBEN,
        amplitudengrenze_v: float | None = None,
    ) -> None:
        """Durchgang starten (auch aus ``BEENDET``), gebunden an den Schnappschuss.

        ``psv_prozesse``: Ergebnis der Prozessprüfung vom Klick (kein erneutes Lesen). Drei
        Fälle: weggelassen (``NICHT_UEBERGEBEN``) = die Sitzung prüft selbst, wie im Skript;
        ``None`` = „nicht geprüft“ (kein Protokollfeld, keine Warnung); ein ``ProzessStand`` =
        dieses Ergebnis wird übernommen.

        ``amplitudengrenze_v``: Eingabe des Startdialogs in V (nur ``MESSEN``); ``None`` = keine
        Anregung vorgesehen, ein aktiver Generator verweigert dann den Scan.
        """

    def setze_standard_zeitlimit(self, zeitlimit_s: float) -> None:
        """Standard-Zeitlimit in s setzen."""

    def setze_einstellungen(self, messdaten_wurzel: Path, standard_zeitlimit_s: float) -> None:
        """Ordner und Standard-Zeitlimit gemeinsam übernehmen (``EinstellungsFehler``)."""

    def pausiere(self) -> None:
        """Pause anfordern."""

    def setze_fort(self) -> None:
        """Fortsetzen."""

    def brich_ab(self) -> None:
        """Durchgang abbrechen."""

    def bestaetige(self) -> None:
        """Pausenpunkt bestätigen."""

    def entscheide(self, entscheidung: Fehlerentscheidung) -> None:
        """Fehlerentscheidung senden."""

    def zuruecksetzen(self) -> None:
        """Alle Einträge auf wartend zurücksetzen (nur in ``BEREIT``/``BEENDET``)."""

    def quittiere(self) -> None:
        """Beendeten Durchgang quittieren (``BEENDET -> BEREIT``)."""


@runtime_checkable
class EinstellungenKern(Protocol):
    """Von der Seite „Einstellungen“ (R-090, M6) benutzte Befehle der Sitzung (M4).

    :class:`ldv_automation.sitzung.Sitzung` erfüllt das Protokoll strukturell. Geschrieben wird
    nur über :meth:`setze_geraete_einstellungen` (Prüfung auf ``GESTOPPT`` im Geräte-Thread).
    """

    def zustandsbild(self) -> Zustandsbild:
        """Aktuelles Zustandsbild."""

    def setze_geraete_einstellungen(self, soll: Mapping[str, object]) -> int:
        """PSV-Einstellungen setzen, zurücklesen, vergleichen; Nummer der Anfrage."""

    def einstellungs_ergebnis(self) -> ErgebnisBild | None:
        """Ergebnis der letzten Anfrage (``None``: keine)."""


@runtime_checkable
class EinstellungenLeser(Protocol):
    """Optionale Lese-, ``.set``- und Sperrabfragen der Seite (Backend-Lücke, Rückfrage M6).

    Fehlt das Protokoll an der Sitzung, zeigt die Seite die Felder als „Noch nicht gelesen“ und
    sperrt „Aus PSV zurücklesen“, „.set laden“ und „Als .set speichern“ mit Grund.
    Alle Methoden mit Rückgabe ``int`` sind asynchron wie ``setze_geraete_einstellungen``; das
    Ergebnis steht danach in :meth:`einstellungs_lesung` (gleiche ``anfrage``).
    """

    def lies_geraete_einstellungen(self) -> int:
        """Gesamtstand lesen (ohne zu schreiben); Nummer der Anfrage."""

    def lade_set_datei(self, pfad: Path) -> int:
        """``.set`` laden und den Stand zurücklesen; Nummer der Anfrage."""

    def speichere_set_datei(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        """Aktuellen PSV-Stand als ``.set`` speichern (``ValueError`` bei Fehler)."""

    def einstellungs_lesung(self) -> LesungBild | None:
        """Letzte Lesung (``None``: keine)."""

    def psv_einstellungsdialog_offen(self) -> bool | None:
        """Meldet, ob der Einstellungsdialog in PSV offen ist (``None``: unbekannt)."""


@runtime_checkable
class ProbeSteuerung(Protocol):
    """Von der Anregungsleiste (R-092, M10) benutzte Befehle der Sitzung (M9).

    Die Oberfläche trifft keine Sicherheitsentscheidung: ob die Probe möglich ist, steht in
    ``Zustandsbild.probe_moeglich``; ``probe_start`` läuft in der Sitzung durch alle Sperren.
    """

    def zustandsbild(self) -> Zustandsbild:
        """Aktuelles Zustandsbild (mit ``probe``, ``probe_moeglich``, ``probe_messpunkt``)."""

    def setze_probe_messpunkt(self, nummer: int | None) -> None:
        """Wählt den Messpunkt der Probe (nur Auswahl, kein Gerätezugriff; ``ValueError``)."""

    def probe_start(self, auftrag: AnregungsAuftrag, *, amplitude_max_v: float | None) -> int:
        """Probe-Anregung starten; Nummer des Befehls (``ValueError`` ohne Ruhe/Verbindung).

        ``amplitude_max_v``: Pflichteingabe des Nutzers in V (S-40); ohne sie gesperrt.
        """

    def probe_stopp(self) -> int:
        """Probe-Anregung stoppen (jederzeit); Nummer des Befehls."""


@runtime_checkable
class BenachrichtigungsKern(Protocol):
    """Von Chip, Dialog und Startdialog benutzte Befehle der Benachrichtigung (A6-2, ADR-040).

    :class:`ldv_automation.sitzung.Sitzung` erfüllt das Protokoll strukturell. Fehlt es an der
    Sitzung (z. B. Attrappe), zeigt der Chip „nicht eingerichtet“. Kein Befehl blockiert: Die
    Wahl wirkt nur auf die Sitzung, die Testnachricht wird eingereiht (``warte=False``), nur
    :meth:`speichere_standard_empfaenger` schreibt (Namen, nie Adressen) und nur auf Klick.
    """

    def benachrichtigung_bild(self) -> BenachrichtigungsBild:
        """Aktuelles Bild der Benachrichtigung (nur Namen)."""

    def waehle_empfaenger(self, *namen: str) -> None:
        """Wählt die Empfänger dieser Sitzung (``ValueError`` bei unbekanntem Namen)."""

    def waehle_standard_empfaenger(self) -> None:
        """Wählt die Standardempfänger."""

    def waehle_keine_empfaenger(self) -> None:
        """Wählt niemanden."""

    def sende_testnachricht(self, *, warte: bool = True) -> tuple[Zustellung, ...]:
        """Reiht eine Testnachricht ein (``ValueError`` ohne Empfänger)."""

    def speichere_standard_empfaenger(self) -> None:
        """Speichert die gewählten Namen als Standard (``ValueError`` bei Fehler)."""

    def schliesse_benachrichtigung(self, timeout_s: float | None = None) -> int:
        """Wartet höchstens ``frist_s`` auf offene Nachrichten; Zahl der nicht übergebenen."""
