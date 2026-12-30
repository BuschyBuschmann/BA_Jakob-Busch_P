# Belege zu Abschnitt 3.3 „Betriebsschwingformen und Dämpfungsschätzung“ (Rohfassung, KI-Entwurf, Paket TH-23-R1, Stand 2026-12-18)

Text: `in_progress/thesis/03_3_betriebsschwingformen_daempfung.tex`. Pfade relativ zu `in_progress/`. FG = `fachgrundlagen/`. `\belegfehlt` im Text: 2. Nicht kompiliert; nur statisch geprüft. Die Umsetzung steht in 04_4; Zahlen stehen dort teils doppelt (z. B. Diskretisierungstabelle `tab:ausw-diskretisierung`), eine der beiden Stellen kann auf die andere verweisen.

## Aussagen und Belege

| Aussage im Text | Beleg |
|---|---|
| Betriebsschwingform als Arbeitsdefinition (Verteilung der komplexen Amplitude bei fester Frequenz) | FG-02 3.6 (Verwendung), keine Literaturdefinition → `\belegfehlt` |
| Linienwahl k* = argmin, Gleichstand kleinere Linie | FG-02 3.6 |
| v̂ = CPH an k* oder H1; Momentanwert Re{v̂ e^{iθ}}; ohne Referenz nur √AP | FG-02 3.6 |
| 3D-Kennwerte: Betrag² des Momentanvektors = ½S + ½Re{e^{2iθ}T}; Maximum/Minimum; Ungleichungskette | FG-02 3.6 (Formeln); Herleitung der Gl. (Betrag) hier nachvollzogen (Summe der Quadrate von Re{v_c e^{iθ}}) |
| Hersteller: Farbcode aus Ax, Ay, Az, alle Werte positiv, keine Phasenanzeige für 3D, Verformung nur skaliert (S. 14-8) | `polytec2015theory` Abschn. 14.5, S. 14-8 (Quellentabelle 2.2/3.3) |
| Spitzenkriterium, Parabelinterpolation δ, f_sp, ŷ | FG-02 3.9 Schritt 1 und 2 |
| Diskretisierungstabelle (B/Δf = 0,64; 1,0; 2,0; 3,0; 6,0) | FG-02 3.9 (Prüfskript, K1-3) |
| Ab B ≥ 3Δf Fehler von B ≤ 5,21 %, Kennzeichen `aufloesungsbegrenzt` | FG-02 3.9 (Warnkennzeichen, n_min = 3) |
| Zwei Moden enger als etwa B: eine Spitze, +52 % Breite bei 0,5 B | FG-02 3.9 „Grenze“; RF-M1 (9.4) |
| Herleitung |Y|⁻², Maximum 1/c, ω₂−ω₁ = c/m = 2ζω_n, ω₁ω₂ = ω_n² | FG-02 3.9 „Herleitung der Gültigkeit“ [A]; Zwischenschritte hier nachvollzogen |
| B = f_r − f_l, Q = f_sp/B, ζ = B/(2 f_sp); Interpolation der Kreuzungen | FG-02 3.9 Schritt 3 |
| PSV: Dämpfung (−3 dB) = volle Breite bei 3 dB unter Maximum; Q = f_max/Dämpfung (Gl. 9.1); ζ = Dämpfung/(2 f_max) (Gl. 9.2); nur kleine Dämpfung | `polytec2022psvhandbuch` S. 9-10/9-11 (am PDF bestätigt); Quellentabelle 3.3 |
| Tabelle Mobilität/Rezeptanz/Akzeleranz (ζ = 0,01: 2,000; 2,0002; 2,001 Hz; ζ = 0,05: 10,000; 10,025; 10,127 Hz) | I2 Abschnitt 6.1 (FG-04 des Vorschlags) und FG-02 3.9 („gilt nur näherungsweise“); in diesem Paket mit numpy nachgerechnet (fn = 100 Hz, Raster 1e-4 Hz): 1,99999; 2,00019; 2,00099; 9,99999; 10,02521; 10,12673 Hz |
| Modenabstand 3B: Fehler ≤ 0,5 % bzw. +0,5 %; 1,5 B: +2,4 % / +3,5 % | FG-02 3.9 (Kennzeichen `nachbarmode`); RF-M2/M3 in 9.4 |
| Modellform Ŷ(ω) = Σ iωR_r/(ω_r²−ω²+2iζ_rω_rω) + C, Einheiten, R = 1/m | FG-03 2 |
| Fit: lineare Teilaufgabe, nichtlinear über (f_r, ln ζ_r), Levenberg-Marquardt, Variablenprojektion | FG-03 3.2 |
| Exakt bei B/Δf = 0,64 (RF-F1); Impulsanregung: geometrische Summe, Faktor 1−e^{pT} | FG-03 3.1 [A, N] |
| ρ-Definition; ρ_max = 0,10 (`modell_passt_nicht`) | FG-03 3.2, 3.4 (Vorschlag, einstellbar) |
| Grenzen: ζ < 0,2, linear; Rauschen 1 % → σ_ζ/ζ = 1,35 %, 3 % → 4,2 %; Burst-Chirp ≤ 2,4 % bis Rest 0,67; Hann auf transienten Daten nicht geprüft; Frequenzmaßstab ändert ζ, ρ nicht | FG-03 3.6 (RF-F2, RF-F5) |
| Ein-Moden-Fit bei 2 % Abstand +106 %, Zwei-Moden-Fit exakt | FG-03 3.1 Pkt. 5 (RF-F3) |
| Umsetzung Abschnitt 4.4; Vergleich mit PSV Abschnitt 5.2 | Labels `sec:ausw-modenfit`, `sec:validierung-psv` |

## Nicht belegt / Nutzer muss PDF liefern

1. **Ewins, Modal Testing** (`ewins2000modal`; Peak-Picking, Halbwertsbreite, Kreisanpassung) und **Maia/Silva** (`maia1997theoretical`): Volltext für die Gültigkeit der Halbwertsbreitenmethode (Priorität A). Belegt ist nur die Definition der PSV-Software.
2. **Definition der Betriebsschwingform** (Schwarz/Richardson 1999 UNSICHER, Ewins 2000): das Theory Manual definiert den Begriff nicht.
3. FG-02 und FG-03 sind Fachgrundlagen des Experten (freigegeben bzw. „am Gerät nicht bestätigt“), keine Literatur. Alle numerischen Referenzfälle (RF-…) sind synthetisch; die Dateibefunde (M11) stehen in 5.2.
4. `allemang1998unified`, `peeters2004polymax` nur als Hinweis „zur Vertiefung“ (metadaten).
5. Das Hersteller-Seitenpaar S. 9-10/9-11 gilt für Version 10.1; erprobt wird 10.4 (siehe 5.4).

## Hinweise

- Frequenzangaben der Beispieldatei in FG-03 (z. B. „401 Hz“) wurden bewusst nicht übernommen; sie standen mit der alten Achse im Umlauf.
- Umfang: ca. 1 550 Wörter, drei Tabellen, zehn Gleichungen, etwa 4 Seiten.

## Nachträge Korrektur TH-23-K1 (2026-12-18)

- 3D-Farbcode: Gl. 14.1 des Theory Manuals (Software 9.1) am PDF-Bild (PDF-Seite 92, gedruckt S. 14-8) geprüft: A = √(Ax²+Ay²+Az²), Ax, Ay, Az = in den Koordinatenrichtungen gemessene Komponenten; alle Werte positiv, keine Phasenanzeige für 3D. Ob Ax..Az Amplituden oder Momentanwerte sind, steht dort nicht; die Gleichsetzung mit √S₁ wurde entfernt.
- Schwelle „Abstand weniger als etwa B“ entfernt; belegt ist nur der Referenzfall 0,5 B (+52 %).
- Diskretisierungs- und Frequenzgangtabelle: Skript nicht im Repository, im Text benannt.
- Symbolliste (Kollisionen aufgelöst): Linienindex k (Frequenzlinie); Steifigkeit k_s; Dämpfung c; Komponentenindex j; Blockdauer T; S₁ = Σ|v̂_j|², S₂ = Σ v̂_j² (vorher S und T). Abhängige Dateien (z. B. 04_4) nutzen eventuell noch S, T, c als Komponentenindex und müssen angeglichen werden.
- Kapitelabschlusssatz am Ende der Datei ergänzt (verweist auf 3.4).
- `\belegfehlt` im Text: vorher 2, nachher 2.

- Dämpfungsvergleich entfernt 2026-12-21 (Nutzerentscheidung): Abschnitt 3.3, Satz zum Vergleich mit der Peak-Anpassung, jetzt als offener Punkt; wird am Messrechner neu geprüft.

## Kürzung K1a (2026-12-22)

- Nach Anhang D.2 (`projekt/APPENDIX/anhang_d.tex`, Belege in `anhang_d_belege.md`) verschoben: `eq:ods-betrag` mit Vergleich zur 3D-Darstellung der PSV-Software, `eq:ods-parabel`, `tab:ods-diskret`, `eq:ods-mobilitaet`, `eq:ods-breite`, `tab:ods-frfarten`, Zahlen zum Modenabstand (3B, 1,5B), `eq:ods-abschnitt`, Liste der Fitgrenzen, Referenzfall zum Ein-Moden-Fit.
- Im Hauptteil: `eq:ods-momentan`, `eq:ods-zeta`, `eq:ods-modell`, Definition von S₁ und S₂ (Verweis aus 4.4) und PSV-Definition der Dämpfung (Verweis aus 2). Unterabschnitte 3.3.2/3.3.3 zusammengelegt; alle bisherigen Labels bestehen weiter.
- `\belegfehlt`: 2 im Hauptteil, unverändert.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 3.3 ist Vollfassung für Linienwahl, komplexe Amplitude, 3D-Kennwerte (d_max, d_min, v_3D), Spitzensuche und PSV-Definition der Dämpfung; aus 4.4 übernommen: Empfehlung von H1 bei schwankender Anregung, Ungleichung der Kennwerte, Methode der kleinsten Quadrate (PSV-Handbuch S. 9-10 f.).
- Index `H_{1,pc}` zu `H_{1,pj}` berichtigt (Komponentenindex j wie im selben Satz).

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Betriebsschwingform: Definition bleibt eine Festlegung der Arbeit; Zweck `winter2019a400m` S. 8122, Messung `polytec2023psvaufbau` Folie 5, Eigenform `ecss2008modalsurvey` 3.2.34.
- Halbwertsbreite und Gültigkeit: `ecss2008modalsurvey` B.3.1.1, S. 68 f. (informativ).
- Modenfit: `ecss2008modalsurvey` B.3.2.1, S. 69 f.; `volkmar2025ama` S. 8. `allemang1998unified`, `peeters2004polymax` nur Verweis.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Restglied des Modenfits als C_0 bezeichnet; Glossareintrag Cnull.
