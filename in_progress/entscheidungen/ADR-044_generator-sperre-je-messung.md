# ADR-044: Generator-Sperre je Messung, fail-closed, nur „aus“

**Datum:** 2026-12-16 · **Status:** angenommen (vorläufige Phase A5; Anregung aus dem Skript bleibt gesperrt bis O16 und Laserregeln geklärt, eigenes Paket A5-3; ergänzt durch ADR-051, 2026-12-21: Die Verweigerung gilt weiter für jede Messung ohne erklärte Anregung, eine erklärte Anregung im Messweg regelt ADR-051). Nur im Simulator getestet, am Gerät nicht bestätigt.
**Bezug:** R-081, R-092, O16, ADR-035, ADR-037, ADR-042, Plan `in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` (Abschnitt 1 Befund 4, Abschnitt 6, Frage Q1), SK-3 (Bedingung b), `software/docs/skript.md` Abschnitt 13, Commit 25f8e34 (A5-1)

## Kontext
`ScanEx` startet einen in der `.set` aktiven Generator selbst ([HB] 8-3). Der Kern sperrte das bisher nicht; nur die Oberfläche warnt (SK-3 B2). `GeneratorStand` enthält die Amplitude, aber keinen Offset; ob der Offset lesbar ist, ist offen (O16). Die Amplitudengrenze (O16) hat in keiner Konfiguration einen Wert; der Nutzer nannte am 2026-12-16 10 V als Generatoreinstellung, eingetragen und freigegeben ist nichts. Laserregeln für den Scan selbst sind offen (Plan Q8).

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Ganzes Paket A5 wartet auf O16 (Plan Q1, Alternative) | Anregung gleich mit Grenze | R-081 ohne Anregung wäre verzögert; O16 und Laserregeln nicht in Reichweite |
| Aktiven Generator mit Grenze und Rücklesen zulassen (Phase A5-3) | deckt R-081 „Generator darf aus dem Skript angeregt werden“ | braucht O16-Wert, lesbaren Offset, Laserregeln und Erklärung im Freigabe-Objekt |
| Generatorprüfung nur in der Oberfläche (Stand vorher) | keine Kernänderung | Skriptweg hat keine Warnzeile; Generator könnte unbemerkt ausgeben |
| fail-closed vor jedem Scan: nur gelesen „aus“ erlaubt den Scan | kleinste sichere Lösung ohne unbekannte Grenzwerte | R-081 zunächst nur ohne Anregung |

## Entscheidung
Phase A5 fail-closed, gelesen frisch **vor jedem Scan** im Geräte-Thread (wirkt auch auf nachträglich geänderte Einträge):
- Nur „unbedenklich“ erlaubt den Scan: Generator 1 ausdrücklich nicht aktiv, `GeneratorsOn` nicht `True`, höchstens ein Generator.
- Aktiv, unbekannt (nicht lesbar, `aktiv` unbekannt), mehr als ein Generator: Fehlerart `VERWEIGERT` (hält immer an, daher Abbruch nach ADR-043).
- Es gibt **kein** Anregungsfreigabefeld und keinen Offset im Prüfentscheid; `generator_amplitude_max_v` bleibt ohne Wert (nichts eintragen).
- Eine Anzahl von 0 Generatoren (`Count = 0`) wird laut Auftrag des Orchestrators verweigert, weil dann `aktiv` nicht als „aus“ gelesen ist (im Code über den unbekannten Zustand; in diesem Paket nicht eigens am Code nachgeprüft).
- Anregung, Laser und Probe aus dem Skript bleiben gesperrt; Phase A5-3 (aktiver Generator mit Grenze, zurückgelesener Amplitude und Offset, ausdrückliche Erklärung im Freigabe-Objekt, über die bestehende Sperre ADR-035/037) folgt erst nach O16 und Laserregeln mit eigenem Plan.

## Begründung
SK-3 empfahl bis zur Klärung von F1 bis F3 Skript-Messen nur ohne Anregung (Generator unbedenklich, Shaker getrennt). fail-closed ist die einzige Lösung, die ohne unbekannte Grenzwerte auskommt; ein Raten fehlender Werte (Grenze, Offset) wird vermieden.

## Konsequenzen
- R-081 ist zunächst nur mit Generator aus erfüllbar; die Anregung aus dem Skript bleibt offen (A5-3, O16, Laserregeln).
- Bei der Prüfung am Gerät muss der Shaker getrennt und der Verstärker aus sein, da bei Versagen der Verweigerung `ScanEx` einen aktiven Generator selbst startete (Prüfanleitung).
- Der Offset ist nicht lesbar; das Risiko trägt die spätere Phase.
- Ob Laserregeln für den Scan selbst gelten (Plan Q8), ist vor dem Gerätetest zu klären.
