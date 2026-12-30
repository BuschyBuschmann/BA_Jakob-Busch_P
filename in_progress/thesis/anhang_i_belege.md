# Belege zu Anhang I „Entwurfsentscheidungen“ (Paket K1b, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_i.tex`. Pfade relativ zu `in_progress/`. Der Inhalt stammt aus den Abschnitten 3.5 und 4.2 bis 4.5 (Stand vor K1b) und ist bis auf Überleitungen wörtlich übernommen. Die Belegzeilen stehen weiter in den Belegdateien dieser Abschnitte (Ordner `thesis/`) und sind für diesen Anhang nicht neu geprüft; Abschnittsnummern dort beziehen sich auf den Stand vor K1b.
`\belegfehlt` im Anhang: 1.

| Abschnitt | ausgelagert aus | Tabellen, Abbildungen | Belegdatei | Stelle dort |
|---|---|---|---|---|
| I.1 Geräteanbindung | 3.5.3 | `tab:konzept-geraet` | `03_5_softwarekonzept_belege.md` | gesamte Datei; ADR-002, -003, -007, -008, -009, -011 |
| I.2 Datenweg, Auswertung und Darstellung | 3.5.4, 4.3.1, 4.3.4, 4.4.4, 4.4.7, 4.4.8 | `tab:daten-alternativen`, `tab:konzept-auswertung` | `03_5_softwarekonzept_belege.md`, `04_3_datenuebernahme_belege.md`, `04_4_auswertung_darstellung_belege.md` | ADR-020, -021, -022, -024, -025, -029 |
| I.3 Skript-Schnittstelle, Achsenleser und Freigabe | 3.5.5, 4.2.5, 4.2.7 | `tab:konzept-skript` | `03_5_softwarekonzept_belege.md`, `04_2_ansteuerung_warteschlange_belege.md` | ADR-032, -033, -042, -049 |
| I.4 Oberfläche | 4.5.1 | `tab:ui-alternativen` | `04_5_benutzeroberflaeche_belege.md` | ADR-001 |
| I.5 Register der Entscheidungen | neu | `tab:ent-register` | – | Kopfzeilen (Titel, Datum, Status) von `entscheidungen/ADR-001` bis `ADR-053`; Zusatz „Wortlaut nicht gesichtet“ bei ADR-042 bis -044 und -048 bis -050 nach den Hinweisen in 3.5, 4.2 und 4.5 |

## Nicht belegt

Ergebnis der Prüfung des Windows-Wheels 6.11.3 am Messrechner.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- I.3: verworfene Alternativen zu Freischaltung, Fehlerstrategie und Generator-Sperre aus `tab:konzept-sicherheit` übernommen (ADR-042, ADR-043, ADR-051).

## Nachtrag FINAL-TH-1 (2026-12-29)

Geht den Angaben oben vor.

- `\belegfehlt` jetzt 0. PySide6 6.11.3 am Messrechner: Laborbuch 23.11., Zeile A1 (installiert, Oberfläche startet, Beispieldatei lädt); Referenzzählertest dort nicht verzeichnet, so im Text.
- Register Stand 29.12.2026, ADR-054 bis ADR-057 aus deren Kopfzeilen. Zusatz „Wortlaut nicht gesichtet“ (ADR-042 bis -044, -048 bis -050) aus dem Text genommen; die Sichtung durch den Verfasser ist weiter offen.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| ADR-058 bis ADR-060 | entscheidungen/ |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Aufgenommen: Entwurfsgrundsätze, Schichten mit erlaubten Importen, Alternativen zum Achsenleser (aus 3.5).

## FINAL-TH-6 (2026-12-30)

ADR-061 mit Alternativen aufgenommen; ADR-051 als teilweise ersetzt gekennzeichnet.
