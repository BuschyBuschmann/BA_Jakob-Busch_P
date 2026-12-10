# ADR-036: Optionale .set-Datei und Protokoll-Schema 4

**Datum:** 2026-12-04 · **Status:** vorgeschlagen durch Plan, vom Nutzer mit dem Plan freigegeben
**Bezug:** R-091, R-090, ADR-032 (Skript-Schnittstelle), ADR-035 (Anregung), PL-090 (`in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`, Abschnitte 1, 3), Laborbuch 2026-12-04_R090-analyse-konzept-plan

## Kontext
R-091 verlangt, die .set-Datei zu laden oder die Einstellungen komplett neu zu erstellen. Bisher setzt die Messung eine .set-Datei voraus. Das Messprotokoll (Schema 3, ADR-032) hält die Einstellungen nicht vollständig fest. Der Plan sieht vor, den Ist-Stand aller Reiter im Protokoll zu speichern.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| .set-Datei bleibt Pflicht (bisheriger Stand) | Keine Änderung am Ablauf | Neue Messung ohne .set nicht möglich |
| .set-Datei optional; ohne Datei Anfangszustand = aktueller PSV-Stand | Messung ohne vorbereitete Datei möglich | Protokoll muss den vollständigen Ist-Stand festhalten |

## Entscheidung
1. `Messung.einstellungsdatei` wird optional (`domaene/eintraege.py:114`). Ohne Datei ist der Anfangszustand der aktuelle PSV-Stand; danach wird der vollständige Ist-Stand im Protokoll festgehalten. Das Hash-Feld bleibt leer bzw. `null`. Messpunkte und Abgleich kommen nicht aus der .set-Datei.
2. Fensterparameter werden nur aus der .set-Datei übernommen und nur gelesen (Nutzerentscheidung 2026-12-04).
3. **Protokoll-Schema 4** (Folge aus ADR-032):
   - `einstellungen`: Soll, Ist und je Feld der Status gesetzt, gelesen, nicht schreibbar oder Fehler;
   - vollständiger Ist-Stand aller Reiter;
   - `einstellungsdatei` optional mit Quelle `set` oder `neu`;
   - `anregung` (Probe): Start, Stopp, Amplitude, Ergebnis des Rücklesens von `GeneratorsOn`.
   Ältere Schemata bleiben lesbar.

## Begründung
Ohne .set-Datei muss der Ausgangszustand dokumentiert werden, damit eine Messung nachvollziehbar bleibt. Das Schema 4 hält Soll und Ist je Feld fest und macht stilles Ändern durch die PSV-Software sichtbar (Plan, Risiko 2). Die Festlegung folgt PL-090 Abschnitt 1 (Paket M5) und Abschnitt 3.

## Konsequenzen
- Paket M5 (R-091 ohne .set, `domaene/eintraege.py`, `ablauf/steuerung.py`, Protokoll) baut auf M4 auf; Trockenlauf ohne .set im Simulator; Protokoll-Schema-Test.
- Paket M4 setzt die Skriptparameter für alle Reiter um.
- Alte Protokolle (Schema 3) werden weiter gelesen.
- Die Matrix-Einträge R-090 bis R-092 bleiben bis zur Umsetzung auf „offen“.

## Nachtrag 2026-12-10 (Nutzerentscheidung, Paket K-A3)
Eine per Steuerung bzw. Oberfläche geladene .set und eine spätere Messung ohne eigene .set: `einstellungsdatei` bleibt unverändert (`null`, Quelle `neu`, keine Schemaänderung). Der Hinweis in `einstellungen.hinweis` nennt zusätzlich Pfad und SHA-256 (vor dem Laden berechnet) der zuletzt geladenen .set. Wurden danach Einstellungen gesetzt, lautet er „.set geladen, danach Einstellungen geändert“. Nach Ladefehler, Verbinden, Trennen, Gerätetausch oder einer Messung mit eigener .set bzw. Parametern entfällt der Hinweis.
