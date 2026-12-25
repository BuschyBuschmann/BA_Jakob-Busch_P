"""KORR-GUI-3 MINOR 2: Die γ²-Zeile in Ansicht 4 wird von der Farbleiste nicht verdeckt."""

from __future__ import annotations

import dataclasses

import pytest
from gui_ausw_hilfen import PFAD, Bauer, synth_geladen
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot
from test_gui_auswerten import lade

from ldv_automation.auswertung.annahmen import Annahmen

pytestmark = pytest.mark.gui

#: Altbestand: der Text „Phase gegen Ref1“ ohne γ² = NaN überlappt bei 1100 x 680 um 49 px (Messung
#: REV-GUI-3); er darf nicht schlechter werden.
ALTBESTAND_1100_PX = 49.0

FAELLE = {
    "n_d_1_mit_ungueltigem_punkt": Annahmen(n_d=1, gueltig=(True, True, True, False)),
    "gemischt": Annahmen(n_d=(1, 1, 7, 7)),
    "n_d_1": Annahmen(n_d=1),
}


def ueberlappung_px(a: object) -> float:
    z = a.plot.zeichnung  # type: ignore[attr-defined]
    assert z is not None
    z.figure.draw_without_rendering()
    text = z.hilfsobjekte["punktzahl"].get_window_extent()
    leiste = z.hilfsobjekte["farbleiste"].ax.get_window_extent()
    waagrecht = min(text.x1, leiste.x1) - max(text.x0, leiste.x0)
    if waagrecht <= 0:
        return 0.0
    return float(max(0.0, leiste.y1 - text.y0))


@pytest.mark.parametrize("fall", list(FAELLE))
@pytest.mark.parametrize(("breite", "hoehe"), [(1366, 768), (1100, 680)])
def test_gamma2_zeile_wird_von_der_farbleiste_nicht_verdeckt(
    baue: Bauer, qtbot: QtBot, fall: str, breite: int, hoehe: int
) -> None:
    w, prot = baue()
    prot.geladen[PFAD] = dataclasses.replace(synth_geladen(), annahmen=FAELLE[fall])
    a = lade(qtbot, w)
    w.resize(breite, hoehe)
    a.btn_ansicht[4].click()
    a.auswahl_sf.rb_komp["Z"].setChecked(True)
    a.auswahl_sf.rb_groesse_phase_ref.setChecked(True)
    QApplication.processEvents()
    qtbot.wait(100)
    z = a.plot.zeichnung
    assert z is not None and z.hilfsobjekte["anzahl_nicht_pruefbar"] >= 1
    ue = ueberlappung_px(a)
    assert ue <= (0.0 if breite == 1366 else ALTBESTAND_1100_PX)
