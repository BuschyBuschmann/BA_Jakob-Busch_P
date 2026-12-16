"""R-070, Etappe K1: lokales Koordinatensystem aus der Flächennormalen (FG-06 Abschnitt 5).

Referenzfälle RF-L1 bis RF-L8 mit den Sollwerten aus FG-06, dazu Orakel (``bezug3d.zerlege``),
Umkehr der Normalen, Reihenfolge R·D, Orte und Fehlerfälle (fail-closed).

Toleranzen (KONVENTIONEN, Nutzerentscheidung 2026-11-14): Sollwerte, die FG-06 mit zehn
Nachkommastellen nennt, gelten mit der halben Einheit der letzten Stelle (``TOL_FG`` = 5e-11).
Selbstkonsistenz-Relationen (Orthogonalität, Hin und zurück, Invarianz) rechnen in float64
mit Rundung ~1e-16; ``TOL_REL`` = 1e-12 lässt vier Größenordnungen Reserve.
Zufallsfälle: Seed 20261216, geprüft werden Relationen, keine Zufallswerte.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest

from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.auswertung.bezug3d import zerlege
from ldv_automation.auswertung.laden import lade_svd
from ldv_automation.auswertung.lokal_ks import (
    HINWEIS_M12,
    TANGENTIAL_MIN,
    LokalesKs,
    _pruefe_drehung,
    drehe_nach_lokal,
    drehe_nach_ursprung,
    drehe_orte,
    konstruiere_ks,
    ks_am_punkt,
)
from ldv_automation.auswertung.schwingform import ellipse_kennwerte
from ldv_automation.auswertung.vergleich import mac

TOL_FG = 5e-11
TOL_REL = 1e-12
SEED = 20261216
DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"

N30 = np.array([0.5, 0.0, math.sqrt(3.0) / 2.0])
V_L2 = np.array([0.3 + 0.1j, 0.2j, 1.0 + 0.0j])
R_L2 = np.array(
    [[0.8660254038, 0.0, -0.5], [0.0, 1.0, 0.0], [0.5, 0.0, 0.8660254038]],
)


def einheit(theta_deg: float, phi_deg: float) -> npt.NDArray[np.float64]:
    t, p = math.radians(theta_deg), math.radians(phi_deg)
    return np.array([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)])


def fg_gleich(ist: npt.ArrayLike, soll: npt.ArrayLike) -> bool:
    """Real- und Imaginärteil je einzeln innerhalb der halben letzten Stelle (``TOL_FG``)."""
    a = np.asarray(ist, dtype=np.complex128)
    b = np.asarray(soll, dtype=np.complex128)
    return bool(
        np.allclose(a.real, b.real, rtol=0.0, atol=TOL_FG)
        and np.allclose(a.imag, b.imag, rtol=0.0, atol=TOL_FG)
    )


def zufall_komplex(rng: np.random.Generator, *form: int) -> npt.NDArray[np.complex128]:
    return np.asarray(rng.normal(size=form) + 1j * rng.normal(size=form), dtype=np.complex128)


# --- RF-L1 bis RF-L3 --------------------------------------------------------------------------


def test_rf_l1_normale_z_ist_identitaet_exakt() -> None:
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    assert np.array_equal(ks.drehung, np.eye(3))
    v = V_L2
    assert np.array_equal(drehe_nach_lokal(v, ks), v.astype(np.complex128))
    assert not ks.tangentialachse_ersatz and not ks.orientierung_unsicher


def test_rf_l2_ebene_30_grad_um_y() -> None:
    ks = konstruiere_ks(N30)
    assert np.allclose(ks.drehung, R_L2, rtol=0.0, atol=TOL_FG)
    vl = drehe_nach_lokal(V_L2, ks)
    soll = np.array([-0.2401923789 + 0.0866025404j, 0.2j, 1.0160254038 + 0.05j])
    assert fg_gleich(vl, soll)
    # Normen: Hermite-Norm und |v_t| (= FG-03 RF-G1)
    assert np.linalg.norm(vl) == pytest.approx(1.0677078252, abs=TOL_FG)
    assert np.linalg.norm(V_L2) == pytest.approx(np.linalg.norm(vl), rel=0.0, abs=TOL_REL)
    betrag_t = math.sqrt(abs(vl[0]) ** 2 + abs(vl[1]) ** 2)
    assert betrag_t == pytest.approx(0.3243337461, abs=TOL_FG)


def test_rf_l3_45_grad_geneigt_azimut_60() -> None:
    n = einheit(45.0, 60.0)
    ks = konstruiere_ks(n)
    r = ks.drehung
    assert np.allclose(n, [0.3535533906, 0.6123724357, 0.7071067812], rtol=0.0, atol=TOL_FG)
    assert np.allclose(r[0], [0.9354143467, -0.2314550249, -0.2672612419], rtol=0.0, atol=TOL_FG)
    assert np.allclose(r[1], [0.0, 0.7559289460, -0.6546536707], rtol=0.0, atol=TOL_FG)
    assert np.allclose(r[2], n, rtol=0.0, atol=TOL_REL)
    assert np.allclose(r @ n, [0.0, 0.0, 1.0], rtol=0.0, atol=TOL_REL)
    assert np.linalg.det(r) == pytest.approx(1.0, abs=TOL_REL)
    assert np.max(np.abs(r @ r.T - np.eye(3))) <= TOL_REL
    # x' ist die auf die Tangentialebene projizierte globale x-Achse
    t = np.array([1.0, 0.0, 0.0]) - n[0] * n
    assert np.allclose(r[0], t / np.linalg.norm(t), rtol=0.0, atol=TOL_REL)
    # Hin und zurück
    v_lokal = np.array([0.1 + 0.2j, -0.3j, 1.0 + 0.5j])
    v = drehe_nach_ursprung(v_lokal, ks)
    soll = np.array(
        [
            0.4470948253 + 0.3638595646j,
            0.5892269332 + 0.0331165291j,
            0.6803806570 + 0.4964972434j,
        ]
    )
    assert fg_gleich(v, soll)
    assert np.allclose(drehe_nach_lokal(v, ks), v_lokal, rtol=0.0, atol=TOL_REL)


# --- RF-L4: Kugel -----------------------------------------------------------------------------


def test_rf_l4a_kugelpunkt_varianten_e_und_p() -> None:
    n0 = einheit(40.0, 25.0)
    assert np.allclose(n0, [0.5825634161, 0.2716537823, 0.7660444431], rtol=0.0, atol=TOL_FG)
    ks0 = konstruiere_ks(n0)
    r0 = np.array(
        [
            [0.8127852522, -0.1947077103, -0.5490619649],
            [0.0, 0.9424930398, -0.3342257768],
            [0.5825634161, 0.2716537823, 0.7660444431],
        ]
    )
    assert np.allclose(ks0.drehung, r0, rtol=0.0, atol=TOL_FG)
    n1 = einheit(50.0, 25.0)
    # Variante E: ein R (am Punkt 0) für den Nachbarpunkt
    ve = drehe_nach_lokal(n1.astype(np.complex128), ks0)
    assert np.allclose(ve.imag, 0.0, rtol=0.0, atol=0.0)
    assert np.allclose(ve.real, [0.1483283252, 0.0902906282, 0.9848077530], rtol=0.0, atol=TOL_FG)
    assert ve[2].real == pytest.approx(math.cos(math.radians(10.0)), abs=TOL_REL)
    # Variante P: jeder Punkt sein eigenes R: radiales Atmen ergibt überall (0, 0, 1)
    for theta, phi in ((40.0, 25.0), (50.0, 25.0), (20.0, 100.0), (10.0, -70.0)):
        n = einheit(theta, phi)
        vp = drehe_nach_lokal(n.astype(np.complex128), konstruiere_ks(n))
        assert np.allclose(vp, [0.0, 0.0, 1.0], rtol=0.0, atol=TOL_REL)


def _kugelnetz(
    h_grad: float,
) -> tuple[npt.NDArray[np.float64], list[tuple[int, int, int, int]], int, int]:
    """Kugel R = 0,5 m, θ in [20°, 60°], φ in [0°, 90°], Raster ``h_grad``, Vierecke."""
    h = math.radians(h_grad)
    thetas = np.arange(math.radians(20.0), math.radians(60.0) + 1e-9, h)
    phis = np.arange(0.0, math.radians(90.0) + 1e-9, h)
    punkte = np.array(
        [
            0.5
            * np.array(
                [
                    math.sin(t) * math.cos(p),
                    math.sin(t) * math.sin(p),
                    math.cos(t),
                ]
            )
            for t in thetas
            for p in phis
        ]
    )
    nt, npp = len(thetas), len(phis)
    elemente = [
        (i * npp + j, (i + 1) * npp + j, (i + 1) * npp + j + 1, i * npp + j + 1)
        for i in range(nt - 1)
        for j in range(npp - 1)
    ]
    return punkte, elemente, nt, npp


def test_rf_l4b_kugelnetz_normalenfehler_und_radiales_atmen() -> None:
    x, elemente, nt, npp = _kugelnetz(5.0)
    winkel_max = 0.0
    for i in range(1, nt - 1):
        for j in range(1, npp - 1):
            p = i * npp + j
            ks = ks_am_punkt(x, elemente, p)
            radial = x[p] / 0.5
            cos_w = float(np.clip(ks.normale @ radial, -1.0, 1.0))
            winkel_max = max(winkel_max, math.degrees(math.acos(cos_w)))
    # Diskretisierungsfehler (nicht Rundung): beobachtet 0,234° bei h = 5°
    assert winkel_max <= 0.3
    mitte = (nt // 2) * npp + npp // 2
    ks = ks_am_punkt(x, elemente, mitte)
    vl = drehe_nach_lokal((x[mitte] / 0.5).astype(np.complex128), ks)
    assert np.max(np.abs(vl[:2])) <= math.sin(math.radians(0.3))
    assert vl[2].real >= 0.99998


# --- RF-L5: Randfälle -------------------------------------------------------------------------


def test_rf_l5a_normale_parallel_x_ersatzachse() -> None:
    ks = konstruiere_ks([1.0, 0.0, 0.0])
    soll = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
    assert np.allclose(ks.drehung, soll, rtol=0.0, atol=1e-15)
    assert ks.tangentialachse_ersatz and ks.orientierung_unsicher


def test_rf_l5b_normale_y() -> None:
    ks = konstruiere_ks([0.0, 1.0, 0.0])
    soll = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
    assert np.allclose(ks.drehung, soll, rtol=0.0, atol=1e-15)
    assert not ks.tangentialachse_ersatz and ks.orientierung_unsicher


@pytest.mark.parametrize(("winkel_grad", "ersatz"), [(5.0, True), (6.0, False)])
def test_rf_l5c_schwelle_der_ersatzachse(winkel_grad: float, ersatz: bool) -> None:
    w = math.radians(winkel_grad)
    n = np.array([math.cos(w), 0.0, math.sin(w)])  # Winkel zur x-Achse in der x-z-Ebene
    ks = konstruiere_ks(n)
    assert ks.tangentialachse_ersatz is ersatz
    # ‖t‖ = sin(Winkel) gegen die Schwelle τ = 0,1: 0,0872 bzw. 0,1045
    assert (math.sin(w) < TANGENTIAL_MIN) is ersatz
    assert np.max(np.abs(ks.drehung @ ks.drehung.T - np.eye(3))) <= TOL_REL
    assert np.linalg.det(ks.drehung) == pytest.approx(1.0, abs=TOL_REL)


def test_rf_l5d_normale_minus_z_wird_ausgerichtet() -> None:
    ks = konstruiere_ks([0.0, 0.0, -1.0])
    assert np.array_equal(ks.drehung, np.eye(3))
    assert np.array_equal(ks.normale, [0.0, 0.0, 1.0])
    ks_rueck = konstruiere_ks([0.0, 0.0, -1.0], annahmen2=AnnahmenStufe2(e_ref=(0.0, 0.0, -1.0)))
    assert np.array_equal(ks_rueck.drehung, np.diag([1.0, -1.0, -1.0]))


def test_rf_l5e_nicht_normiert_gibt_hinweis() -> None:
    ks = konstruiere_ks(2.0 * N30)
    assert np.allclose(ks.drehung, konstruiere_ks(N30).drehung, rtol=0.0, atol=1e-15)
    assert any("nicht normiert" in h for h in ks.hinweise)
    assert not any("nicht normiert" in h for h in konstruiere_ks(N30).hinweise)


@pytest.mark.parametrize(
    "normale",
    [[0.0, 0.0, 0.0], [math.nan, 0.0, 1.0], [math.inf, 0.0, 0.0], [1.0, 2.0], [[0.0, 0.0, 1.0]]],
)
def test_rf_l5f_ungueltige_normale_wirft_valueerror(normale: object) -> None:
    with pytest.raises(ValueError):
        konstruiere_ks(normale)  # type: ignore[arg-type]


def test_rf_l5g_nan_in_einer_komponente_macht_alle_drei_nan() -> None:
    ks = konstruiere_ks(N30)  # R hat Nullkoeffizienten: 0·NaN muss trotzdem NaN geben
    assert (ks.drehung == 0.0).any()
    vl = drehe_nach_lokal(np.array([math.nan, 1.0, 1.0]), ks)
    assert np.isnan(vl.real).all() and np.isnan(vl.imag).all()


# --- RF-L6: MAC und Ellipse -------------------------------------------------------------------


def test_rf_l6_mac_ellipse_invarianz() -> None:
    rng = np.random.default_rng(SEED)
    p = 30
    phi = zufall_komplex(rng, p, 3)
    psi = phi + 0.1 * zufall_komplex(rng, p, 3)
    ks = konstruiere_ks(einheit(37.0, 110.0))
    # gemeinsames R (Variante E): MAC unverändert
    m0 = mac(phi, psi)
    assert mac(drehe_nach_lokal(phi, ks), drehe_nach_lokal(psi, ks)) == pytest.approx(
        m0, rel=TOL_REL, abs=0.0
    )
    # Variante P: je Punkt dasselbe R_p in A und B
    ks_p = [konstruiere_ks(einheit(5.0 + k, 7.0 * k)) for k in range(p)]
    a = np.stack([drehe_nach_lokal(phi[k], ks_p[k]) for k in range(p)])
    b = np.stack([drehe_nach_lokal(psi[k], ks_p[k]) for k in range(p)])
    assert mac(a, b) == pytest.approx(m0, rel=TOL_REL, abs=0.0)
    # verschiedene R in A und B: MAC fällt deutlich unter 1, auch für dieselbe Form
    ks2 = konstruiere_ks(einheit(20.0, -40.0))
    assert mac(drehe_nach_lokal(phi, ks), drehe_nach_lokal(phi, ks2)) < 1.0 - 1e-3
    # Betrag und Ellipsenkennwerte je Punkt invariant (Kürzung bei auslenkung_min: rtol 1e-10)
    lokal_kennwerte = ellipse_kennwerte(drehe_nach_lokal(phi, ks))
    for glob, lok in zip(ellipse_kennwerte(phi), lokal_kennwerte, strict=True):
        assert np.allclose(glob, lok, rtol=1e-10, atol=0.0)


# --- RF-L7: einzelne Mode ---------------------------------------------------------------------


def test_rf_l7_sdof_spitze_in_allen_komponenten_gleich() -> None:
    f = np.arange(80.0, 120.0 + 1e-9, 0.05)
    fr, zeta = 100.0, 0.01
    w, wr = 2.0 * np.pi * f, 2.0 * np.pi * fr
    g = 1j * w / (wr**2 - w**2 + 2j * zeta * wr * w)
    u = np.array([0.3, 0.2, 1.0])
    ks = konstruiere_ks(einheit(30.0, 0.0))
    h = np.outer(g, u).astype(np.complex128)
    hl = drehe_nach_lokal(h, ks)  # (K, 3), Komponentenachse zuletzt
    soll_index = round((fr - 80.0) / 0.05)
    assert soll_index == 400
    assert np.array_equal(np.argmax(np.abs(h), axis=0), [soll_index] * 3)
    assert np.array_equal(np.argmax(np.abs(hl), axis=0), [soll_index] * 3)
    verhaeltnis = np.max(np.abs(hl), axis=0) / np.max(np.abs(g))
    assert np.allclose(verhaeltnis, np.abs(ks.drehung @ u), rtol=TOL_REL, atol=0.0)
    assert np.allclose(verhaeltnis, [0.2401923789, 0.2, 1.0160254038], rtol=0.0, atol=TOL_FG)
    # ζ aus der Halbwertsbreite je lokaler Komponente gleich (gleiche Linienmenge)
    zetas = []
    for c in range(3):
        a = np.abs(hl[:, c])
        sel = np.flatnonzero(a >= a.max() / math.sqrt(2.0))
        zetas.append((f[sel[-1]] - f[sel[0]]) / (2.0 * fr))
    assert zetas[0] == zetas[1] == zetas[2]
    # Breite ist ein Vielfaches von 0,05 Hz (±1 Schritt je Flanke): Toleranz 2 Schritte/(2 fr)
    assert zetas[0] == pytest.approx(zeta, abs=2 * 0.05 / (2.0 * fr))


# --- Orakel, Umkehr, Reihenfolge, Orte --------------------------------------------------------


def _zufalls_normalen(rng: np.random.Generator, anzahl: int) -> npt.NDArray[np.float64]:
    n = rng.normal(size=(anzahl, 3))
    n[:, 2] = np.abs(n[:, 2]) + 1.0  # überwiegend +z, wie die Beispielgeometrie
    return np.asarray(n / np.linalg.norm(n, axis=1)[:, None], dtype=np.float64)


def test_orakel_zerlege_normal_und_tangentialanteil() -> None:
    rng = np.random.default_rng(SEED)
    n = _zufalls_normalen(rng, 135)
    v = zufall_komplex(rng, 135, 3)
    z = zerlege(v, n)
    lokal = np.stack([drehe_nach_lokal(v[p], konstruiere_ks(n[p])) for p in range(135)])  # (135, 3)
    assert np.allclose(lokal[:, 2], z.v_normal, rtol=0.0, atol=TOL_REL)
    tang = np.sqrt(np.abs(lokal[:, 0]) ** 2 + np.abs(lokal[:, 1]) ** 2)
    assert np.allclose(tang, z.betrag_tangential_psv, rtol=0.0, atol=TOL_REL)


def test_umkehr_normale_umkehren_a4() -> None:
    n = einheit(45.0, 60.0)
    ks = konstruiere_ks(n)
    ku = konstruiere_ks(n, umkehren=True)
    assert np.array_equal(ku.drehung, np.diag([1.0, -1.0, -1.0]) @ ks.drehung)
    assert ku.umgekehrt and not ks.umgekehrt
    assert np.array_equal(ku.normale, -ks.normale)
    assert np.linalg.det(ku.drehung) == pytest.approx(1.0, abs=TOL_REL)
    v = np.array([0.1 + 0.2j, -0.3j, 1.0 + 0.5j])
    vl, vu = drehe_nach_lokal(v, ks), drehe_nach_lokal(v, ku)
    assert vu[0] == vl[0] and vu[1] == -vl[1] and vu[2] == -vl[2]
    assert np.allclose(np.abs(vu), np.abs(vl), rtol=0.0, atol=0.0)
    eta_l = abs(vl[2]) ** 2 / np.sum(np.abs(vl) ** 2)
    eta_u = abs(vu[2]) ** 2 / np.sum(np.abs(vu) ** 2)
    assert eta_u == pytest.approx(eta_l, rel=0.0, abs=TOL_REL)
    assert any("umgekehrt" in h for h in ku.hinweise)
    assert np.allclose(drehe_nach_ursprung(vu, ku), v, rtol=0.0, atol=TOL_REL)


def test_umkehr_ueber_ks_am_punkt() -> None:
    x, elemente, nt, npp = _kugelnetz(5.0)
    p = (nt // 2) * npp + npp // 2
    ks = ks_am_punkt(x, elemente, p)
    ku = ks_am_punkt(x, elemente, p, umkehren=True)
    assert np.array_equal(ku.drehung, np.diag([1.0, -1.0, -1.0]) @ ks.drehung)


def test_reihenfolge_erst_d_dann_r() -> None:
    d = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])  # 90° um z
    annahmen2 = AnnahmenStufe2(drehung_komponenten=d.tolist())
    ks = konstruiere_ks(einheit(45.0, 60.0), annahmen2=annahmen2)
    v = np.array([0.1 + 0.2j, -0.3j, 1.0 + 0.5j])
    soll = ks.drehung @ (d @ v)
    assert np.allclose(drehe_nach_lokal(v, ks), soll, rtol=0.0, atol=TOL_REL)
    assert not np.allclose(drehe_nach_lokal(v, ks), d @ (ks.drehung @ v), rtol=0.0, atol=1e-3)
    assert np.allclose(drehe_nach_ursprung(soll, ks), v, rtol=0.0, atol=TOL_REL)


def test_komponentenachse_mitte_wie_letzte_achse() -> None:
    rng = np.random.default_rng(SEED)
    ks = konstruiere_ks(einheit(37.0, 110.0))
    feld = zufall_komplex(rng, 4, 3, 5)  # (P, 3, K)
    soll = np.stack([drehe_nach_lokal(feld[:, :, k], ks) for k in range(5)], axis=2)
    ist = drehe_nach_lokal(feld, ks, achse=1)
    assert ist.shape == feld.shape
    assert np.allclose(ist, soll, rtol=0.0, atol=TOL_REL)
    with pytest.raises(ValueError, match="Länge 3"):
        drehe_nach_lokal(feld, ks, achse=2)
    with pytest.raises(ValueError, match="Länge 3"):
        drehe_nach_ursprung(np.float64(1.0), ks)


def test_orte_r_gedreht_um_den_punkt() -> None:
    # geneigte Platte (n = N30): alle Orte liegen im lokalen KS bei z' = 0
    rng = np.random.default_rng(SEED)
    e1 = np.array([math.sqrt(3.0) / 2.0, 0.0, -0.5])  # in der Platte
    e2 = np.array([0.0, 1.0, 0.0])
    st = rng.uniform(-0.3, 0.3, size=(20, 2))
    x = 0.01 * N30 + st[:, :1] * e1 + st[:, 1:] * e2
    ks = konstruiere_ks(N30, punkt=3, ursprung_m=x[3])
    lokal = drehe_orte(x, ks)
    assert np.allclose(lokal[:, 2], 0.0, rtol=0.0, atol=TOL_REL)
    assert np.array_equal(lokal[3], np.zeros(3))  # gewählter Punkt = Ursprung
    # Abstände bleiben erhalten (Drehung)
    assert np.linalg.norm(lokal[0] - lokal[1]) == pytest.approx(
        np.linalg.norm(x[0] - x[1]), rel=TOL_REL
    )
    # explizit: r' = R·r ohne Ursprung des KS, mit eigenem Ursprung
    ohne = konstruiere_ks(N30)
    assert np.allclose(drehe_orte(x, ohne), x @ ohne.drehung.T, rtol=0.0, atol=TOL_REL)
    assert np.allclose(
        drehe_orte(x, ohne, ursprung_m=x[0]), (x - x[0]) @ ohne.drehung.T, rtol=0.0, atol=TOL_REL
    )
    # Orte ohne D: D wirkt nur auf Komponenten
    d = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    mit_d = konstruiere_ks(N30, annahmen2=AnnahmenStufe2(drehung_komponenten=d.tolist()))
    assert np.array_equal(drehe_orte(x, mit_d), drehe_orte(x, ohne))
    with pytest.raises(ValueError, match="Orte"):
        drehe_orte(x[:, :2], ks)
    with pytest.raises(ValueError, match="Ursprung"):
        drehe_orte(x, ks, ursprung_m=[0.0, 0.0])


# --- Hinweise, Annahmen, Punktwahl ------------------------------------------------------------


def test_m12_hinweis_bis_zur_bestaetigung() -> None:
    ks = konstruiere_ks(N30)
    assert HINWEIS_M12 in ks.hinweise
    assert {e.nr for e in ks.annahmen} == {"M12", "M13"}
    bestaetigt = konstruiere_ks(N30, annahmen2=AnnahmenStufe2(status={"M12": "bestätigt am 2027"}))
    assert HINWEIS_M12 not in bestaetigt.hinweise
    assert bestaetigt.annahmen[0].ist_bestaetigt


def test_text_nennt_punkt() -> None:
    assert konstruiere_ks(N30).text == "lokales KS"
    assert konstruiere_ks(N30, punkt=4).text == "lokales KS an Punkt-Index 4"
    assert konstruiere_ks(N30, punkt=4, label=296).text == "lokales KS an Punkt 296"


def _ebene_4_punkte() -> tuple[npt.NDArray[np.float64], list[tuple[int, ...]]]:
    x = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0], [5.0, 5.0, 0.0]]
    )
    return x, [(0, 1, 2, 3)]


def test_a3_punkt_ohne_element_wirft_valueerror_statt_identitaet() -> None:
    x, elemente = _ebene_4_punkte()
    ks = ks_am_punkt(x, elemente, 0)
    assert np.array_equal(ks.drehung, np.eye(3))
    with pytest.raises(ValueError, match="kein lokales KS am Punkt 99") as info:
        ks_am_punkt(x, elemente, 4, label=99)
    assert "Punkte ohne Element" in str(info.value)  # Hinweistext aus punkt_normalen
    with pytest.raises(ValueError, match="kein lokales KS am Punkt Index 0"):
        ks_am_punkt(x, [], 0)


def test_a3_entartetes_element_und_nullsumme() -> None:
    # alle Punkte kollinear: entartetes Element → NaN-Normale → ValueError
    x = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0], [3.0, 0.0, 0.0]])
    with pytest.raises(ValueError, match="kein lokales KS"):
        ks_am_punkt(x, [(0, 1, 2, 3)], 1)


def test_selbstpruefung_drehung() -> None:
    _pruefe_drehung(np.eye(3))
    with pytest.raises(ValueError, match="keine eigentliche Drehung"):
        _pruefe_drehung(np.diag([1.0, -1.0, 1.0]))  # Spiegelung: det = -1
    with pytest.raises(ValueError, match="keine eigentliche Drehung"):
        _pruefe_drehung(1.001 * np.eye(3))  # nicht orthogonal


def test_ks_am_punkt_parameterpruefung() -> None:
    x, elemente = _ebene_4_punkte()
    for falsch in (-1, 5, True):
        with pytest.raises(ValueError, match="existiert nicht"):
            ks_am_punkt(x, elemente, falsch)
    with pytest.raises(ValueError, match=r"\(P, 3\)"):
        ks_am_punkt(x[:, :2], elemente, 0)


def test_ks_am_punkt_setzt_ursprung_und_herkunft() -> None:
    x, elemente = _ebene_4_punkte()
    ks = ks_am_punkt(x, elemente, 2, label=7)
    assert ks.punkt == 2 and ks.label == 7
    assert ks.ursprung_m is not None and np.array_equal(ks.ursprung_m, x[2])
    assert isinstance(ks, LokalesKs)


# --- RF-L8: Beispieldatei ---------------------------------------------------------------------


@pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")
def test_rf_l8_beispieldatei_punkt_80() -> None:
    geladen = lade_svd(DATEI)
    assert len(geladen.elemente) == 112 and all(len(e) == 4 for e in geladen.elemente)
    x = geladen.messdaten.punkte.koordinaten_m
    label = int(geladen.messdaten.punkte.label[80])
    assert label == 296
    ks = ks_am_punkt(x, geladen.elemente, 80, label=label)
    n_soll = [-0.0458040141, 0.0290315714, 0.9985284974]
    assert np.allclose(ks.normale, n_soll, rtol=0.0, atol=TOL_FG)
    r_soll = np.array(
        [
            [0.9989504454, 0.0013311596, 0.0457846669],
            [0.0, 0.9995776087, -0.0290620736],
            [-0.0458040141, 0.0290315714, 0.9985284974],
        ]
    )
    assert np.allclose(ks.drehung, r_soll, rtol=0.0, atol=TOL_FG)
    neigung_grad = math.degrees(math.acos(ks.normale[2]))
    assert neigung_grad == pytest.approx(3.1086, abs=5e-5)
    assert not ks.tangentialachse_ersatz and not ks.orientierung_unsicher
    # Orakel an der echten Geometrie: alle 135 Punkte
    from ldv_automation.auswertung.bezug3d import element_normalen, punkt_normalen

    n_p, _ = punkt_normalen(135, element_normalen(x, geladen.elemente))
    rng = np.random.default_rng(1)
    v = zufall_komplex(rng, 135, 3)
    z = zerlege(v, n_p)
    lokal = np.stack([drehe_nach_lokal(v[p], konstruiere_ks(n_p[p])) for p in range(135)])
    assert np.allclose(lokal[:, 2], z.v_normal, rtol=0.0, atol=TOL_REL)
    tang = np.sqrt(np.abs(lokal[:, 0]) ** 2 + np.abs(lokal[:, 1]) ** 2)
    assert np.allclose(tang, z.betrag_tangential_psv, rtol=0.0, atol=TOL_REL)
