"""R-090 (PL-090 M4): Skript-Schnittstelle ``setze_einstellungen`` gegen den Simulator."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from skript_hilfen import an_sync, oeffne_sync, set_datei

from ldv_automation.domaene import Messung
from ldv_automation.geraet.simulator import SimulatorKonfiguration
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import EinstellungenFehlgeschlagen, SkriptFehler


def test_a1_skript_setzt_und_liest_zurueck(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        e = s.setze_einstellungen(
            {"kanal.2.aktiv": False}, fft__linien=1600, mittelung__typ="Magnitude"
        )
        assert e.ok and e.status == "gesetzt"
        felder = {f.schluessel: (f.soll, f.ist, f.status) for f in e.felder}
        assert felder == {
            "mittelung.typ": ("Magnitude", "Magnitude", "gesetzt"),
            "kanal.2.aktiv": (False, False, "gesetzt"),
            "fft.linien": (1600, 1600, "gesetzt"),
        }
        assert all(v[2] == "gesetzt" and v[0] == v[1] for v in felder.values())
        assert len(s.einstellungskatalog) == 78


def test_a4_nur_lesen_wird_mit_klarer_meldung_abgelehnt(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen(fft__aufloesung_hz=1.0)
        assert info.value.ergebnis.status == "abgelehnt"
        assert "nur Anzeige" in str(info.value) and "fft.aufloesung_hz" in str(info.value)
        assert isinstance(info.value, SkriptFehler)
        # nicht streng: Ergebnis statt Ausnahme
        e = s.setze_einstellungen({"generator.amplitude_v": 1.0}, streng=False)
        assert e.status == "abgelehnt" and "Generator" in (e.meldung or "")


def test_a3_nicht_gestoppt_wirft_und_schreibt_nichts(tmp_path: Path) -> None:
    huelle, _, fabrik = an_sync(tmp_path, konfiguration=SimulatorKonfiguration(fremde_messung=True))
    with huelle as s:
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen(fft__linien=1600)
        assert info.value.ergebnis.status == "abgelehnt"
        assert "nicht gestoppt" in str(info.value)
    assert not any(n == "setze_parameter" for n, _ in fabrik.erzeugt[0].aufrufe)


def test_teilfehler_wirft_mit_teilzustand(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen({"kanal.1.eingangsbereich_v": 10.0, "kanal.2.aktiv": False})
        e = info.value.ergebnis
        assert e.status == "teilweise" and e.teilzustand
        assert {f.schluessel: f.status for f in e.felder} == {
            "kanal.1.eingangsbereich_v": "fehler",
            "kanal.2.aktiv": "gesetzt",
        }
        assert "kanal.1.eingangsbereich_v" in str(info.value)


def test_abweichung_wirft_streng_und_liefert_sonst_das_ergebnis(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen(trigger__quelle="External")
        assert info.value.ergebnis.status == "abweichung"
        e = s.setze_einstellungen(trigger__quelle="External", streng=False)
        assert e.status == "abweichung" and e.felder[0].ist != "External"


def test_aufrufregeln(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        with pytest.raises(ValueError, match="keine Werte"):
            s.setze_einstellungen()
        with pytest.raises(ValueError, match="doppelt"):
            s.setze_einstellungen({"fft.linien": 800}, fft__linien=800)


def test_laufender_durchgang_sperrt_einstellungen(tmp_path: Path) -> None:
    """Der Start ist noch nicht verarbeitet (Sitzung sieht ``BEREIT``); die Steuerung lehnt ab."""
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        durchgang = s.starte_trockenlauf()
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen(fft__linien=1600)
        assert info.value.ergebnis.status == "abgelehnt"
        assert "Durchgang" in str(info.value) and "nichts geschrieben" in str(info.value)
        durchgang.warte(streng=False)


def test_a5_trockenlauf_mit_eigenen_einstellungen_und_protokoll(tmp_path: Path) -> None:
    """Schnittstelle für M5: setzen, dann Trockenlauf; Soll/Ist/Status stehen im Messprotokoll."""
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        s.setze_einstellungen(fft__linien=1600, kanal__3__aktiv=False)
        s.messung("Platte", set_datei(tmp_path))
        bericht = s.trockenlauf()
        (protokoll,) = bericht.lese_messprotokolle()
    feld = protokoll["einstellungen"]
    assert isinstance(feld, dict)
    zeilen = {z["schluessel"]: z for z in feld["angewendet"]["felder"]}
    assert zeilen["fft.linien"]["soll"] == 1600 and zeilen["fft.linien"]["status"] == "gesetzt"
    assert zeilen["kanal.3.aktiv"]["ist"] is False
    assert protokoll["schema_version"] == 3 and protokoll["quelle"] == "skript"
    json.dumps(protokoll, allow_nan=False)


def test_verweigerung_in_nur_lesen_wirft(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.NUR_LESEN) as s:
        with pytest.raises(EinstellungenFehlgeschlagen) as info:
            s.setze_einstellungen(fft__linien=1600)
        assert info.value.ergebnis.status == "abgelehnt"
        assert "verweigert" in str(info.value)


def test_r091_messung_ohne_set_trockenlauf_und_protokoll(tmp_path: Path) -> None:
    """R-091: Trockenlauf ohne .set; Einstellungen und Quelle stehen im Messprotokoll."""
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        s.setze_einstellungen(fft__linien=1600)
        ref = s.messung("Platte")  # ohne .set
        eintrag = s.sitzung.warteschlange.hole(ref.id)
        assert isinstance(eintrag, Messung) and eintrag.einstellungsdatei is None
        bericht = s.trockenlauf()
        (protokoll,) = bericht.lese_messprotokolle()
    assert protokoll["einstellungsdatei"] == {"pfad": None, "sha256": None, "quelle": "neu"}
    assert protokoll["fehler"] is None
    gruppen = protokoll["einstellungen_ist"]["gruppen"]  # type: ignore[index]
    assert gruppen["fft"]["linien"] == 1600
    assert protokoll["schema_version"] == 3
    json.dumps(protokoll, allow_nan=False)
