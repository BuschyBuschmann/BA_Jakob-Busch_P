"""M4b Schritt 4: Vertrag Sitzung <-> Seite „Einstellungen“ (Qt-frei).

Die echte ``Sitzung`` erfüllt ``EinstellungenKern`` und ``EinstellungenLeser`` (``gui/fassade.py``)
strukturell, mit denselben Signaturen wie die Attrappe der Oberflächentests, und ihre
``EinstellungsLesung`` passt zu ``LesungBild`` und zum Modell der Seite (Schlüssel
``kanal.<i>.<feld>``).
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest
from gui_einstellungen_hilfen import EinstellungenAttrappe, KernAttrappe

from ldv_automation.ablauf.einstellungen import EinstellungsLesung
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator
from ldv_automation.gui.einstellungen_modell import (
    GRUND_GENERATOR,
    EinstellungenModell,
    FeldZustand,
)
from ldv_automation.gui.fassade import EinstellungenKern, EinstellungenLeser
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")
LESER = ("lies_geraete_einstellungen", "lade_set_datei", "speichere_set_datei")
ABFRAGEN = ("einstellungs_lesung", "psv_einstellungsdialog_offen")


def _sitzung(tmp_path: Path) -> Sitzung:
    uhr = Testuhr()

    def fabrik(art: Betriebsart) -> Messgeraet:
        return Simulator(uhr.monotonic, betriebsart=art.value)

    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    sitzung = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.SIMULATOR,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
    )
    sitzung.verarbeite()
    sitzung.verbinde()
    sitzung.verarbeite()
    return sitzung


def test_sitzung_erfuellt_kern_und_leser(tmp_path: Path) -> None:
    sitzung = _sitzung(tmp_path)
    assert isinstance(sitzung, EinstellungenKern)
    assert isinstance(sitzung, EinstellungenLeser)  # runtime_checkable: alle Methoden vorhanden


def test_attrappe_und_sitzung_haben_gleiche_signaturen() -> None:
    assert isinstance(EinstellungenAttrappe(), EinstellungenLeser)
    assert not isinstance(KernAttrappe(), EinstellungenLeser)  # Kern allein: Leser fehlt
    for name in (*LESER, *ABFRAGEN):
        echt = inspect.signature(getattr(Sitzung, name))
        attrappe = inspect.signature(getattr(EinstellungenAttrappe, name))
        assert [(p.name, p.kind, p.default) for p in echt.parameters.values()] == [
            (p.name, p.kind, p.default) for p in attrappe.parameters.values()
        ], name


def test_echte_lesung_erfuellt_lesungbild_und_modell_der_seite(tmp_path: Path) -> None:
    sitzung = _sitzung(tmp_path)
    assert sitzung.einstellungs_lesung() is None
    nr = sitzung.lies_geraete_einstellungen()
    sitzung.verarbeite()
    lesung = sitzung.einstellungs_lesung()
    assert isinstance(lesung, EinstellungsLesung) and lesung.anfrage == nr and lesung.ok
    # LesungBild-Eigenschaften vorhanden und von passendem Typ
    assert isinstance(lesung.anfrage, int) and isinstance(lesung.ok, bool)
    assert lesung.meldung is None or isinstance(lesung.meldung, str)
    assert lesung.stufen is not None and lesung.stufen.kanal_anzahl == 4

    modell = EinstellungenModell()
    modell.uebernimm_lesung(lesung)
    assert modell.gelesen and modell.kanal_anzahl() == 4
    # Werte-Schlüssel der Lesung sind Felder des Modells (kanal.<i>.<feld> für jeden Kanal)
    assert set(lesung.werte) | set(lesung.nicht_lesbar) <= set(modell.felder)
    assert "kanal.4.aktiv" in lesung.werte and "kanal.5.aktiv" not in modell.felder
    gelesen = modell.anzeige("fft.linien")
    assert gelesen.zustand is FeldZustand.GLEICH
    assert gelesen.ist_text == str(lesung.werte["fft.linien"])
    # nicht lesbares Feld: Fehler mit Grund des Geräts
    k = "kanal.1.eingangsbereich_v"
    assert k in lesung.nicht_lesbar
    anzeige = modell.anzeige(k)
    assert anzeige.zustand is FeldZustand.FEHLER and anzeige.grund == lesung.nicht_lesbar[k]
    # Generatorfelder: nicht Teil der Lesung; die Seite zeigt sie gesperrt bzw. als Anzeige
    generator = [k for k in modell.felder if k.startswith("generator.")]
    assert generator
    for k in generator:
        assert k not in lesung.werte and k not in lesung.nicht_lesbar
        a = modell.anzeige(k)
        assert a.zustand in (FeldZustand.GESPERRT, FeldZustand.ANZEIGE)  # nie FEHLER
        if modell.felder[k].spec.schreibbarkeit == "nur_anregung":
            assert a.zustand is FeldZustand.GESPERRT and a.grund == GRUND_GENERATOR


def test_dialogstatus_und_ergebnis_typen(tmp_path: Path) -> None:
    sitzung = _sitzung(tmp_path)
    assert sitzung.psv_einstellungsdialog_offen() is None
    sitzung.lies_geraete_einstellungen()
    sitzung.verarbeite()
    assert sitzung.psv_einstellungsdialog_offen() is None  # Lesen ändert den Status nicht


@pytest.mark.parametrize("name", [*LESER, *ABFRAGEN])
def test_alle_leser_methoden_sind_dokumentiert(name: str) -> None:
    assert inspect.getdoc(getattr(Sitzung, name))
