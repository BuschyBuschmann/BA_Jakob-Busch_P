"""Referenzfälle RF-K, RF-A, RF-M, RF-P aus FG-09 Abschnitt 5 (R-079).

Toleranzen: „exakt“ in FG-09 = atol 1e-12 (Rundung float64, wenige Summanden), sonst halbe
Einheit der letzten angegebenen Stelle (KONVENTIONEN); Zufallsfälle 5 Standardfehler.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import aw_referenz as ref
import numpy as np
import numpy.typing as npt
import pytest

from ldv_automation.auswertung import Annahmen, Auswertung, Messdaten, Schwellen, werte_aus
from ldv_automation.auswertung import qualitaet as q
from ldv_automation.auswertung.laden import lade_svd
from ldv_automation.auswertung.plausibilitaet import Antriebsart
from ldv_automation.auswertung.spitzen import Spitze
from ldv_automation.gui.anzeige_auswerten import P08_ANTRIEBSPUNKT

EXAKT = 1e-12
DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
VIB = ("Vib X", "Vib Y", "Vib Z")
PAAR = ("Vib Z", "Ref1")
PAAR_AP = ("Ref2", "Ref1")
Komplex = npt.NDArray[np.complex128]


def exakt(ist: npt.ArrayLike, soll: npt.ArrayLike, atol: float = EXAKT) -> None:
    np.testing.assert_allclose(np.asarray(ist), np.asarray(soll), rtol=0.0, atol=atol)


def auswertung(
    h: dict[str, Komplex],
    g2: npt.ArrayLike = 1.0,
    *,
    n_d: int | tuple[int | None, ...] | None = 7,
    gueltig: list[bool] | None = None,
    phase_gueltig: bool = True,
    df_hz: float = 1.0,
    antriebspunkt: tuple[str, str, Antriebsart] | None = None,
) -> Auswertung:
    """Auswertung aus H je Kanal ``(P, K)`` mit AP_b = 1 und der Kohärenz ``g2``."""
    form = next(iter(h.values())).shape
    g = np.broadcast_to(np.asarray(g2, dtype=np.float64), form)
    ap = {k: np.abs(v) ** 2 / g for k, v in h.items()} | {"Ref1": np.ones(form)}
    daten = ref.messdaten(
        frequenz_hz=df_hz * np.arange(1, form[1] + 1, dtype=np.float64),
        ap=ap,
        cp={(k, "Ref1"): v.astype(np.complex128) for k, v in h.items()},
        delta_f_hz=df_hz,
        phase_gueltig=phase_gueltig,
    )
    annahmen = Annahmen(n_d=n_d, gueltig=gueltig)
    return werte_aus(daten, annahmen=annahmen, antriebspunkt=antriebspunkt)


def spitze(k: int, df_hz: float = 1.0, hoehe: float = 1.0) -> Spitze:
    f = (k + 1) * df_hz
    n = math.nan
    return Spitze(
        k=k, f_k_hz=f, f_sp_hz=f, hoehe=hoehe, breite_3db_hz=n, q=n, zeta=n, f_l_hz=n, f_r_hz=n,
        delta=0.0, kennzeichen=(),
    )  # fmt: skip


def aus_formen(*formen: npt.ArrayLike, **kw: object) -> tuple[Auswertung, list[Spitze]]:
    """1D-Messung (Vib Z), deren Linie i die Form i trägt."""
    h = np.stack([np.asarray(f, dtype=np.complex128) for f in formen], axis=1)
    return auswertung({"Vib Z": h}, **kw), [spitze(i) for i in range(h.shape[1])]  # type: ignore[arg-type]


# --- Kohärenz ---------------------------------------------------------------------------------


def _rf_k1() -> tuple[npt.NDArray[np.float64], Komplex]:
    ap = np.array([1.0, 1.0, 8.0])
    g2 = np.array([0.2, 0.5, 0.99])
    return ap, np.sqrt(g2 * ap * 2.0) * np.exp(1j * np.array([0.3, 2.0, -1.0]))


def _daten_3d(ap: npt.NDArray[np.float64], cp: Komplex, ap_b: npt.ArrayLike) -> Messdaten:
    """Messdaten aus AP und CP ``(P, 3, K)``."""
    form = (ap.shape[0], ap.shape[2])
    return ref.messdaten(
        frequenz_hz=np.arange(1, form[1] + 1, dtype=np.float64),
        ap={c: ap[:, i] for i, c in enumerate(VIB)}
        | {"Ref1": np.broadcast_to(np.asarray(ap_b, dtype=np.float64), form).copy()},
        cp={(c, "Ref1"): cp[:, i] for i, c in enumerate(VIB)},
        delta_f_hz=1.0,
    )


def test_rf_k1_kohaerenter_leistungsanteil() -> None:
    ap, cp = _rf_k1()
    exakt(q.kohaerenz_3d(cp, ap, 2.0, achse=0), 0.862)
    daten = _daten_3d(
        np.broadcast_to(ap[None, :, None], (2, 3, 3)).copy(),
        np.broadcast_to(cp[None, :, None], (2, 3, 3)).copy(),
        2.0,
    )
    aw = werte_aus(daten)
    karte = q.kohaerenzkarte(aw, PAAR, 2.0)
    assert karte.ist_3d and karte.verfuegbar and karte.linie == 1
    exakt(karte.kohaerenz, 0.862)
    exakt(karte.zufallsniveau, 1 / 7)
    assert karte.zusammenfassung.n_unter == 2
    # 1D bleibt eine eigene Größe
    eins = q.kohaerenzkarte(aw, PAAR, 2.0, nur_1d=True)
    assert not eins.ist_3d
    exakt(eins.kohaerenz, 0.99)
    assert eins.zusammenfassung.n_unter == 0


@pytest.mark.parametrize("nur_1d", [True, False])
def test_rf_k2_eine_mittelung_ist_nan_mit_hinweis(nur_1d: bool) -> None:
    rng = np.random.default_rng(1)
    v = rng.standard_normal((2, 3, 3)) + 1j * rng.standard_normal((2, 3, 3))
    b = rng.standard_normal((2, 1, 3)) + 1j * rng.standard_normal((2, 1, 3))
    ap_b = np.abs(b[:, 0]) ** 2
    exakt(q.kohaerenz_3d(v * b.conj(), np.abs(v) ** 2, ap_b), 1.0)  # roh stets 1
    daten = _daten_3d(np.abs(v) ** 2, v * b.conj(), ap_b)
    karte = q.kohaerenzkarte(werte_aus(daten, annahmen=Annahmen(n_d=1)), PAAR, 1.0, nur_1d=nur_1d)
    assert np.all(np.isnan(karte.kohaerenz))
    assert karte.zusammenfassung.n_nicht_bestimmbar == 2
    assert karte.zusammenfassung.label_minimum is None
    assert any("eine Mittelung: γ² ohne Aussage" in h for h in karte.hinweise)


def test_rf_k2b_gemeinsame_drehung_aendert_nichts() -> None:
    rng = np.random.default_rng(20261229)
    dreh, _ = np.linalg.qr(rng.standard_normal((3, 3)).astype(np.float64))
    b = rng.standard_normal(7) + 1j * rng.standard_normal(7)
    v = np.outer(b, [0.1, 0.2j, 1.0]) + 0.3 * (
        rng.standard_normal((7, 3)) + 1j * rng.standard_normal((7, 3))
    )

    def g(x: npt.NDArray[np.complex128]) -> npt.NDArray[np.float64]:
        cp = np.mean(x * b.conj()[:, None], axis=0)
        return q.kohaerenz_3d(cp, np.mean(np.abs(x) ** 2, axis=0), np.mean(np.abs(b) ** 2), achse=0)

    assert 0.1 < float(g(v.astype(np.complex128))) < 0.999
    exakt(g((v @ dreh.T).astype(np.complex128)), g(v.astype(np.complex128)))


def test_rf_k3_bandkennwerte_ueber_endliche_linien() -> None:
    # Linie 5: AP_b = AP_a = 0 → γ² NaN; Punkt 2 wie Punkt 1, aber ungültig
    g2 = np.array([1.0, 0.95, 0.9, 0.5, 1.0])
    ap = np.where(np.arange(5) == 4, 0.0, 1.0) * np.ones((2, 1))
    daten = ref.messdaten(
        frequenz_hz=np.arange(1.0, 6.0),
        ap={"Vib Z": ap.copy(), "Ref1": ap.copy()},
        cp={PAAR: (np.sqrt(g2) * ap).astype(np.complex128)},
        delta_f_hz=1.0,
    )
    aw = werte_aus(daten, annahmen=Annahmen(gueltig=[True, False]))
    # 0,9 aus √0,9² liegt um eine Rundung daneben; die Grenze ist inklusiv
    aw = replace(aw, schwellen=Schwellen(kohaerenz_min=0.9 - 1e-15))
    karte = q.kohaerenzkarte(aw, PAAR, 5.0, band_hz=(1.0, 5.0))
    assert karte.band is not None
    exakt(karte.band.median, 0.925)
    exakt(karte.band.anteil, 0.75)
    assert karte.band.n_linien == 5
    assert karte.band.zusammenfassung.n_ungueltig == 1
    assert np.all(np.isnan(karte.kohaerenz))  # Nenner 0
    leer = q.kohaerenzkarte(aw, PAAR, 5.0, band_hz=(2.2, 2.4)).band
    assert leer is not None and leer.n_linien == 0
    assert np.all(np.isnan(leer.median)) and "leeres Band" in leer.hinweise


@pytest.mark.parametrize("n_d", [2, 7, 25])
def test_rf_k4_zufallsniveau(n_d: int) -> None:
    rng = np.random.default_rng(n_d)
    laeufe = 20000
    b = rng.standard_normal((laeufe, n_d)) + 1j * rng.standard_normal((laeufe, n_d))
    v = (rng.standard_normal((laeufe, n_d, 3)) + 1j * rng.standard_normal((laeufe, n_d, 3))) * [
        1.0,
        0.3,
        2.0,
    ]
    cp = np.mean(v * b.conj()[..., None], axis=1)
    ap = np.mean(np.abs(v) ** 2, axis=1)
    ap_b = np.mean(np.abs(b) ** 2, axis=1)
    for g in (q.kohaerenz_3d(cp, ap, ap_b), q.kohaerenz_3d(cp[:, :1], ap[:, :1], ap_b)):
        assert abs(g.mean() - 1 / n_d) < 5 * g.std(ddof=1) / math.sqrt(laeufe)


def test_kohaerenz_3d_randfaelle() -> None:
    cp = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [np.nan, 0.0, 0.0]])
    ap = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [1.0, 1.0, 1.0]])
    g = q.kohaerenz_3d(cp, ap, np.array([1.0, 1.0, 0.0, 1.0]))
    # einzelne AP_c = 0 stören nicht; alle AP_c = 0, AP_b = 0 und NaN ergeben NaN
    np.testing.assert_array_equal(np.isnan(g), [False, True, True, True])
    exakt(g[0], 1.0)
    with pytest.raises(ValueError, match="passen nicht"):
        q.kohaerenz_3d(cp, ap, np.ones((2, 4)))


@pytest.mark.parametrize(
    ("faktor", "soll", "hinweis"), [(1 + 5e-6, 1.0, False), (1.01, 1.01, True)]
)
def test_kohaerenz_ueber_1_wie_p05(faktor: float, soll: float, hinweis: bool) -> None:
    eins = np.ones((2, 3, 2))
    daten = _daten_3d(eins, (eins * math.sqrt(faktor)).astype(np.complex128), 1.0)
    karte = q.kohaerenzkarte(werte_aus(daten), PAAR, 1.0)
    exakt(karte.kohaerenz, soll)
    assert any("P-05" in h for h in karte.hinweise) is hinweis


def test_karte_ungueltige_punkte_zaehlen_nicht_bleiben_aber() -> None:
    g2 = np.array([[0.1], [0.95], [0.8], [0.99]]) * np.ones((1, 3))
    aw = auswertung(
        {"Vib Z": np.ones((4, 3), dtype=np.complex128)},
        g2,
        gueltig=[False, True, True, True],
        n_d=(7, 7, None, 25),
    )
    karte = q.kohaerenzkarte(aw, PAAR, 2.0)
    exakt(karte.kohaerenz, g2[:, 1])
    z = karte.zusammenfassung
    assert (z.label_minimum, z.n_unter, z.n_gueltig, z.n_ungueltig) == (102, 1, 3, 1)
    exakt([z.minimum, z.median], [0.8, 0.95])
    exakt(karte.zufallsniveau[[0, 1, 3]], [1 / 7, 1 / 7, 1 / 25])
    assert math.isnan(karte.zufallsniveau[2])
    assert any("Mittelungszahl unbekannt" in h and "(1 Punkte)" in h for h in karte.hinweise)


def test_karte_frequenz_ausserhalb_ist_fehler() -> None:
    aw = auswertung({"Vib Z": np.ones((2, 3), dtype=np.complex128)})
    with pytest.raises(ValueError, match="außerhalb"):
        q.kohaerenzkarte(aw, PAAR, 9.0)


# --- Antriebspunkt ----------------------------------------------------------------------------

F_HZ = 0.625 * np.arange(1, 1601)


def akzeleranz(residuen: tuple[float, float]) -> Komplex:
    """RF-A1: A = -ω² Σ R/(ω_r² - ω² + 2iζω_rω), f_r = 300, 600 Hz, ζ = 0,004, in 1/kg."""
    w = 2 * np.pi * F_HZ
    summe = np.zeros(w.size, dtype=np.complex128)
    for r, f in zip(residuen, (300.0, 600.0), strict=True):
        wr = 2 * np.pi * f
        summe += -(w**2) * r / (wr**2 - w**2 + 2j * 0.004 * wr * w)
    return summe


def masse(
    a: Komplex, faktoren: npt.ArrayLike, g2: npt.ArrayLike = 1.0, **kw: object
) -> q.AntriebspunktMasse:
    h = np.asarray(faktoren, dtype=np.complex128)[:, None] * a
    return q.antriebspunkt_masse(auswertung({"Ref2": h}, g2, df_hz=0.625, **kw))  # type: ignore[arg-type]


@pytest.mark.parametrize("p08", [None, q.ANTRIEBSPUNKT])
def test_rf_a1_antriebspunkt(p08: tuple[str, str, Antriebsart] | None) -> None:
    a = akzeleranz((0.2, 0.2))
    m = masse(a, [1, 1], antriebspunkt=p08)
    assert (m.r, m.u, m.n_werte) == (1.0, 1.0, 3200)
    minus = masse(a, [-1, -1], antriebspunkt=p08)
    assert (minus.r, minus.u) == (0.0, 1.0)


def test_rf_a2_kein_antriebspunkt() -> None:
    m = masse(akzeleranz((0.2, -0.2)), [1, 1])
    exakt([m.r, m.u], [718 / 1600, 0.55125])


@pytest.mark.parametrize("s", [1, -1])
def test_rf_a3_streuung(s: int) -> None:
    m = masse(akzeleranz((0.2, 0.2)), [s, s, 1.3 * s])
    exakt(m.d, [1 / 11, 1 / 11, 2 / 11])
    exakt(m.d_zufall, 0.0)
    assert m.label_maximum == 102 and m.n_punkte == 3 and m.n_linien == 1600
    exakt([m.d_median, m.d_maximum], [1 / 11, 2 / 11])


def test_rf_a3b_phasenstreuung() -> None:
    m = masse(akzeleranz((0.2, 0.2)), [1, np.exp(0.1j)])
    exakt(m.d, math.tan(0.05))


def test_rf_a4_zufallserwartung() -> None:
    m = masse(np.ones(1600, dtype=np.complex128), np.ones(135), 0.99)
    exakt(m.d_zufall, 0.037846, 5e-7)
    exakt([m.d_zufall_median, m.d_zufall_maximum], 0.037846, 5e-7)
    exakt(m.d, 0.0)


def test_rf_a4_monte_carlo_der_streuung() -> None:
    """d aus verrauschten Blöcken trifft den Erwartungswert (unabhängiges Orakel)."""
    rng = np.random.default_rng(4)
    p, n, k, g2 = 40, 7, 400, 0.99
    x = np.exp(2j * np.pi * rng.random((p, n, k)))
    rausch = np.sqrt((1 - g2) / g2 / 2) * (
        rng.standard_normal((p, n, k)) + 1j * rng.standard_normal((p, n, k))
    )
    h = np.mean((x + rausch) * x.conj(), axis=1)
    d, d_zuf, _, _ = q._streuung(
        h, np.full((p, k), g2), np.full(p, n), np.ones(k, dtype=np.bool_), 0.9
    )
    assert abs(d.mean() - d_zuf.mean()) < 5 * d.std(ddof=1) / math.sqrt(p)


def test_rf_a5_ein_punkt_und_keine_linie() -> None:
    a = akzeleranz((0.2, 0.2))
    eins = masse(a, [1])
    assert math.isnan(eins.d_median) and np.all(np.isnan(eins.d)) and eins.label_maximum is None
    assert eins.r == 1.0  # r und u bleiben
    assert q.HINWEIS_WENIG in eins.hinweise
    leer = masse(a, [1, 1], 0.5)
    assert np.all(np.isnan(leer.d)) and leer.n_linien == 0
    assert math.isnan(leer.r) and math.isnan(leer.u) and leer.n_werte == 0
    assert q.HINWEIS_KEINE_LINIE in leer.hinweise


def test_antriebspunkt_eine_mittelung_nicht_pruefbar() -> None:
    m = masse(akzeleranz((0.2, 0.2)), [1, 1.1], n_d=1)
    einer = masse(akzeleranz((0.2, 0.2)), [1, 1.1], n_d=(7, 1))  # nur ein auswertbarer Punkt
    assert np.all(np.isnan(einer.d)) and q.HINWEIS_WENIG in einer.hinweise
    assert math.isnan(m.r) and math.isnan(m.u) and np.all(np.isnan(m.d))
    assert q.HINWEIS_NICHT_PRUEFBAR_ND1 in m.hinweise


def test_antriebspunkt_nd_unbekannt_und_gemischt() -> None:
    a = akzeleranz((0.2, 0.2))
    unbekannt = masse(a, [1, 1, 1.3], 0.99, n_d=None)
    exakt(unbekannt.d, [1 / 11, 1 / 11, 2 / 11])
    assert np.all(np.isnan(unbekannt.d_zufall)) and unbekannt.r == 1.0
    # ein Punkt mit n_d = 1 (γ² ohne Aussage) scheidet aus, die übrigen bleiben auswertbar
    gemischt = masse(a, [1, 1, 1.3, 9.0], 0.99, n_d=(7, 7, 7, 1))
    exakt(gemischt.d[:3], [1 / 11, 1 / 11, 2 / 11])
    assert math.isnan(gemischt.d[3]) and gemischt.n_punkte == 3


def test_antriebspunkt_ungueltig_band_nullsignal() -> None:
    a = akzeleranz((0.2, 0.2))
    m = masse(a, [1, 1, 1.3, 9.0], gueltig=[True, True, True, False])
    exakt(m.d[:3], [1 / 11, 1 / 11, 2 / 11])
    assert math.isnan(m.d[3])
    # Störung nur an Linien über 500 Hz: im Band 100 bis 200 Hz ist die Streuung null
    h = np.stack([a, np.where(F_HZ > 500, 2 * a, a)])
    aw = auswertung({"Ref2": h}, df_hz=0.625)
    band = q.antriebspunkt_masse(aw, band_hz=(100.0, 200.0))
    exakt(band.d, 0.0)
    assert band.n_linien == 161 and band.band_hz == (100.0, 200.0)
    assert q.antriebspunkt_masse(aw).d_maximum > 0.1
    null = masse(np.ones(1600, dtype=np.complex128), [1, -1])  # Punktmittel 0
    assert np.all(np.isnan(null.d))


def test_antriebspunkt_polaritaet_m8() -> None:
    aw = auswertung({"Ref2": np.ones((2, 5), dtype=np.complex128)})
    offen = q.antriebspunkt_masse(aw)
    assert offen.polaritaet_offen and any("M8" in h for h in offen.hinweise)
    aw = replace(aw, annahmen=replace(aw.annahmen, status={"M8": "bestätigt (Test)"}))
    assert not q.antriebspunkt_masse(aw).polaritaet_offen
    mobil = q.antriebspunkt_masse(aw, antriebspunkt=("Ref2", "Ref1", "mobilitaet"))
    assert mobil.r == 1.0 and mobil.n_werte == 10


def test_antriebspunkt_wie_oberflaeche() -> None:
    assert q.ANTRIEBSPUNKT == P08_ANTRIEBSPUNKT


def test_p08_wert_wird_uebernommen_nicht_neu_gerechnet() -> None:
    a = np.stack([akzeleranz((0.2, 0.2))] * 2)
    aw = auswertung({"Ref2": a}, df_hz=0.625, antriebspunkt=q.ANTRIEBSPUNKT)
    pruefungen = tuple(replace(e, wert=0.125) if e.id == "P-08" else e for e in aw.pruefungen)
    assert q.antriebspunkt_masse(replace(aw, pruefungen=pruefungen)).r == 0.125


# --- AutoMAC ----------------------------------------------------------------------------------


def test_rf_m1_punktauswahl() -> None:
    x = np.array([0.25, 0.5, 0.75])
    f1, f2 = np.sin(np.pi * x), np.sin(2 * np.pi * x)
    aw, sp = aus_formen(f1, f2)
    m = q.auto_mac_spitzen(aw, PAAR, sp)
    exakt(m.matrix, np.eye(2))
    aw2, _ = aus_formen(f1, f2, gueltig=[True, True, False])
    m2 = q.auto_mac_spitzen(aw2, PAAR, sp)
    exakt(m2.maximum, 1 / 3)
    assert m2.maximum_hz == (1.0, 2.0) and m2.n_punkte == 2
    exakt(m2.zufallsniveau, 0.5)
    assert m2.kennzeichen == ("wenige_punkte",)


def test_rf_m2_beimischung_und_summe_mit_c() -> None:
    aw, sp = aus_formen([1, 0.2j], [-0.2j, 1])
    m = q.auto_mac_spitzen(aw, PAAR, sp)
    exakt(m.maximum, 0.147929, 5e-7)
    c = q.form_kennwerte(aw, PAAR, sp)[0].kollinearitaet.c
    exakt(m.maximum + c, 1.0)  # FG-09 3.5: M12 + C = 1


def balken(f_hz: float, f2_hz: float) -> Komplex:
    """RF-M3: gelenkiger Balken, 9 Punkte, Anregung bei 0,3, Moden 1 und 2, f1 = 100 Hz."""
    x = np.arange(1, 10) / 10
    w = 2 * np.pi * f_hz
    form = np.zeros(9, dtype=np.complex128)
    for r, f in ((1, 100.0), (2, f2_hz)):
        wr = 2 * np.pi * f
        form += (
            np.sin(r * np.pi * 0.3)
            * np.sin(r * np.pi * x)
            * (1j * w / (wr**2 - w**2 + 2j * 0.01 * wr * w))
        )
    return form


@pytest.mark.parametrize(("f2", "soll"), [(105.0, 0.150519), (120.0, 0.011800), (400.0, 0.000389)])
def test_rf_m3_balken_automac(f2: float, soll: float) -> None:
    aw, sp = aus_formen(balken(100.0, f2), balken(f2, f2))
    m = q.auto_mac_spitzen(aw, PAAR, sp)
    exakt(m.maximum, soll, 5e-7)
    assert m.n_freiheitsgrade == 9 and m.kennzeichen == ("wenige_punkte",)


def test_rf_m4_randfaelle() -> None:
    aw, sp = aus_formen([1, 2, 3], [0, 0, 0], [1, 1, 1])
    eine = q.auto_mac_spitzen(aw, PAAR, sp[:1])
    exakt(eine.matrix, [[1.0]])
    assert math.isnan(eine.maximum) and eine.maximum_hz is None
    # Nullvektor: Zeile und Spalte NaN, das übrige Element bleibt
    null = q.auto_mac_spitzen(aw, PAAR, sp)
    assert np.all(np.isnan(null.matrix[1])) and np.all(np.isnan(null.matrix[:, 1]))
    assert null.maximum_hz == (1.0, 3.0) and any("Nullvektor" in h for h in null.hinweise)
    aw1, _ = aus_formen([1], [2])
    ein_punkt = q.auto_mac_spitzen(aw1, PAAR, sp[:2])
    assert np.all(np.isnan(ein_punkt.matrix)) and ein_punkt.kennzeichen == ("zu_wenige_punkte",)
    leer = q.auto_mac_spitzen(aw, PAAR, [])
    assert q.auto_mac_spitzen(aw, PAAR).spitzen == ()  # ohne Angabe: Spitzen des Paars (keine)
    assert leer.matrix.shape == (0, 0) and leer.hinweise == ("keine Spitze",)
    assert leer.n_punkte == 0 and math.isnan(leer.zufallsniveau) and leer.kennzeichen == ()


def test_ein_punkt_auch_bei_3d_nan() -> None:
    h = {c: np.array([[1.0 + 0j, 2.0]]) * (i + 1) for i, c in enumerate(VIB)}
    aw = auswertung(h)
    m = q.auto_mac_spitzen(aw, PAAR, [spitze(0), spitze(1)])
    assert m.ist_3d and m.n_freiheitsgrade == 3 and np.all(np.isnan(m.matrix))
    assert math.isnan(q.form_kennwerte(aw, PAAR, [spitze(0)])[0].kollinearitaet.c)


def test_nicht_endlicher_punkt_scheidet_fuer_alle_formen_aus() -> None:
    rng = np.random.default_rng(3)
    h = rng.standard_normal((12, 3, 2)) + 1j * rng.standard_normal((12, 3, 2))
    aw = auswertung({c: h[:, i] for i, c in enumerate(VIB)})
    # CPH eines Punkts an nur einer Linie und Komponente nicht endlich (AP_b = 0)
    cph = {(c, "Ref1"): h[:, i].copy() for i, c in enumerate(VIB)}
    cph[("Vib X", "Ref1")][5, 0] = np.nan
    aw = replace(aw, daten=replace(aw.daten, cph=cph))
    sp = [spitze(0), spitze(1)]
    m = q.auto_mac_spitzen(aw, PAAR, sp)
    rest = np.delete(h, 5, axis=0)
    a, b = rest[:, :, 0].ravel(), rest[:, :, 1].ravel()
    soll = abs(np.vdot(a, b)) ** 2 / (np.vdot(a, a).real * np.vdot(b, b).real)
    exakt(m.maximum, soll)
    assert (m.n_punkte, m.n_freiheitsgrade, m.n_ausgeschlossen) == (11, 33, 1)
    assert m.kennzeichen == () and any("nicht endlich" in x for x in m.hinweise)
    z = q.form_kennwerte(aw, PAAR, sp)
    assert [x.kollinearitaet.n_ausgeschlossen for x in z] == [1, 0]  # je Form eigene Menge
    eins = q.auto_mac_spitzen(aw, PAAR, sp, nur_1d=True, quelle="h1")
    assert not eins.ist_3d and eins.n_freiheitsgrade == 12 and eins.quelle == "h1"


def test_spitze_ausserhalb_der_achse_ist_fehler() -> None:
    aw, _ = aus_formen([1, 2], [2, 1])
    with pytest.raises(ValueError, match="außerhalb der Frequenzachse"):
        q.auto_mac_spitzen(aw, PAAR, [spitze(7)])


# --- Phasenkollinearität ----------------------------------------------------------------------


def koll_eigenwerte(phi: npt.ArrayLike) -> tuple[float, float]:
    """Unabhängiges Orakel über die 2x2-Streumatrix (FG-09 3.4)."""
    z = np.ravel(np.asarray(phi, dtype=np.complex128))
    m = np.vstack([z.real, z.imag])
    lam = np.linalg.eigvalsh(m @ m.T)
    return (
        float(((lam[1] - lam[0]) / lam.sum()) ** 2),
        float(np.arcsin(np.sqrt(max(lam[0], 0.0) / lam.sum()))),
    )


def test_rf_p1_reelle_form() -> None:
    r = np.random.default_rng(0).standard_normal(9)
    k = q.phasenkollinearitaet(3 * np.exp(0.7j) * r)
    exakt(k.c, 1.0)
    exakt(k.delta_rad, 0.0, 1e-6)  # arccos bei 1 verstärkt Rundung


@pytest.mark.parametrize("phi", [[1, 1j], np.exp(2j * np.pi * np.arange(8) / 8)])
def test_rf_p2_keine_vorzugsrichtung(phi: npt.ArrayLike) -> None:
    k = q.phasenkollinearitaet(phi)
    exakt(k.c, 0.0)
    exakt(k.delta_rad, np.pi / 4, 1e-6)


def test_rf_p3_beimischung() -> None:
    k = q.phasenkollinearitaet([1, 0.2j])
    exakt(k.c, 0.852071, 5e-7)
    exakt(k.delta_rad, 0.197396, 5e-7)
    exakt(np.degrees(k.delta_rad), 11.3099, 5e-5)


def test_rf_p4_zwei_phasen() -> None:
    k = q.phasenkollinearitaet(np.r_[np.ones(5), np.full(5, np.exp(1j * np.pi / 3))])
    exakt(k.c, 0.25)
    exakt(np.degrees(k.delta_rad), 30.0)


@pytest.mark.parametrize(
    ("f2", "c", "delta"),
    [(105.0, (0.824343, 0.884191), (12.3894, 9.9478)), (400.0, (0.999990, 0.998684), None)],
)
def test_rf_p5_balken(f2: float, c: tuple[float, float], delta: tuple[float, float] | None) -> None:
    aw, sp = aus_formen(balken(100.0, f2), balken(f2, f2))
    zeilen = q.form_kennwerte(aw, PAAR, sp)
    exakt([z.kollinearitaet.c for z in zeilen], c, 5e-7)
    if delta is not None:
        exakt([np.degrees(z.kollinearitaet.delta_rad) for z in zeilen], delta, 5e-5)
    for z, f in zip(zeilen, (100.0, f2), strict=True):
        exakt((z.kollinearitaet.c, z.kollinearitaet.delta_rad), koll_eigenwerte(balken(f, f2)))


def test_rf_p6_ein_punkt_und_nullvektor() -> None:
    for phi in ([1 + 2j], [[1, 2j, 3]], np.zeros(4), np.zeros((0, 3))):
        k = q.phasenkollinearitaet(phi)
        assert math.isnan(k.c) and math.isnan(k.delta_rad)
    assert math.isnan(q.phasenkollinearitaet(np.zeros((0, 3))).zufallsniveau)
    with pytest.raises(ValueError, match="Form"):
        q.phasenkollinearitaet(np.zeros((2, 3, 4)))


@pytest.mark.parametrize("n", [9, 135, 405])
def test_rf_p7_zufallsniveau(n: int) -> None:
    rng = np.random.default_rng(n)
    laeufe = 4000
    z = rng.standard_normal((laeufe, n)) + 1j * rng.standard_normal((laeufe, n))
    ergebnis = [q.phasenkollinearitaet(x) for x in z]
    c = np.array([k.c for k in ergebnis])
    exakt(ergebnis[0].zufallsniveau, 2 / (n + 1))
    assert abs(c.mean() - 2 / (n + 1)) < 5 * c.std(ddof=1) / math.sqrt(laeufe)


def test_kollinearitaet_invarianzen_und_nan_punkt() -> None:
    rng = np.random.default_rng(5)
    v = rng.standard_normal((5, 3)) + 1j * rng.standard_normal((5, 3))
    dreh, _ = np.linalg.qr(rng.standard_normal((3, 3)))
    soll = q.phasenkollinearitaet(v).c
    assert 0.0 < soll < 1.0
    for w in (v * [1, -1, 1], v.conj(), v @ dreh.T, v * (2 - 3j)):
        exakt(q.phasenkollinearitaet(w).c, soll)
    mit_nan = np.vstack([v, [[np.nan, 1, 1]]])
    k = q.phasenkollinearitaet(mit_nan)
    exakt(k.c, soll)
    assert (k.n_punkte, k.n_freiheitsgrade, k.n_ausgeschlossen) == (5, 15, 1)


def test_tabelle_zaehlt_passend_zur_dimension() -> None:
    """3D-Form zählt γ²_3D, 1D-Form γ² des Paars; keine Kohärenzmaske in C."""
    p = 10
    formen = {
        "Vib X": 10 * np.ones((p, 1), dtype=np.complex128),
        "Vib Y": np.zeros((p, 1), dtype=np.complex128),
        "Vib Z": np.ones((p, 1), dtype=np.complex128),
    }
    daten = _daten_3d(
        np.stack([np.full((p, 1), 200.0), np.zeros((p, 1)), np.ones((p, 1))], axis=1),
        np.stack(list(formen.values()), axis=1),
        1.0,
    )
    daten = replace(daten, delta_f_hz=1.0)
    aw = werte_aus(replace(daten), annahmen=Annahmen(gueltig=[False] + [True] * 9))
    drei = q.form_kennwerte(aw, PAAR, [spitze(0)])[0]
    eins = q.form_kennwerte(aw, PAAR, [spitze(0)], nur_1d=True)[0]
    assert (drei.n_unter, eins.n_unter) == (9, 0)
    assert drei.kollinearitaet.n_punkte == 9 and drei.kennzeichen == ("wenige_punkte",)


# --- Einstieg ---------------------------------------------------------------------------------


def _drei_moden(*, phase: bool = True, n_d: int = 7) -> Auswertung:
    f = np.arange(1, 401, dtype=np.float64)
    h0 = ref.mobilitaet_moden(f, [100.0, 200.0, 300.0], zeta=0.01)
    form = np.linspace(0.2, 1.0, 12)[:, None]
    h = {c: (i + 1) * form * h0 for i, c in enumerate(VIB)}
    h["Ref2"] = 1j * 2 * np.pi * f * np.ones((12, 1)) * h0
    return auswertung(h, 0.99, phase_gueltig=phase, n_d=n_d)


def test_einstieg_vollstaendig_und_begrenzt() -> None:
    aw = _drei_moden()
    e = q.werte_qualitaet_aus(aw, PAAR, band_hz=(50.0, 350.0))
    assert e.n_spitzen_gesamt == 3 and len(e.formen) == 3 and e.hinweise == ()
    assert e.kohaerenz is not None and e.kohaerenz_3d is not None
    assert not e.kohaerenz.ist_3d and e.kohaerenz_3d.ist_3d
    hoechste = max(aw.paare[PAAR].spitzen.spitzen, key=lambda s: s.hoehe)
    assert e.kohaerenz.f_hz == hoechste.f_k_hz
    assert e.antriebspunkt.r == 1.0 and e.antriebspunkt.band_hz == (50.0, 350.0)
    assert e.annahmen == aw.annahmen_liste
    zwei = q.werte_qualitaet_aus(aw, PAAR, max_spitzen=2, f_wahl_hz=10.0)
    assert len(zwei.auto_mac.spitzen) == 2 and "2 von 3 Spitzen" in zwei.hinweise[0]
    assert list(zwei.auto_mac.frequenz_hz) == sorted(zwei.auto_mac.frequenz_hz)
    assert zwei.kohaerenz is not None and zwei.kohaerenz.f_hz == 10.0
    with pytest.raises(ValueError, match="anzahl"):
        q.waehle_spitzen([], 0)


@pytest.mark.parametrize("fall", ["ohne_phase", "ohne_kreuzspektrum", "paar_fehlt"])
def test_ohne_referenz_nicht_verfuegbar(fall: str) -> None:
    paar = PAAR
    if fall == "ohne_phase":
        aw = _drei_moden(phase=False)
    elif fall == "ohne_kreuzspektrum":
        d = _drei_moden().daten
        aw = werte_aus(replace(d, cp={}, phase_gueltig=False))
    else:
        aw, _ = aus_formen(np.ones(3), np.ones(3))
        paar = ("Vib X", "Ref1")
    e = q.werte_qualitaet_aus(aw, paar, f_wahl_hz=1.0, spitzen=[spitze(0), spitze(1)])
    assert e.kohaerenz is not None and not e.kohaerenz.verfuegbar and e.kohaerenz_3d is None
    assert np.all(np.isnan(e.kohaerenz.kohaerenz))
    assert e.kohaerenz.hinweise[0].startswith("nicht verfügbar")
    assert not e.antriebspunkt.verfuegbar and math.isnan(e.antriebspunkt.r)
    assert e.antriebspunkt.hinweise[0].startswith("nicht verfügbar")
    assert np.all(np.isnan(e.auto_mac.matrix)) and e.auto_mac.matrix.shape == (2, 2)
    assert all(math.isnan(z.kollinearitaet.c) for z in e.formen) and len(e.formen) == 2


def test_keine_spitze() -> None:
    aw, _ = aus_formen(np.ones(3), np.ones(3), np.ones(3), np.ones(3))
    e = q.werte_qualitaet_aus(aw, PAAR)
    assert e.formen == () and e.auto_mac.matrix.size == 0
    assert e.auto_mac.hinweise == ("keine Spitze",)
    assert e.kohaerenz is None and "keine Spitze" in e.hinweise[0]


def test_eine_mittelung_formen_bleiben_berechenbar() -> None:
    aw = _drei_moden(n_d=1)
    sp = [spitze(99), spitze(199)]
    e = q.werte_qualitaet_aus(aw, PAAR, spitzen=sp)
    assert np.all(np.isfinite(e.auto_mac.matrix))
    assert all(z.n_nicht_bestimmbar == 12 and z.n_unter == 0 for z in e.formen)
    assert math.isnan(e.antriebspunkt.r)


# --- Beispieldatei (FG-09 Abschnitt 5: Größenordnung, keine Bewertung) --------------------------


@pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")
def test_beispieldatei() -> None:
    g = lade_svd(DATEI)
    aw = werte_aus(g.messdaten, annahmen=g.annahmen, antriebspunkt=q.ANTRIEBSPUNKT)
    vorher = [(e.id, e.bezug, e.status, e.wert) for e in aw.pruefungen]
    e = q.werte_qualitaet_aus(aw, PAAR, max_spitzen=None)
    assert [(x.id, x.bezug, x.status, x.wert) for x in aw.pruefungen] == vorher
    a = e.antriebspunkt
    # halbe Einheit der letzten angegebenen Stelle
    exakt(a.r, 3.2e-4, 5e-6)
    exakt(a.u, 0.9997, 5e-5)
    assert a.n_linien == 1592 and a.label_maximum == 132 and a.polaritaet_offen
    exakt([a.d_median, a.d_maximum], [0.019, 0.087], 5e-4)
    exakt([a.d_zufall_median, a.d_zufall_maximum], [0.010, 0.016], 5e-4)
    assert e.n_spitzen_gesamt == len(e.formen) == 114
    c = np.array([z.kollinearitaet.c for z in e.formen])
    exakt([c.min(), c.max(), np.median(c)], [0.162, 0.998, 0.905], 5e-4)
    assert e.formen[int(c.argmin())].spitze.f_k_hz == 513.75
    m = e.auto_mac
    exakt(m.maximum, 0.982, 5e-4)
    exakt(m.zufallsniveau, 0.0025, 5e-5)
    assert m.maximum_hz == (105.0, 142.5) and m.n_punkte == 135
    exakt(np.median(m.matrix[np.triu_indices(114, 1)]), 0.021, 5e-4)
    # die beiden Kohärenzgrößen sind verschiedene Aussagen
    eins = q.kohaerenzkarte(aw, PAAR, 440.6, nur_1d=True).zusammenfassung
    drei = q.kohaerenzkarte(aw, PAAR, 440.6).zusammenfassung
    assert (eins.n_unter, drei.n_unter) == (0, 20)
    exakt(q.kohaerenzkarte(aw, PAAR, 513.75, nur_1d=True).zusammenfassung.median, 0.9999, 5e-5)
    exakt(q.kohaerenzkarte(aw, PAAR, 513.75).zusammenfassung.median, 0.996, 5e-4)
    assert drei.n_gueltig == 135
    assert len(q.werte_qualitaet_aus(aw, PAAR).formen) == q.SPITZEN_MAX
