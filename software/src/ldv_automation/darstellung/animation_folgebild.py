"""Folgebilder der 3D-Animation: fester Hintergrund, nur die bewegten Teile neu zeichnen.

Bei festem Blick und Aufbau unterscheiden sich zwei Bilder nur in den bewegten Punkten und in den
Zeilen der Pflichtangaben, die den Winkel enthalten. Alles andere (Achsen, Ruhelage, Punktlabels,
Zeichenerklärung, Farbleiste, feste Textzeilen) kostet den größten Teil der Zeichenzeit und wird
deshalb einmal gezeichnet und als Pixelbild gemerkt (Befund Messrechner 2026-11-23: 98 bis 126 ms
je Bild, „ruckelt“).

Das Ergebnis ist **pixelgleich** zum vollständigen Zeichnen: Die bewegten Punkte liegen in der
3D-Achse zuoberst, die Pflichtangaben stehen in einer eigenen Achse, und Agg mischt dieselben
Artists auf denselben Hintergrund. Tests vergleichen beide Wege Pixel für Pixel. Der Export
(PNG, PDF) zeichnet immer vollständig auf eine eigene Figure und nutzt dieses Modul nicht.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from .zeichnung import Zeichnung

__all__ = ["Bildspeicher", "statischer_stand"]


def statischer_stand(zeichnung: Zeichnung) -> tuple[Any, ...]:
    """Alles, wovon der Hintergrund des Bildes abhängt.

    Ist der Stand zweier Bilder derselben Zeichnung gleich, unterscheiden sie sich nur in den
    bewegten Punkten und den Pflichtangaben: Größe und DPI der Figure, alle Optionen außer dem
    Winkel, Grundzoom der Box und Schritt der Punktlabels.
    """
    breite, hoehe = zeichnung.figure.get_size_inches()
    return (
        float(breite),
        float(hoehe),
        float(zeichnung.figure.dpi),
        replace(zeichnung.hilfsobjekte["optionen"], theta_rad=0.0),
        zeichnung.hilfsobjekte["grund_zoom"],
        zeichnung.hilfsobjekte.get("punktlabels_schritt"),
    )


class _Zeilenfilter:
    """Renderer, der von einem mehrzeiligen Text nur ausgewählte Zeilen zeichnet.

    ``Text.draw`` berechnet die Lage aller Zeilen und ruft je Zeile einmal ``draw_text``; die
    Reihenfolge ist die der Zeilen. Alles andere geht unverändert an den echten Renderer.
    """

    def __init__(self, renderer: Any) -> None:
        self._echt = renderer
        self._gewaehlt: Callable[[int], bool] = lambda _i: True
        self._lage: list[tuple[float, float, str]] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._echt, name)

    def draw_text(self, gc: Any, x: float, y: float, s: str, *args: Any, **kwargs: Any) -> None:
        """Merkt Lage und Inhalt der Zeile und zeichnet sie, wenn sie gewählt ist."""
        nr = len(self._lage)
        self._lage.append((float(x), float(y), s))
        if self._gewaehlt(nr):
            self._echt.draw_text(gc, x, y, s, *args, **kwargs)

    def zeichne(self, text: Any, gewaehlt: Callable[[int], bool]) -> list[tuple[float, float, str]]:
        """Zeichnet die gewählten Zeilen von ``text``; Rückgabe: Lage ``(x, y, Zeile)`` aller."""
        self._gewaehlt = gewaehlt
        self._lage = []
        text.draw(self)
        return self._lage


@dataclass
class _Hintergrund:
    """Gemerkte Pixel zu einem :func:`statischer_stand`."""

    stand: tuple[Any, ...]
    ohne_text: Any  # Pixel ohne bewegte Punkte und ohne Pflichtangaben
    filter: _Zeilenfilter
    zeilen: list[str]  # Pflichtangaben des letzten Bildes
    bewegte_zeilen: set[int] = field(default_factory=set)  # bisher geänderte Zeilennummern
    mit_text: Any = None  # ``ohne_text`` und die festen Zeilen; None = noch zu bauen
    lage: list[tuple[float, float, str]] = field(default_factory=list)  # Zeilen in ``mit_text``


class Bildspeicher:
    """Zeichnet eine Animation und merkt sich dabei den Hintergrund für Folgebilder.

    Parameters
    ----------
    zeichnung : Zeichnung
        Aus :func:`~.animation3d.zeichne_animation`; ihr Canvas muss Agg verwenden
        (``copy_from_bbox``, ``restore_region``, ``renderer``).
    """

    def __init__(self, zeichnung: Zeichnung) -> None:
        self._z = zeichnung
        self._hintergrund: _Hintergrund | None = None

    def verwerfe(self) -> None:
        """Vergisst den Hintergrund (Artists geändert, die :func:`statischer_stand` nicht kennt)."""
        self._hintergrund = None

    def zeichne_voll(self, zeichne: Callable[[], Any]) -> None:
        """Zeichnet alles neu: ``zeichne`` (Zeichnen des Canvas) ohne, danach die bewegten Teile.

        ``Axes.draw`` überspringt Artists mit ``animated``; das Kennzeichen gilt nur währenddessen,
        damit jeder andere Weg (Export, Messung) alles zeichnet.
        """
        z = self._z
        punkte, text = z.marker["punkte"], z.hilfsobjekte["pflichttext"]
        self._hintergrund = None
        try:
            for artist in (punkte, text):
                artist.set_animated(True)
            zeichne()
        finally:
            for artist in (punkte, text):
                artist.set_animated(False)
        canvas: Any = z.figure.canvas
        ohne_text = canvas.copy_from_bbox(z.figure.bbox)
        self._zeichne_punkte(canvas.renderer)
        text.draw(canvas.renderer)
        self._hintergrund = _Hintergrund(
            stand=statischer_stand(z),
            ohne_text=ohne_text,
            filter=_Zeilenfilter(canvas.renderer),
            zeilen=text.get_text().split("\n"),
        )

    def zeichne_folgebild(self) -> bool:
        """Zeichnet nur die bewegten Teile auf den gemerkten Hintergrund.

        Returns
        -------
        bool
            ``False`` (nichts gezeichnet) ohne passenden Hintergrund: :meth:`zeichne_voll` nötig.
        """
        h = self._hintergrund
        if h is None or h.stand != statischer_stand(self._z):
            return False
        canvas: Any = self._z.figure.canvas
        text = self._z.hilfsobjekte["pflichttext"]
        zeilen = text.get_text().split("\n")
        if len(zeilen) != len(h.zeilen):  # Umbruch geändert: alle Zeilen neu bewerten
            h.bewegte_zeilen, h.mit_text = set(), None
        else:
            neu = {i for i, (a, b) in enumerate(zip(h.zeilen, zeilen, strict=True)) if a != b}
            if not neu <= h.bewegte_zeilen:
                h.bewegte_zeilen, h.mit_text = h.bewegte_zeilen | neu, None
        h.zeilen = zeilen
        bewegt = h.bewegte_zeilen
        if h.mit_text is None:
            canvas.restore_region(h.ohne_text)
            h.lage = h.filter.zeichne(text, lambda i: i not in bewegt)
            h.mit_text = canvas.copy_from_bbox(self._z.figure.bbox)
        canvas.restore_region(h.mit_text)
        self._zeichne_punkte(canvas.renderer)
        lage = h.filter.zeichne(text, lambda i: i in bewegt)
        if any(h.lage[i] != lage[i] for i in range(len(lage)) if i not in bewegt):
            # Eine geänderte Zeile hat eine andere Höhe und verschiebt feste Zeilen
            canvas.restore_region(h.ohne_text)
            self._zeichne_punkte(canvas.renderer)
            text.draw(canvas.renderer)
            h.mit_text = None
        return True

    def _zeichne_punkte(self, renderer: Any) -> None:
        """Bewegte Punkte projizieren (sonst ruft das ``Axes3D.draw`` auf) und zeichnen."""
        punkte: Any = self._z.marker["punkte"]
        if self._z.achsen[0].get_visible() and punkte.get_visible():
            punkte.do_3d_projection()
            punkte.draw(renderer)
