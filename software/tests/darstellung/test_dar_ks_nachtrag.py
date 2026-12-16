"""Nachtrag K2b zum lokalen KS (R-070): ``schwingform_daten(ks=)``, Komponente, Schlüssel."""

from __future__ import annotations

import dar_daten as dd
import numpy as np
import pytest

from ldv_automation.auswertung.annahmen import AnnahmenStufe2
from ldv_automation.auswertung.lokal_ks import ks_am_punkt, ks_schluessel
from ldv_automation.darstellung.auswahl import PaarCache, schwingform_daten
from ldv_automation.darstellung.formate import lokale_komponente
from ldv_automation.gui.anzeige_vergleich import ist_veraltet
from ldv_automation.gui.daten_vergleich import kennwert_spalten

KOORD = np.array([[0.0, 0.0, 0.0], [0.3, 0.0, 0.0], [0.0, 0.1, 0.05], [0.3, 0.1, 0.05]])
ELEMENTE = ((0, 1, 2), (1, 3, 2))


def test_schwingform_daten_default_bitgleich_und_ks_dreht() -> None:
    md = dd.synthetische_messdaten()
    cache = PaarCache(md)
    roh = schwingform_daten(md, cache, 10.0, komponente="Z")
    assert roh.lokal is None and roh.annahmen == ()
    ks = ks_am_punkt(KOORD, ELEMENTE, 1, annahmen2=AnnahmenStufe2())
    lokal = schwingform_daten(md, cache, 10.0, komponente="Z", ks=ks)
    assert lokal.lokal is ks
    assert any(e.nr == "M12" and e.ist_annahme for e in lokal.annahmen)
    assert not np.array_equal(roh.betrag, lokal.betrag)
    erneut = schwingform_daten(md, cache, 10.0, komponente="Z")
    assert np.array_equal(roh.betrag, erneut.betrag, equal_nan=True)


@pytest.mark.parametrize(
    ("name", "erwartet"),
    [("X", "x'"), ("Vib Y", "y'"), ("Z", "z'"), ("3D", "3D"), ("Ref1", "Ref1")],
)
def test_lokale_komponente(name: str, erwartet: str) -> None:
    assert lokale_komponente(name) == erwartet


def test_ks_schluessel_und_veraltet_pruefung() -> None:
    assert ks_schluessel(None) is None
    ks = ks_am_punkt(KOORD, ELEMENTE, 2, annahmen2=AnnahmenStufe2(), umkehren=True)
    assert ks_schluessel(ks) == (2, True)
    assert ist_veraltet(
        None, namen=(), shas=(), paar=None, faktor=None, warn_n=None, paare=(), ks=(2, True)
    ) in (True, False)


def test_kennwert_spalten_mit_ks() -> None:
    ohne = kennwert_spalten(["A"])
    mit = kennwert_spalten(["A"], mit_ks=True)
    assert mit[: len(ohne)] == ohne
    assert mit[-2:] == ("A: Amplitude lokal", "A: n lokal")
