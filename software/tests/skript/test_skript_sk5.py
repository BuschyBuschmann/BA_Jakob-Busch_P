"""Korrekturen SK-5: leerer Durchgang, Betriebsartwechsel bei belegter Sperre, Wiederverwendung."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, an_sync, messdaten, oeffne_sync, set_datei, sperrdatei

from ldv_automation.ablauf.steuerung import DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import Durchgang, GeraetBelegt, Politik, SkriptFehler, an
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre

KEINE_MESSUNG = "keine wartende Messung"


def test_m1_start_auf_leerer_warteschlange_wird_verweigert(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        for aufruf in (s.trockenlauf, s.messen, s.starte_trockenlauf, s.starte_messung):
            with pytest.raises(ValueError, match=KEINE_MESSUNG):
                aufruf()
        assert s.sitzung.betriebsart is Betriebsart.SIMULATOR  # nichts am Gerät geschehen
        assert s.sitzung.zustandsbild().durchgang is DurchgangZustand.BEREIT
        assert s.sitzung.zustandsbild().durchgangsordner is None


def test_m1_nur_pausenpunkt_ohne_messung(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.pausenpunkt("nur ein Halt")
        with pytest.raises(ValueError, match=KEINE_MESSUNG):
            s.trockenlauf()


def test_m1_zweiter_trockenlauf_ohne_zuruecksetzen_wird_verweigert(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        assert s.trockenlauf().vollstaendig
        with pytest.raises(ValueError, match=KEINE_MESSUNG):
            s.trockenlauf()
        s.zuruecksetzen()
        assert s.trockenlauf().vollstaendig


def test_m1_sitzung_starte_verweigert_ohne_wartende_messung(tmp_path: Path) -> None:
    uhr = Testuhr()
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
    )
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    with pytest.raises(ValueError, match=KEINE_MESSUNG):
        s.starte("x")
    assert s.zustandsbild().durchgang is DurchgangZustand.BEREIT


def test_m1_bericht_ohne_fertige_messung_ist_nie_vollstaendig(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        bericht = s.trockenlauf()
        assert bericht.vollstaendig
        leer = dataclasses.replace(bericht.bild, zusammenfassung={})
        d = Durchgang(s, "x", Politik(), None)
        assert d._bericht(leer).vollstaendig is False  # VOLLSTAENDIG, aber nichts fertig
        assert d._bericht(dataclasses.replace(leer, zusammenfassung=None)).vollstaendig is False


def test_m1_betriebsartwechsel_bei_belegter_psv_sperre_wird_geraet_belegt(tmp_path: Path) -> None:
    """SperreBelegt aus ``setze_betriebsart`` wird wie beim Verbinden zu ``GeraetBelegt``."""
    uhr = Testuhr()
    sitzung = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path),
        betriebssperre=Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "x.py"),
        sperre_pflicht=lambda art: art is not Betriebsart.SIMULATOR,  # nur die „echte PSV“
    )
    huelle = an(sitzung, synchron=True, simulator=True, uhr=uhr)
    fremd = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    with huelle as s:  # Simulator: keine Sperre nötig
        s.messung("M1", set_datei(tmp_path))
        fremd.halte()  # die Oberfläche ist mit der PSV verbunden
        with pytest.raises(GeraetBelegt, match="Oberfläche ist verbunden"):
            s.trockenlauf()
        assert s.sitzung.betriebsart is Betriebsart.SIMULATOR
        assert s.sitzung.zustandsbild().verbunden
    fremd.gib_frei()


def test_m3_geschlossene_sitzung_ist_nicht_wiederverwendbar(tmp_path: Path) -> None:
    huelle = oeffne_sync(tmp_path)
    with huelle:
        pass
    with pytest.raises(SkriptFehler, match="geschlossen"), huelle:
        pytest.fail("darf nicht betreten werden")  # pragma: no cover
    huelle2, _, _ = an_sync(tmp_path / "b")
    with huelle2:
        pass
    with pytest.raises(SkriptFehler, match="geschlossen"):
        huelle2.__enter__()


def test_m2_docstring_und_anleitung_nennen_den_unterstuetzten_zugriff() -> None:
    from ldv_automation import skript

    doc = skript.SkriptSitzung.__doc__ or ""
    assert "kein unterstützter Zugriff" in doc and "R-081" in doc
    anleitung = (Path(skript.__file__).resolve().parents[2] / "docs" / "skript.md").read_text(
        "utf-8"
    )
    assert "s.sitzung" in anleitung and "kein unterstützter Zugriff" in anleitung
    assert "Testhilfe" in (skript.an.__doc__ or "") and "Testhilfe" in anleitung
