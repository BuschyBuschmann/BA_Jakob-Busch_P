# Belegliste zu 4.6 „Versuchsaufbau und Durchführung der Strukturtests“ (Rohfassung, KI-Entwurf, TH-46-55-R1, 2026-12-18)

Text: `04_6_versuchsaufbau.tex`. Pfade relativ zu `in_progress/`. LB = Laborbuch. Nichts kompiliert, nur statisch geprüft. Fotos nur als Verweis (`versuche/2026-11-02_prototyp/fotos/`), nicht eingebunden.

| Aussage | Beleg |
|---|---|
| Blech frei an zwei Seilen, keine Berührung unten; drei Scanköpfe; Impedanzkopf PCB 288D01 SN 3853 richtig montiert, Kraft → Ref1 (40,31 N/V), Beschleunigung → Ref2 (97,85 (m/s²)/V); Mini SmartShaker mit eingebautem Verstärker, Typschild teilweise lesbar | LB 2026-11-02_messrechner-erster-termin („Aufbau“); `versuche/2026-11-02_prototyp/tagesanalyse.md` Abschnitt 3.5; `ergebnisse_7b.md` M8 |
| Kanaleinstellungen ohne Invertierung; IEPE; DirectionOfVibration ptcZPos | `tagesanalyse.md` 3.5; `ergebnisse_7b.md` M8 |
| Köpfe PSV-I-680/690/690 | LB 2026-11-23 (Tabelle Test „Nur lesen (T1)“, übernommen aus 05_3) |
| PSV 10.4.0.1, Lizenz Automatisierung, Option Zeitdaten | LB 2026-11-02 („Ergebnis“, Installation/Lizenz) |
| Lagerung: Betreuer legen nichts fest; Anregungspegel, Kohärenz, Pegelreihe; Amplitudengrenzen, Laserregeln, Prüflingsmasse unbeantwortet | LB 2026-12-04_antworten-daniel-florian (Wiedergabe durch Verfasser) |
| Anregung gesperrt ohne Amplitudengrenze | KONVENTIONEN.md „Polytec-Konventionen“ (Schreibende COM-Operationen); `anforderungen/nachverfolgung.md` R-092 |
| Generator 0,02 V in der Beispielmessung; Burst-Parameter nicht lesbar | `ergebnisse_7b.md` M5; Versuchsplan Abschnitt 2 |
| Laserschutz/Shakerbetrieb nach Institutsvorgaben | `versuche/2026-11-09_pruefdateien-warteschlange/versuchsplan.md` Abschnitt 2 |
| 135 Messpunkte der Beispieldatei | `ergebnisse_7b.md` M6 (18 + 117 Punkte); LB 2026-11-23 (135 Punkte) |
| Label 132 Koordinaten; Raster 3×3, Labels, Punktabstände | Versuchsplan Abschnitt 3 (Kennzeichen [D] aus der Beispieldatei); `ergebnisse_7b.md` M12 |
| Z-Achse zeigt zu den Scanköpfen, D = 2,82 m (plausibel) | `ergebnisse_7b.md` M13 |
| 3D-Abgleiche, Qualität Index 1/2 | LB 2026-11-23 (Test 2); `versuche/2026-11-23_messrechner/README.md` |
| Parametertabelle (FFT, 1000 Hz, 1600 Linien, fs 2500 Hz, 4000 Abtastwerte, Δf 0,625 Hz, 1,6 s, Überlappung 0 %, Rechteck, komplex 7, SE, Trigger aus, Zeitdaten aus, Generator 0,02 V) | Versuchsplan Abschnitt 4 (Faktenliste C1–C4, W2); `ergebnisse_7b.md` M2, M5; LB 2026-11-02 |
| Vib 3D 0,05 (m/s)/V, Messbereich 50 mm/s | Versuchsplan Abschnitt 4 (Zeile Kanäle) – Faktenliste C4/W2 nicht neu gelesen |
| 7 bis 25 Blöcke je Punkt, SE-Frage offen | `ergebnisse_7b.md` M5 |
| Bandbreite nur als PSV-Stufe, Von/Bis zurückgelesen | KONVENTIONEN.md „Hardware“ (ADR-031); LB 2026-12-03 über 05_3 |
| Versuchsplan: Kopie der .set, 3×3, Schritte R/A/B, T4–T6, SHA-256, Rohdaten nie überschreiben | Versuchsplan Abschnitte 4, 5.1, 5.2; KONVENTIONEN.md „Messdaten“ |
| Termin 9.11. ausgefallen; 23.11. nur Lesen/Trockenlauf; kein Laborbucheintrag zur Durchführung | Versuchsplan (Kopfzeile); LB 2026-11-23; `thesis/05_3_erprobung_messrechner.tex` Abschnitt Gerätestand |

## Nicht belegt / Nutzer muss liefern (acht `\belegfehlt`)
1. Datenblatt PCB 288D01 und Typschild Mini SmartShaker (Empfindlichkeiten, Vorzeichen, Masse, Kraftbereich).
2. Material, Dicke, Maße, Masse des Blechs (E1 nicht durchgeführt); Seilmaterial, Befestigung, Länge.
3. Identität des Aufbaus 12.10. und 2.11.
4. Signalform und Burst-Parameter des Generators.
5. Punktkoordinaten und Labels des 3×3-Rasters (Versuch nicht durchgeführt).
6. Vib-3D-Kanalwerte (nur aus dem Versuchsplan).
7. Wirkung von Signal Enhancement auf die Zahl gemittelter Blöcke.
8. Messdateien und Ergebnisse R, A, B, T4–T6 (nicht vorhanden).

## Hinweise
- Fotos: Verweis `\xrefoffen`; Einbindung nur nach Auswahl durch den Verfasser (Fotos 01–15 liegen im Versuchsordner, Inhalte hier nicht angesehen).
- Zahlenwerte der Tabellen sind aus den Unterlagen übernommen, nicht neu gerechnet; Δf = 2500/4000 = 0,625 ist Rechnung aus den genannten Werten.
- Thesis-Zählung der Scanköpfe (drei) aus LB 2026-11-02; die Kopftypen stammen vom 23.11.

## Korrektur TH-16-K1 (2026-12-18)

- Zeile „Lizenz Automatisierung, Option Zeitdaten“: Beleg ist `versuche/2026-11-02_prototyp/tagesanalyse.md` (Lizenz Automatisierung PSV-S-VBEng; Lizenz Zeitdaten/TDD), nicht das Laborbuch 2026-11-02.
- „Kanaleinstellungen ohne Invertierung“ ersetzt: Annahme M8 (relative Polarität Ref1/Ref2 beobachtet invertiert, Kanal offen; `04_4` Tabelle ausw-annahmen, `05_4` Abschnitt Unsicherheiten). Im Test-.set `test_5000Hz.set` vom 23.11. ist „Inv.“ bei Ref1 angehakt (LB 2026-11-23, Zeile B3; Ref1 dort Beschleunigung). Das gilt nicht als Beleg für die Einstellung am Impedanzkopf-Aufbau.
- 3D-Abgleich: Index 0 (1,07·10⁻¹⁰ m), Index 1 (1,499 mm), Index 2 (1,527 mm), Soll 1,5 mm; LB 2026-11-23, Test 2. Hinweis für 05_3 (nicht geändert): Dort „drei 3D-Abgleiche“ ebenfalls mit Index 0 ergänzen oder erklären (Index 0 ≈ 0, Frage an Daniel offen).
- T4 bis T6 (und R, A, B) bei erstem Auftreten erklärt. `\belegfehlt`-Stellen bleiben (8). „nach Angaben des Verfassers“ ist als „Wiedergabe durch den Verfasser“ gekennzeichnet; Quelle Antworten 4.12.
- Nachzug TH-NACHZUG-1 (2026-12-22): Satz zur Sperre der Anregung auf die Probe-Anregung begrenzt; Skript-Anregung verlangt Pflichtgrenze höchstens 10 V (ADR-051).

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang F.9, G.10. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 4.6.1 ist Vollfassung der Betreuervorgaben vom 4.12.2026 (früher `sec:erprobung-vorgaben` in 5.3, Label entfallen; Verweise in 5.5, 6 und Anhang B umgestellt). Zwei `\belegfehlt` (Wiedergabe der Antworten, Datenblatt PCB) aus 5.3 übernommen.
- 4.6.4: Termine nur noch Verweis auf 5.3.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Foto des Aufbaus vom 2.11.2026 | versuche/2026-11-02_prototyp/fotos, foto_06; abbildungen/foto.py (Metadaten entfernt); Freigabe durch den Verfasser offen |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Angaben der Betreuer nach Anhang F, Versuchsplanung nach Anhang G (sec:app-pr-plan).
