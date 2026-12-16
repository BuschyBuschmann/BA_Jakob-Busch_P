# 2026-12-16 – B1 Ansicht 6 „Vergleich“ (R-075 Kennwerttabelle, R-076 MAC: GUI)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (B1); R-075, R-076; Design-Brief `in_progress/planung/2026-12-11_B1_design-brief-ansicht6-vergleich.md` (UI-1 bis UI-19, vom Nutzer freigegeben); ADR-041 (Vergleichsjob in `auswertung/jobs.py`); Vorgänger: Funktion nach FG-05 in Commit afea7f2 (Laborbuch `2026-12-10_R075-R076-kennwerte-mac`)
**Commit:** 8fddd61 (Code-Stand vor diesem Eintrag; „feat(R-075/R-076): Ansicht 6 Vergleich (Kennwerte und MAC) mit Hintergrundjob“)
**Beteiligt:** software-engineer (sonnet) für Umsetzung; ui-designer (sonnet) für Design-Brief und Design-Abnahme; reviewer (sonnet) für Code-Review; Nutzer (Entscheidungen, siehe unten); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Die GUI-Anbindung von R-075 und R-076 umsetzen, die im Gesamtplan als offenes Folgepaket stand (Widget bzw. Hintergrundjob, Entscheidung Ansicht 6 oder Dialog).
- Nutzerziel laut Brief: 2 bis 3 geladene Messungen wählen, „Berechnen“ starten, Kennwerte je Mode nebeneinander lesen und den MAC je Messungspaar ablesen. Keine Bewertung, keine Schwelle, die FG-05 nicht festlegt.

## Vorgehen
1. Nutzerentscheidungen vor dem Brief:
   - Auswertung in neuer Ansicht 6 statt in einem eigenen Dialog.
   - Berechnung im Hintergrund.
   - Kein Export.
   - Passpunkte, Kanalpaar und Quelle kommen aus den vorhandenen Einstellungen und werden nur als Textzeile angezeigt.
   - Ergebnis bleibt bei Wechsel der Auswahl als „veraltet“ stehen.
   - Der Job liegt in `auswertung/jobs.py` statt in der `sitzung`-Fassade (Architekturkorrektur, freigegeben; ADR-041).
2. Design-Brief durch ui-designer (sonnet): Grunddesign, dann Brief, jeweils vom Nutzer freigegeben (UI-1 bis UI-19).
3. Umsetzung durch software-engineer (sonnet), Commit 8fddd61 (17 Dateien, 3002 Zeilen eingefügt, 21 entfernt):
   - Hintergrundjob `vergleich_job` und Ergebnistyp `VergleichErgebnis` in `auswertung/jobs.py`. Qt-frei, Start über `ProzessAusfuehrer` im `spawn`-Prozess, kein `QThread`, Abbruch möglich, SHA-256-Prüfung der Eingaben (fail-closed).
   - Neue Ansicht 6, Umschalten mit Strg+6. Die Ansicht ersetzt die Zonen AD und AE. Links die Einstellspalte (340 px) mit Messungen (2 bis 3, Bezug ist die erste gewählte Messung), Parametern und Knöpfen „Berechnen“ und „Abbrechen“ (Alt+A; der Brief hatte Alt+B doppelt belegt). Rechts Hinweisband, Fortschrittszeile und Reiter „Kennwerte“ | „MAC“.
   - Parameter: „Δf_tol als Faktor“ (Standard 2), „MAC-Warnung unter N Punkten“ (Standard 10). Beide als Vorgabe gekennzeichnet, nicht belegt, einstellbar.
   - Zustände: leer, läuft, fertig, Fehler, abgebrochen, veraltet. Unbestimmte Fortschrittsleiste mit Sekundenzähler.
   - Neue Dateien `gui/anzeige_vergleich.py` und `gui/vergleich_seite.py`. Die feste Spalte „Nr“ ist ein Overlay (`FesteSpalteBereich`).
   - Hinweis v5 je Paar und je Seite. MAC-Köpfe heißen „Mode n“ und haben keinen Sortierpfeil.
4. Code-Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN, nur MINOR.
5. Design-Abnahme durch ui-designer (sonnet): ABGENOMMEN MIT AUFLAGEN.
6. Alle MINOR- und NITPICK-Befunde der Entscheidung wurden behoben. Kein Re-Review, da keine BLOCKER oder MAJOR offen waren.

## Ergebnis
- Umgesetzt: Ansicht 6 „Vergleich“ mit Hintergrundjob, Kennwerten und MAC je Messungspaar.
- Dateien: `software/src/ldv_automation/auswertung/jobs.py`, `gui/anzeige_vergleich.py` (neu), `gui/vergleich_seite.py` (neu), `gui/auswerten_reiter.py`, `gui/anzeige_auswerten.py`, `gui/anzeige_aktionen.py`, `gui/daten_auswerten.py`, `gui/daten_vergleich.py`, `gui/tabellen_auswerten.py`, `gui/stil.py`, `gui/tokens.py`. Tests: `software/tests/auswertung/test_aw_vergleich_job.py` (neu), `software/tests/gui/test_gui_vergleich.py` (neu), `software/tests/gui/test_gui_anzeige_vergleich.py` (neu), `test_aw_daten_vergleich.py` und `test_gui_anzeige_auswerten.py` (angepasst).
- Nicht enthalten: Export, Diagramme, Urteile oder Ampeln.

## Verifikation
Die folgenden Angaben stammen aus dem Umsetzungsbericht des software-engineer. Ich habe die Tests für diesen Eintrag nicht erneut ausgeführt.
- Standardlauf: 4735 bestanden, 1 übersprungen, Abdeckung 93,43 %. Danach wurde ein veralteter Test angepasst (Zeile wird jetzt als Mode geführt).
- GUI und Integration offscreen: 865 bestanden, 1 Fehlschlag (Fokus der Tabelle „Nr“). Der Fehler wurde korrigiert.
- Nach den beiden letzten Korrekturen nur gezielte Nachprüfung: `test_gui_auswerten_t4` (39 bestanden) und `ui_16`/`ui_17` (5 bestanden). **Es gab keinen erneuten Gesamtlauf nach diesen Korrekturen.**
- Code-Review FREIGABE MIT AUFLAGEN, Design-Abnahme ABGENOMMEN MIT AUFLAGEN, alle MINOR behoben.
- Der echte `ProzessAusfuehrer`-Pfad wurde vom Reviewer manuell, nicht als automatisierter Test, mit derselben Datei zweimal durchlaufen (8,3 s, MAC-Matrix 111 × 111).
- Am Gerät ist nichts bestätigt.

## Nicht geprüft
- Der echte `ProzessAusfuehrer`-Pfad mit zwei verschiedenen echten `.svd`-Dateien in einem Test. Geprüft wurde nur mit derselben Datei zweimal.
- Darstellung und Rendering bei 125 % Systemschrift am Messrechner.
- Mausklick auf eine Zelle im Overlay „Nr“.
- Animation beim Wechsel von Ansicht 4 zu Ansicht 6.

## Probleme und verworfene Ansätze
- Der Design-Brief hatte Alt+B doppelt belegt. Abbrechen liegt jetzt auf Alt+A.
- Ein Test prüfte die Anzeige noch als Zeile. Nach der Umstellung auf Mode wurde er angepasst.
- Der GUI-Test zum Fokus der Tabelle „Nr“ schlug fehl. Korrigiert, danach nur gezielt geprüft (siehe Verifikation).
- Umgebungshinweis: Die Subprozess-Importrichtungstests mit `python -I` sind mit `/usr/local/bin/python` rot und mit `.venv/bin/python` grün.

## Vorschläge für KONVENTIONEN.md (nicht übernommen, nur zur Entscheidung durch den Nutzer)
- „Alt-Kürzel pro Seite eindeutig vergeben.“
- „Testlauf mit `.venv/bin/python` ausführen.“

## Offene Punkte
- **Sichtprüfung Nutzer:** Ansicht 6 bei 125 % Systemschrift am Messrechner (Rendering, Layout, feste Spalte „Nr“).
- **Test mit zwei echten Messungen:** echter `ProzessAusfuehrer`-Pfad mit zwei verschiedenen `.svd`-Dateien.
- **Gesamtlauf:** Ein Standardlauf nach den letzten Korrekturen fehlt noch.
- **Mausklick und Animation 4 zu 6:** nicht geprüft (siehe oben).
- **R-075/R-076, Rest:** FG-03-Nachtrag (N5), Kopf von FG-05 aktualisieren, Volltexte für die hermitesche MAC-Form und den Faktor 1/N (Allemang/Brown 1982, Allemang 2003, ECSS-E-ST-32-11C) nach `Input/literatur/`.

## Thesis-Bezug
- Kapitel 4.4 (vorläufig, laut `in_progress/anforderungen/nachverfolgung.md`) für Kennwerte und MAC. Kapitel zur Oberfläche für Ansicht 6 und den Hintergrundjob.
- Entscheidungsgrundlage: ADR-041 (Vergleichsjob in `auswertung/jobs.py`).
