"""Beispielskript ``tools/beispiele/skript_trockenlauf.py`` läuft gegen den Simulator (R-080)."""

from __future__ import annotations

from pathlib import Path

import pytest
import skript_trockenlauf as beispiel

from ldv_automation import sperre


def test_beispiel_laeuft_gegen_den_simulator_und_gibt_den_ablauf_aus(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert beispiel.main([]) == 0
    ausgabe = capsys.readouterr().out
    assert "Warteschlange:" in ausgabe
    assert "{'fft.linien': 800, 'fft.bandbreite_hz': 3125.0}" in ausgabe
    assert "Ergebnis: vollstaendig" in ausgabe
    assert "Zusammenfassung: {'fertig': 2}" in ausgabe
    assert "Platte_Mitte: Status trockenlauf, Quelle skript" in ausgabe
    assert "Platte_Rand: Status trockenlauf, Quelle skript" in ausgabe
    assert "'fft.bandbreite_hz': 3125.0" in ausgabe.split("Platte_Mitte: Status")[1]


def test_beispiel_mit_eigenen_pfaden_und_unabhaengig_von_der_psv_sperre(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    set_datei = tmp_path / "a.set"
    set_datei.write_bytes(b"x")
    daten = tmp_path / "messdaten"
    oberflaeche = sperre.Betriebssperre(sperre.standard_pfad(), sperre.ART_OBERFLAECHE)
    oberflaeche.halte()  # die Oberfläche ist mit der echten PSV verbunden
    try:
        # Das Beispiel nutzt den Simulator: Die PSV-Sperre stört nicht.
        assert beispiel.main(["--messdaten", str(daten), "--set", str(set_datei)]) == 0
    finally:
        oberflaeche.gib_frei()
    assert "Ergebnis: vollstaendig" in capsys.readouterr().out
    assert any(daten.glob("*_trockenlauf"))  # Ausgabe im angegebenen Ordner


def test_beispiel_endet_mit_rueckgabe_2_wenn_das_geraet_belegt_ist(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from ldv_automation.skript import GeraetBelegt
    from ldv_automation.sperre import SperrStand, SperrZustand

    def belegt(*_a: object, **_k: object) -> int:
        raise GeraetBelegt(SperrStand(zustand=SperrZustand.FREMD))

    monkeypatch.setattr(beispiel, "lauf", belegt)
    assert beispiel.main([]) == 2
    assert "Abbruch: Gesperrt" in capsys.readouterr().err
