"""Korrekturpaket KORR-SKRIPT (Gesamtreview 2026-12-24): M1 und m1 im Messablauf.

M1 (Nutzerentscheid 2026-12-24): Nach einem zu langsamen, aber zurückgekehrten Geräteaufruf wird
einmal Stop versucht; ein Aufruf, der nicht zurückkehrt, bleibt ohne weiteren Zugriff (K-U2b).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from ablauf_hilfen import aufbau, messung

from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.geraet.schnittstelle import GeraeteFehler
from ldv_automation.geraet.simulator import HaengenderAufruf, LangsamerAufruf


@pytest.mark.parametrize("methode", ["zustand", "hole_meldungen", "fortschritt"])
def test_m1_langsamer_aufruf_im_scan_stoppt_genau_einmal(tmp_path: Path, methode: str) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2")],
        drehbuch=[LangsamerAufruf(vorgang=0, methode=methode, dauer_s=61.0)],
    )
    a.starte()
    a.steuerung.bis_ruhe()

    stand = a.steuerung.momentaufnahme()
    assert stand.durchgang is DurchgangZustand.GERAET_UNKLAR and stand.geraet_verloren
    methoden = a.sim.aufgerufene_methoden()
    assert methoden.count("stoppe") == 1 and methoden[-1] == "stoppe"
    anzahl = len(a.sim.aufrufe)
    a.uhr.vorstellen(1000.0)
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert len(a.sim.aufrufe) == anzahl  # danach gilt das Gerät weiter als verloren


@pytest.mark.parametrize("methode", ["zustand", "starte_scan"])
def test_m1_echter_haenger_im_scan_bleibt_ohne_zugriff(tmp_path: Path, methode: str) -> None:
    # vorgang=0 trifft beim Zustand schon die Prüfung vor dem Scan; starte_scan den Scan selbst
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1")],
        drehbuch=[HaengenderAufruf(vorgang=0, methode=methode, max_echtzeit_s=0.01)],
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert methode in a.sim.aufgerufene_methoden()
    assert "stoppe" not in a.sim.aufgerufene_methoden()


def test_kl_m1_fehlgeschlagener_scanstart_ohne_anregung_sendet_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``ScanEx`` meldet einen Fehler, der Scan läuft aber: Stop senden, dann erst der Fehler."""
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    original = a.sim.starte_scan

    def startet_und_meldet_fehler(ziel: str) -> None:
        original(ziel)
        raise GeraeteFehler("ScanEx meldet einen Fehler", methode="Acquisition.ScanEx")

    monkeypatch.setattr(a.sim, "starte_scan", startet_und_meldet_fehler)
    a.starte()
    a.steuerung.bis_ruhe()

    assert a.sim.aufgerufene_methoden().count("stoppe") == 1
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    fehler = a.protokoll("2026-11-02_Messergebnis")["fehler"]
    assert isinstance(fehler, dict)
    assert fehler["art"] == "geraet" and "ScanEx meldet einen Fehler" in str(fehler["text"])


def test_kl_m1_stop_ohne_wirkung_nach_scanstart_fehler_ist_geraet_unklar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ldv_automation.geraet.simulator import Haenger

    a = aufbau(tmp_path, [messung(tmp_path, "M1")], drehbuch=[Haenger(vorgang=0, stop_wirkt=False)])
    original = a.sim.starte_scan

    def startet_und_meldet_fehler(ziel: str) -> None:
        original(ziel)
        raise GeraeteFehler("ScanEx meldet einen Fehler", methode="Acquisition.ScanEx")

    monkeypatch.setattr(a.sim, "starte_scan", startet_und_meldet_fehler)
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
