"""Oberfläche und Betriebssperre (SK-2, offscreen): Anzeige „Gesperrt“, gesperrte Bedienelemente,
Freigabe, wenn das Skript endet."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from gui_hilfen import Z, echte_sitzung, warte_bis
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from ldv_automation.gui import stil
from ldv_automation.gui.hauptfenster import REITER_AUSWERTEN, Hauptfenster
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre

pytestmark = pytest.mark.gui


@pytest.fixture
def baue(qtbot: QtBot) -> Iterator[Callable[..., Hauptfenster]]:
    stil.wende_an(QApplication.instance())  # type: ignore[arg-type]
    erzeugt: list[Hauptfenster] = []

    def bau(sitzung: Sitzung) -> Hauptfenster:
        w = Hauptfenster(sitzung, takt_ms=None)
        qtbot.addWidget(w)
        w.show()
        qtbot.waitExposed(w)
        erzeugt.append(w)
        return w

    yield bau
    for w in erzeugt:
        w._timer.stop()


def _sitzung(tmp_path: Path, art: str = ART_OBERFLAECHE) -> tuple[Sitzung, Betriebssperre]:
    bsperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", art)
    s, _, _ = echte_sitzung(tmp_path, verbinden=False, betriebssperre=bsperre)
    return s, bsperre


def _knoepfe_gesperrt(w: Hauptfenster) -> list[bool]:
    return [
        w.act_start.isEnabled(),
        w.act_pause.isEnabled(),
        w.act_abbrechen.isEnabled(),
        w.act_messung_neu.isEnabled(),
        w.act_pausenpunkt_neu.isEnabled(),
        w.act_laden.isEnabled(),
        w.btn_betriebsart.isEnabled(),
        w.btn_verbinden.isEnabled(),
        w.btn_einstellungen.isEnabled(),
    ]


def test_skript_laeuft_oberflaeche_ist_gesperrt_und_wird_frei(
    tmp_path: Path, baue: Callable[..., Hauptfenster]
) -> None:
    s, _ = _sitzung(tmp_path)
    skript = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_SKRIPT, "C:/m/messung.py")
    skript.halte()  # ein Skript arbeitet (anderer Prozess in Wirklichkeit)
    w = baue(s)
    s.pruefe_sperre()
    w.aktualisiere()
    h = w.hinweisband.hinweis
    assert h is not None and h.fall == "9"
    assert "Gesperrt: Skript läuft" in h.text and "C:/m/messung.py" in h.text
    assert f"PID {os.getpid()}" in h.text
    assert w.hinweisband.text.text() == h.text
    assert not any(_knoepfe_gesperrt(w))  # alles gesperrt
    assert w.act_speichern.isEnabled()  # nur die eigene Warteschlange in eine Datei
    assert "Gesperrt" in w.act_start.toolTip() and "Gesperrt" in w.btn_verbinden.toolTip()
    assert not w.bild.verbunden  # der Simulator wurde nicht automatisch verbunden
    assert w.reiter.isTabEnabled(REITER_AUSWERTEN)  # Auswerten braucht das Gerät nicht
    # Das Skript endet: Die Oberfläche gibt sich frei und verbindet den Simulator selbst.
    skript.gib_frei()
    s.pruefe_sperre()
    w.aktualisiere()
    s.verarbeite()
    w.aktualisiere()
    assert w.bild.verbunden and w.bild.sperre is not None and w.bild.sperre.zustand == "eigene"
    assert w.hinweisband.hinweis is None or w.hinweisband.hinweis.fall != "9"
    assert w.act_messung_neu.isEnabled() and w.act_laden.isEnabled()


def test_verwaiste_sperre_wird_mit_aufhebebefehl_angezeigt(
    tmp_path: Path, baue: Callable[..., Hauptfenster], monkeypatch: pytest.MonkeyPatch
) -> None:
    s, _ = _sitzung(tmp_path)
    abgestuerzt = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_SKRIPT, "x.py")
    abgestuerzt.halte()
    fd = abgestuerzt._fd
    assert fd is not None
    abgestuerzt._fd = None
    os.close(fd)  # Prozess ohne Freigabe beendet
    w = baue(s)
    s.pruefe_sperre()
    w.aktualisiere()
    h = w.hinweisband.hinweis
    assert h is not None and h.fall == "9"
    assert "verwaiste Sperre" in h.text and "sperre --aufheben" in h.text
    assert not any(_knoepfe_gesperrt(w))
    warnungen: list[str] = []
    monkeypatch.setattr(w, "_warnung", warnungen.append)  # kein modaler Dialog im Test
    w._verbinden_knopf()  # auch ein erzwungener Versuch scheitert mit Meldung statt zu verbinden
    assert len(warnungen) == 1 and "verwaiste Sperre" in warnungen[0]
    assert not s.zustandsbild().verbunden


def test_ohne_fremde_sperre_bleibt_die_oberflaeche_bedienbar(
    tmp_path: Path, baue: Callable[..., Hauptfenster]
) -> None:
    s, bsperre = _sitzung(tmp_path)
    w = baue(s)
    s.verarbeite()
    w.aktualisiere()
    assert w.bild.verbunden and bsperre.haelt  # Simulator verbunden: Sperre gehalten
    assert w.hinweisband.hinweis is None or w.hinweisband.hinweis.fall != "9"
    assert w.act_messung_neu.isEnabled()
    assert w.bild.durchgang is Z.BEREIT
    assert w.btn_verbinden.toolTip() != ""  # Simulator: Knopf aus mit eigenem Grund
    assert "Gesperrt" not in w.btn_verbinden.toolTip()


def test_automatisches_verbinden_wird_wiederholt_wenn_die_sperre_erst_spaeter_frei_ist(
    tmp_path: Path, baue: Callable[..., Hauptfenster]
) -> None:
    """Der erste Versuch scheitert an der Sperre (veralteter Prüfstand); der Simulator bleibt nicht
    dauerhaft unverbunden, sondern verbindet nach der Freigabe selbst."""
    s, _ = _sitzung(tmp_path)
    s.zustandsbild()  # Prüfstand "frei" wird gemerkt
    skript = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_SKRIPT, "C:/m/messung.py")
    skript.halte()
    w = baue(s)  # Konstruktor: automatisches Verbinden scheitert an der Sperre
    assert not w.bild.verbunden
    assert "Simulator nicht verbunden: Gesperrt: Skript läuft" in w.protokoll.toPlainText()
    w.aktualisiere()  # weitere Takte schreiben die gleiche Meldung nicht erneut
    assert w.protokoll.toPlainText().count("Simulator nicht verbunden") == 1
    skript.gib_frei()
    s.pruefe_sperre()
    w.aktualisiere()
    s.verarbeite()
    w.aktualisiere()
    assert w.bild.verbunden


def test_simulator_betrieb_ist_nie_gesperrt(
    tmp_path: Path, baue: Callable[..., Hauptfenster]
) -> None:
    """Hält ein Skript die PSV-Sperre, bleibt die Oberfläche im Simulator bedienbar."""
    bsperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    s, _, _ = echte_sitzung(
        tmp_path,
        verbinden=False,
        betriebssperre=bsperre,
        sperre_pflicht=lambda art: art is not Betriebsart.SIMULATOR,
    )
    Betriebssperre(bsperre.pfad, ART_SKRIPT, "C:/m/messung.py").halte()
    w = baue(s)
    s.pruefe_sperre()
    s.verarbeite()
    w.aktualisiere()
    assert w.bild.verbunden and not bsperre.haelt
    assert w.hinweisband.hinweis is None or w.hinweisband.hinweis.fall != "9"
    assert w.act_messung_neu.isEnabled() and w.act_laden.isEnabled()


def test_m2_schliesse_sitzung_gibt_die_sperre_erst_nach_trennen_und_threads_frei(
    tmp_path: Path,
) -> None:
    from ldv_automation.gui.start import schliesse_sitzung

    bsperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    s, _, _ = echte_sitzung(tmp_path, verbinden=False, betriebssperre=bsperre)
    s.starte_threads()
    s.verbinde()
    assert warte_bis(lambda: s.zustandsbild().verbunden)
    reihenfolge: list[str] = []
    echt_beende, echt_frei = s.beende_threads, s.gib_sperre_frei

    def beende(*a: object, **k: object) -> bool:
        reihenfolge.append(f"threads(verbunden={s.zustandsbild().verbunden})")
        return echt_beende(*a, **k)  # type: ignore[arg-type]

    def frei() -> bool:
        reihenfolge.append(f"frei(verbunden={s.zustandsbild().verbunden})")
        return echt_frei()

    s.beende_threads = beende  # type: ignore[method-assign]
    s.gib_sperre_frei = frei  # type: ignore[method-assign]
    meldungen: list[str] = []
    schliesse_sitzung(s, meldungen.append)
    assert reihenfolge == ["threads(verbunden=False)", "frei(verbunden=False)"]
    assert not bsperre.haelt and meldungen == []


def test_m2_schliesse_sitzung_warnt_wenn_die_sperre_gehalten_bleibt(tmp_path: Path) -> None:
    from ldv_automation.gui.start import schliesse_sitzung

    bsperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    s, _, _ = echte_sitzung(tmp_path, verbinden=False, betriebssperre=bsperre)
    s.starte_threads()
    s.gib_sperre_frei = lambda: False  # type: ignore[method-assign]  # Gerät unklar
    meldungen: list[str] = []
    schliesse_sitzung(s, meldungen.append)
    assert len(meldungen) == 1 and "verwaist" in meldungen[0]
    assert "sperre --aufheben" in meldungen[0]


def test_m2_schliesse_sitzung_behaelt_die_sperre_wenn_trennen_nicht_geht(tmp_path: Path) -> None:
    from ldv_automation.gui.start import schliesse_sitzung

    bsperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    s, _, _ = echte_sitzung(tmp_path, verbinden=True, betriebssperre=bsperre)

    def kaputt() -> None:
        raise ValueError("Trennen ist im Zustand läuft nicht möglich")

    s.trenne = kaputt  # type: ignore[method-assign]
    meldungen: list[str] = []
    schliesse_sitzung(s, meldungen.append)
    assert any("Trennen beim Beenden nicht möglich" in m for m in meldungen)
    assert any("bleibt gesetzt" in m for m in meldungen)
    assert bsperre.haelt
