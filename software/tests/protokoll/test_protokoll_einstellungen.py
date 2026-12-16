"""Optionales Messprotokollfeld ``einstellungen`` (R-090, M4); Schema bleibt 3."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ldv_automation.protokoll.messprotokoll import (
    PFLICHTFELDER,
    SCHEMA_VERSION,
    lese_messprotokoll,
    schreibe_messprotokoll,
)


def _daten() -> dict[str, object]:
    daten: dict[str, object] = dict.fromkeys(PFLICHTFELDER)
    daten["schema_version"] = SCHEMA_VERSION
    return daten


def test_optionales_feld_steht_nach_den_pflichtfeldern_und_ist_lesbar(tmp_path: Path) -> None:
    daten = _daten()
    daten["einstellungen"] = {"angewendet": {"felder": [{"soll": float("nan")}]}, "hinweis": "x"}
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, daten)
    gelesen = lese_messprotokoll(pfad)
    assert tuple(gelesen) == (*PFLICHTFELDER, "einstellungen")  # psv_prozesse nur bei Prüfung
    assert SCHEMA_VERSION == 4
    assert gelesen["einstellungen"]["angewendet"]["felder"][0]["soll"] == "NaN"  # type: ignore[index]


def test_ohne_das_feld_bleibt_alles_wie_bisher(tmp_path: Path) -> None:
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, _daten())
    assert tuple(json.loads(pfad.read_text("utf-8"))) == PFLICHTFELDER
    assert tuple(lese_messprotokoll(pfad)) == PFLICHTFELDER


def test_unbekannte_felder_bleiben_verboten(tmp_path: Path) -> None:
    daten = _daten()
    daten["quatsch"] = 1
    with pytest.raises(ValueError, match="unbekannt"):
        schreibe_messprotokoll(tmp_path / "p.json", daten)
