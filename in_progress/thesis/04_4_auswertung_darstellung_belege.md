# Belegliste zu Abschnitt 4.4 (Stand Erweiterung TH-4.4b, 2026-12-17; davor Korrektur T-4.4-K, 2026-12-16)

Änderungen T-4.4-K2 (MINOR 3 bis 8 des Re-Gutachtens): Gleichungs- und Abbildungsbezüge im Text, Satz zum lokalen System in 4.4.4 (FG-06 L1 = Variante E), 160,7 Hz und 247,7 Hz als PSV-Spitzen in 5.2, Verzeichnisvorschlag um acht Einträge ergänzt. Änderungen T-4.4-K: PSV-Validierung (Datenweg, Bänder, Modenfit, Prüfstandstabelle) liegt in `05_2_validierung_psv_rohfassung.tex`. Polytec S. 9-11 und 9-38 sowie ECSS S. 15 am PDF bestätigt. `polytec2015theory` stützt W_RBW/Effektivwert und die H1/H2-Übereinstimmung nicht mehr (nur Verweis). Interne Quellen (FG, ADR, Laborbuch, Lastenheft O17) stehen nicht mehr als Zitat im Text, nur in dieser Liste.

# (ursprünglicher Titel) „Auswertung und Darstellung“ (Rohfassung, KI-Entwurf, Paket T-4.4)

Text: `in_progress/thesis/04_4_auswertung_darstellung.tex`. Pfade relativ zu `in_progress/`, wenn nicht anders angegeben. FG = `fachgrundlagen/`, LB = `laborbuch/`, ADR = `entscheidungen/`. Code = `software/src/ldv_automation/`. Kennzeichen: [D] Datei/Messrechner, [N] numerisch/synthetisch, [A] eigene Herleitung, [H] Herstellerangabe, [Code] Abgleich Text-Code durch den Autor (nur Lesen, nichts ausgeführt).

## 4.4.1 Datengrundlage und Konventionen

| Aussage im Text | Beleg |
|---|---|
| Spektren einseitig, Spitzenwert; Gl. (Skalierung); Software rechnet keine Spektren aus Zeitdaten | FG-02 2.1 [A] |
| Zeitabhängigkeit e^{+iωt}; CP_ab = <A B*>, a Antwort, b Referenz; Tabelle AP, CP, ABS, CPH | FG-02 2.1, 2.2 |
| Beispieldatei: 1000 Hz, 1600 Linien, Δf = 0,625 Hz, k0 = 1; Rechteckfenster, Mittelung 7 komplex | FG-02 2.3; `versuche/2026-11-02_prototyp/ergebnisse_7b.md` (M2, M5); LB 2026-11-05_auswerten-t3a-und-layout (Parameterzeile: 1000 Hz, 1600, 0,625 Hz, „7 (komplex)“) |
| Achsenfehldeutung Faktor 2,5, am 2.11. korrigiert | FG-02 2.3 „Frühere Fehldeutung“; ergebnisse_7b.md M2 |
| s_c, Konjugation, Voreinstellungen, Status in allen Ausgaben | FG-02 2.4 |
| Tabelle Annahmen M1, M2, M4, M5, M6, M8, M10, M12 | ergebnisse_7b.md (Tabelle); M1: rel. ≤ 5,8·10⁻⁸ ebd. und FG-02 9.9; M6: 13,3 % / 86,7 % ebd. |

## 4.4.2 Spektren, Punktmittel, H1

| Aussage | Beleg |
|---|---|
| kohärent (CPH) und Leistung (√AP) getrennt benannt; |CPH| = γ·√AP; ohne Referenz nur Leistungsspektrum; 3D-Betrag | FG-02 3.1 [A]; Lastenheft R-050 |
| Betragsmittel/quadratisches Mittel, Gleichung; wie PSV `AVGSEQ[ABS[…]]`; komplexes Mittel nicht Stufe 1; gleiche Gewichte; keine Kohärenzgewichtung | FG-02 3.2, 3.5 |
| Mittelformel und Punktzahl in der Bildunterschrift | `KONVENTIONEN.md` „Abbildungen“ (Nutzerentscheidung 2026-11-05); LB 2026-11-04_auswerten-t2-darstellung Nachtrag |
| H1, H2, γ², Einheit, Vib/Ref1 = Mobilität; γ² ≡ 1 ohne Mittelung → NaN | FG-02 3.3 |
| Übereinstimmung der Definitionen mit dem Theory Manual | FG-02 3.3 („TM S. 14–15 über I2 [H]“); `polytec2015theory` (Prüfstand volltext teilweise, Formelbilder nicht gelesen) |
| Beträge reproduzieren PSV-Punktmittel, ≤ 9,3·10⁻⁷ | FG-02 3.3 (W2 [D]) |
| γ²_min = 0,9, Maske kennzeichnet nicht löscht; ε ≈ 9 % bei n_d = 7 (Formel 0,089, MC 0,096), 95-%-Quantil 0,393 | FG-02 3.5, 3.4 [N] |
| Zufallsfehlerformel; MC ±6 % bei n_d = 25, Unterschätzung bis 8 % / 18 % bei n_d = 7 | FG-02 3.4 [N]; Formel selbst nur „wie Bendat/Piersol, Volltext nicht gelesen“ → **BELEG FEHLT** im Text markiert |
| Freigabe von Schwellen und Toleranzen durch den Nutzer | FG-02 Kopf („freigegeben am 2026-10-29“) |

## 4.4.3 Spitzen, Dämpfung, Bänder, Modenfit

| Aussage | Beleg |
|---|---|
| Kandidatenbedingung, p_min = 2, W = 20 Linien (±12,5 Hz), Parabel, −3-dB-Breite, Q, ζ = B/(2 f_sp) | FG-02 3.9; Code `auswertung/annahmen.py` (Voreinstellungen `prominenz_min = 2.0`, `fenster_linien = 20`, `kohaerenz_min = 0.9`, `n_min_linien = 3.0`) [Code] |
| „wie PSV“, S. 9-11 | FG-02 3.9 („HB 9-11 über W1 [H]“); `polytec2022psvhandbuch` (volltext teilweise, Kap. 9 gelesen). Polytec S. 9-11 am PDF bestätigt (2026-12-16): Peak-Anpassung nach kleinsten Quadraten, Dämpfung = volle Breite bei −3 dB, Q = f_max/Dämpfung (Gl. 9.1), ζ = Dämpfung/(2 f_max) (Gl. 9.2) |
| Prominenzauswahl ist Heuristik ohne Literaturbeleg | Code `auswertung/spitzen.py` Konstante `HINWEIS_PROMINENZ` [Code] |
| exakte Beziehung B = 2ζ f_n für Mobilität des Einmassenschwingers | FG-02 3.9 [A] |
| Tabelle Diskretisierungsfehler (B/Δf = 0,64 … 6,0) | FG-02 3.9 [N] (Prüfskript im Anhang von FG-02) |
| Kennzeichen-Tabelle; Schwelle B/Δf < 3 → Fehler ≤ +5,21 % | FG-02 3.9 |
| 67 von 114 Spitzen `aufloesungsbegrenzt` | FG-03 3.1 Punkt 1 (W5-1) [D] |
| Zwei Moden enger als ≈ B ein Peak; 0,5 B → +52 % | FG-02 3.9 „Grenze“ (RF-M1) [N] |
| Band geschlossen; 50,4776 vs. 50,48 mm/s/N, neun Linien | FG-02 9.9 (Golden File); ergebnisse_7b.md M10 |
| rms, rms_psv, bandnorm; W_RBW; leeres Band, abgeschnittenes Band; −3,0 % beim Rechteckfenster | FG-02 3.8; Effektivwert aus AP: `polytec2015theory` Gl. 3.17, S. 3-8 (gelesen, THESIS-QUELLEN 2026-12-28); W_RBW-Werte Rechteck 1,00, Hanning 1,50, Flat Top 3,77: Tab. 5.1, S. 5-7; Formel für W_RBW: eigene Herleitung (FG-08 5.1), Fachquelle Harris/Brandt steht aus → `\belegfehlt` nur dafür |
| Modenfit: Variablenprojektion + Levenberg-Marquardt; exakt ab B/Δf = 0,64; Rauschen 1,35 % / 4,2 %; Zwei-Moden-Fit gegen +106 % | FG-03 3.1, 3.2, 3.6 [N] (RF-F1 bis RF-F3) |
| n_fit = 6, 13 Linien, Gruppe < 3B, n_max = 4, ≥ 4n+3 Linien, ρ_max = 0,10, σ-Grenzen, n_P = 20, Median/IQR | FG-03 3.3, 3.4, 3.5; Code `annahmen.py` `SchwellenStufe2` [Code, nur Felder gelesen, Werte der Voreinstellung nicht im Detail abgeglichen] |
| ζ_Fit +8,8 % / +5,0 % über PSV (Label 132, 160,7 Hz / 247,7 Hz); beide PSV-Spitzen `aufloesungsbegrenzt`; keine Toleranz | FG-02 Abschnitt 8 (M11-Tabelle); FG-03 11 (M11); ergebnisse_7b.md M11 | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| keine vollständige Modalanalyse | FG-03 1 „Nicht enthalten“; Lastenheft R-054 |
| Quellen Ewins/Maia: Metadaten | FG-03 10; literatur.bib (Prüfstand metadaten) → **BELEG FEHLT** im Text markiert |

## 4.4.4 Betriebsschwingform, Phase, lokales KS

| Aussage | Beleg |
|---|---|
| Linienwahl, Gleichstand, Fehler außerhalb; CPH/H1; ohne Referenz nur √AP, Phase ungültig; 3D-Kennwerte (drei Formeln) | FG-02 3.6 [A]; Lastenheft R-052 |
| Phase zyklisch, Graustufen mehrdeutig; erste Umsetzung: 49 % der Pfeile kürzer als Markerradius, `twilight` bei 0° unsichtbar; Entscheidung: Pfeil konstanter Länge (≈ 0,8 Punktabstand), heller Rand, Betrag über Markergröße, Kreislegende | ADR-025 (Kontext, Entscheidung); `darstellung/stil.py` (`ZYKLISCHE_SKALA`, Docstring) [Code] |
| Fachabnahme M-1 MAJOR; Ansicht 4 zunächst nicht freigegeben | LB 2026-11-04_auswerten-t2-darstellung („Probleme“, Nachtrag 2026-11-05) |
| Pfeil unter dem Marker | LB 2026-11-05_auswerten-t3a-und-layout Nachtrag K-AUSW-D3 |
| absolute Phase gegen Ref1 (M8 unbestätigt) oder relativ; Thesis nur relativ solange M8 offen; Punkte γ² < γ²_min und PSV-ungültige bleiben im Bild | ADR-025 (Entscheidung, Konsequenzen); `KONVENTIONEN.md` Abbildungen |
| Hinweis „unbestätigt“ in der Oberfläche | LB 2026-11-05_auswerten-t3b-ansichten (Kennzeichen „⚠ unbestätigt (M8 …)“) |
| Betreuervorgabe KOS-Transformation (B6) | LB 2026-11-09_betreuertermin-daniel, B6; Lastenheft R-070 |
| FG-06 freigegeben 2026-12-16 (L1–L6); Normale aus Elementnetz, keine Normale in der Datei lesbar; Konstruktion Gl. (lokal-ks); τ = 0,1 Ersatzachse y_g, Konvention ohne Beleg; nur lineare Größen (CP, CPH, H1) | FG-06 Kopf, 3.1, 3.2, 3.3, 4, 8 (L1–L6), 10 (U1) [A] |
| Sicherheitsgrad „plausibel“, Hinweis „M12 Annahme“, Gerätetest offen | FG-06 6, 8 (L5), 10 (U2) |
| R-070 umgesetzt: Kern `lokal_ks` (Etappe K1 bis K3, Commit 411e5fe, Tests RF-L1…L8) und GUI G1 (Commit c7adfd0: Gruppe „Lokales KS“ in Ansicht 1, 2, 4, Spalte „Amplitude lokal“ in Ansicht 6, Orte in Ansicht 4 im Ursprungs-KS); am Gerät nicht bestätigt (M12 x/y-Orientierung, Sichtprüfung 125 % und 1366×768, Animation/Ansicht 6 nicht visuell geprüft, keine PSV-Referenz, RF-L8 nur Regressionswert) | `anforderungen/nachverfolgung.md` R-070 (Stand: „umgesetzt (Kern + GUI), am Gerät nicht bestätigt“); LB 2026-12-16_b2-lokales-ks-kern, LB 2026-12-16_b2-g1-gui-lokales-ks; Code `auswertung/lokal_ks.py` [Code] |
| Satz: lokales System wird an einem gewählten Punkt bestimmt und gilt für alle Punkte der Darstellung; Transformation nur für lineare Größen (Variante E) | FG-06 8 (L1 = E, freigegeben 2026-12-16), 3.3 [A]; im Text ohne Zitat der Fachgrundlage |
| Konstruktionsbeleg (Orthonormalbasis aus Normale) fehlt | FG-06 9 (RA-1) → **BELEG FEHLT** im Text markiert |

## 4.4.5 Kennwerte und MAC

| Aussage | Beleg |
|---|---|
| B4/B5: Messungen vergleichen, Auswertungen nebeneinander | LB 2026-11-09_betreuertermin-daniel (B4, B5) |
| Vorher/Nachher = Konfigurationen, Funktion „zwei Messungen an bestimmten Parametern ideal vergleichen“; Parameter offen | LB 2026-12-04_antworten-daniel-florian (Zeile Vorher/Nachher, „Offene Punkte“); Lastenheft O17 |
| R-075, R-076 Inhalt | Lastenheft R-075, R-076; LB 2026-12-10_R075-R076-kennwerte-mac „Ziel“ |
| Zeilenbildung, Δf_tol = 2Δf, gegenseitig nächste Nachbarn, Bezug = erste Messung, Kettenabhängigkeit; Alternative MAC-Paarung nicht vorgesehen | FG-05 3.6; Code `auswertung/kennwerte.py` (Modul-Docstring, `bilde_zeilen`) [Code] |
| bei verschiedener Auflösung größerer Δf | LB 2026-12-10_R075-R076-kennwerte-mac (N1); Umsetzung im Code **nicht geprüft** (FG-05 7 Punkt 7 beschrieb den Stand vor der Umsetzung) |
| Methode einheitlich je Zeile; ζ aus Breite 0,0066 statt 0,005 | FG-05 3.7 (N2) mit FG-02 RF-P3 [N] |
| Tabelle Spalten (f, ζ, Band, Methode, Amplitude, Kennzeichen); Amplitude Option a (B1), 0,1058 statt 0,1592 (m/s)/N | FG-05 3.7, 8 (B1); LB 2026-12-10_R075-R076-kennwerte-mac (B1) [N] |
| MAC-Definition hermitesch; transponierte Form falsch (v = (1,i)/√2); Eigenschaften; ECSS reelle Form | FG-05 3.2 [A], [N]; `ecss2008modalsurvey` (Prüfstand volltext teilweise; 3.2.26 S. 15 laut bib-Notiz gelesen). S. 15 gelesen (2026-12-16) |
| hermitesche Form, 1/N: keine Quelle | FG-05 9, 10 (R1); Laborbuch 2026-12-10 → **BELEG FEHLT** im Text markiert |
| MAC-Einführung (allemang1982mac, allemang2003mac) | nur Verweis; Prüfstand metadaten, keine inhaltliche Aussage gestützt |
| gemeinsame Punktmenge (eine Menge je Paar), Ausschlusslogik, doppelte Labels, 3D-Stapelung, 1D/3D-Rückfall, Diagonale bei gleicher Tabellenzeile | FG-05 3.3, 3.4, 3.5, 6; Code `auswertung/vergleich.py` (`kreuz_mac`, `kreuz_mac_zugeordnet`) [Code] |
| E[MAC] = 1/N; N < 2 → NaN `zu_wenige_punkte`; Warnung < 10 Punkte (Nutzerentscheidung, einstellbar, nicht belegt) | FG-05 3.4; LB 2026-12-10 (N3); Code `MAC_WARN_N = 10` [Code] |
| Polytec-Beispiel 0,9; Software legt keine Schwelle fest | FG-05 3.5 („SM 9-38 über W1 [H]“); `polytec2022psvhandbuch`. Polytec S. 9-38 am PDF bestätigt: MAC < 0,9 verschieden, > 0,9 ähnlich, 1 gleich; Formel |Mean(A1·conj(B1))|²/(Mean|A1|²·Mean|B1|²) ist identisch mit der hermiteschen Form (Faktor 1/N kürzt sich) |
| N5 MAC bei verschiedenen Achsen; N7 NaN bei verschiedener Phasenkonvention | LB 2026-12-10 (Entscheidungen); Code `kennwerte.py` `HINWEIS_MAC_PAAR_ACHSEN`, `vergleich.py` `HINWEIS_PHASENKONVENTION` [Code] |
| ODS ≠ Eigenform; nahe Moden → MAC < 1 möglich | FG-05 3.1 |
| Stand: Funktion umgesetzt, Referenzfälle als Tests, Ansicht 6 mit Hintergrundjob, nichts am Gerät bestätigt; Fachabnahme/Review ohne BLOCKER/MAJOR | LB 2026-12-10_R075-R076-kennwerte-mac; LB 2026-12-16_b1-ansicht6-vergleich; `anforderungen/nachverfolgung.md` R-075/R-076; FG-05 10 Punkt 4 (nur synthetisch) |

## 4.4.5a Mehrere Messungen, Diagramme, Achsen (R-058, R-059, R-073; TH-4.4b, `sec:ausw-mehrere`)

| Aussage | Beleg |
|---|---|
| R-058, R-059, R-073 Muss; Quelle Betreuertermin 2026-11-09 | Lastenheft R-058, R-059, R-073 (Quelle B4, B5, B9; Änderungsvermerk 2026-11-09) |
| Achsenoption in `darstellung`, eine Quelle für Oberfläche/Arbeitsbild/Thesis-Skript; Nachbearbeitung in `PlotFlaeche` verworfen; `achsen=None` bitgleich | ADR-028 (E1, Begründung); Code `darstellung/achsen.py` (Modul-Docstring) [Code] |
| Achsenleiste Ansicht 1–3; Zoom schreibt feste Werte, Zurücksetzen = Auto; Potenzschreibweise, Meldung bei ungültiger Eingabe, <0,001 / ≥10⁶ als m·10ⁿ, Anzeige 4 signifikante Stellen (Eingabe 1200,5 → „1200“) | LB 2026-11-11_auswerten-etappe-a-achsen (Ergebnis, Offene Punkte); ADR-028 (E12) |
| Regressionstest der Thesis-Abbildungen (Struktur, PNG-SHA-256) | LB 2026-11-11_auswerten-etappe-a-achsen (Vorgehen 1) |
| 38 Prüfsummen der Thesis-Abbildungen unverändert (Härtung) | LB 2026-11-21_haertung-matplotlibrc (Ergebnis) |
| y-Bereiche bleiben beim Ansichtswechsel erhalten | ADR-028 (Konsequenzen) |
| Erhalt der Achseneinstellung beim **Messpunktwechsel** (Akzeptanzkriterium R-073) | **BELEG FEHLT** im Text markiert; kein Test und kein Laborbucheintrag dazu gefunden (nur Matrix nennt Tests `test_gui_achsen.py`, `test_achsen_zustand.py`, Inhalt nicht geprüft) |
| Messungsliste, stabile Kennung, Kurzname ≤ 12 Zeichen, eindeutig; Ansicht 1–4 aktive Messung, Ansicht 5 alle | Code `gui/messungen.py` (Modul-Docstring, `KURZNAME_MAX = 12`) [Code]; ADR-028 (E2) |
| Lastenheft: bis zu drei Messdateien; Umsetzung höchstens vier (Annahme, ≈ 115 MiB je Messung, Arbeitsspeicher Messrechner unbekannt) | Lastenheft R-058 (Akzeptanzkriterium); ADR-028 (Entscheidung); Code `MESSUNGEN_MAX = 4` [Code]; Abweichung im Text offen genannt |
| Serie = Messung, Messpunkt (Label oder Mittel), Größe, Komponente, Kanalpaar; Größen Spektrum, \|H1\|, \|H2\|, γ², Phase; Phase beim Mittel nicht darstellbar | Code `darstellung/serien_daten.py` (`SerienSpec`, `GROESSEN`, `GRUND_PHASE_MITTEL`) [Code] |
| überlagert/nebeneinander, eigene Frequenzachse je Linie ohne Interpolation, Teilbilder ≤ 4, zwei Spalten ab drei, y gekoppelt nur bei gleicher Größe und Einheit, Legende einmal unter dem Bild, kein Titel, Linienart/Farbe nach festem Slot | Code `darstellung/diagramm.py` (Modul-Docstring) [Code]; ADR-028 (E4) |
| Referenzkanäle verschieden: nicht gemeinsam darstellbar, Einheit der ersten Serie gilt | ADR-028 (Konsequenzen) |
| Serien aus Ansicht 1–3 übernehmen, Bild speichern mit Stempel je Datei, Git-Hash, M8-Zeile | LB 2026-11-18_auswerten-etappe-c-diagramme (Ergebnis) |
| BLOCKER Etappe B (Einheiten bei „nebeneinander“) | LB 2026-11-14_auswerten-etappe-b-vergleich (Vorgehen 2) |
| fester y-Bereich je Größe gilt auch bei anderer Einheit (Korrektur TH-4.4-K3) | LB 2026-11-14_auswerten-etappe-b-vergleich (Offene Punkte); Code `darstellung/diagramm.py` Z. 376–378 (`_wende_achsen_an`: `y_bereich(groesse)` auf jede Gruppe Größe+Einheit, also auch bei anderer Einheit), selbsttätige Kopplung nur bei gleicher Größe und Einheit Z. 284 [Code] |
| 90–320 ms Zeichenzeit (Linux, ohne Qt), ≈ 115 MiB je Messung | ADR-028 (Begründung) |
| Gerät: nicht geprüft; UI-38 offen; laut LB vom 2026-11-23 nicht durchgeführt: W3–W10, Remotedesktop, AV | `anforderungen/nachverfolgung.md` R-058, R-059, R-073 („UI-38 am Gerät offen“); LB 2026-11-23_messrechner-com-trockenlauf („Nicht durchgeführt“) |
| Kennwerttabelle/MAC auf drei Messungen begrenzt (gewollt), Reiter lädt vier | Code `auswertung/kennwerte.py` `MESSUNGEN_MAX = 3`, `auswertung/jobs.py`; `gui/messungen.py` `MESSUNGEN_MAX = 4`; Nutzerentscheidung (R-075 „bis zu drei“) |
| y-Achse: selbsttätige Kopplung nur bei gleicher Größe und Einheit; fester y-Bereich je Größe ist Nutzeroption | Code `darstellung/diagramm.py` Z. 284 [Code]; LB 2026-11-14_auswerten-etappe-b-vergleich (Offene Punkte) |

## 4.4.5b Animation der Betriebsschwingform (R-071; TH-4.4b, `sec:ausw-animation`)

| Aussage | Beleg |
|---|---|
| R-071 Muss, Akzeptanzkriterium; Nutzerwahl 3D drehbar | Lastenheft R-071; ADR-029 (Kontext) |
| mplot3d in `Figure`+`FigureCanvasQTAgg`; Alternativen pyqtgraph.opengl (2,8 ms/Bild, +5 MB), PyVista (+86 MB, OpenGL 3.2); 40–55 ms/Bild; Rückfallreihenfolge | ADR-029 (Alternativen, Konsequenzen) |
| d̂ = v̂/(iω), Auslenkung als Voreinstellung, Schnelle Option, H1 → m/N, ω aus Linienfrequenz, θ = ωt | FG-04 2, 3.1 [A] (freigegeben 2026-11-09); Lehrbuchbeleg **fehlt** (im Text `\belegfehlt`) |
| Ortsformel Gl. (animation-ort), Ellipsenbahn | FG-04 3.2, 3.4 |
| Referenzfall 1 mm/s bei 100 Hz → 1,5915·10⁻⁶ m (RF-A1); 1,59 µm | FG-04 3.5, 5 [N]; Toleranz rtol 1e-12 ebd. |
| θ_max = π/2 − φ; Vorlauf Δφ/ω früher; θ = 0 = Ref1-Maximum; M8 absolut Halbperiode, relativ bildgleich | FG-04 3.2, 3.3 [A] |
| RF-A1…A14 als Tests umgesetzt | LB 2026-11-12_animation-rechenkern (RF-A1–A14, RF-N1–N7), 2026-11-18_animation-daten-zeichnung |
| Überhöhung s = α·d_NN/D_ref, α = 0,25 (Gestaltungsvorschlag), Pflichtangaben im Bild | FG-04 3.5; Code `auswertung/animation.py` `ALPHA_VORGABE = 0.25` [Code] |
| Fehler Schnelle: Faktor ω falsch, Nachtrag 2 | LB 2026-11-18_animation-daten-zeichnung (Vorgehen 2, 3); FG-04 Nachtrag 2 |
| ungültige Punkte stehen in Ruhelage; 3D nur bei drei gültigen Komponenten (A-1); ohne Phase Fehler; Duplikatregel | FG-04 3.6, Kopf (A-1), Nachtrag 3; LB 2026-11-18_animation-daten-zeichnung, 2026-11-18_animation-flaeche-an6 |
| M8/M12 aus einer Quelle; M12 bleibt bei D ≠ I (fail-closed) | LB 2026-11-19_animation-ansicht4-an7 (Vorgehen 2, 3) |
| Ansicht 4 Modus Standbild/Animation, Leiste, 12 Tasten, Stufen L0–L2 | LB 2026-11-19_animation-ansicht4-an7 (Ergebnis); Code `gui/animationsflaeche.py` (Modul-Docstring) [Code] |
| Bildrate: Ist 2,93/s statt 5/s (MAJOR), nach Korrektur 4,98/s | LB 2026-11-18_animation-flaeche-an6 (Vorgehen 4, Ergebnis) |
| Standbild PNG/PDF mit Stempel, Tabelle der Werte, Messskript `animation_messen.py` | LB 2026-11-19_animation-an8-an9 (Ergebnis) |
| Containerwerte Blickwechsel 869 → 232 ms (1500 Punkte) | LB 2026-11-20_animation-label-zoom-tempo (Ergebnis); nur Richtwert |
| Messrechner 2026-11-23: 126/98/277 ms; 5,0/9,9/10,0 Bilder/s bei Soll 5/10/20; Phasenregler 128 ms (max 1206 ms); kalt/warm 241/17 ms; M7: ruckelt, Punktnummern und Ticks überlappen → lokale Sichtprüfung nicht bestanden (Teilstand von UI-38; UI-38 selbst laut `pruefanleitung_animation.md` Z. 9 „über Remotedesktop“, offen) | LB 2026-11-23_messrechner-com-trockenlauf (Tabelle, Zeile „Animation M1–M6“, „M7“) |
| Keine Nachprüfung am Gerät nach den am 23.11. benannten Anpassungen (LB 2026-11-23, „Offene Punkte“) | **BELEG FEHLT** (im Text `\belegfehlt`); kein späterer Laborbucheintrag gefunden; Matrix R-071: „UI-38 nicht bestanden (23.11.)“ |
| Kein Vergleich mit PSV-Animation (Größe/Skalierung in PSV nicht dokumentiert) | FG-04 3.1 („Ehrlich unsicher“, RA-1) |
| Härtung gegen fremde matplotlibrc | LB 2026-11-21_haertung-matplotlibrc |

**Hinweise zur Korrektur TH-4.4-K3 (2026-12-17):**
- *UI-38 (N2):* Laborbuch 2026-11-23 (Ergebnis-Tabelle, Zeile „Animation M7“: „UI-38 nicht bestanden“) und Matrix `anforderungen/nachverfolgung.md` (R-071: „UI-38 nicht bestanden (23.11.)“) führen UI-38 als Ganzes als nicht bestanden. Die Trennung im Text in einen lokalen Teilstand (Sichtprüfung am Messrechner) und einen offenen Remotedesktop-Teil ist eine Auslegung des Verfassers nach `versuche/naechster-termin_messrechner/pruefanleitung_animation.md` Z. 9 (UI-38 „über Remotedesktop“, offen bis zur Bestätigung durch Jakob). Die Prüfanleitung ordnet auch M7 als „Nutzerurteil über Remotedesktop“ ein, während das Laborbuch M7 als lokale Sichtprüfung führt; diese Abweichung ist nicht aufgelöst.
- *Frequenz 105 Hz (N3):* Das Laborbuch 2026-11-23 nennt nur „105 Hz“. Die Bedeutung als Frequenz der animierten Linie belegt das Messprotokoll `versuche/2026-11-23_messrechner/messungen/animation_lokal.md` (Feld `frequenz_hz` = 105,000; Tabelle M1 bis M6). Die Angabe ist deshalb erklärt und nicht als `\belegfehlt` markiert.

## 4.4.6 Zeichenschicht und Abbildungen

| Aussage | Beleg |
|---|---|
| matplotlib mit `Figure`/`FigureCanvasQTAgg`, ohne `pyplot`; Alternativen; 42–52 ms / ca. 400 ms; 19 MB; pyqtgraph 5–10× schneller, 2 MB; Windows zu prüfen | ADR-021 (Datum 2026-11-03) |
| matplotlib-Verweis | `hunter2007matplotlib` (Prüfstand metadaten; nur Verweis) |
| Schicht `darstellung/`, vier Zeichenfunktionen für Spektrum, FRF, Spitzen, Schwingform (zusätzlich `zeichne_diagramm`, `zeichne_animation`, im Text nur erwähnt), kein Qt/pyplot, Stil als Parameter, `THESIS_STIL` (Graustufen, 9 pt), Arbeitsbild mit Stempel | ADR-024; Code `darstellung/__init__.py`, `stil.py`, `bild.py` [Code] |
| `tools/auswertung/abbildungen.py` verwendet noch `pyplot` | ADR-024 „Konsequenzen“; Code-Check: `grep pyplot software/tools/auswertung/abbildungen.py` → Zeile 38 [Code] |
| Abbildungsregeln (Farbe, Gelb, Achsen, Titel, ζ-Angaben) | `KONVENTIONEN.md` „Thesis-Formalien“ und „Abbildungen“ |
| Sichtprüfung A5/Graustufen offen | LB 2026-11-06_abbildungsskript „Offene Punkte“ |
| Skript erweitern, Abbruch bei unsauberem Stand, `--erlaube-dirty`, Ausgabe außerhalb des Repos, Dateinamen, Manifest, PNG+PDF, Cloud/Messrechner | ADR-027; Code `tools/auswertung/darstellung_beispiel.py` (Modul-Docstring) [Code] |
| 16 Dateien, bitgleicher Doppellauf, Rohdatei unverändert, Spektrum an Label 132 = PSV-CPH (rtol 1·10⁻⁵) | LB 2026-11-06_abbildungsskript „Ergebnis“ |
| offene MINOR-Punkte, Hash-Quelle am Messrechner | ADR-027 „Konsequenzen“; LB 2026-11-06_abbildungsskript |
| Abbildung `fig:ausw-ansichten` (Spektrum, FRF, Spitzen): Platzhalter, Datei nicht erzeugt und nicht in `abbildungen/` abgelegt | Platzhalter im Text, Erzeugung über `tools/auswertung/darstellung_beispiel.py` [Code] |

## 5.2 Validierung gegen PSV (Datei `05_2_validierung_psv_rohfassung.tex`, Korrektur K2)

| Aussage | Beleg |
|---|---|
| PSV-Spitzen 160,7 Hz und 247,7 Hz; Fitfrequenzen 160,563 Hz und 247,669 Hz; ζ-Abweichungen +8,8 % und +5,0 % | FG-02 Abschnitt 8 (Tabelle, Zeilen 1 und 2); `versuche/2026-11-02_prototyp/ergebnisse_7b.md` (Tabelle Peak-Fit und Zeile B-1 an Label 132) | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**

## Verzeichnisvorschlag (`verzeichnis_vorschlag_04_4.tex`, Korrektur K2)

| Eintrag | Beleg |
|---|---|
| $\varepsilon$ (Zufallsfehler), $\gamma$ (Betrag der Kohärenz) | FG-02 3.4 bzw. 3.1 (vgl. Zeilen oben) |
| $s_c$, $\mathcal C$ | FG-02 2.4 |
| $p_\mathrm{min}$ | FG-02 3.9 |
| $n_\mathrm{fit}$, $n_\mathcal P$ | FG-03 3.3 bis 3.5 |
| $M$ (Punktmittel) | FG-02 3.2 |

## 4.4.7 Prüfstand und Grenzen

| Aussage | Beleg |
|---|---|
| Tabelle Prüfstand; Golden File | FG-02 9.9; ergebnisse_7b.md; `anforderungen/nachverfolgung.md` (R-050, R-051: „PSV-Anzeige offen“) |
| Gültigkeit: linear, ζ < 0,2, Bandbreite, Amplitudengang nicht belegt | FG-02 7; FG-03 3.6 |

## Lücken und Abweichungen in den Unterlagen

1. **Fehlende Quellen:** (a) Zufallsfehlerformel, Bendat/Piersol Volltext (`bendat2010random`: metadaten); (b) hermitesche MAC-Form, 1/N, Missbrauchsfälle: Volltext Allemang 2003 bzw. Allemang/Brown 1982; ECSS-E-ST-32-11C 3.2.26 gegen PDF; (c) Konstruktion der Orthonormalbasis aus der Normalen (FG-06 RA-1); (d) Ewins, Maia/Silva (Kurvenanpassung, Mehr-Moden-Fit).
2. **Seitenangaben** Polytec S. 9-11, 9-38 und ECSS S. 15: erledigt (am PDF bestätigt bzw. gelesen, 2026-12-16).
3. **Widersprüche im Repo:** `kapitel-map.md` nennt R-075/R-076 „nicht in der Oberfläche“, Laborbuch 2026-12-16_b1 und Nachverfolgungsmatrix zeigen Ansicht 6 umgesetzt. Zu R-070 (erledigt, TH-4.4b, 2026-12-17): Die Matrix führt R-070 inzwischen als „umgesetzt (Kern + GUI), am Gerät nicht bestätigt“; der frühere Vermerk „offen“ bzw. „GUI-Anbindung in Arbeit“ ist im Text und in dieser Liste angeglichen. Kopf FG-05 enthält „Entwurf zur Freigabe“ im Text, aber „FREIGEGEBEN (Nutzer, 2026-12-11)“ in der Kopfzeile. Kopf FG-02 enthält „Freigabe der eingearbeiteten Fassung offen“ neben „vom Nutzer am 2026-11-02 freigegeben“.
4. **Nicht abgedeckt:** Export, weitere Oberflächen-Details. (R-058, R-059, R-071, R-073 sind seit TH-4.4b in 4.4.5a/4.4.5b behandelt, siehe unten.)
5. **Nicht geprüft:** Test- und Abdeckungszahlen (bewusst nicht in den Text übernommen); Voreinstellungen des Modenfits im Code nur an den Feldnamen abgeglichen; Δf_tol-Regel „größerer Δf“ im Code nicht geprüft; Windows-Darstellung am Messrechner.

6. **Offen (Befund 4 des Gutachtens):** Volltexte fehlen für Bendat/Piersol (Zufallsfehler), Ewins/Maia (Kurvenanpassung), Allemang (hermitesche MAC-Form, 1/N, Missbrauchsfälle); Stellen bleiben als \belegfehlt bzw. eigene Herleitung gekennzeichnet. Zusätzlich neu: Quelle für W_RBW/Effektivwert.
7. **d_max/d_min:** Benennung folgt dem Code (`auslenkung_*`), Einheit m/s; im Text erläutert.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang F.7, F.8, G.7, H.4, H.5, I.2; `eq:spektrum-skalierung`, `eq:zufallsfehler`, `eq:parabel` und `tab:ausw-diskretisierung` ersetzt durch `eq:sv-spektrum`, `eq:sv-zufall`, `eq:ods-parabel` und `tab:ods-diskret` (Anhang D). Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- `tab:ausw-groessen`, `eq:h1h2` und `eq:schwingform-3d` entfallen; Vollfassung in 3.2 (`eq:sv-leistungen`, `eq:sv-frf`) und 3.3.1.
- 4.4.3: Definitionen, Diskretisierungsfehler (5,21 %) und Nachbarmoden (52 %) in 3.3.2; Fit-Genauigkeit (1,35 %, 4,2 %, +106 %) in Anhang D (`sec:fg-fit`).
- 4.4.2: Abweichung der Punktmittel (9,3e-7) in 5.2.1.
- 4.4.7: Bildzeiten und UI-38 in 5.3.3; `\belegfehlt` zur Wiederholung der Sichtprüfung dorthin verschoben.

## Korrektur K3-KORR (2026-12-22)

- 67 von 114 Spitzen: Kanalpaar Vib Z/Ref1 (LB 2026-10-30_w5-auswertung-stufe1; Test `test_aw_stufe2.py::test_befunde_beispieldatei`, korrigierte Achse).

## Nachtrag THESIS-FG08 (2026-12-28)

Stand von FG-08 (freigegeben 2026-12-24, Nachtrag 3.2 vom 2026-12-25) in 4.4.1 und 4.4.2 eingearbeitet.

| Aussage | Beleg |
|---|---|
| n_d je Punkt aus `feld_3c` (Signal Enhancement, Werte 7 bis 25, −1 unbekannt); Wert über 5·n_set: eingestellte Anzahl mit Warnung | FG-08 3.3 (F1); Code `dateiangaben.py` (`mittelungsregel`, `SE_FAKTOR_MAX`); Laborbuch 2026-12-25_gesamtreview-software |
| Beispieldatei: 102 Punkte n_d = 7, 33 Punkte 8 bis 25; Status „plausibel“; Gegenprobe Label 288 (Soll 25) offen | FG-08 3.3 (Tabelle 7: 102; 8–10: 13; 11–15: 13; 16–25: 7 = 33), 10; Status laut FG-08 7 und Code `STATUS_AUS_DATEI` |
| Schätzung aus der Streuung von H1 stützt Mitmitteln der Zusatzblöcke (grob) | FG-08 3.3 Nr. 4 [D, N] |
| ε an den 33 Punkten bis Faktor 1,89 kleiner (√(25/7)) | FG-08 10 (F1), RF-A3 |
| „SE-Gewichtung nicht berücksichtigt“ | FG-08 3.3; Code `HINWEIS_SE` |
| γ² = NaN bei n_d = 1 „nicht prüfbar“, nicht „unter der Schwelle“, nicht ε = 0; bei n_d ≠ 1 (z. B. AP = 0) Datenmangel | FG-08 3.2 und Nachtrag 2026-12-25; Laborbuch 2026-12-25 (Nutzerentscheid); Code `darstellung/auswahl.py` (`g2_ohne_mittelung`), `animation_daten.py` |
| Animation: n_d = 1 Punkt bewegt, in Legende/Tabelle „nicht prüfbar“; n_d ≠ 1 Punkt steht | Laborbuch 2026-12-25 (Zeile γ²); Code `animation_daten.py` (`g2_nicht_pruefbar`), `auswahl.py` |
| Status je Datei: M6 = Deutung von `feld_04` (Codes 1 und 3, bestätigt 2026-11-02), Gültigkeit je Punkt Ergebnis je Datei; M5 Art/Anzahl „aus Datei gelesen (plausibel)“; Fenster nur für die Beispieldatei bestätigt | FG-08 4.1, 7; Code `annahmen_datei.py` (`_status_m6`, `status_parameter`), `annahmen.py` (`STATUS_AUS_DATEI`) |

Zu σ im Vergleich (FG-08 6: eigenes Δf je Messung, Faktor 0,0508, 0,5 bei `aufloesungsbegrenzt`): kein Text in der Thesis, die Vergleichsansicht ist in 4.4 nur über R-078/Ausblick erwähnt; keine Änderung.

## Nachtrag THESIS-FG08-K (2026-12-28, Korrektur nach GUT-FG08)

- Nr. 1: NaN bei n_d = 1: formal ε = 0 (nicht γ² = 0), deshalb ε NaN (FG-08 3.2).
- Nr. 5: `rms_psv` „wie PSV“ nur bei Rechteck/Beispieldatei (FG-08 5.4, 8; Code `baender.py` Modulkopf).
- Nr. 6: n_d je Punkt „nach bisheriger Deutung (plausibel)“ (FG-08 1, 3.3).
- Nr. 7: Je-Datei-Status auf M1, M2, M4, M5 beschränkt; M6 (Deutung) und M10 (Regel) allgemein (FG-08 7: M10 dateiunabhängig; `_status_m6`).
- (erledigt in THESIS-QUELLEN 2026-12-28, siehe unten) Herstellerquelle zu Signal Enhancement (SM 7-25, TM 13-7) nicht zitiert, Prüfstand der Einträge `polytec2022psvsoftware`, `polytec2015theory` war „metadaten“.

## Nachtrag THESIS-FG08-K2 (2026-12-28)

- R2: M6 nur für Codes 1 und 3 bestätigt, andere dokumentierte Codes „Annahme (Code laut Doku, in Datei nicht bestätigt)“, offene Bits „offen“ (FG-08 4.1, 7; Code `_status_m6`); M10 dateiunabhängig (FG-08 7).

## Nachtrag THESIS-QUELLEN (2026-12-28)

| Aussage im Text | Beleg |
|---|---|
| Effektivwert √(ΣAP/(2W_RBW)) | `polytec2015theory` Gl. 3.17, S. 3-8 (am Seitenbild gelesen) |
| W_RBW Rechteck 1,00, Hanning 1,50, Flat Top 3,77 | `polytec2015theory` Tab. 5.1, S. 5-7; das Handbuch nennt W_RBW nur „Window factor“, keine Formel |
| Formel von W_RBW (Gl. `eq:sv-wrbw`) = eigene Herleitung | FG-08 5.1; `\belegfehlt` bleibt nur für die Fachquelle (Harris 1978, Brandt 2011; stehen aus) |
| Obergrenze Fünffaches der eingestellten Anzahl bei SE | `polytec2022psvsoftware` S. 7-25 (Stufe Best bis fünffach, Defaults bis dreifach); `polytec2015theory` S. 13-7 („up to five times“) |
| Gewichtung nach Rauschpegel; 1/Rauschpegel² | `polytec2015theory` Abschn. 13.6, S. 13-7 (Wortlaut: nach Rauschpegel gewichtet, niedriger Pegel höher); `polytec2023messeinstellungen` Folie 15 (1/Rauschpegel²; Herstellerfolie, Schulungsunterlage 06) |
| Dass die Zahl der Blöcke in `feld_3c` steht | nicht belegt, bleibt „nach bisheriger Deutung (plausibel)“; keine Quelle zitiert |
| „Punkte, deren Status nach der Regel der Software nicht gültig ist“ (Phasenansicht, Verformung) | FG-08 4.1: Overrange-Ausschluss ist eine eigene Regel der Software; PSV-Verhalten nicht belegt (`polytec2022psvpresentationen` S. 3-37 gilt nur als Merge-Kriterium); Text vorher „von PSV als ungültig markierte Punkte“ (ungenau) |

Prüfstand der Quellen: `polytec2015theory`, `polytec2022psvsoftware`, `polytec2022psvpresentationen` „volltext teilweise“, `polytec2023messeinstellungen` „volltext“ (jeweils Herstellerangabe, nicht begutachtet).

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Qualitätsmaße und Werte der Beispieldatei | FG-09; abbildungen/messdatei_manifest.json (Kohärenzkarte 440,625 Hz, Median 0,991, Minimum 0,287, 20 Punkte unter 0,9) |
| Spektrum, FRF, Spitzen, Schwingform | abbildungen/messdatei.py; 135 Punkte, 114 Spitzen |
| Wortlaut der Spitzensuche | Fachabnahme FINAL, FG-02 |
| Bericht | ADR-058; Paket bericht |
| Export Version 3 und 4 | ADR-056 |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Nach Anhang H verschoben: Eigenschaften des MAC, Bildung der Kennwertzeilen, Gleichungen der Animation (sec:app-gui-animation), Achsen und Diagramme (sec:app-gui-diagramme). Phasenkollinearität als C_φ. Kohärenzkarte: Grauskala ab 0,25 (Minimum 0,287).

## FINAL-TH-5 (2026-12-30)

Offene Annahmen um M13 bis M15 ergänzt (Tabelle in Anhang F); Schwelle 0,9 als einstellbare Maske erläutert (FG-09, 3.1); Wertung des PSV-Handbuchs vervollständigt (S. 9-38).

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Folgebilder pixelgleich: darstellung/animation_folgebild.py, Tests test_gui_animation_folgebild.py. Punktnummern ohne Überdeckung mit Hinweis: darstellung/animation3d.py (label_schritt, Text „nur jedes n. gezeigt (Dichte)“). Sichtprüfung nicht bestanden: Protokoll 2026-11-23.
