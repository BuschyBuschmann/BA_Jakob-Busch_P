"""Korrekturpaket KORR-SKRIPT-3 (Re-Review REV-SKRIPT-3): Zeitlimit und Strg+C, überholtes Pause."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung
from test_ablauf_korr_skript_2 import _einmal, _strg_c
from test_ablauf_probe import _auftrag, _bereit, _start

from ldv_automation.ablauf.probe import PHASE_UNKLAR
from ldv_automation.ablauf.steuerung import (
    DurchgangErgebnis,
    DurchgangsAuftrag,
    DurchgangZustand,
    _Start,
)
from ldv_automation.geraet.schnittstelle import GeraeteFehler, GeraeteZustand

# --- #2: Zeitlimit und Strg+C im selben Stoppweg der Probe ---------------------------------------


def _pruefe_geraet_verloren(a: Aufbau) -> None:
    """Gerät verloren, Alarm, ``GERAET_UNKLAR``, ein Abschaltversuch, danach kein Zugriff."""
    stand = a.steuerung.momentaufnahme()
    assert stand.geraet_verloren and stand.durchgang is DurchgangZustand.GERAET_UNKLAR
    assert stand.probe.phase == PHASE_UNKLAR and not stand.probe_aktiv
    assert any("hängt" in e.text for e in a.ereignisse if e.art == "probe_alarm")
    assert a.sim.aufgerufene_methoden().count("stoppe_anregung") == 1
    assert a.sim._modell.werte["generator.signalausgabe_ein"] is False
    anzahl = len(a.sim.aufrufe)
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert len(a.sim.aufrufe) == anzahl


@pytest.mark.parametrize("weg", ["probe_stopp", "trenne"])
@pytest.mark.parametrize("methode", ["zustand", "lies_generator"])
def test_strg_c_nach_zeitlimit_im_probe_stopp_macht_das_geraet_verloren(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, weg: str, methode: str
) -> None:
    a = _bereit(tmp_path)
    _start(a)
    _einmal(monkeypatch, a.sim, "stoppe_anregung", lambda: a.uhr.sleep(61.0))
    _einmal(monkeypatch, a.sim, methode, _strg_c)
    getattr(a.steuerung, weg)()
    with pytest.raises(KeyboardInterrupt):
        a.steuerung.schritt()
    _pruefe_geraet_verloren(a)


def test_strg_c_nach_zeitlimit_wenn_die_probe_von_selbst_endet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bereit(tmp_path)
    _start(a)
    zustand = a.sim.zustand
    lesungen = [GeraeteZustand.GESTOPPT]  # einmal: Die Dauermessung endete (z. B. in PSV gestoppt)
    monkeypatch.setattr(a.sim, "zustand", lambda: lesungen.pop() if lesungen else zustand())
    _einmal(monkeypatch, a.sim, "stoppe_anregung", lambda: a.uhr.sleep(61.0))
    _einmal(monkeypatch, a.sim, "lies_generator", _strg_c)
    a.uhr.vorstellen(1.0)
    with pytest.raises(KeyboardInterrupt):
        a.steuerung.schritt()
    _pruefe_geraet_verloren(a)


def test_strg_c_nach_zeitlimit_im_stoppweg_eines_gescheiterten_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ursache der Unterbrechung ist hier der Startfehler, nicht das Zeitlimit."""

    def startfehler() -> None:
        _einmal(monkeypatch, a.sim, "lies_generator", _strg_c)
        raise GeraeteFehler("Start gescheitert", methode="starte_dauermessung")

    a = _bereit(tmp_path)
    _einmal(monkeypatch, a.sim, "starte_dauermessung", startfehler)
    _einmal(monkeypatch, a.sim, "stoppe_anregung", lambda: a.uhr.sleep(61.0))
    a.steuerung.probe_start(_auftrag(), amplitude_max_v=2.0)
    with pytest.raises(KeyboardInterrupt):
        a.steuerung.schritt()
    _pruefe_geraet_verloren(a)


def test_strg_c_ohne_zeitlimit_im_probe_stopp_verliert_das_geraet_nicht(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bereit(tmp_path)
    _start(a)
    _einmal(monkeypatch, a.sim, "lies_generator", _strg_c)
    a.steuerung.probe_stopp()
    with pytest.raises(KeyboardInterrupt):
        a.steuerung.schritt()
    stand = a.steuerung.momentaufnahme()
    assert not stand.geraet_verloren and stand.durchgang is DurchgangZustand.BEREIT


# --- #3: Vor dem Abbruch gesendetes „pause“ in der Vorbereitung ----------------------------------


def _laufe_mit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *befehle: str) -> Aufbau:
    """Startet zwei Messungen und sendet ``befehle`` während ``lade_einstellungen``."""
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), messung(tmp_path, "M2")])

    def sende() -> None:
        for name in befehle:
            getattr(a.steuerung, name)()

    _einmal(monkeypatch, a.sim, "lade_einstellungen", sende)
    a.starte()
    a.steuerung.bis_ruhe()
    return a


@pytest.mark.parametrize(
    "befehle",
    [
        ("pausiere", "brich_ab"),
        ("pausiere", "setze_fort", "brich_ab"),
        ("brich_ab", "pausiere"),
    ],
)
def test_ueberholtes_pause_gibt_nach_abbruch_in_der_vorbereitung_keine_warnung(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, befehle: tuple[str, ...]
) -> None:
    a = _laufe_mit(tmp_path, monkeypatch, *befehle)
    stand = a.steuerung.momentaufnahme()
    assert stand.durchgang is DurchgangZustand.BEENDET
    assert stand.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert "starte_scan" not in a.sim.aufgerufene_methoden()
    assert not [e for e in a.ereignisse if e.art == "befehl_verworfen"]
    ueberholt = [e.daten["befehl"] for e in a.ereignisse if "überholt" in e.text]
    assert ueberholt == [
        {"pausiere": "pause", "setze_fort": "fortsetzen"}[b] for b in befehle if b != "brich_ab"
    ]


def test_pause_ohne_abbruch_in_der_vorbereitung_pausiert_weiterhin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _laufe_mit(tmp_path, monkeypatch, "pausiere")
    assert a.steuerung.momentaufnahme().durchgang is DurchgangZustand.PAUSIERT
    assert a.sim.aufgerufene_methoden().count("starte_scan") == 1


def test_abbruch_laesst_pause_nach_einem_neuen_start_stehen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Hinter einem ``Start`` gilt „pause“ dem nächsten Durchgang und wird nicht mit erledigt."""
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    gestartet: list[DurchgangsAuftrag] = []
    starte = a.steuerung.starte

    def merke_auftrag(auftrag: DurchgangsAuftrag) -> None:
        gestartet.append(auftrag)
        starte(auftrag)

    monkeypatch.setattr(a.steuerung, "starte", merke_auftrag)

    def sende() -> None:
        a.steuerung.brich_ab()
        a.steuerung.quittiere()
        starte(gestartet[0])
        a.steuerung.pausiere()

    _einmal(monkeypatch, a.sim, "lade_einstellungen", sende)
    a.starte()
    rest: list[object] = []
    original = a.steuerung._schliesse_messung

    def merke(*args: Any) -> Any:
        rest.extend(a.steuerung._befehle.queue)
        return original(*args)

    monkeypatch.setattr(a.steuerung, "_schliesse_messung", merke)
    a.steuerung.schritt()
    a.steuerung.schritt()
    assert [type(b).__name__ if isinstance(b, _Start) else b.art for b in rest] == [  # type: ignore[attr-defined]
        "quittieren",
        "_Start",
        "pause",
    ]
