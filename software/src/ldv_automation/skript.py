"""Skriptschnittstelle: Warteschlange und Durchgänge aus eigenen Python-Skripten (R-080, SK-2).

Dünne Hülle über :class:`ldv_automation.sitzung.Sitzung`. Sie enthält **keine** eigene
Ablauflogik: Jede Prüfung von :meth:`Sitzung.starte` (Verbindung, Messdaten-Ordner,
Bandbreiten-Stufen, Betriebsart, Freischaltung) bleibt wirksam, Eingabefehler der Sitzung und
der Domäne (``ValueError``, ``KeyError``, ``IndexError``) werden unverändert durchgereicht.
Ein Durchgang aus dem Skript läuft durch dieselbe Steuerung wie einer aus der Oberfläche;
Ablauf und Messprotokoll unterscheiden sich nur in den Feldern ``quelle`` und ``skript``.

Kurzbeispiel (siehe ``software/docs/skript.md``)::

    from pathlib import Path
    from ldv_automation.skript import oeffne

    with oeffne(messdaten=Path("D:/Messdaten")) as s:
        m = s.messung("Platte_Mitte", "D:/psv/platte.set", parameter={"fft.linien": 800})
        s.setze_parameter(m, fft__linien=1600)
        bericht = s.trockenlauf()          # starten und auf das Ende warten
        print(bericht.ordner, bericht.zusammenfassung)

Threads: Das Skript läuft im Hauptthread; Geräte- und Wächter-Thread der Sitzung laufen im
Hintergrund (``oeffne(synchron=False)``, Standard). Mit ``synchron=True`` gibt es keine Threads:
:meth:`Durchgang.warte` treibt die Sitzung selbst voran (Tests mit Testuhr).

Betriebssperre: Beim Verbinden mit der **echten PSV** nimmt die Hülle die prozessübergreifende
Sperre (:mod:`ldv_automation.sperre`); solange sie gehalten wird, ist die Oberfläche gesperrt, und
umgekehrt verbindet kein Skript mit der PSV, solange die Oberfläche verbunden ist
(:class:`GeraetBelegt`). Gegen den Simulator gibt es keine Sperre.

Messen: Gegen den Simulator ist :meth:`SkriptSitzung.starte_messung` erlaubt. Gegen eine echte
PSV nur mit ``freigabe=SkriptFreigabe(aufbau_geprueft=True)`` (R-081, ADR-042): ohne sie
:class:`MessenGesperrt`, nichts wird gestartet. Die Freigabe schützt vor Versehen, nicht vor
Absicht; Messen gegen echte Hardware ist nicht am Gerät bestätigt. Anregung im Messweg (A5-3,
ADR-051) nur mit ``SkriptFreigabe(anregung_erlaubt=True, anregung_amplitude_max_v=...)``, höchstens
10 V; ohne Erklärung verweigert die Steuerung jede Messung mit ``generator.*``.

``.set`` laden und anzeigen: :meth:`SkriptSitzung.lade_set_datei` lädt über das Gerät und gibt den
danach gelesenen Stand zurück (``print(r.text())``); in ``NUR_LESEN`` wechselt es dafür nach
``TROCKENLAUF`` und bleibt dort (ADR-053). Nicht am Gerät bestätigt.
"""

from __future__ import annotations

import contextlib
import re
import sys
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from types import TracebackType
from uuid import UUID

from ldv_automation import sperre as _sperre
from ldv_automation.ablauf.anregung import AnregungsAuftrag
from ldv_automation.ablauf.einstellungen import (
    EinstellungsErgebnis,
    EinstellungsLesung,
    FeldErgebnis,
)
from ldv_automation.ablauf.fehlerstrategie import IMMER_ANHALTEN
from ldv_automation.ablauf.freigabe import (
    MAX_WIEDERHOLUNGEN_SKRIPT,
    FreigabeAbgelehnt,
    SkriptFreigabe,
    wiederholung_erlaubt,
)
from ldv_automation.ablauf.geraetestand import GeraeteStand
from ldv_automation.ablauf.probe import (
    PHASE_AUSGABE,
    PHASE_FEHLER,
    PHASE_GESPERRT,
    PHASE_UNKLAR,
    ProbeMoeglich,
    ProbeStatus,
)
from ldv_automation.ablauf.steuerung import ERWARTETER_MODUS, HINWEIS_SET_LADEN
from ldv_automation.ablauf.uhr import Echtzeituhr, Uhr
from ldv_automation.domaene.einstellungen import (
    EINSTELLUNGSKATALOG,
    REIHENFOLGE_REITER,
    Einstellungskatalog,
)
from ldv_automation.domaene.eintraege import Messung, MessungZustand, Pausenpunkt, pruefe_unicode
from ldv_automation.domaene.parameter import KATALOG, Parameterkatalog, ParameterWert
from ldv_automation.konfig import STANDARD, MessrechnerKonfig, lade_konfig
from ldv_automation.protokoll.ablage import in_messreihenfolge, sha256_datei
from ldv_automation.protokoll.messprotokoll import QUELLE_SKRIPT, lese_messprotokoll
from ldv_automation.sitzung import (
    Betriebsart,
    DurchgangErgebnis,
    DurchgangZustand,
    EintragBild,
    Fehlerentscheidung,
    Sitzung,
    SitzungsEreignis,
    Zustandsbild,
    Zustellung,
)
from ldv_automation.zusammenbau import (
    baue_benachrichtiger,
    braucht_sperre,
    erzeuge_achsenleser,
    erzeuge_fabrik,
    erzeuge_prozess_leser,
)

__all__ = [
    "STANDARD_POLITIK_MESSEN",
    "Anlass",
    "Durchgang",
    "DurchgangBericht",
    "DurchgangFehlgeschlagen",
    "EinstellungenFehlgeschlagen",
    "EinstellungsErgebnis",
    "EintragRef",
    "EntscheidungNoetig",
    "FehlerPolitik",
    "FeldErgebnis",
    "FreigabeAbgelehnt",
    "GeraetBelegt",
    "GeraetUnklar",
    "MessenGesperrt",
    "MessungRef",
    "PausenPolitik",
    "PausenpunktRef",
    "Politik",
    "ProbeFehlgeschlagen",
    "ProbeGesperrt",
    "ProbeMoeglich",
    "ProbeStatus",
    "SetLadeErgebnis",
    "SetLadenFehlgeschlagen",
    "SkriptFehler",
    "SkriptFreigabe",
    "SkriptSitzung",
    "SkriptTimeout",
    "Zustellung",
    "an",
    "oeffne",
]

TAKT_S = 0.05
"""Abfragetakt von :meth:`Durchgang.warte` in s (Zustandsbild lesen, Ereignisse leeren)."""

VERBINDEN_TIMEOUT_S = 30.0
"""Wie lange Verbinden und Betriebsartwechsel höchstens dauern dürfen (Zeit der Hülle-Uhr)."""

EINSTELLUNGEN_TIMEOUT_S = 300.0
"""Wie lange Einstellungen setzen höchstens dauert (Zeit der Hülle-Uhr; unbelegte Annahme)."""

SET_LADEN_TIMEOUT_S = 300.0
"""Wie lange :meth:`SkriptSitzung.lade_set_datei` höchstens wartet (Hülle-Uhr; **unbelegte
Annahme**, übernommen von :data:`EINSTELLUNGEN_TIMEOUT_S`; am Gerät nicht gemessen). Die eigentliche
Schranke ist die Aufrufgrenze der Steuerung im Geräte-Thread; ein Hänger endet dort als
``GERAET_UNKLAR``."""

PROBE_TIMEOUT_S = 60.0
"""Wie lange Starten und Stoppen der Probe-Anregung höchstens dauern (Hülle-Uhr; unbelegte Annahme).

Der Start enthält Schreiben, Rücklesen und das Warten auf den Gerätezustand (Frist 5 s), der
Stoppweg enthält ``Stop``, das Warten auf ``GESTOPPT`` (``stop_frist_s``) und das Abschalten."""

AUFRAEUMEN_TIMEOUT_S = 15.0
"""Wie lange das Beenden (Abbrechen, Trennen) höchstens wartet.

Beim Abbrechen und beim Stoppen der Probe kommt :meth:`Steuerung.abbruch_frist_s` hinzu
(Stop-Phase und Nachlauf der Anregung)."""

THREAD_ENDE_TIMEOUT_S = 5.0
"""Mindestzeit für das Ende des Geräte-Threads, wenn der Generator noch nicht bestätigt aus ist.

Hinzu kommt :meth:`Steuerung.nachlauf_frist_s`: So lange wartet der Nachlauf, den das Thread-Ende
auslöst, auf „gestoppt“, bevor er den Generator abschaltet."""

_STILLSTAND_RUNDEN = 3
"""Synchroner Modus: so viele Runden ohne Zustandsänderung und Ereignis gelten als Stillstand."""

_ABBRECHBAR = (
    DurchgangZustand.LAEUFT,
    DurchgangZustand.PAUSE_ANGEFORDERT,
    DurchgangZustand.PAUSIERT,
    DurchgangZustand.WARTET_AUF_BESTAETIGUNG,
    DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG,
)
"""Zustände, in denen :meth:`Sitzung.brich_ab` erlaubt ist (wie in ``Sitzung``)."""


# --- Fehlerklassen ---------------------------------------------------------------------------


class SkriptFehler(Exception):  # noqa: N818  (fachlicher Name)
    """Basisklasse der Fehler der Skriptschnittstelle (kein stiller Erfolg)."""


class MessenGesperrt(SkriptFehler):
    """Echte Messung nicht möglich (R-081): Freigabe oder Zeitlimit fehlt; nichts gestartet."""


class GeraetBelegt(SkriptFehler):
    """Die Betriebssperre ist nicht zu bekommen: Oberfläche oder anderes Skript hält das Gerät.

    ``stand`` (:class:`ldv_automation.sperre.SperrStand`) nennt Halter (Prozess-ID, Zeitpunkt,
    Skriptpfad bzw. „Oberfläche“) und Grund.
    """

    def __init__(self, stand: _sperre.SperrStand) -> None:
        super().__init__(stand.text())
        self.stand = stand


@dataclass(frozen=True, kw_only=True)
class Anlass:
    """Worauf ein Durchgang wartet (Fehlerentscheidung oder Pausenpunkt).

    Parameters
    ----------
    art : str
        ``"fehler"`` oder ``"pausenpunkt"``.
    eintrag_id : uuid.UUID or None
        ID der betroffenen Messung bzw. des Pausenpunkts.
    name : str
        Name der Messung bzw. Text des Pausenpunkts.
    text : str
        Fehlertext bzw. Pausenpunkttext.
    fehlerart : str or None
        Bei ``art == "fehler"`` die Fehlerart (``FehlerArt.value``), sonst ``None``.
    """

    art: str
    eintrag_id: UUID | None
    name: str
    text: str
    fehlerart: str | None = None


class EntscheidungNoetig(SkriptFehler):
    """Der Durchgang wartet auf eine Entscheidung, die die Politik nicht trifft (``ANHALTEN``).

    Der Durchgang bleibt stehen. ``info`` nennt den Anlass, ``durchgang`` erlaubt, ihn mit
    :meth:`Durchgang.wiederhole`, :meth:`~Durchgang.ueberspringe`, :meth:`~Durchgang.bestaetige`
    oder :meth:`~Durchgang.brich_ab` fortzusetzen und mit :meth:`~Durchgang.warte` weiter zu warten.
    """

    def __init__(self, info: Anlass, durchgang: Durchgang | None = None) -> None:
        wer = "Fehler" if info.art == "fehler" else "Pausenpunkt"
        super().__init__(f"Entscheidung nötig ({wer}): {info.name}: {info.text}")
        self.info = info
        self.durchgang = durchgang


class DurchgangFehlgeschlagen(SkriptFehler):
    """Durchgang endete nicht ``VOLLSTAENDIG`` (Abbruch, Gerät unklar); ``bericht`` hat Details."""

    def __init__(self, bericht: DurchgangBericht) -> None:
        ergebnis = bericht.ergebnis.value if bericht.ergebnis is not None else "offen"
        super().__init__(
            f"Durchgang nicht vollständig (Ergebnis: {ergebnis}); Ordner {bericht.ordner}; "
            f"Zusammenfassung {dict(bericht.zusammenfassung)}"
        )
        self.bericht = bericht


class GeraetUnklar(DurchgangFehlgeschlagen):
    """Der Gerätezustand ist unklar (Hänger): PSV am Gerät prüfen, kein weiterer Gerätezugriff."""


class EinstellungenFehlgeschlagen(SkriptFehler):
    """Einstellungen setzen ist nicht vollständig gelungen (R-090).

    Parameters
    ----------
    ergebnis : EinstellungsErgebnis
        Soll, Ist und Status je Feld; bei ``status == "abgelehnt"`` wurde nichts geschrieben,
        bei ``"teilweise"`` steht ein Teilzustand am Gerät (siehe ``ergebnis.felder``).
    """

    def __init__(self, ergebnis: EinstellungsErgebnis) -> None:
        super().__init__(ergebnis.text())
        self.ergebnis = ergebnis


_ZUSTAND_GESTOPPT = "gestoppt"
"""Wert von ``GeraeteZustand.GESTOPPT`` (nur der Wert, siehe Importrichtung)."""

_NICHT_GELESEN = "\N{EN DASH}"
"""Anzeige für ein Feld, das nicht gelesen werden konnte (nie ein erfundener Wert)."""

_KURZ_FELDER: tuple[str, ...] = (
    "allgemein.modus",
    "fft.bandbreite_hz",
    "fft.start_frequenz_hz",
    "fft.end_frequenz_hz",
    "fft.linien",
    "fft.aufloesung_hz",
    "fft.abtastfrequenz_hz",
    "fft.messzeit_s",
    "fft.ueberlappung_prozent",
    "mittelung.typ",
    "mittelung.anzahl",
    "trigger.quelle",
    "trigger.flanke",
    "trigger.pegel_prozent",
    "vibrometer.messbereich",
    "vibrometer.trackingfilter",
)
"""Katalogschlüssel der Kurzausgabe von :meth:`SetLadeErgebnis.text` (ohne Kanalfelder)."""

_KURZ_KANALFELDER: tuple[str, ...] = ("name", "fensterfunktion", "eingangsbereich_v")
"""Kanalfelder der Kurzausgabe, je aktivem Kanal (``kanal.<i>.aktiv`` ist wahr)."""

_KANAL_SCHLUESSEL = re.compile(r"kanal\.([1-9][0-9]*)\.([a-z0-9_]+)")

GENERATOR_AUS = "aus"
GENERATOR_AKTIV = "aktiv"
GENERATOR_UNBEKANNT = "unbekannt"


class SetLadenFehlgeschlagen(SkriptFehler):
    """``.set`` laden ist nicht vollständig gelungen (R-090).

    Parameters
    ----------
    ergebnis : SetLadeErgebnis
        Das Ergebnis mit Meldung und (soweit gelesen) dem Stand nach dem Versuch. Bei ``ok = False``
        kann ein Teilzustand am Gerät stehen (siehe ``ergebnis.meldung``) oder es wurde nichts
        geladen.
    """

    def __init__(self, ergebnis: SetLadeErgebnis) -> None:
        super().__init__(ergebnis.text())
        self.ergebnis = ergebnis


@dataclass(frozen=True, kw_only=True)
class SetLadeErgebnis:
    """Ergebnis von :meth:`SkriptSitzung.lade_set_datei` (Stand nach dem Laden, vom Gerät gelesen).

    Alle Werte sind **COM-Werte vom Gerät, nach dem Laden zurückgelesen** (SI wie am COM-Rand),
    keine aus der Datei gelesenen Werte. Das Dateiformat ist nicht dokumentiert.

    Parameters
    ----------
    ok : bool
        ``True`` nur, wenn geladen **und** der Stand gelesen wurde.
    pfad : str
        Absoluter Pfad der Datei.
    sha256 : str or None
        SHA-256 der Datei vor dem Laden (``None``, wenn nicht lesbar).
    meldung : str or None
        Klartext bei Fehler, Ablehnung oder Teilzustand (sonst ``None``).
    geraetezustand : str or None
        Gerätezustand zum Zeitpunkt der Lesung (``None``: nicht gelesen).
    werte, nicht_lesbar : mapping
        Gelesene Katalogwerte (Schlüssel wie :attr:`SkriptSitzung.einstellungskatalog`, Kanalfelder
        ``kanal.<i>.<feld>``) und nicht lesbare Felder mit Grund.
    messpunkte : int or None
        Anzahl Messpunkte nach dem Laden (``None``: nicht gelesen oder nichts geladen).
    generator : str
        ``"aus"`` nur, wenn gelesen ist, dass kein Generator ausgibt; ``"aktiv"``;
        ``"unbekannt"`` (nie als ``"aus"`` zu behandeln).
    generator_amplitude_v : float or None
        Amplitude in V, falls gelesen.
    hinweise : tuple of str
        Klartext-Hinweise (ersetzte Messpunkte, Modus, Generator, Betriebsartwechsel).
    betriebsart_vorher, betriebsart_nachher : Betriebsart
        Betriebsart vor und nach dem Aufruf.
    gewechselt : bool
        ``True`` nur bei Wechsel ``NUR_LESEN`` nach ``TROCKENLAUF`` (die Sitzung bleibt dort).
    """

    ok: bool
    pfad: str
    sha256: str | None
    meldung: str | None
    geraetezustand: str | None
    werte: Mapping[str, object]
    nicht_lesbar: Mapping[str, str]
    messpunkte: int | None
    generator: str
    generator_amplitude_v: float | None
    hinweise: tuple[str, ...]
    betriebsart_vorher: Betriebsart
    betriebsart_nachher: Betriebsart
    gewechselt: bool

    def text(self, voll: bool = False) -> str:
        """Kurzausgabe der Parameter (``voll=True``: alle gelesenen Felder nach Reitern).

        Felder, die nicht gelesen werden konnten, erscheinen als ``–`` mit Grund, nie als
        erfundener Wert. Der Generator ``unbekannt`` wird nie als ``aus`` angezeigt.
        """
        name = Path(self.pfad).name
        sha = f"SHA-256 {self.sha256[:12]}..." if self.sha256 else "SHA-256 nicht lesbar"
        zeilen = [
            f".set laden: {name} ({sha})",
            "Ergebnis: " + ("ok" if self.ok else f"FEHLER: {self.meldung or 'nicht geladen'}"),
        ]
        if self.gewechselt:
            zusatz = "bleibt so" if self.ok else "Laden nicht erfolgreich"
            zeilen.append(
                f"Betriebsart gewechselt {self.betriebsart_vorher.name} nach "
                f"{self.betriebsart_nachher.name} ({zusatz})"
            )
        if self.geraetezustand is not None:
            zeilen.append(f"Gerätezustand: {self.geraetezustand}")
        if self.werte or self.nicht_lesbar:
            zeilen.append("Werte vom Gerät nach dem Laden gelesen (nicht aus der Datei):")
            zeilen.extend(
                _voll_zeilen(self.werte, self.nicht_lesbar)
                if voll
                else _kurz_zeilen(self.werte, self.nicht_lesbar)
            )
        if self.messpunkte is not None:
            zeilen.append(f"Messpunkte: {self.messpunkte}")
        generator = f"Generator: {self.generator}"
        if self.generator_amplitude_v is not None:
            generator += f" (Amplitude {self.generator_amplitude_v:g} V)"
        zeilen.append(generator)
        zeilen.extend(f"Hinweis: {h}" for h in self.hinweise)
        return "\n".join(zeilen)


def _spec_zu(schluessel: str) -> tuple[str, str]:
    """Katalogvorlage-Schlüssel und Anzeigename zu einem (ggf. Kanal-)Schlüssel."""
    treffer = _KANAL_SCHLUESSEL.fullmatch(schluessel)
    if treffer is None:
        return schluessel, schluessel
    return f"kanal.<i>.{treffer.group(2)}", f"Kanal {treffer.group(1)} {treffer.group(2)}"


def _wert_text(schluessel: str, wert: object) -> str:
    """Wert mit Einheit aus dem Katalog (Wahrheitswerte als ja/nein)."""
    vorlage, _ = _spec_zu(schluessel)
    try:
        einheit = EINSTELLUNGSKATALOG.vorlage(vorlage).einheit
    except ValueError:  # nicht im Katalog: ohne Einheit anzeigen
        einheit = ""
    if isinstance(wert, bool):
        text = "ja" if wert else "nein"
    elif isinstance(wert, float):
        text = f"{wert:g}"
    elif isinstance(wert, tuple):
        text = ", ".join(f"{w:g}" if isinstance(w, float) else str(w) for w in wert)
    else:
        text = str(wert)
    return f"{text} {einheit}" if einheit else text


def _feld_zeile(
    schluessel: str, werte: Mapping[str, object], nicht_lesbar: Mapping[str, str]
) -> str | None:
    """Zeile ``schl: wert einheit`` bzw. ``schl: – (Grund)``; ``None``, wenn nicht gemeldet."""
    if schluessel in werte:
        return f"  {schluessel}: {_wert_text(schluessel, werte[schluessel])}"
    if schluessel in nicht_lesbar:
        return f"  {schluessel}: {_NICHT_GELESEN} ({nicht_lesbar[schluessel]})"
    return None


def _kanaele(werte: Mapping[str, object], nicht_lesbar: Mapping[str, str]) -> list[int]:
    """Kanalnummern, zu denen etwas gelesen oder als nicht lesbar gemeldet wurde."""
    nummern = set()
    for schluessel in (*werte, *nicht_lesbar):
        treffer = _KANAL_SCHLUESSEL.fullmatch(schluessel)
        if treffer is not None:
            nummern.add(int(treffer.group(1)))
    return sorted(nummern)


def _kurz_zeilen(werte: Mapping[str, object], nicht_lesbar: Mapping[str, str]) -> list[str]:
    zeilen = [z for k in _KURZ_FELDER if (z := _feld_zeile(k, werte, nicht_lesbar)) is not None]
    for i in _kanaele(werte, nicht_lesbar):
        if werte.get(f"kanal.{i}.aktiv") is not True:  # nur aktive Kanäle
            continue
        zeilen.append(f"  Kanal {i} (aktiv):")
        for feld in _KURZ_KANALFELDER:
            zeile = _feld_zeile(f"kanal.{i}.{feld}", werte, nicht_lesbar)
            if zeile is not None:
                zeilen.append("  " + zeile)
    return zeilen


def _voll_zeilen(werte: Mapping[str, object], nicht_lesbar: Mapping[str, str]) -> list[str]:
    zeilen: list[str] = []
    kanaele = _kanaele(werte, nicht_lesbar)
    for reiter in REIHENFOLGE_REITER:
        reiterzeilen: list[str] = []
        for spec in EINSTELLUNGSKATALOG.eintraege(reiter):
            schluessel = (
                [spec.schluessel_fuer(i) for i in kanaele]
                if spec.kanalbezogen
                else [spec.schluessel]
            )
            for k in schluessel:
                zeile = _feld_zeile(k, werte, nicht_lesbar)
                if zeile is not None:
                    reiterzeilen.append(zeile)
        if reiterzeilen:
            zeilen.append(f" {reiter}:")
            zeilen.extend(reiterzeilen)
    return zeilen


def _generator_aus_stand(stand: GeraeteStand | None) -> tuple[str, float | None]:
    """``aus`` nur bei gelesenem, unbedenklichem Stand; sonst ``aktiv`` bzw. ``unbekannt``."""
    if stand is None or stand.fehler is not None:
        return GENERATOR_UNBEKANNT, None
    g = stand.generator
    if g.aktiv is True or g.generatoren_an is True:
        return GENERATOR_AKTIV, g.amplitude_v
    if g.unbedenklich:
        return GENERATOR_AUS, g.amplitude_v
    return GENERATOR_UNBEKANNT, g.amplitude_v


def baue_set_ladeergebnis(
    *,
    pfad: str,
    sha256: str | None,
    lesung: EinstellungsLesung | None,
    stand: GeraeteStand | None,
    vorher: Betriebsart,
    nachher: Betriebsart,
    meldung: str | None = None,
) -> SetLadeErgebnis:
    """Baut das Ergebnis aus Lesung und Gerätestand (reine Funktion, kein Gerätezugriff).

    Der Gerätestand (Messpunkte, Generator) gilt nur, wenn er **nach diesem Laden** gelesen wurde
    (Quelle ``nach Laden von <pfad>`` bzw. ``nach fehlgeschlagenem Laden von <pfad>``) und die
    Lesung nicht „nichts geladen“ meldet; sonst bleibt er unbekannt (kein Wert eines früheren
    Stands als Ergebnis dieses Aufrufs). ``lesung = None``: es wurde kein Ladeversuch gemacht.
    ``meldung`` ersetzt die Meldung der Lesung (z. B. bei abgebrochenem Betriebsartwechsel).
    """
    gewechselt = vorher is Betriebsart.NUR_LESEN and nachher is Betriebsart.TROCKENLAUF
    gemeldet = meldung if meldung is not None else (lesung.meldung if lesung else None)
    versucht = lesung is not None and "nichts geladen" not in (lesung.meldung or "")
    frisch = (
        versucht
        and stand is not None
        and stand.quelle in (f"nach Laden von {pfad}", f"nach fehlgeschlagenem Laden von {pfad}")
    )
    nutzstand = stand if frisch else None
    generator, amplitude = _generator_aus_stand(nutzstand)
    werte = dict(lesung.werte) if lesung is not None else {}
    nicht_lesbar = dict(lesung.nicht_lesbar) if lesung is not None else {}
    ok = lesung is not None and lesung.ok and meldung is None
    hinweise: list[str] = []
    if gewechselt and ok:
        hinweise.append(
            "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF und bleibt so: Schreibzugriffe "
            "(Einstellungen setzen, .set laden) sind in dieser Sitzung jetzt erlaubt; Messen "
            "bleibt der Betriebsart MESSEN und der Freigabe vorbehalten."
        )
    elif gewechselt:
        hinweise.append(
            "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF, das Laden war nicht erfolgreich: "
            "die Sitzung steht weiter in TROCKENLAUF (ohne verbundenes Gerät ist nichts "
            "geladen und kein Schreibzugriff möglich); Stand mit der Meldung prüfen."
        )
    if versucht:
        hinweise.append(HINWEIS_SET_LADEN)
        hinweise.append(
            "Messungen ohne eigene .set laufen mit diesem Stand (Messpunkte, Abgleich, Generator)."
        )
    modus = werte.get("allgemein.modus")
    if modus is not None and modus != ERWARTETER_MODUS:
        hinweise.append(
            f"Modus nach dem Laden {modus!r}, erwartet {ERWARTETER_MODUS!r}; "
            "der Messablauf lehnt andere Modi ab."
        )
    if versucht and generator == GENERATOR_AKTIV:
        hinweise.append(
            "Generator in der .set AKTIV. Die Software schaltet ihn nie selbst ein; ein Scan würde "
            "ihn aber starten (ScanEx). Skript-Messen ohne erklärte Anregung wird verweigert "
            "(S-32); vor dem Messen am Gerät prüfen."
        )
    elif versucht and generator == GENERATOR_UNBEKANNT:
        hinweise.append(
            "Generatorzustand nach dem Laden unbekannt (nicht lesbar): nicht als aus behandeln; "
            "vor dem Messen am Gerät prüfen."
        )
    return SetLadeErgebnis(
        ok=ok,
        pfad=pfad,
        sha256=sha256,
        meldung=gemeldet if not ok else None,
        geraetezustand=lesung.geraetezustand if lesung is not None else None,
        werte=werte,
        nicht_lesbar=nicht_lesbar,
        messpunkte=nutzstand.messpunkte if nutzstand is not None else None,
        generator=generator,
        generator_amplitude_v=amplitude,
        hinweise=tuple(hinweise),
        betriebsart_vorher=vorher,
        betriebsart_nachher=nachher,
        gewechselt=gewechselt,
    )


class ProbeGesperrt(SkriptFehler):
    """Die Probe-Anregung ist gesperrt (R-092, ADR-035); am Gerät wurde nichts verändert.

    Parameters
    ----------
    code : str
        Grund (``ldv_automation.ablauf.anregung.CODE_*``, oder ``probe_nicht_moeglich``).
    text : str
        Klartext.
    status : ProbeStatus or None
        Status der Probe (``None``: die Hülle hat schon vor dem Befehl abgelehnt).
    """

    def __init__(self, code: str, text: str, status: ProbeStatus | None = None) -> None:
        super().__init__(f"Probe-Anregung gesperrt ({code}): {text}")
        self.code = code
        self.status = status


class ProbeFehlgeschlagen(SkriptFehler):
    """Start oder Stoppweg der Probe-Anregung ist gescheitert (Generator evtl. noch an).

    ``status.phase`` ist ``fehler`` oder ``unklar``; ``status.stopp`` nennt die Abweichungen des
    Stoppwegs. **PSV am Gerät prüfen:** ob der Generator ausgibt, ist dann nicht bestätigt.
    """

    def __init__(self, text: str, status: ProbeStatus) -> None:
        super().__init__(text)
        self.status = status


class SkriptTimeout(SkriptFehler):
    """``timeout_s`` ist abgelaufen oder es geht nicht weiter. Der Durchgang läuft weiter."""


# --- Politik ---------------------------------------------------------------------------------


class FehlerPolitik(Enum):
    """Wie :meth:`Durchgang.warte` einen Messfehler beantwortet (``WARTET_AUF_ENTSCHEIDUNG``)."""

    ANHALTEN = "anhalten"
    """Durchgang anhalten, :class:`EntscheidungNoetig` werfen (Standard, entspricht O1)."""
    ABBRECHEN = "abbrechen"
    """Durchgang abbrechen."""
    UEBERSPRINGEN = "ueberspringen"
    """Haken „bei Fehler überspringen“ (R-019): Die Steuerung überspringt gewöhnliche Messfehler
    selbst. Fehler, die sie nicht überspringt (Gerät unklar, Verweigerung, Abweichung, fremde
    Aktivität), lässt das Skript stehen: :class:`EntscheidungNoetig`."""
    WIEDERHOLEN = "wiederholen"
    """Messung wiederholen, höchstens ``max_wiederholungen`` Mal je Messung, danach abbrechen."""


class PausenPolitik(Enum):
    """Wie :meth:`Durchgang.warte` einen Pausenpunkt beantwortet."""

    ANHALTEN = "anhalten"
    """Am Pausenpunkt stehen bleiben, :class:`EntscheidungNoetig` werfen (Standard)."""
    BESTAETIGEN = "bestaetigen"
    """Pausenpunkt selbst bestätigen (das Skript übernimmt die Verantwortung der Person)."""


@dataclass(frozen=True, kw_only=True)
class Politik:
    """Entscheidungen, die :meth:`Durchgang.warte` anstelle einer Person trifft.

    Ohne ``UEBERSPRINGEN`` gilt die Strategie ``PausierenUndNachfragen``: Der Durchgang hält bei
    jedem Fehler und Pausenpunkt an; die Hülle beantwortet das über ``Sitzung.entscheide`` bzw.
    ``bestaetige`` wie eine Person in der Oberfläche. ``fehler=UEBERSPRINGEN`` setzt beim Start
    den Haken „bei Fehler überspringen“ (R-019) wie in der Oberfläche.

    Parameters
    ----------
    fehler : FehlerPolitik
        Verhalten bei einem Messfehler.
    max_wiederholungen : int
        Pflicht-Obergrenze bei ``WIEDERHOLEN`` (1 bis
        :data:`~ldv_automation.ablauf.freigabe.MAX_WIEDERHOLUNGEN_SKRIPT` = 2, je Messung);
        danach wird abgebrochen. Bei den anderen Politiken muss sie 0 sein.
    pausenpunkt : PausenPolitik
        Verhalten an einem Pausenpunkt.

    Raises
    ------
    ValueError
        Bei ``WIEDERHOLEN`` ohne Obergrenze ≥ 1, bei einer Obergrenze über 2 (N6, R-081: nie mehr
        als zwei Wiederholungen je Messung, schon beim Anlegen), bei einer Obergrenze ohne
        ``WIEDERHOLEN`` oder bei ungültigen Typen.
    """

    fehler: FehlerPolitik = FehlerPolitik.ANHALTEN
    max_wiederholungen: int = 0
    pausenpunkt: PausenPolitik = PausenPolitik.ANHALTEN

    def __post_init__(self) -> None:
        if not isinstance(self.fehler, FehlerPolitik) or not isinstance(
            self.pausenpunkt, PausenPolitik
        ):
            raise ValueError("Politik: fehler und pausenpunkt müssen Politik-Werte sein")
        zahl = self.max_wiederholungen
        if isinstance(zahl, bool) or not isinstance(zahl, int) or zahl < 0:
            raise ValueError(f"Politik: max_wiederholungen muss eine Ganzzahl ≥ 0 sein: {zahl!r}")
        if zahl > MAX_WIEDERHOLUNGEN_SKRIPT:
            raise ValueError(
                f"Politik: max_wiederholungen darf höchstens {MAX_WIEDERHOLUNGEN_SKRIPT} sein "
                f"(N6, R-081; angegeben: {zahl})"
            )
        if self.fehler is FehlerPolitik.WIEDERHOLEN and zahl < 1:
            raise ValueError(
                "Politik: WIEDERHOLEN braucht eine Obergrenze max_wiederholungen ≥ 1 "
                "(endloses Wiederholen ist nicht erlaubt)"
            )
        if self.fehler is not FehlerPolitik.WIEDERHOLEN and zahl != 0:
            raise ValueError("Politik: max_wiederholungen gilt nur bei FehlerPolitik.WIEDERHOLEN")


STANDARD_POLITIK = Politik()
"""Standardpolitik: bei Fehler und Pausenpunkt anhalten (:class:`EntscheidungNoetig`)."""

STANDARD_POLITIK_MESSEN = Politik(fehler=FehlerPolitik.ABBRECHEN)
"""Standardpolitik von ``messen(freigabe=...)`` (R-081, A5-2): bei einem Fehler abbrechen.

Ohne Person am Gerät bleibt der Durchgang nie mit belegtem Gerät stehen. Pausenpunkte: ``ANHALTEN``
(das Skript wählt selbst, Entscheidung 2026-12-16). Wiederholen ist nur auf ausdrückliche Wahl
möglich (höchstens 2, nur bei GERAET, ZEITLIMIT, KEINE_DATEI)."""


# --- Verweise und Bericht --------------------------------------------------------------------


@dataclass(frozen=True)
class EintragRef:
    """Verweis auf einen Eintrag der Warteschlange (stabil über Umbenennen und Verschieben)."""

    id: UUID


@dataclass(frozen=True)
class MessungRef(EintragRef):
    """Verweis auf eine Messung; ``name`` ist der Name beim Anlegen (nur zur Anzeige)."""

    name: str = ""


@dataclass(frozen=True)
class PausenpunktRef(EintragRef):
    """Verweis auf einen Pausenpunkt; ``text`` ist der Text beim Anlegen."""

    text: str = ""


Ziel = EintragRef | UUID | str
"""Ziel einer Änderung: Verweis, UUID oder Name einer Messung (eindeutig)."""


@dataclass(frozen=True, kw_only=True)
class DurchgangBericht:
    """Ergebnis eines beendeten (oder bei Gerät unklar abgebrochenen) Durchgangs.

    Parameters
    ----------
    ergebnis : DurchgangErgebnis or None
        ``VOLLSTAENDIG``, ``ABGEBROCHEN`` oder ``GERAET_UNKLAR``; ``None``, wenn der Durchgang
        bei unklarem Gerät noch nicht beendet ist.
    ordner : pathlib.Path or None
        Durchgangsordner mit Ereignisprotokoll, Warteschlangenkopie, Mess- und Protokolldateien.
    zusammenfassung : mapping
        Anzahl je Zustand der Messungen des Durchgangs (wie in der Oberfläche).
    messprotokolle : tuple of pathlib.Path
        Messprotokolle (``*.protokoll.json``) in Reihenfolge der Messungen.
    messdateien : tuple of pathlib.Path
        Messdateien (``*.svd``); beim Trockenlauf leer.
    bild : Zustandsbild
        Zustandsbild beim Ende.
    vollstaendig : bool
        ``True`` nur, wenn der Durchgang ``VOLLSTAENDIG`` endete, mindestens eine Messung fertig
        wurde **und** keine Messung fehlschlug oder übersprungen wurde.
    """

    ergebnis: DurchgangErgebnis | None
    ordner: Path | None
    zusammenfassung: Mapping[str, int]
    messprotokolle: tuple[Path, ...]
    messdateien: tuple[Path, ...]
    bild: Zustandsbild
    vollstaendig: bool

    def lese_messprotokolle(self) -> list[dict[str, object]]:
        """Liest die Messprotokolle (Schema 2, 3 und 4, :func:`lese_messprotokoll`)."""
        return [lese_messprotokoll(p) for p in self.messprotokolle]


# --- Skriptangaben ---------------------------------------------------------------------------


def ermittle_skript(pfad: Path | None = None) -> dict[str, object]:
    """Pfad und SHA-256 des laufenden Skripts für das Messprotokoll (Feld ``skript``).

    Parameters
    ----------
    pfad : pathlib.Path or None
        Skriptdatei; ``None``: ``__main__.__file__``, sonst ``sys.argv[0]``.

    Returns
    -------
    dict
        ``pfad``, ``sha256`` und ``grund``. Ist die Datei nicht ermittelbar oder nicht lesbar,
        sind ``pfad`` bzw. ``sha256`` ``None`` und ``grund`` nennt die Ursache; es wird nichts
        erraten.
    """
    kandidat: str | None
    if pfad is not None:
        kandidat = str(pfad)
    else:
        kandidat = getattr(sys.modules.get("__main__"), "__file__", None)
        if not isinstance(kandidat, str) and sys.argv and sys.argv[0] not in ("", "-c", "-m"):
            kandidat = sys.argv[0]
    if not isinstance(kandidat, str) or not kandidat:
        return {
            "pfad": None,
            "sha256": None,
            "grund": "Kein Skriptpfad ermittelbar (interaktive Sitzung oder Notebook)",
        }
    datei = Path(kandidat)
    try:
        aufgeloest = datei.resolve()
    except OSError:  # pragma: no cover - Auflösen scheitert praktisch nie
        aufgeloest = datei
    try:
        pruefsumme = sha256_datei(aufgeloest)
    except OSError as fehler:
        return {
            "pfad": str(aufgeloest),
            "sha256": None,
            "grund": f"Skriptdatei nicht lesbar: {fehler}",
        }
    return {"pfad": str(aufgeloest), "sha256": pruefsumme, "grund": None}


# --- Hülle -----------------------------------------------------------------------------------


def _anlass_fehler(bild: Zustandsbild) -> Anlass:
    e = next((x for x in bild.eintraege if x.id == bild.fehler_eintrag_id), None)
    text = bild.fehlertext or (e.fehlertext if e is not None else None) or "unbekannter Fehler"
    return Anlass(
        art="fehler",
        eintrag_id=bild.fehler_eintrag_id,
        name=e.name if e is not None else "",
        text=text,
        fehlerart=e.fehlerart if e is not None else None,
    )


def _anlass_pausenpunkt(bild: Zustandsbild) -> Anlass:
    p = next((x for x in bild.eintraege if x.id == bild.pausenpunkt_id), None)
    text = p.text if p is not None else "(Pausenpunkt)"
    return Anlass(art="pausenpunkt", eintrag_id=bild.pausenpunkt_id, name=text, text=text)


def _wartezustand(bild: Zustandsbild) -> tuple[str, UUID, int | None] | None:
    """Identität des Wartezustands im Bild: ``(art, Eintrag-ID, Versuch)``, sonst ``None``.

    Fehler: Messung und ihr Versuch (eine Wiederholung derselben Messung ist ein neuer
    Wartezustand); Pausenpunkt: seine ID. ``None``: kein Wartezustand oder die Steuerung hat
    die Antwort schon übernommen und die ID bereits gelöscht (Zustand wechselt gleich).
    """
    if bild.durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG:
        eid = bild.fehler_eintrag_id
        if eid is None:
            return None
        e = next((x for x in bild.eintraege if x.id == eid), None)
        return ("fehler", eid, e.versuch if e is not None else None)
    if bild.durchgang is DurchgangZustand.WARTET_AUF_BESTAETIGUNG:
        pid = bild.pausenpunkt_id
        return None if pid is None else ("pausenpunkt", pid, None)
    return None


class Durchgang:
    """Ein gestarteter Durchgang: warten, Live-Eingriffe, Zustand (von ``starte_*`` erzeugt).

    Nicht blockierend: Der Durchgang läuft im Hintergrund, bis :meth:`warte` aufgerufen wird.
    Im synchronen Modus (``oeffne(synchron=True)``) läuft er erst in :meth:`warte`.
    """

    def __init__(
        self,
        huelle: SkriptSitzung,
        name: str,
        politik: Politik,
        ordner_vorher: str | None,
        *,
        mit_freigabe: bool = False,
    ) -> None:
        self._huelle = huelle
        self.name = name
        self.politik = politik
        self._ordner_vorher = ordner_vorher
        self._mit_freigabe = mit_freigabe  # Start mit Skript-Freigabe (echte Messung, R-081)
        self._verwerfungen_vorher = len(huelle._verwerfungen)
        self._wiederholt: dict[UUID, int] = {}
        # Identität des Wartezustands (siehe ``_wartezustand``) beim letzten Senden einer Antwort:
        # Im Thread-Betrieb steht der Zustand noch, bis die Steuerung den Befehl verarbeitet hat;
        # ohne diesen Merker würde jede Warte-Runde denselben Befehl erneut senden. Die
        # Identität stammt aus dem atomar gebauten Zustandsbild, nicht aus dem Ereigniszähler:
        # Steuerung setzt Zustand und Ereignis nicht atomar (AN-FLAKY).
        self._gesendet_bei: tuple[str, UUID, int | None] | None = None
        # Wartezustand, bei dem der Rückruf zuletzt gelaufen ist: je Wartezustand höchstens
        # einmal, auch über mehrere ``warte``-Aufrufe (z. B. nach ``EntscheidungNoetig``).
        self._rueckruf_bei: tuple[str, UUID, int | None] | None = None

    @property
    def bild(self) -> Zustandsbild:
        """Aktuelles Zustandsbild der Sitzung."""
        return self._huelle.sitzung.zustandsbild()

    @property
    def zustand(self) -> DurchgangZustand:
        """Zustand des Durchgangs (``BEENDET``: auch noch der des vorherigen, bis dieser läuft)."""
        return self.bild.durchgang

    @property
    def offener_fehler(self) -> Anlass | None:
        """Der Fehler, auf dessen Entscheidung der Durchgang wartet, sonst ``None``."""
        bild = self.bild
        if bild.durchgang is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG:
            return _anlass_fehler(bild)
        return None

    @property
    def offener_pausenpunkt(self) -> Anlass | None:
        """Der Pausenpunkt, auf dessen Bestätigung der Durchgang wartet, sonst ``None``."""
        bild = self.bild
        if bild.durchgang is DurchgangZustand.WARTET_AUF_BESTAETIGUNG:
            return _anlass_pausenpunkt(bild)
        return None

    # --- Live-Eingriffe (wie die Knöpfe der Oberfläche; ValueError mit Grund bei falschem Zustand)

    def pausiere(self) -> None:
        """Pause nach der laufenden Messung anfordern."""
        self._huelle.sitzung.pausiere()

    def setze_fort(self) -> None:
        """Einen pausierten Durchgang fortsetzen."""
        self._huelle.sitzung.setze_fort()

    def brich_ab(self) -> None:
        """Durchgang abbrechen (laufende eigene Messung wird gestoppt)."""
        self._antworte(lambda: self._huelle.sitzung.brich_ab())

    def bestaetige(self) -> None:
        """Erreichten Pausenpunkt bestätigen."""
        self._antworte(lambda: self._huelle.sitzung.bestaetige())

    def wiederhole(self) -> None:
        """Fehlgeschlagene Messung wiederholen (zählt nicht auf ``max_wiederholungen``)."""
        self._antworte(lambda: self._huelle.sitzung.entscheide(Fehlerentscheidung.WIEDERHOLEN))

    def ueberspringe(self) -> None:
        """Fehlgeschlagene Messung überspringen."""
        self._antworte(lambda: self._huelle.sitzung.entscheide(Fehlerentscheidung.UEBERSPRINGEN))

    def _antworte(self, senden: Callable[[], None]) -> None:
        """Sendet eine Antwort auf einen Wartezustand und merkt sie.

        Gilt für Antworten der Politik und für solche, die ein Rückruf oder das Skript selbst
        über die Live-Eingriffe sendet (der Merker wird nur nach erfolgreichem Senden gesetzt;
        bei ``ValueError`` bleibt er unverändert). Der Merker bezeichnet den Wartezustand, auf
        den die Antwort zielt (Bild vor dem Senden); er hängt nicht davon ab, ob :meth:`warte`
        das Wartereignis schon abgeholt hat.
        """
        schluessel = _wartezustand(self.bild)
        senden()
        self._gesendet_bei = schluessel

    # --- Warten -------------------------------------------------------------------------------

    def warte(
        self,
        *,
        bei_ereignis: Callable[[SitzungsEreignis], None] | None = None,
        bei_pausenpunkt: Callable[[Anlass], None] | None = None,
        bei_fehler: Callable[[Anlass], None] | None = None,
        timeout_s: float | None = None,
        streng: bool = True,
    ) -> DurchgangBericht:
        """Wartet auf das Ende des Durchgangs und beantwortet Pausenpunkte und Fehler.

        Parameters
        ----------
        bei_ereignis : callable, optional
            Wird für jedes Ereignis der Sitzung aufgerufen (Fortschritt, Zustandswechsel, …).
        bei_pausenpunkt : callable, optional
            Wird aufgerufen, wenn ein Pausenpunkt erreicht ist; darf selbst
            :meth:`bestaetige` oder :meth:`brich_ab` aufrufen. Eine solche Antwort gilt als
            Antwort (auch im Thread-Betrieb, in dem der Zustand erst später wechselt): Es wird
            weder ``politik.pausenpunkt`` angewandt noch derselbe Pausenpunkt ein zweites Mal
            beantwortet. Wartet der Durchgang danach noch ohne Antwort, gilt die Politik. Der
            Rückruf läuft je Wartezustand höchstens einmal, auch über mehrere ``warte``-Aufrufe
            (z. B. nach :class:`EntscheidungNoetig`).
        bei_fehler : callable, optional
            Wird bei einer Fehlerentscheidung aufgerufen; darf :meth:`wiederhole`,
            :meth:`ueberspringe` oder :meth:`brich_ab` aufrufen. Eine solche Antwort gilt als
            Antwort (wie bei ``bei_pausenpunkt``). Wartet der Durchgang danach noch ohne
            Antwort, gilt ``politik.fehler``.
        timeout_s : float, optional
            Höchstdauer in s (Zeit der Hülle-Uhr); ``None``: ohne Grenze (Strg+C bricht ab).
        streng : bool
            ``True`` (Standard): Endet der Durchgang nicht ``VOLLSTAENDIG`` (auch Abbruch), wird
            :class:`DurchgangFehlgeschlagen` geworfen (:class:`GeraetUnklar` bei unklarem Gerät),
            nie ein stiller Erfolg. ``False``: Der Bericht wird immer zurückgegeben.

        Returns
        -------
        DurchgangBericht
            Ergebnis des beendeten Durchgangs.

        Raises
        ------
        EntscheidungNoetig
            Bei Fehler oder Pausenpunkt mit Politik ``ANHALTEN``; der Durchgang bleibt stehen.
        DurchgangFehlgeschlagen
            Bei ``streng`` und nicht vollständigem Ende (auch Abbruch).
        GeraetUnklar
            Bei unklarem Gerätezustand (immer, auch bei ``streng=False``: der Durchgang ist dann
            noch nicht beendet).
        SkriptTimeout
            Bei Ablauf von ``timeout_s`` (der Durchgang läuft weiter) oder, im synchronen Modus,
            wenn nichts mehr weitergehen kann (z. B. pausierter Durchgang).
        SkriptFehler
            Wenn der Start von der Steuerung verworfen wurde.
        KeyboardInterrupt
            Bei Strg+C; der Durchgang wird vorher abgebrochen.
        """
        huelle = self._huelle
        sitzung = huelle.sitzung
        ende_s = None if timeout_s is None else huelle._uhr.monotonic() + timeout_s
        letzter: tuple[object, ...] | None = None
        still = 0
        try:
            while True:
                huelle._treibe()
                ereignisse = huelle._ziehe()
                for e in ereignisse:
                    if bei_ereignis is not None:
                        bei_ereignis(e)
                bild = sitzung.zustandsbild()
                z = bild.durchgang
                if z is DurchgangZustand.BEENDET and bild.durchgangsordner != self._ordner_vorher:
                    return self._abschluss(bild, streng)
                if z is DurchgangZustand.GERAET_UNKLAR:
                    raise GeraetUnklar(self._bericht(bild, offen=True))
                # Kein ``continue``: Zeitlimit und Takt gelten auch, solange eine gesendete
                # Politik-Antwort noch nicht verarbeitet ist (kein Busy-Spin, kein Umgehen von
                # ``timeout_s``).
                if z is DurchgangZustand.WARTET_AUF_BESTAETIGUNG:
                    self._pausenpunkt(bild, bei_pausenpunkt)
                elif z is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG:
                    self._fehler(bild, bei_fehler)
                if z is DurchgangZustand.BEREIT and len(huelle._verwerfungen) > (
                    self._verwerfungen_vorher
                ):
                    raise SkriptFehler(
                        f"Start verworfen: {huelle._verwerfungen[-1]}"
                        + (
                            ". Die Skript-Freigabe ist verbraucht (auch wenn der Geräte-Thread den "
                            "Start abgelehnt hat): für einen neuen Versuch die Ursache beheben und "
                            "messen(freigabe=...) erneut aufrufen"
                            if self._mit_freigabe
                            else ""
                        )
                    )
                if ende_s is not None and huelle._uhr.monotonic() >= ende_s:
                    raise SkriptTimeout(
                        f"Durchgang '{self.name}': nicht beendet nach {timeout_s} s "
                        f"(Zustand {z.value}); der Durchgang läuft weiter"
                    )
                if huelle._synchron:
                    signatur = (z, bild.revision, bool(ereignisse))
                    still = still + 1 if signatur == letzter else 0
                    letzter = signatur
                    if still >= _STILLSTAND_RUNDEN:
                        raise SkriptTimeout(
                            f"Durchgang '{self.name}': im Zustand {z.value} geht es synchron "
                            "nicht weiter (z. B. pausiert; fortsetzen oder abbrechen)"
                        )
                huelle._uhr.sleep(TAKT_S)
        except KeyboardInterrupt:
            huelle._abbrechen_still()
            raise

    def _pausenpunkt(self, bild: Zustandsbild, rueckruf: Callable[[Anlass], None] | None) -> None:
        sitzung = self._huelle.sitzung
        schluessel = _wartezustand(bild)
        if schluessel is None or self._antwort_ausstehend(schluessel):
            return  # Antwort schon gesendet bzw. in Verarbeitung, Steuerung ist noch nicht weiter
        anlass = _anlass_pausenpunkt(bild)
        if rueckruf is not None and self._rueckruf_bei != schluessel:
            rueckruf(anlass)
            self._rueckruf_bei = schluessel
            self._huelle._treibe()
            if (
                sitzung.zustandsbild().durchgang is not DurchgangZustand.WARTET_AUF_BESTAETIGUNG
                or self._antwort_ausstehend(schluessel)  # der Rückruf hat selbst geantwortet
            ):
                return
        if self.politik.pausenpunkt is PausenPolitik.BESTAETIGEN:
            self.bestaetige()  # merkt die Antwort (siehe oben: keine zweite für denselben Punkt)
            return
        raise EntscheidungNoetig(anlass, self)

    def _fehler(self, bild: Zustandsbild, rueckruf: Callable[[Anlass], None] | None) -> None:
        sitzung = self._huelle.sitzung
        schluessel = _wartezustand(bild)
        if schluessel is None or self._antwort_ausstehend(schluessel):
            return  # Antwort schon gesendet bzw. in Verarbeitung, Steuerung ist noch nicht weiter
        anlass = _anlass_fehler(bild)
        if rueckruf is not None and self._rueckruf_bei != schluessel:
            rueckruf(anlass)
            self._rueckruf_bei = schluessel
            self._huelle._treibe()
            if (
                sitzung.zustandsbild().durchgang is not DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
                or self._antwort_ausstehend(schluessel)  # der Rückruf hat selbst geantwortet
            ):
                return
        politik = self.politik.fehler
        if politik is FehlerPolitik.ANHALTEN:
            raise EntscheidungNoetig(anlass, self)
        if politik is FehlerPolitik.UEBERSPRINGEN:
            # Die Steuerung hat alles Überspringbare selbst übersprungen (R-019); was hier noch
            # wartet, ist ein Fehler, der immer anhält (Sicherheit).
            raise EntscheidungNoetig(anlass, self)
        if politik is FehlerPolitik.WIEDERHOLEN and anlass.eintrag_id is not None:
            bisher = self._wiederholt.get(anlass.eintrag_id, 0)
            if anlass.fehlerart is None or anlass.fehlerart in {a.value for a in IMMER_ANHALTEN}:
                # Sicherheit (A5-1): Diese Fehlerarten halten immer an; eine Skript-Wiederholung
                # darf daran nicht vorbeilaufen. Unbekannte Art: fail-closed. Abbruch statt Stehen.
                sitzung.entscheide(Fehlerentscheidung.ABBRECHEN)
            elif self._mit_freigabe and not wiederholung_erlaubt(anlass.fehlerart, bisher + 1):
                # Messen mit Freigabe (A5-2): nur überspringbare Arten (GERAET, ZEITLIMIT,
                # KEINE_DATEI) werden wiederholt, auch im Probelauf gegen den Simulator; die
                # Steuerung prüft es bei echter Messung ein zweites Mal.
                sitzung.entscheide(Fehlerentscheidung.ABBRECHEN)
            elif bisher < self.politik.max_wiederholungen:
                self._wiederholt[anlass.eintrag_id] = bisher + 1
                sitzung.entscheide(Fehlerentscheidung.WIEDERHOLEN)
            else:  # Obergrenze erreicht: abbrechen, nie endlos wiederholen
                sitzung.entscheide(Fehlerentscheidung.ABBRECHEN)
        else:  # ABBRECHEN (und WIEDERHOLEN ohne bekannte Messung: fail-closed)
            sitzung.entscheide(Fehlerentscheidung.ABBRECHEN)
        self._gesendet_bei = schluessel

    def _antwort_ausstehend(self, schluessel: tuple[str, UUID, int | None]) -> bool:
        """Prüft, ob für den Wartezustand ``schluessel`` schon eine Antwort gesendet wurde.

        ``True``: Das Bild zeigt noch denselben Wartezustand (gleiche Messung bzw. gleicher
        Pausenpunkt, gleicher Versuch): Die Steuerung (Geräte-Thread) hat den Befehl noch nicht
        verarbeitet. Ein zweiter, gleicher Befehl träfe sonst den schon weitergelaufenen oder
        beendeten Durchgang und würde dort als ``befehl_verworfen`` gemeldet.
        """
        return self._gesendet_bei == schluessel

    def _bericht(self, bild: Zustandsbild, *, offen: bool = False) -> DurchgangBericht:
        ordner = Path(bild.durchgangsordner) if bild.durchgangsordner else None
        protokolle, dateien = in_messreihenfolge(ordner) if ordner is not None else ([], [])
        zusammenfassung = dict(bild.zusammenfassung or {})
        ergebnis = None if offen else bild.ergebnis
        fehlerfrei = not (
            set(zusammenfassung) - {"fertig"}
        )  # fehler, abgebrochen, uebersprungen, wartend
        return DurchgangBericht(
            ergebnis=ergebnis,
            ordner=ordner,
            zusammenfassung=zusammenfassung,
            messprotokolle=tuple(protokolle),
            messdateien=tuple(dateien),
            bild=bild,
            # Ein Durchgang ohne eine einzige fertige Messung gilt nie als vollständig.
            vollstaendig=(
                ergebnis is DurchgangErgebnis.VOLLSTAENDIG
                and fehlerfrei
                and zusammenfassung.get("fertig", 0) >= 1
            ),
        )

    def _abschluss(self, bild: Zustandsbild, streng: bool) -> DurchgangBericht:
        bericht = self._bericht(bild)
        if streng and bericht.ergebnis is not DurchgangErgebnis.VOLLSTAENDIG:
            if bericht.ergebnis is DurchgangErgebnis.GERAET_UNKLAR:
                raise GeraetUnklar(bericht)
            raise DurchgangFehlgeschlagen(bericht)
        return bericht


def _warne_beenden(text: str) -> None:
    """Gibt eine Warnung beim Beenden sofort auf ``stderr`` aus (nie gesammelt für später)."""
    print(f"Warnung (Skript beenden): {text}", file=sys.stderr, flush=True)


class SkriptSitzung:
    """Eine Sitzung, wie sie ein Skript bedient (von :func:`oeffne` bzw. :func:`an` erzeugt).

    Als Kontextmanager benutzen: ``__enter__`` startet die Threads (wenn die Hülle sie
    besitzt) und verbindet mit dem Gerät; ``__exit__`` bricht einen laufenden Durchgang ab,
    trennt, gibt die Betriebssperre frei und beendet die Threads. Nach dem Schließen ist die Hülle
    nicht wiederverwendbar (erneutes ``with`` wirft :class:`SkriptFehler`).

    .. warning::
       ``sitzung`` (``s.sitzung``) ist **kein unterstützter Zugriff** für Skripte, sondern nur für
       Tests und die Hülle selbst. Wer ihn benutzt, umgeht :class:`MessenGesperrt`, die Prüfungen
       der Hülle und die Kennzeichnung ``quelle``/``skript`` im Protokoll. **Messen gegen die echte
       PSV braucht die Skript-Freigabe**; wer ``s.sitzung`` benutzt, muss sie der Sitzung selbst
       erteilen (R-081, ADR-042). Für ``.set`` laden gibt es :meth:`lade_set_datei`; ein direkter
       Aufruf von ``s.sitzung.lade_set_datei`` umgeht dessen Prüfungen und den Betriebsartwechsel.

    Parameters
    ----------
    sitzung : Sitzung
        Die umhüllte Sitzung.
    besitzt_threads : bool
        ``True``: Die Hülle startet und beendet Geräte- und Wächter-Thread.
    synchron : bool
        ``True``: keine Threads; :meth:`Durchgang.warte` treibt die Sitzung selbst voran.
    uhr : Uhr
        Zeitquelle für Warten und Zeitlimits der Hülle (dieselbe wie die der Sitzung).
    skript : mapping or None
        Angaben zum Skript für das Messprotokoll (:func:`ermittle_skript`).
    echtes_geraet : bool
        ``True``, wenn das Gerät eine echte PSV sein kann (dann braucht Messen eine Freigabe).
    """

    def __init__(
        self,
        sitzung: Sitzung,
        *,
        besitzt_threads: bool,
        synchron: bool,
        uhr: Uhr,
        skript: Mapping[str, object] | None,
        echtes_geraet: bool,
    ) -> None:
        self.sitzung = sitzung
        self._besitzt_threads = besitzt_threads
        self._synchron = synchron
        self._uhr = uhr
        self._skript = dict(skript) if skript is not None else None
        self._echtes_geraet = echtes_geraet
        self._verwerfungen: list[str] = []
        self._offen = False
        self._ereignisse_log: list[SitzungsEreignis] = []
        self._vorgezogen: list[SitzungsEreignis] = []  # gezählt, noch nicht an ``warte`` geliefert
        self._geschlossen = False
        self._wartehinweis = False  # Hinweis vor dem langen Warten beim Beenden schon gezeigt
        self._zustandswechsel = 0  # gezählte ``durchgang_zustand``-Ereignisse (Diagnose)
        sitzung.aktiviere_skriptbetrieb()  # ab jetzt braucht MESSEN die Skript-Freigabe (R-081)

    @property
    def parameter(self) -> Parameterkatalog:
        """Katalog der änderbaren Parameter (:data:`ldv_automation.domaene.parameter.KATALOG`)."""
        return KATALOG

    # --- Lebenszyklus -------------------------------------------------------------------------

    def __enter__(self) -> SkriptSitzung:
        if self._geschlossen:
            raise SkriptFehler(
                "Diese Sitzung ist geschlossen und nicht wiederverwendbar; "
                "mit oeffne(...) eine neue öffnen"
            )
        if self._besitzt_threads:
            self.sitzung.starte_threads()
        try:
            self._treibe()
            self._verbinde()
        except BaseException:
            self._aufraeumen()
            raise
        self._offen = True
        return self

    def __exit__(
        self,
        exc_typ: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._aufraeumen()

    def _verbinde(self) -> None:
        try:
            self.sitzung.verbinde()
        except _sperre.SperreBelegt as fehler:
            raise GeraetBelegt(fehler.stand) from fehler
        self._warte_bis(lambda b: b.verbunden, was="Verbinden", timeout_s=VERBINDEN_TIMEOUT_S)

    def _aufraeumen(self) -> None:
        """Bricht ab, trennt, gibt die Sperre frei, beendet die Threads (idempotent).

        Jede Warnung erscheint sofort, und die über den Generator auf jedem Austrittsweg: Ein
        weiteres Strg+C beendet nur das jeweilige Warten, die übrigen Schritte laufen trotzdem.
        """
        if self._geschlossen:
            return
        self._geschlossen = True
        beginn_s = self._uhr.monotonic()
        try:
            try:
                self._beende_geraetebetrieb()
            finally:
                if self._besitzt_threads:
                    self._beende_threads(beginn_s)
        finally:
            if self.sitzung.steuerung.generator_unbestaetigt:
                _warne_beenden(
                    "Der Generator ist nicht als aus bestätigt: Der Generator gibt möglicherweise "
                    "noch aus. PSV am Gerät prüfen und den Generator dort abschalten."
                )
            # Zuletzt und höchstens ``frist_s`` lang: Die Sperre ist schon frei, die Threads sind
            # beendet; Nachrichten des Abbruchs sollen noch hinausgehen (R-025).
            rest = self.sitzung.schliesse_benachrichtigung()
            if rest:
                _warne_beenden(
                    f"Benachrichtigung: {rest} Nachricht(en) nicht mehr bearbeitet "
                    "(Frist beim Beenden überschritten)."
                )

    def _beende_geraetebetrieb(self) -> None:
        """Stoppt die Probe, bricht ab und trennt; danach Betriebssperre freigeben oder warnen."""
        sitzung = self.sitzung
        sauber = False  # nur wenn Abbrechen und Trennen gelungen sind, wird die Sperre freigegeben
        try:
            bild = sitzung.zustandsbild()
            if bild.probe_aktiv:
                # Zuerst die Probe: Der Stoppweg läuft im Geräte-Thread (auch bei Strg+C im
                # Hauptthread) und bestätigt den Generator als aus, bevor getrennt wird.
                self._stoppe_probe_beim_beenden()
                bild = sitzung.zustandsbild()
            if bild.durchgang in _ABBRECHBAR:
                with contextlib.suppress(ValueError):
                    sitzung.brich_ab()
            # Auch ein schon laufender Abbruch (ABBRUCH_LAEUFT, z. B. durch die Politik ABBRECHEN
            # oder ``brich_ab()``) wird abgewartet; Trennen wäre davor verworfen. Ein zweiter
            # 'abbrechen'-Befehl, der einen schon beendeten Durchgang trifft, ist unschädlich.
            if bild.durchgang in (*_ABBRECHBAR, DurchgangZustand.ABBRUCH_LAEUFT):
                self._warte_bis(
                    lambda b: b.durchgang not in (*_ABBRECHBAR, DurchgangZustand.ABBRUCH_LAEUFT),
                    was="Abbrechen",
                    timeout_s=self._aufraeum_frist_s,
                    verworfen=(),
                )
            bild = sitzung.zustandsbild()
            if bild.verbunden or bild.durchgang is DurchgangZustand.GERAET_UNKLAR:
                sitzung.trenne()
                # Nur eigene Fehler zählen: ältere Verwerfungen anderer Befehle sind nicht schuld.
                self._warte_bis(
                    lambda b: not b.verbunden,
                    was="Trennen",
                    timeout_s=AUFRAEUMEN_TIMEOUT_S,
                    verworfen=("trennen",),
                    fehler_praefix="Trennen",
                )
            sauber = True
        except (SkriptFehler, ValueError) as fehler:
            _warne_beenden(str(fehler))
        finally:
            if not sauber:
                _warne_beenden(
                    "Beenden unvollständig (Gerät evtl. noch verbunden oder beschäftigt): Die "
                    "Betriebssperre bleibt gesetzt und gilt nach dem Prozessende als verwaist. "
                    f"PSV am Gerät prüfen, dann '{_sperre.AUFHEBEN_BEFEHL}' ausführen."
                )
            elif not sitzung.gib_sperre_frei():
                _warne_beenden(
                    "Gerätezustand unklar: Die Betriebssperre bleibt gesetzt und gilt danach als "
                    "verwaist. PSV am Gerät prüfen, dann "
                    f"'{_sperre.AUFHEBEN_BEFEHL}' ausführen."
                )

    def _beende_threads(self, beginn_s: float) -> None:
        """Beendet die Threads; wartet länger, solange der Generator nicht als aus bestätigt ist."""
        beendet = False
        try:
            beendet = self.sitzung.beende_threads()
            if not beendet and self.sitzung.steuerung.generator_unbestaetigt:
                # Der Nachlauf läuft noch oder beginnt mit dem Ende des Geräte-Threads: warten
                rest_s = beginn_s + self._aufraeum_frist_s() - self._uhr.monotonic()
                mindest_s = THREAD_ENDE_TIMEOUT_S + self.sitzung.steuerung.nachlauf_frist_s()
                beendet = self.sitzung.beende_threads(max(rest_s, mindest_s))
        finally:
            if not beendet:
                _warne_beenden("Geräte- oder Wächter-Thread endete nicht rechtzeitig.")

    def _aufraeum_frist_s(self) -> float:
        """Frist beim Beenden in s für den jetzigen Stand; zeigt einmal den Hinweis zum Warten."""
        steuerung = self.sitzung.steuerung
        frist_s = AUFRAEUMEN_TIMEOUT_S + steuerung.abbruch_frist_s()
        if steuerung.generator_unbestaetigt and not self._wartehinweis:
            self._wartehinweis = True
            print(
                f"Hinweis (Skript beenden): Warte bis zu {frist_s:g} s, bis der Generator als aus "
                "bestätigt ist. Nicht mit Strg+C abkürzen: Endet das Skript vorher, gibt der "
                "Generator möglicherweise weiter aus.",
                file=sys.stderr,
                flush=True,
            )
        return frist_s

    def _stoppe_probe_beim_beenden(self) -> None:
        """Stoppt eine aktive Probe vor dem Trennen; bleibt der Generator unbestätigt, Fehler."""
        nummer = self.sitzung.probe_stopp()
        bild = self._warte_bis(
            lambda b: b.probe_befehle_fertig >= nummer,
            was="Probe-Anregung stoppen",
            timeout_s=self._aufraeum_frist_s,
            verworfen=(),
        )
        if bild.probe_aktiv:
            raise SkriptFehler(
                f"Probe-Anregung nicht gestoppt ({bild.probe.phase}): {bild.probe.meldung}"
            )

    # --- Hilfen zum Takten und Warten ---------------------------------------------------------

    def _treibe(self) -> None:
        """Treibt im synchronen Modus die Sitzung bis zur Ruhe voran; sonst nichts."""
        if self._synchron:
            self.sitzung.verarbeite()

    def _ziehe_vor(self) -> None:
        """Holt anstehende Ereignisse und zählt sie, ohne sie dem Aufrufer von ``warte`` zu nehmen.

        Sie liegen in ``_vorgezogen``; das nächste :meth:`_ziehe` liefert sie zuerst (also auch an
        ``bei_ereignis``). So bleibt der Zählerstand ``_zustandswechsel`` aktuell, wenn das Skript
        außerhalb von ``warte`` antwortet.
        """
        ereignisse = self.sitzung.hole_ereignisse()
        for e in ereignisse:
            if e.art == "befehl_verworfen":
                self._verwerfungen.append(e.text)
            elif e.art == "durchgang_zustand":
                self._zustandswechsel += 1
        self._ereignisse_log.extend(ereignisse)
        del self._ereignisse_log[:-200]  # nur die letzten für Fehlermeldungen
        self._vorgezogen.extend(ereignisse)

    def _ziehe(self) -> list[SitzungsEreignis]:
        """Holt die Ereignisse (einziger Verbraucher) und merkt Verwerfungen und Fehler."""
        self._ziehe_vor()
        ereignisse = self._vorgezogen
        self._vorgezogen = []
        return ereignisse

    def _warte_bis(
        self,
        bedingung: Callable[[Zustandsbild], bool],
        *,
        was: str,
        timeout_s: float | Callable[[], float],
        verworfen: tuple[str, ...] | None = None,
        fehler_praefix: str | None = None,
    ) -> Zustandsbild:
        """Wartet auf ``bedingung``; ``fehler`` und verworfene Befehle brechen mit Grund ab.

        ``verworfen``: ``None`` zählt jeden verworfenen Befehl, sonst nur die genannten Befehle
        (``daten["befehl"]``); andere stammen von früheren Befehlen und sagen nichts über dieses
        Warten. ``fehler_praefix``: ``fehler``-Ereignisse, deren Text so beginnt, lassen das Warten
        auch dann scheitern, wenn die Bedingung erfüllt ist (z. B. „Trennen fehlgeschlagen“: die
        Steuerung setzt die Verbindung trotzdem zurück; keine stille Freigabe der Sperre).
        ``timeout_s`` als Funktion wird laufend neu gefragt; es gilt der größte Wert (beginnt die
        Anregung erst während des Wartens, wächst die Frist; sie schrumpft nie).
        """
        beginn_s = self._uhr.monotonic()
        frist_s = 0.0
        fehlertexte: list[str] = []
        while True:
            self._treibe()
            for e in self._ziehe():
                if e.art == "fehler" or (
                    e.art == "befehl_verworfen"
                    and (verworfen is None or e.daten.get("befehl") in verworfen)
                ):
                    fehlertexte.append(e.text)
            bild = self.sitzung.zustandsbild()
            if bedingung(bild):
                if fehler_praefix is not None:
                    # Ereignisse entstehen vor dem Zustandswechsel: nach dem Lesen des Bildes
                    # noch einmal ziehen, damit ein eben gemeldeter Fehler nicht übersehen wird.
                    for e in self._ziehe():
                        if e.art == "fehler" and e.text.startswith(fehler_praefix):
                            fehlertexte.append(e.text)
                    if fehlertexte:
                        raise SkriptFehler(f"{was} fehlgeschlagen: {'; '.join(fehlertexte)}")
                return bild
            if fehlertexte or self._synchron:
                grund = "; ".join(fehlertexte) or "keine weitere Verarbeitung möglich"
                raise SkriptFehler(f"{was} fehlgeschlagen: {grund}")
            frist_s = max(frist_s, timeout_s() if callable(timeout_s) else timeout_s)
            if self._uhr.monotonic() >= beginn_s + frist_s:
                raise SkriptTimeout(f"{was}: nach {frist_s:g} s nicht erreicht")
            self._uhr.sleep(TAKT_S)

    def _abbrechen_still(self) -> None:
        """Bei Strg+C: Durchgang abbrechen, ohne eine weitere Ausnahme zu erzeugen."""
        with contextlib.suppress(ValueError):
            self.sitzung.brich_ab()

    # --- Einstellungen am Gerät (R-090) -------------------------------------------------------

    @property
    def einstellungskatalog(self) -> Einstellungskatalog:
        """Katalog aller PSV-Einstellungen mit Reiter, Einheit, Schreibbarkeit und Grenzen."""
        return EINSTELLUNGSKATALOG

    def setze_einstellungen(
        self,
        werte: Mapping[str, object] | None = None,
        /,
        *,
        streng: bool = True,
        **schluesselwoerter: object,
    ) -> EinstellungsErgebnis:
        """Setzt PSV-Einstellungen, liest sie zurück und vergleicht Soll und Ist (R-090).

        Nur Modus FFT, nur wenn kein Durchgang läuft und das Gerät **gestoppt** ist; sonst wird
        nichts geschrieben. Anzeigefelder (z. B. ``fft.aufloesung_hz``, Fensterparameter) und
        Generatorfelder sind nicht setzbar. Schlüssel stehen im Katalog
        (:attr:`einstellungskatalog`); als Schlüsselwort steht ``__`` für ``.``
        (``fft__linien=800``, ``kanal__1__aktiv=False``), oder man übergibt ein Wörterbuch.

        Parameters
        ----------
        werte : mapping, optional
            Schlüssel → Sollwert (Enums als Name, ``bool`` als ``bool``).
        streng : bool
            ``True`` (Standard): Ist ≠ Soll, Teilzustand, Fehler oder Ablehnung werfen
            :class:`EinstellungenFehlgeschlagen`. ``False``: das Ergebnis wird immer
            zurückgegeben, der Aufrufer prüft ``ergebnis.status``.
        **schluesselwoerter
            Weitere Sollwerte.

        Returns
        -------
        EinstellungsErgebnis
            Soll, Ist und Status je Feld, still geänderte Felder, Gesamtstand.

        Raises
        ------
        ValueError
            Ohne Werte, bei doppeltem Schlüssel, bei laufendem Durchgang oder ohne Verbindung.
        EinstellungenFehlgeschlagen
            Bei ``streng`` und Status ungleich ``gesetzt`` (mit dem Ergebnis).
        SkriptTimeout
            Wenn das Gerät nicht in :data:`EINSTELLUNGEN_TIMEOUT_S` antwortet. Der Befehl kann dann
            noch in der Warteschlange stehen und später schreiben (Katalogprüfung, GESTOPPT-Pflicht
            und Richtlinie gelten weiter). Zustand danach mit ``sitzung.einstellungs_ergebnis()``
            bzw. durch Rücklesen prüfen, nicht blind erneut senden.
        """
        soll: dict[str, object] = dict(werte) if werte is not None else {}
        for k, v in schluesselwoerter.items():
            schluessel = k.replace("__", ".")
            if schluessel in soll:
                raise ValueError(f"setze_einstellungen: Schlüssel '{schluessel}' doppelt")
            soll[schluessel] = v
        if not soll:
            raise ValueError("setze_einstellungen: keine Werte angegeben")
        nummer = self.sitzung.setze_geraete_einstellungen(soll)

        def fertig(_bild: Zustandsbild) -> bool:
            ergebnis = self.sitzung.einstellungs_ergebnis()
            return ergebnis is not None and ergebnis.anfrage >= nummer

        self._warte_bis(fertig, was="Einstellungen setzen", timeout_s=EINSTELLUNGEN_TIMEOUT_S)
        ergebnis = self.sitzung.einstellungs_ergebnis()
        if ergebnis is None:  # nicht erreichbar: ``fertig`` war wahr
            raise SkriptFehler("Einstellungen setzen: kein Ergebnis")
        if streng and not ergebnis.ok:
            raise EinstellungenFehlgeschlagen(ergebnis)
        return ergebnis

    # --- Einstellungsdatei (.set) laden und anzeigen (R-090, ADR-053) -------------------------

    def lade_set_datei(self, pfad: str | Path, *, streng: bool = True) -> SetLadeErgebnis:
        """Lädt eine ``.set`` über das Gerät (PSV) und gibt den danach gelesenen Stand zurück.

        PSV übernimmt die Einstellungen (``Settings.Load`` mit der freigegebenen Maske); die
        Parameter werden danach per COM zurückgelesen, nicht aus der Datei geraten. Der Aufruf
        gibt nichts selbst aus: ``print(r.text())`` zeigt die Kurzfassung, ``r.text(voll=True)``
        alle gelesenen Felder. Die Lademaske **ersetzt Messpunkte und 3D-Abgleich** in PSV.

        **Betriebsart (ADR-053):** Laden braucht Schreibzugriff (ab ``TROCKENLAUF``). In
        ``NUR_LESEN`` wechselt der Aufruf selbst nach ``TROCKENLAUF`` (derselbe Weg wie
        :meth:`trockenlauf`, die Betriebssperre bleibt gehalten) und die Sitzung **bleibt danach
        in TROCKENLAUF**; ``gewechselt`` und ``text()`` nennen das. In ``SIMULATOR``,
        ``TROCKENLAUF`` und ``MESSEN`` gibt es keinen Wechsel, nie einen nach ``MESSEN``. Vor dem
        Wechsel gilt: kein Durchgang, keine Probe-Anregung, Gerätezustand nicht unklar und **bekannt
        ``GESTOPPT``** (der Stand vom Verbinden; ein unbekannter Zustand wird verweigert,
        fail-closed); sonst bleibt die Betriebsart unverändert. Scheitert der Wechsel, wird die
        ursprüngliche Betriebsart wiederhergestellt; gelingt auch das nicht, nennt die Meldung den
        tatsächlichen Zustand (``gewechselt`` kann dann ``True`` sein, ``ok`` ist ``False``).

        **Warnung (ADR-036):** Jeder spätere Betriebsartwechsel (z. B. ``messen()`` nach dem
        Laden in ``TROCKENLAUF``) löscht in der Sitzung den Merker „zuletzt geladene .set“. PSV
        behält den geladenen Stand, das Messprotokoll einer Messung ohne eigene ``.set`` trägt
        dann aber keinen Hinweis darauf.

        Ein aktiver oder unlesbarer Generator in der Datei ist nur eine Warnung (S-33); der Aufruf
        schaltet nichts ein oder aus. **Am Gerät nicht bestätigt** (Wechsel, ``Settings.Load``,
        Dauer, Generatorzustand nach dem Laden).

        Parameters
        ----------
        pfad : str or pathlib.Path
            Einstellungsdatei (``.set``); relative Pfade werden zu absoluten aufgelöst.
        streng : bool
            ``True`` (Standard): ``ok = False`` wirft :class:`SetLadenFehlgeschlagen`. ``False``:
            ``ok = False`` wird als Ergebnis zurückgegeben, der Aufrufer prüft ``ergebnis.ok``.
            Ausgenommen bleiben die unten genannten Ausnahmen (``ValueError`` vor dem Wechsel,
            ``SkriptTimeout`` und ``SkriptFehler`` beim Warten): sie gelten auch bei
            ``streng=False``.

        Returns
        -------
        SetLadeErgebnis
            Stand nach dem Laden, Betriebsart vorher und nachher, Hinweise.

        Raises
        ------
        ValueError
            Bei leerem Pfad, Endung ungleich ``.set``, fehlender Datei, laufendem Durchgang,
            aktiver Probe, unklarem Gerätezustand oder ohne Verbindung (kein Wechsel, nichts am
            Gerät).
        SetLadenFehlgeschlagen
            Bei ``streng`` und ``ok = False`` (mit dem Ergebnis).
        SkriptFehler
            Wenn der Geräte-Thread beim Warten einen Fehler meldet oder den Befehl verwirft (auch
            bei ``streng=False``; ein vorher erfolgter Wechsel nach ``TROCKENLAUF`` bleibt
            bestehen, die Sitzung steht dann weiter dort; Stand mit
            ``s.sitzung.einstellungs_lesung()`` prüfen).
        SkriptTimeout
            Wenn das Gerät nicht in :data:`SET_LADEN_TIMEOUT_S` antwortet. Der Befehl kann dann
            noch laufen; den Stand mit ``s.sitzung.einstellungs_lesung()`` prüfen, nicht blind
            wiederholen.
        """
        sitzung = self.sitzung
        text = str(pfad)
        if not text.strip() or text.strip() == ".":
            raise ValueError(".set laden: kein Pfad angegeben")
        if not text.lower().endswith(".set"):
            raise ValueError(f".set laden: Endung .set erwartet: {text}")
        datei = Path(text).expanduser().resolve()
        if not datei.is_file():
            raise ValueError(f".set laden: Datei existiert nicht: {datei}")
        bild = sitzung.zustandsbild()
        if bild.durchgang is DurchgangZustand.GERAET_UNKLAR:
            raise ValueError(".set laden: Gerätezustand unklar; PSV am Gerät prüfen")
        if bild.durchgang not in (DurchgangZustand.BEREIT, DurchgangZustand.BEENDET):
            raise ValueError(f".set laden ist im Zustand {bild.durchgang.value} nicht möglich")
        if not bild.verbunden:
            raise ValueError(".set laden: nicht mit dem Gerät verbunden")
        vorher = sitzung.betriebsart
        pfad_text = str(datei)
        try:
            sha: str | None = sha256_datei(datei)
        except OSError:
            sha = None
        if vorher is Betriebsart.NUR_LESEN:
            if bild.probe_aktiv:
                raise ValueError(".set laden: Probe-Anregung aktiv; erst stoppen (kein Wechsel)")
            # Nur der Wert des Zustands (Importregel: kein Import aus geraet.schnittstelle)
            zustand = bild.verbindung.zustand if bild.verbindung is not None else None
            if zustand is None or zustand.value != _ZUSTAND_GESTOPPT:
                grund = (
                    "Gerätezustand nicht bekannt"
                    if zustand is None
                    else f"Gerät nicht gestoppt ({zustand.value}, Stand beim Verbinden)"
                )
                return self._set_ergebnis(
                    streng,
                    baue_set_ladeergebnis(
                        pfad=pfad_text,
                        sha256=sha,
                        lesung=None,
                        stand=None,
                        vorher=vorher,
                        nachher=vorher,
                        meldung=f"{grund}: kein Betriebsartwechsel, nichts geladen",
                    ),
                )
            fehler_wechsel = self._wechsle_fuer_laden(vorher)
            if fehler_wechsel is not None:
                return self._set_ergebnis(
                    streng,
                    baue_set_ladeergebnis(
                        pfad=pfad_text,
                        sha256=sha,
                        lesung=None,
                        stand=None,
                        vorher=vorher,
                        nachher=sitzung.betriebsart,
                        meldung=fehler_wechsel,
                    ),
                )
        try:
            nummer = sitzung.lade_set_datei(datei)
        except ValueError as fehler:
            if sitzung.betriebsart is vorher:  # nichts verändert: wie bisher werfen
                raise
            return self._set_ergebnis(  # Betriebsart schon gewechselt: laut berichten
                streng,
                baue_set_ladeergebnis(
                    pfad=pfad_text,
                    sha256=sha,
                    lesung=None,
                    stand=None,
                    vorher=vorher,
                    nachher=sitzung.betriebsart,
                    meldung=f"Laden nach dem Wechsel abgelehnt: {fehler}; nichts geladen",
                ),
            )

        def fertig(_bild: Zustandsbild) -> bool:
            lesung = sitzung.einstellungs_lesung()
            return lesung is not None and lesung.anfrage >= nummer

        try:
            self._warte_bis(fertig, was=".set laden", timeout_s=SET_LADEN_TIMEOUT_S)
        except SkriptTimeout as fehler:
            raise SkriptTimeout(
                f"{fehler}; der Befehl kann noch laufen: Stand mit "
                "s.sitzung.einstellungs_lesung() prüfen, nicht blind wiederholen"
            ) from fehler
        lesung = sitzung.einstellungs_lesung()
        if lesung is None:  # nicht erreichbar: ``fertig`` war wahr
            raise SkriptFehler(".set laden: keine Lesung")
        ergebnis = baue_set_ladeergebnis(
            pfad=pfad_text,
            sha256=sha,
            lesung=lesung,
            stand=sitzung.zustandsbild().geraete_stand,
            vorher=vorher,
            nachher=sitzung.betriebsart,
        )
        return self._set_ergebnis(streng, ergebnis)

    @staticmethod
    def _set_ergebnis(streng: bool, ergebnis: SetLadeErgebnis) -> SetLadeErgebnis:
        """Gibt das Ergebnis zurück oder wirft bei ``streng`` und ``ok = False``."""
        if streng and not ergebnis.ok:
            raise SetLadenFehlgeschlagen(ergebnis)
        return ergebnis

    def _wechsle_fuer_laden(self, vorher: Betriebsart) -> str | None:
        """Wechselt nach ``TROCKENLAUF`` (Betriebssperre gehalten); bei Fehler Rückfall.

        Returns
        -------
        str or None
            ``None``, wenn die Sitzung in ``TROCKENLAUF`` verbunden ist; sonst der Klartext des
            Scheiterns samt tatsächlichem Zustand nach dem Rückfall.
        """
        sitzung = self.sitzung
        try:
            self._stelle_betriebsart(Betriebsart.TROCKENLAUF)
            return None
        except (SkriptFehler, ValueError) as fehler:
            grund = f"Betriebsartwechsel {vorher.name} nach TROCKENLAUF fehlgeschlagen ({fehler})"
        try:
            self._stelle_wieder_her(vorher)
        except (SkriptFehler, ValueError) as fehler:
            verbunden = "verbunden" if sitzung.zustandsbild().verbunden else "nicht verbunden"
            return (
                f"{grund}; Wiederherstellung fehlgeschlagen ({fehler}); Sitzung in Betriebsart "
                f"{sitzung.betriebsart.name}, Gerät {verbunden}, nichts geladen"
            )
        return f"{grund}; Betriebsart {vorher.name} wiederhergestellt, nichts geladen"

    def _stelle_wieder_her(self, ziel: Betriebsart) -> None:
        """Stellt Betriebsart und Verbindung nach einem gescheiterten Wechsel wieder her.

        Ohne Verbindung wird das Gerät neu erzeugt (auch bei gleicher Betriebsart: ein gescheiterter
        Tausch lässt die Sitzung ohne Gerät), die Betriebssperre bleibt dabei gehalten.
        """
        sitzung = self.sitzung
        try:
            with sitzung.sperre_gehalten():
                if sitzung.zustandsbild().verbunden and sitzung.betriebsart is ziel:
                    return
                sitzung.setze_betriebsart(ziel)
                self._warte_bis(
                    lambda b: b.betriebsart is ziel,
                    was=f"Betriebsart {ziel.value}",
                    timeout_s=VERBINDEN_TIMEOUT_S,
                )
                self._verbinde()
        except _sperre.SperreBelegt as fehler:
            raise GeraetBelegt(fehler.stand) from fehler

    # --- Probe-Anregung (R-092, PL-090 M9) ----------------------------------------------------

    def waehle_messpunkt(self, nummer: int | None) -> None:
        """Wählt den Messpunkt der Probe (1-basiert; nur die Auswahl der Software).

        Die Software schreibt den Messpunkt nicht ins Gerät und schaltet keinen Laser: Punkt und
        Laser stellt der Nutzer in PSV selbst ein; die Angabe steht im Protokoll der Probe.

        Raises
        ------
        ValueError
            Bei laufender Probe, unklarem Gerät, unbekannter Punktzahl oder einer Nummer außerhalb
            ``1 ... Anzahl``.
        """
        self._treibe()
        self.sitzung.setze_probe_messpunkt(nummer)

    def probe_moeglich(self) -> ProbeMoeglich:
        """Ausgrau-Bedingungen der Probe (``moeglich`` und alle Gründe), ohne Geräteaufruf."""
        self._treibe()
        return self.sitzung.probe_moeglich()

    @property
    def probe_status(self) -> ProbeStatus:
        """Aktueller Status der Probe (Phase, Aussteuerung live, Stoppergebnis)."""
        self._treibe()
        return self.sitzung.probe_status()

    def probe_start(
        self,
        amplitude_v: float,
        *,
        amplitude_max_v: float,
        offset_v: float = 0.0,
        signalform: str | None = None,
        einschwingzeit_s: float | None = None,
        von_hz: float | None = None,
        bis_hz: float | None = None,
        timeout_s: float = PROBE_TIMEOUT_S,
    ) -> ProbeStatus:
        """Startet die Probe-Anregung (Generator an, ``Start(Continuous)``) und wartet darauf.

        Läuft ausschließlich durch die Zustandsmaschine der Anregung (ADR-035). **Ohne gültige
        Amplitudengrenze** ``amplitude_max_v``, ohne angegebenen Messpunkt, ohne Betriebssperre,
        ohne gesetzte Einstellungen oder bei laufendem Durchgang bleibt sie gesperrt: Es geschieht
        nichts am Gerät. Laser und Messpunkt setzt die Software nie: Beides vorher in PSV selbst
        einstellen. Danach ist die Probe aktiv, bis :meth:`probe_stopp` (bzw. das Ende des
        ``with``-Blocks von :meth:`probe`) sie beendet; :meth:`setze_einstellungen` und Durchgänge
        sind währenddessen nicht möglich.

        Parameters
        ----------
        amplitude_v : float
            Eingestellte Spannung in V (Spitze), > 0 und mit ``|offset_v|`` höchstens die Grenze.
        amplitude_max_v : float
            Amplitudengrenze in V: **Pflicht, kein Standardwert**, > 0 und höchstens 10 V. Ist
            ``generator_amplitude_max_v`` in der Konfiguration kleiner, gilt der kleinere Wert.
        offset_v : float
            Offset in V.
        signalform, einschwingzeit_s, von_hz, bis_hz
            Optionale Generatorparameter (siehe
            :class:`~ldv_automation.ablauf.anregung.AnregungsAuftrag`).
        timeout_s : float
            Wartezeit der Hülle (unbelegte Annahme). Bei Ablauf wird ein Stopp angestoßen.

        Returns
        -------
        ProbeStatus
            Phase ``ausgabe`` mit dem zurückgelesenen Zustand beim Start.

        Raises
        ------
        ProbeGesperrt
            Eine Sperre greift; am Gerät wurde nichts verändert.
        ProbeFehlgeschlagen
            Rücklesen weicht ab, Start ohne Wirkung oder Stoppweg unvollständig (PSV prüfen).
        SkriptTimeout
            Das Gerät antwortet nicht in ``timeout_s``; der Stopp ist angestoßen.
        """
        auftrag = AnregungsAuftrag(
            amplitude_v=amplitude_v,
            offset_v=offset_v,
            signalform=signalform,
            einschwingzeit_s=einschwingzeit_s,
            von_hz=von_hz,
            bis_hz=bis_hz,
        )
        nummer = self.sitzung.probe_start(auftrag, amplitude_max_v=amplitude_max_v)
        try:
            bild = self._warte_bis(
                lambda b: b.probe_befehle_fertig >= nummer,
                was="Probe-Anregung starten",
                timeout_s=timeout_s,
                verworfen=(),
            )
        except BaseException:
            # Timeout oder Strg+C beim Warten: der Stopp steht hinter dem Start in der Befehls-
            # schlange des Geräte-Threads und läuft dort unabhängig vom Hauptthread.
            self._stoppe_probe_still()
            raise
        status = bild.probe
        if status.phase == PHASE_GESPERRT:
            raise ProbeGesperrt(status.code or "unbekannt", status.meldung or "", status)
        if status.phase != PHASE_AUSGABE:  # fehler oder unklar
            raise ProbeFehlgeschlagen(
                f"Probe-Anregung nicht gestartet ({status.phase}): {status.meldung}"
                + (
                    " Generator nicht als aus bestätigt: PSV am Gerät prüfen."
                    if bild.probe_aktiv
                    else ""
                ),
                status,
            )
        return status

    def probe_stopp(self, *, timeout_s: float = PROBE_TIMEOUT_S) -> ProbeStatus:
        """Stoppt die Probe-Anregung: ``Stop``, ``GeneratorsOn = False``, Rücklesen (idempotent).

        Ohne aktive Probe geschieht nichts am Gerät (eine fremde Ausgabe wird nie angefasst).

        Returns
        -------
        ProbeStatus
            Phase ``beendet`` mit dem Ergebnis des Stoppwegs (``status.stopp``).

        Raises
        ------
        ProbeFehlgeschlagen
            Der Generator ist nicht als aus bestätigt (Alarm, Fenster bleibt offen; weiter mit
            :meth:`probe_stopp` oder PSV am Gerät prüfen).
        SkriptTimeout
            Das Gerät antwortet nicht in ``timeout_s`` (der Stopp läuft im Geräte-Thread weiter).
        """
        nummer = self.sitzung.probe_stopp()
        bild = self._warte_bis(
            lambda b: b.probe_befehle_fertig >= nummer,
            was="Probe-Anregung stoppen",
            timeout_s=timeout_s,
            verworfen=(),
        )
        status = bild.probe
        if bild.probe_aktiv or status.phase in (PHASE_FEHLER, PHASE_UNKLAR):
            raise ProbeFehlgeschlagen(
                f"Probe-Anregung nicht sicher gestoppt ({status.phase}): {status.meldung}. "
                "Der Generator gibt möglicherweise noch aus: PSV am Gerät prüfen.",
                status,
            )
        return status

    def _stoppe_probe_still(self) -> None:
        """Stößt den Stopp an, ohne zu warten oder zu werfen (Fehlerpfade)."""
        with contextlib.suppress(Exception):
            self.sitzung.probe_stopp()

    @contextlib.contextmanager
    def probe(
        self,
        amplitude_v: float,
        *,
        amplitude_max_v: float,
        offset_v: float = 0.0,
        signalform: str | None = None,
        einschwingzeit_s: float | None = None,
        von_hz: float | None = None,
        bis_hz: float | None = None,
        timeout_s: float = PROBE_TIMEOUT_S,
    ) -> Iterator[ProbeStatus]:
        """Probe-Anregung für die Dauer eines ``with``-Blocks; jeder Austritt stoppt sie.

        Parameter wie bei :meth:`probe_start` (``amplitude_max_v`` ist Pflicht).
        Normalende, Ausnahme und Strg+C führen durch :meth:`probe_stopp`. Scheitert der Stopp
        bei einer Ausnahme, bleibt die ursprüngliche Ausnahme erhalten (mit Notiz und Warnung
        auf stderr); beim Normalende wirft :class:`ProbeFehlgeschlagen`.

        **Strg+C:** ``KeyboardInterrupt`` trifft nur den Hauptthread, in dem das Skript läuft.
        Der Stoppweg läuft im Geräte-Thread und wird vom Skript nur angestoßen; ein zweites
        Strg+C beendet das Warten, nicht den Stoppweg. Stirbt der Prozess vorher (Daemon-Thread),
        kann der Generator weiter ausgeben (O15 V7 Frage 6): PSV am Gerät prüfen.
        """
        status = self.probe_start(
            amplitude_v,
            amplitude_max_v=amplitude_max_v,
            offset_v=offset_v,
            signalform=signalform,
            einschwingzeit_s=einschwingzeit_s,
            von_hz=von_hz,
            bis_hz=bis_hz,
            timeout_s=timeout_s,
        )
        try:
            yield status
        except BaseException as fehler:
            try:
                self.probe_stopp(timeout_s=timeout_s)
            except BaseException as stopp_fehler:  # auch ein zweites Strg+C; nie maskieren
                notiz = (
                    f"Probe-Anregung stoppen: {type(stopp_fehler).__name__}: {stopp_fehler}; "
                    "PSV am Gerät prüfen, ob der Generator noch ausgibt"
                )
                fehler.add_note(notiz)
                print(f"Warnung (Probe-Anregung): {notiz}", file=sys.stderr)
            raise
        else:
            self.probe_stopp(timeout_s=timeout_s)

    # --- Warteschlange ------------------------------------------------------------------------

    def _id_von(self, ziel: Ziel) -> UUID:
        if isinstance(ziel, EintragRef):
            return ziel.id
        if isinstance(ziel, UUID):
            return ziel
        if isinstance(ziel, str):
            treffer = [
                e
                for e in self.sitzung.warteschlange.eintraege()
                if isinstance(e, Messung) and e.name == ziel
            ]
            if not treffer:
                raise KeyError(f"Keine Messung mit dem Namen {ziel!r}")
            if len(treffer) > 1:
                raise SkriptFehler(
                    f"Name {ziel!r} ist mehrdeutig ({len(treffer)} Messungen); "
                    "über den Verweis (MessungRef) oder die UUID ansprechen"
                )
            return treffer[0].id
        raise TypeError(f"Ziel muss Verweis, UUID oder Name sein, erhalten {type(ziel).__name__}")

    def _messung(self, ziel: Ziel) -> Messung:
        eintrag = self.sitzung.warteschlange.hole(self._id_von(ziel))
        if not isinstance(eintrag, Messung):
            raise SkriptFehler("Das Ziel ist ein Pausenpunkt, keine Messung")
        return eintrag

    def _position(self, position: int | None) -> int:
        return len(self.sitzung.warteschlange) if position is None else position

    def messung(
        self,
        name: str,
        einstellungsdatei: str | Path | None = None,
        *,
        parameter: Mapping[str, ParameterWert] | None = None,
        zeitlimit_s: float | None = None,
        notiz: str = "",
        dateiname: str | None = None,
        position: int | None = None,
    ) -> MessungRef:
        """Legt eine Messung an (am Ende, oder an ``position``, 0-basiert).

        Parameters
        ----------
        name : str
            Anzeigename (nicht leer).
        einstellungsdatei : str or pathlib.Path, optional
            In PSV vorbereitete ``.set``. ``None`` (R-091): keine ``.set``; die Messung lädt
            nichts und startet mit dem aktuellen PSV-Stand, z. B. nach
            :meth:`setze_einstellungen`.
        parameter : mapping, optional
            Gegenüber der ``.set`` bzw. dem PSV-Stand geänderte Parameter (Schlüssel aus
            :attr:`parameter`).
        zeitlimit_s : float, optional
            Zeitlimit dieser Messung in s; ``None``: Standard-Zeitlimit.
        notiz : str
            Freitext.
        dateiname : str, optional
            Dateiname der Messung ohne Endung (R-026), genau so verwendet. ``None``:
            Standardname ``JJJJ-MM-TT_Messergebnis`` (bei Kollision ``_2``, ``_3`` …). Ein
            gewählter Name, der im Durchgangsordner schon existiert, endet in der
            Vorprüfung mit Fehler; nie überschreiben.
        position : int, optional
            Einfügeposition.

        Returns
        -------
        MessungRef
            Verweis auf die neue Messung.

        Raises
        ------
        ValueError
            Bei ungültigen Angaben (z. B. Parameter außerhalb des Katalogbereichs, Dateiname
            mit Pfadtrennern, Sonderzeichen oder reserviertem Windows-Namen).
        """
        eintrag = Messung(
            name=name,
            einstellungsdatei=None if einstellungsdatei is None else str(einstellungsdatei),
            parameter=dict(parameter or {}),
            zeitlimit_s=zeitlimit_s,
            notiz=notiz,
            dateiname=dateiname,
        )
        self.sitzung.einfuegen(self._position(position), eintrag)
        return MessungRef(id=eintrag.id, name=eintrag.name)

    def pausenpunkt(self, text: str, *, position: int | None = None) -> PausenpunktRef:
        """Legt einen Pausenpunkt an (am Ende, oder an ``position``)."""
        eintrag = Pausenpunkt(text=text)
        self.sitzung.einfuegen(self._position(position), eintrag)
        return PausenpunktRef(id=eintrag.id, text=eintrag.text)

    def setze_parameter(self, ziel: Ziel, **werte: ParameterWert) -> None:
        """Ändert Parameter einer wartenden Messung; andere Parameter bleiben erhalten.

        Die Schlüssel des Katalogs enthalten einen Punkt (``fft.bandbreite_hz``); als
        Schlüsselwort steht dafür ``__`` (``fft__bandbreite_hz=3125.0``), oder man übergibt
        ein Wörterbuch mit ``**{"fft.bandbreite_hz": 3125.0}``.

        Raises
        ------
        ValueError
            Ohne Werte, bei unbekanntem Parameter, ungültigem Wert (Katalogprüfung) oder wenn
            die Messung nicht mehr wartet.
        KeyError
            Bei unbekanntem Ziel.
        SkriptFehler
            Bei mehrdeutigem Namen oder wenn das Ziel keine Messung ist.
        """
        if not werte:
            raise ValueError("setze_parameter: keine Werte angegeben")
        eintrag = self._messung(ziel)
        neu: dict[str, ParameterWert] = {
            **eintrag.parameter,
            **{k.replace("__", "."): v for k, v in werte.items()},
        }
        self.sitzung.bearbeiten(eintrag.id, parameter=neu)

    def entferne_parameter(self, ziel: Ziel, *schluessel: str) -> None:
        """Nimmt Parameter von einer wartenden Messung (zurück zum Wert der ``.set``).

        Raises
        ------
        KeyError
            Bei unbekanntem Ziel oder einem Schlüssel, der an der Messung nicht gesetzt ist.
        ValueError
            Ohne Schlüssel oder wenn die Messung nicht mehr wartet.
        """
        if not schluessel:
            raise ValueError("entferne_parameter: keine Schlüssel angegeben")
        eintrag = self._messung(ziel)
        fehlend = [k for k in schluessel if k not in eintrag.parameter]
        if fehlend:
            raise KeyError(f"Parameter nicht gesetzt: {', '.join(fehlend)}")
        rest = {k: v for k, v in eintrag.parameter.items() if k not in schluessel}
        self.sitzung.bearbeiten(eintrag.id, parameter=rest)

    def setze_zeitlimit(self, ziel: Ziel, zeitlimit_s: float | None) -> None:
        """Setzt das Zeitlimit einer wartenden Messung in s (``None``: Standard-Zeitlimit)."""
        eintrag = self._messung(ziel)
        self.sitzung.bearbeiten(eintrag.id, zeitlimit_s=zeitlimit_s)

    def entferne(self, ziel: Ziel) -> None:
        """Entfernt einen wartenden Eintrag."""
        self.sitzung.entfernen(self._id_von(ziel))

    def verschiebe(self, ziel: Ziel, position: int) -> None:
        """Verschiebt einen wartenden Eintrag an ``position`` (0-basiert)."""
        self.sitzung.verschieben(self._id_von(ziel), position)

    def eintraege(self) -> tuple[EintragBild, ...]:
        """Die Einträge der Warteschlange (Anzeigedaten, unveränderlich)."""
        return self.sitzung.zustandsbild().eintraege

    def speichere(self, pfad: Path, *, ueberschreiben: bool = False) -> None:
        """Speichert die Warteschlange (lädt sich in der Oberfläche mit „Laden …“)."""
        self.sitzung.speichere_warteschlange(pfad, ueberschreiben=ueberschreiben)

    def lade(self, pfad: Path) -> tuple[str, ...]:
        """Lädt eine Warteschlange (ersetzt die aktuelle); gibt Warnungen zurück."""
        return self.sitzung.lade_warteschlange(pfad)

    def zuruecksetzen(self) -> None:
        """Setzt alle Einträge auf wartend zurück (z. B. nach einem Trockenlauf).

        Der Trockenlauf ist vor dem Messen keine Pflicht mehr; die Freigabe je Durchgang bleibt.
        """
        self._treibe()
        self.sitzung.zuruecksetzen()

    # --- Benachrichtigung (R-025) -------------------------------------------------------------

    def benachrichtige_an(self, *namen: str) -> None:
        """Wählt die Empfänger dieser Sitzung (nur Namen aus dem Adressbuch, nie Adressen).

        Raises
        ------
        ValueError
            Bei unbekanntem Namen oder wenn die Benachrichtigung aus ist (``email_kanal``).
        """
        self.sitzung.waehle_empfaenger(*namen)

    def benachrichtige_standard(self) -> None:
        """Wählt wieder die Standardempfänger des Adressbuchs (Anfangswert jeder Sitzung)."""
        self.sitzung.waehle_standard_empfaenger()

    def benachrichtige_aus(self) -> None:
        """Schaltet die Benachrichtigung dieser Sitzung aus (keine Empfänger)."""
        self.sitzung.waehle_keine_empfaenger()

    def sende_testnachricht(self) -> tuple[Zustellung, ...]:
        """Sendet eine Testnachricht an die gewählten Empfänger und wartet auf die Ergebnisse.

        Returns
        -------
        tuple of Zustellung
            Ergebnis je Empfänger und Kanal. ``UEBERGEBEN`` heißt nur: an Outlook übergeben, nicht
            zugestellt; die Eingangskontrolle beim Empfänger bleibt nötig.
        """
        return self.sitzung.sende_testnachricht()

    def zustellungen(self) -> tuple[Zustellung, ...]:
        """Die letzten Zustellergebnisse dieser Sitzung (nur lesen)."""
        return self.sitzung.zustellungen()

    # --- Durchgänge ---------------------------------------------------------------------------

    def _stelle_betriebsart(self, ziel: Betriebsart) -> None:
        """Wechselt die Betriebsart und verbindet neu, ohne die Betriebssperre abzugeben."""
        sitzung = self.sitzung
        if sitzung.betriebsart is ziel and sitzung.zustandsbild().verbunden:
            return
        try:
            with sitzung.sperre_gehalten():
                if sitzung.betriebsart is not ziel:
                    sitzung.setze_betriebsart(ziel)
                    self._warte_bis(
                        lambda b: b.betriebsart is ziel,
                        was=f"Betriebsart {ziel.value}",
                        timeout_s=VERBINDEN_TIMEOUT_S,
                    )
                if not sitzung.zustandsbild().verbunden:
                    self._verbinde()
        except _sperre.SperreBelegt as fehler:  # Wechsel zur echten PSV bei belegter Sperre
            raise GeraetBelegt(fehler.stand) from fehler

    def _starte(
        self,
        name: str | None,
        politik: Politik,
        ziel: Betriebsart,
        *,
        freigabe: SkriptFreigabe | None = None,
    ) -> Durchgang:
        if name is not None:
            pruefe_unicode(name, "Durchgangsname")  # vor Freigabe und Betriebsartwechsel
        sitzung = self.sitzung
        bild = sitzung.zustandsbild()
        if not any(e.art == "messung" and e.zustand == "wartend" for e in bild.eintraege):
            # Wie die Oberfläche: ohne wartende Messung kein Durchgang (kein „leerer Erfolg“);
            # vor dem Betriebsartwechsel, damit nichts am Gerät geschieht.
            raise ValueError("Start nicht möglich: keine wartende Messung")
        if freigabe is not None:
            self._pruefe_zeitlimits()  # Pflicht bei Skript-Messen, vor jeder Wirkung am Gerät
        echt = ziel is Betriebsart.MESSEN
        if echt:
            if freigabe is None:  # nie ohne Freigabe (Schutz der einzigen Aufrufstelle)
                raise MessenGesperrt(
                    "Messen gegen die echte PSV braucht freigabe=SkriptFreigabe(...)"
                )
            sitzung.erteile_skript_freigabe(freigabe)
        try:
            self._stelle_betriebsart(ziel)
            bild = sitzung.zustandsbild()
            durchgangsname = name if name is not None else bild.durchgangsname
            prozesse = sitzung.pruefe_psv_prozesse()
            prozess_warnung = prozesse.warntext() if prozesse is not None else None
            if prozess_warnung:  # R-002: nur Warnung vor dem Start; das Skript läuft weiter
                print(f"Warnung (PSV-Prozesse): {prozess_warnung}", file=sys.stderr)
            sitzung.starte(
                durchgangsname,
                messen_bestaetigt=echt,
                quelle=QUELLE_SKRIPT,
                skript=self._skript,
                bei_fehler_ueberspringen=politik.fehler is FehlerPolitik.UEBERSPRINGEN,
            )
        except BaseException:
            if echt:  # eine erteilte, nicht verbrauchte Freigabe bleibt nie liegen
                sitzung.verwerfe_skript_freigabe("Start aus dem Skript nicht zustande gekommen")
            raise
        return Durchgang(
            self, durchgangsname, politik, bild.durchgangsordner, mit_freigabe=freigabe is not None
        )

    def _pruefe_zeitlimits(self) -> None:
        """Verlangt ein ausdrückliches Zeitlimit an jeder wartenden Messung (Pflicht, R-081).

        Raises
        ------
        MessenGesperrt
            Wenn eine wartende Messung kein ``zeitlimit_s`` hat (Standard-Zeitlimit gilt hier nicht:
            Ohne Person am Gerät soll die Grenze im Skript stehen). Es wird nichts gestartet.
        """
        ohne = [
            e.name
            for e in self.sitzung.warteschlange.eintraege()
            if isinstance(e, Messung)
            and e.zustand is MessungZustand.WARTEND
            and e.zeitlimit_s is None
        ]
        if ohne:
            raise MessenGesperrt(
                "Messen aus dem Skript braucht an jeder Messung ein ausdrückliches zeitlimit_s "
                "(s.messung(..., zeitlimit_s=...) bzw. s.setze_zeitlimit); es fehlt bei: "
                + ", ".join(repr(n) for n in ohne)
            )

    def starte_trockenlauf(
        self, name: str | None = None, *, politik: Politik = STANDARD_POLITIK
    ) -> Durchgang:
        """Startet einen Trockenlauf (Betriebsart TROCKENLAUF), ohne zu warten.

        Raises
        ------
        ValueError
            Wenn :meth:`Sitzung.starte` den Start ablehnt (keine Verbindung, Messdaten-Ordner
            ungeeignet, Bandbreite keine PSV-Stufe, ...).
        """
        return self._starte(name, politik, Betriebsart.TROCKENLAUF)

    def _pruefe_messen_erlaubt(self, freigabe: SkriptFreigabe | None) -> None:
        """Einzige Prüfstelle der Hülle, ob aus dem Skript echt gemessen werden darf (R-081).

        Gegen die echte PSV nur mit einer :class:`SkriptFreigabe`; ohne sie wird nichts gestartet
        und keine Betriebsart gewechselt. Die übrigen Freischaltbedingungen prüfen die Sitzung und
        die Steuerung (ADR-042). Der Simulator braucht keine Freigabe.
        """
        if self._echtes_geraet and freigabe is None:
            raise MessenGesperrt(
                "Messen gegen die echte PSV braucht freigabe=SkriptFreigabe(aufbau_geprueft=True) "
                "(R-081, ADR-042); nichts wurde gestartet"
            )
        if freigabe is not None and not isinstance(freigabe, SkriptFreigabe):
            raise ValueError("messen: freigabe muss eine SkriptFreigabe sein")

    def starte_messung(
        self,
        name: str | None = None,
        *,
        politik: Politik | None = None,
        freigabe: SkriptFreigabe | None = None,
    ) -> Durchgang:
        """Startet eine Messung, ohne zu warten (Simulator: SIMULATOR, echte PSV: MESSEN).

        Gegen die **echte PSV** nur mit ``freigabe`` (:class:`SkriptFreigabe`, gilt für diesen einen
        Durchgang): Ohne sie :class:`MessenGesperrt`, nichts wird gestartet, auch die Betriebsart
        wird nicht gewechselt. Mit ihr wechselt die Hülle unter der Betriebssperre von TROCKENLAUF
        nach MESSEN (bzw. bleibt in MESSEN, wenn die Sitzung so geöffnet wurde), wenn alle
        Freischaltbedingungen erfüllt sind (weder ein Trockenlauf noch ein sauberer Git-Stand sind
        nötig, SPERR-UMB-1); sonst
        :class:`~ldv_automation.ablauf.freigabe.FreigabeAbgelehnt` mit jeder fehlenden Bedingung.
        Der Generator gehört nicht dazu: Ihn liest die Steuerung vor jedem Scan (aus bzw. genau
        wie erklärt) und verweigert sonst die Messung.

        Mit ``freigabe`` braucht jede wartende Messung ein ``zeitlimit_s`` (sonst
        :class:`MessenGesperrt`), und ohne ``politik`` gilt :data:`STANDARD_POLITIK_MESSEN`
        (bei Fehler abbrechen). Im Simulator gelten diese beiden Regeln ebenfalls, wenn
        ``freigabe`` angegeben ist (Probelauf desselben Skripts); die Freigabe selbst wird dort
        nicht benötigt und nicht verbraucht.
        """
        self._pruefe_messen_erlaubt(freigabe)
        if politik is None:
            politik = STANDARD_POLITIK if freigabe is None else STANDARD_POLITIK_MESSEN
        ziel = Betriebsart.MESSEN if self._echtes_geraet else Betriebsart.SIMULATOR
        return self._starte(name, politik, ziel, freigabe=freigabe)

    def trockenlauf(
        self,
        name: str | None = None,
        *,
        politik: Politik = STANDARD_POLITIK,
        bei_ereignis: Callable[[SitzungsEreignis], None] | None = None,
        bei_pausenpunkt: Callable[[Anlass], None] | None = None,
        bei_fehler: Callable[[Anlass], None] | None = None,
        timeout_s: float | None = None,
        streng: bool = True,
    ) -> DurchgangBericht:
        """Trockenlauf starten und auf das Ende warten (:meth:`Durchgang.warte`)."""
        return self.starte_trockenlauf(name, politik=politik).warte(
            bei_ereignis=bei_ereignis,
            bei_pausenpunkt=bei_pausenpunkt,
            bei_fehler=bei_fehler,
            timeout_s=timeout_s,
            streng=streng,
        )

    def messen(
        self,
        name: str | None = None,
        *,
        politik: Politik | None = None,
        freigabe: SkriptFreigabe | None = None,
        bei_ereignis: Callable[[SitzungsEreignis], None] | None = None,
        bei_pausenpunkt: Callable[[Anlass], None] | None = None,
        bei_fehler: Callable[[Anlass], None] | None = None,
        timeout_s: float | None = None,
        streng: bool = True,
    ) -> DurchgangBericht:
        """Messung starten und auf das Ende warten (:meth:`starte_messung`, dann ``warte``).

        Gegen die echte PSV ist ``freigabe`` Pflicht (sonst :class:`MessenGesperrt`).
        """
        return self.starte_messung(name, politik=politik, freigabe=freigabe).warte(
            bei_ereignis=bei_ereignis,
            bei_pausenpunkt=bei_pausenpunkt,
            bei_fehler=bei_fehler,
            timeout_s=timeout_s,
            streng=streng,
        )


# --- Einstieg --------------------------------------------------------------------------------


def an(
    sitzung: Sitzung,
    *,
    besitzt_threads: bool = False,
    synchron: bool = False,
    simulator: bool = False,
    uhr: Uhr | None = None,
    skript_pfad: Path | None = None,
) -> SkriptSitzung:
    """Hüllt eine vorhandene :class:`Sitzung` für ein Skript ein.

    Parameters
    ----------
    sitzung : Sitzung
        Die Sitzung (am besten mit Betriebssperre, sonst gilt die gegenseitige Sperre nicht).
    besitzt_threads : bool
        ``True``: Die Hülle startet und beendet die Threads der Sitzung.
    synchron : bool
        ``True``: kein Thread, :meth:`Durchgang.warte` treibt die Sitzung (Tests).
    simulator : bool
        **Reine Testhilfe**, nicht für den normalen Einstieg (dafür :func:`oeffne`): ``True``, wenn
        das Gerät sicher der Simulator ist. Sonst gilt es als echtes Gerät und das Messen ist
        gesperrt (fail-closed).
    uhr : Uhr, optional
        Zeitquelle (dieselbe wie die der Sitzung; Standard: Echtzeituhr).
    skript_pfad : pathlib.Path, optional
        Skriptdatei für das Protokoll (Standard: laufendes Skript, :func:`ermittle_skript`).
    """
    return SkriptSitzung(
        sitzung,
        besitzt_threads=besitzt_threads,
        synchron=synchron,
        uhr=uhr or Echtzeituhr(),
        skript=ermittle_skript(skript_pfad),
        echtes_geraet=not simulator,
    )


def oeffne(
    *,
    messdaten: Path,
    simulator: bool | None = None,
    psv: bool = False,
    betriebsart: Betriebsart | None = None,
    konfig: Path | MessrechnerKonfig | None = None,
    synchron: bool = False,
    uhr: Uhr | None = None,
    skript_pfad: Path | None = None,
    sperrdatei: Path | None = None,
) -> SkriptSitzung:
    """Baut eine Sitzung für ein Skript (als ``with`` benutzen).

    Parameters
    ----------
    messdaten : pathlib.Path
        Messdaten-Ordner (Pflicht, kein stiller Standard; Regeln wie in der Oberfläche).
    simulator : bool, optional
        ``True``: Gerät ist der Simulator. Standard: ``not psv``.
    psv : bool
        ``True``: NUR_LESEN, TROCKENLAUF und MESSEN über COM an der echten PSV (nur unter
        Windows mit pywin32). Das Skript startet PSV nie selbst. Messen braucht ``freigabe=``,
        auch bei ``betriebsart=Betriebsart.MESSEN`` (SPERR-UMB-1).
    betriebsart : Betriebsart, optional
        Anfangsbetriebsart. ``MESSEN`` nur mit ``psv=True`` (SPERR-UMB-1): Die Sitzung startet dann
        direkt in ``MESSEN``; Messen bleibt an ``freigabe=`` und alle Freischaltbedingungen
        gebunden. Standard bei ``simulator=True``: ``SIMULATOR``.
        Bei ``psv=True`` **Pflicht** (z. B. ``Betriebsart.NUR_LESEN``): Ohne Angabe würde das
        ``with`` im Simulator ohne Betriebssperre starten und erst beim ersten Durchgang mit der
        PSV verbinden; deshalb ``ValueError``.
    konfig : pathlib.Path or MessrechnerKonfig, optional
        Konfigurationsdatei des Messrechners (JSON) bzw. geladene Konfiguration.
    synchron : bool
        ``True``: keine Threads, simulierte Zeit möglich (Tests); :meth:`Durchgang.warte` treibt
        die Sitzung.
    uhr : Uhr, optional
        Zeitquelle (Standard: Echtzeituhr; ``Testuhr`` mit ``synchron=True``).
    skript_pfad : pathlib.Path, optional
        Skriptdatei für Protokoll und Sperre; normalerweise automatisch das laufende Skript.
    sperrdatei : pathlib.Path, optional
        Ort der Betriebssperre; nur für Tests (Standard: ``sperre.standard_pfad()``).

    Returns
    -------
    SkriptSitzung
        Noch nicht verbunden; ``with`` verbindet.

    Raises
    ------
    ValueError
        Bei widersprüchlichen ``simulator``/``psv``, bei ``psv=True`` ohne ``betriebsart`` oder
        ungeeignetem Messdaten-Ordner.
    ldv_automation.konfig.KonfigFehler
        Bei ungültiger Konfigurationsdatei.
    ldv_automation.benachrichtigung.AdressbuchFehler
        (``ValueError``) Bei fehlendem oder ungültigem Adressbuch (``email_kanal`` nicht ``aus``).
    """
    if simulator is None:
        simulator = not psv
    if simulator == psv:
        raise ValueError(
            "oeffne: genau eines von simulator und psv muss True sein "
            f"(simulator={simulator}, psv={psv})"
        )
    if betriebsart is Betriebsart.MESSEN and not psv:
        raise ValueError(
            "oeffne: betriebsart=MESSEN gibt es nur bei psv=True (der Simulator misst in SIMULATOR)"
        )
    if betriebsart is None:
        if psv:
            raise ValueError(
                "oeffne: bei psv=True muss betriebsart angegeben werden, z. B. "
                "betriebsart=Betriebsart.NUR_LESEN (Import: from ldv_automation.sitzung import "
                "Betriebsart); ohne Angabe würde das with im Simulator starten."
            )
        betriebsart = Betriebsart.SIMULATOR
    if isinstance(konfig, Path):
        konf = lade_konfig(konfig)
    else:
        konf = konfig if konfig is not None else STANDARD
    zeit = uhr or Echtzeituhr()
    meta = ermittle_skript(skript_pfad)
    halter: list[Sitzung] = []

    def aktuelle_wurzel() -> Path | None:
        text = halter[0].zustandsbild().messdaten_wurzel if halter else None
        return Path(text) if text else messdaten

    sitzung = Sitzung(
        geraete_fabrik=erzeuge_fabrik(
            psv=psv,
            start_psv_erlaubt=False,
            messdaten_wurzel=aktuelle_wurzel,
            konfig=konf,
            monotonic=zeit.monotonic,
        ),
        betriebsart=betriebsart,
        uhr=zeit,
        messdaten_wurzel=messdaten,
        konfiguration=konf.ablauf_konfiguration(),
        aufruf_warnung_s=konf.aufruf_warnung_s,
        konfiguration_info=konf.protokoll_info(),
        messen_start=betriebsart is Betriebsart.MESSEN,
        betriebssperre=_sperre.Betriebssperre(
            sperrdatei or _sperre.standard_pfad(),
            _sperre.ART_SKRIPT,
            skript=meta["pfad"] if isinstance(meta["pfad"], str) else None,
        ),
        sperre_pflicht=lambda art: braucht_sperre(psv, art),  # nur die echte PSV
        benachrichtiger=baue_benachrichtiger(konf, zeit),
        psv_prozess_leser=erzeuge_prozess_leser(psv),
        psv_prozessname=konf.psv_prozessname,
        achsenleser=erzeuge_achsenleser(),
    )
    halter.append(sitzung)
    probleme = sitzung.zustandsbild().messdaten_wurzel_probleme
    if probleme:
        raise ValueError("Messdaten-Ordner ungeeignet: " + "; ".join(probleme))
    return SkriptSitzung(
        sitzung,
        besitzt_threads=not synchron,
        synchron=synchron,
        uhr=zeit,
        skript=meta,
        echtes_geraet=psv,
    )
