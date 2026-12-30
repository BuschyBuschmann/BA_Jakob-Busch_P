# ADR-061: Generatorabsicherung bei Messungen über die Oberfläche

**Datum:** 2026-12-30 · **Status:** angenommen (Nutzerentscheid vom 2026-12-30); Gerätetest offen
**Bezug:** R-092, R-090, R-001; ändert S-33 (`in_progress/planung/2026-12-21_sperren_entscheidungen.md`) und ersetzt den Satz „Die Oberfläche bleibt unverändert“ aus ADR-051; ADR-059, ADR-060; Paket FINAL-SW-4

## Kontext
Bei aktivem Generator in der `.set` warnte die Oberfläche nur (S-33). Das Review vor der Auslieferung zeigte an der COM-Nachbildung, dass dort auch die feste Grenze von 10 V nicht galt (12 V liefen durch) und nach dem Scan nicht geprüft wurde, ob der Generator aus ist. Skript und Probe-Anregung hatten beide Prüfungen.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Absicherung wie im Skript | gleiche Regeln auf allen Wegen, schützt auch den Prüfling | größerer Umbau, zusätzliche Eingabe beim Start |
| nur über 10 V verweigern | kleine Änderung | schützt nur den Generator, keine Prüfung nach dem Scan |
| nur warnen, Amplitude anzeigen | keine Verhaltensänderung | Schutz hängt allein am Lesen der Warnung |

## Entscheidung
Der Startdialog zeigt je Messung Generatorstand, Amplitude und Offset. Bei aktivem Generator ist eine Amplitudengrenze Pflicht (kein vorbelegter Wert, höchstens 10 V, die Konfiguration kann nur senken). Bei unbekanntem Stand darf das Feld leer bleiben; dann ist keine Anregung vorgesehen. Vor jedem Scan liest die Software den Generator zurück und verweigert, wenn Amplitude plus Betrag des Offsets über der Grenze liegt, keine Grenze angegeben oder der Stand nicht lesbar ist. „Bei Fehler überspringen“ umgeht die Verweigerung nicht. War der Generator bei der Prüfung vor dem Scan aktiv, prüft sie nach Ende, Abbruch, Zeitlimit oder Fehler, ob er aus ist; sonst folgt `GERAET_UNKLAR` mit Alarm.

## Begründung
Entscheidung des Nutzers in Kenntnis der Lücke. Der Code ist mit dem Skriptweg gemeinsam; Whitelist und Richtlinie sind unverändert.

## Konsequenzen
Sind die Generatoreigenschaften an der PSV nicht lesbar, sind Messungen über die Oberfläche gesperrt; das ist am Messrechner früh zu prüfen. Ein Trockenlauf vorab macht den Generatorstand im Startdialog bekannt.
