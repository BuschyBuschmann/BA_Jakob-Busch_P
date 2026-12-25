"""KORR-GUI-3 m-3: FRF-Vergleich nennt bei γ² = NaN den Grund fehlender Linien (FA-GUI-2).

Zahlen und Maske bleiben unverändert (NaN fällt aus der Maske, FG-03 4.3); nur der Hinweistext
ergänzt „Kohärenz nicht prüfbar (γ² = NaN)“.
"""

from __future__ import annotations

import math

import aw_referenz as ref
import numpy as np

from ldv_automation.auswertung import Annahmen, Auswertung, werte_aus
from ldv_automation.auswertung.vergleich import (
    HINWEIS_WENIG_LINIEN,
    HINWEIS_WENIG_LINIEN_NAN,
    vergleiche_frf,
    vergleiche_messungen,
)

PAAR = ("Vib Z", "Ref1")
WENIG = HINWEIS_WENIG_LINIEN.format(n=3)


def _sdof(n_d: int) -> Auswertung:
    df = 1.25
    f = (df * np.arange(1, 161)).astype(np.float64)
    h = np.linspace(1.0, 2.0, 3)[:, None] * ref.mobilitaet_sdof(f, fn_hz=100.0, zeta=0.05)
    return werte_aus(
        ref.messdaten(
            frequenz_hz=f,
            ap={"Vib Z": np.abs(h) ** 2 * 1.001, "Ref1": np.ones(h.shape)},
            cp={PAAR: h},
            delta_f_hz=df,
        ),
        annahmen=Annahmen(n_d=n_d),
    )


def test_vergleich_ohne_mittelung_nennt_den_grund() -> None:
    a, b = _sdof(1), _sdof(1)
    v = vergleiche_messungen(a, b, PAAR, baender=[(90.0, 110.0)])
    assert math.isnan(v.frf[0].frac[0]) and int(v.frf[0].n_linien[0]) == 0
    assert WENIG + HINWEIS_WENIG_LINIEN_NAN in v.frf[0].hinweise
    assert "γ² = NaN" in HINWEIS_WENIG_LINIEN_NAN


def test_vergleich_mit_mittelung_hat_keinen_zusatz() -> None:
    a, b = _sdof(7), _sdof(7)
    v = vergleiche_messungen(a, b, PAAR, baender=[(90.0, 110.0)])
    assert not np.isnan(v.frf[0].frac[0])
    assert not any("nicht prüfbar" in t for t in v.frf[0].hinweise)


def test_wenige_linien_ohne_nan_bleiben_beim_alten_text() -> None:
    f = np.arange(90, 110.0001, 0.25)
    h = np.ones(f.size, dtype=np.complex128)
    maske = np.zeros((1, f.size), dtype=bool)  # γ² unter der Schwelle, nicht NaN
    r = vergleiche_frf(h, h, f, 90.0, 110.0, maske_a=maske, maske_b=maske, delta_f_hz=0.25)
    assert WENIG in r.hinweise and not any("NaN)" in t for t in r.hinweise)
    nan = np.ones((1, f.size), dtype=bool)
    r2 = vergleiche_frf(
        h, h, f, 90.0, 110.0, maske_a=maske, maske_b=maske, nan_a=nan, delta_f_hz=0.25
    )
    assert WENIG + HINWEIS_WENIG_LINIEN_NAN in r2.hinweise
    assert r2.n_linien[0] == 0 and math.isnan(r2.frac[0])  # Zahlen unverändert
