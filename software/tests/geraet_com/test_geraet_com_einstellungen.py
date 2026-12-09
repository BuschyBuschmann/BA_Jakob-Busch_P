"""Tests der Messeinstellungen über COM (R-090, PL-090 M2) gegen den COM-Fake.

Der Fake ist erfunden (kein Gerätewert); Struktur und Namen folgen O15/I5. Hardwaretests
stehen aus.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest
from fake_psv_com import FakeBindung, FakeComError, FakeKnoten, FakePsv, Welt, baue_psv

from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG, EinstellungsSpec
from ldv_automation.domaene.parameter import ParameterWert
from ldv_automation.geraet.com.adapter import (
    ComBetriebsart,
    ComKonfiguration,
    PsvComGeraet,
)
from ldv_automation.geraet.com.einstellungen_zugriff import VibrometerWeg
from ldv_automation.geraet.com.richtlinie import (
    ANREGUNG_SCHREIBZIELE,
    KATALOG_SCHREIBZIELE,
    PRODUKTIV,
    schreibbegruendungen,
)
from ldv_automation.geraet.schnittstelle import (
    EinstellungsFehler,
    GeraeteFehler,
    VerweigertFehler,
)

WURZEL = "/messdaten"
FILTER_PROGIDS = {
    "Lowpass": "PolyDigitalFilters.DigitalFilterLowpass",
    "Highpass": "PolyDigitalFilters.DigitalFilterHighpass",
    "Bandpass": "PolyDigitalFilters.DigitalFilterBandpass",
    "Notch": "PolyDigitalFilters.DigitalFilterNotch",
    "None": "PolyDigitalFilters.DigitalFilterNone",
}
FILTER_TYPEN = {
    FILTER_PROGIDS["Lowpass"]: 0,
    FILTER_PROGIDS["Highpass"]: 1,
    FILTER_PROGIDS["Bandpass"]: 2,
    FILTER_PROGIDS["Notch"]: 3,
    FILTER_PROGIDS["None"]: 4,
}


def _geraet(
    weg: VibrometerWeg = VibrometerWeg.PROPERTIES,
    *,
    art: ComBetriebsart = ComBetriebsart.MESSEN,
    progids: Mapping[str, str] | None = None,
    vibrometer: str = "AB",
    **psv: Any,
) -> tuple[PsvComGeraet, FakePsv, FakeBindung]:
    welt = Welt()
    fake = baue_psv(welt, vibrometer=vibrometer, **psv)
    fake.filter_typen.update(FILTER_TYPEN)
    bindung = FakeBindung(fake)
    geraet = PsvComGeraet(
        bindung,
        ComKonfiguration(
            betriebsart=art,
            messdaten_wurzel=WURZEL,
            vibrometer_weg=weg,
            filter_progids=FILTER_PROGIDS if progids is None else progids,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    return geraet, fake, bindung


# --- A1: jeder schreibbare Katalogeintrag setzen und zurücklesen --------------------------

_WERTE: dict[str, ParameterWert] = {
    "mittelung.anzahl": 50,
    "kanal.<i>.referenzpunkt_index": 2,
    "kanal.<i>.eingangsbereich_v": 2.0,
    "kanal.<i>.impedanz_ohm": 50.0,
    "kanal.<i>.kalibrierfaktor_si_je_v": 0.1,
    "kanal.<i>.name": "Kanal Neu",
    "kanal.<i>.kurzname": "KN",
    "fft.bandbreite_hz": 2500.0,
    "fft.linien": 800,
    "fft.start_frequenz_hz": 100.0,
    "fft.end_frequenz_hz": 2000.0,
    "fft.ueberlappung_prozent": 50.0,
    "trigger.pegel_prozent": 25.0,
    "trigger.vortrigger_prozent": 5.0,
    "trigger.analog_quellkanal": 2,
    "vibrometer.messbereich": "2 m/s",
    "vibrometer.trackingfilter": "Schmal",
}

# Filterfelder gehören zusammen (ein Filterobjekt je Kanal); eigene Szenarien.
_FILTER_SZENARIEN: list[dict[str, ParameterWert]] = [
    {
        "kanal.1.filter_typ": "Lowpass",
        "kanal.1.filter_guete": "High",
        "kanal.1.filter_eckfrequenz_hz": 100.0,
    },
    {
        "kanal.1.filter_typ": "Bandpass",
        "kanal.1.filter_guete": "Low",
        "kanal.1.filter_eckfrequenz_hz": 100.0,
        "kanal.1.filter_eckfrequenz2_hz": 200.0,
    },
]


def _vorlage(schluessel: str) -> str:
    teile = schluessel.split(".")
    return f"kanal.<i>.{'.'.join(teile[2:])}" if teile[0] == "kanal" else schluessel


def _schreibbare() -> list[EinstellungsSpec]:
    return [s for s in EINSTELLUNGSKATALOG if s.schreibbarkeit == "schreibbar"]


def _szenarien() -> list[tuple[str, dict[str, ParameterWert | None]]]:
    ergebnis: list[tuple[str, dict[str, ParameterWert | None]]] = []
    for spec in _schreibbare():
        if spec.schluessel.split(".")[-1].startswith("filter_"):
            continue
        schluessel = spec.schluessel.replace("<i>", "1")
        ergebnis.append((spec.schluessel, {schluessel: None}))  # Wert wird später bestimmt
    for i, szenario in enumerate(_FILTER_SZENARIEN):
        ergebnis.append((f"filter-{i}", dict(szenario)))
    return ergebnis


def _wert_fuer(spec: EinstellungsSpec, aktuell: ParameterWert) -> ParameterWert:
    if spec.schluessel in _WERTE:
        return _WERTE[spec.schluessel]
    if spec.typ == "bool":
        return not aktuell
    assert spec.typ == "enum", spec.schluessel
    return next(w.name for w in spec.werte if w.name != aktuell)


@pytest.mark.parametrize(
    ("name", "szenario"), _szenarien(), ids=lambda x: x if isinstance(x, str) else ""
)
def test_a1_schreibbare_eintraege_setzen_und_zuruecklesen(
    name: str, szenario: dict[str, ParameterWert]
) -> None:
    geraet, _, _ = _geraet()
    if any(v is None for v in szenario.values()):
        (schluessel,) = szenario
        spec = EINSTELLUNGSKATALOG.vorlage(_vorlage(schluessel))
        aktuell = geraet.lies_parameter([schluessel])[schluessel]
        szenario = {schluessel: _wert_fuer(spec, aktuell)}
    geraet.setze_parameter(szenario)
    ist = geraet.lies_parameter(list(szenario))
    for k, soll in szenario.items():
        spec = EINSTELLUNGSKATALOG.vorlage(_vorlage(k))
        assert spec.stimmt_ueberein(soll, ist[k]), (k, soll, ist[k])
    assert geraet.verweigerungen() == ()


def test_a1_szenarien_decken_alle_schreibbaren_vorlagen_ab() -> None:
    abgedeckt = {_vorlage(k) for _, s in _szenarien() for k in s}
    assert abgedeckt == {s.schluessel for s in _schreibbare()}


def test_a1_ueberlappung_wirkt_nur_nach_validatoruebernahme() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter({"fft.ueberlappung_prozent": 50.0})
    ops = fake.welt.schreibende()
    assert ops.index("FftValidator.Overlap:set") < ops.index(
        "FftProperties.FftAcqPropertiesValidator:set"
    )
    assert fake.fft.Overlap == 50.0


# --- A2: Konvention Schreibrecht braucht Leserecht -----------------------------------------


def test_a2_jedes_schreibrecht_hat_ein_leserecht_derselben_property() -> None:
    for typ, rechte in PRODUKTIV.schreiben.items():
        for name in rechte:
            lese = PRODUKTIV.objekte[typ].get(name)
            assert lese is not None, f"{typ}.{name}: kein Leserecht"
            assert lese.zugriff == "get", f"{typ}.{name}: Leserecht ist kein get"


def test_a2_schreibrechte_stimmen_mit_katalog_ueberein() -> None:
    schreibziele = {z for ziele in KATALOG_SCHREIBZIELE.values() for z in ziele}
    in_richtlinie = {(t, n) for t, rechte in PRODUKTIV.schreiben.items() for n in rechte}
    s1_s9 = {
        ("FftProperties", "FftAcqPropertiesValidator"),
        ("FftProperties", "Bandwidth"),
        ("FftProperties", "Lines"),
        ("Acquisition", "ScanFileName"),
    }
    # M8: Generator, Signalform und GeneratorsOn stehen nicht im Katalog (Schreiblogik nur über
    # die Anregungsschicht, S18-S19); ihre Bedingungen prüft test_geraet_com_anregung.py.
    assert in_richtlinie == schreibziele | s1_s9 | ANREGUNG_SCHREIBZIELE
    assert set(KATALOG_SCHREIBZIELE) == {s.schluessel for s in _schreibbare()}


def test_a2_jedes_schreibrecht_hat_eine_begruendung() -> None:
    for pfad, text in schreibbegruendungen().items():
        assert text.startswith("S"), pfad


# --- A3: Generator, Laser, Scan bleiben verweigert ----------------------------------------


@pytest.mark.parametrize(
    "schluessel",
    [s.schluessel for s in EINSTELLUNGSKATALOG if s.schreibbarkeit == "nur_anregung"],
)
def test_a3_generatorfelder_werden_verweigert_ohne_geraetezugriff(schluessel: str) -> None:
    geraet, fake, _ = _geraet()
    vorher = len(fake.welt.log)
    with pytest.raises(VerweigertFehler):
        geraet.setze_parameter({schluessel: 1.0})
    assert len(fake.welt.log) == vorher


def test_a3_generator_lesen_ueber_lies_parameter_scheitert_je_feld() -> None:
    geraet, _, _ = _geraet()
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.lies_parameter(["generator.aktiv"])
    assert "generator.aktiv" in exc.value.felder


@pytest.mark.parametrize(
    "schluessel", ["allgemein.modus", "kanal.1.einheit", "fft.abtastfrequenz_hz"]
)
def test_a3_anzeigefelder_sind_nicht_schreibbar(schluessel: str) -> None:
    geraet, fake, _ = _geraet()
    vorher = len(fake.welt.log)
    with pytest.raises(VerweigertFehler):
        geraet.setze_parameter({schluessel: 1.0})
    assert len(fake.welt.log) == vorher


def test_a3_generator_start_und_scan_nicht_in_der_richtlinie() -> None:
    """Umgestellt für M8 (ADR-035): Generator, ``GeneratorsOn`` und ``Start`` sind nur im
    Anregungsfenster freigegeben (Bedingungen: test_geraet_com_anregung.py); Waveform-Typ, Laser und
    Scan bleiben ganz verboten."""
    assert "Waveform" not in PRODUKTIV.schreiben
    assert set(PRODUKTIV.schreiben["Generator"]) == {
        "Active",
        "Amplitude",
        "Offset",
        "SteadyStateTime",
        "Waveform",
    }
    for typ, name in (("Acquisition", "SetLaserOn"), ("Acquisition", "SetSelectedMeasPoints")):
        assert name not in PRODUKTIV.schreiben.get(typ, {})
        assert name not in PRODUKTIV.objekte.get(typ, {})
    for name in ("Scan", "ScanEx"):
        assert name in ("ScanEx",) or name not in PRODUKTIV.objekte["Acquisition"]


def test_a3_filter_progid_ausserhalb_des_praefixes_wird_abgelehnt() -> None:
    with pytest.raises(ValueError, match="PolyDigitalFilters"):
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            filter_progids={"Lowpass": "PolyWaveforms.WaveformSine"},
        )
    with pytest.raises(ValueError, match="ASCII"):
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            filter_progids={"Lowpass": "PolyDigitalFilters.Low pass"},
        )


# --- A4: Fehler je Feld, übrige Felder laufen weiter ----------------------------------------


def test_a4_fehler_je_feld_haelt_andere_felder_nicht_an() -> None:
    geraet, fake, _ = _geraet(eingangsbereich_fehler=(1,))
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter(
            {
                "kanal.1.eingangsbereich_v": 2.0,
                "kanal.2.eingangsbereich_v": 4.0,
                "kanal.1.name": "A",
                "mittelung.anzahl": 30,
            }
        )
    fehler = exc.value
    assert set(fehler.felder) == {"kanal.1.eingangsbereich_v"}
    assert "unterstützt keinen Eingangsbereich" in fehler.felder["kanal.1.eingangsbereich_v"]
    assert set(fehler.gesetzt) == {"kanal.2.eingangsbereich_v", "kanal.1.name", "mittelung.anzahl"}
    assert fehler.werte is not None
    assert fehler.werte["kanal.2.eingangsbereich_v"] == 4.0
    assert fake.kanaele[1].InputRange == 4.0
    assert fake.kanaele[0].Name == "A"
    # Details des ersten Fehlers (Protokoll)
    assert fehler.methode is not None
    assert fehler.excepinfo is not None


def test_a4_abhaengiges_feld_wird_uebersprungen() -> None:
    geraet, fake, _ = _geraet()
    # Voraussetzung scheitert: Aktiv an Kanal 1 → Referenz (hängt an aktiv) wird übersprungen
    fake.welt.fehler[("Channel", "Active")] = FakeComError("Kanal gesperrt")
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter(
            {"kanal.1.aktiv": False, "kanal.1.referenz": True, "se.modus": "Best"}
        )
    assert set(exc.value.felder) == {"kanal.1.aktiv", "kanal.1.referenz"}
    assert "übersprungen" in exc.value.felder["kanal.1.referenz"]
    assert exc.value.gesetzt == ("se.modus",)
    assert "Channel.Reference:set" not in fake.welt.schreibende()


def test_a4_ungueltiger_wert_schreibt_nichts() -> None:
    geraet, fake, _ = _geraet()
    vorher = len(fake.welt.log)
    with pytest.raises(GeraeteFehler, match="trigger"):
        geraet.setze_parameter({"kanal.1.name": "A", "trigger.pegel_prozent": 500.0})
    assert len(fake.welt.log) == vorher
    assert fake.welt.schreibende() == ["AcquisitionInstance.GetApplication:call"]


def test_a4_kanal_ueber_der_anzahl_scheitert_ohne_andere_felder_zu_stoppen() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter({"kanal.3.name": "X", "kanal.1.name": "A"})
    assert set(exc.value.felder) == {"kanal.3.name"}
    assert fake.kanaele[0].Name == "A"


def test_a4_nur_lesen_verweigert_alle_schreibenden() -> None:
    geraet, fake, _ = _geraet(art=ComBetriebsart.NUR_LESEN)
    with pytest.raises(VerweigertFehler):
        geraet.setze_parameter({"kanal.1.name": "A"})
    assert fake.welt.schreibende() == ["AcquisitionInstance.GetApplication:call"]


# --- Digitalfilter ------------------------------------------------------------------------


def test_filter_wird_als_neues_objekt_zugewiesen() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {
            "kanal.1.filter_typ": "Bandpass",
            "kanal.1.filter_guete": "High",
            "kanal.1.filter_eckfrequenz_hz": 100.0,
            "kanal.1.filter_eckfrequenz2_hz": 300.0,
        }
    )
    assert fake.welt.dispatches[-1] == FILTER_PROGIDS["Bandpass"]
    (neu,) = fake.erzeugte_filter
    assert neu.CutoffFreq1 == 100.0
    assert neu.CutoffFreq2 == 300.0
    assert neu.Quality == 3
    assert fake.kanaele[0].DigitalFilter is neu
    assert geraet.lies_parameter(["kanal.1.filter_typ", "kanal.1.filter_eckfrequenz2_hz"]) == {
        "kanal.1.filter_typ": "Bandpass",
        "kanal.1.filter_eckfrequenz2_hz": 300.0,
    }


def test_filter_typ_none_baut_leeren_filter() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {
            "kanal.1.filter_typ": "Lowpass",
            "kanal.1.filter_guete": "High",
            "kanal.1.filter_eckfrequenz_hz": 50.0,
        }
    )
    geraet.setze_parameter({"kanal.1.filter_typ": "None"})
    assert geraet.lies_parameter(["kanal.1.filter_typ"]) == {"kanal.1.filter_typ": "None"}
    with pytest.raises(EinstellungsFehler, match="nicht anwendbar"):
        geraet.lies_parameter(["kanal.1.filter_eckfrequenz_hz"])
    assert len(fake.erzeugte_filter) == 2


def test_filter_typwechsel_ohne_eckfrequenz_scheitert() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler, match="Eckfrequenz fehlt"):
        geraet.setze_parameter({"kanal.1.filter_typ": "Lowpass", "kanal.1.filter_guete": "High"})
    assert fake.erzeugte_filter == []


def test_filter_ohne_progid_ist_nicht_schreibbar() -> None:
    geraet, fake, _ = _geraet(progids={})
    with pytest.raises(EinstellungsFehler, match="keine ProgID"):
        geraet.setze_parameter({"kanal.1.filter_typ": "None"})
    assert fake.welt.dispatches == ["PSV.AcquisitionInstance"]


def test_filter_eckfrequenz_ohne_typwechsel_nutzt_aktuellen_filter() -> None:
    geraet, _, _ = _geraet()
    geraet.setze_parameter(
        {
            "kanal.1.filter_typ": "Lowpass",
            "kanal.1.filter_guete": "High",
            "kanal.1.filter_eckfrequenz_hz": 50.0,
        }
    )
    geraet.setze_parameter({"kanal.1.filter_eckfrequenz_hz": 70.0})
    assert geraet.lies_parameter(["kanal.1.filter_eckfrequenz_hz"]) == {
        "kanal.1.filter_eckfrequenz_hz": 70.0
    }


def test_filter_progid_nur_fuer_freigegebene_ids() -> None:
    geraet, fake, bindung = _geraet()
    # Ein ungeprüftes Dispatch auf Generator-Objekte bleibt in der Richtlinie verboten.
    from ldv_automation.geraet.com.whitelist import oeffne

    with pytest.raises(PermissionError, match="ProgID nicht freigegeben"):
        oeffne(
            "PolyWaveforms.WaveformSine",
            bindung.dispatch,
            geraet._richtlinie,
            geraet._kontext,
        )
    assert "PolyWaveforms.WaveformSine" not in fake.welt.dispatches


# --- Vibrometer ----------------------------------------------------------------------------


def test_vibrometer_weg_a_schreibt_ueber_vib_controller_settings() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.PROPERTIES)
    geraet.setze_parameter({"vibrometer.messbereich": "10 m/s"})
    assert fake.vib["A"]["quantity"].Range == "10 m/s"
    assert fake.vib["B"]["quantity"].Range == "1 m/s"  # Weg B unberührt
    assert geraet.lies_parameter(["vibrometer.messbereich"]) == {"vibrometer.messbereich": "10 m/s"}


def test_vibrometer_weg_b_schreibt_ueber_controller_settings() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.CONTROLLER)
    geraet.setze_parameter({"vibrometer.trackingfilter": "Breit"})
    assert fake.vib["B"]["tracking"].Range == "Breit"
    assert fake.vib["A"]["tracking"].Range == "Aus"


def test_vibrometer_auto_faellt_auf_weg_b_zurueck() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.AUTO, vibrometer="B")
    geraet.setze_parameter({"vibrometer.messbereich": "2 m/s"})
    assert fake.vib["B"]["quantity"].Range == "2 m/s"


def test_vibrometer_aus_ist_fail_closed() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.AUS)
    with pytest.raises(EinstellungsFehler, match="ausgeschaltet"):
        geraet.setze_parameter({"vibrometer.messbereich": "2 m/s", "kanal.1.name": "A"})
    assert fake.vib["A"]["quantity"].Range == "1 m/s"
    assert fake.kanaele[0].Name == "A"
    with pytest.raises(EinstellungsFehler, match="ausgeschaltet"):
        geraet.lies_parameter(["vibrometer.messbereich"])


def test_vibrometer_weg_nicht_verfuegbar_scheitert_je_feld() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.PROPERTIES, vibrometer="B")
    with pytest.raises(EinstellungsFehler, match=r"HasVibrometersProperties|nicht erreichbar"):
        geraet.setze_parameter({"vibrometer.messbereich": "2 m/s"})
    assert fake.vib["B"]["quantity"].Range == "1 m/s"


def test_vibrometer_unbekannter_bereich_wird_nicht_geschrieben() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler, match="keine vom Gerät gemeldete Stufe"):
        geraet.setze_parameter({"vibrometer.messbereich": "99 m/s"})
    assert "QuantitySettings.Range:set" not in fake.welt.schreibende()


def test_vibrometer_unlesbare_bereichsliste_ist_fail_closed() -> None:
    geraet, fake, _ = _geraet()
    fake.welt.fehler[("DecoderRanges", "Count")] = RuntimeError("kaputt")
    with pytest.raises(EinstellungsFehler, match="kaputt"):
        geraet.setze_parameter({"vibrometer.messbereich": "2 m/s"})
    assert "QuantitySettings.Range:set" not in fake.welt.schreibende()


def test_vibrometer_nur_messbereich_und_trackingfilter_schreibbar() -> None:
    for name in (
        "vibrometer.bandbreitenbereich",
        "vibrometer.max_geschwindigkeit",
        "vibrometer.overrun",
    ):
        geraet, fake, _ = _geraet()
        with pytest.raises(VerweigertFehler):
            geraet.setze_parameter({name: "x"})
        assert "QuantitySettings.BandwidthRange:set" not in fake.welt.schreibende()


def test_geraetestufen_enthalten_listen_und_kanalanzahl() -> None:
    geraet, _, _ = _geraet()
    stufen = geraet.lies_geraetestufen()
    assert stufen.bandbreiten_hz == (1250.0, 2500.0, 5000.0, 6250.0, 10000.0)
    assert stufen.linien == (100, 200, 400, 800, 1600, 3200)
    assert stufen.messbereiche == ("1 m/s", "2 m/s", "10 m/s")
    assert stufen.trackingfilter == ("Aus", "Schmal", "Breit")
    assert stufen.kanal_anzahl == 2


def test_geraetestufen_ohne_vibrometerweg_lassen_listen_leer() -> None:
    geraet, _, _ = _geraet(VibrometerWeg.AUS)
    stufen = geraet.lies_geraetestufen()
    assert stufen.messbereiche is None
    assert stufen.trackingfilter is None


# --- A5/A6: Altschlüssel und Bandbreitenlogik unverändert ----------------------------------


def test_a5_vier_altschluessel_wie_bisher() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {
            "fft.bandbreite_hz": 5000.0,
            "fft.linien": 800,
            "mittelung.typ": "Complex",
            "mittelung.anzahl": 20,
        }
    )
    ist = geraet.lies_parameter(
        ["fft.bandbreite_hz", "fft.linien", "mittelung.typ", "mittelung.anzahl"]
    )
    assert ist == {
        "fft.bandbreite_hz": 5000.0,
        "fft.linien": 800,
        "mittelung.typ": "Complex",
        "mittelung.anzahl": 20,
    }
    assert fake.welt.schreibende()[-3:] == [
        "FftProperties.FftAcqPropertiesValidator:set",
        "AverageProperties.Type:set",
        "AverageProperties.Count:set",
    ]


def test_a6_bandbreite_ohne_stufe_wird_abgelehnt() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler, match="keine PSV-Stufe"):
        geraet.setze_parameter({"fft.bandbreite_hz": 3000.0})
    assert "FftValidator.Bandwidth:set" not in fake.welt.schreibende()


def test_a6_von_bis_folgen_der_bandbreite_wenn_nicht_angefordert() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter({"fft.bandbreite_hz": 2500.0})
    assert fake.fft.StartFrequency == 0.0
    assert fake.fft.EndFrequency == 2500.0


def test_a6_von_bis_angefordert_wird_nicht_ueberschrieben() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {"fft.bandbreite_hz": 2500.0, "fft.start_frequenz_hz": 100.0, "fft.end_frequenz_hz": 2000.0}
    )
    assert fake.fft.StartFrequency == 100.0
    assert fake.fft.EndFrequency == 2000.0


def test_validator_reihenfolge_bandbreite_linien_von_bis_dann_uebernahme() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {
            "fft.end_frequenz_hz": 2000.0,
            "fft.start_frequenz_hz": 100.0,
            "fft.linien": 800,
            "fft.bandbreite_hz": 2500.0,
        }
    )
    ops = fake.welt.schreibende()
    ops = [o for o in ops if o.startswith(("FftValidator", "FftProperties"))]
    assert ops == [
        "FftValidator.Bandwidth:set",
        "FftValidator.Lines:set",
        "FftValidator.StartFrequency:set",
        "FftValidator.EndFrequency:set",
        "FftProperties.FftAcqPropertiesValidator:set",
    ]


def test_validator_fehlt_ohne_rueckfall_schreibt_nichts_in_fft() -> None:
    geraet, fake, _ = _geraet(validator=False)
    with pytest.raises(EinstellungsFehler, match="Validator fehlt"):
        geraet.setze_parameter({"fft.linien": 400, "kanal.1.name": "A"})
    assert not [o for o in fake.welt.schreibende() if o.startswith("Fft")]
    assert fake.kanaele[0].Name == "A"


# --- K-M2: atomarer FFT-Block, Verweigerung, Filterprüfungen -------------------------------


def test_k_m2_fft_block_atomar_bei_fehler_in_end_frequenz() -> None:
    geraet, fake, _ = _geraet()
    vorher = (fake.fft.Bandwidth, fake.fft.Lines, fake.fft.StartFrequency, fake.fft.EndFrequency)
    fake.welt.fehler[("FftValidator", "EndFrequency")] = FakeComError("Bis ungültig")
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter({"fft.bandbreite_hz": 2500.0, "fft.linien": 800})
    assert set(exc.value.felder) == {"fft.bandbreite_hz", "fft.linien"}
    assert exc.value.gesetzt == ()
    assert "FftProperties.FftAcqPropertiesValidator:set" not in fake.welt.schreibende()
    del fake.welt.fehler[("FftValidator", "EndFrequency")]
    assert (
        fake.fft.Bandwidth,
        fake.fft.Lines,
        fake.fft.StartFrequency,
        fake.fft.EndFrequency,
    ) == vorher


def test_k_m2_fft_block_atomar_bei_fehler_in_einem_feld_mit_anderen_feldern() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter(
            {"fft.bandbreite_hz": 3000.0, "fft.linien": 800, "kanal.1.name": "A"}
        )
    assert set(exc.value.felder) == {"fft.bandbreite_hz", "fft.linien"}
    assert exc.value.gesetzt == ("kanal.1.name",)
    assert "FftProperties.FftAcqPropertiesValidator:set" not in fake.welt.schreibende()


def test_k_m2_eigene_messung_sperrt_und_meldet_verweigerung() -> None:
    geraet, fake, _ = _geraet()
    geraet._kontext.eigene_messung_aktiv = True
    vorher = len(fake.welt.log)
    with pytest.raises(VerweigertFehler, match="eigene Messung aktiv"):
        geraet.setze_parameter({"kanal.1.name": "A", "mittelung.anzahl": 30})
    assert [o for o in fake.welt.schreibende() if o.endswith(":set")] == []
    assert len(fake.welt.log) > vorher  # nur Navigation (Lesen), kein Schreibzugriff


def test_k_m2_verweigerung_wird_nicht_gesammelt() -> None:
    geraet, _, _ = _geraet(art=ComBetriebsart.MESSEN)
    geraet._kontext.eigene_messung_aktiv = True
    try:
        geraet.setze_parameter({"kanal.1.name": "A"})
    except EinstellungsFehler:
        pytest.fail("Verweigerung darf nicht als EinstellungsFehler gesammelt werden")
    except VerweigertFehler:
        pass


def test_k_m2_bandfilter_untere_muss_unter_oberer_eckfrequenz_liegen() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler, match="muss kleiner sein"):
        geraet.setze_parameter(
            {
                "kanal.1.filter_typ": "Bandpass",
                "kanal.1.filter_guete": "High",
                "kanal.1.filter_eckfrequenz_hz": 300.0,
                "kanal.1.filter_eckfrequenz2_hz": 200.0,
            }
        )
    assert fake.erzeugte_filter == []


def _alter_filter(fake: FakePsv, **props: Any) -> None:
    basis: dict[str, Any] = {"Type": 0, "Name": "alt", "CutoffFreq": 50.0}
    fake.kanaele[0]._props["DigitalFilter"] = FakeKnoten(
        "DigitalFilter", fake.welt, {**basis, **props}
    )


def test_k_m2_guetewechsel_scheitert_nicht_an_unlesbarer_quality() -> None:
    geraet, fake, _ = _geraet()
    _alter_filter(fake)  # Quality nicht vorhanden (nicht lesbar)
    geraet.setze_parameter({"kanal.1.filter_guete": "High"})
    (neu,) = fake.erzeugte_filter
    assert neu.Quality == 3
    assert neu.CutoffFreq == 50.0


def test_k_m2_unlesbare_quality_ohne_angabe_ist_fail_closed() -> None:
    geraet, fake, _ = _geraet()
    _alter_filter(fake)
    with pytest.raises(EinstellungsFehler, match="Güte des aktuellen Filters"):
        geraet.setze_parameter({"kanal.1.filter_eckfrequenz_hz": 70.0})
    assert fake.erzeugte_filter == []


# --- K-M2b: Rückfall S4, Lesewege, Fehlerzweige (Abdeckung) --------------------------------


def _rueckfall_geraet(**psv: Any) -> tuple[PsvComGeraet, FakePsv]:
    welt = Welt()
    fake = baue_psv(welt, validator=False, **psv)
    fake.filter_typen.update(FILTER_TYPEN)
    geraet = PsvComGeraet(
        FakeBindung(fake),
        ComKonfiguration(
            betriebsart=ComBetriebsart.MESSEN,
            messdaten_wurzel=WURZEL,
            validator_rueckfall_direkt=True,
            filter_progids=FILTER_PROGIDS,
            existiert=lambda p: p in welt.dateien,
        ),
    )
    geraet.verbinde()
    return geraet, fake


def test_k_m2b_rueckfall_s4_schreibt_vorab_nichts_bei_unzulaessigem_block() -> None:
    geraet, fake = _rueckfall_geraet()
    vorher = fake.fft.Lines
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter({"fft.linien": 1600, "fft.start_frequenz_hz": 10.0})
    assert set(exc.value.felder) == {"fft.linien", "fft.start_frequenz_hz"}
    assert "nichts geschrieben" in exc.value.felder["fft.linien"]
    assert exc.value.gesetzt == ()
    assert fake.fft.Lines == vorher
    assert not [o for o in fake.welt.schreibende() if o.startswith("FftProperties")]


def test_k_m2b_rueckfall_s4_nur_linien_wird_direkt_geschrieben() -> None:
    geraet, fake = _rueckfall_geraet()
    geraet.setze_parameter({"fft.linien": 1600})
    assert fake.fft.Lines == 1600
    assert "FftProperties.Lines:set" in fake.welt.schreibende()


def test_k_m2b_fft_uebernahme_scheitert_alle_felder_gescheitert() -> None:
    geraet, fake, _ = _geraet()
    fake.welt.fehler[("FftProperties", "FftAcqPropertiesValidator")] = FakeComError("abgelehnt")
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter({"fft.linien": 800, "fft.ueberlappung_prozent": 25.0})
    assert set(exc.value.felder) == {"fft.linien", "fft.ueberlappung_prozent"}
    assert exc.value.gesetzt == ()


def test_k_m2b_automatisches_von_bis_scheitert_verwirft_block() -> None:
    geraet, fake, _ = _geraet()
    fake.welt.fehler[("FftValidator", "StartFrequency")] = FakeComError("Von abgelehnt")
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter({"fft.bandbreite_hz": 5000.0, "fft.linien": 800})
    assert set(exc.value.felder) == {"fft.bandbreite_hz", "fft.linien"}
    assert "FftProperties.FftAcqPropertiesValidator:set" not in fake.welt.schreibende()


def test_k_m2b_frequenzbereich_vorab_ohne_schreiben() -> None:
    geraet, fake, _ = _geraet()
    for parameter, text in (
        ({"fft.start_frequenz_hz": 3000.0, "fft.end_frequenz_hz": 2000.0}, "Von"),
        ({"fft.bandbreite_hz": 2500.0, "fft.end_frequenz_hz": 3000.0}, "über der Bandbreite"),
        ({"fft.bandbreite_hz": 2500.0, "fft.start_frequenz_hz": 2500.0}, "nicht unter"),
    ):
        with pytest.raises(EinstellungsFehler, match=text):
            geraet.setze_parameter(parameter)
    assert not [o for o in fake.welt.schreibende() if o.startswith("FftValidator")]


def test_k_m2b_anzeigefelder_lesen() -> None:
    geraet, _, _ = _geraet()
    ist = geraet.lies_parameter(
        [
            "allgemein.modus",
            "allgemein.auto_nachmessen_moeglich",
            "kanal.1.einheit",
            "kanal.1.fensterparameter",
            "kanal.1.fenster_rms_korrektur",
            "kanal.1.signalverzoegerung_s",
            "hardware.teds_sensoren",
            "trigger.vortrigger_moeglich",
            "fft.abtastfrequenz_hz",
            "vibrometer.clear_modus",
            "vibrometer.overrun",
        ]
    )
    assert ist["kanal.1.fensterparameter"] == "10.0"
    assert ist["hardware.teds_sensoren"] == "Sensor A"
    assert ist["allgemein.modus"] == "Time" or isinstance(ist["allgemein.modus"], str)
    assert ist["vibrometer.clear_modus"] == "0"
    assert ist["trigger.vortrigger_moeglich"] is True


def test_k_m2b_nicht_lesbare_felder_werden_je_feld_gemeldet() -> None:
    geraet, _, _ = _geraet()
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.lies_parameter(["kanal.1.invertiert", "kanal.1.name", "kanal.9.name"])
    assert set(exc.value.felder) == {"kanal.1.invertiert", "kanal.9.name"}
    assert exc.value.werte is not None
    assert "kanal.1.name" in exc.value.werte


def test_k_m2b_unbekannter_und_alter_schluessel() -> None:
    geraet, _, _ = _geraet()
    for schluessel in ("kanal.1", "kanal.0.name", "kanal.x.name", "fft"):
        with pytest.raises(GeraeteFehler):
            geraet.lies_parameter([schluessel])
    with pytest.raises(GeraeteFehler):
        geraet.lies_parameter([5])  # type: ignore[list-item]


def test_k_m2b_vibrometer_zwei_felder_nutzen_den_gleichen_weg() -> None:
    geraet, fake, _ = _geraet(VibrometerWeg.CONTROLLER)
    ist = geraet.lies_parameter(["vibrometer.messbereich", "vibrometer.trackingfilter"])
    assert ist == {"vibrometer.messbereich": "1 m/s", "vibrometer.trackingfilter": "Aus"}
    zaehler = [o for o in fake.welt.ops() if o == "Controller.Settings:get"]
    assert len(zaehler) == 1


def test_k_m2b_vibrometer_bereichsliste_fehlerfaelle() -> None:
    for fehler_typ, name in (("DecoderRanges", "Count"), ("DecoderRange", "Name")):
        geraet, fake, _ = _geraet()
        if name == "Count":
            fake.welt.fehler[(fehler_typ, name)] = FakeComError("kaputt")
        else:
            fake.welt.fehler[(fehler_typ, name)] = FakeComError("kaputt")
        stufen = geraet.lies_geraetestufen()
        assert stufen.messbereiche is None
        assert stufen.trackingfilter == ("Aus", "Schmal", "Breit")


def test_k_m2b_geraetestufen_bei_unlesbarem_validator() -> None:
    geraet, fake, _ = _geraet()
    fake.welt.fehler[("FftValidator", "AvailableLines")] = FakeComError("weg")
    fake.welt.fehler[("ChannelsProperties", "Count")] = FakeComError("weg")
    stufen = geraet.lies_geraetestufen()
    assert stufen.linien is None
    assert stufen.kanal_anzahl is None


def test_k_m2b_filter_regeln_none_und_lowpass() -> None:
    geraet, fake, _ = _geraet()
    with pytest.raises(EinstellungsFehler, match="weder Güte noch Eckfrequenz"):
        geraet.setze_parameter({"kanal.1.filter_typ": "None", "kanal.1.filter_guete": "High"})
    with pytest.raises(EinstellungsFehler, match="Zweite Eckfrequenz gibt es nur"):
        geraet.setze_parameter(
            {
                "kanal.1.filter_typ": "Lowpass",
                "kanal.1.filter_guete": "High",
                "kanal.1.filter_eckfrequenz_hz": 10.0,
                "kanal.1.filter_eckfrequenz2_hz": 20.0,
            }
        )
    with pytest.raises(EinstellungsFehler, match="Zweite Eckfrequenz fehlt"):
        geraet.setze_parameter(
            {
                "kanal.1.filter_typ": "Notch",
                "kanal.1.filter_guete": "High",
                "kanal.1.filter_eckfrequenz_hz": 10.0,
            }
        )
    with pytest.raises(EinstellungsFehler, match="Güte fehlt"):
        geraet.setze_parameter(
            {"kanal.1.filter_typ": "Lowpass", "kanal.1.filter_eckfrequenz_hz": 5.0}
        )
    assert fake.erzeugte_filter == []


def test_k_m2b_filter_lesen_band_und_unbekannter_typ() -> None:
    geraet, fake, _ = _geraet()
    geraet.setze_parameter(
        {
            "kanal.1.filter_typ": "Notch",
            "kanal.1.filter_guete": "Low",
            "kanal.1.filter_eckfrequenz_hz": 50.0,
            "kanal.1.filter_eckfrequenz2_hz": 60.0,
        }
    )
    assert geraet.lies_parameter(
        ["kanal.1.filter_typ", "kanal.1.filter_eckfrequenz_hz", "kanal.1.filter_eckfrequenz2_hz"]
    ) == {
        "kanal.1.filter_typ": "Notch",
        "kanal.1.filter_eckfrequenz_hz": 50.0,
        "kanal.1.filter_eckfrequenz2_hz": 60.0,
    }
    # Typwechsel Band -> Lowpass ohne zweite Eckfrequenz-Angabe, Eckfrequenz angegeben
    geraet.setze_parameter(
        {
            "kanal.1.filter_typ": "Lowpass",
            "kanal.1.filter_eckfrequenz_hz": 70.0,
        }
    )
    with pytest.raises(EinstellungsFehler, match="nicht anwendbar"):
        geraet.lies_parameter(["kanal.1.filter_eckfrequenz2_hz"])
    _alter_filter_typ(fake, 99)
    with pytest.raises(EinstellungsFehler, match="unbekannter Wert"):
        geraet.lies_parameter(["kanal.1.filter_typ"])
    with pytest.raises(EinstellungsFehler, match="unbekannter Wert"):
        geraet.setze_parameter({"kanal.1.filter_guete": "High"})


def _alter_filter_typ(fake: FakePsv, typ: int) -> None:
    fake.kanaele[0]._props["DigitalFilter"] = FakeKnoten("DigitalFilter", fake.welt, {"Type": typ})


def test_k_m2b_filter_zuweisung_scheitert_je_kanal_block() -> None:
    geraet, fake, _ = _geraet()
    fake.welt.fehler[("Channel", "DigitalFilter")] = FakeComError("Filter abgelehnt")
    with pytest.raises(EinstellungsFehler) as exc:
        geraet.setze_parameter(
            {
                "kanal.1.filter_typ": "Lowpass",
                "kanal.1.filter_guete": "High",
                "kanal.1.filter_eckfrequenz_hz": 10.0,
                "kanal.2.name": "B",
            }
        )
    assert set(exc.value.felder) == {
        "kanal.1.filter_typ",
        "kanal.1.filter_guete",
        "kanal.1.filter_eckfrequenz_hz",
    }
    assert exc.value.gesetzt == ("kanal.2.name",)


def test_k_m2b_modus_und_vibrometer_lesen_fehlerzweige() -> None:
    geraet, _, _ = _geraet(VibrometerWeg.PROPERTIES, vibrometer="")
    with pytest.raises(EinstellungsFehler, match=r"nicht erreichbar|nicht verfügbar|HasVibro"):
        geraet.lies_parameter(["vibrometer.clear_modus"])
    geraet2, _, _ = _geraet(VibrometerWeg.AUTO, vibrometer="")
    with pytest.raises(EinstellungsFehler, match="nicht erreichbar"):
        geraet2.lies_parameter(["vibrometer.messbereich"])


def test_k_m2b_teds_ohne_hardware_ist_fehler() -> None:
    geraet, _, _ = _geraet(hardware=False)
    with pytest.raises(EinstellungsFehler, match="Hardware nicht verfügbar"):
        geraet.lies_parameter(["hardware.teds_sensoren"])
