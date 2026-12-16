# ADR-041: Vergleichsjob in `auswertung/jobs.py` statt über die `sitzung`-Fassade

**Datum:** 2026-12-11 · **Status:** angenommen (Nutzerentscheidung, Architekturkorrektur im Design-Brief B1 freigegeben)
**Bezug:** R-075, R-076 (Kennwerttabelle, MAC-Vergleich), Design-Brief `in_progress/planung/2026-12-11_B1_design-brief-ansicht6-vergleich.md` (Abschnitt Architektur, UI-18), Laborbuch `2026-12-16_b1-ansicht6-vergleich`, Commit 8fddd61

## Kontext
Die Ansicht 6 „Vergleich“ berechnet Kennwerttabelle und MAC-Matrizen für 2 bis 3 Messungen im Hintergrund (Nutzerentscheidung). Der Auftrag muss dafür:
- Messdaten laden und rechnen, ohne den GUI-Thread zu blockieren,
- abbrechbar sein,
- Qt-frei bleiben, damit der Hintergrundprozess nicht Qt importiert (Startzeit, Importtest),
- die bestehende Importrichtung einhalten: `gui/` importiert `auswertung/` nur über `jobs` und Datentypen; `tests/gui/test_gui_einstieg.py` (UI-28) verbietet `QThread`.

Die Fassade `sitzung.py` kennt das Paket `auswertung` nicht. Für den Reiter „Auswerten“ gilt bereits die direkte Abhängigkeit auf `auswertung.*` und `hintergrund` (`gui/auswerten_reiter.py`, Auftrag `pruef_job` über `self._ausfuehrer.starte`).

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Vergleichsjob über die `sitzung`-Fassade (neue Methode in `sitzung.py`, die `auswertung` aufruft) | Einheitlicher Einstiegspunkt für die GUI | `sitzung.py` müsste `auswertung` importieren; die Fassade kennt es heute nicht. Die Importrichtung und der Test UI-28 müssten angepasst werden. Der Job hätte keinen fachlichen Bezug zur Sitzung (Messung, Durchgang). |
| Job in einem GUI-Modul mit `QThread` | Üblich in Qt-Anwendungen | Verboten durch `test_gui_einstieg` (UI-28); Berechnung im Qt-Prozess statt im abbrechbaren Hintergrundprozess |
| **Gewählt:** Job in `auswertung/jobs.py` (Funktion `vergleich_job`, Ergebnistyp `VergleichErgebnis`), gestartet über `hintergrund.ProzessAusfuehrer.starte` im `spawn`-Prozess | Gleiches Muster wie vorhandene Jobs `lese_job`, `pruef_job`, `export_job`; Qt-frei; GUI importiert nur `jobs` und Datentypen; Abbruch über `auftrag.abbrechen()` | Die GUI muss den Job-Lebenszyklus selbst über den bestehenden `QTimer`-Slot `_abfrage` abfragen; die Fassade `sitzung` wird für diese Funktion umgangen |

## Entscheidung
1. Der Vergleichsjob liegt in `software/src/ldv_automation/auswertung/jobs.py` als Modulfunktion `vergleich_job` mit einfachen, pickle-baren Argumenten (Pfade als Text). Er liefert `VergleichErgebnis` samt Eingabestempel.
2. Die Oberfläche startet ihn über `ProzessAusfuehrer.starte` im `spawn`-Prozess. Kein `QThread`.
3. Ergebnisse liest die GUI nur im bestehenden `QTimer`-Slot `_abfrage` im GUI-Thread.
4. Die Fassade `sitzung.py` bekommt keine Methode für den Vergleich.

## Begründung
- Die Importrichtung ist durch die Tests UI-28 (`test_gui_einstieg.py`) und `tests/test_importrichtung.py` festgelegt. Eine Fassade-Methode hätte `sitzung` gegen diese Richtung an `auswertung` gekoppelt.
- Das Muster `pruef_job` und `export_job` ist vorhanden und getestet. Ein eigener Weg wäre zusätzlicher, ungetesteter Aufbau.
- Ein Prozess je Auftrag erlaubt „Abbrechen“ per `terminate`, ohne Zustand im GUI-Prozess zu hinterlassen.
- Belege: Design-Brief B1, Abschnitt Architektur und Thread-Sicherheit; Umsetzungsbericht B1 (Code-Review FREIGABE MIT AUFLAGEN; Design-Abnahme ABGENOMMEN MIT AUFLAGEN; Tests siehe Laborbuch `2026-12-16_b1-ansicht6-vergleich`).

## Konsequenzen
- **Software:** `sitzung.py` bleibt ohne `auswertung`-Abhängigkeit. Die GUI-Ansicht 6 importiert `auswertung/jobs` und den Datentyp `VergleichErgebnis`.
- **Tests:** Der Test UI-28 und der Importrichtungstest bleiben die Wächter dieser Entscheidung. Subprozess-Importtests mit `python -I` waren unter `/usr/local/bin/python` rot und unter `.venv/bin/python` grün (Laborbuch `2026-12-16_b1-ansicht6-vergleich`, Probleme).
- **Thesis:** Kapitel zur Architektur der Oberfläche (Trennung Rechnung, Oberfläche und Hintergrundprozess), vorläufig.
- **Künftige Jobs:** Neue rechenintensive Auswertungen folgen demselben Muster in `auswertung/jobs.py`, sofern kein Grund dagegen besteht.
