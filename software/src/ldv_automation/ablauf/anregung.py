"""Anregung (Generator) mit Zustandsmaschine und gehärtetem Stoppweg (PL-090 M8, ADR-035).

Fachlogik ohne Thread und ohne Oberfläche; sie läuft im Geräte-Thread, die Geräteaufrufe laufen
über einen injizierten Wrapper (wie in :mod:`ldv_automation.ablauf.einstellungen`, bei der
Steuerung :meth:`~ldv_automation.ablauf.steuerung.Steuerung._aufruf` mit Dauermessung und
:class:`~ldv_automation.geraet.schnittstelle.ZeitlimitFehler`).

Zustandsmaschine ``AUS -> VORBEREITET -> AUSGABE -> STOPPEND -> AUS`` (+ ``FEHLER``):

``AUS -> VORBEREITET``
    Nur wenn **alle** Sperren fehlen (Amplitudengrenze angegeben und höchstens die Obergrenze,
    Betriebssperre gehalten (ohne Nachweis gesperrt), Auftrag innerhalb der Grenze); jede
    Ablehnung geschieht **ohne** Geräteaufruf (:class:`AnregungGesperrt`). Danach: Gerät
    gestoppt, Fenster öffnen, ``GeneratorsOn`` **gelesen = False** (sonst startet die Probe nicht
    und lässt die fremde Ausgabe, wie sie ist), Von/Bis, Amplitude, Offset und Signalform
    geschrieben und zurückgelesen (Soll = Ist, Amplitude plus |Offset| höchstens Grenze, am
    zurückgelesenen Wert), Gerät weiter gestoppt.
``VORBEREITET -> AUSGABE``
    ``GeneratorsOn = True``, ``Start(Continuous)``, Zustandspolling bis die Messung läuft. In
    ``AUSGABE`` ist die Amplitude nicht nachstellbar: Änderung heißt Stopp und neuer Start.
``AUSGABE -> STOPPEND -> AUS``
    Jeder Austritt (Normalende, Ausnahme, Abbruch, Zeitlimit, ``KeyboardInterrupt``) läuft durch
    :meth:`Anregung._stoppe_sicher`: ``Stop``, Warten auf ``GESTOPPT`` (Frist ``stop_frist_s``),
    ``GeneratorsOn = False``, Rücklesen, Zustand prüfen, Fenster schließen. **Jeder** Schritt ist
    einzeln abgesichert und läuft auch, wenn ein früherer scheiterte (der Generator wird auch
    bei wirkungslosem ``Stop`` abgeschaltet). Bleibt eine Abweichung, ist der Zustand ``FEHLER``,
    das Fenster bleibt offen (nur Abschalten und Stop sind dann noch möglich), die Alarmmeldung
    (R-025) wird ausgelöst und der Fehler laut gemeldet; ein neuer Start ist gesperrt, bis
    :meth:`Anregung.stoppe` erfolgreich war.

Ein :class:`~ldv_automation.geraet.schnittstelle.ZeitlimitFehler` (hängender Aufruf, Gerät
unklar) wird nie verschluckt: Der Stoppweg versucht die übrigen Schritte noch, danach wird er
(mit Notiz zur Ursache) weitergereicht. Ein wirklich hängender Aufruf blockiert den einzigen
Geräte-Thread; dort schützt nur der Wächter (``haengender_aufruf_seit_s``) mit der Alarmmeldung.

Nicht belegt (am Gerät zu prüfen, O15 5.2/V7): ob ``Stop`` den Generator abschaltet (Pflicht
bleibt ``GeneratorsOn = False`` unabhängig davon), ob ``Start`` den Generator selbst startet,
ob ``GeneratorsOn`` dem F6-Schalter entspricht, ob PSV die Probe ohne gewählten Messpunkt
startet (S-41). Laser und Messpunkt setzt die Software **nie**; beides stellt der Nutzer in PSV
selbst ein. ``Generator.Active`` schreibt die Probe nicht.

Die **Messung** ist ein zweiter Öffner des Fensters (:class:`Messanregung`, ADR-051): Sie schreibt
Amplitude, Offset, ``Active = True`` (und optional Einschwingzeit, Signalform), liest zurück und
lässt ``ScanEx`` bei offenem Fenster den Generator selbst starten ([HB] 8-3). Sie schreibt nie
``GeneratorsOn = True`` und startet nie ``Start(Continuous)``. Jeder Austritt läuft durch
:meth:`Messanregung.beende` (Stop, Generator als aus bestätigen, Fenster schließen).

Die Amplitudengrenze darf an jeder Stelle höchstens
:data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V` betragen.
"""

from __future__ import annotations

import contextlib
import math
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, TypeVar, cast

from ldv_automation.ablauf.einstellungen import Aufruf
from ldv_automation.ablauf.generatortext import (
    anzahl_text,
    ausgabe_text,
    nicht_lesbar_text,
    spannungen_text,
    ueber_grenze_text,
)
from ldv_automation.ablauf.geraetestand import generator_aus_stand
from ldv_automation.ablauf.scan_anlauf import ScanAnlauf, bestaetige_scanende, sekunden_text
from ldv_automation.ablauf.uhr import Uhr
from ldv_automation.domaene.eintraege import pruefe_unicode
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    REL_TOL_ZURUECKLESEN,
    ist_endliche_zahl,
)
from ldv_automation.geraet.schnittstelle import (
    Anregungssteuerung,
    EinstellungsStand,
    GeneratorLesung,
    GeneratorSoll,
    GeraeteFehler,
    GeraeteZustand,
    Messgeraet,
    VerweigertFehler,
    ZeitlimitFehler,
)

_T = TypeVar("_T")

CODE_AMPLITUDE_MAX = "amplitude_max_fehlt"
CODE_SPERRE = "betriebssperre"
CODE_AUFTRAG = "auftrag"
CODE_UEBER_GRENZE = "amplitude_ueber_grenze"
CODE_AKTIV = "bereits_aktiv"
CODE_FEHLERZUSTAND = "fehlerzustand"
CODE_GERAET = "geraet_nicht_bereit"
CODE_GENERATOR_AN = "generator_an"
CODE_OBERGRENZE = "obergrenze"
CODE_GENERATOR_ANZAHL = "generator_anzahl"
"""Gründe von :class:`AnregungGesperrt` (``code``)."""

HINWEISE = (
    "Eingestellte Spannung am Ausgang der Software: Abschlussimpedanz (50 Ohm/hochohmig) und "
    "Verstärker sind per COM nicht lesbar, die Spannung am Prüfling kann abweichen (O15 2.9).",
    "PSV-eigenes 'Signal begrenzen' ist per COM nicht lesbar und nur manuell zu prüfen.",
)
"""Hinweise für das Protokoll (nicht prüfbar)."""


class AnregungsZustand(Enum):
    """Zustand der Anregung (ADR-035)."""

    AUS = "aus"
    VORBEREITET = "vorbereitet"
    AUSGABE = "ausgabe"
    STOPPEND = "stoppend"
    FEHLER = "fehler"


class AnregungGesperrt(Exception):  # noqa: N818  (fachlicher Name)
    """Die Anregung ist gesperrt oder wurde abgelehnt (fail-closed).

    Parameters
    ----------
    code : str
        Grund (``CODE_*``).
    text : str
        Meldung für Oberfläche und Protokoll.
    """

    def __init__(self, code: str, text: str) -> None:
        super().__init__(text)
        self.code = code
        self.text = text


class AnregungsFehler(RuntimeError):  # noqa: N818  (fachlicher Name)
    """Die Anregung scheiterte (Rücklesen weicht ab, Start ohne Wirkung, Stoppweg unvollständig).

    Parameters
    ----------
    text : str
        Meldung.
    alarm : bool
        ``True``, wenn der Generator möglicherweise noch ausgibt (Alarmmeldung R-025).
    """

    def __init__(self, text: str, *, alarm: bool = False) -> None:
        super().__init__(text)
        self.text = text
        self.alarm = alarm


@dataclass(frozen=True, kw_only=True)
class AnregungsAuftrag:
    """Sollwerte einer Anregung (Spannungen in V, Frequenzen in Hz, Zeit in s).

    Parameters
    ----------
    amplitude_v : float
        Eingestellte Amplitude (Spitze), > 0 und höchstens die Grenze.
    offset_v : float
        Offset; Amplitude plus Betrag des Offsets höchstens die Grenze.
    signalform : str or None
        Signalform (Katalog ``generator.signalform``); ``None``: unverändert.
    einschwingzeit_s : float or None
        ``SteadyStateTime``; ``None``: unverändert.
    von_hz, bis_hz : float or None
        Anregungsband (FFT Von/Bis); beide oder keines. ``None``: unverändert.

    Raises
    ------
    ValueError
        Wenn ``signalform`` kein gültiges Unicode ist.
    """

    amplitude_v: float
    offset_v: float = 0.0
    signalform: str | None = None
    einschwingzeit_s: float | None = None
    von_hz: float | None = None
    bis_hz: float | None = None

    def __post_init__(self) -> None:
        if self.signalform is not None:
            pruefe_unicode(self.signalform, "Anregung: signalform")


@dataclass(frozen=True, kw_only=True)
class AnregungsErgebnis:
    """Zurückgelesener Zustand beim Start der Ausgabe (für das Protokoll).

    Parameters
    ----------
    amplitude_v, offset_v : float
        Zurückgelesene Werte in V.
    signalform : str or None
        Zurückgelesene Signalform.
    von_hz, bis_hz : float or None
        Zurückgelesenes Band (nur wenn es im Auftrag stand).
    generator_aktiv : bool or None
        Gelesenes ``Generator.Active`` (nicht geschrieben).
    signalausgabe_ein : bool or None
        ``GeneratorsOn`` nach dem Start.
    hinweise : tuple of str
        Nicht prüfbare Punkte (:data:`HINWEISE`).
    """

    amplitude_v: float
    offset_v: float
    signalform: str | None
    von_hz: float | None
    bis_hz: float | None
    generator_aktiv: bool | None
    signalausgabe_ein: bool | None
    hinweise: tuple[str, ...] = HINWEISE

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form."""
        return {
            "amplitude_v": self.amplitude_v,
            "offset_v": self.offset_v,
            "signalform": self.signalform,
            "von_hz": self.von_hz,
            "bis_hz": self.bis_hz,
            "generator_aktiv": self.generator_aktiv,
            "signalausgabe_ein": self.signalausgabe_ein,
            "hinweise": list(self.hinweise),
        }


@dataclass(frozen=True, kw_only=True)
class StoppErgebnis:
    """Ergebnis des Stoppwegs.

    Parameters
    ----------
    ok : bool
        ``True``, wenn Stop bestätigt, ``GeneratorsOn = False`` gelesen und das Fenster zu ist.
    stop_gesendet : bool
        ``Stop`` wurde gesendet.
    generator_aus_gelesen : bool or None
        ``GeneratorsOn`` ist als aus gelesen (``None``: nicht versucht).
    gestoppt : bool or None
        Gerätezustand ``GESTOPPT`` bestätigt (``None``: nicht geprüft).
    fehler : tuple of str
        Abweichungen je Schritt.
    warnungen : tuple of str
        Fehler von Schritten, die ein zweiter Versuch behoben hat (kein Fehler des Ergebnisses).
    zeitlimit : ZeitlimitFehler or None
        Erster Zeitlimitfehler (wird weitergereicht).
    unterbrechung : BaseException or None
        Erste Unterbrechung (z. B. ``KeyboardInterrupt``), wird weitergereicht.
    """

    ok: bool
    stop_gesendet: bool = False
    generator_aus_gelesen: bool | None = None
    gestoppt: bool | None = None
    fehler: tuple[str, ...] = ()
    warnungen: tuple[str, ...] = ()
    zeitlimit: ZeitlimitFehler | None = None
    unterbrechung: BaseException | None = field(default=None, compare=False)

    @property
    def text(self) -> str:
        """Alle Abweichungen als ein Text."""
        return "; ".join(self.fehler)


class AnregungsGeraet(Messgeraet, Anregungssteuerung, Protocol):
    """Ein Gerät mit Messgerät- und Anregungsschnittstelle (Simulator, COM-Adapter)."""


def _ohne_wrapper(_methode: str, ausfuehren: Callable[[], _T]) -> _T:
    return ausfuehren()


def _text(exc: BaseException) -> str:
    return exc.text if isinstance(exc, GeraeteFehler) else (str(exc) or type(exc).__name__)


def _endlich(wert: object) -> bool:
    return ist_endliche_zahl(wert)


def _gleich(soll: float, ist: float | None) -> bool:
    return ist is not None and math.isclose(soll, ist, rel_tol=REL_TOL_ZURUECKLESEN, abs_tol=0.0)


class _Stopplauf:
    """Sammelt Fehler, Warnungen, Zeitlimit und Unterbrechung der Schritte des Stoppwegs."""

    def __init__(self, aufruf: Aufruf[object], eltern: _Stopplauf | None = None) -> None:
        self._aufruf = aufruf
        self._eltern = eltern
        self.fehler: list[str] = []
        self.warnungen: list[str] = []
        self.zeitlimit: ZeitlimitFehler | None = None
        self.unterbrechung: BaseException | None = None

    def neuer_versuch(self) -> _Stopplauf:
        """Unterlauf: Fehler übernimmt der Aufrufer, Zeitlimit und Unterbrechung gehen nach oben."""
        return _Stopplauf(self._aufruf, self)

    def _wurzel(self) -> _Stopplauf:
        wurzel = self
        while wurzel._eltern is not None:
            wurzel = wurzel._eltern
        return wurzel

    def schritt(
        self, name: str, fn: Callable[[], _T], *, direkt: bool = False
    ) -> tuple[bool, _T | None]:
        """Führt einen Schritt aus; Fehler stehen in ``fehler`` (``(False, None)``).

        ``direkt``: ohne den Geräteaufruf-Wrapper (für Wartezeiten, die kein Geräteaufruf sind).
        """
        try:
            return True, (fn() if direkt else cast(_T, self._aufruf(name, fn)))
        except ZeitlimitFehler as exc:
            wurzel = self._wurzel()
            wurzel.zeitlimit = wurzel.zeitlimit or exc
            self.fehler.append(f"{name}: {exc.text}")
        except Exception as exc:  # jeder Fehler wird gesammelt und gemeldet
            self.fehler.append(f"{name}: {_text(exc)}")
        except BaseException as exc:  # Unterbrechung: weitermachen, später weiterreichen
            wurzel = self._wurzel()
            wurzel.unterbrechung = wurzel.unterbrechung or exc
            if not direkt:  # unterbrochenes Warten ist kein Gerätefehler (wird weitergereicht)
                self.fehler.append(f"{name}: Unterbrechung {type(exc).__name__}")
        return False, None


class Anregung:
    """Zustandsmaschine der Anregung (siehe Modul-Docstring).

    Parameters
    ----------
    geraet : AnregungsGeraet
        Gerät mit Anregungsschnittstelle.
    uhr : Uhr
        Zeitquelle für Fristen und Polling.
    amplitude_max_v : float or None
        Wirksame Amplitudengrenze in V, **ohne Standardwert**; ``None`` sperrt die Anregung. Bei
        der Probe bildet sie :func:`~ldv_automation.ablauf.probe.probe_grenze` aus der
        Pflichteingabe des Nutzers und der Konfiguration (S-40).
    sperre_gehalten : callable or None
        Liefert, ob die Betriebssperre (ADR-033) gehalten wird. ``None`` (ohne Angabe) und
        ``False`` sperren die Anregung (fail-closed); Simulator-Tests übergeben ausdrücklich
        ``lambda: True``.
    alarm : callable or None
        Alarmmeldung (R-025) bei unvollständigem Stoppweg.
    aufruf : callable
        Wrapper für Geräteaufrufe (Dauermessung, Zeitlimit); Standard: direkter Aufruf.
    stop_frist_s, start_frist_s, poll_s : float
        Fristen und Pollintervall in s (``stop_frist_s`` wie in der Steuerung).
    """

    def __init__(
        self,
        geraet: AnregungsGeraet,
        *,
        uhr: Uhr,
        amplitude_max_v: float | None,
        sperre_gehalten: Callable[[], bool] | None = None,
        alarm: Callable[[str], None] | None = None,
        aufruf: Aufruf[object] = _ohne_wrapper,
        stop_frist_s: float = 10.0,
        start_frist_s: float = 5.0,
        poll_s: float = 0.2,
    ) -> None:
        if not isinstance(geraet, Anregungssteuerung):
            raise TypeError("geraet erfüllt die Schnittstelle Anregungssteuerung nicht")
        for name, wert in (
            ("stop_frist_s", stop_frist_s),
            ("start_frist_s", start_frist_s),
            ("poll_s", poll_s),
        ):
            if not _endlich(wert) or wert <= 0:
                raise ValueError(f"{name} muss endlich und > 0 sein, erhalten {wert!r}")
        self._g = geraet
        self._uhr = uhr
        self._max = amplitude_max_v
        self._sperre_gehalten = sperre_gehalten
        self._alarm = alarm
        self._aufruf = aufruf
        self._stop_frist_s = stop_frist_s
        self._start_frist_s = start_frist_s
        self._poll_s = poll_s
        self._sperre = threading.Lock()
        self._zustand = AnregungsZustand.AUS
        self._fenster_versucht = False
        self._ausgabe_versucht = False
        self._start_offen = False  # ``Start`` gesendet, noch kein aktiver Zustand gelesen
        self._start_zweifel = False  # offener Start wurde schon einmal als Fehler gemeldet
        self._start_s = 0.0
        self.letzter_stopp: StoppErgebnis | None = None  # seit dem letzten ``starte``

    # --- Zustand ------------------------------------------------------------------------

    @property
    def zustand(self) -> AnregungsZustand:
        """Aktueller Zustand (thread-sicher lesbar)."""
        with self._sperre:
            return self._zustand

    def _setze(self, zustand: AnregungsZustand) -> None:
        with self._sperre:
            self._zustand = zustand

    def _a(self, methode: str, ausfuehren: Callable[[], _T]) -> _T:
        return cast(_T, self._aufruf(methode, ausfuehren))

    # --- Vorprüfung (kein Geräteaufruf) --------------------------------------------------

    def _pruefe_vorab(self, auftrag: AnregungsAuftrag) -> None:
        zustand = self.zustand
        if zustand is AnregungsZustand.FEHLER:
            raise AnregungGesperrt(
                CODE_FEHLERZUSTAND,
                "Der Stoppweg der letzten Anregung war unvollständig: zuerst stoppe() erfolgreich "
                "ausführen (Generator abschalten und bestätigen)",
            )
        if zustand is not AnregungsZustand.AUS:
            raise AnregungGesperrt(CODE_AKTIV, f"Anregung ist bereits aktiv ({zustand.value})")
        grenze = self._max
        if not _endlich(grenze) or grenze is None or grenze <= 0:
            raise AnregungGesperrt(
                CODE_AMPLITUDE_MAX,
                "Amplitudengrenze fehlt oder ist ungültig (Pflichtangabe ohne Standardwert, "
                f"> 0 und höchstens {AMPLITUDE_OBERGRENZE_V:g} V): Anregung gesperrt",
            )
        if self._sperre_gehalten is None or not self._sperre_gehalten():
            raise AnregungGesperrt(
                CODE_SPERRE,
                "Betriebssperre (ADR-033) nicht nachgewiesen oder nicht gehalten: Anregung "
                "gesperrt",
            )
        if grenze > AMPLITUDE_OBERGRENZE_V:
            raise AnregungGesperrt(
                CODE_OBERGRENZE,
                f"Amplitudengrenze {grenze!r} V überschreitet die feste Obergrenze "
                f"{AMPLITUDE_OBERGRENZE_V:g} V: Anregung gesperrt",
            )
        self._pruefe_auftrag(auftrag, grenze)

    @staticmethod
    def _pruefe_auftrag(auftrag: AnregungsAuftrag, grenze: float) -> None:
        a, o = auftrag.amplitude_v, auftrag.offset_v
        if not _endlich(a) or not _endlich(o) or a <= 0:
            raise AnregungGesperrt(
                CODE_AUFTRAG, f"Amplitude {a!r} V / Offset {o!r} V ungültig (Amplitude > 0 nötig)"
            )
        if a + abs(o) > grenze:
            raise AnregungGesperrt(
                CODE_UEBER_GRENZE,
                ueber_grenze_text(a, o, grenze),
            )
        if auftrag.einschwingzeit_s is not None and (
            not _endlich(auftrag.einschwingzeit_s) or auftrag.einschwingzeit_s < 0
        ):
            raise AnregungGesperrt(CODE_AUFTRAG, "Einschwingzeit muss endlich und >= 0 sein")
        von, bis = auftrag.von_hz, auftrag.bis_hz
        if (von is None) != (bis is None):
            raise AnregungGesperrt(CODE_AUFTRAG, "Von und Bis nur gemeinsam angeben")
        if (
            von is not None
            and bis is not None
            and (not (_endlich(von) and _endlich(bis)) or von < 0 or bis <= von)
        ):
            raise AnregungGesperrt(
                CODE_AUFTRAG, f"Band {von!r} … {bis!r} Hz ungültig (0 <= Von < Bis)"
            )

    # --- Start --------------------------------------------------------------------------

    def starte(self, auftrag: AnregungsAuftrag) -> AnregungsErgebnis:
        """``AUS -> VORBEREITET -> AUSGABE``: prüft, schreibt, liest zurück, startet die Ausgabe.

        Bei jedem Fehler nach dem ersten Geräteaufruf läuft der Stoppweg; danach wird der
        ursprüngliche Fehler weitergereicht (bei unvollständigem Stoppweg als
        :class:`AnregungsFehler` mit Alarm).

        Raises
        ------
        AnregungGesperrt
            Eine Sperre greift (ohne Geräteaufruf) oder das Gerät ist nicht bereit bzw. gibt schon
            aus (nichts wird verändert).
        AnregungsFehler
            Rücklesen weicht ab, Start ohne Wirkung, Stoppweg unvollständig.
        ZeitlimitFehler
            Hängender Geräteaufruf (Gerät unklar), nie verschluckt.
        """
        self._pruefe_vorab(auftrag)
        self.letzter_stopp = None
        grenze = self._max
        assert grenze is not None
        g = self._g
        if self._a("zustand", g.zustand) is not GeraeteZustand.GESTOPPT:
            raise AnregungGesperrt(
                CODE_GERAET, "Gerät ist nicht gestoppt (fremde Aktivität): Anregung gesperrt"
            )
        self._fenster_versucht = True
        try:
            self._a("oeffne_anregungsfenster", lambda: g.oeffne_anregungsfenster(grenze))
            self._setze(AnregungsZustand.VORBEREITET)
            band = self._bereite_vor(auftrag, grenze)
            ergebnis = self._starte_ausgabe(auftrag, band)
        except BaseException as exc:
            self._nach_stopp(exc, self._stoppe_sicher())
            raise
        return ergebnis

    def _bereite_vor(
        self, auftrag: AnregungsAuftrag, grenze: float
    ) -> tuple[float | None, float | None]:
        g = self._g
        lesung = self._a("lies_generator", g.lies_generator)
        if lesung.signalausgabe_ein is not False:
            raise AnregungGesperrt(
                CODE_GENERATOR_AN,
                f"{ausgabe_text(lesung.signalausgabe_ein)}: Die Probe startet nicht und schaltet "
                "sie nicht ab. Generator in PSV ausschalten, dann erneut starten",
            )
        von, bis = auftrag.von_hz, auftrag.bis_hz
        if von is not None and bis is not None:
            self._setze_band(von, bis)
        soll = GeneratorSoll(
            amplitude_v=float(auftrag.amplitude_v),
            offset_v=float(auftrag.offset_v),
            signalform=auftrag.signalform,
            einschwingzeit_s=auftrag.einschwingzeit_s,
        )
        # Ein gescheiterter Schreibaufruf (Zeitlimit, Abweichung, Unterbrechung) lässt den Zustand
        # des Generators ebenso unklar wie ein gescheitertes Rücklesen: Der Stoppweg muss
        # abschalten und zurücklesen, also schon vor dem Aufruf als "Ausgabe versucht" führen. Das
        # gilt auch für ein gescheitertes Rücklesen und für einen Generator, der danach an ist.
        self._ausgabe_versucht = True
        self._a("schreibe_generator", lambda: g.schreibe_generator(soll))
        ist = self._a("lies_generator", g.lies_generator)
        self._pruefe_ruecklesen(auftrag, ist, grenze)
        if self._a("zustand", g.zustand) is not GeraeteZustand.GESTOPPT:
            raise AnregungsFehler("Gerät ist vor der Ausgabe nicht mehr gestoppt", alarm=False)
        return von, bis

    def _setze_band(self, von: float, bis: float) -> None:
        g = self._g
        werte = {"fft.start_frequenz_hz": float(von), "fft.end_frequenz_hz": float(bis)}
        self._a("setze_parameter", lambda: g.setze_parameter(werte))
        ist = self._a("lies_parameter", lambda: g.lies_parameter(list(werte)))
        for schluessel, soll in werte.items():
            wert = ist.get(schluessel)
            if not isinstance(wert, int | float) or not _gleich(soll, float(wert)):
                raise AnregungsFehler(f"{schluessel}: Soll {soll!r} Hz, Ist {wert!r} Hz")

    @staticmethod
    def _pruefe_ruecklesen(auftrag: AnregungsAuftrag, ist: GeneratorLesung, grenze: float) -> None:
        if ist.signalausgabe_ein is not False:
            raise AnregungsFehler(
                f"Rücklesen: {ausgabe_text(ist.signalausgabe_ein)}",
                alarm=ist.signalausgabe_ein is True,
            )
        for name, soll, wert in (
            ("Amplitude", auftrag.amplitude_v, ist.amplitude_v),
            ("Offset", auftrag.offset_v, ist.offset_v),
        ):
            if not _gleich(float(soll), wert):
                if wert is None:
                    raise AnregungsFehler(f"Rücklesen: {nicht_lesbar_text(**{name: wert})}")
                soll_text, ist_text = spannungen_text(float(soll), wert)
                raise AnregungsFehler(
                    f"Rücklesen: {name} weicht ab: Soll {soll_text}, gelesen {ist_text}"
                )
        zeit, zeit_ist = auftrag.einschwingzeit_s, ist.einschwingzeit_s
        if zeit is not None and not _gleich(float(zeit), zeit_ist):
            raise AnregungsFehler(
                f"Rücklesen: Einschwingzeit weicht ab: Soll {sekunden_text(zeit)}, gelesen "
                f"{'nichts' if zeit_ist is None else sekunden_text(zeit_ist)}"
            )
        if auftrag.signalform is not None and ist.signalform != auftrag.signalform:
            raise AnregungsFehler(
                f"Rücklesen signalform: Soll {auftrag.signalform!r}, Ist {ist.signalform!r}"
            )
        assert ist.amplitude_v is not None and ist.offset_v is not None
        if ist.amplitude_v + abs(ist.offset_v) > grenze:
            raise AnregungsFehler(
                f"Zurückgelesen: {ueber_grenze_text(ist.amplitude_v, ist.offset_v, grenze)}"
            )

    def _starte_ausgabe(
        self, auftrag: AnregungsAuftrag, band: tuple[float | None, float | None]
    ) -> AnregungsErgebnis:
        g = self._g
        self._ausgabe_versucht = True  # ab jetzt gilt der Ausgabezustand als unklar
        self._setze(AnregungsZustand.AUSGABE)
        self._a("schalte_signalausgabe", lambda: g.schalte_signalausgabe(True))
        # Vor dem Aufruf: Wirft ``Start`` oder trifft Strg+C ihn, kann die Messung noch anlaufen
        self._start_offen, self._start_zweifel = True, False
        beginn_s = self._start_s = self._uhr.monotonic()
        try:
            self._a("starte_dauermessung", g.starte_dauermessung)
        except GeraeteFehler as fehler:
            if fehler.vor_start or isinstance(fehler, VerweigertFehler):
                self._start_offen = False
            raise
        beginn_s = self._start_s = self._uhr.monotonic()
        while self._a("zustand", g.zustand) is GeraeteZustand.GESTOPPT:
            if self._uhr.monotonic() - beginn_s >= self._start_frist_s:
                raise AnregungsFehler(
                    f"Start(Continuous) ohne Wirkung: Gerät nach {self._start_frist_s:g} s "
                    "weiter gestoppt",
                    alarm=True,
                )
            self._uhr.sleep(self._poll_s)
        self._start_offen = False
        ist = self._a("lies_generator", g.lies_generator)
        assert ist.amplitude_v is not None and ist.offset_v is not None
        return AnregungsErgebnis(
            amplitude_v=ist.amplitude_v,
            offset_v=ist.offset_v,
            signalform=ist.signalform,
            von_hz=band[0],
            bis_hz=band[1],
            generator_aktiv=ist.aktiv,
            signalausgabe_ein=ist.signalausgabe_ein,
        )

    # --- Überwachung --------------------------------------------------------------------

    def pruefe_laeuft(self) -> bool:
        """Prüft in ``AUSGABE``, ob die Messung noch läuft; endet sie von selbst, wird gestoppt.

        Returns
        -------
        bool
            ``True``, wenn die Ausgabe läuft; ``False`` sonst (auch nach dem Stoppweg).
        """
        if self.zustand is not AnregungsZustand.AUSGABE:
            return False
        try:
            laeuft = self._a("zustand", self._g.zustand) is not GeraeteZustand.GESTOPPT
        except BaseException as exc:
            self._nach_stopp(exc, self._stoppe_sicher())
            raise
        if laeuft:
            return True
        self.stoppe()
        return False

    # --- Stopp --------------------------------------------------------------------------

    def stoppe(self) -> StoppErgebnis:
        """Stoppt die Anregung und bestätigt den Generator als aus (idempotent in ``AUS``).

        Raises
        ------
        AnregungsFehler
            Wenn der Stoppweg unvollständig blieb (Alarm; Zustand ``FEHLER``, Fenster offen).
        ZeitlimitFehler
            Hängender Geräteaufruf; nie verschluckt.
        """
        if self.zustand is AnregungsZustand.AUS:
            return StoppErgebnis(ok=True)
        stopp = self._stoppe_sicher()
        if stopp.unterbrechung is not None:
            raise stopp.unterbrechung
        if stopp.zeitlimit is not None:
            raise stopp.zeitlimit
        if not stopp.ok:
            raise AnregungsFehler(f"Stoppweg unvollständig: {stopp.text}", alarm=True)
        return stopp

    @contextmanager
    def fenster(self, auftrag: AnregungsAuftrag) -> Iterator[AnregungsErgebnis]:
        """Anregung für die Dauer eines Blocks; jeder Austritt läuft durch den Stoppweg.

        Normalende, Ausnahme, Abbruch, Zeitlimit und ``KeyboardInterrupt`` stoppen die Ausgabe
        und bestätigen den Generator als aus, bevor die Ausnahme weiterläuft.
        """
        ergebnis = self.starte(auftrag)
        try:
            yield ergebnis
        except BaseException as exc:
            self._nach_stopp(exc, self._stoppe_sicher())
            raise
        else:
            self.stoppe()

    def _nach_stopp(self, exc: BaseException, stopp: StoppErgebnis) -> None:
        """Löst nach dem Stoppweg ggf. zusätzlich eine Ausnahme aus.

        Löst sie nichts aus, reicht der Aufrufer ``exc`` mit bloßem ``raise`` weiter. Eine
        Unterbrechung im Stoppweg und ein Zeitlimitfehler haben Vorrang (nie verschluckt; die
        ursprüngliche Ursache steht als Verkettung bzw. Notiz); ein unvollständiger Stoppweg
        macht aus einem gewöhnlichen Fehler einen :class:`AnregungsFehler` mit Alarm, an andere
        wird er als Notiz gehängt.
        """
        if stopp.unterbrechung is not None and stopp.unterbrechung is not exc:
            raise stopp.unterbrechung from exc
        if stopp.zeitlimit is not None and not isinstance(exc, ZeitlimitFehler):
            stopp.zeitlimit.add_note(f"ausgelöst nach: {type(exc).__name__}: {_text(exc)}")
            raise stopp.zeitlimit from exc
        if stopp.ok:
            return
        notiz = f"Stoppweg unvollständig: {stopp.text}"
        if isinstance(exc, ZeitlimitFehler | AnregungsFehler) or not isinstance(exc, Exception):
            exc.add_note(notiz)
            return
        raise AnregungsFehler(f"{_text(exc)}. {notiz}", alarm=True) from exc

    def _stoppe_sicher(self) -> StoppErgebnis:
        """Stoppweg: läuft in jedem Fehlerfall und ist selbst gegen Fehler gehärtet.

        Jeder Schritt, auch das Warten auf ``GESTOPPT``, wird einzeln abgesichert; ein Fehler (auch
        ``ZeitlimitFehler`` oder eine Unterbrechung wie ``KeyboardInterrupt``) hält die übrigen
        Schritte nicht an: ``GeneratorsOn = False`` samt Rücklesen wird immer versucht. Ist der
        Generator danach nicht sicher aus, ist der Zustand ``FEHLER`` mit Alarm. Die Unterbrechung
        wird im Ergebnis vermerkt und erst vom Aufrufer weitergereicht. Meldet nie selbst eine
        Ausnahme. Das Ergebnis steht danach in :attr:`letzter_stopp`.
        """
        if not self._fenster_versucht and not self._ausgabe_versucht:
            self._setze(AnregungsZustand.AUS)
            return StoppErgebnis(ok=True)
        self._setze(AnregungsZustand.STOPPEND)
        g = self._g
        lauf = _Stopplauf(self._aufruf)
        stop_gesendet = False
        gestoppt: bool | None = None
        aus_gelesen: bool | None = None
        if self._ausgabe_versucht:
            if self._start_offen:  # sofort abschalten, dann auf ein spätes Anlaufen achten
                self._generator_aus(lauf)
            stop_gesendet, gestoppt = self._stopp_runde(lauf)
            self._bewerte_offenen_start(lauf, gestoppt)
            aus_gelesen = self._generator_aus(lauf)  # immer, auch nach unterbrochenem Warten
            if gestoppt is not False:  # nach dem Abschalten erneut prüfen: Gerät weiter gestoppt?
                ok, z = lauf.schritt("zustand", g.zustand)
                gestoppt = ok and z is GeraeteZustand.GESTOPPT
                if not gestoppt:
                    lauf.fehler.append("Gerät nach dem Abschalten nicht (mehr) gestoppt")
        if gestoppt is False and not lauf.fehler:  # nie ok, wenn "gestoppt" nicht bestätigt ist
            lauf.fehler.append("Gerät nicht als gestoppt bestätigt")
        if not self._ausgabe_versucht or not lauf.fehler:
            lauf.schritt("schliesse_anregungsfenster", g.schliesse_anregungsfenster)
        ergebnis = StoppErgebnis(
            ok=not lauf.fehler,
            stop_gesendet=stop_gesendet,
            generator_aus_gelesen=aus_gelesen,
            gestoppt=gestoppt,
            fehler=tuple(lauf.fehler),
            warnungen=tuple(lauf.warnungen),
            zeitlimit=lauf.zeitlimit,
            unterbrechung=lauf.unterbrechung,
        )
        self.letzter_stopp = ergebnis
        if ergebnis.ok:
            self._fenster_versucht = False
            self._ausgabe_versucht = False
            self._setze(AnregungsZustand.AUS)
        else:
            self._setze(AnregungsZustand.FEHLER)
            self._melde_alarm(ergebnis)
        return ergebnis

    def _bewerte_offenen_start(self, lauf: _Stopplauf, gestoppt: bool | None) -> None:
        """``Start`` gesendet, aber nie aktiv gesehen: einmal als Fehler melden (Alarm).

        Die Messung (und mit ihr ein aktiver Generator) könnte noch anlaufen; das Fenster und das
        Stop-Recht bleiben deshalb. Bleibt das Gerät bei einem weiteren Stoppen noch einmal die
        ganze Frist gestoppt, gilt der Start als wirkungslos.
        """
        if not self._start_offen or lauf.fehler:
            return
        if self._start_zweifel and gestoppt:
            self._start_offen = self._start_zweifel = False
            return
        self._start_zweifel = True
        lauf.fehler.append(
            "Start der Dauermessung ungeklärt: Gerät weiter gestoppt, die Messung könnte noch "
            "anlaufen; PSV am Gerät prüfen, dann erneut stoppen"
        )

    def _stopp_runde(self, lauf: _Stopplauf) -> tuple[bool, bool | None]:
        """Sendet ``Stop`` und wartet bis ``GESTOPPT`` (Frist ``stop_frist_s``).

        Ist der Start noch offen, zählt ``GESTOPPT`` erst ``start_frist_s`` nach dem Start (beim
        zweiten Stoppen: nach dessen Beginn); läuft die Messung an, folgt ein weiterer ``Stop``.

        Auch das Warten ist abgesichert: Eine Unterbrechung (z. B. ``KeyboardInterrupt``) beendet
        nur das Warten, wird im Lauf vermerkt und später weitergereicht; der Aufrufer schaltet
        den Generator danach trotzdem ab.

        Returns
        -------
        tuple
            ``(Stop gesendet, GESTOPPT bestätigt)``; zweiter Wert ``None``: Warten unterbrochen,
            Zustand unbekannt (der Aufrufer prüft ihn nach dem Abschalten erneut).
        """
        g = self._g
        ok, gesendet = lauf.schritt("stoppe_anregung", g.stoppe_anregung)
        gesendet_ok = bool(ok and gesendet)
        beginn_ok, beginn_s = lauf.schritt("uhr", self._uhr.monotonic, direkt=True)
        if not beginn_ok or beginn_s is None:
            return gesendet_ok, None
        start_bis_s = (beginn_s if self._start_zweifel else self._start_s) + self._start_frist_s
        while True:
            ok_z, zustand = lauf.schritt("zustand", g.zustand)
            if not ok_z:
                return gesendet_ok, False
            jetzt_ok, jetzt_s = lauf.schritt("uhr", self._uhr.monotonic, direkt=True)
            if not jetzt_ok or jetzt_s is None:
                return gesendet_ok, None
            if zustand is GeraeteZustand.GESTOPPT:
                if not self._start_offen or jetzt_s >= start_bis_s:
                    return gesendet_ok, True
            elif self._start_offen:
                self._start_offen = False
                ok, erneut = lauf.schritt("stoppe_anregung", g.stoppe_anregung)
                gesendet_ok = gesendet_ok or bool(ok and erneut)
                beginn_s = jetzt_s
            if zustand is not GeraeteZustand.GESTOPPT and jetzt_s - beginn_s >= self._stop_frist_s:
                lauf.fehler.append(f"Stop greift nicht innerhalb von {self._stop_frist_s:g} s")
                return gesendet_ok, False
            warte_ok, _ = lauf.schritt("warten", lambda: self._uhr.sleep(self._poll_s), direkt=True)
            if not warte_ok:
                return gesendet_ok, None

    def _generator_aus(self, lauf: _Stopplauf) -> bool:
        """Schreibt ``GeneratorsOn = False`` (höchstens zweimal) und liest zurück.

        Fehler eines Versuchs, der durch den zweiten behoben wird, stehen als Warnung (nicht als
        Fehler) im Ergebnis; ein ``ZeitlimitFehler`` bleibt in jedem Fall erhalten.

        Returns
        -------
        bool
            ``True``, wenn ``GeneratorsOn = False`` gelesen wurde.
        """
        g = self._g
        gesammelt: list[str] = []
        for _versuch in range(2):
            lokal = lauf.neuer_versuch()
            lokal.schritt("schalte_signalausgabe(False)", lambda: g.schalte_signalausgabe(False))
            ok, lesung = lokal.schritt("lies_generator", g.lies_generator)
            gesammelt.extend(lokal.fehler)
            if ok and isinstance(lesung, GeneratorLesung) and lesung.signalausgabe_ein is False:
                lauf.warnungen.extend(gesammelt)
                return True
        lauf.fehler.extend(gesammelt)
        lauf.fehler.append(
            "GeneratorsOn nicht als aus bestätigt: Der Generator gibt vielleicht aus"
        )
        return False

    def _melde_alarm(self, stopp: StoppErgebnis) -> None:
        if self._alarm is None:
            return
        # Ein fehlschlagender Alarm darf den Stoppweg nicht beenden; der Fehler wird ohnehin laut
        # als AnregungsFehler bzw. ZeitlimitFehler gemeldet.
        with contextlib.suppress(Exception):
            self._alarm(
                "Anregung: Stoppweg unvollständig, der Generator gibt möglicherweise noch aus: "
                f"{stopp.text}"
            )


# --- Anregung im Messweg des Skripts (A5-3, ADR-051) --------------------------------------


@dataclass(frozen=True, kw_only=True)
class MessanregungsVorlauf:
    """Zurückgelesener Zustand unmittelbar vor ``ScanEx`` (für das Protokoll).

    Parameters
    ----------
    ist : GeneratorLesung
        Frische Lesung des Generators (``lies_generator``).
    stand : dict
        Rohwerte der Gruppe ``generator`` des Einstellungsstands (``aktiv``, ``amplitude_v``,
        ``generatoren_an``, ``anzahl``; ``None``: nicht gelesen).
    einstellungsstand : EinstellungsStand
        Der dabei gelesene vollständige Einstellungsstand (nicht im Protokollfeld).
    """

    ist: GeneratorLesung
    stand: dict[str, object]
    einstellungsstand: EinstellungsStand = field(compare=False, repr=False)

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form."""
        i = self.ist
        return {
            "generator": {
                "amplitude_v": i.amplitude_v,
                "offset_v": i.offset_v,
                "signalform": i.signalform,
                "einschwingzeit_s": i.einschwingzeit_s,
                "aktiv": i.aktiv,
                "signalausgabe_ein": i.signalausgabe_ein,
                "anzahl": i.anzahl,
                "nicht_lesbar": dict(i.nicht_lesbar),
            },
            "einstellungsstand": dict(self.stand),
        }


@dataclass(frozen=True, kw_only=True)
class NachlaufErgebnis:
    """Ergebnis des Nachlaufs :meth:`Messanregung.beende`.

    Parameters
    ----------
    ok : bool
        ``True``, wenn der Generator als aus gelesen, das Gerät als gestoppt bestätigt und das
        Fenster geschlossen ist (oder gar kein Fenster offen war).
    stop_gesendet : bool
        ``Stop`` wurde an einen noch laufenden Scan gesendet.
    generator_aus_gelesen : bool or None
        ``GeneratorsOn`` ist als aus gelesen (``None``: nicht geprüft, weil nichts offen war).
    gestoppt : bool or None
        Gerätezustand ``GESTOPPT`` bestätigt (``None``: nicht geprüft).
    fenster_geschlossen : bool
        Das Anregungsfenster ist zu.
    fehler : tuple of str
        Abweichungen je Schritt.
    warnungen : tuple of str
        Fehler von Schritten, die ein zweiter Versuch behoben hat.
    zeitlimit : ZeitlimitFehler or None
        Erster Zeitlimitfehler (hängender Aufruf).
    unterbrechung : BaseException or None
        Erste Unterbrechung (z. B. ``KeyboardInterrupt``).
    anlauf_offen : bool
        ``True``: Es ist nicht nachgewiesen, dass der Scan angelaufen ist; er könnte den Generator
        noch starten. ``ok`` ist dann ``False``.
    """

    ok: bool
    stop_gesendet: bool = False
    generator_aus_gelesen: bool | None = None
    gestoppt: bool | None = None
    fenster_geschlossen: bool = True
    anlauf_offen: bool = False
    fehler: tuple[str, ...] = ()
    warnungen: tuple[str, ...] = ()
    zeitlimit: ZeitlimitFehler | None = field(default=None, compare=False)
    unterbrechung: BaseException | None = field(default=None, compare=False)

    @property
    def text(self) -> str:
        """Alle Abweichungen als ein Text."""
        return "; ".join(self.fehler)

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form für das Protokoll."""
        return {
            "ok": self.ok,
            "stop_gesendet": self.stop_gesendet,
            "generator_aus_gelesen": self.generator_aus_gelesen,
            "gestoppt": self.gestoppt,
            "fenster_geschlossen": self.fenster_geschlossen,
            "anlauf_offen": self.anlauf_offen,
            "fehler": list(self.fehler),
            "warnungen": list(self.warnungen),
        }


class Messanregung:
    """Anregung für **eine** Messung: Vorbereiten, ``ScanEx``, Nachlauf (ADR-051).

    Skript: :meth:`bereite_vor` schreibt die Anregung. Oberfläche: :meth:`uebernimm` liest die aus
    der ``.set``. Prüfung vor dem Scan und Nachlauf sind gleich.

    Der Ablauf gehört der Steuerung; diese Klasse kapselt die Geräteschritte und den Nachlauf:

    1. :meth:`bereite_vor`: Fenster öffnen (Grenze = Minimum aus Freigabe und Konfiguration, nie
       über der Obergrenze), Generator lesen (genau einer, ``GeneratorsOn`` gelesen aus), Amplitude,
       Offset, ``Active = True`` (optional Einschwingzeit, Signalform) schreiben und
       zurücklesen, dann :meth:`pruefe_vor_scan` (frische Rücklesung).
    2. Die Steuerung startet ``ScanEx`` bei offenem Fenster; ``ScanEx`` startet den aktiven
       Generator selbst. ``GeneratorsOn = True`` und ``Start(Continuous)`` ruft diese Klasse nie
       auf.
    3. :meth:`beende` auf **jedem** Austrittspfad (idempotent, wirft nie): ``Stop`` an einen noch
       laufenden Scan, Warten auf ``GESTOPPT``, ``GeneratorsOn`` als aus lesen (sonst abschalten,
       höchstens zweimal, und zurücklesen), Zustand prüfen, Fenster schließen.

    Parameters
    ----------
    geraet : AnregungsGeraet
        Gerät mit Anregungsschnittstelle.
    uhr : Uhr
        Zeitquelle für die Frist des Nachlaufs.
    grenze_v : float
        Wirksame Amplitudengrenze in V (> 0, höchstens
        :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V`).
    aufruf : callable
        Wrapper für Geräteaufrufe (Dauermessung, Zeitlimit); Standard: direkter Aufruf.
    stop_frist_s, poll_s : float
        Frist und Pollintervall des Wartens auf ``GESTOPPT`` in s.
    """

    def __init__(
        self,
        geraet: AnregungsGeraet,
        *,
        uhr: Uhr,
        grenze_v: float,
        aufruf: Aufruf[object] = _ohne_wrapper,
        stop_frist_s: float = 10.0,
        poll_s: float = 0.2,
    ) -> None:
        if not isinstance(geraet, Anregungssteuerung):
            raise TypeError("geraet erfüllt die Schnittstelle Anregungssteuerung nicht")
        if not _endlich(grenze_v) or not 0 < grenze_v <= AMPLITUDE_OBERGRENZE_V:
            raise ValueError(
                f"grenze_v muss endlich, > 0 und höchstens {AMPLITUDE_OBERGRENZE_V:g} V sein, "
                f"erhalten {grenze_v!r}"
            )
        for name, wert in (("stop_frist_s", stop_frist_s), ("poll_s", poll_s)):
            if not _endlich(wert) or wert <= 0:
                raise ValueError(f"{name} muss endlich und > 0 sein, erhalten {wert!r}")
        self._g = geraet
        self._uhr = uhr
        self._grenze = float(grenze_v)
        self._aufruf = aufruf
        self._stop_frist_s = stop_frist_s
        self._poll_s = poll_s
        self._fenster_versucht = False
        self.letzte_lesung: GeneratorLesung | None = None  # Rohwerte für das Ereignisprotokoll

    @property
    def grenze_v(self) -> float:
        """Wirksame Amplitudengrenze in V."""
        return self._grenze

    @property
    def offen(self) -> bool:
        """``True``, solange ein Fenster geöffnet (oder zu öffnen versucht) wurde und offen ist."""
        return self._fenster_versucht

    def _a(self, methode: str, ausfuehren: Callable[[], _T]) -> _T:
        return cast(_T, self._aufruf(methode, ausfuehren))

    # --- Vorbereiten ----------------------------------------------------------------------

    def bereite_vor(self, auftrag: AnregungsAuftrag) -> MessanregungsVorlauf:
        """Öffnet das Fenster, schreibt und liest zurück; Ergebnis der frischen Rücklesung.

        Raises
        ------
        AnregungGesperrt
            Auftrag ungültig oder über der Grenze, Gerät nicht gestoppt, nicht genau ein
            Generator, ``GeneratorsOn`` nicht als aus gelesen (nichts wurde geschrieben).
        AnregungsFehler
            Rücklesen weicht ab (auch ``Active``, Offset, Signalform).
        ZeitlimitFehler
            Hängender Geräteaufruf; nie verschluckt.
        GeraeteFehler
            Fehler des Geräts (z. B. ``AbweichungFehler`` beim Rücklesen im Zugriff).

        Notes
        -----
        Bei jeder Ausnahme nach dem Öffnen bleibt das Fenster offen; der Aufrufer ruft
        :meth:`beende`.
        """
        Anregung._pruefe_auftrag(auftrag, self._grenze)
        self._oeffne_und_lies()
        g = self._g
        soll = GeneratorSoll(
            amplitude_v=float(auftrag.amplitude_v),
            offset_v=float(auftrag.offset_v),
            signalform=auftrag.signalform,
            einschwingzeit_s=auftrag.einschwingzeit_s,
            aktiv=True,
        )
        self._a("schreibe_generator", lambda: g.schreibe_generator(soll))
        return self.pruefe_vor_scan(auftrag)

    def _oeffne_und_lies(self) -> GeneratorLesung:
        """Fenster öffnen; verlangt gestoppt, genau einen Generator, ``GeneratorsOn`` aus."""
        g = self._g
        if self._a("zustand", g.zustand) is not GeraeteZustand.GESTOPPT:
            raise AnregungGesperrt(
                CODE_GERAET, "Gerät ist nicht gestoppt (fremde Aktivität): Anregung gesperrt"
            )
        self._fenster_versucht = True
        grenze = self._grenze
        self._a("oeffne_anregungsfenster", lambda: g.oeffne_anregungsfenster(grenze))
        lesung = self.letzte_lesung = self._a("lies_generator", g.lies_generator)
        self._pruefe_einzelner_generator(lesung)
        if lesung.signalausgabe_ein is not False:
            raise AnregungGesperrt(
                CODE_GENERATOR_AN,
                f"{ausgabe_text(lesung.signalausgabe_ein)}, wird abgeschaltet",
            )
        return lesung

    def uebernimm(self) -> AnregungsAuftrag:
        """Öffnet das Fenster und übernimmt die in PSV eingestellte Anregung, ohne zu schreiben.

        Für Messungen über die Oberfläche: Amplitude und Offset kommen aus der ``.set``. Es gelten
        dieselben Bedingungen wie bei :meth:`bereite_vor`; danach folgt :meth:`pruefe_vor_scan`
        mit dem zurückgegebenen Auftrag.

        Returns
        -------
        AnregungsAuftrag
            Gelesene Amplitude und gelesener Offset als Soll des Scans.

        Raises
        ------
        AnregungGesperrt
            Nicht lesbar, ungültig oder über der Grenze, Gerät nicht gestoppt, nicht genau ein
            Generator, ``GeneratorsOn`` nicht als aus gelesen.
        """
        lesung = self._oeffne_und_lies()
        if not _endlich(lesung.amplitude_v) or not _endlich(lesung.offset_v):
            raise AnregungGesperrt(
                CODE_AUFTRAG,
                nicht_lesbar_text(Amplitude=lesung.amplitude_v, Offset=lesung.offset_v),
            )
        assert lesung.amplitude_v is not None and lesung.offset_v is not None
        auftrag = AnregungsAuftrag(amplitude_v=lesung.amplitude_v, offset_v=lesung.offset_v)
        Anregung._pruefe_auftrag(auftrag, self._grenze)
        return auftrag

    @staticmethod
    def _pruefe_einzelner_generator(lesung: GeneratorLesung) -> None:
        if lesung.anzahl != 1:
            raise AnregungGesperrt(
                CODE_GENERATOR_ANZAHL,
                anzahl_text(lesung.anzahl),
            )

    def pruefe_vor_scan(self, auftrag: AnregungsAuftrag) -> MessanregungsVorlauf:
        """Frische Rücklesung unmittelbar vor ``ScanEx`` (Generator und Einstellungsstand).

        Verlangt: genau ein Generator, ``Active = True``, ``GeneratorsOn`` gelesen aus, Amplitude,
        Offset (und Einschwingzeit, Signalform, falls im Auftrag) gleich dem Soll
        (``REL_TOL_ZURUECKLESEN``), Amplitude plus Betrag des Offsets höchstens die Grenze, Gerät
        gestoppt; die lesbaren Rohwerte des Einstellungsstands dürfen dem nicht widersprechen.

        Raises
        ------
        AnregungsFehler
            Eine Bedingung ist verletzt (Text nennt Soll und Ist).
        AnregungGesperrt
            Nicht genau ein Generator.
        """
        g = self._g
        ist = self.letzte_lesung = self._a("lies_generator", g.lies_generator)
        stand = self._a("lies_einstellungsstand", g.lies_einstellungsstand)
        self._pruefe_einzelner_generator(ist)
        if ist.aktiv is not True:
            raise AnregungsFehler(
                "Generatorzustand (Active) nicht lesbar"
                if ist.aktiv is None
                else "Der Generator ist nicht mehr aktiv (Active)"
            )
        self._pruefe_ruecklesen_vor_scan(auftrag, ist)
        roh = generator_aus_stand(stand)
        if roh.aktiv is False:
            raise AnregungsFehler("Einstellungsstand: Der Generator ist nicht mehr aktiv (Active)")
        for name, soll_v, ist_v in (
            ("Amplitude", auftrag.amplitude_v, roh.amplitude_v),
            ("Offset", auftrag.offset_v, roh.offset_v),
        ):
            if ist_v is not None and not _gleich(soll_v, ist_v):
                soll_text, ist_text = spannungen_text(soll_v, ist_v)
                raise AnregungsFehler(
                    f"Einstellungsstand: {name} geändert: Soll {soll_text}, gelesen {ist_text}"
                )
        if roh.generatoren_an is True:
            raise AnregungsFehler(f"Einstellungsstand: {ausgabe_text(True)}")
        if self._a("zustand", g.zustand) is not GeraeteZustand.GESTOPPT:
            raise AnregungsFehler("Gerät ist vor dem Scan nicht mehr gestoppt")
        return MessanregungsVorlauf(
            ist=ist,
            stand={
                "aktiv": roh.aktiv,
                "amplitude_v": roh.amplitude_v,
                "generatoren_an": roh.generatoren_an,
                "anzahl": roh.anzahl,
            },
            einstellungsstand=stand,
        )

    def _pruefe_ruecklesen_vor_scan(self, auftrag: AnregungsAuftrag, ist: GeneratorLesung) -> None:
        # Ein Nicht-lesbar-Wert (None) ist nie gleich dem Soll (``_gleich``): fail-closed.
        Anregung._pruefe_ruecklesen(auftrag, ist, self._grenze)

    # --- Nachlauf -------------------------------------------------------------------------

    def beende(self, anlauf: ScanAnlauf | None = None) -> NachlaufErgebnis:
        """Nachlauf: ``Stop``, Generator als aus bestätigen, Fenster schließen (wirft nie).

        ``anlauf`` (M5): Ist der Scanstart noch nicht nachgewiesen, wartet der Nachlauf bis zur
        Anlauffrist weiter und sendet ``Stop`` erneut, sobald der Scan anläuft. Bleibt der Anlauf
        offen, wird trotzdem abgeschaltet, das Ergebnis ist aber nicht ``ok``.

        Läuft auf jedem Austrittspfad und ist gegen Fehler gehärtet wie der Stoppweg der Probe:
        Jeder Schritt wird einzeln abgesichert; auch nach einem Fehler wird ``GeneratorsOn`` gelesen
        und, wenn nicht aus, abgeschaltet. Bleibt eine Abweichung, bleibt das Fenster offen (nur
        Abschalten und Stop sind dann noch möglich) und :attr:`NachlaufErgebnis.ok` ist ``False``.
        Zeitlimit und Unterbrechung stehen im Ergebnis und werden vom Aufrufer behandelt.
        """
        if not self._fenster_versucht:
            return NachlaufErgebnis(ok=True)
        g = self._g
        lauf = _Stopplauf(self._aufruf)
        if anlauf is not None and anlauf.offen:
            anlauf.pruefe_datei()
            ok_v, vorher = lauf.neuer_versuch().schritt("zustand", g.zustand)
            anlauf.beobachte(vorher if ok_v else None)
        ok_s, gesendet = lauf.schritt("stoppe", g.stoppe)
        stop_gesendet = bool(ok_s and gesendet)
        gestoppt = self._warte_auf_gestoppt(lauf, anlauf)
        anlauf_offen = anlauf is not None and anlauf.offen
        if anlauf is not None and anlauf_offen:
            lauf.fehler.append(anlauf.text)
        aus_gelesen = self._generator_aus_bestaetigen(lauf)
        ok_z, zustand = lauf.schritt("zustand", g.zustand)
        gestoppt = ok_z and zustand is GeraeteZustand.GESTOPPT
        if not gestoppt:
            lauf.fehler.append("Gerät nach dem Abschalten nicht als gestoppt bestätigt")
        geschlossen = False
        if aus_gelesen and gestoppt and not lauf.fehler:
            geschlossen, _ = lauf.schritt(
                "schliesse_anregungsfenster", g.schliesse_anregungsfenster
            )
        ok = bool(aus_gelesen and gestoppt and geschlossen and not lauf.fehler)
        if ok:
            self._fenster_versucht = False
        return NachlaufErgebnis(
            ok=ok,
            stop_gesendet=stop_gesendet,
            generator_aus_gelesen=aus_gelesen,
            gestoppt=gestoppt,
            fenster_geschlossen=geschlossen,
            anlauf_offen=anlauf_offen,
            fehler=tuple(lauf.fehler),
            warnungen=tuple(lauf.warnungen),
            zeitlimit=lauf.zeitlimit,
            unterbrechung=lauf.unterbrechung,
        )

    def _warte_auf_gestoppt(
        self, lauf: _Stopplauf, anlauf: ScanAnlauf | None = None
    ) -> bool | None:
        """Wartet bis ``GESTOPPT`` (Frist ``stop_frist_s``); ``None``: Warten unterbrochen.

        Bei offenem Anlauf zählt ``GESTOPPT`` erst nach dessen Nachweis oder Frist; läuft der Scan
        dabei an, wird ``Stop`` erneut gesendet und die Frist beginnt neu.
        """
        g = self._g
        beginn_ok, beginn_s = lauf.schritt("uhr", self._uhr.monotonic, direkt=True)
        if not beginn_ok or beginn_s is None:
            return None
        while True:
            if anlauf is not None:
                anlauf.pruefe_datei()
            ok_z, zustand = lauf.schritt("zustand", g.zustand)
            if not ok_z:
                return False
            angelaufen = anlauf is not None and anlauf.beobachte(zustand)
            if anlauf is not None and anlauf.beruhigt:
                ok_b, beendet = lauf.schritt("bestaetige_scanende", lambda: bestaetige_scanende(g))
                anlauf.schliesse(beendet=bool(ok_b and beendet))
            wartet = anlauf is not None and anlauf.offen and not anlauf.abgelaufen
            if zustand is GeraeteZustand.GESTOPPT and not wartet:
                return True
            jetzt_ok, jetzt_s = lauf.schritt("uhr", self._uhr.monotonic, direkt=True)
            if not jetzt_ok or jetzt_s is None:
                return None
            if angelaufen:
                lauf.schritt("stoppe", g.stoppe)
                beginn_s = jetzt_s
            if zustand is not GeraeteZustand.GESTOPPT and (
                jetzt_s - beginn_s >= self._stop_frist_s
            ):
                lauf.fehler.append(f"Stop greift nicht innerhalb von {self._stop_frist_s:g} s")
                return False
            warte_ok, _ = lauf.schritt("warten", lambda: self._uhr.sleep(self._poll_s), direkt=True)
            if not warte_ok:
                return None

    def _generator_aus_bestaetigen(self, lauf: _Stopplauf) -> bool:
        """Liest ``GeneratorsOn``; nicht aus: abschalten (höchstens zweimal) und zurücklesen.

        Fehler eines Versuchs, den ein späterer behebt, stehen als Warnung. Ein
        ``ZeitlimitFehler`` bleibt in jedem Fall erhalten.
        """
        g = self._g
        gesammelt: list[str] = []
        for versuch in range(3):  # 0: nur lesen; 1 und 2: abschalten und zurücklesen
            lokal = lauf.neuer_versuch()
            if versuch > 0:
                lokal.schritt(
                    "schalte_signalausgabe(False)", lambda: g.schalte_signalausgabe(False)
                )
            ok, lesung = lokal.schritt("lies_generator", g.lies_generator)
            gesammelt.extend(lokal.fehler)
            if ok and isinstance(lesung, GeneratorLesung) and lesung.signalausgabe_ein is False:
                lauf.warnungen.extend(gesammelt)
                return True
        lauf.fehler.extend(gesammelt)
        lauf.fehler.append(
            "GeneratorsOn nicht als aus bestätigt: Der Generator gibt vielleicht aus"
        )
        return False
