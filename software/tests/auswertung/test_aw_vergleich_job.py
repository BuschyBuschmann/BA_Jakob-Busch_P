"""``vergleich_job`` (B1 Teil 1, R-075/R-076, FG-05) an synthetischen Messdaten.

``lade_svd`` wird durch eine Funktion ersetzt, die je Pfad synthetische Messdaten (Raster 9 x 15,
drei Moden, wie ``test_aw_rf_kennwerte``) liefert. Referenz ist der direkte Kernaufruf.
"""

from __future__ import annotations

import ast
import dataclasses
import pickle
from pathlib import Path

import numpy as np
import pytest
from aw_referenz import DF_HZ, erwartungswert_paar, mobilitaet_sdof

import ldv_automation.auswertung.jobs as jobmodul
from ldv_automation.auswertung import Messdaten, werte_aus
from ldv_automation.auswertung.annahmen import SchwellenStufe2
from ldv_automation.auswertung.daten import Herkunft
from ldv_automation.auswertung.jobs import VergleichErgebnis, vergleich_job
from ldv_automation.auswertung.kennwerte import (
    KennwertEingang,
    berechne_mac_matrizen,
    erstelle_kennwerttabelle,
)
from ldv_automation.auswertung.laden import Dateieinstellungen, Geladen, LadeFehler
from ldv_automation.hintergrund import AuftragFehler, DirektAusfuehrer

NX, NY, D = 9, 15, 0.029
GX, GY = np.meshgrid(np.arange(NX) * D, np.arange(NY) * D, indexing="ij")
X, Y = GX.ravel(), GY.ravel()
LX, LY = (NX - 1) * D, (NY - 1) * D
LAB = np.arange(1, 136)
PAAR = ("Vib Z", "Ref1")


def _phi(m: int, n: int) -> np.ndarray:
    return np.asarray(
        np.sin(m * np.pi * (X + D) / (LX + 2 * D)) * np.sin(n * np.pi * (Y + D) / (LY + 2 * D))
    )


MODEN = [(_phi(1, 1), 60.0), (_phi(2, 1), 110.0), (_phi(1, 2), 170.0)]


def _daten(pfad: str, sha: str, df_off: float = 0.0) -> Messdaten:
    f = DF_HZ * (np.arange(1, 1601, dtype=np.float64) + df_off)
    h = sum(form[:, None] * mobilitaet_sdof(f, fn_hz=fn, zeta=0.004)[None, :] for form, fn in MODEN)
    daten = erwartungswert_paar(h, 1.0, 0.0, 0.0, form=(135, 1600))
    daten = dataclasses.replace(
        daten,
        frequenz_hz=f,
        punkte=dataclasses.replace(
            daten.punkte, label=LAB.astype(np.int64), koordinaten_m=np.column_stack([X, Y, 0 * X])
        ),
    )
    return dataclasses.replace(daten, herkunft=Herkunft(pfad=pfad, sha256=sha))


EINSTELLUNG = Dateieinstellungen(
    bandbreite_hz=400.0,
    linien=1600,
    delta_f_hz=DF_HZ,
    abtastfrequenz_hz=1000.0,
    mittelung=None,
    punkte=135,
    referenzen=(("Ref1", "N"),),
)
QUELLEN = {"/d/a.svd": ("a" * 64, 0.0), "/d/b.svd": ("b" * 64, 0.37), "/d/c.svd": ("c" * 64, 0.0)}


@pytest.fixture
def lade(monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[str, float]]:
    quellen = dict(QUELLEN)

    def fake(pfad: str) -> Geladen:
        sha, off = quellen[pfad]
        return Geladen(messdaten=_daten(pfad, sha, off), einstellungen=EINSTELLUNG)

    monkeypatch.setattr(jobmodul, "lade_svd", fake)
    return quellen


def _eingaenge(namen: list[str], pfade: list[str]) -> list[KennwertEingang]:
    return [
        KennwertEingang(name=n, auswertung=werte_aus(_daten(p, QUELLEN[p][0], QUELLEN[p][1])))
        for n, p in zip(namen, pfade, strict=True)
    ]


def test_zwei_messungen_gleich_direktem_kernaufruf(lade: dict[str, tuple[str, float]]) -> None:
    pfade = ["/d/a.svd", "/d/b.svd"]
    shas = [QUELLEN[p][0] for p in pfade]
    erg = vergleich_job(pfade, ["A", "B"], shas, PAAR)
    ein = _eingaenge(["A", "B"], pfade)
    soll_t = erstelle_kennwerttabelle(ein, PAAR, schwellen2=SchwellenStufe2(df_tol_faktor=2.0))
    (soll_m,) = berechne_mac_matrizen(ein, soll_t, paare=[(0, 1)], quelle="cph", warn_n=10)
    assert isinstance(erg, VergleichErgebnis)
    assert [z.zellen[0].f_hz for z in erg.tabelle.zeilen] == [  # type: ignore[union-attr]
        z.zellen[0].f_hz  # type: ignore[union-attr]
        for z in soll_t.zeilen
    ]
    assert erg.tabelle.df_tol_hz == soll_t.df_tol_hz
    (m,) = erg.mac
    np.testing.assert_array_equal(m.matrix, soll_m.matrix)
    assert m.n_gemeinsam == soll_m.n_gemeinsam == 135
    assert erg.namen == ("A", "B") and erg.sha256 == tuple(shas)
    assert erg.paar == PAAR and erg.df_tol_faktor == 2.0 and erg.warn_n == 10
    assert erg.paare == ((0, 1),)


def test_drei_messungen_pflichtpaare_und_optional_bc(lade: dict[str, tuple[str, float]]) -> None:
    pfade = ["/d/a.svd", "/d/b.svd", "/d/c.svd"]
    shas = [QUELLEN[p][0] for p in pfade]
    erg = vergleich_job(pfade, ["A", "B", "C"], shas, PAAR)
    assert erg.paare == ((0, 1), (0, 2)) and len(erg.mac) == 2
    # C ist gleich A: Diagonale 1 (A2 aus R-076)
    np.testing.assert_allclose(np.diag(erg.mac[1].matrix), 1.0, atol=1e-12)
    erg3 = vergleich_job(
        pfade,
        ["A", "B", "C"],
        shas,
        PAAR,
        df_tol_faktor=3.0,
        warn_n=200,
        paare=[(0, 1), (0, 2), (1, 2)],
    )
    assert erg3.paare == ((0, 1), (0, 2), (1, 2)) and len(erg3.mac) == 3
    assert erg3.tabelle.df_tol_hz == pytest.approx(3.0 * DF_HZ)
    assert erg3.warn_n == 200 and erg3.df_tol_faktor == 3.0
    # n=135 < 200: Kennzeichen wenige_punkte
    assert all("wenige_punkte" in m.kennzeichen for m in erg3.mac)


def test_ergebnis_pickle_bar(lade: dict[str, tuple[str, float]]) -> None:
    erg = vergleich_job(["/d/a.svd", "/d/b.svd"], ["A", "B"], [None, None], PAAR)
    zurueck = pickle.loads(pickle.dumps(erg))
    assert zurueck.namen == erg.namen and zurueck.sha256 == erg.sha256
    np.testing.assert_array_equal(zurueck.mac[0].matrix, erg.mac[0].matrix)
    assert len(pickle.dumps(erg)) < 4 * 1024 * 1024


@pytest.mark.parametrize(
    ("kwargs", "text"),
    [
        ({"pfade": ["/d/a.svd"], "namen": ["A"], "shas": [None]}, "2 bis 3"),
        (
            {
                "pfade": ["/d/a.svd"] * 4,
                "namen": list("ABCD"),
                "shas": [None] * 4,
            },
            "2 bis 3",
        ),
        ({"namen": ["A"]}, "gleich viele"),
        ({"df_tol_faktor": float("nan")}, "Δf_tol"),
        ({"df_tol_faktor": float("inf")}, "Δf_tol"),
        ({"df_tol_faktor": -0.1}, "Δf_tol"),
        ({"warn_n": 1}, "Warnschwelle"),
        ({"warn_n": 2.5}, "Warnschwelle"),
        ({"warn_n": True}, "Warnschwelle"),
        ({"paare": [(0, 0)]}, "Messungspaar"),
        ({"paare": [(0, 2)]}, "Messungspaar"),
    ],
)
def test_eingabefehler_vor_der_rechnung(
    monkeypatch: pytest.MonkeyPatch, kwargs: dict[str, object], text: str
) -> None:
    def verboten(_pfad: str) -> Geladen:
        raise AssertionError("darf vor der Prüfung nicht laden")

    monkeypatch.setattr(jobmodul, "lade_svd", verboten)
    args: dict[str, object] = {
        "pfade": ["/d/a.svd", "/d/b.svd"],
        "namen": ["A", "B"],
        "shas": [None, None],
        "paar": PAAR,
    }
    args.update(kwargs)
    with pytest.raises(ValueError, match=text):
        vergleich_job(**args)  # type: ignore[arg-type]


def test_geaenderte_datei_sha_abweichend(lade: dict[str, tuple[str, float]]) -> None:
    with pytest.raises(LadeFehler, match="verändert"):
        vergleich_job(["/d/a.svd", "/d/b.svd"], ["A", "B"], ["a" * 64, "x" * 64], PAAR)
    # Datei ändert sich zwischen zwei Läufen: Stempel trägt die neue SHA-256
    lade["/d/b.svd"] = ("d" * 64, 0.37)
    erg = vergleich_job(["/d/a.svd", "/d/b.svd"], ["A", "B"], [None, None], PAAR)
    assert erg.sha256 == ("a" * 64, "d" * 64)


def test_kanalpaar_fehlt_wird_hinweis(lade: dict[str, tuple[str, float]]) -> None:
    erg = vergleich_job(["/d/a.svd", "/d/b.svd"], ["A", "B"], [None, None], ("Vib X", "Ref1"))
    assert any("Kanalpaar" in h for h in erg.tabelle.hinweise)
    assert np.all(np.isnan(erg.mac[0].matrix))


def test_ueber_direktausfuehrer_fehler_als_auftragfehler(
    lade: dict[str, tuple[str, float]],
) -> None:
    ausfuehrer = DirektAusfuehrer()
    auftrag = ausfuehrer.starte(vergleich_job, ["/d/a.svd"], ["A"], [None], PAAR)
    with pytest.raises(AuftragFehler, match="2 bis 3"):
        auftrag.ergebnis()
    ok = ausfuehrer.starte(vergleich_job, ["/d/a.svd", "/d/b.svd"], ["A", "B"], [None, None], PAAR)
    assert ok.fertig() and isinstance(ok.ergebnis(), VergleichErgebnis)


def test_jobs_modul_qt_frei() -> None:
    quelle = Path(jobmodul.__file__).read_text(encoding="utf-8")
    module = {
        n.split(".")[0]
        for k in ast.walk(ast.parse(quelle))
        for n in (
            [a.name for a in k.names]
            if isinstance(k, ast.Import)
            else [k.module or ""]
            if isinstance(k, ast.ImportFrom) and k.level == 0
            else []
        )
    }
    assert not module & {"PySide6", "PyQt5", "PyQt6", "matplotlib"}
