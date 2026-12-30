# Literaturnotiz: polytec2015theory

**Bibliografie:** Polytec GmbH: Theory Manual, Polytec Scanning Vibrometer, PSV Theory (MSA, MSA-3D, PSV/PSV-3D, UHF), As of Software 9.1, Dok.-Nr. 41088-Man-Vib-PSV-Theorie-0515-11en, 2015 (Jahr aus Dokumentnummer abgeleitet). Ablage `Input/literatur/polytec/Handbücher/Theory Manual.pdf`, 105 S., SHA-256 `0cd32ff1ab8e62e84688ea2556437577db2ebb352e05fef07346e82c5edd0941`.

**Prüfstand:** volltext teilweise (Herstellerdokumentation, nicht begutachtet). Paket LIT-FG08, 2026-12-28: Gl. 3.14 bis 3.17 und Tab. 5.1 als Seitenbild gelesen. Seitenangaben gedruckt (PDF-Seite).

## Belegt (für FG-08)
- **Gl. 3.17 (S. 3-8, PDF 18):** RMS = √( Σ_{n=1}^{n_FFT} AP_n / (2·W_RBW) ). AP_n = Auto-Leistungsspektrum, W_RBW = „Window factor for the resolution bandwidth (refer to Table 5.1)“. Text: RMS wird aus dem Auto-Leistungsspektrum berechnet; gleichwertig zur Rücktransformation in den Zeitbereich (Gl. 3.18, RMS = √(Σ y_n²/n_SAMPLES)). Für die gesamte Bandbreite wird ein DC-Anteil nicht berücksichtigt (n beginnt bei 1), bei Frequenzbändern nur die FFT-Linien innerhalb der Bandgrenzen. Das stimmt mit der FG-08-Formel $X_\mathrm{RMS}=\sqrt{\sum AP_k/(2W)}$ überein.
- **Gl. 3.14 (S. 3-7, PDF 17):** RBW = BW/n_FFT · W_RBW. **Gl. 3.15:** PSD = AP/(2·RBW) („auto power values are divided by twice the resolution bandwidth“). Damit PSD_k = AP_k/(2 W Δf), wenn Δf = BW/n_FFT. Das deckt die PSD-Formel in FG-08 5.1.
- **Tab. 5.1 (S. 5-7, PDF 29), W_RBW:** Rechteck 1,00; Hanning 1,50; Hamming 1,36; Blackman 1,73; Blackman Harris 2,00; Bartlett (triangle) 1,33; Flat Top 3,77; Tapered Hanning (Parameter = 10) 1,08. Exponential und Force stehen nicht in der Tabelle („not suitable for windowing continuous signals“, S. 5-7).
- **SE (Abschn. 13.6, S. 13-7, PDF 83):** Rauschpegel wird je Einzelmessung geschätzt; bei eingeschalteter Mittelung werden die Einzelmessungen „averaged and weighted according to their noise level. Measurements with low noise level are weighted higher“; zusätzliche Mittelungen, bis der typische Rauschpegel erreicht ist, „up to five times the manually set averages“; Status Optimal bei relativ geringem Rauschpegel, sonst Valid; am Scanende können wenige Punkte den Status wechseln.

## Nicht belegt
- **Die Definition $W=N\sum w_n^2/(\sum w_n)^2$** steht nicht im Theory Manual; dort heißt W_RBW nur „Window factor“. Die Gleichheit mit der Rauschbandbreiten-Formel ist eine Herleitung der Fachgrundlage (stimmt rechnerisch mit Tab. 5.1 überein), kein Handbuchzitat. In FG-08 5.1 ist „Quelle: TM Gl. 3.17“ nur für die RMS-Formel mit W_RBW korrekt, nicht für die Definition von W_c.
- Die Formeln für Blackman-Harris- und Flat-Top-Koeffizienten, die PSV intern nutzt.
- Dass die Gewichte 1/Rauschpegel² sind (steht nur in Schulungsunterlage 06, Folie 15: `polytec2023messeinstellungen`).
- Die Zahl der Blöcke je Punkt als gespeicherte Dateigröße (Feld +0x3C): keine Aussage über das Dateiformat.
- Die Stufen „Fast/Defaults/Best“ (nur im Software Manual, `polytec2022psvsoftware`, S. 7-25); das Theory Manual nennt nur „up to five times“.

## Grenzen
Stand Software 9.1, älter als das genutzte PSV 10.x (Theory Manual für 10.x liegt nicht vor). Herstellerangabe. Fenster-Tabelle und Gleichungen als Bild; Formeln visuell gelesen, nicht maschinell geprüft.

## Nachtrag FINAL-LIT (2026-12-29): Bildformeln als gerenderte Seiten gelesen
- **S. 3-4, Gl. 3.2 bis 3.6:** AP = |S|², CP_RV = R*·V, FRF_VR = CP_RV/AP_RR (ohne Mittelung).
- **S. 3-5, Gl. 3.7 bis 3.11:** H1 = CP_RV/AP_RR, H2 = AP_VV/CP_VR, COH = H1/H2 (gemittelte Größen); H1 = H(1 − N_R²/AP_RR), H2 = H(1 + N_V²/AP_VV) für kleine Rauschanteile.
- **S. 3-6, Gl. 3.12, 3.13:** COH ≈ 1 − (N_R²/AP_RR + N_V²/AP_VV); Beispiel 0,99 entspricht rund 0,01 Summe der Rauschanteile.
- **S. 12-1 f., Gl. 12.1 bis 12.5:** I = A cos Δφ, Q = A sin Δφ, Δφ = atan(Q/I), Δφ = (4π/λ)Δx.
- **S. 11-2, Gl. 11.1, 11.2:** gilt für das UHF-System (Bragg-Zelle 615 MHz), nicht für das PSV QTec 3D (40 MHz, `polytec2023qtec3d`, S. 3-2).
