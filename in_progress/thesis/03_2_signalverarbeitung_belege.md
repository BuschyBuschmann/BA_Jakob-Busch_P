# Belege zu Abschnitt 3.2 „Signalverarbeitung für Schwingungsmessungen“ (Rohfassung, KI-Entwurf, Paket TH-23-R1, Stand 2026-12-18)

Text: `in_progress/thesis/03_2_signalverarbeitung.tex`. Pfade relativ zu `in_progress/`. FG = `fachgrundlagen/`. `\belegfehlt` im Text: 4. Nicht kompiliert; nur statisch geprüft. Kapitel 4 (04_3, 04_4) wiederholt Teile dieser Definitionen (z. B. W_RBW, Spektrumsskalierung); dort kann auf 3.2 verwiesen werden.

## Aussagen und Belege

| Aussage im Text | Beleg |
|---|---|
| Zeitabhängigkeit e^{+iωt}, x(t) = Re{x̂ e^{iωt}} | FG-02 2.1; `KONVENTIONEN.md` Polytec-Konventionen |
| Positive Phase = Signal eilt voraus, immer mit Subjekt | `KONVENTIONEN.md` Abschnitt Code |
| Spektrum einseitig, Spitzenwert, Gl. (Spektrum), Sinus auf Linie ergibt A e^{iφ} (Rechteck, Hann) | FG-02 2.1 (RF-S1 [N]) |
| Hersteller skaliert so, dass Amplitude 1 eine Linie der Höhe 1 ergibt | `polytec2015theory` Abschn. 3.2, S. 3-3 |
| Effektivwert |X|/√2 nur zur Anzeige | FG-02 2.1 |
| Software rechnet keine Spektren aus Zeitdaten der Erfassung | FG-02 2.1; I2 Abschnitt 1 Pkt. 1 (Hinweis: Rechenkern für Zeitdaten existiert, FG-07, hier nicht behandelt) |
| AP, CP, CPH, Einheiten; |CPH| = |CP|/√AP_b auf 0,6 % | FG-02 2.2 |
| CP_RV = R*V beim Hersteller | FG-02 2.2 (TM über I2); I2 3.4; Bildformeln nicht gelesen (`\belegfehlt`) |
| f_s = 2,5·BW, N = 2,5·n_FFT, Δf = BW/n_FFT = 1/T, f_k = kΔf, k = 1…n_FFT, DC fehlt; an Beispieldatei bestätigt | FG-02 2.3; `laborbuch/2026-11-02_k-achse-frequenzachse.md`; `KONVENTIONEN.md` Polytec-Konventionen |
| Tab. Beispieldatei (BW 1000 Hz, f_s 2500 Hz, N 4000, T 1,6 s, n_FFT 1600, Δf 0,625 Hz) | FG-02 2.3 |
| Frühere Fehldeutung, Faktor 2,5 | FG-02 2.3; Verweis auf Abschnitt 5.4 (`sec:fehler-achse`) |
| Leckeffekt, Fensterung (5.1, S. 5-1) | `polytec2015theory` Abschn. 5.1 (Quellentabelle 3.2) |
| W_RBW-Formel; Rechteck 1,0; Hanning 1,5; Amplitudenfehler −36 % / −15 % | FG-02 3.8; FG-V1 Abschnitt 2; `polytec2015theory` Tab. 5.1, S. 5-7 (Werte laut Quellentabelle gegen FG-V1 geprüft; Fehler −36/−15 % aus I2 3.2) |
| Amplitudenfehler gilt zwischen zwei Linien | I2 3.2 (Bin-Versatz 0,5, eigene Nachrechnung); Definition in Tab. 5.1 nicht gelesen → `\belegfehlt` |
| Band-RMS √(ΣAP/(2W_RBW)), Parseval für Anteile auf Linien | `polytec2015theory` Gl. 3.17, S. 3-8 (gelesen, THESIS-QUELLEN 2026-12-28); Parseval: FG-02 3.8 |
| Leser erkennt das Fenster nicht sicher | `04_3_datenuebernahme.tex` (Abschnitt `sec:daten-fenster-mittelung`) |
| Kreuzleistungen immer komplex gemittelt, H1/H2/COH unabhängig von Mittelungsart | `polytec2015theory` Abschn. 6.4, S. 6-5 |
| Phase nur mit Referenz oder Trigger | `polytec2015theory` Tab. 6.1 (Quellentabelle: gelesen; keine Seitenangabe geprüft) |
| Ohne Mittelung Kohärenz = 1 | `polytec2015theory` S. 3-5 |
| H1, H2, γ², Phasengleichheit, |H1| ≤ |H2|, Einheiten | FG-02 3.3 |
| H1 hängt hauptsächlich vom Eingangs-, H2 vom Ausgangsrauschen (S. 3-5); H1 günstiger für ODS (S. 3-6) | `polytec2015theory` (Quellentabelle 3.2) |
| Rauschmodell Gl. (Rauschmodell) | FG-02 3.3 [A], in I2 3.4 nachgerechnet |
| Kohärenz-Definition (S. 3-4); 0,99 ≈ relatives Rauschen 0,01 (S. 3-6) | `polytec2015theory` Abschn. 3.4 (Quellentabelle 3.2) |
| Umrechnung Weg/Beschleunigung, Phasenlagen π/2 | FG-02 3.7 |
| Zufallsfehlerformeln, MC-Prüfung (n_d = 25: ±6 %; n_d = 7: bis 8 % bzw. 18 %), Erwartungswert 1/n_d, Quantil 0,393, γ²_min = 0,9 → ε ≈ 9 % | FG-02 3.4, 3.5 [N]; Rechnung ε(0,9; n_d = 7) = 0,089 und Quantil 1−0,05^{1/6} = 0,393 hier gegengerechnet |

## Nicht belegt / Nutzer muss PDF liefern

1. **Bendat/Piersol, Random Data** (`bendat2010random`): Herleitung H1/H2/Kohärenz, Zufallsfehlerformeln (Priorität A). Aktuell nur über FG-02 (Experte, nicht Literatur) belegt.
2. **Brandt, Noise and Vibration Analysis** (`brandt2011noise`), **Harris 1978** (`harris1978windows`): allgemeine Fenstertheorie, Definition des Amplitudenfehlers.
3. **Theory Manual Bildformeln** (Gl. 3.6 bis 3.13): nicht im Bild gelesen; die Übereinstimmung der Definitionen beruht auf I2 3.4. Gl. 3.14 bis 3.17 und Tab. 5.1 sind seit LIT-FG08 (2026-12-28) gelesen.
4. Die Seitenangabe zu Tab. 6.1 (Phasenbezug) ist nicht einzeln geprüft.

## Hinweise

- Die Frequenzachse im Text gilt für H-Systeme (f_s = 2,5·BW); für M-Systeme nennt I2 2,56. Der Text sagt „bei der PSV-Software“; der Nutzer sollte die Aussage auf das verwendete Gerät (QTec 3D, H-System laut Kurzanleitung, unbestätigt) einengen.
- I2 weist darauf hin, dass TM 3-3 eine Zweierpotenz für die FFT-Länge verlangt, was zu N = 4000 nicht passt (offen, nicht im Text).
- Umfang: ca. 1 400 Wörter, zwei Tabellen, sieben Gleichungen, etwa 3 bis 4 Seiten.

## Nachträge Korrektur TH-23-K1 (2026-12-18)

- Monte-Carlo-Angaben (40000 Wiederholungen; 6 %, 8 %, 18 %): Nachrechnung der Fachgrundlage, Skript nicht im Repository; im Text so benannt.
- „Hanning“ vereinheitlicht zu „Hann“ (Tab. 3.2 vermerkt die Herstellerbezeichnung „Hanning“).
- PSV und FFT beim ersten Gebrauch in diesem Abschnitt eingeführt.
- `\belegfehlt` im Text: vorher 4, nachher 4.

## Kürzung K1a (2026-12-22)

- Nach Anhang D.1 (`projekt/APPENDIX/anhang_d.tex`, Belege in `anhang_d_belege.md`) verschoben: Rechenvorschrift des Spektrums (`eq:sv-spektrum`), Einheiten und Herstellerdefinition des Kreuzspektrums, `tab:sv-datei`, `eq:sv-wrbw`, `tab:sv-fenster`, Band-Effektivwert, `eq:sv-rauschmodell`, `eq:sv-umrechnung`, `eq:sv-zufall` mit Monte-Carlo-Prüfung.
- Im Hauptteil: `eq:sv-leistungen`, `eq:sv-achse`, `eq:sv-frf`. Unterabschnitte 3.2.1/3.2.2, 3.2.3/3.2.4 und 3.2.5/3.2.6 zusammengelegt; alle bisherigen Labels bestehen weiter.
- `\belegfehlt`: 1 im Hauptteil (Standardherleitung H1/H2/Kohärenz), 3 in Anhang D; Summe unverändert 4.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 3.2.1 ist Vollfassung der Dateigrößen: ABS, CPH und Einheiten aus `tab:ausw-groessen` (4.4.1, entfallen) übernommen (FG-02 2.2, 3.1).
- Frequenzachsenfehler nur noch Verweis auf 5.4.1 (`sec:fehler-achse`).
- Gültigkeit der Zufallsfehlerformeln aus 4.4.2 ergänzt (kleines n_d, Leckage, Auflösungsbias, Nichtlinearität; FG-02).

## Nachtrag THESIS-QUELLEN (2026-12-28)

- Gl. 3.17 (Effektivwert aus AP, S. 3-8) und Tab. 5.1 (S. 5-7) sind am Seitenbild gelesen (`polytec2015theory`, volltext teilweise); Gl. 3.6 bis 3.13 sind nicht gelesen. Die Formel von W_RBW ist keine Handbuchformel (eigene Herleitung, FG-08 5.1). Der Text dieses Abschnitts wurde in diesem Paket nicht geändert.

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- H1, H2, Kohärenz: `polytec2015theory` Gl. 3.7 bis 3.11, S. 3-5; Kohärenz zusätzlich `ecss2008modalsurvey` 3.2.4, S. 10.
