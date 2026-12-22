"""Simulator: alle Einstellungen des Katalogs (PL-090 M3, R-090).

Die Erwartungswerte sind handrechenbar (z. B. Auflösung = Bandbreite / Linien) oder folgen
den im Simulator dokumentierten Regeln. Zahlenwerte des Simulators sind Platzhalter, keine
Gerätewerte; deshalb vergleichen die Tests nur gegen Regeln, nie gegen echte PSV-Daten.
Gleitkommavergleiche: ``pytest.approx`` bzw. ``stimmt_ueberein`` (rel. 1e-9, nur gegen
Darstellungsrauschen; die Rechenwege sind exakt).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene import ParameterWert
from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    EinstellungsSpec,
    EinstellungsWert,
)
from ldv_automation.geraet.schnittstelle import (
    AbweichungFehler,
    EinstellungsFehler,
    GeneratorSoll,
    GeraeteFehler,
    GeraetNichtBereitFehler,
    VerweigertFehler,
)
from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration

EINGANGSBEREICH = "Der Kanal unterstützt keinen Eingangsbereich."


def _sim(betriebsart: str = "simulator", **konf: object) -> Simulator:
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic,
        betriebsart=betriebsart,
        konfiguration=SimulatorKonfiguration(**konf),  # type: ignore[arg-type]
    )
    sim.verbinde()
    return sim


def _lies(sim: Simulator, schluessel: str) -> object:
    return sim.lies_parameter([schluessel])[schluessel]


def _beispielwert(sim: Simulator, spec: EinstellungsSpec, ist: object) -> EinstellungsWert:
    """Ein zulässiger Wert, der sich vom Ausgangswert unterscheidet."""
    stufen = sim.geraete_stufen()
    fest: dict[str, EinstellungsWert] = {
        "fft.bandbreite_hz": 6250.0,
        "fft.linien": 400,
        "fft.start_frequenz_hz": 100.0,
        "fft.end_frequenz_hz": 2000.0,
        "fft.ueberlappung_prozent": 50.0,
        "mittelung.anzahl": 7,
        "trigger.quelle": "Internal",  # External fällt still auf Aus (eigener Test)
        "trigger.analog_quellkanal": 2,
        "trigger.vortrigger_prozent": -10.0,
        "kanal.<i>.referenzpunkt_index": 2,
        "kanal.<i>.kurzname": "AB",
        "kanal.<i>.filter_typ": "Bandpass",
        "kanal.<i>.filter_eckfrequenz_hz": 100.0,
        "kanal.<i>.filter_eckfrequenz2_hz": 200.0,
        "vibrometer.messbereich": (stufen.messbereiche or ())[1],
        "vibrometer.trackingfilter": (stufen.trackingfilter or ())[1],
    }
    if spec.schluessel in fest:
        return fest[spec.schluessel]
    if spec.typ == "bool":
        return ist is not True
    if spec.typ == "enum":
        return next(w.name for w in spec.werte if w.name != ist)
    if spec.typ == "text":
        return "Neu"
    assert isinstance(ist, int | float)
    return ist + 1 if spec.typ == "int" else float(ist) + 1.0


def _alle_schreibbaren(sim: Simulator) -> dict[str, EinstellungsWert]:
    """Beispielwerte für jedes schreibbare Katalogfeld (Kanal 1 ohne Eingangsbereich)."""
    ergebnis: dict[str, EinstellungsWert] = {}
    for spec in EINSTELLUNGSKATALOG:
        if spec.schreibbarkeit != "schreibbar":
            continue
        for kanal in range(1, 5) if spec.kanalbezogen else (None,):
            if spec.schluessel == "kanal.<i>.eingangsbereich_v" and kanal == 1:
                continue
            schluessel = spec.schluessel_fuer(kanal)
            try:
                ist = _lies(sim, schluessel)
            except GeraeteFehler as exc:
                assert "nicht anwendbar" in str(exc)  # Filter-Güte/-Eckfrequenz bei Typ None
                ist = 0.0
            ergebnis[schluessel] = _beispielwert(sim, spec, ist)
    return ergebnis


# --- A1 / A5: Setzen und Zurücklesen --------------------------------------------------------


def test_a1_jedes_schreibbare_katalogfeld_setzen_und_zuruecklesen() -> None:
    sim = _sim()
    soll = _alle_schreibbaren(sim)
    anzahl_vorlagen = sum(1 for s in EINSTELLUNGSKATALOG if s.schreibbarkeit == "schreibbar")
    assert anzahl_vorlagen == 40  # Katalog 78 Einträge; Änderung am Katalog fällt hier auf
    assert {k.split(".", 2)[-1] if k.startswith("kanal.") else k for k in soll} >= {
        "aktiv",
        "fft.linien",
        "trigger.quelle",
        "vibrometer.trackingfilter",
    }
    # Absichtlich nicht vorsortiert (umgekehrt): der Simulator ordnet selbst nach Abhängigkeiten.
    sim.setze_parameter(cast("Mapping[str, ParameterWert]", dict(reversed(list(soll.items())))))
    ist = sim.lies_parameter(list(soll))
    for schluessel, wert in soll.items():
        spec, _ = EINSTELLUNGSKATALOG.loese(schluessel, sim.geraete_stufen())
        assert spec.stimmt_ueberein(wert, ist[schluessel]), (schluessel, wert, ist[schluessel])


def test_a1_werte_erscheinen_im_einstellungsstand() -> None:
    sim = _sim()
    sim.setze_parameter({"trigger.pegel_prozent": 12.5, "kanal.2.name": "Ref", "se.modus": "Best"})
    g = sim.lies_einstellungsstand().gruppen
    assert g["trigger"]["pegel_prozent"] == 12.5
    assert g["kanaele"]["kanal.2.name"] == "Ref"
    assert g["se"]["modus"] == "Best"
    assert g["kanaele"]["anzahl"] == 4


def test_a5_stufen_und_kanalanzahl_kommen_aus_dem_simulator() -> None:
    sim = _sim(kanal_anzahl=2, messbereiche=("A", "B"), trackingfilter=("T",))
    stufen = sim.geraete_stufen()
    assert stufen.kanal_anzahl == 2
    assert stufen.messbereiche == ("A", "B") and stufen.trackingfilter == ("T",)
    assert stufen.bandbreiten_hz == tuple(sim.konfiguration.bandbreiten_hz)
    assert stufen.linien == tuple(sim.konfiguration.linien)
    # Der Katalog prüft mit genau diesen Listen; der Simulator akzeptiert sie.
    gepruefte = EINSTELLUNGSKATALOG.pruefe(
        {"vibrometer.messbereich": "B", "kanal.2.aktiv": False}, stufen
    )
    sim.setze_parameter(cast("Mapping[str, ParameterWert]", gepruefte))
    assert _lies(sim, "vibrometer.messbereich") == "B"
    with pytest.raises(GeraeteFehler, match="Kanal 3"):
        sim.setze_parameter({"kanal.3.aktiv": True})  # nur zwei Kanäle
    with pytest.raises(GeraeteFehler, match="keine vom Gerät gemeldete Stufe"):
        sim.setze_parameter({"vibrometer.trackingfilter": "gibt es nicht"})


def test_standardstand_deckt_jedes_lesbare_katalogfeld_ab() -> None:
    sim = _sim()
    for spec in EINSTELLUNGSKATALOG:
        for kanal in range(1, 5) if spec.kanalbezogen else (None,):
            schluessel = spec.schluessel_fuer(kanal)
            if not spec.lesbar:
                with pytest.raises(GeraeteFehler, match="nicht lesbar"):
                    _lies(sim, schluessel)
            elif schluessel == "kanal.1.eingangsbereich_v":
                with pytest.raises(GeraeteFehler, match="Eingangsbereich"):
                    _lies(sim, schluessel)
            elif spec.schluessel in (
                "kanal.<i>.filter_guete",
                "kanal.<i>.filter_eckfrequenz_hz",
                "kanal.<i>.filter_eckfrequenz2_hz",
            ):
                with pytest.raises(GeraeteFehler, match="nicht anwendbar"):
                    _lies(sim, schluessel)  # Standardfilter ist Typ None
            elif spec.com_gruppe == "generator":
                with pytest.raises(GeraeteFehler, match="Anregungsfenster"):
                    _lies(sim, schluessel)  # wie der Adapter: Generator nur im Fenster lesbar
            else:
                assert _lies(sim, schluessel) is not None, schluessel


def test_abgeleitete_felder_handrechenbar() -> None:
    sim = _sim()  # Bandbreite 3125 Hz, 800 Linien, Faktor 2,56 (Platzhalter)
    assert _lies(sim, "fft.aufloesung_hz") == pytest.approx(3125.0 / 800)  # 3,90625 Hz
    assert _lies(sim, "fft.messzeit_s") == pytest.approx(0.256)  # 1 / 3,90625 Hz
    assert _lies(sim, "fft.abtastfrequenz_hz") == pytest.approx(8000.0)  # 2,56 * 3125 Hz
    sim.setze_parameter({"fft.bandbreite_hz": 6250.0})
    assert _lies(sim, "fft.aufloesung_hz") == pytest.approx(6250.0 / 800)


# --- A3: Verweigerung -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "schluessel",
    [
        s.schluessel_fuer(1 if s.kanalbezogen else None)
        for s in EINSTELLUNGSKATALOG
        if s.schreibbarkeit == "nur_lesen"
    ],
)
def test_a3_nur_lesen_felder_verweigern_schreiben(schluessel: str) -> None:
    sim = _sim()
    vorher = sim.lies_einstellungsstand()
    with pytest.raises(VerweigertFehler, match="nur Anzeige"):
        sim.setze_parameter({schluessel: 1})
    assert sim.lies_einstellungsstand() == vorher


def test_verweigerung_wirkt_vor_jeder_aenderung() -> None:
    sim = _sim()
    with pytest.raises(VerweigertFehler):
        sim.setze_parameter({"mittelung.anzahl": 9, "allgemein.modus": "Time"})
    assert _lies(sim, "mittelung.anzahl") == 3  # nichts geschrieben


def test_a3_generator_ohne_anregungsfenster_verweigert() -> None:
    sim = _sim()
    assert sim.anregungsfenster is False
    for schluessel, wert in (
        ("generator.amplitude_v", 0.5),
        ("generator.signalausgabe_ein", True),
        ("generator.aktiv", True),
        ("generator.signalform", "Sine"),
    ):
        with pytest.raises(VerweigertFehler, match="Anregungsfenster"):
            sim.setze_parameter({schluessel: wert})
    assert sim.lies_einstellungsstand().generator_amplitude_v == 0.0
    assert sim.generator_ausgabe_ein is False


def test_generator_im_anregungsfenster_ist_simulatormodell() -> None:
    """Generator-Felder schreibt nur ``schreibe_generator`` im Fenster (Grenze, Freigabe wie im
    Adapter); ``setze_parameter`` bleibt auch im offenen Fenster verweigert."""
    sim = _sim(generatoren_an=False)
    sim.oeffne_anregungsfenster(5.0)
    assert sim.anregungsfenster is True
    for schluessel, wert in (("generator.amplitude_v", 0.5), ("generator.signalausgabe_ein", True)):
        with pytest.raises(VerweigertFehler, match="Anregungsfenster"):
            sim.setze_parameter({schluessel: wert})
    sim.schreibe_generator(GeneratorSoll(amplitude_v=0.5, offset_v=0.1, signalform="Sine"))
    sim.schalte_signalausgabe(True)
    assert sim.generator_ausgabe_ein is True
    assert _lies(sim, "generator.signalform") == "Sine"
    assert _lies(sim, "generator.amplitude_v") == 0.5
    stand = sim.lies_einstellungsstand()
    assert stand.generator_amplitude_v == 0.5
    assert stand.gruppen["generator"]["generatoren_an"] is True
    sim.schalte_signalausgabe(False)
    sim.schliesse_anregungsfenster()
    assert sim.anregungsfenster is False
    with pytest.raises(VerweigertFehler):
        sim.setze_parameter({"generator.signalausgabe_ein": False})


def test_anregungsfenster_ist_nur_lesbar() -> None:
    sim = _sim()
    with pytest.raises(AttributeError):
        sim.anregungsfenster = True  # type: ignore[misc]


def test_generator_amplitude_ungueltig_wird_verweigert() -> None:
    sim = _sim()
    sim.oeffne_anregungsfenster(5.0)
    for ungueltig in (0.0, float("nan"), -1.0):
        with pytest.raises(VerweigertFehler):
            sim.schreibe_generator(GeneratorSoll(amplitude_v=ungueltig))


# --- A2: stille Änderungen, Einrasten, Kanalfehler, Sperre ----------------------------------


def test_a2_trigger_faellt_still_auf_aus_und_ist_abschaltbar() -> None:
    sim = _sim()
    sim.setze_parameter({"trigger.quelle": "External"})  # kein Fehler
    assert _lies(sim, "trigger.quelle") == "Off"
    sim.setze_parameter({"trigger.quelle": "Analog"})
    assert _lies(sim, "trigger.quelle") == "Analog"
    ohne = _sim(stille_aenderungen=False)
    ohne.setze_parameter({"trigger.quelle": "External"})
    assert _lies(ohne, "trigger.quelle") == "External"
    andere = _sim(trigger_still_aus_quellen=("Analog",))
    andere.setze_parameter({"trigger.quelle": "Analog"})
    assert _lies(andere, "trigger.quelle") == "Off"


def test_a2_iepe_schaltet_kopplung_auf_ac() -> None:
    sim = _sim()
    sim.setze_parameter({"kanal.2.kopplung": "DC"})
    sim.setze_parameter({"kanal.2.iepe": True})
    assert _lies(sim, "kanal.2.kopplung") == "AC"
    assert _lies(sim, "kanal.3.kopplung") == "AC"  # andere Kanäle unberührt (Standard AC)
    sim.setze_parameter({"kanal.3.kopplung": "DC"})
    sim.setze_parameter({"kanal.2.iepe": True})
    assert _lies(sim, "kanal.3.kopplung") == "DC"
    ohne = _sim(stille_aenderungen=False)
    ohne.setze_parameter({"kanal.2.kopplung": "DC", "kanal.2.iepe": True})
    assert _lies(ohne, "kanal.2.kopplung") == "DC"


def test_a2_offset_wird_still_begrenzt_und_ist_abschaltbar() -> None:
    # Modell: Amplitude + |Offset| <= offset_summe_max_v (hier 5 V, kleiner als die Grenze 10 V,
    # die Obergrenze gilt auch im Simulator). Der PSV ändert den Offset still; das Rücklesen
    # deckt es auf und gibt die Ausgabe nicht frei.
    sim = _sim(offset_summe_max_v=5.0)
    sim.oeffne_anregungsfenster(10.0)
    with pytest.raises(AbweichungFehler):
        sim.schreibe_generator(GeneratorSoll(amplitude_v=4.0, offset_v=2.5))
    assert _lies(sim, "generator.offset_v") == pytest.approx(1.0)
    with pytest.raises(VerweigertFehler):  # keine Freigabe nach der Abweichung
        sim.schalte_signalausgabe(True)
    sim.schreibe_generator(GeneratorSoll(amplitude_v=4.0, offset_v=0.5))  # innerhalb: unverändert
    assert _lies(sim, "generator.offset_v") == 0.5
    for ohne in (_sim(stille_aenderungen=False), _sim(offset_summe_max_v=None)):
        ohne.oeffne_anregungsfenster(10.0)
        ohne.schreibe_generator(GeneratorSoll(amplitude_v=4.0, offset_v=2.5))
        assert _lies(ohne, "generator.offset_v") == 2.5


def test_a2_einrasten_von_bandbreite_und_linien_konfigurierbar() -> None:
    sim = _sim()
    sim.setze_parameter({"fft.linien": 500, "fft.bandbreite_hz": 5200.0})
    assert _lies(sim, "fft.linien") == 400  # 500: Abstand 100 zu 400, 300 zu 800
    assert _lies(sim, "fft.bandbreite_hz") == 5000.0  # nächste Stufe
    ignorieren = _sim(linien_ausserhalb="ignorieren")
    ignorieren.setze_parameter({"fft.linien": 500})
    assert _lies(ignorieren, "fft.linien") == 800  # still unverändert
    fehler = _sim(linien_ausserhalb="fehler")
    with pytest.raises(GeraeteFehler, match="Linien"):
        fehler.setze_parameter({"fft.linien": 500})
    assert _lies(fehler, "fft.linien") == 800


def test_einrasten_der_linien_waehlt_naechste_stufe() -> None:
    sim = _sim()
    sim.setze_parameter({"fft.linien": 300})  # Stufen 200 und 400: gleicher Abstand 100 -> 400
    assert _lies(sim, "fft.linien") == 400
    sim.setze_parameter({"fft.linien": 230})  # 30 zu 200, 170 zu 400 -> 200
    assert _lies(sim, "fft.linien") == 200


def test_a2_kanalfehler_eingangsbereich_je_feld() -> None:
    sim = _sim()
    with pytest.raises(GeraeteFehler, match="keinen Eingangsbereich"):
        sim.setze_parameter({"kanal.1.eingangsbereich_v": 2.0})
    with pytest.raises(GeraeteFehler, match="keinen Eingangsbereich"):
        _lies(sim, "kanal.1.eingangsbereich_v")
    sim.setze_parameter({"kanal.2.eingangsbereich_v": 2.0})  # anderer Kanal: geht
    assert _lies(sim, "kanal.2.eingangsbereich_v") == 2.0
    k = sim.lies_einstellungsstand().gruppen["kanaele"]
    assert k["kanal.1.eingangsbereich_v"] is None
    assert k["kanal.1.eingangsbereich_v__fehler"] == EINGANGSBEREICH
    assert k["kanal.2.eingangsbereich_v"] == 2.0
    # abgeschaltet bzw. anderer Vibrometerkanal
    aus = _sim(kanalfehler=False)
    aus.setze_parameter({"kanal.1.eingangsbereich_v": 2.0})
    assert _lies(aus, "kanal.1.eingangsbereich_v") == 2.0
    anders = _sim(vibrometerkanaele=(3,))
    anders.setze_parameter({"kanal.1.eingangsbereich_v": 2.0})
    with pytest.raises(GeraeteFehler, match="keinen Eingangsbereich"):
        anders.setze_parameter({"kanal.3.eingangsbereich_v": 2.0})


def test_fehler_je_feld_die_uebrigen_felder_werden_trotzdem_geschrieben() -> None:
    sim = _sim()
    with pytest.raises(EinstellungsFehler) as info:
        sim.setze_parameter(
            {"kanal.2.name": "vorher", "kanal.1.eingangsbereich_v": 2.0, "kanal.2.kurzname": "n"}
        )
    assert list(info.value.felder) == ["kanal.1.eingangsbereich_v"]
    assert EINGANGSBEREICH in info.value.felder["kanal.1.eingangsbereich_v"]
    assert info.value.gesetzt == ("kanal.2.name", "kanal.2.kurzname")
    assert _lies(sim, "kanal.2.name") == "vorher"
    assert _lies(sim, "kanal.2.kurzname") == "n"  # nach dem Fehler weitergeschrieben


def test_lesefehler_je_feld_liefert_lesbare_werte_mit() -> None:
    sim = _sim()
    with pytest.raises(EinstellungsFehler) as info:
        sim.lies_parameter(["kanal.2.name", "kanal.1.eingangsbereich_v", "kanal.2.invertiert"])
    assert set(info.value.felder) == {"kanal.1.eingangsbereich_v", "kanal.2.invertiert"}
    assert info.value.werte == {"kanal.2.name": "Kanal 2"}


def test_fft_fehler_meldet_alle_fft_felder_und_schreibt_den_rest() -> None:
    sim = _sim()
    with pytest.raises(EinstellungsFehler) as info:
        sim.setze_parameter(
            {
                "fft.bandbreite_hz": 6250.0,
                "kanal.2.name": "N",
                "fft.end_frequenz_hz": 9000.0,
            }
        )
    assert set(info.value.felder) == {"fft.bandbreite_hz", "fft.end_frequenz_hz"}
    assert info.value.gesetzt == ("kanal.2.name",)
    assert _lies(sim, "fft.bandbreite_hz") == 3125.0 and _lies(sim, "kanal.2.name") == "N"


def test_speckle_tracking_braucht_se_am_vibrometerkanal() -> None:
    sim = _sim()
    with pytest.raises(GeraeteFehler, match="SE am Vibrometerkanal"):
        sim.setze_parameter({"se.speckle_tracking": True})
    sim.setze_parameter({"kanal.2.se_aktiv": True})  # Kanal 2 ist kein Vibrometerkanal
    with pytest.raises(GeraeteFehler, match="SE am Vibrometerkanal"):
        sim.setze_parameter({"se.speckle_tracking": True})
    sim.setze_parameter({"kanal.1.se_aktiv": True, "se.speckle_tracking": True})
    assert _lies(sim, "se.speckle_tracking") is True
    _sim(kanalfehler=False).setze_parameter({"se.speckle_tracking": True})


def test_auto_nachmessen_abhaengigkeiten() -> None:
    sim = _sim()
    with pytest.raises(GeraeteFehler, match="braucht automatisches Nachmessen"):
        sim.setze_parameter({"allgemein.auto_nachmessen_bereich": True})
    sim.setze_parameter(
        {"allgemein.auto_nachmessen": True, "allgemein.auto_nachmessen_bereich": True}
    )
    nein = _sim(auto_nachmessen_moeglich=False)
    assert _lies(nein, "allgemein.auto_nachmessen_moeglich") is False
    with pytest.raises(GeraeteFehler, match="nicht möglich"):
        nein.setze_parameter({"allgemein.auto_nachmessen": True})


def test_digitalfilter_wie_der_adapter() -> None:
    sim = _sim()
    with pytest.raises(EinstellungsFehler, match="weder Güte noch Eckfrequenz"):
        sim.setze_parameter({"kanal.2.filter_eckfrequenz_hz": 500.0})  # Typ None
    # Typwechsel ohne Eckfrequenz wird abgelehnt, die Güte bleibt unverändert
    with pytest.raises(EinstellungsFehler, match="Eckfrequenz fehlt") as info:
        sim.setze_parameter({"kanal.2.filter_typ": "Lowpass", "kanal.2.filter_guete": "High"})
    assert set(info.value.felder) == {"kanal.2.filter_typ", "kanal.2.filter_guete"}
    assert _lies(sim, "kanal.2.filter_typ") == "None"
    with pytest.raises(GeraeteFehler, match="nicht anwendbar"):
        _lies(sim, "kanal.2.filter_guete")  # nach Typ None ist die Güte nicht anwendbar
    # Wechsel von None auf einen Typ verlangt die Güte (kein stilles Übernehmen)
    with pytest.raises(EinstellungsFehler, match="Güte fehlt"):
        sim.setze_parameter({"kanal.2.filter_typ": "Lowpass", "kanal.2.filter_eckfrequenz_hz": 5.0})
    # Reihenfolge der Eingabe ist egal; Block je Kanal
    sim.setze_parameter(
        {
            "kanal.2.filter_eckfrequenz_hz": 123.0,
            "kanal.2.filter_guete": "High",
            "kanal.2.filter_typ": "Highpass",
        }
    )
    assert _lies(sim, "kanal.2.filter_guete") == "High"
    assert _lies(sim, "kanal.2.filter_eckfrequenz_hz") == 123.0
    with pytest.raises(EinstellungsFehler, match="Zweite Eckfrequenz gibt es nur"):
        sim.setze_parameter({"kanal.2.filter_eckfrequenz2_hz": 900.0})
    with pytest.raises(EinstellungsFehler, match="Eckfrequenz fehlt"):
        sim.setze_parameter({"kanal.2.filter_typ": "Bandpass"})
    with pytest.raises(EinstellungsFehler, match="Zweite Eckfrequenz fehlt"):
        sim.setze_parameter(
            {"kanal.2.filter_typ": "Bandpass", "kanal.2.filter_eckfrequenz_hz": 5.0}
        )
    with pytest.raises(EinstellungsFehler, match="muss kleiner sein"):
        sim.setze_parameter(
            {
                "kanal.2.filter_typ": "Bandpass",
                "kanal.2.filter_eckfrequenz_hz": 900.0,
                "kanal.2.filter_eckfrequenz2_hz": 900.0,
            }
        )
    assert _lies(sim, "kanal.2.filter_typ") == "Highpass"  # Fehler ändert nichts
    sim.setze_parameter(
        {
            "kanal.2.filter_typ": "Bandpass",
            "kanal.2.filter_eckfrequenz_hz": 100.0,
            "kanal.2.filter_eckfrequenz2_hz": 900.0,
        }
    )
    assert _lies(sim, "kanal.2.filter_eckfrequenz2_hz") == 900.0
    sim.setze_parameter({"kanal.2.filter_typ": "None"})
    assert _lies(sim, "kanal.2.filter_typ") == "None"


def test_voraussetzung_gescheitert_dann_wird_das_feld_uebersprungen() -> None:
    sim = _sim(auto_nachmessen_moeglich=False)
    with pytest.raises(EinstellungsFehler) as info:
        # umgekehrte Eingabereihenfolge: Nachmessen muss trotzdem zuerst geschrieben werden
        sim.setze_parameter(
            {"allgemein.auto_nachmessen_bereich": True, "allgemein.auto_nachmessen": True}
        )
    assert list(info.value.felder) == [
        "allgemein.auto_nachmessen",
        "allgemein.auto_nachmessen_bereich",
    ]
    assert "übersprungen" in info.value.felder["allgemein.auto_nachmessen_bereich"]
    assert info.value.gesetzt == ()
    ok = _sim()
    ok.setze_parameter(
        {"allgemein.auto_nachmessen_bereich": True, "allgemein.auto_nachmessen": True}
    )
    assert _lies(ok, "allgemein.auto_nachmessen_bereich") is True


def test_trigger_pretrigger_und_analogkanal() -> None:
    sim = _sim(vortrigger_bereich_prozent=(-20.0, 50.0))
    sim.setze_parameter({"trigger.vortrigger_prozent": -20.0})
    with pytest.raises(GeraeteFehler, match="Pretrigger"):
        sim.setze_parameter({"trigger.vortrigger_prozent": 60.0})
    assert _lies(sim, "trigger.vortrigger_min_prozent") == -20.0
    assert _lies(sim, "trigger.vortrigger_max_prozent") == 50.0
    with pytest.raises(GeraeteFehler, match="Pretrigger"):
        _sim(vortrigger_moeglich=False).setze_parameter({"trigger.vortrigger_prozent": 0.0})
    with pytest.raises(GeraeteFehler, match="Kanal 5"):
        sim.setze_parameter({"trigger.analog_quellkanal": 5})
    with pytest.raises(GeraeteFehler, match="pegel_prozent"):
        sim.setze_parameter({"trigger.pegel_prozent": 100.0})  # Katalog: -99 … 99 %


def test_ueberlappung_nicht_unterstuetzt_und_grenzen() -> None:
    nein = _sim(ueberlappung_bereich_prozent=(0.0, 0.0))
    with pytest.raises(GeraeteFehler, match="nicht unterstützt"):
        nein.setze_parameter({"fft.ueberlappung_prozent": 10.0})
    sim = _sim(ueberlappung_bereich_prozent=(0.0, 50.0))
    sim.setze_parameter({"fft.ueberlappung_prozent": 50.0})
    with pytest.raises(GeraeteFehler, match="außerhalb"):
        sim.setze_parameter({"fft.ueberlappung_prozent": 50.5})
    assert _lies(sim, "fft.ueberlappung_prozent") == 50.0


def test_falsche_typen_werden_abgelehnt() -> None:
    sim = _sim()
    for parameter in (
        {"kanal.2.aktiv": 1},  # bool erwartet
        {"se.modus": "Turbo"},  # kein Enum-Name
        {"kanal.2.kurzname": "zu lang"},  # höchstens 4 Zeichen
        {"kanal.2.referenzpunkt_index": 0},  # Minimum 1
        {"kanal.2.kalibrierfaktor_si_je_v": 0.0},  # nicht null
        {"mittelung.anzahl": True},
        {"mittelung.anzahl": 2},
    ):
        with pytest.raises(GeraeteFehler):
            sim.setze_parameter(cast("Mapping[str, ParameterWert]", parameter))


# --- FFT: atomar, Von/Bis, Reihenfolge -----------------------------------------------------


def test_fft_gruppe_ist_atomar() -> None:
    sim = _sim()
    with pytest.raises(GeraeteFehler, match="Validator lehnt"):
        sim.setze_parameter({"fft.bandbreite_hz": 6250.0, "fft.end_frequenz_hz": 9000.0})
    assert _lies(sim, "fft.bandbreite_hz") == 3125.0  # auch die Bandbreite blieb
    assert _lies(sim, "fft.end_frequenz_hz") == 3125.0


def test_von_bis_folgen_der_bandbreite_und_explizite_werte_gelten() -> None:
    sim = _sim()
    sim.setze_parameter({"fft.bandbreite_hz": 6250.0})
    assert (
        _lies(sim, "fft.start_frequenz_hz") == 0.0 and _lies(sim, "fft.end_frequenz_hz") == 6250.0
    )
    # Bandbreite zuerst, Von/Bis in derselben Zuweisung danach: explizit gewinnt
    sim.setze_parameter(
        {"fft.start_frequenz_hz": 100.0, "fft.bandbreite_hz": 5000.0, "fft.end_frequenz_hz": 1000.0}
    )
    assert _lies(sim, "fft.start_frequenz_hz") == 100.0
    assert _lies(sim, "fft.end_frequenz_hz") == 1000.0
    # Bis über der Bandbreite wird vom Validator abgelehnt; Von >= Bis ebenfalls
    with pytest.raises(GeraeteFehler, match="Validator lehnt"):
        sim.setze_parameter({"fft.end_frequenz_hz": 5001.0})
    with pytest.raises(GeraeteFehler, match="Validator lehnt"):
        sim.setze_parameter({"fft.start_frequenz_hz": 1000.0})
    # eine spätere Bandbreitenänderung setzt Von/Bis zurück (stilles Ändern, Messrechner 2026-11-23)
    sim.setze_parameter({"fft.bandbreite_hz": 3125.0})
    assert (
        _lies(sim, "fft.start_frequenz_hz") == 0.0 and _lies(sim, "fft.end_frequenz_hz") == 3125.0
    )
    ohne = _sim(von_bis_folgt=False)
    ohne.setze_parameter({"fft.bandbreite_hz": 6250.0})
    assert _lies(ohne, "fft.end_frequenz_hz") == 3125.0


# --- Sperre ---------------------------------------------------------------------------------


def test_a2_gesperrt_bei_offenem_psv_dialog_und_nur_beim_schreiben() -> None:
    sim = _sim()
    sim.dialog_offen = True
    with pytest.raises(GeraetNichtBereitFehler, match=r"Einstellungen gesperrt.*dialog"):
        sim.setze_parameter({"mittelung.anzahl": 5})
    assert _lies(sim, "mittelung.anzahl") == 3  # nichts geändert; Lesen bleibt möglich
    sim.lies_einstellungsstand()
    sim.setze_parameter({})  # nichts zu schreiben: kein Fehler
    sim.dialog_offen = False
    sim.setze_parameter({"mittelung.anzahl": 5})
    assert _lies(sim, "mittelung.anzahl") == 5
    assert _sim(dialog_offen=True).dialog_offen is True


def test_verweigerung_kommt_vor_sperre_und_sperre_ist_abschaltbar() -> None:
    sim = _sim()
    sim.dialog_offen = True
    with pytest.raises(VerweigertFehler):
        sim.setze_parameter({"allgemein.modus": "Time"})
    frei = _sim(einstellungen_sperre=False, dialog_offen=True)
    frei.setze_parameter({"mittelung.anzahl": 5})
    assert _lies(frei, "mittelung.anzahl") == 5


def test_a2_gesperrt_waehrend_messung_und_bei_fremder_messung(tmp_path: Path) -> None:
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic, konfiguration=SimulatorKonfiguration(punkte_anzahl=2, punktdauer_s=1.0)
    )
    sim.verbinde()
    pfad = tmp_path / "a.set"
    pfad.write_bytes(b"x")
    sim.setze_messfreigabe(True)
    sim.lade_einstellungen(str(pfad))
    sim.starte_scan(str(tmp_path / "m.svd"))
    with pytest.raises(VerweigertFehler, match="eigene Messung läuft"):
        sim.setze_parameter({"mittelung.anzahl": 5})  # eigene Messung: Verweigerung wie Adapter
    assert _lies(sim, "mittelung.anzahl") == 3  # nichts geschrieben
    uhr.vorstellen(2.0)  # Scan zu Ende
    sim.setze_parameter({"mittelung.anzahl": 5})
    fremd = _sim(fremde_messung=True)
    with pytest.raises(GeraetNichtBereitFehler, match="gesperrt"):
        fremd.setze_parameter({"mittelung.anzahl": 5})
    fremd.fremde_messung_beenden()
    fremd.setze_parameter({"mittelung.anzahl": 5})


def test_laden_setzt_alle_einstellungen_zurueck(tmp_path: Path) -> None:
    sim = _sim()
    pfad = tmp_path / "a.set"
    pfad.write_bytes(b"x")
    sim.setze_parameter({"kanal.2.name": "X", "trigger.quelle": "Internal", "fft.linien": 400})
    sim.lade_einstellungen(str(pfad))
    assert _lies(sim, "kanal.2.name") == "Kanal 2"
    assert _lies(sim, "trigger.quelle") == "Off"
    assert _lies(sim, "fft.linien") == 800


# --- Aufrufer-Sicht: Fehlerfälle ------------------------------------------------------------


def test_unbekannte_und_vorlagenschluessel() -> None:
    sim = _sim()
    for schluessel in ("gibt.es.nicht", "kanal.<i>.aktiv", "kanal.0.aktiv", "kanal.9.aktiv"):
        with pytest.raises(GeraeteFehler, match=r"unbekannte?r? Parameter"):
            sim.setze_parameter({schluessel: True})
        with pytest.raises(GeraeteFehler, match="unbekannte Parameter"):
            sim.lies_parameter([schluessel])


def test_konfiguration_prueft_neue_felder() -> None:
    with pytest.raises(ValueError, match="kanal_anzahl"):
        SimulatorKonfiguration(kanal_anzahl=0)
    with pytest.raises(ValueError, match="Messbereiche"):
        SimulatorKonfiguration(messbereiche=())
    with pytest.raises(ValueError, match="abtast_faktor"):
        SimulatorKonfiguration(abtast_faktor=float("nan"))


def test_rueckfall_s4_im_simulator_schreibt_nur_linien_und_sonst_nichts() -> None:
    sim = _sim(validator_vorhanden=False, rueckfall_direkt=True)
    vorher = _lies(sim, "fft.linien")
    with pytest.raises(GeraeteFehler, match="nichts geschrieben"):
        sim.setze_parameter({"fft.linien": 1600, "fft.start_frequenz_hz": 10.0})
    assert _lies(sim, "fft.linien") == vorher


def test_m4b_dialog_offen_wirft_einstellungen_gesperrt_fehler() -> None:
    """Simulator und COM-Adapter werfen denselben Typ (M4b); Fremdmessung bleibt der Oberbegriff."""
    from ldv_automation.geraet.schnittstelle import EinstellungenGesperrtFehler

    sim = _sim()
    sim.verbinde()
    sim.dialog_offen = True
    with pytest.raises(EinstellungenGesperrtFehler) as info:
        sim.setze_parameter({"fft.linien": 800})
    assert "Einstellungen gesperrt" in info.value.text
    assert isinstance(info.value, GeraetNichtBereitFehler)


def test_m4b_fremde_messung_bleibt_allgemeiner_nicht_bereit_fehler() -> None:
    from ldv_automation.geraet.schnittstelle import EinstellungenGesperrtFehler

    sim = _sim(fremde_messung=True)
    sim.verbinde()
    with pytest.raises(GeraetNichtBereitFehler) as info:
        sim.setze_parameter({"fft.linien": 800})
    assert not isinstance(info.value, EinstellungenGesperrtFehler)


def test_a2_offset_vorzeichenrichtig_begrenzt_und_amplitude_drueckt_offset() -> None:
    sim = _sim(offset_summe_max_v=5.0)
    sim.oeffne_anregungsfenster(10.0)
    with pytest.raises(AbweichungFehler):
        sim.schreibe_generator(GeneratorSoll(amplitude_v=4.0, offset_v=-2.5))
    assert _lies(sim, "generator.offset_v") == pytest.approx(-1.0)
    with pytest.raises(AbweichungFehler):  # Amplitude 4.5 drückt den Offset 1.0 auf 0.5
        sim.schreibe_generator(GeneratorSoll(amplitude_v=4.5, offset_v=1.0))
    assert _lies(sim, "generator.offset_v") == pytest.approx(0.5)
    with pytest.raises(VerweigertFehler):
        sim.schalte_signalausgabe(True)


def test_summe_am_zurueckgelesenen_wert_im_simulator() -> None:
    """Rücklesen gleich Soll innerhalb rel_tol, Summe über der Grenze: keine Freigabe."""
    sim = _sim()
    sim.oeffne_anregungsfenster(2.0)
    anwenden = sim._modell.anwenden

    def verschoben(plan: object, methode: str) -> None:
        anwenden(plan, methode)  # type: ignore[arg-type]
        sim._modell.werte["generator.amplitude_v"] = 1.0 * (1.0 + 5e-10)

    sim._modell.anwenden = verschoben  # type: ignore[method-assign]
    with pytest.raises(VerweigertFehler, match="überschreitet"):
        sim.schreibe_generator(GeneratorSoll(amplitude_v=1.0, offset_v=1.0))
    with pytest.raises(VerweigertFehler):
        sim.schalte_signalausgabe(True)
