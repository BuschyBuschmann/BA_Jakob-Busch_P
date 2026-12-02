"""Gegenseitige Sperre zwischen Oberfläche und Skript (SK-2, ADR-Vorschlag „Betriebssperre“).

Auf demselben Rechner darf immer nur **ein** Prozess mit der **echten PSV** verbunden sein:
entweder die Oberfläche oder ein Skript (:mod:`ldv_automation.skript`). Wer sich verbindet, nimmt
vorher die Sperre; wer sie nicht bekommt, verbindet sich nicht. Die Oberfläche zeigt eine fremde
Sperre als „Gesperrt“ und deaktiviert ihre Bedienelemente (Zustandsbild-Feld ``sperre``).

Die Sperre gilt **nur für die echte PSV** (Nutzerentscheidung 2026-12-01): Verbindungen zum
Simulator, in der Oberfläche wie im Skript, nehmen und prüfen sie nicht und stören sich nicht
(``Sitzung(sperre_pflicht=...)``, :func:`ldv_automation.zusammenbau.braucht_sperre`). Ist die
PSV-Sperre gehalten, verwaist oder unklar, verbindet weder Skript noch Oberfläche mit der PSV; auch
der Wechsel von einer Simulator- in eine PSV-Betriebsart wird dann abgelehnt.

Mechanismus (Alternativen im ADR-Vorschlag)
-------------------------------------------
Eine **Sperrdatei** wird mit einer **Dateisperre des Betriebssystems** belegt (POSIX:
``fcntl.flock``, Windows: ``msvcrt.locking`` auf einem Byte weit hinter dem Dateiinhalt, damit
andere Prozesse den Inhalt lesen können). Das Betriebssystem gibt die Sperre frei, wenn der
Prozess endet, auch bei Absturz; damit gilt „Sperre belegt“ nur, solange der Halter wirklich
lebt (keine PID-Wiederverwendung, keine Zeitschätzung). Zusätzlich steht im Dateiinhalt, wer die
Sperre hält (Art, Prozess-ID, Zeitpunkt, Skriptpfad, Rechner) und ob sie ordnungsgemäß freigegeben
wurde:

* ``"zustand": "gehalten"`` wird beim Nehmen geschrieben, ``"frei"`` bei der Freigabe.
* Lässt sich die Dateisperre nehmen, der Inhalt sagt aber noch ``"gehalten"``, ist der Halter
  **ohne Freigabe beendet** (Absturz, Prozess beendet): die Sperre ist **verwaist**. Sie wird nie
  stillschweigend übernommen (fail-closed): Verbinden schlägt mit klarer Meldung fehl, bis ein
  Mensch sie gezielt aufhebt (:meth:`Betriebssperre.hebe_verwaiste_auf`,
  ``python -m ldv_automation sperre --aufheben``). Eine lebende Sperre lässt sich nicht aufheben.
* Ist die Sperrdatei nicht lesbar oder nicht anlegbar, gilt die Sperre als **unklar** und
  blockiert ebenfalls (fail-closed).

Ort der Datei: :func:`standard_pfad`, im Benutzerordner (Windows ``%LOCALAPPDATA%``), **nicht** im
Messdaten-Ordner. Der Messdaten-Ordner ist je Prozess verschieden einstellbar (Oberfläche:
Einstellungen, Skript: Pflichtargument) und kann auf einem Netzlaufwerk liegen; die Sperre muss
aber für alle Prozesse am selben Gerät an derselben Stelle liegen. Grenze: Zwei Windows-Konten
am selben Rechner sehen verschiedene Benutzerordner und damit verschiedene Sperren (Annahme:
am Messrechner arbeitet ein Nutzer).

Die Sperre schützt gegen **Versehen** (zwei Wege gleichzeitig), nicht gegen böswilliges Umgehen:
Wer Python-Code ausführt, kann auch ohne diese Sperre auf das Gerät zugreifen.

Dieses Modul nutzt nur die Standardbibliothek.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

SPERRDATEI_NAME = "betrieb.sperre"
"""Dateiname der Sperrdatei."""

ART_OBERFLAECHE = "oberflaeche"
"""Halterart der Oberfläche."""

ART_SKRIPT = "skript"
"""Halterart eines Skripts."""

INHALT_BYTES = 2048
"""Feste Größe des Dateiinhalts (mit Leerzeichen aufgefüllt): Der Inhalt wird mit einem einzigen
Schreibzugriff ersetzt, ein lesender Prozess sieht nie einen halb geschriebenen Zustand."""

NEHMEN_VERSUCHE = 3
"""Versuche, die Dateisperre zu nehmen, bevor sie als belegt gilt (kurze Prüfzugriffe anderer
Prozesse halten sie für Mikrosekunden)."""

NEHMEN_PAUSE_S = 0.02
"""Pause zwischen zwei Versuchen in s."""

_BINAER = getattr(os, "O_BINARY", 0)  # nur Windows: keine Zeilenumwandlung im Dateiinhalt

_ZUSTAND_GEHALTEN = "gehalten"
_ZUSTAND_FREI = "frei"


class SperrZustand(StrEnum):
    """Zustand der Betriebssperre aus Sicht eines Prozesses."""

    FREI = "frei"
    EIGENE = "eigene"
    FREMD = "fremd"
    VERWAIST = "verwaist"
    UNKLAR = "unklar"


@dataclass(frozen=True, kw_only=True)
class SperrHalter:
    """Wer die Sperre hält bzw. zuletzt hielt.

    Parameters
    ----------
    art : str
        :data:`ART_OBERFLAECHE` oder :data:`ART_SKRIPT`.
    pid : int
        Prozess-ID.
    seit : str
        Zeitpunkt, an dem die Sperre genommen wurde (ISO 8601, lokale Zeit mit Zone).
    skript : str or None
        Pfad des Skripts (nur bei ``art == "skript"``; ``None``, wenn nicht ermittelbar).
    rechner : str
        Rechnername.
    """

    art: str
    pid: int
    seit: str
    skript: str | None = None
    rechner: str = ""

    def beschreibung(self) -> str:
        """Kurzbeschreibung für Meldungen, z. B. ``Skript (PID 4711, seit …, Pfad)``."""
        wer = "Skript" if self.art == ART_SKRIPT else "Oberfläche"
        teile = [f"PID {self.pid}", f"seit {self.seit}"]
        if self.art == ART_SKRIPT:
            teile.append(self.skript if self.skript else "Skriptpfad unbekannt")
        return f"{wer} ({', '.join(teile)})"

    def als_dict(self) -> dict[str, object]:
        """Felder für die Sperrdatei."""
        return {
            "art": self.art,
            "pid": self.pid,
            "seit": self.seit,
            "skript": self.skript,
            "rechner": self.rechner,
        }


def _halter_aus(daten: Mapping[str, object]) -> SperrHalter | None:
    """Liest einen Halter aus dem Dateiinhalt; ``None`` bei unvollständigen Angaben."""
    art, pid, seit = daten.get("art"), daten.get("pid"), daten.get("seit")
    if not isinstance(art, str) or isinstance(pid, bool) or not isinstance(pid, int):
        return None
    if not isinstance(seit, str):
        return None
    skript = daten.get("skript")
    rechner = daten.get("rechner")
    return SperrHalter(
        art=art,
        pid=pid,
        seit=seit,
        skript=skript if isinstance(skript, str) else None,
        rechner=rechner if isinstance(rechner, str) else "",
    )


AUFHEBEN_BEFEHL = "python -m ldv_automation sperre --aufheben"
"""Befehl, der eine verwaiste Sperre gezielt aufhebt (nennt die Meldung)."""


@dataclass(frozen=True, kw_only=True)
class SperrStand:
    """Zustand der Sperre mit Halter und Grund.

    ``gesperrt`` ist ``True``, wenn ein Verbinden **nicht** erlaubt ist (fremd, verwaist,
    unklar); bei ``FREI`` und ``EIGENE`` ist es erlaubt.
    """

    zustand: SperrZustand
    halter: SperrHalter | None = None
    grund: str = ""

    @property
    def gesperrt(self) -> bool:
        """``True``, wenn der Prozess sich nicht verbinden darf."""
        return self.zustand in (SperrZustand.FREMD, SperrZustand.VERWAIST, SperrZustand.UNKLAR)

    def text(self) -> str:
        """Klare Meldung, wer die Sperre hält und was zu tun ist."""
        h = self.halter
        z = self.zustand
        if z is SperrZustand.FREI:
            return "Keine Sperre gehalten."
        if z is SperrZustand.EIGENE:
            return "Sperre von diesem Prozess gehalten."
        if z is SperrZustand.FREMD:
            if h is None:
                return (
                    "Gesperrt: Ein anderer Prozess hält die Sperre (Halter nicht lesbar). "
                    "Das Gerät wird dort benutzt."
                )
            if h.art == ART_SKRIPT:
                return (
                    f"Gesperrt: Skript läuft – {h.beschreibung()}. Die Sperre endet mit dem Skript."
                )
            return (
                f"Gesperrt: Die Oberfläche ist verbunden – {h.beschreibung()}. "
                "Die Sperre endet mit dem Trennen."
            )
        if z is SperrZustand.VERWAIST:
            wer = h.beschreibung() if h is not None else "unbekannter Halter"
            return (
                f"Gesperrt: verwaiste Sperre – {wer} hat die Sperre nicht freigegeben "
                f"(Absturz, hart beendet oder Gerätezustand beim Beenden unklar; der Prozess "
                f"läuft nicht mehr). Prüfen, dass die PSV "
                f"in einem bekannten Zustand ist, dann gezielt aufheben: {AUFHEBEN_BEFEHL}"
            )
        return (
            f"Gesperrt: Sperre nicht prüfbar ({self.grund}). Im Zweifel bleibt das Gerät gesperrt."
        )


class SperreBelegt(ValueError):  # noqa: N818  (fachlicher Name)
    """Die Sperre ist nicht zu bekommen; ``stand`` nennt Halter und Grund."""

    def __init__(self, stand: SperrStand) -> None:
        super().__init__(stand.text())
        self.stand = stand


def standard_pfad(umgebung: Mapping[str, str] | None = None, plattform: str | None = None) -> Path:
    r"""Standardort der Sperrdatei im Benutzerordner (nicht im Messdaten-Ordner).

    Parameters
    ----------
    umgebung : mapping or None
        Umgebungsvariablen (Standard: ``os.environ``).
    plattform : str or None
        ``sys.platform`` (Standard: aktuelle Plattform).

    Returns
    -------
    pathlib.Path
        Windows: ``%LOCALAPPDATA%\\ldv_automation\\betrieb.sperre`` (ohne die Variable
        ``<Benutzerordner>\\AppData\\Local``); sonst ``$XDG_STATE_HOME/ldv_automation`` bzw.
        ``~/.local/state/ldv_automation``.
    """
    env = os.environ if umgebung is None else umgebung
    system = sys.platform if plattform is None else plattform
    if system == "win32":
        basis = Path(env.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        basis = Path(env.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    return basis / "ldv_automation" / SPERRDATEI_NAME


# --- Dateisperre des Betriebssystems ---------------------------------------------------------

if sys.platform == "win32":  # pragma: no cover - Windows-Zweig, unter Linux nicht ausführbar
    import msvcrt

    _BEREICH_OFFSET = 1 << 20  # ein Byte weit hinter dem Inhalt: Lesen bleibt für alle möglich

    def _nimm(fd: int) -> bool:
        os.lseek(fd, _BEREICH_OFFSET, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
        return True

    def _loese(fd: int) -> None:
        os.lseek(fd, _BEREICH_OFFSET, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _nimm(fd: int) -> bool:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:  # EWOULDBLOCK/EAGAIN: belegt; jeder andere Fehler gilt ebenso als belegt
            return False
        return True

    def _loese(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _lies_fd(fd: int) -> dict[str, object] | None:
    """Inhalt der Sperrdatei als Objekt; ``None``, wenn leer oder nicht auswertbar."""
    os.lseek(fd, 0, os.SEEK_SET)
    roh = os.read(fd, INHALT_BYTES)
    return _parse(roh)


def _parse(roh: bytes) -> dict[str, object] | None:
    text = roh.decode("utf-8", errors="replace").strip()
    if not text:
        return None
    try:
        daten = json.loads(text)
    except ValueError:
        return None
    return daten if isinstance(daten, dict) else None


def _schreibe_fd(fd: int, daten: Mapping[str, object]) -> None:
    """Ersetzt den Inhalt mit einem einzigen Schreibzugriff (feste Länge, aufgefüllt)."""
    text = json.dumps(daten, ensure_ascii=False)
    roh = text.encode("utf-8")
    if len(roh) > INHALT_BYTES:  # langer Skriptpfad: Pfad kürzen, nicht den Halter verlieren
        kuerzer = dict(daten)
        pfad = kuerzer.get("skript")
        if isinstance(pfad, str):
            kuerzer["skript"] = "…" + pfad[-200:]
        roh = json.dumps(kuerzer, ensure_ascii=False).encode("utf-8")[:INHALT_BYTES]
    os.lseek(fd, 0, os.SEEK_SET)
    os.write(fd, roh.ljust(INHALT_BYTES, b" "))


class Betriebssperre:
    """Prozessübergreifende Sperre für die Verbindung zum Gerät (Modul-Docstring).

    Parameters
    ----------
    pfad : pathlib.Path
        Sperrdatei (Standard: :func:`standard_pfad`); das Verzeichnis wird bei Bedarf angelegt.
    art : str
        Halterart, :data:`ART_OBERFLAECHE` oder :data:`ART_SKRIPT`.
    skript : str or None
        Skriptpfad für die Meldung an andere Prozesse (nur bei ``art == "skript"``).
    """

    def __init__(self, pfad: Path, art: str, skript: str | None = None) -> None:
        if art not in (ART_OBERFLAECHE, ART_SKRIPT):
            raise ValueError(f"Betriebssperre: unbekannte Halterart {art!r}")
        self.pfad = pfad
        self.art = art
        self.skript = skript
        self._lock = threading.Lock()
        self._fd: int | None = None
        self._halter: SperrHalter | None = None

    @property
    def haelt(self) -> bool:
        """``True``, wenn dieser Prozess die Sperre über dieses Objekt hält."""
        return self._fd is not None

    @property
    def halter(self) -> SperrHalter | None:
        """Angaben zum eigenen Halten (``None``, wenn nicht gehalten)."""
        return self._halter

    def _eigener_halter(self) -> SperrHalter:
        return SperrHalter(
            art=self.art,
            pid=os.getpid(),
            seit=datetime.now().astimezone().isoformat(timespec="seconds"),
            skript=self.skript if self.art == ART_SKRIPT else None,
            rechner=socket.gethostname(),
        )

    def _lies_pfad(self) -> SperrHalter | None:
        """Halter aus der Datei, ohne die Sperre zu berühren; ``None``, wenn nicht lesbar."""
        try:
            daten = _parse(self.pfad.read_bytes()[:INHALT_BYTES])
        except OSError:
            return None
        return _halter_aus(daten) if daten is not None else None

    def _oeffne(self) -> int:
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        return os.open(self.pfad, os.O_RDWR | os.O_CREAT | _BINAER, 0o644)

    def _nimm_mit_wiederholung(self, fd: int) -> bool:
        for versuch in range(NEHMEN_VERSUCHE):
            if _nimm(fd):
                return True
            if versuch + 1 < NEHMEN_VERSUCHE:
                time.sleep(NEHMEN_PAUSE_S)
        return False

    def halte(self) -> None:
        """Nimmt die Sperre (ohne Wirkung, wenn dieser Prozess sie schon hält).

        Raises
        ------
        SperreBelegt
            Wenn ein anderer Prozess sie hält (``FREMD``), sie verwaist ist (``VERWAIST``) oder
            nicht prüfbar ist (``UNKLAR``); ``stand`` trägt Halter und Grund. Es wird nie eine
            fremde oder verwaiste Sperre übernommen.
        """
        with self._lock:
            if self._fd is not None:
                return
            try:
                fd = self._oeffne()
            except OSError as fehler:
                raise SperreBelegt(
                    SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
                ) from fehler
            if not self._nimm_mit_wiederholung(fd):
                os.close(fd)
                raise SperreBelegt(SperrStand(zustand=SperrZustand.FREMD, halter=self._lies_pfad()))
            try:
                inhalt = _lies_fd(fd)
                if inhalt is not None and inhalt.get("zustand") == _ZUSTAND_GEHALTEN:
                    stand = SperrStand(zustand=SperrZustand.VERWAIST, halter=_halter_aus(inhalt))
                    _loese(fd)
                    os.close(fd)
                    raise SperreBelegt(stand)
                halter = self._eigener_halter()
                _schreibe_fd(fd, {"zustand": _ZUSTAND_GEHALTEN, **halter.als_dict()})
            except OSError as fehler:
                _loese(fd)
                os.close(fd)
                raise SperreBelegt(
                    SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
                ) from fehler
            self._fd = fd
            self._halter = halter

    def gib_frei(self) -> None:
        """Gibt die Sperre geordnet frei (Inhalt ``frei``); ohne Wirkung, wenn nicht gehalten."""
        with self._lock:
            fd = self._fd
            if fd is None:
                return
            self._fd = None
            self._halter = None
            try:
                _schreibe_fd(fd, {"zustand": _ZUSTAND_FREI})
            finally:
                # Auch wenn das Schreiben scheitert: Dateisperre lösen; der Inhalt sagt dann noch
                # „gehalten“, die Sperre gilt als verwaist (fail-closed), nie als frei.
                _loese(fd)
                os.close(fd)

    def pruefe(self) -> SperrStand:
        """Prüft die Sperre, ohne sie zu halten (kurze Dateisperre nur zum Testen).

        Returns
        -------
        SperrStand
            ``EIGENE`` (dieser Prozess hält sie), ``FREI`` (auch ohne Sperrdatei), ``FREMD``,
            ``VERWAIST`` oder ``UNKLAR`` (Datei nicht öffenbar).
        """
        with self._lock:
            if self._fd is not None:
                return SperrStand(zustand=SperrZustand.EIGENE, halter=self._halter)
        if not self.pfad.exists():
            return SperrStand(zustand=SperrZustand.FREI)
        try:
            fd = os.open(self.pfad, os.O_RDWR | _BINAER)
        except OSError as fehler:
            return SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
        try:
            if not _nimm(fd):
                return SperrStand(zustand=SperrZustand.FREMD, halter=self._lies_pfad())
            try:
                inhalt = _lies_fd(fd)
            finally:
                _loese(fd)
            if inhalt is not None and inhalt.get("zustand") == _ZUSTAND_GEHALTEN:
                return SperrStand(zustand=SperrZustand.VERWAIST, halter=_halter_aus(inhalt))
            return SperrStand(zustand=SperrZustand.FREI)
        except OSError as fehler:
            return SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
        finally:
            os.close(fd)

    def hebe_verwaiste_auf(self) -> SperrHalter | None:
        """Hebt eine **verwaiste** Sperre gezielt auf (Inhalt ``frei``).

        Returns
        -------
        SperrHalter or None
            Der bisherige (tote) Halter, soweit lesbar; ``None``, wenn die Sperre gar nicht
            verwaist war (frei: nichts zu tun).

        Raises
        ------
        SperreBelegt
            Wenn die Sperre von einem lebenden Prozess gehalten wird (nicht aufhebbar) oder die
            Datei nicht zugänglich ist. Eine lebende Sperre wird nie überschrieben.
        """
        with self._lock:
            if self._fd is not None:
                raise SperreBelegt(SperrStand(zustand=SperrZustand.EIGENE, halter=self._halter))
        if not self.pfad.exists():
            return None
        try:
            fd = os.open(self.pfad, os.O_RDWR | _BINAER)
        except OSError as fehler:
            raise SperreBelegt(
                SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
            ) from fehler
        try:
            if not _nimm(fd):
                raise SperreBelegt(SperrStand(zustand=SperrZustand.FREMD, halter=self._lies_pfad()))
            try:
                inhalt = _lies_fd(fd)
                if inhalt is None or inhalt.get("zustand") != _ZUSTAND_GEHALTEN:
                    return None
                alt = _halter_aus(inhalt)
                _schreibe_fd(
                    fd,
                    {
                        "zustand": _ZUSTAND_FREI,
                        "aufgehoben_von_pid": os.getpid(),
                        "aufgehoben_um": datetime.now().astimezone().isoformat(timespec="seconds"),
                    },
                )
                return alt
            finally:
                _loese(fd)
        except OSError as fehler:
            raise SperreBelegt(
                SperrStand(zustand=SperrZustand.UNKLAR, grund=f"{self.pfad}: {fehler}")
            ) from fehler
        finally:
            os.close(fd)
