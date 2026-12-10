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

__all__ = ["MAC_HINWEIS_PUNKTE", "kennwert_spalten", "kennwert_zeilen", "mac_spalten", "mac_zeilen"]

MAC_HINWEIS_PUNKTE = "{n} gemeinsame Punkte, N = {n_frei} Freiheitsgrade"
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


def kennwert_spalten(namen: Sequence[str]) -> tuple[str, ...]:
    """Spaltenköpfe: ``Nr`` und je Messung die Gruppe „Name: Kennwert“."""
    return ("Nr", *(f"{n}: {s}" for n in namen for s in _JE_MESSUNG))


def _hz(wert: float) -> str:
    """Frequenz in Hz mit 3 Nachkommastellen ohne Einheit, nicht endlich als „–“."""
    return zahl_text(wert, 3) if math.isfinite(wert) else NICHT_LESBAR


def _fz(z: KennwertZelle | None) -> tuple[tuple[str, ...], tuple[float | str, ...]]:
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


def kennwert_zeilen(tabelle: Kennwerttabelle) -> tuple[TabellenZeile, ...]:
    """Zeilen der Kennwerttabelle (Schlüssel = Zeilennummer)."""
    aus: list[TabellenZeile] = []
    for z in tabelle.zeilen:
        zellen: list[str] = [str(z.nummer)]
        sort: list[float | str] = [float(z.nummer)]
        for c in z.zellen:
            a, b = _fz(c)
            zellen.extend(a)
            sort.extend(b)
        aus.append(TabellenZeile(zellen=tuple(zellen), sortwerte=tuple(sort), schluessel=z.nummer))
    return tuple(aus)


def mac_spalten(paar: MacPaar, namen: Sequence[str]) -> tuple[str, ...]:
    """Spaltenköpfe der MAC-Matrix: Zeile der Messung X, Spalten = Zeilen der Messung Y."""
    return (f"{namen[paar.index_x]} \\ {namen[paar.index_y]}", *(f"Zeile {n}" for n in paar.zeilen))


def mac_zeilen(paar: MacPaar) -> tuple[TabellenZeile, ...]:
    """Zeilen der MAC-Matrix (Zahl mit 3 Nachkommastellen, NaN als „–“)."""
    aus: list[TabellenZeile] = []
    for i, nr in enumerate(paar.zeilen):
        werte = paar.matrix[i]
        aus.append(
            TabellenZeile(
                zellen=(f"Zeile {nr}", *(zahl_text(float(w), 3) for w in werte)),
                sortwerte=(
                    float(nr),
                    *(float(w) if np.isfinite(w) else float("nan") for w in werte),
                ),
                schluessel=nr,
            )
        )
    return tuple(aus)
