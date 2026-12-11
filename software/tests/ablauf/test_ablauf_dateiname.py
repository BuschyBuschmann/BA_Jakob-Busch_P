"""R-026: frei wählbarer Dateiname einer Messung, Standardname mit Datum, nie überschreiben."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

from ablauf_hilfen import aufbau, messung

from ldv_automation.ablauf.steuerung import DurchgangErgebnis, DurchgangZustand, Fehlerentscheidung
from ldv_automation.domaene.eintraege import Messung, MessungZustand
from ldv_automation.geraet.simulator import ScanFehler, StartFehler

TAG = "2026-11-02"  # Datum der Testuhr (Uhr.jetzt() bei Messstart)
STANDARD = f"{TAG}_Messergebnis"


def _benannt(tmp_path: Path, name: str, dateiname: str | None) -> Messung:
    return replace(messung(tmp_path, name), dateiname=dateiname)


def _dateien(a_ordner: Path, endung: str) -> list[str]:
    return sorted(p.name for p in a_ordner.glob("*" + endung))


def test_a1_ohne_namen_gilt_der_standardname_mit_datum_der_uhr(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "Platte")])
    a.starte()
    a.steuerung.bis_ruhe()
    assert _dateien(a.ordner(), ".svd") == [STANDARD + ".svd"]
    assert a.protokoll(STANDARD)["status"] == "fertig"  # A8: Protokoll trägt denselben Namen
    info = a.steuerung.momentaufnahme().laufinfo[a.ws.eintraege()[0].id]
    assert info.messdatei == str(a.ordner() / (STANDARD + ".svd"))
    assert info.protokolldatei == str(a.ordner() / (STANDARD + ".protokoll.json"))


def test_a2_gewaehlter_name_wird_genau_so_verwendet(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [_benannt(tmp_path, "M1", "Platte oben_1 (neu)"), _benannt(tmp_path, "M2", "Platte.svd")],
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert _dateien(a.ordner(), ".svd") == ["Platte oben_1 (neu).svd", "Platte.svd"]
    assert _dateien(a.ordner(), ".protokoll.json") == [
        "Platte oben_1 (neu).protokoll.json",
        "Platte.protokoll.json",
    ]
    assert a.protokoll("Platte")["status"] == "fertig"


def test_a3_standardname_mit_zaehler_bei_vorhandener_datei(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), messung(tmp_path, "M2")])
    a.starte()
    a.steuerung.schritt()  # Start: Durchgangsordner liegt vor
    fremd = a.ordner() / (STANDARD + ".svd")
    fremd.write_bytes(b"FREMDE DATEN")
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert fremd.read_bytes() == b"FREMDE DATEN"
    assert _dateien(a.ordner(), ".svd") == [
        STANDARD + ".svd",
        STANDARD + "_2.svd",
        STANDARD + "_3.svd",
    ]


def test_a3_gewaehlter_name_vorhanden_ist_fehler_vor_der_messung(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [_benannt(tmp_path, "M1", "Platte")])
    a.starte()
    a.steuerung.schritt()
    fremd = a.ordner() / "Platte.svd"
    fremd.write_bytes(b"FREMDE DATEN")
    vorher = hashlib.sha256(fremd.read_bytes()).hexdigest()
    anzahl = len(a.sim.aufrufe)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert a.ws.eintraege()[0].zustand is MessungZustand.FEHLER
    assert a.sim.aufrufe[anzahl:] == ()  # kein Geräteaufruf
    assert hashlib.sha256(fremd.read_bytes()).hexdigest() == vorher
    fehler = a.protokoll("Platte")["fehler"]
    assert isinstance(fehler, dict) and fehler["art"] == "vorpruefung"
    assert "nie überschreiben" in str(fehler["text"])


def test_doppelter_gewaehlter_name_in_einer_warteschlange_ueberschreibt_nie(
    tmp_path: Path,
) -> None:
    a = aufbau(tmp_path, [_benannt(tmp_path, "M1", "X"), _benannt(tmp_path, "M2", "X")])
    a.starte()
    a.steuerung.bis_ruhe()
    erste = a.ordner() / "X.svd"
    inhalt = erste.read_bytes()
    assert a.ws.eintraege()[0].zustand is MessungZustand.FERTIG
    assert a.ws.eintraege()[1].zustand is MessungZustand.FEHLER
    assert erste.read_bytes() == inhalt


def test_standardname_weicht_einem_spaeter_gewaehlten_namen_aus(tmp_path: Path) -> None:
    gewaehlt = _benannt(tmp_path, "M2", STANDARD)
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), gewaehlt])
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert _dateien(a.ordner(), ".svd") == [STANDARD + ".svd", STANDARD + "_2.svd"]
    assert a.protokoll(STANDARD)["name"] == "M2"  # die gewählte Messung hat den Namen
    assert a.protokoll(STANDARD + "_2")["name"] == "M1"


def test_a8_wiederholung_behaelt_grundnamen_und_ueberschreibt_nie(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2")],
        drehbuch=(ScanFehler(vorgang=0, nach_s=2.0),),
    )
    a.starte()
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    erste = a.ordner() / (STANDARD + ".svd")
    hash_vorher = hashlib.sha256(erste.read_bytes()).hexdigest()
    a.steuerung.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    a.steuerung.bis_ruhe()
    assert a.steuerung.momentaufnahme().ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert hashlib.sha256(erste.read_bytes()).hexdigest() == hash_vorher
    # Protokoll der Wiederholung: derselbe Grundname mit Suffix; M2 bekommt den Zähler
    assert a.protokoll(STANDARD + "_v2")["versuch"] == 2
    assert a.protokoll(STANDARD + "_2")["name"] == "M2"
    assert _dateien(a.ordner(), ".svd") == [
        STANDARD + ".svd",
        STANDARD + "_2.svd",
        STANDARD + "_v2.svd",
    ]


def test_wiederholung_einer_benannten_messung_haengt_v2_an(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [_benannt(tmp_path, "M1", "Gewaehlt")],
        drehbuch=(StartFehler(vorgang=0),),
    )
    a.starte()
    a.steuerung.bis_ruhe()
    a.steuerung.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    a.steuerung.bis_ruhe()
    assert a.protokoll("Gewaehlt")["status"] == "fehler"
    assert a.protokoll("Gewaehlt_v2")["status"] == "fertig"
