"""KORR-GUI-4 NITPICK C: Mutationen aus REV-GUI-4, die bisher unbemerkt blieben.

- ``g2_ohne_mittelung`` gilt nur bei ``n_d == 1`` (nicht bei ``n_d < 1`` oder unbekanntem n_d).
- ``n_bew`` (bewertbare Punkte) schließt Punkte ohne Messwert aus.
- Im lokalen KS zählt ein Punkt mit widerlegter Phase nicht zusätzlich als „nicht prüfbar“.
"""

from __future__ import annotations

import dataclasses
from types import SimpleNamespace
from typing import Literal

import numpy as np
import pytest
from dar_animation_hilfen import KohaerenzCache, messdaten_mit_amplitude

from ldv_automation.auswertung.annahmen import Annahmen
from ldv_automation.auswertung.lokal_ks import konstruiere_ks
from ldv_automation.darstellung.auswahl import PaarCache, g2_ohne_mittelung, schwingform_daten
from ldv_automation.darstellung.bild import neue_figure
from ldv_automation.darstellung.schwingform import SchwingformOptionen, zeichne_schwingform
from ldv_automation.darstellung.stil import Plotstil

KOORD = [[0.0, 0.0, 0.0], [0.029, 0.0, 0.0], [0.058, 0.0, 0.0]]
UI_STIL = Plotstil(
    haupt="#0B5C73",
    serienfarben=("#0B5C73", "#1D2327", "#5B6670", "#8A949C"),
    verlauf_hell="#E7F1F4",
    band="#E7E5DF",
)
NAN = float("nan")


def _paar(n_d: list[float], kohaerenz_nan: list[bool]) -> SimpleNamespace:
    g2 = np.where(np.array(kohaerenz_nan), np.nan, 0.99)[:, None]
    return SimpleNamespace(
        frf=SimpleNamespace(kohaerenz=g2), paar=SimpleNamespace(n_d=np.array(n_d, dtype=float))
    )


def test_g2_ohne_mittelung_nur_bei_n_d_genau_1() -> None:
    # alle γ² = NaN; nur n_d == 1 ist „keine Mittelung“
    paar = _paar([1.0, 0.0, 0.5, -1.0, NAN, 2.0, 7.0], [True] * 7)
    assert list(g2_ohne_mittelung(paar, 0)) == [True, False, False, False, False, False, False]  # type: ignore[arg-type]


def test_g2_ohne_mittelung_braucht_nan_und_n_d_1() -> None:
    paar = _paar([1.0, 1.0, 7.0], [False, True, True])
    assert list(g2_ohne_mittelung(paar, 0)) == [False, True, False]  # type: ignore[arg-type]


def _text(z: object) -> str:
    erkl = " ".join(t.get_text() for t in z.hilfsobjekte["zeichenerklaerung"].texts)  # type: ignore[attr-defined]
    return " ".join(erkl.split())


@pytest.mark.parametrize("modus", ["betrag", "phase_ref", "phase_relativ"])
def test_punkt_ohne_messwert_zaehlt_nicht_zu_den_bewertbaren(
    modus: Literal["betrag", "phase_ref", "phase_relativ"],
) -> None:
    # 3 Punkte, n_d = 1: alle γ² fehlen. Punkt 2 hat keinen Messwert; die zwei übrigen
    # bewertbaren Punkte sind beide nicht prüfbar -> „γ² nicht prüfbar“, nicht „an allen prüfbaren“
    md = messdaten_mit_amplitude(np.array([1e-3, 0.5e-3, 0.25e-3]), koordinaten_m=KOORD)
    sd = schwingform_daten(md, PaarCache(md, annahmen=Annahmen(n_d=1)), 100.0, komponente="Z")
    betrag = np.array(sd.betrag, dtype=float)
    betrag[2] = np.nan
    amplitude = None if sd.amplitude is None else np.array(sd.amplitude, dtype=complex)
    if amplitude is not None:
        amplitude[2] = np.nan
    sd = dataclasses.replace(sd, betrag=betrag, amplitude=amplitude)
    z = zeichne_schwingform(
        neue_figure(UI_STIL, (12.0, 7.4)), sd, SchwingformOptionen(darstellung=modus), UI_STIL
    )
    if modus == "betrag":
        assert "kein Messwert" in _text(z)
        return
    assert z.hilfsobjekte["anzahl_nicht_pruefbar"] == 2
    assert z.hilfsobjekte["linien_text"].endswith("γ² nicht prüfbar")
    assert "prüfbaren Punkten" not in z.hilfsobjekte["linien_text"]


@pytest.mark.parametrize("modus", ["phase_ref", "phase_relativ"])
def test_lokales_ks_unsicherer_punkt_ist_nicht_zugleich_nicht_pruefbar(
    modus: Literal["phase_ref", "phase_relativ"],
) -> None:
    v = np.array([1e-3, 0.5e-3, 0.25e-3])[:, None] * np.exp(1j * np.array([0.0, 0.3, 0.6]))[:, None]
    md = messdaten_mit_amplitude(np.column_stack([v, 2 * v, 3 * v]), koordinaten_m=KOORD)
    # Punkt 1: NaN in X und Z unter der Schwelle (widerlegt); Punkt 0: NaN in Y, sonst in Ordnung
    cache = KohaerenzCache(
        md, ok=[[1, 1, 1], [1, 1, 0], [1, 1, 1]], nan=[[0, 1, 0], [1, 0, 0], [0, 0, 0]]
    )
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    sd = schwingform_daten(md, cache, 100.0, komponente="Z", ks=ks)
    assert sd.kohaerenz_nicht_pruefbar is not None
    assert list(sd.kohaerenz_nicht_pruefbar) == [True, True, False]  # any über die drei
    z = zeichne_schwingform(
        neue_figure(UI_STIL, (12.0, 7.4)), sd, SchwingformOptionen(darstellung=modus), UI_STIL
    )
    assert z.hilfsobjekte["anzahl_unsicher"] == 1  # Punkt 1
    assert z.hilfsobjekte["anzahl_nicht_pruefbar"] == 1  # nur Punkt 0, nicht auch Punkt 1
