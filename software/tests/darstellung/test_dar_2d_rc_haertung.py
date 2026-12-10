"""2D-Ansichten sind unabhängig von einer fremden ``matplotlibrc`` (Paket A7, Befund 3a).

Wie ``test_dar_animation_rc_haertung`` für die Animation: Je Schlüssel wird mit abweichendem
Wert exportiert und mit dem Export unter ``rcdefaults()`` auf Gleichheit der Bytes verglichen
(PDF: ``SOURCE_DATE_EPOCH`` legt ``CreationDate`` fest). Geprüft werden Gitterstil, Ticks,
Schriftgewicht und Hinting der Ansichten 1, 3, 4 und 5.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import matplotlib
import pytest
import test_dar_bild_export_dpi as ex
from matplotlib import rcParamsDefault

from ldv_automation.darstellung.bild import baue_stempel, speichere_arbeitsbild
from ldv_automation.darstellung.stil import STANDARD_RC_SCHLUESSEL_2D

ANSICHTEN = ("ansicht1_spektrum", "ansicht3_spitzen", "ansicht4_schwingform", "ansicht5_diagramm")
ABWEICHEND: dict[Any, Any] = {
    "axes.axisbelow": False,
    "axes.grid": True,
    "axes.labelpad": 12.0,
    "axes.labelweight": "bold",
    "axes.titleweight": "bold",
    "axes.titlepad": 12.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.xmargin": 0.2,
    "axes.ymargin": 0.2,
    "font.weight": "bold",
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "grid.linewidth": 2.0,
    "lines.antialiased": False,
    "patch.linewidth": 3.0,
    "patch.antialiased": False,
    "text.antialiased": False,
    "text.hinting": "no_hinting",
    "xtick.direction": "in",
    "xtick.top": True,
    "xtick.major.pad": 10.0,
    "xtick.major.size": 10.0,
    "xtick.major.width": 3.0,
    "xtick.minor.visible": True,
    "xtick.minor.size": 6.0,
    "ytick.direction": "in",
    "ytick.right": True,
    "ytick.major.pad": 10.0,
    "ytick.major.size": 10.0,
    "ytick.major.width": 3.0,
    "ytick.minor.visible": True,
    "ytick.minor.size": 6.0,
    "legend.frameon": False,
    "legend.framealpha": 0.2,
}


@contextmanager
def _rc(rc: dict[Any, Any]) -> Iterator[None]:
    """Matplotlib-Standard (``rcdefaults``) plus ``rc`` (Bezug unabhängig vom Rechner)."""
    with matplotlib.rc_context():
        matplotlib.rcdefaults()
        matplotlib.rcParams.update(rc)
        yield


def _export(name: str, ziel: Path, rc: dict[Any, Any]) -> bytes:
    with _rc(rc):
        speichere_arbeitsbild(
            ex.FAELLE[name],
            ziel,
            baue_stempel(dateiname="a", ansicht=name, git_hash="c"),
            ex.STIL,
        )
    return ziel.read_bytes()


@pytest.fixture(autouse=True)
def _fest(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")


def test_die_abweichenden_werte_weichen_vom_standard_ab() -> None:
    for k, v in ABWEICHEND.items():
        assert v != rcParamsDefault[k], k


def test_die_liste_der_schluessel_deckt_die_abweichenden_werte() -> None:
    assert set(ABWEICHEND) <= set(STANDARD_RC_SCHLUESSEL_2D)


@pytest.mark.parametrize("name", ANSICHTEN)
@pytest.mark.parametrize("schluessel", sorted(ABWEICHEND))
def test_2d_png_ist_bei_abweichendem_rc_schluessel_gleich_dem_standard(
    schluessel: str, name: str, tmp_path: Path
) -> None:
    standard = _export(name, tmp_path / "s.png", {})
    fremd = _export(name, tmp_path / "f.png", {schluessel: ABWEICHEND[schluessel]})
    assert fremd == standard


@pytest.mark.parametrize("endung", ["png", "pdf"])
@pytest.mark.parametrize("name", ANSICHTEN)
def test_2d_export_ist_bei_allen_abweichenden_schluesseln_zugleich_gleich_dem_standard(
    name: str, endung: str, tmp_path: Path
) -> None:
    standard = _export(name, tmp_path / f"s.{endung}", {})
    assert _export(name, tmp_path / f"f.{endung}", dict(ABWEICHEND)) == standard
