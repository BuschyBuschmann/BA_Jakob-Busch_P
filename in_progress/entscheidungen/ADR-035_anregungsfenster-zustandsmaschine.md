# ADR-035: Anregungsfenster und Zustandsmaschine (fail-closed ohne Amplitudengrenze)

**Datum:** 2026-12-04 · **Status:** vorgeschlagen durch Plan, vom Nutzer mit dem Plan freigegeben
**Bezug:** R-092, R-081, ADR-033 (Betriebssperre), O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`), O16 (Amplitudengrenzen, offen), PL-090 (`in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`, Abschnitt 2), Laborbuch 2026-12-04_R090-analyse-konzept-plan

## Kontext
Die Probe-Anregung (R-092) ist die erste Stelle, an der die Software den Generator des Vibrometers schreibend ansteuert. Die Anregung soll nur möglich sein, wenn Zustand, Messpunkt und Laserregeln geprüft sind. Die zulässige Amplitude ist noch nicht geklärt (O16). Der Plan sieht vor, die Anregung ohne Amplitudengrenze nicht zu starten.

## Betrachtete Alternativen
Im Plan (PL-090, Abschnitt 2) sind keine weiteren Alternativen dokumentiert. Die Entscheidung folgt dem Sicherheitskonzept des Plans; ein Standardwert für die Amplitudengrenze ist nicht vorgesehen.

## Entscheidung
1. **Anregungsfenster** (Kontextzustand wie `messfreigabe`): wird nur von `probe_start` und der Messung gesetzt, nie von der Oberfläche. Generator-Schreibzugriffe außerhalb des Fensters werden abgelehnt. Das Fenster endet bei `Stop`, Fehler, Verbindungsverlust oder Prozessende.
2. **Zustandsmaschine** `AUS → VORBEREITET → AUSGABE → STOPPEND → AUS` (+ `FEHLER`). Übergang nach `VORBEREITET`: Zustand gestoppt, `GeneratorsOn=False` gelesen, Amplitude, Offset, Signalform, Von und Bis geschrieben und zurückgelesen (Soll gleich Ist), Prüfung gegen die Amplitudengrenze, Messpunkt gesetzt, Laserregeln erfüllt. Erst danach `GeneratorsOn=True`, dann `Start(Continuous)` und Zustandspolling. In `AUSGABE` ist die Amplitude nicht nachstellbar; eine Änderung heißt Stopp und neuer Start (Nutzerentscheidung 2026-12-04).
3. **Amplitudengrenze** als Konfigwert `generator.amplitude_max_v` ohne Standardwert. Fehlt er (O16 offen), ist `VORBEREITET` nicht erreichbar: `probe_start`, Skript-Anregung und Generator-Schreiben liefern `AnregungGesperrt` (fail-closed). Die Grenze bezieht sich auf die eingestellte Spannung; Abschlussimpedanz (50 Ohm) und Verstärker sind per COM nicht lesbar und werden im Protokoll vermerkt.
4. **Stopp-Pfad**: Jeder Austritt (Normalende, Ausnahme, Abbruch, Zeitlimit, `KeyboardInterrupt`) läuft durch ein `finally`: `Stop()`, Warten auf `Stopped` mit Frist, `GeneratorsOn=False`, Zurücklesen. Eine Abweichung ist ein lauter Fehler mit Alarmmeldung (R-025), kein stiller Erfolg.
5. **Betriebssperre** (ADR-033): Die Anregung hält die Betriebssperre wie eine Messung; Skript und Oberfläche können nicht gleichzeitig anregen.
6. **Messpunkt und Laser**: `SetSelectedMeasPoints` und `SetLaserOn` nur in `VORBEREITET`, nie während einer Messung. Laserregeln sind offen (O16 und Laserregeln); bis zur Klärung bleibt dieser Teil gesperrt.
7. **`git_dirty`** sperrt Skript-Anregung und Oberflächen-Button (Nutzerentscheidung 2026-12-04).

## Begründung
Fail-closed schützt die Probe und das Gerät, solange die Amplitudengrenze nicht geklärt ist. Das Zurücklesen nach dem Schreiben erkennt stilles Ändern durch die PSV-Software (Plan, Risiko 2). Die Entscheidung folgt dem Sicherheitskonzept des Plans (PL-090 Abschnitt 2) und den Nutzerentscheidungen vom 2026-12-04.

## Konsequenzen
- Paket M8 (Sicherheitsschicht, Modell opus) und M9 (Probe-Anregung, Fachlogik und Skript, opus) setzen die Zustandsmaschine um; Review von M8 und M9 mit opus.
- Simulator-Tests müssen die Fehlerpfade abdecken (Plan Abschnitt 2).
- Anregung bleibt im Produktivbetrieb gesperrt, bis O16 und die Laserregeln geklärt sind.
- Für die Thesis: Sicherheitskonzept in Kapitel 4; Hardwaretests erst nach Bestätigung durch den Nutzer.
