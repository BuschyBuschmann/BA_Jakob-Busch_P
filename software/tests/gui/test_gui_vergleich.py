"""Ansicht 6 „Vergleich“ in der Oberfläche (B1, R-075, R-076; UI-1 bis UI-19).

Synthetische Messungen A (4 Punkte, 64 Linien), B und C (3 Punkte, 32 Linien, Label 10 bis 12),
D wie A. Der Job ``vergleich_job`` rechnet echt; nur ``lade_svd`` liefert die synthetischen
Dateien. Aufträge laufen über ``SteuerbarerAusfuehrer``; der Test bestimmt, wann sie fertig sind.
"""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from gui_ausw_hilfen import Bauer, SteuerbarerAusfuehrer, synth_geladen
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabBar,
    QTableView,
    QWidget,
)
from test_gui_ansicht_5 import geladen_klein

from ldv_automation.auswertung import jobs
from ldv_automation.auswertung.jobs import VergleichErgebnis, vergleich_job
from ldv_automation.auswertung.vergleich import HINWEIS_PHASENKONVENTION
from ldv_automation.gui import anzeige_vergleich as av
from ldv_automation.gui import auswerten_reiter
from ldv_automation.gui import tokens as t
from ldv_automation.gui.auswerten_reiter import AuswertenReiter
from ldv_automation.gui.hauptfenster import Hauptfenster
from ldv_automation.hintergrund import AuftragFehler

pytestmark = pytest.mark.gui

DATEIEN = {
    "A": "C:\\messungen\\a.svd",
    "B": "C:\\messungen\\b.svd",
    "C": "C:\\messungen\\c.svd",
    "D": "C:\\messungen\\d.svd",
}


def _bereit(a: AuswertenReiter, ausf: SteuerbarerAusfuehrer) -> None:
    """Gibt alle Lese- und Prüfaufträge frei (nicht den Vergleich) und fragt ab."""
    for _ in range(6):
        for auftrag in ausf.auftraege:
            if auftrag.funktion is not vergleich_job:
                auftrag.freigegeben = True
        a._abfrage()


@pytest.fixture
def lade(monkeypatch: pytest.MonkeyPatch) -> None:
    """``vergleich_job`` liest die synthetischen Dateien statt echter ``.svd``."""

    def fake(pfad: str) -> Any:
        if pfad == DATEIEN["B"] or pfad == DATEIEN["C"]:
            return geladen_klein(pfad)
        return synth_geladen(pfad=pfad)

    monkeypatch.setattr(jobs, "lade_svd", fake)


def aufbau(
    baue: Bauer, anzahl: int = 3
) -> tuple[AuswertenReiter, SteuerbarerAusfuehrer, Hauptfenster]:
    ausf = SteuerbarerAusfuehrer()
    w, prot = baue(ausf)
    a = w.auswerten
    assert a is not None
    for name in ("B", "C", "D"):
        prot.geladen[DATEIEN[name]] = geladen_klein(DATEIEN[name])
    a.oeffne_datei(DATEIEN["A"])
    _bereit(a, ausf)
    for name in ("B", "C", "D")[: anzahl - 1]:
        a.messung_hinzufuegen(DATEIEN[name])
        _bereit(a, ausf)
    assert len(a.messungen) == anzahl
    return a, ausf, w


def ansicht_6(a: AuswertenReiter) -> None:
    a.btn_ansicht[6].click()
    assert a.ansicht == 6


def waehle(a: AuswertenReiter, *namen: str) -> None:
    """Hakt die Messungen mit den Kurznamen in dieser Reihenfolge an."""
    for name in namen:
        messung = next(m for m in a.messungen.alle if m.kurzname == name)
        a.vergleich._kaesten[messung.id].setChecked(True)


def vergleich_auftrag(ausf: SteuerbarerAusfuehrer) -> Any:
    return next(x for x in reversed(ausf.auftraege) if x.funktion is vergleich_job)


def anzahl_vergleiche(ausf: SteuerbarerAusfuehrer) -> int:
    return sum(1 for x in ausf.auftraege if x.funktion is vergleich_job)


def berechne(a: AuswertenReiter, ausf: SteuerbarerAusfuehrer) -> Any:
    a.vergleich.btn_berechnen.click()
    auftrag = vergleich_auftrag(ausf)
    auftrag.freigegeben = True
    a._abfrage()
    return auftrag


def fertig(baue: Bauer, anzahl: int = 2) -> tuple[AuswertenReiter, SteuerbarerAusfuehrer]:
    a, ausf, _ = aufbau(baue, anzahl)
    ansicht_6(a)
    waehle(a, *"ABC"[:anzahl])
    berechne(a, ausf)
    assert a._vergleich_zustand is av.VergleichZustand.FERTIG
    return a, ausf


def texte(widget: QWidget) -> list[str]:
    return [x.text() for x in widget.findChildren(QLabel)]


# --- UI-1, UI-2 ---------------------------------------------------------------------------


def test_ui_1_ansichtswahl_knopf_taste_und_ansichten_1_bis_5_unveraendert(
    lade: None, baue: Bauer
) -> None:
    a, _, w = aufbau(baue, 2)
    knopf = a.btn_ansicht[6]
    assert knopf.text() == "6 Vergleich" and knopf.accessibleName() == "Ansicht 6: Vergleich"
    assert knopf.isEnabled() and a.act_ansicht[6].shortcut().toString() == "Ctrl+6"
    w.activateWindow()
    QTest.keyClick(w, Qt.Key.Key_6, Qt.KeyboardModifier.ControlModifier)
    assert a.ansicht == 6 and knopf.isChecked() and a.vergleich.isVisible()
    for nr in (1, 2, 3, 4, 5):
        a.btn_ansicht[nr].click()
        assert a.ansicht == nr and a._mitte_stapel.currentIndex() == 0
        assert not a.vergleich.isVisible() and a.btn_ansicht[nr].isChecked()
        assert a.auswahlspalte.isVisible()
    knopf.click()
    assert a.vergleich.isVisible() and not a.auswahlspalte.isVisible()


def test_ui_2_layout_links_rechts_und_rahmen_bleibt(lade: None, baue: Bauer) -> None:
    a, _, w = aufbau(baue, 2)
    ansicht_6(a)
    v = a.vergleich
    assert t.BREITE_VERGLEICHSSPALTE_PX == 340 and v.spalte.width() == 340
    assert v.spalte.verticalScrollBarPolicy() != Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    for sichtbar in (a.btn_oeffnen, a.parameterzeile, a.btn_ansicht[6], a.lbl_pruefung):
        assert sichtbar.isVisible()
    assert a.findChild(QWidget, "fusszeile").isVisible()  # type: ignore[union-attr]
    for kind in (v.band, v.lbl_fortschritt, v.reiter, v.btn_berechnen, v.btn_abbrechen):
        assert kind.isVisible()
    assert v.band.height() >= t.HOEHE_HINWEISBAND_PX
    assert v.findChild(QWidget, "vergleich_fortschritt").height() == t.HOEHE_FORTSCHRITT_PX  # type: ignore[union-attr]
    assert [v.reiter.tabText(i) for i in range(v.reiter.count())] == ["Kennwerte", "MAC"]
    assert v.spalte.geometry().right() < v.reiter.mapTo(v, QPoint(0, 0)).x()
    titel = [x for x in texte(v) if x in ("Messungen", "Parameter")]
    assert titel == ["Messungen", "Parameter"]
    assert w.isVisible()


# --- UI-3 bis UI-8 ------------------------------------------------------------------------


def test_ui_3_leertexte(lade: None, baue: Bauer) -> None:
    a, _, _ = aufbau(baue, 2)
    ansicht_6(a)
    leer = av.TEXT_LEER
    assert leer == "Noch kein Vergleich. Wähle links zwei Messungen und starte „Berechnen“."
    assert a.vergleich.tabelle_kennwerte.leer.text() == leer
    assert a.vergleich.tabelle_mac.leer.text() == leer
    assert a.vergleich.tabelle_kennwerte.currentIndex() == 0
    # nur eine bereite Messung
    a1, _, _ = aufbau(baue, 1)
    ansicht_6(a1)
    assert a1.vergleich.tabelle_kennwerte.leer.text() == (
        "Zum Vergleichen mindestens zwei Messungen öffnen."
    )


def test_ui_4_auswahl_bezug_und_sperre_ab_drei(lade: None, baue: Bauer) -> None:
    a, ausf, _ = aufbau(baue, 4)
    ansicht_6(a)
    v = a.vergleich
    assert len(v._kaesten) == 4
    assert not v.btn_berechnen.isEnabled()
    assert v.btn_berechnen.toolTip() == "Mindestens zwei Messungen wählen"
    waehle(a, "C")
    assert v.btn_berechnen.toolTip() == "Mindestens zwei Messungen wählen"
    waehle(a, "A")
    assert v.btn_berechnen.isEnabled()
    ids = {m.kurzname: m.id for m in a.messungen.alle}
    assert v._kaesten[ids["C"]].text() == "C (Bezug)" and v._kaesten[ids["A"]].text() == "A"
    waehle(a, "B")
    gesperrt = v._kaesten[ids["D"]]
    assert not gesperrt.isEnabled() and gesperrt.toolTip() == "Höchstens drei Messungen"
    assert all(v._kaesten[ids[n]].isEnabled() for n in "ABC")
    v._kaesten[ids["B"]].setChecked(False)
    assert gesperrt.isEnabled()
    assert anzahl_vergleiche(ausf) == 0


def test_ui_4_bezug_wechselt_mit_der_reihenfolge(lade: None, baue: Bauer) -> None:
    a, _, _ = aufbau(baue, 3)
    ansicht_6(a)
    waehle(a, "B", "A")
    ids = {m.kurzname: m.id for m in a.messungen.alle}
    assert a.vergleich.gewaehlte_ids() == (ids["B"], ids["A"])
    a.vergleich._kaesten[ids["B"]].setChecked(False)
    assert a.vergleich._kaesten[ids["A"]].text() == "A (Bezug)"


def test_ui_5_auch_b_gegen_c_nur_bei_drei(lade: None, baue: Bauer) -> None:
    a, ausf, _ = aufbau(baue, 3)
    ansicht_6(a)
    v = a.vergleich
    waehle(a, "A", "B")
    assert not v.chk_auch_bc.isEnabled()
    waehle(a, "C")
    assert v.chk_auch_bc.isEnabled() and v.chk_auch_bc.text() == "Auch B gegen C"
    berechne(a, ausf)
    assert v.combo_paar.count() == 2 and not v.chk_auch_bc.isChecked()
    v.chk_auch_bc.setChecked(True)
    assert a.vergleich.lbl_veraltet.isVisible()
    berechne(a, ausf)
    assert [v.combo_paar.itemText(i) for i in range(v.combo_paar.count())] == [
        "Paar A gegen B",
        "Paar A gegen C",
        "Paar B gegen C",
    ]
    assert v.combo_paar.isEnabled()


def test_ui_6_parameter_standard_hinweise_und_df_hz(lade: None, baue: Bauer) -> None:
    a, _ = fertig_vorher(baue)
    v = a.vergleich
    assert v.faktor_text() == "2" and v.warn_n_text() == "10"
    assert (
        v.lbl_faktor_nicht_belegt.text()
        == v.lbl_warn_nicht_belegt.text()
        == ("Vorgabe, nicht belegt, einstellbar")
    )
    assert v.edit_df_faktor.height() >= t.EINGABE_HOEHE_PX - 4  # QSS-Mindesthöhe 24 px + Rahmen
    assert "Ab 2 gemeinsamen Punkten wird ein MAC berechnet" in texte(v)
    assert "Δf_tol als Faktor" in texte(v) and "MAC-Warnung unter N Punkten" in texte(v)
    assert v.lbl_df_hz.text() == ""
    v.btn_berechnen.click()
    assert v.lbl_df_hz.text() == ""  # läuft noch


def fertig_vorher(baue: Bauer) -> tuple[AuswertenReiter, SteuerbarerAusfuehrer]:
    a, ausf, _ = aufbau(baue, 2)
    ansicht_6(a)
    waehle(a, "A", "B")
    return a, ausf


def test_ui_6_df_hz_nach_berechnung(lade: None, baue: Bauer) -> None:
    a, ausf = fertig(baue)
    # Δf = 0,5 Hz je Datei, Faktor 2: Δf_tol = 1,000 Hz
    assert a.vergleich.lbl_df_hz.text() == "= 1,000 Hz"
    a.vergleich.edit_df_faktor.setText("4")
    assert a.vergleich.lbl_df_hz.text() == ""  # veraltet: kein irreführender Wert
    berechne(a, ausf)
    assert a.vergleich.lbl_df_hz.text() == "= 2,000 Hz"
    assert a._vergleich_ergebnis is not None and a._vergleich_ergebnis.df_tol_faktor == 4.0


@pytest.mark.parametrize("text", ["abc", "-1", "inf", "nan", ""])
def test_ui_7_faktor_ungueltig(lade: None, baue: Bauer, text: str) -> None:
    a, ausf = fertig_vorher(baue)
    v = a.vergleich
    v.edit_df_faktor.setText(text)
    assert v.lbl_faktor_fehler.isVisible() and v.lbl_faktor_fehler.text().endswith(
        "eingeben (z. B. 2 oder 2,5)."
    )
    assert v.edit_df_faktor.property("fehler") == "true" and not v.btn_berechnen.isEnabled()
    a._vergleich_berechnen()  # auch direkt aufgerufen startet nichts
    assert anzahl_vergleiche(ausf) == 0
    v.edit_df_faktor.setText("2,5")
    assert not v.lbl_faktor_fehler.isVisible() and v.btn_berechnen.isEnabled()
    assert v.edit_df_faktor.property("fehler") == "false"


@pytest.mark.parametrize("text", ["1", "0", "2,5", "x", "-4", ""])
def test_ui_7_warn_n_ungueltig(lade: None, baue: Bauer, text: str) -> None:
    a, ausf = fertig_vorher(baue)
    v = a.vergleich
    v.edit_warn_n.setText(text)
    assert v.lbl_warn_fehler.isVisible() and not v.btn_berechnen.isEnabled()
    assert v.btn_berechnen.toolTip() == "Bitte eine ganze Zahl ≥ 2 eingeben."
    a._vergleich_berechnen()
    assert anzahl_vergleiche(ausf) == 0
    v.edit_warn_n.setText("2")
    assert v.btn_berechnen.isEnabled()


def test_ui_8_textzeile_nur_anzeige_keine_passpunkt_einstellung(lade: None, baue: Bauer) -> None:
    a, _ = fertig_vorher(baue)
    v = a.vergleich
    paar = a._paar()
    assert paar is not None
    assert v.lbl_quellen.text() == (
        f"Kanalpaar: {paar[0]} / {paar[1]} · Formen aus: cph · Passpunkte: keine"
    )
    assert isinstance(v.lbl_quellen, QLabel) and not isinstance(v.lbl_quellen, QLineEdit)
    editierbar = {e.objectName() for e in v.findChildren(QLineEdit) if not e.isReadOnly()}
    assert {n for n in editierbar if n} == {"edit_df_faktor", "edit_warn_n"}
    for wort in ("Passpunkt", "Quelle", "B-1"):
        for w in (
            v.findChildren(QCheckBox) + v.findChildren(QComboBox) + v.findChildren(QPushButton)
        ):
            assert wort not in getattr(w, "text", lambda: "")()


# --- UI-9, UI-10 --------------------------------------------------------------------------


def test_ui_9_laeuft_gesperrt_aber_oberflaeche_bedienbar(lade: None, baue: Bauer) -> None:
    a, ausf = fertig_vorher(baue)
    uhr = [100.0]
    a._uhr = lambda: uhr[0]
    v = a.vergleich
    v.btn_berechnen.click()
    assert a._vergleich_zustand is av.VergleichZustand.LAEUFT and a._timer.isActive()
    assert v.balken.isVisible() and v.balken.minimum() == 0 and v.balken.maximum() == 0
    assert v.lbl_fortschritt.text() == "Berechnung läuft … 0 s"
    uhr[0] = 103.4
    a._abfrage()
    assert v.lbl_fortschritt.text() == "Berechnung läuft … 3 s"
    assert not v.btn_berechnen.isEnabled() and v.btn_abbrechen.isEnabled()
    assert not v.edit_df_faktor.isEnabled() and not v.edit_warn_n.isEnabled()
    assert all(not k.isEnabled() for k in v._kaesten.values())
    # übrige Oberfläche bedienbar: Reiter und Ansicht wechseln
    v.reiter.setCurrentIndex(1)
    a.btn_ansicht[1].click()
    assert a.ansicht == 1 and a.btn_oeffnen.isEnabled()
    a.btn_ansicht[6].click()
    assert a._vergleich_zustand is av.VergleichZustand.LAEUFT and v.balken.isVisible()
    # ein zweiter Klick startet keinen zweiten Auftrag
    a._vergleich_berechnen()
    assert anzahl_vergleiche(ausf) == 1
    vergleich_auftrag(ausf).freigegeben = True
    a._abfrage()
    assert not v.balken.isVisible() and v.btn_berechnen.isEnabled()


def test_ui_10_abbrechen_und_esc(lade: None, baue: Bauer) -> None:
    a, ausf = fertig_vorher(baue)
    v = a.vergleich
    v.btn_berechnen.click()
    auftrag = vergleich_auftrag(ausf)
    v.btn_abbrechen.click()
    assert auftrag.abgebrochen and a._vergleich_auftrag is None
    assert v.lbl_fortschritt.text() == ""  # Text steht nur einmal (in der Tabelle)
    assert v.tabelle_kennwerte.zeilenzahl() == 0 and v.tabelle_mac.zeilenzahl() == 0
    assert (
        v.tabelle_kennwerte.leer.text() == "Berechnung abgebrochen. Es liegen keine Ergebnisse vor."
    )
    assert v.btn_berechnen.isEnabled() and not v.btn_abbrechen.isEnabled()
    # Esc (Kontext: die Seite und ihre Kinder)
    v.btn_berechnen.click()
    auftrag2 = vergleich_auftrag(ausf)
    assert auftrag2 is not auftrag and not auftrag2.abgebrochen
    assert v._esc.shortcutContext() == Qt.ShortcutContext.WidgetWithChildrenShortcut
    assert v._esc.shortcut() == QKeySequence(Qt.Key.Key_Escape) and v._esc.isEnabled()
    v.btn_abbrechen.setFocus()
    QTest.keyClick(v.btn_abbrechen, Qt.Key.Key_Escape)
    assert auftrag2.abgebrochen and not v._esc.isEnabled()


def test_abbruch_eines_alten_ergebnisses_verwirft_es(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    assert a.vergleich.tabelle_kennwerte.zeilenzahl() > 0
    a.vergleich.btn_berechnen.click()
    assert a.vergleich.tabelle_kennwerte.zeilenzahl() == 0  # beim Start verworfen
    a.vergleich.btn_abbrechen.click()
    assert a._vergleich_ergebnis is None


# --- UI-11, UI-12 -------------------------------------------------------------------------


def test_ui_11_kennwerttabelle(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue, 3)
    v = a.vergleich
    assert v.lbl_fortschritt.text() == f"{t.symbol('fertig')} Vergleich fertig"
    tab = v.tabelle_kennwerte
    modell = tab.tabelle.model()
    assert modell.columnCount() == 1 + 8 * 3
    kopf = [modell.headerData(c, Qt.Orientation.Horizontal) for c in range(modell.columnCount())]
    assert kopf[0] == "Nr" and kopf[1] == "A: f [Hz]" and kopf[9] == "B: f [Hz]"
    assert kopf[8] == "A: Kennzeichen" and kopf[17] == "C: f [Hz]"
    assert tab.zeilenzahl() >= 1
    assert tab.tabelle.verticalHeader().defaultSectionSize() == 32
    assert tab.tabelle.horizontalHeader().isSortIndicatorShown()
    # Sortieren per Spaltenkopf (absteigend nach f der ersten Messung)
    if tab.zeilenzahl() > 1:
        tab.tabelle.sortByColumn(1, Qt.SortOrder.DescendingOrder)
        zahlen = [
            modell.index(r, 1).data(Qt.ItemDataRole.UserRole) for r in range(tab.zeilenzahl())
        ]
        zahlen = [z for z in zahlen if z == z]
        assert zahlen == sorted(zahlen, reverse=True)
    # Kopf-Klick auf die feste Spalte sortiert dieselbe Tabelle
    tab.fest.horizontalHeader().sectionClicked.emit(0)
    assert tab.tabelle.horizontalHeader().sortIndicatorSection() == 0


def test_ui_11_nicht_gefundene_mode_zeigt_strich_mit_tooltip(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    e = a._vergleich_ergebnis
    assert e is not None
    zeile = e.tabelle.zeilen[0]
    ohne = dataclasses.replace(
        e,
        tabelle=dataclasses.replace(
            e.tabelle,
            zeilen=(dataclasses.replace(zeile, zellen=(zeile.zellen[0], None)),),
        ),
    )
    a._vergleich_ergebnis = ohne
    a._vergleich_aktualisieren()
    modell = a.vergleich.tabelle_kennwerte.tabelle.model()
    zelle = modell.index(0, 9)
    assert zelle.data() == "–" and zelle.data(Qt.ItemDataRole.ToolTipRole) == "Mode nicht gefunden"


def test_ui_12_mac_reiter(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue, 3)
    v = a.vergleich
    e = a._vergleich_ergebnis
    assert e is not None
    modell = v.tabelle_mac.tabelle.model()
    paar = e.mac[0]
    assert v.combo_paar.count() == 2 and v.combo_paar.itemText(0) == "Paar A gegen B"
    assert v.combo_paar.isEnabled()
    assert modell.columnCount() == 1 + len(paar.zeilen)
    for r in range(len(paar.zeilen)):
        for c in range(len(paar.zeilen)):
            wert = float(paar.matrix[r, c])
            text = modell.index(r, 1 + c).data()
            soll = "–" if not np.isfinite(wert) else f"{wert:.3f}".replace(".", ",")
            assert text == soll
    assert v.lbl_mac_punkte.text() == (
        f"{paar.n_gemeinsam} gemeinsame Punkte, N = {paar.n_freiheitsgrade} Freiheitsgrade"
    )
    kz = v.lbl_mac_kennzeichen.text()
    assert "wenige_punkte" not in kz and "_" not in kz
    if paar.kennzeichen:
        assert kz.startswith("Kennzeichen: ")
    v.combo_paar.setCurrentIndex(1)
    zweit = e.mac[1]
    assert v.lbl_mac_punkte.text().startswith(f"{zweit.n_gemeinsam} gemeinsame Punkte")
    assert modell.headerData(0, Qt.Orientation.Horizontal) == "A \\ C"
    assert modell.headerData(1, Qt.Orientation.Horizontal) == f"Mode {paar.zeilen[0]}"
    assert modell.index(0, 0).data() == f"Mode {paar.zeilen[0]}"
    assert not v.tabelle_mac.tabelle.horizontalHeader().isSortIndicatorShown()
    assert not v.tabelle_mac.tabelle.isSortingEnabled()


def test_ui_12_nan_mit_grund_im_tooltip(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    e = a._vergleich_ergebnis
    assert e is not None
    nan = dataclasses.replace(
        e.mac[0],
        matrix=np.full_like(e.mac[0].matrix, np.nan),
        hinweise=("Grund A", "Grund B"),
        kennzeichen=("zu_wenige_punkte",),
    )
    a._vergleich_ergebnis = dataclasses.replace(e, mac=(nan,))
    a._vergleich_aktualisieren()
    zelle = a.vergleich.tabelle_mac.tabelle.model().index(0, 1)
    assert zelle.data() == "–" and zelle.data(Qt.ItemDataRole.ToolTipRole) == "Grund A; Grund B"
    assert "zu wenige gemeinsame Punkte" in a.vergleich.lbl_mac_kennzeichen.text()


# --- UI-13 ---------------------------------------------------------------------------------


def mit_mac(e: VergleichErgebnis, **kw: Any) -> VergleichErgebnis:
    return dataclasses.replace(e, mac=(dataclasses.replace(e.mac[0], **kw),))


@pytest.mark.parametrize(
    ("aenderung", "text"),
    [
        (
            {"hinweise": (HINWEIS_PHASENKONVENTION,), "n_gemeinsam": 0},
            "MAC nicht berechnet: Phasenkonvention verschieden",
        ),
        (
            {"n_gemeinsam": 1, "kennzeichen": ("zu_wenige_punkte",)},
            "Zu wenige gemeinsame Punkte (1). MAC nicht berechnet.",
        ),
        (
            {"n_gemeinsam": 4, "kennzeichen": ("wenige_punkte",)},
            "Nur 4 gemeinsame Punkte (Warngrenze 10). Der MAC ist wenig aussagekräftig.",
        ),
        (
            {"n_gemeinsam": 40, "kennzeichen": (), "ohne_partner_x": (7, 8)},
            "A/B: 2 Punkte nur in A (nicht im MAC)",
        ),
    ],
)
def test_ui_13_hinweisband_texte_mit_symbol(
    lade: None, baue: Bauer, aenderung: dict[str, Any], text: str
) -> None:
    a, _ = fertig(baue)
    e = a._vergleich_ergebnis
    assert e is not None
    a._vergleich_ergebnis = mit_mac(e, **aenderung)
    a._vergleich_aktualisieren()
    band = a.vergleich.band.text.text()
    assert band == f"{t.symbol('warnung')} {text}"
    # kein Urteil, keine Ampel: MAC-Zellen tragen weder Hinter- noch Vordergrundfarbe
    modell = a.vergleich.tabelle_mac.tabelle.model()
    for rolle in (Qt.ItemDataRole.BackgroundRole, Qt.ItemDataRole.ForegroundRole):
        assert modell.index(0, 1).data(rolle) is None
    alles = " ".join(texte(a.vergleich)).lower()
    assert "ähnlich" not in alles and "ampel" not in alles


def test_ui_13_ohne_hinweis_ist_das_band_leer(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    e = a._vergleich_ergebnis
    assert e is not None
    a._vergleich_ergebnis = mit_mac(
        e, n_gemeinsam=40, kennzeichen=(), ohne_partner_x=(), ohne_partner_y=()
    )
    a._vergleich_aktualisieren()
    assert a.vergleich.band.text.text() == ""


# --- UI-14 ---------------------------------------------------------------------------------


@pytest.mark.parametrize("schrift_faktor", [1.0, 1.25])
def test_ui_14_langer_fehlergrund_bei_1100_px_nicht_abgeschnitten(
    lade: None, baue: Bauer, monkeypatch: pytest.MonkeyPatch, schrift_faktor: float
) -> None:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    alt = app.font()
    gross = app.font()
    gross.setPointSizeF(alt.pointSizeF() * schrift_faktor)
    try:
        app.setFont(gross)
        a, ausf, w = aufbau(baue, 2)
        w.resize(1100, 680)
        ansicht_6(a)
        waehle(a, "A", "B")

        def kaputt(*args: Any) -> VergleichErgebnis:
            raise ValueError("Die Datei C:\\messungen\\sehr_langer_name\\a.svd " * 4 + "ist kaputt")

        monkeypatch.setattr(auswerten_reiter, "vergleich_job", kaputt)
        a.vergleich.btn_berechnen.click()
        ausf.auftraege[-1].freigegeben = True
        a._abfrage()
        QApplication.processEvents()
        v = a.vergleich
        knopf = v.band.knopf("wiederholen")
        assert knopf is not None and knopf.isVisible()
        text = v.band.text
        assert text.heightForWidth(text.width()) <= text.height() + 1
        assert v.band.height() >= text.heightForWidth(text.width())
        assert knopf.geometry().bottom() <= v.band.height()
    finally:
        app.setFont(alt)


def test_ui_14_jobfehler_fehlerband_und_erneut_versuchen(
    lade: None, baue: Bauer, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, ausf = fertig(baue)
    versuche: list[int] = []

    def kaputt(*args: Any) -> VergleichErgebnis:
        versuche.append(1)
        raise ValueError("Datei kaputt")

    monkeypatch.setattr(auswerten_reiter, "vergleich_job", kaputt)
    a.vergleich.btn_berechnen.click()
    ausf.auftraege[-1].freigegeben = True
    a._abfrage()
    v = a.vergleich
    assert a._vergleich_zustand is av.VergleichZustand.FEHLER
    assert v.band.text.text() == f"{t.symbol('fehler')} Berechnung fehlgeschlagen: Datei kaputt"
    assert v.band.property("stil") == "fehler"
    knopf = v.band.knopf("wiederholen")
    assert knopf is not None and knopf.text() == "Erneut versuchen"
    assert v.tabelle_kennwerte.zeilenzahl() == 0 and v.tabelle_mac.zeilenzahl() == 0  # nichts halb
    args_vorher = a._vergleich_args
    knopf.click()  # derselbe Lauf, nochmals
    assert a._vergleich_args == args_vorher
    assert a._vergleich_zustand.name == "LAEUFT"
    ausf.auftraege[-1].freigegeben = True
    a._abfrage()
    assert len(versuche) == 2
    assert v.band.knopf("wiederholen") is not None
    # nach Behebung: erfolgreicher Lauf räumt das Fehlerband ab
    monkeypatch.setattr(auswerten_reiter, "vergleich_job", vergleich_job)
    nochmal = v.band.knopf("wiederholen")
    assert nochmal is not None
    nochmal.click()
    ausf.auftraege[-1].freigegeben = True
    a._abfrage()
    assert a._vergleich_zustand.name == "FERTIG"
    assert v.band.knopf("wiederholen") is None


def test_ui_14_start_nicht_moeglich(lade: None, baue: Bauer) -> None:
    a, ausf = fertig_vorher(baue)

    def kaputt(*_a: Any) -> Any:
        raise OSError("kein Prozess")

    ausf.starte = kaputt  # type: ignore[method-assign,assignment]
    a.vergleich.btn_berechnen.click()
    assert a.vergleich.band.text.text().endswith("Berechnung fehlgeschlagen: kein Prozess")
    assert a._vergleich_auftrag is None and not a.vergleich.balken.isVisible()


def test_ui_14_auftragfehler_aus_dem_prozess(lade: None, baue: Bauer) -> None:
    a, ausf = fertig_vorher(baue)
    a.vergleich.btn_berechnen.click()
    auftrag = vergleich_auftrag(ausf)
    auftrag.ergebnis = lambda: (_ for _ in ()).throw(AuftragFehler("Prozess beendet", "X"))
    auftrag.freigegeben = True
    a._abfrage()
    assert "Prozess beendet" in a.vergleich.band.text.text()


# --- UI-15 ---------------------------------------------------------------------------------


def test_ui_15_veraltet_bei_aenderung_und_nach_neuberechnung_weg(lade: None, baue: Bauer) -> None:
    a, ausf = fertig(baue, 3)
    v = a.vergleich
    zeilen = v.tabelle_kennwerte.zeilenzahl()
    assert not v.lbl_veraltet.isVisible()
    assert text_veraltet_in(v.lbl_veraltet.text())
    v.edit_df_faktor.setText("3")
    assert v.lbl_veraltet.isVisible() and v.tabelle_kennwerte.zeilenzahl() == zeilen
    assert v.btn_berechnen.isEnabled() and a._vergleich_zustand is av.VergleichZustand.FERTIG
    v.edit_df_faktor.setText("2")
    assert not v.lbl_veraltet.isVisible()  # wieder gleich dem Stempel
    ids = {m.kurzname: m.id for m in a.messungen.alle}
    v._kaesten[ids["C"]].setChecked(False)  # Auswahl geändert
    assert v.lbl_veraltet.isVisible() and v.tabelle_kennwerte.zeilenzahl() == zeilen
    berechne(a, ausf)
    assert not v.lbl_veraltet.isVisible() and v.combo_paar.count() == 1
    v.edit_warn_n.setText("5")
    assert v.lbl_veraltet.isVisible()


def text_veraltet_in(text: str) -> bool:
    return av.TEXT_VERALTET in text


def test_veraltet_bei_anderer_datei_hinter_dem_kurznamen(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    messung = a.messungen.alle[1]
    messung.geladen = dataclasses.replace(
        messung.geladen,  # type: ignore[type-var]
        messdaten=dataclasses.replace(
            messung.geladen.messdaten,  # type: ignore[union-attr]
            herkunft=dataclasses.replace(
                messung.geladen.messdaten.herkunft,  # type: ignore[union-attr, type-var]
                sha256="f" * 64,
            ),
        ),
    )
    a._vergleich_aktualisieren()
    assert a.vergleich.lbl_veraltet.isVisible()


def test_entfernte_messung_verschwindet_aus_der_auswahl(lade: None, baue: Bauer) -> None:
    a, _, _ = aufbau(baue, 3)
    ansicht_6(a)
    waehle(a, "A", "B")
    messung = next(m for m in a.messungen.alle if m.kurzname == "B")
    a._entferne_geklickt(messung.id)
    assert len(a.vergleich._kaesten) == 2 and a.vergleich.gewaehlte_ids() == (
        a.messungen.alle[0].id,
    )
    assert not a.vergleich.btn_berechnen.isEnabled()


def test_umbenennen_aktualisiert_kaesten(lade: None, baue: Bauer) -> None:
    a, _, _ = aufbau(baue, 2)
    ansicht_6(a)
    waehle(a, "B")
    messung = next(m for m in a.messungen.alle if m.kurzname == "B")
    assert a.messungen.umbenennen(messung.id, "Neu") is None
    a._chips_aktualisieren()
    assert a.vergleich._kaesten[messung.id].text() == "Neu (Bezug)"


# --- UI-16 ---------------------------------------------------------------------------------


def test_ui_16_tab_reihenfolge_namen_kuerzel_kontrast(lade: None, baue: Bauer) -> None:
    a, _ = fertig(baue)
    v = a.vergleich
    kette = v.tab_kette()
    erwartet = [
        *v._kaesten.values(),
        v.chk_auch_bc,
        v.edit_df_faktor,
        v.edit_warn_n,
        v.btn_berechnen,
        v.btn_abbrechen,
        v.reiter.tabBar(),
        v.tabelle_kennwerte.tabelle,
        v.combo_paar,
        v.tabelle_mac.tabelle,
    ]
    assert kette == erwartet
    # tatsächliche Fokuskette (Qt) in dieser Reihenfolge, unterbrochen nur von Fremdem
    sichtbar = [w for w in kette if w.isVisible()]
    namen = [w.objectName() or type(w).__name__ for w in sichtbar]
    stand: QWidget = sichtbar[0]
    gesehen = []
    for _ in range(400):
        naechster = stand.nextInFocusChain()
        assert naechster is not None
        stand = naechster
        if stand in sichtbar:
            gesehen.append(stand)
        if stand is sichtbar[0]:
            break
    assert [x for x in gesehen if x is not sichtbar[0]] == sichtbar[1:], namen
    # accessibleName für alle bedienbaren Elemente
    for typ in (QCheckBox, QLineEdit, QPushButton, QComboBox, QTableView, QTabBar):
        for w in v.findChildren(typ):
            if (
                isinstance(w, QLineEdit)
                and w.parent() is not None
                and isinstance(w.parent(), QComboBox)
            ):
                continue
            if w.objectName().endswith("_nr") or w.parent() is None:
                pass
            assert w.accessibleName(), (typ.__name__, w.objectName(), getattr(w, "text", str)())
    assert v.balken.accessibleName() and v.band.accessibleName()
    # Alt-Kürzel
    mn_b = QKeySequence.mnemonic(v.btn_berechnen.text())
    mn_a = QKeySequence.mnemonic(v.btn_abbrechen.text())
    assert mn_b == QKeySequence("Alt+B") and mn_a != mn_b and not mn_a.isEmpty()
    v.btn_berechnen.setFocus()
    # Kontrast aller verwendeten Textfarben (gedämpft, Fehler, Warnband, Text)
    for vorder, hinter in (
        (t.C_TEXT_GEDAEMPFT, t.C_BG),
        (t.C_TEXT_GEDAEMPFT, t.C_FLAECHE),
        (t.C_FEHLER, t.C_BG),
        (t.C_FEHLER, t.C_FEHLER_BG),
        (t.C_TEXT, t.C_WARN_BG),
        (t.C_TEXT, t.C_LEISTE),
        (t.C_AKZENT, t.C_BG),
    ):
        assert t.kontrastverhaeltnis(vorder, hinter) >= t.KONTRAST_MINDEST_TEXT, (vorder, hinter)


def test_ui_16_fokus_ist_sichtbar_gestaltet(lade: None, baue: Bauer) -> None:
    from ldv_automation.gui import stil

    for regel in ("QPushButton:focus", "QCheckBox:focus", "QLineEdit:focus", "QTabBar:focus"):
        assert regel in stil.QSS
    assert "#tabelle_kennwerte:focus" in stil.QSS and "#tabelle_mac:focus" in stil.QSS


# --- UI-17 ---------------------------------------------------------------------------------


def _ohne_abschnitt(a: AuswertenReiter) -> None:
    v = a.vergleich
    assert v.spalte.horizontalScrollBar().maximum() == 0
    inhalt = v.spalte.widget()
    assert inhalt is not None
    for kasten in inhalt.findChildren(QCheckBox):
        assert kasten.sizeHint().width() <= inhalt.width(), kasten.text()
    for label in inhalt.findChildren(QLabel):
        if label.wordWrap() and label.isVisible():
            assert label.heightForWidth(label.width()) <= label.height() + 1, label.text()
        elif label.isVisible():
            assert label.sizeHint().width() <= label.width() + 1, label.text()
    for knopf in inhalt.findChildren(QPushButton):
        assert knopf.sizeHint().width() <= knopf.width() + 1, knopf.text()
    assert v.band.width() >= v.band.text.width()


@pytest.mark.parametrize("breite", [1100, 1366])
def test_ui_17_fensterbreiten_nichts_abgeschnitten_nr_bleibt(
    lade: None, baue: Bauer, breite: int
) -> None:
    a, ausf, w = aufbau(baue, 3)
    w.resize(breite, 768 if breite == 1366 else 680)
    ansicht_6(a)
    waehle(a, "A", "B", "C")
    berechne(a, ausf)
    QApplication.processEvents()
    v = a.vergleich
    _ohne_abschnitt(a)
    tab = v.tabelle_kennwerte
    leiste = tab.tabelle.horizontalScrollBar()
    assert leiste.maximum() > 0  # 25 Spalten: Tabelle scrollt horizontal
    assert tab.fest.isVisible() and tab.fest.model().index(0, 0).data() == "1"
    leiste.setValue(leiste.maximum())
    QApplication.processEvents()
    assert tab.fest.isVisible() and tab.fest.width() == tab.tabelle.columnWidth(0)
    assert tab.fest.geometry().left() <= tab.tabelle.frameWidth() + 1  # bleibt links stehen
    assert tab.fest.x() >= 0 and tab.fest.width() > 0
    # gleiche Zeilen: vertikaler Bildlauf ist gekoppelt
    tab.tabelle.verticalScrollBar().setValue(0)
    assert tab.fest.verticalScrollBar().value() == tab.tabelle.verticalScrollBar().value()
    # MAC-Reiter ist ebenfalls vollständig lesbar
    v.reiter.setCurrentIndex(1)
    QApplication.processEvents()
    assert v.tabelle_mac.isVisible() and v.lbl_mac_punkte.isVisible()


def test_ui_17_schrift_125_prozent_spalte_scrollt_texte_brechen(lade: None, baue: Bauer) -> None:
    a, ausf, w = aufbau(baue, 3)
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    alt = app.font()
    gross = app.font()
    gross.setPointSizeF(alt.pointSizeF() * 1.25)
    try:
        app.setFont(gross)
        w.resize(1100, 680)
        ansicht_6(a)
        waehle(a, "A", "B", "C")
        a.vergleich.chk_auch_bc.setChecked(True)
        berechne(a, ausf)
        QApplication.processEvents()
        v = a.vergleich
        _ohne_abschnitt(a)
        # die Spalte scrollt vertikal, wenn der Inhalt höher ist als der Sichtbereich
        inhalt_w = v.spalte.widget()
        assert inhalt_w is not None
        inhalt_h = inhalt_w.sizeHint().height()
        sicht_h = v.spalte.viewport().height()
        assert v.spalte.verticalScrollBar().maximum() >= max(0, inhalt_h - sicht_h) - 2
        v.spalte.verticalScrollBar().setValue(v.spalte.verticalScrollBar().maximum())
        assert v.btn_abbrechen.visibleRegion().boundingRect().height() > 0 or (
            v.spalte.verticalScrollBar().maximum() == 0
        )
        assert v.band.height() >= t.HOEHE_HINWEISBAND_PX
    finally:
        app.setFont(alt)


# --- UI-18, UI-19 --------------------------------------------------------------------------


def test_ui_18_importe_und_kein_thread() -> None:
    gui = Path(auswerten_reiter.__file__).parent
    erlaubt = {"jobs", "kennwerte", "vergleich"}
    for name in ("anzeige_vergleich.py", "vergleich_seite.py", "daten_vergleich.py"):
        baum = ast.parse((gui / name).read_text(encoding="utf-8"))
        for k in ast.walk(baum):
            if isinstance(k, ast.ImportFrom) and (k.module or "").startswith(
                "ldv_automation.auswertung"
            ):
                assert (k.module or "").split(".")[-1] in erlaubt, (name, k.module)
        text = (gui / name).read_text(encoding="utf-8")
        for verboten in ("QThread", "QRunnable", "threading", "multiprocessing", "moveToThread"):
            assert verboten not in text, (name, verboten)
    reiter_text = (gui / "auswerten_reiter.py").read_text(encoding="utf-8")
    assert "starte(vergleich_job" in reiter_text and "QThread" not in reiter_text


def test_ui_19_kein_export_oder_diagramm_und_bild_gesperrt(
    lade: None, baue: Bauer, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, _ = fertig(baue)
    v = a.vergleich
    knoepfe = [k.text().replace("&", "") for k in v.findChildren(QPushButton)]
    for k in knoepfe:
        assert not any(w in k for w in ("Export", "Diagramm", "Bild", "Speichern")), k
    assert a.btn_bild.isEnabled() is False
    assert a.btn_bild.toolTip() == "In Ansicht 6 nicht verfügbar"
    aufgerufen: list[str] = []
    monkeypatch.setattr(a, "_waehle_bild_ziel", lambda vorschlag: aufgerufen.append(vorschlag))
    a._bild_geklickt()
    assert aufgerufen == []
    a.btn_ansicht[1].click()
    assert a.btn_bild.isEnabled()  # Ansicht 1 unverändert
    assert a.btn_export.isEnabled()  # Einzelmessung-Export bleibt unverändert


def test_aktive_messung_wechsel_waehrend_ansicht_6(lade: None, baue: Bauer) -> None:
    a, _, _ = aufbau(baue, 2)
    ansicht_6(a)
    a._aktiviere_messung(a.messungen.alle[0].id)
    assert a.ansicht == 6 and a.vergleich.isVisible()
    a._zeichne()  # kein KeyError für Ansicht 6
    assert a.ansicht == 6


def test_beende_bricht_laufenden_vergleich_ab(lade: None, baue: Bauer) -> None:
    a, ausf = fertig_vorher(baue)
    a.vergleich.btn_berechnen.click()
    auftrag = vergleich_auftrag(ausf)
    a.beende()
    assert auftrag.abgebrochen and a._vergleich_auftrag is None and not a._timer.isActive()
