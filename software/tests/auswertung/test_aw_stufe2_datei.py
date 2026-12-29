"""Stufe-2-Export an die Annahmen je Datei gebunden (FG-08 Abschnitt 7, Paket PLAN-REST-2, B-1).

Referenzfälle RF-V8, RF-V10 und RF-V11 (FG-08 Abschnitt 9) werden im Export wiedergefunden;
die Beispieldatei ``Input/20261012_ref_Mitte.svd`` wird nur gelesen (ohne Datei übersprungen),
Kopien entstehen im Testordner.
"""

from __future__ import annotations

import dataclasses
import json
import math
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import aw_referenz as ref
import numpy as np
import olefile
import pytest

from ldv_automation.auswertung import Auswertung, werte_aus
from ldv_automation.auswertung.annahmen import (
    Annahmen,
    AnnahmenStufe2,
    Schwellen,
    SchwellenStufe2,
)
from ldv_automation.auswertung.dateiangaben import HINWEIS_FENSTER_ZETA
from ldv_automation.auswertung.export import (
    baue_export,
    exportiere,
    lese_export,
    sha256_datei,
)
from ldv_automation.auswertung.laden import lade_svd
from ldv_automation.auswertung.stufe2 import (
    FORMAT_STUFE2,
    FORMAT_STUFE2_VERSION,
    HINWEIS_OHNE_DATEIBEZUG,
    baue_export_stufe2,
    exportiere_stufe2,
    werte_stufe2_aus,
)
from ldv_automation.auswertung.svd_lesen import _MESSPUNKT_DTYPE, MESSPUNKT_ERSTER
from ldv_automation.auswertung.vergleich import (
    _wert,
    annahmen_fingerabdruck,
    paare_spitzen,
    stufe2_fingerabdruck,
    vergleiche_messungen,
)
from ldv_automation.protokoll.version import BuildInfo

BUILD = BuildInfo(paket_version="0.1.0", git_hash="b" * 40, git_dirty=False, quelle="git")
DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
PUNKTE = "Info/Geometry/MeasPoints"
PAAR = ("Vib Z", "Ref1")

mit_datei = pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")


def _auswerten(pfad: Path) -> Auswertung:
    g = lade_svd(pfad)
    return werte_aus(g.messdaten, annahmen=g.annahmen, antriebspunkt=("Ref2", "Ref1", "akzeleranz"))


@pytest.fixture(scope="module")
def aw_a() -> Auswertung:
    return _auswerten(DATEI)


@pytest.fixture
def kopie(tmp_path: Path) -> Callable[..., Path]:
    """Kopie der Beispieldatei mit anderem Zählwert an Punkt 0 (also anderer SHA-256)."""

    def mache(zaehler: dict[int, int] | None = None, status: dict[int, int] | None = None) -> Path:
        ziel = tmp_path / "kopie.svd"
        shutil.copyfile(DATEI, ziel)
        with olefile.OleFileIO(str(ziel), write_mode=True) as ole:
            roh = bytearray(ole.openstream(PUNKTE).read())
            saetze = np.frombuffer(roh, dtype=_MESSPUNKT_DTYPE, offset=MESSPUNKT_ERSTER)
            for index, wert in (zaehler or {0: 8}).items():
                saetze["feld_3c"][index] = wert
            for index, wert in (status or {}).items():
                saetze["feld_04"][index] = wert
            ole.write_stream(PUNKTE, bytes(roh))
        return ziel

    return mache


def _meta(basis: Path) -> dict[str, Any]:
    return lese_export(basis, FORMAT_STUFE2)[1]


@mit_datei
def test_a1_format_version_4_und_stufe_1_bleibt_3(aw_a: Auswertung, tmp_path: Path) -> None:
    assert FORMAT_STUFE2_VERSION == 4
    exportiere_stufe2(werte_stufe2_aus(aw_a), tmp_path / "s2", build_info=BUILD)
    exportiere(aw_a, tmp_path / "s1", build_info=BUILD)
    meta2 = _meta(tmp_path / "s2")
    assert meta2["format"] == "ldv_automation.auswertung.export.stufe2" == FORMAT_STUFE2
    assert meta2["format_version"] == 4
    assert lese_export(tmp_path / "s1")[1]["format_version"] == 3


@mit_datei
def test_a2_beispieldatei_dateiangaben_gleich_stufe_1(aw_a: Auswertung, tmp_path: Path) -> None:
    _, m1 = baue_export(aw_a)
    felder, m2 = baue_export_stufe2(werte_stufe2_aus(aw_a))
    assert m2["dateiangaben"] == m1["dateiangaben"] is not None
    k1, k2 = m1["konventionen"], m2["konventionen"]
    for schluessel in (
        "k0",
        "k0_status",
        "w_rbw",
        "w_rbw_status",
        "n_d",
        "n_d_min",
        "n_d_max",
        "n_d_unbekannt",
    ):
        assert k2[schluessel] == k1[schluessel], schluessel
    assert k2["w_rbw_status"] == "bestätigt am 2026-11-02"
    assert (k2["n_d_min"], k2["n_d_max"], k2["n_d_unbekannt"]) == (7, 25, 0)
    assert m2["hinweise"] == [] and "frequenz_hz" in felder
    # im Export selbst, nicht nur im Aufbau (JSON-Roundtrip mit SHA-Prüfung des Lesers)
    exportiere_stufe2(werte_stufe2_aus(aw_a), tmp_path / "s2", build_info=BUILD)
    assert _meta(tmp_path / "s2")["dateiangaben"] == json.loads(json.dumps(m1["dateiangaben"]))


@mit_datei
def test_stufe_1_export_ist_unveraendert(aw_a: Auswertung) -> None:
    """Der gemeinsame Helfer ändert den Stufe-1-Export nicht: Schlüssel und Reihenfolge."""
    _, m1 = baue_export(aw_a)
    assert list(m1["konventionen"])[-12:-4] == [
        "k0",
        "k0_status",
        "w_rbw",
        "w_rbw_status",
        "n_d",
        "n_d_min",
        "n_d_max",
        "n_d_unbekannt",
    ]
    assert m1["format_version"] == 3


@mit_datei
def test_a3_vergleich_jede_messung_mit_eigenem_satz(
    aw_a: Auswertung, kopie: Callable[..., Path], tmp_path: Path
) -> None:
    pfad_b = kopie()
    aw_b = _auswerten(pfad_b)
    assert aw_b.daten.herkunft is not None and aw_a.daten.herkunft is not None
    assert aw_b.daten.herkunft.sha256 != aw_a.daten.herkunft.sha256
    e = werte_stufe2_aus(aw_a)
    v = vergleiche_messungen(aw_a, aw_b, PAAR)
    exportiere_stufe2(e, tmp_path / "s2", vergleich=v, vergleich_auswertung=aw_b, build_info=BUILD)
    b5 = _meta(tmp_path / "s2")["b5"]
    ma, mb = b5["messung_a"], b5["messung_b"]
    assert ma["messdatei_sha256"] == aw_a.daten.herkunft.sha256
    assert mb["messdatei_sha256"] == aw_b.daten.herkunft.sha256
    for m in (ma, mb):
        assert {"delta_f_hz", "konventionen", "annahmen", "dateiangaben", "hinweise"} <= set(m)
        assert m["delta_f_hz"] == aw_a.daten.delta_f_hz

    def m4(block: dict[str, Any]) -> str:
        return str(next(x["status"] for x in block["annahmen"] if x["nr"] == "M4"))

    assert m4(ma).startswith("bestätigt")
    assert not m4(mb).startswith("bestätigt")
    assert ma["konventionen"]["n_d"][0] == 7 and mb["konventionen"]["n_d"][0] == 8
    assert ma["dateiangaben"] != mb["dateiangaben"]
    assert b5["sha256_a"] == ma["messdatei_sha256"] and b5["sha256_b"] == mb["messdatei_sha256"]


def _sdof(
    df: float,
    fn: float,
    zeta: float,
    *,
    annahmen: Annahmen | None = None,
    schwellen: Schwellen | None = None,
) -> Auswertung:
    f = (df * np.arange(1, round(200.0 / df) + 1)).astype(np.float64)
    h = np.linspace(1.0, 2.0, 3)[:, None] * ref.mobilitaet_sdof(f, fn_hz=fn, zeta=zeta)
    return werte_aus(
        ref.messdaten(
            frequenz_hz=f,
            ap={"Vib Z": np.abs(h) ** 2 * 1.001, "Ref1": np.ones(h.shape)},
            cp={PAAR: h},
            delta_f_hz=df,
        ),
        annahmen=annahmen,
        schwellen=schwellen,
    )


def _spitzenpaar(tmp_path: Path, v: Any, a: Auswertung, b: Auswertung) -> dict[str, Any]:
    basis = tmp_path / "s2"
    exportiere_stufe2(
        werte_stufe2_aus(a), basis, vergleich=v, vergleich_auswertung=b, build_info=BUILD
    )
    paare = _meta(basis)["b5"]["spitzenpaare"]
    assert len(paare) == 1
    ergebnis: dict[str, Any] = paare[0]
    return ergebnis


def test_a4_rf_v8_sigma_je_seite_im_export(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    p = _spitzenpaar(tmp_path, vergleiche_messungen(a, b, PAAR), a, b)
    c = SchwellenStufe2().unsicherheit_ohne_b1_df
    assert p["sigma_a_hz"] == pytest.approx(0.03175, rel=1e-9)
    assert p["sigma_b_hz"] == pytest.approx(0.0635, rel=1e-9)
    assert p["sigma_hz"] == pytest.approx(0.0709951583, rel=1e-9)
    assert p["sigma_quelle_a"] == p["sigma_quelle_b"] == "ohne_b1"
    assert p["c_df_a"] == p["c_df_b"] == c == 0.0508


def test_a4_rf_v11_aufloesungsbegrenzt_im_export(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.005), _sdof(1.25, 100.0, 0.005)
    p = _spitzenpaar(tmp_path, vergleiche_messungen(a, b, PAAR), a, b)
    assert p["sigma_hz"] == pytest.approx(0.6987712430, rel=1e-9)
    assert p["sigma_quelle_a"] == p["sigma_quelle_b"] == "ohne_b1_aufloesungsbegrenzt"
    assert p["c_df_a"] == p["c_df_b"] == SchwellenStufe2().unsicherheit_aufloesungsbegrenzt_df
    assert p["sigma_a_hz"] == pytest.approx(0.5 * 0.625, rel=1e-12)


def test_a4_rf_v10_sigma_a_aus_dem_b1_fit_im_export(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR)
    sa = np.array([0.0508 * 0.625])
    sb = np.array([0.0508 * 1.25])
    paarung = paare_spitzen(
        [100.0],
        [100.0],
        2.5,
        sd_a_hz=[0.02],
        sigma_ohne_b1_hz=sa,
        sigma_ohne_b1_b_hz=sb,
        c_df_ohne_b1_a=[0.0508],
        c_df_ohne_b1_b=[0.0508],
    )
    p = _spitzenpaar(tmp_path, dataclasses.replace(v, spitzen=paarung), a, b)
    assert p["sigma_hz"] == pytest.approx(0.0665751455, rel=1e-9)
    assert p["sigma_a_hz"] == 0.02 and p["sigma_quelle_a"] == "b1_fit" and p["c_df_a"] is None
    assert p["sigma_quelle_b"] == "ohne_b1" and p["c_df_b"] == 0.0508
    assert math.hypot(p["sigma_a_hz"], p["sigma_b_hz"]) == pytest.approx(p["sigma_hz"], rel=1e-12)


@mit_datei
def test_a5_fremder_oder_vertauschter_vergleich_ist_lauter_fehler(
    aw_a: Auswertung, kopie: Callable[..., Path], tmp_path: Path
) -> None:
    pfad_b = kopie()
    aw_b = _auswerten(pfad_b)
    e = werte_stufe2_aus(aw_a)
    v = vergleiche_messungen(aw_a, aw_b, PAAR)
    sha_a, sha_b = sha256_datei(DATEI), sha256_datei(pfad_b)
    basis = tmp_path / "s2"
    # B vertauscht (A statt B), Auswertung A statt B, Pflicht des B bei übergebenem Vergleich
    with pytest.raises(ValueError, match="SHA-256"):
        exportiere_stufe2(e, basis, vergleich=v, vergleich_auswertung=aw_a, build_info=BUILD)
    with pytest.raises(ValueError, match="SHA-256"):
        exportiere_stufe2(
            werte_stufe2_aus(aw_b), basis, vergleich=v, vergleich_auswertung=aw_b, build_info=BUILD
        )
    with pytest.raises(ValueError, match="vergleich_auswertung"):
        exportiere_stufe2(e, basis, vergleich=v, build_info=BUILD)
    assert not basis.with_suffix(".npz").exists() and not basis.with_suffix(".json").exists()
    assert not list(tmp_path.glob("s2*"))
    assert sha256_datei(DATEI) == sha_a and sha256_datei(pfad_b) == sha_b
    # richtige Bindung läuft durch
    exportiere_stufe2(e, basis, vergleich=v, vergleich_auswertung=aw_b, build_info=BUILD)
    assert sha256_datei(DATEI) == sha_a


def test_a5_synthetisch_ohne_herkunft_andere_spitzenzahl_wird_erkannt(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR)
    assert v.sha256_a is None and v.sha256_b is None
    zu_viele = dataclasses.replace(v, auto_mac_a=np.eye(7))
    with pytest.raises(ValueError, match="Spitzen"):
        exportiere_stufe2(
            werte_stufe2_aus(a), tmp_path / "x", vergleich=zu_viele, vergleich_auswertung=b
        )
    assert not list(tmp_path.glob("x*"))


def test_a6_ohne_dateibezug_dateiangaben_null_und_hinweis(tmp_path: Path) -> None:
    a = _sdof(0.625, 100.0, 0.05)
    assert a.annahmen.datei is None
    exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "s2", build_info=BUILD)
    m = _meta(tmp_path / "s2")
    assert m["dateiangaben"] is None
    assert HINWEIS_OHNE_DATEIBEZUG in m["hinweise"]
    assert m["konventionen"]["n_d_unbekannt"] == 0 and m["konventionen"]["k0"] is not None
    assert m["konventionen"]["w_rbw_status"] != "" and "k0_status" in m["konventionen"]
    b = _sdof(1.25, 100.0, 0.05)
    exportiere_stufe2(
        werte_stufe2_aus(a),
        tmp_path / "s3",
        vergleich=vergleiche_messungen(a, b, PAAR),
        vergleich_auswertung=b,
        build_info=BUILD,
    )
    b5 = _meta(tmp_path / "s3")["b5"]
    assert b5["messung_a"]["dateiangaben"] is None and b5["messung_b"]["dateiangaben"] is None
    assert HINWEIS_OHNE_DATEIBEZUG in b5["messung_b"]["hinweise"]
    assert b5["sha256_a"] is None and b5["sha256_b"] is None


@mit_datei
def test_t3_abweichendes_fenster_status_und_hinweis_im_export(
    aw_a: Auswertung, kopie: Callable[..., Path], tmp_path: Path
) -> None:
    pfad = kopie()
    for name, nutzer, status, w in (
        ("unbekannt", None, "Annahme", 1.0),
        ("hanning", 7, "Angabe des Nutzers", 1.5),
    ):
        g = lade_svd(pfad, fenster_nutzer=nutzer)
        aw = werte_aus(
            g.messdaten, annahmen=g.annahmen, antriebspunkt=("Ref2", "Ref1", "akzeleranz")
        )
        e = werte_stufe2_aus(aw, paare=[PAAR])
        exportiere_stufe2(e, tmp_path / name, build_info=BUILD)
        m = _meta(tmp_path / name)
        assert HINWEIS_FENSTER_ZETA in m["b1"]["Vib_Z__Ref1"]["hinweise"], name
        k = m["konventionen"]
        assert k["w_rbw"] == w
        assert k["w_rbw_status"].startswith(status)
        fenster = m["dateiangaben"]["fenster"]["Vib Z"]
        assert fenster["status"].startswith(status), fenster
        assert fenster["obergrenze"] is (nutzer is None)
    # die Beispieldatei (Rechteck) trägt den Hinweis nicht
    exportiere_stufe2(werte_stufe2_aus(aw_a, paare=[PAAR]), tmp_path / "orig", build_info=BUILD)
    assert HINWEIS_FENSTER_ZETA not in _meta(tmp_path / "orig")["b1"]["Vib_Z__Ref1"]["hinweise"]


@mit_datei
def test_bindung_prueft_den_annahmensatz(
    aw_a: Auswertung, kopie: Callable[..., Path], tmp_path: Path
) -> None:
    pfad = kopie()
    g0, g7 = lade_svd(pfad), lade_svd(pfad, fenster_nutzer=7)
    aw0 = werte_aus(g0.messdaten, annahmen=g0.annahmen)
    aw7 = werte_aus(g7.messdaten, annahmen=g7.annahmen)
    v = vergleiche_messungen(aw_a, aw0, PAAR)
    e = werte_stufe2_aus(aw_a)
    with pytest.raises(ValueError, match="Annahmen"):
        exportiere_stufe2(e, tmp_path / "x", vergleich=v, vergleich_auswertung=aw7)
    exportiere_stufe2(e, tmp_path / "ok", vergleich=v, vergleich_auswertung=aw0)  # gleicher Satz
    # dieselbe Datei gegen sich selbst, aber B mit Annahmen() statt der Dateiangaben
    selbst = vergleiche_messungen(aw_a, aw_a, PAAR)
    ohne = werte_aus(aw_a.daten, annahmen=Annahmen(), antriebspunkt=("Ref2", "Ref1", "akzeleranz"))
    with pytest.raises(ValueError, match="Annahmen"):
        exportiere_stufe2(e, tmp_path / "y", vergleich=selbst, vergleich_auswertung=ohne)
    assert not list(tmp_path.glob("x*")) and not list(tmp_path.glob("y*"))


def test_bindung_erkennt_vertauschtes_a_b_ohne_herkunft_ueber_delta_f(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR)
    assert (v.delta_f_a_hz, v.delta_f_b_hz) == (0.625, 1.25)
    with pytest.raises(ValueError, match="Δf"):
        exportiere_stufe2(werte_stufe2_aus(b), tmp_path / "x", vergleich=v, vergleich_auswertung=a)
    assert not list(tmp_path.glob("x*"))


def test_bindung_kanalpaar_fehlt(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = dataclasses.replace(vergleiche_messungen(a, b, PAAR), paar=("X", "Y"))
    with pytest.raises(ValueError, match="Kanalpaar"):
        exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "x", vergleich=v, vergleich_auswertung=b)


def test_sigma_quelle_und_delta_f_je_seite_verschieden(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.005)
    exportiere_stufe2(
        werte_stufe2_aus(a),
        tmp_path / "s2",
        vergleich=vergleiche_messungen(a, b, PAAR),
        vergleich_auswertung=b,
    )
    b5 = _meta(tmp_path / "s2")["b5"]
    (p,) = b5["spitzenpaare"]
    assert (p["sigma_quelle_a"], p["sigma_quelle_b"]) == ("ohne_b1", "ohne_b1_aufloesungsbegrenzt")
    assert (p["c_df_a"], p["c_df_b"]) == (0.0508, 0.5)
    assert p["sigma_a_hz"] == pytest.approx(0.0508 * 0.625, rel=1e-12)
    assert p["sigma_b_hz"] == pytest.approx(0.5 * 1.25, rel=1e-12)
    assert (b5["messung_a"]["delta_f_hz"], b5["messung_b"]["delta_f_hz"]) == (0.625, 1.25)


@mit_datei
def test_n_d_unbekannt_zaehlt_gueltige_punkte_ohne_zaehlwert(
    kopie: Callable[..., Path], tmp_path: Path
) -> None:
    aw = _auswerten(kopie(zaehler={3: -1, 4: 36}))
    _, m1 = baue_export(aw)
    felder, m2 = baue_export_stufe2(werte_stufe2_aus(aw))
    assert m2["konventionen"]["n_d_unbekannt"] == m1["konventionen"]["n_d_unbekannt"] > 0
    assert "frequenz_hz" in felder


def test_paare_spitzen_ohne_sigma_meldet_quelle_unbekannt() -> None:
    p = paare_spitzen([100.0], [100.0], 2.5).paare[0]
    assert math.isnan(p.sigma_a_hz) and p.sigma_quelle_a == p.sigma_quelle_b == ""
    q = paare_spitzen([100.0], [100.0], 2.5, sigma_ohne_b1_hz=0.1).paare[0]
    assert q.sigma_quelle_a == q.sigma_quelle_b == "ohne_b1"
    with pytest.raises(ValueError, match="Quellen"):
        paare_spitzen([100.0], [100.0], 2.5, sigma_ohne_b1_hz=0.1, quelle_ohne_b1_a=["a", "b"])


# --- Bindung: M12, schwellen2, Werte je Punkt, Seite A, fehlende Felder, Reihenfolge ----------


def _dreh_z_90() -> tuple[tuple[float, float, float], ...]:
    return ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))


@pytest.mark.parametrize(
    ("a2", "s2"),
    [
        (AnnahmenStufe2(drehung_komponenten=_dreh_z_90()), SchwellenStufe2()),
        (AnnahmenStufe2(), SchwellenStufe2(unsicherheit_ohne_b1_df=0.3)),
        (AnnahmenStufe2(drehung_komponenten=_dreh_z_90()), SchwellenStufe2(rho_max=0.2)),
    ],
    ids=["m12", "schwellen2", "beides"],
)
def test_bindung_m12_und_schwellen2(
    a2: AnnahmenStufe2, s2: SchwellenStufe2, tmp_path: Path
) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR, annahmen2=a2, schwellen2=s2)
    with pytest.raises(ValueError, match=r"M12|Schwellen"):
        exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "x", vergleich=v, vergleich_auswertung=b)
    assert not list(tmp_path.glob("x*"))
    # Gegenprobe: gleiche Werte im Ergebnis und im Vergleich laufen durch
    exportiere_stufe2(
        werte_stufe2_aus(a, annahmen2=a2, schwellen2=s2),
        tmp_path / "ok",
        vergleich=v,
        vergleich_auswertung=b,
    )
    assert _meta(tmp_path / "ok")["b5"]["spitzenpaare"]


def test_stufe2_fingerabdruck_ohne_m13_bis_m15() -> None:
    basis = stufe2_fingerabdruck(AnnahmenStufe2(), SchwellenStufe2())
    assert basis == stufe2_fingerabdruck(
        AnnahmenStufe2(e_ref=(1.0, 0.0, 0.0), elemente_index_basis=1, zeitstempel="zeit_b"),
        SchwellenStufe2(),
    )  # M13 bis M15 sind nicht gebunden (Docstring)
    assert basis != stufe2_fingerabdruck(
        AnnahmenStufe2(status={"M12": "bestätigt"}), SchwellenStufe2()
    )


def test_fingerabdruck_unterscheidet_werte_je_punkt_schwellen_und_status() -> None:
    def fp(**kw: Any) -> str:
        schwellen = kw.pop("schwellen", None)
        return annahmen_fingerabdruck(
            _sdof(1.25, 100.0, 0.05, annahmen=Annahmen(**kw), schwellen=schwellen)
        )

    basis = fp()
    assert basis == fp()  # deterministisch, neu berechnet
    verschieden = {
        "gueltig": fp(gueltig=(False, True, True)),
        "gueltig_anders": fp(gueltig=(True, True, False)),
        "n_d": fp(n_d=(7, 8, 9)),
        "n_d_anders": fp(n_d=(7, 9, 9)),
        "kohaerenz_min": fp(schwellen=Schwellen(kohaerenz_min=0.5)),
        "kohaerenz_min_2": fp(schwellen=Schwellen(kohaerenz_min=0.9 - 1e-9)),
        "konjugieren": fp(konjugieren=True),
        "vorzeichen": fp(vorzeichen_kanal={"Ref2": -1}),
        "k0": fp(k0=0),
        "w_rbw": fp(w_rbw=1.5),
        "status": fp(status={"M4": "bestätigt (Test)"}),
        "bandregel": fp(bandregel="offen"),
    }
    assert len(set(verschieden.values()) | {basis}) == len(verschieden) + 1
    # ein ausdrückliches +1 gilt wie ein fehlender Eintrag
    assert fp(vorzeichen_kanal={"Ref1": 1}) == basis


@mit_datei
def test_neu_geladene_gleiche_auswertung_laeuft_durch(aw_a: Auswertung, tmp_path: Path) -> None:
    neu = _auswerten(DATEI)
    assert neu is not aw_a and neu.annahmen is not aw_a.annahmen
    assert annahmen_fingerabdruck(neu) == annahmen_fingerabdruck(aw_a)
    v = vergleiche_messungen(aw_a, neu, PAAR)
    exportiere_stufe2(
        werte_stufe2_aus(_auswerten(DATEI)),
        tmp_path / "s2",
        vergleich=v,
        vergleich_auswertung=_auswerten(DATEI),
    )
    assert _meta(tmp_path / "s2")["b5"]["messung_a"]["messdatei_sha256"] == sha256_datei(DATEI)


def test_seite_a_annahmen_und_delta_f_einzeln(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR)
    a_andere = _sdof(0.625, 100.0, 0.05, annahmen=Annahmen(konjugieren=True))
    with pytest.raises(ValueError, match=r"Auswertung A: andere Annahmen"):
        exportiere_stufe2(
            werte_stufe2_aus(a_andere), tmp_path / "x", vergleich=v, vergleich_auswertung=b
        )
    a_df = _sdof(1.25, 100.0, 0.05)  # nur Δf weicht ab (gleiche Annahmen, keine Herkunft)
    with pytest.raises(ValueError, match=r"Auswertung A: Δf"):
        exportiere_stufe2(
            werte_stufe2_aus(a_df), tmp_path / "y", vergleich=v, vergleich_auswertung=b
        )
    b_anders = _sdof(1.25, 100.0, 0.05, annahmen=Annahmen(konjugieren=True))
    with pytest.raises(ValueError, match=r"Auswertung B: andere Annahmen"):
        exportiere_stufe2(
            werte_stufe2_aus(a), tmp_path / "z", vergleich=v, vergleich_auswertung=b_anders
        )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "feld",
    [
        {"annahmen_sha_a": None},
        {"annahmen_sha_b": None},
        {"stufe2_sha": None},
        {"delta_f_a_hz": math.nan},
        {"delta_f_b_hz": math.nan},
    ],
)
def test_vergleich_ohne_bindungsfelder_wird_abgewiesen(
    feld: dict[str, Any], tmp_path: Path
) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = dataclasses.replace(vergleiche_messungen(a, b, PAAR), **feld)
    with pytest.raises(ValueError, match="vergleiche_messungen"):
        exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "x", vergleich=v, vergleich_auswertung=b)
    assert not list(tmp_path.iterdir())


def test_vorhandenes_ziel_hat_vorrang_vor_der_bindung(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    v = vergleiche_messungen(a, b, PAAR)
    exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "s2", vergleich=v, vergleich_auswertung=b)
    vorher = sorted(p.name for p in tmp_path.iterdir())
    with pytest.raises(FileExistsError):
        exportiere_stufe2(werte_stufe2_aus(b), tmp_path / "s2", vergleich=v, vergleich_auswertung=a)
    assert sorted(p.name for p in tmp_path.iterdir()) == vorher


@mit_datei
def test_fingerabdruck_unterscheidet_mittelung_der_dateiangaben() -> None:
    g = lade_svd(DATEI)
    assert g.annahmen is not None and g.annahmen.datei is not None
    andere = dataclasses.replace(
        g.annahmen,
        datei=dataclasses.replace(g.annahmen.datei, n_set=(g.annahmen.datei.n_set or 0) + 5),
    )
    aw1 = werte_aus(g.messdaten, annahmen=g.annahmen)
    aw2 = werte_aus(g.messdaten, annahmen=andere)
    assert annahmen_fingerabdruck(aw1) != annahmen_fingerabdruck(aw2)


def test_fingerabdruck_zahlentyp_und_vorzeichen_der_null_sind_egal() -> None:
    assert _wert(np.float64(0.3)) == _wert(0.3) and _wert(2) == _wert(2.0) == _wert(np.int64(2))
    assert _wert(-0.0) == _wert(0.0) == _wert(np.float64(-0.0))
    assert _wert((np.float64(1.0), 2)) == _wert([1, 2.0])
    assert _wert(True) != _wert(1) and _wert(0.3) != _wert(0.30000000000000004)
    a2 = AnnahmenStufe2(drehung_komponenten=(np.eye(3) * np.float64(1.0) + 0.0).tolist())
    drehung_int = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    a2_int = AnnahmenStufe2(drehung_komponenten=drehung_int)
    s2 = SchwellenStufe2()
    s2_np = _ersetze(
        s2,
        rho_max=np.float64(s2.rho_max),
        unsicherheit_ohne_b1_df=np.float64(s2.unsicherheit_ohne_b1_df),
    )
    assert stufe2_fingerabdruck(a2, s2) == stufe2_fingerabdruck(a2_int, s2_np)
    s2_nullen = _ersetze(s2, drift_min_punkte=s2.drift_min_punkte)
    assert stufe2_fingerabdruck(a2, s2) == stufe2_fingerabdruck(a2, s2_nullen)


def test_bindung_lehnt_anderen_zahlentyp_nicht_ab_aber_anderen_wert(tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    s2_np = _ersetze(SchwellenStufe2(), rho_max=np.float64(0.1))
    v = vergleiche_messungen(a, b, PAAR, schwellen2=s2_np)
    exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "ok", vergleich=v, vergleich_auswertung=b)
    abweichend = _ersetze(s2_np, rho_max=0.10000000000000002)
    with pytest.raises(ValueError, match="Schwellen"):
        exportiere_stufe2(
            werte_stufe2_aus(a, schwellen2=abweichend),
            tmp_path / "x",
            vergleich=v,
            vergleich_auswertung=b,
        )


def _ersetze(s2: SchwellenStufe2, **felder: Any) -> SchwellenStufe2:
    """``dataclasses.replace`` ohne Typprüfung der Feldwerte (Tests mit NumPy-Zahlen)."""
    ersatz: SchwellenStufe2 = dataclasses.replace(s2, **felder)
    return ersatz


def _abweichung(wert: Any) -> Any:
    if isinstance(wert, bool):
        return not wert
    if isinstance(wert, int):
        return wert + 1
    if isinstance(wert, float):
        return wert * 1.5 + 1e-3
    if isinstance(wert, str):
        return {"keine": "fehler", "staerkste": "alle", "label": "koordinaten"}[wert]
    if isinstance(wert, tuple):
        return (*wert, "zusatz")
    raise AssertionError(f"Feld ohne Abweichung: {wert!r}")


@pytest.mark.parametrize("feld", [f.name for f in dataclasses.fields(SchwellenStufe2)])
def test_jedes_feld_von_schwellen2_ist_gebunden(feld: str) -> None:
    s2 = SchwellenStufe2()
    wert = getattr(s2, feld)
    # Felder mit eingeschränktem Wertebereich: gültige Abweichung wählen
    abweichung = {"gewichtung": "fehler", "punktauswahl": "alle", "zuordnung": "koordinaten"}.get(
        feld
    )
    neu = _ersetze(s2, **{feld: abweichung if abweichung else _abweichung(wert)})
    assert stufe2_fingerabdruck(AnnahmenStufe2(), neu) != stufe2_fingerabdruck(
        AnnahmenStufe2(), s2
    ), feld


@pytest.mark.parametrize("feld", ["n_fit", "rho_max"])
def test_export_weist_abweichendes_schwellen2_feld_einzeln_ab(feld: str, tmp_path: Path) -> None:
    a, b = _sdof(0.625, 100.0, 0.05), _sdof(1.25, 100.0, 0.05)
    s2 = SchwellenStufe2()
    s2_abw = _ersetze(s2, **{feld: _abweichung(getattr(s2, feld))})
    v = vergleiche_messungen(a, b, PAAR, schwellen2=s2_abw)
    with pytest.raises(ValueError, match="Schwellen"):
        exportiere_stufe2(werte_stufe2_aus(a), tmp_path / "x", vergleich=v, vergleich_auswertung=b)
    assert not list(tmp_path.iterdir())


def test_fingerabdruck_unterscheidet_reihenfolge_von_n_d() -> None:
    def fp(n_d: tuple[int, int, int]) -> str:
        return annahmen_fingerabdruck(_sdof(1.25, 100.0, 0.05, annahmen=Annahmen(n_d=n_d)))

    assert fp((7, 8, 9)) != fp((9, 8, 7)) and fp((7, 8, 9)) == fp((7, 8, 9))
