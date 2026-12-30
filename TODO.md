# To-dos und nächste Schritte

Zentrale Übersicht über offene Aufgaben der Bachelorarbeit. Wird nach jedem Arbeitspaket und jedem
Betreuertermin aktualisiert. Erledigtes und die Einzelschritte bis zum 29.12.2026 stehen im Archiv
`in_progress/planung/archiv/TODO_bis_2026-12-29.md`.

**Stand:** 2026-12-30 · Software 0.4.0, Thesis vollständig als überarbeitete Rohfassung
**Nächster Schritt:** Software 0.4.0 am Messrechner installieren und nach `gesamttest_0.4.0.md` testen; Thesis lesen und korrigieren.

Legende: ☐ offen · ◐ in Arbeit · ☑ erledigt · ⏳ wartet auf andere

## 1 Messrechner (Jakob)

Anleitung: `in_progress/versuche/naechster-termin_messrechner/gesamttest_0.4.0.md`, Formular `protokoll_gesamttest_0.4.0.md`.
Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt; danach `/laborbuch`.

| | Aufgabe | Hinweis |
|---|---|---|
| ☐ | Paket mit `stick_bauen.py zusammenstellen` auf einen Datenträger legen, 0.4.0 installieren | nicht den alten Stick mit 0.3.0 verwenden |
| ☐ | Nur-lesen-Prüfungen und Trockenlauf | R-002, R-003, R-011, R-080, R-090, Lesecheck M0 |
| ☐ | **Ein Scan ohne Anregung mit Ablesetabelle, vor jeder Messung mit Anregung** | `ScanEx`, Messdatei, Zustand; Anlauffrist 10 s und Beruhigungszeit 2 s sind Annahmen (ADR-060) |
| ☐ | Früh prüfen: Generatorstand lesbar (GT-209)? | sonst verweigert die Software jede Messung (ADR-061); melden, nicht umgehen |
| ☐ | Warteschlange, Wiederholmessung, Zeitvergleich von Hand gegen automatisch | Ergebnisse für 5.3, 5.5 und Kapitel 6 |
| ☐ | Einstellungen setzen, zurücklesen, `.set` laden und speichern | R-090, R-091 |
| ☐ | Probe-Anregung und Messung mit Anregung | erst nach Amplitudengrenze und Laserregeln der Betreuer (O16); ADR-059 |
| ☐ | Auswerten, Vergleich, Animation, Bericht, Benachrichtigung, 125 % Systemschrift | R-032, R-058, R-071, R-074, R-079, R-025 |
| ☐ | Prüfdateien R, A und B, Label 288, Hanning, Overrange, Polarität Ref1/Ref2, Dämpfungsvergleich mit PSV | M1 bis M15; danach Thesis 5.2 |
| ☐ | Falls PSV die Probe ohne gewählten Messpunkt verweigert: melden, dann Standardpunkt nachrüsten | S-41 |

## 2 Thesis (Jakob)

| | Aufgabe | Hinweis |
|---|---|---|
| ☐ | Gesamte Arbeit lesen und in eigenen Worten überarbeiten | alle Kapitel sind gekennzeichnete Rohfassungen |
| ☐ | Eingabefelder füllen: Matrikel- und Arbeitsnummer, Abgabedatum, zweiter Betreuer, Logo `PICTURES/rwth_sla.pdf` | `projekt/SETTINGS/document_info.sty`, Titelseite |
| ☐ | KI-Erklärung prüfen und unterschreiben, KI-Register auf „geprüft“ setzen | `03_integrity.tex`, `in_progress/ki-nutzung.md` |
| ☐ | Foto des Versuchsaufbaus freigeben (keine Personen, Metadaten entfernt) | `thesis/abbildungen/versuchsaufbau.jpg` |
| ☐ | Entscheiden: früheren Dämpfungsvergleich vom 2.11. nennen oder weiter weglassen (Entscheidung vom 21.12.: weglassen) | Wortlaut als Kommentar in `05_2_validierung_psv_rohfassung.tex` |
| ☐ | Sichten: ADR-042 bis ADR-050 und ADR-054 bis ADR-061, FG-09, Nachträge in FG-02 und FG-04, Liste der immer anhaltenden Fehlerarten (Anhang E) | bisher nicht gesichtet |
| ☐ | Fehlende Volltexte nach `Input/literatur/` | `in_progress/literatur/leseliste.md` |
| ☐ | Datenblätter Impedanzkopf und Shaker, Material und Maße des Blechs | 4.6, Anhang F |

## 3 Mit den Betreuern klären (Jakob)

| | Frage |
|---|---|
| ☐ | Umfang: Hauptteil 67 Seiten, Vorgabe unter 50. Gilt sie streng, ist ein großer Anhang erlaubt? |
| ☐ | Zulässige Amplitude am Generator und Laserregeln (O16); zulässige Streuung der Wiederholmessungen |
| ☐ | Zulässiger KI-Einsatz und Form der Kennzeichnung (F11) |
| ☐ | Abgabetermin und Bearbeitungszeit (F1), Betreuertermine (F2) |
| ⏳ | Schreiben für die vorzeitige Anmeldung (Daniel), danach Antrag beim Prüfungsausschuss |
| ☐ | Abgleichwerte: Index 0 mit Qualität ≈ 1e-10 m, Index 2 mit 1,527 mm bei Soll 1,5 mm; „Inv.“ bei Ref1 (M8) |
| ☐ | Datei mit Zeitdaten vorhanden oder erzeugbar? Sonst bleibt R-056/R-057 beim Rechenkern |
| ☐ | Fernzugriff und Internet am Messrechner (F30) |
| ☐ | Not-Aus-Weg für den Laser, Not-Aus und Zuständige am Messplatz (Eintrag im Protokoll) |
| ☐ | Exponentialschreibweise in Tabellen gewünscht? |

## 4 Bewusst nicht umgesetzt (Ausblick in Kapitel 6)

R-003c, R-072, R-077, R-078, R-082, R-083; Zeitdaten-Leser zu R-056/R-057. R-040 gestrichen.

## 5 Vorschläge und bekannte Kleinigkeiten

- `KONVENTIONEN.md`: Zahl mit Punkt und genau drei Nachkommastellen (`1.234`) als mehrdeutig ablehnen. Umgesetzt, als Regel noch nicht aufgenommen.
- Drehen der Animation mit der Maus wurde in 0.4.0 nicht schneller; Urteil nach GT-813 bis GT-815.
- Bei 125 % Schrift kann das Hinweisband die Abhilfe kürzen; der volle Text steht im Tooltip.
- Meldungen der Geräteschicht zeigen teils einen Dezimalpunkt.

## Wichtige Dateien

- Lastenheft und Matrix: `in_progress/anforderungen/`
- Entscheidungen: `in_progress/entscheidungen/` · Laborbuch: `in_progress/laborbuch/`
- Betreuerfragen vollständig: `in_progress/planung/erwartungsmanagement.md`, Abschnitt 9
- Thesis: `in_progress/thesis/`, PDF `in_progress/thesis/projekt/Preambel_main.pdf` · Software: `software/`
