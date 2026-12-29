# ADR-055: Hintergrundweg der PSV-Prozessprüfung in der Oberfläche

**Datum:** 2026-12-29 · **Status:** angenommen (Umsetzung freigegeben 28.12., ADR-Anlage 29.12.); Gerätetest offen
**Bezug:** GUI #11 (PLAN-REST-3), R-002, ADR-022, ADR-033, ADR-051; REV-REST-3; `software/docs/pruefanleitung_psv_prozesspruefung.md`

## Kontext
`hauptfenster.py::_start` rief `pruefe_psv_prozesse` synchron im GUI-Thread, `Sitzung.starte` prüfte danach noch einmal. `tasklist` hat eine Zeitgrenze von 5 s; die tatsächliche Dauer am Messrechner ist nicht gemessen. Die Prüfung ist reine Warnung (R-002), nie eine Sperre.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| V1 spawn-Prozess über `ldv_automation.hintergrund` mit Gesamtfrist 8 s | folgt ADR-022 und der KONVENTIONEN-Vorgabe „nie `QThread`“, GUI bleibt bedienbar, eine Prüfung statt zwei | Windows-`spawn` am Gerät nicht gemessen |
| V2 nicht blockierendes `Popen` mit `QTimer` | schlank | Ausnahme von der KONVENTIONEN-Regel nötig |
| V3 kürzere Zeitgrenze | minimaler Eingriff | blockiert weiter, verhindert die Prüfung bei langsamer Liste |
| V4 Ergebnis zwischenspeichern (Takt-Cache) | kein erneuter Aufruf | Ergebnis kann veralten |

## Entscheidung
V1. Die Prüfung läuft im Hintergrundprozess (`gui/psv_pruefung.py`, Frist `PSV_PRUEFUNG_FRIST_S = 8.0`), während der Prüfung steht „Prüfe PSV-Prozesse …“ in der Statuszeile und der Start ist gesperrt. Das Ergebnis (PIDs vom Klick) geht an `Sitzung.starte(..., psv_prozesse=…)`, die Sitzung prüft dann nicht erneut. Frist, Jobfehler oder Startfehler ergeben „nicht lesbar (Grund)“ und dieselbe Warnung wie bisher. Hat sich der Zustand während der Prüfung geändert (Betriebsart, Kennung, Verbindung, Startvorschau, Gerätestand), erscheint kein Startdialog, sondern die Meldung „Der Zustand hat sich während der Prüfung geändert. Bitte den Start erneut auslösen.“ (Nutzerentscheid 29.12.). Die Bindung (`erwartete_betriebsart`, `erwartete_kennung`) bleibt am Klick.

## Begründung
Konforme Hintergrundrechnung ohne neue Ausnahme; Sicherheitskette (Whitelist, Freigabe, Betriebssperre) unverändert. Review: Reentranz, Modal-Guard, Schließen, Frist und Fehlerpfade geprüft; kein Dauerfehlalarm in 300 Takten mit echter Sitzung.

## Konsequenzen
Das Skript prüft weiter zweimal (Vorprüfung und `starte`; Nutzerentscheid: nur dokumentieren, `docs/skript.md`). Am Messrechner `tasklist`-Dauer und Windows-`spawn` messen; ist der Hintergrundweg dort spürbar langsamer als der alte synchrone Aufruf, ist V2 die Alternative.
