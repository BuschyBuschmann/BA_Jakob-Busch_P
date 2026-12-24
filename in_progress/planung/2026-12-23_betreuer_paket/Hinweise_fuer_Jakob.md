# Interne Hinweise vor dem Versand (nicht mitschicken)

**Stand:** 2026-12-23. PDF frisch gebaut, 178 Seiten, Hauptteil 77. Seitenangaben „PDF-S.“ sind Seiten im PDF-Betrachter, nicht die gedruckten.

## 1 Anhängen

| Datei | Ort |
|---|---|
| `BA_Rohfassung_2026-12-23.pdf` | dieser Ordner |
| `2026-12-21_skript_funktionsliste.docx` | `in_progress/planung/` |
| `2026-12-03_bedienung_skriptanbindung.docx` | `in_progress/planung/` |
| `2026-12-02_auswertungen_uebersicht.docx` | `in_progress/planung/` |
| Text aus `Begleitschreiben_Betreuer.docx` | dieser Ordner, als Mailtext oder Anhang |

## 2 Vor dem Versand prüfen

- [ ] **Titelblatt (PDF-S. 1):** Name, Betreuer, Nummer, Monat und Jahr stehen noch als `XXX-…` da, das Logo fehlt, und Titel und „Bachelor thesis“ erscheinen auf Englisch. Name, Betreuer, Matrikelnummer und Datum stehen in `in_progress/thesis/projekt/SETTINGS/document_info.sty`. Platzhalter stehen auch in den PDF-Eigenschaften (Titel, Autor). Nach einer Änderung neu bauen und das PDF erneut hierher kopieren.
- [ ] **KI-Erklärung (PDF-S. 3):** Die Tabelle ist leer, der Text versichert aber eine vollständige Kennzeichnung. Vor dem Versand ausfüllen (Quelle `in_progress/ki-nutzung.md`) oder bewusst leer lassen; das Schreiben weist auf die leere Erklärung hin.
- [ ] **KI-Satz und Frage 6 im Schreiben:** Beides ist ein Vorschlag, die Formulierung entscheidest du. Die KI-Kennzeichnung der Rohfassungen steht nur in LaTeX-Kommentaren und ist im PDF nicht sichtbar.
- [ ] **Interne Angaben im PDF:** „Orchestrator“ als Quelle in der Testtabelle (PDF-S. 148), „Assistenzsystem“ (PDF-S. 49), Rechnername des Messrechners (PDF-S. 80, 81, 110, 111, 113, 115), Seriennummer des Impedanzkopfs (PDF-S. 74, 142). Mehrere `TODO`-Texte sind Notizen an dich (PDF-S. 36, 45, 49, 52, 94, 96, 110).
- [ ] **Anhang C** gegengelesen? Er ist eine Rohfassung aus den Laborbüchern. Nach den Korrekturen gab es kein Re-Gutachten, nur eine Stichprobe.
- [ ] **Die drei Word-Dateien** gegengelesen? In `TODO.md` ist das für Funktionsliste und Skript-Übersicht offen. Beide nennen den Stand 21. Dezember; die Funktionsliste bezeichnet den Codestand als „noch nicht committet“, das ist überholt (Commit 7ad8d28).
- [ ] **Anrede und Ton:** Das Schreiben duzt beide Betreuer. Falls das nicht passt, ändern.
- [ ] **Aussagen zum Gerät** im Schreiben mit deiner Erinnerung an die Termine vom 23.11. und 3.12. abgleichen.
- [ ] Bei Änderungen am `.md`: `pandoc Begleitschreiben_Betreuer.md -o Begleitschreiben_Betreuer.docx`.

## 3 Zählung der Marker

`pdftotext BA_Rohfassung_2026-12-23.pdf`, Zeilenumbrüche durch Leerzeichen ersetzt, dann gezählt:

| Marker | Anzahl | Bemerkung |
|---|---|---|
| `[BELEG FEHLT` | 64 | 47 in den Kapiteln 1 bis 6, 17 in den Anhängen; stimmt mit den 64 Befehlen im Quelltext überein |
| `[TODO` | 12 | davon eine im Abstract |
| `[Verweis` | 4 | Foto des Aufbaus, zwei Tabellen mit Messwerten, Text für Anhang A |

`pdftotext -layout` findet nur 60 Belegmarker, weil Tabellenspalten den Text trennen.

## 4 Offene Punkte

**Am Gerät (nichts davon bestätigt)**

- Echte Messung über Oberfläche oder Skript (C7), Anregung im Messweg (A5-3), Probe-Anregung (im Code gesperrt).
- `Settings.Load`, `lade_set_datei` und Betriebsartwechsel unter echter PSV, Generator nach dem Laden, 300-s-Annahme.
- Achsenabgleich nach dem Scan (R-024) und Outlook-Versand (R-025).
- Animation: Sichtprüfung am 23.11. nicht bestanden, nicht wiederholt.
- PSV-Gegenproben zu Dämpfung und Anzeige.

**Vor der ersten Messung mit Anregung**

- Antworten zu Amplitudengrenzen (O16) und Laserregeln; so steht es als deine Zusage in Abschnitt 4.2.
- Schon vor Schritt 1 der Prüfanleitung `software/docs/pruefanleitung_skript_messen.md`, also auch bei Generator aus: Freigabe des Aufbaus für einen Scan einholen.

**Text**

- Umfang: Ziel unter 50 Seiten nicht erreicht (77). Laut Gutachten K3 gehen ohne Substanzverlust höchstens 12 bis 17 Seiten weniger. Weitere Kürzung erst nach der Antwort.
- Anhang C: Doppelung zu Anhang G.9, Datensicherung vom 3.12., Fotos vom 2.11., `/german` in Anhang F.
- Anhang A enthält nur einen Platzhalter, der englische Abstract fehlt.
- Sechs ADR sichten (042 bis 044, 048 bis 050), danach die Zusätze „nicht gesichtet“ entfernen.
- Deine Entscheidungen: Leitfrage in 1.2, Zielerreichung in 6.1, Größe der Messreihe und Streuungsgrenze in 5.5.
- Volltexte beschaffen (Liste in `in_progress/literatur/leseliste.md`) und die Handbuchstelle zur 10-V-Grenze nachtragen.

**Tests**

- 5244 bestanden, einer übersprungen, 93,29 % Abdeckung (23.12.). Rund 900 Tests mit Oberflächen-Marker liefen nicht mit, weil dieser Lauf in der Cloud-Umgebung hängt.
- Die vier roten Darstellungstests sind seit dem Testfix behoben. In `TODO.md`, Abschnitt 4b, steht die alte Zeile noch als offen.

**Weitere Fragen an Daniel und Florian (bewusst nicht im Schreiben)**

- Weiterverwendung am Institut (F18), Vorlage und Logo (F13, F14), englischer Abstract, Abgabetermin (F1).
- Prüflingsmasse, Polarität von Ref1 (M8), 3D-Abgleich Index 0 und 2, `.svd` mit Zeitdaten.

**Quellen:** `TODO.md`; Laborbuch 2026-11-23, 2026-12-03, 2026-12-22 (Kürzung K0 bis K3 mit Gutachten K3, Darstellungstests), 2026-12-23 (Standardlauf); `in_progress/ki-nutzung.md`.
