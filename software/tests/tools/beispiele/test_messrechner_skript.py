"""Messrechner-Skript ``skript_messrechner_trockenlauf.py`` (Termin 2026-12-03) gegen den Simulator.

Das Skript liegt im Termin-Ordner ``in_progress/versuche/naechster-termin_messrechner/stick/tools``
und wird per Pfad geladen. PSV-Modi laufen hier gegen den Simulator (``oeffne`` ersetzt); geprüft
wird die Verdrahtung (Betriebsart, Bestätigung, Sperrprobe), nie echte Hardware.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from ldv_automation import sperre
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import SkriptSitzung, oeffne

SKRIPT = (
    Path(__file__).resolve().parents[4]
    / "in_progress/versuche/naechster-termin_messrechner/stick/tools"
    / "skript_messrechner_trockenlauf.py"
)

pytestmark = pytest.mark.skipif(not SKRIPT.is_file(), reason="Termin-Ordner nicht im Checkout")


@pytest.fixture
def mod() -> ModuleType:
    spec = importlib.util.spec_from_file_location("skript_messrechner_trockenlauf", SKRIPT)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


@pytest.fixture
def set_datei(tmp_path: Path) -> Path:
    pfad = tmp_path / "test_5000Hz.set"
    pfad.write_bytes(b"SET (Platzhalter)")
    return pfad


def _argumente(tmp_path: Path, set_datei: Path, *zusatz: str) -> list[str]:
    return ["--messdaten", str(tmp_path / "daten"), "--set", str(set_datei), *zusatz]


def _protokolle(tmp_path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted((tmp_path / "daten").rglob("*.protokoll.json"))
    ]


def _psv_als_simulator(
    mod: ModuleType, monkeypatch: pytest.MonkeyPatch, *, echt: bool
) -> list[tuple[bool, Betriebsart]]:
    """Ersetzt ``oeffne`` des Skripts: ``psv=True`` landet im Simulator (nur Testverdrahtung)."""
    aufrufe: list[tuple[bool, Betriebsart]] = []

    def ersatz(*, messdaten: Path, psv: bool, betriebsart: Betriebsart) -> SkriptSitzung:
        aufrufe.append((psv, betriebsart))
        s = oeffne(messdaten=messdaten, psv=False, betriebsart=betriebsart)
        s._echtes_geraet = echt  # MessenGesperrt wie gegen die echte PSV
        return s

    monkeypatch.setattr(mod, "oeffne", ersatz)
    return aufrufe


def test_simulator_ist_standard_und_laeuft_vollstaendig(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main(_argumente(tmp_path, set_datei)) == 0
    ausgabe = capsys.readouterr().out
    assert "Modus: simulator" in ausgabe
    assert "Ergebnis: vollstaendig" in ausgabe
    assert "Zusammenfassung: {'fertig': 2}" in ausgabe
    protokolle = _protokolle(tmp_path)
    assert [p["name"] for p in protokolle] == ["Skript_Mitte", "Skript_Rand"]
    assert all(p["schema_version"] == 4 and p["quelle"] == "skript" for p in protokolle)
    assert protokolle[0]["skript"]["sha256"]  # Skriptprüfsumme im Protokoll
    soll = {z["schluessel"]: z["soll"] for z in protokolle[0]["geaenderte_parameter"]}
    assert soll["fft.bandbreite_hz"] == 6250.0 and soll["mittelung.anzahl"] == 5


def test_fehlende_set_datei_bricht_vor_dem_anlegen_ab(
    mod: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argumente = ["--messdaten", str(tmp_path / "daten"), "--set", str(tmp_path / "fehlt.set")]
    assert mod.main(argumente) == 1
    assert "Einstellungsdatei nicht gefunden" in capsys.readouterr().err
    assert not (tmp_path / "daten").exists()


def test_fehlerprobe_parameter_wird_abgewiesen(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main(_argumente(tmp_path, set_datei, "--fehlerprobe", "parameter")) == 0
    assert "Fehlerprobe Parameter: erwartet abgewiesen" in capsys.readouterr().out


def test_fehlerprobe_einstellungsdatei_haelt_standardmaessig_an(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argumente = _argumente(tmp_path, set_datei, "--fehlerprobe", "einstellungsdatei")
    assert mod.main(argumente) == 1
    fehler = capsys.readouterr().err
    assert "Angehalten: fehler 'Skript_Fehlerprobe'" in fehler
    assert "Einstellungsdatei fehlt" in fehler


def test_fehlerprobe_ueberspringen_laeuft_weiter_aber_ist_nicht_vollstaendig(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    argumente = _argumente(
        tmp_path, set_datei, "--fehlerprobe", "einstellungsdatei", "--fehler", "ueberspringen"
    )
    assert mod.main(argumente) == 1  # kein stiller Erfolg bei übersprungener Messung
    assert "'fertig': 2" in capsys.readouterr().out


def test_pausenpunkt_anhalten_wirft_entscheidung_noetig(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main(_argumente(tmp_path, set_datei, "--pausenpunkt", "anhalten")) == 1
    assert "Angehalten: pausenpunkt" in capsys.readouterr().err


@pytest.mark.parametrize("modus", ["nur-lesen", "trockenlauf", "messen-sperre"])
def test_psv_modi_verlangen_die_bestaetigung(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    modus: str,
) -> None:
    aufrufe = _psv_als_simulator(mod, monkeypatch, echt=True)
    assert (
        mod.main(_argumente(tmp_path, set_datei, "--modus", modus), eingabe=lambda _: "nein") == 1
    )
    assert aufrufe == []  # nichts verbunden


def test_nur_lesen_legt_nichts_an_und_haelt_bis_enter(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    aufrufe = _psv_als_simulator(mod, monkeypatch, echt=True)
    fragen: list[str] = []

    def eingabe(frage: str) -> str:
        fragen.append(frage)
        return "JA" if len(fragen) == 1 else ""

    argumente = _argumente(tmp_path, set_datei, "--modus", "nur-lesen", "--halten")
    assert mod.main(argumente, eingabe=eingabe) == 0
    assert aufrufe == [(True, Betriebsart.NUR_LESEN)]
    assert len(fragen) == 2 and "ENTER" in fragen[1]
    assert "NUR_LESEN: nichts angelegt" in capsys.readouterr().out
    assert _protokolle(tmp_path) == []


def test_trockenlauf_gegen_psv_nutzt_dieselbe_ablaufsteuerung(
    mod: ModuleType, tmp_path: Path, set_datei: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    aufrufe = _psv_als_simulator(mod, monkeypatch, echt=True)
    assert (
        mod.main(_argumente(tmp_path, set_datei, "--modus", "trockenlauf"), eingabe=lambda _: "JA")
        == 0
    )
    assert aufrufe == [(True, Betriebsart.NUR_LESEN)]
    assert [p["status"] for p in _protokolle(tmp_path)] == ["trockenlauf", "trockenlauf"]


def test_messen_sperre_erwartet_messen_gesperrt(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _psv_als_simulator(mod, monkeypatch, echt=True)
    assert (
        mod.main(
            _argumente(tmp_path, set_datei, "--modus", "messen-sperre"), eingabe=lambda _: "JA"
        )
        == 0
    )
    assert "OK, erwartet: MessenGesperrt" in capsys.readouterr().out
    assert _protokolle(tmp_path) == []  # nichts gestartet


def test_messen_sperre_bricht_sofort_ab_wenn_nicht_gesperrt(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _psv_als_simulator(mod, monkeypatch, echt=False)  # Sperre fehlt (nur im Test)
    assert (
        mod.main(
            _argumente(tmp_path, set_datei, "--modus", "messen-sperre"), eingabe=lambda _: "JA"
        )
        == 3
    )
    assert "NICHT gesperrt" in capsys.readouterr().err


def test_psv_modus_meldet_belegtes_geraet_mit_rueckgabe_2(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from ldv_automation.skript import GeraetBelegt

    def belegt(**_k: object) -> SkriptSitzung:
        raise GeraetBelegt(sperre.SperrStand(zustand=sperre.SperrZustand.FREMD))

    monkeypatch.setattr(mod, "oeffne", belegt)
    assert (
        mod.main(_argumente(tmp_path, set_datei, "--modus", "nur-lesen"), eingabe=lambda _: "JA")
        == 2
    )
    assert "Abbruch: Gesperrt" in capsys.readouterr().err


def test_strg_c_endet_mit_130(
    mod: ModuleType,
    tmp_path: Path,
    set_datei: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def unterbrochen(*_a: object, **_k: object) -> int:
        raise KeyboardInterrupt

    monkeypatch.setattr(mod, "lauf", unterbrochen)
    assert mod.main(_argumente(tmp_path, set_datei)) == 130
    assert "Strg+C" in capsys.readouterr().out


def test_bandbreite_ohne_psv_stufe_wird_abgelehnt(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mod.main(_argumente(tmp_path, set_datei, "--bandbreite-hz", "5600")) == 1
    fehler = capsys.readouterr().err
    assert "Start abgelehnt" in fehler and "5600 Hz ist keine PSV-Stufe" in fehler
    assert _protokolle(tmp_path) == []  # nichts gelaufen


def test_pausenpunkt_fragen_wartet_auf_enter_und_bestaetigt(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fragen: list[str] = []

    def eingabe(frage: str) -> str:
        fragen.append(frage)
        return ""

    assert mod.main(_argumente(tmp_path, set_datei, "--pausenpunkt", "fragen"), eingabe) == 0
    assert len(fragen) == 1 and "Skript-Pausenpunkt" in fragen[0]
    assert "Vollstaendig: ja" in capsys.readouterr().out


def test_strg_c_am_pausenpunkt_bricht_den_durchgang_ab(
    mod: ModuleType, tmp_path: Path, set_datei: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def eingabe(_frage: str) -> str:
        raise KeyboardInterrupt

    assert mod.main(_argumente(tmp_path, set_datei, "--pausenpunkt", "fragen"), eingabe) == 130
    assert "Abbruch mit Strg+C" in capsys.readouterr().out
    # Skript_Mitte lief vor dem Pausenpunkt; Skript_Rand wurde nicht mehr gemessen (abgebrochen).
    assert [p["name"] for p in _protokolle(tmp_path)] == ["Skript_Mitte"]
