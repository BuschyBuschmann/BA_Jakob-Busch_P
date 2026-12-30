"""Foto des Versuchsaufbaus für die Thesis: Ausschnitt ohne Metadaten.

Aufruf::

    software/.venv/bin/python in_progress/thesis/abbildungen/foto.py

Quelle ist ``foto_06`` des Termins am 2. November 2026 (nur gelesen). Das Ergebnis
``versuchsaufbau.jpg`` ist ein Ausschnitt ohne Personen; die beschriftete Schachtel am unteren Rand ist abgeschnitten;
EXIF und andere Metadaten werden nicht übernommen.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageOps

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

from gemeinsam import REPO, schreibe_manifest  # noqa: E402

QUELLE = (
    REPO / "in_progress/versuche/2026-11-02_prototyp/fotos/foto_06_42a858ee.jpg"
)
AUSSCHNITT = (150, 600, 1400, 1365)
"""Links, oben, rechts, unten in Pixeln des 1512 x 2016 Pixel großen Fotos."""


def main() -> int:
    with Image.open(QUELLE) as bild:
        aus = ImageOps.exif_transpose(bild).convert("RGB").crop(AUSSCHNITT)
    neu = Image.new("RGB", aus.size)  # neues Bild: übernimmt keine Metadaten
    neu.paste(aus)
    ziel = HIER / "versuchsaufbau.jpg"
    neu.save(ziel, quality=88)
    schreibe_manifest(
        "versuchsaufbau",
        Path(__file__),
        [ziel],
        {"ausschnitt_px": list(AUSSCHNITT), "groesse_px": list(neu.size)},
        quellen=[QUELLE],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
