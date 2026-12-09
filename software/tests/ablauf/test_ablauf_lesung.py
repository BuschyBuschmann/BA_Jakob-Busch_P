"""M4b Schritt 2: ``lies_einstellungen`` und ``EinstellungsLesung`` (PL-090b), Simulator."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from ldv_automation.ablauf.einstellungen import (
    EinstellungsLesung,
    gleich,
    lesbare_schluessel,
    lies_einstellungen,
)
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG, GeraeteStufen
from ldv_automation.domaene.parameter import ParameterWert
from ldv_automation.geraet.schnittstelle import GeraeteFehler, ZeitlimitFehler
from ldv_automation.geraet.simulator import Simulator


class _OhneStufen(Simulator):
    def lies_geraetestufen(self) -> GeraeteStufen:
        raise GeraeteFehler("Stufen nicht lesbar (Test)", methode="lies_geraetestufen")


class _NullKanaele(Simulator):
    def lies_geraetestufen(self) -> GeraeteStufen:
        return replace(super().lies_geraetestufen(), kanal_anzahl=0)


class _GesamtFehler(Simulator):
    def lies_parameter(self, schluessel):  # type: ignore[no-untyped-def]
        raise GeraeteFehler("Lesen kaputt (Test)", methode="lies_parameter")


class _ZustandFehler(Simulator):
    kaputt = False

    def zustand(self):  # type: ignore[no-untyped-def]
        if self.kaputt:
            raise GeraeteFehler("Zustand kaputt (Test)", methode="zustand")
        return super().zustand()


def _lies(sim: Simulator, anfrage: int = 7) -> EinstellungsLesung:
    uhr = Testuhr()
    return lies_einstellungen(
        sim,
        aufruf=lambda _name, f: f(),
        jetzt=uhr.jetzt,
        anfrage=anfrage,
        katalog=EINSTELLUNGSKATALOG,
    )


def _sim(cls: type[Simulator] = Simulator) -> Simulator:
    sim = cls(Testuhr().monotonic, betriebsart="simulator")
    sim.verbinde()
    return sim


def test_normalfall_werte_gleich_simulatorzustand() -> None:
    sim = _sim()
    sim.setze_parameter({"fft.linien": 800, "kanal.2.aktiv": False, "mittelung.anzahl": 5})
    lesung = _lies(sim)
    assert lesung.ok and lesung.meldung is None and lesung.anfrage == 7
    assert lesung.geraetezustand == "gestoppt"
    assert lesung.werte["fft.linien"] == 800 and lesung.werte["kanal.2.aktiv"] is False
    assert lesung.werte["mittelung.anzahl"] == 5
    # unabhängiges Orakel: jedes Feld einzeln vom Simulator (exakt bei Int/Bool/Enum, rel. 1e-9
    # bei Float wie gleich())
    for k, v in lesung.werte.items():
        ist: ParameterWert = sim.lies_parameter([k])[k]
        assert gleich(ist, v), k
    json.dumps(lesung.als_dict(), allow_nan=False)  # ereignistauglich
    assert "Einstellungen gelesen" in lesung.text()


def test_invariante_werte_und_nicht_lesbar_decken_lesbare_schluessel_ab() -> None:
    sim = _sim()
    lesung = _lies(sim)
    assert lesung.stufen is not None
    schluessel, _ = lesbare_schluessel(EINSTELLUNGSKATALOG, lesung.stufen)
    assert set(lesung.werte) | set(lesung.nicht_lesbar) == set(schluessel)
    assert not set(lesung.werte) & set(lesung.nicht_lesbar)
    # nicht lesbar: Kanalfehler des Simulators (InputRange am Vibrometerkanal) mit Grund, ok bleibt
    assert lesung.nicht_lesbar["kanal.1.eingangsbereich_v"]
    assert lesung.ok
    # Generatorfelder werden nicht gelesen
    assert not any(k.startswith("generator.") for k in {*lesung.werte, *lesung.nicht_lesbar})


def test_stufen_nicht_lesbar_ist_nicht_ok() -> None:
    lesung = _lies(_sim(_OhneStufen))
    assert not lesung.ok and lesung.stufen is None and not lesung.werte
    assert "Gerätestufen nicht lesbar" in (lesung.meldung or "")
    assert "Stufen nicht lesbar (Test)" in (lesung.meldung or "")
    json.dumps(lesung.als_dict(), allow_nan=False)
    assert "nicht gelesen" in lesung.text()


def test_gesamtstand_nicht_lesbar_ist_nicht_ok_mit_grund() -> None:
    lesung = _lies(_sim(_GesamtFehler))
    assert not lesung.ok and not lesung.werte and lesung.stufen is not None
    assert "Gesamtstand nicht lesbar" in (lesung.meldung or "")
    assert "Lesen kaputt (Test)" in (lesung.meldung or "")
    assert lesung.nicht_lesbar  # jedes Feld mit Grund


def test_null_kanaele_liest_nur_kanalunabhaengige_felder() -> None:
    lesung = _lies(_sim(_NullKanaele))
    assert lesung.ok and lesung.stufen is not None and lesung.stufen.kanal_anzahl == 0
    assert lesung.werte
    assert not any(k.startswith("kanal.") for k in {*lesung.werte, *lesung.nicht_lesbar})


def test_zustand_nicht_lesbar_blockiert_nicht() -> None:
    sim = _sim(_ZustandFehler)
    assert isinstance(sim, _ZustandFehler)
    sim.kaputt = True
    lesung = _lies(sim)
    assert lesung.ok and lesung.geraetezustand is None and lesung.werte


@pytest.mark.parametrize("methode", ["lies_geraetestufen", "lies_parameter", "zustand"])
def test_haenger_wird_nicht_gefangen(methode: str) -> None:
    sim = _sim()
    uhr = Testuhr()

    def aufruf(name, f):  # type: ignore[no-untyped-def]
        if name == methode:
            raise ZeitlimitFehler(f"{name} haengt (Test)", methode=name)
        return f()

    with pytest.raises(ZeitlimitFehler):
        lies_einstellungen(sim, aufruf=aufruf, jetzt=uhr.jetzt)


def test_lesen_schreibt_nichts() -> None:
    sim = _sim()
    _lies(sim)
    assert not [n for n, _ in sim.aufrufe if n in {"setze_parameter", "lade_einstellungen"}]


def test_fehlende_schluessel_werden_defensiv_mit_grund_aufgefuellt() -> None:
    """Schlüssel ohne Wert und ohne Fehler des Geräts gelten als nicht lesbar."""

    class _Luecke(Simulator):
        def lies_parameter(self, schluessel):  # type: ignore[no-untyped-def]
            rest = [k for k in schluessel if k != "fft.linien"]
            return super().lies_parameter(rest)

    sim = _sim(_Luecke)
    lesung = _lies(sim)
    assert "fft.linien" not in lesung.werte
    assert lesung.nicht_lesbar["fft.linien"] == "Gerät lieferte keinen Wert"
    assert lesung.stufen is not None
    schluessel, _ = lesbare_schluessel(EINSTELLUNGSKATALOG, lesung.stufen)
    assert set(lesung.werte) | set(lesung.nicht_lesbar) == set(schluessel)
    assert lesung.ok
