"""R-090 (PL-090 M4): Einstellungen setzen, zurücklesen, vergleichen; Sicherheitsvorgaben.

Alle Tests laufen gegen den Simulator über die Steuerung (Befehl ``setze_einstellungen``).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.einstellungen import EinstellungsErgebnis, gleich
from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.einstellungen import GeraeteStufen
from ldv_automation.geraet.schnittstelle import GeraeteZustand, Messgeraet
from ldv_automation.geraet.simulator import (
    LangsamerAufruf,
    Simulator,
    SimulatorKonfiguration,
)


def _setze(a: Aufbau, soll: Mapping[str, object]) -> EinstellungsErgebnis:
    a.steuerung.setze_einstellungen(soll)
    a.steuerung.schritt()
    ergebnis = a.steuerung.momentaufnahme().einstellungen_ergebnis
    assert ergebnis is not None
    return ergebnis


def _schreibaufrufe(a: Aufbau) -> int:
    return sum(1 for name, _ in a.sim.aufrufe if name == "setze_parameter")


def test_a1_setzen_zuruecklesen_soll_ist_status_je_feld(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    e = _setze(
        a,
        {
            "fft.linien": 800,
            "kanal.2.aktiv": False,
            "mittelung.typ": "Magnitude",
            "kanal.3.fensterfunktion": "Hanning",
            "vibrometer.messbereich": "SIM-Bereich-2",
            "vibrometer.trackingfilter": "SIM-Filter-3",
        },
    )
    assert e.status == "gesetzt" and e.ok and e.geraetezustand == "gestoppt"
    felder = {f.schluessel: f for f in e.felder}
    assert set(felder) == {
        "fft.linien",
        "kanal.2.aktiv",
        "mittelung.typ",
        "kanal.3.fensterfunktion",
        "vibrometer.messbereich",
        "vibrometer.trackingfilter",
    }
    assert all(f.status == "gesetzt" and f.ist == f.soll for f in felder.values())
    assert felder["kanal.2.aktiv"].soll is False and felder["kanal.2.aktiv"].vorher is True
    assert felder["vibrometer.messbereich"].ist == "SIM-Bereich-2"
    # tatsächlich am Gerät (unabhängig zurückgelesen)
    ist = a.sim.lies_parameter(["fft.linien", "kanal.2.aktiv", "vibrometer.messbereich"])
    assert ist == {
        "fft.linien": 800,
        "kanal.2.aktiv": False,
        "vibrometer.messbereich": "SIM-Bereich-2",
    }
    assert e.einstellungsstand is not None and e.einstellungsstand["modus"] == "Fft"
    ereignis = [x for x in a.ereignisse if x.art == "einstellungen"]
    assert len(ereignis) == 1 and ereignis[0].daten["status"] == "gesetzt"
    json.dumps(e.als_dict(), allow_nan=False)  # protokolltauglich


def test_schreibreihenfolge_aus_katalog_modus_der_bandbreite_vor_linien(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    e = _setze(a, {"fft.linien": 1600, "fft.bandbreite_hz": 3125.0, "fft.end_frequenz_hz": 2000.0})
    assert [f.schluessel for f in e.felder] == [
        "fft.bandbreite_hz",
        "fft.linien",
        "fft.end_frequenz_hz",
    ]
    assert e.status == "gesetzt"


def test_a3_nicht_gestoppt_nichts_geschrieben(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    vorher = a.sim.lies_parameter(["fft.linien"])
    e = _setze(a, {"fft.linien": 800})
    assert e.status == "abgelehnt" and e.geraetezustand == "beschaeftigt"
    assert "nicht gestoppt" in (e.meldung or "") and "nichts geschrieben" in (e.meldung or "")
    assert _schreibaufrufe(a) == 0
    assert a.sim.lies_parameter(["fft.linien"]) == vorher
    assert [f.status for f in e.felder] == ["nicht_gesetzt"]


def test_a3_zustand_wird_unmittelbar_vor_dem_schreiben_gelesen(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    _setze(a, {"fft.linien": 400})
    namen = [n for n, _ in a.sim.aufrufe]
    i = max(i for i, n in enumerate(namen) if n == "setze_parameter")
    assert namen[i - 1] == "zustand"


def test_a4_nur_lesen_und_generator_werden_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    e = _setze(a, {"fft.linien": 800, "fft.aufloesung_hz": 1.0})
    assert e.status == "abgelehnt" and "nur Anzeige" in (e.meldung or "")
    assert {f.schluessel: f.status for f in e.felder} == {
        "fft.linien": "nicht_gesetzt",
        "fft.aufloesung_hz": "abgelehnt",
    }
    e = _setze(a, {"kanal.1.fensterparameter": (1.0,)})  # Fenster: Parameter nur Anzeige
    assert e.status == "abgelehnt" and "nur Anzeige" in (e.meldung or "")
    e = _setze(a, {"vibrometer.hochpass": "x"})  # Vibrometer: Rest nur lesen
    assert e.status == "abgelehnt"
    e = _setze(a, {"generator.amplitude_v": 1.0})
    assert e.status == "abgelehnt" and "Generator" in (e.meldung or "")
    e = _setze(a, {"generator.aktiv": True})
    assert e.status == "abgelehnt"
    assert _schreibaufrufe(a) == 0
    assert a.sim.lies_einstellungsstand().generator_aktiv is False


def test_a4_ungueltige_schluessel_und_werte(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    faelle: list[dict[str, object]] = [
        {"gibt.es.nicht": 1},
        {"kanal.9.aktiv": True},  # Kanal 9 existiert nicht (4 Kanäle)
        {"kanal.<i>.aktiv": True},
        {"fft.linien": 801},  # keine Stufe
        {"mittelung.typ": "Quatsch"},
        {"vibrometer.messbereich": "ohne"},
        {"fft.linien": float("nan")},
    ]
    for soll in faelle:
        e = _setze(a, soll)
        assert e.status == "abgelehnt", soll
        assert e.meldung and "nichts geschrieben" in e.meldung
    assert _schreibaufrufe(a) == 0
    assert _setze(a, {}).status == "abgelehnt"


def test_a4_einstellungsfehler_je_feld_teilzustand_wird_gemeldet(tmp_path: Path) -> None:
    """Vibrometerkanal 1: Eingangsbereich nicht unterstützt; die übrigen Felder sind geschrieben."""
    a = aufbau(tmp_path, [])
    e = _setze(a, {"kanal.1.eingangsbereich_v": 10.0, "kanal.2.aktiv": False, "fft.linien": 800})
    assert e.status == "teilweise" and e.teilzustand and not e.ok
    felder = {f.schluessel: f for f in e.felder}
    assert felder["kanal.1.eingangsbereich_v"].status == "fehler"
    assert "keinen Eingangsbereich" in (felder["kanal.1.eingangsbereich_v"].text or "")
    assert felder["kanal.2.aktiv"].status == "gesetzt" and felder["fft.linien"].status == "gesetzt"
    assert "Teilzustand" in (e.meldung or "")
    assert a.sim.lies_parameter(["kanal.2.aktiv", "fft.linien"]) == {
        "kanal.2.aktiv": False,
        "fft.linien": 800,
    }
    ereignis = [x for x in a.ereignisse if x.art == "einstellungen"][-1]
    assert ereignis.daten["status"] == "teilweise"


def test_einrasten_ist_abweichung_und_wird_nicht_verschwiegen(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    e = _setze(a, {"fft.bandbreite_hz": 3125.0, "fft.start_frequenz_hz": 10.0, "fft.linien": 800})
    # Von/Bis folgen der Bandbreite; Soll 10 Hz wird eingerastet oder bleibt: Soll/Ist sichtbar
    felder = {f.schluessel: f for f in e.felder}
    for f in felder.values():
        assert f.status in ("gesetzt", "abweichung")
        assert (f.status == "gesetzt") == gleich(f.soll, f.ist)


def test_stille_aenderung_anderer_felder_wird_gemeldet(tmp_path: Path) -> None:
    """Triggerquelle External fällt in PSV still auf Off (Simulatormodell, O15 2.6)."""
    a = aufbau(tmp_path, [])
    e = _setze(a, {"trigger.quelle": "External"})
    f = e.felder[0]
    assert f.soll == "External" and f.ist != "External" and f.status == "abweichung"
    assert e.status == "abweichung" and not e.ok


def test_still_geaenderte_nicht_angeforderte_felder(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    e = _setze(a, {"fft.bandbreite_hz": 781.25})
    namen = {f.schluessel for f in e.still_geaendert}
    assert "fft.end_frequenz_hz" in namen  # Bis folgt der Bandbreite
    assert all(f.status == "still_geaendert" for f in e.still_geaendert)
    assert e.status == "gesetzt"  # still Geändertes allein ist keine Abweichung des Solls


def test_verweigerung_durch_betriebsart_nichts_geaendert(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], betriebsart="nur_lesen")
    vorher = a.sim.lies_parameter(["fft.linien"])
    e = _setze(a, {"fft.linien": 1600})
    assert e.status == "abgelehnt" and "verweigert" in (e.meldung or "")
    assert a.sim.lies_parameter(["fft.linien"]) == vorher != {"fft.linien": 1600}


def test_psv_dialog_offen_gesperrt_nichts_geschrieben(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    a.sim.dialog_offen = True
    vorher = a.sim.lies_parameter(["fft.linien"])
    e = _setze(a, {"fft.linien": 800})
    assert e.status == "abgelehnt" and "gesperrt" in (e.meldung or "")
    assert a.sim.lies_parameter(["fft.linien"]) == vorher


def test_a2_vorgabe2_kein_schreiben_im_laufenden_durchgang(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte()
    a.steuerung.schritt()
    assert a.steuerung.zustand is DurchgangZustand.LAEUFT
    vorher = _schreibaufrufe(a)
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    e = a.steuerung.momentaufnahme().einstellungen_ergebnis
    assert e is not None and e.status == "abgelehnt"
    assert "Durchgang" in (e.meldung or "") and _schreibaufrufe(a) == vorher


def test_nicht_verbunden_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], verbinden=False)
    e = _setze(a, {"fft.linien": 800})
    assert e.status == "abgelehnt" and "nicht mit dem Gerät verbunden" in (e.meldung or "")
    assert [n for n, _ in a.sim.aufrufe if n != "zustand"] == []


def test_haenger_beim_schreiben_macht_geraet_unklar(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [],
        drehbuch=[LangsamerAufruf(vorgang=-1, methode="setze_parameter", dauer_s=61.0)],
    )
    e = _setze(a, {"fft.linien": 800})
    assert e.status == "fehler" and e.teilzustand and "hängt" in (e.meldung or "")
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert a.steuerung.momentaufnahme().geraet_verloren


class _LangsamerZustand:
    """Hülle um den Simulator: ``zustand`` dauert nach dem Verbinden 61 s (über die Testuhr)."""

    def __init__(self, sim: Simulator) -> None:
        self.sim = sim
        self.uhr: Testuhr | None = None

    def __getattr__(self, name: str) -> object:
        return getattr(self.sim, name)

    def zustand(self) -> GeraeteZustand:
        if self.uhr is not None:
            self.uhr.sleep(61.0)
        return self.sim.zustand()


def test_haenger_beim_zustandslesen_schreibt_nichts(tmp_path: Path) -> None:
    huellen: list[_LangsamerZustand] = []

    def huelle(sim: Simulator) -> Messgeraet:
        huellen.append(_LangsamerZustand(sim))
        return cast("Messgeraet", huellen[0])

    a = aufbau(tmp_path, [], huelle=huelle)
    huellen[0].uhr = a.uhr
    e = _setze(a, {"fft.linien": 1600})
    assert e.status == "fehler" and "hängt" in (e.meldung or "")
    assert _schreibaufrufe(a) == 0
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR


def test_trennen_vergisst_den_stand_fuer_das_messprotokoll(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    _setze(a, {"fft.linien": 800})
    a.steuerung.trenne()
    a.steuerung.schritt()
    a.steuerung.verbinde()
    a.steuerung.schritt()
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    protokoll = next(a.ordner().glob("*.protokoll.json"))
    assert "einstellungen" not in json.loads(protokoll.read_text("utf-8"))


def test_a2_messprotokoll_enthaelt_soll_ist_status_je_feld(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    _setze(a, {"fft.linien": 800, "kanal.2.aktiv": False})
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    protokoll = json.loads(next(a.ordner().glob("*.protokoll.json")).read_text("utf-8"))
    assert protokoll["schema_version"] == 4
    feld = protokoll["einstellungen"]
    assert "überschreiben" in feld["hinweis"]
    zeilen = {z["schluessel"]: z for z in feld["angewendet"]["felder"]}
    assert zeilen["fft.linien"]["soll"] == 800 and zeilen["fft.linien"]["ist"] == 800
    assert zeilen["fft.linien"]["status"] == "gesetzt"
    assert zeilen["kanal.2.aktiv"]["soll"] is False
    assert feld["angewendet"]["status"] == "gesetzt"
    assert feld["angewendet"]["geraetezustand"] == "gestoppt"


def test_messprotokoll_ohne_einstellungen_hat_das_optionale_feld_nicht(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    protokoll = json.loads(next(a.ordner().glob("*.protokoll.json")).read_text("utf-8"))
    assert "einstellungen" not in protokoll


def test_abgelehnte_anfrage_kommt_nicht_ins_messprotokoll(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    _setze(a, {"fft.aufloesung_hz": 1.0})
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    protokoll = json.loads(next(a.ordner().glob("*.protokoll.json")).read_text("utf-8"))
    assert "einstellungen" not in protokoll


def test_gleich_vergleich_regeln() -> None:
    assert gleich(1.0, 1.0 + 1e-12) and not gleich(1.0, 1.0 + 1e-6)
    assert gleich(0.0, 0.0) and not gleich(0.0, 1e-300)
    assert gleich(True, True) and not gleich(True, 1) and not gleich(False, 0)
    assert gleich("a", "a") and not gleich("a", "b")
    assert gleich((1.0, 2.0), (1.0, 2.0)) and not gleich((1.0,), (1.0, 2.0))
    assert gleich(800, 800.0)


def test_haenger_beim_lesen_der_stufen_schreibt_nichts(tmp_path: Path) -> None:
    class _LangsameStufen(_LangsamerZustand):
        def lies_geraetestufen(self) -> GeraeteStufen:
            if self.uhr is not None:
                self.uhr.sleep(61.0)
            return self.sim.lies_geraetestufen()

    huellen: list[_LangsameStufen] = []

    def huelle(sim: Simulator) -> Messgeraet:
        huellen.append(_LangsameStufen(sim))
        return cast("Messgeraet", huellen[0])

    a = aufbau(tmp_path, [], huelle=huelle)
    huellen[0].uhr = a.uhr
    e = _setze(a, {"fft.linien": 1600})
    assert e.status == "fehler" and "hängt" in (e.meldung or "")
    assert _schreibaufrufe(a) == 0
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert a.steuerung.momentaufnahme().geraet_verloren
