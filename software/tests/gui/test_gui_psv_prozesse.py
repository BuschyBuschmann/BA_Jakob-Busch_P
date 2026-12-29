"""R-002 (B3a): Prozesswarnung im Startdialog (Messen) und im Trockenlauf-Dialog (Qt).

Ausführen: ``QT_QPA_PLATFORM=offscreen uv run pytest -o addopts="" -m gui`` mit dieser Datei.
Die Warnung blockiert den Start nie. Die Prüfung läuft im Hintergrund (#11); diese Tests nutzen
den ``DirektAusfuehrer`` (synchron), die Zustandsübergänge stehen in
``test_gui_psv_hintergrund.py``.
"""

from __future__ import annotations

from typing import Any

import pytest
from gui_ausw_hilfen import DirektAusfuehrer
from gui_hilfen import AttrappenSitzung, bild, eintrag, vorschau_zu
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QMessageBox
from pytestqt.qtbot import QtBot
from test_gui_fenster import baue as baue
from test_gui_fenster import klicke

from ldv_automation.gui.dialoge import DurchgangStartenDialog
from ldv_automation.psv_prozesse import ProzessStand
from ldv_automation.sitzung import Betriebsart

pytestmark = pytest.mark.gui

ZWEI = ProzessStand(prozessname="PSV.exe", pids=(8932, 9992))
NULL = ProzessStand(prozessname="PSV.exe")
EIN = ProzessStand(prozessname="PSV.exe", pids=(9992,))
NICHT_LESBAR = ProzessStand(
    prozessname="PSV.exe", lesbar=False, grund="Prozessliste nur unter Windows lesbar"
)


def _messen(prozesse: ProzessStand | None) -> AttrappenSitzung:
    m = eintrag(name="A")
    s = AttrappenSitzung(
        bild(
            betriebsart=Betriebsart.MESSEN,
            eintraege=[m],
            start_vorschau=vorschau_zu([m]),
        )
    )
    s.prozesse = prozesse
    return s


@pytest.mark.parametrize(
    ("prozesse", "sichtbar", "teil"),
    [
        (ZWEI, True, "Es laufen 2 PSV-Prozesse (PIDs 8932, 9992)"),
        (NICHT_LESBAR, True, "PSV-Prozessliste nicht lesbar"),
        (NULL, True, "Kein Prozess „PSV.exe“ gefunden"),
        (EIN, False, ""),
        (None, False, ""),
    ],
)
def test_startdialog_zeigt_prozesswarnung_nur_bei_bedarf_und_blockiert_nicht(
    baue: Any, qtbot: QtBot, prozesse: ProzessStand | None, sichtbar: bool, teil: str
) -> None:
    s = _messen(prozesse)
    w, dialoge = baue(s, ausfuehrer=DirektAusfuehrer())
    gesehen: dict[str, Any] = {}

    def bestaetigen(d: QDialog) -> None:
        assert isinstance(d, DurchgangStartenDialog)
        gesehen["sichtbar"] = not d.prozess_warnung.isHidden()
        gesehen["text"] = d.prozess_warnung.text()
        assert d.prozess_warnung.property("art") == "warn"  # Warnstil, nicht rot
        d.eingabe.setText("MESSEN")
        assert d.btn_starten.isEnabled()  # nie blockiert
        d.btn_starten.click()

    dialoge.aktionen.append(bestaetigen)
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)
    assert gesehen["sichtbar"] is sichtbar and teil in gesehen["text"]
    assert s.befehle == [("starte", "messen", True)]  # Start erfolgt trotz Warnung


def test_trockenlauf_dialog_nennt_die_warnung_und_startet_trotzdem(baue: Any, qtbot: QtBot) -> None:
    s = AttrappenSitzung(bild(betriebsart=Betriebsart.TROCKENLAUF, eintraege=[eintrag()]))
    s.prozesse = ZWEI
    w, dialoge = baue(s, ausfuehrer=DirektAusfuehrer())
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)
    box = dialoge.gesehen[-1]
    assert isinstance(box, QMessageBox)
    assert "Es laufen 2 PSV-Prozesse (PIDs 8932, 9992)" in box.informativeText()
    assert s.befehle == [("starte", "trockenlauf", False)]


def test_trockenlauf_dialog_ohne_warnung_hat_keinen_zusatztext(baue: Any, qtbot: QtBot) -> None:
    s = AttrappenSitzung(bild(betriebsart=Betriebsart.TROCKENLAUF, eintraege=[eintrag()]))
    s.prozesse = EIN
    w, dialoge = baue(s, ausfuehrer=DirektAusfuehrer())
    dialoge.aktionen.append(klicke("Abbrechen"))
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)
    box = dialoge.gesehen[-1]
    assert isinstance(box, QMessageBox) and box.informativeText() == ""


def test_simulator_fragt_keine_prozesse_ab(baue: Any, qtbot: QtBot) -> None:
    s = AttrappenSitzung(bild(eintraege=[eintrag()]))
    s.prozesse = ZWEI
    w, dialoge = baue(s, ausfuehrer=DirektAusfuehrer())
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)
    assert dialoge.gesehen == [] and s.befehle == [("starte", "simulator", False)]
