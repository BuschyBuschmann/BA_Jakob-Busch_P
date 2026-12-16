r"""R-056: Spektren, H1, H2 und γ² aus Zeitdaten-Blöcken (FG-07 3, reine Arrayfunktionen).

Konventionen (FG-02 2.1-2.3, FG-07 2): Zeitabhängigkeit :math:`e^{+i\omega t}`, einseitige,
auf den Spitzenwert skalierte Spektren, :math:`\mathrm{CP}_{ab} = \langle \hat A \hat B^*\rangle`
(a = Antwort, b = Referenz), Linien :math:`k = 1 \dots K` mit :math:`f_k = k f_s/N`, ohne DC
und ohne Nyquist-Linie (:math:`2K < N`). Die Zeitdaten liegen bereits in physikalischen
Einheiten vor (FG-07 Z2); Phase positiv heißt: Antwort eilt der Referenz voraus.

Block-Spektrum (FG-07 3.1)
:math:`\hat X_k = \frac{2}{\sum_n w_n}\sum_n w_n x_n e^{-i 2\pi k n/N}`.
Gemittelt wird gleichgewichtet über die Blöcke, Überlappung 0 (FG-07 3.2, Annahme Z1):
:math:`\mathrm{AP}_a=\langle|\hat A|^2\rangle`, :math:`H_1=\mathrm{CP}_{ab}/\mathrm{AP}_b`,
:math:`H_2=\mathrm{AP}_a/\mathrm{CP}_{ab}^*`,
:math:`\gamma^2=|\mathrm{CP}_{ab}|^2/(\mathrm{AP}_a\mathrm{AP}_b)`. Es gilt exakt
:math:`|H_1|/|H_2|=\gamma^2` (FG-07 3.2).

Randfälle (FG-07 3.5): ein Block (:math:`n_d=1`) ergibt :math:`\gamma^2` = NaN (die Größe wäre
identisch 1 ohne Aussage); :math:`\mathrm{AP}_b=0` ergibt :math:`H_1` und :math:`\gamma^2` =
NaN, :math:`\mathrm{CP}=0` ergibt :math:`H_2` = NaN, nie eine Division durch 0. Nicht endliche
Werte, ungleiche Blocklängen oder :math:`2K \ge N` sind ein ``ValueError``.

Der PSV-Vergleich (:func:`vergleiche_mit_psv`) gibt Abweichungen nur aus, ohne Schwelle
(O8 geschlossen, FG-07 3.3).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from .daten import ComplexArray, FloatArray

__all__ = [
    "FENSTER",
    "NENNER_FLOOR_REL",
    "Abweichung",
    "GemittelteSpektren",
    "PsvVergleich",
    "block_spektren",
    "frequenzachse_hz",
    "gemittelte_spektren",
    "vergleiche_mit_psv",
]

#: Zulässige Fenster: Rechteck und periodisches Hann-Fenster :math:`0{,}5-0{,}5\cos(2\pi n/N)`.
FENSTER = ("rechteck", "hann")

#: Untergrenze des Nenners der relativen Abweichung als Anteil von :math:`\max|G^\mathrm{PSV}|`
#: (FG-07 3.3, FG-02 §8-Prinzip).
NENNER_FLOOR_REL = 1e-6


def frequenzachse_hz(n_punkte: int, n_linien: int, abtastfrequenz_hz: float) -> FloatArray:
    r"""Frequenzachse :math:`f_k = k f_s/N` der Linien :math:`k=1 \dots K` in Hz.

    Parameters
    ----------
    n_punkte:
        Blocklänge :math:`N` (Abtastwerte je Block).
    n_linien:
        Linienzahl :math:`K` (ohne DC), :math:`1 \le K` und :math:`2K < N`.
    abtastfrequenz_hz:
        Abtastfrequenz :math:`f_s` in Hz (> 0, endlich).
    """
    _pruefe_achse(n_punkte, n_linien, abtastfrequenz_hz)
    df_hz = abtastfrequenz_hz / n_punkte
    return np.arange(1, n_linien + 1, dtype=np.float64) * df_hz


def _pruefe_achse(n_punkte: int, n_linien: int, abtastfrequenz_hz: float) -> None:
    if not (math.isfinite(abtastfrequenz_hz) and abtastfrequenz_hz > 0.0):
        raise ValueError(f"Abtastfrequenz muss endlich und > 0 sein, ist {abtastfrequenz_hz!r}")
    if n_linien < 1 or 2 * n_linien >= n_punkte:
        raise ValueError(
            f"Linienzahl K={n_linien} muss 1 <= K und 2K < N={n_punkte} erfüllen "
            "(weder DC noch Nyquist-Linie)"
        )


def _fenster(name: str, n_punkte: int) -> FloatArray:
    if name == "rechteck":
        return np.ones(n_punkte, dtype=np.float64)
    if name == "hann":
        n = np.arange(n_punkte, dtype=np.float64)
        return np.asarray(0.5 - 0.5 * np.cos(2.0 * np.pi * n / n_punkte), dtype=np.float64)
    raise ValueError(f"unbekanntes Fenster {name!r}, erlaubt: {FENSTER}")


def _pruefe_bloecke(bloecke: npt.ArrayLike, name: str) -> FloatArray:
    x = np.asarray(bloecke, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 1 or x.shape[1] < 3:
        raise ValueError(f"{name}: erwartet (n_bloecke >= 1, N >= 3), erhalten {x.shape}")
    if not np.all(np.isfinite(x)):
        raise ValueError(f"{name}: enthält nicht endliche Werte (NaN/Inf)")
    return x


def block_spektren(
    bloecke: npt.ArrayLike, *, n_linien: int, fenster: str = "rechteck"
) -> ComplexArray:
    r"""Einseitige Block-Spektren :math:`\hat X^{(b)}_k` (Spitzenwert, FG-07 3.1).

    Parameters
    ----------
    bloecke:
        Reelle Zeitdaten ``(n_bloecke, N)`` in physikalischer Einheit ``U`` (z. B. m/s² oder N).
    n_linien:
        Linienzahl :math:`K` (:math:`2K < N`).
    fenster:
        ``"rechteck"`` oder ``"hann"`` (periodisch).

    Returns
    -------
    numpy.ndarray
        ``(n_bloecke, K)`` komplex in ``U``; ein Sinus :math:`A\cos(2\pi k_0 n/N+\varphi)`
        auf Linie :math:`k_0` ergibt :math:`A e^{i\varphi}`.
    """
    x = _pruefe_bloecke(bloecke, "bloecke")
    n_punkte = x.shape[1]
    if n_linien < 1 or 2 * n_linien >= n_punkte:
        raise ValueError(
            f"Linienzahl K={n_linien} muss 1 <= K und 2K < N={n_punkte} erfüllen "
            "(weder DC noch Nyquist-Linie)"
        )
    w = _fenster(fenster, n_punkte)
    spektrum = np.fft.fft(x * w, axis=1)[:, 1 : n_linien + 1]
    return np.asarray(2.0 / w.sum() * spektrum, dtype=np.complex128)


@dataclass(frozen=True, kw_only=True)
class GemittelteSpektren:
    """Gleichgewichtet gemittelte Größen über ``n_bloecke`` Blöcke (FG-07 3.2).

    ``ap_antwort``/``ap_referenz`` in ``U_a²``/``U_b²``, ``cp`` in ``U_a·U_b``, ``h1``/``h2`` in
    ``U_a/U_b``, ``gamma2`` dimensionslos in [0, 1]; ``frequenz_hz`` in Hz.
    """

    frequenz_hz: FloatArray
    ap_antwort: FloatArray
    ap_referenz: FloatArray
    cp: ComplexArray
    h1: ComplexArray
    h2: ComplexArray
    gamma2: FloatArray
    n_bloecke: int
    fenster: str
    hinweise: tuple[str, ...] = field(default_factory=tuple)


def gemittelte_spektren(
    antwort: npt.ArrayLike,
    referenz: npt.ArrayLike,
    *,
    abtastfrequenz_hz: float,
    n_linien: int,
    fenster: str = "rechteck",
) -> GemittelteSpektren:
    """AP, CP, H1, H2 und γ² aus Antwort- und Referenz-Blöcken (FG-07 3.2).

    Parameters
    ----------
    antwort, referenz:
        Reelle Zeitdaten ``(n_bloecke, N)`` in physikalischen Einheiten, gleiche Form.
    abtastfrequenz_hz:
        Abtastfrequenz :math:`f_s` in Hz.
    n_linien:
        Linienzahl :math:`K`.
    fenster:
        ``"rechteck"`` oder ``"hann"``.

    Raises
    ------
    ValueError
        Ungleiche Formen, nicht endliche Werte, ungültige Achse oder unbekanntes Fenster.
    """
    a = _pruefe_bloecke(antwort, "antwort")
    b = _pruefe_bloecke(referenz, "referenz")
    if a.shape != b.shape:
        raise ValueError(f"antwort {a.shape} und referenz {b.shape} haben verschiedene Formen")
    frequenz_hz = frequenzachse_hz(a.shape[1], n_linien, abtastfrequenz_hz)
    spek_a = block_spektren(a, n_linien=n_linien, fenster=fenster)
    spek_b = block_spektren(b, n_linien=n_linien, fenster=fenster)
    ap_a = np.mean(np.abs(spek_a) ** 2, axis=0)
    ap_b = np.mean(np.abs(spek_b) ** 2, axis=0)
    cp = np.mean(spek_a * np.conj(spek_b), axis=0)
    n_bloecke = a.shape[0]

    h1 = np.full(n_linien, np.nan + 0j, dtype=np.complex128)
    h2 = np.full(n_linien, np.nan + 0j, dtype=np.complex128)
    gamma2 = np.full(n_linien, np.nan, dtype=np.float64)
    ok_h1 = ap_b > 0.0
    ok_h2 = np.abs(cp) > 0.0
    ok_g = (ap_a * ap_b) > 0.0
    h1[ok_h1] = cp[ok_h1] / ap_b[ok_h1]
    h2[ok_h2] = ap_a[ok_h2] / np.conj(cp[ok_h2])
    if n_bloecke >= 2:
        gamma2[ok_g] = np.abs(cp[ok_g]) ** 2 / (ap_a[ok_g] * ap_b[ok_g])
        hinweise: tuple[str, ...] = ()
    else:
        hinweise = ("ein Block: γ² ohne Aussage (NaN)",)
    return GemittelteSpektren(
        frequenz_hz=frequenz_hz,
        ap_antwort=np.asarray(ap_a, dtype=np.float64),
        ap_referenz=np.asarray(ap_b, dtype=np.float64),
        cp=np.asarray(cp, dtype=np.complex128),
        h1=h1,
        h2=h2,
        gamma2=gamma2,
        n_bloecke=n_bloecke,
        fenster=fenster,
        hinweise=hinweise,
    )


@dataclass(frozen=True, kw_only=True)
class Abweichung:
    r"""Abweichung einer Größe gegen PSV (nur Ausgabe, keine Schwelle).

    ``index_max`` ist der **0-basierte** Arrayindex der größten Abweichung, ``linie_k_max`` die
    zugehörige Linienzahl :math:`k` = ``index_max + 1`` mit :math:`f_k = k\,\Delta f`
    (Konvention der Linien :math:`k=1 \dots K`).
    """

    name: str
    max_relativ: float
    index_max: int
    linie_k_max: int
    frequenz_max_hz: float
    median_relativ: float


@dataclass(frozen=True, kw_only=True)
class PsvVergleich:
    """Ergebnis von :func:`vergleiche_mit_psv`; ``bestanden`` gibt es bewusst nicht (O8)."""

    abweichungen: tuple[Abweichung, ...]
    einstellungen_eigen: Mapping[str, str]
    einstellungen_psv: Mapping[str, str]


def vergleiche_mit_psv(
    frequenz_hz: npt.ArrayLike,
    eigen: Mapping[str, npt.ArrayLike],
    psv: Mapping[str, npt.ArrayLike],
    *,
    einstellungen_eigen: Mapping[str, str],
    einstellungen_psv: Mapping[str, str],
) -> PsvVergleich:
    r"""Relative Abweichung je Größe gegen PSV (FG-07 3.3).

    :math:`|G^\mathrm{eig}-G^\mathrm{PSV}|/\max(|G^\mathrm{PSV}|, 10^{-6}\max|G^\mathrm{PSV}|)`,
    komplexe Größen über den Betrag der Differenz. Ausgegeben werden Maximum samt Linie und
    Frequenz, der Median sowie beide Einstellungssätze (Fenster, Mittelung, :math:`n_d`,
    Signal Enhancement). Eine Schwelle gibt es nicht (O8).

    Raises
    ------
    ValueError
        Verschiedene Größennamen oder Formen, nicht endliche Werte oder eine PSV-Größe, die
        überall 0 ist (Nenner nicht definiert).
    """
    f = np.asarray(frequenz_hz, dtype=np.float64)
    if f.ndim != 1 or f.size == 0 or not np.all(np.isfinite(f)):
        raise ValueError("frequenz_hz muss ein nichtleeres endliches 1D-Array sein")
    if set(eigen) != set(psv) or not eigen:
        raise ValueError("eigen und psv müssen dieselben, nichtleeren Größennamen enthalten")
    ergebnis: list[Abweichung] = []
    for name in sorted(eigen):
        g_eig = np.asarray(eigen[name])
        g_psv = np.asarray(psv[name])
        if g_eig.shape != f.shape or g_psv.shape != f.shape:
            raise ValueError(f"{name}: Form {g_eig.shape}/{g_psv.shape} passt nicht zu {f.shape}")
        if not (np.all(np.isfinite(g_eig)) and np.all(np.isfinite(g_psv))):
            raise ValueError(f"{name}: enthält nicht endliche Werte (NaN/Inf)")
        betrag_psv = np.abs(g_psv)
        spitze = float(np.max(betrag_psv))
        if spitze == 0.0:
            raise ValueError(f"{name}: PSV-Größe ist überall 0, relative Abweichung undefiniert")
        nenner = np.maximum(betrag_psv, NENNER_FLOOR_REL * spitze)
        rel = np.abs(g_eig - g_psv) / nenner
        k_max = int(np.argmax(rel))
        ergebnis.append(
            Abweichung(
                name=name,
                max_relativ=float(rel[k_max]),
                index_max=k_max,
                linie_k_max=k_max + 1,
                frequenz_max_hz=float(f[k_max]),
                median_relativ=float(np.median(rel)),
            )
        )
    return PsvVergleich(
        abweichungen=tuple(ergebnis),
        einstellungen_eigen=dict(einstellungen_eigen),
        einstellungen_psv=dict(einstellungen_psv),
    )
