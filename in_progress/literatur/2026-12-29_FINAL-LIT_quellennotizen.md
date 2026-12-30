# Literaturnotizen FINAL-LIT (Stand 2026-12-29)

Sammelnotiz zu den neu gelesenen Quellen. Bibliografie und Prüfvermerk stehen in `literatur.bib`, die Zuordnung zu Thesis-Stellen in `2026-12-29_belegliste_final.md`. Heruntergeladene Volltexte liegen nicht im Repository; alle sind unter der URL im Eintrag frei abrufbar.

## ecss2023glossary, ecss2025software
- Glossar S. 46: 2.3.245 validation, 2.3.246 verification; Anmerkung: Verifikation ist Voraussetzung der Validierung.
- Software-Norm S. 19: 3.2.48 (Validierung = Bestätigung, dass die Anforderungen im Endprodukt richtig und vollständig umgesetzt sind), 3.2.49 (Verifikation = Ergebnisse einer Tätigkeit sind richtig und mit Vorgaben und Eingaben konsistent).
- **Grenze:** Die beiden Normen verwenden „validation“ unterschiedlich.

## ecss2008modalsurvey (Ergänzung)
- S. 68 f.: Peak Picking, ζ aus Halbwertsfrequenzen mit Gültigkeitshinweis; S. 69: Kreisanpassung; S. 69 f.: LSFD mit Restgliedern und Startwerten; S. 71: PolyMAX.
- **Grenze:** Anhang B ist informativ. MAC auf S. 15 transponiert.

## volkmar2025ama (Ergänzung)
- S. 1: Kette GVT, FE-Abgleich, Flatterrechnung, Flugschwingungsversuch. S. 8: Modalmodell mit Restgliedern (Gl. 2.21 bis 2.23). S. 9: LSCF. S. 15: MPC (Gl. 2.32). S. 16: MAC (Gl. 2.36, transponiert). S. 28: FRF-Synthese mit LSFD. S. 54: Kohärenz (Gl. 4.2).
- **Grenze:** Dissertation, kein Zulassungsdokument.

## tang2024flutter, soal2024flutter, boeswald2011solar
- Tang S. 1: Bedeutung für Entwurf und Zulassung, Modellabgleich mit GVT vor der Analyse. Soal S. 2: Flatterüberwachung in der Zulassung neuer Flugzeuge. Böswald S. 5: Was ein GVT ermittelt und wozu.

## winter2019a400m
- S. 8121 f.: Einpunkt-LDV auf motorisierter Scaneinheit im Rumpf, Raster 126 × 139 = 17514 Punkte, 15 s je Punkt, Selbstkalibrierung über zwölf QR-Marken. S. 8122: Zweck von Betriebsschwingformen. Dort auch: 980 Punkte wegen Messfehlern entfernt. S. 8125: Bewertung.
- **Grenze:** kein scannendes 3D-Vibrometer, eigene Mechanik, keine Angaben zur Software-Schnittstelle.

## zettel2023ldvdic, schmid2026ldv, kohlenberg2026helmholtz
- Zettel S. 1: Einordnung 1D-, scannende und 3D-LDV; keine Massenbeladung; Messzeit linear in der Punktzahl. S. 2: LDV dient wegen der höheren Genauigkeit als Referenz gegenüber der digitalen Bildkorrelation.
- Schmid S. 2: Verbreitung der LDV. Kohlenberg S. 64: Arbeitsweise eines Heterodyn-Vibrometers.
- **Grenze:** keine Unsicherheitsangaben zur 3D-Zerlegung.

## fragniere2015lpm, deul2026ovt
- Gl. 6 (S. 3) bzw. Gl. 8.2 (S. 38): normierter Zufallsfehler des FRF-Betrags. Fragnière und Wartmann führen den Vorfaktor C_ε für Überlappung, ohne ihn an dieser Stelle zu beziffern.
- **Grenze:** Phase und Kohärenzschätzer fehlen; Deul gilt für stationäre Zufallsanregung, nicht für Gleitsinus.

## rohe2026sdynpy
- Tutorial 02: Weg, Geschwindigkeit und Beschleunigung im Frequenzbereich. Tutorial 05a: H1, H2, Kohärenz und Rauschannahmen; Hinweis auf das höhere Grundrauschen von Laservibrometern. Tutorial 06: Fit mit Polen, Formen und Restgliedern. `sdynpy_correlation.py`: MAC mit Konjugation. `sdynpy_psv.py`: Lesen von PSV-Dateien über „Polyfile“.
- **Grenze:** Doku, nicht begutachtet; Commit angeben, weil sich Inhalte ändern. Lizenz GPL (bei Übernahme von Code beachten).

## rohe2024rattlesnake, fuchs2024camels
- Rattlesnake S. 3: Python, mehrere Hardwaregeräte, synthetischer Test ohne Hardware, bis 200 Antwortkanäle und 24 Shaker. S. 30, 171: Test Profile als zeitliche Abfolge automatisierter Operationen.
- CAMELS S. 1 bis 4: Messprotokoll per Oberfläche, Übersetzung in Python-Skript, HDF5 mit Metadaten, FAIR-Grundsätze.
- **Grenze:** keine der beiden steuert ein Vibrometer.

## pharr2023pbrt, librosa2026
- pbrt Abschn. 3.3.2: orthogonale Projektion, Gram-Schmidt (Gl. 3.2), Kreuzprodukt (Gl. 3.3). Abschn. 3.3.3: Koordinatensystem aus einem Vektor mit anderer Formel.
- librosa `window_bandwidth`: ENBW = n·Σw²/(Σw)², Verweis auf Harris 1978, Gl. 11.

## microsoft2018compoundfiles, olefile2023
- COM-Umsetzung der strukturierten Speicherung heißt Compound Files; olefile-Doku: Namen des Formats, Streams und Storages.

## polytec2023qtec3d, polytec2023psvaufbau, polytec2023abgleich
- Kurzbetriebsanleitung S. 2-1, 2-6, 3-2, 3-4: Komponenten, Laser, **Trägerfrequenz 40 MHz**, Kalibrierintervall. Folien 01: Folie 5 (Phasenreferenz), 9 (Laser), 12 (Mehrkanalinterferometer), 13 (Geometrie-Scaneinheit typ. ± 2,5 mm). Folien 07: Folie 22 (Winkelfehler, Faustregel).
- **Grenze:** Herstellerangaben; kein Hinweis auf VDD.
