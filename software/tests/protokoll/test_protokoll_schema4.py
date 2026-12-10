"""Messprotokoll Schema 4 (PL-090 M9, ADR-036): Pflichtfeld ``anregung``; Schema 2 und 3 lesbar."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ldv_automation.protokoll.messprotokoll import (
    FELDER_AB_SCHEMA_3,
    FELDER_AB_SCHEMA_4,
    LESBARE_SCHEMA_VERSIONEN,
    PFLICHTFELDER,
    QUELLE_OBERFLAECHE,
    QUELLE_SKRIPT,
    SCHEMA_VERSION,
    lese_messprotokoll,
    schreibe_messprotokoll,
)


def _daten(version: int) -> dict[str, object]:
    felder = [
        f
        for f in PFLICHTFELDER
        if (version >= 3 or f not in FELDER_AB_SCHEMA_3)
        and (version >= 4 or f not in FELDER_AB_SCHEMA_4)
    ]
    daten: dict[str, object] = dict.fromkeys(felder)
    daten["schema_version"] = version
    return daten


def _schreibe(pfad: Path, daten: dict[str, object]) -> Path:
    pfad.write_text(json.dumps(daten), encoding="utf-8")
    return pfad


def test_schema_version_ist_4_und_neue_felder_stehen_im_protokoll() -> None:
    assert SCHEMA_VERSION == 4 and LESBARE_SCHEMA_VERSIONEN == (2, 3, 4)
    assert FELDER_AB_SCHEMA_3 == ("quelle", "skript")
    assert FELDER_AB_SCHEMA_4 == ("anregung",)
    assert "quelle" in PFLICHTFELDER and "skript" in PFLICHTFELDER and "anregung" in PFLICHTFELDER
    assert (QUELLE_OBERFLAECHE, QUELLE_SKRIPT) == ("oberflaeche", "skript")


def test_schema_4_wird_geschrieben_und_gelesen(tmp_path: Path) -> None:
    daten = _daten(4)
    daten["quelle"] = "skript"
    daten["skript"] = {"pfad": "C:/m/x.py", "sha256": "ab" * 32, "grund": None}
    daten["anregung"] = {"proben": [{"anfrage": 1, "phase": "beendet"}], "hinweise": []}
    pfad = tmp_path / "p.protokoll.json"
    schreibe_messprotokoll(pfad, daten)
    gelesen = lese_messprotokoll(pfad)
    assert gelesen["quelle"] == "skript"
    assert gelesen["anregung"] == {"proben": [{"anfrage": 1, "phase": "beendet"}], "hinweise": []}
    assert tuple(gelesen) == PFLICHTFELDER


def test_anregung_null_ist_gueltig_und_fehlen_ist_unvollstaendig(tmp_path: Path) -> None:
    schreibe_messprotokoll(tmp_path / "a.json", _daten(4))  # anregung = null: keine Probe
    assert lese_messprotokoll(tmp_path / "a.json")["anregung"] is None
    ohne = _daten(4)
    del ohne["anregung"]
    with pytest.raises(ValueError, match="anregung"):
        schreibe_messprotokoll(tmp_path / "b.json", ohne)
    with pytest.raises(ValueError, match="anregung"):
        lese_messprotokoll(_schreibe(tmp_path / "c.json", ohne))


def test_schema_2_und_3_werden_nicht_mehr_geschrieben_aber_gelesen(tmp_path: Path) -> None:
    for alt_version in (2, 3):
        with pytest.raises(ValueError, match="schema_version muss 4"):
            schreibe_messprotokoll(
                tmp_path / f"neu{alt_version}.json", {**_daten(4), "schema_version": alt_version}
            )
    drei = lese_messprotokoll(_schreibe(tmp_path / "drei.protokoll.json", _daten(3)))
    assert drei["schema_version"] == 3 and "anregung" not in drei  # nichts wird erraten
    zwei = lese_messprotokoll(_schreibe(tmp_path / "zwei.protokoll.json", _daten(2)))
    assert zwei["schema_version"] == 2
    assert "quelle" not in zwei and "skript" not in zwei and "anregung" not in zwei


@pytest.mark.parametrize(
    ("inhalt", "text"),
    [
        ("kein json", "kein gültiges JSON"),
        ("[1, 2]", "kein JSON-Objekt"),
        ('{"schema_version": 1}', "schema_version 1 nicht lesbar"),
        ('{"schema_version": 5}', "schema_version 5 nicht lesbar"),
        ('{"schema_version": true}', "nicht lesbar"),
        ('{"schema_version": 4}', "Pflichtfelder fehlen"),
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


@pytest.mark.parametrize("version", [4.0, 3.0, 2.0, True, "4", None])
def test_schema_version_nur_als_int_2_3_oder_4(tmp_path: Path, version: object) -> None:
    daten = {**_daten(4), "schema_version": version}
    with pytest.raises(ValueError, match="nicht lesbar"):
        lese_messprotokoll(_schreibe(tmp_path / "x.json", daten))
    with pytest.raises(ValueError, match="schema_version muss 4"):
        schreibe_messprotokoll(tmp_path / "y.json", daten)
