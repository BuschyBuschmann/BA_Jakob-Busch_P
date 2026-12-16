"""Skriptweg: Warnung bei mehreren PSV-Prozessen auf stderr, Skript läuft weiter (R-002, B3a)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from skript_hilfen import GIT, messdaten, set_datei, skript_datei, sperrdatei

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.simulator import Simulator
from ldv_automation.psv_prozesse import ProzessEintrag
from ldv_automation.sitzung import Sitzung
from ldv_automation.skript import an
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre


def _lauf(
    tmp_path: Path,
    eintraege: list[ProzessEintrag],
    vor_start: Callable[[], None] | None = None,
) -> bool:
    uhr = Testuhr()
    s = Sitzung(
        geraete_fabrik=lambda art: Simulator(uhr.monotonic, betriebsart=art.value),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(
            sperrdatei(tmp_path), ART_SKRIPT, str(skript_datei(tmp_path))
        ),
        psv_prozess_leser=lambda: eintraege,
    )
    if vor_start is not None:
        echt_starte = s.starte

        def starte(*args: Any, **kw: Any) -> None:
            vor_start()
            echt_starte(*args, **kw)

        s.starte = starte  # type: ignore[method-assign]
    with an(
        s, synchron=True, simulator=True, uhr=uhr, skript_pfad=skript_datei(tmp_path)
    ) as huelle:
        huelle.messung("M1", set_datei(tmp_path))
        return huelle.trockenlauf().vollstaendig


def test_zwei_prozesse_warnung_auf_stderr_skript_laeuft_weiter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _lauf(tmp_path, [("PSV.exe", 8932), ("PSV.exe", 9992)])
    assert "Warnung (PSV-Prozesse): Es laufen 2 PSV-Prozesse (PIDs 8932, 9992)" in (
        capsys.readouterr().err
    )


def test_ein_prozess_keine_warnung(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _lauf(tmp_path, [("PSV.exe", 9992)])
    assert "PSV-Prozesse" not in capsys.readouterr().err


def test_warnung_steht_vor_dem_start_auf_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    vorher: list[str] = []
    assert _lauf(
        tmp_path,
        [("PSV.exe", 1), ("PSV.exe", 2)],
        vor_start=lambda: vorher.append(capsys.readouterr().err),
    )
    assert len(vorher) == 1 and "Warnung (PSV-Prozesse): Es laufen 2 PSV-Prozesse" in vorher[0]


def test_kein_prozess_milder_hinweis_skript_laeuft_weiter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _lauf(tmp_path, [("explorer.exe", 4)])
    assert "Warnung (PSV-Prozesse): Kein Prozess „PSV.exe“ gefunden" in capsys.readouterr().err
