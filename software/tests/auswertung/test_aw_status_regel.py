"""Status-Regel „bestätigt …“ projektweit (KONVENTIONEN, Nutzerentscheidung 2026-11-19; Paket A7).

Eine Annahme gilt nur als bestätigt, wenn ihr Status mit „bestätigt“ beginnt (Groß-/Klein-
schreibung und führender Leerraum egal). Jeder andere Text lässt sie offen (fail-closed) – in
``AnnahmeEintrag.ist_annahme`` (Oberfläche, Plausibilität P-11) ebenso wie in P-10 und der
Animation.
"""

from __future__ import annotations

import pytest

from ldv_automation.auswertung.annahmen import (
    AnnahmeEintrag,
    Annahmen,
    ist_status_bestaetigt,
)
from ldv_automation.darstellung.animation3d import ist_bestaetigt
from ldv_automation.gui.anzeige_auswerten import unbestaetigte_annahmen


def _eintrag(status: str) -> AnnahmeEintrag:
    return AnnahmeEintrag(nr="M8", parameter="p", wert="w", status=status, beschreibung="b")


@pytest.mark.parametrize(
    ("status", "erwartet"),
    [
        ("bestätigt am 2026-11-02", True),
        ("  Bestätigt (Daniel)", True),
        ("BESTÄTIGT", True),
        ("Annahme", False),
        ("Annahme (offen)", False),
        ("offen", False),
        ("unbestätigt", False),
        ("nicht bestätigt", False),
        ("", False),
    ],
)
def test_status_regel(status: str, erwartet: bool) -> None:
    assert ist_status_bestaetigt(status) is erwartet
    e = _eintrag(status)
    assert e.ist_bestaetigt is erwartet
    assert e.ist_annahme is (not erwartet)
    assert ist_bestaetigt(e) is erwartet
    assert (len(unbestaetigte_annahmen("phase", [e])) == 1) is (not erwartet)


def test_p10_und_p11_folgen_der_regel() -> None:
    from ldv_automation.auswertung.plausibilitaet import p10_punktstatus, p11_annahmen

    offen = Annahmen(status={"M6": "offen"}, gueltig=(True,) * 3)
    assert p10_punktstatus(offen, 3).status == "hinweis"  # unbekannter Text bleibt offen
    ok = Annahmen(status={"M6": "bestätigt am 2026-11-02"}, gueltig=(True,) * 3)
    assert p10_punktstatus(ok, 3).status == "ok"
    assert "M6" in p11_annahmen(offen).grund
    assert "M6" not in p11_annahmen(ok).grund


@pytest.mark.parametrize(
    "status", ["bestätigt am 2026-11-02", "  Bestätigt", "Annahme", "Annahme (offen)", "offen", ""]
)
def test_werkzeug_abbildungen_folgt_derselben_regel(status: str) -> None:
    """``tools/auswertung/abbildungen.py`` hat die Regel inline; beide müssen übereinstimmen."""
    import abbildungen

    meta = {"annahmen": [{"nr": "M8", "status": status}]}
    offen = "M8" in abbildungen.fusszeile(meta).split("Annahmen offen:")[1]
    assert offen is (not ist_status_bestaetigt(status))
