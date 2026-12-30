"""Prüfskript A5-2 (R-081): echte Messung aus dem Skript, ein Schritt je Aufruf.

Gibt zu jedem Schritt Zeilen ``SOLL:`` (was erwartet wird) und ``IST:`` (was geschah) aus.
Bewertet nichts selbst; die Person vergleicht und notiert im Protokoll.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ldv_automation.konfig import STANDARD, lade_konfig
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    FreigabeAbgelehnt,
    MessenGesperrt,
    Politik,
    SkriptFehler,
    SkriptFreigabe,
    SkriptSitzung,
    oeffne,
)

SCHRITTE = (
    "ohne-freigabe",
    "ohne-zeitlimit",
    "trockenlauf",
    "messen",
    "vorpruefung",
    "wiederholgrenze",
    "anregung",
)
FREIGABE = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Pruefanleitung A5-2, Aufbau geprueft")


def _bereit(s: SkriptSitzung, set_datei: Path, zeitlimit_s: float | None) -> None:
    """Eine Messung (kein Trockenlauf nötig, SPERR-UMB-1)."""
    s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)


def _bericht(bericht) -> None:  # type: ignore[no-untyped-def]
    print(f"IST: Ergebnis={bericht.ergebnis}, Ordner={bericht.ordner}")
    print(f"IST: Betriebsart im Zustandsbild={bericht.bild.betriebsart.value}")
    for p in bericht.lese_messprotokolle():
        fehler = p.get("fehler")
        print(
            f"IST: {p.get('name')} versuch={p.get('versuch')} status={p.get('status')} "
            f"fehler={fehler} skript_freigabe={'ja' if 'skript_freigabe' in p else 'nein'}"
        )


def schritt(name: str, s: SkriptSitzung, set_datei: Path, zeitlimit_s: float) -> None:
    if name == "ohne-freigabe":
        print("SOLL: MessenGesperrt, kein Scan, keine Betriebsart MESSEN")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            s.messen()
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "ohne-zeitlimit":
        print("SOLL: MessenGesperrt (zeitlimit_s fehlt), kein Scan")
        _bereit(s, set_datei, None)
        try:
            s.messen(freigabe=FREIGABE)
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "trockenlauf":
        print("SOLL: Trockenlauf ohne Abweichung, Betriebsart TROCKENLAUF, kein Scan")
        s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)
        _bericht(s.trockenlauf())
    elif name == "messen":
        print("SOLL: eine echte Messung, Betriebsart MESSEN, Datei und Protokoll am erwarteten")
        print("SOLL: Pfad, Protokollfeld skript_freigabe vorhanden (Generator aus)")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            _bericht(s.messen(freigabe=FREIGABE))
        except (FreigabeAbgelehnt, DurchgangFehlgeschlagen, SkriptFehler) as fehler:
            print(f"IST: {type(fehler).__name__}: {fehler}")
            if isinstance(fehler, DurchgangFehlgeschlagen):
                _bericht(fehler.bericht)
    elif name in ("vorpruefung", "wiederholgrenze"):
        if name == "vorpruefung":
            print("SOLL: M1 fertig; M2 (Einstellungsdatei fehlt) endet als Fehler vorpruefung")
            print("SOLL: ohne Wiederholung (versuch=1), Durchgang abgebrochen")
            _bereit(s, set_datei, zeitlimit_s)
            s.messung("M2", set_datei.with_name("gibt_es_nicht.set"), zeitlimit_s=zeitlimit_s)
        else:
            print("SOLL: Zeitlimit kuerzer als der Scan: Fehler zeitlimit, 2 Wiederholungen")
            print("SOLL: (versuch=1,2,3), danach Abbruch, nie ein vierter Versuch")
            _bereit(s, set_datei, zeitlimit_s)
        politik = Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2)
        try:
            _bericht(s.messen(freigabe=FREIGABE, politik=politik))
        except DurchgangFehlgeschlagen as fehler:
            print(f"IST: DurchgangFehlgeschlagen: {fehler}")
            _bericht(fehler.bericht)


def _anregung(s: SkriptSitzung, a: argparse.Namespace) -> None:
    """Messung mit Anregung (A5-3, ADR-051); nie ohne die Vorsichtsmaßnahmen der Prüfanleitung."""
    print("SOLL: Anregung nur mit erklärter Freigabe, Grenze g, Amplitude + |Offset| <= g,")
    print("SOLL: nach der Messung Generator aus bestaetigt (messanregung.nachlauf.ok)")
    freigabe = SkriptFreigabe(
        aufbau_geprueft=True,
        bemerkung="Pruefanleitung A5-3, Aufbau geprueft",
        anregung_erlaubt=True,
        anregung_amplitude_max_v=a.grenze_v,
    )
    s.messung(
        "M1",
        a.set_datei,
        zeitlimit_s=a.zeitlimit_s,
        parameter={"generator.amplitude_v": a.amplitude_v, "generator.offset_v": a.offset_v},
    )
    try:
        if a.trockenlauf_anregung:
            _bericht(s.trockenlauf())
        else:
            _bericht(s.messen(freigabe=freigabe))
    except (FreigabeAbgelehnt, DurchgangFehlgeschlagen, SkriptFehler) as fehler:
        print(f"IST: {type(fehler).__name__}: {fehler}")
        if isinstance(fehler, DurchgangFehlgeschlagen):
            _bericht(fehler.bericht)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schritt", required=True, choices=SCHRITTE)
    p.add_argument("--messdaten", type=Path, required=True)
    p.add_argument("--set", dest="set_datei", type=Path, required=True)
    p.add_argument("--konfig", type=Path, help="Konfigurationsdatei des Messrechners (Fristen)")
    p.add_argument("--zeitlimit-s", type=float, default=300.0)
    p.add_argument("--amplitude-v", type=float, default=0.1, help="Schritt anregung (V)")
    p.add_argument("--offset-v", type=float, default=0.0, help="Schritt anregung (V)")
    p.add_argument("--grenze-v", type=float, default=0.2, help="Pflichtgrenze, höchstens 10 V")
    p.add_argument("--trockenlauf-anregung", action="store_true", help="nur Eingaben prüfen")
    p.add_argument("--start-messen", action="store_true", help="direkt in der Betriebsart MESSEN")
    p.add_argument("--simulator", action="store_true", help="Probelauf ohne PSV (nur Skriptlogik)")
    a = p.parse_args()
    kwargs: dict[str, object] = (
        {"simulator": True}
        if a.simulator
        else {
            "psv": True,
            "betriebsart": Betriebsart.MESSEN if a.start_messen else Betriebsart.TROCKENLAUF,
        }
    )
    konfig = lade_konfig(a.konfig) if a.konfig else STANDARD
    print(
        f"IST: Konfiguration={a.konfig or 'Standardwerte'} "
        f"scan_anlauf_frist_s={konfig.scan_anlauf_frist_s} scan_ruhe_s={konfig.scan_ruhe_s}"
    )
    with oeffne(messdaten=a.messdaten, konfig=konfig, **kwargs) as s:  # type: ignore[arg-type]
        if a.schritt == "anregung":
            _anregung(s, a)
        else:
            schritt(a.schritt, s, a.set_datei, a.zeitlimit_s)


if __name__ == "__main__":
    main()
