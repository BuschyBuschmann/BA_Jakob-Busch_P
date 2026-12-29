# To-dos und nächste Schritte

Zentrale Übersicht über offene Aufgaben der Bachelorarbeit. Wird nach jedem Arbeitsschritt
und jedem Betreuertermin aktualisiert. Details stehen in den verlinkten Dateien.

**Stand:** 2026-12-29 (Abschnitt 4d: Pakete #13, Stufe-2-Export, #11 und Sammelkorrekturen, nicht committet; Abschnitt 4c: Gesamtreview und Korrekturen vom 24./25.12.; Abschnitt 4b: Stand 21./22.12.; Gesamtreview 24./25.12. committet in 328cc1f)
**Nächster fester Termin:** noch nicht festgelegt. Messrechner-Termin 03.12. durchgeführt (Wheel 0.3.0, Build 01a0ef9; Laborbuch `2026-12-03_messrechner-skript-bandbreite`), Gespräch mit Florian (`2026-12-03_betreuergespraech-florian`), Entscheidungen (`2026-12-03_entscheidungen-anforderungen`). Daten vom 03.12. sichert Jakob am Montag 07.12.

**Reihenfolge laut Florian/Jakob (03.12.):** 1. Messsoftware plus Skript fertigstellen (R-090 alle Messeinstellungen, R-092 Probe-Anregung, R-019 Fehlerverhalten, R-081 Skript-Messung), parallel 2. Auswertung (R-058 Vergleich bis 3 Messungen, R-075 Kennwerttabelle, R-076 MAC, dann R-070 lokales Koordinatensystem), 3. E-Mail/Webex (R-025), 4. Jupyter-Bericht (R-074), danach die Recherche-Ergänzungen (AW-F1).

**Nächste Schritte (Stand 2026-12-17):** A8 R-024 Abgleich der Frequenzachse nach dem Scan im Simulator umgesetzt (8497183, Review FREIGABE MIT AUFLAGEN, Korrektur A8-K1), am Gerät offen (Prüfanleitung `software/docs/achsenabgleich.md`, COM-Einheit `SampleResolution`); A5 R-081 im Simulator umgesetzt (25f8e34, eee52ca), am Gerät offen (C7, Installationsart klären); A5-3 und M11 zurückgestellt (O16, Laserregeln); B3d R-056/R-057 Rechenkern erledigt (f97e147); Leser und GUI offen, C8 und M7 am Messrechner; Thesis 4.4 nach Re-Gutachten (N1 bis N4 offen), Dateien 4.4, 5.2, ADR-042 bis ADR-048 und Funktionsübersichten vor dem Commit durch den Nutzer sichten; B1, B2 und B3a Sichtprüfung am Messrechner (B2: M12-Hardwaretest, Sichtprüfung Ansicht 1, 2, 4 und 6 mit lokalem KS bei 125 %).

Legende: ☐ offen · ◐ in Arbeit · ☑ erledigt · ⏳ wartet auf andere

---

## 1 Organisatorisches

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ⏳ | Schreiben von Daniel Alboldt für die vorzeitige Anmeldung abwarten | Daniel | – | |
| ☐ | Antrag auf vorzeitige Anmeldung beim Prüfungsausschuss WIMB stellen (Situation erklären) | Jakob | nach Erhalt des Schreibens | |
| ☐ | Termin und Rhythmus der Betreuertermine festlegen (F2) | Jakob, Daniel | – | Erwartungsmanagement |

## 2 Vorbereitung Messrechner (Mo 2026-11-02)

Ziel: Schnittstellendaten am echten Gerät lesen und verstehen, ersten Prototyp testen.

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☑ | P1 GUI-Technologie: PySide6/Qt (ADR-001) | – | – | `in_progress/entscheidungen/ADR-001_gui-technologie.md` |
| ☑ | P2 Architekturplan Prototyp freigegeben, ADR-002 bis ADR-012 angelegt | – | – | `in_progress/planung/plaene/2026-10-26_P2_architektur-prototyp.md` |
| ✔ | P3 GUI-Grunddesign und Design-Brief → Freigabe Jakob | ui-designer, Jakob | Mi 28.10. | Grunddesign und Design-Brief freigegeben 26.10. |
| ✔ | P4 Umsetzung Prototyp in U1–U5 (U1–U5 fertig und committet) | software-engineer | Fr 30.10. | Lastenheft R-010–R-031 |
| ✔ | P5 Review und Design-Abnahme, Korrekturen | reviewer, ui-designer | Sa 31.10. | U1–U5 reviewt und abgenommen (27.10.) |
| ◐ | P6 Montags-Paket: Installationsanleitung (Python 3.11, pywin32, uv), Ablaufplan vor Ort, Protokollvorlage | software-engineer, Orchestrator | So 01.11. | Dokumente unter `in_progress/versuche/2026-11-02_prototyp/`, Durchsicht durch Jakob offen; Wheel nach letztem Commit bauen |
| ☑ | Erkundungsskript (nur lesend) mit Prüfanleitung | – | – | `software/tools/erkundung/` |
| ☐ | Vor Ort in PSV: kleine Test-Einstellungsdatei (.set, z. B. 3×3 Punkte, Generator aus) und Prüfling vorbereiten | Jakob | Mo 02.11. | Anleitung im Montags-Paket |
| ☐ | Vor Ort: Python 3.11 + pywin32 installieren; Erkundung Stufe 0 → 1 → 1b; Prototyp testen (echte Messung nur nach Bestätigung) | Jakob | Mo 02.11. | Ergebnisse nach `in_progress/versuche/erkundung/`, danach `/laborbuch` |
| ☐ | Update-Skript für den Messrechner (Version aus Git ziehen, in `C:\ldv\venv` installieren, nur Tests ohne PSV-Zugriff, Protokoll) – erst nach Klärung F30, als Paket mit Plan und Review | software-engineer | nach F30 | Wunsch Jakob 2026-11-02 |

## 3 Auswertung (Schritt 2)

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☑ | Beispiel-Messdatei `Input/20261012_ref_Mitte.svd` erhalten; eigener .svd-Leser (W2) | – | – | `software/tools/svd_analyse/`, Laborbuch 2026-10-29 |
| ☑ | W1/W3 Auswertung heute und Verbesserungen; FG-02 (Stufe 1) freigegeben | – | – | `in_progress/analysen/`, `in_progress/fachgrundlagen/FG-02_auswertung-stufe1.md` |
| ☑ | W5-1 Auswertung Stufe 1 umgesetzt, reviewt | – | – | `software/src/ldv_automation/auswertung/`, Laborbuch 2026-10-30 |
| ☑ | FG-03 (Stufe 2: Modenfit B-1, Vergleich B-5, 3D-Bezug B-8) freigegeben mit E1–E6 | – | – | `in_progress/fachgrundlagen/FG-03_auswertung-stufe2.md` |
| ☑ | W5-2 Auswertung Stufe 2 nach FG-03 (mit Korrekturen K2, K3), Fachabnahme und Review | – | – | Laborbuch 2026-10-30_w5-auswertung-stufe2 |
| ☐ | Vor Ort: Auswertungs-Prüfungen M1–M15, Golden-File-Export, Band-Cursor-Fit 401,6/618,9 Hz | Jakob | Mo 02.11. | Ablaufplan 7b, Protokoll 6b |
| ☐ | Vor Ort: Wiederholungsmessung (T8) für B-5, möglichst auch mit neu abgeglichenem Raster | Jakob | Mo 02.11. | Ablaufplan 8, nur nach eigener Entscheidung |
| ❗ | **Frequenzachse korrigieren:** Polytec File Access liefert für `20261012_ref_Mitte.svd` Δf = 0,625 Hz, 0,625 … 1000 Hz (1600 Linien), nicht 1,5625 … 2500 Hz. Leser (`svd_lesen.py`), FG-02/FG-03 (Sollwerte in Hz, Abschnitt 7), Befunde W5 neu; ζ, MAC, Amplituden unverändert | strukturdynamik-experte, software-engineer | nach 02.11. | Erkundung 1b 2026-11-02 16:11, PSV-RMS 1,349 mm/s = CPH über alle 1600 Linien |
| ☑ | PSV-Einblicke vom 02.11. ausgewertet; Übersicht und Entscheidungen | – | – | `in_progress/analysen/2026-11-02_nach-termin_uebersicht.md` |
| ☑ | P1 Laborbuch 02.11., Tagesanalyse, Register | – | – | 1ed1172 |
| ☑ | P2 K-ACHSE abgeschlossen (Fachabnahme, Review, Auflagen) | – | – | Laborbuch 2026-11-02_k-achse-frequenzachse |
| ◐ | Recherche R-0211: Peak-Anpassung und SE belegt; **PCB 288D01 und Decoder: Volltext von Jakob benötigt** (Input/literatur/pcb/, Leseliste) | Jakob, literatur-rechercheur | – | M8 bis dahin offen |
| ☑ | P4/P4b Lese-Skripte korrigiert und reviewt | – | – | 4279382, 0129b75 |
| ☑ | P3 Ablaufplan nächster Termin mit Ersatzplänen und Prüfzettel, fachlich durchgesehen und freigegeben (`in_progress/versuche/naechster-termin_messrechner/`) (Übersicht 2a: Registrierung, Mini-Scan mit Zeitdaten, Messpunkt Impedanzkopf, Zwei-Amplituden-Test, Wiegen, Handbücher, M11 ohne Kennzeichen, Golden v2 …) | software-engineer, `/versuchsplanung` | nach P1 | |
| ☑ | Wheel 0.2.0 gebaut (f66af80, sauber; ersetzt durch Build a0ee2fc), mit Skripten und SHA-256 abgelegt | – | – | `in_progress/versuche/naechster-termin_messrechner/stick/LIESMICH.txt` |
| ☐ | Fragen F1–F8 an Daniel (Ablaufplan 3.2) | Jakob | vor Termin | |
| ☑ | R-023 (Frequenzachse im Protokoll) und R-055 (Dämpfung mit Band und Methode) umgesetzt, reviewt | – | – | Laborbuch 2026-11-03_r023-r055 |
| ◐ | Auswertungsoberfläche (R-032, Ablauf C): Brief K-AUSW und Plan P-AUSW freigegeben; T1–T5 fertig in der Cloud (letzter Stand a0ee2fc); Prüfung am Messrechner offen | ui-designer, software-engineer | – | Plan P-AUSW |
| ☑ | T5: Meldezeile behoben, Installationsweg (`installation_0.2.0.md`) und Prüfanleitung, Wheel 0.2.0 neu gebaut (a0ee2fc, SHA-256 68221a3c…) mit 12 neuen Abhängigkeits-Wheels auf dem Stick | Orchestrator, software-engineer | – | Laborbuch 2026-11-05_auswerten-t5 |
| ☐ | Am Messrechner: `installation_0.2.0.md` N1–N7, `pruefanleitung_auswerten.md` W1–W10, `zeiten_messen.py` | Jakob | nächster Termin | `naechster-termin_messrechner/` |
| ☐ | Am Gerät: Einheiten SampleResolution/SampleTime, `Lines` bei Von/Bis (für R-023/R-024) | Jakob | nächster Termin | |
| ☑ | Anforderungsvorschläge aus PSV-Einblicken ins Lastenheft (R-002, R-023, R-024, R-032, R-055–R-057; O7, O8 neu) | – | – | Nutzerentscheidung 03.11. |
| ☑ | Datenweg entschieden: ADR-020 (eigener Leser, File Access als Gegenprobe), ersetzt ADR-006 | – | – | Nutzerentscheidung 03.11. |
| ☑ | Kleine Code-Aufgaben aus PSV-Einblicken (Übersicht 2d), reviewt; MINORs zur Entscheidung, Gerätetest offen | – | – | Laborbuch 2026-11-02_k2d-psv-einblicke-code |
| ☑ | KONVENTIONEN-Vorschläge übernommen (Achse, Polarität vorläufig, Proxy-Ausnahme, Termine, Version); Thesis-Bausteine in kapitel-map | – | – | b29584e |
| ☐ | Nach Montag: M1–M15 in FG-02/FG-03 nachführen, Golden-File-Test, Abbildungen mit sauberem Git-Hash neu erzeugen | Orchestrator, strukturdynamik-experte | nach 02.11. | |
| ☑ | Abbildungsskript für Thesis-Abbildungen (alle 4 Ansichten, Manifest, Git-Regel; ADR-027) | software-engineer | – | Laborbuch 2026-11-06_abbildungsskript |
| ☐ | Nach 09.11.: .svd-Dateien R/A/B und T4–T6 ins Repo, Abbildungen in der Cloud erzeugen (`darstellung_beispiel.py`), Sichtprüfung durch Jakob | Jakob, Orchestrator | nach 09.11. | ADR-027 |
| ☐ | Möglicher Auftrag: Hash-Quelle in `protokoll/version.py` robust machen (venv in fremdem Git-Repo) | software-engineer | nach Prüfung am 09.11. | Laborbuch 2026-11-06 |
| ☐ | Versuch Prüfdateien/Warteschlange durchführen (09.11. ausgefallen, verschoben; Ordnername bleibt) | Jakob | 23.11. | `in_progress/versuche/2026-11-09_pruefdateien-warteschlange/`, `checkliste_montag.md` |
| ☑ | Vorgaben B1–B10 aus dem Betreuertermin 09.11. ins Lastenheft (`/anforderungs-analyst`), dann planen | Orchestrator, Jakob | – | Laborbuch 2026-11-09_betreuertermin-daniel |
| ◐ | B10 Recherche erledigt (FA-B10: Empfehlung V1–V7; R-B10: 24 Quellen, Prüfstand metadaten); mit Daniel klären: FE-Modell vorhanden (V6)? Fremdbibliothek als Gegenprobe (V7)? Danach Lastenheft | Jakob, Orchestrator | 23.11. | `in_progress/analysen/2026-11-09_FA-B10_auswertung-ueber-psv-hinaus.md` |
| ☐ | Volltexte nach `Input/literatur/` (mind. Priorität A: peeters2004polymax, rohe2020alignment; Liste in leseliste.md) | Jakob | – | Leseliste R-B10 |
| ☐ | Fragen an Daniel: A1–A6 (Abgleich), W1–W8 (Benachrichtigung), O11 (KOS-Transformation), O12 (PSV-Ansichten); am 23.11. nicht besprochen | Jakob | nächster Betreuertermin | Analyse A1-B13, Lastenheft |
| ◐ | Am Messrechner: Abgleich einmal lesen (`P1-6-abgleich`) – am 23.11. gelesen; Typbibliothek der PolyAlignment-Typen in `typelibs.txt` der Erkundung BEOWOLF vom 23.11. prüfen | Jakob, Orchestrator | – | Analyse A1-B13 |
| ◐ | Auswerten-Erweiterung: Etappen A–C (R-073, R-058, R-059), Abgleich (R-003a/b) und Animation AN1–AN9 fertig (Prüfanleitung Animation für den Termin); beschleunigt und gegen fremde matplotlibrc gehärtet; offen: UI-38 (am 23.11. nicht bestanden, siehe Abschnitt 3a); 2D-Härtung gegen matplotlibrc und Status-Regel „bestätigt …“ projektweit sind erledigt (A7, ce203a5; Abschnitt 3a); offen bleibt die Prüfung der übrigen rc-Abhängigkeiten (Gitterstil, Ticks, Schriftgewicht, Hinting) | Orchestrator | – | Pläne P-AUSW2, P-AUSW3, P-R003 |

## 3a Nach dem Messrechner-Termin 23.11.

Quelle: Laborbuch `2026-11-23_messrechner-com-trockenlauf` (Befunde) und `2026-11-23_betreuertermin-daniel-florian` (N1, N1a, N2). Jedes Paket über den Orchestrator mit Plan bzw. Freigabe und Review.

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ◐ | **Bandbreite nur in PSV-Stufen zulassen und „Von/Bis“ mitsetzen** (T2: „Bis“ blieb auf 5 kHz): Software fertig und reviewt (ADR-031, Laborbuch 2026-11-26); offen: `pruefanleitung_bandbreite.md` am Messrechner | Jakob | **vor jeder echten Messung** | R-001, R-011 |
| ☑ | Abgleich-Meldungen: Dezimalkomma, „nicht bestanden“/„nicht prüfbar“ in Meldungstexten, Warnung zusätzlich im Hinweisband (ce203a5, nur Tests) | software-engineer | R-003b; Laborbuch 2026-12-10_A7-kleine-befunde |
| ☐ | Animation: flüssiger (M7 ruckelt leicht); Überlappung von Punktnummern, x-Ticks und y-Beschriftung; Meldung „langsam“ bei 20 Bildern/s fehlt (nicht Teil von A7) | ui-designer, software-engineer | R-071, UI-38 |
| ☐ | Plausibilitätsprüfung dauert am Messrechner 6,3 s: Ursache prüfen (nicht Teil von A7) | software-engineer | |
| ☑ | Versionszähler: Anzeige „Wiederholung“ statt „Versuch n“ (Nutzerentscheidung; Verhalten und Dateinamen unverändert) | software-engineer | Laborbuch 2026-12-10_A7-kleine-befunde |
| ☑ | Nachweis-.set: Konfigschlüssel `einstellungen_sichern` (Standard `true`), `Settings.Save` je Messung (am Gerät unbestätigt, Prüfpunkte 3.1/3.5 PL-090b) | software-engineer | ADR-039 |
| ☑ | 2D-Ansichten gegen matplotlibrc gehärtet; Status-Regel „bestätigt …“ projektweit fail-closed (ce203a5) | software-engineer | KONVENTIONEN 2026-11-19/21 |
| ◐ | **Skript-Steuerung (R-080) und echte Messung aus dem Skript ohne `MESSEN` (R-081)**: R-080 umgesetzt und reviewt (ADR-032, ADR-033, Laborbuch 2026-12-02; offen: Test am Messrechner inkl. Windows-Sperre, Wheel 0.3.0); Sicherheitskonzept SK-3 als Grundlage freigegeben (`in_progress/analysen/2026-12-01_SK-3_sicherheitskonzept-skript-messen.md`), R-081 erst nach Antworten auf F1–F12 | software-engineer, Jakob | – | Lastenheft 2a, sicherheitskritisch |
| ☐ | Automatischer Bericht als Jupyter-Notebook (R-074, Kann); Inhalte klären (O14) | – | gegen Ende der Arbeit | |
| ☐ | Fragen an Daniel und Florian zu Skript-Messungen (R-081/O13): F1–F12 aus SK-3 Abschnitt 5 (Anwesenheit, Verantwortung Aufbau, Generator per Skript, Freischaltung je Sitzung, Wiederholen nach Fehler, Trockenlauf aller Messungen, git_dirty, Benachrichtigung, fremde Skripte) | Jakob | nächster Betreuertermin | SK-3 |
| ☐ | Fragen an Daniel aus dem Termin: 3D-Abgleich Index 0 mit Qualität ≈ 1e-10 m; Index 2 mit 1,527 mm bei Soll 1,5 mm und sinnvolle Grenzwerte; „Inv.“ bei Ref1 (M8); O13 Sicherheitskonzept | Jakob | nächster Betreuertermin | in der Nachbesprechung nicht besprochen |
| ☐ | Nächster Termin am Messrechner: echte Messungen T4–T6, R/A/B, D1–D3, W3–W10, Remotedesktop, X1, B5, AV | Jakob | Termin offen | erst nach Bandbreiten-Paket |

## 3b Stand 2026-12-11 (nach A6-2, Commit e988006; A6-1, Commit f4cff98; A4, Commit 37ad53c; A7, Commit ce203a5; A3, Commit 2f53f4c; M10 Commit c06fbfc; M9 Commit 07073de; M8 Commit 6e39cc9; M4b Commit b552b99; M5/M6 Commit 7ef574d; R-075/R-076 Commit afea7f2; Einträge vom 2026-12-03 unverändert übernommen)

| | Aufgabe | Wer | Hinweis |
|---|---|---|---|
| ☑ | Bandbreite nur als PSV-Stufe, Von/Bis mitsetzen (R-011) und Skriptanbindung R-080 mit Betriebssperre am Gerät bestätigt | Jakob | Laborbuch 2026-12-03_messrechner-skript-bandbreite |
| ◐ | KB-3: Review-Befunde Rückruf-Logik (M-1/M-2), Anleitung `2026-12-03_bedienung_skriptanbindung`, SK11; uncommittet, voller Testlauf läuft | software-engineer | nach grünem Lauf committen, Word-Anleitung neu erzeugen |
| ◐ | **R-090 alle PSV-Messeinstellungen** in Oberfläche und Skript: M0–M6 und M4b umgesetzt und committet (aa728c7, 905cbd3, 6df53ff, 7ef574d, b552b99; M4 nach Review sonnet mit K-M4 und Re-Review FREIGABE, 3302 Tests grün ohne `tests/gui`, Coverage 88,3 % statt 90 %; M5/M6 3789 Standardtests grün, 704 GUI-Tests offscreen, Reviews und Design-Abnahme mit Auflagen, umgesetzt; M4b 3884 Standardtests grün laut Commit, Review FREIGABE MIT AUFLAGEN, umgesetzt). **Nächste:** M7 am Messrechner (nur mit Nutzer); am Gerät nichts bestätigt | software-engineer, ui-designer | Laborbuch 2026-12-04_R090-M0-M3-umsetzung; Laborbuch 2026-12-08_R090-M4-umsetzung; Laborbuch 2026-12-09_R090-M5-M6-umsetzung; Laborbuch 2026-12-10_R090-M4b-umsetzung; ADR-034, ADR-036 |
| ☑ | R-091 Messung ohne .set (Plan PL-090, Paket M5; ADR-036; Schema 3 bleibt, Bump mit M9) umgesetzt (7ef574d), nur Simulator; am Gerät offen | software-engineer | Laborbuch 2026-12-09_R090-M5-M6-umsetzung |
| ☑ | M4b: Zurücklesen, .set laden/speichern, Dialogstatus im Backend (Plan `in_progress/planung/2026-12-09_PL-090b_m4b-zuruecklesen-set.md`) umgesetzt (b552b99), nur Simulator bzw. COM-Fake; am Gerät offen (Prüfpunkte 3.1 bis 3.5) | software-engineer | Laborbuch 2026-12-10_R090-M4b-umsetzung |
| ☐ | Messrechner-Punkte aus PL-090b Abschnitt 3 klären: 3.1 `Settings.Save` per COM, 3.2 Lesen bei offenem Einstellungsdialog, 3.3 `Settings.Load` mit Lademaske, 3.4 Messmodus nach Laden einer .set, 3.5 Dauer von `Settings.Save` (GUI-Blockade bis 60 s); in die Prüfanleitung aufnehmen (noch nicht erstellt), nicht als bestanden melden | Jakob | noch nicht belegt |
| ☐ | Visuelles der Einstellungsseite am Gerät prüfen; Darstellung bei Systemschrift 125 % | Jakob | noch nicht belegt |
| ☑ | M8 Generator-Sicherheitsschicht (R-092; sonnet Umsetzung, opus Review, Re-Reviews FREIGABE) | software-engineer, reviewer | Commit 6e39cc9; Laborbuch 2026-12-11_R092-M8-generator-sicherheit |
| ☐ | Zwei NITPICKs aus dem M8-Review (wirkungslose Zeilen `ablauf/anregung.py`, Zusatzprüfung in zwei Rücklese-Tests) | software-engineer | kleine Aufgabe; Laborbuch 2026-12-11_R092-M8-generator-sicherheit, Offene Punkte |
| ☑ | M9 Probe-Anregung, Logik und Skript (Commit 07073de; Schema 4 mit Feld `anregung`; Opus-Review FREIGABE MIT AUFLAGEN; Skript-Sperre auf Nutzerentscheid entfernt); nur Simulator, am Gerät offen | software-engineer, reviewer | Laborbuch 2026-12-10_R092-M9-probe-anregung |
| ☑ | M10 Anregungsleiste (Probe-Button) in der Oberfläche, UI-18 bis UI-30 (Commit c06fbfc; Review FREIGABE MIT AUFLAGEN; Design-Abnahme 1 MAJOR behoben, Re-Abnahme erteilt; alle MINOR laut Nutzerentscheid); nur Simulator, am Gerät nichts bestätigt. Offen aus der Abnahme: Kopfzeile „Fehlerstrategie“ bei 1100 px (vorbestehend), Balkenabstand bei 1100 px (Nachweis fehlt); Einheit und Kanalreihenfolge der Aussteuerung am Gerät | software-engineer, ui-designer | Laborbuch 2026-12-10_R092-M10-probe-button |
| ☑ | Integrationspaket A3 (Fassade, Sperren, Protokoll, M5/M6/M9/M10 zusammen): 48 Integrationstests ohne GUI, 14 mit GUI (laut Umsetzungsbericht); Fix F1 (Geräte-Stand nach .set-Laden und Zurücklesen neu lesen, fail-closed; Review MAJOR behoben, Re-Review FREIGABE); Hinweis zur geladenen .set im Messprotokoll (ADR-036 Nachtrag); Standardlauf 4239 grün, Coverage 95,45 %; GUI und Integration offscreen 770 grün; am Gerät nichts bestätigt | software-engineer, reviewer | Laborbuch 2026-12-10_A3-integration; Gesamtplan A3 |
| ☐ | Offene A3-Befunde: `setze_probe_messpunkt` akzeptiert in GERAET_UNKLAR noch Eingaben (harmlos); Amplitudenquelle der Leiste vereinheitlichen (Vorschlag nicht umgesetzt, Risiko Lesbarkeit von `Generator.Amplitude` am Gerät unbestätigt); `__main__.py` übergibt Laser-Prüfhaken und Amplitudengrenze nicht (Probe im Programm gesperrt) | software-engineer, Jakob | Laborbuch 2026-12-10_A3-integration |
| ☑ | A4 R-019 Fehlerverhalten: Kästchen „bei Fehler überspringen“ umgesetzt (37ad53c; Strategie `UeberspringenBeiFehler`; Umfang nach O1 durch Jakob festgelegt; Review FREIGABE MIT AUFLAGEN, MINOR behoben; Skript-Politik UEBERSPRINGEN wirft bei verbleibenden Wartezuständen `EntscheidungNoetig`); nur Simulator, am Gerät nichts bestätigt. **Offen:** Jakob klärt, ob ein GERAET-Fehler in der Setup-Phase einen halb geladenen PSV-Zustand hinterlässt | software-engineer, reviewer, Jakob | Laborbuch 2026-12-10_A4-fehler-ueberspringen; Gesamtplan A4 |
| ◐ | A6 R-025 Benachrichtigung (E-Mail über Outlook am Messrechner, Webex nur wenn möglich, W2 offen), R-026 Dateiname. **A6-1 erledigt** (f4cff98: Logik, Skript, Outlook-Kanal, Attrappe; ADR-040; Review FREIGABE MIT AUFLAGEN; 4583 Standardtests, 777 GUI und Integration offscreen; am Gerät nichts bestätigt). **A6-2 erledigt** (e988006: Chip, Dialog, Startzeile, Hinweisband Fall 11, Standard speichern, Flush beim Schließen; Review FREIGABE MIT AUFLAGEN; Design-Abnahme ABGENOMMEN MIT AUFLAGEN; laut Umsetzungsbericht 4682 Standardtests, 816 GUI und Integration; am Gerät nichts bestätigt). **Offen:** C8 (Gerätetest BN1 bis BN11), W2 (Webex) | software-engineer, reviewer, ui-designer | Laborbuch 2026-12-11_A6-1-benachrichtigung, 2026-12-11_a6-2-benachrichtigung-gui; Gesamtplan A6; Versand am Gerät nur mit Jakob |
| ☐ | A6-2 Sichtprüfung: Chip, Dialog und Symbole ✉ ⏳ am Messrechner, 125 % Systemschrift; danach BN1 bis BN11 (Outlook-Test) | Jakob | Laborbuch 2026-12-11_a6-2-benachrichtigung-gui |
| ☑ | B3c R-026 Dateiname: Nutzerentscheidung ohne Präfix `NN_`; Standardname `JJJJ-MM-TT_Messergebnis`, bei Kollision Zähler `_2`, `_3`; existiert der gewählte Name, Fehler vor der Messung (Commit a8954db; Review FREIGABE MIT AUFLAGEN; Design-Abnahme behoben; Standardlauf 4638 bestanden). Nur Simulator, am Gerät nichts bestätigt | software-engineer, reviewer, ui-designer | Laborbuch 2026-12-11_b3c-dateiname; Gesamtplan A6 |
| ☑ | B3a R-002 PSV-Prozessprüfung: Warnung vor dem Start bei mehr als einem PSV-Prozess, PIDs im Messprotokoll (Schema 4, optional), Konfig `psv_prozessname` (Standard `PSV.exe`), Erkennung über `tasklist` mit absolutem Pfad; Warnung nur, Start bleibt möglich; Hinweis bei 0 Prozessen als Zusatz (Commit 17a1dbb; Testläufe laut Orchestrator 4780 bzw. 874 GUI bestanden; Review im Repo nicht protokolliert). Nur Simulator und Attrappen | software-engineer, reviewer | Laborbuch 2026-12-16_b3a-psv-prozesse; Gesamtplan B3a |
| ☐ | B3a R-002 Sichtprüfung am Messrechner: 4 Prüfschritte (ein PSV-Prozess, zwei PSV-Prozesse mit beiden PIDs, Abgleich mit Task-Manager, Prozessname `PSV.exe` und `tasklist` am Messrechner) | Jakob | Laborbuch 2026-12-16_b3a-psv-prozesse, Offene Punkte; `software/docs/skript.md` Abschnitt 12 |
| ☐ | R-026 Dateiname, Sichtprüfung: Feld „Name / Datei“ und Startdialog am Bildschirm bei 125 % Systemschrift; NTFS-Verhalten und MAX_PATH nicht geprüft | Jakob | Laborbuch 2026-12-11_b3c-dateiname, Offene Punkte |
| ☐ | C8 Outlook-Versand vom Messrechner testen (`pruefanleitung_benachrichtigung.md`, BN1 bis BN11; kein PSV-Zugriff) | Jakob | nächster Messrechner-Termin; Versand nur mit Jakob |
| ◐ | A7 Kleine Befunde 3a: umgesetzt und reviewt (ce203a5, Review FREIGABE MIT AUFLAGEN; ADR-039). **Offen:** Animation (ui-designer, software-engineer) und Plausibilitätsprüfung 6,3 s (siehe Abschnitt 3a) | software-engineer, ui-designer | Gesamtplan A7; Laborbuch 2026-12-10_A7-kleine-befunde |
| ☑ | B1 R-075/R-076 GUI: Ansicht 6 „Vergleich“ mit Hintergrundjob umgesetzt (8fddd61; Design-Brief B1; Review FREIGABE MIT AUFLAGEN; Design-Abnahme ABGENOMMEN MIT AUFLAGEN; MINOR behoben; Gesamtlauf nach den letzten Korrekturen offen; am Gerät nichts bestätigt) | software-engineer, ui-designer, reviewer | Laborbuch 2026-12-16_b1-ansicht6-vergleich; ADR-041 |
| ☐ | B1 Sichtprüfung Ansicht 6 bei 125 % Systemschrift am Messrechner (Rendering, feste Spalte „Nr“, Mausklick im Overlay, Animation beim Wechsel 4 zu 6) | Jakob | Laborbuch 2026-12-16_b1-ansicht6-vergleich |
| ☐ | B1 Test der Ansicht 6 mit zwei echten Messungen (echter ProzessAusfuehrer-Pfad mit zwei verschiedenen `.svd`) | Jakob, software-engineer | Laborbuch 2026-12-16_b1-ansicht6-vergleich |
| ◐ | A8 R-024 Abgleich der Frequenzachse nach jedem Scan: umgesetzt (8497183; Umsetzung A8-1, Korrektur A8-K1, Review A8-R FREIGABE MIT AUFLAGEN, keine BLOCKER/MAJOR). Informativ und fail-soft: Linienzahl exakt, Δf relativ 1e-6 (`achse_rtol`, konfigurierbar), Δf-Soll aus Bandbreite/Linien. Nur im Simulator getestet (laut Umsetzungsbericht); Simulator meldet immer „Achse nicht prüfbar“, weil keine `.svd` entsteht. **Am Gerät nicht bestätigt.** Offen: echte PSV-Datei eines Scans, COM-Werte (Einheit `SampleResolution`), Zoom-FFT, Verhalten bei echter Abweichung; `achse_rtol` nicht in der Konfigurationsdatei (Folgepunkt, bei Bedarf) | software-engineer, reviewer, Jakob | Laborbuch 2026-12-17_a8-r024-achsenabgleich; ADR-049, ADR-050; `software/docs/achsenabgleich.md` |
| ☐ | A8 Prüfanleitung Achsenabgleich am Messrechner (`software/docs/achsenabgleich.md`, Schritte 0 bis 5; Schritt 1 benötigt eine echte Messung mit Generator aus) | Jakob | nur mit Nutzer; Ergebnis per `/laborbuch` |
| ◐ | A5 R-081 Skript-Messung ohne Person: A5-1 (25f8e34) und A5-2 (eee52ca) umgesetzt, Opus-Reviews FREIGABE MIT AUFLAGEN, Korrekturpaket A5-K1 umgesetzt; nur im Simulator getestet (5012 bestanden, GUI 900 bestanden, laut Umsetzungsbericht). **Am Gerät nicht bestätigt** (C7 offen). A5-3 (Anregung aus dem Skript) zurückgestellt bis O16 und Laserregeln. UEBERSPRINGEN und ANHALTEN bei Sicherheitsfehlern bleiben bewusst unverändert (Gerät bleibt belegt, bis entschieden wird) | software-engineer, reviewer | Laborbuch 2026-12-17_a5-skript-messen-ohne-person; ADR-042 bis ADR-044; `software/docs/pruefanleitung_skript_messen.md`; Gesamtplan A5 |
| ☐ | C7 Prüfanleitung Skript-Messen am Messrechner (`software/docs/pruefanleitung_skript_messen.md`, Schritte 1 bis 9, Wiederholgrenze, Generatorsperre; Schritt 9 Aufbau ohne Generator wörtlich notieren) | Jakob | nur mit Nutzer; Ergebnis per `/laborbuch` |
| ☐ | Installationsart Messrechner klären: Git-Arbeitsordner oder Wheel. Bei Wheel stammt `git_dirty` aus `_build_info.json`, Prüfschritt 3 wird übersprungen (er würde einen echten Scan auslösen). Antwort des Nutzers steht aus | Jakob | Prüfanleitung Skript-Messen, Schritt 3 |
| ☐ | Eintrag `generator_amplitude_max_v` am Messrechner (O16, Pflichtwert, höchstens 10 V) und Laserregeln festlegen; A5-3 ist im Simulator umgesetzt (siehe 4b), der Gerätetest hängt daran | Jakob | Laborbuch 2026-12-17_a5-skript-messen-ohne-person |
| ☐ | M7 (Messrechner-Schreiben, nur mit Nutzer); M11 gemäß PL-090 zurückgestellt bis O16 und Laserregeln | software-engineer, Jakob | M7 am Messrechner; M11 erst nach O16 und Laserregeln |
| ☐ | Vor dem Commit sichten (Nutzer): Thesis-Rohfassungen 4.2, 4.4, 4.5 und 5.2, ADR-042 bis ADR-050 (Anlage freigegeben, Inhalt noch nicht gesichtet), Funktionsübersichten 2026-12-02 und 2026-12-03 (.md und .docx). Alles liegt unversioniert im Arbeitsstand | Jakob | Laborbuch 2026-12-17_a5-skript-messen-ohne-person; KI-Register |
| ☐ | Thesis 4.4: Kleinkorrektur N1 bis N4 als TH-4.4-K3 umgesetzt (Agentenbericht, nicht vom Nutzer geprüft); Re-Gutachten nach K3 offen. Im Text steht noch ein `\todo` zu einer Abbildung (`04_4_auswertung_darstellung.tex`, Z. 627; Stand vor K3 nicht neu geprüft) | wissenschaftlicher-autor, Jakob | `in_progress/thesis/04_4_auswertung_darstellung_belege.md`; KI-Register |
| ☐ | Thesis 4.2 und 4.5: Rohfassungen (`in_progress/thesis/04_2_ansteuerung_warteschlange.tex`, `04_5_benutzeroberflaeche.tex`, jeweils mit `_belege.md`, nicht kompiliert, nicht committet). Gutachten G1 FREIGABE MIT AUFLAGEN (4.2: 3 MAJOR, 11 MINOR, 1 NITPICK; 4.5: 2 MAJOR, 8 MINOR/NITPICK); Korrekturpakete TH-4.2-K1 und TH-4.5-K1 umgesetzt; Re-Gutachten G2 läuft, Ergebnis ausstehend. Nutzer sichtet 04_2 und 04_5 (zusätzlich zu 04_4, 05_2, ADR-042 bis ADR-050, Funktionsübersichten) | Jakob, wissenschaftlicher-autor | KI-Register; `in_progress/kapitel-map.md` |
| ☐ | Thesis 4.2: offen für den Nutzer: (a) Absatz zu R-003/ADR-030 in 4.2 behalten? (b) Gerätestand-Tabelle 4.2.8 nach 5.3 bzw. 5.4 verschieben? (c) Befunde 11 und 12 aus Gutachten G1 (Präteritum, interne Kürzel, Umfang ca. 10 Seiten) bei der Überarbeitung | Jakob | `04_2_ansteuerung_warteschlange.tex` |
| ☐ | Thesis 4.5: Zeichensatz und Länge 100 des Dateinamens bestätigen; Programmstart ohne gültiges Adressbuch bestätigen; `\DeclareSIUnit{\px}{px}` in die Institutsvorlage ergänzen | Jakob, software-engineer | `04_5_benutzeroberflaeche.tex` |
| ☐ | Literatur LIT-HB: Basic-Engine-Manual in `literatur.bib` anlegen (Version am Messrechner erfragen); Eintrag `polytec2025com` auf Prüfstand `volltext` (Volltext ausstehend); `polytec2022psvsoftware` um Nachtrag S. 8-3 und 8-11 ergänzt | Jakob, literatur-rechercheur | `in_progress/literatur/literatur.bib` |
| ☐ | ScanEx/Generator-Verhalten klären (Gerät oder Herstellerauskunft; für die COM-Methode ScanEx nicht belegt). Vor A5-3 zu klären | Jakob | Handbuchnachtrag PSV S. 8-3, 8-11 |
| ◐ | R-092 Probe-Anregung (Button, auch aus dem Skript, ausgegraut bis Einstellungen und Messpunkt gesetzt) (Plan PL-090, Pakete M8–M10; ADR-035) | software-engineer | M8 bis M10 umgesetzt und reviewt (Commits 6e39cc9, 07073de, c06fbfc; nur Simulator; Logik, Skript und Anregungsleiste in der Oberfläche); Start bleibt gesperrt bis O16 und Laserregeln geklärt; M11 (Messrechner) offen; Laborbuch 2026-12-11_R092-M8-generator-sicherheit, 2026-12-10_R092-M9-probe-anregung, 2026-12-10_R092-M10-probe-button |
| ☐ | Messrechner M0 (nur lesen: Verfügbarkeit, Enum-Werte, Vibrometerweg, Filter-ProgID, Fensterparameter) gemäß Plan PL-090 | Jakob | Ergebnis bestimmt Vibrometerweg (ADR-038, noch nicht angelegt) |
| ◐ | O16 Amplitudengrenze Shaker: Nutzer nannte am 2026-12-16 10 V und stellte klar, dass die Anregung nur als Generatoreinstellung an PSV übertragen wird (Spitzen-/Effektivwert und Ort der Spannung daher nicht weiter relevant). Gelesen als `generator_amplitude_max_v` = 10 V auf die eingestellte PSV-Generatoramplitude (Code: Amplitude plus Betrag des Offsets höchstens die Grenze). Noch nicht in der Messrechner-Konfiguration; Eintrag und Freigabe der Anregung erfolgen am Messrechner durch den Nutzer. Laserregeln weiter offen | Jakob | Eintrag am Messrechner; Laserregeln |
| ☐ | R-019 Fehlerverhalten: Kästchen „bei Fehler überspringen“, Benachrichtigung | software-engineer | |
| ☐ | R-081 Skript-Messung ohne Person: Umsetzung nach SK-3 und den Entscheidungen vom 03.12. | software-engineer (Review opus) | Amplitude O16 offen |
| ☑ | R-075 Kennwerttabelle und R-076 MAC-Kreuzmatrix nach FG-05 umgesetzt (Commit afea7f2; Fachabnahme und Review ohne BLOCKER/MAJOR) | software-engineer, strukturdynamik-experte | Laborbuch 2026-12-10_R075-R076-kennwerte-mac |
| ◐ | **R-075/R-076 Restpunkte** (GUI-Teil erledigt, B1, 8fddd61): Dazu: FG-03-Nachtrag (N5), Kopf von FG-05 aktualisieren, Volltexte für hermitesche MAC-Form und 1/N (Allemang/Brown 1982, Allemang 2003, ECSS-E-ST-32-11C) nach `Input/literatur/` | software-engineer, ui-designer, Jakob | Leseliste `in_progress/literatur/leseliste.md` |
| ☑ | B2 R-070 lokales Koordinatensystem, Kern K1 bis K3 (Commit 411e5fe; FG-06 vom Nutzer freigegeben; Review FREIGABE MIT AUFLAGEN; Fachabnahme gegen FG-06 erfüllt; Korrektur K-B2); Standardlauf 4835 bestanden, GUI 874 bestanden (Umsetzungsbericht); am Gerät nichts bestätigt | software-engineer, reviewer, strukturdynamik-experte | Laborbuch 2026-12-16_b2-lokales-ks-kern |
| ☑ | G1 GUI lokales Koordinatensystem (Punkt aus der Punktliste, Ansicht 1, 2, 4 und 6, Statuszeile, Hinweisband) nach freigegebenem Brief (Commit c7adfd0; Design-Abnahme ABGENOMMEN MIT AUFLAGEN, Review FREIGABE MIT AUFLAGEN; Korrektur K-G1 vom Nutzer entschieden und umgesetzt; Vollläufe grün: Standard 4856 bestanden, GUI 900 bestanden); am Gerät nicht bestätigt | software-engineer, ui-designer, reviewer | Laborbuch 2026-12-16_b2-g1-gui-lokales-ks |
| ☐ | B2 offen: Literaturbeleg Orthonormalbasis (RA-1); ADR-Kandidaten entscheiden (Tangentialachse, E gegen P, optionaler ks-Parameter, D und τ; GUI: gemeinsame Annahmen pro Reiter, Reset bei Dateiwechsel, kein stiller Rückfall auf Ursprungs-KS, Stempel `VergleichErgebnis.ks`, Scroll in Ansicht 4); Sichtprüfung am Messrechner: M12 x/y-Orientierung, Normalen an Randpunkten (bis ca. 2°), Ansicht 1, 2, 4 und 6 mit lokalem KS bei 125 %, Animation und Ansicht 6 mit gefüllter Tabelle; keine PSV-Referenz für das lokale KS | Jakob, literatur-rechercheur | Laborbuch 2026-12-16_b2-lokales-ks-kern, 2026-12-16_b2-g1-gui-lokales-ks |
| ☑ | B3d R-056/R-057 Rechenkern erledigt (Commit f97e147 inkl. Korrekturpaket K-B3d; Review FREIGABE MIT AUFLAGEN; Fachabnahme ohne BLOCKER/MAJOR; Standardlauf laut Orchestrator 4878 bestanden, 1 übersprungen; FG-07 vom Nutzer freigegeben 2026-12-16). Am Gerät nichts bestätigt | strukturdynamik-experte, software-engineer, reviewer | Laborbuch 2026-12-16_b3d-rechenkern-zeitdaten-massenlinie; `in_progress/fachgrundlagen/FG-07_zeitdaten-spektren-und-massenlinie.md` |
| ☐ | B3d offen: Leser für Zeitdaten aus `.svd` (erst mit Zeitdaten-Datei und Recherche R2), Anbindung an Sitzung/Skript/GUI, Eingabe der gewogenen Masse m_w in der GUI (R-057), PSV-Gegenprobe (Signal Enhancement „Fast“ bei SaveTimeDataForScan, SWA 7-24, 7-25, 8-15), Gerät und Waage (E1) | Jakob, software-engineer | Laborbuch 2026-12-16_b3d-rechenkern-zeitdaten-massenlinie, Offene Punkte |
| ☐ | Frage an Daniel und Florian: existiert eine `.svd` mit Zeitdaten oder kann eine erzeugt werden (Prüfzettel D1: Mini-Scan 3×3 mit Zeitdaten)? Nutzer weiß es derzeit nicht | Jakob | nächster Betreuertermin | FG-07 3.6 |
| ◐ | R-025 E-Mail an Daniel und Florian (Webex wenn möglich), R-026 Dateinamen (B3c erledigt) | software-engineer | Umsetzung in der A6-Zeile oben (A6-1 erledigt); Rest A6-2, C8, W2 |
| ☐ | R-074 Jupyter-Bericht | – | zuletzt |
| ☐ | Beschaffen: Göge 2005, Ewins 2000 (wichtig), Pappa 1993 (RWTH-Bibliothek, nach `Input/literatur/`) | Jakob | `in_progress/literatur/2026-12-03_AW-R3_volltexte.md` |
| ☐ | Exposé-Entwurf (`expose_v2.*`) durchsehen, Gliederung wählen, Praxisbeispiele liefern, Messrechner-Daten sichern und hochladen (Mo 07.12.) | Jakob | |
| ◐ | Fragen an Daniel/Florian: beantwortet am 04.12. (Anregungspegel, Vorher/Nachher O17, Lagerung; Laborbuch 2026-12-04_antworten-daniel-florian). **Offen:** Amplitudengrenzen (O16), Laserregeln, Prüflingsmasse, Polarität Ref1 („Inv.“, M8) | Jakob | |
| ☐ | Kleine Befunde: Stufenliste mit Dezimalpunkt, Oberfläche verbindet bei PSV nicht selbst (bewusst, nur dokumentiert) | – | niedrige Priorität |
| ☐ | Exposé, KI-Register und kapitel-map für die Entwürfe vom 02./03.12. nachziehen | Orchestrator | |
| ◐ | Thesis 4.4 und 5.2: Rohfassungen (`in_progress/thesis/04_4_auswertung_darstellung.tex`, `05_2_validierung_psv_rohfassung.tex`, noch nicht committet) mit Re-Gutachten FREIGABE MIT AUFLAGEN; Stand der Auflagen zu prüfen. Offene Volltexte: Bendat/Piersol, Ewins/Maia, Allemang (`04_4_auswertung_darstellung_belege.md`) | wissenschaftlicher-autor, thesis-gutachter, Jakob | Prüfung durch Jakob offen |
| ◐ | Wettlauf (AN-FLAKY) behoben (K-FLAKY, Variante A, Commit 9e40af4, Review sonnet ohne Befund). **Offen:** kurzer Messrechner-Check FL1–FL4 (`in_progress/versuche/naechster-termin_messrechner/pruefanleitung_skript_flaky.md`, keine Messung, Generator aus) | Jakob | `in_progress/analysen/2026-12-04_AN-FLAKY_test-skript-threads.md` |
| ☐ | Messrechner-Lesecheck M0 (`pruefanleitung_einstellungen_lesen.md`): nur lesen, klärt Vibrometerweg, Filter-ProgIDs, Indexbasis; Ergebnis per `/laborbuch` festhalten | Jakob | Voraussetzung für ADR-038 und M7 |
| ☐ | Lastenheft-Auftrag an /anforderungs-analyst: O17 beantworten, R-058 präzisieren, optionale Pegelreihe R-092, Auswertungs-Vorschläge V-C/V-E/V-G/V-I entscheiden | Jakob (Entscheidungen) | |
| ☐ | Kleine Aufgabe: `pythonpath` für `tests/geraet_com` in `pyproject.toml` (Vertragstest nutzt sys.path-Umweg) | software-engineer | |

## 4 Thesis

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ◐ | P8 Gliederung: Entwurf freigegeben (`in_progress/planung/gliederung.md`), Abstimmung mit Daniel offen (Fragen G1–G4) | `/ba-planung`, Jakob | nächster Betreuertermin | Kapitel-Zuordnung aktualisiert |
| ⏳ | Orga-/To-do-Datei von Daniel erhalten (angefragt) und in `Input/` hochladen; danach Gliederung starten | Daniel, Jakob | – | |
| ☐ | P8 Zeitplan mit Meilensteinen (sobald Abgabetermin bekannt) | `/ba-planung`, Jakob | nach Anmeldung | |
| ☐ | P8 Glossar-Grundgerüst (Abkürzungen, Formelzeichen) | wissenschaftlicher-autor | nach Gliederung | |
| ☐ | Klären: aktuelle LaTeX-Vorlage und Logo (F14), gültige Formalien (F13) | Jakob, Daniel | – | |

## 4a Sichtung ab Sonntag (ungecommitteter Arbeitsstand, Stand 2026-12-17)

Nichts davon ist committet. Zuordnung in `in_progress/ki-nutzung.md` und `in_progress/kapitel-map.md`. Sichtungslisten: `in_progress/planung/2026-12-17_sichtungsliste_sonntag.md` und `in_progress/planung/2026-12-17_messrechner_pruefliste.md`.

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☐ | Ungecommittete Dateien sichten: Thesis-Rohfassungen 4.1 bis 4.5, 5.1 bis 5.4 (`in_progress/thesis/`, jeweils mit `_belege.md`); `in_progress/thesis/verzeichnis_vorschlag_04_4.tex`; ADR-042 bis ADR-050 (`in_progress/entscheidungen/`, Wortlaut noch nicht gesichtet); Funktionsübersichten 2026-12-02 und 2026-12-03 (.md und .docx); Plan R-024 (`in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md`); Literatur-Änderungen (`in_progress/literatur/literatur.bib`, `leseliste.md`) | Jakob | ab Sonntag | KI-Register |
| ☐ | Testzahlen-Tabelle in 5.1 behalten oder streichen (Gutachter: frischer Lauf mit Git-Hash bevorzugt, sonst streichen) | Jakob | Sichtung | `05_1_verifikation_software.tex` |
| ☐ | Absatz zu R-003/ADR-030 in 4.2 behalten? | Jakob | Sichtung | `04_2_ansteuerung_warteschlange.tex` |
| ☐ | Gerätestand-Tabelle 4.2.8 nach 5.3 bzw. 5.4 verschieben? | Jakob | Sichtung | `04_2_ansteuerung_warteschlange.tex` |
| ☐ | Programmstart ohne gültiges Adressbuch und Dateiname-Zeichensatz/Länge 100 bestätigen | Jakob | Sichtung | `04_5_benutzeroberflaeche.tex` |
| ☐ | `\DeclareSIUnit{\px}{px}` in der Institutsvorlage: Ergänzung bestätigen | Jakob | Sichtung | `in_progress/thesis/` |
| ☐ | Prüfdatei-Sollwerte in 4.3: ja oder nein? | Jakob | Sichtung | `04_3_datenuebernahme.tex` |
| ☐ | Wer hat wann `/regserver` ausgeführt? | Jakob | Sichtung | – |
| ☐ | Release Notes PSV 10.4 und Handbuch 10.4 vom Messrechner besorgen | Jakob | Sichtung | – |
| ☐ | Basic-Engine-Manual-Version bestätigen | Jakob | Sichtung | – |
| ☐ | Wortlaut ADR-042 bis ADR-050 sichten | Jakob | Sichtung | `in_progress/entscheidungen/` |
| ☐ | Quellen: learn.microsoft.com (MS-CFB) und Volltext ISO/IEC/IEEE 24765 oder Oberkampf/Roy für die V&V-Definition; Netzfreigabe bzw. PDFs klären | Jakob | Sichtung | `in_progress/literatur/leseliste.md` |
| ☐ | CHM-Themen in 4.1 gegenlesen | Jakob | Sichtung | `04_1_com_schnittstelle.tex` |
| ☐ | Neue Frage: genau drei Termine bis 3.12.? | Jakob | Sichtung | – |
| ☐ | Neue Frage: 5.4 klammert Zeitvergleich manuell/automatisch (5.5) aus – so lassen? | Jakob | Sichtung | `05_4_fehler_grenzen.tex` |
| ☐ | Neue Frage: Betreuervorgaben (05_3) nach 3.4? | Jakob | Sichtung | `05_3_erprobung_messrechner.tex` |
| ☐ | Prüfliste-Widersprüche klären: M7 (PL-090 Schreiben vs. Animation-Nutzerurteil), M12 (η vs. x/y), V7 (Probe-Hardwaretest vs. FA-B10), M4b ohne Anleitung | Jakob | Sichtung | `in_progress/planung/2026-12-17_messrechner_pruefliste.md` |
| ☐ | 5.1: „Einschätzung des Verfassers“ zu Zirkelschluss, „kein Mutationswerkzeug“ und „keine Zweitimplementierung“ prüfen; M9-Test-Nachtrag bestätigen | Jakob | Sichtung | `05_1_verifikation_software.tex` |
| ☐ | 4.1: welche zwei der acht Signale in `golden_punkt1_label132.csv` fehlen; Anhang „Protokolle der Messtermine“ anlegen?; ADR-010 fortschreiben? | Jakob | Sichtung | `04_1_com_schnittstelle.tex` |
| ☐ | Nachzug `\xrefoffen` → `\ref` nach Sichtung (04_1 Zeile 196, 04_4 Zeile 72, 04_2 Zeile 426; zusätzlich 05_1; Ersatz `\ref{sec:softwarekonzept}`, `\ref{sec:anforderungen}`, `\ref{sec:erprobung-messrechner}`) | Jakob | Sichtung | `04_1_com_schnittstelle.tex`, `04_4_auswertung_darstellung.tex`, `04_2_ansteuerung_warteschlange.tex`, `05_1_verifikation_software.tex` |
| ☐ | Docstrings veraltet: `test_aw_rf_b1.py` (nur F1–F7) und `test_aw_rf_b5.py` (nur V1–V5); nur Kommentar. Geändert, nicht committet (nur Kommentare, 57 Tests grün); mit dem nächsten vollen Testlauf committen | software-engineer | nächster voller Testlauf | `software/tests/auswertung/test_aw_rf_b1.py`, `test_aw_rf_b5.py` |
| ☐ | Wortlaut des Re-Gutachtens 5.2 vom 16.12. liegt nicht vor (Auflagen nicht einzeln abgehakt; neues Gutachten G3 ersetzt es) | Jakob | Sichtung | `in_progress/thesis/05_2_validierung_psv_rohfassung.tex` |
| ☐ | Frage: Speichert die .svd-Datei selbst H1 oder nur die Vergleichsdatei `golden_punkt1_label132.csv` (aus PSV-Export/File Access)? Belegt ist nur die CSV | Jakob | Sichtung | `in_progress/thesis/05_2_validierung_psv_rohfassung.tex` |
| ☐ | PSV-Gegenprobe R-056 und PSV-Anzeige (R-050/R-051) am Messrechner offen | Jakob | Messrechner | – |
| ◐ | Erste komplette Rohfassung der Bachelorarbeit (Stand 2026-12-18, nicht committet; Sichtung durch Jakob offen): Gesamtfassung `in_progress/thesis/projekt/`, vorläufige Ansicht `in_progress/thesis/projekt/Preambel_main.pdf` | wissenschaftlicher-autor, Jakob | Sichtung nächste Woche; `in_progress/kapitel-map.md` |
| ☐ | Frage G4/F1 an den Betreuer: Seitenumfang (zählt der Textteil ohne Verzeichnisse und Literatur? Anhang zulässig? größerer Umfang bei Softwarearbeit tolerabel?). Textteil 136 Seiten gegen Vorgabe unter 50; Kürzung erst nach Antwort | Jakob | `in_progress/planung/2026-12-18_umfang_kuerzungsvorschlag.md` |
| ☐ | Platzhalter in `SETTINGS/document_info.sty` füllen (Name, Matrikelnummer, Betreuer, Abgabedatum); Logo `rwth_sla` fehlt | Jakob | `in_progress/thesis/projekt/SETTINGS/document_info.sty` |
| ☐ | Anhänge A–C nur Gerüst: Frage an Betreuer, ob Text übernommen oder nur verwiesen wird | Jakob | `in_progress/thesis/projekt/APPENDIX/` |
| ☐ | Fragen aus den Gutachten: Leitfrage 1.2 bestätigen; Zielerreichung in 6.1 festlegen; Weiterverwendung am Institut (F18); Quelle zum heutigen Ablauf am Institut (1.1, 2.4); G2 (3.1 behalten?) | Jakob | nächster Betreuertermin |
| ☐ | Fachquellen beschaffen: Rothberg 2017, Bendat/Piersol, Ewins, Göge 2007, Castellini 2006, Rothberg 2012, Brandt 2011, Standardwerk Betriebsschwingform, QTec-3D-Kurzanleitung (Laserwellenlänge), NASA-Normen (Titel/Nummer oder Host-Freigabe) | Jakob | `in_progress/literatur/leseliste.md` |
| ☐ | Aufbau 12.10. und 2.11. identisch? Fotos für 4.6 auswählen; Größe der Messreihe für den Zeitvergleich und Streuungsgrenze festlegen (5.5) | Jakob | `in_progress/thesis/04_6_versuchsaufbau.tex`, `05_5_bewertung.tex` |
| ☐ | 3.5: eigene Begründungen zu COM-Bibliothek, Binding, Whitelist und Nebenläufigkeit ergänzen (Repo nennt nur „Empfehlung Architekturplan, vom Nutzer übernommen“) | Jakob | `03_5_softwarekonzept.tex` |
| ☐ | Folgepakete Thesis: Symbole S/T/c in 04_4 angleichen; R-IDs in 04_2/04_4 erklären; Biber-Warnung Fremdzeichen in `literatur.bib` Z. 282 beheben; Skripte für Tab. 3.1 und Monte-Carlo-Zahlen (3.2) ablegen | software-engineer, wissenschaftlicher-autor | `in_progress/thesis/` |

## 4b Stand 2026-12-22 (A5-3, Sperren-Umbau, `.set` laden; nichts committet, Branch `claude/gallant-ptolemy-oauem2`, Basis 719bbe2)

Laborbuch: `2026-12-21_a5-3-anregung-im-messweg`, `2026-12-21_set-datei-laden-und-sperren`. **Nichts davon ist am Gerät bestätigt.**

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☑ | A5-3 Anregung im Messweg im Simulator umgesetzt (ADR-051): Erstreview NACHARBEIT, drei Korrekturrunden (dritte vom Nutzer über die Zwei-Runden-Regel hinaus freigegeben, wegen einer Regression der Korrekturrunde 2), Kurz-Re-Review FREIGABE, NACHB-1 | software-engineer, reviewer | – | nicht committet; am Gerät nicht bestätigt |
| ☑ | GUI-TL-1: Pflicht „Trockenlauf der ersten Messung“ entfällt auch in der Oberfläche (ADR-052 ergänzt); SPERR-UMB-1 (S-04, S-06) schon in 719bbe2 | software-engineer, reviewer | – | GUI-Weg ohne harte Laufzeit-Generatorsperre, nur Warnung und getippte Bestätigung |
| ☑ | SET-ANA-1 Analyse `.set`-Format (binär, OLE/CFB, 75 Streams, undokumentiert; Offline-Leser nicht belegbar) | software-engineer | – | `in_progress/analysen/2026-12-21_SET-ANA-1_set-dateiformat.md` |
| ☑ | `lade_set_datei` (Laden über das Gerät, automatischer Wechsel NUR_LESEN nach TROCKENLAUF, ADR-053), Review FREIGABE MIT AUFLAGEN, in NACHB-1 behoben bzw. dokumentiert | software-engineer, reviewer | – | nicht committet; am Gerät nicht bestätigt |
| ☑ | DOK-A5-3: Funktionsliste, Skript-Übersicht, Sperren-Inventar, Messrechner-Prüfliste, Belegdatei 04_2 aktualisiert | – | – | Gegenlesen durch Jakob offen |
| ☑ | Finaler Testlauf nach NACHB-1 (2026-12-22, in Abschnitten, ohne GUI-Marker): 5 Abschnitte grün, Abdeckung 93 % | Orchestrator | – | Laborbuch 2026-12-21_a5-3-anregung-im-messweg |
| ☐ | **4 Tests rot:** `tests/darstellung/test_dar_layout.py::test_ansicht3_layout_kriterien[thesis-10/-19/-0/--1]` (Pixelgeometrie). Schlagen auch auf dem committeten Stand 719bbe2 fehl, Darstellungscode unverändert; am 21.12. noch grün; Ursache vermutlich Umgebung nach Container-Neustart, nicht geklärt | software-engineer | Ursache klären (Schrift/Matplotlib-Rendering), ggf. Toleranz oder Umgebung | `software/tests/darstellung/test_dar_layout.py` Z. 88/150 |
| ☐ | Diff vor dem Commit prüfen (36 geänderte Dateien; ein Agent ließ `ruff format .` projektweit laufen), dann committen | Orchestrator, Jakob | vor Commit | |
| ☐ | MINOR „Ursprüngliche Fehlerursache geht bei Strg+C im Nachlauf verloren“ (braucht ein neues Feld; bewusst nicht umgesetzt) | software-engineer | nach Entscheidung | Laborbuch A5-3 |
| ☐ | MINOR-1: COM-Fake-Integrationstest zu A5-3 fehlt | software-engineer | nach Entscheidung | Laborbuch A5-3 |
| ☐ | Thesis-Fließtext an den neuen Stand nachziehen (nur gemeldet, nichts geändert): `04_2` Z. 314, 328, 342, 354, 361, 400, 402, 451; `03_5` Z. 220–229; `04_5` Z. 187; `06_schluss` Z. 65, 89, 115; `05_5` Z. 133; `03_4` Z. 235; `05_3` Z. 140; `00_kurzfassung` Z. 31; Verweise auf `pruefanleitung_skript_messen` in `anhang_a.tex`, `05_3`, `05_3_belege` ungeprüft | wissenschaftlicher-autor, Jakob | nach Sichtung | `in_progress/thesis/` |
| ☐ | Kürzung der Thesis (Umfang, offen, wartet auf die Betreuerantwort zu G4/F1) | Jakob, wissenschaftlicher-autor | nach Antwort | `in_progress/planung/2026-12-18_umfang_kuerzungsvorschlag.md` |
| ☐ | Am Messrechner: `.set`-Dateipaare (nur ein Parameter geändert) mit PSV-Anzeigewerten, falls ein Offline-Leser gewünscht ist | Jakob | Messrechner | SET-ANA-1, Abschnitt 6 |
| ☐ | Hardwaretests: C7 Skript-Messen (Prüfanleitung `pruefanleitung_skript_messen.md`), Anregung aus dem Skript (A5-3), `Settings.Load` und Betriebsartwechsel unter echter PSV, 300-s-Annahme, Generator nach dem Laden | Jakob | nur mit Nutzer; Ergebnis per `/laborbuch` | `in_progress/planung/2026-12-17_messrechner_pruefliste.md` |
| ☐ | Standardpunkt S-41 nur nachrüsten, falls die PSV die Probe ohne gewählten Messpunkt verweigert | software-engineer | nach Gerätetest | `2026-12-21_sperren_entscheidungen.md` |
| ☐ | Betreuer-Paket vorbereiten: Funktionsliste, Auswertungsübersicht, Rohfassung der Thesis | Jakob, Orchestrator | nächster Betreuertermin | `in_progress/planung/` |
| ☐ | Gegenlesen der Dokumente durch Jakob (Funktionsliste, Skript-Übersicht, Sperren-Inventar, ADR-051 bis ADR-053, Plan SET-PLAN-1) | Jakob | Sichtung | |
| ☑ | Zuordnung von `lade_set_datei` zu einer Anforderungs-ID: R-080 (Nutzer 2026-12-22, keine neue ID); Rückfrage zur Trockenlauf-Pflicht der Oberfläche ebenfalls erledigt (entfällt, GUI-TL-1) | Jakob | – | Nachverfolgungsmatrix (R-080, R-091) |

## 4c Stand 2026-12-27 (Gesamtreview der Software und Korrekturen; committet in 328cc1f; REV-INT am 27.12. nachgeholt)

Laborbuch: `2026-12-25_gesamtreview-software`; Befunde: `in_progress/planung/2026-12-24_gesamtreview_befunde.md`; ADR-033 und ADR-051 (Nachträge), FG-08 freigegeben. **Nichts davon ist am Gerät bestätigt.** Testzahlen: siehe Standardlauf (Orchestrator trägt nach).

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☑ | Gesamtreview REV-SKRIPT, REV-AUSW, REV-GUI (Opus), Nutzerentscheide, Korrekturen KORR-SKRIPT R1–R3, KORR-AUSW R1–R2, KORR-GUI bis -4, Re-Reviews und Fachabnahme (zuletzt FREIGABE bzw. FREIGABE MIT AUFLAGEN) | Orchestrator | – | Laborbuch 2026-12-25 |
| ☑ | **REV-INT** (Integrationsreview) am 27.12. nachgeholt: FREIGABE MIT AUFLAGEN, kein BLOCKER/MAJOR; Sicherheitskette, Sperre (zwei echte Prozesse), Export Version 3 und `skript.md` ohne Befund. Kleinpaket KORR-INT (MINOR 1, 3, 5, 7, NITPICK 1) beauftragt, siehe unten | Orchestrator | 27.12. | Review nur Simulator/Fake/Beispieldatei; Windows-Sperre (`msvcrt`) nicht geprüft |
| ☐ | REV-INT MINOR 2: Fensterangabe des Nutzers (`fenster_nutzer`) ist nur in `lade_svd` erreichbar, kein Aufrufer/Job reicht sie durch; Nutzerentscheid 27.12.: nur dokumentieren. Folge: Datei ohne eigenes Messprotokoll zeigt immer „≤ …, Fenster unbekannt“; FG-08 5.3 verlangt die Fensterangabe für Zahlen in der Thesis | Jakob | vor Thesis-Zahlen | Bei echten Messungen steht das Fenster im Messprotokoll (MINOR 1 sichert den Weg ab) |
| ◐ | REV-INT MINOR 4: Thesis-Stellen auf FG-08-Stand (04_3, 04_4, 03_2, 05_1, 05_5, 06, Anhang C/F/G) am 28.12. überarbeitet, Gutachten GUT-FG08/-2 FREIGABE MIT AUFLAGEN, R1 bis R5 behoben (K2); **nicht committet**, Verfasser sichtet. Offen: Prüfvermerke `polytec2022psvsoftware`/`polytec2015theory` (Signal Enhancement, Gl. 3.17; `\belegfehlt` in 04_4), Pflegepaket Exponentialschreibweise (Nr. 16), Sichtprüfung PDF-Layout nach K2, Laborbuch `2026-12-28_rev-int-und-thesis-fg08.md` | wissenschaftlicher-autor, literatur-rechercheur, Jakob | vor Abgabe | Beispieldatei: 102 Punkte n_d = 7, 33 Punkte 8 bis 25 |
| ☐ | MINOR A: Farbleiste verdeckt Text der kombinierten Zeichenerklärung (1366×768 bis 40 px, 1100×680 bis 90 px), `darstellung/schwingform.py:890–896` | software-engineer | nach Entscheidung | REV-GUI-4 |
| ◐ | GUI #11 und GUI #13 am 29.12. umgesetzt (siehe 4d, nicht committet); offen: Nitpick „Speichern scheitert, weil Datei existiert → wieder ‚PSV-Dialog offen‘“ | software-engineer | nach Entscheidung | Laborbuch 2026-12-29 |
| ◐ | FG-08-Fragen N1 und N3: Nutzerentscheid 28.12. „so lassen“ (ε = 0 bei Kohärenz überall 1 mit P-12-Warnung; FRF-Vergleich ohne Kohärenz bleibt NaN). Stufe-2-Export am 29.12. umgesetzt (4d). Offen: n_d-Text in P-11/Oberfläche zählt ungültige Punkte mit | software-engineer | nach Entscheidung | FG-08 |
| ☐ | Messrechner-Prüfliste (nur lesend): `MeasPoint.AverageCount` Label 288 (Soll 25); Prüfdateien mit Hanning und Betrag 10; „blockiert `ScanEx`?“ (M5) und `Acquisition.State` nach `ScanEx`; Lesen bei offenem PSV-Dialog (E1–E4) | Jakob | Messrechner, vor dem ersten Gerätetest | `software/docs/pruefanleitung_skript_messen.md`; Ergebnis per `/laborbuch` |
| ☐ | ADR-Nachträge (033, 051) vom Nutzer gegenlesen | Jakob | Sichtung | am 25.12. angelegt |
| ◐ | Rechercheaufträge: Schulungsunterlage 06 und Prüfvermerke am 28.12. erledigt (LIT-FG08). Offen: Volltext `harris1978windows` oder `brandt2011noise` (Priorität A) nach `Input/literatur/` legen; Theory Manual Abschn. 10.x, Software Manual 10.4, `.svd`-Formatdoku; PM-4-10-Wortlaut in `polytec2022psvpresentationen.md` nachtragen | Jakob, literatur-rechercheur | vor Abgabe | `in_progress/literatur/leseliste.md` |
| ☐ | Thesis-Zahlen (Teststand, Befundzahlen, Auswertungsannahmen) nachführen | wissenschaftlicher-autor, Jakob | nach Abschluss der Tests | |
| ◐ | KONVENTIONEN: zwei Zeilen zu Annahmen je Datei am 28.12. aufgenommen (nicht committet). Weitere Vorschläge offen, siehe 4d | Jakob | Sichtung | |
| ☐ | Diff vor dem Commit prüfen (86 geänderte, 21 neue Dateien laut `git status` am 25.12.), dann committen | Orchestrator, Jakob | vor Commit | |

## 4d Stand 2026-12-29 (Pakete #13, Stufe-2-Export, #11, Sammelkorrekturen; **nichts committet**, Basis 7111235)

Laborbuch `2026-12-29_rest-pakete-und-korrekturen`; KI-Register-Zeilen vom 28./29.12. **Nichts davon ist am Gerät bestätigt.** Selbst gelaufen (29.12.): `ruff`, `ruff format --check` (407), `mypy --strict` (399) sauber; `-m gui` dateiweise über `tests/gui`: 944 bestanden, keine Fehler. Der gemeinsame Standardlauf aller Teilmengen nach dem letzten Korrekturstand steht aus.

| | Aufgabe | Wer | Bis | Hinweis |
|---|---|---|---|---|
| ☑ | GUI #13 Phase ±180°: `phasenlinie_grad`, alle Proben bleiben, Randpunkte; REV-REST-1 FREIGABE | software-engineer, reviewer | – | `ylim` bleibt exakt ±180° (Linie am Rand halb abgeschnitten, Nutzer: nicht ändern) |
| ☑ | Stufe-2-Export Format 4 (`dateiangaben`, `b5.messung_a/b`, σ je Seite, Bindung SHA-256/Δf/Annahmen/M12/`schwellen2`); RE-REV-REST-2b FREIGABE | software-engineer, reviewer | – | Stufe 1 bleibt Version 3, bitgleich |
| ◐ | Stufe 2 Reste (RE-REV-REST-2b), Kleinpaket KORR-REST-2c am 29.12. beauftragt: MINOR 1 Zahlentyp im Fingerabdruck (`np.float64`/`int` vs. `float`, `-0.0`), MINOR 2 Test aller Felder von `schwellen2`, NITPICK 1 Docstring/ADR „nicht erfasst“, NITPICK 2 Reihenfolge n_d | software-engineer | nach Entscheidung | Kein Produktivweg übergibt heute einen Vergleich an den Export |
| ◐ | GUI #11 PSV-Prozessprüfung im Hintergrund umgesetzt (Frist 8 s, eine Prüfung, Dialog bei Zustandswechsel unterdrückt); REV-REST-3 FREIGABE MIT AUFLAGEN, in KORR-INT-2/-2b umgesetzt, kein weiteres Review. **Offen: Gerätetest** `software/docs/pruefanleitung_psv_prozesspruefung.md` (`tasklist`-Dauer, Windows-`spawn`); falls zu langsam: Alternative V2 | Jakob (Messrechner) | Messrechner | Skript prüft weiter zweimal (Nutzerentscheid: nur dokumentieren) |
| ☑ | Sammelkorrektur KORR-INT/-2/-2b: Leser-Hinweis je Dateikanal, Warnfilter per `pytestmark`, Gefahr-Markierung „Trotzdem schließen“, `skript.md` | software-engineer | – | RE-REV-KORR-INT-2 NACHARBEIT NÖTIG (MAJOR: 61 rote GUI-Tests) → 2b, danach nur eigener `-m gui`-Lauf grün |
| ☑ | FG-08-Quellenkorrektur freigegeben 28.12., Overrange (Code 4) bleibt eigene Regel; Thesis-Belege (THESIS-QUELLEN); Zahlenformat (`scientific-notation=false`) | strukturdynamik-experte, wissenschaftlicher-autor | – | Sichtprüfung PDF durch Jakob offen; Build-PDF nicht ins Repo |
| ☐ | FG-08 Prüfliste Abschnitt 10 um Punkt 5 (Overrange-Datei, nur lesend); `\belegfehlt` für die W_RBW-Formel bleibt bis Harris/Brandt vorliegt; Overrange-Satz steht nur in Belegdatei, nicht im Text (4.4 „Ungültige Punkte und Annahmen“, ein Satz) | Jakob, wissenschaftlicher-autor | vor Abgabe | |
| ☑ | ADR-054 bis ADR-057 (Phasenform, Hintergrundprüfung, Stufe-2-Schlüssel und Bindung, Hinweis je Dateikanal) auf Nutzerwunsch am 29.12. angelegt; KONVENTIONEN (a)–(e) aufgenommen | Orchestrator | – | Jakob gegenlesen |
| ☐ | Diff vor dem Commit prüfen, dann committen (Build-PDF und `.coverage` ausgeschlossen) | Orchestrator, Jakob | vor Commit | |

## 5 Offene Fragen an den Betreuer (Auswahl)

| Nr. | Frage |
|---|---|
| **F20** | **Was passiert, wenn eine Messung der Warteschlange fehlschlägt?** (im Prototyp vorläufig: pausieren und nachfragen) |
| F1 | Bearbeitungszeit und Abgabetermin |
| F5 | PSV-Version, lizenzierte Optionen, Polytec File Access installiert? |
| F10 | Wird die Anregungskraft gemessen? |
| F11 | Zulässiger KI-Einsatz und Kennzeichnung |
| F13 | SLA-Vorlage oder Richtlinien-PDF? |
| **F30** | **Fernzugriff auf den Messrechner (VPN + Remotedesktop) erlaubt? Darf der Messrechner ins Internet bzw. auf GitHub?** (Voraussetzung für Updates aus der Ferne) |

Vollständige Liste: `in_progress/planung/erwartungsmanagement.md`, Abschnitt 9.

## Wichtige Dateien

- Lastenheft: `in_progress/anforderungen/lastenheft.md`
- Erwartungsmanagement: `in_progress/planung/erwartungsmanagement.md`
- COM-Referenz: `in_progress/analysen/2026-10-23_I5_com-referenz.md`
- Laborbuch: `in_progress/laborbuch/`
- Software: `software/`
| ☐ | Vor der ersten Messung mit Anregung: Antworten von Daniel und Florian zu Amplitudengrenzen (O16) und Laserregeln einholen (in der Thesis als Zusage des Verfassers genannt, 04_2 Absatz „Anregung im Messweg“); Handbuchstelle zur 10-V-Grenze der PSV-Software nachtragen | Jakob | vor erster Anregungsmessung | Nutzerbestätigung 22.12. |
| ☐ | Frage an Betreuer: Exponentialschreibweise (`scientific-notation` in `better_units.sty`) für Grenzwerte und Testzahlen gewollt? | Jakob | nächster Betreuertermin | Gutachten 22.12. |
| ☐ | Thesis-Umfang: Hauptteil 77 Seiten, PDF 170 (Stand 22.12. nach K0–K3). Ziel < 50 laut Vorlage ohne Substanzverlust nicht erreichbar (Gutachter: höchstens −12 bis −17 Seiten ohne Verlust). Klären, ob die Seitenzahl für den Textteil gilt und ob ein großer Anhang erlaubt ist; danach Stufe 3 (K4) | Jakob, Daniel, Florian | nächster Betreuertermin | Gutachten K3 |
| ☐ | Anhang C (Terminprotokolle): Rohfassung liegt vor (23.12.), vom Verfasser zu prüfen; offen: Doppelung zu Anhang G.9 entscheiden, Datensicherung 3.12. und Fotos 2.11. ergänzen, `/german` in Anhang F gegen Laborbuch klären | Jakob | vor Abgabe | Gutachten GUT-ANH-C |
| ☐ | Sechs ADR sichten (042–044, 048–050), danach „Wortlaut nicht gesichtet“-Zusätze und zugehörige `\todo` entfernen (Gutachten m7) | Jakob | vor Abgabe | Gutachten K3 |
| ☑ | Vier Darstellungstests (Ursache geklärt 22.12.: Rechner-rc `text.hinting: no_hinting`, Test behoben, siehe Laborbuch 2026-12-22_darstellungstests-ursache) (`test_dar_layout.py::test_ansicht3_layout_kriterien[thesis-…]`) klären; in Thesis Kapitel 5.1.3, 5.5, 6 und Anhang G als offener Punkt genannt; Kurzfassung nennt Software „verifiziert“ ohne diesen Hinweis | software-engineer | vor Abgabe | Gutachten K3 |
| ☑ | Voller Standardlauf nach dem Testfix (23.12., in Abschnitten): 5244 bestanden, 1 übersprungen, Abdeckung 93,29 %; ruff, ruff format, mypy --strict sauber. Thesis-Zahlen nachziehen (Paket TH-ZAHL-1) | Orchestrator | 23.12. | DAR-ROT-2 |
