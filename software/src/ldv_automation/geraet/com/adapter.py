"""COM-Adapter :class:`PsvComGeraet`: setzt ``Messgeraet`` für die PSV-Software um.

Ablauf und Belege: Plan P2, Abschnitt 3 (V0-M12), Analysebericht I5 Abschnitt 3. Jeder
COM-Zugriff läuft über den Whitelist-Proxy mit der Produktiv-Richtlinie (ADR-007); der
Adapter hält selbst keine rohen COM-Objekte.

Fehlerübersetzung (Vertrag ``Messgeraet``):

* ``PermissionError`` des Proxys (Default deny) → :class:`VerweigertFehler`.
* :class:`~.whitelist.ComFehler` (COM-Ausnahme) → :class:`GeraeteFehler` mit Methode
  (``Typ.Mitglied``), Argumenten, ``hresult`` und ``excepinfo``.

Unbestätigte COM-Annahmen (Montag, Plan P2 Abschnitt 9) sind Konfiguration:

* ``validator_rueckfall_direkt`` (S4): ohne Validator direkt ``FftProperties`` setzen.
* ``lademaske``: Maske für ``Settings.Load``.
* ``start_psv_erlaubt``: ``GetApplication(True, …)`` (nur mit ``--start-psv`` und ``JA``).
* Der Ereignisbetrieb (``--ereignisse``) und ``--fortschritt punktstatus`` sind nicht
  umgesetzt (Streichliste Plan P2, Abschnitt 8): :meth:`PsvComGeraet.fortschritt` liefert
  ``None``, :meth:`PsvComGeraet.hole_meldungen` ein leeres Tupel.
"""

from __future__ import annotations

import enum
import functools
import math
import os.path
import time
from collections.abc import Callable, Collection, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import ParamSpec, TypeVar

from ldv_automation.domaene.einstellungen import GeraeteStufen
from ldv_automation.domaene.parameter import (
    KATALOG,
    Parameterkatalog,
    ParameterWert,
)
from ldv_automation.geraet.com.anregung_zugriff import AnregungsZugriff
from ldv_automation.geraet.com.bindung import ComBindung
from ldv_automation.geraet.com.einstellungen_zugriff import (
    EinstellungsZugriff,
    VibrometerWeg,
    einstellungsfehler,
)
from ldv_automation.geraet.com.konstanten import (
    ACQ_MODE_NAMEN,
    SCAN_ZUSTAENDE,
    AcqMode,
    AcqState,
    ApplicationMode,
    ScanCaps,
    ScanMode,
    lademaske_text,
)
from ldv_automation.geraet.com.richtlinie import (
    ANREGUNG_AUSGABE,
    PROGID_ACQUISITION_INSTANCE,
    STANDARD_LADEMASKE,
    erstelle_richtlinie,
    filter_progid_problem,
    ganzzahl_oder_none,
    pfad_unter,
    signalform_progid_problem,
)
from ldv_automation.geraet.com.whitelist import (
    Aufruf,
    ComFehler,
    ProxyKontext,
    Verweigerung,
    WhitelistProxy,
    com_details,
    oeffne,
)
from ldv_automation.geraet.schnittstelle import (
    Abgleich2D,
    Abgleich3D,
    AbgleichStand,
    AbweichungFehler,
    AussteuerungsLesung,
    EinstellungenGesperrtFehler,
    EinstellungsStand,
    EinstellungsWert,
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
    ist_einstellungen_gesperrt_text,
)

HINWEIS_NICHT_REGISTRIERT = (
    "PSV ist nicht als COM-Server registriert; siehe Release Notes PSV 10.4: "
    "`PSV.exe /regserver` als Administrator bzw. Reparaturinstallation"
)
"""Meldung, wenn der ``Dispatch`` scheitert und die ProgID in der Registry fehlt."""

HINWEIS_DESKTOP_MODUS = (
    # Escapes für die deutschen einfachen Anführungszeichen (Auftragstext, RUF001)
    "PSV läuft vermutlich im Desktop-Modus (Verknüpfung \u201aPSV 10.4 Deutsch\u2018 = "
    "/Acquisition verwenden)"
)
"""Hinweis, wenn die Verbindung keine Erfassungsinstanz liefert (Beobachtung A3/A4)."""

START_ZEITLIMIT_MS = 30000
"""``GetApplication(True, …)``-Zeitlimit in ms (wie Erkundung, I5 Abschnitt 10, P1-5)."""

MAX_KANAELE = 16
"""Obergrenze gelesener Kanäle im Einstellungsstand (Ressourcenschranke)."""

MAX_ABGLEICHE = 16
"""Schutzgrenze: höchstens so viele 3D- bzw. 2D-Abgleiche werden je Sammlung gelesen
(Ressourcenschranke des Adapters, **kein** Gerätewert)."""

_P = ParamSpec("_P")
_R = TypeVar("_R")


class ComBetriebsart(enum.Enum):
    """Betriebsart des Adapters (Plan P2, Abschnitt 6; ``SIMULATOR`` betrifft ihn nicht)."""

    NUR_LESEN = "nur_lesen"
    """Verbinden und Lesen; keine Schreibzugriffe (nur S1 mit ``--start-psv``)."""
    TROCKENLAUF = "trockenlauf"
    """Zusätzlich S2-S5 und S9; kein ``ScanFileName``, ``ScanEx``, ``Stop``."""
    MESSEN = "messen"
    """Voller Ablauf S2-S9 (``ScanEx`` zusätzlich nur mit Messfreigabe)."""


@dataclass(frozen=True, kw_only=True)
class ComKonfiguration:
    """Konfiguration des Adapters (je Rechner bzw. Sitzung).

    Parameters
    ----------
    betriebsart : ComBetriebsart
        Fest für die Lebensdauer des Adapters; Umschalten heißt neu konstruieren.
    messdaten_wurzel : str or None
        Wurzelordner, unter dem Scandateien (``.svd``) und Nachweise (``.set``) liegen
        dürfen. Pflicht für Trockenlauf (S9) und Messen.
    start_psv_erlaubt : bool
        ``--start-psv`` mit getipptem ``JA``; sonst wird PSV nie gestartet.
    start_zeitlimit_ms : int
        Zeitlimit für ``GetApplication(True, …)`` in ms.
    lademaske : int
        ``PTCSettings``-Maske für ``Settings.Load`` (Prüfung in S2).
    validator_rueckfall_direkt : bool
        Schalter S4: ohne ``FftAcqPropertiesValidator`` direkt über ``FftProperties``
        setzen. Standard aus, bis Erkundung E1 das Fehlen des Validators zeigt.
    katalog : Parameterkatalog
        Parameterkatalog (Schlüssel und Bereiche der vier ursprünglichen Schlüssel).
    vibrometer_weg : VibrometerWeg
        Zugriffsweg auf die Vibrometer-Einstellungen (Messbereich, Trackingfilter). Standard
        ``AUS`` (fail-closed): Der Weg ist am Gerät ungeprüft (O15 2.8, M0/V2).
    filter_progids : mapping
        Katalog-Filtertyp (``Lowpass``, ``Highpass``, ``Bandpass``, ``Notch``, ``None``) →
        ProgID des Digitalfilter-Objekts (Präfix ``PolyDigitalFilters.``); am Gerät ungeprüft
        (O15 V4). Fehlt der Typ, ist er nicht schreibbar.
    signalform_progids : mapping
        Signalformname (Katalog ``generator.signalform``) → ProgID des Signalform-Objekts (Präfix
        ``PolyWaveforms.``); am Gerät ungeprüft (O15 V6), kein Standardwert. Fehlt der Name, ist
        die Signalform nicht schreibbar (fail-closed).
    existiert : callable or None
        Existenzprüfung für Pfade (Tests); ``None`` = ``os.path.lexists``.
    uhr : callable
        Monotone Uhr in s.
    """

    betriebsart: ComBetriebsart
    messdaten_wurzel: str | None = None
    start_psv_erlaubt: bool = False
    start_zeitlimit_ms: int = START_ZEITLIMIT_MS
    lademaske: int = STANDARD_LADEMASKE
    validator_rueckfall_direkt: bool = False
    katalog: Parameterkatalog = field(default=KATALOG)
    vibrometer_weg: VibrometerWeg = VibrometerWeg.AUS
    filter_progids: Mapping[str, str] = field(default_factory=dict)
    signalform_progids: Mapping[str, str] = field(default_factory=dict)
    existiert: Callable[[str], bool] | None = None
    uhr: Callable[[], float] = time.monotonic

    def __post_init__(self) -> None:
        for typ, progid in self.filter_progids.items():
            problem = filter_progid_problem(progid)
            if problem is not None:
                raise ValueError(f"filter_progids['{typ}']: {problem}")
        for name, progid in self.signalform_progids.items():
            problem = signalform_progid_problem(progid)
            if problem is not None:
                raise ValueError(f"signalform_progids['{name}']: {problem}")


# Einstellungsstand: (COM-Property, Schlüssel mit Einheit). Einheiten nach I5 2.5.
_FFT_STAND = (
    ("Bandwidth", "bandbreite_hz"),
    ("StartFrequency", "start_frequenz_hz"),
    ("EndFrequency", "end_frequenz_hz"),
    ("Lines", "linien"),
    ("Overlap", "ueberlappung_prozent"),
    ("SampleFrequency", "abtastfrequenz_hz"),
    ("SampleResolution", "aufloesung_hz"),
    ("SampleTime", "messzeit_s"),
)
_MITTELUNG_STAND = (("Type", "typ"), ("Count", "anzahl"))
_ALLGEMEIN_STAND = (
    ("AutoRemeasure", "auto_nachmessen"),
    ("AutoRemeasureAutoRange", "auto_nachmessen_bereich"),
    ("SaveTimeDataForScan", "zeitdaten_speichern"),
    ("PrincipalComponentAnalysis", "pca"),
)
_TRIGGER_STAND = (
    ("Source", "quelle"),
    ("Edge", "flanke"),
    ("Level", "pegel_prozent"),
    ("PreTrigger", "vortrigger_prozent"),
    ("PhaseFromRef", "phase_aus_referenz"),
    ("AnalogSourceChannel", "analog_quellkanal"),
)
_SE_STAND = (("Mode", "modus"), ("SpeckleTracking", "speckle_tracking"))
_KANAL_STAND = (
    ("Name", "name"),
    ("Active", "aktiv"),
    ("Reference", "referenz"),
    ("Quantity", "groesse"),
    ("Unit", "einheit"),
    ("InputRange", "eingangsbereich_v"),
    ("Calibration", "kalibrierfaktor_si_je_v"),
    ("DirectionOfVibration", "schwingrichtung"),
    ("WindowFunction", "fensterfunktion"),
    ("SignalDelay", "signalverzoegerung_s"),
)
_HARDWARE = (
    ("AcqBoardName", "erfassungskarte"),
    ("AcqBoardFirmwareVersion", "erfassungskarte_firmware"),
    ("FrontEnd", "frontend"),
    ("FrontEndFirmwareVersion", "frontend_firmware"),
    ("GeneratorName", "generator"),
    ("ScanHeadType", "scankopf_typ"),
    ("SensorHeadNames", "sensorkoepfe"),
    ("SensorHeadSerialNumbers", "sensorkopf_seriennummern"),
    ("SensorHeadVersions", "sensorkopf_versionen"),
)


def _einstellungswert(wert: object) -> EinstellungsWert:
    """COM-Wert → JSON-fähiger Wert (float64; Tupel als Text)."""
    if wert is None or isinstance(wert, bool | int | str):
        return wert
    if isinstance(wert, float):
        return float(wert)
    return repr(wert)


def _als_ganzzahl(wert: object, pfad: str) -> int:
    zahl = ganzzahl_oder_none(wert)  # gleiche Regel wie S7 (ganzzahliger float zulässig)
    if zahl is not None:
        return zahl
    raise GeraeteFehler(f"{pfad}: Ganzzahl erwartet, erhalten {wert!r}", methode=pfad)


def _als_float(wert: object, pfad: str) -> float:
    if isinstance(wert, int | float) and not isinstance(wert, bool):
        return float(wert)
    raise GeraeteFehler(f"{pfad}: Zahl erwartet, erhalten {wert!r}", methode=pfad)


def _stufen_aus_roh(roh: object, pfad: str) -> tuple[float, ...]:
    """Wandelt ``AvailableBandwidths`` strikt in ``tuple[float, ...]`` (Hz).

    Raises
    ------
    GeraeteFehler
        Wenn ``roh`` kein Tupel bzw. keine Liste endlicher Zahlen > 0 oder leer ist
        (fail-closed, keine Ersatzliste).
    """
    if not isinstance(roh, tuple | list) or not roh:
        raise GeraeteFehler(f"{pfad}: nichtleere Liste erwartet, erhalten {roh!r}", methode=pfad)
    stufen: list[float] = []
    for element in roh:
        zahl = _als_float(element, pfad)
        if not math.isfinite(zahl) or zahl <= 0.0:
            raise GeraeteFehler(
                f"{pfad}: endliche Bandbreite > 0 erwartet, erhalten {element!r}", methode=pfad
            )
        stufen.append(zahl)
    return tuple(stufen)


def _lies_toleriert(lesen: Callable[[], object]) -> tuple[object, str | None]:
    """Führt einen lesenden Zugriff aus; COM- und Whitelist-Fehler werden zum Grund-Text.

    Ein hängender Aufruf (:class:`~ldv_automation.geraet.schnittstelle.ZeitlimitFehler`)
    wird bewusst **nicht** gefangen.
    """
    try:
        return lesen(), None
    except ComFehler as exc:
        return None, f"COM-Fehler beim Lesen: {exc.text}"
    except PermissionError as exc:
        return None, f"nicht freigegeben: {exc}"


def _bool_oder_grund(wert: object, grund: str | None) -> tuple[bool | None, str | None]:
    if grund is not None:
        return None, grund
    if isinstance(wert, bool):
        return wert, None
    return None, f"Wert {wert!r} ist kein Wahrheitswert"


def _float_oder_grund(wert: object, grund: str | None) -> tuple[float | None, str | None]:
    """Endliche Zahl (ohne ``bool``) als ``float`` (float64-Wandlung an der Adaptergrenze)."""
    if grund is not None:
        return None, grund
    if isinstance(wert, int | float) and not isinstance(wert, bool) and math.isfinite(wert):
        return float(wert), None
    return None, f"Wert {wert!r} nicht verwendbar (keine endliche Zahl)"


def _nur_float(wert: object) -> float | None:
    return wert if isinstance(wert, float) else None


def _gleicher_pfad(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


@contextmanager
def _uebersetze(methode: str) -> Iterator[None]:
    """Übersetzt Proxy- und COM-Ausnahmen in die Fehler der Geräteschnittstelle."""
    try:
        yield
    except GeraeteFehler:
        raise
    except PermissionError as exc:
        raise VerweigertFehler(str(exc), methode=methode) from exc
    except ComFehler as exc:
        # Gesperrte Einstellungen (belegter PSV-Text) bekommen einen eigenen Typ; Unterklasse von
        # GeraetNichtBereitFehler, bestehende except-Zweige greifen weiter.
        gesperrt = ist_einstellungen_gesperrt_text(exc.text) or ist_einstellungen_gesperrt_text(
            exc.excepinfo
        )
        fehlertyp = EinstellungenGesperrtFehler if gesperrt else GeraeteFehler
        raise fehlertyp(
            exc.text,
            methode=exc.pfad,
            argumente=exc.argumente,
            hresult=exc.hresult,
            excepinfo=exc.excepinfo,
        ) from exc


def _geraeteaufruf(fn: Callable[_P, _R]) -> Callable[_P, _R]:
    @functools.wraps(fn)
    def huelle(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        with _uebersetze(fn.__name__):
            return fn(*args, **kwargs)

    return huelle


class PsvComGeraet:
    """``Messgeraet`` über COM (pywin32, Late Binding, Polling).

    Parameters
    ----------
    bindung : ComBindung
        COM-Laufzeit (:class:`~.pywin32_bindung.Pywin32Bindung` bzw. Attrappe in Tests).
    konfiguration : ComKonfiguration
        Betriebsart, Wurzelordner, Schalter für unbestätigte COM-Annahmen.

    Notes
    -----
    Alle Methoden außer :meth:`haengender_aufruf_seit_s`, :meth:`aufrufe`,
    :meth:`verweigerungen`, :meth:`aufrufe_anzahl` und :meth:`verweigerungen_text` sind nur
    aus dem Geräte-Thread aufzurufen (ADR-008).
    """

    def __init__(self, bindung: ComBindung, konfiguration: ComKonfiguration) -> None:
        self._bindung = bindung
        self._konf = konfiguration
        art = konfiguration.betriebsart
        self._kontext = ProxyKontext(
            start_erlaubt=konfiguration.start_psv_erlaubt,
            schreiben_erlaubt=art in (ComBetriebsart.TROCKENLAUF, ComBetriebsart.MESSEN),
            messen_erlaubt=art is ComBetriebsart.MESSEN,
            direkt_setzen_erlaubt=konfiguration.validator_rueckfall_direkt,
            messdaten_wurzel=konfiguration.messdaten_wurzel,
            existiert=konfiguration.existiert,
            uhr=konfiguration.uhr,
        )
        self._app: WhitelistProxy | None = None
        self._acq: WhitelistProxy | None = None
        self._info: GeraeteInfo | None = None
        self._thread_initialisiert = False
        self._psv_prozesse: tuple[str, ...] | None = None
        self._richtlinie = erstelle_richtlinie(
            konfiguration.katalog,
            tuple(konfiguration.filter_progids.values()),
            tuple(konfiguration.signalform_progids.values()),
        )
        self._anregung = AnregungsZugriff(
            kontext=self._kontext,
            richtlinie=self._richtlinie,
            dispatch=lambda progid: self._bindung.dispatch(progid),
            signalform_progids=konfiguration.signalform_progids,
        )
        self._zugriff = EinstellungsZugriff(
            katalog=konfiguration.katalog,
            vibrometer_weg=konfiguration.vibrometer_weg,
            filter_progids=konfiguration.filter_progids,
            dispatch=lambda progid: self._bindung.dispatch(progid),
            richtlinie=self._richtlinie,
            kontext=self._kontext,
            validator_rueckfall_direkt=konfiguration.validator_rueckfall_direkt,
            max_kanaele=MAX_KANAELE,
        )

    # --- Zusatz für Sitzung und Protokoll ------------------------------------------------

    @property
    def betriebsart(self) -> ComBetriebsart:
        """Betriebsart (fest seit der Konstruktion)."""
        return self._konf.betriebsart

    @property
    def lademaske(self) -> int:
        """``PTCSettings``-Maske, mit der :meth:`lade_einstellungen` lädt (Protokoll)."""
        return self._konf.lademaske

    @property
    def psv_prozesse(self) -> tuple[str, ...] | None:
        """Abbildnamen der PSV-Treffer der letzten Prozessprüfung (``None``: nicht lesbar).

        Annahme [ungeprüft]: Nur PSV selbst enthält „psv“ (siehe
        :data:`~.bindung.PSV_PROZESS_KENNUNG`); Erkundung Stufe 0 prüft das.
        """
        return self._psv_prozesse

    def _bindungsaufruf(self, methode: str, fn: Callable[[], _R]) -> _R:
        """Ruft die COM-Laufzeit außerhalb des Proxys auf (Wächter, Fehlerübersetzung)."""
        with self._kontext.ueberwache():
            try:
                return fn()
            except Exception as exc:  # roh: ImportError, com_error, OSError ...
                hresult, excepinfo, text = com_details(exc)
                raise GeraeteFehler(
                    f"{methode}: {text}", methode=methode, hresult=hresult, excepinfo=excepinfo
                ) from exc

    def aufrufe(self) -> tuple[Aufruf, ...]:
        """Aufrufprotokoll aller weitergereichten COM-Zugriffe (thread-sicher)."""
        return self._kontext.aufrufe()

    def verweigerungen(self) -> tuple[Verweigerung, ...]:
        """Alle verweigerten Zugriffsversuche (thread-sicher; am Gerät erwartet: leer)."""
        return self._kontext.verweigerungen()

    def aufrufe_anzahl(self) -> int:
        """Anzahl der weitergereichten COM-Zugriffe (thread-sicher; Diagnose der Sitzung)."""
        return self._kontext.anzahl_aufrufe()

    def verweigerungen_text(self) -> tuple[str, ...]:
        """Verweigerte Zugriffe als Text ``Pfad (op): Grund`` (thread-sicher; Diagnose T1)."""
        return tuple(f"{v.pfad} ({v.op}): {v.grund}" for v in self._kontext.verweigerungen())

    # --- interne Helfer ------------------------------------------------------------------

    def _verbunden(self) -> tuple[WhitelistProxy, WhitelistProxy, GeraeteInfo]:
        if self._app is None or self._acq is None or self._info is None:
            raise GeraeteFehler("Nicht mit PSV verbunden (zuerst verbinde())")
        return self._app, self._acq, self._info

    def _verlange_schreiben(self, methode: str) -> None:
        _, _, info = self._verbunden()
        if not self._kontext.schreiben_erlaubt:
            raise VerweigertFehler(
                f"Betriebsart {self.betriebsart.value} erlaubt keine Schreibzugriffe",
                methode=methode,
            )
        if not info.meldungen_unterdrueckt:
            raise VerweigertFehler(
                "SuppressMessagesForAutomation ist False: Schreib- und Messbetrieb gesperrt; "
                "in PSV aktivieren",
                methode=methode,
            )
        if not info.erfassungsmodus:
            raise VerweigertFehler("PSV ist nicht im Erfassungsmodus", methode=methode)

    def _lies_zustand_roh(self) -> AcqState:
        _, acq, _ = self._verbunden()
        wert = acq.State
        try:
            return AcqState(_als_ganzzahl(wert, "Acquisition.State"))
        except ValueError:
            raise GeraeteFehler(
                f"Unbekannter Acquisition.State {wert!r}", methode="Acquisition.State"
            ) from None

    def _verlange_gestoppt(self, methode: str) -> None:
        zustand = self._lies_zustand_roh()
        if zustand is not AcqState.STOPPED:
            raise GeraetNichtBereitFehler(
                f"PSV ist nicht bereit (State {zustand.name}); fremde Messung wird nicht angefasst",
                methode=methode,
            )

    def _eigenschaften(self) -> WhitelistProxy:
        _, acq, _ = self._verbunden()
        props: WhitelistProxy | None = acq.ActiveProperties
        if props is None:
            raise GeraeteFehler("ActiveProperties nicht verfügbar", methode="ActiveProperties")
        return props

    def _gruppe(self, props: WhitelistProxy, gruppe: str) -> WhitelistProxy:
        name, has = {
            "fft": ("FftProperties", "HasFftProperties"),
            "mittelung": ("AverageProperties", "HasAverageProperties"),
        }[gruppe]
        if getattr(props, has) is not True:
            raise GeraeteFehler(
                f"Einstellungsgruppe {name} im aktiven Modus nicht vorhanden",
                methode=f"AcquisitionProperties.{has}",
            )
        obj: WhitelistProxy | None = getattr(props, name)
        if obj is None:
            raise GeraeteFehler(f"{name} nicht verfügbar", methode=f"AcquisitionProperties.{name}")
        return obj

    # --- Messgeraet ----------------------------------------------------------------------

    @_geraeteaufruf
    def verbinde(self) -> GeraeteInfo:
        """V0/V1: Prozessprüfung, ``Dispatch``, ``GetApplication``, Version, Modus, Zustand.

        Raises
        ------
        GeraeteFehler
            Wenn PSV nicht läuft (ohne ``--start-psv``) oder die Verbindung scheitert. Meldet
            die Prozessprüfung kein PSV (oder ist sie nicht lesbar), gibt es **keinen**
            ``Dispatch`` (COM könnte PSV als ``LocalServer32`` sonst selbst starten).
        """
        if self._app is not None:
            return self._verbunden()[2]
        start_erlaubt = self._konf.start_psv_erlaubt
        treffer = self._bindungsaufruf("psv_prozesse", self._bindung.psv_prozesse)
        self._psv_prozesse = treffer
        if not treffer and not start_erlaubt:
            grund = "nicht ermittelbar" if treffer is None else "kein PSV-Prozess gefunden"
            raise GeraeteFehler(
                f"Prozessprüfung: {grund}. PSV im Erfassungsmodus starten (Start durch dieses "
                "Programm nur mit --start-psv)",
                methode="verbinde",
            )
        if not self._thread_initialisiert:
            self._bindungsaufruf("initialisiere_thread", self._bindung.initialisiere_thread)
            self._thread_initialisiert = True
        try:
            inst = oeffne(
                PROGID_ACQUISITION_INSTANCE, self._bindung.dispatch, self._richtlinie, self._kontext
            )
        except ComFehler as exc:
            if self._progid_registriert(PROGID_ACQUISITION_INSTANCE) is False:
                raise GeraeteFehler(
                    f"{HINWEIS_NICHT_REGISTRIERT} ({exc.text})",
                    methode=exc.pfad,
                    argumente=exc.argumente,
                    hresult=exc.hresult,
                    excepinfo=exc.excepinfo,
                ) from exc
            raise
        laeuft_com = inst.IsRunning is True
        if laeuft_com:
            app: WhitelistProxy | None = inst.GetApplication(False)
        elif start_erlaubt:
            app = inst.GetApplication(True, self._konf.start_zeitlimit_ms)
        else:
            raise GeraeteFehler(
                "PSV läuft nicht (IsRunning=False); Start nur mit --start-psv",
                methode="AcquisitionInstance.IsRunning",
            )
        if app is None:
            raise GeraeteFehler("GetApplication lieferte keine Anwendung", methode="GetApplication")
        version = app.Version
        modus = app.Mode
        unterdrueckt = app.SuppressMessagesForAutomation is True
        try:
            acq: WhitelistProxy | None = app.Acquisition
        except ComFehler as exc:
            # Originalmeldung bleibt erhalten; der Desktop-Modus-Hinweis ist nur ein Verdacht.
            raise GeraeteFehler(
                f"{exc.text}. Möglicherweise (Verdacht, ungeprüft): {HINWEIS_DESKTOP_MODUS}",
                methode=exc.pfad,
                argumente=exc.argumente,
                hresult=exc.hresult,
                excepinfo=exc.excepinfo,
            ) from exc
        if acq is None:
            raise GeraeteFehler(
                f"Acquisition nicht verfügbar. {HINWEIS_DESKTOP_MODUS}",
                methode="Application.Acquisition",
            )
        self._app, self._acq = app, acq
        self._info = GeraeteInfo(
            psv_version=str(version),
            erfassungsmodus=modus == ApplicationMode.ACQUISITION and not isinstance(modus, bool),
            meldungen_unterdrueckt=unterdrueckt,
            zustand=GeraeteZustand.GESTOPPT,
        )
        try:
            zustand = self.zustand()
            hardware = self._lies_hardware(acq)
            stufen, stufen_fehler = self._lies_bandbreiten_stufen()
        except BaseException:
            self._app = self._acq = self._info = None
            raise
        self._info = GeraeteInfo(
            psv_version=str(version),
            erfassungsmodus=self._info.erfassungsmodus,
            meldungen_unterdrueckt=unterdrueckt,
            zustand=zustand,
            hardware={**hardware, "psv_prozesse": ", ".join(treffer or ())},
            lademaske=lademaske_text(self._konf.lademaske),
            bandbreiten_stufen_hz=stufen,
            bandbreiten_stufen_fehler=stufen_fehler,
        )
        return self._info

    def _lies_bandbreiten_stufen(self) -> tuple[tuple[float, ...] | None, str]:
        """Liest ``AvailableBandwidths`` beim Verbinden; Fehler werden zum Grund-Text.

        Ein hängender Aufruf (``ZeitlimitFehler``) wird nicht gefangen.
        """
        try:
            fft = self._gruppe(self._eigenschaften(), "fft")
            if not fft.existiert("FftAcqPropertiesValidator"):
                return None, "FftAcqPropertiesValidator nicht vorhanden (keine Stufenliste)"
            validator: WhitelistProxy | None = fft.FftAcqPropertiesValidator
            if validator is None:
                return None, "FftAcqPropertiesValidator lieferte kein Objekt"
            return _stufen_aus_roh(
                validator.AvailableBandwidths, "FftValidator.AvailableBandwidths"
            ), ""
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as exc:
            return None, exc.text
        except ComFehler as exc:
            return None, f"COM-Fehler beim Lesen: {exc.text}"

    def _progid_registriert(self, progid: str) -> bool | None:
        """Registry-Prüfung der ProgID (nur lesend, über die Bindung)."""
        try:
            return self._bindungsaufruf(
                "progid_registriert", lambda: self._bindung.progid_registriert(progid)
            )
        except GeraeteFehler:
            return None  # die Zusatzprüfung darf den eigentlichen Fehler nicht überdecken

    def _lies_hardware(self, acq: WhitelistProxy) -> dict[str, str]:
        ergebnis: dict[str, str] = {}
        infos: WhitelistProxy | None = acq.Infos
        if infos is None or infos.HasHardware is not True:
            ergebnis["hinweis"] = "Infos.Hardware nicht verfügbar"
            return ergebnis
        hw: WhitelistProxy = infos.Hardware
        fehlend: list[str] = []
        for com_name, schluessel in _HARDWARE:
            try:
                wert = getattr(hw, com_name)
            except ComFehler:
                fehlend.append(com_name)
                continue
            ergebnis[schluessel] = wert if isinstance(wert, str) else repr(wert)
        if fehlend:
            ergebnis["nicht_lesbar"] = ", ".join(fehlend)
        return ergebnis

    def trenne(self) -> None:
        """Gibt alle Proxys frei (idempotent). PSV bleibt offen; es wird nichts gestoppt.

        Raises
        ------
        GeraeteFehler
            Wenn ``CoUninitialize`` scheitert (die Verbindung ist dann trotzdem getrennt).
        """
        self._app = self._acq = self._info = None
        self._kontext.messfreigabe = False
        self._kontext.eigene_messung_aktiv = False
        self._kontext.scan_anlauf_ziel = None
        self._anregung.setze_zurueck()
        if self._thread_initialisiert:
            self._thread_initialisiert = False
            self._bindungsaufruf("beende_thread", self._bindung.beende_thread)

    @_geraeteaufruf
    def zustand(self) -> GeraeteZustand:
        """Liest ``Acquisition.State`` (vergröbert). Beendet ggf. das Flag „eigene Messung“.

        Das Flag endet nach einem ``ScanEx`` erst, wenn ein Scan-Zustand gelesen wurde (M5) oder die
        Steuerung das Scanende bestätigt (:meth:`bestaetige_scanende`): Kehrt ``ScanEx`` sofort
        zurück und meldet PSV noch ``Stopped``, muss der danach anlaufende Scan gestoppt werden
        können. Ob PSV sich so verhält, ist unbekannt.
        """
        zustand, geklaert = self._lies_zustand_und_anlauf()
        if zustand is not AcqState.STOPPED:
            self._kontext.start_offen = False
        if zustand is AcqState.STOPPED:
            if geklaert and self._kontext.anregung_phase != ANREGUNG_AUSGABE:
                # In Phase AUSGABE bleibt das Flag: Ein verzögert anlaufendes ``Start`` muss
                # noch gestoppt werden können (Stop braucht „eigene Messung“).
                self._kontext.eigene_messung_aktiv = False
            return GeraeteZustand.GESTOPPT
        if zustand in SCAN_ZUSTAENDE:
            return GeraeteZustand.SCANNT
        return GeraeteZustand.BESCHAEFTIGT

    def _lies_zustand_und_anlauf(self) -> tuple[AcqState, bool]:
        """Zustand und ob **kein** Scanstart offen ist (ein Scan-Zustand wurde gelesen).

        Eine vorhandene Messdatei genügt hier nicht: PSV könnte sie schon beim Start anlegen. Ob
        sie fertig ist, beurteilt die Steuerung (:meth:`bestaetige_scanende`).
        """
        zustand = self._lies_zustand_roh()
        if self._kontext.scan_anlauf_ziel is not None and zustand not in SCAN_ZUSTAENDE:
            return zustand, False
        self._kontext.scan_anlauf_ziel = None
        return zustand, True

    @_geraeteaufruf
    def bestaetige_scanende(self) -> bool:
        """Gibt das Stop-Recht zurück, wenn ``State == Stopped`` ist (M5, Steuerung).

        Returns
        -------
        bool
            ``False``: Das Gerät ist nicht gestoppt; das Recht am eigenen Scan bleibt bestehen.
        """
        if self._lies_zustand_roh() is not AcqState.STOPPED:
            return False
        self._kontext.scan_anlauf_ziel = None
        if self._kontext.anregung_phase != ANREGUNG_AUSGABE:
            self._kontext.eigene_messung_aktiv = False
        return True

    def setze_messfreigabe(self, freigegeben: bool) -> None:
        """Setzt bzw. entzieht die Messfreigabe des Durchgangs (M7).

        Raises
        ------
        VerweigertFehler
            Beim Setzen außerhalb der Betriebsart ``MESSEN``. Entziehen geht immer.
        """
        if freigegeben and not self._kontext.messen_erlaubt:
            raise VerweigertFehler(
                f"Messfreigabe in Betriebsart {self.betriebsart.value} nicht möglich",
                methode="setze_messfreigabe",
            )
        self._kontext.messfreigabe = bool(freigegeben)

    @_geraeteaufruf
    def lade_einstellungen(self, pfad: str) -> None:
        """M2/M3: ``State == Stopped`` prüfen, dann ``Settings.Load(pfad, lademaske)``."""
        self._verlange_schreiben("lade_einstellungen")
        self._verlange_gestoppt("lade_einstellungen")
        app, _, _ = self._verbunden()
        settings: WhitelistProxy = app.Settings
        settings.Load(pfad, self._konf.lademaske)

    @_geraeteaufruf
    def setze_parameter(self, parameter: Mapping[str, ParameterWert]) -> None:
        """R-090: schreibt Messeinstellungen aus dem Einstellungskatalog (nicht atomar).

        Ablauf: Vorprüfung ohne Gerätezugriff (Schlüssel, Typ, Bereich, Enum), dann Schreiben in
        Abhängigkeitsreihenfolge (FFT gemeinsam über den
        Validator, Rückfall S4 per Schalter). Ein Fehler an einem Feld hält die übrigen nicht an;
        gemeldet wird gesammelt. Zurückgelesen wird über :meth:`lies_parameter` (PSV kann Werte
        still ändern).

        Pflicht des Aufrufers (M4): unmittelbar vor dem Setzen ``Acquisition.State == Stopped``
        lesen. Dieser Adapter liest den Zustand hier nicht (Aufruffolge der Altschlüssel); die
        Richtlinie sperrt nur Schreibzugriffe während einer eigenen Messung
        (``eigene_messung_aktiv``) und meldet das als ``VerweigertFehler``. Whitelist-
        Verweigerungen werden nie in den ``EinstellungsFehler`` eingereiht.

        Raises
        ------
        GeraeteFehler
            Unbekannter Schlüssel oder Wert außerhalb des Katalogs (nichts geschrieben).
        VerweigertFehler
            In der Betriebsart ``NUR_LESEN`` sowie bei Anzeige- und Generatorfeldern.
        EinstellungsFehler
            Wenn mindestens ein Feld beim Schreiben scheiterte (``gesetzt`` nennt die übrigen).
        """
        self._verlange_schreiben("setze_parameter")
        auftraege = self._zugriff.pruefe_vorab(parameter, "setze_parameter")
        if not auftraege:
            return
        # Kein Zustandsabruf hier: die Aufruffolge der vier ursprünglichen Schlüssel bleibt
        # unverändert (A5). Der Ablauf (Steuerung) schreibt nur im Zustand GESTOPPT.
        _, acq, _ = self._verbunden()
        props = self._eigenschaften()
        gesetzt, fehler = self._zugriff.setze(props, acq, auftraege)
        if fehler:
            ziele = {k: (auftraege[k].spec, auftraege[k].kanal) for k in gesetzt}
            ist, _ = self._zugriff.lies(props, acq, ziele)
            raise einstellungsfehler(fehler, gesetzt=gesetzt, werte=ist)

    @_geraeteaufruf
    def lies_parameter(self, schluessel: Collection[str]) -> Mapping[str, ParameterWert]:
        """R-090: liest Einstellungen des Katalogs zurück (Enum als Name, sonst Zahl/Text).

        Alle lesbaren Felder werden gelesen; scheitern einzelne, wird am Ende ein
        :class:`~ldv_automation.geraet.schnittstelle.EinstellungsFehler` mit den gelesenen
        Werten in ``werte`` gemeldet.
        """
        self._verbunden()
        ziele = self._zugriff.loese_alle(schluessel, "lies_parameter")
        if not ziele:
            return {}
        _, acq, _ = self._verbunden()
        props = self._eigenschaften()
        werte, fehler = self._zugriff.lies(props, acq, ziele)
        if fehler:
            raise einstellungsfehler(fehler, werte=werte)
        return werte

    @_geraeteaufruf
    def lies_geraetestufen(self) -> GeraeteStufen:
        """Listen und Anzahlen des Geräts (Bandbreiten, Linien, Messbereiche, Kanäle).

        Nicht lesbare Listen bleiben ``None`` (Prüfung gegen sie scheitert dann
        fail-closed). Linien, Messbereiche und Trackingfilter gelten für den aktuellen Stand.
        """
        _, acq, _ = self._verbunden()
        return self._zugriff.lies_stufen(self._eigenschaften(), acq)

    @_geraeteaufruf
    def lies_einstellungsstand(self) -> EinstellungsStand:
        """M5: vollständiger Einstellungsstand, nur lesend (Generator nur gelesen).

        Nicht lesbare Einzelwerte stehen als ``None`` mit Begleitschlüssel
        ``<schluessel>__fehler`` (Fehlertext) in der Gruppe, nie still weggelassen.
        """
        _, acq, _ = self._verbunden()
        modus_roh = acq.Mode
        try:
            modus = ACQ_MODE_NAMEN[AcqMode(_als_ganzzahl(modus_roh, "Acquisition.Mode"))]
        except ValueError:
            modus = f"unbekannt({modus_roh!r})"
        generator_an = acq.GeneratorsOn
        props = self._eigenschaften()
        gruppen: dict[str, dict[str, EinstellungsWert]] = {}
        for gruppe, has, name, felder in (
            ("fft", "HasFftProperties", "FftProperties", _FFT_STAND),
            ("mittelung", "HasAverageProperties", "AverageProperties", _MITTELUNG_STAND),
            ("allgemein", "HasGeneralProperties", "GeneralProperties", _ALLGEMEIN_STAND),
            ("trigger", "HasTriggerProperties", "TriggerProperties", _TRIGGER_STAND),
            ("se", "HasSignalEnhancementProperties", "SignalEnhancementProperties", _SE_STAND),
        ):
            if getattr(props, has) is True:
                gruppen[gruppe] = self._lies_felder(getattr(props, name), felder)
        if props.HasChannelsProperties is True:
            gruppen["kanaele"] = self._lies_kanaele(props.ChannelsProperties)
        generator_aktiv: bool | None = None
        amplitude_v: float | None = None
        if props.HasGeneratorsProperties is True:
            generator = self._lies_generator(props.GeneratorsProperties)
            gruppen["generator"] = generator
            aktiv = generator.get("aktiv")
            generator_aktiv = aktiv if isinstance(aktiv, bool) else None
            amp = generator.get("amplitude_v")
            amplitude_v = float(amp) if isinstance(amp, int | float) else None
        if isinstance(generator_an, bool):
            gruppen.setdefault("generator", {})["generatoren_an"] = generator_an
            generator_aktiv = generator_an or bool(generator_aktiv)
        infos: WhitelistProxy | None = acq.Infos
        punkte: int | None = None
        if infos is not None and infos.HasMeasPoints is True:
            punkte = _als_ganzzahl(infos.MeasPoints.Count, "MeasPoints.Count")
        return EinstellungsStand(
            modus=modus,
            messpunkte_anzahl=punkte,
            generator_aktiv=generator_aktiv,
            generator_amplitude_v=amplitude_v,
            gruppen=gruppen,
        )

    @staticmethod
    def _lies_felder(
        obj: WhitelistProxy, felder: tuple[tuple[str, str], ...]
    ) -> dict[str, EinstellungsWert]:
        werte: dict[str, EinstellungsWert] = {}
        for com_name, schluessel in felder:
            try:
                werte[schluessel] = _einstellungswert(getattr(obj, com_name))
            except ComFehler as exc:
                werte[schluessel] = None
                werte[f"{schluessel}__fehler"] = exc.text
        return werte

    def _lies_kanaele(self, kanaele: WhitelistProxy) -> dict[str, EinstellungsWert]:
        werte: dict[str, EinstellungsWert] = {}
        anzahl = _als_ganzzahl(kanaele.Count, "ChannelsProperties.Count")
        werte["anzahl"] = anzahl
        for nr in range(1, min(anzahl, MAX_KANAELE) + 1):  # Polytec-Index 1-basiert
            kanal: WhitelistProxy | None = kanaele.Item(nr)
            if kanal is None:
                werte[f"k{nr - 1}__fehler"] = "Item lieferte nichts"
                continue
            for schluessel, wert in self._lies_felder(kanal, _KANAL_STAND).items():
                werte[f"k{nr - 1}.{schluessel}"] = wert  # intern 0-basiert
        if anzahl > MAX_KANAELE:
            werte["hinweis"] = f"nur die ersten {MAX_KANAELE} Kanäle gelesen"
        return werte

    def _lies_generator(self, generatoren: WhitelistProxy) -> dict[str, EinstellungsWert]:
        anzahl = _als_ganzzahl(generatoren.Count, "GeneratorsProperties.Count")
        werte: dict[str, EinstellungsWert] = {"anzahl": anzahl}
        if anzahl < 1:
            return werte
        gen: WhitelistProxy | None = generatoren.Item(1)
        if gen is None:
            werte["__fehler"] = "Item(1) lieferte nichts"
            return werte
        werte.update(self._lies_felder(gen, (("Active", "aktiv"), ("Amplitude", "amplitude_v"))))
        if werte["aktiv"] is True:  # nur dann nötig (Startdialog: Amplitude und Offset)
            werte.update(self._lies_felder(gen, (("Offset", "offset_v"),)))
        try:
            form: WhitelistProxy | None = gen.Waveform
            werte["signalform_typ"] = None if form is None else _einstellungswert(form.Type)
        except ComFehler as exc:
            werte["signalform_typ"] = None
            werte["signalform_typ__fehler"] = exc.text
        return werte

    @_geraeteaufruf
    def lies_abgleich(self) -> AbgleichStand:
        """R-003a: Abgleichstatus (``Infos.Alignments``), nur lesend, feldweise tolerant.

        Jeder Wert wird einzeln gelesen; ein COM-Fehler bei einem Feld macht nur dieses
        Feld zu ``None`` (Grund in ``nicht_lesbar``). Die Polytec-Indizes sind 1-basiert
        (Annahme, am Gerät unbestätigt, I5 P2-12); der Index im Ergebnis ist 0-basiert.
        Pro Sammlung werden höchstens :data:`MAX_ABGLEICHE` Einträge gelesen.
        """
        _, acq, _ = self._verbunden()
        pauschal: dict[str, str] = {}
        infos, grund = _lies_toleriert(lambda: acq.Infos)
        if infos is None:
            pauschal["Infos"] = grund or "Infos nicht verfügbar"
            return AbgleichStand(nicht_lesbar=pauschal)
        assert isinstance(infos, WhitelistProxy)
        vorhanden, grund = _lies_toleriert(lambda: infos.HasAlignments)
        if vorhanden is not True:
            pauschal["Infos.HasAlignments"] = grund or f"Infos.HasAlignments ist {vorhanden!r}"
            return AbgleichStand(nicht_lesbar=pauschal)
        alignments, grund = _lies_toleriert(lambda: infos.Alignments)
        if alignments is None:
            pauschal["Infos.Alignments"] = grund or "Infos.Alignments lieferte nichts"
            return AbgleichStand(nicht_lesbar=pauschal)
        assert isinstance(alignments, WhitelistProxy)
        hinweise: list[str] = []
        eintraege_3d, anzahl_3d = self._lies_sammlung(
            alignments, "Alignments3D", self._lies_3d, pauschal, hinweise
        )
        eintraege_2d, anzahl_2d = self._lies_sammlung(
            alignments, "Alignments2D", self._lies_2d, pauschal, hinweise
        )
        return AbgleichStand(
            abgleich_3d=tuple(e for e in eintraege_3d if isinstance(e, Abgleich3D)),
            abgleich_2d=tuple(e for e in eintraege_2d if isinstance(e, Abgleich2D)),
            anzahl_3d=anzahl_3d,
            anzahl_2d=anzahl_2d,
            nicht_lesbar=pauschal,
            hinweis="; ".join(hinweise),
        )

    @staticmethod
    def _lies_sammlung(
        alignments: WhitelistProxy,
        name: str,
        lies_eintrag: Callable[[int, WhitelistProxy | None, str | None], Abgleich3D | Abgleich2D],
        pauschal: dict[str, str],
        hinweise: list[str],
    ) -> tuple[list[Abgleich3D | Abgleich2D], int | None]:
        sammlung, grund = _lies_toleriert(lambda: getattr(alignments, name))
        if sammlung is None:
            pauschal[f"Alignments.{name}"] = grund or f"{name} lieferte nichts"
            return [], None
        assert isinstance(sammlung, WhitelistProxy)
        roh, grund = _lies_toleriert(lambda: sammlung.Count)
        anzahl = ganzzahl_oder_none(roh) if grund is None else None
        if anzahl is None or anzahl < 0:
            pauschal[f"{name}.Count"] = grund or f"Count {roh!r} nicht verwendbar"
            return [], None
        eintraege: list[Abgleich3D | Abgleich2D] = []
        for nr in range(1, min(anzahl, MAX_ABGLEICHE) + 1):  # Polytec-Index 1-basiert
            item, item_grund = _lies_toleriert(functools.partial(sammlung.Item, nr))
            eintraege.append(
                lies_eintrag(nr - 1, item if isinstance(item, WhitelistProxy) else None, item_grund)
            )
        if anzahl > MAX_ABGLEICHE:
            hinweise.append(f"{name}: nur die ersten {MAX_ABGLEICHE} von {anzahl} gelesen")
        return eintraege, anzahl

    @staticmethod
    def _lies_3d(index: int, obj: WhitelistProxy | None, grund: str | None) -> Abgleich3D:
        felder = (
            ("gueltig", "Valid"),
            ("qualitaet_ist_m", "CurrentQuality"),
            ("qualitaet_soll_m", "TargetQuality"),
            ("positionsunsicherheit_m", "PositionUncertainty"),
            ("winkelunsicherheit_rad", "AngleUncertainty"),
        )
        werte, nicht_lesbar = PsvComGeraet._lies_abgleichfelder(
            obj, grund, felder, bool_felder={"gueltig"}
        )
        return Abgleich3D(
            index=index,
            gueltig=werte["gueltig"] if isinstance(werte["gueltig"], bool) else None,
            qualitaet_ist_m=_nur_float(werte["qualitaet_ist_m"]),
            qualitaet_soll_m=_nur_float(werte["qualitaet_soll_m"]),
            positionsunsicherheit_m=_nur_float(werte["positionsunsicherheit_m"]),
            winkelunsicherheit_rad=_nur_float(werte["winkelunsicherheit_rad"]),
            nicht_lesbar=nicht_lesbar,
        )

    @staticmethod
    def _lies_2d(index: int, obj: WhitelistProxy | None, grund: str | None) -> Abgleich2D:
        felder = (("gueltig", "Valid"), ("scankopfabstand_m", "ScanHeadDistance"))
        werte, nicht_lesbar = PsvComGeraet._lies_abgleichfelder(
            obj, grund, felder, bool_felder={"gueltig"}
        )
        return Abgleich2D(
            index=index,
            gueltig=werte["gueltig"] if isinstance(werte["gueltig"], bool) else None,
            scankopfabstand_m=_nur_float(werte["scankopfabstand_m"]),
            nicht_lesbar=nicht_lesbar,
        )

    @staticmethod
    def _lies_abgleichfelder(
        obj: WhitelistProxy | None,
        item_grund: str | None,
        felder: tuple[tuple[str, str], ...],
        *,
        bool_felder: set[str],
    ) -> tuple[dict[str, bool | float | None], dict[str, str]]:
        werte: dict[str, bool | float | None] = {}
        nicht_lesbar: dict[str, str] = {}
        for schluessel, com_name in felder:
            if obj is None:
                werte[schluessel] = None
                nicht_lesbar[schluessel] = item_grund or "Item lieferte nichts"
                continue
            roh, grund = _lies_toleriert(functools.partial(getattr, obj, com_name))
            wert: bool | float | None
            if schluessel in bool_felder:
                wert, grund = _bool_oder_grund(roh, grund)
            else:
                wert, grund = _float_oder_grund(roh, grund)
            werte[schluessel] = wert
            if grund is not None:
                nicht_lesbar[schluessel] = grund
        return werte, nicht_lesbar

    @_geraeteaufruf
    def speichere_einstellungen(self, pfad: str) -> None:
        """M6 (S9): ``Settings.Save`` als Nachweis; nie überschreiben."""
        self._verlange_schreiben("speichere_einstellungen")
        existiert = self._kontext.existiert
        if existiert(pfad):
            raise VerweigertFehler(
                f"Datei existiert bereits (nie überschreiben): {pfad}",
                methode="speichere_einstellungen",
            )
        app, _, _ = self._verbunden()
        settings: WhitelistProxy = app.Settings
        settings.Save(pfad)

    def starte_scan(self, zieldatei: str) -> None:
        """M7/M8: Freigabe, ``State``, ``ScanFileName`` setzen und zurücklesen, ``ScanEx``.

        Endet ``ScanEx`` selbst mit einem Fehler oder einer Unterbrechung, kann der Scan trotzdem
        angenommen sein: Der Anlauf gilt dann als offen, das Stop-Recht bleibt (M5). Fehler, bei
        denen ``ScanEx`` nicht aufgerufen wurde, tragen ``vor_start = True``.

        Raises
        ------
        VerweigertFehler
            Betriebsart nicht ``MESSEN``, keine Messfreigabe, Ziel vorhanden oder nicht unter
            der Messdaten-Wurzel.
        GeraetNichtBereitFehler
            ``State != Stopped``.
        AbweichungFehler
            Zurückgelesener ``ScanFileName`` weicht ab (kein ``ScanEx``).
        """
        methode = "starte_scan"
        try:
            with _uebersetze(methode):
                acq = self._bereite_scan_vor(zieldatei, methode)
        except GeraeteFehler as exc:
            exc.vor_start = True
            raise
        # Vor dem Aufruf: Ob ``ScanEx`` blockiert oder trotz Fehler annimmt, ist unbekannt (M5)
        self._kontext.scan_anlauf_ziel = zieldatei
        try:
            with _uebersetze(methode):
                acq.ScanEx(int(ScanMode.ALL), int(ScanCaps.NONE))
        except VerweigertFehler as exc:  # Richtlinie lehnte ab: nichts wurde gesendet
            self._kontext.scan_anlauf_ziel = None
            exc.vor_start = True
            raise

    def _bereite_scan_vor(self, zieldatei: str, methode: str) -> WhitelistProxy:
        """Alles vor ``ScanEx`` (M7); liefert ``Acquisition`` mit frisch gelesenem ``Stopped``."""
        if not self._kontext.messen_erlaubt:
            raise VerweigertFehler(
                f"Betriebsart {self.betriebsart.value} erlaubt keinen Scan", methode=methode
            )
        self._verlange_schreiben(methode)
        if not self._kontext.messfreigabe:
            raise VerweigertFehler("Keine Messfreigabe für diesen Durchgang", methode=methode)
        wurzel = self._konf.messdaten_wurzel
        if wurzel is None or not pfad_unter(zieldatei, wurzel):
            raise VerweigertFehler(
                f"Zieldatei liegt nicht unter dem Messdaten-Wurzelordner: {zieldatei}",
                methode=methode,
            )
        if self._kontext.existiert(zieldatei):
            raise VerweigertFehler(
                f"Zieldatei existiert bereits (nie überschreiben): {zieldatei}", methode=methode
            )
        self._verlange_gestoppt(methode)
        _, acq, _ = self._verbunden()
        acq.ScanFileName = zieldatei
        ist = acq.ScanFileName
        if not isinstance(ist, str) or not _gleicher_pfad(ist, zieldatei):
            raise AbweichungFehler("Acquisition.ScanFileName", zieldatei, str(ist))
        self._verlange_gestoppt(methode)  # unmittelbar vor ScanEx (S7)
        return acq

    @_geraeteaufruf
    def stoppe(self) -> bool:
        """M10: sendet ``Stop`` an den eigenen Scan; blockiert nicht.

        Returns
        -------
        bool
            ``True``, wenn ``Stop`` gesendet wurde; ``False`` (No-op), wenn kein eigener
            Scan (mehr) aktiv ist. ``Stop`` wird dann nicht angefragt.

        Notes
        -----
        Vor der Entscheidung wird ``Acquisition.State`` frisch gelesen (der eigene Scan kann
        seit dem letzten Polling von selbst geendet haben). Ist der Zustand ``Stopped`` oder
        keiner der Scan-Zustände (dann läuft eine andere, fremde Aktivität), wird das Flag
        „eigene Messung“ gelöscht und ``False`` geliefert.

        Ausnahme (M5): Ist nach ``ScanEx`` nicht nachgewiesen, dass der Scan gelaufen ist, wird
        ``Stop`` auch bei ``Stopped`` gesendet, und das Flag bleibt für einen weiteren ``Stop``
        bestehen. Bei fremder Aktivität wird auch dann nichts gesendet.
        """
        if not self._kontext.eigene_messung_aktiv or not self._kontext.messen_erlaubt:
            return False
        _, acq, _ = self._verbunden()
        zustand, geklaert = self._lies_zustand_und_anlauf()
        if geklaert and zustand not in SCAN_ZUSTAENDE:
            self._kontext.eigene_messung_aktiv = False
            return False
        if not geklaert and zustand is not AcqState.STOPPED:
            return False  # fremde Aktivität; das Recht bleibt für den eigenen Scan bestehen
        acq.Stop()
        return True

    # --- Anregung (PL-090 M8, ADR-035) -------------------------------------------------

    @_geraeteaufruf
    def oeffne_anregungsfenster(self, amplitude_max_v: float | None) -> None:
        """Öffnet das Anregungsfenster (Phase VORBEREITET); ohne Amplitudengrenze verweigert."""
        self._verbunden()
        self._verlange_schreiben("oeffne_anregungsfenster")
        self._anregung.oeffne(amplitude_max_v)

    @_geraeteaufruf
    def schreibe_generator(self, soll: GeneratorSoll) -> None:
        """Schreibt Amplitude, Offset, ggf. Einschwingzeit und Signalform; liest zurück.

        Raises
        ------
        VerweigertFehler
            Außerhalb der Phase VORBEREITET, über der Grenze oder bei ungültigen Werten.
        AbweichungFehler
            Wenn ein zurückgelesener Wert vom Soll abweicht (keine Ausgabefreigabe).
        """
        self._verbunden()
        self._anregung.schreibe(soll, self._eigenschaften(), self._verlange_gestoppt)

    @_geraeteaufruf
    def lies_generator(self) -> GeneratorLesung:
        """Liest ``GeneratorsOn`` und den Generator 1 feldweise tolerant (ohne Wirkung)."""
        _, acq, _ = self._verbunden()
        return self._anregung.lies_generator_props(self._eigenschaften(), acq)

    @_geraeteaufruf
    def schalte_signalausgabe(self, an: bool) -> None:
        """``GeneratorsOn`` setzen (Ein nur VORBEREITET mit Freigabe, Aus im Fenster)."""
        _, acq, _ = self._verbunden()
        self._anregung.schalte(acq, an)

    @_geraeteaufruf
    def starte_dauermessung(self) -> None:
        """``Start(Continuous)`` in Phase AUSGABE; Zustand gestoppt unmittelbar davor."""
        _, acq, _ = self._verbunden()
        self._anregung.starte(acq, self._verlange_gestoppt)

    @_geraeteaufruf
    def stoppe_anregung(self) -> bool:
        """``Stop`` an die eigene Dauermessung; ``False``, wenn keine läuft."""
        _, acq, _ = self._verbunden()
        return self._anregung.stoppe(acq, self._lies_zustand_roh)

    @_geraeteaufruf
    def lies_aussteuerung(self) -> AussteuerungsLesung:
        """Liest ``GetSignalAmplitudes(())`` (alle Kanäle, Prozent vom Maximalpegel), nur lesend.

        Einheit und Kanalreihenfolge laut Polytec-Dokumentation, am Gerät unbestätigt (O15 5.2);
        nicht verwendbare Werte stehen als ``None`` mit Grund, ein COM-Fehler ist ein Fehler.
        """
        _, acq, _ = self._verbunden()
        roh = acq.GetSignalAmplitudes(())
        if not isinstance(roh, tuple | list):
            raise GeraeteFehler(
                f"GetSignalAmplitudes lieferte {type(roh).__name__} statt einer Folge",
                methode="lies_aussteuerung",
            )
        pegel: list[float | None] = []
        grund: dict[str, str] = {}
        for i, wert in enumerate(roh, start=1):
            if isinstance(wert, int | float) and not isinstance(wert, bool) and math.isfinite(wert):
                pegel.append(float(wert))
            else:
                pegel.append(None)
                grund[str(i)] = f"Wert {wert!r} nicht verwendbar (keine endliche Zahl)"
        return AussteuerungsLesung(pegel_prozent=tuple(pegel), nicht_lesbar=grund)

    @_geraeteaufruf
    def schliesse_anregungsfenster(self) -> None:
        """Schließt das Fenster; aus AUSGABE nur bei bestätigtem ``GeneratorsOn = False``."""
        _, acq, _ = self._verbunden()
        self._anregung.schliesse(acq, self._lies_zustand_roh)

    def fortschritt(self) -> Fortschritt | None:
        """Ohne Ereignisbetrieb nicht ermittelbar: ``None`` (Zeitschätzung in der Steuerung)."""
        return None

    def hole_meldungen(self) -> tuple[Meldung, ...]:
        """Ohne Ereignisbetrieb leer (Meldungen stehen in der Messdatei, I5 5.1)."""
        return ()

    def haengender_aufruf_seit_s(self) -> float | None:
        """Dauer des laufenden COM-Zugriffs in s (thread-sicher, Wächter)."""
        return self._kontext.haengender_aufruf_seit_s()
