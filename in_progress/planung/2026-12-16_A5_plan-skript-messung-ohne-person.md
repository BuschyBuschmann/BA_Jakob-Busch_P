# A5-PLAN: Echte Messung aus dem Skript ohne Person (R-081, O13)

**Stand:** 2026-12-16 · **Art:** Planung (kein Code geändert) · **Status:** PLAN ZUR FREIGABE
**Bezug:** R-081 (Rahmen N6), R-080, R-092, O13, O16; SK-3 (`analysen/2026-12-01_SK-3_sicherheitskonzept-skript-messen.md`), ADR-033, ADR-035, ADR-036, ADR-037, Gesamtplan Paket A5.
**Größe:** groß (neuer Sicherheitspfad, mehr als 5 Dateien) → Etappen, Opus-Review.

## 1. Befunde am Ist-Stand (aus dem Code gelesen, nicht am Gerät)

1. `SkriptSitzung._pruefe_messen_erlaubt` (`skript.py`, ca. Z. 1578) ist die einzige Sperre: `MessenGesperrt` bei echtem Gerät. `starte_messung` startet heute immer `Betriebsart.SIMULATOR`; ein Weg nach `Betriebsart.MESSEN` mit `messen_bestaetigt=True` fehlt im Skript.
2. `Sitzung._voraussetzungen` (`sitzung.py` ca. Z. 1437-1490) verlangt Git-Hash *bekannt*, aber **nicht** `git_dirty == False`. Die Sperre bei `git_dirty` ist für Messen neu (für die Probe existiert sie in `ablauf/probe.py:169`, `ablauf/anregung.py:410`).
3. Die Trockenlauf-Bindung (`_trockenlauf_gueltig`) deckt nur die unveränderte erste Messung ab: entspricht N6 („Trockenlauf nur der ersten Messung“). Bearbeiten wartender Einträge während eines Durchgangs ist im Kern nicht gesperrt: entspricht N6 („Warteschlange änderbar“).
4. `ScanEx` startet einen in der `.set` aktiven Generator selbst (`ablauf/geraetestand.py`, [HB] 8-3). Der Kern sperrt das nicht; nur die Oberfläche warnt (SK-3 B2). `GeneratorStand` enthält Amplitude, aber **keinen Offset** (O16: „Amplitude allein oder plus Offset“ offen).
5. `Durchgang._fehler` (`skript.py` ca. Z. 715-745) wiederholt bei `WIEDERHOLEN` ohne Unterscheidung der Fehlerart. Die Steuerung hält `GERAET_UNKLAR`, `GERAET_NICHT_BEREIT`, `VERWEIGERT`, `ABWEICHUNG`, `ABGLEICH` aus Sicherheitsgründen immer an (`IMMER_ANHALTEN`); eine Skript-Wiederholung läuft daran vorbei. Das ist vor R-081 zu schließen.
6. Protokoll Schema 4 trägt `quelle` und `skript = {pfad, sha256, grund}`; optionale Felder (`OPTIONALE_FELDER`) erhöhen `schema_version` nicht (Muster ADR-036, `psv_prozesse`).
7. Benachrichtigung (A6, ADR-040) ist umgesetzt und blockiert nie.

## 2. Freischaltmodell (Vorschlag)

Gilt nur für den Skriptweg gegen die echte PSV; Oberfläche und Simulator bleiben unverändert. Kein Konfigurationsschalter mit Ablaufdatum (SK-3 V2) und keine Eingabe an der Konsole (V4): N6 sagt „jeder mit Zugang darf Skripte nutzen“.

- **Freigabe je Messreihe.** Ein Freigabe-Objekt im Skript (keyword-only, Pflicht für echtes Messen): ausdrückliche Erklärung `aufbau_geprueft=True` (kein Standardwert), optionaler Freitext. Gebunden an die Messreihe (Warteschlangen-Kennung, erste Messung) und an **einen** Durchgang; erlischt bei Durchgangsende, neuem Laden/Zurücksetzen der Warteschlange und bei Änderung der ersten Messung. Ohne Objekt: `MessenGesperrt`, nichts wird gestartet, keine Betriebsartwechsel.
- **Trockenlauf nur der ersten Messung:** bestehende Bindung. Das Skript darf den Trockenlauf selbst vorher ausführen.
- **Freischaltbedingungen, jede einzeln mit Text, an zwei Stellen geprüft** (sofort in `Sitzung`, erneut im Geräte-Thread, Muster ADR-016): Verbindung und Gerät gestoppt, `SuppressMessagesForAutomation`, Git-Hash bekannt **und** `git_dirty is False` (`None` und `True` sperren), Messdaten-Ordner geeignet und beschreibbar, Betriebssperre gehalten (ADR-033), keine aktive Probe, kein Durchgang aktiv.
- **Je Messung vor dem Scan (im Geräte-Thread, wirkt auch auf nachträglich geänderte Einträge):** Zieldatei neu, Bandbreite ist PSV-Stufe (vorhanden), Zeitlimit bekannt (Vorschlag), Generatorprüfung (Abschnitt 6).
- **Warteschlange während der Messung änderbar:** bleibt; die Freigabe erlischt dadurch nicht, solange die erste Messung unverändert ist. Jede später geänderte Messung läuft durch die Prüfungen je Messung.
- **Skript-Betriebsart:** Wechsel TROCKENLAUF → MESSEN (erneutes Verbinden unter gehaltener Sperre, wie `_stelle_betriebsart`).
- Absichtliches Umgehen (`s.sitzung`, `Sitzung.starte(messen_bestaetigt=True)`) bleibt möglich (SK-3 B5); die Steuerung verlangt im Skriptweg zusätzlich das Freigabe-Token. Das schützt vor Versehen, nicht vor Absicht; so in der Doku.

## 3. Protokollvermerk

Optionales Feld `skript_freigabe` in `OPTIONALE_FELDER` und im Ereignis `durchgang_start`; `schema_version` bleibt 4, ältere Protokolle bleiben lesbar. Inhalt: Erklärung, Freitext, Kennung der Messreihe, Git-Hash, `git_dirty`, Durchgang des Trockenlaufs, Wiederholungsgrenze, Startzeit. `quelle: "skript"` und `skript` bestehen bereits. Keine Geheimnisse, keine Namen erfunden.

## 4. Fehlerstrategie (Skriptweg, echte Messung)

- Standard: keine Person ⇒ nie stehen bleiben mit belegtem Gerät: Wiederholen (Obergrenze hart 2, Konstante; Wert > 2 ⇒ `ValueError`) oder Abbrechen; „bei Fehler überspringen“ wie R-019 bleibt wählbar.
- Wiederholen nur bei überspringbaren Arten (`GERAET`, `ZEITLIMIT`, `KEINE_DATEI`); bei `IMMER_ANHALTEN`-Arten immer Abbruch plus Benachrichtigung (schließt Befund 5; Verhaltensänderung im Skript).
- Nach erschöpften Wiederholungen: Abbruch, `DurchgangFehlgeschlagen`, Aufräumpfad wie heute (Abbrechen, Messfreigabe entziehen, trennen; bei `GERAET_UNKLAR` bleibt die Sperre verwaist).
- Nie endlose Wiederholung, nie `zuruecksetzen()` in einer Schleife ohne neue Freigabe (G4).

## 5. Benachrichtigung ohne Blockade

Vorhandenen Weg (A6, ADR-040) nutzen: fertig, Durchgang fertig, Fehler/Abbruch, Pausenpunkt. Zustellfehler halten nichts an. Kein neues Ereignis „Start“ (nicht in R-025; Annahme).

## 6. Generator (O16, Laserregeln offen)

Phase A5 (jetzt): fail-closed. Vor jedem Scan wird der Generatorstand gelesen (nach Laden der `.set`). Nur „unbedenklich“ (`aktiv is False`, `GeneratorsOn` nicht `True`, höchstens ein Generator) erlaubt den Scan; aktiv oder unbekannt ⇒ `VERWEIGERT` (hält immer an, ⇒ Abbruch). `generator_amplitude_max_v` bleibt unverändert **ohne Wert** (10 V ist als Generatoreinstellung genannt, keine Grenze; nichts eintragen).
Phase später (nach O16 und Laserregeln, eigenes Paket A5-3): aktiver Generator nur mit konfigurierter Grenze, zurückgelesener Amplitude (und Offset, sobald lesbar) innerhalb der Grenze, ausdrücklicher Erklärung im Freigabe-Objekt, über die bestehende Sperre (ADR-035/037). Laser/Probe bleiben gesperrt.

## 7. Testbarkeit im Simulator

Reine Prüffunktion der Freischaltbedingungen (DTO ohne Gerät) mit Tabellentests je Bedingung; Sitzung mit Simulator-Fabrik in MESSEN, `BuildInfo(git_dirty=True/False/None)` (wie SK-3-Probelauf), Fehlerinjektion im Simulator für Fehlerarten, Wiederholzähler, Aufräumpfad, Protokollfeld, Benachrichtigung mit Attrappe, Gegenproben: jeder Pfad zu `ScanEx` ohne Freigabe scheitert, Freigabe erlischt nach Durchgang/Laden/Änderung der ersten Messung, ältere Protokolle lesbar. Testseam für „echtes Gerät“ im Simulator ist zu prüfen (Annahme: injizierte Fabrik, kein Produktionsschalter). Standardprüfung nach KONVENTIONEN (ruff, mypy --strict, pytest, 90 %). Windows-Zweige (Sperre, COM) in der Cloud nicht testbar.

## 8. Hardware-Prüfanleitung (Ablauf G)

Der `software-engineer` erstellt sie im Umsetzungspaket (`software/docs/`), angelehnt an SK-3 Abschnitt 6: Vorbereitung (sauberer Git-Stand mit Version, PSV gestoppt, Suppress aktiv, Generator aus bzw. Shaker getrennt, Messdaten-Ordner, Foto). Ablehnungen ohne Scan: ohne Freigabe, `git_dirty`, ohne Trockenlauf, erste Messung geändert, Generator aktiv/unbekannt, Oberfläche verbunden. Dann Trockenlauf aus dem Skript, eine echte Messung mit Generator aus (Datei am erwarteten Pfad, Protokollfeld, E-Mail), Abbruch, Wiederholgrenze mit harmlosem Vorprüfungsfehler. Unbeaufsichtigter Lauf (Nacht) erst nach Bestätigung der Schritte davor. Nie als bestanden melden; Ergebnis per `/laborbuch`, Gerätetest C7.

## 9. Paketschnitt (Risiko zuerst)

| Paket | Inhalt | Agent/Modell | Verifikation |
|---|---|---|---|
| A5-1 Kern | Freigabe-Objekt, Prüffunktion, `git_dirty`-Sperre, Zweitprüfung in `Steuerung`, Generator-Sperre je Messung (fail-closed), Protokollfeld | software-engineer, sonnet | Tabellen- und Simulatortests, Gegenproben |
| Review A5-1 | Umgehungswege, TOCTOU, `None`-Fälle | reviewer, opus | Befunde je Schwere |
| A5-2 Skript | `messen(freigabe=...)` gegen PSV, Betriebsartwechsel, Fehlerstrategie (Befund 5), Zeitlimit, Doku `skript.md`, Prüfanleitung | software-engineer, sonnet | Simulator-Durchgänge, Fehlerinjektion |
| Review A5-2 + Gesamt | wie oben, Gesamtbild | reviewer, opus | Re-Review nur der Korrekturen |
| A5-3 (später) | Generator-Anregung über Grenze | nach O16 und Laserregeln | eigener Plan |
| C7 | Gerätetest am Messrechner | Nutzer | nur der Nutzer bestätigt |

## 10. Risiken

1. Versehensschutz, kein Schutz gegen Absicht (B5). 2. `BuildInfo` am Messrechner unbekannt ⇒ jede Skript-Messung gesperrt (gewollt, am Gerät zu prüfen). 3. Offset des Generators nicht lesbar. 4. Wiederholung läuft heute an `IMMER_ANHALTEN` vorbei (Befund 5). 5. Messungen nach dem Trockenlauf sind nicht trocken gelaufen (N6 akzeptiert), nur Prüfungen je Messung greifen. 6. Gerätewechsel TROCKENLAUF→MESSEN unter Sperre: nur am Gerät prüfbar. 7. Benachrichtigung ist keine Schutzschicht.

## 11. ADR-Kandidaten

ADR-042 Freischaltmodell Skript-Messen (Alternativen V1–V4 aus SK-3, Entscheidung N6, kein Konfigschalter); ADR-043 Fehlerstrategie unbeaufsichtigt (Wiederholungen max 2, nur überspringbare Arten); ADR-044 Generator-Sperre je Messung (fail-closed, Offset offen).

## 12. Review-Schwerpunkte (Opus)

Alle Wege zu `ScanEx`/`setze_betriebsart(MESSEN)`; Zweitprüfung im Geräte-Thread gegen Änderung nach der Prüfung; `git_dirty None/True`; Generator unbekannt; Wiederholen und Aufräumpfad (Messfreigabe, Sperre); Protokoll auch im Fehlerfall; Benachrichtigung blockiert nie; Tests prüfen den Produktionspfad, kein Testschalter; Rückwärtskompatibilität Schema 4.

## 13. Offene Fragen

Blockierend (vor Umsetzung): Q1 Abgrenzung: A5 liefert nur „Generator aus“ (Anregung später, A5-3) — einverstanden? Alternativ wartet das ganze Paket auf O16.
Nicht blockierend (Annahme): Q2 Freigabe-Erklärung = Bool plus Freitext, kein Name. Q3 „höchstens 2 Wiederholungen“ je Messung (nicht je Durchgang). Q4 Freigabe gilt einen Durchgang. Q5 `git_dirty`-Sperre nur Skriptweg, nicht Oberfläche. Q6 Zeitlimit Pflicht bei Skript-Messen. Q7 Pausenpunkte: Skript wählt Politik, Standard ANHALTEN. Q8 Für Nutzer/Betreuer (für C7): Wie wird bei „Generator aus“ angeregt (extern/ohne)? Gelten Laserregeln für den Scan selbst?
