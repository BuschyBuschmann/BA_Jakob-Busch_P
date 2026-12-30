# ADR-059: Probe-Anregung mit Pflichtgrenze je Start und ohne Laserprüfung

**Datum:** 2026-12-29 (Entscheidung des Nutzers vom 2026-12-21) · **Status:** angenommen (S-40, S-41); Wortlaut dieser ADR vom Nutzer noch nicht gesichtet; Gerätetest offen
**Bezug:** R-092; ADR-035, ADR-036, ADR-037, ADR-051; `in_progress/planung/2026-12-21_sperren_entscheidungen.md`; Paket FINAL-SW-1

## Kontext
Die Probe-Anregung war in jedem Produktivweg gesperrt: Der Haken für eine Messpunkt- und Laserprüfung war nie eingebunden, und ohne konfigurierte Amplitudengrenze blieb der Start zu.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Pflichteingabe der Grenze je Start, keine Laserprüfung | bewusste Entscheidung bei jedem Start, kein versteckter Wert | die Software erkennt nicht, ob der Laser am angegebenen Punkt steht |
| Grenze nur aus der Konfiguration | einmalig einzutragen | Wert gerät aus dem Blick |
| Standardwert | bequem | nicht begründbar, vom Nutzer ausgeschlossen |
| Laser-Haken behalten | zusätzliche Prüfung | Regeln dafür liegen nicht vor, Funktion bliebe unbenutzbar |

## Entscheidung
Der Nutzer gibt bei jedem Start eine Amplitudengrenze ein (Oberfläche: leeres Pflichtfeld; Skript: Pflichtparameter `amplitude_max_v`): endlich, größer 0, höchstens 10 V (feste Obergrenze im Code). Ein Wert `generator_amplitude_max_v` in der Konfiguration kann die Grenze nur senken, nie ersetzen; im Repository ist keiner eingetragen. Die Laserprüfung entfällt ersatzlos. Die Software setzt Laser und Messpunkt weiterhin nie; beides stellt der Nutzer in PSV ein.

## Begründung
Entscheidung des Nutzers. Zeitlimit, Rücklesen des Generators, Betriebsart, Betriebssperre und Stoppweg bleiben unverändert.

## Konsequenzen
Skripte mit `probe()`/`probe_start()` brauchen den neuen Pflichtparameter. Ob PSV den Generator ohne gewählten Punkt startet, ist am Gerät zu prüfen; falls nicht, wird ein Standardpunkt als eigenes Paket nachgerüstet.
