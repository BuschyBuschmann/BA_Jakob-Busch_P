"""A3: Sperrenverkehr der Probe-Anregung mit echter ``Sitzung`` (Fassade und Skript).

Betriebssperre (ADR-033), Einstellungssperre, Durchgang gegen Probe, Befehle bei laufender
Probe, Fehler- und Alarmzustände (``GERAET_UNKLAR``), Grundsatz „keine Ausgabe ohne Abschaltweg“.
Der Simulator ersetzt das Gerät: jede Aussage gilt nur für die Software, nicht für die PSV.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from integration_hilfen import (
    GIT_DIRTY,
    GIT_UNBEKANNT,
    Aufbau,
    baue,
    set_datei,
    setze,
    warte,
)

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.domaene import Messung, Pausenpunkt
from ldv_automation.geraet.simulator import (
    GeneratorBleibtAn,
    LangsamerAufruf,
    SimulatorKonfiguration,
)
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import ProbeGesperrt, an
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre, SperreBelegt

AUFTRAG = AnregungsAuftrag(amplitude_v=1.0)


def _bereit(tmp_path: Path, **kw: Any) -> Aufbau:
    """Verbunden, Einstellungen gesetzt, Messpunkt 1 gewählt."""
    a = baue(tmp_path, **kw)
    setze(a, fft__linien=800)
    a.sitzung.setze_probe_messpunkt(1)
    return a


def _starte_probe(a: Aufbau, auftrag: AnregungsAuftrag = AUFTRAG) -> None:
    s = a.sitzung
    nr = s.probe_start(auftrag)
    _warte_befehl(a, nr)


def _warte_befehl(a: Aufbau, nr: int) -> None:
    warte(a, lambda: a.sitzung.zustandsbild().probe_befehle_fertig >= nr)


def _warte_getrennt(a: Aufbau) -> None:
    warte(a, lambda: not a.sitzung.zustandsbild().verbunden)


def _warte_lesung(a: Aufbau, nr: int) -> None:
    warte(
        a,
        lambda: (le := a.sitzung.einstellungs_lesung()) is not None and le.anfrage == nr,
    )


def _startaufrufe(a: Aufbau) -> list[str]:
    """Aufrufe, die eine Ausgabe vorbereiten oder starten (Abschaltversuche zählen nicht)."""
    start = ("oeffne_anregungsfenster", "schreibe_generator", "starte_dauermessung")
    return [n for n, _ in a.fabrik.sim.aufrufe if n in start]


def _ereignisse(s: Sitzung, *arten: str) -> list[tuple[str, str]]:
    return [(e.art, e.text) for e in s.hole_ereignisse() if e.art in arten]


# --- Betriebssperre (ADR-033) -----------------------------------------------------------------


def test_betriebssperre_wird_mit_dem_verbinden_gehalten_und_nach_der_probe_frei(
    tmp_path: Path,
) -> None:
    a = _bereit(tmp_path)
    assert a.sperre.haelt and a.sitzung.probe_moeglich().moeglich
    _starte_probe(a)
    # bei laufender Anregung wird die Sperre nie freigegeben (fail-closed)
    assert a.sitzung.gib_sperre_frei() is False and a.sperre.haelt
    a.sitzung.probe_stopp()
    warte(a, lambda: not a.sitzung.zustandsbild().probe_aktiv)
    a.sitzung.trenne()
    _warte_getrennt(a)
    assert a.sitzung.gib_sperre_frei() and not a.sperre.haelt
    assert a.fabrik.generator_aus()


def test_zweite_sitzung_kommt_bei_gehaltener_sperre_nicht_an_den_generator(tmp_path: Path) -> None:
    """Skript hält das Gerät; die Oberfläche kann weder verbinden noch anregen."""
    skript = _bereit(tmp_path, art=ART_SKRIPT)
    ober = baue(tmp_path / "zweite", verbinden=False)
    ober.sperre = Betriebssperre(skript.sperrdatei, ART_OBERFLAECHE, "zweite")
    fremd = Sitzung(
        geraete_fabrik=ober.fabrik,
        uhr=ober.uhr,
        build_info=ober.sitzung._build,
        messdaten_wurzel=ober.wurzel,
        konfiguration=ober.sitzung.steuerung._konf,
        betriebssperre=ober.sperre,
        probe_laserpruefung=lambda _n: None,
    )
    fremd.verarbeite()
    with pytest.raises(SperreBelegt):
        fremd.verbinde()
    gruende = fremd.probe_moeglich().gruende
    assert any("nicht mit einem verwendbaren Gerät" in g for g in gruende)
    assert any("Betriebssperre nicht gehalten" in g for g in gruende)
    with pytest.raises(ValueError, match="nicht mit dem Gerät verbunden"):
        fremd.probe_start(AUFTRAG)
    assert ober.fabrik.anregungsaufrufe() == []
    # die haltende Sitzung ist unberührt und kann anregen
    _starte_probe(skript)
    assert skript.sitzung.zustandsbild().probe.phase == "ausgabe"
    skript.sitzung.trenne()
    warte(skript, lambda: not skript.sitzung.zustandsbild().verbunden)
    assert skript.fabrik.generator_aus()


def test_simulator_ohne_sperrpflicht_braucht_die_betriebssperre_nicht(tmp_path: Path) -> None:
    a = _bereit(tmp_path, sperre_pflicht=False)
    assert not a.sperre.haelt  # kein Wettbewerb um die PSV: Sperre nicht genommen
    assert a.sitzung.probe_moeglich().moeglich
    _starte_probe(a)
    assert a.sitzung.zustandsbild().probe.phase == "ausgabe"
    a.sitzung.probe_stopp()
    warte(a, lambda: not a.sitzung.zustandsbild().probe_aktiv)
    assert a.fabrik.generator_aus()


def test_verlorene_betriebssperre_sperrt_start_und_wird_nie_still_ersetzt(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    a.sperre.gib_frei()  # jemand hebt die Sperre auf (z. B. von Hand)
    fremd = Betriebssperre(a.sperrdatei, ART_SKRIPT, "fremd.py")
    fremd.halte()
    try:
        assert "Betriebssperre nicht gehalten (ADR-033)" in a.sitzung.probe_moeglich().gruende
        nr = a.sitzung.probe_start(AUFTRAG)  # wird angenommen, aber in der Steuerung verworfen
        a.sitzung.verarbeite()
        assert nr >= 1
        # beobachtetes Verhalten: die Sitzung trennt wegen der fremden Sperre (kein ValueError)
        assert not a.sitzung.zustandsbild().verbunden
        assert not a.sitzung.zustandsbild().probe_aktiv
        assert a.fabrik.anregungsaufrufe() == []
    finally:
        fremd.gib_frei()


# --- Einstellungssperre und andere Befehle bei laufender Probe -------------------------------


def _laufende_probe(tmp_path: Path) -> tuple[Aufbau, int]:
    a = _bereit(tmp_path)
    _starte_probe(a)
    a.sitzung.hole_ereignisse()
    return a, len(a.fabrik.sim.aufrufe)


def _ausgabe_laeuft_unveraendert(a: Aufbau, vorher: int) -> None:
    geraeteaufrufe = [n for n, _ in a.fabrik.sim.aufrufe[vorher:]]
    assert not {"setze_parameter", "lade_einstellungen", "starte_scan", "verbinde"} & set(
        geraeteaufrufe
    )
    bild = a.sitzung.zustandsbild()
    assert bild.probe_aktiv and bild.probe.phase == "ausgabe"
    assert a.fabrik.sim.lies_generator().signalausgabe_ein is True


def test_bei_laufender_probe_sind_einstellungen_gesperrt(tmp_path: Path) -> None:
    a, vorher = _laufende_probe(tmp_path)
    s = a.sitzung
    nr = s.setze_geraete_einstellungen({"fft.linien": 1600})
    warte(a, lambda: (e := s.einstellungs_ergebnis()) is not None and e.anfrage == nr)
    ergebnis = s.einstellungs_ergebnis()
    assert ergebnis is not None and ergebnis.status == "abgelehnt"
    assert "Probe-Anregung aktiv" in (ergebnis.meldung or "")
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_bei_laufender_probe_ist_set_laden_gesperrt(tmp_path: Path) -> None:
    a, vorher = _laufende_probe(tmp_path)
    nr = a.sitzung.lade_set_datei(set_datei(tmp_path))
    _warte_lesung(a, nr)
    lesung = a.sitzung.einstellungs_lesung()
    assert lesung is not None and not lesung.ok
    assert "Probe-Anregung aktiv" in (lesung.meldung or "")
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_bei_laufender_probe_ist_zuruecklesen_gesperrt(tmp_path: Path) -> None:
    a, vorher = _laufende_probe(tmp_path)
    nr = a.sitzung.lies_geraete_einstellungen()
    _warte_lesung(a, nr)
    lesung = a.sitzung.einstellungs_lesung()
    assert lesung is not None and not lesung.ok
    assert "Probe-Anregung aktiv" in (lesung.meldung or "")
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_bei_laufender_probe_ist_set_speichern_gesperrt(tmp_path: Path) -> None:
    a, vorher = _laufende_probe(tmp_path)
    ziel = a.wurzel / "neu.set"
    gesperrt = False
    try:
        a.sitzung.speichere_set_datei(ziel)
    except ValueError as fehler:
        gesperrt = True
        assert "Probe" in str(fehler)
    assert gesperrt and not ziel.exists()
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_bei_laufender_probe_werden_verbinden_und_zweiter_probe_start_verworfen(
    tmp_path: Path,
) -> None:
    a, vorher = _laufende_probe(tmp_path)
    s = a.sitzung
    s.verbinde()
    s.probe_start(AUFTRAG)
    s.verarbeite()
    verworfen = " ".join(t for _, t in _ereignisse(s, "befehl_verworfen"))
    assert "'verbinden'" in verworfen and "'probe_start'" in verworfen
    assert s.zustandsbild().probe.anfrage == 1
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_bei_laufender_probe_werden_durchgangsstart_und_messpunktwahl_abgelehnt(
    tmp_path: Path,
) -> None:
    a, vorher = _laufende_probe(tmp_path)
    s = a.sitzung
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=None))
    s.starte("D1")
    s.verarbeite()
    with pytest.raises(ValueError, match="nicht änderbar"):
        s.setze_probe_messpunkt(2)
    assert "'start'" in " ".join(t for _, t in _ereignisse(s, "befehl_verworfen"))
    _ausgabe_laeuft_unveraendert(a, vorher)


def test_nach_dem_probe_stopp_sind_die_befehle_wieder_frei(tmp_path: Path) -> None:
    a, _ = _laufende_probe(tmp_path)
    a.sitzung.probe_stopp()
    warte(a, lambda: not a.sitzung.zustandsbild().probe_aktiv)
    setze(a, fft__linien=1600)
    assert a.fabrik.generator_aus()


def test_geraetewechsel_und_trennen_bei_laufender_probe_stoppen_zuerst(tmp_path: Path) -> None:
    for aktion in ("trennen", "betriebsart"):
        a = _bereit(tmp_path / aktion)
        s = a.sitzung
        _starte_probe(a)
        if aktion == "trennen":
            s.trenne()
        else:
            s.setze_betriebsart(Betriebsart.TROCKENLAUF)
        _warte_getrennt(a)
        assert not s.zustandsbild().probe_aktiv
        assert a.fabrik.erzeugt[0]._modell.werte["generator.signalausgabe_ein"] is False
        assert a.fabrik.erzeugt[0].anregung_phase is None


def test_bei_laufender_probe_ist_die_sperre_auch_ohne_threads_nicht_freigebbar(
    tmp_path: Path,
) -> None:
    a = _bereit(tmp_path)
    _starte_probe(a)
    assert a.sitzung.gib_sperre_frei() is False
    assert a.sitzung.pruefe_sperre() is not None and a.sperre.haelt
    a.sitzung.probe_stopp()
    warte(a, lambda: not a.sitzung.zustandsbild().probe_aktiv)


# --- Durchgang gegen Probe -------------------------------------------------------------------


def test_durchgang_sperrt_die_probe_und_loescht_deren_voraussetzungen(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    s = a.sitzung
    s.einfuegen(0, Pausenpunkt(text="Halt"))
    s.einfuegen(1, Messung(name="M1", einstellungsdatei=None))
    s.starte("D1")
    warte(a, lambda: s.zustandsbild().durchgang.value == "wartet_auf_bestaetigung")
    # Pausenpunkt: der Durchgang ist aktiv, die Probe gesperrt (keine Ruhe), nichts am Generator
    assert any("keine Ruhe" in g for g in s.probe_moeglich().gruende)
    with pytest.raises(ValueError, match="Probe-Anregung"):
        s.probe_start(AUFTRAG)
    assert a.fabrik.anregungsaufrufe() == []
    s.bestaetige()
    warte(a, lambda: s.zustandsbild().durchgang.value == "beendet")
    # Der Durchgang lädt eigene Einstellungen und Punkte: die Probe verlangt beides neu
    gruende = " ".join(s.probe_moeglich().gruende)
    assert "Einstellungen sind nicht gesetzt" in gruende and "kein Messpunkt gewählt" in gruende
    assert "keine Ruhe" not in gruende
    setze(a, fft__linien=800)
    s.setze_probe_messpunkt(2)
    assert s.probe_moeglich().moeglich


def test_probe_bei_laufendem_durchgang_im_skript_ist_gesperrt_ohne_geraeteaufruf(
    tmp_path: Path,
) -> None:
    a = baue(tmp_path, art=ART_SKRIPT, verbinden=False)
    skript = tmp_path / "s.py"
    skript.write_text("x = 1\n", encoding="utf-8")
    with an(a.sitzung, synchron=True, simulator=True, uhr=a.uhr, skript_pfad=skript) as s:
        s.setze_einstellungen(fft__linien=800)
        s.waehle_messpunkt(1)
        s.messung("M1")
        s.messung("M2")
        s.pausenpunkt("Halt", position=1)
        durchgang = s.starte_messung()
        s.sitzung.verarbeite()
        assert s.sitzung.zustandsbild().durchgang.value == "wartet_auf_bestaetigung"
        assert any("keine Ruhe" in g for g in s.probe_moeglich().gruende)
        with pytest.raises(ValueError, match="Probe-Anregung"):
            s.probe_start(1.0)
        durchgang.bestaetige()
        durchgang.warte()
    assert a.fabrik.anregungsaufrufe() == []


# --- Fehler- und Alarmzustände ---------------------------------------------------------------


def test_unvollstaendiger_stoppweg_alarmiert_und_haelt_alles_fest(tmp_path: Path) -> None:
    a = _bereit(tmp_path, drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    s = a.sitzung
    _starte_probe(a)
    s.hole_ereignisse()
    nr = s.probe_stopp()
    _warte_befehl(a, nr)
    bild = s.zustandsbild()
    assert bild.probe.phase == "fehler" and not bild.probe.ok and bild.probe_aktiv
    ereignisse = _ereignisse(s, "probe_alarm", "probe")
    assert any(art == "probe_alarm" for art, _ in ereignisse)
    start_aufrufe = _startaufrufe(a)
    # Trennen, Verbinden und .set laden werden abgelehnt, die Betriebssperre bleibt gehalten
    s.trenne()
    s.verbinde()
    nr = s.lade_set_datei(set_datei(tmp_path))
    s.verarbeite()
    assert any(
        "Generator ist nicht als aus bestätigt" in t for _, t in _ereignisse(s, "befehl_verworfen")
    )
    lesung = s.einstellungs_lesung()
    assert lesung is not None and lesung.anfrage == nr and not lesung.ok
    assert s.zustandsbild().verbunden and a.sperre.haelt
    assert s.gib_sperre_frei() is False
    # kein neuer Start (der Fehlerstatus wird nie mit einer Ablehnung überschrieben)
    s.probe_start(AUFTRAG)
    s.verarbeite()
    assert s.zustandsbild().probe.phase == "fehler"
    assert _startaufrufe(a) == start_aufrufe  # nur Abschaltversuche, nie ein neuer Start
    assert any("keine Ruhe" in g for g in s.probe_moeglich().gruende)


def test_haengender_stopp_macht_das_geraet_unklar_und_die_sperre_bleibt(tmp_path: Path) -> None:
    a = _bereit(
        tmp_path,
        drehbuch=(LangsamerAufruf(vorgang=-1, methode="stoppe_anregung", dauer_s=100.0),),
    )
    s = a.sitzung
    _starte_probe(a)
    s.hole_ereignisse()
    s.probe_stopp()
    s.verarbeite()
    bild = s.zustandsbild()
    assert bild.probe.phase == "unklar" and bild.durchgang.value == "geraet_unklar"
    assert any(art == "probe_alarm" for art, _ in _ereignisse(s, "probe_alarm"))
    # nichts geht mehr an den Generator; die Sperre bleibt (PSV am Gerät prüfen)
    aufrufe = len(a.fabrik.sim.aufrufe)
    for aufruf in (
        lambda: s.probe_start(AUFTRAG),
        lambda: s.setze_geraete_einstellungen({"fft.linien": 1600}),
        s.verbinde,
    ):
        with pytest.raises(ValueError, match="geraet_unklar"):
            aufruf()
    assert len(a.fabrik.sim.aufrufe) == aufrufe
    assert s.gib_sperre_frei() is False and a.sperre.haelt
    assert not s.probe_moeglich().moeglich
    # Trennen ist möglich, die Sperre bleibt gesetzt, bis ein Mensch das Gerät geprüft hat
    s.trenne()
    s.verarbeite()
    assert not s.zustandsbild().verbunden and a.sperre.haelt
    assert s.gib_sperre_frei() is False


# --- Amplitudengrenze und Softwarestand -------------------------------------------------------


@pytest.mark.parametrize("build", [GIT_DIRTY, GIT_UNBEKANNT], ids=["dirty", "unbekannt"])
def test_softwarestand_sperrt_gleich_in_funktion_status_und_skript(
    tmp_path: Path, build: Any
) -> None:
    a = _bereit(tmp_path, build=build)
    s = a.sitzung
    moeglich = s.probe_moeglich()
    assert not moeglich.moeglich and len(moeglich.gruende) == 1
    grund = moeglich.gruende[0]
    assert "Softwarestand" in grund and "git_dirty" in grund
    nr = s.probe_start(AUFTRAG)
    _warte_befehl(a, nr)
    status = s.zustandsbild().probe
    assert status.phase == "gesperrt" and status.code == "probe_nicht_moeglich"
    assert status.meldung == moeglich.text == grund
    assert a.fabrik.anregungsaufrufe() == []

    skript = tmp_path / "s.py"
    skript.write_text("x = 1\n", encoding="utf-8")
    b = baue(tmp_path / "skript", art=ART_SKRIPT, verbinden=False, build=build)
    with an(b.sitzung, synchron=True, simulator=True, uhr=b.uhr, skript_pfad=skript) as sk:
        sk.setze_einstellungen(fft__linien=800)
        sk.waehle_messpunkt(1)
        assert sk.probe_moeglich().text == moeglich.text
        with pytest.raises(ProbeGesperrt) as info:
            sk.probe_start(1.0)
    assert info.value.status is not None and info.value.status.meldung == moeglich.text
    assert grund in str(info.value) and "probe_nicht_moeglich" in str(info.value)
    assert b.fabrik.anregungsaufrufe() == []


def test_amplitude_ueber_der_grenze_wird_von_der_zustandsmaschine_abgelehnt(tmp_path: Path) -> None:
    a = _bereit(tmp_path)
    s = a.sitzung
    assert s.probe_moeglich().moeglich  # probe_moeglich kennt die Amplitude nicht
    nr = s.probe_start(AnregungsAuftrag(amplitude_v=5.0))
    _warte_befehl(a, nr)
    status = s.zustandsbild().probe
    assert status.phase == "gesperrt" and not s.zustandsbild().probe_aktiv
    assert status.code == "amplitude_max" or "Amplitude" in (status.meldung or "")
    assert a.fabrik.anregungsaufrufe() == [] and a.fabrik.generator_aus()


def test_ohne_amplitudengrenze_und_ohne_laserhaken_bleibt_alles_gesperrt(tmp_path: Path) -> None:
    for kw, stichwort in (({"grenze": None}, "Amplitudengrenze"), ({"laser": None}, "Laser")):
        a = _bereit(tmp_path / stichwort, **kw)
        s = a.sitzung
        assert any(stichwort in g for g in s.probe_moeglich().gruende)
        nr = s.probe_start(AUFTRAG)
        _warte_befehl(a, nr)
        assert s.zustandsbild().probe.phase == "gesperrt"
        assert stichwort in (s.zustandsbild().probe.meldung or "")
        assert a.fabrik.anregungsaufrufe() == []


def test_standardkonfiguration_ist_ohne_grenze_und_laserhaken_gesperrt(tmp_path: Path) -> None:
    """So startet das Programm heute: weder Grenze (O16) noch Laserprüfung (Laserregeln offen)."""
    a = baue(tmp_path, grenze=None, laser=None, konfiguration=SimulatorKonfiguration())
    gruende = " ".join(a.sitzung.probe_moeglich().gruende)
    assert "Amplitudengrenze" in gruende and "Laser" in gruende
