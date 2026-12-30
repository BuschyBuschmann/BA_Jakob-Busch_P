"""Qt-freies Modell der Seite „Einstellungen“ (R-090/R-091, PL-090 M6, Brief UI-K1).

Das Modell hält je Katalogfeld Soll, Ist, Basis (zuletzt bestätigter Wert), Rückmeldungen des
Geräts und die Referenz der geladenen ``.set``. Alle Zustandsentscheidungen der Oberfläche
(Feldzustand, Gesamtsperre, Kopftext, Texte) entstehen hier und werden im Standardlauf ohne Qt
getestet; die Widgets (``einstellungen_felder.py``, ``einstellungen_reiter.py``) zeigen sie nur an.

Geschrieben wird nie hier: :meth:`EinstellungenModell.aenderungen` liefert die Sollwerte für
``Sitzung.setze_geraete_einstellungen`` (M4); die Prüfung im Gerät bleibt maßgeblich.

Zustände eines Feldes (Priorität von oben nach unten, Brief „Feldzustände“): Gesamtsperre,
Fehler, abgelehnt, gesperrt, nur Anzeige, ungelesen, geändert, eingerastet, vom Gerät geändert,
Soll ≠ Ist, Soll = Ist.

Abweichung von dieser Reihenfolge in :meth:`EinstellungenModell.anzeige`: Nur lesbare Felder
(„nur Anzeige“) bleiben von der Gesamtsperre ausgenommen und werden vor „gesperrt“ geprüft, weil
ihr Grund (z. B. „kommt aus .set“) auch bei laufender Messung gilt und die Sperre sie nicht
verändert. Die übrigen Zustände folgen der Reihenfolge oben.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, cast

from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    REIHENFOLGE_REITER,
    Einstellungskatalog,
    EinstellungsSpec,
    GeraeteStufen,
    Reiter,
)
from ldv_automation.gui import tokens as t
from ldv_automation.gui.anzeige import RUHE_ZUSTAENDE, BandKnopf, Hinweis
from ldv_automation.sitzung import Zustandsbild

# --- Strukturelle Schnittstellen zum Backend (keine Importe aus ``ablauf``) --------------------


class FeldErgebnisBild(Protocol):
    """Ein Feld eines Schreibergebnisses (``ablauf.einstellungen.FeldErgebnis``)."""

    @property
    def schluessel(self) -> str:
        """Katalogschlüssel."""

    @property
    def soll(self) -> object:
        """Angeforderter Wert."""

    @property
    def ist(self) -> object:
        """Zurückgelesener Wert (``None``: nicht lesbar)."""

    @property
    def status(self) -> str:
        """Status: gesetzt, abweichung, nicht_gesetzt, nicht_lesbar, fehler, abgelehnt, still."""

    @property
    def text(self) -> str | None:
        """Meldung in Klartext."""

    @property
    def einheit(self) -> str:
        """Einheit des Katalogeintrags."""


class ErgebnisBild(Protocol):
    """Ergebnis von ``Sitzung.setze_geraete_einstellungen`` (``EinstellungsErgebnis``)."""

    @property
    def anfrage(self) -> int:
        """Nummer der Anfrage."""

    @property
    def status(self) -> str:
        """``gesetzt``, ``abweichung``, ``teilweise``, ``fehler`` oder ``abgelehnt``."""

    @property
    def meldung(self) -> str | None:
        """Klartext zum Gesamtstatus."""

    @property
    def gesperrt(self) -> bool:
        """``True``, wenn PSV die Einstellungen beim Schreiben als gesperrt meldete."""

    @property
    def felder(self) -> tuple[FeldErgebnisBild, ...]:
        """Angeforderte Felder."""

    @property
    def still_geaendert(self) -> tuple[FeldErgebnisBild, ...]:
        """Nicht angeforderte Felder, die sich geändert haben."""

    @property
    def nicht_lesbar(self) -> Mapping[str, str] | None:
        """Nicht lesbare Felder des Gesamtzustands mit Grund."""


class LesungBild(Protocol):
    """Ergebnis eines reinen Lesens des Einstellungsstands (siehe ``gui/fassade.py``)."""

    @property
    def anfrage(self) -> int:
        """Nummer der Anfrage."""

    @property
    def ok(self) -> bool:
        """``True``, wenn der Stand gelesen wurde."""

    @property
    def meldung(self) -> str | None:
        """Klartext bei Fehler."""

    @property
    def werte(self) -> Mapping[str, object]:
        """Gelesene Werte je Katalogschlüssel."""

    @property
    def nicht_lesbar(self) -> Mapping[str, str]:
        """Nicht lesbare Felder mit Grund."""

    @property
    def gesperrt(self) -> bool:
        """``True``, wenn PSV die Lesung (ganz oder bei einzelnen Feldern) als gesperrt meldete."""

    @property
    def stufen(self) -> GeraeteStufen | None:
        """Gerätestufen und Kanalanzahl."""


# --- Texte -------------------------------------------------------------------------------------

TEXT_UNGELESEN = "Noch nicht gelesen"
TEXT_KEIN_GERAET = "Kein Gerät verbunden"
TEXT_KEINE_STUFEN = "Gerät meldet keine Stufen"
TEXT_STAND_GLEICH = "Stand: alle Soll = Ist"
TEXT_STAND_UNGELESEN = "Stand: noch nicht gelesen"
TEXT_STAND_UNBEKANNT = "Stand unbekannt"
TEXT_QUELLE_NEU = (
    "Messpunkte und Abgleich stammen aus dem aktuellen PSV-Zustand, nicht aus einer Datei."
)
TEXT_EDITOR_SCHLUESSEL = "im Reiter Messen einzustellen"
TEXT_PSV_DIALOG = (
    "Einstellungsdialog in PSV offen. Einstellungsdialog in PSV schließen, "
    "dann „Aus PSV zurücklesen“."
)
TEXT_GENERATOR_HINWEIS = "Frequenzband = Von/Bis (Reiter Frequenz)"
GRUND_GENERATOR = "Nur im Anregungsfenster schreibbar; hier nur Anzeige"
GRUND_ANZEIGE_STANDARD = "nicht schreibbar, Wert kommt aus .set"
FELD_MODUS = "allgemein.modus"
FELD_SIGNALFORM = "generator.signalform"
SIGNALFORM_PSEUDO_RANDOM = "PseudoRandom"

ANZEIGE_GRUENDE: Mapping[str, str] = {
    "allgemein.modus": "Modus fest (nur FFT)",
    "allgemein.auto_nachmessen_moeglich": "vom Gerät gemeldet",
    "fft.abtastfrequenz_hz": "abgeleitet aus Bandbreite und Linien",
    "fft.messzeit_s": "abgeleitet aus Bandbreite und Linien",
    "fft.aufloesung_hz": "abgeleitet aus Bandbreite und Linien",
    "fft.linien_verwendet": "abgeleitet aus Von und Bis",
    "hardware.teds_sensoren": "nur über .set oder PSV",
    "kanal.<i>.einheit": "vom Gerät gemeldet",
    "kanal.<i>.invertiert": "nur über .set oder PSV",
    "kanal.<i>.signalverzoegerung_s": "vom Gerät gemeldet",
    "kanal.<i>.filter_eckfrequenz_ist_hz": "nicht lesbar",
    "kanal.<i>.fensterparameter": "kommt aus .set",
    "kanal.<i>.fenster_rms_korrektur": "kommt aus .set",
    "trigger.gate_aux_in": "nur über .set oder PSV (Gate/AUX IN)",
    "trigger.vortrigger_min_prozent": "Grenze vom Gerät",
    "trigger.vortrigger_max_prozent": "Grenze vom Gerät",
    "trigger.vortrigger_moeglich": "vom Gerät gemeldet",
    "se.max_mittelungen": "nicht schreibbar",
    "generator.signal_begrenzen": "nicht schreibbar",
}
"""Grundtext je nur lesbarem Katalogschlüssel (sichtbar am Feld, UI-10, UI-16)."""

SPERRE_KURZ: Mapping[str, str] = {
    "nicht_verbunden": "kein Gerät",
    "betriebssperre": "Betriebssperre",
    "messung": "Messung läuft",
    "anregung": "Anregung läuft",
    "psv_dialog": "PSV-Einstellungsdialog offen",
    "beschaeftigt": "beschäftigt",
}
"""Kurzgrund je Gesamtsperre für die einzeilige Feldstatusanzeige (Volltext im Tooltip)."""

BESCHRIFTUNGEN: Mapping[str, tuple[str, str]] = {
    "allgemein.modus": (
        "Messmodus",
        "Nur der FFT-Modus wird unterstützt; andere Modi lehnt das Gerät ab.",
    ),
    "mittelung.typ": ("Mittelungsart", "Auswahl der Mittelungsart des Geräts."),
    "kanal.<i>.referenzpunkt_index": (
        "Referenzpunkt (1-basiert)",
        "Die Bedeutung von 0 ist ungeklärt, deshalb ist 0 nicht zulässig.",
    ),
    "kanal.<i>.eingangsbereich_v": (
        "Eingangsbereich",
        "Beim Vibrometerkanal lehnt das Gerät den Wert ab (Fehler je Feld).",
    ),
    "kanal.<i>.kopplung": ("Kopplung", "IEPE schaltet automatisch auf AC: IEPE zuerst setzen."),
    "kanal.<i>.impedanz_ohm": ("Eingangsimpedanz", "Nur bei bestimmten Messkarten."),
    "kanal.<i>.iepe": ("IEPE", "Schaltet automatisch auf AC-Kopplung."),
    "kanal.<i>.kalibrierfaktor_si_je_v": ("Faktor", "Kalibrierfaktor in SI-Einheit je Volt."),
    "kanal.<i>.invertiert": (
        "Invertiert",
        "Das Gerät bietet dafür keine Einstellung; nur manuelle Angabe im Protokoll.",
    ),
    "kanal.<i>.kurzname": ("Kurzname", "Höchstens 4 Zeichen."),
    "hardware.teds_sensoren": ("TEDS-Sensoren", "Nur Anzeige; die Übernahme ist nicht möglich."),
    "kanal.<i>.signalverzoegerung_s": (
        "Signalverzögerung",
        "Beim Vibrometerkanal aus dem Messbereich; nur Anzeige.",
    ),
    "kanal.<i>.filter_typ": (
        "Filtertyp",
        "Das Filter wird neu angelegt; die genaue Gerätekennung ist noch offen.",
    ),
    "kanal.<i>.filter_eckfrequenz_hz": (
        "Soll-Eckfrequenz",
        "Tief-/Hochpass: die Eckfrequenz; Bandpass/Bandsperre: die untere Eckfrequenz.",
    ),
    "kanal.<i>.filter_eckfrequenz2_hz": (
        "Zweite Soll-Eckfrequenz",
        "Nur bei Bandpass und Bandsperre: die obere Eckfrequenz.",
    ),
    "kanal.<i>.filter_eckfrequenz_ist_hz": (
        "Ist-Eckfrequenzen",
        "Das Gerät liefert sie nicht zurück; nur Anzeige.",
    ),
    "fft.ueberlappung_prozent": ("Überlappung", "Die Grenzen meldet das Gerät."),
    "fft.linien_verwendet": (
        "Verwendete Linien zwischen Von und Bis",
        "Abgeleitet aus Von und Bis.",
    ),
    "kanal.<i>.fensterparameter": (
        "Fensterparameter",
        "Nur Anzeige; er lässt sich nur über die .set-Datei oder die PSV-Oberfläche ändern.",
    ),
    "trigger.quelle": (
        "Quelle",
        "PSV schaltet bei unzulässiger Kombination still auf Aus; deshalb wird zurückgelesen.",
    ),
    "trigger.gate_aux_in": (
        "Gate-Signal AUX IN",
        "Das Gerät bietet dafür keine Einstellung; nur manuelle Angabe.",
    ),
    "se.modus": (
        "Qualität",
        "Die Zuordnung der drei Stufen der Oberfläche zu den fünf Gerätewerten ist ungeklärt.",
    ),
    "se.max_mittelungen": (
        "Maximale Anzahl Mittelungen",
        "Das Gerät bietet dafür keine Einstellung; nur Anzeige.",
    ),
    "vibrometer.messbereich": (
        "Geschwindigkeits-Messbereich",
        "Der Name kommt vom Gerät; der Weg zum Schreiben ist noch offen.",
    ),
    "generator.amplitude_v": (
        "Amplitude (Spitze)",
        "Die Obergrenze des Geräts wird noch nicht geprüft.",
    ),
    "generator.offset_v": ("Offset", "PSV kann ihn selbst ändern; deshalb wird zurückgelesen."),
    "generator.signal_begrenzen": (
        "Signal begrenzen (Min/Max)",
        "Das Gerät bietet dafür keine Einstellung; nur manuelle Angabe.",
    ),
}
"""Klartext-Beschriftung und Zusatzerklärung (Tooltip) je Katalogschlüssel.

Die Katalogtexte der Domäne enthalten Entwicklungsvokabular (Anforderungs-, Paket- und
Schnittstellennamen); die Oberfläche zeigt stattdessen diese Texte. Fehlt ein Eintrag, gilt die
Katalogbeschreibung.
"""


def beschriftung(spec: EinstellungsSpec) -> str:
    """Klartext-Beschriftung des Feldes (Katalogtext, falls kein Ersatz hinterlegt ist)."""
    return BESCHRIFTUNGEN.get(spec.schluessel, (spec.beschreibung, ""))[0]


def zusatztext(spec: EinstellungsSpec) -> str:
    """Zusatzerklärung des Feldes für den Tooltip (leer, wenn keine hinterlegt ist)."""
    return BESCHRIFTUNGEN.get(spec.schluessel, ("", ""))[1]


TOOLTIPS_SPALTEN: Mapping[str, str] = {
    "Ref": "Referenzkanal",
    "SE": "Signalverbesserung (Signal Enhancement)",
    "IEPE": "Integrated Electronics Piezo-Electric (Konstantstromspeisung)",
    "Inv.": "Invertiert (nur Anzeige)",
    "Diff.": "Differenzeingang",
    "Verz.": "Signalverzögerung in s (nur Anzeige)",
    "Index": "Referenzpunkt-Index (1-basiert)",
    "Faktor": "Kalibrierfaktor (SI je Volt)",
    "Bereich": "Eingangsbereich in Volt",
}

# --- Reiter und Tabellen -----------------------------------------------------------------------

REITER_NAMEN: tuple[str, ...] = tuple(str(r) for r in REIHENFOLGE_REITER)
"""Namen der neun Reiter in der Reihenfolge der Reiterliste (UI-2)."""


@dataclass(frozen=True)
class Spalte:
    """Spalte einer Kanaltabelle: Titel, Katalogfeld (hinter ``kanal.<i>.``), Breite."""

    titel: str
    feld: str
    breite_px: int = 90

    @property
    def vorlage(self) -> str:
        """Katalogvorlage ``kanal.<i>.<feld>``."""
        return f"kanal.<i>.{self.feld}"


TABELLEN: Mapping[Reiter, tuple[Spalte, ...]] = {
    "Kanäle": (
        Spalte("Aktiv", "aktiv", 60),
        Spalte("Ref", "referenz", 60),
        Spalte("Index", "referenzpunkt_index", 70),
        Spalte("Richtung", "richtung", 90),
        Spalte("Bereich", "eingangsbereich_v", 80),
        Spalte("Kopplung", "kopplung", 90),
        Spalte("Impedanz", "impedanz_ohm", 90),
        Spalte("IEPE", "iepe", 60),
        Spalte("Größe", "groesse", 140),
        Spalte("Faktor", "kalibrierfaktor_si_je_v", 100),
        Spalte("Einheit", "einheit", 80),
        Spalte("Inv.", "invertiert", 60),
        Spalte("Name", "name", 140),
        Spalte("Kurzname", "kurzname", 90),
        Spalte("Diff.", "differenzeingang", 60),
        Spalte("Verz.", "signalverzoegerung_s", 80),
    ),
    "Filter": (
        Spalte("Typ", "filter_typ", 110),
        Spalte("Güte", "filter_guete", 110),
        Spalte("Eckfrequenz", "filter_eckfrequenz_hz", 110),
        Spalte("Eckfrequenz 2", "filter_eckfrequenz2_hz", 120),
        Spalte("Int/Diff-Größe", "intdiff_groesse", 150),
    ),
    "Fenster": (
        Spalte("Funktion", "fensterfunktion", 150),
        Spalte("Parameter", "fensterparameter", 150),
        Spalte("RMS-Korrektur", "fenster_rms_korrektur", 120),
    ),
    "SE": (Spalte("Aktiv", "se_aktiv", 70),),
}
"""Reiter mit Tabelle „Zeile je Kanal“ und ihre Spalten (UI-14; Inv. gehört zu UI-10)."""

_VORLAGE_PRAEFIX = "kanal.<i>."
GENERATOR_FORMULAR: Mapping[str, frozenset[str]] = {
    "Sine": frozenset({"generator.frequenz_hz"}),
    "Square": frozenset({"generator.frequenz_hz"}),
    "Triangle": frozenset({"generator.frequenz_hz"}),
    "Ramp": frozenset({"generator.frequenz_hz"}),
    "Sweep": frozenset(
        {"generator.start_frequenz_hz", "generator.end_frequenz_hz", "generator.sweep_zeit_s"}
    ),
    "BurstChirp": frozenset(
        {
            "generator.start_frequenz_hz",
            "generator.end_frequenz_hz",
            "generator.burst_start_prozent",
            "generator.burst_laenge_prozent",
        }
    ),
    "BurstRandom": frozenset({"generator.burst_start_prozent", "generator.burst_laenge_prozent"}),
    "PeriodicChirp": frozenset({"generator.start_frequenz_hz", "generator.end_frequenz_hz"}),
    "PseudoRandom": frozenset(),
    "WhiteNoise": frozenset(),
}
"""Zusatzfelder je Signalform; Amplitude und Offset gelten für jede Form (UI-15).
Formen ohne Eintrag (z. B. ``UserDefined``) zeigen nur die gemeinsamen Felder."""

GENERATOR_IMMER = frozenset(
    {
        FELD_SIGNALFORM,
        "generator.amplitude_v",
        "generator.offset_v",
        "generator.signal_begrenzen",
    }
)
"""Felder des Reiters Generator, die unabhängig von der Signalform sichtbar sind."""


def generator_sichtbar(signalform: str | None) -> frozenset[str]:
    """Sichtbare Generatorfelder zur Signalform (``None``: nur die gemeinsamen Felder).

    Für Pseudo Random sind es nur Signalform, Amplitude, Offset und „Signal begrenzen“
    (UI-15); der Hinweis auf Von/Bis steht :data:`TEXT_GENERATOR_HINWEIS`.
    """
    zusatz = GENERATOR_FORMULAR.get(signalform or "", frozenset())
    return GENERATOR_IMMER | zusatz


def formular_eintraege(
    reiter: Reiter,
    katalog: Einstellungskatalog = EINSTELLUNGSKATALOG,
    signalform: str | None = None,
) -> tuple[EinstellungsSpec, ...]:
    """Katalogeinträge, die der Reiter als Formularzeile zeigt (ohne Tabellenspalten).

    Kanalfelder erscheinen nur in der Tabelle; im Reiter Generator zeigt die Signalform die
    zutreffenden Felder (UI-15). Nicht vorhandene Katalogfelder werden nicht erfunden.
    """
    in_tabelle = {s.vorlage for s in TABELLEN.get(reiter, ())}
    ausgewaehlt: list[EinstellungsSpec] = []
    for spec in katalog.eintraege(reiter):
        if spec.schluessel in in_tabelle or spec.kanalbezogen:
            continue
        if reiter == "Generator" and spec.schluessel not in generator_sichtbar(signalform):
            continue
        ausgewaehlt.append(spec)
    return tuple(ausgewaehlt)


# --- Text- und Wertformate ----------------------------------------------------------------------


def _zahl(wert: float) -> str:
    """Zahl für die Anzeige: höchstens sechs signifikante Stellen, Dezimalkomma."""
    return f"{wert:g}".replace(".", ",")


def _aufzaehlung(texte: Iterable[str]) -> str:
    """Verbindet Texte mit Komma, bei Zahlen mit Dezimalkomma mit Semikolon."""
    liste = list(texte)
    return ("; " if any("," in x for x in liste) else ", ").join(liste)


def wert_text(spec: EinstellungsSpec, wert: object) -> str:
    """Anzeigetext eines Wertes (Einheit steht nicht darin, sie hat eine eigene Spalte)."""
    if wert is None:
        return ""
    if isinstance(wert, bool):
        return "ja" if wert else "nein"
    if spec.schluessel == FELD_MODUS and wert == "Fft":
        return "FFT"
    if isinstance(wert, tuple | list):
        return _aufzaehlung(_zahl(x) for x in wert)
    if isinstance(wert, int | float):
        return _zahl(wert)
    return str(wert)


def mit_einheit(spec: EinstellungsSpec, wert: object) -> str:
    """``wert_text`` mit angehängter Einheit (für Statustexte)."""
    text = wert_text(spec, wert)
    return f"{text} {spec.einheit}" if spec.einheit and text else text


def stufen_von(
    spec: EinstellungsSpec, stufen: GeraeteStufen | None
) -> tuple[float | str, ...] | None:
    """Vom Gerät gemeldete Stufenliste des Feldes (``None``: Feld hat keine; ``()``: leer)."""
    if spec.stufen_quelle is None:
        return None
    liste = None if stufen is None else getattr(stufen, spec.stufen_quelle)
    return () if liste is None else tuple(liste)


def bereich_text(spec: EinstellungsSpec, stufen: GeraeteStufen | None) -> str:
    """Text zum gültigen Bereich oder den Stufen (Rückmeldung bei abgelehntem Wert, UI-8)."""
    liste = stufen_von(spec, stufen)
    if liste is not None:
        if not liste:
            return TEXT_KEINE_STUFEN
        gezeigt = _aufzaehlung(_zahl(x) if isinstance(x, float) else str(x) for x in liste[:6])
        return f"Stufen: {gezeigt}{' …' if len(liste) > 6 else ''}"
    if spec.typ == "enum":
        return "Erlaubt: " + ", ".join(w.name for w in spec.werte)
    if spec.typ in ("int", "float"):
        teile: list[str] = []
        if spec.minimum is not None:
            teile.append(f"{'>' if spec.minimum_exklusiv else '≥'} {_zahl(spec.minimum)}")
        if spec.maximum is not None:
            teile.append(f"≤ {_zahl(spec.maximum)}")
        zahlenart = "Ganzzahl" if spec.typ == "int" else "Zahl"
        bereich = f" ({_aufzaehlung(teile)})" if teile else ""
        return f"Gültig: {zahlenart}{bereich}{f' in {spec.einheit}' if spec.einheit else ''}"
    if spec.typ == "text":
        laenge = f", höchstens {spec.max_laenge} Zeichen" if spec.max_laenge else ""
        return f"Gültig: nicht leerer Text{laenge}"
    return "Ungültiger Wert"


_WIE_TAUSENDER = re.compile(r"[+-]?0*[1-9][0-9]*\.[0-9]{3}")
"""Ein Punkt mit genau drei Folgeziffern und Vorzahl ungleich 0 („1.234“, nicht „0.256“)."""


class MehrdeutigFehler(ValueError):  # noqa: N818  (fachlicher Name)
    """Die Eingabe ist als Zahl lesbar, aber nicht eindeutig; der Text ist die Meldung."""


def pruefe_eindeutig(roh: str) -> None:
    """Lehnt „1.234“ ab (alle Zahlenfelder der Oberfläche, die nach dem Komma fragen).

    Raises
    ------
    MehrdeutigFehler
        Sieht wie eine Tausendertrennung aus.
    """
    if _WIE_TAUSENDER.fullmatch(roh.strip()):
        raise MehrdeutigFehler(
            f"„{roh.strip()}“ ist mehrdeutig, bitte Komma als Dezimaltrennzeichen verwenden"
        )


def _parse_zahl(roh: str, ganz: bool) -> float | int:
    """Eingabe mit Dezimalkomma oder -punkt; Tausendertrennung ist ungültig (``ValueError``).

    Raises
    ------
    MehrdeutigFehler
        „1.234“ könnte 1,234 oder 1234 sein; in Ganzzahlfeldern jeder Punkt und jedes Komma.
    ValueError
        Keine Zahl.
    """
    if ganz and re.fullmatch(r"[+-]?[0-9]+[.,][0-9]*", roh.strip()):
        raise MehrdeutigFehler("Ganzzahl bitte ohne Punkt und Komma eingeben")
    pruefe_eindeutig(roh)
    text = roh.strip().replace(",", ".")
    if not text:
        raise ValueError("leer")
    if "_" in text or not text.isascii():  # Python liest „1_000“ und fremde Ziffern als Zahl
        raise ValueError("keine Zahl")
    if ganz:
        try:
            return int(text)
        except ValueError:
            zahl = float(text)
            if not math.isfinite(zahl) or zahl != int(zahl):
                raise ValueError("keine Ganzzahl") from None
            return int(zahl)
    return float(text)


# --- Feldmodell ----------------------------------------------------------------------------------


class FeldZustand(StrEnum):
    """Zustand eines Feldes (je Feld genau einer, Priorität siehe Moduldoku)."""

    GESAMTSPERRE = "gesamtsperre"
    FEHLER = "fehler"
    ABGELEHNT = "abgelehnt"
    GESPERRT = "gesperrt"
    ANZEIGE = "anzeige"
    UNGELESEN = "ungelesen"
    GEAENDERT = "geaendert"
    EINGERASTET = "eingerastet"
    VOM_GERAET = "vom_geraet"
    ABWEICHUNG = "abweichung"
    GLEICH = "gleich"


@dataclass
class FeldModell:
    """Ein Feld (Katalogeintrag, bei Kanalfeldern mit Kanalindex)."""

    schluessel: str
    spec: EinstellungsSpec
    kanal: int | None = None
    soll: object | None = None
    ist: object | None = None
    ist_bekannt: bool = False
    basis: object | None = None
    basis_bekannt: bool = False
    set_wert: object | None = None
    set_bekannt: bool = False
    fehler: str | None = None
    lese_fehler: bool = False
    """``True``, wenn ``fehler`` ein Lesefehler ist (entfällt beim erfolgreichen Rücklesen)."""
    abgelehnt: str | None = None
    nachgang: tuple[str, str] | None = None
    """``("eingerastet" | "vom_geraet", Text)`` nach „Übernehmen“."""
    eingabe_roh: str | None = None
    """Zuletzt eingegebener, nicht auswertbarer Text (nur für die Anzeige im Feld)."""

    def _gleich(self, a: object, b: object) -> bool:
        return self.spec.stimmt_ueberein(a, b)

    @property
    def geaendert(self) -> bool:
        """``True``, wenn der Soll vom zuletzt bestätigten Wert abweicht (nicht übernommen)."""
        if self.soll is None:
            return False
        if not self.basis_bekannt:
            return True
        return not self._gleich(self.soll, self.basis)

    @property
    def weicht_von_set_ab(self) -> bool:
        """``True``, wenn der Sollwert vom Wert der geladenen ``.set`` abweicht."""
        if not self.set_bekannt:
            return False
        aktuell = self.soll if self.soll is not None else self.ist
        return aktuell is not None and not self._gleich(aktuell, self.set_wert)


@dataclass(frozen=True)
class FeldAnzeige:
    """Alles, was das Widget zu einem Feld braucht (Qt-frei)."""

    schluessel: str
    zustand: FeldZustand
    soll_text: str
    ist_text: str
    status_text: str
    """Zustandstext mit Symbol (nie nur Farbe)."""
    grund: str
    """Grundtext bei gesperrten und nur lesbaren Feldern (leer sonst)."""
    editierbar: bool
    einheit: str
    eingabe: object | None
    """Wert, den die Eingabe zeigt (``None``: leer)."""
    eingabe_text: str
    """Text für Textfelder und Tabellenzellen (zuletzt eingegebener Text, sonst der Wert)."""
    optionen: tuple[tuple[str, object], ...] | None
    """Auswahlliste (Text, Wert) bei Stufen- und Enumfeldern, sonst ``None``."""
    leer_text: str
    """Platzhalter bei leerer Eingabe (z. B. „Noch nicht gelesen“)."""
    aenderung_markiert: bool
    abweichung_set: bool
    beschreibung: str
    """Text für ``accessibleDescription`` (Zustand und Grund als Text)."""


@dataclass(frozen=True)
class Gesamtsperre:
    """Grund einer Gesamtsperre (Eingaben, Übernehmen, Laden, Speichern gesperrt)."""

    art: str
    grund: str
    handlung: str
    lesen_erlaubt: bool

    @property
    def text(self) -> str:
        """Text für das Hinweisband."""
        return f"{self.grund} {self.handlung}".strip()


def gesamtsperre(
    bild: Zustandsbild,
    *,
    psv_dialog_offen: bool | None = None,
    anregung_laeuft: bool = False,
) -> Gesamtsperre | None:
    """Gesamtsperre aus Zustandsbild und Zusatzangaben (Brief „Gesamtsperre“, UI-12).

    Reihenfolge: nicht verbunden, Betriebssperre (Skript hält das Gerät), Durchgang/Messung
    läuft, Anregung läuft, PSV-Einstellungsdialog offen. Nicht verbunden sperrt auch das Lesen.
    """
    if not bild.verbunden:
        return Gesamtsperre(
            "nicht_verbunden",
            f"{TEXT_KEIN_GERAET}.",
            "Zuerst mit dem Gerät verbinden.",
            lesen_erlaubt=False,
        )
    if bild.sperre is not None and bild.sperre.gesperrt:
        return Gesamtsperre("betriebssperre", bild.sperre.text, "", lesen_erlaubt=True)
    if bild.durchgang not in RUHE_ZUSTAENDE:
        return Gesamtsperre(
            "messung",
            "Messung läuft; Einstellungen sind gesperrt.",
            "Durchgang abwarten oder abbrechen.",
            lesen_erlaubt=True,
        )
    if anregung_laeuft:
        return Gesamtsperre(
            "anregung",
            "Anregung läuft; zum Ändern stoppen und neu starten.",
            "",
            lesen_erlaubt=True,
        )
    if psv_dialog_offen:
        return Gesamtsperre(
            "psv_dialog",
            "PSV-Einstellungsdialog ist offen; Schreiben gesperrt.",
            "Einstellungsdialog in PSV schließen, dann „Aus PSV zurücklesen“.",
            lesen_erlaubt=True,
        )
    return None


# --- Modell --------------------------------------------------------------------------------------


@dataclass
class EinstellungenModell:
    """Sollwerte, Istwerte und Zustände aller Felder der Seite.

    Parameters
    ----------
    katalog : Einstellungskatalog
        Katalog der neun Reiter (M1).
    editor_schluessel : collection of str
        Schlüssel, die der ``Editor`` im Reiter „Messen“ besitzt; sie sind hier nur lesbar
        (Brief „Verhältnis zum Editor“, Annahme). Leer: alle schreibbaren Felder bearbeitbar.
    """

    katalog: Einstellungskatalog = EINSTELLUNGSKATALOG
    editor_schluessel: Collection[str] = ()
    stufen: GeraeteStufen | None = None
    gelesen: bool = False
    stand_unbekannt: bool = False
    set_geladen: bool = False
    felder: dict[str, FeldModell] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._baue_felder()

    # --- Aufbau und Lesen ------------------------------------------------------------------

    def _baue_felder(self) -> None:
        alt = self.felder
        neu: dict[str, FeldModell] = {}
        kanaele = self.stufen.kanal_anzahl if self.stufen and self.stufen.kanal_anzahl else 0
        for spec in self.katalog:
            if spec.kanalbezogen:
                for i in range(1, kanaele + 1):
                    k = spec.schluessel_fuer(i)
                    neu[k] = alt.get(k) or FeldModell(k, spec, i)
            else:
                neu[spec.schluessel] = alt.get(spec.schluessel) or FeldModell(spec.schluessel, spec)
        self.felder = neu

    def kanal_anzahl(self) -> int:
        """Anzahl der Kanäle laut Gerät (0 ohne gelesenen Stand)."""
        return self.stufen.kanal_anzahl or 0 if self.stufen is not None else 0

    def feld(self, schluessel: str) -> FeldModell:
        """Feld zum Schlüssel (``KeyError`` bei unbekanntem Schlüssel)."""
        return self.felder[schluessel]

    def uebernimm_lesung(
        self, lesung: LesungBild, *, aus_set: bool = False, nach_schreiben: bool = False
    ) -> None:
        """Übernimmt einen gelesenen Gesamtstand: Ist, Soll und Basis werden gleich.

        Nicht übernommene Änderungen gehen verloren (die Oberfläche fragt vorher, UI-6).
        Mit ``aus_set`` gilt der Stand zusätzlich als Referenz „.set“ (R-091, UI-4). Mit
        ``nach_schreiben`` bleiben Soll, Basis und Rückmeldung (eingerastet, abgelehnt)
        von Feldern erhalten, die das Schreiben betraf; nur ihr Ist wird aktualisiert. Ein
        Lesefehler entfällt, sobald das Rücklesen den Wert liefert; Schreibfehler des Geräts
        bleiben stehen.
        """
        if lesung.stufen is not None:
            self.stufen = lesung.stufen
            self._baue_felder()
        for k, f in self.felder.items():
            grund = lesung.nicht_lesbar.get(k)
            if nach_schreiben and (f.nachgang or f.fehler or f.abgelehnt or f.geaendert):
                if k in lesung.werte:
                    f.ist, f.ist_bekannt = lesung.werte[k], True
                    if f.lese_fehler:  # Schreibfehler des Geräts bleiben stehen
                        f.fehler, f.lese_fehler = None, False
                continue
            f.abgelehnt = None
            f.nachgang = None
            f.eingabe_roh = None
            if k in lesung.werte:
                wert = lesung.werte[k]
                f.ist, f.ist_bekannt = wert, True
                f.soll, f.basis, f.basis_bekannt = wert, wert, True
                f.fehler = None
                if aus_set:
                    f.set_wert, f.set_bekannt = wert, True
            else:
                f.ist, f.ist_bekannt = None, False
                f.soll, f.basis, f.basis_bekannt = None, None, False
                f.fehler, f.lese_fehler = grund, True
                if aus_set:
                    f.set_wert, f.set_bekannt = None, False
        self.gelesen = True
        self.stand_unbekannt = False
        if aus_set:
            self.set_geladen = True

    def setze_ungelesen(self) -> None:
        """Führt den Stand als „nicht gelesen“, weil Verbindung oder Betriebsart gewechselt haben.

        Ist, Basis, Stufen und Rückmeldungen gehören zum früheren Gerät und entfallen. Eigene
        Eingaben (Soll ≠ Basis) bleiben als Änderungen stehen; ohne bekannte Basis gilt jede
        Eingabe als Änderung, auch wenn sie dem früheren Stand gleicht, damit „Übernehmen“ sie
        schreibt statt still nichts zu tun. Die ``.set``-Referenz bleibt (sie gehört zur Datei).
        """
        for f in self.felder.values():
            if not f.geaendert:
                f.soll = None
            f.ist, f.ist_bekannt = None, False
            f.basis, f.basis_bekannt = None, False
            f.fehler, f.lese_fehler = None, False
            f.abgelehnt = None
            f.nachgang = None
        self.stufen = None
        self._baue_felder()
        self.gelesen = False
        self.stand_unbekannt = False

    def markiere_lesefehler(self) -> None:
        """Merkt: das Lesen ist fehlgeschlagen, der angezeigte Stand ist nicht mehr gesichert."""
        self.stand_unbekannt = True

    def verwirf_aenderungen(self) -> None:
        """Setzt jeden Soll auf die Basis zurück (Quellenwechsel mit „Verwerfen“, UI-6)."""
        for f in self.felder.values():
            f.soll = f.basis if f.basis_bekannt else None
            f.abgelehnt = None
            f.eingabe_roh = None

    def vergiss_set(self) -> None:
        """Entfernt die ``.set``-Referenz (Wechsel zu „komplett neu“)."""
        self.set_geladen = False
        for f in self.felder.values():
            f.set_wert, f.set_bekannt = None, False

    # --- Eingabe -----------------------------------------------------------------------------

    def ist_schreibbar(self, f: FeldModell) -> bool:
        """Prüft, ob das Feld über COM schreibbar ist und nicht dem Editor gehört."""
        return f.spec.schreibbarkeit == "schreibbar" and f.spec.schluessel not in (
            self.editor_schluessel
        )

    def setze_eingabe(self, schluessel: str, roh: object) -> None:
        """Setzt den Sollwert aus einer Eingabe (Text oder Wert); prüft gegen Katalog und Gerät.

        Ein ungültiger Wert wird **nicht** übernommen (nicht in :meth:`aenderungen`); das Feld
        trägt den Grund mit gültigem Bereich bzw. den Stufen (UI-8). Die Prüfung im Gerät bleibt
        maßgeblich.
        """
        f = self.felder[schluessel]
        spec = f.spec
        f.abgelehnt = None
        f.fehler = None
        f.eingabe_roh = None
        wert: object = roh
        if isinstance(roh, str) and spec.typ in ("int", "float"):
            try:
                wert = _parse_zahl(roh, spec.typ == "int")
            except ValueError as fehler:
                grund = (
                    str(fehler) if isinstance(fehler, MehrdeutigFehler) else "Keine gültige Zahl"
                )
                f.eingabe_roh = roh
                f.abgelehnt = f"{grund}. {bereich_text(spec, self.stufen)}"
                f.soll = f.basis if f.basis_bekannt else None
                return
        try:
            f.soll = spec.pruefe(wert, self.stufen)
        except ValueError:
            f.eingabe_roh = roh if isinstance(roh, str) else None
            f.abgelehnt = f"Wert nicht zulässig. {bereich_text(spec, self.stufen)}"
            f.soll = f.basis if f.basis_bekannt else None
            return
        f.nachgang = None if f.geaendert else f.nachgang

    def aenderungen(self) -> dict[str, object]:
        """Sollwerte aller geänderten, gültigen, schreibbaren Felder (für ``setze_…``)."""
        return {
            k: f.soll
            for k, f in self.felder.items()
            if self.ist_schreibbar(f)
            and f.geaendert
            and f.abgelehnt is None
            and f.fehler is None
            and f.soll is not None
        }

    def anzahl_aenderungen(self, reiter: str | None = None) -> int:
        """Zahl der nicht übernommenen Änderungen (optional je Reiter)."""
        return sum(
            1
            for f in self.felder.values()
            if self.ist_schreibbar(f)
            and f.geaendert
            and f.abgelehnt is None
            and f.fehler is None
            and (reiter is None or f.spec.reiter == reiter)
        )

    def anzahl_fehler(self, reiter: str | None = None) -> int:
        """Zahl der Felder mit Fehler oder abgelehntem Wert."""
        return sum(
            1
            for f in self.felder.values()
            if (f.fehler is not None or f.abgelehnt is not None)
            and (reiter is None or f.spec.reiter == reiter)
        )

    def anzahl_abweichungen(self) -> int:
        """Zahl der Felder mit Soll ≠ Ist oder Rückmeldung des Geräts (eingerastet, still)."""
        return sum(
            1
            for f in self.felder.values()
            if not f.geaendert
            and (
                f.nachgang is not None
                or (f.soll is not None and f.ist_bekannt and not f._gleich(f.soll, f.ist))
            )
        )

    def anzahl_abweichungen_set(self) -> int:
        """Zahl der Felder, die von der geladenen ``.set`` abweichen."""
        return sum(1 for f in self.felder.values() if f.weicht_von_set_ab)

    # --- Ergebnis des Schreibens -----------------------------------------------------------

    def wende_ergebnis(self, ergebnis: ErgebnisBild) -> None:
        """Verarbeitet das Ergebnis von ``setze_geraete_einstellungen`` je Feld.

        Gerät rastet einen Wert ein: ``eingerastet auf <Wert> <Einheit>`` (UI-7); ändert es ein
        nicht angefordertes Feld still: „vom Gerät geändert“; Fehler und Ablehnung je Feld in
        Klartext. Bei Gesamtstatus ``abgelehnt`` ändert sich kein Feldwert.
        """
        for fe in ergebnis.felder:
            f = self.felder.get(fe.schluessel)
            if f is None:
                continue
            self._wende_feld(f, fe)
        for fe in ergebnis.still_geaendert:
            f = self.felder.get(fe.schluessel)
            if f is None:
                continue
            f.ist, f.ist_bekannt = fe.ist, fe.ist is not None
            f.soll, f.basis, f.basis_bekannt = fe.ist, fe.ist, fe.ist is not None
            f.nachgang = ("vom_geraet", f"vom Gerät geändert: {self._still_text(f, fe)}")
            f.fehler = None
        for schluessel, grund in (ergebnis.nicht_lesbar or {}).items():
            f = self.felder.get(schluessel)
            if f is not None and f.fehler is None:
                f.fehler, f.lese_fehler = f"Nicht lesbar: {grund}", True
        if ergebnis.status != "abgelehnt":
            self.gelesen = True

    @staticmethod
    def _still_text(f: FeldModell, fe: FeldErgebnisBild) -> str:
        if fe.text:
            return fe.text
        return f"{mit_einheit(f.spec, f.ist)}" if f.ist is not None else "Wert unbekannt"

    def _wende_feld(self, f: FeldModell, fe: FeldErgebnisBild) -> None:
        f.fehler = None
        f.abgelehnt = None
        status = fe.status
        if status == "abgelehnt":
            f.abgelehnt = fe.text or f"Abgelehnt. {bereich_text(f.spec, self.stufen)}"
            return
        if status in ("fehler", "nicht_gesetzt"):
            f.fehler, f.lese_fehler = fe.text or "Vom Gerät nicht übernommen", False
            return
        f.nachgang = None
        f.soll = fe.soll if fe.soll is not None else f.soll
        f.basis, f.basis_bekannt = f.soll, f.soll is not None
        if status == "nicht_lesbar" or fe.ist is None:
            f.ist, f.ist_bekannt = None, False
            f.fehler, f.lese_fehler = fe.text or "Ist nach dem Schreiben nicht lesbar", True
            return
        f.ist, f.ist_bekannt = fe.ist, True
        if status == "abweichung":
            f.nachgang = ("eingerastet", f"eingerastet auf {mit_einheit(f.spec, fe.ist)}")

    # --- Texte ----------------------------------------------------------------------------------

    def kopftext(self) -> str:
        """Zustandstext der Kopfleiste (UI-4, UI-5)."""
        if not self.gelesen and not self.aenderungen():
            return TEXT_STAND_UNGELESEN
        n = self.anzahl_aenderungen()
        if n:
            return (
                f"{n} Änderung nicht übernommen" if n == 1 else f"{n} Änderungen nicht übernommen"
            )
        if self.stand_unbekannt:
            return TEXT_STAND_UNBEKANNT
        fehler = self.anzahl_fehler()
        if fehler:
            nicht_lesbar = sum(
                1
                for f in self.felder.values()
                if f.lese_fehler and f.fehler is not None and f.abgelehnt is None
            )
            if nicht_lesbar == fehler:  # Lesen übernimmt nichts: „Rest übernommen“ wäre falsch
                return "1 Feld nicht lesbar" if fehler == 1 else f"{fehler} Felder nicht lesbar"
            return (
                f"{fehler} Fehler, Rest übernommen" if fehler > 1 else "1 Fehler, Rest übernommen"
            )
        a = self.anzahl_abweichungen()
        if a:
            return f"{a} Abweichung" if a == 1 else f"{a} Abweichungen"
        return TEXT_STAND_GLEICH

    def set_zaehler_text(self) -> str:
        """Zähler „n Abweichungen von .set“ (leer ohne geladene ``.set``)."""
        if not self.set_geladen:
            return ""
        n = self.anzahl_abweichungen_set()
        return f"{n} Abweichung von .set" if n == 1 else f"{n} Abweichungen von .set"

    def zeilen_status(self, kanal: int, reiter: str) -> str:
        """Status einer Kanalzeile: erster Fehler, sonst Änderungen, sonst Rückmeldung."""
        spalten = TABELLEN.get(cast(Reiter, reiter), ())
        felder = [
            self.felder[s.vorlage.replace("<i>", str(kanal))]
            for s in spalten
            if s.vorlage.replace("<i>", str(kanal)) in self.felder
        ]
        for s, f in zip(spalten, felder, strict=False):
            if f.fehler or f.abgelehnt:
                return f"{t.symbol('fehler')} {s.titel}: {f.fehler or f.abgelehnt}"
        n = sum(1 for f in felder if self.ist_schreibbar(f) and f.geaendert)
        if n:
            return f"{t.symbol('geaendert')} {n} geändert"
        for s, f in zip(spalten, felder, strict=False):
            if f.nachgang:
                return f"{t.symbol('warnung')} {s.titel}: {f.nachgang[1]}"
        return ""

    def reiter_zaehler(self, reiter: str) -> str:
        """Zählpunkt der Reiterliste: „Fehler“, „n geändert“ oder leer."""
        if self.anzahl_fehler(reiter):
            return "Fehler"
        n = self.anzahl_aenderungen(reiter)
        return f"{n} geändert" if n else ""

    # --- Anzeige --------------------------------------------------------------------------------

    def _optionen(self, f: FeldModell) -> tuple[tuple[str, object], ...] | None:
        spec = f.spec
        liste = stufen_von(spec, self.stufen)
        if liste is not None:
            return tuple((_zahl(x) if isinstance(x, float) else str(x), x) for x in liste)
        if spec.typ == "enum":
            return tuple((w.name, w.name) for w in spec.werte)
        return None

    def _grund_fest(self, f: FeldModell) -> tuple[str, bool]:
        """Grund einer festen Sperre und ``True``, wenn es eine reine Anzeige ist."""
        spec = f.spec
        if spec.schreibbarkeit == "nur_lesen":
            return ANZEIGE_GRUENDE.get(spec.schluessel, GRUND_ANZEIGE_STANDARD), True
        if spec.schreibbarkeit == "nur_anregung":
            return GRUND_GENERATOR, False
        if spec.schluessel in self.editor_schluessel:
            return TEXT_EDITOR_SCHLUESSEL, False
        optionen = self._optionen(f)
        if self.stufen is not None and spec.stufen_quelle is not None and not optionen:
            return TEXT_KEINE_STUFEN, False
        return "", False

    def anzeige(self, schluessel: str, sperre: Gesamtsperre | None = None) -> FeldAnzeige:
        """Anzeigedaten eines Feldes (Zustand, Texte, Editierbarkeit)."""
        f = self.felder[schluessel]
        spec = f.spec
        grund_fest, nur_anzeige = self._grund_fest(f)
        ist_wert = f.ist if f.ist_bekannt else None
        modus_fest = spec.schluessel == FELD_MODUS
        kein_geraet = sperre is not None and sperre.art == "nicht_verbunden"
        leer = TEXT_KEIN_GERAET if kein_geraet else TEXT_UNGELESEN
        if ist_wert is None and modus_fest:
            ist_wert = "Fft"
        ist_text = wert_text(spec, ist_wert) if ist_wert is not None else leer
        if f.soll is not None:
            soll_text = wert_text(spec, f.soll)
        elif f.eingabe_roh is not None:
            soll_text = f.eingabe_roh
        else:
            soll_text = "" if nur_anzeige else ist_text if ist_wert is None else ""
        if nur_anzeige:
            soll_text = ""
        if kein_geraet:
            ist_text, soll_text = leer, ""

        sym_fehler, sym_ok, sym_warn = t.symbol("fehler"), t.symbol("fertig"), t.symbol("warnung")
        zustand: FeldZustand
        status: str
        grund = grund_fest
        if sperre is not None and not nur_anzeige:
            zustand = FeldZustand.GESAMTSPERRE
            grund = sperre.grund
            kurz = SPERRE_KURZ.get(sperre.art, "gesperrt")
            status = f"{t.symbol('schloss')} gesperrt: {kurz}"
        elif f.fehler is not None:
            zustand, grund = FeldZustand.FEHLER, f.fehler
            status = f"{sym_fehler} {f.fehler}"
        elif f.abgelehnt is not None:
            zustand, grund = FeldZustand.ABGELEHNT, f.abgelehnt
            status = f"{sym_fehler} nicht übernommen: {f.abgelehnt}"
        elif nur_anzeige:
            zustand = FeldZustand.ANZEIGE
            status = f"{t.symbol('schloss')} nur Anzeige: {grund_fest}"
        elif grund_fest:
            zustand = FeldZustand.GESPERRT
            status = f"{t.symbol('schloss')} gesperrt: {grund_fest}"
        elif not f.ist_bekannt and f.soll is None:
            zustand = FeldZustand.UNGELESEN
            status = leer
        elif f.geaendert:
            zustand = FeldZustand.GEAENDERT
            status = f"{t.symbol('geaendert')} geändert"
        elif f.nachgang is not None:
            zustand = (
                FeldZustand.EINGERASTET
                if f.nachgang[0] == "eingerastet"
                else FeldZustand.VOM_GERAET
            )
            status = f"{sym_warn} {f.nachgang[1]}"
        elif f.soll is not None and f.ist_bekannt and not f._gleich(f.soll, f.ist):
            zustand = FeldZustand.ABWEICHUNG
            status = f"{sym_warn} Soll ≠ Ist"
        else:
            zustand = FeldZustand.GLEICH
            status = f"{sym_ok} ok"
        abweichung_set = f.weicht_von_set_ab and zustand not in (
            FeldZustand.ANZEIGE,
            FeldZustand.GESAMTSPERRE,
        )
        if abweichung_set:
            status += " – weicht von .set ab"
        optionen = self._optionen(f)
        editierbar = (
            self.ist_schreibbar(f)
            and sperre is None
            and not grund_fest
            and (spec.stufen_quelle is None or bool(optionen))
        )
        eingabe = f.soll if f.soll is not None else (ist_wert if not f.geaendert else None)
        if modus_fest:
            eingabe = "FFT"
        return FeldAnzeige(
            schluessel=schluessel,
            zustand=zustand,
            soll_text=soll_text,
            ist_text=ist_text,
            status_text=status,
            grund=grund,
            editierbar=editierbar,
            einheit=spec.einheit,
            eingabe=eingabe,
            eingabe_text=f.eingabe_roh
            if f.eingabe_roh is not None
            else wert_text(spec, eingabe)
            if eingabe is not None
            else "",
            optionen=optionen,
            leer_text=leer,
            aenderung_markiert=zustand is FeldZustand.GEAENDERT,
            abweichung_set=abweichung_set,
            beschreibung=f"{beschriftung(spec)}. {status}",
        )


# --- Hinweisband der Seite ------------------------------------------------------------------------


def hinweis_sperre(sperre: Gesamtsperre) -> Hinweis:
    """Hinweis für die Gesamtsperre mit Grund und Handlung (UI-12)."""
    return Hinweis("E1", f"{t.symbol('warnung')} {sperre.text}", "warn")


def hinweis_lesefehler(meldung: str) -> Hinweis:
    """Hinweis bei Lesefehler mit Knopf „Wiederholen“, ohne automatische Wiederholung (UI-13)."""
    return Hinweis(
        "E2",
        f"{t.symbol('fehler')} Lesen fehlgeschlagen: {meldung}",
        "fehler",
        (BandKnopf("wiederholen", "Wiederholen", primaer=True),),
        alarm=False,
    )


def hinweis_ergebnis(ergebnis: ErgebnisBild) -> Hinweis | None:
    """Hinweis zum Gesamtergebnis des Schreibens (``None`` bei vollständigem Erfolg)."""
    status = ergebnis.status
    if status == "gesetzt":
        return None
    meldung = ergebnis.meldung or ""
    if status == "abgelehnt":
        return Hinweis(
            "E3",
            f"{t.symbol('fehler')} Nichts geschrieben: {meldung}".strip(),
            "fehler",
        )
    if status == "teilweise":
        n = sum(1 for f in ergebnis.felder if f.status in ("fehler", "nicht_gesetzt", "abgelehnt"))
        return Hinweis(
            "E4",
            f"{t.symbol('fehler')} {n} Fehler, Rest übernommen. {meldung}".strip(),
            "fehler",
        )
    if status == "fehler":
        return Hinweis("E5", f"{t.symbol('fehler')} Gerätefehler: {meldung}".strip(), "fehler")
    return Hinweis(
        "E6",
        f"{t.symbol('warnung')} Übernommen, aber Gerät weicht ab (Soll ≠ Ist). {meldung}".strip(),
        "warn",
    )


def hinweis_quelle_neu() -> Hinweis:
    """Neutraler Hinweis zu „komplett neu“ (Brief „Quelle“)."""
    return Hinweis("E7", TEXT_QUELLE_NEU, "neutral")
