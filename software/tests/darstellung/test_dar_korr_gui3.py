"""KORR-GUI-3: Reste aus Re-Review REV-GUI-3 und Fachabnahme FA-GUI-2 (γ² = NaN, FG-08 3.2).

- MINOR 1 / M-1: „γ² nicht prüfbar“ gilt gegen die **bewertbaren** Punkte.
- MINOR 3: Mischfälle der Komponenten (NaN je Komponente verschieden, ``any`` gegen ``all``,
  nicht aktive Komponenten) in Animation, lokalem KS und Ansicht 4.
- MINOR 5 / M-2 (Nutzerentscheid): γ² = NaN bei ``n_d > 1`` (Autospektrum 0) ist **keine**
  fehlende Mittelung: der Punkt steht wie vor der Änderung (FG-04 A-1); nur ``n_d = 1`` bewegt.
- m-1: Der automatische Bezugspunkt bevorzugt prüfbare Punkte.
- NITPICK 6: Punkte mit Amplitude 0 zählen nicht als „bewegt, nicht prüfbar“.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pytest
from dar_animation_hilfen import KohaerenzCache, messdaten_mit_amplitude
from matplotlib.figure import Figure

from ldv_automation.auswertung.annahmen import Annahmen
from ldv_automation.auswertung.lokal_ks import konstruiere_ks
from ldv_automation.darstellung.animation3d import AnimationsOptionen, zeichne_animation
from ldv_automation.darstellung.animation_daten import (
    BEWEGT,
    NULL,
    UNSICHER,
    animation_daten,
    g2_nicht_pruefbar,
)
from ldv_automation.darstellung.auswahl import PaarCache, schwingform_daten, standard_bezug
from ldv_automation.darstellung.bild import neue_figure
from ldv_automation.darstellung.schwingform import (
    SchwingformOptionen,
    linien_zeilen,
    zeichne_schwingform,
)
from ldv_automation.darstellung.stil import THESIS_STIL, Plotstil

KOORD = [[0.0, 0.0, 0.0], [0.029, 0.0, 0.0], [0.058, 0.0, 0.0]]
UI_STIL = Plotstil(
    haupt="#0B5C73",
    serienfarben=("#0B5C73", "#1D2327", "#5B6670", "#8A949C"),
    verlauf_hell="#E7F1F4",
    band="#E7E5DF",
)


def _v3d() -> np.ndarray:
    z = np.array([1e-3, 0.5e-3, 0.25e-3]) * np.exp(1j * np.array([0.0, 0.3, 0.6]))
    return np.column_stack([z, 2 * z, 3 * z])


def _texte(daten: object) -> str:
    fig = Figure(figsize=(9.0, 5.6))
    z = zeichne_animation(fig, daten, AnimationsOptionen(), THESIS_STIL)  # type: ignore[arg-type]
    return " ".join(" ".join(z.alle_texte()).split())


# --- MINOR 1 / M-1: bewertbare Punkte -----------------------------------------------------------


def test_linien_zeilen_vergleicht_mit_bewertbaren_punkten() -> None:
    md = messdaten_mit_amplitude(np.array([1.0, 0.99, 0.98]), koordinaten_m=KOORD)
    sd = schwingform_daten(md, PaarCache(md, annahmen=Annahmen(n_d=1)), 100.0, komponente="Z")
    # 3 Punkte, einer ungültig: die zwei bewertbaren sind beide nicht prüfbar
    assert linien_zeilen(sd, 0, UI_STIL, 2, 2)[1] == "γ² nicht prüfbar"
    assert linien_zeilen(sd, 0, UI_STIL, 2, 3)[1] == "γ² ≥ 0,9 an allen prüfbaren Punkten"
    # ein prüfbarer bewertbarer Punkt: nicht der Sonderfall
    assert linien_zeilen(sd, 0, UI_STIL, 2, 3)[1] != "γ² nicht prüfbar"


@pytest.mark.parametrize("modus", ["phase_ref", "phase_relativ"])
def test_ansicht4_n_d_1_mit_ungueltigem_punkt_nennt_nicht_pruefbar(
    modus: Literal["phase_ref", "phase_relativ"],
) -> None:
    md = messdaten_mit_amplitude(np.array([1e-3, 0.5e-3, 0.25e-3]), koordinaten_m=KOORD)
    annahmen = Annahmen(n_d=1, gueltig=(True, True, False))
    sd = schwingform_daten(md, PaarCache(md, annahmen=annahmen), 100.0, komponente="Z")
    z = zeichne_schwingform(
        neue_figure(UI_STIL, (12.0, 7.4)), sd, SchwingformOptionen(darstellung=modus), UI_STIL
    )
    assert z.hilfsobjekte["anzahl_nicht_pruefbar"] == 2
    text = z.hilfsobjekte["linien_text"]
    assert text.endswith("γ² nicht prüfbar")
    assert "γ² ≥" not in text


# --- MINOR 3: Mischfälle der Komponenten ----------------------------------------------------------

#: Punkt 0: NaN nur in X; Punkt 1: NaN in Y und Z unter der Schwelle; Punkt 2: NaN in X und Z
NAN = [[1, 0, 0], [0, 1, 0], [1, 0, 1]]
OK = [[1, 1, 1], [1, 1, 0], [1, 1, 1]]


def test_animation_3d_gemischte_komponenten() -> None:
    md = messdaten_mit_amplitude(_v3d(), koordinaten_m=KOORD)
    a = animation_daten(md, KohaerenzCache(md, ok=OK, nan=NAN), 100.0, komponente="3D")
    # Punkt 1: Z widerlegt die Phase, NaN in Y hebt das nicht auf (nicht „alle ok“)
    assert list(a.status) == [BEWEGT, UNSICHER, BEWEGT]
    assert list(a.bewegt) == [True, False, True]
    assert bool(a.grund_3d_unvollstaendig[1])
    # NaN in nur einer von drei Komponenten genügt (any, nicht all)
    assert list(a.kohaerenz_fehlt) == [True, True, True]  # type: ignore[arg-type]
    assert list(g2_nicht_pruefbar(a)) == [True, False, True]  # Punkt 1 steht


def test_animation_einzelkomponente_nicht_aktive_komponenten_zaehlen_nicht() -> None:
    md = messdaten_mit_amplitude(_v3d(), koordinaten_m=KOORD)
    # X: Punkt 0 NaN, Punkt 1 unter der Schwelle; Z ist überall in Ordnung
    cache = KohaerenzCache(
        md, ok=[[1, 1, 1], [0, 1, 1], [1, 1, 1]], nan=[[1, 0, 0], [0, 0, 0], [0, 0, 0]]
    )
    a = animation_daten(md, cache, 100.0, komponente="Z")
    assert list(a.status) == [BEWEGT] * 3
    assert list(a.kohaerenz_fehlt) == [False] * 3  # type: ignore[arg-type]
    assert not np.any(g2_nicht_pruefbar(a))
    ax = animation_daten(md, cache, 100.0, komponente="X")
    assert list(ax.status) == [BEWEGT, UNSICHER, BEWEGT]
    assert list(ax.kohaerenz_fehlt) == [True, False, False]  # type: ignore[arg-type]


def test_lokales_ks_gemischte_komponenten() -> None:
    md = messdaten_mit_amplitude(_v3d(), koordinaten_m=KOORD)
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    cache = KohaerenzCache(md, ok=OK, nan=NAN)
    a = animation_daten(md, cache, 100.0, komponente="3D", ks=ks)
    # jede lokale Komponente hängt von allen drei Ursprungskomponenten ab:
    # eine widerlegte genügt (all), eine fehlende genügt für „nicht prüfbar“ (any)
    assert list(a.status) == [BEWEGT, UNSICHER, BEWEGT]
    assert list(g2_nicht_pruefbar(a)) == [True, False, True]
    for k in ("X", "Y", "Z"):
        ae = animation_daten(md, cache, 100.0, komponente=k, ks=ks)
        assert list(ae.status) == [BEWEGT, UNSICHER, BEWEGT]
        assert list(g2_nicht_pruefbar(ae)) == [True, False, True]


def test_ansicht4_gemischte_komponenten_im_lokalen_ks_und_ohne() -> None:
    md = messdaten_mit_amplitude(_v3d(), koordinaten_m=KOORD)
    cache = KohaerenzCache(md, ok=OK, nan=NAN)
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    lokal = schwingform_daten(md, cache, 100.0, komponente="Z", ks=ks)
    assert lokal.kohaerenz_ok is not None and lokal.kohaerenz_nicht_pruefbar is not None
    assert list(lokal.kohaerenz_ok) == [True, False, True]  # all über die drei Komponenten
    assert list(lokal.kohaerenz_nicht_pruefbar) == [True, True, True]  # any über die drei
    # ohne KS zählt nur die gewählte Komponente (Z: Punkt 2 NaN, Punkt 1 unter der Schwelle)
    z = schwingform_daten(md, cache, 100.0, komponente="Z")
    assert z.kohaerenz_ok is not None and z.kohaerenz_nicht_pruefbar is not None
    assert list(z.kohaerenz_ok) == [True, False, True]
    assert list(z.kohaerenz_nicht_pruefbar) == [False, False, True]
    x = schwingform_daten(md, cache, 100.0, komponente="X")
    assert x.kohaerenz_nicht_pruefbar is not None
    assert list(x.kohaerenz_nicht_pruefbar) == [True, False, True]


# --- MINOR 5 / M-2: NaN bei n_d > 1 (Autospektrum 0) ist keine fehlende Mittelung ----------------


def test_nan_bei_n_d_groesser_1_steht_und_nennt_keine_fehlende_mittelung() -> None:
    # γ² = |v|² ≥ 0,9 an allen Punkten und Komponenten (AP = 1, Referenzleistung 1)
    v = 0.99 * np.exp(1j * np.array([[0.0, 0.1, 0.2], [0.3, 0.4, 0.5], [0.6, 0.7, 0.8]]))
    md = messdaten_mit_amplitude(v, koordinaten_m=KOORD)
    md.ap["Vib X"][0, :] = 0.0  # Kanal ohne Signal: γ² = 0/0 = NaN trotz Mittelung
    md.cp[("Vib X", "Ref1")][0, :] = 0.0
    cache = PaarCache(md, annahmen=Annahmen(n_d=7))
    assert np.isnan(cache.paar("Vib X", "Ref1").frf.kohaerenz[0, 7])
    a = animation_daten(md, cache, 100.0, komponente="3D")
    assert a.status[0] == UNSICHER and not a.bewegt[0]  # steht: „3D unvollständig“
    assert bool(a.grund_3d_unvollstaendig[0])
    assert not np.any(g2_nicht_pruefbar(a))
    text = _texte(a)
    assert "keine Mittelung" not in text and "3D unvollständig" in text
    # Ansicht 4 (Komponente X): wie vor der Änderung unsicher, nicht „nicht prüfbar“
    sd = schwingform_daten(md, cache, 100.0, komponente="X")
    assert sd.kohaerenz_ok is not None and sd.kohaerenz_nicht_pruefbar is not None
    assert not sd.kohaerenz_ok[0] and not sd.kohaerenz_nicht_pruefbar[0]


def test_nan_je_punkt_n_d_entscheidet_nur_n_d_1_bewegt() -> None:
    md = messdaten_mit_amplitude(_v3d(), koordinaten_m=KOORD)
    nan = [[1, 1, 1], [1, 1, 1], [0, 0, 0]]
    cache = KohaerenzCache(md, nan=nan, n_d=(1, 7, 7))
    a = animation_daten(md, cache, 100.0, komponente="3D")
    assert list(a.status) == [BEWEGT, UNSICHER, BEWEGT]
    assert list(g2_nicht_pruefbar(a)) == [True, False, False]
    assert "keine Mittelung: bewegt (1)" in _texte(a)


# --- m-1: Bezugspunkt bevorzugt prüfbare Punkte --------------------------------------------------


def test_bezugspunkt_bevorzugt_pruefbare_punkte() -> None:
    md = messdaten_mit_amplitude(np.array([1.0, 0.99, 0.98]), koordinaten_m=KOORD)
    cache = PaarCache(md, annahmen=Annahmen(n_d=(1, 7, 7)))  # γ² = |v|²: Punkt 0 ohne γ²
    a = animation_daten(md, cache, 100.0, komponente="Z")
    assert a.bezug_index == 1  # größtes |v| unter den prüfbaren Punkten (nicht Punkt 0)
    sd = schwingform_daten(md, cache, 100.0, komponente="Z")
    assert standard_bezug(sd) == 1


def test_bezugspunkt_nimmt_nicht_pruefbaren_punkt_wenn_nichts_anderes_da_ist() -> None:
    md = messdaten_mit_amplitude(np.array([1.0, 0.99, 0.98]), koordinaten_m=KOORD)
    cache = PaarCache(md, annahmen=Annahmen(n_d=1))
    assert animation_daten(md, cache, 100.0, komponente="Z").bezug_index == 0
    assert standard_bezug(schwingform_daten(md, cache, 100.0, komponente="Z")) == 0


def test_bezugspunkt_3d_bevorzugt_pruefbare_punkte() -> None:
    v = np.column_stack([np.array([1.0, 0.99, 0.98]) * (1 + 0j)] * 3)
    md = messdaten_mit_amplitude(v, koordinaten_m=KOORD)
    cache = KohaerenzCache(md, nan=[[1, 1, 1], [0, 0, 0], [0, 0, 0]], n_d=1)
    assert animation_daten(md, cache, 100.0, komponente="3D").bezug_index == 1


# --- NITPICK 6: Amplitude 0 ist in Ruhe -----------------------------------------------------------


def test_punkt_mit_amplitude_null_zaehlt_nicht_als_bewegt_nicht_pruefbar() -> None:
    md = messdaten_mit_amplitude(np.array([1e-3, 0.0, 0.25e-3]), koordinaten_m=KOORD)
    a = animation_daten(md, PaarCache(md, annahmen=Annahmen(n_d=1)), 100.0, komponente="Z")
    assert a.status[1] == NULL
    assert list(g2_nicht_pruefbar(a)) == [True, False, True]
    assert "keine Mittelung: bewegt (2)" in _texte(a)


# --- m-2: Textalternative und Tabelle ------------------------------------------------------------


def test_beschreibung_und_tabelle_nennen_nicht_pruefbare_punkte() -> None:
    from ldv_automation.gui.animation_steuerung import (
        beschreibung_animation,
        tabelle_auslenkungen,
    )

    md = messdaten_mit_amplitude(np.array([1e-3, 0.0, 0.25e-3]), koordinaten_m=KOORD)
    a = animation_daten(md, PaarCache(md, annahmen=Annahmen(n_d=1)), 100.0, komponente="Z")
    text = beschreibung_animation(a, 0.0, None, THESIS_STIL)
    assert "2 bewegt, γ² nicht prüfbar (keine Mittelung)" in text  # Punkt 1 (Amplitude 0) nicht
    zeilen = tabelle_auslenkungen(a, 0.0, 1.0, THESIS_STIL).zeilen
    status = [z[1] for z in zeilen]
    assert status[0] == "bewegt, γ² nicht prüfbar (keine Mittelung)"
    assert status[1] == "in Ruhe (Amplitude 0)"
    voll = animation_daten(md, KohaerenzCache(md), 100.0, komponente="Z")
    assert "nicht prüfbar" not in beschreibung_animation(voll, 0.0, None, THESIS_STIL)
