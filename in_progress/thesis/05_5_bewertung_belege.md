# Belegliste zu 5.5 „Bewertung“ (Rohfassung, KI-Entwurf, TH-46-55-R1, 2026-12-18)

Text: `05_5_bewertung.tex`. Pfade relativ zu `in_progress/`. LB = Laborbuch. Nichts kompiliert, nur statisch geprüft (Klammern, Umgebungen, Querverweise auf vorhandene Labels). **Der Zeitvergleich manuell/automatisch ist nicht gemessen; der Abschnitt enthält nur Rahmen und Methode, keine Ergebnisse.**

| Aussage | Beleg |
|---|---|
| Reproduzierbarkeit und Dokumentation als Ziel; manueller Ablauf (Punkt eingeben, ausrichten, anregen, starten; einzeln eingeben, Anwesenheit nötig); Einrichtung/Geometrie/Ausrichtung bleiben in PSV; keine vollständige Modalanalyse | `planung/expose.md` Absätze Problemstellung und Ziel (Zeilen 20–22) |
| 5.5-Inhalt (Reproduzierbarkeit, Zeitaufwand gleiche Reihe manuell/Software, Grenzen) | `planung/gliederung.md` Zeile 5.5; `planung/expose.md` Zeile 79 (Nutzer, 2026-10-29) |
| Messprotokoll-Inhalt (R-020), Frequenzachse im Protokoll (R-023), Schemata, Nachweis-.set unbestätigt | `thesis/04_2_ansteuerung_warteschlange.tex` Abschnitt Messprotokoll; `anforderungen/nachverfolgung.md` R-020, R-023 |
| Einstellungen Soll/Ist/Status; Zurücklesen; Abweichung = Fehler; Bandbreite am Gerät bestätigt | `anforderungen/nachverfolgung.md` R-011, R-090, R-091; KONVENTIONEN.md „Hardware“ |
| Git-Hash, Versionsnummer, Konfig ins Protokoll, Rohdaten nie überschreiben, SHA-256 der Exporte, Streuung ddof=1, Zufall nur per Seed | KONVENTIONEN.md „Messdaten“, „Hardware“, „Polytec-Konventionen“ (Streuung, AW-F1) |
| Achsenabgleich nach Scan nur Simulator | `anforderungen/nachverfolgung.md` R-024; `thesis/05_3_erprobung_messrechner.tex` |
| Kohärenz als Linearitätsmaß, Pegelreihe erwünscht | LB 2026-12-04_antworten-daniel-florian (Wiedergabe durch Verfasser) |
| Kriterien K1–K10 des Versuchsplans (Plausibilität der Warteschlangen-Messungen); Planwert 17,8 s je Punkt, R/A ≈ 2,7 min (Kennzeichen [N, A] = Annahme) | `versuche/2026-11-09_pruefdateien-warteschlange/versuchsplan.md` Abschnitte 1 und 4 (K1–K10 nicht im Einzelnen gelesen); 9 × 17,8 s = 160,2 s ≈ 2,7 min nachgerechnet |
| Wiederholungsmessung als Vorschlag (T8, B-5) | `versuche/2026-11-02_prototyp/tagesanalyse.md` Abschnitt 5 (Vorschlag, nicht durchgeführt) |
| Datenweg gegenüber PSV bestätigt (Spektren, H1) | `versuche/2026-11-02_prototyp/ergebnisse_7b.md` M1, M4; `thesis/05_2_validierung_psv_rohfassung.tex` |
| Grenzentabelle: R-081, R-092 (gesperrt bis O16, Laserregeln), R-090/R-091, Einstellungsdialog gesperrt, UI-38, Verbinden nach Skriptende, ζ +5…+9 %, M11, M8, keine PCA, Messunsicherheit, Simulator ohne .svd | `anforderungen/nachverfolgung.md` (Spalte Stand); `thesis/05_3_erprobung_messrechner.tex`; `thesis/05_4_fehler_grenzen.tex`; LB 2026-12-04 | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| Eine Lagerung, ein Prüfling; Software setzt keine Lagerung voraus | LB 2026-11-02; LB 2026-12-04 |
| Messen am Gerät nie bestätigt; T4–T6 nicht durchgeführt | `thesis/05_3_erprobung_messrechner.tex` Abschnitt Gerätestand; LB 2026-11-23 |

## Als Vorschlag des Verfassers/Autors gekennzeichnet (nicht belegt)
- Messgrößen und Erfassungsweise der Tabelle Zeitvergleich (Gesamtdauer, Bedienzeit, Messzeit je Punkt, Fehler; Stoppuhr/Notiz); Bedingungen (gleiche Parameterreihe, Reihenfolge festhalten wegen Lerneffekt).
- Vergleich von Frequenz, Dämpfung und Kohärenz über Wiederholungsläufe.
Beides ist Methode, kein Ergebnis; der Verfasser muss es bestätigen oder ändern.

## Nicht belegt / Nutzer muss liefern (acht `\belegfehlt`, zwei `\xrefoffen`)
1. Ergebnis der Wiederholungsmessungen (Streuung).
2. Akzeptanzgrenzen für die Streuung (Betreuer/Lastenheft).
3. Gemessene Zeiten manuell und automatisch (Tabelle: vier Zellen) und Größe der Messreihe.
4. Anforderungswert für Reaktionszeit der Oberfläche (UI-38).
- `\xrefoffen`: Tabelle Streuungen; Tabelle gemessene Zeiten.
- Nicht geprüft: Matrix-Zeilen jenseits der genannten Anforderungen; K1–K10 im Wortlaut; Aussage „Prüfstand“ ohne Literatur (kein Zitat gesetzt).

## Korrektur TH-16-K1 (2026-12-18)

- „stimmen mit PSV überein“ präzisiert auf PSV-Werte der Vergleichsdatei (nicht PSV-Anzeige).
- R-IDs: Satz zu Kennungen mit Verweis auf Anhang Lastenheft; UI-38 (Prüfpunkt Animation, `04_4` Abschnitt ausw-animation), M8, M11 (Tabelle ausw-annahmen in `04_4`) und T4 bis T6 in Worten erklärt.
- Captions ohne interne Unterlagen (Nachverfolgungsmatrix, Exposé, Laborbuch); Belege stehen hier: Matrix Spalte Stand R-020, R-023, R-024, R-081, R-090 bis R-092; Laborbuch 2.11., 23.11., 3.12., 4.12.2026.
- Satz zu „getestet (Simulator)“ an die Tabellenwortlaute („nur Simulator“, „im Simulator getestet“) angepasst.
- 05_3 (nicht geändert): „Drei 3D-Abgleiche“ vgl. Hinweis in `04_6_versuchsaufbau_belege.md`.
- Nachzug TH-NACHZUG-1 (2026-12-22): Grenzentabelle Zeilen „Messen am Gerät“ und „Anregung und Laser“ an ADR-051 und Sperren-Inventar angepasst (Probe im Code gesperrt; Anregung im Messweg Simulator, am Gerät nicht erprobt).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- `tab:bew-grenzen` auf Grenze, Stand und Verweis gekürzt (Zeilen vollständig, Label unverändert).
- Dopplung zu „nur Simulator“ und offenen Betreuerfragen gebündelt.

## Korrektur K3-KORR (2026-12-22)

- Einstellungen von PSV: Linienzahl 800 und Mittelung Magnitude 10 „in PSV wie gesetzt“ (LB 2026-11-23, Test 1, Trockenlauf über die Oberfläche); Bandbreite, Von, Bis und Mittelung 5 Soll = Ist (LB 2026-12-03, Trockenlauf über das Skript). Einstellungsseite R-090/R-091: am Gerät nichts bestätigt (Matrix).
- Fazit: vier fehlschlagende Darstellungstests ergänzt (LB 2026-12-21_a5-3, „Verifikation“; `TODO.md`); 22.12. nachgeführt: Ursache geklärt und im Test behoben, voller Lauf nach dem Fix offen (Analyse DAR-ROT-1, Fix DAR-ROT-2); 23.12. nachgeführt: Standardlauf in Abschnitten mit 5244 bestanden, 1 übersprungen, 93,29 %, alle vier Darstellungstests bestehen (Belegdatei 05_1, Nachtrag TH-ZAHL-1).

## Nachtrag THESIS-FG08 (2026-12-28)

- Fazit: Teststand auf Lauf vom 25.12.2026 nachgeführt (5495 bestanden, Teilmengen ohne Gesamtlauf der Oberflächentests). Beleg: LB 2026-12-25_gesamtreview-software „Verifikation“; Belegdatei 05_1, Nachtrag THESIS-FG08.

## Nachtrag THESIS-FG08-K (2026-12-28)

- Nr. 11: Fazit zur Oberfläche eingeschränkt: 935 Oberflächentests am 25.12. nicht ausgeführt, letzter Oberflächenlauf in `tab:verif-laeufe` vom 17.12. (Zeile A8, 900); Formulierung „Im Lauf … bestehen 5495 Tests“. Gleiches in `06_schluss.tex`.

## Nachtrag THESIS-FG08-K2 (2026-12-28)

- R4: Fazitsatz in drei Sätze geteilt (Verifikation, Einschränkung Oberfläche, Erprobung am Gerät), Inhalt unverändert.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Wiederholbarkeit und Zeitaufwand nicht nachgewiesen | keine Messung vorhanden; Tabelle der Zeiten entfällt, LaTeX-Kommentare markieren die Stellen für Ergebnisse |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Tabelle der Grenzen um die Spalte „offener Nachweis“ ergänzt; sie ersetzt die Ausblickstabelle in Kapitel 6.

## FINAL-TH-6 (2026-12-30)

Zeile Anregung und Laser um den Weg über die Oberfläche ergänzt (ADR-061, Konsequenzen).

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Tabelle offener Punkte: Überarbeitung der Animation am Messrechner nicht geprüft.
