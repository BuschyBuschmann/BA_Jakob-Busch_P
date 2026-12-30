"""Simulator der Geräteschnittstelle :class:`~ldv_automation.geraet.schnittstelle.Messgeraet`.

Der Simulator bildet das *Verhalten* der Messsoftware auf Ebene des Protocols nach
(ADR-009), nicht das COM-Objektmodell. Er ist deterministisch: Zeit kommt aus einer
übergebenen Funktion (in Tests die Testuhr), Fehler kommen aus einem **Drehbuch**
(Liste von Ereignissen je Messvorgang). Zufall gibt es nicht.

Ein *Messvorgang* ist hier jeder Aufruf von :meth:`Simulator.lade_einstellungen`
(0-basiert gezählt). Jede Messung und jede Wiederholung lädt genau einmal; ein
Drehbuch-Ereignis mit ``vorgang=1`` betrifft also den zweiten Messvorgang des Simulators.

Nachgebildet (Plan P2, Abschnitt 5):

1. Verbindung: PSV läuft oder nicht, Version ``"10.x-SIM"``, ``Suppress`` wahr oder
   falsch, Erfassungsmodus ja oder nein.
2. Zustände ``GESTOPPT -> SCANNT -> GESTOPPT``; fremde Messung beim Start.
3. Dauer = Punkteanzahl mal Punktdauer über die übergebene Zeitfunktion. Einen eigenen
   Schrittmodus (Halt an Punkt k) hat der Simulator nicht; deterministisches Anhalten
   mitten im Scan geschieht über das taktweise ``Steuerung.schritt()`` mit Testuhr.
5. Einrasten von Bandbreite und Linien auf die nächste verfügbare Stufe.
6. Ungültige Mittelungsanzahl (< 3) löst einen Gerätefehler aus.
7. Fehlender Validator (ohne Rückfallschalter: Gerätefehler).
8. Unbekannte Einstellungsdatei; Teil-Laden (Modus bleibt falsch).
9. Platzhalter-Scandatei mit Kennung ``SIMULATOR``; vorhandene Datei wird verweigert.
10. Drehbuch-Fehler: Ausnahme bei Start, Ausnahme während des Scans, vorzeitiges Ende,
    Hänger, wirkungsloses ``Stop``, hängender Aufruf, langsamer (normal zurückkehrender)
    Aufruf, keine Datei.
11. Meldungen an Punkt k.
12. Aufrufprotokoll.
13. Abgleichstatus (R-003a): :meth:`Simulator.lies_abgleich` liefert den Stand der
    Konfiguration (Platzhalter-Testdaten, **keine** Gerätewerte); das Drehbuch kann ihn mit
    ``lade_einstellungen`` wechseln (:class:`AbgleichBeiLaden`, bildet einen veralteten
    Abgleich in der ``.set`` nach) oder das Lesen scheitern lassen
    (:class:`AbgleichNichtLesbar`).

Nicht nachgebildet: nicht fortlaufende Punktreihenfolge (Plan 5, Punkt 4). Der
Fortschritt zählt nur erledigte Punkte; die Reihenfolge spielt dafür keine Rolle.

Betriebsart
-----------
Das Gerät erhält die Betriebsart bei der Konstruktion und setzt sie selbst durch
(Vertrag in ``schnittstelle.py``). Bis die Schnittstelle einen gemeinsamen Aufzählungstyp
anbietet, wird sie als Text übergeben (``"simulator"``, ``"nur_lesen"``,
``"trockenlauf"``, ``"messen"``; entspricht ``Betriebsart.value`` der Sitzung).
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal, TypeAlias, cast

from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    EinstellungsSpec,
    GeraeteStufen,
)
from ldv_automation.domaene.einstellungen import EinstellungsWert as KatalogWert
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    ParameterWert,
    ist_endliche_zahl,
    ist_stufe,
    wert_text,
)
from ldv_automation.geraet.schnittstelle import (
    Abgleich2D,
    Abgleich3D,
    AbgleichStand,
    AbweichungFehler,
    AussteuerungsLesung,
    EinstellungenGesperrtFehler,
    EinstellungsFehler,
    EinstellungsStand,
    Fortschritt,
    GeneratorLesung,
    GeneratorSoll,
    GeraeteFehler,
    GeraeteInfo,
    GeraeteZustand,
    GeraetNichtBereitFehler,
    Meldung,
    VerweigertFehler,
    ZeitlimitFehler,
)

SIMULATOR_KENNUNG = b"SIMULATOR"
"""Erste Bytes jeder Platzhalter-Scandatei."""

BETRIEBSARTEN = ("simulator", "nur_lesen", "trockenlauf", "messen")
"""Zulässige Werte für ``betriebsart`` (Text, siehe Modul-Docstring)."""

_SCHREIBEN_ERLAUBT = frozenset({"simulator", "trockenlauf", "messen"})
_SCAN_ERLAUBT = frozenset({"simulator", "messen"})


# --- Drehbuch ----------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class LadeFehler:
    """``lade_einstellungen`` im Vorgang ``vorgang`` scheitert mit ``text``."""

    vorgang: int
    text: str = "Simulator: Einstellungsdatei konnte nicht geladen werden"


@dataclass(frozen=True, kw_only=True)
class TeilLaden:
    """Teil-Laden: Der Modus bleibt nach dem Laden auf ``modus`` statt ``"Fft"``."""

    vorgang: int
    modus: str = "Time"


@dataclass(frozen=True, kw_only=True)
class StartFehler:
    """``starte_scan`` scheitert mit Gerätefehler; es entsteht keine Datei.

    ``vor_start=True`` (Standard): Der Fehler tritt vor ``ScanEx`` auf, es kann kein Scan laufen.
    ``False``: ``ScanEx`` selbst meldet den Fehler; ob der Scan noch anläuft, bestimmt ein
    :class:`VerzoegerterStart` für denselben Vorgang (ohne ihn: nie).
    """

    vorgang: int
    text: str = "Simulator: ScanEx fehlgeschlagen"
    hresult: int | None = None
    vor_start: bool = True


@dataclass(frozen=True, kw_only=True)
class ScanFehler:
    """``zustand()`` wirft einmal einen Gerätefehler, sobald der Scan ``nach_s`` läuft.

    Der Scan läuft danach weiter, bis er endet oder gestoppt wird.
    """

    vorgang: int
    nach_s: float
    text: str = "Simulator: Fehler während des Scans"


@dataclass(frozen=True, kw_only=True)
class VorzeitigesEnde:
    """Der Scan endet nach ``nach_punkten`` Punkten (wie nach drei Fehlversuchen)."""

    vorgang: int
    nach_punkten: int


@dataclass(frozen=True, kw_only=True)
class Haenger:
    """Der Scan endet nie von selbst; mit ``stop_wirkt=False`` greift auch ``Stop`` nicht."""

    vorgang: int
    stop_wirkt: bool = True


@dataclass(frozen=True, kw_only=True)
class KeineDatei:
    """Der Scan läuft normal, legt aber keine Datei an."""

    vorgang: int


@dataclass(frozen=True, kw_only=True)
class HaengenderAufruf:
    """Der Aufruf ``methode`` blockiert im Vorgang ``vorgang`` bis :meth:`Simulator.haenger_loesen`.

    Für den Wächter (Plan P2, 2.5). Wird er nicht innerhalb von ``max_echtzeit_s``
    (Echtzeit) gelöst, wirft der Aufruf :class:`ZeitlimitFehler`. ``vorgang=-1`` meint
    Aufrufe vor dem ersten Laden (z. B. ``verbinde``, ``setze_messfreigabe(True)``).
    """

    vorgang: int
    methode: str
    max_echtzeit_s: float = 30.0


@dataclass(frozen=True, kw_only=True)
class LangsamerAufruf:
    """Der Aufruf ``methode`` dauert ``dauer_s`` und kehrt dann **normal** zurück.

    Die Dauer vergeht über die beim Simulator übergebene Funktion ``schlafen`` (in Tests
    ``Testuhr.sleep``, also ohne echtes Warten). Für die Aufrufgrenze der Steuerung
    (Nutzerentscheidung K-U2b). ``vorgang=-1`` wie bei :class:`HaengenderAufruf`.
    """

    vorgang: int
    methode: str
    dauer_s: float


@dataclass(frozen=True, kw_only=True)
class MeldungBeiPunkt:
    """Die Software meldet nach ``nach_punkten`` Punkten eine Meldung."""

    vorgang: int
    nach_punkten: int
    stil: int
    text: str


@dataclass(frozen=True, kw_only=True)
class AbgleichBeiLaden:
    """Mit ``lade_einstellungen`` im Vorgang ``vorgang`` wechselt der Abgleich auf ``stand``.

    Bildet den Fall nach, dass die geladene ``.set`` einen anderen (z. B. veralteten oder
    ungültigen) Abgleich mitbringt. Der Stand gilt bis zum nächsten Laden.
    """

    vorgang: int
    stand: AbgleichStand


@dataclass(frozen=True, kw_only=True)
class AbgleichNichtLesbar:
    """``lies_abgleich`` scheitert im Vorgang ``vorgang`` mit Gerätefehler ``text``."""

    vorgang: int
    text: str = "Simulator: Abgleich nicht lesbar"


@dataclass(frozen=True, kw_only=True)
class GeneratorFehler:
    """Der Anregungsaufruf ``methode`` scheitert im Vorgang ``vorgang`` mit ``text``.

    ``methode`` ist ein Name der Anregungsschnittstelle (z. B. ``"schalte_signalausgabe"``,
    ``"starte_dauermessung"``, ``"stoppe_anregung"``, ``"lies_generator"``). ``haeufigkeit``:
    wie oft der Fehler auftritt (``None`` = bei jedem Aufruf). ``vorgang=-1``: vor dem ersten
    Laden.
    """

    vorgang: int
    methode: str
    text: str = "Simulator: Generatorfehler"
    haeufigkeit: int | None = None


@dataclass(frozen=True, kw_only=True)
class GeneratorBleibtAn:
    """``GeneratorsOn = False`` wirkt nicht: Der Generator gibt weiter aus (Rücklesen: ``True``)."""

    vorgang: int


@dataclass(frozen=True, kw_only=True)
class DauerStopWirkungslos:
    """``Stop`` an die Dauermessung wird angenommen, die Messung läuft aber weiter."""

    vorgang: int


@dataclass(frozen=True, kw_only=True)
class StartOhneWirkung:
    """``Start(Continuous)`` kehrt zurück, der Zustand bleibt aber ``GESTOPPT``."""

    vorgang: int


@dataclass(frozen=True, kw_only=True)
class VerzoegerterStart:
    """``starte_scan`` kehrt sofort zurück, der Scan läuft erst später an (oder nie).

    Bis zum Anlaufen meldet der Simulator ``GESTOPPT``, es gibt keine Datei und der aktive
    Generator läuft nicht. Modell eines asynchronen ``ScanEx``; ob sich die PSV so verhält, ist
    **unbekannt**.

    Parameters
    ----------
    vorgang : int
        Messvorgang.
    nach_s : float or None
        Verzögerung des Anlaufens in s; ``None``: Der Scan läuft nie an.
    stop_verhindert_start : bool
        ``True``: Ein ``Stop`` vor dem Anlaufen verhindert es. ``False`` (Standard, ungünstigster
        Fall): Der Scan läuft trotzdem an und braucht einen weiteren ``Stop``.
    datei_erst_am_ende : bool
        ``True``: Die Messdatei entsteht erst mit dem natürlichen Scanende.
    """

    vorgang: int
    nach_s: float | None = 1.0
    stop_verhindert_start: bool = False
    datei_erst_am_ende: bool = False


DrehbuchEreignis: TypeAlias = (
    LadeFehler
    | TeilLaden
    | StartFehler
    | ScanFehler
    | VorzeitigesEnde
    | Haenger
    | KeineDatei
    | HaengenderAufruf
    | LangsamerAufruf
    | MeldungBeiPunkt
    | AbgleichBeiLaden
    | AbgleichNichtLesbar
    | GeneratorFehler
    | GeneratorBleibtAn
    | DauerStopWirkungslos
    | StartOhneWirkung
    | VerzoegerterStart
)


# --- Konfiguration -----------------------------------------------------------------------

SIMULATOR_ABGLEICH = AbgleichStand(
    abgleich_3d=(
        Abgleich3D(
            index=0,
            gueltig=True,
            qualitaet_ist_m=0.001,
            qualitaet_soll_m=0.002,
            positionsunsicherheit_m=0.0005,
            winkelunsicherheit_rad=0.01,
        ),
    ),
    abgleich_2d=(Abgleich2D(index=0, gueltig=True, scankopfabstand_m=1.0),),
    anzahl_3d=1,
    anzahl_2d=1,
    hinweis="Simulator: Platzhalter-Testdaten, keine Gerätewerte",
)
"""Standard-Abgleich des Simulators: ein gültiger 3D- und ein gültiger 2D-Abgleich.

Die Zahlen sind **erfundene Testdaten** (kein Gerätewert, keine Grenze, keine Empfehlung);
Tests, die Grenzen prüfen, bilden ihre Werte selbst."""


@dataclass(frozen=True, kw_only=True)
class SimulatorKonfiguration:
    """Feste Eigenschaften des simulierten Geräts.

    Parameters
    ----------
    psv_laeuft : bool
        ``False``: :meth:`Simulator.verbinde` scheitert (PSV wird nie gestartet).
    version : str
        Gemeldete Version.
    meldungen_unterdrueckt : bool
        ``SuppressMessagesForAutomation``.
    erfassungsmodus : bool
        PSV im Erfassungsmodus.
    fremde_messung : bool
        Beim Verbinden läuft eine fremde Aktivität (Zustand ``BESCHAEFTIGT``), bis
        :meth:`Simulator.fremde_messung_beenden` aufgerufen wird.
    punkte_anzahl : int
        Messpunkte der geladenen Einstellung (> 0).
    punktdauer_s : float
        Dauer je Punkt in s (> 0).
    bandbreiten_hz : tuple of float
        Verfügbare Bandbreiten; gesetzte Werte rasten auf die nächste Stufe ein.
    bandbreite_ausserhalb : {"einrasten", "ignorieren", "fehler"}
        Verhalten bei einer Bandbreite, die keine Stufe ist: ``"einrasten"`` (Standard)
        rastet auf die nächste Stufe, ``"ignorieren"`` behält den alten Wert still (wie
        5600 Hz am Messrechner, 2026-11-23), ``"fehler"`` wirft ``GeraeteFehler`` „Ungültiger
        Wert“ (wie 4000 Hz).
    von_bis_folgt : bool
        ``True`` (Standard): Von = 0 und Bis = Bandbreite werden mit der Bandbreite gesetzt;
        ``False`` lässt Von/Bis unverändert (Verhalten vor der Änderung am Messrechner).
    linien : tuple of int
        Verfügbare Linienzahlen; Einrasten wie bei der Bandbreite.
    validator_vorhanden : bool
        ``False`` bildet ein PSV ohne ``FftAcqPropertiesValidator`` nach.
    rueckfall_direkt : bool
        Mit ``validator_vorhanden=False``: ``True`` setzt direkt (Rückfall S4), sonst
        Gerätefehler "Validator fehlt".
    fortschritt_ereignisse : bool
        ``True``: :meth:`Simulator.fortschritt` liefert erledigte Punkte (wie mit
        ``--ereignisse``); sonst ``None``.
    hardware : mapping
        Gemeldete Hardware-Kennungen.
    generator_aktiv : bool or None
        Gelesenes ``Generator.Active`` (``None``: nicht lesbar).
    generator_amplitude_v : float or None
        Gelesene Generatoramplitude in V (``None``: nicht lesbar).
    generatoren_an : bool or None
        Gelesenes ``GeneratorsOn``; ``None`` (Standard): wird nicht gemeldet.
    abgleich : AbgleichStand
        Von :meth:`Simulator.lies_abgleich` gemeldeter Abgleich (Standard:
        :data:`SIMULATOR_ABGLEICH`, Platzhalter-Testdaten).
    linien_ausserhalb : {"einrasten", "ignorieren", "fehler"}
        Wie ``bandbreite_ausserhalb`` für eine Linienzahl, die keine Stufe ist.
    kanal_anzahl : int
        Erfassungskanäle (``ChannelsProperties.Count``, **Platzhalter**, kein Gerätewert).
    vibrometerkanaele : tuple of int
        Kanäle (1-basiert), die Vibrometerkanäle sind (**Platzhalter**).
    kanalfehler : bool
        ``True`` (Standard): Fehler je Feld am Vibrometerkanal, nämlich "Der Kanal
        unterstützt keinen Eingangsbereich." (O15 2.2, am Gerät beobachtet) beim Lesen und
        Schreiben von ``eingangsbereich_v`` sowie Speckle Tracking ohne SE am Vibrometerkanal.
    stille_aenderungen : bool
        ``True`` (Standard): PSV ändert Werte ohne Fehlermeldung (Trigger aus, IEPE schaltet
        auf AC, Generator-Offset). ``False`` schaltet alle diese Eingriffe ab.
    trigger_still_aus_quellen : tuple of str
        Triggerquellen, die bei "unzulässiger Kombination" still auf ``Off`` fallen
        (O15 2.6; welche Kombination unzulässig ist, ist unbelegt: **Simulatormodell**).
    offset_summe_max_v : float or None
        Simulatormodell zu [HB] 7-32 (Gleichung 7.8 ist unbekannt): ist
        Amplitude + |Offset| größer, verkleinert PSV den Offset still. ``None``: aus.
        Der Wert ist ein **Platzhalter**.
    einstellungen_sperre : bool
        ``True`` (Standard): Schreiben ist gesperrt, solange der PSV-Einstellungsdialog offen
        ist (:attr:`Simulator.dialog_offen`) oder eine Messung läuft.
    dialog_offen : bool
        Startzustand von :attr:`Simulator.dialog_offen`.
    messbereiche, trackingfilter : tuple of str
        Vom Gerät gemeldete Bereichsnamen des Vibrometers (**Platzhalter**).
    abtast_faktor : float
        Abtastfrequenz = Faktor mal Bandbreite (**Platzhalter**-Annahme, am Gerät unbestätigt).
    ueberlappung_bereich_prozent : tuple of float
        ``GetMinMaxOverlap``; ``(0, 0)`` heißt "nicht unterstützt" (O15 2.4). Platzhalter.
    vortrigger_bereich_prozent : tuple of float
        ``PreTriggerMin/Max`` (Platzhalter).
    vortrigger_moeglich : bool
        ``PreTriggerPossible``.
    auto_nachmessen_moeglich : bool
        ``IsAutoRemeasurePossible``.
    stop_schaltet_generator_ab : bool
        Schaltet ``Stop`` der Dauermessung den Generator ab? Am Gerät unbekannt (O15 5.2,
        Frage 1); Standard ``False`` (vorsichtig: Die Ausgabe bleibt an, bis ``GeneratorsOn =
        False`` geschrieben ist).
    aussteuerung_prozent : tuple of float
        Pegel je Kanal in Prozent, den :meth:`Simulator.lies_aussteuerung` während der Ausgabe
        meldet (**Platzhalter**; ohne laufende Ausgabe 0). Negative oder nicht endliche Werte sind
        ungültig.
    """

    psv_laeuft: bool = True
    version: str = "10.x-SIM"
    meldungen_unterdrueckt: bool = True
    erfassungsmodus: bool = True
    fremde_messung: bool = False
    punkte_anzahl: int = 9
    punktdauer_s: float = 1.0
    bandbreiten_hz: tuple[float, ...] = (
        781.25,
        1562.5,
        3125.0,
        5000.0,
        6250.0,
        12500.0,
        25000.0,
    )
    bandbreite_ausserhalb: Literal["einrasten", "ignorieren", "fehler"] = "einrasten"
    von_bis_folgt: bool = True
    linien: tuple[int, ...] = (100, 200, 400, 800, 1600, 3200, 6400, 12800)
    validator_vorhanden: bool = True
    rueckfall_direkt: bool = False
    fortschritt_ereignisse: bool = False
    hardware: Mapping[str, str] = field(
        default_factory=lambda: {"frontend": "SIM-FE", "firmware": "SIM-1.0"}
    )
    generator_aktiv: bool | None = False
    generator_amplitude_v: float | None = 0.0
    generatoren_an: bool | None = None
    abgleich: AbgleichStand = SIMULATOR_ABGLEICH
    linien_ausserhalb: Literal["einrasten", "ignorieren", "fehler"] = "einrasten"
    kanal_anzahl: int = 4
    vibrometerkanaele: tuple[int, ...] = (1,)
    kanalfehler: bool = True
    stille_aenderungen: bool = True
    trigger_still_aus_quellen: tuple[str, ...] = ("External",)
    offset_summe_max_v: float | None = 10.0
    einstellungen_sperre: bool = True
    dialog_offen: bool = False
    messbereiche: tuple[str, ...] = ("SIM-Bereich-1", "SIM-Bereich-2", "SIM-Bereich-3")
    trackingfilter: tuple[str, ...] = ("SIM-Filter-1", "SIM-Filter-2", "SIM-Filter-3")
    abtast_faktor: float = 2.56
    ueberlappung_bereich_prozent: tuple[float, float] = (0.0, 90.0)
    vortrigger_bereich_prozent: tuple[float, float] = (-100.0, 100.0)
    vortrigger_moeglich: bool = True
    auto_nachmessen_moeglich: bool = True
    stop_schaltet_generator_ab: bool = False
    aussteuerung_prozent: tuple[float, ...] = (35.0, 20.0, 20.0)

    def __post_init__(self) -> None:
        if any(not math.isfinite(p) or p < 0 for p in self.aussteuerung_prozent):
            raise ValueError("aussteuerung_prozent: nur endliche Werte >= 0 erlaubt")
        if self.kanal_anzahl < 1:
            raise ValueError("SimulatorKonfiguration: kanal_anzahl muss >= 1 sein")
        if not self.messbereiche or not self.trackingfilter:
            raise ValueError(
                "SimulatorKonfiguration: Messbereiche und Trackingfilter dürfen nicht leer sein"
            )
        if not math.isfinite(self.abtast_faktor) or self.abtast_faktor <= 0:
            raise ValueError("SimulatorKonfiguration: abtast_faktor muss endlich und > 0 sein")
        if self.punkte_anzahl <= 0:
            raise ValueError("SimulatorKonfiguration: punkte_anzahl muss > 0 sein")
        if not math.isfinite(self.punktdauer_s) or self.punktdauer_s <= 0:
            raise ValueError("SimulatorKonfiguration: punktdauer_s muss endlich und > 0 sein")
        if not self.bandbreiten_hz or not self.linien:
            raise ValueError(
                "SimulatorKonfiguration: Bandbreiten und Linien dürfen nicht leer sein"
            )


_STANDARDWERTE: Mapping[str, ParameterWert] = {
    "fft.bandbreite_hz": 3125.0,
    "fft.linien": 800,
    "mittelung.anzahl": 3,
    "mittelung.typ": "Complex",
}
_STANDARD_VON_HZ = 0.0
_STANDARD_BIS_HZ = 3125.0


def _einrasten(soll: float, stufen: Sequence[float]) -> float:
    """Nächste Stufe; bei gleichem Abstand die größere."""
    return min(stufen, key=lambda s: (abs(s - soll), -s))


# --- Einstellungsmodell (PL-090 M3) -----------------------------------------------------

_EINGANGSBEREICH_FEHLER = "Der Kanal unterstützt keinen Eingangsbereich."
_ABGELEITET = frozenset({"fft.abtastfrequenz_hz", "fft.messzeit_s", "fft.aufloesung_hz"})
_FILTER_VORLAGEN = frozenset(
    f"kanal.<i>.{f}"
    for f in ("filter_typ", "filter_guete", "filter_eckfrequenz_hz", "filter_eckfrequenz2_hz")
)
_FFT_FELDER = (
    "fft.bandbreite_hz",
    "fft.linien",
    "fft.start_frequenz_hz",
    "fft.end_frequenz_hz",
    "fft.ueberlappung_prozent",
)
_GENERATOR_STAND = frozenset({"generator.aktiv", "generator.amplitude_v"})
_PLATZHALTER_TEXT = "Simulator-Platzhalter"
_FILTER_STANDARD: Mapping[str, KatalogWert] = {
    "filter_guete": "Middle",
    "filter_eckfrequenz_hz": 1000.0,
    "filter_eckfrequenz2_hz": 2000.0,
}
StandWert: TypeAlias = bool | int | float | str | None
_Plan: TypeAlias = list[tuple[str, EinstellungsSpec, int | None, KatalogWert]]

_STATISCH: Mapping[str, KatalogWert] = {
    # Alle Werte sind Platzhalter des Simulators, keine Gerätewerte (KONVENTIONEN.md).
    "allgemein.modus": "Fft",
    "mittelung.typ": "Complex",
    "mittelung.anzahl": 3,
    "allgemein.auto_nachmessen": False,
    "allgemein.auto_nachmessen_bereich": False,
    "allgemein.pca": False,
    "kanal.<i>.aktiv": True,
    "kanal.<i>.referenz": False,
    "kanal.<i>.referenzpunkt_index": 1,
    "kanal.<i>.richtung": "ZPos",
    "kanal.<i>.eingangsbereich_v": 1.0,
    "kanal.<i>.kopplung": "AC",
    "kanal.<i>.impedanz_ohm": 1.0e6,
    "kanal.<i>.iepe": False,
    "kanal.<i>.differenzeingang": False,
    "kanal.<i>.groesse": "Voltage",
    "kanal.<i>.kalibrierfaktor_si_je_v": 1.0,
    "kanal.<i>.einheit": "V",
    "hardware.teds_sensoren": "",
    "kanal.<i>.signalverzoegerung_s": 0.0,
    "kanal.<i>.filter_typ": "None",
    "kanal.<i>.filter_guete": _FILTER_STANDARD["filter_guete"],
    "kanal.<i>.filter_eckfrequenz_hz": _FILTER_STANDARD["filter_eckfrequenz_hz"],
    "kanal.<i>.filter_eckfrequenz2_hz": _FILTER_STANDARD["filter_eckfrequenz2_hz"],
    "kanal.<i>.intdiff_groesse": "Voltage",
    "fft.bandbreite_hz": 3125.0,
    "fft.linien": 800,
    "fft.start_frequenz_hz": _STANDARD_VON_HZ,
    "fft.end_frequenz_hz": _STANDARD_BIS_HZ,
    "fft.ueberlappung_prozent": 0.0,
    "kanal.<i>.fensterfunktion": "Rectangle",
    "kanal.<i>.fensterparameter": (),
    "kanal.<i>.fenster_rms_korrektur": 1.0,
    "trigger.quelle": "Off",
    "trigger.flanke": "Rising",
    "trigger.pegel_prozent": 0.0,
    "trigger.vortrigger_prozent": 0.0,
    "trigger.analog_quellkanal": 1,
    "trigger.phase_aus_referenz": True,
    "kanal.<i>.se_aktiv": False,
    "se.modus": "Standard",
    "se.speckle_tracking": False,
    "vibrometer.hochpass": _PLATZHALTER_TEXT,
    "vibrometer.tiefpass": _PLATZHALTER_TEXT,
    "vibrometer.bandbreitenbereich": _PLATZHALTER_TEXT,
    "vibrometer.max_geschwindigkeit": _PLATZHALTER_TEXT,
    "vibrometer.overrun": _PLATZHALTER_TEXT,
    "vibrometer.clear_modus": _PLATZHALTER_TEXT,
    "generator.signalform": "PseudoRandom",
    "generator.frequenz_hz": 100.0,
    "generator.start_frequenz_hz": 0.0,
    "generator.end_frequenz_hz": _STANDARD_BIS_HZ,
    "generator.sweep_zeit_s": 1.0,
    "generator.burst_start_prozent": 0.0,
    "generator.burst_laenge_prozent": 100.0,
    "generator.korrekturdatei_aktiv": False,
    "generator.einschwingzeit_s": 0.0,
    "generator.offset_v": 0.0,
}


def _fuer_stand(wert: KatalogWert | None) -> StandWert:
    """Stand-Werte sind flach: Listen (Fensterparameter) erscheinen als Text."""
    return str(wert) if isinstance(wert, tuple) else wert


class _Einstellungsmodell:
    """Zustand und Regeln aller Katalogeinstellungen des Simulators (PL-090 M3).

    Bildet *Verhalten* nach, nicht das COM-Objektmodell. Regeln, die am Gerät belegt sind
    (O15, [HB]), tragen den Beleg im Kommentar; alles andere ist Simulatormodell und
    über :class:`SimulatorKonfiguration` abschaltbar.

    Schreiben ist zweistufig: :meth:`vorbereiten` verweigert und prüft *alle* Schlüssel,
    bevor irgendetwas geändert wird (wie die Whitelist des Adapters); :meth:`anwenden`
    schreibt dann. FFT-Felder (Staging ``validator``) wirken atomar, alle anderen Felder
    der Reihe nach: Bei einem Gerätefehler bleibt der Teilzustand stehen (O15, Risiko 3).
    """

    def __init__(self, konf: SimulatorKonfiguration) -> None:
        self.konf = konf
        self.werte: dict[str, KatalogWert] = {}
        self.anregungsfenster = False
        self.zuruecksetzen()

    # --- Zustand ----------------------------------------------------------------------

    def stufen(self) -> GeraeteStufen:
        """Vom Gerät gemeldete Listen und Anzahlen (A5)."""
        k = self.konf
        return GeraeteStufen(
            bandbreiten_hz=tuple(k.bandbreiten_hz),
            linien=tuple(k.linien),
            messbereiche=tuple(k.messbereiche),
            trackingfilter=tuple(k.trackingfilter),
            kanal_anzahl=k.kanal_anzahl,
        )

    def _kanaele(self, spec: EinstellungsSpec) -> Sequence[int | None]:
        return range(1, self.konf.kanal_anzahl + 1) if spec.kanalbezogen else (None,)

    def _standard(self, spec: EinstellungsSpec, kanal: int | None) -> KatalogWert | None:
        k = self.konf
        s = spec.schluessel
        dynamisch: dict[str, KatalogWert | None] = {
            "generator.aktiv": k.generator_aktiv,
            "generator.signalausgabe_ein": k.generatoren_an,
            "generator.amplitude_v": k.generator_amplitude_v,
            "kanal.<i>.name": f"Kanal {kanal}",
            "kanal.<i>.kurzname": f"K{kanal}",
            "vibrometer.messbereich": k.messbereiche[0],
            "vibrometer.trackingfilter": k.trackingfilter[0],
            "trigger.vortrigger_min_prozent": k.vortrigger_bereich_prozent[0],
            "trigger.vortrigger_max_prozent": k.vortrigger_bereich_prozent[1],
            "trigger.vortrigger_moeglich": k.vortrigger_moeglich,
            "allgemein.auto_nachmessen_moeglich": k.auto_nachmessen_moeglich,
        }
        if s in dynamisch:
            return dynamisch[s]  # None: das Gerät meldet den Wert nicht
        if s in _STATISCH:
            return _STATISCH[s]
        raise ValueError(f"Simulator: kein Standardwert für Katalogeintrag {s!r}")

    def zuruecksetzen(self) -> None:
        """Setzt alle Einstellungen auf den Simulator-Standard (Stand nach dem Laden)."""
        werte: dict[str, KatalogWert] = {}
        for spec in EINSTELLUNGSKATALOG:
            if not spec.lesbar or spec.schluessel in _ABGELEITET:
                continue
            for kanal in self._kanaele(spec):
                wert = self._standard(spec, kanal)
                if wert is not None:
                    werte[spec.schluessel_fuer(kanal)] = wert
        self.werte = werte

    # --- Lesen ------------------------------------------------------------------------

    def loese(self, schluessel: str, methode: str) -> tuple[EinstellungsSpec, int | None]:
        """Katalog-Auflösung; Fehler als Gerätefehler (unbekannt, Kanal fehlt)."""
        try:
            return EINSTELLUNGSKATALOG.loese(schluessel, self.stufen())
        except ValueError as exc:
            raise GeraeteFehler(
                f"Simulator: unbekannter Parameter {schluessel!r} ({exc})", methode=methode
            ) from None

    def _eingangsbereich_unterstuetzt_nicht(
        self, spec: EinstellungsSpec, kanal: int | None
    ) -> bool:
        return (
            self.konf.kanalfehler
            and spec.schluessel == "kanal.<i>.eingangsbereich_v"
            and kanal in self.konf.vibrometerkanaele
        )

    def lies(self, schluessel: str, methode: str, *, anzeige: bool = False) -> KatalogWert:
        """Liest einen Wert; Fehler wie der Adapter (nicht lesbar, Kanalfehler, Generator).

        Generator-Felder sind wie beim Adapter nur im Anregungsfenster lesbar; ``anzeige``
        (nur für den Einstellungsstand) umgeht das, der Adapter liest den Generator dort
        gesondert.
        """
        spec, kanal = self.loese(schluessel, methode)
        if not spec.lesbar:
            raise GeraeteFehler(
                f"Simulator: {schluessel} ist nicht lesbar (keine COM-Property)", methode=methode
            )
        if spec.com_gruppe == "generator" and not (self.anregungsfenster or anzeige):
            raise GeraeteFehler(
                f"Simulator: {schluessel} ist nur im Anregungsfenster lesbar", methode=methode
            )
        if self._eingangsbereich_unterstuetzt_nicht(spec, kanal):
            raise GeraeteFehler(_EINGANGSBEREICH_FEHLER, methode=methode)
        w = self.werte
        if (
            not anzeige
            and spec.schluessel in _FILTER_VORLAGEN
            and spec.schluessel != "kanal.<i>.filter_typ"
            and w.get(f"kanal.{kanal}.filter_typ") == "None"
        ):
            raise GeraeteFehler(
                "Simulator: nicht anwendbar: Filtertyp None hat weder Güte noch Eckfrequenz",
                methode=methode,
            )
        if spec.schluessel in _ABGELEITET:
            bandbreite = float(cast(float, w["fft.bandbreite_hz"]))
            linien = int(cast(int, w["fft.linien"]))
            return {
                "fft.abtastfrequenz_hz": self.konf.abtast_faktor * bandbreite,
                "fft.messzeit_s": linien / bandbreite,
                "fft.aufloesung_hz": bandbreite / linien,
            }[spec.schluessel]
        if schluessel not in w:
            raise GeraeteFehler(
                f"Simulator: {schluessel} wird vom Gerät nicht gemeldet", methode=methode
            )
        return w[schluessel]

    # --- Schreiben --------------------------------------------------------------------

    def vorbereiten(
        self, parameter: Mapping[str, object], *, anregungsfenster: bool, methode: str
    ) -> _Plan:
        """Löst Schlüssel auf, verweigert und prüft Werte; ändert nichts."""
        plan: _Plan = []
        for schluessel, wert in parameter.items():
            spec, kanal = self.loese(schluessel, methode)
            if spec.schreibbarkeit == "nur_lesen":
                raise VerweigertFehler(
                    f"Simulator: {schluessel} ist nur Anzeige (Schreiben verweigert)",
                    methode=methode,
                )
            if spec.schreibbarkeit == "nur_anregung" and not anregungsfenster:
                raise VerweigertFehler(
                    f"Simulator: {schluessel} nur im Anregungsfenster schreibbar "
                    "(Schreiben verweigert)",
                    methode=methode,
                )
            plan.append((schluessel, spec, kanal, self._pruefe(schluessel, spec, wert, methode)))
        if any(e[1].staging == "validator" for e in plan):
            konf = self.konf
            if not konf.validator_vorhanden and not konf.rueckfall_direkt:
                raise GeraeteFehler("Simulator: Validator fehlt", methode=methode)
        return plan

    def _pruefe(
        self, schluessel: str, spec: EinstellungsSpec, wert: object, methode: str
    ) -> KatalogWert:
        # Bandbreite und Linien rasten ein (Konfiguration): keine Stufenprüfung vorab.
        if spec.schluessel in ("fft.bandbreite_hz", "fft.linien"):
            spec = dataclasses.replace(spec, stufen_quelle=None)
        try:
            return spec.pruefe(wert, self.stufen())
        except ValueError as exc:
            if schluessel == "mittelung.anzahl":
                text = f"Simulator: Mittelungsanzahl {wert!r} ungültig (3 … 10000)"
            else:
                text = f"Simulator: ungültiger Wert für {schluessel}: {exc}"
            raise GeraeteFehler(text, methode=methode, argumente=(schluessel, wert)) from None

    def anwenden(self, plan: _Plan, methode: str) -> None:
        """Schreibt in Abhängigkeitsreihenfolge des Katalogs (nicht in Eingabereihenfolge).

        FFT-Felder wirken atomar (ein Block), die Filterfelder eines Kanals ebenfalls (wie
        beim Adapter ein neues Filterobjekt). Ein gescheitertes Feld hält die übrigen nicht an;
        Felder, deren Voraussetzung (``abhaengig_von``) im selben Aufruf scheiterte, werden
        übersprungen. Am Ende meldet :class:`EinstellungsFehler` alle Fehler je Feld und die
        erfolgreich gesetzten Felder.
        """
        auftraege = {k: (s, kanal, w) for k, s, kanal, w in plan}
        try:
            reihenfolge = EINSTELLUNGSKATALOG.schreibreihenfolge(auftraege, self.stufen())
        except ValueError as exc:
            raise GeraeteFehler(f"Simulator: Schreibreihenfolge: {exc}", methode=methode) from None
        felder: dict[str, str] = {}
        gesetzt: list[str] = []
        erster: GeraeteFehler | None = None
        erledigt: set[str] = set()
        for schluessel in reihenfolge:
            if schluessel in erledigt:
                continue
            spec, kanal, wert = auftraege[schluessel]
            block = self._block(schluessel, reihenfolge, auftraege)
            erledigt.update(block)
            grund = self._blockiert(spec, kanal, auftraege, felder)
            try:
                if grund is not None:
                    raise GeraeteFehler(grund, methode=methode)
                if spec.staging == "validator":
                    self._setze_fft({k: auftraege[k][2] for k in block}, methode)
                elif len(block) > 1 or spec.schluessel in _FILTER_VORLAGEN:
                    self._setze_filter(block, auftraege, methode)
                else:
                    self._setze_einzeln(schluessel, spec, kanal, wert, methode)
            except (VerweigertFehler, ZeitlimitFehler):
                raise  # Whitelist-Verweigerung und Zeitlimit werden nicht je Feld gesammelt
            except GeraeteFehler as exc:
                felder.update(dict.fromkeys(block, str(exc)))
                erster = erster or exc
            else:
                gesetzt.extend(block)
        if felder and erster is not None:
            raise EinstellungsFehler(
                felder,
                gesetzt=gesetzt,
                methode=erster.methode,
                argumente=erster.argumente,
                hresult=erster.hresult,
            )

    @staticmethod
    def _block(
        schluessel: str,
        reihenfolge: Sequence[str],
        auftraege: Mapping[str, tuple[EinstellungsSpec, int | None, KatalogWert]],
    ) -> list[str]:
        """Zusammen geschriebene Schlüssel: FFT-Validator bzw. Filterfelder je Kanal."""
        spec, kanal, _ = auftraege[schluessel]
        if spec.staging == "validator":
            return [k for k in reihenfolge if auftraege[k][0].staging == "validator"]
        if spec.schluessel in _FILTER_VORLAGEN:
            return [
                k
                for k in reihenfolge
                if auftraege[k][0].schluessel in _FILTER_VORLAGEN and auftraege[k][1] == kanal
            ]
        return [schluessel]

    @staticmethod
    def _blockiert(
        spec: EinstellungsSpec,
        kanal: int | None,
        auftraege: Mapping[str, tuple[EinstellungsSpec, int | None, KatalogWert]],
        felder: Mapping[str, str],
    ) -> str | None:
        """Grund, wenn eine angeforderte Voraussetzung im selben Aufruf gescheitert ist."""
        for dep in spec.abhaengig_von:
            if dep.startswith("kanal.*."):
                vorlage = "kanal.<i>." + dep[len("kanal.*.") :]
                kandidaten = [k for k, a in auftraege.items() if a[0].schluessel == vorlage]
            elif dep.startswith("kanal.<i>."):
                kandidaten = [
                    k for k, a in auftraege.items() if a[0].schluessel == dep and a[1] == kanal
                ]
            else:
                kandidaten = [dep] if dep in auftraege else []
            for k in kandidaten:
                if k in felder:
                    return f"übersprungen: Voraussetzung '{k}' ist fehlgeschlagen"
        return None

    def _setze_filter(
        self,
        block: Sequence[str],
        auftraege: Mapping[str, tuple[EinstellungsSpec, int | None, KatalogWert]],
        methode: str,
    ) -> None:
        """Filterfelder eines Kanals als ein neues Filterobjekt (Regeln wie der Adapter).

        Nicht angeforderte Werte stammen vom aktuellen Filter, aber nur bei gleichem Typ; die
        Güte bleibt auch beim Typwechsel. Bei Typwechsel muss die Eckfrequenz (bei Bandpass
        und Bandsperre beide, ``c1 < c2``) angegeben sein.
        """
        w = self.werte
        kanal = auftraege[block[0]][1]
        namen = {auftraege[k][0].schluessel.rsplit(".", 1)[-1]: k for k in block}

        def ist(feld: str) -> KatalogWert:
            return w[f"kanal.{kanal}.{feld}"]

        def soll(feld: str) -> KatalogWert | None:
            return auftraege[namen[feld]][2] if feld in namen else None

        ist_typ = ist("filter_typ")
        typ = soll("filter_typ") or ist_typ
        assert isinstance(typ, str)
        guete = soll("filter_guete") if "filter_guete" in namen else ist("filter_guete")
        if ist_typ == "None" and "filter_guete" not in namen:
            guete = None  # nach Typ None ist die Güte nicht anwendbar (nie still übernommen)
        c1, c2 = soll("filter_eckfrequenz_hz"), soll("filter_eckfrequenz2_hz")
        if typ == ist_typ:
            c1 = ist("filter_eckfrequenz_hz") if c1 is None else c1
            c2 = ist("filter_eckfrequenz2_hz") if c2 is None else c2
        band = typ in ("Bandpass", "Notch")
        problem: str | None = None
        if typ == "None":
            if namen.keys() & {"filter_guete", "filter_eckfrequenz_hz", "filter_eckfrequenz2_hz"}:
                problem = "Filtertyp None hat weder Güte noch Eckfrequenz"
        elif not band and "filter_eckfrequenz2_hz" in namen:
            problem = f"Zweite Eckfrequenz gibt es nur bei Bandpass/Bandsperre, nicht bei {typ}"
        elif ist_typ == "None" and guete is None:
            problem = f"Güte fehlt (Wechsel von Typ None auf {typ}; Güte muss angegeben werden)"
        elif c1 is None:
            problem = f"Eckfrequenz fehlt (Filtertyp {typ}; bei Typwechsel muss sie angegeben sein)"
        elif band and c2 is None:
            problem = f"Zweite Eckfrequenz fehlt (Filtertyp {typ})"
        elif band and float(cast(float, c1)) >= float(cast(float, c2)):
            problem = (
                f"Bandfilter {typ}: untere Eckfrequenz {c1:g} Hz muss kleiner sein als die "
                f"obere {c2:g} Hz"
            )
        if problem is not None:
            raise GeraeteFehler(
                f"Simulator: {problem}", methode="Channel.DigitalFilter", argumente=tuple(block)
            )
        w[f"kanal.{kanal}.filter_typ"] = typ
        if typ != "None":
            assert guete is not None and c1 is not None
            w[f"kanal.{kanal}.filter_guete"] = guete
            w[f"kanal.{kanal}.filter_eckfrequenz_hz"] = c1
            if band:
                assert c2 is not None
                w[f"kanal.{kanal}.filter_eckfrequenz2_hz"] = c2

    @staticmethod
    def _stufe_ausserhalb(
        modus: str, soll: float, stufen: Sequence[float], name: str, schluessel: str, methode: str
    ) -> float | None:
        """Wert nach Einrastverhalten; ``None``: alter Wert bleibt (still ignoriert)."""
        if ist_stufe(soll, stufen) or modus == "einrasten":
            return _einrasten(soll, stufen)
        if modus == "fehler":
            raise GeraeteFehler(
                f"Simulator: Ungültiger Wert für {name}: {soll:g}",
                methode=methode,
                argumente=(schluessel, soll),
            )
        return None

    def _setze_fft(self, fft: Mapping[str, KatalogWert], methode: str) -> None:
        """FFT-Validator, atomar. Reihenfolge: Bandbreite, Linien, Von, Bis, Überlappung."""
        konf = self.konf
        w = self.werte
        if not konf.validator_vorhanden:
            # Rückfall: direkte Zuweisung, nur Linien (wie der Adapter); vorab, nichts geschrieben
            nicht_direkt = [k for k in fft if k != "fft.linien"]
            if nicht_direkt:
                raise GeraeteFehler(
                    "Simulator: Rückfall S4 (ohne Validator): nur fft.linien ist direkt "
                    f"schreibbar; nicht schreibbar: {', '.join(nicht_direkt)}; nichts geschrieben",
                    methode=methode,
                )
        neu = {k: w[k] for k in _FFT_FELDER}
        if "fft.bandbreite_hz" in fft:
            ist = self._stufe_ausserhalb(
                konf.bandbreite_ausserhalb,
                float(cast(float, fft["fft.bandbreite_hz"])),
                konf.bandbreiten_hz,
                "Bandbreite",
                "fft.bandbreite_hz",
                methode,
            )
            if ist is not None:
                neu["fft.bandbreite_hz"] = ist
                if konf.von_bis_folgt:  # Von = 0, Bis = Bandbreite (Messrechner 2026-11-23)
                    neu["fft.start_frequenz_hz"] = 0.0
                    neu["fft.end_frequenz_hz"] = ist
        if "fft.linien" in fft:
            ist_linien = self._stufe_ausserhalb(
                konf.linien_ausserhalb,
                float(cast(int, fft["fft.linien"])),
                [float(x) for x in konf.linien],
                "Linien",
                "fft.linien",
                methode,
            )
            if ist_linien is not None:
                neu["fft.linien"] = int(ist_linien)
        for k in ("fft.start_frequenz_hz", "fft.end_frequenz_hz"):
            if k in fft:
                neu[k] = fft[k]
        if "fft.ueberlappung_prozent" in fft:
            minimum, maximum = konf.ueberlappung_bereich_prozent
            soll_ueb = float(cast(float, fft["fft.ueberlappung_prozent"]))
            if minimum == 0.0 == maximum:  # GetMinMaxOverlap 0/0: nicht unterstützt (O15 2.4)
                raise GeraeteFehler(
                    "Simulator: Überlappung wird von dieser Hardware nicht unterstützt",
                    methode=methode,
                )
            if not minimum <= soll_ueb <= maximum:
                raise GeraeteFehler(
                    f"Simulator: Überlappung {soll_ueb:g} % außerhalb {minimum:g} … {maximum:g} %",
                    methode=methode,
                )
            neu["fft.ueberlappung_prozent"] = soll_ueb
        von = float(cast(float, neu["fft.start_frequenz_hz"]))
        bis = float(cast(float, neu["fft.end_frequenz_hz"]))
        bandbreite = float(cast(float, neu["fft.bandbreite_hz"]))
        # relative Toleranz 1e-12: nur gegen Darstellungsrauschen, keine Stufe
        if not 0.0 <= von < bis <= bandbreite * (1.0 + 1e-12):
            raise GeraeteFehler(
                f"Simulator: Validator lehnt Frequenzbereich ab (Von {von:g} Hz, Bis {bis:g} Hz, "
                f"Bandbreite {bandbreite:g} Hz)",
                methode=methode,
            )
        w.update(neu)

    def _setze_einzeln(
        self,
        schluessel: str,
        spec: EinstellungsSpec,
        kanal: int | None,
        wert: KatalogWert,
        methode: str,
    ) -> None:
        konf = self.konf
        w = self.werte
        s = spec.schluessel

        def fehler(text: str) -> GeraeteFehler:
            return GeraeteFehler(
                f"Simulator: {text}", methode=methode, argumente=(schluessel, wert)
            )

        if self._eingangsbereich_unterstuetzt_nicht(spec, kanal):
            raise GeraeteFehler(_EINGANGSBEREICH_FEHLER, methode=methode, argumente=(schluessel,))
        if s == "trigger.vortrigger_prozent":
            minimum, maximum = konf.vortrigger_bereich_prozent
            if not konf.vortrigger_moeglich or not minimum <= float(cast(float, wert)) <= maximum:
                raise fehler(f"Pretrigger nicht möglich oder außerhalb {minimum:g} … {maximum:g} %")
        elif s == "trigger.analog_quellkanal" and int(cast(int, wert)) > konf.kanal_anzahl:
            raise fehler(f"Kanal {wert} existiert nicht ({konf.kanal_anzahl} Kanäle)")
        elif s == "se.speckle_tracking" and wert is True and konf.kanalfehler:
            if not any(w.get(f"kanal.{k}.se_aktiv") is True for k in konf.vibrometerkanaele):
                raise fehler("Speckle Tracking braucht SE am Vibrometerkanal")
        elif s == "allgemein.auto_nachmessen" and wert is True:
            if not konf.auto_nachmessen_moeglich:
                raise fehler("automatisches Nachmessen ist nicht möglich")
        elif (
            s == "allgemein.auto_nachmessen_bereich"
            and wert is True
            and w["allgemein.auto_nachmessen"] is not True
        ):
            raise fehler("Vibrometerbereich anpassen braucht automatisches Nachmessen")
        w[schluessel] = wert
        self._stille_folgen(s, schluessel, kanal)

    def _stille_folgen(self, vorlage: str, schluessel: str, kanal: int | None) -> None:
        """Eingriffe von PSV ohne Fehlermeldung (abschaltbar mit ``stille_aenderungen``)."""
        konf = self.konf
        w = self.werte
        if not konf.stille_aenderungen:
            return
        if vorlage == "kanal.<i>.iepe" and w[schluessel] is True:
            w[f"kanal.{kanal}.kopplung"] = "AC"  # IEPE schaltet automatisch auf AC ([HB] 7-12)
        elif vorlage == "trigger.quelle" and w[schluessel] in konf.trigger_still_aus_quellen:
            w[schluessel] = "Off"  # unzulässige Kombination: Trigger aus ([HB] 7-23)
        elif vorlage in ("generator.offset_v", "generator.amplitude_v"):
            grenze = konf.offset_summe_max_v
            amplitude = w.get("generator.amplitude_v")
            offset = w.get("generator.offset_v")
            if grenze is None or not isinstance(amplitude, float) or not isinstance(offset, float):
                return
            erlaubt = max(grenze - amplitude, 0.0)
            if abs(offset) > erlaubt:  # PSV ändert den Offset selbst ([HB] 7-32)
                w["generator.offset_v"] = math.copysign(erlaubt, offset)

    # --- Stand ------------------------------------------------------------------------

    def gruppen(self, methode: str) -> dict[str, dict[str, StandWert]]:
        """Alle lesbaren Einstellungen als Gruppen des :class:`EinstellungsStand`.

        Gruppe = Schlüsselpräfix; Kanalfelder stehen in ``kanaele`` unter ihrem vollen
        Schlüssel ``kanal.<i>.<feld>`` (1-basiert). ``generator`` enthält wie bisher nur
        ``aktiv``, ``amplitude_v`` und ``generatoren_an``, die übrigen Generator-Felder stehen
        in ``generator_signal``. Ein Feld mit Gerätefehler steht als
        ``None`` mit Begleitschlüssel ``<feld>__fehler``; vom Gerät nicht gemeldete Felder
        fehlen. Listen erscheinen als Text.
        """
        gruppen: dict[str, dict[str, StandWert]] = {
            "generator": {
                "aktiv": _fuer_stand(self.werte.get("generator.aktiv")),
                "amplitude_v": _fuer_stand(self.werte.get("generator.amplitude_v")),
            },
            "kanaele": {"anzahl": self.konf.kanal_anzahl},
        }
        for spec in EINSTELLUNGSKATALOG:
            if not spec.lesbar:
                continue
            for kanal in self._kanaele(spec):
                schluessel = spec.schluessel_fuer(kanal)
                if spec.kanalbezogen:
                    ziel, feld = gruppen["kanaele"], schluessel
                else:
                    gruppe, _, feld = schluessel.partition(".")
                    if schluessel == "generator.signalausgabe_ein":
                        feld = "generatoren_an"
                    elif gruppe == "generator" and schluessel not in _GENERATOR_STAND:
                        # "generator" bleibt bei aktiv, amplitude_v, generatoren_an
                        # (bestehender Vertrag); der Rest steht in "generator_signal".
                        gruppe = "generator_signal"
                    ziel = gruppen.setdefault(gruppe, {})
                if self._eingangsbereich_unterstuetzt_nicht(spec, kanal):
                    ziel[feld] = None
                    ziel[f"{feld}__fehler"] = _EINGANGSBEREICH_FEHLER
                elif schluessel in self.werte or spec.schluessel in _ABGELEITET:
                    ziel[feld] = _fuer_stand(self.lies(schluessel, methode, anzeige=True))
        return gruppen


@dataclass
class _Scan:
    zieldatei: str
    start_s: float
    vorgang: int
    gestoppt: bool = False
    stop_gesendet: bool = False
    scanfehler_gemeldet: bool = False
    gemeldet: set[int] = field(default_factory=set)
    anlauf: VerzoegerterStart | None = None  # gesetzt, bis der Scan (verzögert) anläuft
    datei_offen: bool = False  # Datei entsteht erst am Ende (VerzoegerterStart)
    generator_gestartet: bool = False  # ScanEx hat den aktiven Generator gestartet ([HB] 8-3)


class Simulator:
    """Deterministischer Simulator von :class:`Messgeraet`.

    Parameters
    ----------
    zeit : callable
        Monotone Zeit in s (z. B. ``Testuhr.monotonic``).
    betriebsart : str
        Eine aus :data:`BETRIEBSARTEN`; wird selbst durchgesetzt.
    konfiguration : SimulatorKonfiguration
        Eigenschaften des Geräts.
    drehbuch : sequence of DrehbuchEreignis
        Geplante Fehler und Meldungen.

    Raises
    ------
    ValueError
        Bei unbekannter Betriebsart oder negativem Vorgang im Drehbuch.
    """

    def __init__(
        self,
        zeit: Callable[[], float],
        *,
        betriebsart: str = "simulator",
        konfiguration: SimulatorKonfiguration | None = None,
        drehbuch: Sequence[DrehbuchEreignis] = (),
        schlafen: Callable[[float], None] | None = None,
    ) -> None:
        if betriebsart not in BETRIEBSARTEN:
            raise ValueError(
                f"Simulator: unbekannte Betriebsart {betriebsart!r} "
                f"(erlaubt: {', '.join(BETRIEBSARTEN)})"
            )
        for e in drehbuch:
            minimum = (
                -1
                if isinstance(
                    e,
                    HaengenderAufruf
                    | LangsamerAufruf
                    | GeneratorFehler
                    | GeneratorBleibtAn
                    | DauerStopWirkungslos
                    | StartOhneWirkung,
                )
                else 0
            )
            if e.vorgang < minimum:
                raise ValueError(f"Simulator: Drehbuch-Vorgang muss ≥ {minimum} sein: {e!r}")
        if schlafen is None and any(isinstance(e, LangsamerAufruf) for e in drehbuch):
            raise ValueError("Simulator: LangsamerAufruf braucht die Funktion 'schlafen'")
        self._schlafen = schlafen
        self._zeit = zeit
        self.betriebsart = betriebsart
        self.konfiguration = konfiguration or SimulatorKonfiguration()
        self._drehbuch = tuple(drehbuch)
        self._aufrufe: list[tuple[str, tuple[object, ...]]] = []
        self._verbunden = False
        self._freigabe = False
        self._fremd = self.konfiguration.fremde_messung
        self._modell = _Einstellungsmodell(self.konfiguration)
        self._dialog_offen = self.konfiguration.dialog_offen
        self._abgleich = self.konfiguration.abgleich
        self._vorgang = -1
        self._scan: _Scan | None = None
        self._meldungen: list[Meldung] = []
        self._sperre = threading.Lock()
        self._haenger_seit_s: float | None = None
        self._haenger_frei = threading.Event()
        self._phase: str | None = None  # Anregungsfenster: None, "vorbereitet", "ausgabe"
        self._amplitude_max_v: float | None = None
        self._ausgabe_bereit = False
        self._dauer = False  # eigene Dauermessung läuft
        self._gen_fehler_zaehler: dict[int, int] = {}

    # --- Testhilfen ------------------------------------------------------------------

    @property
    def aufrufe(self) -> tuple[tuple[str, tuple[object, ...]], ...]:
        """Aufrufprotokoll ``(methode, argumente)`` in Reihenfolge."""
        return tuple(self._aufrufe)

    def aufgerufene_methoden(self) -> tuple[str, ...]:
        """Nur die Methodennamen des Aufrufprotokolls."""
        return tuple(name for name, _ in self._aufrufe)

    @property
    def vorgang(self) -> int:
        """Aktueller Messvorgang (0-basiert; ``-1`` vor dem ersten Laden)."""
        return self._vorgang

    def fremde_messung_beenden(self) -> None:
        """Beendet die simulierte fremde Aktivität."""
        self._fremd = False

    def haenger_loesen(self) -> None:
        """Gibt einen blockierten :class:`HaengenderAufruf` frei."""
        self._haenger_frei.set()

    def geraete_stufen(self) -> GeraeteStufen:
        """Vom simulierten Gerät gemeldete Stufenlisten und Kanalanzahl (Konfiguration)."""
        return self._modell.stufen()

    def lies_geraetestufen(self) -> GeraeteStufen:
        """Wie :meth:`geraete_stufen` (Name der Schnittstelle ``Messgeraet``)."""
        return self.geraete_stufen()

    @property
    def dialog_offen(self) -> bool:
        """``True``: PSV-Einstellungsdialog offen, Schreiben ist gesperrt (Testhilfe)."""
        return self._dialog_offen

    @dialog_offen.setter
    def dialog_offen(self, offen: bool) -> None:
        self._dialog_offen = offen

    @property
    def anregungsfenster(self) -> bool:
        """``True``, solange das Anregungsfenster offen ist (nur lesbar; ein Fensterbegriff).

        Das Fenster öffnet und schließt nur :meth:`oeffne_anregungsfenster` bzw.
        :meth:`schliesse_anregungsfenster`; Generator-Felder schreibt nur
        :meth:`schreibe_generator` (mit Grenze und Freigabe wie im Adapter), nie
        :meth:`setze_parameter`.
        """
        return self._phase is not None

    @property
    def generator_ausgabe_ein(self) -> bool:
        """Zustand des simulierten Generators (``GeneratorsOn``); aus, wenn nicht gemeldet."""
        return self._modell.werte.get("generator.signalausgabe_ein") is True

    # --- intern ----------------------------------------------------------------------

    def _protokolliere(self, methode: str, *argumente: object) -> None:
        self._aufrufe.append((methode, argumente))

    def _ereignisse(self, art: type[DrehbuchEreignis]) -> list[DrehbuchEreignis]:
        return [e for e in self._drehbuch if isinstance(e, art) and e.vorgang == self._vorgang]

    def _pruefe_verbunden(self, methode: str) -> None:
        if not self._verbunden:
            raise GeraeteFehler("Simulator: nicht verbunden", methode=methode)

    def _pruefe_schreiben(self, methode: str) -> None:
        if self.betriebsart not in _SCHREIBEN_ERLAUBT:
            raise VerweigertFehler(
                f"Simulator: {methode} in Betriebsart {self.betriebsart} verboten",
                methode=methode,
            )

    def _pruefe_keine_eigene_messung(self, methode: str) -> None:
        """Eigener Scan läuft: Schreiben ist verweigert (wie ``eigene_messung_aktiv``)."""
        self._aktualisiere_scan()
        scan = self._scan
        if self._dauer or (scan is not None and not scan.gestoppt):
            raise VerweigertFehler(
                "Simulator: Einstellungen gesperrt, eigene Messung läuft (Schreiben verweigert)",
                methode=methode,
            )

    def _pruefe_einstellungen_frei(self, methode: str) -> None:
        """Sperrprüfung für Einstellungen.

        Wirft bei offenem Dialog :class:`EinstellungenGesperrtFehler`, bei fremder Messung
        :class:`GeraetNichtBereitFehler`.
        """
        if not self.konfiguration.einstellungen_sperre:
            return
        if self._dialog_offen:
            raise EinstellungenGesperrtFehler(
                "Simulator: Einstellungen gesperrt (PSV-Einstellungsdialog ist offen)",
                methode=methode,
            )
        if not self._fremd:
            return
        grund = "eine fremde Messung läuft"
        raise GeraetNichtBereitFehler(
            f"Simulator: Einstellungen gesperrt ({grund})", methode=methode
        )

    def _vielleicht_haengen(self, methode: str) -> None:
        for langsam in self._ereignisse(LangsamerAufruf):
            assert isinstance(langsam, LangsamerAufruf) and self._schlafen is not None
            if langsam.methode == methode:
                self._schlafen(langsam.dauer_s)
        for e in self._ereignisse(HaengenderAufruf):
            assert isinstance(e, HaengenderAufruf)
            if e.methode != methode:
                continue
            with self._sperre:
                self._haenger_seit_s = self._zeit()
            try:
                if not self._haenger_frei.wait(timeout=e.max_echtzeit_s):
                    raise ZeitlimitFehler(
                        f"Simulator: {methode} hängt länger als {e.max_echtzeit_s} s",
                        methode=methode,
                    )
            finally:
                with self._sperre:
                    self._haenger_seit_s = None
                self._haenger_frei.clear()

    def _scan_ende_s(self, scan: _Scan) -> float | None:
        """Zeitpunkt des natürlichen Scanendes; ``None`` bei Hänger."""
        if any(isinstance(e, Haenger) and e.vorgang == scan.vorgang for e in self._drehbuch):
            return None
        punkte = self.konfiguration.punkte_anzahl
        for e in self._drehbuch:
            if isinstance(e, VorzeitigesEnde) and e.vorgang == scan.vorgang:
                punkte = min(punkte, max(e.nach_punkten, 0))
        return scan.start_s + punkte * self.konfiguration.punktdauer_s

    def _punkte_erledigt(self, scan: _Scan) -> int:
        vergangen = max(self._zeit() - scan.start_s, 0.0)
        erledigt = int(vergangen / self.konfiguration.punktdauer_s)
        return min(erledigt, self.konfiguration.punkte_anzahl)

    def _aktualisiere_scan(self) -> None:
        scan = self._scan
        if scan is None or scan.gestoppt:
            return
        if scan.anlauf is not None:
            if scan.anlauf.nach_s is None or self._zeit() < scan.start_s:
                return
            anlauf, scan.anlauf = scan.anlauf, None
            scan.datei_offen = anlauf.datei_erst_am_ende
            self._lasse_scan_anlaufen(scan)
        erledigt = self._punkte_erledigt(scan)
        for index, e in enumerate(self._drehbuch):
            if (
                isinstance(e, MeldungBeiPunkt)
                and e.vorgang == scan.vorgang
                and erledigt >= e.nach_punkten
                and index not in scan.gemeldet
            ):
                self._meldungen.append(Meldung(stil=e.stil, text=e.text))
                scan.gemeldet.add(index)
        ende = self._scan_ende_s(scan)
        if ende is not None and self._zeit() >= ende:
            scan.gestoppt = True
            if scan.datei_offen:
                self._schreibe_messdatei(scan)
            self._generator_nach_scan(scan)

    def _generator_nach_scan(self, scan: _Scan) -> None:
        """Ein Scan, der den aktiven Generator gestartet hat, schaltet ihn am Ende ab.

        Modell des Verhaltens von ``ScanEx`` bei ``Generator.Active = True`` ([HB] 8-3, am Gerät
        ungeprüft). ``GeneratorBleibtAn`` lässt ihn an (Fehlerfall, Alarm im Nachlauf).
        """
        if not scan.generator_gestartet:
            return
        scan.generator_gestartet = False
        if any(
            isinstance(e, GeneratorBleibtAn) and e.vorgang == scan.vorgang for e in self._drehbuch
        ):
            return
        self._modell.werte["generator.signalausgabe_ein"] = False

    # --- Messgeraet ------------------------------------------------------------------

    def verbinde(self) -> GeraeteInfo:
        """Verbindet; scheitert, wenn PSV nicht läuft (startet es nie)."""
        self._protokolliere("verbinde")
        self._vielleicht_haengen("verbinde")
        if not self.konfiguration.psv_laeuft:
            raise GeraeteFehler("Simulator: PSV läuft nicht", methode="verbinde")
        self._verbunden = True
        return GeraeteInfo(
            psv_version=self.konfiguration.version,
            erfassungsmodus=self.konfiguration.erfassungsmodus,
            meldungen_unterdrueckt=self.konfiguration.meldungen_unterdrueckt,
            zustand=self.zustand(),
            hardware=dict(self.konfiguration.hardware),
            bandbreiten_stufen_hz=tuple(self.konfiguration.bandbreiten_hz),
        )

    def trenne(self) -> None:
        """Trennt (idempotent)."""
        self._protokolliere("trenne")
        self._vielleicht_haengen("trenne")
        self._verbunden = False
        self._freigabe = False
        self._phase = None
        self._modell.anregungsfenster = False
        self._amplitude_max_v = None
        self._ausgabe_bereit = False

    def zustand(self) -> GeraeteZustand:
        """Aktueller Zustand; wirft ggf. den :class:`ScanFehler` aus dem Drehbuch."""
        self._protokolliere("zustand")
        self._pruefe_verbunden("zustand")
        self._vielleicht_haengen("zustand")
        if self._fremd or self._dauer:
            return GeraeteZustand.BESCHAEFTIGT
        scan = self._scan
        if scan is None:
            return GeraeteZustand.GESTOPPT
        self._aktualisiere_scan()
        if not scan.gestoppt and not scan.scanfehler_gemeldet:
            for e in self._drehbuch:
                if (
                    isinstance(e, ScanFehler)
                    and e.vorgang == scan.vorgang
                    and self._zeit() - scan.start_s >= e.nach_s
                ):
                    scan.scanfehler_gemeldet = True
                    raise GeraeteFehler(e.text, methode="zustand", hresult=-2147352567)
        if scan.gestoppt or scan.anlauf is not None:
            return GeraeteZustand.GESTOPPT
        return GeraeteZustand.SCANNT

    def setze_messfreigabe(self, freigegeben: bool) -> None:
        """Setzt die Messfreigabe; in Betriebsarten ohne Scan nur ``False`` erlaubt."""
        self._protokolliere("setze_messfreigabe", freigegeben)
        self._vielleicht_haengen("setze_messfreigabe")
        if freigegeben and self.betriebsart not in _SCAN_ERLAUBT:
            raise VerweigertFehler(
                f"Simulator: Messfreigabe in Betriebsart {self.betriebsart} verboten",
                methode="setze_messfreigabe",
            )
        self._freigabe = freigegeben

    def lade_einstellungen(self, pfad: str) -> None:
        """Lädt eine Einstellungsdatei; beginnt einen neuen Messvorgang."""
        self._protokolliere("lade_einstellungen", pfad)
        self._pruefe_verbunden("lade_einstellungen")
        self._pruefe_schreiben("lade_einstellungen")
        self._vorgang += 1
        self._vielleicht_haengen("lade_einstellungen")
        for e in self._ereignisse(LadeFehler):
            assert isinstance(e, LadeFehler)
            raise GeraeteFehler(e.text, methode="lade_einstellungen", argumente=(pfad,))
        if not os.path.isfile(pfad):
            raise GeraeteFehler(
                f"Simulator: Einstellungsdatei unbekannt: {pfad}",
                methode="lade_einstellungen",
                argumente=(pfad,),
            )
        self._modell.zuruecksetzen()
        teil = self._ereignisse(TeilLaden)
        if teil and isinstance(teil[0], TeilLaden):
            self._modell.werte["allgemein.modus"] = teil[0].modus
        self._abgleich = self.konfiguration.abgleich
        for e in self._ereignisse(AbgleichBeiLaden):
            assert isinstance(e, AbgleichBeiLaden)
            self._abgleich = e.stand

    def setze_parameter(self, parameter: Mapping[str, ParameterWert]) -> None:
        """Setzt Katalogparameter (alle Einstellungen aus ``EINSTELLUNGSKATALOG``).

        Reihenfolge der Prüfungen: nicht verbunden, Betriebsart, Verweigerung und Wertprüfung
        *aller* Schlüssel (nichts wird geändert), "Einstellungen gesperrt", dann Schreiben.
        Bandbreite und Linien rasten ein; PSV greift still ein (Trigger, IEPE, Offset, siehe
        :class:`SimulatorKonfiguration`). Nur-lesen-Felder und Generator-Felder ohne
        Anregungsfenster werfen :class:`VerweigertFehler`. Scheitern einzelne Felder (z. B.
        ``InputRange`` am Vibrometerkanal), werden die übrigen trotzdem geschrieben und
        :class:`EinstellungsFehler` meldet die gescheiterten Felder gesammelt.
        """
        self._protokolliere("setze_parameter", dict(parameter))
        self._pruefe_verbunden("setze_parameter")
        self._pruefe_schreiben("setze_parameter")
        self._vielleicht_haengen("setze_parameter")
        plan = self._modell.vorbereiten(
            parameter, anregungsfenster=False, methode="setze_parameter"
        )
        if plan:
            self._pruefe_keine_eigene_messung("setze_parameter")
            self._pruefe_einstellungen_frei("setze_parameter")
        self._modell.anwenden(plan, "setze_parameter")

    def lies_parameter(self, schluessel: Collection[str]) -> Mapping[str, ParameterWert]:
        """Liest die aktuellen (ggf. eingerasteten oder still geänderten) Werte."""
        self._protokolliere("lies_parameter", tuple(schluessel))
        self._pruefe_verbunden("lies_parameter")
        self._vielleicht_haengen("lies_parameter")
        unbekannt = []
        for s in schluessel:
            try:
                EINSTELLUNGSKATALOG.loese(s, self._modell.stufen())
            except ValueError:
                unbekannt.append(s)
        if unbekannt:
            raise GeraeteFehler(
                f"Simulator: unbekannte Parameter {unbekannt}", methode="lies_parameter"
            )
        werte: dict[str, ParameterWert] = {}
        felder: dict[str, str] = {}
        for s in schluessel:
            try:
                werte[s] = cast(ParameterWert, self._modell.lies(s, "lies_parameter"))
            except GeraeteFehler as exc:
                felder[s] = str(exc)
        if felder:  # Fehler je Feld: die lesbaren Werte liefert der Fehler mit
            raise EinstellungsFehler(felder, werte=werte, methode="lies_parameter")
        return werte

    def lies_einstellungsstand(self) -> EinstellungsStand:
        """Liest den vollständigen Einstellungsstand (alle lesbaren Katalogfelder)."""
        self._protokolliere("lies_einstellungsstand")
        self._pruefe_verbunden("lies_einstellungsstand")
        self._vielleicht_haengen("lies_einstellungsstand")
        gruppen = self._modell.gruppen("lies_einstellungsstand")
        generator = gruppen["generator"]
        aktiv, amplitude = generator["aktiv"], generator["amplitude_v"]
        return EinstellungsStand(
            modus=str(self._modell.werte["allgemein.modus"]),
            messpunkte_anzahl=self.konfiguration.punkte_anzahl,
            generator_aktiv=aktiv if isinstance(aktiv, bool) else None,
            generator_amplitude_v=float(amplitude) if isinstance(amplitude, float) else None,
            gruppen=gruppen,
        )

    def lies_abgleich(self) -> AbgleichStand:
        """Liest den Abgleichstatus (Konfiguration bzw. Wechsel durch ``AbgleichBeiLaden``)."""
        self._protokolliere("lies_abgleich")
        self._pruefe_verbunden("lies_abgleich")
        self._vielleicht_haengen("lies_abgleich")
        for e in self._ereignisse(AbgleichNichtLesbar):
            assert isinstance(e, AbgleichNichtLesbar)
            raise GeraeteFehler(e.text, methode="lies_abgleich")
        return self._abgleich

    def lies_aussteuerung(self) -> AussteuerungsLesung:
        """Liest die Aussteuerung (``GetSignalAmplitudes``): Platzhalterpegel nur bei Ausgabe."""
        self._pruefe_anregung("lies_aussteuerung")
        laeuft = self._dauer and self._modell.werte.get("generator.signalausgabe_ein") is True
        pegel = self.konfiguration.aussteuerung_prozent
        return AussteuerungsLesung(pegel_prozent=tuple(float(p) if laeuft else 0.0 for p in pegel))

    def speichere_einstellungen(self, pfad: str) -> None:
        """Legt eine Platzhalter-Einstellungsdatei an (nie überschreiben)."""
        self._protokolliere("speichere_einstellungen", pfad)
        self._pruefe_verbunden("speichere_einstellungen")
        self._pruefe_schreiben("speichere_einstellungen")
        self._vielleicht_haengen("speichere_einstellungen")
        try:
            with open(pfad, "xb") as datei:
                datei.write(SIMULATOR_KENNUNG + b" Einstellungen\n")
        except FileExistsError:
            raise VerweigertFehler(
                f"Simulator: Datei existiert bereits: {pfad}",
                methode="speichere_einstellungen",
                argumente=(pfad,),
            ) from None

    def starte_scan(self, zieldatei: str) -> None:
        """Startet einen Scan und legt die Platzhalterdatei an."""
        self._protokolliere("starte_scan", zieldatei)
        self._pruefe_verbunden("starte_scan")
        if self.betriebsart not in _SCAN_ERLAUBT:
            raise VerweigertFehler(
                f"Simulator: starte_scan in Betriebsart {self.betriebsart} verboten",
                methode="starte_scan",
            )
        if not self._freigabe:
            raise VerweigertFehler("Simulator: keine Messfreigabe", methode="starte_scan")
        if not zieldatei:
            raise VerweigertFehler("Simulator: Zieldatei leer", methode="starte_scan")
        if self.zustand() is not GeraeteZustand.GESTOPPT:
            nicht_bereit = GeraetNichtBereitFehler(
                "Simulator: Gerät nicht bereit (Zustand ≠ gestoppt)", methode="starte_scan"
            )
            nicht_bereit.vor_start = True
            raise nicht_bereit
        if os.path.exists(zieldatei):
            raise VerweigertFehler(
                f"Simulator: Zieldatei existiert bereits: {zieldatei}",
                methode="starte_scan",
                argumente=(zieldatei,),
            )
        self._vielleicht_haengen("starte_scan")
        start_fehler: GeraeteFehler | None = None
        for e in self._ereignisse(StartFehler):
            assert isinstance(e, StartFehler)
            start_fehler = GeraeteFehler(
                e.text, methode="starte_scan", argumente=(zieldatei,), hresult=e.hresult
            )
            start_fehler.vor_start = e.vor_start
            if e.vor_start:
                raise start_fehler
        scan = _Scan(zieldatei=zieldatei, start_s=self._zeit(), vorgang=self._vorgang)
        for e in self._ereignisse(VerzoegerterStart):
            assert isinstance(e, VerzoegerterStart)
            scan.anlauf = e
            scan.start_s += e.nach_s or 0.0
        if start_fehler is not None and scan.anlauf is None:
            scan.anlauf = VerzoegerterStart(vorgang=self._vorgang, nach_s=None)
        if scan.anlauf is None:
            self._lasse_scan_anlaufen(scan)
        self._scan = scan
        if start_fehler is not None:
            raise start_fehler

    def _schreibe_messdatei(self, scan: _Scan) -> None:
        if any(isinstance(e, KeineDatei) and e.vorgang == scan.vorgang for e in self._drehbuch):
            return
        kopf = {
            "vorgang": scan.vorgang,
            "parameter": {k: self._modell.werte[k] for k in _STANDARDWERTE},
        }
        with open(scan.zieldatei, "xb") as datei:
            datei.write(SIMULATOR_KENNUNG + b"\n" + json.dumps(kopf).encode("utf-8"))

    def _lasse_scan_anlaufen(self, scan: _Scan) -> None:
        if not scan.datei_offen:
            self._schreibe_messdatei(scan)
        if self._modell.werte.get("generator.aktiv") is True:
            # ScanEx startet einen in der Einstellung aktiven Generator selbst ([HB] 8-3).
            self._modell.werte["generator.signalausgabe_ein"] = True
            scan.generator_gestartet = True

    def stoppe(self) -> bool:
        """Sendet Stop an den eigenen Scan; ``False`` ohne eigenen aktiven Scan."""
        self._protokolliere("stoppe")
        self._pruefe_verbunden("stoppe")
        self._vielleicht_haengen("stoppe")
        self._aktualisiere_scan()
        scan = self._scan
        if scan is None or scan.gestoppt:
            return False
        scan.stop_gesendet = True
        if scan.anlauf is not None:
            scan.gestoppt = scan.anlauf.stop_verhindert_start
            return True
        wirkt = not any(
            isinstance(e, Haenger) and e.vorgang == scan.vorgang and not e.stop_wirkt
            for e in self._drehbuch
        )
        if wirkt:
            scan.gestoppt = True
            self._generator_nach_scan(scan)
        return True

    # --- Anregung (PL-090 M8, ADR-035) -----------------------------------------------

    def _pruefe_anregung(self, methode: str) -> None:
        """Gemeinsamer Anfang jeder Anregungsmethode: Protokoll, Verbindung, Hänger, Drehbuch."""
        self._protokolliere(methode)
        self._pruefe_verbunden(methode)
        self._vielleicht_haengen(methode)
        for index, e in enumerate(self._drehbuch):
            if (
                isinstance(e, GeneratorFehler)
                and e.vorgang == self._vorgang
                and e.methode == methode
            ):
                bisher = self._gen_fehler_zaehler.get(index, 0)
                if e.haeufigkeit is None or bisher < e.haeufigkeit:
                    self._gen_fehler_zaehler[index] = bisher + 1
                    raise GeraeteFehler(e.text, methode=methode)

    def _verlange_phase(self, phase: str, methode: str) -> None:
        if self._phase != phase:
            raise VerweigertFehler(
                f"Simulator: {methode} nur in Phase {phase.upper()} des Anregungsfensters "
                f"(Phase: {self._phase})",
                methode=methode,
            )

    def oeffne_anregungsfenster(self, amplitude_max_v: float | None) -> None:
        """Öffnet das Fenster (Phase VORBEREITET); ohne Amplitudengrenze verweigert."""
        self._pruefe_anregung("oeffne_anregungsfenster")
        if self.betriebsart not in _SCAN_ERLAUBT:
            raise VerweigertFehler(
                f"Simulator: Anregung in Betriebsart {self.betriebsart} verboten",
                methode="oeffne_anregungsfenster",
            )
        grenze = amplitude_max_v
        if not isinstance(grenze, int | float) or not ist_endliche_zahl(grenze) or grenze <= 0.0:
            raise VerweigertFehler(
                "Simulator: Amplitudengrenze fehlt oder ist ungültig "
                f"({wert_text(amplitude_max_v)}): Anregung gesperrt",
                methode="oeffne_anregungsfenster",
            )
        if grenze > AMPLITUDE_OBERGRENZE_V:
            raise VerweigertFehler(
                f"Simulator: Amplitudengrenze {grenze!r} V überschreitet die feste Obergrenze "
                f"{AMPLITUDE_OBERGRENZE_V:g} V: Anregung gesperrt",
                methode="oeffne_anregungsfenster",
            )
        if self._phase is not None:
            raise VerweigertFehler(
                f"Simulator: Anregungsfenster ist schon offen (Phase {self._phase})",
                methode="oeffne_anregungsfenster",
            )
        self._amplitude_max_v = float(grenze)
        self._ausgabe_bereit = False
        self._phase = "vorbereitet"
        self._modell.anregungsfenster = True

    def schreibe_generator(self, soll: GeneratorSoll) -> None:
        """Schreibt die Parameter (nur VORBEREITET, gestoppt), liest zurück, gibt frei."""
        methode = "schreibe_generator"
        self._pruefe_anregung(methode)
        self._verlange_phase("vorbereitet", methode)
        self._ausgabe_bereit = False
        grenze = self._amplitude_max_v
        assert grenze is not None
        a, o = soll.amplitude_v, soll.offset_v
        if not (math.isfinite(a) and math.isfinite(o)) or a <= 0.0:
            raise VerweigertFehler(
                f"Simulator: Amplitude {a!r} V / Offset {o!r} V ungültig", methode=methode
            )
        if a + abs(o) > grenze:
            raise VerweigertFehler(
                f"Simulator: Amplitude {a!r} V plus |Offset| {abs(o)!r} V überschreitet die "
                f"Grenze {grenze!r} V",
                methode=methode,
            )
        if self.zustand() is not GeraeteZustand.GESTOPPT:
            raise GeraetNichtBereitFehler(
                "Simulator: Gerät nicht bereit (Zustand ≠ gestoppt)", methode=methode
            )
        parameter: dict[str, object] = {"generator.amplitude_v": a, "generator.offset_v": o}
        if soll.einschwingzeit_s is not None:
            parameter["generator.einschwingzeit_s"] = soll.einschwingzeit_s
        if soll.signalform is not None:
            parameter["generator.signalform"] = soll.signalform
        if soll.aktiv is not None:
            parameter["generator.aktiv"] = soll.aktiv
        plan = self._modell.vorbereiten(parameter, anregungsfenster=True, methode=methode)
        self._modell.anwenden(plan, methode)
        lesung = self._lies_generator_modell()
        for schluessel, sollwert, ist in (
            ("generator.amplitude_v", a, lesung.amplitude_v),
            ("generator.offset_v", o, lesung.offset_v),
            ("generator.einschwingzeit_s", soll.einschwingzeit_s, lesung.einschwingzeit_s),
        ):
            if sollwert is None:
                continue
            if ist is None:
                raise GeraeteFehler(f"Simulator: {schluessel} nicht lesbar", methode=methode)
            if not math.isclose(float(sollwert), ist, rel_tol=1e-9, abs_tol=0.0):
                raise AbweichungFehler(schluessel, float(sollwert), ist)
        if soll.signalform is not None and lesung.signalform != soll.signalform:
            raise AbweichungFehler("generator.signalform", soll.signalform, str(lesung.signalform))
        if soll.aktiv is not None and lesung.aktiv is not soll.aktiv:
            raise AbweichungFehler("generator.aktiv", str(soll.aktiv), str(lesung.aktiv))
        assert lesung.amplitude_v is not None and lesung.offset_v is not None
        if lesung.amplitude_v + abs(lesung.offset_v) > grenze:
            raise VerweigertFehler(
                "Simulator: Zurückgelesen überschreitet Amplitude plus |Offset| die Grenze",
                methode=methode,
            )
        self._ausgabe_bereit = True

    def _lies_generator_modell(self) -> GeneratorLesung:
        w = self._modell.werte

        def zahl(schluessel: str) -> float | None:
            wert = w.get(schluessel)
            return (
                float(wert)
                if isinstance(wert, int | float) and not isinstance(wert, bool)
                else None
            )

        def wahrheit(schluessel: str) -> bool | None:
            wert = w.get(schluessel)
            return wert if isinstance(wert, bool) else None

        form = w.get("generator.signalform")
        return GeneratorLesung(
            signalausgabe_ein=wahrheit("generator.signalausgabe_ein"),
            aktiv=wahrheit("generator.aktiv"),
            amplitude_v=zahl("generator.amplitude_v"),
            offset_v=zahl("generator.offset_v"),
            einschwingzeit_s=zahl("generator.einschwingzeit_s"),
            signalform=form if isinstance(form, str) else None,
            anzahl=1,
        )

    def lies_generator(self) -> GeneratorLesung:
        """Liest den Generatorzustand (immer erlaubt)."""
        self._pruefe_anregung("lies_generator")
        return self._lies_generator_modell()

    def schalte_signalausgabe(self, an: bool) -> None:
        """``GeneratorsOn``: Ein nur VORBEREITET mit Freigabe, Aus nur bei offenem Fenster."""
        methode = "schalte_signalausgabe"
        self._pruefe_anregung(methode)
        if not an:
            if self._phase is None:
                raise VerweigertFehler(
                    "Simulator: Abschalten nur im Anregungsfenster (fremde Ausgabe wird nie "
                    "angefasst)",
                    methode=methode,
                )
            if not any(
                isinstance(e, GeneratorBleibtAn) and e.vorgang == self._vorgang
                for e in self._drehbuch
            ):
                self._modell.werte["generator.signalausgabe_ein"] = False
            return
        self._verlange_phase("vorbereitet", methode)
        if not self._ausgabe_bereit:
            raise VerweigertFehler(
                "Simulator: Ausgabe nicht freigegeben (Parameter nicht zurückgelesen)",
                methode=methode,
            )
        self._phase = "ausgabe"  # ab hier ist der Ausgabezustand unklar
        self._modell.werte["generator.signalausgabe_ein"] = True

    def starte_dauermessung(self) -> None:
        """``Start(Continuous)`` in Phase AUSGABE; der Zustand wird davor als gestoppt geprüft."""
        methode = "starte_dauermessung"
        self._pruefe_anregung(methode)
        self._verlange_phase("ausgabe", methode)
        if not self._ausgabe_bereit:
            raise VerweigertFehler("Simulator: Ausgabe nicht freigegeben", methode=methode)
        if self.zustand() is not GeraeteZustand.GESTOPPT:
            raise GeraetNichtBereitFehler(
                "Simulator: Gerät nicht bereit (Zustand ≠ gestoppt)", methode=methode
            )
        if not any(
            isinstance(e, StartOhneWirkung) and e.vorgang == self._vorgang for e in self._drehbuch
        ):
            self._dauer = True

    def stoppe_anregung(self) -> bool:
        """``Stop`` an die eigene Dauermessung; ``False``, wenn keine läuft."""
        self._pruefe_anregung("stoppe_anregung")
        if self._phase is None or not self._dauer:
            return False  # nach StartOhneWirkung geht Stop ins Leere
        if not any(
            isinstance(e, DauerStopWirkungslos) and e.vorgang == self._vorgang
            for e in self._drehbuch
        ):
            self._dauer = False
            if self.konfiguration.stop_schaltet_generator_ab:
                self._modell.werte["generator.signalausgabe_ein"] = False
        return True

    def schliesse_anregungsfenster(self) -> None:
        """Schließt das Fenster; aus AUSGABE nur bei ``GeneratorsOn = False`` und gestoppt."""
        self._pruefe_anregung("schliesse_anregungsfenster")
        if self._phase == "ausgabe":
            an = self._modell.werte.get("generator.signalausgabe_ein")
            if an is not False:
                raise GeraeteFehler(
                    f"Simulator: Signalausgabe nicht als aus bestätigt (GeneratorsOn={an!r}): "
                    "Fenster bleibt offen",
                    methode="schliesse_anregungsfenster",
                )
            if self._dauer:
                raise GeraetNichtBereitFehler(
                    "Simulator: Messung läuft noch: Fenster bleibt offen",
                    methode="schliesse_anregungsfenster",
                )
        self._phase = None
        self._amplitude_max_v = None
        self._ausgabe_bereit = False
        self._modell.anregungsfenster = False

    @property
    def anregung_phase(self) -> str | None:
        """Phase des Anregungsfensters (Testhilfe): ``None``, ``"vorbereitet"``, ``"ausgabe"``."""
        return self._phase

    def fortschritt(self) -> Fortschritt | None:
        """Erledigte Punkte (nur mit ``fortschritt_ereignisse``), sonst ``None``."""
        self._protokolliere("fortschritt")
        self._vielleicht_haengen("fortschritt")
        scan = self._scan
        if not self.konfiguration.fortschritt_ereignisse or scan is None or scan.gestoppt:
            return None
        return Fortschritt(
            punkte_erledigt=self._punkte_erledigt(scan),
            punkte_gesamt=self.konfiguration.punkte_anzahl,
            quelle="ereignisse",
        )

    def hole_meldungen(self) -> tuple[Meldung, ...]:
        """Neue Meldungen seit dem letzten Aufruf."""
        self._protokolliere("hole_meldungen")
        self._vielleicht_haengen("hole_meldungen")
        self._aktualisiere_scan()
        neu = tuple(self._meldungen)
        self._meldungen.clear()
        return neu

    def haengender_aufruf_seit_s(self) -> float | None:
        """Dauer des blockierten Aufrufs in s (thread-sicher), sonst ``None``."""
        with self._sperre:
            if self._haenger_seit_s is None:
                return None
            return max(self._zeit() - self._haenger_seit_s, 0.0)
