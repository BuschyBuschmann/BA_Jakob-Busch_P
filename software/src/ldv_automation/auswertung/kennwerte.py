r"""Kennwerttabelle (R-075) und Schwingformvergleich mit MAC-Kreuzmatrix (R-076), FG-05.

- **Zeilenbildung** (FG-05 3.6): Spitzen von bis zu drei Messungen werden über Frequenznähe
  (gegenseitig nächste Nachbarn, :math:`|\Delta f| \le \Delta f_\mathrm{tol}`, Gleichheit zählt)
  gegen die Bezugsmessung (erste) zu Zeilen geordnet; ungepaarte Spitzen bilden neue Zeilen.
- **Kennwerttabelle** (3.7): je Zeile und Messung :math:`f`, ζ, Fitband, Methode, Amplitude
  (Höhe der Spitze im Betragsmittel von :math:`|H_1|` mit Punktzahl) und Kennzeichen, unverändert
  aus den Einzelmessungsergebnissen. Methode je Zeile einheitlich: B-1 nur, wenn sie für alle
  Messungen der Zeile mit vollständigem Fitband vorliegt, sonst Stufe 1 (-3-dB-Breite) für alle.
- **Kreuz-MAC** (3.4, 3.5): je Messungspaar eine Matrix über die gewählten Zeilen auf **einer**
  gemeinsamen Punktmenge (Zuordnung über das Label), Formen an der eigenen Spitzenlinie.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np

from .annahmen import AnnahmenStufe2, SchwellenStufe2
from .daten import ComplexArray, FloatArray
from .export import METHODE_SPITZEN
from .gesamt import KOMPONENTEN_3D, Auswertung
from .lokal_ks import LokalesKs, drehe_nach_lokal
from .mittel import punktmittel_betrag
from .modenfit import ModenfitErgebnis, Zusammenfassung
from .spektren import staple_3d
from .stufe2 import METHODE_B1
from .vergleich import (
    HINWEIS_MAC_1D,
    HINWEIS_OHNE_PHASE,
    HINWEIS_PHASENKONVENTION,
    MAC_WARN_N,
    Quelle,
    _spitzen_daempfung,
    achsen_gleich,
    amplituden,
    kleinster_abstand,
    kreuz_mac_zugeordnet,
    ordne_punkte,
    phasenkonvention_gleich,
)

MESSUNGEN_MAX = 3
"""Höchstzahl der Messungen (R-075, R-076)."""
QUELLE_B1 = "B-1"
QUELLE_STUFE1 = "Stufe 1"
HINWEIS_KANALPAAR_FEHLT = "Kanalpaar fehlt in Messung {name}: Spalte leer"
HINWEIS_AMPLITUDE_AUFLOESUNG = (
    "Amplituden nur bedingt vergleichbar: Linienabstand Δf der Messungen verschieden"
)
HINWEIS_AMPLITUDE_PUNKTE = (
    "Amplituden nur bedingt vergleichbar: Punktzahl der Mittelung verschieden ({n})"
)
HINWEIS_ORT = (
    "zugeordnete Punkte bis {max_mm:.1f} mm auseinander (d_tol {tol_mm:.1f} mm): "
    "Koordinatensysteme oder Labels prüfen (nur Hinweis, kein Ausschluss)"
)
HINWEIS_MODE_FEHLT = "Mode fehlt in Messung {name}: Zeile bzw. Spalte NaN"
HINWEIS_LOKAL_AMPLITUDEN = (
    "Amplituden je Komponente x', y', z' ({text}): Betragsmittel von |(R·D·H1)_c| an der "
    "Spitzenlinie; Frequenz, ζ und MAC bleiben im Ursprungs-KS (MAC ist bei gemeinsamem R "
    "invariant)"
)
HINWEIS_LOKAL_KANAL_FEHLT = (
    "Lokales KS: Messung {name} hat nicht alle Kanalpaare Vib X, Vib Y, Vib Z mit {referenz}: "
    "lokale Amplituden NaN"
)
HINWEIS_MAC_PAAR_ACHSEN = "MAC je Messung an der eigenen Spitzenlinie (Frequenzachsen verschieden)"

__all__ = [
    "MESSUNGEN_MAX",
    "KennwertEingang",
    "KennwertZeile",
    "KennwertZelle",
    "Kennwerttabelle",
    "MacPaar",
    "ModenZeilen",
    "berechne_mac_matrizen",
    "bilde_zeilen",
    "erstelle_kennwerttabelle",
]


@dataclass(frozen=True, kw_only=True, eq=False)
class KennwertEingang:
    """Eine Messung für Tabelle und MAC.

    Attributes
    ----------
    name : str
        Kurzname (Spaltengruppe).
    auswertung : Auswertung
        Stufe-1-Auswertung (nur gelesen).
    b1 : ModenfitErgebnis or None
        B-1-Ergebnis des Kanalpaars (optional).
    """

    name: str
    auswertung: Auswertung
    b1: ModenfitErgebnis | None = None


@dataclass(frozen=True, kw_only=True)
class ModenZeilen:
    """Ergebnis der Zeilenbildung (FG-05 3.6).

    Attributes
    ----------
    zeilen : tuple of tuple of int or None
        Je Zeile je Messung der Spitzenindex (``None`` = keine Spitze).
    repraesentanten_hz : tuple of float
        Repräsentantenfrequenz je Zeile (Frequenz der ersten Mitglieds-Spitze).
    df_tol_hz : float
        Verwendete Toleranz.
    """

    zeilen: tuple[tuple[int | None, ...], ...]
    repraesentanten_hz: tuple[float, ...]
    df_tol_hz: float


def bilde_zeilen(frequenzen_hz: Sequence[Sequence[float]], df_tol_hz: float) -> ModenZeilen:
    r"""Ordnet die Spitzen mehrerer Messungen zu Zeilen (FG-05 3.6).

    Parameters
    ----------
    frequenzen_hz : sequence of sequence of float
        Spitzenfrequenzen je Messung in Spaltenreihenfolge; die erste ist der Bezug. Die
        Spitzen einer Messung sind nach Frequenz sortiert (nicht zwingend nötig).
    df_tol_hz : float
        :math:`\Delta f_\mathrm{tol}` in Hz, ``>= 0``.

    Returns
    -------
    ModenZeilen
        Jede Spitze steht in genau einer Zeile, jede Zeile hat höchstens eine Spitze je
        Messung; Zeilen nach Repräsentant aufsteigend (Gleichstand: frühere Zeile zuerst).

    Raises
    ------
    ValueError
        Bei ``df_tol_hz < 0`` oder nicht endlicher Frequenz.
    """
    if not (math.isfinite(df_tol_hz) and df_tol_hz >= 0):
        raise ValueError(f"df_tol_hz muss endlich und >= 0 sein: {df_tol_hz}")
    anzahl = len(frequenzen_hz)
    freqs = [np.asarray(f, dtype=np.float64).ravel() for f in frequenzen_hz]
    if any(not np.all(np.isfinite(f)) for f in freqs):
        raise ValueError("Spitzenfrequenzen müssen endlich sein")
    zeilen: list[dict[int, int]] = []
    rep: list[float] = []
    if anzahl:
        zeilen = [{0: s} for s in range(freqs[0].size)]
        rep = [float(f) for f in freqs[0]]
    for x in range(1, anzahl):
        fx = freqs[x]
        fr = np.asarray(rep, dtype=np.float64)
        belegt: set[int] = set()
        if fx.size and fr.size:
            nn_x = [int(np.argmin(np.abs(fr - f))) for f in fx]  # Spitze → Zeile
            nn_r = [int(np.argmin(np.abs(fx - r))) for r in fr]  # Zeile → Spitze
            for s, r in enumerate(nn_x):
                if nn_r[r] == s and abs(fx[s] - fr[r]) <= df_tol_hz:
                    zeilen[r][x] = s
                    belegt.add(s)
        for s in range(fx.size):
            if s not in belegt:
                zeilen.append({x: s})
                rep.append(float(fx[s]))
    ordnung = sorted(range(len(zeilen)), key=lambda i: (rep[i], i))
    return ModenZeilen(
        zeilen=tuple(tuple(zeilen[i].get(x) for x in range(anzahl)) for i in ordnung),
        repraesentanten_hz=tuple(rep[i] for i in ordnung),
        df_tol_hz=float(df_tol_hz),
    )


@dataclass(frozen=True, kw_only=True)
class KennwertZelle:
    r"""Kennwerte einer Mode in einer Messung (FG-05 3.7), unverändert aus dem Einzelergebnis.

    Attributes
    ----------
    spitze : int
        Index der Stufe-1-Spitze.
    f_hz : float
        Frequenz (B-1-Median :math:`f_r` bzw. Stufe 1 :math:`f_\mathrm{sp}`).
    f_quelle : str
        ``"B-1"`` oder ``"Stufe 1"``.
    zeta : float
        Dämpfungsgrad (NaN, wenn nicht bestimmt).
    band_u_hz, band_o_hz : float
        Fitband bzw. -3-dB-Kreuzungen in Hz (NaN, wenn nicht bestimmt).
    methode : str
        ``METHODE_B1`` oder ``METHODE_SPITZEN``.
    amplitude : float
        Höhe der Spitze im Betragsmittel von :math:`|H_1|`.
    einheit : str
        Einheit der Amplitude.
    n_punkte : int
        Punktzahl der Mittelung an der Spitzenlinie.
    kennzeichen : tuple of str
        Warnkennzeichen der Spitze (und des Fits).
    amplitude_lokal : tuple of float or None
        Nur mit lokalem KS (R-070): Betragsmittel von :math:`|(R\,D\,H_1)_c|` je lokaler
        Komponente x', y', z' an der Spitzenlinie, gleiche Einheit und Mittelung (gültige
        Punkte) wie ``amplitude``; NaN, wenn nicht alle drei Komponenten mit der Referenz
        vorliegen; ``None`` ohne lokales KS.
    n_punkte_lokal : int or None
        Nur mit lokalem KS: Punktzahl der lokalen Mittelung (Minimum über x', y', z'); kann kleiner
        als ``n_punkte`` sein, da ein NaN in einer Komponente alle drei lokalen Komponenten
        des Punktes ungültig macht (FG-06 6); 0, wenn nicht alle Komponenten vorliegen;
        ``None`` ohne lokales KS.
    """

    spitze: int
    f_hz: float
    f_quelle: str
    zeta: float
    band_u_hz: float
    band_o_hz: float
    methode: str
    amplitude: float
    einheit: str
    n_punkte: int
    kennzeichen: tuple[str, ...]
    amplitude_lokal: tuple[float, float, float] | None = None
    n_punkte_lokal: int | None = None


@dataclass(frozen=True, kw_only=True)
class KennwertZeile:
    """Eine Zeile der Kennwerttabelle.

    Attributes
    ----------
    nummer : int
        1-basierte Zeilennummer.
    repraesentant_hz : float
        Repräsentantenfrequenz der Zeilenbildung.
    zellen : tuple of KennwertZelle or None
        Je Messung; ``None`` = keine Mode.
    hinweise : tuple of str
        Hinweise der Zeile (z. B. verschiedene Punktzahl der Amplituden).
    """

    nummer: int
    repraesentant_hz: float
    zellen: tuple[KennwertZelle | None, ...]
    hinweise: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class Kennwerttabelle:
    """Kennwerttabelle für bis zu drei Messungen (R-075).

    Attributes
    ----------
    paar : tuple of str
        Kanalpaar.
    namen : tuple of str
        Kurznamen in Spaltenreihenfolge (erste = Bezug).
    zeilen : tuple of KennwertZeile
        Zeilen aufsteigend nach Repräsentant.
    df_tol_hz : float
        Toleranz der Zeilenbildung.
    f_art : str
        Frequenzart der Zeilenbildung (``"B-1"`` oder ``"Stufe 1"``).
    hinweise : tuple of str
        Hinweise der Tabelle.
    lokal : LokalesKs or None
        Lokales KS der Amplituden je Komponente (R-070); ``None`` ohne.
    """

    paar: tuple[str, str]
    namen: tuple[str, ...]
    zeilen: tuple[KennwertZeile, ...]
    df_tol_hz: float
    f_art: str
    hinweise: tuple[str, ...]
    lokal: LokalesKs | None = None


def _b1_zelle(
    e: KennwertEingang, paar: tuple[str, str], i: int, frequenz_hz: FloatArray
) -> KennwertZelle | None:
    """B-1-Zelle der Spitze ``i`` oder ``None`` (ohne Zusammenfassung oder Fitband)."""
    b1 = e.b1
    if b1 is None:
        return None
    d = _spitzen_daempfung(b1, frequenz_hz, [i])[0]
    z: Zusammenfassung | None = next((z for z in b1.zusammenfassung if z.spitze == i), None)
    if d is None or z is None or d.band_u_hz is None or d.band_o_hz is None:
        return None
    sp = e.auswertung.paare[paar].spitzen.spitzen[i]
    kz = set(sp.kennzeichen)
    for erg in b1.ergebnisse:
        if erg.gruppe == z.gruppe and erg.punkt in z.punkte and z.mode < len(erg.kennzeichen):
            kz.update(erg.kennzeichen[z.mode])
    return _zelle(
        e, paar, i, "B-1", tuple(sorted(kz)), z.fr_median_hz, d.zeta, d.band_u_hz, d.band_o_hz
    )


def _zelle(
    e: KennwertEingang,
    paar: tuple[str, str],
    i: int,
    art: str,
    kennzeichen: tuple[str, ...],
    f_hz: float,
    zeta: float,
    band_u_hz: float,
    band_o_hz: float,
) -> KennwertZelle:
    pa = e.auswertung.paare[paar]
    sp = pa.spitzen.spitzen[i]
    return KennwertZelle(
        spitze=i,
        f_hz=f_hz,
        f_quelle=art,
        zeta=zeta,
        band_u_hz=band_u_hz,
        band_o_hz=band_o_hz,
        methode=METHODE_B1 if art == QUELLE_B1 else METHODE_SPITZEN,
        amplitude=sp.hoehe,
        einheit=pa.mittel_h1.einheit,
        n_punkte=int(pa.mittel_h1.n_mittel[sp.k]),
        kennzeichen=kennzeichen,
    )


def _stufe1_zelle(e: KennwertEingang, paar: tuple[str, str], i: int) -> KennwertZelle:
    sp = e.auswertung.paare[paar].spitzen.spitzen[i]
    bestimmt = math.isfinite(sp.zeta) and math.isfinite(sp.f_l_hz) and math.isfinite(sp.f_r_hz)
    return _zelle(
        e,
        paar,
        i,
        QUELLE_STUFE1,
        sp.kennzeichen,
        sp.f_sp_hz,
        sp.zeta if bestimmt else math.nan,
        sp.f_l_hz if bestimmt else math.nan,
        sp.f_r_hz if bestimmt else math.nan,
    )


def _spitzenfrequenzen(
    eingaenge: Sequence[KennwertEingang], paar: tuple[str, str], mit_b1: bool
) -> list[list[float]]:
    aus: list[list[float]] = []
    for e in eingaenge:
        if paar not in e.auswertung.paare:
            aus.append([])
            continue
        sp = e.auswertung.paare[paar].spitzen.spitzen
        f = [s.f_sp_hz for s in sp]
        if mit_b1 and e.b1 is not None:
            for z in e.b1.zusammenfassung:
                if z.spitze < len(f) and math.isfinite(z.fr_median_hz):
                    f[z.spitze] = z.fr_median_hz
        aus.append(f)
    return aus


def _amplitude_lokal(
    e: KennwertEingang, referenz: str, linie: int, ks: LokalesKs
) -> tuple[tuple[float, float, float], int]:
    r"""Betragsmittel von :math:`|(R\,D\,H_1)_c|` an ``linie``, c = x', y', z', und deren Punktzahl.

    Ohne Paare: (NaN, NaN, NaN) und Punktzahl 0. Die Punktzahl ist das Minimum über x', y', z'.
    """
    paare = [e.auswertung.paare.get((kanal, referenz)) for kanal in KOMPONENTEN_3D]
    if any(p is None for p in paare):
        return (math.nan, math.nan, math.nan), 0
    treffer = [p for p in paare if p is not None]
    h1 = staple_3d(*(p.frf.h1[:, linie : linie + 1] for p in treffer))
    lokal = drehe_nach_lokal(h1, ks, achse=1)
    gueltig = treffer[0].paar.gueltig
    werte: list[float] = []
    anzahl: list[int] = []
    for c in range(3):
        pm = punktmittel_betrag(lokal[:, c, :], gueltig)
        if pm.mittel_betrag is None:
            raise ValueError(f"lokale Amplitude: kein Betragsmittel für Komponente {c} bestimmt")
        werte.append(float(pm.mittel_betrag[0]))
        anzahl.append(int(pm.n_mittel[0]))
    return (werte[0], werte[1], werte[2]), min(anzahl)


def erstelle_kennwerttabelle(
    eingaenge: Sequence[KennwertEingang],
    paar: tuple[str, str],
    *,
    schwellen2: SchwellenStufe2 | None = None,
    df_tol_hz: float | None = None,
    ks: LokalesKs | None = None,
) -> Kennwerttabelle:
    r"""Kennwerttabelle für ein Kanalpaar (R-075, FG-05 3.6, 3.7).

    Parameters
    ----------
    eingaenge : sequence of KennwertEingang
        Ein bis drei Messungen; die erste ist der Bezug.
    paar : tuple of str
        Kanalpaar (Antwort, Referenz).
    schwellen2 : SchwellenStufe2, optional
        ``df_tol_faktor`` (Voreinstellung 2).
    df_tol_hz : float, optional
        Toleranz in Hz; Voreinstellung :math:`\text{Faktor}\cdot\max_X \Delta f_X` (N1).
    ks : LokalesKs, optional
        Lokales KS (R-070, K3): jede Zelle erhält zusätzlich ``amplitude_lokal``. Frequenz, ζ,
        Zeilenbildung und Spitzensuche bleiben unverändert (KS-unabhängig, FG-06 3.4).

    Notes
    -----
    Die Zeilenbildung nutzt B-1-Mediane :math:`f_r`, wenn **alle** Messungen mit dem Paar ein
    B-1-Ergebnis haben (an Spitzen ohne Median: :math:`f_\mathrm{sp}`), sonst überall
    :math:`f_\mathrm{sp}`. Je Zeile stammen ζ, Fitband und Methode aus B-1 nur, wenn es für alle
    Messungen der Zeile mit Mode vorliegt, sonst aus Stufe 1 für alle (N2).

    Raises
    ------
    ValueError
        Bei keiner oder mehr als drei Messungen.
    """
    if not 1 <= len(eingaenge) <= MESSUNGEN_MAX:
        raise ValueError(f"ein bis {MESSUNGEN_MAX} Messungen erwartet: {len(eingaenge)}")
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    hinweise: list[str] = []
    mit_paar = [paar in e.auswertung.paare for e in eingaenge]
    for e, ok in zip(eingaenge, mit_paar, strict=True):
        if not ok:
            hinweise.append(HINWEIS_KANALPAAR_FEHLT.format(name=e.name))
    dfs = [e.auswertung.daten.delta_f_hz for e in eingaenge]
    if df_tol_hz is None:
        df_tol_hz = schwellen2.df_tol_faktor * max(dfs)
    b1_alle = all(e.b1 is not None for e, ok in zip(eingaenge, mit_paar, strict=True) if ok)
    mit_b1 = b1_alle and any(mit_paar)
    mz = bilde_zeilen(_spitzenfrequenzen(eingaenge, paar, mit_b1), df_tol_hz)
    if len({round(d, 12) for d in dfs}) > 1:
        hinweise.append(HINWEIS_AMPLITUDE_AUFLOESUNG)
    zeilen: list[KennwertZeile] = []
    for nr, (zeile, rep) in enumerate(zip(mz.zeilen, mz.repraesentanten_hz, strict=True), 1):
        b1_zellen = {
            x: _b1_zelle(eingaenge[x], paar, i, eingaenge[x].auswertung.daten.frequenz_hz)
            for x, i in enumerate(zeile)
            if i is not None
        }
        alle_b1 = bool(b1_zellen) and all(z is not None for z in b1_zellen.values())
        zellen: list[KennwertZelle | None] = []
        for x, i in enumerate(zeile):
            if i is None:
                zellen.append(None)
            elif alle_b1:
                zellen.append(b1_zellen[x])
            else:
                zellen.append(_stufe1_zelle(eingaenge[x], paar, i))
        n_set = sorted({z.n_punkte for z in zellen if z is not None})
        zh = (
            (HINWEIS_AMPLITUDE_PUNKTE.format(n=", ".join(map(str, n_set))),)
            if len(n_set) > 1
            else ()
        )
        if ks is not None:
            for x, z in enumerate(zellen):
                if z is None:
                    continue
                e = eingaenge[x]
                linie = e.auswertung.paare[paar].spitzen.spitzen[z.spitze].k
                lokal, n_lokal = _amplitude_lokal(e, paar[1], linie, ks)
                if not all(math.isfinite(w) for w in lokal) and any(
                    (kanal, paar[1]) not in e.auswertung.paare for kanal in KOMPONENTEN_3D
                ):
                    hinweise.append(HINWEIS_LOKAL_KANAL_FEHLT.format(name=e.name, referenz=paar[1]))
                zellen[x] = replace(z, amplitude_lokal=lokal, n_punkte_lokal=n_lokal)
        zeilen.append(
            KennwertZeile(nummer=nr, repraesentant_hz=rep, zellen=tuple(zellen), hinweise=zh)
        )
    if ks is not None:
        hinweise = [
            *ks.hinweise,
            HINWEIS_LOKAL_AMPLITUDEN.format(text=ks.text),
            *hinweise,
        ]
    return Kennwerttabelle(
        paar=paar,
        namen=tuple(e.name for e in eingaenge),
        zeilen=tuple(zeilen),
        df_tol_hz=mz.df_tol_hz,
        f_art=QUELLE_B1 if mit_b1 else QUELLE_STUFE1,
        hinweise=tuple(dict.fromkeys(hinweise)),
        lokal=ks,
    )


@dataclass(frozen=True, kw_only=True, eq=False)
class MacPaar:
    r"""Kreuz-MAC-Matrix eines Messungspaars (FG-05 3.5).

    Attributes
    ----------
    index_x, index_y : int
        Positionen der Messungen (Zeilen X, Spalten Y); X ist die Bezugsseite.
    zeilen : tuple of int
        Gewählte Tabellenzeilen (1-basiert); Zeile ``i`` der Matrix = Zeile ``zeilen[i]``.
    matrix, auto_x, auto_y : numpy.ndarray
        Kreuz-MAC ``(n, n)`` und Auto-MAC je Messung auf derselben Punktmenge.
    n_gemeinsam, n_freiheitsgrade, n_ausgeschlossen : int
        :math:`|\mathcal P_{XY}|`, N und ausgeschlossene zugeordnete Punkte.
    ohne_partner_x, ohne_partner_y : tuple of int
        Labels ohne Partner.
    mac_3d : bool
        Aus X, Y, Z (sonst 1D des Kanalpaars).
    kennzeichen, hinweise : tuple of str
        Kennzeichen und Hinweise.
    """

    index_x: int
    index_y: int
    zeilen: tuple[int, ...]
    matrix: FloatArray
    auto_x: FloatArray
    auto_y: FloatArray
    n_gemeinsam: int
    n_freiheitsgrade: int
    n_ausgeschlossen: int
    ohne_partner_x: tuple[int, ...]
    ohne_partner_y: tuple[int, ...]
    mac_3d: bool
    kennzeichen: tuple[str, ...]
    hinweise: tuple[str, ...]


def _nan_paar(
    x: int, y: int, zeilen: tuple[int, ...], hinweise: Sequence[str], ohne: tuple[int, ...] = ()
) -> MacPaar:
    n = len(zeilen)
    nan = np.full((n, n), np.nan)
    return MacPaar(
        index_x=x,
        index_y=y,
        zeilen=zeilen,
        matrix=nan,
        auto_x=nan.copy(),
        auto_y=nan.copy(),
        n_gemeinsam=0,
        n_freiheitsgrade=0,
        n_ausgeschlossen=0,
        ohne_partner_x=ohne,
        ohne_partner_y=ohne,
        mac_3d=False,
        kennzeichen=(),
        hinweise=tuple(dict.fromkeys(hinweise)),
    )


def berechne_mac_matrizen(
    eingaenge: Sequence[KennwertEingang],
    tabelle: Kennwerttabelle,
    *,
    zeilen: Sequence[int] | None = None,
    paare: Sequence[tuple[int, int]] | None = None,
    quelle: Quelle = "cph",
    passpunkte: Mapping[tuple[int, int], Sequence[tuple[int, int]]] | None = None,
    annahmen2: AnnahmenStufe2 | None = None,
    schwellen2: SchwellenStufe2 | None = None,
    warn_n: int = MAC_WARN_N,
) -> tuple[MacPaar, ...]:
    r"""Kreuz-MAC-Matrizen über gewählte Tabellenzeilen (R-076, FG-05 3.5).

    Parameters
    ----------
    eingaenge : sequence of KennwertEingang
        Dieselben Messungen wie bei :func:`erstelle_kennwerttabelle`.
    tabelle : Kennwerttabelle
        Tabelle mit den Zeilen (liefert die Modenzuordnung).
    zeilen : sequence of int, optional
        Gewählte Zeilennummern (1-basiert, eindeutig); Voreinstellung alle.
    paare : sequence of tuple of int, optional
        Messungspaare ``(X, Y)`` als Positionen; Voreinstellung die Pflichtpaare gegen den
        Bezug: (0, 1) und bei drei Messungen (0, 2); (1, 2) ist optional (N6).
    quelle : {"cph", "h1"}
        Amplituden der Formen (eine Quelle für alle).
    passpunkte : mapping, optional
        Je Paar ``(X, Y)`` Passpunktlabels ``(X, Y)`` für die Drehung von Y in das System X.
    annahmen2, schwellen2 : optional
        M12 (Geometrie-KS) und :math:`d_\mathrm{tol}`-Faktor.
    warn_n : int
        Schwelle ``wenige_punkte`` (Vorgabe nicht belegt, FG-05 N3).

    Returns
    -------
    tuple of MacPaar
        Je Paar eine Matrix; nicht berechenbar (Phase, Konvention, Kanalpaar): NaN mit Hinweis.

    Raises
    ------
    ValueError
        Bei unbekannten oder doppelten Zeilennummern, ungültigem Paar oder doppelten Labels.
    """
    annahmen2 = annahmen2 if annahmen2 is not None else AnnahmenStufe2()
    schwellen2 = schwellen2 if schwellen2 is not None else SchwellenStufe2()
    n_mess = len(eingaenge)
    nummern = [z.nummer for z in tabelle.zeilen]
    gewaehlt = tuple(nummern if zeilen is None else (int(z) for z in zeilen))
    if len(set(gewaehlt)) != len(gewaehlt) or any(z not in nummern for z in gewaehlt):
        raise ValueError(f"Zeilennummern unbekannt oder doppelt: {list(gewaehlt)}")
    if paare is None:
        paare = [(0, y) for y in range(1, n_mess)]
    for x, y in paare:
        if not (0 <= x < n_mess and 0 <= y < n_mess and x != y):
            raise ValueError(f"ungültiges Messungspaar ({x}, {y})")
    paar = tabelle.paar
    cache: dict[tuple[int, bool], tuple[ComplexArray, bool]] = {}

    def amp(i: int, nur_1d: bool) -> tuple[ComplexArray, bool]:
        if (i, nur_1d) not in cache:
            cache[(i, nur_1d)] = amplituden(
                eingaenge[i].auswertung, paar, annahmen2, quelle=quelle, nur_1d=nur_1d
            )
        return cache[(i, nur_1d)]

    aus: list[MacPaar] = []
    for x, y in paare:
        ex, ey = eingaenge[x], eingaenge[y]
        if paar not in ex.auswertung.paare or paar not in ey.auswertung.paare:
            aus.append(
                _nan_paar(
                    x,
                    y,
                    gewaehlt,
                    [
                        HINWEIS_KANALPAAR_FEHLT.format(
                            name=ex.name if paar not in ex.auswertung.paare else ey.name
                        )
                    ],
                )
            )
            continue
        dx, dy = ex.auswertung.daten, ey.auswertung.daten
        if not (dx.phase_gueltig and dy.phase_gueltig):
            aus.append(_nan_paar(x, y, gewaehlt, [HINWEIS_OHNE_PHASE]))
            continue
        if not phasenkonvention_gleich(
            ex.auswertung.annahmen, ey.auswertung.annahmen, (paar[0], *KOMPONENTEN_3D)
        ):
            aus.append(_nan_paar(x, y, gewaehlt, [HINWEIS_PHASENKONVENTION]))
            continue
        zuo = ordne_punkte(
            dx.punkte,
            dy.punkte,
            variante="label",
            passpunkte=(passpunkte or {}).get((x, y)),
            schwellen2=schwellen2,
        )
        hinweise: list[str] = []
        a_x, ist3x = amp(x, False)
        a_y, ist3y = amp(y, False)
        ist3 = ist3x and ist3y
        if not ist3:
            hinweise.append(HINWEIS_MAC_1D)
            a_x, _ = amp(x, True)
            a_y, _ = amp(y, True)
        else:
            a_y = np.einsum("pjk,ji->pik", a_y, zuo.drehung)  # R^T v_Y
        sp_x = ex.auswertung.paare[paar].spitzen.spitzen
        sp_y = ey.auswertung.paare[paar].spitzen.spitzen
        formen_x: list[ComplexArray | None] = []
        formen_y: list[ComplexArray | None] = []
        for nr in gewaehlt:
            zeile = tabelle.zeilen[nr - 1]
            for formen, pos, sp, a in ((formen_x, x, sp_x, a_x), (formen_y, y, sp_y, a_y)):
                s = zeile.zellen[pos]
                if s is None:
                    formen.append(None)
                    hinweise.append(HINWEIS_MODE_FEHLT.format(name=eingaenge[pos].name))
                else:
                    formen.append(a[:, :, sp[s.spitze].k])
        km = kreuz_mac_zugeordnet(
            formen_x,
            formen_y,
            zuo.index_a,
            zuo.index_b,
            gueltig_a=ex.auswertung.paare[paar].paar.gueltig,
            gueltig_b=ey.auswertung.paare[paar].paar.gueltig,
            warn_n=warn_n,
        )
        hinweise.extend(km.hinweise)
        hinweise.extend(zuo.hinweise if zuo.index_a.size == 0 else ())
        if zuo.index_a.size:
            try:
                d_tol = schwellen2.d_tol_faktor * kleinster_abstand(dx.punkte.koordinaten_m)
            except ValueError:
                d_tol = math.nan
            if math.isfinite(d_tol) and float(np.max(zuo.abstand_m)) > d_tol:
                hinweise.append(
                    HINWEIS_ORT.format(
                        max_mm=1e3 * float(np.max(zuo.abstand_m)), tol_mm=1e3 * d_tol
                    )
                )
        if not achsen_gleich(dx.frequenz_hz, dy.frequenz_hz, dx.delta_f_hz, schwellen2.achse_rtol):
            hinweise.append(HINWEIS_MAC_PAAR_ACHSEN)
        aus.append(
            MacPaar(
                index_x=x,
                index_y=y,
                zeilen=gewaehlt,
                matrix=km.matrix,
                auto_x=km.auto_a,
                auto_y=km.auto_b,
                n_gemeinsam=km.n_gemeinsam,
                n_freiheitsgrade=km.n_freiheitsgrade,
                n_ausgeschlossen=km.n_ausgeschlossen,
                ohne_partner_x=tuple(int(dx.punkte.label[i]) for i in zuo.ohne_partner_a),
                ohne_partner_y=tuple(int(dy.punkte.label[i]) for i in zuo.ohne_partner_b),
                mac_3d=ist3,
                kennzeichen=km.kennzeichen,
                hinweise=tuple(dict.fromkeys(hinweise)),
            )
        )
    return tuple(aus)
