"""Abstrakte Geräteschnittstelle des Vibrometers (Protocol, Datentypen, Fehler).

Diese Datei ist die feste Grenze zwischen Ablaufsteuerung (U2), Simulator (U2) und
COM-Adapter (U3). Sie importiert nur aus ``domaene``. Gleitkommawerte sind ``float``
(float64, Konvention: Wandlung an der Adaptergrenze), Zeiten in s, Frequenzen in Hz,
Spannungen in V.

Vertrag der Aufrufe
-------------------
* Alle Methoden werden aus **einem** Geräte-Thread aufgerufen (STA, Plan P2 2.5), mit
  einer Ausnahme: :meth:`Messgeraet.haengender_aufruf_seit_s` darf vom Wächter-Thread
  kommen und muss thread-sicher sein.
* Fehler des Geräts werden als :class:`GeraeteFehler` (bzw. Unterklasse) gemeldet, nie als
  rohe COM-Ausnahme. Ein stiller Ersatzwert ist unzulässig.
* Indizes sind 0-basiert; die Umrechnung auf Polytec-Indizes geschieht im Adapter.
* Alle Pfade sind Text (``str``) in der Schreibweise des Messrechners.
* **Betriebsart:** Ein Gerät (Simulator wie Adapter) erhält die Betriebsart bei der
  Konstruktion und setzt sie selbst durch: In der Betriebsart verbotene Aufrufe lösen
  :class:`VerweigertFehler` aus. Umschalten der Betriebsart heißt: Die Sitzung trennt und
  konstruiert das Gerät neu. Die Steuerung ruft zusätzlich keine in der Betriebsart
  verbotenen Methoden auf.
* **Stoppen:** :meth:`Messgeraet.stoppe` sendet nur ``Stop`` und kehrt sofort zurück. Das
  Warten bis ``GESTOPPT`` (Frist ``stop_frist_s``) erledigt die Steuerung per Polling von
  :meth:`Messgeraet.zustand` mit injizierbarer Uhr; wird die Frist überschritten, wechselt
  sie nach ``GERAET_UNKLAR``. :class:`ZeitlimitFehler` steht nur für hängende
  COM-Aufrufe, nicht für ein wirkungsloses ``Stop``.
* **Hängender Aufruf:** :meth:`Messgeraet.trenne` ist bei einem hängenden Aufruf nicht
  garantiert ausführbar (es gibt nur einen Geräte-Thread). In ``GERAET_UNKLAR`` gilt das
  Gerät als verloren; die Behandlung liegt in U2.

Offene Punkte für U2/U3
-----------------------
* Ob ``ScanEx`` ohne ``AsynchronousScanEvent`` bis zum Scanende blockiert, ist unbestätigt
  (Montag). Der Vertrag von :meth:`Messgeraet.starte_scan` deckt beides: Er kehrt zurück,
  wenn der Aufruf zurückkehrt; die Steuerung prüft danach ``zustand()``. Blockiert er, ist
  währenddessen kein ``stoppe`` möglich; der Wächter meldet den Hänger.
* Die Lademaske für ``Settings.Load`` ist Konfiguration des Adapters; sie wird über
  ``GeraeteInfo.lademaske`` an die Steuerung gemeldet (für das Messprotokoll).
* Die Vorprüfung (M1) und der Soll/Ist-Vergleich (M5) liegen in der Steuerung; der
  Vergleich selbst steht in ``ParameterSpec.stimmt_ueberein``.

Anregung (PL-090 M8, ADR-035)
-----------------------------
Die Anregung (Generator, ``GeneratorsOn``, ``Start(Continuous)``) ist ein eigenes Protocol
(:class:`Anregungssteuerung`) neben :class:`Messgeraet`; Simulator und COM-Adapter erfüllen
beide. Das Gerät führt ein **Anregungsfenster** (Phasen VORBEREITET und AUSGABE, siehe
:mod:`ldv_automation.geraet.com.richtlinie`); die Zustandsmaschine und der Stoppweg liegen in
:mod:`ldv_automation.ablauf.anregung`. Ohne Amplitudengrenze öffnet sich kein Fenster.

Abgleichstatus (R-003a/b, Plan P-R003)
--------------------------------------
Das Lesen des Abgleichs ist bewusst ein **eigenes** Protocol (:class:`Abgleichsleser`) neben
:class:`Messgeraet`: Simulator und COM-Adapter erfüllen beide, die Steuerung prüft per
``isinstance``; ein Gerät ohne Leser (Test-Fakes) gilt als „nicht lesbar“. Der Aufruf ist
rein lesend, läuft im Geräte-Thread, und liefert Längen in m und Winkel in rad (Einheiten
laut Polytec-Dokumentation, **am Gerät unbestätigt**). Nicht lesbare Einzelwerte stehen als
``None`` mit Grund in ``nicht_lesbar`` und führen nicht zu einer Ausnahme.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, TypeAlias, runtime_checkable

from ldv_automation.domaene.einstellungen import GeraeteStufen
from ldv_automation.domaene.parameter import ParameterWert

EinstellungsWert: TypeAlias = bool | int | float | str | None
"""Wert in einem :class:`EinstellungsStand` (JSON-fähig)."""


# --- Fehler ------------------------------------------------------------------------------


class GeraeteFehler(Exception):  # noqa: N818  (Name laut freigegebenem Plan P2)
    """Basisklasse aller Fehler der Geräteschnittstelle.

    Parameters
    ----------
    text : str
        Beschreibung (Meldungstext des Geräts, falls vorhanden).
    methode : str or None
        Name der fehlgeschlagenen Geräteoperation.
    argumente : tuple
        Argumente des Aufrufs (für das Protokoll).
    hresult : int or None
        COM-HRESULT, falls vorhanden.
    excepinfo : str or None
        Text aus ``excepinfo`` der COM-Ausnahme, falls vorhanden.
    """

    def __init__(
        self,
        text: str,
        *,
        methode: str | None = None,
        argumente: tuple[object, ...] = (),
        hresult: int | None = None,
        excepinfo: str | None = None,
    ) -> None:
        super().__init__(text)
        self.text = text
        self.methode = methode
        self.argumente = argumente
        self.hresult = hresult
        self.excepinfo = excepinfo

    vor_start: bool = False
    """``True`` nur, wenn ``ScanEx`` bzw. ``Start`` nachweislich **nicht** aufgerufen wurde.

    Bei ``False`` kann der Scan trotz des Fehlers angenommen sein und noch anlaufen."""


class ZeitlimitFehler(GeraeteFehler):
    """Ein Geräteaufruf hat seine Frist überschritten (hängender COM-Aufruf, Wächter).

    Nicht dafür gedacht: ein ``Stop``, das nicht greift. Das erkennt die Steuerung selbst
    per Polling von ``zustand()`` (``GERAET_UNKLAR``).
    """

    zurueckgekehrt: bool = False
    """``True`` nur, wenn der Aufruf nachweislich zurückkehrte und nur zu lange dauerte.

    Dann ist einmal Stop und Abschalten zulässig (Nutzerentscheid 2026-12-24); Vorgabe ``False``
    (echter Hänger, Gerät nicht mehr ansprechen)."""


class GeraetNichtBereitFehler(GeraeteFehler):
    """Das Gerät ist nicht bereit: ``zustand() != GESTOPPT`` (z. B. fremde Messung)."""


TEXT_EINSTELLUNGEN_GESPERRT = "Einstellungen der Datenerfassung sind gesperrt"
"""Belegte Wendung der PSV-Fehlermeldung bei gesperrten Einstellungen.

Quelle: Messrechnerprotokolle 2026-11-23 (T6_Linien) und Ablaufplan 2026-12-03: „Die Einstellungen
der Datenerfassung sind gesperrt und können nicht verändert werden.“ (deutsche PSV-Oberfläche;
bei anderer Sprache ist der Text am Messrechner zu prüfen)."""


def ist_einstellungen_gesperrt_text(text: str | None) -> bool:
    """Prüft, ob ``text`` die belegte Wendung :data:`TEXT_EINSTELLUNGEN_GESPERRT` enthält."""
    return text is not None and TEXT_EINSTELLUNGEN_GESPERRT.casefold() in text.casefold()


class EinstellungenGesperrtFehler(GeraetNichtBereitFehler):
    """PSV sperrt die Einstellungen (z. B. offener Einstellungsdialog, Messung läuft).

    Unterklasse von :class:`GeraetNichtBereitFehler`, damit bestehende ``except``-Zweige weiter
    greifen. Der Adapter wirft sie, wenn der COM-Fehlertext die belegte Wendung
    :data:`TEXT_EINSTELLUNGEN_GESPERRT` enthält; der Simulator bei :attr:`dialog_offen`.
    """


class VerweigertFehler(GeraeteFehler):
    """Die Operation ist verboten (Default deny, fehlende Messfreigabe, Betriebsart)."""


class AbweichungFehler(GeraeteFehler):
    """Zurückgelesener Wert weicht vom Sollwert ab.

    Parameters
    ----------
    schluessel : str
        Parameterschlüssel.
    soll, ist : int or float or str
        Sollwert und zurückgelesener Wert.
    """

    def __init__(self, schluessel: str, soll: ParameterWert, ist: ParameterWert) -> None:
        super().__init__(f"Parameter '{schluessel}': Soll {soll!r}, Ist {ist!r}")
        self.schluessel = schluessel
        self.soll = soll
        self.ist = ist


class EinstellungsFehler(GeraeteFehler):
    """Mindestens ein Feld einer Einstellungsoperation ist gescheitert (Fehler je Feld).

    :meth:`Messgeraet.setze_parameter` bzw. :meth:`Messgeraet.lies_parameter` bearbeiten alle
    Felder, auch wenn einzelne scheitern (z. B. ``InputRange`` am Vibrometerkanal), und melden
    die Fehler gesammelt. ``methode``, ``argumente``, ``hresult`` und ``excepinfo`` stammen vom
    ersten gescheiterten Feld.

    Parameters
    ----------
    felder : mapping
        Schlüssel → Fehlertext, in der Reihenfolge der Bearbeitung.
    gesetzt : iterable of str
        Schlüssel, die erfolgreich geschrieben wurden (nur Schreiben).
    werte : mapping
        Erfolgreich gelesene Werte (nur Lesen).
    """

    def __init__(
        self,
        felder: Mapping[str, str],
        *,
        gesetzt: Iterable[str] = (),
        werte: Mapping[str, ParameterWert] | None = None,
        methode: str | None = None,
        argumente: tuple[object, ...] = (),
        hresult: int | None = None,
        excepinfo: str | None = None,
    ) -> None:
        text = "; ".join(f"{k}: {t}" for k, t in felder.items())
        super().__init__(
            text, methode=methode, argumente=argumente, hresult=hresult, excepinfo=excepinfo
        )
        self.felder: dict[str, str] = dict(felder)
        self.gesetzt: tuple[str, ...] = tuple(gesetzt)
        self.werte: dict[str, ParameterWert] = dict(werte or {})


# --- Datentypen --------------------------------------------------------------------------


class GeraeteZustand(Enum):
    """Zustand der Messsoftware (entspricht ``Acquisition.State``, vergröbert)."""

    GESTOPPT = "gestoppt"
    SCANNT = "scannt"
    BESCHAEFTIGT = "beschaeftigt"
    """Andere Aktivität (Einzel-/Dauermessung, Autofokus, Pfadlänge): fremde Messung."""


@dataclass(frozen=True, kw_only=True)
class GeraeteInfo:
    """Ergebnis von :meth:`Messgeraet.verbinde`.

    Parameters
    ----------
    psv_version : str
        Version der Messsoftware (``Application.Version``).
    erfassungsmodus : bool
        ``True``, wenn PSV im Erfassungsmodus (Acquisition) ist.
    meldungen_unterdrueckt : bool
        ``SuppressMessagesForAutomation``; ist es ``False``, ist der Messbetrieb zu sperren.
    zustand : GeraeteZustand
        Zustand beim Verbinden.
    hardware : mapping
        Hardware-Kennungen (Frontend, Karte, Firmware, Sensorkopf-Seriennummern, soweit
        gelesen); Schlüssel nach Adapter.
    lademaske : str
        Maske, mit der ``lade_einstellungen`` Einstellungsdateien lädt (Pflichtfeld des
        Messprotokolls, Plan 4.3): Namen nach ``PTCSettings``, getrennt durch ``"|"``
        (z. B. ``"Acquisition|Alignment|APS|2DAlignment|3DAlignment"``). Leer, wenn das
        Gerät keine Maske verwendet (z. B. Simulator). Sie ist Konfiguration des
        Geräts und steht hier nur zur Dokumentation im Protokoll.
    bandbreiten_stufen_hz : tuple of float or None
        Von PSV gemeldete Bandbreiten-Stufen (COM ``AvailableBandwidths``, Hz) beim Verbinden.
        ``None``: nicht lesbar bzw. unbekannt (fail-closed: keine Ersatzliste), Grund in
        ``bandbreiten_stufen_fehler``. Die maßgebliche Prüfung liest das Gerät beim Setzen
        erneut; diese Liste dient der Auswahl in der Oberfläche und der Vorprüfung.
    bandbreiten_stufen_fehler : str
        Grund, warum die Stufenliste fehlt (leer, wenn sie gelesen wurde).
    """

    psv_version: str
    erfassungsmodus: bool
    meldungen_unterdrueckt: bool
    zustand: GeraeteZustand
    hardware: Mapping[str, str] = field(default_factory=dict)
    lademaske: str = ""
    bandbreiten_stufen_hz: tuple[float, ...] | None = None
    bandbreiten_stufen_fehler: str = ""


@dataclass(frozen=True, kw_only=True)
class EinstellungsStand:
    """Von PSV tatsächlich übernommene Einstellungen (nur lesend erhoben, R-020).

    Parameters
    ----------
    modus : str
        Erfassungsmodus, erwartet ``"Fft"``.
    messpunkte_anzahl : int or None
        Anzahl Messpunkte der geladenen Einstellung.
    generator_aktiv : bool or None
        ``GeneratorsOn`` bzw. Generator-Aktiv; ``None`` wenn nicht lesbar.
    generator_amplitude_v : float or None
        Generatoramplitude in V; ``None`` wenn nicht lesbar.
    gruppen : mapping
        Gruppen ``fft``, ``mittelung``, ``allgemein``, ``trigger``, ``se``, ``kanaele``,
        ``generator`` mit flachen Schlüssel/Wert-Paaren (Einheit im Schlüssel,
        z. B. ``start_frequenz_hz``).
    """

    modus: str
    messpunkte_anzahl: int | None = None
    generator_aktiv: bool | None = None
    generator_amplitude_v: float | None = None
    gruppen: Mapping[str, Mapping[str, EinstellungsWert]] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class Meldung:
    """Meldung der Messsoftware (nur mit Ereignisbetrieb).

    Parameters
    ----------
    stil : int
        Meldungsstil nach ``PTCMessageStyle``.
    text : str
        Meldungstext.
    antwort : str or None
        Vom Programm gegebene Antwort (z. B. ``"Cancel"``).
    """

    stil: int
    text: str
    antwort: str | None = None


@dataclass(frozen=True, kw_only=True)
class Fortschritt:
    """Fortschritt eines laufenden Scans.

    Parameters
    ----------
    punkte_erledigt : int
        Bereits gemessene Punkte.
    punkte_gesamt : int
        Gesamtzahl der Punkte.
    quelle : str
        ``"ereignisse"`` oder ``"punktstatus"`` (geschätzt über die Zeit rechnet die
        Steuerung selbst und kennzeichnet es als solches).
    """

    punkte_erledigt: int
    punkte_gesamt: int
    quelle: str


@dataclass(frozen=True, kw_only=True)
class Abgleich3D:
    """Ein 3D-Abgleich (COM ``Alignment3D``), nur lesend erhoben (R-003a).

    Parameters
    ----------
    index : int
        0-basierter Index (die Umrechnung auf den 1-basierten Polytec-Index geschieht im
        Adapter).
    gueltig : bool or None
        ``Valid``; ``None`` wenn nicht lesbar.
    qualitaet_ist_m : float or None
        ``CurrentQuality`` in m (laut BEM, am Gerät unbestätigt).
    qualitaet_soll_m : float or None
        ``TargetQuality`` in m.
    positionsunsicherheit_m : float or None
        ``PositionUncertainty`` in m.
    winkelunsicherheit_rad : float or None
        ``AngleUncertainty`` in rad.
    nicht_lesbar : mapping
        Feldname -> Grund für jedes Feld mit Wert ``None``.
    """

    index: int
    gueltig: bool | None = None
    qualitaet_ist_m: float | None = None
    qualitaet_soll_m: float | None = None
    positionsunsicherheit_m: float | None = None
    winkelunsicherheit_rad: float | None = None
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class Abgleich2D:
    """Ein 2D-Abgleich (COM ``Alignment2D``), nur lesend erhoben (R-003a).

    Parameters
    ----------
    index : int
        0-basierter Index.
    gueltig : bool or None
        ``Valid``; ``None`` wenn nicht lesbar.
    scankopfabstand_m : float or None
        ``ScanHeadDistance`` in m (laut BEM, am Gerät unbestätigt).
    nicht_lesbar : mapping
        Feldname -> Grund für jedes Feld mit Wert ``None``.
    """

    index: int
    gueltig: bool | None = None
    scankopfabstand_m: float | None = None
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class AbgleichStand:
    """Gelesener Abgleichstatus des Geräts (``Infos.Alignments``), nur lesend.

    Parameters
    ----------
    abgleich_3d, abgleich_2d : tuple
        Gelesene Einträge (höchstens so viele, wie der Adapter lesen darf).
    anzahl_3d, anzahl_2d : int or None
        ``Count`` der Sammlungen laut Gerät; ``None`` wenn nicht lesbar.
    nicht_lesbar : mapping
        Pauschale Gründe (z. B. ``Infos.Alignments`` fehlt), Schlüssel frei, Wert Text.
    hinweis : str
        Zusatztext (z. B. Hinweis auf eine Schutzgrenze beim Lesen); leer, wenn keiner.
    """

    abgleich_3d: tuple[Abgleich3D, ...] = ()
    abgleich_2d: tuple[Abgleich2D, ...] = ()
    anzahl_3d: int | None = None
    anzahl_2d: int | None = None
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)
    hinweis: str = ""


@dataclass(frozen=True, kw_only=True)
class GeneratorSoll:
    """Sollwerte der Generator-Parameter für die Anregung (Spannungen in V, Zeit in s).

    Parameters
    ----------
    amplitude_v : float
        ``Generator.Amplitude`` (Spitze, eingestellte Spannung; Abschlussimpedanz und
        Verstärker sind per COM nicht lesbar, O15 2.9).
    offset_v : float
        ``Generator.Offset`` (PSV kann ihn selbst ändern, [HB] 7-32; Rücklesen).
    signalform : str or None
        Name der Signalform (Katalog ``generator.signalform``); ``None``: nicht ändern.
        Schreibbar nur mit konfigurierter Signalform-ProgID (O15 V6), sonst Fehler.
    einschwingzeit_s : float or None
        ``Generator.SteadyStateTime``; ``None``: nicht ändern.
    aktiv : bool or None
        ``Generator.Active``; ``None``: nicht ändern (Probe-Weg). Der Messweg des Skripts setzt
        ``True``: ``ScanEx`` startet nur einen aktiven Generator ([HB] 8-3, ADR-051).
    """

    amplitude_v: float
    offset_v: float = 0.0
    signalform: str | None = None
    einschwingzeit_s: float | None = None
    aktiv: bool | None = None


@dataclass(frozen=True, kw_only=True)
class GeneratorLesung:
    """Gelesener Generatorzustand (nur lesend); ``None``: nicht lesbar (Grund in ``nicht_lesbar``).

    Parameters
    ----------
    signalausgabe_ein : bool or None
        ``Acquisition.GeneratorsOn``.
    aktiv : bool or None
        ``Generator.Active`` des ersten Generators.
    amplitude_v, offset_v, einschwingzeit_s : float or None
        ``Amplitude`` (V), ``Offset`` (V), ``SteadyStateTime`` (s).
    signalform : str or None
        Name der Signalform (aus ``Waveform.Type``).
    anzahl : int or None
        Anzahl der Generatoren (der Adapter liest nur den ersten).
    nicht_lesbar : mapping
        Feld → Grund.
    """

    signalausgabe_ein: bool | None = None
    aktiv: bool | None = None
    amplitude_v: float | None = None
    offset_v: float | None = None
    einschwingzeit_s: float | None = None
    signalform: str | None = None
    anzahl: int | None = None
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class AussteuerungsLesung:
    """Gelesene Aussteuerung der Signalkanäle (``GetSignalAmplitudes``, nur lesend, PL-090 M9).

    Parameters
    ----------
    pegel_prozent : tuple of float or None
        Pegel je Kanal in Prozent des Maximalpegels, in der Reihenfolge der Kanäle (Position
        ``i`` = Kanalindex ``i + 1``); ``None``: nicht lesbar. Bedeutung und Einheit laut
        Polytec-Dokumentation, **am Gerät unbestätigt**.
    nicht_lesbar : mapping
        Kanalindex (Text) → Grund.
    """

    pegel_prozent: tuple[float | None, ...] = ()
    nicht_lesbar: Mapping[str, str] = field(default_factory=dict)

    @property
    def max_prozent(self) -> float | None:
        """Größter lesbarer Pegel in Prozent (``None``: keiner lesbar)."""
        werte = [p for p in self.pegel_prozent if p is not None]
        return max(werte) if werte else None

    @property
    def ueber_maximalpegel(self) -> bool:
        """``True``, wenn ein lesbarer Pegel den Maximalpegel (100 %) überschreitet."""
        wert = self.max_prozent
        return wert is not None and wert > 100.0

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form."""
        return {
            "pegel_prozent": list(self.pegel_prozent),
            "max_prozent": self.max_prozent,
            "ueber_maximalpegel": self.ueber_maximalpegel,
            "nicht_lesbar": dict(self.nicht_lesbar),
        }


# --- Protocol ----------------------------------------------------------------------------


@runtime_checkable
class Messgeraet(Protocol):
    """Schnittstelle zum Vibrometer bzw. seinem Simulator."""

    def verbinde(self) -> GeraeteInfo:
        """Verbindet mit der laufenden Messsoftware und liest Version, Modus, Zustand.

        Startet die Messsoftware nie von selbst.

        Raises
        ------
        GeraeteFehler
            Wenn die Software nicht läuft oder die Verbindung scheitert.
        """
        ...

    def trenne(self) -> None:
        """Beendet die Verbindung (idempotent). Beendet die Messsoftware nicht."""
        ...

    def zustand(self) -> GeraeteZustand:
        """Liest den aktuellen Zustand der Messsoftware."""
        ...

    def setze_messfreigabe(self, freigegeben: bool) -> None:
        """Setzt oder entzieht die Messfreigabe (gilt für einen Durchgang).

        Ohne Freigabe verweigert :meth:`starte_scan` mit :class:`VerweigertFehler`.
        """
        ...

    def lade_einstellungen(self, pfad: str) -> None:
        """Lädt eine Einstellungsdatei (``.set``) in die Messsoftware.

        Raises
        ------
        GeraeteFehler
            Bei unbekannter Datei oder Fehler der Software.
        """
        ...

    def setze_parameter(self, parameter: Mapping[str, ParameterWert]) -> None:
        """Setzt Katalogparameter. Die Software kann Werte einrasten.

        Der Aufrufer liest danach mit :meth:`lies_parameter` zurück.

        Raises
        ------
        GeraeteFehler
            Bei ungültiger Kombination (mit Meldungstext der Software).
        """
        ...

    def lies_parameter(self, schluessel: Collection[str]) -> Mapping[str, ParameterWert]:
        """Liest die aktuellen Werte der Katalogparameter zurück (float64 bzw. int)."""
        ...

    def lies_geraetestufen(self) -> GeraeteStufen:
        """Liest Stufenlisten und Kanalanzahl des Geräts (Bandbreiten, Linien, Bereiche)."""
        ...

    def lies_einstellungsstand(self) -> EinstellungsStand:
        """Liest den vollständigen Einstellungsstand (nur lesend)."""
        ...

    def speichere_einstellungen(self, pfad: str) -> None:
        """Speichert die Einstellungen als Nachweis (optional, M6).

        Raises
        ------
        VerweigertFehler
            Wenn die Datei schon existiert (nie überschreiben).
        """
        ...

    def starte_scan(self, zieldatei: str) -> None:
        """Setzt die Zieldatei und startet einen vollständigen Scan.

        Voraussetzungen: Messfreigabe gesetzt, ``zustand() == GESTOPPT``, ``zieldatei``
        existiert nicht (nie leer, nie überschreiben). Die Zieldatei wird zurückgelesen
        und verglichen, bevor der Scan startet.

        Raises
        ------
        GeraetNichtBereitFehler
            Wenn ``zustand() != GESTOPPT`` (fremde Messung wird nie angefasst).
        VerweigertFehler
            Bei fehlender Freigabe, vorhandener Zieldatei, unerlaubtem Pfad oder in der
            Betriebsart verbotenem Aufruf.
        GeraeteFehler
            Bei Fehlern der Software.
        """
        ...

    def stoppe(self) -> bool:
        """Sendet ``Stop`` an den **eigenen** laufenden Scan; blockiert nicht.

        Kehrt sofort zurück. Das Warten bis ``GESTOPPT`` macht die Steuerung per Polling
        von :meth:`zustand`. Einen fremden Scan stoppt diese Methode nie.

        Returns
        -------
        bool
            ``True``, wenn ``Stop`` gesendet wurde (eigener Scan aktiv). ``False`` als
            No-op ohne Ausnahme, wenn kein eigener Scan (mehr) aktiv ist, auch wenn er
            gerade natürlich geendet hat, und bei fremdem Scan.

        Raises
        ------
        GeraeteFehler
            Bei Fehlern der Software beim Senden von ``Stop``.
        """
        ...

    def fortschritt(self) -> Fortschritt | None:
        """Fortschritt des laufenden Scans oder ``None``, wenn nicht ermittelbar."""
        ...

    def hole_meldungen(self) -> tuple[Meldung, ...]:
        """Gibt neue Meldungen seit dem letzten Aufruf zurück (leer ohne Ereignisbetrieb)."""
        ...

    def haengender_aufruf_seit_s(self) -> float | None:
        """Dauer des gerade blockierenden Geräteaufrufs in s, sonst ``None``.

        Thread-sicher; für den Wächter-Thread (Plan P2 2.5).
        """
        ...


@runtime_checkable
class Abgleichsleser(Protocol):
    """Liest den Abgleichstatus des Geräts (R-003a); rein lesend, ohne Wirkung am Gerät."""

    def lies_abgleich(self) -> AbgleichStand:
        """Liest 3D- und 2D-Abgleich feldweise tolerant.

        Nicht lesbare Einzelwerte stehen als ``None`` mit Grund im Ergebnis, nie als
        Ausnahme.

        Raises
        ------
        GeraeteFehler
            Nur bei fehlender Verbindung; :class:`ZeitlimitFehler` bei einem Hänger.
        """
        ...


@runtime_checkable
class Aussteuerungsleser(Protocol):
    """Liest die Aussteuerung der Signalkanäle (``GetSignalAmplitudes``); rein lesend."""

    def lies_aussteuerung(self) -> AussteuerungsLesung:
        """Liest den Pegel aller Kanäle in Prozent; nicht lesbare Werte stehen als ``None``.

        Raises
        ------
        GeraeteFehler
            Bei fehlender Verbindung oder wenn der Aufruf scheitert;
            :class:`ZeitlimitFehler` bei einem Hänger.
        """
        ...


@runtime_checkable
class Anregungssteuerung(Protocol):
    """Anregung des Vibrometers (Generator) im Anregungsfenster (ADR-035).

    Alle Methoden laufen im Geräte-Thread. Jede Verweigerung (Fenster zu, falsche Phase,
    Betriebsart, keine Amplitudengrenze) ist ein :class:`VerweigertFehler` **ohne** Zugriff
    auf das Gerät. :class:`ZeitlimitFehler` wird nie in einen anderen Fehler verwandelt.
    """

    def oeffne_anregungsfenster(self, amplitude_max_v: float | None) -> None:
        """Öffnet das Fenster in Phase VORBEREITET (Generator-Parameter schreibbar).

        Raises
        ------
        VerweigertFehler
            Betriebsart ohne Messen, ``amplitude_max_v`` fehlt (``None``), nicht endlich oder
            ``<= 0``, oder Fenster schon offen.
        """
        ...

    def schreibe_generator(self, soll: GeneratorSoll) -> None:
        """Schreibt die Parameter (nur VORBEREITET, Zustand gestoppt), liest zurück, vergleicht.

        Nur wenn alle Ist-Werte gleich Soll sind (Toleranz ``REL_TOL_ZURUECKLESEN``) und
        Amplitude plus Betrag des Offsets die Grenze nicht überschreiten, wird die Ausgabe
        freigegeben (``ausgabe_bereit``); sonst :class:`AbweichungFehler` bzw. Verweigerung.
        """
        ...

    def lies_generator(self) -> GeneratorLesung:
        """Liest den Generatorzustand (immer erlaubt, ohne Wirkung am Gerät)."""
        ...

    def schalte_signalausgabe(self, an: bool) -> None:
        """Setzt ``GeneratorsOn`` (Ein nur in VORBEREITET mit Freigabe, Aus im Fenster).

        Mit ``an=True`` wechselt das Fenster **vor** dem Schreiben nach AUSGABE (Zustand
        danach unklar, wenn das Schreiben scheitert); dann gilt nur noch Abschalten und Stop.
        """
        ...

    def starte_dauermessung(self) -> None:
        """``Start(Continuous)`` (nur Phase AUSGABE, Zustand unmittelbar davor gestoppt)."""
        ...

    def stoppe_anregung(self) -> bool:
        """Sendet ``Stop`` an die eigene Dauermessung; ``False`` (No-op), wenn keine läuft."""
        ...

    def schliesse_anregungsfenster(self) -> None:
        """Schließt das Fenster.

        Aus Phase AUSGABE nur, wenn ``GeneratorsOn`` ``False`` gelesen wird und der Zustand
        ``GESTOPPT`` ist; sonst :class:`GeraeteFehler` und das Fenster bleibt offen (nur
        Abschalten und Stop erlaubt).
        """
        ...


@runtime_checkable
class Scanabschluss(Protocol):
    """Zusatz für Geräte, die das Stop-Recht am eigenen Scan verwalten (M5)."""

    def bestaetige_scanende(self) -> bool:
        """Gibt das Stop-Recht zurück, wenn das Gerät gestoppt ist.

        Die Steuerung ruft das auf, wenn der Scan nie aktiv zu sehen war, die Messdatei aber fertig
        ist. ``False``: Das Gerät ist nicht gestoppt, das Recht bleibt.
        """
        ...
