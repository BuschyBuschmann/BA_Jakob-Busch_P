# Literaturnotiz: polytec2023messeinstellungen

**Bibliografie:** Polytec GmbH: Software einrichten III, Optimale Messeinstellungen (Schulungsunterlage 06), 05.04.2023 (Datum aus Folienfuss). Ablage `Input/literatur/polytec/Schulungsunterlagen/06 PSV_Software_III_Optimale_Messeinstellungen.pdf`, 18 Folien, SHA-256 `36647f956e849b7ff37d3af51fc22f98e1f5835765ffe8c04092a43eb15634d2`.

**Prüfstand:** volltext (Folientext per pdftotext; Folie 15 zusätzlich als Bild gelesen). Graue Literatur, Herstellerfolien, Autorenschaft nicht genannt, nicht begutachtet; nur als Herstellerangabe zitierfähig.

## Belegt
- **Folie 15 (A/D-Settings – SE, Modus FFT):** „Art der Mittelung: Gewichtet“. „Arithmetisch (SE inaktiv): x̄ = (1/n) Σ x_i“. „Gewichtet (SE aktiv): Gewichtung durch 1/Rauschpegel²“. Das stützt die Gewichtung 1/Rauschpegel² in FG-08 3.3 (der Theory-Manual-Text 13-7 sagt nur „weighted according to their noise level“). Der Regler im Bild trägt die Beschriftung Schnell/Standard/Sehr gut und „Maximale Anzahl der Mittelungen: 6“ (Bildinhalt, nicht im Text).
- **Folie 14:** Speckle Tracking = kreisende Bewegung des Lasers bei Mittelungen; der Regler „bestimmt die maximale Anzahl von Nachmessungen“. Eine konkrete Zahl (3-fach, 5-fach) steht dort nicht.
- **Folie 16 (Zeitmodus):** Mittelwert bei SE inaktiv, Median bei SE aktiv (Beispiel 1 1 1 3 1 m/s: 1,4 gegen 1).
- **Folie 12 (A/D-Settings – Fenster, FFT):** Fensterung vor der FFT. „Rechteck: Periodische Signale; Hanning: Rauschanregung; Flat Top: Sinus-Anregung; Kraft: Impulsanregung“. Das ist eine Anwendungsempfehlung je Anregung.

## Nicht belegt (zu Fenstern)
- **Keine Fensterfaktoren:** Folie 12 nennt keine W_RBW-Werte (1,0 / 1,5 / 3,77), keine Rauschbandbreite und keine Skalierungsformel. Die Werte stammen aus Theory Manual Tab. 5.1 (`polytec2015theory`).
- Keine Aussage, welches Fenster eine bestimmte Datei hat, und keine Angabe, wo es in der Datei steht.
- Folie 5/6: Komplexe Mittelung nur mit Phasenreferenz; Amplitudenmittelung bei stochastischer Anregung (ohne Formelherleitung).

## Grenzen
Kurze Folien ohne Herleitung; Bilder nur teilweise gelesen.
