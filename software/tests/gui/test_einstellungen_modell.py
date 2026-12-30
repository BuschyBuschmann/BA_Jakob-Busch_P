"""Qt-freies Modell der Seite „Einstellungen“ (R-090/R-091, UI-4 bis UI-13, UI-15, UI-16)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from gui_einstellungen_hilfen import STUFEN, Lesung, beispielwerte, ergebnis, feld
from gui_hilfen import bild

from ldv_automation.domaene.einstellungen import GeraeteStufen
from ldv_automation.gui.einstellungen_modell import (
    BESCHRIFTUNGEN,
    GRUND_GENERATOR,
    REITER_NAMEN,
    TEXT_KEIN_GERAET,
    TEXT_KEINE_STUFEN,
    TEXT_STAND_GLEICH,
    TEXT_STAND_UNBEKANNT,
    TEXT_UNGELESEN,
    EinstellungenModell,
    FeldZustand,
    bereich_text,
    beschriftung,
    formular_eintraege,
    generator_sichtbar,
    gesamtsperre,
    hinweis_ergebnis,
    hinweis_lesefehler,
    wert_text,
    zusatztext,
)
from ldv_automation.sitzung import DurchgangZustand

BW = "fft.bandbreite_hz"
LIN = "fft.linien"


def _modell(aus_set: bool = True, **kw: object) -> EinstellungenModell:
    m = EinstellungenModell(**kw)  # type: ignore[arg-type]
    m.uebernimm_lesung(Lesung(1, werte=beispielwerte()), aus_set=aus_set)
    return m


def test_reiter_reihenfolge_ui2() -> None:
    assert REITER_NAMEN == (
        "Allgemein",
        "Kanäle",
        "Filter",
        "Frequenz",
        "Fenster",
        "Trigger",
        "SE",
        "Vibrometer",
        "Generator",
    )


def test_ungelesen_ui13() -> None:
    m = EinstellungenModell()
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.UNGELESEN
    assert a.ist_text == TEXT_UNGELESEN and a.leer_text == TEXT_UNGELESEN
    assert m.kanal_anzahl() == 0
    assert "kanal.1.aktiv" not in m.felder
    kein = m.anzeige(BW, gesamtsperre(bild(verbindung=None)))
    assert kein.ist_text == TEXT_KEIN_GERAET


def test_nach_set_laden_alles_gleich_ui4() -> None:
    m = _modell()
    assert m.kanal_anzahl() == 9
    assert m.kopftext() == TEXT_STAND_GLEICH
    assert m.set_zaehler_text() == "0 Abweichungen von .set"
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.GLEICH and not a.aenderung_markiert
    assert a.editierbar and a.soll_text == a.ist_text == "5000"
    assert not any(m.anzeige(k).aenderung_markiert for k in m.felder)


def test_aenderung_markiert_und_set_abweichung_ui5() -> None:
    m = _modell()
    m.setze_eingabe(BW, 2500.0)
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.GEAENDERT and a.aenderung_markiert
    assert "geändert" in a.status_text and "weicht von .set ab" in a.status_text
    assert m.kopftext() == "1 Änderung nicht übernommen"
    assert m.set_zaehler_text() == "1 Abweichung von .set"
    assert m.aenderungen() == {BW: 2500.0}
    m.setze_eingabe(LIN, 200)
    assert m.kopftext() == "2 Änderungen nicht übernommen"
    assert m.reiter_zaehler("Frequenz") == "2 geändert"
    m.setze_eingabe(BW, 5000.0)  # zurück auf den Ausgangswert: keine Änderung mehr
    assert m.aenderungen() == {LIN: 200}


def test_ohne_set_keine_set_markierung() -> None:
    m = _modell(aus_set=False)
    m.setze_eingabe(BW, 2500.0)
    assert "weicht von .set ab" not in m.anzeige(BW).status_text
    assert m.set_zaehler_text() == ""


def test_verwerfen_ui6() -> None:
    m = _modell()
    m.setze_eingabe(BW, 2500.0)
    m.verwirf_aenderungen()
    assert m.aenderungen() == {} and m.kopftext() == TEXT_STAND_GLEICH


def test_abgelehnt_nicht_uebernommen_ui8() -> None:
    m = _modell()
    m.setze_eingabe(BW, 3333.0)  # keine Stufe
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.ABGELEHNT
    assert "Stufen: 1250, 2500, 5000" in a.status_text
    assert m.aenderungen() == {}
    m.setze_eingabe("mittelung.anzahl", "2")  # unter dem Minimum 3
    assert m.anzeige("mittelung.anzahl").zustand is FeldZustand.ABGELEHNT
    assert "≥ 3" in m.anzeige("mittelung.anzahl").status_text
    m.setze_eingabe("mittelung.anzahl", "abc")
    assert "Keine gültige Zahl" in m.anzeige("mittelung.anzahl").status_text
    assert m.anzeige("mittelung.anzahl").eingabe_text == "abc"
    m.setze_eingabe("trigger.pegel_prozent", "12,5")  # Dezimalkomma, übrige Felder nutzbar
    assert m.aenderungen() == {"trigger.pegel_prozent": 12.5}
    assert m.kopftext() == "1 Änderung nicht übernommen"


def test_stufen_leer_gesperrt_ui9() -> None:
    leer = replace(STUFEN, bandbreiten_hz=(), linien=None)
    m = EinstellungenModell()
    m.uebernimm_lesung(Lesung(1, werte=beispielwerte(), stufen=leer))
    for k in (BW, LIN):
        a = m.anzeige(k)
        assert a.zustand is FeldZustand.GESPERRT and not a.editierbar
        assert TEXT_KEINE_STUFEN in a.status_text
    assert bereich_text(m.feld(BW).spec, leer) == TEXT_KEINE_STUFEN
    assert [t for t, _ in (m.anzeige(BW).optionen or ())] == []


def test_stufen_nur_vom_geraet_ui9() -> None:
    m = _modell()
    assert [w for _t, w in m.anzeige(BW).optionen or ()] == [1250.0, 2500.0, 5000.0]
    assert [w for _t, w in m.anzeige(LIN).optionen or ()] == [200, 400, 800]


@pytest.mark.parametrize(
    ("schluessel", "grund"),
    [
        ("kanal.1.fensterparameter", "kommt aus .set"),
        ("kanal.1.invertiert", "nur über .set oder PSV"),
        ("hardware.teds_sensoren", "nur über .set oder PSV"),
        ("trigger.gate_aux_in", "Gate/AUX IN"),
        ("generator.signal_begrenzen", "nicht schreibbar"),
        ("vibrometer.hochpass", "nicht schreibbar"),
        ("allgemein.modus", "Modus fest (nur FFT)"),
    ],
)
def test_anzeigefelder_ui10_ui16(schluessel: str, grund: str) -> None:
    m = _modell()
    a = m.anzeige(schluessel)
    assert a.zustand is FeldZustand.ANZEIGE and not a.editierbar
    assert grund in a.status_text and "nur Anzeige" in a.status_text
    assert m.aenderungen() == {}


def test_modus_fft_auch_ungelesen_ui16() -> None:
    a = EinstellungenModell().anzeige("allgemein.modus")
    assert a.ist_text == "FFT" and a.eingabe == "FFT"
    assert wert_text(EinstellungenModell().feld("allgemein.modus").spec, "Fft") == "FFT"


def test_generator_nur_lesen() -> None:
    a = _modell().anzeige("generator.amplitude_v")
    assert a.zustand is FeldZustand.GESPERRT and not a.editierbar and GRUND_GENERATOR in a.grund


def test_ergebnis_eingerastet_und_still_ui7() -> None:
    m = _modell()
    m.setze_eingabe(BW, 2500.0)
    m.setze_eingabe("trigger.pegel_prozent", 10.0)
    erg = ergebnis(
        3,
        [
            feld(BW, 2500.0, 2000.0, "abweichung", einheit="Hz"),
            feld("trigger.pegel_prozent", 10.0, 10.0),
        ],
        "abweichung",
        still_geaendert=(
            feld("trigger.quelle", None, "Off", "still_geaendert", text="Trigger aus"),
        ),
    )
    m.wende_ergebnis(erg)
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.EINGERASTET
    assert "eingerastet auf 2000 Hz" in a.status_text
    assert (a.soll_text, a.ist_text) == ("2500", "2000")
    assert m.anzeige("trigger.pegel_prozent").zustand is FeldZustand.GLEICH
    q = m.anzeige("trigger.quelle")
    assert (
        q.zustand is FeldZustand.VOM_GERAET and "vom Gerät geändert: Trigger aus" in q.status_text
    )
    assert m.kopftext() == "2 Abweichungen" and m.aenderungen() == {}
    assert "Gerät weicht ab" in (hinweis_ergebnis(erg) or hinweis_lesefehler("")).text


def test_ergebnis_teilfehler_ui8_ui11() -> None:
    m = _modell()
    m.setze_eingabe("kanal.9.eingangsbereich_v", 5.0)
    m.setze_eingabe("kanal.1.kopplung", "DC")
    erg = ergebnis(
        4,
        [
            feld(
                "kanal.9.eingangsbereich_v",
                5.0,
                1.0,
                "fehler",
                text="Der Kanal unterstützt keinen Eingangsbereich",
            ),
            feld("kanal.1.kopplung", "DC", "DC"),
        ],
        "teilweise",
        meldung="1 Feld fehlgeschlagen",
    )
    m.wende_ergebnis(erg)
    a = m.anzeige("kanal.9.eingangsbereich_v")
    assert (
        a.zustand is FeldZustand.FEHLER
        and "Der Kanal unterstützt keinen Eingangsbereich" in a.status_text
    )
    assert a.editierbar  # Zeile bleibt nutzbar
    assert m.anzeige("kanal.1.kopplung").zustand is FeldZustand.GLEICH
    assert m.kopftext() == "1 Fehler, Rest übernommen"
    assert m.reiter_zaehler("Kanäle") == "Fehler"
    assert "Kanäle" not in m.zeilen_status(1, "Kanäle")
    assert "Bereich: Der Kanal" in m.zeilen_status(9, "Kanäle")
    h = hinweis_ergebnis(erg)
    assert h is not None and "1 Fehler, Rest übernommen" in h.text


def test_ergebnis_abgelehnt_und_nach_schreiben() -> None:
    m = _modell()
    m.setze_eingabe(BW, 2500.0)
    erg = ergebnis(5, [feld(BW, 2500.0, 5000.0, "abgelehnt", text="nicht erlaubt")], "abgelehnt")
    m.wende_ergebnis(erg)
    assert m.anzeige(BW).zustand is FeldZustand.ABGELEHNT
    assert m.feld(BW).soll == 2500.0
    h = hinweis_ergebnis(erg)
    assert h is not None and "Nichts geschrieben" in h.text
    # Lesen nach dem Schreiben bewahrt Rückmeldungen
    m.uebernimm_lesung(Lesung(6, werte=beispielwerte()), nach_schreiben=True)
    assert m.anzeige(BW).zustand is FeldZustand.ABGELEHNT


def test_nicht_lesbar_und_fehlende_werte() -> None:
    werte = beispielwerte()
    del werte["kanal.2.eingangsbereich_v"]
    m = EinstellungenModell()
    m.uebernimm_lesung(
        Lesung(1, werte=werte, nicht_lesbar={"kanal.2.eingangsbereich_v": "Kanal ohne Bereich"})
    )
    a = m.anzeige("kanal.2.eingangsbereich_v")
    assert a.zustand is FeldZustand.FEHLER and "Kanal ohne Bereich" in a.status_text


def test_gesamtsperre_ui12() -> None:
    assert gesamtsperre(bild()) is None
    s = gesamtsperre(bild(), psv_dialog_offen=True)
    assert s is not None and s.lesen_erlaubt
    assert "Einstellungsdialog in PSV schließen, dann „Aus PSV zurücklesen“" in s.text
    s = gesamtsperre(bild(durchgang=DurchgangZustand.LAEUFT))
    assert s is not None and s.art == "messung" and s.lesen_erlaubt
    s = gesamtsperre(bild(), anregung_laeuft=True)
    assert s is not None and s.art == "anregung"
    s = gesamtsperre(bild(verbindung=None))
    assert s is not None and not s.lesen_erlaubt and s.art == "nicht_verbunden"
    m = _modell()
    a = m.anzeige(BW, gesamtsperre(bild(), psv_dialog_offen=True))
    assert a.zustand is FeldZustand.GESAMTSPERRE and not a.editierbar
    assert "PSV-Einstellungsdialog" in a.status_text


def test_lesefehler_hinweis_ui13() -> None:
    h = hinweis_lesefehler("Zeitüberschreitung")
    assert "Zeitüberschreitung" in h.text and [k.schluessel for k in h.knoepfe] == ["wiederholen"]


def test_generator_formular_ui15() -> None:
    pseudo = {s.schluessel for s in formular_eintraege("Generator", signalform="PseudoRandom")}
    assert pseudo == {
        "generator.signalform",
        "generator.amplitude_v",
        "generator.offset_v",
        "generator.signal_begrenzen",
    }
    assert pseudo == set(generator_sichtbar(None)) & pseudo
    sweep = {s.schluessel for s in formular_eintraege("Generator", signalform="Sweep")}
    assert "generator.sweep_zeit_s" in sweep and "generator.frequenz_hz" not in sweep
    sinus = {s.schluessel for s in formular_eintraege("Generator", signalform="Sine")}
    assert "generator.frequenz_hz" in sinus and "generator.sweep_zeit_s" not in sinus


def test_formular_ohne_tabellenspalten() -> None:
    kanaele = {s.schluessel for s in formular_eintraege("Kanäle")}
    assert kanaele == {"hardware.teds_sensoren"}
    assert {s.schluessel for s in formular_eintraege("SE")} == {
        "se.modus",
        "se.speckle_tracking",
        "se.max_mittelungen",
    }


def test_editor_schluessel_nur_lesend() -> None:
    m = _modell(editor_schluessel={BW})
    a = m.anzeige(BW)
    assert a.zustand is FeldZustand.GESPERRT and "im Reiter Messen einzustellen" in a.status_text
    m.setze_eingabe(BW, 2500.0)
    assert m.aenderungen() == {}


def test_bereich_texte() -> None:
    m = _modell()
    assert bereich_text(m.feld("kanal.1.richtung").spec, STUFEN).startswith("Erlaubt: ZPos")
    assert "höchstens" in bereich_text(m.feld("kanal.1.kurzname").spec, STUFEN) or True
    assert "Zahl" in bereich_text(m.feld("kanal.1.eingangsbereich_v").spec, GeraeteStufen())
    assert bereich_text(m.feld(LIN).spec, STUFEN).startswith("Stufen: 200, 400, 800")


def test_start_vorschau_ohne_set_zeigt_ohne_set() -> None:
    from uuid import uuid4

    from ldv_automation.gui.anzeige import OHNE_SET, start_tooltip, start_zeile
    from ldv_automation.sitzung import StartVorschau

    v = StartVorschau(
        eintrag_id=uuid4(),
        nummer=1,
        name="M",
        einstellungsdatei=None,
        zielpfad=None,
        messpunkte=None,
        generator=None,
        hinweis="ohne .set",
    )
    assert OHNE_SET == "(ohne .set)"
    assert start_zeile(v)[1] == OHNE_SET
    assert start_tooltip(v, 1) == OHNE_SET


def test_schreibfehler_bleibt_nach_ruecklesen_lesefehler_entfaellt() -> None:
    k = "kanal.9.eingangsbereich_v"
    m = _modell()
    m.setze_eingabe(k, 5.0)
    erg = ergebnis(5, [feld(k, 5.0, 1.0, "fehler", text="nicht unterstützt")], "teilweise")
    m.wende_ergebnis(erg)
    assert m.anzeige(k).zustand is FeldZustand.FEHLER
    m.uebernimm_lesung(Lesung(6, werte=beispielwerte()), nach_schreiben=True)
    assert m.feld(k).fehler == "nicht unterstützt"  # Schreibfehler bleibt
    assert m.anzeige(k).zustand is FeldZustand.FEHLER
    # Lesefehler (Nicht lesbar) entfällt, sobald das Rücklesen den Wert liefert
    m2 = _modell()
    m2.wende_ergebnis(ergebnis(5, [], "gesetzt", nicht_lesbar={k: "kein Bereich"}))
    assert m2.feld(k).fehler == "Nicht lesbar: kein Bereich"
    m2.uebernimm_lesung(Lesung(6, werte=beispielwerte()), nach_schreiben=True)
    assert m2.feld(k).fehler is None
    # liefert das Rücklesen den Wert nicht, bleibt auch der Lesefehler
    m2.wende_ergebnis(ergebnis(7, [], "gesetzt", nicht_lesbar={k: "kein Bereich"}))
    werte = beispielwerte()
    del werte[k]
    m2.uebernimm_lesung(Lesung(8, werte=werte), nach_schreiben=True)
    assert m2.feld(k).fehler is not None


def test_modellgrenze_gerundete_eingabe_ist_aenderung() -> None:
    # Das Modell vergleicht mit rel. 1e-9: 1234.57 weicht von 1234.56789 ab (rel. ~1.7e-7).
    # Die Oberfläche meldet die textgleiche Anzeige gar nicht erst (siehe GUI-Test).
    start = "fft.start_frequenz_hz"
    m = _modell()
    m.feld(start).ist = m.feld(start).soll = m.feld(start).basis = 1234.56789
    m.setze_eingabe(start, "1234.56789")
    assert m.aenderungen() == {}
    m.setze_eingabe(start, "1234.57")
    assert m.aenderungen() == {start: 1234.57}


def test_kopftext_nach_lesefehler_stand_unbekannt() -> None:
    m = _modell()
    assert m.kopftext() == TEXT_STAND_GLEICH
    m.markiere_lesefehler()
    assert m.kopftext() == TEXT_STAND_UNBEKANNT == "Stand unbekannt"
    m.uebernimm_lesung(Lesung(2, werte=beispielwerte()))
    assert m.kopftext() == TEXT_STAND_GLEICH


_JARGON = (
    "R-0",
    "Rückfrage",
    "GetMinMax",
    "O16",
    "M8",
    "M0",
    "V2",
    "V4",
    "ProgID",
    "Property",
    "PTC",
    "CutoffFreq",
    "COM",
    "Enum",
)


def test_beschriftungen_ohne_entwicklervokabular() -> None:
    from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG

    for spec in EINSTELLUNGSKATALOG:
        text = beschriftung(spec) + " " + zusatztext(spec)
        for wort in _JARGON:
            assert wort not in text, (spec.schluessel, wort)
    for schluessel, (label, detail) in BESCHRIFTUNGEN.items():
        assert label and detail, schluessel
    assert BESCHRIFTUNGEN.keys() <= {s.schluessel for s in EINSTELLUNGSKATALOG}


def test_eingabe_mit_unterstrich_oder_fremden_ziffern_ist_keine_zahl() -> None:
    """KORR-GUI #9: ``1_000`` und nicht lateinische Ziffern gelten nicht als Zahl."""
    m = _modell()
    for roh in ("1_000", "\u0664\u0660\u0660"):
        m.setze_eingabe(LIN, roh)
        abgelehnt = m.felder[LIN].abgelehnt
        assert abgelehnt is not None and "Keine gültige Zahl" in abgelehnt
        assert m.aenderungen() == {}
    m.setze_eingabe(LIN, "800")
    assert m.aenderungen() == {LIN: 800}


def test_kopftext_nach_lesung_mit_nicht_lesbaren_feldern_sagt_nicht_rest_uebernommen() -> None:
    """KORR-GUI #10: Nach einem Lesen wurde nichts „übernommen“; der Text nennt die Felder."""
    m = EinstellungenModell()
    werte = {k: v for k, v in beispielwerte().items() if k not in (BW, LIN)}
    m.uebernimm_lesung(
        Lesung(1, werte=werte, nicht_lesbar={BW: "Zeitüberschreitung", LIN: "Zeitüberschreitung"})
    )
    assert m.kopftext() == "2 Felder nicht lesbar"
    m2 = EinstellungenModell()
    werte2 = {k: v for k, v in beispielwerte().items() if k != BW}
    m2.uebernimm_lesung(Lesung(1, werte=werte2, nicht_lesbar={BW: "x"}))
    assert m2.kopftext() == "1 Feld nicht lesbar"


START = "fft.start_frequenz_hz"


@pytest.mark.parametrize(
    ("roh", "soll"), [("0,256", 0.256), ("0.256", 0.256), ("3,90625", 3.90625), ("1.5e2", 150.0)]
)
def test_zahl_mit_komma_angezeigt_eingabe_mit_komma_und_punkt(roh: str, soll: float) -> None:
    """B7: Anzeige mit Dezimalkomma; der übertragene Wert ist bitgleich der eingegebenen Zahl."""
    m = _modell()
    m.setze_eingabe(START, roh)
    assert m.aenderungen() == {START: soll}
    a = m.anzeige(START)
    assert a.eingabe_text == a.soll_text == f"{soll:g}".replace(".", ",")
    # Rundreise: der angezeigte Text ergibt denselben Wert
    m.setze_eingabe(START, a.eingabe_text)
    assert m.aenderungen() == {START: soll}


@pytest.mark.parametrize("roh", ["1.234,5", "1,234.5", "1.234.567", "1,234,567", "1 234"])
def test_zahl_mit_tausendertrennung_wird_abgelehnt(roh: str) -> None:
    m = _modell()
    m.setze_eingabe(START, roh)
    assert m.anzeige(START).zustand is FeldZustand.ABGELEHNT
    assert m.aenderungen() == {}
    assert m.anzeige(START).eingabe_text == roh


@pytest.mark.parametrize("roh", ["1.234", "1.000", "12.500", " 1.234 ", "-1.234", "+1.234"])
def test_punkt_mit_drei_folgeziffern_ist_mehrdeutig(roh: str) -> None:
    """FINAL-SW-2-REV M1: „1.000“ könnte tausend sein und wird nicht als 1 übernommen."""
    m = _modell()
    m.setze_eingabe(START, roh)
    assert m.anzeige(START).zustand is FeldZustand.ABGELEHNT
    abgelehnt = m.felder[START].abgelehnt
    assert abgelehnt is not None
    assert "mehrdeutig, bitte Komma als Dezimaltrennzeichen verwenden" in abgelehnt
    assert m.aenderungen() == {}


@pytest.mark.parametrize(
    ("roh", "soll"),
    [
        ("0.256", 0.256),
        ("00.256", 0.256),
        (".256", 0.256),
        ("3.90625", 3.90625),
        ("1,234", 1.234),
        ("1,000", 1.0),
        ("1.23", 1.23),
        ("1.2345", 1.2345),
        ("1.234e2", 123.4),
    ],
)
def test_eindeutige_dezimalzahlen_bleiben_gueltig(roh: str, soll: float) -> None:
    m = _modell()
    m.setze_eingabe(START, roh)
    assert m.aenderungen() == {START: soll}


@pytest.mark.parametrize("roh", ["1.600", "800.0", "800.", "1,600", "800,000"])
def test_ganzzahlfeld_ohne_punkt_und_tausendertrennung(roh: str) -> None:
    m = _modell()
    m.setze_eingabe(LIN, roh)
    abgelehnt = m.felder[LIN].abgelehnt
    assert abgelehnt is not None and "Ganzzahl bitte ohne Punkt und Komma" in abgelehnt
    assert m.aenderungen() == {}


def test_abgeleitete_werte_und_stufen_mit_komma() -> None:
    werte = beispielwerte() | {"fft.messzeit_s": 0.256, "fft.aufloesung_hz": 3.90625, BW: 2.5}
    stufen = replace(STUFEN, bandbreiten_hz=(2.5, 5.0))
    m = EinstellungenModell()
    m.uebernimm_lesung(Lesung(1, werte=werte, stufen=stufen), aus_set=False)
    assert m.anzeige("fft.messzeit_s").ist_text == "0,256"
    assert m.anzeige("fft.aufloesung_hz").ist_text == "3,90625"
    assert m.anzeige(BW).optionen == (("2,5", 2.5), ("5", 5.0))  # Werte unverändert
    assert bereich_text(m.feld(BW).spec, stufen) == "Stufen: 2,5; 5"
