"""Beispielskript ``skript_benachrichtigung.py`` läuft gegen Simulator und Attrappe (R-025)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import skript_benachrichtigung as beispiel

import ldv_automation.zusammenbau as zusammenbau
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration


@pytest.fixture(autouse=True)
def _schneller_simulator(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kurze Scans (sonst dauert jede Messung des Simulators in Echtzeit rund 9 s)."""

    def schnell(monotonic: object, *, betriebsart: str) -> Simulator:
        return Simulator(
            monotonic,  # type: ignore[arg-type]
            betriebsart=betriebsart,
            konfiguration=SimulatorKonfiguration(punktdauer_s=0.01),
        )

    monkeypatch.setattr(zusammenbau, "Simulator", schnell)


def test_beispiel_sendet_testnachricht_und_durchgangsnachrichten_an_die_attrappe(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert beispiel.main([]) == 0
    ausgabe = capsys.readouterr().out
    assert "Testnachricht:" in ausgabe and "Durchgang (Simulator)" in ausgabe
    assert (
        ausgabe.count("uebergeben") == 2 + 3 * 2
    )  # Test + (2 Messungen + Durchgang) je 2 Empfänger
    assert "example.invalid" not in ausgabe  # Adressen erscheinen nie in der Ausgabe


def test_beispiel_mit_konfig_und_auswahl_und_unbekanntem_namen(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    konfig = beispiel._temporaere_konfig(tmp_path)
    assert beispiel.main(["--konfig", str(konfig), "--an", "Daniel"]) == 0
    ausgabe = capsys.readouterr().out
    assert ausgabe.count("uebergeben") == 1 and "Durchgang (Simulator)" not in ausgabe
    assert beispiel.main(["--konfig", str(konfig), "--an", "Daniel", "--durchgang"]) == 0
    assert capsys.readouterr().out.count("uebergeben") == 1 + 3
    assert beispiel.main(["--konfig", str(konfig), "--an", "Niemand"]) == 1
    assert "Unbekannter Empfänger" in capsys.readouterr().err


def test_beispiel_meldet_fehlerhafte_konfiguration_ohne_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    konfig = tmp_path / "k.json"
    konfig.write_text(json.dumps({"art": "x"}), encoding="utf-8")
    assert beispiel.main(["--konfig", str(konfig)]) == 1
    assert "Abbruch:" in capsys.readouterr().err
