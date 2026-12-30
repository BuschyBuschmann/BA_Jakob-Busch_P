# Belegliste zu Kapitel 6 „Schlussfolgerung und Ausblick“ (Rohfassung, KI-Entwurf, TH-16-R1, 2026-12-18)

Text: `06_schluss.tex` (6.1 Zusammenfassung, 6.2 Ausblick). Nichts kompiliert, nur statisch geprüft. Pfade relativ zu `in_progress/`. Leitfragen der Vorlage (`CHAPTERS_CONTENT/06_conclusion.tex`): Was wurde gemacht · Hauptergebnisse · Ziel erreicht · Forschungsbedarf. Alle Ergebnisse stehen nur so da, wie Kapitel 5.1 bis 5.5 und die Matrix sie belegen.

| Aussage | Beleg |
|---|---|
| 55 gültige Anforderungen | `thesis/03_4_anforderungen.tex` (Tab. `tab:anf-uebersicht`) |
| Aufbau des Pakets, Warteschlange, Leser, Auswertung, Oberfläche | `thesis/03_5`, `04_2` bis `04_5` |
| Am Gerät bestätigt: Verbinden, Lesen, Abgleich lesen, Bandbreite Von/Bis (3.12.), Trockenläufe, Skriptanbindung, Nur lesen | `thesis/05_3_erprobung_messrechner.tex` (Gerätestand); Matrix R-001, R-003a/b, R-010, R-011 |
| Oberfläche teilweise bestätigt; UI-38 nicht erfüllt | `thesis/05_5_bewertung.tex` Tab. `tab:bew-grenzen`; Matrix R-058 |
| 5244 Tests bestanden, ein Test übersprungen, 93,29 % (Standardlauf 23.12. in Abschnitten, Lauf des Orchestrators); vorher 5232 (voller Lauf 21.12., vor NACHB-1); vier Darstellungstests am 22.12. fehlgeschlagen, Ursache geklärt (Rechner-rc `no_hinting`, Test außerhalb Stilkontext), im Test behoben und im Lauf vom 23.12. bestanden (Analyse DAR-ROT-1, Fix DAR-ROT-2; vorher: 5082, 17.12.) | LB 2026-12-21_a5-3-anregung-im-messweg „Verifikation“; `TODO.md` („4 Tests rot“); `05_1` Tab. `tab:verif-laeufe` |
| Datenweg gegen PSV; Modenfit ζ 5 bis 9 % über PSV (+8,8 %, +5,0 %), beide Spitzen auflösungsbegrenzt | `thesis/05_2_validierung_psv_rohfassung.tex`; `05_5` Tab. Grenzen | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| Fehler der Frequenzachse (Δf 1,5625 Hz statt 0,625 Hz) | `thesis/05_4_fehler_grenzen.tex` (`sec:fehler-achse`) |
| Keine echte Messung; T4 bis T6, Skript-Messung (R-081), R-024 am Gerät offen; Zeitvergleich ohne Ergebnisse | `thesis/05_3` (Gerätestand), `05_5` (Zeitaufwand); Matrix R-023, R-024, R-081 |
| Probe-Anregung im Code gesperrt; Anregung im Messweg (A5-3) im Simulator getestet, am Gerät nicht bestätigt; Betreuerantworten zu Amplitudengrenzen und Laserregeln fehlen (Nachzug 2026-12-22; vorher: A5-3 zurückgestellt) | `thesis/05_3` (Betreuervorgaben); Matrix R-081, R-092 (Nachträge 2026-12-21/22); ADR-051; Lastenheft O16 |
| Polarität Ref1/Ref2 offen (M8); Messunsicherheit, Lagerung nicht quantifiziert; nur ein Prüfling | `thesis/05_4_fehler_grenzen.tex` (`sec:unsicherheiten`); `05_5` Tab. Grenzen |
| Kann-Anforderungen R-078, R-079, R-082, R-083 offen; R-056 Rechenkern umgesetzt, Leser offen; R-054 gestuft; R-040 gestrichen | `anforderungen/lastenheft.md`; `anforderungen/nachverfolgung.md` Spalte Stand |
| Akzeptanzgrenzen für Streuung nicht genannt | `thesis/05_5_bewertung.tex` (`\belegfehlt` Akzeptanzgrenzen) |

**Aussagen, die der Verfasser selbst treffen muss (Vorschlag gekennzeichnet):**
1. Bewertung der Zielerreichung (6.1 „Wurde das Ziel erreicht“): Vorschlag „als Software erreicht, am Gerät nur teilweise nachgewiesen“; im Text als `\todo` markiert. Der Schlusssatz der Tabelle `tab:schluss-ergebnisse` und die Gewichtung der Hauptergebnisse sind ebenfalls Vorschlag.
2. Reihenfolge und Gewichtung der Punkte im Ausblick; „Als nächster Schritt“ ist ein Vorschlag, kein Beschluss der Betreuer.
3. Weiterverwendung am Institut (F18): ungeklärt, `\todo` im Text.
4. Eine Aussage zum Forschungsbedarf über das Paket hinaus (Leitfrage der Vorlage) ist nicht belegt und fehlt bewusst; wenn gewünscht, vom Verfasser zu ergänzen.

**Lücken:** 0 `\belegfehlt`, 2 `\todo`. Die Aussagen der Betreuer zu Anregung und Lagerung sind nur als Wiedergabe des Verfassers belegt (wie in 5.3).

## Korrektur TH-16-K1 (2026-12-18)

- Kausalaussage „Der Grund ist …“ ersetzt: Anregung gesperrt bis zur Klärung der Laserregeln und des Amplitudenlimits; keine Aussage, dass deswegen keine Messung erfolgte (LB 2026-12-03: „nicht möglich an diesem Tag“; ADR-044 erlaubt Messungen aus dem Skript ohne Anregung).
- Tabelle „Auswertung gegen PSV“: Vergleichsdatei, Stand „PSV-Anzeige offen“.
- Captions ohne interne Unterlagen; R-IDs mit Verweis auf Anhang Lastenheft; UI-38, T4 bis T6, A5-3 (Teilschritt der Skript-Messung ohne Person, LB 2026-12-17_a5-skript-messen-ohne-person) und R-040 in Worten erklärt.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Nur Verweisziel `sec:erprobung-vorgaben` durch `sec:aufbau-pruefling` ersetzt.

## Nachtrag THESIS-FG08 (2026-12-28)

- Tabelle Zielerreichung (Zeile Verifikation) und Fazit: statt 5244 (Standardlauf 23.12.) jetzt 5495 bestanden, 1 übersprungen, Lauf vom 25.12.2026 in Teilmengen ohne Gesamtlauf der Oberflächentests (LB 2026-12-25_gesamtreview-software „Verifikation“). Die Aussage zu den vier Darstellungstests (22.12. fehlgeschlagen, am 23.12. bestanden) bleibt. Abdeckung steht im Schlusskapitel nicht.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Antwort auf die Leitfrage | Abschnitte 5.1, 5.3, 5.5 |
| Kann-Anforderungen im Ausblick | anforderungen/nachverfolgung.md (R-003c, 072, 077, 078, 082, 083) |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Tabelle tab:ausblick-offen entfernt, Inhalt in tab:bew-grenzen (5.5.3).

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Zeile Oberfläche: Überarbeitung der Animation ungeprüft.
