"""Sitzungsfassade für die Oberfläche (Plan P2, 1 und 2.5).

Die Sitzung hält Warteschlange, Steuerung, Gerät und Betriebsart. Die Oberfläche spricht
nur mit ihr:

* :meth:`Sitzung.zustandsbild` liefert ein unveränderliches :class:`Zustandsbild`
  (jederzeit aus jedem Thread, blockiert nicht durch Geräteaufrufe);
* :meth:`Sitzung.hole_ereignisse` liefert die Ereignisse seit dem letzten Abholen in
  Reihenfolge; jedes trägt das Zustandsbild unmittelbar nach dem Ereignis;
* Befehlsmethoden prüfen offensichtliche Vorbedingungen sofort (``ValueError`` mit Grund)
  und reichen den Befehl an den Geräte-Thread weiter.

Betriebsarten (Plan P2, 6): Umschalten heißt, das Gerät im Geräte-Thread neu zu erzeugen
(Vertrag in ``geraet/schnittstelle.py``). ``MESSEN`` setzt die Voraussetzungen aus
:meth:`Sitzung.messen_voraussetzungen` voraus, ein Durchgang in ``MESSEN`` zusätzlich die
ausdrückliche Bestätigung (``messen_bestaetigt=True``).

Für den Dialog „Durchgang starten“ (Brief 3.9) liefert das Zustandsbild je wartender
Messung eine :class:`StartVorschau` (Einstellungsdatei, voraussichtlicher Zielpfad,
Messpunkte und Generatorzustand, soweit nach dem Laden der ``.set`` in dieser Sitzung
gelesen). Unbekanntes bleibt ``None``; es wird nichts geraten.
"""

from __future__ import annotations

import concurrent.futures
import contextlib
import hashlib
import math
import os
import queue
import threading
import time
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from pathlib import Path
from typing import Protocol, runtime_checkable
from uuid import UUID

from ldv_automation.ablauf.achsenabgleich import DateiAchse
from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.ablauf.einstellungen import EinstellungsErgebnis, EinstellungsLesung
from ldv_automation.ablauf.fehlerstrategie import Fehlerstrategie
from ldv_automation.ablauf.freigabe import (
    FreigabeAbgelehnt,
    FreigabeLage,
    FreigabeNachweis,
    OberflaechenFreigabe,
    SkriptFreigabe,
    anregung_grenze_v,
    bekannte_anregung_problem,
    fehlende_bedingungen,
    messung_definition,
    pruefe_anregung_reihe,
    pruefe_freigabe,
)
from ldv_automation.ablauf.geraetestand import (
    GeneratorStand,
    GeraeteStand,
    noch_gueltig,
    pfad_schluessel,
    uebertragbar,
)
from ldv_automation.ablauf.probe import (
    ProbeGrenze,
    ProbeHaken,
    ProbeMoeglich,
    ProbeStatus,
    probe_grenze,
)
from ldv_automation.ablauf.steuerung import (
    AblaufEreignis,
    AblaufKonfiguration,
    AblaufStand,
    DurchgangErgebnis,
    DurchgangsAuftrag,
    DurchgangZustand,
    Fehlerentscheidung,
    FortschrittStand,
    SpeichernAmGeraetGescheitert,
    Steuerung,
)
from ldv_automation.ablauf.uhr import Echtzeituhr, Uhr
from ldv_automation.benachrichtigung import (
    Anlass,
    Benachrichtiger,
    ZustellStatus,
    Zustellung,
)
from ldv_automation.domaene.eintraege import (
    Eintrag,
    Messung,
    MessungZustand,
    Pausenpunkt,
    pruefe_unicode,
)
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    ParameterWert,
    ist_endliche_zahl,
    ist_stufe,
    stufen_text,
    wert_text,
)
from ldv_automation.domaene.warteschlange import Warteschlange
from ldv_automation.geraet.com.richtlinie import pfad_unter
from ldv_automation.geraet.schnittstelle import GeraeteInfo, GeraeteZustand, Messgeraet
from ldv_automation.persistenz.warteschlangendatei import (
    lade_warteschlange,
    speichere_warteschlange,
)
from ldv_automation.protokoll.ablage import (
    ENDUNG_MESSDATEI,
    dateibasis,
    pruefe_messdaten_ordner,
    sicherer_name,
    standard_grundname,
)
from ldv_automation.protokoll.messprotokoll import QUELLE_OBERFLAECHE, QUELLE_SKRIPT
from ldv_automation.protokoll.version import BuildInfo, ermittle_build_info
from ldv_automation.psv_prozesse import (
    STANDARD_PROZESSNAME,
    ProzessLeser,
    ProzessStand,
    pruefe_psv_job,
    pruefe_psv_prozesse,
)
from ldv_automation.sperre import Betriebssperre, SperreBelegt, SperrStand, SperrZustand

__all__ = [
    "AMPLITUDE_OBERGRENZE_V",
    "Anlass",
    "AnregungsAuftrag",
    "BenachrichtigungsBild",
    "Betriebsart",
    "DurchgangErgebnis",
    "DurchgangZustand",
    "EinstellungsFehler",
    "EintragBild",
    "Fehlerentscheidung",
    "FortschrittStand",
    "FreigabeAbgelehnt",
    "GeneratorStand",
    "GeraeteDiagnose",
    "GeraeteFabrik",
    "GeraeteInfo",
    "GeraeteStand",
    "KanalBild",
    "ProbeGrenze",
    "ProbeMoeglich",
    "ProbeStatus",
    "ProzessLeser",
    "ProzessStand",
    "Sitzung",
    "SitzungsEreignis",
    "SkriptFreigabe",
    "SpeichernAmGeraetGescheitert",
    "SperrBild",
    "SperreBelegt",
    "StartVorschau",
    "Voraussetzung",
    "Zustandsbild",
    "ZustellStatus",
    "Zustellung",
    "probe_grenze",
    "pruefe_psv_job",
    "start_anregung_problem",
]
"""Öffentliche Namen; die Oberfläche importiert nur diese (Importregel ``gui -> sitzung``)."""

SPERRE_PRUEFTAKT_S = 0.5
"""Mindestabstand in s (reale Zeit) zwischen zwei Prüfungen einer fremden Sperre im Zustandsbild."""

ZIELORDNER_PLATZHALTER = "<JJJJ-MM-TT_HHMMSS>"
"""Platzhalter für den Zeitstempel des Durchgangsordners im voraussichtlichen Zielpfad."""


class Betriebsart(StrEnum):
    """Betriebsart der Sitzung (Plan P2, 6). Der Wert wird dem Gerät übergeben."""

    SIMULATOR = "simulator"
    NUR_LESEN = "nur_lesen"
    TROCKENLAUF = "trockenlauf"
    MESSEN = "messen"


GeraeteFabrik = Callable[[Betriebsart], Messgeraet]
"""Erzeugt das Gerät für eine Betriebsart (wird im Geräte-Thread aufgerufen)."""


@runtime_checkable
class _Diagnosequelle(Protocol):
    """Optionale, thread-sichere Diagnose eines Geräts (COM-Adapter, T1 am Messrechner)."""

    def aufrufe_anzahl(self) -> int:
        """Anzahl der weitergereichten Gerätezugriffe."""
        ...

    def verweigerungen_text(self) -> tuple[str, ...]:
        """Verweigerte Zugriffe als Text."""
        ...


@dataclass(frozen=True, kw_only=True)
class GeraeteDiagnose:
    """Aufrufprotokoll des Geräts in Kurzform (Prüfung T1: „ohne Verweigerung“).

    ``None`` im Zustandsbild heißt: Das Gerät führt kein solches Protokoll (Simulator).
    """

    aufrufe_anzahl: int
    verweigerungen: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class StartVorschau:
    """Angaben einer wartenden Messung für den Dialog „Durchgang starten“ (Brief 3.9).

    Parameters
    ----------
    eintrag_id : uuid.UUID
        ID der Messung.
    nummer : int
        Voraussichtliche Nummer im Durchgang (Startreihenfolge, ab 1).
    name : str
        Name der Messung.
    einstellungsdatei : str or None
        Pfad der Einstellungsdatei; ``None`` bei einer Messung ohne ``.set`` (R-091).
    zielpfad : str or None
        Voraussichtlicher Pfad der Messdatei; der Zeitstempel des Durchgangsordners steht
        als :data:`ZIELORDNER_PLATZHALTER` darin. ``None``, wenn kein Messdaten-Ordner
        gesetzt ist (siehe ``hinweis``).
    messpunkte : int or None
        Nach dem Laden dieser ``.set`` in dieser Sitzung gelesen; sonst ``None``.
    generator : GeneratorStand or None
        Nach dem Laden dieser ``.set`` gelesen; sonst ``None`` (unbekannt).
    hinweis : str
        Herkunft bzw. Grund für „unbekannt“.
    uebernommen : bool
        ``True``, wenn Messpunkte und Generator von einem anderen COM-Gerät desselben
        PSV-Prozesses stammen (z. B. aus dem Trockenlauf, K-U5b).
    """

    eintrag_id: UUID
    nummer: int
    name: str
    einstellungsdatei: str | None
    zielpfad: str | None
    messpunkte: int | None
    generator: GeneratorStand | None
    hinweis: str
    uebernommen: bool = False

    @property
    def generator_unbedenklich(self) -> bool:
        """``True`` nur, wenn gelesen ist, dass kein Generator ausgibt."""
        return self.generator is not None and self.generator.unbedenklich

    @property
    def generator_aktiv(self) -> bool:
        """``True``, wenn ein aktiver Generator gelesen ist (dann ist die Grenze Pflicht)."""
        g = self.generator
        return g is not None and (g.aktiv is True or g.generatoren_an is True)


@dataclass(frozen=True, kw_only=True)
class Voraussetzung:
    """Eine Voraussetzung für ``MESSEN`` (Plan P2, 6)."""

    name: str
    erfuellt: bool
    text: str


@dataclass(frozen=True, kw_only=True)
class EintragBild:
    """Anzeigedaten eines Eintrags (unveränderlich).

    ``nummer`` ist die laufende Nummer im Durchgang (ab 1, ``None`` vor dem ersten Start).
    ``set_fehlt`` ist nur für wartende Messungen geprüft. ``dateiname`` ist der gewählte
    Dateiname ohne Endung (R-026), ``None`` bei Standardname und bei Pausenpunkten.
    """

    art: str
    id: UUID
    name: str
    text: str
    einstellungsdatei: str | None
    parameter: Mapping[str, ParameterWert]
    zeitlimit_s: float | None
    notiz: str
    zustand: str
    versuch: int | None
    nummer: int | None
    fehlerart: str | None
    fehlertext: str | None
    zeit_start: datetime | None
    zeit_ende: datetime | None
    messdatei: str | None
    protokolldatei: str | None
    uebersprungen: bool
    trockenlauf: bool
    set_fehlt: bool
    dateiname: str | None = None


@dataclass(frozen=True, kw_only=True)
class SperrBild:
    """Zustand der Betriebssperre für die Oberfläche (SK-2).

    Parameters
    ----------
    zustand : str
        ``"frei"``, ``"eigene"``, ``"fremd"``, ``"verwaist"`` oder ``"unklar"``
        (:class:`ldv_automation.sperre.SperrZustand`).
    gesperrt : bool
        ``True``, wenn die Bedienung gesperrt ist (fremd, verwaist, unklar; fail-closed).
    text : str
        Meldung mit Halter (Prozess-ID, Zeitpunkt, Skriptpfad bzw. „Oberfläche“) und Hinweis.
    """

    zustand: str
    gesperrt: bool
    text: str


@dataclass(frozen=True, kw_only=True)
class Zustandsbild:
    """Unveränderliches Bild des Sitzungszustands für die Oberfläche (R-031)."""

    revision: int
    durchgang: DurchgangZustand
    ergebnis: DurchgangErgebnis | None
    betriebsart: Betriebsart
    verbindung: GeraeteInfo | None
    eintraege: tuple[EintragBild, ...]
    fortschritt: FortschrittStand | None
    waechter_s: float | None
    fehlerentscheidung_offen: bool
    fehlertext: str | None
    fehler_eintrag_id: UUID | None
    pausenpunkt_id: UUID | None
    durchgangsordner: str | None
    zusammenfassung: Mapping[str, int] | None
    messen_voraussetzungen: tuple[Voraussetzung, ...]
    fehlerstrategie: str
    bei_fehler_ueberspringen: bool
    """``True``, wenn im laufenden bzw. letzten Durchgang der Haken R-019 galt."""
    messdaten_wurzel: str | None
    paket_version: str
    git_hash: str | None
    git_dirty: bool | None
    interner_fehler: str | None
    zuruecksetzen_moeglich: bool
    """``True``, wenn :meth:`Sitzung.zuruecksetzen` jetzt sinnvoll und erlaubt ist."""
    einfuegen_ab: int = 0
    """Kleinste zulässige Einfügeposition: hinter dem letzten nicht wartenden Eintrag (B8)."""
    standard_zeitlimit_s: float = 600.0
    """Zeitlimit in s für Messungen ohne eigenes Limit (einstellbar, B3)."""
    messdaten_wurzel_probleme: tuple[str, ...] = ()
    """Gründe, warum der Messdaten-Ordner ungeeignet ist (leer: geeignet, B4)."""
    durchgangsname: str = ""
    """Name, mit dem die Oberfläche den nächsten Durchgang startet (Ordnername)."""
    start_vorschau: tuple[StartVorschau, ...] = ()
    """Je wartender Messung die Angaben für den Startdialog (B1)."""
    geraete_stand: GeraeteStand | None = None
    """Zuletzt gelesener Gerätestand (Messpunkte, Generator), ``None`` ohne Verbindung."""
    geraet_diagnose: GeraeteDiagnose | None = None
    """Aufrufprotokoll des Geräts in Kurzform; ``None``, wenn das Gerät keines führt."""
    warteschlangen_kennung: str = ""
    """Prüfsumme über Definitionen, Zustände, Betriebsart und Messdaten-Ordner (B7)."""
    konfiguration: Mapping[str, object] | None = None
    """Herkunft und Werte der Konfigurationsdatei (K-U5); ``None``, wenn nicht angegeben."""
    sperre: SperrBild | None = None
    """Betriebssperre Skript ↔ Oberfläche (SK-2); ``None``, wenn die Sitzung keine Sperre nutzt."""
    probe: ProbeStatus = field(default_factory=ProbeStatus)
    """Status der Probe-Anregung (PL-090 M9, R-092); Aussteuerung live aus dem Takt."""
    probe_aktiv: bool = False
    """``True``, solange die Anregung nicht ``AUS`` ist (auch im Fehlerzustand, Fenster offen)."""
    probe_messpunkt: int | None = None
    """Gewählter Messpunkt der Probe (1-basiert)."""
    probe_moeglich: ProbeMoeglich = field(default_factory=lambda: ProbeMoeglich(False))
    """Ausgrau-Bedingungen der Probe (Button), mit allen Gründen."""
    probe_befehle_fertig: int = 0
    """Abgeschlossene Probe-Befehle (Gegenstück zu den Rückgaben von start/stopp)."""
    generator_amplitude_max_v: float | None = None
    """Amplitudengrenze der Konfiguration in V (senkt eine Eingabe nur; ``None``: keine)."""
    abgleich_warnung: str | None = None
    """Letzte Abgleich-Warnung (R-003b, Modus „warnen“) des laufenden Durchgangs; sonst ``None``."""
    psv_prozess_warnung: str | None = None
    """Warnung der Prozessprüfung beim letzten Start (R-002, B3a: mehrere PSV-Prozesse bzw.
    Prozessliste nicht lesbar); ``None`` ohne Anlass oder ohne Prüfung. Gilt bis zum nächsten
    Start."""
    sperre_ungeklaert: bool = False
    """``True``, solange die Betriebssperre wegen eines unklaren Gerätezustands gehalten bleibt:
    sie endet erst, wenn an der echten PSV „gestoppt“ und „Generator aus“ gelesen sind (auch nach
    Betriebsartwechsel im Ruhezustand; KORR-GUI-2 Befund 5)."""

    @property
    def verbunden(self) -> bool:
        """Gibt an, ob eine Verbindung zum Gerät besteht."""
        return self.verbindung is not None


@dataclass(frozen=True)
class KanalBild:
    """Ein Benachrichtigungskanal im Bild: Name, ob er hängt, letzte Zustellung (ohne Adresse)."""

    name: str
    haengt: bool
    letzte: Zustellung | None


@dataclass(frozen=True, kw_only=True)
class BenachrichtigungsBild:
    """Unveränderliches Bild der Benachrichtigung für die Oberfläche (R-025, Paket A6-2).

    Enthält nur Namen, nie Adressen. ``aktiv`` ist ``False``, wenn die Benachrichtigung
    ausgeschaltet ist (``email_kanal`` ``aus``) oder das Adressbuch nicht nutzbar war
    (``adressbuch_fehler`` gesetzt).
    """

    aktiv: bool
    adressbuch_fehler: str | None = None
    namen: tuple[str, ...] = ()
    """Alle Namen im Adressbuch."""
    gewaehlt: tuple[str, ...] = ()
    """Gewählte Empfänger dieser Sitzung."""
    standard: tuple[str, ...] = ()
    """Gespeicherter Standard des Adressbuchs."""
    kanaele: tuple[KanalBild, ...] = ()
    zustellungen: tuple[Zustellung, ...] = ()
    """Letzte Zustellungen, älteste zuerst."""
    ausstehend: int = 0
    """Eingereihte, noch nicht bearbeitete Nachrichten."""
    frist_s: float = 0.0
    speicherbar: bool = False
    """``True``, wenn das Adressbuch aus einer Datei stammt (Standard speicherbar)."""


class _NichtUebergeben(Enum):
    """Marke „Argument nicht angegeben“ (``None`` ist bei ``psv_prozesse`` ein gültiger Wert)."""

    WERT = 0


NICHT_UEBERGEBEN = _NichtUebergeben.WERT


@dataclass(frozen=True, kw_only=True)
class SitzungsEreignis:
    """Ereignis für die Oberfläche; ``bild`` ist das Zustandsbild direkt danach."""

    revision: int
    art: str
    text: str
    daten: Mapping[str, object] = field(default_factory=dict)
    bild: Zustandsbild | None = None


def start_anregung_problem(
    vorschau: Sequence[StartVorschau], grenze_v: float | None, konfig_max_v: float | None
) -> str | None:
    """Prüft die Amplitudengrenze des Startdialogs gegen die bekannten Generatorzustände.

    Früher Hinweis für Dialog und :meth:`Sitzung.starte`; maßgeblich ist das Zurücklesen vor
    jedem Scan.

    Parameters
    ----------
    vorschau : sequence of StartVorschau
        Angaben je wartender Messung.
    grenze_v : float or None
        Gültige eingegebene Grenze in V oder ``None`` (keine Eingabe).
    konfig_max_v : float or None
        Grenze der Konfiguration in V (senkt nur).

    Returns
    -------
    str or None
        Grund, warum nicht gestartet wird; ``None``: Start zulässig.
    """
    aktiv = [v for v in vorschau if v.generator_aktiv]
    if not aktiv:
        return None
    grenze = anregung_grenze_v(
        OberflaechenFreigabe(anregung_amplitude_max_v=grenze_v), konfig_max_v
    )
    if grenze is None:
        nummern = ", ".join(f"{v.nummer:02d}" for v in aktiv)
        return f"Amplitudengrenze fehlt (Generator aktiv in Nr {nummern})"
    for v in aktiv:
        assert v.generator is not None
        grund = bekannte_anregung_problem(v.generator, grenze)
        if grund is not None:
            return f"Nr {v.nummer:02d}: {grund}"
    return None


def _startangabe(v: StartVorschau) -> dict[str, object]:
    """Angaben des Startdialogs je Messung für das Ereignisprotokoll (Herkunft, K-U5b)."""
    g = v.generator
    return {
        "nummer": v.nummer,
        "eintrag_id": str(v.eintrag_id),
        "einstellungsdatei": v.einstellungsdatei,
        "zielpfad": v.zielpfad,
        "messpunkte": v.messpunkte,
        "generator": None
        if g is None
        else {
            "generatoren_an": g.generatoren_an,
            "aktiv": g.aktiv,
            "amplitude_v": g.amplitude_v,
            "offset_v": g.offset_v,
            "anzahl": g.anzahl,
        },
        "uebernommen": v.uebernommen,
        "hinweis": v.hinweis,
    }


class EinstellungsFehler(ValueError):  # noqa: N818  (fachlicher Name)
    """Einstellungen ungültig; ``ordner`` und ``zeitlimit`` tragen den Text je Feld."""

    def __init__(self, *, ordner: str | None, zeitlimit: str | None) -> None:
        super().__init__("; ".join(t for t in (ordner, zeitlimit) if t))
        self.ordner = ordner
        self.zeitlimit = zeitlimit


@dataclass(frozen=True, kw_only=True)
class _FreigabeBindung:
    """Eine erteilte, noch nicht verbrauchte Skript-Freigabe und ihre Bindung (R-081)."""

    nachweis: FreigabeNachweis
    epoche: int


class Sitzung:
    """Fassade über Warteschlange, Steuerung und Gerät.

    Parameters
    ----------
    geraete_fabrik : callable
        Erzeugt das Gerät zu einer Betriebsart.
    betriebsart : Betriebsart
        Anfangsbetriebsart. ``MESSEN`` ist als Anfang nur mit ``messen_start=True`` erlaubt (nur die
        Skript-Hülle, nur Skriptbetrieb). Ein solcher Direktstart wechselt die Betriebsart nicht;
        die Freischaltbedingungen werden erst beim Start eines Durchgangs geprüft, nicht beim
        Öffnen der Sitzung, und gemessen wird weiter nur mit Skript-Freigabe je Durchgang.
    uhr : Uhr or None
        Zeitquelle (Standard: Echtzeituhr).
    build_info : BuildInfo or None
        Versionsangaben (Standard: :func:`ermittle_build_info`).
    messdaten_wurzel : pathlib.Path or None
        Wurzelordner der Messdaten. Ein ungeeigneter Ordner wird übernommen, aber mit
        seinen Problemen im Zustandsbild gemeldet; Start und ``MESSEN`` sind dann gesperrt.
    fehlerstrategie : Fehlerstrategie or None
        Feste Vorgabe des Fehlerverhaltens (Tests); sonst gilt je Durchgang der Haken
        ``bei_fehler_ueberspringen`` von :meth:`starte` (R-019).
    konfiguration : AblaufKonfiguration or None
        Einstellungen der Steuerung.
    aufruf_warnung_s : float
        Ab dieser Dauer eines hängenden Geräteaufrufs meldet der Wächter (Annahme, am
        Gerät einzustellen).
    warteschlange : Warteschlange or None
        Anfangswarteschlange.
    ordner_pruefung : callable
        Prüfung des Messdaten-Ordners (Standard: :func:`pruefe_messdaten_ordner`).
    konfiguration_info : mapping or None
        Herkunft (Pfad, SHA-256) und Werte der Konfigurationsdatei (K-U5); erscheint in
        Protokollen, im Zustandsbild und im Dialog „Gerät“.
    betriebssperre : Betriebssperre or None
        Prozessübergreifende Sperre Skript ↔ Oberfläche (SK-2, :mod:`ldv_automation.sperre`).
        Gesetzt: :meth:`verbinde` nimmt sie vorher (``SperreBelegt``, wenn ein anderer Prozess
        sie hält); sie wird gehalten, solange die Sitzung verbunden ist oder sich verbindet,
        und beim Trennen, nach einem gescheiterten Verbinden und in :meth:`gib_sperre_frei`
        freigegeben. Eine fremde Sperre erscheint im Zustandsbild (``sperre``). ``None``: keine
        Sperre (Tests, Selbsttest).
    sperre_pflicht : callable
        Sagt je Betriebsart, ob sie die Betriebssperre braucht. Die Sperre schützt die echte PSV;
        Verbindungen zum Simulator nehmen und prüfen sie nicht (Standard: jede Betriebsart; der
        Einstieg übergibt :func:`ldv_automation.zusammenbau.braucht_sperre`).
    benachrichtiger : Benachrichtiger or None
        Benachrichtigung des Nutzers (R-025, Paket A6). Gesetzt: Die Sitzung leitet die Anlässe
        der Steuerung an ihn weiter, meldet die Zustellergebnisse als Ereignis
        ``benachrichtigung_zustellung`` und ergänzt die Konfigurationsangaben der Protokolle um
        Kanäle, Empfängernamen und SHA-256 des Adressbuchs (nie Adressen). ``None`` (Standard):
        keine Benachrichtigung, Verhalten wie bisher. Der Versand blockiert die Messung nie.
    benachrichtigung_fehler : str or None
        Grund (ohne Adresse), warum trotz Konfiguration kein Benachrichtiger gebaut werden
        konnte (z. B. ungültiges Adressbuch); die Oberfläche zeigt ihn im Benachrichtigungsdialog
        (A6-2, UI-13). ``None`` (Standard): kein Fehler.
    achsenleser : callable or None
        Dateileser für den Abgleich der Frequenzachse nach dem Scan (R-024), wird an die
        Steuerung durchgereicht (:class:`~ldv_automation.ablauf.steuerung.Steuerung`). ``None``
        (Standard): kein Abgleich. Der Einstieg setzt ihn über
        :func:`ldv_automation.zusammenbau.erzeuge_achsenleser` ein.
    messen_start : bool
        Erlaubt ``betriebsart=MESSEN`` als Anfangsbetriebsart (nur die Skript-Hülle,
        :func:`ldv_automation.skript.oeffne`, SPERR-UMB-1). Die Oberfläche setzt es nie. Das ist
        im Konstruktor erzwungen: ``messen_start=True`` setzt den Skriptbetrieb
        (:meth:`aktiviere_skriptbetrieb`, Einbahnschalter), sodass jeder Start eines Durchgangs in
        ``MESSEN`` Skript-Freigabe und Freischaltbedingungen prüft (:meth:`starte`) und nie die
        Bestätigung der Oberfläche gilt. Die Betriebsart ersetzt keine Freigabe.

    Raises
    ------
    ValueError
        Wenn ``betriebsart`` ``MESSEN`` ist und ``messen_start`` fehlt (Freischaltung sonst nur
        über :meth:`setze_betriebsart`).
    """

    def __init__(
        self,
        *,
        geraete_fabrik: GeraeteFabrik,
        betriebsart: Betriebsart = Betriebsart.SIMULATOR,
        uhr: Uhr | None = None,
        build_info: BuildInfo | None = None,
        messdaten_wurzel: Path | None = None,
        fehlerstrategie: Fehlerstrategie | None = None,
        konfiguration: AblaufKonfiguration | None = None,
        aufruf_warnung_s: float = 5.0,
        warteschlange: Warteschlange | None = None,
        ordner_pruefung: Callable[[Path], tuple[str, ...]] = pruefe_messdaten_ordner,
        konfiguration_info: Mapping[str, object] | None = None,
        betriebssperre: Betriebssperre | None = None,
        sperre_pflicht: Callable[[Betriebsart], bool] = lambda _art: True,
        benachrichtiger: Benachrichtiger | None = None,
        benachrichtigung_fehler: str | None = None,
        psv_prozess_leser: ProzessLeser | None = None,
        psv_prozessname: str = STANDARD_PROZESSNAME,
        achsenleser: Callable[[Path], DateiAchse] | None = None,
        messen_start: bool = False,
    ) -> None:
        if betriebsart is Betriebsart.MESSEN and not messen_start:
            raise ValueError("Sitzung: MESSEN nur über setze_betriebsart nach Freischaltung")
        self._fabrik = geraete_fabrik
        self._uhr: Uhr = uhr or Echtzeituhr()
        self._build = build_info or ermittle_build_info()
        self._ordner_pruefung = ordner_pruefung
        self._konfig_basis = dict(konfiguration_info) if konfiguration_info is not None else None
        self._benachrichtiger = benachrichtiger
        self._benachrichtigung_fehler = benachrichtigung_fehler
        self._konfig_info = self._konfig_mit_benachrichtigung()
        if benachrichtiger is not None:
            benachrichtiger.setze_rueckruf(self._bei_zustellung)
        self._wurzel = messdaten_wurzel
        self._wurzel_probleme: tuple[str, ...] = (
            ordner_pruefung(messdaten_wurzel) if messdaten_wurzel is not None else ()
        )
        self._warnung_s = aufruf_warnung_s
        self._sperre = threading.RLock()
        self._abgleich_warnung: str | None = None
        self._prozess_leser = psv_prozess_leser
        self._prozessname = psv_prozessname
        self._prozess_warnung: str | None = None
        self._revision = 0
        self._ereignisse: queue.Queue[SitzungsEreignis] = queue.Queue()
        self._waechter_gemeldet = False
        self._waechter_fehler: str | None = None
        self._waechter_ende = threading.Event()
        self._waechter_thread: threading.Thread | None = None
        self._bsperre = betriebssperre
        self._sperre_pflicht = sperre_pflicht
        self._bs_verbinden_offen = False
        self._bs_halten = 0
        self._bs_ungeklaert = False  # echte PSV war unklar, „gestoppt“ und „aus“ noch nicht gelesen
        self._bs_probe: SperrStand | None = None
        self._bs_probe_s = 0.0
        # Einbahnschalter (R-081): gesetzt von der Skript-Hülle; ``messen_start`` erzwingt ihn
        self._skriptbetrieb = messen_start
        self._freigabe_bindung: _FreigabeBindung | None = None
        self._ws_epoche = 0  # zählt Laden und Zurücksetzen der Warteschlange (Freigabe erlischt)
        self.steuerung = Steuerung(
            warteschlange=warteschlange or Warteschlange(),
            geraet=None,
            betriebsart=betriebsart.value,
            uhr=self._uhr,
            build_info=self._build,
            fehlerstrategie=fehlerstrategie,
            konfiguration=konfiguration,
            bei_ereignis=self._bei_ablauf,
            konfiguration_info=self._konfig_info,
            probe_haken=ProbeHaken(sperre_gehalten=self._probe_sperre_gehalten),
            benachrichtigung=benachrichtiger is not None,
            achsenleser=achsenleser,
        )
        self._tausche(betriebsart)

    # --- Zustandsbild und Ereignisse ---------------------------------------------------

    @property
    def warteschlange(self) -> Warteschlange:
        """Die aktuelle Warteschlange."""
        return self.steuerung.warteschlange

    @property
    def betriebsart(self) -> Betriebsart:
        """Betriebsart des aktuellen Geräts."""
        return Betriebsart(self.steuerung.betriebsart)

    def _waechter_s(self) -> float | None:
        geraet = self.steuerung.geraet_oder_none  # ein Lesezugriff: Tausch im Geräte-Thread
        if geraet is None:
            return None
        dauer = geraet.haengender_aufruf_seit_s()
        if dauer is None or dauer < self._warnung_s:
            return None
        return dauer

    def _waechter_s_fuer_bild(self) -> float | None:
        """Wächterwert für das Zustandsbild; ein Fehler des Geräts darf das Bild nicht verhindern.

        Der Fehler selbst wird vom Wächter-Takt gemeldet (``waechter_fehler``).
        """
        try:
            return self._waechter_s()
        except Exception:  # bewusst: Anzeige ohne Wächterwert statt ohne Zustandsbild
            return None

    def _baue_bild(self) -> Zustandsbild:
        stand = self.steuerung.momentaufnahme()
        eintraege: list[EintragBild] = []
        zaehler: dict[str, int] = {}
        bilanz = set(stand.durchgang_bilanz)
        alle = self.warteschlange.eintraege()
        for e in alle:
            info = stand.laufinfo.get(e.id)
            if isinstance(e, Messung):
                if e.id in bilanz:  # nur Messungen des beendeten Durchgangs (B2)
                    zaehler[e.zustand.value] = zaehler.get(e.zustand.value, 0) + 1
                    if info is not None and info.uebersprungen:
                        zaehler["uebersprungen"] = zaehler.get("uebersprungen", 0) + 1
                set_fehlt = (
                    e.einstellungsdatei is not None
                    and e.zustand is MessungZustand.WARTEND
                    and not os.path.isfile(e.einstellungsdatei)
                )
                eintraege.append(
                    EintragBild(
                        art="messung",
                        id=e.id,
                        name=e.name,
                        text="",
                        einstellungsdatei=e.einstellungsdatei,
                        parameter=dict(e.parameter),
                        zeitlimit_s=e.zeitlimit_s,
                        notiz=e.notiz,
                        zustand=e.zustand.value,
                        versuch=e.versuch,
                        nummer=info.nummer if info else None,
                        fehlerart=info.fehlerart if info else None,
                        fehlertext=info.fehlertext if info else None,
                        zeit_start=info.zeit_start if info else None,
                        zeit_ende=info.zeit_ende if info else None,
                        messdatei=info.messdatei if info else None,
                        protokolldatei=info.protokolldatei if info else None,
                        uebersprungen=bool(info and info.uebersprungen),
                        trockenlauf=bool(info and info.trockenlauf),
                        set_fehlt=set_fehlt,
                        dateiname=e.dateiname,
                    )
                )
            else:
                eintraege.append(
                    EintragBild(
                        art="pausenpunkt",
                        id=e.id,
                        name="",
                        text=e.text,
                        einstellungsdatei=None,
                        parameter={},
                        zeitlimit_s=None,
                        notiz="",
                        zustand=e.zustand.value,
                        versuch=None,
                        nummer=None,
                        fehlerart=None,
                        fehlertext=None,
                        zeit_start=None,
                        zeit_ende=None,
                        messdatei=None,
                        protokolldatei=None,
                        uebersprungen=False,
                        trockenlauf=False,
                        set_fehlt=False,
                    )
                )
        beendet = stand.durchgang is DurchgangZustand.BEENDET
        einfuegen_ab = 0
        for i, e in enumerate(alle):
            if not e.bearbeitbar:
                einfuegen_ab = i + 1
        art = Betriebsart(stand.betriebsart)
        return Zustandsbild(
            revision=self._revision,
            durchgang=stand.durchgang,
            ergebnis=stand.ergebnis,
            betriebsart=Betriebsart(stand.betriebsart),
            verbindung=stand.verbindung,
            eintraege=tuple(eintraege),
            fortschritt=stand.fortschritt,
            waechter_s=self._waechter_s_fuer_bild(),
            fehlerentscheidung_offen=stand.durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG,
            fehlertext=stand.fehler_offen,
            fehler_eintrag_id=stand.fehler_eintrag_id,
            pausenpunkt_id=stand.pausenpunkt_id,
            durchgangsordner=str(stand.durchgangsordner) if stand.durchgangsordner else None,
            zusammenfassung=zaehler if beendet else None,
            messen_voraussetzungen=self._voraussetzungen(stand.verbindung),
            fehlerstrategie=stand.fehlerstrategie,
            bei_fehler_ueberspringen=stand.bei_fehler_ueberspringen,
            messdaten_wurzel=str(self._wurzel) if self._wurzel else None,
            paket_version=self._build.paket_version,
            git_hash=self._build.git_hash,
            git_dirty=self._build.git_dirty,
            interner_fehler=stand.interner_fehler,
            zuruecksetzen_moeglich=(
                stand.durchgang in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET)
                and any(not e.bearbeitbar for e in alle)
            ),
            einfuegen_ab=einfuegen_ab,
            standard_zeitlimit_s=stand.standard_zeitlimit_s,
            messdaten_wurzel_probleme=self._wurzel_probleme,
            durchgangsname=art.value,
            start_vorschau=self._start_vorschau(stand, alle, art.value),
            geraete_stand=stand.geraete_stand,
            geraet_diagnose=self._diagnose(),
            warteschlangen_kennung=self._kennung(alle, art),
            konfiguration=self._konfig_info,
            sperre=self._sperr_bild(),
            abgleich_warnung=self._abgleich_warnung,
            psv_prozess_warnung=self._prozess_warnung,
            sperre_ungeklaert=self._bs_ungeklaert,
            probe=stand.probe,
            probe_aktiv=stand.probe_aktiv,
            probe_messpunkt=stand.probe_messpunkt,
            probe_moeglich=stand.probe_moeglich,
            probe_befehle_fertig=stand.probe_befehle_fertig,
            generator_amplitude_max_v=self.steuerung.generator_amplitude_max_v,
        )

    def _start_vorschau(
        self, stand: AblaufStand, alle: tuple[Eintrag, ...], durchgangsname: str
    ) -> tuple[StartVorschau, ...]:
        """Je wartender Messung Zielpfad, Messpunkte und Generator (B1, nur Gelesenes)."""
        wurzel = self._wurzel
        # durchgangsname ist ein Betriebsart-Wert und ergibt immer einen Ordnernamen.
        ordnername = f"{ZIELORDNER_PLATZHALTER}_{sicherer_name(durchgangsname)}"
        ergebnis: list[StartVorschau] = []
        wartend = [
            e for e in alle if isinstance(e, Messung) and e.zustand is MessungZustand.WARTEND
        ]
        datum = self._uhr.jetzt().date()
        gewaehlt = {e.dateiname.casefold() for e in alle if isinstance(e, Messung) and e.dateiname}
        vergeben: set[str] = set()
        for nummer, m in enumerate(wartend, start=1):
            zielpfad: str | None = None
            hinweise: list[str] = []
            # Dieselbe Namensbildung wie die Ablaufsteuerung beim Start (R-026).
            grundname = m.dateiname or standard_grundname(
                datum, lambda name: name.casefold() in vergeben or name.casefold() in gewaehlt
            )
            if m.dateiname is not None and grundname.casefold() in vergeben:
                hinweise.append(
                    f"Dateiname '{grundname}' kommt im Durchgang mehrfach vor: "
                    "die spätere Messung scheitert in der Vorprüfung (nie überschreiben)"
                )
            vergeben.add(grundname.casefold())
            if wurzel is None:
                hinweise.append("Zielpfad unbekannt: kein Messdaten-Ordner gesetzt")
            else:
                basis = dateibasis(grundname, m.versuch)
                zielpfad = str(wurzel / ordnername / (basis + ENDUNG_MESSDATEI))
            kenntnis = (
                None
                if m.einstellungsdatei is None
                else stand.einstellungs_kenntnis.get(pfad_schluessel(m.einstellungsdatei))
            )
            aktuell = stand.geraete_herkunft
            if kenntnis is not None and (
                aktuell is None or not uebertragbar(kenntnis.herkunft, aktuell)
            ):
                kenntnis = None  # Simulator, anderer Prozess, andere Lademaske (K-U5, K-U5b)
            uebernommen = False
            if m.einstellungsdatei is None:
                messpunkte, generator = None, None
                hinweise.append(
                    "Messung ohne .set (R-091): Messpunkte und Generator werden erst beim Start "
                    "aus dem PSV-Stand gelesen"
                )
            elif kenntnis is None:
                messpunkte, generator = None, None
                hinweise.append(
                    "Messpunkte und Generator unbekannt: .set mit dem aktuell verbundenen "
                    "Gerät noch nicht geladen (.set laden, ein Trockenlauf oder eine Messung "
                    "liest sie)"
                )
            elif not noch_gueltig(kenntnis):
                messpunkte, generator = None, None
                hinweise.append(
                    "Messpunkte und Generator unbekannt: .set seit dem Laden geändert oder "
                    "nicht lesbar"
                )
            else:
                messpunkte = kenntnis.stand.messpunkte
                generator = kenntnis.stand.generator
                uebernommen = aktuell is not None and (
                    kenntnis.herkunft.geraet_nr != aktuell.geraet_nr
                )
                if uebernommen:
                    hinweise.append(
                        f"gelesen in Betriebsart {kenntnis.herkunft.betriebsart.upper()} vom "
                        f"{kenntnis.stand.zeit:%Y-%m-%d %H:%M:%S} {kenntnis.stand.quelle}; "
                        "übernommen (gleicher PSV-Prozess, gleiche Lademaske, .set unverändert)"
                    )
                else:
                    hinweise.append(
                        f"gelesen {kenntnis.stand.quelle} um {kenntnis.stand.zeit:%H:%M:%S}"
                    )
            ergebnis.append(
                StartVorschau(
                    eintrag_id=m.id,
                    nummer=nummer,
                    name=m.name,
                    einstellungsdatei=m.einstellungsdatei,
                    zielpfad=zielpfad,
                    messpunkte=messpunkte,
                    generator=generator,
                    hinweis="; ".join(hinweise),
                    uebernommen=uebernommen,
                )
            )
        return tuple(ergebnis)

    def _diagnose(self) -> GeraeteDiagnose | None:
        """Kurzform des Aufrufprotokolls, falls das Gerät eines führt (thread-sicher)."""
        geraet = self.steuerung.geraet_oder_none
        if not isinstance(geraet, _Diagnosequelle):
            return None
        try:
            return GeraeteDiagnose(
                aufrufe_anzahl=geraet.aufrufe_anzahl(),
                verweigerungen=geraet.verweigerungen_text(),
            )
        except Exception:  # bewusst: Anzeige ohne Diagnose statt ohne Zustandsbild
            return None

    def _kennung(self, alle: tuple[Eintrag, ...], art: Betriebsart) -> str:
        """Prüfsumme für die Schnappschuss-Bindung des Starts (K-U4, B7)."""
        teile: list[object] = [art.value, str(self._wurzel)]
        for e in alle:
            if isinstance(e, Messung):
                teile.append(
                    (*self._definition(e), e.zustand.value, e.versuch)  # Definition + Lauf
                )
            else:
                teile.append(("pausenpunkt", e.id, e.text, e.zustand.value))
        return hashlib.sha256(repr(teile).encode("utf-8")).hexdigest()

    def zustandsbild(self) -> Zustandsbild:
        """Aktuelles Zustandsbild (aus jedem Thread)."""
        with self._sperre:
            return self._baue_bild()

    def _neues_ereignis(self, art: str, text: str, daten: Mapping[str, object]) -> None:
        with self._sperre:
            self._revision += 1
            bild = self._baue_bild()
            self._ereignisse.put(
                SitzungsEreignis(
                    revision=self._revision, art=art, text=text, daten=dict(daten), bild=bild
                )
            )

    def _bei_ablauf(self, ereignis: AblaufEreignis) -> None:
        if ereignis.art == "benachrichtigung":
            self._leite_benachrichtigung_weiter(ereignis)
        self._pflege_sperre(ereignis.art)
        if ereignis.art in ("abgleich_warnung", "durchgang_start"):
            with self._sperre:  # Warnung gilt für den laufenden Durchgang (R-003b, A7)
                self._abgleich_warnung = (
                    ereignis.text if ereignis.art == "abgleich_warnung" else None
                )
        self._neues_ereignis(ereignis.art, ereignis.text, ereignis.daten)

    # --- Benachrichtigung (R-025, Paket A6) ----------------------------------------------

    def _konfig_mit_benachrichtigung(self) -> dict[str, object] | None:
        """Konfigurationsangaben der Protokolle, ergänzt um Kanäle und Empfängernamen."""
        if self._benachrichtiger is None:
            return self._konfig_basis
        return {
            **(self._konfig_basis or {}),
            "benachrichtigung": self._benachrichtiger.protokoll_info(),
        }

    def _leite_benachrichtigung_weiter(self, ereignis: AblaufEreignis) -> None:
        """Gibt einen Anlass der Steuerung an den Benachrichtiger (nie blockierend, nie Fehler).

        Läuft im Geräte-Thread; ``melde`` stellt nur in eine Warteschlange ein.
        """
        benachrichtiger = self._benachrichtiger
        if benachrichtiger is None:
            return
        messung = ereignis.daten.get("messung")
        durchgang = ereignis.daten.get("durchgang")
        # Die Benachrichtigung darf den Geräte-Thread nie stören (auch nicht durch Fehler hier).
        with contextlib.suppress(Exception):
            benachrichtiger.melde(
                Anlass(str(ereignis.daten.get("anlass"))),
                messung if isinstance(messung, str) else None,
                durchgang if isinstance(durchgang, str) else "",
            )

    def _bei_zustellung(self, zustellung: Zustellung) -> None:
        """Rückruf des Benachrichtigers (Worker-Thread): Ereignis und Ereignisprotokoll."""
        self._neues_ereignis(
            "benachrichtigung_zustellung", zustellung.text(), zustellung.als_dict()
        )
        self.steuerung.schreibe_ins_ereignisprotokoll(
            "benachrichtigung_zustellung", zustellung.text(), **zustellung.als_dict()
        )

    def _benachrichtiger_pflicht(self) -> Benachrichtiger:
        if self._benachrichtiger is None:
            raise ValueError("Benachrichtigung ist aus (Konfiguration: email_kanal)")
        return self._benachrichtiger

    @property
    def benachrichtigung_aktiv(self) -> bool:
        """``True``, wenn die Sitzung einen Benachrichtiger hat (``email_kanal`` nicht ``aus``)."""
        return self._benachrichtiger is not None

    @property
    def empfaenger_namen(self) -> tuple[str, ...]:
        """Namen der gewählten Empfänger (leer ohne Benachrichtiger oder ohne Wahl)."""
        return () if self._benachrichtiger is None else self._benachrichtiger.empfaenger_namen

    def _empfaenger_gewaehlt(self) -> None:
        benachrichtiger = self._benachrichtiger_pflicht()
        with self._sperre:
            self._konfig_info = self._konfig_mit_benachrichtigung()
            info = self._konfig_info
        if info is not None:
            self.steuerung.setze_konfiguration_info(info)
        namen = benachrichtiger.empfaenger_namen
        self._neues_ereignis(
            "benachrichtigung_empfaenger",
            "Benachrichtigung an: " + (", ".join(namen) if namen else "niemanden"),
            {"empfaenger": list(namen)},
        )

    def waehle_empfaenger(self, *namen: str) -> None:
        """Wählt die Empfänger dieser Sitzung (nur Namen aus dem Adressbuch).

        Raises
        ------
        ValueError
            Bei unbekanntem Namen (die Wahl bleibt) oder ausgeschalteter Benachrichtigung.
        """
        self._benachrichtiger_pflicht().waehle(*namen)
        self._empfaenger_gewaehlt()

    def waehle_standard_empfaenger(self) -> None:
        """Wählt wieder die Standardempfänger des Adressbuchs."""
        self._benachrichtiger_pflicht().waehle_standard()
        self._empfaenger_gewaehlt()

    def waehle_keine_empfaenger(self) -> None:
        """Schaltet die Benachrichtigung dieser Sitzung aus (keine Empfänger)."""
        self._benachrichtiger_pflicht().waehle_keine()
        self._empfaenger_gewaehlt()

    def speichere_standard_empfaenger(self) -> None:
        """Speichert die gewählten Empfängernamen als Standard im Adressbuch (nur Namen).

        Nur auf ausdrücklichen Aufruf (z. B. Knopf der Oberfläche); :meth:`waehle_empfaenger` u. a.
        schreiben nie. Läuft im Thread des Aufrufers, nie im Geräte-Thread, und berührt eine
        laufende Messung nicht. Bei geänderter Adressbuchdatei wird nicht geschrieben.

        Raises
        ------
        ValueError
            Bei ausgeschalteter Benachrichtigung oder wenn das Speichern scheitert
            (``AdressbuchFehler``, Text ohne Adresse); die Sitzungswahl bleibt dann unverändert.
        """
        benachrichtiger = self._benachrichtiger_pflicht()
        benachrichtiger.speichere_standard()
        with self._sperre:
            self._konfig_info = self._konfig_mit_benachrichtigung()
            info = self._konfig_info
        if info is not None:
            self.steuerung.setze_konfiguration_info(info)
        namen = benachrichtiger.standard_namen
        self._neues_ereignis(
            "benachrichtigung_standard",
            "Standard gespeichert: " + (", ".join(namen) if namen else "niemand"),
            {"standard": list(namen)},
        )

    def benachrichtigung_bild(self) -> BenachrichtigungsBild:
        """Bild der Benachrichtigung für die Oberfläche (nur Namen; nie blockierend)."""
        b = self._benachrichtiger
        if b is None:
            return BenachrichtigungsBild(
                aktiv=False, adressbuch_fehler=self._benachrichtigung_fehler
            )
        haengen = set(b.haengende_kanaele)
        zustellungen = b.zustellungen()
        kanaele = tuple(
            KanalBild(
                name=name,
                haengt=name in haengen,
                letzte=next((z for z in reversed(zustellungen) if z.kanal == name), None),
            )
            for name in b.kanalnamen
        )
        return BenachrichtigungsBild(
            aktiv=True,
            namen=b.adressbuch.namen,
            gewaehlt=b.empfaenger_namen,
            standard=b.standard_namen,
            kanaele=kanaele,
            zustellungen=zustellungen,
            ausstehend=b.ausstehend,
            frist_s=b.frist_s,
            speicherbar=b.adressbuch.pfad is not None and b.adressbuch.sha256 is not None,
        )

    def sende_testnachricht(self, *, warte: bool = True) -> tuple[Zustellung, ...]:
        """Sendet eine Testnachricht an die gewählten Empfänger.

        Parameters
        ----------
        warte : bool
            ``True``: höchstens ``frist_s`` plus 5 s auf die Ergebnisse warten und sie
            zurückgeben; ``False``: nur einreihen (Ergebnisse später über :meth:`zustellungen`).

        Raises
        ------
        ValueError
            Bei ausgeschalteter Benachrichtigung oder ohne gewählten Empfänger.
        """
        benachrichtiger = self._benachrichtiger_pflicht()
        nummer = benachrichtiger.melde(Anlass.TEST)
        if nummer is None:
            raise ValueError(
                "Testnachricht nicht gesendet: kein Empfänger gewählt oder Benachrichtigung beendet"
            )
        if not warte:
            return ()
        benachrichtiger.warte_leer(benachrichtiger.frist_s + 5.0)
        return tuple(z for z in benachrichtiger.zustellungen() if z.nummer == nummer)

    def zustellungen(self) -> tuple[Zustellung, ...]:
        """Die letzten Zustellergebnisse (nur lesen); leer ohne Benachrichtigung."""
        return () if self._benachrichtiger is None else self._benachrichtiger.zustellungen()

    def schliesse_benachrichtigung(self, timeout_s: float | None = None) -> int:
        """Wartet höchstens ``frist_s`` auf ausstehende Nachrichten (Sitzungsende).

        Muss beim Schließen der Oberfläche aufgerufen werden (A6-2).

        Returns
        -------
        int
            Anzahl der nicht mehr bearbeiteten Nachrichten (0 ohne Benachrichtigung).
        """
        if self._benachrichtiger is None:
            return 0
        return self._benachrichtiger.schliesse(timeout_s)

    # --- Betriebssperre Skript <-> Oberfläche (SK-2) -------------------------------------

    def _sperr_bild(self) -> SperrBild | None:
        """Sperrzustand für das Zustandsbild (fremde Sperre höchstens alle 0,5 s gelesen)."""
        sperre = self._bsperre
        if sperre is None:
            return None
        if sperre.haelt:
            stand = SperrStand(zustand=SperrZustand.EIGENE, halter=sperre.halter)
        elif not self._sperre_noetig():
            return SperrBild(
                zustand=SperrZustand.FREI.value,
                gesperrt=False,
                text="Keine Sperre nötig: Simulator, nicht die echte PSV.",
            )
        else:
            jetzt = time.monotonic()
            probe = self._bs_probe
            if probe is None or jetzt - self._bs_probe_s >= SPERRE_PRUEFTAKT_S:
                probe = sperre.pruefe()
                self._bs_probe = probe
                self._bs_probe_s = jetzt
            stand = probe
        return SperrBild(zustand=stand.zustand.value, gesperrt=stand.gesperrt, text=stand.text())

    def pruefe_psv_prozesse(self) -> ProzessStand | None:
        """Zählt die laufenden PSV-Prozesse (R-002, B3a); nur lesend, wirft nie, blockiert nie.

        Geprüft wird nur, wenn ein Prozessleser gesetzt ist und die aktuelle Betriebsart die echte
        PSV nutzt (wie die Betriebssperre); sonst ``None``. Ist die Liste nicht lesbar, steht das
        im Ergebnis (``lesbar=False``), nicht „0 Prozesse“. Der Aufruf läuft im aufrufenden Thread
        (am Messrechner ein ``tasklist``-Aufruf, höchstens 5 s) und
        hält keine Sitzungssperre.
        """
        leser = self._prozess_leser
        if leser is None or not self._sperre_pflicht(self.betriebsart):
            return None
        return pruefe_psv_prozesse(leser, self._prozessname)

    def psv_prozess_pruefung(self) -> tuple[ProzessLeser, str] | None:
        """Leser und Prozessname für eine Prüfung außerhalb des Aufrufer-Threads (R-002, #11).

        Dieselbe Bedingung wie :meth:`pruefe_psv_prozesse`: nur mit gesetztem Prozessleser und
        einer Betriebsart, die die echte PSV nutzt; sonst ``None`` (kein Prozess, keine Prüfung).
        Die Oberfläche führt die Prüfung im Hintergrundprozess aus
        (:func:`ldv_automation.psv_prozesse.pruefe_psv_job`) und übergibt das Ergebnis an
        :meth:`starte` (``psv_prozesse``). Nur lesend, hält keine Sitzungssperre.
        """
        leser = self._prozess_leser
        if leser is None or not self._sperre_pflicht(self.betriebsart):
            return None
        return leser, self._prozessname

    def _sperre_noetig(self) -> bool:
        """Prüft, ob das aktuelle Gerät die echte PSV ist und die Sperre braucht."""
        return self._bsperre is not None and self._sperre_pflicht(self.betriebsart)

    def pruefe_sperre(self) -> SperrBild | None:
        """Liest die Betriebssperre sofort neu (sonst höchstens alle 0,5 s im Zustandsbild)."""
        with self._sperre:
            self._bs_probe = None
            return self._sperr_bild()

    def _nimm_sperre(self) -> None:
        """Nimmt die Betriebssperre vor dem Verbinden (``SperreBelegt``, wenn nicht möglich)."""
        sperre = self._bsperre
        if sperre is None or not self._sperre_noetig():
            return
        try:
            sperre.halte()
        except SperreBelegt:
            with self._sperre:
                self._bs_probe = None
            raise
        with self._sperre:
            self._bs_probe = None

    def _pflege_sperre(self, art: str | None = None) -> None:
        """Hält die Sperre genau so lange, wie die Sitzung verbunden ist oder sich verbindet.

        Freigabe bei: Getrennt, gescheitertem Verbinden (Ereignis ``fehler`` bzw.
        ``befehl_verworfen`` bei offenem Verbinden) und Gerätetausch, jeweils nur ohne Verlust
        des Geräts (``GERAET_UNKLAR``/hängender Aufruf behält die Sperre: Zustand der PSV
        unklar, fail-closed). Dieser Merker überdauert Gerätetausch und Betriebsartwechsel
        (Nutzerentscheid 2026-12-24), bis an der echten PSV „gestoppt“ und „Generator aus“ gelesen
        sind; ein Simulator bestätigt das nie. Ist die Sitzung verbunden, ohne die Sperre zu halten
        (darf nicht vorkommen), wird sie nachgeholt; gelingt das nicht, wird die Verbindung
        getrennt.
        """
        sperre = self._bsperre
        if sperre is None:
            return
        stand = self.steuerung.momentaufnahme()
        verbunden = stand.verbindung is not None or stand.geraet_verloren
        # Betriebsart aus derselben Momentaufnahme: ein Tausch dazwischen mischt sonst zwei Geräte
        noetig = self._sperre_pflicht(Betriebsart(stand.betriebsart))
        belegt = verbunden and noetig
        geklaert = False
        with self._sperre:
            if noetig and stand.geraet_verloren:
                self._bs_ungeklaert = True
            elif noetig and stand.ruhe_gelesen and self._bs_ungeklaert:
                self._bs_ungeklaert = False
                geklaert = True
            ungeklaert = self._bs_ungeklaert
        if art == "geraet_getauscht" and ungeklaert:
            self._neues_ereignis(
                "sperre_ungeklaert",
                "Betriebssperre bleibt gesetzt: Gerätezustand war unklar. Sie endet erst, wenn an "
                "der PSV „gestoppt“ und „Generator aus“ gelesen sind",
                {},
            )
        elif geklaert:
            self._neues_ereignis(
                "sperre_geklaert",
                "Gerätezustand geklärt: „gestoppt“ und „Generator aus“ gelesen",
                {},
            )
        with self._sperre:
            # Das Verbinden ist entschieden, auch bei einer Simulator-Verbindung ohne Sperre.
            if self._bs_verbinden_offen and (verbunden or art in ("fehler", "befehl_verworfen")):
                self._bs_verbinden_offen = False
            if self._bs_verbinden_offen or self._bs_halten > 0:
                return
            self._bs_probe = None
        if belegt and not sperre.haelt:
            try:
                sperre.halte()
            except SperreBelegt as fehler:
                self.steuerung.trenne()
                self._neues_ereignis(
                    "sperre_verloren",
                    f"Verbindung getrennt: {fehler}",
                    {"zustand": fehler.stand.zustand.value},
                )
        elif not belegt and not ungeklaert and sperre.haelt:
            sperre.gib_frei()

    @contextlib.contextmanager
    def sperre_gehalten(self) -> Iterator[None]:
        """Hält die Betriebssperre über einen Gerätewechsel hinweg (Trennen und Neuverbinden).

        Innerhalb des Blocks gibt die Sitzung die Sperre nicht frei, auch wenn kurz keine
        Verbindung besteht (Betriebsartwechsel eines Skripts, ohne dass ein anderer Prozess
        dazwischen die Sperre nehmen kann). Am Ende gilt wieder die Regel von
        :meth:`_pflege_sperre`.
        """
        with self._sperre:
            self._bs_halten += 1
        try:
            yield
        finally:
            with self._sperre:
                self._bs_halten -= 1
            self._pflege_sperre()

    def gib_sperre_frei(self) -> bool:
        """Gibt die Betriebssperre frei (Ende von Skript oder Oberfläche).

        Ist der Gerätezustand unklar (``GERAET_UNKLAR``, Gerät verloren), wird die Sperre **nicht**
        freigegeben (fail-closed): Sie bleibt als „gehalten“ in der Sperrdatei stehen und gilt
        nach Prozessende als verwaist, bis ein Mensch sie gezielt aufhebt. Das gilt auch nach einem
        Gerätetausch, bis an der PSV „gestoppt“ und „Generator aus“ gelesen sind.

        Die Verbindung zum Gerät wird nicht getrennt; vorher :meth:`trenne` aufrufen.
        Bei aktiver Probe-Anregung wird die Sperre **nicht** freigegeben (fail-closed): erst
        :meth:`probe_stopp`.

        Returns
        -------
        bool
            ``True``, wenn die Sperre frei ist (auch ohne Sperre); ``False``, wenn sie wegen
            unklaren Gerätezustands oder aktiver Probe gehalten bleibt.
        """
        if self._bsperre is None:
            return True
        stand = self.steuerung.momentaufnahme()
        if stand.geraet_verloren or stand.probe_aktiv:
            return False
        with self._sperre:
            if self._bs_ungeklaert:
                return False
            self._bs_verbinden_offen = False
            self._bs_halten = 0
            self._bs_probe = None
        self._bsperre.gib_frei()
        return True

    def hole_ereignisse(self) -> list[SitzungsEreignis]:
        """Alle seit dem letzten Abholen eingetroffenen Ereignisse, in Reihenfolge."""
        ergebnis: list[SitzungsEreignis] = []
        while True:
            try:
                ergebnis.append(self._ereignisse.get_nowait())
            except queue.Empty:
                return ergebnis

    # --- Wächter (Plan P2, 2.5) --------------------------------------------------------

    def pruefe_waechter(self) -> float | None:
        """Prüft auf einen hängenden Geräteaufruf; meldet ihn einmal je Hänger.

        Returns
        -------
        float or None
            Dauer des Hängers in s, wenn sie ``aufruf_warnung_s`` erreicht, sonst ``None``.
        """
        dauer = self._waechter_s()
        with self._sperre:
            if dauer is None:
                self._waechter_gemeldet = False
                return None
            melden = not self._waechter_gemeldet
            self._waechter_gemeldet = True
        if melden:
            self._neues_ereignis(
                "waechter", f"PSV reagiert nicht seit {dauer:.0f} s", {"dauer_s": dauer}
            )
        return dauer

    def _waechter_takt(self) -> None:
        """Ein Takt des Wächter-Threads; Fehler werden gemeldet, der Thread läuft weiter.

        Ein anhaltender Fehler wird einmal gemeldet, bis ein Takt wieder gelingt.
        """
        try:
            self.pruefe_waechter()
        except Exception:  # Wächter darf nicht still sterben: melden und weiterlaufen
            text = traceback.format_exc()
            with self._sperre:
                if self._waechter_fehler is not None:
                    return
                self._waechter_fehler = text
            # Ist der Meldeweg selbst defekt, bleibt der Text in _waechter_fehler erhalten.
            with contextlib.suppress(Exception):
                self._neues_ereignis(
                    "waechter_fehler",
                    "Fehler im Wächter; Wächter läuft weiter",
                    {"traceback": text},
                )
        else:
            with self._sperre:
                self._waechter_fehler = None

    # --- Threads -----------------------------------------------------------------------

    def starte_threads(self, waechter_takt_s: float = 0.5) -> None:
        """Startet Geräte-Thread und Wächter-Thread."""
        self.steuerung.starte_thread()
        self._waechter_ende.clear()

        def schleife() -> None:
            while not self._waechter_ende.wait(waechter_takt_s):
                self._waechter_takt()

        self._waechter_thread = threading.Thread(target=schleife, name="ldv-waechter", daemon=True)
        self._waechter_thread.start()

    def beende_threads(self, timeout_s: float = 5.0) -> bool:
        """Beendet beide Threads; ``True``, wenn beide rechtzeitig endeten."""
        self._waechter_ende.set()
        ok = self.steuerung.beende_thread(timeout_s)
        thread = self._waechter_thread
        if thread is not None:
            thread.join(timeout_s)
            ok = ok and not thread.is_alive()
        return ok

    def verarbeite(self, max_schritte: int = 100_000) -> None:
        """Arbeitet synchron bis zur Ruhe (ohne Geräte-Thread; Tests und Selbsttest)."""
        self.steuerung.bis_ruhe(max_schritte)

    # --- Warteschlange (R-012 bis R-016, R-021) ----------------------------------------

    def einfuegen(self, position: int, eintrag: Eintrag) -> None:
        """Fügt einen wartenden Eintrag ein (``IndexError``/``ValueError`` mit Grund)."""
        self.warteschlange.einfuegen(position, eintrag)
        self._pruefe_bindungen()
        self._neues_ereignis("warteschlange", "Eintrag eingefügt", {"eintrag_id": str(eintrag.id)})

    def bearbeiten(self, eintrag_id: UUID, **aenderungen: object) -> Eintrag:
        """Ändert einen wartenden Eintrag (``KeyError``/``ValueError`` mit Grund)."""
        neu = self.warteschlange.bearbeiten(eintrag_id, **aenderungen)
        self._pruefe_bindungen()
        self._neues_ereignis("warteschlange", "Eintrag geändert", {"eintrag_id": str(eintrag_id)})
        return neu

    def entfernen(self, eintrag_id: UUID) -> Eintrag:
        """Entfernt einen wartenden Eintrag."""
        alt = self.warteschlange.entfernen(eintrag_id)
        self._pruefe_bindungen()
        self._neues_ereignis("warteschlange", "Eintrag entfernt", {"eintrag_id": str(eintrag_id)})
        return alt

    def verschieben(self, eintrag_id: UUID, neue_position: int) -> None:
        """Verschiebt einen wartenden Eintrag."""
        self.warteschlange.verschieben(eintrag_id, neue_position)
        self._pruefe_bindungen()
        self._neues_ereignis("warteschlange", "Eintrag verschoben", {"eintrag_id": str(eintrag_id)})

    def speichere_warteschlange(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        """Speichert die Definitionen (R-021); ``FileExistsError`` ohne ``ueberschreiben``."""
        speichere_warteschlange(
            self.warteschlange.eintraege(),
            pfad,
            paket_version=self._build.paket_version,
            git_hash=self._build.git_hash,
            ueberschreiben=ueberschreiben,
            jetzt=self._uhr.jetzt,
        )
        self._neues_ereignis("warteschlange_gespeichert", f"Gespeichert: {pfad}", {})

    def lade_warteschlange(self, pfad: Path) -> tuple[str, ...]:
        """Lädt eine Warteschlange und ersetzt die aktuelle (nur ohne laufenden Durchgang).

        Returns
        -------
        tuple of str
            Warnungen des Ladens (z. B. fehlende Einstellungsdatei).

        Raises
        ------
        ValueError
            Bei ungültiger Datei oder laufendem Durchgang.
        """
        self._pruefe_ruhe("Warteschlange laden")
        ergebnis = lade_warteschlange(pfad)
        self.steuerung.setze_warteschlange(Warteschlange(ergebnis.eintraege))
        self.steuerung.verwerfe_trockenlauf()  # andere Warteschlange: Freischaltung erlischt
        with self._sperre:
            self._ws_epoche += 1
        self.verwerfe_skript_freigabe("Warteschlange geladen")
        self._neues_ereignis(
            "warteschlange_geladen", f"Geladen: {pfad}", {"warnungen": list(ergebnis.warnungen)}
        )
        return ergebnis.warnungen

    # --- Einstellungen und Betriebsart -------------------------------------------------

    def setze_messdaten_wurzel(self, pfad: Path) -> None:
        """Setzt den Wurzelordner der Messdaten (nur ohne laufenden Durchgang).

        Der Ordner wird geprüft (B4, Brief 3.11): absoluter Pfad mit Laufwerk, nicht in
        Polytec- oder Programmordnern, nicht in einem Git-Repository, vorhanden und
        beschreibbar. Ändert sich der Ordner, wird das Gerät über die Fabrik neu erzeugt,
        damit es den neuen Ordner übernimmt (B5; der COM-Adapter prüft Zielpfade gegen
        ihn). Bestand eine Verbindung, wird danach wieder verbunden.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder ungeeignetem Ordner (Meldung nennt jeden Grund);
            der bisherige Ordner bleibt dann gesetzt.
        """
        self._pruefe_ruhe("Messdaten-Ordner setzen")
        probleme = self._ordner_pruefung(pfad)
        if probleme:
            raise ValueError("Messdaten-Ordner ungeeignet: " + "; ".join(probleme))
        self._uebernehme_wurzel(pfad)

    def _uebernehme_wurzel(self, pfad: Path) -> None:
        """Setzt einen bereits geprüften Ordner; baut das Gerät bei Änderung neu (B5)."""
        with self._sperre:
            geaendert = self._wurzel != pfad
            self._wurzel = pfad
            self._wurzel_probleme = ()
        self._neues_ereignis("einstellung", f"Messdaten-Wurzel: {pfad}", {"pfad": str(pfad)})
        if geaendert and self.steuerung.zustand is not DurchgangZustand.GERAET_UNKLAR:
            verbunden = self.steuerung.momentaufnahme().verbindung is not None
            with self.sperre_gehalten():  # kein Fremdzugriff zwischen Tausch und Neuverbinden
                self._tausche(self.betriebsart)
                if verbunden:
                    self._bs_verbinden_offen = True
                    self.steuerung.verbinde()

    @staticmethod
    def _zeitlimit_fehler(zeitlimit_s: object) -> str | None:
        if isinstance(zeitlimit_s, bool) or not isinstance(zeitlimit_s, int | float):
            return f"Standard-Zeitlimit muss eine Zahl sein, erhalten {zeitlimit_s!r}"
        if not ist_endliche_zahl(zeitlimit_s) or zeitlimit_s <= 0:
            return (
                f"Standard-Zeitlimit muss endlich und > 0 s sein, erhalten {wert_text(zeitlimit_s)}"
            )
        return None

    def setze_einstellungen(self, messdaten_wurzel: Path, standard_zeitlimit_s: float) -> None:
        """Übernimmt Messdaten-Ordner und Standard-Zeitlimit gemeinsam oder gar nicht (K-U5b).

        Erst werden beide Werte geprüft, dann beide gesetzt. Ist einer ungültig, ändert sich
        nichts (insbesondere wird das Gerät nicht neu erzeugt).

        Raises
        ------
        EinstellungsFehler
            Bei ungültigem Ordner und/oder Zeitlimit; Texte je Feld.
        ValueError
            Bei laufendem Durchgang.
        """
        self._pruefe_ruhe("Einstellungen übernehmen")
        probleme = self._ordner_pruefung(messdaten_wurzel)
        fehler_ordner = "Messdaten-Ordner ungeeignet: " + "; ".join(probleme) if probleme else None
        fehler_limit = self._zeitlimit_fehler(standard_zeitlimit_s)
        if fehler_ordner or fehler_limit:
            raise EinstellungsFehler(ordner=fehler_ordner, zeitlimit=fehler_limit)
        if not math.isclose(float(standard_zeitlimit_s), self.steuerung.standard_zeitlimit_s):
            self.setze_standard_zeitlimit(standard_zeitlimit_s)
        self._uebernehme_wurzel(messdaten_wurzel)

    def setze_standard_zeitlimit(self, zeitlimit_s: float) -> None:
        """Setzt das Standard-Zeitlimit in s für Messungen ohne eigenes Limit (B3).

        Nur ohne laufenden Durchgang; gilt ab dem nächsten Durchgang.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder wenn der Wert keine endliche Zahl > 0 ist.
        """
        self._pruefe_ruhe("Standard-Zeitlimit setzen")
        if isinstance(zeitlimit_s, bool) or not isinstance(zeitlimit_s, int | float):
            raise ValueError(f"Standard-Zeitlimit muss eine Zahl sein, erhalten {zeitlimit_s!r}")
        try:
            self.steuerung.setze_standard_zeitlimit(float(zeitlimit_s))
        except ValueError:
            raise ValueError(
                f"Standard-Zeitlimit muss endlich und > 0 s sein, erhalten {zeitlimit_s!r}"
            ) from None
        self._neues_ereignis(
            "einstellung",
            f"Standard-Zeitlimit: {float(zeitlimit_s):g} s",
            {"standard_zeitlimit_s": float(zeitlimit_s)},
        )

    def _voraussetzungen(self, verbindung: GeraeteInfo | None) -> tuple[Voraussetzung, ...]:
        wurzel = self._wurzel
        probleme = self._wurzel_probleme
        wurzel_ok = (
            wurzel is not None
            and not probleme
            and wurzel.is_dir()
            and os.access(wurzel, os.W_OK | os.X_OK)
        )
        return (
            Voraussetzung(
                name="verbindung",
                erfuellt=verbindung is not None,
                text="Verbindung zu PSV steht" if verbindung else "Keine Verbindung zu PSV",
            ),
            Voraussetzung(
                name="geraet_gestoppt",
                erfuellt=verbindung is not None and verbindung.zustand is GeraeteZustand.GESTOPPT,
                text="PSV beim Verbinden im Zustand gestoppt",
            ),
            Voraussetzung(
                name="meldungen_unterdrueckt",
                erfuellt=verbindung is not None and verbindung.meldungen_unterdrueckt,
                text="SuppressMessagesForAutomation ist aktiv (in PSV aktivieren)",
            ),
            Voraussetzung(
                name="messdaten_wurzel",
                erfuellt=wurzel_ok,
                text=f"Messdaten-Wurzel beschreibbar: {wurzel}"
                if wurzel_ok
                else f"Messdaten-Wurzel ungeeignet: {'; '.join(probleme)}"
                if probleme
                else f"Messdaten-Wurzel fehlt oder ist nicht beschreibbar: {wurzel}",
            ),
        )

    def _bandbreiten_probleme(self, verbindung: GeraeteInfo) -> list[str]:
        """Messungen der Warteschlange mit einer Bandbreite, die keine PSV-Stufe ist.

        Nur mit bekannter Stufenliste (``GeraeteInfo.bandbreiten_stufen_hz``); ohne Liste
        prüft das Gerät beim Setzen (fail-closed, Adapter).
        """
        stufen = verbindung.bandbreiten_stufen_hz
        if stufen is None:
            return []
        probleme: list[str] = []
        for e in self.warteschlange.eintraege():
            if not isinstance(e, Messung):
                continue
            wert = e.parameter.get("fft.bandbreite_hz")
            if wert is None:
                continue
            soll = float(wert)
            if not ist_stufe(soll, stufen):
                probleme.append(
                    f"Messung '{e.name}': Bandbreite {stufen_text([soll])} Hz ist keine "
                    f"PSV-Stufe (Stufen: {stufen_text(stufen)} Hz)"
                )
        return probleme

    def messen_voraussetzungen(self) -> tuple[Voraussetzung, ...]:
        """Voraussetzungen für ``MESSEN``, jede einzeln mit Text."""
        stand = self.steuerung.momentaufnahme()
        return self._voraussetzungen(stand.verbindung)

    # --- Trockenlauf-Bindung (Plan 6, Nutzerentscheidung zu MINOR-2) ---------------------

    @staticmethod
    def _definition(m: Messung) -> tuple[object, ...]:
        return messung_definition(m)

    def _erste_messung(self) -> Messung | None:
        return next((e for e in self.warteschlange.eintraege() if isinstance(e, Messung)), None)

    def _trockenlauf_gueltig(self, stand: AblaufStand) -> bool:
        """Freischaltung gilt nur für die unveränderte erste Messung der Warteschlange."""
        gemerkt = stand.trockenlauf_messung
        erste = self._erste_messung()
        return (
            gemerkt is not None
            and erste is not None
            and self._definition(gemerkt) == self._definition(erste)
        )

    def _pruefe_trockenlauf_bindung(self) -> None:
        """Entzieht die Freischaltung dauerhaft, sobald die erste Messung abweicht."""
        stand = self.steuerung.momentaufnahme()
        if stand.trockenlauf_messung is not None and not self._trockenlauf_gueltig(stand):
            self.steuerung.verwerfe_trockenlauf()
            self._neues_ereignis(
                "trockenlauf_verworfen",
                "Trockenlauf-Nachweis erloschen: erste Messung geändert",
                {},
            )

    # --- Skript-Freigabe (R-081, ADR-042) ------------------------------------------------

    def aktiviere_skriptbetrieb(self) -> None:
        """Markiert diese Sitzung als vom Skript bedient (Einbahnschalter, nicht umkehrbar).

        Ab dann braucht jeder Weg nach ``MESSEN`` (``setze_betriebsart`` und ``starte``) eine
        gültige Skript-Freigabe (:meth:`erteile_skript_freigabe`); ein Start in ``MESSEN`` ist nur
        mit ``quelle="skript"`` möglich. Die Oberfläche ruft das nie auf; die Skript-Hülle
        (:class:`ldv_automation.skript.SkriptSitzung`) ruft es beim Anlegen auf.
        """
        with self._sperre:
            self._skriptbetrieb = True

    def _freigabe_kennung(self) -> str:
        teile: list[object] = []
        for e in self.warteschlange.eintraege():
            if isinstance(e, Messung):
                teile.append(self._definition(e))
            else:
                teile.append(("pausenpunkt", e.id, e.text))
        return hashlib.sha256(repr(teile).encode("utf-8")).hexdigest()

    def erteile_skript_freigabe(self, freigabe: SkriptFreigabe) -> None:
        """Bindet die Freigabe des Skripts an die aktuelle Messreihe (gilt für **einen** Durchgang).

        Die Freigabe erlischt beim Start des Durchgangs (verbraucht), beim Laden und Zurücksetzen
        der Warteschlange und bei jeder Änderung der ersten Messung. Sie ersetzt nicht die
        Freischaltbedingungen: Sie werden bei :meth:`setze_betriebsart` und :meth:`starte`
        geprüft (:meth:`skript_voraussetzungen`).

        Raises
        ------
        ValueError
            Bei einem Durchgang in Arbeit, ohne Messung in der Warteschlange oder wenn
            ``freigabe`` keine :class:`SkriptFreigabe` ist.
        """
        if not isinstance(freigabe, SkriptFreigabe):
            raise ValueError("Skript-Freigabe: erwartet wird eine SkriptFreigabe")
        self._pruefe_ruhe("Skript-Freigabe erteilen")
        with self._sperre:
            erste = self._erste_messung()
            if erste is None:
                raise ValueError("Skript-Freigabe: keine Messung in der Warteschlange")
            nachweis = FreigabeNachweis(
                freigabe=freigabe,
                erste_messung=self._definition(erste),
                erste_messung_id=str(erste.id),
                messreihe_sha256=self._freigabe_kennung(),
                erteilt=self._uhr.jetzt().isoformat(),
            )
            self._freigabe_bindung = _FreigabeBindung(nachweis=nachweis, epoche=self._ws_epoche)
        self._neues_ereignis(
            "skript_freigabe_erteilt",
            "Skript-Freigabe erteilt",
            {
                "erste_messung_id": nachweis.erste_messung_id,
                "messreihe_sha256": nachweis.messreihe_sha256,
                "bemerkung": freigabe.bemerkung,
            },
        )

    def _gueltige_freigabe(self) -> FreigabeNachweis | None:
        """Die erteilte Freigabe, wenn sie noch zur Messreihe passt (sonst ``None``)."""
        with self._sperre:
            bindung = self._freigabe_bindung
            if bindung is None or bindung.epoche != self._ws_epoche:
                return None
            erste = self._erste_messung()
            if erste is None or self._definition(erste) != bindung.nachweis.erste_messung:
                return None
            return bindung.nachweis

    def verwerfe_skript_freigabe(self, grund: str = "verworfen") -> None:
        """Entzieht eine erteilte Freigabe (ohne Wirkung, wenn keine vorliegt)."""
        with self._sperre:
            bindung = self._freigabe_bindung
            self._freigabe_bindung = None
        if bindung is not None:
            self._neues_ereignis(
                "skript_freigabe_erloschen", f"Skript-Freigabe erloschen: {grund}", {}
            )

    def _pruefe_freigabe_bindung(self, grund: str) -> None:
        with self._sperre:
            offen = self._freigabe_bindung is not None
        if offen and self._gueltige_freigabe() is None:
            self.verwerfe_skript_freigabe(grund)

    def _pruefe_bindungen(self) -> None:
        """Entzieht Trockenlauf- und Skript-Freigabe, wenn die erste Messung abweicht."""
        self._pruefe_trockenlauf_bindung()
        self._pruefe_freigabe_bindung("erste Messung geändert")

    def _freigabe_lage(self, ziel: Betriebsart) -> FreigabeLage:
        """Erhebt die Freischaltbedingungen des Skriptwegs für ``ziel`` (Sitzungsseite)."""
        stand = self.steuerung.momentaufnahme()
        verbindung = stand.verbindung
        wurzel = self._wurzel
        wurzel_ok = (
            wurzel is not None
            and not self._wurzel_probleme
            and wurzel.is_dir()
            and os.access(wurzel, os.W_OK | os.X_OK)
        )
        sperre = self._bsperre
        sperre_ok = not self._sperre_pflicht(ziel) or (sperre is not None and sperre.haelt)
        nachweis = self._gueltige_freigabe()
        wartende = tuple(
            e
            for e in self.warteschlange.eintraege()
            if isinstance(e, Messung) and e.zustand is MessungZustand.WARTEND
        )
        anregung_ok, anregung_text = pruefe_anregung_reihe(
            wartende,
            freigabe=nachweis.freigabe if nachweis is not None else None,
            konfig_max_v=self.steuerung.generator_amplitude_max_v,
        )
        return FreigabeLage(
            freigabe_vorhanden=nachweis is not None,
            erste_messung_unveraendert=nachweis is not None,
            verbunden=verbindung is not None and not stand.geraet_verloren,
            gestoppt=verbindung is not None and verbindung.zustand is GeraeteZustand.GESTOPPT,
            meldungen_unterdrueckt=verbindung is not None and verbindung.meldungen_unterdrueckt,
            wurzel_ok=wurzel_ok,
            wurzel_text=(
                f"Messdaten-Wurzel beschreibbar: {wurzel}"
                if wurzel_ok
                else f"Messdaten-Wurzel ungeeignet: {'; '.join(self._wurzel_probleme)}"
                if self._wurzel_probleme
                else f"Messdaten-Wurzel fehlt oder ist nicht beschreibbar: {wurzel}"
            ),
            sperre_gehalten=sperre_ok,
            probe_aktiv=stand.probe_aktiv,
            ruhe=stand.durchgang in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET),
            anregung_gedeckt=anregung_ok,
            anregung_text=anregung_text,
        )

    def skript_voraussetzungen(self) -> tuple[Voraussetzung, ...]:
        """Freischaltbedingungen für ``MESSEN`` aus dem Skript, jede einzeln mit Text (R-081)."""
        return tuple(
            Voraussetzung(name=b.name, erfuellt=b.erfuellt, text=b.text)
            for b in pruefe_freigabe(self._freigabe_lage(Betriebsart.MESSEN))
        )

    def _pruefe_skript_messen(self) -> None:
        """Wirft :class:`FreigabeAbgelehnt`, solange eine Freischaltbedingung fehlt."""
        fehlend = fehlende_bedingungen(pruefe_freigabe(self._freigabe_lage(Betriebsart.MESSEN)))
        if fehlend:
            raise FreigabeAbgelehnt(fehlend)

    def _verbrauche_skript_freigabe(self) -> FreigabeNachweis:
        """Entnimmt die Freigabe für den Start (einmalig); ``FreigabeAbgelehnt``, wenn erloschen."""
        nachweis = self._gueltige_freigabe()
        if nachweis is None:
            raise FreigabeAbgelehnt(("Skript-Freigabe ist erloschen oder fehlt",))
        with self._sperre:
            self._freigabe_bindung = None
        return nachweis

    def zuruecksetzen(self) -> None:
        """Baut die Warteschlange aus denselben Definitionen wieder auf ``WARTEND`` auf.

        Nur in ``BEREIT``/``BEENDET``. IDs, Reihenfolge und Definitionen bleiben gleich,
        Versuchszähler beginnen wieder bei 1, Laufdaten der Anzeige werden geleert.
        Messprotokolle und Messdateien bleiben unberührt. Ein Trockenlauf-Nachweis
        bleibt erhalten, weil die Definitionen unverändert sind.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder ausstehenden Befehlen.
        """
        self._pruefe_ruhe("Zurücksetzen")
        neu: list[Eintrag] = []
        for e in self.warteschlange.eintraege():
            if isinstance(e, Messung):
                neu.append(
                    Messung(
                        name=e.name,
                        einstellungsdatei=e.einstellungsdatei,
                        parameter=dict(e.parameter),
                        zeitlimit_s=e.zeitlimit_s,
                        notiz=e.notiz,
                        dateiname=e.dateiname,
                        id=e.id,
                    )
                )
            else:
                neu.append(Pausenpunkt(text=e.text, id=e.id))
        self.steuerung.setze_warteschlange(Warteschlange(neu))
        with self._sperre:
            self._ws_epoche += 1
        self.verwerfe_skript_freigabe("Warteschlange zurückgesetzt")
        self._neues_ereignis("warteschlange_zurueckgesetzt", "Warteschlange zurückgesetzt", {})

    def _pruefe_ruhe(self, taetigkeit: str) -> None:
        z = self.steuerung.zustand
        if z not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET):
            raise ValueError(f"{taetigkeit} ist im Zustand {z.value} nicht möglich")

    def _tausche(self, betriebsart: Betriebsart) -> None:
        fabrik = self._fabrik
        self.steuerung.tausche_geraet(lambda: fabrik(betriebsart), betriebsart.value)

    def setze_betriebsart(self, neu: Betriebsart) -> None:
        """Wechselt die Betriebsart; das Gerät wird getrennt und neu erzeugt.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder, für ``MESSEN``, bei nicht erfüllten
            Voraussetzungen (Meldung nennt jede fehlende einzeln); ``SperreBelegt``
            (Unterklasse), wenn die neue Betriebsart die echte PSV braucht und die Betriebssperre
            von einem anderen Prozess gehalten wird, verwaist oder nicht prüfbar ist.
        """
        if self.steuerung.zustand is not DurchgangZustand.GERAET_UNKLAR:
            self._pruefe_ruhe("Betriebsart wechseln")
        if neu is Betriebsart.MESSEN:
            if self._skriptbetrieb:
                self._pruefe_skript_messen()  # Skriptweg: Freigabe plus Bedingungen (R-081)
            else:
                fehlend = [v.text for v in self.messen_voraussetzungen() if not v.erfuellt]
                if fehlend:
                    raise ValueError("MESSEN nicht freigeschaltet: " + "; ".join(fehlend))
        sperre = self._bsperre
        if sperre is not None and self._sperre_pflicht(neu) and not sperre.haelt:
            stand = (
                sperre.pruefe()
            )  # Wechsel zur echten PSV: abgelehnt, solange die Sperre belegt ist
            if stand.gesperrt:
                raise SperreBelegt(stand)
        self._tausche(neu)

    # --- Befehle -----------------------------------------------------------------------

    def verbinde(self) -> None:
        """Verbindet mit dem Gerät; ein nach ``GERAET_UNKLAR`` verlorenes wird neu erzeugt.

        Mit Betriebssperre (SK-2) wird sie vorher genommen.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang; :class:`ldv_automation.sperre.SperreBelegt` (Unterklasse),
            wenn ein Skript bzw. die Oberfläche das Gerät hält, die Sperre verwaist oder nicht
            prüfbar ist.
        """
        self._pruefe_ruhe("Verbinden")
        with self._sperre:
            self._bs_verbinden_offen = True  # vor dem Nehmen: jeder Fehlerpfad setzt es zurück
        try:
            self._nimm_sperre()  # SperreBelegt (ValueError): Skript bzw. Oberfläche hält das Gerät
            if self.steuerung.momentaufnahme().geraet_verloren:
                # Nach GERAET_UNKLAR gilt das Gerät als verloren: neu erzeugen (Vertrag).
                self._tausche(self.betriebsart)
            self.steuerung.verbinde()
        except BaseException:
            with self._sperre:
                self._bs_verbinden_offen = False
            self._pflege_sperre()
            raise

    def trenne(self) -> None:
        """Trennt die Verbindung (auch in ``GERAET_UNKLAR``)."""
        if self.steuerung.zustand is not DurchgangZustand.GERAET_UNKLAR:
            self._pruefe_ruhe("Trennen")
        self.steuerung.trenne()

    def setze_geraete_einstellungen(self, soll: Mapping[str, object]) -> int:
        """Befehl: PSV-Einstellungen setzen, zurücklesen und vergleichen (R-090, nur FFT).

        Nur ohne laufenden Durchgang und mit Verbindung; die weiteren Bedingungen (Gerät
        ``GESTOPPT``, gültige Schlüssel und Werte) prüft die Steuerung im Geräte-Thread.
        Das Ergebnis steht danach in :meth:`einstellungs_ergebnis` (Ereignis ``einstellungen``).
        (``setze_einstellungen`` heißt in dieser Klasse schon die Ordner-Einstellung.)

        Returns
        -------
        int
            Nummer der Anfrage.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder ohne Verbindung.
        """
        self._pruefe_ruhe("Einstellungen setzen")
        if not self.zustandsbild().verbunden:
            raise ValueError("Einstellungen setzen: nicht mit dem Gerät verbunden")
        return self.steuerung.setze_einstellungen(soll)

    def einstellungs_ergebnis(self) -> EinstellungsErgebnis | None:
        """Ergebnis der letzten Anfrage :meth:`setze_geraete_einstellungen` (``None``: keine)."""
        return self.steuerung.momentaufnahme().einstellungen_ergebnis

    # --- Probe-Anregung (PL-090 M9, R-092, ADR-035) -----------------------------------------

    def _probe_sperre_gehalten(self) -> bool:
        """Betriebssperre für die Anregung: gehalten, bzw. für den Simulator nicht nötig."""
        if not self._sperre_pflicht(self.betriebsart):  # Simulator: kein Wettbewerb um die PSV
            return True
        sperre = self._bsperre
        return sperre is not None and sperre.haelt

    def setze_probe_messpunkt(self, nummer: int | None) -> None:
        """Wählt den Messpunkt der Probe (nur Auswahl der Software, kein Gerätezugriff).

        Raises
        ------
        ValueError
            Siehe :meth:`Steuerung.setze_probe_messpunkt`.
        """
        self.steuerung.setze_probe_messpunkt(nummer)

    def probe_moeglich(self) -> ProbeMoeglich:
        """Ausgrau-Bedingungen der Probe (Button): ``moeglich`` und alle Gründe."""
        return self.steuerung.probe_moeglich()

    def probe_start(self, auftrag: AnregungsAuftrag, *, amplitude_max_v: float | None) -> int:
        """Befehl: Probe-Anregung starten (nur über die Zustandsmaschine, alle Sperren).

        Ob der Start gesperrt ist (Amplitudengrenze, Betriebssperre, Messpunkt,
        Einstellungen), steht danach in :attr:`Zustandsbild.probe` (Phase ``gesperrt``,
        ``code``, ``meldung``); es geschieht dann nichts am Gerät. Laser und Messpunkt stellt der
        Nutzer in PSV selbst ein; die Software setzt und prüft sie nicht (S-41).

        Parameters
        ----------
        auftrag : AnregungsAuftrag
            Sollwerte der Probe.
        amplitude_max_v : float or None
            Pflichteingabe des Nutzers in V, > 0 und höchstens 10 V, ohne Standardwert (S-40).
            ``None`` oder ungültig: gesperrt. Eine Grenze der Konfiguration gilt zusätzlich.

        Returns
        -------
        int
            Nummer des Befehls (abgeschlossen bei ``probe_befehle_fertig >= Nummer``).

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder ohne Verbindung.
        """
        self._pruefe_ruhe("Probe-Anregung")
        if not self.zustandsbild().verbunden:
            raise ValueError("Probe-Anregung: nicht mit dem Gerät verbunden")
        return self.steuerung.probe_start(auftrag, amplitude_max_v=amplitude_max_v)

    def probe_stopp(self) -> int:
        """Befehl: Probe-Anregung stoppen (Stoppweg; ohne Anregung ohne Wirkung).

        Wirkt in jedem Zustand (auch ``GERAET_UNKLAR``), damit der Stopp nie am Zustand scheitert.

        Returns
        -------
        int
            Nummer des Befehls.
        """
        return self.steuerung.probe_stopp()

    def probe_status(self) -> ProbeStatus:
        """Aktueller Status der Probe-Anregung."""
        return self.steuerung.momentaufnahme().probe

    # --- Zurücklesen, .set laden und speichern, Dialogstatus (PL-090b, M4b) -----------------

    def _pruefe_einstellungsbefehl(self, taetigkeit: str) -> None:
        self._pruefe_ruhe(taetigkeit)
        if not self.zustandsbild().verbunden:
            raise ValueError(f"{taetigkeit}: nicht mit dem Gerät verbunden")

    def lies_geraete_einstellungen(self) -> int:
        """Befehl: Gesamtstand der PSV-Einstellungen lesen, ohne zu schreiben (R-090).

        Läuft im Geräte-Thread; das Ergebnis steht danach in :meth:`einstellungs_lesung`
        (Ereignis ``einstellungslesung``, gleiche Anfragenummer). Lesen ist bei eigener Messung
        abgelehnt (dann nur ``ok = False`` in der Lesung), bei fremder Messung erlaubt.

        Returns
        -------
        int
            Nummer der Anfrage.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang oder ohne Verbindung.
        """
        self._pruefe_einstellungsbefehl("Einstellungen lesen")
        return self.steuerung.lies_einstellungen()

    def lade_set_datei(self, pfad: Path) -> int:
        """Befehl: ``.set`` in PSV laden und den Stand zurücklesen (R-090).

        Die Lademaske ersetzt in PSV auch Messpunkte und 3D-Abgleich (siehe die Meldung der
        Lesung). Geladen wird nur im Gerätezustand ``GESTOPPT`` (Prüfung im Geräte-Thread,
        fail-closed); ob ein Laden gelang, steht in :meth:`einstellungs_lesung`.

        Returns
        -------
        int
            Nummer der Anfrage.

        Raises
        ------
        ValueError
            Bei laufendem Durchgang, ohne Verbindung, leerem Pfad, Endung ungleich ``.set`` oder
            fehlender Datei.
        """
        self._pruefe_einstellungsbefehl(".set laden")
        text = str(pfad)
        if not text or text == ".":
            raise ValueError(".set laden: kein Pfad angegeben")
        if not text.lower().endswith(".set"):
            raise ValueError(f".set laden: Endung .set erwartet: {text}")
        if not os.path.isfile(text):
            raise ValueError(f".set laden: Datei existiert nicht: {text}")
        return self.steuerung.lade_set(text)

    def speichere_set_datei(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        """PSV-Stand als ``.set`` speichern; wartet auf das Gerät (Variante A, PL-090b).

        Nur unter dem Messdaten-Wurzelordner (Richtlinie S9), nie überschreibend. Das Speichern
        läuft im Geräte-Thread; hier wird höchstens ``aufruf_grenze_s`` der Steuerung gewartet
        (die Oberfläche blockiert so lange). Ohne laufenden Geräte-Thread (Tests) wird
        synchron verarbeitet.

        Parameters
        ----------
        pfad : pathlib.Path
            Zieldatei (``.set``, absolut, unter der Messdaten-Wurzel, noch nicht vorhanden).
        ueberschreiben : bool
            Nur ``False`` ist zulässig (Nachweisdateien werden nie überschrieben).

        Raises
        ------
        ValueError
            Bei ``ueberschreiben=True``, laufendem Durchgang, ohne Verbindung, ungültigem oder
            vorhandenem Pfad, Pfad außerhalb der Messdaten-Wurzel, nicht gestopptem Gerät,
            Gerätefehler und bei Zeitüberschreitung des Wartens. Nach einer Zeitüberschreitung
            kann der Befehl noch laufen: die Datei prüfen, nicht blind wiederholen. Hat der Befehl
            das Gerät erreicht, ist es ein :class:`SpeichernAmGeraetGescheitert`.
        """
        if ueberschreiben:
            raise ValueError(
                "Überschreiben nicht unterstützt (Nachweisdateien werden nie überschrieben)"
            )
        self._pruefe_einstellungsbefehl("Speichern")
        text = str(pfad)
        if not text or text == ".":
            raise ValueError("Speichern: kein Pfad angegeben")
        if not text.lower().endswith(".set"):
            raise ValueError(f"Speichern: Endung .set erwartet: {text}")
        if os.path.exists(text):
            raise ValueError(f"Speichern: Datei existiert bereits (nie überschreiben): {text}")
        wurzel = self._wurzel
        if wurzel is None:
            raise ValueError("Speichern: kein Messdaten-Wurzelordner gesetzt")
        if not pfad_unter(text, str(wurzel)):
            raise ValueError(
                f"Speichern: Pfad liegt nicht unter dem Messdaten-Wurzelordner ({wurzel}): {text}"
            )
        ergebnis = self.steuerung.speichere_set(text)
        if not self.steuerung.thread_laeuft:
            self.verarbeite()
        frist_s = self.steuerung.aufruf_grenze_s
        try:
            ergebnis.result(timeout=frist_s)
        except concurrent.futures.TimeoutError:
            if ergebnis.cancel():
                raise ValueError(
                    f"Speichern: keine Antwort des Geräte-Threads innerhalb {frist_s:g} s, "
                    "nichts gespeichert"
                ) from None
            raise SpeichernAmGeraetGescheitert(
                f"Speichern: keine Antwort des Geräts innerhalb {frist_s:g} s; der Befehl kann "
                "noch laufen. Datei prüfen, nicht blind wiederholen"
            ) from None

    def einstellungs_lesung(self) -> EinstellungsLesung | None:
        """Letzte Lesung (:meth:`lies_geraete_einstellungen`, :meth:`lade_set_datei`)."""
        return self.steuerung.momentaufnahme().einstellungen_lesung

    def psv_einstellungsdialog_offen(self) -> bool | None:
        """Stand des PSV-Einstellungsdialogs nach dem **letzten Zugriff** (nicht live).

        ``True``: der letzte Schreib-, Lade- oder Speicherversuch scheiterte an gesperrten
        Einstellungen. ``False``: der letzte Schreib-, Lade- oder Speicherzugriff gelang; ein
        erfolgreiches Lesen ändert den Wert nicht (Nutzerentscheid 2026-12-09).
        ``None``: unbekannt (nach Verbinden, Trennen, Gerätewechsel oder Verlust des Geräts).
        Eine abfragbare COM-Eigenschaft für „Dialog offen“ ist nicht belegt (am Messrechner
        zu prüfen); „Aus PSV zurücklesen“ erneuert den Wert, wirkt aber nur, wenn Lesen bei
        offenem Dialog scheitert.
        """
        return self.steuerung.momentaufnahme().psv_dialog_offen

    def starte(
        self,
        name: str,
        *,
        messen_bestaetigt: bool = False,
        erwartete_betriebsart: Betriebsart | None = None,
        erwartete_kennung: str | None = None,
        quelle: str = QUELLE_OBERFLAECHE,
        skript: Mapping[str, object] | None = None,
        bei_fehler_ueberspringen: bool = False,
        psv_prozesse: ProzessStand | _NichtUebergeben | None = NICHT_UEBERGEBEN,
        amplitudengrenze_v: float | None = None,
    ) -> None:
        """Startet einen Durchgang, auch direkt aus ``BEENDET`` (B7).

        Aus ``BEENDET`` wird der alte Durchgang zuerst quittiert; Quittieren und Start gehen
        unmittelbar nacheinander an den Geräte-Thread, ohne Warten in der Oberfläche.

        Parameters
        ----------
        name : str
            Durchgangsname (gültiges Unicode, sonst ``ValueError`` vor jeder Wirkung).
        messen_bestaetigt : bool
            In ``MESSEN`` Pflicht: ausdrückliche Bestätigung des Durchgangs (Dialog).
        erwartete_betriebsart : Betriebsart or None
            Schnappschuss der Oberfläche (Klick auf „Start“): Weicht die aktuelle
            Betriebsart ab, wird nicht gestartet.
        erwartete_kennung : str or None
            :attr:`Zustandsbild.warteschlangen_kennung` des Schnappschusses: Weicht die
            aktuelle Warteschlange (Definitionen, Zustände, Messdaten-Ordner) ab, wird nicht
            gestartet.
        quelle : str
            ``"oberflaeche"`` (Standard) oder ``"skript"``; erscheint im Ereignis
            ``durchgang_start`` und in jedem Messprotokoll (Schema 3, R-080).
        skript : mapping or None
            Bei ``quelle == "skript"`` Pflicht: ``pfad``, ``sha256``, ``grund`` der Skriptdatei;
            sonst ``None``.
        bei_fehler_ueberspringen : bool
            Haken „bei Fehler überspringen“ (R-019, Standard ``False``): Ohne Haken hält der
            Durchgang nach einem Fehler an und fragt; mit Haken wird eine fehlerhafte Messung
            übersprungen und die nächste startet. ``GERAET_UNKLAR``, Gerätehänger und
            Verweigerungen/Abweichungen halten immer an. Gilt für diesen Durchgang und steht im
            Messprotokoll (``fehlerstrategie``).
        psv_prozesse : ProzessStand or None
            Ergebnis einer bereits (im Hintergrund) ausgeführten Prozessprüfung (R-002, #11):
            Es wird übernommen (Warnung, Ereignis, Messprotokoll), die Liste wird **nicht**
            erneut gelesen. ``None``: nicht geprüft. Ohne Angabe (Standard, Skript) prüft die
            Sitzung selbst im aufrufenden Thread wie bisher.
        amplitudengrenze_v : float or None
            Amplitudengrenze aus dem Startdialog in V, nur in ``MESSEN`` über die Oberfläche
            (das Skript nennt sie in :class:`SkriptFreigabe`). Pflicht, sobald der Generator einer
            wartenden Messung bekannt aktiv ist; ``None`` heißt „keine Anregung vorgesehen“, dann
            verweigert die Prüfung vor dem Scan einen aktiven Generator. ``|Amplitude| + |Offset|``
            wird vor jedem Scan zurückgelesen und gegen das Minimum aus dieser Angabe und der
            Konfiguration geprüft.

        Raises
        ------
        ValueError
            Wenn der Durchgang nicht ``BEREIT`` oder ``BEENDET`` ist, keine Verbindung
            besteht, kein geeigneter Messdaten-Ordner gesetzt ist, die Betriebsart
            ``NUR_LESEN`` ist, der Schnappschuss nicht mehr stimmt oder in ``MESSEN`` die
            Bestätigung bzw. eine Voraussetzung fehlt, keine Messung wartet, oder wenn
            ``quelle``/``skript`` nicht zusammenpassen.
        """
        pruefe_unicode(name, "Start nicht möglich: Durchgangsname")
        if quelle not in (QUELLE_OBERFLAECHE, QUELLE_SKRIPT):
            raise ValueError(f"Start nicht möglich: unbekannte Quelle {quelle!r}")
        if (quelle == QUELLE_SKRIPT) != (skript is not None):
            raise ValueError("Start nicht möglich: Skriptangaben gehören genau zur Quelle 'skript'")
        with self._sperre:
            stand = self.steuerung.momentaufnahme()
            if stand.durchgang not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET):
                raise ValueError(
                    f"Start nur im Zustand bereit oder beendet (aktuell {stand.durchgang.value})"
                )
            art = self.betriebsart
            if erwartete_betriebsart is not None and art is not erwartete_betriebsart:
                raise ValueError(
                    f"Start verworfen: Betriebsart ist {art.value}, bestätigt war "
                    f"{erwartete_betriebsart.value}"
                )
            if erwartete_kennung is not None and erwartete_kennung != self._kennung(
                self.warteschlange.eintraege(), art
            ):
                raise ValueError(
                    "Start verworfen: Warteschlange oder Messdaten-Ordner hat sich seit der "
                    "Bestätigung geändert"
                )
        if stand.verbindung is None:
            raise ValueError("Start nicht möglich: keine Verbindung zum Gerät")
        stufen_probleme = self._bandbreiten_probleme(stand.verbindung)
        if stufen_probleme:
            raise ValueError("Start nicht möglich: " + "; ".join(stufen_probleme))
        if self._wurzel is None:
            raise ValueError("Start nicht möglich: keine Messdaten-Wurzel gesetzt")
        if self._wurzel_probleme:
            raise ValueError(
                "Start nicht möglich: Messdaten-Ordner ungeeignet: "
                + "; ".join(self._wurzel_probleme)
            )
        if art is Betriebsart.NUR_LESEN:
            raise ValueError("In der Betriebsart NUR_LESEN ist kein Durchgang möglich")
        skript_messen = art is Betriebsart.MESSEN and (
            self._skriptbetrieb or quelle == QUELLE_SKRIPT
        )
        if art is Betriebsart.MESSEN:
            if not messen_bestaetigt:
                raise ValueError("MESSEN: Durchgang muss ausdrücklich bestätigt werden")
            if skript_messen:
                if quelle != QUELLE_SKRIPT:
                    raise ValueError("MESSEN im Skriptbetrieb nur mit quelle='skript'")
                self._pruefe_skript_messen()  # Freigabe und alle Bedingungen (R-081, ADR-042)
            else:
                fehlend = [v.text for v in self.messen_voraussetzungen() if not v.erfuellt]
                if fehlend:
                    raise ValueError("MESSEN nicht freigeschaltet: " + "; ".join(fehlend))
        if not any(
            isinstance(e, Messung) and e.zustand is MessungZustand.WARTEND
            for e in self.warteschlange.eintraege()
        ):
            raise ValueError("Start nicht möglich: keine wartende Messung")
        vorschau = self.zustandsbild().start_vorschau
        freigabe: OberflaechenFreigabe | None = None
        if amplitudengrenze_v is not None:
            if art is not Betriebsart.MESSEN or skript_messen:
                raise ValueError(
                    "Start nicht möglich: amplitudengrenze_v gilt nur für MESSEN über die "
                    "Oberfläche"
                )
            freigabe = OberflaechenFreigabe(anregung_amplitude_max_v=amplitudengrenze_v)
        if art is Betriebsart.MESSEN and not skript_messen:
            problem = start_anregung_problem(
                vorschau, amplitudengrenze_v, self.steuerung.generator_amplitude_max_v
            )
            if problem is not None:
                raise ValueError(f"Start nicht möglich: {problem}")
        startangaben = tuple(_startangabe(v) for v in vorschau)
        # R-002: nur Warnung, der Start bleibt möglich; ein übergebenes Ergebnis wird übernommen
        prozesse = (
            self.pruefe_psv_prozesse()
            if isinstance(psv_prozesse, _NichtUebergeben)
            else psv_prozesse
        )
        warnung = prozesse.warntext() if prozesse is not None else None
        with self._sperre:
            self._prozess_warnung = warnung
        if prozesse is not None and warnung is not None:
            self._neues_ereignis(
                "psv_prozesse_warnung", warnung, {"psv_prozesse": prozesse.protokoll()}
            )
        nachweis = self._verbrauche_skript_freigabe() if skript_messen else None
        if stand.durchgang is DurchgangZustand.BEENDET:
            self.steuerung.quittiere()
        self.steuerung.starte(
            DurchgangsAuftrag(
                name=name,
                messdaten_wurzel=self._wurzel,
                betriebsart=art.value,
                trockenlauf=art is Betriebsart.TROCKENLAUF,
                messfreigabe=art in (Betriebsart.SIMULATOR, Betriebsart.MESSEN),
                messen_bestaetigt=art is Betriebsart.MESSEN and messen_bestaetigt,
                startangaben=startangaben,
                quelle=quelle,
                skript=dict(skript) if skript is not None else None,
                bei_fehler_ueberspringen=bei_fehler_ueberspringen,
                psv_prozesse=prozesse.protokoll() if prozesse is not None else None,
                skript_freigabe=nachweis,
                oberflaechen_freigabe=freigabe,
            )
        )

    def _erwarte(self, befehl: str, *zustaende: DurchgangZustand) -> None:
        z = self.steuerung.zustand
        if z not in zustaende:
            raise ValueError(f"'{befehl}' ist im Zustand {z.value} nicht möglich")

    def pausiere(self) -> None:
        """Pause nach der laufenden Messung (R-018)."""
        self._erwarte("Pause", DurchgangZustand.LAEUFT)
        self.steuerung.pausiere()

    def setze_fort(self) -> None:
        """Setzt einen pausierten Durchgang fort."""
        self._erwarte("Fortsetzen", DurchgangZustand.PAUSIERT)
        self.steuerung.setze_fort()

    def brich_ab(self) -> None:
        """Bricht den Durchgang ab (laufende eigene Messung wird gestoppt)."""
        self._erwarte(
            "Abbrechen",
            DurchgangZustand.LAEUFT,
            DurchgangZustand.PAUSE_ANGEFORDERT,
            DurchgangZustand.PAUSIERT,
            DurchgangZustand.WARTET_AUF_BESTAETIGUNG,
            DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG,
        )
        self.steuerung.brich_ab()

    def bestaetige(self) -> None:
        """Bestätigt den erreichten Pausenpunkt (R-017)."""
        self._erwarte("Bestätigen", DurchgangZustand.WARTET_AUF_BESTAETIGUNG)
        self.steuerung.bestaetige()

    def entscheide(self, entscheidung: Fehlerentscheidung) -> None:
        """Fehlerentscheidung: Wiederholen, Überspringen oder Abbrechen (R-019)."""
        self._erwarte("Fehlerentscheidung", DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG)
        self.steuerung.entscheide(entscheidung)

    def quittiere(self) -> None:
        """Quittiert einen beendeten Durchgang (``BEENDET -> BEREIT``)."""
        self._erwarte("Quittieren", DurchgangZustand.BEENDET)
        self.steuerung.quittiere()
