"""Kommandozeile: Dateien, Ordner, Ziel, Rückgabewerte."""

from __future__ import annotations

import argparse
from pathlib import Path

import ber_daten as bd
import pytest

from ldv_automation import __main__ as einstieg
from ldv_automation.bericht import kommandozeile as kz


@pytest.fixture
def messdatei(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    return bd.lege_messdatei_an(tmp_path, monkeypatch)


def _lauf(*argumente: str) -> tuple[int, list[str]]:
    zeilen: list[str] = []
    return kz.main(argumente, ausgabe=zeilen.append), zeilen


def test_datei_mit_ziel(messdatei: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "mein Bericht.ipynb"
    code, zeilen = _lauf(str(messdatei), "--ziel", str(ziel), "--formen", "0")
    assert code == 0 and ziel.is_file() and str(ziel) in "\n".join(zeilen)
    code, zeilen = _lauf(str(messdatei), "--ziel", str(ziel))
    assert code == 1 and "existiert bereits" in "\n".join(zeilen)


def test_ordner_mit_defekter_datei(messdatei: Path) -> None:
    (messdatei.parent / "z.svd").write_bytes(b"DEFEKT")
    code, zeilen = _lauf(str(messdatei.parent), "--formen", "0")
    text = "\n".join(zeilen)
    assert code == 1
    assert "1 Bericht geschrieben, 1 Fehler" in text and "keine PSV-Datei" in text
    assert len(list(messdatei.parent.glob("*.ipynb"))) == 1


@pytest.mark.parametrize("art", ["leer", "ziel_mit_ordner", "fehlt", "formen"])
def test_aufruffehler_ergeben_2(messdatei: Path, tmp_path: Path, art: str) -> None:
    leer = tmp_path / "leer"
    leer.mkdir()
    argumente = {
        "leer": [str(leer)],
        "ziel_mit_ordner": [str(messdatei.parent), "--ziel", str(tmp_path / "x.ipynb")],
        "fehlt": [str(tmp_path / "gibt es nicht.svd")],
        "formen": [str(messdatei), "--formen", "-1"],
    }[art]
    code, zeilen = _lauf(*argumente)
    assert code == 2 and zeilen
    assert not list(tmp_path.rglob("*.ipynb"))


def test_unterbefehl_fuer_den_paketeinstieg(messdatei: Path) -> None:
    parser = argparse.ArgumentParser()
    kz.fuege_unterbefehl_hinzu(parser.add_subparsers(dest="befehl", required=True))
    args = parser.parse_args(["bericht", str(messdatei), "--formen", "0"])
    assert args.befehl == "bericht"
    zeilen: list[str] = []
    assert kz.fuehre_aus(args, zeilen.append) == 0


def test_paketeinstieg_ohne_konfiguration_und_sitzung(
    messdatei: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``python -m ldv_automation bericht`` verzweigt vor Konfiguration und Gerätezusammenbau."""

    def nie(*_a: object, **_k: object) -> None:
        raise AssertionError("bericht braucht weder Konfiguration noch Sitzung")

    monkeypatch.setattr(einstieg, "lade_konfig", nie)
    monkeypatch.setattr(einstieg, "erzeuge_sitzung", nie)
    assert einstieg.main(["bericht", str(messdatei), "--formen", "0"]) == 0
    assert "Platte Größe_1_bericht.ipynb" in capsys.readouterr().out
    assert einstieg.main(["bericht", str(messdatei.parent / "fehlt.svd")]) == 2
