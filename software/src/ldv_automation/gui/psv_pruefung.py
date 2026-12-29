"""Prüfung laufender PSV-Prozesse im Hintergrund beim Klick auf „Start“ (R-002, #11).

Qt-frei. Die Prüfung darf die Oberfläche nicht einfrieren (``tasklist`` braucht bis zu
:data:`ldv_automation.psv_prozesse.TASKLIST_TIMEOUT_S`); sie läuft deshalb als Auftrag in einem
eigenen Prozess (:mod:`ldv_automation.hintergrund`, ADR-022, nie ein Qt-Thread). Das Ergebnis ist
**nur eine Warnung** (R-002): Jeder Fehler, jede Zeitüberschreitung und jeder Startfehler des
Auftrags führt zum Ergebnis „nicht lesbar“ (:attr:`ProzessStand.lesbar` ``False``), das dieselbe
Warnung wie bisher erzeugt. Nie entsteht daraus eine Sperre und nie „0 Prozesse“.
Der Auftrag liest nur die Prozessliste; er greift nicht auf das Gerät zu.
"""

from __future__ import annotations

import time
from collections.abc import Callable

from ldv_automation.hintergrund import Auftrag, Ausfuehrer
from ldv_automation.sitzung import ProzessLeser, ProzessStand, pruefe_psv_job

PSV_PRUEFUNG_FRIST_S = 8.0
"""GUI-Gesamtfrist der Prüfung (s, Nutzerentscheid Q-11-2): knapp über der Zeitgrenze von
``tasklist`` (5 s) plus Prozessstart. Danach gilt die Prüfung als „nicht rechtzeitig“."""

PSV_PRUEFUNG_TAKT_MS = 50
"""Abfragetakt des Ergebnisses (ms), nicht blockierend (``Auftrag.fertig``)."""

PSV_PRUEFUNG_TEXT = "Prüfe PSV-Prozesse …"
"""Statuszeile während der Prüfung (Nutzerentscheid Q-11-3)."""


def _nicht_lesbar(prozessname: str, grund: str) -> ProzessStand:
    return ProzessStand(prozessname=prozessname, lesbar=False, grund=grund)


class PsvPruefung:
    """Eine laufende Hintergrundprüfung der PSV-Prozesse.

    Parameters
    ----------
    ausfuehrer : Ausfuehrer
        Startet den Auftrag (``ProzessAusfuehrer``; Tests ``DirektAusfuehrer`` o. Ä.).
    leser : ProzessLeser
        Leser der Prozessliste (im Betrieb :func:`ldv_automation.psv_prozesse.lies_prozessliste`).
    prozessname : str
        Gesuchter Bildname.
    frist_s : float or None
        Gesamtfrist in s (Standard :data:`PSV_PRUEFUNG_FRIST_S`, zur Laufzeit gelesen).
    uhr : callable
        Monotone Uhr in s.
    """

    def __init__(
        self,
        ausfuehrer: Ausfuehrer,
        leser: ProzessLeser,
        prozessname: str,
        *,
        frist_s: float | None = None,
        uhr: Callable[[], float] = time.monotonic,
    ) -> None:
        self._name = prozessname
        self._uhr = uhr
        self._ende = uhr() + (PSV_PRUEFUNG_FRIST_S if frist_s is None else frist_s)
        self._auftrag: Auftrag | None = None
        self._stand: ProzessStand | None = None
        try:
            self._auftrag = ausfuehrer.starte(pruefe_psv_job, leser, prozessname)
        except Exception:  # Prozessstart/Pickle: nie die Messung stören, aber nicht verschweigen
            self._stand = _nicht_lesbar(prozessname, "Prüfung nicht startbar")

    def abfrage(self) -> ProzessStand | None:
        """Nicht blockierend: das Ergebnis, sobald es vorliegt, sonst ``None`` (läuft noch).

        Nach Ablauf der Frist wird der Auftrag beendet und „nicht rechtzeitig“ geliefert; ein
        Fehler des Auftrags wird zu „Prüfung fehlgeschlagen“. Wirft nie. Ein einmal geliefertes
        Ergebnis bleibt gleich.
        """
        if self._stand is not None:
            return self._stand
        auftrag = self._auftrag
        if auftrag is None:  # nur nach abbrechen()
            return _nicht_lesbar(self._name, "Prüfung abgebrochen")
        try:
            if auftrag.fertig():
                ergebnis = auftrag.ergebnis()
                if isinstance(ergebnis, ProzessStand):
                    self._stand = ergebnis
                else:
                    self._stand = _nicht_lesbar(self._name, "Prüfung fehlgeschlagen")
            elif self._uhr() >= self._ende:
                auftrag.abbrechen()
                self._stand = _nicht_lesbar(self._name, "Prüfung nicht rechtzeitig")
        except Exception:  # AuftragFehler, AuftragAbgebrochen, Pipe-Fehler
            self._stand = _nicht_lesbar(self._name, "Prüfung fehlgeschlagen")
        return self._stand

    def abbrechen(self) -> None:
        """Beendet den Auftrag sofort (Fenster schließt); kein Ergebnis mehr."""
        auftrag, self._auftrag = self._auftrag, None
        if auftrag is not None:
            try:
                auftrag.abbrechen()
            except Exception:  # Aufräumen darf das Schließen nie stören
                return
