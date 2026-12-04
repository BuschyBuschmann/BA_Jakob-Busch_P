"""Vertragstests der Geräteschnittstelle für Einstellungen (PL-090 M3, A4).

Dieselben Tests müssen für jedes :class:`~ldv_automation.geraet.schnittstelle.Messgeraet`
gelten: Simulator und COM-Adapter (gegen den erfundenen COM-Fake ``fake_psv_com``). Jede
Fabrik liefert ein verbundenes Gerät in der angeforderten Betriebsart, ohne Messung, mit
Kanal 1 als Kanal ohne Eingangsbereich (Vibrometerkanal) und mindestens zwei Kanälen.
Die Tests nutzen nur Kanal 1 und 2 und nur Werte, die in beiden Geräten zulässig sind.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.com.adapter import (
    ComBetriebsart,
    ComKonfiguration,
    PsvComGeraet,
)
from ldv_automation.geraet.schnittstelle import (
    EinstellungsFehler,
    GeraeteFehler,
    Messgeraet,
    VerweigertFehler,
)
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "geraet_com"))
fake_psv_com = importlib.import_module("fake_psv_com")  # liegt neben den COM-Tests (Any)

_FILTER_PROGIDS = {
    "Lowpass": "PolyDigitalFilters.DigitalFilterLowpass",
    "Highpass": "PolyDigitalFilters.DigitalFilterHighpass",
    "Bandpass": "PolyDigitalFilters.DigitalFilterBandpass",
    "Notch": "PolyDigitalFilters.DigitalFilterNotch",
    "None": "PolyDigitalFilters.DigitalFilterNone",
}
_FILTER_TYPEN = {p: i for i, p in enumerate(_FILTER_PROGIDS.values())}

Fabrik = Callable[[str], Messgeraet]


def _simulator(betriebsart: str) -> Messgeraet:
    sim = Simulator(
        Testuhr().monotonic,
        betriebsart=betriebsart,
        konfiguration=SimulatorKonfiguration(bandbreite_ausserhalb="fehler"),
    )
    sim.verbinde()
    return sim


def _adapter(betriebsart: str) -> Messgeraet:
    welt = fake_psv_com.Welt()
    fake = fake_psv_com.baue_psv(welt, eingangsbereich_fehler=(1,))
    fake.filter_typen.update(_FILTER_TYPEN)
    geraet = PsvComGeraet(
        fake_psv_com.FakeBindung(fake),
        ComKonfiguration(
            betriebsart=ComBetriebsart(betriebsart if betriebsart != "simulator" else "messen"),
            messdaten_wurzel="/messdaten",
            filter_progids=_FILTER_PROGIDS,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    return geraet


FABRIKEN: dict[str, Fabrik] = {"simulator": _simulator, "adapter": _adapter}


@pytest.fixture(params=list(FABRIKEN))
def geraet(request: pytest.FixtureRequest) -> Messgeraet:
    return FABRIKEN[request.param]("simulator")


def test_vertrag_setzen_und_zuruecklesen(geraet: Messgeraet) -> None:
    geraet.setze_parameter({"mittelung.anzahl": 7, "kanal.2.name": "Ref", "se.modus": "Best"})
    ist = geraet.lies_parameter(["mittelung.anzahl", "kanal.2.name", "se.modus"])
    assert ist == {"mittelung.anzahl": 7, "kanal.2.name": "Ref", "se.modus": "Best"}


def test_vertrag_leere_zuordnung_ist_zulaessig(geraet: Messgeraet) -> None:
    geraet.setze_parameter({})
    assert dict(geraet.lies_parameter([])) == {}


def test_vertrag_unbekannter_schluessel_ist_geraetefehler(geraet: Messgeraet) -> None:
    with pytest.raises(GeraeteFehler):
        geraet.setze_parameter({"gibt.es.nicht": 1})
    with pytest.raises(GeraeteFehler):
        geraet.lies_parameter(["gibt.es.nicht"])


def test_vertrag_nur_lesen_wird_verweigert_und_aendert_nichts(geraet: Messgeraet) -> None:
    vorher = geraet.lies_einstellungsstand()
    with pytest.raises(VerweigertFehler):
        geraet.setze_parameter({"mittelung.anzahl": 9, "allgemein.modus": "Time"})
    assert geraet.lies_einstellungsstand() == vorher


def test_vertrag_generator_ohne_anregungsfenster_wird_verweigert(geraet: Messgeraet) -> None:
    for schluessel, wert in (("generator.amplitude_v", 0.5), ("generator.signalausgabe_ein", True)):
        with pytest.raises(VerweigertFehler):
            geraet.setze_parameter({schluessel: wert})


def test_vertrag_stand_enthaelt_geschriebene_werte(geraet: Messgeraet) -> None:
    geraet.setze_parameter({"trigger.pegel_prozent": 12.5})
    assert geraet.lies_einstellungsstand().gruppen["trigger"]["pegel_prozent"] == 12.5


def test_vertrag_schreiben_in_betriebsart_nur_lesen_verweigert() -> None:
    for name, fabrik in FABRIKEN.items():
        geraet = fabrik("nur_lesen")
        vorher = geraet.lies_parameter(["mittelung.anzahl"])
        with pytest.raises(VerweigertFehler):
            geraet.setze_parameter({"mittelung.anzahl": 5})
        assert geraet.lies_parameter(["mittelung.anzahl"]) == vorher, name


# --- Angleichung Simulator/Adapter (K-M3 a bis e) --------------------------------------


def test_vertrag_a_abhaengigkeitsreihenfolge_unabhaengig_von_der_eingabe(
    geraet: Messgeraet,
) -> None:
    geraet.setze_parameter(
        {"kanal.2.referenzpunkt_index": 2, "kanal.2.referenz": True, "kanal.2.aktiv": True}
    )
    ist = geraet.lies_parameter(
        ["kanal.2.referenzpunkt_index", "kanal.2.referenz", "kanal.2.aktiv"]
    )
    assert ist == {
        "kanal.2.referenzpunkt_index": 2,
        "kanal.2.referenz": True,
        "kanal.2.aktiv": True,
    }


def test_vertrag_b_fft_block_ist_atomar(geraet: Messgeraet) -> None:
    vorher = geraet.lies_parameter(["fft.bandbreite_hz", "fft.linien"])
    linien = 400 if vorher["fft.linien"] != 400 else 800
    with pytest.raises(EinstellungsFehler) as info:
        # 5100 Hz ist in beiden Geräten keine Stufe: Bandbreite scheitert, der Block fällt ganz
        geraet.setze_parameter(
            {"fft.bandbreite_hz": 5100.0, "fft.linien": linien, "kanal.2.name": "N"}
        )
    assert {"fft.bandbreite_hz", "fft.linien"} <= set(info.value.felder)
    assert "kanal.2.name" in info.value.gesetzt
    assert geraet.lies_parameter(["fft.bandbreite_hz", "fft.linien"]) == vorher


def test_vertrag_c_filter_typwechsel_ohne_eckfrequenz_wird_abgelehnt(geraet: Messgeraet) -> None:
    geraet.setze_parameter(
        {
            "kanal.2.filter_eckfrequenz_hz": 123.0,
            "kanal.2.filter_guete": "High",
            "kanal.2.filter_typ": "Highpass",
        }
    )
    assert geraet.lies_parameter(
        ["kanal.2.filter_typ", "kanal.2.filter_guete", "kanal.2.filter_eckfrequenz_hz"]
    ) == {
        "kanal.2.filter_typ": "Highpass",
        "kanal.2.filter_guete": "High",
        "kanal.2.filter_eckfrequenz_hz": 123.0,
    }
    with pytest.raises(EinstellungsFehler):
        geraet.setze_parameter({"kanal.2.filter_typ": "Lowpass", "kanal.2.filter_guete": "Low"})
    ist = geraet.lies_parameter(["kanal.2.filter_typ", "kanal.2.filter_guete"])
    assert ist == {"kanal.2.filter_typ": "Highpass", "kanal.2.filter_guete": "High"}


def test_vertrag_c_bandpass_braucht_aufsteigende_eckfrequenzen(geraet: Messgeraet) -> None:
    with pytest.raises(EinstellungsFehler):
        geraet.setze_parameter(
            {
                "kanal.2.filter_typ": "Bandpass",
                "kanal.2.filter_eckfrequenz_hz": 900.0,
                "kanal.2.filter_eckfrequenz2_hz": 100.0,
            }
        )
    assert geraet.lies_parameter(["kanal.2.filter_typ"])["kanal.2.filter_typ"] != "Bandpass"


def test_vertrag_d_generator_ist_ohne_anregungsfenster_nicht_lesbar(geraet: Messgeraet) -> None:
    with pytest.raises(GeraeteFehler):
        geraet.lies_parameter(["generator.amplitude_v"])


def test_vertrag_e_verweigerung_ist_verweigertfehler_kein_feldfehler(geraet: Messgeraet) -> None:
    for parameter in ({"kanal.2.einheit": "m"}, {"generator.offset_v": 0.1}):
        with pytest.raises(VerweigertFehler):
            geraet.setze_parameter(parameter)


def test_vertrag_fehler_je_feld_die_uebrigen_werden_geschrieben(geraet: Messgeraet) -> None:
    with pytest.raises(EinstellungsFehler) as info:
        geraet.setze_parameter({"kanal.1.eingangsbereich_v": 2.0, "kanal.2.name": "Ref"})
    assert list(info.value.felder) == ["kanal.1.eingangsbereich_v"]
    assert info.value.gesetzt == ("kanal.2.name",)
    assert geraet.lies_parameter(["kanal.2.name"])["kanal.2.name"] == "Ref"


# --- K-M2b: Schreibreihenfolge, Sperre, Frequenzbereich, Filtertyp None --------------------

_FFT = ["fft.bandbreite_hz", "fft.linien", "fft.start_frequenz_hz", "fft.end_frequenz_hz"]


def _eigene_messung_starten(geraet: Messgeraet, tmp_path: Path) -> None:
    """Versetzt das Gerät in "eigene Messung aktiv" (jeweils auf dem Weg der Implementierung)."""
    if isinstance(geraet, PsvComGeraet):
        geraet._kontext.eigene_messung_aktiv = True  # wie in den Adaptertests
        return
    pfad = tmp_path / "a.set"
    pfad.write_bytes(b"x")
    geraet.setze_messfreigabe(True)
    geraet.lade_einstellungen(str(pfad))
    geraet.starte_scan(str(tmp_path / "m.svd"))


def test_vertrag_fft_schreibreihenfolge_unabhaengig_von_der_eingabe(geraet: Messgeraet) -> None:
    geraet.setze_parameter(
        {
            "fft.end_frequenz_hz": 2000.0,
            "fft.start_frequenz_hz": 100.0,
            "fft.linien": 800,
            "fft.bandbreite_hz": 5000.0,
        }
    )
    assert geraet.lies_parameter(_FFT) == {
        "fft.bandbreite_hz": 5000.0,
        "fft.linien": 800,
        "fft.start_frequenz_hz": 100.0,
        "fft.end_frequenz_hz": 2000.0,
    }


def test_vertrag_sperre_bei_eigener_messung_ist_verweigert_und_schreibt_nichts(
    geraet: Messgeraet, tmp_path: Path
) -> None:
    _eigene_messung_starten(geraet, tmp_path)
    vorher = geraet.lies_parameter(["mittelung.anzahl", "kanal.2.name"])
    with pytest.raises(VerweigertFehler) as info:
        geraet.setze_parameter({"mittelung.anzahl": 9, "kanal.2.name": "X"})
    assert not isinstance(info.value, EinstellungsFehler)
    assert geraet.lies_parameter(["mittelung.anzahl", "kanal.2.name"]) == vorher


def test_vertrag_frequenzbereich_wird_geprueft_und_nichts_uebernommen(geraet: Messgeraet) -> None:
    vorher = geraet.lies_parameter(_FFT)
    for parameter in (
        {"fft.start_frequenz_hz": 3000.0, "fft.end_frequenz_hz": 2000.0},
        {"fft.bandbreite_hz": 5000.0, "fft.linien": 800, "fft.end_frequenz_hz": 6000.0},
    ):
        with pytest.raises(EinstellungsFehler) as info:
            geraet.setze_parameter(parameter)
        assert set(parameter) <= set(info.value.felder)
        assert not set(parameter) & set(info.value.gesetzt)
        assert geraet.lies_parameter(_FFT) == vorher


def test_vertrag_filter_none_auf_typ_braucht_angegebene_guete(geraet: Messgeraet) -> None:
    geraet.setze_parameter(
        {
            "kanal.2.filter_typ": "Lowpass",
            "kanal.2.filter_guete": "High",
            "kanal.2.filter_eckfrequenz_hz": 100.0,
        }
    )
    geraet.setze_parameter({"kanal.2.filter_typ": "None"})
    with pytest.raises(GeraeteFehler):  # Güte ist nach Typ None nicht anwendbar
        geraet.lies_parameter(["kanal.2.filter_guete"])
    with pytest.raises(EinstellungsFehler):
        geraet.setze_parameter(
            {"kanal.2.filter_typ": "Highpass", "kanal.2.filter_eckfrequenz_hz": 200.0}
        )
    assert geraet.lies_parameter(["kanal.2.filter_typ"]) == {"kanal.2.filter_typ": "None"}
    geraet.setze_parameter(
        {
            "kanal.2.filter_typ": "Highpass",
            "kanal.2.filter_guete": "Low",
            "kanal.2.filter_eckfrequenz_hz": 200.0,
        }
    )
    assert geraet.lies_parameter(["kanal.2.filter_guete"]) == {"kanal.2.filter_guete": "Low"}


def test_vertrag_abhaengigkeit_wirkt_unabhaengig_von_der_eingabereihenfolge(
    geraet: Messgeraet,
) -> None:
    # Bereichsanpassung braucht das automatische Nachmessen; Eingabe absichtlich verkehrt
    geraet.setze_parameter(
        {"allgemein.auto_nachmessen_bereich": True, "allgemein.auto_nachmessen": True}
    )
    assert geraet.lies_parameter(
        ["allgemein.auto_nachmessen", "allgemein.auto_nachmessen_bereich"]
    ) == {
        "allgemein.auto_nachmessen": True,
        "allgemein.auto_nachmessen_bereich": True,
    }
