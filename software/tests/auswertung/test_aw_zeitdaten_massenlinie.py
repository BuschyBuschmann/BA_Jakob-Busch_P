"""R-056/R-057: Referenzfälle RF-Z1..Z4 und RM1..RM6 aus FG-07 (Abschnitt 5) und Randfälle."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from ldv_automation.auswertung.massenlinie import (
    METHODE,
    schaetze_masse,
    zufallsfehler_linie,
)
from ldv_automation.auswertung.zeitdaten_spektren import (
    block_spektren,
    frequenzachse_hz,
    gemittelte_spektren,
    vergleiche_mit_psv,
)

N, FS, K = 4000, 2500.0, 1600
DF = FS / N
N_ARR = np.arange(N)
KS = np.arange(1, K + 1)


def _multisinus(
    rng: np.random.Generator, n_d: int, linien: np.ndarray, h: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    amp = rng.uniform(0.5, 2.0, (n_d, linien.size))
    phs = rng.uniform(-np.pi, np.pi, (n_d, linien.size))
    x = np.zeros((n_d, N))
    y = np.zeros((n_d, N))
    for b in range(n_d):
        for j, k in enumerate(linien):
            arg = 2 * np.pi * k * N_ARR / N + phs[b, j]
            x[b] += amp[b, j] * np.cos(arg)
            if h is not None:
                y[b] += amp[b, j] * abs(h[j]) * np.cos(arg + np.angle(h[j]))
    return x, y


def test_rf_z1_sinus_rechteck_und_hann() -> None:
    a0, ph, k0 = 2.5, 0.7, 160
    x = a0 * np.cos(2 * np.pi * k0 * N_ARR / N + ph)
    soll = a0 * np.exp(1j * ph)
    s = block_spektren(x[None, :], n_linien=K)[0]
    assert abs(s[k0 - 1] - soll) <= 1e-12
    assert abs(soll - (1.91211 + 1.61054j)) < 1e-5
    assert np.max(np.abs(np.delete(s, k0 - 1))) <= 1e-12
    sh = block_spektren(x[None, :], n_linien=K, fenster="hann")[0]
    assert abs(sh[k0 - 1] - soll) <= 1e-12
    nachbar = -a0 / 2 * np.exp(1j * ph)
    assert abs(sh[k0 - 2] - nachbar) <= 1e-12
    assert abs(sh[k0] - nachbar) <= 1e-12
    rest = np.delete(sh, [k0 - 2, k0 - 1, k0])
    assert np.max(np.abs(rest)) <= 1e-12
    assert frequenzachse_hz(N, K, FS)[k0 - 1] == pytest.approx(100.0, rel=1e-15)


def test_rf_z2_multisinus_ems() -> None:
    rng = np.random.default_rng(20261216)
    f = KS * DF
    m, fn, zeta = 5.0, 300.0, 0.004
    wn, w = 2 * np.pi * fn, 2 * np.pi * f
    hs = -(w**2) / (m * wn**2 - m * w**2 + 1j * 2 * zeta * m * wn * w)
    x, y = _multisinus(rng, 5, KS, hs)
    r = gemittelte_spektren(y, x, abtastfrequenz_hz=FS, n_linien=K)
    assert np.max(np.abs(r.h1 - hs) / np.abs(hs)) <= 1e-6
    assert np.max(np.abs(r.h2 - hs) / np.abs(hs)) <= 1e-6
    assert np.max(np.abs(r.gamma2 - 1.0)) <= 1e-12
    kp = round(fn / DF) - 1
    assert abs(r.h1[kp]) == pytest.approx(1 / (2 * zeta * m), rel=1e-6)
    assert np.angle(r.h1[kp]) == pytest.approx(np.pi / 2, abs=1e-6)
    assert r.n_bloecke == 5
    assert r.hinweise == ()


def test_rf_z2v_verzoegerung() -> None:
    rng = np.random.default_rng(7)
    xd = rng.standard_normal((6, N))
    yd = np.roll(xd, 3, axis=1)
    r = gemittelte_spektren(yd, xd, abtastfrequenz_hz=FS, n_linien=K)
    soll = np.exp(-2j * np.pi * KS * 3 / N)
    assert np.max(np.abs(r.h1 - soll)) <= 1e-12
    assert np.angle(r.h1[0]) == pytest.approx(-0.00471, abs=5e-6)


def test_rf_z3_parseval() -> None:
    rng = np.random.default_rng(3)
    x, _ = _multisinus(rng, 1, np.arange(1, K))
    s = block_spektren(x, n_linien=K)[0]
    assert np.mean(x[0] ** 2) == pytest.approx(np.sum(np.abs(s) ** 2) / 2, rel=1e-12)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_rf_z4_rauschen_am_ausgang(seed: int) -> None:
    r = np.random.default_rng(seed)
    x = r.standard_normal((200, N))
    y = np.roll(x, 3, axis=1) + r.standard_normal((200, N))
    res = gemittelte_spektren(y, x, abtastfrequenz_hz=FS, n_linien=K)
    soll = np.exp(-2j * np.pi * KS * 3 / N)
    q = np.mean(res.h1 / soll)
    assert abs(q.real - 1.0) <= 0.00625
    assert abs(q.imag) <= 0.00625
    assert abs(np.mean(res.gamma2) - 0.5) <= 0.01
    ident = np.abs(res.h1) / np.abs(res.h2)
    assert np.max(np.abs(ident - res.gamma2) / res.gamma2) <= 1e-12


# ---------------------------------------------------------------- Massenlinie

BAND = (1.25, 6.25)
F_BAND = np.arange(2, 11) * DF


@pytest.mark.parametrize(("vz", "phase"), [(1, 0.0), (-1, np.pi)])
def test_rm1_starre_masse(vz: int, phase: float) -> None:
    h = np.full(F_BAND.size, vz / 5.2, dtype=complex)
    r = schaetze_masse(F_BAND, h, np.ones(F_BAND.size), band_hz=BAND)
    assert r.masse_kg == pytest.approx(5.2, abs=1e-12)
    assert r.n_linien == 9
    assert abs(r.phase_mittel_rad) == pytest.approx(phase, abs=1e-12)
    assert r.flachheit == pytest.approx(0.0, abs=1e-12)
    assert r.methode == METHODE
    assert r.band_hz == BAND


M1, M2, FEL = 0.7, 4.5, 120.0
MT = M1 + M2
KSTEIF = (2 * np.pi * FEL) ** 2 * M1 * M2 / MT


def _a_ff(fq: np.ndarray) -> np.ndarray:
    w = 2 * np.pi * np.asarray(fq)
    return (KSTEIF - M2 * w**2) / (KSTEIF * MT - M1 * M2 * w**2)


def _a_mat(fq: float, ks_hz: float | None = None) -> float:
    w = 2 * np.pi * fq
    mm = np.diag([M1, M2])
    kk = KSTEIF * np.array([[1.0, -1.0], [-1.0, 1.0]])
    if ks_hz is not None:
        kk = kk + np.diag([(2 * np.pi * ks_hz) ** 2 * MT, 0.0])
    x = np.linalg.solve(kk - w**2 * mm, np.array([1.0, 0.0]))
    return float(abs(-(w**2) * x[0]))


def _masse_einzellinie(h: complex, fq: float) -> float:
    """Masse aus einer einzelnen Linie über ``schaetze_masse`` (Band um die Linie)."""
    r = schaetze_masse(
        np.array([fq]), np.array([h], dtype=complex), np.ones(1), band_hz=(fq - 0.1, fq + 0.1)
    )
    assert r.n_linien == 1
    return r.masse_kg


def test_rm2_frei_frei() -> None:
    for fq, soll in ((1.25, 1.000698), (3.75, 1.006324), (6.25, 1.017797), (20.0, 1.225)):
        r = (fq / FEL) ** 2
        exakt = _masse_einzellinie(_a_ff(np.array([fq]))[0], fq) / MT
        assert exakt == pytest.approx(soll, abs=5e-7 if fq < 20 else 5e-4)
        assert exakt == pytest.approx(abs(1 - r) / abs(1 - r * MT / M1), rel=1e-9)
        assert abs(_a_mat(fq) - abs(_a_ff(np.array([fq]))[0])) < 1e-9
    h = _a_ff(F_BAND).astype(complex)
    res = schaetze_masse(F_BAND, h, np.ones(9), band_hz=BAND, h2=h)
    assert res.masse_kg == pytest.approx(5.23905, abs=5e-6)
    assert res.masse_kg / MT - 1 == pytest.approx(0.00751, abs=1e-5)
    # Näherung 1 + r m2/m1 weicht bis 6,25 Hz höchstens 0,04 % ab
    r625 = (6.25 / FEL) ** 2
    assert abs(1 + r625 * M2 / M1 - 1.017797) <= 4e-4 * 1.017797


def test_rm3_aufhaengung() -> None:
    m = 5.2
    for fq, soll in ((1.25, 0.36), (2.5, 0.84), (5.0, 0.96), (6.25, 0.9744)):
        h = 1.0 / (m * (1.0 - (1.0 / fq) ** 2))  # H_aF = 1/m / (1 - (fs/f)^2), fs = 1 Hz
        assert _masse_einzellinie(h, fq) / m == pytest.approx(soll, abs=1e-12)
    for eps, soll in ((0.05, 4.47), (0.02, 7.07), (0.01, 10.0)):
        assert 1 / math.sqrt(eps) == pytest.approx(soll, abs=5e-3)


def test_rm4_aufhaengung_und_elastik() -> None:
    assert 1 / _a_mat(1.25, 1.0) / MT == pytest.approx(0.36070, abs=5e-5)

    def band(lo_k: int, hi_k: int, lo: float, hi: float) -> float:
        fb = np.arange(lo_k, hi_k + 1) * DF
        h = np.array([_a_mat(fq, 1.0) for fq in fb], dtype=complex)
        return schaetze_masse(fb, h, np.ones(fb.size), band_hz=(lo, hi)).masse_kg / MT

    assert band(2, 10, 1.25, 6.25) == pytest.approx(0.7737, abs=5e-5)
    assert band(8, 12, 5.0, 7.5) == pytest.approx(0.9908, abs=5e-5)
    assert band(8, 16, 5.0, 10.0) == pytest.approx(1.0062, abs=5e-5)


def test_rm5_zufallsfehler() -> None:
    assert zufallsfehler_linie(0.99, 7) == pytest.approx(0.02686, rel=1e-4)
    assert zufallsfehler_linie(0.99, 7) / 3 == pytest.approx(0.00895, rel=1e-3)
    assert zufallsfehler_linie(0.9, 7) == pytest.approx(0.08909, rel=1e-4)
    assert zufallsfehler_linie(0.9, 7) / 3 == pytest.approx(0.02970, rel=1e-3)
    assert zufallsfehler_linie(1.0, 3) == 0.0
    h = np.full(9, 0.2, dtype=complex)
    r = schaetze_masse(F_BAND, h, np.full(9, 0.99), band_hz=BAND, n_bloecke=7, fenster="rechteck")
    assert r.zufallsfehler_rel == pytest.approx(0.00895, rel=1e-3)
    r_hann = schaetze_masse(F_BAND, h, np.full(9, 0.99), band_hz=BAND, n_bloecke=7, fenster="hann")
    assert r_hann.zufallsfehler_rel is None
    assert any("hann" in t for t in r_hann.hinweise)
    with pytest.raises(ValueError, match="gamma2"):
        zufallsfehler_linie(0.0, 3)
    with pytest.raises(ValueError, match="n_bloecke"):
        zufallsfehler_linie(0.5, 0)


def test_rm6_randfaelle_und_vergleich() -> None:
    f, h, g = F_BAND, np.full(9, 0.2, dtype=complex), np.ones(9)
    # L = 0: NaN mit Hinweis, nie eine Zahl; Kohärenzmaske wirkt
    r0 = schaetze_masse(f, h, np.full(9, 0.5), band_hz=BAND, gewogene_masse_kg=5.0)
    assert r0.n_linien == 0 and math.isnan(r0.masse_kg) and r0.delta_kg is None
    assert r0.hinweise and "kein gültiges Band" in r0.hinweise[0]
    rn = schaetze_masse(f, h, np.full(9, np.nan), band_hz=BAND)
    assert math.isnan(rn.masse_kg)
    # teilweise maskiert: eine Linie mit grobem Ausreißer wird ausgeschlossen
    h_a = h.copy()
    h_a[3] = 10.0
    g_a = g.copy()
    g_a[3] = 0.1
    assert schaetze_masse(f, h_a, g_a, band_hz=BAND).masse_kg == pytest.approx(5.0)
    assert schaetze_masse(f, h_a, g_a, band_hz=BAND).n_linien == 8
    # Bandfehler
    for band in ((6.25, 1.25), (3.0, 3.0), (100.0, 200.0), (0.0, 0.1), (math.nan, 5.0)):
        with pytest.raises(ValueError, match="Band"):
            schaetze_masse(f, h, g, band_hz=band)
    # gewogene Masse
    for bad in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError, match="gewogene Masse"):
            schaetze_masse(f, h, g, band_hz=BAND, gewogene_masse_kg=bad)
    ohne = schaetze_masse(f, h, g, band_hz=BAND)
    assert ohne.delta_kg is None and ohne.delta_rel is None and ohne.gewogene_masse_kg is None
    mit = schaetze_masse(f, h, g, band_hz=BAND, gewogene_masse_kg=4.0)
    assert mit.delta_kg == pytest.approx(1.0) and mit.delta_rel == pytest.approx(0.25)


def test_massenlinie_eingabepruefung() -> None:
    f, h, g = F_BAND, np.full(9, 0.2, dtype=complex), np.ones(9)
    with pytest.raises(ValueError, match="aufsteigend"):
        schaetze_masse(f[::-1], h, g, band_hz=BAND)
    with pytest.raises(ValueError, match="aufsteigend"):
        schaetze_masse(np.array([]), h[:0], g[:0], band_hz=BAND)
    with pytest.raises(ValueError, match="Formen"):
        schaetze_masse(f, h[:5], g, band_hz=BAND)
    with pytest.raises(ValueError, match="h2"):
        schaetze_masse(f, h, g, band_hz=BAND, h2=h[:5])
    with pytest.raises(ValueError, match="gamma2_min"):
        schaetze_masse(f, h, g, band_hz=BAND, gamma2_min=0.0)
    with pytest.raises(ValueError, match="n_bloecke"):
        schaetze_masse(f, h, g, band_hz=BAND, n_bloecke=0)
    h_nan = h.copy()
    h_nan[2] = np.nan
    with pytest.raises(ValueError, match="nicht endliche"):
        schaetze_masse(f, h_nan, g, band_hz=BAND)
    with pytest.raises(ValueError, match="ist 0"):
        schaetze_masse(f, np.zeros(9, dtype=complex), g, band_hz=BAND)
    # H2 mit NaN: keine Klammer, aber Hinweis
    h2 = h.copy()
    h2[0] = np.nan
    r = schaetze_masse(f, h, g, band_hz=BAND, h2=h2)
    assert r.masse_h2_kg is None and any("H2" in t for t in r.hinweise)
    # Klammer H2 <= H1-Schätzung (|H2| >= |H1|)
    r2 = schaetze_masse(f, h, g, band_hz=BAND, h2=h / 0.8)
    assert r2.masse_h2_kg == pytest.approx(r2.masse_kg * 0.8)
    # Nullbetrag in einer Linie: Flachheit unendlich, mittlere Phase nicht definiert
    hz = h.copy()
    hz[1] = 0.0
    rz = schaetze_masse(f, hz, g, band_hz=BAND)
    assert math.isinf(rz.flachheit) and math.isnan(rz.phase_mittel_rad)
    # gamma2 nur 0 < gamma2_mittel <= 1 für Zufallsfehler: gamma2_min=1 mit exakt 1 -> eps 0
    r1 = schaetze_masse(f, h, g, band_hz=BAND, n_bloecke=4, fenster="rechteck", gamma2_min=1.0)
    assert r1.zufallsfehler_rel == 0.0


# ---------------------------------------------------------- Randfälle Spektren


def test_spektren_randfaelle() -> None:
    x = np.random.default_rng(0).standard_normal((3, 64))
    with pytest.raises(ValueError, match="Linienzahl"):
        block_spektren(x, n_linien=32)
    with pytest.raises(ValueError, match="Linienzahl"):
        block_spektren(x, n_linien=0)
    with pytest.raises(ValueError, match="Fenster"):
        block_spektren(x, n_linien=10, fenster="blackman")
    with pytest.raises(ValueError, match="erwartet"):
        block_spektren(x[0], n_linien=10)
    with pytest.raises(ValueError, match="erwartet"):
        block_spektren(np.zeros((0, 64)), n_linien=10)
    bad = x.copy()
    bad[1, 5] = np.nan
    with pytest.raises(ValueError, match="nicht endliche"):
        block_spektren(bad, n_linien=10)
    with pytest.raises(ValueError, match="verschiedene Formen"):
        gemittelte_spektren(x, x[:2], abtastfrequenz_hz=FS, n_linien=10)
    for fs in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError, match="Abtastfrequenz"):
            gemittelte_spektren(x, x, abtastfrequenz_hz=fs, n_linien=10)
    with pytest.raises(ValueError, match="Linienzahl"):
        frequenzachse_hz(64, 40, FS)


def test_ein_block_und_nullsignale() -> None:
    rng = np.random.default_rng(5)
    x = rng.standard_normal((1, 64))
    r = gemittelte_spektren(x, x, abtastfrequenz_hz=FS, n_linien=10)
    assert np.all(np.isnan(r.gamma2)) and r.hinweise
    assert np.allclose(r.h1, 1.0)
    # Referenz 0: H1 und gamma2 NaN; Antwort 0: H2 NaN
    xx = rng.standard_normal((4, 64))
    r0 = gemittelte_spektren(xx, np.zeros((4, 64)), abtastfrequenz_hz=FS, n_linien=10)
    assert np.all(np.isnan(r0.h1)) and np.all(np.isnan(r0.h2)) and np.all(np.isnan(r0.gamma2))
    r1 = gemittelte_spektren(np.zeros((4, 64)), xx, abtastfrequenz_hz=FS, n_linien=10)
    assert np.all(np.isnan(r1.h2)) and np.all(r1.h1 == 0)


def test_vergleich_mit_psv_nur_ausgabe() -> None:
    f = np.array([1.0, 2.0, 3.0])
    psv = {"AP": np.array([1.0, 2.0, 4.0]), "H1": np.array([1 + 1j, 2.0, 0.0 + 1e-12j])}
    eig = {"AP": np.array([1.0, 2.2, 4.0]), "H1": np.array([1 + 1j, 2.0, 1e-3j])}
    v = vergleiche_mit_psv(
        f, eig, psv, einstellungen_eigen={"fenster": "rechteck"}, einstellungen_psv={"se": "Fast"}
    )
    ap = next(a for a in v.abweichungen if a.name == "AP")
    assert ap.max_relativ == pytest.approx(0.1) and ap.index_max == 1 and ap.linie_k_max == 2
    assert ap.frequenz_max_hz == 2.0 and ap.median_relativ == 0.0
    h1 = next(a for a in v.abweichungen if a.name == "H1")
    assert (
        h1.index_max == 2
        and h1.linie_k_max == 3
        and h1.max_relativ == pytest.approx(1e-3 / (1e-6 * 2.0), rel=1e-6)
    )
    assert v.einstellungen_eigen == {"fenster": "rechteck"} and v.einstellungen_psv == {
        "se": "Fast"
    }
    assert not hasattr(v, "bestanden")
    ok = {"AP": np.ones(3)}
    with pytest.raises(ValueError, match="Größennamen"):
        vergleiche_mit_psv(f, ok, {"X": np.ones(3)}, einstellungen_eigen={}, einstellungen_psv={})
    with pytest.raises(ValueError, match="Größennamen"):
        vergleiche_mit_psv(f, {}, {}, einstellungen_eigen={}, einstellungen_psv={})
    with pytest.raises(ValueError, match="Form"):
        vergleiche_mit_psv(f, {"AP": np.ones(2)}, ok, einstellungen_eigen={}, einstellungen_psv={})
    with pytest.raises(ValueError, match="nicht endliche"):
        vergleiche_mit_psv(
            f, {"AP": np.array([1, np.nan, 1.0])}, ok, einstellungen_eigen={}, einstellungen_psv={}
        )
    with pytest.raises(ValueError, match="überall 0"):
        vergleiche_mit_psv(f, ok, {"AP": np.zeros(3)}, einstellungen_eigen={}, einstellungen_psv={})
    with pytest.raises(ValueError, match="frequenz_hz"):
        vergleiche_mit_psv(np.array([]), ok, ok, einstellungen_eigen={}, einstellungen_psv={})


# ------------------------------------------------------------- Golden-Plausibilität

GOLDEN = (
    Path(__file__).resolve().parents[3]
    / "in_progress"
    / "versuche"
    / "2026-11-02_prototyp"
    / "golden_punkt1_label132.csv"
)


@pytest.mark.skipif(not GOLDEN.is_file(), reason="Golden-CSV nicht vorhanden")
def test_golden_massenlinie_plausibilitaet() -> None:
    """Nur Plausibilität (FG-07 4.3), kein Sollwert: Mobilität Vib Z/Ref1, Transferpunkt.

    Erwartung 4,5 bis 6,7 kg (Ablaufplan E1); gerechnet 5,46 kg. γ² liegt in der CSV nicht
    vor und wird daher als 1 gesetzt (Band wird übergeben, keine Maskenwirkung).
    """
    zeilen = GOLDEN.read_text(encoding="utf-8").splitlines()[1:]
    d = np.array([[float(s) for s in z.split(";")] for z in zeilen])
    f = d[:, 0]
    y = d[:, 11] + 1j * d[:, 12]
    akzeleranz = 1j * 2 * np.pi * f * y
    r = schaetze_masse(f, akzeleranz, np.ones(f.size), band_hz=(1.25, 6.25))
    assert r.n_linien == 9
    assert 4.5 <= r.masse_kg <= 6.7
    assert r.masse_kg == pytest.approx(5.46, abs=0.01)


def test_gamma2_pruefung() -> None:
    f, h = F_BAND, np.full(9, 0.2, dtype=complex)
    for bad in (np.inf, 1.0 + 1e-6, -1e-6, 7.0):
        g = np.ones(9)
        g[3] = bad
        with pytest.raises(ValueError, match="gamma2"):
            schaetze_masse(f, h, g, band_hz=BAND, n_bloecke=5, fenster="rechteck")
    # Rundung innerhalb der Toleranz wird auf 1 begrenzt: kein epsilon = 0 durch γ² > 1
    r = schaetze_masse(f, h, np.full(9, 1.0 + 1e-12), band_hz=BAND, n_bloecke=5, fenster="rechteck")
    assert r.gamma2_mittel == 1.0 and r.zufallsfehler_rel == 0.0
    # NaN bleibt erlaubt und wird ausgeschlossen
    g = np.ones(9)
    g[0] = np.nan
    assert schaetze_masse(f, h, g, band_hz=BAND).n_linien == 8


def test_phase_relativ_zur_mittelphase_nahe_pi() -> None:
    f = F_BAND
    h = np.array([0.2 * np.exp(1j * (np.pi - 1e-3 * (-1) ** i)) for i in range(9)], dtype=complex)
    r = schaetze_masse(f, h, np.ones(9), band_hz=BAND)
    assert abs(abs(r.phase_mittel_rad) - np.pi) < 1e-3
    assert r.phase_rel_min_rad == pytest.approx(-1e-3, abs=2e-4)
    assert r.phase_rel_max_rad == pytest.approx(1e-3, abs=2e-4)
    assert r.phase_rel_max_rad - r.phase_rel_min_rad < 3e-3  # kein Umklappen auf 2π
    # gegenphasige Linien: Phasorenmittel verschwindet -> Mittelphase nicht bestimmt
    hg = np.array([0.2, -0.2] * 4, dtype=complex)
    rg = schaetze_masse(f[:8], hg, np.ones(8), band_hz=(1.25, 5.625))
    assert math.isnan(rg.phase_rel_min_rad) and math.isnan(rg.phase_rel_max_rad)
    assert rg.masse_kg == pytest.approx(5.0)


def test_linienzahlen_und_fensterpruefung() -> None:
    f, h = F_BAND, np.full(9, 0.2, dtype=complex)
    g = np.ones(9)
    g[[1, 4]] = [0.5, np.nan]
    r = schaetze_masse(f, h, g, band_hz=BAND)
    assert (r.n_linien, r.n_linien_band, r.n_ausgeschlossen) == (7, 9, 2)
    r_aussen = schaetze_masse(f, h, g, band_hz=(2.5, 3.75))
    assert r_aussen.n_linien_band == 3 and r_aussen.n_linien + r_aussen.n_ausgeschlossen == 3
    r0 = schaetze_masse(f, h, np.full(9, 0.1), band_hz=BAND)
    assert (r0.n_linien, r0.n_linien_band, r0.n_ausgeschlossen) == (0, 9, 9)
    with pytest.raises(ValueError, match="Fenster"):
        schaetze_masse(f, h, np.ones(9), band_hz=BAND, fenster="Rechteck")
    ohne = schaetze_masse(f, h, np.ones(9), band_hz=BAND, n_bloecke=5)
    assert ohne.zufallsfehler_rel is None and any("ohne Fenster" in t for t in ohne.hinweise)
