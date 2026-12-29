r"""B-5: Vergleich mehrerer Messungen und Drift innerhalb einer Messung (FG-03 Abschnitt 4).

Eingang sind zwei Stufe-1-Auswertungen **A** (Bezug) und **B** (Vergleich) mit gleichem
Kanalpaar; beide werden nur gelesen.

- Punktzuordnung (4.1, E4): über das Label (Voreinstellung) oder über Koordinaten als
  gegenseitig nächste Nachbarn innerhalb :math:`d_\mathrm{tol} = 0{,}5\,d_\mathrm{min}`,
  optional nach einer starren Transformation :math:`x_B = R\,x_A + t` aus Passpunkten
  (Kabsch [A]: :math:`H = \sum (x_A - \bar x_A)(x_B - \bar x_B)^\mathsf{T} = U\Sigma V^\mathsf{T}`,
  :math:`R = V\,\mathrm{diag}(1, 1, \det(VU^\mathsf{T}))\,U^\mathsf{T}`,
  :math:`t = \bar x_B - R\bar x_A`). 3D-Größen aus B werden vor jedem Vergleich mit
  :math:`v_{B\to A} = R^\mathsf{T} v_B` in das System A gedreht.
- Spitzenpaarung (4.2): gegenseitig nächste Spitzen mit
  :math:`|f^B - f^A| \le \Delta f_\mathrm{tol} = 2\,\Delta f`.
- FRF-Vergleich je Punkt und Band (4.3) über Linien mit :math:`\gamma^2 \ge \gamma^2_\mathrm{min}`
  in beiden Messungen:
  ``frac`` :math:`= |\sum H^{A*}H^B|^2/(\sum|H^A|^2\sum|H^B|^2)`,
  ``pegel_db`` :math:`= 10\log_{10}(\sum|H^B|^2/\sum|H^A|^2)`,
  ``diff_rel`` :math:`= \lVert H^B - H^A\rVert_2/\lVert H^A\rVert_2`.
- MAC (4.4, FG-05 3.2 bis 3.5):
  :math:`|\phi_A^\mathsf{H}\phi_B|^2/((\phi_A^\mathsf{H}\phi_A)(\phi_B^\mathsf{H}\phi_B))`
  über die gemeinsame Punktmenge (zugeordnet, gültig, alle Komponenten endlich; 3D: X, Y, Z je
  Punkt hintereinander), Auto-MAC je Messung. Eine Schwelle wird nicht festgelegt. Die
  Kreuz-MAC-Matrix (:func:`kreuz_mac`) rechnet alle Elemente auf **einer** Punktmenge; ab zwei
  gemeinsamen Punkten definiert, Warnung unter 10 Punkten (FG-05 3.4, N3).
- Drift (4.5): lineare Regression :math:`f_{r,p} = b_0 + b_1 t_p` mit Standardfehler aus der
  Streuung um die Gerade; ``drift_signifikant`` bei :math:`|b_1| > 3\sigma_{b_1}`.

Zwischen Linien wird nicht interpoliert. Haben A und B verschiedene Frequenzachsen, entfällt der
FRF-Vergleich; Spitzenpaarung und MAC (je Messung an der eigenen Spitzenlinie) bleiben
(FG-05 N5). Verschiedene Phasenkonvention (Konjugation, Vorzeichen der Antwortkanäle) ergibt
MAC = NaN mit Hinweis (FG-05 N7).
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
import numpy.typing as npt

from .annahmen import Annahmen, AnnahmenStufe2, Bandregel, SchwellenStufe2
from .baender import band_linien
from .daten import ComplexArray, FloatArray, IntArray, Punkte, bereite_paar
from .frf import berechne_frf
from .gesamt import KOMPONENTEN_3D, Auswertung
from .modenfit import (
    MODELL_PASST_NICHT,
    NICHT_KONVERGIERT,
    ModenErgebnis,
    ModenfitErgebnis,
    Zusammenfassung,
    fitband_hz,
    schaetze_daempfung,
)
from .spitzen import AUFLOESUNGSBEGRENZT, Spitze

PASSPUNKTE_UNGENAU = "passpunkte_ungenau"
SIGNIFIKANT = "signifikant"
DRIFT_SIGNIFIKANT = "drift_signifikant"

HINWEIS_ACHSEN = (
    "Achsen verschieden: kein FRF-Vergleich; Spitzenpaarung und MAC je Messung an eigener Linie"
)
HINWEIS_KEINE_ZUORDNUNG = "keine zugeordneten Punkte: MAC und FRF-Vergleich NaN"
HINWEIS_WENIG_LINIEN = "weniger als {n} gemeinsame Linien im Band: frac, pegel_db, diff_rel NaN"
HINWEIS_WENIG_LINIEN_NAN = "; Kohärenz nicht prüfbar (γ² = NaN)"
"""Zusatz zu :data:`HINWEIS_WENIG_LINIEN`, wenn Linien wegen γ² = NaN (z. B. ``n_d = 1``) fehlen."""
HINWEIS_NULLVEKTOR = (
    "Form {nr} von {seite} ist auf der gemeinsamen Punktmenge ein Nullvektor: Zeile/Spalte NaN"
)
HINWEIS_AUTO_MAC = (
    "Auto-MAC {seite}: {n} gültige Punkte mit nicht endlichen Werten ausgeschlossen (ein Punkt "
    "scheidet für alle Formen der Messung aus)"
)
HINWEIS_KEINE_ZUORDNUNG_MAC = "keine zugeordneten Punkte: MAC NaN"
HINWEIS_NULL_FRF = "‖H^A‖ = 0 oder ‖H^B‖ = 0 im Band: frac, pegel_db bzw. diff_rel NaN"
HINWEIS_OHNE_PHASE = "ohne gültige Phase ist der MAC nicht definiert (NaN)"
HINWEIS_MAC_1D = (
    "MAC aus 1D-Amplituden des Paars (X, Y, Z nicht vollständig): Komponenten nicht gedreht"
)
HINWEIS_PHASENKONVENTION = (
    "Phasenkonvention verschieden (Konjugation oder Vorzeichen eines Antwortkanals): "
    "MAC nicht berechenbar (NaN)"
)
HINWEIS_MAC_PUNKTE = (
    "MAC nur aus {n} gemeinsamen Punkten (N = {n_frei} Freiheitsgrade); {ausgeschlossen} "
    "zugeordnete Punkte ungültig oder nicht endlich ausgeschlossen"
)
HINWEIS_MAC_SCHWELLE = (
    "MAC ohne Schwelle; Polytec nennt im Beispiel < 0,9 verschieden, > 0,9 ähnlich (SM 9-38)"
)
HINWEIS_DRIFT_WENIG = "Drift nicht prüfbar: weniger als {n} brauchbare Punkte"
HINWEIS_DRIFT_ZEIT = "Drift nicht prüfbar: alle Punkte zur selben Zeit"
HINWEIS_UNGUELTIG = (
    "ungültige Punkte (M6) ausgeschlossen: {paare} zugeordnete Paare mit ungültigem A- oder "
    "B-Punkt (FRF-Vergleich, MAC); Auto-MAC ohne {n_a} ungültige Punkte in A und {n_b} in B"
)

ZU_WENIGE_PUNKTE = "zu_wenige_punkte"
FORMEN_ABHAENGIG = "formen_abhaengig"
WENIGE_PUNKTE = "wenige_punkte"
MAC_N_MIN = 2
"""Kleinste Zahl gemeinsamer **Punkte**, ab der ein MAC berechnet wird (FG-05 3.4 mit
Nutzerentscheidung 2026-12-10/11: bei einem Punkt ist der 1D-MAC für jede Form ≠ 0 gleich 1;
gilt auch bei 3D)."""
MAC_WARN_N = 10
"""Vorgabe der Warnschwelle ``wenige_punkte`` in **Punkten** (< 10, auch bei 3D). **Nicht belegt**
(FG-05 N3: Übertragung der 10-%-Nebendiagonalgrenze von ECSS-E-ST-32-11C S. 44 ist eine
Annahme); einstellbar über den Parameter ``warn_n``."""

Quelle = Literal["cph", "h1"]
"""Quelle der Amplituden für MAC (FG-02 3.6): CPH (Voreinstellung) oder H1."""

PasspunktArt = Literal["label", "index"]


def mac(phi_a: npt.ArrayLike, phi_b: npt.ArrayLike) -> float:
    r"""Modal Assurance Criterion zweier komplexer Vektoren (FG-03 4.4).

    Beide Felder werden flach gelegt (3D: Form ``(P, 3)`` → X, Y, Z je Punkt
    hintereinander). Unabhängig von einem komplexen Faktor; 1 für gleiche Form, 0 für
    orthogonale Vektoren. Ein Nullvektor ergibt NaN (FG-03 6.3).

    Raises
    ------
    ValueError
        Bei verschiedener Länge.
    """
    a = np.ravel(np.asarray(phi_a, dtype=np.complex128))
    b = np.ravel(np.asarray(phi_b, dtype=np.complex128))
    if a.shape != b.shape:
        raise ValueError(f"MAC: Längen {a.shape} und {b.shape} verschieden")
    na = float(np.vdot(a, a).real)
    nb = float(np.vdot(b, b).real)
    if not (na > 0 and nb > 0):
        return math.nan
    return float(abs(np.vdot(a, b)) ** 2 / (na * nb))


def auto_mac(formen: Sequence[npt.ArrayLike]) -> FloatArray:
    """Auto-MAC-Matrix ``(S, S)`` der Formen einer Messung (FG-03 4.4)."""
    s = len(formen)
    matrix = np.full((s, s), np.nan)
    for i in range(s):
        for j in range(i, s):
            matrix[i, j] = matrix[j, i] = mac(formen[i], formen[j])
    return matrix


def _auto_mac_endlich(formen: Sequence[ComplexArray]) -> tuple[FloatArray, int]:
    """Auto-MAC ohne Punkte mit nicht endlicher Komponente und Zahl dieser Punkte.

    Wie im Kreuz-MAC (:func:`kreuz_mac_zugeordnet`) scheidet ein Punkt als ganzer aus, damit die
    Punktmenge für alle Matrixelemente dieselbe ist.
    """
    if not formen:
        return auto_mac(formen), 0
    ok = np.ones(formen[0].shape[0], dtype=np.bool_)
    for f in formen:
        ok &= np.all(np.isfinite(f), axis=1)
    return auto_mac([f[ok] for f in formen]), int(np.count_nonzero(~ok))


@dataclass(frozen=True, kw_only=True, eq=False)
class KreuzMac:
    r"""Kreuz-MAC-Matrix auf **einer** gemeinsamen Punktmenge (FG-05 3.4, 3.5).

    Attributes
    ----------
    matrix : numpy.ndarray
        ``(S_A, S_B)``; Zeile ``i`` = Form ``i`` von A, Spalte ``j`` = Form ``j`` von B.
        NaN, wo eine Form fehlt (``None``), ein Nullvektor ist (mit Hinweis) oder weniger als
        zwei gemeinsame Punkte vorliegen.
    auto_a, auto_b : numpy.ndarray
        Auto-MAC von A bzw. B auf derselben Punktmenge ``(S_A, S_A)`` bzw. ``(S_B, S_B)``
        (zur Selbstprüfung; nicht der Auto-MAC über alle gültigen Punkte).
    n_gemeinsam : int
        Zahl der Punkte :math:`\lvert\mathcal P_{XY}\rvert`.
    n_freiheitsgrade : int
        :math:`N = c\,\lvert\mathcal P_{XY}\rvert` (c = Komponenten je Punkt).
    n_ausgeschlossen : int
        Zugeordnete Punkte, die wegen Ungültigkeit (M6) oder nicht endlicher Komponenten
        entfielen.
    kennzeichen : tuple of str
        ``zu_wenige_punkte`` (< 2 Punkte), ``formen_abhaengig`` (N < Zahl der Formen),
        ``wenige_punkte`` (< ``warn_n`` Punkte).
    hinweise : tuple of str
        Hinweise.
    """

    matrix: FloatArray
    auto_a: FloatArray
    auto_b: FloatArray
    n_gemeinsam: int
    n_freiheitsgrade: int
    n_ausgeschlossen: int
    kennzeichen: tuple[str, ...]
    hinweise: tuple[str, ...]


def kreuz_mac_zugeordnet(
    formen_a: Sequence[npt.ArrayLike | None],
    formen_b: Sequence[npt.ArrayLike | None],
    index_a: npt.ArrayLike,
    index_b: npt.ArrayLike,
    *,
    gueltig_a: npt.ArrayLike | None = None,
    gueltig_b: npt.ArrayLike | None = None,
    warn_n: int = MAC_WARN_N,
) -> KreuzMac:
    r"""Kreuz-MAC über bereits zugeordnete Punkte (FG-05 3.4, 3.5).

    Parameters
    ----------
    formen_a, formen_b : sequence of array_like or None
        Je Form ``(P, c)`` komplex über alle Punkte der Messung (``c`` = 3: X, Y, Z je Punkt
        hintereinander); ``None`` = Form fehlt (Zeile bzw. Spalte NaN). B liegt bereits im
        Koordinatensystem von A. ``c`` ist in allen Formen gleich.
    index_a, index_b : array_like of int
        Zugeordnete Punktindizes ``(Z,)``.
    gueltig_a, gueltig_b : array_like of bool, optional
        Punktgültigkeit (M6); ``None`` = alle gültig.
    warn_n : int
        Schwelle für ``wenige_punkte`` in Punkten. Vorgabe :data:`MAC_WARN_N` (nicht belegt).

    Notes
    -----
    Ein Punkt scheidet **als ganzer Punkt** aus, wenn er ungültig ist oder irgendeine
    Komponente in irgendeiner übergebenen Form von A bzw. B nicht endlich ist; die Menge ist
    für alle Matrixelemente dieselbe. Hermitesches Skalarprodukt (:func:`mac`).

    Raises
    ------
    ValueError
        Bei verschiedener Länge der Indizes oder unterschiedlicher Komponentenzahl der Formen.
    """
    ia = np.asarray(index_a, dtype=np.int64).ravel()
    ib = np.asarray(index_b, dtype=np.int64).ravel()
    if ia.shape != ib.shape:
        raise ValueError(f"Indizes verschieden lang: {ia.shape} und {ib.shape}")
    fa = [None if f is None else np.asarray(f, dtype=np.complex128) for f in formen_a]
    fb = [None if f is None else np.asarray(f, dtype=np.complex128) for f in formen_b]
    vorhanden = [f for f in (*fa, *fb) if f is not None]
    for f in vorhanden:
        if f.ndim != 2:
            raise ValueError(f"Form muss (P, c) sein: {f.shape}")
    if len({f.shape[1] for f in vorhanden}) > 1:
        raise ValueError("Formen mit verschiedener Komponentenzahl")
    c = vorhanden[0].shape[1] if vorhanden else 1
    ok = np.ones(ia.shape, dtype=bool)
    if gueltig_a is not None:
        ok &= np.asarray(gueltig_a, dtype=bool)[ia]
    if gueltig_b is not None:
        ok &= np.asarray(gueltig_b, dtype=bool)[ib]
    for fx in fa:
        if fx is not None:
            ok &= np.all(np.isfinite(fx[ia]), axis=1)
    for fy in fb:
        if fy is not None:
            ok &= np.all(np.isfinite(fy[ib]), axis=1)
    ia, ib = ia[ok], ib[ok]
    n_gem = int(ia.size)
    n_frei = c * n_gem
    n_aus = int(np.count_nonzero(~ok))
    kennzeichen: list[str] = []
    hinweise: list[str] = []
    m = max(sum(f is not None for f in fa), sum(f is not None for f in fb))
    # Nutzerentscheidung 2026-12-10/11 (N3): Mindestzahl und Warnschwelle zählen PUNKTE (auch
    # bei 3D); nur formen_abhaengig zählt Freiheitsgrade.
    if n_gem < MAC_N_MIN:
        kennzeichen.append(ZU_WENIGE_PUNKTE)
    if n_frei < m:
        kennzeichen.append(FORMEN_ABHAENGIG)
    if MAC_N_MIN <= n_gem < warn_n:
        kennzeichen.append(WENIGE_PUNKTE)
    if n_gem == 0:
        hinweise.append(HINWEIS_KEINE_ZUORDNUNG_MAC)
    elif n_aus or kennzeichen:
        hinweise.append(HINWEIS_MAC_PUNKTE.format(n=n_gem, n_frei=n_frei, ausgeschlossen=n_aus))
    matrix = np.full((len(fa), len(fb)), np.nan)
    auto_a = np.full((len(fa), len(fa)), np.nan)
    auto_b = np.full((len(fb), len(fb)), np.nan)
    va_n: list[float] = [math.nan] * len(fa)
    vb_n: list[float] = [math.nan] * len(fb)
    if n_gem >= MAC_N_MIN:
        va = [None if f is None else f[ia] for f in fa]
        vb = [None if f is None else f[ib] for f in fb]
        va_n = [math.nan if f is None else float(np.vdot(f, f).real) for f in va]
        vb_n = [math.nan if f is None else float(np.vdot(f, f).real) for f in vb]
        for i, x in enumerate(va):
            for j, y in enumerate(vb):
                if x is not None and y is not None:
                    matrix[i, j] = mac(x, y)
            for k, x2 in enumerate(va):
                if x is not None and x2 is not None:
                    auto_a[i, k] = mac(x, x2)
        for i, y in enumerate(vb):
            for k, y2 in enumerate(vb):
                if y is not None and y2 is not None:
                    auto_b[i, k] = mac(y, y2)
    for seite, formen, v in (("A", fa, va_n), ("B", fb, vb_n)):
        for i, nv in enumerate(v):
            if formen[i] is not None and nv == 0.0:
                hinweise.append(HINWEIS_NULLVEKTOR.format(seite=seite, nr=i + 1))
    return KreuzMac(
        matrix=matrix,
        auto_a=auto_a,
        auto_b=auto_b,
        n_gemeinsam=n_gem,
        n_freiheitsgrade=n_frei,
        n_ausgeschlossen=n_aus,
        kennzeichen=tuple(kennzeichen),
        hinweise=tuple(hinweise),
    )


def kreuz_mac(
    formen_a: Sequence[npt.ArrayLike | None],
    formen_b: Sequence[npt.ArrayLike | None],
    labels_a: npt.ArrayLike,
    labels_b: npt.ArrayLike,
    *,
    gueltig_a: npt.ArrayLike | None = None,
    gueltig_b: npt.ArrayLike | None = None,
    warn_n: int = MAC_WARN_N,
) -> KreuzMac:
    """Kreuz-MAC mit Punktzuordnung über das **Label** (FG-05 3.4, R-076).

    Wie :func:`kreuz_mac_zugeordnet`; die Punkte mit gleichem Label in A und B bilden die
    Zuordnung (nie die Reihenfolge). Punkte ohne Partner stehen nicht in der Menge.

    Raises
    ------
    ValueError
        Bei doppelten Labels in A oder B (Zuordnung nicht eindeutig).
    """
    la = np.asarray(labels_a, dtype=np.int64).ravel()
    lb = np.asarray(labels_b, dtype=np.int64).ravel()
    for name, lab in (("A", la), ("B", lb)):
        werte, anzahl = np.unique(lab, return_counts=True)
        if np.any(anzahl > 1):
            raise ValueError(f"doppelte Labels in {name}: {werte[anzahl > 1].tolist()}")
    nach_label = {int(x): j for j, x in enumerate(lb)}
    paare = [(i, nach_label[int(x)]) for i, x in enumerate(la) if int(x) in nach_label]
    return kreuz_mac_zugeordnet(
        formen_a,
        formen_b,
        [i for i, _ in paare],
        [j for _, j in paare],
        gueltig_a=gueltig_a,
        gueltig_b=gueltig_b,
        warn_n=warn_n,
    )


@dataclass(frozen=True, kw_only=True, eq=False)
class Transformation:
    r"""Starre Transformation :math:`x_B = R\,x_A + t` (FG-03 4.1).

    Attributes
    ----------
    drehung : numpy.ndarray
        :math:`R`, ``(3, 3)``.
    verschiebung_m : numpy.ndarray
        :math:`t` in m, ``(3,)``.
    rms_m : float
        RMS-Restabstand der Passpunkte in m.
    n_passpunkte : int
        Anzahl der Passpunkte.
    """

    drehung: FloatArray
    verschiebung_m: FloatArray
    rms_m: float
    n_passpunkte: int


def kabsch(
    x_a_m: npt.ArrayLike, x_b_m: npt.ArrayLike, *, kollinear_min: float = 1e-6
) -> Transformation:
    r"""Starre Transformation aus Passpunkten nach Kabsch (FG-03 4.1, [A]).

    Parameters
    ----------
    x_a_m, x_b_m : array_like
        Passpunkte ``(N, 3)`` in m, zeilenweise einander zugeordnet.
    kollinear_min : float
        Kollinear bei :math:`\sigma_2/\sigma_1 <` ``kollinear_min`` der Matrix H.

    Raises
    ------
    ValueError
        Bei weniger als drei Passpunkten oder kollinearen Passpunkten (FG-03 6.3).
    """
    a = np.asarray(x_a_m, dtype=np.float64)
    b = np.asarray(x_b_m, dtype=np.float64)
    if a.ndim != 2 or a.shape[1] != 3 or b.shape != a.shape:
        raise ValueError(f"Passpunkte (N, 3) erwartet: {a.shape}, {b.shape}")
    if a.shape[0] < 3:
        raise ValueError(f"mindestens drei Passpunkte nötig, erhalten {a.shape[0]}")
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        raise ValueError("Passpunkte müssen endlich sein")
    ca = a.mean(axis=0)
    cb = b.mean(axis=0)
    h = (a - ca).T @ (b - cb)
    u, sigma, vt = np.linalg.svd(h)
    if not (sigma[0] > 0 and sigma[1] / sigma[0] >= kollinear_min):
        verhaeltnis = sigma[1] / sigma[0] if sigma[0] > 0 else 0.0
        raise ValueError(
            f"Passpunkte kollinear (sigma2/sigma1 = {verhaeltnis:.3g} < {kollinear_min:g})"
        )
    v = vt.T
    d = np.diag([1.0, 1.0, float(np.sign(np.linalg.det(v @ u.T)))])
    r = v @ d @ u.T
    t = cb - r @ ca
    rest = a @ r.T + t - b
    return Transformation(
        drehung=r,
        verschiebung_m=t,
        rms_m=float(np.sqrt(np.mean(np.sum(rest**2, axis=1)))),
        n_passpunkte=int(a.shape[0]),
    )


def drehe_nach_a(v_b: npt.ArrayLike, drehung: npt.ArrayLike) -> ComplexArray:
    r""":math:`v_{B\to A} = R^\mathsf{T} v_B` für Felder ``(..., 3)`` (FG-03 4.1)."""
    v = np.asarray(v_b, dtype=np.complex128)
    r = np.asarray(drehung, dtype=np.float64)
    if v.shape[-1] != 3 or r.shape != (3, 3):
        raise ValueError(f"v (..., 3) und R (3, 3) erwartet: {v.shape}, {r.shape}")
    ergebnis: ComplexArray = v @ r
    return ergebnis


_BLOCK_ABSTAND = 256
"""Punkte je Block in :func:`kleinster_abstand` (Speicher proportional zu P statt P²)."""


def kleinster_abstand(koordinaten_m: npt.ArrayLike) -> float:
    r"""Kleinster Abstand zweier verschiedener Punkte in m (:math:`d_\mathrm{min}`).

    Raises
    ------
    ValueError
        Bei weniger als zwei Punkten oder lauter gleichen Koordinaten.
    """
    x = np.asarray(koordinaten_m, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2:
        raise ValueError("d_min braucht mindestens zwei Punkte")
    kleinster = math.inf
    for i in range(0, x.shape[0], _BLOCK_ABSTAND):
        # Alle Paare (p, q) mit p im Block und q >= i; doppelte Paare im Block stören nicht.
        d = np.linalg.norm(x[i : i + _BLOCK_ABSTAND, None, :] - x[None, i:, :], axis=2)
        positiv = d[d > 0]
        if positiv.size:
            kleinster = min(kleinster, float(positiv.min()))
    if math.isinf(kleinster):
        raise ValueError("d_min nicht bestimmbar: alle Punkte am selben Ort")
    return kleinster


@dataclass(frozen=True, kw_only=True, eq=False)
class Zuordnung:
    r"""Punktzuordnung A ↔ B (FG-03 4.1, Datenvertrag 6.2).

    Attributes
    ----------
    variante : {"label", "koordinaten"}
        Verwendete Variante (E4).
    index_a, index_b : numpy.ndarray
        Zugeordnete 0-basierte Punktindizes ``(Z,)``.
    abstand_m : numpy.ndarray
        Abstand :math:`\lVert R x_A + t - x_B\rVert` je Paar in m ``(Z,)``.
    drehung, verschiebung_m : numpy.ndarray
        :math:`R` ``(3, 3)`` und :math:`t` ``(3,)`` in m (ohne Passpunkte: Einheit und 0).
    rms_passpunkte_m : float
        RMS-Restabstand der Passpunkte (NaN ohne Passpunkte).
    d_tol_m : float
        Zuordnungstoleranz (NaN, wenn nicht verwendet).
    ohne_partner_a, ohne_partner_b : tuple of int
        Punktindizes ohne Partner.
    kennzeichen : tuple of str
        ``passpunkte_ungenau``.
    hinweise : tuple of str
        Hinweise.
    """

    variante: str
    index_a: IntArray
    index_b: IntArray
    abstand_m: FloatArray
    drehung: FloatArray
    verschiebung_m: FloatArray
    rms_passpunkte_m: float
    d_tol_m: float
    ohne_partner_a: tuple[int, ...]
    ohne_partner_b: tuple[int, ...]
    kennzeichen: tuple[str, ...]
    hinweise: tuple[str, ...]


def _passpunkt_index(punkte: Punkte, wert: int, art: PasspunktArt, seite: str) -> int:
    if art == "index":
        if not 0 <= wert < punkte.index.shape[0]:
            raise ValueError(f"Passpunkt-Index {wert} in {seite} nicht vorhanden")
        return int(wert)
    treffer = np.flatnonzero(punkte.label == wert)
    if treffer.size != 1:
        raise ValueError(f"Passpunkt-Label {wert} in {seite} nicht eindeutig vorhanden")
    return int(treffer[0])


def ordne_punkte(
    punkte_a: Punkte,
    punkte_b: Punkte,
    *,
    variante: Literal["label", "koordinaten"] = "label",
    passpunkte: Sequence[tuple[int, int]] | None = None,
    passpunkt_art: PasspunktArt = "label",
    schwellen2: SchwellenStufe2 | None = None,
) -> Zuordnung:
    r"""Ordnet die Punkte von A und B einander zu (FG-03 4.1, E4).

    Parameters
    ----------
    punkte_a, punkte_b : Punkte
        Messpunkte von A und B.
    variante : {"label", "koordinaten"}
        ``"label"``: gleiche Labels; ``"koordinaten"``: gegenseitig nächste Nachbarn nach der
        Transformation innerhalb :math:`d_\mathrm{tol}`.
    passpunkte : sequence of tuple of int, optional
        Paare (A, B) als Labels bzw. Indizes für die starre Transformation; auch bei der
        Variante ``"label"`` erlaubt (dann nur für das Drehen der Komponenten und die
        Abstände).
    passpunkt_art : {"label", "index"}
        Bedeutung der Passpunktangaben.
    schwellen2 : SchwellenStufe2, optional
        :math:`d_\mathrm{tol}`-Faktor und Kollinearitätsgrenze.

    Raises
    ------
    ValueError
        Bei weniger als drei bzw. kollinearen Passpunkten, unbekannten Passpunkten, nicht
        bestimmbarem :math:`d_\mathrm{min}` oder doppelten Labels (Variante ``"label"``).
    """
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    if variante not in ("label", "koordinaten"):
        raise ValueError(f"unbekannte Zuordnungsvariante {variante!r}")
    xa = punkte_a.koordinaten_m
    xb = punkte_b.koordinaten_m
    hinweise: list[str] = []
    kennzeichen: list[str] = []
    r = np.eye(3)
    t = np.zeros(3)
    rms = math.nan
    if passpunkte is not None:
        ia = [_passpunkt_index(punkte_a, int(p[0]), passpunkt_art, "A") for p in passpunkte]
        ib = [_passpunkt_index(punkte_b, int(p[1]), passpunkt_art, "B") for p in passpunkte]
        trafo = kabsch(xa[ia], xb[ib], kollinear_min=schwellen2.kollinear_min)
        r, t, rms = trafo.drehung, trafo.verschiebung_m, trafo.rms_m
    d_tol = math.nan
    if variante == "koordinaten" or passpunkte is not None:
        d_tol = schwellen2.d_tol_faktor * kleinster_abstand(xa)
        if passpunkte is not None and rms > d_tol / 2.0:
            kennzeichen.append(PASSPUNKTE_UNGENAU)
    xa_in_b = xa @ r.T + t
    if variante == "label":
        for name, pk in (("A", punkte_a), ("B", punkte_b)):
            werte, anzahl = np.unique(pk.label, return_counts=True)
            if np.any(anzahl > 1):
                raise ValueError(
                    f"doppelte Labels in {name}: {werte[anzahl > 1].tolist()} "
                    "(Zuordnung über Label nicht eindeutig)"
                )
        paare_a: list[int] = []
        paare_b: list[int] = []
        b_nach_label = {int(lb): i for i, lb in enumerate(punkte_b.label)}
        for i, lb in enumerate(punkte_a.label):
            j = b_nach_label.get(int(lb))
            if j is not None:
                paare_a.append(i)
                paare_b.append(j)
    else:
        abstand = np.linalg.norm(xa_in_b[:, None, :] - xb[None, :, :], axis=2)
        nn_a = np.argmin(abstand, axis=1)
        nn_b = np.argmin(abstand, axis=0)
        paare_a = [
            i for i in range(xa.shape[0]) if nn_b[nn_a[i]] == i and abstand[i, nn_a[i]] <= d_tol
        ]
        paare_b = [int(nn_a[i]) for i in paare_a]
    index_a = np.asarray(paare_a, dtype=np.int64)
    index_b = np.asarray(paare_b, dtype=np.int64)
    if index_a.size == 0:
        hinweise.append(HINWEIS_KEINE_ZUORDNUNG)
    abstand_paare = (
        np.linalg.norm(xa_in_b[index_a] - xb[index_b], axis=1) if index_a.size else (np.zeros(0))
    )
    return Zuordnung(
        variante=variante,
        index_a=index_a,
        index_b=index_b,
        abstand_m=abstand_paare.astype(np.float64),
        drehung=r,
        verschiebung_m=t,
        rms_passpunkte_m=rms,
        d_tol_m=d_tol,
        ohne_partner_a=tuple(sorted(set(range(xa.shape[0])) - set(paare_a))),
        ohne_partner_b=tuple(sorted(set(range(xb.shape[0])) - set(paare_b))),
        kennzeichen=tuple(kennzeichen),
        hinweise=tuple(hinweise),
    )


SIGMA_B1_FIT = "b1_fit"
SIGMA_OHNE_B1 = "ohne_b1"
SIGMA_OHNE_B1_AUFLOESUNG = "ohne_b1_aufloesungsbegrenzt"
"""Werte von ``SpitzenPaar.sigma_quelle_a/b`` (Export Stufe 2, Version 4)."""


@dataclass(frozen=True, kw_only=True)
class SpitzenPaar:
    r"""Ein Spitzenpaar A/B (FG-03 4.2).

    Attributes
    ----------
    index_a, index_b : int
        Indizes der Spitzen in A und B.
    f_a_hz, f_b_hz : float
        Spitzenfrequenzen (B-1-Median, falls vorhanden, sonst Stufe 1).
    delta_f_hz, delta_f_rel : float
        :math:`f^B - f^A` in Hz und :math:`\Delta f/f^A`.
    delta_zeta : float
        :math:`\zeta^B - \zeta^A` (NaN ohne B-1).
    sigma_hz : float
        :math:`\sqrt{\sigma_A^2 + \sigma_B^2}` in Hz.
    signifikant : bool
        :math:`|\Delta f| > 2\sigma`.
    sigma_a_hz, sigma_b_hz : float
        :math:`\sigma_A` und :math:`\sigma_B` je Seite in Hz (NaN, wenn nicht bekannt).
    sigma_quelle_a, sigma_quelle_b : str
        Herkunft der Unsicherheit je Seite: :data:`SIGMA_B1_FIT` (Fit-Standardabweichung aus B-1),
        :data:`SIGMA_OHNE_B1` (:math:`c\,\Delta f`) oder :data:`SIGMA_OHNE_B1_AUFLOESUNG`
        (:math:`c = 0{,}5`, auflösungsbegrenzt oder unbestimmte Breite); leer = unbekannt.
    c_df_a, c_df_b : float
        Faktor :math:`c` von :math:`\sigma = c\,\Delta f` je Seite; NaN bei B-1-Fit oder
        unbekanntem Faktor.
    """

    index_a: int
    index_b: int
    f_a_hz: float
    f_b_hz: float
    delta_f_hz: float
    delta_f_rel: float
    delta_zeta: float
    sigma_hz: float
    signifikant: bool
    sigma_a_hz: float = math.nan
    sigma_b_hz: float = math.nan
    sigma_quelle_a: str = ""
    sigma_quelle_b: str = ""
    c_df_a: float = math.nan
    c_df_b: float = math.nan


@dataclass(frozen=True, kw_only=True)
class Spitzenpaarung:
    r"""Ergebnis der Spitzenpaarung (FG-03 4.2).

    Attributes
    ----------
    paare : tuple of SpitzenPaar
        Gegenseitig nächste Paare innerhalb :math:`\Delta f_\mathrm{tol}`.
    ohne_partner_a, ohne_partner_b : tuple of int
        Spitzen ohne Partner.
    df_tol_hz : float
        Verwendete Toleranz.
    """

    paare: tuple[SpitzenPaar, ...]
    ohne_partner_a: tuple[int, ...]
    ohne_partner_b: tuple[int, ...]
    df_tol_hz: float


def _optional(werte: npt.ArrayLike | None, anzahl: int) -> FloatArray:
    if werte is None:
        return np.full(anzahl, np.nan)
    feld = np.asarray(werte, dtype=np.float64)
    if feld.shape != (anzahl,):
        raise ValueError(f"Feld {feld.shape} passt nicht zu ({anzahl},)")
    return feld


def _quellen(quellen: Sequence[str] | None, anzahl: int) -> tuple[str, ...] | None:
    if quellen is None:
        return None
    if len(quellen) != anzahl:
        raise ValueError(f"{len(quellen)} Quellen passen nicht zu {anzahl} Spitzen")
    return tuple(quellen)


def _quelle_ohne_b1(quellen: tuple[str, ...] | None, i: int, sigma_hz: float) -> str:
    """Angegebene Quelle; ohne Angabe :data:`SIGMA_OHNE_B1` bei endlichem Sigma, sonst leer."""
    if quellen is not None:
        return quellen[i]
    return SIGMA_OHNE_B1 if math.isfinite(sigma_hz) else ""


def sigma_ohne_b1_detail(
    spitzen: Sequence[Spitze], delta_f_hz: float, schwellen2: SchwellenStufe2
) -> tuple[FloatArray, FloatArray, tuple[str, ...]]:
    r"""Unsicherheit ohne B-1 mit Faktor und Quelle je Spitze (FG-08 Abschnitt 6).

    :math:`\sigma = c\,\Delta f` mit dem Δf **dieser** Messung; c = 0,0508, bei
    ``aufloesungsbegrenzt`` oder unbestimmter Breite 0,5 (Voreinstellungen von ``schwellen2``).

    Returns
    -------
    sigma_hz, c : numpy.ndarray
        :math:`\sigma` in Hz und :math:`c` je Spitze.
    quelle : tuple of str
        :data:`SIGMA_OHNE_B1` bzw. :data:`SIGMA_OHNE_B1_AUFLOESUNG` je Spitze.
    """
    begrenzt = [
        AUFLOESUNGSBEGRENZT in s.kennzeichen or not math.isfinite(s.breite_3db_hz) for s in spitzen
    ]
    c: FloatArray = np.asarray(
        [
            schwellen2.unsicherheit_aufloesungsbegrenzt_df
            if b
            else schwellen2.unsicherheit_ohne_b1_df
            for b in begrenzt
        ],
        dtype=np.float64,
    )
    quelle = tuple(SIGMA_OHNE_B1_AUFLOESUNG if b else SIGMA_OHNE_B1 for b in begrenzt)
    return c * delta_f_hz, c, quelle


def sigma_ohne_b1(
    spitzen: Sequence[Spitze], delta_f_hz: float, schwellen2: SchwellenStufe2
) -> FloatArray:
    r"""Unsicherheit der Spitzenfrequenzen einer Messung ohne B-1 in Hz (FG-08 Abschnitt 6).

    :math:`\sigma = c\,\Delta f` mit dem Δf **dieser** Messung; c = 0,0508, bei
    ``aufloesungsbegrenzt`` oder unbestimmter Breite 0,5 (Voreinstellungen von ``schwellen2``).
    Faktor und Quelle je Spitze: :func:`sigma_ohne_b1_detail`.
    """
    return sigma_ohne_b1_detail(spitzen, delta_f_hz, schwellen2)[0]


def paare_spitzen(
    f_a_hz: npt.ArrayLike,
    f_b_hz: npt.ArrayLike,
    df_tol_hz: float,
    *,
    sd_a_hz: npt.ArrayLike | None = None,
    sd_b_hz: npt.ArrayLike | None = None,
    zeta_a: npt.ArrayLike | None = None,
    zeta_b: npt.ArrayLike | None = None,
    sigma_ohne_b1_hz: npt.ArrayLike = math.nan,
    sigma_ohne_b1_b_hz: npt.ArrayLike | None = None,
    c_df_ohne_b1_a: npt.ArrayLike | None = None,
    c_df_ohne_b1_b: npt.ArrayLike | None = None,
    quelle_ohne_b1_a: Sequence[str] | None = None,
    quelle_ohne_b1_b: Sequence[str] | None = None,
    signifikanz_faktor: float = 2.0,
) -> Spitzenpaarung:
    r"""Paart Spitzen als gegenseitig nächste Nachbarn (FG-03 4.2).

    Parameters
    ----------
    f_a_hz, f_b_hz : array_like
        Spitzenfrequenzen ``(S_A,)``, ``(S_B,)`` in Hz.
    df_tol_hz : float
        :math:`\Delta f_\mathrm{tol}` in Hz.
    sd_a_hz, sd_b_hz : array_like, optional
        Fit-Standardabweichungen aus B-1; nicht endliche Werte werden durch
        ``sigma_ohne_b1_hz`` ersetzt.
    zeta_a, zeta_b : array_like, optional
        ζ aus B-1 für :math:`\Delta\zeta`.
    sigma_ohne_b1_hz : array_like
        Unsicherheit ohne B-1 in Hz (FG-08 Abschnitt 6), Skalar oder je Spitze von A
        ``(S_A,)``; ohne ``sigma_ohne_b1_b_hz`` (nur als Skalar) auch für B.
    sigma_ohne_b1_b_hz : array_like, optional
        Dieselbe Größe für B, Skalar oder ``(S_B,)``.
    c_df_ohne_b1_a, c_df_ohne_b1_b : array_like, optional
        Faktor :math:`c` je Spitze von A ``(S_A,)`` bzw. B ``(S_B,)`` (nur Nachweis im
        Ergebnis, ändert :math:`\sigma` nicht); ohne Angabe NaN.
    quelle_ohne_b1_a, quelle_ohne_b1_b : sequence of str, optional
        Quelle der Unsicherheit ohne B-1 je Spitze (:data:`SIGMA_OHNE_B1`, …); ohne Angabe
        :data:`SIGMA_OHNE_B1` bei endlichem Sigma, sonst leer (unbekannt). Spitzen mit B-1-Fit
        tragen :data:`SIGMA_B1_FIT`.
    signifikanz_faktor : float
        Faktor der Signifikanzgrenze (2).
    """
    fa = np.asarray(f_a_hz, dtype=np.float64)
    fb = np.asarray(f_b_hz, dtype=np.float64)
    sa = _optional(sd_a_hz, fa.shape[0])
    sb = _optional(sd_b_hz, fb.shape[0])
    if sigma_ohne_b1_b_hz is None:
        if np.ndim(sigma_ohne_b1_hz):
            raise ValueError("sigma_ohne_b1_hz je Spitze braucht auch sigma_ohne_b1_b_hz")
        sigma_ohne_b1_b_hz = sigma_ohne_b1_hz
    fit_a = np.isfinite(sa)
    fit_b = np.isfinite(sb)
    sa = np.where(fit_a, sa, np.asarray(sigma_ohne_b1_hz, dtype=np.float64))
    sb = np.where(fit_b, sb, np.asarray(sigma_ohne_b1_b_hz, dtype=np.float64))
    c_a = _optional(c_df_ohne_b1_a, fa.shape[0])
    c_b = _optional(c_df_ohne_b1_b, fb.shape[0])
    q_a = _quellen(quelle_ohne_b1_a, fa.shape[0])
    q_b = _quellen(quelle_ohne_b1_b, fb.shape[0])
    za = _optional(zeta_a, fa.shape[0])
    zb = _optional(zeta_b, fb.shape[0])
    paare: list[SpitzenPaar] = []
    if fa.size and fb.size:
        for i, x in enumerate(fa):
            j = int(np.argmin(np.abs(fb - x)))
            if abs(fb[j] - x) <= df_tol_hz and int(np.argmin(np.abs(fa - fb[j]))) == i:
                df = float(fb[j] - x)
                sigma = float(math.hypot(sa[i], sb[j]))
                paare.append(
                    SpitzenPaar(
                        index_a=i,
                        index_b=j,
                        f_a_hz=float(x),
                        f_b_hz=float(fb[j]),
                        delta_f_hz=df,
                        delta_f_rel=df / float(x),
                        delta_zeta=float(zb[j] - za[i]),
                        sigma_hz=sigma,
                        signifikant=bool(abs(df) > signifikanz_faktor * sigma),
                        sigma_a_hz=float(sa[i]),
                        sigma_b_hz=float(sb[j]),
                        sigma_quelle_a=SIGMA_B1_FIT
                        if fit_a[i]
                        else _quelle_ohne_b1(q_a, i, float(sa[i])),
                        sigma_quelle_b=SIGMA_B1_FIT
                        if fit_b[j]
                        else _quelle_ohne_b1(q_b, j, float(sb[j])),
                        c_df_a=math.nan if fit_a[i] else float(c_a[i]),
                        c_df_b=math.nan if fit_b[j] else float(c_b[j]),
                    )
                )
    return Spitzenpaarung(
        paare=tuple(paare),
        ohne_partner_a=tuple(sorted(set(range(fa.shape[0])) - {p.index_a for p in paare})),
        ohne_partner_b=tuple(sorted(set(range(fb.shape[0])) - {p.index_b for p in paare})),
        df_tol_hz=float(df_tol_hz),
    )


@dataclass(frozen=True, kw_only=True, eq=False)
class FrfVergleich:
    """FRF-Vergleich je Punkt in einem Band (FG-03 4.3, Datenvertrag 6.2).

    Attributes
    ----------
    f_u_hz, f_o_hz : float
        Bandgrenzen.
    frac, pegel_db, diff_rel : numpy.ndarray
        ``(Z,)``; Einheiten 1, dB, 1.
    n_linien : numpy.ndarray
        Gemeinsame Linien je Punkt ``(Z,)``.
    hinweise : tuple of str
        Hinweise.
    """

    f_u_hz: float
    f_o_hz: float
    frac: FloatArray
    pegel_db: FloatArray
    diff_rel: FloatArray
    n_linien: IntArray
    hinweise: tuple[str, ...]


def vergleiche_frf(
    h_a: npt.ArrayLike,
    h_b: npt.ArrayLike,
    frequenz_hz: FloatArray,
    f_u_hz: float,
    f_o_hz: float,
    *,
    maske_a: npt.ArrayLike | None = None,
    maske_b: npt.ArrayLike | None = None,
    nan_a: npt.ArrayLike | None = None,
    nan_b: npt.ArrayLike | None = None,
    delta_f_hz: float | None = None,
    regel: Bandregel = "geschlossen",
    min_linien: int = 3,
) -> FrfVergleich:
    """``frac``, ``pegel_db`` und ``diff_rel`` je Zeile über ein Band (FG-03 4.3).

    Parameters
    ----------
    h_a, h_b : array_like
        FRF ``(Z, K)`` oder ``(K,)`` der zugeordneten Punkte von A und B.
    frequenz_hz : numpy.ndarray
        Gemeinsame Achse ``(K,)``.
    f_u_hz, f_o_hz : float
        Bandgrenzen (Bandregel FG-02 3.8, M10).
    maske_a, maske_b : array_like, optional
        Kohärenzmasken ``γ² >= γ²_min`` in der Form von ``h_a`` bzw. ``h_b``.
    nan_a, nan_b : array_like, optional
        Wo γ² = NaN ist (nicht prüfbar); nur für den Hinweis: fehlen Linien deshalb, nennt
        :data:`HINWEIS_WENIG_LINIEN` den Grund. Zahlen und Masken bleiben unverändert.
    min_linien : int
        Mindestzahl gemeinsamer Linien (3); darunter NaN mit Hinweis.
    """
    a = np.atleast_2d(np.asarray(h_a, dtype=np.complex128))
    b = np.atleast_2d(np.asarray(h_b, dtype=np.complex128))
    if a.shape != b.shape or a.shape[1] != frequenz_hz.shape[0]:
        raise ValueError(f"h_a {a.shape}, h_b {b.shape} passen nicht zur Achse")
    ma = np.ones(a.shape, dtype=bool) if maske_a is None else np.atleast_2d(maske_a)
    mb = np.ones(b.shape, dtype=bool) if maske_b is None else np.atleast_2d(maske_b)
    band, band_hinweise = band_linien(
        frequenz_hz, f_u_hz, f_o_hz, delta_f_hz=delta_f_hz, regel=regel
    )
    z = a.shape[0]
    frac = np.full(z, np.nan)
    pegel = np.full(z, np.nan)
    diff = np.full(z, np.nan)
    anzahl = np.zeros(z, dtype=np.int64)
    na = np.zeros(a.shape, dtype=bool) if nan_a is None else np.atleast_2d(nan_a)
    nb = np.zeros(b.shape, dtype=bool) if nan_b is None else np.atleast_2d(nan_b)
    nan_schuld = False
    hinweise: list[str] = list(band_hinweise)
    for i in range(z):
        m = band & ma[i] & mb[i] & np.isfinite(a[i]) & np.isfinite(b[i])
        anzahl[i] = int(np.count_nonzero(m))
        if anzahl[i] < min_linien:
            nan_schuld = nan_schuld or bool(np.any(band & (na[i] | nb[i])))
            continue
        ha = a[i, m]
        hb = b[i, m]
        ea = float(np.sum(np.abs(ha) ** 2))
        eb = float(np.sum(np.abs(hb) ** 2))
        if ea > 0 and eb > 0:
            frac[i] = abs(np.vdot(ha, hb)) ** 2 / (ea * eb)
            pegel[i] = 10.0 * math.log10(eb / ea)
        if ea > 0:
            diff[i] = float(np.linalg.norm(hb - ha) / math.sqrt(ea))
    if np.any(anzahl < min_linien):
        hinweise.append(
            HINWEIS_WENIG_LINIEN.format(n=min_linien)
            + (HINWEIS_WENIG_LINIEN_NAN if nan_schuld else "")
        )
    gefuellt = anzahl >= min_linien
    if np.any(gefuellt & (np.isnan(frac) | np.isnan(diff))):
        hinweise.append(HINWEIS_NULL_FRF)
    return FrfVergleich(
        f_u_hz=float(f_u_hz),
        f_o_hz=float(f_o_hz),
        frac=frac,
        pegel_db=pegel,
        diff_rel=diff,
        n_linien=anzahl,
        hinweise=tuple(dict.fromkeys(hinweise)),
    )


def achsen_gleich(
    f_a_hz: FloatArray, f_b_hz: FloatArray, delta_f_hz: float, rtol: float = 1e-6
) -> bool:
    r"""Gleiche Linien und :math:`|f^A_k - f^B_k| \le \mathrm{rtol}\cdot\Delta f` (wie P-06)."""
    return bool(
        f_a_hz.shape == f_b_hz.shape and np.all(np.abs(f_a_hz - f_b_hz) <= rtol * delta_f_hz)
    )


def amplituden(
    auswertung: Auswertung,
    paar: tuple[str, str],
    annahmen2: AnnahmenStufe2,
    *,
    quelle: Quelle = "cph",
    nur_1d: bool = False,
) -> tuple[ComplexArray, bool]:
    """Komplexe Amplituden ``(P, c, K)`` für MAC und Normalenbezug (FG-02 3.6, FG-03 4.4).

    Mit allen Komponenten X, Y, Z (Kreuzspektren zur Referenz des Paars) ist c = 3: CPH bzw.
    H1 (``quelle``) mit :math:`s_a s_b` und Konjugation, in das Geometrie-KS gedreht
    (:math:`D v`, M12). Sonst oder mit ``nur_1d`` ist c = 1: CPH bzw. H1 des Paars.

    Returns
    -------
    amplitude : numpy.ndarray
        ``(P, c, K)`` complex.
    ist_3d : bool
        ``True`` bei c = 3.
    """
    if quelle not in ("cph", "h1"):
        raise ValueError(f"unbekannte Quelle {quelle!r}")
    daten = auswertung.daten
    referenz = paar[1]
    if not nur_1d and all((k, referenz) in daten.cp for k in KOMPONENTEN_3D):
        felder = []
        for k in KOMPONENTEN_3D:
            pd = bereite_paar(daten, k, referenz, auswertung.annahmen)
            felder.append(berechne_frf(pd, auswertung.schwellen).h1 if quelle == "h1" else pd.cph)
        gedreht: ComplexArray = np.einsum("ij,pjk->pik", annahmen2.drehung, np.stack(felder, 1))
        return gedreht, True
    pa = auswertung.paare[paar]
    feld = pa.frf.h1 if quelle == "h1" else pa.paar.cph
    return feld[:, None, :], False


@dataclass(frozen=True, kw_only=True, eq=False)
class Drift:
    r"""Frequenzdrift innerhalb einer Messung (FG-03 4.5, Datenvertrag 6.2).

    Attributes
    ----------
    f_spitze_hz : float
        Stufe-1-Frequenz der ausgewählten Spitze.
    paar : str
        Datengrundlage (Paar und Auswahl).
    steigung_hz_h, sd_steigung_hz_h : float
        :math:`b_1` und :math:`\sigma_{b_1}` in Hz/h.
    achsenabschnitt_hz : float
        :math:`b_0` in Hz (bei :math:`t = 0`, erster Punkt).
    gesamt_hz, gesamt_rel : float
        :math:`b_1(t_\mathrm{max} - t_\mathrm{min})` in Hz und relativ zu :math:`b_0`.
    streuung_hz : float
        Standardabweichung um die Gerade in Hz.
    signifikant : bool
        ``drift_signifikant``.
    n_punkte : int
        Brauchbare Punkte.
    pruefbar : bool
        ``False`` bei weniger als ``drift_min_punkte`` Punkten oder gleicher Zeit.
    dauer_s : float
        :math:`t_\mathrm{max} - t_\mathrm{min}` in s.
    hinweise : tuple of str
        Hinweise.
    n_modell_passt_nicht : int
        Anzahl der verwendeten Punkte mit ``modell_passt_nicht`` (FG-03 4.5, K2-1).
    """

    f_spitze_hz: float
    paar: str
    steigung_hz_h: float
    sd_steigung_hz_h: float
    achsenabschnitt_hz: float
    gesamt_hz: float
    gesamt_rel: float
    streuung_hz: float
    signifikant: bool
    n_punkte: int
    pruefbar: bool
    dauer_s: float
    hinweise: tuple[str, ...]
    n_modell_passt_nicht: int = 0


def drift_regression(
    fr_hz: npt.ArrayLike,
    zeit_s: npt.ArrayLike,
    *,
    min_punkte: int = 10,
    faktor: float = 3.0,
    f_spitze_hz: float = math.nan,
    paar: str = "",
) -> Drift:
    r"""Lineare Regression :math:`f_r = b_0 + b_1 t` (FG-03 4.5).

    :math:`\sigma_{b_1} = s/\sqrt{\sum (t - \bar t)^2}` mit
    :math:`s^2 = \sum e_p^2/(N - 2)` aus der Streuung um die Gerade. Nicht endliche Werte
    entfallen. Die Zeit wird auf den ersten (frühesten) Punkt bezogen.
    """
    f = np.asarray(fr_hz, dtype=np.float64)
    t = np.asarray(zeit_s, dtype=np.float64)
    if f.shape != t.shape or f.ndim != 1:
        raise ValueError(f"fr_hz {f.shape} und zeit_s {t.shape} müssen (N,) sein")
    ok = np.isfinite(f) & np.isfinite(t)
    f = f[ok]
    t = t[ok]
    n = int(f.shape[0])
    nan = math.nan
    leer = Drift(
        f_spitze_hz=f_spitze_hz,
        paar=paar,
        steigung_hz_h=nan,
        sd_steigung_hz_h=nan,
        achsenabschnitt_hz=nan,
        gesamt_hz=nan,
        gesamt_rel=nan,
        streuung_hz=nan,
        signifikant=False,
        n_punkte=n,
        pruefbar=False,
        dauer_s=float(t.max() - t.min()) if n else nan,
        hinweise=(HINWEIS_DRIFT_WENIG.format(n=min_punkte),),
    )
    if n < min_punkte:
        return leer
    t = t - t.min()
    sxx = float(np.sum((t - t.mean()) ** 2))
    if not sxx > 0:
        return Drift(**{**leer.__dict__, "hinweise": (HINWEIS_DRIFT_ZEIT,)})
    matrix = np.column_stack([t, np.ones_like(t)])
    (b1, b0), *_ = np.linalg.lstsq(matrix, f, rcond=None)
    rest = f - (b0 + b1 * t)
    s = math.sqrt(float(rest @ rest) / (n - 2))
    sd_b1 = s / math.sqrt(sxx)
    dauer = float(t.max())
    return Drift(
        f_spitze_hz=f_spitze_hz,
        paar=paar,
        steigung_hz_h=float(b1) * 3600.0,
        sd_steigung_hz_h=sd_b1 * 3600.0,
        achsenabschnitt_hz=float(b0),
        gesamt_hz=float(b1) * dauer,
        gesamt_rel=float(b1) * dauer / float(b0),
        streuung_hz=s,
        signifikant=bool(abs(b1) > faktor * sd_b1),
        n_punkte=n,
        pruefbar=True,
        dauer_s=dauer,
        hinweise=(),
    )


def drift_aus(
    auswertung: Auswertung,
    zeit_s: npt.ArrayLike,
    f_spitze_hz: float,
    paar: tuple[str, str],
    *,
    antriebspunkt: bool = True,
    schwellen2: SchwellenStufe2 | None = None,
) -> tuple[Drift, ModenfitErgebnis]:
    r"""Drift einer Spitze über die Messzeit mit B-1 je Punkt (FG-03 4.5).

    Parameters
    ----------
    auswertung : Auswertung
        Stufe-1-Auswertung.
    zeit_s : array_like
        Zeit je Punkt ``(P,)`` in s (M15, nur Differenzen).
    f_spitze_hz : float
        Frequenz der Spitze; gewählt wird die nächste Stufe-1-Spitze des Paars.
    paar : tuple of str
        Datengrundlage, z. B. das Antriebspunkt-Paar ``("Ref2", "Ref1")``.
    antriebspunkt : bool
        ``True``: alle gültigen Punkte (das Paar misst an jedem Punkt dasselbe). ``False``:
        nur Punkte mit :math:`|H_1| \ge 0{,}3\max` an der Spitzenlinie.
    schwellen2 : SchwellenStufe2, optional
        Parameter; Punktausschluss nach :func:`drift_verwendbar`.

    Returns
    -------
    drift : Drift
    fit : ModenfitErgebnis
        B-1 an den verwendeten Punkten.

    Raises
    ------
    ValueError
        Bei falscher Länge von ``zeit_s`` oder ohne Stufe-1-Spitzen im Paar.
    """
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    t = np.asarray(zeit_s, dtype=np.float64)
    p_anzahl = auswertung.daten.anzahl_punkte
    if t.shape != (p_anzahl,):
        raise ValueError(f"zeit_s hat Form {t.shape}, erwartet ({p_anzahl},)")
    if paar not in auswertung.paare:
        raise KeyError(f"kein Kanalpaar {paar[0]}/{paar[1]} in der Auswertung")
    pa = auswertung.paare[paar]
    spitzen = pa.spitzen.spitzen
    if not spitzen:
        raise ValueError(f"keine Stufe-1-Spitzen im Paar {paar[0]}/{paar[1]}")
    i = int(np.argmin([abs(s.f_sp_hz - f_spitze_hz) for s in spitzen]))
    gueltig = pa.paar.gueltig
    if antriebspunkt:
        punkte = np.flatnonzero(gueltig)
        grundlage = f"{paar[0]}/{paar[1]} (Antriebspunkt-Paar, alle gültigen Punkte)"
    else:
        betrag = np.abs(pa.frf.h1[:, spitzen[i].k])
        grenze = schwellen2.drift_anteil * float(np.nanmax(np.where(gueltig, betrag, np.nan)))
        punkte = np.flatnonzero(gueltig & (betrag >= grenze))
        grundlage = f"{paar[0]}/{paar[1]} (|H1| >= {schwellen2.drift_anteil:g}·max)"
    fit = schaetze_daempfung(
        auswertung, paar, schwellen2=schwellen2, spitzen=[i], punkte=[int(p) for p in punkte]
    )
    gruppe = next(g for g in fit.gruppen if i in g.spitzen)
    drift = drift_aus_ergebnissen(
        fit.ergebnisse,
        gruppe.spitzen.index(i),
        t,
        schwellen2=schwellen2,
        f_spitze_hz=spitzen[i].f_sp_hz,
        paar=grundlage,
    )
    return drift, fit


def drift_verwendbar(e: ModenErgebnis, mode: int, schwellen2: SchwellenStufe2) -> bool:
    """Punktausschluss der Drift je gewählter Mode (FG-03 4.5, K2-1 Option A).

    Ausgeschlossen: Punkte ohne Fit; Kennzeichen der gewählten Mode aus
    ``drift_ausschluss`` (Voreinstellung ``ausserhalb_band``, ``unsicher``,
    ``moden_vertauscht``); ``nicht_konvergiert`` nur bei n = 1
    (``drift_nicht_konvergiert_einzelmode``). Nicht ausgeschlossen: ``modell_passt_nicht``,
    ``kohaerenz_niedrig``, ``kein_mobilitaetsbezug``.
    """
    if not e.gefittet:
        return False
    k = set(e.kennzeichen[mode])
    if k & set(schwellen2.drift_ausschluss):
        return False
    return not (
        schwellen2.drift_nicht_konvergiert_einzelmode and e.n_moden == 1 and NICHT_KONVERGIERT in k
    )


def drift_aus_ergebnissen(
    ergebnisse: Sequence[ModenErgebnis],
    mode: int,
    zeit_s: npt.ArrayLike,
    *,
    schwellen2: SchwellenStufe2 | None = None,
    f_spitze_hz: float = math.nan,
    paar: str = "",
) -> Drift:
    """Drift aus vorgegebenen B-1-Ergebnissen je Punkt (FG-03 4.5, RF-V6).

    Parameters
    ----------
    ergebnisse : sequence of ModenErgebnis
        Ergebnisse einer Gruppe je Punkt (``punkt`` indiziert ``zeit_s``).
    mode : int
        Index der gewählten Mode in der Gruppe.
    zeit_s : array_like
        Zeit je Punkt ``(P,)`` in s.
    """
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    t = np.asarray(zeit_s, dtype=np.float64)
    fr = np.full(t.shape[0], np.nan)
    n_mpn = 0
    for e in ergebnisse:
        if drift_verwendbar(e, mode, schwellen2):
            fr[e.punkt] = e.fr_hz[mode]
            n_mpn += MODELL_PASST_NICHT in e.kennzeichen[mode]
    drift = drift_regression(
        fr,
        t,
        min_punkte=schwellen2.drift_min_punkte,
        faktor=schwellen2.drift_faktor,
        f_spitze_hz=f_spitze_hz,
        paar=paar,
    )
    return dataclasses.replace(drift, n_modell_passt_nicht=n_mpn)


@dataclass(frozen=True, kw_only=True)
class SpitzenDaempfung:
    """B-1-Dämpfung einer Spitze einer Messung mit Fitband (R-055).

    Attributes
    ----------
    zeta : float
        Median von ζ der Spitze (Zusammenfassung B-1).
    band_u_hz, band_o_hz : float or None
        Fitband der Gruppe in Hz (Frequenz an ``k_von``/``k_bis`` der Frequenzachse dieser
        Messung); ``None``, wenn die Gruppe fehlt oder ein Index außerhalb der Achse liegt.
    """

    zeta: float
    band_u_hz: float | None
    band_o_hz: float | None


@dataclass(frozen=True, kw_only=True, eq=False)
class Vergleich:
    """B-5-Vergleich zweier Messungen (FG-03 4, Datenvertrag 6.2).

    Attributes
    ----------
    paar : tuple of str
        Kanalpaar.
    achsen_gleich : bool
        Gleiche Frequenzachsen (sonst nur Spitzenpaarung).
    zuordnung : Zuordnung
        Punktzuordnung.
    spitzen : Spitzenpaarung
        Spitzenpaare.
    frf : tuple of FrfVergleich
        Je Band (leer bei verschiedenen Achsen).
    mac : numpy.ndarray
        MAC je Spitzenpaar ``(N_paare,)``.
    mac_3d : bool
        MAC aus X, Y, Z (sonst 1D).
    auto_mac_a, auto_mac_b : numpy.ndarray
        Auto-MAC über die Spitzen je Messung auf **allen gültigen Punkten der Messung** mit
        endlichen Werten in allen Formen (sonst Hinweis). Das ist
        eine andere Punktmenge als beim Kreuz-MAC (``mac``: gemeinsame, zugeordnete Punkte);
        beide Größen sind bei verschiedenen Punktmengen nicht elementweise vergleichbar
        (FG-05 3.4). Auto-MAC auf der gemeinsamen Menge: :func:`kreuz_mac`.
    hinweise : tuple of str
        Hinweise.
    daempfung_a, daempfung_b : tuple of SpitzenDaempfung or None
        Je Spitzenpaar (gleiche Reihenfolge wie ``spitzen.paare``) ζ mit Fitband der Spitze
        in A bzw. B; ``None`` ohne B-1-Ergebnis der Spitze. Leer, wenn nicht gebildet.
    sha256_a, sha256_b : str or None
        SHA-256 der Messdateien von A und B (aus ``daten.herkunft``); ``None`` ohne Herkunft.
        Bindet den Vergleich an seine Auswertungen (Export Stufe 2 prüft das).
    delta_f_a_hz, delta_f_b_hz : float
        Δf der Messungen A und B in Hz (NaN, wenn der Vergleich von Hand gebaut wurde).
    annahmen_sha_a, annahmen_sha_b : str or None
        Fingerabdruck der Annahmenliste M1–M11 von A und B (:func:`annahmen_fingerabdruck`),
        mit der der Vergleich gerechnet wurde; ``None``, wenn von Hand gebaut.
    stufe2_sha : str or None
        Fingerabdruck von M12 und ``schwellen2`` (:func:`stufe2_fingerabdruck`).
    """

    paar: tuple[str, str]
    achsen_gleich: bool
    zuordnung: Zuordnung
    spitzen: Spitzenpaarung
    frf: tuple[FrfVergleich, ...]
    mac: FloatArray
    mac_3d: bool
    auto_mac_a: FloatArray
    auto_mac_b: FloatArray
    hinweise: tuple[str, ...]
    daempfung_a: tuple[SpitzenDaempfung | None, ...] = ()
    daempfung_b: tuple[SpitzenDaempfung | None, ...] = ()
    sha256_a: str | None = None
    sha256_b: str | None = None
    delta_f_a_hz: float = math.nan
    delta_f_b_hz: float = math.nan
    annahmen_sha_a: str | None = None
    annahmen_sha_b: str | None = None
    stufe2_sha: str | None = None


def _wert(x: object) -> str:
    """Kanonischer Text eines Werts (``repr``, locale-unabhängig).

    Zahlen werden vorher auf ``float`` gebracht (``np.float64(0.3)`` = ``0.3``, ``2`` = ``2.0``,
    ``-0.0`` = ``0.0``); Wahrheitswerte bleiben ``bool``.
    """
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return repr(x)
    if isinstance(x, int | float):
        return repr(float(x) + 0.0)  # + 0.0: aus -0.0 wird 0.0
    if isinstance(x, Sequence):
        return "(" + ",".join(_wert(v) for v in x) + ")"
    return repr(x)


def _feld_text(werte: dict[str, object]) -> str:
    return "\n".join(f"{k}={_wert(v)}" for k, v in sorted(werte.items()))


def annahmen_fingerabdruck(auswertung: Auswertung) -> str:
    """SHA-256 über die Annahmen M1–M11 und die Schwellen der Stufe 1 einer Auswertung.

    Erfasst (jeweils mit ``repr``, deterministisch und unabhängig von der Locale):

    - Nummer, Parameter, Wert (Anzeigetext) und Status aller Annahmen M1–M11
      (Fenster und W_RBW, Mittelungsart, Status „bestätigt“ usw.);
    - die Werte selbst: ``konjugieren``, ``k0``, ``w_rbw``, Skalierung, Bandregel, ``n_d`` **je
      Punkt**, Gültigkeit M6 **je Punkt**, Kanalvorzeichen (ein ausdrückliches ``+1`` gilt wie
      ein fehlender Eintrag), Toleranzen M11 und die Fenster der Dateiangaben;
    - alle Felder von :class:`~.annahmen.Schwellen` der Auswertung.

    Nicht erfasst (beschreibende Dateiangaben, ohne Wirkung auf den Vergleich): Hinweistexte,
    ``w_dat``, ``ueberlappung_prozent``, ``kohaerenz_abweichung``, ``achsprobe_text``,
    ``m_je_punkt`` und ``punktstatus`` der Dateiangaben sowie die Annahmen M12–M15 (siehe
    :func:`stufe2_fingerabdruck`).
    """
    a = auswertung.annahmen
    n = auswertung.daten.anzahl_punkte
    liste = "\n".join(
        f"{e.nr}|{e.parameter}|{'' if e.parameter == 'vorzeichen_kanal' else e.wert}|{e.status}"
        for e in auswertung.annahmen_liste
    )
    werte: dict[str, object] = {
        "konjugieren": a.konjugieren,
        "k0": a.k0,
        "w_rbw": a.w_rbw,
        "skalierung": a.skalierung,
        "bandregel": a.bandregel,
        "n_d": a.n_d_je_punkt(n).tolist(),
        "gueltig": a.gueltig_je_punkt(n).tolist(),
        "vorzeichen": sorted((k, int(v)) for k, v in a.vorzeichen_kanal.items() if int(v) != 1),
        "toleranzen": sorted(dataclasses.asdict(a.toleranzen).items()),
        "fenster": []
        if a.datei is None
        else sorted((k, sorted(dataclasses.asdict(f).items())) for k, f in a.datei.fenster.items()),
        "schwellen": sorted(dataclasses.asdict(auswertung.schwellen).items()),
    }
    text = liste + "\n" + _feld_text(werte)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stufe2_fingerabdruck(annahmen2: AnnahmenStufe2, schwellen2: SchwellenStufe2) -> str:
    """SHA-256 über M12 (Drehung der Komponenten, Status) und alle Felder von ``schwellen2``.

    Das sind die Größen, mit denen :func:`vergleiche_messungen` rechnet. M13 bis M15 (Bezugs-
    richtung, Indexbasis der Elemente, Zeitstempelfeld) gehen nicht in den Vergleich ein und
    sind **nicht** erfasst.
    """
    werte: dict[str, object] = {
        "M12": annahmen2.drehung_komponenten,
        "M12_status": annahmen2.status_von("M12"),
        "schwellen2": sorted(dataclasses.asdict(schwellen2).items()),
    }
    return hashlib.sha256(_feld_text(werte).encode("utf-8")).hexdigest()


def phasenkonvention_gleich(
    annahmen_a: Annahmen, annahmen_b: Annahmen, antwortkanaele: Sequence[str]
) -> bool:
    r"""Gleiche Phasenkonvention für den MAC (FG-05 3.2 Nr. 6, 3.4, N7).

    Gleich sind die Konjugation :math:`\mathcal C` (M1) und das Vorzeichen :math:`s_c` (M8)
    der **Antwortkanäle**. Ein Vorzeichen des Referenzkanals wirkt nur als globaler Faktor und
    ist für den MAC folgenlos (Eigenschaft 2), wird daher nicht verglichen.
    """
    if annahmen_a.konjugieren != annahmen_b.konjugieren:
        return False
    return all(
        annahmen_a.vorzeichen_kanal.get(k, 1) == annahmen_b.vorzeichen_kanal.get(k, 1)
        for k in antwortkanaele
    )


def _b1_werte(
    b1: ModenfitErgebnis | None, anzahl: int, f_sp: Sequence[float]
) -> tuple[FloatArray, FloatArray, FloatArray]:
    f = np.asarray(f_sp, dtype=np.float64)
    sd = np.full(anzahl, np.nan)
    zeta = np.full(anzahl, np.nan)
    if b1 is not None:
        je_spitze: dict[int, Zusammenfassung] = {z.spitze: z for z in b1.zusammenfassung}
        for i, z in je_spitze.items():
            if i < anzahl and math.isfinite(z.fr_median_hz):
                f[i] = z.fr_median_hz
                sd[i] = z.sd_fr_median_hz
                zeta[i] = z.zeta_median
    return f, sd, zeta


def _spitzen_daempfung(
    b1: ModenfitErgebnis | None, frequenz_hz: FloatArray, spitzen: Sequence[int]
) -> tuple[SpitzenDaempfung | None, ...]:
    """ζ (Median der Zusammenfassung) mit Fitband der Gruppe je Spitze.

    Wie :func:`_b1_werte` zählen nur Spitzen mit endlichem ``fr_median_hz``; das Fitband ist
    das der Gruppe der Spitze (``k_von``/``k_bis`` auf der Achse ``frequenz_hz``).
    """
    if b1 is None:
        return tuple(None for _ in spitzen)
    je_spitze = {z.spitze: z for z in b1.zusammenfassung}
    gruppen = {g.nummer: g for g in b1.gruppen}
    aus: list[SpitzenDaempfung | None] = []
    for i in spitzen:
        z = je_spitze.get(i)
        if z is None or not math.isfinite(z.fr_median_hz):
            aus.append(None)
            continue
        g = gruppen.get(z.gruppe)
        u, o = fitband_hz(frequenz_hz, g) if g is not None else (None, None)
        aus.append(SpitzenDaempfung(zeta=z.zeta_median, band_u_hz=u, band_o_hz=o))
    return tuple(aus)


def vergleiche_messungen(
    a: Auswertung,
    b: Auswertung,
    paar: tuple[str, str],
    *,
    baender: Sequence[tuple[float, float]] = (),
    b1_a: ModenfitErgebnis | None = None,
    b1_b: ModenfitErgebnis | None = None,
    passpunkte: Sequence[tuple[int, int]] | None = None,
    passpunkt_art: PasspunktArt = "label",
    annahmen2: AnnahmenStufe2 | None = None,
    schwellen2: SchwellenStufe2 | None = None,
    quelle: Quelle = "cph",
) -> Vergleich:
    """Vergleicht zwei Stufe-1-Auswertungen A (Bezug) und B (FG-03 4.1 bis 4.4).

    Parameters
    ----------
    a, b : Auswertung
        Stufe-1-Auswertungen mit dem Kanalpaar ``paar``.
    paar : tuple of str
        Kanalpaar.
    baender : sequence of tuple of float
        Bänder des FRF-Vergleichs in Hz.
    b1_a, b1_b : ModenfitErgebnis, optional
        B-1-Ergebnisse des Paars; dann Spitzenpaarung mit B-1-Medianen, Δζ und
        Fit-Standardabweichungen (Median über die verwendeten Punkte).
    passpunkte, passpunkt_art
        Passpunkte für die starre Transformation (4.1).
    annahmen2 : AnnahmenStufe2, optional
        M12 (Drehung der Komponenten in das Geometrie-KS).
    schwellen2 : SchwellenStufe2, optional
        Zuordnungsvariante, Toleranzen.
    quelle : {"cph", "h1"}
        Amplituden der MAC-Formen (wie die Schwingform, FG-02 3.6).

    Notes
    -----
    Ungültige Punkte (M6) gehen weder in den FRF-Vergleich noch in MAC und Auto-MAC ein
    (Hinweis); die Zuordnung selbst listet alle Punkte.

    Raises
    ------
    KeyError
        Wenn das Paar in A oder B fehlt.
    """
    annahmen2 = annahmen2 if annahmen2 is not None else AnnahmenStufe2()
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    for name, aw in (("A", a), ("B", b)):
        if paar not in aw.paare:
            raise KeyError(f"kein Kanalpaar {paar[0]}/{paar[1]} in {name}")
    pa_a = a.paare[paar]
    pa_b = b.paare[paar]
    df = a.daten.delta_f_hz
    hinweise: list[str] = [HINWEIS_MAC_SCHWELLE]
    zuordnung = ordne_punkte(
        a.daten.punkte,
        b.daten.punkte,
        variante=schwellen2.zuordnung,
        passpunkte=passpunkte,
        passpunkt_art=passpunkt_art,
        schwellen2=schwellen2,
    )
    sp_a = pa_a.spitzen.spitzen
    sp_b = pa_b.spitzen.spitzen
    fa, sda, za = _b1_werte(b1_a, len(sp_a), [s.f_sp_hz for s in sp_a])
    fb, sdb, zb = _b1_werte(b1_b, len(sp_b), [s.f_sp_hz for s in sp_b])
    sigma_a_ohne = sigma_ohne_b1_detail(sp_a, df, schwellen2)
    sigma_b_ohne = sigma_ohne_b1_detail(sp_b, b.daten.delta_f_hz, schwellen2)
    paarung = paare_spitzen(
        fa,
        fb,
        schwellen2.df_tol_faktor * max(df, b.daten.delta_f_hz),  # FG-05 N1: größeres Δf
        sd_a_hz=sda,
        sd_b_hz=sdb,
        zeta_a=za,
        zeta_b=zb,
        sigma_ohne_b1_hz=sigma_a_ohne[0],
        sigma_ohne_b1_b_hz=sigma_b_ohne[0],
        c_df_ohne_b1_a=sigma_a_ohne[1],
        c_df_ohne_b1_b=sigma_b_ohne[1],
        quelle_ohne_b1_a=sigma_a_ohne[2],
        quelle_ohne_b1_b=sigma_b_ohne[2],
        signifikanz_faktor=schwellen2.signifikanz_faktor,
    )
    gleich = achsen_gleich(a.daten.frequenz_hz, b.daten.frequenz_hz, df, schwellen2.achse_rtol)
    frf: list[FrfVergleich] = []
    mac_werte = np.full(len(paarung.paare), np.nan)
    amp_a, ist_3d = amplituden(a, paar, annahmen2, quelle=quelle)
    amp_b, ist_3d_b = amplituden(b, paar, annahmen2, quelle=quelle)
    mac_3d = ist_3d and ist_3d_b
    if not mac_3d:
        hinweise.append(HINWEIS_MAC_1D)
        amp_a, _ = amplituden(a, paar, annahmen2, quelle=quelle, nur_1d=True)
        amp_b, _ = amplituden(b, paar, annahmen2, quelle=quelle, nur_1d=True)
    else:
        amp_b = np.einsum("pjk,ji->pik", amp_b, zuordnung.drehung)  # R^T v_B
    phase = a.daten.phase_gueltig and b.daten.phase_gueltig
    g_a = pa_a.paar.gueltig
    g_b = pa_b.paar.gueltig
    beide = g_a[zuordnung.index_a] & g_b[zuordnung.index_b]
    paare_ungueltig = int(np.count_nonzero(~beide))
    n_a = int(np.count_nonzero(~g_a))
    n_b = int(np.count_nonzero(~g_b))
    if paare_ungueltig or n_a or n_b:
        hinweise.append(HINWEIS_UNGUELTIG.format(paare=paare_ungueltig, n_a=n_a, n_b=n_b))
    ia, ib = zuordnung.index_a[beide], zuordnung.index_b[beide]
    if not gleich:
        hinweise.append(HINWEIS_ACHSEN)
    else:
        for f_u, f_o in baender:
            frf.append(
                vergleiche_frf(
                    pa_a.frf.h1[ia],
                    pa_b.frf.h1[ib],
                    a.daten.frequenz_hz,
                    f_u,
                    f_o,
                    maske_a=pa_a.frf.kohaerenz_ok[ia],
                    maske_b=pa_b.frf.kohaerenz_ok[ib],
                    nan_a=np.isnan(pa_a.frf.kohaerenz[ia]),
                    nan_b=np.isnan(pa_b.frf.kohaerenz[ib]),
                    delta_f_hz=df,
                    regel=a.annahmen.bandregel,
                    min_linien=schwellen2.frac_min_linien,
                )
            )
    # MAC (FG-05 N5: auch bei verschiedenen Achsen, je Messung an der eigenen Spitzenlinie)
    if not phase:
        hinweise.append(HINWEIS_OHNE_PHASE)
    elif not phasenkonvention_gleich(a.annahmen, b.annahmen, (paar[0], *KOMPONENTEN_3D)):
        hinweise.append(HINWEIS_PHASENKONVENTION)  # N7: fail-closed
    elif zuordnung.index_a.size and paarung.paare:
        km = kreuz_mac_zugeordnet(
            [amp_a[:, :, sp_a[p.index_a].k] for p in paarung.paare],
            [amp_b[:, :, sp_b[p.index_b].k] for p in paarung.paare],
            zuordnung.index_a,
            zuordnung.index_b,
            gueltig_a=g_a,
            gueltig_b=g_b,
        )
        mac_werte = np.diag(km.matrix).copy()
        hinweise.extend(km.hinweise)
    if zuordnung.index_a.size == 0:
        hinweise.append(HINWEIS_KEINE_ZUORDNUNG)
    if phase:
        auto_a, aus_a = _auto_mac_endlich([amp_a[g_a, :, s.k] for s in sp_a])
        auto_b, aus_b = _auto_mac_endlich([amp_b[g_b, :, s.k] for s in sp_b])
        for seite, anzahl in (("A", aus_a), ("B", aus_b)):
            if anzahl:
                hinweise.append(HINWEIS_AUTO_MAC.format(seite=seite, n=anzahl))
    else:
        auto_a = np.full((len(sp_a), len(sp_a)), np.nan)
        auto_b = np.full((len(sp_b), len(sp_b)), np.nan)
    return Vergleich(
        paar=paar,
        achsen_gleich=gleich,
        zuordnung=zuordnung,
        spitzen=paarung,
        frf=tuple(frf),
        mac=mac_werte,
        mac_3d=mac_3d,
        auto_mac_a=auto_a,
        auto_mac_b=auto_b,
        hinweise=tuple(dict.fromkeys(hinweise)),
        daempfung_a=_spitzen_daempfung(
            b1_a, a.daten.frequenz_hz, [p.index_a for p in paarung.paare]
        ),
        daempfung_b=_spitzen_daempfung(
            b1_b, b.daten.frequenz_hz, [p.index_b for p in paarung.paare]
        ),
        sha256_a=None if a.daten.herkunft is None else a.daten.herkunft.sha256,
        sha256_b=None if b.daten.herkunft is None else b.daten.herkunft.sha256,
        delta_f_a_hz=float(a.daten.delta_f_hz),
        delta_f_b_hz=float(b.daten.delta_f_hz),
        annahmen_sha_a=annahmen_fingerabdruck(a),
        annahmen_sha_b=annahmen_fingerabdruck(b),
        stufe2_sha=stufe2_fingerabdruck(annahmen2, schwellen2),
    )
