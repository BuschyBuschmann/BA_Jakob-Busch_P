"""Reiter „Auswerten“: Jupyter-Bericht (R-074) und Qualitätsmaße (R-079) in der Oberfläche.

Ausführen: ``QT_QPA_PLATFORM=offscreen uv run pytest -m gui tests/gui/test_gui_bericht.py``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from gui_ausw_hilfen import (
    PFAD,
    SHA,
    Bauer,
    SteuerbarerAusfuehrer,
    synth_geladen,
    synth_geladen_ks,
    synth_pruefung,
)
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget
from pytestqt.qtbot import QtBot
from test_gui_auswerten_t4 import Meldungen, ansicht, lade

from ldv_automation.auswertung import werte_aus
from ldv_automation.auswertung.qualitaet import Kohaerenzkarte, antriebspunkt_masse
from ldv_automation.darstellung.bild import Stempel
from ldv_automation.gui import anzeige_aktionen as ak
from ldv_automation.gui import anzeige_auswerten as aa
from ldv_automation.gui import auswerten_reiter
from ldv_automation.gui.auswerten_reiter import AuswertenReiter
from ldv_automation.gui.pruefdialog import PruefDialog

pytestmark = pytest.mark.gui


class BerichtAttrappe:
    """Ersetzt ``bericht_job``: merkt die Argumente, schreibt eine Datei oder wirft."""

    def __init__(self) -> None:
        self.aufrufe: list[tuple[Any, ...]] = []
        self.fehler: str | None = None

    def __call__(self, *args: Any) -> str:
        self.aufrufe.append(args)
        if self.fehler is not None:
            raise ValueError(self.fehler)
        Path(args[1]).write_text("{}", encoding="utf-8")
        return str(args[1])


@pytest.fixture
def bericht(monkeypatch: pytest.MonkeyPatch) -> BerichtAttrappe:
    attrappe = BerichtAttrappe()
    monkeypatch.setattr(auswerten_reiter, "bericht_job", attrappe)
    return attrappe


Umgebung = tuple[Any, AuswertenReiter, Meldungen]


@pytest.fixture
def reiter(baue: Bauer, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> Umgebung:
    w, _protokoll = baue()
    a = lade(qtbot, w)
    return w, a, Meldungen(a, monkeypatch)


def ziel(a: AuswertenReiter, monkeypatch: pytest.MonkeyPatch, pfad: Path | None) -> list[str]:
    """Attrappe des Dateidialogs; gibt die Liste der Vorschläge zurück."""
    vorschlaege: list[str] = []

    def waehle(vorschlag: str) -> str | None:
        vorschlaege.append(vorschlag)
        return None if pfad is None else str(pfad)

    monkeypatch.setattr(a, "_waehle_bericht_ziel", waehle)
    return vorschlaege


# --- Bericht (R-074) ---------------------------------------------------------------------------


def test_bericht_wird_mit_pfad_sha_und_antriebspunkt_erzeugt(
    reiter: Umgebung,
    bericht: BerichtAttrappe,
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _w, a, m = reiter
    vorschlaege = ziel(a, monkeypatch, tmp_path / "mein_bericht")  # Endung wird ergänzt
    a.btn_bericht.click()
    qtbot.waitUntil(lambda: a.btn_bericht.isEnabled(), timeout=3000)
    soll = str(tmp_path / "mein_bericht.ipynb")
    assert vorschlaege == ["C:\\messungen\\probe_bericht.ipynb"]
    assert bericht.aufrufe == [(PFAD, soll, SHA, a._antrieb)]
    assert a.lbl_cursor.volltext() == f"Bericht geschrieben: {soll}"
    assert m.warnungen == [] and not a.balken_export.isVisible()


def test_bericht_strg_b_und_tooltip(
    reiter: Umgebung,
    bericht: BerichtAttrappe,
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    w, a, _m = reiter
    ziel(a, monkeypatch, tmp_path / "b.ipynb")
    assert "Strg+B" in a.btn_bericht.toolTip()
    w.activateWindow()
    qtbot.waitUntil(w.isActiveWindow, timeout=2000)
    QTest.keyClick(w, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    qtbot.waitUntil(lambda: (tmp_path / "b.ipynb").exists(), timeout=3000)
    assert len(bericht.aufrufe) == 1


def test_bericht_ueberschreibt_nie_und_abbruch_im_dialog(
    reiter: Umgebung, bericht: BerichtAttrappe, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _w, a, m = reiter
    ziel(a, monkeypatch, None)
    a.btn_bericht.click()
    assert bericht.aufrufe == [] and m.warnungen == []
    alt = tmp_path / "alt.ipynb"
    alt.write_text("alt", encoding="utf-8")
    ziel(a, monkeypatch, alt)
    a.btn_bericht.click()
    assert bericht.aufrufe == [] and "existiert bereits" in m.warnungen[0][1]
    assert alt.read_text(encoding="utf-8") == "alt" and a.btn_bericht.isEnabled()


def test_bericht_fehler_wird_gemeldet(
    reiter: Umgebung,
    bericht: BerichtAttrappe,
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _w, a, m = reiter
    bericht.fehler = "Messdatei verändert"
    ziel(a, monkeypatch, tmp_path / "b.ipynb")
    a.btn_bericht.click()
    qtbot.waitUntil(lambda: bool(m.warnungen), timeout=3000)
    assert m.warnungen == [("Bericht fehlgeschlagen", "Messdatei verändert")]
    assert "Messdatei verändert" in a.lbl_cursor.volltext() and a.btn_bericht.isEnabled()


def test_bericht_und_export_schliessen_sich_aus_und_schliessen_fragt(
    baue: Bauer,
    bericht: BerichtAttrappe,
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ausfuehrer = SteuerbarerAusfuehrer()
    w, _p = baue(ausfuehrer)
    a: AuswertenReiter = w.auswerten
    a.oeffne_datei(PFAD)
    for i in range(2):  # Laden, Prüfung
        ausfuehrer.auftraege[i].freigegeben = True
        qtbot.waitUntil(lambda: a.zustand is aa.AuswertenZustand.GELADEN)
    qtbot.waitUntil(lambda: not a.laeuft())
    ziel(a, monkeypatch, tmp_path / "b.ipynb")
    a.btn_bericht.click()
    assert a.export_laeuft() and a.balken_export.isVisibleTo(a)
    for knopf in (a.btn_bericht, a.btn_export):
        assert not knopf.isEnabled() and knopf.toolTip() == ak.TEXT_BERICHT_LAEUFT
    assert a.btn_oeffnen.isEnabled() and a.btn_ansicht[2].isEnabled()  # bleibt bedienbar
    fragen: list[tuple[str, str]] = []

    def nein(box: Any) -> int:
        fragen.append((box.windowTitle(), box.text()))
        box.findChild(QAbstractButton, "btn_dialog_nein").click()
        return 0

    monkeypatch.setattr(w, "_fuehre_aus", nein)
    w.close()
    assert w.isVisible()
    assert fragen[0][1] == "Bericht wird erzeugt – abbrechen und schließen?"
    ausfuehrer.auftraege[-1].freigegeben = True
    qtbot.waitUntil(lambda: a.btn_export.isEnabled(), timeout=3000)
    assert not a._timer.isActive() and bericht.aufrufe


def test_bericht_ohne_datei_gesperrt(baue: Bauer) -> None:
    w, _p = baue()
    assert not w.auswerten.btn_bericht.isEnabled()
    assert not w.auswerten.act_bericht.isEnabled()


@pytest.mark.parametrize("groesse", [(1100, 680), (1366, 768)])
def test_dateileiste_ohne_ueberdeckung(
    reiter: Umgebung, qtbot: QtBot, groesse: tuple[int, int]
) -> None:
    w, a, _m = reiter
    w.resize(*groesse)
    qtbot.waitUntil(lambda: w.width() == groesse[0], timeout=2000)
    QApplication.processEvents()
    knoepfe = (a.btn_oeffnen, a.btn_messung_hinzu, a.btn_export, a.btn_bericht, a.btn_bild)
    _frei_von_ueberdeckung((*knoepfe, a.messungsleiste, a._namen_box, a.lbl_arbeitsansicht))
    for knopf in knoepfe:
        assert knopf.width() >= knopf.sizeHint().width(), knopf.objectName()
    assert a.btn_export.x() < a.btn_bericht.x() < a.btn_bild.x()


def _frei_von_ueberdeckung(widgets: Sequence[QWidget]) -> None:
    sichtbar = [x for x in widgets if x.isVisible()]
    for i, x in enumerate(sichtbar):
        eltern = x.parentWidget()
        assert eltern is not None and eltern.rect().contains(x.geometry()), x.objectName()
        for y in sichtbar[i + 1 :]:
            assert not x.geometry().intersects(y.geometry()), (x.objectName(), y.objectName())


# --- Kohärenzkarte in Ansicht 4 (R-079) --------------------------------------------------------


def _karte(a: AuswertenReiter) -> Kohaerenzkarte:
    aufruf = a.plot.letzter_aufruf
    assert aufruf is not None and isinstance(aufruf[1], Kohaerenzkarte)
    return aufruf[1]


def test_kohaerenzkarte_als_weitere_groesse(reiter: Umgebung) -> None:
    _w, a, _m = reiter
    ansicht(a, 4)
    sel = a.auswahl_sf
    assert sel.rb_groesse_betrag.isChecked()  # Voreinstellung unverändert
    f = sel.frequenz_hz()
    sel.rb_groesse_kohaerenz.click()  # auch bei 3D wählbar
    karte = _karte(a)
    assert karte.ist_3d and karte.f_hz == pytest.approx(f)
    assert "Kohärenz" in a.lbl_plotkopf.text() and a.band_fehler.isHidden()
    sel.rb_komp["Z"].click()
    karte = _karte(a)
    assert not karte.ist_3d and (karte.antwort, karte.referenz) == ("Vib Z", "Ref1")
    # |CP|²/(AP_A·AP_B) der synthetischen Datei: AP_B = 1,0001, AP_A = |CP|² + 1e-12
    assert np.allclose(karte.kohaerenz, 1.0 / 1.0001, rtol=1e-6)
    sel.feld_frequenz.setValue(8.0)
    assert _karte(a).f_hz == pytest.approx(8.0)
    sel.rb_ebene["xz"].click()
    z = a.plot.zeichnung
    assert z is not None and z.achsen[0].get_ylabel() == "z [m]"
    sel.rb_groesse_betrag.click()
    assert not isinstance(a.plot.letzter_aufruf[1], Kohaerenzkarte)  # type: ignore[index]


def test_kohaerenzkarte_im_lokalen_ks_mit_hinweis(baue: Bauer, qtbot: QtBot) -> None:
    w, p = baue()
    p.geladen[PFAD] = synth_geladen_ks()
    a = lade(qtbot, w)
    ansicht(a, 4)
    a.auswahl_sf.rb_komp["Z"].click()
    a.liste_punkte.setCurrentRow(2)  # das lokale KS braucht einen Punkt
    a.ks_gruppe.chk_an.click()
    a.auswahl_sf.rb_groesse_kohaerenz.click()
    assert _karte(a).antwort == "Vib Z"
    assert "im Ursprungs-KS" in a.auswahl_sf.lbl_hinweise.text()


def test_kohaerenzkarte_ohne_referenz_gesperrt(baue: Bauer, qtbot: QtBot) -> None:
    w, p = baue()
    p.geladen[PFAD] = synth_geladen(referenz=False)
    a = lade(qtbot, w)
    ansicht(a, 4)
    knopf = a.auswahl_sf.rb_groesse_kohaerenz
    assert not knopf.isEnabled() and "Referenz" in knopf.toolTip()


def test_kohaerenzkarte_neue_datei_ohne_referenz_faellt_auf_betrag_zurueck(
    baue: Bauer, qtbot: QtBot
) -> None:
    w, p = baue()
    a = lade(qtbot, w)
    ansicht(a, 4)
    a.auswahl_sf.rb_groesse_kohaerenz.click()
    zweite = "C:\\messungen\\ohne.svd"
    p.geladen[zweite] = synth_geladen(referenz=False, pfad=zweite)
    lade(qtbot, w, zweite)
    ansicht(a, 4)
    assert a.auswahl_sf.rb_groesse_betrag.isChecked() and a.band_fehler.isHidden()


def test_kohaerenzkarte_als_arbeitsbild(
    reiter: Umgebung, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _w, a, m = reiter
    ansicht(a, 4)
    a.auswahl_sf.rb_groesse_kohaerenz.click()
    stempel: list[Stempel] = []
    echt = a.plot.speichere

    def fange(pfad: Path, s: Stempel) -> Any:
        stempel.append(s)
        return echt(pfad, s)

    monkeypatch.setattr(a.plot, "speichere", fange)
    m.bild_ziel = str(tmp_path / "karte.png")
    a.btn_bild.click()
    assert (tmp_path / "karte.png").stat().st_size > 0 and m.warnungen == []
    assert "Kohärenzkarte" in stempel[0].zeilen[0]


def test_kohaerenzkarte_animation_blendet_die_groesse_aus(reiter: Umgebung) -> None:
    _w, a, _m = reiter
    ansicht(a, 4)
    sel = a.auswahl_sf
    sel.rb_groesse_kohaerenz.click()
    sel.rb_modus_animation.click()
    assert sel.rb_groesse_kohaerenz.isHidden() and a.animation.isVisibleTo(a)
    sel.rb_modus_standbild.click()
    assert not sel.rb_groesse_kohaerenz.isHidden() and _karte(a).ist_3d


def test_kohaerenzkarte_mit_tastatur_erreichbar(reiter: Umgebung, qtbot: QtBot) -> None:
    w, a, _m = reiter
    ansicht(a, 4)
    w.activateWindow()
    qtbot.waitUntil(w.isActiveWindow, timeout=2000)
    sel = a.auswahl_sf
    sel.rb_groesse_betrag.setFocus()
    QTest.keyClick(sel.rb_groesse_betrag, Qt.Key.Key_Right)
    assert sel.rb_groesse_kohaerenz.isChecked()
    assert _karte(a).ist_3d
    assert sel.rb_groesse_kohaerenz.accessibleName().startswith("Kohärenz")


@pytest.mark.parametrize("groesse", [(1100, 680), (1366, 768)])
def test_ansicht_4_mit_kohaerenzkarte_ohne_ueberdeckung(
    reiter: Umgebung, qtbot: QtBot, groesse: tuple[int, int]
) -> None:
    w, a, _m = reiter
    w.resize(*groesse)
    ansicht(a, 4)
    a.auswahl_sf.rb_groesse_kohaerenz.click()
    qtbot.wait(300)
    sel = a.auswahl_sf
    gruppe = (sel.rb_groesse_betrag, sel.rb_groesse_phase_ref, sel.rb_groesse_phase_relativ)
    _frei_von_ueberdeckung((*gruppe, sel.rb_groesse_kohaerenz, sel.chk_punktlabels))
    rechts = sel.rb_groesse_kohaerenz.mapTo(a.auswahlspalte.viewport(), QPoint(0, 0)).x()
    breite = sel.rb_groesse_kohaerenz.sizeHint().width()
    assert rechts + breite <= a.auswahlspalte.viewport().width()
    z = a.plot.zeichnung
    assert z is not None and a.band_fehler.isHidden()
    renderer = a.plot.figure.canvas.get_renderer()  # type: ignore[attr-defined]
    rahmen = a.plot.figure.bbox
    for text in z.texte:
        kasten = text.get_window_extent(renderer)
        assert kasten.x0 >= rahmen.x0 - 1 and kasten.x1 <= rahmen.x1 + 1, text.get_text()
        assert kasten.y0 >= rahmen.y0 - 1 and kasten.y1 <= rahmen.y1 + 1, text.get_text()


# --- Antriebspunkt im Prüfdialog, Grenzen der Spitzensuche --------------------------------------


def test_pruefdialog_zeigt_antriebspunkt_als_werte_ohne_status(
    baue: Bauer, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    daten = synth_geladen(mit_ref2=True).messdaten
    masse = antriebspunkt_masse(werte_aus(daten), antriebspunkt=("Ref2", "Ref1", "akzeleranz"))
    ergebnis = replace(synth_pruefung(), antriebspunkt=masse)
    monkeypatch.setattr(auswerten_reiter, "pruef_job", lambda *_a: ergebnis)
    w, _p = baue()
    a = lade(qtbot, w)
    m = Meldungen(a, monkeypatch)
    a._zeige_pruefdialog()
    d: PruefDialog = m.dialoge[0]
    n = d.tabelle.rowCount()
    zeilen = [[d.tabelle.item(i, j).text() for j in range(5)] for i in range(n)]  # type: ignore[union-attr]
    assert [z[0] for z in zeilen[:2]] == ["P-01", "P-02"]
    werte = zeilen[2:]
    assert werte and all(z[0] == "–" and z[1] == "Wert" for z in werte)
    assert any("Vorzeichen Re{Y}" in z[2] and "ganze Achse" in z[4] for z in werte)
    assert all(z[3] == "Ref2/Ref1" for z in werte)
    assert d.lbl_zusammenfassung.text() == "Prüfung: 1 Warnung, 1 ok"  # Werte zählen nicht mit


def test_grenzen_der_spitzensuche_stehen_in_ansicht_3(reiter: Umgebung) -> None:
    _w, a, _m = reiter
    ansicht(a, 3)
    text = a.auswahl_spitzen.lbl_grenzen.text()
    assert a.auswahl_spitzen.lbl_grenzen.isVisibleTo(a)
    assert "vergleicht jede Linie mit dem Minimum in ±20 Linien (±10 Hz)" in text
    assert "nicht vollständig" in text
    paar = a._paar()
    assert paar is not None and a._cache is not None
    suche = a._cache.paar(*paar).spitzen
    assert all(g in text for g in suche.grenzen)
    assert all(h in a.auswahl_spitzen.lbl_hinweise.text() for h in suche.hinweise)


def test_grenzen_ohne_referenz_leer(baue: Bauer, qtbot: QtBot) -> None:
    w, p = baue()
    p.geladen[PFAD] = synth_geladen(referenz=False)
    a = lade(qtbot, w)
    ansicht(a, 3)
    assert a.auswahl_spitzen.lbl_grenzen.isHidden()
