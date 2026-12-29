"""Phasenlinie ±180° (GUI #13): Randpunkte statt Probenverlust.

Soll: An jedem Sprung über 180° bleiben beide Proben unverändert; eingefügt werden
``(f*, ±180)``, NaN, ``(f*, ∓180)``. Daten (``FrfDaten.phase_rad``, ``DiagrammSerie.y``) bleiben
ohne zusätzliches NaN; eingefügt wird nur beim Zeichnen.
"""

from __future__ import annotations

from pathlib import Path

import dar_daten as dd
import numpy as np
import pytest
from matplotlib.figure import Figure

from ldv_automation.auswertung.laden import Geladen, lade_svd
from ldv_automation.darstellung.auswahl import PaarCache, frf_daten
from ldv_automation.darstellung.diagramm import DiagrammOptionen, zeichne_diagramm
from ldv_automation.darstellung.formate import grad
from ldv_automation.darstellung.frf import FrfOptionen, phasenlinie_grad, zeichne_frf
from ldv_automation.darstellung.serien_daten import (
    MessungsZugriff,
    SerienSpec,
    loese_alle_auf,
)
from ldv_automation.darstellung.stil import THESIS_STIL

DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
GUI_QUELLEN = Path(__file__).resolve().parents[2] / "src" / "ldv_automation" / "gui"


def _f(n: int, f0: float = 100.0) -> np.ndarray:
    return f0 + np.arange(n, dtype=np.float64)


def _probenpositionen(phase_grad: np.ndarray) -> np.ndarray:
    """Index jeder Eingabeprobe in der Linie: ``k`` plus drei Randpunkte je früherem Sprung."""
    sprung = np.abs(np.diff(phase_grad)) > 180.0
    positionen: np.ndarray = np.arange(phase_grad.size) + 3 * np.concatenate(
        ([0], np.cumsum(sprung))
    )
    return positionen


# --- Handrechenfälle (A3, A7) -----------------------------------------------------------------


def test_sprung_170_nach_minus_170_liefert_randpunkte_in_der_mitte() -> None:
    x, y = phasenlinie_grad(np.array([100.0, 101.0]), np.array([170.0, -170.0]))
    assert x.shape == y.shape == (5,)
    np.testing.assert_array_equal(x[[0, 1, 3, 4]], [100.0, 100.5, 100.5, 101.0])
    np.testing.assert_array_equal(y[[0, 1, 3, 4]], [170.0, 180.0, -180.0, -170.0])
    assert np.isnan(y[2])


def test_sprung_in_gegenrichtung() -> None:
    x, y = phasenlinie_grad(np.array([0.0, 1.0]), np.array([-170.0, 170.0]))
    np.testing.assert_array_equal(y[[0, 1, 3, 4]], [-170.0, -180.0, 180.0, 170.0])
    np.testing.assert_allclose(x[[1, 3]], 0.5)


def test_interpolation_nicht_in_der_mitte() -> None:
    # 150 -> -170: kürzester Winkelweg +40°, 30° bis 180° => t = 0.75
    x, y = phasenlinie_grad(np.array([10.0, 14.0]), np.array([150.0, -170.0]))
    np.testing.assert_allclose(x[[1, 3]], 13.0, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(y[[1, 3]], [180.0, -180.0])


def test_sprung_am_anfang_und_am_ende() -> None:
    p = np.array([175.0, -175.0, -170.0, -175.0, 175.0])
    x, y = phasenlinie_grad(_f(5), p)
    assert x.size == y.size == 5 + 3 * 2
    np.testing.assert_array_equal(y[np.isfinite(y)][[0]], [175.0])
    assert np.isnan(y).sum() == 2
    assert y[0] == 175.0 and y[-1] == 175.0  # Eingabeproben am Rand unverändert


def test_mehrere_spruenge_hintereinander() -> None:
    p = np.array([170.0, -170.0, 170.0, -170.0])
    x, y = phasenlinie_grad(_f(4), p)
    assert y.size == 4 + 9
    np.testing.assert_array_equal(
        y, [170.0, 180.0, np.nan, -180.0, -170.0, -180.0, np.nan, 180.0, 170.0, 180.0, np.nan,
            -180.0, -170.0]
    )  # fmt: skip
    assert np.all(np.diff(x) >= 0.0)  # Frequenz bleibt monoton


def test_genau_plus_minus_180() -> None:
    f = np.array([0.0, 1.0, 2.0])
    p = np.array([180.0, -180.0, 0.0])
    x, y = phasenlinie_grad(f, p)
    assert np.isfinite(x).all()
    finite = y[np.isfinite(y)]
    assert finite.min() >= -180.0 and finite.max() <= 180.0
    # Eingabeproben unverändert an ihren Positionen (Frequenz und Phase)
    pos = _probenpositionen(p)
    np.testing.assert_array_equal(y[pos], p)
    np.testing.assert_array_equal(x[pos], f)
    # Weg 0° zwischen 180° und -180°: der Randpunkt liegt in der Intervallmitte f* = 0,5
    np.testing.assert_array_equal(x[[1, 2, 3]], [0.5, 0.5, 0.5])
    np.testing.assert_array_equal(y[[1, 3]], [180.0, -180.0])


def test_kein_sprung_bei_genau_180_differenz() -> None:
    p = np.array([-90.0, 90.0])  # |Δ| = 180: kein Sprung (wie bisher: nur > 180)
    x, y = phasenlinie_grad(_f(2), p)
    np.testing.assert_array_equal(y, p)
    np.testing.assert_array_equal(x, _f(2))


@pytest.mark.parametrize("n", [0, 1])
def test_laenge_null_und_eins(n: int) -> None:
    x, y = phasenlinie_grad(_f(n), np.arange(n, dtype=np.float64))
    assert x.shape == y.shape == (n,)


def test_nan_in_der_phase_bleibt_ohne_zusatzpunkte() -> None:
    p = np.array([170.0, np.nan, -170.0])
    x, y = phasenlinie_grad(_f(3), p)
    assert x.size == 3  # über die Lücke wird kein Sprung angenommen
    np.testing.assert_array_equal(y, p)


def test_eingabe_bleibt_unveraendert_und_laengen_werden_geprueft() -> None:
    f = _f(3)
    p = np.array([170.0, -170.0, 0.0])
    f0, p0 = f.copy(), p.copy()
    x, y = phasenlinie_grad(f, p)
    np.testing.assert_array_equal(f, f0)
    np.testing.assert_array_equal(p, p0)
    assert x is not f and y is not p
    with pytest.raises(ValueError, match="Länge"):
        phasenlinie_grad(_f(2), p)


def test_zufallsphase_enthaelt_alle_proben_und_kein_grosser_schritt() -> None:
    rng = np.random.default_rng(7)
    p = rng.uniform(-180.0, 180.0, 400)
    x, y = phasenlinie_grad(np.arange(400.0), p)
    sprung = int((np.abs(np.diff(p)) > 180.0).sum())
    assert y.size == 400 + 3 * sprung
    assert np.isnan(y).sum() == sprung
    # Eingabeproben unverändert an ihren Positionen (Reihenfolge über die Indizes belegt)
    pos = _probenpositionen(p)
    np.testing.assert_array_equal(y[pos], p)
    np.testing.assert_array_equal(x[pos], np.arange(400.0))
    # |Δy| <= 180 zwischen aufeinanderfolgenden endlichen Punkten
    zw = np.abs(np.diff(y))
    assert np.nanmax(zw) <= 180.0 + 1e-9
    assert np.all(np.diff(x) >= -1e-12)


# --- Zeichnung (A4, A5, A6) -------------------------------------------------------------------


def test_ansicht_2_enthaelt_alle_proben_und_endliche_schritte_bleiben_klein() -> None:
    daten = dd.synthetische_messdaten()
    cache = PaarCache(daten)
    for punkt in (0, 1, 2):
        fd = frf_daten(cache, "Vib Z", "Ref1", punkt=punkt)
        assert fd.phase_rad is not None
        soll = grad(fd.phase_rad)
        z = zeichne_frf(Figure(), fd, FrfOptionen(phase=True), THESIS_STIL)
        ydata = np.asarray(z.linien["phase"].get_ydata(), dtype=np.float64)
        sprung = int((np.abs(np.diff(soll)) > 180.0).sum())
        assert ydata.size == soll.size + 3 * sprung
        # Proben unverändert an ihren Positionen (Reihenfolge über die Indizes belegt)
        np.testing.assert_array_equal(ydata[_probenpositionen(soll)], soll)
        assert not np.isnan(soll).any()  # A4: Daten ohne NaN


def test_a6_achsenbereich_und_ticks_unveraendert() -> None:
    daten = dd.synthetische_messdaten()
    fd = frf_daten(PaarCache(daten), "Vib Z", "Ref1", punkt=2)
    z = zeichne_frf(Figure(), fd, FrfOptionen(phase=True), THESIS_STIL)
    assert z.achsen[1].get_ylim() == (-180.0, 180.0)
    assert list(z.achsen[1].get_yticks()) == [-180, -90, 0, 90, 180]


def _zugriff() -> tuple[MessungsZugriff, PaarCache]:
    daten = dd.synthetische_messdaten()
    cache = PaarCache(daten)
    return {1: (daten, cache, "A", "a.svd")}.get, cache


def test_a5_ansicht_5_zeichnet_dieselbe_linie_wie_ansicht_2_und_serie_bleibt_ohne_nan() -> None:
    zugriff, cache = _zugriff()
    for punkt_label in (0, 2):  # Punkt 2 hat drei Sprünge
        daten, _, _, _ = zugriff(1)  # type: ignore[misc]
        label = int(daten.punkte.label[punkt_label])
        spec = SerienSpec(1, label, "phase", kanalpaar=("Vib Z", "Ref1"))
        dd5 = loese_alle_auf([spec], zugriff)
        serie = dd5.serien[0]
        assert not np.isnan(serie.y).any()  # A4: DiagrammSerie.y ohne neues NaN
        z5 = zeichne_diagramm(Figure(), dd5, DiagrammOptionen(), THESIS_STIL)
        fd = frf_daten(cache, "Vib Z", "Ref1", punkt=punkt_label)
        z2 = zeichne_frf(Figure(), fd, FrfOptionen(phase=True), THESIS_STIL)
        l5, l2 = z5.linien["s0"], z2.linien["phase"]
        np.testing.assert_array_equal(l5.get_xdata(), l2.get_xdata())
        np.testing.assert_array_equal(l5.get_ydata(), l2.get_ydata())


# --- Beispieldatei (A1, A2) -------------------------------------------------------------------


@pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")
def test_a1_a2_beispieldatei_vib_z_ref1_punkt_0() -> None:
    g: Geladen = lade_svd(DATEI)
    cache = PaarCache(g.messdaten, annahmen=g.annahmen)
    fd = frf_daten(cache, "Vib Z", "Ref1", punkt=0)
    assert fd.phase_rad is not None
    soll = grad(fd.phase_rad)
    assert soll.size == 1600
    z = zeichne_frf(Figure(), fd, FrfOptionen(phase=True), THESIS_STIL)
    y = np.asarray(z.linien["phase"].get_ydata(), dtype=np.float64)
    assert y.size == 1600 + 3 * 82  # A1
    # alle Eingabeproben unverändert an ihren Positionen (Reihenfolge über die Indizes belegt)
    np.testing.assert_array_equal(y[_probenpositionen(soll)], soll)
    # A2: zwischen aufeinanderfolgenden endlichen Punkten ohne NaN dazwischen |Δy| <= 180
    paare = np.flatnonzero(np.isfinite(y[:-1]) & np.isfinite(y[1:]))
    assert np.abs(y[paare + 1] - y[paare]).max() <= 180.0 + 1e-9
    assert z.achsen[1].get_ylim() == (-180.0, 180.0)


# --- Verbraucher in gui/ ------------------------------------------------------------------------


def test_kein_gui_verbraucher_liest_die_linienarrays() -> None:
    """Die Phasenlinie ist länger als das Frequenzraster; die GUI darf sie nicht als Raster lesen
    (Cursor in Ansicht 2 liest ``FrfDaten.phase_rad``, die Rasterung ``Zeichnung``-fremde Daten)."""
    treffer = [
        str(p.relative_to(GUI_QUELLEN))
        for p in GUI_QUELLEN.rglob("*.py")
        if any(s in p.read_text(encoding="utf-8") for s in ("get_xdata", "get_ydata", ".get_data("))
    ]
    assert treffer == []
