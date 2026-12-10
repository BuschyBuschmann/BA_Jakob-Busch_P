"""Tabellenzeilen von Kennwerttabelle und MAC-Matrix (R-075, R-076), Qt-frei (Modell aus FG-05)."""

from __future__ import annotations

import dataclasses
import math

import numpy as np
from test_aw_rf_kennwerte import PAAR
from test_aw_rf_kennwerte import _modell as modell

from ldv_automation.auswertung.kennwerte import (
    KennwertEingang,
    berechne_mac_matrizen,
    erstelle_kennwerttabelle,
)
from ldv_automation.gui.daten_vergleich import (
    kennwert_spalten,
    kennwert_zeilen,
    mac_spalten,
    mac_zeilen,
)


def test_zeilen_passen_zu_spalten() -> None:
    a = KennwertEingang(name="A", auswertung=modell())
    t = erstelle_kennwerttabelle([a, a], PAAR)
    spalten = kennwert_spalten(t.namen)
    zeilen = kennwert_zeilen(t)
    assert len(zeilen) == 3 and all(
        len(z.zellen) == len(spalten) == len(z.sortwerte) for z in zeilen
    )
    assert zeilen[0].zellen[0] == "1" and "," in zeilen[0].zellen[1]  # Dezimalkomma
    (m,) = berechne_mac_matrizen([a, a], t)
    mz = mac_zeilen(m)
    assert mac_spalten(m, t.namen)[1] == "Zeile 1" and mz[0].zellen[1] == "1,000"
    assert np.isfinite(mz[1].sortwerte[2])


def test_zeta_nan_zeigt_vorhandene_bandgrenzen_und_methode() -> None:
    a = KennwertEingang(name="A", auswertung=modell())
    t = erstelle_kennwerttabelle([a], PAAR)
    zelle = t.zeilen[0].zellen[0]
    assert zelle is not None
    # ζ unbestimmt, Fitband und Methode vorhanden: nur ζ wird „–“
    nan_zelle = dataclasses.replace(zelle, zeta=math.nan)
    zeile = dataclasses.replace(t.zeilen[0], zellen=(nan_zelle,))
    z = kennwert_zeilen(dataclasses.replace(t, zeilen=(zeile,)))[0]
    assert z.zellen[2] == "–" and z.zellen[3] != "–" and z.zellen[4] != "–"
    assert z.zellen[5] == zelle.methode
    # nicht endliche Bandgrenze: „–“
    ohne = dataclasses.replace(zelle, band_u_hz=math.nan)
    z2 = kennwert_zeilen(
        dataclasses.replace(t, zeilen=(dataclasses.replace(t.zeilen[0], zellen=(ohne,)),))
    )[0]
    assert z2.zellen[3] == "–"


def test_zeile_ohne_mode_ist_strichzeile() -> None:
    a = KennwertEingang(name="A", auswertung=modell())
    t = erstelle_kennwerttabelle([a], PAAR)
    zeile = dataclasses.replace(t.zeilen[0], zellen=(None,))
    z = kennwert_zeilen(dataclasses.replace(t, zeilen=(zeile,)))[0]
    assert z.zellen[1:] == ("–",) * 8 and len(z.sortwerte) == 9
