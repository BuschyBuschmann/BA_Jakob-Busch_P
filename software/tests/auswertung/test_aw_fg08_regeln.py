"""Referenzfälle FG-08 Abschnitt 9 (Annahmen je Datei) an synthetischen Daten.

Sollwerte aus ``in_progress/fachgrundlagen/FG-08_annahmen_je_datei.md``; Toleranz rtol 1e-9 für
geschlossene Formeln, NaN, Texte und Wahrheitswerte exakt. Die Fälle an der Beispieldatei stehen
in ``test_aw_fg08_datei.py``.
"""

from __future__ import annotations

import dataclasses
import json
import math
import pickle
import tracemalloc
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import aw_referenz as ref
import beispiel_svd
import numpy as np
import pytest

from ldv_automation.auswertung import Auswertung, werte_aus
from ldv_automation.auswertung import annahmen_datei as ad
from ldv_automation.auswertung import dateiangaben as da
from ldv_automation.auswertung.annahmen import (
    STATUS_ACHSE_DATEI,
    STATUS_ACHSE_WIDERSPRUCH,
    STATUS_NUR_BEISPIELDATEI,
    STATUS_P07,
    STATUS_P07_WIDERSPRUCH,
    Annahmen,
    SchwellenStufe2,
)
from ldv_automation.auswertung.baender import (
    HINWEIS_OBERGRENZE,
    HINWEIS_PEAK_HOLD,
    STATUS_OBERGRENZE,
    band_amplitude,
    band_ap,
    band_frf,
    w_rbw_aus_fenster,
)
from ldv_automation.auswertung.daten import Herkunft, Messdaten, bereite_paar
from ldv_automation.auswertung.export import exportiere, sha256_datei
from ldv_automation.auswertung.frf import (
    HINWEIS_ND_UNBEKANNT,
    FrfErgebnis,
    berechne_frf,
    gewicht,
    zufallsfehler,
)
from ldv_automation.auswertung.gesamt import _status_nach_pruefung
from ldv_automation.auswertung.modenfit import schaetze_daempfung
from ldv_automation.auswertung.plausibilitaet import (
    Pruefergebnis,
    p10_punktstatus,
    p12_mittelung,
    p13_fenster,
)
from ldv_automation.auswertung.punktstatus import ist_gueltig, offene_bits
from ldv_automation.auswertung.spitzen import AUFLOESUNGSBEGRENZT, KOHAERENZ_NIEDRIG, Spitze
from ldv_automation.auswertung.svd_lesen import (
    BAND_INFO_GEPRUEFT,
    BAND_INFO_WIDERSPRUCH,
    MITTELUNG_TYPEN,
    Mittelung,
)
from ldv_automation.auswertung.vergleich import (
    kleinster_abstand,
    paare_spitzen,
    sigma_ohne_b1,
    vergleiche_messungen,
)

SHA = "ab" * 32
PAAR = ("Vib Z", "Ref1")


def _daten(g2: float, p: int = 1, k: int = 5) -> Messdaten:
    """Ein Paar Vib Z/Ref1 mit konstantem γ² und |H1| = 1."""
    eins = np.ones((p, k))
    d = ref.messdaten(
        frequenz_hz=np.arange(1.0, k + 1.0),
        ap={"Vib Z": eins / g2, "Ref1": eins},
        cp={PAAR: eins.astype(np.complex128)},
    )
    return _mit_sha(d)


def _mit_sha(d: Messdaten, sha: str = SHA) -> Messdaten:
    return dataclasses.replace(d, herkunft=Herkunft(pfad="x.svd", sha256=sha))


def _messung(
    mittelung: Mittelung | None,
    zaehler: list[int] | None = None,
    status: list[int] | None = None,
    band_info: str = BAND_INFO_GEPRUEFT,
    baender: dict[str, Any] | None = None,
) -> Any:
    felder: dict[str, Any] = {}
    if zaehler is not None:
        felder["feld_3c"] = np.array(zaehler, dtype=np.int64)
    if status is not None:
        felder["feld_04"] = np.array(status, dtype=np.int64)
    return SimpleNamespace(
        mittelung=mittelung,
        punkte=SimpleNamespace(statusfelder=felder),
        band_info=band_info,
        baender=baender or {},
    )


def _frf(d: Messdaten, a: Annahmen) -> FrfErgebnis:
    return berechne_frf(bereite_paar(d, *PAAR, a))


def _pruefung(a: Auswertung, pid: str) -> Pruefergebnis:
    return next(e for e in a.pruefungen if e.id == pid)


# --- Mittelung: RF-A1, A4, A6, A7 ------------------------------------------------------------


@pytest.mark.parametrize(
    ("n", "eps", "eps_g2", "w"),
    [
        (3, 0.1360827635, 0.0860662966, 54.0),
        (7, 0.0890870806, 0.0563436170, 126.0),
        (10, 0.0745355992, 0.0471404521, 180.0),
    ],
)
def test_rf_a1_formeln_und_weg_ueber_die_datei(n: int, eps: float, eps_g2: float, w: float) -> None:
    # rel 1e-9 bzw. halbe Einheit der letzten angegebenen Stelle (5e-11) der Sollwerte
    g2 = np.array([[0.9]])
    e1, phase, e2 = zufallsfehler(g2, n)
    assert e1[0, 0] == pytest.approx(eps, rel=1e-9) and phase[0, 0] == e1[0, 0]
    assert e2[0, 0] == pytest.approx(eps_g2, rel=1e-9)
    assert gewicht(g2, n)[0, 0] == pytest.approx(w, rel=1e-9)
    # Die Anzahl kommt aus der Datei, nicht aus der Voreinstellung 7
    d = _daten(0.9)
    frf = _frf(d, ad.annahmen_aus_messung(_messung(Mittelung(2, n), [n], [1]), d))
    np.testing.assert_allclose(frf.eps_betrag_h1, eps, rtol=1e-9)
    np.testing.assert_allclose(frf.gewicht, w, rtol=1e-9)


@pytest.mark.parametrize("art", [0, 3, 4])
def test_rf_a4_ohne_blockmittelung(art: int) -> None:
    d = _daten(1.0, p=2)
    a = ad.annahmen_aus_messung(_messung(Mittelung(art, 10), [10, 10], [1, 1]), d)
    assert a.n_d == (1, 1)  # unabhängig vom Feld „Anzahl“
    frf = _frf(d, a)
    assert frf.bezeichnung_h1 == "FRF"
    for feld in (frf.kohaerenz, frf.eps_betrag_h1, frf.sigma_phase_h1_rad, frf.gewicht):
        assert np.all(np.isnan(feld))
    assert p12_mittelung(a).status == "ok"
    # γ² roh 0,8: die Datei enthält doch gemittelte Spektren
    d2 = _daten(0.8, p=2)
    a2 = ad.annahmen_aus_messung(_messung(Mittelung(art, 10), [10, 10], [1, 1]), d2)
    assert p12_mittelung(a2).status == "fehler"
    assert a2.n_d == (None, None) and np.all(np.isnan(_frf(d2, a2).eps_betrag_h1))
    assert a2.status_von("M5", "n_d") == ad.STATUS_MITTELUNG_WIDERSPRUCH


def test_rf_a4_keine_spitze_als_unsicher_markiert() -> None:
    """γ² = NaN heißt „nicht prüfbar“, nicht „γ² unter der Schwelle“."""
    f = ref.FREQUENZ_HZ[:200]
    h = ref.mobilitaet_sdof(f)[None, :]
    d = _mit_sha(
        ref.messdaten(
            frequenz_hz=f,
            ap={"Vib Z": np.abs(h) ** 2, "Ref1": np.ones(h.shape)},
            cp={PAAR: h},
        )
    )
    aw = werte_aus(d, annahmen=ad.annahmen_aus_messung(_messung(Mittelung(0, 7), [7], [1]), d))
    spitzen = aw.paare[PAAR].spitzen
    assert spitzen.spitzen
    assert all(KOHAERENZ_NIEDRIG not in s.kennzeichen for s in spitzen.spitzen)
    assert any("nicht prüfbar" in t for t in spitzen.hinweise)


@pytest.mark.parametrize("art", [1, 2])
def test_rf_a6_mittelungszahl_je_punkt(art: int) -> None:
    m = [7, 25, 35, 36, 5, 1, 0, -1]
    n_d, hinweise = da.mittelungsregel(art, 7, m, 8, 0.5)
    assert n_d == (7, 25, 35, 7, 5, 1, None, None)
    text = " | ".join(hinweise)
    assert "an 1 Punkten über 5·7" in text and "2 Punkte mit weniger als 7" in text
    assert "2 Punkte ohne Mittelungszahl" in text and da.HINWEIS_SE in text
    d = _daten(0.9, p=8)
    frf = _frf(d, ad.annahmen_aus_messung(_messung(Mittelung(art, 7), m, [1] * 8), d))
    endlich = np.isfinite(frf.eps_betrag_h1[:, 0])
    assert endlich.tolist() == [True] * 5 + [False] * 3
    # m = 1: γ² ohne Aussage; m <= 0: n_d unbekannt, γ² bleibt
    assert np.isnan(frf.kohaerenz[:, 0]).tolist() == [False] * 5 + [True, False, False]
    assert frf.eps_betrag_h1[1, 0] == pytest.approx(math.sqrt(0.1 / (0.9 * 50)), rel=1e-9)


def test_rf_a7_mittelung_nicht_lesbar() -> None:
    d = _daten(0.9)
    a = ad.annahmen_aus_messung(_messung(None, [7], [1]), d)
    frf = _frf(d, a)
    for feld in (frf.eps_betrag_h1, frf.sigma_phase_h1_rad, frf.gewicht):
        assert np.all(np.isnan(feld))
    np.testing.assert_allclose(frf.kohaerenz, 0.9, rtol=1e-12)
    assert frf.bezeichnung_h1 == "H1"
    assert HINWEIS_ND_UNBEKANNT in frf.hinweise and da.HINWEIS_ART_UNLESBAR in frf.hinweise
    assert a.status_von("M5", "n_d") == "offen (nicht lesbar)"
    # γ² überall 1: wie ohne Mittelung behandeln (FG-08 3.4)
    d1 = _daten(1.0)
    frf1 = _frf(d1, ad.annahmen_aus_messung(_messung(None, [7], [1]), d1))
    assert frf1.bezeichnung_h1 == "FRF" and np.all(np.isnan(frf1.kohaerenz))


def test_p12_komplex_mit_kohaerenz_eins_warnt_und_ohne_kohaerenz_nicht_pruefbar() -> None:
    d = _daten(1.0)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d)
    assert p12_mittelung(a).status == "warnung" and a.n_d == (7,)
    ohne = _mit_sha(ref.messdaten(frequenz_hz=np.arange(1.0, 4.0), ap={"Vib Z": np.ones((1, 3))}))
    b = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), ohne)
    assert p12_mittelung(b).status == "nicht_pruefbar"
    assert p12_mittelung(Annahmen()).status == "nicht_pruefbar"


def test_p12_grenze_nur_ueber_gueltige_punkte() -> None:
    """Ein ungültiger Punkt mit γ² < 1 macht die Mittelungsart nicht unglaubwürdig."""
    d = _daten(1.0, p=2)
    d.ap["Vib Z"][1] = 2.0
    a = ad.annahmen_aus_messung(_messung(Mittelung(0, 7), [7, 7], [1, 0]), d)
    assert p12_mittelung(a).status == "ok" and a.n_d == (1, 1)


def test_ueberlappung_und_verschiedene_fenster_als_hinweis() -> None:
    d = _daten(0.9)
    protokoll = ad.Protokollangaben(
        fenster_codes={"Vibrometer 3D": 7, "Reference 1": 0}, ueberlappung_prozent=50.0
    )
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d, protokoll=protokoll)
    text = " | ".join(_frf(d, a).hinweise)
    assert da.HINWEIS_UEBERLAPPUNG in text and da.HINWEIS_FENSTER_VERSCHIEDEN in text


def test_protokoll_bestaetigt_mittelung_oder_meldet_widerspruch() -> None:
    d = _daten(0.9)
    m = _messung(Mittelung(2, 7), [7], [1])
    gleich = ad.annahmen_aus_messung(m, d, protokoll=ad.Protokollangaben(mittelungsart=2, anzahl=7))
    assert gleich.status_von("M5", "mittelung") == "bestätigt (Messprotokoll)"
    assert gleich.status_von("M5", "n_d") == "aus Datei gelesen (plausibel)"  # F1
    anders = ad.annahmen_aus_messung(
        m, d, protokoll=ad.Protokollangaben(mittelungsart=2, anzahl=10)
    )
    assert anders.status_von("M5", "mittelung").startswith("offen") and anders.n_d == (7,)
    assert anders.datei is not None and any("Anzahl 10" in t for t in anders.datei.hinweise)


@pytest.mark.parametrize(
    ("zaehler", "status", "erwartet"),
    [
        ([7, 25], [1, 1], "aus Datei gelesen (plausibel)"),
        ([7, -1], [1, 1], "aus Datei gelesen (plausibel)"),
        (None, [1, 1], "Annahme (eingestellte Anzahl)"),
        ([36, 99], [1, 1], "Annahme (eingestellte Anzahl)"),
        ([7, 36], [1, 1], "Annahme (eingestellte Anzahl an 1 von 2 gültigen Punkten)"),
        ([7, 36], [1, 0], "aus Datei gelesen (plausibel)"),  # nur gültige Punkte zählen
        ([-1, 0], [1, 1], "offen (keine Mittelungszahl je Punkt)"),
        ([-1, 7], [1, 0], "offen (keine Mittelungszahl je Punkt)"),
    ],
)
def test_status_n_d_folgt_dem_zaehlfeld(
    zaehler: list[int] | None, status: list[int], erwartet: str
) -> None:
    d = _daten(0.9, p=2)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), zaehler, status), d)
    assert a.status_von("M5", "n_d") == erwartet
    # ohne Blockmittelung folgt n_d = 1 aus der Mittelungsart, nicht aus dem Zählfeld
    d1 = _daten(1.0, p=2)
    aus = ad.annahmen_aus_messung(_messung(Mittelung(0, 7), zaehler, status), d1)
    assert aus.status_von("M5", "n_d") == "aus Datei gelesen (plausibel)"


def test_zaehlwerte_ungueltiger_punkte_zaehlen_nicht_mit(tmp_path: Path) -> None:
    d = _daten(0.9, p=6)
    m = _messung(Mittelung(2, 7), [8, 9, 3, -1, 36, 25], [1, 3, 4, 0, 16, 8])
    a = ad.annahmen_aus_messung(m, d)
    assert a.n_d == (8, 9, 3, None, 7, 25)  # je Punkt unverändert
    assert a.datei is not None and a.datei.hinweise == (da.HINWEIS_SE,)
    _, js = exportiere(werte_aus(d, annahmen=a), tmp_path / "e")
    k = json.loads(js.read_text(encoding="utf-8"))["konventionen"]
    assert (k["n_d_min"], k["n_d_max"], k["n_d_unbekannt"]) == (8, 9, 0)


# --- Punktstatus: RF-S1, S3, S4 --------------------------------------------------------------


def test_rf_s1_gueltigkeit_je_code() -> None:
    codes = [0, 1, 2, 3, 4, 5, 7, 8, 9, 11, 16, 17, 64, 128, 129, 256, 512, 513, 1024, 2049]
    codes += [16385, 33]
    assert [c for c in codes if ist_gueltig(c)] == [1, 2, 3, 2049]
    assert sorted(c for c in codes if offene_bits(c)) == [33, 512, 513, 1024, 2049, 16385]
    assert not ist_gueltig(-1) and offene_bits(-1)


def test_rf_s3_overrange_faellt_aus_dem_mittel() -> None:
    h = np.array([[1.0], [2.0], [9.0]])
    d = _mit_sha(
        ref.messdaten(
            frequenz_hz=np.array([1.0]),
            ap={"Vib Z": h**2 * 1.1, "Ref1": np.ones((3, 1))},
            cp={PAAR: h.astype(np.complex128)},
            delta_f_hz=1.0,
        )
    )
    aw = werte_aus(
        d, annahmen=ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7] * 3, [3, 1, 4]), d)
    )
    mittel = aw.paare[PAAR].mittel_h1
    assert mittel.mittel_betrag is not None
    assert mittel.mittel_betrag[0] == pytest.approx(1.5, rel=1e-12) and mittel.n_mittel[0] == 2
    p10 = _pruefung(aw, "P-10")
    assert p10.status == "hinweis" and "1 \u00d7 Overrange" in p10.grund and p10.wert == 1.0


def test_rf_s4_kein_gueltiger_punkt() -> None:
    d = _daten(0.9, p=2)
    aw = werte_aus(
        d,
        annahmen=ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [-1, -1], [0, 0]), d),
        baender=[(1.0, 3.0)],
    )
    assert _pruefung(aw, "P-10").status == "fehler"
    mittel = aw.paare[PAAR].mittel_h1.mittel_betrag
    assert mittel is not None and np.all(np.isnan(mittel))


@pytest.mark.parametrize(
    ("codes", "status", "m6"),
    [
        ([1, 3], "ok", ad.STATUS_M6_CODES),
        ([1, 2], "ok", ad.STATUS_M6_DOKU),
        ([1, 8], "hinweis", ad.STATUS_M6_DOKU),
        ([1, 2049], "hinweis", ad.STATUS_M6_OFFEN),  # gültig, aber offenes Bit
        ([1, 16385], "hinweis", ad.STATUS_M6_OFFEN),
        ([1, -1], "hinweis", "offen (nicht lesbar)"),
    ],
)
def test_p10_prueft_die_codes_der_datei(codes: list[int], status: str, m6: str) -> None:
    d = _daten(0.9, p=2)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7, 7], codes), d)
    p10 = p10_punktstatus(a, 2)
    assert p10.status == status and f"Code {codes[1]}" in p10.grund
    assert a.status_von("M6", "gueltig") == m6 and a.status_von("M6") == m6


def test_punktstatus_fehlt_ist_nie_ok() -> None:
    d = _daten(0.9)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7]), d)
    assert p10_punktstatus(a, 1).status == "hinweis"
    assert a.datei is not None and ad.HINWEIS_STATUS_FEHLT in a.datei.hinweise


# --- Fenster: RF-W1 bis W4, P-13 -------------------------------------------------------------

_N = 4000
_K = np.arange(_N)


def _cos_fenster(*koeffizienten: float) -> np.ndarray:
    summe = np.zeros(_N)
    for i, c in enumerate(koeffizienten):
        summe += (-1) ** i * c * np.cos(2 * np.pi * i * _K / _N)
    return summe


def _ap_sinus(fenster: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """AP eines Sinus A = 1 bei 100 Hz, N = 4000, f_s = 2500 Hz; Linien 1 bis 1600."""
    x = np.cos(2 * np.pi * 100.0 * _K / 2500.0 + 0.3)
    s = 2.0 / fenster.sum() * np.fft.rfft(fenster * x)[1:1601]
    return np.arange(1, 1601) * 0.625, np.abs(s) ** 2


HANN = _cos_fenster(0.5, 0.5)
FLAT_TOP = _cos_fenster(1.0, 1.93, 1.29, 0.388, 0.028)


@pytest.mark.parametrize(
    ("fenster", "w_soll", "rms", "rms_w1"),
    [
        (HANN, 1.5, 0.7071067812, 0.8660254038),
        (FLAT_TOP, 3.770164, 0.7071067812, 1.3729828841),
        (np.ones(_N), 1.0, 0.7071067812, 0.7071067812),
    ],
    ids=["hanning", "flat_top", "rechteck"],
)
def test_rf_w1_w2_sinus(fenster: np.ndarray, w_soll: float, rms: float, rms_w1: float) -> None:
    w = w_rbw_aus_fenster(fenster)
    assert w == pytest.approx(w_soll, abs=5e-7)  # halbe Einheit der letzten Stelle
    f, ap = _ap_sinus(fenster)
    richtig = band_ap(ap, f, 90.0, 110.0, annahmen=Annahmen(w_rbw=max(w, 1.0)))
    ohne = band_ap(ap, f, 90.0, 110.0, annahmen=Annahmen())
    assert richtig.rms is not None and float(richtig.rms) == pytest.approx(rms, rel=1e-9)
    assert ohne.rms is not None and float(ohne.rms) == pytest.approx(rms_w1, rel=1e-9)


def _baender_ap(b: float, kanal: str = "Vib Z", p: int = 1) -> dict[str, Any]:
    return {
        "S9": SimpleNamespace(
            titel="AP Geschwindigkeit²",
            kanaele=((kanal, "Geschwindigkeit", "m/s"),),
            werte=np.full(p, b),
        )
    }


def test_rf_w3_unbekanntes_fenster_ist_obergrenze(tmp_path: Path) -> None:
    d = _daten(0.9)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d)
    assert a.w_rbw == 1.0 and a.status_von("M5", "w_rbw") == da.STATUS_FENSTER_UNBEKANNT
    aw = werte_aus(d, annahmen=a, baender=[(1.0, 3.0)])
    baender = [b for b in aw.baender if b.groesse != "frf"]
    assert baender and all(b.obergrenze and b.status == STATUS_OBERGRENZE for b in baender)
    assert STATUS_OBERGRENZE == "Obergrenze, Fenster unbekannt"
    assert all(HINWEIS_OBERGRENZE in b.hinweise for b in baender)
    assert all("PSV nur für Rechteck" in b.kennzeichen()["rms_psv"]["art"] for b in baender)
    assert "≤" in baender[0].kennzeichen()["rms"]["art"]
    # Bandnorm der FRF hängt nicht vom Fenster ab
    assert all(not b.obergrenze and b.status == "" for b in aw.baender if b.groesse == "frf")
    # Export trägt den Status je Band und die Dateiangaben
    _, js = exportiere(aw, tmp_path / "e")
    meta = json.loads(js.read_text(encoding="utf-8"))
    exportiert = [b for b in meta["baender"] if b["groesse"] != "frf"]
    assert all(b["obergrenze"] is True and b["status"] == STATUS_OBERGRENZE for b in exportiert)
    assert meta["konventionen"]["n_d"] == [7] and meta["konventionen"]["n_d_max"] == 7
    assert meta["dateiangaben"]["n_set"] == 7
    assert meta["dateiangaben"]["punktstatus"][0]["code"] == 1
    # Hinweis an ζ (Spitzenliste)
    assert da.HINWEIS_FENSTER_ZETA in aw.paare[PAAR].spitzen.hinweise


def _protokoll(pfad: Path, sha: str | None, code: int = 7, **gruppen: Any) -> Path:
    inhalt = {
        "messdatei_sha256": sha,
        "einstellungen_ist": {
            "gruppen": {
                "kanaele": {
                    "anzahl": 3,
                    "k0.name": "Vibrometer 3D",
                    "k0.aktiv": True,
                    "k0.fensterfunktion": code,
                    "k1.name": "Reference 1",
                    "k1.aktiv": True,
                    "k1.fensterfunktion": code,
                    "k2.name": "Reference 2",
                    "k2.aktiv": False,
                    "k2.fensterfunktion": 0,
                },
                **gruppen,
            }
        },
    }
    pfad.write_text(json.dumps(inhalt), encoding="utf-8")
    return pfad


def test_rf_w4_protokoll_mit_passender_und_falscher_sha(tmp_path: Path) -> None:
    d = _daten(0.9)
    m = _messung(Mittelung(2, 7), [7], [1])
    pfad = _protokoll(tmp_path / "a.protokoll.json", SHA.upper())
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is not None and hinweis == ""
    assert "Reference 2" not in angaben.fenster_codes  # nicht aktiv
    a = ad.annahmen_aus_messung(m, d, protokoll=angaben)
    assert a.w_rbw == 1.5 and a.status_von("M5", "w_rbw") == "bestätigt (Messprotokoll)"
    band = band_ap(np.full((1, 5), 3.0), d.frequenz_hz, 1.0, 2.0, annahmen=a, kanal="Vib Z")
    assert band.rms is not None and band.rms[0] == pytest.approx(math.sqrt(2.0), rel=1e-12)
    assert not band.obergrenze and band.status == "bestätigt (Messprotokoll)"
    for falsch in (None, "cd" * 32):
        _protokoll(pfad, falsch)
        angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
        assert angaben is None and ad.HINWEIS_PROTOKOLL_SHA in hinweis
    b = ad.annahmen_aus_messung(m, d, protokoll=None, hinweise=(hinweis,))
    assert b.w_rbw == 1.0 and b.status_von("M5", "w_rbw") == da.STATUS_FENSTER_UNBEKANNT
    pfad.write_text("{kaputt", encoding="utf-8")
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is None and ad.HINWEIS_PROTOKOLL_LESEN in hinweis


@pytest.mark.parametrize(
    "inhalt",
    [
        '{"messdatei_sha256": ' + "[" * 100_000 + "]" * 100_000 + "}",
        json.dumps(
            {
                "messdatei_sha256": SHA,
                "einstellungen_ist": {"gruppen": {"fft": {"ueberlappung_prozent": 10**400}}},
            }
        ),
        '{"messdatei_sha256": "' + SHA + '", "einstellungen_ist": {"gruppen": {"fft": '
        '{"ueberlappung_prozent": NaN}}}}',
    ],
    ids=["tief_geschachtelt", "zu_gross", "nan"],
)
def test_defektes_protokoll_ist_nicht_lesbar_statt_ausnahme(tmp_path: Path, inhalt: str) -> None:
    pfad = tmp_path / "a.protokoll.json"
    pfad.write_text(inhalt, encoding="utf-8")
    angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
    assert angaben is None and hinweis.startswith(ad.HINWEIS_PROTOKOLL_LESEN)
    assert "a.protokoll.json" in hinweis


def test_hinweis_zum_protokoll_nennt_keinen_ordner(tmp_path: Path) -> None:
    """Der Hinweis landet im Export: nur Dateiname und Fehlertext."""
    ordner = tmp_path / "x.protokoll.json"
    ordner.mkdir()
    for pfad in (ordner, tmp_path / "fehlt.protokoll.json"):
        angaben, hinweis = ad.lies_protokollangaben(pfad, SHA)
        assert angaben is None and pfad.name in hinweis and str(tmp_path) not in hinweis


def test_beispielwerkzeug_liest_das_protokoll_neben_der_messdatei(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    datei = tmp_path / "a.svd"
    datei.write_bytes(b"synthetisch")
    d = _daten(0.9)
    monkeypatch.setattr(beispiel_svd, "aus_svd_messung", lambda _m, sha256: _mit_sha(d, sha256))
    sha = sha256_datei(datei)
    _protokoll(tmp_path / "a.protokoll.json", sha)
    aw, _ = beispiel_svd.auswerten(datei, leser=lambda _: _messung(Mittelung(2, 7), [7], [1]))
    assert aw.annahmen.w_rbw == 1.5
    assert aw.annahmen.status_von("M5", "w_rbw") == "bestätigt (Messprotokoll)"
    _protokoll(tmp_path / "a.protokoll.json", "cd" * 32)
    aw, _ = beispiel_svd.auswerten(datei, leser=lambda _: _messung(Mittelung(2, 7), [7], [1]))
    assert aw.annahmen.w_rbw == 1.0 and aw.annahmen.datei is not None
    assert any(ad.HINWEIS_PROTOKOLL_SHA in t for t in aw.annahmen.datei.hinweise)


@pytest.mark.parametrize(
    ("vib", "ref1", "w", "status", "eintrag"),
    [
        (7, 0, None, None, "je Kanal: "),
        (3, 3, None, None, "kein W_RBW (Fenster Exponential)"),
        (7, 7, 1.5, "bestätigt (Messprotokoll)", "1.5 (Fenster Hanning)"),
    ],
)
def test_export_nennt_nur_ein_wirklich_gemeinsames_w_rbw(
    tmp_path: Path, vib: int, ref1: int, w: float | None, status: str | None, eintrag: str
) -> None:
    """Der Ersatzwert 1 darf nicht als „bestätigt (Messprotokoll)“ im Export stehen."""
    d = _daten(0.9)
    protokoll = ad.Protokollangaben(fenster_codes={"Vibrometer 3D": vib, "Reference 1": ref1})
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d, protokoll=protokoll)
    _, js = exportiere(werte_aus(d, annahmen=a), tmp_path / "e")
    meta = json.loads(js.read_text(encoding="utf-8"))
    assert meta["konventionen"]["w_rbw"] == w and meta["konventionen"]["w_rbw_status"] == status
    zeile = next(e for e in meta["annahmen"] if e["parameter"] == "w_rbw")
    assert zeile["wert"].startswith(eintrag)
    assert meta["dateiangaben"]["fenster"]["Vib Z"]["status"] == "bestätigt (Messprotokoll)"


def test_fenster_je_kanal_und_ohne_effektivwert() -> None:
    d = _daten(0.9)
    protokoll = ad.Protokollangaben(fenster_codes={"Vibrometer 3D": 7, "Reference 1": 3})
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d, protokoll=protokoll)
    aw = werte_aus(d, annahmen=a, baender=[(1.0, 3.0)])
    ap = {b.kanal: b for b in aw.baender if b.art == "ap" and not b.mittel}
    assert ap["Vib Z"].w_rbw == 1.5
    rms_ref = ap["Ref1"].rms
    assert rms_ref is not None and np.all(np.isnan(rms_ref)) and math.isnan(ap["Ref1"].w_rbw)
    kohaerent = [b for b in aw.baender if b.art == "spektrum_kohaerent"]
    assert kohaerent and all(b.w_rbw == 1.5 for b in kohaerent)  # Fenster der Antwort
    with pytest.raises(ValueError, match="widerspricht"):
        dataclasses.replace(a, w_rbw=1.5)


def test_nutzerangabe_tapered_und_unbekannter_code() -> None:
    d = _daten(0.9)
    m = _messung(Mittelung(2, 7), [7], [1])
    a = ad.annahmen_aus_messung(m, d, fenster_nutzer=7)
    assert a.w_rbw == 1.5 and a.status_von("M5", "w_rbw") == "Angabe des Nutzers"
    assert da.fenster_aus_code(8, "x").obergrenze
    assert da.fenster_aus_code(8, "x", parameter=10).w_rbw == 1.08
    with pytest.raises(ValueError, match="Fenstercode"):
        ad.annahmen_aus_messung(m, d, fenster_nutzer=9)


def test_peak_hold_ist_kein_effektivwert() -> None:
    d = _daten(1.0)
    a = ad.annahmen_aus_messung(_messung(Mittelung(4, 7), [7], [1]), d)
    x = np.ones((1, 5))
    assert HINWEIS_PEAK_HOLD in band_ap(x, d.frequenz_hz, 1.0, 3.0, annahmen=a).hinweise
    frf = band_frf(x, d.frequenz_hz, 1.0, 3.0, annahmen=a)
    assert HINWEIS_PEAK_HOLD not in frf.hinweise and frf.status == ""


@pytest.mark.parametrize("code", [None, 0, 3])
def test_peak_hold_steht_in_kennzeichen_und_status(code: int | None) -> None:
    d = _daten(1.0)
    m = _messung(Mittelung(4, 7), [7], [1])
    protokoll = None if code is None else ad.Protokollangaben(fenster_codes={"Vibrometer 3D": code})
    a = ad.annahmen_aus_messung(m, d, protokoll=protokoll)
    x = np.ones((1, 5))
    for band in (
        band_ap(x, d.frequenz_hz, 1.0, 3.0, annahmen=a, kanal="Vib Z"),
        band_amplitude(x, d.frequenz_hz, 1.0, 3.0, annahmen=a, kanal="Vib Z"),
    ):
        assert band.status.startswith(HINWEIS_PEAK_HOLD)  # nie „bestätigt …“ am Anfang
        assert band.fenster is not None
        assert (STATUS_OBERGRENZE if code is None else band.fenster.status) in band.status
        for text in band.kennzeichen().values():
            assert HINWEIS_PEAK_HOLD in text["art"]
            assert not text["art"].startswith(("Effektivwert", "quadratischer Mittelwert"))


def test_p13_banddaten_gegen_fenster() -> None:
    d = _daten(0.9)  # ΣAP/2 = 2,5/0,9
    halb = 2.5 / 0.9

    def p13(b: float, code: int | None) -> Pruefergebnis:
        m = _messung(Mittelung(2, 7), [7], [1], baender=_baender_ap(b))
        return p13_fenster(ad.annahmen_aus_messung(m, d, fenster_nutzer=code))

    assert p13(halb, 0).status == "ok"
    unbekannt = p13(halb, None)
    assert unbekannt.status == "hinweis" and "beweist kein Rechteck" in unbekannt.grund
    warnt = p13(halb / 1.5, None)
    assert warnt.status == "warnung" and "vermutlich nicht Rechteck" in warnt.grund
    assert warnt.wert == pytest.approx(0.5, rel=1e-12)
    assert p13(halb / 1.5, 7).status == "ok" and p13(halb, 7).status == "warnung"
    assert p13(halb, 3).status == "nicht_pruefbar"
    assert p13_fenster(Annahmen()).status == "nicht_pruefbar"


def test_p13_tapered_mit_unbekanntem_parameter_ist_nur_ein_hinweis() -> None:
    """W = 1 ist dort nur ein Ersatzwert: W_dat = 1,08 passt zum Fenster und warnt nicht."""
    d = _daten(0.9)
    m = _messung(Mittelung(2, 7), [7], [1], baender=_baender_ap(2.5 / 0.9 / 1.08))
    p13 = p13_fenster(ad.annahmen_aus_messung(m, d, fenster_nutzer=8))
    assert p13.status == "hinweis" and p13.wert is None
    assert "W_dat 1.08" in p13.grund and "Tapered Hanning" in p13.grund
    assert "Rechteck" not in p13.grund
    # die Warnung eines anderen Kanals bleibt, unabhängig von der Reihenfolge
    ref1 = _baender_ap(2.5 / 1.5, kanal="Ref1")["S9"]
    for reihenfolge in (("a", "b"), ("b", "a")):
        baender = {"a": m.baender["S9"], "b": ref1}
        beide = _messung(Mittelung(2, 7), [7], [1], baender={k: baender[k] for k in reihenfolge})
        protokoll = ad.Protokollangaben(fenster_codes={"Vibrometer 3D": 8, "Reference 1": 0})
        p13 = p13_fenster(ad.annahmen_aus_messung(beide, d, protokoll=protokoll))
        assert p13.status == "warnung" and p13.wert == pytest.approx(0.5, rel=1e-12)


# --- Status je Datei (FG-08 7) und Achse -----------------------------------------------------


def _resonanz(
    messung_band_info: str,
    konjugiert: bool = False,
    *,
    sha: str = SHA,
    fenster_nutzer: int | None = None,
    zusatzkanal: bool = False,
    **annahmen: Any,
) -> Auswertung:
    """Drei Moden an 12 Punkten: genug Spitzen für P-07.

    ``zusatzkanal``: ein Kanal ohne Kreuzspektrum (``Vib X``, AP und ABS), damit ``kanaele`` und
    ``mittel_betrag`` der Auswertung nicht leer sind.
    """
    f = (np.arange(1, 801) * 0.5).astype(np.float64)
    h = np.tile(ref.mobilitaet_moden(f, [100.0, 150.0, 260.0]), (12, 1))
    h = np.conj(h) if konjugiert else h
    ap = {"Vib Z": np.abs(h) ** 2 * 1.001, "Ref1": np.ones(h.shape)}
    betrag = None
    if zusatzkanal:
        ap["Vib X"] = np.abs(h) ** 2
        betrag = {"Vib X": np.abs(h)}
    d = _mit_sha(ref.messdaten(frequenz_hz=f, ap=ap, cp={PAAR: h}, betrag=betrag), sha)
    m = _messung(Mittelung(2, 7), [7] * 12, [1] * 12, band_info=messung_band_info)
    a = ad.annahmen_aus_messung(m, d, fenster_nutzer=fenster_nutzer)
    return werte_aus(d, annahmen=dataclasses.replace(a, **annahmen))


def test_status_m1_nach_p07_und_m2_nach_achse() -> None:
    gut = _resonanz(BAND_INFO_GEPRUEFT)
    status = {(e.nr, e.parameter): e.status for e in gut.annahmen_liste}
    assert _pruefung(gut, "P-07").status == "ok"
    assert status[("M1", "konjugieren")] == STATUS_P07 == gut.annahmen.status_von("M1")
    assert status[("M2", "k0")] == STATUS_ACHSE_DATEI
    assert status[("M4", "skalierung")] == STATUS_NUR_BEISPIELDATEI
    assert "M4 skalierung" in _pruefung(gut, "P-11").grund
    schlecht = _resonanz(BAND_INFO_WIDERSPRUCH, konjugiert=True)
    assert _pruefung(schlecht, "P-07").status == "fehler"
    assert schlecht.annahmen.status_von("M1") == STATUS_NUR_BEISPIELDATEI
    p06 = _pruefung(schlecht, "P-06")
    assert p06.status == "fehler" and BAND_INFO_WIDERSPRUCH in p06.grund
    assert schlecht.annahmen.status_von("M2") == STATUS_ACHSE_WIDERSPRUCH


@pytest.mark.parametrize("status", [{}, {"M1": "bestätigt durch den Nutzer"}])
def test_p07_fehler_nimmt_jede_bestaetigung_von_m1_zurueck(status: dict[str, str]) -> None:
    """An der Beispieldatei gilt M1 als bestätigt; mit ``konjugieren=True`` widerspricht P-07."""
    gut = _resonanz(BAND_INFO_GEPRUEFT, sha=ad.BEISPIELDATEI_SHA256, status=status)
    assert gut.annahmen.status_von("M1", "konjugieren").startswith("bestätigt")
    aw = _resonanz(BAND_INFO_GEPRUEFT, sha=ad.BEISPIELDATEI_SHA256, status=status, konjugieren=True)
    assert _pruefung(aw, "P-07").status == "fehler"
    assert aw.annahmen.status_von("M1", "konjugieren") == STATUS_P07_WIDERSPRUCH
    assert "M1 konjugieren" in _pruefung(aw, "P-11").grund


def test_p07_fehler_nimmt_auch_die_voreinstellung_ohne_datei_zurueck() -> None:
    d = _resonanz(BAND_INFO_GEPRUEFT).daten
    assert werte_aus(d).annahmen.status_von("M1").startswith("bestätigt")
    aw = werte_aus(d, annahmen=Annahmen(konjugieren=True))
    assert aw.annahmen.status_von("M1") == STATUS_P07_WIDERSPRUCH


@pytest.mark.parametrize("konjugiert", [False, True])
def test_annahmenlisten_je_paar_gleichen_der_gesamtliste(konjugiert: bool) -> None:
    aw = _resonanz(BAND_INFO_WIDERSPRUCH, konjugiert)
    pa = aw.paare[PAAR]
    teile = [getattr(pa, f.name) for f in dataclasses.fields(pa)]
    assert len(teile) == 9
    for teil in (*teile, *aw.mittel_ap.values(), *aw.mittel_betrag.values()):
        assert teil.annahmen == aw.annahmen_liste


@pytest.mark.parametrize("konjugiert", [False, True])
def test_nachgezogene_annahmenliste_steht_in_kanaelen_und_mitteln(konjugiert: bool) -> None:
    """KORR-GUI-2 (REV-AUSW-3): ``kanaele``, ``mittel_ap`` und ``mittel_betrag`` sind nicht leer.

    Die Liste wird nach P-06 und P-07 nachgezogen; bei ``konjugiert`` ändert sich der Status von
    M1 (P-07 ``fehler``), die Teilergebnisse müssen die geänderte Liste tragen.
    """
    aw = _resonanz(BAND_INFO_GEPRUEFT, konjugiert, sha=ad.BEISPIELDATEI_SHA256, zusatzkanal=True)
    assert aw.kanaele and aw.mittel_ap and aw.mittel_betrag  # sonst prüft die Schleife nichts
    teile: list[Any] = [*aw.kanaele.values(), *aw.mittel_ap.values(), *aw.mittel_betrag.values()]
    for teil in teile:
        assert teil.annahmen == aw.annahmen_liste
    status = {(e.nr, e.parameter): e.status for e in aw.annahmen_liste}
    assert (status[("M1", "konjugieren")] == STATUS_P07_WIDERSPRUCH) is konjugiert


@pytest.mark.parametrize(("code", "hinweis"), [(None, True), (7, True), (0, False)])
def test_moden_fit_nennt_den_fenstereinfluss_auf_zeta(code: int | None, hinweis: bool) -> None:
    r = schaetze_daempfung(_resonanz(BAND_INFO_GEPRUEFT, fenster_nutzer=code), PAAR)
    assert (da.HINWEIS_FENSTER_ZETA in r.hinweise) is hinweis


@pytest.mark.parametrize(
    ("p07", "bestaetigt"),
    [
        (("ok", "nicht_pruefbar"), True),
        (("ok", "warnung"), False),
        (("ok", "fehler"), False),
        (("nicht_pruefbar",), False),
    ],
)
def test_m1_nur_ohne_auffaelliges_paar_bestaetigt(p07: tuple[Any, ...], bestaetigt: bool) -> None:
    d = _daten(0.9)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d)
    pruefungen = [
        Pruefergebnis(id="P-07", titel="", status=s, wert=0.0, grund="", bezug=str(i))
        for i, s in enumerate(p07)
    ]
    status = _status_nach_pruefung(a, pruefungen).status_von("M1", "konjugieren")
    assert (status == STATUS_P07) is bestaetigt


@pytest.mark.parametrize("mit_datei", [False, True])
def test_p06_fehler_nimmt_ausdruecklich_gesetztes_m2_zurueck(mit_datei: bool) -> None:
    """KORR-GUI-2 (REV-AUSW-3): wie bei M1 gilt ein gesetzter M2-Status nach P-06 nicht mehr."""
    d = _daten(0.9)
    basis = (
        ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d) if mit_datei else Annahmen()
    )
    gesetzt = dataclasses.replace(basis, status={**basis.status, "M2": "bestätigt (Nutzer)"})
    assert gesetzt.status_von("M2", "k0") == "bestätigt (Nutzer)"
    fehler = [Pruefergebnis(id="P-06", titel="", status="fehler", wert=0.0, grund="", bezug="")]
    assert _status_nach_pruefung(gesetzt, fehler).status_von("M2", "k0") == STATUS_ACHSE_WIDERSPRUCH
    ok = [Pruefergebnis(id="P-06", titel="", status="ok", wert=0.0, grund="", bezug="")]
    assert _status_nach_pruefung(gesetzt, ok).status_von("M2", "k0") == "bestätigt (Nutzer)"


@pytest.mark.parametrize(
    ("n_d", "text"),
    [
        ((7, 7, 7), "je Punkt 7"),  # nicht „je Punkt 7 … 7“
        ((7, 25, 7), "je Punkt 7 … 25"),
        ((7, None, 7), "je Punkt 7, 1 unbekannt"),
        ((7, 25, None), "je Punkt 7 … 25, 1 unbekannt"),
    ],
)
def test_n_d_je_punkt_text_ohne_bereich_bei_gleichen_werten(
    n_d: tuple[int | None, ...], text: str
) -> None:
    eintraege = {(e.nr, e.parameter): e for e in Annahmen(n_d=n_d).eintraege()}
    assert eintraege[("M5", "n_d")].wert == text


def test_konstanten_stimmen_mit_leser_und_ablage_ueberein() -> None:
    from ldv_automation.protokoll.ablage import ENDUNG_PROTOKOLL

    assert dict(da.ART_NAMEN) == MITTELUNG_TYPEN
    assert set(da.ARTEN_GEMITTELT) | set(da.ARTEN_EINZELN) == set(MITTELUNG_TYPEN)
    assert ad.ENDUNG_PROTOKOLL == ENDUNG_PROTOKOLL
    assert ad.protokollpfad(Path("d/01_x_v2.svd")) == Path("d/01_x_v2.protokoll.json")


def test_annahmen_mit_dateiangaben_sind_uebertragbar() -> None:
    """``Geladen.annahmen`` läuft durch die Pipe des Hintergrundprozesses."""
    d = _daten(0.9)
    a = ad.annahmen_aus_messung(_messung(Mittelung(2, 7), [7], [1]), d)
    assert pickle.loads(pickle.dumps(a)).eintraege() == a.eintraege()


# --- Vergleich: RF-V8 bis V11, Auto-MAC, d_min -----------------------------------------------

S2 = SchwellenStufe2()


def _spitze(f: float, *kennzeichen: str, breite: float = 5.0) -> Spitze:
    return Spitze(
        k=0,
        f_k_hz=f,
        f_sp_hz=f,
        hoehe=1.0,
        breite_3db_hz=breite,
        q=1.0,
        zeta=0.01,
        f_l_hz=f,
        f_r_hz=f,
        delta=0.0,
        kennzeichen=kennzeichen,
    )


def test_rf_v8_v10_v11_sigma() -> None:
    a, b = [_spitze(100.0)], [_spitze(100.0)]
    sa, sb = sigma_ohne_b1(a, 0.625, S2), sigma_ohne_b1(b, 1.25, S2)
    assert sa[0] == pytest.approx(0.03175, rel=1e-9) and sb[0] == pytest.approx(0.0635, rel=1e-9)
    r = paare_spitzen([100.0], [100.0], 2.5, sigma_ohne_b1_hz=sa, sigma_ohne_b1_b_hz=sb)
    assert r.paare[0].sigma_hz == pytest.approx(0.0709951583, rel=1e-9)
    # V10: nur A hat B-1
    r = paare_spitzen(
        [100.0], [100.0], 2.5, sd_a_hz=[0.02], sigma_ohne_b1_hz=sa, sigma_ohne_b1_b_hz=sb
    )
    assert r.paare[0].sigma_hz == pytest.approx(0.0665751455, rel=1e-9)
    # V11: aufloesungsbegrenzt oder unbestimmte Breite -> c = 0,5
    for sp in (_spitze(100.0, AUFLOESUNGSBEGRENZT), _spitze(100.0, breite=math.nan)):
        r = paare_spitzen(
            [100.0],
            [100.0],
            2.5,
            sigma_ohne_b1_hz=sigma_ohne_b1([sp], 0.625, S2),
            sigma_ohne_b1_b_hz=sigma_ohne_b1([sp], 1.25, S2),
        )
        assert r.paare[0].sigma_hz == pytest.approx(0.6987712430, rel=1e-9)
    with pytest.raises(ValueError, match="sigma_ohne_b1_b_hz"):
        paare_spitzen([100.0], [100.0], 2.5, sigma_ohne_b1_hz=sa)


@pytest.mark.parametrize(("f_b", "signifikant"), [(100.12, False), (100.15, True)])
def test_rf_v9_beide_reihenfolgen(f_b: float, signifikant: bool) -> None:
    sa, sb = (sigma_ohne_b1([_spitze(100.0)], df, S2) for df in (0.625, 1.25))
    ab = paare_spitzen([100.0], [f_b], 2.5, sigma_ohne_b1_hz=sa, sigma_ohne_b1_b_hz=sb)
    ba = paare_spitzen([f_b], [100.0], 2.5, sigma_ohne_b1_hz=sb, sigma_ohne_b1_b_hz=sa)
    assert ab.paare[0].signifikant is ba.paare[0].signifikant is signifikant


def _sdof(
    df: float, fn: float, zeta: float, p: int = 3, nan_punkt: int | None = None
) -> Auswertung:
    f = (df * np.arange(1, round(200.0 / df) + 1)).astype(np.float64)
    h = np.linspace(1.0, 2.0, p)[:, None] * ref.mobilitaet_sdof(f, fn_hz=fn, zeta=zeta)
    ap = np.abs(h) ** 2 * 1.001
    if nan_punkt is not None:
        h[nan_punkt] = np.nan
    return werte_aus(
        ref.messdaten(
            frequenz_hz=f,
            ap={"Vib Z": ap, "Ref1": np.ones(h.shape)},
            cp={PAAR: h},
            delta_f_hz=df,
        )
    )


@pytest.mark.parametrize(
    ("zeta", "c"), [(0.05, 0.0508), (0.005, 0.5)], ids=["aufgeloest", "aufloesungsbegrenzt"]
)
def test_sigma_im_vergleich_haengt_nicht_von_der_reihenfolge_ab(zeta: float, c: float) -> None:
    a, b = _sdof(0.625, 100.0, zeta), _sdof(1.25, 100.4, zeta)
    ab = vergleiche_messungen(a, b, PAAR).spitzen.paare[0]
    ba = vergleiche_messungen(b, a, PAAR).spitzen.paare[0]
    assert ab.sigma_hz == pytest.approx(c * math.hypot(0.625, 1.25), rel=1e-12)
    assert ba.sigma_hz == pytest.approx(ab.sigma_hz, rel=1e-12)
    assert ab.signifikant is ba.signifikant


def test_auto_mac_mit_nan_punkt_ist_endlich_mit_hinweis() -> None:
    voll = _sdof(1.25, 100.0, 0.05)
    luecke = _sdof(1.25, 100.0, 0.05, nan_punkt=1)
    v = vergleiche_messungen(luecke, voll, PAAR)
    np.testing.assert_allclose(np.diag(v.auto_mac_a), 1.0, rtol=0, atol=1e-12)
    texte = [t for t in v.hinweise if t.startswith("Auto-MAC")]
    assert len(texte) == 1 and "Auto-MAC A: 1 gültige Punkte" in texte[0]
    ohne = vergleiche_messungen(voll, voll, PAAR)
    assert not any(t.startswith("Auto-MAC") for t in ohne.hinweise)


def test_kleinster_abstand_blockweise_gleich_und_speicherarm() -> None:
    rng = np.random.default_rng(8)
    x = rng.random((700, 3))
    d = np.linalg.norm(x[:, None, :] - x[None, :, :], axis=2)
    assert kleinster_abstand(x) == d[np.triu_indices(700, k=1)].min()
    # engstes Paar über eine Blockgrenze hinweg, mit doppeltem Punkt (Abstand 0 zählt nicht)
    x[10], x[690] = 5.0, 5.0 + 1e-6
    x[11] = x[10]
    assert kleinster_abstand(x) == pytest.approx(1e-6 * math.sqrt(3.0), rel=1e-6)
    gross = rng.random((3000, 3))
    tracemalloc.start()
    kleinster_abstand(gross)
    spitze = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    # quadratisch wären es allein für die Differenzen 3000²·3·8 Byte = 216 MB
    assert spitze < 80e6
