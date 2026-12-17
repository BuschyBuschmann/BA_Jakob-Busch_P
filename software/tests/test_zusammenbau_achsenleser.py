"""Adapter des Achsenabgleichs im Zusammenbau (R-024, Paket A8-1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ldv_automation.ablauf.achsenabgleich import DateiAchse
from ldv_automation.auswertung.svd_lesen import SvdFormatFehler
from ldv_automation.zusammenbau import erzeuge_achsenleser

BEISPIEL = Path(__file__).resolve().parents[2] / "Input" / "20261012_ref_Mitte.svd"


@pytest.mark.skipif(not BEISPIEL.is_file(), reason="Messdatei nicht vorhanden")
def test_leser_liefert_die_achse_der_beispieldatei() -> None:
    assert erzeuge_achsenleser()(BEISPIEL) == DateiAchse(
        linien=1600, delta_f_hz=0.625, bandbreite_hz=1000.0
    )


def test_leser_wirft_bei_fehlender_und_bei_nicht_svd_datei(tmp_path: Path) -> None:
    leser = erzeuge_achsenleser()
    with pytest.raises(FileNotFoundError):
        leser(tmp_path / "fehlt.svd")
    simulatordatei = tmp_path / "sim.svd"
    simulatordatei.write_text(json.dumps({"kennung": "simulator"}), encoding="utf-8")
    with pytest.raises(SvdFormatFehler):
        leser(simulatordatei)


def test_beide_einstiege_setzen_einen_achsenleser(tmp_path: Path) -> None:
    """R-024: Ohne Leser gäbe es keinen Abgleich; Oberfläche und Skript müssen ihn einsetzen."""
    from ldv_automation import __main__ as einstieg
    from ldv_automation import skript

    daten = tmp_path / "daten"
    daten.mkdir()
    args = einstieg.baue_parser().parse_args(["gui", "--messdaten", str(daten)])
    assert einstieg.erzeuge_sitzung(args).steuerung._achsenleser is not None

    skript_datei = tmp_path / "skript.py"
    skript_datei.write_text("", encoding="utf-8")
    with skript.oeffne(
        messdaten=daten,
        synchron=True,
        skript_pfad=skript_datei,
        sperrdatei=tmp_path / "sperre" / "betrieb.sperre",
    ) as s:
        assert s.sitzung.steuerung._achsenleser is not None
