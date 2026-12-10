"""Referenzfälle FG-05 (R-075 Kennwerttabelle, R-076 MAC): RF-M1 bis RF-M10, RF-K1 bis RF-K8.

Sollwerte unverändert aus FG-05 Abschnitt 5; Toleranzen und Begründung je Test. Die Formen sind
auf dem Raster 9 x 15 diskret orthogonal (FG-03 9.2); Labels 1 bis 135.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import numpy.typing as npt
import pytest
from aw_referenz import DF_HZ, erwartungswert_paar, mobilitaet_sdof

from ldv_automation.auswertung import Annahmen, werte_aus
from ldv_automation.auswertung.annahmen import SchwellenStufe2
from ldv_automation.auswertung.export import METHODE_SPITZEN
from ldv_automation.auswertung.gesamt import Auswertung
from ldv_automation.auswertung.kennwerte import (
    KennwertEingang,
    berechne_mac_matrizen,
    bilde_zeilen,
    erstelle_kennwerttabelle,
)
from ldv_automation.auswertung.modenfit import schaetze_daempfung
from ldv_automation.auswertung.stufe2 import METHODE_B1
from ldv_automation.auswertung.vergleich import (
    FORMEN_ABHAENGIG,
    HINWEIS_ACHSEN,
    HINWEIS_NULLVEKTOR,
    HINWEIS_PHASENKONVENTION,
    WENIGE_PUNKTE,
    ZU_WENIGE_PUNKTE,
    kreuz_mac,
    mac,
    phasenkonvention_gleich,
    vergleiche_messungen,
)

NX, NY, D = 9, 15, 0.029
GX, GY = np.meshgrid(np.arange(NX) * D, np.arange(NY) * D, indexing="ij")
X, Y = GX.ravel(), GY.ravel()
LX, LY = (NX - 1) * D, (NY - 1) * D


def phi(m: int, n: int) -> npt.NDArray[np.float64]:
    return np.asarray(
        np.sin(m * np.pi * (X + D) / (LX + 2 * D)) * np.sin(n * np.pi * (Y + D) / (LY + 2 * D))
    )


P11, P21, P12 = phi(1, 1), phi(2, 1), phi(1, 2)
LAB = np.arange(1, 136)


def spalte(v: npt.ArrayLike) -> npt.NDArray[np.complex128]:
    return np.asarray(v, dtype=np.complex128)[:, None]


F3 = [spalte(P11), spalte(P21), spalte(P12)]


# --- RF-M: MAC und Kreuz-MAC -----------------------------------------------------------------


def test_rf_m1_identische_messungen() -> None:
    k = kreuz_mac(F3, F3, LAB, LAB)
    np.testing.assert_allclose(k.matrix, np.eye(3), rtol=0, atol=1e-12)  # atol 1e-12: 135 Terme
    np.testing.assert_allclose(k.auto_a, np.eye(3), rtol=0, atol=1e-12)
    assert k.n_gemeinsam == 135 and k.n_freiheitsgrade == 135 and k.kennzeichen == ()


def test_rf_m2_skaliert_phasenverschoben_permutiert() -> None:
    fb = [(2 - 3j) * F3[2], np.exp(0.7j) * F3[0], -4.0 * F3[1]]
    k = kreuz_mac(F3, fb, LAB, LAB)
    perm = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], dtype=float)
    np.testing.assert_allclose(k.matrix, perm, rtol=0, atol=1e-12)


def test_rf_m3_mischung() -> None:
    fb = [spalte(P11 + 0.5 * P21), spalte(P21)]
    k = kreuz_mac(F3[:2], fb, LAB, LAB)
    np.testing.assert_allclose(k.matrix, [[0.8, 0.0], [0.2, 1.0]], rtol=0, atol=1e-12)


def test_rf_m4_punktabhaengige_phase() -> None:
    a = np.ones(40, dtype=complex)
    b = a.copy()
    b[20:] = 1j
    assert math.isclose(mac(a, b), 0.5, rel_tol=0, abs_tol=1e-12)
    assert math.isclose(mac(a, np.exp(1.1j) * a), 1.0, rel_tol=0, abs_tol=1e-12)


def test_rf_m5_hermitesch_und_konjugationsfalle() -> None:
    v = np.array([1, 1j]) / math.sqrt(2)
    assert math.isclose(mac(v, v), 1.0, rel_tol=0, abs_tol=1e-14)  # transponierte Form: 0
    assert math.isclose(mac(v, np.conj(v)), 0.0, rel_tol=0, abs_tol=1e-14)
    assert abs(v @ v) ** 2 < 1e-14  # die falsche Zählerform läge bei 0


def test_rf_m6_label_statt_reihenfolge() -> None:
    va = spalte([1, 2, 3, 4])
    vb = np.exp(1j * math.pi / 3) * spalte([4, 3, 2, 1])
    k = kreuz_mac([va], [vb], [10, 20, 30, 40], [40, 30, 20, 10])
    assert math.isclose(k.matrix[0, 0], 1.0, abs_tol=1e-12) and k.n_gemeinsam == 4
    assert math.isclose(mac(va, vb), 400 / 900, abs_tol=1e-14)  # falsch: Index statt Label
    # b) Labels nur auf einer Seite
    vb2 = spalte([1, 2, 3, -7])
    k2 = kreuz_mac([va], [vb2], [10, 20, 30, 40], [10, 20, 30, 50])
    assert math.isclose(k2.matrix[0, 0], 1.0, abs_tol=1e-12) and k2.n_gemeinsam == 3
    # c, d) Abhängigkeit von der Punktmenge
    eins = np.ones((4, 1), dtype=complex)
    b = spalte([1, 1, 1, -1])
    lab = [10, 20, 30, 40]
    assert math.isclose(kreuz_mac([eins], [b], lab, lab).matrix[0, 0], 0.25, abs_tol=1e-12)
    kd = kreuz_mac([eins], [b], lab, lab, gueltig_b=[True, True, True, False])
    assert math.isclose(kd.matrix[0, 0], 1.0, abs_tol=1e-12) and kd.n_gemeinsam == 3
    assert kd.n_ausgeschlossen == 1


def test_rf_m6_doppelte_labels_fehler() -> None:
    with pytest.raises(ValueError, match="doppelte Labels in B"):
        kreuz_mac([spalte([1, 2, 3])], [spalte([1, 2, 3])], [1, 2, 3], [1, 1, 2])


def test_rf_m7_randfaelle() -> None:
    lab = [10, 20, 30, 40]
    # a) NaN-Punkt entfällt als ganzer Punkt
    ka = kreuz_mac([spalte([1, 2, np.nan, 4])], [spalte([1, 2, 3, 4])], lab, lab)
    assert ka.n_gemeinsam == 3 and ka.n_ausgeschlossen == 1
    assert math.isclose(ka.matrix[0, 0], 1.0, abs_tol=1e-12)
    # b) keine gemeinsamen Labels
    kb = kreuz_mac([np.ones((4, 1))], [np.ones((4, 1))], lab, [1, 2, 3, 4])
    assert kb.n_gemeinsam == 0 and np.isnan(kb.matrix).all() and kb.hinweise
    # c) Nullvektor und N = 1
    assert math.isnan(mac(np.zeros(4), np.ones(4)))
    kc = kreuz_mac([spalte([1 + 2j])], [spalte([3 - 1j])], [1], [1])
    assert math.isnan(kc.matrix[0, 0]) and ZU_WENIGE_PUNKTE in kc.kennzeichen
    assert FORMEN_ABHAENGIG not in kc.kennzeichen
    # d) Mode fehlt in A: Zeile 2 NaN, übrige unverändert
    ones = np.ones((4, 1), dtype=complex)
    kd = kreuz_mac([ones, None], [ones, ones], lab, lab)
    assert np.isnan(kd.matrix[1]).all() and kd.matrix[0, 0] == pytest.approx(1.0, abs=1e-12)
    assert math.isclose(kd.matrix[0, 1], 1.0, abs_tol=1e-12)
    # N < Formenzahl und Warnschwelle (einstellbar)
    ke = kreuz_mac([ones[:2], ones[:2], ones[:2]], [ones[:2]], [1, 2], [1, 2])
    assert FORMEN_ABHAENGIG in ke.kennzeichen and WENIGE_PUNKTE in ke.kennzeichen
    kf = kreuz_mac([ones], [ones], lab, lab, warn_n=4)
    assert WENIGE_PUNKTE not in kf.kennzeichen
    with pytest.raises(ValueError, match="Komponentenzahl"):
        kreuz_mac([np.ones((4, 3))], [ones], lab, lab)


def _rotz(grad: float) -> npt.NDArray[np.float64]:
    c, s = math.cos(math.radians(grad)), math.sin(math.radians(grad))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def test_rf_m8_3d_und_drehung() -> None:
    a = np.stack([0.3 * P21, 0.2 * P11, P11], 1).astype(complex)
    b = np.stack([0.1 * P21, 0.05j * P11, P11], 1).astype(complex)
    r = _rotz(10.0)
    vorher = mac(a, b)
    assert math.isclose(vorher, 0.92734622528, rel_tol=1e-9)
    assert abs(vorher - mac(a @ r.T, b @ r.T)) <= 1e-12  # gemeinsame Drehung: invariant
    assert math.isclose(mac(a, a @ r.T), 0.9965074935, rel_tol=1e-9)
    assert math.isclose(mac(a, (a @ r.T) @ r), 1.0, abs_tol=1e-12)
    t = np.stack([0.1 * P21, 0.05j * P11, P11], 1)
    u = np.stack([0 * P11, 0 * P11, P11], 1)
    assert math.isclose(mac(t, u), 0.9876543210, rel_tol=1e-9)
    k = kreuz_mac([a], [b], LAB, LAB)  # 3D: N = 3 * 135
    assert k.n_freiheitsgrade == 405 and math.isclose(k.matrix[0, 0], vorher, rel_tol=1e-12)


@pytest.mark.parametrize("n", [3, 9, 27, 135, 405])
def test_rf_m9_zufallsniveau(n: int) -> None:
    rng = np.random.default_rng(20261209)
    a = rng.standard_normal((20000, n)) + 1j * rng.standard_normal((20000, n))
    b = rng.standard_normal((20000, n)) + 1j * rng.standard_normal((20000, n))
    mm = np.abs(np.sum(np.conj(a) * b, 1)) ** 2 / (
        np.sum(np.abs(a) ** 2, 1) * np.sum(np.abs(b) ** 2, 1)
    )
    assert float(mm.mean()) == pytest.approx(1.0 / n, rel=0.03)  # rtol 0,03 (FG-05 RF-M9)
    assert mac(a[0], b[0]) == pytest.approx(float(mm[0]), rel=1e-9)  # dieselbe Formel


@pytest.mark.parametrize(("snr_db", "rtol"), [(20, 0.03), (30, 0.01)])
def test_rf_m10_rauscheinfluss(snr_db: int, rtol: float) -> None:
    rng = np.random.default_rng(20261209)
    a = P11.astype(complex)
    s2 = float(np.mean(np.abs(a) ** 2)) / 10 ** (snr_db / 10)
    w = [
        mac(a, a + math.sqrt(s2 / 2) * (rng.standard_normal(135) + 1j * rng.standard_normal(135)))
        for _ in range(4000)
    ]
    soll = (135 - 1) / 135 / 10 ** (snr_db / 10)
    assert 1 - float(np.mean(w)) == pytest.approx(soll, rel=rtol)


# --- RF-K: Zeilenbildung ------------------------------------------------------------------------


def _zeilen(freqs: list[list[float]], tol: float) -> list[dict[int, int]]:
    mz = bilde_zeilen(freqs, tol)
    return [{x: i for x, i in enumerate(z) if i is not None} for z in mz.zeilen]


def test_rf_k1_drei_messungen() -> None:
    mz = bilde_zeilen(
        [[100.0, 150.2, 260.5], [100.3, 149.9, 261.4, 300.0], [100.1, 260.0, 300.4]], 1.5
    )
    assert _zeilen(
        [[100.0, 150.2, 260.5], [100.3, 149.9, 261.4, 300.0], [100.1, 260.0, 300.4]], 1.5
    ) == [{0: 0, 1: 0, 2: 0}, {0: 1, 1: 1}, {0: 2, 1: 2, 2: 1}, {1: 3, 2: 2}]
    assert mz.repraesentanten_hz == (100.0, 150.2, 260.5, 300.0)


def test_rf_k2_keine_doppelbelegung() -> None:
    assert _zeilen([[100.0], [100.5, 101.0]], 1.5) == [{0: 0, 1: 0}, {1: 1}]


def test_rf_k3_ohne_spitzen() -> None:
    assert _zeilen([[], [100.0]], 1.5) == [{1: 0}]
    assert _zeilen([[100.0], []], 1.5) == [{0: 0}]
    assert _zeilen([[], []], 1.5) == []


def test_rf_k4_gleichheit_zaehlt() -> None:
    assert _zeilen([[100.0], [101.5]], 1.5) == [{0: 0, 1: 0}]
    assert _zeilen([[100.0], [101.5001]], 1.5) == [{0: 0}, {1: 0}]


def test_rf_k5_reihenfolgeabhaengigkeit() -> None:
    assert _zeilen([[100.0], [101.0], [102.2]], 1.5) == [{0: 0, 1: 0}, {2: 0}]
    assert _zeilen([[101.0], [100.0], [102.2]], 1.5) == [{0: 0, 1: 0, 2: 0}]


def test_rf_k6_kette() -> None:
    mz = bilde_zeilen([[100.0], [102.0], [103.4]], 1.5)
    assert _zeilen([[100.0], [102.0], [103.4]], 1.5) == [{0: 0}, {1: 0, 2: 0}]
    assert mz.repraesentanten_hz == (100.0, 102.0)


def test_zeilenbildung_eingabepruefung() -> None:
    with pytest.raises(ValueError, match="df_tol_hz"):
        bilde_zeilen([[1.0]], -1.0)
    with pytest.raises(ValueError, match="endlich"):
        bilde_zeilen([[math.nan]], 1.0)


# --- RF-K7, RF-K8: Tabelle aus Einzelergebnissen ------------------------------------------------


def _sdof(df_off: float, zeta: float = 0.005) -> Auswertung:
    f = DF_HZ * (np.arange(1, 1601, dtype=np.float64) + df_off)
    h = mobilitaet_sdof(f, zeta=zeta)[None, :]
    daten = erwartungswert_paar(h, 1.0, 0.0, 0.0, form=(1, 1600))
    return werte_aus(dataclasses.replace(daten, frequenz_hz=f))


PAAR = ("Vib Z", "Ref1")


def test_rf_k8_sdof_stufe1_und_b1() -> None:
    a, b = _sdof(0.0), _sdof(0.37)
    ea, eb = KennwertEingang(name="A", auswertung=a), KennwertEingang(name="B", auswertung=b)
    t = erstelle_kennwerttabelle([ea, eb], PAAR)
    assert len(t.zeilen) == 1 and t.f_art == "Stufe 1"
    za, zb = t.zeilen[0].zellen
    assert za is not None and zb is not None
    assert za.zeta == pytest.approx(0.0065824, rel=1e-4) and zb.zeta == pytest.approx(
        0.010447, rel=1e-4
    )
    assert za.amplitude == pytest.approx(0.15915521, rel=1e-8)
    assert zb.amplitude == pytest.approx(0.10583090, rel=1e-7)
    assert "aufloesungsbegrenzt" in zb.kennzeichen and za.methode == METHODE_SPITZEN
    assert za.einheit and za.n_punkte == 1
    # RF-K7: bitgleich mit dem Einzelergebnis
    sp = b.paare[PAAR].spitzen.spitzen[0]
    assert zb.f_hz == sp.f_sp_hz and zb.zeta == sp.zeta and zb.band_u_hz == sp.f_l_hz
    assert zb.band_o_hz == sp.f_r_hz and zb.amplitude == sp.hoehe
    # B-1: beide ζ = 0,005, Methode einheitlich B-1
    ea1 = KennwertEingang(name="A", auswertung=a, b1=schaetze_daempfung(a, PAAR))
    eb1 = KennwertEingang(name="B", auswertung=b, b1=schaetze_daempfung(b, PAAR))
    t1 = erstelle_kennwerttabelle([ea1, eb1], PAAR)
    c1, c2 = t1.zeilen[0].zellen
    assert c1 is not None and c2 is not None and t1.f_art == "B-1"
    assert c1.methode == c2.methode == METHODE_B1 and c1.f_quelle == "B-1"
    assert c1.zeta == pytest.approx(0.005, rel=1e-6) and c2.zeta == pytest.approx(0.005, rel=1e-6)
    assert c1.band_u_hz < c1.f_hz < c1.band_o_hz
    # B-1 nur bei einer Messung: Stufe 1 für alle Zellen der Zeile
    gemischt = erstelle_kennwerttabelle([ea1, eb], PAAR)
    assert {z.methode for z in gemischt.zeilen[0].zellen if z is not None} == {METHODE_SPITZEN}


def test_tabelle_randfaelle() -> None:
    a = _sdof(0.0)
    e = KennwertEingang(name="A", auswertung=a)
    with pytest.raises(ValueError, match="ein bis 3"):
        erstelle_kennwerttabelle([e, e, e, e], PAAR)
    with pytest.raises(ValueError, match="ein bis 3"):
        erstelle_kennwerttabelle([], PAAR)
    t = erstelle_kennwerttabelle([e, e], ("Vib Q", "Ref1"))  # Paar fehlt überall
    assert t.zeilen == () and any("Kanalpaar fehlt" in h for h in t.hinweise)
    t2 = erstelle_kennwerttabelle([e], PAAR, df_tol_hz=0.5)
    assert t2.df_tol_hz == 0.5 and len(t2.zeilen) == 1
    t3 = erstelle_kennwerttabelle([e, e], PAAR)
    assert t3.df_tol_hz == 2.0 * DF_HZ  # N1: 2 Δf
    mix = erstelle_kennwerttabelle([e, KennwertEingang(name="B", auswertung=_sdof(0.0))], PAAR)
    assert len(mix.zeilen) == 1


# --- Integration: MAC-Matrizen aus Auswertungen -------------------------------------------------


MODEN = [(P11, 60.0), (P21, 110.0), (P12, 170.0)]


def _modell(
    labels: npt.NDArray[np.int64] | None = None,
    skala: tuple[complex, ...] = (1, 1, 1),
    df_off: float = 0.0,
    phase_gueltig: bool = True,
) -> Auswertung:
    f = DF_HZ * (np.arange(1, 1601, dtype=np.float64) + df_off)
    h = sum(
        skala[i] * form[:, None] * mobilitaet_sdof(f, fn_hz=fn, zeta=0.004)[None, :]
        for i, (form, fn) in enumerate(MODEN)
    )
    daten = erwartungswert_paar(h, 1.0, 0.0, 0.0, form=(135, 1600))
    daten = dataclasses.replace(
        daten,
        frequenz_hz=f,
        punkte=dataclasses.replace(
            daten.punkte,
            label=LAB.astype(np.int64) if labels is None else labels,
            koordinaten_m=np.column_stack([X, Y, np.zeros(135)]),
        ),
        phase_gueltig=phase_gueltig,
    )
    return werte_aus(daten)


def test_mac_matrizen_identisch_und_verschiedene_achsen() -> None:
    a = _modell()
    e_a = KennwertEingang(name="A", auswertung=a)
    t = erstelle_kennwerttabelle([e_a, e_a], PAAR)
    assert len(t.zeilen) == 3
    (m,) = berechne_mac_matrizen([e_a, e_a], t)
    np.testing.assert_allclose(np.diag(m.matrix), 1.0, atol=1e-12)  # A2 aus R-076
    assert m.n_gemeinsam == 135 and m.zeilen == (1, 2, 3) and not m.mac_3d
    np.testing.assert_allclose(m.matrix, m.matrix.T, atol=1e-12)
    # Teilauswahl, Zeilennummern
    (m2,) = berechne_mac_matrizen([e_a, e_a], t, zeilen=[3, 1])
    assert m2.matrix.shape == (2, 2) and m2.zeilen == (3, 1)
    with pytest.raises(ValueError, match="Zeilennummern"):
        berechne_mac_matrizen([e_a, e_a], t, zeilen=[1, 1])
    with pytest.raises(ValueError, match="Messungspaar"):
        berechne_mac_matrizen([e_a, e_a], t, paare=[(0, 0)])
    # N5: verschobene Achse, MAC trotzdem
    b = _modell(df_off=0.37, skala=(2 - 3j, 1, -1))
    e_b = KennwertEingang(name="B", auswertung=b)
    tb = erstelle_kennwerttabelle([e_a, e_b], PAAR)
    (mb,) = berechne_mac_matrizen([e_a, e_b], tb)
    assert np.all(np.diag(mb.matrix) > 0.99)
    assert mb.matrix[0, 1] < 0.05
    assert any("eigenen Spitzenlinie" in h for h in mb.hinweise)
    v = vergleiche_messungen(a, b, PAAR)
    assert HINWEIS_ACHSEN in v.hinweise and np.all(v.mac > 0.99)  # N5 im Vergleich


def test_mac_drei_messungen_pflichtpaare_und_labels() -> None:
    a = _modell()
    c = _modell(labels=np.roll(LAB, 7).astype(np.int64))
    ea, ec = KennwertEingang(name="A", auswertung=a), KennwertEingang(name="C", auswertung=c)
    t = erstelle_kennwerttabelle([ea, ea, ec], PAAR)
    paare = berechne_mac_matrizen([ea, ea, ec], t)
    assert [(p.index_x, p.index_y) for p in paare] == [(0, 1), (0, 2)]
    # C: dieselben Formen, Labels um 7 verschoben (Zuordnung über Label, nicht Index)
    assert paare[1].n_gemeinsam == 135
    assert paare[1].matrix[0, 0] < 0.9  # Index statt Label ergäbe 1
    opt = berechne_mac_matrizen([ea, ea, ec], t, paare=[(1, 2)])
    assert [(p.index_x, p.index_y) for p in opt] == [(1, 2)]


def test_mac_nicht_berechenbar_fail_closed() -> None:
    a = _modell()
    e_a = KennwertEingang(name="A", auswertung=a)
    t = erstelle_kennwerttabelle([e_a, e_a], PAAR)
    konj = _modell()
    konj = dataclasses.replace(konj, annahmen=Annahmen(konjugieren=True))
    (m,) = berechne_mac_matrizen([e_a, KennwertEingang(name="K", auswertung=konj)], t)
    assert np.isnan(m.matrix).all() and HINWEIS_PHASENKONVENTION in m.hinweise
    v = vergleiche_messungen(a, konj, PAAR)
    assert np.all(np.isnan(v.mac)) and HINWEIS_PHASENKONVENTION in v.hinweise
    # Vorzeichen des Referenzkanals: globaler Faktor, folgenlos
    ref = dataclasses.replace(a, annahmen=Annahmen(vorzeichen_kanal={"Ref1": -1}))
    assert np.all(vergleiche_messungen(a, ref, PAAR).mac > 0.99)
    # Vorzeichen eines Antwortkanals: Vib X/Y/Z sind fest +1, wirksam ist es nur bei z. B. Ref2
    minus = Annahmen(vorzeichen_kanal={"Ref2": -1})
    assert not phasenkonvention_gleich(Annahmen(), minus, ("Ref2",))
    assert phasenkonvention_gleich(Annahmen(), minus, ("Vib Z", "Ref1"))
    assert phasenkonvention_gleich(minus, minus, ("Ref2",))
    with pytest.raises(ValueError):
        Annahmen(vorzeichen_kanal={"Vib Z": -1})
    ohne_phase = _modell(phase_gueltig=False)
    (mp,) = berechne_mac_matrizen([e_a, KennwertEingang(name="P", auswertung=ohne_phase)], t)
    assert np.isnan(mp.matrix).all() and mp.hinweise
    fehlt = KennwertEingang(name="Q", auswertung=a)
    (mq,) = berechne_mac_matrizen([e_a, fehlt], dataclasses.replace(t, paar=("Vib Q", "Ref1")))
    assert np.isnan(mq.matrix).all() and any("Kanalpaar fehlt" in h for h in mq.hinweise)


def test_mac_punkte_hinweise() -> None:
    a = _modell()
    verschoben = _modell(labels=(LAB + 130).astype(np.int64))  # nur 5 gemeinsame Labels (131..135)
    e_a = KennwertEingang(name="A", auswertung=a)
    e_v = KennwertEingang(name="V", auswertung=verschoben)
    t = erstelle_kennwerttabelle([e_a, e_v], PAAR)
    (m,) = berechne_mac_matrizen([e_a, e_v], t)
    assert m.n_gemeinsam == 5 and WENIGE_PUNKTE in m.kennzeichen
    assert len(m.ohne_partner_x) == 130 and len(m.ohne_partner_y) == 130
    assert any("auseinander" in h for h in m.hinweise)  # N8: Ortsabstand nur Hinweis
    keine = _modell(labels=(LAB + 1000).astype(np.int64))
    ek = KennwertEingang(name="K", auswertung=keine)
    (mk,) = berechne_mac_matrizen([e_a, ek], erstelle_kennwerttabelle([e_a, ek], PAAR))
    assert mk.n_gemeinsam == 0 and np.isnan(mk.matrix).all() and mk.hinweise
    dop = dataclasses.replace(a.daten.punkte, label=np.ones(135, dtype=np.int64))
    ed = KennwertEingang(name="D", auswertung=werte_aus(dataclasses.replace(a.daten, punkte=dop)))
    with pytest.raises(ValueError, match="doppelte Labels"):
        berechne_mac_matrizen([e_a, ed], t)


def test_mac_df_tol_einstellbar_und_asymmetrie() -> None:
    a = _modell()
    b = _modell(df_off=2.5)
    ea, eb = KennwertEingang(name="A", auswertung=a), KennwertEingang(name="B", auswertung=b)
    eng = erstelle_kennwerttabelle([ea, eb], PAAR, df_tol_hz=1e-6)
    assert len(eng.zeilen) > 3  # Rasterlage verschiebt f_sp um mehr als 1e-6 Hz: Zeilen zerfallen
    sw = SchwellenStufe2(df_tol_faktor=4.0)
    weit = erstelle_kennwerttabelle([ea, eb], PAAR, schwellen2=sw)
    assert len(weit.zeilen) == 3 and weit.df_tol_hz == pytest.approx(4.0 * DF_HZ)


def test_mac_3d_drehung_ueber_passpunkte() -> None:
    """B ist um 10° um z gedreht (Koordinaten und Komponenten); ohne Passpunkte fällt der MAC."""
    a1 = _modell().daten
    ref = a1.cp[PAAR]
    ap_ref = a1.ap["Ref1"]
    anteil = {"Vib X": 0.3, "Vib Y": 0.2, "Vib Z": 1.0}
    cp_a = {(k, "Ref1"): w * ref for k, w in anteil.items()}
    r = _rotz(10.0)
    cp_b = {
        (k, "Ref1"): sum(r[i, j] * cp_a[(kj, "Ref1")] for j, kj in enumerate(anteil))
        for i, k in enumerate(anteil)
    }

    def daten(cp: dict[tuple[str, str], npt.NDArray[np.complex128]], xyz: npt.NDArray[np.float64]):  # type: ignore[no-untyped-def]
        ap = {k: np.abs(c) ** 2 / ap_ref for (k, _), c in cp.items()}
        ap["Ref1"] = ap_ref
        return dataclasses.replace(
            a1,
            cp=cp,
            ap=ap,
            punkte=dataclasses.replace(a1.punkte, koordinaten_m=xyz),
        )

    xa = np.column_stack([X, Y, np.zeros(135)])
    xb = xa @ r.T + np.array([0.05, -0.02, 0.01])
    ea = KennwertEingang(name="A", auswertung=werte_aus(daten(cp_a, xa)))
    eb = KennwertEingang(name="B", auswertung=werte_aus(daten(cp_b, xb)))
    t = erstelle_kennwerttabelle([ea, eb], PAAR)
    ecken = [(1, 1), (9, 9), (15, 15), (127, 127)]
    (mit,) = berechne_mac_matrizen([ea, eb], t, passpunkte={(0, 1): ecken})
    (ohne,) = berechne_mac_matrizen([ea, eb], t)
    assert mit.mac_3d and mit.n_freiheitsgrade == 405
    np.testing.assert_allclose(np.diag(mit.matrix), 1.0, rtol=0, atol=1e-9)
    assert np.all(np.diag(ohne.matrix) < 0.9999)


def test_rf_m6b_direkt_labels_und_zaehlwerte() -> None:
    """RF-M6b auf kreuz_mac-Ebene: gemeinsam {10, 20, 30}, Zählwerte exakt."""
    k = kreuz_mac(
        [spalte([1, 2, 3, 4])], [spalte([1, 2, 3, -7])], [10, 20, 30, 40], [10, 20, 30, 50]
    )
    assert k.n_gemeinsam == 3 and k.n_freiheitsgrade == 3 and k.n_ausgeschlossen == 0
    assert math.isclose(k.matrix[0, 0], 1.0, rel_tol=0, abs_tol=1e-12)


def test_n3_gilt_fuer_punkte_auch_bei_3d() -> None:
    """Nutzerentscheidung N3: NaN unter 2 Punkten, Warnung unter 10 Punkten, auch bei 3D."""

    def form(p: int) -> npt.NDArray[np.complex128]:
        return np.ones((p, 3), dtype=complex)

    k1 = kreuz_mac([form(1)], [form(1)], [1], [1])  # N = 3 Freiheitsgrade, aber 1 Punkt
    assert np.isnan(k1.matrix).all() and ZU_WENIGE_PUNKTE in k1.kennzeichen
    k3 = kreuz_mac([form(3)], [form(3)], [1, 2, 3], [1, 2, 3])  # N = 9 < 10, aber 3 Punkte
    assert WENIGE_PUNKTE in k3.kennzeichen and k3.matrix[0, 0] == pytest.approx(1.0)
    k10 = kreuz_mac([form(10)], [form(10)], list(range(10)), list(range(10)))
    assert WENIGE_PUNKTE not in k10.kennzeichen
    k9 = kreuz_mac([form(9)], [form(9)], list(range(9)), list(range(9)))
    assert WENIGE_PUNKTE in k9.kennzeichen
    # formen_abhaengig bleibt auf Freiheitsgraden: 1 Punkt 3D = N 3, drei Formen
    k = kreuz_mac([form(2)] * 3, [form(2)], [1, 2], [1, 2])
    assert FORMEN_ABHAENGIG not in k.kennzeichen  # N = 6 >= 3
    k = kreuz_mac([form(2)] * 7, [form(2)], [1, 2], [1, 2])
    assert FORMEN_ABHAENGIG in k.kennzeichen  # N = 6 < 7


def test_nullvektor_hinweis_statt_stillem_nan() -> None:
    lab = [1, 2, 3, 4]
    k = kreuz_mac(
        [np.zeros((4, 1), dtype=complex), np.ones((4, 1), dtype=complex)],
        [np.ones((4, 1), dtype=complex)],
        lab,
        lab,
    )
    assert np.isnan(k.matrix[0, 0]) and k.matrix[1, 0] == pytest.approx(1.0)
    assert HINWEIS_NULLVEKTOR.format(seite="A", nr=1) in k.hinweise
