# Belegliste zu Abschnitt 4.3 „Datenübernahme“ (Paket TH-4.3, Stand 2026-12-17)

Text: `in_progress/thesis/04_3_datenuebernahme.tex` (Rohfassung, nicht kompiliert, nicht committet). Pfade relativ zu `in_progress/`. FG = `fachgrundlagen/`, LB = `laborbuch/`, ADR = `entscheidungen/`, W2 = `analysen/2026-10-29_W2_svd-format.md`, E7b = `versuche/2026-11-02_prototyp/ergebnisse_7b.md`, Code = `software/src/ldv_automation/auswertung/`. Interne Kürzel stehen nur hier, nicht im Text.

## 4.3.1 Datenweg

| Aussage im Text | Beleg |
|---|---|
| Alternativen A/B/C, Vor- und Nachteile; Entscheidung A; drei Gründe | ADR-020 (Tabelle, Entscheidung, Begründung) |
| Gleichstand an Label 132: Vib X/Y/Z bitgleich, H1 ≤ 5,8·10⁻⁸ | ADR-020 Kontext; FG-02 9.9; E7b M1 |
| File Access als Gegenprobe (nur lesend), Golden-File-Abgleich je PSV-Version und Konfiguration | ADR-020 Entscheidung und Konsequenzen |
| Leser im Hauptpaket, olefile und matplotlib Hauptabhängigkeiten | ADR-023; LB 2026-11-03_auswerten-t1-leser-prozess |
| File Access = Herstellerschnittstelle (Verweis) | `polytecpfa` (Prüfstand: Dokumentation im Repo, kein Eintrag „volltext“; nur als Verweis genutzt) |
| NumPy (Verweis) | `harris2020numpy` (Prüfstand metadaten, nur Verweis) |
| olefile (Werkzeugverweis) | `olefile2023` (Prüfstand metadaten, nur Verweis, keine inhaltliche Aussage) |
| Compound File Binary (Spezifikation) | **BELEG FEHLT** (keine Quelle in `literatur.bib`), im Text markiert |

## 4.3.2 Aufbau und Dekodierung

| Aussage | Beleg |
|---|---|
| Datei 27 115 520 Byte, 282 Streams, 62 Storages, 135 Punkte, 12.10.2026 | W2 (Kopf, 1, 1.1); E7b (Kopf) |
| Tabelle Inhalte (17 Signale, 1600 Linien float32 verschränkt, 35 Punktmittel, 29 Banddatenstreams) | W2 1.1, 2.1–2.3 |
| little-endian, UTF-16LE mit Längenpräfix; keine Zeitdaten, keine gespeicherten FRF/Kohärenz | W2 1, 1.1 („Nicht enthalten“) |
| Rollen aus Formel; zwei Kanalanker; Abbruch bei Widerspruch; Einheiten nur nach Gegenprobe | W2 2.1 |
| Kennfeld +0x8C bitgleich mit Messpunktfeld, 135 von 135 | W2 2.2, 2.4 |
| Sicherheitsgrade (Tabelle) | Code `svd_lesen.py`, Dict `SICHERHEIT` (Zeilen 69–89); Fenster: `FENSTER_IN_DATEI_LESBAR = False`; Statusfelder und Feld +0x34 „offen“ ebd. |
| Satzfeld +0x34 offen (frühere Deutung als Blockdauer verworfen) | Code `SATZ_FELD_34` Kommentar; FG-02 2.3 |

## 4.3.3 Absicherung

| Aussage | Beleg |
|---|---|
| Ungleichungen, Jensen, Bandwerte ≤ 5,8·10⁻⁸ / 5,6·10⁻⁸, 35 Punktmittel ≤ 9,3·10⁻⁷, 52 % über 1 bei falscher Verschränkung | W2 2.2, 2.4 |
| Zahl der Prüfungen: 73 (6+7+4+1+17+35+3), nicht zu verwechseln mit der Plausibilitätsprüfung am Messrechner (6,28 s: 1 Warnung, 1 Hinweis, 7 nicht prüfbar, 36 ok) | W2 2.4 (nach Korrektur K-W2b); Test `test_svd_lesen.py:583` (Gutachten TH-4.3-G1 Nr. 6). |
| Unempfindlichkeit gegen Punktvertauschung; Punktzuordnung über Bandwerte, Kennfeld, Geometrie | W2 2.4 („Was welche Prüfung belegt“) |
| Achse stimmt exakt mit PSV-Export überein | FG-02 2.3, 9.9 (Abweichung 0) |
| Strikte Prüfung, Abbruch statt Raten; Startfrequenz 0 verlangt | Code `svd_lesen.py` (`SvdFormatFehler`, `FftEinstellungen`, `_FFT_RTOL`); Docstring `dekodiere_mittelung` |
| Achsenfehler: Feld @4 = Abtastfrequenz, Faktor 2,5, Δf 1,5625 → 0,625 Hz; Datum 2.11.; Folgerung für dimensionslose Größen | FG-02 2.3 („Frühere Fehldeutung“); E7b M2; ADR-020 Kontext |
| Entdeckung „im Vergleich mit File Access und PSV-Export“ | E7b M2 (XAxis, GetMidX, PSV-Statusleiste); FG-02 2.3 |
| Abgleich nach jedem Scan (R-024), bislang nur im Simulator getestet | `thesis/04_2_ansteuerung_warteschlange.tex` Abschnitt `sec:ansteuerung-achse`; Lastenheft R-024 |

## 4.3.4 Datenvertrag und Laden

| Aussage | Beleg |
|---|---|
| Adapter mit Protocol, importiert Leser nicht | Code `svd_adapter.py` (Modul-Docstring) |
| Achse k·Δf, k = 1…K; Formen (P, K); float64/complex128; nullbasierte Indizes; Index/Label getrennt; Koordinaten in m | FG-02 2.3, 2.5, 6.1; Code `daten.py` (`Punkte`, `Messdaten`) |
| Prüfung beim Aufbau (streng steigend, Formen, nichtnegativ) | Code `daten.py` Docstring `Messdaten` (Raises) |
| Herkunft: Pfad, SHA-256, Dateizeit; Zeitzone offen; Programmversion nicht lesbar | Code `daten.py` (`Herkunft`), `svd_lesen.py` (`SvdMessung`, Notes zu `FileVersion`), `svd_adapter.py` Docstring |
| Datei nur lesend, SHA-256 vor Lesen, Test | Code `laden.py` (`lade_svd`); W2 Kopf (Test `test_echte_datei_plausibel_und_unveraendert`) |
| Dateieinstellungen (Bandbreite, Linien, Δf, fs, Mittelung, Punkte, Referenzen); Referenzen = zweite Kanäle der Kreuzspektren; eigenes Objekt | Code `laden.py` (`Dateieinstellungen`, `referenzen_aus`) |
| Werte der Beispieldatei in der Parameterzeile (1000 Hz, 1600, 0,625 Hz, komplex 7, 135 Punkte, Ref1 N, Ref2 m/s²) | LB 2026-11-23_messrechner-com-trockenlauf (A1: „Beispieldatei (Kopie) lädt …“); FG-02 2.3 |
| Fehlerart `LadeFehler`, kein Ersatzwert | Code `laden.py` |
| Eigener Prozess, Teile ≤ 4 MiB, Pipe, abbrechbar; Prozesspool verworfen (983 ms) | LB 2026-11-03_auswerten-t1-leser-prozess (Ergebnis, Probleme) |
| Messrechner (Kopie der Beispieldatei): Lesen Median 0,141 s (0,138–0,143; n=3), `lese_job` 0,543 s, Spawn 0,276 s, Plausibilitätsprüfung 6,28 s (1 Warnung, 1 Hinweis, 7 nicht prüfbar, 36 ok), kein hängender Prozess, Reiterwechsel sofort | LB 2026-11-23_messrechner-com-trockenlauf (W1/W2) |
| „ca. 27 MB“ | Dateigröße aus W2 (27 115 520 Byte) |

## 4.3.5 Fenster und Mittelung

| Aussage | Beleg |
|---|---|
| Parameterzeile mindestens Bandbreite, Linien, Δf, Mittelung, Fenster | Lastenheft R-032 |
| Stream `Average`: vier int32, Beispiel [1, 2, 0, 7], Art komplex, Anzahl 7; striktes Layout, sonst „–“; drittes Feld offen | Code `svd_lesen.py` (`dekodiere_mittelung`, `MITTELUNG_TYPEN`); LB 2026-11-03_auswerten-t1-leser-prozess |
| Rücklesewerte Art 2, Anzahl 7; WindowFunction 0 = Rechteck: aus Polytec File Access an der Datei (nicht COM, nicht eigener Leser) | E7b M5 (`einstellungen_lesen`); Kommentar `svd_lesen.py` („File-Access-Werten vom 2026-11-02“, `FENSTER_IN_DATEI_LESBAR`); FG-V1 Abschnitt 3 (Enum `PTCAverageType`: Betrag 1, Komplex 2), Abschnitt 2 (`PTCWindowFunction`: Rechteck 0, Hanning 7) |
| Enum-Codes als Verweis | `polytecbem`, Themendateien `POLYPROPERTIESLib/PTCAverageType.md` und `PolyMathLib/PTCWindowFunction.md` (Auszug unter `analysen/polytec-chm-text/basic-engine-manual/`; Notiz `literatur/polytecbem.md`) (Herstellerdokumentation im Repo, CHM-Text unter `analysen/polytec-chm-text/basic-engine-manual/`; Prüfstand nicht „volltext“, nur Verweis) |
| Grad „plausibel“, weil eine Datei | Code `svd_lesen.py` Kommentar zu `fft.mittelung`; LB T1 „Offene Punkte“ |
| Fenster nicht lesbar (nicht in `SICHERHEIT`, Tabelle führt es als „nicht gelesen“), Parameterzeile „–“ | Code `FENSTER_IN_DATEI_LESBAR`; `laden.py` Docstring; Nachverfolgung R-032 |
| W_RBW = N Σw²/(Σw)²; bei unbekanntem Fenster W_RBW = 1,0 mit Status „Annahme (Fenster nicht aus der Datei lesbar)“ und Bandwert als Obergrenze „≤ …, Fenster unbekannt“ (Stand THESIS-FG08, ersetzt „Voreinstellung 1,0 als Annahme“) | FG-V1 1; FG-02 6.1 (`w_rbw`, [ANN M5]), 4 (P-11); FG-08 5.2, 5.3 (freigegeben 2026-12-24, F2); Code `annahmen_datei.py` (`_fenster`), `dateiangaben.py` (`STATUS_FENSTER_*`, `FENSTER_UNBEKANNT`), `baender.py` (`HINWEIS_OBERGRENZE`) |
| Dateiplan R/A/B | FG-V1 4 |
| Sollwerte Hanning: W_RBW 1,5 (Theory Manual Tab. 5.1 laut FG-V1 2, S. 5-7); Rauschboden 1,5 (1,76 dB) nachgerechnet von FG-V1 (Skript nur im Scratchpad, nicht im Repo; FG-V1 Anhang); Text kürzt die übrigen Sollwerte und verweist auf den Versuchsplan | FG-V1 2 |
| Abnahmekriterien Fenster/Mittelung | FG-V1 4 (letzter Absatz) |
| Mittelungstyp ohne Einfluss auf H1/H2/Kohärenz | FG-V1 3 (nach Theory Manual 6.4, S. 6-5). `polytec2015theory` Prüfstand volltext teilweise (LIT-TM 2026-12-17), Abschn. 6.4, S. 6-5: Wortlaut „For cross power signals complex averaging is used even if magnitude averaging mode is selected … The method of averaging has no influence on the signals H1/H2/Coherence.“; im Text `\cite[Abschn.~6.4, S.~6-5]{polytec2015theory}`. Die Begründung „weil Kreuzspektren immer komplex gemittelt werden“ ist im Zitat enthalten (erster Halbsatz). Einstufung: **gedeckt**. |
| Kohärenz Median 0,99988; < 0,9: 0,94 % (≈ 15 je Punkt, 135 bei 3×3); < 0,5: 0,31 % (≈ 5 je Punkt, 45 bei 3×3) | FG-V1 3 [D] (Beispieldatei) |
| Termin 9.11. ausgefallen; 23.11. Prüfdateien nicht gemessen | LB 2026-11-09_betreuertermin-daniel; LB 2026-11-23_messrechner-com-trockenlauf („Nicht durchgeführt: … Prüfdateien R/A/B“); `versuche/2026-11-09_pruefdateien-warteschlange/protokoll.md` (Kopf) |

## 4.3.6 Stand und Grenzen

| Aussage | Beleg |
|---|---|
| Leser am Messrechner gegen File Access geprüft, 2.11. | E7b; ADR-020 |
| Zoom-FFT ungeprüft | FG-02 2.3 „Randfall“; Code `FftEinstellungen` |
| Nur eine Datei, Kanalbelegung | W2 (Gegenstand); ADR-020 (Kontext) |
| Keine echte Messung bisher, A8 nur Simulator | Kapitelkarte (4.2, R-024: nur Simulator); LB 2026-11-23 (T4–T6 nicht durchgeführt) |
| R-022 teilweise; Vergleich mit PSV-Anzeige offen | `thesis/05_2_validierung_psv_rohfassung.tex` `sec:val-datenweg` (letzter Satz) |

## Nicht belegt / bewusst offen

- Quelle für die Spezifikation Compound File Binary (Literatur fehlt; olefile ist nur als Werkzeugverweis `olefile2023`, Prüfstand metadaten, belegt).
- Sollwerte zu Prüfdatei A und Hypothesen zu Kanalrecords und `Global` sind unbestätigt (nicht gemessen).
- Einordnung der Absätze zu Zeiten (23.11.) beruht auf einer Kopie der Beispieldatei, nicht auf einer neuen Messung.
- Querverweise (alle Labels existieren): `sec:auswertung-darstellung`, `sec:ausw-konventionen`, `sec:ausw-spektren`, `sec:ausw-zeichenschicht`, `eq:spektrum-skalierung` (04_4); `sec:ansteuerung-achse`, `sec:ansteuerung-warteschlange` (04_2); `sec:validierung-psv`, `sec:val-datenweg` (05_2).

## Vorschlag Verzeichnisse (nicht eingepflegt)

Symbole: $W_\mathrm{RBW}$ (Rauschbandbreiten-Faktor, 1), $f_k$ (Linienfrequenz, Hz), $\Delta f$ (Linienabstand, Hz), $K$ (Linienzahl), $P$ (Punktzahl), $N$ (Abtastwerte je Block), $w_n$ (Fenstergewicht). Abkürzungen: OLE, SHA-256, COM, MiB (falls nicht vorhanden).

## Änderungen Korrektur TH-4.3-K1

Befunde 1, 3, 6–12, 14–17 umgesetzt; Befund 2 (Theory Manual 6.4) war in K1 als `\belegfehlt` markiert; nach K3 ist die Aussage mit `polytec2015theory` zitiert (siehe unten). Befund 4 (olefile) `\belegfehlt` unverändert. Zeitdaten: kein Verweis auf 4.4 (kein Beleg, dass dort behandelt). 05_2: „H1 aus der Datei“ → „H1 aus Polytec File Access“.

## Änderungen Korrektur TH-4.3-K3 (Re-Gutachten G2)

- N1: Halbsatz „weil Kreuzspektren immer komplex gemittelt werden“ im Zitat belegt (Theory Manual Abschn. 6.4, S. 6-5); Einstufung „gedeckt“.
- N2: `polytec2015theory` Prüfstand volltext teilweise; `olefile2023` nur Werkzeugverweis, CFB-Spezifikation bleibt offen; Abweichung „R-022 nennt 72“ entfernt (Matrix nennt 73); Befund-2-Hinweis aus K1 angepasst.
- N3: Literaturliste im .tex-Header um `olefile2023` und `polytec2015theory` ergänzt.
- N4: Repo-Pfad `in_progress/literatur/polytecbem.md` im Fließtext gestrichen; `\cite{polytecbem}` bleibt.
- N5: „wie sie die Fachgrundlage FG-V1 wiedergibt“ gestrichen; nur das Theory Manual wird zitiert.
- N6: Aufzählung Plausibilitätsprüfung in zwei Teilsätze mit Zahlen nach Konvention (eins/einen/sieben ausgeschrieben, 36 in Ziffern).
- Restbefund (nicht Teil von N1–N6, nicht geändert): Zahlen eins bis zwölf in Ziffern an mehreren Stellen (u. a. Prüfgruppen „\num{6}, \num{7}, \num{4}, \num{1} … \num{3}“, Mittelungsanzahl „\num{7}“ in Text und Tabelle, „\num{5}“ je Punkt bei Kohärenz < 0,5, „\num{10}“ in Tabelle).


## Änderungen OPUS-D (2026-12-18)

Präsens, Zahlen eins bis zwölf im Fließtext ausgeschrieben, Einheiten über siunitx. Jensen-Prüfung als ≤-Bedingung (W2 2.4: AP/ABS² ≥ 1). Datum 23.11.2026 der Ladezeiten in den Fließtext übernommen (LB 2026-11-23 W1/W2). Details in `analyse_opus/OPUS-D_befunde.md`.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang F.3 bis F.6, I.2; Gl. `eq:w-rbw` ersetzt durch `eq:sv-wrbw` (Anhang D.1.3). Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 4.3.1 ist Vollfassung der Entscheidung ADR-020; Vergleichswerte und Bedeutung des Labels in 5.2.1.
- 4.3.3: Achsenfehler vollständig in 5.4.1.

## Nachtrag THESIS-FG08 (2026-12-28)

Abschnitt „Fenster“ (4.3.5) auf den Stand FG-08 gebracht; vorher: „W_RBW = 1,0 als Voreinstellung, Status Annahme; bei anderem Fenster ist die Annahme dann falsch“.

| Aussage | Beleg |
|---|---|
| Fensterquellen in der Reihenfolge Messprotokoll (`k<i>.fensterfunktion`, nur bei passender SHA-256 der Messdatei, Status „bestätigt (Messprotokoll)“), Beispieldatei (SHA-256, „bestätigt am 2026-11-02“), Angabe des Nutzers („Angabe des Nutzers“), sonst unbekannt | FG-08 5.2; Code `annahmen_datei.py` (`_fenster`, `lies_protokollangaben`), `dateiangaben.py` (`STATUS_FENSTER_PROTOKOLL`, `STATUS_FENSTER_NUTZER`) |
| Fensterangabe des Nutzers nur über Parameter `fenster_nutzer` der Python-Funktion `lade_svd`; Oberfläche und Export reichen sie nicht durch (Entscheid „nur dokumentieren“) | Code `laden.py` (`lade_svd`); Nutzerentscheid 2026-12-27 laut Auftrag THESIS-FG08 (Rückfrage MINOR 2 im Review REV-INT; Laborbuch-Eintrag dazu in diesem Stand nicht gesichtet) |
| Bandwert bei unbekanntem Fenster als obere Grenze (W ≥ 1 nach Cauchy-Schwarz, (Σw)² ≤ NΣw²); die PSD wird im Text nicht genannt (die Software gibt keine PSD aus, Korrektur GUT-FG08 Nr. 4) | FG-08 5.3 (F2); Code `baender.py` (`HINWEIS_OBERGRENZE`) |
| H1, γ², Punktmittel unabhängig vom Fenster; B und ζ bei unbekanntem oder nicht rechteckigem Fenster ggf. zu groß, nicht geprüft | FG-08 5.1 („Nicht betroffen / Betroffen“); Code `dateiangaben.py` (`HINWEIS_FENSTER_ZETA`) |
| Messprotokoll-Zuordnung nur mit synthetischen Protokollen im Test geprüft, keine echte Messdatei der Software | Test `test_aw_fg08_datei.py::test_rf_w4_protokoll_neben_der_messdatei`; FG-08 5.2 (Protokolle vom 2026-11-23 waren Trockenläufe ohne Messdatei) |
| Parameterzeile zeigt für das Fenster weiter „–“ (R-032 für die Parameterzeile nicht erfüllt) | `laden.py` Docstring (`FENSTER_IN_DATEI_LESBAR`) |

## Nachtrag THESIS-FG08-K (2026-12-28, Korrektur nach GUT-FG08)

- Nr. 3: „nicht vom Faktor W_RBW“ (FG-08 5.1); Warnung bei verschiedenen Fenstern von Antwort und Referenz (`HINWEIS_FENSTER_VERSCHIEDEN`, `dateiangaben.py`).
- Nr. 14/17: Satz zum Verfasserentscheid ersetzt durch die Grenze „Datei ohne eigenes Messprotokoll zeigt immer ‚≤ …, Fenster unbekannt‘“ (Beleg: Code `laden.py`); Statustext wörtlich „bestätigt am 2026-11-02“ (Code `STATUS_BESTAETIGT_2026_11_02`).
- Nr. 15: Begründung W_RBW ≥ 1 per Cauchy-Schwarz (FG-08 5.3). `\belegfehlt` zu W_RBW in 04_4 bleibt (nur für die Formel von W_RBW, Fachquelle Harris/Brandt steht aus); Stand THESIS-QUELLEN 2026-12-28: Theory Manual Gl. 3.17 und Tab. 5.1 sind gelesen (`polytec2015theory`, Prüfstand volltext teilweise), der Prüfstand „metadaten“ ist veraltet.
- Nr. 18: Tapered Hanning (`STATUS_FENSTER_PARAMETER`) und Exponential/Force (kein W, rms NaN): FG-08 5.1, Code `fenster_aus_code`, `baender.py`.

## Nachtrag THESIS-FG08-K2 (2026-12-28)

- R3: „außer der Beispieldatei“ (Beispieldatei trägt „bestätigt am 2026-11-02“, FG-08 5.2).

## Nachtrag THESIS-QUELLEN (2026-12-28)

- Prüfstand von `polytec2015theory` ist „volltext teilweise“ (LIT-TM, LIT-K23, LIT-FG08): Abschn. 6.4 (S. 6-5), Gl. 3.14 bis 3.17 und Tab. 5.1 (S. 3-7, 3-8, 5-7) gelesen; die Formel W = N Σw²/(Σw)² steht nicht im Theory Manual (eigene Herleitung, FG-08 5.1). Der Text dieses Abschnitts wurde in diesem Paket nicht geändert.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| OLE2-Container | microsoft2018compoundfiles, microsoft2024mscfb, olefile2023 |
| Fensterhinweis je Dateikanal | ADR-057 |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

4.3.6 (Stand) nach Anhang F, sec:app-geraet-daten; Rangfolge der Fensterquellen nach Anhang F, sec:app-geraet-fenster.
