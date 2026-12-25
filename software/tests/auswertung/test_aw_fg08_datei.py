"""Referenzfälle FG-08 Abschnitt 9 an ``Input/20261012_ref_Mitte.svd`` und veränderten Kopien.

Die Kopien entstehen im Testordner: Streams gleicher Länge (``Average``, ``MeasPoints``,
``BandInfo-0``) werden mit ``olefile`` überschrieben. Das Original wird nur gelesen; ohne Datei
übersprungen.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import struct
import zlib
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import darstellung_beispiel
import numpy as np
import olefile
import pytest

from ldv_automation.auswertung import werte_aus
from ldv_automation.auswertung.annahmen import Schwellen
from ldv_automation.auswertung.annahmen_datei import (
    BEISPIELDATEI_SHA256,
    HINWEIS_PROTOKOLL_LESEN,
    HINWEIS_PROTOKOLL_SHA,
)
from ldv_automation.auswertung.daten import bereite_paar
from ldv_automation.auswertung.export import lese_export, sha256_datei
from ldv_automation.auswertung.frf import FrfErgebnis, berechne_frf
from ldv_automation.auswertung.jobs import export_job, pruef_job, vergleich_job
from ldv_automation.auswertung.laden import Geladen, lade_svd
from ldv_automation.auswertung.plausibilitaet import (
    p10_punktstatus,
    p12_mittelung,
    p13_fenster,
    pruefe_eingang,
)
from ldv_automation.auswertung.svd_adapter import aus_svd_messung
from ldv_automation.auswertung.svd_lesen import (
    _MESSPUNKT_DTYPE,
    MESSPUNKT_ERSTER,
    lese_svd,
    uebersicht,
)
from ldv_automation.protokoll.version import BuildInfo

DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
AVERAGE = "Info/DAQ_Settings_Fft/Average"
PUNKTE = "Info/Geometry/MeasPoints"
BANDINFO = "Band_Data/Entire_Bandwidth/FB0/BandInfo-0"
PAAR = ("Vib Z", "Ref1")

pytestmark = pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")

Kopierer = Callable[..., Path]


@pytest.fixture(scope="module")
def original() -> Geladen:
    return lade_svd(DATEI)


@pytest.fixture
def kopie(tmp_path: Path) -> Kopierer:
    """Kopie der Beispieldatei mit geänderter Mittelung bzw. geänderten Punktfeldern."""

    def mache(
        *,
        mittelung: tuple[int, int] | None = None,
        zaehler: dict[int, int] | int | None = None,
        status: dict[int, int] | None = None,
        name: str = "kopie",
    ) -> Path:
        ziel = tmp_path / f"{name}.svd"
        shutil.copyfile(DATEI, ziel)
        with olefile.OleFileIO(str(ziel), write_mode=True) as ole:
            if mittelung is not None:
                roh = bytearray(ole.openstream(AVERAGE).read())
                struct.pack_into("<i", roh, 4, mittelung[0])
                struct.pack_into("<i", roh, 12, mittelung[1])
                ole.write_stream(AVERAGE, bytes(roh))
            roh = bytearray(ole.openstream(PUNKTE).read())
            saetze = np.frombuffer(roh, dtype=_MESSPUNKT_DTYPE, offset=MESSPUNKT_ERSTER)
            if isinstance(zaehler, int):
                saetze["feld_3c"][:] = zaehler
            for index, wert in (zaehler if isinstance(zaehler, dict) else {}).items():
                saetze["feld_3c"][index] = wert
            for index, wert in (status or {}).items():
                saetze["feld_04"][index] = wert
            ole.write_stream(PUNKTE, bytes(roh))
        return ziel

    return mache


def _frf(g: Geladen) -> FrfErgebnis:
    return berechne_frf(bereite_paar(g.messdaten, *PAAR, g.annahmen))


def _eps(g: Geladen, punkt: int, f_hz: float) -> float:
    linie = int(np.argmin(np.abs(g.messdaten.frequenz_hz - f_hz)))
    return float(_frf(g).eps_betrag_h1[punkt, linie])


def test_rf_a2_a3_epsilon_an_der_beispieldatei(original: Geladen) -> None:
    assert _eps(original, 0, 167.5) == pytest.approx(0.01406387, abs=5e-9)
    assert _eps(original, 72, 247.5) == pytest.approx(0.01242087, abs=5e-9)  # feld_3c = 25
    a = original.annahmen
    assert a is not None and a.n_d is not None and not isinstance(a.n_d, int)
    assert (a.n_d[0], a.n_d[72]) == (7, 25)
    assert sum(n != 7 for n in a.n_d if n is not None) == 33


@pytest.mark.parametrize(("n", "eps"), [(3, 0.02148292), (10, 0.01176668)])
def test_a1_andere_mittelungsanzahl_in_der_datei(kopie: Kopierer, n: int, eps: float) -> None:
    g = lade_svd(kopie(mittelung=(2, n), zaehler=n))
    assert _eps(g, 0, 167.5) == pytest.approx(eps, abs=5e-9)
    assert g.annahmen is not None and g.annahmen.datei is not None
    assert g.annahmen.datei.n_set == n


def test_a1_mittelung_aus_ist_frf_und_widerspruch_wird_gemeldet(kopie: Kopierer) -> None:
    """Die Kopie enthält gemittelte Spektren: „aus“ widerspricht γ², n_d wird unbekannt."""
    g = lade_svd(kopie(mittelung=(0, 7)))
    assert g.annahmen is not None and p12_mittelung(g.annahmen).status == "fehler"
    assert np.all(np.isnan(_frf(g).eps_betrag_h1))


def test_a2_minus_eins_ist_unbekannt_und_keine_grosse_zahl(kopie: Kopierer) -> None:
    pfad = kopie(zaehler={3: -1, 4: 36}, status={3: 0})
    assert lese_svd(pfad).punkte.statusfelder["feld_3c"][3] == -1
    g = lade_svd(pfad)
    eps = _frf(g).eps_betrag_h1
    assert np.all(np.isnan(eps[3])) and np.any(np.isfinite(eps[4]))
    assert g.annahmen is not None
    n_d = g.annahmen.n_d
    assert isinstance(n_d, tuple) and n_d[3] is None and n_d[4] == 7


def test_rf_s2_beispieldatei_alle_gueltig(original: Geladen) -> None:
    a = original.annahmen
    assert a is not None and a.datei is not None and a.datei.punktstatus is not None
    assert Counter(a.datei.punktstatus) == {1: 18, 3: 117}
    p10 = p10_punktstatus(a, 135)
    assert p10.status == "ok" and p10.wert == 0.0
    assert "18 \u00d7 Gültig (Code 1)" in p10.grund


def test_a3_p10_nicht_ok_bei_ungueltigem_punkt_ueber_den_pruefauftrag(kopie: Kopierer) -> None:
    ergebnis = pruef_job(str(kopie(status={5: 4, 6: 16385})))
    p10 = next(e for e in ergebnis.pruefungen if e.id == "P-10")
    assert p10.status == "hinweis" and p10.wert == 2.0
    assert "Overrange" in p10.grund and "Wirkung offen: Code 16385" in p10.grund
    status = {(e.nr, e.parameter): e.status for e in ergebnis.annahmen}
    assert status[("M6", "gueltig")].startswith("offen")
    # Kopie ist nicht die Beispieldatei: M1 über P-07 bestätigt, M4 und Fenster nur Annahme
    assert status[("M1", "konjugieren")] == "bestätigt (P-07 dieser Datei)"
    assert not status[("M4", "skalierung")].startswith("bestätigt")
    assert not status[("M5", "w_rbw")].startswith("bestätigt")


def test_rf_w3_fenster_der_beispieldatei_und_einer_kopie(
    original: Geladen, kopie: Kopierer
) -> None:
    assert original.annahmen is not None
    assert original.annahmen.status_von("M5", "w_rbw") == "bestätigt am 2026-11-02"
    g = lade_svd(kopie(zaehler={0: 8}))
    assert g.annahmen is not None and g.annahmen.datei is not None
    assert all(f.obergrenze for f in g.annahmen.datei.fenster.values())


def test_rf_w4_protokoll_neben_der_messdatei(kopie: Kopierer) -> None:
    pfad = kopie(zaehler={0: 8})
    protokoll = pfad.with_name("kopie.protokoll.json")
    kanaele = {}
    for i, name in enumerate(("Vibrometer 3D", "Reference 1", "Reference 2")):
        kanaele.update({f"k{i}.name": name, f"k{i}.aktiv": True, f"k{i}.fensterfunktion": 7})
    inhalt = {
        "messdatei_sha256": sha256_datei(pfad),
        "einstellungen_ist": {"gruppen": {"kanaele": kanaele}},
    }
    protokoll.write_text(json.dumps(inhalt), encoding="utf-8")
    g = lade_svd(pfad)
    assert g.annahmen is not None and g.annahmen.w_rbw == 1.5
    assert g.annahmen.status_von("M5", "w_rbw") == "bestätigt (Messprotokoll)"
    inhalt["messdatei_sha256"] = "00" * 32
    protokoll.write_text(json.dumps(inhalt), encoding="utf-8")
    g = lade_svd(pfad)
    assert g.annahmen is not None and g.annahmen.datei is not None
    assert not g.annahmen.status_von("M5", "w_rbw").startswith("bestätigt")
    assert any(HINWEIS_PROTOKOLL_SHA in t for t in g.annahmen.datei.hinweise)


def test_rf_w5_w_dat_der_beispieldatei(original: Geladen) -> None:
    assert original.annahmen is not None and original.annahmen.datei is not None
    w_dat = original.annahmen.datei.w_dat
    assert set(w_dat) == {"Vib X", "Vib Y", "Vib Z", "Ref1", "Ref2"}
    np.testing.assert_allclose(list(w_dat.values()), 1.0, rtol=0, atol=1e-6)
    assert p13_fenster(original.annahmen).status == "ok"


def test_achsenwiderspruch_der_datei_ist_fehler_in_p06(tmp_path: Path, original: Geladen) -> None:
    """Der bisher nur auf der Konsole gemeldete BandInfo-Widerspruch erreicht die Prüfungen."""
    from ldv_automation.auswertung.svd_lesen import BAND_INFO_WIDERSPRUCH, pruefe_band_info

    messung = lese_svd(DATEI)
    with olefile.OleFileIO(str(DATEI)) as ole:
        gepackt = ole.openstream(BANDINFO).read()
    roh = bytearray(zlib.decompress(gepackt[4:]))
    struct.pack_into("<f", roh, 20, 1.25)  # Δf passt nicht mehr zu Fft
    befund = pruefe_band_info(gepackt[:4] + zlib.compress(bytes(roh)), messung.fft)
    assert befund == BAND_INFO_WIDERSPRUCH
    g = lade_svd(DATEI, leser=lambda _: dataclasses.replace(messung, band_info=befund))
    assert g.annahmen is not None
    p06 = [e for e in pruefe_eingang(g.messdaten, Schwellen(), g.annahmen) if e.id == "P-06"]
    assert [e.status for e in p06] == ["fehler"]
    assert original.annahmen is not None
    p06 = [
        e
        for e in pruefe_eingang(original.messdaten, Schwellen(), original.annahmen)
        if e.id == "P-06"
    ]
    assert [e.status for e in p06] == ["ok"]


def test_uebersicht_nennt_die_achsdaten_der_datei() -> None:
    messung = lese_svd(DATEI)
    assert "(Δf 0.625 Hz / Obergrenze 1000 Hz)" in uebersicht(messung)
    fft = dataclasses.replace(
        messung.fft, abtastfrequenz_hz=5000.0, bandbreite_hz=2000.0, endfrequenz_hz=2000.0
    )
    text = uebersicht(dataclasses.replace(messung, fft=fft))
    assert "(Δf 1.25 Hz / Obergrenze 2000 Hz)" in text and "0,625" not in text


def test_vergleich_job_nutzt_je_messung_die_eigenen_annahmen(kopie: Kopierer) -> None:
    """Ein in B gesperrter Punkt fehlt im MAC des Auftrags (nicht nur in ``lade_svd``)."""
    b = kopie(status={0: 16, 1: 16})
    r = vergleich_job([str(DATEI), str(b)], ["A", "B"], [None, None], PAAR)
    assert r.mac and all(m.n_gemeinsam == 133 for m in r.mac)


def test_export_job_nutzt_die_annahmen_der_datei(kopie: Kopierer, tmp_path: Path) -> None:
    pfad = kopie(mittelung=(2, 8), zaehler={0: 9, 1: 30}, status={1: 16})
    export_job(str(pfad), str(tmp_path / "e"))
    felder, meta = lese_export(tmp_path / "e")
    k = meta["konventionen"]
    assert k["n_d"][:2] == [9, 30] and k["n_d_max"] == 25  # Punkt 1 (30) ist ungültig
    assert meta["dateiangaben"]["n_set"] == 8
    codes = {e["code"]: (e["anzahl"], e["gueltig"]) for e in meta["dateiangaben"]["punktstatus"]}
    assert codes[16] == (1, False)
    assert np.count_nonzero(~felder["punkte.gueltig"]) == 1 and not felder["punkte.gueltig"][1]
    assert np.all(felder["abgeleitet.Vib_Z__Ref1.n_mittel"] == 134)
    p10 = next(e for e in meta["pruefungen"] if e["id"] == "P-10")
    assert p10["status"] == "hinweis"


def test_abbildungswerkzeug_nutzt_die_annahmen_der_datei(
    kopie: Kopierer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """60 von 135 Punkten gesperrt: Mittel über 75 Punkte, Manifest mit Status dieser Datei."""
    pfad = kopie(status=dict.fromkeys(range(60), 16))
    monkeypatch.setattr(
        darstellung_beispiel,
        "ermittle_build_info",
        lambda: BuildInfo(paket_version="0", git_hash="0" * 40, git_dirty=False, quelle="git"),
    )
    figuren = {}
    echt = darstellung_beispiel.schreibe_abbildungen

    def merke(f, *args, **kwargs):  # type: ignore[no-untyped-def]
        figuren.update(f)
        return echt(f, *args, dpi=40, **kwargs)

    monkeypatch.setattr(darstellung_beispiel, "schreibe_abbildungen", merke)
    ziel = tmp_path / "abb"
    aufruf = [str(pfad), "--ausgabe", str(ziel), "--antwort", "Vib Z", "--format", "png"]
    assert darstellung_beispiel.main(aufruf) == 0
    m = json.loads((ziel / "kopie_manifest.json").read_text(encoding="utf-8"))
    assert m["anzahl_m6_ungueltig"] == 60 and "60 Punkte ungültig" in m["m6_hinweis"]
    annahmen = {(e["nr"], e["parameter"]): e for e in m["annahmen"]}
    assert annahmen[("M5", "n_d")]["wert"].startswith("je Punkt 7 … ")
    assert not annahmen[("M5", "w_rbw")]["status"].startswith("bestätigt")
    assert not annahmen[("M4", "skalierung")]["status"].startswith("bestätigt")
    # Kurve der FRF = Betragsmittel über die 75 gültigen Punkte, unabhängig gerechnet
    d = aus_svd_messung(lese_svd(pfad))
    h1 = np.abs(d.cp[PAAR] / d.ap["Ref1"])
    kurve = np.asarray(figuren["frf"].linien["H1"].get_ydata(), dtype=np.float64)
    np.testing.assert_allclose(kurve, h1[60:].mean(axis=0), rtol=1e-9)
    assert not np.allclose(kurve, h1.mean(axis=0), rtol=1e-2)


@pytest.mark.parametrize("fall", ["tief", "zu_gross"])
def test_defektes_protokoll_verhindert_das_laden_nicht(kopie: Kopierer, fall: str) -> None:
    pfad = kopie()
    if fall == "tief":
        inhalt = "[" * 100_000 + "]" * 100_000
    else:
        inhalt = json.dumps(
            {
                "messdatei_sha256": sha256_datei(pfad),
                "einstellungen_ist": {"gruppen": {"fft": {"ueberlappung_prozent": 10**400}}},
            }
        )
    pfad.with_name("kopie.protokoll.json").write_text(inhalt, encoding="utf-8")
    g = lade_svd(pfad)
    assert g.annahmen is not None and g.annahmen.datei is not None
    assert any(HINWEIS_PROTOKOLL_LESEN in t for t in g.annahmen.datei.hinweise)


def test_beispieldatei_vollstaendig(original: Geladen) -> None:
    aw = werte_aus(original.messdaten, annahmen=original.annahmen, baender=[(100.0, 200.0)])
    assert not [e for e in aw.pruefungen if e.status == "fehler"]
    assert all(not b.obergrenze for b in aw.baender)
    assert sha256_datei(DATEI) == BEISPIELDATEI_SHA256
