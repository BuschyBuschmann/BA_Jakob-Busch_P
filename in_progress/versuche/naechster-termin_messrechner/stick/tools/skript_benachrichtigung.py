"""Beispielskript (R-025): Benachrichtigung per E-Mail aus einem Skript.

Ohne ``--konfig`` läuft alles gegen den Simulator und die **Attrappe** (nichts wird gesendet;
temporäres Adressbuch mit Platzhalteradressen ``example.invalid``) und enthält einen kurzen
Durchgang. Mit ``--konfig`` gilt die Konfiguration des Messrechners (``email_kanal``,
``benachrichtigung_datei``); so entsteht die Testnachricht über Outlook (Prüfanleitung
``pruefanleitung_benachrichtigung.md``), ein Durchgang nur mit ``--durchgang``. Das Skript benutzt
immer den Simulator und ändert nichts an der PSV. Eine Anleitung steht in ``docs/skript.md``.

Aufruf (aus ``software/``)::

    uv run python tools/beispiele/skript_benachrichtigung.py
    uv run python tools/beispiele/skript_benachrichtigung.py --konfig D:/Messrechner/konfig.json
    uv run python tools/beispiele/skript_benachrichtigung.py --konfig K.json --an Daniel Florian
    uv run python tools/beispiele/skript_benachrichtigung.py --konfig K.json --an Daniel --durchgang

``UEBERGEBEN`` heißt nur: an Outlook übergeben, nicht zugestellt. Ob die Nachricht ankommt, zeigt
die Eingangskontrolle beim Empfänger. Rückgabe: 0 alle übergeben, 1 mindestens ein Ergebnis
ungleich ``UEBERGEBEN`` oder Fehler, 2 Gerät belegt.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from ldv_automation.ausgabe import mache_ausgabe_robust
from ldv_automation.benachrichtigung import AdressbuchFehler, ZustellStatus, Zustellung
from ldv_automation.konfig import KonfigFehler
from ldv_automation.skript import GeraetBelegt, SkriptFehler, oeffne


def _temporaere_konfig(ordner: Path) -> Path:
    """Konfiguration mit Attrappe und Platzhalter-Adressbuch (nur example.invalid)."""
    buch = ordner / "benachrichtigung.json"
    buch.write_text(
        json.dumps(
            {
                "art": "ldv-benachrichtigung",
                "schema_version": 1,
                "adressbuch": {
                    "Daniel": {"attrappe": "beispiel1@example.invalid"},
                    "Florian": {"attrappe": "beispiel2@example.invalid"},
                },
                "standard": ["Daniel", "Florian"],
            }
        ),
        encoding="utf-8",
    )
    konfig = ordner / "messrechner.json"
    konfig.write_text(
        json.dumps(
            {
                "art": "ldv-messrechner-konfig",
                "schema_version": 1,
                "email_kanal": "attrappe",
                "benachrichtigung_datei": str(buch.resolve()),
            }
        ),
        encoding="utf-8",
    )
    return konfig


def _ausgabe(zustellungen: Sequence[Zustellung]) -> None:
    for z in zustellungen:
        zusatz = f" ({z.detail})" if z.detail else ""
        print(f"  {z.kanal:9} {z.empfaenger:10} {z.status.value}{zusatz}")


def lauf(
    konfig: Path,
    messdaten: Path,
    einstellungsdatei: Path,
    an: Sequence[str],
    *,
    durchgang: bool,
) -> int:
    """Sendet eine Testnachricht und, mit ``durchgang``, einen kurzen Durchgang im Simulator."""
    with oeffne(messdaten=messdaten, konfig=konfig) as s:
        if an:
            s.benachrichtige_an(*an)
        print("Testnachricht:")
        ergebnisse = s.sende_testnachricht()
        _ausgabe(ergebnisse)
        if durchgang:
            s.messung("Platte_Mitte", einstellungsdatei)
            s.messung("Platte_Rand", einstellungsdatei)
            print(
                "Durchgang (Simulator): je Messung eine Nachricht, am Ende eine für den Durchgang"
            )
            s.messen(timeout_s=120)
            s.sitzung.schliesse_benachrichtigung()
            _ausgabe(s.zustellungen()[len(ergebnisse) :])
    return 0 if all(z.status is ZustellStatus.UEBERGEBEN for z in s.zustellungen()) else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Einstieg des Beispiels."""
    mache_ausgabe_robust()  # umgeleitete Ausgabe unter Windows (cp1252) bricht nicht ab
    parser = argparse.ArgumentParser(description="Beispiel: Benachrichtigung aus einem Skript")
    parser.add_argument("--konfig", type=Path, help="Konfiguration des Messrechners (JSON)")
    parser.add_argument("--an", nargs="+", default=(), help="Namen aus dem Adressbuch")
    parser.add_argument(
        "--durchgang",
        action="store_true",
        help="zusätzlich zwei Messungen im Simulator (ohne --konfig immer)",
    )
    parser.add_argument("--messdaten", type=Path, help="Messdaten-Ordner (Standard: temporär)")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="ldv_benachrichtigung_") as temp:
        konfig = args.konfig or _temporaere_konfig(Path(temp))
        messdaten = args.messdaten or Path(temp) / "messdaten"
        messdaten.mkdir(parents=True, exist_ok=True)
        platzhalter = Path(temp) / "platzhalter.set"
        platzhalter.write_bytes(b"BEISPIEL (Platzhalter, keine PSV-Einstellungsdatei)\n")
        try:
            return lauf(
                konfig.resolve(),
                messdaten.resolve(),
                platzhalter,
                args.an,
                durchgang=args.durchgang or args.konfig is None,
            )
        except GeraetBelegt as fehler:
            print(f"Abbruch: {fehler}", file=sys.stderr)
            return 2
        except (SkriptFehler, KonfigFehler, AdressbuchFehler, ValueError) as fehler:
            print(f"Abbruch: {fehler}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    sys.exit(main())
