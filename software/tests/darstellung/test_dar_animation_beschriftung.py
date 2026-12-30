"""Beschriftung der 3D-Animation ohne Überdeckungen (Befund Messrechner 2026-11-23, UI-38).

Am Messrechner überdeckten Punktnummern die Marker und Tick-Beschriftungen die Achsentitel. Geprüft
werden die Fensterrechtecke **nach dem Zeichnen** (unabhängig von der Rechnung in
``_beschrifte_achsen``): Tick gegen Tick, Tick gegen Titel (gedreht, Trennachsen), Punktnummer
gegen Marker. Größen: Animationsfläche bei 1366 x 768 und 1100 x 680 px, Schrift 100 % und 125 %,
beide Einstellungen von ``text.hinting`` (die Textbreite hängt davon ab).
"""

from __future__ import annotations

import itertools
import math
from dataclasses import replace
from typing import Any

import matplotlib
import numpy as np
import numpy.typing as npt
import pytest
from dar_animation_hilfen import KohaerenzCache, lange_platte, messdaten_mit_amplitude
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import proj3d

from ldv_automation.darstellung.animation3d import (
    BLICK_VORGABEN,
    AnimationsOptionen,
    Blick,
    aktualisiere_animation,
    zeichne_animation,
)
from ldv_automation.darstellung.animation_daten import AnimationsDaten, animation_daten
from ldv_automation.darstellung.stil import THESIS_STIL, Plotstil
from ldv_automation.darstellung.zeichnung import Zeichnung

FLAECHEN_PX = {"1366x768": (980, 560), "1100x680": (700, 350)}
BLICKE = {
    **BLICK_VORGABEN,
    "flach": Blick(azim_grad=-60.0, elev_grad=12.0),
    "steil": Blick(azim_grad=20.0, elev_grad=70.0),
    "hinten": Blick(azim_grad=135.0, elev_grad=30.0),
    "unten": Blick(azim_grad=-45.0, elev_grad=-30.0),
}
HINTING = ["force_autohint", "no_hinting"]


def _platte() -> AnimationsDaten:
    """Wie die Beispielmessung: 9 x 15 Punkte, 0,17 m x 0,50 m, Rand bei x = 0,19 m."""
    gx, gy = np.meshgrid(np.linspace(0.19, 0.36, 9), np.linspace(-0.06, 0.44, 15))
    x = np.column_stack([gx.ravel(), gy.ravel(), -0.23 + 0.05 * (gx.ravel() - 0.27)])
    betrag = 1e-6 * (1.0 + 0.5 * np.sin(12.0 * gy.ravel()))
    md = messdaten_mit_amplitude(np.outer(betrag, [0.2, 0.3, 1.0]), koordinaten_m=x)
    ok = np.ones((x.shape[0], 3), dtype=bool)
    ok[::3, 1] = False  # jeder dritte Punkt „unsicher“ (Kreuz)
    return animation_daten(md, KohaerenzCache(md, ok=ok), 100.0, komponente="3D")


DATEN = {"platte": _platte(), "lang": lange_platte(2.25, 15, 9)}


def _stil(faktor: float) -> Plotstil:
    return replace(THESIS_STIL, schrift_pt=10.0 * faktor)


def _zeichne(
    daten: AnimationsDaten, px: tuple[int, int], blick: Blick, faktor: float = 1.0
) -> Zeichnung:
    fig = Figure(figsize=(px[0] / 100.0, px[1] / 100.0), dpi=100)
    FigureCanvasAgg(fig)
    opt = AnimationsOptionen(punktlabels=True, blick=blick)
    return zeichne_animation(fig, daten, opt, _stil(faktor))


Vieleck = npt.NDArray[np.float64]


def _vieleck(text: Any, renderer: Any) -> Vieleck:
    """Eckpunkte des (gedrehten) Textkastens in Pixeln; Drehpunkt ist die Kastenmitte."""
    b = text.get_window_extent(renderer)
    breite, hoehe, _d = renderer.get_text_width_height_descent(
        text.get_text(), text.get_fontproperties(), False
    )
    w = np.radians(text.get_rotation())
    u, v = np.array([np.cos(w), np.sin(w)]), np.array([-np.sin(w), np.cos(w)])
    mitte = np.array([(b.x0 + b.x1) / 2.0, (b.y0 + b.y1) / 2.0])
    return np.array([mitte + a * breite / 2 * u + c * hoehe / 2 * v
                     for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))])  # fmt: skip


def _ueberdeckt(p: Vieleck, q: Vieleck) -> bool:
    """Trennachsensatz für zwei Rechtecke."""
    for a in (p, q):
        for kante in (a[1] - a[0], a[2] - a[1]):
            if np.hypot(*kante) == 0.0:
                return False
            sp, sq = p @ kante, q @ kante
            if sp.max() <= sq.min() or sq.max() <= sp.min():
                return False
    return True


def _beschriftung(z: Zeichnung) -> list[tuple[str, Vieleck]]:
    """Alle gezeichneten Tick-Beschriftungen und Titel der drei Achsen nach dem Zeichnen."""
    z.figure.draw_without_rendering()
    renderer = z.figure._get_renderer()  # type: ignore[attr-defined]
    ax: Any = z.achsen[0]
    teile: list[tuple[str, Vieleck]] = []
    for name, achse in (("x", ax.xaxis), ("y", ax.yaxis), ("z", ax.zaxis)):
        for artists in achse._update_all_positions():  # dieselben Lagen wie beim Zeichnen
            for tick in artists.ticks or ():
                t = tick.label1
                if t.get_visible() and t.get_text():
                    teile.append((f"{name}:{t.get_text()}", _vieleck(t, renderer)))
            if artists.label is not None:
                teile.append((f"{name}-Titel", _vieleck(artists.label, renderer)))
    return teile


def _konflikte(z: Zeichnung) -> list[tuple[str, str]]:
    teile = _beschriftung(z)
    return [
        (a[0], b[0]) for i, a in enumerate(teile) for b in teile[i + 1 :] if _ueberdeckt(a[1], b[1])
    ]


@pytest.mark.parametrize("hinting", HINTING)
@pytest.mark.parametrize("faktor", [1.0, 1.25])
@pytest.mark.parametrize("flaeche", FLAECHEN_PX)
@pytest.mark.parametrize("satz", DATEN)
def test_ticks_und_achsentitel_ueberdecken_sich_nicht(
    monkeypatch: pytest.MonkeyPatch, satz: str, flaeche: str, faktor: float, hinting: str
) -> None:
    monkeypatch.setitem(matplotlib.rcParams, "text.hinting", hinting)
    for name, blick in BLICKE.items():
        z = _zeichne(DATEN[satz], FLAECHEN_PX[flaeche], blick, faktor)
        assert _konflikte(z) == [], name


@pytest.mark.parametrize("hinting", HINTING)
@pytest.mark.parametrize("flaeche", FLAECHEN_PX)
@pytest.mark.parametrize("zoom", [1.0, 1.6, 2.5])
def test_punktnummern_ueberdecken_weder_marker_noch_einander(
    monkeypatch: pytest.MonkeyPatch, zoom: float, flaeche: str, hinting: str
) -> None:
    """Sichtbare Nummern gegen die gezeichneten Marker (Ruhelage, Kreuze) aller Punkte."""
    monkeypatch.setitem(matplotlib.rcParams, "text.hinting", hinting)
    gezeigt = 0
    for name in ("xy", "iso", "hinten"):
        z = _zeichne(DATEN["platte"], FLAECHEN_PX[flaeche], replace(BLICKE[name], zoom=zoom))
        z.figure.canvas.draw()
        renderer = z.figure._get_renderer()  # type: ignore[attr-defined]
        ax: Any = z.achsen[0]
        x = z.hilfsobjekte["daten"].koordinaten_m
        px, py, _pz = proj3d.proj_transform(*x.T, ax.M)
        orte = ax.transData.transform(np.column_stack([px, py]))
        halb = 3.9 * 100.0 / 72.0  # Kreis und Kreuz samt Linie (s = 46 bzw. 40) in px
        kaesten = []
        for t, *ort in zip(z.hilfsobjekte["punktlabels"], px, py, strict=True):
            if t.get_visible():
                breite, hoehe, tief = renderer.get_text_width_height_descent(
                    t.get_text(), t.get_fontproperties(), False
                )
                # wie ``Text3D.draw``: projizierter Ort, Transformation mit dem Versatz
                ax_px, ay_px = t.get_transform().transform(ort)
                links = ax_px - (breite / 2.0 if t.get_ha() == "center" else 0.0)
                kaesten.append((links, ay_px - tief, links + breite, ay_px - tief + hoehe))
        k = np.array(kaesten).reshape(-1, 4)
        gezeigt += len(k)
        for i in range(len(k)):
            in_x = (k[i, 0] < orte[:, 0] + halb) & (orte[:, 0] - halb < k[i, 2])
            in_y = (k[i, 1] < orte[:, 1] + halb) & (orte[:, 1] - halb < k[i, 3])
            assert not np.any(in_x & in_y), (name, i)
            andere = np.delete(k, i, axis=0)
            assert not np.any(
                (k[i, 0] < andere[:, 2]) & (andere[:, 0] < k[i, 2])
                & (k[i, 1] < andere[:, 3]) & (andere[:, 1] < k[i, 3])
            ), (name, i)  # fmt: skip
        if zoom == 1.0:  # zu dicht für jede Nummer: ausgeblendet und gemeldet, nicht überdeckt
            schritt = z.hilfsobjekte["punktlabels_schritt"]
            assert (schritt == 0) == ("Punktlabels wegen Dichte ausgeblendet" in z.hinweise)
    if zoom == 2.5:
        assert gezeigt >= 135  # vergrößert erscheinen die Nummern wieder


def test_beschriftung_nach_drehen_gleich_frischem_bild() -> None:
    """Ziehen (vereinfacht), Loslassen, Zoom: Pixel gleich dem frisch gezeichneten Bild."""
    daten, px = DATEN["platte"], FLAECHEN_PX["1366x768"]
    z = _zeichne(daten, px, BLICKE["xy"])
    opt = z.hilfsobjekte["optionen"]
    for name, zoom in (("iso", 1.0), ("xz", 1.0), ("flach", 1.4), ("xy", 1.0)):
        blick = replace(BLICKE[name], zoom=zoom)
        for vereinfacht in (True, False):
            aktualisiere_animation(
                z, daten, replace(opt, blick=blick, vereinfacht=vereinfacht), _stil(1.0)
            )
        frisch = _zeichne(daten, px, blick)
        bilder = []
        for zeichnung in (z, frisch):
            canvas: Any = zeichnung.figure.canvas
            canvas.draw()
            bilder.append(np.array(canvas.buffer_rgba()))
        assert np.array_equal(bilder[0], bilder[1]), name


def test_ausgeblendete_zahl_laesst_die_schreibweise_der_achse_unveraendert() -> None:
    from ldv_automation.darstellung.animation3d import _OhneWerte
    from ldv_automation.darstellung.formate import dezimalkomma_formatter

    werte = [0.0, 1e-4, 2e-3]  # ein kleiner Wert: die ganze Achse in Zehnerpotenzen
    voll = dezimalkomma_formatter().format_ticks(werte)
    ohne = _OhneWerte(dezimalkomma_formatter(), {1e-4}).format_ticks(werte)
    assert ohne == [voll[0], "", voll[2]]


@pytest.mark.parametrize("faktor", [1.0, 1.25])
@pytest.mark.parametrize("flaeche", FLAECHEN_PX)
@pytest.mark.parametrize("name", list(DATEN))
def test_bei_zoom_1_schneidet_die_achsenflaeche_keinen_punkt_ab(
    name: str, flaeche: str, faktor: float
) -> None:
    """Bahn jedes Punkts samt Marker liegt in der Schnittfläche, bei jedem Blick."""
    daten = DATEN[name]
    z = _zeichne(daten, FLAECHEN_PX[flaeche], BLICKE["iso"], faktor)
    opt = z.hilfsobjekte["optionen"]
    ax: Any = z.achsen[0]
    a = z.hilfsobjekte["skalierung"] * np.nan_to_num(np.abs(daten.amplitude_anim))
    bahn = [daten.koordinaten_m + a * np.array(v) for v in itertools.product((-1.0, 1.0), repeat=3)]
    for blick in BLICKE.values():
        aktualisiere_animation(z, daten, replace(opt, blick=blick), _stil(faktor))
        z.figure.canvas.draw()
        px, py, _pz = proj3d.proj_transform(*np.concatenate(bahn).T, ax.M)
        orte = ax.transData.transform(np.column_stack([px, py]))
        halb = 3.9 * 100.0 / 72.0
        for artist in ax.collections:
            clip = artist.get_clip_box()
            assert artist.get_clip_path() is None
            assert np.all(orte - halb >= [clip.x0, clip.y0]), blick
            assert np.all(orte + halb <= [clip.x1, clip.y1]), blick


def test_vergroesserte_box_laeuft_nicht_durch_spalte_und_farbleiste() -> None:
    """Rechts und unten vom Zoom-Rechteck ist das Bild bei jedem Zoom dasselbe."""
    daten, px = DATEN["platte"], FLAECHEN_PX["1366x768"]
    bilder = []
    for zoom in (1.0, 2.5):
        z = _zeichne(daten, px, replace(BLICKE["iso"], zoom=zoom))
        for eintrag in ("punktlabels_legende",):  # der Text zur Dichte wechselt mit dem Zoom
            z.hilfsobjekte[eintrag].set_visible(False)
        canvas: Any = z.figure.canvas
        canvas.draw()
        bilder.append(np.array(canvas.buffer_rgba()))
    _links, unten, rechts, _oben = z.hilfsobjekte["zoom_grenzen"]
    zeile = px[1] - math.floor(unten) + 1
    assert np.array_equal(
        bilder[0][:, math.ceil(rechts) + 1 :], bilder[1][:, math.ceil(rechts) + 1 :]
    )
    assert np.array_equal(bilder[0][zeile:], bilder[1][zeile:])
    assert not np.array_equal(bilder[0], bilder[1])
