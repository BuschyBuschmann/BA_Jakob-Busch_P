"""Kommandozeile ``bericht DATEI|ORDNER [--ziel DATEI] [--formen N]`` (R-074).

Rückgabewerte: 0 = alle Berichte geschrieben, 1 = mindestens ein Bericht gescheitert,
2 = Aufruf falsch. Kein Gerätezugriff, keine Konfiguration nötig.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from ldv_automation.auswertung.laden import LadeFehler

from .notebook import (
    FORMEN_MAX,
    BerichtErgebnis,
    BerichtFehler,
    erzeuge_bericht,
    erzeuge_berichte,
    messdateien,
)

if TYPE_CHECKING:
    Unterbefehle = argparse._SubParsersAction[argparse.ArgumentParser]

__all__ = ["fuege_unterbefehl_hinzu", "fuehre_aus", "main"]

_BESCHREIBUNG = "Jupyter-Bericht (.ipynb) aus einer Messdatei oder allen .svd eines Ordners"


def _argumente(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("quelle", metavar="DATEI|ORDNER", help="Messdatei .svd oder Ordner")
    parser.add_argument(
        "--ziel",
        metavar="DATEI",
        help="Zieldatei .ipynb (nur bei einer Messdatei; Standard: daneben)",
    )
    parser.add_argument(
        "--formen",
        type=int,
        default=FORMEN_MAX,
        metavar="N",
        help="Höchstzahl der Schwingformen (Standard: %(default)s)",
    )


def fuege_unterbefehl_hinzu(unterbefehle: Unterbefehle) -> None:
    """Trägt ``bericht`` in die Unterbefehle von ``python -m ldv_automation`` ein."""
    _argumente(unterbefehle.add_parser("bericht", help=_BESCHREIBUNG, description=_BESCHREIBUNG))


def fuehre_aus(args: argparse.Namespace, ausgabe: Callable[[str], None] = print) -> int:
    """Führt den Unterbefehl aus und gibt den Rückgabewert des Prozesses zurück."""
    quelle = Path(args.quelle)
    if args.formen < 0:
        ausgabe("Fehler: --formen muss mindestens 0 sein.")
        return 2
    if quelle.is_dir():
        if args.ziel is not None:
            ausgabe("Fehler: --ziel gilt nur für eine einzelne Messdatei, nicht für einen Ordner.")
            return 2
        if not messdateien(quelle):
            ausgabe(f"Fehler: Keine Messdatei (.svd) im Ordner {quelle}")
            return 2

        def melde(e: BerichtErgebnis) -> None:
            if e.fehler is None:
                ausgabe(f"Bericht: {e.bericht}")
            else:
                ausgabe(f"Fehler bei {e.messdatei.name}: {e.fehler}")

        ergebnisse = erzeuge_berichte(quelle, formen_max=args.formen, melde=melde)
        fehler = sum(e.fehler is not None for e in ergebnisse)
        fertig = len(ergebnisse) - fehler
        ausgabe(f"{fertig} {'Bericht' if fertig == 1 else 'Berichte'} geschrieben, {fehler} Fehler")
        return 1 if fehler else 0
    if not quelle.is_file():
        ausgabe(f"Fehler: Datei oder Ordner nicht gefunden: {quelle}")
        return 2
    try:
        pfad = erzeuge_bericht(quelle, args.ziel, formen_max=args.formen)
    except (BerichtFehler, LadeFehler, OSError, ValueError) as exc:
        ausgabe(f"Fehler: {exc}")
        return 1
    ausgabe(f"Bericht: {pfad}")
    return 0


def main(argumente: Sequence[str] | None = None, ausgabe: Callable[[str], None] = print) -> int:
    """Eigenständiger Einstieg mit denselben Argumenten."""
    parser = argparse.ArgumentParser(prog="ldv_automation bericht", description=_BESCHREIBUNG)
    _argumente(parser)
    return fuehre_aus(parser.parse_args(argumente), ausgabe)
