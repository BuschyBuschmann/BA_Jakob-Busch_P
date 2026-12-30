"""Messprotokoll je Messung und Ereignisprotokoll je Durchgang (R-020, Plan P2 4.3).

Messprotokoll: JSON, ``schema_version`` 4, eine Datei je Messversuch, Modus ``"x"``.
Pflichtfelder siehe :data:`PFLICHTFELDER`; jedes Feld ist immer vorhanden, auch bei
``fehler`` und ``abgebrochen`` (dann ggf. mit ``null``). Einheiten stehen im Feldnamen.

Nicht endliche Gleitkommawerte (NaN, ±Inf), etwa aus dem Einstellungsstand des Geräts,
verhindern das Protokoll nicht: Sie werden als Text ``"NaN"``, ``"Infinity"`` bzw.
``"-Infinity"`` geschrieben (gültiges JSON, Wert erkennbar). Auswertende Programme müssen
diese Texte an numerischen Stellen erwarten.

Feld ``frequenzachse`` (R-023, ab ``schema_version`` 2): Angaben zur Frequenzachse der
Messung aus ``einstellungen_ist.gruppen.fft``, jeweils als eigenes Feld mit Einheit im Namen:

``delta_f_psv_hz``
    Δf wie von PSV gemeldet (COM ``SampleResolution``; Einheit Hz laut I5 2.5, am Gerät
    unbestätigt).
``delta_f_berechnet_hz``
    Δf = Bandbreite / Linien (KONVENTIONEN, Auswertung).
``f_max_bandbreite_hz``
    Bandbreite (COM ``Bandwidth``) als f_max.
``f_max_end_hz``
    Endfrequenz (COM ``EndFrequency``) als f_max.
``linien_anzahl``
    Linienzahl (COM ``Lines``), dimensionslos.
``blockdauer_s``
    Blockdauer (COM ``SampleTime``). Die Einheit s ist nur über das Zoom-FFT-Thema belegt
    (I5-Analysebericht, ``in_progress/analysen/2026-10-23_I5_com-referenz.md``: „s laut
    Zoom-FFT-Thema; hier ohne Einheit“) und am Gerät unbestätigt.
``nicht_lesbar``
    Zuordnung Feldname → Grund für jedes Feld mit Wert ``null`` (leer, wenn alle lesbar).
``hinweis``
    Text zur Herkunft und zum Vorbehalt der Einheit.

Das Feld ist immer vorhanden, auch bei ``fehler`` und ``abgebrochen``; nicht lesbare Werte
stehen als ``null`` mit Grund in ``nicht_lesbar``.

Feld ``abgleich`` (R-003a/b, Schema 2): Abgleichstatus aus COM ``Infos.Alignments``, nur
lesend erhoben, nach dem Laden der Einstellungsdatei (er gehört zur geladenen ``.set``,
siehe ``einstellungsdatei.sha256`` und ``lademaske``). Aufbau siehe :func:`abgleich_zu_dict`:
``gelesen``/``grund``, ``zeit``, ``anzahl_3d``/``anzahl_2d``, je Eintrag ``abgleich_3d`` bzw.
``abgleich_2d`` (Index 0-basiert, Längen in m, Winkel in rad, Einheit im Feldnamen), pauschal
``nicht_lesbar``, ``pruefung`` (Modus, Ergebnis, Grenzen, Befunde) und ``hinweis``. Das Feld
ist immer vorhanden, auch bei ``fehler`` und ``abgebrochen``; nicht lesbare Werte stehen als
``null`` mit Grund. Die Werte sind am Gerät **unbestätigt**.

Feld ``geaenderte_parameter``: je Zeile ``schluessel``, ``einheit``, ``soll`` und ``ist``. Gehört
``fft.bandbreite_hz`` zur Messung, stehen zusätzlich die Zeilen ``fft.start_frequenz_hz`` (Soll 0)
und ``fft.end_frequenz_hz`` (Soll = Soll-Bandbreite) mit dem von PSV zurückgelesenen Ist
(Rückprobe, BW-2; ``schema_version`` bleibt 2, da nur Zeilen derselben Form hinzukommen). Die
Bandbreite ist immer eine von PSV gemeldete Stufe; ``f_max_end_hz`` entspricht bei bestandener
Rückprobe der Bandbreite.

Im Fehlerfall (BW-4) stehen die Von/Bis-Zeilen ebenfalls, auch wenn der Fehler vor der Rückprobe
auftrat (z. B. abgelehnte Bandbreite): Soll 0 bzw. Soll-Bandbreite, ``ist`` aus dem
Einstellungsstand, soweit er danach noch lesbar war, sonst ``null``. Dafür wird der Stand nach
einem Gerätefehler tolerant gelesen (nur wenn das Setzen der Parameter begonnen hatte, nicht
nach einem Hänger). Lief die Rückprobe der Parameter nicht, wird das ``ist`` der Bandbreite
aus diesem Stand ergänzt; Zeilen aus der Rückprobe bleiben unverändert, auch mit ``ist``
``null``. Schlägt das Lesen mit einem normalen Gerätefehler fehl, bleiben
``einstellungen_ist`` und die ``ist``-Werte ``null``, und der ursprüngliche Fehler bleibt
Status und Fehlerart. Überschreitet das Lesen die Aufrufgrenze (K-U2b), endet die Messung wie
bei jedem Hänger als ``geraet_unklar``; der ursprüngliche Fehlertext steht im Text des Hängers.
Bei einer Messung, die vor dem Setzen der Parameter endet (z. B. Vorprüfung), sind alle
``ist``-Werte ``null``.

Felder ``quelle`` und ``skript`` (ab ``schema_version`` 3, SK-2/R-080): ``quelle`` ist
``"oberflaeche"`` oder ``"skript"`` und sagt, von wo der Durchgang gestartet wurde. Bei ``"skript"``
steht in ``skript`` ein Objekt ``{"pfad", "sha256", "grund"}`` (Pfad und SHA-256 der
Skriptdatei; fehlen sie, sind beide ``null`` und ``grund`` nennt die Ursache), bei
``"oberflaeche"`` ist ``skript`` ``null``. Protokolle mit ``schema_version`` 2 haben diese
Felder nicht; sie bleiben lesbar (:func:`lese_messprotokoll`).

Optionales Feld ``einstellungen`` (R-090, PL-090 M4; ``schema_version`` bleibt 3, weil nur ein
Feld hinzukommt, das fehlen darf): steht nur, wenn vor der Messung Einstellungen per
``Steuerung.setze_einstellungen`` gesetzt wurden (seit dem letzten Verbinden bzw. Gerätewechsel).
Inhalt: ``angewendet`` (Ergebnis mit je Feld ``soll``, ``vorher``, ``ist``, ``status`` und ``text``,
``still_geaendert``, ``geraetezustand``, ``einstellungsstand``) und ``hinweis``. Die Messung lädt
danach ihre Einstellungsdatei (.set), die diese Werte überschreiben kann; maßgeblich für die
Messung bleibt ``einstellungen_ist``. Protokolle ohne das Feld (alle älteren) bleiben unverändert
lesbar.

Feld ``einstellungsdatei`` (R-091, PL-090 M5; ``schema_version`` bleibt 3, weil nur ein Schlüssel
hinzukommt): ``{"pfad", "sha256", "quelle"}``. ``quelle`` ist ``"set"`` (Einstellungsdatei geladen)
oder ``"neu"`` (Messung ohne ``.set``: ``pfad`` und ``sha256`` sind ``null``, Anfangszustand ist
der PSV-Stand beim Start, der vollständige Ist-Stand steht in ``einstellungen_ist``). Protokolle
ohne ``quelle`` (ältere) sind ``"set"``. Bei ``"neu"`` kommen Messpunkte und Abgleich aus dem
PSV-Stand, nicht aus einer ``.set``.

Feld ``anregung`` (Probe-Anregung, R-092, PL-090 M9, ADR-036; ab ``schema_version`` 4, Pflichtfeld):
``null``, wenn seit dem letzten Verbinden bzw. Gerätewechsel keine Probe-Anregung versucht wurde,
sonst ``{"proben": [...], "hinweise": [...]}`` (bei mehr als 50 Proben zusätzlich
``aeltere_proben_verworfen``). Je Probe: ``anfrage``, ``phase`` (``gesperrt``, ``ausgabe``,
``beendet``, ``fehler``, ``unklar``), ``ok``, ``meldung``, ``code``, ``messpunkt`` (1-basiert,
Auswahl der Software), ``auftrag`` (Sollwerte in V, Hz, s), ``amplitude_max_v`` (wirksame
Grenze beim Start), ``amplitude_max_eingabe_v`` (vom Nutzer für diesen Start eingegebene Grenze,
S-40; die wirksame ist das Minimum mit der Konfiguration), ``start_ergebnis``
(zurückgelesen: Amplitude, Offset, Signalform, Band und ``GeneratorsOn``
nach dem Start), ``stopp`` (Ergebnis des Stoppwegs mit ``generator_aus_gelesen``, dem Rücklesen
von ``GeneratorsOn`` nach dem Abschalten), ``aussteuerung_max_prozent`` (größter gelesener Pegel
in Prozent des Maximalpegels, am Gerät unbestätigt) und die Zeiten ``zeit_start``/``zeit_stopp``.
Die Proben stammen aus derselben Verbindung wie die Messung; eine Probe steht erst im Protokoll der
nächsten Messung. ``schema_version`` 4 fasst außerdem ``einstellungen`` und
``einstellungsdatei.quelle`` (ADR-036) zusammen; Protokolle der Versionen 2 und 3 bleiben lesbar.

Optionales Feld ``psv_prozesse`` (R-002, Paket B3a; ``schema_version`` bleibt 4, weil nur ein
Feld hinzukommt, das fehlen darf): steht, wenn der Start die laufenden PSV-Prozesse geprüft hat
(echte PSV, Betriebsarten über COM). Inhalt: ``prozessname`` (konfigurierter Bildname),
``pids`` (Liste der Prozess-IDs, nur Zahlen), ``lesbar`` (``false``: Prozessliste nicht lesbar,
``pids`` dann leer und **nicht** „keine Prozesse“) und ``grund`` (``null`` oder Kurztext). Bei
mehr als einem Prozess warnt die Software vor dem Start; der Start bleibt möglich. Ältere
Protokolle und Protokolle ohne die Prüfung (Simulator) haben das Feld nicht und bleiben lesbar.

Optionales Feld ``skript_freigabe`` (R-081, Paket A5-1, ADR-042; ``schema_version`` bleibt 4, weil
nur ein Feld hinzukommt, das fehlen darf): steht nur bei einer echten Messung (``MESSEN``) aus dem
Skript, die auf der Freigabe des Skripts beruht. Inhalt: ``aufbau_geprueft`` (immer ``true``),
``bemerkung`` (Freitext des Skripts oder ``null``), ``messreihe_sha256`` (Kennung der Messreihe
beim Erteilen: SHA-256 über die interne Textdarstellung der Definitionen aller Einträge samt IDs,
kein Hash einer Datei; geprüft wird nur die erste Messung, nicht dieser Wert),
``erste_messung_id``, ``erteilt`` (Zeitpunkt), ``git_hash``, ``git_dirty``,
``trockenlauf_durchgang_id`` (Durchgang des Trockenlaufs der ersten Messung),
``wiederholungen_max_je_messung`` und ``durchgang_start`` (Zeitstempel). Dieselben Angaben stehen
im Ereignis ``durchgang_start``. Es steht keine Person und kein Geheimnis darin; der Freitext
stammt vom Skript. Ältere Protokolle und alle anderen Durchgänge haben das Feld nicht und bleiben
lesbar.

Optionales Feld ``messanregung`` (Paket A5-3, ADR-051; ``schema_version`` bleibt 4, weil nur ein
Feld hinzukommt, das fehlen darf): steht nur bei einer echten Messung, die mit Anregung lief oder
deren Anregung vorbereitet bzw. geprüft wurde. Skript: Die Software schreibt die Anregung aus den
Parametern. Oberfläche (Nutzerentscheid 2026-12-30): Die Anregung steht in der ``.set``, die
Software liest sie nur; dann ist zusätzlich ``werte_aus = "set"`` gesetzt, ``soll`` enthält die vor
dem Scan gelesenen Werte (``null``, wenn nicht lesbar) und ``grenze_v`` das Minimum aus der
Eingabe im Startdialog und der Konfiguration. Inhalt: ``erklaert`` (immer ``true``), ``grenze_v``
(wirksame Amplitudengrenze: Minimum aus Freigabe und Konfiguration), ``obergrenze_v`` (feste
Obergrenze), ``soll`` (``amplitude_v``, ``offset_v``, ``signalform``, ``einschwingzeit_s``,
``aktiv``), ``hinweise`` (feste Warnhinweise), ``vorlauf`` (Rücklesen vor ``ScanEx``; ``null``,
wenn es nicht erreicht wurde) und ``nachlauf`` (Abschalten und Bestätigen nach der Messung:
``ok``, ``stop_gesendet``, ``generator_aus_gelesen``, ``gestoppt``, ``fenster_geschlossen``,
``anlauf_offen`` (``true``: der Scanstart war nicht nachgewiesen, der Scan könnte noch anlaufen),
``fehler``). Ältere Protokolle und Messungen ohne Anregung haben das Feld nicht und bleiben
lesbar.

Optionales Feld ``ursache_vor_unterbrechung`` (``schema_version`` bleibt 4, weil nur ein Feld
hinzukommt, das fehlen darf): steht nur, wenn eine Unterbrechung (Strg+C) den Abschluss einer
bereits fehlgeschlagenen Messung getroffen hat. Inhalt: ``art`` und ``text`` des ursprünglichen
Fehlers; ``status`` und ``fehler`` beschreiben dagegen den Stand nach der Unterbrechung.

Optionales Feld ``achsenabgleich`` (R-024, Paket A8-1; ``schema_version`` bleibt 4, weil nur ein
Feld hinzukommt, das fehlen darf): Abgleich der Frequenzachse der Messdatei mit der Einstellung
nach einem erfolgreichen Scan (Status ``fertig``, kein Trockenlauf, Dateileser eingesetzt). Der
Abgleich ist rein informativ und ändert weder Status noch Ablauf. Inhalt (Bau:
``ablauf.achsenabgleich.AchsenErgebnis.als_dict``): ``status`` (``geprueft``, ``abweichung``,
``nicht_pruefbar``), ``vermerk`` (``Achse geprüft``, Warntext oder Grund), ``soll``
(``linien``, ``delta_f_hz`` = Bandbreite/Linien, ``quelle``, ``delta_f_psv_hz`` nur zur
Information; Werte ``null``, wenn nicht lesbar), ``ist`` (``linien``, ``delta_f_hz``,
``bandbreite_hz`` aus dem Kopf der Datei; ``null``, wenn die Datei nicht gelesen werden konnte),
``abweichung_rel`` (|Ist - Soll|/Soll für Δf, ``null`` ohne Vergleich), ``toleranz_rel``
(``AblaufKonfiguration.achse_rtol``; die Linienzahl wird exakt verglichen) und ``hinweis``.
Das Feld steht nicht bei Fehler, Abbruch und Trockenlauf. Ältere Protokolle und Messungen ohne
Dateileser haben es nicht und bleiben lesbar. Die Werte im Feld ``frequenzachse`` bleiben am
Gerät unbestätigt (Einheiten der COM-Größen).

Zeitstempel sind Objekte ``{"lokal": "<ISO 8601 mit Zone>", "utc": "<ISO 8601, UTC>"}``.

Ereignisprotokoll: JSON Lines, eine Zeile je Ereignis, nur anhängend.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from ldv_automation.geraet.schnittstelle import (
    Abgleich2D,
    Abgleich3D,
    AbgleichStand,
    EinstellungsStand,
    GeraeteFehler,
)
from ldv_automation.protokoll.ablage import haenge_an, schreibe_neu

SCHEMA_VERSION = 4
"""Version 4 (PL-090 M9, ADR-036, Nutzerentscheidung 2026-12-04): zusätzlich das Pflichtfeld
``anregung``; ``einstellungen`` und ``einstellungsdatei.quelle`` (R-090/R-091) gehören formal zu
dieser Version. Version 3 (Paket SK-2, Nutzerentscheidung 2026-12-01): zusätzlich ``quelle``
und ``skript``.
Version 2 (Felder ``frequenzachse`` und ``abgleich``) ist mit Wheel 0.2.0 auf dem Messrechner
ausgeliefert; ihre Protokolle bleiben lesbar (:data:`LESBARE_SCHEMA_VERSIONEN`). Vorbehalt der
Einheit von ``blockdauer_s`` im Hinweistext; ``delta_f_berechnet_hz`` ist ``null`` (mit Grund in
``nicht_lesbar``), wenn der Quotient nicht > 0 und endlich ist (Unterlauf bei sehr kleiner
Bandbreite und sehr großer Linienzahl).
"""

LESBARE_SCHEMA_VERSIONEN: tuple[int, ...] = (2, 3, 4)
"""Schema-Versionen, die :func:`lese_messprotokoll` akzeptiert."""

QUELLE_OBERFLAECHE = "oberflaeche"
"""Wert von ``quelle`` bei einem Start aus der Oberfläche."""

QUELLE_SKRIPT = "skript"
"""Wert von ``quelle`` bei einem Start aus einem Skript (R-080)."""

PFLICHTFELDER: tuple[str, ...] = (
    "schema_version",
    # Zuordnung
    "messung_id",
    "name",
    "versuch",
    "durchgang_id",
    "position",
    "messdatei",
    "messdatei_sha256",
    "messdatei_sha256_grund",
    # Status
    "status",
    "fehler",
    "fehlerstrategie",
    "fehlerentscheidung",
    # Zeit
    "zeit_start",
    "zeit_ende",
    "dauer_s",
    "zeitlimit_s",
    # Versionen
    "paket_version",
    "git_hash",
    "git_hash_grund",
    "git_dirty",
    "psv_version",
    "betriebsart",
    # Herkunft des Starts (Schema 3, R-080)
    "quelle",
    "skript",
    # Gerät
    "hardware",
    "messpunkte_anzahl",
    # Einstellungen
    "einstellungsdatei",
    "lademaske",
    "geaenderte_parameter",
    "einstellungen_ist",
    # Frequenzachse (R-023)
    "frequenzachse",
    # Abgleichstatus (R-003a/b)
    "abgleich",
    # Meldungen, Fortschritt, Einschränkungen
    "meldungen",
    "meldungen_hinweis",
    "fortschritt_quelle",
    "einschraenkungen",
    # Konfigurationsdatei des Messrechners (K-U5): Pfad, SHA-256, verwendete Werte
    "konfiguration",
    # Probe-Anregung seit dem Verbinden (Schema 4, R-092)
    "anregung",
)
"""Felder, die jedes Messprotokoll enthält (Plan P2, 4.3)."""

OPTIONALE_FELDER: tuple[str, ...] = (
    "einstellungen",
    "psv_prozesse",
    "skript_freigabe",
    "messanregung",
    "ursache_vor_unterbrechung",
    "achsenabgleich",
)
"""Felder, die ein Messprotokoll enthalten darf (R-090, R-002, R-081), nach den Pflichtfeldern."""

MELDUNGEN_HINWEIS = (
    "Ohne Ereignisbetrieb werden Meldungen nicht empfangen; sie stehen in der Messdatei "
    "(SummaryInfo.Subject)."
)


def zeitstempel(zeitpunkt: datetime) -> dict[str, str]:
    """ISO-8601-Zeitstempel lokal (mit Zone) und in UTC.

    Raises
    ------
    ValueError
        Bei zeitzonenloser ``datetime``.
    """
    if zeitpunkt.tzinfo is None:
        raise ValueError("zeitstempel: datetime muss zeitzonenbehaftet sein")
    return {"lokal": zeitpunkt.isoformat(), "utc": zeitpunkt.astimezone(UTC).isoformat()}


def fehler_zu_dict(art: str, text: str, fehler: BaseException | None = None) -> dict[str, object]:
    """Fehlerobjekt für das Protokollfeld ``fehler`` (mit ``hresult``/``excepinfo``)."""
    ergebnis: dict[str, object] = {
        "art": art,
        "text": text,
        "hresult": None,
        "excepinfo": None,
        "methode": None,
    }
    if isinstance(fehler, GeraeteFehler):
        ergebnis["hresult"] = fehler.hresult
        ergebnis["excepinfo"] = fehler.excepinfo
        ergebnis["methode"] = fehler.methode
    return ergebnis


def einstellungsstand_zu_dict(stand: EinstellungsStand) -> dict[str, object]:
    """Wandelt einen :class:`EinstellungsStand` in JSON-fähige Daten."""
    return {
        "modus": stand.modus,
        "messpunkte_anzahl": stand.messpunkte_anzahl,
        "generator_aktiv": stand.generator_aktiv,
        "generator_amplitude_v": stand.generator_amplitude_v,
        "gruppen": {name: dict(werte) for name, werte in stand.gruppen.items()},
    }


FREQUENZACHSE_HINWEIS = (
    "Werte aus einstellungen_ist.gruppen.fft; delta_f_psv_hz ist COM SampleResolution "
    "(Einheit Hz laut I5 2.5, am Gerät unbestätigt), delta_f_berechnet_hz = Bandbreite/Linien. "
    "blockdauer_s ist COM SampleTime; die Einheit s ist nur über das Zoom-FFT-Thema belegt "
    "und am Gerät unbestätigt."
)


def _endlich(wert: object) -> float | None:
    """``wert`` als endliche Zahl (ohne ``bool``), sonst ``None``."""
    if isinstance(wert, bool) or not isinstance(wert, int | float):
        return None
    zahl = float(wert)
    return zahl if math.isfinite(zahl) else None


def frequenzachse_zu_dict(einstellungen_ist: Mapping[str, object] | None) -> dict[str, object]:
    """Baut das Protokollfeld ``frequenzachse`` (R-023) aus dem Einstellungsstand.

    Parameters
    ----------
    einstellungen_ist : mapping or None
        Ergebnis von :func:`einstellungsstand_zu_dict` (oder ``None``, wenn der Stand nicht
        gelesen wurde).

    Returns
    -------
    dict
        Felder siehe Moduldokumentation; nicht lesbare Werte sind ``None`` und stehen mit
        Grund in ``nicht_lesbar``. Nicht endliche oder unpassende Werte (NaN, ±Inf, ``bool``,
        ``Linien`` nicht ganzzahlig oder < 1, ``delta_f_psv_hz``, ``f_max_bandbreite_hz``,
        ``f_max_end_hz`` oder ``blockdauer_s`` <= 0) gelten als nicht lesbar; alle vier sind
        physikalisch positive Größen. ``delta_f_berechnet_hz`` ist ``None``, wenn der Quotient
        Bandbreite/Linien nicht > 0 und endlich ist (z. B. Unterlauf auf 0.0).
    """
    gruppen = einstellungen_ist.get("gruppen") if einstellungen_ist is not None else None
    fft = gruppen.get("fft") if isinstance(gruppen, Mapping) else None
    if einstellungen_ist is None:
        pauschal: str | None = "Einstellungsstand nicht gelesen"
    elif not isinstance(fft, Mapping):
        pauschal = "FFT-Einstellungen im Einstellungsstand nicht vorhanden"
    else:
        pauschal = None
    quelle: Mapping[str, object] = fft if isinstance(fft, Mapping) else {}

    def lies(schluessel: str) -> tuple[float | None, str | None]:
        if pauschal is not None:
            return None, pauschal
        wert = quelle.get(schluessel)
        zahl = _endlich(wert)
        if zahl is not None:
            return zahl, None
        fehler = quelle.get(f"{schluessel}__fehler")
        if fehler is not None:
            return None, f"COM-Fehler beim Lesen: {fehler}"
        if schluessel not in quelle or wert is None:
            return None, "Wert nicht geliefert"
        return None, f"Wert {wert!r} nicht verwendbar"

    nicht_lesbar: dict[str, str] = {}
    werte: dict[str, float | int | None] = {}
    for feld, schluessel in (
        ("delta_f_psv_hz", "aufloesung_hz"),
        ("f_max_bandbreite_hz", "bandbreite_hz"),
        ("f_max_end_hz", "end_frequenz_hz"),
        ("linien_anzahl", "linien"),
        ("blockdauer_s", "messzeit_s"),
    ):
        zahl, grund = lies(schluessel)
        if zahl is not None and feld != "linien_anzahl" and zahl <= 0:
            zahl, grund = None, f"Wert {zahl!r} nicht verwendbar (muss > 0 sein)"
        if zahl is not None and feld == "linien_anzahl" and (zahl < 1 or not zahl.is_integer()):
            zahl, grund = None, f"Linienzahl {zahl!r} nicht verwendbar"
        werte[feld] = int(zahl) if zahl is not None and feld == "linien_anzahl" else zahl
        if grund is not None:
            nicht_lesbar[feld] = grund
    bandbreite = werte["f_max_bandbreite_hz"]
    linien = werte["linien_anzahl"]
    berechnet: float | None = None
    if bandbreite is not None and linien is not None:
        quotient = float(bandbreite) / linien
        if quotient > 0 and math.isfinite(quotient):
            berechnet = quotient
        else:
            nicht_lesbar["delta_f_berechnet_hz"] = (
                f"Ergebnis {quotient!r} nicht verwendbar (muss > 0 und endlich sein)"
            )
    else:
        nicht_lesbar["delta_f_berechnet_hz"] = "Bandbreite (> 0) oder Linienzahl nicht lesbar"
    werte["delta_f_berechnet_hz"] = berechnet
    return {
        "delta_f_psv_hz": werte["delta_f_psv_hz"],
        "delta_f_berechnet_hz": werte["delta_f_berechnet_hz"],
        "f_max_bandbreite_hz": werte["f_max_bandbreite_hz"],
        "f_max_end_hz": werte["f_max_end_hz"],
        "linien_anzahl": werte["linien_anzahl"],
        "blockdauer_s": werte["blockdauer_s"],
        "nicht_lesbar": nicht_lesbar,
        "hinweis": FREQUENZACHSE_HINWEIS,
    }


ABGLEICH_HINWEIS_OHNE_SET = (
    "Werte aus COM Infos.Alignments (nur lesend), Einheiten laut BEM, am Gerät unbestätigt; "
    "Messung ohne .set (einstellungsdatei.quelle = neu): Der Abgleich stammt aus dem PSV-Stand "
    "beim Start, nicht aus einer Einstellungsdatei."
)

ABGLEICH_HINWEIS = (
    "Werte aus COM Infos.Alignments (nur lesend), Einheiten laut BEM, am Gerät unbestätigt; "
    "gehört zur geladenen Einstellungsdatei (einstellungsdatei.sha256, lademaske)."
)


def _abgleich_3d(e: Abgleich3D) -> dict[str, object]:
    return {
        "index": e.index,
        "gueltig": e.gueltig,
        "qualitaet_ist_m": e.qualitaet_ist_m,
        "qualitaet_soll_m": e.qualitaet_soll_m,
        "positionsunsicherheit_m": e.positionsunsicherheit_m,
        "winkelunsicherheit_rad": e.winkelunsicherheit_rad,
        "nicht_lesbar": dict(e.nicht_lesbar),
    }


def _abgleich_2d(e: Abgleich2D) -> dict[str, object]:
    return {
        "index": e.index,
        "gueltig": e.gueltig,
        "scankopfabstand_m": e.scankopfabstand_m,
        "nicht_lesbar": dict(e.nicht_lesbar),
    }


def abgleich_zu_dict(
    stand: AbgleichStand | None,
    grund: str | None,
    zeit: Mapping[str, str] | None,
    pruefung: Mapping[str, object],
    *,
    ohne_set: bool = False,
) -> dict[str, object]:
    """Baut das Protokollfeld ``abgleich`` (R-003a/b).

    Parameters
    ----------
    stand : AbgleichStand or None
        Gelesener Stand; ``None``, wenn nicht gelesen.
    grund : str or None
        Grund, warum nicht gelesen wurde (bei ``stand is None``).
    zeit : mapping or None
        Zeitstempel des Lesens (:func:`zeitstempel`) oder ``None``.
    pruefung : mapping
        Fertiges Feld ``pruefung`` (Modus, Ergebnis, Grenzen, Befunde).
    ohne_set : bool
        ``True`` bei einer Messung ohne ``.set`` (R-091): der Hinweis nennt den PSV-Stand als
        Herkunft statt der Einstellungsdatei.

    Returns
    -------
    dict
        ``gelesen``, ``grund``, ``zeit``, ``anzahl_3d``, ``anzahl_2d``, ``abgleich_3d``,
        ``abgleich_2d``, ``nicht_lesbar`` (pauschal), ``pruefung``, ``hinweis``. Längen in m,
        Winkel in rad, Index 0-basiert.
    """
    gelesen = stand is not None
    hinweis = ABGLEICH_HINWEIS_OHNE_SET if ohne_set else ABGLEICH_HINWEIS
    if stand is not None and stand.hinweis:
        hinweis = f"{hinweis} {stand.hinweis}"
    return {
        "gelesen": gelesen,
        "grund": None if gelesen else (grund or "Abgleich nicht gelesen"),
        "zeit": dict(zeit) if zeit is not None and gelesen else None,
        "anzahl_3d": stand.anzahl_3d if stand is not None else None,
        "anzahl_2d": stand.anzahl_2d if stand is not None else None,
        "abgleich_3d": [_abgleich_3d(e) for e in stand.abgleich_3d] if stand is not None else [],
        "abgleich_2d": [_abgleich_2d(e) for e in stand.abgleich_2d] if stand is not None else [],
        "nicht_lesbar": dict(stand.nicht_lesbar) if stand is not None else {},
        "pruefung": dict(pruefung),
        "hinweis": hinweis,
    }


def json_sicher(wert: object) -> object:
    """Ersetzt nicht endliche ``float`` rekursiv durch Text (``"NaN"``, ``"[-]Infinity"``).

    Durchläuft ``dict`` (Schlüssel bleiben), ``list`` und ``tuple`` (werden zu ``list``);
    alle anderen Werte bleiben unverändert.
    """
    if isinstance(wert, float) and not math.isfinite(wert):
        if math.isnan(wert):
            return "NaN"
        return "Infinity" if wert > 0 else "-Infinity"
    if isinstance(wert, Mapping):
        return {k: json_sicher(v) for k, v in wert.items()}
    if isinstance(wert, list | tuple):
        return [json_sicher(v) for v in wert]
    return wert


def fehlende_pflichtfelder(daten: Mapping[str, object]) -> list[str]:
    """Pflichtfelder, die in ``daten`` fehlen (leer = vollständig)."""
    return [feld for feld in PFLICHTFELDER if feld not in daten]


def schreibe_messprotokoll(pfad: Path, daten: Mapping[str, object]) -> None:
    """Schreibt ein Messprotokoll neu (nie überschreiben).

    Raises
    ------
    ValueError
        Wenn Pflichtfelder fehlen oder unbekannte Felder enthalten sind.
    FileExistsError
        Wenn die Datei schon existiert.
    """
    fehlend = fehlende_pflichtfelder(daten)
    unbekannt = sorted(set(daten) - set(PFLICHTFELDER) - set(OPTIONALE_FELDER))
    if fehlend or unbekannt:
        raise ValueError(f"Messprotokoll: fehlend {fehlend}, unbekannt {unbekannt}")
    version = daten["schema_version"]
    if type(version) is not int or version != SCHEMA_VERSION:
        raise ValueError(f"Messprotokoll: schema_version muss {SCHEMA_VERSION} sein")
    geordnet = {
        feld: json_sicher(daten[feld])
        for feld in (*PFLICHTFELDER, *(f for f in OPTIONALE_FELDER if f in daten))
    }
    text = json.dumps(geordnet, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    schreibe_neu(pfad, text)


#: Felder, die erst ab Schema 3 vorkommen (Schema-2-Protokolle haben sie nicht).
FELDER_AB_SCHEMA_3: tuple[str, ...] = ("quelle", "skript")

#: Felder, die erst ab Schema 4 vorkommen (Schema 2 und 3 haben sie nicht).
FELDER_AB_SCHEMA_4: tuple[str, ...] = ("anregung",)


def lese_messprotokoll(pfad: Path) -> dict[str, object]:
    """Liest ein Messprotokoll der Schema-Versionen 2, 3 und 4.

    Parameters
    ----------
    pfad : pathlib.Path
        Protokolldatei (``*.protokoll.json``).

    Returns
    -------
    dict
        Das Protokoll unverändert (Schema 2 bleibt ohne ``quelle``/``skript``, Schema 2 und 3
        ohne ``anregung``; es wird nichts ergänzt oder erraten).

    Raises
    ------
    ValueError
        Bei ungültigem JSON, unbekannter ``schema_version`` oder fehlenden Pflichtfeldern der
        jeweiligen Version.
    """
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except ValueError as fehler:
        raise ValueError(f"Messprotokoll {pfad.name}: kein gültiges JSON ({fehler})") from fehler
    if not isinstance(daten, dict):
        raise ValueError(f"Messprotokoll {pfad.name}: kein JSON-Objekt")
    version = daten.get("schema_version")
    if type(version) is not int or version not in LESBARE_SCHEMA_VERSIONEN:
        raise ValueError(
            f"Messprotokoll {pfad.name}: schema_version {version!r} nicht lesbar "
            f"(lesbar: {', '.join(str(v) for v in LESBARE_SCHEMA_VERSIONEN)})"
        )
    erwartet = [
        f
        for f in PFLICHTFELDER
        if (version >= 3 or f not in FELDER_AB_SCHEMA_3)
        and (version >= 4 or f not in FELDER_AB_SCHEMA_4)
    ]
    fehlend = [f for f in erwartet if f not in daten]
    if fehlend:
        raise ValueError(f"Messprotokoll {pfad.name}: Pflichtfelder fehlen: {fehlend}")
    return daten


class Ereignisprotokoll:
    """Nur anhängendes Ereignisprotokoll eines Durchgangs (JSON Lines).

    Parameters
    ----------
    pfad : pathlib.Path
        Datei ``durchgang.ereignisse.jsonl``; darf beim Anlegen noch nicht existieren.

    Raises
    ------
    FileExistsError
        Wenn die Datei schon existiert (ein neuer Durchgang beginnt nie in einer alten Datei).
    """

    def __init__(self, pfad: Path) -> None:
        schreibe_neu(pfad, "")
        self.pfad = pfad

    def schreibe(self, zeitpunkt: datetime, art: str, daten: Mapping[str, object]) -> None:
        """Hängt ein Ereignis an."""
        zeile = json_sicher({"zeit": zeitstempel(zeitpunkt), "art": art, **daten})
        haenge_an(self.pfad, json.dumps(zeile, ensure_ascii=False, default=str, allow_nan=False))
