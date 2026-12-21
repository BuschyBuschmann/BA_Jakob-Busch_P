<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
<!-- Unterlagen: in_progress/literatur/2026-12-02_AW-R1_psv-auswertungen.md; in_progress/literatur/2026-12-02_AW-R1_auswertungen-industrie-vorschlaege.md (inkl. Nachtrag AW-R2); in_progress/fachgrundlagen/2026-12-02_AW-F1_bewertung-auswertungsvorschlaege.md; in_progress/literatur/literatur.bib -->

---
title: 'Auswertungen für die neue Software, Belege und PSV-Funktionen'
---

**Stand:** 21. Dezember 2026 (Abschnitt 5 neu gefasst, Abschnitt 4 angepasst; Abschnitte 1 bis 3 unverändert, Stand 2. Dezember 2026). Abschnitt 5 beschreibt jetzt, was die Auswertungssoftware kann: Lesen von `.svd`-Dateien, Auswertung (Spektren, FRF, Spitzen, Bänder, Dämpfung, Modenfit), die Oberfläche „Auswerten“ mit den Ansichten 1 bis 6, Animation, lokales Koordinatensystem, Kennwerttabelle und MAC sowie den Rechenkern für Zeitdaten-Spektren und Massenlinie. Neu seit 17. Dezember: Der Abgleich der Frequenzachse nach jedem Scan (R-024) ist im Simulator umgesetzt. Die Auswertungen sind gegen Referenzfälle, die Beispieldatei und ohne Bildschirm (offscreen) getestet. Am Gerät bestätigt ist an der Auswertung nichts außer teilweise der Animation; der Vergleich mit der PSV-Anzeige liegt nur für einen Messpunkt vor.

Das Dokument nennt, welche Auswertungen die neue Auswertungssoftware aufnehmen kann, wer sie einsetzt und was die Polytec-PSV-Software heute bietet. Abschnitt 5 beschreibt, was die Auswertungssoftware heute kann, und zeigt für jede Funktion, was umgesetzt, geplant oder zurückgestellt ist.

## Legende

- Belegstärke: stark = Norm oder Quelle gelesen; mittel = mehrere unabhängige Hinweise oder Norm für das Verfahren; schwach = ein Hinweis, nur Hersteller oder keine Quelle.
- Prüfstand: gelesen = Text der Quelle liegt vor (Abbildungen nicht); Metadaten = nur Existenz und Angaben geprüft, Inhalt nicht gelesen.
- Die Empfehlung ist ein Vorschlag. Die Entscheidung liegt beim Verfasser und bei den Betreuern.
- PSV heute: ja, teilweise oder nein laut den gelesenen Polytec-Unterlagen (Version 10.1).

## 1 Vorschläge für die neue Auswertungssoftware

Die Reihenfolge folgt der Empfehlung. Die Daten der Beispielmessung (gemittelte Spektren, eine Anregungsstelle) genügen für alle Punkte außer V-D und V-H.

| Nr. | Auswertung | Was sie zeigt | Warum sinnvoll | Wer nutzt es / Beleg | Belegstärke | PSV heute | Empfehlung |
|---|---|---|---|---|---|---|---|
| V-A | Messreihen-Statistik und Vorher/Nachher-Vergleich | Kennwerte (Frequenz, Dämpfung, MAC) über mehrere Messungen mit Streuung | Wiederholbarkeit ist Kernaussage jedes Tests; passt zu automatisierten Messreihen | ECSS-E-ST-32-11C, 5.4.4 (FRF vor und nach dem Test, gelesen); DLR, Volkmar 2025 (automatisiertes Tracking, Metadaten) | mittel für das Verfahren, schwach für Kriterien | teilweise (nur von Hand im Signalprozessor) | Kern: Muss; Bewertung Vorher/Nachher: Soll |
| V-B | Linearitätsprüfung mit mehreren Anregungspegeln | Resonanzfrequenz und Dämpfung über dem Pegel | Alle FRF- und Dämpfungsverfahren setzen Linearität voraus | ECSS-E-ST-32-11C, 5.4.4 (Nichtlinearitätskurven je Mode, „shall“, gelesen); DLR, Göge u. a. 2005 (Linearity Plots, Metadaten) | stark | teilweise (THD-Cursor bei Sinus, Pegelvergleich von Hand) | Soll (Signalvergleich und THD: Kann) |
| V-C | Qualitäts- und Konsistenzmaße | Kohärenzkarte, Antriebspunkt-Prüfungen, AutoMAC, Phasenkollinearität | erkennt schlecht angeregte Gebiete und ungeeignete Punktmengen vor der Auswertung | ECSS-E-ST-32-11C, 3.2.3 und 5.7.1 (gelesen); Siemens Simcenter Testlab (Kohärenz auf der Geometrie, Auto-MAC; Hersteller, Seitentext gelesen); Dewesoft (Hersteller, Metadaten) | mittel bis stark | teilweise (Kohärenz als Signal; Ausreißerauswahl; MAC per Formel) | Soll (Ausreißerpunkte: Kann) |
| V-E | Starrkörperanalyse und Lagerungsgüte | Anteil Starrkörperbewegung, Abstand Aufhängungs- zu Elastikfrequenz | beurteilt die Frei-frei-Näherung der Aufhängung | ECSS-E-ST-32-11C, 5.3.2.2, S. 36 (Starrkörperfrequenzen unter 10 bis 20 % der ersten Elastikfrequenz, informativ, gelesen); DLR-Webartikel HARPYIE (Bungee-Aufhängung) | mittel | nein | Kann (nur berichten, kein Urteil) |
| V-G | UFF-Export für Fremdsoftware | Datensätze für Modalanalyse-Programme | Brücke zu Software mit Modalidentifikation; Korrekturen der Auswertung bleiben erhalten | Siemens Testlab liest UFF scannender Vibrometer (Hersteller, Metadaten); Polytec, Handbuch S. 5-21 (gelesen) | mittel | ja (UFF-Export Standard) | Kann |
| V-I | Summen- und Indikatorfunktion (CMIF) | Zahl und Lage der Moden | Hilfe bei eng liegenden Moden | Shih u. a. 1988 (Herkunft, Metadaten); Dewesoft (Hersteller, Metadaten); ECSS 5.7.1 (MIF, nur für abgestimmte Moden) | schwach bis mittel | teilweise (nur komplexes Mittel per Signalprozessor; keine CMIF gefunden) | Kann (nur Benennung) |
| V-F | Modalparameter-Identifikation (MDOF) | globale Pole, Schwingformen, Stabilisierungsdiagramm | in allen betrachteten kommerziellen Paketen Kernfunktion; als Gegenprobe der Dämpfung nützlich | Siemens, m+p, HBK, Dewesoft (alle Hersteller, Metadaten); ECSS 5.5 (Identifikationsklassen, gelesen); Peeters u. a. 2004 (PolyMAX, Metadaten) | mittel | nein (Verweis auf Fremdsoftware) | als Funktion: verworfen (Projektrahmen); einmalige Gegenprobe: Kann |
| V-D | Test-Analyse-Korrelation | Eigenfrequenzen und -formen gegen ein FE-Modell | Hauptzweck vieler Modalversuche | ECSS-E-ST-32-11C, 5.8, Tab. 5-2 (MAC und Frequenzdifferenz verbindlich, gelesen); HBK, m+p, Polytec (Hersteller, Metadaten) | stark für Verfahren und Beispielwerte | teilweise (Import und MAC-Formel, kein Modellabgleich) | zurückgestellt (FE-Daten fehlen) |
| V-H | Energie- und Leistungsgrößen | Verlustfaktor aus der Leistungsbilanz | Dämpfung unabhängig von der Linienauflösung | Bies und Hamid 1980 (nur Methode, Metadaten); keine Industrienutzung gefunden | schwach | nein | zurückgestellt (Masse und Vorzeichen offen) |

Zusatz: Eine PSD (Leistungsdichte) wäre nur bei Zufallsanregung sinnvoll (Kann). Die Formel stammt aus dem Polytec Theory Manual, Gl. 3.15 (Hersteller, gelesen).

## 2 Belege im Detail

Die Normwerte sind teilweise nicht normativ. Herstellerangaben belegen, dass eine Auswertung angeboten wird, nicht dass sie besser ist.

| Quelle | Art | Was sie belegt | Prüfstand |
|---|---|---|---|
| ECSS-E-ST-32-11C „Modal survey assessment“, 2008 | Norm | MAC, AutoMAC (3.2.3, S. 10); Nichtlinearitätskurven und FRF vor und nach dem Test (5.4.4, S. 41); Lagerung (5.3.2.2, S. 36); Qualitätsprüfungen (5.7.1, S. 43-45); Korrelation (5.8, S. 47-49) | gelesen, teilweise (Kap. 6 bis Anhänge, 5.1 bis 5.3.1 u. a. nicht gelesen) |
| ECSS, Tab. 5-3 (S. 49) | Norm, nicht normativ | Beispielkriterien für Raumfahrzeuge, z. B. MAC > 0,9 und Frequenzabweichung < 3 % für Grundbiegemoden | gelesen; Fußnote a: „not normative“ |
| ECSS, 4.2.6, Note 1 (S. 30/31) und 5.3.2.2 Note 1 (S. 36) | Norm, informativ | übliche Spezifikationen; Faustregel 10 bis 20 % für die Aufhängung | gelesen |
| Siemens, Simcenter Testlab Modal Validation | Hersteller | Kohärenz auf der Geometrie, Modalsynthese, Auto-MAC, Komplexitätsprüfung; keine Zahlenschwellen | gelesen (Seitentext, Abbildungen nicht) |
| Siemens, Testlab 2506 (Manzato 2025) und Testlab/Polytec | Hersteller | Modenliste und Dashboard; UFF-Daten scannender Vibrometer | nur Metadaten (Einleitung bzw. Suchtreffer) |
| Dewesoft, m+p Analyzer, HBK BK Connect und ODS-Artikel | Hersteller | Kohärenz, AutoMAC, Stabilisierungsdiagramm, ODS, Korrelation | nur Metadaten (Suchtreffer) |
| Polytec, FE-Validierung, MIMO-Note, Aerospace-Note | Hersteller | Abgleich mit FE-Modell; Curve Fitting und MAC mit PolyWave | nur Metadaten |
| DLR, Göge u. a. 2005 und 2003 | Forschung | Linearity Plots: Eigenfrequenz über Anregungspegel | nur Metadaten (eLib-Kurzfassung gelesen) |
| DLR, Volkmar 2025 | Forschung | Inkonsistenzen bei Dämpfungswerten in der GVT; automatisiertes Tracking | nur Metadaten (Kurzfassung gelesen) |
| DLR-Artikel zur HARPYIE-GVT, 2022 | Webartikel | Bungee-Aufhängung für die Frei-frei-Näherung; Praxisbeispiel | Seite gelesen, kein Fachartikel |
| Pappa, Elliott, Schenk 1993 | Fachartikel | Consistent-Mode-Indicator (Konsistenzmaß je Mode) | nur Metadaten |
| Shih u. a. 1988; Allemang und Brown 1998; Peeters u. a. 2004 | Fachartikel | CMIF; Matrix-Polynom-Verfahren; PolyMAX | nur Metadaten |
| Bies und Hamid 1980 | Fachartikel | Power-Injection-Methode | nur Metadaten |
| Polytec-Handbücher und Schulungsunterlagen (HB-A, TM, S11) | Hersteller | Funktionen der PSV-Software (Abschnitt 3) | gelesen mit Fundstelle, Dialogbilder nicht |

## 3 Auswertungen, die PSV heute bietet

Alle Angaben sind Herstellerangaben. Ob eine Funktion in der installierten Version vorhanden ist, ist nicht geprüft. HB-A = Software-Handbuch Auswertung (10.1, 2022), HB-E = Handbuch Datenerfassung, TM = Theory Manual (9.1), S = Schulungsunterlage. Seitenzahlen sind die gedruckten.

### Signalverarbeitung

| Funktion | Kurzbeschreibung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| Messmodi | FFT, FastScan, Zeit, MultiFrame | HB-E S. 7-3 | FFT Standard; Zeit und MultiFrame optional |
| Mittelung | keine, Betrag, komplex, Peak Hold; Zeitmittelung | HB-E S. 7-5; TM Abschn. 6 | Standard |
| Fensterung | Rechteck, Hanning, Flat Top, Kraft, Exponential u. a. | HB-E S. 7-19; HB-A S. 3-51 | Standard |
| Overlap | Überlappung bei Mittelung ohne Trigger | HB-E S. 7-17 | Standard (hardwareabhängig) |
| Bandbreite und Linien | Auflösung, Messzeit, Von/Bis | HB-E S. 7-16 | Standard |
| Digitale Filter | Tief-, Hoch-, Bandpass, Bandsperre; Integration, Differenziation | HB-E S. 7-14 | Standard |
| Trigger und Referenz | interner und externer Trigger, Ref 1 bis 3 | HB-E S. 7-21 | Standard |
| Signal Enhancement | gleichmäßiger Rauschpegel, Speckle Tracking | HB-E S. 7-24 | Standard |
| Multi-Referenz (MIMO) | Hauptkomponentenanalyse, mehrfache Kohärenz | HB-A S. 3-30; HB-E S. 7-10 | Option PCA |

### Darstellung

| Funktion | Kurzbeschreibung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| Domänen | FFT, Zeit, RMS, Terzen | HB-A S. 3-28, 4-12 | Standard |
| Kanäle | Vib, X/Y/Z/3D, Ref 1 bis 3, benutzerdefiniert | HB-A S. 3-29 | Standard |
| Signale | Weg, Geschwindigkeit, Beschleunigung, FRF, AP, CP, H1, H2, Kohärenz, PSD, ESD | HB-A S. 3-29, Tab. 3.1 | Standard; MIMO nur mit PCA |
| Anzeigearten | Amplitude, dB, dB(A), Phase, Real, Imaginär, Nyquist | HB-A S. 3-30 | Standard |
| 0-dB-Referenz | je Größe, global oder je Datei | HB-A S. 3-32 | Standard |
| Auswertungsfenster | Messobjekt, Einzelpunkt, gemitteltes Spektrum, Profil; 2D und 3D | HB-A S. 3-22 | Standard; Videotextur mit GeoPro |
| Darstellungsarten | Fläche, Drahtgitter, Isolinien, Pfeile, Falschfarben | HB-A S. 3-25 | Standard |
| Animation | Momentanwerte am Peak oder Cursor, Zeitabschnitt | HB-A S. 4-23 | Standard; Zeitmodus mit TDD |
| Schwingungsrichtung | X, Y, Z einzeln oder kombiniert | HB-A S. 3-19 | Standard |
| Analysator | xy-Diagramm mit Cursorn, Zoom, Kurvenkopplung | HB-A S. 3-10 | Standard; Audio mit Option Audio |
| Profilschnitte | Daten längs einer Linie | HB-A S. 4-21 | Standard |
| Messungen koppeln | mehrere Messungen gleichzeitig animieren | HB-A S. 1-21 | Standard |

### Signalprozessor

Tabellenwerkzeug mit Zellbezügen; das Ergebnis geht als `usr`-Datensatz zurück in die Datei (HB-A S. 3-44 bis 3-48). Option SigPro (HB-A S. 1-17).

| Funktion | Kurzbeschreibung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| Grundrechenarten und Dateizugriff | +, −, *, /, ^; `CopyVibData`, `LinkVibData` | HB-A S. 3-49 | SigPro |
| Elementare Funktionen | Re, Im, Abs, Arg, Exp, Log, Sqrt, trigonometrische Funktionen | HB-A S. 3-50 | SigPro |
| Extraktion und Kombination | `Frame`, `Point`, `Band`, `FrameUnion`, `PointUnion`, `Make3D`, `ReIndex` | HB-A S. 3-50 bis 3-56 | SigPro |
| Transformation | FFT, IFFT, Integration, Differenziation, Resampling | HB-A S. 3-51 | SigPro |
| Filter | Tief-, Hoch-, Bandpass, Bandsperre | HB-A S. 3-52 | SigPro |
| Statistik | Min, Max, Mean, StdDev; über alle Punkte `StatMean` u. a. | HB-A S. 3-53 | SigPro |
| Spektralschätzung | AP, CP, COH, FRF, H1, H2 aus Zeitdaten | HB-A S. 3-53 | SigPro; Zeitdaten mit TDD |
| Berechnungsbeispiele | PSD, MAC aus zwei Bändern, Integration im Frequenzbereich | HB-A S. 3-58 | SigPro |
| Anwendungsbeispiele | komplexes Mittel, Differenzmessung, Wasserkorrektur, Ergänzung mit Beschleunigungsaufnehmern | HB-A S. 3-67 bis 3-78 | SigPro |
| Weitere | Funktionsassistent, Formeln speichern, neue Scandatei als Träger | HB-A S. 3-60 bis 3-66 | SigPro |

### Peaks, Bänder und Cursor

| Funktion | Kurzbeschreibung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| Frequenzbänder | manuell oder per Maus; RMS je Band; speichern und laden | HB-A S. 4-12 | Standard |
| Automatische Peaksuche | Schwellen für Amplitude, Prominenz, Abstand | HB-A S. 4-15 | Standard |
| Terzbänder | aus der Bandvorgabe | HB-A S. 4-17 | Standard |
| Band-Cursor und Peak-Anpassung | Min, Max, RMS; SDOF-Anpassung mit Dämpfung, Q, ζ (nur kleine Dämpfung) | HB-A S. 3-13 | Standard |
| Harmonischer Cursor | bis 12 Linien, THD | HB-A S. 3-15 | Standard |
| Differenz-Cursor | Koordinatendifferenz; gedämpfte Sinusanpassung (Zeitsignale) | HB-A S. 3-12 | Standard |
| Cursor-Modus | beliebige Frequenz des Vollspektrums animieren | HB-A S. 4-19 | Standard |
| Gemitteltes Spektrum | Mittel der Amplituden aller gültigen Punkte, nicht komplex | HB-A S. 3-67 | Standard |
| Punktstatus und Aufbereitung | gültig setzen, interpolieren, filtern | HB-A S. 4-1 | Standard |
| Ausreißer auswählen | Amplituden-, 2D- und 3D-Filter | HB-A S. 4-32 | Standard |
| Punkte nachbearbeiten | Indizes, Verbindungen, Geometriekomponenten | HB-A S. 4-35 | Standard |
| Kombinierte Dateien | mehrere 3D-Messungen zusammenführen | HB-A S. 3-35 | Standard; Geometrieimport mit ImpGeo |

### Export, Import und Schnittstellen

| Funktion | Kurzbeschreibung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| Speichern | `.svd`, `.pvd`, `.spd`, `.fbd` | HB-A S. 5-11 | Standard |
| ASCII-Export | je Punkt oder Band eine Textdatei | HB-A S. 5-20 | Standard |
| UFF-Export | Datensätze 151, 164, 2411, 2412, 55, 58 | HB-A S. 5-21 | Standard |
| ME’Scope-Export | `.blk`, `.shp`, `.str` | HB-A S. 5-26 | Option ExpME |
| ATFX-Export | ASAM ODS | HB-A S. 5-29 | Option ExpASAM |
| STL-Export | Geometrie | HB-A S. 5-32 | Option GeoWorks |
| WAV-Export | Zeitsignale und Spektren | HB-A S. 5-25 | Standard; Wiedergabe mit Option Audio |
| Grafik- und Animationsexport | Bilder, GIF, MP4, WMV; Zwischenablage | HB-A S. 5-16 | Standard |
| Import | UFF, ME’Scope, ATFX als `usr`-Daten | HB-A S. 5-6 | Standard; Geometrie mit ImpGeo |
| Polytec File Access | Lesezugriff auf `.svd` und `.pvd` (Matlab, Excel) | S11.2, Folie 2 | über Polytec Update, kein Dongle |
| Basic Engine und Makros | Automatisierung; Bibliothek PolyMathLib (PeakFinder, PeakFit) | HB-A S. 1-18; Basic Engine Manual | Lizenzstatus nicht dokumentiert |
| Modalparameter (MDOF) | keine Funktion gefunden; Verweis auf Fremdsoftware | TM S. 8-3; HB-A S. 5-21 | Fremdsoftware |

Die Aussage zu MDOF beruht darauf, dass die gelesenen Stellen keine Funktion nennen. Die CHM-Hilfen sind nicht gelesen.

## 4 Offene Punkte

- FE-Modell des Prüflings (Format, Massenmatrix) für die Korrelation V-D (F1).
- Pegelplanung für die Linearitätsprüfung: Anzahl, Bereich und Größe der Pegel, ein wiederholter Pegel (F2).
- Zahl der Wiederholmessungen und institutseigene Toleranzen für Vorher/Nachher; eine Wiederholbarkeitsschwelle fehlt in den gelesenen Normabschnitten (F3, F4).
- Vereinbarkeit einer einmaligen Gegenprobe mit externer Modalsoftware mit dem Projektrahmen (F5).
- Bedeutung des Kästchens „Inv.“ bei Ref1 (Vorzeichen der Kraft) und Standard-Anregungssignal (F6, F7).
- PSD-Konvention: Das Signalprozessor-Beispiel im Handbuch weicht um den Faktor 2 mal Fensterbandbreite vom Theory Manual ab. Ein Abgleich am Messrechner steht aus.
- Schwellen für „gleich“ und „verschieden“ beim MAC sind nicht belegt. Volltexte für die hermitesche MAC-Form und das Zufallsniveau 1/N (Allemang und Brown 1982, Allemang 2003, ECSS-E-ST-32-11C) fehlen noch.
- Oberfläche für Kennwerttabelle und MAC-Vergleich: umgesetzt als eigene Ansicht 6 (siehe Abschnitt 5). Offen sind die Sichtprüfung bei 125 % Systemschrift und ein Test mit zwei verschiedenen echten Messungen am Messrechner.
- Vergleich mit der PSV-Anzeige: liegt nur für einen Messpunkt (Label 132, Z) vor; die Dämpfung des eigenen Modenfits weicht dort um +8,8 % und +5,0 % von der PSV-Peak-Anpassung ab (beide Spitzen auflösungsbegrenzt). Weitere Messpunkte und eine Bewertung der Abweichung stehen aus.
- Am Gerät offen: Abgleich der Frequenzachse nach dem Scan (R-024; Prüfanleitung `software/docs/achsenabgleich.md`, Einheit von `SampleResolution` und `Lines` bei Von/Bis), lokales Koordinatensystem (Annahme M12), Prüfpunkt UI-38 der Auswertungsoberfläche.
- Zeitdaten: Ob es eine `.svd` mit Zeitdaten gibt oder sie sich erzeugen lässt, ist offen. Die Beispieldatei enthält keine. Ohne Klärung gibt es für R-056 und R-057 keinen Leser (Frage an Daniel und Florian).
- Inhalt des Jupyter-Berichts (O14).

## 5 Stand der Umsetzung in der Software

Die Tabelle beschreibt, was die Auswertungssoftware heute kann, und gibt den Stand je Funktion an. **umgesetzt** heißt: im Code vorhanden und gegen Beispieldatei, Referenzfälle, Simulator oder ohne Bildschirm getestet, am Gerät nicht oder nur teilweise geprüft. **geplant** heißt: im Gesamtplan Software vorgesehen, nicht umgesetzt. Quellen: Nachverfolgungsmatrix, Gesamtplan Software und To-do-Liste (Stand 17. Dezember 2026), Code und Tests unter `software/`, Laborbücher, Fachgrundlagen FG-02 bis FG-07. Der Gesamtplan enthält keine Kalenderdaten. Eingaben sind `.svd`-Dateien von PSV; die Auswertung öffnet sie nur lesend.

| Auswertung | Anforderung | Stand | Anmerkung |
|---|---|---|---|
| Messdatei lesen (`.svd`) | R-022 | umgesetzt; gegen Polytec File Access und von PSV gespeicherte Größen an der Beispieldatei geprüft | Eigener Leser ohne Polytec File Access, die Datei wird nur lesend geöffnet und mit SHA-256 als Herkunft geführt. An der Beispieldatei `20261012_ref_Mitte.svd`: 1600 Linien, Δf 0,625 Hz; Punktmittel (35/35) und Gesamtbänder (22/22) stimmen mit den von PSV gespeicherten Größen überein. Gelesen werden nur `.svd`-Dateien; eine Datei mit Zeitdaten liegt nicht vor (siehe R-056, R-057). Bei Zoom-FFT (Startfrequenz ungleich 0) lehnt der Kopfleser für den Achsenabgleich ab (Meldung „nicht prüfbar“); ob das am Gerät vorkommt, ist ungeprüft. |
| Auswertung Stufe 1 und 2: Spektren, FRF, Spitzen, Bänder, Dämpfung, Modenfit, Plausibilität, Export | R-050 bis R-055 | umgesetzt (an Beispieldatei und mit Referenzfällen getestet); Vergleich mit der PSV-Anzeige nur an einem Messpunkt | Stufe 1: Spektren und Punktmittel über die gültigen Punkte (Betragsmittel wie PSV), H1, H2 und Kohärenz, Umrechnung zwischen Weg, Schnelle und Beschleunigung, Bänder mit Effektivwert, Spitzensuche mit −3-dB-Breite und Kennzeichen (z. B. „auflösungsbegrenzt“), Schwingform, Plausibilitätsprüfungen P-01 bis P-11 beim Einlesen, Export als `.npz` und `.json` mit Herkunft und Annahmen. Stufe 2: komplexer Modenfit zur Dämpfung (R-055, mit Bandgrenzen und Methode), Drift innerhalb einer Messung, Vergleich zweier Messungen, 3D-Komponentenbezug (Normal- und Tangentialanteil, Bahnellipse). Diese Stufe-2-Größen liegen als Rechenkern und Werkzeug (`tools/auswertung/beispiel_svd.py --stufe2`) vor; in der Oberfläche steht davon der Modenfit in Ansicht 6. Der Vergleich zweier Messungen ist nur an synthetischen Daten geprüft, der Messungsvergleich (R-054) ist nach der Nachverfolgungsmatrix noch in Arbeit. PSV-Vergleich: Am Messpunkt Label 132 (Z) weicht die Dämpfung des Modenfits bei beiden verglichenen Spitzen um +8,8 % und +5,0 % von der PSV-Peak-Anpassung ab, beide Spitzen sind auflösungsbegrenzt; weitere Messpunkte sind nicht verglichen, die Abweichung ist nicht bewertet (M11 offen). |
| Oberfläche „Auswerten“: Ansichten 1 bis 6, Achsen, Cursor, Export, Bild | R-032, R-058, R-059, R-073 | umgesetzt (offscreen getestet); Prüfpunkt UI-38 am 23.11. am Gerät nicht bestanden, offen | Messdateien öffnen (bis zu 4 gleichzeitig; Laden im Hintergrund, Plausibilitätsprüfung folgt danach). Ansichten: 1 Spektrum (Auswahl von Punkt oder Mittel, Komponenten, Größe, Skala), 2 H1/H2 und Kohärenz, 3 Spitzen und Bänder (Tabellen mit Dämpfung samt Bandgrenzen und Methode), 4 Schwingform (Standbild und Animation), 5 Diagramm (eigene Serien aus mehreren Messungen, bis zu 4 Serien, überlagert), 6 Vergleich. Umschalten mit Strg+1 bis Strg+6. Achsenbereiche und lineare/logarithmische Skala sind einstellbar; Cursorzeile; „Daten exportieren …“ (`.npz`, `.json`) und „Bild speichern …“ (PNG, PDF). Am Messrechner gemessen (23.11.): Laden und Prüfung ohne hängende Prozesse, Plausibilitätsprüfung 6,3 s. Abweichung zum Lastenheft: R-058 nennt bis zu drei geöffnete Messungen, die Oberfläche erlaubt vier (`MESSUNGEN_MAX`); der Vergleich in Ansicht 6 nimmt höchstens drei. |
| Animation der Schwingform | R-071 | umgesetzt (offscreen getestet), am Gerät teilweise geprüft (23.11.) | In Ansicht 4 als Standbild (Betrag, Phase gegen Referenzkanal, Phase relativ zu einem Bezugspunkt) oder als Animation der Betriebsschwingform mit Bedienleiste, Tastensteuerung, Blickzustand und Standbild speichern; Hinweis auf die Annahmen M8 und M12. Gemessen am 23.11.: Bildzeiten, PNG und PDF; Prüfpunkt UI-38 (Sichtprüfung) nicht bestanden, kleine Befunde wurden im Paket „Kleine Befunde“ (A7) bearbeitet; Rest (Animation) offen. |
| Kennwerttabelle über bis zu 3 Messungen | R-075 (Muss) | umgesetzt: Funktion (Referenzfälle aus FG-05 als Tests) und Oberfläche (Ansicht 6, offscreen getestet) | Je Mode Resonanzfrequenz, Dämpfung mit Bandgrenzen und Methode sowie Amplitude (Spitzenhöhe, Betragsmittel \|H1\| über die gültigen Punkte); je Messung eine Spalte. Modenzuordnung innerhalb 2·Δf, bei verschiedener Auflösung gilt der größere Δf. Fachabnahme und Review ohne BLOCKER und MAJOR; der Gesamtlauf nach den letzten Korrekturen ist laut Matrix offen. Die Oberfläche ist unter „Ansicht 6“ beschrieben. |
| MAC-Kreuzmatrix der Schwingformen | R-076 (Muss) | umgesetzt: Funktion (Referenzfälle aus FG-05 als Tests) und Oberfläche (Ansicht 6, offscreen getestet) | Hermitesche MAC, Punktzuordnung über das Punktlabel; identische Messungen ergeben auf der Diagonale 1. Weniger als 2 gemeinsame Punkte ergeben NaN, Warnung unter 10 Punkten (einstellbar); verschiedene Phasenkonvention ergibt NaN mit Hinweis. Quellen für die hermitesche Form und 1/N liegen noch nicht im Volltext vor. |
| Ansicht 6 „Vergleich“ (Oberfläche zu R-075 und R-076) | R-075, R-076 | umgesetzt (offscreen getestet); Review und Design-Abnahme mit Auflagen, MINOR behoben; am Gerät unbestätigt | Neue Ansicht im Reiter „Auswerten“, Umschalten mit Strg+6. Links wählt man 2 bis 3 geladene Messungen (die erste gewählte ist der Bezug) und startet „Berechnen“; die Berechnung läuft im Hintergrund und lässt sich abbrechen. Rechts stehen die Reiter „Kennwerte“ und „MAC“, mit Hinweisen und Fortschrittsanzeige. Parameter „Δf_tol als Faktor“ (Standard 2) und „MAC-Warnung unter N Punkten“ (Standard 10) sind Vorgaben ohne Beleg und einstellbar. Ändert man die Auswahl, bleibt das Ergebnis als „veraltet“ stehen. Kein Export, keine Diagramme, keine Urteile oder Ampeln. Offen: Sichtprüfung bei 125 % Systemschrift und ein Test mit zwei verschiedenen echten Messungen; geprüft wurde bisher nur mit derselben Datei zweimal. |
| Lokales Koordinatensystem am gewählten Messpunkt | R-070 (Muss) | umgesetzt (Kern und Oberfläche, mit Referenzfällen aus FG-06 und offscreen getestet); Fachabnahme gegen FG-06 erfüllt; am Gerät unbestätigt | Die z-Achse ist die Flächennormale der PSV-Geometrie am gewählten Messpunkt, x und y liegen tangential (Entscheidung vom 03.12.). Es gibt ein lokales KS je Auswertung; im Reiter „Auswerten“ schaltet die Gruppe „Lokales KS“ es ein, mit der Option „Normale umkehren“. Wirkt auf Spektrum, FRF und Animation (Ansichten 1, 2 und 4) und als zusätzliche Spalte „Amplitude lokal“ in Ansicht 6; in Ansicht 4 bleiben die Orte im Ursprungs-KS. Nur lineare Größen (CPH, H1, CP) werden gedreht, √AP und H2 sind im lokalen KS gesperrt. Der Export bleibt unverändert. Ein Hinweis nennt dauerhaft die Annahme M12 (Zuordnung der Komponenten zum Geometrie-KS), Sicherheitsgrad „plausibel“. Offen: Hardwaretest M12, Normalenqualität an Randpunkten, Sichtprüfung bei 125 % und 1366×768; eine PSV-Referenz für das lokale KS gibt es nicht. |
| Frequenzachse der Messdatei gegen die Einstellung prüfen | R-024 (Muss) | umgesetzt (nur Simulator und Ersatzleser getestet, Commit 8497183); am Gerät offen | Nach jedem Scan, der von selbst endet, werden Linienzahl (exakt) und Δf (relativ, Toleranz 1e-6, einstellbar) der `.svd` mit der Einstellung verglichen. Der Abgleich ist nur ein Hinweis, er hält den Ablauf nie an: Meldung „Achse geprüft“ oder Warnung im Protokoll, Eintrag im Messprotokoll. Ist die Datei nicht lesbar, steht „Achse nicht prüfbar“ (keine Warnung). Im Simulator entsteht keine `.svd`, dort lautet die Meldung stets „nicht prüfbar“. Das Δf-Soll stammt aus Bandbreite und Linienzahl, nicht aus dem COM-Wert `SampleResolution`, solange dessen Einheit am Gerät nicht bestätigt ist. Prüfanleitung `software/docs/achsenabgleich.md` (nicht am Gerät ausgeführt). |
| Spektren und H1 aus Zeitdaten; Masse aus der Massenlinie gegen die gewogene Masse | R-056, R-057 (Kann) | Rechenkern umgesetzt (Referenzfälle aus FG-07 als Tests); Leser, Anbindung an Oberfläche und Skript sowie PSV-Gegenprobe offen (Paket B3d); am Gerät unbestätigt | Der Rechenkern arbeitet auf Arrays: AP, CP, H1, H2 und Kohärenz aus Zeitblöcken (Fenster Rechteck oder Hann), die Masse als 1/Mittelwert von \|H1\| im Massenband, wo die Kohärenz mindestens 0,9 beträgt. Das Massenband ist Pflichtangabe. Abweichungen zur PSV und zur gewogenen Masse werden nur ausgegeben, es gibt keine Schwelle; die gewogene Masse ist je Prüfling eine Eingabe in kg und in der Oberfläche noch nicht vorgesehen. Der Wert 5,46 kg an der Beispieldatei ist nur ein Plausibilitätswert. Die Beispieldatei enthält keine Zeitdaten, deshalb gibt es noch keinen Leser und keinen Test mit echten Daten. Waage und Gerät (E1) offen. |
| Jupyter-Bericht aus den Messdaten | R-074 (Kann) | geplant (Paket B4), zuletzt | Inhalte offen (O14). |
| PSV-Visualisierungen nachbilden (eingeschränkt); Gegenprobe der Dämpfung mit externer Bibliothek; R-003c | R-072, R-077, R-003c | nicht eingeplant (R-003c zurückgestellt) | Nur bei freier Kapazität. |
| Vorschläge V-C, V-E, V-G und V-I aus Abschnitt 1 sowie Vorher/Nachher-Vergleich (O17) | R-079 (V-C), R-082 (V-E), R-083 (V-G), R-078 (O17), alle Kann | im Lastenheft aufgenommen (Entscheidung des Verfassers vom 16.12.), noch nicht umgesetzt; V-I nur Ausblick | R-078 und R-079 geben nur aus und urteilen nicht. Für R-079, R-082 und R-083 legt eine Fachgrundlage den Umfang fest. |
