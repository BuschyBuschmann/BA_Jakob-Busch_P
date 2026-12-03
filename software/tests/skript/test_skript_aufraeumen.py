"""Beenden der ``SkriptSitzung`` mit Sperrpflicht (TV-2): sauber nach Abbruch, fail-closed sonst.

Befund aus TV-1: Mit ``Politik(fehler=ABBRECHEN)`` sendete ``Durchgang.warte`` im Thread-Betrieb
die Fehlerentscheidung in jeder Warte-Runde erneut, solange die Steuerung die erste noch nicht
verarbeitet hatte. Die Duplikate trafen den schon beendeten Durchgang (``befehl_verworfen``:
"abbrechen ... Zustand beendet"); ``_aufraeumen`` rechnete diese alten Verwerfungen dem Trennen zu
und ließ die Betriebssperre gesetzt. Die Hilfe ``psv_sync`` steht für die Sperrpflicht der echten
PSV (Gerät ist ein Simulator).
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, an_sync, messdaten, psv_sync, set_datei, sperrdatei

from ldv_automation.ablauf import steuerung as steuerung_modul
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangErgebnis, DurchgangZustand
from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import Haenger, SimulatorKonfiguration, StartFehler
from ldv_automation.sitzung import Sitzung
from ldv_automation.skript import (
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    GeraetUnklar,
    PausenPolitik,
    Politik,
    SkriptFehler,
    SkriptSitzung,
    SkriptTimeout,
    an,
)
from ldv_automation.sperre import ART_SKRIPT, Betriebssperre

SCHNELL = SimulatorKonfiguration(punkte_anzahl=2, punktdauer_s=0.05)
LANGSAM = SimulatorKonfiguration(punkte_anzahl=2, punktdauer_s=0.6)
ABBRECHEN = Politik(fehler=FehlerPolitik.ABBRECHEN, pausenpunkt=PausenPolitik.BESTAETIGEN)


def _threads(
    tmp_path: Path, konfiguration: SimulatorKonfiguration = SCHNELL, **sim: object
) -> tuple[SkriptSitzung, Sitzung]:
    """Hülle mit eigenen Threads und Echtzeit (wie das Messrechner-Skript), Sperrpflicht."""
    fabrik = Fabrik(None, konfiguration=konfiguration, **sim)
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        konfiguration=AblaufKonfiguration(poll_s=0.02),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
    )
    return an(sitzung, besitzt_threads=True, simulator=True), sitzung


def _sperre_frei(sitzung: Sitzung) -> bool:
    bsperre = sitzung._bsperre
    return bsperre is not None and not bsperre.haelt


def _verworfen(sitzung: Sitzung) -> list[str]:
    return [e.text for e in sitzung.hole_ereignisse() if e.art == "befehl_verworfen"]


def _warte_auf(bedingung, frist_s: float = 5.0) -> None:  # type: ignore[no-untyped-def]
    ende = time.monotonic() + frist_s
    while not bedingung():
        assert time.monotonic() < ende, "Bedingung nicht rechtzeitig erfüllt"
        time.sleep(0.005)


# --- Durchgang durch die Politik ABBRECHEN beendet ----------------------------------------------


def test_politik_abbrechen_threads_beendet_sauber_und_sendet_nur_eine_entscheidung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, sitzung = _threads(tmp_path, drehbuch=(StartFehler(vorgang=1),))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        s.messung("M3", set_datei(tmp_path))
        bericht = s.starte_messung(politik=ABBRECHEN).warte(streng=False, timeout_s=20)
        assert bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
        protokoll = [(e.art, e.text) for e in huelle._ereignisse_log]
    assert capsys.readouterr().err == ""  # keine Warnung beim Beenden
    assert sum(1 for art, text in protokoll if text == "Fehlerentscheidung") == 1
    assert not any(
        art == "befehl_verworfen" for art, _ in protokoll
    )  # A1: kein überflüssiger Befehl
    bild = sitzung.zustandsbild()
    assert not bild.verbunden and _sperre_frei(sitzung)
    assert bild.sperre is not None and bild.sperre.zustand == "frei"


def test_langsame_steuerung_bekommt_die_politik_antwort_nur_einmal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verarbeitet die Steuerung langsam, darf die Politik nicht je Warte-Runde neu antworten."""
    huelle, sitzung = _threads(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    steuerung = sitzung.steuerung
    original = steuerung._verarbeite

    def langsam(befehl: object) -> None:
        time.sleep(0.15)  # viele Warte-Runden (TAKT_S) vergehen, bevor der Zustand wechselt
        original(befehl)  # type: ignore[arg-type]

    monkeypatch.setattr(steuerung, "_verarbeite", langsam)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.starte_messung(politik=ABBRECHEN).warte(streng=False, timeout_s=20)
        texte = [e.text for e in huelle._ereignisse_log]
    assert texte.count("Fehlerentscheidung") == 1
    assert not any("verworfen" in t for t in texte)
    assert capsys.readouterr().err == "" and _sperre_frei(sitzung)


def test_politik_abbrechen_synchron_beendet_sauber(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, sitzung, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.starte_messung(politik=ABBRECHEN).warte()
        assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert capsys.readouterr().err == ""
    assert not sitzung.zustandsbild().verbunden and _sperre_frei(sitzung)


def test_brich_ab_und_sofort_verlassen_beendet_sauber(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, sitzung = _threads(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()
        _warte_auf(lambda: d.zustand is DurchgangZustand.LAEUFT)
        d.brich_ab()  # Abbruch läuft noch (ABBRUCH_LAEUFT), wenn das ``with`` verlassen wird
    assert capsys.readouterr().err == ""
    assert sitzung.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert not sitzung.zustandsbild().verbunden and _sperre_frei(sitzung)


# --- Regulär beendeter und laufender Durchgang ----------------------------------------------------


def test_regulaer_beendeter_durchgang_beendet_sauber(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with psv_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        assert s.messen().vollstaendig
        sitzung = s.sitzung
    assert capsys.readouterr().err == ""
    assert not sitzung.zustandsbild().verbunden and _sperre_frei(sitzung)


def test_laufender_durchgang_beim_verlassen_wird_abgebrochen_ohne_warnung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, sitzung = _threads(tmp_path, LANGSAM)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.messung("M2", set_datei(tmp_path))
        d = s.starte_messung()
        _warte_auf(lambda: d.zustand is DurchgangZustand.LAEUFT)
    assert capsys.readouterr().err == ""
    assert sitzung.zustandsbild().ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert not sitzung.zustandsbild().verbunden and _sperre_frei(sitzung)


# --- Fail-closed bleibt ---------------------------------------------------------------------------


def test_geraet_unklar_haelt_die_sperre_mit_warnung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    huelle, sitzung, _ = an_sync(tmp_path, drehbuch=(Haenger(vorgang=0, stop_wirkt=False),))
    with pytest.raises(GeraetUnklar), huelle as s:
        s.messung("M1", set_datei(tmp_path), zeitlimit_s=1.0)
        s.starte_messung(politik=ABBRECHEN).warte()
    fehler_text = capsys.readouterr().err
    assert "Gerätezustand unklar" in fehler_text and "sperre --aufheben" in fehler_text
    bsperre = sitzung._bsperre
    assert bsperre is not None and bsperre.haelt
    assert bsperre._fd is not None
    os.close(bsperre._fd)  # Prozessende simuliert, damit der Test die Datei nicht festhält


def test_trennen_zaehlt_nur_eigene_verwerfungen_aber_scheitert_laut(tmp_path: Path) -> None:
    huelle, sitzung = _threads(tmp_path)
    with huelle:
        # im Zustand BEREIT verworfen: ein alter Befehl, nicht Schuld des Wartens
        sitzung.steuerung.quittiere()
        with pytest.raises(SkriptTimeout):
            huelle._warte_bis(lambda b: False, was="Trennen", timeout_s=0.3, verworfen=("trennen",))
        sitzung.steuerung.quittiere()
        with pytest.raises(SkriptFehler, match="verworfen") as fehler:
            huelle._warte_bis(lambda b: False, was="Trennen", timeout_s=2.0)
        assert not isinstance(fehler.value, SkriptTimeout)


def test_timeout_gilt_auch_waehrend_eine_politik_antwort_aussteht(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Die Antwort wird nur einmal gesendet; ``timeout_s`` und der Takt gelten währenddessen."""
    huelle, sitzung = _threads(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    original = sitzung.steuerung._verarbeite

    def langsam(befehl: object) -> None:
        if isinstance(befehl, steuerung_modul._Entscheidung):
            time.sleep(0.6)  # nur die Entscheidung dauert; Start und Verbinden bleiben schnell
        original(befehl)  # type: ignore[arg-type]

    monkeypatch.setattr(sitzung.steuerung, "_verarbeite", langsam)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        d = s.starte_messung(politik=ABBRECHEN)
        beginn = time.monotonic()
        with pytest.raises(SkriptTimeout, match="nicht beendet nach"):
            d.warte(timeout_s=0.2)
        assert time.monotonic() - beginn < 0.55  # vor dem Ende der langsamen Verarbeitung


def test_trennen_misslingt_sperre_bleibt_gesetzt_mit_warnung(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Gesamtpfad: ``trenne`` scheitert (GeraeteFehler); die Steuerung setzt die Verbindung
    trotzdem zurück, die Sperre darf aber nicht still freigegeben werden (ADR-033)."""
    import os

    huelle, sitzung, fabrik = an_sync(tmp_path)

    def kaputt() -> None:
        raise GeraeteFehler("Simulator: Trennen scheitert", methode="trenne")

    with huelle:
        monkey_geraet = fabrik.erzeugt[-1]
        monkey_geraet.trenne = kaputt  # type: ignore[method-assign]
    fehler_text = capsys.readouterr().err
    assert "Trennen fehlgeschlagen" in fehler_text
    assert "Betriebssperre bleibt gesetzt" in fehler_text
    bsperre = sitzung._bsperre
    assert bsperre is not None and bsperre.haelt
    assert bsperre._fd is not None
    os.close(bsperre._fd)  # Prozessende simuliert, damit der Test die Datei nicht festhält
