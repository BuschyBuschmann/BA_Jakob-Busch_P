"""Anregungsleiste (UI-18 bis UI-30, PL-090 M10; Qt offscreen, Marker ``gui``)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from gui_einstellungen_hilfen import JETZT, EinstellungenAttrappe
from gui_hilfen import bild
from gui_probe_hilfen import ProbeAttrappe, moeglich, stopp_ok, voraussetzungen
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QShortcut
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QScrollArea, QWidget
from pytestqt.qtbot import QtBot

from ldv_automation.ablauf.geraetestand import UNBEKANNTER_GENERATOR, GeraeteStand
from ldv_automation.ablauf.probe import probe_moeglich
from ldv_automation.gui import anregungsleiste as al
from ldv_automation.gui import stil
from ldv_automation.gui import tokens as t
from ldv_automation.gui.einstellungen_modell import REITER_NAMEN, FeldZustand
from ldv_automation.gui.einstellungen_reiter import EinstellungenSeite
from ldv_automation.gui.hauptfenster import REITER_EINSTELLUNGEN, Hauptfenster

pytestmark = pytest.mark.gui

BW = "fft.bandbreite_hz"
OK = t.symbol("fertig")
X = t.symbol("fehler")


class _Uhr:
    def __init__(self) -> None:
        self.t = 100.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def seite(qtbot: QtBot) -> Callable[..., tuple[EinstellungenSeite, ProbeAttrappe]]:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]

    def bau(
        sitzung: Any = None, *, breite: int = 1366, grenze: str = "2"
    ) -> tuple[EinstellungenSeite, Any]:
        s = sitzung or ProbeAttrappe(bild())
        w = EinstellungenSeite(s)
        qtbot.addWidget(w)
        w.resize(breite, 700)
        w.show()
        if isinstance(s, EinstellungenAttrappe):
            w._lesen()
        w.aktualisiere(w._sitzung.zustandsbild())
        assert w.leiste.ed_grenze.text() == ""  # nie vorbelegt (S-40)
        w.leiste.ed_grenze.setText(grenze)
        return w, s

    return bau


def _texte(w: EinstellungenSeite) -> list[str]:
    return [lbl.text() for lbl in w.leiste.bedingung_labels if lbl.isVisible()]


def _namen(s: ProbeAttrappe) -> list[str]:
    return s.namen()


def _aktiv(w: QWidget, qtbot: QtBot) -> None:
    w.activateWindow()
    qtbot.waitUntil(lambda: w.window().isActiveWindow(), timeout=2000)


def test_phasenkonstanten_entsprechen_der_fachlogik() -> None:
    from ldv_automation.ablauf import probe

    for name in (
        "AUS",
        "GESPERRT",
        "VORBEREITET",
        "AUSGABE",
        "STOPPEND",
        "BEENDET",
        "FEHLER",
        "UNKLAR",
    ):
        assert getattr(al, f"PHASE_{name}") == getattr(probe, f"PHASE_{name}")


# --- UI-18 ---------------------------------------------------------------------------------------


def test_leiste_in_jedem_reiter_unten_und_nicht_scrollend_ui18(seite: Any) -> None:
    w, _ = seite()
    leiste = w.leiste
    assert leiste.parent() is not None
    eltern = leiste.parent()
    while eltern is not None:
        assert not isinstance(eltern, QScrollArea)
        eltern = eltern.parent()
    for i, name in enumerate(REITER_NAMEN):
        w.liste.setCurrentRow(i)
        w.aktualisiere(w._sitzung.zustandsbild())
        assert leiste.isVisible(), name
        unten = leiste.mapTo(w, QPoint(0, leiste.height())).y()
        assert abs(unten - w.height()) <= 1, name
        fl = w.flaechen[i]
        assert not fl.isAncestorOf(leiste)
        fl.verticalScrollBar().setValue(fl.verticalScrollBar().maximum())
        assert leiste.mapTo(w, QPoint(0, leiste.height())).y() == unten


def test_tab_reihenfolge_leiste_nach_formular_ui18(seite: Any) -> None:
    w, _ = seite()
    for name in ("Frequenz", "Generator"):
        w.liste.setCurrentRow(REITER_NAMEN.index(name))
        fl = w.flaechen[w.stapel.currentIndex()]
        vorher = w.leiste.cb_punkt.previousInFocusChain()
        assert fl.widget().isAncestorOf(vorher), name
        assert w.leiste.btn_start.nextInFocusChain() is w.leiste.btn_stopp


# --- UI-19 bis UI-22 -----------------------------------------------------------------------------


def test_bedingungsliste_haken_und_kreuz_ui19(seite: Any) -> None:
    w, s = seite()
    assert len(_texte(w)) == 6 and all(x.startswith(OK) for x in _texte(w))
    assert w.leiste.btn_start.isEnabled()
    s.setze(
        probe_moeglich=probe_moeglich(
            voraussetzungen(
                einstellungen_gesetzt=False,
                messpunkt_gesetzt=False,
                verbunden=False,
                ruhe=False,
                betriebssperre_gehalten=False,
            )
        )
    )
    w.leiste.ed_grenze.clear()
    w.aktualisiere(w._sitzung.zustandsbild())
    texte = _texte(w)
    assert len(texte) == 6 and all(x.startswith(X) for x in texte)
    assert not w.leiste.btn_start.isEnabled()
    # kein Grund der Fachfunktion bleibt unzugeordnet (sonst fehlt eine Zeile der Liste)
    assert not any(b.schluessel == "weitere" for b in al.bedingungen(s.bild.probe_moeglich))
    assert "kein Messpunkt gewählt" in " ".join(texte)
    assert w.leiste.btn_start.accessibleDescription() != ""


@pytest.mark.parametrize(
    ("eingabe", "grund"),
    [
        ("", al.TEXT_GRENZE_FEHLT),
        ("  ", al.TEXT_GRENZE_FEHLT),
        *(
            (x, al.TEXT_GRENZE_UNGUELTIG)
            for x in ("0", "-1", "abc", "nan", "inf", "10,01", "1.0,0")
        ),
    ],
)
def test_ohne_gueltige_amplitudengrenze_gesperrt_s40(seite: Any, eingabe: str, grund: str) -> None:
    w, s = seite(grenze=eingabe)
    assert not w.leiste.btn_start.isEnabled()
    assert f"{X} {grund}" in _texte(w) and grund in w.leiste.btn_start.toolTip()
    w.leiste.btn_start.click()
    w.leiste._start()
    assert "probe_start" not in _namen(s)
    w.leiste.ed_grenze.setText("10")
    assert w.leiste.btn_start.isEnabled()


def test_grenze_geht_unveraendert_an_die_sitzung_und_ist_waehrend_der_probe_gesperrt(
    seite: Any,
) -> None:
    w, s = seite(grenze="1,25")
    w.leiste.btn_start.click()
    assert s.grenzen == [1.25]
    s.phase("ausgabe", probe_befehle_fertig=1)
    w.aktualisiere(w._sitzung.zustandsbild())
    assert not w.leiste.ed_grenze.isEnabled() and w.leiste.ed_grenze.text() == "1,25"
    s.phase("beendet", stopp=stopp_ok())
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.ed_grenze.isEnabled()


def test_texte_behaupten_keine_laser_oder_punktfahrt_s41() -> None:
    """Die Software setzt Laser und Messpunkt nie; das sagen auch die Texte."""
    alle = " ".join(str(getattr(al, n)) for n in dir(al) if n.startswith("TEXT_"))
    assert "Laser fährt" not in alle and "Laser an" not in alle
    assert "eingeschaltet" not in al.TEXT_WARNBAND.replace("Generator ein", "")
    assert "in PSV selbst" in al.TEXT_WARNBAND and "in PSV selbst" in al.TEXT_PUNKT_HINWEIS
    assert not any("Laser" in label for _, label, _ in al._BEDINGUNGEN)


def test_git_stand_ist_keine_bedingung_der_leiste_ui21(seite: Any) -> None:
    """S-04 (SPERR-UMB-1): Der Git-Stand erscheint nicht in der Liste und sperrt nichts."""
    w, _ = seite()
    assert not any("Software-Stand" in x for x in _texte(w))
    assert w.leiste.btn_start.isEnabled()
    with pytest.raises(TypeError):
        moeglich(git_dirty=True)


def test_messpunkt_und_einstellungen_ui22(seite: Any) -> None:
    w, s = seite()
    s.setze(probe_moeglich=moeglich(messpunkt_gesetzt=False))
    w.aktualisiere(w._sitzung.zustandsbild())
    assert not w.leiste.btn_start.isEnabled() and f"{X} kein Messpunkt gewählt" in _texte(w)
    s.setze(probe_moeglich=moeglich(einstellungen_gesetzt=False))
    w.aktualisiere(w._sitzung.zustandsbild())
    assert not w.leiste.btn_start.isEnabled()
    assert any(x.startswith(f"{X} Einstellungen sind nicht gesetzt") for x in _texte(w))
    # Fachfunktion sagt „möglich“, aber die Seite hat nicht übernommene Änderungen: gesperrt
    s.setze(probe_moeglich=moeglich())
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.btn_start.isEnabled()
    w.liste.setCurrentRow(REITER_NAMEN.index("Frequenz"))
    w._eingabe(BW, "2500")
    assert w.modell.anzahl_aenderungen() == 1
    assert not w.leiste.btn_start.isEnabled()
    assert f"{X} {al.TEXT_AENDERUNGEN}" in _texte(w)
    # Die Oberfläche entscheidet nicht selbst: sie gibt nie frei, was die Fachfunktion sperrt
    w.modell.verwirf_aenderungen()
    s.setze(probe_moeglich=moeglich(ruhe=False))
    w.aktualisiere(w._sitzung.zustandsbild())
    assert not w.leiste.btn_start.isEnabled()


def test_amplitude_unbekannt_sperrt_start(seite: Any) -> None:
    s = ProbeAttrappe(bild())
    del s.werte["generator.amplitude_v"]
    s.setze(
        geraete_stand=GeraeteStand(
            messpunkte=3, generator=UNBEKANNTER_GENERATOR, quelle="Test", zeit=JETZT
        )
    )
    w, _ = seite(s)
    assert not w.leiste.btn_start.isEnabled()
    assert f"{X} {al.TEXT_AMPLITUDE_UNBEKANNT}" in _texte(w)
    assert w.leiste.lbl_amplitude.text() == "Amplitude: unbekannt"


def test_amplitude_aus_geraetestand_und_null_gesperrt(seite: Any) -> None:
    s = ProbeAttrappe(bild())
    del s.werte["generator.amplitude_v"]  # Gesamtlesung liefert den Generator nicht
    w, _ = seite(s)
    assert w.leiste.lbl_amplitude.text() == "Amplitude: 0,5 V" and w.leiste.btn_start.isEnabled()
    w.leiste.btn_start.click()
    assert s.auftraege[0].amplitude_v == 0.5
    s2 = ProbeAttrappe(bild())
    s2.werte["generator.amplitude_v"] = 0.0
    w2, _ = seite(s2)
    assert not w2.leiste.btn_start.isEnabled()


# --- UI-23 ---------------------------------------------------------------------------------------


def test_punktwahl_bewegt_laser_nicht_ui23(seite: Any) -> None:
    w, s = seite()
    assert w.leiste.cb_punkt.count() == 4  # „kein Punkt“ und Punkt 1 bis 3
    w.leiste.cb_punkt.setCurrentIndex(2)
    assert s.befehle[-1] == ("setze_probe_messpunkt", 2)
    assert [b for b in _namen(s) if b.startswith("probe_")] == []
    assert w.leiste.btn_start.text() == "Anregung starten"
    assert w.leiste.warnband.isVisible()
    assert w.leiste.warnband.geometry().bottom() < w.leiste.rahmen.geometry().top() + 1
    # Fehler der Auswahl wird sichtbar, nicht verschluckt
    s.fehler["setze_probe_messpunkt"] = ValueError("nicht änderbar")
    w.leiste.cb_punkt.setCurrentIndex(1)
    assert "nicht änderbar" in w.leiste.lbl_zustand.text()


# --- UI-24 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("phase", ["vorbereitet", "ausgabe"])
def test_laeuft_sperrt_start_und_einstellungen_ui24(seite: Any, phase: str) -> None:
    w, s = seite()
    s.phase(phase, ok=True)
    w.aktualisiere(w._sitzung.zustandsbild())
    l = w.leiste  # noqa: E741
    assert not l.btn_start.isEnabled() and l.btn_stopp.isEnabled()
    assert l.btn_stopp.property("art") == "gefahr"
    assert l.lbl_amplitude_hinweis.text() == "Anregung läuft; zum Ändern stoppen und neu starten"
    assert not l.cb_punkt.isEnabled()
    w.liste.setCurrentRow(REITER_NAMEN.index("Generator"))
    w.aktualisiere(w._sitzung.zustandsbild())
    fl = w.flaechen[w.stapel.currentIndex()]
    for schluessel in ("generator.amplitude_v", "generator.offset_v"):
        a = w.modell.anzeige(schluessel, w._sperre)
        assert a.zustand is FeldZustand.GESAMTSPERRE and not a.editierbar
        assert a.grund == "Anregung läuft; zum Ändern stoppen und neu starten."
        assert schluessel in fl.zeilen
    assert "zum Ändern stoppen und neu starten" in w.hinweisband.text.text()
    assert not w.btn_uebernehmen.isEnabled()
    s.phase("beendet", stopp=stopp_ok())
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w._sperre is None and l.btn_stopp.property("art") == ""


def test_vorbereiten_zwischen_klick_und_antwort_ui24(seite: Any) -> None:
    w, s = seite()
    w.leiste.btn_start.click()
    assert s.befehle[-1][0] == "probe_start" and s.auftraege[0].amplitude_v == 0.1
    assert s.auftraege[0].offset_v == 0.0
    assert w.leiste.lbl_zustand.text() == "Vorbereiten …"
    assert not w.leiste.btn_start.isEnabled() and w.leiste.btn_stopp.isEnabled()
    assert w.anregung_status_text() == "Anregung: Vorbereiten"
    s.phase("ausgabe", probe_befehle_fertig=1)
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.anregung_status_text() == "Anregung läuft"


# --- UI-25 ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "phase",
    ["aus", "gesperrt", "vorbereitet", "ausgabe", "stoppend", "beendet", "fehler", "unklar"],
)
def test_stopp_in_jedem_zustand_bedienbar_ui25(seite: Any, phase: str) -> None:
    w, s = seite()
    s.phase(phase, ok=phase not in ("fehler", "unklar", "gesperrt"))
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.btn_stopp.isEnabled()
    w.leiste.btn_stopp.click()
    assert _namen(s)[-1] == "probe_stopp"


def test_esc_loest_stopp_aus_ui25(seite: Any, qtbot: QtBot) -> None:
    w, s = seite()
    _aktiv(w, qtbot)
    s.phase("ausgabe")
    w.aktualisiere(w._sitzung.zustandsbild())
    w.leiste.btn_stopp.setFocus()
    QTest.keyClick(w.leiste.btn_stopp, Qt.Key.Key_Escape)
    assert _namen(s).count("probe_stopp") == 1
    # ohne aktive Anregung löst Esc nichts aus
    s.phase("aus", aktiv=False, probe_befehle_fertig=s.pnr)
    s.befehle.clear()
    w.aktualisiere(w._sitzung.zustandsbild())
    QTest.keyClick(w.leiste.btn_stopp, Qt.Key.Key_Escape)
    assert "probe_stopp" not in _namen(s)


def test_stopp_befehlsfehler_wird_alarm_ui25(seite: Any) -> None:
    w, s = seite()
    s.phase("ausgabe")
    s.fehler["probe_stopp"] = RuntimeError("Gerät antwortet nicht")
    w.aktualisiere(w._sitzung.zustandsbild())
    w.leiste.btn_stopp.click()
    assert w.leiste.btn_stopp.isEnabled()
    assert al.TEXT_ALARM in w.hinweisband.text.text()
    assert "Gerät antwortet nicht" in w.hinweisband.text.text()


# --- UI-26 ---------------------------------------------------------------------------------------


def test_stopp_bestaetigt_zeigt_generator_aus_ui26(seite: Any) -> None:
    w, s = seite()
    s.phase("ausgabe")
    s.beim_stopp = {"phase": "beendet", "stopp": stopp_ok()}
    w.aktualisiere(w._sitzung.zustandsbild())
    w.leiste.btn_stopp.click()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert "Generator aus (zurückgelesen)" in w.leiste.lbl_zustand.text()
    assert w.leiste.hinweis() is None and al.TEXT_ALARM not in w.hinweisband.text.text()


def test_alarm_nicht_bestaetigt_bis_quittierung_ui26(seite: Any, qtbot: QtBot) -> None:
    w, s = seite()
    s.phase("fehler", ok=False, meldung="Generator nicht als aus gelesen", anfrage=1)
    w.aktualisiere(w._sitzung.zustandsbild())
    band = w.hinweisband
    assert band.hinweis is not None and band.hinweis.alarm and band.hinweis.stil == "fehler"
    assert "Generator nicht bestätigt aus – Shaker prüfen" in band.text.text()
    assert [b.schluessel for b in band.hinweis.knoepfe] == ["quittieren"]  # nicht schließbar
    assert band.knopf("schliessen") is None
    for _ in range(3):  # bleibt über jeden Takt stehen
        w.aktualisiere(w._sitzung.zustandsbild())
        assert band.hinweis is not None and band.hinweis.alarm
    # Eingaben bleiben gesperrt und Stopp bedienbar
    assert w.leiste.btn_stopp.isEnabled() and w.leiste.sperrt_einstellungen()
    band.knopf("quittieren").click()
    assert band.hinweis is None or not band.hinweis.alarm
    assert al.TEXT_ALARM not in band.text.text()
    assert "Generator möglicherweise noch an" in w.leiste.lbl_zustand.text()
    # ein neuer Fehlerzustand (neue Probe) alarmiert erneut
    s.phase("unklar", ok=False, anfrage=2)
    w.aktualisiere(w._sitzung.zustandsbild())
    assert band.hinweis is not None and band.hinweis.alarm


# --- UI-27 ---------------------------------------------------------------------------------------


def test_aussteuerung_balken_ui27(seite: Any) -> None:
    w, s = seite()
    s.phase("ausgabe")
    s.aussteuerung(52.0, 120.0, None)
    w.aktualisiere(w._sitzung.zustandsbild())
    b = w.leiste.balken
    assert list(b) == ["Top", "Left", "Right"]
    assert b["Top"].text == "52,0 %" and b["Top"].uebersteuert_text == ""
    assert b["Left"].text == "120,0 %" and b["Left"].uebersteuert_text == "übersteuert"
    assert b["Right"].text == "keine Daten" and b["Right"].uebersteuert_text == ""
    assert b["Top"].balken.value() == 52 and b["Left"].balken.value() == 100
    assert (
        b["Left"].balken.property("ueber") == "true"
        and b["Top"].balken.property("ueber") == "false"
    )
    assert "übersteuert" in b["Left"].accessibleName() and "120,0 %" in b["Left"].accessibleName()
    assert w.leiste.status_text() == "Anregung läuft"  # fehlende Werte brechen nichts ab


def test_aussteuerung_ohne_lesewerte_ui27(seite: Any) -> None:
    w, s = seite()
    assert all(x.text == "keine Daten" for x in w.leiste.balken.values())
    s.phase("ausgabe")
    w.aktualisiere(w._sitzung.zustandsbild())  # Lesung fehlt ganz
    assert all(x.text == "keine Daten" for x in w.leiste.balken.values())
    assert w.leiste.sperrt_einstellungen() and w.leiste.btn_stopp.isEnabled()


# --- UI-28 ---------------------------------------------------------------------------------------


def test_aussteuerung_hoechstens_zweimal_pro_sekunde_ohne_layoutwechsel_ui28(
    qtbot: QtBot,
) -> None:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    uhr = _Uhr()
    s = ProbeAttrappe(bild())
    w = EinstellungenSeite(s)
    qtbot.addWidget(w)
    w.leiste._uhr = uhr
    w.resize(1366, 700)
    w.show()
    w._lesen()
    s.phase("ausgabe")
    s.aussteuerung(10.0, 20.0, 30.0)
    w.aktualisiere(w._sitzung.zustandsbild())
    w.leiste.btn_stopp.setFocus()
    fokus = QApplication.focusWidget()
    kinder = [c for c in w.leiste.findChildren(QWidget) if c.isVisible()]
    geometrien = {id(c): c.geometry() for c in kinder}
    assert w.leiste.balken["Top"].text == "10,0 %"
    uhr.t += 0.2
    s.aussteuerung(99.0, 99.0, 99.0)
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.balken["Top"].text == "10,0 %"  # zu früh: nicht aktualisiert
    uhr.t += 0.31
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.balken["Top"].text == "99,0 %"
    s.aussteuerung(1000.0, 5.0, None)  # breiter Text darf nichts verschieben
    uhr.t += 0.6
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.balken["Top"].text == "1000,0 %" and w.leiste.balken["Top"].uebersteuert_text
    assert QApplication.focusWidget() is fokus
    assert {id(c): c.geometry() for c in kinder if id(c) in geometrien} == geometrien


# --- UI-29 ---------------------------------------------------------------------------------------


def _fenster(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, s: Any, antwort: str) -> Hauptfenster:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    w = Hauptfenster(s, takt_ms=None)
    qtbot.addWidget(w)
    w.resize(1366, 768)
    w.show()
    gefragt: list[str] = []

    def fuehre_aus(dialog: Any) -> int:
        gefragt.append(dialog.text())
        knopf = dialog.findChild(QAbstractButton, antwort)
        if knopf is not None:
            knopf.click()
        return 0

    monkeypatch.setattr(w, "_fuehre_aus", fuehre_aus)
    w.gefragt = gefragt  # type: ignore[attr-defined]
    return w


def test_schliessen_stoppt_zuerst_ui29(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    s = ProbeAttrappe(bild())
    s.phase("ausgabe")
    s.beim_stopp = {"phase": "beendet", "stopp": stopp_ok()}
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_ja")
    assert w.close()
    assert w.gefragt == ["Anregung läuft – stoppen und schließen?"]  # type: ignore[attr-defined]
    assert _namen(s) and _namen(s)[-1] == "probe_stopp"
    assert not w.isVisible()


def test_schliessen_abbrechen_stoppt_nicht_ui29(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    s.phase("ausgabe")
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_nein")
    assert not w.close()
    assert "probe_stopp" not in _namen(s) and w.isVisible()


def test_schliessen_bleibt_offen_ohne_bestaetigten_stopp_ui29(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    s.phase("ausgabe")
    s.beim_stopp = {"phase": "fehler", "ok": False, "meldung": "nicht aus"}
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_ja")
    assert not w.close()
    assert _namen(s)[-1] == "probe_stopp" and w.isVisible()
    w.aktualisiere()
    assert (
        w.einstellungen_seite is not None and w.einstellungen_seite.hinweisband.hinweis is not None
    )
    assert w.einstellungen_seite.hinweisband.hinweis.alarm


def test_schliessen_ohne_anregung_fragt_nicht_ui29(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_ja")
    assert w.close()
    assert w.gefragt == [] and "probe_stopp" not in _namen(s)  # type: ignore[attr-defined]


def test_reiterwechsel_stoppt_nicht_statuszeile_zeigt_zustand_ui29(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_nein")
    assert not w.lbl_anregung.isVisible()
    w.reiter.setCurrentIndex(REITER_EINSTELLUNGEN)
    s.phase("ausgabe")
    w.aktualisiere()
    assert w.lbl_anregung.isVisible() and w.lbl_anregung.text() == "Anregung läuft"
    w.reiter.setCurrentIndex(0)
    w.aktualisiere()
    assert w.lbl_anregung.text() == "Anregung läuft" and w.lbl_anregung.isVisible()
    assert w.statuszeile.isAncestorOf(w.lbl_anregung)
    w.reiter.setCurrentIndex(REITER_EINSTELLUNGEN)
    assert "probe_stopp" not in _namen(s)
    s.phase("beendet", stopp=stopp_ok())
    w.aktualisiere()
    assert not w.lbl_anregung.isVisible()


# --- UI-30 ---------------------------------------------------------------------------------------


def test_kein_tastaturkuerzel_zum_starten_ui30(seite: Any, qtbot: QtBot) -> None:
    w, s = seite()
    _aktiv(w, qtbot)
    start = w.leiste.btn_start
    assert start.shortcut().isEmpty() and "&" not in start.text()
    assert start.isEnabled()
    erlaubt = {"Ctrl+Return", "Ctrl+Enter", "Esc", *(f"Ctrl+{i}" for i in range(1, 10))}
    tasten = {k.key().toString() for k in w.findChildren(QShortcut)}
    assert tasten <= erlaubt
    assert not [a for a in w.findChildren(QAction) if not a.shortcut().isEmpty()]
    for ziel in (w.liste, w.leiste.cb_punkt, w.leiste.ed_grenze, w.leiste.btn_stopp, w.pfad):
        ziel.setFocus()
        for taste, mod in (
            (Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier),
            (Qt.Key.Key_Enter, Qt.KeyboardModifier.NoModifier),
            (Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier),
            (Qt.Key.Key_Space, Qt.KeyboardModifier.ControlModifier),
            (Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier),
        ):
            QTest.keyClick(ziel, taste, mod)
    assert "probe_start" not in _namen(s)


@pytest.mark.parametrize("taste", [Qt.Key.Key_Space, Qt.Key.Key_Return])
def test_start_per_leertaste_oder_enter_auf_fokussiertem_knopf_ui30(
    seite: Any, qtbot: QtBot, taste: Qt.Key
) -> None:
    w, s = seite()
    _aktiv(w, qtbot)
    w.leiste.btn_start.setFocus()
    assert w.leiste.btn_start.hasFocus()
    QTest.keyClick(w.leiste.btn_start, taste)
    assert _namen(s).count("probe_start") == 1


def test_start_gesperrt_nicht_per_taste_ui30(seite: Any, qtbot: QtBot) -> None:
    w, s = seite()
    w.leiste.ed_grenze.clear()
    _aktiv(w, qtbot)
    w.leiste.btn_start.setFocus()
    QTest.keyClick(w.leiste.btn_start, Qt.Key.Key_Space)
    QTest.keyClick(w.leiste.btn_start, Qt.Key.Key_Return)
    assert "probe_start" not in _namen(s)


def test_start_prueft_am_frischen_bild_erneut_ui30(seite: Any) -> None:
    w, s = seite()
    assert w.leiste.btn_start.isEnabled()
    s.setze(probe_moeglich=moeglich(messpunkt_gesetzt=False))  # zwischen Takt und Klick gesperrt
    w.leiste.btn_start.click()
    assert "probe_start" not in _namen(s)
    assert not w.leiste.btn_start.isEnabled()


def test_probe_start_valueerror_wird_angezeigt(seite: Any) -> None:
    w, s = seite()
    s.fehler["probe_start"] = ValueError("nicht mit dem Gerät verbunden")
    w.leiste.btn_start.click()
    assert "nicht mit dem Gerät verbunden" in w.leiste.lbl_zustand.text()
    assert w.leiste.btn_start.isEnabled()


def test_umbruch_und_sichtbarkeit_bei_1100x680_ui30(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_nein")
    w.resize(1100, 680)
    w.reiter.setCurrentIndex(REITER_EINSTELLUNGEN)
    seite = w.einstellungen_seite
    assert seite is not None
    seite.liste.setCurrentRow(REITER_NAMEN.index("Frequenz"))
    w.aktualisiere()
    qtbot.wait(50)
    assert w.width() == 1100 and w.height() == 680
    assert seite.leiste.zeilen == 3
    r = seite.rect()
    for teil in (
        seite.hinweisband,
        seite.btn_uebernehmen,
        seite.lbl_stand,
        seite.leiste.btn_start,
        seite.leiste.btn_stopp,
        seite.leiste.aussteuerung,
    ):
        g = teil.mapTo(seite, QPoint(0, 0))
        assert g.x() >= 0 and g.x() + teil.width() <= r.width(), teil.objectName()
        assert g.y() >= 0 and g.y() + teil.height() <= r.height(), teil.objectName()
    # Aussteuerung steht unter den Bedingungen
    assert seite.leiste.aussteuerung.y() >= seite.leiste.bedingungsblock.geometry().bottom()
    # Felder des Reiters „Frequenz“: erste Zeile vollständig im sichtbaren Bereich
    fl = seite.flaechen[seite.stapel.currentIndex()]
    zeile = fl.zeilen[BW]
    ecke = zeile.mapTo(fl.viewport(), QPoint(0, 0))
    assert ecke.y() >= 0 and ecke.y() + zeile.height() <= fl.viewport().height()
    assert fl.viewport().height() >= 100
    # Beschriftungen der Leiste nicht abgeschnitten
    for lbl in seite.leiste.bedingung_labels:
        if lbl.isVisible():
            assert lbl.height() >= lbl.sizeHint().height() or lbl.hasHeightForWidth()
    assert seite.leiste.btn_start.width() >= seite.leiste.btn_start.sizeHint().width()
    w.resize(1366, 768)
    qtbot.wait(50)
    assert seite.leiste.zeilen == 2
    assert seite.leiste.aussteuerung.x() > seite.leiste.bedingungsblock.x()


# --- Integration mit echter Sitzung (Simulator) ---------------------------------------------


def _echte_sitzung(tmp_path: Path, *, grenze: float | None) -> Any:
    from ldv_automation.ablauf.steuerung import AblaufKonfiguration
    from ldv_automation.ablauf.uhr import Testuhr
    from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
    from ldv_automation.protokoll.version import BuildInfo
    from ldv_automation.sitzung import Sitzung
    from ldv_automation.sperre import ART_OBERFLAECHE, Betriebssperre

    uhr = Testuhr()
    git = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")

    def fabrik(art: Any) -> Any:
        return Simulator(
            uhr.monotonic,
            betriebsart=art.value,
            konfiguration=SimulatorKonfiguration(
                generatoren_an=False,
                generator_amplitude_v=0.5,
                aussteuerung_prozent=(40.0, 130.0, 20.0),
            ),
        )

    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=git,
        messdaten_wurzel=wurzel,
        konfiguration=AblaufKonfiguration(generator_amplitude_max_v=grenze),
        betriebssperre=Betriebssperre(tmp_path / "s" / "betrieb.sperre", ART_OBERFLAECHE, "x"),
        sperre_pflicht=lambda _art: True,
    )
    s.verbinde()
    s.verarbeite()
    s.steuerung.setze_einstellungen({"fft.linien": 800})
    s.verarbeite()
    s.testuhr = uhr  # type: ignore[attr-defined]
    return s


def test_simulator_gesperrt_ohne_eingegebene_grenze_s40(tmp_path: Path, seite: Any) -> None:
    s = _echte_sitzung(tmp_path, grenze=2.0)  # die Konfiguration ersetzt die Eingabe nicht
    w, _ = seite(s, grenze="")
    s.verarbeite()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert not w.leiste.btn_start.isEnabled()
    texte = _texte(w)
    assert f"{X} {al.TEXT_GRENZE_FEHLT}" in texte
    assert f"{X} kein Messpunkt gewählt" in texte
    w.leiste.btn_start.click()
    s.verarbeite()
    assert s.zustandsbild().probe.phase == "aus"


def test_simulator_start_aussteuerung_stopp(tmp_path: Path, seite: Any) -> None:
    s = _echte_sitzung(tmp_path, grenze=None)
    w, _ = seite(s, grenze="1,5")
    uhr = _Uhr()
    w.leiste._uhr = uhr
    s.verarbeite()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.cb_punkt.count() > 1
    w.leiste.cb_punkt.setCurrentIndex(1)
    s.verarbeite()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.lbl_amplitude.text() != "Amplitude: unbekannt"
    assert w.leiste.btn_start.isEnabled(), w.leiste.btn_start.accessibleDescription()
    w.leiste.btn_start.click()
    s.verarbeite()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert s.zustandsbild().probe.phase == "ausgabe"
    assert s.zustandsbild().probe.amplitude_max_v == 1.5
    assert w.anregung_status_text() == "Anregung läuft" and not w.leiste.btn_start.isEnabled()
    s.testuhr.vorstellen(5.0)
    s.verarbeite()
    uhr.t += 1.0
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.balken["Left"].uebersteuert_text == "übersteuert"
    assert w.leiste.balken["Top"].text == "40,0 %"
    w.leiste.btn_stopp.click()
    s.verarbeite()
    w.aktualisiere(w._sitzung.zustandsbild())
    assert s.zustandsbild().probe.phase == "beendet"
    assert "Generator aus (zurückgelesen)" in w.leiste.lbl_zustand.text()
    assert w.hinweisband.hinweis is None or not w.hinweisband.hinweis.alarm


def test_ohne_probe_steuerung_bleibt_start_gesperrt(seite: Any) -> None:
    s = EinstellungenAttrappe(bild())
    w, _ = seite(s)
    assert not w.leiste.btn_start.isEnabled() and not w.leiste.btn_stopp.isEnabled()
    assert al.TEXT_KEIN_BACKEND in w.leiste.btn_start.accessibleDescription()


# --- Korrekturpaket K-M10 ----------------------------------------------------------------------


@pytest.mark.parametrize("phase", ["aus", "vorbereitet", "ausgabe", "stoppend", "fehler", "unklar"])
def test_mindestbreite_je_zustand_ui30(seite: Any, phase: str) -> None:
    w, s = seite(breite=1100)
    s.phase(phase, ok=phase not in ("fehler", "unklar"), meldung="Generator nicht als aus gelesen")
    w.aktualisiere(w._sitzung.zustandsbild())
    assert w.leiste.minimumSizeHint().width() <= 1100
    w.resize(1100, 700)
    assert w.leiste.btn_start.width() >= w.leiste.btn_start.sizeHint().width()
    assert w.leiste.rahmen.minimumSizeHint().width() <= 1100


def test_stopp_alarmiert_nach_quittierung_erneut_k_m10(seite: Any) -> None:
    w, s = seite()
    s.phase("fehler", ok=False, anfrage=1)
    w.aktualisiere(w._sitzung.zustandsbild())
    w.hinweisband.knopf("quittieren").click()
    assert w.leiste.hinweis() is None
    w.leiste.btn_stopp.click()  # neuer Stoppbefehl, Phase bleibt „fehler“
    assert w.leiste.hinweis() is not None


def test_start_unerwartete_ausnahme_sperrt_k_m10(seite: Any) -> None:
    w, s = seite()
    s.fehler["probe_start"] = RuntimeError("kaputt")
    w.leiste.btn_start.click()
    assert "kaputt" in w.leiste.lbl_zustand.text()
    assert not w.leiste.btn_start.isEnabled()


def test_schliessen_unklar_hinweis_und_reentrancy_k_m10(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = ProbeAttrappe(bild())
    s.phase("unklar", ok=False)
    s.beim_stopp = {"phase": "unklar", "ok": False}
    w = _fenster(qtbot, monkeypatch, s, "btn_dialog_ja")
    assert not w.close()
    assert "erst, wenn der Generator als aus bestätigt" in w.gefragt[0]  # type: ignore[attr-defined]
    assert not w._schliesse_stoppt
