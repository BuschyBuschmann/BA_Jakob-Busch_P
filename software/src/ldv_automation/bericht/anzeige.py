"""Ausgabeobjekte der Berichtszellen: Markdown und PNG über die ``_repr_*_``-Methoden.

Jupyter und :mod:`.notebook` fragen dieselben Methoden ab, ``IPython`` wird nicht importiert.
"""

from __future__ import annotations

import io
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import TypeVar

from matplotlib import rc_context
from matplotlib.figure import Figure

from ldv_automation.darstellung.bild import neue_figure
from ldv_automation.darstellung.stil import THESIS_STIL, Plotstil
from ldv_automation.darstellung.zeichnung import Zeichnung

__all__ = [
    "BILD_DPI",
    "Bild",
    "Text",
    "dezimalkomma",
    "maskiere",
    "tabelle",
    "zeichne_bild",
]

BILD_DPI = 110
"""PNG-Auflösung: am Bildschirm lesbar, ca. 0,1 MB je Bild (das Notebook bleibt klein)."""

_D = TypeVar("_D")
_O = TypeVar("_O")

_HTML = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}
_RICHTUNG = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
"""Unsichtbare Unicode-Zeichen, die die Schreibrichtung ändern (Bidi)."""
_DEZIMALPUNKT = re.compile(r"(?<![\w.])(\d+)\.(\d+(?:e[+-]?\d+)?)(?!\w|\.\d)")


@dataclass(frozen=True)
class Text:
    """Markdown-Ausgabe einer Zelle; als Textersatz dient derselbe Text."""

    markdown: str

    def _repr_markdown_(self) -> str:
        return self.markdown

    def __repr__(self) -> str:
        return self.markdown


@dataclass(frozen=True)
class Bild:
    """PNG-Ausgabe einer Zelle.

    Attributes
    ----------
    png : bytes
        Bilddaten.
    titel : str
        Kurzname für den Textersatz.
    hinweise : tuple of str
        Anzeigehinweise der Zeichenfunktion (``Zeichnung.hinweise``), nicht im Bild.
    """

    png: bytes = field(repr=False)
    titel: str = ""
    hinweise: tuple[str, ...] = ()

    def _repr_png_(self) -> bytes:
        return self.png

    def __repr__(self) -> str:
        return f"Bild: {self.titel}"


def maskiere(text: object) -> str:
    r"""Fremdtext für eine Markdown-Zeile: Steuerzeichen, HTML und Zeilenumbrüche entschärft.

    Unicode-Richtungszeichen stehen sichtbar als Code da (z. B. ``\u202e``); sonst zeigte ein
    Dateiname den Text in anderer Reihenfolge an.
    """
    einzeilig = " ".join(str(text).split())
    einzeilig = _RICHTUNG.sub(lambda m: f"\\u{ord(m.group()):04x}", einzeilig)
    html = re.sub(r"[&<>]", lambda m: _HTML[m.group()], einzeilig)
    return re.sub(r"([\\`*_$\[\]|~])", r"\\\1", html)


def dezimalkomma(text: str) -> str:
    """Zahlen in einem Meldetext des Kerns mit Dezimalkomma (KONVENTIONEN, Zahlenformate).

    Nur einzelne Zahlen; Versionen, Datumsangaben und Dateinamen („1.2.3“, „a_1.0“) bleiben.
    In Intervallen trennt danach ein Semikolon: „(1, 1.5]“ wird „(1; 1,5]“.
    """
    mit_komma = _DEZIMALPUNKT.sub(r"\1,\2", text)
    return re.sub(r"([(\[]\d+(?:,\d+)?), (\d+,\d+[)\]])", r"\1; \2", mit_komma)


def tabelle(kopf: Sequence[str], zeilen: Iterable[Sequence[object]]) -> str:
    """Markdown-Tabelle; jede Zelle wird maskiert.

    Raises
    ------
    ValueError
        Eine Zeile hat eine andere Spaltenzahl als der Kopf.
    """
    ausgabe = [kopf, ["---"] * len(kopf)]
    text = [f"| {' | '.join(z)} |" for z in ([maskiere(k) for k in ausgabe[0]], ausgabe[1])]
    for zeile in zeilen:
        if len(zeile) != len(kopf):
            raise ValueError(f"Tabellenzeile mit {len(zeile)} statt {len(kopf)} Spalten")
        text.append(f"| {' | '.join(maskiere(z) for z in zeile)} |")
    return "\n".join(text)


def zeichne_bild(
    zeichne: Callable[[Figure, _D, _O, Plotstil], Zeichnung],
    daten: _D,
    optionen: _O,
    titel: str,
    *,
    stil: Plotstil = THESIS_STIL,
    dpi: int = BILD_DPI,
) -> Bild:
    """Führt eine Zeichenfunktion der ``darstellung`` aus und gibt das PNG zurück.

    Stil und Auflösung stehen fest, damit eine fremde ``matplotlibrc`` das Bild nicht ändert
    (gleiches Vorgehen wie :func:`ldv_automation.darstellung.bild.speichere_arbeitsbild`).
    """
    with rc_context(stil.schrift_rc()):
        fig = neue_figure(stil)
        zeichnung = zeichne(fig, daten, optionen, stil)
        with rc_context({**stil.rc(), "savefig.bbox": None}):
            puffer = io.BytesIO()
            fig.savefig(puffer, format="png", dpi=dpi)
    return Bild(puffer.getvalue(), titel, tuple(zeichnung.hinweise))
