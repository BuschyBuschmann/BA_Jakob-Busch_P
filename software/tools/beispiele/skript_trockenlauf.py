"""Beispielskript (R-080): Warteschlange anlegen, einen Wert ändern, Trockenlauf starten.

Das Skript läuft gegen den Simulator und braucht weder PSV noch Vibrometer. Es legt zwei
Messungen und einen Pausenpunkt an, ändert einen Parameter der ersten Messung, führt einen
Trockenlauf aus und gibt Ablauf und Messprotokolle aus.

Aufruf (aus ``software/``)::

    uv run python tools/beispiele/skript_trockenlauf.py
    uv run python tools/beispiele/skript_trockenlauf.py --messdaten D:/Messdaten --set D:/psv/a.set

Ohne ``--messdaten`` und ``--set`` entstehen die Ausgaben in einem temporären Ordner (der
Einstellungsdatei-Platzhalter ist **keine** PSV-Datei). Eine Anleitung steht in ``docs/skript.md``.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from ldv_automation.ausgabe import mache_ausgabe_robust
from ldv_automation.skript import GeraetBelegt, PausenPolitik, Politik, SkriptFehler, oeffne


def lauf(messdaten: Path, einstellungsdatei: Path) -> int:
    """Führt das Beispiel aus; gibt 0 bei vollständigem Durchgang zurück, sonst 1."""
    with oeffne(messdaten=messdaten) as s:  # verbindet; beim Verlassen wird getrennt
        platte = s.messung(
            "Platte_Mitte", einstellungsdatei, parameter={"fft.linien": 800}, notiz="Beispiel"
        )
        s.pausenpunkt("Sensorkopf umsetzen")
        s.messung("Platte_Rand", einstellungsdatei)
        s.setze_parameter(platte, fft__bandbreite_hz=3125.0)  # Wert einer Messung ändern
        print("Warteschlange:")
        for e in s.eintraege():
            print(f"  {e.art:12} {e.name or e.text:16} {dict(e.parameter) or ''}")
        bericht = s.trockenlauf(
            politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN),  # Pausenpunkt selbst bestätigen
            bei_ereignis=lambda e: print(f"  [{e.art}] {e.text}") if e.art == "fehler" else None,
            timeout_s=120,
        )
    print(f"Ergebnis: {bericht.ergebnis.value if bericht.ergebnis else 'offen'}")
    print(f"Zusammenfassung: {dict(bericht.zusammenfassung)}")
    print(f"Ordner: {bericht.ordner}")
    for protokoll in bericht.lese_messprotokolle():
        geaendert = {z["schluessel"]: z["soll"] for z in protokoll["geaenderte_parameter"]}  # type: ignore[attr-defined]
        print(
            f"  {protokoll['name']}: Status {protokoll['status']}, Quelle {protokoll['quelle']}, "
            f"geänderte Parameter {geaendert}"
        )
    return 0 if bericht.vollstaendig else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Einstieg des Beispiels (Rückgabe 0: vollständig, 1: Fehler, 2: Gerät belegt)."""
    mache_ausgabe_robust()  # umgeleitete Ausgabe unter Windows (cp1252) bricht nicht ab
    parser = argparse.ArgumentParser(description="Beispiel: Trockenlauf aus einem Skript")
    parser.add_argument("--messdaten", type=Path, help="Messdaten-Ordner (Standard: temporär)")
    parser.add_argument("--set", type=Path, help="Einstellungsdatei (Standard: Platzhalter)")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="ldv_beispiel_") as temp:
        messdaten = args.messdaten or Path(temp) / "messdaten"
        messdaten.mkdir(parents=True, exist_ok=True)
        einstellungsdatei = args.set
        if einstellungsdatei is None:
            einstellungsdatei = Path(temp) / "platzhalter.set"
            einstellungsdatei.write_bytes(b"BEISPIEL (Platzhalter, keine PSV-Einstellungsdatei)\n")
        try:
            return lauf(messdaten.resolve(), einstellungsdatei.resolve())
        except GeraetBelegt as fehler:  # Oberfläche oder anderes Skript hält das Gerät
            print(f"Abbruch: {fehler}", file=sys.stderr)
            return 2
        except SkriptFehler as fehler:
            print(f"Abbruch: {fehler}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    sys.exit(main())
