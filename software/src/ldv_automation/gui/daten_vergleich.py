"""Tabellenzeilen für Kennwerttabelle und MAC-Matrix (R-075, R-076), Qt-frei.

Keine neue Mathematik: Zahlen kommen unverändert aus
:class:`~ldv_automation.auswertung.kennwerte.Kennwerttabelle` und
:class:`~ldv_automation.auswertung.kennwerte.MacPaar`; hier stehen nur Spalten, Formatierung
(ζ mit 2 signifikanten Stellen, Frequenzen mit 3 Nachkommastellen, Dezimalkomma) und die
Hinweistexte. Die Zeilen passen zum :class:`~ldv_automation.gui.tabellen_auswerten.TabellenBereich`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from ldv_automation.auswertung.kennwerte import Kennwerttabelle, KennwertZelle, MacPaar
from ldv_automation.darstellung.formate import (
    zahl_kurz_text,
    zahl_signifikant_text,
    zahl_text,
)
from ldv_automation.gui.anzeige_auswerten import NICHT_LESBAR
from ldv_automation.gui.daten_auswerten import KENNZEICHEN_TEXT, TabellenZeile

__all__ = [
    "MAC_HINWEIS_PUNKTE",
    "TEXT_KOPF_AMPLITUDE_LOKAL",
    "TEXT_MAC_NICHT_BERECHENBAR",
    "TEXT_MODE_NICHT_GEFUNDEN",
    "VERGLEICH_KENNZEICHEN_TEXT",
    "kennwert_kopf_tooltips",
    "kennwert_spalten",
    "kennwert_zeilen",
    "mac_kennzeichen_text",
    "mac_spalten",
    "mac_zeilen",
]

MAC_HINWEIS_PUNKTE = "{n} gemeinsame Punkte, N = {n_frei} Freiheitsgrade"
TEXT_MODE_NICHT_GEFUNDEN = "Mode nicht gefunden"
"""Tooltip der Zellen „–“ einer Messung ohne Spitze in dieser Zeile."""
TEXT_MAC_NICHT_BERECHENBAR = "MAC nicht berechenbar"
"""Tooltip einer NaN-Zelle der MAC-Matrix, wenn der Kern keinen Hinweis nennt."""
VERGLEICH_KENNZEICHEN_TEXT: dict[str, str] = {
    **KENNZEICHEN_TEXT,
    "wenige_punkte": "wenige gemeinsame Punkte",
    "zu_wenige_punkte": "zu wenige gemeinsame Punkte",
    "formen_abhaengig": "Formen abhängig (weniger Freiheitsgrade als Formen)",
}
"""Deutsche Kennzeichentexte des Vergleichs: die der Spitzen (``KENNZEICHEN_TEXT``, unverändert)
und die des MAC (``vergleich.WENIGE_PUNKTE`` usw.)."""
_JE_MESSUNG = (
    "f [Hz]",
    "ζ",
    "band_u_hz [Hz]",
    "band_o_hz [Hz]",
    "Methode",
    "Amplitude",
    "n",
    "Kennzeichen",
)
_JE_MESSUNG_KS = ("Amplitude lokal", "n lokal")
"""Zusatzspalten je Messung mit lokalem KS (R-070, K3): Amplitude je x', y', z' und Punktzahl."""
TEXT_KOPF_AMPLITUDE_LOKAL = "Amplitude in x' / y' / z'; die Spalte sortiert nach z'"
"""Tooltip des Kopfes „Amplitude lokal“: die Sortierung läuft nach z'."""


def mac_kennzeichen_text(kennzeichen: Sequence[str]) -> str:
    """Kennzeichen eines MAC-Paars als deutscher Text (nie der rohe Schlüssel)."""
    return ", ".join(VERGLEICH_KENNZEICHEN_TEXT.get(k, k) for k in kennzeichen)


def kennwert_spalten(namen: Sequence[str], *, mit_ks: bool = False) -> tuple[str, ...]:
    """Spaltenköpfe: ``Nr`` und je Messung die Gruppe „Name: Kennwert“.

    Mit ``mit_ks`` (Ergebnis mit lokalem KS) folgen je Messung „Amplitude lokal“ und „n lokal“.
    """
    gruppe = (*_JE_MESSUNG, *(_JE_MESSUNG_KS if mit_ks else ()))
    return ("Nr", *(f"{n}: {s}" for n in namen for s in gruppe))


def kennwert_kopf_tooltips(namen: Sequence[str], *, mit_ks: bool = False) -> tuple[str, ...]:
    """Tooltips der Spaltenköpfe, gleiche Reihenfolge wie :func:`kennwert_spalten`.

    Nur „Amplitude lokal“ hat einen: die Spalte sortiert nach z', nicht nach x' oder y'.
    """
    gruppe = (*_JE_MESSUNG, *(_JE_MESSUNG_KS if mit_ks else ()))
    tipp = {"Amplitude lokal": TEXT_KOPF_AMPLITUDE_LOKAL}
    return ("", *(tipp.get(s, "") for _n in namen for s in gruppe))


def _hz(wert: float) -> str:
    """Frequenz in Hz mit 3 Nachkommastellen ohne Einheit, nicht endlich als „–“."""
    return zahl_text(wert, 3) if math.isfinite(wert) else NICHT_LESBAR


def _lokal_zellen(
    z: KennwertZelle | None,
) -> tuple[tuple[str, ...], tuple[float | str, ...]]:
    """Zellen „Amplitude lokal“ (x' / y' / z') und „n lokal“; ohne Wert „–“."""
    if z is None or z.amplitude_lokal is None:
        return (NICHT_LESBAR, NICHT_LESBAR), (float("nan"), float("nan"))
    x, y, zz = z.amplitude_lokal
    text = " / ".join(
        f"{n} {zahl_kurz_text(w, 4) if math.isfinite(w) else NICHT_LESBAR}"
        for n, w in (("x'", x), ("y'", y), ("z'", zz))
    )
    n_lokal = z.n_punkte_lokal
    return (
        (f"{text} {z.einheit}", str(n_lokal) if n_lokal is not None else NICHT_LESBAR),
        (zz, float(n_lokal) if n_lokal is not None else float("nan")),
    )


def _fz(
    z: KennwertZelle | None, *, mit_ks: bool = False
) -> tuple[tuple[str, ...], tuple[float | str, ...]]:
    zellen, sort = _fz_ohne_ks(z)
    if not mit_ks:
        return zellen, sort
    lokal_zellen, lokal_sort = _lokal_zellen(z)
    return (*zellen, *lokal_zellen), (*sort, *lokal_sort)


def _fz_ohne_ks(z: KennwertZelle | None) -> tuple[tuple[str, ...], tuple[float | str, ...]]:
    if z is None:
        return (NICHT_LESBAR,) * len(_JE_MESSUNG), (
            float("nan"),
            float("nan"),
            float("nan"),
            float("nan"),
            "",
            float("nan"),
            float("nan"),
            "",
        )
    kz = ", ".join(KENNZEICHEN_TEXT.get(k, k) for k in z.kennzeichen)
    zellen = (
        _hz(z.f_hz),
        zahl_signifikant_text(z.zeta, 2) if math.isfinite(z.zeta) else NICHT_LESBAR,
        _hz(z.band_u_hz),
        _hz(z.band_o_hz),
        z.methode or NICHT_LESBAR,
        f"{zahl_kurz_text(z.amplitude, 4)} {z.einheit}",
        str(z.n_punkte),
        kz,
    )
    sort = (z.f_hz, z.zeta, z.band_u_hz, z.band_o_hz, z.methode, z.amplitude, float(z.n_punkte), kz)
    return zellen, sort


def kennwert_zeilen(tabelle: Kennwerttabelle, *, mit_ks: bool = False) -> tuple[TabellenZeile, ...]:
    """Zeilen der Kennwerttabelle (Schlüssel = Zeilennummer); ``mit_ks`` ergänzt lokale Spalten."""
    breite = len(_JE_MESSUNG) + (len(_JE_MESSUNG_KS) if mit_ks else 0)
    aus: list[TabellenZeile] = []
    for z in tabelle.zeilen:
        zellen: list[str] = [str(z.nummer)]
        sort: list[float | str] = [float(z.nummer)]
        for c in z.zellen:
            a, b = _fz(c, mit_ks=mit_ks)
            zellen.extend(a)
            sort.extend(b)
        tips: list[str] = [""]
        for c in z.zellen:
            tips.extend([TEXT_MODE_NICHT_GEFUNDEN if c is None else ""] * breite)
        aus.append(
            TabellenZeile(
                zellen=tuple(zellen),
                sortwerte=tuple(sort),
                schluessel=z.nummer,
                tooltips=tuple(tips),
            )
        )
    return tuple(aus)


def mac_spalten(paar: MacPaar, namen: Sequence[str]) -> tuple[str, ...]:
    """Spaltenköpfe der MAC-Matrix: Zeile der Messung X, Spalten = Zeilen der Messung Y."""
    return (f"{namen[paar.index_x]} \\ {namen[paar.index_y]}", *(f"Mode {n}" for n in paar.zeilen))


def mac_zeilen(paar: MacPaar) -> tuple[TabellenZeile, ...]:
    """Zeilen der MAC-Matrix (Zahl mit 3 Nachkommastellen, NaN als „–“ mit Grund im Tooltip)."""
    grund = "; ".join(paar.hinweise) or TEXT_MAC_NICHT_BERECHENBAR
    aus: list[TabellenZeile] = []
    for i, nr in enumerate(paar.zeilen):
        werte = paar.matrix[i]
        aus.append(
            TabellenZeile(
                zellen=(f"Mode {nr}", *(zahl_text(float(w), 3) for w in werte)),
                sortwerte=(
                    float(nr),
                    *(float(w) if np.isfinite(w) else float("nan") for w in werte),
                ),
                schluessel=nr,
                tooltips=("", *("" if np.isfinite(w) else grund for w in werte)),
            )
        )
    return tuple(aus)
