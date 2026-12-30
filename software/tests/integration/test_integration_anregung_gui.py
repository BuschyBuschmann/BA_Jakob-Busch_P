"""A3: Anregungsleiste und Einstellungsseite mit echter ``Sitzung`` (Qt offscreen, Marker ``gui``).

Die Oberfläche spricht über die Sitzungsfassade mit dem Simulator; ohne Threads treibt der Test
die Sitzung mit ``verarbeite()`` (Testuhr). Ein Test mit Geräte-Thread prüft das Schließen des
Fensters bei laufender Probe. Aussagen über das Verhalten am Gerät sind damit nicht möglich.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from integration_hilfen import (
    BASIS_KONFIGURATION,
    GIT_DIRTY,
    GIT_UNBEKANNT,
    Aufbau,
    baue,
    mit_punkten,
    set_datei,
)
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication
from pytestqt.qtbot import QtBot

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.domaene import Messung, Pausenpunkt
from ldv_automation.geraet.simulator import GeneratorBleibtAn, LangsamerAufruf
from ldv_automation.gui import einstellungen_auswerten, stil
from ldv_automation.gui.anregungsleiste import bedingungen
from ldv_automation.gui.hauptfenster import REITER_EINSTELLUNGEN, Hauptfenster
from ldv_automation.protokoll.messprotokoll import lese_messprotokoll
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

pytestmark = pytest.mark.gui

NACH_LADEN = mit_punkten(BASIS_KONFIGURATION, punkte=4, amplitude_v=0.5)


class _Uhr:
    """Steuerbare Uhr für den Takt der Aussteuerungsanzeige (Standard: ``time.monotonic``)."""

    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture(autouse=True)
def _ini_temporaer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        einstellungen_auswerten, "standard_pfad", lambda: str(tmp_path / "auswerten_test.ini")
    )


class Szene:
    """Hauptfenster mit echter Sitzung; ``tick`` treibt Sitzung und Oberfläche."""

    def __init__(self, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, a: Aufbau) -> None:
        stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
        self.a = a
        self.qtbot = qtbot
        self.fenster = Hauptfenster(a.sitzung, takt_ms=None)
        self.dialoge: list[str] = []
        self.antwort = "btn_dialog_ja"
        monkeypatch.setattr(self.fenster, "_fuehre_aus", self._fuehre_aus)
        qtbot.addWidget(self.fenster)
        self.fenster.resize(1366, 768)
        self.fenster.show()
        qtbot.waitExposed(self.fenster)
        self.fenster.reiter.setCurrentIndex(REITER_EINSTELLUNGEN)
        self.uhr = _Uhr()
        assert self.fenster.einstellungen_seite is not None
        self.seite = self.fenster.einstellungen_seite
        self.seite.leiste._uhr = self.uhr
        self.seite.leiste.ed_grenze.setText("2")  # Pflichteingabe (S-40)
        self.tick()

    def _fuehre_aus(self, dialog: Any) -> int:
        self.dialoge.append(dialog.text())
        knopf = dialog.findChild(QAbstractButton, self.antwort)
        if knopf is not None:
            knopf.click()
        return 0

    def tick(self, vorstellen_s: float = 0.0) -> None:
        """Sitzung (Testuhr) und Oberfläche einen Schritt weiterbringen."""
        if self.a.uhr is not None:
            if vorstellen_s:
                self.a.uhr.vorstellen(vorstellen_s)
            self.a.sitzung.verarbeite()
        self.uhr.t += max(vorstellen_s, 0.6)
        self.fenster.aktualisiere()
        QApplication.processEvents()

    def bis(self, bedingung: Callable[[], bool], frist_s: float = 10.0) -> None:
        def pruefe() -> bool:
            self.tick()
            return bedingung()

        self.qtbot.waitUntil(pruefe, timeout=int(frist_s * 1000))

    def klick(self, knopf: QAbstractButton) -> None:
        assert knopf.isEnabled(), knopf.toolTip()
        QTest.mouseClick(knopf, Qt.MouseButton.LeftButton)
        self.tick()

    @property
    def bild(self) -> Any:
        return self.a.sitzung.zustandsbild()


@pytest.fixture
def szene(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[..., Szene]]:
    erzeugt: list[Szene] = []

    def bau(
        tmp_path: Path, *, vor_fenster: Callable[[Aufbau], None] | None = None, **kw: Any
    ) -> Szene:
        a = baue(tmp_path, **kw)
        if vor_fenster is not None:
            vor_fenster(a)
        s = Szene(qtbot, monkeypatch, a)
        erzeugt.append(s)
        return s

    yield bau
    for s in erzeugt:
        s.fenster._timer.stop()
        if s.a.uhr is None:
            s.a.sitzung.beende_threads()


def _bedingungen(s: Szene) -> dict[str, bool]:
    return {b.schluessel: b.erfuellt for b in bedingungen(s.bild.probe_moeglich)}


def _lade_set(s: Szene, tmp_path: Path) -> None:
    seite = s.seite
    seite.pfad.setText(str(set_datei(tmp_path)))
    s.tick()
    s.klick(seite.btn_laden)
    s.bis(lambda: not seite._busy)
    assert seite.modell.gelesen and s.bild.geraete_stand is not None


def _waehle_punkt(s: Szene, nummer: int) -> None:
    cb = s.seite.leiste.cb_punkt
    cb.setCurrentIndex(cb.findData(nummer))
    s.tick()
    assert s.bild.probe_messpunkt == nummer


def _uebernehme(s: Szene, **eingaben: object) -> None:
    for schluessel, wert in eingaben.items():
        s.seite.modell.setze_eingabe(schluessel.replace("__", "."), wert)
    s.tick()
    s.klick(s.seite.btn_uebernehmen)
    s.bis(lambda: not s.seite._busy)
    ergebnis = s.a.sitzung.einstellungs_ergebnis()
    assert ergebnis is not None and ergebnis.status == "gesetzt"


# --- Ende zu Ende über die Oberfläche ----------------------------------------------------------


def test_oberflaeche_ende_zu_ende_set_einstellungen_punkt_probe_stopp_protokoll(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(tmp_path, nach_laden=NACH_LADEN)
    leiste = s.seite.leiste
    assert s.bild.geraete_stand is not None and s.bild.geraete_stand.messpunkte == 9
    assert leiste.cb_punkt.count() == 10 and not leiste.btn_start.isEnabled()

    _lade_set(s, tmp_path)  # M6: .set laden und zurücklesen
    assert leiste.cb_punkt.count() == 5  # „kein Punkt“ und vier Punkte der .set (A3-Befund F1)
    assert leiste.lbl_amplitude.text() == "Amplitude: 0,5 V"
    assert _bedingungen(s)["einstellungen"] and not _bedingungen(s)["messpunkt"]
    assert not leiste.btn_start.isEnabled() and "kein Messpunkt" in leiste.btn_start.toolTip()

    _uebernehme(s, kanal__2__aktiv=False)  # M4/M6: Einstellung setzen
    _waehle_punkt(s, 3)
    assert leiste.btn_start.isEnabled() and s.bild.probe_moeglich.moeglich

    s.klick(leiste.btn_start)
    s.bis(lambda: s.bild.probe.phase == "ausgabe")
    assert leiste.lbl_zustand.text() == "Anregung läuft"
    assert s.fenster.lbl_anregung.isVisible() and s.fenster.lbl_anregung.text() == "Anregung läuft"
    assert not s.seite.btn_uebernehmen.isEnabled() and not leiste.cb_punkt.isEnabled()
    assert "Anregung läuft" in s.seite.lbl_grund.text()
    assert not leiste.btn_start.isEnabled() and leiste.btn_stopp.isEnabled()
    assert s.a.fabrik.sim.lies_generator().signalausgabe_ein is True
    assert s.bild.probe.auftrag is not None and s.bild.probe.auftrag.amplitude_v == 0.5

    s.tick(vorstellen_s=1.0)  # Takt: Aussteuerung wird gelesen und angezeigt
    assert [b.text for b in leiste.balken.values()] == ["35,0 %", "20,0 %", "20,0 %"]

    s.klick(leiste.btn_stopp)
    s.bis(lambda: s.bild.probe.phase == "beendet")
    assert "Generator aus (zurückgelesen)" in leiste.lbl_zustand.text()
    assert s.a.fabrik.generator_aus() and not s.bild.probe_aktiv
    assert leiste.cb_punkt.isEnabled() and leiste.btn_start.isEnabled()

    # Die Probe steht im Protokoll der nächsten Messung (Schema 4), die Einstellung auch
    sitzung = s.a.sitzung
    sitzung.einfuegen(0, Messung(name="M1", einstellungsdatei=None))
    sitzung.starte("D1")
    s.bis(lambda: s.bild.durchgang.value == "beendet")
    (pfad,) = sorted(s.a.wurzel.rglob("*.protokoll.json"))
    protokoll = lese_messprotokoll(pfad)
    (probe,) = protokoll["anregung"]["proben"]  # type: ignore[index]
    assert probe["messpunkt"] == 3 and probe["auftrag"]["amplitude_v"] == 0.5
    assert probe["phase"] == "beendet" and probe["stopp"]["generator_aus_gelesen"] is True
    zeilen = protokoll["einstellungen"]["angewendet"]["felder"]  # type: ignore[index]
    assert any(z["schluessel"] == "kanal.2.aktiv" and z["status"] == "gesetzt" for z in zeilen)


def test_amplitude_kommt_aus_dem_geraetestand_weil_die_gesamtlesung_keinen_generator_liefert(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    """Annahme M10/M4: ``generator.*`` fehlt in der Lesung, die Leiste liest den Gerätestand."""
    konf = mit_punkten(BASIS_KONFIGURATION, punkte=9, amplitude_v=0.7)
    s = szene(tmp_path, konfiguration=konf)
    seite = s.seite
    s.klick(seite.btn_lesen)
    s.bis(lambda: not seite._busy)
    lesung = s.a.sitzung.einstellungs_lesung()
    assert lesung is not None and lesung.ok
    assert not any(k.startswith("generator.") for k in (*lesung.werte, *lesung.nicht_lesbar))
    assert not seite.modell.felder["generator.amplitude_v"].ist_bekannt
    stand = s.bild.geraete_stand
    assert stand is not None and stand.generator.amplitude_v == 0.7
    assert seite.leiste.lbl_amplitude.text() == "Amplitude: 0,7 V"
    _uebernehme(s, kanal__2__aktiv=False)
    _waehle_punkt(s, 1)
    s.klick(seite.leiste.btn_start)
    s.bis(lambda: s.bild.probe.phase == "ausgabe")
    assert s.bild.probe.auftrag is not None and s.bild.probe.auftrag.amplitude_v == 0.7
    assert s.bild.probe.ergebnis is not None and s.bild.probe.ergebnis.amplitude_v == 0.7
    s.klick(seite.leiste.btn_stopp)
    s.bis(lambda: s.bild.probe.phase == "beendet")


def test_ohne_gerätewert_bleibt_der_start_gesperrt_mit_grund(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(tmp_path)  # Simulator meldet 0 V: „Amplitude nicht gesetzt“
    leiste = s.seite.leiste
    s.klick(s.seite.btn_lesen)
    s.bis(lambda: not s.seite._busy)
    _uebernehme(s, kanal__2__aktiv=False)
    _waehle_punkt(s, 1)
    assert s.bild.probe_moeglich.moeglich  # die Fachfunktion kennt die Amplitude der Leiste nicht
    assert not leiste.btn_start.isEnabled()
    assert "Amplitude nicht gesetzt" in leiste.btn_start.toolTip()
    assert s.a.fabrik.anregungsaufrufe() == []


def test_amplitude_ueber_der_grenze_wird_abgelehnt_und_nichts_wird_ausgegeben(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(tmp_path, nach_laden=mit_punkten(BASIS_KONFIGURATION, 4, 5.0))
    leiste = s.seite.leiste
    _lade_set(s, tmp_path)
    _waehle_punkt(s, 1)
    s.klick(leiste.btn_start)
    s.bis(lambda: s.bild.probe.phase == "gesperrt")
    assert "Start abgelehnt" in leiste.lbl_zustand.text()
    assert "Amplitude" in (s.bild.probe.meldung or "")
    assert s.a.fabrik.anregungsaufrufe() == [] and not s.bild.probe_aktiv
    assert leiste.btn_start.isEnabled()  # ein abgelehnter Start sperrt nichts dauerhaft


# --- Gründe und Texte: Funktion, Leiste, Skript -------------------------------------------------


@pytest.mark.parametrize(
    ("punkt", "schluessel"),
    [
        (True, "einstellungen"),
        (False, "messpunkt"),
    ],
)
def test_jeder_grund_der_funktion_hat_eine_zeile_der_leiste_ohne_rest(
    tmp_path: Path, szene: Callable[..., Szene], punkt: bool, schluessel: str
) -> None:
    s = szene(tmp_path, nach_laden=NACH_LADEN)
    if punkt:
        _waehle_punkt(s, 1)
    else:
        _lade_set(s, tmp_path)
    gruende = s.a.sitzung.probe_moeglich().gruende
    assert len(gruende) == 1
    liste = bedingungen(s.bild.probe_moeglich)
    offen = [b for b in liste if not b.erfuellt]
    assert [b.schluessel for b in offen] == [schluessel]  # kein Grund fällt in „weitere“
    assert not s.seite.leiste.btn_start.isEnabled()
    # davor kein anderer Grund; ohne geladene Einstellungen ergänzt die Leiste die Amplitude
    assert s.seite.leiste.btn_start.toolTip().startswith(offen[0].grund)


def test_alle_bedingungen_der_funktion_sind_in_der_leiste_abgebildet(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    fremd: list[Betriebssperre] = []

    def fremd_haelt(a: Aufbau) -> None:  # ein Skript hält das Gerät, bevor die Oberfläche verbindet
        fremd.append(Betriebssperre(a.sperrdatei, ART_SKRIPT, "fremd.py"))
        fremd[0].halte()

    s = szene(tmp_path, grenze=None, build=GIT_DIRTY, verbinden=False, vor_fenster=fremd_haelt)
    try:
        assert not s.bild.verbunden
        gruende = s.a.sitzung.probe_moeglich().gruende
        assert len(gruende) == 4  # Einstellungen, Punkt, Verbindung, Sperre
        liste = bedingungen(s.bild.probe_moeglich)
        assert all(b.schluessel != "weitere" for b in liste)
        assert len([b for b in liste if not b.erfuellt]) == len(gruende)
        assert not s.seite.leiste.btn_start.isEnabled()
    finally:
        fremd[0].gib_frei()


def test_start_gesperrt_text_der_leiste_entspricht_status_und_skript(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    """Ohne Amplitudengrenze nennen Zustandsbild und Leiste denselben Grund."""
    s = szene(tmp_path, grenze=None, nach_laden=NACH_LADEN)
    _lade_set(s, tmp_path)
    _waehle_punkt(s, 2)
    # an der Leiste vorbei: Die Steuerung sperrt selbst
    nr = s.a.sitzung.probe_start(AnregungsAuftrag(amplitude_v=0.5), amplitude_max_v=None)
    s.bis(lambda: s.bild.probe_befehle_fertig >= nr)
    grund = s.bild.probe.meldung or ""
    assert s.bild.probe.phase == "gesperrt" and "Amplitudengrenze der Probe fehlt" in grund
    assert f"Start abgelehnt: {grund}" in s.seite.leiste.lbl_zustand.text()
    assert s.a.fabrik.anregungsaufrufe() == []


# --- Fenster schließen, Fehler, Alarm, Durchgang ------------------------------------------------


def _starte_probe(s: Szene, tmp_path: Path, punkt: int = 2) -> None:
    _lade_set(s, tmp_path)
    _uebernehme(s, kanal__2__aktiv=False)
    _waehle_punkt(s, punkt)
    s.klick(s.seite.leiste.btn_start)
    s.bis(lambda: s.bild.probe.phase == "ausgabe")


def test_schliessen_bei_laufender_probe_stoppt_zuerst_mit_geraete_thread(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(tmp_path, threads=True, nach_laden=NACH_LADEN)
    _starte_probe(s, tmp_path)
    s.antwort = "btn_dialog_nein"
    assert not s.fenster.close()  # Nein: das Fenster bleibt, die Anregung läuft weiter
    assert s.fenster.isVisible() and s.bild.probe_aktiv and not s.a.fabrik.generator_aus()
    s.antwort = "btn_dialog_ja"
    assert s.fenster.close()
    assert s.dialoge == ["Anregung läuft – stoppen und schließen?"] * 2
    assert s.a.fabrik.generator_aus() and not s.bild.probe_aktiv
    assert not s.fenster.isVisible()


def test_fenster_bleibt_offen_wenn_der_generator_nicht_als_aus_bestaetigt_wird(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(
        tmp_path, threads=True, nach_laden=NACH_LADEN, drehbuch=(GeneratorBleibtAn(vorgang=0),)
    )
    _starte_probe(s, tmp_path)
    leiste = s.seite.leiste
    s.klick(leiste.btn_stopp)
    s.bis(lambda: s.bild.probe.phase == "fehler")
    assert "Generator möglicherweise noch an" in leiste.lbl_zustand.text()
    hinweis = s.seite.hinweisband.hinweis
    assert hinweis is not None and hinweis.alarm
    assert not leiste.btn_start.isEnabled() and leiste.btn_stopp.isEnabled()
    assert not s.seite.btn_uebernehmen.isEnabled() and not leiste.cb_punkt.isEnabled()
    s.antwort = "btn_dialog_ja"
    assert not s.fenster.close()
    assert s.fenster.isVisible() and s.bild.probe_aktiv and s.a.sperre.haelt
    assert not s.a.fabrik.generator_aus()


def test_haengender_stopp_zeigt_alarm_und_haelt_alles_gesperrt(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    drehbuch = (LangsamerAufruf(vorgang=0, methode="stoppe_anregung", dauer_s=100.0),)
    s = szene(tmp_path, nach_laden=NACH_LADEN, drehbuch=drehbuch)
    _starte_probe(s, tmp_path)
    leiste = s.seite.leiste
    s.klick(leiste.btn_stopp)
    s.bis(lambda: s.bild.probe.phase == "unklar")
    assert s.bild.durchgang.value == "geraet_unklar"
    assert "Generator möglicherweise noch an" in leiste.lbl_zustand.text()
    hinweis = s.seite.hinweisband.hinweis
    assert hinweis is not None and hinweis.alarm
    assert not leiste.btn_start.isEnabled() and not s.seite.btn_uebernehmen.isEnabled()
    assert s.fenster.lbl_anregung.isVisible()
    assert s.a.sperre.haelt and s.a.sitzung.gib_sperre_frei() is False
    aufrufe = len(s.a.fabrik.sim.aufrufe)
    s.tick(vorstellen_s=5.0)
    assert len(s.a.fabrik.sim.aufrufe) == aufrufe  # das Gerät wird nicht mehr angesprochen
    # Aufräumen: ohne Geräte-Thread liefe das Warten auf einen Stopp beim Schließen ins Leere
    s.fenster._schliesse_stoppt = True


def test_durchgang_sperrt_die_leiste_und_loescht_punkt_und_einstellungen(
    tmp_path: Path, szene: Callable[..., Szene]
) -> None:
    s = szene(tmp_path, nach_laden=NACH_LADEN)
    leiste = s.seite.leiste
    _lade_set(s, tmp_path)
    _uebernehme(s, kanal__2__aktiv=False)
    _waehle_punkt(s, 1)
    assert leiste.btn_start.isEnabled()
    sitzung = s.a.sitzung
    sitzung.einfuegen(0, Pausenpunkt(text="Halt"))
    sitzung.einfuegen(1, Messung(name="M1", einstellungsdatei=None))
    sitzung.starte("D1")
    s.bis(lambda: s.bild.durchgang.value == "wartet_auf_bestaetigung")
    assert not leiste.btn_start.isEnabled() and "keine Ruhe" in leiste.btn_start.toolTip()
    assert not _bedingungen(s)["ruhe"]
    assert leiste.btn_stopp.isEnabled()  # Stopp ist immer bedienbar, hier ohne Wirkung am Gerät
    s.klick(leiste.btn_stopp)
    assert s.a.fabrik.anregungsaufrufe() == [] and s.bild.probe.phase == "aus"
    sitzung.bestaetige()
    s.bis(lambda: s.bild.durchgang.value == "beendet")
    # der Durchgang hat Einstellungen und Punkt verworfen: die Leiste verlangt beides neu
    bed = _bedingungen(s)
    assert not bed["einstellungen"] and not bed["messpunkt"] and bed["ruhe"]
    assert not leiste.btn_start.isEnabled()
    _uebernehme(s, kanal__2__aktiv=True)
    _waehle_punkt(s, 2)
    assert leiste.btn_start.isEnabled()


@pytest.mark.parametrize("build", [GIT_DIRTY, GIT_UNBEKANNT], ids=["dirty", "git_unbekannt"])
def test_git_stand_sperrt_die_leiste_nicht(
    tmp_path: Path, szene: Callable[..., Szene], build: Any
) -> None:
    """S-04 (SPERR-UMB-1): unbekannter oder geänderter Git-Stand blockiert die Probe nicht."""
    s = szene(tmp_path, build=build, nach_laden=NACH_LADEN)
    _lade_set(s, tmp_path)
    _waehle_punkt(s, 1)
    assert s.a.sitzung.probe_moeglich().moeglich
    assert all(b.erfuellt for b in bedingungen(s.bild.probe_moeglich))
