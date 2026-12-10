"""Messprotokoll Schema 3 (SK-2): Felder ``quelle``/``skript``; Schema 2 bleibt lesbar."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ldv_automation.protokoll.messprotokoll import (
    FELDER_AB_SCHEMA_3,
    LESBARE_SCHEMA_VERSIONEN,
    PFLICHTFELDER,
    QUELLE_OBERFLAECHE,
    QUELLE_SKRIPT,
    SCHEMA_VERSION,
    lese_messprotokoll,
    schreibe_messprotokoll,
)


def _daten(version: int) -> dict[str, object]:
    felder = [f for f in PFLICHTFELDER if version >= 3 or f not in FELDER_AB_SCHEMA_3]
    daten: dict[str, object] = dict.fromkeys(felder)
    daten["schema_version"] = version
    return daten


def _schreibe(pfad: Path, daten: dict[str, object]) -> Path:
    pfad.write_text(json.dumps(daten), encoding="utf-8")
    return pfad


def test_schema_version_ist_3_und_neue_felder_stehen_im_protokoll() -> None:
    assert SCHEMA_VERSION == 3 and LESBARE_SCHEMA_VERSIONEN == (2, 3)
    assert FELDER_AB_SCHEMA_3 == ("quelle", "skript")
    assert "quelle" in PFLICHTFELDER and "skript" in PFLICHTFELDER
    assert (QUELLE_OBERFLAECHE, QUELLE_SKRIPT) == ("oberflaeche", "skript")


def test_schema_3_wird_geschrieben_und_gelesen(tmp_path: Path) -> None:
    daten = _daten(3)
    daten["quelle"] = "skript"
    daten["skript"] = {"pfad": "C:/m/x.py", "sha256": "ab" * 32, "grund": None}
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, daten)
    gelesen = lese_messprotokoll(pfad)
    assert gelesen["quelle"] == "skript"
    assert gelesen["skript"] == {"pfad": "C:/m/x.py", "sha256": "ab" * 32, "grund": None}
    assert tuple(gelesen) == PFLICHTFELDER


def test_schema_2_wird_nicht_mehr_geschrieben_aber_gelesen(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="schema_version muss 3"):
        schreibe_messprotokoll(tmp_path / "neu.json", {**_daten(3), "schema_version": 2})
    alt = _schreibe(tmp_path / "alt.protokoll.json", _daten(2))
    gelesen = lese_messprotokoll(alt)
    assert gelesen["schema_version"] == 2
    assert "quelle" not in gelesen and "skript" not in gelesen  # nichts wird erraten


@pytest.mark.parametrize(
    ("inhalt", "text"),
    [
        ("kein json", "kein gültiges JSON"),
        ("[1, 2]", "kein JSON-Objekt"),
        ('{"schema_version": 1}', "schema_version 1 nicht lesbar"),
        ('{"schema_version": 4}', "schema_version 4 nicht lesbar"),
        ('{"schema_version": true}', "nicht lesbar"),
        ('{"schema_version": 3}', "Pflichtfelder fehlen"),
    ],
)
def test_lesen_lehnt_unlesbares_ab(tmp_path: Path, inhalt: str, text: str) -> None:
    pfad = tmp_path / "x.json"
    pfad.write_text(inhalt, encoding="utf-8")
    with pytest.raises(ValueError, match=text):
        lese_messprotokoll(pfad)


def test_schema_3_ohne_quelle_ist_unvollstaendig(tmp_path: Path) -> None:
    daten = _daten(3)
    del daten["quelle"]
    with pytest.raises(ValueError, match="quelle"):
        lese_messprotokoll(_schreibe(tmp_path / "x.json", daten))


@pytest.mark.parametrize("version", [3.0, 2.0, True, "3", None])
def test_schema_version_nur_als_int_2_oder_3(tmp_path: Path, version: object) -> None:
    daten = {**_daten(3), "schema_version": version}
    with pytest.raises(ValueError, match="nicht lesbar"):
        lese_messprotokoll(_schreibe(tmp_path / "x.json", daten))
    with pytest.raises(ValueError, match="schema_version muss 3"):
        schreibe_messprotokoll(tmp_path / "y.json", daten)
