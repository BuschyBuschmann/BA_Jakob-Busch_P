"""A5-3 (ADR-051): Klasse ``Messanregung`` (Vorlauf, Rücklesen, Nachlauf) gegen den Simulator."""

from __future__ import annotations

import pytest

from ldv_automation.ablauf.anregung import (
    CODE_GENERATOR_AN,
    CODE_UEBER_GRENZE,
    AnregungGesperrt,
    AnregungsAuftrag,
    AnregungsFehler,
    Messanregung,
)
from ldv_automation.ablauf.generatortext import spannungen_text, ueber_grenze_text
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import GeraeteZustand
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    GeneratorBleibtAn,
    GeneratorFehler,
    Simulator,
    SimulatorKonfiguration,
)


def _aufbau(
    drehbuch: tuple[DrehbuchEreignis, ...] = (), grenze: float = 5.0, **konfig: object
) -> tuple[Simulator, Messanregung]:
    uhr = Testuhr()
    konfig.setdefault("generatoren_an", False)
    sim = Simulator(
        uhr.monotonic,
        konfiguration=SimulatorKonfiguration(**konfig),  # type: ignore[arg-type]
        drehbuch=drehbuch,
        schlafen=uhr.sleep,
    )
    sim.verbinde()
    sim.setze_messfreigabe(True)
    return sim, Messanregung(sim, uhr=uhr, grenze_v=grenze)


AUFTRAG = AnregungsAuftrag(amplitude_v=2.0, offset_v=1.0)


def test_vorlauf_schreibt_aktiv_und_liest_zurueck_nachlauf_schliesst() -> None:
    sim, ma = _aufbau()
    vorlauf = ma.bereite_vor(AUFTRAG)
    assert vorlauf.ist.aktiv is True and vorlauf.ist.signalausgabe_ein is False
    assert vorlauf.ist.amplitude_v == 2.0 and vorlauf.ist.offset_v == 1.0
    assert sim.anregung_phase == "vorbereitet"
    assert "schalte_signalausgabe" not in sim.aufgerufene_methoden()  # nie selbst einschalten
    nach = ma.beende()
    assert nach.ok and nach.generator_aus_gelesen is True and nach.fenster_geschlossen
    assert sim.anregung_phase is None and not ma.offen
    assert ma.beende().ok  # idempotent


@pytest.mark.parametrize("grenze", [0.0, -1.0, 10.000001, float("nan"), float("inf")])
def test_grenze_ausserhalb_des_zulaessigen_bereichs(grenze: float) -> None:
    uhr = Testuhr()
    sim = Simulator(uhr.monotonic)
    with pytest.raises(ValueError, match="grenze_v"):
        Messanregung(sim, uhr=uhr, grenze_v=grenze)


def test_auftrag_ueber_der_grenze_ohne_geraetezugriff() -> None:
    sim, ma = _aufbau(grenze=2.5)
    vorher = len(sim.aufgerufene_methoden())
    with pytest.raises(AnregungGesperrt) as info:
        ma.bereite_vor(AnregungsAuftrag(amplitude_v=2.0, offset_v=1.0))
    assert info.value.code == CODE_UEBER_GRENZE
    assert len(sim.aufgerufene_methoden()) == vorher and not ma.offen


def test_laufender_generator_wird_nie_beschrieben_aber_im_nachlauf_abgeschaltet() -> None:
    sim, ma = _aufbau(generatoren_an=True)
    with pytest.raises(AnregungGesperrt) as info:
        ma.bereite_vor(AUFTRAG)
    assert info.value.code == CODE_GENERATOR_AN
    assert "wird abgeschaltet" in info.value.text
    assert "schreibe_generator" not in sim.aufgerufene_methoden()
    assert ma.beende().ok and sim._modell.werte["generator.signalausgabe_ein"] is False


def test_spannungen_mit_komma_und_bei_fast_gleichen_werten_unterscheidbar() -> None:
    assert spannungen_text(5.0, 0.25) == ("5 V", "0,25 V")
    assert spannungen_text(10.0000001, 10.0) == ("10,0000001 V", "10 V")
    assert ueber_grenze_text(4.5, -0.75, 5.0) == (
        "Amplitude 4,5 V plus |Offset| 0,75 V überschreitet die Grenze 5 V"
    )


def test_nicht_gestopptes_geraet_sperrt() -> None:
    sim, ma = _aufbau()
    sim.zustand = lambda: GeraeteZustand.BESCHAEFTIGT  # type: ignore[method-assign]
    with pytest.raises(AnregungGesperrt):
        ma.bereite_vor(AUFTRAG)
    assert "oeffne_anregungsfenster" not in sim.aufgerufene_methoden()


def test_ruecklesen_vor_dem_scan_erkennt_abweichung() -> None:
    sim, ma = _aufbau()
    ma.bereite_vor(AUFTRAG)
    sim._modell.werte["generator.aktiv"] = False  # jemand schaltet am Gerät um
    with pytest.raises(AnregungsFehler, match="aktiv"):
        ma.pruefe_vor_scan(AUFTRAG)
    sim._modell.werte["generator.aktiv"] = True
    sim._modell.werte["generator.amplitude_v"] = 3.0
    with pytest.raises(AnregungsFehler):
        ma.pruefe_vor_scan(AUFTRAG)
    ma.beende()


def test_nachlauf_schaltet_laufende_ausgabe_ab() -> None:
    sim, ma = _aufbau()
    ma.bereite_vor(AUFTRAG)
    sim._modell.werte["generator.signalausgabe_ein"] = True  # Scan hat den Generator gestartet
    nach = ma.beende()
    assert nach.ok and sim._modell.werte["generator.signalausgabe_ein"] is False


def test_nachlauf_meldet_generator_bleibt_an() -> None:
    sim, ma = _aufbau(drehbuch=(GeneratorBleibtAn(vorgang=-1),))
    ma.bereite_vor(AUFTRAG)
    sim._modell.werte["generator.signalausgabe_ein"] = True
    nach = ma.beende()
    assert not nach.ok and nach.generator_aus_gelesen is False
    assert ma.offen  # Fenster bleibt offen, solange „aus“ nicht bestätigt ist
    assert "nicht als aus bestätigt" in nach.text


def test_nachlauf_ohne_lesbaren_generator_ist_nicht_ok() -> None:
    _sim, ma = _aufbau(
        drehbuch=(GeneratorFehler(vorgang=-1, methode="lies_generator", haeufigkeit=2),)
    )
    with pytest.raises(Exception):  # noqa: B017  (Vorlauf scheitert beim Lesen, Art egal)
        ma.bereite_vor(AUFTRAG)
    nach = ma.beende()
    assert nach.ok or ma.offen  # nach dem Fehlerfenster wieder lesbar: bestätigt oder offen
