# Belege zu Anhang D „Fachgrundlagen“ (Paket K1a, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_d.tex`. Pfade relativ zu `in_progress/`. FG = `fachgrundlagen/`. Der Inhalt stammt aus den Abschnitten 3.2 und 3.3 (Stand vor K1a) und ist bis auf Überleitungen wörtlich übernommen; die Belegzeilen sind aus `03_2_signalverarbeitung_belege.md` und `03_3_betriebsschwingformen_daempfung_belege.md` übernommen, nicht neu geprüft. Einzelne Zeilen decken auch Aussagen ab, die im Hauptteil verblieben sind.
`\belegfehlt` im Anhang: 3 (Bildformeln des Theory Manuals, Fenstertheorie, Zufallsfehlerformeln).

## D.1.1 Spektrum und Leistungsgrößen

| Aussage im Text | Beleg |
|---|---|
| Zeitabhängigkeit e^{+iωt}, x(t) = Re{x̂ e^{iωt}} | FG-02 2.1; `KONVENTIONEN.md` Polytec-Konventionen |
| Spektrum einseitig, Spitzenwert, Gl. (Spektrum), Sinus auf Linie ergibt A e^{iφ} (Rechteck, Hann) | FG-02 2.1 (RF-S1 [N]) |
| Hersteller skaliert so, dass Amplitude 1 eine Linie der Höhe 1 ergibt | `polytec2015theory` Abschn. 3.2, S. 3-3 |
| Effektivwert |X|/√2 nur zur Anzeige | FG-02 2.1 |
| AP, CP, CPH, Einheiten; |CPH| = |CP|/√AP_b auf 0,6 % | FG-02 2.2 |
| CP_RV = R*V beim Hersteller | FG-02 2.2 (TM über I2); I2 3.4; Bildformeln nicht gelesen (`\belegfehlt`) |

## D.1.2 Parameter der Beispieldatei

| Aussage im Text | Beleg |
|---|---|
| Tab. Beispieldatei (BW 1000 Hz, f_s 2500 Hz, N 4000, T 1,6 s, n_FFT 1600, Δf 0,625 Hz) | FG-02 2.3 |

## D.1.3 Fenster und Rauschbandbreite

| Aussage im Text | Beleg |
|---|---|
| W_RBW-Formel; Rechteck 1,0; Hanning 1,5; Amplitudenfehler −36 % / −15 % | FG-02 3.8; FG-V1 Abschnitt 2; `polytec2015theory` Tab. 5.1, S. 5-7 (Werte laut Quellentabelle gegen FG-V1 geprüft; Fehler −36/−15 % aus I2 3.2) |
| Amplitudenfehler gilt zwischen zwei Linien | I2 3.2 (Bin-Versatz 0,5, eigene Nachrechnung); Definition in Tab. 5.1 nicht gelesen → `\belegfehlt` |
| Band-RMS √(ΣAP/(2W_RBW)), Parseval für Anteile auf Linien | `polytec2015theory` Gl. 3.17, S. 3-8 (gelesen, THESIS-QUELLEN 2026-12-28); Parseval: FG-02 3.8 |

## D.1.4 Schätzer, Rauschmodell und Umrechnung

| Aussage im Text | Beleg |
|---|---|
| H1, H2, γ², Phasengleichheit, |H1| ≤ |H2|, Einheiten | FG-02 3.3 |
| Rauschmodell Gl. (Rauschmodell) | FG-02 3.3 [A], in I2 3.4 nachgerechnet |
| Kohärenz-Definition (S. 3-4); 0,99 ≈ relatives Rauschen 0,01 (S. 3-6) | `polytec2015theory` Abschn. 3.4 (Quellentabelle 3.2) |
| Umrechnung Weg/Beschleunigung, Phasenlagen π/2 | FG-02 3.7 |

## D.1.5 Zufallsfehler der Schätzer

| Aussage im Text | Beleg |
|---|---|
| Zufallsfehlerformeln, MC-Prüfung (n_d = 25: ±6 %; n_d = 7: bis 8 % bzw. 18 %), Erwartungswert 1/n_d, Quantil 0,393, γ²_min = 0,9 → ε ≈ 9 % | FG-02 3.4, 3.5 [N]; Rechnung ε(0,9; n_d = 7) = 0,089 und Quantil 1−0,05^{1/6} = 0,393 hier gegengerechnet |

## D.2.1 Betrag des Momentanvektors

| Aussage im Text | Beleg |
|---|---|
| 3D-Kennwerte: Betrag² des Momentanvektors = ½S + ½Re{e^{2iθ}T}; Maximum/Minimum; Ungleichungskette | FG-02 3.6 (Formeln); Herleitung der Gl. (Betrag) hier nachvollzogen (Summe der Quadrate von Re{v_c e^{iθ}}) |
| Hersteller: Farbcode aus Ax, Ay, Az, alle Werte positiv, keine Phasenanzeige für 3D, Verformung nur skaliert (S. 14-8) | `polytec2015theory` Abschn. 14.5, S. 14-8 (Quellentabelle 2.2/3.3) |

## D.2.2 Spitzenlage und Diskretisierung

| Aussage im Text | Beleg |
|---|---|
| Spitzenkriterium, Parabelinterpolation δ, f_sp, ŷ | FG-02 3.9 Schritt 1 und 2 |
| Diskretisierungstabelle (B/Δf = 0,64; 1,0; 2,0; 3,0; 6,0) | FG-02 3.9 (Prüfskript, K1-3) |
| Ab B ≥ 3Δf Fehler von B ≤ 5,21 %, Kennzeichen `aufloesungsbegrenzt` | FG-02 3.9 (Warnkennzeichen, n_min = 3) |
| Zwei Moden enger als etwa B: eine Spitze, +52 % Breite bei 0,5 B | FG-02 3.9 „Grenze“; RF-M1 (9.4) |

## D.2.3 Halbwertsbreite des Einmassenschwingers

| Aussage im Text | Beleg |
|---|---|
| Herleitung |Y|⁻², Maximum 1/c, ω₂−ω₁ = c/m = 2ζω_n, ω₁ω₂ = ω_n² | FG-02 3.9 „Herleitung der Gültigkeit“ [A]; Zwischenschritte hier nachvollzogen |
| Tabelle Mobilität/Rezeptanz/Akzeleranz (ζ = 0,01: 2,000; 2,0002; 2,001 Hz; ζ = 0,05: 10,000; 10,025; 10,127 Hz) | I2 Abschnitt 6.1 (FG-04 des Vorschlags) und FG-02 3.9 („gilt nur näherungsweise“); in diesem Paket mit numpy nachgerechnet (fn = 100 Hz, Raster 1e-4 Hz): 1,99999; 2,00019; 2,00099; 9,99999; 10,02521; 10,12673 Hz |
| Modenabstand 3B: Fehler ≤ 0,5 % bzw. +0,5 %; 1,5 B: +2,4 % / +3,5 % | FG-02 3.9 (Kennzeichen `nachbarmode`); RF-M2/M3 in 9.4 |

## D.2.4 Grenzen der parametrischen Anpassung

| Aussage im Text | Beleg |
|---|---|
| Exakt bei B/Δf = 0,64 (RF-F1); Impulsanregung: geometrische Summe, Faktor 1−e^{pT} | FG-03 3.1 [A, N] |
| Grenzen: ζ < 0,2, linear; Rauschen 1 % → σ_ζ/ζ = 1,35 %, 3 % → 4,2 %; Burst-Chirp ≤ 2,4 % bis Rest 0,67; Hann auf transienten Daten nicht geprüft; Frequenzmaßstab ändert ζ, ρ nicht | FG-03 3.6 (RF-F2, RF-F5) |
| Ein-Moden-Fit bei 2 % Abstand +106 %, Zwei-Moden-Fit exakt | FG-03 3.1 Pkt. 5 (RF-F3) |

## Nicht belegt

Es gelten unverändert die Listen „Nicht belegt / Nutzer muss PDF liefern“ und die Nachträge TH-23-K1 der beiden Belegdateien zu 3.2 und 3.3. Alle Nachrechnungen (Monte-Carlo, Diskretisierung, Frequenzgangarten) liegen ohne Skript im Repository vor; der Text nennt das bei Monte-Carlo und Diskretisierung ausdrücklich.

## Nachtrag THESIS-QUELLEN (2026-12-28)

- Gl. `eq:sv-wrbw` ist als eigene Herleitung gekennzeichnet (FG-08 5.1): Das Theory Manual nennt W_RBW nur „Window factor“ (Gl. 3.14, Tab. 5.1); die Werte der Tabelle stimmen mit der Formel überein. `\belegfehlt` zu Harris 1978 bleibt und nennt nun auch die Fachquelle für die Formel.
- Effektivwert eines Bandes: `polytec2015theory` Gl. 3.17, S. 3-8 zitiert.
- Gl. 3.6 bis 3.13 bleiben ungelesen (`\belegfehlt` in Abschnitt D.1.1 unverändert).

## Nachtrag FINAL-TH-1 (2026-12-29)

Geht den Angaben oben vor.

- `\belegfehlt` jetzt 0. Theory Manual, gedruckte S. 3-4 bis 3-6 (PDF-S. 14 bis 16), als Seitenbild gelesen: Gl. 3.4 CP_RV = R*V, 3.5 CP_VR = CP_RV*, 3.7 H1 = CP_RV/AP_RR, 3.8 H2 = AP_VV/CP_VR, 3.9 COH = H1/H2 (gemittelte Größen). Gleich Gl. (Schätzer) des Textes.
- Amplitudenfehler: eigene Herleitung aus dem Dirichlet-Kern für große N (2/pi - 1 = -36,3 %; 8/(3 pi) - 1 = -15,1 %). RF-S2 liefert für N endlich -36,24 % und -15,12 %. Die Lage „Mitte zwischen zwei Linien“ steht auch in Schulung 03 (PDF-S. 17: „Wenn genau in der Mitte: um 36%“; PDF-S. 24, 28: -36 %/-15 %); nicht zitiert, weil kein Eintrag in `literatur.bib`.
- Zufallsfehler: Herleitung aus FG-08 3.1. Formel für die Streuung der Kohärenz nur numerisch geprüft (FG-02 3.4), so im Text. Satz zu Bendat und Piersol entfernt (Volltext nicht gelesen).
