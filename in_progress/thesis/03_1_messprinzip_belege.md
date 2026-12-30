# Belege zu Abschnitt 3.1 „Messprinzip des 3D-Laser-Doppler-Vibrometers“ (Rohfassung, KI-Entwurf, Paket TH-23-R1, Stand 2026-12-18)

Text: `in_progress/thesis/03_1_messprinzip.tex`. Pfade relativ zu `in_progress/`. `\belegfehlt` im Text: 3, `\todo`: 1. Nicht kompiliert; nur statisch geprüft. Abschnitt ist in der Gliederung `[neu] [offen]` (Frage G2 an den Betreuer).

## Aussagen und Belege

| Aussage im Text | Beleg |
|---|---|
| Laser monochromatisch, gerichtet, kohärent; Interferenz setzt Kohärenz voraus | `polytec2023physgrundlagen` Folien 3 bis 4, 28 (volltext, Folien) |
| Δf = −2v/λ (weg), +2v/λ (hin) | `polytec2023physgrundlagen` Folie 20 |
| Δf = 2(v·e)/λ = (2v/λ)cosθ | `polytec2023physgrundlagen` Folie 21 |
| Schwebung, Mach-Zehnder-Detektor sieht Doppler-Verschiebung | `polytec2023physgrundlagen` Folien 26 f. |
| Strahlquellen HeNe 633 nm, Er-Faser 1550 nm, Nd:YAG 532 nm | `polytec2023physgrundlagen` Folie 11 |
| Kosinusfehler 1,5 / 6,0 / 13,4 % bei 10 / 20 / 30° | eigene Rechnung 1−cosθ (hier nachgerechnet: 0,0152; 0,0603; 0,1340); Analysebericht I2 2.1 nennt dieselben Werte |
| Heterodyn: Bragg-Zelle, Trägersignal, I/Q-Demodulation, Drehsinn = Richtung, Δφ ∝ Δx | `polytec2015theory` Abschn. 12, S. 12-1/12-2 (Text gelesen, Bildformeln 12.1 bis 12.5 nicht); Zuordnung von Abschn. 12 zur beschriebenen Produktlinie (UHF/VDD laut I2) nicht geprüft, daher im Text als Beschreibung des Herstellers formuliert |
| Umrechnung der Strahlkomponenten braucht Kopfpositionen im Objektsystem | `polytec2015theory` Abschn. 14.1, S. 14-1 |
| Herstellerverfahren der Umrechnung nicht dokumentiert | I2 Abschnitt „Unsicherheiten“ („Polytec dokumentiert die Matrix nicht“) |
| Modell u = D v, v = D⁻¹ u, positive Geschwindigkeit je Kopf = Richtung Kopf | eigene Herleitung (I2 Vorschlag FG-03 „3D-Rekonstruktion“, nie als Fachgrundlage freigegeben); Vorzeichenkonvention: `KONVENTIONEN.md` Abschnitt Hardware |
| Tabelle `tab:mp-kondition`: κ und σ/σ-Werte für ϑ = 40°, 45°, 54,7° | I2 Abschnitt 6.1 (40°: κ = 1,685; σx/σ = σy/σ = 1,270; σz/σ = 0,754; 45°: 1,414; 54,7°: 1); in diesem Paket mit numpy nachgerechnet (symmetrische Anordnung, Azimut 0/120/240°): 1,6854; 1,2702; 0,7537; 45°: 1,4142; 1,1547; 0,8165; 54,7356°: 1,0000. Skript nicht im Repo (`\todo`) |
| Orthogonale Strahlen minimieren die Rauschverstärkung | I2 Abschnitt 1 Pkt. 6 [H] |
| Abgleich wird vor jeder Messung gelesen und geprüft | Verweis auf Abschnitt 4.2 (`04_2_ansteuerung_warteschlange.tex`, ADR-030) |
| Komponenten X/Y/Z im Koordinatensystem des 3D-Abgleichs: Annahme, am Gerät nicht bestätigt | `KONVENTIONEN.md` (Vorzeichen); FG-03 Abschnitt 2 (M12) |

## Nicht belegt / Nutzer muss PDF oder Angabe liefern

1. **Rothberg et al. 2017** (`rothberg2017ldvreview`) oder **Rothberg/Tirabassi 2012** (`rothberg2012framework`): Volltext für die allgemeine Herleitung von Doppler-Effekt, Heterodyn-Interferometrie und Vektormodell (Priorität A/B).
2. **Messunsicherheit der Vektorzerlegung** (Winkelfehler Abgleich): `rothberg2012framework`, `rohe2020alignment` nur Metadaten.
3. **Wellenlänge und Trägerfrequenz des Messlasers im PSV QTec 3D**: nur Kurzbetriebsanleitung (`polytec2023qtec3d`, metadaten); I2 nennt 1549,7 nm und 40 MHz (KA S. 48), nicht in den Text übernommen. Ebenso keine Zahlenangabe zur Doppler-Verschiebung je m/s.
4. **Bildformeln** des Theory Manuals (Gl. 12.1 bis 12.5) sind nicht gelesen.
5. **Skript** zu Tab. 3.1 im Repo ablegen oder Tabelle streichen.
6. Entscheidung G2 (3.1 behalten oder in 2.2 aufgehen lassen) beim Betreuer.

## Hinweise

- Die Kapiteleinleitung von Kapitel 3 steht am Anfang dieser Datei vor dem Abschnitt, weil 3.1 der erste Abschnitt des Kapitels ist.
- Verweis auf 4.6 (Versuchsaufbau) ist `\xrefoffen`, bis das Label existiert.
- Umfang: ca. 840 Wörter, eine Tabelle, drei Gleichungen, etwa 2 Seiten.

## Nachträge Korrektur TH-23-K1 (2026-12-18)

- Heterodyn/I-Q: Beleg ist Theory Manual Abschn. 12 „PC-Based Digital Demodulation (VDD)“ (Software 9.1); Text auf diese Aussage eingeschränkt. Dass das PSV QTec 3D so arbeitet, ist nicht belegt: neues `\belegfehlt`.
- e ist als Einheitsvektor vom Messpunkt zum Vibrometer definiert (Vorzeichen Δf = +2(v·e)/λ bei Bewegung zum Vibrometer hin, Folie 20).
- Tab. 3.1 (Konditionszahlen): Skript nicht im Repository, im Text als Nachrechnung ohne Skript benannt; `\todo` entfällt.
- `\belegfehlt` im Text: vorher 3, nachher 4.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 3.1: Geometriepflicht des 3D-Modus aus 2.2 aufgenommen (Theory Manual, Abschn. 14.1, S. 14-1).

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Wellenlänge 1549,7 nm, Träger 40 MHz: `polytec2023qtec3d` S. 3-2. 1,29 kHz je mm/s: eigene Rechnung 2v/λ.
- Quadratursignale, Phase: `polytec2015theory` Gl. 12.1 bis 12.5; Ableitung nach der Zeit ist eigene Umformung. Heterodyn: `kohlenberg2026helmholtz` S. 64.
- Demodulationsverfahren des QTec: in den Unterlagen nicht angegeben, als Grenze formuliert.
- Gl. `eq:mp-rauschen`: eigene Herleitung aus D^T D; ersetzt den Hinweis auf ein nicht abgelegtes Skript, Tabellenwerte damit nachgerechnet (unverändert).
- Winkelfehler: `polytec2022psvhandbuch` S. 5-47, `polytec2023abgleich` Folie 22. Fortpflanzung auf die Komponenten: nicht untersucht, so im Text.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Formelzeichen der Doppler-Frequenz einheitlich f_D; Glossareintrag fD.
