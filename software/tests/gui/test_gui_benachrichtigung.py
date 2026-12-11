"""A6-2: Chip, Dialog, Startdialog-Zeile, Hinweisband und Schließen der Benachrichtigung (Qt).

Ausführen: ``QT_QPA_PLATFORM=offscreen uv run pytest -o addopts="" -m gui`` mit dieser Datei.
Die meisten Tests nutzen eine Sitzungsattrappe, die das Protokoll ``BenachrichtigungsKern``
erfüllt und Aufrufe aufzeichnet; die Dateitests nutzen die echte Sitzung mit Benachrichtiger.
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import pytest
from gui_hilfen import (
    AttrappenSitzung,
    Z,
    bild,
    echte_sitzung,
    eintrag,
    vorschau_zu,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QLabel, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from ldv_automation.benachrichtigung import (
    AttrappenModus,
    Benachrichtiger,
    MailAttrappe,
    lade_adressbuch,
)
from ldv_automation.gui import stil
from ldv_automation.gui import tokens as t
from ldv_automation.gui.benachrichtigung_dialog import BenachrichtigungDialog
from ldv_automation.gui.dialoge import DurchgangStartenDialog
from ldv_automation.gui.hauptfenster import Hauptfenster
from ldv_automation.sitzung import (
    Anlass,
    BenachrichtigungsBild,
    Betriebsart,
    KanalBild,
    ZustellStatus,
    Zustellung,
)

pytestmark = pytest.mark.gui

NAMEN = ("A. Beispiel", "B. Beispiel", "C. Beispiel")
ADRESSEN = (
    "daniel.beispiel@example.invalid",
    "florian.beispiel@example.invalid",
    "anna.beispiel@example.invalid",
)
VERBOTEN = ("zugestellt", "gesendet", "angekommen")
GUI_QUELLEN = Path(__file__).resolve().parents[2] / "src" / "ldv_automation" / "gui"


def zust(
    nummer: int,
    status: ZustellStatus = ZustellStatus.UEBERGEBEN,
    empfaenger: str = "A. Beispiel",
    anlass: Anlass = Anlass.MESSUNG_FERTIG,
    detail: str = "",
    minute: int = 10,
) -> Zustellung:
    return Zustellung(
        nummer=nummer,
        anlass=anlass,
        kanal="outlook",
        empfaenger=empfaenger,
        status=status,
        zeitpunkt=datetime.fromisoformat(f"2026-12-11T14:{minute:02d}:05+00:00"),
        detail=detail,
    )


def ben(**felder: Any) -> BenachrichtigungsBild:
    werte: dict[str, Any] = {
        "aktiv": True,
        "namen": NAMEN,
        "gewaehlt": NAMEN[:2],
        "standard": NAMEN[:2],
        "kanaele": (KanalBild("outlook", False, None),),
        "zustellungen": (),
        "frist_s": 5.0,
        "speicherbar": True,
    }
    werte.update(felder)
    return BenachrichtigungsBild(**werte)


class BenAttrappe(AttrappenSitzung):
    """Sitzungsattrappe mit Benachrichtigung (erfüllt ``BenachrichtigungsKern``)."""

    def __init__(self, ben_bild: BenachrichtigungsBild, *, anfang: Any = None) -> None:
        super().__init__(anfang)
        self.ben = ben_bild
        self.aufrufe: list[tuple[Any, ...]] = []
        self.speicher_fehler: str | None = None
        self.schliess_rueckgabe = 0
        self.beim_schliessen: Callable[[], None] | None = None

    def aendere(self, **felder: Any) -> None:
        self.ben = dataclasses.replace(self.ben, **felder)

    def benachrichtigung_bild(self) -> BenachrichtigungsBild:
        return self.ben

    def waehle_empfaenger(self, *namen: str) -> None:
        self.aufrufe.append(("waehle", namen))
        self.aendere(gewaehlt=tuple(n for n in self.ben.namen if n in namen))

    def waehle_standard_empfaenger(self) -> None:
        self.aufrufe.append(("standard",))
        self.aendere(gewaehlt=self.ben.standard)

    def waehle_keine_empfaenger(self) -> None:
        self.aufrufe.append(("keine",))
        self.aendere(gewaehlt=())

    def sende_testnachricht(self, *, warte: bool = True) -> tuple[Zustellung, ...]:
        self.aufrufe.append(("test", warte))
        if not self.ben.gewaehlt:
            raise ValueError("Testnachricht nicht gesendet: kein Empfänger gewählt")
        self.aendere(ausstehend=1)
        return ()

    def beende_test(self, status: ZustellStatus = ZustellStatus.UEBERGEBEN) -> None:
        nummer = max((z.nummer for z in self.ben.zustellungen), default=0) + 1
        neu = tuple(
            zust(nummer, status, e, Anlass.TEST, detail="" if status.name == "UEBERGEBEN" else "x")
            for e in self.ben.gewaehlt
        )
        self.aendere(zustellungen=(*self.ben.zustellungen, *neu), ausstehend=0)

    def speichere_standard_empfaenger(self) -> None:
        self.aufrufe.append(("speichern",))
        if self.speicher_fehler is not None:
            raise ValueError(self.speicher_fehler)
        self.aendere(standard=self.ben.gewaehlt)

    def schliesse_benachrichtigung(self, timeout_s: float | None = None) -> int:
        self.aufrufe.append(("schliesse", timeout_s))
        if self.beim_schliessen is not None:
            self.beim_schliessen()
        return self.schliess_rueckgabe


class Dialoge:
    """Ersatz für ``Hauptfenster._fuehre_aus``: merkt Dialoge (kein modaler Lauf)."""

    def __init__(self) -> None:
        self.gesehen: list[QDialog] = []
        self.aktionen: list[Callable[[QDialog], None]] = []

    def __call__(self, dialog: QDialog) -> int:
        self.gesehen.append(dialog)
        if self.aktionen:
            self.aktionen.pop(0)(dialog)
        return dialog.result()


@pytest.fixture
def baue(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Callable[..., tuple[Hauptfenster, Dialoge]]]:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    erzeugt: list[Hauptfenster] = []

    def bau(sitzung: Any, *, breite: int = 1366, hoehe: int = 768) -> tuple[Hauptfenster, Dialoge]:
        w = Hauptfenster(sitzung, takt_ms=None)
        dialoge = Dialoge()
        monkeypatch.setattr(w, "_fuehre_aus", dialoge)
        qtbot.addWidget(w)
        w.resize(breite, hoehe)
        w.show()
        qtbot.waitExposed(w)
        w.activateWindow()
        qtbot.waitUntil(w.isActiveWindow, timeout=2000)
        QApplication.processEvents()
        erzeugt.append(w)
        return w, dialoge

    yield bau
    for w in erzeugt:
        w._timer.stop()
        for d in w.findChildren(BenachrichtigungDialog):
            d.hide()


def fokus_ist(widget: QWidget) -> bool:
    """Prüft den Tastaturfokus (ohne Typverengung durch ``is``)."""
    return QApplication.focusWidget() is widget


def zelle(d: BenachrichtigungDialog, zeile: int, spalte: int) -> str:
    item = d.tabelle.item(zeile, spalte)
    assert item is not None
    return item.text()


def letzter(s: BenAttrappe) -> tuple[Any, ...]:
    """Letzter aufgezeichneter Aufruf (ohne Typverengung durch ``==``)."""
    return s.aufrufe[-1]


def oeffne(w: Hauptfenster) -> BenachrichtigungDialog:
    w.btn_benachrichtigung.click()
    QApplication.processEvents()
    dialog = w.findChild(BenachrichtigungDialog)
    assert dialog is not None and dialog.isVisible()
    return dialog


def alle_texte(wurzel: QWidget) -> list[str]:
    """Alle sichtbaren und unsichtbaren Texte, Tooltips und Namen unterhalb von ``wurzel``."""
    texte: list[str] = []
    for widget in [wurzel, *wurzel.findChildren(QWidget)]:
        texte += [widget.toolTip(), widget.accessibleName(), widget.accessibleDescription()]
        text = getattr(widget, "text", None)
        if callable(text):
            texte.append(str(text()))
        if hasattr(widget, "rowCount") and hasattr(widget, "item"):
            for r in range(widget.rowCount()):
                for c in range(cast(Any, widget).columnCount()):
                    item = widget.item(r, c)
                    if item is not None:
                        texte += [item.text(), item.toolTip()]
    return [x for x in texte if x]


def knopf(dialog: QDialog, objekt: str) -> QPushButton:
    k = dialog.findChild(QPushButton, objekt)
    assert k is not None, objekt
    return k


# --- UI-1, UI-2, UI-3 Chip --------------------------------------------------------------------


def test_ui_1_chip_per_tab_erreichbar_fokus_sichtbar_und_enter_leertaste_oeffnen(
    baue: Any, qtbot: QtBot
) -> None:
    w, _ = baue(BenAttrappe(ben()))
    chip = w.btn_benachrichtigung
    assert chip.objectName() == "btn_benachrichtigung"
    assert chip.focusPolicy() == Qt.FocusPolicy.StrongFocus
    w.btn_einstellungen.setFocus()
    aktuell = QApplication.focusWidget()
    assert aktuell is not None
    QTest.keyClick(aktuell, Qt.Key.Key_Tab)
    assert fokus_ist(chip)
    # sichtbarer Fokus: eigene Stilregel mit dickerem Rahmen
    app = cast(QApplication, QApplication.instance())
    assert "QToolButton#btn_benachrichtigung:focus" in app.styleSheet()
    for taste in (Qt.Key.Key_Return, Qt.Key.Key_Space):
        chip.setFocus()
        QTest.keyClick(chip, taste)
        QApplication.processEvents()
        dialog = w.findChild(BenachrichtigungDialog)
        assert dialog is not None and dialog.isVisible(), taste
        dialog.reject()
        assert not dialog.isVisible()


def test_ui_2_chip_zeigt_alle_zustaende_mit_symbol_wort_tooltip_und_accessiblename(
    baue: Any,
) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s, breite=1366)
    chip = w.btn_benachrichtigung
    brief = t.symbol("brief")
    erwartet: list[tuple[dict[str, Any], str, str]] = [
        ({}, f"{brief} Outlook {t.symbol('fertig')}", "bereit"),
        (
            {"kanaele": (KanalBild("outlook", False, zust(1, ZustellStatus.FEHLER)),)},
            f"{brief} Outlook {t.symbol('warnung')}",
            "fehlgeschlagen",
        ),
        (
            {"kanaele": (KanalBild("outlook", True, None),)},
            f"{brief} Outlook {t.symbol('sanduhr')}",
            "hängt",
        ),
        ({"gewaehlt": ()}, f"{brief} keine Benachrichtigung", "keine Empfänger"),
        ({"aktiv": False, "kanaele": ()}, f"{brief} aus", "ausgeschaltet"),
        (
            {"aktiv": False, "adressbuch_fehler": "x.json nicht lesbar", "kanaele": ()},
            f"{brief} nicht eingerichtet",
            "nicht eingerichtet",
        ),
    ]
    for felder, text, wort in erwartet:
        s.ben = ben(**felder)
        w.aktualisiere()
        assert chip.text() == text
        assert wort in chip.toolTip() and chip.accessibleName() == chip.toolTip()
        assert len(chip.toolTip()) > len(chip.text())


def test_ui_2_sitzung_ohne_benachrichtigung_ist_nicht_eingerichtet(baue: Any) -> None:
    w, _ = baue(AttrappenSitzung(bild()))
    assert w.btn_benachrichtigung.text() == f"{t.symbol('brief')} nicht eingerichtet"
    assert "nicht eingerichtet" in w.btn_benachrichtigung.toolTip()
    w.btn_benachrichtigung.click()  # keine Ausnahme, kein Dialog
    assert w.findChild(BenachrichtigungDialog) is None


def test_ui_3_bei_1100_px_nur_symbole_und_durchgangsanzeige_nicht_gekuerzt(baue: Any) -> None:
    s = BenAttrappe(
        ben(gewaehlt=()),
        anfang=bild(
            durchgang=Z.PAUSE_ANGEFORDERT,
            betriebsart=Betriebsart.NUR_LESEN,
            eintraege=[eintrag(zustand="laeuft", nummer=12)],
        ),
    )
    w, _ = baue(s, breite=1100, hoehe=680)
    chip = w.btn_benachrichtigung
    assert w.width() == 1100 and w.minimumWidth() == 1100
    assert chip.text() == f"{t.symbol('brief')} {t.symbol('wartend')}"
    assert "keine Empfänger" in chip.toolTip() and chip.accessibleName() == chip.toolTip()
    lbl = w.lbl_durchgang
    assert lbl.width() >= lbl.fontMetrics().horizontalAdvance(lbl.volltext())
    assert chip.geometry().right() <= w.statuszeile.width()
    # ab größerer Breite wieder Symbol + Wort
    w.resize(1366, 768)
    QApplication.processEvents()
    assert chip.text() == f"{t.symbol('brief')} keine Benachrichtigung"
    assert lbl.width() >= lbl.fontMetrics().horizontalAdvance(lbl.volltext())


def test_ui_17_chip_bei_1100_und_125_prozent_schrift_ohne_verdraengung(baue: Any) -> None:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    alt = app.font()
    gross = app.font()
    gross.setPointSizeF(alt.pointSizeF() * 1.25)
    app.setFont(gross)
    try:
        s = BenAttrappe(ben(kanaele=(KanalBild("outlook", True, None),)))
        w, _ = baue(s, breite=1100, hoehe=680)
        w.resize(1100, 680)
        QApplication.processEvents()
        assert w.width() == 1100
        assert w.btn_benachrichtigung.geometry().right() <= w.statuszeile.width()
        assert w.btn_benachrichtigung.isVisible() and w.btn_einstellungen.isVisible()
    finally:
        app.setFont(alt)


# --- UI-4 bis UI-8 Dialog ---------------------------------------------------------------------


def test_ui_4_dialog_zeigt_alle_namen_als_kontrollkaestchen_vorbelegt(baue: Any) -> None:
    w, _ = baue(BenAttrappe(ben()))
    d = oeffne(w)
    kaesten = d.findChildren(QCheckBox)
    assert [k.text() for k in kaesten] == list(NAMEN)
    assert [k.isChecked() for k in kaesten] == [True, True, False]
    assert d.windowTitle() == "Benachrichtigung" and not d.isModal()
    assert d.minimumWidth() >= 560 and d.minimumHeight() >= 440
    assert "Ohne Speichern gilt die Wahl nur für diese Sitzung. Adressen werden nie angezeigt." in (
        alle_texte(d)
    )
    assert any("Übergeben heißt: an Outlook weitergereicht." in x for x in alle_texte(d))


def test_ui_5_kaestchen_standard_keine_wirken_sofort_auf_sitzung_chip_und_startzeile(
    baue: Any,
) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    d = oeffne(w)
    kaesten = d.findChildren(QCheckBox)
    kaesten[2].click()
    assert letzter(s) == ("waehle", NAMEN)
    assert s.ben.gewaehlt == NAMEN
    assert w.btn_benachrichtigung.toolTip().endswith(", ".join(NAMEN))
    kaesten[0].click()
    assert letzter(s) == ("waehle", NAMEN[1:])
    knopf(d, "btn_ben_keine").click()
    assert letzter(s) == ("keine",)
    assert [k.isChecked() for k in kaesten] == [False, False, False]
    assert w.btn_benachrichtigung.text() == f"{t.symbol('brief')} keine Benachrichtigung"
    knopf(d, "btn_ben_standard").click()
    assert letzter(s) == ("standard",)
    assert [k.isChecked() for k in kaesten] == [True, True, False]
    assert w.btn_benachrichtigung.text().endswith(t.symbol("fertig"))


def test_ui_6_testnachricht_deaktiviert_waehrend_laeuft_ergebnis_in_zeile_und_liste(
    baue: Any,
) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    d = oeffne(w)
    test = knopf(d, "btn_ben_test")
    assert test.isEnabled() and test.text() == "Testnachricht senden"
    test.click()
    assert letzter(s) == ("test", False)  # nie warten, nie blockieren
    assert not test.isEnabled() and test.text() == "wird übergeben …"
    s.beende_test()
    w.aktualisiere()
    assert test.isEnabled() and test.text() == "Testnachricht senden"
    ergebnis = d.findChild(QLabel, "ben_ergebnis")
    assert ergebnis is not None
    assert "Testnachricht an Outlook übergeben" in ergebnis.text()
    assert all(n in ergebnis.text() for n in NAMEN[:2])
    zeilen = [[zelle(d, r, c) for c in range(5)] for r in range(d.tabelle.rowCount())]
    assert len(zeilen) == 2 and all(
        z[3] == "Test" and z[4] == "an Outlook übergeben" for z in zeilen
    )


def test_ui_6_ohne_empfaenger_deaktiviert_mit_tooltip_und_fehler_wird_angezeigt(
    baue: Any,
) -> None:
    s = BenAttrappe(ben(gewaehlt=()))
    w, _ = baue(s)
    d = oeffne(w)
    test = knopf(d, "btn_ben_test")
    assert not test.isEnabled() and test.toolTip() == "Kein Empfänger gewählt"
    d.findChildren(QCheckBox)[0].click()
    assert test.isEnabled() and test.toolTip() == ""
    # Fehlgeschlagene Testnachricht: Ergebniszeile nennt Name und Grund, nie Erfolg
    test.click()
    s.beende_test(ZustellStatus.FEHLER)
    w.aktualisiere()
    ergebnis = d.findChild(QLabel, "ben_ergebnis")
    assert ergebnis is not None and "nicht übergeben: x" in ergebnis.text()
    assert "an Outlook übergeben" not in ergebnis.text()


def test_ui_6_wirft_die_sitzung_wird_der_grund_gezeigt(baue: Any) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    d = oeffne(w)
    s.aendere(gewaehlt=())  # Wahl wurde anderswo geleert, Dialog noch nicht nachgeführt
    knopf(d, "btn_ben_test").setEnabled(True)
    knopf(d, "btn_ben_test").click()
    ergebnis = d.findChild(QLabel, "ben_ergebnis")
    assert ergebnis is not None and "kein Empfänger" in ergebnis.text()
    assert knopf(d, "btn_ben_test").text() == "Testnachricht senden"


def test_ui_7_liste_hoechstens_20_neueste_oben_ohne_verbotene_woerter(baue: Any) -> None:
    status = (
        ZustellStatus.UEBERGEBEN,
        ZustellStatus.FEHLER,
        ZustellStatus.ZEITLIMIT,
        ZustellStatus.VERWORFEN,
    )
    z = tuple(zust(i, status[i % 4], minute=i % 60, detail="Grund") for i in range(1, 31))
    w, _ = baue(BenAttrappe(ben(zustellungen=z)))
    d = oeffne(w)
    assert d.tabelle.rowCount() == 20
    erste = [zelle(d, 0, c) for c in range(5)]
    assert erste[0].startswith("14:30:05") and erste[3] == "Messung fertig"
    assert zelle(d, 19, 0).startswith("14:11:05")
    ergebnisse = {zelle(d, r, 4) for r in range(20)}
    assert ergebnisse == {
        "an Outlook übergeben",
        "nicht übergeben: Grund",
        "nicht übergeben: Zeitlimit",
        "verworfen",
    }
    gesamt = " ".join(alle_texte(w)).lower()
    for wort in VERBOTEN:
        assert wort not in gesamt, wort


def test_ui_8_speichern_nur_bei_abweichung_erfolg_und_wieder_inaktiv(baue: Any) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    d = oeffne(w)
    speichern = knopf(d, "btn_ben_speichern")
    assert not speichern.isEnabled()  # Wahl = Standard
    d.findChildren(QCheckBox)[2].click()
    assert speichern.isEnabled()
    speichern.click()
    assert letzter(s) == ("speichern",)
    meldung = d.findChild(QLabel, "ben_speichern_meldung")
    assert meldung is not None
    assert meldung.text() == f"{t.symbol('fertig')} Standard gespeichert: {', '.join(NAMEN)}."
    assert not speichern.isEnabled()
    assert w.hinweisband.property("fall") != "11b"


def test_ui_8_speicherfehler_warnhinweis_ohne_adresse_band_und_sitzungswahl_bleibt(
    baue: Any,
) -> None:
    s = BenAttrappe(ben())
    s.speicher_fehler = f"Standard nicht gespeichert: Datei nicht schreibbar ({ADRESSEN[0]})"
    w, _ = baue(s)
    d = oeffne(w)
    d.findChildren(QCheckBox)[2].click()
    knopf(d, "btn_ben_speichern").click()
    meldung = d.findChild(QLabel, "ben_speichern_meldung")
    assert meldung is not None
    assert meldung.text().startswith(f"{t.symbol('warnung')} Standard nicht gespeichert: ")
    assert meldung.text().endswith("Die Wahl gilt weiter für diese Sitzung.")
    assert s.ben.gewaehlt == NAMEN  # Sitzungswahl unverändert
    assert w.hinweisband.property("fall") == "11b"
    assert w.hinweisband.property("stil") == "warn"
    gesamt = " ".join(alle_texte(w)) + " ".join(alle_texte(d))
    assert not any(a in gesamt for a in ADRESSEN) and "@" not in gesamt
    assert knopf(d, "btn_ben_speichern").isEnabled()  # erneut möglich
    # „Verstanden“ blendet das Band aus
    w.hinweisband.knopf("verstanden").click()
    assert w.hinweisband.property("fall") != "11b"


def test_ui_13_ohne_gueltiges_adressbuch_ist_die_liste_deaktiviert(baue: Any) -> None:
    s = BenAttrappe(
        ben(
            aktiv=False,
            adressbuch_fehler=f"Adressbuch nicht lesbar: benachrichtigung.json ({ADRESSEN[0]})",
            namen=(),
            gewaehlt=(),
            standard=(),
            kanaele=(),
        )
    )
    w, _ = baue(s)
    d = oeffne(w)
    status = d.findChild(QLabel, "ben_status")
    assert status is not None and status.isVisible()
    assert status.text() == (
        f"{t.symbol('warnung')} Kein gültiges Adressbuch. Lege benachrichtigung.json lokal auf "
        "dem Messrechner an (siehe Skript-Dokumentation)."
    )
    assert d.findChildren(QCheckBox) == []
    for objekt in ("btn_ben_standard", "btn_ben_keine", "btn_ben_speichern", "btn_ben_test"):
        assert not knopf(d, objekt).isEnabled(), objekt
    assert not any("@" in x for x in alle_texte(d) + alle_texte(w))
    assert w.btn_benachrichtigung.text() == f"{t.symbol('brief')} nicht eingerichtet"


def test_ui_19_ausgeschaltet_chip_aus_dialog_text_und_wahl_test_deaktiviert(baue: Any) -> None:
    s = BenAttrappe(ben(aktiv=False, kanaele=(), gewaehlt=(), standard=()))
    w, _ = baue(s)
    assert w.btn_benachrichtigung.text() == f"{t.symbol('brief')} aus"
    d = oeffne(w)
    status = d.findChild(QLabel, "ben_status")
    assert status is not None and "Benachrichtigung ist ausgeschaltet" in status.text()
    assert all(not k.isEnabled() for k in d.findChildren(QCheckBox))
    for objekt in ("btn_ben_standard", "btn_ben_keine", "btn_ben_speichern", "btn_ben_test"):
        assert not knopf(d, objekt).isEnabled(), objekt


def test_laden_zeigt_punkte_und_deaktiviert_alles(baue: Any, qtbot: QtBot) -> None:
    s = BenAttrappe(ben())
    d = BenachrichtigungDialog(s, None)
    qtbot.addWidget(d)
    status = d.findChild(QLabel, "ben_status")
    assert status is not None and status.text() == "…"
    for objekt in ("btn_ben_standard", "btn_ben_keine", "btn_ben_speichern", "btn_ben_test"):
        assert not knopf(d, objekt).isEnabled(), objekt
    d.zeige(ben())
    assert knopf(d, "btn_ben_standard").isEnabled() and status.text() == ""


def test_kanalzeilen_zeigen_symbol_wort_und_letzte_uebergabe(baue: Any) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    d = oeffne(w)
    zeile = d.findChild(QLabel, "ben_kanal_outlook")
    assert zeile is not None
    assert zeile.text().startswith(f"{t.symbol('fertig')} Outlook: bereit")
    s.aendere(kanaele=(KanalBild("outlook", False, zust(2, ZustellStatus.FEHLER, detail="RPC")),))
    w.aktualisiere()
    assert zeile.text().startswith(f"{t.symbol('warnung')} Outlook: letzte Übergabe fehlgeschlagen")
    s.aendere(kanaele=(KanalBild("outlook", True, None),))
    w.aktualisiere()
    assert zeile.text().startswith(f"{t.symbol('sanduhr')} Outlook: hängt")


def test_ui_16_tab_reihenfolge_esc_schliesst_fokus_kehrt_zum_chip_zurueck(
    baue: Any, qtbot: QtBot
) -> None:
    w, _ = baue(BenAttrappe(ben()))
    w.btn_benachrichtigung.setFocus()
    d = oeffne(w)
    d.activateWindow()
    soll = [
        "chk_empfaenger_0",
        "chk_empfaenger_1",
        "chk_empfaenger_2",
        "btn_ben_standard",
        "btn_ben_keine",
        "btn_ben_speichern",
        "btn_ben_test",
        "tabelle_zustellungen",
        "btn_ben_schliessen",
    ]
    kette: list[str] = []
    start = d.findChild(QCheckBox, "chk_empfaenger_0")
    assert start is not None
    widget: QWidget | None = start
    for _ in range(80):
        if widget is None:
            break
        if widget.objectName() in soll and widget.objectName() not in kette:
            kette.append(widget.objectName())
        widget = widget.nextInFocusChain()
        if widget is start:
            break
    assert kette == soll
    # Esc schließt, Fokus kehrt zum Chip zurück
    QTest.keyClick(d, Qt.Key.Key_Escape)
    QApplication.processEvents()
    assert not d.isVisible()
    qtbot.waitUntil(w.btn_benachrichtigung.hasFocus, timeout=2000)
    # zweites Öffnen: derselbe Dialog, Fokus wieder zum Chip nach „Schließen“
    d2 = oeffne(w)
    assert d2 is d
    knopf(d, "btn_ben_schliessen").click()
    assert not d.isVisible()
    qtbot.waitUntil(w.btn_benachrichtigung.hasFocus, timeout=2000)


def test_ui_17_dialog_bei_mindestgroesse_und_125_prozent_nichts_abgeschnitten(
    baue: Any,
) -> None:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    alt = app.font()
    gross = app.font()
    gross.setPointSizeF(alt.pointSizeF() * 1.25)
    app.setFont(gross)
    try:
        z = tuple(zust(i, ZustellStatus.FEHLER, detail="langer Grund " * 4) for i in range(1, 25))
        s = BenAttrappe(ben(zustellungen=z))
        w, _ = baue(s)
        d = oeffne(w)
        d.resize(560, 440)
        QApplication.processEvents()
        assert d.width() >= 560 and d.height() >= 440
        leiste = d.bereich.horizontalScrollBar()
        assert leiste.maximum() == 0  # Text bricht um, nichts läuft nach rechts heraus
        senkrecht = d.bereich.verticalScrollBar()
        assert senkrecht.maximum() > 0  # überlanger Inhalt ist erreichbar
        senkrecht.setValue(senkrecht.maximum())
        QApplication.processEvents()
        schliessen = knopf(d, "btn_ben_schliessen")
        assert schliessen.isVisible() and d.rect().contains(schliessen.geometry())
        for label in d.findChildren(QLabel):
            if label.wordWrap() and label.isVisible() and label.text():
                assert label.heightForWidth(label.width()) <= label.height() + 2, label.text()
        # Hauptfenster bleibt bedienbar (Statuszeile, Fenster-Minimum)
        w.resize(1100, 680)
        QApplication.processEvents()
        assert w.btn_benachrichtigung.isEnabled() and w.btn_geraet.isVisible()
    finally:
        app.setFont(alt)


# --- UI-11 Startdialog ------------------------------------------------------------------------


def test_ui_11_startdialog_zeigt_die_zeile_aendern_oeffnet_dialog_start_bleibt_frei(
    baue: Any, qtbot: QtBot
) -> None:
    m1 = eintrag(name="A")
    s = BenAttrappe(
        ben(),
        anfang=bild(
            betriebsart=Betriebsart.MESSEN, eintraege=[m1], start_vorschau=vorschau_zu([m1])
        ),
    )
    w, dialoge = baue(s)
    gesehen: dict[str, Any] = {}

    def aktion(d: QDialog) -> None:
        assert isinstance(d, DurchgangStartenDialog)
        zeile = d.findChild(QLabel, "start_benachrichtigung")
        assert zeile is not None
        gesehen["zeile1"] = zeile.text()
        d.show()
        d.btn_benachrichtigung.click()
        QApplication.processEvents()
        ben_dialog = d.findChild(BenachrichtigungDialog)
        assert ben_dialog is not None and ben_dialog.isVisible() and not ben_dialog.isModal()
        assert ben_dialog.parent() is d  # bleibt neben dem modalen Startdialog bedienbar
        ben_dialog.findChildren(QCheckBox)[2].click()
        gesehen["zeile2"] = zeile.text()
        knopf(ben_dialog, "btn_ben_keine").click()
        gesehen["zeile3"] = zeile.text()
        ben_dialog.reject()
        gesehen["fokus"] = d.focusWidget() is d.btn_benachrichtigung
        # Start bleibt unabhängig bedienbar
        d.eingabe.setText("MESSEN")
        gesehen["start"] = d.btn_starten.isEnabled()
        d.btn_starten.click()

    dialoge.aktionen.append(aktion)
    QTest.mouseClick(w.btn_start, Qt.MouseButton.LeftButton)
    assert gesehen["zeile1"] == "Benachrichtigung: A. Beispiel, B. Beispiel (Outlook)"
    assert gesehen["zeile2"] == "Benachrichtigung: A. Beispiel, B. Beispiel, C. Beispiel (Outlook)"
    assert gesehen["zeile3"] == "Benachrichtigung: keine Empfänger gewählt"
    assert gesehen["start"] is True and gesehen["fokus"] is True
    assert s.befehle[-1][0] == "starte"


@pytest.mark.parametrize(
    ("felder", "text"),
    [
        ({"gewaehlt": ()}, "Benachrichtigung: keine Empfänger gewählt"),
        ({"aktiv": False, "kanaele": (), "gewaehlt": ()}, "Benachrichtigung: aus"),
    ],
)
def test_ui_11_startzeile_blockiert_den_start_nie(
    baue: Any, felder: dict[str, Any], text: str
) -> None:
    m1 = eintrag(name="A")
    s = BenAttrappe(
        ben(**felder),
        anfang=bild(
            betriebsart=Betriebsart.MESSEN, eintraege=[m1], start_vorschau=vorschau_zu([m1])
        ),
    )
    w, dialoge = baue(s)
    gesehen: dict[str, Any] = {}

    def aktion(d: QDialog) -> None:
        assert isinstance(d, DurchgangStartenDialog)
        gesehen["zeile"] = d.lbl_benachrichtigung.text()
        d.eingabe.setText("MESSEN")
        d.btn_starten.click()

    dialoge.aktionen.append(aktion)
    w._start()
    assert gesehen["zeile"] == text
    assert s.befehle[-1][0] == "starte"


# --- UI-12 Hinweisband ------------------------------------------------------------------------


def test_ui_12_zustellfehler_im_band_warn_ohne_alarm_details_verstanden(
    baue: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    alarme: list[object] = []
    monkeypatch.setattr(QApplication, "alert", lambda *a, **k: alarme.append(a))
    s = BenAttrappe(ben())
    w, _ = baue(s)
    assert w.hinweisband.property("fall") != "11"
    s.aendere(zustellungen=(zust(1, ZustellStatus.FEHLER, detail="COM", minute=10),))
    w.aktualisiere()
    band = w.hinweisband
    assert band.property("fall") == "11" and band.property("stil") == "warn"
    assert band.text.text() == (
        f"{t.symbol('warnung')} Benachrichtigung an Outlook nicht übergeben "
        "(A. Beispiel, 14:10). Die Messung läuft weiter."
    )
    assert band.knopf("details") is not None and band.knopf("verstanden") is not None
    assert alarme == []
    # mehrere zusammengefasst
    s.aendere(
        zustellungen=(
            zust(1, ZustellStatus.FEHLER, detail="COM"),
            zust(2, ZustellStatus.ZEITLIMIT, empfaenger="B. Beispiel"),
        )
    )
    w.aktualisiere()
    assert "2 Benachrichtigungen nicht übergeben" in band.text.text()
    # Details öffnet den Dialog
    band.knopf("details").click()
    dialog = w.findChild(BenachrichtigungDialog)
    assert dialog is not None and dialog.isVisible()
    # Verstanden: Hinweis weg, neue Fehler erscheinen wieder
    band.knopf("verstanden").click()
    assert band.property("fall") != "11"
    s.aendere(
        zustellungen=(
            *s.ben.zustellungen,
            zust(3, ZustellStatus.VERWORFEN, empfaenger="A. Beispiel", minute=12),
        )
    )
    w.aktualisiere()
    assert band.property("fall") == "11" and "(A. Beispiel, 14:12)" in band.text.text()


def test_ui_12_messfehler_haben_vorrang_und_die_messung_wird_nicht_angehalten(
    baue: Any,
) -> None:
    fehler = (zust(1, ZustellStatus.FEHLER),)
    for zustand, fall in (
        (Z.WARTET_AUF_ENTSCHEIDUNG, "4"),
        (Z.WARTET_AUF_BESTAETIGUNG, "5"),
        (Z.GERAET_UNKLAR, "1"),
    ):
        s = BenAttrappe(ben(zustellungen=fehler), anfang=bild(durchgang=zustand))
        w, _ = baue(s)
        assert w.hinweisband.property("fall") == fall, zustand
    s = BenAttrappe(ben(zustellungen=fehler), anfang=bild(durchgang=Z.LAEUFT))
    w, _ = baue(s)
    assert w.hinweisband.property("fall") == "11"
    assert s.befehle == []  # das Band sendet nie einen Ablaufbefehl
    w.hinweisband.knopf("verstanden").click()
    assert s.befehle == [] and s.aufrufe == []


def test_ui_12_testnachrichten_erzeugen_kein_zustellband(baue: Any) -> None:
    z = (zust(1, ZustellStatus.FEHLER, anlass=Anlass.TEST),)
    w, _ = baue(BenAttrappe(ben(zustellungen=z)))
    assert w.hinweisband.property("fall") != "11"


# --- UI-14 Schließen --------------------------------------------------------------------------


def test_ui_14_schliessen_ruft_flush_genau_einmal_und_meldet_offene(
    baue: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = BenAttrappe(ben())
    s.schliess_rueckgabe = 3
    gesehen: dict[str, Any] = {}
    w, _ = baue(s)
    meldungen: list[tuple[Any, ...]] = []
    monkeypatch.setattr(w, "_meldung", lambda *a: meldungen.append(a))
    s.beim_schliessen = lambda: gesehen.setdefault("chip", w.btn_benachrichtigung.text())
    w.close()
    assert [a for a in s.aufrufe if a[0] == "schliesse"] == [("schliesse", None)]
    assert gesehen["chip"] == "Benachrichtigungen werden übergeben …"
    assert len(meldungen) == 1 and meldungen[0][2] == "3 Benachrichtigungen nicht übergeben"
    # erneutes closeEvent: kein zweiter Flush, keine zweite Meldung
    w.closeEvent(QCloseEvent())
    w.close()
    assert [a for a in s.aufrufe if a[0] == "schliesse"] == [("schliesse", None)]
    assert len(meldungen) == 1


def test_ui_14_ohne_offene_nachrichten_keine_meldung_ein_einzelner_hat_singular(
    baue: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    meldungen: list[tuple[Any, ...]] = []
    monkeypatch.setattr(w, "_meldung", lambda *a: meldungen.append(a))
    w.close()
    assert meldungen == [] and sum(1 for a in s.aufrufe if a[0] == "schliesse") == 1
    s2 = BenAttrappe(ben())
    s2.schliess_rueckgabe = 1
    w2, _ = baue(s2)
    monkeypatch.setattr(w2, "_meldung", lambda *a: meldungen.append(a))
    w2.close()
    assert meldungen[0][2] == "1 Benachrichtigung nicht übergeben"


def test_ui_14_flush_nur_wenn_das_schliessen_feststeht(baue: Any) -> None:
    s = BenAttrappe(ben(), anfang=bild(durchgang=Z.LAEUFT))
    w, _ = baue(s)
    w.close()  # Durchgang läuft: Schließen wird verweigert
    assert w.isVisible()
    assert [a for a in s.aufrufe if a[0] == "schliesse"] == []


# --- UI-9, UI-10 Datei mit echter Sitzung ----------------------------------------------------

BUCH = {
    "art": "ldv-benachrichtigung",
    "schema_version": 1,
    "adressbuch": {
        "Daniel": {"outlook": ADRESSEN[0]},
        "Florian": {"outlook": ADRESSEN[1]},
        "Anna": {"outlook": ADRESSEN[2]},
    },
    "standard": ["Daniel", "Florian"],
}


def _echt(tmp_path: Path, modus: AttrappenModus = AttrappenModus.OK) -> Any:
    datei = tmp_path / "benachrichtigung.json"
    datei.write_text(json.dumps(BUCH, indent=2), encoding="utf-8")
    kanal = MailAttrappe("outlook", modus=modus)
    b = Benachrichtiger([kanal], lade_adressbuch(datei), frist_s=5)
    s, _f, _u = echte_sitzung(tmp_path, benachrichtiger=b)
    return s, b, datei


def test_ui_9_ui_10_datei_bleibt_ohne_klick_byte_gleich_und_danach_nur_standard_anders(
    baue: Any, tmp_path: Path
) -> None:
    s, b, datei = _echt(tmp_path)
    vorher = datei.read_bytes()
    w, _ = baue(s)
    d = oeffne(w)
    d.findChildren(QCheckBox)[2].click()
    knopf(d, "btn_ben_keine").click()
    knopf(d, "btn_ben_standard").click()
    d.findChildren(QCheckBox)[0].click()
    knopf(d, "btn_ben_test").click()
    assert b.warte_leer(5)
    w.aktualisiere()
    assert datei.read_bytes() == vorher  # UI-9
    # Diese Wahl weicht ab: speichern
    assert knopf(d, "btn_ben_speichern").isEnabled()
    knopf(d, "btn_ben_speichern").click()
    nachher = json.loads(datei.read_text(encoding="utf-8"))
    ohne = {k: v for k, v in nachher.items() if k != "standard"}
    assert ohne == {k: v for k, v in BUCH.items() if k != "standard"}
    assert nachher["standard"] == ["Florian"]  # Daniel abgewählt, Florian übrig
    assert not knopf(d, "btn_ben_speichern").isEnabled()
    meldung = d.findChild(QLabel, "ben_speichern_meldung")
    assert meldung is not None and meldung.text().endswith("Standard gespeichert: Florian.")
    b.schliesse(0.2)


def test_ui_10_geaenderte_datei_wird_nicht_geschrieben_warnhinweis_und_band(
    baue: Any, tmp_path: Path
) -> None:
    s, b, datei = _echt(tmp_path)
    w, _ = baue(s)
    d = oeffne(w)
    d.findChildren(QCheckBox)[2].click()
    fremd = datei.read_bytes() + b"\n"
    datei.write_bytes(fremd)
    knopf(d, "btn_ben_speichern").click()
    assert datei.read_bytes() == fremd
    meldung = d.findChild(QLabel, "ben_speichern_meldung")
    assert meldung is not None and "geändert" in meldung.text()
    assert "Die Wahl gilt weiter für diese Sitzung." in meldung.text()
    assert w.hinweisband.property("fall") == "11b"
    assert s.empfaenger_namen == ("Daniel", "Florian", "Anna")
    gesamt = " ".join(alle_texte(w) + alle_texte(d))
    assert not any(a in gesamt for a in ADRESSEN)
    b.schliesse(0.2)


def test_ui_4_ui_7_echte_sitzung_testnachricht_ohne_adresse_ueberall(
    baue: Any, tmp_path: Path
) -> None:
    s, b, _datei = _echt(tmp_path)
    w, _ = baue(s)
    d = oeffne(w)
    knopf(d, "btn_ben_test").click()
    assert b.warte_leer(5)
    w.aktualisiere()
    assert d.tabelle.rowCount() == 2
    assert {zelle(d, r, 2) for r in range(2)} == {"Daniel", "Florian"}
    assert {zelle(d, r, 3) for r in range(2)} == {"Test"}
    texte = " ".join(alle_texte(w) + alle_texte(d))
    assert not any(a in texte for a in ADRESSEN) and "@" not in texte
    assert re.search(r"an Outlook übergeben", texte)
    b.schliesse(0.2)


def test_ui_12_echter_zustellfehler_erscheint_im_band_und_blockiert_nichts(
    baue: Any, tmp_path: Path
) -> None:
    s, b, _datei = _echt(tmp_path, AttrappenModus.FEHLER)
    w, _ = baue(s)
    b.melde(Anlass.MESSUNG_FERTIG, "M1", "Nacht")
    assert b.warte_leer(5)
    w.aktualisiere()
    assert w.hinweisband.property("fall") == "11"
    assert "2 Benachrichtigungen nicht übergeben" in w.hinweisband.text.text()
    assert w.btn_benachrichtigung.text().startswith(f"{t.symbol('brief')} Outlook")
    assert t.symbol("warnung") in w.btn_benachrichtigung.text()
    b.schliesse(0.2)


# --- UI-15, UI-18 Quelltextregeln ---------------------------------------------------------------


def test_ui_15_gui_importiert_nichts_aus_benachrichtigung() -> None:
    muster = re.compile(r"^\s*(from|import)\s+ldv_automation\.benachrichtigung\b", re.MULTILINE)
    treffer = [p.name for p in GUI_QUELLEN.glob("*.py") if muster.search(p.read_text("utf-8"))]
    assert treffer == []


def test_ui_18_neue_module_nutzen_nur_tokens_keine_eigenen_farben_oder_schriften() -> None:
    for name in ("benachrichtigung_dialog.py",):
        quelle = (GUI_QUELLEN / name).read_text("utf-8")
        assert re.search(r"#[0-9A-Fa-f]{6}\b", quelle) is None, name
        assert "QFont(" not in quelle and "setFamily" not in quelle, name
        assert "setStyleSheet" not in quelle, name
    anzeige = (GUI_QUELLEN / "anzeige.py").read_text("utf-8")
    abschnitt = anzeige[anzeige.index("# --- Benachrichtigung (A6-2") :]
    assert re.search(r"#[0-9A-Fa-f]{6}\b", abschnitt) is None


def test_ui_18_status_nie_nur_durch_farbe(baue: Any) -> None:
    s = BenAttrappe(ben())
    w, _ = baue(s)
    zustaende: tuple[dict[str, Any], ...] = (
        {},
        {"kanaele": (KanalBild("outlook", True, None),)},
        {"gewaehlt": ()},
        {"aktiv": False, "kanaele": ()},
    )
    texte = set()
    for felder in zustaende:
        s.ben = ben(**felder)
        w.aktualisiere()
        texte.add(w.btn_benachrichtigung.text())
        assert w.btn_benachrichtigung.text().startswith(t.symbol("brief"))
        assert len(w.btn_benachrichtigung.text()) > 2  # Symbol und Wort
    assert len(texte) == len(zustaende)  # jeder Zustand unterscheidet sich im Text


def test_dialog_idempotent_gleiches_bild_veraendert_nichts(baue: Any) -> None:
    s = BenAttrappe(ben(zustellungen=(zust(1),)))
    w, _ = baue(s)
    d = oeffne(w)
    zeile_vorher = d.tabelle.item(0, 0)
    d.zeige(s.ben)
    assert d.tabelle.item(0, 0) is zeile_vorher


def test_ui_12_band_7_und_6b_bleiben_mit_zustellfehler_sichtbar(baue: Any) -> None:
    fehler = (zust(1, ZustellStatus.FEHLER),)
    s = BenAttrappe(
        ben(zustellungen=fehler),
        anfang=bild(durchgang=Z.BEENDET, durchgangsordner="/tmp/x", zuruecksetzen_moeglich=True),
    )
    w, _ = baue(s)
    assert w.hinweisband.property("fall") == "7"
    for schluessel in ("zuruecksetzen", "ordner", "schliessen"):
        assert w.hinweisband.knopf(schluessel) is not None
    s.setze(durchgang=Z.PAUSIERT)
    w.aktualisiere()
    assert w.hinweisband.property("fall") == "6b"
    assert w.hinweisband.knopf("fortsetzen") is not None
    # Ruhe ohne eigenen Hinweis: danach Fall 11
    s.setze(durchgang=Z.BEREIT, betriebsart=Betriebsart.NUR_LESEN, zuruecksetzen_moeglich=False)
    w.aktualisiere()
    assert w.hinweisband.property("fall") == "11"
