"""Anzeige der Betriebssperre ohne Qt (SK-2): Bedienbarkeit, Hinweis und Sperrtexte."""

from __future__ import annotations

import pytest
from gui_hilfen import bild, eintrag

from ldv_automation.gui.anzeige import (
    SPERRE_GRUND,
    bedienbarkeit,
    hinweis,
    ist_gesperrt,
)
from ldv_automation.sitzung import Betriebsart, SperrBild

FREMD = SperrBild(
    zustand="fremd",
    gesperrt=True,
    text="Gesperrt: Skript läuft – Skript (PID 42, seit 10:00, x.py).",
)
VERWAIST = SperrBild(
    zustand="verwaist",
    gesperrt=True,
    text="Gesperrt: verwaiste Sperre – … python -m ldv_automation sperre --aufheben",
)
FREI = SperrBild(zustand="frei", gesperrt=False, text="Keine Sperre gehalten.")
EIGENE = SperrBild(zustand="eigene", gesperrt=False, text="Sperre von diesem Prozess gehalten.")

ALLE = {
    "start",
    "pause",
    "abbrechen",
    "messung_neu",
    "pausenpunkt_neu",
    "entfernen",
    "hoch",
    "runter",
    "uebernehmen",
    "laden",
    "speichern",
    "betriebsart",
    "verbinden",
    "geraet",
    "einstellungen",
}


def test_ohne_sperre_und_bei_freier_oder_eigener_sperre_gilt_die_normale_bedienbarkeit() -> None:
    basis = bedienbarkeit(bild(eintraege=[eintrag()]), None)
    assert set(basis) == ALLE and basis["messung_neu"].aktiv
    for sperre in (FREI, EIGENE):
        b = bild(eintraege=[eintrag()], sperre=sperre)
        assert not ist_gesperrt(b)
        assert bedienbarkeit(b, None) == basis
        assert hinweis(b) == hinweis(bild(eintraege=[eintrag()]))
    assert not ist_gesperrt(bild())


@pytest.mark.parametrize("sperre", [FREMD, VERWAIST])
def test_gesperrte_bedienung_deaktiviert_alles_ausser_speichern_und_geraeteinfo(
    sperre: SperrBild,
) -> None:
    e = eintrag()
    b = bild(eintraege=[e], betriebsart=Betriebsart.TROCKENLAUF, sperre=sperre, verbindung=None)
    assert ist_gesperrt(b)
    k = bedienbarkeit(b, e.id)
    assert set(k) == ALLE
    offen = {name for name, knopf in k.items() if knopf.aktiv}
    assert offen == {"speichern", "geraet"}
    assert all(k[n].grund == SPERRE_GRUND for n in ALLE - offen)
    assert k["start"].text == "Start" and k["verbinden"].text == "Verbinden"
    h = hinweis(b)
    assert h is not None and h.fall == "9" and h.stil == "warn" and not h.alarm
    assert sperre.text in h.text and not h.knoepfe


def test_gesperrt_hat_vorrang_vor_jedem_anderen_hinweis() -> None:
    b = bild(sperre=FREMD, waechter_s=12.0, zuruecksetzen_moeglich=True)
    h = hinweis(b)
    assert h is not None and h.fall == "9"


def test_verbinden_knopf_heisst_trennen_wenn_verbunden() -> None:
    k = bedienbarkeit(bild(sperre=FREMD), None)  # Attrappe ist verbunden
    assert k["verbinden"].text == "Trennen" and not k["verbinden"].aktiv
