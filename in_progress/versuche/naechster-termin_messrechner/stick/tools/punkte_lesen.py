r"""Liest je Messpunkt Label, Scanstatus und Mittelungszahl aus einer ``.svd`` (nur lesen).

Zweck: Gegenprobe des eigenen Lesers (FG-08, offene Punkte 1, 4 und 5). Gelesen wird über Polytec
File Access (``MeasPoint.AverageCount``, ``ScanStatus``) und, wenn ``ldv_automation`` installiert
ist, mit dem eigenen Leser (``feld_3c``, ``feld_04``). Die Datei wird mit ``ReadOnly = True``
geöffnet; nur eine Kopie verwenden, die nicht in PSV geöffnet ist. PSV muss nicht laufen, es wird
nichts am Gerät angesprochen.

Aufruf (Windows, pywin32)::

    python punkte_lesen.py "D:\...\kopie.svd" "D:\...\punkte.csv" [--label 288 162 310]

Rückgabe: 0 gelesen, 1 kein Punkt lesbar oder Zahlen verschieden, 2 Aufruffehler.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "erkundung"))
from daten_lesen import oeffne_readonly

FELDER = ("Label", "ScanStatus", "AverageCount")


def lies_file_access(pfad: str) -> list[dict[str, Any]]:
    """Alle Messpunkte über Polytec File Access; nicht lesbare Werte als Text ``Fehler: ...``."""
    pf = oeffne_readonly(pfad)
    try:
        punkte = pf.Infos.MeasPoints
        zeilen = []
        for i in range(1, int(punkte.Count) + 1):  # Item zählt ab 1 (Erkundung 2026-11-02)
            punkt = punkte.Item(i)
            zeile: dict[str, Any] = {}
            for name in FELDER:
                try:
                    zeile[name] = int(getattr(punkt, name))
                except Exception as exc:  # je Wert melden, weiterlesen
                    zeile[name] = f"Fehler: {type(exc).__name__}: {exc}"
            zeilen.append(zeile)
        return zeilen
    finally:
        pf.Close()


def lies_eigener_leser(pfad: str) -> dict[int, tuple[int, int]]:
    """``{Label: (feld_04, feld_3c)}`` aus dem eigenen Leser (Statuscode, Mittelungszahl)."""
    from ldv_automation.auswertung.svd_lesen import lese_svd

    p = lese_svd(pfad).punkte
    felder = (p.label, p.statusfelder["feld_04"], p.statusfelder["feld_3c"])
    return {int(a): (int(b), int(c)) for a, b, c in zip(*felder, strict=True)}


def main(argv: list[str] | None = None) -> int:
    """Einstieg; siehe Modul-Docstring."""
    parser = argparse.ArgumentParser(description="Mittelungszahl je Messpunkt (nur lesen)")
    parser.add_argument("svd", type=Path, help="Kopie der .svd-Datei")
    parser.add_argument("csv", type=Path, help="Ziel-CSV (darf nicht existieren)")
    parser.add_argument("--label", type=int, nargs="*", default=[], help="diese Labels ausgeben")
    a = parser.parse_args(argv)
    if not a.svd.is_file() or a.csv.exists():
        print(f"Abbruch: {a.svd} fehlt oder {a.csv} existiert bereits.")
        return 2
    eigen: dict[int, tuple[int, int]] = {}
    try:
        eigen = lies_eigener_leser(str(a.svd))
    except Exception as exc:  # Gegenprobe entfällt, File Access allein genügt
        print(f"Eigener Leser nicht nutzbar: {type(exc).__name__}: {exc}")
    zeilen = lies_file_access(str(a.svd.resolve()))
    lesbar = verglichen = verschieden = 0
    with a.csv.open("x", newline="", encoding="utf-8") as datei:
        w = csv.writer(datei, delimiter=";")
        w.writerow([*FELDER, "Leser_feld_04", "Leser_feld_3c"])
        for z in zeilen:
            vergleich = eigen.get(z["Label"]) if isinstance(z["Label"], int) else None
            w.writerow([*z.values(), *(vergleich or ("", ""))])
            if isinstance(z["AverageCount"], int):
                lesbar += 1
                if vergleich is not None:
                    verglichen += 1
                    verschieden += z["AverageCount"] != vergleich[1]
            if z["Label"] in a.label:
                print(
                    f"Label {z['Label']}: AverageCount {z['AverageCount']}, "
                    f"ScanStatus {z['ScanStatus']}, eigener Leser {vergleich}"
                )
    for label in a.label:
        if label not in [z["Label"] for z in zeilen]:
            print(f"Label {label}: nicht in der Datei")
    print(
        f"{len(zeilen)} Punkte, AverageCount lesbar bei {lesbar}, mit eigenem Leser verglichen "
        f"{verglichen}, verschieden {verschieden}. CSV: {a.csv}"
    )
    return 0 if lesbar and not verschieden else 1


if __name__ == "__main__":
    sys.exit(main())
