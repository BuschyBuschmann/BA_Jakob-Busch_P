"""Seite „Einstellungen“ (UI-1 bis UI-17, Qt offscreen, Marker ``gui``)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

import pytest
from gui_einstellungen_hilfen import (
    STUFEN,
    EinstellungenAttrappe,
    KernAttrappe,
    Lesung,
    ergebnis,
    feld,
)
from gui_hilfen import bild
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QFrame, QLineEdit, QTableWidget
from pytestqt.qtbot import QtBot

from ldv_automation.gui import stil
from ldv_automation.gui.einstellungen_felder import KanalTabelle, SperrCheck, SperrCombo
from ldv_automation.gui.einstellungen_modell import REITER_NAMEN, FeldZustand
from ldv_automation.gui.einstellungen_reiter import EinstellungenSeite
from ldv_automation.gui.hauptfenster import REITER_EINSTELLUNGEN, Hauptfenster
from ldv_automation.sitzung import DurchgangZustand

pytestmark = pytest.mark.gui

BW = "fft.bandbreite_hz"


@pytest.fixture
def seite(qtbot: QtBot) -> Callable[..., tuple[EinstellungenSeite, EinstellungenAttrappe]]:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]

    def bau(sitzung: Any = None, gelesen: bool = True, **kw: Any) -> tuple[EinstellungenSeite, Any]:
        s = sitzung or EinstellungenAttrappe(bild())
        w = EinstellungenSeite(s, **kw)
        qtbot.addWidget(w)
        w.resize(1100, 600)
        w.show()
        if gelesen and isinstance(s, EinstellungenAttrappe):
            w._lesen()
            w.aktualisiere()
        return w, s

    return bau


def _waehle(w: EinstellungenSeite, name: str) -> None:
    w.liste.setCurrentRow(REITER_NAMEN.index(name))


def _item(tab: Any, zeile: int, spalte: int) -> Any:
    item = tab.item(zeile, spalte)
    assert item is not None
    return item


def _item_kopf(tab: Any, spalte: int) -> str:
    item = tab.horizontalHeaderItem(spalte)
    assert item is not None
    return str(item.text())


def _zeile(w: EinstellungenSeite, schluessel: str) -> Any:
    return w.flaechen[w.stapel.currentIndex()].zeilen[schluessel]


def test_hauptfenster_dritter_reiter_ui1(qtbot: QtBot) -> None:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    s = EinstellungenAttrappe(bild())
    w = Hauptfenster(s, takt_ms=None)
    qtbot.addWidget(w)
    assert [w.reiter.tabText(i) for i in range(3)] == ["Messen", "Auswerten", "Einstellungen"]
    assert REITER_EINSTELLUNGEN == 2 and isinstance(w.einstellungen_seite, EinstellungenSeite)
    assert w.reiter.currentIndex() == 0
    assert w.editor is not None  # Editor unverändert vorhanden
    w.reiter.setCurrentIndex(REITER_EINSTELLUNGEN)
    assert w.reiter.currentWidget() is w.einstellungen_seite
    # ohne Kern der Sitzung: Reiter bleibt, zeigt Grund
    w2 = Hauptfenster(__import__("gui_hilfen").AttrappenSitzung(bild()), takt_ms=None)
    qtbot.addWidget(w2)
    assert w2.reiter.tabText(2) == "Einstellungen" and w2.einstellungen_seite is None


def _aktiv(w: Any, qtbot: QtBot) -> None:
    w.activateWindow()
    qtbot.waitUntil(lambda: w.window().isActiveWindow(), timeout=2000)


def test_reiterliste_ui2(seite: Any, qtbot: QtBot) -> None:
    w, _ = seite()
    assert [w.liste.item(i).text().split("\n")[0] for i in range(9)] == list(REITER_NAMEN)
    assert w.liste.width() == 160
    _aktiv(w, qtbot)
    w.liste.setFocus()
    QTest.keyClick(w.liste, Qt.Key.Key_Down)
    assert w.stapel.currentIndex() == 1
    QTest.keyClick(w.liste, Qt.Key.Key_Up)
    assert w.stapel.currentIndex() == 0
    for i in range(9):
        QTest.keyClick(
            w.liste, getattr(Qt.Key, f"Key_{i + 1}"), Qt.KeyboardModifier.ControlModifier
        )
        assert w.stapel.currentIndex() == i


def test_kopfleiste_ui3(seite: Any) -> None:
    w, _ = seite()
    assert w.rb_set.text() == ".set laden" and w.rb_neu.text() == "komplett neu"
    assert w.btn_lesen.text() == "Aus PSV zurücklesen"
    assert w.btn_speichern.text() == "Als .set speichern"
    assert w.btn_uebernehmen.text() == "Einstellungen übernehmen"
    assert w.pfad.isVisible() and w.btn_laden.isVisible()
    w.rb_neu.setChecked(True)
    assert not w.pfad.isVisible() and not w.btn_laden.isVisible()
    w.rb_set.setChecked(True)
    assert w.pfad.isVisible() and w.btn_laden.isVisible()


def test_set_laden_soll_gleich_ist_ui4(seite: Any) -> None:
    w, s = seite(gelesen=False)
    assert w.lbl_stand.text() == "Stand: noch nicht gelesen"
    _waehle(w, "Frequenz")
    assert _zeile(w, BW).ist.text() == "Noch nicht gelesen"
    w.pfad.setText("/tmp/a.set")
    w._laden()
    w.aktualisiere()
    assert s.befehle[-1] == ("lade_set_datei", __import__("pathlib").Path("/tmp/a.set"))
    assert w.lbl_stand.text() == "Stand: alle Soll = Ist"
    assert _zeile(w, BW).ist.text() == "5000" and _zeile(w, BW).soll.text() == "5000"
    assert "geändert" not in _zeile(w, BW).status.text()
    assert w.lbl_set_zaehler.text() == "0 Abweichungen von .set"


def test_aenderung_markiert_ui5(seite: Any) -> None:
    w, _ = seite()
    w.pfad.setText("/tmp/a.set")
    w._laden()
    w.aktualisiere()
    _waehle(w, "Frequenz")
    combo = _zeile(w, BW).eingabe
    assert isinstance(combo, SperrCombo) and combo.isEnabled()
    assert [combo.itemText(i) for i in range(combo.count())] == ["1250", "2500", "5000"]
    combo.setCurrentIndex(1)
    combo.activated.emit(1)
    assert "geändert" in _zeile(w, BW).status.text()
    assert "weicht von .set ab" in _zeile(w, BW).status.text()
    assert w.lbl_stand.text() == "1 Änderung nicht übernommen"
    assert w.lbl_set_zaehler.text() == "1 Abweichung von .set"
    assert w.btn_uebernehmen.isEnabled()
    assert "1 geändert" in w.liste.item(3).text()


def test_quellenwechsel_dialog_ui6(seite: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    w, _ = seite()
    _waehle(w, "Frequenz")
    c = _zeile(w, BW).eingabe
    c.setCurrentIndex(1)
    c.activated.emit(1)
    fragen: list[int] = []

    def antwort(nr: int, wert: bool) -> Callable[[], bool]:
        def f() -> bool:
            fragen.append(nr)
            return wert

        return f

    monkeypatch.setattr(w, "_frage_verwerfen", antwort(1, False))
    w.rb_neu.setChecked(True)  # Abbrechen
    assert fragen == [1] and w.rb_set.isChecked() and not w.rb_neu.isChecked()
    assert w.modell.anzahl_aenderungen() == 1  # nichts geändert
    monkeypatch.setattr(w, "_frage_verwerfen", antwort(2, True))
    w.rb_neu.setChecked(True)  # Verwerfen
    assert fragen == [1, 2] and w.rb_neu.isChecked()
    assert w.modell.anzahl_aenderungen() == 0
    w.aktualisiere()
    assert "aktuellen PSV-Zustand" in w.hinweisband.hinweis.text


def test_uebernehmen_ergebnis_ui7(seite: Any) -> None:
    w, s = seite()
    _waehle(w, "Frequenz")
    c = _zeile(w, BW).eingabe
    c.setCurrentIndex(1)
    c.activated.emit(1)
    QTest.mouseClick(w.btn_uebernehmen, Qt.MouseButton.LeftButton)
    assert s.geschrieben == [{BW: 2500.0}]
    assert not w.btn_uebernehmen.isEnabled() and "Schreibe" in w.hinweisband.hinweis.text
    s.ergebnis = ergebnis(
        s.nr, [feld(BW, 2500.0, 2000.0, "abweichung", einheit="Hz")], "abweichung"
    )
    s.werte[BW] = 2000.0
    w.aktualisiere()  # Ergebnis, danach Zurücklesen
    s.lesung = Lesung(s.nr, werte=dict(s.werte))
    w.aktualisiere()
    z = _zeile(w, BW)
    assert "eingerastet auf 2000 Hz" in z.status.text()
    assert (z.soll.text(), z.ist.text()) == ("2500", "2000")
    assert w.lbl_stand.text() == "1 Abweichung"


def test_abgelehnter_wert_ui8(seite: Any) -> None:
    w, s = seite()
    _waehle(w, "Allgemein")
    z = _zeile(w, "mittelung.anzahl")
    edit = z.eingabe
    assert isinstance(edit, QLineEdit)
    edit.setText("2")
    edit.editingFinished.emit()
    assert "≥ 3" in z.status.text() and edit.property("fehler") == "true"
    assert not w.btn_uebernehmen.isEnabled() and s.geschrieben == []
    other = _zeile(w, "allgemein.pca").eingabe
    assert isinstance(other, SperrCheck)
    other.setChecked(True)  # übrige Felder bleiben nutzbar
    assert w.btn_uebernehmen.isEnabled()
    QTest.mouseClick(w.btn_uebernehmen, Qt.MouseButton.LeftButton)
    assert s.geschrieben == [{"allgemein.pca": True}]


def test_stufen_leer_ui9(seite: Any) -> None:
    s = EinstellungenAttrappe(bild())
    w, _ = seite(sitzung=s, gelesen=False)
    from dataclasses import replace

    s.antwort_lesung = Lesung(0, werte=dict(s.werte), stufen=replace(STUFEN, bandbreiten_hz=()))
    w._lesen()
    w.aktualisiere()
    _waehle(w, "Frequenz")
    z = _zeile(w, BW)
    assert "Gerät meldet keine Stufen" in z.status.text()
    assert isinstance(z.eingabe, SperrCombo) and z.eingabe.gesperrt
    assert z.eingabe.focusPolicy() != Qt.FocusPolicy.NoFocus  # fokussierbar


def test_anzeigefelder_ui10(seite: Any) -> None:
    w, _ = seite()
    _waehle(w, "Fenster")
    tab = w.flaechen[4].tabelle
    assert isinstance(tab, KanalTabelle)
    item = _item(tab, 0, 1)  # Parameter
    assert not item.flags() & Qt.ItemFlag.ItemIsEditable
    assert item.flags() & Qt.ItemFlag.ItemIsSelectable  # fokussierbar
    assert "kommt aus .set" in item.toolTip()
    _waehle(w, "Trigger")
    z = _zeile(w, "trigger.gate_aux_in")
    assert z.eingabe.isReadOnly() and "Gate/AUX IN" in z.status.text()
    assert z.eingabe.focusPolicy() != Qt.FocusPolicy.NoFocus
    assert "nur Anzeige" in z.status.text()
    _waehle(w, "Vibrometer")
    z = _zeile(w, "vibrometer.hochpass")
    assert z.eingabe.isReadOnly() and "nur Anzeige" in z.status.text()
    _waehle(w, "Kanäle")
    assert "nur über .set oder PSV" in _zeile(w, "hardware.teds_sensoren").status.text()
    inv = _item(w.flaechen[1].tabelle, 0, 11)
    assert not inv.flags() & Qt.ItemFlag.ItemIsUserCheckable and "nur Anzeige" in inv.toolTip()


def test_feldfehler_klartext_ui11(seite: Any) -> None:
    w, s = seite()
    _waehle(w, "Kanäle")
    tab = w.flaechen[1].tabelle
    assert isinstance(tab, KanalTabelle)
    item = _item(tab, 8, 4)  # Kanal 9, Bereich
    item.setText("5")
    s.ergebnis = None
    QTest.mouseClick(w.btn_uebernehmen, Qt.MouseButton.LeftButton)
    s.ergebnis = ergebnis(
        s.nr,
        [
            feld(
                "kanal.9.eingangsbereich_v",
                5.0,
                1.0,
                "fehler",
                text="Der Kanal unterstützt keinen Eingangsbereich",
            )
        ],
        "teilweise",
    )
    # Das Rücklesen liefert den Wert des Fehlerfeldes nicht (sonst entfiele der Fehler).
    lesbar = {k: v for k, v in s.werte.items() if k != "kanal.9.eingangsbereich_v"}
    s.antwort_lesung = Lesung(0, werte=lesbar)
    w.aktualisiere()
    s.lesung = replace(s.antwort_lesung, anfrage=s.nr)
    w.aktualisiere()
    assert "Der Kanal unterstützt keinen Eingangsbereich" in _item(tab, 8, 4).toolTip()
    assert "Der Kanal unterstützt keinen Eingangsbereich" in _item(tab, 8, len(tab.spalten)).text()
    assert _item(tab, 8, 4).flags() & Qt.ItemFlag.ItemIsEditable  # Rest nutzbar
    assert _item(tab, 0, 4).flags() & Qt.ItemFlag.ItemIsEditable
    assert "Fehler" in w.liste.item(1).text()
    assert "1 Fehler, Rest übernommen" in w.hinweisband.hinweis.text


@pytest.mark.parametrize(
    ("aenderung", "grund"),
    [
        ({"dialog_offen": True}, "Einstellungsdialog in PSV schließen"),
        ({"durchgang": DurchgangZustand.LAEUFT}, "Messung läuft"),
        ({"verbindung": None}, "Kein Gerät verbunden"),
    ],
)
def test_gesamtsperre_ui12(seite: Any, aenderung: dict[str, Any], grund: str) -> None:
    w, s = seite()
    _waehle(w, "Frequenz")
    dialog = aenderung.pop("dialog_offen", False)
    s.dialog_offen = dialog
    if aenderung:
        s.setze(**aenderung)
    w.aktualisiere(s.bild)
    assert grund in w.hinweisband.hinweis.text
    assert not w.btn_uebernehmen.isEnabled() and not w.btn_laden.isEnabled()
    assert not w.btn_speichern.isEnabled()
    z = _zeile(w, BW)
    assert isinstance(z.eingabe, SperrCombo) and z.eingabe.gesperrt
    assert w.btn_lesen.isEnabled() is (aenderung.get("verbindung", 1) is not None)
    if "verbindung" in aenderung:
        assert z.ist.text() == "Kein Gerät verbunden"


def test_lesefehler_wiederholen_ui13(seite: Any) -> None:
    s = EinstellungenAttrappe(bild())
    s.antwort_lesung = Lesung(0, ok=False, meldung="Zeitüberschreitung", werte={})
    w, _ = seite(sitzung=s, gelesen=False)
    _waehle(w, "Frequenz")
    assert _zeile(w, BW).ist.text() == "Noch nicht gelesen"
    w._lesen()
    w.aktualisiere()
    assert "Zeitüberschreitung" in w.hinweisband.hinweis.text
    anzahl = s.nr
    w.aktualisiere()
    w.aktualisiere()
    assert s.nr == anzahl  # keine automatische Wiederholung
    s.antwort_lesung = None
    knopf = w.hinweisband.knopf("wiederholen")
    assert knopf is not None
    QTest.mouseClick(knopf, Qt.MouseButton.LeftButton)
    w.aktualisiere()
    assert s.nr == anzahl + 1 and _zeile(w, BW).ist.text() == "5000"
    assert w.hinweisband.hinweis is None


def test_ohne_leser_degradiert(seite: Any) -> None:
    w, _s = seite(sitzung=KernAttrappe(bild()), gelesen=False)
    assert not w.btn_lesen.isEnabled() and not w.btn_speichern.isEnabled()
    assert "Zurücklesen" in w.lbl_grund.text()
    _waehle(w, "Allgemein")
    assert _zeile(w, "mittelung.anzahl").ist.text() == "Noch nicht gelesen"
    edit = _zeile(w, "mittelung.anzahl").eingabe
    edit.setText("5")
    edit.editingFinished.emit()
    assert w.btn_uebernehmen.isEnabled()


def test_kanaltabelle_ui14(seite: Any) -> None:
    w, _ = seite()
    _waehle(w, "Kanäle")
    tab = w.flaechen[1].tabelle
    assert isinstance(tab, KanalTabelle)
    titel = [_item_kopf(tab, i) for i in range(tab.columnCount())]
    assert titel[:11] == [
        "Aktiv",
        "Ref",
        "Index",
        "Richtung",
        "Bereich",
        "Kopplung",
        "Impedanz",
        "IEPE",
        "Größe",
        "Faktor",
        "Einheit",
    ]
    assert titel[11:] == [
        "Inv.",
        "Name",
        "Kurzname",
        "Diff.",
        "Verz.",
        "Status",
    ]  # Brief-Erweiterung
    assert tab.rowCount() == 9
    assert _item(tab, 0, 14).flags() & Qt.ItemFlag.ItemIsUserCheckable  # Diff. schreibbar
    assert not _item(tab, 0, 15).flags() & Qt.ItemFlag.ItemIsEditable  # Verz. nur Anzeige
    assert tab.verticalHeaderItem(0).text().startswith("1")  # Kanalname im festen Kopf
    assert _item(tab, 0, 10).flags() & Qt.ItemFlag.ItemIsEditable == Qt.ItemFlag(0)  # Einheit
    assert _item(tab, 0, 0).flags() & Qt.ItemFlag.ItemIsUserCheckable
    assert tab.tabKeyNavigation()
    _item(tab, 0, 0).setCheckState(Qt.CheckState.Checked)  # Schreibweg über die Zelle
    assert w.modell.feld("kanal.1.aktiv").soll is True
    assert w.lbl_stand.text() == "1 Änderung nicht übernommen"


def test_generator_formular_ui15(seite: Any) -> None:
    w, _ = seite()
    _waehle(w, "Generator")
    fl = w.flaechen[8]
    assert set(fl.zeilen) == {
        "generator.signalform",
        "generator.amplitude_v",
        "generator.offset_v",
        "generator.signal_begrenzen",
    }
    assert fl.hinweis_label is not None and "Von/Bis" in fl.hinweis_label.text()
    for z in fl.zeilen.values():
        assert getattr(z.eingabe, "isReadOnly", lambda: True)()
    # Signalform Sweep zeigt die Sweep-Felder
    w.modell.feld("generator.signalform").ist = "Sweep"
    w._baue_flaeche(8)
    assert "generator.sweep_zeit_s" in w.flaechen[8].zeilen
    assert "generator.frequenz_hz" not in w.flaechen[8].zeilen


def test_messmodus_ui16(seite: Any) -> None:
    w, _ = seite(gelesen=False)
    _waehle(w, "Allgemein")
    z = _zeile(w, "allgemein.modus")
    assert z.eingabe.text() == "FFT" and z.eingabe.isReadOnly()
    assert "Modus fest" in z.status.text() and "nur Anzeige" in z.status.text()


def test_tastatur_ui17(seite: Any, qtbot: QtBot) -> None:
    w, s = seite()
    _aktiv(w, qtbot)
    _waehle(w, "Allgemein")
    w.liste.setFocus()
    # Strg+Enter nur im nicht gesperrten Zustand mit Änderung
    QTest.keyClick(w.liste, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    assert s.geschrieben == []
    check = _zeile(w, "allgemein.pca").eingabe
    assert isinstance(check, QCheckBox)
    check.setChecked(True)
    QTest.keyClick(w.liste, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    assert s.geschrieben == [{"allgemein.pca": True}]
    s.ergebnis = ergebnis(s.nr, [feld("allgemein.pca", True, True)])
    w.aktualisiere()
    w.aktualisiere()
    s.dialog_offen = True
    w.aktualisiere()
    check.setChecked(False)
    assert check.isChecked() is True  # gesperrt: Rücksprung auf Zustand
    QTest.keyClick(w.liste, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
    assert len(s.geschrieben) == 1
    # Fokusrahmen 2 px C_AKZENT im Stil
    from ldv_automation.gui import tokens as t

    assert f"border: 2px solid {t.C_AKZENT}" in stil.QSS
    for typ in (
        "QPushButton:focus",
        "QComboBox:focus",
        "QLineEdit:focus",
        "QTableWidget:focus",
        "QListWidget:focus",
        "QCheckBox:focus",
        "QRadioButton:focus",
    ):
        assert typ in stil.QSS
    # Gesperrte Eingaben bleiben fokussierbar
    assert check.focusPolicy() != Qt.FocusPolicy.NoFocus


def test_tabellentasten_ui17(seite: Any, qtbot: QtBot) -> None:
    w, _ = seite()
    _waehle(w, "Kanäle")
    tab = w.flaechen[1].tabelle
    tab.setCurrentCell(0, 12)  # Name
    tab.setFocus()
    QTest.keyClick(tab, Qt.Key.Key_Right)
    assert tab.currentColumn() == 13
    QTest.keyClick(tab, Qt.Key.Key_Left)
    QTest.keyClick(tab, Qt.Key.Key_F2)
    assert tab.state() == QTableWidget.State.EditingState
    QTest.keyClick(tab.focusWidget(), Qt.Key.Key_Escape)
    assert tab.state() == QTableWidget.State.NoState
    QTest.keyClick(tab, Qt.Key.Key_Return)  # Enter bearbeitet ebenfalls
    assert tab.state() == QTableWidget.State.EditingState
    QTest.keyClick(tab.focusWidget(), Qt.Key.Key_Escape)
    assert w.modell.feld("kanal.1.name").soll == w.modell.feld("kanal.1.name").ist


def test_tab_reihenfolge_ui17(seite: Any, qtbot: QtBot) -> None:
    w, _ = seite()
    _aktiv(w, qtbot)
    w.rb_set.setFocus()
    kette = []
    for _ in range(5):
        w.focusNextChild()
        kette.append(QApplication.focusWidget())
    # Laden (kein Pfad) und Übernehmen (keine Änderung) sind gesperrt und werden übersprungen
    assert kette[:4] == [w.pfad, w.btn_durchsuchen, w.btn_lesen, w.btn_speichern]
    assert kette[4] is w.liste


START = "fft.start_frequenz_hz"
FAKTOR = "kanal.1.kalibrierfaktor_si_je_v"
LANG = 1234.56789


def test_durchtabben_feld_erzeugt_keine_aenderung(seite: Any) -> None:
    w, s = seite(gelesen=False)
    s.werte[START] = LANG
    w._lesen()
    w.aktualisiere()
    _waehle(w, "Frequenz")
    edit = _zeile(w, START).eingabe
    assert edit.text() == "1234.57"  # Anzeige mit 6 Stellen gerundet
    edit.setFocus()
    edit.editingFinished.emit()  # Durchtabben ohne Eingabe
    assert w.modell.feld(START).soll == LANG and w.modell.aenderungen() == {}
    assert w.lbl_stand.text() != "1 Änderung nicht übernommen"
    edit.setText("1234.5")  # echte Eingabe wird gemeldet
    edit.editingFinished.emit()
    assert w.modell.aenderungen() == {START: 1234.5}


def test_durchtabben_tabellenzelle_erzeugt_keine_aenderung(seite: Any) -> None:
    w, s = seite(gelesen=False)
    s.werte[FAKTOR] = LANG
    w._lesen()
    w.aktualisiere()
    _waehle(w, "Kanäle")
    tab = w.flaechen[1].tabelle
    item = _item(tab, 0, 9)
    assert item.text() == "1234.57"
    tab.itemChanged.emit(item)  # Qt meldet beim Verlassen des Editors ohne Änderung
    assert w.modell.feld(FAKTOR).soll == LANG and w.modell.aenderungen() == {}
    item.setText("2.5")  # echte Eingabe
    assert w.modell.aenderungen() == {FAKTOR: 2.5}
    item.setText("2.5")  # unverändert: keine zweite Meldung
    assert w.modell.anzahl_aenderungen() == 1


def test_editorfelder_im_hauptfenster_nur_lesbar(qtbot: QtBot) -> None:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    s = EinstellungenAttrappe(bild())
    fenster = Hauptfenster(s, takt_ms=None)
    qtbot.addWidget(fenster)
    w = fenster.einstellungen_seite
    assert w is not None
    w._lesen()
    w.aktualisiere()
    for schluessel, reiter in (
        ("fft.bandbreite_hz", "Frequenz"),
        ("fft.linien", "Frequenz"),
        ("mittelung.anzahl", "Allgemein"),
        ("mittelung.typ", "Allgemein"),
    ):
        _waehle(w, reiter)
        z = _zeile(w, schluessel)
        a = w.modell.anzeige(schluessel)
        assert not a.editierbar and a.zustand is FeldZustand.GESPERRT, schluessel
        assert "im Reiter Messen einzustellen" in z.status.text(), schluessel
    assert w.modell.anzeige("fft.start_frequenz_hz").editierbar


def test_stand_unbekannt_nach_lesefehler(seite: Any) -> None:
    w, s = seite()
    assert w.lbl_stand.text() == "Stand: alle Soll = Ist"
    s.antwort_lesung = Lesung(0, ok=False, meldung="Zeitüberschreitung", werte={})
    w._lesen()
    w.aktualisiere()
    assert w.lbl_stand.text() == "Stand unbekannt"


def test_gruppenrahmen_selektor_gueltig_und_tabellenhoehe(seite: Any) -> None:
    w, _ = seite()
    _waehle(w, "SE")
    namen = [
        r.objectName()
        for r in w.flaechen[6].widget().findChildren(QFrame)
        if r.objectName().startswith("gruppe_")
    ]
    assert namen and all(n.isascii() and n.replace("_", "").isalnum() for n in namen)
    _waehle(w, "Kanäle")
    tab = w.flaechen[1].tabelle
    assert tab.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert tab.height() >= tab.rowCount() * tab.verticalHeader().defaultSectionSize()


def test_sperrstatus_kurz_und_deaktivierter_primaerknopf(seite: Any) -> None:
    w, s = seite()
    _waehle(w, "Frequenz")
    s.setze(durchgang=DurchgangZustand.LAEUFT)
    w.aktualisiere(s.bild)
    status = _zeile(w, BW).status.text()
    assert status.endswith("gesperrt: Messung läuft") and len(status) < 40
    assert 'QPushButton[art="primaer_gefuellt"]:disabled' in stil.QSS


def test_textgleiche_bewusste_eingabe_gilt_nicht_als_aenderung(seite: Any) -> None:
    w, s = seite(gelesen=False)
    s.werte[START] = LANG
    w._lesen()
    w.aktualisiere()
    _waehle(w, "Frequenz")
    edit = _zeile(w, START).eingabe
    edit.setText("1234.57")  # identisch zum angezeigten (gerundeten) Text
    edit.editingFinished.emit()
    assert w.modell.aenderungen() == {}  # Grenze: textgleich = keine Änderung
    edit.setText("1234.6")
    edit.editingFinished.emit()
    assert w.modell.aenderungen() == {START: 1234.6}
