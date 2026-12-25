"""KORR-GUI-2 Befund 1: γ² = NaN (n_d = 1, FG-08 3.2) ist „nicht prüfbar“, nie „unsicher“.

Dateien ohne Blockmittelung (Mittelungsart aus, Zeit, Peak Hold) haben ``n_d = 1`` und γ² = NaN.
FG-08 3.2: „Punkte dürfen deswegen nicht als unsicher markiert werden“. Animation und Ansicht 4
müssen solche Punkte bewegen bzw. normal zeichnen und das Fehlen der Kohärenz getrennt nennen.
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest
from dar_animation_hilfen import messdaten_mit_amplitude

from ldv_automation.auswertung.annahmen import Annahmen
from ldv_automation.darstellung.animation_daten import (
    BEWEGT,
    UNSICHER,
    animation_daten,
    g2_nicht_pruefbar,
)
from ldv_automation.darstellung.auswahl import PaarCache, schwingform_daten
from ldv_automation.darstellung.bild import neue_figure
from ldv_automation.darstellung.schwingform import (
    SchwingformOptionen,
    linien_zeilen,
    zeichne_schwingform,
)
from ldv_automation.darstellung.stil import Plotstil

UI_STIL = Plotstil(
    haupt="#0B5C73",
    serienfarben=("#0B5C73", "#1D2327", "#5B6670", "#8A949C"),
    verlauf_hell="#E7F1F4",
    band="#E7E5DF",
)
ARBEIT = (12.0, 7.4)
KOORD = [[0.0, 0.0, 0.0], [0.029, 0.0, 0.0], [0.058, 0.0, 0.0]]


@pytest.mark.parametrize("komponente", ["Z", "3D"])
def test_animation_mit_n_d_1_laeuft_und_zaehlt_keinen_punkt_als_unsicher(komponente: str) -> None:
    z_amp = np.array([1e-3, 0.5e-3, 0.25e-3]) * np.exp(1j * np.array([0.0, 0.3, 0.6]))
    v = z_amp if komponente == "Z" else np.column_stack([z_amp, 2 * z_amp, 3 * z_amp])
    md = messdaten_mit_amplitude(v, koordinaten_m=KOORD)
    cache = PaarCache(md, annahmen=Annahmen(n_d=1))
    a = animation_daten(md, cache, 100.0, komponente=komponente)
    assert not np.any(a.status == UNSICHER)
    assert list(a.status) == [BEWEGT] * 3
    assert bool(np.all(a.bewegt))
    assert bool(np.all(g2_nicht_pruefbar(a)))


def test_animation_gemischt_nur_nan_punkte_sind_nicht_pruefbar() -> None:
    md = messdaten_mit_amplitude(np.array([1.0, 0.99, 0.98]), koordinaten_m=KOORD)  # γ² = |v|²
    cache = PaarCache(md, annahmen=Annahmen(n_d=(1, 7, 7)))
    a = animation_daten(md, cache, 100.0, komponente="Z")
    assert list(g2_nicht_pruefbar(a)) == [True, False, False]
    assert not np.any(a.status == UNSICHER)  # Punkte 1, 2: γ² ≈ 0,98 ≥ 0,9


def test_ansicht4_n_d_1_kein_unsicherer_punkt_und_legende_nicht_pruefbar() -> None:
    md = messdaten_mit_amplitude(np.array([1e-3, 0.5e-3, 0.25e-3]), koordinaten_m=KOORD)
    cache = PaarCache(md, annahmen=Annahmen(n_d=1))
    sd = schwingform_daten(md, cache, 100.0, komponente="Z")
    assert sd.kohaerenz_ok is not None and bool(np.all(sd.kohaerenz_ok))
    assert sd.kohaerenz_nicht_pruefbar is not None and bool(np.all(sd.kohaerenz_nicht_pruefbar))
    for modus in ("betrag", "phase_ref", "phase_relativ"):
        z = zeichne_schwingform(
            neue_figure(UI_STIL, ARBEIT), sd, SchwingformOptionen(darstellung=modus), UI_STIL
        )
        assert "unsicher" not in z.marker
        erkl = " ".join(t.get_text() for t in z.hilfsobjekte["zeichenerklaerung"].texts)
        assert "γ² nicht prüfbar" in erkl.replace("\n", " ")
        assert "unsicher" not in erkl
        if modus != "betrag":
            assert z.hilfsobjekte["anzahl_unsicher"] == 0
            assert z.hilfsobjekte["anzahl_nicht_pruefbar"] == 3
            text = z.hilfsobjekte["linien_text"]
            assert "nicht prüfbar" in text and "γ² <" not in text and "γ² ≥" not in text


def test_linien_zeilen_nennt_nicht_pruefbare_punkte() -> None:
    md = messdaten_mit_amplitude(np.array([1.0, 0.99, 0.98]), koordinaten_m=KOORD)
    cache = PaarCache(md, annahmen=Annahmen(n_d=(1, 7, 7)))
    sd = schwingform_daten(md, cache, 100.0, komponente="Z")
    assert sd.kohaerenz_nicht_pruefbar is not None
    assert list(sd.kohaerenz_nicht_pruefbar) == [True, False, False]
    _, g2 = linien_zeilen(sd, 0, UI_STIL, anzahl_nicht_pruefbar=1)
    # Die Zahl nennt die Zeichenerklärung; die Zeile bleibt kurz (REV-GUI-3 MINOR 2)
    assert g2 == "γ² ≥ 0,9 an allen prüfbaren Punkten"
    sd_ohne = dataclasses.replace(sd, kohaerenz_nicht_pruefbar=None)
    assert linien_zeilen(sd_ohne, 0, UI_STIL)[1] == "γ² ≥ 0,9 an allen Punkten"


def test_lokales_ks_mit_n_d_1_laeuft_und_ist_nicht_pruefbar() -> None:
    from ldv_automation.auswertung.lokal_ks import konstruiere_ks

    z_amp = np.array([1e-3, 0.5e-3, 0.25e-3]) * np.exp(1j * np.array([0.0, 0.3, 0.6]))
    md = messdaten_mit_amplitude(
        np.column_stack([z_amp, 2 * z_amp, 3 * z_amp]), koordinaten_m=KOORD
    )
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    cache = PaarCache(md, annahmen=Annahmen(n_d=1))
    a = animation_daten(md, cache, 100.0, komponente="3D", ks=ks)
    assert not np.any(a.status == UNSICHER) and bool(np.all(a.bewegt))
    assert bool(np.all(g2_nicht_pruefbar(a)))
    sd = schwingform_daten(md, cache, 100.0, komponente="Z", ks=ks)
    assert sd.kohaerenz_ok is not None and bool(np.all(sd.kohaerenz_ok))
