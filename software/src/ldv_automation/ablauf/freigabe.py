"""Freigabe für echte Messungen aus einem Skript ohne Person (R-081, N6, Paket A5-1, ADR-042).

Bei einer Messung aus der Oberfläche bestätigt eine Person den Durchgang (Dialog „Durchgang
starten“). Im Skriptweg ersetzt die **Freigabe** diese Bestätigung: Das Skript erklärt
ausdrücklich, dass der Aufbau geprüft ist (:class:`SkriptFreigabe`). Die Freigabe wird an eine
Messreihe gebunden (:class:`FreigabeNachweis`: erste Messung und Warteschlange), gilt für
**einen** Durchgang und ist kein Konfigurationsschalter und keine Konsoleneingabe (N6: „jeder mit
Zugang zum Messrechner darf Skripte nutzen“).

Dieses Modul ist rein (kein Gerät, kein Thread, keine Uhr): :func:`pruefe_freigabe` bewertet die
Freischaltbedingungen anhand einer :class:`FreigabeLage` und meldet **jede einzeln** mit Text.
Dieselbe Funktion läuft zweimal, in der Sitzung (sofort, mit Fehlermeldung) und im Geräte-Thread
der Steuerung (erneut, gegen Änderungen nach der ersten Prüfung; Muster ADR-016).

Sicherheitsgrenze: Die Freigabe schützt vor Versehen, nicht vor Absicht. Wer ``Sitzung`` oder
``Steuerung`` direkt bedient, muss eine gültige Freigabe vorweisen; wer den Quelltext ändert,
kann sie umgehen. Das steht so in der Dokumentation (SK-3, B5).

Gelesene Quellen der Freischaltbedingungen: PSV-Verbindung (``GeraeteInfo``), Messdaten-Ordner,
Betriebssperre (ADR-033), Warteschlange (Bindung an die erste Messung) und, bei Messungen mit
Anregung, die Deckung durch die Freigabe (:func:`pruefe_messanregung`, ADR-051).

Anregung im Messweg (A5-3, ADR-051): Die Freigabe erklärt sie ausdrücklich
(``anregung_erlaubt=True``) und nennt die Amplitudengrenze **ohne Standardwert**
(``anregung_amplitude_max_v``); die Obergrenze des Codes ist
:data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V`.

Messungen über die Oberfläche (Nutzerentscheid 2026-12-30, ändert S-33): Die Person nennt im
Startdialog die Amplitudengrenze (:class:`OberflaechenFreigabe`); Obergrenze, Senkung durch die
Konfiguration (:func:`anregung_grenze_v`) und Nachlauf sind dieselben wie im Skriptweg.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from ldv_automation.ablauf.fehlerstrategie import FehlerArt
from ldv_automation.ablauf.generatortext import spannung_text, ueber_grenze_text
from ldv_automation.ablauf.geraetestand import GeneratorStand
from ldv_automation.domaene.einstellungen import EINSTELLUNGSKATALOG
from ldv_automation.domaene.eintraege import Messung, pruefe_unicode
from ldv_automation.domaene.parameter import (
    AMPLITUDE_OBERGRENZE_V,
    ParameterWert,
    ist_endliche_zahl,
    trenne_anregung,
    wert_text,
)

MAX_WIEDERHOLUNGEN_SKRIPT = 2
"""Höchstzahl der Wiederholungen **je Messung** bei echter Messung aus dem Skript (N6, R-081)."""

WIEDERHOLBAR_SKRIPT: frozenset[FehlerArt] = frozenset(
    {FehlerArt.GERAET, FehlerArt.ZEITLIMIT, FehlerArt.KEINE_DATEI}
)
"""Fehlerarten, nach denen eine Skript-Messung wiederholt werden darf (Entscheidung 2026-12-16).

Alle übrigen Arten, vor allem die aus ``IMMER_ANHALTEN``, führen zum Abbruch des Durchgangs."""

BEMERKUNG_MAX_ZEICHEN = 500
"""Längster Freitext einer Freigabe."""

SCHLUESSEL_AMPLITUDE = "generator.amplitude_v"
SCHLUESSEL_OFFSET = "generator.offset_v"
SCHLUESSEL_SIGNALFORM = "generator.signalform"
SCHLUESSEL_EINSCHWINGZEIT = "generator.einschwingzeit_s"
ANREGUNG_PFLICHT = (SCHLUESSEL_AMPLITUDE, SCHLUESSEL_OFFSET)
"""Pflichtschlüssel einer Messung mit Anregung (beide ausdrücklich, Offset auch 0.0)."""
ANREGUNG_ZULAESSIG = frozenset(
    {SCHLUESSEL_AMPLITUDE, SCHLUESSEL_OFFSET, SCHLUESSEL_SIGNALFORM, SCHLUESSEL_EINSCHWINGZEIT}
)
"""Im Skript-Messweg setzbare ``generator.*``-Schlüssel; alle übrigen sind nicht setzbar."""


class FreigabeAbgelehnt(ValueError):  # noqa: N818  (fachlicher Name)
    """Eine Freischaltbedingung ist nicht erfüllt; ``fehlend`` nennt jede einzeln mit Text."""

    def __init__(self, fehlend: tuple[str, ...]) -> None:
        super().__init__(
            "Messen aus dem Skript nicht freigegeben: " + "; ".join(fehlend)
            if fehlend
            else "Messen aus dem Skript nicht freigegeben"
        )
        self.fehlend = fehlend


class AnregungsFreigabe(Protocol):
    """Was der Messweg für die Amplitudengrenze braucht (Skript und Oberfläche)."""

    @property
    def anregung_erlaubt(self) -> bool:
        """``True``: Anregung ist ausdrücklich erklärt."""

    @property
    def anregung_amplitude_max_v(self) -> float | None:
        """Angegebene Amplitudengrenze in V."""


def grenze_gueltig(grenze_v: object) -> bool:
    """Prüft eine Amplitudengrenze in V: Zahl, endlich, > 0, höchstens die Obergrenze."""
    return (
        isinstance(grenze_v, int | float)
        and ist_endliche_zahl(grenze_v)
        and 0 < grenze_v <= AMPLITUDE_OBERGRENZE_V
    )


@dataclass(frozen=True, kw_only=True)
class OberflaechenFreigabe:
    """Angabe der Person im Startdialog zur Anregung eines Durchgangs in ``MESSEN``.

    Die Anregung selbst steht in der ``.set``; die Software schreibt sie nicht. Ohne Grenze ist
    keine Anregung vorgesehen: Ein aktiver Generator verweigert dann den Scan.

    Parameters
    ----------
    anregung_amplitude_max_v : float or None
        Eingegebene Amplitudengrenze in V (endlich, > 0, höchstens
        :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V`), nie vorbelegt.

    Raises
    ------
    ValueError
        Wenn die Grenze angegeben, aber ungültig ist.
    """

    anregung_amplitude_max_v: float | None = None

    def __post_init__(self) -> None:
        grenze = self.anregung_amplitude_max_v
        if grenze is not None and not grenze_gueltig(grenze):
            raise ValueError(
                f"Amplitudengrenze ungültig ({grenze!r}): Zahl > 0 und höchstens "
                f"{AMPLITUDE_OBERGRENZE_V:g} V nötig"
            )

    @property
    def anregung_erlaubt(self) -> bool:
        """``True``, wenn eine Grenze angegeben ist."""
        return self.anregung_amplitude_max_v is not None


@dataclass(frozen=True, kw_only=True)
class SkriptFreigabe:
    """Ausdrückliche Erklärung des Skripts für eine Messreihe (ersetzt die Bestätigung der Person).

    Parameters
    ----------
    aufbau_geprueft : bool
        Pflicht, **kein Standardwert**, und nur ``True`` ist gültig: Der Versuchsaufbau
        (Prüfling, Lagerung, Anregung, Laser) ist vor dem Start geprüft; die Verantwortung dafür
        trägt, wer das Skript schreibt und startet (N6).
    bemerkung : str or None
        Freitext für das Messprotokoll (z. B. wer den Aufbau geprüft hat); höchstens
        :data:`BEMERKUNG_MAX_ZEICHEN` Zeichen. Keine Geheimnisse (steht im Protokoll).
    anregung_erlaubt : bool
        ``True``: Das Skript erklärt ausdrücklich, dass Messungen dieser Messreihe den Generator
        anregen dürfen (``generator.*`` in ``Messung.parameter``, ADR-051). Standard ``False``:
        Messungen mit Anregung werden verweigert.
    anregung_amplitude_max_v : float or None
        Amplitudengrenze der Messreihe in V, **Pflicht ohne Standardwert**, wenn
        ``anregung_erlaubt`` ``True`` ist: endlich, > 0 und höchstens
        :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V`. Amplitude plus
        Betrag des Offsets jeder Messung darf sie nicht überschreiten. Ohne Erklärung muss sie
        fehlen.

    Raises
    ------
    ValueError
        Wenn ``aufbau_geprueft`` nicht ``True`` ist, ``bemerkung`` ungültig ist oder die Angaben
        zur Anregung ungültig oder widersprüchlich sind.
    """

    aufbau_geprueft: bool
    bemerkung: str | None = None
    anregung_erlaubt: bool = False
    anregung_amplitude_max_v: float | None = None

    def __post_init__(self) -> None:
        if self.aufbau_geprueft is not True:
            raise ValueError("SkriptFreigabe: aufbau_geprueft muss ausdrücklich True sein")
        if self.bemerkung is not None and (
            not isinstance(self.bemerkung, str) or len(self.bemerkung) > BEMERKUNG_MAX_ZEICHEN
        ):
            raise ValueError(
                f"SkriptFreigabe: bemerkung muss Text mit höchstens {BEMERKUNG_MAX_ZEICHEN} "
                "Zeichen sein"
            )
        if self.bemerkung is not None:
            pruefe_unicode(self.bemerkung, "SkriptFreigabe: bemerkung")
        if self.anregung_erlaubt is not True and self.anregung_erlaubt is not False:
            raise ValueError("SkriptFreigabe: anregung_erlaubt muss True oder False sein")
        grenze = self.anregung_amplitude_max_v
        if self.anregung_erlaubt:
            if not grenze_gueltig(grenze):
                raise ValueError(
                    "SkriptFreigabe: anregung_erlaubt=True braucht anregung_amplitude_max_v "
                    f"(kein Standardwert), endlich, > 0 und höchstens {AMPLITUDE_OBERGRENZE_V:g} "
                    f"V; erhalten {wert_text(grenze)}"
                )
        elif grenze is not None:
            raise ValueError(
                "SkriptFreigabe: anregung_amplitude_max_v ohne anregung_erlaubt=True (Widerspruch)"
            )


def messung_definition(m: Messung) -> tuple[object, ...]:
    """Definition einer Messung ohne Laufdaten (für Bindungen an Trockenlauf und Freigabe)."""
    return (
        m.id,
        m.name,
        m.einstellungsdatei,
        tuple(sorted(m.parameter.items())),
        m.zeitlimit_s,
        m.notiz,
        m.dateiname,
    )


@dataclass(frozen=True, kw_only=True)
class FreigabeNachweis:
    """Eine an die Messreihe gebundene Freigabe, wie die Sitzung sie dem Durchgang mitgibt.

    Parameters
    ----------
    freigabe : SkriptFreigabe
        Die Erklärung des Skripts.
    erste_messung : tuple
        :func:`messung_definition` der ersten Messung der Warteschlange beim Erteilen. Ändert sie
        sich, gilt die Freigabe nicht mehr.
    erste_messung_id : str
        ID der ersten Messung (für das Protokoll).
    messreihe_sha256 : str
        SHA-256 über die Definitionen aller Einträge beim Erteilen (Kennung der Messreihe).
    erteilt : str
        Zeitpunkt des Erteilens (lokal, ISO 8601; aus der Uhr der Sitzung).
    """

    freigabe: SkriptFreigabe
    erste_messung: tuple[object, ...]
    erste_messung_id: str
    messreihe_sha256: str
    erteilt: str

    def protokoll(self) -> dict[str, object]:
        """Teil des Protokollfelds ``skript_freigabe`` (die Steuerung ergänzt Git-Stand usw.)."""
        return {
            "aufbau_geprueft": self.freigabe.aufbau_geprueft,
            "bemerkung": self.freigabe.bemerkung,
            "anregung_erlaubt": self.freigabe.anregung_erlaubt,
            "anregung_amplitude_max_v": self.freigabe.anregung_amplitude_max_v,
            "messreihe_sha256": self.messreihe_sha256,
            "erste_messung_id": self.erste_messung_id,
            "erteilt": self.erteilt,
        }


@dataclass(frozen=True, kw_only=True)
class Bedingung:
    """Eine Freischaltbedingung mit Ergebnis und Text (jede einzeln gemeldet)."""

    name: str
    erfuellt: bool
    text: str


@dataclass(frozen=True, kw_only=True)
class FreigabeLage:
    """Eingaben der Prüfung (Daten ohne Gerät; die Sitzung und die Steuerung füllen sie getrennt).

    Parameters
    ----------
    freigabe_vorhanden : bool
        Eine Freigabe liegt vor (nicht abgelaufen, nicht verbraucht).
    erste_messung_unveraendert : bool
        Die erste Messung der Warteschlange stimmt mit der Bindung der Freigabe überein.
    verbunden : bool
        Verbindung zur PSV steht (Gerät vorhanden und nicht verloren).
    gestoppt : bool
        PSV beim Verbinden im Zustand gestoppt.
    meldungen_unterdrueckt : bool
        ``SuppressMessagesForAutomation`` ist aktiv.
    wurzel_ok : bool
        Messdaten-Ordner gesetzt, geeignet und beschreibbar.
    wurzel_text : str
        Text zum Messdaten-Ordner (Pfad oder Probleme).
    sperre_gehalten : bool
        Betriebssperre (ADR-033) wird gehalten bzw. ist für das Gerät nicht nötig (Simulator).
    probe_aktiv : bool
        Eine Probe-Anregung läuft.
    ruhe : bool
        Kein Durchgang aktiv (``BEREIT`` oder ``BEENDET``).
    anregung_gedeckt : bool
        Jede wartende Messung mit ``generator.*`` ist durch die Freigabe gedeckt
        (:func:`pruefe_messanregung`); ohne solche Messung ``True``.
    anregung_text : str
        Text dazu (erstes Problem bzw. Bestätigung).
    """

    freigabe_vorhanden: bool
    erste_messung_unveraendert: bool
    verbunden: bool
    gestoppt: bool
    meldungen_unterdrueckt: bool
    wurzel_ok: bool
    wurzel_text: str
    sperre_gehalten: bool
    probe_aktiv: bool
    ruhe: bool
    anregung_gedeckt: bool
    anregung_text: str


def pruefe_freigabe(lage: FreigabeLage) -> tuple[Bedingung, ...]:
    """Bewertet die Freischaltbedingungen des Skriptwegs, jede einzeln mit Text.

    Alle Bedingungen müssen erfüllt sein. Der Git-Stand (``git_hash``, ``git_dirty``) und ein
    Trockenlauf der ersten Messung sind keine Bedingungen mehr (SPERR-UMB-1); der Git-Stand steht
    nur als Hinweis im Messprotokoll. Neu: ``anregung_gedeckt`` (ADR-051). Die Funktion hat keine
    Nebenwirkung und liest nur ``lage``.

    Returns
    -------
    tuple of Bedingung
        Immer dieselben Bedingungen in derselben Reihenfolge.
    """
    return (
        Bedingung(
            name="freigabe",
            erfuellt=lage.freigabe_vorhanden,
            text=(
                "Skript-Freigabe liegt vor"
                if lage.freigabe_vorhanden
                else "Keine gültige Skript-Freigabe (fehlt, abgelaufen oder schon verbraucht)"
            ),
        ),
        Bedingung(
            name="erste_messung",
            erfuellt=lage.freigabe_vorhanden and lage.erste_messung_unveraendert,
            text=(
                "Erste Messung seit der Freigabe unverändert"
                if lage.freigabe_vorhanden and lage.erste_messung_unveraendert
                else "Erste Messung der Warteschlange hat sich seit der Freigabe geändert "
                "oder es gibt keine Freigabe"
            ),
        ),
        Bedingung(
            name="verbindung",
            erfuellt=lage.verbunden,
            text="Verbindung zu PSV steht" if lage.verbunden else "Keine Verbindung zu PSV",
        ),
        Bedingung(
            name="geraet_gestoppt",
            erfuellt=lage.verbunden and lage.gestoppt,
            text="PSV beim Verbinden im Zustand gestoppt",
        ),
        Bedingung(
            name="meldungen_unterdrueckt",
            erfuellt=lage.verbunden and lage.meldungen_unterdrueckt,
            text="SuppressMessagesForAutomation ist aktiv (in PSV aktivieren)",
        ),
        Bedingung(
            name="messdaten_wurzel",
            erfuellt=lage.wurzel_ok,
            text=lage.wurzel_text,
        ),
        Bedingung(
            name="betriebssperre",
            erfuellt=lage.sperre_gehalten,
            text=(
                "Betriebssperre wird gehalten"
                if lage.sperre_gehalten
                else "Betriebssperre wird nicht gehalten (ADR-033)"
            ),
        ),
        Bedingung(
            name="keine_probe",
            erfuellt=not lage.probe_aktiv,
            text=(
                "Keine Probe-Anregung aktiv"
                if not lage.probe_aktiv
                else "Probe-Anregung aktiv: zuerst probe_stopp"
            ),
        ),
        Bedingung(
            name="kein_durchgang",
            erfuellt=lage.ruhe,
            text="Kein Durchgang aktiv" if lage.ruhe else "Ein Durchgang ist aktiv",
        ),
        Bedingung(
            name="anregung_gedeckt",
            erfuellt=lage.anregung_gedeckt,
            text=lage.anregung_text,
        ),
    )


def anregung_grenze_v(
    freigabe: AnregungsFreigabe | None, konfig_max_v: float | None
) -> float | None:
    """Wirksame Amplitudengrenze der Messreihe in V; ``None``: keine Anregung zulässig.

    Gilt für Skript und Oberfläche.

    Das Minimum aus der Grenze der Freigabe und der Konfiguration (falls dort gesetzt); nie mehr
    als :data:`~ldv_automation.domaene.parameter.AMPLITUDE_OBERGRENZE_V`. Es wird nie ein Wert
    ergänzt: Ohne Erklärung der Freigabe gibt es keine Grenze.
    """
    if freigabe is None or not freigabe.anregung_erlaubt:
        return None
    grenze = freigabe.anregung_amplitude_max_v
    if grenze is None:
        return None
    if konfig_max_v is not None:
        grenze = min(grenze, konfig_max_v)
    return min(grenze, AMPLITUDE_OBERGRENZE_V)


def bekannte_anregung_problem(stand: GeneratorStand, grenze_v: float) -> str | None:
    """Prüft bekannte Werte eines aktiven Generators gegen die wirksame Grenze (vor dem Start).

    Nur ein früher Hinweis: Maßgeblich ist das Zurücklesen vor jedem Scan. Was nicht bekannt ist,
    wird hier nicht beanstandet.

    Returns
    -------
    str or None
        Text des Problems; ``None``: kein Widerspruch bekannt.
    """
    amplitude, offset = stand.amplitude_v, stand.offset_v
    if amplitude is None:
        return None
    if amplitude <= 0:
        return f"Amplitude {spannung_text(amplitude)} ungültig (größer 0 nötig)"
    if amplitude + abs(offset or 0.0) > grenze_v:
        plus = "" if offset is None else f" plus |Offset| {spannung_text(abs(offset))}"
        return (
            f"Amplitude {spannung_text(amplitude)}{plus} liegt über der Grenze "
            f"{spannung_text(grenze_v)}"
        )
    return None


def _zahl(wert: object) -> float | None:
    if isinstance(wert, bool) or not isinstance(wert, int | float):
        return None
    zahl = float(wert)
    return zahl if math.isfinite(zahl) else None


def pruefe_messanregung(
    parameter: Mapping[str, ParameterWert],
    *,
    freigabe: SkriptFreigabe | None,
    konfig_max_v: float | None,
    freigabe_pruefen: bool = True,
) -> tuple[FehlerArt, str] | None:
    """Prüft die Anregung einer Messung gegen die Freigabe, rein und ohne Gerät (ADR-051).

    Eine Messung ohne ``generator.*`` hat keine Anregung: ``None`` (die Prüfung „Generator nur
    aus“ vor dem Scan bleibt unverändert). Sonst, in dieser Reihenfolge: unzulässiger
    ``generator.*``-Schlüssel (``VORPRUEFUNG``), Pflichtschlüssel fehlt (``VORPRUEFUNG``),
    Signalform unbekannt oder Wert ungültig (``VORPRUEFUNG``), Anregung nicht erklärt
    (``VERWEIGERT``), Amplitude plus Betrag des Offsets über der wirksamen Grenze
    (``VERWEIGERT``). Mit ``freigabe_pruefen=False`` (Trockenlauf: prüft nur rein, es gibt keine
    Freigabe) entfallen die beiden Prüfungen gegen die Freigabe; die Form der Anregung wird
    trotzdem geprüft.

    Returns
    -------
    tuple or None
        ``(Fehlerart, Text)`` des ersten Problems; ``None``: keine Anregung oder gedeckt.
    """
    _rest, anregung = trenne_anregung(parameter)
    if not anregung:
        return None
    fremd = sorted(k for k in anregung if k not in ANREGUNG_ZULAESSIG)
    if fremd:
        return (
            FehlerArt.VORPRUEFUNG,
            f"{', '.join(fremd)}: im Skript-Messweg nicht setzbar "
            f"(zulässig: {', '.join(sorted(ANREGUNG_ZULAESSIG))})",
        )
    for pflicht in ANREGUNG_PFLICHT:
        if pflicht not in anregung:
            hinweis = " (auch 0.0)" if pflicht == SCHLUESSEL_OFFSET else ""
            return (FehlerArt.VORPRUEFUNG, f"{pflicht} fehlt: ausdrücklich angeben{hinweis}")
    amplitude = _zahl(anregung[SCHLUESSEL_AMPLITUDE])
    offset = _zahl(anregung[SCHLUESSEL_OFFSET])
    if amplitude is None or amplitude <= 0 or offset is None:
        return (
            FehlerArt.VORPRUEFUNG,
            f"Amplitude {anregung[SCHLUESSEL_AMPLITUDE]!r} V / Offset "
            f"{anregung[SCHLUESSEL_OFFSET]!r} V ungültig (Amplitude > 0, beide endlich)",
        )
    form = anregung.get(SCHLUESSEL_SIGNALFORM)
    if form is not None:
        namen = tuple(w.name for w in EINSTELLUNGSKATALOG.vorlage(SCHLUESSEL_SIGNALFORM).werte)
        if form not in namen:
            return (
                FehlerArt.VORPRUEFUNG,
                f"{SCHLUESSEL_SIGNALFORM}: {form!r} unbekannt (zulässig: {', '.join(namen)})",
            )
    einschwing = anregung.get(SCHLUESSEL_EINSCHWINGZEIT)
    if einschwing is not None:
        zeit = _zahl(einschwing)
        if zeit is None or zeit < 0:
            return (
                FehlerArt.VORPRUEFUNG,
                f"{SCHLUESSEL_EINSCHWINGZEIT}: {einschwing!r} ungültig (endlich und >= 0)",
            )
    if not freigabe_pruefen:
        return None
    if freigabe is None or not freigabe.anregung_erlaubt:
        return (
            FehlerArt.VERWEIGERT,
            "Die Messung verlangt Anregung, die Freigabe erklärt sie nicht "
            "(anregung_erlaubt=False): Scan verweigert",
        )
    grenze = anregung_grenze_v(freigabe, konfig_max_v)
    if grenze is None:
        return (
            FehlerArt.VERWEIGERT,
            "Keine Amplitudengrenze für die Anregung angegeben: Scan verweigert",
        )
    if amplitude + abs(offset) > grenze:
        return (
            FehlerArt.VERWEIGERT,
            f"{ueber_grenze_text(amplitude, offset, grenze)}: Scan verweigert",
        )
    return None


def pruefe_anregung_reihe(
    messungen: tuple[Messung, ...], *, freigabe: SkriptFreigabe | None, konfig_max_v: float | None
) -> tuple[bool, str]:
    """Bedingung ``anregung_gedeckt``: jede der ``messungen`` ist durch die Freigabe gedeckt.

    Returns
    -------
    tuple
        ``(erfüllt, Text)``; der Text nennt die erste Messung mit Problem. Ohne Messung mit
        Anregung ist die Bedingung erfüllt.
    """
    mit_anregung = 0
    for m in messungen:
        problem = pruefe_messanregung(m.parameter, freigabe=freigabe, konfig_max_v=konfig_max_v)
        if trenne_anregung(m.parameter)[1]:
            mit_anregung += 1
        if problem is not None:
            return False, f"Anregung von Messung '{m.name}' nicht gedeckt: {problem[1]}"
    if mit_anregung == 0:
        return True, "Keine Anregung in der Messreihe"
    return True, f"Anregung von {mit_anregung} Messung(en) durch die Freigabe gedeckt"


def fehlende_bedingungen(bedingungen: tuple[Bedingung, ...]) -> tuple[str, ...]:
    """Texte der nicht erfüllten Bedingungen (leer: alles erfüllt)."""
    return tuple(b.text for b in bedingungen if not b.erfuellt)


def wiederholung_erlaubt(art: str | None, versuch: int) -> bool:
    """Prüft, ob nach einem Fehler dieser Art im ``versuch``-ten Lauf wiederholt werden darf.

    Nur bei den Arten in :data:`WIEDERHOLBAR_SKRIPT` und solange weniger als
    :data:`MAX_WIEDERHOLUNGEN_SKRIPT` Wiederholungen dieser Messung gelaufen sind
    (``versuch - 1``). Unbekannte Art: nicht erlaubt (fail-closed).
    """
    if art is None or versuch < 1:
        return False
    erlaubt = {a.value for a in WIEDERHOLBAR_SKRIPT}
    return art in erlaubt and versuch - 1 < MAX_WIEDERHOLUNGEN_SKRIPT


def protokollfeld(nachweis: FreigabeNachweis, zusatz: Mapping[str, object]) -> dict[str, object]:
    """Feld ``skript_freigabe`` des Protokolls: Nachweis plus Angaben der Steuerung beim Start."""
    feld = nachweis.protokoll()
    feld.update(zusatz)
    return feld
