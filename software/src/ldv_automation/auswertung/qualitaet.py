r"""Qualitäts- und Konsistenzmaße (R-079, FG-09): nur Ausgabe, keine Bewertung.

Vier Maße, **ohne** Grenzwert und **ohne** Urteil (FG-09 Abschnitt 1, es gibt keine belegte
Schwelle):

- **Kohärenzkarte** (3.1): γ² je Punkt an der Linie der Schwingform. 1D: ``frf.kohaerenz`` des
  Paars. 3D [A, eigene Herleitung]: kohärenter Anteil der gesamten Antwortleistung

  .. math::

      \gamma^2_{\mathrm{3D}} = \frac{\sum_c|\mathrm{CP}_{cb}|^2}
      {\mathrm{AP}_b\sum_c\mathrm{AP}_c},\qquad c \in \{X, Y, Z\}.

  Wahlweise Median und Anteil der Linien mit :math:`\gamma^2 \ge \gamma^2_\mathrm{min}` im Band.
  Zufallsniveau :math:`1/n_d` je Punkt.
- **Antriebspunkt** (3.2): Vorzeichenanteil r (Wert von P-08, übernommen), Einheitlichkeit
  :math:`u = \max(r, 1-r)` und Streuung :math:`d_p` der Antriebspunkt-FRF über den Scan neben dem
  aus dem Zufallsfehler erwarteten :math:`d^\mathrm{zuf}_p`.
- **AutoMAC** (3.3): :func:`~.vergleich.auto_mac` über gewählte Spitzen **einer** Messung,
  größtes Nebenelement, Zufallsniveau 1/N.
- **Phasenkollinearität** (3.4):
  :math:`C = \mathrm{MAC}(\phi, \bar\phi)`, :math:`\delta = \tfrac12\arccos\sqrt C` in rad,
  Zufallsniveau 2/(N+1). Sie heißt nicht „MPC“: Ob beide Definitionen übereinstimmen, ist nicht
  belegt.

Grundlage sind **Betriebsschwingformen**, keine identifizierten Eigenformen: Schon fehlerfreie
Daten ergeben durch Nachbarmoden C < 1 und Nebenelemente > 0 (FG-09 Abschnitt 5). Ungültige
Punkte (M6, auch Overrange) zählen in keiner Kennzahl, bleiben aber in der Karte. Einstieg für
Bericht, Skript und Oberfläche ist :func:`werte_qualitaet_aus`. Stufe 1, Prüfungen P-01 bis P-13
und Exportformate bleiben unverändert.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from .annahmen import AnnahmeEintrag, Annahmen, AnnahmenStufe2, Schwellen, ist_status_bestaetigt
from .baender import band_linien
from .daten import BoolArray, ComplexArray, FloatArray, IntArray, Messdaten
from .frf import begrenze_kohaerenz
from .gesamt import KOMPONENTEN_3D, Auswertung, PaarAuswertung
from .plausibilitaet import Antriebsart, Pruefergebnis, p08_passivitaet
from .schwingform import waehle_linie
from .spitzen import Spitze
from .umrechnung import akzeleranz_zu_mobilitaet
from .vergleich import (
    MAC_N_MIN,
    MAC_WARN_N,
    WENIGE_PUNKTE,
    ZU_WENIGE_PUNKTE,
    Quelle,
    amplituden,
    auto_mac,
    mac,
)

__all__ = [
    "ANTRIEBSPUNKT",
    "SPITZEN_MAX",
    "UEBERSCHRIFT",
    "AntriebspunktMasse",
    "AutoMac",
    "Bandkennwerte",
    "FormKennwert",
    "Kohaerenzkarte",
    "Kollinearitaet",
    "Qualitaet",
    "Zusammenfassung",
    "antriebspunkt_aus",
    "antriebspunkt_masse",
    "auto_mac_spitzen",
    "form_kennwerte",
    "kohaerenz_3d",
    "kohaerenzkarte",
    "kohaerenzkarte_aus",
    "phasenkollinearitaet",
    "waehle_spitzen",
    "werte_qualitaet_aus",
]

UEBERSCHRIFT = "Qualitäts- und Konsistenzmaße (nur Ausgabe, keine Bewertung)"
"""Überschrift des Ausgabeblocks (FG-09 Abschnitt 6)."""

ANTRIEBSPUNKT: tuple[str, str, Antriebsart] = ("Ref2", "Ref1", "akzeleranz")
"""Antriebspunkt-Paar wie P-08 in der Oberfläche (``gui.anzeige_auswerten.P08_ANTRIEBSPUNKT``)."""

SPITZEN_MAX = 20
"""Vorgabe für die Zahl der Spitzen (die höchsten) in AutoMAC und Tabelle. Reine Lesbarkeit der
Ausgabe, fachlich nicht begründet (FG-09 Abschnitt 6: Auswahl anbieten und nennen)."""

HINWEIS_KEINE_REFERENZ = "nicht verfügbar: keine Referenz oder keine gültige Phase"
HINWEIS_PAAR_FEHLT = "nicht verfügbar: kein Kreuzspektrum {paar}"
HINWEIS_EINE_MITTELUNG = "eine Mittelung: γ² ohne Aussage ({n} Punkte)"
HINWEIS_ND_UNBEKANNT = "Mittelungszahl unbekannt: Zufallsniveau 1/n_d nicht bestimmbar ({n} Punkte)"
HINWEIS_G2_UEBER_1 = "γ² über 1 an {n} gültigen Punkten (siehe P-05)"
HINWEIS_WENIG = "weniger als 2 gültige Punkte: nicht bestimmbar"
HINWEIS_NICHT_ENDLICH = "{n} gültige Punkte mit nicht endlichen Werten ausgeschlossen"
HINWEIS_NULLVEKTOR = "Form bei {f:.6g} Hz ist ein Nullvektor: nicht bestimmbar"
HINWEIS_KEINE_SPITZE = "keine Spitze"
HINWEIS_AUSWAHL = "{n} von {gesamt} Spitzen gezeigt (die höchsten)"
HINWEIS_KEINE_LINIE = "keine Linie mit ausreichender Kohärenz"
HINWEIS_NICHT_PRUEFBAR_ND1 = "eine Mittelung: γ² ohne Aussage, nicht prüfbar"
HINWEIS_POLARITAET = "Polarität {b}/{a} ungeklärt (M8)"


# --- Kohärenzkarte (FG-09 3.1) ----------------------------------------------------------------


def kohaerenz_3d(
    cp: npt.ArrayLike, ap: npt.ArrayLike, ap_referenz: npt.ArrayLike, *, achse: int = 1
) -> FloatArray:
    r"""Kohärenter Leistungsanteil :math:`\gamma^2_\mathrm{3D}` ohne Begrenzung (FG-09 3.1) [A].

    Parameters
    ----------
    cp, ap : array_like
        :math:`\mathrm{CP}_{cb}` (complex) und :math:`\mathrm{AP}_c` mit den Komponenten auf
        ``achse``. Vorzeichen, Konjugation und eine gemeinsame Drehung ändern den Wert nicht;
        die Rohfelder genügen.
    ap_referenz : array_like
        :math:`\mathrm{AP}_b`, Form wie ``ap`` ohne ``achse``.

    Returns
    -------
    numpy.ndarray
        :math:`\gamma^2_\mathrm{3D}`; NaN bei Nenner 0 und bei NaN im Eingang.
    """
    zaehler = np.sum(np.abs(np.asarray(cp, dtype=np.complex128)) ** 2, axis=achse)
    nenner = np.asarray(ap_referenz, dtype=np.float64) * np.sum(
        np.asarray(ap, dtype=np.float64), axis=achse
    )
    if zaehler.shape != nenner.shape:
        raise ValueError(f"cp {zaehler.shape} und ap·ap_referenz {nenner.shape} passen nicht")
    positiv = nenner > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        g2: FloatArray = np.where(positiv, zaehler / np.where(positiv, nenner, 1.0), np.nan)
    return g2


@dataclass(frozen=True, kw_only=True)
class Zusammenfassung:
    """Zusammenfassung einer Karte über die gültigen Punkte (FG-09 3.1).

    Attributes
    ----------
    minimum, median : float
        Über die gültigen Punkte mit endlichem Wert; NaN ohne solchen Punkt.
    label_minimum : int or None
        Punktlabel des Minimums (bei Gleichstand der erste Punkt).
    n_unter : int
        Gültige Punkte mit γ² < γ²_min (Zählung, kein Urteil).
    n_nicht_bestimmbar, n_gueltig, n_ungueltig : int
        Gültige Punkte ohne endlichen Wert, gültige und ungültige Punkte (M6).
    """

    minimum: float
    median: float
    label_minimum: int | None
    n_unter: int
    n_nicht_bestimmbar: int
    n_gueltig: int
    n_ungueltig: int


def _fasse_zusammen(
    werte: FloatArray, gueltig: BoolArray, label: IntArray, kohaerenz_min: float
) -> Zusammenfassung:
    endlich = gueltig & np.isfinite(werte)
    n = int(np.count_nonzero(endlich))
    i_min = int(np.argmin(np.where(endlich, werte, np.inf))) if n else None
    n_gueltig = int(np.count_nonzero(gueltig))
    return Zusammenfassung(
        minimum=math.nan if i_min is None else float(werte[i_min]),
        median=float(np.median(werte[endlich])) if n else math.nan,
        label_minimum=None if i_min is None else int(label[i_min]),
        n_unter=int(np.count_nonzero(werte[endlich] < kohaerenz_min)),
        n_nicht_bestimmbar=n_gueltig - n,
        n_gueltig=n_gueltig,
        n_ungueltig=int(gueltig.size - n_gueltig),
    )


@dataclass(frozen=True, kw_only=True, eq=False)
class Bandkennwerte:
    r"""Kohärenz je Punkt über die endlichen Linien eines Bands (FG-09 3.1).

    Attributes
    ----------
    f_u_hz, f_o_hz : float
        Bandgrenzen in Hz.
    n_linien : int
        Linien im Band.
    median : numpy.ndarray
        :math:`\tilde\gamma^2_p`, ``(P,)``.
    anteil : numpy.ndarray
        :math:`q_p`: Anteil der endlichen Linien mit γ² >= γ²_min, ``(P,)``, 0 bis 1.
    zusammenfassung : Zusammenfassung
        Des Medians über die gültigen Punkte.
    hinweise : tuple of str
        „leeres Band“, „Band abgeschnitten“.
    """

    f_u_hz: float
    f_o_hz: float
    n_linien: int
    median: FloatArray
    anteil: FloatArray
    zusammenfassung: Zusammenfassung
    hinweise: tuple[str, ...]


def _band_je_punkt(g2: FloatArray, kohaerenz_min: float) -> tuple[FloatArray, FloatArray]:
    """Median und Anteil ``>= kohaerenz_min`` je Zeile über die endlichen Werte."""
    median = np.full(g2.shape[0], np.nan)
    anteil = np.full(g2.shape[0], np.nan)
    for p, zeile in enumerate(g2):
        w = zeile[np.isfinite(zeile)]
        if w.size:
            median[p] = np.median(w)
            anteil[p] = np.count_nonzero(w >= kohaerenz_min) / w.size
    return median, anteil


@dataclass(frozen=True, kw_only=True, eq=False)
class Kohaerenzkarte:
    r"""Kohärenz je Punkt an einer Linie (FG-09 3.1); reine Ausgabe ohne Urteil.

    Attributes
    ----------
    verfuegbar : bool
        ``False`` ohne Referenz, gültige Phase oder Kreuzspektrum: alle Werte NaN.
    ist_3d : bool
        ``True``: kohärenter Leistungsanteil γ²_3D von X, Y, Z; ``False``: γ² des Paars.
    antwort, referenz : str
        Kanalpaar; bei 3D steht ``antwort`` für den Kanal, mit dem die Karte angefordert wurde.
    f_wahl_hz, f_hz : float
        Gewählte Frequenz und Frequenz der Linie in Hz.
    linie : int
        0-basierter Linienindex (wie die Schwingform, :func:`~.schwingform.waehle_linie`).
    kohaerenz : numpy.ndarray
        ``(P,)``; NaN = nicht bestimmbar. Ungültige Punkte behalten ihren Wert.
    gueltig : numpy.ndarray
        ``(P,)`` bool (M6).
    n_d : numpy.ndarray
        Mittelungen je Punkt ``(P,)``; 0 = unbekannt.
    zufallsniveau : numpy.ndarray
        :math:`1/n_d` je Punkt (Erwartungswert von γ² bei reinem Rauschen); NaN bei unbekanntem
        :math:`n_d`.
    kohaerenz_min : float
        γ²_min der Zählung ``n_unter`` (bestehende Maske, kein Grenzwert der Qualität).
    label, koordinaten_m : numpy.ndarray
        Punktlabels ``(P,)`` und Orte ``(P, 3)`` in m.
    zusammenfassung : Zusammenfassung
        Über die gültigen Punkte.
    band : Bandkennwerte or None
        Nur mit angegebenem Band.
    hinweise : tuple of str
        Randfälle.
    """

    verfuegbar: bool
    ist_3d: bool
    antwort: str
    referenz: str
    f_wahl_hz: float
    f_hz: float
    linie: int
    kohaerenz: FloatArray
    gueltig: BoolArray
    n_d: IntArray
    zufallsniveau: FloatArray
    kohaerenz_min: float
    label: IntArray
    koordinaten_m: FloatArray
    zusammenfassung: Zusammenfassung
    band: Bandkennwerte | None
    hinweise: tuple[str, ...]


def _ist_3d(daten: Messdaten, paar: tuple[str, str], nur_1d: bool) -> bool:
    """3D nur für eine Komponente X/Y/Z und wenn alle drei Paare dieselbe Referenz haben."""
    return (
        not nur_1d
        and paar[0] in KOMPONENTEN_3D
        and all((c, paar[1]) in daten.cp for c in KOMPONENTEN_3D)
    )


def _nicht_verfuegbar(daten: Messdaten, vorhanden: bool, paar: tuple[str, str]) -> str:
    """Grund, warum das Paar nicht auswertbar ist; leer, wenn es auswertbar ist."""
    if not daten.phase_gueltig or not daten.cp:
        return HINWEIS_KEINE_REFERENZ
    return "" if vorhanden else HINWEIS_PAAR_FEHLT.format(paar="/".join(paar))


def _kohaerenz_felder(
    daten: Messdaten,
    pa: PaarAuswertung,
    schwellen: Schwellen,
    linien: IntArray,
    ist_3d: bool,
) -> FloatArray:
    """γ² bzw. γ²_3D ``(P, L)`` an den Linien; (1, 1+1e-5] → 1 (P-05), n_d = 1 → NaN."""
    if not ist_3d:
        feld: FloatArray = pa.frf.kohaerenz[:, linien]
        return feld
    b = pa.paar.referenz
    roh = kohaerenz_3d(
        np.stack([daten.cp[(c, b)][:, linien] for c in KOMPONENTEN_3D], axis=1),
        np.stack([daten.ap[c][:, linien] for c in KOMPONENTEN_3D], axis=1),
        daten.ap[b][:, linien],
    )
    g2, _, _ = begrenze_kohaerenz(roh, schwellen.ungleichung_rtol)
    aus: FloatArray = np.where((pa.paar.n_d == 1)[:, None], np.nan, g2)
    return aus


def kohaerenzkarte_aus(
    daten: Messdaten,
    pa: PaarAuswertung | None,
    paar: tuple[str, str],
    f_wahl_hz: float,
    *,
    annahmen: Annahmen,
    schwellen: Schwellen | None = None,
    nur_1d: bool = False,
    band_hz: tuple[float, float] | None = None,
) -> Kohaerenzkarte:
    """Wie :func:`kohaerenzkarte`, aber aus einer einzelnen Paar-Auswertung.

    Für die Oberfläche, die Paare einzeln hält (``PaarCache.paar``) und keine
    :class:`~.gesamt.Auswertung` hat. ``pa`` = ``None``: Paar ohne Kreuzspektrum.
    """
    schwellen = schwellen if schwellen is not None else Schwellen()
    p = daten.anzahl_punkte
    f = daten.frequenz_hz
    k = waehle_linie(f, f_wahl_hz, daten.delta_f_hz)
    maske: BoolArray | None = None
    band_hinweise: tuple[str, ...] = ()
    if band_hz is not None:
        maske, band_hinweise = band_linien(
            f, *band_hz, delta_f_hz=daten.delta_f_hz, regel=annahmen.bandregel
        )
    gueltig = annahmen.gueltig_je_punkt(p)
    n_d = annahmen.n_d_je_punkt(p)
    label = daten.punkte.label
    g2_min = schwellen.kohaerenz_min
    grund = _nicht_verfuegbar(daten, pa is not None, paar)
    ist_3d = not grund and _ist_3d(daten, paar, nur_1d)
    hinweise: list[str] = []
    if grund or pa is None:
        werte = np.full(p, np.nan)
        feld_band = np.full((p, 0), np.nan)
        hinweise.append(grund)
    else:
        werte = _kohaerenz_felder(daten, pa, schwellen, np.array([k]), ist_3d)[:, 0]
        feld_band = (
            np.full((p, 0), np.nan)
            if maske is None
            else _kohaerenz_felder(daten, pa, schwellen, np.flatnonzero(maske), ist_3d)
        )
        n_eins = int(np.count_nonzero(gueltig & (n_d == 1)))
        if n_eins:
            hinweise.append(HINWEIS_EINE_MITTELUNG.format(n=n_eins))
        n_unbekannt = int(np.count_nonzero(gueltig & (n_d < 1)))
        if n_unbekannt:
            hinweise.append(HINWEIS_ND_UNBEKANNT.format(n=n_unbekannt))
        n_ueber = int(np.count_nonzero(werte[gueltig] > 1.0))
        if n_ueber:
            hinweise.append(HINWEIS_G2_UEBER_1.format(n=n_ueber))
    band = None
    if band_hz is not None and maske is not None:
        median, anteil = _band_je_punkt(feld_band, g2_min)
        band = Bandkennwerte(
            f_u_hz=float(band_hz[0]),
            f_o_hz=float(band_hz[1]),
            n_linien=int(np.count_nonzero(maske)),
            median=median,
            anteil=anteil,
            zusammenfassung=_fasse_zusammen(median, gueltig, label, g2_min),
            hinweise=band_hinweise,
        )
    return Kohaerenzkarte(
        verfuegbar=not grund,
        ist_3d=ist_3d,
        antwort=paar[0],
        referenz=paar[1],
        f_wahl_hz=float(f_wahl_hz),
        f_hz=float(f[k]),
        linie=k,
        kohaerenz=werte,
        gueltig=gueltig,
        n_d=n_d,
        zufallsniveau=np.where(n_d > 0, 1.0 / np.maximum(n_d, 1), np.nan),
        kohaerenz_min=g2_min,
        label=label,
        koordinaten_m=daten.punkte.koordinaten_m,
        zusammenfassung=_fasse_zusammen(werte, gueltig, label, g2_min),
        band=band,
        hinweise=tuple(hinweise),
    )


def kohaerenzkarte(
    auswertung: Auswertung,
    paar: tuple[str, str],
    f_wahl_hz: float,
    *,
    nur_1d: bool = False,
    band_hz: tuple[float, float] | None = None,
) -> Kohaerenzkarte:
    """Kohärenz je Punkt an der Linie der Schwingform (FG-09 3.1).

    Parameters
    ----------
    auswertung : Auswertung
        Stufe-1-Auswertung (wird nur gelesen).
    paar : tuple of str
        Kanalpaar ``(antwort, referenz)``. Ist die Antwort Vib X, Y oder Z und liegen alle drei
        Paare zur selben Referenz vor, ist das Ergebnis der 3D-Wert; sonst γ² des Paars.
    f_wahl_hz : float
        Gewählte Frequenz in Hz (nächste Linie).
    nur_1d : bool
        Immer γ² des Paars (beide Größen sind verschiedene Aussagen, FG-09 Abschnitt 5).
    band_hz : tuple of float, optional
        Band ``(f_u, f_o)`` in Hz für :class:`Bandkennwerte`.

    Raises
    ------
    ValueError
        Frequenz außerhalb der Achse oder ``f_u > f_o``.
    """
    return kohaerenzkarte_aus(
        auswertung.daten,
        auswertung.paare.get(paar),
        paar,
        f_wahl_hz,
        annahmen=auswertung.annahmen,
        schwellen=auswertung.schwellen,
        nur_1d=nur_1d,
        band_hz=band_hz,
    )


# --- Antriebspunkt (FG-09 3.2) ----------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class AntriebspunktMasse:
    r"""Kennzahlen des Antriebspunkt-Paars (FG-09 3.2); reine Ausgabe ohne Urteil.

    p nummeriert den **Scanpunkt, während dessen gemessen wurde**; der Antriebspunkt selbst ist
    immer derselbe.

    Attributes
    ----------
    verfuegbar : bool
        ``False`` ohne Referenz, gültige Phase oder ohne dieses Paar.
    antwort, referenz : str
        Kanalpaar, z. B. Ref2/Ref1.
    art : {"akzeleranz", "mobilitaet"}
        Art der FRF (wie P-08).
    r : float
        Anteil der Werte (p, k) mit Re{Y} >= 0 unter ausreichender Kohärenz, Wert von P-08 über
        die **ganze** Achse; NaN = nicht prüfbar.
    u : float
        :math:`\max(r, 1-r)`; unabhängig von der Polarität (M8).
    n_werte : int
        Anzahl der Werte (p, k) hinter ``r``.
    d, d_zufall : numpy.ndarray
        :math:`d_p` und :math:`d^\mathrm{zuf}_p`, ``(P,)``, dimensionslos; NaN für ungültige
        Punkte, Punkte ohne prüfbares γ² (:math:`n_d = 1`) und (``d_zufall``) ohne :math:`n_d`.
    d_median, d_maximum, d_zufall_median, d_zufall_maximum : float
        Über die endlichen Werte.
    label_maximum : int or None
        Punktlabel zu ``d_maximum``.
    n_punkte : int
        Punkte P hinter :math:`\bar A_k` und ``d``.
    band_hz : tuple of float
        Band von ``d`` in Hz (ohne Angabe die ganze Achse).
    n_linien : int
        Zahl der Linien :math:`|\mathcal K|` hinter ``d``.
    polaritaet_offen : bool
        ``True``, solange M8 nicht bestätigt ist.
    hinweise : tuple of str
        Randfälle.
    """

    verfuegbar: bool
    antwort: str
    referenz: str
    art: Antriebsart
    r: float
    u: float
    n_werte: int
    d: FloatArray
    d_zufall: FloatArray
    d_median: float
    d_maximum: float
    label_maximum: int | None
    d_zufall_median: float
    d_zufall_maximum: float
    n_punkte: int
    band_hz: tuple[float, float]
    n_linien: int
    polaritaet_offen: bool
    hinweise: tuple[str, ...]


def _streuung(
    a: ComplexArray, g2: FloatArray, n_d: IntArray, band: BoolArray, kohaerenz_min: float
) -> tuple[FloatArray, FloatArray, int, int]:
    r""":math:`d_p`, :math:`d^\mathrm{zuf}_p`, Punktzahl und :math:`|\mathcal K|` (FG-09 3.2 c).

    Punkte ohne ein einziges endliches Paar (A, γ²) im Band (z. B. :math:`n_d = 1`) scheiden ganz
    aus. Eine Linie zählt nur, wenn alle übrigen Punkte dort endlich sind (wie P-09).
    """
    d = np.full(a.shape[0], np.nan)
    d_zuf = np.full(a.shape[0], np.nan)
    endlich = np.isfinite(a) & np.isfinite(g2) & band
    punkte = np.flatnonzero(np.any(endlich, axis=1))
    n = int(punkte.size)
    if n == 0:
        return d, d_zuf, 0, 0
    a, g2, endlich = a[punkte], g2[punkte], endlich[punkte]
    linien = np.all(endlich, axis=0)
    linien[linien] = np.mean(g2[:, linien], axis=0) >= kohaerenz_min
    n_linien = int(np.count_nonzero(linien))
    if n < 2 or n_linien == 0:
        return d, d_zuf, n, n_linien
    a, g2 = a[:, linien], g2[:, linien]
    mittel = np.mean(a, axis=0)
    gewicht = np.abs(mittel) ** 2
    nenner = float(np.sum(gewicht))
    if nenner > 0:
        d[punkte] = np.sqrt(np.sum(np.abs(a - mittel) ** 2, axis=1) / nenner)
        n_p = n_d[punkte].astype(np.float64)
        n_p[n_p < 1] = np.nan
        with np.errstate(divide="ignore", invalid="ignore"):
            varianz = np.sum(gewicht * (1.0 - g2) / g2, axis=1) / n_p
            d_zuf[punkte] = np.sqrt((1.0 - 1.0 / n) * varianz / nenner)
    return d, d_zuf, n, n_linien


def _median_maximum(werte: FloatArray) -> tuple[float, float, int | None]:
    endlich = np.isfinite(werte)
    if not np.any(endlich):
        return math.nan, math.nan, None
    i = int(np.argmax(np.where(endlich, werte, -np.inf)))
    return float(np.median(werte[endlich])), float(werte[i]), i


def antriebspunkt_aus(
    daten: Messdaten,
    pa: PaarAuswertung | None,
    *,
    annahmen: Annahmen,
    schwellen: Schwellen | None = None,
    pruefungen: Sequence[Pruefergebnis] = (),
    antriebspunkt: tuple[str, str, Antriebsart] = ANTRIEBSPUNKT,
    band_hz: tuple[float, float] | None = None,
) -> AntriebspunktMasse:
    """Wie :func:`antriebspunkt_masse`, aber aus einer einzelnen Paar-Auswertung.

    ``pa`` ist die Auswertung des Antriebspunkt-Paars, ``None`` ohne Kreuzspektrum.
    """
    schwellen = schwellen if schwellen is not None else Schwellen()
    a, b, art = antriebspunkt
    f = daten.frequenz_hz
    band = band_hz if band_hz is not None else (float(f[0]), float(f[-1]))
    maske, band_hinweise = band_linien(
        f, *band, delta_f_hz=daten.delta_f_hz, regel=annahmen.bandregel
    )
    if band_hz is None:
        maske = np.ones(f.size, dtype=np.bool_)  # ganze Achse, unabhängig von der Bandregel
        band_hinweise = ()
    p = daten.anzahl_punkte
    offen = not ist_status_bestaetigt(annahmen.status_von("M8", "vorzeichen_kanal"))
    grund = _nicht_verfuegbar(daten, pa is not None, (a, b))
    r, n_werte, n_punkte, n_linien = math.nan, 0, 0, 0
    d, d_zuf = np.full(p, np.nan), np.full(p, np.nan)
    hinweise: list[str] = [grund] if grund else [*band_hinweise]
    if not grund and pa is not None:
        g = pa.paar.gueltig
        h1, g2 = pa.frf.h1, pa.frf.kohaerenz
        bezug = f"{a}/{b} ({art})"  # Bezug von P-08 in werte_aus
        p08 = next((e for e in pruefungen if e.id == "P-08" and e.bezug == bezug), None)
        if p08 is None:  # P-08 lief nicht für dieses Paar: dieselbe Funktion, keine zweite Formel
            p08 = p08_passivitaet(f, h1, g2, art, schwellen, g, bezug)
        if p08.wert is not None:
            r = p08.wert
            y = akzeleranz_zu_mobilitaet(h1, f) if art == "akzeleranz" else h1
            with np.errstate(invalid="ignore"):
                ok = np.isfinite(y) & (g2 >= schwellen.p08_kohaerenz_min)
            n_werte = int(np.count_nonzero(ok[g]))
        d[g], d_zuf[g], n_punkte, n_linien = _streuung(
            h1[g], g2[g], pa.paar.n_d[g], maske, schwellen.p08_kohaerenz_min
        )
        if np.any(g) and np.all(pa.paar.n_d[g] == 1):
            hinweise.append(HINWEIS_NICHT_PRUEFBAR_ND1)
        elif int(np.count_nonzero(g)) < MAC_N_MIN:
            hinweise.append(HINWEIS_WENIG)
        elif n_linien == 0:
            hinweise.append(HINWEIS_KEINE_LINIE)
        elif n_punkte < MAC_N_MIN:
            hinweise.append(HINWEIS_WENIG)
        if offen:
            hinweise.append(HINWEIS_POLARITAET.format(a=a, b=b))
    d_median, d_max, i_max = _median_maximum(d)
    z_median, z_max, _ = _median_maximum(d_zuf)
    return AntriebspunktMasse(
        verfuegbar=not grund,
        antwort=a,
        referenz=b,
        art=art,
        r=r,
        u=max(r, 1.0 - r),  # NaN bleibt NaN
        n_werte=n_werte,
        d=d,
        d_zufall=d_zuf,
        d_median=d_median,
        d_maximum=d_max,
        label_maximum=None if i_max is None else int(daten.punkte.label[i_max]),
        d_zufall_median=z_median,
        d_zufall_maximum=z_max,
        n_punkte=n_punkte,
        band_hz=(float(band[0]), float(band[1])),
        n_linien=n_linien,
        polaritaet_offen=offen,
        hinweise=tuple(hinweise),
    )


def antriebspunkt_masse(
    auswertung: Auswertung,
    *,
    antriebspunkt: tuple[str, str, Antriebsart] = ANTRIEBSPUNKT,
    band_hz: tuple[float, float] | None = None,
) -> AntriebspunktMasse:
    r"""Vorzeichenanteil r, Einheitlichkeit u und Streuung :math:`d_p` (FG-09 3.2).

    ``r`` ist der Wert von P-08 aus ``auswertung.pruefungen``; lief P-08 nicht für dieses Paar,
    wird :func:`~.plausibilitaet.p08_passivitaet` aufgerufen.

    Parameters
    ----------
    auswertung : Auswertung
        Stufe-1-Auswertung (wird nur gelesen).
    antriebspunkt : tuple
        ``(antwort, referenz, art)`` wie bei ``werte_aus``.
    band_hz : tuple of float, optional
        Band für :math:`d_p` in Hz; ohne Angabe die ganze Achse. ``r`` gilt immer für die ganze
        Achse.
    """
    return antriebspunkt_aus(
        auswertung.daten,
        auswertung.paare.get(antriebspunkt[:2]),
        annahmen=auswertung.annahmen,
        schwellen=auswertung.schwellen,
        pruefungen=auswertung.pruefungen,
        antriebspunkt=antriebspunkt,
        band_hz=band_hz,
    )


# --- Phasenkollinearität (FG-09 3.4) ----------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Kollinearitaet:
    r"""Phasenkollinearität einer Form (FG-09 3.4).

    Attributes
    ----------
    c : float
        :math:`C \in [0, 1]`; 1 = alle Zeiger auf einer Geraden (stehende Form). NaN bei weniger
        als 2 Punkten oder Nullvektor.
    delta_rad : float
        :math:`\delta = \tfrac12\arccos\sqrt C \in [0, \pi/4]` in rad (dieselbe Information).
    n_punkte, n_freiheitsgrade, n_ausgeschlossen : int
        Verwendete Punkte, :math:`N` und Punkte mit nicht endlicher Komponente.
    """

    c: float
    delta_rad: float
    n_punkte: int
    n_freiheitsgrade: int
    n_ausgeschlossen: int

    @property
    def zufallsniveau(self) -> float:
        """Erwartungswert 2/(N+1) von C bei isotropem Rauschen; NaN ohne Punkte."""
        n = self.n_freiheitsgrade
        return 2.0 / (n + 1) if n else math.nan


def phasenkollinearitaet(phi: npt.ArrayLike) -> Kollinearitaet:
    r"""Phasenkollinearität :math:`C = \mathrm{MAC}(\phi, \bar\phi)` und :math:`\delta` [A].

    Rechnet mit :func:`~.vergleich.mac`. Unabhängig von einem komplexen Faktor, vom Vorzeichen
    jeder Komponente, von der Konjugation und von einer gemeinsamen Drehung der Komponenten.

    Parameters
    ----------
    phi : array_like
        Komplexe Form ``(P,)`` oder ``(P, c)``; die erste Achse zählt die Punkte. Punkte mit einer
        nicht endlichen Komponente scheiden ganz aus.
    """
    v = np.asarray(phi, dtype=np.complex128)
    if v.ndim == 1:
        v = v[:, None]
    if v.ndim != 2:
        raise ValueError(f"Form (P,) oder (P, c) erwartet: {v.shape}")
    ok = np.all(np.isfinite(v), axis=1)
    v = v[ok]
    c = mac(v, np.conj(v)) if v.shape[0] >= MAC_N_MIN else math.nan
    delta = math.nan if math.isnan(c) else 0.5 * math.acos(min(1.0, math.sqrt(c)))
    return Kollinearitaet(
        c=c,
        delta_rad=delta,
        n_punkte=int(v.shape[0]),
        n_freiheitsgrade=int(v.size),
        n_ausgeschlossen=int(np.count_nonzero(~ok)),
    )


# --- AutoMAC und Tabelle je Spitze (FG-09 3.3, 3.4) -------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class AutoMac:
    r"""AutoMAC der Betriebsschwingformen einer Messung (FG-09 3.3); ohne Urteil.

    Attributes
    ----------
    spitzen : tuple of Spitze
        Verwendete Spitzen (Reihenfolge der Matrix).
    frequenz_hz : numpy.ndarray
        Frequenz der Spitzenlinie je Form ``(S,)`` in Hz.
    matrix : numpy.ndarray
        ``(S, S)``; NaN bei weniger als 2 Punkten, Nullvektor oder ohne Phase. Die Diagonale ist
        per Definition 1.
    maximum : float
        Größtes Nebenelement der **verwendeten** Spitzen; NaN bei weniger als 2 Formen.
    maximum_hz : tuple of float or None
        Beide Frequenzen dazu in Hz.
    n_punkte, n_freiheitsgrade, n_ausgeschlossen : int
        Punkte, :math:`N` und gültige Punkte mit nicht endlicher Komponente. Eine Punktmenge für
        alle Elemente.
    ist_3d : bool
        ``True``: X, Y, Z je Punkt hintereinander; ``False``: nur das Paar.
    quelle : {"cph", "h1"}
        Herkunft der Amplituden.
    kennzeichen : tuple of str
        ``zu_wenige_punkte`` (< 2), ``wenige_punkte`` (2 bis 9).
    hinweise : tuple of str
        Randfälle.
    """

    spitzen: tuple[Spitze, ...]
    frequenz_hz: FloatArray
    matrix: FloatArray
    maximum: float
    maximum_hz: tuple[float, float] | None
    n_punkte: int
    n_freiheitsgrade: int
    n_ausgeschlossen: int
    ist_3d: bool
    quelle: Quelle
    kennzeichen: tuple[str, ...]
    hinweise: tuple[str, ...]

    @property
    def zufallsniveau(self) -> float:
        """Mittlerer MAC zufälliger Formen 1/N (FG-05 3.4); NaN ohne Punkte."""
        return 1.0 / self.n_freiheitsgrade if self.n_freiheitsgrade else math.nan


@dataclass(frozen=True, kw_only=True)
class FormKennwert:
    """Phasenkollinearität an einer Spitze (Tabellenzeile, FG-09 Abschnitt 6).

    Attributes
    ----------
    spitze : Spitze
        Spitze mit Frequenz und Kennzeichen (``nachbarmode``, ``ueberlappend`` …).
    kollinearitaet : Kollinearitaet
        C und δ über die gültigen Punkte.
    n_unter : int
        Gültige Punkte mit γ² < γ²_min an der Linie (γ²_3D bei 3D-Form, sonst γ² des Paars). Sie
        zählen in C mit (keine Kohärenzmaske).
    n_nicht_bestimmbar : int
        Gültige Punkte ohne bestimmbares γ².
    kennzeichen : tuple of str
        ``zu_wenige_punkte`` bzw. ``wenige_punkte``.
    """

    spitze: Spitze
    kollinearitaet: Kollinearitaet
    n_unter: int
    n_nicht_bestimmbar: int
    kennzeichen: tuple[str, ...]


def waehle_spitzen(spitzen: Sequence[Spitze], anzahl: int | None = SPITZEN_MAX) -> list[Spitze]:
    """Die ``anzahl`` höchsten Spitzen, nach Frequenz sortiert (``None`` = alle)."""
    if anzahl is not None and anzahl < 1:
        raise ValueError(f"anzahl muss >= 1 sein: {anzahl}")
    nach_hoehe = sorted(spitzen, key=lambda s: -s.hoehe)[:anzahl]
    return sorted(nach_hoehe, key=lambda s: s.k)


def _punktkennzeichen(n_punkte: int) -> tuple[str, ...]:
    if n_punkte < MAC_N_MIN:
        return (ZU_WENIGE_PUNKTE,)
    return (WENIGE_PUNKTE,) if n_punkte < MAC_WARN_N else ()


@dataclass(frozen=True, kw_only=True, eq=False)
class _Formen:
    """Formen der Spitzen über die gültigen Punkte ``(S, P_gültig, c)``."""

    spitzen: tuple[Spitze, ...]
    werte: ComplexArray
    ist_3d: bool
    quelle: Quelle
    grund: str


def _formen(
    auswertung: Auswertung,
    paar: tuple[str, str],
    spitzen: Sequence[Spitze] | None,
    quelle: Quelle,
    nur_1d: bool,
) -> _Formen:
    daten = auswertung.daten
    pa = auswertung.paare.get(paar)
    grund = _nicht_verfuegbar(daten, pa is not None, paar)
    if spitzen is None:
        spitzen = waehle_spitzen(pa.spitzen.spitzen) if pa is not None else ()
    s = tuple(spitzen)
    if any(not 0 <= x.k < daten.anzahl_linien for x in s):
        raise ValueError("Spitze außerhalb der Frequenzachse der Messung")
    if grund or pa is None or not s:
        leer = np.zeros((len(s), 0, 1), dtype=np.complex128)
        return _Formen(spitzen=s, werte=leer, ist_3d=False, quelle=quelle, grund=grund)
    ist_3d = _ist_3d(daten, paar, nur_1d)
    # Die Drehung M12 (Voreinstellung Einheitsmatrix) ändert weder MAC noch C (FG-09 3.4).
    amp, _ = amplituden(auswertung, paar, AnnahmenStufe2(), quelle=quelle, nur_1d=not ist_3d)
    werte = np.moveaxis(amp[pa.paar.gueltig][:, :, [x.k for x in s]], 2, 0)
    return _Formen(spitzen=s, werte=werte, ist_3d=ist_3d, quelle=quelle, grund="")


def _auto_mac_aus(formen: _Formen) -> AutoMac:
    s = formen.spitzen
    f_hz = np.array([x.f_k_hz for x in s], dtype=np.float64)
    ok = np.all(np.isfinite(formen.werte), axis=(0, 2))
    v = formen.werte[:, ok, :]
    n_punkte = int(v.shape[1]) if s else 0
    n_aus = int(np.count_nonzero(~ok)) if s else 0
    hinweise: list[str] = []
    matrix = np.full((len(s), len(s)), np.nan)
    if formen.grund:
        hinweise.append(formen.grund)
    elif not s:
        hinweise.append(HINWEIS_KEINE_SPITZE)
    elif n_punkte < MAC_N_MIN:  # auto_mac prüft die Mindestzahl nicht (FG-09 Abschnitt 4)
        hinweise.append(HINWEIS_WENIG)
    else:
        matrix = auto_mac(list(v))
        for i, f in enumerate(f_hz):
            if math.isnan(matrix[i, i]):
                hinweise.append(HINWEIS_NULLVEKTOR.format(f=float(f)))
    if n_aus:
        hinweise.append(HINWEIS_NICHT_ENDLICH.format(n=n_aus))
    maximum, maximum_hz = math.nan, None
    neben = np.where(np.triu(np.isfinite(matrix), 1), matrix, -np.inf)
    if np.any(np.isfinite(neben)):
        zeile, spalte = np.unravel_index(int(np.argmax(neben)), neben.shape)
        maximum = float(matrix[zeile, spalte])
        maximum_hz = (float(f_hz[zeile]), float(f_hz[spalte]))
    return AutoMac(
        spitzen=s,
        frequenz_hz=f_hz,
        matrix=matrix,
        maximum=maximum,
        maximum_hz=maximum_hz,
        n_punkte=n_punkte,
        n_freiheitsgrade=n_punkte * int(formen.werte.shape[2]),
        n_ausgeschlossen=n_aus,
        ist_3d=formen.ist_3d,
        quelle=formen.quelle,
        kennzeichen=_punktkennzeichen(n_punkte) if s and not formen.grund else (),
        hinweise=tuple(hinweise),
    )


def auto_mac_spitzen(
    auswertung: Auswertung,
    paar: tuple[str, str],
    spitzen: Sequence[Spitze] | None = None,
    *,
    quelle: Quelle = "cph",
    nur_1d: bool = False,
) -> AutoMac:
    """AutoMAC über Spitzen einer Messung (FG-09 3.3).

    Parameters
    ----------
    auswertung : Auswertung
        Stufe-1-Auswertung (wird nur gelesen).
    paar : tuple of str
        Kanalpaar, aus dem Spitzen, Referenz und Punktgültigkeit stammen.
    spitzen : sequence of Spitze, optional
        Verwendete Spitzen; ohne Angabe die :data:`SPITZEN_MAX` höchsten des Paars.
    quelle : {"cph", "h1"}
        Amplituden (Voreinstellung CPH, Annahme Q2).
    nur_1d : bool
        Nur die Antwort des Paars statt X, Y, Z.
    """
    return _auto_mac_aus(_formen(auswertung, paar, spitzen, quelle, nur_1d))


def _form_kennwerte_aus(
    auswertung: Auswertung, paar: tuple[str, str], formen: _Formen
) -> tuple[FormKennwert, ...]:
    s = formen.spitzen
    pa = auswertung.paare.get(paar)
    if not s:
        return ()
    if formen.grund or pa is None:
        nan = phasenkollinearitaet(np.zeros((0, 1)))
        return tuple(
            FormKennwert(
                spitze=x, kollinearitaet=nan, n_unter=0, n_nicht_bestimmbar=0, kennzeichen=()
            )
            for x in s
        )
    g2 = _kohaerenz_felder(
        auswertung.daten, pa, auswertung.schwellen, np.array([x.k for x in s]), formen.ist_3d
    )[pa.paar.gueltig]
    endlich = np.isfinite(g2)
    unter = endlich & (np.where(endlich, g2, 1.0) < auswertung.schwellen.kohaerenz_min)
    aus = []
    for i, x in enumerate(s):
        koll = phasenkollinearitaet(formen.werte[i])
        aus.append(
            FormKennwert(
                spitze=x,
                kollinearitaet=koll,
                n_unter=int(np.count_nonzero(unter[:, i])),
                n_nicht_bestimmbar=int(np.count_nonzero(~endlich[:, i])),
                kennzeichen=_punktkennzeichen(koll.n_punkte),
            )
        )
    return tuple(aus)


def form_kennwerte(
    auswertung: Auswertung,
    paar: tuple[str, str],
    spitzen: Sequence[Spitze] | None = None,
    *,
    quelle: Quelle = "cph",
    nur_1d: bool = False,
) -> tuple[FormKennwert, ...]:
    """Phasenkollinearität je Spitze (FG-09 3.4); Parameter wie :func:`auto_mac_spitzen`."""
    return _form_kennwerte_aus(auswertung, paar, _formen(auswertung, paar, spitzen, quelle, nur_1d))


# --- Einstieg ---------------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True, eq=False)
class Qualitaet:
    """Alle vier Maße einer Messung für ein Kanalpaar (FG-09); nur Ausgabe, kein Urteil.

    Attributes
    ----------
    paar : tuple of str
        Kanalpaar ``(antwort, referenz)``.
    kohaerenz : Kohaerenzkarte or None
        γ² des Paars; ``None`` ohne Frequenz (keine Spitze und keine Angabe).
    kohaerenz_3d : Kohaerenzkarte or None
        γ²_3D; ``None``, wenn nicht alle drei Komponenten zur Referenz vorliegen.
    antriebspunkt : AntriebspunktMasse
        Kennzahlen des Antriebspunkt-Paars.
    auto_mac : AutoMac
        AutoMAC der gewählten Spitzen.
    formen : tuple of FormKennwert
        Phasenkollinearität je gewählter Spitze.
    n_spitzen_gesamt : int
        Zahl aller Spitzen des Paars (``auto_mac.spitzen`` ist die Auswahl).
    hinweise : tuple of str
        Auswahl der Spitzen, fehlende Teile.
    annahmen : tuple of AnnahmeEintrag
        Geltende Annahmen der Auswertung (P-11).
    """

    paar: tuple[str, str]
    kohaerenz: Kohaerenzkarte | None
    kohaerenz_3d: Kohaerenzkarte | None
    antriebspunkt: AntriebspunktMasse
    auto_mac: AutoMac
    formen: tuple[FormKennwert, ...]
    n_spitzen_gesamt: int
    hinweise: tuple[str, ...]
    annahmen: tuple[AnnahmeEintrag, ...]


def werte_qualitaet_aus(
    auswertung: Auswertung,
    paar: tuple[str, str],
    *,
    f_wahl_hz: float | None = None,
    band_hz: tuple[float, float] | None = None,
    spitzen: Sequence[Spitze] | None = None,
    max_spitzen: int | None = SPITZEN_MAX,
    quelle: Quelle = "cph",
    antriebspunkt: tuple[str, str, Antriebsart] = ANTRIEBSPUNKT,
) -> Qualitaet:
    """Qualitäts- und Konsistenzmaße einer Messung (R-079, FG-09).

    Parameters
    ----------
    auswertung : Auswertung
        Ergebnis von :func:`~.gesamt.werte_aus` (für eine Messdatei mit ``Geladen.annahmen``).
    paar : tuple of str
        Kanalpaar, z. B. ``("Vib Z", "Ref1")``.
    f_wahl_hz : float, optional
        Frequenz der Kohärenzkarten in Hz; ohne Angabe die höchste gewählte Spitze.
    band_hz : tuple of float, optional
        Band für die Bandkennwerte der Kohärenz und für die Streuung am Antriebspunkt.
    spitzen : sequence of Spitze, optional
        Auswahl für AutoMAC und Phasenkollinearität; ohne Angabe die ``max_spitzen`` höchsten.
    max_spitzen : int or None
        Begrenzung ohne eigene Auswahl; ``None`` = alle Spitzen.
    quelle : {"cph", "h1"}
        Amplituden der Formen.
    antriebspunkt : tuple
        ``(antwort, referenz, art)`` des Antriebspunkts.

    Returns
    -------
    Qualitaet
        Fehlende Voraussetzungen (Referenz, Paar, Spitzen, Punkte) ergeben NaN mit Hinweis, keine
        Exception.
    """
    pa = auswertung.paare.get(paar)
    alle = pa.spitzen.spitzen if pa is not None else ()
    gewaehlt = list(spitzen) if spitzen is not None else waehle_spitzen(alle, max_spitzen)
    hinweise: list[str] = []
    if spitzen is None and len(gewaehlt) < len(alle):
        hinweise.append(HINWEIS_AUSWAHL.format(n=len(gewaehlt), gesamt=len(alle)))
    if f_wahl_hz is None and gewaehlt:
        f_wahl_hz = max(gewaehlt, key=lambda s: s.hoehe).f_k_hz
    karte = karte_3d = None
    if f_wahl_hz is None:
        hinweise.append(f"Kohärenzkarte: {HINWEIS_KEINE_SPITZE} und keine Frequenz angegeben")
    else:
        karte = kohaerenzkarte(auswertung, paar, f_wahl_hz, nur_1d=True, band_hz=band_hz)
        if karte.verfuegbar and _ist_3d(auswertung.daten, paar, False):
            karte_3d = kohaerenzkarte(auswertung, paar, f_wahl_hz, band_hz=band_hz)
    formen = _formen(auswertung, paar, gewaehlt, quelle, False)
    return Qualitaet(
        paar=paar,
        kohaerenz=karte,
        kohaerenz_3d=karte_3d,
        antriebspunkt=antriebspunkt_masse(auswertung, antriebspunkt=antriebspunkt, band_hz=band_hz),
        auto_mac=_auto_mac_aus(formen),
        formen=_form_kennwerte_aus(auswertung, paar, formen),
        n_spitzen_gesamt=len(alle),
        hinweise=tuple(hinweise),
        annahmen=auswertung.annahmen_liste,
    )
