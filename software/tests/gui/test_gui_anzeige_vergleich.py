"""Ansicht 6 „Vergleich“, Qt-freie Logik (B1: UI-3, UI-4, UI-6, UI-7, UI-13, UI-15, UI-19).

Zustandstabelle, Eingabeprüfung, Hinweispriorität und Veraltet-Vergleich von
:mod:`ldv_automation.gui.anzeige_vergleich` sowie die Texte von :mod:`.daten_vergleich`.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from ldv_automation.auswertung.jobs import VergleichErgebnis
from ldv_automation.auswertung.kennwerte import (
    Kennwerttabelle,
    KennwertZeile,
    KennwertZelle,
    MacPaar,
)
from ldv_automation.auswertung.vergleich import HINWEIS_PHASENKONVENTION
from ldv_automation.gui import anzeige_vergleich as av
from ldv_automation.gui.anzeige_aktionen import AKTIONS_TASTEN, tasten_konflikte
from ldv_automation.gui.anzeige_auswerten import ANSICHT_NAMEN
from ldv_automation.gui.daten_auswerten import KENNZEICHEN_TEXT
from ldv_automation.gui.daten_vergleich import (
    TEXT_MODE_NICHT_GEFUNDEN,
    VERGLEICH_KENNZEICHEN_TEXT,
    kennwert_zeilen,
    mac_kennzeichen_text,
    mac_zeilen,
)
from ldv_automation.gui.tokens import symbol

Z = av.VergleichZustand


def mac_paar(
    *,
    x: int = 0,
    y: int = 1,
    n: int = 20,
    kennzeichen: tuple[str, ...] = (),
    hinweise: tuple[str, ...] = (),
    ohne: tuple[int, ...] = (),
    nan: bool = False,
) -> MacPaar:
    m = np.full((2, 2), np.nan) if nan else np.array([[0.9, 0.1], [0.1, 0.8]])
    return MacPaar(
        index_x=x,
        index_y=y,
        zeilen=(1, 2),
        matrix=m,
        auto_x=m.copy(),
        auto_y=m.copy(),
        n_gemeinsam=n,
        n_freiheitsgrade=n,
        n_ausgeschlossen=0,
        ohne_partner_x=ohne,
        ohne_partner_y=(),
        mac_3d=False,
        kennzeichen=kennzeichen,
        hinweise=hinweise,
    )


def ergebnis(*macs: MacPaar, warn_n: int = 10) -> VergleichErgebnis:
    zelle = KennwertZelle(
        f_hz=10.0,
        zeta=0.01,
        band_u_hz=9.0,
        band_o_hz=11.0,
        methode="Spitzen",
        amplitude=1.0,
        einheit="m/s/N",
        n_punkte=4,
        kennzeichen=(),
        f_quelle="Stufe 1",
        spitze=0,
    )
    tabelle = Kennwerttabelle(
        paar=("Vib Z", "Ref1"),
        namen=("A", "B", "C"),
        zeilen=(KennwertZeile(nummer=1, repraesentant_hz=10.0, zellen=(zelle, None), hinweise=()),),
        df_tol_hz=1.0,
        f_art="Stufe 1",
        hinweise=(),
    )
    return VergleichErgebnis(
        tabelle=tabelle,
        mac=macs,
        namen=("A", "B", "C"),
        sha256=("a" * 64, "b" * 64, "c" * 64),
        paar=("Vib Z", "Ref1"),
        df_tol_faktor=2.0,
        warn_n=warn_n,
        paare=tuple((m.index_x, m.index_y) for m in macs),
    )


# --- Eingabe (UI-6, UI-7) -------------------------------------------------------------------


def test_standardwerte_und_texte() -> None:
    assert (av.FAKTOR_STANDARD, av.WARN_N_STANDARD) == ("2", "10")
    assert av.TEXT_NICHT_BELEGT == "Vorgabe, nicht belegt, einstellbar"
    assert av.quellen_text(("Vib Z", "Ref1")) == (
        "Kanalpaar: Vib Z / Ref1 · Formen aus: cph · Passpunkte: keine"
    )


@pytest.mark.parametrize(("text", "wert"), [("2", 2.0), ("2,5", 2.5), (" 0 ", 0.0), ("1e1", 10.0)])
def test_faktor_gueltig(text: str, wert: float) -> None:
    ergebnis_wert, fehler = av.faktor_aus_text(text)
    assert ergebnis_wert == pytest.approx(wert, rel=0, abs=1e-12) and fehler == ""


@pytest.mark.parametrize("text", ["", "abc", "-0,1", "nan", "inf", "-inf", "1,2,3"])
def test_faktor_ungueltig(text: str) -> None:
    wert, fehler = av.faktor_aus_text(text)
    assert wert is None and fehler


@pytest.mark.parametrize(("text", "wert"), [("10", 10), ("2", 2), (" 15 ", 15)])
def test_warn_n_gueltig(text: str, wert: int) -> None:
    assert av.warn_n_aus_text(text) == (wert, "")


@pytest.mark.parametrize("text", ["", "1", "0", "-3", "2,5", "2.0", "x", "1e1"])
def test_warn_n_ungueltig(text: str) -> None:
    wert, fehler = av.warn_n_aus_text(text)
    assert wert is None and fehler


# --- Zustand und Bedienbarkeit (UI-3, UI-4, UI-9, UI-10) ------------------------------------


def ansicht(**kw: object) -> av.VergleichAnsicht:
    basis: dict[str, object] = {
        "zustand": Z.LEER,
        "n_bereit": 2,
        "n_gewaehlt": 2,
        "paar_vorhanden": True,
        "faktor_fehler": "",
        "warn_fehler": "",
        "sekunden": 0,
        "ergebnis": None,
        "fehlertext": None,
        "veraltet": False,
    }
    basis.update(kw)
    return av.baue_ansicht(**basis)  # type: ignore[arg-type]


def test_leertexte_und_berechnen_gesperrt() -> None:
    a = ansicht(n_gewaehlt=0)
    assert a.leer_text == "Noch kein Vergleich. Wähle links zwei Messungen und starte „Berechnen“."
    assert not a.berechnen.aktiv and a.berechnen.grund == "Mindestens zwei Messungen wählen"
    assert ansicht(n_bereit=1, n_gewaehlt=0).leer_text == (
        "Zum Vergleichen mindestens zwei Messungen öffnen."
    )
    assert ansicht().berechnen.aktiv
    kein_paar = ansicht(paar_vorhanden=False)
    assert (
        not kein_paar.berechnen.aktiv and kein_paar.berechnen.grund == "Kein Kanalpaar mit Referenz"
    )
    fehler = ansicht(faktor_fehler="falsch")
    assert not fehler.berechnen.aktiv and fehler.berechnen.grund == "falsch"
    assert not ansicht(warn_fehler="falsch").berechnen.aktiv


def test_laeuft_sperrt_berechnen_und_parameter_abbrechen_aktiv() -> None:
    a = ansicht(zustand=Z.LAEUFT, sekunden=7)
    assert not a.berechnen.aktiv and a.abbrechen_aktiv and not a.auswahl_aktiv and a.laeuft
    assert a.fortschritt_text == "Berechnung läuft … 7 s"
    ruhe = ansicht()
    assert not ruhe.abbrechen_aktiv and ruhe.auswahl_aktiv and not ruhe.laeuft


def test_fertig_abgebrochen_fehler() -> None:
    assert ansicht(zustand=Z.FERTIG, ergebnis=ergebnis(mac_paar())).fortschritt_text == (
        f"{symbol('fertig')} Vergleich fertig"
    )
    ab = ansicht(zustand=Z.ABGEBROCHEN)
    assert ab.leer_text == "Berechnung abgebrochen. Es liegen keine Ergebnisse vor."
    assert ab.fortschritt_text == "" and ab.hinweis is None
    fehler = ansicht(zustand=Z.FEHLER, fehlertext="boom")
    assert fehler.hinweis is not None
    assert fehler.hinweis.text == f"{symbol('fehler')} Berechnung fehlgeschlagen: boom"
    assert [k.schluessel for k in fehler.hinweis.knoepfe] == ["wiederholen"]
    assert fehler.hinweis.knoepfe[0].text == "Erneut versuchen"


def test_veraltet_nur_mit_ergebnis() -> None:
    assert ansicht(zustand=Z.FERTIG, ergebnis=ergebnis(mac_paar()), veraltet=True).veraltet
    assert not ansicht(zustand=Z.LEER, veraltet=True).veraltet
    assert av.TEXT_VERALTET == "Ergebnis veraltet, neu berechnen"


# --- Hinweispriorität (UI-13) ---------------------------------------------------------------


def test_hinweise_wortlaut_und_prioritaet() -> None:
    w = symbol("warnung")
    assert av.hinweis_waehlen(ergebnis(mac_paar()), None) is None
    phase = mac_paar(nan=True, n=0, hinweise=(HINWEIS_PHASENKONVENTION,))
    h = av.hinweis_waehlen(
        ergebnis(phase, mac_paar(x=0, y=2, n=1, kennzeichen=("zu_wenige_punkte",))), None
    )
    assert h is not None and h.text == f"{w} MAC nicht berechnet: Phasenkonvention verschieden"
    zu_wenig = av.hinweis_waehlen(
        ergebnis(mac_paar(n=1, kennzeichen=("zu_wenige_punkte", "wenige_punkte"))), None
    )
    assert zu_wenig is not None
    assert zu_wenig.text == f"{w} Zu wenige gemeinsame Punkte (1). MAC nicht berechnet."
    wenig = av.hinweis_waehlen(
        ergebnis(mac_paar(n=5, kennzeichen=("wenige_punkte",)), warn_n=12), None
    )
    assert wenig is not None
    assert wenig.text == (
        f"{w} Nur 5 gemeinsame Punkte (Warngrenze 12). Der MAC ist wenig aussagekräftig."
    )
    ohne = av.hinweis_waehlen(ergebnis(mac_paar(ohne=(3, 4, 5))), None)
    assert ohne is not None
    assert ohne.text == f"{w} A/B: 3 Punkte nur in A (nicht im MAC)"
    # Fehler hat Vorrang vor allem
    fehler = av.hinweis_waehlen(ergebnis(phase), "kaputt")
    assert fehler is not None and fehler.fall == "v1"


def test_hinweis_ohne_partner_je_paar_und_seite() -> None:
    w = symbol("warnung")
    p1 = dataclasses.replace(mac_paar(x=0, y=1, ohne=(3, 4)), ohne_partner_y=(9,))
    p2 = dataclasses.replace(mac_paar(x=1, y=2), ohne_partner_y=(5,))
    leer = mac_paar(x=0, y=2)
    erg = dataclasses.replace(ergebnis(p1, leer, p2), namen=("A", "B", "C"))
    h = av.hinweis_waehlen(erg, None)
    assert h is not None and h.fall == "v5"
    assert h.text == f"{w} A/B: 2 Punkte nur in A, 1 nur in B; B/C: 1 Punkt nur in C (nicht im MAC)"


def test_hinweis_andere_ursache_ohne_mac_nennt_den_kernhinweis() -> None:
    kein_paar = mac_paar(nan=True, n=0, hinweise=("Kanalpaar fehlt in Messung B: Spalte leer",))
    h = av.hinweis_waehlen(ergebnis(kein_paar), None)
    assert h is not None and "Kanalpaar fehlt in Messung B" in h.text


def test_hinweise_nie_urteil() -> None:
    for kz in ((), ("wenige_punkte",), ("zu_wenige_punkte",), ("formen_abhaengig",)):
        h = av.hinweis_waehlen(ergebnis(mac_paar(kennzeichen=kz, ohne=(1,))), None)
        text = (h.text if h is not None else "").lower()
        assert "ähnlich" not in text and "gleich" not in text.replace("gemeinsame", "")


# --- Eingabestempel (UI-15) -----------------------------------------------------------------


def stempel(e: VergleichErgebnis, **kw: object) -> bool:
    basis: dict[str, object] = {
        "namen": e.namen,
        "shas": e.sha256,
        "paar": e.paar,
        "faktor": e.df_tol_faktor,
        "warn_n": e.warn_n,
        "paare": e.paare,
    }
    basis.update(kw)
    return av.ist_veraltet(e, **basis)  # type: ignore[arg-type]


def test_ist_veraltet_je_abweichung() -> None:
    e = ergebnis(mac_paar(), mac_paar(x=0, y=2))
    assert not stempel(e)
    assert (
        av.ist_veraltet(None, namen=(), shas=(), paar=None, faktor=None, warn_n=None, paare=())
        is False
    )
    assert stempel(e, namen=("A", "B", "X"))
    assert stempel(e, shas=("a" * 64, "b" * 64, "d" * 64))
    assert stempel(e, paar=("Vib X", "Ref1"))
    assert stempel(e, faktor=2.5) and stempel(e, faktor=None)
    assert stempel(e, warn_n=11) and stempel(e, warn_n=None)
    assert stempel(e, paare=((0, 1),))
    assert not stempel(e, faktor=2.0 + 1e-15)


def test_paarliste() -> None:
    assert av.paarliste(1, False) == () and av.paarliste(2, True) == ((0, 1),)
    assert av.paarliste(3, False) == ((0, 1), (0, 2))
    assert av.paarliste(3, True) == ((0, 1), (0, 2), (1, 2))
    assert av.paar_text(("A", "B", "C"), 1, 2) == "Paar B gegen C"


# --- Daten und Tasten -------------------------------------------------------------------------


def test_kennzeichentexte_deutsch_und_kennzeichen_unveraendert() -> None:
    assert set(KENNZEICHEN_TEXT) == {
        "aufloesungsbegrenzt",
        "ueberlappend",
        "nachbarmode",
        "kohaerenz_niedrig",
    }
    for schluessel in ("wenige_punkte", "zu_wenige_punkte", "formen_abhaengig"):
        assert schluessel in VERGLEICH_KENNZEICHEN_TEXT
        assert "_" not in VERGLEICH_KENNZEICHEN_TEXT[schluessel]
    text = mac_kennzeichen_text(("wenige_punkte", "formen_abhaengig"))
    assert "wenige_punkte" not in text and "formen_abhaengig" not in text and text
    assert mac_kennzeichen_text(()) == ""


def test_tooltips_nicht_gefundene_mode_und_nan() -> None:
    e = ergebnis(mac_paar(nan=True, n=0, hinweise=("Grund eins", "Grund zwei")))
    zeile = kennwert_zeilen(e.tabelle)[0]
    assert zeile.zellen[9] == "–" and zeile.tooltips[9] == TEXT_MODE_NICHT_GEFUNDEN
    assert zeile.tooltips[1] == "" and len(zeile.tooltips) == len(zeile.zellen)
    mz = mac_zeilen(e.mac[0])[0]
    assert mz.zellen[1] == "–" and mz.tooltips[1] == "Grund eins; Grund zwei"
    ok = mac_zeilen(mac_paar())[0]
    assert ok.zellen[1] == "0,900" and ok.tooltips[1] == ""
    assert math.isnan(mz.sortwerte[1])  # type: ignore[arg-type]


def test_taste_ansicht_6_und_kein_konflikt() -> None:
    assert AKTIONS_TASTEN["ansicht_6"] == ("Ctrl+6", "Strg+6")
    assert tasten_konflikte() == ()
    assert ANSICHT_NAMEN[6] == "Vergleich"
