"""Abbildung der Paketschichten und Importrichtungen (Thesis, Abschnitt 3.5).

Quelle sind die Importregeln ``REGELN`` in ``software/tests/test_importrichtung.py``. Sie werden
per ``ast`` gelesen; weder das Paket noch der Test wird importiert. Kommt eine neue Schicht in die
Regeln, für die unten kein Platz festgelegt ist, bricht das Skript mit einem Hinweis ab.

Aufruf (braucht nur matplotlib)::

    software/.venv/bin/python in_progress/thesis/abbildungen/schichten.py

Ausgabe: ``schichten.pdf`` neben dem Skript. Die PDF trägt den SHA-256 der Regeldatei und den
Git-Hash, aber kein Erstellungsdatum.

Pfeile zeigen erlaubte direkte Importe. Ausgelassen sind Importe, die sich auch über andere
Schichten ergeben (transitive Reduktion), und Importe der Hilfsmodule; vollständig steht beides in
der Tabelle des Abschnitts. Gestrichelt: erlaubt sind nur einzelne Module der Zielschicht.
"""

from __future__ import annotations

import ast
import hashlib
import subprocess
import sys
from pathlib import Path

import matplotlib
from matplotlib.backends.backend_pdf import FigureCanvasPdf
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.path import Path as Linienzug

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]
REGELDATEI = REPO / "software" / "tests" / "test_importrichtung.py"
PAKET = "ldv_automation"

BREITE, HOEHE = 1.84, 0.62  # Kasten in Rastereinheiten
# Modul -> (Name, x, y)
PLATZ: dict[str, tuple[str, float, float]] = {
    "__main__": ("Einstieg", 5.7, 8),
    "skript": ("Skript", 3.0, 7),
    "gui": ("Oberfläche", 7.3, 7),
    "zusammenbau": ("Zusammenbau", 3.0, 6),
    "konfig": ("Konfiguration", 1.0, 5),
    "sitzung": ("Sitzung", 5.8, 5),
    "ablauf": ("Ablauf", 5.9, 4),
    "geraet.com": ("COM-Adapter", 1.0, 3),
    "geraet.simulator": ("Simulator", 3.0, 3),
    "persistenz": ("Persistenz", 5.0, 3),
    "protokoll": ("Protokoll", 7.0, 3),
    "geraet.schnittstelle": ("Geräteschnittstelle", 3.0, 2),
    "bericht": ("Bericht", 9.25, 5),
    "darstellung": ("Darstellung", 9.25, 4),
    "auswertung": ("Auswertung", 9.25, 3),
    "domaene": ("Domäne", 4.0, 1),
}
HILFSMODULE = {
    "benachrichtigung": "Benachrichtigung",
    "hintergrund": "Hintergrund",
    "sperre": "Betriebssperre",
    "psv_prozesse": "Prozesserkennung",
    "ausgabe": "Textausgabe",
}
# Umwege für Pfeile, die sonst durch einen Kasten liefen: Zwischenpunkte
UMWEG: dict[tuple[str, str], list[tuple[float, float]]] = {
    ("zusammenbau", "auswertung"): [(8.1, 6.0), (8.1, 3.75)],
    ("zusammenbau", "ablauf"): [(4.7, 4.76)],
    ("__main__", "bericht"): [(9.25, 8.0)],
}
UMWEG_MIT_BERICHT = {("gui", "darstellung"): [(10.42, 7.0), (10.42, 4.0)]}
FELDER = [  # Titel, x, y, Breite, Höhe, Farbe
    ("Bedienen", -0.1, 5.52, 10.42, 2.94, "#e6eef7"),
    ("Messen", -0.1, 1.5, 8.08, 3.94, "#eef1ee"),
    ("Auswerten", 8.2, 2.2, 2.12, 3.24, "#f8efe2"),
]
TINTE, LINIE, RAND = "#1f2326", "#4a5258", "#7b858c"


def lies_regeln() -> dict[str, tuple[str, ...]]:
    """Liest ``REGELN`` und die dafür nötigen Konstanten aus der Regeldatei."""
    namen: dict[str, object] = {}

    def wert(knoten: ast.expr) -> object:
        if isinstance(knoten, ast.Constant):
            return knoten.value
        if isinstance(knoten, ast.Name):
            return namen[knoten.id]
        if isinstance(knoten, ast.JoinedStr):
            return "".join(str(wert(t)) for t in knoten.values)
        if isinstance(knoten, ast.FormattedValue):
            return wert(knoten.value)
        if isinstance(knoten, ast.Tuple):
            return tuple(wert(t) for t in knoten.elts)
        if isinstance(knoten, ast.Dict):
            return {wert(k): wert(v) for k, v in zip(knoten.keys, knoten.values, strict=True) if k}
        raise ValueError(ast.dump(knoten))

    for satz in ast.parse(REGELDATEI.read_text(encoding="utf-8")).body:
        if isinstance(satz, ast.Assign) and isinstance(satz.targets[0], ast.Name):
            ziel, inhalt = satz.targets[0].id, satz.value
        elif isinstance(satz, ast.AnnAssign) and isinstance(satz.target, ast.Name) and satz.value:
            ziel, inhalt = satz.target.id, satz.value
        else:
            continue
        try:
            namen[ziel] = wert(inhalt)
        except (ValueError, KeyError):
            if ziel == "REGELN":
                raise
    regeln = namen["REGELN"]
    assert isinstance(regeln, dict)
    vorne = len(PAKET) + 1
    return {k[vorne:]: tuple(z[vorne:] for z in v) for k, v in regeln.items()}


def kanten(regeln: dict[str, tuple[str, ...]]) -> dict[tuple[str, str], bool]:
    """Erlaubte Importe zwischen Schichten; Wert ``True``: nur einzelne Module des Ziels."""
    schichten = [k for k in regeln if k != "geraet"]  # Paket geraet: durch seine Teile vertreten
    ergebnis: dict[tuple[str, str], bool] = {}
    for quelle in schichten:
        for ziel in regeln[quelle]:
            treffer = [s for s in schichten if s == ziel or s.startswith(ziel + ".")]
            teil = not treffer
            if teil:
                treffer = [max((s for s in schichten if ziel.startswith(s + ".")), key=len)]
            for schicht in treffer:
                if schicht != quelle:
                    ergebnis[quelle, schicht] = teil and ergebnis.get((quelle, schicht), True)
    return ergebnis


def reduziere(alle: dict[tuple[str, str], bool]) -> dict[tuple[str, str], bool]:
    """Lässt Kanten weg, die sich über andere vollständig erlaubte Kanten ergeben."""

    def erreichbar(von: str, nach: str) -> bool:
        offen, gesehen = [z for (q, z), teil in alle.items() if q == von and not teil], set()
        offen = [z for z in offen if z != nach]
        while offen:
            knoten = offen.pop()
            if knoten == nach:
                return True
            if knoten not in gesehen:
                gesehen.add(knoten)
                offen += [z for (q, z), teil in alle.items() if q == knoten and not teil]
        return False

    return {(q, z): teil for (q, z), teil in alle.items() if teil or not erreichbar(q, z)}


def rand(modul: str, zu: tuple[float, float]) -> tuple[float, float]:
    """Schnittpunkt der Linie Kastenmitte -> ``zu`` mit dem Kastenrand (mit kleinem Abstand)."""
    _, x, y = PLATZ[modul]
    halb_b, halb_h = kastenbreite(modul) / 2 + 0.03, HOEHE / 2 + 0.03
    if modul == "domaene":  # breiter Kasten: Pfeil trifft senkrecht auf
        return zu[0], y + halb_h
    dx, dy = zu[0] - x, zu[1] - y
    t = min(halb_b / abs(dx) if dx else 9e9, halb_h / abs(dy) if dy else 9e9)
    return x + t * dx, y + t * dy


def kastenbreite(modul: str) -> float:
    return {"domaene": 7.9, "geraet.schnittstelle": 2.4}.get(modul, BREITE)


def zeichne(regeln: dict[str, tuple[str, ...]]) -> Figure:
    unbekannt = set(regeln) - set(PLATZ) - set(HILFSMODULE) - {"geraet"}
    if unbekannt:
        sys.exit(f"Neue Schicht ohne Platz in PLATZ/HILFSMODULE: {', '.join(sorted(unbekannt))}")
    fig = Figure(figsize=(6.3, 5.5))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(-0.2, 10.6)
    ax.set_ylim(-0.55, 8.55)
    ax.axis("off")

    for titel, x, y, b, h, farbe in FELDER:
        ax.add_patch(Rectangle((x, y), b, h, facecolor=farbe, edgecolor="none", zorder=0))
        ax.text(
            x + 0.1,
            y + 0.07 if titel != "Bedienen" else y + h - 0.09,
            titel,
            ha="left",
            va="bottom" if titel != "Bedienen" else "top",
            size=9,
            style="italic",
            color=TINTE,
            zorder=1,
        )

    umwege = dict(UMWEG)
    if "bericht" in regeln:
        umwege |= UMWEG_MIT_BERICHT
    for (quelle, ziel), teil in reduziere(kanten(regeln)).items():
        if ziel in HILFSMODULE:
            continue
        mitte_q, mitte_z = PLATZ[quelle][1:], PLATZ[ziel][1:]
        punkte = umwege.get((quelle, ziel), [])
        start = rand(quelle, punkte[0] if punkte else mitte_z)
        ende = rand(ziel, punkte[-1] if punkte else mitte_q)
        if ziel == "domaene":
            start = (mitte_q[0], mitte_q[1] - HOEHE / 2 - 0.03)
        ax.add_patch(
            FancyArrowPatch(
                path=Linienzug([start, *punkte, ende]),
                arrowstyle="-|>",
                mutation_scale=8,
                linewidth=0.9,
                color=LINIE,
                zorder=2,
                linestyle=(0, (4, 2.5)) if teil else "-",
                joinstyle="round",
                capstyle="butt",
            )
        )

    def kasten(name: str, modul: str, x: float, y: float, breite: float) -> None:
        ax.add_patch(
            FancyBboxPatch(
                (x - breite / 2, y - HOEHE / 2),
                breite,
                HOEHE,
                boxstyle="round,pad=0,rounding_size=0.07",
                facecolor="white",
                edgecolor=RAND,
                linewidth=0.8,
                zorder=3,
            )
        )
        ax.text(
            x,
            y + 0.12,
            name,
            ha="center",
            va="center",
            size=8,
            weight="bold",
            color=TINTE,
            zorder=4,
        )
        ax.text(
            x,
            y - 0.15,
            modul,
            ha="center",
            va="center",
            size=7,
            family="monospace",
            color=TINTE,
            zorder=4,
        )

    for modul, (name, x, y) in PLATZ.items():
        if modul in regeln:
            kasten(name, modul, x, y, kastenbreite(modul))
    ax.text(
        -0.1,
        0.36,
        "Hilfsmodule (importieren nichts aus dem Paket)",
        ha="left",
        va="center",
        size=8,
        style="italic",
        color=TINTE,
    )
    for i, (modul, name) in enumerate(m for m in HILFSMODULE.items() if m[0] in regeln):
        kasten(name, modul, 0.88 + 2.12 * i, -0.1, 2.04)
    return fig


def main() -> None:
    githash = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    pruefsumme = hashlib.sha256(REGELDATEI.read_bytes()).hexdigest()
    matplotlib.rcdefaults()
    matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    fig = zeichne(lies_regeln())
    FigureCanvasPdf(fig).print_figure(
        HIER / "schichten.pdf",
        metadata={
            "Title": "Schichten und Importrichtungen",
            "Creator": "in_progress/thesis/abbildungen/schichten.py",
            "Subject": f"Regeln: software/tests/test_importrichtung.py, SHA-256 {pruefsumme}, "
            f"Git {githash}",
            "CreationDate": None,
        },
    )


if __name__ == "__main__":
    main()
