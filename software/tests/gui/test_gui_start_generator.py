"""Startdialog „echte Messung“ mit Amplitudengrenze (Nutzerentscheid 2026-12-30).

Alle Spannungen sind Testwerte. Dialog ohne und mit Hauptfenster (Attrappe der Sitzung).
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any

import pytest
from gui_hilfen import AttrappenSitzung, bild, eintrag, vorschau_zu
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QLineEdit
from pytestqt.qtbot import QtBot

from ldv_automation.gui import stil
from ldv_automation.gui.anregungsleiste import grenze_aus_eingabe
from ldv_automation.gui.dialoge import DurchgangStartenDialog
from ldv_automation.gui.hauptfenster import Hauptfenster
from ldv_automation.sitzung import Betriebsart, GeneratorStand, StartVorschau

pytestmark = pytest.mark.gui


def _g(amplitude: float | None, offset: float | None = 0.0, aktiv: Any = True) -> GeneratorStand:
    return GeneratorStand(
        generatoren_an=False, aktiv=aktiv, amplitude_v=amplitude, anzahl=1, offset_v=offset
    )


AUS = GeneratorStand(generatoren_an=False, aktiv=False, amplitude_v=0.5, anzahl=1)


def _vorschau(*generatoren: GeneratorStand | None) -> tuple[StartVorschau, ...]:
    from dataclasses import replace

    eintraege = [eintrag(name=f"M{i}") for i in range(len(generatoren))]
    return tuple(
        replace(v, generator=g, messpunkte=9)
        for v, g in zip(vorschau_zu(eintraege), generatoren, strict=True)
    )


def _dialog(qtbot: QtBot, *g: GeneratorStand | None, **kw: Any) -> DurchgangStartenDialog:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    d = DurchgangStartenDialog(_vorschau(*g), **kw)
    qtbot.addWidget(d)
    d.eingabe.setText("MESSEN")
    return d


def _meldung(d: DurchgangStartenDialog) -> str:
    return d.lbl_grenze_meldung.text()


def test_generator_aus_kein_feld_start_wie_bisher(qtbot: QtBot) -> None:
    d = _dialog(qtbot, AUS, AUS)
    assert d.grenze_block.isHidden() and d.btn_starten.isEnabled()
    assert d.amplitudengrenze_v() is None


def test_aktiv_feld_leer_und_pflicht(qtbot: QtBot) -> None:
    d = _dialog(qtbot, AUS, _g(5.0, 0.5))
    assert not d.grenze_block.isHidden()
    assert d.ed_grenze.text() == "" and d.ed_grenze.placeholderText() == ""  # nie vorbelegt
    assert not d.btn_starten.isEnabled() and "Nr 02" in _meldung(d)
    d._annehmen()  # auch nicht an der Sperre vorbei
    assert d.result() != QDialog.DialogCode.Accepted.value
    d.ed_grenze.setText("6,5")
    assert d.btn_starten.isEnabled() and _meldung(d) == "" and d.amplitudengrenze_v() == 6.5
    zelle = d.tabelle.item(1, 4)
    assert zelle is not None and zelle.text() == "AKTIV\nAmplitude 5 V\nOffset 0,5 V"


@pytest.mark.parametrize("text", ["nan", "10,1", "0", "-1", "abc", "inf", "1.000,5"])
@pytest.mark.parametrize("g", [_g(5.0), None], ids=["aktiv", "unbekannt"])
def test_ungueltige_grenze_sperrt(qtbot: QtBot, text: str, g: GeneratorStand | None) -> None:
    d = _dialog(qtbot, g)
    d.ed_grenze.setText(text)
    assert not d.btn_starten.isEnabled() and "ungültig" in _meldung(d)
    assert d.amplitudengrenze_v() is None


@pytest.mark.parametrize("text", ["1.234", "1.000", " 6.500 "])
def test_mehrdeutige_grenze_wie_im_reiter_einstellungen(qtbot: QtBot, text: str) -> None:
    """FINAL-SW-4K 6: gemeinsame Prüfung für Startdialog und Anregungsleiste."""
    d = _dialog(qtbot, _g(0.5))
    d.ed_grenze.setText(text)
    assert not d.btn_starten.isEnabled() and d.amplitudengrenze_v() is None
    assert "mehrdeutig, bitte Komma als Dezimaltrennzeichen verwenden" in _meldung(d)
    assert grenze_aus_eingabe(text)[0] is None
    for eindeutig, wert in (("1,234", 1.234), ("0.750", 0.75), ("6.5", 6.5)):
        assert grenze_aus_eingabe(eindeutig) == (wert, "")


def test_unbekannt_darf_leer_bleiben(qtbot: QtBot) -> None:
    d = _dialog(qtbot, None)
    assert not d.grenze_block.isHidden() and d.btn_starten.isEnabled()
    assert d.amplitudengrenze_v() is None
    hinweis = d.findChild(QLabel, "start_grenze_hinweis")
    assert hinweis is not None and "keine Anregung vorgesehen" in hinweis.text()
    d.ed_grenze.setText("3")
    assert d.btn_starten.isEnabled() and d.amplitudengrenze_v() == 3.0


@pytest.mark.parametrize(
    ("amplitude", "offset", "grenze", "zulaessig"),
    [(5.0, 0.0, "5", True), (5.0, 0.1, "5", False), (12.0, 0.0, "10", False), (5.0, -1.0, "6", 1)],
)
def test_grenze_unter_bekannter_amplitude_gibt_meldung(
    qtbot: QtBot, amplitude: float, offset: float, grenze: str, zulaessig: bool
) -> None:
    d = _dialog(qtbot, _g(amplitude, offset))
    d.ed_grenze.setText(grenze)
    assert d.btn_starten.isEnabled() is bool(zulaessig)
    assert ("über der Grenze" in _meldung(d)) is not bool(zulaessig)


def test_konfiguration_senkt_nur(qtbot: QtBot) -> None:
    d = _dialog(qtbot, _g(5.0), konfig_max_v=4.0)
    assert not d.btn_starten.isEnabled()  # die Konfiguration ersetzt die Eingabe nicht
    d.ed_grenze.setText("8")
    assert not d.btn_starten.isEnabled() and "Grenze 4 V" in _meldung(d)
    hinweis = d.findChild(QLabel, "start_grenze_hinweis")
    assert hinweis is not None and "4 V" in hinweis.text()


def test_amplitude_unbekannt_bei_aktivem_generator(qtbot: QtBot) -> None:
    d = _dialog(qtbot, _g(None, None))
    d.ed_grenze.setText("5")
    assert d.btn_starten.isEnabled()  # die Prüfung vor dem Scan entscheidet
    zelle = d.tabelle.item(0, 4)
    assert zelle is not None and "Amplitude unbekannt" in zelle.text()


@pytest.mark.parametrize("groesse", [(1100, 680), (1366, 768)])
def test_dialog_passt_in_das_fenster(qtbot: QtBot, groesse: tuple[int, int]) -> None:
    d = _dialog(qtbot, _g(5.0, 0.5), None, AUS, konfig_max_v=4.0, prozess_warnung="Zwei PSV")
    d.ed_grenze.setText("8")
    d.show()
    QApplication.processEvents()
    assert d.height() <= groesse[1] and d.width() <= groesse[0]
    assert d.tabelle.viewport().height() >= 120
    for label in d.findChildren(QLabel):
        if label.isVisible() and label.wordWrap():
            assert label.height() >= label.heightForWidth(label.width()), label.objectName()


def _fenster(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, g: GeneratorStand | None, eingabe: str
) -> AttrappenSitzung:
    m = eintrag(name="A")
    s = AttrappenSitzung(
        bild(
            betriebsart=Betriebsart.MESSEN,
            eintraege=[m],
            start_vorschau=vorschau_zu([m], generator=g),
            generator_amplitude_max_v=8.0,
        )
    )
    w = Hauptfenster(s, takt_ms=None)
    qtbot.addWidget(w)

    def bediene(d: QDialog) -> int:
        if not isinstance(d, DurchgangStartenDialog):  # Rückfrage beim Schließen des Fensters
            return d.result()
        d.eingabe.setText("MESSEN")
        feld = d.findChild(QLineEdit, "start_grenze")
        assert feld is not None
        feld.setText(eingabe)
        d.btn_starten.click()
        return d.result()

    monkeypatch.setattr(w, "_fuehre_aus", bediene)
    w.act_start.trigger()
    return s


@pytest.mark.parametrize(
    ("g", "eingabe", "gestartet", "grenze"),
    [
        (_g(5.0), "6,5", True, 6.5),
        (_g(5.0), "", False, None),
        (_g(9.0), "10", False, None),  # Konfiguration 8 V
        (None, "", True, None),
        (AUS, "", True, None),
    ],
    ids=["aktiv", "aktiv_leer", "konfig", "unbekannt_leer", "aus"],
)
def test_hauptfenster_gibt_die_grenze_an_die_sitzung(
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
    g: GeneratorStand | None,
    eingabe: str,
    gestartet: bool,
    grenze: float | None,
) -> None:
    s = _fenster(qtbot, monkeypatch, g, eingabe)
    assert (s.befehle == [("starte", "messen", True)]) is gestartet
    assert s.letzte_grenze == grenze
