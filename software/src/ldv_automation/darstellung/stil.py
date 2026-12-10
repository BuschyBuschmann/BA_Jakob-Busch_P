"""Plotstil der Zeichenfunktionen (P-AUSW T2, ADR-021).

Die Zeichenfunktionen kennen keine Oberflächen-Tokens: Sie bekommen einen :class:`Plotstil`.
Die Oberfläche baut ihn aus ``gui/tokens.py`` (Farben bleiben nur dort), das Thesis-Skript
nimmt :data:`THESIS_STIL` (Graustufen, 9 pt). So nutzen beide dieselbe Zeichenfunktion.

Linienarten tragen die Unterscheidung der Serien, nicht die Farbe (KONVENTIONEN,
Abbildungsregeln: Graustufendruck, kein Gelb, Rot-Grün-Schwäche).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from matplotlib import colormaps, rcParamsDefault
from matplotlib.colors import Colormap, LinearSegmentedColormap

__all__ = [
    "DIVERGIEREND_FARBEN_BUNT",
    "LINIENARTEN",
    "STANDARD_RC_SCHLUESSEL",
    "STANDARD_RC_SCHLUESSEL_2D",
    "THESIS_STIL",
    "ZYKLISCHE_SKALA",
    "Plotstil",
]

LINIENARTEN: tuple[str, ...] = ("-", "--", ":", "-.")
"""Durchgezogen, gestrichelt, punktiert, Strichpunkt (paarweise verschieden)."""

ZYKLISCHE_SKALA = "twilight"
"""Zyklische Farbskala der Phase (Schwingform, Ansicht 4).

``twilight`` ist eine in matplotlib enthaltene, wahrnehmungsgleichmäßige zyklische Skala:
Anfang und Ende haben dieselbe Farbe (Abweichung höchstens 2,3·10⁻³ je Farbkanal, nicht
sichtbar), bei ±180° gibt es also keinen Sprung. Anders als ``hsv`` oder ``jet`` hat sie keinen
Regenbogenverlauf mit Helligkeitssprüngen. In Graustufen ist sie **nicht** eindeutig (eine
stetige Helligkeit auf dem Kreis nimmt jeden Wert mindestens zweimal an, FA-AUSW F-4c); die
Phase steht deshalb zusätzlich im Pfeilwinkel."""

DIVERGIEREND_FARBEN_BUNT: tuple[str, str, str] = ("#A9D0EC", "#8C8C8C", "#5A2D0C")
"""Standard der divergierenden Skala (Nutzerentscheidung 2026-11-18): hellblau, grau, dunkelbraun.

Die Helligkeit fällt von „negativ“ nach „positiv“ streng monoton (Luma 202, 140, 52), das
Vorzeichen bleibt in Graustufen lesbar; Blau und Braun sind bei Rot-Grün-Schwäche unterscheidbar,
es kommt kein Gelb vor."""

STANDARD_RC_SCHLUESSEL: tuple[str, ...] = (
    "axes.axisbelow",
    "axes.facecolor",
    "axes.grid",
    "axes.labelpad",
    "axes.labelweight",
    "axes.linewidth",
    "axes3d.automargin",
    "axes3d.grid",
    "axes3d.xaxis.panecolor",
    "axes3d.yaxis.panecolor",
    "axes3d.zaxis.panecolor",
    "font.weight",
    "grid.alpha",
    "grid.color",
    "grid.linestyle",
    "grid.linewidth",
    "lines.antialiased",
    "patch.linewidth",
    "savefig.facecolor",
    "text.antialiased",
    "text.hinting",
    "xtick.direction",
    "xtick.major.pad",
    "xtick.major.size",
    "xtick.major.width",
    "ytick.direction",
    "ytick.major.pad",
    "ytick.major.size",
    "ytick.major.width",
)
"""``rcParams``-Schlüssel, die das Bild der 3D-Animation ändern, obwohl die Zeichnung sie nicht
selbst setzt (gemessen am PNG-/PDF-Hash des Standbilds mit abweichendem Wert je Schlüssel:
Gitter, Wände, Achsenlinien, Ticks, Schriftgewicht, Hinting, Antialiasing, Speicherfläche). Der
Animations-Kontext (:meth:`Plotstil.text_rc`) setzt sie auf den Matplotlib-Standard, damit eine
fremde ``matplotlibrc`` des Rechners Bildschirm und Standbild nicht verändert."""

STANDARD_RC_SCHLUESSEL_2D: tuple[str, ...] = (
    "axes.axisbelow",
    "axes.grid",
    "axes.labelpad",
    "axes.labelweight",
    "axes.spines.bottom",
    "axes.spines.left",
    "axes.spines.right",
    "axes.spines.top",
    "axes.titlepad",
    "axes.titleweight",
    "axes.xmargin",
    "axes.ymargin",
    "font.weight",
    "grid.alpha",
    "grid.linestyle",
    "grid.linewidth",
    "legend.frameon",
    "legend.framealpha",
    "lines.antialiased",
    "patch.antialiased",
    "patch.linewidth",
    "text.antialiased",
    "text.hinting",
    "xtick.direction",
    "xtick.major.pad",
    "xtick.major.size",
    "xtick.major.width",
    "xtick.minor.size",
    "xtick.minor.visible",
    "xtick.top",
    "ytick.direction",
    "ytick.major.pad",
    "ytick.major.size",
    "ytick.major.width",
    "ytick.minor.size",
    "ytick.minor.visible",
    "ytick.right",
)
"""``rcParams``-Schlüssel, die das Bild der 2D-Ansichten (1, 3, 4, 5) ändern, obwohl die
Zeichnung sie nicht selbst setzt (Paket A7: gemessen am PNG-Hash mit abweichendem Wert je
Schlüssel: Gitterstil, Ticks, Schriftgewicht, Hinting, Antialiasing, Spines, Legende). Dazu
einige verwandte Schlüssel ohne gemessene Wirkung (Gitterbreite, Ränder, Titel), damit die
Liste je Gruppe vollständig ist. :meth:`Plotstil.rc` setzt sie auf den Matplotlib-Standard;
``grid.color`` und die Farben kommen weiter aus dem Stil."""

_STANDARD: dict[Any, Any] = dict(rcParamsDefault)
"""Matplotlib-Standard der ``rcParams`` (unveränderliche Kopie beim Import)."""


@dataclass(frozen=True, kw_only=True)
class Plotstil:
    """Darstellungsparameter der Zeichenfunktionen.

    Attributes
    ----------
    haupt : str
        Farbe der ersten Kurve, der Marker und des Verlaufs-Dunkelendes.
    gitter, achse, flaeche : str
        Gitter-, Achsen-/Text- und Flächenfarbe (Hintergrund).
    gitter_3d : str
        Farbe des Gitters der 3D-Animation (eigene Größe, damit die 2D-Thesis-Abbildungen mit
        ``gitter`` unverändert bleiben); Voreinstellung ist der Matplotlib-Standard ``#b0b0b0``,
        die Oberfläche setzt ihren Token.
    text_gedaempft : str
        Nebentext (Konventionen, Platzhalter).
    band : str
        Schattierung von Frequenzbändern.
    warn_bg, warn_rand : str
        Hintergrund und Rand der Kennzeichnung „unbestätigt“.
    serienfarben : tuple of str
        Farben der Serien, im Graustufendruck unterscheidbar; die Linienart unterscheidet
        zusätzlich.
    linienarten : tuple of str
        Linienarten je Serie, paarweise verschieden.
    verlauf_hell : str
        Hellstes Ende des Einfarbverlaufs der Betragsfüllung (Ansicht 4).
    div_negativ, div_mitte, div_positiv : str
        Farben der divergierenden Skala (Auslenkung mit Vorzeichen, Animation): hell für
        negativ, neutral in der Mitte, dunkel für positiv (Voreinstellung: Hellblau, Grau,
        Dunkelbraun :data:`DIVERGIEREND_FARBEN_BUNT`, Nutzerentscheidung 2026-11-18).
    schrift_pt : float
        Schriftgröße in pt (Achsen, Ticks, Legende).
    schriftfamilie : tuple of str
        Schriftfamilien in Rückfallreihenfolge.
    linienbreite_pt : float
        Breite der Kurven in pt.
    dezimalkomma : bool
        Dezimalkomma statt Dezimalpunkt in Tickbeschriftungen und Texten.
    warn_symbol : str
        Symbol der Kennzeichnung „unbestätigt“ (Oberfläche: ``tokens.symbol("warnung")``).
    """

    haupt: str = "#000000"
    gitter: str = "#CCCCCC"
    gitter_3d: str = "#b0b0b0"
    achse: str = "#000000"
    flaeche: str = "#FFFFFF"
    text_gedaempft: str = "#555555"
    band: str = "#E0E0E0"
    warn_bg: str = "#EEEEEE"
    warn_rand: str = "#000000"
    serienfarben: tuple[str, ...] = ("#000000", "#333333", "#666666", "#808080")
    linienarten: tuple[str, ...] = LINIENARTEN
    verlauf_hell: str = "#F2F2F2"
    div_negativ: str = DIVERGIEREND_FARBEN_BUNT[0]
    div_mitte: str = DIVERGIEREND_FARBEN_BUNT[1]
    div_positiv: str = DIVERGIEREND_FARBEN_BUNT[2]
    schrift_pt: float = 9.0
    schriftfamilie: tuple[str, ...] = ("DejaVu Sans",)
    linienbreite_pt: float = 1.0
    dezimalkomma: bool = True
    warn_symbol: str = "⚠"

    def __post_init__(self) -> None:
        if len(set(self.linienarten)) != len(self.linienarten) or not self.linienarten:
            raise ValueError(
                f"linienarten müssen nicht leer und paarweise verschieden sein: {self.linienarten}"
            )
        if not self.serienfarben:
            raise ValueError("serienfarben darf nicht leer sein")
        if not self.schrift_pt > 0 or not self.linienbreite_pt > 0:
            raise ValueError("schrift_pt und linienbreite_pt müssen > 0 sein")

    def linienart(self, i: int) -> str:
        """Linienart der Serie ``i`` (zyklisch; paarweise verschieden für ``i < len``)."""
        return self.linienarten[i % len(self.linienarten)]

    def serienfarbe(self, i: int) -> str:
        """Farbe der Serie ``i`` (zyklisch)."""
        return self.serienfarben[i % len(self.serienfarben)]

    def verlauf(self) -> Colormap:
        """Einfarbverlauf von :attr:`verlauf_hell` nach :attr:`haupt` (Betragsfüllung)."""
        return LinearSegmentedColormap.from_list("ldv_verlauf", [self.verlauf_hell, self.haupt])

    def divergierend(self) -> Colormap:
        """Divergierende Skala mit monotoner Helligkeit (negativ hell, positiv dunkel).

        Drei Stützfarben :attr:`div_negativ`, :attr:`div_mitte`, :attr:`div_positiv`. Weil die
        Helligkeit vom negativen zum positiven Ende streng fällt, ist das Vorzeichen auch in
        Graustufen lesbar (Brief K1-AUSW2 Abschnitt 2); kein ``RdBu``, kein ``hsv``/``jet``.
        """
        return LinearSegmentedColormap.from_list(
            "ldv_divergierend", [self.div_negativ, self.div_mitte, self.div_positiv]
        )

    def zyklisch(self) -> Colormap:
        """Zyklische Farbskala der Phase (:data:`ZYKLISCHE_SKALA`)."""
        return colormaps[ZYKLISCHE_SKALA]

    def schrift_rc(self) -> dict[Any, Any]:
        """Nur die Schriftfamilie für ``matplotlib.rc_context`` (nicht die der Rechner-rc-Datei)."""
        return {"font.family": "sans-serif", "font.sans-serif": list(self.schriftfamilie)}

    def text_rc(self) -> dict[Any, Any]:
        """Schriftfamilie, Text-/Achsenfarben und Matplotlib-Standard für den Animations-Kontext.

        Für Zeichnungen, die Größen und Farben selbst setzen, aber Texte und Achsen ohne eigene
        Farbe der rc-Datei des Rechners überließen (Animation): kein Wert aus Größe oder Fläche.
        Dazu kommen die Schlüssel :data:`STANDARD_RC_SCHLUESSEL` (Gitter, Wände, Linienbreiten,
        Ticks, Hinting …) mit dem Wert aus ``matplotlib.rcParamsDefault``, ``grid.color`` aus
        :attr:`gitter_3d`: Die Animation sieht
        damit unabhängig von der ``matplotlibrc`` des Rechners wie im Matplotlib-Standard aus.
        """
        return {
            **{k: _STANDARD[k] for k in STANDARD_RC_SCHLUESSEL},
            "grid.color": self.gitter_3d,  # aus dem Stil, nicht aus der rc-Datei
            **self.schrift_rc(),
            "text.color": self.achse,
            "axes.edgecolor": self.achse,
            "axes.labelcolor": self.achse,
            "xtick.color": self.achse,
            "ytick.color": self.achse,
        }

    def rc(self) -> dict[Any, Any]:
        """``rcParams``-Wörterbuch für ``matplotlib.rc_context`` (kein globaler Zustand)."""
        return {
            **{k: _STANDARD[k] for k in STANDARD_RC_SCHLUESSEL_2D},
            **self.schrift_rc(),
            "font.size": self.schrift_pt,
            "axes.labelsize": self.schrift_pt,
            "xtick.labelsize": self.schrift_pt,
            "ytick.labelsize": self.schrift_pt,
            "legend.fontsize": self.schrift_pt,
            "axes.linewidth": _STANDARD["axes.linewidth"],  # nicht die der Rechner-rc-Datei
            "axes.edgecolor": self.achse,
            "axes.labelcolor": self.achse,
            "xtick.color": self.achse,
            "ytick.color": self.achse,
            "text.color": self.achse,
            "axes.facecolor": self.flaeche,
            "figure.facecolor": self.flaeche,
            "savefig.facecolor": self.flaeche,
            "grid.color": self.gitter,
            "axes.unicode_minus": True,
            "axes.formatter.use_locale": False,
        }


THESIS_STIL = Plotstil()
"""Stil der Thesis-Abbildungen: schwarz/grau, 9 pt, kein Gelb; die divergierende Skala ist
hellblau/grau/dunkelbraun und trägt das Vorzeichen auch in der Helligkeit."""
