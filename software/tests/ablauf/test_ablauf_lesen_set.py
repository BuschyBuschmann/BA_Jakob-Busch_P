"""M4b Schritt 3: Steuerung, Befehle Lesen, ``.set`` laden und speichern, Dialogstatus.

Alle Tests laufen gegen den Simulator. "Nichts am Gerät" wird über das Aufrufprotokoll des
Simulators (``sim.aufrufe``) belegt. Verhalten am echten Gerät ist ungeprüft.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import cast

import pytest
from ablauf_hilfen import Aufbau, aufbau, ist_zustand, messung, set_datei

from ldv_automation.ablauf.einstellungen import EinstellungsLesung
from ldv_automation.ablauf.steuerung import HINWEIS_SET_LADEN, DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.parameter import ParameterWert
from ldv_automation.geraet.schnittstelle import GeraeteFehler, GeraeteZustand, Messgeraet
from ldv_automation.geraet.simulator import (
    LadeFehler,
    LangsamerAufruf,
    Simulator,
    SimulatorKonfiguration,
    TeilLaden,
)

SCHREIB = {"lade_einstellungen", "setze_parameter", "speichere_einstellungen"}


def _lesung(a: Aufbau) -> EinstellungsLesung:
    lesung = a.steuerung.momentaufnahme().einstellungen_lesung
    assert lesung is not None
    return lesung


def _lies(a: Aufbau) -> EinstellungsLesung:
    nr = a.steuerung.lies_einstellungen()
    a.steuerung.schritt()
    lesung = _lesung(a)
    assert lesung.anfrage == nr
    return lesung


def _lade(a: Aufbau, pfad: str) -> EinstellungsLesung:
    nr = a.steuerung.lade_set(pfad)
    a.steuerung.schritt()
    lesung = _lesung(a)
    assert lesung.anfrage == nr
    return lesung


def _speichere(a: Aufbau, pfad: Path) -> BaseException | None:
    zukunft = a.steuerung.speichere_set(str(pfad))
    a.steuerung.schritt()
    assert zukunft.done()
    return zukunft.exception()


def _namen(a: Aufbau) -> list[str]:
    return [n for n, _ in a.sim.aufrufe]


# --- Lesen ----------------------------------------------------------------------------------


def test_lesen_normalfall_ereignis_und_ablage(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    lesung = _lies(a)
    assert lesung.ok and lesung.werte and lesung.stufen is not None
    assert lesung.geraetezustand == "gestoppt"
    ereignis = [e for e in a.ereignisse if e.art == "einstellungslesung"]
    assert len(ereignis) == 1 and ereignis[0].daten["anfrage"] == lesung.anfrage
    json.dumps(ereignis[0].daten, allow_nan=False)
    assert not SCHREIB & set(_namen(a))


def test_anfragenummern_sind_monoton_und_teilen_die_zaehlung(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    n1 = a.steuerung.lies_einstellungen()
    n2 = a.steuerung.setze_einstellungen({"fft.linien": 800})
    n3 = a.steuerung.lade_set(set_datei(tmp_path))
    n4 = a.steuerung.lies_einstellungen()
    assert n1 < n2 < n3 < n4
    a.steuerung.schritt()
    assert _lesung(a).anfrage == n4  # zuletzt abgearbeitet


def test_lesen_ohne_verbindung_abgelehnt_ohne_geraetezugriff(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], verbinden=False)
    lesung = _lies(a)
    assert not lesung.ok and "nicht mit dem Gerät verbunden" in (lesung.meldung or "")
    assert _namen(a) == []


def test_lesen_waehrend_eigener_messung_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte()
    a.steuerung.schritt()
    assert a.steuerung.zustand is DurchgangZustand.LAEUFT
    vorher = len(a.sim.aufrufe)
    lesung = _lies(a)
    assert not lesung.ok and "Durchgang" in (lesung.meldung or "")
    assert len(a.sim.aufrufe) == vorher


def test_lesen_im_pausierten_durchgang_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1"), messung(tmp_path, "M2")])
    a.starte()
    a.steuerung.schritt()
    a.steuerung.pausiere()
    a.laufe_bis(ist_zustand(a, DurchgangZustand.PAUSIERT))
    vorher = len(a.sim.aufrufe)
    lesung = _lies(a)
    assert not lesung.ok and "pausiert" in (lesung.meldung or "")
    assert len(a.sim.aufrufe) == vorher


def test_lesen_nach_geraet_unklar_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [],
        drehbuch=[LangsamerAufruf(vorgang=-1, methode="setze_parameter", dauer_s=61.0)],
    )
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    vorher = len(a.sim.aufrufe)
    lesung = _lies(a)
    assert not lesung.ok and lesung.werte == {}
    assert len(a.sim.aufrufe) == vorher


def test_lesen_nach_beendetem_durchgang_erlaubt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [messung(tmp_path, "M1")])
    a.starte(trockenlauf=True)
    a.steuerung.bis_ruhe()
    assert a.steuerung.zustand is DurchgangZustand.BEENDET
    assert _lies(a).ok


def test_lesen_bei_fremder_messung_erlaubt_zustand_vermerkt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    lesung = _lies(a)
    assert lesung.ok and lesung.geraetezustand == "beschaeftigt"
    assert not SCHREIB & set(_namen(a))


def test_lesen_haenger_macht_geraet_unklar(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path, [], drehbuch=[LangsamerAufruf(vorgang=-1, methode="lies_parameter", dauer_s=61.0)]
    )
    lesung = _lies(a)
    assert not lesung.ok and "hängt" in (lesung.meldung or "")
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert a.steuerung.momentaufnahme().geraet_verloren


# --- .set laden -----------------------------------------------------------------------------


def test_lade_set_normalfall_liest_zurueck_und_warnt_vor_ersatz(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    a.steuerung.setze_einstellungen({"mittelung.anzahl": 5})
    a.steuerung.schritt()
    assert _lies(a).werte["mittelung.anzahl"] == 5
    lesung = _lade(a, set_datei(tmp_path))
    assert lesung.ok and HINWEIS_SET_LADEN in (lesung.meldung or "")
    assert "Modus nach dem Laden" not in (lesung.meldung or "")
    assert lesung.werte["mittelung.anzahl"] == 3  # Simulator: Laden setzt den Grundzustand
    namen = _namen(a)
    i = namen.index("lade_einstellungen")
    assert "zustand" in namen[:i]  # GESTOPPT-Prüfung vor dem Laden
    assert "lies_parameter" in namen[i:]  # danach gelesen


def test_lade_set_bei_fremder_messung_nichts_geladen(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok and "nicht gestoppt" in (lesung.meldung or "")
    assert lesung.geraetezustand == "beschaeftigt"
    assert "lade_einstellungen" not in _namen(a)
    assert lesung.werte == {}


@pytest.mark.parametrize("zustand", ["verbindung", "durchgang"])
def test_lade_set_vorbedingungen_nichts_geladen(tmp_path: Path, zustand: str) -> None:
    if zustand == "verbindung":
        a = aufbau(tmp_path, [], verbinden=False)
    else:
        a = aufbau(tmp_path, [messung(tmp_path, "M1")])
        a.starte()
        a.steuerung.schritt()
    vorher = len(a.sim.aufrufe)
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok and "nichts geladen" in (lesung.meldung or "")
    assert len(a.sim.aufrufe) == vorher


def test_lade_set_in_betriebsart_nur_lesen_verweigert(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], betriebsart="nur_lesen")
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok and "verweigert" in (lesung.meldung or "")
    assert lesung.werte == {}


def test_lade_set_fehler_liest_trotzdem_und_nennt_teilzustand(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], drehbuch=[LadeFehler(vorgang=0, text="Datei defekt (Test)")])
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok
    assert "Datei defekt (Test)" in (lesung.meldung or "")
    assert "Teilzustand möglich" in (lesung.meldung or "")
    assert lesung.werte  # Stand nach dem Fehlschlag gelesen


def test_lade_set_modus_nicht_fft_ist_erfolg_mit_hinweis(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], drehbuch=[TeilLaden(vorgang=0, modus="Time")])
    lesung = _lade(a, set_datei(tmp_path))
    assert lesung.ok
    assert "Modus nach dem Laden 'Time'" in (lesung.meldung or "")
    assert HINWEIS_SET_LADEN in (lesung.meldung or "")
    assert lesung.werte["allgemein.modus"] == "Time"


def test_lade_set_haenger_macht_geraet_unklar(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [],
        drehbuch=[LangsamerAufruf(vorgang=0, methode="lade_einstellungen", dauer_s=61.0)],
    )
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok and "hängt" in (lesung.meldung or "")
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR


def test_lade_set_nichts_unbekannte_datei_ist_fehler_mit_teilzustandshinweis(
    tmp_path: Path,
) -> None:
    a = aufbau(tmp_path, [])
    lesung = _lade(a, str(tmp_path / "gibt_es_nicht.set"))
    assert not lesung.ok and "Laden fehlgeschlagen" in (lesung.meldung or "")


# --- .set speichern -------------------------------------------------------------------------


def test_speichern_normalfall(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    ziel = a.wurzel / "stand.set"
    assert _speichere(a, ziel) is None
    assert ziel.is_file()
    ereignis = [e for e in a.ereignisse if e.art == "set_speichern"]
    assert ereignis and ereignis[-1].daten["ok"] is True
    namen = _namen(a)
    i = namen.index("speichere_einstellungen")
    assert namen[i - 1] == "zustand"


def test_speichern_existierende_datei_wird_abgelehnt(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    ziel = a.wurzel / "stand.set"
    ziel.write_bytes(b"alt")
    fehler = _speichere(a, ziel)
    assert isinstance(fehler, ValueError) and "Speichern fehlgeschlagen" in str(fehler)
    assert ziel.read_bytes() == b"alt"  # nie überschrieben


@pytest.mark.parametrize("fall", ["verbindung", "durchgang", "fremd", "nur_lesen"])
def test_speichern_vorbedingungen_nichts_gespeichert(tmp_path: Path, fall: str) -> None:
    if fall == "verbindung":
        a = aufbau(tmp_path, [], verbinden=False)
    elif fall == "durchgang":
        a = aufbau(tmp_path, [messung(tmp_path, "M1")])
        a.starte()
        a.steuerung.schritt()
    elif fall == "fremd":
        a = aufbau(tmp_path, [], sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    else:
        a = aufbau(tmp_path, [], betriebsart="nur_lesen")
    ziel = a.wurzel / "stand.set"
    fehler = _speichere(a, ziel)
    assert isinstance(fehler, ValueError)
    assert not ziel.exists()
    erreicht_geraet = "speichere_einstellungen" in _namen(a)
    # nur_lesen: erst das Gerät (Betriebsart) verweigert; alle anderen Fälle schon die Steuerung
    assert erreicht_geraet == (fall == "nur_lesen")


def test_speichern_abgebrochenes_future_speichert_nichts(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    zukunft = a.steuerung.speichere_set(str(a.wurzel / "x.set"))
    assert zukunft.cancel()
    a.steuerung.schritt()
    assert "speichere_einstellungen" not in _namen(a)


def test_speichern_haenger_macht_geraet_unklar(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [],
        drehbuch=[LangsamerAufruf(vorgang=-1, methode="speichere_einstellungen", dauer_s=61.0)],
    )
    fehler = _speichere(a, a.wurzel / "x.set")
    assert isinstance(fehler, ValueError) and "hängt" in str(fehler)
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR


# --- Dialogstatus ---------------------------------------------------------------------------


def test_dialogstatus_folgt_dem_letzten_zugriff(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None  # nach Verbinden unbekannt
    a.sim.dialog_offen = True
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    ergebnis = a.steuerung.momentaufnahme().einstellungen_ergebnis
    assert ergebnis is not None and ergebnis.status == "abgelehnt" and ergebnis.gesperrt
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True
    a.sim.dialog_offen = False
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is False


def test_fremdmessung_ist_nicht_dialog(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [], sim_konfiguration=SimulatorKonfiguration(fremde_messung=True))
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    ergebnis = a.steuerung.momentaufnahme().einstellungen_ergebnis
    assert ergebnis is not None and not ergebnis.gesperrt
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None


def test_lesen_und_laden_aktualisieren_den_dialogstatus(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    _lies(a)
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None  # Lesen setzt nicht auf False
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None
    a.steuerung.verbinde()
    a.steuerung.schritt()
    _lade(a, set_datei(tmp_path))
    assert a.steuerung.momentaufnahme().psv_dialog_offen is False


def test_gesperrter_text_beim_laden_setzt_dialogstatus(tmp_path: Path) -> None:
    from ldv_automation.geraet.schnittstelle import TEXT_EINSTELLUNGEN_GESPERRT

    a = aufbau(
        tmp_path,
        [],
        drehbuch=[LadeFehler(vorgang=0, text=f"Die {TEXT_EINSTELLUNGEN_GESPERRT} und ...")],
    )
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True


def test_erfolgreiches_lesen_laesst_dialogstatus_unveraendert(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    _lies(a)
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None
    a.sim.dialog_offen = True
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True
    assert _lies(a).ok
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True
    a.sim.dialog_offen = False
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is False
    assert _lies(a).ok
    assert a.steuerung.momentaufnahme().psv_dialog_offen is False


def test_geraet_verloren_setzt_dialogstatus_zurueck(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    _lies(a)
    a.sim.dialog_offen = True
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True
    a.steuerung.trenne()
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is None


# --- Keine Erweiterung von Richtlinie und Skriptumfang ---------------------------------------


def test_lesen_und_laden_beruehren_keinen_scan_und_keinen_generator(tmp_path: Path) -> None:
    a = aufbau(tmp_path, [])
    _lies(a)
    _lade(a, set_datei(tmp_path))
    verboten = {"starte_scan", "stoppe", "setze_messfreigabe"}
    assert not verboten & set(_namen(a))


# --- K-M4b-2: Einzelbedingungen von _ruhe_grund, Zustandshänger, Dialogstatus, Future ------------


@pytest.mark.parametrize("bedingung", ["aktiv", "verloren"])
@pytest.mark.parametrize("befehl", ["lesen", "laden", "speichern"])
def test_ruhe_grund_einzelbedingungen_je_fuer_sich(
    tmp_path: Path, bedingung: str, befehl: str
) -> None:
    """Nur ``_aktiv`` bzw. nur ``_geraet_verloren`` verhindert Lesen, Laden und Speichern."""
    a = aufbau(tmp_path, [])
    assert a.steuerung.zustand is DurchgangZustand.BEREIT
    if bedingung == "aktiv":
        a.steuerung._aktiv = object()  # type: ignore[assignment]  # nur der Test von _ruhe_grund
    else:
        a.steuerung._geraet_verloren = True
    vorher = len(a.sim.aufrufe)
    if befehl == "lesen":
        lesung = _lies(a)
        assert not lesung.ok and "nichts gelesen" in (lesung.meldung or "")
    elif befehl == "laden":
        lesung = _lade(a, set_datei(tmp_path))
        assert not lesung.ok and "nichts geladen" in (lesung.meldung or "")
    else:
        fehler = _speichere(a, a.wurzel / "x.set")
        assert isinstance(fehler, ValueError) and "nichts gespeichert" in str(fehler)
    texte = {"aktiv": "Durchgang", "verloren": "kein verwendbares Gerät"}
    ereignisse = [e for e in a.ereignisse if e.art in ("einstellungslesung", "set_speichern")]
    assert texte[bedingung] in ereignisse[-1].text
    assert len(a.sim.aufrufe) == vorher  # nichts am Gerät


class _LangsamerZustand:
    """Hülle: ``zustand`` dauert nach dem Verbinden 61 s (Testuhr) und löst die Aufrufgrenze aus."""

    def __init__(self, sim: Simulator) -> None:
        self.sim = sim
        self.uhr: Testuhr | None = None

    def __getattr__(self, name: str) -> object:
        return getattr(self.sim, name)

    def zustand(self) -> GeraeteZustand:
        if self.uhr is not None:
            self.uhr.sleep(61.0)
        return self.sim.zustand()


@pytest.mark.parametrize("befehl", ["laden", "speichern"])
def test_zustandshaenger_vor_laden_und_speichern_ist_geraet_unklar(
    tmp_path: Path, befehl: str
) -> None:
    huellen: list[_LangsamerZustand] = []

    def huelle(sim: Simulator) -> Messgeraet:
        huellen.append(_LangsamerZustand(sim))
        return cast("Messgeraet", huellen[0])

    a = aufbau(tmp_path, [], huelle=huelle)
    huellen[0].uhr = a.uhr
    if befehl == "laden":
        lesung = _lade(a, set_datei(tmp_path))
        assert not lesung.ok and "hängt" in (lesung.meldung or "")
    else:
        fehler = _speichere(a, a.wurzel / "x.set")
        assert isinstance(fehler, ValueError) and "hängt" in str(fehler)
    assert a.steuerung.zustand is DurchgangZustand.GERAET_UNKLAR
    assert a.steuerung.momentaufnahme().geraet_verloren
    assert not SCHREIB & set(_namen(a))


class _LesenNachLadenKaputt(_LangsamerZustand):
    """Hülle: nach ``lade_einstellungen`` ist der Stand nicht mehr lesbar."""

    geladen = False

    def lade_einstellungen(self, pfad: str) -> None:
        self.sim.lade_einstellungen(pfad)
        self.geladen = True

    def lies_parameter(self, schluessel: Collection[str]) -> Mapping[str, ParameterWert]:
        if self.geladen:
            raise GeraeteFehler("Lesen kaputt (Test)", methode="lies_parameter")
        return self.sim.lies_parameter(schluessel)


def test_laden_gelungen_stand_nicht_lesbar_setzt_dialogstatus_false(tmp_path: Path) -> None:
    huellen: list[_LesenNachLadenKaputt] = []

    def huelle(sim: Simulator) -> Messgeraet:
        huellen.append(_LesenNachLadenKaputt(sim))
        return cast("Messgeraet", huellen[0])

    a = aufbau(tmp_path, [], huelle=huelle)
    a.sim.dialog_offen = True
    a.steuerung.setze_einstellungen({"fft.linien": 800})
    a.steuerung.schritt()
    assert a.steuerung.momentaufnahme().psv_dialog_offen is True
    a.sim.dialog_offen = False
    lesung = _lade(a, set_datei(tmp_path))
    assert not lesung.ok and ".set geladen, aber Stand nicht lesbar" in (lesung.meldung or "")
    assert a.steuerung.momentaufnahme().psv_dialog_offen is False  # Laden gelang


def test_interner_fehler_beim_speichern_schliesst_das_future_ab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = aufbau(tmp_path, [])

    def kaputt(pfad: str) -> str | None:
        raise RuntimeError("Test: interner Fehler")

    monkeypatch.setattr(a.steuerung, "_speichere_set_fehler", kaputt)
    zukunft = a.steuerung.speichere_set(str(a.wurzel / "x.set"))
    a.steuerung.schritt()  # schritt() fängt den Fehler (interner Fehler -> GERAET_UNKLAR)
    assert zukunft.done() and not zukunft.cancelled()
    fehler = zukunft.exception()
    assert isinstance(fehler, ValueError) and "interner Fehler" in str(fehler)
    assert a.steuerung.momentaufnahme().interner_fehler is not None
