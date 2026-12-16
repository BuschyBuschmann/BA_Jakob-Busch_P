"""R-070, Etappe K2: Anbindung des lokalen KS an Schwingform, Spektrum, FRF und Animation.

Synthetische Messdaten ``dar_daten.synthetische_messdaten`` (6 Punkte, 3D-CPH und H1, Moden 10 und
20 Hz). Der Kern ``lokal_ks`` ist in ``tests/auswertung/test_aw_lokal_ks.py`` an den Sollwerten von
FG-06 geprüft; hier gilt:

- ``ks=None`` ändert nichts (Regression, ``array_equal`` gegen den Kern ohne den Parameter),
- mit ``ks`` ist jede Ausgabe gleich ``R·D·(Rohwerte)`` aus dem Kern (Relation, rtol 1e-12:
  Rundung 1e-16 mal Summe dreier Produkte),
- nicht transformierbare Größen (√AP, Kohärenz, H2) liefern Fehler bzw. NaN statt einer Zahl.
"""

from __future__ import annotations

import math

import dar_daten as dd
import numpy as np
import pytest

from ldv_automation.auswertung import Messdaten
from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.auswertung.bezug3d import bahnellipse
from ldv_automation.auswertung.gesamt import schwingform_aus
from ldv_automation.auswertung.lokal_ks import (
    LokalesKs,
    drehe_nach_lokal,
    drehe_orte,
    konstruiere_ks,
)
from ldv_automation.auswertung.mittel import punktmittel_betrag
from ldv_automation.darstellung.animation_daten import animation_daten
from ldv_automation.darstellung.auswahl import (
    TEXT_KS_LEISTUNG,
    DarstellungsFehler,
    PaarCache,
    frf_daten,
    spektrum_daten,
)

TOL_REL = 1e-12
KANAELE = ("Vib X", "Vib Y", "Vib Z")
D90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])  # 90° um z


def _normale(theta_deg: float, phi_deg: float) -> np.ndarray:
    t, p = math.radians(theta_deg), math.radians(phi_deg)
    return np.array([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)])


@pytest.fixture(scope="module")
def md() -> Messdaten:
    return dd.synthetische_messdaten()


@pytest.fixture(scope="module")
def ks() -> LokalesKs:
    # beliebig geneigt, damit alle neun Koeffizienten von R·D ungleich 0 sind
    return konstruiere_ks(
        _normale(37.0, 110.0), annahmen2=AnnahmenStufe2(drehung_komponenten=D90.tolist())
    )


# --- schwingform_aus --------------------------------------------------------------------------


def test_schwingform_ks_none_ist_bitgleich(md: Messdaten) -> None:
    a = schwingform_aus(md, 10.0, referenz="Ref1")
    b = schwingform_aus(md, 10.0, referenz="Ref1", ks=None)
    assert a.amplitude is not None and b.amplitude is not None
    assert np.array_equal(a.amplitude, b.amplitude)
    assert np.array_equal(a.betrag, b.betrag)
    assert a.hinweise == b.hinweise and a.annahmen == b.annahmen


@pytest.mark.parametrize("quelle", ["cph", "h1"])
def test_schwingform_ks_ist_r_d_mal_rohwerte(md: Messdaten, ks: LokalesKs, quelle: str) -> None:
    roh = schwingform_aus(md, 10.0, referenz="Ref1", quelle=quelle)  # type: ignore[arg-type]
    lokal = schwingform_aus(md, 10.0, referenz="Ref1", quelle=quelle, ks=ks)  # type: ignore[arg-type]
    assert roh.amplitude is not None and lokal.amplitude is not None
    soll = roh.amplitude @ (ks.drehung @ ks.d).T
    assert np.allclose(lokal.amplitude, soll, rtol=TOL_REL, atol=0.0)
    assert np.allclose(lokal.betrag, np.abs(lokal.amplitude), rtol=0.0, atol=0.0)
    # Betrag und Ellipse sind invariant (FG-06 3.3); Kürzung bei auslenkung_min: rtol 1e-10
    assert np.allclose(lokal.betrag_3d_psv, roh.betrag_3d_psv, rtol=TOL_REL, atol=0.0)
    assert np.allclose(lokal.auslenkung_max, roh.auslenkung_max, rtol=1e-10, atol=0.0)
    # auslenkung_min ist eine Differenz fast gleicher Zahlen (Kürzung ~ sqrt(eps) vom Maximum)
    atol_min = 1e-7 * float(np.max(roh.auslenkung_max))
    assert np.allclose(lokal.auslenkung_min, roh.auslenkung_min, rtol=0.0, atol=atol_min)
    assert lokal.einheit == roh.einheit and lokal.linie == roh.linie
    # Hinweise und Annahmen des KS kommen zu denen der Schwingform
    assert set(ks.hinweise) <= set(lokal.hinweise)
    assert {e.nr for e in lokal.annahmen} >= {"M12", "M13"}


def test_schwingform_ks_bahnellipse_achse_dreht_mit(md: Messdaten, ks: LokalesKs) -> None:
    roh = schwingform_aus(md, 10.0, referenz="Ref1")
    lokal = schwingform_aus(md, 10.0, referenz="Ref1", ks=ks)
    assert roh.amplitude is not None and lokal.amplitude is not None
    m = ks.matrix
    n_glob = np.tile(ks.normale, (md.anzahl_punkte, 1))
    n_lokal = np.tile([0.0, 0.0, 1.0], (md.anzahl_punkte, 1))
    e_ref = np.array([0.0, 0.0, 1.0])
    # Rohwerte nach D ins Geometrie-KS, dort mit n; lokal mit z' = (0, 0, 1) und e_ref' = R e_ref
    v_geo = roh.amplitude @ ks.d.T
    eg = bahnellipse(v_geo, n_glob, e_ref=e_ref)
    el = bahnellipse(lokal.amplitude, n_lokal, e_ref=ks.drehung @ e_ref)
    assert np.allclose(eg.auslenkung_max, el.auslenkung_max, rtol=TOL_REL, atol=0.0)
    assert np.array_equal(eg.drehsinn, el.drehsinn)
    gut = np.isfinite(eg.achse_max[:, 0])
    assert gut.any()
    assert np.allclose(
        el.achse_max[gut], eg.achse_max[gut] @ ks.drehung.T, rtol=0.0, atol=1e-9
    )  # R e_max; Kürzung der Richtung: 1e-9
    assert m.shape == (3, 3)


def test_schwingform_ks_verlangt_komponentenreihenfolge_xyz() -> None:
    md = dd.synthetische_messdaten()
    ks = konstruiere_ks([0.0, 0.0, 1.0])
    with pytest.raises(ValueError, match="Reihenfolge"):
        schwingform_aus(md, 10.0, referenz="Ref1", ks=ks, komponenten=("Vib Z", "Vib Y", "Vib X"))
    # ohne ks bleibt jede Reihenfolge erlaubt
    schwingform_aus(md, 10.0, referenz="Ref1", komponenten=("Vib Z", "Vib Y", "Vib X"))


def test_schwingform_ks_ohne_phase_ist_fehler() -> None:
    ohne = dd.synthetische_messdaten(referenz=False)
    with pytest.raises(ValueError, match="nicht transformierbar"):
        schwingform_aus(ohne, 10.0, ks=konstruiere_ks([0.0, 0.0, 1.0]))
    # ohne ks läuft die Leistungsschwingform wie bisher
    assert not schwingform_aus(ohne, 10.0).phase_gueltig


# --- spektrum_daten ---------------------------------------------------------------------------


def test_spektrum_ks_none_ist_bitgleich(md: Messdaten) -> None:
    a = spektrum_daten(md, PaarCache(md), punkt=2)
    b = spektrum_daten(md, PaarCache(md), punkt=2, ks=None)
    assert a.lokal is None and b.lokal is None
    for ka, kb in zip(a.kurven, b.kurven, strict=True):
        assert ka.beschriftung == kb.beschriftung and np.array_equal(ka.y, kb.y)
    assert a.hinweise == b.hinweise and a.bezeichnung == b.bezeichnung


def test_spektrum_ks_punkt_und_mittel(md: Messdaten, ks: LokalesKs) -> None:
    cache = PaarCache(md)
    roh = np.stack([cache.paar(k, "Ref1").paar.cph for k in KANAELE], axis=1)  # (P, 3, K)
    lokal = drehe_nach_lokal(roh, ks, achse=1)
    s = spektrum_daten(md, cache, punkt=2, ks=ks)
    assert s.lokal is ks
    assert [k.beschriftung for k in s.kurven] == ["x'", "y'", "z'", "3D"]
    assert [k.schluessel for k in s.kurven] == ["X", "Y", "Z", "3D"]
    for c in range(3):
        assert np.allclose(s.kurven[c].y, np.abs(lokal[2, c]), rtol=TOL_REL, atol=0.0)
    # 3D-Betrag ist drehinvariant
    s0 = spektrum_daten(md, PaarCache(md), punkt=2)
    assert np.allclose(s.kurven[3].y, s0.kurven[3].y, rtol=TOL_REL, atol=0.0)
    assert set(ks.hinweise) <= set(s.hinweise)
    assert ks.text not in s.bezeichnung  # Legendentitel kurz: KS steht im Stempel (Kleinkram 5a)
    # Mittel: Betragsmittel nach der Transformation neu gebildet (nicht R·Mittel)
    m = spektrum_daten(md, cache, punkt=None, komponenten=("X", "Y", "Z"), ks=ks)
    for c in range(3):
        soll = punktmittel_betrag(lokal[:, c, :], cache.gueltig()).mittel_betrag
        assert soll is not None
        assert np.allclose(m.kurven[c].y, soll, rtol=TOL_REL, atol=0.0)
    arithm = np.abs(np.mean(lokal[:, 0, :], axis=0))
    assert not np.allclose(m.kurven[0].y, arithm, rtol=1e-3)
    # Einzelkomponente wählt nur diese Kurve und stimmt mit der Vollauswahl überein
    z = spektrum_daten(md, cache, punkt=2, komponenten=("Z",), ks=ks)
    assert [k.schluessel for k in z.kurven] == ["Z"]
    assert np.array_equal(z.kurven[0].y, s.kurven[2].y)


def test_spektrum_ks_leistung_ist_darstellungsfehler(md: Messdaten, ks: LokalesKs) -> None:
    with pytest.raises(DarstellungsFehler, match="√AP") as info:
        spektrum_daten(md, PaarCache(md), punkt=2, groesse="leistung", ks=ks)
    assert str(info.value) == TEXT_KS_LEISTUNG
    # ohne ks bleibt √AP erlaubt
    assert spektrum_daten(md, PaarCache(md), punkt=2, groesse="leistung").groesse == "leistung"


# --- frf_daten --------------------------------------------------------------------------------


def test_frf_ks_none_ist_bitgleich(md: Messdaten) -> None:
    a = frf_daten(PaarCache(md), "Vib Z", "Ref1", punkt=3)
    b = frf_daten(PaarCache(md), "Vib Z", "Ref1", punkt=3, ks=None)
    for feld in ("betrag_h1", "betrag_h2", "kohaerenz", "phase_rad"):
        assert np.array_equal(getattr(a, feld), getattr(b, feld))
    assert a.lokal is None and a.hinweise == ()


def test_frf_ks_h1_transformiert_h2_und_kohaerenz_ohne_wert(md: Messdaten, ks: LokalesKs) -> None:
    cache = PaarCache(md)
    h1 = np.stack([cache.paar(k, "Ref1").frf.h1 for k in KANAELE], axis=1)  # (P, 3, K)
    lokal = drehe_nach_lokal(h1, ks, achse=1)
    for c, kanal in enumerate(KANAELE):
        f = frf_daten(cache, kanal, "Ref1", punkt=4, ks=ks)
        assert f.lokal is ks and f.antwort == kanal
        assert np.allclose(f.betrag_h1, np.abs(lokal[4, c]), rtol=TOL_REL, atol=0.0)
        assert f.phase_rad is not None
        assert np.allclose(np.exp(1j * f.phase_rad), np.exp(1j * np.angle(lokal[4, c])), atol=1e-12)
        # nicht transformierbar: keine Zahl, die man mit der Ursprungs-Größe verwechseln könnte
        assert np.isnan(f.betrag_h2).all() and np.isnan(f.kohaerenz).all()
        assert f.betrag_h2.shape == f.betrag_h1.shape == f.kohaerenz.shape
        assert any("H2 und Kohärenz" in h for h in f.hinweise)
        assert set(ks.hinweise) <= set(f.hinweise)
    # Mittel: Betragsmittel der transformierten H1
    m = frf_daten(cache, "Vib Z", "Ref1", punkt=None, ks=ks)
    soll = punktmittel_betrag(lokal[:, 2, :], cache.paar("Vib Z", "Ref1").paar.gueltig)
    assert soll.mittel_betrag is not None
    assert np.allclose(m.betrag_h1, soll.mittel_betrag, rtol=TOL_REL, atol=0.0)
    assert m.phase_rad is None and m.ist_mittel and m.punktzahl == int(soll.n_mittel.max())
    assert m.punktzahl_text == str(m.punktzahl)


def test_frf_ks_fehler(md: Messdaten, ks: LokalesKs) -> None:
    with pytest.raises(DarstellungsFehler, match="nur die Kanäle Vib X"):
        frf_daten(PaarCache(md), "Ref1", "Ref1", punkt=0, ks=ks)
    with pytest.raises(DarstellungsFehler, match="Punkt 99 existiert nicht"):
        frf_daten(PaarCache(md), "Vib Z", "Ref1", punkt=99, ks=ks)
    with pytest.raises(DarstellungsFehler, match="Kein Kreuzspektrum"):
        frf_daten(PaarCache(md), "Vib Z", "Ref2", punkt=0, ks=ks)


# --- animation_daten --------------------------------------------------------------------------


def test_animation_ks_none_ist_bitgleich(md: Messdaten) -> None:
    a = animation_daten(md, PaarCache(md), 10.0, komponente="3D")
    b = animation_daten(md, PaarCache(md), 10.0, komponente="3D", ks=None)
    assert a.lokal is None
    assert np.array_equal(a.amplitude_v, b.amplitude_v)
    assert np.array_equal(a.amplitude_anim, b.amplitude_anim, equal_nan=True)
    assert np.array_equal(a.koordinaten_m, md.punkte.koordinaten_m)
    assert np.array_equal(a.kohaerenz, b.kohaerenz, equal_nan=True)
    assert a.annahmen == b.annahmen and a.hinweise == b.hinweise


def test_animation_ks_dreht_amplituden_und_orte(md: Messdaten) -> None:
    ks_p = konstruiere_ks(
        _normale(37.0, 110.0), punkt=3, label=103, ursprung_m=md.punkte.koordinaten_m[3]
    )
    roh = animation_daten(md, PaarCache(md), 10.0, komponente="3D")
    a = animation_daten(md, PaarCache(md), 10.0, komponente="3D", ks=ks_p)
    assert a.lokal is ks_p
    assert np.allclose(a.amplitude_v, roh.amplitude_v @ ks_p.matrix.T, rtol=TOL_REL, atol=0.0)
    # Orte: r' = R (r - r_p0), D wirkt nicht auf Orte (Nutzerentscheidung 2026-12-16)
    assert np.array_equal(a.koordinaten_m, drehe_orte(md.punkte.koordinaten_m, ks_p))
    assert np.allclose(a.koordinaten_m[3], 0.0, atol=0.0)
    # Abstände sind drehinvariant: Nachbarabstände aus den Originalorten
    assert a.d_nn_m == roh.d_nn_m and a.n_dup == roh.n_dup
    # Kohärenz je lokaler Komponente nicht definiert; Maske aus allen drei Ursprungskomponenten
    assert np.isnan(a.kohaerenz).all()
    assert a.kohaerenz_min == roh.kohaerenz_min
    assert np.array_equal(
        a.kohaerenz_ok, np.repeat(np.all(roh.kohaerenz_ok, axis=1)[:, None], 3, 1)
    )
    assert np.array_equal(a.bewegt, roh.bewegt)
    # M12 und M13 stammen aus dem KS (D ist angewendet): je ein Eintrag
    assert [e.nr for e in a.annahmen if e.nr in ("M12", "M13")] == ["M12", "M13"]
    assert set(ks_p.hinweise) <= set(a.hinweise)
    # Position am Bild: Ruhelage plus Auslenkung im lokalen KS
    pos = a.positionen(0.0, 1.0)
    assert pos.shape == a.koordinaten_m.shape


def test_animation_ks_einzelkomponente_und_status(md: Messdaten, ks: LokalesKs) -> None:
    # Ein Punkt unkohärent in X: jede lokale Komponente hängt von X ab → Punkt ist unsicher
    from dar_animation_hilfen import KohaerenzCache, messdaten_mit_amplitude

    v = np.array([[1 + 0j, 0.5j, 0.2], [0.3, 1j, 0.1 + 0.1j], [0.2, 0.2, 1.0]])
    daten = messdaten_mit_amplitude(
        v, koordinaten_m=np.array([[0.0, 0, 0], [0.1, 0, 0], [0.2, 0, 0]])
    )
    ok = np.array([[True, True, True], [False, True, True], [True, True, True]])
    cache = KohaerenzCache(daten, ok=ok)
    a = animation_daten(daten, cache, 100.0, komponente="Z", ks=ks)
    assert not a.bewegt[1] and a.bewegt[0] and a.bewegt[2]
    assert a.grund_3d_unvollstaendig[1]
    roh = animation_daten(daten, cache, 100.0, komponente="Z")
    assert roh.bewegt[1]  # ohne ks reicht die Komponente Z
    assert np.array_equal(a.achsen_aktiv, [False, False, True])


def test_animation_ks_ohne_phase_ist_darstellungsfehler(ks: LokalesKs) -> None:
    ohne = dd.synthetische_messdaten(referenz=False)
    with pytest.raises(DarstellungsFehler):
        animation_daten(ohne, PaarCache(ohne), 10.0, ks=ks)
