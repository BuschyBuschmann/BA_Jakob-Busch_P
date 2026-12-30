"""Darstellung der Qualitäts- und Konsistenzmaße (R-079, FG-09 Abschnitt 6): Struktur und Texte."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

import dar_daten as dd
import numpy as np
import pytest
from matplotlib.figure import Figure

from ldv_automation.auswertung import Annahmen, Auswertung, werte_aus
from ldv_automation.auswertung import qualitaet as q
from ldv_automation.auswertung.spitzen import Spitze
from ldv_automation.darstellung import qualitaet as dq
from ldv_automation.darstellung.auswahl import DarstellungsFehler
from ldv_automation.darstellung.stil import THESIS_STIL, Plotstil

PAAR = ("Vib Z", "Ref1")
URTEILE = ("gut", "schlecht", "in Ordnung", "bestanden", " MPC", "Eigenform ")
"""In der Ausgabe verbotene Wörter (FG-09 Abschnitt 6)."""


def _aw(**annahmen: Any) -> Auswertung:
    rauschen = np.array([1e-12, 1e-12, 1e-2, 1e-12, 1e-12, 1e-12])
    daten = dd.synthetische_messdaten(n_vib_je_punkt=rauschen)
    return werte_aus(daten, annahmen=Annahmen(**annahmen))


@pytest.fixture(scope="module")
def aw() -> Auswertung:
    return _aw(gueltig=[True, False, True, True, True, True])


def _karte(aw: Auswertung, **kw: Any) -> q.Kohaerenzkarte:
    return q.kohaerenzkarte(aw, PAAR, 10.0, **kw)


def _fig() -> Figure:
    return Figure(figsize=(9.0, 5.6), dpi=100)


@pytest.mark.parametrize(
    ("wert", "stellen", "soll"),
    [
        (0.99996, 3, "> 0,999"),
        (1.0, 3, "1,000"),
        (1.0 - 1e-15, 3, "1,000"),
        (0.9994, 3, "0,999"),
        (0.997, 2, "> 0,99"),
        (0.0, 3, "0,000"),
        (math.nan, 3, "–"),
    ],
)
def test_masszahl_text(wert: float, stellen: int, soll: str) -> None:
    assert dq.masszahl_text(wert, stellen) == soll


@pytest.mark.parametrize(
    ("anteil", "soll"),
    [
        (3.2e-4, "0,03 %"),
        (1e-6, "< 0,01 %"),
        (0.99999, "> 99,99 %"),
        (0.0, "0,00 %"),
        (1.0, "100,00 %"),
        (math.nan, "–"),
    ],
)
def test_prozent_text(anteil: float, soll: str) -> None:
    assert dq.prozent_text(anteil) == soll


def test_karte_feste_skala_und_kennzeichnung(aw: Auswertung) -> None:
    karte = _karte(aw, nur_1d=True)
    z = dq.zeichne_kohaerenzkarte(_fig(), karte, dq.KartenOptionen(), THESIS_STIL)
    punkte = z.marker["punkte"]
    assert punkte.get_clim() == (0.0, 1.0)
    np.testing.assert_array_equal(punkte.get_array(), karte.kohaerenz[karte.gueltig])
    assert len(z.marker["ungueltig"].get_offsets()) == 1
    assert len(z.marker["unter_min"].get_xdata()) == karte.zusammenfassung.n_unter == 1
    assert "nicht_bestimmbar" not in z.marker
    assert z.hilfsobjekte["farbleiste"].ax.get_ylabel() == "Kohärenz γ² [1]"
    text = " ".join(z.hilfsobjekte["angaben"].get_text().split())
    assert "Kohärenz γ² [1], Vib Z/Ref1, 10,000 Hz" in text
    assert "(Punkt 102) · 1 von 5 unter 0,9 · 0 nicht bestimmbar · 1 ungültig" in text
    assert "Mittelungen 7, Zufallsniveau 1/n_d 0,143" in text
    assert dq.FUSS_KOHAERENZ in text
    z.figure.draw_without_rendering()
    box = z.hilfsobjekte["angaben"].get_window_extent()
    achse = z.achsen[0].get_tightbbox()
    assert achse is not None and box.y1 <= achse.y0 and box.y0 >= 0  # kein Überdecken


def test_karte_3d_und_band(aw: Auswertung) -> None:
    karte = _karte(aw, band_hz=(5.0, 25.0))
    assert karte.band is not None
    linie = dq.karten_texte(karte)
    assert linie[0].startswith("kohärenter Leistungsanteil") and "Vib X/Y/Z zu Ref1" in linie[0]
    median = dq.karten_texte(karte, "band_median")
    assert median[0].startswith("Median") and "im Band 5 bis 25 Hz (41 Linien)" in median[0]
    z = dq.zeichne_kohaerenzkarte(
        _fig(), karte, dq.KartenOptionen(groesse="band_median", ebene="xz"), THESIS_STIL
    )
    np.testing.assert_array_equal(z.marker["punkte"].get_array(), karte.band.median[karte.gueltig])
    assert z.achsen[0].get_ylabel() == "z [m]"
    z = dq.zeichne_kohaerenzkarte(
        _fig(), karte, dq.KartenOptionen(groesse="band_anteil", punktlabels=False), THESIS_STIL
    )
    assert z.marker["punkte"].get_clim() == (0.0, 100.0) and "unter_min" not in z.marker
    np.testing.assert_allclose(
        z.marker["punkte"].get_array(), 100 * karte.band.anteil[karte.gueltig], rtol=1e-15
    )
    assert z.hilfsobjekte["farbleiste"].ax.get_ylabel() == "Anteil Linien [%]"
    assert "punktlabels" not in z.hilfsobjekte


def test_karte_band_fehlt_und_optionen(aw: Auswertung) -> None:
    fig = _fig()
    with pytest.raises(DarstellungsFehler, match="ohne Band"):
        dq.zeichne_kohaerenzkarte(
            fig, _karte(aw), dq.KartenOptionen(groesse="band_median"), THESIS_STIL
        )
    assert fig.axes == []
    with pytest.raises(ValueError, match="Größe"):
        dq.KartenOptionen(groesse="xx")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Ebene"):
        dq.KartenOptionen(ebene="zz")  # type: ignore[arg-type]


def test_karte_nicht_bestimmbar_und_nicht_verfuegbar() -> None:
    karte = _karte(_aw(n_d=1))
    z = dq.zeichne_kohaerenzkarte(_fig(), karte, dq.KartenOptionen(), THESIS_STIL)
    assert len(z.marker["nicht_bestimmbar"].get_offsets()) == dd.P
    assert "eine Mittelung" in z.hilfsobjekte["angaben"].get_text()
    z.figure.draw_without_rendering()
    ohne = werte_aus(dd.synthetische_messdaten(referenz=False))
    z = dq.zeichne_kohaerenzkarte(_fig(), _karte(ohne), dq.KartenOptionen(), THESIS_STIL)
    assert z.marker == {} and "nicht verfügbar" in z.texte[0].get_text()


def test_karte_dichte_und_doppelte_punkte(aw: Auswertung) -> None:
    karte = _karte(aw)
    orte = karte.koordinaten_m.copy()
    orte[1] = orte[0]
    z = dq.zeichne_kohaerenzkarte(
        Figure(figsize=(2.6, 2.6), dpi=100),
        replace(karte, koordinaten_m=orte),
        dq.KartenOptionen(),
        THESIS_STIL,
    )
    assert any("identischen Koordinaten" in h for h in z.hinweise)
    assert any("Punktlabels ausgeblendet" in h for h in z.hinweise)


# --- AutoMAC ----------------------------------------------------------------------------------


def _spitze(k: int, *kennzeichen: str) -> Spitze:
    f, n = dd.DF_HZ * (k + 1), math.nan
    return Spitze(
        k=k, f_k_hz=f, f_sp_hz=f, hoehe=1.0, breite_3db_hz=n, q=n, zeta=n, f_l_hz=n, f_r_hz=n,
        delta=0.0, kennzeichen=kennzeichen,
    )  # fmt: skip


def test_auto_mac_bild(aw: Auswertung) -> None:
    am = q.auto_mac_spitzen(aw, PAAR, [_spitze(19), _spitze(39)])
    am = replace(am, matrix=np.array([[1.0, 0.25], [0.25, np.nan]]))
    fig = _fig()
    z = dq.zeichne_auto_mac(fig, am, THESIS_STIL, n_spitzen_gesamt=9)
    bild = z.hilfsobjekte["matrix"]
    assert bild.get_clim() == (0.0, 1.0)
    np.testing.assert_array_equal(np.ma.filled(bild.get_array(), -1), [[1, 0.25], [0.25, -1]])
    assert [t.get_text() for t in z.hilfsobjekte["zellen"]] == ["1,00", "0,25", "0,25", "–"]
    ax = z.achsen[0]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["10,000", "20,000"]
    assert ax.get_xlabel() == ax.get_ylabel() == "Frequenz [Hz]"
    titel = z.hilfsobjekte["farbleiste"].ax.get_ylabel()
    assert titel == "AutoMAC der Betriebsschwingformen [1]"
    text = " ".join(z.hilfsobjekte["angaben"].get_text().split())
    assert "Auswahl: 2 von 9 Spitzen · größtes Nebenelement" in text
    assert "(10,000 und 20,000 Hz)" in text
    assert "5 Punkte, N = 15 (X, Y, Z), Quelle CPH, Zufallsniveau 1/N = 0,067" in text
    assert "wenige Punkte" in text and dq.FUSS_AUTO_MAC in text
    # erneutes Zeichnen in dieselbe Figure verkleinert das Bild nicht
    lage = ax.get_position().bounds
    z2 = dq.zeichne_auto_mac(fig, am, THESIS_STIL, n_spitzen_gesamt=9)
    np.testing.assert_allclose(z2.achsen[0].get_position().bounds, lage, rtol=0, atol=1e-9)


def test_auto_mac_viele_formen_eine_und_keine(aw: Auswertung) -> None:
    viele = q.auto_mac_spitzen(aw, PAAR, [_spitze(k) for k in range(40)])
    z = dq.zeichne_auto_mac(_fig(), viele, THESIS_STIL)
    assert z.hilfsobjekte["zellen"] == [] and len(z.achsen[0].get_xticks()) == 20
    eine = dq.auto_mac_texte(q.auto_mac_spitzen(aw, PAAR, [_spitze(19)]))
    assert eine[0] == "1 Spitze · größtes Nebenelement –"
    leer = dq.zeichne_auto_mac(_fig(), q.auto_mac_spitzen(aw, PAAR, []), THESIS_STIL)
    assert leer.texte[0].get_text() == "keine Spitze"


# --- Zeilen -----------------------------------------------------------------------------------


def _masse(**kw: Any) -> q.AntriebspunktMasse:
    basis: dict[str, Any] = {
        "verfuegbar": True, "antwort": "Ref2", "referenz": "Ref1", "art": "akzeleranz",
        "r": 3.2e-4, "u": 0.99968, "n_werte": 214980, "d": np.zeros(2), "d_zufall": np.zeros(2),
        "d_median": 0.019, "d_maximum": 0.087, "label_maximum": 132, "d_zufall_median": 0.01,
        "d_zufall_maximum": 0.016, "n_punkte": 135, "band_hz": (0.625, 1000.0),
        "n_linien": 1592, "polaritaet_offen": True,
        "hinweise": ("Polarität Ref1/Ref2 ungeklärt (M8)",),
    }  # fmt: skip
    return q.AntriebspunktMasse(**(basis | kw))


def test_antriebspunkt_zeilen() -> None:
    zeilen = dict(dq.antriebspunkt_zeilen(_masse()))
    assert zeilen["Vorzeichen Re{Y} ≥ 0"] == "0,03 % von 214980 Werten (ganze Achse)"
    assert zeilen["einheitliches Vorzeichen"] == "99,97 %"
    assert zeilen["Streuung der Antriebspunkt-FRF über den Scan"] == (
        "Median 1,9 %, Maximum 8,7 % (Punkt 132); aus Zufallsfehler erwartet: "
        "Median 1,0 %, Maximum 1,6 %"
    )
    assert zeilen["Grundlage der Streuung"] == ("135 Punkte, 1592 Linien im Band 0,625 bis 1000 Hz")
    assert "M8" in zeilen["Hinweis"] and zeilen["Bedeutung"] == dq.FUSS_ANTRIEBSPUNKT


def test_antriebspunkt_zeilen_nan_und_nicht_verfuegbar() -> None:
    nan = math.nan
    leer = _masse(r=nan, u=nan, n_werte=0, d_median=nan, d_maximum=nan, label_maximum=None,
                  hinweise=())  # fmt: skip
    zeilen = dict(dq.antriebspunkt_zeilen(leer))
    assert zeilen["einheitliches Vorzeichen"] == "–" and "Hinweis" not in zeilen
    assert "Median –, Maximum –;" in zeilen["Streuung der Antriebspunkt-FRF über den Scan"]
    fehlt = dq.antriebspunkt_zeilen(_masse(verfuegbar=False, hinweise=("nicht verfügbar: x",)))
    assert fehlt == (("Antriebspunkt", "Ref2/Ref1"), ("Hinweis", "nicht verfügbar: x"))


def test_form_zeilen(aw: Auswertung) -> None:
    formen = q.form_kennwerte(aw, PAAR, [_spitze(19, "nachbarmode")])
    ((f, c, delta, unter, kennzeichen),) = dq.form_zeilen(formen)
    assert (f, c, delta, unter) == ("10,000", "1,000", "0,0", str(formen[0].n_unter))
    assert kennzeichen == "Nachbarmode, wenige Punkte"
    assert len(dq.KOPF_FORMEN) == 5
    eins = q.form_kennwerte(_aw(n_d=1), PAAR, [_spitze(19)])
    assert dq.form_zeilen(eins)[0][3] == "0 (6 nicht bestimmbar)"


def test_dezimalpunkt_und_keine_urteile(aw: Auswertung) -> None:
    karte = _karte(aw, band_hz=(5.0, 25.0))
    am = q.auto_mac_spitzen(aw, PAAR, [_spitze(19), _spitze(39)])
    texte = [
        *dq.karten_texte(karte),
        *dq.karten_texte(karte, "band_median"),
        *dq.karten_texte(karte, "band_anteil"),
        *dq.auto_mac_texte(am),
        *(" ".join(z) for z in dq.antriebspunkt_zeilen(_masse())),
        dq.FUSS_FORMEN,
        q.UEBERSCHRIFT,
    ]
    for wort in URTEILE:
        assert not any(wort in t for t in texte), wort
    punkt = dq.karten_texte(karte, dezimalkomma=False)
    assert "10.000 Hz" in punkt[0]
    z = dq.zeichne_kohaerenzkarte(_fig(), karte, dq.KartenOptionen(), Plotstil(dezimalkomma=False))
    assert "10.000 Hz" in z.hilfsobjekte["angaben"].get_text()
