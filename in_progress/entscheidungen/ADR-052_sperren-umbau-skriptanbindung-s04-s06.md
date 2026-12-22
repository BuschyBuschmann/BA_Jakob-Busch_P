# ADR-052: Sperren-Umbau der Skriptanbindung (S-04 Git-Stand, S-06 Direktstart in MESSEN)

**Datum:** 2026-12-21 · **Status:** angenommen (Nutzerentscheidungen 2026-12-21 zu den Sperren S-04 und S-06; Umsetzung SPERR-UMB-1, Commit 719bbe2, und Prüfauflagen in A5-3-UMS). Nur im Simulator getestet; am Gerät offen.
**Bezug:** R-081, ADR-042, ADR-044, `in_progress/planung/2026-12-21_sperren_entscheidungen.md` (S-04, S-06), `in_progress/planung/2026-12-21_sperren_inventar.md`, `software/docs/skript.md` Abschnitt 13

## Kontext
Die Skriptanbindung sollte schnell viele Messungen erlauben, und die Betriebsart Messen muss direkt erreichbar sein. Bis dahin verhinderten zwei Sperren das: das Skript durfte nur mit sauberem Git-Stand (`git_dirty=False`) messen, und es konnte nur in der Betriebsart TROCKENLAUF starten; vor der ersten Messung einer Sitzung war ein Trockenlauf der ersten Messung Pflicht. Ein Messrechner mit installiertem Wheel ohne Git (Git-Stand unbekannt) wäre damit unbrauchbar.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Git-Stand bleibt Sperre | Messung nur mit nachvollziehbarem Softwarestand | ein Wheel ohne Git ist auf dem Messrechner unbrauchbar; blockiert viele Messungen |
| Git-Stand nur als Hinweis im Messprotokoll (gewählt) | kein Blockieren; Git-Hash und „lokal geändert/unbekannt“ stehen im Protokoll | weniger Schutz vor unbekanntem Softwarestand |
| Start nur in TROCKENLAUF, Wechsel nach MESSEN (bisher) | jede Messreihe läuft erst im Trockenlauf | Messen nicht direkt erreichbar |
| Direktstart in MESSEN nur mit `psv=True`, an den Skriptbetrieb gebunden (gewählt) | Messen direkt erreichbar | das Skript muss selbst für Vorprüfungen sorgen |
| Trockenlauf der ersten Messung bleibt Pflicht | prüft einmal die Eingaben | verhindert den schnellen Einstieg |
| Trockenlauf wird freiwillig (gewählt, Nutzer: „Pflicht entfällt“) | schnell; Trockenlauf bleibt als Werkzeug | keine erzwungene Vorprüfung |

## Entscheidung
- **S-04:** `git_dirty` (True oder None) sperrt nirgends mehr (weder im Skript noch in der Oberfläche); der Git-Hash und der Zusatz „lokal geändert oder unbekannt“ stehen nur als Hinweis (`einschraenkungen`) im Messprotokoll.
- **S-06:** Das Skript darf direkt in der Betriebsart MESSEN starten (`oeffne(psv=True, betriebsart=Betriebsart.MESSEN)`; `Sitzung(messen_start=True)` bindet an den Skriptbetrieb und wirkt nur dort). Der Trockenlauf der ersten Messung ist keine Pflicht mehr. Unverändert bleiben: Freigabe je Durchgang (Einmalverbrauch), Pflicht-Zeitlimit je Messung, Generatorprüfung (ADR-044, ADR-051), Betriebssperre, Fehlerpolitik (ADR-043). Die Bedingungen werden nur beim Start geprüft; es findet kein Betriebsartwechsel statt.
- **S-06 (Oberfläche, 2026-12-21):** Auch in der Oberfläche ist der Trockenlauf vor dem Messen keine Voraussetzung mehr (die Bedingung `trockenlauf` entfällt aus `messen_voraussetzungen`). Alle übrigen Voraussetzungen und der Bestätigungsdialog mit der Generatorwarnung (S-33) bleiben. Ohne Trockenlauf zeigt der Startdialog Messpunkte und Generator als „unbekannt“ mit der roten Warnzeile; der Trockenlauf bleibt freiwillig und liefert diese Anzeige.

## Begründung
Die Sperren schützten vor einem unbekannten Softwarestand und vor einer ungeprüften ersten Messung. Beide Risiken bleiben durch das Protokoll (Git-Hash, Hinweis), die Freigabe je Durchgang und die weiter geltenden Hardware-Sicherungen (Zeitlimit, Generatorsperre, Betriebssperre) begrenzt. Der Nutzer wertet die schnelle, direkte Messbarkeit höher als die zusätzliche Vorprüfung.

## Konsequenzen
- Weniger Schutz vor einem unbekannten Softwarestand: Wer ein Messprotokoll auswertet, muss den Hinweis `git_dirty` selbst lesen.
- Ohne Trockenlauf prüft niemand die Eingaben der Messreihe vorab; Fehler zeigen sich erst im Scan. Der Trockenlauf bleibt als freiwilliges Werkzeug.
- Direktstart: die Bedingungen (Gerät gestoppt, Meldungen unterdrückt, Generator aus) gelten nur zum Start; ein späterer Zustand wird nicht überwacht.
- Hardwaretest (Prüfanleitung `software/docs/pruefanleitung_skript_messen.md`) steht aus; nie als bestanden melden, bevor der Nutzer ihn bestätigt.
