# Belege zu Anhang F „Gerätestand und Konfiguration“ (Paket K1b, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_f.tex`. Pfade relativ zu `in_progress/`. Der Inhalt stammt aus den Abschnitten 4.1 bis 4.4 und 4.6 (Stand vor K1b) und ist bis auf Überleitungen wörtlich übernommen. Die Belegzeilen stehen weiter in den Belegdateien dieser Abschnitte (Ordner `thesis/`) und sind für diesen Anhang nicht neu geprüft; Abschnittsnummern dort beziehen sich auf den Stand vor K1b.
`\belegfehlt` im Anhang: 8.

| Abschnitt | ausgelagert aus | Tabellen, Abbildungen | Belegdatei | Stelle dort |
|---|---|---|---|---|
| F.1 Registrierung, Startmodi und Prozesse der PSV | 4.1.2 | – | `04_1_com_schnittstelle_belege.md` | 4.1.2 |
| F.2 Bandbreite, Trockenläufe und Softwarestand | 4.1.4, 4.2.1, 4.2.4, 4.2.7 | – | `04_1_com_schnittstelle_belege.md`, `04_2_ansteuerung_warteschlange_belege.md` | 4.1.4; 4.2.1, 4.2.4, 4.2.7 |
| F.3 Aufbau der Messdatei | 4.3.2 | `tab:daten-inhalt`, `tab:daten-sicherheit` | `04_3_datenuebernahme_belege.md` | 4.3.2 |
| F.4 Prüfungen des Lesers und Datenvertrag | 4.3.3, 4.3.4 | – | `04_3_datenuebernahme_belege.md` | 4.3.3, 4.3.4 |
| F.5 Fenster und Mittelung | 4.3.5 | `tab:daten-pruefdateien` | `04_3_datenuebernahme_belege.md` | 4.3.5 |
| F.6 Stand der Datenübernahme | 4.3.6 | `tab:daten-stand` | `04_3_datenuebernahme_belege.md` | 4.3.6 |
| F.7 Annahmen der Auswertung | 4.4.1 | `tab:ausw-annahmen` | `04_4_auswertung_darstellung_belege.md` | 4.4.1 |
| F.8 Parameter des Modenfits | 4.4.3 | – | `04_4_auswertung_darstellung_belege.md` | 4.4.3 |
| F.9 Versuchsaufbau und Messparameter | 4.6 | `tab:aufbau-komponenten`, `tab:aufbau-gitter`, `tab:aufbau-parameter` | `04_6_versuchsaufbau_belege.md` | gesamte Datei |

## Nicht belegt

Release Notes PSV 10.4; Angaben zum Versuchsaufbau (Datenblätter, Blech, Signalform, Rasterpunkte, Kanalwerte und Mittelungsblöcke). Wortlaut siehe Text.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- F.2: zweifach beschriebener Trockenlauf zusammengelegt; Werte unverändert.

## Nachtrag THESIS-FG08 (2026-12-28)

- F.5: Absatz zur Blockzahl je Punkt (`feld_3c`, 102 Punkte mit 7, 33 mit 8 bis 25; an 6 Punkten mit `AverageCount` übereinstimmend, alle Wert 7; Gegenprobe Label 288 offen): FG-08 3.3; `\belegfehlt` zur SE-Mittelung entsprechend neu gefasst.
- F.7 `tab:ausw-annahmen`, Zeilen M5 und M6 und Bildunterschrift: FG-08 4.1, 7 (M6 = Deutung der Codes 1 und 3, 18 × Code 1 und 117 × Code 3 laut FG-08 4.1; Gültigkeit je Datei gerechnet); M5 Fenster nur für die Beispieldatei bestätigt, sonst Messprotokoll oder unbekannt (FG-08 5.2). F.5 `tab:daten-stand`: Zeilen „Mittelung“ und „Fenster“.
- Nicht geändert: Zeile „Plausibilitätsprüfung … sieben ‚nicht prüfbar‘, 36 bestanden“ (Lauf vom 23.11.2026, vor P-12/P-13 und den FG-08-Änderungen an P-10); Zahl müsste am aktuellen Stand neu gelesen werden.

## Nachtrag THESIS-FG08-K (2026-12-28, Korrektur nach GUT-FG08)

- Nr. 2: Tabelle F.5 `tab:ausw-annahmen`: Spalte „Annahme“ als `p{0.3\textwidth}`, M5-Annahmetext gekürzt („Fenster, Mittelung und n_d je Punkt“).
- Nr. 6: `feld_3c` „nach bisheriger Deutung (plausibel)“. Nr. 8: Plausibilitätsprüfung mit Datum 23.11.2026 und „vor Einführung von P-12 und P-13“. Der Lauf am aktuellen Stand (47 Prüfungen, 38 ok, 8 nicht prüfbar, 1 Hinweis, 0 Warnungen laut Gutachten, ohne Antriebspunkt-Konfiguration) steht nur hier als Beleg im Gutachten GUT-FG08, nicht im Thesistext.
- Nr. 10: Satz zum Grad „offen“ der Statusfelder (Code `SICHERHEIT["punkte.statusfelder"]`, `svd_lesen.py`), Code unverändert.
- Nr. 9: In `anhang_c.tex` nur der Halbsatz „Stand am Termin; heutige Fassung in Tabelle F.5“ ergänzt.

## Nachtrag THESIS-QUELLEN (2026-12-28)

- F.5, Absatz zur Blockzahl: Obergrenze Fünffaches der eingestellten Anzahl (`polytec2022psvsoftware` S. 7-25, `polytec2015theory` S. 13-7) und Gewichtung nach Rauschpegel (TM S. 13-7; 1/Rauschpegel² nach `polytec2023messeinstellungen` Folie 15) zitiert. Dass die Zahl in `feld_3c` steht, bleibt „nach bisheriger Deutung (plausibel)“ und ist nicht zitiert. `\belegfehlt` zu Label 288 unverändert.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Registrierung bei parallelen Versionen | Terminprotokoll 2.11.; Release Notes liegen nicht vor, im Text so benannt |
| Fehlende Datenblätter, Material, Gleichheit der Aufbauten | keine Unterlage; im Text als nicht festgehalten benannt |
| Kontrollmessung Label 288 | steht aus |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Aufgenommen: Stand der Datenübernahme, Rangfolge der Fensterquellen, Angaben der Betreuer (aus 4.3 und 4.6).

## FINAL-TH-5 (2026-12-30)

Wiederholten Satz zu W_RBW gestrichen (steht in 4.3); M11 präzisiert.

## FINAL-TH-6 (2026-12-30)

Stufenliste mit Dezimalkomma: gui/anzeige.py (wert_text); am Messrechner nicht geprüft.
