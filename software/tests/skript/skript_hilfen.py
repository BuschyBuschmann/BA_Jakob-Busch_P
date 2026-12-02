"""Hilfen der Skript-Tests: Skriptdatei, Einstellungsdatei, Sitzungen mit Testuhr und Sperre."""

from __future__ import annotations

from pathlib import Path

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import DrehbuchEreignis, Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import SkriptSitzung, an, oeffne
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

GIT = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
SKRIPT_INHALT = "# Beispielskript für die Tests\nprint('messen')\n"


def skript_datei(tmp_path: Path) -> Path:
    """Legt eine kleine Skriptdatei an (deren Pfad und SHA-256 ins Protokoll kommen)."""
    pfad = tmp_path / "mein_skript.py"
    tmp_path.mkdir(parents=True, exist_ok=True)
    if not pfad.exists():
        pfad.write_text(SKRIPT_INHALT, encoding="utf-8")
    return pfad


def set_datei(tmp_path: Path) -> Path:
    """Platzhalter für eine PSV-Einstellungsdatei."""
    pfad = tmp_path / "basis.set"
    tmp_path.mkdir(parents=True, exist_ok=True)
    if not pfad.exists():
        pfad.write_bytes(b"SET (Platzhalter)")
    return pfad


def sperrdatei(tmp_path: Path) -> Path:
    """Ort der Betriebssperre dieses Tests."""
    return tmp_path / "sperre" / "betrieb.sperre"


def messdaten(tmp_path: Path, name: str = "daten") -> Path:
    """Messdaten-Ordner (wird angelegt)."""
    ordner = tmp_path / name
    ordner.mkdir(parents=True, exist_ok=True)
    return ordner


def oeffne_sync(tmp_path: Path, **kwargs: object) -> SkriptSitzung:
    """``oeffne(synchron=True)`` mit Testuhr gegen den Simulator (noch nicht betreten)."""
    args: dict[str, object] = {
        "messdaten": messdaten(tmp_path),
        "synchron": True,
        "uhr": Testuhr(),
        "skript_pfad": skript_datei(tmp_path),
        "sperrdatei": sperrdatei(tmp_path),
    }
    args.update(kwargs)
    return oeffne(**args)  # type: ignore[arg-type]


class Fabrik:
    """Simulator je Betriebsart mit Testuhr; ``sim`` enthält Drehbuch bzw. Konfiguration."""

    def __init__(self, uhr: Testuhr | None = None, **sim: object) -> None:
        self.uhr = uhr
        self.sim = sim
        self.erzeugt: list[Simulator] = []

    def __call__(self, art: Betriebsart) -> Messgeraet:
        zeit = self.uhr.monotonic if self.uhr is not None else _echt
        geraet = Simulator(zeit, betriebsart=art.value, **self.sim)  # type: ignore[arg-type]
        self.erzeugt.append(geraet)
        return geraet


def _echt() -> float:
    import time

    return time.monotonic()


def an_sync(
    tmp_path: Path,
    *,
    drehbuch: tuple[DrehbuchEreignis, ...] = (),
    konfiguration: SimulatorKonfiguration | None = None,
    name: str = "daten",
    betriebsart: Betriebsart = Betriebsart.SIMULATOR,
    simulator: bool = True,
    sperrdatei_pfad: Path | None = None,
) -> tuple[SkriptSitzung, Sitzung, Fabrik]:
    """Eigene Sitzung (mit Drehbuch für Fehler), synchron mit Testuhr, in eine Hülle gepackt."""
    uhr = Testuhr()
    sim: dict[str, object] = {"drehbuch": drehbuch}
    if konfiguration is not None:
        sim["konfiguration"] = konfiguration
    fabrik = Fabrik(uhr, **sim)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=betriebsart,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path, name),
        betriebssperre=Betriebssperre(
            sperrdatei_pfad or sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
    )
    huelle = an(
        sitzung,
        synchron=True,
        simulator=simulator,
        uhr=uhr,
        skript_pfad=skript_datei(tmp_path),
    )
    return huelle, sitzung, fabrik


def psv_sync(
    tmp_path: Path,
    *,
    sperrdatei: Path | None = None,
    name: str = "daten",
    betriebsart: Betriebsart = Betriebsart.SIMULATOR,
) -> SkriptSitzung:
    """Hülle, die die Betriebssperre immer braucht (steht für eine Verbindung zur echten PSV).

    Das Gerät ist ein Simulator; ``sperre_pflicht`` des Standards (jede Betriebsart) ersetzt die
    echte PSV, die unter Linux nicht verfügbar ist.
    """
    huelle, _, _ = an_sync(tmp_path, name=name, betriebsart=betriebsart, sperrdatei_pfad=sperrdatei)
    return huelle
