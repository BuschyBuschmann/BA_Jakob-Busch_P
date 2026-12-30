"""Bericht der Beispieldatei: Ausführung im echten Jupyter-Kernel gleich den Ausgaben im Notebook.

Ohne ``Input/20261012_ref_Mitte.svd`` übersprungen. ``nbclient`` und ``ipykernel`` stehen in der
Gruppe ``dev``; am Messrechner werden sie nicht gebraucht.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from ldv_automation.auswertung.export import sha256_datei
from ldv_automation.bericht import erzeuge_bericht

DATEI = Path(__file__).resolve().parents[3] / "Input" / "20261012_ref_Mitte.svd"
pytestmark = pytest.mark.skipif(not DATEI.is_file(), reason="Messdatei nicht vorhanden")


@pytest.fixture(scope="module")
def bericht(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Bericht einer Kopie; die Kopie liegt danach nur noch neben dem Notebook (anderer Ordner)."""
    quelle = tmp_path_factory.mktemp("Quelle Ü")
    kopie = Path(shutil.copy(DATEI, quelle / "Messung 1.svd"))
    vorher = sha256_datei(kopie)
    nb = erzeuge_bericht(kopie, formen_max=2)
    assert sha256_datei(kopie) == vorher
    ziel = tmp_path_factory.mktemp("Anderer Rechner")
    shutil.move(kopie, ziel / kopie.name)
    return Path(shutil.move(nb, ziel / nb.name))


def _ausgaben(nb: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(o["data"]) for z in nb["cells"] for o in z.get("outputs", ()) if "data" in o]


def test_inhalt_der_beispieldatei(bericht: Path) -> None:
    nb = json.loads(bericht.read_text(encoding="utf-8"))
    text = "\n".join(a.get("text/markdown", "") for a in _ausgaben(nb))
    assert "2 von 114 Spitzen" in text  # Vib Z/Ref1, Prototyp FINAL-R074-PLAN
    assert "7ef46262df0055f5a45470ae0fc5e6bde547624cdee6b5dc3838060a452e790b" in text
    # Fachabnahme FINAL-FACHABN, unabhängig aus den Rohspektren gerechnet (r, Median und Maximum d)
    assert "0,03 % von 214980 Werten" in text
    assert "Median 1,9 %, Maximum 8,7 % (Punkt 132)" in text.replace("\\", "")
    assert "±20 Linien (±12,5 Hz)" in text
    assert sum("image/png" in a for a in _ausgaben(nb)) == 7
    assert bericht.stat().st_size < 2_000_000


def test_im_kernel_von_oben_nach_unten_ausfuehrbar(
    bericht: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nbformat = pytest.importorskip("nbformat")
    nbclient = pytest.importorskip("nbclient")
    pytest.importorskip("ipykernel")
    # Der Kernel ist ein eigener Prozess und soll genau diesen Quellstand benutzen
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[2] / "src"))
    nb = nbformat.read(bericht, as_version=4)
    nbformat.validate(nb)
    alt = _ausgaben(nb)
    nbclient.NotebookClient(
        nb, timeout=300, resources={"metadata": {"path": str(bericht.parent)}}
    ).execute()
    neu = _ausgaben(nb)
    assert [set(a) for a in neu] == [set(a) for a in alt]
    for a, n in zip(alt, neu, strict=True):
        if "text/markdown" in a and "SHA-256" not in a["text/markdown"]:
            assert n["text/markdown"] == a["text/markdown"]  # nur der Dateiort darf abweichen
