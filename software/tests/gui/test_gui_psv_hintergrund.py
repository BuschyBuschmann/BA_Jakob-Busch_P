"""GUI #11: PSV-Prozessprüfung beim Klick auf „Start“ im Hintergrund (S1 bis S8).

Ausführen: ``QT_QPA_PLATFORM=offscreen .venv/bin/pytest -o addopts="" -m gui`` mit dieser Datei.
Die Prüfung ist nur eine Warnung (R-002): Fehler und Zeitüberschreitung ergeben „nicht lesbar“,
nie eine Sperre und nie ein stilles Weiterlaufen ohne Hinweis. Die Ausführer-Attrappen halten den
Auftrag zurück, bis der Test ihn freigibt.
"""

from __future__ import annotations

from typing import Any

import pytest
from gui_ausw_hilfen import NieFertigAusfuehrer, SteuerbarerAusfuehrer
from gui_hilfen import AttrappenSitzung, bild, eintrag, vorschau_zu
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QMessageBox
from pytestqt.qtbot import QtBot
from test_gui_fenster import baue as baue
from test_gui_fenster import klicke

from ldv_automation.ablauf.geraetestand import GeneratorStand
from ldv_automation.gui import psv_pruefung
from ldv_automation.gui.anzeige import TEXT_START_ZUSTAND_GEAENDERT
from ldv_automation.gui.dialoge import DurchgangStartenDialog
from ldv_automation.hintergrund import ProzessAusfuehrer
from ldv_automation.psv_prozesse import ProzessStand, lies_prozessliste
from ldv_automation.sitzung import Betriebsart

pytestmark = pytest.mark.gui

ZWEI = ProzessStand(prozessname="PSV.exe", pids=(8932, 9992))
STATUS = "Prüfe PSV-Prozesse …"


def _messen(prozesse: ProzessStand | None = ZWEI) -> AttrappenSitzung:
    m = eintrag(name="A")
    s = AttrappenSitzung(
        bild(betriebsart=Betriebsart.MESSEN, eintraege=[m], start_vorschau=vorschau_zu([m]))
    )
    s.prozesse = prozesse
    return s


def _trocken() -> AttrappenSitzung:
    s = AttrappenSitzung(bild(betriebsart=Betriebsart.TROCKENLAUF, eintraege=[eintrag()]))
    s.prozesse = ZWEI
    return s


def _bestaetigen(d: QDialog) -> None:
    assert isinstance(d, DurchgangStartenDialog)
    d.eingabe.setText("MESSEN")
    d.btn_starten.click()


def _klick(w: Any) -> None:
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)


def test_s1_leser_nicht_im_gui_thread_kein_dialog_start_gesperrt(baue: Any, qtbot: QtBot) -> None:
    """S1: Während der Prüfung kein Leseraufruf der Oberfläche und kein Dialog."""
    s = _messen()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    assert len(ausf.auftraege) == 1 and s.leser.aufrufe == 0
    assert dialoge.gesehen == [] and s.befehle == []
    assert not w.act_start.isEnabled() and not w.btn_start.isEnabled()
    assert w.fortschritt_text.text() == STATUS  # Q-11-3
    w.aktualisiere()  # ein Zustandsbild darf Sperre und Statuszeile nicht zurücknehmen
    assert not w.act_start.isEnabled() and w.fortschritt_text.text() == STATUS
    qtbot.wait(2 * psv_pruefung.PSV_PRUEFUNG_TAKT_MS)
    assert dialoge.gesehen == [] and s.befehle == []


def test_s2_nach_freigabe_derselbe_dialog_mit_beiden_pids(baue: Any, qtbot: QtBot) -> None:
    """S2: Nach dem Ergebnis erscheint der Startdialog mit der Warnung wie bisher."""
    s = _messen()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    gesehen: dict[str, str] = {}

    def aktion(d: QDialog) -> None:
        assert isinstance(d, DurchgangStartenDialog)
        gesehen["text"] = d.prozess_warnung.text()
        _bestaetigen(d)

    dialoge.aktionen.append(aktion)
    _klick(w)
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=2000)
    assert "Es laufen 2 PSV-Prozesse (PIDs 8932, 9992)" in gesehen["text"]
    assert s.befehle == [("starte", "messen", True)]
    assert s.leser.aufrufe == 1  # genau eine Prüfung
    assert w._psv_pruefung is None and w.fortschritt_text.text() != STATUS


def test_s3_ergebnis_vom_klick_geht_an_die_sitzung(baue: Any, qtbot: QtBot) -> None:
    """S3 (GUI-Seite): Die Sitzung bekommt das Ergebnis vom Klick, nicht vom Dialog."""
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    _klick(w)
    s.prozesse = ProzessStand(prozessname="PSV.exe", pids=(1,))  # ändert sich nach dem Klick
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(s.befehle), timeout=2000)
    assert s.letzter_psv_prozesse is not None and s.letzter_psv_prozesse.pids == (1,)
    # Der Job lief mit dem Leser des Klicks genau einmal; nach dem Dialog wird nicht neu gelesen.
    assert s.leser.aufrufe == 1


def test_s4_doppelklick_ein_auftrag_ein_start(baue: Any, qtbot: QtBot) -> None:
    """S4: Doppelklick, F5 und direkter Aufruf erzeugen keinen zweiten Auftrag."""
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    _klick(w)
    _klick(w)
    QTest.keyClick(w, Qt.Key.Key_F5)
    w._start()  # Sperre der Aktion (``act_start.isEnabled()``)
    assert len(ausf.auftraege) == 1
    # zweiter Schutz allein: Aktion künstlich frei, die Prüfung dieses Klicks läuft noch
    w.act_start.setEnabled(True)
    w._start()
    assert len(ausf.auftraege) == 1 and w._psv_pruefung is not None
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(s.befehle), timeout=2000)
    qtbot.wait(2 * psv_pruefung.PSV_PRUEFUNG_TAKT_MS)
    assert s.namen() == ["starte"] and len(ausf.auftraege) == 1 and len(dialoge.gesehen) == 1


def test_s5_schliessen_waehrend_der_pruefung_bricht_ab_ohne_dialog(baue: Any, qtbot: QtBot) -> None:
    """S5: Schließen beendet den Ausführer; es erscheint kein Dialog und es startet nichts."""
    s = _messen()
    ausf = NieFertigAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    assert len(ausf.auftraege) == 1
    dialoge.aktionen.append(klicke("Verwerfen"))  # ungespeicherte Warteschlange
    assert w.close()
    assert [d.windowTitle() for d in dialoge.gesehen] == ["Warteschlange nicht gespeichert"]
    assert ausf.beendet and ausf.auftraege[0].abgebrochen
    qtbot.wait(3 * psv_pruefung.PSV_PRUEFUNG_TAKT_MS)
    assert len(dialoge.gesehen) == 1 and s.befehle == []  # nur die Frage zur Warteschlange
    assert not w._psv_timer.isActive()


def test_s5_ergebnis_nach_dem_schliessen_startet_nichts(baue: Any, qtbot: QtBot) -> None:
    s = _messen()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    dialoge.aktionen.append(klicke("Verwerfen"))
    assert w.close()
    ausf.auftraege[0].freigegeben = True  # zu spät: der Auftrag ist abgebrochen
    qtbot.wait(3 * psv_pruefung.PSV_PRUEFUNG_TAKT_MS)
    assert len(dialoge.gesehen) == 1 and s.befehle == []


def _nur_meldung(dialoge: Any) -> QMessageBox:
    """Genau ein Dialog, und zwar die Meldung zum geänderten Zustand (kein Startdialog)."""
    assert len(dialoge.gesehen) == 1
    box = dialoge.gesehen[0]
    assert isinstance(box, QMessageBox) and not isinstance(box, DurchgangStartenDialog)
    assert box.text() == TEXT_START_ZUSTAND_GEAENDERT
    return box


def test_s6_betriebsart_waehrend_der_pruefung_nur_meldung_kein_start(
    baue: Any, qtbot: QtBot
) -> None:
    """S6 / REV-REST-3 MINOR 1 (Beleg b): Wechsel MESSEN → SIMULATOR während der Prüfung."""
    s = _messen()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    s.setze(betriebsart=Betriebsart.SIMULATOR)
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=2000)
    _nur_meldung(dialoge)
    assert s.befehle == [] and w._psv_pruefung is None and not w._psv_timer.isActive()
    assert w.act_start.isEnabled()  # Start ist wieder frei, erneut auslösbar


def test_s6_generator_waehrend_der_pruefung_nur_meldung_kein_start(baue: Any, qtbot: QtBot) -> None:
    """REV-REST-3 MINOR 1 (Beleg a): Generator beim Klick aus, während der Prüfung „aktiv, 5 V“."""
    m = eintrag(name="A")
    aus = GeneratorStand(generatoren_an=False, aktiv=False, amplitude_v=0.0, anzahl=1)
    an = GeneratorStand(generatoren_an=False, aktiv=True, amplitude_v=5.0, anzahl=1)
    s = AttrappenSitzung(
        bild(
            betriebsart=Betriebsart.MESSEN,
            eintraege=[m],
            start_vorschau=vorschau_zu([m], generator=aus),
        )
    )
    s.prozesse = ZWEI
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    s.setze(start_vorschau=vorschau_zu([m], generator=an))
    w.aktualisiere()  # das Fenster zeigt den neuen Stand, wie im Betrieb
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=2000)
    _nur_meldung(dialoge)
    assert s.befehle == [] and w.act_start.isEnabled()


def test_gleicher_stand_nach_der_pruefung_zeigt_den_startdialog(baue: Any, qtbot: QtBot) -> None:
    """Gegenprobe: Ein bloß erhöhtes Zustandsbild (Revision) unterdrückt den Dialog nicht."""
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    _klick(w)
    s.setze(revision=s.bild.revision + 5)
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(s.befehle), timeout=2000)
    assert [d.windowTitle() for d in dialoge.gesehen] != [] and s.namen() == ["starte"]


def test_start_bindet_betriebsart_und_kennung_an_den_klick_nicht_an_das_aktuelle_bild(
    baue: Any,
) -> None:
    """REV-REST-3 MINOR 2: ``_start_weiter`` nutzt den Klick-Stand, nicht das aktuelle Bild."""
    s = _trocken()
    w, dialoge = baue(s, ausfuehrer=SteuerbarerAusfuehrer())
    klick = s.bild
    s.setze(betriebsart=Betriebsart.SIMULATOR, warteschlangen_kennung="andere-kennung")
    w.aktualisiere()
    assert w.bild.warteschlangen_kennung == "andere-kennung"
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    w._start_weiter(klick, "trockenlauf", ZWEI)
    assert s.letzter_start == (Betriebsart.TROCKENLAUF, klick.warteschlangen_kennung)
    assert klick.warteschlangen_kennung != "andere-kennung"


@pytest.mark.parametrize("ende", ["frist", "dialog_abbruch"])
def test_start_ist_nach_frist_und_nach_dialogabbruch_wieder_frei(
    baue: Any, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, ende: str
) -> None:
    """REV-REST-3 MINOR 2: Start-Aktion und Statuszeile sind schon beim Dialog zurückgesetzt."""
    s = _trocken()
    if ende == "frist":
        monkeypatch.setattr(psv_pruefung, "PSV_PRUEFUNG_FRIST_S", 0.1)
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    stand: dict[str, Any] = {}

    def aktion(d: Any) -> None:
        stand["frei_im_dialog"] = w.act_start.isEnabled()
        stand["text_im_dialog"] = w.fortschritt_text.text()
        klicke("Abbrechen")(d)

    dialoge.aktionen.append(aktion)
    _klick(w)
    if ende == "dialog_abbruch":
        ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=3000)
    assert stand["frei_im_dialog"] and stand["text_im_dialog"] != STATUS
    assert w.act_start.isEnabled() and w.btn_start.isEnabled() and s.befehle == []
    assert w._psv_pruefung is None and not w._psv_timer.isActive()


def test_prozess_wird_nach_der_frist_beendet(
    baue: Any, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REV-REST-3 MINOR 2: Bei Fristablauf wird der Hintergrundprozess abgebrochen."""
    monkeypatch.setattr(psv_pruefung, "PSV_PRUEFUNG_FRIST_S", 0.1)
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Abbrechen"))
    _klick(w)
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=3000)
    assert ausf.auftraege[0].abgebrochen


@pytest.mark.parametrize("modus", ["frist", "fehler", "start"])
def test_s7_fehler_und_frist_geben_dieselbe_warnung_start_bleibt_moeglich(
    baue: Any, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, modus: str
) -> None:
    """S7: Frist, Jobfehler und Startfehler ergeben „nicht lesbar“, nie eine Sperre."""
    s = _trocken()
    if modus == "frist":
        monkeypatch.setattr(psv_pruefung, "PSV_PRUEFUNG_FRIST_S", 0.1)
        ausf: Any = NieFertigAusfuehrer()
        grund = "Prüfung nicht rechtzeitig"
    elif modus == "fehler":
        ausf = SteuerbarerAusfuehrer()
        grund = "Prüfung fehlgeschlagen"
    else:

        class Defekt:
            def starte(self, *_a: Any) -> Any:
                raise OSError("kein Prozess")

            def beende(self) -> None:
                pass

        ausf = Defekt()
        grund = "Prüfung nicht startbar"
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    if modus == "fehler":
        monkeypatch.setattr(ausf, "starte", lambda *_a: _Defekter())
    _klick(w)
    qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=3000)
    box = dialoge.gesehen[0]
    assert isinstance(box, QMessageBox)
    assert "PSV-Prozessliste nicht lesbar" in box.informativeText()
    assert grund in box.informativeText()
    assert "Der Start bleibt möglich." in box.informativeText()
    assert s.namen() == ["starte"]  # Start nach „Trockenlauf starten“ nicht blockiert
    assert s.letzter_psv_prozesse is not None and not s.letzter_psv_prozesse.lesbar
    assert w._psv_pruefung is None and STATUS not in w.act_start.toolTip()


class _Defekter:
    """Auftrag, dessen Ergebnis eine Ausnahme wirft (Job im Prozess abgestürzt)."""

    def fertig(self) -> bool:
        return True

    def ergebnis(self) -> Any:
        raise RuntimeError("Absturz")

    def abbrechen(self) -> None:
        pass


def test_s8_ohne_echte_psv_kein_prozess(baue: Any, qtbot: QtBot) -> None:
    """S8: Ohne Prüfung (Simulator, Trockenlauf ohne echte PSV) startet kein Auftrag."""
    ausf = SteuerbarerAusfuehrer()
    s = AttrappenSitzung(bild(eintraege=[eintrag()]))  # Simulator
    w, _ = baue(s, ausfuehrer=ausf)
    _klick(w)
    assert ausf.auftraege == [] and s.namen() == ["starte"] and s.letzter_psv_prozesse is None
    t = AttrappenSitzung(bild(betriebsart=Betriebsart.TROCKENLAUF, eintraege=[eintrag()]))
    t.prozesse = None  # Sitzung meldet: keine Prüfung (kein Leser oder keine echte PSV)
    w2, dialoge2 = baue(t, ausfuehrer=ausf)
    dialoge2.aktionen.append(klicke("Trockenlauf starten"))
    _klick(w2)
    assert ausf.auftraege == [] and t.namen() == ["starte"]


def test_offener_dialog_stapelt_keinen_startdialog_darueber(
    baue: Any, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ein anderer modaler Dialog hat Vorrang: Das Ergebnis wird erst danach übernommen."""
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    offen = [True]
    monkeypatch.setattr(
        "ldv_automation.gui.hauptfenster.QApplication.activeModalWidget",
        staticmethod(lambda: w if offen[0] else None),
    )
    _klick(w)
    ausf.auftraege[0].freigegeben = True
    qtbot.wait(3 * psv_pruefung.PSV_PRUEFUNG_TAKT_MS)
    assert dialoge.gesehen == [] and s.befehle == []
    offen[0] = False
    qtbot.waitUntil(lambda: bool(s.befehle), timeout=2000)
    assert len(dialoge.gesehen) == 1


def test_echter_prozess_unter_linux_ergibt_nicht_lesbar_ohne_blockade(
    baue: Any, qtbot: QtBot
) -> None:
    """Echter spawn-Prozess mit dem echten Leser: außerhalb von Windows „nicht lesbar“."""
    s = _trocken()
    s.leser = lies_prozessliste  # type: ignore[assignment]  # picklebar, wie im Betrieb
    ausf = ProzessAusfuehrer()
    try:
        w, dialoge = baue(s, ausfuehrer=ausf)
        dialoge.aktionen.append(klicke("Trockenlauf starten"))
        _klick(w)
        assert dialoge.gesehen == []  # Klick kehrt sofort zurück
        qtbot.waitUntil(lambda: bool(dialoge.gesehen), timeout=20000)
        box = dialoge.gesehen[0]
        assert isinstance(box, QMessageBox)
        assert "PSV-Prozessliste nicht lesbar" in box.informativeText()
        assert s.namen() == ["starte"]
    finally:
        ausf.beende()


def test_schliessen_abgelehnt_laesst_die_pruefung_weiterlaufen(baue: Any, qtbot: QtBot) -> None:
    """Wird das Schließen verworfen („Abbrechen“), bleibt die Prüfung samt Start erhalten."""
    s = _trocken()
    ausf = SteuerbarerAusfuehrer()
    w, dialoge = baue(s, ausfuehrer=ausf)
    _klick(w)
    dialoge.aktionen.append(klicke("Abbrechen"))  # Frage zur ungespeicherten Warteschlange
    assert not w.close()
    assert not ausf.auftraege[0].abgebrochen and w._psv_timer.isActive()
    dialoge.aktionen.append(klicke("Trockenlauf starten"))
    ausf.auftraege[0].freigegeben = True
    qtbot.waitUntil(lambda: bool(s.befehle), timeout=2000)
