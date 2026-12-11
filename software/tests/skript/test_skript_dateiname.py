"""R-026: Parameter ``dateiname`` von ``messung(...)`` im Skript."""

from __future__ import annotations

from pathlib import Path

import pytest
from skript_hilfen import oeffne_sync, set_datei

from ldv_automation.ablauf.steuerung import DurchgangErgebnis


def test_skript_dateiname_und_standardname(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("A", set_datei(tmp_path), dateiname="Platte_oben")
        s.messung("B", set_datei(tmp_path))
        bericht = s.messen()
    assert bericht.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    namen = sorted(p.name for p in bericht.messdateien)
    assert namen == ["2026-11-02_Messergebnis.svd", "Platte_oben.svd"]


@pytest.mark.parametrize("name", ["a/b", "..\\x", "CON", "x*y", ""])
def test_skript_weist_ungueltigen_dateinamen_beim_anlegen_ab(tmp_path: Path, name: str) -> None:
    with oeffne_sync(tmp_path) as s, pytest.raises(ValueError, match="Dateiname"):
        s.messung("A", set_datei(tmp_path), dateiname=name)


def test_bericht_liefert_protokolle_und_dateien_in_messreihenfolge(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("1", set_datei(tmp_path), dateiname="B")
        s.messung("2", set_datei(tmp_path), dateiname="A")
        bericht = s.messen()
    assert [p.name for p in bericht.messprotokolle] == ["B.protokoll.json", "A.protokoll.json"]
    assert [p.name for p in bericht.messdateien] == ["B.svd", "A.svd"]
    assert [p["name"] for p in bericht.lese_messprotokolle()] == ["1", "2"]
