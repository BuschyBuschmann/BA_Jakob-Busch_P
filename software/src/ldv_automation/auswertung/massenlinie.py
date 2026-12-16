r"""R-057: Masse aus der Massenlinie des Impedanzkopfs (FG-07 4, reine Arrayfunktionen).

Starrer Körper am Antriebspunkt: :math:`H_{aF}=\hat a/\hat F=1/m` (Akzeleranz, H1 des Paares
Ref2/Ref1, reell, positiv, frequenzunabhängig). Schätzer (FG-07 4.2)

.. math:: \hat m = \Big(\tfrac1L\sum_{k\in\mathcal K}|H_{1,k}|\Big)^{-1}\ [\mathrm{kg}],

:math:`\mathcal K` = Linien mit :math:`f_k\in[f_u,f_o]` und
:math:`\gamma^2_k\ge\gamma^2_\mathrm{min}`
(Standard 0,9). Das Band ist Pflichtangabe und steht im Ergebnis; die Kohärenzmaske wird nie
weggelassen. Der Betrag macht :math:`\hat m` unabhängig von der Polarität Ref1/Ref2.

Zusatzausgaben (nur ausgegeben, keine Schwellen): Phase von :math:`H_1` im Band, Flachheit
:math:`s=\max|H_1|/\min|H_1|-1`, Klammer :math:`[1/\overline{|H_2|},\,1/\overline{|H_1|}]`,
mittleres :math:`\gamma^2`, :math:`L` und (nur Rechteckfenster mit bekannter Blockzahl)
:math:`\varepsilon_m=\varepsilon_\mathrm{Linie}/\sqrt L` mit
:math:`\varepsilon_\mathrm{Linie}=\sqrt{1-\gamma^2}/(\sqrt{\gamma^2}\sqrt{2 n_d})` (FG-02 3.4).
Der Vergleich mit der gewogenen Masse gibt :math:`\Delta m` und :math:`\delta` aus, ohne
Grenzwert (O8). Hat das Band keine gültige Linie (:math:`L=0`), ist die Masse NaN mit Hinweis.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

__all__ = [
    "BAND_TOL_HZ",
    "GAMMA2_MIN_STANDARD",
    "METHODE",
    "MassenSchaetzung",
    "schaetze_masse",
    "zufallsfehler_linie",
]

#: Kohärenzschwelle der Linienauswahl (FG-02 3.5, FG-07 4.2).
GAMMA2_MIN_STANDARD = 0.9

#: Kennung der Methode im Ergebnis (FG-07 4.4).
METHODE = "H1-Massenlinie"

#: Toleranz der Bandgrenzen in Hz gegen Rundung der Frequenzachse (Prüfskript FG-07).
BAND_TOL_HZ = 1e-9

#: Rundungstoleranz für γ² > 1 bzw. < 0 (Quotient aus gemittelten Größen, Rundungsniveau ~1e-16);
#: darüber ist die Eingabe fehlerhaft (ValueError), darunter wird auf [0, 1] begrenzt.
GAMMA2_TOL = 1e-9

#: Zulässige Fensterangaben für den Zufallsfehler (nur Rechteck liefert ε_m).
FENSTER_ERLAUBT = ("rechteck", "hann")

#: Untergrenze des Phasorbetrags des Linienmittels, darunter ist die Mittelphase nicht bestimmt.
PHASOR_MIN = 1e-12


def zufallsfehler_linie(gamma2: float, n_bloecke: int) -> float:
    r"""Relativer Zufallsfehler von :math:`|H_1|` je Linie (FG-02 3.4).

    :math:`\varepsilon=\sqrt{1-\gamma^2}/(\sqrt{\gamma^2}\sqrt{2n_d})`, gilt nur für
    unabhängige Blöcke (Überlappung 0).
    """
    if not (math.isfinite(gamma2) and 0.0 < gamma2 <= 1.0):
        raise ValueError(f"gamma2 muss in (0, 1] liegen, ist {gamma2!r}")
    if n_bloecke < 1:
        raise ValueError(f"n_bloecke muss >= 1 sein, ist {n_bloecke}")
    return math.sqrt(1.0 - gamma2) / (math.sqrt(gamma2) * math.sqrt(2.0 * n_bloecke))


@dataclass(frozen=True, kw_only=True)
class MassenSchaetzung:
    """Ergebnis der Massenschätzung, Band und Methode stehen neben dem Wert (FG-07 10).

    Massen in kg; Phasen in rad (positiv = Ref2 eilt Ref1 voraus); ``None`` = nicht ermittelbar
    bzw. nicht anwendbar (Anzeige „–“).

    ``n_linien`` (= L) Linien gehen in die Schätzung ein, von ``n_linien_band`` Linien im Band;
    ``n_ausgeschlossen`` = ``n_linien_band - n_linien`` Linien fielen wegen γ² < ``gamma2_min``
    oder γ² = NaN heraus („L von M Linien“). ``phase_mittel_rad`` ist die Phase des Mittels der
    Einheitsphasoren (Wertebereich (-π, π]); ``phase_rel_min_rad`` und ``phase_rel_max_rad`` sind
    kleinste und größte Linienphase **relativ dazu**, jeweils in (-π, π]. Die Spanne ist damit
    auch bei Polarität nahe ±π klein (kein Umklappen); NaN, wenn eine Linie Betrag 0 hat oder
    das Phasorenmittel verschwindet.
    """

    masse_kg: float
    band_hz: tuple[float, float]
    n_linien: int
    n_linien_band: int
    n_ausgeschlossen: int
    gamma2_min: float
    gamma2_mittel: float
    phase_mittel_rad: float
    phase_rel_min_rad: float
    phase_rel_max_rad: float
    flachheit: float
    masse_h2_kg: float | None
    zufallsfehler_rel: float | None
    gewogene_masse_kg: float | None
    delta_kg: float | None
    delta_rel: float | None
    methode: str = METHODE
    hinweise: tuple[str, ...] = field(default_factory=tuple)


def schaetze_masse(
    frequenz_hz: npt.ArrayLike,
    h1: npt.ArrayLike,
    gamma2: npt.ArrayLike,
    *,
    band_hz: tuple[float, float],
    gamma2_min: float = GAMMA2_MIN_STANDARD,
    h2: npt.ArrayLike | None = None,
    n_bloecke: int | None = None,
    fenster: str | None = None,
    gewogene_masse_kg: float | None = None,
) -> MassenSchaetzung:
    r"""Masse :math:`\hat m` aus der Akzeleranz H1 = Ref2/Ref1 im Band (FG-07 4.2, 4.4).

    Parameters
    ----------
    frequenz_hz:
        Frequenzachse in Hz, 1D, endlich, streng aufsteigend.
    h1:
        Akzeleranz :math:`H_1` in (m/s²)/N = 1/kg, komplex, gleiche Länge.
    gamma2:
        Kohärenz :math:`\gamma^2` je Linie (Pflicht, die Maske wird nie weggelassen); NaN-Linien
        werden ausgeschlossen; Inf oder Werte außerhalb [0, 1] (Toleranz 1e-9) sind ein Fehler.
    band_hz:
        Pflichtangabe ``(f_u, f_o)`` in Hz, ``f_u < f_o``, mindestens teilweise auf der Achse.
    gamma2_min:
        Kohärenzschwelle in (0, 1], Standard 0,9.
    h2:
        Optional :math:`H_2` für die Klammer :math:`1/\overline{|H_2|}`.
    n_bloecke, fenster:
        Optional; nur ``fenster == "rechteck"`` mit ``n_bloecke`` liefert ``zufallsfehler_rel``
        (bei Hann sind Nachbarlinien korreliert, FG-07 4.2 iv). ``fenster`` ist ``None``,
        ``"rechteck"`` oder ``"hann"``, sonst ``ValueError``.
    gewogene_masse_kg:
        Optional :math:`m_\mathrm{w}` in kg (> 0, endlich); ergibt ``delta_kg`` und
        ``delta_rel`` (:math:`\delta=\Delta m/m_\mathrm{w}`, dimensionslos).

    Raises
    ------
    ValueError
        Formfehler, nicht endliche Eingaben in ausgewählten Linien, ungültiges Band oder
        Parameter, ``gewogene_masse_kg <= 0``.
    """
    f = np.asarray(frequenz_hz, dtype=np.float64)
    h = np.asarray(h1, dtype=np.complex128)
    g2 = np.asarray(gamma2, dtype=np.float64)
    if f.ndim != 1 or f.size == 0 or not np.all(np.isfinite(f)) or np.any(np.diff(f) <= 0):
        raise ValueError(
            "frequenz_hz muss ein nichtleeres, endliches, streng aufsteigendes 1D-Array sein"
        )
    if h.shape != f.shape or g2.shape != f.shape:
        raise ValueError(f"Formen passen nicht: f {f.shape}, h1 {h.shape}, gamma2 {g2.shape}")
    h2_arr: npt.NDArray[np.complex128] | None = None
    if h2 is not None:
        h2_arr = np.asarray(h2, dtype=np.complex128)
        if h2_arr.shape != f.shape:
            raise ValueError(f"h2 {h2_arr.shape} passt nicht zu f {f.shape}")
    nicht_nan = ~np.isnan(g2)
    g2_wert = g2[nicht_nan]
    if (
        np.any(np.isinf(g2_wert))
        or np.any(g2_wert < -GAMMA2_TOL)
        or np.any(g2_wert > 1.0 + GAMMA2_TOL)
    ):
        raise ValueError("gamma2 muss in [0, 1] liegen (NaN erlaubt), Inf oder Werte außerhalb")
    g2 = np.clip(g2, 0.0, 1.0)  # Rundung innerhalb GAMMA2_TOL; NaN bleibt NaN
    if fenster is not None and fenster not in FENSTER_ERLAUBT:
        raise ValueError(f"unbekanntes Fenster {fenster!r}, erlaubt: None oder {FENSTER_ERLAUBT}")
    if not (math.isfinite(gamma2_min) and 0.0 < gamma2_min <= 1.0):
        raise ValueError(f"gamma2_min muss in (0, 1] liegen, ist {gamma2_min!r}")
    f_u, f_o = float(band_hz[0]), float(band_hz[1])
    if not (math.isfinite(f_u) and math.isfinite(f_o) and f_u < f_o):
        raise ValueError(f"Band muss endlich sein mit f_u < f_o, ist {band_hz!r}")
    if f_o < f[0] - BAND_TOL_HZ or f_u > f[-1] + BAND_TOL_HZ:
        raise ValueError(f"Band {band_hz!r} Hz liegt außerhalb der Achse [{f[0]}, {f[-1]}] Hz")
    if gewogene_masse_kg is not None and not (
        math.isfinite(gewogene_masse_kg) and gewogene_masse_kg > 0.0
    ):
        raise ValueError(f"gewogene Masse muss endlich und > 0 sein, ist {gewogene_masse_kg!r}")
    if n_bloecke is not None and n_bloecke < 1:
        raise ValueError(f"n_bloecke muss >= 1 sein, ist {n_bloecke}")

    # NaN-Kohärenz wird ausgeschlossen (Vergleich ist dann False), nie still als gültig gezählt.
    im_band = (f >= f_u - BAND_TOL_HZ) & (f <= f_o + BAND_TOL_HZ)
    wahl = im_band & (g2 >= gamma2_min)
    n_linien = int(np.count_nonzero(wahl))
    n_band = int(np.count_nonzero(im_band))
    if n_linien == 0:
        return MassenSchaetzung(
            masse_kg=math.nan,
            band_hz=(f_u, f_o),
            n_linien=0,
            n_linien_band=n_band,
            n_ausgeschlossen=n_band,
            gamma2_min=gamma2_min,
            gamma2_mittel=math.nan,
            phase_mittel_rad=math.nan,
            phase_rel_min_rad=math.nan,
            phase_rel_max_rad=math.nan,
            flachheit=math.nan,
            masse_h2_kg=None,
            zufallsfehler_rel=None,
            gewogene_masse_kg=gewogene_masse_kg,
            delta_kg=None,
            delta_rel=None,
            hinweise=(
                f"kein gültiges Band: keine Linie in [{f_u}, {f_o}] Hz mit "
                f"γ² ≥ {gamma2_min}, Masse nicht schätzbar",
            ),
        )
    h_sel = h[wahl]
    if not np.all(np.isfinite(h_sel)):
        raise ValueError("h1 enthält nicht endliche Werte in den ausgewählten Linien")
    betrag = np.abs(h_sel)
    mittel_betrag = float(np.mean(betrag))
    if mittel_betrag == 0.0:
        raise ValueError("Mittel |H1| im Band ist 0, Masse undefiniert")
    masse = 1.0 / mittel_betrag
    gamma2_mittel = float(np.mean(g2[wahl]))
    phase_mittel = math.nan
    phase_rel_min = math.nan
    phase_rel_max = math.nan
    if np.all(betrag > 0.0):
        phasor = np.mean(h_sel / betrag)
        if abs(phasor) > PHASOR_MIN:
            phase_mittel = float(np.angle(phasor))
            rel = np.angle(h_sel * np.conj(phasor))  # Linienphase relativ zur Mittelphase
            phase_rel_min = float(np.min(rel))
            phase_rel_max = float(np.max(rel))
    b_min = float(np.min(betrag))
    flachheit = float(np.max(betrag) / b_min - 1.0) if b_min > 0.0 else math.inf

    hinweise: list[str] = []
    masse_h2: float | None = None
    if h2_arr is not None:
        h2_sel = h2_arr[wahl]
        mittel_h2 = float(np.mean(np.abs(h2_sel))) if np.all(np.isfinite(h2_sel)) else math.nan
        if math.isfinite(mittel_h2) and mittel_h2 > 0.0:
            masse_h2 = 1.0 / mittel_h2
        else:
            hinweise.append("H2 im Band nicht endlich oder 0: keine Klammer")
    zufallsfehler: float | None = None
    if fenster == "rechteck" and n_bloecke is not None:
        # gamma2_mittel in [gamma2_min, 1] (oben geprüft und begrenzt)
        zufallsfehler = zufallsfehler_linie(gamma2_mittel, n_bloecke) / math.sqrt(n_linien)
    elif fenster == "hann":
        hinweise.append("Fenster 'hann': Zufallsfehler nicht angegeben (Linien korreliert)")
    elif n_bloecke is not None:
        hinweise.append("n_bloecke ohne Fenster: Zufallsfehler nicht angegeben")
    delta_kg: float | None = None
    delta_rel: float | None = None
    if gewogene_masse_kg is not None:
        delta_kg = masse - gewogene_masse_kg
        delta_rel = delta_kg / gewogene_masse_kg
    return MassenSchaetzung(
        masse_kg=masse,
        band_hz=(f_u, f_o),
        n_linien=n_linien,
        n_linien_band=n_band,
        n_ausgeschlossen=n_band - n_linien,
        gamma2_min=gamma2_min,
        gamma2_mittel=gamma2_mittel,
        phase_mittel_rad=phase_mittel,
        phase_rel_min_rad=phase_rel_min,
        phase_rel_max_rad=phase_rel_max,
        flachheit=flachheit,
        masse_h2_kg=masse_h2,
        zufallsfehler_rel=zufallsfehler,
        gewogene_masse_kg=gewogene_masse_kg,
        delta_kg=delta_kg,
        delta_rel=delta_rel,
        hinweise=tuple(hinweise),
    )
