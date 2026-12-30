"""Probe-Anregung: Fachlogik über der Sicherheitsschicht (PL-090 M9, R-092, ADR-035/036).

Dieses Modul **erweitert** die Zustandsmaschine :class:`~ldv_automation.ablauf.anregung.Anregung`
(M8), es ersetzt sie nicht: Jede Anregung läuft ausschließlich durch ``Anregung.starte`` und
``Anregung.stoppe``. Hier liegen

* :func:`probe_moeglich`: die Ausgrau-Bedingungen als reine Funktion (Hinweis für Oberfläche und
  Skript; die Sperren der Zustandsmaschine gelten unabhängig davon weiter),
* :class:`ProbeStatus`: Zustand der Probe für Zustandsbild, Skript und Messprotokoll
  (Feld ``anregung``, ``schema_version`` 4),
* :class:`ProbeLauf`: hält die :class:`Anregung` des Geräts, startet und stoppt sie, fragt im
  Takt Gerätezustand, Generator und Aussteuerung (``GetSignalAmplitudes``) ab und führt das
  Protokoll der Proben.

Läuft im Geräte-Thread (:class:`~ldv_automation.ablauf.steuerung.Steuerung`); Geräteaufrufe laufen
über den Wrapper der Steuerung (Dauermessung, :class:`ZeitlimitFehler`). Ein ``ZeitlimitFehler``
wird **nie** verschluckt: :class:`ProbeLauf` reicht ihn an die Steuerung weiter, die das Gerät als
unklar markiert.

Messpunkt und Laser: Die Software schreibt **keinen** Messpunkt und schaltet **keinen** Laser
(``SetSelectedMeasPoints``/``SetLaserOn`` bleiben verboten). Beides stellt der Nutzer in PSV
selbst ein. Der Messpunkt der Probe ist nur eine Angabe der Software für das Protokoll (1-basiert,
höchstens die vom Gerät gemeldete Anzahl); die Software prüft nicht, ob der Laser dort steht
(S-41, Nutzerentscheidung 2026-12-21).

Amplitudengrenze (S-40, Nutzerentscheidung 2026-12-21): Pflichteingabe je Start ohne Standardwert,
endlich, > 0 und höchstens die feste Obergrenze; eine Grenze der Konfiguration wirkt zusätzlich
(:func:`probe_grenze`, das Minimum gilt).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from ldv_automation.ablauf.anregung import (
    CODE_AMPLITUDE_MAX,
    CODE_OBERGRENZE,
    HINWEISE,
    Anregung,
    AnregungGesperrt,
    AnregungsAuftrag,
    AnregungsErgebnis,
    AnregungsFehler,
    AnregungsGeraet,
    AnregungsZustand,
    StoppErgebnis,
)
from ldv_automation.ablauf.einstellungen import Aufruf
from ldv_automation.ablauf.uhr import Uhr
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    ist_endliche_zahl,
    wert_text,
)
from ldv_automation.geraet.schnittstelle import (
    Aussteuerungsleser,
    AussteuerungsLesung,
    GeneratorLesung,
    GeraeteFehler,
    ZeitlimitFehler,
)
from ldv_automation.protokoll.messprotokoll import zeitstempel

CODE_NICHT_MOEGLICH = "probe_nicht_moeglich"
"""``ProbeStatus.code``, wenn :func:`probe_moeglich` die Probe ablehnt (kein Geräteaufruf)."""

PHASE_AUS = "aus"
PHASE_GESPERRT = "gesperrt"
PHASE_VORBEREITET = AnregungsZustand.VORBEREITET.value
PHASE_AUSGABE = AnregungsZustand.AUSGABE.value
PHASE_STOPPEND = AnregungsZustand.STOPPEND.value
PHASE_BEENDET = "beendet"
PHASE_FEHLER = "fehler"
PHASE_UNKLAR = "unklar"
"""Phasen von :attr:`ProbeStatus.phase`."""

MAX_PROBEN_PROTOKOLL = 50
"""Höchstzahl der Proben im Protokollfeld ``anregung`` (die letzten; darüber steht ein Hinweis)."""


# --- Ausgrau-Bedingungen ---------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ProbeVoraussetzungen:
    """Eingaben von :func:`probe_moeglich` (alle müssen erfüllt sein).

    Parameters
    ----------
    einstellungen_gesetzt : bool
        Einstellungen sind in dieser Verbindung gesetzt (letzte Anfrage ``gesetzt``) oder aus
        einer ``.set`` geladen und zurückgelesen.
    messpunkt_gesetzt : bool
        Ein Messpunkt ist gewählt.
    verbunden : bool
        Verbindung zum Gerät steht und das Gerät ist verwendbar.
    ruhe : bool
        Kein Durchgang, keine eigene Messung, keine laufende oder unvollständig gestoppte Probe.
    betriebssperre_gehalten : bool
        Die Betriebssperre (ADR-033) wird gehalten (bzw. ist für diese Betriebsart nicht nötig).

    Notes
    -----
    Die Amplitudengrenze gehört nicht dazu: Sie ist eine Pflichtangabe je Start (S-40) und wird
    dort geprüft (:func:`probe_grenze`).
    """

    einstellungen_gesetzt: bool
    messpunkt_gesetzt: bool
    verbunden: bool
    ruhe: bool
    betriebssperre_gehalten: bool


@dataclass(frozen=True)
class ProbeMoeglich:
    """Ergebnis von :func:`probe_moeglich`.

    Parameters
    ----------
    moeglich : bool
        ``True`` nur, wenn **alle** Bedingungen erfüllt sind (Button nicht ausgegraut).
    gruende : tuple of str
        Alle nicht erfüllten Bedingungen als Klartext (leer, wenn möglich).
    """

    moeglich: bool
    gruende: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        """Gründe als ein Text (leer, wenn möglich)."""
        return "; ".join(self.gruende)


@dataclass(frozen=True)
class ProbeGrenze:
    """Ergebnis von :func:`probe_grenze`.

    Parameters
    ----------
    wert_v : float or None
        Wirksame Amplitudengrenze in V; ``None``: gesperrt.
    grund : str
        Klartext der Sperre (leer, wenn ``wert_v`` gesetzt ist).
    code : str or None
        ``CODE_AMPLITUDE_MAX`` (fehlt oder ungültig) bzw. ``CODE_OBERGRENZE``.
    """

    wert_v: float | None
    grund: str = ""
    code: str | None = None


def probe_grenze(eingabe_v: object, konfig_max_v: float | None = None) -> ProbeGrenze:
    """Wirksame Amplitudengrenze der Probe aus Pflichteingabe und Konfiguration (S-40).

    Es wird nie ein Wert ergänzt: Ohne gültige Eingabe gibt es keine Grenze, auch wenn die
    Konfiguration eine nennt. Eine Eingabe über der festen Obergrenze wird abgelehnt, nicht
    gekürzt.

    Parameters
    ----------
    eingabe_v : object
        Vom Nutzer eingegebene Grenze in V (``None``: keine Eingabe).
    konfig_max_v : float or None
        ``generator_amplitude_max_v`` der Konfiguration in V; gesetzt gilt das Minimum.

    Returns
    -------
    ProbeGrenze
        Grenze oder Grund der Sperre.
    """
    if eingabe_v is None:
        return ProbeGrenze(
            None,
            "Amplitudengrenze der Probe fehlt (Pflichtangabe ohne Standardwert, höchstens "
            f"{AMPLITUDE_OBERGRENZE_V:g} V)",
            CODE_AMPLITUDE_MAX,
        )
    if not isinstance(eingabe_v, int | float) or not ist_endliche_zahl(eingabe_v) or eingabe_v <= 0:
        return ProbeGrenze(
            None,
            f"Amplitudengrenze der Probe ungültig ({wert_text(eingabe_v)}): endliche Zahl > 0 in V "
            "nötig",
            CODE_AMPLITUDE_MAX,
        )
    if eingabe_v > AMPLITUDE_OBERGRENZE_V:
        return ProbeGrenze(
            None,
            f"Amplitudengrenze der Probe {eingabe_v!r} V überschreitet die feste Obergrenze "
            f"{AMPLITUDE_OBERGRENZE_V:g} V",
            CODE_OBERGRENZE,
        )
    grenze = float(eingabe_v)
    return ProbeGrenze(grenze if konfig_max_v is None else min(grenze, float(konfig_max_v)))


def probe_moeglich(v: ProbeVoraussetzungen) -> ProbeMoeglich:
    """Sagt, ob die Probe-Anregung jetzt angeboten werden darf (Ausgrau-Bedingungen, R-092).

    Reine Funktion der Eingaben, ohne Geräteaufruf. Sie ist nur der **Hinweis** für Oberfläche und
    Skript und der frühe Abbruch ohne Geräteaufruf; die Sperren von
    :meth:`~ldv_automation.ablauf.anregung.Anregung.starte` gelten unabhängig davon und werden bei
    jedem Start erneut geprüft (kein Weg an der Zustandsmaschine vorbei). Die Amplitudengrenze ist
    keine Bedingung hier, sondern Pflichtangabe des Starts (:func:`probe_grenze`).

    Parameters
    ----------
    v : ProbeVoraussetzungen
        Zustand der fünf Bedingungen.

    Returns
    -------
    ProbeMoeglich
        ``moeglich`` nur ohne einen einzigen Grund; sonst alle Gründe.
    """
    gruende: list[str] = []
    if not v.einstellungen_gesetzt:
        gruende.append("Einstellungen sind nicht gesetzt (setzen oder .set laden und zurücklesen)")
    if not v.messpunkt_gesetzt:
        gruende.append("kein Messpunkt gewählt")
    if not v.verbunden:
        gruende.append("nicht mit einem verwendbaren Gerät verbunden")
    if not v.ruhe:
        gruende.append("Durchgang, Messung oder Probe-Anregung aktiv (keine Ruhe)")
    if not v.betriebssperre_gehalten:
        gruende.append("Betriebssperre nicht gehalten (ADR-033)")
    return ProbeMoeglich(moeglich=not gruende, gruende=tuple(gruende))


# --- Haken, Status ---------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ProbeHaken:
    """Von außen injizierte Prüfungen (ohne sie bleibt die Anregung gesperrt).

    Parameters
    ----------
    sperre_gehalten : callable or None
        Liefert, ob die Betriebssperre (ADR-033) gehalten wird bzw. nicht nötig ist.
        ``None``: gesperrt.
    """

    sperre_gehalten: Callable[[], bool] | None = None


def _auftrag_dict(a: AnregungsAuftrag) -> dict[str, object]:
    return {
        "amplitude_v": a.amplitude_v,
        "offset_v": a.offset_v,
        "signalform": a.signalform,
        "einschwingzeit_s": a.einschwingzeit_s,
        "von_hz": a.von_hz,
        "bis_hz": a.bis_hz,
    }


def _stopp_dict(s: StoppErgebnis) -> dict[str, object]:
    return {
        "ok": s.ok,
        "stop_gesendet": s.stop_gesendet,
        "generator_aus_gelesen": s.generator_aus_gelesen,
        "gestoppt": s.gestoppt,
        "fehler": list(s.fehler),
        "warnungen": list(s.warnungen),
    }


def _generator_dict(g: GeneratorLesung) -> dict[str, object]:
    return {
        "signalausgabe_ein": g.signalausgabe_ein,
        "aktiv": g.aktiv,
        "amplitude_v": g.amplitude_v,
        "offset_v": g.offset_v,
        "signalform": g.signalform,
        "nicht_lesbar": dict(g.nicht_lesbar),
    }


@dataclass(frozen=True, kw_only=True)
class ProbeStatus:
    """Zustand der Probe-Anregung für Zustandsbild, Skript und Protokoll.

    Parameters
    ----------
    anfrage : int
        Laufende Nummer der Probe (0: noch keine).
    phase : str
        ``aus``, ``gesperrt`` (abgelehnt, nichts am Gerät geschehen), ``vorbereitet``,
        ``ausgabe`` (Generator gibt aus), ``stoppend``, ``beendet`` (Generator als aus
        bestätigt), ``fehler`` (Start gescheitert oder Stoppweg unvollständig: Generator
        möglicherweise noch an) oder ``unklar`` (hängender Aufruf, Gerät verloren).
    ok : bool
        ``False`` bei ``gesperrt``, ``fehler`` und ``unklar``.
    meldung : str or None
        Klartext zu Ablehnung, Fehler oder Hinweis.
    code : str or None
        Grund einer Sperre (``anregung.CODE_*`` bzw. :data:`CODE_NICHT_MOEGLICH`).
    messpunkt : int or None
        Angegebener Messpunkt (1-basiert) der Probe; die Software setzt ihn nicht in PSV.
    auftrag : AnregungsAuftrag or None
        Sollwerte der Probe.
    amplitude_max_v : float or None
        Wirksame Amplitudengrenze beim Start (Minimum aus Eingabe und Konfiguration).
    amplitude_max_eingabe_v : float or None
        Vom Nutzer für diesen Start eingegebene Grenze in V (S-40); ``None``: fehlte oder war
        keine endliche Zahl.
    ergebnis : AnregungsErgebnis or None
        Zurückgelesener Zustand beim Start der Ausgabe.
    stopp : StoppErgebnis or None
        Ergebnis des Stoppwegs.
    generator : GeneratorLesung or None
        Letzte Lesung des Generators im Takt.
    aussteuerung : AussteuerungsLesung or None
        Letzte Lesung der Aussteuerung im Takt (``GetSignalAmplitudes``).
    aussteuerung_max_prozent : float or None
        Größter gelesener Pegel seit dem Start.
    aussteuerung_fehler : str or None
        Grund, warum die Aussteuerung nicht lesbar war.
    zeit_start, zeit_stopp, zeit : datetime or None
        Start, Ende und letzte Aktualisierung.
    hinweise : tuple of str
        Nicht prüfbare Punkte (:data:`~ldv_automation.ablauf.anregung.HINWEISE`).
    """

    anfrage: int = 0
    phase: str = PHASE_AUS
    ok: bool = True
    meldung: str | None = None
    code: str | None = None
    messpunkt: int | None = None
    auftrag: AnregungsAuftrag | None = None
    amplitude_max_v: float | None = None
    amplitude_max_eingabe_v: float | None = None
    ergebnis: AnregungsErgebnis | None = None
    stopp: StoppErgebnis | None = None
    generator: GeneratorLesung | None = None
    aussteuerung: AussteuerungsLesung | None = None
    aussteuerung_max_prozent: float | None = None
    aussteuerung_fehler: str | None = None
    zeit_start: datetime | None = None
    zeit_stopp: datetime | None = None
    zeit: datetime | None = None
    hinweise: tuple[str, ...] = HINWEISE

    @property
    def laeuft(self) -> bool:
        """``True``, solange der Generator ausgibt (Phase ``ausgabe``)."""
        return self.phase == PHASE_AUSGABE

    def als_dict(self) -> dict[str, object]:
        """JSON-fähige Form für Ereignis, Zustandsbild und Messprotokoll."""

        def zeit(wert: datetime | None) -> dict[str, str] | None:
            return zeitstempel(wert) if wert is not None else None

        return {
            "anfrage": self.anfrage,
            "phase": self.phase,
            "ok": self.ok,
            "meldung": self.meldung,
            "code": self.code,
            "messpunkt": self.messpunkt,
            "auftrag": _auftrag_dict(self.auftrag) if self.auftrag is not None else None,
            "amplitude_max_v": self.amplitude_max_v,
            "amplitude_max_eingabe_v": self.amplitude_max_eingabe_v,
            "start_ergebnis": self.ergebnis.als_dict() if self.ergebnis is not None else None,
            "stopp": _stopp_dict(self.stopp) if self.stopp is not None else None,
            "generator": _generator_dict(self.generator) if self.generator is not None else None,
            "aussteuerung": (
                self.aussteuerung.als_dict() if self.aussteuerung is not None else None
            ),
            "aussteuerung_max_prozent": self.aussteuerung_max_prozent,
            "aussteuerung_fehler": self.aussteuerung_fehler,
            "zeit_start": zeit(self.zeit_start),
            "zeit_stopp": zeit(self.zeit_stopp),
            "zeit": zeit(self.zeit),
            "hinweise": list(self.hinweise),
        }

    def protokollsatz(self) -> dict[str, object]:
        """Eintrag für das Protokollfeld ``anregung.proben`` (ohne flüchtige Lesungen)."""
        daten = self.als_dict()
        for feld in ("generator", "aussteuerung", "aussteuerung_fehler", "zeit"):
            daten.pop(feld)
        daten["aussteuerung_ueber_maximalpegel"] = (
            self.aussteuerung_max_prozent is not None and self.aussteuerung_max_prozent > 100.0
        )
        return daten


def _text(exc: BaseException) -> str:
    return exc.text if isinstance(exc, GeraeteFehler) else (str(exc) or type(exc).__name__)


def _sicher_sperre(pruefung: Callable[[], bool] | None) -> Callable[[], bool] | None:
    """Eine fehlerhafte Prüfung der Betriebssperre sperrt (fail-closed), sie wirft nie."""
    if pruefung is None:
        return None

    def sicher() -> bool:
        try:
            return bool(pruefung())
        except Exception:
            return False

    return sicher


def _zahl_oder_none(wert: object) -> float | None:
    """Endliche Zahl als ``float`` (JSON-fähig für das Protokoll), sonst ``None``."""
    return float(wert) if ist_endliche_zahl(wert) else None


# --- Lauf ------------------------------------------------------------------------------------


class ProbeLauf:
    """Hält die Anregung eines Geräts und führt Start, Takt, Stopp und Protokoll der Proben.

    Parameters
    ----------
    uhr : Uhr
        Zeitquelle.
    aufruf : callable
        Wrapper der Geräteaufrufe (Dauermessung, Zeitlimit).
    alarm : callable
        Alarmmeldung (R-025) bei unvollständigem Stoppweg bzw. hängendem Aufruf.
    poll_s, stop_frist_s, start_frist_s : float
        Takt und Fristen in s (wie :class:`~ldv_automation.ablauf.anregung.Anregung`).
    """

    def __init__(
        self,
        *,
        uhr: Uhr,
        aufruf: Aufruf[object],
        alarm: Callable[[str], None],
        poll_s: float,
        stop_frist_s: float,
        start_frist_s: float = 5.0,
    ) -> None:
        self._uhr = uhr
        self._aufruf = aufruf
        self._alarm = alarm
        self._poll_s = poll_s
        self._stop_frist_s = stop_frist_s
        self._start_frist_s = start_frist_s
        self._anregung: Anregung | None = None
        self._status = ProbeStatus()
        self._naechster_s = 0.0
        self._messpunkt: int | None = None
        self._proben: dict[int, dict[str, object]] = {}
        self._verworfen = 0

    # --- Lesen --------------------------------------------------------------------------

    @property
    def status(self) -> ProbeStatus:
        """Letzter Status (unveränderlich)."""
        return self._status

    @property
    def messpunkt(self) -> int | None:
        """Messpunkt der laufenden bzw. zuletzt gestarteten Probe."""
        return self._messpunkt

    @property
    def zustand(self) -> AnregungsZustand:
        """Zustand der Zustandsmaschine (``AUS`` ohne Anregung)."""
        return self._anregung.zustand if self._anregung is not None else AnregungsZustand.AUS

    @property
    def aktiv(self) -> bool:
        """``True``, solange die Anregung nicht ``AUS`` ist (auch ``FEHLER``, Fenster offen)."""
        return self.zustand is not AnregungsZustand.AUS

    @property
    def laeuft(self) -> bool:
        """``True``, solange der Generator ausgibt."""
        return self.zustand is AnregungsZustand.AUSGABE

    @property
    def letzter_stopp(self) -> StoppErgebnis | None:
        """Ergebnis des letzten Stoppwegs der aktuellen Anregung (``None``: keiner gelaufen)."""
        return self._anregung.letzter_stopp if self._anregung is not None else None

    def protokoll(self) -> dict[str, object] | None:
        """Feld ``anregung`` des Messprotokolls (``None``: keine Probe in dieser Verbindung)."""
        if not self._proben and self._verworfen == 0:
            return None
        proben = [self._proben[k] for k in sorted(self._proben)]
        daten: dict[str, object] = {"proben": proben, "hinweise": list(HINWEISE)}
        if self._verworfen:
            daten["aeltere_proben_verworfen"] = self._verworfen
        return daten

    # --- Verwalten ----------------------------------------------------------------------

    def neue_verbindung(self) -> None:
        """Vergisst Proben und Status einer früheren Verbindung (nur ohne aktive Anregung)."""
        if self.aktiv:
            raise RuntimeError("ProbeLauf: neue_verbindung bei aktiver Anregung")
        self._anregung = None
        self._status = ProbeStatus()
        self._proben = {}
        self._verworfen = 0
        self._messpunkt = None

    def _setze(self, status: ProbeStatus, *, protokoll: bool = False) -> ProbeStatus:
        status = replace(status, zeit=self._uhr.jetzt())
        self._status = status
        if protokoll:
            self._proben[status.anfrage] = status.protokollsatz()
            while len(self._proben) > MAX_PROBEN_PROTOKOLL:
                del self._proben[min(self._proben)]
                self._verworfen += 1
        return status

    # --- Start --------------------------------------------------------------------------

    def lehne_ab(
        self,
        anfrage: int,
        *,
        code: str,
        meldung: str,
        messpunkt: int | None,
        auftrag: AnregungsAuftrag | None,
        amplitude_max_eingabe_v: object = None,
    ) -> ProbeStatus:
        """Lehnt eine Probe ab, ohne das Gerät anzusprechen (Phase ``gesperrt``)."""
        return self._setze(
            ProbeStatus(
                anfrage=anfrage,
                phase=PHASE_GESPERRT,
                ok=False,
                meldung=meldung,
                code=code,
                messpunkt=messpunkt,
                auftrag=auftrag,
                amplitude_max_eingabe_v=_zahl_oder_none(amplitude_max_eingabe_v),
                zeit_start=self._uhr.jetzt(),
                zeit_stopp=self._uhr.jetzt(),
            ),
            protokoll=True,
        )

    def starte(
        self,
        geraet: AnregungsGeraet,
        auftrag: AnregungsAuftrag,
        *,
        anfrage: int,
        messpunkt: int,
        amplitude_max_eingabe_v: float | None,
        konfig_max_v: float | None,
        haken: ProbeHaken,
    ) -> ProbeStatus:
        """Startet die Probe über :meth:`Anregung.starte` (alle Sperren der Zustandsmaschine).

        Die Grenze bildet :func:`probe_grenze` aus der Pflichteingabe und der Konfiguration; ohne
        gültige Eingabe wird ohne Geräteaufruf abgelehnt.

        Raises
        ------
        ZeitlimitFehler
            Hängender Geräteaufruf (Gerät unklar); nie verschluckt.
        """
        grenze = probe_grenze(amplitude_max_eingabe_v, konfig_max_v)
        if grenze.wert_v is None and not self.aktiv:
            return self.lehne_ab(
                anfrage,
                code=grenze.code or CODE_AMPLITUDE_MAX,
                meldung=f"{grenze.grund}: Anregung gesperrt",
                messpunkt=messpunkt,
                auftrag=auftrag,
                amplitude_max_eingabe_v=amplitude_max_eingabe_v,
            )
        amplitude_max_v = grenze.wert_v
        if self._anregung is None or self.zustand is AnregungsZustand.AUS:
            self._messpunkt = messpunkt
            self._anregung = Anregung(
                geraet,
                uhr=self._uhr,
                amplitude_max_v=amplitude_max_v,
                sperre_gehalten=_sicher_sperre(haken.sperre_gehalten),
                alarm=self._alarm,
                aufruf=self._aufruf,
                stop_frist_s=self._stop_frist_s,
                start_frist_s=self._start_frist_s,
                poll_s=self._poll_s,
            )
        anregung = self._anregung
        zeit_start = self._uhr.jetzt()
        basis = ProbeStatus(
            anfrage=anfrage,
            messpunkt=messpunkt,
            auftrag=auftrag,
            amplitude_max_v=amplitude_max_v,
            amplitude_max_eingabe_v=_zahl_oder_none(amplitude_max_eingabe_v),
            zeit_start=zeit_start,
        )
        self._naechster_s = self._uhr.monotonic() + self._poll_s
        try:
            ergebnis = anregung.starte(auftrag)
        except AnregungGesperrt as exc:
            phase = PHASE_FEHLER if anregung.zustand is AnregungsZustand.FEHLER else PHASE_GESPERRT
            return self._setze(
                replace(
                    basis,
                    phase=phase,
                    ok=False,
                    code=exc.code,
                    meldung=exc.text,
                    zeit_stopp=self._uhr.jetzt(),
                ),
                protokoll=True,
            )
        except ZeitlimitFehler:
            raise
        except (AnregungsFehler, GeraeteFehler) as exc:
            return self._setze(
                replace(
                    basis,
                    phase=PHASE_FEHLER,
                    ok=False,
                    meldung=_text(exc),
                    zeit_stopp=self._uhr.jetzt(),
                ),
                protokoll=True,
            )
        return self._setze(replace(basis, phase=PHASE_AUSGABE, ergebnis=ergebnis), protokoll=True)

    # --- Takt ---------------------------------------------------------------------------

    def takt(self, geraet: AnregungsGeraet) -> ProbeStatus | None:
        """Fragt in ``AUSGABE`` im Takt Gerätezustand, Generator und Aussteuerung ab.

        Endet die Dauermessung von selbst (z. B. in PSV gestoppt), läuft der Stoppweg.

        Returns
        -------
        ProbeStatus or None
            Neuer Status, ``None``, wenn nichts zu tun war (keine Ausgabe oder noch nicht
            fällig).

        Raises
        ------
        ZeitlimitFehler
            Hängender Geräteaufruf; nie verschluckt.
        """
        anregung = self._anregung
        if anregung is None or anregung.zustand is not AnregungsZustand.AUSGABE:
            return None
        jetzt_s = self._uhr.monotonic()
        if jetzt_s < self._naechster_s:
            return None
        self._naechster_s = jetzt_s + self._poll_s
        try:
            laeuft = anregung.pruefe_laeuft()
        except ZeitlimitFehler:
            raise
        except (AnregungsFehler, GeraeteFehler) as exc:
            return self._ende(PHASE_FEHLER, ok=False, meldung=_text(exc))
        if not laeuft:
            return self._ende(
                PHASE_BEENDET,
                ok=True,
                meldung=(
                    "Die Dauermessung endete von selbst (z. B. in PSV gestoppt); der Generator "
                    "ist als aus bestätigt"
                ),
            )
        meldung: list[str] = []
        generator = self._status.generator
        try:
            generator = self._aufruf("lies_generator", geraet.lies_generator)  # type: ignore[assignment]
        except ZeitlimitFehler:
            raise
        except GeraeteFehler as exc:
            meldung.append(f"Generator nicht lesbar: {exc.text}")
        if generator is not None and generator.signalausgabe_ein is not True:
            meldung.append(
                f"GeneratorsOn ist {generator.signalausgabe_ein!r} (in PSV abgeschaltet?)"
            )
        aussteuerung = self._status.aussteuerung
        fehler: str | None = None
        maximum = self._status.aussteuerung_max_prozent
        if isinstance(geraet, Aussteuerungsleser):
            try:
                aussteuerung = self._aufruf("lies_aussteuerung", geraet.lies_aussteuerung)  # type: ignore[assignment]
            except ZeitlimitFehler:
                raise
            except GeraeteFehler as exc:
                fehler = exc.text
            else:
                wert = aussteuerung.max_prozent if aussteuerung is not None else None
                if wert is not None and (maximum is None or wert > maximum):
                    maximum = wert
        else:
            fehler = "Gerät kann die Aussteuerung nicht lesen"
        return self._setze(
            replace(
                self._status,
                generator=generator,
                aussteuerung=aussteuerung,
                aussteuerung_max_prozent=maximum,
                aussteuerung_fehler=fehler,
                meldung="; ".join(meldung) if meldung else self._status.meldung,
            ),
            protokoll=True,
        )

    # --- Stopp --------------------------------------------------------------------------

    def stoppe(self, grund: str | None = None) -> ProbeStatus:
        """Stoppt die Probe über :meth:`Anregung.stoppe` (idempotent: ohne Anregung nichts).

        Returns
        -------
        ProbeStatus
            ``beendet`` bei bestätigtem Stoppweg, sonst ``fehler`` (Generator möglicherweise
            noch an, Alarm ausgelöst); ohne aktive Anregung der unveränderte letzte Status.

        Raises
        ------
        ZeitlimitFehler
            Hängender Geräteaufruf; nie verschluckt.
        BaseException
            Eine Unterbrechung im Stoppweg (z. B. ``KeyboardInterrupt``) wird weitergereicht,
            nachdem der Stoppweg zu Ende gelaufen ist.
        """
        anregung = self._anregung
        if anregung is None or anregung.zustand is AnregungsZustand.AUS:
            return self._status
        try:
            stopp = anregung.stoppe()
        except ZeitlimitFehler:
            raise
        except AnregungsFehler as exc:
            return self._ende(PHASE_FEHLER, ok=False, meldung=exc.text)
        return self._ende(PHASE_BEENDET, ok=True, meldung=grund, stopp=stopp)

    def _ende(
        self,
        phase: str,
        *,
        ok: bool,
        meldung: str | None,
        stopp: StoppErgebnis | None = None,
    ) -> ProbeStatus:
        return self._setze(
            replace(
                self._status,
                phase=phase,
                ok=ok,
                meldung=meldung,
                stopp=stopp if stopp is not None else self._status.stopp,
                zeit_stopp=self._uhr.jetzt(),
            ),
            protokoll=True,
        )

    def haenger(
        self, text: str, *, aus_gelesen: bool = False, stopp: StoppErgebnis | None = None
    ) -> ProbeStatus:
        """Hängender Geräteaufruf: Anregung wird verworfen, Alarm, Phase ``unklar``.

        Das Gerät wird danach nicht mehr angesprochen; ob der Generator noch ausgibt, ist
        unbekannt (PSV am Gerät prüfen, Betriebssperre bleibt gesetzt). ``aus_gelesen``: Der eine
        Abschaltversuch nach einem zu langsamen Aufruf hat den Generator als aus gelesen
        (Nutzerentscheid 2026-12-24); Alarm und Phase bleiben. ``stopp``: Ergebnis dieses Versuchs
        für das Protokoll.
        """
        generator = (
            "Der Generator wurde zuletzt als aus gelesen"
            if aus_gelesen
            else "Der Generator gibt möglicherweise noch aus"
        )
        meldung = f"Geräteaufruf hängt: {text}. {generator}: PSV am Gerät prüfen"
        with_alarm = aus_gelesen or (
            self._anregung is not None and self._anregung.zustand is not AnregungsZustand.AUS
        )
        self._anregung = None
        if with_alarm:
            self._alarm(f"Anregung: {meldung}")
        return self._ende(PHASE_UNKLAR, ok=False, meldung=meldung, stopp=stopp)
