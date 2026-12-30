"""Nachweis, dass ein mit ``ScanEx`` gestarteter Scan wirklich gelaufen ist (M5).

Ob ``ScanEx`` bis zum Scanende blockiert oder sofort zurückkehrt, ist am Gerät **unbekannt**.
Kehrt es sofort zurück und meldet PSV zunächst noch „gestoppt“, wäre das kein Scanende: Der Scan
(und mit ihm ein aktiver Generator) liefe erst danach an. Bis zum Nachweis gilt der Anlauf deshalb
als **offen**; das Recht auf ``Stop`` bleibt so lange erhalten. Das gilt auch, wenn ``ScanEx`` mit
einem Fehler oder durch Strg+C endet: Der Scan kann trotzdem angenommen sein.

Nachweis (eines genügt):

* Der Zustand war einmal ``SCANNT``. Danach gibt es keine Verzögerung.
* Der Zustand wurde nie aktiv gesehen (``ScanEx`` blockierte bis zum Ende oder der Scan war kürzer
  als ein Abfragetakt), aber die Messdatei ist nicht leer und bleibt bei „gestoppt“ über die
  Beruhigungszeit ``ruhe_s`` gleich groß. Die Datei allein genügt nicht: PSV könnte sie schon beim
  Start anlegen.

Beide Zeiten sind **unbelegte Annahmen**, am Gerät zu prüfen.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Final

from ldv_automation.geraet.schnittstelle import GeraeteZustand, Messgeraet, Scanabschluss

SCAN_RUHE_S: Final = 2.0
"""Standard der Beruhigungszeit in s: vier Abfragetakte (``poll_s`` 0,5 s), **unbelegte Annahme**.

Zu kurz: Ein Scan, der nach dem Anlegen der Datei erst später anläuft, gilt zu früh als fertig.
Zu lang: Jede Messung mit blockierendem ``ScanEx`` dauert um diese Zeit länger.
"""


def sekunden_text(wert_s: float, stellen: int | None = None) -> str:
    """Zeit für Meldungen mit Dezimalkomma („12,5 s“); ohne ``stellen`` wie ``:g``."""
    text = f"{wert_s:g}" if stellen is None else f"{wert_s:.{stellen}f}"
    return text.replace(".", ",") + " s"


def dateigroesse(pfad: Path) -> int | None:
    """Größe der Datei in Byte; ``None``: fehlt oder nicht lesbar."""
    try:
        return pfad.stat().st_size if pfad.is_file() else None
    except OSError:
        return None


def bestaetige_scanende(geraet: Messgeraet) -> bool:
    """Gibt das Stop-Recht des Geräts zurück; ``False``: Es ist doch nicht gestoppt."""
    return not isinstance(geraet, Scanabschluss) or geraet.bestaetige_scanende()


class ScanAnlauf:
    """Zustand des Anlaufs eines Scans (gehört der Steuerung, benutzt auch vom Nachlauf).

    Wird **vor** ``ScanEx`` angelegt; :meth:`beginne` setzt die Frist nach dessen Ende neu.

    Parameters
    ----------
    groesse_b : callable
        Liefert die Größe der Messdatei in Byte (``None``: keine Datei).
    zeit_s : callable
        Monotone Uhr in s.
    frist_s : float
        So lange darf das Gerät nach ``ScanEx`` ohne Nachweis „gestoppt“ melden, in s. Zeiten mit
        einem anderen Zustand (z. B. Autofokus) zählen nicht. Taucht die Messdatei auf, beginnt
        die Frist **einmal** neu.
    ruhe_s : float
        Beruhigungszeit der Messdatei in s.
    """

    def __init__(
        self,
        groesse_b: Callable[[], int | None],
        zeit_s: Callable[[], float],
        frist_s: float,
        ruhe_s: float = SCAN_RUHE_S,
    ) -> None:
        self._groesse_b = groesse_b
        self._zeit_s = zeit_s
        self._frist_s = frist_s
        self._ruhe_s = ruhe_s
        self._groesse: int | None = None  # letzte Größe (> 0) bei „gestoppt“
        self._ruhe_seit_s = 0.0
        self._geprueft_s = 0.0
        self._datei_gesehen = False
        self._ruhe_ab_rueckkehr = False
        self.zustand: GeraeteZustand | None = None  # zuletzt gelesen (None: nicht lesbar)
        self.offen = True
        self.gemeldet = False
        self.beginne()

    def beginne(self) -> None:
        """Startet die Anlauffrist (nach der Rückkehr von ``ScanEx``, auch mit Fehler)."""
        self._beobachtet_s = self._zeit_s()
        self._beginn_s = self._beobachtet_s
        self._bis_s = self._beobachtet_s + self._frist_s
        self._erste_pruefung = True

    def pruefe_datei(self) -> None:
        """Merkt sich die Dateigröße; unmittelbar **vor** jedem Lesen des Zustands.

        Entsteht oder wächst die Datei zwischen Zustand und Dateiprüfung, läuft der Scan gerade
        erst an; ein vorher gelesenes „gestoppt“ wäre dann kein Scanende.
        """
        if not self.offen:
            return
        groesse = self._groesse_b() or None  # leere Datei: noch kein Ergebnis
        self._geprueft_s = self._zeit_s()
        erste, self._erste_pruefung = self._erste_pruefung, False
        if groesse is not None and not self._datei_gesehen:
            self._datei_gesehen = True
            self._bis_s = max(self._bis_s, self._geprueft_s + self._frist_s)
        if groesse != self._groesse:
            self._groesse, self._ruhe_seit_s = groesse, self._geprueft_s
            self._ruhe_ab_rueckkehr = erste

    def beobachte(self, zustand: GeraeteZustand | None) -> bool:
        """Wertet einen gelesenen Zustand aus; ``True``, wenn er den Scan gerade als aktiv zeigt.

        Nur der Übergang zählt: ``True`` gibt es höchstens einmal, solange der Anlauf offen war.
        """
        if not self.offen:
            return False
        jetzt_s = self._zeit_s()
        if zustand is GeraeteZustand.BESCHAEFTIGT:
            self._bis_s += jetzt_s - self._beobachtet_s  # die Frist zählt nur bei „gestoppt“
        self._beobachtet_s = jetzt_s
        self.zustand = zustand
        if zustand is GeraeteZustand.SCANNT:
            self.offen = False
            return True
        if zustand is not GeraeteZustand.GESTOPPT:
            self._groesse = None  # die Beruhigungszeit beginnt neu
        return False

    @property
    def beruhigt(self) -> bool:
        """``True``: „gestoppt“ und Datei seit ``ruhe_s`` unverändert (Scan lief unbemerkt).

        Der Aufrufer gibt dann mit :func:`bestaetige_scanende` das Stop-Recht zurück und meldet
        das Ergebnis an :meth:`schliesse`.
        """
        return (
            self.offen
            and self.zustand is GeraeteZustand.GESTOPPT
            and self._groesse is not None
            and self._geprueft_s - self._ruhe_seit_s >= self._ruhe_s
        )

    @property
    def ruhe_seit_s(self) -> float | None:
        """Beginn der laufenden Beruhigungszeit (Uhr in s); ``None``: Es läuft keine.

        Ist die Datei seit der ersten Prüfung nach ``ScanEx`` unverändert, zählt dessen Rückkehr:
        Die Prüfung folgt erst bis zu einen Abfragetakt später (die Ruhezeit in :attr:`beruhigt`
        läuft unverändert ab der Prüfung).
        """
        if not self.offen or self.zustand is not GeraeteZustand.GESTOPPT or self._groesse is None:
            return None
        return self._beginn_s if self._ruhe_ab_rueckkehr else self._ruhe_seit_s

    def schliesse(self, *, beendet: bool) -> None:
        """Beendet den Anlauf (``beendet``) oder beginnt die Beruhigungszeit neu."""
        self.offen = not beendet
        self._groesse = None

    @property
    def abgelaufen(self) -> bool:
        """``True``: noch offen, zuletzt nicht aktiv und die Anlauffrist ist vorbei."""
        return (
            self.offen
            and self.zustand is not GeraeteZustand.BESCHAEFTIGT
            and self._zeit_s() >= self._bis_s
        )

    @property
    def fenster_s(self) -> float:
        """Länge der Frist ab der Rückkehr von ``ScanEx`` in s (mit Verlängerungen)."""
        return self._bis_s - self._beginn_s

    @property
    def zustand_text(self) -> str:
        """Zuletzt gelesener Zustand als Klartext."""
        return "nicht lesbar" if self.zustand is None else f"„{self.zustand.value}“"

    @property
    def text(self) -> str:
        """Klartext für Meldung und Protokoll."""
        datei = "Messdatei nicht zur Ruhe gekommen" if self._datei_gesehen else "Messdatei fehlt"
        return (
            f"Scanstart nicht bestätigt nach {sekunden_text(self.fenster_s)}: "
            f"Zustand {self.zustand_text}, {datei}; der Scan könnte noch anlaufen"
        )


__all__ = ["SCAN_RUHE_S", "ScanAnlauf", "bestaetige_scanende", "dateigroesse", "sekunden_text"]
