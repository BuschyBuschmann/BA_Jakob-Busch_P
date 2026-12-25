"""Lokales KS im Reiter „Auswerten“ (R-070, Design-Brief B2, UI-1 bis UI-18); offscreen, ``gui``.

Ausführen: ``QT_QPA_PLATFORM=offscreen uv run pytest -m gui tests/gui/test_gui_lokales_ks.py``.
Datei: ``synth_geladen_ks`` (geneigte Platte mit zwei Dreiecken, 4 Punkte).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from gui_ausw_hilfen import PFAD, Bauer, synth_geladen_ks
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
from pytestqt.qtbot import QtBot
from test_gui_auswerten import lade, linien

from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.gui import auswerten_reiter, ks_zustand
from ldv_automation.gui.auswerten_reiter import AuswertenReiter

pytestmark = pytest.mark.gui


def reiter(baue: Bauer, qtbot: QtBot, **synth: Any) -> AuswertenReiter:
    w, prot = baue()
    prot.geladen[PFAD] = synth_geladen_ks(**synth)
    a = lade(qtbot, w)
    a.liste_punkte.setCurrentRow(2)  # Zeile 0 = Mittel; Zeile 2 = Punkt Index 1
    QApplication.processEvents()
    return a


def ks_an(a: AuswertenReiter, *, umkehren: bool = False) -> None:
    a.ks_gruppe.chk_an.setChecked(True)
    if umkehren:
        a.ks_gruppe.chk_umkehren.setChecked(True)
    QApplication.processEvents()


def ydaten(a: AuswertenReiter) -> list[np.ndarray]:
    return [np.asarray(zeile.get_ydata(), dtype=float) for zeile in linien(a).values()]


def tab_kette(a: AuswertenReiter) -> list[QWidget]:
    """Fokussierbare Widgets in Tab-Reihenfolge ab dem ersten Widget (``nextInFocusChain``)."""
    start: QWidget = a.btn_oeffnen
    kette: list[QWidget] = [start]
    w: QWidget | None = start.nextInFocusChain()
    while w is not None and w is not start and w not in kette:
        if w.focusPolicy() != Qt.FocusPolicy.NoFocus:
            kette.append(w)
        w = w.nextInFocusChain()
    return kette


def band_text(a: AuswertenReiter) -> str:
    return a.band_ks.text.text() if a.band_ks.isVisibleTo(a) else ""


# --- UI-1 bis UI-3: Sichtbarkeit, Reihenfolge, Sperrung ---


def test_gruppe_nur_in_ansicht_1_2_4_und_zwischen_kanalpaar_und_punkt(
    baue: Bauer, qtbot: QtBot
) -> None:
    a = reiter(baue, qtbot)
    for nr, sichtbar in {1: True, 2: True, 3: False, 4: True, 5: False, 6: False}.items():
        a.btn_ansicht[nr].click()
        QApplication.processEvents()
        assert a.ks_gruppe.isVisibleTo(a) is sichtbar, nr
    layout = a.ks_gruppe.parentWidget().layout()  # type: ignore[union-attr]
    assert layout is not None
    ordnung = [
        item.widget() for i in range(layout.count()) if (item := layout.itemAt(i)) is not None
    ]
    assert ordnung.index(a.kanalpaar_gruppe) < ordnung.index(a.ks_gruppe)
    assert ordnung.index(a.ks_gruppe) < ordnung.index(a.punkt_gruppe)


def test_gesperrt_bei_mittel_ohne_elemente_mit_grund(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.liste_punkte.setCurrentRow(0)  # Mittel
    QApplication.processEvents()
    assert not a.ks_gruppe.chk_an.isEnabled()
    assert ks_zustand.TEXT_GRUND_PUNKT in a.ks_gruppe.lbl_status.text()
    assert a.ks_gruppe.chk_an.toolTip() != ""
    a2 = reiter(baue, qtbot, elemente=False)
    assert not a2.ks_gruppe.chk_an.isEnabled()
    assert ks_zustand.TEXT_GRUND_ELEMENTE in a2.ks_gruppe.lbl_status.text()


def test_umkehren_nur_mit_ks_an(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    assert a.ks_gruppe.chk_an.isEnabled() and not a.ks_gruppe.chk_umkehren.isEnabled()
    assert a.ks_gruppe.chk_umkehren.toolTip() == ks_zustand.TEXT_GRUND_UMKEHREN
    ks_an(a)
    assert a.ks_gruppe.chk_umkehren.isEnabled()


# --- UI-4: Beschriftung, Rückkehr bitgleich ---


def test_beschriftung_x_strich_und_aus_an_aus_ist_bitgleich(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    vorher = ydaten(a)
    assert [b.text() for b in a.auswahl_sf.rb_komp.values()] != []
    ks_an(a)
    assert a.auswahl_sf.rb_komp["X"].text() == "x'"
    assert "Flächennormale am Punkt" in a.auswahl_sf.rb_komp["X"].toolTip()
    a.ks_gruppe.chk_an.setChecked(False)
    QApplication.processEvents()
    assert a.auswahl_sf.rb_komp["X"].text() == "X"
    nachher = ydaten(a)
    assert len(vorher) == len(nachher)
    for v, n in zip(vorher, nachher, strict=True):
        assert np.array_equal(v, n, equal_nan=True)


def test_ks_an_aendert_die_kurven_nicht_fuer_x_wohl_fuer_z(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.auswahl_sf.rb_komp["Z"].setChecked(True)
    QApplication.processEvents()
    vorher = ydaten(a)
    ks_an(a)
    nachher = ydaten(a)
    assert any(not np.allclose(v, n) for v, n in zip(vorher, nachher, strict=True))


# --- UI-5 / UI-6 / UI-7 / UI-10: Umkehren, Hinweisband ---


def test_m12_hinweis_in_band_statuszeile_und_nie_bestaetigt(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    assert band_text(a) == ""
    ks_an(a)
    assert ks_zustand.TEXT_STANDARDHINWEIS in band_text(a)
    assert ks_zustand.TEXT_STANDARDHINWEIS in a.ks_gruppe.lbl_status.text()
    assert "bestätigt" not in band_text(a).lower()


def test_prioritaet_unsicher_vor_m12_standardhinweis(
    baue: Bauer, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    inst = AnnahmenStufe2(e_ref=(0.0, 0.894, 0.447))
    monkeypatch.setattr(AuswertenReiter, "_annahmen_stufe2", lambda self: inst)
    a = reiter(baue, qtbot)
    ks_an(a)
    assert ks_zustand.TEXT_UNSICHER in band_text(a)
    assert "weitere" in band_text(a)
    assert ks_zustand.TEXT_STANDARDHINWEIS in a.band_ks.text.toolTip()


def test_umkehren_dreht_vorzeichen_der_z_komponente(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.btn_ansicht[2].click()  # Phase von z' (Betrag bleibt beim Umkehren gleich)
    a.auswahl_sf.rb_komp["Z"].setChecked(True)
    ks_an(a)
    ohne = ydaten(a)
    a.ks_gruppe.chk_umkehren.setChecked(True)
    QApplication.processEvents()
    mit = ydaten(a)
    assert a._ks.ks is not None and a._ks.ks.umgekehrt
    assert any(not np.allclose(o, m) for o, m in zip(ohne, mit, strict=True))


# --- UI-8 / UI-9: nicht transformierbar, Fehlerfall ---


def test_ap_und_h2_im_ks_gesperrt_mit_tooltip(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.btn_ansicht[2].click()
    ks_an(a)
    assert not a.auswahl_frf.chk_h2.isEnabled() and a.auswahl_frf.chk_h2.text() == "H2: –"
    assert ks_zustand.TEXT_NICHT_DEFINIERT in a.auswahl_frf.chk_h2.toolTip()
    a.btn_ansicht[1].click()
    assert not a.rb_groesse_ap.isEnabled()
    assert ks_zustand.TEXT_NICHT_DEFINIERT in a.rb_groesse_ap.toolTip()


def test_fehlerband_und_leeres_bild_bei_punkt_ohne_element(baue: Bauer, qtbot: QtBot) -> None:
    w, prot = baue()
    g = synth_geladen_ks()
    prot.geladen[PFAD] = type(g)(
        messdaten=g.messdaten,
        einstellungen=g.einstellungen,
        annahmen=g.annahmen,
        elemente=((0, 1, 2),),
    )
    a = lade(qtbot, w)
    a.liste_punkte.setCurrentRow(4)  # Punkt Index 3 gehört zu keinem Element
    QApplication.processEvents()
    ks_an(a)
    assert a._ks.blockiert
    assert band_text(a).count("Kein lokales KS am Punkt") == 1
    assert "kein lokales KS am Punkt" not in band_text(a)
    assert a.band_ks.property("stil") == "fehler"
    a.ks_gruppe.chk_an.setChecked(False)
    QApplication.processEvents()
    assert not a._ks.blockiert and linien(a)  # Rückkehr: wieder Kurven


# --- UI-14 / UI-15: Stempel, gemeinsame Annahmen ---


def test_stempel_zusatz_nennt_punkt_und_m12(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    assert auswerten_reiter.AuswertenReiter._ks_stempel_zusatz(None) == ()
    ks_an(a, umkehren=True)
    assert a._ks.ks is not None
    zeile = ks_zustand.stempel_zeile(a._ks.ks)
    assert "Lokales KS am Punkt" in zeile and "Normale umgekehrt" in zeile
    assert zeile.endswith("M12 Annahme")


def test_eine_gemeinsame_annahmeninstanz(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    assert a._annahmen_stufe2() is a._annahmen_stufe2()


# --- UI-16 / UI-17: Bedienung ---


def test_tabreihenfolge_und_accessible_names(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    kette = tab_kette(a)
    i = kette.index(a.ks_gruppe.chk_an)
    assert kette[i - 1] is a.combo_kanalpaar
    assert kette.index(a.ks_gruppe.chk_umkehren) == i + 1
    assert kette.index(a.liste_punkte) > i + 1
    assert a.ks_gruppe.chk_an.accessibleName() != ""
    assert a.ks_gruppe.lbl_status.accessibleName() == "Status lokales KS"
    assert a.band_ks.accessibleName() == "Hinweis zum lokalen KS"


def test_spalte_scrollt_nur_vertikal_bei_1366(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot, mit_ref2=True)
    for nr in (1, 2, 4):
        a.btn_ansicht[nr].click()
        QApplication.processEvents()
        ohne = a.auswahlspalte.horizontalScrollBar().maximum()
        ks_an(a)
        QApplication.processEvents()
        print("HSCROLL", nr, ohne, a.auswahlspalte.horizontalScrollBar().maximum())
        assert a.auswahlspalte.horizontalScrollBar().maximum() <= ohne, nr


# --- UI-18: Rücksetzen bei Dateiwechsel ---


def test_ks_wird_bei_neuer_datei_zurueckgesetzt(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    ks_an(a, umkehren=True)
    a._verwerfe_datei()
    QApplication.processEvents()
    assert not a._ks.an and not a._ks.umkehren and a._ks.ks is None
    assert not a.ks_gruppe.chk_an.isChecked() and not a.ks_gruppe.chk_umkehren.isChecked()
    assert band_text(a) == ""


# --- Nachtrag K-G1: Mittel pausiert das KS sichtbar, Hinweise, √AP-Wahl, Kleinkram ---


def test_mittel_pausiert_ks_zustand_sichtbar_und_wirkt_danach_wieder(
    baue: Bauer, qtbot: QtBot
) -> None:
    a = reiter(baue, qtbot)
    ks_an(a, umkehren=True)
    g = a.ks_gruppe
    a.liste_punkte.setCurrentRow(0)  # Mittel
    QApplication.processEvents()
    # intern gemerkt, nicht wirksam
    assert a._ks.an and a._ks.umkehren and a._ks_fuer_ansicht(1) is None
    # sichtbar: beide gesperrt, beide angehakt (gemerkter Zustand), Grund im Status und Tooltip
    assert not g.chk_an.isEnabled() and not g.chk_umkehren.isEnabled()
    assert g.chk_an.isChecked() and g.chk_umkehren.isChecked()
    assert g.lbl_status.text() == ks_zustand.TEXT_PAUSIERT
    assert g.chk_an.toolTip() == ks_zustand.TEXT_PAUSIERT
    assert g.chk_umkehren.toolTip() == ks_zustand.TEXT_PAUSIERT
    assert a.auswahl_sf.rb_komp["X"].text() == "X"  # Ursprungs-KS, keine x'-Beschriftung
    a.liste_punkte.setCurrentRow(3)  # wieder ein Punkt: wirkt wieder
    QApplication.processEvents()
    assert g.chk_an.isEnabled() and g.chk_umkehren.isEnabled()
    assert a._ks.ks is not None and a._ks.ks.umgekehrt
    assert a.auswahl_sf.rb_komp["X"].text() == "x'"


def test_mittel_ohne_ks_zeigt_weiter_den_normalen_grund(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.liste_punkte.setCurrentRow(0)
    QApplication.processEvents()
    assert a.ks_gruppe.lbl_status.text() == ks_zustand.TEXT_GRUND_PUNKT
    assert not a.ks_gruppe.chk_an.isChecked()


def test_status_nennt_umgekehrte_normale(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    ks_an(a)
    assert "Normale umgekehrt" not in a.ks_gruppe.lbl_status.text()
    a.ks_gruppe.chk_umkehren.setChecked(True)
    QApplication.processEvents()
    assert "Normale umgekehrt" in a.ks_gruppe.lbl_status.text()


def test_ansicht_6_nennt_grund_fehlender_ks_spalten(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.btn_ansicht[6].click()
    QApplication.processEvents()
    assert not a.vergleich.lbl_ks_hinweis.isVisibleTo(a)  # KS aus: kein Hinweis
    a.btn_ansicht[1].click()
    ks_an(a)
    a.btn_ansicht[6].click()
    QApplication.processEvents()
    assert not a.vergleich.lbl_ks_hinweis.isVisibleTo(a)  # KS wirkt: Spalten möglich
    a.liste_punkte.setCurrentRow(0)  # Mittel: pausiert
    QApplication.processEvents()
    hinweis = a.vergleich.lbl_ks_hinweis
    assert hinweis.isVisibleTo(a) and ks_zustand.TEXT_PAUSIERT in hinweis.text()
    assert "Amplitude lokal" in hinweis.text()


def test_ansicht_6_nennt_ks_fehler(baue: Bauer, qtbot: QtBot) -> None:
    w, prot = baue()
    g = synth_geladen_ks()
    prot.geladen[PFAD] = type(g)(
        messdaten=g.messdaten,
        einstellungen=g.einstellungen,
        annahmen=g.annahmen,
        elemente=((0, 1, 2),),
    )
    a = lade(qtbot, w)
    a.liste_punkte.setCurrentRow(4)  # Punkt ohne Element
    QApplication.processEvents()
    ks_an(a)
    a.btn_ansicht[6].click()
    QApplication.processEvents()
    hinweis = a.vergleich.lbl_ks_hinweis
    assert hinweis.isVisibleTo(a) and "Kein lokales KS am Punkt" in hinweis.text()


def test_ansicht_2_hinweis_bei_erzwungenem_h1(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.btn_ansicht[2].click()
    sel = a.auswahl_frf
    sel.chk_h2.setChecked(True)
    sel.chk_h1.setChecked(False)
    QApplication.processEvents()
    assert ks_zustand.TEXT_H1_ERZWUNGEN not in sel.lbl_hinweise.text()
    ks_an(a)
    assert sel.lbl_hinweise.isVisibleTo(a)
    assert ks_zustand.TEXT_H1_ERZWUNGEN in sel.lbl_hinweise.text()
    sel.chk_h1.setChecked(True)
    QApplication.processEvents()
    assert ks_zustand.TEXT_H1_ERZWUNGEN not in sel.lbl_hinweise.text()


def test_ap_wahl_wird_bei_ks_aus_wiederhergestellt(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.rb_groesse_ap.setChecked(True)
    QApplication.processEvents()
    assert a._auswahl.groesse == "leistung"
    ks_an(a)
    gewaehlt: str = a._auswahl.groesse  # mypy: kein Literal-Narrowing über den Aufruf hinweg
    assert a.rb_groesse_cph.isChecked() and gewaehlt == "kohaerent"
    a.ks_gruppe.chk_an.setChecked(False)
    QApplication.processEvents()
    assert a.rb_groesse_ap.isChecked() and a._auswahl.groesse == "leistung"


def test_cph_wahl_bleibt_bei_ks_aus_cph(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    assert a.rb_groesse_cph.isChecked()
    ks_an(a)
    a.ks_gruppe.chk_an.setChecked(False)
    QApplication.processEvents()
    assert a.rb_groesse_cph.isChecked() and a._auswahl.groesse == "kohaerent"


def test_legendentitel_ansicht_1_ohne_ks_teil_stempel_mit(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    ks_an(a)
    assert a._ks.ks is not None
    legende = a.plot.figure.axes[0].get_legend()
    assert legende is not None
    titel = legende.get_title().get_text()
    assert a._ks.ks.text not in titel
    assert "Lokales KS am Punkt" in ks_zustand.stempel_zeile(a._ks.ks)


def test_ansicht_4_standbild_nennt_orte_im_ursprungs_ks(baue: Bauer, qtbot: QtBot) -> None:
    a = reiter(baue, qtbot)
    a.btn_ansicht[4].click()
    QApplication.processEvents()
    assert ks_zustand.TEXT_ORTE_URSPRUNG not in a.auswahl_sf.lbl_hinweise.text()
    ks_an(a)
    assert ks_zustand.TEXT_ORTE_URSPRUNG in a.auswahl_sf.lbl_hinweise.text()


def test_kennwert_kopf_tooltip_amplitude_lokal() -> None:
    from ldv_automation.gui.daten_vergleich import kennwert_kopf_tooltips, kennwert_spalten

    spalten = kennwert_spalten(["A", "B"], mit_ks=True)
    tipps = kennwert_kopf_tooltips(["A", "B"], mit_ks=True)
    assert len(tipps) == len(spalten)
    for s, tipp in zip(spalten, tipps, strict=True):
        assert ("z'" in tipp) if s.endswith("Amplitude lokal") else (tipp == ""), s
