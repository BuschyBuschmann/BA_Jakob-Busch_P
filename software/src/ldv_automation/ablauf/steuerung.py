"""Ablaufsteuerung eines Durchgangs: Zustandsmaschine und Messablauf (Plan P2, 2 und 3).

Arbeitsweise
------------
Die Steuerung ist eine taktgetriebene Zustandsmaschine. Ein Aufruf von :meth:`schritt`
erledigt eine Arbeitseinheit: Befehle abholen, dann entweder den nächsten Eintrag
beanspruchen und eine Messung bis zum Scanstart vorbereiten (M1-M8) oder den laufenden
Scan einmal abfragen (M9-M12). Im Betrieb ruft der Geräte-Thread (:meth:`starte_thread`)
``schritt`` in einer Schleife und wartet im Scan ``poll_s`` zwischen zwei Abfragen. Tests
und der Selbsttest rufen :meth:`schritt` bzw. :meth:`bis_ruhe` direkt mit einer Testuhr
auf; so sind auch Nebenläufigkeitsfälle (Bearbeiten während einer Messung) deterministisch.

Alle Geräteaufrufe geschehen in dem Thread, der ``schritt`` aufruft (ein Geräte-Thread,
ADR-008). Befehle anderer Threads laufen über eine thread-sichere Befehlswarteschlange.
Die Warteschlange der Einträge wird direkt (unter ihrer eigenen Sperre) bearbeitet; die
Steuerung beansprucht Einträge atomar mit ``naechsten_beanspruchen()`` und arbeitet mit
der eingefrorenen Kopie (R-016).

Fehlerverhalten (R-019, O1 beantwortet in N6) folgt dem Haken „bei Fehler überspringen“ des
Durchgangsauftrags und ist über :class:`Fehlerstrategie` austauschbar.
Ein Messprotokoll entsteht für jeden Messversuch, auch bei Fehler und Abbruch (R-020).
Die Fehlerentscheidung des Nutzers kommt erst nach dem Protokoll; sie steht deshalb im
Ereignisprotokoll, im Messprotokoll steht ``fehlerentscheidung = "ausstehend"``.
"""

from __future__ import annotations

import contextlib
import dataclasses
import math
import os
import queue
import threading
import traceback
from collections.abc import Callable, Mapping
from concurrent.futures import Future
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from itertools import takewhile
from pathlib import Path
from typing import TypeAlias, TypeVar, cast
from uuid import UUID, uuid4

from ldv_automation.ablauf.abgleich import (
    AbgleichModus,
    AbgleichRegel,
    PruefErgebnis,
    abgleich_hinweise,
    ergebnis_text,
    pruefe_abgleich,
    pruefung_nicht_ausgefuehrt_zu_dict,
    pruefung_zu_dict,
)
from ldv_automation.ablauf.achsenabgleich import (
    ACHSE_RTOL_STANDARD,
    STATUS_ABWEICHUNG,
    STATUS_GEPRUEFT,
    DateiAchse,
    nicht_pruefbar,
    pruefe_toleranz,
    vergleiche_achse,
)
from ldv_automation.ablauf.anregung import (
    HINWEISE,
    AnregungGesperrt,
    AnregungsAuftrag,
    AnregungsFehler,
    Messanregung,
    MessanregungsVorlauf,
)
from ldv_automation.ablauf.einstellungen import (
    EinstellungsErgebnis,
    EinstellungsLesung,
    abgelehnt,
    lies_einstellungen,
    wende_einstellungen_an,
)
from ldv_automation.ablauf.fehlerstrategie import (
    IMMER_ANHALTEN,
    FehlerArt,
    FehlerEreignis,
    FehlerReaktion,
    Fehlerstrategie,
    PausierenUndNachfragen,
    UeberspringenBeiFehler,
)
from ldv_automation.ablauf.freigabe import (
    MAX_WIEDERHOLUNGEN_SKRIPT,
    FreigabeLage,
    FreigabeNachweis,
    OberflaechenFreigabe,
    anregung_grenze_v,
    fehlende_bedingungen,
    messung_definition,
    protokollfeld,
    pruefe_anregung_reihe,
    pruefe_freigabe,
    pruefe_messanregung,
    wiederholung_erlaubt,
)
from ldv_automation.ablauf.generatortext import (
    ART_ROHWERTE,
    HINWEIS_SET,
    HINWEIS_SKRIPT,
    rohwerte,
    spannung_text,
    stand_text,
)
from ldv_automation.ablauf.geraetestand import (
    UNBEKANNTER_GENERATOR,
    DateiKennung,
    EinstellungsKenntnis,
    GeneratorStand,
    GeraeteStand,
    Herkunft,
    generator_aus_stand,
    pfad_schluessel,
)
from ldv_automation.ablauf.probe import (
    CODE_NICHT_MOEGLICH,
    ProbeHaken,
    ProbeLauf,
    ProbeMoeglich,
    ProbeStatus,
    ProbeVoraussetzungen,
)
from ldv_automation.ablauf.probe import probe_moeglich as _probe_moeglich
from ldv_automation.ablauf.scan_anlauf import (
    SCAN_RUHE_S,
    ScanAnlauf,
    bestaetige_scanende,
    dateigroesse,
    sekunden_text,
)
from ldv_automation.ablauf.uhr import Uhr
from ldv_automation.benachrichtigung.modell import Anlass
from ldv_automation.domaene.eintraege import (
    Messung,
    MessungZustand,
    Pausenpunkt,
    PausenpunktZustand,
    wiederholung_text,
)
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    KATALOG,
    REL_TOL_ZURUECKLESEN,
    ParameterWert,
    ist_endliche_zahl,
    pruefe_messparameter,
    trenne_anregung,
)
from ldv_automation.domaene.warteschlange import Warteschlange
from ldv_automation.geraet.schnittstelle import (
    Abgleichsleser,
    AbgleichStand,
    AbweichungFehler,
    Anregungssteuerung,
    EinstellungenGesperrtFehler,
    EinstellungsStand,
    Fortschritt,
    GeraeteFehler,
    GeraeteInfo,
    GeraeteZustand,
    GeraetNichtBereitFehler,
    Messgeraet,
    VerweigertFehler,
    ZeitlimitFehler,
    ist_einstellungen_gesperrt_text,
)
from ldv_automation.persistenz.warteschlangendatei import speichere_warteschlange
from ldv_automation.protokoll.ablage import (
    ENDUNG_EINSTELLUNGEN,
    ENDUNG_MESSDATEI,
    ENDUNG_PROTOKOLL,
    EREIGNISPROTOKOLL,
    WARTESCHLANGENKOPIE,
    dateibasis,
    lege_durchgangsordner,
    pruefe_messdaten_ordner,
    sha256_datei,
    standard_grundname,
)
from ldv_automation.protokoll.messprotokoll import (
    MELDUNGEN_HINWEIS,
    QUELLE_OBERFLAECHE,
    QUELLE_SKRIPT,
    SCHEMA_VERSION,
    Ereignisprotokoll,
    abgleich_zu_dict,
    einstellungsstand_zu_dict,
    fehler_zu_dict,
    frequenzachse_zu_dict,
    schreibe_messprotokoll,
    zeitstempel,
)
from ldv_automation.protokoll.version import BuildInfo

_T = TypeVar("_T")


def _wdh(versuch: int) -> str:
    """Anhang „ (Wiederholung k)“ für Meldungstexte; leer beim ersten Lauf."""
    return f" ({wiederholung_text(versuch)})" if versuch > 1 else ""


def _ruhe(geraetezustand: str | None, stand: GeraeteStand | None) -> bool:
    """Prüft, ob „gestoppt“ und ``GeneratorsOn`` = aus gelesen sind (unlesbar: ``False``)."""
    return (
        geraetezustand == GeraeteZustand.GESTOPPT.value
        and stand is not None
        and stand.generator.generatoren_an is False
    )


def _zu_langsam(text: str, methode: str) -> ZeitlimitFehler:
    """Zeitlimitfehler eines Aufrufs, der zurückkehrte, aber zu lange dauerte (K-U2b)."""
    fehler = ZeitlimitFehler(text, methode=methode)
    fehler.zurueckgekehrt = True
    return fehler


ERWARTETER_MODUS = "Fft"
"""Erfassungsmodus, den der Prototyp nach dem Laden erwartet (Plan P2, M5)."""

TEXT_KEINE_ANREGUNGSSCHNITTSTELLE = "Das Gerät hat keine Anregungsschnittstelle: Scan verweigert"
HINWEIS_SET_LADEN = (
    "Das Laden ersetzt in PSV Messpunkte und 3D-Abgleich durch die der .set (Lademaske)."
)
"""Hinweis an die Oberfläche in der Lesung nach dem Laden einer ``.set`` (M4b, PL-090b 2.2).

Beleg: Ablaufplan 2026-12-03, die Lademaske umfasst Acquisition, Alignment, APS, 2D und 3D."""

EINSTELLUNGEN_HINWEIS = (
    "Zuletzt per setze_einstellungen gesetzt und zurückgelesen, vor dem Start dieser Messung. "
    "'angewendet' gilt nur für die Messung direkt danach, nicht für spätere Messungen: Die "
    "Messung lädt ihre Einstellungsdatei (.set), die diese Werte überschreiben kann. "
    "Maßgeblich für die Messung ist einstellungen_ist."
)

EINSTELLUNGEN_HINWEIS_OHNE_SET = (
    "Messung ohne .set (R-091): Es wird keine Einstellungsdatei geladen, Anfangszustand ist der "
    "PSV-Stand beim Start. Zuletzt per setze_einstellungen gesetzte Werte ('angewendet') bleiben "
    "in PSV stehen, solange sie nicht ein anderer Befehl oder ein Laden ändert; spätere "
    "Änderungen in PSV sind möglich. Maßgeblich für die Messung ist einstellungen_ist. "
    "Messpunkte und Abgleich stammen aus dem PSV-Stand, nicht aus einer .set."
)


@dataclass(frozen=True)
class _GeladeneSet:
    """Zuletzt per ``lade_set`` geladene .set (Pfad, SHA-256 vor dem Laden) und ihr Stand."""

    pfad: str
    sha256: str | None
    veraendert: bool = False

    def hinweis(self) -> str:
        """Protokollhinweis ohne Schemaänderung (ADR-036, Nachtrag 2026-12-10)."""
        hash_text = self.sha256 if self.sha256 is not None else "nicht bestimmbar"
        if self.veraendert:
            return (
                f".set geladen, danach Einstellungen geändert (zuletzt geladen: {self.pfad}, "
                f"sha256 {hash_text})."
            )
        return f"Zuletzt per Steuerung geladene .set: {self.pfad}, sha256 {hash_text}."


QUELLE_EINSTELLUNGEN_SET = "set"
"""Wert von ``einstellungsdatei.quelle`` im Messprotokoll: Einstellungen aus einer .set."""

QUELLE_EINSTELLUNGEN_NEU = "neu"
"""Wert von ``einstellungsdatei.quelle``: ohne .set (Anfangszustand = PSV-Stand, R-091)."""

EINSCHRAENKUNG_VOLLSTAENDIGKEIT = (
    "Vollständigkeit des Scans im Prototyp nicht geprüft (vorzeitig beendeter Scan gilt "
    "als fertig, wenn die Datei existiert)"
)


class DurchgangZustand(Enum):
    """Zustand des Durchgangs (Plan P2, 2.3)."""

    BEREIT = "bereit"
    LAEUFT = "laeuft"
    PAUSE_ANGEFORDERT = "pause_angefordert"
    PAUSIERT = "pausiert"
    WARTET_AUF_BESTAETIGUNG = "wartet_auf_bestaetigung"
    WARTET_AUF_ENTSCHEIDUNG = "wartet_auf_entscheidung"
    ABBRUCH_LAEUFT = "abbruch_laeuft"
    GERAET_UNKLAR = "geraet_unklar"
    BEENDET = "beendet"


_GERAETEWECHSEL_ZUSTAENDE = frozenset(
    {DurchgangZustand.BEREIT, DurchgangZustand.BEENDET, DurchgangZustand.GERAET_UNKLAR}
)
"""Zustände, in denen Trennen und Gerätetausch erlaubt sind (vorher wird eine Probe gestoppt)."""

AKTIVE_ZUSTAENDE = frozenset(
    {DurchgangZustand.LAEUFT, DurchgangZustand.PAUSE_ANGEFORDERT, DurchgangZustand.ABBRUCH_LAEUFT}
)
"""Zustände, in denen die Steuerung ohne Befehl weiterarbeitet."""


class DurchgangErgebnis(Enum):
    """Ergebnis eines beendeten Durchgangs."""

    VOLLSTAENDIG = "vollstaendig"
    ABGEBROCHEN = "abgebrochen"
    GERAET_UNKLAR = "geraet_unklar"


class SpeichernAmGeraetGescheitert(ValueError):  # noqa: N818  (fachlicher Name)
    """Das Speichern der ``.set`` hat das Gerät erreicht (oder erreicht es noch) und gelang nicht.

    Andere ``ValueError`` beim Speichern heißen: Der Befehl wurde vorher abgelehnt, das Gerät weiß
    nichts davon. Die Oberfläche unterscheidet daran, ob ihr Wissen über PSV noch gilt.
    """


class Fehlerentscheidung(Enum):
    """Entscheidung des Nutzers in ``WARTET_AUF_ENTSCHEIDUNG`` (R-019, O1 beantwortet in N6)."""

    WIEDERHOLEN = "wiederholen"
    UEBERSPRINGEN = "ueberspringen"
    ABBRECHEN = "abbrechen"


@dataclass(frozen=True, kw_only=True)
class AblaufKonfiguration:
    """Einstellungen der Ablaufsteuerung.

    Parameters
    ----------
    poll_s : float
        Abfragetakt im Scan in s (Plan M9: 0,5 s, zwischen den Polytec-Beispielen).
    zeitlimit_s : float
        Globales Zeitlimit je Scan in s für Messungen mit ``zeitlimit_s = None``.
        Startwert 600 s ist **nicht belegt**; nach der ersten Messung am Gerät anpassen.
    stop_frist_s : float
        Frist in s, in der nach ``stoppe()`` der Zustand ``GESTOPPT`` erreicht sein muss,
        sonst ``GERAET_UNKLAR``. Annahme, am Gerät einzustellen.
    punktdauer_schaetzung_s : float
        Geschätzte Dauer je Messpunkt in s, solange im Durchgang keine Messung fertig ist.
    einstellungen_sichern : bool
        ``True``: Einstellungen je Messung als ``.einstellungen.set`` sichern (M6, optional).
    abgleich : AbgleichRegel
        Prüfung des Abgleichstatus vor der Messung (R-003b); Standard: aus, keine Grenzen.
    aufruf_grenze_s : float
        Dauert ein einzelner Geräteaufruf länger, gilt das Gerät als unklar
        (``GERAET_UNKLAR``), auch wenn der Aufruf danach normal zurückkehrt
        (Nutzerentscheidung K-U2b). Gemessen wird die Aufrufdauer in der Steuerung mit der
        injizierten Uhr; das funktioniert auch mit einem Adapter, der selbst keinen
        ``ZeitlimitFehler`` auslöst. Ausnahme ``starte_scan``: Dort gilt das Zeitlimit der
        Messung, weil ``ScanEx`` möglicherweise bis zum Scanende blockiert (am Gerät
        unbestätigt). Standardwert 60 s ist eine **unbelegte Annahme, am Montag
        einzustellen**. Getrennt davon warnt die Sitzung schon ab ``aufruf_warnung_s``.
    generator_amplitude_max_v : float or None
        Grenze der eingestellten Generatoramplitude in V (``generator.amplitude_max_v``, PL-090
        M8/M9, ADR-035). **Kein Standardwert.** Höchstens
        :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V` (sonst ``ValueError``).
        Sie ersetzt nie die Pflichteingabe: Bei der Probe (S-40) gilt das Minimum aus dieser Grenze
        (falls gesetzt) und der je Start eingegebenen, im Messweg des Skripts (ADR-051) das Minimum
        mit der Grenze der Skript-Freigabe.
    scan_anlauf_frist_s : float
        So lange darf das Gerät nach der Rückkehr von ``ScanEx`` „gestoppt“ melden, ohne dass der
        Scan nachgewiesen ist (:class:`~ldv_automation.ablauf.scan_anlauf.ScanAnlauf`). Danach wird
        einmal ``Stop`` versucht und das Gerät gilt als unklar. Standardwert 10 s ist eine
        **unbelegte Annahme**, am Gerät zu prüfen.
    scan_ruhe_s : float
        So lange muss die Messdatei bei „gestoppt“ gleich groß bleiben, bevor ein nie als aktiv
        gesehener Scan als fertig gilt. Standardwert
        :data:`~ldv_automation.ablauf.scan_anlauf.SCAN_RUHE_S`, ebenfalls **unbelegte Annahme**.
    achse_rtol : float
        Relative Toleranz für Δf beim Abgleich der Frequenzachse der Messdatei mit der Einstellung
        (R-024); die Linienzahl wird immer exakt verglichen. Standard 1e-6 (Nutzerentscheidung
        2026-12-17); endlich und >= 0, sonst ``ValueError``.
    """

    poll_s: float = 0.5
    zeitlimit_s: float = 600.0
    stop_frist_s: float = 10.0
    punktdauer_schaetzung_s: float = 1.0
    einstellungen_sichern: bool = False
    aufruf_grenze_s: float = 60.0
    abgleich: AbgleichRegel = field(default_factory=AbgleichRegel)
    generator_amplitude_max_v: float | None = None
    achse_rtol: float = ACHSE_RTOL_STANDARD
    scan_anlauf_frist_s: float = 10.0
    scan_ruhe_s: float = SCAN_RUHE_S

    def __post_init__(self) -> None:
        pruefe_toleranz(self.achse_rtol)
        grenze = self.generator_amplitude_max_v
        if grenze is not None and (not ist_endliche_zahl(grenze) or grenze <= 0):
            raise ValueError(
                "AblaufKonfiguration: generator_amplitude_max_v muss endlich und > 0 sein "
                "oder fehlen"
            )
        if grenze is not None and grenze > AMPLITUDE_OBERGRENZE_V:
            raise ValueError(
                f"AblaufKonfiguration: generator_amplitude_max_v {grenze:g} V überschreitet die "
                f"feste Obergrenze {AMPLITUDE_OBERGRENZE_V:g} V"
            )
        for name in (
            "poll_s",
            "zeitlimit_s",
            "stop_frist_s",
            "punktdauer_schaetzung_s",
            "aufruf_grenze_s",
            "scan_anlauf_frist_s",
            "scan_ruhe_s",
        ):
            wert = getattr(self, name)
            if not ist_endliche_zahl(wert) or wert <= 0:
                raise ValueError(f"AblaufKonfiguration: {name} muss endlich und > 0 sein")


@dataclass(frozen=True, kw_only=True)
class DurchgangsAuftrag:
    """Angaben zum Start eines Durchgangs.

    Parameters
    ----------
    name : str
        Durchgangsname (Teil des Ordnernamens).
    messdaten_wurzel : pathlib.Path
        Wurzelordner der Messdaten (muss existieren).
    betriebsart : str
        Text der Betriebsart für Protokolle.
    trockenlauf : bool
        ``True``: nur M1-M6, kein Scan (Status ``trockenlauf``).
    messfreigabe : bool
        ``True``: Die Steuerung setzt zu Beginn die Messfreigabe des Geräts und entzieht
        sie am Ende. Ohne Freigabe verweigert das Gerät jeden Scan.
    messen_bestaetigt : bool
        Ausdrückliche Bestätigung des Durchgangs (Dialog 3.9); Pflicht für ``"messen"``.
    startangaben : tuple of mapping
        Angaben des Startdialogs je Messung (Messpunkte, Generator, Herkunft); stehen im
        Ereignis ``durchgang_start`` (K-U5b).
    quelle : str
        Woher der Durchgang gestartet wurde: ``"oberflaeche"`` oder ``"skript"`` (R-080); steht
        im Ereignis ``durchgang_start`` und in jedem Messprotokoll (Schema 3).
    skript : mapping or None
        Bei ``quelle == "skript"``: ``pfad``, ``sha256`` und ``grund`` der Skriptdatei
        (SK-2); sonst ``None``.
    bei_fehler_ueberspringen : bool
        Haken „bei Fehler überspringen“ (R-019): ``False`` (Standard) hält nach einem Fehler an
        und fragt; ``True`` überspringt gewöhnliche Messfehler. Gerätehänger,
        ``GERAET_UNKLAR`` und die Arten in ``IMMER_ANHALTEN`` halten immer an.
    psv_prozesse : mapping or None
        Ergebnis der Prüfung laufender PSV-Prozesse beim Start (R-002, Paket B3a; Aufbau siehe
        Messprotokoll, Feld ``psv_prozesse``); ``None``: nicht geprüft, das Feld fehlt dann im
        Protokoll.
    skript_freigabe : FreigabeNachweis or None
        Freigabe für eine echte Messung aus dem Skript (R-081, ADR-042); nur mit
        ``quelle == "skript"``. Ein Durchgang in ``MESSEN`` mit ``quelle == "skript"`` startet nur
        mit gültiger Freigabe (zweite Prüfung im Geräte-Thread). Mit Freigabe prüft die Steuerung
        vor jedem Scan, dass kein Generator ausgibt (fail-closed), und begrenzt Wiederholungen
        auf :data:`~ldv_automation.ablauf.freigabe.MAX_WIEDERHOLUNGEN_SKRIPT` je Messung und
        auf überspringbare Fehlerarten.
    oberflaechen_freigabe : OberflaechenFreigabe or None
        Amplitudengrenze aus dem Startdialog; nur mit ``quelle == "oberflaeche"`` und nur in
        ``"messen"``. ``None``: keine Anregung vorgesehen, ein aktiver Generator verweigert den
        Scan.

    Notes
    -----
    Die Steuerung startet nur, wenn ``betriebsart`` beim Ausführen im Geräte-Thread der
    Betriebsart des dann aktiven Geräts entspricht (Korrektur K-U5): Ein Auftrag, der vor
    einem noch ausstehenden Gerätetausch erstellt wurde, wird verworfen.
    """

    name: str
    messdaten_wurzel: Path
    betriebsart: str
    trockenlauf: bool
    messfreigabe: bool
    messen_bestaetigt: bool = False
    startangaben: tuple[Mapping[str, object], ...] = ()
    quelle: str = QUELLE_OBERFLAECHE
    skript: Mapping[str, object] | None = None
    bei_fehler_ueberspringen: bool = False
    psv_prozesse: Mapping[str, object] | None = None
    skript_freigabe: FreigabeNachweis | None = None
    oberflaechen_freigabe: OberflaechenFreigabe | None = None

    def __post_init__(self) -> None:
        if self.quelle not in (QUELLE_OBERFLAECHE, QUELLE_SKRIPT):
            raise ValueError(f"DurchgangsAuftrag: unbekannte Quelle {self.quelle!r}")
        if self.skript_freigabe is not None and self.quelle != QUELLE_SKRIPT:
            raise ValueError("DurchgangsAuftrag: eine Skript-Freigabe gehört zur Quelle 'skript'")
        if self.oberflaechen_freigabe is not None and (
            self.quelle != QUELLE_OBERFLAECHE or self.betriebsart != "messen"
        ):
            raise ValueError(
                "DurchgangsAuftrag: die Amplitudengrenze des Startdialogs gehört zu einem "
                "Durchgang der Oberfläche in der Betriebsart messen"
            )
        if (self.quelle == QUELLE_SKRIPT) != (self.skript is not None):
            raise ValueError("DurchgangsAuftrag: Skriptangaben gehören genau zur Quelle 'skript'")

    @property
    def generator_absichern(self) -> bool:
        """``True``: Vor jedem Scan den Generator prüfen (echte Messung, Skript und Oberfläche)."""
        return self.betriebsart == "messen" and not self.trockenlauf


@dataclass(frozen=True, kw_only=True)
class AblaufEreignis:
    """Ereignis der Steuerung (für Ereignisprotokoll und Sitzung).

    ``art`` ist z. B. ``"durchgang_zustand"`` (``von``, ``nach``), ``"eintrag_zustand"``
    (``eintrag_id``, ``von``, ``nach``), ``"befehl"``, ``"befehl_verworfen"``,
    ``"fehler"``, ``"fehlerentscheidung"``, ``"verbindung"``, ``"durchgang_beendet"``.
    """

    art: str
    text: str
    daten: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class EintragLaufinfo:
    """Laufdaten eines Eintrags (für das Zustandsbild).

    ``nummer`` ist die laufende Nummer im Durchgang (ab 1), ``versuch`` der letzte Versuch.
    """

    nummer: int | None = None
    versuch: int = 1
    zeit_start: datetime | None = None
    zeit_ende: datetime | None = None
    messdatei: str | None = None
    protokolldatei: str | None = None
    fehlerart: str | None = None
    fehlertext: str | None = None
    uebersprungen: bool = False
    trockenlauf: bool = False


@dataclass(frozen=True, kw_only=True)
class FortschrittStand:
    """Fortschritt der laufenden Messung (R-031).

    ``anteil`` liegt in 0 … 1 oder ist ``None`` (unbestimmt). ``geschaetzt`` ist ``True``
    bei Zeitschätzung (Plan 5.3). Zeiten in s.
    """

    messung_id: UUID
    anteil: float | None
    geschaetzt: bool
    quelle: str
    restzeit_s: float | None
    zeitlimit_rest_s: float


@dataclass(frozen=True, kw_only=True)
class AblaufStand:
    """Unveränderliche Momentaufnahme der Steuerung."""

    durchgang: DurchgangZustand
    ergebnis: DurchgangErgebnis | None
    betriebsart: str
    verbindung: GeraeteInfo | None
    laufinfo: Mapping[UUID, EintragLaufinfo]
    fortschritt: FortschrittStand | None
    fehler_offen: str | None
    fehler_eintrag_id: UUID | None
    pausenpunkt_id: UUID | None
    durchgang_id: UUID | None
    durchgangsordner: Path | None
    fehlerstrategie: str
    bei_fehler_ueberspringen: bool
    trockenlauf_ok: bool
    trockenlauf_messung: Messung | None
    geraet_verloren: bool
    interner_fehler: str | None
    durchgang_eintraege: tuple[UUID, ...] = ()
    """IDs der Messungen, die der aktuelle bzw. letzte Durchgang beansprucht hat."""
    durchgang_bilanz: tuple[UUID, ...] = ()
    """Messungen des beendeten Durchgangs: beansprucht oder bei Ende noch wartend (B2)."""
    standard_zeitlimit_s: float = 600.0
    """Zeitlimit in s für Messungen ohne eigenes Limit."""
    geraete_stand: GeraeteStand | None = None
    """Zuletzt gelesener Gerätestand (Verbinden bzw. nach dem letzten Laden)."""
    einstellungs_kenntnis: Mapping[str, EinstellungsKenntnis] = field(default_factory=dict)
    """Je Einstellungsdatei (Schlüssel :func:`pfad_schluessel`) das nach dem Laden Gelesene."""
    geraete_herkunft: Herkunft | None = None
    """Herkunft des aktuell verbundenen Geräts; ``None`` ohne Verbindung oder verloren."""
    einstellungen_ergebnis: EinstellungsErgebnis | None = None
    """Ergebnis der letzten Anfrage :meth:`Steuerung.setze_einstellungen` (R-090, M4)."""
    einstellungen_lesung: EinstellungsLesung | None = None
    """Letzte Lesung (:meth:`Steuerung.lies_einstellungen`, :meth:`Steuerung.lade_set`)."""
    probe: ProbeStatus = field(default_factory=ProbeStatus)
    """Status der Probe-Anregung (PL-090 M9); Lesungen im Takt werden live aktualisiert."""
    probe_aktiv: bool = False
    """``True``, solange die Anregung nicht ``AUS`` ist (auch ``FEHLER``, Fenster offen)."""
    probe_messpunkt: int | None = None
    """Gewählter Messpunkt der Probe (1-basiert); ``None``: keiner."""
    probe_moeglich: ProbeMoeglich = field(default_factory=lambda: ProbeMoeglich(False))
    """Ausgrau-Bedingungen der Probe (:func:`~ldv_automation.ablauf.probe.probe_moeglich`)."""
    probe_befehle_fertig: int = 0
    """Anzahl der abgeschlossenen Probe-Befehle (Start/Stopp), Gegenstück zu den Rückgaben."""
    trockenlauf_durchgang_id: UUID | None = None
    """Durchgang des gemerkten Trockenlaufs der ersten Messung (für das Protokoll R-081)."""
    psv_dialog_offen: bool | None = None
    """Stand des letzten Zugriffs, **nicht live**: ``True``, wenn er an gesperrten Einstellungen
    scheiterte, ``False``, wenn ein Schreib-, Lade- oder Speicherzugriff gelang (erfolgreiches
    Lesen ändert nichts), ``None`` (unbekannt) nach Verbinden, Trennen, Gerätewechsel und
    Verlust des
    Geräts."""
    ruhe_gelesen: bool = False
    """``True``, wenn an der bestehenden Verbindung ``GESTOPPT`` und ``GeneratorsOn`` = aus gelesen
    wurden (beim Verbinden oder Zurücklesen); unlesbar zählt nicht. Hebt den Merker „Gerät
    unklar“ der Betriebssperre auf (Sitzung)."""


# --- Befehle -----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Start:
    auftrag: DurchgangsAuftrag


@dataclass(frozen=True)
class _Einfach:
    art: str  # pause, fortsetzen, abbrechen, bestaetigen, quittieren, verbinden, trennen


@dataclass(frozen=True)
class _Entscheidung:
    entscheidung: Fehlerentscheidung


@dataclass(frozen=True)
class _Tausch:
    erzeuger: Callable[[], Messgeraet]
    betriebsart: str


@dataclass(frozen=True)
class _Einstellungen:
    anfrage: int
    soll: Mapping[str, object]


@dataclass(frozen=True)
class _Lesen:
    anfrage: int


@dataclass(frozen=True)
class _LadeSet:
    anfrage: int
    pfad: str


@dataclass(frozen=True)
class _SpeichereSet:
    pfad: str
    ergebnis: Future[None]


@dataclass(frozen=True)
class _ProbeStart:
    anfrage: int
    auftrag: AnregungsAuftrag
    amplitude_max_v: float | None


@dataclass(frozen=True)
class _ProbeStopp:
    anfrage: int


_Befehl: TypeAlias = (
    _Start
    | _Einfach
    | _Entscheidung
    | _Tausch
    | _Einstellungen
    | _Lesen
    | _LadeSet
    | _SpeichereSet
    | _ProbeStart
    | _ProbeStopp
)


# --- laufende Messung --------------------------------------------------------------------


@dataclass
class _Aktiv:
    messung: Messung
    position: int
    nummer: int
    basis: str
    zielpfad: Path
    protokollpfad: Path
    zeit_start: datetime
    t_start_s: float
    zeitlimit_s: float
    t_scan_s: float | None = None
    scan_gestartet: bool = False
    phase: str = "vorbereitung"  # vorbereitung | scan | stop
    anlauf: ScanAnlauf | None = None  # Nachweis, dass der Scan läuft bzw. lief (M5)
    stop_grund: str | None = None  # abbruch | zeitlimit | fehler | anlauf
    stop_gesendet: bool = False
    t_stop_s: float | None = None
    fehler: tuple[FehlerArt, str, BaseException | None] | None = None
    ursache: tuple[FehlerArt, str] | None = None  # Fehler, dessen Abschluss gerade läuft
    ursache_vor_unterbrechung: tuple[FehlerArt, str] | None = None  # danach kam Strg+C
    einstellungsdatei_sha256: str | None = None
    einstellungsdatei_kennung: DateiKennung | None = None
    geaenderte: list[dict[str, object]] = field(default_factory=list)
    einstellungen_ist: dict[str, object] | None = None
    achsenabgleich: dict[str, object] | None = None  # R-024, nur nach erfolgreichem Scan
    abgleich: AbgleichStand | None = None
    abgleich_grund: str | None = None
    abgleich_zeit: dict[str, str] | None = None
    abgleich_lesen_begonnen: bool = False
    abgleich_gate_gelaufen: bool = False
    messpunkte: int | None = None
    meldungen: list[dict[str, object]] = field(default_factory=list)
    fortschritt_quelle: str = "zeitschaetzung"
    anregung: AnregungsAuftrag | None = None  # Anregung im Messweg (ADR-051), aus den Parametern
    anregung_grenze_v: float | None = None
    messanregung: dict[str, object] | None = None  # Protokollfeld ``messanregung``


def _hinweis(eintrag: Messung | Pausenpunkt) -> str | None:
    """Hinweis je Eintrag für die Durchgangszusammenfassung."""
    if eintrag.zustand.value != "wartend":
        return None
    if isinstance(eintrag, Messung) and eintrag.versuch > 1:
        return (
            f"{wiederholung_text(eintrag.versuch)} nicht gestartet; "
            "frühere Versuche siehe Messprotokolle"
        )
    return "nicht gestartet"


class Steuerung:
    """Zustandsmaschine eines Durchgangs.

    Parameters
    ----------
    warteschlange : Warteschlange
        Einträge; wird von der Sitzung parallel bearbeitet.
    geraet : Messgeraet or None
        Gerät bzw. Simulator. ``None``: Das Gerät wird später per :meth:`tausche_geraet`
        im Geräte-Thread erzeugt (COM-Objekte gehören dem Thread, der sie anlegt).
    betriebsart : str
        Text der Betriebsart des Geräts (für Protokolle und Zustandsbild).
    uhr : Uhr
        Zeitquelle (Testuhr in Tests).
    build_info : BuildInfo
        Versionsangaben für die Protokolle.
    fehlerstrategie : Fehlerstrategie
        Feste Vorgabe des Fehlerverhaltens (Tests). Ohne sie wählt jeder Durchgang nach
        ``DurchgangsAuftrag.bei_fehler_ueberspringen`` zwischen :class:`PausierenUndNachfragen`
        (Standard) und :class:`UeberspringenBeiFehler`.
    konfiguration : AblaufKonfiguration
        Takt, Zeitlimit, Fristen.
    bei_ereignis : callable or None
        Wird für jedes Ereignis aufgerufen (im Thread, der ``schritt`` aufruft).
    konfiguration_info : mapping or None
        Herkunft und Werte der Konfigurationsdatei (K-U5); steht in jedem Messprotokoll
        (Feld ``konfiguration``) und im Ereignis ``durchgang_start``.
    probe_haken : ProbeHaken or None
        Prüfung der Probe-Anregung (Betriebssperre). Ohne sie bleibt die Probe gesperrt
        (fail-closed).
    benachrichtigung : bool
        ``True``: Die Steuerung meldet die Anlässe der Benachrichtigung (R-025) als Ereignis
        ``benachrichtigung`` (Daten ``anlass``, ``messung``, ``durchgang``); den Versand übernimmt
        die Sitzung. Trockenläufe melden nie. Standard ``False``: keine Ereignisse, Verhalten wie
        bisher.
    achsenleser : callable or None
        Liest die Frequenzachse einer Messdatei (Pfad -> :class:`DateiAchse`) für den Abgleich
        nach dem Scan (R-024). ``ablauf`` importiert die Auswertung nicht; den Leser setzt die
        Kompositionswurzel ein. ``None``: kein Abgleich (Protokollfeld ``achsenabgleich`` und
        Ereignisse fehlen, Verhalten wie bisher).
    """

    def __init__(
        self,
        *,
        warteschlange: Warteschlange,
        geraet: Messgeraet | None,
        betriebsart: str,
        uhr: Uhr,
        build_info: BuildInfo,
        fehlerstrategie: Fehlerstrategie | None = None,
        konfiguration: AblaufKonfiguration | None = None,
        bei_ereignis: Callable[[AblaufEreignis], None] | None = None,
        konfiguration_info: Mapping[str, object] | None = None,
        probe_haken: ProbeHaken | None = None,
        benachrichtigung: bool = False,
        achsenleser: Callable[[Path], DateiAchse] | None = None,
    ) -> None:
        self._achsenleser = achsenleser
        self._benachrichtigung = benachrichtigung
        self._abbruch_gemeldet = False  # Abbruch schon als Messungsnachricht gemeldet (R-025)
        self._protokoll_sperre = threading.Lock()  # Worker der Benachrichtigung schreiben mit
        self._konfig_info = dict(konfiguration_info) if konfiguration_info is not None else None
        self._ws = warteschlange
        self._geraet = geraet
        self._betriebsart = betriebsart
        self._uhr = uhr
        self._build = build_info
        self._strategie_vorgabe = fehlerstrategie
        self._strategie: Fehlerstrategie = fehlerstrategie or PausierenUndNachfragen()
        self._konf = konfiguration or AblaufKonfiguration()
        self._bei_ereignis = bei_ereignis
        self._befehle: queue.Queue[_Befehl] = queue.Queue()
        self._signal = threading.Event()
        self._sperre = threading.RLock()
        self._thread: threading.Thread | None = None
        self._thread_ende = threading.Event()

        self._zustand = DurchgangZustand.BEREIT
        self._ergebnis: DurchgangErgebnis | None = None
        self._verbindung: GeraeteInfo | None = None
        self._laufinfo: dict[UUID, EintragLaufinfo] = {}
        self._fortschritt: FortschrittStand | None = None
        self._fehler_offen: str | None = None
        self._fehler_eintrag_id: UUID | None = None
        self._pausenpunkt_id: UUID | None = None
        self._pause_vorgemerkt = False
        self._auftrag: DurchgangsAuftrag | None = None
        self._durchgang_id: UUID | None = None
        self._ordner: Path | None = None
        self._ereignisprotokoll: Ereignisprotokoll | None = None
        self._nummern: dict[UUID, int] = {}
        self._grundnamen: dict[UUID, str] = {}
        self._bilanz: tuple[UUID, ...] = ()
        self._punktdauer_s: float | None = None
        self._freigabe_gesetzt = False
        self._trockenlauf_messung: Messung | None = None
        self._trockenlauf_durchgang_id: UUID | None = None
        self._skript_freigabe_feld: dict[str, object] | None = None
        self._erste_trockenmessung = True
        self._letzter_abgleich_hinweis: str | None = None
        self._interner_fehler: str | None = None
        self._geraete_stand: GeraeteStand | None = None
        self._kenntnis: dict[str, EinstellungsKenntnis] = {}
        self._einstellungen_anfrage = 0
        self._einstellungen_ergebnis: EinstellungsErgebnis | None = None
        self._einstellungen_gesetzt: dict[str, object] | None = None
        self._geladene_set: _GeladeneSet | None = None  # per lade_set geladen (K-A3, ADR-036)
        self._einstellungen_lesung: EinstellungsLesung | None = None
        self._psv_dialog_offen: bool | None = None
        self._geraet_nr = 0
        self._aufruf_haengt = False
        self._geraet_verloren = False
        self._ruhe_gelesen = False
        self._durchgang_offen = False
        self._aktiv: _Aktiv | None = None
        self._probe_haken = probe_haken or ProbeHaken()
        self._probe = ProbeLauf(
            uhr=uhr,
            aufruf=self._aufruf,
            alarm=self._probe_alarm,
            poll_s=self._konf.poll_s,
            stop_frist_s=self._konf.stop_frist_s,
        )
        self._messanregung: Messanregung | None = None  # offenes Anregungsfenster der Messung
        # Unterbrechung (Strg+C) im Nachlauf: Kennung, damit sie nicht mit dem Fenster verloren
        # geht; ``_nachlauf_offen`` ist der Text, wenn der Generator nicht als aus bestätigt ist.
        self._nachlauf_unterbrochen = False
        self._nachlauf_offen: str | None = None
        # Ab dem Öffnen des Anregungsfensters, bis der Nachlauf „Generator aus“ gelesen hat; nach
        # einem gescheiterten Nachlauf, bis die Klärung ihn liest (:meth:`_merke_ruhe`)
        self._generator_unbestaetigt = False
        self._unbestaetigt_art = betriebsart  # Betriebsart, in der es dazu kam
        self._probe_anfrage = 0
        self._probe_fertig = 0
        self._probe_messpunkt: int | None = None
        self._probe_einstellungen_ok = False
        self._probe_letzte_phase = ""

    # --- Lesen -------------------------------------------------------------------------

    @property
    def warteschlange(self) -> Warteschlange:
        """Die bearbeitete Warteschlange."""
        return self._ws

    @property
    def geraet(self) -> Messgeraet:
        """Das angesteuerte Gerät.

        Raises
        ------
        RuntimeError
            Wenn noch kein Gerät erzeugt wurde.
        """
        geraet = self._geraet
        if geraet is None:
            raise RuntimeError("Steuerung: kein Gerät vorhanden")
        return geraet

    @property
    def geraet_oder_none(self) -> Messgeraet | None:
        """Das Gerät oder ``None`` (ein Lesezugriff, für andere Threads geeignet)."""
        return self._geraet

    def verwerfe_trockenlauf(self) -> None:
        """Entzieht die Trockenlauf-Freischaltung (z. B. nach Laden einer Warteschlange)."""
        with self._sperre:
            self._trockenlauf_messung = None
            self._trockenlauf_durchgang_id = None

    @property
    def generator_amplitude_max_v(self) -> float | None:
        """Konfigurierte Amplitudengrenze in V (``None``: nicht gesetzt; nie ein Standardwert)."""
        return self._konf.generator_amplitude_max_v

    @property
    def standard_zeitlimit_s(self) -> float:
        """Zeitlimit in s für Messungen ohne eigenes Limit."""
        return self._konf.zeitlimit_s

    def _herkunft(self) -> Herkunft | None:
        """Herkunft des verbundenen, nicht verlorenen Geräts (unter der Sperre aufrufen)."""
        if self._verbindung is None or self._geraet_verloren:
            return None
        return Herkunft(
            geraet_nr=self._geraet_nr,
            betriebsart=self._betriebsart,
            lademaske=self._verbindung.lademaske,
            psv_prozesse=self._verbindung.hardware.get("psv_prozesse"),
        )

    def setze_standard_zeitlimit(self, zeitlimit_s: float) -> None:
        """Setzt das Standard-Zeitlimit (gilt ab der nächsten gestarteten Messung).

        Raises
        ------
        ValueError
            Wenn der Wert nicht endlich und > 0 ist.
        """
        neu = replace(self._konf, zeitlimit_s=zeitlimit_s)  # prüft in __post_init__
        with self._sperre:
            self._konf = neu

    @property
    def hat_geraet(self) -> bool:
        """Gibt an, ob ein Gerät vorhanden ist."""
        return self._geraet is not None

    @property
    def betriebsart(self) -> str:
        """Betriebsart des aktuellen Geräts (Text)."""
        return self._betriebsart

    def setze_warteschlange(self, warteschlange: Warteschlange) -> None:
        """Ersetzt die Warteschlange (z. B. nach dem Laden einer Datei).

        Raises
        ------
        ValueError
            Wenn ein Durchgang läuft oder noch Befehle ausstehen.
        """
        with self._sperre:
            if self._zustand not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET):
                raise ValueError(
                    f"Warteschlange kann im Zustand {self._zustand.value} nicht ersetzt werden"
                )
            if not self._befehle.empty():
                raise ValueError(
                    "Warteschlange kann bei ausstehenden Befehlen nicht ersetzt werden"
                )
            self._ws = warteschlange
            self._laufinfo = {}

    @property
    def zustand(self) -> DurchgangZustand:
        """Aktueller Durchgangszustand."""
        return self._zustand

    def ist_aktiv(self) -> bool:
        """Gibt an, ob der Durchgang ohne Befehl weiterarbeitet (``LAEUFT`` u. a.)."""
        return self._zustand in AKTIVE_ZUSTAENDE

    def momentaufnahme(self) -> AblaufStand:
        """Thread-sichere Momentaufnahme (blockiert nicht durch Geräteaufrufe)."""
        with self._sperre:
            return AblaufStand(
                durchgang=self._zustand,
                ergebnis=self._ergebnis,
                betriebsart=self._betriebsart,
                verbindung=self._verbindung,
                laufinfo=dict(self._laufinfo),
                fortschritt=self._fortschritt,
                fehler_offen=self._fehler_offen,
                fehler_eintrag_id=self._fehler_eintrag_id,
                pausenpunkt_id=self._pausenpunkt_id,
                durchgang_id=self._durchgang_id,
                durchgangsordner=self._ordner,
                fehlerstrategie=self._strategie.bezeichnung,
                bei_fehler_ueberspringen=isinstance(self._strategie, UeberspringenBeiFehler),
                trockenlauf_ok=self._trockenlauf_messung is not None,
                trockenlauf_messung=self._trockenlauf_messung,
                geraet_verloren=self._geraet_verloren,
                interner_fehler=self._interner_fehler,
                durchgang_eintraege=tuple(self._nummern),
                durchgang_bilanz=self._bilanz,
                standard_zeitlimit_s=self._konf.zeitlimit_s,
                geraete_stand=self._geraete_stand,
                einstellungs_kenntnis=dict(self._kenntnis),
                geraete_herkunft=self._herkunft(),
                einstellungen_ergebnis=self._einstellungen_ergebnis,
                einstellungen_lesung=self._einstellungen_lesung,
                probe=self._probe.status,
                probe_aktiv=self._probe.aktiv,
                probe_messpunkt=self._probe_messpunkt,
                probe_moeglich=self.probe_moeglich(),
                probe_befehle_fertig=self._probe_fertig,
                psv_dialog_offen=self._psv_dialog_offen,
                ruhe_gelesen=self._ruhe_gelesen
                and self._verbindung is not None
                and not self._geraet_verloren,
                trockenlauf_durchgang_id=self._trockenlauf_durchgang_id,
            )

    # --- Befehle (aus jedem Thread) ----------------------------------------------------

    def _sende(self, befehl: _Befehl) -> None:
        self._befehle.put(befehl)
        self._signal.set()

    def starte(self, auftrag: DurchgangsAuftrag) -> None:
        """Befehl: Durchgang starten (nur aus ``BEREIT`` mit Verbindung)."""
        self._sende(_Start(auftrag))

    def pausiere(self) -> None:
        """Befehl: nach der laufenden Messung anhalten (R-018)."""
        self._sende(_Einfach("pause"))

    def setze_fort(self) -> None:
        """Befehl: pausierten Durchgang fortsetzen."""
        self._sende(_Einfach("fortsetzen"))

    def brich_ab(self) -> None:
        """Befehl: Durchgang abbrechen; die laufende eigene Messung wird gestoppt."""
        self._sende(_Einfach("abbrechen"))

    def bestaetige(self) -> None:
        """Befehl: erreichten Pausenpunkt bestätigen (R-017)."""
        self._sende(_Einfach("bestaetigen"))

    def entscheide(self, entscheidung: Fehlerentscheidung) -> None:
        """Befehl: Fehlerentscheidung (R-019, O1 beantwortet in N6)."""
        self._sende(_Entscheidung(entscheidung))

    def quittiere(self) -> None:
        """Befehl: beendeten Durchgang quittieren (``BEENDET -> BEREIT``)."""
        self._sende(_Einfach("quittieren"))

    def setze_einstellungen(self, soll: Mapping[str, object]) -> int:
        """Befehl: Einstellungen setzen, zurücklesen und vergleichen (R-090, nur Modus FFT).

        Läuft im Geräte-Thread; das Ergebnis steht danach in
        :attr:`AblaufStand.einstellungen_ergebnis` (``anfrage`` = Rückgabewert) und im Ereignis
        ``einstellungen``. Geschrieben wird nur ohne laufenden Durchgang, mit Verbindung und im
        Gerätezustand ``GESTOPPT`` (siehe :mod:`ldv_automation.ablauf.einstellungen`); sonst
        entsteht ein Ergebnis mit Status ``abgelehnt`` und nichts wird geschrieben.

        Returns
        -------
        int
            Laufende Nummer der Anfrage.
        """
        with self._sperre:
            self._einstellungen_anfrage += 1
            nummer = self._einstellungen_anfrage
        self._sende(_Einstellungen(nummer, dict(soll)))
        return nummer

    def lies_einstellungen(self) -> int:
        """Befehl: Gesamtstand der Einstellungen lesen, ohne zu schreiben (PL-090b, M4b).

        Läuft im Geräte-Thread; das Ergebnis steht danach in
        :attr:`AblaufStand.einstellungen_lesung` (``anfrage`` = Rückgabewert) und im Ereignis
        ``einstellungslesung``. Gelesen wird nur ohne laufenden Durchgang und ohne eigene
        Messung, mit Verbindung und mit verwendbarem Gerät; sonst entsteht eine Lesung mit
        ``ok = False`` und es gibt keinen Gerätezugriff. Bei fremder Messung ist Lesen erlaubt
        (rein lesend); der Gerätezustand steht in der Lesung.

        Returns
        -------
        int
            Laufende Nummer der Anfrage (gleiche Zählung wie :meth:`setze_einstellungen`).
        """
        with self._sperre:
            self._einstellungen_anfrage += 1
            nummer = self._einstellungen_anfrage
        self._sende(_Lesen(nummer))
        return nummer

    def lade_set(self, pfad: str) -> int:
        """Befehl: ``.set`` laden und den Stand zurücklesen (PL-090b, M4b).

        Vorbedingungen wie :meth:`lies_einstellungen`, zusätzlich Gerätezustand ``GESTOPPT``
        unmittelbar vor dem Laden (fail-closed, kein Laden bei fremder Messung). Das Ergebnis
        steht wie bei :meth:`lies_einstellungen` in :attr:`AblaufStand.einstellungen_lesung`.
        Ein Fehler beim Laden ergibt ``ok = False``; der Stand wird danach trotzdem gelesen
        (Teilzustand möglich).

        Returns
        -------
        int
            Laufende Nummer der Anfrage.
        """
        with self._sperre:
            self._einstellungen_anfrage += 1
            nummer = self._einstellungen_anfrage
        self._sende(_LadeSet(nummer, pfad))
        return nummer

    def speichere_set(self, pfad: str) -> Future[None]:
        """Befehl: aktuellen PSV-Stand als ``.set`` speichern (PL-090b, M4b).

        Läuft im Geräte-Thread. Vorbedingungen wie :meth:`lade_set` (Ruhe, verbunden, Gerät
        nicht verloren, ``GESTOPPT``). Das Future endet mit ``None`` oder mit einem
        :class:`ValueError` (Klartext, Ursache in ``__cause__``). Wird das Future vor Beginn des
        Befehls abgebrochen (``cancel``), wird nichts gespeichert.

        Returns
        -------
        concurrent.futures.Future
            Ergebnis des Speicherns.
        """
        ergebnis: Future[None] = Future()
        self._sende(_SpeichereSet(pfad, ergebnis))
        return ergebnis

    # --- Probe-Anregung (PL-090 M9, R-092, ADR-035) -------------------------------------

    def setze_probe_messpunkt(self, nummer: int | None) -> None:
        """Wählt den Messpunkt der Probe (nur die Auswahl der Software; kein Gerätezugriff).

        Die Software schreibt den Messpunkt **nicht** ins Gerät und schaltet keinen Laser; beides
        stellt der Nutzer in PSV selbst ein. Die Angabe steht im Protokoll der Probe.

        Parameters
        ----------
        nummer : int or None
            Messpunkt, 1-basiert, höchstens die vom Gerät gemeldete Anzahl; ``None`` hebt die
            Auswahl auf.

        Raises
        ------
        ValueError
            Bei laufender Probe, im Zustand ``GERAET_UNKLAR`` (Gerät verloren), bei unbekannter
            bzw. nicht positiver Punktzahl des Geräts oder einer Nummer außerhalb
            ``1 ... Anzahl``.
        """
        with self._sperre:
            if self._zustand is DurchgangZustand.GERAET_UNKLAR or self._geraet_verloren:
                raise ValueError(
                    "Messpunkt der Probe ist nicht wählbar: Gerät unklar (PSV prüfen, dann "
                    "trennen und neu verbinden)"
                )
            if self._probe.aktiv:
                raise ValueError("Messpunkt der Probe ist bei aktiver Anregung nicht änderbar")
            if nummer is None:
                self._probe_messpunkt = None
                return
            if isinstance(nummer, bool) or not isinstance(nummer, int):
                raise ValueError(f"Messpunkt muss eine ganze Zahl sein, erhalten {nummer!r}")
            stand = self._geraete_stand
            anzahl = stand.messpunkte if stand is not None else None
            if anzahl is None or anzahl < 1:
                raise ValueError(
                    "Anzahl der Messpunkte ist unbekannt oder 0: kein Messpunkt wählbar "
                    "(.set mit Messpunkten laden bzw. Verbindung prüfen)"
                )
            if not 1 <= nummer <= anzahl:
                raise ValueError(f"Messpunkt {nummer} außerhalb 1 ... {anzahl}")
            self._probe_messpunkt = nummer

    def probe_moeglich(self) -> ProbeMoeglich:
        """Ausgrau-Bedingungen der Probe-Anregung (thread-sicher, ohne Geräteaufruf)."""
        return _probe_moeglich(self._probe_voraussetzungen())

    def _probe_voraussetzungen(self) -> ProbeVoraussetzungen:
        haken = self._probe_haken
        sperre_ok = False
        if haken.sperre_gehalten is not None:
            try:
                sperre_ok = bool(haken.sperre_gehalten())
            except Exception:  # eine fehlerhafte Prüfung sperrt (fail-closed)
                sperre_ok = False
        return ProbeVoraussetzungen(
            einstellungen_gesetzt=self._probe_einstellungen_ok,
            messpunkt_gesetzt=self._probe_messpunkt is not None,
            verbunden=(
                self._verbindung is not None
                and self._geraet is not None
                and not self._geraet_verloren
            ),
            ruhe=(
                self._zustand in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET)
                and self._aktiv is None
                and not self._probe.aktiv
            ),
            betriebssperre_gehalten=sperre_ok,
        )

    def probe_start(self, auftrag: AnregungsAuftrag, *, amplitude_max_v: float | None) -> int:
        """Befehl: Probe-Anregung starten (nur über die Zustandsmaschine :class:`Anregung`).

        Läuft im Geräte-Thread; das Ergebnis steht in :attr:`AblaufStand.probe` und im Ereignis
        ``probe``. Jede Sperre (:func:`probe_moeglich`, Amplitudengrenze,
        Betriebssperre) lehnt ohne Geräteaufruf ab (Phase ``gesperrt``).

        Parameters
        ----------
        auftrag : AnregungsAuftrag
            Sollwerte der Probe.
        amplitude_max_v : float or None
            Vom Nutzer eingegebene Amplitudengrenze in V (Pflicht, kein Standardwert, S-40);
            ``None`` oder ungültig: Phase ``gesperrt``. Eine Grenze der Konfiguration wirkt
            zusätzlich (Minimum, :func:`~ldv_automation.ablauf.probe.probe_grenze`).

        Returns
        -------
        int
            Nummer des Befehls; abgeschlossen, wenn :attr:`AblaufStand.probe_befehle_fertig`
            sie erreicht.
        """
        with self._sperre:
            self._probe_anfrage += 1
            nummer = self._probe_anfrage
        self._sende(_ProbeStart(nummer, auftrag, amplitude_max_v))
        return nummer

    def probe_stopp(self) -> int:
        """Befehl: Probe-Anregung stoppen (gehärteter Stoppweg; ohne Anregung ohne Wirkung).

        Returns
        -------
        int
            Nummer des Befehls (siehe :meth:`probe_start`).
        """
        with self._sperre:
            self._probe_anfrage += 1
            nummer = self._probe_anfrage
        self._sende(_ProbeStopp(nummer))
        return nummer

    @property
    def aufruf_grenze_s(self) -> float:
        """Grenze in s für einen einzelnen Geräteaufruf (:class:`AblaufKonfiguration`)."""
        return self._konf.aufruf_grenze_s

    @property
    def generator_unbestaetigt(self) -> bool:
        """``True``, solange der Generator noch ausgeben kann (Messung oder Probe).

        Vom Öffnen des Anregungsfensters, bis der Nachlauf bzw. Stoppweg ihn als aus gelesen hat;
        nach einem gescheiterten Nachlauf bleibt der Wert ``True`` (fail-closed), bis „gestoppt“
        und „Generator aus“ beim Verbinden oder Zurücklesen gelesen sind. Ein Simulator bestätigt
        nie eine echte PSV.
        """
        return self._generator_unbestaetigt or self._probe.aktiv

    @property
    def stop_frist_s(self) -> float:
        """Frist in s, bis ``Stop`` greifen muss (:class:`AblaufKonfiguration`)."""
        return self._konf.stop_frist_s

    def abbruch_frist_s(self) -> float:
        """Zeit in s, die Abbrechen samt Nachlauf der Anregung regulär brauchen kann.

        Einmal ``stop_frist_s`` für die Stop-Phase, einmal für das Warten im Nachlauf. Bei
        unbestätigtem Generator kommt ``aufruf_grenze_s`` hinzu, damit ein langsamer Geräteaufruf
        noch zurückkehren und der Nachlauf danach abschalten kann. Ist der Scanstart noch nicht
        nachgewiesen, kommt die Anlauffrist hinzu. Der Wert ändert sich mit
        :attr:`generator_unbestaetigt` und dem Scanstart: Wer wartet, fragt ihn laufend neu ab.
        """
        frist_s = 2.0 * self._konf.stop_frist_s + self._anlauf_rest_s()
        if self.generator_unbestaetigt:
            frist_s += self._konf.aufruf_grenze_s
        return frist_s

    def nachlauf_frist_s(self) -> float:
        """Zeit in s, die ein Nachlauf der Anregung bis zum Abschalten regulär warten kann."""
        return self._konf.stop_frist_s + self._anlauf_rest_s()

    def _anlauf_rest_s(self) -> float:
        aktiv = self._aktiv
        anlauf = aktiv.anlauf if aktiv is not None else None
        return anlauf.fenster_s if anlauf is not None and anlauf.offen else 0.0

    @property
    def thread_laeuft(self) -> bool:
        """``True``, solange der Geräte-Thread läuft (:meth:`starte_thread`)."""
        thread = self._thread
        return thread is not None and thread.is_alive()

    def verbinde(self) -> None:
        """Befehl: mit dem Gerät verbinden (nur ohne laufenden Durchgang)."""
        self._sende(_Einfach("verbinden"))

    def trenne(self) -> None:
        """Befehl: Verbindung trennen (ohne laufenden Durchgang oder in ``GERAET_UNKLAR``)."""
        self._sende(_Einfach("trennen"))

    def tausche_geraet(self, erzeuger: Callable[[], Messgeraet], betriebsart: str) -> None:
        """Befehl: altes Gerät trennen, neues im Geräte-Thread erzeugen (Betriebsart wechseln).

        Nur ohne laufenden Durchgang (``BEREIT``, ``BEENDET``) bzw. in ``GERAET_UNKLAR``
        (dann wird das alte Gerät nicht mehr angesprochen).
        """
        self._sende(_Tausch(erzeuger, betriebsart))

    # --- Takt --------------------------------------------------------------------------

    def braucht_takt(self) -> bool:
        """Gibt an, ob vor dem nächsten Schritt ``poll_s`` gewartet werden soll."""
        aktiv = self._aktiv
        return aktiv is not None and aktiv.phase in ("scan", "stop") and self.ist_aktiv()

    def schritt(self) -> None:
        """Eine Arbeitseinheit: anstehende Befehle verarbeiten *oder* den Ablauf weiterschalten.

        Gab es Befehle, endet der Schritt nach ihrer Verarbeitung; der Ablauf geht im
        nächsten Schritt weiter.

        Ein unerwarteter interner Fehler führt nicht in eine Sackgasse: Er wird sichtbar
        gemacht (``GERAET_UNKLAR``, :attr:`AblaufStand.interner_fehler`), der laufende
        Eintrag wird ``FEHLER``, die Messfreigabe entzogen, und weitere Befehle (Trennen,
        Gerät tauschen, Quittieren) werden verarbeitet.
        """
        try:
            self._schritt()
        except Exception:  # Letzte Linie: sichtbar machen statt den Geräte-Thread zu verlieren
            self._behandle_internen_fehler(traceback.format_exc())
        except BaseException:  # KeyboardInterrupt u. ä.: Anregung abschalten, dann weiterreichen
            self._unterbrechung_nachlauf()
            raise

    def _schritt(self) -> None:
        befehle = False
        while True:
            try:
                befehl = self._befehle.get_nowait()
            except queue.Empty:
                break
            befehle = True
            self._verarbeite(befehl)
        if befehle:
            return
        self._probe_takt()
        if not self.ist_aktiv():
            return
        aktiv = self._aktiv
        if aktiv is not None:
            self._pruefe_scan(aktiv)
            return
        if self._zustand is DurchgangZustand.PAUSE_ANGEFORDERT:
            self._wechsle(DurchgangZustand.PAUSIERT)
            return
        if self._zustand is DurchgangZustand.ABBRUCH_LAEUFT:
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
            return
        self._starte_naechsten()

    def bis_ruhe(self, max_schritte: int = 100_000) -> None:
        """Arbeitet synchron, bis der Durchgang auf einen Befehl wartet oder endet.

        Für Tests und Selbsttest mit Testuhr. Wartet zwischen Abfragen per ``uhr.sleep``.

        Raises
        ------
        RuntimeError
            Wenn nach ``max_schritte`` Schritten keine Ruhe erreicht ist.
        """
        try:
            for _ in range(max_schritte):
                self.schritt()
                if not self.ist_aktiv() and self._befehle.empty():
                    return
                if self.braucht_takt():
                    self._uhr.sleep(self._konf.poll_s)
        except Exception:
            raise
        except BaseException:  # Strg+C u. ä. im Warten: Anregung abschalten (ADR-051)
            self._unterbrechung_nachlauf()
            raise
        raise RuntimeError(f"Steuerung: keine Ruhe nach {max_schritte} Schritten")

    # --- Geräte-Thread -----------------------------------------------------------------

    def starte_thread(self) -> None:
        """Startet den Geräte-Thread (einmalig).

        Raises
        ------
        RuntimeError
            Wenn der Thread schon läuft.
        """
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("Steuerung: Geräte-Thread läuft bereits")
        self._thread_ende.clear()
        self._thread = threading.Thread(
            target=self._thread_schleife, name="ldv-geraet", daemon=True
        )
        self._thread.start()

    def beende_thread(self, timeout_s: float = 5.0) -> bool:
        """Beendet den Geräte-Thread; ``True``, wenn er innerhalb ``timeout_s`` endete.

        Ein laufender Scan wird dabei nicht abgebrochen; vorher ``brich_ab`` senden. Eine Messung
        in der Vorbereitung startet nach dem Ende keinen Scan mehr (:meth:`_abbruch_vor_scan`).
        """
        thread = self._thread
        if thread is None:
            return True
        self._thread_ende.set()
        self._signal.set()
        thread.join(timeout_s)
        return not thread.is_alive()

    def _thread_schleife(self) -> None:
        try:
            while not self._thread_ende.is_set():
                self.schritt()
                if self.braucht_takt():
                    self._uhr.sleep(self._konf.poll_s)
                elif not self.ist_aktiv():
                    self._signal.wait(self._konf.poll_s)
                    self._signal.clear()
        finally:
            # Jeder Austritt des Geräte-Threads schaltet eine laufende Probe ab (ADR-035) und
            # beendet die Anregung einer laufenden Messung (ADR-051).
            self._probe_notstopp()
            self._messanregung_notstopp()

    def _aufruf(
        self, methode: str, ausfuehren: Callable[[], _T], *, grenze_s: float | None = None
    ) -> _T:
        """Führt einen Geräteaufruf aus und misst seine Dauer (Nutzerentscheidung K-U2b).

        Überschreitet die Dauer ``grenze_s`` (Standard: ``aufruf_grenze_s``), wird ein
        :class:`ZeitlimitFehler` ausgelöst, auch wenn der Aufruf normal zurückkehrte oder
        einen anderen Gerätefehler meldete. Die Aufrufer behandeln ihn als Hänger; weil der
        Aufruf zurückkehrte (``zurueckgekehrt``), ist vorher einmal Stop und Abschalten zulässig.
        """
        grenze = self._konf.aufruf_grenze_s if grenze_s is None else grenze_s
        beginn_s = self._uhr.monotonic()
        try:
            ergebnis = ausfuehren()
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as fehler:
            dauer_s = self._uhr.monotonic() - beginn_s
            if dauer_s > grenze:
                raise _zu_langsam(
                    f"Geräteaufruf '{methode}' dauerte {sekunden_text(dauer_s, 1)} "
                    f"(Grenze {sekunden_text(grenze)}) und scheiterte: {fehler.text}",
                    methode,
                ) from fehler
            raise
        dauer_s = self._uhr.monotonic() - beginn_s
        if dauer_s > grenze:
            raise _zu_langsam(
                f"Geräteaufruf '{methode}' dauerte {sekunden_text(dauer_s, 1)} "
                f"(Grenze {sekunden_text(grenze)})",
                methode,
            )
        return ergebnis

    def _markiere_verloren(self, haengt: bool) -> None:
        """Gerät gilt als verloren; bei ``haengt`` wird es auch zum Trennen nicht mehr gerufen."""
        self._geraet_verloren = True
        self._psv_dialog_offen = None
        if haengt:
            self._aufruf_haengt = True

    def _behandle_internen_fehler(self, text: str) -> None:
        """Interner Fehler: sichtbar machen und die Steuerung bedienbar halten (best effort).

        Jeder Teilschritt ist einzeln abgesichert, damit ein Folgefehler die übrigen nicht
        verhindert. Folgefehler stehen im Ereignis ``interner_fehler``.
        """
        folgefehler: list[str] = []
        with self._sperre:
            self._interner_fehler = text
        aktiv = self._aktiv
        try:  # Anregung der Messung zuerst abschalten (ADR-051); das Ergebnis steht im Protokoll
            offen = self._beende_messanregung(aktiv)
            if offen is not None:
                folgefehler.append(offen)
        except BaseException as exc:  # best effort: der interne Fehler bleibt die Hauptsache
            self._loesche_nachlauf_kennung()  # die Unterbrechung ist hier erledigt, nicht weiter
            folgefehler.append(f"Anregung beenden: {exc!r}")
        if aktiv is not None:
            try:
                self._protokolliere(
                    aktiv,
                    MessungZustand.FEHLER,
                    (FehlerArt.GERAET_UNKLAR, "Interner Fehler der Steuerung", None),
                    None,
                )
            except Exception as exc:  # best effort, Folgefehler wird gemeldet
                folgefehler.append(f"Messprotokoll: {exc!r}")
            try:
                if self._ws.hole(aktiv.messung.id).zustand is MessungZustand.LAEUFT:
                    self._setze_info(
                        aktiv.messung.id,
                        fehlerart=FehlerArt.GERAET_UNKLAR.value,
                        fehlertext="Interner Fehler der Steuerung",
                    )
                    self._eintrag_zustand(aktiv.messung.id, MessungZustand.FEHLER, von="laeuft")
            except Exception as exc:  # best effort, Folgefehler wird gemeldet
                folgefehler.append(f"Eintragszustand: {exc!r}")
        geraet = self._geraet
        if self._freigabe_gesetzt and not self._aufruf_haengt and geraet is not None:
            try:
                self._aufruf("setze_messfreigabe", lambda: geraet.setze_messfreigabe(False))
            except ZeitlimitFehler as exc:
                # Hänger: Gerät auch zum Trennen nicht mehr ansprechen.
                self._markiere_verloren(haengt=True)
                folgefehler.append(f"Messfreigabe entziehen hängt: {exc!r}")
            except Exception as exc:  # best effort, Folgefehler wird gemeldet
                folgefehler.append(f"Messfreigabe entziehen: {exc!r}")
        if self._probe.aktiv and not self._aufruf_haengt and geraet is not None:
            try:
                self._melde_probe(
                    self._probe.stoppe("Probe-Anregung nach internem Fehler gestoppt")
                )
            except ZeitlimitFehler as exc:
                self._markiere_verloren(haengt=True)
                folgefehler.append(f"Probe stoppen hängt: {exc!r}")
            except Exception as exc:  # best effort, Folgefehler wird gemeldet
                folgefehler.append(f"Probe stoppen: {exc!r}")
        if self._probe.aktiv:
            self._probe_alarm(
                "Interner Fehler der Steuerung bei aktiver Probe-Anregung: der Generator gibt "
                "möglicherweise noch aus, PSV am Gerät prüfen"
            )
        self._freigabe_gesetzt = False
        self._geraet_verloren = True
        with self._sperre:
            self._aktiv = None
            self._fortschritt = None
            self._fehler_offen = "Interner Fehler der Steuerung; PSV manuell prüfen"
            self._fehler_eintrag_id = aktiv.messung.id if aktiv is not None else None
            if self._zustand is not DurchgangZustand.GERAET_UNKLAR:
                alt = self._zustand
                self._zustand = DurchgangZustand.GERAET_UNKLAR
            else:
                alt = None
        try:
            self._melde(
                "interner_fehler",
                "Interner Fehler der Steuerung",
                traceback=text,
                folgefehler=folgefehler,
            )
            if alt is not None:
                self._melde(
                    "durchgang_zustand",
                    f"Durchgang: {alt.value} -> {DurchgangZustand.GERAET_UNKLAR.value}",
                    von=alt.value,
                    nach=DurchgangZustand.GERAET_UNKLAR.value,
                )
        except Exception:  # Meldeweg selbst defekt: Zustand ist trotzdem gesetzt
            with self._sperre:
                self._interner_fehler = (
                    text + "\n(Meldung fehlgeschlagen)\n" + traceback.format_exc()
                )

    # --- Ereignisse und Zustände -------------------------------------------------------

    def _melde(self, art: str, text: str, **daten: object) -> None:
        ereignis = AblaufEreignis(art=art, text=text, daten=daten)
        protokoll = self._ereignisprotokoll
        if protokoll is not None:
            try:
                with self._protokoll_sperre:
                    protokoll.schreibe(self._uhr.jetzt(), art, {"text": text, **daten})
            except OSError as fehler:
                # Nicht still: als eigenes Ereignis an die Sitzung, Durchgang läuft weiter.
                if self._bei_ereignis is not None:
                    self._bei_ereignis(
                        AblaufEreignis(
                            art="fehler",
                            text=f"Ereignisprotokoll nicht schreibbar: {fehler}",
                        )
                    )
        if self._bei_ereignis is not None:
            self._bei_ereignis(ereignis)

    def schreibe_ins_ereignisprotokoll(self, art: str, text: str, **daten: object) -> bool:
        """Hängt ein Ereignis aus einem anderen Thread an das Ereignisprotokoll des Durchgangs.

        Für die Zustellergebnisse der Benachrichtigung (Worker-Threads, R-025). Es gibt kein
        Ereignis an die Sitzung. Läuft kein Durchgang (kein offenes Protokoll), geschieht nichts.

        Returns
        -------
        bool
            ``True``, wenn das Ereignis geschrieben wurde; ``False`` ohne offenes Protokoll oder
            bei einem Schreibfehler (kein Ausnahmefall: Zustellergebnisse sind Nebensache).
        """
        protokoll = self._ereignisprotokoll
        if protokoll is None:
            return False
        try:
            with self._protokoll_sperre:
                protokoll.schreibe(self._uhr.jetzt(), art, {"text": text, **daten})
        except OSError:
            return False
        return True

    def setze_konfiguration_info(self, info: Mapping[str, object]) -> None:
        """Ersetzt die Angaben zur Konfiguration in Protokollen (z. B. neue Empfängerwahl).

        Die Referenz wird atomar ausgetauscht; laufende Protokolle der Messung verwenden den
        Stand zum Zeitpunkt des Schreibens.
        """
        self._konfig_info = dict(info)

    def _benachrichtige(self, anlass: Anlass, messung: str | None = None) -> None:
        """Meldet einen Anlass der Benachrichtigung (R-025); nie bei Trockenläufen."""
        auftrag = self._auftrag
        if not self._benachrichtigung or auftrag is None or auftrag.trockenlauf:
            return
        if anlass is Anlass.MESSUNG_ABGEBROCHEN:
            self._abbruch_gemeldet = True
        self._melde(
            "benachrichtigung",
            f"Benachrichtigung vorgemerkt: {anlass.value}",
            anlass=anlass.value,
            messung=messung,
            durchgang=auftrag.name,
        )

    def _wechsle(self, neu: DurchgangZustand) -> None:
        alt = self._zustand
        if alt is neu:
            return
        with self._sperre:
            self._zustand = neu
        self._melde(
            "durchgang_zustand",
            f"Durchgang: {alt.value} -> {neu.value}",
            von=alt.value,
            nach=neu.value,
        )

    def _setze_info(self, eintrag_id: UUID, **werte: object) -> None:
        with self._sperre:
            alt = self._laufinfo.get(eintrag_id, EintragLaufinfo())
            self._laufinfo[eintrag_id] = replace(alt, **werte)  # type: ignore[arg-type]

    def _eintrag_zustand(
        self, eintrag_id: UUID, neu: MessungZustand | PausenpunktZustand, *, von: str
    ) -> None:
        self._ws.zustand_setzen(eintrag_id, neu)
        self._melde(
            "eintrag_zustand",
            f"Eintrag {eintrag_id}: {von} -> {neu.value}",
            eintrag_id=str(eintrag_id),
            von=von,
            nach=neu.value,
        )

    def _verwerfen(self, befehl: str, grund: str) -> None:
        self._melde("befehl_verworfen", f"Befehl '{befehl}' verworfen: {grund}", befehl=befehl)

    # --- Befehlsverarbeitung -----------------------------------------------------------

    def _verarbeite(self, befehl: _Befehl) -> None:
        z = self._zustand
        if isinstance(befehl, _Start):
            self._melde("befehl", "Start", befehl="start")
            self._starte_durchgang(befehl.auftrag)
            return
        if isinstance(befehl, _Einstellungen):
            self._melde("befehl", "Einstellungen setzen", befehl="einstellungen")
            self._einstellungen(befehl)
            return
        if isinstance(befehl, _Lesen):
            self._melde("befehl", "Einstellungen lesen", befehl="einstellungen_lesen")
            self._lesen(befehl)
            return
        if isinstance(befehl, _LadeSet):
            self._melde("befehl", ".set laden", befehl="set_laden")
            self._lade_set(befehl)
            return
        if isinstance(befehl, _SpeichereSet):
            self._melde("befehl", ".set speichern", befehl="set_speichern")
            self._speichere_set(befehl)
            return
        if isinstance(befehl, _ProbeStart):
            self._melde("befehl", "Probe-Anregung starten", befehl="probe_start")
            try:
                self._probe_start(befehl)
            finally:
                self._probe_fertig = befehl.anfrage
            return
        if isinstance(befehl, _ProbeStopp):
            self._melde("befehl", "Probe-Anregung stoppen", befehl="probe_stopp")
            try:
                self._probe_stopp()
            finally:
                self._probe_fertig = befehl.anfrage
            return
        if isinstance(befehl, _Tausch):
            self._melde("befehl", "Gerät tauschen", befehl="geraet_tauschen")
            self._tausche(befehl)
            return
        if isinstance(befehl, _Entscheidung):
            self._melde("befehl", "Fehlerentscheidung", befehl=befehl.entscheidung.value)
            if z is not DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG:
                self._verwerfen(befehl.entscheidung.value, f"Zustand {z.value}")
                return
            self._fehlerentscheidung(befehl.entscheidung)
            return
        art = befehl.art
        self._melde("befehl", art, befehl=art)
        if art == "pause":
            if z is DurchgangZustand.LAEUFT:
                self._wechsle(DurchgangZustand.PAUSE_ANGEFORDERT)
            else:
                self._verwerfen(art, f"Zustand {z.value}")
        elif art == "fortsetzen":
            if z is DurchgangZustand.PAUSIERT:
                self._wechsle(DurchgangZustand.LAEUFT)
            else:
                self._verwerfen(art, f"Zustand {z.value}")
        elif art == "abbrechen":
            self._abbrechen()
        elif art == "bestaetigen":
            if z is DurchgangZustand.WARTET_AUF_BESTAETIGUNG and self._pausenpunkt_id:
                pp = self._pausenpunkt_id
                self._eintrag_zustand(pp, PausenpunktZustand.ERLEDIGT, von="erreicht")
                with self._sperre:
                    self._pausenpunkt_id = None
                self._wechsle(DurchgangZustand.LAEUFT)
            else:
                self._verwerfen(art, f"Zustand {z.value}")
        elif art == "quittieren":
            if z is DurchgangZustand.BEENDET:
                with self._sperre:
                    self._ergebnis = None
                    self._fortschritt = None
                self._wechsle(DurchgangZustand.BEREIT)
            else:
                self._verwerfen(art, f"Zustand {z.value}")
        elif art == "verbinden":
            self._verbinden()
        else:  # trennen
            self._trennen()

    def _einstellungen(self, befehl: _Einstellungen) -> None:
        """Setzt Einstellungen (R-090); immer mit Ergebnis, nie still.

        Vorbedingungen (Sicherheitsvorgaben): kein Durchgang und keine eigene Messung
        (``BEREIT``/``BEENDET``, ``_aktiv`` leer), verbunden, Gerät nicht verloren. Die
        STOPPED-Pflicht prüft :func:`wende_einstellungen_an` unmittelbar vor dem Schreiben.
        Ein Hänger macht das Gerät verloren (``GERAET_UNKLAR``), wie überall.
        """
        z = self._zustand
        geraet = self._geraet
        grund: str | None = None
        if z not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET) or self._aktiv is not None:
            grund = f"Einstellungen nur ohne laufenden Durchgang setzbar (Zustand {z.value})"
        elif self._probe.aktiv:
            grund = "Einstellungen nicht setzbar, solange die Probe-Anregung aktiv ist"
        elif geraet is None or self._geraet_verloren:
            grund = "kein verwendbares Gerät (nach GERAET_UNKLAR verloren oder nicht erzeugt)"
        elif self._verbindung is None:
            grund = "nicht mit dem Gerät verbunden"
        if grund is not None or geraet is None:
            self._beende_einstellungen(
                abgelehnt(befehl.anfrage, f"{grund}, nichts geschrieben", self._uhr.jetzt())
            )
            return
        try:
            ergebnis = wende_einstellungen_an(
                geraet,
                befehl.soll,
                aufruf=self._aufruf,
                jetzt=self._uhr.jetzt,
                anfrage=befehl.anfrage,
            )
        except ZeitlimitFehler as fehler:
            self._markiere_verloren(haengt=True)
            text = f"Geräteaufruf '{fehler.methode or 'unbekannt'}' hängt: {fehler.text}"
            self._beende_einstellungen(
                EinstellungsErgebnis(
                    anfrage=befehl.anfrage,
                    status="fehler",
                    zeit=self._uhr.jetzt(),
                    felder=(),
                    meldung=f"{text}; Zustand unklar, PSV am Gerät prüfen",
                    teilzustand=True,
                )
            )
            self._geraet_unklar(None, text, fehler)
            return
        self._beende_einstellungen(ergebnis)

    def _beende_einstellungen(self, ergebnis: EinstellungsErgebnis) -> None:
        """Merkt das Ergebnis und meldet es (Ereignis ``einstellungen`` mit allen Feldern)."""
        daten = ergebnis.als_dict()
        with self._sperre:
            self._einstellungen_ergebnis = ergebnis
            if ergebnis.status != "abgelehnt":
                self._einstellungen_gesetzt = daten  # kommt in die folgenden Messprotokolle
                if self._geladene_set is not None:
                    self._geladene_set = replace(self._geladene_set, veraendert=True)
                # Nur ein vollständig gesetztes und zurückgelesenes Soll gilt für die Probe.
                self._probe_einstellungen_ok = ergebnis.status == "gesetzt"
            if ergebnis.gesperrt:
                self._psv_dialog_offen = True
            elif ergebnis.status in ("gesetzt", "abweichung", "teilweise"):
                self._psv_dialog_offen = False  # PSV hat geschrieben: nicht gesperrt
        self._melde("einstellungen", ergebnis.text(), **daten)

    # --- Probe-Anregung im Geräte-Thread (PL-090 M9) -------------------------------------

    def _probe_alarm(self, text: str) -> None:
        """Alarmmeldung (R-025): Ereignis ``probe_alarm``; blockiert nie."""
        self._melde("probe_alarm", text)

    def _melde_probe(self, status: ProbeStatus) -> None:
        self._probe_letzte_phase = status.phase
        text = f"Probe-Anregung: {status.phase}" + (
            f" ({status.meldung})" if status.meldung else ""
        )
        self._melde("probe", text, **status.als_dict())

    def _probe_start(self, befehl: _ProbeStart) -> None:
        """Startet die Probe; jede Ablehnung ohne Geräteaufruf, nie still."""
        geraet = self._geraet
        messpunkt = self._probe_messpunkt
        if self._probe.aktiv:
            # Ein Fehler-/Alarmstatus bleibt sichtbar: nie mit einer Ablehnung überschreiben.
            self._verwerfen("probe_start", "Probe-Anregung noch aktiv; zuerst stoppen")
            return
        moeglich = self.probe_moeglich()
        if not moeglich.moeglich or geraet is None or messpunkt is None:
            self._melde_probe(
                self._probe.lehne_ab(
                    befehl.anfrage,
                    code=CODE_NICHT_MOEGLICH,
                    meldung=moeglich.text or "Probe-Anregung nicht möglich",
                    messpunkt=messpunkt,
                    auftrag=befehl.auftrag,
                    amplitude_max_eingabe_v=befehl.amplitude_max_v,
                )
            )
            return
        if not isinstance(geraet, Anregungssteuerung):
            self._melde_probe(
                self._probe.lehne_ab(
                    befehl.anfrage,
                    code=CODE_NICHT_MOEGLICH,
                    meldung="Das Gerät hat keine Anregungsschnittstelle",
                    messpunkt=messpunkt,
                    auftrag=befehl.auftrag,
                    amplitude_max_eingabe_v=befehl.amplitude_max_v,
                )
            )
            return
        try:
            status = self._probe.starte(
                geraet,
                befehl.auftrag,
                anfrage=befehl.anfrage,
                messpunkt=messpunkt,
                amplitude_max_eingabe_v=befehl.amplitude_max_v,
                konfig_max_v=self._konf.generator_amplitude_max_v,
                haken=self._probe_haken,
            )
        except ZeitlimitFehler as fehler:
            self._probe_haenger(fehler)
            return
        except BaseException as unterbrechung:
            self._probe_unterbrochen(unterbrechung)
            raise
        self._melde_probe(status)

    def _stoppe_probe(self, grund: str) -> ProbeStatus:
        """Stoppt die Probe; wertet ein Zeitlimit auch bei gleichzeitigem Strg+C aus.

        Raises
        ------
        ZeitlimitFehler
            Zeitlimit im Stoppweg (der Aufrufer ruft :meth:`_probe_haenger`).
        BaseException
            Unterbrechung im Stoppweg, nach :meth:`_probe_unterbrochen`.
        """
        try:
            return self._probe.stoppe(grund)
        except Exception:
            raise
        except BaseException as unterbrechung:
            self._probe_unterbrochen(unterbrechung)
            raise

    def _probe_stopp(self) -> None:
        """Stoppt die Probe (Stoppweg der Zustandsmaschine); ohne Anregung ohne Wirkung."""
        if not self._probe.aktiv:
            return
        try:
            status = self._stoppe_probe("Probe-Anregung gestoppt")
        except ZeitlimitFehler as fehler:
            self._probe_haenger(fehler)
            return
        self._melde_probe(status)

    def _probe_takt(self) -> None:
        """Fragt eine laufende Probe im Takt ab (Gerätezustand, Generator, Aussteuerung)."""
        geraet = self._geraet
        if not self._probe.laeuft or geraet is None or not isinstance(geraet, Anregungssteuerung):
            return
        try:
            status = self._probe.takt(geraet)
        except ZeitlimitFehler as fehler:
            self._probe_haenger(fehler)
            return
        except BaseException as unterbrechung:
            self._probe_unterbrochen(unterbrechung)
            raise
        if status is not None and status.phase != self._probe_letzte_phase:
            self._melde_probe(status)

    def _probe_haenger(self, fehler: ZeitlimitFehler) -> None:
        """Hängender Geräteaufruf bei der Probe: Gerät verloren, Alarm, ``GERAET_UNKLAR``.

        Kehrte der Aufruf zurück, zählt der eine Abschaltversuch (Nutzerentscheid 2026-12-24), egal
        ob ihn die Zustandsmaschine schon gemacht hat (z. B. nach ``zustand``) oder er erst hier
        läuft. Eine Unterbrechung darin wird erst nach dieser Meldung weitergereicht.
        """
        text = f"Geräteaufruf '{fehler.methode or 'unbekannt'}' hängt: {fehler.text}"
        war_aktiv = self._probe.aktiv
        unterbrechung: BaseException | None = None
        stopp = None
        if fehler.zurueckgekehrt and not self._aufruf_haengt:
            if self._probe.laeuft:
                try:
                    self._probe.stoppe()
                except GeraeteFehler:
                    pass  # Zeitlimit im Versuch: das Ergebnis steht in letzter_stopp
                except BaseException as exc:
                    unterbrechung = exc
            stopp = self._probe.letzter_stopp
        aus_gelesen = stopp is not None and stopp.generator_aus_gelesen is True
        if stopp is not None and stopp.generator_aus_gelesen is not None:
            text += "; Stop und Abschalten einmal versucht: " + (
                "Generator als aus gelesen" if aus_gelesen else "Generator nicht als aus gelesen"
            )
            if stopp.fehler:
                text += f" ({stopp.text})"
        self._markiere_verloren(haengt=True)
        if war_aktiv and not aus_gelesen:
            self._setze_unbestaetigt()  # haenger() verwirft die Anregung, die Unklarheit bleibt
        self._melde_probe(self._probe.haenger(text, aus_gelesen=aus_gelesen, stopp=stopp))
        self._geraet_unklar(None, f"Probe-Anregung: {text}", fehler)
        if unterbrechung is not None:
            raise unterbrechung

    def _probe_unterbrochen(self, unterbrechung: BaseException) -> None:
        """Strg+C im Stoppweg mit einem Zeitlimit: Der Hänger gilt trotzdem (Gerät verloren).

        Das Zeitlimit löste den Stoppweg aus (Ursache der Unterbrechung) oder trat erst in ihm auf
        (Ergebnis des Stoppwegs).
        """
        ursache = unterbrechung.__cause__
        stopp = self._probe.letzter_stopp
        if not isinstance(ursache, ZeitlimitFehler) and stopp is not None:
            ursache = stopp.zeitlimit
        if isinstance(ursache, ZeitlimitFehler):
            self._probe_haenger(ursache)

    def _probe_vor_geraetewechsel(self, befehl: str) -> bool:
        """Stoppt eine aktive Probe vor Trennen bzw. Gerätetausch.

        Returns
        -------
        bool
            ``True``: weitermachen (keine Probe, sauber gestoppt oder Gerät ohnehin verloren);
            ``False``: Befehl verworfen, weil der Generator nicht als aus bestätigt ist.
        """
        if not self._probe.aktiv:
            return True
        if self._geraet is None or self._geraet_verloren or self._aufruf_haengt:
            self._setze_unbestaetigt()
            self._melde_probe(self._probe.haenger("Gerät verloren, Probe nicht mehr stoppbar"))
            return True
        try:
            status = self._stoppe_probe("Probe-Anregung vor dem Trennen gestoppt")
        except ZeitlimitFehler as fehler:
            self._probe_haenger(fehler)
            return True
        self._melde_probe(status)
        if self._probe.aktiv:
            self._verwerfen(
                befehl,
                "Der Generator ist nicht als aus bestätigt (Probe-Anregung im Fehlerzustand): "
                "zuerst probe_stopp erfolgreich ausführen bzw. PSV am Gerät prüfen",
            )
            return False
        return True

    def _probe_notstopp(self) -> None:
        """Beim Ende des Geräte-Threads: eine aktive Probe stoppen (best effort, nie werfen)."""
        if not self._probe.aktiv:
            return
        try:
            if self._geraet is None or self._geraet_verloren or self._aufruf_haengt:
                self._setze_unbestaetigt()
                self._melde_probe(self._probe.haenger("Geräte-Thread endet, Gerät verloren"))
            else:
                self._melde_probe(self._stoppe_probe("Probe-Anregung beim Beenden gestoppt"))
        except ZeitlimitFehler as fehler:
            self._probe_haenger(fehler)
        except Exception as fehler:  # Beenden darf nicht scheitern; der Alarm meldet es laut
            self._probe_alarm(f"Probe-Anregung beim Beenden nicht gestoppt: {fehler!r}")

    def _probe_zuruecksetzen(self) -> None:
        """Vergisst Einstellungs- und Punktwahl der Probe (Gerätestand ist nicht mehr gültig)."""
        with self._sperre:
            self._probe_einstellungen_ok = False
            self._probe_messpunkt = None

    # --- Lesen, .set laden und speichern (PL-090b, M4b) ---------------------------------

    def _ruhe_grund(self, taetigkeit: str) -> str | None:
        """Grund, warum ``taetigkeit`` jetzt nicht erlaubt ist (``None``: erlaubt).

        Wie bei :meth:`_einstellungen`: kein Durchgang und keine eigene Messung
        (``BEREIT``/``BEENDET``, ``_aktiv`` leer), Gerät vorhanden und nicht verloren,
        verbunden.
        """
        z = self._zustand
        if z not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET) or self._aktiv is not None:
            return f"{taetigkeit} nur ohne laufenden Durchgang möglich (Zustand {z.value})"
        if self._probe.aktiv:
            return f"{taetigkeit} nicht möglich, solange die Probe-Anregung aktiv ist"
        if self._geraet is None or self._geraet_verloren:
            return "kein verwendbares Gerät (nach GERAET_UNKLAR verloren oder nicht erzeugt)"
        if self._verbindung is None:
            return "nicht mit dem Gerät verbunden"
        return None

    def _gestoppt_grund(
        self, geraet: Messgeraet, taetigkeit: str
    ) -> tuple[str | None, GeraeteZustand | None]:
        """Liest den Gerätezustand; liefert (Ablehnungsgrund, Zustand).

        Raises
        ------
        ZeitlimitFehler
            Wenn der Zustandsaufruf hängt.
        """
        try:
            zustand = self._aufruf("zustand", geraet.zustand)
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as fehler:
            return f"Gerätezustand nicht lesbar: {fehler.text}", None
        if zustand is not GeraeteZustand.GESTOPPT:
            return (
                f"Gerät nicht gestoppt (Zustand {zustand.value}); {taetigkeit} nur im Zustand "
                "'gestoppt'",
                zustand,
            )
        return None, zustand

    def _lesung_abgelehnt(self, anfrage: int, meldung: str) -> EinstellungsLesung:
        return EinstellungsLesung(
            anfrage=anfrage, ok=False, meldung=meldung, zeit=self._uhr.jetzt()
        )

    def _beende_lesung(self, lesung: EinstellungsLesung, *, dialog: bool | None = None) -> None:
        """Merkt die Lesung und meldet sie (Ereignis ``einstellungslesung``).

        ``dialog``: neuer Dialogstatus (``None``: unverändert).
        """
        daten = lesung.als_dict()
        with self._sperre:
            self._einstellungen_lesung = lesung
            if dialog is not None:
                self._psv_dialog_offen = dialog
        self._melde("einstellungslesung", lesung.text(), **daten)

    def _lesung_haengt(self, anfrage: int, fehler: ZeitlimitFehler) -> None:
        """Hänger bei Lesen oder Laden: Gerät verloren (wie bei ``_einstellungen``)."""
        self._markiere_verloren(haengt=True)
        text = f"Geräteaufruf '{fehler.methode or 'unbekannt'}' hängt: {fehler.text}"
        self._beende_lesung(
            self._lesung_abgelehnt(anfrage, f"{text}; Zustand unklar, PSV am Gerät prüfen")
        )
        self._geraet_unklar(None, text, fehler)

    @staticmethod
    def _lesung_gesperrt(lesung: EinstellungsLesung) -> bool:
        return lesung.gesperrt

    def _lesen(self, befehl: _Lesen) -> None:
        """Liest den Gesamtstand (rein lesend); immer mit Lesung, nie still."""
        grund = self._ruhe_grund("Lesen")
        geraet = self._geraet
        if grund is not None or geraet is None:
            self._beende_lesung(self._lesung_abgelehnt(befehl.anfrage, f"{grund}, nichts gelesen"))
            return
        try:
            lesung = lies_einstellungen(
                geraet, aufruf=self._aufruf, jetzt=self._uhr.jetzt, anfrage=befehl.anfrage
            )
        except ZeitlimitFehler as fehler:
            self._lesung_haengt(befehl.anfrage, fehler)
            return
        try:
            self._lies_geraete_stand_neu(
                geraet, "nach Zurücklesen", lesbar=lesung.ok, grund=lesung.meldung or ""
            )
        except ZeitlimitFehler as fehler:
            self._lesung_haengt(befehl.anfrage, fehler)
            return
        self._merke_ruhe(_ruhe(lesung.geraetezustand, self._geraete_stand))
        # Nutzerentscheid 2026-12-09 (K-M4b-1): erfolgreiches Lesen lässt den Status unverändert
        dialog = True if self._lesung_gesperrt(lesung) else None
        self._beende_lesung(lesung, dialog=dialog)

    def _lade_set(self, befehl: _LadeSet) -> None:
        """Lädt eine ``.set`` und liest den Stand zurück; immer mit Lesung, nie still."""
        grund = self._ruhe_grund(".set laden")
        geraet = self._geraet
        if grund is not None or geraet is None:
            self._beende_lesung(self._lesung_abgelehnt(befehl.anfrage, f"{grund}, nichts geladen"))
            return
        # Erst nach bestandener Ruhe-Prüfung: Einstellungen/Punkte ändern sich (oder sind unklar)
        self._probe_zuruecksetzen()
        try:
            grund, zustand = self._gestoppt_grund(geraet, ".set laden")
            if grund is not None:
                lesung = self._lesung_abgelehnt(befehl.anfrage, f"{grund}, nichts geladen")
                self._beende_lesung(
                    replace(lesung, geraetezustand=None if zustand is None else zustand.value)
                )
                return
            ladefehler: GeraeteFehler | None = None
            with self._sperre:  # Teilzustand oder neuer Stand: die frühere .set gilt nicht mehr
                self._geladene_set = None
            try:
                sha = sha256_datei(Path(befehl.pfad))
            except OSError:
                sha = None
            try:
                self._aufruf("lade_einstellungen", lambda: geraet.lade_einstellungen(befehl.pfad))
            except ZeitlimitFehler:
                raise
            except VerweigertFehler as fehler:
                self._beende_lesung(
                    self._lesung_abgelehnt(
                        befehl.anfrage, f"Laden verweigert, nichts geladen: {fehler.text}"
                    )
                )
                return
            except GeraeteFehler as fehler:
                ladefehler = fehler
            if ladefehler is None:
                with self._sperre:
                    self._geladene_set = _GeladeneSet(pfad=str(befehl.pfad), sha256=sha)
            lesung = lies_einstellungen(
                geraet, aufruf=self._aufruf, jetzt=self._uhr.jetzt, anfrage=befehl.anfrage
            )
            # Immer (auch nach einem Ladefehler: Teilzustand; auch bei unlesbarem Stand: dann
            # unbekannt, fail-closed): der Stand „beim Verbinden“ gilt nach dem Laden nicht mehr.
            wann = "nach Laden" if ladefehler is None else "nach fehlgeschlagenem Laden"
            self._lies_geraete_stand_neu(
                geraet, f"{wann} von {befehl.pfad}", lesbar=lesung.ok, grund=lesung.meldung or ""
            )
        except ZeitlimitFehler as fehler:
            self._lesung_haengt(befehl.anfrage, fehler)
            return
        if ladefehler is not None:
            gesperrt = isinstance(
                ladefehler, EinstellungenGesperrtFehler
            ) or ist_einstellungen_gesperrt_text(ladefehler.text)
            meldung = (
                f"Laden fehlgeschlagen: {ladefehler.text}; Teilzustand möglich, "
                "Stand nach dem Fehlschlag gelesen"
            )
            if not lesung.ok:
                meldung += f"; {lesung.meldung}"
            self._beende_lesung(
                replace(lesung, ok=False, meldung=meldung), dialog=True if gesperrt else None
            )
            return
        hinweise = [HINWEIS_SET_LADEN]
        modus = lesung.werte.get("allgemein.modus")
        if modus is not None and modus != ERWARTETER_MODUS:
            hinweise.append(
                f"Modus nach dem Laden {modus!r}, erwartet {ERWARTETER_MODUS!r}; "
                "der Messablauf lehnt andere Modi ab"
            )
        if not lesung.ok:
            hinweise.insert(0, f".set geladen, aber Stand nicht lesbar: {lesung.meldung}")
        else:
            with self._sperre:  # geladen und zurückgelesen: Einstellungen für die Probe gesetzt
                self._probe_einstellungen_ok = True
        # Das Laden gelang: PSV hat die Einstellungen angenommen, also nicht gesperrt (auch wenn
        # der Stand danach nicht lesbar ist).
        self._beende_lesung(replace(lesung, meldung=" ".join(hinweise)), dialog=False)

    def _lies_geraete_stand_neu(
        self, geraet: Messgeraet, quelle: str, *, lesbar: bool = True, grund: str = ""
    ) -> None:
        """Liest Messpunktzahl und Generator nach Laden oder Zurücklesen neu (lesend).

        Laden und Zurücklesen betreffen Messpunkte und Generatoreinstellung in PSV; ohne
        diese Aktualisierung blieben Punktauswahl und Amplitude der Probe-Anregung auf dem
        Stand „beim Verbinden“ (A3-Befund F1). Nicht lesbar (``lesbar=False`` oder Lesefehler):
        Stand unbekannt (fail-closed, kein Punkt wählbar, keine Amplitude).

        Raises
        ------
        ZeitlimitFehler
            Wenn der Aufruf hängt (nie verschluckt).
        """
        fehler_text = None if lesbar else f"Stand nicht lesbar: {grund}"
        stand = None
        if lesbar:
            try:
                stand = self._aufruf("lies_einstellungsstand", geraet.lies_einstellungsstand)
            except ZeitlimitFehler:
                raise
            except GeraeteFehler as fehler:
                fehler_text = fehler.text
        if stand is not None:
            neu = self._geraete_stand_aus(stand, quelle)
        else:
            neu = GeraeteStand(
                messpunkte=None,
                generator=UNBEKANNTER_GENERATOR,
                quelle=quelle,
                zeit=self._uhr.jetzt(),
                fehler=fehler_text,
            )
        with self._sperre:
            self._geraete_stand = neu

    def _speichere_set(self, befehl: _SpeichereSet) -> None:
        """Speichert den PSV-Stand als ``.set``; das Ergebnis geht an das Future."""
        ergebnis = befehl.ergebnis
        if not ergebnis.set_running_or_notify_cancel():
            self._melde("set_speichern", "Speichern vor dem Start abgebrochen", ok=False)
            return
        try:
            fehler = self._speichere_set_fehler(befehl.pfad)
        except BaseException as exc:
            # Das Future wird immer abgeschlossen (Sitzung wartet sonst die volle Frist);
            # der interne Fehler läuft weiter bis zur Fehlerbehandlung von schritt().
            ergebnis.set_exception(ValueError(f"Speichern: interner Fehler der Steuerung: {exc!r}"))
            raise
        if fehler is None:
            ergebnis.set_result(None)
            self._melde(
                "set_speichern", f".set gespeichert: {befehl.pfad}", ok=True, pfad=befehl.pfad
            )
        else:
            ergebnis.set_exception(fehler)
            self._melde("set_speichern", str(fehler), ok=False, pfad=befehl.pfad)

    def _speichere_set_fehler(self, pfad: str) -> ValueError | None:
        """Führt das Speichern aus; liefert den Fehler (``None``: gespeichert)."""
        grund = self._ruhe_grund("Speichern")
        geraet = self._geraet
        if grund is not None or geraet is None:
            return ValueError(f"{grund}, nichts gespeichert")
        try:
            grund, _ = self._gestoppt_grund(geraet, "Speichern")
            if grund is not None:
                return ValueError(f"{grund}, nichts gespeichert")
            try:
                self._aufruf(
                    "speichere_einstellungen", lambda: geraet.speichere_einstellungen(pfad)
                )
            except ZeitlimitFehler:
                raise
            except GeraeteFehler as fehler:
                gesperrt = isinstance(
                    fehler, EinstellungenGesperrtFehler
                ) or ist_einstellungen_gesperrt_text(fehler.text)
                if gesperrt:
                    with self._sperre:
                        self._psv_dialog_offen = True
                # Verweigert die Richtlinie, wurde PSV nicht gefragt
                verweigert = isinstance(fehler, VerweigertFehler) and not gesperrt
                art = ValueError if verweigert else SpeichernAmGeraetGescheitert
                return art(f"Speichern fehlgeschlagen: {fehler.text}")
        except ZeitlimitFehler as fehler:
            self._markiere_verloren(haengt=True)
            text = f"Geräteaufruf '{fehler.methode or 'unbekannt'}' hängt: {fehler.text}"
            self._geraet_unklar(None, text, fehler)
            return SpeichernAmGeraetGescheitert(
                f"{text}; Zustand unklar, PSV am Gerät prüfen und Datei kontrollieren"
            )
        with self._sperre:
            self._psv_dialog_offen = False
        return None

    def _tausche(self, befehl: _Tausch) -> None:
        z = self._zustand
        if z not in _GERAETEWECHSEL_ZUSTAENDE:
            # Zustandsprüfung zuerst: bei laufender Messung bleibt ihre Anregung unberührt.
            self._verwerfen("geraet_tauschen", f"Zustand {z.value}")
            return
        self._messanregung_vor_geraetewechsel()
        if not self._probe_vor_geraetewechsel("geraet_tauschen"):
            return
        z = self._zustand
        alt = self._geraet
        if (
            alt is not None
            and z is not DurchgangZustand.GERAET_UNKLAR
            and not self._geraet_verloren
        ):
            try:
                self._aufruf("trenne", alt.trenne)
            except ZeitlimitFehler as fehler:
                # Altes Gerät wird verworfen; es wird nicht erneut angesprochen.
                self._melde("fehler", f"Trennen des alten Geräts hängt: {fehler.text}")
            except GeraeteFehler as fehler:
                self._melde("fehler", f"Trennen des alten Geräts fehlgeschlagen: {fehler.text}")
        try:
            neu = befehl.erzeuger()
        except (GeraeteFehler, ValueError, OSError) as fehler:
            with self._sperre:
                self._geraet = None
                self._verbindung = None
                self._geraete_stand = None
                self._kenntnis = {}
                self._psv_dialog_offen = None
                self._geraet_nr += 1
            self._melde("fehler", f"Gerät nicht erzeugt ({befehl.betriebsart}): {fehler}")
            return
        with self._sperre:
            self._geraet = neu
            self._betriebsart = befehl.betriebsart
            self._verbindung = None
            self._geraete_stand = None
            self._einstellungen_gesetzt = None
            self._geladene_set = None
            self._psv_dialog_offen = None
            self._ruhe_gelesen = False
            self._probe_einstellungen_ok = False
            self._probe_messpunkt = None
            self._probe.neue_verbindung()
            if z is DurchgangZustand.GERAET_UNKLAR or self._geraet_verloren:
                self._kenntnis = {}  # Zustand der PSV unklar: nichts übernehmen
            # Sonst bleibt das Wissen mit seiner Herkunft erhalten; ob es für das neue
            # Gerät gilt, entscheidet geraetestand.uebertragbar (K-U5b).
            self._geraet_nr += 1
        self._aufruf_haengt = False
        self._geraet_verloren = False
        self._melde(
            "geraet_getauscht",
            f"Betriebsart {befehl.betriebsart}",
            betriebsart=befehl.betriebsart,
        )
        if z is DurchgangZustand.GERAET_UNKLAR:
            self._verlasse_geraet_unklar()

    def _verbinden(self) -> None:
        if self._zustand not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET):
            self._verwerfen("verbinden", f"Zustand {self._zustand.value}")
            return
        if self._probe.aktiv:
            self._verwerfen("verbinden", "Probe-Anregung aktiv; zuerst stoppen")
            return
        if self._geraet is None:
            self._verwerfen("verbinden", "kein Gerät vorhanden")
            return
        if self._geraet_verloren:
            self._verwerfen(
                "verbinden",
                "Gerät nach GERAET_UNKLAR verloren; erst Gerät neu erzeugen (Gerätetausch)",
            )
            return
        try:
            info = self._aufruf("verbinde", self.geraet.verbinde)
        except ZeitlimitFehler as fehler:
            # Hänger beim Verbinden: Gerät verloren, kein weiterer Aufruf (auch nicht trenne).
            self._markiere_verloren(haengt=True)
            with self._sperre:
                self._verbindung = None
            self._melde(
                "fehler",
                f"Verbinden hängt; Gerät verloren: {fehler.text}",
                art_fehler=FehlerArt.GERAET_UNKLAR.value,
            )
            return
        except GeraeteFehler as fehler:
            with self._sperre:
                self._verbindung = None
            self._melde("fehler", f"Verbinden fehlgeschlagen: {fehler.text}", art_fehler="geraet")
            return
        try:
            stand = self._aufruf("lies_einstellungsstand", self.geraet.lies_einstellungsstand)
        except ZeitlimitFehler as fehler:
            # Wie ein Hänger beim Verbinden: Gerät verloren (Nutzerentscheidung).
            self._markiere_verloren(haengt=True)
            with self._sperre:
                self._verbindung = None
                self._geraete_stand = None
            self._melde(
                "fehler",
                f"Lesen des Gerätestands beim Verbinden hängt; Gerät verloren: {fehler.text}",
                art_fehler=FehlerArt.GERAET_UNKLAR.value,
            )
            return
        except GeraeteFehler as fehler:
            geraete_stand = GeraeteStand(
                messpunkte=None,
                generator=UNBEKANNTER_GENERATOR,
                quelle="beim Verbinden",
                zeit=self._uhr.jetzt(),
                fehler=fehler.text,
            )
            self._melde("fehler", f"Gerätestand beim Verbinden nicht lesbar: {fehler.text}")
        else:
            geraete_stand = self._geraete_stand_aus(stand, "beim Verbinden")
        self._probe_zuruecksetzen()
        with self._sperre:
            self._verbindung = info
            self._geraete_stand = geraete_stand
            self._psv_dialog_offen = None  # nach dem Verbinden unbekannt
            self._merke_ruhe(_ruhe(info.zustand.value, geraete_stand))
        self._melde(
            "verbindung",
            f"Verbunden: {info.psv_version}",
            psv_version=info.psv_version,
            zustand=info.zustand.value,
        )

    def _merke_ruhe(self, ruhe: bool) -> None:
        """Merkt, ob „gestoppt“ und „Generator aus“ gelesen sind; hebt „unbestätigt“ damit auf.

        Wie beim Merker der Betriebssperre (Nutzerentscheid 2026-12-24) klärt ein Simulator nichts,
        was an der echten PSV unklar wurde.
        """
        with self._sperre:
            self._ruhe_gelesen = ruhe
            echt = self._betriebsart != "simulator"
            if ruhe and (echt or self._unbestaetigt_art == "simulator"):
                self._generator_unbestaetigt = False

    def _setze_unbestaetigt(self) -> None:
        """Der Generator kann ab jetzt ausgeben; eine offene Unklarheit der PSV bleibt eine."""
        if not self._generator_unbestaetigt or self._unbestaetigt_art == "simulator":
            self._unbestaetigt_art = self._betriebsart
        self._generator_unbestaetigt = True

    def _geraete_stand_aus(self, stand: EinstellungsStand, quelle: str) -> GeraeteStand:
        return GeraeteStand(
            messpunkte=stand.messpunkte_anzahl,
            generator=generator_aus_stand(stand),
            quelle=quelle,
            zeit=self._uhr.jetzt(),
        )

    def _trennen(self) -> None:
        z = self._zustand
        if z not in _GERAETEWECHSEL_ZUSTAENDE:
            # Zustandsprüfung zuerst: bei laufender Messung bleibt ihre Anregung unberührt.
            self._verwerfen("trennen", f"Zustand {z.value}")
            return
        self._messanregung_vor_geraetewechsel()
        if not self._probe_vor_geraetewechsel("trennen"):
            return
        z = self._zustand
        geraet = self._geraet
        if geraet is not None and self._aufruf_haengt:
            self._melde(
                "verbindung",
                "Gerät nach hängendem Aufruf nicht mehr angesprochen; Verbindung verworfen",
            )
        elif geraet is not None:
            try:
                self._aufruf("trenne", geraet.trenne)
            except ZeitlimitFehler as fehler:
                self._markiere_verloren(haengt=True)
                self._melde("fehler", f"Trennen hängt; Gerät verloren: {fehler.text}")
            except GeraeteFehler as fehler:
                # Ob die PSV noch verbunden ist, ist unklar: Gerät gilt als verloren (fail-closed),
                # damit die Betriebssperre gesetzt bleibt (ADR-033). Neu verbinden erst nach
                # Gerätetausch; das Gerät selbst wird nicht erneut angesprochen.
                self._markiere_verloren(haengt=False)
                self._melde("fehler", f"Trennen fehlgeschlagen: {fehler.text}")
        with self._sperre:
            self._verbindung = None
            self._geraete_stand = None
            self._kenntnis = {}  # nach erneutem Verbinden kann PSV anders eingestellt sein
            self._einstellungen_gesetzt = None
            self._geladene_set = None
            self._psv_dialog_offen = None
            self._ruhe_gelesen = False
        self._probe_zuruecksetzen()
        self._probe.neue_verbindung()
        self._melde("verbindung", "Getrennt")
        if z is DurchgangZustand.GERAET_UNKLAR:
            self._verlasse_geraet_unklar()

    def _verlasse_geraet_unklar(self) -> None:
        """Nach Trennen bzw. Gerätetausch: offenen Durchgang beenden, sonst nach ``BEREIT``."""
        if self._durchgang_offen:
            self._beende_durchgang(DurchgangErgebnis.GERAET_UNKLAR, geraet_verloren=True)
        else:
            # z. B. interner Fehler ohne Durchgang: es gab nichts zu beenden.
            with self._sperre:
                self._fehler_offen = None
                self._fehler_eintrag_id = None
            self._wechsle(DurchgangZustand.BEREIT)

    def _abbrechen(self) -> None:
        z = self._zustand
        aktiv = self._aktiv
        if z in (DurchgangZustand.LAEUFT, DurchgangZustand.PAUSE_ANGEFORDERT):
            if aktiv is not None and aktiv.phase == "scan":
                self._wechsle(DurchgangZustand.ABBRUCH_LAEUFT)
                self._sende_stop(aktiv, "abbruch")
            elif aktiv is not None and aktiv.phase == "stop":
                # Stop läuft schon (z. B. Zeitlimit); kein zweites Stop senden.
                self._wechsle(DurchgangZustand.ABBRUCH_LAEUFT)
            else:
                self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
        elif z is DurchgangZustand.WARTET_AUF_BESTAETIGUNG:
            pp = self._pausenpunkt_id
            if pp is not None:
                self._eintrag_zustand(pp, PausenpunktZustand.WARTEND, von="erreicht")
                with self._sperre:
                    self._pausenpunkt_id = None
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
        elif z in (DurchgangZustand.PAUSIERT, DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG):
            if z is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG:
                self._melde_entscheidung(Fehlerentscheidung.ABBRECHEN)
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
        else:
            self._verwerfen("abbrechen", f"Zustand {z.value}")

    def _melde_entscheidung(self, entscheidung: Fehlerentscheidung) -> None:
        eintrag_id = self._fehler_eintrag_id
        versuch = self._laufinfo[eintrag_id].versuch if eintrag_id in self._laufinfo else None
        self._melde(
            "fehlerentscheidung",
            f"Fehlerentscheidung: {entscheidung.value}",
            eintrag_id=str(eintrag_id),
            versuch=versuch,
            entscheidung=entscheidung.value,
            fehlerstrategie=self._strategie.bezeichnung,
        )
        with self._sperre:
            self._fehler_offen = None
            self._fehler_eintrag_id = None

    def _skript_entscheidung_erlaubt(
        self, entscheidung: Fehlerentscheidung, eintrag_id: UUID
    ) -> bool:
        """Zulässigkeit einer Fehlerentscheidung im Durchgang mit Skript-Freigabe (R-081).

        Wiederholen nur bei überspringbaren Fehlerarten und höchstens
        :data:`MAX_WIEDERHOLUNGEN_SKRIPT` Mal je Messung; Überspringen nie nach den Arten in
        ``IMMER_ANHALTEN``. Alles andere beendet den Durchgang (keine Person am Gerät).
        """
        info = self._laufinfo.get(eintrag_id)
        art = info.fehlerart if info is not None else None
        versuch = info.versuch if info is not None else MAX_WIEDERHOLUNGEN_SKRIPT + 1
        if entscheidung is Fehlerentscheidung.WIEDERHOLEN:
            return wiederholung_erlaubt(art, versuch)
        return art is not None and art not in {a.value for a in IMMER_ANHALTEN}

    def _fehlerentscheidung(self, entscheidung: Fehlerentscheidung) -> None:
        eintrag_id = self._fehler_eintrag_id
        if entscheidung is Fehlerentscheidung.ABBRECHEN or eintrag_id is None:
            self._abbrechen()
            return
        auftrag = self._auftrag
        if (
            auftrag is not None
            and auftrag.skript_freigabe is not None
            and not self._skript_entscheidung_erlaubt(entscheidung, eintrag_id)
        ):
            self._melde(
                "fehlerentscheidung_abgelehnt",
                f"Entscheidung '{entscheidung.value}' nicht zulässig im Durchgang mit "
                "Skript-Freigabe (Fehlerart oder Wiederholungsgrenze): Durchgang wird abgebrochen",
                eintrag_id=str(eintrag_id),
                entscheidung=entscheidung.value,
            )
            self._abbrechen()
            return
        self._melde_entscheidung(entscheidung)
        if entscheidung is Fehlerentscheidung.WIEDERHOLEN:
            self._eintrag_zustand(eintrag_id, MessungZustand.WARTEND, von="fehler")
        else:
            self._setze_info(eintrag_id, uebersprungen=True)
            self._melde(
                "uebersprungen_nach_fehler",
                f"Eintrag {eintrag_id} nach Fehler übersprungen",
                eintrag_id=str(eintrag_id),
            )
        self._weiter_nach_messung()

    def _weiter_nach_messung(self) -> None:
        if self._pause_vorgemerkt:
            self._pause_vorgemerkt = False
            self._wechsle(DurchgangZustand.PAUSIERT)
        else:
            self._wechsle(DurchgangZustand.LAEUFT)

    # --- Durchgang ---------------------------------------------------------------------

    def _starte_durchgang(self, auftrag: DurchgangsAuftrag) -> None:
        if self._zustand is not DurchgangZustand.BEREIT:
            self._verwerfen("start", f"Zustand {self._zustand.value}")
            return
        if self._probe.aktiv:
            self._verwerfen("start", "Probe-Anregung aktiv: zuerst probe_stopp")
            return
        self._probe_zuruecksetzen()  # der Durchgang lädt eigene Einstellungen und Punkte
        self._loesche_nachlauf_kennung()  # eine geschluckte Unterbrechung gilt nur ihrem Durchgang
        if self._verbindung is None:
            self._verwerfen("start", "keine Verbindung zum Gerät")
            return
        if auftrag.betriebsart != self._betriebsart:
            self._verwerfen(
                "start",
                f"Auftrag für Betriebsart {auftrag.betriebsart}, aktives Gerät ist "
                f"{self._betriebsart}; bitte erneut starten",
            )
            return
        if self._betriebsart == "messen" and not auftrag.messen_bestaetigt:
            self._verwerfen("start", "MESSEN ohne ausdrückliche Bestätigung des Durchgangs")
            return
        if auftrag.skript_freigabe is not None and self._betriebsart != "messen":
            self._verwerfen("start", "Skript-Freigabe gilt nur in der Betriebsart messen")
            return
        if self._betriebsart == "messen" and auftrag.quelle == QUELLE_SKRIPT:
            # Zweite Prüfung der Freischaltbedingungen (R-081, ADR-042): jetzt, im Geräte-Thread,
            # gegen alles, was sich seit der Prüfung in der Sitzung geändert haben kann.
            fehlend = fehlende_bedingungen(pruefe_freigabe(self._freigabe_lage(auftrag)))
            if fehlend:
                self._verwerfen(
                    "start", "Messen aus dem Skript nicht freigegeben: " + "; ".join(fehlend)
                )
                return
        try:
            ordner = lege_durchgangsordner(
                auftrag.messdaten_wurzel, auftrag.name, self._uhr.jetzt()
            )
        except (OSError, ValueError, RuntimeError) as fehler:
            self._verwerfen("start", f"Durchgangsordner nicht anlegbar: {fehler}")
            return
        with self._sperre:
            self._auftrag = auftrag
            self._strategie = self._strategie_vorgabe or (
                UeberspringenBeiFehler()
                if auftrag.bei_fehler_ueberspringen
                else PausierenUndNachfragen()
            )
            self._durchgang_id = uuid4()
            self._ordner = ordner
            self._ergebnis = None
            self._nummern = {}
            self._grundnamen = {}
            self._bilanz = ()
            self._punktdauer_s = None
            self._pause_vorgemerkt = False
            self._erste_trockenmessung = True
            self._letzter_abgleich_hinweis = None
            self._abbruch_gemeldet = False
            self._skript_freigabe_feld = self._baue_freigabefeld(auftrag)
            freigabefeld = self._skript_freigabe_feld
        self._ereignisprotokoll = Ereignisprotokoll(ordner / EREIGNISPROTOKOLL)
        self._melde(
            "durchgang_start",
            f"Durchgang '{auftrag.name}' gestartet",
            durchgang_id=str(self._durchgang_id),
            ordner=str(ordner),
            betriebsart=auftrag.betriebsart,
            quelle=auftrag.quelle,
            skript=dict(auftrag.skript) if auftrag.skript is not None else None,
            trockenlauf=auftrag.trockenlauf,
            paket_version=self._build.paket_version,
            git_hash=self._build.git_hash,
            git_dirty=self._build.git_dirty,
            fehlerstrategie=self._strategie.bezeichnung,
            bei_fehler_ueberspringen=auftrag.bei_fehler_ueberspringen,
            konfiguration=self._konfig_info,
            startangaben=[dict(a) for a in auftrag.startangaben],
            **({"skript_freigabe": freigabefeld} if freigabefeld is not None else {}),
            **(
                {"amplitudengrenze_v": auftrag.oberflaechen_freigabe.anregung_amplitude_max_v}
                if auftrag.oberflaechen_freigabe is not None
                else {}
            ),
        )
        try:
            speichere_warteschlange(
                self._ws.eintraege(),
                ordner / WARTESCHLANGENKOPIE,
                paket_version=self._build.paket_version,
                git_hash=self._build.git_hash,
                jetzt=self._uhr.jetzt,
            )
        except (OSError, ValueError) as fehler:
            self._melde("fehler", f"Warteschlangenkopie nicht geschrieben: {fehler}")
        self._durchgang_offen = True
        if auftrag.messfreigabe:
            try:
                self._aufruf("setze_messfreigabe", lambda: self.geraet.setze_messfreigabe(True))
            except ZeitlimitFehler as fehler:
                self._markiere_verloren(haengt=True)
                self._geraet_unklar(None, f"Messfreigabe setzen hängt: {fehler.text}", fehler)
                return
            except GeraeteFehler as fehler:
                self._melde("fehler", f"Messfreigabe verweigert: {fehler.text}")
                self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
                return
            self._freigabe_gesetzt = True
        self._wechsle(DurchgangZustand.LAEUFT)

    def _eintraege_zusammenfassung(self) -> list[dict[str, object]]:
        ergebnis: list[dict[str, object]] = []
        for e in self._ws.eintraege():
            zustand = e.zustand.value
            info = self._laufinfo.get(e.id)
            ergebnis.append(
                {
                    "eintrag_id": str(e.id),
                    "art": "messung" if isinstance(e, Messung) else "pausenpunkt",
                    "name": e.name if isinstance(e, Messung) else e.text,
                    "zustand": zustand,
                    "hinweis": _hinweis(e),
                    "uebersprungen": bool(info and info.uebersprungen),
                    "versuch": e.versuch if isinstance(e, Messung) else None,
                }
            )
        return ergebnis

    def _beende_durchgang(
        self, ergebnis: DurchgangErgebnis, *, geraet_verloren: bool = False
    ) -> None:
        offen = self._beende_messanregung(None)  # Absicherung: normalerweise schon beendet
        if offen is not None and not geraet_verloren:
            self._geraet_unklar(None, offen)
            return
        if self._freigabe_gesetzt and not geraet_verloren:
            try:
                self._aufruf("setze_messfreigabe", lambda: self.geraet.setze_messfreigabe(False))
            except ZeitlimitFehler as fehler:
                self._markiere_verloren(haengt=True)
                self._geraet_unklar(None, f"Messfreigabe entziehen hängt: {fehler.text}", fehler)
                return
            except GeraeteFehler as fehler:
                self._melde("fehler", f"Messfreigabe nicht entzogen: {fehler.text}")
        self._freigabe_gesetzt = False
        self._durchgang_offen = False
        bilanz = tuple(
            e.id
            for e in self._ws.eintraege()
            if isinstance(e, Messung)
            and (e.id in self._nummern or e.zustand is MessungZustand.WARTEND)
        )
        with self._sperre:
            self._ergebnis = ergebnis
            self._fortschritt = None
            self._aktiv = None
            self._bilanz = bilanz
            self._skript_freigabe_feld = None  # die Freigabe gilt nur für diesen Durchgang
        if ergebnis is DurchgangErgebnis.VOLLSTAENDIG:
            self._benachrichtige(Anlass.DURCHGANG_FERTIG)
        elif ergebnis is DurchgangErgebnis.ABGEBROCHEN and not self._abbruch_gemeldet:
            self._benachrichtige(Anlass.DURCHGANG_ABGEBROCHEN)
        # GERAET_UNKLAR wurde schon beim Verlust des Geräts gemeldet (_geraet_unklar).
        self._melde(
            "durchgang_beendet",
            f"Durchgang beendet ({ergebnis.value})",
            ergebnis=ergebnis.value,
            eintraege=self._eintraege_zusammenfassung(),
        )
        self._wechsle(DurchgangZustand.BEENDET)
        self._ereignisprotokoll = None

    # --- Messung -----------------------------------------------------------------------

    def _starte_naechsten(self) -> None:
        if self._geraet_verloren:  # Absicherung: nie eine Messung an einem verlorenen Gerät
            self._geraet_unklar(None, "Gerät verloren, keine weitere Messung")
            return
        eintrag = self._ws.naechsten_beanspruchen()
        if eintrag is None:
            self._beende_durchgang(DurchgangErgebnis.VOLLSTAENDIG)
            return
        if isinstance(eintrag, Pausenpunkt):
            self._melde(
                "eintrag_zustand",
                f"Pausenpunkt erreicht: {eintrag.text}",
                eintrag_id=str(eintrag.id),
                von="wartend",
                nach=eintrag.zustand.value,
            )
            with self._sperre:
                self._pausenpunkt_id = eintrag.id
            self._benachrichtige(Anlass.PAUSENPUNKT)
            self._wechsle(DurchgangZustand.WARTET_AUF_BESTAETIGUNG)
            return
        self._melde(
            "eintrag_zustand",
            f"Messung gestartet: {eintrag.name}{_wdh(eintrag.versuch)}",
            eintrag_id=str(eintrag.id),
            von="wartend",
            nach=eintrag.zustand.value,
            versuch=eintrag.versuch,
        )
        self._fuehre_messung_aus(eintrag)

    def _grundname_belegt(self, ordner: Path, name: str) -> bool:
        """Standardname schon vergeben: Datei im Ordner, im Durchgang reserviert oder gewählt."""
        schluessel = name.casefold()
        if schluessel in {g.casefold() for g in self._grundnamen.values()}:
            return True
        gewaehlt = (e.dateiname for e in self._ws.eintraege() if isinstance(e, Messung))
        if any(g is not None and g.casefold() == schluessel for g in gewaehlt):
            return True
        endungen = (ENDUNG_MESSDATEI, ENDUNG_PROTOKOLL, ENDUNG_EINSTELLUNGEN)
        return any((ordner / (name + endung)).exists() for endung in endungen)

    def _fuehre_messung_aus(self, m: Messung) -> None:
        auftrag = self._auftrag
        ordner = self._ordner
        assert auftrag is not None and ordner is not None
        nummer = self._nummern.setdefault(m.id, len(self._nummern) + 1)
        zeit_start = self._uhr.jetzt()
        grundname = m.dateiname or self._grundnamen.get(m.id)
        if grundname is None:
            # R-026: Standardname mit Datum des Starts und Zähler bei Kollision; eine
            # Wiederholung behält ihn (``_v<k>``). Ein gewählter Name gilt genau so.
            grundname = standard_grundname(
                zeit_start.date(), lambda name: self._grundname_belegt(ordner, name)
            )
            self._grundnamen[m.id] = grundname
        basis = dateibasis(grundname, m.versuch)
        aktiv = _Aktiv(
            messung=m,
            position=self._ws.index_von(m.id),
            nummer=nummer,
            basis=basis,
            zielpfad=ordner / (basis + ENDUNG_MESSDATEI),
            protokollpfad=ordner / (basis + ENDUNG_PROTOKOLL),
            zeit_start=zeit_start,
            t_start_s=self._uhr.monotonic(),
            zeitlimit_s=m.zeitlimit_s if m.zeitlimit_s is not None else self._konf.zeitlimit_s,
        )
        with self._sperre:
            self._aktiv = aktiv
        self._setze_info(
            m.id,
            nummer=nummer,
            versuch=m.versuch,
            zeit_start=aktiv.zeit_start,
            zeit_ende=None,
            messdatei=str(aktiv.zielpfad),
            protokolldatei=str(aktiv.protokollpfad),
            fehlerart=None,
            fehlertext=None,
            uebersprungen=False,
            trockenlauf=auftrag.trockenlauf,
        )
        vorpruefung = self._vorpruefung(aktiv)
        if vorpruefung is not None:
            self._messung_fehler(aktiv, FehlerArt.VORPRUEFUNG, vorpruefung, None)
            return
        anregung_problem = self._pruefe_messanregung_vorab(aktiv)
        if anregung_problem is not None:
            self._messung_fehler(aktiv, anregung_problem[0], anregung_problem[1], None)
            return
        if (
            auftrag.skript_freigabe is not None
            and not auftrag.trockenlauf
            and m.zeitlimit_s is None
        ):
            # Pflicht bei Skript-Messen (R-081): wirkt auch auf nachträglich geänderte Einträge.
            self._messung_fehler(
                aktiv,
                FehlerArt.VERWEIGERT,
                "Messen aus dem Skript braucht ein ausdrückliches zeitlimit_s an der Messung "
                "(Standard-Zeitlimit gilt hier nicht): Scan verweigert",
                None,
            )
            return
        parameter_begonnen = False
        # Anregung (``generator.*``) geht nie durch ``setze_parameter`` (ADR-051)
        rest, _anregung = trenne_anregung(m.parameter)
        try:
            if self._aufruf("zustand", self.geraet.zustand) is not GeraeteZustand.GESTOPPT:
                self._messung_fehler(
                    aktiv,
                    FehlerArt.GERAET_NICHT_BEREIT,
                    "Gerät nicht bereit: Zustand ≠ gestoppt (fremde Messung?)",
                    None,
                )
                return
            if m.einstellungsdatei is not None or m.parameter:
                with self._sperre:  # die Messung ersetzt bzw. ändert den PSV-Stand
                    self._geladene_set = None
            if m.einstellungsdatei is not None:
                datei = m.einstellungsdatei
                self._aufruf("lade_einstellungen", lambda: self.geraet.lade_einstellungen(datei))
            if rest:
                parameter_begonnen = True
                self._aufruf("setze_parameter", lambda: self.geraet.setze_parameter(rest))
                ist = self._aufruf(
                    "lies_parameter", lambda: self.geraet.lies_parameter(tuple(rest))
                )
                abweichung = self._vergleiche(aktiv, rest, ist)
            else:
                abweichung = None
            stand = self._aufruf("lies_einstellungsstand", self.geraet.lies_einstellungsstand)
            bereich_abweichung = self._pruefe_frequenzbereich(aktiv, rest, stand)
            if bereich_abweichung is not None:
                abweichung = (
                    bereich_abweichung
                    if abweichung is None
                    else f"{abweichung}; {bereich_abweichung}"
                )
            aktiv.einstellungen_ist = einstellungsstand_zu_dict(stand)
            aktiv.messpunkte = stand.messpunkte_anzahl
            self._merke_einstellungsstand(aktiv, stand)
            self._lese_abgleich(aktiv)
            if abweichung is not None:
                self._messung_fehler(aktiv, FehlerArt.ABWEICHUNG, abweichung, None)
                return
            if stand.modus != ERWARTETER_MODUS:
                self._messung_fehler(
                    aktiv,
                    FehlerArt.ABWEICHUNG,
                    f"Modus nach dem Laden {stand.modus!r}, erwartet {ERWARTETER_MODUS!r}",
                    None,
                )
                return
            if self._pruefe_abgleich_vor_messung(aktiv):
                return
            absichern = auftrag.generator_absichern
            # Skript: Anregung aus den Parametern; Oberfläche: aktiver Generator aus der .set
            aus_set = (
                absichern
                and auftrag.quelle == QUELLE_OBERFLAECHE
                and not generator_aus_stand(stand).unbedenklich
            )
            if absichern and (aus_set or aktiv.anregung is not None):
                if self._abbruch_vor_scan(aktiv):
                    return
                # Reihenfolge: Load und Parameter sind gelaufen, danach folgt kein Load mehr
                anregung_fehler = (
                    self._uebernimm_set_anregung(aktiv, generator_aus_stand(stand))
                    if aus_set
                    else self._bereite_messanregung(aktiv)
                )
                if anregung_fehler is not None:
                    self._messung_fehler(aktiv, anregung_fehler[0], anregung_fehler[1], None)
                    return
            if self._konf.einstellungen_sichern:
                ziel = str(ordner / (basis + ENDUNG_EINSTELLUNGEN))
                self._aufruf(
                    "speichere_einstellungen", lambda: self.geraet.speichere_einstellungen(ziel)
                )
            if auftrag.trockenlauf:
                self._schliesse_messung(aktiv, MessungZustand.FERTIG)
                return
            if absichern:
                # Zuletzt, nach dem Sichern (Settings.Save): frisch lesen, dann sofort ScanEx
                scan_fehler = self._pruefe_generator_vor_scan(aktiv)
                if scan_fehler is not None:
                    self._messung_fehler(aktiv, scan_fehler[0], scan_fehler[1], None)
                    return
            if self._abbruch_vor_scan(aktiv):
                return
            self._starte_scan(aktiv)
        except ZeitlimitFehler as fehler:
            self._haenger(aktiv, fehler)
        except GeraetNichtBereitFehler as fehler:
            if self._stoppe_nach_startfehler(aktiv, fehler):
                return
            if self._lese_stand_tolerant(aktiv, parameter_begonnen, fehler):
                return
            self._messung_fehler(aktiv, FehlerArt.GERAET_NICHT_BEREIT, fehler.text, fehler)
        except VerweigertFehler as fehler:
            if self._lese_stand_tolerant(aktiv, parameter_begonnen, fehler):
                return
            self._messung_fehler(aktiv, FehlerArt.VERWEIGERT, fehler.text, fehler)
        except GeraeteFehler as fehler:
            if self._stoppe_nach_startfehler(aktiv, fehler):
                return
            if self._lese_stand_tolerant(aktiv, parameter_begonnen, fehler):
                return
            self._messung_fehler(aktiv, FehlerArt.GERAET, fehler.text, fehler)

    def _starte_scan(self, aktiv: _Aktiv) -> None:
        """``ScanEx``; Anlauf und Phase stehen schon **vor** dem Aufruf (M5).

        Wirft ``ScanEx`` oder trifft Strg+C den Aufruf, kann der Scan angenommen sein: Der Anlauf
        bleibt offen. Nur eine Ablehnung vor ``ScanEx`` nimmt ihn zurück.
        """
        aktiv.t_scan_s = self._uhr.monotonic()
        aktiv.anlauf = anlauf = ScanAnlauf(
            lambda: dateigroesse(aktiv.zielpfad),
            self._uhr.monotonic,
            self._konf.scan_anlauf_frist_s,
            self._konf.scan_ruhe_s,
        )
        aktiv.scan_gestartet = True
        aktiv.phase = "scan"
        try:
            # ScanEx blockiert evtl. bis zum Scanende: Grenze ist das Zeitlimit der Messung.
            self._aufruf(
                "starte_scan",
                lambda: self.geraet.starte_scan(str(aktiv.zielpfad)),
                grenze_s=aktiv.zeitlimit_s,
            )
        except GeraeteFehler as fehler:
            if fehler.vor_start or isinstance(fehler, VerweigertFehler | AbweichungFehler):
                aktiv.anlauf = None
                aktiv.scan_gestartet = False
                aktiv.phase = "vorbereitung"
            raise
        finally:
            anlauf.beginne()  # die Frist zählt ab dem Ende von ScanEx, auch nach Strg+C

    def _abbruch_vor_scan(self, aktiv: _Aktiv) -> bool:
        """Beendet die Messung vor dem Scan, wenn Abbruch oder Thread-Ende schon verlangt ist.

        Befehle verarbeitet die Steuerung erst nach der Vorbereitung; ohne diese Prüfung startete
        ``ScanEx`` noch, mit Anregung auch den Generator (nach dem Ende des Skripts ohne Aufsicht).
        Wartendes ``pause``/``fortsetzen`` für diesen Durchgang (bis zu einem neuen ``Start``) ist
        durch den Abbruch überholt und wird mit erledigt.

        Returns
        -------
        bool
            ``True``: Messung ``ABGEBROCHEN`` und Durchgang beendet (der Aufrufer kehrt zurück).
        """
        with self._befehle.mutex:
            offen = self._befehle.queue
            wunsch = [b for b in offen if isinstance(b, _Einfach) and b.art == "abbrechen"]
            ueberholt = [
                b
                for b in takewhile(lambda b: not isinstance(b, _Start), offen)
                if wunsch and isinstance(b, _Einfach) and b.art in ("pause", "fortsetzen")
            ]
            for b in (*wunsch, *ueberholt):  # träfen sonst den schon beendeten Durchgang
                offen.remove(b)
        if not wunsch and not self._thread_ende.is_set():
            return False
        if wunsch:
            self._melde("befehl", "abbrechen", befehl="abbrechen")
        for b in ueberholt:
            self._melde("befehl", f"{b.art} (durch Abbrechen überholt)", befehl=b.art)
        self._wechsle(DurchgangZustand.ABBRUCH_LAEUFT)
        self._schliesse_messung(aktiv, MessungZustand.ABGEBROCHEN)
        return True

    def _stoppe_nach_startfehler(self, aktiv: _Aktiv, fehler: GeraeteFehler) -> bool:
        """Stop nach einem fehlgeschlagenen ``ScanEx`` ohne Anregung (der Scan kann laufen).

        Mit offener Anregung macht das der Nachlauf. Sendet das Gerät den Stop (eigener Scan) oder
        ist der Anlauf noch offen, wartet die Stop-Phase; erst danach folgt der Fehler der Messung
        bzw. bei ungeklärtem Anlauf ``GERAET_UNKLAR``. Ohne begonnenen ``ScanEx`` ohne Wirkung.

        Returns
        -------
        bool
            ``True``, wenn der weitere Ablauf (Stop-Phase, ``GERAET_UNKLAR``) übernommen ist.
        """
        if aktiv.t_scan_s is None or self._messanregung is not None or fehler.vor_start:
            return False
        aktiv.fehler = (FehlerArt.GERAET, fehler.text, fehler)
        self._sende_stop(aktiv, "fehler")
        uebernommen = self._aktiv is None or aktiv.stop_gesendet or aktiv.anlauf is not None
        if uebernommen:
            aktiv.scan_gestartet = True  # Stop galt einem eigenen Scan: Datei kann entstanden sein
            self._melde("fehler", f"Scanstart fehlgeschlagen: {fehler.text}")
        return uebernommen

    def _lese_stand_tolerant(
        self, aktiv: _Aktiv, parameter_begonnen: bool, ursprung: GeraeteFehler
    ) -> bool:
        """Liest im Fehlerpfad den Einstellungsstand, soweit möglich (BW-4/BW-6, A3).

        Nur wenn das Setzen der Parameter begonnen hatte und der Stand noch nicht gelesen
        ist; sonst stünde ein Stand im Protokoll, der nicht zur Messung gehört. Ein normaler
        Gerätefehler beim Lesen wird verworfen: der ursprüngliche Fehler bleibt Status und
        Fehlerart der Messung. Überschreitet der Aufruf die Aufrufgrenze (K-U2b), gilt wie
        überall ein Hänger: ``GERAET_UNKLAR`` über :meth:`_haenger`, keine weiteren
        Geräteaufrufe; der ursprüngliche Fehlertext steht im Text des Hängers.

        Returns
        -------
        bool
            ``True``, wenn der Hänger-Pfad die Messung beendet hat (Aufrufer kehrt zurück).
        """
        if not parameter_begonnen or aktiv.einstellungen_ist is not None:
            return False
        try:
            stand = self._aufruf("lies_einstellungsstand", self.geraet.lies_einstellungsstand)
        except ZeitlimitFehler as haenger:
            self._haenger(aktiv, haenger, ursprung=ursprung)
            return True
        except GeraeteFehler:
            return False
        aktiv.einstellungen_ist = einstellungsstand_zu_dict(stand)
        return False

    @staticmethod
    def _geaenderte_zeilen(aktiv: _Aktiv) -> list[dict[str, object]]:
        """Protokollzeilen ``geaenderte_parameter``, auch im Fehlerfall vollständig (A3).

        Ohne gelesene Zeilen (die Rückprobe der Parameter lief nicht) stehen die Soll-Werte
        mit ``ist = None``; dann wird das Ist der Bandbreite aus dem nachgelesenen Stand
        ergänzt. Zeilen aus der Rückprobe bleiben unverändert, auch mit ``ist = None``
        (PSV lieferte nichts). Gehört ``fft.bandbreite_hz`` zur Messung, fehlen aber die Zeilen
        für Von/Bis (Fehler vor deren Rückprobe), werden sie mit Soll 0 bzw. Soll-Bandbreite
        ergänzt; das Ist stammt aus dem Einstellungsstand, soweit er gelesen werden konnte,
        sonst ``None``. Ergänzt wird nur in Kopien; ``aktiv.geaenderte`` bleibt unverändert.
        """
        parameter, _anregung = trenne_anregung(aktiv.messung.parameter)
        rueckprobe_lief = bool(aktiv.geaenderte)
        zeilen: list[dict[str, object]] = (
            [dict(z) for z in aktiv.geaenderte]
            if rueckprobe_lief
            else [
                {"schluessel": k, "einheit": KATALOG.spec(k).einheit, "soll": v, "ist": None}
                for k, v in parameter.items()
            ]
        )
        bandbreite = parameter.get("fft.bandbreite_hz")
        if bandbreite is None:
            return zeilen
        vorhanden = {z["schluessel"] for z in zeilen}
        gruppen = (aktiv.einstellungen_ist or {}).get("gruppen")
        fft = gruppen.get("fft") if isinstance(gruppen, dict) else None
        # Ist der Bandbreite aus dem nachgelesenen Stand, nur wenn die Rückprobe nicht lief.
        for z in zeilen:
            if not rueckprobe_lief and z["schluessel"] == "fft.bandbreite_hz":
                z["ist"] = fft.get("bandbreite_hz") if isinstance(fft, dict) else None
        for schluessel, feld, soll_hz in (
            ("fft.start_frequenz_hz", "start_frequenz_hz", 0.0),
            ("fft.end_frequenz_hz", "end_frequenz_hz", float(bandbreite)),
        ):
            if schluessel not in vorhanden:
                ist = fft.get(feld) if isinstance(fft, dict) else None
                zeilen.append(
                    {"schluessel": schluessel, "einheit": "Hz", "soll": soll_hz, "ist": ist}
                )
        return zeilen

    def _lese_abgleich(self, aktiv: _Aktiv) -> None:
        """R-003a: Abgleich nach dem Laden lesen und für das Protokoll merken.

        Ein Gerät ohne :class:`Abgleichsleser` oder ein Gerätefehler beim Lesen ist
        „nicht lesbar“ (mit Grund), keine Unterbrechung. Ein Hänger
        (:class:`ZeitlimitFehler`) läuft über den bestehenden Hängerpfad.
        """
        geraet = self.geraet
        if not isinstance(geraet, Abgleichsleser):
            aktiv.abgleich_grund = "Gerät bietet kein Lesen des Abgleichs an"
            return
        aktiv.abgleich_lesen_begonnen = True
        try:
            aktiv.abgleich = self._aufruf("lies_abgleich", geraet.lies_abgleich)
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as fehler:
            aktiv.abgleich_grund = f"lies_abgleich fehlgeschlagen: {fehler.text}"
            return
        aktiv.abgleich_zeit = zeitstempel(self._uhr.jetzt())

    def _pruefe_abgleich_vor_messung(self, aktiv: _Aktiv) -> bool:
        """R-003b: Hinweis, Warnung oder Fehler je nach Modus; ``True`` = Messung beendet."""
        regel = self._konf.abgleich
        aktiv.abgleich_gate_gelaufen = True
        pruefung = pruefe_abgleich(aktiv.abgleich, aktiv.abgleich_grund, regel)
        hinweise = list(abgleich_hinweise(aktiv.abgleich, aktiv.abgleich_grund))
        hinweise.extend(b for b in pruefung.befunde if b not in hinweise)
        text = "; ".join(hinweise)
        m = aktiv.messung
        if text and text != self._letzter_abgleich_hinweis:
            self._melde(
                "abgleich_hinweis",
                f"Abgleich auffällig: {text}",
                eintrag_id=str(m.id),
                grenzen=pruefung_zu_dict(regel, pruefung)["grenzen"],
            )
        self._letzter_abgleich_hinweis = text
        if pruefung.ergebnis not in (PruefErgebnis.NICHT_BESTANDEN, PruefErgebnis.NICHT_PRUEFBAR):
            return False
        meldung = f"Abgleich {ergebnis_text(pruefung.ergebnis)}: " + "; ".join(pruefung.befunde)
        if regel.modus is AbgleichModus.WARNEN:
            self._melde(
                "abgleich_warnung",
                f"Messung '{m.name}'{_wdh(m.versuch)}: {meldung}",
                eintrag_id=str(m.id),
            )
            return False
        self._messung_fehler(aktiv, FehlerArt.ABGLEICH, meldung, None)
        return True

    def _abgleichfeld(self, aktiv: _Aktiv) -> dict[str, object]:
        """Protokollfeld ``abgleich`` (immer vorhanden, auch bei Fehler und Abbruch)."""
        regel = self._konf.abgleich
        grund = aktiv.abgleich_grund
        if aktiv.abgleich is None and grund is None:
            if aktiv.abgleich_lesen_begonnen:
                grund = "Messung endete beim Lesen des Abgleichs (Hänger), Ergebnis nicht erhalten"
            else:
                grund = "Lesen des Abgleichs nicht erreicht (Messung vorher beendet)"
        if aktiv.abgleich_gate_gelaufen:
            pruefung = pruefung_zu_dict(regel, pruefe_abgleich(aktiv.abgleich, grund, regel))
        else:
            pruefung = pruefung_nicht_ausgefuehrt_zu_dict(regel)
        return abgleich_zu_dict(
            aktiv.abgleich,
            grund,
            aktiv.abgleich_zeit,
            pruefung,
            ohne_set=aktiv.messung.einstellungsdatei is None,
        )

    def _merke_einstellungsstand(self, aktiv: _Aktiv, stand: EinstellungsStand) -> None:
        """Merkt den nach dem Laden gelesenen Stand je Einstellungsdatei (Dialog 3.9)."""
        datei = aktiv.messung.einstellungsdatei
        quelle = f"nach Laden von {datei}" if datei is not None else "bei Messung ohne .set"
        geraete_stand = self._geraete_stand_aus(stand, quelle)
        with self._sperre:
            self._geraete_stand = geraete_stand
            herkunft = self._herkunft()
            if (
                datei is not None
                and aktiv.einstellungsdatei_kennung is not None
                and herkunft is not None
            ):
                self._kenntnis[pfad_schluessel(datei)] = EinstellungsKenntnis(
                    einstellungsdatei=datei,
                    kennung=aktiv.einstellungsdatei_kennung,
                    stand=geraete_stand,
                    herkunft=herkunft,
                )

    def _freigabe_lage(self, auftrag: DurchgangsAuftrag) -> FreigabeLage:
        """Zweite, unabhängige Erhebung der Freischaltbedingungen im Geräte-Thread (R-081)."""
        nachweis = auftrag.skript_freigabe
        with self._sperre:
            verbindung = self._verbindung
            verbunden = (
                verbindung is not None and self._geraet is not None and not self._geraet_verloren
            )
            ruhe = self._zustand is DurchgangZustand.BEREIT
            probe_aktiv = self._probe.aktiv
        erste = next((e for e in self._ws.eintraege() if isinstance(e, Messung)), None)
        erste_def = messung_definition(erste) if erste is not None else None
        wurzel = auftrag.messdaten_wurzel
        # Gleiche Regeln wie die Sitzung (``pruefe_messdaten_ordner``), nicht nur ``os.access``
        try:
            wurzel_probleme = pruefe_messdaten_ordner(wurzel)
            wurzel_ok = (
                not wurzel_probleme and wurzel.is_dir() and os.access(wurzel, os.W_OK | os.X_OK)
            )
        except OSError as exc:  # z. B. PermissionError bei resolve()/exists(): fail-closed
            wurzel_probleme = (f"Prüfung nicht möglich ({type(exc).__name__}: {exc})",)
            wurzel_ok = False
        haken = self._probe_haken.sperre_gehalten
        try:
            sperre_ok = haken is not None and bool(haken())
        except Exception:  # eine fehlerhafte Prüfung sperrt (fail-closed)
            sperre_ok = False
        wartende = tuple(
            e
            for e in self._ws.eintraege()
            if isinstance(e, Messung) and e.zustand is MessungZustand.WARTEND
        )
        anregung_ok, anregung_text = pruefe_anregung_reihe(
            wartende,
            freigabe=nachweis.freigabe if nachweis is not None else None,
            konfig_max_v=self._konf.generator_amplitude_max_v,
        )
        return FreigabeLage(
            freigabe_vorhanden=nachweis is not None,
            erste_messung_unveraendert=(
                nachweis is not None
                and erste_def is not None
                and erste_def == nachweis.erste_messung
            ),
            verbunden=verbunden,
            gestoppt=verbindung is not None and verbindung.zustand is GeraeteZustand.GESTOPPT,
            meldungen_unterdrueckt=verbindung is not None and verbindung.meldungen_unterdrueckt,
            wurzel_ok=wurzel_ok,
            wurzel_text=(
                f"Messdaten-Wurzel beschreibbar: {wurzel}"
                if wurzel_ok
                else f"Messdaten-Wurzel ungeeignet: {'; '.join(wurzel_probleme)}"
                if wurzel_probleme
                else f"Messdaten-Wurzel fehlt oder ist nicht beschreibbar: {wurzel}"
            ),
            sperre_gehalten=sperre_ok,
            probe_aktiv=probe_aktiv,
            ruhe=ruhe,
            anregung_gedeckt=anregung_ok,
            anregung_text=anregung_text,
        )

    def _baue_freigabefeld(self, auftrag: DurchgangsAuftrag) -> dict[str, object] | None:
        """Feld ``skript_freigabe`` für Ereignis und Messprotokolle (unter der Sperre aufrufen)."""
        nachweis = auftrag.skript_freigabe
        if nachweis is None:
            return None
        trocken = self._trockenlauf_durchgang_id
        return protokollfeld(
            nachweis,
            {
                "git_hash": self._build.git_hash,
                "git_dirty": self._build.git_dirty,
                "trockenlauf_durchgang_id": str(trocken) if trocken is not None else None,
                "wiederholungen_max_je_messung": MAX_WIEDERHOLUNGEN_SKRIPT,
                "durchgang_start": zeitstempel(self._uhr.jetzt()),
            },
        )

    def _generator_verbietet_scan(self) -> str | None:
        """Liest den Generatorstand frisch vor dem Scan; Text, wenn der Scan verweigert wird.

        Nur ein gelesenes „aus“ erlaubt den Scan (ADR-044): Generator aktiv, ``GeneratorsOn``
        ``True``, mehr als ein Generator oder nicht lesbar verweigern den Scan, weil ``ScanEx``
        einen in der Einstellung aktiven Generator selbst startet ([HB] 8-3). Der Offset ist
        nicht lesbar (O16) und geht nicht in die Entscheidung ein. ``None``: unbedenklich.
        """
        try:
            stand = self._aufruf("lies_einstellungsstand", self.geraet.lies_einstellungsstand)
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as fehler:
            return f"Generatorzustand nicht lesbar ({fehler.text}): {self._generator_hinweis()}"
        generator = generator_aus_stand(stand)
        if generator.unbedenklich:
            return None
        return self._stand_verweigert(generator)

    def _stand_verweigert(self, generator: GeneratorStand) -> str:
        """Ursache und Handlungshinweis; die Rohwerte stehen nur im Ereignisprotokoll."""
        text = f"{stand_text(generator)}: {self._generator_hinweis()}"
        self._protokolliere_rohwerte(text, dataclasses.asdict(generator))
        return text

    def _generator_hinweis(self) -> str:
        return HINWEIS_SKRIPT if self._ist_skript() else HINWEIS_SET

    def _protokolliere_rohwerte(self, text: str, werte: Mapping[str, object]) -> None:
        self.schreibe_ins_ereignisprotokoll(ART_ROHWERTE, text, rohwerte=rohwerte(werte))

    def _ist_skript(self) -> bool:
        return self._auftrag is not None and self._auftrag.quelle == QUELLE_SKRIPT

    # --- Anregung im Messweg (Skript: A5-3, ADR-051; Oberfläche: Entscheid 2026-12-30) ----------

    def _pruefe_messanregung_vorab(self, aktiv: _Aktiv) -> tuple[FehlerArt, str] | None:
        """Prüft die Anregung der Messung ohne Geräteaufruf; merkt den Auftrag in ``aktiv``.

        Trockenlauf: nur die Form (Schlüssel, Pflichtwerte, Wertebereiche), nie ein Gerät. Ohne
        Skript-Freigabe (Oberfläche, Simulator-Probelauf) ist jede Anregung eine
        ``VORPRUEFUNG``. Mit Freigabe gilt zusätzlich: erklärt, Amplitude plus Betrag des Offsets
        höchstens die Grenze (Minimum aus Freigabe und Konfiguration, nie über der Obergrenze).
        """
        m = aktiv.messung
        _rest, anregung = trenne_anregung(m.parameter)
        if not anregung:
            return None
        auftrag = self._auftrag
        assert auftrag is not None
        nachweis = auftrag.skript_freigabe
        konfig_max = self._konf.generator_amplitude_max_v
        if auftrag.trockenlauf:
            return pruefe_messanregung(
                m.parameter, freigabe=None, konfig_max_v=konfig_max, freigabe_pruefen=False
            )
        if nachweis is None:
            return (
                FehlerArt.VORPRUEFUNG,
                "Anregung (generator.*) ist nur im Messweg des Skripts mit Freigabe "
                "(anregung_erlaubt=True) möglich",
            )
        problem = pruefe_messanregung(
            m.parameter, freigabe=nachweis.freigabe, konfig_max_v=konfig_max
        )
        if problem is not None:
            return problem
        grenze = anregung_grenze_v(nachweis.freigabe, konfig_max)
        if grenze is None:  # durch pruefe_messanregung ausgeschlossen; fail-closed
            return (FehlerArt.VERWEIGERT, "Keine Anregungsgrenze bestimmbar: Scan verweigert")
        aktiv.anregung_grenze_v = grenze
        einschwing = anregung.get("generator.einschwingzeit_s")
        signalform = anregung.get("generator.signalform")
        aktiv.anregung = AnregungsAuftrag(
            amplitude_v=float(cast(float, anregung["generator.amplitude_v"])),
            offset_v=float(cast(float, anregung["generator.offset_v"])),
            signalform=cast("str | None", signalform),
            einschwingzeit_s=None if einschwing is None else float(cast(float, einschwing)),
        )
        return None

    def _bereite_messanregung(self, aktiv: _Aktiv) -> tuple[FehlerArt, str] | None:
        """Öffnet das Fenster, schreibt die Anregung und liest sie vor ``ScanEx`` frisch zurück.

        Das Fenster bleibt bei jedem Ausgang offen (auch bei Fehlern); den Nachlauf macht
        :meth:`_beende_messanregung` auf jedem Austrittspfad der Messung. ``GeneratorsOn = True``
        und ``Start(Continuous)`` ruft der Messweg nie auf: ``ScanEx`` startet den aktiven
        Generator.

        Returns
        -------
        tuple or None
            ``(Fehlerart, Text)`` bei Ablehnung oder Abweichung; ``None``: bereit für den Scan.
        """
        anregung = aktiv.anregung
        grenze = aktiv.anregung_grenze_v
        if anregung is None or grenze is None:  # fail-closed
            return (FehlerArt.VERWEIGERT, "Anregung nicht geprüft: Scan verweigert")
        ma = self._oeffne_messanregung(aktiv, grenze)
        if ma is None:
            return (FehlerArt.VERWEIGERT, TEXT_KEINE_ANREGUNGSSCHNITTSTELLE)
        self._merke_anregung_soll(aktiv, anregung)
        return self._lese_vorlauf(aktiv, lambda: ma.bereite_vor(anregung))

    def _uebernimm_set_anregung(
        self, aktiv: _Aktiv, generator: GeneratorStand
    ) -> tuple[FehlerArt, str] | None:
        """Oberfläche: prüft den in der ``.set`` aktiven Generator gegen die eingegebene Grenze.

        Geschrieben wird nichts; Prüfregeln, Fenster und Nachlauf sind die des Skriptwegs. Ohne
        Grenze (oder bei unlesbarem Zustand) wird verweigert.

        Returns
        -------
        tuple or None
            ``(Fehlerart, Text)`` bei Ablehnung; ``None``: bereit für den Scan.
        """
        assert self._auftrag is not None
        if generator.aktiv is not True:
            return (FehlerArt.VERWEIGERT, self._stand_verweigert(generator))
        grenze = anregung_grenze_v(
            self._auftrag.oberflaechen_freigabe, self._konf.generator_amplitude_max_v
        )
        if grenze is None:
            self._protokolliere_rohwerte(
                "Aktiver Generator ohne Amplitudengrenze", dataclasses.asdict(generator)
            )
            v = generator.amplitude_v
            amplitude = "nicht lesbar" if v is None else spannung_text(v)
            return (
                FehlerArt.VERWEIGERT,
                f"Generator aktiv (Amplitude {amplitude}), keine Amplitudengrenze: "
                "Scan verweigert. Mit Grenze neu starten oder Generator in .set abschalten",
            )
        ma = self._oeffne_messanregung(aktiv, grenze)
        if ma is None:
            return (FehlerArt.VERWEIGERT, TEXT_KEINE_ANREGUNGSSCHNITTSTELLE)
        assert aktiv.messanregung is not None
        aktiv.messanregung["werte_aus"] = "set"

        def lesen() -> MessanregungsVorlauf:
            anregung = ma.uebernimm()
            aktiv.anregung = anregung
            self._merke_anregung_soll(aktiv, anregung)
            return ma.pruefe_vor_scan(anregung)

        return self._lese_vorlauf(aktiv, lesen)

    def _oeffne_messanregung(self, aktiv: _Aktiv, grenze: float) -> Messanregung | None:
        """Legt die Anregung der Messung an (ab jetzt läuft jeder Austritt durch den Nachlauf).

        ``None``: Das Gerät hat keine Anregungsschnittstelle.
        """
        geraet = self.geraet
        if not isinstance(geraet, Anregungssteuerung):
            return None
        ma = Messanregung(
            geraet,
            uhr=self._uhr,
            grenze_v=grenze,
            aufruf=self._aufruf,
            stop_frist_s=self._konf.stop_frist_s,
            poll_s=self._konf.poll_s,
        )
        self._messanregung = (
            ma  # vor dem ersten Geräteaufruf: jeder Austritt läuft durch den Nachlauf
        )
        self._setze_unbestaetigt()
        aktiv.messanregung = {
            "erklaert": True,
            "grenze_v": grenze,
            "obergrenze_v": AMPLITUDE_OBERGRENZE_V,
            "soll": None,
            "hinweise": list(HINWEISE),
            "vorlauf": None,
            "nachlauf": None,
        }
        return ma

    @staticmethod
    def _merke_anregung_soll(aktiv: _Aktiv, anregung: AnregungsAuftrag) -> None:
        assert aktiv.messanregung is not None
        aktiv.messanregung["soll"] = {
            "amplitude_v": anregung.amplitude_v,
            "offset_v": anregung.offset_v,
            "signalform": anregung.signalform,
            "einschwingzeit_s": anregung.einschwingzeit_s,
            "aktiv": True,
        }

    def _pruefe_generator_vor_scan(self, aktiv: _Aktiv) -> tuple[FehlerArt, str] | None:
        """Letzte Prüfung vor ``ScanEx``: Generator aus bzw. Anregung genau wie im Auftrag."""
        anregung, ma = aktiv.anregung, self._messanregung
        if anregung is None:
            grund = self._generator_verbietet_scan()
            return None if grund is None else (FehlerArt.VERWEIGERT, grund)
        if ma is None:  # fail-closed
            return (FehlerArt.VERWEIGERT, "Anregung nicht vorbereitet: Scan verweigert")
        return self._lese_vorlauf(aktiv, lambda: ma.pruefe_vor_scan(anregung))

    def _lese_vorlauf(
        self, aktiv: _Aktiv, lesen: Callable[[], MessanregungsVorlauf]
    ) -> tuple[FehlerArt, str] | None:
        """Führt ``lesen`` aus und übernimmt das Rücklesen; ``(Fehlerart, Text)`` bei Ablehnung."""
        try:
            vorlauf = lesen()
        except ZeitlimitFehler:
            raise
        except (AnregungGesperrt, AnregungsFehler) as fehler:
            text = f"{fehler.text}: {self._generator_hinweis()}"
            ma = self._messanregung
            if ma is not None and ma.letzte_lesung is not None:
                self._protokolliere_rohwerte(text, dataclasses.asdict(ma.letzte_lesung))
            gesperrt = isinstance(fehler, AnregungGesperrt)
            return (FehlerArt.VERWEIGERT if gesperrt else FehlerArt.ABWEICHUNG, text)
        except AbweichungFehler as fehler:
            return (FehlerArt.ABWEICHUNG, fehler.text)
        except GeraetNichtBereitFehler as fehler:
            return (FehlerArt.GERAET_NICHT_BEREIT, fehler.text)
        except VerweigertFehler as fehler:
            return (FehlerArt.VERWEIGERT, fehler.text)
        except GeraeteFehler as fehler:
            return (FehlerArt.GERAET, fehler.text)
        if aktiv.messanregung is not None:
            aktiv.messanregung["vorlauf"] = vorlauf.als_dict()
        # Der Stand zur Messung enthält jetzt die geschriebene Anregung (Active, Amplitude).
        aktiv.einstellungen_ist = einstellungsstand_zu_dict(vorlauf.einstellungsstand)
        self._merke_einstellungsstand(aktiv, vorlauf.einstellungsstand)
        return None

    def _beende_messanregung(self, aktiv: _Aktiv | None) -> str | None:
        """Nachlauf der Anregung auf jedem Austrittspfad (ADR-051); wirft nur Unterbrechungen.

        ``Stop`` an einen noch laufenden Scan, ``GeneratorsOn`` als aus lesen (sonst abschalten und
        zurücklesen), Gerät als gestoppt bestätigen, Fenster schließen. Ohne offene Anregung ohne
        Wirkung (idempotent). Ist der Generator nicht als aus bestätigt, oder ist das Gerät
        verloren oder hängt, wird die Alarmmeldung (R-025) ausgelöst.

        Returns
        -------
        str or None
            Text, wenn der Generator **nicht** als aus bestätigt ist oder das Gerät im Nachlauf
            das Zeitlimit überschritt (der Aufrufer meldet ``GERAET_UNKLAR``); sonst ``None``.

        Raises
        ------
        BaseException
            Eine im Nachlauf aufgetretene Unterbrechung (``KeyboardInterrupt``), nachdem das
            Protokollfeld und der Alarm gesetzt sind.
        """
        ma = self._messanregung
        if ma is None:
            return None
        self._messanregung = None  # vorher: der Nachlauf läuft genau einmal
        self._nachlauf_unterbrochen, self._nachlauf_offen = False, None
        unterbrechung: BaseException | None = None
        ergebnis_dict: dict[str, object]
        offen: str | None
        if self._geraet is None or self._geraet_verloren or self._aufruf_haengt:
            offen = (
                "Anregung nicht beendet: Gerät verloren oder hängt, der Generator gibt "
                "möglicherweise noch aus, PSV am Gerät prüfen"
            )
            ergebnis_dict = {"ok": False, "uebersprungen": True, "fehler": [offen]}
        else:
            try:
                ergebnis = ma.beende(aktiv.anlauf if aktiv is not None else None)
            except BaseException as exc:  # beende() wirft nie; Absicherung gegen Unterbrechung
                unterbrechung = exc
                offen = (
                    f"Anregung beenden unterbrochen ({type(exc).__name__}): der Generator gibt "
                    "möglicherweise noch aus, PSV am Gerät prüfen"
                )
                ergebnis_dict = {"ok": False, "fehler": [offen]}
            else:
                unterbrechung = ergebnis.unterbrechung
                ergebnis_dict = ergebnis.als_dict()
                offen = None
                if ergebnis.ok or ergebnis.generator_aus_gelesen:
                    self._generator_unbestaetigt = False
                if ergebnis.zeitlimit is not None:
                    self._markiere_verloren(haengt=True)  # Gerät antwortet nicht mehr
                    if ergebnis.ok:  # auch dann kein weiterer Scan am verlorenen Gerät
                        offen = (
                            "Zeitlimit im Nachlauf der Anregung, Gerät verloren; der Generator "
                            "wurde zuletzt als aus gelesen, PSV am Gerät prüfen "
                            f"({ergebnis.zeitlimit.text})"
                        )
                if ergebnis.anlauf_offen:
                    # Der Scan (und mit ihm der Generator) könnte noch anlaufen
                    self._generator_unbestaetigt = True
                    offen = (
                        "Scanstart ungeklärt: Der Generator kann noch anlaufen, PSV am Gerät "
                        f"prüfen ({ergebnis.text})"
                    )
                elif not ergebnis.ok:
                    offen = (
                        "Generator nicht als aus bestätigt: das Gerät gibt möglicherweise noch "
                        f"aus, PSV am Gerät prüfen ({ergebnis.text})"
                    )
        if aktiv is not None and aktiv.messanregung is not None:
            aktiv.messanregung["nachlauf"] = ergebnis_dict
        if offen is not None:
            self._melde("messanregung_alarm", f"Messanregung: {offen}")
        if unterbrechung is not None:
            self._nachlauf_unterbrochen = True  # vor dem Weiterreichen: _unterbrechung_nachlauf
            self._nachlauf_offen = offen
            raise unterbrechung
        return offen

    def _loesche_nachlauf_kennung(self) -> None:
        """Die Kennung „Unterbrechung im Nachlauf“ gilt nur für die unmittelbar weitergereichte.

        Wo die Unterbrechung geschluckt wird (interner Fehler, Notstopp, Gerätewechsel) oder ein
        neuer Durchgang beginnt, wird sie gelöscht, damit sie nie für eine spätere Messung gilt.
        """
        self._nachlauf_unterbrochen, self._nachlauf_offen = False, None

    def _messanregung_notstopp(self) -> None:
        """Beim Ende des Geräte-Threads: eine offene Anregung beenden (best effort, nie werfen)."""
        try:
            self._beende_messanregung(self._aktiv)
        except BaseException:  # Beenden darf nicht scheitern; der Alarm meldet es schon
            self._loesche_nachlauf_kennung()
            return

    def _messanregung_vor_geraetewechsel(self) -> None:
        """Vor Trennen und Gerätetausch: eine (entgegen der Regel) offene Anregung beenden."""
        self._loesche_nachlauf_kennung()  # eine Kennung aus früherer Arbeit gilt nicht für das Neue
        try:
            offen = self._beende_messanregung(self._aktiv)
        except BaseException:  # der Alarm steht schon; Trennen darf nicht scheitern
            self._loesche_nachlauf_kennung()
            return
        if offen is not None:
            self._melde("fehler", f"Anregung vor dem Trennen nicht bestätigt aus: {offen}")

    def _unterbrechung_nachlauf(self) -> None:
        """``KeyboardInterrupt`` u. ä. in der Steuerung: Anregung beenden, Messung als Abbruch.

        Läuft nie mit Ausnahme; der Aufrufer reicht die Unterbrechung danach weiter. Die laufende
        Messung wird als abgebrochen markiert (der Scan ist gestoppt), damit ein späteres
        Weiterarbeiten sie nicht als gelungen wertet.
        """
        unterbrochen, offen = self._nachlauf_unterbrochen, self._nachlauf_offen
        self._nachlauf_unterbrochen, self._nachlauf_offen = False, None
        if self._messanregung is None and not unterbrochen:
            return
        aktiv = self._aktiv
        ursache = self._merke_ursache_vor_unterbrechung(aktiv)
        try:
            neu = self._beende_messanregung(aktiv)  # ohne offenes Fenster ohne Wirkung
            offen = offen or neu
        except BaseException:  # zweite Unterbrechung im Nachlauf
            if (
                self._nachlauf_unterbrochen
            ):  # beende() hat zu Ende abgeschaltet: Stand aus dem Block
                offen = self._nachlauf_offen
            else:  # unbekannter Abbruch: fail-closed
                offen = "Anregung beenden unterbrochen: Generator nicht als aus bestätigt"
            self._nachlauf_unterbrochen, self._nachlauf_offen = False, None
        if offen is not None:
            # Generator nicht als aus bestätigt: GERAET_UNKLAR wie im Thread-Betrieb (ADR-051).
            with contextlib.suppress(Exception):  # best effort; Unterbrechung wird weitergereicht
                self._geraet_unklar(aktiv, f"Unterbrechung (Strg+C): {offen}{ursache}")
            return
        if aktiv is None:
            return
        try:
            aktiv.phase = "stop"
            aktiv.stop_grund = "abbruch"
            aktiv.stop_gesendet = True
            aktiv.t_stop_s = self._uhr.monotonic()
            if self._zustand in (DurchgangZustand.LAEUFT, DurchgangZustand.PAUSE_ANGEFORDERT):
                self._wechsle(DurchgangZustand.ABBRUCH_LAEUFT)
        except Exception:  # best effort; die Unterbrechung selbst wird weitergereicht
            return

    def _merke_ursache_vor_unterbrechung(self, aktiv: _Aktiv | None) -> str:
        """Hält den Fehler fest, dessen Abschluss die Unterbrechung getroffen hat (wirft nie).

        Ohne das stünde im Protokoll nur die Unterbrechung. Liefert den Zusatz für den Fehlertext.
        """
        if aktiv is None:
            return ""
        ursache = aktiv.ursache or (aktiv.fehler[:2] if aktiv.fehler is not None else None)
        if ursache is None:
            return ""
        aktiv.ursache_vor_unterbrechung = ursache
        zusatz = f"Fehler vor der Unterbrechung: {ursache[1]}"
        with contextlib.suppress(Exception):  # best effort; Unterbrechung wird weitergereicht
            self._melde("fehler", zusatz, art_fehler=ursache[0].value)
        return f"; {zusatz}"

    def _vorpruefung(self, aktiv: _Aktiv) -> str | None:
        """M1 ohne Gerätewirkung; Text des ersten Problems oder ``None``."""
        m = aktiv.messung
        if m.einstellungsdatei is not None:  # ohne .set (R-091): nichts zu prüfen, Hash bleibt None
            einstellung = Path(m.einstellungsdatei)
            if einstellung.suffix.lower() != ".set":
                return f"Einstellungsdatei hat nicht die Endung .set: {einstellung}"
            if not einstellung.is_file():
                return f"Einstellungsdatei fehlt: {einstellung}"
            try:
                st = einstellung.stat()
                aktiv.einstellungsdatei_sha256 = sha256_datei(einstellung)
            except OSError as fehler:
                return f"Einstellungsdatei nicht lesbar: {fehler}"
            aktiv.einstellungsdatei_kennung = DateiKennung(
                sha256=aktiv.einstellungsdatei_sha256,
                groesse_b=st.st_size,
                mtime_ns=st.st_mtime_ns,
            )
        if aktiv.zielpfad.exists() or aktiv.protokollpfad.exists():
            return f"Zieldatei existiert bereits (nie überschreiben): {aktiv.zielpfad}"
        try:
            pruefe_messparameter(m.parameter)
        except ValueError as fehler:
            return str(fehler)
        return None

    def _vergleiche(
        self,
        aktiv: _Aktiv,
        soll: Mapping[str, ParameterWert],
        ist: Mapping[str, ParameterWert],
    ) -> str | None:
        """M5: Soll/Ist je Parameter; füllt ``geaenderte_parameter``; Text der Abweichungen."""
        probleme: list[str] = []
        for schluessel, soll_wert in soll.items():
            spec = KATALOG.spec(schluessel)
            ist_wert = ist.get(schluessel)
            aktiv.geaenderte.append(
                {
                    "schluessel": schluessel,
                    "einheit": spec.einheit,
                    "soll": soll_wert,
                    "ist": ist_wert,
                }
            )
            if ist_wert is None or not spec.stimmt_ueberein(soll_wert, ist_wert):
                probleme.append(f"{schluessel}: Soll {soll_wert!r}, Ist {ist_wert!r}")
        if probleme:
            return "Abweichung beim Zurücklesen: " + "; ".join(probleme)
        return None

    @staticmethod
    def _pruefe_frequenzbereich(
        aktiv: _Aktiv, soll: Mapping[str, ParameterWert], stand: EinstellungsStand
    ) -> str | None:
        """Rückprobe von Von/Bis nach dem Setzen der Bandbreite (Nutzerentscheidung 2026-11-23).

        Läuft nur, wenn ``fft.bandbreite_hz`` zur Messung gehört. Erwartet Von = 0 und
        Bis = Soll-Bandbreite (voller Bereich); verglichen wird wie beim Zurücklesen der
        Parameter mit ``REL_TOL_ZURUECKLESEN`` (abs 0). Nicht lesbare Werte (``None``) gelten
        als Abweichung. Füllt ``geaenderte_parameter`` mit den Schlüsseln
        ``fft.start_frequenz_hz`` und ``fft.end_frequenz_hz``.
        """
        bandbreite = soll.get("fft.bandbreite_hz")
        if bandbreite is None:
            return None
        bw_soll = float(bandbreite)
        fft = stand.gruppen.get("fft", {})
        probleme: list[str] = []
        for schluessel, feld, soll_hz in (
            ("fft.start_frequenz_hz", "start_frequenz_hz", 0.0),
            ("fft.end_frequenz_hz", "end_frequenz_hz", bw_soll),
        ):
            ist = fft.get(feld)
            aktiv.geaenderte.append(
                {"schluessel": schluessel, "einheit": "Hz", "soll": soll_hz, "ist": ist}
            )
            ok = (
                isinstance(ist, int | float)
                and not isinstance(ist, bool)
                and math.isclose(soll_hz, float(ist), rel_tol=REL_TOL_ZURUECKLESEN, abs_tol=0.0)
            )
            if not ok:
                probleme.append(f"{schluessel}: Soll {soll_hz!r}, Ist {ist!r}")
        if probleme:
            return "Abweichung beim Frequenzbereich (Von/Bis): " + "; ".join(probleme)
        return None

    def _pruefe_scan(self, aktiv: _Aktiv) -> None:
        jetzt_s = self._uhr.monotonic()
        if aktiv.anlauf is not None:
            aktiv.anlauf.pruefe_datei()
        if aktiv.phase == "stop":
            try:
                zustand = self._aufruf("zustand", self.geraet.zustand)
            except ZeitlimitFehler as fehler:
                self._haenger(aktiv, fehler)
                return
            except GeraeteFehler:
                zustand = None
            anlauf = aktiv.anlauf
            if anlauf is not None and anlauf.offen:
                if anlauf.beobachte(zustand):
                    # Der Stop kam vor dem Anlaufen: Der Scan läuft jetzt erst, erneut stoppen
                    self._melde("scan_anlauf", "Scan läuft nach dem Stop erst an: Stop erneut")
                    self._sende_stop(aktiv, aktiv.stop_grund or "fehler")
                    return
                try:
                    self._schliesse_ruhigen_anlauf(anlauf)
                except ZeitlimitFehler as fehler:
                    self._haenger(aktiv, fehler)
                    return
                except GeraeteFehler:
                    anlauf.schliesse(beendet=False)
                if anlauf.abgelaufen:
                    ursache = ""
                    if aktiv.fehler is not None and aktiv.stop_grund != "anlauf":
                        ursache = f"{aktiv.fehler[1]}; "
                    stop = "gesendet" if aktiv.stop_gesendet else "nicht gesendet"
                    self._geraet_unklar(aktiv, f"{ursache}{anlauf.text}; Stop {stop}")
                    return
                if anlauf.offen and zustand is GeraeteZustand.GESTOPPT:
                    return  # noch kein Scanende: bis zur Anlauffrist weiter beobachten
            if zustand is GeraeteZustand.GESTOPPT:
                self._nach_stop(aktiv)
            elif aktiv.t_stop_s is not None and jetzt_s - aktiv.t_stop_s > self._konf.stop_frist_s:
                if aktiv.stop_gesendet:
                    text = (
                        f"Stop greift nicht innerhalb von {sekunden_text(self._konf.stop_frist_s)}"
                    )
                else:
                    gelesen = "nicht lesbar" if zustand is None else f"„{zustand.value}“"
                    text = (
                        f"Gerät nach {sekunden_text(self._konf.stop_frist_s)} nicht gestoppt "
                        f"(Zustand {gelesen}); Stop wurde nicht gesendet "
                        "(kein eigener Scan zu sehen)"
                    )
                self._geraet_unklar(aktiv, text)
            return
        try:
            zustand = self._aufruf("zustand", self.geraet.zustand)
            for meldung in self._aufruf("hole_meldungen", self.geraet.hole_meldungen):
                aktiv.meldungen.append(
                    {"stil": meldung.stil, "text": meldung.text, "antwort": meldung.antwort}
                )
            fortschritt = self._aufruf("fortschritt", self.geraet.fortschritt)
            ende = self._scan_ende_nachgewiesen(aktiv, zustand)
        except ZeitlimitFehler as fehler:
            self._haenger(aktiv, fehler)
            return
        except GeraeteFehler as fehler:
            aktiv.fehler = (FehlerArt.GERAET, fehler.text, fehler)
            self._melde("fehler", f"Gerätefehler im Scan: {fehler.text}")
            self._sende_stop(aktiv, "fehler")
            return
        if ende:
            self._scan_ende(aktiv)
            return
        if aktiv.anlauf is not None and aktiv.anlauf.abgelaufen:
            aktiv.fehler = (FehlerArt.GERAET, aktiv.anlauf.text, None)
            self._melde("fehler", aktiv.anlauf.text)
            self._sende_stop(aktiv, "anlauf")
            return
        vergangen = jetzt_s - (aktiv.t_scan_s if aktiv.t_scan_s is not None else jetzt_s)
        if vergangen > aktiv.zeitlimit_s and not self._ruhe_ueber_limit(aktiv, vergangen):
            aktiv.fehler = (
                FehlerArt.ZEITLIMIT,
                f"Zeitlimit {sekunden_text(aktiv.zeitlimit_s)} überschritten",
                None,
            )
            self._sende_stop(aktiv, "zeitlimit")
            return
        self._aktualisiere_fortschritt(aktiv, vergangen, fortschritt)

    def _ruhe_ueber_limit(self, aktiv: _Aktiv, vergangen_s: float) -> bool:
        """Schiebt das Zeitlimit auf, solange nur noch die Beruhigungszeit der Messdatei läuft.

        Blockiert ``ScanEx`` bis knapp vor das Limit, ist die Messung fertig, aber erst nach
        ``scan_ruhe_s`` bestätigt. Aufschub gibt es nur, wenn die Ruhe („gestoppt“, Datei mit
        gleicher Größe) vor dem Limit begann; ist die Datei seit der Rückkehr von ``ScanEx``
        unverändert, zählt diese. Der Aufschub dauert höchstens ``scan_ruhe_s`` plus zwei
        Abfragetakte (bis zur ersten Prüfung und bis zur letzten).
        """
        ruhe_seit_s = aktiv.anlauf.ruhe_seit_s if aktiv.anlauf is not None else None
        if ruhe_seit_s is None or aktiv.t_scan_s is None:
            return False
        return (
            ruhe_seit_s - aktiv.t_scan_s <= aktiv.zeitlimit_s
            and vergangen_s <= aktiv.zeitlimit_s + self._konf.scan_ruhe_s + 2.0 * self._konf.poll_s
        )

    def _schliesse_ruhigen_anlauf(self, anlauf: ScanAnlauf) -> None:
        """Beendet den Anlauf, wenn die Messdatei bei „gestoppt“ zur Ruhe gekommen ist."""
        if anlauf.beruhigt:
            g = self.geraet
            anlauf.schliesse(
                beendet=self._aufruf("bestaetige_scanende", lambda: bestaetige_scanende(g))
            )

    def _scan_ende_nachgewiesen(self, aktiv: _Aktiv, zustand: GeraeteZustand) -> bool:
        """Liefert ``True``, wenn das Gerät gestoppt und der Scan nachweislich gelaufen ist (M5)."""
        anlauf = aktiv.anlauf
        if anlauf is not None and anlauf.offen:
            if anlauf.beobachte(zustand) and anlauf.gemeldet:
                self._melde("scan_anlauf", "Scan läuft")
            self._schliesse_ruhigen_anlauf(anlauf)
            if anlauf.offen and not anlauf.gemeldet:
                anlauf.gemeldet = True
                self._melde(
                    "scan_anlauf",
                    f"Scan noch nicht nachgewiesen (Gerät meldet {zustand.value}), warte bis zu "
                    f"{sekunden_text(anlauf.fenster_s)} bei „gestoppt“",
                )
        gelaufen = anlauf is None or not anlauf.offen
        return gelaufen and zustand is GeraeteZustand.GESTOPPT

    def _aktualisiere_fortschritt(
        self, aktiv: _Aktiv, vergangen_s: float, fortschritt: Fortschritt | None
    ) -> None:
        punktdauer = self._punktdauer_s or self._konf.punktdauer_schaetzung_s
        rest_limit = max(aktiv.zeitlimit_s - vergangen_s, 0.0)
        if isinstance(fortschritt, Fortschritt) and fortschritt.punkte_gesamt > 0:
            aktiv.fortschritt_quelle = fortschritt.quelle
            offen = max(fortschritt.punkte_gesamt - fortschritt.punkte_erledigt, 0)
            stand = FortschrittStand(
                messung_id=aktiv.messung.id,
                anteil=min(max(fortschritt.punkte_erledigt / fortschritt.punkte_gesamt, 0.0), 1.0),
                geschaetzt=False,
                quelle=fortschritt.quelle,
                restzeit_s=offen * punktdauer,
                zeitlimit_rest_s=rest_limit,
            )
        elif aktiv.messpunkte:
            dauer = aktiv.messpunkte * punktdauer
            stand = FortschrittStand(
                messung_id=aktiv.messung.id,
                anteil=min(vergangen_s / dauer, 1.0),
                geschaetzt=True,
                quelle="zeitschaetzung",
                restzeit_s=max(dauer - vergangen_s, 0.0),
                zeitlimit_rest_s=rest_limit,
            )
        else:
            stand = FortschrittStand(
                messung_id=aktiv.messung.id,
                anteil=None,
                geschaetzt=True,
                quelle="zeitschaetzung",
                restzeit_s=None,
                zeitlimit_rest_s=rest_limit,
            )
        with self._sperre:
            self._fortschritt = stand

    def _sende_stop(self, aktiv: _Aktiv, grund: str) -> None:
        """Sendet ``Stop``; ist der Anlauf noch offen, wird vorher frisch gelesen (M5)."""
        anlauf = aktiv.anlauf
        try:
            if anlauf is not None and anlauf.offen:
                anlauf.pruefe_datei()
                try:
                    anlauf.beobachte(self._aufruf("zustand", self.geraet.zustand))
                except ZeitlimitFehler:
                    raise
                except GeraeteFehler as fehler:  # der Stop wird trotzdem versucht
                    self._melde("fehler", f"Zustand vor dem Stop nicht lesbar: {fehler.text}")
            gesendet = self._aufruf("stoppe", self.geraet.stoppe)
        except ZeitlimitFehler as fehler:
            self._haenger(aktiv, fehler)
            return
        except GeraeteFehler as fehler:
            self._geraet_unklar(aktiv, f"Stop fehlgeschlagen: {fehler.text}")
            return
        aktiv.phase = "stop"
        aktiv.stop_grund = grund
        aktiv.stop_gesendet = gesendet
        aktiv.t_stop_s = self._uhr.monotonic()
        if gesendet:
            text = "Stop gesendet"
        elif anlauf is not None and anlauf.offen:
            text = f"Stop nicht gesendet (Gerät meldet {anlauf.zustand_text})"
        else:
            text = "Stop nicht nötig (kein eigener Scan aktiv)"
        self._melde(
            "stop",
            text,
            grund=grund,
            gesendet=gesendet,
        )

    def _nach_stop(self, aktiv: _Aktiv) -> None:
        if aktiv.stop_grund in ("fehler", "anlauf") or (
            aktiv.stop_grund == "zeitlimit" and aktiv.stop_gesendet
        ):
            assert aktiv.fehler is not None
            art, text, fehler = aktiv.fehler
            self._messung_fehler(aktiv, art, text, fehler)
            return
        if aktiv.stop_grund == "abbruch" and aktiv.stop_gesendet:
            self._schliesse_messung(aktiv, MessungZustand.ABGEBROCHEN)
            return
        # Scan endete von selbst, bevor Stop wirken musste.
        aktiv.fehler = None
        self._scan_ende(aktiv)

    def _scan_ende(self, aktiv: _Aktiv) -> None:
        if not aktiv.zielpfad.is_file():
            self._messung_fehler(
                aktiv,
                FehlerArt.KEINE_DATEI,
                f"Messdatei fehlt nach dem Scan: {aktiv.zielpfad}",
                None,
            )
            return
        if aktiv.t_scan_s is not None and aktiv.messpunkte:
            dauer = self._uhr.monotonic() - aktiv.t_scan_s
            if dauer > 0:
                self._punktdauer_s = dauer / aktiv.messpunkte
        self._pruefe_achse(aktiv)
        self._schliesse_messung(aktiv, MessungZustand.FERTIG)

    def _pruefe_achse(self, aktiv: _Aktiv) -> None:
        """R-024: Frequenzachse der fertigen Messdatei mit der Einstellung abgleichen.

        Rein informativ und fail-soft: jede Ausnahme wird zu „nicht prüfbar“ mit Grund, der
        Ablauf und der Messungsstatus bleiben unberührt. Ohne injizierten Leser geschieht nichts
        (Feld fehlt). Aufgerufen wird nur aus :meth:`_scan_ende`: Der Trockenlauf startet keinen
        Scan und erreicht sie nie, Fehler und Abbruch laufen über andere Pfade.
        """
        if self._achsenleser is None:
            return
        rtol = self._konf.achse_rtol
        try:
            soll = frequenzachse_zu_dict(aktiv.einstellungen_ist)
            try:
                ist = self._achsenleser(aktiv.zielpfad)
                ergebnis = vergleiche_achse(soll, ist, rtol)
            except Exception as fehler:  # fail-soft: der Abgleich darf nie den Ablauf stören
                ergebnis = nicht_pruefbar(
                    f"Messdatei nicht lesbar ({type(fehler).__name__}: {fehler})", rtol, soll
                )
        except Exception as fehler:  # auch ein Fehler beim Aufbau des Soll bleibt ein Vermerk
            ergebnis = nicht_pruefbar(f"{type(fehler).__name__}: {fehler}", rtol)
        aktiv.achsenabgleich = ergebnis.als_dict()
        m = aktiv.messung
        if ergebnis.status == STATUS_GEPRUEFT:
            art = "achse_geprueft"
        elif ergebnis.status == STATUS_ABWEICHUNG:
            art = "achse_warnung"
        else:
            art = "achse_hinweis"
        self._melde(
            art,
            f"Messung '{m.name}'{_wdh(m.versuch)}: {ergebnis.vermerk}",
            eintrag_id=str(m.id),
            status=ergebnis.status,
            abweichung_rel=ergebnis.abweichung_rel,
        )

    def _haenger(
        self, aktiv: _Aktiv, fehler: ZeitlimitFehler, *, ursprung: GeraeteFehler | None = None
    ) -> None:
        """Ein Geräteaufruf hing (Plan 2.3): ``GERAET_UNKLAR`` ohne Strategie.

        Kehrte der Aufruf nicht zurück: kein vorsorgliches ``stoppe()``, kein Wiederholen, denn
        jeder weitere Aufruf könnte erneut hängen. Kehrte er zurück und war nur zu langsam, wird
        **einmal** Stop und Abschalten versucht (Nutzerentscheid 2026-12-24,
        :meth:`_abschaltversuch`); danach gilt das Gerät auch dann als verloren. ``ursprung`` ist
        ein Gerätefehler, der dem Hänger voranging (Nachlesen im Fehlerpfad); sein Text bleibt im
        Text des Hängers erhalten.
        """
        methode = fehler.methode or "unbekannt"
        versuch = None
        if fehler.zurueckgekehrt:
            versuch = self._abschaltversuch(aktiv, methode)
        self._markiere_verloren(haengt=True)
        text = f"Geräteaufruf '{methode}' hängt: {fehler.text}"
        if versuch is not None:
            text += f"; {versuch}"
        if ursprung is not None:
            text += f" (vorheriger Fehler: {ursprung.text})"
        self._geraet_unklar(aktiv, text, fehler)

    def _abschaltversuch(self, aktiv: _Aktiv, methode: str) -> str | None:
        """Einmal Stop und Generator aus, nach einem zu langsamen, zurückgekehrten Aufruf.

        Mit offener Anregung läuft der Nachlauf (Stop, ``GeneratorsOn`` als aus bestätigen). Ohne
        Anregung wird nur an einen begonnenen Scan ein ``Stop`` gesendet, und nur, wenn noch
        keiner gesendet wurde. In der Vorbereitung ist nichts zu stoppen.

        Returns
        -------
        str or None
            Ergebnis für den Fehlertext; ``None``: nichts versucht.
        """
        if self._messanregung is not None:
            try:
                offen = self._beende_messanregung(aktiv)
            except BaseException:  # Unterbrechung: das Gerät bleibt trotzdem verloren
                self._markiere_verloren(haengt=True)
                self._nachlauf_offen = self._nachlauf_offen or (
                    f"Geräteaufruf '{methode}' war zu langsam, PSV am Gerät prüfen"
                )
                raise
            if offen is not None:
                return offen
            text = "Stop und Abschalten einmal versucht: Generator als aus gelesen"
            self._melde(
                "messanregung_alarm",
                f"Messanregung: Geräteaufruf '{methode}' war zu langsam; {text}, "
                "PSV am Gerät prüfen",
            )
            return text
        if aktiv.t_scan_s is None or aktiv.phase == "stop" or methode == "stoppe":
            return None
        try:
            gesendet = self._aufruf("stoppe", self.geraet.stoppe)
        except GeraeteFehler as fehler:
            return f"Stop einmal versucht, fehlgeschlagen: {fehler.text}"
        return f"Stop einmal versucht ({'gesendet' if gesendet else 'kein eigener Scan aktiv'})"

    def _geraet_unklar(
        self, aktiv: _Aktiv | None, text: str, fehler: BaseException | None = None
    ) -> None:
        """Gerät verloren: danach keine Geräteaufrufe mehr.

        Lief eine Messung, wird ihr Protokoll geschrieben und sie wird ``FEHLER``. Der
        Durchgang wartet in ``GERAET_UNKLAR`` auf Trennen oder Gerätetausch.

        Ein offenes Anregungsfenster der Messung wird vorher beendet, soweit das Gerät noch
        ansprechbar ist (Stop greift nicht); sonst steht der Alarm im Text (ADR-051).
        """
        if aktiv is not None and aktiv.ursache is None:
            aktiv.ursache = (FehlerArt.GERAET_UNKLAR, text)
        offen = self._beende_messanregung(aktiv)
        if offen is not None:
            text = f"{text}; {offen}"
        self._melde("fehler", f"Gerät unklar: {text}", art_fehler=FehlerArt.GERAET_UNKLAR.value)
        self._benachrichtige(Anlass.GERAET_UNKLAR, aktiv.messung.name if aktiv else None)
        if aktiv is not None:
            self._protokolliere(
                aktiv, MessungZustand.FEHLER, (FehlerArt.GERAET_UNKLAR, text, fehler), None
            )
            self._setze_info(
                aktiv.messung.id, fehlerart=FehlerArt.GERAET_UNKLAR.value, fehlertext=text
            )
            self._eintrag_zustand(aktiv.messung.id, MessungZustand.FEHLER, von="laeuft")
        with self._sperre:
            self._aktiv = None
            self._fortschritt = None
            self._fehler_offen = text
            self._fehler_eintrag_id = aktiv.messung.id if aktiv is not None else None
        self._freigabe_gesetzt = False  # Gerät verloren; Sitzung baut es neu (Vertrag)
        self._geraet_verloren = True
        self._melde(
            "durchgang_beendet",
            "Gerät unklar: PSV manuell prüfen; nur Trennen möglich",
            ergebnis=DurchgangErgebnis.GERAET_UNKLAR.value,
            eintraege=self._eintraege_zusammenfassung(),
        )
        self._wechsle(DurchgangZustand.GERAET_UNKLAR)

    def _messung_fehler(
        self,
        aktiv: _Aktiv,
        art: FehlerArt,
        text: str,
        fehler: BaseException | None,
    ) -> None:
        m = aktiv.messung
        aktiv.ursache = (art, text)  # vor dem Nachlauf: Strg+C darin darf sie nicht verdecken
        offen = self._beende_messanregung(aktiv)  # jeder Austritt schaltet die Anregung ab
        if offen is not None:
            self._geraet_unklar(aktiv, f"{text}; {offen}", fehler)
            return
        if self._zustand is DurchgangZustand.ABBRUCH_LAEUFT:
            # Abbruch läuft bereits: keine Strategie, keine Entscheidung nötig.
            reaktion = FehlerReaktion.ABBRECHEN
            entscheidung = "entfaellt_abbruch"
        else:
            ereignis = FehlerEreignis(art=art, text=text, messung=m, gestartet=aktiv.scan_gestartet)
            reaktion = self._strategie.entscheide(ereignis)
            if reaktion is FehlerReaktion.UEBERSPRINGEN and art in IMMER_ANHALTEN:
                reaktion = FehlerReaktion.ANHALTEN_UND_FRAGEN  # Sicherheit: nie weitermessen
            entscheidung = (
                "ausstehend" if reaktion is FehlerReaktion.ANHALTEN_UND_FRAGEN else reaktion.value
            )
        self._melde(
            "fehler",
            f"Messung '{m.name}'{_wdh(m.versuch)}: {text}",
            eintrag_id=str(m.id),
            art_fehler=art.value,
            reaktion=reaktion.value,
        )
        self._benachrichtige(
            {
                FehlerReaktion.ANHALTEN_UND_FRAGEN: Anlass.MESSUNG_FEHLGESCHLAGEN,
                FehlerReaktion.UEBERSPRINGEN: Anlass.MESSUNG_UEBERSPRUNGEN,
                FehlerReaktion.ABBRECHEN: Anlass.MESSUNG_ABGEBROCHEN,
            }[reaktion],
            m.name,
        )
        self._protokolliere(aktiv, MessungZustand.FEHLER, (art, text, fehler), entscheidung)
        self._merke_trockenlauf(m, erfolgreich=False)
        self._setze_info(m.id, fehlerart=art.value, fehlertext=text)
        self._eintrag_zustand(m.id, MessungZustand.FEHLER, von="laeuft")
        with self._sperre:
            self._aktiv = None
            self._fortschritt = None
        if self._zustand is DurchgangZustand.ABBRUCH_LAEUFT:
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
            return
        if self._zustand is DurchgangZustand.PAUSE_ANGEFORDERT:
            self._pause_vorgemerkt = True
        if reaktion is FehlerReaktion.ANHALTEN_UND_FRAGEN:
            with self._sperre:
                self._fehler_offen = text
                self._fehler_eintrag_id = m.id
            self._wechsle(DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG)
        elif reaktion is FehlerReaktion.UEBERSPRINGEN:
            self._setze_info(m.id, uebersprungen=True)
            self._melde(
                "uebersprungen_nach_fehler",
                f"Eintrag {m.id} nach Fehler übersprungen (Strategie)",
                eintrag_id=str(m.id),
            )
            self._weiter_nach_messung()
        else:
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)

    def _merke_trockenlauf(self, messung: Messung, *, erfolgreich: bool) -> None:
        """Ergebnis der ersten Messung eines Trockenlaufs (keine Voraussetzung für MESSEN mehr).

        Gemerkt wird die eingefrorene Definition für das Protokollfeld
        ``trockenlauf_durchgang_id``; die Sitzung bindet den Nachweis daran (erlischt bei
        Änderung des ersten Eintrags oder neuer Warteschlange).
        """
        auftrag = self._auftrag
        if auftrag is None or not auftrag.trockenlauf or not self._erste_trockenmessung:
            return
        self._erste_trockenmessung = False
        with self._sperre:
            self._trockenlauf_messung = messung if erfolgreich else None
            self._trockenlauf_durchgang_id = self._durchgang_id if erfolgreich else None

    def _schliesse_messung(self, aktiv: _Aktiv, status: MessungZustand) -> None:
        m = aktiv.messung
        offen = self._beende_messanregung(aktiv)  # jeder Austritt schaltet die Anregung ab
        if offen is not None:
            self._geraet_unklar(aktiv, f"Messung '{m.name}': {offen}", None)
            return
        auftrag = self._auftrag
        trocken = auftrag is not None and auftrag.trockenlauf
        self._protokolliere(aktiv, status, None, None)
        self._benachrichtige(
            Anlass.MESSUNG_FERTIG
            if status is MessungZustand.FERTIG
            else Anlass.MESSUNG_ABGEBROCHEN,
            m.name,
        )
        self._eintrag_zustand(m.id, status, von="laeuft")
        with self._sperre:
            self._aktiv = None
            self._fortschritt = None
        self._merke_trockenlauf(m, erfolgreich=trocken and status is MessungZustand.FERTIG)
        z = self._zustand
        if z is DurchgangZustand.ABBRUCH_LAEUFT or status is MessungZustand.ABGEBROCHEN:
            self._beende_durchgang(DurchgangErgebnis.ABGEBROCHEN)
        elif z is DurchgangZustand.PAUSE_ANGEFORDERT:
            self._wechsle(DurchgangZustand.PAUSIERT)

    def _protokolliere(
        self,
        aktiv: _Aktiv,
        status: MessungZustand,
        fehler: tuple[FehlerArt, str, BaseException | None] | None,
        entscheidung: str | None,
    ) -> None:
        """M12: Messprotokoll schreiben (immer); Fehler beim Schreiben werden gemeldet."""
        m = aktiv.messung
        auftrag = self._auftrag
        info = self._verbindung
        ende = self._uhr.jetzt()
        trocken = auftrag is not None and auftrag.trockenlauf
        sha: str | None = None
        sha_grund: str | None
        if not aktiv.scan_gestartet:
            sha_grund = "Kein Scan gestartet; Datei stammt nicht aus diesem Messversuch"
        elif not aktiv.zielpfad.is_file():
            sha_grund = "Messdatei nicht vorhanden"
        else:
            try:
                sha = sha256_datei(aktiv.zielpfad)
                sha_grund = None
            except OSError as exc:
                sha_grund = f"Hash nicht verfügbar: {exc}"
        status_text = "trockenlauf" if trocken and status is MessungZustand.FERTIG else status.value
        einschraenkungen = [EINSCHRAENKUNG_VOLLSTAENDIGKEIT]
        if self._build.git_dirty:
            einschraenkungen.append("Softwarestand mit nicht eingecheckten Änderungen (git_dirty)")
        elif self._build.git_dirty is None:
            einschraenkungen.append("Softwarestand unbekannt (git_dirty nicht ermittelt)")
        daten: dict[str, object] = {
            "schema_version": SCHEMA_VERSION,
            "messung_id": str(m.id),
            "name": m.name,
            "versuch": m.versuch,
            "durchgang_id": str(self._durchgang_id),
            "position": aktiv.position,
            "messdatei": str(aktiv.zielpfad),
            "messdatei_sha256": sha,
            "messdatei_sha256_grund": sha_grund,
            "status": status_text,
            "fehler": fehler_zu_dict(fehler[0].value, fehler[1], fehler[2]) if fehler else None,
            "fehlerstrategie": self._strategie.bezeichnung,
            "fehlerentscheidung": entscheidung,
            "zeit_start": zeitstempel(aktiv.zeit_start),
            "zeit_ende": zeitstempel(ende),
            "dauer_s": self._uhr.monotonic() - aktiv.t_start_s,
            "zeitlimit_s": aktiv.zeitlimit_s,
            "paket_version": self._build.paket_version,
            "git_hash": self._build.git_hash,
            "git_hash_grund": self._build.grund,
            "git_dirty": self._build.git_dirty,
            "psv_version": info.psv_version if info else None,
            "betriebsart": auftrag.betriebsart if auftrag else None,
            "quelle": auftrag.quelle if auftrag else None,
            "skript": dict(auftrag.skript) if auftrag and auftrag.skript is not None else None,
            "hardware": dict(info.hardware) if info else None,
            "messpunkte_anzahl": aktiv.messpunkte,
            "einstellungsdatei": {
                "pfad": m.einstellungsdatei,
                "sha256": aktiv.einstellungsdatei_sha256,
                "quelle": (
                    QUELLE_EINSTELLUNGEN_NEU
                    if m.einstellungsdatei is None
                    else QUELLE_EINSTELLUNGEN_SET
                ),
            },
            "lademaske": info.lademaske if info else None,
            "geaenderte_parameter": self._geaenderte_zeilen(aktiv),
            "einstellungen_ist": aktiv.einstellungen_ist,
            "frequenzachse": frequenzachse_zu_dict(aktiv.einstellungen_ist),
            "abgleich": self._abgleichfeld(aktiv),
            "meldungen": list(aktiv.meldungen),
            "meldungen_hinweis": MELDUNGEN_HINWEIS,
            "fortschritt_quelle": aktiv.fortschritt_quelle,
            "einschraenkungen": einschraenkungen,
            "konfiguration": self._konfig_info,
            "anregung": self._probe.protokoll(),
        }
        with self._sperre:
            gesetzt = self._einstellungen_gesetzt
            geladen = self._geladene_set
        if m.einstellungsdatei is None:
            # R-091: Hinweis gilt immer, auch wenn setze_einstellungen nie lief (angewendet None).
            hinweis = EINSTELLUNGEN_HINWEIS_OHNE_SET
            if geladen is not None:  # ADR-036 Nachtrag 2026-12-10: zuletzt per Steuerung geladen
                hinweis += " " + geladen.hinweis()
            daten["einstellungen"] = {"angewendet": gesetzt, "hinweis": hinweis}
        elif gesetzt is not None:  # optionales Feld, Schema bleibt 3 (alte Protokolle ohne es)
            daten["einstellungen"] = {"angewendet": gesetzt, "hinweis": EINSTELLUNGEN_HINWEIS}
        if auftrag is not None and auftrag.psv_prozesse is not None:  # optional, Schema bleibt 4
            daten["psv_prozesse"] = dict(auftrag.psv_prozesse)
        with self._sperre:
            freigabefeld = self._skript_freigabe_feld
        if freigabefeld is not None:  # optional, Schema bleibt 4 (R-081, ADR-042)
            daten["skript_freigabe"] = dict(freigabefeld)
        if aktiv.messanregung is not None:  # optional, Schema bleibt 4 (A5-3, ADR-051)
            daten["messanregung"] = dict(aktiv.messanregung)
        if aktiv.ursache_vor_unterbrechung is not None:  # optional, Schema bleibt 4
            art, text = aktiv.ursache_vor_unterbrechung
            daten["ursache_vor_unterbrechung"] = {"art": art.value, "text": text}
        if aktiv.achsenabgleich is not None:  # optional, Schema bleibt 4 (R-024)
            daten["achsenabgleich"] = dict(aktiv.achsenabgleich)
        try:
            schreibe_messprotokoll(aktiv.protokollpfad, daten)
        except (OSError, ValueError) as exc:
            self._melde("fehler", f"Messprotokoll nicht geschrieben: {exc}", eintrag_id=str(m.id))
        self._setze_info(m.id, zeit_ende=ende)
