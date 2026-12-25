"""KORR-GUI #4: Export und Bild gehören zur Messung beim Klick, auch wenn im Dialog eine zweite
Messung fertig wird (Dialog klammert, Pfad, Daten und Antrieb stehen vor dem Dialog fest)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from gui_ausw_hilfen import PFAD, Bauer
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot
from test_gui_animation import animation, oeffne

from ldv_automation.gui import anzeige_auswerten as aa
from ldv_automation.gui.auswerten_reiter import AuswertenReiter

pytestmark = pytest.mark.gui

ZWEITE = "C:\\messungen\\zweite.svd"


@pytest.fixture
def reiter(baue: Bauer, qtbot: QtBot) -> tuple[AuswertenReiter, Any]:
    w, protokoll = baue()
    a = w.auswerten
    assert a is not None
    a.oeffne_datei(PFAD)
    qtbot.waitUntil(lambda: a.zustand is aa.AuswertenZustand.GELADEN, timeout=5000)
    qtbot.waitUntil(lambda: not a.laeuft(), timeout=5000)
    return a, protokoll


def _zweite_wird_im_dialog_fertig(a: AuswertenReiter, qtbot: QtBot) -> None:
    """Simuliert eine Zusatzmessung, die während des Dateidialogs fertig geladen wird."""
    a.messung_hinzufuegen(ZWEITE)
    for _ in range(5):
        a._abfrage()
        QApplication.processEvents()


def test_export_trifft_die_messung_beim_klick(
    reiter: tuple[AuswertenReiter, Any],
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a, protokoll = reiter
    antrieb_a = a._antrieb
    sicht: dict[str, object] = {}

    def waehle(_vorschlag: str) -> str:
        sicht["tiefe"] = a._dialog_tiefe
        _zweite_wird_im_dialog_fertig(a, qtbot)
        return str(tmp_path / "ex")

    monkeypatch.setattr(a, "_waehle_export_ziel", waehle)
    a.btn_export.click()
    assert sicht["tiefe"] == 1  # der Dateidialog ist als Dialog geklammert
    assert len(protokoll.export) == 1
    pfad, _basis, _sha, _baender, _ueberschreiben, antrieb = protokoll.export[0]
    assert pfad == PFAD  # nicht die im Dialog fertig gewordene zweite Messung
    assert antrieb == antrieb_a


def test_bild_trifft_die_messung_beim_klick(
    reiter: tuple[AuswertenReiter, Any],
    qtbot: QtBot,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a, _protokoll = reiter
    gesehen: dict[str, object] = {}

    def waehle(_vorschlag: str) -> str:
        gesehen["tiefe"] = a._dialog_tiefe
        _zweite_wird_im_dialog_fertig(a, qtbot)
        return str(tmp_path / "bild.png")

    def speichere(pfad: Path, stempel: Any) -> None:
        gesehen["pfad"] = a._datei_pfad
        gesehen["stempel"] = stempel

    monkeypatch.setattr(a, "_waehle_bild_ziel", waehle)
    monkeypatch.setattr(a.plot, "speichere", speichere)
    a.btn_bild.click()
    assert gesehen["tiefe"] == 1
    assert gesehen["pfad"] == PFAD  # beim Speichern ist noch die Messung vom Klick aktiv
    assert "probe.svd" in repr(gesehen["stempel"])


def test_cache_nutzt_die_annahmen_der_geladenen_datei(reiter: tuple[AuswertenReiter, Any]) -> None:
    """KORR-GUI-2 Befund 6: Der PaarCache am Reiter rechnet mit ``Geladen.annahmen`` (FG-08).

    Ohne sie gälten n_d = 7 und das Rechteckfenster unabhängig von der Datei.
    """
    a, _protokoll = reiter
    assert a._geladen is not None and a._cache is not None
    assert a._cache.annahmen is a._geladen.annahmen


def test_animationsbild_dialog_ist_geklammert(
    baue: Bauer, qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KORR-GUI-2 Befund 7: Der Dialog des Animationsbilds klammert bis zum Speichern."""
    a, _uhr = oeffne(baue, qtbot)
    animation(a)
    assert a._animation_sichtbar()
    tiefe: dict[str, int] = {}

    def waehle(_vorschlag: str) -> str:
        tiefe["wahl"] = a._dialog_tiefe
        return str(tmp_path / "an.png")

    def speichere(_pfad: Path, _stempel: Any) -> None:
        tiefe["speichern"] = a._dialog_tiefe

    monkeypatch.setattr(a, "_waehle_bild_ziel", waehle)
    monkeypatch.setattr(a.animation, "speichere", speichere)
    a.btn_bild.click()
    assert tiefe == {"wahl": 1, "speichern": 1}
    assert a._dialog_tiefe == 0
