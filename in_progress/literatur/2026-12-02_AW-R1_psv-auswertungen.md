# AW-R1 Teil a: Auswertungen, die die Polytec-PSV-Software heute ermöglicht (Stand 2026-12-02)

**Auftrag:** Vollständige, belegte Liste der Auswertungen der PSV-Software mit Fundstelle. Nur Lesen von `Input/`. Keine Bewertung für das Paket (das steht in `2026-12-02_AW-R1_auswertungen-industrie-vorschlaege.md`).
**Prüfstand aller Fundstellen in diesem Dokument: `volltext`** (Text der PDFs per `pdftotext` gelesen; Abbildungen, Dialog-Screenshots und Bildformeln **nicht** gelesen). Alles ist **Herstellerangabe** (Polytec), kein unabhängiger Fachbeleg. Kein Nachweis, dass die Funktion in der auf dem Messrechner installierten Version vorhanden ist.

## 0 Quellen, Kürzel, Grenzen

| Kürzel | Dokument (Ablage unter `Input/literatur/polytec/`) | Stand laut Dokument | Gelesen |
|---|---|---|---|
| **HB-A** | `Handbücher/Software Handbuch PSV Desktop.pdf`, „Software-Handbuch Polytec Scanning Vibrometer Auswertung (MSA, MSA-3D, PSV/PSV-3D, STAGE, UHF)“, 197 S. | Version 10.1, Dok.-Nr. `41596-Man-Vib-PSV-Soft10.1-PRES-0422-01de` (04/2022) | Kap. 1-5 vollständig durchsucht; Kap. 2.1-2.3, 3.1-3.8, 4.1-4.5, 5.1-5.2 gelesen |
| **HB-E** | `Handbücher/Software Handbuch PSV.pdf`, „PSV-Datenerfassung (PSV QTec, PSV-500 …)“, 347 S. | Version 10.1, Dok.-Nr. `41584-Man-Vib-PSV-Soft10.1-PSV-ACQ-0422-01de` | Inhaltsverzeichnis, Kap. 7.2.1, 7.2.3-7.2.7, 7.2.11, 7.2.12 (Parameter), Optionsstellen per Suche; Kap. 9/10 (überschneiden sich mit HB-A) nicht einzeln gelesen |
| **TM** | `Handbücher/Theory Manual.pdf`, „PSV Theory“, 105 S. (englisch) | Software 9.1, 2015 | Inhaltsverzeichnis; Abschn. 3.3-3.7, 6.1-6.4, 7 (Einleitung), 8.1-8.3 gelesen |
| **S11** | `Schulungsunterlagen/11 PSV_Auswertung_komplett.pdf`, 37 Folien | 05.04.2023 | vollständig (Folientext) |
| **S11.1** | `Schulungsunterlagen/11.1 SignalProzessor.pdf`, 40 Folien | 11.11.2021 | vollständig (Folientext) |
| **S03** | `Schulungsunterlagen/03 FFT_und_Signalanalyse.pdf`, 32 Folien | ohne Datum | vollständig (Folientext) |
| **S06** | `Schulungsunterlagen/06 PSV_Software_III_Optimale_Messeinstellungen.pdf`, 18 Folien | ohne Datum | vollständig (Folientext) |
| S04.1, S05.1, S11.2 | `04.1 Sweep-und-Peakhold`, `05.1 PSV_Software_II_Messablauf`, `11.2 Polytec-File-Access_Matlab` | 2023 bzw. 2021 | nur Stichworte (Peak-Hold, Auswertewerkzeuge, File Access) |
| **BEM** | `Windows Hilfedateien/Basic Engine Manual.chm` (Textauszug `in_progress/analysen/polytec-chm-text/basic-engine-manual/`) | mind. PSV 10.4 | nur `PolyMathLib/_Library.md` |

Folien werden mit der **PDF-Seitenzahl** zitiert (die Foliennummer im Folienfuß weicht teils ab, z. B. S11 PDF-Seite 25 trägt „#27“). Handbuchstellen mit der **gedruckten Seitenzahl** (Kap.-Seite), bei Bedarf mit PDF-Seite.

**Nicht gelesen / nicht ausgewertet (Lücken):**
- `Windows Hilfedateien/PsvPres_deu.chm` (Hilfe zum Präsentationsmodus) und `Psv_deu.chm`: es gab in der Sitzung kein Werkzeug zum Entpacken von CHM. Sie können Funktionen enthalten, die in den PDF-Handbüchern fehlen.
- Englische Handbücher (`Software Manual PSV.pdf`, `Software Manual PSV Desktop.pdf`) nicht gegengelesen; ebenso `Handbücher/nicht vorhandene Systeme/` (MSA, UHF, Stage) und die Einpunkt-/Hardwareunterlagen (VibroFlex, Kurzanleitung QTec-3D: Inhaltsverzeichnis gelesen, enthalten Sicherheit, Montage, Spezifikationen, keine Auswertung).
- Das separate Produkt „Strain Processor“ und die Software „PolyWave“ sind **nicht** dokumentiert; PolyWave wird nur als Name genannt (S05.1 PDF-Seite 25: „PSV Auswertesoftware, Signalprozessor, PolyWave, Daten exportieren“).
- Hinweis zur Handbuchlage: Das Auswertungshandbuch HB-A ist das richtige Dokument für „was kann die Auswertung“; HB-E ist die Erfassung (Messmodi, Fenster, Mittelung, Filter bei der Messung).

**Lizenz/Option laut Unterlagen:** Wo die Unterlagen eine Option nennen, steht sie in der Spalte „Option/Lizenz“. Fehlt dort eine Angabe, sagen die gelesenen Stellen **nichts** dazu (das heißt nicht „frei“). Welche Optionen auf dem Messrechner lizenziert sind, zeigt `Hilfe > PSV Info > Optionen` (HB-A S. 1-24, PDF 30); laut FA-B10 (Faktenliste 2026-11-02) sind u. a. TDD, ImpGeo und „Strain“ lizenziert (nicht erneut geprüft).

## 1 Signalverarbeitung (Erfassung und Nachbearbeitung)

| Nr. | Auswertung / Funktion | Fundstelle | Option/Lizenz |
|---|---|---|---|
| 1.1 | **Messmodi**: FFT (Standard), FastScan (Einzelfrequenz, Regression), Zeit (Zeitsignale statt Spektren), MultiFrame (Teilabschnitte von Motorzyklen) | HB-E S. 7-3 (PDF 211); FastScan HB-A S. 4-1 (PDF 117) | FFT: Standard. FastScan: Standard (PSV-B optional). Zeit: optional („Time Domain Data“, TDD, HB-E S. 7-34). MultiFrame: optional, nur PSV-H (HB-E S. 7-3, 7-36) |
| 1.2 | **Mittelung im Frequenzbereich**: keine, Amplitude (Betrag), komplex, Peak Hold; im Modus Zeit: Zeitmittelung (Mittelwert oder Median, mit Signal Enhancement Median). Regel: komplex bei Referenz/Trigger oder deterministischer Anregung, Amplitude bei stochastischer Anregung | HB-E S. 7-5 (PDF 213); TM Abschn. 6.1-6.4, S. 6-3 (PDF 33), 6-4 (PDF 34); S06 Folie 2, 5-7, 15-16; Peak Hold S04.1 | Standard (Peak Hold Einstellungen per Makro `PeakHoldSettings.bas`, HB-E S. 7-5) |
| 1.3 | **Fensterung** vor der FFT: Rechteck, Bartlett, Blackman Harris, Exponential, Flat Top, Kraft, Hamming, Hanning, Tapered Hanning; Parameter für Exponential, Kraft, Tapered Hanning (Standardwerte 4, 5 %, 10 %). Empfehlung je Anregung: Rechteck periodisch, Hanning Rauschen, Flat Top Sinus, Kraft/Exponential Impuls | HB-E S. 7-19/7-20 (PDF 227/228); HB-A S. 3-51 (PDF 87, Liste in `FFT`); S03 Folie 22-28; S06 Folie 12 | Standard |
| 1.4 | **Overlap-Analyse** (Überlappung) bei Mittelung ohne Trigger (nur bestimmte Hardware); Beispielwerte 2/3 bei Hanning, 3/4 bei Flat Top | HB-E S. 7-17 (PDF 225); TM Abschn. 13.7 (nur Inhaltsverzeichnis); S03 Folie 30-31 | Standard (Hardwareabhängig) |
| 1.5 | **Bandbreite, FFT-Linien, Von/Bis, Auflösung**: Abtastfrequenz 2,5 · Bandbreite, Messzeit = Linien/Bandbreite, Δf = 1/Messzeit; „Von/Bis“ schränkt den **angezeigten und ausgewerteten** Bereich ein, Linien bis 819 200. Eine Zoom-FFT im Sinn eines Frequenzumsetzens wird in den gelesenen Stellen **nicht** genannt | HB-E S. 7-16/7-17 (PDF 224/225); S06 Folie 10 | Standard |
| 1.6 | **Digitale Filter** vor der Auswertung: Tiefpass, Hochpass, Bandpass, Bandsperre mit Güte „sehr niedrig“ bis „sehr hoch“; **Integration/Differenziation** (1× integrieren, 1×/2× differenzieren) mit halber Abtastintervall-Verzögerung | HB-E S. 7-14/7-15 (PDF 222/223); TM Kap. 9 (nur Inhaltsverzeichnis) | Standard |
| 1.7 | **Trigger** (intern, extern) für phasenstabile Messung; **Phasenreferenz** (Ref 1-3) | HB-E S. 7-21 (PDF 229); S06 Folie 3, 13 | Standard |
| 1.8 | **Signal Enhancement (SE), Speckle Tracking, Tracking-Filter**: ähnlicher Rauschpegel an allen Punkten, Scan-Status „Optimal“, Nachmessen | HB-E S. 7-24 (PDF 232); S06 Folie 14-17; HB-A S. 4-2 (Status Optimal) | Standard |
| 1.9 | **Multi-Referenz (MIMO) mit Hauptkomponentenanalyse**: MIMO-FRF, Principal Inputs, mehrfache und virtuelle Kohärenz; mindestens M+2 Mittelungen bei M Referenzen; unkorrelierte Referenzen nötig | HB-A S. 3-30/3-31 (PDF 66/67); HB-E S. 7-10 (PDF 218); TM Kap. 8, S. 8-2 | Option **PCA** (HB-E S. 7-7, 7-10); TM nennt „PSV-S-PCA“ (S. 8-2) |
| 1.10 | **Signalprozessor-Funktionen für Zeitdaten** (siehe 3): FFT/IFFT, AFFT, AP, CP, COH, FRF, H1, H2 aus Zeitreihen mit Fenster, Überlappung, Mittelungszahl | HB-A S. 3-51 bis 3-55 (PDF 87-91) | Signalprozessor ist „optional“ (Option **SigPro**, HB-A S. 1-17/1-18, PDF 23/24); Zeitdaten selbst Option TDD |

## 2 Darstellungen und Anzeigen

Datensatz-Auswahl in dieser Reihenfolge: Domäne, Kanal, Signal/Funktion, Anzeigeart, 0-dB-Referenz, Frequenzband (HB-A S. 3-28, PDF 64).

| Nr. | Auswertung / Funktion | Fundstelle | Option/Lizenz |
|---|---|---|---|
| 2.1 | **Domänen**: FFT, Zeit, RMS (Effektivwert, Gesamtbandbreite beim Öffnen), **Terzen** (1/3-Oktavbänder, auch für FRF/H1/H2, Rundung nach DIN EN 60651) | HB-A S. 3-28/3-31 (PDF 64/67), 4-1, 4-12/4-17 (PDF 117/128/133); TM Abschn. 3.7, S. 3-9 | Standard |
| 2.2 | **Kanäle**: Vib, Vib X/Y/Z/3D (PSV-3D), Ref 1-3, Kombinationen (Vib & Ref 1, Ref 1 & Ref 2 …), benutzerdefiniert Usr, Usr X/Y/Z/3D | HB-A S. 3-29, 3-31 (PDF 65, 67) | Standard; Usr entsteht aus Signalprozessor/Import |
| 2.3 | **Signale/Funktionen**: Weg, Geschwindigkeit, Beschleunigung, Spannung; **FRF** (z. B. Geschwindigkeit/Spannung), **AP** (Autoleistung), **CP** (Kreuzleistung), **H1**, **H2**, **Kohärenz**, mehrfache/virtuelle Kohärenz (MIMO), Principal Inputs, **PSD**, **ESD** (PSD/ESD nur im Analysator) | HB-A S. 3-29 Tab. 3.1, S. 3-31 Tab. 3.2 (PDF 65/67); Definitionen TM Abschn. 3.3-3.5, S. 3-4 bis 3-7 | Standard; MIMO-Signale nur mit PCA |
| 2.4 | **Anzeigearten**: Amplitude, Amplitude [dB], Amplitude [dB(A)] (A-Bewertung nach EN 61672-1), Phase, Amplitude & Phase, Amplitude [dB] & Phase, Real, Imaginär, Real & Imag., Momentanwert, **Nyquist** (kein Cursor in Nyquist) | HB-A S. 3-30/3-31 (PDF 66/67), 3-10 | Standard |
| 2.5 | **0-dB-Referenz** je Größe, global oder je Datei | HB-A S. 2-2, 3-32 (PDF 32, 68) | Standard |
| 2.6 | **Auswertungsfenster**: Ansichten Messobjekt, Einzelner Scanpunkt, Gemitteltes Spektrum, Profil; Daten Banddaten/Punktdaten; 2D- und 3D-Ansicht, Parallel-/Perspektivprojektion, Blickrichtungen, Schnittebenen | HB-A S. 3-22 bis 3-27 (PDF 58-63), 3-6 bis 3-9, 3-33/3-34 (PDF 69/70); S11 Folie 5-8 | Standard; Videotextur nur mit **GeoPro** (HB-A S. 3-7) |
| 2.7 | **Darstellungsarten** der Daten: Fläche, Drahtgitter, Isolinien (Anzahl, Breite), Scanpunkte (mit Index), Pfeile, Statuspunkte; Falschfarben mit wählbarer **Farbpalette** (Standard Grün-Schwarz-Rot) und Legende; manuelle/automatische Skalierung des Z-Bereichs | HB-A S. 3-25/3-26 (PDF 61/62), 3-28 (PDF 64), 3-4/3-5 (PDF 40/41) | Standard |
| 2.8 | **Animation** (Momentanwerte): FFT/FastScan/MultiFrame am Peak des Frequenzbands oder am Cursor (Bedingung: Trigger oder Referenzsignal); Zeitmodus: Animation über wählbaren Zeitabschnitt; Vorwärts/Rückwärts, schneller/langsamer, Auslenkung hoch-/herunterskalieren (Faktor 20 mit Umschalttaste), mehrere Fenster gleichzeitig, Bildrate 10…, Standard 30 | HB-A S. 4-23 bis 4-29 (PDF 139-145), 2-4 (PDF 34); S11 Folie 9-10, 33-34 | Standard; Zeitmodus-Daten brauchen TDD |
| 2.9 | **Schwingungsrichtung** einzeln anzeigen (X, Y, Z einzeln oder kombiniert, PSV-3D); bei 1D-Daten Richtung nachträglich änderbar | HB-A S. 3-19 (PDF 55), 4-26, 4-11 (PDF 142, 127) | Standard |
| 2.10 | **Analysator** (xy-Diagramm): Cursor (einzeln, Differenz, Band, harmonisch), Zoom, Autoskalierung, logarithmische Abszisse, Kurven koppeln/überlagern, Bänder anzeigen, Cursorwerte kopieren; Mittelung mehrerer Frames einzeln anzeigbar | HB-A S. 3-10 bis 3-21 (PDF 46-57) | Standard; Audio-Wiedergabe der Signale nur mit Option **Audio** (S. 3-10) |
| 2.11 | **Profilschnitte** auf dem Messobjekt (Daten längs einer Linie), mit Animation | HB-A S. 4-21/4-22 (PDF 137/138); S11 Folie 24 | Standard |
| 2.12 | **Mehrere Messungen koppeln und gleichzeitig animieren**; Fenstereinstellungen kopieren/übernehmen | HB-A S. 1-21 (Fenster koppeln), 2-3; S11 Folie 30, 33-34 | Standard |

## 3 Berechnungen im Signalprozessor (tabellenartig, Formeln)

Der Signalprozessor ist ein Tabellenwerkzeug mit Zellbezügen (relativ/absolut), Daten per Einfügen (Kopie) oder Verknüpfen (Link) aus Scan-, Einpunkt- und MPV-Dateien; Ergebnis als `usr`-Datensatz zurück in die `.svd` (HB-A S. 3-44 bis 3-48, 3-61/3-62; S11.1 Folie 2, 8-10, 13-15). Dateien `*.spd` enthalten **nur Rechenvorschriften**, keine Daten (HB-A S. 3-64, PDF 100). **Option/Lizenz:** „optionaler Signalprozessor“, Option SigPro (HB-A S. 1-17/1-18).

| Nr. | Funktion(sgruppe) | Inhalt laut Handbuch | Fundstelle |
|---|---|---|---|
| 3.1 | Grundrechenarten | +, −, *, /, ^ für Skalare, Datensätze und Mengen | HB-A S. 3-49 (PDF 85), Tab. 3.3 |
| 3.2 | Dateizugriff | `CopyVibData`, `LinkVibData`, `LinkAcqData` (laufende Messung), `RelativePath` | HB-A S. 3-49 |
| 3.3 | Elementare Funktionen | Re, Im, Abs, Arg, ArgMin/ArgMax, Exp, Log, Ln, Sqrt, Sin/Cos/Tan, ASin/ACos/ATan, Sign, Deg/Rad, Round/Ceil/Floor, Card, Pi | HB-A S. 3-50 (PDF 86); S11.1 Folie 13 |
| 3.4 | Datenextraktion/Kombination | `Frame`, `Point`, `Points`, `Direction` (x/y/z), `Band`, `FrameUnion` (bis 10 Datensätze, max. 12 Frames, Vergleich desselben Punkts aus verschiedenen Messungen), `PointUnion`, `Make3D`, `BandUnion`, `DisplayUnion`, `ReIndex`, `Extract`, `ExtractX`, `Abscissa`, `NumValues`, `Resolution`, `Scale` (Achsen, Einheit, yScale, 0-dB-Referenz, Leistungsflag) | HB-A S. 3-50 bis 3-56 (PDF 86-92) |
| 3.5 | Transformation | `FFT` (25 … 1 048 576 Linien, Fenster aus Liste in 1.3), `IFFT`, `Integrate`, `Differentiate`, `Resample` | HB-A S. 3-51/3-52 (PDF 87/88) |
| 3.6 | Filter | `Filter` (Tief-/Hoch-/Bandpass, Bandsperre; Güte), `FilterCoeff`, `Transmission` | HB-A S. 3-52 (PDF 88) |
| 3.7 | Statistik | `Min`, `Max`, `Mean`, `StdDev` (ein Punkt, Skalar); `StatMin`, `StatMean`, `StatMax`, `StatStdDev` (über alle Punkte, Ergebnis Index 0); Mean auch komplex | HB-A S. 3-53 (PDF 89) |
| 3.8 | Spektralschätzung aus Zeitdaten | `AP`, `CP`, `COH`, `AFFT` (gemittelt, optional komplex), `FRF`, `H1`, `H2` mit Referenzdatensatz, Samplerate/Bandwidth (2,5 Standard), Linien, Mittelungen, Überlappung (%), Fenster | HB-A S. 3-53 bis 3-55 (PDF 89-91) |
| 3.9 | Berechnungsbeispiele | Differenziation/Integration im Frequenzbereich (Multiplikation/Division mit 2π·i·f); Mittelwert über Teilbereich; **spektrale Leistungsdichte** (`abs(A1)^2 / Resolution(A1)`); **MAC** aus zwei Bändern (Formel in Zellen; Polytec-Kriterium: MAC < 0,9 unterschiedlich, > 0,9 ähnlich, 1 gleich) | HB-A S. 3-58/3-59 (PDF 94/95) |
| 3.10 | Anwendungsbeispiele | **Komplex gemitteltes Spektrum** über alle Punkte (`=StatMean(A1)`); die Standardmittelung der Software über alle Punkte erfolgt dagegen **aus den Amplituden**, nicht komplex; FRF mit Referenzspektrum multiplizieren (Antwort in Originaleinheit); Zeitreihe integrieren mit Offsetabzug; Differenzmessung eines Punkts gegen alle anderen (`Point`, `ReIndex`, `StatMean`); FFT aus Zeitdaten mit Fensterwahl; RMS eines Frequenzbereichs; Filtern von Zeitdaten; Korrektur von Punkten im Wasser (Division durch 1,33); **Ergänzung der PSV-Daten mit Beschleunigungsaufnehmern** (`ReIndex`, `PointUnion`, `Make3D`; Voraussetzungen Geometrie, gleiche FFT-Parameter) | HB-A S. 3-67 bis 3-78 (PDF 103-114); S11.1 Folie 16-38 |
| 3.11 | Weitere | Funktionsassistent, Signalbeschreibung (Name, Achsen, Einheit, 0-dB), Suchen/Ersetzen in Formeln, Formeln speichern, Datei tauschen (`CopyVibData`-Pfad), neue Scandatei aus `.svd/.set/.txt/.ply/.obj/.stl/.atfx/.str/.unv` als Träger für Usr-Daten | HB-A S. 3-60 bis 3-66, 3-79 (PDF 96-102, 115) |

## 4 Peak-, Band- und Cursorauswertungen

| Nr. | Auswertung | Fundstelle | Option/Lizenz |
|---|---|---|---|
| 4.1 | **Frequenzbänder** manuell (Start/Ende auf FFT-Linien, Peakfrequenz und Bandbreite werden bestimmt) oder per Maus im Analysator; Bänder speichern/laden (`.fbd`, `.txt`, in `.svd`); Bänder zwischen Dateien kopieren; **Effektivwert (RMS) je Band** wird in der Datei gespeichert | HB-A S. 4-12 bis 4-18 (PDF 128-134), 5-14; S11 Folie 25-27 | Standard; Datei nur mit Bändern („ScanViewer“, kostenlos) ohne Einzelspektren möglich (HB-A S. 5-12; S11 Folie 27) |
| 4.2 | **Automatische Peaksuche** („Peaks finden“): minimale Amplitude, minimale Prominenz, relative Höhe zu Breite, minimaler Abstand, Einschränkung auf sichtbaren Bereich; legt Frequenzbänder an den Peaks an | HB-A S. 4-15/4-16 (PDF 131/132) | Standard |
| 4.3 | **Terzbänder** aus der Frequenzbanddefinition | HB-A S. 4-17 (PDF 133) | Standard |
| 4.4 | **Band-Cursor**: linker/rechter Wert, Minimum, Maximum, Mittelwert, RMS, Standardabweichung; **Peak-Anpassung** (Frequenzgang eines eindimensionalen harmonischen Oszillators, Methode der kleinsten Quadrate, auch komplexes Spektrum): f_max, Dämpfung („−3 dB“, volle Breite 3 dB unter dem Maximum), Gütefaktor Q = f_max/Dämpfung (Gl. 3.1), Dämpfungsgrad ζ = Dämpfung/(2·f_max) (Gl. 3.2, **nur für kleine Dämpfung gültig**), angepasste Kurve; für Spektren | HB-A S. 3-13/3-14 (PDF 49/50); S11 Folie 32 | Standard |
| 4.5 | **Harmonischer Cursor** (bis 12 Linien bei Vielfachen der Grundfrequenz) mit THD in % bzw. dB für einfache Spektren (nicht für Leistungsspektren, PSD, Mehrkanal) | HB-A S. 3-15 (PDF 51) | Standard |
| 4.6 | **Differenz-Cursor** (Differenz von Koordinaten), **gedämpfte Sinusanpassung** (Frequenz f, Abklingkoeffizient δ; nur Zeitsignale) | HB-A S. 3-12/3-13 (PDF 48/49) | Standard |
| 4.7 | **Cursor-Modus (Punktdaten)**: beliebige Frequenz aus dem vollständigen Spektrum wählen und an dieser Frequenz animieren/darstellen; Speicherbegrenzung (nur jede n-te Linie laden) | HB-A S. 4-19/4-20 (PDF 135/136) | Standard; nicht für Dateien nur mit Bändern, FastScan, Zeit |
| 4.8 | **Gemitteltes Spektrum** (aus den Amplituden aller Punkte; ungültige Punkte werden abgezogen) und **Einzelner Scanpunkt**; Speichern als `.pvd` | HB-A S. 3-67 (PDF 103), 4-7 (PDF 123), 5-13 | Standard |
| 4.9 | **Punktstatus und Datenaufbereitung**: Status Scan/Geometrie/Laserfokus/Interpolieren; Punkte ungültig/gültig setzen, nicht optimale Punkte ungültig, gesperrte Punkte interpolieren; **Interpolation** fehlender Punkte; **Filtern** (Median, dann Mittelwert über Nachbarpunkte; nur für die Darstellung und den ASCII-Export, nicht für UFF/ME’Scope/ATFX/File Access) | HB-A S. 4-1 bis 4-11 (PDF 117-127); S11 Folie 18, 28-29 | Standard |
| 4.10 | **Ausreißer auswählen**: Methoden Amplitude (Schwelle; Empfehlung 1,75 × Durchschnittsamplitude, bzw. 2 ×, wenn ein Punkt über 2 × liegt), 2D-Filter und 3D-Filter (Abweichung von gefilterten Daten, empfohlen 2 Standardabweichungen; räumliche Filtergröße 0,1) | HB-A S. 4-32 bis 4-34 (PDF 148-150) | Standard (3D-Filter nur mit 3D-Koordinaten) |
| 4.11 | **Punkte nachbearbeiten**: Indizes ändern, Verbindungen (Dreiecke) erzeugen, Geometriekomponenten mit Namen und Hierarchie | HB-A S. 4-35 bis 4-39 (PDF 151-155); S11 Folie 28-31 | Standard |
| 4.12 | **Kombinierte Dateien (Stitching)** mehrerer 3D-Messungen mit Auswahlregeln bei doppelten Indizes (gültig vor ungültig, optimal vor nicht optimal, geringerer Rauschpegel) | HB-A S. 3-35 bis 3-43 (PDF 71-79); S11 Folie 35-36 | Standard; Geometrie importiert nur mit **ImpGeo/GeoPro** (S. 3-35) |

## 5 Export, Import und Schnittstellen

| Nr. | Funktion | Fundstelle | Option/Lizenz |
|---|---|---|---|
| 5.1 | **Speichern**: Scan `.svd` (Einzelspektren aller Punkte, gemitteltes Spektrum, RMS über Gesamtbandbreite), Einpunkt `.pvd`, Signalprozessor `.spd`, Frequenzbänder `.fbd` | HB-A S. 5-11 bis 5-14 (PDF 167-170) | Standard |
| 5.2 | **ASCII-Export** (`.txt`, je Punkt bzw. Band eine Datei; exportiert die angezeigten, ggf. gefilterten/interpolierten Daten und Koordinaten) | HB-A S. 5-20/5-21 (PDF 176/177); S11 Folie 11-13 | Standard |
| 5.3 | **Universal File (UFF)**-Export für Modalanalyse-Software: Datensätze 151, 164, 2411 (Knoten), 2412 + 82 (Elemente, Trace Lines), 55 (Frequenzbänder), 58 und 58b (Punkte, binär) ; exportiert gemessene Rohdaten (nicht gefiltert/interpoliert); Index des Referenzpunkts, Richtung, Kanal wählbar (Vermeidung von Driving-Point-Dubletten); „Ungültige/Overrange-Punkte exportieren“ | HB-A S. 5-21 bis 5-24 (PDF 177-180) | Standard (MultiFrame-Dateien mit Option MultiFrame) |
| 5.4 | **ME’Scope-Export** (`.blk`, `.shp`, `.str`) | HB-A S. 5-26 (PDF 182) | Option **ExpME** |
| 5.5 | **ASAM ODS ATFX**-Export | HB-A S. 5-29 (PDF 185) | Option **ExpASAM** |
| 5.6 | **STL-Export** der Geometrie | HB-A S. 5-32 (PDF 188), 5-11 | Option **GeoWorks** |
| 5.7 | **WAV-Export** von Zeitsignalen/Spektren (inverse FFT, Resampling; Rechteckfenster, gültige Phase) | HB-A S. 5-25 (PDF 181) | Standard laut dieser Stelle; Wiedergabe: Option **Audio** |
| 5.8 | **Grafik**- (`.bmp, .png, .jpg, .tif, .gif`) und **Animationsexport** (`.gif, .mp4, .wmv`); Zwischenablage (Grafik, ASCII, Signalprozessor, Fenstereinstellungen) | HB-A S. 5-16 bis 5-19 (PDF 172-175). **Unstimmigkeit im Handbuch:** S. 4-26/4-29 nennt AVI und GIF, S. 5-17 nennt GIF, MP4, WMV | Standard |
| 5.9 | **Import** von UFF (`.unv/.uff/.asc`), ME’Scope5-Projekt (`.vtprj`, startet ME’Scope5), ME’Scope-Block (`.blk`), ASAM ATFX als `usr`-Datensätze/-Bänder, z. B. **Modalanpassungen aus ME’Scope** zum Vergleich mit den Originalspektren | HB-A S. 5-6/5-7 (PDF 162/163); S11 Folie 37 | Standard laut dieser Stelle (Geometrieimport: ImpGeo) |
| 5.10 | **Polytec File Access** (Lesezugriff auf `.svd/.pvd`, z. B. Matlab, Excel; Funktionen wie `GetPointData`, `GetXYZCoordinates`; „kein Dongle erforderlich“; Vorsicht bei geänderten Punktindizes) | S11.2 Folie 2-12; HB-A Verweis S. 3-29 | über Polytec Update, kein Dongle (S11.2 Folie 2) |
| 5.11 | **Basic Engine / Makros** (WinWrapBasic): Automatisierung der Auswertung; Bibliothek **PolyMathLib** mit `PeakFinder`, `PeakFit` (Frequenzgang eines eindimensionalen harmonischen Oszillators an Spektrum anpassen), `SignalProcessing`, `Statistics`, `GeometryProcessing` (u. a. Flächennormalen), `Transform3DProcessing`; `PolyBandsLib` (Bänder), `POLYDIGITALFILTERSLib` | HB-A S. 1-18, 1-24; BEM `PolyMathLib/_Library.md` | Standard laut den Stellen; Lizenzstatus nicht dokumentiert |
| 5.12 | **Modalparameter-Identifikation (MDOF)**: in den gelesenen Stellen **keine Funktion** gefunden. Die Unterlagen verweisen auf Fremdsoftware: FRF-Export für ein Modalanalyse-Softwarepaket wie Vibrants ME’Scope, um Modalparameter und Schwingformen zu bestimmen (sinngemäß, Original englisch: TM S. 8-3, PDF 47); UFF-Export „für die Verwendung in einer Modalanalyse-Software“ (HB-A S. 5-21); UFF-Import „macht Sinn, wenn man Messdaten mit Modalanalyse-Software bearbeitet“ (S11 Folie 37). Die Stelle HB-E S. 7-10 warnt, die gemessenen FRF seien nicht ohne Weiteres einem Multi-Referenzverfahren zuführbar (Hauptkomponentenanalyse, Option PCA) | siehe links | Fremdsoftware |

**Aussage zur Reichweite:** „Keine MDOF-Funktion in PSV“ ist hier ein **Fund durch Abwesenheit** in den gelesenen Stellen plus die ausdrücklichen Verweise auf Fremdsoftware, kein ausdrückliches „kann nicht“. Die CHM-Hilfen sind nicht gelesen (Lücke oben). Polytec-Webseiten (Treffer, nicht abgerufen) nennen „PolyWave“ für Curve Fitting und MAC; siehe Teil b/c.

## 6 Beobachtungen zu den Unterlagen (für die spätere fachliche Prüfung)

1. **Standard-Mittelung über alle Punkte erfolgt aus Amplituden** (HB-A S. 3-67); das in `.svd` gespeicherte „gemittelte Spektrum“ ist also nicht das komplexe Mittel. Ein Paket, das komplex mittelt, liefert ein anderes Ergebnis und muss das benennen.
2. **PSD-Konvention:** HB-A S. 3-59 rechnet PSD als `abs(A1)^2 / Resolution(A1)`, TM Abschn. 3.5 (S. 3-7) teilt AP-Werte durch **das Zweifache** der Auflösungsbandbreite. Ob das ein Konventionsunterschied (Spitzen- gegen Effektivwert, einseitig) oder Näherung ist, geht aus den gelesenen Stellen nicht hervor. Bildformeln des TM wurden nicht gelesen. Klärung durch den Experten.
3. **H1/H2/Kohärenz bei Mittelung:** TM S. 3-5: Die CP-Signale werden immer komplex gemittelt, AP sind reell, daher hängen H1, H2 und COH nicht von der Mittelungsart ab; ohne Mittelung ist die Kohärenz 1 und wird nicht angezeigt. Das betrifft die Auslegung der Daten (AP/CP je Punkt) direkt.
4. **Peak-Anpassung** liefert Dämpfung als Halbwertsbreite und ζ nur für kleine Dämpfung (HB-A S. 3-14). Die Anpassung ist eine SDOF-Anpassung je Cursorbereich, keine globale.
5. **MAC-Kriterium 0,9** (HB-A S. 3-59) ist eine Herstellerangabe zur Orientierung, keine Normvorgabe.
6. Die Versionen der Dokumente streuen (Handbücher 10.1, Theory Manual 9.1, Schulungen 2021-2023, Basic Engine mind. 10.4). Auf dem Messrechner ist PSV 10.x laut FA-B10 / Laborbuch; Abweichungen der Menüs sind möglich.
