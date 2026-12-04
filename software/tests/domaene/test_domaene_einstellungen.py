"""Tests des Einstellungskatalogs (R-090, PL-090 M1)."""

from __future__ import annotations

import math

import pytest

from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG as K,
)
from ldv_automation.domaene.einstellungen import (
    REIHENFOLGE_REITER,
    Einstellungskatalog,
    EinstellungsSpec,
    EnumWert,
    GeraeteStufen,
)
from ldv_automation.domaene.parameter import KATALOG

STUFEN = GeraeteStufen(
    bandbreiten_hz=(1000.0, 5000.0, 6250.0),
    linien=(400, 800),
    messbereiche=("20 mm/s", "100 mm/s"),
    trackingfilter=("Aus", "1 kHz"),
    kanal_anzahl=9,
)


def _spec(schluessel: str = "a.b", **kw: object) -> EinstellungsSpec:
    basis: dict[str, object] = {
        "schluessel": schluessel,
        "reiter": "Allgemein",
        "com_gruppe": "allgemein",
        "com_property": "X",
        "typ": "bool",
    }
    basis.update(kw)
    return EinstellungsSpec(**basis)  # type: ignore[arg-type]


# --- A1: Abdeckung, Metadaten ---


def test_alle_neun_reiter_belegt() -> None:
    assert set(REIHENFOLGE_REITER) == {e.reiter for e in K.eintraege()}
    for reiter in REIHENFOLGE_REITER:
        assert K.eintraege(reiter), reiter


@pytest.mark.parametrize(
    "schluessel",
    [
        "allgemein.modus", "mittelung.typ", "mittelung.anzahl", "allgemein.auto_nachmessen",
        "allgemein.auto_nachmessen_bereich", "allgemein.pca", "kanal.<i>.aktiv",
        "kanal.<i>.referenz", "kanal.<i>.referenzpunkt_index", "kanal.<i>.richtung",
        "kanal.<i>.eingangsbereich_v", "kanal.<i>.kopplung", "kanal.<i>.impedanz_ohm",
        "kanal.<i>.iepe", "kanal.<i>.groesse", "kanal.<i>.kalibrierfaktor_si_je_v",
        "kanal.<i>.einheit", "kanal.<i>.invertiert", "kanal.<i>.name", "kanal.<i>.kurzname",
        "hardware.teds_sensoren", "kanal.<i>.filter_typ", "kanal.<i>.filter_guete",
        "kanal.<i>.filter_eckfrequenz_hz", "kanal.<i>.intdiff_groesse", "fft.bandbreite_hz",
        "fft.linien", "fft.start_frequenz_hz", "fft.end_frequenz_hz", "fft.ueberlappung_prozent",
        "fft.abtastfrequenz_hz", "fft.messzeit_s", "fft.aufloesung_hz", "kanal.<i>.fensterfunktion",
        "kanal.<i>.fensterparameter", "trigger.quelle", "trigger.flanke", "trigger.pegel_prozent",
        "trigger.vortrigger_prozent", "trigger.analog_quellkanal", "trigger.phase_aus_referenz",
        "trigger.gate_aux_in", "kanal.<i>.se_aktiv", "se.modus", "se.speckle_tracking",
        "vibrometer.messbereich", "vibrometer.trackingfilter", "generator.aktiv",
        "generator.signalform", "generator.amplitude_v", "generator.offset_v",
        "generator.einschwingzeit_s", "generator.signal_begrenzen",
    ],
)  # fmt: skip
def test_o15_felder_im_katalog(schluessel: str) -> None:
    assert K.vorlage(schluessel).schluessel == schluessel


def test_jeder_eintrag_hat_vollstaendige_metadaten() -> None:
    for e in K:
        assert e.reiter in REIHENFOLGE_REITER
        assert e.com_gruppe and e.beschreibung and e.quelle, e.schluessel
        assert e.com_property or not e.lesbar, e.schluessel  # ohne Property kein Lesen
        assert e.schreibbarkeit in ("schreibbar", "nur_lesen", "nur_anregung")


def test_nur_anzeige_felder_laut_vorgabe() -> None:
    for k in (
        "kanal.<i>.fensterparameter", "kanal.<i>.invertiert", "hardware.teds_sensoren",
        "trigger.gate_aux_in", "generator.signal_begrenzen", "allgemein.modus",
    ):  # fmt: skip
        e = K.vorlage(k)
        assert e.ist_anzeige and e.staging == "kein", k


def test_vibrometer_nur_messbereich_und_trackingfilter_schreibbar() -> None:
    schreibbar = {e.schluessel for e in K.eintraege("Vibrometer") if not e.ist_anzeige}
    assert schreibbar == {"vibrometer.messbereich", "vibrometer.trackingfilter"}


def test_generator_felder_nur_anregung() -> None:
    gen = [e for e in K.eintraege("Generator") if not e.ist_anzeige]
    assert gen
    assert all(e.schreibbarkeit == "nur_anregung" for e in gen)
    with pytest.raises(ValueError, match="Anregungsfenster"):
        K.pruefe({"generator.amplitude_v": 0.1})


def test_schreibbar_nur_ausserhalb_anzeige_und_generator() -> None:
    for e in K:
        if e.schreibbarkeit == "schreibbar":
            assert e.reiter != "Generator"
            assert e.staging in ("direkt", "validator", "objekt")


# --- A4: kein Schreibrecht ohne Leserecht ---


def test_kein_schreibrecht_ohne_leserecht_im_katalog() -> None:
    for e in K:
        if e.schreibbarkeit != "nur_lesen":
            assert e.lesbar and e.com_property, f"{e.schluessel}: Schreibrecht ohne Leserecht"


def test_konstruktor_verweigert_schreibrecht_ohne_leserecht() -> None:
    with pytest.raises(ValueError, match="Leserecht"):
        _spec(lesbar=False)
    with pytest.raises(ValueError, match="Leserecht"):
        _spec(lesbar=False, schreibbarkeit="nur_anregung")
    _spec(lesbar=False, schreibbarkeit="nur_lesen", staging="kein")  # Anzeige ohne COM-Weg ok


def test_konstruktor_weitere_invarianten() -> None:
    with pytest.raises(ValueError, match="Staging"):
        _spec(schreibbarkeit="nur_lesen")
    with pytest.raises(ValueError, match="Staging"):
        _spec(staging="kein")
    with pytest.raises(ValueError, match="Enum ohne Werte"):
        _spec(typ="enum")
    with pytest.raises(ValueError, match="Werte nur bei Enum"):
        _spec(werte=(EnumWert("a", 0),))


# --- A2: bestehende vier Schlüssel unverändert ---


@pytest.mark.parametrize(
    "schluessel", ["fft.bandbreite_hz", "fft.linien", "mittelung.anzahl", "mittelung.typ"]
)
def test_bestehende_schluessel_wie_im_alten_katalog(schluessel: str) -> None:
    alt = KATALOG.spec(schluessel)
    neu = K.vorlage(schluessel)
    assert (neu.com_gruppe, neu.einheit) == (alt.com_gruppe, alt.einheit)
    if alt.typ == "str":
        assert neu.typ == "enum"
        assert tuple(w.name for w in neu.werte) == alt.erlaubt
    else:
        assert neu.typ == alt.typ
        assert (neu.minimum, neu.maximum, neu.minimum_exklusiv) == (
            alt.minimum, alt.maximum, alt.minimum_exklusiv,
        )  # fmt: skip


def test_bestehende_schluessel_gleiche_pruefung() -> None:
    for schl, wert in [
        ("fft.bandbreite_hz", 0.0), ("fft.bandbreite_hz", 5000), ("fft.linien", 0),
        ("fft.linien", 2.0), ("mittelung.anzahl", 2), ("mittelung.anzahl", 10001),
        ("mittelung.anzahl", 3), ("mittelung.typ", "Off"), ("mittelung.typ", "off"),
        ("fft.linien", True), ("mittelung.anzahl", math.nan),
    ]:  # fmt: skip
        try:
            erwartet: object = KATALOG.spec(schl).pruefe(wert)
        except ValueError:
            erwartet = ValueError
        try:
            # Stufenlisten ausgeklammert: das ursprüngliche Verhalten kennt keine
            neu_spec = K.vorlage(schl)
            if neu_spec.stufen_quelle:
                neu: object = neu_spec._zahlenspec().pruefe(wert)
            else:
                neu = neu_spec.pruefe(wert)
        except ValueError:
            neu = ValueError
        assert neu == erwartet, (schl, wert)


def test_alter_katalog_unveraendert() -> None:
    assert sorted(s.schluessel for s in KATALOG) == [
        "fft.bandbreite_hz", "fft.linien", "mittelung.anzahl", "mittelung.typ",
    ]  # fmt: skip


# --- A3: Validierung und Randfälle ---


def test_bool_streng() -> None:
    e = K.vorlage("allgemein.pca")
    assert e.pruefe(True) is True
    for schlecht in (1, 0, "True", None, 1.0):
        with pytest.raises(ValueError, match="bool erwartet"):
            e.pruefe(schlecht)


def test_enum_falscher_name_und_typ() -> None:
    e = K.vorlage("trigger.quelle")
    assert e.pruefe("Internal") == "Internal"
    for schlecht in ("internal", "", 3, None, ("Off",)):
        with pytest.raises(ValueError, match="nicht in"):
            e.pruefe(schlecht)
    assert e.com_wert("Analog") == 2
    assert e.enum_name(3) == "Internal"
    assert e.enum_name(99) is None
    with pytest.raises(ValueError, match="kein Enum-Name"):
        e.com_wert("Intern")


@pytest.mark.parametrize("schlecht", [math.nan, math.inf, -math.inf, "5", None, True])
def test_zahl_nan_inf_typ(schlecht: object) -> None:
    with pytest.raises(ValueError):
        K.vorlage("trigger.pegel_prozent").pruefe(schlecht)


def test_zahl_grenzen_trigger_pegel() -> None:
    e = K.vorlage("trigger.pegel_prozent")
    assert e.pruefe(99) == 99.0
    assert e.pruefe(-99.0) == -99.0
    for schlecht in (99.01, -99.01, 1e308 * 10):
        with pytest.raises(ValueError):
            e.pruefe(schlecht)


def test_zahl_exklusives_minimum_und_ganzzahl() -> None:
    with pytest.raises(ValueError):
        K.vorlage("kanal.<i>.eingangsbereich_v").pruefe(0.0)
    assert K.vorlage("kanal.<i>.eingangsbereich_v").pruefe(0.5) == 0.5
    assert K.vorlage("kanal.<i>.referenzpunkt_index").pruefe(1) == 1
    for schlecht in (0, 1.5):
        with pytest.raises(ValueError):
            K.vorlage("kanal.<i>.referenzpunkt_index").pruefe(schlecht)


def test_text_laenge() -> None:
    e = K.vorlage("kanal.<i>.kurzname")
    assert e.pruefe("Ref1") == "Ref1"
    for schlecht in ("", "Ref12"):
        with pytest.raises(ValueError, match="Länge"):
            e.pruefe(schlecht)
    with pytest.raises(ValueError, match="Text erwartet"):
        e.pruefe(5)
    with pytest.raises(ValueError, match="Länge"):
        K.vorlage("kanal.<i>.name").pruefe("")


def test_float_liste() -> None:
    e = K.vorlage("kanal.<i>.fensterparameter")
    assert e.pruefe([10, 5.5]) == (10.0, 5.5)
    assert e.pruefe(()) == ()
    for schlecht in ([math.nan], [True], "ab", None, [1, "x"]):
        with pytest.raises(ValueError, match="Liste endlicher"):
            e.pruefe(schlecht)


def test_stufe_bandbreite_vom_geraet() -> None:
    e = K.vorlage("fft.bandbreite_hz")
    assert e.pruefe(5000, STUFEN) == 5000.0
    assert e.pruefe(5000.0 * (1 + 1e-12), STUFEN) == 5000.0 * (1 + 1e-12)  # innerhalb isclose
    with pytest.raises(ValueError, match="keine vom Gerät gemeldete Stufe"):
        e.pruefe(5600.0, STUFEN)  # 5600 Hz: am Gerät nicht übernommen (Laborbuch)
    with pytest.raises(ValueError, match="nicht bekannt"):
        e.pruefe(5000.0)
    with pytest.raises(ValueError, match="nicht bekannt"):
        e.pruefe(5000.0, GeraeteStufen())


def test_stufe_linien_und_vibrometer() -> None:
    assert K.vorlage("fft.linien").pruefe(800, STUFEN) == 800
    with pytest.raises(ValueError, match="Stufe"):
        K.vorlage("fft.linien").pruefe(600, STUFEN)
    assert K.vorlage("vibrometer.messbereich").pruefe("20 mm/s", STUFEN) == "20 mm/s"
    with pytest.raises(ValueError, match="Stufe"):
        K.vorlage("vibrometer.messbereich").pruefe("50 mm/s", STUFEN)
    with pytest.raises(ValueError, match="nicht bekannt"):
        K.vorlage("vibrometer.trackingfilter").pruefe("Aus")
    with pytest.raises(ValueError, match="Länge"):
        K.vorlage("vibrometer.messbereich").pruefe("", STUFEN)


def test_stimmt_ueberein() -> None:
    assert K.vorlage("allgemein.pca").stimmt_ueberein(True, True)
    assert not K.vorlage("allgemein.pca").stimmt_ueberein(True, 1)
    assert not K.vorlage("allgemein.pca").stimmt_ueberein(True, None)
    assert K.vorlage("trigger.quelle").stimmt_ueberein("Off", "Off")
    assert not K.vorlage("trigger.quelle").stimmt_ueberein("Internal", "Off")  # stilles Aus
    assert not K.vorlage("trigger.quelle").stimmt_ueberein("Off", 0)
    pegel = K.vorlage("trigger.pegel_prozent")
    assert pegel.stimmt_ueberein(10.0, 10.0 * (1 + 1e-12))
    assert not pegel.stimmt_ueberein(10.0, 10.001)
    assert not pegel.stimmt_ueberein(math.nan, math.nan)
    assert not pegel.stimmt_ueberein(True, 1.0)
    assert not pegel.stimmt_ueberein(10**400, 10.0)  # nicht darstellbar, wirft nicht
    assert K.vorlage("kanal.<i>.referenzpunkt_index").stimmt_ueberein(2, 2)
    assert not K.vorlage("kanal.<i>.referenzpunkt_index").stimmt_ueberein(2, 2.0)
    liste = K.vorlage("kanal.<i>.fensterparameter")
    assert liste.stimmt_ueberein((10.0, 5.0), [10.0, 5.0])
    assert not liste.stimmt_ueberein((10.0,), (10.0, 5.0))
    assert not liste.stimmt_ueberein((10.0,), 10.0)
    assert not liste.stimmt_ueberein((10.0,), (11.0,))
    assert K.vorlage("kanal.<i>.name").stimmt_ueberein("a", "a")


# --- Kanalschlüssel ---


def test_kanalschluessel_aufloesen() -> None:
    spec, kanal = K.loese("kanal.3.aktiv", STUFEN)
    assert spec.schluessel == "kanal.<i>.aktiv" and kanal == 3
    assert K.loese("kanal.9.aktiv", STUFEN)[1] == 9
    assert K.loese("fft.linien") == (K.vorlage("fft.linien"), None)


@pytest.mark.parametrize(
    "schlecht",
    ["kanal.0.aktiv", "kanal.-1.aktiv", "kanal.01.aktiv", "kanal.x.aktiv", "kanal.1.gibtsnicht",
     "kanal.<i>.aktiv.x", "kanal..aktiv", "", "fft.gibtsnicht", "kanal.10.aktiv"],
)  # fmt: skip
def test_kanalschluessel_ungueltig(schlecht: str) -> None:
    with pytest.raises(ValueError):
        K.loese(schlecht, STUFEN)


def test_loese_nichttext() -> None:
    with pytest.raises(ValueError, match="Text"):
        K.loese(5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Unbekannte"):
        K.vorlage(None)  # type: ignore[arg-type]


def test_schluessel_fuer() -> None:
    assert K.vorlage("kanal.<i>.aktiv").schluessel_fuer(2) == "kanal.2.aktiv"
    assert K.vorlage("fft.linien").schluessel_fuer() == "fft.linien"
    for schlecht in (None, 0, -1, True, 1.0):
        with pytest.raises(ValueError, match="Kanalindex"):
            K.vorlage("kanal.<i>.aktiv").schluessel_fuer(schlecht)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="nicht kanalbezogen"):
        K.vorlage("fft.linien").schluessel_fuer(1)


# --- Katalog-Prüfung (Schreiben) ---


def test_pruefe_leer_und_nichtzuordnung() -> None:
    assert K.pruefe({}, STUFEN) == {}
    with pytest.raises(ValueError, match="Zuordnung"):
        K.pruefe([("fft.linien", 400)], STUFEN)  # type: ignore[arg-type]


def test_pruefe_normalisiert_und_lehnt_anzeige_ab() -> None:
    ok = K.pruefe(
        {"fft.bandbreite_hz": 5000, "kanal.2.aktiv": False, "trigger.quelle": "Off"}, STUFEN
    )
    assert ok == {"fft.bandbreite_hz": 5000.0, "kanal.2.aktiv": False, "trigger.quelle": "Off"}
    assert isinstance(ok["fft.bandbreite_hz"], float)
    with pytest.raises(ValueError, match="nur Anzeige"):
        K.pruefe({"kanal.1.fensterparameter": (1.0,)}, STUFEN)
    with pytest.raises(ValueError, match="nur Anzeige"):
        K.pruefe({"allgemein.modus": "Fft"}, STUFEN)
    with pytest.raises(ValueError, match="Unbekannte"):
        K.pruefe({"unbekannt": 1}, STUFEN)
    with pytest.raises(ValueError, match="Kanal 10 existiert nicht"):
        K.pruefe({"kanal.10.aktiv": True}, STUFEN)


# --- Reihenfolge der Abhängigkeiten ---


def test_reihenfolge_frequenz_und_vibrometer() -> None:
    gewuenscht = [
        "vibrometer.messbereich", "fft.end_frequenz_hz", "fft.start_frequenz_hz", "fft.linien",
        "fft.bandbreite_hz", "mittelung.anzahl", "mittelung.typ",
    ]  # fmt: skip
    ordnung = K.schreibreihenfolge(gewuenscht)
    pos = {k: i for i, k in enumerate(ordnung)}
    assert sorted(ordnung) == sorted(gewuenscht)
    assert (
        pos["fft.bandbreite_hz"]
        < pos["fft.linien"]
        < pos["fft.start_frequenz_hz"]
        < pos["fft.end_frequenz_hz"]
    )
    assert pos["fft.bandbreite_hz"] < pos["vibrometer.messbereich"]
    assert pos["mittelung.typ"] < pos["mittelung.anzahl"]


def test_reihenfolge_unvollstaendige_menge_und_leer() -> None:
    assert K.schreibreihenfolge([]) == []
    assert K.schreibreihenfolge(["fft.end_frequenz_hz", "fft.start_frequenz_hz"]) == [
        "fft.start_frequenz_hz",
        "fft.end_frequenz_hz",
    ]
    assert K.schreibreihenfolge(["vibrometer.trackingfilter", "vibrometer.messbereich"]) == [
        "vibrometer.messbereich",
        "vibrometer.trackingfilter",
    ]


def test_reihenfolge_kanaele_und_wildcard() -> None:
    ordnung = K.schreibreihenfolge(
        [
            "se.speckle_tracking",
            "kanal.2.filter_guete",
            "kanal.2.se_aktiv",
            "kanal.1.se_aktiv",
            "kanal.2.filter_typ",
            "kanal.1.referenz",
            "kanal.1.aktiv",
            "kanal.1.kopplung",
            "kanal.1.iepe",
        ],
        STUFEN,
    )
    assert ordnung.index("kanal.1.iepe") < ordnung.index("kanal.1.kopplung")
    pos = {k: i for i, k in enumerate(ordnung)}
    assert pos["kanal.2.filter_typ"] < pos["kanal.2.filter_guete"]
    assert pos["kanal.1.aktiv"] < pos["kanal.1.referenz"]
    assert pos["kanal.1.se_aktiv"] < pos["se.speckle_tracking"]
    assert pos["kanal.2.se_aktiv"] < pos["se.speckle_tracking"]
    assert pos["kanal.1.aktiv"] < pos["kanal.2.filter_typ"]  # Katalogreihenfolge, Kanal aufsteigend
    # deterministisch
    assert ordnung == K.schreibreihenfolge(reversed(ordnung), STUFEN)


def test_reihenfolge_fehler() -> None:
    with pytest.raises(ValueError, match="Doppelte"):
        K.schreibreihenfolge(["fft.linien", "fft.linien"], STUFEN)
    with pytest.raises(ValueError, match="Unbekannte"):
        K.schreibreihenfolge(["fft.gibtsnicht"])
    with pytest.raises(ValueError):
        K.schreibreihenfolge(["kanal.0.aktiv"], STUFEN)


def test_katalog_aufbau_fehler() -> None:
    a = _spec("g.a", abhaengig_von=("g.b",))
    b = _spec("g.b", abhaengig_von=("g.a",))
    with pytest.raises(ValueError, match="doppelt"):
        Einstellungskatalog([a, a])
    with pytest.raises(ValueError, match="unbekannt"):
        Einstellungskatalog([a])
    zyklus = Einstellungskatalog([a, b])
    assert len(zyklus) == 2
    with pytest.raises(ValueError, match="zyklus"):
        zyklus.schreibreihenfolge(["g.a", "g.b"])
    assert zyklus.schreibreihenfolge(["g.a"]) == ["g.a"]


def test_abhaengigkeiten_zeigen_auf_katalogeintraege() -> None:
    # Der Konstruktor prüft das; hier zusätzlich: Modus steht in jeder FFT-Kette zuerst.
    ordnung = [e.schluessel for e in K]
    assert ordnung.index("allgemein.modus") < ordnung.index("fft.bandbreite_hz")
    assert ordnung.index("fft.bandbreite_hz") < ordnung.index("fft.linien")
    assert ordnung.index("fft.linien") < ordnung.index("fft.start_frequenz_hz")
    assert ordnung.index("fft.start_frequenz_hz") < ordnung.index("fft.end_frequenz_hz")


def test_fenster_und_enums_vollstaendig() -> None:
    f = K.vorlage("kanal.<i>.fensterfunktion")
    assert [w.com_wert for w in f.werte] == list(range(9))
    assert f.com_wert("Rectangle") == 0 and f.com_wert("TaperedHanning") == 8
    se = K.vorlage("se.modus")
    assert [w.com_wert for w in se.werte] == [0, 1, 2, 3, 4]
    for e in K:
        if e.typ == "enum":
            assert len({w.name for w in e.werte}) == len(e.werte), e.schluessel
            assert len({w.com_wert for w in e.werte}) == len(e.werte), e.schluessel


# --- K-M1: Kanalindex fail-closed, Wertgrenzen ---


@pytest.mark.parametrize("vorlage", ["kanal.<i>.aktiv", "kanal.<i>.name"])
def test_vorlagenschluessel_wird_abgelehnt(vorlage: str) -> None:
    with pytest.raises(ValueError, match="Kanalindex"):
        K.loese(vorlage, STUFEN)
    with pytest.raises(ValueError, match="Kanalindex"):
        K.pruefe({vorlage: True}, STUFEN)
    with pytest.raises(ValueError, match="Kanalindex"):
        K.schreibreihenfolge([vorlage], STUFEN)


def test_unbekannte_kanalzahl_fail_closed() -> None:
    for geraet in (None, GeraeteStufen(), GeraeteStufen(bandbreiten_hz=(1.0,))):
        with pytest.raises(ValueError, match="Kanalanzahl"):
            K.loese("kanal.999.aktiv", geraet)
        with pytest.raises(ValueError, match="Kanalanzahl"):
            K.pruefe({"kanal.1.aktiv": True}, geraet)
        with pytest.raises(ValueError, match="Kanalanzahl"):
            K.schreibreihenfolge(["kanal.1.aktiv"], geraet)
    with pytest.raises(ValueError, match="existiert nicht"):
        K.loese("kanal.999.aktiv", STUFEN)


def test_kalibrierfaktor_null_und_nichtendlich() -> None:
    e = K.vorlage("kanal.<i>.kalibrierfaktor_si_je_v")
    for schlecht in (0, 0.0, -0.0, math.nan, math.inf):
        with pytest.raises(ValueError):
            e.pruefe(schlecht)
    assert e.pruefe(-987.91) == -987.91  # negativ bleibt zulässig (Inversion ungeklärt)
    assert e.pruefe(987.91) == 987.91


def test_indexfelder_ab_eins() -> None:
    for schl in ("trigger.analog_quellkanal", "kanal.<i>.referenzpunkt_index"):
        e = K.vorlage(schl)
        assert e.pruefe(1) == 1
        for schlecht in (0, -1):
            with pytest.raises(ValueError):
                e.pruefe(schlecht)


def test_name_nur_leerzeichen_abgelehnt() -> None:
    for schl in ("kanal.<i>.name", "kanal.<i>.kurzname"):
        for schlecht in ("", " ", "  \t"):
            with pytest.raises(ValueError, match="Länge"):
                K.vorlage(schl).pruefe(schlecht)
    assert K.vorlage("kanal.<i>.name").pruefe("Ref 1") == "Ref 1"
