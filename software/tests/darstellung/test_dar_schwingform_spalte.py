"""Rechte Spalte der Ansicht 4: Farbleiste, Zeichenerklärung und Textzeilen ohne Überdeckung.

Gemessen werden Bounding-Boxen bei den Bildgrößen, die die Oberfläche bei 1366 x 768 und
1100 x 680 hat (1066 x 453 px und 800 x 365 px bei 100 dpi), mit **allen** Kennzeichen zugleich
(unsicher, nicht prüfbar, ungültig, kein Messwert, Bezugspunkt).
"""

from __future__ import annotations

import dataclasses

import matplotlib as mpl
import numpy as np
import pytest
from matplotlib.transforms import Bbox
from test_dar_layout import ARBEIT, UI_STIL, _raster

from ldv_automation.darstellung.auswahl import PaarCache, SchwingformDaten, schwingform_daten
from ldv_automation.darstellung.bild import neue_figure
from ldv_automation.darstellung.schwingform import (
    HINWEIS_FARBLEISTE_AUS,
    Darstellung,
    SchwingformOptionen,
    zeichne_schwingform,
)

GROESSEN = {"1366x768": (10.66, 4.53), "1100x680": (8.0, 3.65), "arbeit": ARBEIT}
RASTER = [(9, 15), (15, 9), (7, 7), (20, 4)]


def _alle_kennzeichen(nx: int, ny: int) -> SchwingformDaten:
    md = _raster(nx, ny)
    sd = schwingform_daten(md, PaarCache(md), 10.0, komponente="Z")
    n = len(sd.label)
    ok, nicht_pruefbar, gueltig = np.ones(n, bool), np.zeros(n, bool), np.ones(n, bool)
    ok[1], nicht_pruefbar[2], gueltig[3] = False, True, False
    assert sd.amplitude is not None
    amplitude, betrag = sd.amplitude.copy(), np.array(sd.betrag, dtype=np.float64)
    amplitude[5], betrag[5] = np.nan, np.nan
    return dataclasses.replace(
        sd,
        kohaerenz_ok=ok,
        kohaerenz_nicht_pruefbar=nicht_pruefbar,
        gueltig=gueltig,
        amplitude=amplitude,
        betrag=betrag,
    )


@pytest.mark.parametrize("hinting", ["force_autohint", "default"])  # Agg misst je nach Hinting
@pytest.mark.parametrize("groesse", list(GROESSEN))
@pytest.mark.parametrize("raster", RASTER)
@pytest.mark.parametrize("modus", ["betrag", "phase_ref", "phase_relativ"])
def test_nichts_in_der_rechten_spalte_ueberdeckt_sich(
    groesse: str,
    raster: tuple[int, int],
    modus: Darstellung,
    hinting: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``hinting`` gilt beim Messen: Die Oberfläche setzt es global, ein Skript nicht."""
    monkeypatch.setitem(mpl.rcParams, "text.hinting", hinting)
    sd = _alle_kennzeichen(*raster)
    z = zeichne_schwingform(
        neue_figure(UI_STIL, GROESSEN[groesse]), sd, SchwingformOptionen(darstellung=modus), UI_STIL
    )
    fig = z.figure
    fig.draw_without_rendering()
    renderer = fig._get_renderer()  # type: ignore[attr-defined]
    legende = z.hilfsobjekte["zeichenerklaerung"]
    assert len(legende.texts) == (4 if modus != "phase_relativ" else 5)
    boxen = {
        "zeichenerklaerung": legende.get_window_extent(renderer),
        "textzeilen": z.hilfsobjekte["punktzahl"].get_window_extent(renderer),
    }
    if "kreislegende" in z.hilfsobjekte:
        boxen["kreislegende"] = z.hilfsobjekte["kreislegende"].get_tightbbox(renderer)
    if "farbleiste" in z.hilfsobjekte:
        # samt Zahlen und Titel
        boxen["farbleiste"] = z.hilfsobjekte["farbleiste"].ax.get_tightbbox(renderer)
    namen = list(boxen)
    for i, a in enumerate(namen):
        assert boxen[a].y0 >= 0.0 and boxen[a].y1 <= fig.bbox.height + 0.5, a
        for b in namen[i + 1 :]:
            assert not Bbox.intersection(boxen[a], boxen[b]), f"{a} überdeckt {b}"
    # Ohne Farbleiste muss die Farbskala anders lesbar sein und der Hinweis stehen
    if "farbleiste" not in boxen:
        assert modus != "betrag" and "kreislegende" in boxen
        assert HINWEIS_FARBLEISTE_AUS in z.hinweise
    else:
        assert HINWEIS_FARBLEISTE_AUS not in z.hinweise


def test_ohne_kennzeichen_bleibt_die_farbleiste_auch_bei_1366(  # Normalfall unverändert
) -> None:
    md = _raster(9, 15)
    sd = schwingform_daten(md, PaarCache(md), 10.0, komponente="Z")
    for modus in ("betrag", "phase_ref"):
        z = zeichne_schwingform(
            neue_figure(UI_STIL, GROESSEN["1366x768"]),
            sd,
            SchwingformOptionen(darstellung=modus),
            UI_STIL,
        )
        assert "farbleiste" in z.hilfsobjekte
