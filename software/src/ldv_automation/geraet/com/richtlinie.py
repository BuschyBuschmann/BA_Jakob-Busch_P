"""Produktiv-Richtlinie des COM-Adapters (Plan P2, Abschnitt 3.3; ADR-007).

Lesende Freigaben haben keine Wirkung auf das Gerät. Dazu gehört der Abgleichstatus
(R-003a, ADR-007 Nachtrag): ``Infos.HasAlignments``, ``Infos.Alignments`` und darunter nur
``Count`` sowie ``Item`` (1-basierter Index) der Sammlungen ``Alignments3D``/``Alignments2D``
und die Properties von ``Alignment3D``/``Alignment2D`` (Gültigkeit, Qualitäten,
Unsicherheiten, Scankopfabstand). Dafür gibt es **keine** neue S-Nummer und **keine**
Schreibfreigabe; ``Alignment3D.Calculate`` und alle anderen Methoden bleiben im
:data:`NIE_KATALOG`. Jede **schreibende** Operation steht
einzeln mit Nummer (S1-S9), Begründung und Prüfung in dieser Datei; jede hat einen eigenen
Test (``tests/geraet_com/test_geraet_com_richtlinie.py``).

Für R-090 (PL-090 M2, Messeinstellungen ohne Generator) kommen S11-S17 hinzu (Tabelle
:data:`_SCHREIBTABELLE`): Allgemein, Kanäle, Trigger, SE, Überlappung im Validator, Vibrometer
(nur Messbereich und Trackingfilter) und neu erzeugte Digitalfilter-Objekte (nur als Wert von
``Channel.DigitalFilter``). Zu **jedem** Schreibrecht gibt es das Leserecht derselben Property
(KONVENTIONEN, Test ``test_konvention_kein_schreibrecht_ohne_leserecht``). Die Wertprüfung auf
COM-Ebene leitet Typ, Enum-Werte und Grenzen aus dem Einstellungskatalog ab. **Nicht**
freigegeben bleiben (außerhalb des Anregungsfensters): alle Generator-Felder, ``GeneratorsOn``,
``Start``, Laser/Messpunkte, Fensterparameter, ``Unit``, ``SignalDelay`` und alle
Service-Mitglieder (siehe :data:`NIE_KATALOG`).

Für die Anregung (PL-090 M8, ADR-035) kommen S18-S21 hinzu: Generator-Parameter, ``GeneratorsOn``
und ``Start(Continuous)`` sind **nur im Anregungsfenster** schreib- bzw. aufrufbar (Kontext:
``anregung_phase``, ``amplitude_max_v``, ``ausgabe_bereit``), nie im Leerlauf und nie bei laufender
Ausgabe (dann nur noch ``GeneratorsOn = False``). Ohne Amplitudengrenze (Pflichtangabe
ohne Standardwert) ist jede dieser Operationen gesperrt (fail-closed). Laser, Messpunkt-Setzen und
Service bleiben im :data:`NIE_KATALOG` (S-41: Punkt und Laser stellt der Nutzer in PSV selbst ein).

S10 (Antwort auf ``MessageOccurred``) ist **nicht** freigegeben: Der Ereignisbetrieb
(``--ereignisse``) ist laut Streichliste (Plan P2, Abschnitt 8) das erste entfallende
Experiment und in U3 nicht umgesetzt.

:data:`NIE_KATALOG` ist ein **Testkatalog** (kein Schutzmechanismus): Jeder Eintrag muss
vom Proxy verweigert werden; der Schutz selbst ist Default deny.
"""

from __future__ import annotations

import math
import os.path
from collections.abc import Callable, Collection
from dataclasses import replace
from types import ModuleType
from typing import Any, TypeGuard

from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG
from ldv_automation.domaene.parameter import AMPLITUDE_OBERGRENZE_V, KATALOG, Parameterkatalog
from ldv_automation.geraet.com.konstanten import (
    AcqStartMode,
    AcqState,
    AverageType,
    ScanCaps,
    ScanMode,
    SettingsMask,
    VibFilterType,
    VibQuantityType,
)
from ldv_automation.geraet.com.whitelist import (
    Mitglied,
    ProxyKontext,
    Richtlinie,
    Schreibrecht,
    WhitelistProxy,
)

PROGID_ACQUISITION_INSTANCE = "PSV.AcquisitionInstance"

PROGID_PRAEFIX_DIGITALFILTER = "PolyDigitalFilters."
"""Präfix der ProgIDs der Digitalfilter-Objekte (Typbibliothek ``POLYDIGITALFILTERSLib``).

Die vollständigen ProgIDs sind am Gerät **ungeprüft** (O15 Abschnitt 2.3, M0/V4): Sie sind
Konfiguration (``ComKonfiguration.filter_progids``); die Richtlinie lässt nur ProgIDs mit
diesem Präfix zu."""

ERLAUBTE_LADEBITS = (
    SettingsMask.ACQUISITION
    | SettingsMask.ALIGNMENT
    | SettingsMask.APS
    | SettingsMask.ALIGNMENT_2D
    | SettingsMask.ALIGNMENT_3D
)
"""Alle Bits der freigegebenen Gruppen (siehe :data:`LADEGRUPPEN`)."""

LADEGRUPPEN: tuple[SettingsMask, ...] = (
    SettingsMask.ACQUISITION,
    SettingsMask.ALIGNMENT,
    SettingsMask.APS,
    SettingsMask.ALIGNMENT_2D,
    SettingsMask.ALIGNMENT_3D,
)
"""Freigegebene ``PTCSettings``-Gruppen; eine Lademaske ist eine Vereinigung ganzer Gruppen
(``APS`` = 312 nur vollständig, keine Teilbits wie 8 oder 256). Ohne ``Camera`` (könnte
Optik bewegen, [Einschätzung]) und ohne ``Windows`` (Plan P2, S2, offene Frage Lademaske)."""

STANDARD_LADEMASKE = int(ERLAUBTE_LADEBITS)
"""Vorgabe: Acquisition, APS, Alignment, 2D- und 3D-Abgleich (Annahme Plan P2, 10)."""

MITTELUNG_MIN = 3
MITTELUNG_MAX = 10000
"""Bereich von ``AverageProperties.Count`` nach [BEM] (Untergrenze am Gerät offen)."""


# --- Hilfsprüfungen ------------------------------------------------------------------------


def _ist_int(wert: object) -> TypeGuard[int]:
    return isinstance(wert, int) and not isinstance(wert, bool)


def ganzzahl_oder_none(wert: object) -> int | None:
    """``int`` bzw. ganzzahliger ``float`` als ``int``; sonst (auch ``bool``) ``None``.

    COM kann Ganzzahlen als Double liefern; Adapter und S7 behandeln das gleich.
    """
    if isinstance(wert, bool):
        return None
    if isinstance(wert, int):
        return wert
    if isinstance(wert, float) and wert.is_integer():
        return int(wert)
    return None


def _ist_float(wert: object) -> bool:
    return isinstance(wert, float) and math.isfinite(wert)


def pfad_absolut(pfad: str, pfadmodul: ModuleType = os.path) -> bool:
    r"""Prüft, ob ``pfad`` absolut ist; unter Windows (``ntpath``) mit Laufwerk oder UNC.

    ``ntpath.isabs(r"\daten\x.svd")`` ist unter Python 3.11 ``True``, obwohl der Pfad vom
    aktuellen Laufwerk abhängt. Solche Pfade werden deshalb abgelehnt.
    """
    if not pfadmodul.isabs(pfad):
        return False
    if pfadmodul.__name__ == "ntpath":
        return bool(pfadmodul.splitdrive(pfad)[0])
    return True


def _normiert(pfad: str, pfadmodul: ModuleType) -> str:
    return str(pfadmodul.normcase(pfadmodul.realpath(pfad)))


def pfad_unter(pfad: str, wurzel: str, pfadmodul: ModuleType = os.path) -> bool:
    """Prüft, ob ``pfad`` (normalisiert, Links aufgelöst) echt unter ``wurzel`` liegt.

    Beide müssen absolut sein (siehe :func:`pfad_absolut`), sonst ``False``.
    """
    if not (pfad_absolut(pfad, pfadmodul) and pfad_absolut(wurzel, pfadmodul)):
        return False
    p, w = _normiert(pfad, pfadmodul), _normiert(wurzel, pfadmodul)
    try:
        return p != w and pfadmodul.commonpath([p, w]) == w
    except ValueError:  # z. B. verschiedene Laufwerke unter Windows
        return False


def _pfadtext(wert: object) -> str | None:
    if not isinstance(wert, str) or not wert or "\x00" in wert:
        return "erwartet einen nicht leeren Pfad (str)"
    if not pfad_absolut(wert):
        return "erwartet einen absoluten Pfad (unter Windows mit Laufwerk oder UNC)"
    return None


def _neue_datei_unter_wurzel(wert: object, kontext: ProxyKontext, endung: str) -> str | None:
    problem = _pfadtext(wert)
    if problem is not None:
        return problem
    assert isinstance(wert, str)
    if not wert.lower().endswith(endung):
        return f"Endung {endung} erwartet"
    if kontext.messdaten_wurzel is None:
        return "kein Messdaten-Wurzelordner konfiguriert"
    if not pfad_absolut(kontext.messdaten_wurzel):
        return "Messdaten-Wurzelordner ist kein absoluter Pfad mit Laufwerk"
    if not pfad_unter(wert, kontext.messdaten_wurzel):
        return "Pfad liegt nicht unter dem Messdaten-Wurzelordner"
    if kontext.existiert(wert):
        return "Datei existiert bereits (nie überschreiben)"
    return None


# --- S1: GetApplication ------------------------------------------------------------------


def pruefe_get_application(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S1: ``GetApplication(vbCreate[, timeout_ms])``; ``True`` nur mit ``--start-psv``."""
    if not 1 <= len(args) <= 2 or not isinstance(args[0], bool):
        return "erwartet (vbCreate: bool[, lTimeOut_ms: int])"
    if len(args) == 2 and not (_ist_int(args[1]) and args[1] > 0):
        return "lTimeOut_ms muss int > 0 sein"
    if args[0] and not kontext.start_erlaubt:
        return "Start von PSV (vbCreate=True) ist nicht freigegeben (--start-psv)"
    return None


# --- S2: Settings.Load -------------------------------------------------------------------


def pruefe_settings_load(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S2: ``Settings.Load(pfad, maske)``; ``.set``, existiert, Maske aus der Freigabe."""
    if not kontext.schreiben_erlaubt:
        return "Betriebsart erlaubt keine Schreibzugriffe"
    if len(args) != 2:
        return "erwartet (pfad: str, maske: int)"
    pfad, maske = args
    problem = _pfadtext(pfad)
    if problem is not None:
        return problem
    if not pfad.lower().endswith(".set"):
        return "nur Einstellungsdateien (.set)"
    if not kontext.existiert(pfad):
        return "Einstellungsdatei existiert nicht"
    if not lademaske_freigegeben(maske):
        return f"Lademaske {maske!r} nicht freigegeben (nur ganze Gruppen aus LADEGRUPPEN)"
    return None


def lademaske_freigegeben(maske: object) -> bool:
    """Prüft, ob ``maske`` eine nicht leere Vereinigung ganzer :data:`LADEGRUPPEN` ist."""
    if not _ist_int(maske) or maske <= 0:
        return False
    rest = maske
    for gruppe in LADEGRUPPEN:
        if maske & gruppe == gruppe:
            rest &= ~int(gruppe)
    return rest == 0


# --- S3/S4: FFT-Parameter ----------------------------------------------------------------


def _pruefe_katalog(
    katalog: Parameterkatalog, schluessel: str, wert: object, typ_ok: bool
) -> str | None:
    if not typ_ok:
        return f"falscher Typ {type(wert).__name__} für {schluessel}"
    try:
        katalog.spec(schluessel).pruefe(wert)
    except ValueError as exc:
        return str(exc)
    return None


def _schreiben(kontext: ProxyKontext) -> str | None:
    """Gemeinsame Vorbedingung der Einstellungs-Schreibrechte (S3-S5, S11-S17).

    Läuft eine eigene Messung (``eigene_messung_aktiv``), wird nichts verstellt. Das ist eine
    reine Kontextprüfung ohne COM-Zugriff.
    """
    if not kontext.schreiben_erlaubt:
        return "Betriebsart erlaubt keine Schreibzugriffe"
    if kontext.eigene_messung_aktiv:
        return "eigene Messung aktiv: Einstellungen werden während der Messung nicht verändert"
    return None


WertPruefung = Callable[[object, ProxyKontext], "str | None"]


def bandbreiten_pruefung(katalog: Parameterkatalog) -> WertPruefung:
    """S3: ``Bandwidth`` (float, Bereich aus ``katalog``)."""

    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        return _schreiben(kontext) or _pruefe_katalog(
            katalog, "fft.bandbreite_hz", wert, _ist_float(wert)
        )

    return pruefe


def _frequenz_pruefung(schluessel: str) -> WertPruefung:
    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        if (grund := _schreiben(kontext)) is not None:
            return grund
        if not isinstance(wert, float) or not math.isfinite(wert):
            return f"{schluessel}: endlicher float erwartet, erhalten {wert!r}"
        if wert < 0.0:
            return f"{schluessel}: Wert >= 0 erwartet, erhalten {wert!r}"
        return None

    return pruefe


def frequenzbereich_pruefung() -> tuple[WertPruefung, WertPruefung]:
    """S3: ``StartFrequency`` und ``EndFrequency`` (float, endlich, >= 0; Hz).

    Die Obergrenze ergibt sich aus PSV (Validator); der Adapter setzt Von = 0 und
    Bis = Bandbreite.
    """
    return _frequenz_pruefung("StartFrequency"), _frequenz_pruefung("EndFrequency")


def linien_pruefung(katalog: Parameterkatalog) -> WertPruefung:
    """S3: ``Lines`` (int, Bereich aus ``katalog``)."""

    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        return _schreiben(kontext) or _pruefe_katalog(katalog, "fft.linien", wert, _ist_int(wert))

    return pruefe


def pruefe_validator_uebernahme(wert: object, kontext: ProxyKontext) -> str | None:
    """S3: ``FftProperties.FftAcqPropertiesValidator = v`` nur mit eigenem Validator-Proxy."""
    if (grund := _schreiben(kontext)) is not None:
        return grund
    if not (isinstance(wert, WhitelistProxy) and wert.typ == "FftValidator"):
        return "erwartet ein FftValidator-Objekt (über den Proxy gelesen)"
    return None


def _direkt(kontext: ProxyKontext) -> str | None:
    if not kontext.direkt_setzen_erlaubt:
        return "Rückfall S4 (direkte FFT-Properties) ist nicht eingeschaltet"
    return None


def nur_mit_rueckfall(pruefung: WertPruefung) -> WertPruefung:
    """S4: direkte ``FftProperties``-Zuweisung nur mit Rückfall-Schalter."""

    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        return _direkt(kontext) or pruefung(wert, kontext)

    return pruefe


# --- S5: Mittelung -----------------------------------------------------------------------


def pruefe_mittelungstyp(wert: object, kontext: ProxyKontext) -> str | None:
    """S5: ``AverageProperties.Type`` aus ``PTCAverageType``."""
    if (grund := _schreiben(kontext)) is not None:
        return grund
    if not _ist_int(wert) or wert not in {int(t) for t in AverageType}:
        return f"Mittelungsart {wert!r} nicht in PTCAverageType"
    return None


def pruefe_mittelungsanzahl(wert: object, kontext: ProxyKontext) -> str | None:
    """S5: ``AverageProperties.Count`` 3…10000 ([BEM])."""
    if (grund := _schreiben(kontext)) is not None:
        return grund
    if not _ist_int(wert) or not MITTELUNG_MIN <= wert <= MITTELUNG_MAX:
        return f"Mittelungsanzahl {wert!r} außerhalb {MITTELUNG_MIN}…{MITTELUNG_MAX}"
    return None


# --- S6-S8: Messen -----------------------------------------------------------------------


def _messen(kontext: ProxyKontext) -> str | None:
    if not kontext.messen_erlaubt:
        return "Betriebsart erlaubt keine Messung"
    if not kontext.messfreigabe:
        return "keine Messfreigabe für diesen Durchgang"
    return None


def pruefe_scan_dateiname(wert: object, kontext: ProxyKontext) -> str | None:
    """S6: ``ScanFileName``: Messfreigabe, unter der Wurzel, existiert nicht, ``.svd``."""
    return _messen(kontext) or _neue_datei_unter_wurzel(wert, kontext, ".svd")


def pruefe_scan_ex(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S7: ``ScanEx(ptcScanAll, ptcScanCapsNone)``; State == Stopped unmittelbar davor."""
    problem = _messen(kontext)
    if problem is not None:
        return problem
    if (
        len(args) != 2
        or not all(_ist_int(a) for a in args)
        or args[0] != ScanMode.ALL
        or args[1] != ScanCaps.NONE
    ):
        return "nur ScanEx(ptcScanAll=0, ptcScanCapsNone=0) freigegeben"
    letzter = kontext.letzter_aufruf
    if (
        letzter is None
        or letzter[:2] != ("Acquisition.State", "get")
        or ganzzahl_oder_none(letzter[2]) != AcqState.STOPPED
    ):
        return "Acquisition.State == Stopped wurde nicht unmittelbar davor geprüft"
    return None


def _merke_eigene_messung(kontext: ProxyKontext) -> None:
    # Vor dem Aufruf gesetzt: Scheitert ScanEx mit Ausnahme, kann der Scan trotzdem laufen;
    # Stop gilt dann einem von uns angestoßenen Scan.
    kontext.eigene_messung_aktiv = True


def pruefe_stop(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S8: ``Stop()`` nur, wenn diese Sitzung den Scan oder die Anregung gestartet hat.

    ``Start(Continuous)`` (S20) setzt wie ``ScanEx`` das Flag „eigene Messung“; ein Stop der
    eigenen Anregung ist damit ohne Änderung dieser Prüfung möglich.
    """
    if not kontext.messen_erlaubt:
        return "Betriebsart erlaubt keine Messung"
    if args:
        return "keine Argumente erlaubt"
    if not kontext.eigene_messung_aktiv:
        return "keine eigene Messung aktiv (fremde Messung wird nie gestoppt)"
    return None


# --- S9: Settings.Save -------------------------------------------------------------------


def pruefe_settings_save(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S9: ``Settings.Save(pfad)``: unter der Wurzel, existiert nicht, ``.set``."""
    if not kontext.schreiben_erlaubt:
        return "Betriebsart erlaubt keine Schreibzugriffe"
    if len(args) != 1:
        return "erwartet (pfad: str)"
    return _neue_datei_unter_wurzel(args[0], kontext, ".set")


# --- S11-S17: Messeinstellungen (R-090, PL-090 M2) ----------------------------------------


def _com_pruefung(vorlage: str) -> WertPruefung:
    """Wertprüfung auf COM-Ebene zum Katalogeintrag ``vorlage`` (Typ, Enum-Werte, Grenzen).

    Enums werden hier als COM-Ganzzahl geprüft (Umrechnung Name → Wert macht der Adapter).
    Gerätelisten (Stufen) prüft der Adapter; die Richtlinie prüft nur Typ und Grenzen.
    """
    spec = replace(EINSTELLUNGSKATALOG.vorlage(vorlage), stufen_quelle=None)
    com_werte = frozenset(w.com_wert for w in spec.werte)

    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        if (grund := _schreiben(kontext)) is not None:
            return grund
        if spec.typ == "bool":
            typ_ok = isinstance(wert, bool)
        elif spec.typ == "enum":
            typ_ok = _ist_int(wert) and wert in com_werte
        elif spec.typ == "int":
            typ_ok = _ist_int(wert)
        elif spec.typ == "float":
            typ_ok = _ist_float(wert)
        elif spec.typ == "text":
            typ_ok = isinstance(wert, str) and wert.isprintable()
        else:
            typ_ok = False
        if not typ_ok:
            return f"{vorlage}: unzulässiger Wert {wert!r} ({type(wert).__name__})"
        if spec.typ in ("int", "float", "text"):
            try:
                spec.pruefe(wert)
            except ValueError as exc:
                return str(exc)
        return None

    return pruefe


def pruefe_digitalfilter_objekt(wert: object, kontext: ProxyKontext) -> str | None:
    """S12: ``Channel.DigitalFilter = obj`` nur mit einem neu erzeugten Filter-Proxy."""
    if (grund := _schreiben(kontext)) is not None:
        return grund
    if not (isinstance(wert, WhitelistProxy) and wert.typ == TYP_NEUER_FILTER):
        return "erwartet ein neu erzeugtes Filterobjekt (über den Proxy)"
    return None


TYP_NEUER_FILTER = "NeuesDigitalFilter"
"""Typname eines per ``Dispatch`` erzeugten Filterobjekts (nur als Wert freigegeben)."""

_SCHREIBTABELLE: tuple[tuple[str, str, str, str, str], ...] = (
    # (Nr, Typ, Property, Katalogvorlage, Begründung)
    ("S11", "GeneralProperties", "AutoRemeasure", "allgemein.auto_nachmessen", "Reiter Allgemein"),
    (
        "S11",
        "GeneralProperties",
        "AutoRemeasureAutoRange",
        "allgemein.auto_nachmessen_bereich",
        "Reiter Allgemein",
    ),
    (
        "S11",
        "GeneralProperties",
        "PrincipalComponentAnalysis",
        "allgemein.pca",
        "Reiter Allgemein",
    ),
    ("S12", "Channel", "Active", "kanal.<i>.aktiv", "Reiter Kanäle"),
    ("S12", "Channel", "Reference", "kanal.<i>.referenz", "Reiter Kanäle"),
    ("S12", "Channel", "ReferencePointIndex", "kanal.<i>.referenzpunkt_index", "Reiter Kanäle"),
    ("S12", "Channel", "DirectionOfVibration", "kanal.<i>.richtung", "Reiter Kanäle"),
    ("S12", "Channel", "InputRange", "kanal.<i>.eingangsbereich_v", "Reiter Kanäle"),
    ("S12", "Channel", "InputCoupling", "kanal.<i>.kopplung", "Reiter Kanäle"),
    ("S12", "Channel", "InputImpedance", "kanal.<i>.impedanz_ohm", "Reiter Kanäle"),
    ("S12", "Channel", "ICPInput", "kanal.<i>.iepe", "Reiter Kanäle"),
    ("S12", "Channel", "DifferentialInput", "kanal.<i>.differenzeingang", "Reiter Kanäle"),
    ("S12", "Channel", "Quantity", "kanal.<i>.groesse", "Reiter Kanäle"),
    ("S12", "Channel", "Calibration", "kanal.<i>.kalibrierfaktor_si_je_v", "Reiter Kanäle"),
    ("S12", "Channel", "Name", "kanal.<i>.name", "Reiter Kanäle"),
    ("S12", "Channel", "ShortName", "kanal.<i>.kurzname", "Reiter Kanäle"),
    ("S12", "Channel", "IntDiffPhysicalQuantity", "kanal.<i>.intdiff_groesse", "Reiter Filter"),
    ("S12", "Channel", "SEActive", "kanal.<i>.se_aktiv", "Reiter SE"),
    ("S12", "Channel", "WindowFunction", "kanal.<i>.fensterfunktion", "Reiter Fenster (nur Art)"),
    ("S13", "TriggerProperties", "Source", "trigger.quelle", "Reiter Trigger"),
    ("S13", "TriggerProperties", "Edge", "trigger.flanke", "Reiter Trigger"),
    ("S13", "TriggerProperties", "Level", "trigger.pegel_prozent", "Reiter Trigger"),
    ("S13", "TriggerProperties", "PreTrigger", "trigger.vortrigger_prozent", "Reiter Trigger"),
    ("S13", "TriggerProperties", "AnalogSourceChannel", "trigger.analog_quellkanal", "Trigger"),
    ("S13", "TriggerProperties", "PhaseFromRef", "trigger.phase_aus_referenz", "Reiter Trigger"),
    ("S14", "SEProperties", "Mode", "se.modus", "Reiter SE"),
    ("S14", "SEProperties", "SpeckleTracking", "se.speckle_tracking", "Reiter SE"),
    ("S15", "FftValidator", "Overlap", "fft.ueberlappung_prozent", "nur Staging im Validator"),
    (
        "S16",
        "QuantitySettings",
        "Range",
        "vibrometer.messbereich",
        "Geschwindigkeits-Messbereich (Weg am Gerät ungeprüft)",
    ),
    (
        "S16",
        "TrackingFilterSettings",
        "Range",
        "vibrometer.trackingfilter",
        "Trackingfilter (Weg am Gerät ungeprüft)",
    ),
    ("S17", TYP_NEUER_FILTER, "Quality", "kanal.<i>.filter_guete", "neues Filterobjekt"),
    ("S17", TYP_NEUER_FILTER, "CutoffFreq", "kanal.<i>.filter_eckfrequenz_hz", "Tief-/Hochpass"),
    ("S17", TYP_NEUER_FILTER, "CutoffFreq1", "kanal.<i>.filter_eckfrequenz_hz", "Band/Sperre"),
    ("S17", TYP_NEUER_FILTER, "CutoffFreq2", "kanal.<i>.filter_eckfrequenz2_hz", "Band/Sperre"),
)
"""Schreibrechte S11-S17 (R-090): Nr, Typ, Property, Katalogvorlage, Begründung."""

KATALOG_SCHREIBZIELE: dict[str, tuple[tuple[str, str], ...]] = {
    "mittelung.typ": (("AverageProperties", "Type"),),
    "mittelung.anzahl": (("AverageProperties", "Count"),),
    "fft.bandbreite_hz": (("FftValidator", "Bandwidth"),),
    "fft.linien": (("FftValidator", "Lines"),),
    "fft.start_frequenz_hz": (("FftValidator", "StartFrequency"),),
    "fft.end_frequenz_hz": (("FftValidator", "EndFrequency"),),
    "kanal.<i>.filter_typ": (("Channel", "DigitalFilter"),),
}
# Katalogvorlage → Schreibziele ``(Typ, Property)`` aller ``schreibbar``-Einträge (Test:
# jeder schreibbare Katalogeintrag hat sie in der Richtlinie, und die Richtlinie kennt keine
# Schreibrechte ausserhalb dieser Zuordnung und S1-S9).


def _ergaenze_schreibziele() -> None:
    for _nr, typ, prop, vorlage, _text in _SCHREIBTABELLE:
        KATALOG_SCHREIBZIELE[vorlage] = (*KATALOG_SCHREIBZIELE.get(vorlage, ()), (typ, prop))


_ergaenze_schreibziele()


def _schreibrechte_r090() -> dict[str, dict[str, Schreibrecht]]:
    ergebnis: dict[str, dict[str, Schreibrecht]] = {}
    for nr, typ, prop, vorlage, text in _SCHREIBTABELLE:
        ergebnis.setdefault(typ, {})[prop] = Schreibrecht(
            pruefung=_com_pruefung(vorlage), begruendung=f"{nr}: R-090 {text}"
        )
    ergebnis.setdefault("Channel", {})["DigitalFilter"] = Schreibrecht(
        pruefung=pruefe_digitalfilter_objekt,
        begruendung="S12: R-090 Filtertyp (neues Filterobjekt zuweisen, BEM ChannelAcqProperties)",
    )
    return ergebnis


def _pruefe_schluessel(
    erlaubt: frozenset[int],
) -> Callable[[tuple[Any, ...], ProxyKontext], str | None]:
    def pruefe(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
        if len(args) == 1 and _ist_int(args[0]) and args[0] in erlaubt:
            return None
        return f"erwartet genau einen freigegebenen Schlüssel aus {sorted(erlaubt)}"

    return pruefe


def _pruefe_index0(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    if len(args) == 1 and _ist_int(args[0]) and args[0] >= 0:
        return None
    return "erwartet genau einen 0-basierten Index (int >= 0)"


def _element0(typ: str) -> Mitglied:
    return Mitglied(zugriff="call", liefert=typ, pruefung=_pruefe_index0)


_VIB_GESCHWINDIGKEIT = frozenset({int(VibQuantityType.VELOCITY)})
_VIB_FILTER = {
    int(VibFilterType.TRACKING): "TrackingFilterSettings",
    int(VibFilterType.HIGH_PASS): "FilterSettings",
    int(VibFilterType.LOW_PASS): "FilterSettings",
}


def _vibrometer_objekte() -> dict[str, dict[str, Mitglied]]:
    """Lesewege zu den Vibrometer-Einstellungen (Weg A, Weg B, Bereichslisten)."""
    return {
        # Weg A: AcquisitionProperties.VibrometersProperties.Item(i).VibControllerSettings
        "VibrometersProperties": {
            "Count": Mitglied(zugriff="get"),
            "Item": _element("VibrometerProperties"),
        },
        "VibrometerProperties": {"VibControllerSettings": _objekt("ControllerSettings")},
        # Weg B und Bereichslisten: Infos.Vibrometers(i).Controllers(0).Settings (0-basiert)
        "VibrometerGroups": {"Count": Mitglied(zugriff="get"), "Item": _element("ControllerGroup")},
        "ControllerGroup": {
            "Controllers": _objekt("Controllers"),
            "Quantities": _objekt("QuantityCollection"),
            "Filters": _objekt("FilterCollection"),
        },
        "Controllers": {"Count": Mitglied(zugriff="get"), "Item": _element0("Controller")},
        "Controller": {"Settings": _objekt("ControllerSettings")},
        "ControllerSettings": {
            "QuantitySettingsCollection": _objekt("QuantitySettingsCollection"),
            "FilterSettingsCollection": _objekt("FilterSettingsCollection"),
            "DecoderClearMode": Mitglied(zugriff="get"),
        },
        "QuantitySettingsCollection": {
            "ByKey": Mitglied(
                zugriff="call",
                liefert="QuantitySettings",
                pruefung=_pruefe_schluessel(_VIB_GESCHWINDIGKEIT),
            )
        },
        "QuantitySettings": _lesen("Range", "BandwidthRange", "MaxVelocityRange", "Overrun"),
        "FilterSettingsCollection": {
            "ByKey": Mitglied(
                zugriff="call",
                liefert_nach_arg=_VIB_FILTER,
                pruefung=_pruefe_schluessel(frozenset(_VIB_FILTER)),
            )
        },
        "TrackingFilterSettings": _lesen("Range"),
        "FilterSettings": _lesen("Range"),
        "QuantityCollection": {
            "ByKey": Mitglied(
                zugriff="call",
                liefert="Quantity",
                pruefung=_pruefe_schluessel(_VIB_GESCHWINDIGKEIT),
            )
        },
        "Quantity": {"Ranges": _objekt("DecoderRanges")},
        "DecoderRanges": {"Count": Mitglied(zugriff="get"), "Item": _element0("DecoderRange")},
        "DecoderRange": _lesen("Name"),
        "FilterCollection": {
            "ByKey": Mitglied(
                zugriff="call",
                liefert="Filter",
                pruefung=_pruefe_schluessel(frozenset({int(VibFilterType.TRACKING)})),
            )
        },
        "Filter": {"Ranges": _objekt("FilterRanges")},
        "FilterRanges": {"Count": Mitglied(zugriff="get"), "Item": _element0("FilterRange")},
        "FilterRange": _lesen("Name"),
    }


# --- S18-S21: Generator und Anregung (PL-090 M8, ADR-035) ----------------------------------

ANREGUNG_VORBEREITET = "vorbereitet"
"""Phase des Anregungsfensters: Generator-Parameter schreibbar, Ausgabe aus."""

ANREGUNG_AUSGABE = "ausgabe"
"""Phase des Anregungsfensters: Ausgabe läuft oder ist unklar; nur noch Abschalten und Stop."""

PROGID_PRAEFIX_SIGNALFORM = "PolyWaveforms."
"""Präfix der ProgIDs der Signalform-Objekte (Typbibliothek ``POLYWAVEFORMSLib``).

Die vollständigen ProgIDs sind am Gerät **ungeprüft** (O15 V6): Sie sind Konfiguration
(``ComKonfiguration.signalform_progids``, kein Standardwert); die Richtlinie lässt nur ProgIDs mit
diesem Präfix zu. Ohne konfigurierte ProgID ist die Signalform nicht schreibbar."""

TYP_NEUE_SIGNALFORM = "NeueSignalform"
"""Typname eines per ``Dispatch`` erzeugten Signalform-Objekts (nur als Wert freigegeben)."""

SIGNALFORM_FLOAT_FELDER: dict[str, bool] = {
    "Frequency": True,
    "StartFrequency": False,
    "EndFrequency": False,
    "SweepTime": True,
    "BurstStartEx": False,
    "BurstLengthEx": False,
}
"""Parameter der Signalform-Objekte (O15 2.9, [BEM]) → ``True``: Wert muss > 0 sein, sonst >= 0."""

FENSTER_FREIGABEN: frozenset[tuple[str, str]] = frozenset(
    {
        ("Generator", "Active"),
        ("Generator", "Amplitude"),
        ("Generator", "Offset"),
        ("Generator", "SteadyStateTime"),
        ("Generator", "Waveform"),
        ("Acquisition", "GeneratorsOn"),
        ("Acquisition", "Start"),
    }
)
"""Einträge des :data:`NIE_KATALOG`, die nur **im Anregungsfenster** freigegeben sind. Ohne
Fenster (Standardkontext der „Nie“-Tests) bleiben sie verweigert; die Fenster-Tests prüfen die
Bedingungen je Eintrag."""


def signalform_progid_problem(progid: object) -> str | None:
    """Grund, warum ``progid`` keine zulässige Signalform-ProgID ist (sonst ``None``)."""
    if not isinstance(progid, str) or not progid.startswith(PROGID_PRAEFIX_SIGNALFORM):
        return f"ProgID muss mit {PROGID_PRAEFIX_SIGNALFORM!r} beginnen, erhalten {progid!r}"
    rest = progid[len(PROGID_PRAEFIX_SIGNALFORM) :]
    if not rest or not rest.isalnum() or not rest.isascii():
        return f"ProgID {progid!r}: nach dem Präfix nur ASCII-Buchstaben und Ziffern erlaubt"
    return None


def _anregung_grenze(kontext: ProxyKontext) -> str | None:
    if kontext.amplitude_max_v is None:
        return (
            "Amplitudengrenze fehlt (Pflichtangabe ohne Standardwert, höchstens "
            f"{AMPLITUDE_OBERGRENZE_V:g} V): Anregung gesperrt"
        )
    return None


def _anregung_vorbereitung(kontext: ProxyKontext) -> str | None:
    """Vorbedingung jedes Schreibens von Generator-Parametern (nur Phase VORBEREITET)."""
    if not kontext.messen_erlaubt:
        return "Betriebsart erlaubt keine Anregung (nur Messen)"
    if kontext.anregung_phase != ANREGUNG_VORBEREITET:
        return (
            "Generator wird nur im Anregungsfenster (Phase VORBEREITET) beschrieben, nie im "
            f"Leerlauf und nie bei laufender Ausgabe (Phase: {kontext.anregung_phase})"
        )
    if (grund := _anregung_grenze(kontext)) is not None:
        return grund
    if kontext.eigene_messung_aktiv:
        return "eigene Messung aktiv: Generator wird nicht verstellt"
    return None


def pruefe_generator_aktiv(wert: object, kontext: ProxyKontext) -> str | None:
    """S18: ``Generator.Active`` (bool), nur Phase VORBEREITET."""
    if (grund := _anregung_vorbereitung(kontext)) is not None:
        return grund
    return None if isinstance(wert, bool) else f"Generator.Active: bool erwartet, erhalten {wert!r}"


def pruefe_generator_amplitude(wert: object, kontext: ProxyKontext) -> str | None:
    """S18: ``Generator.Amplitude`` (V): endlich, > 0 und höchstens die Amplitudengrenze."""
    if (grund := _anregung_vorbereitung(kontext)) is not None:
        return grund
    grenze = kontext.amplitude_max_v
    assert grenze is not None  # durch _anregung_vorbereitung gesichert
    if not _ist_float(wert):
        return f"Amplitude: endlicher float erwartet, erhalten {wert!r}"
    assert isinstance(wert, float)
    if wert <= 0.0:
        return f"Amplitude: Wert > 0 erwartet, erhalten {wert!r}"
    if wert > grenze:
        return (
            f"Amplitude {wert!r} V überschreitet die Grenze {grenze!r} V "
            "(generator.amplitude_max_v)"
        )
    offset = kontext.generator_offset_v
    if offset is not None and wert + abs(offset) > grenze:
        return (
            f"Amplitude {wert!r} V plus |Offset| {abs(offset)!r} V überschreitet die Grenze "
            f"{grenze!r} V"
        )
    return None


def pruefe_generator_offset(wert: object, kontext: ProxyKontext) -> str | None:
    """S18: ``Generator.Offset`` (V): endlich, Betrag höchstens die Amplitudengrenze.

    Amplitude plus Betrag des Offsets wird gemeinsam gegen die Grenze geprüft, sobald beide
    Werte im Fenster geschrieben wurden (``kontext.generator_*``); am **zurückgelesenen** Ist-Wert
    prüft sie zusätzlich der Zugriff vor der Ausgabefreigabe (PSV kann den Offset still ändern).
    """
    if (grund := _anregung_vorbereitung(kontext)) is not None:
        return grund
    grenze = kontext.amplitude_max_v
    assert grenze is not None
    if not _ist_float(wert):
        return f"Offset: endlicher float erwartet, erhalten {wert!r}"
    assert isinstance(wert, float)
    if abs(wert) > grenze:
        return f"Offset {wert!r} V: Betrag überschreitet die Grenze {grenze!r} V"
    amplitude = kontext.generator_amplitude_v
    if amplitude is not None and amplitude + abs(wert) > grenze:
        return (
            f"Amplitude {amplitude!r} V plus |Offset| {abs(wert)!r} V überschreitet die Grenze "
            f"{grenze!r} V"
        )
    return None


def pruefe_generator_einschwingzeit(wert: object, kontext: ProxyKontext) -> str | None:
    """S18: ``Generator.SteadyStateTime`` (s): endlich, >= 0."""
    if (grund := _anregung_vorbereitung(kontext)) is not None:
        return grund
    if not (isinstance(wert, float) and math.isfinite(wert) and wert >= 0.0):
        return f"SteadyStateTime: endlicher float >= 0 erwartet, erhalten {wert!r}"
    return None


def pruefe_signalform_objekt(wert: object, kontext: ProxyKontext) -> str | None:
    """S18: ``Generator.Waveform = obj`` nur mit einem neu erzeugten Signalform-Proxy."""
    if (grund := _anregung_vorbereitung(kontext)) is not None:
        return grund
    if not (isinstance(wert, WhitelistProxy) and wert.typ == TYP_NEUE_SIGNALFORM):
        return "erwartet eine neu erzeugte Signalform (über den Proxy, konfigurierte ProgID)"
    return None


SIGNALFORM_PROZENT_MAX = 100.0
"""Obergrenze von ``BurstStartEx``/``BurstLengthEx`` (Handbuch: Angabe „in percent“)."""
SIGNALFORM_PROZENT: frozenset[str] = frozenset({"BurstStartEx", "BurstLengthEx"})


def _signalform_parameter(positiv: bool, name: str) -> WertPruefung:
    def pruefe(wert: object, kontext: ProxyKontext) -> str | None:
        if (grund := _anregung_vorbereitung(kontext)) is not None:
            return grund
        if not _ist_float(wert):
            return f"{name}: endlicher float erwartet, erhalten {wert!r}"
        assert isinstance(wert, float)
        if wert < 0.0 or (positiv and wert == 0.0):
            return f"{name}: Wert {'> 0' if positiv else '>= 0'} erwartet, erhalten {wert!r}"
        if name in SIGNALFORM_PROZENT and wert > SIGNALFORM_PROZENT_MAX:
            return f"{name}: Prozentwert <= {SIGNALFORM_PROZENT_MAX:g} erwartet, erhalten {wert!r}"
        return None

    return pruefe


def pruefe_signalausgabe(wert: object, kontext: ProxyKontext) -> str | None:
    """S19: ``Acquisition.GeneratorsOn``.

    ``False`` (Abschalten) nur bei offenem Fenster: Eine **fremde** Ausgabe wird nie
    abgeschaltet. ``True`` nur im Fenster mit Amplitudengrenze und ``ausgabe_bereit`` (Parameter
    geschrieben, zurückgelesen, gleich Soll, innerhalb der Grenze). Der Zugriff wechselt die
    Phase **vor** dem Schreiben von VORBEREITET nach AUSGABE (Zustand danach unklar); die
    Richtlinie sieht ``True`` daher in AUSGABE. Dort sind die Parameter gesperrt, ``ausgabe_bereit``
    bleibt gesetzt und jeder Wiederholungsversuch erfüllt dieselben Vorbedingungen.
    """
    if not isinstance(wert, bool):
        return f"GeneratorsOn: bool erwartet, erhalten {wert!r}"
    if not kontext.messen_erlaubt:
        return "Betriebsart erlaubt keine Anregung (nur Messen)"
    if wert is False:
        if kontext.anregung_phase is None:
            return "Abschalten nur im Anregungsfenster (fremde Ausgabe wird nie angefasst)"
        return None
    if kontext.anregung_phase not in (ANREGUNG_VORBEREITET, ANREGUNG_AUSGABE):
        return f"Einschalten nur im Anregungsfenster (Phase: {kontext.anregung_phase})"
    if (grund := _anregung_grenze(kontext)) is not None:
        return grund
    if not kontext.ausgabe_bereit:
        return "Parameter nicht geschrieben, zurückgelesen und gleich Soll (ausgabe_bereit fehlt)"
    if kontext.eigene_messung_aktiv:
        return "eigene Messung aktiv"
    return None


def pruefe_start_dauermessung(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S20: ``Start(ptcAcqStartContinuous = 1)``: Phase AUSGABE, State == Stopped davor."""
    if not kontext.messen_erlaubt:
        return "Betriebsart erlaubt keine Anregung (nur Messen)"
    if len(args) != 1 or not _ist_int(args[0]) or args[0] != AcqStartMode.CONTINUOUS:
        return "nur Start(ptcAcqStartContinuous=1) freigegeben"
    if kontext.anregung_phase != ANREGUNG_AUSGABE:
        return (
            f"Start nur im Anregungsfenster nach dem Einschalten (Phase: {kontext.anregung_phase})"
        )
    if (grund := _anregung_grenze(kontext)) is not None:
        return grund
    if not kontext.ausgabe_bereit:
        return "Parameter nicht geschrieben, zurückgelesen und gleich Soll (ausgabe_bereit fehlt)"
    letzter = kontext.letzter_aufruf
    if (
        letzter is None
        or letzter[:2] != ("Acquisition.State", "get")
        or ganzzahl_oder_none(letzter[2]) != AcqState.STOPPED
    ):
        return "Acquisition.State == Stopped wurde nicht unmittelbar davor geprüft"
    return None


def pruefe_laser_lesen(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S21: ``GetLaserOn(scanHeadIndex)`` mit 1 (oben), 2 (links), 3 (rechts) oder -1 (alle)."""
    if len(args) == 1 and _ist_int(args[0]) and args[0] in (1, 2, 3, -1):
        return None
    return "erwartet genau einen Scankopfindex aus (1, 2, 3, -1)"


def pruefe_messpunkte_lesen(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S21: ``GetSelectedMeasPoints([labels: bool])`` (nur lesend)."""
    if not args or (len(args) == 1 and isinstance(args[0], bool)):
        return None
    return "erwartet höchstens ein optionales bool (labels)"


def pruefe_signalpegel_lesen(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    """S21: ``GetSignalAmplitudes(kanalindizes)``: Tupel 1-basierter Kanalindizes (leer = alle)."""
    if (
        len(args) == 1
        and isinstance(args[0], tuple | list)
        and all(_ist_int(i) and i >= 1 for i in args[0])
    ):
        return None
    return "erwartet genau ein Tupel 1-basierter Kanalindizes (int >= 1, leer = alle)"


def _anregung_objekte() -> dict[str, dict[str, Mitglied]]:
    return {
        "Generator": {
            **_lesen("Active", "Amplitude", "Offset", "SteadyStateTime"),
            "Waveform": _objekt("Waveform"),
        },
        TYP_NEUE_SIGNALFORM: _lesen("Type", "Name", *SIGNALFORM_FLOAT_FELDER),
    }


def _widerrufe_freigabe(wert: object, kontext: ProxyKontext) -> None:
    """Jedes Schreiben eines Generator- oder Signalformfelds nimmt die Ausgabefreigabe zurück."""
    kontext.ausgabe_bereit = False


def _merke_amplitude(wert: object, kontext: ProxyKontext) -> None:
    kontext.ausgabe_bereit = False
    kontext.generator_amplitude_v = float(wert) if isinstance(wert, float) else None


def _merke_offset(wert: object, kontext: ProxyKontext) -> None:
    kontext.ausgabe_bereit = False
    kontext.generator_offset_v = float(wert) if isinstance(wert, float) else None


def _schreibrechte_anregung() -> dict[str, dict[str, Schreibrecht]]:
    def recht(
        nr: str,
        pruefung: WertPruefung,
        text: str,
        wirkung: Callable[[object, ProxyKontext], None] | None = _widerrufe_freigabe,
    ) -> Schreibrecht:
        return Schreibrecht(
            pruefung=pruefung, begruendung=f"{nr}: ADR-035 {text}", vor_schreiben=wirkung
        )

    return {
        "Generator": {
            "Active": recht("S18", pruefe_generator_aktiv, "nur Anregungsfenster VORBEREITET"),
            "Amplitude": recht(
                "S18",
                pruefe_generator_amplitude,
                "nur VORBEREITET, höchstens Amplitudengrenze",
                _merke_amplitude,
            ),
            "Offset": recht(
                "S18", pruefe_generator_offset, "nur VORBEREITET, Betrag begrenzt", _merke_offset
            ),
            "SteadyStateTime": recht(
                "S18", pruefe_generator_einschwingzeit, "nur Anregungsfenster VORBEREITET"
            ),
            "Waveform": recht("S18", pruefe_signalform_objekt, "neue Signalform, nur VORBEREITET"),
        },
        TYP_NEUE_SIGNALFORM: {
            name: recht("S18", _signalform_parameter(positiv, name), "Signalformparameter")
            for name, positiv in SIGNALFORM_FLOAT_FELDER.items()
        },
        "Acquisition": {
            "GeneratorsOn": recht(
                "S19",
                pruefe_signalausgabe,
                "Ein nur VORBEREITET mit ausgabe_bereit, Aus im Fenster",
                None,
            ),
        },
    }


ANREGUNG_SCHREIBZIELE: frozenset[tuple[str, str]] = frozenset(
    (typ, name) for typ, rechte in _schreibrechte_anregung().items() for name in rechte
)
"""Schreibziele S18-S19 (Generator, Signalform, ``GeneratorsOn``): nicht im Einstellungskatalog,
sondern nur über die Anregungsschicht (Test: Schreibrechte der Richtlinie = Katalog + S1-S9 +
dieses Set)."""


# --- Richtlinie --------------------------------------------------------------------------


def _lesen(*namen: str) -> dict[str, Mitglied]:
    return {n: Mitglied(zugriff="get") for n in namen}


def _objekt(typ: str) -> Mitglied:
    return Mitglied(zugriff="get", liefert=typ)


def _pruefe_index(args: tuple[Any, ...], kontext: ProxyKontext) -> str | None:
    if len(args) == 1 and _ist_int(args[0]) and args[0] >= 1:
        return None
    return "erwartet genau einen 1-basierten Index (int >= 1)"


def _element(typ: str) -> Mitglied:
    return Mitglied(zugriff="call", liefert=typ, pruefung=_pruefe_index)


FFT_LESEN = (
    "Bandwidth",
    "StartFrequency",
    "EndFrequency",
    "Lines",
    "Overlap",
    "SampleFrequency",
    "SampleResolution",
    "SampleTime",
)
HAS_LESEN = (
    "HasGeneralProperties",
    "HasAverageProperties",
    "HasFftProperties",
    "HasChannelsProperties",
    "HasGeneratorsProperties",
    "HasTriggerProperties",
    "HasSignalEnhancementProperties",
)
ALLGEMEIN_LESEN = (
    "AutoRemeasure",
    "AutoRemeasureAutoRange",
    "SaveTimeDataForScan",
    "PrincipalComponentAnalysis",
    "IsAutoRemeasurePossible",
)
TRIGGER_LESEN = (
    "Source",
    "Edge",
    "Level",
    "PreTrigger",
    "PhaseFromRef",
    "AnalogSourceChannel",
    "PreTriggerMin",
    "PreTriggerMax",
    "PreTriggerPossible",
)
SE_LESEN = ("Mode", "SpeckleTracking")
KANAL_LESEN = (
    "Name",
    "Active",
    "Reference",
    "Quantity",
    "Unit",
    "InputRange",
    "Calibration",
    "DirectionOfVibration",
    "WindowFunction",
    "SignalDelay",
    "ShortName",
    "ReferencePointIndex",
    "InputCoupling",
    "InputImpedance",
    "ICPInput",
    "DifferentialInput",
    "IntDiffPhysicalQuantity",
    "SEActive",
    "WindowFunctionParams",
    "WindowFunctionRMSCorrection",
)
FILTER_LESEN = ("Type", "Name", "Quality", "CutoffFreq", "CutoffFreq1", "CutoffFreq2")
HARDWARE_LESEN = (
    "AcqBoardName",
    "AcqBoardFirmwareVersion",
    "FrontEnd",
    "FrontEndFirmwareVersion",
    "GeneratorName",
    "ScanHeadType",
    "SensorHeadNames",
    "SensorHeadSerialNumbers",
    "SensorHeadVersions",
    "TedsSensors",
)


ALIGNMENT_3D_LESEN = (
    "Valid",
    "CurrentQuality",
    "TargetQuality",
    "PositionUncertainty",
    "AngleUncertainty",
)
ALIGNMENT_2D_LESEN = ("Valid", "ScanHeadDistance")


def filter_progid_problem(progid: object) -> str | None:
    """Grund, warum ``progid`` keine zulässige Digitalfilter-ProgID ist (sonst ``None``)."""
    if not isinstance(progid, str) or not progid.startswith(PROGID_PRAEFIX_DIGITALFILTER):
        return f"ProgID muss mit {PROGID_PRAEFIX_DIGITALFILTER!r} beginnen, erhalten {progid!r}"
    rest = progid[len(PROGID_PRAEFIX_DIGITALFILTER) :]
    if not rest or not rest.isalnum() or not rest.isascii():
        return f"ProgID {progid!r}: nach dem Präfix nur ASCII-Buchstaben und Ziffern erlaubt"
    return None


def erstelle_richtlinie(
    katalog: Parameterkatalog = KATALOG,
    filter_progids: Collection[str] = (),
    signalform_progids: Collection[str] = (),
) -> Richtlinie:
    """Produktiv-Richtlinie; Wertebereiche von S3/S4 aus ``katalog`` (Adapterkonfiguration).

    Parameters
    ----------
    katalog : Parameterkatalog
        Katalog für die Bereiche von Bandbreite und Linien (S3/S4).
    filter_progids : collection of str
        ProgIDs der Digitalfilter-Objekte, die per ``Dispatch`` erzeugt werden dürfen (S17);
        Standard: keine (dann ist der Filtertyp nicht schreibbar).
    signalform_progids : collection of str
        ProgIDs der Signalform-Objekte (S18); Standard: keine (dann ist die Signalform nicht
        schreibbar, fail-closed).

    Raises
    ------
    ValueError
        Wenn eine ProgID nicht dem Präfix :data:`PROGID_PRAEFIX_DIGITALFILTER` bzw.
        :data:`PROGID_PRAEFIX_SIGNALFORM` entspricht.
    """
    for progid in filter_progids:
        if (problem := filter_progid_problem(progid)) is not None:
            raise ValueError(problem)
    for progid in signalform_progids:
        if (problem := signalform_progid_problem(progid)) is not None:
            raise ValueError(problem)
    bandbreite = bandbreiten_pruefung(katalog)
    linien = linien_pruefung(katalog)
    return _richtlinie(bandbreite, linien, tuple(filter_progids), tuple(signalform_progids))


def _richtlinie(
    pruefe_bandbreite: WertPruefung,
    pruefe_linien: WertPruefung,
    filter_progids: tuple[str, ...],
    signalform_progids: tuple[str, ...],
) -> Richtlinie:
    pruefe_von, pruefe_bis = frequenzbereich_pruefung()
    r090 = _schreibrechte_r090()
    anregung = _schreibrechte_anregung()
    return Richtlinie(
        objekte={
            "AcquisitionInstance": {
                "IsRunning": Mitglied(zugriff="get"),
                "GetApplication": Mitglied(
                    zugriff="call",
                    liefert="Application",
                    pruefung=pruefe_get_application,
                    begruendung="S1: Verbinden; Start von PSV nur mit --start-psv und JA",
                ),
            },
            "Application": {
                **_lesen("Version", "Mode", "SuppressMessagesForAutomation", "WarningLevel"),
                "Acquisition": _objekt("Acquisition"),
                "Settings": _objekt("Settings"),
            },
            "Settings": {
                "Load": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_settings_load,
                    begruendung="S2: R-011, Messung beruht auf einer Einstellungsdatei",
                ),
                "Save": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_settings_save,
                    begruendung="S9: Nachweis der übernommenen Einstellungen (R-020, optional)",
                ),
            },
            "Acquisition": {
                **_lesen("State", "Mode", "ScanFileName", "GeneratorsOn"),
                "ActiveProperties": _objekt("AcquisitionProperties"),
                "Infos": _objekt("Infos"),
                "ScanEx": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_scan_ex,
                    vor_aufruf=_merke_eigene_messung,
                    begruendung="S7: R-001, Scan starten",
                ),
                "Stop": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_stop,
                    begruendung="S8: R-018 Abbruch und Zeitlimit, nur eigene Messung/Anregung",
                ),
                "Start": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_start_dauermessung,
                    vor_aufruf=_merke_eigene_messung,
                    begruendung="S20: ADR-035 Dauermessung der Probe-Anregung, nur Phase AUSGABE",
                ),
                "GetLaserOn": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_laser_lesen,
                    begruendung="S21: lesend, Laserzustand (kein Schreiben, NIE_KATALOG)",
                ),
                "GetSelectedMeasPoints": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_messpunkte_lesen,
                    begruendung="S21: lesend, gewählte Messpunkte",
                ),
                "GetSignalAmplitudes": Mitglied(
                    zugriff="call",
                    pruefung=pruefe_signalpegel_lesen,
                    begruendung="S21: lesend, Aussteuerung in Prozent",
                ),
            },
            "AcquisitionProperties": {
                **_lesen(*HAS_LESEN),
                "FftProperties": _objekt("FftProperties"),
                "AverageProperties": _objekt("AverageProperties"),
                "GeneralProperties": _objekt("GeneralProperties"),
                "TriggerProperties": _objekt("TriggerProperties"),
                "SignalEnhancementProperties": _objekt("SEProperties"),
                "ChannelsProperties": _objekt("ChannelsProperties"),
                "GeneratorsProperties": _objekt("GeneratorsProperties"),
                "HasVibrometersProperties": Mitglied(zugriff="get"),
                "VibrometersProperties": _objekt("VibrometersProperties"),
            },
            "FftProperties": {
                **_lesen(*FFT_LESEN),
                "FftAcqPropertiesValidator": _objekt("FftValidator"),
            },
            "FftValidator": _lesen(
                "AvailableBandwidths",
                "AvailableLines",
                "Bandwidth",
                "Lines",
                "StartFrequency",
                "EndFrequency",
                "Overlap",
            ),
            "AverageProperties": _lesen("Type", "Count"),
            "GeneralProperties": _lesen(*ALLGEMEIN_LESEN),
            "TriggerProperties": _lesen(*TRIGGER_LESEN),
            "SEProperties": _lesen(*SE_LESEN),
            "ChannelsProperties": {"Count": Mitglied(zugriff="get"), "Item": _element("Channel")},
            "Channel": {**_lesen(*KANAL_LESEN), "DigitalFilter": _objekt("DigitalFilter")},
            "DigitalFilter": _lesen(*FILTER_LESEN),
            TYP_NEUER_FILTER: _lesen(*FILTER_LESEN),
            "GeneratorsProperties": {
                "Count": Mitglied(zugriff="get"),
                "Item": _element("Generator"),
            },
            **_anregung_objekte(),
            "Waveform": _lesen("Type", "Name"),
            "Infos": {
                **_lesen("HasHardware", "HasMeasPoints", "HasAlignments", "HasVibrometers"),
                "Hardware": _objekt("Hardware"),
                "Vibrometers": _objekt("VibrometerGroups"),
                "MeasPoints": _objekt("MeasPoints"),
                "Alignments": _objekt("Alignments"),
            },
            "Hardware": _lesen(*HARDWARE_LESEN),
            "MeasPoints": _lesen("Count"),
            # Abgleichstatus (R-003a): nur lesen; Item mit 1-basiertem Index (_pruefe_index)
            "Alignments": {
                "Alignments3D": _objekt("Alignments3D"),
                "Alignments2D": _objekt("Alignments2D"),
            },
            "Alignments3D": {"Count": Mitglied(zugriff="get"), "Item": _element("Alignment3D")},
            "Alignments2D": {"Count": Mitglied(zugriff="get"), "Item": _element("Alignment2D")},
            "Alignment3D": _lesen(*ALIGNMENT_3D_LESEN),
            "Alignment2D": _lesen(*ALIGNMENT_2D_LESEN),
            **_vibrometer_objekte(),
        },
        schreiben={
            "FftValidator": {
                "Bandwidth": Schreibrecht(
                    pruefung=pruefe_bandbreite, begruendung="S3: R-011, nur Staging im Validator"
                ),
                "Lines": Schreibrecht(
                    pruefung=pruefe_linien, begruendung="S3: R-011, nur Staging im Validator"
                ),
                "StartFrequency": Schreibrecht(
                    pruefung=pruefe_von,
                    begruendung="S3: R-011, Von = 0 mit der Bandbreite, nur Staging im Validator",
                ),
                "EndFrequency": Schreibrecht(
                    pruefung=pruefe_bis,
                    begruendung="S3: R-011, Bis = Bandbreite, nur Staging im Validator",
                ),
                **r090["FftValidator"],
            },
            "FftProperties": {
                "FftAcqPropertiesValidator": Schreibrecht(
                    pruefung=pruefe_validator_uebernahme,
                    begruendung="S3: R-011, atomare Übernahme des Validators",
                ),
                "Bandwidth": Schreibrecht(
                    pruefung=nur_mit_rueckfall(pruefe_bandbreite),
                    begruendung="S4: Rückfall ohne Validator (ADR-005)",
                ),
                "Lines": Schreibrecht(
                    pruefung=nur_mit_rueckfall(pruefe_linien),
                    begruendung="S4: Rückfall ohne Validator (ADR-005)",
                ),
            },
            "AverageProperties": {
                "Type": Schreibrecht(pruefung=pruefe_mittelungstyp, begruendung="S5: R-011"),
                "Count": Schreibrecht(pruefung=pruefe_mittelungsanzahl, begruendung="S5: R-011"),
            },
            "Acquisition": {
                "ScanFileName": Schreibrecht(
                    pruefung=pruefe_scan_dateiname,
                    begruendung="S6: R-001; leer würde PSV per Dialog fragen",
                ),
                **anregung["Acquisition"],
            },
            **{t: r for t, r in r090.items() if t != "FftValidator"},
            **{t: r for t, r in anregung.items() if t != "Acquisition"},
        },
        existenz={"FftProperties": frozenset({"FftAcqPropertiesValidator"})},
        einstieg={
            PROGID_ACQUISITION_INSTANCE: "AcquisitionInstance",
            **dict.fromkeys(filter_progids, TYP_NEUER_FILTER),
            **dict.fromkeys(signalform_progids, TYP_NEUE_SIGNALFORM),
        },
    )


PRODUKTIV = erstelle_richtlinie(KATALOG)
"""Produktiv-Richtlinie mit dem Standardkatalog."""


def _aufrufe(typ: str, *namen: str) -> list[tuple[str, str, str, Any]]:
    return [(typ, n, "call", None) for n in namen]


NIE_KATALOG: tuple[tuple[str, str, str, Any], ...] = (
    # Start, Scan ohne Ex, andere Scanmodi bzw. Optionen
    *_aufrufe("Acquisition", "Scan"),
    # Start(Continuous) ist seit M8 im Anregungsfenster freigegeben (FENSTER_FREIGABEN); ohne
    # Fenster und mit anderen Argumenten bleibt jeder Aufruf verweigert.
    ("Acquisition", "Start", "args", ()),
    ("Acquisition", "ScanEx", "args", (int(ScanMode.CONTINUE), 0)),
    ("Acquisition", "ScanEx", "args", (int(ScanMode.REMEASURE), 0)),
    ("Acquisition", "ScanEx", "args", (int(ScanMode.REMEASURE_AUTO_RANGE), 0)),
    ("Acquisition", "ScanEx", "args", (int(ScanMode.REMEASURE_FILE), 0)),
    ("Acquisition", "ScanEx", "args", (0, int(ScanCaps.USE_ASSIGNED_FOCUS_VALUES_DURING_SCAN))),
    ("Acquisition", "ScanEx", "args", (0, int(ScanCaps.VIDEO_TRIANGULATION))),
    ("Acquisition", "ScanEx", "args", (0, int(ScanCaps.VIDEO_TRIANGULATION_FAST))),
    ("Acquisition", "ScanEx", "args", (0, int(ScanCaps.ASYNCHRONOUS_SCAN_EVENT))),
    ("Acquisition", "ScanEx", "args", (0, int(ScanCaps.AUTO_FOCUS_DURING_SCAN))),
    # Laser, Fokus, Geometrie, Punktauswahl
    *_aufrufe(
        "Acquisition",
        "SetLaserOn",
        "AutoFocusLaser",
        "AssignFocusAutomatically",
        "GeometryScan",
        "SetSelectedMeasPoints",
    ),
    # Generator. Die Einträge mit Typ/Name in FENSTER_FREIGABEN sind seit M8 (ADR-035) nur im
    # Anregungsfenster freigegeben; im Standardkontext der „Nie“-Tests (kein Fenster) bleiben sie
    # verweigert. Je Bedingung prüfen die Fenster-Tests (test_geraet_com_anregung.py).
    ("Acquisition", "GeneratorsOn", "set", True),
    ("Acquisition", "GeneratorsOn", "set", False),
    ("Generator", "Active", "set", True),
    ("Generator", "Amplitude", "set", 0.1),
    ("Generator", "Offset", "set", 0.0),
    ("Generator", "Waveform", "set", None),
    ("Waveform", "Type", "set", 0),
    # M8: weiter verboten, auch im Fenster: Start in anderen Modi als Continuous
    ("Acquisition", "Start", "args", (0,)),
    ("Acquisition", "Start", "args", (2,)),
    # Modus und Application-Einstellungen
    ("Acquisition", "Mode", "set", 1),
    ("Application", "Mode", "set", 1),
    ("Application", "SuppressMessagesForAutomation", "set", True),
    ("Application", "WarningLevel", "set", 0),
    # Dateien, Dokumente, Export, Beenden
    *_aufrufe("Settings", "Delete"),
    ("Application", "Documents", "get", None),
    ("Application", "Exporter", "get", None),
    *_aufrufe("Application", "Quit", "QuitEx"),
    # Positioniereinheit, Digitalports, Abgleich
    ("Infos", "PositionDevice", "get", None),
    *_aufrufe("PositionDevice", "StartMove", "StartMoveRelative", "StartMoveAbsolute"),
    ("Application", "DigitalPorts", "get", None),
    *_aufrufe("Alignment3D", "Calculate", "Invalidate"),
    *_aufrufe("Alignment2D", "Calculate", "Invalidate"),
    *_aufrufe("Alignments3D", "Add", "Clear", "Remove"),
    *_aufrufe("Alignments2D", "Add", "Clear", "Remove"),
    ("Alignments3D", "Count", "set", 0),
    ("Alignments2D", "Count", "set", 0),
    ("Alignment3D", "Valid", "set", True),
    ("Alignment2D", "Valid", "set", True),
    # Service- und Kalibriermethoden des Scankopfs
    *_aufrufe(
        "ScanHeadControl",
        "WriteFocusDataFactorySettings",
        "WriteFocusDataFocalLength",
        "WriteFocusDataInfinitePos",
        "WriteLaserIntensityData",
        "WriteMirrorAdjustmentData",
    ),
    # PolyFile (jede Schreiboperation; schon das Einstiegsobjekt ist nicht freigegeben)
    ("Dispatch", "PolyFile.PolyFile", "dispatch", None),
    *_aufrufe("PolyFile", "Save", "SaveAs", "SaveAsEx", "Create"),
    ("PolyFile", "ReadOnly", "set", False),
    # Mittelung/FFT außerhalb des Bereichs bzw. direkt ohne Schalter: siehe S3-S5-Tests
    #
    # R-090 (PL-090 M2): Auch nach S11-S17 bleiben diese Einträge verboten. Kein bestehender
    # Eintrag oben wurde dafür umgestellt: S11-S17 öffnen keinen davon (Generator, Laser,
    # Start, Scan, Service bleiben zu); die folgenden Einträge sind neu.
    # Anzeigefelder (Katalog ``nur_lesen``): lesbar, nie schreibbar
    ("Channel", "Unit", "set", "m/s"),
    ("Channel", "SignalDelay", "set", 0.0),
    ("Channel", "WindowFunctionParams", "set", (10.0,)),
    ("Channel", "WindowFunctionRMSCorrection", "set", 1.0),
    ("GeneralProperties", "SaveTimeDataForScan", "set", True),
    ("GeneralProperties", "IsAutoRemeasurePossible", "set", True),
    ("TriggerProperties", "PreTriggerMin", "set", -50.0),
    ("TriggerProperties", "PreTriggerMax", "set", 50.0),
    ("FftProperties", "Overlap", "set", 50.0),
    ("FftProperties", "SampleFrequency", "set", 1.0),
    ("Hardware", "TedsSensors", "set", "x"),
    # Generator: SteadyStateTime ist seit M8 im Fenster freigegeben (FENSTER_FREIGABEN); die
    # übrigen Felder bleiben auch im Fenster verboten (nicht im Plan PL-090 Abschnitt 2.1)
    ("Generator", "SteadyStateTime", "set", 0.0),
    ("Generator", "UseAmplitudeCorrection", "set", True),
    ("Generator", "ActiveChannels", "set", 1),
    ("Waveform", "Frequency", "set", 100.0),
    # Objekterzeugung: nur konfigurierte ProgIDs (Filter, seit M8 Signalformen); die
    # Standardrichtlinie hat keine, daher bleibt jeder Dispatch verboten
    ("Dispatch", "PolyWaveforms.WaveformSine", "dispatch", None),
    ("Dispatch", "PolyDigitalFilters.DigitalFilterLowpass", "dispatch", None),
    # Vibrometer: nur Messbereich und Trackingfilter schreibbar (S16), sonst nur Anzeige
    ("QuantitySettings", "BandwidthRange", "set", "x"),
    ("QuantitySettings", "MaxVelocityRange", "set", "x"),
    ("QuantitySettings", "Overrun", "set", "x"),
    ("FilterSettings", "Range", "set", "x"),
    ("ControllerSettings", "DecoderClearMode", "set", 0),
    ("ControllerSettings", "QuantitySettingsCollection", "set", None),
    *_aufrufe("ControllerSettings", "Load", "Save", "Copy", "Clone"),
    ("VibrometerProperties", "VibControllerSettings", "set", None),
    ("Controller", "Settings", "set", None),
    *_aufrufe("Controller", "Disconnect", "GetSelectedDecoderRange"),
    ("Controller", "ServiceMode", "get", None),
    ("Controller", "PowerUp", "get", None),
    ("Controller", "SensorHeads", "get", None),
    ("ControllerSettings", "SensorHeadSettingsCollection", "get", None),
    # Schlüssel von ByKey außerhalb der freigegebenen (Geschwindigkeit; Tief-/Hoch-/Tracking)
    ("QuantitySettingsCollection", "ByKey", "args", (int(VibQuantityType.VELOCITY) + 1,)),
    ("FilterSettingsCollection", "ByKey", "args", (4,)),
    ("FilterCollection", "ByKey", "args", (int(VibFilterType.LOW_PASS),)),
    ("Controllers", "Item", "args", (-1,)),
)
"""Testkatalog „Nie freigegeben“ (Plan P2, 3.3). Operation ``"args"`` heißt: Methode ist
freigegeben, aber genau diese Argumente nicht."""


def schreibbegruendungen() -> dict[str, str]:
    """Alle schreibenden Operationen mit Begründung (für Tests und Dokumentation)."""
    ergebnis: dict[str, str] = {}
    for typ, mitglieder in PRODUKTIV.objekte.items():
        for name, m in mitglieder.items():
            if m.zugriff == "call" and m.begruendung:
                ergebnis[f"{typ}.{name}"] = m.begruendung
    for typ, rechte in PRODUKTIV.schreiben.items():
        for name, r in rechte.items():
            ergebnis[f"{typ}.{name}="] = r.begruendung
    return ergebnis
