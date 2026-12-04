# PL-090: Umsetzungsplan Messeinstellungen (R-090), .set oder neu (R-091), Probe-Anregung (R-092)

Stand 2026-12-04, Planungspaket (kein Code). Grundlage: O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`), Prüfliste V1-V7.

**Ansatz.** Ein datengetriebener Einstellungskatalog (Schlüssel -> Gruppe, Property, Konverter, Kanalindex, Staging, Schreibrecht, Leserecht) ersetzt die vier festverdrahteten Schlüssel (`adapter.py:170`). Oberfläche und Skript nutzen dieselbe Fachlogik in `ablauf/`; der Adapter bleibt dünn. Der Generator wird getrennt und zuletzt gebaut, weil er hinter O16 gesperrt bleibt. Alternative (Aufbohren des `Editor`) verworfen: Bool, Kanaltabellen und Abhängigkeiten passen nicht (O15 Abschnitt 6).

## 1 Pakete (Reihenfolge nach Risiko und Abhängigkeit)

| Paket | Inhalt | Dateien | Verifikation | Abh. | Aufwand | Modell |
|---|---|---|---|---|---|---|
| **M0** Messrechner-Lesen (V1, V2 lesend, V4 Filter-ProgID, V5) | Skript nur Lesen; klärt Verfügbarkeit, Enum-Werte, Vibrometerweg, Filter-ProgID, Fensterparameter-Standard | `software/tools/` (Erkundungsskript), Prüfanleitung | Nutzer am Gerät | - | 0,5 T + Termin | sonnet |
| **M1** Katalog + Domäne | Typen Bool/Enum/Anzeige (nur Lesen), Kanalschlüssel `kanal.<i>.<feld>`, Stufenlisten vom Gerät, Abhängigkeitsreihenfolge (Modus, Bandbreite, Linien, Von/Bis, Vibrometerbereich) | `domaene/parameter.py`, neu `domaene/einstellungen.py` | Unit-Tests, Grenzwerte, Randfälle (leer, NaN, falsches Enum) | - | 2 T | sonnet |
| **M2** Adapter + Whitelist (ohne Generator) | Schreib- und Leserechte Allgemein, Kanäle, Trigger, SE, Frequenz-Overlap; Validator-Staging; Rücklesen; Objekterzeugung `Digitalfilter` per Typname nur als Wert einer freigegebenen Property; Fehler je Feld (z. B. `InputRange` am Vibrometerkanal) | `geraet/com/richtlinie.py`, `whitelist.py`, `adapter.py`, `geraet/schnittstelle.py` | Simulator-Tests; Konventionstest „kein Schreibrecht ohne Leserecht“; NIE-Tests gezielt geändert, nicht aufgeweicht | M1 | 3 T | opus (Whitelist ist sicherheitskritisch) |
| **M3** Simulator-Erweiterung | alle neuen Properties inkl. stilles Ändern (Trigger aus, Einrasten, Offset), Kanalfehler, „Einstellungen gesperrt“ | `geraet/simulator.py` | Simulator gegen dieselben Vertragstests wie Adapter-Schnittstelle | M1 | 2 T (parallel zu M2) | sonnet |
| **M4** Ablauf + Skript | `setze_einstellungen` (setzen, Gesamtzustand lesen, Soll/Ist vergleichen, protokollieren, Teilzustand nach Fehler lesen); Skriptparameter für alle Reiter; Fenster: Art setzbar, Parameter nur Anzeige; Vibrometer: Messbereich und Trackingfilter schreibbar, Rest nur Lesen | `ablauf/steuerung.py`, `skript.py`, `sitzung.py`, `software/docs/skript.md` | Simulator-Ende-zu-Ende; Skript-Trockenlauf ohne .set | M2, M3 | 3 T | sonnet |
| **M5** R-091 ohne .set | `Messung.einstellungsdatei` optional (`domaene/eintraege.py:114`), `_vorpruefung`, Hash-Feld leer/`null`; Anfangszustand = aktueller PSV-Stand, danach vollständiger Ist-Stand in Protokoll; Hinweis: Messpunkte/Abgleich kommen nicht aus .set | `domaene/eintraege.py`, `ablauf/steuerung.py`, Protokoll | Trockenlauf ohne .set (Simulator); Protokoll-Schema-Test | M4 | 1,5 T | sonnet |
| **M6** Oberfläche Einstellungen | Anbindung an den freigegebenen Brief des `ui-designer` (Reiter, Layout offen); Zustände: gesperrt (PSV-Dialog offen), nicht verfügbar, Fehler je Feld, nur Anzeige; Qt-Regel `updateGeometry()` | `gui/` (neues Reiter-Widget, nicht `editor.py` aufbohren), `gui/fassade.py` | pytest-qt (Marker `gui`) gegen Fassade/Simulator; Design-Abnahme | M4, Brief | 4 T | sonnet |
| **M7** Messrechner-Schreiben (V2 schreibend, V3, V4, V6 mit Generator aus, Shaker getrennt) | Prüfanleitung nach Ablauf G; je Property setzen, lesen, Ausgangsstand zurückladen | Anleitung `in_progress/versuche/` | Nutzer am Gerät, nie selbst als bestanden melden | M2, M4 | Termin | - |
| **M8** Generator-Sicherheitsschicht | siehe Abschnitt 2; Whitelist-Einträge mit Sperre, Zustandsmaschine, Simulator-Generator | `richtlinie.py`, `whitelist.py`, neu `ablauf/anregung.py` | Simulator-Tests inkl. Fehlerpfade (Abschnitt 2) | M2, M3 | 4 T | opus |
| **M9** Probe-Anregung Fachlogik + Skript | `probe_start`/`probe_stopp`, Status (Signal, Aussteuerung per `GetSignalAmplitudes`), Punktauswahl, Laser | `ablauf/anregung.py`, `skript.py` | Simulator; Ausgrauen-Bedingungen als Funktion `probe_moeglich()` | M8 | 3 T | opus |
| **M10** Oberfläche Probe-Button | Button (ausgegraut bis Einstellungen gesetzt und Messpunkt gewählt), Start/Stopp, Signal- und Aussteuerungsanzeige; Punktwahl in unserer Oberfläche | `gui/` | pytest-qt, Design-Abnahme | M9, Brief | 3 T | sonnet |
| **M11** Messrechner-Anregung (V7) | erst nach O16; kleinste Amplitude, Shaker getrennt, Fragen 1-7 aus O15 5.2 | Anleitung | Nutzer am Gerät | M9, O16 | Termin | - |

Parallelität: M1 -> (M2 || M3) -> M4 -> (M5 || M6); M8 erst nach M2/M3. Schreibbereiche getrennt (Adapter / Ablauf / GUI). Integrationspaket nach M6 und nach M10 (Fassade, Sperre, Protokoll). Review-Schwerpunkt: M2, M8, M9. Fachabnahme `strukturdynamik-experte` nur für Frequenz/Fenster-Logik (Bandbreitenabhängigkeiten); keine neue Auswertung, daher keine Fachgrundlage nötig.

Gesamtaufwand grob: ca. 26 Personentage Umsetzung und Test ohne Messrechnertermine; davon bis M5 (Skript lauffähig) ca. 12 T. Schätzung unverifiziert, M0-Ergebnisse können sie verschieben (Vibrometerweg, Filter-ProgID).

## 2 Sicherheitskonzept Generator

1. **Whitelist-Erweiterung.** Schreibrechte `Generator.Active/Amplitude/Offset/SteadyStateTime/Waveform` (+ Signalform-Parameter), `Acquisition.GeneratorsOn`, `Acquisition.Start(1)`; Lesen `GetSignalAmplitudes`, `GetLaserOn`, `GetSelectedMeasPoints`. `Acquisition.Scan`, `ScanHeadControl.Write*`, `Alignment*.Calculate`, `DigitalPorts`, Service-Methoden bleiben verboten. Die NIE-Tests werden je Eintrag gezielt umgestellt (mit Kommentar), nicht gelöscht.
2. **Anregungsfenster** (Kontextzustand wie `messfreigabe`): nur von `probe_start` und Messung gesetzt, nie von der Oberfläche; Generator-Schreibzugriffe ausserhalb abgelehnt; endet bei `Stop`, Fehler, Verbindungsverlust, Prozessende (Sperre).
3. **Zustandsmaschine** `AUS -> VORBEREITET -> AUSGABE -> STOPPEND -> AUS` (+ `FEHLER`). Übergang nach `VORBEREITET`: Zustand gestoppt, Generator `GeneratorsOn=False` gelesen, Amplitude/Offset/Signalform/Von/Bis geschrieben und zurückgelesen (Soll=Ist), Prüfung gegen Amplitudengrenze, Messpunkt gesetzt, Laserregeln erfüllt. Erst dann `GeneratorsOn=True`, danach `Start(Continuous)` und Zustandspolling. In `AUSGABE` ist Amplitude nicht nachstellbar (Nutzerentscheidung); Änderung heisst Stopp und neuer Start.
4. **Amplitudengrenze.** Konfigwert `generator.amplitude_max_v` (ohne Standardwert). Fehlt er (O16 offen), ist `VORBEREITET` nicht erreichbar: `probe_start`, Skript-Anregung und Generator-Schreiben liefern `AnregungGesperrt`. PSV-eigenes „Signal begrenzen“ ist per COM nicht lesbar und gilt nur als Hinweis. Grenze bezieht sich auf die eingestellte Spannung; Abschlussimpedanz 50 Ohm und Verstärker nicht lesbar (Protokollhinweis).
5. **Stopp-Pfad.** Jeder Austritt (Normalende, Ausnahme, Abbruch, Zeitlimit, `KeyboardInterrupt`) läuft durch ein `finally`: `Stop()`, auf `Stopped` warten (Frist wie `stop_frist_s`), `GeneratorsOn=False`, zurücklesen; Abweichung ist lauter Fehler mit Alarmmeldung (R-025), nie stiller Erfolg. Hängender Aufruf: Wächter wie `haengender_aufruf_seit_s`. Ob `Stop()` den Generator abschaltet, ist offen (V7 Frage 1): `GeneratorsOn=False` bleibt unabhängig davon Pflicht.
6. **Betriebssperre (ADR-033).** Anregung hält die Betriebssperre wie eine Messung; Skript und Oberfläche können nicht gleichzeitig anregen. Beim Verbinden mit `GeneratorsOn=True` ohne eigenes Fenster: Zustand „bedenklich“ (`ablauf/geraetestand.py`), kein Auto-Stopp fremder Ausgabe ohne Nutzerbestätigung; Anzeige und Protokoll.
7. **`git_dirty`.** Wie R-081: Skript-Anregung bei `git_dirty` gesperrt. Für den Oberflächen-Button gilt dieselbe Sperre, solange nichts anderes entschieden wird (Annahme, Rückfrage unten). Keine Messung/Anregung ohne Entscheidung des Nutzers am Messrechner; keine gesonderte Personenfreigabe der Probe ausser den Zustandsbedingungen.
8. **Laser.** `SetSelectedMeasPoints` (Laser fährt) und `SetLaserOn` nur in `VORBEREITET`, nie während Messung; Laserregeln offen, bis geklärt bleibt dieser Teil gesperrt wie die Amplitude.

## 3 Änderungen an Dokumenten

- **Messprotokoll Schema 3 -> 4** (ADR-032 Folge): `einstellungen` (Soll, Ist, je Feld Status gesetzt/gelesen/nicht schreibbar/Fehler), vollständiger Ist-Stand aller Reiter, `einstellungsdatei` optional (Quelle `set`/`neu`), `anregung` (Probe: Start/Stopp, Amplitude, Ergebnis `GeneratorsOn`-Rücklesen). Alte Schemata bleiben lesbar.
- **Lastenheft/Matrix.** R-090, R-091, R-092: Spalten Umsetzung/Test je Paket nachtragen; Stand `offen` -> `umgesetzt (Simulator)`, erst nach Bestätigung am Gerät `am Gerät bestätigt`. Anpassung R-092: „Messpunkt in unserer Oberfläche“ und „Fensterparameter nur lesend“ als Präzisierung (über `/anforderungs-analyst`). O15 schliessen, O16 bleibt offen.
- **KONVENTIONEN.md (Vorschlag, Nutzer entscheidet):** jede schreibende COM-Operation hat ein Leserecht zum Rücklesen (Test erzwingt es); Generator-Schreibzugriffe nur im Anregungsfenster.

## 4 Vorschlag ADRs

ADR-034 Einstellungskatalog statt `Editor`-Erweiterung; ADR-035 Anregungsfenster und Zustandsmaschine (inkl. fail-closed ohne Amplitudengrenze); ADR-036 Optionale .set und Protokoll-Schema 4; ADR-037 Vibrometer-Weg (Properties oder Controller) nach M0.

## 5 Risiken

1. Vibrometer-Weg und Filter-ProgID unbekannt (M0): Aufwand von M2/M4 steigt; Rückfall auf .set/Anzeige.
2. Stilles Ändern durch PSV (Trigger aus, Offset, Einrasten): nur durch vollständiges Rücklesen erkennbar; Simulator bildet es nach.
3. Nicht atomares Schreiben ausser FFT: Teilzustand bei Fehler; Gesamtzustand lesen und protokollieren.
4. PSV-Einstellungsdialog offen sperrt Schreiben: verständliche Meldung, kein Wiederholungs-Loop.
5. Generator bleibt nach Absturz an (V7 Frage 6): Betriebssperre kennt Betriebsart nicht; bis zur Klärung Shaker nur mit Aufsicht, O15 5.3.
6. Aufwand M6/M10 hängt vom Brief des `ui-designer` ab; M6 nicht vor Brief-Freigabe starten.

## 6 Annahmen und Rückfragen

Annahmen: nur Modus FFT; Anregungsfenster = Probe oder Messung; `GeneratorsOn` = F6-Schalter (Einschätzung). Offen, nicht blockierend: (a) Gilt die `git_dirty`-Sperre auch für den Probe-Button? (Annahme: ja.) (b) Soll M0 vor M1 am Messrechner laufen? (Empfehlung ja, M1 kann parallel beginnen.)
