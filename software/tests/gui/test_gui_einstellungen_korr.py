"""KORR-GUI #1 und #2: PSV-Stand an Verbindung gebunden, Zurücklesen hebt die Dialogsperre auf."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from gui_einstellungen_hilfen import EinstellungenAttrappe, Lesung, ergebnis, feld
from gui_hilfen import bild
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from ldv_automation.gui import stil
from ldv_automation.gui.anzeige import Hinweis
from ldv_automation.gui.einstellungen_modell import REITER_NAMEN
from ldv_automation.gui.einstellungen_reiter import EinstellungenSeite
from ldv_automation.sitzung import Betriebsart, SpeichernAmGeraetGescheitert

pytestmark = pytest.mark.gui

BW = "fft.bandbreite_hz"


@pytest.fixture
def seite(qtbot: QtBot) -> Callable[..., tuple[EinstellungenSeite, EinstellungenAttrappe]]:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]

    def bau() -> tuple[EinstellungenSeite, EinstellungenAttrappe]:
        s = EinstellungenAttrappe(bild())
        w = EinstellungenSeite(s)
        qtbot.addWidget(w)
        w.resize(1100, 600)
        w.show()
        w._lesen()
        w.aktualisiere()
        return w, s

    return bau


def _zeile(w: EinstellungenSeite, schluessel: str) -> Any:
    w.liste.setCurrentRow(REITER_NAMEN.index("Frequenz"))
    return w.flaechen[w.stapel.currentIndex()].zeilen[schluessel]


def _aendere(w: EinstellungenSeite, wert_index: int) -> None:
    combo = _zeile(w, BW).eingabe
    combo.setCurrentIndex(wert_index)
    combo.activated.emit(wert_index)


# --- #1: gelesener Stand gehört zur Verbindung -----------------------------------------------


def test_stand_nach_trennen_und_neuverbinden_ungelesen(seite: Any) -> None:
    w, s = seite()
    assert _zeile(w, BW).ist.text() == "5000"
    verbindung = s.bild.verbindung
    s.setze(verbindung=None)
    w.aktualisiere(s.bild)
    s.setze(verbindung=verbindung)
    w.aktualisiere(s.bild)
    assert _zeile(w, BW).ist.text() == "Noch nicht gelesen"
    assert w.lbl_stand.text() == "Stand: noch nicht gelesen"
    assert not w.modell.gelesen


def test_stand_nach_betriebsartwechsel_ungelesen(seite: Any) -> None:
    w, s = seite()
    s.setze(betriebsart=Betriebsart.MESSEN)
    w.aktualisiere(s.bild)
    assert _zeile(w, BW).ist.text() == "Noch nicht gelesen"
    assert w.lbl_stand.text() == "Stand: noch nicht gelesen"


def test_aenderung_ueberlebt_neuverbinden_und_uebernehmen_schreibt(seite: Any) -> None:
    w, s = seite()
    _aendere(w, 1)  # 2500
    assert w.modell.aenderungen() == {BW: 2500.0}
    verbindung = s.bild.verbindung
    s.setze(verbindung=None)
    w.aktualisiere(s.bild)
    s.setze(verbindung=verbindung)
    w.aktualisiere(s.bild)
    # Basis des alten Geräts gilt nicht mehr: die Eingabe bleibt eine echte Änderung ...
    assert w.modell.aenderungen() == {BW: 2500.0}
    assert w.btn_uebernehmen.isEnabled()
    w.btn_uebernehmen.click()
    # ... und „Übernehmen“ schreibt sie, statt still nichts zu tun.
    assert s.geschrieben == [{BW: 2500.0}]


def test_nach_neuverbinden_und_erneutem_lesen_gilt_der_neue_stand(seite: Any) -> None:
    w, s = seite()
    verbindung = s.bild.verbindung
    s.setze(verbindung=None)
    w.aktualisiere(s.bild)
    s.setze(verbindung=verbindung)
    w.aktualisiere(s.bild)
    s.werte[BW] = 2500.0  # das neue Gerät steht anders
    w._lesen()
    w.aktualisiere()
    assert _zeile(w, BW).ist.text() == "2500" and w.lbl_stand.text() == "Stand: alle Soll = Ist"


def test_hängende_anfragen_verfallen_beim_verbindungswechsel(seite: Any) -> None:
    w, s = seite()
    w._lesen_nr, w._busy = 99, "Lese …"
    s.setze(verbindung=None)
    w.aktualisiere(s.bild)
    assert w._lesen_nr is None and not w._busy


# --- #2: erfolgreiches Zurücklesen hebt die Dialogsperre auf ----------------------------------


def test_zuruecklesen_hebt_dialogsperre_auf(seite: Any) -> None:
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    assert "PSV-Einstellungsdialog ist offen" in w.hinweisband.hinweis.text
    assert w.btn_lesen.isEnabled() and not w.btn_uebernehmen.isEnabled()
    # Nutzer schließt den Dialog in PSV; die Sitzung hält „offen“, bis jemand schreibt oder lädt.
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None
    assert (
        w.hinweisband.hinweis is None or "PSV-Einstellungsdialog" not in w.hinweisband.hinweis.text
    )
    _aendere(w, 1)
    assert w.btn_uebernehmen.isEnabled()


def test_fehlgeschlagenes_zuruecklesen_laesst_dialogsperre(seite: Any) -> None:
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    s.antwort_lesung = Lesung(0, ok=False, meldung="Einstellungen gesperrt", werte={})
    w._lesen()
    w.aktualisiere()
    assert w._sperre is not None and w._sperre.art == "psv_dialog"


def test_fehlgeschlagene_lesung_nach_aufhebung_setzt_die_sperre_wieder(seite: Any) -> None:
    """KORR-GUI-2 Befund 7: erst gelungenes Lesen (Sperre fällt), dann scheitert das Lesen."""
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None  # vorher aufgehoben
    s.antwort_lesung = Lesung(0, ok=False, meldung="Einstellungen gesperrt", werte={})
    w._lesen()
    w.aktualisiere()
    assert w._sperre is not None and w._sperre.art == "psv_dialog"


def test_teilfehler_lesung_mit_gesperrtem_feld_laesst_die_dialogsperre(seite: Any) -> None:
    """KORR-GUI-2 Befund 2: ``ok`` mit gesperrtem Einzelfeld ist kein erfolgreiches Zurücklesen."""
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    grund = "Die Einstellungen der Datenerfassung sind gesperrt und können nicht verändert werden."
    s.antwort_lesung = Lesung(0, ok=True, nicht_lesbar={BW: grund}, gesperrt=True)
    w._lesen()
    w.aktualisiere()
    assert w._sperre is not None and w._sperre.art == "psv_dialog"
    # ein späteres vollständig gelungenes Lesen hebt sie dann auf
    s.antwort_lesung = None
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None


def test_sperre_kehrt_zurueck_wenn_schreiben_wieder_scheitert(seite: Any) -> None:
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None
    _aendere(w, 1)
    w.btn_uebernehmen.click()
    assert w._busy and w._sperre is not None and w._sperre.art == "beschaeftigt"
    s.ergebnis = ergebnis(
        s.nr,
        [feld(BW, 2500.0, None, "fehler", text="Einstellungen gesperrt")],
        "abgelehnt",
        gesperrt=True,
    )
    w.aktualisiere()  # die Sitzung hält weiter „offen“: Schreiben ist gescheitert
    assert w._sperre is not None and w._sperre.art == "psv_dialog"


def test_speichern_setzt_die_aufhebung_zurueck(seite: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None
    monkeypatch.setattr(w, "_pfad_speichern", lambda: "/tmp/x.set")
    w._speichern()
    assert w._sperre is not None and w._sperre.art == "psv_dialog"


@pytest.mark.parametrize("am_geraet", [False, True], ids=["abgelehnt", "am_geraet"])
def test_abgelehntes_speichern_laesst_die_aufhebung_bestehen(
    seite: Any, monkeypatch: pytest.MonkeyPatch, am_geraet: bool
) -> None:
    """Datei existiert: PSV wurde nie gefragt, „PSV-Dialog offen“ darf nicht wieder erscheinen."""
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    w._lesen()
    w.aktualisiere()
    assert w._sperre is None
    art = SpeichernAmGeraetGescheitert if am_geraet else ValueError

    def scheitert(pfad: object, *, ueberschreiben: bool = False) -> None:
        raise art("Speichern: Datei existiert bereits (nie überschreiben)")

    monkeypatch.setattr(s, "speichere_set_datei", scheitert)
    monkeypatch.setattr(w, "_pfad_speichern", lambda: "/tmp/x.set")
    w._speichern()
    w.aktualisiere()
    assert w._meldung is not None and "existiert bereits" in w._meldung.text
    if am_geraet:
        assert w._sperre is not None and w._sperre.art == "psv_dialog"
    else:
        assert w._sperre is None


def test_abgelehntes_uebernehmen_ohne_geraetekontakt_laesst_die_aufhebung_bestehen(
    seite: Any,
) -> None:
    w, s = seite()
    s.dialog_offen = True
    w.aktualisiere(s.bild)
    w._lesen()
    w.aktualisiere()
    _aendere(w, 1)
    w.btn_uebernehmen.click()
    s.ergebnis = ergebnis(s.nr, [feld(BW, 2500.0, None, "abgelehnt")], "abgelehnt")
    w.aktualisiere()
    assert w._sperre is None


# --- Fokuskette (A9) ----------------------------------------------------------------------------


def _kette(w: EinstellungenSeite) -> list[Any]:
    """Mit Tab erreichbare Bedienelemente ab der Reiterliste, in der Reihenfolge der Kette."""
    ergebnis_: list[Any] = []
    element: Any = w.liste
    while True:
        if element.isVisibleTo(w) and element.focusPolicy() & Qt.FocusPolicy.TabFocus:
            ergebnis_.append(element)
        element = element.nextInFocusChain()
        if element is w.liste:
            return ergebnis_


def test_fokuskette_reiterliste_felder_anregungsleiste_ohne_qt_warnung(
    seite: Any, qtlog: Any
) -> None:
    w, _ = seite()
    for i in range(len(REITER_NAMEN)):  # Allgemein, …
        w.liste.setCurrentRow(i)
        kette = _kette(w)
        inhalt = w.flaechen[i].widget()
        lage = [
            "feld" if inhalt.isAncestorOf(e) else "leiste" if w.leiste.isAncestorOf(e) else "sonst"
            for e in kette
        ]
        felder = [k for k, art in enumerate(lage) if art == "feld"]
        leiste = [k for k, art in enumerate(lage) if art == "leiste"]
        assert kette[0] is w.liste
        assert felder == list(range(1, len(felder) + 1)), REITER_NAMEN[i]  # direkt nach der Liste
        assert leiste and leiste[0] == len(felder) + 1, REITER_NAMEN[i]  # dann die Anregungsleiste
        # die ganze Leiste am Stück: Messpunkt → Generator → Amplitudengrenze → Start → Stopp
        namen = ("cb_punkt", "btn_generator", "ed_grenze", "btn_start", "btn_stopp")
        soll = [getattr(w.leiste, n) for n in namen]
        assert [e for e in kette if e in soll] == soll, REITER_NAMEN[i]
        assert kette[leiste[0] : leiste[0] + len(soll)] == soll, REITER_NAMEN[i]
        if REITER_NAMEN[i] == "Frequenz":
            assert felder
    assert w.leiste.ed_grenze in _kette(w)
    assert not [r.message for r in qtlog.records if "setTabOrder" in r.message]


def test_alarm_im_reiter_einstellungen_loest_ein_signal_aus(
    seite: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KORR-GUI #12: Ein Alarm der Anregungsleiste ruft ``QApplication.alert`` (einmal je Fall)."""
    w, _s = seite()
    signale: list[object] = []
    monkeypatch.setattr(QApplication, "alert", lambda *a, **k: signale.append(a))
    alarm = Hinweis("A1", "Generator nicht bestätigt aus", "fehler", alarm=True)
    monkeypatch.setattr(w.leiste, "hinweis", lambda: alarm)
    w.aktualisiere()
    w.aktualisiere()
    assert len(signale) == 1  # nur beim Wechsel des Falls, nicht in jedem Takt
    monkeypatch.setattr(w.leiste, "hinweis", lambda: None)
    w.aktualisiere()
    assert len(signale) == 1
