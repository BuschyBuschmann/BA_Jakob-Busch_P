# ADR-034: Einstellungskatalog statt Erweiterung des `Editor`

**Datum:** 2026-12-04 · **Status:** vorgeschlagen durch Plan, vom Nutzer mit dem Plan freigegeben
**Bezug:** R-090, O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`), PL-090 (`in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`), Laborbuch 2026-12-04_R090-analyse-konzept-plan

## Kontext
Die Oberfläche und das Skript sollen alle PSV-Messeinstellungen setzen und lesen (R-090). Bisher sind vier Schlüssel fest verdrahtet (`adapter.py:170`). Die Einstellungen sind nicht gleichartig: Bool-Werte, Enum-Stufen, Kanaltabellen mit Kanalindex und Abhängigkeiten zwischen Feldern (Modus, Bandbreite, Linien, Von/Bis, Vibrometerbereich). Oberfläche und Skript sollen dieselbe Fachlogik nutzen.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Datengetriebener Einstellungskatalog (Schlüssel → Gruppe, Property, Konverter, Kanalindex, Staging, Schreibrecht, Leserecht) | Eine Fachlogik für Oberfläche und Skript; Adapter bleibt dünn; neue Einstellungen als Katalogeintrag | Mehr Aufwand am Anfang (Katalog, Tests) |
| Aufbohren des `Editor` (bestehende Oberflächenklasse erweitern) | Vorhandener Code wird weiterverwendet | Bool, Kanaltabellen und Abhängigkeiten passen nicht zum Modell des `Editor` (O15 Abschnitt 6) |

## Entscheidung
Ein datengetriebener Einstellungskatalog ersetzt die vier festverdrahteten Schlüssel. Oberfläche und Skript nutzen dieselbe Fachlogik in `ablauf/`; der Adapter bleibt dünn. Die Oberfläche wird als neues Reiter-Widget gebaut, `editor.py` wird nicht aufgebohrt.

## Begründung
Im Plan (PL-090, Einleitung „Ansatz“) begründet: Die Felder unterscheiden sich in Typ, Kanalbezug und Abhängigkeiten, die der Katalog einheitlich beschreibt. Der `Editor` passt nach O15 Abschnitt 6 nicht zu diesen Eigenschaften.

## Konsequenzen
- Paket M1 legt Typen (Bool, Enum, Anzeige nur Lesen), Kanalschlüssel `kanal.<i>.<feld>` und die Abhängigkeitsreihenfolge fest.
- Paket M2 (Adapter und Whitelist) und M4 (Ablauf und Skript) bauen darauf auf; M6 ist das neue Oberflächen-Widget.
- Für die Thesis: Begründung der Architektur in Kapitel 4; Alternative „Editor“ als verworfene Option.
