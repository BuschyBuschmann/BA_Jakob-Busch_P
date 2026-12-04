# 2026-12-04 – R-090 bis R-092: Analyse, Konzept und Plan

**Art:** Eigene Entscheidung; Arbeitspaket (Analyse, Konzept, Plan)
**Paket/Bezug:** O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`), UI-K1 (Grunddesign und Brief), PL-090 (`in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`), ADR-034, ADR-035, ADR-036, R-090, R-091, R-092
**Commit:** 
**Beteiligt:** software-engineer (sonnet) für Analyse O15 und Plan PL-090; ui-designer (sonnet) für Grunddesign und Brief UI-K1; Nutzer (Entscheidungen und Freigaben); Orchestrator

## Ziel
Vor der Umsetzung von R-090 (alle PSV-Messeinstellungen in Oberfläche und Skript), R-091 (.set laden oder neu erstellen) und R-092 (Probe-Anregung) klären, welche Einstellungen per COM schreibbar und lesbar sind, einen Oberflächenentwurf abstimmen und einen Umsetzungsplan mit Freigabe erstellen.

## Vorgehen
1. Analyse O15: Prüfung, welche PSV-Einstellungen über die COM-Schnittstelle schreibbar bzw. nur lesbar sind (Analyse vom 2026-12-03).
2. Grunddesign und Design-Brief der Oberfläche UI-K1 durch den ui-designer; Freigabe durch den Nutzer.
3. Umsetzungsplan PL-090 (Planungspaket, kein Code) mit Paketen M0 bis M11, Sicherheitskonzept Generator und Dokumentänderungen; Freigabe durch den Nutzer.
4. Entscheidungen des Nutzers am 2026-12-04:
   - Nur Modus FFT.
   - Fensterparameter nur aus der .set-Datei übernehmen (nur lesen).
   - Am Vibrometer nur Messbereich und Trackingfilter schreibbar.
   - Generator-Schreibzugriffe nur vor `GeneratorsOn` im Anregungsfenster; kein Nachstellen bei laufender Ausgabe.
   - Messpunkt der Probe wird in unserer Oberfläche gewählt (der Laser fährt; Laserregeln offen).
   - Anregung gesperrt bis O16 (Amplitudengrenzen) geklärt ist.
   - `git_dirty` sperrt auch den Oberflächen-Button.
   - `KONVENTIONEN.md` um die Regel zu schreibenden COM-Operationen ergänzt.
5. Plan freigegeben mit Modellzuordnung: sonnet für die Umsetzungen, opus nur für das Review von M2, M8 und M9, haiku für die Dokumentation.
6. Entscheidungen als ADR-034 (Einstellungskatalog statt Erweiterung des `Editor`), ADR-035 (Anregungsfenster und Zustandsmaschine) und ADR-036 (optionale .set und Protokoll-Schema 4) angelegt, Status „vorgeschlagen durch Plan, vom Nutzer mit dem Plan freigegeben“. ADR-037 (Vibrometer-Weg) ist nicht angelegt; die Entscheidung hängt von M0 ab.

## Ergebnis
- Analyse O15 und Konzept (Grunddesign und Brief UI-K1) vom Nutzer freigegeben.
- Plan PL-090 mit Paketen M0 bis M11 vom Nutzer freigegeben. Paket M0 (Messrechner, nur lesen) ist der erste Schritt, M1 (Katalog und Domäne) läuft parallel.
- Statuszeilen R-090, R-091 und R-092 in `TODO.md` auf „in Arbeit“ gesetzt; Nachverfolgungsmatrix auf Stand „offen“ mit Verweis auf Plan und Brief.
- Offene Punkte: Vibrometer-Weg und Filter-ProgID (M0), Amplitudengrenzen (O16), Laserregeln, Frage, ob `Stop()` den Generator abschaltet (V7).

## Verifikation
Keine Code-Änderung in diesem Eintrag. Die Freigaben erfolgten durch den Nutzer am 2026-12-04. Die Planannahmen (Aufwand, Reihenfolge) sind nicht am Gerät geprüft; laut Plan kann M0 sie verschieben.

## Probleme und verworfene Ansätze
- Beide Pakete UI-K1 und PL-090 brachen zunächst durch ein API-Limit ab und wurden anschließend fortgesetzt.
- Alternative „Aufbohren des `Editor`“ verworfen: Bool-Werte, Kanaltabellen und Abhängigkeiten passen nicht (O15 Abschnitt 6, zitiert im Plan PL-090).

## Offene Punkte
- M0 am Messrechner (nur lesen) durch Jakob.
- O16 (Amplitudengrenzen) und Laserregeln an Daniel und Florian.
- ADR-037 (Vibrometer-Weg) nach M0.
- Vorschlag zu `KONVENTIONEN.md` aus dem Plan: Nutzerentscheidung ist laut Eingabe getroffen; Umsetzung in der Datei ist vom Orchestrator zu prüfen.
- Nachverfolgungsmatrix R-090 bis R-092: Umsetzung und Test folgen mit den Paketen.

## Thesis-Bezug
Kapitelzuordnung noch nicht festgelegt (`in_progress/kapitel-map.md` prüfen). Entscheidungen ADR-034 bis ADR-036 als Grundlage.
