"""A3: Ende-zu-Ende-Abläufe der Probe-Anregung mit echter ``Sitzung`` (Fassade und Skript).

Prüft das Zusammenspiel von Einstellungen (M4/M4b/M5/M6), Generator-Zustandsmaschine (M8),
Probe (M9) und Messprotokoll Schema 4 gegen den Simulator. Nichts davon sagt etwas über das
Verhalten am Gerät.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from integration_hilfen import (
    GRENZE_V,
    Aufbau,
    baue,
    mit_punkten,
    set_datei,
    setze,
    warte,
)

from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.domaene import Messung
from ldv_automation.geraet.schnittstelle import GeraeteFehler, ZeitlimitFehler
from ldv_automation.geraet.simulator import LadeFehler, SimulatorKonfiguration
from ldv_automation.protokoll.messprotokoll import lese_messprotokoll
from ldv_automation.skript import SkriptSitzung, an
from ldv_automation.sperre import ART_SKRIPT

BASIS = SimulatorKonfiguration(generatoren_an=False)


def _protokolle(wurzel: Path) -> list[dict[str, Any]]:
    return [lese_messprotokoll(p) for p in sorted(wurzel.rglob("*.protokoll.json"))]


# --- Fassade (so spricht die Oberfläche mit der Sitzung) -------------------------------------


def test_fassade_ende_zu_ende_mit_set_messpunkt_probe_und_trennen(tmp_path: Path) -> None:
    nach_laden = mit_punkten(BASIS, punkte=4, amplitude_v=0.5)
    a = baue(tmp_path, nach_laden=nach_laden)
    s = a.sitzung
    bild = s.zustandsbild()
    assert bild.geraete_stand is not None and bild.geraete_stand.messpunkte == 9
    assert bild.geraete_stand.generator.amplitude_v == 0.0  # Stand beim Verbinden
    assert not s.probe_moeglich().moeglich

    # .set laden und zurücklesen: Einstellungen gelten als gesetzt, Messpunkte und Generator
    # der .set ersetzen den Stand beim Verbinden (A3-Befund F1)
    nr = s.lade_set_datei(set_datei(tmp_path))
    warte(a, lambda: (le := s.einstellungs_lesung()) is not None and le.anfrage == nr)
    lesung = s.einstellungs_lesung()
    assert lesung is not None and lesung.ok
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and stand.messpunkte == 4
    assert stand.generator.amplitude_v == 0.5 and "nach Laden" in stand.quelle
    assert s.probe_moeglich().gruende == ("kein Messpunkt gewählt",)
    with pytest.raises(ValueError, match=r"außerhalb 1 \.\.\. 4"):
        s.setze_probe_messpunkt(5)
    s.setze_probe_messpunkt(4)
    assert s.probe_moeglich().moeglich and s.zustandsbild().probe_messpunkt == 4

    # Probe mit der Amplitude aus dem Gerätestand (so macht es die Leiste)
    nummer = s.probe_start(
        AnregungsAuftrag(amplitude_v=stand.generator.amplitude_v or 0.0), amplitude_max_v=GRENZE_V
    )
    warte(a, lambda: s.zustandsbild().probe_befehle_fertig >= nummer)
    bild = s.zustandsbild()
    assert bild.probe_aktiv and bild.probe.phase == "ausgabe" and bild.probe.messpunkt == 4
    assert bild.probe.auftrag is not None and bild.probe.auftrag.amplitude_v == 0.5
    assert a.fabrik.sim.lies_generator().signalausgabe_ein is True

    # Trennen stoppt zuerst die Probe, gibt dann die Betriebssperre frei
    s.hole_ereignisse()
    s.trenne()
    warte(a, lambda: not s.zustandsbild().verbunden)
    assert a.fabrik.generator_aus() and not s.zustandsbild().probe_aktiv
    phasen = [e.daten["phase"] for e in s.hole_ereignisse() if e.art == "probe"]
    assert phasen == ["beendet"]  # der Stoppweg lief vor dem Trennen und ist im Ereignis belegt
    assert s.gib_sperre_frei() and not a.sperre.haelt

    # Neue Verbindung: Einstellungen und Punkt gelten nicht mehr
    s.verbinde()
    warte(a, lambda: s.zustandsbild().verbunden)
    gruende = s.probe_moeglich().gruende
    assert any("Einstellungen" in g for g in gruende) and any("Messpunkt" in g for g in gruende)
    assert s.zustandsbild().probe.phase == "aus"


def test_set_laden_mit_unlesbarem_stand_laesst_messpunkte_unbekannt(tmp_path: Path) -> None:
    """Fail-closed: Kann der Stand nach dem Laden nicht gelesen werden, ist kein Punkt wählbar."""
    a = baue(tmp_path)
    s = a.sitzung

    def kaputt() -> object:
        raise GeraeteFehler("Stand nicht lesbar", methode="lies_einstellungsstand")

    a.fabrik.sim.lies_einstellungsstand = kaputt  # type: ignore[method-assign,assignment]
    nr = s.lade_set_datei(set_datei(tmp_path))
    warte(a, lambda: (le := s.einstellungs_lesung()) is not None and le.anfrage == nr)
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and stand.messpunkte is None and stand.fehler is not None
    with pytest.raises(ValueError, match="Messpunkte"):
        s.setze_probe_messpunkt(1)
    assert not s.probe_moeglich().moeglich


def test_ladefehler_der_set_liest_den_teilzustand_und_haelt_die_probe_gesperrt(
    tmp_path: Path,
) -> None:
    nach_laden = mit_punkten(BASIS, punkte=4, amplitude_v=0.5)
    a = baue(tmp_path, nach_laden=nach_laden, drehbuch=(LadeFehler(vorgang=0, text="kaputt"),))
    s = a.sitzung
    nr = s.lade_set_datei(set_datei(tmp_path))
    warte(a, lambda: (le := s.einstellungs_lesung()) is not None and le.anfrage == nr)
    lesung = s.einstellungs_lesung()
    assert lesung is not None and not lesung.ok and "fehlgeschlagen" in (lesung.meldung or "")
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and "fehlgeschlagenem Laden" in stand.quelle
    # Die Einstellungen gelten nach einem Ladefehler nicht als gesetzt: Start bleibt gesperrt
    assert any("Einstellungen" in g for g in s.probe_moeglich().gruende)
    assert not s.probe_moeglich().moeglich


# --- Skript -----------------------------------------------------------------------------------


def _skript(tmp_path: Path) -> tuple[SkriptSitzung, Aufbau]:
    a = baue(tmp_path, art=ART_SKRIPT, verbinden=False)
    skript = tmp_path / "mein_skript.py"
    skript.write_text("print('messen')\n", encoding="utf-8")
    huelle = an(a.sitzung, synchron=True, simulator=True, uhr=a.uhr, skript_pfad=skript)
    return huelle, a


def test_skript_ende_zu_ende_probe_messung_protokoll_und_aufraeumen(tmp_path: Path) -> None:
    huelle, a = _skript(tmp_path)
    with huelle as s:
        s.setze_einstellungen(fft__linien=800)
        s.waehle_messpunkt(3)
        assert s.probe_moeglich().moeglich
        with s.probe(1.0, amplitude_max_v=GRENZE_V, offset_v=0.25) as status:
            assert status.phase == "ausgabe"
        assert s.probe_status.phase == "beendet"
        s.messung("M1")
        s.messen()
    assert a.fabrik.generator_aus()
    assert not a.sperre.haelt
    (protokoll,) = _protokolle(a.wurzel)
    assert protokoll["schema_version"] == 4 and protokoll["quelle"] == "skript"
    anregung = protokoll["anregung"]
    assert len(anregung["proben"]) == 1
    probe = anregung["proben"][0]
    assert probe["messpunkt"] == 3 and probe["phase"] == "beendet" and probe["ok"] is True
    assert probe["auftrag"]["amplitude_v"] == 1.0 and probe["auftrag"]["offset_v"] == 0.25
    assert probe["amplitude_max_v"] == GRENZE_V
    assert probe["stopp"]["generator_aus_gelesen"] is True
    felder = {f["schluessel"]: f for f in protokoll["einstellungen"]["angewendet"]["felder"]}
    assert felder["fft.linien"]["soll"] == 800 and felder["fft.linien"]["status"] == "gesetzt"


def test_skript_und_fassade_schreiben_dasselbe_protokoll(tmp_path: Path) -> None:
    """Gleicher Ablauf über Skript und Fassade: ``anregung`` und ``einstellungen`` stimmen."""
    huelle, a_skript = _skript(tmp_path / "skript")
    with huelle as s:
        s.setze_einstellungen(fft__linien=800)
        s.waehle_messpunkt(3)
        with s.probe(1.0, amplitude_max_v=GRENZE_V, offset_v=0.25):
            pass
        s.messung("M1")
        s.messen()
    (aus_skript,) = _protokolle(a_skript.wurzel)

    a = baue(tmp_path / "fassade")
    f = a.sitzung
    setze(a, fft__linien=800)
    f.setze_probe_messpunkt(3)
    nr = f.probe_start(AnregungsAuftrag(amplitude_v=1.0, offset_v=0.25), amplitude_max_v=GRENZE_V)
    warte(a, lambda: f.zustandsbild().probe_befehle_fertig >= nr)
    nr = f.probe_stopp()
    warte(a, lambda: f.zustandsbild().probe_befehle_fertig >= nr)
    f.einfuegen(0, Messung(name="M1", einstellungsdatei=None))
    f.starte("D1")
    warte(a, lambda: f.zustandsbild().durchgang.value == "beendet")
    (aus_fassade,) = _protokolle(a.wurzel)

    assert aus_fassade["schema_version"] == aus_skript["schema_version"] == 4
    assert aus_fassade["quelle"] == "oberflaeche" and aus_skript["quelle"] == "skript"

    def probe(p: dict[str, Any]) -> dict[str, Any]:
        (eins,) = p["anregung"]["proben"]
        for fluechtig in ("zeit_start", "zeit_stopp"):
            eins.pop(fluechtig)
        return eins  # type: ignore[no-any-return]

    assert probe(aus_fassade) == probe(aus_skript)
    assert aus_fassade["anregung"]["hinweise"] == aus_skript["anregung"]["hinweise"]

    def felder(p: dict[str, Any]) -> object:
        e = p["einstellungen"]
        zeilen = [
            (z["schluessel"], z["soll"], z["ist"], z["status"]) for z in e["angewendet"]["felder"]
        ]
        return zeilen, e["hinweis"]

    assert felder(aus_fassade) == felder(aus_skript)
    assert aus_fassade["git_dirty"] is False and aus_skript["git_dirty"] is False


# --- K-A3: Gerätestand nach Laden, Zurücklesen und Setzen -------------------------------------


def _lesung_abwarten(a: Aufbau, nr: int) -> None:
    warte(a, lambda: (le := a.sitzung.einstellungs_lesung()) is not None and le.anfrage == nr)


def _stand_nicht_lesbar(a: Aufbau) -> None:
    """Gesamtlesung scheitert (``lies_geraetestufen`` wirft), das Laden selbst gelingt."""

    def kaputt() -> object:
        raise GeraeteFehler("Stufen nicht lesbar", methode="lies_geraetestufen")

    a.fabrik.sim.lies_geraetestufen = kaputt  # type: ignore[method-assign,assignment]


def test_set_laden_ok_aber_gesamtlesung_scheitert_macht_den_stand_unbekannt(
    tmp_path: Path,
) -> None:
    nach_laden = mit_punkten(BASIS, punkte=4, amplitude_v=0.5)
    a = baue(tmp_path, nach_laden=nach_laden)
    s = a.sitzung
    _stand_nicht_lesbar(a)
    nr = s.lade_set_datei(set_datei(tmp_path))
    _lesung_abwarten(a, nr)
    lesung = s.einstellungs_lesung()
    assert lesung is not None and not lesung.ok  # Laden gelang, Lesung nicht
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and "beim Verbinden" not in stand.quelle
    assert stand.messpunkte is None and stand.fehler is not None
    assert stand.generator.amplitude_v is None
    with pytest.raises(ValueError, match="Messpunkte"):
        s.setze_probe_messpunkt(1)
    assert not s.probe_moeglich().moeglich


def test_spaeteres_setzen_gibt_bei_unbekanntem_stand_die_probe_nicht_frei(
    tmp_path: Path,
) -> None:
    """Setzen nach unlesbarem .set-Stand: Einstellungen gesetzt, Messpunkt bleibt unbekannt.

    Messpunkte und Generator sind über ``setze_geraete_einstellungen`` nicht setzbar (Generator-
    felder werden abgelehnt); ein Setzen kann den Gerätestand daher nicht veralten lassen. Den
    unbekannten Stand heilt nur ein erfolgreiches Laden oder Zurücklesen.
    """
    a = baue(tmp_path, nach_laden=mit_punkten(BASIS, punkte=4, amplitude_v=0.5))
    s = a.sitzung
    _stand_nicht_lesbar(a)
    _lesung_abwarten(a, s.lade_set_datei(set_datei(tmp_path)))
    del a.fabrik.sim.lies_geraetestufen  # Lesen wieder möglich
    setze(a, kanal__2__aktiv=False)
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and stand.messpunkte is None
    assert not s.probe_moeglich().moeglich
    with pytest.raises(ValueError, match="Messpunkte"):
        s.setze_probe_messpunkt(1)
    _lesung_abwarten(a, s.lies_geraete_einstellungen())  # Zurücklesen heilt den Stand
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and stand.messpunkte == 4


def test_zuruecklesen_aktualisiert_den_geraetestand(tmp_path: Path) -> None:
    a = baue(tmp_path)
    s = a.sitzung
    # PSV wird am Gerät verändert (Simulator): Zurücklesen holt den neuen Stand in die Leiste
    neu = mit_punkten(BASIS, punkte=3, amplitude_v=0.4)
    a.fabrik.sim.konfiguration = neu
    a.fabrik.sim._modell.konf = neu
    _lesung_abwarten(a, s.lies_geraete_einstellungen())
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and "Zurücklesen" in stand.quelle
    assert stand.messpunkte == 3


def test_zuruecklesen_mit_lesefehler_macht_den_stand_unbekannt(tmp_path: Path) -> None:
    a = baue(tmp_path)
    s = a.sitzung
    _stand_nicht_lesbar(a)
    nr = s.lies_geraete_einstellungen()
    _lesung_abwarten(a, nr)
    lesung = s.einstellungs_lesung()
    assert lesung is not None and not lesung.ok
    stand = s.zustandsbild().geraete_stand
    assert stand is not None and stand.messpunkte is None and stand.fehler is not None
    assert not s.probe_moeglich().moeglich


@pytest.mark.parametrize("weg", ["set_laden", "zuruecklesen"])
def test_haenger_beim_stand_lesen_wird_nicht_verschluckt_sondern_macht_das_geraet_unklar(
    tmp_path: Path, weg: str
) -> None:
    """``ZeitlimitFehler`` in ``lies_einstellungsstand`` nach .set-Laden bzw. Zurücklesen."""
    a = baue(tmp_path)
    s = a.sitzung

    def haengt() -> object:
        raise ZeitlimitFehler("hängt", methode="lies_einstellungsstand")

    a.fabrik.sim.lies_einstellungsstand = haengt  # type: ignore[method-assign,assignment]
    nr = (
        s.lade_set_datei(set_datei(tmp_path))
        if weg == "set_laden"
        else s.lies_geraete_einstellungen()
    )
    _lesung_abwarten(a, nr)
    lesung = s.einstellungs_lesung()
    assert lesung is not None and not lesung.ok and "hängt" in (lesung.meldung or "")
    bild = s.zustandsbild()
    assert bild.durchgang.value == "geraet_unklar"
    assert not s.probe_moeglich().moeglich
