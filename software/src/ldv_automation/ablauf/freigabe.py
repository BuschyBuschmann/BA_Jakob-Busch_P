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

Gelesene Quellen der Freischaltbedingungen: PSV-Verbindung (``GeraeteInfo``), Git-Stand
(``BuildInfo``), Messdaten-Ordner, Betriebssperre (ADR-033), Warteschlange und Trockenlauf
(Bindung an die erste Messung).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ldv_automation.ablauf.fehlerstrategie import FehlerArt
from ldv_automation.domaene.eintraege import Messung

MAX_WIEDERHOLUNGEN_SKRIPT = 2
"""Höchstzahl der Wiederholungen **je Messung** bei echter Messung aus dem Skript (N6, R-081)."""

WIEDERHOLBAR_SKRIPT: frozenset[FehlerArt] = frozenset(
    {FehlerArt.GERAET, FehlerArt.ZEITLIMIT, FehlerArt.KEINE_DATEI}
)
"""Fehlerarten, nach denen eine Skript-Messung wiederholt werden darf (Entscheidung 2026-12-16).

Alle übrigen Arten, vor allem die aus ``IMMER_ANHALTEN``, führen zum Abbruch des Durchgangs."""

BEMERKUNG_MAX_ZEICHEN = 500
"""Längster Freitext einer Freigabe."""


class FreigabeAbgelehnt(ValueError):  # noqa: N818  (fachlicher Name)
    """Eine Freischaltbedingung ist nicht erfüllt; ``fehlend`` nennt jede einzeln mit Text."""

    def __init__(self, fehlend: tuple[str, ...]) -> None:
        super().__init__(
            "Messen aus dem Skript nicht freigegeben: " + "; ".join(fehlend)
            if fehlend
            else "Messen aus dem Skript nicht freigegeben"
        )
        self.fehlend = fehlend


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

    Raises
    ------
    ValueError
        Wenn ``aufbau_geprueft`` nicht ``True`` ist oder ``bemerkung`` ungültig ist.
    """

    aufbau_geprueft: bool
    bemerkung: str | None = None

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
    git_hash : str or None
        Commit-Hash der Software; ``None``: unbekannt.
    git_dirty : bool or None
        ``True``: lokale Änderungen; ``None``: unbekannt. Nur ``False`` erfüllt die Bedingung.
    git_grund : str or None
        Warum der Git-Hash fehlt (nur Text).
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
    trockenlauf_ok : bool
        Der Trockenlauf der unveränderten ersten Messung ist gelungen.
    """

    freigabe_vorhanden: bool
    erste_messung_unveraendert: bool
    verbunden: bool
    gestoppt: bool
    meldungen_unterdrueckt: bool
    git_hash: str | None
    git_dirty: bool | None
    git_grund: str | None
    wurzel_ok: bool
    wurzel_text: str
    sperre_gehalten: bool
    probe_aktiv: bool
    ruhe: bool
    trockenlauf_ok: bool


def _git_text(lage: FreigabeLage) -> str:
    if lage.git_hash is None:
        return f"Git-Hash unbekannt: {lage.git_grund}"
    return f"Git-Hash {lage.git_hash[:12]} bekannt"


def _sauber_text(lage: FreigabeLage) -> str:
    if lage.git_dirty is False:
        return "Software ohne lokale Änderungen (git_dirty = false)"
    if lage.git_dirty is True:
        return "Software mit lokalen Änderungen (git_dirty = true): Messen aus dem Skript gesperrt"
    return "Ob die Software lokal geändert ist, ist unbekannt (git_dirty nicht ermittelt): gesperrt"


def pruefe_freigabe(lage: FreigabeLage) -> tuple[Bedingung, ...]:
    """Bewertet die Freischaltbedingungen des Skriptwegs, jede einzeln mit Text.

    Alle Bedingungen müssen erfüllt sein. ``git_dirty`` ``None`` (unbekannt) und ``True`` sperren
    (fail-closed). Die Funktion hat keine Nebenwirkung und liest nur ``lage``.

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
            name="git_hash",
            erfuellt=lage.git_hash is not None,
            text=_git_text(lage),
        ),
        Bedingung(
            name="git_sauber",
            erfuellt=lage.git_dirty is False,
            text=_sauber_text(lage),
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
            name="trockenlauf",
            erfuellt=lage.trockenlauf_ok,
            text="Trockenlauf des ersten Eintrags in dieser Sitzung ohne Abweichung",
        ),
    )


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
