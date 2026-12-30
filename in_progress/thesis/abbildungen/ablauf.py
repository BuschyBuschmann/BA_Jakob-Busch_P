"""Ablaufbild einer Messung in der Warteschlange mit den Sicherungen (Thesis, Abschnitt 4.2).

Aufruf::

    software/.venv/bin/python in_progress/thesis/abbildungen/ablauf.py

Ausgabe: ``ablauf.pdf`` und ``ablauf_manifest.json``. Die Schritte und Sicherungen folgen
``software/src/ldv_automation/ablauf/steuerung.py`` (Schritte M1 bis M12, Anhang E) und
``ablauf/scan_anlauf.py``. Die Fristen liest das Skript aus ``konfig/beispiel_messrechner.json``;
der Text der Kästen ist von Hand gesetzt und bei Änderungen am Ablauf anzupassen.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

from gemeinsam import REPO, schreibe_manifest, speichere_pdf  # noqa: E402
from matplotlib import rc_context  # noqa: E402
from matplotlib.backends.backend_pdf import FigureCanvasPdf  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

KONFIG = REPO / "software" / "konfig" / "beispiel_messrechner.json"
STEUERUNG = REPO / "software/src/ldv_automation/ablauf/steuerung.py"
TINTE, LINIE, GRAU, HELL = "#1f2326", "#4a5258", "#e9ebec", "#ffffff"
H, ABSTAND = 0.78, 1.06


def zahl(wert: float) -> str:
    return f"{wert:g}".replace(".", ",")


def schritte(k: dict[str, object]) -> list[tuple[str, str, str, bool]]:
    """(Schritt, Sicherung, Folge, nur beim Messen)."""
    return [
        ("Nächsten Eintrag entnehmen\n(eingefrorene Kopie)",
         "Pausenpunkt: erst nach Bestätigung weiter", "Warten auf den Nutzer", False),
        ("Eingaben prüfen, ohne Gerät",
         "Einstellungsdatei vorhanden, Zieldatei neu,\nParameter im zulässigen Bereich",
         "Fehler: Messung\nstartet nicht", False),
        ("Gerätezustand lesen", "Gerät gestoppt;\neine fremde Messung bleibt unberührt",
         "Durchgang hält an", False),
        ("Einstellungen laden, setzen\nund zurücklesen", "Istwert gleich Sollwert",
         "Durchgang hält an", False),
        ("Abgleich der Messköpfe lesen", "Grenzen eingehalten\n(Modus warnen oder verweigern)",
         "Warnung oder\nDurchgang hält an", False),
        ("Messung freigeben", "Freischaltung bzw. Freigabe-Objekt;\nSkript: Generator aus oder "
         "Anregung erlaubt", "Kein Scan", True),
        ("Scan starten und Zustand abfragen",
         f"Anlauf binnen {zahl(float(k['scan_anlauf_frist_s']))} s nachgewiesen;\n"  # type: ignore[arg-type]
         f"Zeitlimit (Standard {zahl(float(k['standard_zeitlimit_s']))} s)",  # type: ignore[arg-type]
         "Stopp; ohne Anlauf\n„Gerät unklar“", True),
        ("Messdatei prüfen,\nFrequenzachse vergleichen",
         "Datei vorhanden; Linienzahl und Linienabstand\nwie eingestellt",
         "Ohne Datei: Fehler;\nAchse: nur Vermerk", True),
        ("Messprotokoll schreiben", "entsteht immer, auch bei Fehler und Abbruch", "", False),
    ]


def main() -> int:
    konfig = json.loads(KONFIG.read_text(encoding="utf-8"))
    liste = schritte(konfig)
    with rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42}):
        fig = Figure(figsize=(6.6, 6.3))
        FigureCanvasPdf(fig)
        ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
        ax.set_axis_off()
        n = len(liste)
        oben = n * ABSTAND
        ax.set_xlim(0, 13.2)
        ax.set_ylim(-0.42, oben + 0.36)
        for x, text in ((2.2, "Schritt"), (7.0, "Sicherung"), (11.4, "wenn nicht erfüllt")):
            ax.text(x, oben + 0.12, text, ha="center", va="center", fontsize=8.5, weight="bold",
                    color=TINTE)  # fmt: skip
        for i, (schritt, sicherung, folge, nur_messen) in enumerate(liste):
            y = oben - (i + 1) * ABSTAND + 0.12
            ax.add_patch(FancyBboxPatch(
                (0.15, y), 4.1, H, boxstyle="round,pad=0,rounding_size=0.12", fc=GRAU, ec=LINIE,
                lw=1.0, ls=(0, (4, 2)) if nur_messen else "-"))  # fmt: skip
            ax.text(2.2, y + H / 2, schritt, ha="center", va="center", fontsize=7.6, color=TINTE)
            ax.add_patch(FancyBboxPatch(
                (4.75, y), 4.7, H, boxstyle="square,pad=0", fc=HELL, ec=LINIE, lw=0.8))  # fmt: skip
            ax.text(7.1, y + H / 2, sicherung, ha="center", va="center", fontsize=6.9, color=TINTE)
            ax.plot([4.25, 4.75], [y + H / 2] * 2, color=LINIE, lw=0.8)
            if folge:
                ax.add_patch(FancyArrowPatch(
                    (9.45, y + H / 2), (9.95, y + H / 2), arrowstyle="-|>", mutation_scale=7,
                    color=LINIE, lw=0.8, shrinkA=0, shrinkB=0))  # fmt: skip
                ax.text(10.02, y + H / 2, folge, ha="left", va="center", fontsize=6.6, color=TINTE)
            if i + 1 < n:
                ax.add_patch(FancyArrowPatch(
                    (2.2, y), (2.2, y - ABSTAND + H), arrowstyle="-|>", mutation_scale=8,
                    color=TINTE, lw=1.0, shrinkA=0, shrinkB=0))  # fmt: skip
        ax.text(0.15, -0.28, "gestrichelt: nur beim Messen; der Trockenlauf geht nach dem Abgleich "
                "direkt zum Messprotokoll", ha="left", va="center", fontsize=6.9, color=TINTE)  # fmt: skip
        ziel = speichere_pdf(fig, "ablauf")
    schreibe_manifest(
        "ablauf", Path(__file__), [ziel],
        {k: konfig[k] for k in ("scan_anlauf_frist_s", "standard_zeitlimit_s")},
        quellen=[KONFIG, STEUERUNG],
    )  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
