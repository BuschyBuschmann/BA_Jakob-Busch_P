"""KORR-GUI-4 NITPICK C: ``vergleiche_frf`` nennt γ² = NaN nur, wenn es im Band liegt (A oder B).

``nan_a``/``nan_b`` dienen nur dem Hinweistext (FA-GUI-2). Der Zusatz erscheint, wenn
**innerhalb des Bands** bei A **oder** B γ² = NaN ist; NaN außerhalb des Bands ist nicht der Grund.
"""

from __future__ import annotations

import numpy as np

from ldv_automation.auswertung.vergleich import (
    HINWEIS_WENIG_LINIEN,
    HINWEIS_WENIG_LINIEN_NAN,
    vergleiche_frf,
)

WENIG = HINWEIS_WENIG_LINIEN.format(n=3)
F = np.arange(80.0, 130.0001, 0.25)
BAND = (90.0, 110.0)
IM_BAND = (F >= BAND[0]) & (F <= BAND[1])  # noqa: SIM300


def _vergleich(**kw: object) -> list[str]:
    h = np.ones(F.size, dtype=np.complex128)
    maske = np.zeros((1, F.size), dtype=bool)  # alle Linien unter der Schwelle: nichts im Band
    r = vergleiche_frf(h, h, F, *BAND, maske_a=maske, maske_b=maske, delta_f_hz=0.25, **kw)  # type: ignore[arg-type]
    assert r.n_linien[0] == 0 and np.isnan(r.frac[0])
    return list(r.hinweise)


def test_nan_nur_bei_b_im_band_nennt_den_grund() -> None:
    assert WENIG + HINWEIS_WENIG_LINIEN_NAN in _vergleich(nan_b=IM_BAND[None, :])


def test_nan_nur_bei_a_im_band_nennt_den_grund() -> None:
    assert WENIG + HINWEIS_WENIG_LINIEN_NAN in _vergleich(nan_a=IM_BAND[None, :])


def test_nan_nur_ausserhalb_des_bands_nennt_den_grund_nicht() -> None:
    aussen = (~IM_BAND)[None, :]
    for kw in ({"nan_a": aussen}, {"nan_b": aussen}, {"nan_a": aussen, "nan_b": aussen}):
        hinweise = _vergleich(**kw)
        assert WENIG in hinweise
        assert not any("γ² = NaN" in t for t in hinweise)
