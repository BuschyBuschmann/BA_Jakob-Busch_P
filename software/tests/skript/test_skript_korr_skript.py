"""Korrekturpaket KORR-SKRIPT (Gesamtreview 2026-12-24) gegen den Simulator.

Nichts davon ist am Gerät bestätigt; der Simulator steht für die echte PSV.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from skript_hilfen import Fabrik, messdaten, set_datei, sperrdatei
from test_skript_messanregung import (
    ANREGUNG,
    FREI,
    SAUBER,
    _generator_aus,
    _huelle,
    _scans,
    _sim,
)

from ldv_automation import skript as skript_modul
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangZustand
from ldv_automation.geraet.schnittstelle import ZeitlimitFehler
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    GeneratorBleibtAn,
    Haenger,
    Simulator,
    SimulatorKonfiguration,
)
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import GeraetUnklar, SkriptSitzung, an
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre


def _start_mit_anregung(s: SkriptSitzung, tmp_path: Path, *namen: str) -> None:
    for name in namen or ("M1",):
        s.messung(name, set_datei(tmp_path), parameter=dict(ANREGUNG), zeitlimit_s=600.0)


def _im_scan_einmal(
    monkeypatch: pytest.MonkeyPatch, sim: Simulator, methode: str, vorher: Callable[[], None]
) -> None:
    """Führt ``vorher`` beim ersten Aufruf von ``methode`` mit begonnenem Scan aus."""
    original = getattr(sim, methode)
    offen = [True]

    def ersatz(*args: Any) -> Any:
        if offen[0] and sim._scan is not None:
            offen[0] = False
            vorher()
        return original(*args)

    monkeypatch.setattr(sim, methode, ersatz)


def _ereignisse(ausnahme: GeraetUnklar) -> str:
    ordner = ausnahme.bericht.ordner
    assert ordner is not None
    return (ordner / "durchgang.ereignisse.jsonl").read_text("utf-8")


# --- M1: zu langsam, aber zurückgekehrt ------------------------------------------------------


@pytest.mark.parametrize("methode", ["zustand", "hole_meldungen", "fortschritt"])
def test_m1_langsamer_aufruf_mit_anregung_stoppt_und_schaltet_ab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, methode: str
) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        _im_scan_einmal(monkeypatch, sim, methode, lambda: huelle._uhr.sleep(61.0))
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=FREI, streng=False)
        assert sim.aufgerufene_methoden().count("stoppe") == 1
        assert _generator_aus(sim) and sim.anregung_phase is None
        anzahl = len(sim.aufrufe)
        assert sitzung.steuerung.momentaufnahme().geraet_verloren
    assert len(sim.aufrufe) == anzahl  # nach dem einen Versuch kein Zugriff mehr
    text = _ereignisse(info.value)
    assert "messanregung_alarm" in text and "Gerät unklar" in text


def test_m1_echter_haenger_mit_anregung_bleibt_ohne_zugriff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))

    def haengt() -> None:
        raise ZeitlimitFehler("Aufruf kehrt nicht zurück", methode="fortschritt")

    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        _im_scan_einmal(monkeypatch, sim, "fortschritt", haengt)
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=FREI, streng=False)
    methoden = sim.aufgerufene_methoden()
    assert "stoppe" not in methoden and "schalte_signalausgabe" not in methoden
    assert "messanregung_alarm" in _ereignisse(info.value)


def test_m1_strg_c_im_abschaltversuch_bleibt_geraet_unklar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))

    def strg_c() -> None:
        raise KeyboardInterrupt

    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        _im_scan_einmal(monkeypatch, sim, "fortschritt", lambda: huelle._uhr.sleep(61.0))
        _im_scan_einmal(monkeypatch, sim, "stoppe", strg_c)
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        stand = sitzung.steuerung.momentaufnahme()
        assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR and stand.geraet_verloren
        assert _generator_aus(sim)


# --- M2: Zeitlimit im Nachlauf ---------------------------------------------------------------


@pytest.mark.parametrize("wiederholt", [False, True])
def test_m2_zeitlimit_im_nachlauf_startet_keinen_weiteren_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wiederholt: bool
) -> None:
    """Zeitlimit im Nachlauf (m6): „aus“ wird im zweiten Versuch gelesen, Gerät ist verloren."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _start_mit_anregung(s, tmp_path, "M1", "M2")
        sim = _sim(fabrik)

        def langsam() -> None:
            if wiederholt:
                raise ZeitlimitFehler("hängt", methode="lies_generator")
            huelle._uhr.sleep(61.0)

        _im_scan_einmal(monkeypatch, sim, "lies_generator", langsam)
        with pytest.raises(GeraetUnklar):
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.momentaufnahme().geraet_verloren
    assert _scans(fabrik) == 1
    assert _generator_aus(sim)


# --- m6: Sicherungen, deren Wegfall bisher kein Test bemerkte ---------------------------------


def _bis_in_den_scan(s: SkriptSitzung, fabrik: Fabrik, tmp_path: Path) -> Simulator:
    _start_mit_anregung(s, tmp_path)
    s.sitzung.aktiviere_skriptbetrieb()
    s.starte_messung(freigabe=FREI)
    for _ in range(50):
        s.sitzung.steuerung.schritt()
        if "starte_scan" in _sim(fabrik).aufgerufene_methoden():
            break
    sim = _sim(fabrik)
    sim.zustand()
    assert sim._modell.werte["generator.signalausgabe_ein"] is True
    return sim


def test_m6_ende_des_geraete_threads_schaltet_den_generator_ab(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    with huelle as s:
        sim = _bis_in_den_scan(s, fabrik, tmp_path)
        steuerung = s.sitzung.steuerung
        steuerung._thread_ende.set()
        steuerung._thread_schleife()  # Schleife endet sofort: nur der Austritt läuft
        assert "stoppe" in sim.aufgerufene_methoden()
        assert _generator_aus(sim) and sim.anregung_phase is None


@pytest.mark.parametrize("befehl", ["trennen", "tauschen"])
def test_m6_offene_anregung_wird_vor_trennen_und_tausch_beendet(
    tmp_path: Path, befehl: str
) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    with huelle as s:
        sim = _bis_in_den_scan(s, fabrik, tmp_path)
        steuerung = s.sitzung.steuerung
        # Absicherung für einen Weg, den es regulär nicht gibt: BEENDET mit offener Anregung
        steuerung._zustand = DurchgangZustand.BEENDET
        if befehl == "trennen":
            steuerung.trenne()
        else:
            steuerung.tausche_geraet(lambda: Simulator(huelle._uhr.monotonic), "simulator")
        steuerung.schritt()
        methoden = sim.aufgerufene_methoden()
        assert _generator_aus(sim)
        assert methoden.index("stoppe") < methoden.index("trenne")


# --- M4: Ende des ``with`` bei offener Anregung -------------------------------------------------


def _echtzeit(tmp_path: Path, stop_frist_s: float, **sim: object) -> tuple[SkriptSitzung, Fabrik]:
    """Hülle mit eigenen Threads und Echtzeit in ``MESSEN`` (Gerät: Simulator)."""
    fabrik = Fabrik(None, konfiguration=SimulatorKonfiguration(generatoren_an=False), **sim)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.MESSEN,
        messen_start=True,
        build_info=SAUBER,
        messdaten_wurzel=messdaten(tmp_path),
        konfiguration=AblaufKonfiguration(poll_s=0.02, stop_frist_s=stop_frist_s),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
    )
    return an(sitzung, besitzt_threads=True, simulator=False), fabrik


def _warte_auf_ausgabe(fabrik: Fabrik) -> Simulator:
    ende = time.monotonic() + 5.0
    while not _scans(fabrik) or _generator_aus(_sim(fabrik)):
        assert time.monotonic() < ende, "Scan mit Anregung nicht gestartet"
        time.sleep(0.005)
    return _sim(fabrik)


def test_m4_with_endet_nicht_vor_dem_nachlauf_wenn_stop_nicht_wirkt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(skript_modul, "AUFRAEUMEN_TIMEOUT_S", 0.2)
    monkeypatch.setattr(Sitzung.beende_threads, "__defaults__", (0.2,))
    # Stop-Phase und Nachlauf brauchen zusammen 2 s: länger als beide festen Fristen
    huelle, fabrik = _echtzeit(tmp_path, 1.0, drehbuch=(Haenger(vorgang=0, stop_wirkt=False),))
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        s.starte_messung(freigabe=FREI)
        sim = _warte_auf_ausgabe(fabrik)
    assert _generator_aus(sim)
    assert "schalte_signalausgabe" in sim.aufgerufene_methoden()
    assert not huelle.sitzung.steuerung.thread_laeuft
    fehler = capsys.readouterr().err
    assert "Gerätezustand unklar" in fehler and "möglicherweise noch aus" not in fehler


@pytest.mark.parametrize("fall", ["bleibt_an", "haengt"])
def test_m4_warnung_nennt_den_generator_wenn_aus_nicht_bestaetigt_ist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], fall: str
) -> None:
    monkeypatch.setattr(skript_modul, "AUFRAEUMEN_TIMEOUT_S", 0.2)
    drehbuch: tuple[DrehbuchEreignis, ...] = (Haenger(vorgang=0),)
    if fall == "bleibt_an":
        drehbuch += (GeneratorBleibtAn(vorgang=0),)
    huelle, fabrik = _echtzeit(tmp_path, 0.2, drehbuch=drehbuch)
    monkeypatch.setattr(huelle.sitzung.steuerung, "abbruch_frist_s", lambda: 0.4)
    monkeypatch.setattr(skript_modul, "THREAD_ENDE_TIMEOUT_S", 0.2)
    frei = threading.Event()
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        s.starte_messung(freigabe=FREI)
        sim = _warte_auf_ausgabe(fabrik)
        if fall == "haengt":  # der Geräteaufruf kehrt bis zum Ende des Skripts nicht zurück
            monkeypatch.setattr(sim, "fortschritt", lambda: frei.wait(30.0) and None)
            time.sleep(0.1)
    fehler = capsys.readouterr().err
    frei.set()
    assert "Generator gibt möglicherweise noch aus" in fehler and "PSV am Gerät prüfen" in fehler


# --- m2: Rücklesen zuletzt, nach dem Sichern der Einstellungen ------------------------------------


@pytest.mark.parametrize(
    ("parameter", "schluessel", "wert"),
    [
        ({}, "generator.aktiv", True),
        (ANREGUNG, "generator.amplitude_v", 4.5),
        (ANREGUNG, "generator.offset_v", 1.0),
    ],
)
def test_kl_m2_aenderung_beim_sichern_verhindert_den_scan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    parameter: dict[str, float],
    schluessel: str,
    wert: bool | float,
) -> None:
    """Ändert sich der Generator während ``Settings.Save``, startet kein Scan."""
    huelle, sitzung, fabrik = _huelle(tmp_path)
    steuerung = sitzung.steuerung
    monkeypatch.setattr(steuerung, "_konf", replace(steuerung._konf, einstellungen_sichern=True))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path), parameter=dict(parameter), zeitlimit_s=60.0)
        sim = _sim(fabrik)
        original = sim.speichere_einstellungen

        def sichern(pfad: str) -> None:
            original(pfad)
            sim._modell.werte[schluessel] = wert

        monkeypatch.setattr(sim, "speichere_einstellungen", sichern)
        bericht = s.messen(freigabe=FREI, streng=False)
    assert "speichere_einstellungen" in sim.aufgerufene_methoden()
    assert not bericht.vollstaendig and _scans(fabrik) == 0
    assert _generator_aus(sim)
