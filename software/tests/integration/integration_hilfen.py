"""Hilfen der Integrationstests A3 (R-090 bis R-092): echte ``Sitzung`` mit Simulator.

Ein Simulator mit ladbarem Stand (``SetSimulator``) bildet nach, dass eine ``.set`` Messpunkte
und Generatoreinstellung ersetzt; ``baue`` liefert Sitzung, Fabrik, Uhr und Betriebssperre.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from ldv_automation.ablauf.steuerung import AblaufKonfiguration
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    Simulator,
    SimulatorKonfiguration,
)
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import ART_OBERFLAECHE, Betriebssperre

GIT_SAUBER = BuildInfo(paket_version="0.2.0", git_hash="e" * 40, git_dirty=False, quelle="test")
GIT_DIRTY = BuildInfo(paket_version="0.2.0", git_hash="e" * 40, git_dirty=True, quelle="test")
GIT_UNBEKANNT = BuildInfo(paket_version="0.2.0", git_hash=None, git_dirty=None, quelle="test")
GRENZE_V = 2.0
BASIS_KONFIGURATION = SimulatorKonfiguration(generatoren_an=False)

ANREGUNGSAUFRUFE = frozenset(
    {
        "oeffne_anregungsfenster",
        "schreibe_generator",
        "schalte_signalausgabe",
        "starte_dauermessung",
    }
)
"""Geräteaufrufe, die den Generator ansteuern (ohne Stopp- und Leseaufrufe)."""


class SetSimulator(Simulator):
    """Simulator, bei dem das Laden einer ``.set`` Messpunkte und Generator ersetzt.

    ``nach_laden`` ist die Konfiguration, die nach ``lade_einstellungen`` gilt (``None``: wie
    der normale Simulator). Nur Testwerkzeug: Es bildet ab, was der Hinweis der Lesung sagt
    („Das Laden ersetzt in PSV Messpunkte und 3D-Abgleich durch die der .set“).
    """

    nach_laden: SimulatorKonfiguration | None = None

    def lade_einstellungen(self, pfad: str) -> None:
        if self.nach_laden is not None:
            self.konfiguration = self.nach_laden
            self._modell.konf = self.nach_laden
        super().lade_einstellungen(pfad)


class Fabrik:
    """Erzeugt ``SetSimulator`` je Betriebsart und merkt sie sich."""

    def __init__(
        self,
        uhr: Testuhr | None,
        *,
        konfiguration: SimulatorKonfiguration | None = None,
        drehbuch: tuple[DrehbuchEreignis, ...] = (),
        nach_laden: SimulatorKonfiguration | None = None,
    ) -> None:
        self.uhr = uhr
        self.konfiguration = konfiguration or SimulatorKonfiguration(generatoren_an=False)
        self.drehbuch = drehbuch
        self.nach_laden = nach_laden
        self.erzeugt: list[SetSimulator] = []

    def __call__(self, art: Betriebsart) -> Messgeraet:
        zeit = self.uhr.monotonic if self.uhr is not None else time.monotonic
        geraet = SetSimulator(
            zeit,
            betriebsart=art.value,
            konfiguration=self.konfiguration,
            drehbuch=self.drehbuch,
            schlafen=self.uhr.sleep if self.uhr is not None else None,
        )
        geraet.nach_laden = self.nach_laden
        self.erzeugt.append(geraet)
        return geraet

    @property
    def sim(self) -> SetSimulator:
        """Der zuletzt erzeugte Simulator."""
        return self.erzeugt[-1]

    def anregungsaufrufe(self) -> list[str]:
        """Geräteaufrufe, die den Generator ansteuern, in Reihenfolge."""
        return [n for n, _ in self.sim.aufrufe if n in ANREGUNGSAUFRUFE]

    def generator_aus(self) -> bool:
        """``True``, wenn das Modell ``GeneratorsOn = False`` hat und kein Fenster offen ist."""
        modell = self.sim._modell.werte
        return (
            modell.get("generator.signalausgabe_ein") is False and self.sim.anregung_phase is None
        )


@dataclass
class Aufbau:
    """Sitzung mit allem, was ein Test dazu braucht."""

    sitzung: Sitzung
    fabrik: Fabrik
    uhr: Testuhr | None
    sperre: Betriebssperre
    sperrdatei: Path
    wurzel: Path


def laser_frei(_nr: int) -> str | None:
    """Prüf-Haken, der jeden Punkt freigibt (Test-Haken, keine Aussage über echte Laserregeln)."""
    return None


def baue(
    tmp_path: Path,
    *,
    grenze: float | None = GRENZE_V,
    laser: Callable[[int], str | None] | None = laser_frei,
    sperre_pflicht: bool = True,
    build: BuildInfo = GIT_SAUBER,
    threads: bool = False,
    verbinden: bool = True,
    konfiguration: SimulatorKonfiguration | None = None,
    nach_laden: SimulatorKonfiguration | None = None,
    drehbuch: tuple[DrehbuchEreignis, ...] = (),
    poll_s: float = 0.05,
    art: str = ART_OBERFLAECHE,
    **sitzung: object,
) -> Aufbau:
    """Echte Sitzung mit Simulator, Betriebssperre und (wählbar) Testuhr oder Threads.

    ``sperre_pflicht=True`` lässt den Simulator so tun, als wäre er die echte PSV: Verbinden
    nimmt die Betriebssperre, die Anregung verlangt sie (ADR-033).
    """
    uhr = None if threads else Testuhr()
    fabrik = Fabrik(uhr, konfiguration=konfiguration, drehbuch=drehbuch, nach_laden=nach_laden)
    wurzel = tmp_path / "daten"
    wurzel.mkdir(parents=True, exist_ok=True)
    sperrdatei = tmp_path / "sperre" / "betrieb.sperre"
    sperre = Betriebssperre(sperrdatei, art, "integration")
    konf = (
        AblaufKonfiguration(generator_amplitude_max_v=grenze, poll_s=poll_s)
        if threads
        else AblaufKonfiguration(generator_amplitude_max_v=grenze)
    )
    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=build,
        messdaten_wurzel=wurzel,
        konfiguration=konf,
        betriebssperre=sperre,
        sperre_pflicht=lambda _art: sperre_pflicht,
        probe_laserpruefung=laser,
        **sitzung,  # type: ignore[arg-type]
    )
    aufbau = Aufbau(s, fabrik, uhr, sperre, sperrdatei, wurzel)
    if threads:
        s.starte_threads()
    else:
        s.verarbeite()
    if verbinden:
        s.verbinde()
        warte(aufbau, lambda: s.zustandsbild().verbunden)
    return aufbau


def warte(aufbau: Aufbau, bedingung: Callable[[], bool], frist_s: float = 10.0) -> None:
    """Treibt die Sitzung (ohne Threads) bzw. wartet in Echtzeit, bis ``bedingung()`` gilt."""
    ende = time.monotonic() + frist_s
    while True:
        if aufbau.uhr is not None:
            aufbau.sitzung.verarbeite()
        if bedingung():
            return
        if time.monotonic() >= ende:
            raise AssertionError("Bedingung nicht erfüllt (Frist abgelaufen)")
        time.sleep(0.005)


def setze(aufbau: Aufbau, **felder: object) -> None:
    """Setzt Einstellungen über die Fassade und wartet auf das Ergebnis ``gesetzt``."""
    nr = aufbau.sitzung.setze_geraete_einstellungen(
        {k.replace("__", "."): v for k, v in felder.items()}
    )
    warte(
        aufbau,
        lambda: (e := aufbau.sitzung.einstellungs_ergebnis()) is not None and e.anfrage >= nr,
    )
    ergebnis = aufbau.sitzung.einstellungs_ergebnis()
    assert ergebnis is not None and ergebnis.status == "gesetzt", ergebnis


def set_datei(tmp_path: Path, name: str = "basis.set") -> Path:
    """Platzhalter einer Einstellungsdatei (der Simulator prüft nur die Existenz)."""
    pfad = tmp_path / name
    pfad.write_bytes(b"SET-PLATZHALTER")
    return pfad


def mit_punkten(
    konf: SimulatorKonfiguration, punkte: int, amplitude_v: float
) -> SimulatorKonfiguration:
    """Konfiguration mit anderer Punktzahl und Generatoramplitude (Stand nach dem Laden)."""
    return replace(konf, punkte_anzahl=punkte, generator_amplitude_v=amplitude_v)
