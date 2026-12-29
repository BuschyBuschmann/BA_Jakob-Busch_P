"""Erkennung laufender PSV-Prozesse (R-002, Paket B3a).

Vor dem Start eines Durchgangs wird gezählt, wie viele Prozesse mit dem konfigurierten
Prozessnamen laufen (Standard :data:`STANDARD_PROZESSNAME`). Laufen mehrere, warnt die Software
und schreibt die Prozess-IDs in das Messprotokoll; der Start bleibt immer möglich (nur
Warnung, nie Sperre).

Die Prozessliste kommt über einen austauschbaren **Leser** (:data:`ProzessLeser`). Der echte
Leser :func:`lies_prozessliste` ruft nur lesend das Windows-Bordmittel ``tasklist`` auf (keine
Abhängigkeit, kein Zugriff auf die PSV); Tests geben eine Attrappe. Das Paket ist Qt-frei und
importiert nichts aus dem übrigen Paket.

Fail-closed: Kann die Liste nicht gelesen werden (kein Windows, ``tasklist`` fehlt,
Zeitüberschreitung, nicht auswertbare Ausgabe), steht das Ergebnis als **nicht lesbar** da
(:attr:`ProzessStand.lesbar` ``False`` mit kurzem Grund); es wird nie „0 Prozesse“ behauptet, und
nichts löst eine Ausnahme aus.
Das Protokoll enthält nur den konfigurierten Prozessnamen und Zahlen (PIDs), keine Pfade und
keine Benutzernamen.
"""

from __future__ import annotations

import csv
import io
import ntpath
import os
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

STANDARD_PROZESSNAME = "PSV.exe"
"""Standard des Prozessnamens: Bildname ``PSV.exe`` aus den Erkundungsberichten des Messrechners
(``in_progress/versuche/erkundung``, Schritt „Läuft PSV (Prozessliste)?“, Lauf 2026-11-02/23);
am Messrechner über ``psv_prozessname`` in der Konfigurationsdatei anpassbar."""

TASKLIST_TIMEOUT_S = 5.0
"""Obergrenze für den Aufruf von ``tasklist`` (s); Überschreitung gilt als „nicht lesbar“."""

ProzessEintrag = tuple[str, int]
"""Ein Prozess der Liste: ``(Bildname, PID)``."""

ProzessLeser = Callable[[], Sequence[ProzessEintrag]]
"""Liefert die laufenden Prozesse; wirft :class:`ProzessListeFehler`, wenn die Liste nicht
lesbar ist."""


class ProzessListeFehler(RuntimeError):  # noqa: N818  (fachlicher Name)
    """Die Prozessliste ist nicht lesbar (Text ohne Pfade und Benutzernamen)."""


def parse_tasklist_csv(text: str) -> list[ProzessEintrag]:
    """Liest die Ausgabe von ``tasklist /FO CSV /NH`` (Spalten Bildname, PID, ...).

    Raises
    ------
    ProzessListeFehler
        Wenn keine einzige Zeile mit Bildname und ganzzahliger PID > 0 gefunden wird (ein laufendes
        Windows hat immer Prozesse; eine leere oder fremde Ausgabe ist kein Ergebnis „0“).
    """
    eintraege: list[ProzessEintrag] = []
    for zeile in csv.reader(io.StringIO(text)):
        if len(zeile) < 2:
            continue
        name, pid_text = zeile[0].strip(), zeile[1].strip()
        if name and pid_text.isascii() and pid_text.isdigit() and int(pid_text) > 0:
            eintraege.append((name, int(pid_text)))
    if not eintraege:
        raise ProzessListeFehler("Ausgabe von tasklist nicht auswertbar")
    return eintraege


def _ist_windows() -> bool:
    return sys.platform == "win32"


def tasklist_pfad() -> str:
    """Absoluter Pfad von ``tasklist.exe`` im System32-Ordner von SystemRoot (Rückfall C:/Windows).

    Windows legt Umgebungsvariablen in ``os.environ`` großgeschrieben ab.
    Kein Suchpfad-Aufruf: Eine Datei gleichen Namens im Arbeitsverzeichnis startet nie.
    """
    wurzel = os.environ.get("SYSTEMROOT") or "C:\\Windows"
    return ntpath.join(wurzel, "System32", "tasklist.exe")


def lies_prozessliste() -> list[ProzessEintrag]:
    """Echter Leser: ``tasklist /FO CSV /NH`` (nur lesend, ohne Shell, mit Zeitgrenze).

    Raises
    ------
    ProzessListeFehler
        Außerhalb von Windows, wenn ``tasklist`` fehlt, fehlschlägt, die Zeitgrenze
        überschreitet oder die Ausgabe nicht auswertbar ist.
    """
    if not _ist_windows():
        raise ProzessListeFehler("Prozessliste nur unter Windows lesbar")
    try:
        lauf = subprocess.run(
            [tasklist_pfad(), "/FO", "CSV", "/NH"],  # feste Argumente, keine Shell
            capture_output=True,
            timeout=TASKLIST_TIMEOUT_S,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise ProzessListeFehler("tasklist antwortet nicht rechtzeitig") from None
    except OSError:
        raise ProzessListeFehler("tasklist nicht aufrufbar") from None
    if lauf.returncode != 0:
        raise ProzessListeFehler(f"tasklist endete mit Code {lauf.returncode}")
    return parse_tasklist_csv(lauf.stdout.decode("utf-8", errors="replace"))


@dataclass(frozen=True, kw_only=True)
class ProzessStand:
    """Ergebnis einer Abfrage der laufenden PSV-Prozesse.

    Parameters
    ----------
    prozessname : str
        Gesuchter Bildname (konfiguriert); der Vergleich ignoriert Groß-/Kleinschreibung.
    pids : tuple of int
        Prozess-IDs der gefundenen Prozesse, aufsteigend; leer, wenn ``lesbar`` ``False`` ist.
    lesbar : bool
        ``False``: Die Prozessliste war nicht lesbar; ``pids`` ist dann **nicht** „keine
        Prozesse“, sondern unbekannt.
    grund : str
        Kurzer Grund bei ``lesbar == False`` (ohne Pfade und Benutzernamen), sonst leer.
    """

    prozessname: str
    pids: tuple[int, ...] = ()
    lesbar: bool = True
    grund: str = ""

    @property
    def anzahl(self) -> int:
        """Anzahl der gefundenen Prozesse (bei nicht lesbarer Liste 0, siehe ``lesbar``)."""
        return len(self.pids)

    def warntext(self) -> str | None:
        """Warntext für Dialog, Hinweisband und Protokoll; ``None`` ohne Anlass.

        Eine Warnung gibt es bei mehr als einem Prozess und bei nicht lesbarer Liste. Bei
        **keinem** gefundenen Prozess gibt es einen milden Hinweis auf den konfigurierten Namen
        (Zusatz auf Wunsch des Nutzers, im Lastenheft R-002 nicht definiert); bei genau einem
        Prozess keine Meldung.
        """
        if not self.lesbar:
            return (
                f"PSV-Prozessliste nicht lesbar ({self.grund}). "
                "Ob mehrere PSV-Prozesse laufen, ist unbekannt. Der Start bleibt möglich."
            )
        if not self.pids:
            return (
                f"Kein Prozess „{self.prozessname}“ gefunden. Prozessname in der Konfiguration "
                "(psv_prozessname) prüfen. Der Start bleibt möglich."
            )
        if len(self.pids) > 1:
            return (
                f"Es laufen {len(self.pids)} PSV-Prozesse (PIDs "
                f"{', '.join(str(p) for p in self.pids)}). Bei mehreren Prozessen ist nicht "
                "gesichert, welcher die Messung ausführt. Der Start bleibt möglich."
            )
        return None

    def protokoll(self) -> dict[str, object]:
        """Feld ``psv_prozesse`` des Messprotokolls (nur Name und Zahlen)."""
        return {
            "prozessname": self.prozessname,
            "pids": list(self.pids),
            "lesbar": self.lesbar,
            "grund": self.grund or None,
        }


def pruefe_psv_prozesse(leser: ProzessLeser, prozessname: str) -> ProzessStand:
    """Zählt die Prozesse mit dem Bildnamen ``prozessname``; wirft nie.

    Jeder Fehler des Lesers wird zu ``lesbar=False`` (fail-closed): Eine Abfrage darf die
    Messung weder blockieren noch zum Absturz bringen. Der Grund nennt bei fremden Ausnahmen nur
    den Typ, nie deren Text (könnte Pfade oder Benutzernamen enthalten).
    """
    try:
        eintraege = list(leser())
    except ProzessListeFehler as fehler:
        return ProzessStand(prozessname=prozessname, lesbar=False, grund=str(fehler))
    except Exception as fehler:  # Attrappe oder Betriebssystem: nie die Messung stören
        return ProzessStand(
            prozessname=prozessname,
            lesbar=False,
            grund=f"Abfrage fehlgeschlagen ({type(fehler).__name__})",
        )
    gesucht = prozessname.casefold()
    pids = sorted({pid for name, pid in eintraege if name.casefold() == gesucht})
    return ProzessStand(prozessname=prozessname, pids=tuple(pids))


def pruefe_psv_job(leser: ProzessLeser, prozessname: str) -> ProzessStand:
    """Auftrag für den Hintergrundprozess der Oberfläche (R-002, #11): wie die Prüfung, wirft nie.

    Funktion auf Modulebene mit picklebaren Argumenten (``hintergrund``); der echte Leser
    :func:`lies_prozessliste` ist picklebar, das Ergebnis :class:`ProzessStand` ebenso. Der Job
    liest nur die Prozessliste und greift nie auf das Gerät zu.
    """
    return pruefe_psv_prozesse(leser, prozessname)
