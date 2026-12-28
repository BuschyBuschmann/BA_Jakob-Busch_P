"""Korrekturpaket KORR-SKRIPT-2 (Re-Review REV-SKRIPT-2) gegen den Simulator.

Nichts davon ist am Gerät bestätigt; der Simulator steht für die echte PSV.
"""

from __future__ import annotations

import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from skript_hilfen import set_datei
from test_skript_korr_skript import (
    _echtzeit,
    _im_scan_einmal,
    _start_mit_anregung,
    _warte_auf_ausgabe,
)
from test_skript_messanregung import ANREGUNG, FREI, _generator_aus, _huelle, _scans, _sim

from ldv_automation import skript as skript_modul
from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.parameter import ParameterWert
from ldv_automation.geraet.schnittstelle import GeraeteZustand
from ldv_automation.geraet.simulator import Haenger
from ldv_automation.sitzung import Sitzung
from ldv_automation.skript import GeraetUnklar, SkriptSitzung, SkriptTimeout

GENERATOR = "Generator gibt möglicherweise noch aus"


def _kurze_fristen(monkeypatch: pytest.MonkeyPatch, huelle: SkriptSitzung) -> None:
    monkeypatch.setattr(skript_modul, "AUFRAEUMEN_TIMEOUT_S", 0.2)
    monkeypatch.setattr(skript_modul, "THREAD_ENDE_TIMEOUT_S", 0.1)
    monkeypatch.setattr(Sitzung.beende_threads, "__defaults__", (0.1,))
    monkeypatch.setattr(huelle.sitzung.steuerung, "abbruch_frist_s", lambda: 0.2)


# --- #1: Warnungen auf jedem Austrittsweg --------------------------------------------------------


@pytest.mark.parametrize("wo", ["warten", "thread_ende", "beide"])
def test_weiteres_strg_c_beim_beenden_verschluckt_keine_warnung(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], wo: str
) -> None:
    huelle, fabrik = _echtzeit(tmp_path, 0.2, drehbuch=(Haenger(vorgang=0),))
    _kurze_fristen(monkeypatch, huelle)
    frei = threading.Event()

    def strg_c(*_: object) -> Any:
        raise KeyboardInterrupt

    try:
        with pytest.raises(KeyboardInterrupt), huelle as s:
            _start_mit_anregung(s, tmp_path)
            s.starte_messung(freigabe=FREI)
            sim = _warte_auf_ausgabe(fabrik)
            monkeypatch.setattr(sim, "fortschritt", lambda: frei.wait(30.0) and None)
            time.sleep(0.1)
            if wo in ("warten", "beide"):
                monkeypatch.setattr(huelle._uhr, "sleep", strg_c)
            if wo in ("thread_ende", "beide"):
                monkeypatch.setattr(s.sitzung, "beende_threads", strg_c)
        fehler = capsys.readouterr().err
        assert GENERATOR in fehler and "Beenden unvollständig" in fehler
        assert "endete nicht rechtzeitig" in fehler
        # Der Hinweis zum Warten steht vor den Warnungen
        assert fehler.index("Hinweis (Skript beenden): Warte bis zu") < fehler.index("Warnung")
    finally:
        frei.set()
        # Der simulierte Hänger endet jetzt; die Threads sauber beenden (der Test hat
        # ``beende_threads`` ggf. durch Strg+C ersetzt) und auf das Ende warten, damit
        # Nachbartests (z. B. tests/ablauf/test_ablauf_probe.py) keinen lebenden
        # ``ldv-geraet``-Thread sehen.
        assert Sitzung.beende_threads(huelle.sitzung, 10.0)


# --- #2: langsame Vorbereitung -------------------------------------------------------------------


@pytest.mark.parametrize("methode", ["lade_einstellungen", "schreibe_generator"])
def test_nach_dem_with_ende_startet_kein_scan_mehr(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    methode: str,
) -> None:
    huelle, fabrik = _echtzeit(tmp_path, 0.2)
    _kurze_fristen(monkeypatch, huelle)
    begonnen, frei = threading.Event(), threading.Event()
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        original = getattr(sim, methode)

        def langsam(*args: Any) -> Any:
            begonnen.set()
            assert frei.wait(30.0)
            return original(*args)

        monkeypatch.setattr(sim, methode, langsam)
        s.starte_messung(freigabe=FREI)
        assert begonnen.wait(5.0)
    fehler = capsys.readouterr().err
    assert "endete nicht rechtzeitig" in fehler
    # Erst mit offenem Fenster ist der Generator ein Thema
    assert (GENERATOR in fehler) is (methode == "schreibe_generator")
    frei.set()
    ende = time.monotonic() + 5.0
    while huelle.sitzung.steuerung.thread_laeuft:
        assert time.monotonic() < ende
        time.sleep(0.01)
    assert _scans(fabrik) == 0 and _generator_aus(sim)
    if methode == "lade_einstellungen":
        assert "oeffne_anregungsfenster" not in sim.aufgerufene_methoden()
    assert not huelle.sitzung.steuerung.generator_unbestaetigt


def test_frist_waechst_wenn_die_anregung_erst_beim_warten_beginnt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, _ = _echtzeit(tmp_path, 10.0)
    uhr = Testuhr()
    monkeypatch.setattr(huelle, "_uhr", uhr)
    steuerung = huelle.sitzung.steuerung

    def nie(_bild: object) -> bool:
        # Ab 20 s offen, ab 50 s wieder bestätigt aus: Die einmal gewährte Frist schrumpft nicht
        steuerung._generator_unbestaetigt = 20.0 <= uhr.monotonic() < 50.0
        return False

    with pytest.raises(SkriptTimeout, match="nach 95 s"):
        huelle._warte_bis(nie, was="Abbrechen", timeout_s=huelle._aufraeum_frist_s)
    assert uhr.monotonic() == pytest.approx(95.0, abs=0.1)  # 15 + 2·10 + 60 s
    assert capsys.readouterr().err.count("Warte bis zu 95 s") == 1


# --- #8 und #7: Warten auf das Thread-Ende -------------------------------------------------------


@pytest.mark.parametrize(("vergangen_s", "erwartet_s"), [(0.0, 95.0), (90.0, 15.0)])
def test_thread_ende_wartet_mindestens_die_stop_frist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, vergangen_s: float, erwartet_s: float
) -> None:
    huelle, _ = _echtzeit(tmp_path, 10.0)
    uhr = Testuhr()
    uhr.sleep(vergangen_s)
    monkeypatch.setattr(huelle, "_uhr", uhr)
    huelle.sitzung.steuerung._generator_unbestaetigt = True
    fristen: list[float] = []

    def beende(timeout_s: float = 5.0) -> bool:
        fristen.append(timeout_s)
        return len(fristen) == 2

    monkeypatch.setattr(huelle.sitzung, "beende_threads", beende)
    huelle._beende_threads(0.0)
    assert fristen == [5.0, pytest.approx(erwartet_s)]


def test_thread_ende_ohne_anregung_wartet_nur_kurz(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    huelle, _ = _echtzeit(tmp_path, 10.0)
    fristen: list[float] = []

    def beende(timeout_s: float = 5.0) -> bool:
        fristen.append(timeout_s)
        return False

    monkeypatch.setattr(huelle.sitzung, "beende_threads", beende)
    huelle._beende_threads(huelle._uhr.monotonic())
    assert fristen == [5.0]
    assert "endete nicht rechtzeitig" in capsys.readouterr().err


# --- #7: Zeitlimit im Nachlauf der letzten Messung, Strg+C im Warten -----------------------------


def test_m2_zeitlimit_im_nachlauf_der_letzten_messung_ist_kein_erfolg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, _, fabrik = _huelle(tmp_path)
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        _im_scan_einmal(
            monkeypatch, _sim(fabrik), "lies_generator", lambda: huelle._uhr.sleep(61.0)
        )
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=FREI, streng=False)
    protokoll = info.value.bericht.lese_messprotokolle()[0]
    assert protokoll["status"] == "fehler"
    fehler = protokoll["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "geraet_unklar"
    assert "Zeitlimit im Nachlauf" in str(fehler["text"])


def test_strg_c_im_warten_des_abschaltversuchs_bleibt_geraet_unklar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Der Nachlauf gelingt trotz Strg+C; das Gerät war aber zu langsam und bleibt verloren."""
    huelle, sitzung, fabrik = _huelle(tmp_path, drehbuch=(Haenger(vorgang=0),))
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        uhr = huelle._uhr
        zustand, schlafen = sim.zustand, uhr.sleep
        phase = ["scan"]

        def langsam() -> None:
            uhr.sleep(61.0)
            phase[0] = "nachlauf"

        def noch_nicht_gestoppt() -> GeraeteZustand:
            z = zustand()
            if phase[0] == "nachlauf":  # einmal „läuft noch“: der Nachlauf muss warten
                phase[0] = "warten"
                return GeraeteZustand.SCANNT
            return z

        def unterbrochen(dauer_s: float) -> None:
            if phase[0] == "warten":
                phase[0] = "fertig"
                raise KeyboardInterrupt
            schlafen(dauer_s)

        _im_scan_einmal(monkeypatch, sim, "fortschritt", langsam)
        monkeypatch.setattr(sim, "zustand", noch_nicht_gestoppt)
        monkeypatch.setattr(uhr, "sleep", unterbrochen)
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert phase == ["fertig"]
        stand = sitzung.steuerung.momentaufnahme()
        assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR and stand.geraet_verloren
        assert "zu langsam" in (stand.fehler_offen or "")
        assert _generator_aus(sim)
        anzahl = len(sim.aufrufe)
    assert len(sim.aufrufe) == anzahl  # auch zum Trennen nicht mehr angesprochen


# --- #6: Unicode ---------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["Lauf\ud800", 5])
def test_ungueltiger_durchgangsname_wird_vor_jeder_wirkung_abgewiesen(
    tmp_path: Path, name: Any
) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        anzahl = len(_sim(fabrik).aufrufe)
        with pytest.raises(ValueError, match="Durchgangsname"):
            s.messen(name, freigabe=FREI)
        sitzung.erteile_skript_freigabe(FREI)
        with pytest.raises(ValueError, match="Durchgangsname"):
            sitzung.starte(name, messen_bestaetigt=True, quelle="skript", skript={"pfad": "x"})
        assert sitzung._verbrauche_skript_freigabe() is not None  # nicht verbraucht
        assert sitzung.steuerung.zustand is DurchgangZustand.BEREIT
        assert len(_sim(fabrik).aufrufe) == anzahl
        assert s.messen("Lauf ü", freigabe=FREI).vollstaendig
    assert huelle.sitzung.gib_sperre_frei()


def test_ungueltige_signalform_wird_beim_anlegen_abgewiesen(tmp_path: Path) -> None:
    huelle, _, _ = _huelle(tmp_path)
    with huelle as s:
        parameter: dict[str, ParameterWert] = {**ANREGUNG, "generator.signalform": "Sine\ud800"}
        with pytest.raises(ValueError, match=r"generator\.signalform"):
            s.messung("M1", set_datei(tmp_path), parameter=parameter, zeitlimit_s=60.0)
        assert not s.eintraege()
        with pytest.raises(ValueError, match="signalform"):
            s.probe_start(1.0, signalform="Sine\ud800")


# --- #2 mit Sichern: Abbruch unmittelbar vor ScanEx, synchron ------------------------------------


def test_abbruch_nach_dem_vorbereiten_schaltet_ab_und_misst_nicht(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung, fabrik = _huelle(tmp_path)
    steuerung = sitzung.steuerung
    monkeypatch.setattr(steuerung, "_konf", replace(steuerung._konf, einstellungen_sichern=True))
    with huelle as s:
        _start_mit_anregung(s, tmp_path)
        sim = _sim(fabrik)
        original = sim.speichere_einstellungen

        def sichern(pfad: str) -> None:
            original(pfad)
            steuerung.brich_ab()

        monkeypatch.setattr(sim, "speichere_einstellungen", sichern)
        bericht = s.messen(freigabe=FREI, streng=False)
    assert _scans(fabrik) == 0 and _generator_aus(sim)
    assert "schliesse_anregungsfenster" in sim.aufgerufene_methoden()
    protokoll = bericht.lese_messprotokolle()[0]
    assert protokoll["status"] == "abgebrochen"
    nachlauf = protokoll["messanregung"]
    assert isinstance(nachlauf, dict) and nachlauf["nachlauf"]["ok"] is True
