# Belegliste zu Abschnitt 5.1 „Verifikation der Software“ (Rohfassung, KI-Entwurf, Paket TH-5.1, Stand 2026-12-17)

Text: `in_progress/thesis/05_1_verifikation_software.tex`. Pfade relativ zu `in_progress/`, wenn nicht anders angegeben. FG = `fachgrundlagen/`, LB = `laborbuch/`, ADR = `entscheidungen/`. Code und Tests unter `software/` (nur gelesen, nichts ausgeführt). Interne Quellen stehen nur hier, nicht als Zitat im Text. Alle Testzahlen sind Angaben laut Laborbuch, nicht neu ermittelt.

## 5.1.1 Teststrategie

| Aussage im Text | Beleg |
|---|---|
| Prüfkette ruff, ruff format, mypy --strict, pytest mit Abdeckung; Gate 90 % vom Verfasser festgelegt; Ausnahmen nur COM-Adapter und GUI mit Begründung | `KONVENTIONEN.md` „Standard-Prüfung“; LB 2026-10-21_projekt-setup (Entscheidung „Testabdeckung 90 %“) |
| Marker `hardware` und `gui`, Abwahl im Standardlauf, Offscreen, Qt-Systembibliotheken | `software/pyproject.toml` (`[tool.pytest.ini_options]`: `addopts`, `markers`) [Code] |
| Widget-Module aus der Abdeckung ausgenommen, Logik Qt-frei im Standardlauf, getrennte Messung | `software/pyproject.toml` (`[tool.coverage.run] omit` mit Kommentaren); `software/tests/gui/coverage_gui.toml` [Code] |
| GUI-Tests mit matplotlib-Standardwerten (`rcdefaults`) | `software/tests/gui/conftest.py`; `KONVENTIONEN.md` „Verifikation“ (Nutzerentscheidung 2026-11-20) [Code] |
| Testverzeichnisse nach Schichten | `software/tests/` Verzeichnisliste [Code] |
| Kein Test mit Marker `hardware` | Suche `pytest.mark.hardware` in `software/tests/`: keine Treffer [Code, eigene Suche, nur Lesen] |
| Toleranzen explizit mit Begründung; Zufall nur mit Seed | `KONVENTIONEN.md` „Verifikation“, „Code“ |
| Importrichtung per Syntaxbaum erzwungen; pywin32 nur in zwei Modulen | `software/tests/test_importrichtung.py` (Kopfdocstring) [Code]; ADR-049 (Zusatzerlaubnis für `zusammenbau`) |
| Jede Auswertefunktion gegen analytischen Referenzfall | `KONVENTIONEN.md` „Verifikation“ |
| Simulator auf Ebene der Geräteschnittstelle im Paket, COM-Fake nur in Tests, Alternative „COM-Objektmodell nachbauen“ verworfen (Aufwand) | ADR-009 |
| Inhalt des Fakes (Zustände, ScanEx, Stop, Validator, Settings, COM-Ausnahmen, hängende Aufrufe) | `software/tests/geraet_com/fake_psv_com.py` (Kopfdocstring) [Code] |
| Erfundene Gerätewerte nur als Platzhalter | `KONVENTIONEN.md` „Verifikation“ (Nutzerentscheidung 2026-11-14) |
| Fake bildet `CDispatch.__call__` nicht ab | LB 2026-11-02_k-achse-frequenzachse, Offene Punkte |
| Simulator erzeugt keine `.svd`, „Achse nicht prüfbar“; Abweichungsfall nur im Simulator getestet | LB 2026-12-17_a8-r024-achsenabgleich (Ergebnis, Offene Punkte) |

## 5.1.2 Referenzfälle

| Aussage | Beleg |
|---|---|
| Fachgrundlagen mit Abschnitt „Referenzfälle“, Zuordnung zu Testmodulen (Tabelle) | FG-02 Abschnitt 9; FG-03 Abschnitt 9; FG-05 Abschnitt 5 (Tabelle RF-M, RF-K); FG-06 Abschnitt 5; Kopfdocstrings `software/tests/auswertung/test_aw_rf_*.py`, `test_aw_lokal_ks.py`, `test_aw_zeitdaten_massenlinie.py` (RF-Z1..Z4, RM1..RM6 nur laut Docstring; FG-07 nicht gelesen) [Code] |
| Arten von Sollwerten (exakt, Algorithmus-Sollwert, physikalische Wahrheit) und Toleranzen | FG-02 Abschnitt 9 (Einleitung, 9.4 „Gegen die physikalische Wahrheit gilt …“) |
| RF-U5: Formelwert 0,04714, ±10 %, Seed 20261029, beobachtet +3 % | FG-02 9.3 |
| Tabelle ausgewählter Fälle: RF-S1, S2, B1 | FG-02 9.1 |
| RF-H2 | FG-02 9.2 |
| RF-P1, P3, M1, M3 | FG-02 9.4 (P1: 100,000298644; 2,000591366; 0,010002927; P3: ζ 0,006582400, `aufloesungsbegrenzt`; M1: eine Spitze, B 3,0375 = +52 %; M3: 6,28 Hz < 3·2,13 = 6,40 Hz) |
| RF-F1 | FG-03 9.1 (Tabelle: ζ = 0,005 ohne Kennzeichen bei exakter Modellform, Rauschen erst RF-F2; Gültigkeit 3.6); Spitzenverfahren RF-P3: ζ = 0,0066 mit Kennzeichen (FG-02 9.4) |
| RF-V1 | FG-03 9.2 |
| RF-M5 (hermitesch gegen transponiert) | FG-05 Abschnitt 5 (Tabelle) und 3.2 Eigenschaft 5 |
| RF-L1 | FG-06 Abschnitt 5 |
| Synthetische Raster Δf = 1,5625 Hz, n_FFT = 1600 aus früherer Fehldeutung; Sollwerte bleiben gültig; korrekt 0,625 Hz | FG-02 9 (Einleitung), 2.3; FG-03 9.1; LB 2026-11-02_k-achse-frequenzachse |
| Zirkelschluss über Satzfeld, Achse in W2 nur „plausibel“ belegt, in zwei Stufen übernommen | LB 2026-11-02_k-achse-frequenzachse (Vorgehen 1, Probleme) |
| Frequenzachse seither gegen Achsdaten der Datei oder Golden File geprüft | `KONVENTIONEN.md` „Polytec-Konventionen“ |
| Golden-File-Test existiert (nur Verweis; Bewertung in 5.2) | `software/tests/auswertung/test_aw_golden_datei.py` (Kopfdocstring); FG-02 9.9 [Code] |

## 5.1.3 Testläufe (Tabelle `tab:verif-laeufe`)

Jede Zeile ist ein eigener Stand; die Zahlen sind nicht gemischt.

| Zeile | Beleg |
|---|---|
| U2, 26.10.2026: 831 Tests, 97,46 % (Re-Review RR-U2b; der frühere Stand RR-U2 nannte 808/97,44 %) | LB 2026-10-26_u2-ablauf-simulator, Verifikation und Zeile „Re-Review RR-U2b“ |
| K-ACHSE, 02.11.2026: 1495, 98,48 % | LB 2026-11-02_k-achse-frequenzachse, Verifikation („Orchestrator selbst“) |
| BW-9, 26.11.2026: 3115, 98,35 %, GUI 667 | LB 2026-11-26_bandbreite-psv-stufen („Vom Reviewer selbst ausgeführt“) |
| A4, 10.12.2026: 4430, 95,46 %, GUI 777 | LB 2026-12-10_A4-fehler-ueberspringen („Orchestrator“) |
| A8, 17.12.2026: 5082, 1 übersprungen, Coverage ≥ 90 %, GUI 900 | LB 2026-12-17_a8-r024-achsenabgleich („Angaben aus den Umsetzungsberichten“) |
| Übersprungener Test: Ordnerrechte als root | LB 2026-12-11_a6-2-benachrichtigung-gui (1 übersprungen) |
| 88,3 % Abdeckung ohne `tests/gui`, Gate formal nicht erreicht, libEGL fehlt; Paket M4 heißt „Einstellungen anwenden im Ablauf und Skript“, 88,3 % steht in beiden Einträgen | LB 2026-12-04_R090-M0-M3-umsetzung (Z. 30); 2026-12-08_R090-M4-umsetzung (Z. 27, 39) |
| 93,43 % (über Gate), nach letzten Korrekturen nur gezielte Nachprüfung, Gesamtlauf fehlt | LB 2026-12-16_b1-ansicht6-vergleich |
| 97,21 % (M9, „Angabe laut Auftrag, nicht neu ausgeführt“) gegenüber 95,43 % (M10, Standardlauf) bei 4191 Tests, Ursache nicht geprüft; A4 am selben Tag 4430/95,46 %: Erklärung durch unterschiedliche Stände nicht belegt, daher als weitere ungeklärte Differenz genannt | LB 2026-12-10_R092-M9-probe-anregung; 2026-12-10_R092-M10-probe-button |
| Zwischenstand 98,03 % nicht nachvollziehbar, Reviewer 98,32 %/98,35 % | LB 2026-11-26_bandbreite-psv-stufen |

## 5.1.4 Mutationsproben

| Aussage | Beleg |
|---|---|
| Drehrichtung (R statt Rᵀ, D statt Dᵀ) erkannt | LB 2026-10-30_w5-auswertung-stufe2, Verifikation |
| 12 von 15 Mutanten erkannt (Angabe des Reviews) | LB 2026-12-10_R090-M4b-umsetzung (Vorgehen 6) |
| M8: 14 von 14, danach weitere, nicht als Datei abgelegt (Angabe laut Auftrag) | LB 2026-12-11_R092-M8-generator-sicherheit, Verifikation |
| M9: Mutante „Probe-Stopp in `_aufraeumen`“ nicht erkannt, Begründung Defense in Depth, Test danach nicht belegt | LB 2026-12-10_R092-M9-probe-anregung |
| A8-1: 12 Mutationen, jede mit rotem Test; toter Zweig entfernt | LB 2026-12-17_a8-r024-achsenabgleich; ADR-049 (Mutationsprobe „Direktimport“) |
| Kein Werkzeug, kein Gesamtanteil | Einträge nennen keines; Aussage als Nicht-Beleg, vom Verfasser zu bestätigen |

## 5.1.5 Prüfung gegen das Gerät

| Aussage | Beleg |
|---|---|
| 23.11.2026, Version 0.2.0, PSV 10.4, kein echtes Messen; T1 318 Zugriffe; Test 1, 2, 3, 7 bestanden; Pausenpunkt | LB 2026-11-23_messrechner-com-trockenlauf (Ergebnis, Verifikation: „von Jakob am Gerät bestätigt“) |
| T2 Befund: 5600 Hz still nicht übernommen (5000 Hz zurückgelesen), 4000 Hz „Ungültiger Wert“; im Lauf 6250 Hz/Mittelung 5 blieb „Bis“ bei 5 kHz (nicht bei 4000 Hz) | ebd. (Zeile T2) |
| Folge: Bandbreite nur als PSV-Stufe, Von/Bis mitgesetzt und zurückgelesen, Abweichung = Fehler | `KONVENTIONEN.md` „Hardware“; ADR-031; Nachverfolgung R-011 („am Gerät bestätigt, 03.12.“) |
| 03.12.2026, Version 0.3.0: Stufenliste, 5600 Hz abgelehnt, 4000 Hz Von 0/Bis 4000, Sperren SK8–SK13, SK20 Messen gesperrt; keine echte Messung | LB 2026-12-03_messrechner-skript-bandbreite |
| Animation M7 „UI-38 nicht bestanden“ | LB 2026-11-23_messrechner-com-trockenlauf |
| Nicht bestätigt: Messen (R-010), Nachweis-.set (R-020), Einheit `SampleResolution`, Achsenabgleich am Gerät | Nachverfolgung R-010, R-020; LB 2026-12-17_a8-r024-achsenabgleich (Offene Punkte; ADR-050) |
| Integrationsfehler F1 (Gerätestand nach .set-Laden), Einzeltests grün | LB 2026-12-10_A3-integration (Zeile „F1“) |

## 5.1.6 Rückverfolgung und Grenzen

| Aussage | Beleg |
|---|---|
| Matrix mit Umsetzung, Test, Nachweis, Stand; Stufen offen … dokumentiert | `anforderungen/nachverfolgung.md` (Kopf und Spalten) |
| Beispiele R-016/R-017 „getestet (Simulator)“; R-003a „am Gerät bestätigt“; R-023 | Nachverfolgung, jeweilige Zeile |
| Prüfskripte im Anhang der Fachgrundlagen als Quelle der Sollwerte | FG-02 „Anhang: Prüfskript“; FG-03 „Anhang: Prüfskripte“; Kopfdocstring `test_aw_rf_spitzen.py` |
| „Eine unabhängige Zweitimplementierung liegt nicht vor“ | Nicht-Beleg (Abwesenheit in den Unterlagen); vom Verfasser zu bestätigen |

## Hinweise zur Tabelle `tab:verif-module`

- RF-Kürzel sind nur mit Fachgrundlage eindeutig: G1–G4 (FG-02) vs. G1–G5 (FG-03), M1–M4 (FG-02) vs. M1–M10 (FG-05), K1–K4 (FG-02) vs. K1–K8 (FG-05). Die Spalte „FG“ der Tabelle nennt die Zuordnung. FG-04 (RF-3D, RF-W) und FG-07 (RF-Z, RM) nur nach Testdocstring bzw. Dateisuche, nicht inhaltlich gelesen.
- Der Docstring von `test_aw_rf_b5` nennt V1–V5; FG-03 und die Tabelle führen V1–V7. Der Docstring ist veraltet (nicht geändert).

## Lücken und offene Punkte

0. **V&V-Definition (Abschnittseinleitung):** Quelle noch zu belegen (Norm oder Lehrbuch); im Text als `\belegfehlt` markiert.

1. **`\belegfehlt` im Text:** quantitative Übersicht der Anforderungen je Stand (Nachverfolgung nicht ausgezählt).
2. **Zu bestätigen durch den Verfasser:** (a) kein Mutationswerkzeug im Einsatz; (b) keine unabhängige Zweitimplementierung der Sollwerte; (c) ob nach der M9-Mutante ein Test ergänzt wurde.
3. **Nicht gelesen:** FG-07 (nur über Testdocstring), FG-V1, Testinhalte im Einzelnen; kein Test ausgeführt, keine Abdeckung selbst gemessen.
4. **Zahlenmischung vermieden:** Die Tabelle führt je Zeile Datum, Eintrag und Quelle; die Abdeckungsabweichungen (88,3 %, 93,43 %, 97,21/95,43 %) stehen im Text als dokumentierte Befunde. Der letzte Stand der Tabelle (A8) nennt die Abdeckung nur als „≥ 90 %“; ein neuerer Gesamtlauf ist im Laborbuch nicht protokolliert.
5. **Querverweise:** `sec:validierung-psv` und `sec:auswertung-darstellung` existieren in 05_2 bzw. 04_4; `\xrefoffen` für Architekturkapitel (3.5/4.2) und 5.4 sind offen.
6. **Vorschlag Verzeichnisse:** Abkürzungen für das Abkürzungsverzeichnis: MAC (Modal Assurance Criterion, bereits aus 4.4), PSV (bereits), COM (nach Konvention „Component Object Model“), RF-… (Referenzfall) als Kurzbezeichner nur im Text, nicht als Eintrag. Kein Symbol neu eingeführt, außer $B$ (−3-dB-Breite, FG-02 3.9), $\Delta f$, $\gamma^2$, $\zeta$ (alle bereits in 4.4).

## Nachtrag TH-KORR-2 (2026-12-22): Tabelle `tab:verif-laeufe`, Zeilen A5-3
- A5-3, voller Lauf (21.12.2026): 5232 bestanden, 1 übersprungen, Abdeckung 93,26 %; liegt vor NACHB-1 (LB 2026-12-21_a5-3-anregung-im-messweg, „Verifikation“).
- A5-3, Teilläufe (22.12.2026, in Abschnitten ohne GUI-Marker, wegen zweier Container-Neustarts): Abdeckung 93 %; vier Darstellungstests rot (`tests/darstellung/test_dar_layout.py::test_ansicht3_layout_kriterien`, vier Parametrisierungen; Testname bewusst nicht im Text). Schlagen auch auf dem Stand 719bbe2 fehl. Ursache geklärt (Analyse DAR-ROT-1, Fix DAR-ROT-2, 22.12.2026): `MATPLOTLIBRC=/etc/matplotlib` mit `text.hinting: no_hinting` verschiebt die Achsenhöhe (2,76 px gegen Soll ≤ 1,39 px), Test rief das Layout außerhalb von `rc_context(stil.rc())` auf; Fix nur in `test_dar_layout.py`, Toleranz unverändert, 33 Tests im Kurzlauf grün (mit und ohne MATPLOTLIBRC); voller Lauf nach dem Fix nicht wiederholt. Warum es am 21.12. noch grün war: nicht belegt, im Text nicht genannt.
- Tabelle hat sieben Zeilen (U2, K-ACHSE, BW-9, A4, A8, A5-3 voll, A5-3 Teil); je ein übersprungener Test in A8 und A5-3 (voll).

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang G.1 bis G.4. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 5.1.1 ist Vollfassung der Teststrategie.
- 5.1.2: Achsenfehler in 5.4.1. 5.1.5: Ergebnisse der Termine in 5.3, Bandbreitenbefund in 5.4.2; die Regel zur Bestätigung von Hardwaretests bleibt.
- 5.1.7: Grenzen nur noch als Verweis auf 5.1.1, 5.1.3, 5.1.4 (Labels `sec:verif-simulator`, `sec:verif-laeufe`, `sec:verif-mutation`).

## Nachtrag TH-ZAHL-1 (2026-12-23): Standardlauf nach dem Testfix
- Neue Zeile in `tab:verif-laeufe` (Anhang G) und Absatz 5.1.3: Standardlauf vom 23.12.2026, Abschnitte Ablauf/Skript/Sitzung/Gerät/Integration 1272, übrige Bereiche 1861 (ein übersprungener Test: Ordnerrechte als root), Auswertung 578, Darstellung 982, Oberfläche 551; Summe 5244 bestanden, 1 übersprungen, Abdeckung 93,29 %. Quelle: Lauf des Orchestrators vom 23.12.2026, Eintrag in `TODO.md` („Voller Standardlauf nach dem Testfix (23.12., in Abschnitten)“). Die Oberfläche-Spalte nennt die 551 Tests des Abschnitts Oberfläche.
- Die Abschnitte sind nicht als ein Lauf gefahren; ein Container-Neustart hat Abschnitte unterbrochen, unterbrochene Abschnitte sind vollständig wiederholt worden.
- Darstellungstests: alle vier früher fehlschlagenden Fälle bestehen (Ursache und Fix: LB 2026-12-22_darstellungstests-ursache).
- Die Zeilen 21.12. und 22.12. bleiben als historische Läufe stehen. Tabelle hat acht Zeilen (Absatz 5.1.3: „acht dieser Stände“).
- Gerätestand nicht geändert. Die Testzahlen belegen nur die Software gegen Simulator, Attrappen und Referenzfälle.
- Nicht geprüft: Der Lauf wurde nicht in einem Stück wiederholt; die Zahl stammt aus dem Lauf des Orchestrators und ist im Laborbuch noch nicht als Eintrag protokolliert (Laborbuch-Eintrag für 23.12. fehlt).
- Korrektur Orchestrator (23.12.): Spalte „Oberfläche“ der Tabelle bedeutet den Lauf der Tests mit Oberflächen-Marker (rund 900, nicht ausgeführt, bekannte Einschränkung libEGL/Cloud); die 551 sind die Tests im Verzeichnis `tests/gui` ohne Marker und stehen im Standardlauf. Zelle daher „--“.

## Nachtrag THESIS-FG08 (2026-12-28): Teststand 25.12.2026

- Absatz 5.1.3: Lauf vom 25.12.2026 ergänzt (5495 bestanden, 1 übersprungen wegen root-Rechten, 935 GUI-markierte Tests abgewählt, ruff/mypy sauber, Abdeckung nicht neu gemessen). Beleg: LB 2026-12-25_gesamtreview-software „Verifikation“. Die 5244 vom 23.12. bleiben als Zeile der Reihe stehen.
- Anzahl der Tabellenzeilen in `tab:verif-laeufe`: neun.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Verifikation und Validierung | ecss2023glossary |
| Testzahlen und Version | Makros in SETTINGS, füllt der Schlusslauf |
| Anforderungen je Stand: 2 am Gerät bestätigt (R-003a, R-003b); 6 teilweise am Gerät oder gegen PSV (R-001, 010, 011, 022, 030, 080); 1 am Gerät nicht bestanden (R-071); 37 umgesetzt, nur ohne Gerät geprüft; 3 teilweise umgesetzt (R-054, 056, 057); 6 nicht umgesetzt (R-003c, 072, 077, 078, 082, 083); Summe 55 | anforderungen/nachverfolgung.md, von Hand ausgezählt; Regel: jede Anforderung einmal, beim höchsten Stand; R-074, R-079 und R-092 nach Stand 0.4.0 |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Neue Zählregel für Tabelle tab:verif-stand (ersetzt die Zahlen aus FINAL-TH-3): Die Stufe „im Trockenlauf am Gerät oder durch Vergleich mit PSV belegt“ ist von „am Gerät bestätigt“ getrennt; dieser Stand bleibt den vom Verfasser bestätigten Tests vorbehalten.

| Stand | Anzahl | Beleg |
|---|---|---|
| am Gerät bestätigt | 2 (R-003a, R-003b) | nachverfolgung.md |
| Trockenlauf oder Vergleich mit PSV | 12 (R-001, 010, 011, 017, 020, 022, 023, 030, 050, 051, 053, 080) | Laborbuch 23.11. (Test 1) und 3.12.2026 (SK14, SK15, SK17); Trockenlaufprotokoll 23.11.2026; Vergleich mit PSV in 5.2 |
| am Gerät geprüft, nicht bestanden | 1 (R-071) | Laborbuch 23.11.2026 |
| umgesetzt, nur ohne Gerät geprüft | 30 | nachverfolgung.md |
| teilweise umgesetzt | 4 (R-032, 054, 056, 057) | nachverfolgung.md |
| nicht umgesetzt | 6 (R-003c, 072, 077, 078, 082, 083) | nachverfolgung.md |

Summe 55. Werkzeugliste, Ausnahmen, Marker und synthetische Raster nach Anhang G verschoben.
