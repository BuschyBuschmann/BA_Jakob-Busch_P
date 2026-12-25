"""Korrekturpaket KORR-SKRIPT-2 (Re-Review REV-SKRIPT-2): Fristen, Abbruch vor dem Scan, Probe."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung
from test_ablauf_probe import _bereit, _start

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.ablauf.probe import PHASE_UNKLAR
from ldv_automation.ablauf.steuerung import (
    AblaufKonfiguration,
    DurchgangErgebnis,
    DurchgangZustand,
    _ruhe,
)
from ldv_automation.geraet.schnittstelle import GeraeteZustand
from ldv_automation.geraet.simulator import GeneratorBleibtAn


def _einmal(
    monkeypatch: pytest.MonkeyPatch, objekt: object, methode: str, vorher: Callable[[], None]
) -> None:
    """Führt ``vorher`` beim nächsten Aufruf von ``methode`` aus."""
    original = getattr(objekt, methode)
    offen = [True]

    def ersatz(*args: Any) -> Any:
        if offen[0]:
            offen[0] = False
            vorher()
        return original(*args)

    monkeypatch.setattr(objekt, methode, ersatz)


def _strg_c() -> None:
    raise KeyboardInterrupt


# --- #7/#8: Fristen ------------------------------------------------------------------------------


def test_abbruch_frist_ist_zweimal_stop_frist_und_aufrufgrenze_bei_unbestaetigtem_generator(
    tmp_path: Path,
) -> None:
    a = aufbau(
        tmp_path, [], konfiguration=AblaufKonfiguration(stop_frist_s=7.0, aufruf_grenze_s=45.0)
    )
    s = a.steuerung
    assert s.stop_frist_s == 7.0
    assert s.abbruch_frist_s() == pytest.approx(14.0)
    s._setze_unbestaetigt()
    assert s.abbruch_frist_s() == pytest.approx(59.0)
    s._merke_ruhe(True)
    assert s.abbruch_frist_s() == pytest.approx(14.0)


# --- #2: Abbruch bzw. Thread-Ende in der Vorbereitung --------------------------------------------


@pytest.mark.parametrize("weg", ["abbruch", "thread_ende"])
@pytest.mark.parametrize("methode", ["lade_einstellungen", "lies_abgleich"])
def test_abbruch_in_der_vorbereitung_startet_keinen_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, weg: str, methode: str
) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), messung(tmp_path, "M2")])
    wunsch = a.steuerung.brich_ab if weg == "abbruch" else a.steuerung._thread_ende.set
    _einmal(monkeypatch, a.sim, methode, wunsch)
    a.starte()
    a.steuerung.bis_ruhe()

    assert "starte_scan" not in a.sim.aufgerufene_methoden()
    stand = a.steuerung.momentaufnahme()
    assert stand.durchgang is DurchgangZustand.BEENDET
    assert stand.ergebnis is DurchgangErgebnis.ABGEBROCHEN and not stand.geraet_verloren
    protokoll = a.protokoll("2026-11-02_Messergebnis")
    assert protokoll["status"] == "abgebrochen" and protokoll["messdatei_sha256"] is None
    assert not [e for e in a.ereignisse if e.art == "befehl_verworfen"]


# --- #3, #4: Probe, zu langsamer Aufruf ----------------------------------------------------------

LANGSAM = ["zustand", "lies_generator", "lies_aussteuerung"]


def _takt(a: Aufbau) -> None:
    a.uhr.vorstellen(1.0)
    a.steuerung.schritt()


@pytest.mark.parametrize("methode", LANGSAM)
def test_probe_langsamer_aufruf_meldet_auf_jedem_weg_dasselbe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, methode: str
) -> None:
    a = _bereit(tmp_path)
    _start(a)
    _einmal(monkeypatch, a.sim, methode, lambda: a.uhr.sleep(61.0))
    _takt(a)
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_UNKLAR and stand.geraet_verloren
    assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR
    assert a.sim.aufgerufene_methoden().count("stoppe_anregung") == 1
    meldung = stand.probe.meldung or ""
    assert "als aus gelesen" in meldung and "möglicherweise" not in meldung
    assert stand.probe.stopp is not None and stand.probe.stopp.generator_aus_gelesen is True
    alarme = [e.text for e in a.ereignisse if e.art == "probe_alarm"]
    assert len(alarme) == 1 and "als aus gelesen" in alarme[0]
    assert not a.steuerung.generator_unbestaetigt


@pytest.mark.parametrize("methode", LANGSAM)
def test_probe_langsamer_aufruf_und_generator_bleibt_an(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, methode: str
) -> None:
    a = _bereit(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    _start(a)
    _einmal(monkeypatch, a.sim, methode, lambda: a.uhr.sleep(61.0))
    _takt(a)
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_UNKLAR
    assert "möglicherweise noch aus" in (stand.probe.meldung or "")
    assert any("möglicherweise noch aus" in e.text for e in a.ereignisse if e.art == "probe_alarm")
    assert a.steuerung.generator_unbestaetigt  # die Warnung am Ende des ``with`` bleibt


@pytest.mark.parametrize("methode", LANGSAM)
def test_probe_strg_c_im_abschaltversuch_macht_das_geraet_verloren(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, methode: str
) -> None:
    a = _bereit(tmp_path)
    _start(a)
    _einmal(monkeypatch, a.sim, methode, lambda: a.uhr.sleep(61.0))
    _einmal(monkeypatch, a.sim, "stoppe_anregung", _strg_c)
    a.uhr.vorstellen(1.0)
    with pytest.raises(KeyboardInterrupt):
        a.steuerung.schritt()
    stand = a.steuerung.momentaufnahme()
    assert stand.geraet_verloren and stand.durchgang is DurchgangZustand.GERAET_UNKLAR
    assert a.sim._modell.werte["generator.signalausgabe_ein"] is False
    anzahl = len(a.sim.aufrufe)
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert len(a.sim.aufrufe) == anzahl


def test_probe_langsamer_erster_aufruf_behauptet_kein_gelesenes_aus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Vor dem Fenster ist nichts gestoppt und nichts gelesen: keine falsche Entwarnung."""
    a = _bereit(tmp_path)
    _einmal(monkeypatch, a.sim, "zustand", lambda: a.uhr.sleep(61.0))
    _start(a)
    stand = a.steuerung.momentaufnahme()
    assert stand.probe.phase == PHASE_UNKLAR and stand.geraet_verloren
    assert "als aus gelesen" not in (stand.probe.meldung or "")


# --- #5: Klärung hebt „unbestätigt“ auf ----------------------------------------------------------


@pytest.mark.parametrize(
    ("entstanden", "gelesen", "geklaert"),
    [
        ("messen", "messen", True),
        ("messen", "nur_lesen", True),
        ("messen", "simulator", False),
        ("simulator", "simulator", True),
    ],
)
def test_nur_die_echte_psv_klaert_den_unbestaetigten_generator(
    tmp_path: Path, entstanden: str, gelesen: str, geklaert: bool
) -> None:
    s = aufbau(tmp_path, []).steuerung
    s._betriebsart = entstanden
    s._setze_unbestaetigt()
    s._betriebsart = gelesen
    s._merke_ruhe(False)
    assert s.generator_unbestaetigt
    s._merke_ruhe(True)
    assert s.generator_unbestaetigt is not geklaert


def test_probe_im_simulator_ueberschreibt_die_unklarheit_der_psv_nicht(tmp_path: Path) -> None:
    s = aufbau(tmp_path, []).steuerung
    s._betriebsart = "messen"
    s._setze_unbestaetigt()
    s._betriebsart = "simulator"
    s._setze_unbestaetigt()
    s._merke_ruhe(True)
    assert s.generator_unbestaetigt


# --- #6: Unicode ---------------------------------------------------------------------------------


def test_anregungsauftrag_weist_ungueltiges_unicode_ab() -> None:
    with pytest.raises(ValueError, match="signalform"):
        AnregungsAuftrag(amplitude_v=1.0, signalform="Sine\ud800")


def test_geraetezustand_ohne_gestoppt_ist_keine_ruhe(tmp_path: Path) -> None:
    stand = aufbau(tmp_path, []).steuerung.momentaufnahme().geraete_stand
    aus = _bereit(tmp_path).steuerung.momentaufnahme().geraete_stand
    assert _ruhe(GeraeteZustand.GESTOPPT.value, aus)
    assert not _ruhe(GeraeteZustand.BESCHAEFTIGT.value, aus)
    assert not _ruhe(None, aus)
    assert not _ruhe(GeraeteZustand.GESTOPPT.value, stand)  # GeneratorsOn nicht gelesen
