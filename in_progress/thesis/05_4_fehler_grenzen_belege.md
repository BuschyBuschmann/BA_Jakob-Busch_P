# Belegliste zu 5.4 „Fehler, Grenzen und Unsicherheiten“ (Rohfassung, KI-Entwurf, TH-5.3-R1, 2026-12-17)

Text: `05_4_fehler_grenzen.tex`. Pfade relativ zu `in_progress/`. Nichts kompiliert, nur statisch geprüft.

| Aussage | Beleg |
|---|---|
| Achsenfehler (1,5625 statt 0,625 Hz, Faktor 2,5, Zirkelschluss „Blockdauer 0,64 s“, Fachprüfung, Korrektur Δf = f_s/N, Abbildungen neu erzeugt) | LB 2026-11-02_k-achse-frequenzachse; LB 2026-11-02_messrechner-erster-termin |
| Referenzfall-Sollwerte bleiben gültig | thesis/05_1_verifikation_software_belege.md (FG-02 9, 2.3) |
| Befundtabelle (COM, Bandbreite, „Bis“, gesperrte Einstellungen, Verbinden, UI-38) | LB 2026-11-23, 2026-12-03 |
| Bandbreite nur als PSV-Stufe, Zurücklesen | KONVENTIONEN.md „Hardware“ (ADR-031); LB 2026-11-26_bandbreite-psv-stufen (nicht neu gelesen) |
| Abgleich Index 0/1/2 | LB 2026-11-23 (Test 2) |
| Peak-Fit PSV = Kleinste Quadrate Einmassenschwinger | `\cite{polytec2022psvhandbuch}` S. 9-11 (Prüfstand volltext teilweise) |
| ζ-Abweichung +5…+9 %, auflösungsbegrenzt, M11 offen, keine PCA | LB 2026-11-02_messrechner-erster-termin; thesis/05_2_validierung_psv_rohfassung.tex | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| Polarität Ref1/Ref2 (M8) offen | LB 2026-11-02_k-achse (Offene Punkte); LB 2026-11-23 (Frage „Inv.“) |
| Simulator ohne .svd; Fake ohne `CDispatch.__call__` | LB 2026-12-17_a8-r024-achsenabgleich; LB 2026-11-02_k-achse |

## Nicht belegt / Nutzer muss liefern
- Ergebnis Polaritäts-Kontrollversuch D2; Datenblatt PCB 288D01.
- M11 an Spitzen ohne Kennzeichen (Messung am Gerät).
- Messunsicherheiten (Vibrometer, Kraftsensor); Einfluss der Lagerung – nichts im Repo.
- Wirkung des Achsenfehlers auf weitere Zwischenergebnisse (nicht dokumentiert).
- Der Zeitvergleich manuell/automatisch (5.5) ist hier nicht behandelt.
- Nicht geprüft in dieser Rohfassung: ergebnisse_7b.md und FG-02 8 im Original (nur über Laborbuch/05_2).
- Quellen für allgemeine Fehlerbetrachtung/Unsicherheit (GUM o. ä.) nicht in literatur.bib.

## Nachträge TH-5.3-K1 (2026-12-17)
- Achse: LB 2026-11-02_messrechner-erster-termin: Abtastrate der Datei 2500 Hz, Blockdauer 1,6 s; Leser deutete das Feld als Bandbreite statt Abtastfrequenz (LB k-achse: Feld Fft @4 = Abtastfrequenz). N = Zahl der Abtastwerte je Block, keine Zahl genannt.
- ADR-031 (Bandbreite als PSV-Stufe) steht nur hier; im Text `\xrefoffen{Anhang: Entwurfsentscheidungen}`.
- Peak-Fit: Handbuch V10.1 (polytec2022psvhandbuch, S. 9-11: kleinste Quadrate, Zeta = Dämpfung/(2 f_max), nur kleine Dämpfungen); „Einmassenschwinger“ dort nicht belegt, entfernt. Gerät PSV 10.4; Übereinstimmung der Versionen nicht geprüft.
- Schlusssatz auf Stand der Tabelle beschränkt (behoben: COM, Bandbreite, Von/Bis; offen: UI-38, Verbinden, Einstellungsdialog, Achsenabgleich nach Scan).
- Präsens durchgängig, Termine im Präsens (KONVENTIONEN.md).
- Nachzug `\xrefoffen` in 04_1:196, 04_4:72, 04_2:426 durch `\ref` (dort nicht geändert).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 5.4.1 ist Vollfassung des Achsenfehlers; aus 4.3.3 und 5.1.3 übernommen: Entdeckung beim Vergleich mit File Access und PSV-Export, unberührte dimensionslose Größen, „plausibles“ Satzfeld, seitherige Prüfung.
- 5.4.2 ist Vollfassung des Bandbreitenbefunds.
- 5.4.4: Beispiel `CDispatch` nur noch in 5.1.1.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Befunde unverändert, Marker als Grenze formuliert | Tabelle oben |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Nur sprachlich geändert (Präsens, Satzteilung, COM-Objekt).

## FINAL-TH-5 (2026-12-30)

Verweis auf Tabelle tab:fehler-befunde ergänzt.

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Befundzeile Animation ergänzt (Bildrate, fehlende Meldung), neue Zeile Plausibilitätsprüfung 6,3 s (Protokoll 23.11., W2); Stand: in 0.4.0 bearbeitet, am Gerät nicht bestätigt.
