"""PL-090 M9 (R-092): Probe-Anregung über die Sitzungsfassade (Betriebssperre, Zustandsbild)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.ablauf.steuerung import AblaufKonfiguration
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import ART_OBERFLAECHE, Betriebssperre

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")


class _Fabrik:
    def __init__(self, uhr: Testuhr) -> None:
        self.uhr = uhr
        self.erzeugt: list[Simulator] = []

    def __call__(self, art: Betriebsart) -> Messgeraet:
        g = Simulator(
            self.uhr.monotonic,
            betriebsart=art.value,
            konfiguration=SimulatorKonfiguration(generatoren_an=False),
        )
        self.erzeugt.append(g)
        return g


def _sitzung(
    tmp_path: Path,
    *,
    laser: object = lambda nr: None,
    grenze: float | None = 2.0,
    sperre_pflicht: bool = True,
) -> tuple[Sitzung, _Fabrik, Betriebssperre]:
    uhr = Testuhr()
    fabrik = _Fabrik(uhr)
    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    sperre = Betriebssperre(tmp_path / "s" / "betrieb.sperre", ART_OBERFLAECHE, "x")
    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=grenze),
        betriebssperre=sperre,
        sperre_pflicht=lambda _art: sperre_pflicht,
        probe_laserpruefung=laser,  # type: ignore[arg-type]
    )
    s.verbinde()
    s.verarbeite()
    s.steuerung.setze_einstellungen({"fft.linien": 800})
    s.verarbeite()
    s.setze_probe_messpunkt(1)
    return s, fabrik, sperre


def _generator_aufrufe(f: _Fabrik) -> list[str]:
    erlaubt = {"schreibe_generator", "schalte_signalausgabe", "starte_dauermessung"}
    return [n for n, _ in f.erzeugt[0].aufrufe if n in erlaubt]


def test_normalpfad_und_zustandsbild(tmp_path: Path) -> None:
    s, fabrik, _ = _sitzung(tmp_path)
    assert s.probe_moeglich().moeglich
    assert s.zustandsbild().probe_moeglich.moeglich
    nummer = s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
    s.verarbeite()
    bild = s.zustandsbild()
    assert bild.probe_aktiv and bild.probe.phase == "ausgabe" and bild.probe_messpunkt == 1
    assert bild.probe_befehle_fertig >= nummer
    s.probe_stopp()
    s.verarbeite()
    bild = s.zustandsbild()
    assert not bild.probe_aktiv and bild.probe.phase == "beendet"
    assert fabrik.erzeugt[0].lies_generator().signalausgabe_ein is False


def test_probe_start_ohne_verbindung_wirft(tmp_path: Path) -> None:
    uhr = Testuhr()
    s = Sitzung(geraete_fabrik=_Fabrik(uhr), uhr=uhr, build_info=GIT)
    with pytest.raises(ValueError):
        s.probe_start(AnregungsAuftrag(amplitude_v=1.0))


def test_ohne_laserhaken_bleibt_der_laser_gesperrt(tmp_path: Path) -> None:
    s, fabrik, _ = _sitzung(tmp_path, laser=None)
    assert not s.probe_moeglich().moeglich
    s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
    s.verarbeite()
    assert s.probe_status().phase == "gesperrt" and _generator_aufrufe(fabrik) == []


def test_ohne_amplitudengrenze_gesperrt(tmp_path: Path) -> None:
    s, fabrik, _ = _sitzung(tmp_path, grenze=None)
    s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
    s.verarbeite()
    assert s.probe_status().phase == "gesperrt" and _generator_aufrufe(fabrik) == []


def test_betriebssperre_fremd_gehalten_sperrt_fail_closed(tmp_path: Path) -> None:
    s, fabrik, sperre = _sitzung(tmp_path)
    assert s.probe_moeglich().moeglich
    sperre.gib_frei()
    fremd = Betriebssperre(tmp_path / "s" / "betrieb.sperre", "skript", "fremd.py")
    fremd.halte()
    try:
        assert not s.probe_moeglich().moeglich
        assert "Betriebssperre" in s.probe_moeglich().text
        try:
            s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
            s.verarbeite()
        except ValueError:
            pass  # die Sitzung hat die Verbindung wegen der fremden Sperre getrennt
        assert s.probe_status().phase != "ausgabe" and not s.zustandsbild().probe_aktiv
        assert _generator_aufrufe(fabrik) == []
    finally:
        fremd.gib_frei()


def test_probe_stopp_wirkt_ohne_probe_ohne_geraeteaufruf(tmp_path: Path) -> None:
    s, fabrik, _ = _sitzung(tmp_path)
    s.probe_stopp()
    s.verarbeite()
    assert _generator_aufrufe(fabrik) == []


def test_gib_sperre_frei_bei_aktiver_probe_lehnt_ab(tmp_path: Path) -> None:
    s, _, sperre = _sitzung(tmp_path)
    s.probe_start(AnregungsAuftrag(amplitude_v=1.0))
    s.verarbeite()
    assert s.zustandsbild().probe_aktiv
    assert s.gib_sperre_frei() is False and sperre.haelt
    s.probe_stopp()
    s.verarbeite()
    assert s.gib_sperre_frei() is True and not sperre.haelt
