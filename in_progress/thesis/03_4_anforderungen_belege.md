# Belege zu 03_4_anforderungen.tex (Abschnitt 3.4, Paket TH-3.45-R1)

Stand 2026-12-18. Pfade relativ zu `in_progress/`. LH = `anforderungen/lastenheft.md`, NV = `anforderungen/nachverfolgung.md`, LB = `laborbuch/`. Quellenkürzel wie im Lastenheft (A, E, N, L, N3, B, N4, D, N5, F, N6).

## Belegverweise (Aussage → Beleg)

| Aussage im Text | Beleg |
|---|---|
| Aufgabe: Ansteuerung des 3D-LDV über COM, Auswertung, Visualisierung | CLAUDE.md (Projektbeschreibung); LH R-001, R-022, R-050–R-053 (Quelle A) |
| Quellentabelle: Termine und Anzahl der Vorgaben (zehn / drei / sechs) | LB 2026-11-09_betreuertermin-daniel (B1–B10); 2026-11-23_betreuertermin-daniel-florian (N1, N1a, N2); 2026-12-03_betreuergespraech-florian (F1–F6); LH Quellenliste |
| Termin am Messrechner 2.11.: Ergänzungen | LH Änderungsprotokoll 2026-11-03 (R-002, R-023, R-024, R-032, R-055–R-057; Quellen L, N3) |
| Entscheidungen 3.12. und 16.12. | LH Änderungsprotokoll 2026-12-03 und 2026-12-16; LB 2026-12-03_entscheidungen-anforderungen |
| Vorgaben mündlich, Notizen des Verfassers | LB der Termine, Abschnitt Verifikation („Mündliche Vorgaben, Notizen von Jakob“) |
| Lastenheft „Entwurf, zur Abstimmung mit dem Betreuer“ | LH Kopfzeile (Stand 2026-10-26, Status zur Abstimmung); keine Freigabe im Repo gefunden |
| Priorität aller Vorgaben vom 9.11. = Muss | LH Quelle N4 („Priorität aller Vorgaben: Muss“) |
| Antworten 4.12. (Anregungspegel, Lagerung) keine eigene Anforderung | LB 2026-12-04_antworten-daniel-florian (Offene Punkte); thesis/05_3 Abschnitt sec:erprobung-vorgaben |
| Zählung Tabelle 3.x (40 Muss, 4 Soll, 10 Kann, 1 gestuft, 55 gültige) | Eigene Zählung der Tabellenzeilen im LH (57 Zeilen; abzüglich R-003 Sammelzeile und R-040 gestrichen = 55; R-054 „gestuft“). Aufteilung je Gruppe: s. u. |
| Muss-Tabelle (Gruppen, Prüfkriterien, Quellen) | LH Abschnitte 1–7, jeweils Spalten Anforderung, Akzeptanzkriterium, Quelle (verkürzt) |
| Soll-/Kann-Tabelle, Spalte Stand | NV Spalte Stand: R-002, R-021, R-026, R-032, R-056, R-057; LH Status R-003c (zurückgestellt F1), R-072 (eingeschränkt, N6), R-074, R-077, R-078, R-079, R-082, R-083 (offen) |
| Änderungen im Verlauf (Tabelle) | LH Änderungsprotokoll |
| Abgrenzung (fünf Punkte) | LH Abschnitt 8 „Nicht Teil der Arbeit“ („Noch nicht festgelegt; mit dem Betreuer zu klären“) |
| Offen: Amplitudengrenzen, Laserregeln, Inhalt Jupyter-Bericht; Probe-Anregung im Code gesperrt, Skript-Anregung mit Pflichtgrenze höchstens 10 V (Nachzug 2026-12-22) | LH O14, O16; LB 2026-12-04_antworten-daniel-florian; NV R-092, R-081; ADR-051 |
| Keine echte Messung mit Scan | thesis/05_3 (sec:erprobung-geraetestand); NV R-010 („Messen offen“) |

## Zählung je Themengruppe (Muss / Soll / Kann)

Gerätesteuerung COM: R-001, R-003a, R-003b / R-002 / R-003c · Warteschlange: R-010–R-019 (10) · Skript: R-080, R-081 · Messeinstellungen/Probe: R-090–R-092 · Datenhaltung: R-020, R-022, R-023, R-024, R-025 / R-021, R-026 · Oberfläche: R-030, R-031 / R-032 · Auswertung: R-050–R-053, R-055, R-058, R-059, R-070, R-071, R-073, R-075, R-076 (12) / – / R-056, R-057, R-072, R-074, R-077, R-078, R-079, R-082, R-083 (9) · Qualität: R-060–R-062. R-054 gestuft, in keiner Spalte.

## Zuordnung der IDs zu den Muss-Zeilen (Text enthält keine IDs)

Zeile 1 R-001 · 2 R-003a/b · 3 R-011–R-016 · 4 R-017, R-018 · 5 R-019 · 6 R-080 · 7 R-081 · 8 R-090, R-091 · 9 R-092 · 10 R-020, R-023 · 11 R-022, R-024 · 12 R-025 · 13 R-030, R-031 · 14 R-050–R-053, R-055 · 15 R-058, R-059, R-073, R-075, R-076 · 16 R-070, R-071 · 17 R-060–R-062.

## Nicht belegt / vom Nutzer zu klären

1. Schriftliche Bestätigung der Betreuervorgaben (im Text `\belegfehlt`).
2. Ob das Lastenheft von den Betreuern freigegeben ist (Status im Repo: Entwurf zur Abstimmung).
3. Genauer Wortlaut/Datum der Ausschreibung wird nicht zitiert (nur Aufgabenrahmen aus CLAUDE.md und LH-Quelle A); Seitenangaben oder Zitate aus der Ausschreibung fehlen.
4. Erwartungsmanagement-Antworten vom 23.10. nur über das Lastenheft belegt (Kürzel E), nicht im Original gelesen.
5. Anhang „Lastenheft“: Label existiert noch nicht (`\xrefoffen`).
6. Die in der Soll-/Kann-Tabelle genannten Stände sind die der Matrix vom Stand 2026-12-17; seitherige Änderungen nicht geprüft.

## Korrektur TH-16-K1 (2026-12-18)

- Spalte „Kennung“ mit R-IDs in Tabelle Muss und Tabelle Soll/Kann ergänzt; Verweis auf Anhang Lastenheft (`\ref{app:lastenheft}`); Zuordnung wie im Abschnitt „Zuordnung der IDs“ oben. R-054 im Text genannt.
- Prüfkriterium R-025: Zusatz „ein Zustellfehler hält die Messung nicht an“ entfernt. Er steht nicht im Lastenheft R-025 (Akzeptanzkriterium dort: E-Mail mit Messungsname, Ereignis, Uhrzeit), sondern in KONVENTIONEN.md (Zeile „Benachrichtigungen blockieren nie“) und im Entwurfsgrundsatz in 03_5.
- Kapitelverweise per `\ref{chap:umsetzung}` und `\ref{chap:analyse}`.
- Hinweis zu 04_2/04_4 (nicht geändert): Dort stehen R-IDs, UI-38, M8, M11 ohne Erklärung bei erstem Auftreten; Erklärung in 05_5 und Schluss ergänzt, in 04_x durch den Autor von Kapitel 4 nachzuziehen.

## Kürzung K1a (2026-12-22)

- Nach Anhang B (`projekt/APPENDIX/anhang_b.tex`) verschoben: `tab:anf-quellen`, `tab:anf-uebersicht`, `tab:anf-muss`, `tab:anf-soll-kann`, `tab:anf-aenderungen`, `tab:anf-zuordnung` mit den zugehörigen Erläuterungen (R-054, Priorität der Vorgaben vom 9.11., Antworten vom 4.12., Zusatzregel zur Dämpfung). Die Belegzeilen oben gelten dafür weiter.
- Neu im Hauptteil: `tab:anf-praegend` (R-001, R-010, R-020, R-022, R-024, R-055, R-061, R-081). Anforderungstexte: LH, Spalte Anforderung (verkürzt). Die Auswahl als „prägend“ ist ein Vorschlag aus K1a, vom Verfasser zu bestätigen; die Spalte „Niederschlag im Paket“ verweist nur auf die Abschnitte, die es beschreiben.
- Der vollständige Wortlaut des Lastenhefts fehlt in Anhang B weiterhin (`\xrefoffen` bleibt).
- Offen (nicht geändert): `tab:anf-muss` nennt zu R-058 „bis zu drei Messungen“; das Lastenheft ist am 2026-12-21 auf bis zu vier gleichzeitig geöffnete Messdateien präzisiert (Vergleichsansicht 6 höchstens drei).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Sperrgrund der Probe-Anregung nur noch Verweis auf 4.2.6 (`sec:ansteuerung-probe`), 10-V-Pflichtgrenze auf 4.2.7.

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Betreuervorgaben: mündlich, Notizen des Verfassers; keine Freigabe des Lastenhefts dokumentiert (als Grenze im Text).
- Kann-Stand: R-074 und R-079 umgesetzt, am Messrechner nicht geprüft (Paketauftrag FINAL-TH-2; Code `software/src/ldv_automation/bericht`); R-072, R-077, R-078, R-082, R-083 Ausblick; R-003c zurückgestellt; R-040 gestrichen (Lastenheft).
