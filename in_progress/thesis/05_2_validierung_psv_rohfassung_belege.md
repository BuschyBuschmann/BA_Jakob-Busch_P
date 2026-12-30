# Belege 05_2 Validierung gegen PSV (Korrektur TH-5.2-K1, 2026-12-17)

Auflagen des Re-Gutachtens vom 16.12. (FREIGABE MIT AUFLAGEN): Der Wortlaut ist in TODO.md, ki-nutzung.md, kapitel-map.md und den Laborbucheinträgen vom 16./17.12. nicht protokolliert ("Stand der Auflagen nicht protokolliert"). Umgesetzt wurden daher die dort und im Paket genannten Punkte (Konsistenz, Gerätestand, V&V, H1-Formulierung); der Wortlaut des Gutachtens ist nachzureichen.

## Aussagen und Belege

| Aussage | Beleg |
|---|---|
| Rechner BEOWOLF, PSV 10.4.0.1, Kopien von `20261012_ref_Mitte.svd`, nichts gespeichert, Label 132 | `in_progress/versuche/2026-11-02_prototyp/ergebnisse_7b.md` (Kopf) |
| CPH bitgleich; H1 des Golden Files gegen CP/AP_Ref1 des Lesers rel. <= 5,8e-8; Aussage "Datei speichert kein H1" gestrichen (nicht belegt: E7b M1/M4 und FG-02 9.9 sagen nur, die CSV enthalte H1; Laborbuch 2026-10-30 nennt "von PSV gespeicherte Größen" inkl. Bandnorm H1; Golden File = CSV, FG-02 Z.84/740 "PSV-Export", E7b Kopf: daten_lesen.py/File Access) | ergebnisse_7b.md M1, M4; FG-02 9.9; Laborbuch 2026-10-30_w5 |
| Punktmittel <= 9,3e-7; 5,8e-8 durch float32-Rundung (rel. 6e-8) erklärt, für 9,3e-7 nicht gesondert nachgewiesen | FG-02 (Zeilen 191, 526), E7b M1 ("float32-Rundung"), W2 |
| Ort: PSV-Anzeige/Peak-Fit am Messrechner; Leser gegen Golden File = Rechnung mit der Datei, Ort im Prüfbericht nicht genannt | ergebnisse_7b.md Kopf |
| Aussageart Zeitdaten/Massenlinie: nur Rechenkern, PSV-Gegenprobe offen | nachverfolgung.md R-056/R-057 |
| aufloesungsbegrenzt vergibt die eigene Spitzenfunktion (B/Δf = 0,89; 1,44 < 3) | FG-02 Z.376, 548, 550 |
| Bandnorm 50,4776 mm/s/N, neun Linien, 158,75 bis 163,75 Hz; PSV-Anzeige 50,48 | ergebnisse_7b.md M10 (Band-Cursor 158,8 bis 163,8 gerundet, 50,478); FG-02 Abschnitt 8 |
| Spitzen 160,7/247,7 Hz (PSV), 160,563/247,669 Hz (Fit), zeta +8,8 % / +5,0 %; beide aufloesungsbegrenzt; M11 teilweise | ergebnisse_7b.md M11 und B-1-Zeile | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| Peak-Anpassung kleinste Quadrate, Handbuch Version 10.1, erprobt mit 10.4 | `polytec2022psvhandbuch` S. 9-11 (Volltext); 05_4 Abschnitt grenzen-psv |
| Absolute Kalibrierung nicht geprüft; Spitzenwert-Deutung PSV-intern | ergebnisse_7b.md M4 |
| V&V-Abgrenzung (Verifikation 5.1, Validierung 5.2) | 05_1 Abschnitt verif-strategie, Zeile 30 bis 31 |
| R-050, R-051: PSV-Anzeige offen | `in_progress/anforderungen/nachverfolgung.md` |
| Lokales System: Kern, RF-L1 bis RF-L8, am Gerät nicht bestätigt | FG-06; Laborbuch 2026-12-16_b2-lokales-ks-kern |

## Geänderte Stellen

Einleitung (V&V, Gerätestand, PSV als Vergleichswert); Datenweg (Reichweite der Anzeige-Aussage präzisiert); Spitzen (Handbuchversion, eine Datei/ein Punkt). `\belegfehlt` im Text: vorher 0, nachher 0 (V&V-Quelle steht als `\belegfehlt` in 05_1).

## Nicht belegt / nur Nutzer

1. Wortlaut der Auflagen des Re-Gutachtens (nicht auffindbar).
2. PSV-Anzeige für Spektren, H1, Punktmittel (R-050/R-051) und PSV-Gegenprobe R-056 (Zeitdatenspektren): Messung am Messrechner.
3. Ursache der Abweichung 9,3e-7 (nicht gesondert nachgewiesen), Toleranzen für Spitzen ohne Kennzeichen (M11), absolute Phase (M8), Geometrie-KS (M12), Amplitudengang bis 1 kHz. Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft (Abschnitt val-spitzen jetzt nur offener Punkt).
4. Zweite reale Messdatei für MAC/Kennwerte.
5. Volltexte (Bendat/Piersol, Ewins/Maia, Allemang) betreffen 4.4, nicht 5.2.
6. Quelle für Definition V&V (offen in 05_1).
7. Nicht kompiliert; nur Text- und Labelprüfung (sec:verifikation-software, sec:erprobung-geraetestand, sec:grenzen-psv existieren).

## K2 (2026-12-17)
Befunde 1-8 umgesetzt: Z.45 umformuliert (auch 05_4), H1-Behauptung gestrichen und Golden-File-Definition in 04_3 angeglichen (04_1:192 stimmt bereits: Vergleichsdatei), Ort getrennt, Kürzel per Verweis auf tab:ausw-annahmen, Tabellenzeile Zeitdaten/Massenlinie, Bandwerte in Datenweg, Datum 17.12. Nicht kompiliert.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 5.2.1 ist Vollfassung des Vergleichs mit dem Golden File (x, y, z bitgleich, Bedeutung des Labels, Zeitpunkt nach der Achskorrektur). 5.2.2 führt den offenen Vergleich des Modenfits mit der Peak-Anpassung (M11).

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Vergleichswerte unverändert | Tabelle oben |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Vergleich mit PSV ausdrücklich an einer Datei; H1 und Bandnorm am Punkt 132, Punktmittel über 135 Punkte. Tabelle je Darstellung nach Anhang G (sec:app-pr-darstellung).

## FINAL-TH-5 (2026-12-30)

„Ein belastbarer Vergleich“ statt „Ein Vergleich“; Zahlen und Termin bleiben nach der Festlegung vom 21.12.2026 draußen. Alternative Fassung nur als Kommentar, Einsatz nur nach Entscheidung des Verfassers.
