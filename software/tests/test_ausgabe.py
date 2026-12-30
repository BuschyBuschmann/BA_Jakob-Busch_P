"""Umgeleitete Ausgabe unter cp1252 bricht nicht ab (Startwege); der Import ändert nichts."""

from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ldv_automation.ausgabe import mache_ausgabe_robust


def _umgebung() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    # „strict“ wie eine unter Windows umgeleitete Ausgabe
    return env | {"PYTHONIOENCODING": "cp1252:strict", "PYTHONUTF8": "0"}


def _python(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, *args], env=_umgebung(), capture_output=True, timeout=120, check=False
    )


def test_ersetzt_nur_nicht_darstellbare_zeichen(monkeypatch: pytest.MonkeyPatch) -> None:
    roh = io.BytesIO()
    strom = io.TextIOWrapper(roh, encoding="cp1252", errors="strict", newline="\n")
    monkeypatch.setattr(sys, "stdout", strom)
    mache_ausgabe_robust()
    print("Prüfung ≥ → ok")
    strom.flush()
    assert roh.getvalue() == "Prüfung \\u2265 \\u2192 ok\n".encode("cp1252")
    assert strom.encoding == "cp1252"


@pytest.mark.parametrize("strom", [None, io.StringIO()])
def test_ohne_textstrom_ohne_wirkung(monkeypatch: pytest.MonkeyPatch, strom: object) -> None:
    monkeypatch.setattr(sys, "stdout", strom)
    monkeypatch.setattr(sys, "stderr", strom)
    mache_ausgabe_robust()


def test_kommandozeile_bricht_unter_cp1252_nicht_ab(tmp_path: Path) -> None:
    """Ein Zeichen außerhalb von cp1252 im Pfad kommt in der Ausgabe des Selbsttests vor."""
    ordner = tmp_path / "Messung_≥_→"
    ordner.mkdir()
    lauf = _python("-m", "ldv_automation", "selbsttest", "--ordner", str(ordner))
    assert lauf.returncode == 0, lauf.stderr.decode("cp1252")
    assert b"\\u2265" in lauf.stdout


def test_import_aendert_stdout_eines_nutzerskripts_nicht() -> None:
    lauf = _python(
        "-c",
        "import sys, ldv_automation.skript, ldv_automation.auswertung;"
        "print(sys.stdout.encoding, sys.stdout.errors)",
    )
    assert lauf.stdout.split() == [b"cp1252", b"strict"], lauf.stderr.decode("cp1252")
