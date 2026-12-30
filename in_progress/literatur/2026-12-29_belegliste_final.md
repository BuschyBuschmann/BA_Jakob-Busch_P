# Belegliste FINAL-LIT (2026-12-29)

Zuordnung der offenen `\belegfehlt`-Stellen zu gelesenen Quellen. Zeilen nach dem Stand der Kapiteldateien vom 29.12.2026 (`02` = `thesis/02_stand_der_technik.tex` usw., `D`/`E`/`F` = Anhänge unter `thesis/projekt/APPENDIX/`). Die Marker in Anhang D und E wurden während dieses Pakets bereits in einem anderen Paket ersetzt; ihre Zeilen beziehen sich auf den vorherigen Stand.

**Ergebnisstufen:** **belegt** = Marker kann mit der Fundstelle entfallen · **teilweise** = nur der genannte Teil ist gedeckt, der Rest bleibt offen · **offen** = kein lesbarer Beleg.
**Quellenart:** [N] Norm · [B] laut Katalog oder Zeitschrift begutachtet · [K] Konferenz ohne bestätigte Begutachtung · [H] Hochschulschrift · [T] technische Doku/Laborbericht · [P] Polytec · [G] graue Literatur.

## 1. Messprinzip, LDV, Gerät

| Stelle | Stufe | Beleg mit Fundstelle | Sinngemäß belegt |
|---|---|---|---|
| 02:77 | teilweise | `zettel2023ldvdic`, S. 1 [B] | LDV ist ein berührungsloses Verfahren nach Stand der Technik und misst die Geschwindigkeit an einem Punkt bis in hohe Frequenzen. Scannende LDV liefert das Geschwindigkeitsfeld als Folge von Einzelmessungen. 3D-LDV erfasst alle drei Raumkomponenten, 1D nur die Komponente in Strahlrichtung. Die Messzeit wächst linear mit der Punktzahl. |
| 02:77 | teilweise | `schmid2026ldv`, S. 2 [B] | LDV ist unter den berührungslosen Verfahren am weitesten verbreitet, mit hoher Ortsauflösung und ohne Massenbeladung (dort im Zusammenhang mit der Messung von Strukturintensität). |
| 02:77 | teilweise | `winter2019a400m`, S. 8121 f. [B] | Einsatzbeispiel Luftfahrt: automatisiertes Einpunkt-LDV-System an einem A400M-Rumpf, 17514 Punkte. |
| 02:82 | belegt | `polytec2023qtec3d`, S. 2-1, 2-6, 3-2, 3-4 [P] | Lieferumfang: ein Scankopf PSV-I-680 mit Kamera und Geometrie-Scaneinheit, zwei PSV-I-690, Frontend PSV-F-600-3D-H, Anschlussbox PSV-E-600. Messlaser 1549,7 ± 0,2 nm, Klasse 1, unter 10 mW; sichtbarer Pilotlaser 520 ± 10 nm, Klasse 2, unter 1 mW. Das Frontend hat acht Referenzeingänge (S. 2-6). |
| 03_1:51 | belegt | `polytec2023qtec3d`, S. 3-2 [P] | Messlaser 1549,7 nm; **Trägerfrequenz 40 MHz**. |
| 03_1:56 | teilweise | `polytec2023qtec3d`, S. 3-2; `polytec2023psvaufbau`, Folie 12 [P/G] | Das Gerät arbeitet mit einer Trägerfrequenz (40 MHz) und einem „Mehrkanalinterferometer“ (QTec). Dass die Demodulation VDD nach Theory Manual Abschn. 12 ist, steht dort **nicht**. Marker behalten oder Satz auf „das Theory Manual beschreibt“ begrenzen. |
| 03_1:57 | teilweise | `polytec2015theory`, Gl. 12.1 bis 12.5, S. 12-1 f. [P] | Jetzt gelesen: I = A cos Δφ, Q = A sin Δφ, Q/I = tan Δφ, Δφ = atan(Q/I), Δφ = (4π/λ)Δx. Δf = 2v/λ folgt daraus durch Ableitung (eigener Schritt; als Formel auch `polytec2023physgrundlagen`, Folie 21). |
| 03_1:57 | teilweise | `kohlenberg2026helmholtz`, S. 64 [H] | Heterodyn-LDV: Laserstrahl mit Trägersignal; Reflexion am schwingenden Objekt verschiebt die Frequenz proportional zur Geschwindigkeit; Frequenz- und Phasenmodulation des Trägers; getrennte Dekoder für Geschwindigkeit und Weg. Keine Herleitung. |
| 03_1:107 | teilweise | `polytec2022psvhandbuch`, S. 3-15, 5-45 bis 5-48 [P] | Schräger Einfall erzeugt einen Winkelfehler; der automatische 3D-Abgleich fügt Punkte hinzu, bis die Soll-Genauigkeit (Winkel) an allen Köpfen erreicht ist, und zeigt die Positionsgenauigkeit an. |
| 03_1:107 | teilweise | `polytec2023abgleich`, Folie 22 [G] | Der Winkelfehler ist meist der wichtigste Indikator; Faustregel: 0,1 mrad entspricht 0,1 mm auf 1 m. |
| 03_1:107 | **offen** | – | Unsicherheit der Vektorzerlegung in Zahlen: nicht frei beschaffbar (`rothberg2012framework`, `rohe2020alignment`). |

## 2. Signalverarbeitung

| Stelle | Stufe | Beleg mit Fundstelle | Sinngemäß belegt |
|---|---|---|---|
| 03_2:95 | teilweise | `polytec2015theory`, Gl. 3.7 bis 3.9, S. 3-5; Gl. 3.12 und 3.13, S. 3-6 [P] | H1 = CP_RV/AP_RR, H2 = AP_VV/CP_VR, Kohärenz = H1/H2. Rauschmodell: H1 = H(1 − N_R²/AP_RR) (Gl. 3.10), H2 = H(1 + N_V²/AP_VV) (Gl. 3.11), jeweils für kleine Rauschanteile. Kohärenz 0,99 entspricht einer Summe der relativen Rauschleistungen von rund 0,01. |
| 03_2:95 | teilweise | `rohe2026sdynpy`, Modal Tutorial 05a [T] | H1 setzt rauschfreien Eingang voraus und minimiert den Ausgangsfehler, H2 umgekehrt; H1 unterschätzt Resonanzspitzen; Kohärenz zwischen 0 und 1. |
| 03_2:95 | teilweise | `ecss2008modalsurvey`, 3.2.4, S. 10 [N]; `volkmar2025ama`, Gl. 4.2, S. 54 [H] | Definition der Kohärenz; Wert 1 bei rauschfreiem linearem Zusammenhang. Die Lehrbuchherleitung (Bendat und Piersol; Brandt) bleibt ungelesen. |
| 04_4:151, D:87 | teilweise | `librosa2026`, `window_bandwidth` [T] | Äquivalente Rauschbandbreite = N·Σw²/(Σw)², dort auf Harris 1978, Gl. 11 zurückgeführt. Identisch mit der Thesis-Formel. Nur Sekundärbeleg: `harris1978windows` nicht als gelesen zitieren. |
| D:32 | belegt | `polytec2015theory`, Gl. 3.2 bis 3.9, S. 3-4 f. [P] | CP_RV = R*·V, FRF, H1, H2, Kohärenz stimmen mit den Definitionen der Thesis überein. Der neue Text in Anhang D ist durch meine Lesung gedeckt. |
| D:87 | offen | – | „Max. amplitude error“ in Tab. 5.1 wird im Theory Manual nicht weiter definiert. Die eigene Rechnung mit δ = 0,5 passt zu den Werten und bleibt als eigene Herleitung zu kennzeichnen. |
| D:128 | teilweise | `fragniere2015lpm`, Gl. 6, S. 3 [K]; `deul2026ovt`, Gl. 8.2, S. 38 [H] | ε[\|H1\|] = √(1−γ²)/(\|γ\|√(2n)). Fragnière und Wartmann: mit zusätzlichem Vorfaktor C_ε für Blocküberlappung und σ(\|G\|) = ε\|G\| (Gl. 9). Deul nennt Bendat als Herkunft und warnt: nicht für Gleitsinus. |
| D:128 | offen | – | Phasenfehler und Zufallsfehler der Kohärenz: kein gelesener Beleg. |

## 3. Betriebsschwingform, Dämpfung, Modenfit, MAC

| Stelle | Stufe | Beleg mit Fundstelle | Sinngemäß belegt |
|---|---|---|---|
| 03_3:34 | teilweise | `winter2019a400m`, Abschn. 4.1, S. 8122 [B] | Betriebsschwingformen dienen der Analyse der Strukturantwort im Betrieb oder unter betriebsähnlicher Anregung. |
| 03_3:34 | teilweise | `siemensods` [G]; `polytec2023psvaufbau`, Folie 5 [G] | Darstellung des Schwingungsmusters mit Amplitude und Phase gegenüber einer festen Phasenreferenz. Zur Abgrenzung von der Eigenform: `ecss2008modalsurvey`, 3.2.34 [N] (Form bei der zugehörigen Eigenfrequenz). Eine Lehrbuchdefinition fehlt weiterhin. |
| 03_3:78 | belegt | `ecss2008modalsurvey`, Anhang B.3.1.1, S. 68 f. (informativ) [N] | ζ = (ω2 − ω1)/(2ω_r) aus den Halbwertsfrequenzen; brauchbar bei gut getrennten Moden und weder extrem kleiner noch sehr großer Dämpfung. Ergänzend `deul2026ovt`, S. 7 f. (1/√2 des Maximums). |
| 04_4:165 | belegt | `ecss2008modalsurvey`, B.3.2.1, S. 69 f. (informativ) [N] | LSFD: globaler, iterativ gelöster Kleinste-Quadrate-Fit eines Modalmodells an die FRF, Restglieder für Moden außerhalb des Bandes, Abhängigkeit von Startwerten. |
| 04_4:165 | belegt | `volkmar2025ama`, Gl. 2.21 bis 2.23, S. 8 und S. 28 [H]; `rohe2026sdynpy`, Modal Tutorial 06 [T] | Modalmodell mit unterem und oberem Restglied; üblicher Zweischritt: erst Pole, dann Formen. Die konkrete Umsetzung der Thesis bleibt eigene Herleitung. |
| 04_4:278 | teilweise | `rohe2026sdynpy`, `sdynpy_correlation.py`, Z. 32 bis 40 [T]; `siemensmac` [G] | Die MAC-Berechnung verwendet das konjugierte Skalarprodukt (hermitesche Form). Siemens: normiertes Skalarprodukt komplexer Modalvektoren, unabhängig von der Skalierung. Zusammen mit `polytec2022psvhandbuch`, S. 9-38 ist die Form gedeckt. |
| 04_4:278 | Hinweis | `ecss2008modalsurvey`, S. 15; `volkmar2025ama`, Gl. 2.36, S. 16 | **Nicht als Beleg der hermiteschen Form zitieren:** beide geben die transponierte Form an. Brauchbar für „Maß der Übereinstimmung zweier Formen“. MPC: `volkmar2025ama`, Gl. 2.32, S. 15. |
| 04_4:278 | **offen** | – | Zufallsniveau 1/N: keine Quelle gefunden. Als eigene Herleitung mit numerischer Prüfung kennzeichnen. |
| 04_4:215 | belegt | `pharr2023pbrt`, Abschn. 3.3.2, Gl. 3.2 (mit Kreuzprodukt, Gl. 3.3) [Fachbuch, online] | Gram-Schmidt: v − (v·ŵ)ŵ ist senkrecht zu ŵ; das Kreuzprodukt zweier senkrechter Einheitsvektoren ist ein Einheitsvektor und ergänzt das System. Das ist die Konstruktion der Thesis bis auf die Normierung. Die Schwelle 0,1 und die Ersatzachse bleiben eigene Festlegungen. |
| 04_4:364 | belegt | `rohe2026sdynpy`, Modal Tutorial 02 (Vergleich der FRF für Weg, Geschwindigkeit, Beschleunigung) [T] | Bei x = X·e^{iωt} ist die Geschwindigkeit iωX und die Beschleunigung −ω²X; also Weg = Schnelle/(iω). |

## 4. Zulassung, Normen, Automatisierung, V&V

| Stelle | Stufe | Beleg mit Fundstelle | Sinngemäß belegt |
|---|---|---|---|
| 02:64 | belegt | `volkmar2025ama`, S. 1 [H] | Der gesamte Flugbereich muss nachweislich flatterfrei sein. Vor dem Erstflug wird das numerische Strukturmodell validiert; der GVT liefert das experimentelle Modalmodell für den Abgleich des FE-Modells; darauf beruhen die Flatterrechnungen, die der Flugschwingungsversuch bestätigt. |
| 02:64 | belegt | `tang2024flutter`, S. 1 [B]; `soal2024flutter`, S. 2 [B]; `boeswald2011solar`, S. 5 [K] | Aeroelastische Stabilität ist wichtiger Teil von Entwurf und Zulassung; Modellabgleich mit GVT vor der Analyse; Flatterüberwachung ist entscheidend für die Zulassung; Definition und Zweck des GVT. |
| 02:64 | offen | `faa2024ac25629` (nur metadaten) | Eine Luftfahrtvorschrift, die den GVT verlangt, ist nicht gelesen. Keine inhaltliche Aussage möglich. |
| 02:65 | teilweise | `nasa2014hdbk7008`, `nasa2001hdbk7005` (nur metadaten); `ecss2022testing`, `ecss2008modalsurvey` (gelesen) [N] | Zulässig ist nur die Nennung von Titel und Nummer („existieren“). Inhaltlich trägt allein ECSS. |
| 02:124 | belegt | `winter2019a400m`, S. 8118, 8121 f., 8125 [B] | Vollautomatisches, autonomes LDV-Messsystem: 17514 Punkte, 15 s je Punkt, Positionierung unter 5 mm, Auslegung auf höchstens vier Tage. Nachteil: Das System erkennt lokale Unregelmäßigkeiten und Anbauteile nicht. |
| 02:124 | belegt | `fuchs2024camels`, S. 1 bis 4 [B] | Quelloffene, in Python umgesetzte Messsoftware; Messprotokolle werden in ausführbare Python-Skripte übersetzt; Daten und Metadaten in einer HDF5-Datei; Kritik an schlecht dokumentierter Einzelsoftware im Labor. |
| 02:124 | belegt | `rohe2024rattlesnake`, S. 3, 30, 171 [T] | In Python geschriebene Regelung für Schwingprüfungen, mehrere Hardwaregeräte, virtueller Test ohne Hardware, zeitlich automatisierte Abfolge von Operationen (Test Profile). |
| 02:122 (Text) | Ergänzung | `rohe2026sdynpy`, `fileio/sdynpy_psv.py` [T] | SDynPy liest PSV-Dateien aus Python über die COM-Schnittstelle „Polyfile“ (pywin32, nur Windows); eine Steuerung der Messung enthält die Datei nicht. Nicht gefunden: eine begutachtete Arbeit zur Steuerung der PSV-Software über COM. |
| 02:122 (Text) | Ergänzung, ersetzt „Quellcode nicht ausgewertet“ | `imecpolytec`, Commit 2119224, `polysoft.py:73-108` [T] | Lädt eine `.set`, startet einen einzelnen PSV-Scan und wartet auf dessen Ende. Keine Warteschlange, keine Generatorsteuerung, kein Zeitlimit, kein Simulator; Einstellungsprotokoll nur auf Aufruf. Einzelheiten in `imecpolytec.md`. |
| 05_1:33 | belegt | `ecss2023glossary`, 2.3.245 und 2.3.246, S. 46 [N] | Verifikation: Nachweis, dass das Produkt nach seinen Spezifikationen ausgelegt und hergestellt ist. Validierung: Nachweis, dass es den vorgesehenen Einsatz in der vorgesehenen Umgebung erfüllt; Verifikation ist Voraussetzung. |
| 05_1:33 | Hinweis | `ecss2025software`, 3.2.48 und 3.2.49, S. 19 [N] | Für Software weicht ECSS ab: Validierung prüft dort die vollständige und richtige Umsetzung der Anforderungen im Endprodukt. Die Thesis sollte sich auf **eine** Definition festlegen; zum jetzigen Text passt das Glossar. Der Vergleich mit PSV ist danach nur ein Teil der Validierung. |

## 5. Schnittstelle, Handbücher, Dateiformat

| Stelle | Stufe | Beleg mit Fundstelle | Sinngemäß belegt |
|---|---|---|---|
| 02:110 | belegt | `polytec2022psvhandbuch` und `polytec2022psvdesktop`, Fundstellen in Abschnitt 6 [P] | Funktionsliste gegengelesen und richtig; eine Ergänzung empfohlen (Messmodus „Zeit“ ist optional). |
| 04_1:42 | belegt, **Text ändern** | `polytecbem`, Thema „Working with Objects“, Abschnitt Events [P] | Die Hilfe beschreibt Ereignisse (`AcqStateChanged`, `ScanStateChanged`) für Makros mit `WithEvents` und nennt sie **effizienter als eine Warteschleife**. Zu externen Programmen sagt der Abschnitt nichts. Vorschlag: „Die Hilfe empfiehlt für Makros Ereignisse statt einer Warteschleife; das Beispiel für externe Programme zeigt die Warteschleife.“ |
| 04_2:274 | offen | `polytecbem`, `PSV~Acquisition~ScanEx`; `polytec2022psvhandbuch`, S. 8-3 | Die Hilfe zu `ScanEx` nennt nur Scanmodus und Scanoptionen, nichts zum Generator. Klärung am Gerät oder durch Polytec. |
| 04_2:279 | belegt | `polytec2022psvhandbuch`, Gl. 7.8, S. 7-32 (Formel als Seitenbild gelesen) [P] | Amplitude + \|Offset\| ≤ 10 V bei hochohmigem Abschluss. **Zusatz:** Ist die Bedingung verletzt, ändert die Software den Offset selbst. Gl. 7.9: 3 V für M-Systeme mit Generatorkarte ohne integrierten Verstärker (betrifft das H-System nach dem Text nicht). |
| 04_3:54 | belegt | `olefile2023`, Doku „OLE Overview“ [T]; `microsoft2018compoundfiles` [T] | OLE2-Dateien heißen auch Structured Storage oder Compound File Binary Format und enthalten Streams und Storages; Windows stellt die Umsetzung „Compound Files“ über COM bereit. Die Spezifikation `microsoft2024mscfb` ist nur metadaten: als Verweis nennbar, nicht für Inhalte. |
| E:35 | belegt | `polytecbem`, Mitgliederlisten `PSV~AcquisitionInstance`, `~PresentationInstance`, `~Application`, `~Acquisition`, `~Settings`, `~AcquisitionProperties` [P] | Tabelle gegengelesen und richtig. `PresentationInstance` = Instanz im Präsentationsmodus. `SuppressMessagesForAutomation` ist laut Hilfe standardmäßig wahr. |
| E:51 | belegt | `polytecbem`, `PSV~AcquisitionInstance~GetApplication`, `PSV~IApplication5_members`, `PSV~IExporter`, `POLYWAVEFORMSLib~IWaveform`, „Access to Interfaces“ [P] | `GetApplication` liefert `IApplication5`; in deren Mitgliederliste fehlt `Exporter`, die Standardschnittstelle `Application` hat ihn. `IWaveform` hat nur `Name` und `Type`; für Parameter ist der Cast nötig. |
| F:20 | **offen** | – | Release Notes PSV 10.4 liegen nicht vor. `/regserver` steht in keinem gelesenen Handbuch. |
| 04_6:41, 05_4:77, F:290 | **offen** | – | Datenblatt PCB 288D01: Herstellerseite nicht erreichbar, Einträge bleiben `ungeprüft`. Nur Verwendung als Impedanzkopf belegt (`winter2019a400m`, S. 8122). |
| 05_4:82 | **offen** | – | Messunsicherheit: Kalibrierschein und Datenblätter der eingesetzten Geräte nötig. Belegt ist nur das empfohlene Kalibrierintervall des Frontends von zwei Jahren (`polytec2023qtec3d`, S. 3-4). |

## 6. Fundstellen zu Tabelle `tab:sdt-psv` (02:93 bis 02:110)

HB = `polytec2022psvhandbuch`, DT = `polytec2022psvdesktop`, gedruckte Seiten.

| Zeile | Fundstelle | Befund |
|---|---|---|
| Erfassung | DT Tab. 3.2, S. 3-31; HB Tab. 9.1, S. 9-19; HB S. 7-3 | richtig: Domänen FFT, Terzen, Zeit, RMS; AP, CP, H1, H2, Kohärenz, PSD. **Ergänzen:** Messmodus „Zeit“ ist beim PSV-3D optional (HB S. 7-3). |
| Anzeige | DT S. 3-23, 3-25 | richtig: Fläche, Drahtgitter, Isolinien, Pfeile, außerdem Scan- und Statuspunkte; 2D und 3D; Banddaten, Punktdaten, einzelner Scanpunkt, gemitteltes Spektrum. |
| Bänder und Spitzen | DT S. 4-12, 4-13, 4-15 | richtig; „Peaks finden“ definiert Frequenzbänder (S. 4-15), die Software berechnet die Effektivwerte der Frequenzbänder (S. 4-13). |
| Cursor | HB S. 9-10 bis 9-12 | richtig. |
| Animation | DT S. 4-23; Export S. 4-26, 5-17 | richtig: nur mit Trigger oder Referenz; AVI, GIF, MP4, WMV. |
| Datenaufbereitung | DT S. 4-6 bis 4-8 | richtig. Beim UFF-Export und über Polytec File Access kommen die Originaldaten, nur der ASCII-Export enthält geglättete oder interpolierte Werte. |
| Export | DT S. 4-6; Inhaltsverzeichnis Abschn. 5.2.7 bis 5.2.10 | richtig: ASCII, Universal File, ME'Scope, ASAM ODS ATFX. |
| Automatisierung | HB S. 2-21, 2-27; `polytecbem` | richtig: Makros (WinWrap Basic) und Verweis auf das Basic-Engine-Handbuch. |
| Gemitteltes Spektrum | DT S. 3-67; S. 4-7 | richtig: Die Software mittelt die Amplituden der Einzelspektren, nicht komplex (3-67); nach dem Ungültigsetzen von Punkten wird das Mittel korrigiert (4-7). |

## 7. Kein Literaturbeleg möglich

Messung, Projektnachweis oder Betreuerantwort nötig: 01:25, 01:36, 01:47, 02:160, 03_4:35, 04_4:315, 04_6:45, 05_1:129, 05_3:74, 05_3:76, 05_3:107, 05_4:34, 05_4:83, 05_5:66, 05_5:67, 05_5:95 bis 98, 05_5:106, 05_5:145, F:291 bis 293, F:316, F:348, F:349, G:373, H:69, H:293, I:154.

## 8. Nicht frei beschaffbar: nötige Volltexte

| Prio | Quelle | Schließt |
|---|---|---|
| A | `bendat2010random` | 03_2:95, D:128 (Phase, Kohärenz) |
| A | `rothberg2017ldvreview` | 02:77, 03_1:57 |
| A | `rothberg2012framework`, `rohe2020alignment` | 03_1:107 |
| B | `harris1978windows` oder `brandt2011noise` | 04_4:151, D:87 als Primärbeleg |
| B | `allemang2003mac` | 04_4:278 |
| B | `ewins2000modal` | 03_3:34; Primärbeleg für 03_3:78, 04_4:165 |
| B | PCB 288D01 Datenblatt und Kalibrierscheine; Polytec Release Notes 10.4 | 04_6:41, 05_4:77, 05_4:82, F:20 |
| C | `nasa2014hdbk7008`, `faa2024ac25629` (frei, Host aber nicht freigegeben) | 02:64, 02:65 |

## Rückmeldung an den Orchestrator

**Paket:** FINAL-LIT · **Status:** ERLEDIGT (mit offenen Lücken, Abschnitt 8)

**Ergebnis:** Belegliste (diese Datei), 25 neue Einträge in `literatur.bib` (21 ganz oder teilweise gelesen, 4 nur `metadaten`), 7 Einträge präzisiert, Sammelnotiz `2026-12-29_FINAL-LIT_quellennotizen.md`, Nachtrag in `leseliste.md`.

**Vor der Übernahme beachten:** 04_1:42 widerspricht dem Tenor der Hilfe und muss umformuliert werden; ECSS und Volkmar nicht als Beleg der hermiteschen MAC-Form verwenden; in 05_1 auf eine V&V-Definition festlegen.

**Rückfragen:** keine blockierenden. Nicht blockierend: Darf das Gerät (Demodulation VDD) bei Polytec oder den Betreuern erfragt werden? *Annahme bis zur Klärung:* Zuordnung bleibt als unbelegt gekennzeichnet.
