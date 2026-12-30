# Belegliste zu 5.3 „Erprobung am Messrechner“ (Rohfassung, KI-Entwurf, TH-5.3-R1, 2026-12-17)

Text: `05_3_erprobung_messrechner.tex`. Pfade relativ zu `in_progress/`. LB = Laborbuch. Nichts kompiliert, nur statisch geprüft.

| Aussage | Beleg |
|---|---|
| Drei Termine 2.11., 23.11., 3.12.; Software je Termin | LB 2026-11-02_messrechner-erster-termin, 2026-11-23_messrechner-com-trockenlauf, 2026-12-03_messrechner-skript-bandbreite |
| Termin 1: COM nicht registriert, parallele PSV 10.2/10.3/10.4; Software nicht am Gerät bestanden; Aufbau | LB 2026-11-02 („Ergebnis“, „Nicht erreicht“) |
| Tabelle 23.11. (Werte, Bewertung) | LB 2026-11-23 („Ergebnis“); `versuche/2026-11-23_messrechner/README.md` |
| Animationszeiten, Bilder/s, 6,3 s Prüfung | LB 2026-11-23; `versuche/2026-11-23_messrechner/messungen/animation_lokal.md` |
| Tabelle 3.12. | LB 2026-12-03_messrechner-skript-bandbreite |
| Gerätestand (bestätigt/offen) | `anforderungen/nachverfolgung.md` Spalte Stand (R-001, R-003a/b, R-010, R-011, R-030, R-080, R-081, R-090–R-092, R-020, R-024) |
| Nicht durchgeführt: T4–T6, Prüfdateien, D1–D3, Remotedesktop | LB 2026-11-23 „Nicht durchgeführt“; kapitel-map (Hinweis: kein Laborbucheintrag zum Versuch 2026-11-09) |
| Antworten Betreuer Pegel, Lagerung, offene O16 | LB 2026-12-04_antworten-daniel-florian (Wiedergabe durch Verfasser, nicht gegengeprüft) |

## Nicht belegt / Nutzer muss liefern
- Ergebnisse einer echten Messung (Scan mit Anregung): fehlen; Messen am Gerät nie bestätigt.
- Datenblatt PCB 288D01, Typschild Shaker; Empfindlichkeiten nur aus dem Laborbuch.
- Maßstab für die Bewertung der Animations- und Prüfzeiten (Anforderungswert) – nur UI-38 als nicht bestanden notiert.
- Rohdaten/Protokolle des 3.12. (laut LB noch nicht gesichert/hochgeladen); PSV-Ausgangsstand 3.12. nicht zurückgeladen.
- Schriftliche Betreuerbelege zu Pegel/Lagerung.
- Anhang „Protokolle der Messtermine“ (Platzhalter `\xrefoffen`).
- Offen: Daniels Antwort zu Abgleich Index 0 und 2; Versuchsplan Prüfdateien (T4–T6, K1–K10) nicht durchgeführt.
- Annahme: Thesis-Zählung „drei Termine“ aus Laborbuch; weitere Termine nach 3.12. nicht belegt.

## Nachträge TH-5.3-K1 (2026-12-17)
- Nachzug `\xrefoffen` -> `\ref` auf 5.3/5.4: 04_1:196, 04_4:72, 04_2:426 (dort bewusst nicht geändert).
- B1 (Erkundung): Spalte „Bestätigt“ im LB 2026-11-23 leer („–“); Tabelle nennt „alle Prüfpunkte ok“ nur als Programmausgabe.
- Skriptanbindung: LB 2026-12-03 belegt Nur lesen nur über die Oberfläche (Abschnitt 0); aus dem Skript Trockenlauf, Sperre, abgelehntes Messen (SK8–SK20). Prüfanleitung: `software/docs/pruefanleitung_skript_messen.md`, `skript.md`.
- UI-38: ADR-028/029 (Tempo/Lesbarkeit, Sichtprüfung am Messrechner).
- Zeiten (ruckelt, 6,3 s) rein deskriptiv, kein Maßstab im Repo.
- Doppelung mit 05_1 `sec:verif-geraet`: per `\ref` verwiesen; Tabellen bleiben als Einzelergebnisse.
- Betreuervorgaben (Abschnitt „Betreuervorgaben“): Zuordnung zu 3.4 mit Verfasser klären.
- Tempus: Berichte über Termine stehen im Präsens (KONVENTIONEN.md „durchgängig Präsens, auch in der Durchführung“).
- Nachzug TH-NACHZUG-1 (2026-12-22): Gerätestand ergänzt um Direktstart in MESSEN, Anregung im Messweg und `lade_set_datei` (nicht am Gerät bestätigt; ADR-051, ADR-052, ADR-053; NV R-080, R-081); Betreuervorgaben: Probe im Code gesperrt, Skript-Anregung mit Pflichtgrenze (ADR-051). Historische Testzeile „Messen freischalten ohne Verbindung bzw. Trockenlauf gesperrt“ (Test 3 am 23.11.; Laborbuch 2026-11-23) unverändert: beschreibt das Ergebnis des damaligen Termins, die Trockenlauf-Voraussetzung entfällt seit ADR-052.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang G.9. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 5.3.5 ist Vollfassung des Gerätestands; aus 4.2.8 und 5.1.5 übernommen: R-IDs, R-003 (Auslösen offen), Anzeige im Hinweisband, R-024, R-025, Einheit einzelner COM-Größen, Stand der Prüfanleitungen.
- 5.3.3 ist Vollfassung zu Bildzeiten und UI-38.
- Betreuervorgaben nach 4.6.1 verschoben.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Ergebnisse der drei Termine unverändert | Terminprotokolle, Anhang C; Kommentar für den vierten Termin |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Stufen wie in 5.1.6; R-020/R-023 über das Trockenlaufprotokoll vom 23.11.2026 (Δf 12,5 Hz, 400 Linien, 5000 Hz).

## FINAL-TH-5 (2026-12-30)

Installationsweg je Termin: 2.11. mit Paketen aus dem Internet, 23.11. offline (Laborbuch; Anhang C).

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Mängel vom 23.11. in 0.4.0 bearbeitet (Code, Tests); keine Nachprüfung am Messrechner.
