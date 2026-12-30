"""Erzeugen, Ausführen und Schreiben des Notebooks (A1, A2, A4)."""

from __future__ import annotations

import ast
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import ber_daten as bd
import pytest

from ldv_automation.auswertung import laden
from ldv_automation.auswertung.export import sha256_datei
from ldv_automation.auswertung.laden import LadeFehler
from ldv_automation.bericht import notebook as nbm
from ldv_automation.bericht.jobs import bericht_job
from ldv_automation.bericht.notebook import (
    BerichtFehler,
    erzeuge_bericht,
    erzeuge_berichte,
    schreibe_notebook,
)
from ldv_automation.protokoll.version import BuildInfo

INFO = BuildInfo(paket_version="9.9.9", git_hash="a" * 40, git_dirty=False, quelle="git")


@pytest.fixture
def messdatei(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    return bd.lege_messdatei_an(tmp_path, monkeypatch)


def _lies(pfad: Path) -> dict[str, Any]:
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    assert isinstance(daten, dict)
    return daten


def _text(nb: dict[str, Any]) -> str:
    return "\n".join(
        o["data"].get("text/markdown", "") for z in nb["cells"] for o in z.get("outputs", ())
    )


def test_bericht_entsteht_ohne_handarbeit_mit_allen_inhalten(messdatei: Path) -> None:
    ziel = erzeuge_bericht(
        messdatei,
        formen_max=2,
        build_info=INFO,
        jetzt=lambda: dt.datetime(2026, 12, 29, 10, 5, tzinfo=dt.UTC),
    )
    assert ziel == messdatei.with_name("Platte Größe_1_bericht.ipynb")
    nb = _lies(ziel)
    assert (nb["nbformat"], nb["nbformat_minor"]) == (4, 5)
    text = _text(nb)
    assert sha256_datei(messdatei) in text
    for wort in (
        "Annahme",
        "Betragsmittel",
        "Methode",
        "Schwingform",
        "Prüfung",
        "kollinearität C",
    ):
        assert wort in text
    bilder = [o for z in nb["cells"] for o in z.get("outputs", ()) if "image/png" in o["data"]]
    # Spektrum, FRF, Spitzen; zwei Schwingformen; Kohärenzkarte, AutoMAC
    assert len(bilder) == 3 + 2 + 2
    meta = nb["metadata"]["ldv_automation"]
    assert meta["format"] == "ldv_automation.bericht" and meta["format_version"] == 1
    assert meta["messdatei_sha256"] == sha256_datei(messdatei)
    assert meta["software"]["paket_version"] == "9.9.9"
    assert meta["erstellt"] == "2026-12-29T10:05:00+00:00"
    assert "9.9.9" in nb["cells"][0]["source"] and "29.12.2026 10:05" in nb["cells"][0]["source"]


def test_zell_ids_eindeutig_und_nummern_fortlaufend(messdatei: Path) -> None:
    zellen = _lies(erzeuge_bericht(messdatei))["cells"]
    ids = [z["id"] for z in zellen]
    assert len(set(ids)) == len(ids)
    nummern = [z["execution_count"] for z in zellen if z["cell_type"] == "code"]
    assert nummern == list(range(1, len(nummern) + 1))
    for z in zellen:
        if z["cell_type"] == "code":
            ast.parse(z["source"])  # gültiges Python


def test_entspricht_dem_offiziellen_schema(messdatei: Path) -> None:
    nbformat = pytest.importorskip("nbformat")
    nbformat.validate(nbformat.read(erzeuge_bericht(messdatei), as_version=4))


def test_nur_paketfunktionen_keine_eigenen_rechnungen(messdatei: Path) -> None:
    for z in _lies(erzeuge_bericht(messdatei))["cells"]:
        if z["cell_type"] != "code":
            continue
        for k in ast.walk(ast.parse(z["source"])):
            assert not isinstance(k, ast.BinOp | ast.FunctionDef | ast.For | ast.Lambda)
            if isinstance(k, ast.ImportFrom):
                assert (k.module or "").startswith("ldv_automation.")


def test_ohne_referenz_entsteht_ein_bericht_mit_hinweis(
    messdatei: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(laden, "lade_svd", bd.ersatz_leser(bd.messdaten(referenz=False)))
    text = _text(_lies(erzeuge_bericht(messdatei)))
    assert "keinen Referenzkanal" in text


@pytest.mark.parametrize(
    "pfad",
    [
        r"D:\Messdaten\DAL\BA Jakob Busch\Prüfling Ü\neu.svd",
        r"\\server\freigabe\t\u00e4.svd",
        "/daten/a'\"\n${x} {y} '''.svd",
        '/d/"""; import os; os.abort() #.svd',
    ],
)
def test_pfade_stehen_nur_als_literal_im_code(pfad: str) -> None:
    angaben = nbm.BerichtAngaben(
        messdatei=pfad, sha256="ab" * 32, software="x", erstellt=dt.datetime(2026, 1, 1)
    )
    zellen = nbm.baue_zellen(angaben)
    quellen = [z.quelle for z in zellen]
    treffer = [
        k
        for z in zellen
        if z.art == "code"
        for k in ast.walk(ast.parse(z.quelle))
        if isinstance(k, ast.Constant) and k.value == pfad
    ]
    assert len(treffer) == 1
    assert sum(repr(pfad) in q for q in quellen) == 1
    assert not any(pfad in z.quelle for z in zellen if z.art == "markdown")
    assert not any(
        isinstance(k, ast.Import) for z in zellen if z.art == "code" for k in ast.walk(
            ast.parse(z.quelle)
        )
    )  # fmt: skip


# --- Schreiben -------------------------------------------------------------------------------


def test_nie_ueberschreiben_naechste_nummer(messdatei: Path) -> None:
    erster = erzeuge_bericht(messdatei)
    inhalt = erster.read_bytes()
    assert erzeuge_bericht(messdatei).name == "Platte Größe_1_bericht_2.ipynb"
    assert erzeuge_bericht(messdatei).name == "Platte Größe_1_bericht_3.ipynb"
    assert erster.read_bytes() == inhalt


def test_ausdrueckliches_ziel_vorhanden_scheitert_vor_der_rechnung(
    messdatei: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ziel = tmp_path / "b.ipynb"
    ziel.write_text("alt", encoding="utf-8")

    def nie(*_a: object, **_k: object) -> None:
        raise AssertionError("darf nicht rechnen")

    monkeypatch.setattr(laden, "lade_svd", nie)
    with pytest.raises(FileExistsError, match=r"b\.ipynb"):
        erzeuge_bericht(messdatei, ziel)
    assert ziel.read_text(encoding="utf-8") == "alt"


def test_ziel_ohne_endung_oder_ordner_wird_abgewiesen(messdatei: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ipynb"):
        erzeuge_bericht(messdatei, tmp_path / "b.svd")
    with pytest.raises(FileNotFoundError, match="Zielordner"):
        erzeuge_bericht(messdatei, tmp_path / "fehlt" / "b.ipynb")


def test_formen_max_ungueltig(messdatei: Path) -> None:
    for wert in (-1, True, 1.5):
        with pytest.raises(ValueError, match="Schwingformen"):
            erzeuge_bericht(messdatei, formen_max=wert)  # type: ignore[arg-type]


def test_waehrend_des_laufs_entstandenes_ziel_bleibt_unberuehrt(
    messdatei: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ziel = tmp_path / "b.ipynb"
    echt = bd.ersatz_leser(bd.messdaten())
    fest = messdatei.with_name("Platte Größe_1_bericht.ipynb")

    def lade(pfad: Path, **k: object) -> object:
        ziel.write_text("fremd", encoding="utf-8")
        fest.write_text("fremd", encoding="utf-8")
        return echt(pfad, **k)

    monkeypatch.setattr(laden, "lade_svd", lade)
    with pytest.raises(FileExistsError):
        erzeuge_bericht(messdatei, ziel)
    assert ziel.read_text(encoding="utf-8") == "fremd"
    fest.unlink()
    neu = erzeuge_bericht(messdatei)  # automatischer Name weicht aus
    assert neu.name == "Platte Größe_1_bericht_2.ipynb"
    assert fest.read_text(encoding="utf-8") == "fremd"
    assert not list(tmp_path.rglob("*.tmp"))


def test_schreibfehler_hinterlaesst_nichts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def kaputt(*_a: object) -> None:
        raise OSError("voll")

    monkeypatch.setattr(os, "rename", kaputt)
    with pytest.raises(OSError, match="voll"):
        schreibe_notebook({"a": 1}, tmp_path / "b.ipynb")
    assert not list(tmp_path.iterdir())
    monkeypatch.undo()
    with pytest.raises(UnicodeEncodeError):
        schreibe_notebook({"a": "\udc80"}, tmp_path / "b.ipynb")
    assert not list(tmp_path.iterdir())


# --- Fehler ----------------------------------------------------------------------------------


def test_defekte_und_fehlende_datei(messdatei: Path, tmp_path: Path) -> None:
    messdatei.write_bytes(b"DEFEKT")
    with pytest.raises(BerichtFehler, match="keine PSV-Datei"):
        erzeuge_bericht(messdatei)
    assert [p.name for p in messdatei.parent.iterdir()] == [messdatei.name]
    with pytest.raises(LadeFehler, match="nicht gefunden"):
        erzeuge_bericht(tmp_path / "fehlt.svd")


def test_sha_erwartet_weicht_ab(messdatei: Path) -> None:
    with pytest.raises(LadeFehler, match="verändert"):
        erzeuge_bericht(messdatei, sha256_erwartet="cd" * 32)


def test_messdatei_waehrend_des_laufs_veraendert(
    messdatei: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    echt = bd.ersatz_leser(bd.messdaten())

    def lade(pfad: Path, **k: object) -> object:
        ergebnis = echt(pfad, **k)
        messdatei.write_bytes(b"neu")
        return ergebnis

    monkeypatch.setattr(laden, "lade_svd", lade)
    with pytest.raises(LadeFehler, match="verändert"):
        erzeuge_bericht(messdatei)
    assert not list(messdatei.parent.glob("*.ipynb"))


def test_zellfehler_nennt_den_abschnitt(messdatei: Path) -> None:
    with pytest.raises(BerichtFehler, match=r"Auswertung.*kein Kreuzspektrum"):
        erzeuge_bericht(messdatei, antriebspunkt=("Vib Z", "Ref2", "akzeleranz"))
    assert not list(messdatei.parent.glob("*.ipynb"))


# --- Ordner und Auftrag ----------------------------------------------------------------------


def test_ordner_ein_fehler_haelt_die_anderen_nicht_auf(messdatei: Path) -> None:
    ordner = messdatei.parent
    (ordner / "Platte Größe_10.SVD").write_bytes(b"Platzhalter 10")
    (ordner / "Platte Größe_2.svd").write_bytes(b"DEFEKT")
    (ordner / "notiz.txt").write_text("x", encoding="utf-8")
    gemeldet: list[str] = []
    ergebnisse = erzeuge_berichte(
        ordner, formen_max=0, melde=lambda e: gemeldet.append(e.messdatei.name)
    )
    namen = ["Platte Größe_1.svd", "Platte Größe_2.svd", "Platte Größe_10.SVD"]
    assert [e.messdatei.name for e in ergebnisse] == gemeldet == namen
    assert [e.bericht is not None for e in ergebnisse] == [True, False, True]
    assert ergebnisse[1].fehler is not None and "keine PSV-Datei" in ergebnisse[1].fehler
    with pytest.raises(NotADirectoryError):
        erzeuge_berichte(ordner / "fehlt")


def test_auftrag_fuer_den_hintergrundprozess(messdatei: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "b.ipynb"
    pfad = bericht_job(str(messdatei), str(ziel), sha256_datei(messdatei), None)
    assert pfad == str(ziel) and ziel.is_file()


def test_import_ohne_matplotlib_qt_und_jupyter() -> None:
    """Kommandozeile und Auftrag laden matplotlib erst beim Erzeugen (Startzeit)."""
    code = (
        "import sys; import ldv_automation.bericht, ldv_automation.bericht.kommandozeile, "
        "ldv_automation.bericht.jobs; "
        "print([m for m in ('matplotlib', 'PySide6', 'IPython', 'nbformat') if m in sys.modules])"
    )
    src = str(Path(nbm.__file__).resolve().parents[2])
    env = {**os.environ, "PYTHONPATH": src}
    aus = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True, env=env
    )
    assert aus.stdout.strip() == "[]"
