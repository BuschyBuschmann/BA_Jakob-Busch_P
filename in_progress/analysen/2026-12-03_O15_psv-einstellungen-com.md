# O15: Welche PSV-Messeinstellungen sind per COM schreibbar?

Analysepaket O15 (read-only, 2026-12-03). Grundlage für R-090 (alle Einstellungen der neun Reiter), R-091 (.set oder komplett neu) und R-092 (Probe-Anregung). Kein Code geändert, nichts an PSV ausgeführt. Kein Oberflächenentwurf und kein Umsetzungsplan (folgen als eigene Pakete).

## 0 Kurzfassung

1. **Fast jede Einstellung der neun Reiter hat laut Polytec-Doku eine schreibbare COM-Property** (rw im Basic Engine Manual). Ausnahmen ohne belegten COM-Weg: **Fensterparameter** (Tapered Hanning, Kraft, Exponential), „Inv.“ am Kanal, „TEDS auslesen“ (Übernahme), Gate-Signal (AUX IN), „Signal begrenzen“ (Min/Max des Generators). Dazu kommen rein abgeleitete Anzeigen (Abtastfrequenz, Messzeit, Auflösung, Ist-Eckfrequenzen).
2. **Am Gerät bestätigt geschrieben ist nur ein kleiner Teil:** FFT-Bandbreite, Linien, Von, Bis (über den Validator), Mittelungsart und -anzahl, `Settings.Load`. Alles andere ist „laut Doku rw, am Gerät ungeprüft“. Gelesen am Gerät (23.11., T1) wurden Allgemein, Mittelung, FFT, Trigger, SE, 10 Kanalfelder und Generator (aktiv, Amplitude, Signalform-Typ).
3. **Die Whitelist gibt heute nur S1–S9 frei** (Verbinden, `Settings.Load/Save`, FFT-Validator, Mittelung, `ScanFileName`, `ScanEx`, `Stop`). Für R-090 fehlen Schreibrechte in sechs Gruppen, Leserechte für Vibrometer/FrontEnd und viele Einzelproperties, und ein Mechanismus, um Objekte (Signalform, Digitalfilter) per `Dispatch` zu erzeugen. Für R-092 fehlen `Start`, `GeneratorsOn`, Generator-Schreibrechte, Laser/Punktauswahl und die Live-Lesewege.
4. **Probe-Anregung ist per COM sehr wahrscheinlich machbar:** `GeneratorsOn = True`, `Start(ptcAcqStartContinuous)`, Polling, `Stop()`, `GeneratorsOn = False`. Das ist die belegte GUI-Reihenfolge ([HB] 1-5, 8-1, 8-12; [SCH] Folie 24; [COM] Folie 7), aber **nirgends als COM-Folge belegt**. Offen und sicherheitsrelevant: ob `Stop()` den Generator ausschaltet, ob `Start(Continuous)` ihn selbst einschaltet, ob `Start` den Laser einschaltet, und was `SteadyStateTime` bewirkt. Am Gerät zu prüfen, vor jeder Anregung.
5. **Das Qt-Framework reicht** (PySide6, Tabs, Formulare, Tabellen sind vorhanden). Der vorhandene `Editor` ist aber auf den 4-Schlüssel-Katalog zugeschnitten und nicht erweiterbar für Kanaltabellen, Abhängigkeiten und Bool/Enum-Felder; ein eigenes Reiter-Widget plus verallgemeinerter Parameterkatalog ist nötig.
6. **Bandbreiten-Stufenlogik und Rückleseprüfung sind wiederverwendbar**, aber nur die Prinzipien (Stufenliste vom Gerät, Soll/Ist mit `isclose`, Von/Bis-Rückprobe); die Umsetzung ist heute fest auf vier Schlüssel verdrahtet (`adapter.py:170`, `_setze_fft`, `steuerung.py:1702/1728`).

## 1 Belegstufen und Kürzel

| Kürzel | Quelle |
|---|---|
| [BEM] `Bibliothek/Objekt` | Basic Engine Manual (CHM), Textfassung `in_progress/analysen/polytec-chm-text/basic-engine-manual/<Bibliothek>/<Objekt>.md`; „rw“/„r“ steht dort als „Property type“ |
| [HB] Seite | Software Handbuch PSV (Version 10.1), gedruckte Seite; Reiterbeschreibung Kapitel 7.2 |
| [COM] Folie | `06_Automatisierung_via_COM.pdf` |
| [SCH] | Schulungsunterlage `05.1 PSV_Software_II_Messablauf.pdf`, Folie 24 |
| [LB] | Laborbuch/Versuchsdaten 2026-11-23 und 2026-12-03 (am Gerät, von Jakob bestätigt) |
| [I5], [I5F] | Berichte `2026-10-23_I5_com-referenz.md`, `…_I5F_fachpruefung-com-referenz.md` |
| Code | Pfad:Zeile unter `software/src/ldv_automation/` |

Spalte „Gerät“: **GS** = am Gerät geschrieben und zurückgelesen, **GL** = am Gerät gelesen, **–** = am Gerät nicht geprüft. PSV am Messrechner ist 10.4.0.1, die BEM-Hilfe beschreibt mindestens 10.4, das Handbuch ist Version 10.1 (Abweichungen möglich).
Spalte „WL“: heutiger Stand der Whitelist (`geraet/com/richtlinie.py`): **S** = schreibbar (mit S-Nummer), **L** = nur lesbar, **–** = weder noch.

Zugriffspfad: `app.Acquisition.ActiveProperties` → Gruppen `GeneralProperties`, `AverageProperties`, `ChannelsProperties.Item(i)` (1-basiert), `FftProperties`, `TriggerProperties`, `SignalEnhancementProperties`, `VibrometersProperties.Item(i)`, `GeneratorsProperties.Item(1)`, `FrontEndProperties` ([BEM] PSV/AcquisitionProperties). Am Gerät meldet `ActiveProperties` die Gruppen General, Average, Fft, Channels, Vibrometers, Generators, Trigger, SignalEnhancement, FrontEnd ([LB] Erkundung 2026-11-23, P1-6-eigenschaften).

## 2 Reiter für Reiter (A1)

### 2.1 Allgemein ([HB] 7-3 bis 7-7)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Messmodus | `Acquisition.Mode` (`PTCAcqMode`) | rw ([BEM] PSV/Acquisition~Mode) | GL (Fft) | L; Schreiben ausdrücklich verweigert (`richtlinie.py:653`) |
| Mittelung Art (Keine, Amplitude, Komplex, Peak Hold, Zeit) | `AverageProperties.Type` | rw (PSV/AverageAcqProperties) | GS (23.11. Test 1: Magnitude; Komplex aus .set gelesen) | S (S5) |
| Mittelung Anzahl | `AverageProperties.Count` | rw, 3 bis 10000, Untergrenze am Gerät offen | GS (3, 5, 10) | S (S5) |
| Automatisch Nachmessen | `GeneralProperties.AutoRemeasure` | rw; `IsAutoRemeasurePossible` r | GL (false) | L (Möglichkeit nicht gelesen) |
| Overrange: Vibrometerbereich anpassen | `GeneralProperties.AutoRemeasureAutoRange` | rw, braucht `AutoRemeasure` | GL (false) | L |
| Hauptkomponentenanalyse (MIMO) | `GeneralProperties.PrincipalComponentAnalysis` | rw; Option PCA nötig ([HB] 7-7) | GL (false) | L |

Properties ohne beschriebenes Feld im Reiter: `SaveTimeDataForScan` (rw, Lizenz TDD ungeklärt, P3-6), `RealSampleFrequency` (rw), `BandWidthExtension` (nur UHF). Nicht für R-090 vorgesehen; Schreiben nicht empfohlen.

Der Messmodus verändert die Reiterliste ([HB] 7-3): FastScan, Zeit und MultiFrame bringen andere Reiter. Vorschlag: R-090 auf Modus FFT festlegen (Entscheidung, siehe Abschnitt 9).

### 2.2 Kanäle ([HB] 7-7 bis 7-12)

Zugriff `ChannelsProperties.Item(i)` (1-basiert). Am Gerät 9 Kanäle: „Vibrometer 3D“ und „Reference 1 bis 8“ ([LB] 2026-11-23, Einstellungsstand).

| GUI-Feld | COM (`ChannelAcqProperties`) | Doku | Gerät | WL |
|---|---|---|---|---|
| Aktiv | `Active` | rw | GL | L |
| Ref | `Reference` | rw | GL | L |
| Index (Referenzpunkt) | `ReferencePointIndex` | rw, 1-basiert (BEM) gegen „0 wird ignoriert“ ([HB] 7-11): Bedeutung von 0 ungeklärt | – | – |
| Richtung | `DirectionOfVibration` (`PTCVibrationDirection`) | rw | GL (3D-Vektor 6, +Z 0) | L |
| Bereich | `InputRange` (V) | rw | GL; **Vibrometerkanal wirft „Der Kanal unterstützt keinen Eingangsbereich.“** | L |
| Kopplung | `InputCoupling` | rw | – | – |
| Impedanz | `InputImpedance` (Ω) | rw; nur bei Karte M2i.4961, nicht änderbar, wenn automatisch erkannt ([HB] 7-12) | – | – |
| IEPE | `ICPInput` | rw; schaltet automatisch auf AC um ([HB] 7-12) | – | – |
| Differenzeingang (kein Feld im HB) | `DifferentialInput` | rw | – | – |
| Größe | `Quantity` (`PTCPhysicalQuantity`) | rw | GL | L |
| Faktor | `Calibration` (SI je V) | rw; beim Vibrometerkanal automatisch je Messbereich ([HB] 7-12) | GL | L |
| Einheit | `Unit` | **r** | GL | L |
| Inv. | **keine Property gefunden** (Suche in `ChannelAcqProperties` und Container: nur Encoder-„inverted“) | – | Zeichen: Ref1 hatte „Inv.“ angehakt, gelesen `Unit = "m/s² / V"`, `Calibration = 987,91` ([LB] 2026-11-23, B3); Zusammenhang **[Einschätzung]** | – |
| Kanalname / Kurzname | `Name`, `ShortName` (≤ 4 Zeichen) | rw | GL (`Name`) | L (`Name`) |
| TEDS auslesen | nur `Hardware.TedsSensors` (String-Array, r); keine Methode zum Übernehmen gefunden | r | – | – |

Hinweise: `SignalDelay` ist rw, wird aber beim Vibrometerkanal aus dem Messbereich gesetzt ([HB] 7-26); nur lesen **[Einschätzung]**. Encoder-Properties sind nicht relevant. Pro Kanal können einzelne Properties Fehler werfen (siehe `InputRange` am Vibrometerkanal); der Adapter liest das schon tolerant (`adapter.py:864`, `__fehler`-Schlüssel), das Schreiben braucht dieselbe Logik.

### 2.3 Filter ([HB] 7-13 bis 7-16)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Filtertyp (Kein, Tief-, Hoch-, Bandpass, Bandsperre) | `ChannelAcqProperties.DigitalFilter` (`IDigitalFilter`); Typ wechselt man, indem man ein **neues** Filterobjekt zuweist (`DigitalFilterLowpass/Highpass/Bandpass/Notch/None`); „kein Filter“ = Zuweisung von `DigitalFilterNone` | rw ([BEM] PSV/ChannelAcqProperties~DigitalFilter, Beispiel in POLYPROPERTIESLib/ChannelAcqPropertiesContainer) | – | – |
| Güte (Sehr niedrig bis Sehr hoch 500) | `IDigitalFilter.Quality` (`PTCDigitalFilterQuality`, 0 bis 8) | rw (POLYDIGITALFILTERSLib) | – | – |
| Soll-Eckfrequenz(en) | `CutoffFreq` (Tief-/Hochpass), `CutoffFreq1/2` (Band, Sperre) | rw | – | – |
| Ist-Eckfrequenz(en) (Anzeige) | nicht gefunden | – | – | – |
| Int/Diff-Größe | `ChannelAcqProperties.IntDiffPhysicalQuantity` | rw; gleich `Quantity` = kein Filter | – | – |

Die ProgIDs der Filterobjekte stehen **nicht** im BEM (nur das VB-Beispiel mit `New`); ob und wie sie aus Python erzeugbar sind, ist **unbekannt, am Gerät zu prüfen** (Registry-Abfrage `PolyDigitalFilters.*`; die Typbibliothek ist am Messrechner registriert, [LB] typelibs.txt). Die Signalformen dagegen nennen ihre ProgID ausdrücklich („`PolyWaveforms.WaveformSine`“ usw.).

### 2.4 Frequenz ([HB] 7-16 bis 7-18)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Bandbreite | `FftAcqPropertiesValidator.Bandwidth`, Stufen aus `AvailableBandwidths` | rw, Einrasten | GS (6250 Hz, 4000 Hz, 5000 Hz; 5600 Hz still nicht übernommen, [LB]) | S (S3) |
| Von / Bis | `Validator.StartFrequency/EndFrequency` | rw; `GetMinMaxFrequencyRange` | GS (Von 0, Bis = BW am 03.12.) | S (S3) |
| FFT-Linien | `Validator.Lines`, Liste `AvailableLines` | rw | GS (400, 800) | S (S3); `AvailableLines` ist lesbar, wird nicht benutzt |
| Überlappung | `Validator.Overlap` / `FftProperties.Overlap`, Grenzen `GetMinMaxOverlap` (0/0 = nicht unterstützt) | rw; erscheint nur bei bestimmter Hardware ([HB] 7-17), wirkt nur mit Mittelung ohne Trigger | GL (0) | L (`FftProperties.Overlap`); Validator-`Overlap` und `GetMinMaxOverlap` fehlen |
| Verwendet (Linien zwischen Von und Bis) | abgeleitet | – | – | – |
| Abtastfrequenz, Messzeit, Auflösung (Anzeige) | `SampleFrequency` (rw laut BEM, abgeleitet), `SampleTime` r, `SampleResolution` r | – | GL (12500 Hz, 0,08 s, 12,5 Hz bei 5 kHz/400 Linien) | L |
| Abtastpunkte (nur MultiFrame) | `Samples` | rw nur MultiFrame | – | – |

Übernahme atomar über `FftProperties.FftAcqPropertiesValidator = v` (S3); `Validate()` (Prüfung ohne Wirkung) ist in der Whitelist nicht freigegeben. Gültigkeitsgrenzen liest das Gerät selbst; der Katalog prüft nur grob (`domaene/parameter.py:271`).

### 2.5 Fenster ([HB] 7-19 bis 7-20)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Funktion je Kanal (Rechteck, Bartlett, Blackman-Harris, Exponential, Flat Top, Kraft, Hamming, Hanning, Tapered Hanning) | `ChannelAcqProperties.WindowFunction` (`PTCWindowFunction` 0 bis 8) | rw; nur FFT, Zoom-FFT, MultiFrame | GL (0 = Rechteck) | L |
| Parameter (Tapered Hanning % der Messzeit, Kraft % der Messzeit, Exponential Quotient) | `WindowFunctionParams` (Double-Array) | **r** (BEM, Kanal und Container); kein Setter gefunden | – | – |
| RMS-Korrektur (Anzeige) | `WindowFunctionRMSCorrection` | r | – | – |

Die GUI-Standardwerte sind 10, 5 und 4 ([HB] 7-20). Ob nach `WindowFunction = …` diese Standardwerte in `WindowFunctionParams` stehen, ist **unbekannt, am Gerät zu prüfen** (Prüfpunkt P2-13 aus I5).

### 2.6 Trigger ([HB] 7-21 bis 7-23)

| GUI-Feld | COM (`TriggerAcqProperties`) | Doku | Gerät | WL |
|---|---|---|---|---|
| Quelle (Aus, Intern, Extern TTL, Analog) | `Source` | rw | GL (0 = Aus) | L |
| Flanke | `Edge` | rw | GL | L |
| Schwelle (% vom Eingangsbereich) | `Level` | rw, −99…99 % | GL | L |
| Pretrigger (% der Messzeit, negativ = Posttrigger) | `PreTrigger` (Grenzen `PreTriggerMin/Max`, `PreTriggerPossible`) | rw | GL | L (Grenzen fehlen) |
| Analoger Quellkanal | `AnalogSourceChannel` | rw | GL | L |
| Phase aus Übertragungsfunktion | `PhaseFromRef` | rw | GL (true) | L |
| Gate-Signal an AUX IN | **keine Property in `TriggerAcqProperties`**; `Application.DigitalPorts` (Gate/Aux In/Aux Out) ist ein anderer Mechanismus | – | – | – |

Bei unzulässiger Kombination schaltet PSV den externen Trigger **ohne Fehlermeldung** aus ([HB] 7-23): Zurücklesen ist Pflicht.

### 2.7 SE ([HB] 7-24 bis 7-25)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Aktiv je Kanal | `ChannelAcqProperties.SEActive` | rw | – | – (nicht in `KANAL_LESEN`, `richtlinie.py:428`) |
| Qualität (Schnell, Standard, Sehr gut) | `SEAcqProperties.Mode` (`PTCSignalEnhancementMode`: Fast 0, FastStandard 1, Standard 2, StandardBest 3, Best 4) | rw; Zuordnung der drei GUI-Stufen zu fünf Enumwerten ungeklärt | GL (0) | L |
| Speckle Tracking | `SEAcqProperties.SpeckleTracking` | rw; braucht SE am Vibrometerkanal | GL (false) | L |
| Maximale Anzahl Mittelungen (Anzeige) | nicht gefunden | – | – | – |

### 2.8 Vibrometer ([HB] 7-26 bis 7-29)

Zwei Wege, beide laut Doku rw, **welcher in der Erfassung wirkt, ist ungeklärt** ([I5] 2.5 „[ungeprüft]“):
- `VibrometersProperties.Item(i).VibControllerSettings` (`IControllerSettings`), `Save()`/`Load(xml)` mit **undokumiertem** XML-Format ([BEM] Polytec_IO_VibInterfaces/ControllerSettings).
- Live am Controller: `Acquisition.Infos.Vibrometers(1).Controllers(0).Settings` (rw, [BEM] IController).

Einstellungen darin (alle rw als Namensstrings, [BEM] QuantitySettings, FilterSettings):

| GUI-Feld | COM | Gerät | WL |
|---|---|---|---|
| Geschwindigkeit (Messbereich) | `QuantitySettings.Range` (Name des Bereichs); gültige Namen aus `IQuantity.Ranges`/`IDecoder` (r) | – | – |
| Trackingfilter, Hoch-, Tiefpass | `FilterSettingsCollection` → `FilterSettings.Range` (Typ per `FilterType`: Tracking 3, HighPass 1, LowPass 0) | – | – |
| Bandbreitenbereich, max. Geschwindigkeit (je nach Frontend) | `BandwidthRange`, `MaxVelocityRange` | – | – |
| Overrun-Modus, Clear-Modus (je nach Frontend) | `Overrun`, `DecoderClearMode` | – | – |
| Anzeigen (Max. Frequenz, 1 % Dämpfung, optimaler Bereich) | `IFilterRange.Cutoff/Passband`, `IBandwidthRange.Bandwidth`, `IQuantity.Readout/Overrange` (r) | – | – |

Für das PSV QTec 3D steuert eine Gruppe die drei Controller gemeinsam (`VibrometerGroups`, [BEM] PSV/VibrometerGroups); `Vibrometers.Count` war am Gerät 1 ([LB]). Die Geschwindigkeitsbereiche hängen von der Bandbreite ab ([HB] 7-26): Reihenfolge Bandbreite zuerst, danach Bereich. Nicht schreiben (nicht Teil der Reiter): `SensorHeadSettings.Dimmer/Illumination*/VideoCameraSettings`, `ServiceMode`, `PowerUp`. Die Whitelist kennt weder `VibrometersProperties` noch `HasVibrometersProperties` noch `Infos.Vibrometers`.

### 2.9 Generator ([HB] 7-30 bis 7-32, 8-11 bis 8-12)

| GUI-Feld | COM | Doku | Gerät | WL |
|---|---|---|---|---|
| Aktiv (alle Generatorkanäle) | `GeneratorsProperties.Item(1).Active`; Kanäle `ActiveChannels`, `MultipleChannels` (GUI kennt nur Kanal 1 oder alle, [BEM] ActiveChannels) | rw | GL (false) | L (`Active`) |
| Signalausgabe ein/aus (Menü Datenerfassung > Generator, F6) | `Acquisition.GeneratorsOn` | rw, ein Generator | GL (false) | L; Schreiben verweigert (`richtlinie.py:645`) |
| Signalform | `Generator.Waveform` (`IWaveform`); Typ wechseln = neues Objekt zuweisen (`Dispatch("PolyWaveforms.Waveform…")`, ProgIDs im BEM genannt); Polytec bestätigt „PolyWaveforms Type Library … wenn man die Art der Anregung ändern möchte“ ([COM] Folie 7) | rw | GL (Typ 0 = Sinus; `Name`, `Type` lesbar) | L (`Type`, `Name`) |
| Frequenz (Sinus, Dreieck, Rechteck, Rampe/Sägezahn) | `WaveformSine/Triangle/Square/Ramp.Frequency` (Hz) | rw | – | – |
| Sweep | `StartFrequency`, `EndFrequency` (Hz), `SweepTime` (s) | rw | – | – |
| Burst Chirp | `StartFrequency`, `EndFrequency`, `BurstStart/BurstLength` (Long) bzw. `…Ex` (Double), „in percent“ | rw | – | – |
| Burst Random | **`BurstStart/BurstLength` und `…Ex` (rw)**; Frequenzband aus Von/Bis | rw | – | – |
| Periodic Chirp, Pseudo Random, Weißes Rauschen | keine eigenen Parameter; Anregung nur zwischen Von und Bis ([HB] 7-31) | – | – | – |
| Benutzerdefiniert | `WaveformUserDefined.Frequency`, `Load(datei)`, `WaveformData` (Double-Array) | rw | – | – |
| Korrekturdatei Amplitude | `UseAmplitudeCorrection` (rw), `LoadAmplitudeCorrectionData(datei)`, `AmplitudeCorrectionData` | rw | – | – |
| Warten auf stationären Zustand | `SteadyStateTime` (s) | rw | – | – |
| Amplitude (V, Spitze, hochohmig) | `Amplitude` | rw | GL (1,0 V) | L |
| Offset (V) | `Offset` | rw; PSV ändert den Offset selbst, wenn Gl. 7.8 verletzt ist ([HB] 7-32) | – | – |
| Signal begrenzen (Min/Max) | **keine Property gefunden** | – | – | – |

Korrektur zu [I5] 2.5 und [I5F] m6: `WaveformBurstRandom` hat laut BEM sehr wohl Parameter (`BurstStart`, `BurstLength`, `BurstStartEx`, `BurstLengthEx`, rw; Datei POLYWAVEFORMSLib/WaveformBurstRandom.md); I5 und I5F nannten keine. Standard-Anregung des Projekts ist Pseudo Random (Entscheidung 2026-12-03); sie hat keine eigenen Parameter, braucht also nur Amplitude, Offset, Von/Bis.

`FrontEndAcqProperties.GeneratorAmplifierEnabled/Factor` (rw) wirkt auf den Ausgangspegel, ist aber im Handbuch (7.2.9) nicht als Feld des Reiters beschrieben: Zuordnung **unbekannt**, nur lesen und protokollieren. Die Abschlussimpedanz des Generators (50 Ω/hochohmig) ist per COM nicht lesbar ([I5F]); die tatsächliche Spannung am Shaker kann halb so groß sein wie eingestellt ([HB] 7-32).

## 3 Whitelist heute und Bedarf (A2)

### 3.1 Heute freigegeben (`geraet/com/richtlinie.py`, Default deny)

| Bereich | Lesen | Schreiben/Aufruf |
|---|---|---|
| Verbinden | `AcquisitionInstance.IsRunning`, `GetApplication` (S1, `True` nur mit `--start-psv`) | S1 |
| `Application` | `Version`, `Mode`, `SuppressMessagesForAutomation`, `WarningLevel`; Objekte `Acquisition`, `Settings` | nichts |
| `Settings` | – | `Load` (S2; nur `.set`, existiert, Maske aus Gruppen Acquisition, Alignment, APS, 2D, 3D; **ohne** Camera und Windows), `Save` (S9) |
| `Acquisition` | `State`, `Mode`, `ScanFileName`, `GeneratorsOn`, `ActiveProperties`, `Infos` | `ScanFileName` (S6), `ScanEx(ptcScanAll, ptcScanCapsNone)` (S7), `Stop` (S8, nur eigene Messung) |
| `AcquisitionProperties` | `Has…` für General, Average, Fft, Channels, Generators, Trigger, SE; die Gruppenobjekte dieser sieben | – |
| FFT | `FftProperties`: Bandwidth, Start-/EndFrequency, Lines, Overlap, SampleFrequency/Resolution/Time; Validator: AvailableBandwidths, AvailableLines, Bandwidth, Lines, Start-/EndFrequency | Validator: Bandwidth, Lines, Start-/EndFrequency; `FftProperties.FftAcqPropertiesValidator` (S3); direkt Bandwidth/Lines nur im Rückfall S4 |
| Mittelung | Type, Count | Type, Count (S5) |
| Allgemein, Trigger, SE | je 4, 6, 2 Properties | nichts |
| Kanäle | `Count`, `Item`; je Kanal 10 Properties (Name, Active, Reference, Quantity, Unit, InputRange, Calibration, DirectionOfVibration, WindowFunction, SignalDelay) | nichts |
| Generator | `Count`, `Item`; `Active`, `Amplitude`, `Waveform.Type/Name` | nichts |
| `Infos` | HasHardware/MeasPoints/Alignments; 9 Hardware-Properties; `MeasPoints.Count`; Abgleichstatus | nichts |

Schreibfreigaben prüfen zusätzlich den Kontext: `ProxyKontext.schreiben_erlaubt` (Trockenlauf und Messen), `messen_erlaubt` plus `messfreigabe`, `eigene_messung_aktiv` (`whitelist.py:183`; `adapter.py:364, 433`). Die NIE-Tests (`richtlinie.py:623`) verlangen heute die **Verweigerung** von `Acquisition.Start/Scan`, `GeneratorsOn`, `Generator.Active/Amplitude/Offset/Waveform`, `Waveform.Type`, `Acquisition.Mode`, `SetLaserOn`, `SetSelectedMeasPoints`: Für R-090/R-092 müssen die betroffenen Einträge gezielt geändert werden (eigene Entscheidung, nicht „aufweichen“).

### 3.2 Zusätzlich für R-090

| Bedarf | Inhalt |
|---|---|
| Schreibrechte (neu, je mit S-Nummer, Begründung, Wertprüfung, Test) | Allgemein: `AutoRemeasure`, `AutoRemeasureAutoRange`, `PrincipalComponentAnalysis`; Kanäle: `Active`, `Reference`, `ReferencePointIndex`, `DirectionOfVibration`, `InputRange`, `InputCoupling`, `InputImpedance`, `ICPInput`, `Quantity`, `Calibration`, `Name`, `ShortName`, `IntDiffPhysicalQuantity`, `SEActive`, `WindowFunction`, `DigitalFilter`; Trigger: 6 Properties; SE: `Mode`, `SpeckleTracking`; FFT: Validator-`Overlap`; Vibrometer: `QuantitySettings.Range` usw., `FilterSettings.Range`; Generator siehe 3.3 |
| Leserechte (neu) | `HasVibrometersProperties`, `VibrometersProperties`, `Infos.Vibrometers/Controllers/Quantities/Filters/Decoders` (Bereichsnamen, Grenzen); `HasFrontEndProperties` (nur lesen); Kanal: `ShortName`, `Type`, `ReferencePointIndex`, `InputCoupling`, `InputImpedance`, `ICPInput`, `DifferentialInput`, `IntDiffPhysicalQuantity`, `DigitalFilter`+Filtereigenschaften, `SEActive`, `WindowFunctionParams`, `WindowFunctionRMSCorrection`, `VibrometerIndex`; Trigger: `PreTriggerMin/Max/Possible`; Allgemein: `IsAutoRemeasurePossible`; Validator: `GetMinMaxFrequencyRange`, `GetMinMaxOverlap`, `Validate`; `Hardware.TedsSensors` |
| Objekterzeugung | Heute nur `PSV.AcquisitionInstance` als Einstieg (`richtlinie.py:611`). Für Digitalfilter und Signalformen: weitere ProgIDs (`PolyWaveforms.*`; Filter: ProgID unbekannt) mit eigenem Typnamen und der Regel „nur als Wert einer freigegebenen Property“ (`WhitelistProxy._roh` entpackt Proxys schon, `whitelist.py:316`) |
| Werteprüfung | Enum- und Bereichsprüfungen je Property aus dem Katalog; Grenzen vom Gerät (Stufenlisten, `AvailableLines`, Bereichsnamen), nicht erfunden |
| Betriebsart | Schreiben bleibt an `schreiben_erlaubt` (Trockenlauf, Messen) und „Zustand gestoppt“ gebunden; zusätzlich Voraussetzung `SuppressMessagesForAutomation` (`adapter.py:433`) |

Am Gerät beobachtet ([LB] 2026-11-23, Test 1): Solange der Einstellungsdialog in PSV offen ist, scheitern Schreibzugriffe („Einstellungen … gesperrt“). Die Oberfläche braucht dafür eine verständliche Meldung.

### 3.3 Zusätzlich für R-092 und die Generator-Reiter (nach Nutzerentscheidung)

Vorgabe: Schreibzugriff auf den Generator nur bei aktiver Probe-Anregung bzw. Messung, nicht im Leerlauf; Service-/Kalibriermethoden bleiben verboten.

| Bedarf | Inhalt |
|---|---|
| Neuer Kontextzustand | analog `messfreigabe`/`eigene_messung_aktiv`: z. B. „Anregungsfenster offen“, gesetzt nur von Probe-Anregung und Messung (nie von der Oberfläche direkt), mit Ablauf bei `Stop`, Fehler oder Verbindungsverlust |
| Schreibrechte, nur im Anregungsfenster | `Generator.Active`, `Amplitude`, `Offset`, `SteadyStateTime`, `Waveform` (+ Parameter der Signalform-Objekte), `UseAmplitudeCorrection`, `Acquisition.GeneratorsOn`; Amplituden-Obergrenze als harte Wertprüfung aus O16 (**Wert fehlt**; Code bleibt gesperrt, bis O16 geklärt ist) |
| Aufrufe | `Acquisition.Start(ptcAcqStartContinuous)` (nur Wert 1, Zustand Stopped davor, nur im Anregungsfenster), `Stop` (heute nur „eigene Messung“: auch für die eigene Probe-Anregung erweitern), Lesen `GetSignalAmplitudes`, `Infos.…SignalLevel`, ggf. `PointDomains`/`GetData` für die Live-Anzeige |
| Punkt und Laser | `GetSelectedMeasPoints` (lesen), `SetSelectedMeasPoints` (fährt den Laser, nicht während einer Messung), `GetLaserOn`, `SetLaserOn`; Laserregeln sind offen (TODO) |
| Weiter verboten | `Acquisition.Scan` (ohne Ex), andere Scanmodi, `ScanHeadControl.Write…` (nie), `Alignment*.Calculate`, `PositionDevice`, `DigitalPorts` |

Folgeeffekt: `ablauf/geraetestand.py:55-77` („Generator unbedenklich“) und der Startdialog (S5 in SK-3) müssen den Generatorzustand weiter zuverlässig lesen; ein selbst gesetzter Generator wird dort „bedenklich“ und muss über die Anregungsfreigabe der Messung erklärt werden (R-081).

## 4 Nicht schreibbare Einstellungen und Konsequenz (A3)

| Einstellung | Befund | Konsequenz |
|---|---|---|
| Fensterparameter (Tapered Hanning, Kraft, Exponential) | nur `WindowFunctionParams` (r); kein Setter | Funktion wählbar, Parameter **nur über .set** (laden) oder GUI; in Oberfläche und Skript nur Anzeige, Wert zurücklesen und protokollieren; Hammer-Anwendung (Kraft-, Exponentialfenster) hängt davon ab |
| „Inv.“ am Kanal | keine Property gefunden | Polarität (Ref1, Frage M8) nur über .set/GUI oder indirekt über `Calibration`; ob `Calibration` mit „Inv.“ zusammenhängt, am Gerät prüfen (Unit bleibt r); bis dahin nur lesen und im Protokoll festhalten |
| TEDS-Übernahme | nur `TedsSensors` lesbar | Richtung/Größe/Faktor manuell setzen (alle rw) oder TEDS in PSV auslesen; nicht automatisierbar |
| Gate-Signal AUX IN | keine Property | nur .set/GUI; entfällt für die Software, im Messprotokoll als manuelle Angabe |
| „Signal begrenzen“ Min/Max | keine Property | **bedeutsam für R-092/O16**: die PSV-eigene Amplitudenbegrenzung ist per COM weder lesbar noch setzbar; die Grenze muss in unserer Software erzwungen werden (Whitelist-Wertprüfung), PSV-Grenze nur als Hinweis |
| Abtastfrequenz, Messzeit, Auflösung, Verwendet, Ist-Eckfrequenzen, max. Mittelungen, Einheit | abgeleitet bzw. r | nur Anzeige, zurücklesen (Prüfwerte wie in der Bandbreitenprüfung) |
| Abschlussimpedanz Generator, Verstärkung Shaker, Lagerung | nicht per COM | manuelles Protokoll (Versuchsplanung) |
| Messpunkte, 3D-Abgleich, Optik/Kamera, Fenster-Layout | nicht Teil der neun Reiter; Schreiben nur im Dateikontext/interaktiv | „komplett neu“ (R-091) heißt: nur die Erfassungsparameter (Maske Acquisition); Messpunkte und Abgleich stehen im aktuellen PSV-Zustand oder kommen aus einer .set |
| Vibrometer-Controllereinstellungen | beide Wege rw, Wirkung in der Erfassung ungeklärt; XML-Format undokumentiert | zuerst Lesen und Schreiben am Gerät prüfen (Abschnitt 8); bis dahin nur .set |
| Frequenzbänder | nicht in .set | irrelevant für die Reiter |

**R-091 .set oder komplett neu:** Eine .set enthält Erfassungsparameter, Scanpunkte, Abgleich, Optik und Fensteranordnung ([HB] 10-4, 10-10; [I5] 2.4). Ohne .set fehlen Scanpunkte und Abgleich im Kern: `Messung.einstellungsdatei` muss optional werden (`domaene/eintraege.py:114` erzwingt heute Text), `_vorpruefung` (`steuerung.py` „Einstellungsdatei hat nicht die Endung .set“) und der Messprotokoll-Hash entsprechend. Ein Nachweis-.set per `Settings.Save` ist freigegeben (S9), entsteht aber über die Oberfläche bisher nicht ([LB] 2026-11-23).

## 5 Probe-Anregung per COM (A4)

### 5.1 Belegte GUI-Folge (Vorbild)

- [SCH] Folie 24: Messeinstellungen definieren, Generator/Anregung aktivieren, Dauermessung starten, Aussteuerung an kritischen Punkten kontrollieren, ggf. Messbereich und Anregeamplitude anpassen, Scan starten.
- [HB] 1-5: erst Signalausgabe über Menü Datenerfassung > Generator, dann Dauermessung; Stopp über Datenerfassung > Stopp. [HB] 8-12: „Um die Signalausgabe … zu starten (stoppen)“ über dasselbe Menü (F6); „Beim Scannen startet die Signalausgabe automatisch.“ Für Einpunktmessungen steht dieser Automatismus **nicht** im Handbuch.
- [HB] 8-1: Dauermessung wiederholt Einzelmessungen bis zum manuellen Stopp; „Alle Laser, die Sie aktiviert haben, werden eingeschaltet“; nur die letzte Einzelmessung ist speicherbar. Die GUI öffnet beim Start einen Analysator ([HB] 9-2).
- [HB] 8-10: Stopp einer Einpunktmessung: weniger als 3 s Restzeit werden zu Ende gemessen, sonst abgebrochen; bei langen Messzeiten verzögert sich also das Ende bzw. der Abbruch.

### 5.2 COM-Bausteine

| Schritt | COM | Beleg | Stand |
|---|---|---|---|
| Generator konfigurieren | `Generator.Active`, `Waveform`, `Amplitude`, `Offset`, `SteadyStateTime` (Abschnitt 2.9) | [BEM] | Schreiben am Gerät ungeprüft |
| Messpunkt | `Acquisition.GetSelectedMeasPoints` (lesen) oder `SetSelectedMeasPoints([nr])` (Laser fährt, nicht während einer Messung) | [BEM] PSV/Acquisition | ungeprüft; Laserregeln offen |
| Signalausgabe ein | `Acquisition.GeneratorsOn = True` | [BEM] PSV/Acquisition~GeneratorsOn („only a single generator“); [COM] Folie 7 „zum bloßen Aktivieren des Generators … GeneratorsOn“ | Zuordnung zum GUI-Schalter F6 ist **[Einschätzung]**; GL: `GeneratorsOn` false |
| Dauermessung starten | `Acquisition.Start(ptcAcqStartContinuous = 1)`; `Stopped` davor prüfen | [BEM] PSV/Acquisition~Start, PTCAcqStartMode | ungeprüft (I5 P1-7 prüft nur `Single` ohne Generator) |
| Zustand | `State == ptcAcqStateContinuous (2)`; Event `AcqStateChanged` oder Polling | [BEM] PTCAcqState | ungeprüft |
| Live-Aussteuerung | `Acquisition.GetSignalAmplitudes(kanalindizes)` (% vom Maximalpegel, 1-basiert, Vib3D = Top/Left/Right); optischer Pegel `…SensorHeads(0).SignalLevel` (%); Overrange `IQuantity.Overrange` | [BEM] | ungeprüft |
| Live-Signal | `Acquisition.GetData(display)` mit `PointDomains…Displays`; Beispielmakro `RemoteAcquisition.bas` (liegt am Messrechner, nicht im Repo); „Instanz vor neuer Erfassung freigeben“ | [BEM] PSV/Acquisition~GetData | ungeprüft; Verhalten im Dauerbetrieb offen |
| Stopp | `Acquisition.Stop()` („Stops a measurement“), danach `State == Stopped` abwarten | [BEM] | ungeprüft |
| Signalausgabe aus | `Acquisition.GeneratorsOn = False`, danach lesen und prüfen | – | nötig, falls `Stop` den Generator nicht abschaltet (Handbuch kennt für Dauermessung keine automatische Abschaltung) |
| Keine Datei | `Start` ohne `ScanFileName`/`ScanEx` erzeugt keine .svd (Einpunktmessung, „can only save the last single measurement“) | [HB] 8-1 | Verhalten am Gerät bestätigen (keine Dialoge bei `SuppressMessagesForAutomation`) |

**Nicht belegbar, am Gerät zu prüfen (vor jeder echten Anregung, in dieser Reihenfolge):**
1. Schaltet `Stop()` den Generator ab? Bleibt die Ausgabe aktiv, steht der Shaker weiter unter Spannung.
2. Startet `Start(Continuous)` den Generator selbst, wenn `Active = True` (wie `ScanEx`, [HB] 8-3), oder nur mit `GeneratorsOn`?
3. Schaltet `Start` den Laser ein (GUI: ja), oder muss vorher `SetLaserOn` laufen?
4. Wirkt `SteadyStateTime` auch bei der Dauermessung (Verzögerung der Erfassung)?
5. Verhalten von `GetData`/`GetSignalAmplitudes` während der laufenden Dauermessung und gleichzeitigem Polling.
6. Bleibt `GeneratorsOn = True` nach Verbindungsabbruch oder Prozessende der Software bestehen? (Siehe Risiko 4.)
7. Rückschreibverhalten: Rastet `Amplitude` ein? Ändert PSV `Offset` still ([HB] 7-32)?

### 5.3 Risiken (Auswahl)

| Nr | Risiko | Gegenmaßnahme im Konzept |
|---|---|---|
| 1 | Der Gerätestand liefert **1,0 V Amplitude** ([LB] T1). Wird `GeneratorsOn` ohne vorheriges, geprüftes Setzen der Amplitude eingeschaltet, geht dieser Wert an den Shaker | Amplitude und Offset vor `GeneratorsOn=True` schreiben, zurücklesen, gegen O16-Grenze prüfen; sonst keine Ausgabe |
| 2 | `Stop` lässt den Generator an (Frage 1) | zwingend `GeneratorsOn=False` danach, zurücklesen; bei Abweichung Fehler und Alarmmeldung |
| 3 | Software hängt oder bricht während der Anregung ab | Wächter wie bei Scan (`haengender_aufruf_seit_s`), `finally` mit Stopp und Generator aus; Lesen des Zustands beim nächsten Verbinden bleibt (Generator-„unbedenklich“-Prüfung) |
| 4 | Generator läuft nach Prozessende weiter | am Gerät prüfen (Frage 6); Sperrdatei-Mechanismus (SK-2) kennt die Betriebsart nicht |
| 5 | Abschluss 50 Ω halbiert die Spannung, Verstärker/Faktor nicht lesbar | im Protokoll als manuelle Angabe, Grenze O16 als Spannung am Ausgang der Software angeben |
| 6 | Laser fährt zum gewählten Punkt, Laser an | Laserregeln (offen) vor Freigabe klären; bevorzugt Punkt in PSV wählen und nur lesen, falls Entscheidung so fällt |
| 7 | Überlagerung mit manueller Bedienung (Dialog in PSV offen, „Einstellungen gesperrt“) | Zustand prüfen, verständliche Meldung, nie Ausgabe bei unklarem Zustand |
| 8 | Dauermessung mit langer Messzeit: Stopp dauert bis zu 3 s plus Messzeit | Statusanzeige, Zeitlimit-Schutz (`stop_frist_s` aus der Steuerung wiederverwenden) |

**Nutzerentscheidung noch offen:** „Generator nur bei aktiver Probe-Anregung bzw. Messung schreibbar“ ist so gelesen: das Anregungsfenster wird von Probe-Anregung und Messung geöffnet; Schreiben der Generator-Parameter und `GeneratorsOn` geschieht nur darin, Reihenfolge Parameter, Rücklesen, Prüfung, dann Ausgabe. Ob zusätzlich Amplituden-Nachstellen **während** laufender Ausgabe erlaubt sein soll („Ggf. Anregeamplitude anpassen“, [SCH] Folie 24), ist offen (Abschnitt 9).

## 6 Reicht das GUI-Framework? (A5)

Kurz: **Technologie ja, vorhandener Editor nein.**
- Vorhanden und tragfähig: PySide6 6.11.3 (`pyproject.toml:16`), `QTabWidget` (Hauptfenster „Messen/Auswerten“, `hauptfenster.py:478`; Tabellen in `auswerten_reiter.py:1005`), `QFormLayout`, `QScrollArea`, `QStackedWidget`, `QTableWidget` (`animation_tabelle.py`), Design-Tokens, Hinweisband, Dialoge, Abfrage des Zustandsbilds über die Qt-freie Fassade (`gui/fassade.py`), Tests mit pytest-qt (Marker `gui`).
- Nicht ausreichend: `editor.py` (875 Zeilen, Klasse `Editor`) baut die Zeilen aus `ParameterSpec` (Typen int/float/str, `erlaubt` für Auswahl), mit Sonderfall `fft.bandbreite_hz` fest verdrahtet (`editor.py:54, 84`). Es fehlen: Bool (`ParameterSpec.pruefe` weist `bool` ab, `parameter.py`), Kanal- und Filtertabellen (je Kanal), Abhängigkeiten (Bandbreite, Linien, Von/Bis, Vibrometerbereiche), Anzeigefelder (nur Lesen), Zustand „nicht verfügbar/Fehler je Feld“, Dialog „PSV-Einstellungsdialog offen“. Die Parameter fließen flach in `Messung.parameter` (`dict[str, ParameterWert]`), ein Kanalschlüssel wie `kanal.1.aktiv` ist als flacher Schlüssel möglich, aber der Adapter kennt heute nur vier Schlüssel (`adapter.py:170`).
- Empfehlung (kein Entwurf): eigenes Reiter-Widget (neun Seiten, datengetrieben aus einem erweiterten Katalog) statt Aufbohren des `Editor`; Katalog um Typen, Enum-Abbildung, Stufenlisten und Abhängigkeiten erweitern; Simulator (`geraet/simulator.py`) für alle neuen Properties erweitern, weil Tests ohne Hardware laufen müssen.

## 7 Wiederverwendbarkeit R-011 und Rückleseprüfung (A6)

Wiederverwendbar (Prinzip und Code):
- `domaene/parameter.py`: `ParameterSpec.pruefe`, `stimmt_ueberein` (Ganzzahl und Text exakt, Float `isclose(rel_tol=1e-9, abs_tol=0)`), `ist_stufe`, `Parameterkatalog.registrieren` (der Katalog ist erweiterbar, laut Modulkopf „offener Punkt O3“). Neue Schlüssel lassen sich ohne Änderung der Domäne registrieren.
- Stufenlogik: `GeraeteInfo.bandbreiten_stufen_hz`, gelesen beim Verbinden (`adapter.py:601`), Prüfung in `_setze_fft` (`adapter.py:737`), `Sitzung._bandbreiten_probleme` (`sitzung.py:1131`), Editor-Kombination (`editor.py:162`). Die Regel „nur Werte, die das Gerät meldet“ gilt sinngemäß für `AvailableLines`, Vibrometer-Messbereiche und Filterbereiche; `Validator.GetMinMax…` liefert Grenzen.
- Rückleseprüfung: `steuerung.py:1456-1475` (Sollwerte setzen, `lies_parameter`, `_vergleiche` Zeile 1702, Fehler „Abweichung beim Zurücklesen“), `_pruefe_frequenzbereich` (Zeile 1728, Von/Bis-Rückprobe), `einstellungsstand_zu_dict` und das Messprotokoll (Soll/Ist-Zeilen in `geaenderte_parameter`, Schema 3). `lies_einstellungsstand` liest bereits fft, mittelung, allgemein, trigger, se, kanaele, generator (`adapter.py:813`). Am Gerät erprobt (03.12.): Soll = Ist für Bandbreite, Von, Bis, Mittelung.

Nicht ohne Umbau übertragbar:
- `_PARAMETER` (4 Schlüssel, `adapter.py:170`) und `lies_parameter` (nur int/float/Mittelungsart) sind hartcodiert; nötig ist eine Zuordnung Schlüssel → (Gruppe, Property, Konverter, optional Kanalindex, Staging über Validator ja/nein).
- `_vergleiche` nutzt `KATALOG` direkt (globaler Katalog, nicht der der Sitzung) und `ParameterSpec`; Bool und Enum müssen gleich behandelt werden. Werte, die PSV still ändert (Offset, Trigger aus, 5600 Hz), erkennt das Rücklesen nur, wenn jede geschriebene Property auch gelesen wird: Der Lesepfad muss deshalb zu jedem Schreibrecht passen (Testregel: kein Schreibrecht ohne Leserecht).
- Reihenfolgeabhängigkeiten (Bandbreite vor Linien vor Von/Bis; Bandbreite vor Vibrometerbereich; Modus vor allem) und Staging: Nur FFT und Zeit haben Validatoren; Kanal, Trigger, SE, Generator, Vibrometer schreiben direkt und nicht atomar. Teilzustand bei Fehler: nach dem Fehler zurücklesen und den Gesamtzustand protokollieren.
- Das Ziel „komplett neu“ braucht einen Anfangszustand: Einstellungen werden auf den aktuellen PSV-Stand geschrieben; für Reproduzierbarkeit sollte ein vollständiger Ist-Stand (alle Reiter) nach dem Setzen gelesen und protokolliert werden (Grundlage ist `EinstellungsStand`).

## 8 Prüfliste für den Messrechner (nicht ausgeführt, Vorschlag für das Prüfpaket)

Reihenfolge nach Risiko; erst Lesen, dann Schreiben bei **Generator aus und Shaker getrennt**, zuletzt Anregung. Nichts gilt als bestanden, bevor Jakob es bestätigt.

| Nr | Prüfung | Beantwortet |
|---|---|---|
| V1 | Alle fehlenden Properties der Abschnitte 2.2 bis 2.9 **lesen** (Kanalrest, Trigger-Grenzen, `SEActive`, Vibrometer-Controller, Generator `Offset`/`SteadyStateTime`/`ActiveChannels`, `WindowFunctionParams`, Filter) | Verfügbarkeit je Kanal, Fehlertexte, Enum-Werte |
| V2 | Vibrometer: Bereichsnamen und Filterbereiche lesen; Schreiben von `QuantitySettings.Range` und `FilterSettings.Range` an beiden Wegen (Properties und Controller), danach in PSV und per Rücklesen prüfen | welcher Weg wirkt in der Erfassung; XML-Format |
| V3 | Schreiben Kanal, Trigger, SE, Allgemein je eine Property mit Rücklesen und Zurücksetzen (PSV-Ausgangsstand zurückladen) | rw am Gerät, Einrasten, stilles Ändern, Fehlertexte |
| V4 | `WindowFunction` setzen, `WindowFunctionParams` lesen; Filterobjekte erzeugen (ProgID per Registry), Filter zuweisen | Fensterparameter-Standard, Filter-ProgID |
| V5 | „Inv.“: Kalibrierfaktor und Unit lesen bei Inv. an/aus (in PSV schalten) | Zusammenhang Inv./Calibration |
| V6 | Generator (nur lesen und schreiben bei `GeneratorsOn = False`, Shaker getrennt): `Amplitude`, `Offset` (Gl. 7.8 verletzen: ändert PSV den Offset?), `Waveform` mit `Dispatch("PolyWaveforms.WaveformPseudoRandom")` | Einrasten, Offsetänderung, ProgID-Erzeugung aus Python |
| V7 | Anregung erst nach Freigabe O16: kleinste Amplitude, Shaker getrennt, Oszilloskop/Messkanal; Fragen 1 bis 7 aus Abschnitt 5.2 | Start/Stopp-Verhalten des Generators |

## 9 Annahmen und Rückfragen

Annahmen: (A-1) Gemeint sind die neun Reiter im Messmodus FFT; FastScan, Zeit, MultiFrame, Zoom-FFT und UHF-spezifische Felder sind nicht Teil von R-090. (A-2) „Schreibbar“ heißt hier: rw laut BEM und ohne Doku-Hinweis auf Einschränkung; ohne Geräteprüfung ist das nur „laut Doku“. (A-3) `GeneratorsOn` entspricht dem GUI-Schalter Signalausgabe (F6) und `Generator.Active` dem Kästchen „Aktiv“ ([Einschätzung] aus [BEM], [COM] Folie 7, [HB] 7-30, 8-12). (A-4) Das Handbuch 10.1 gilt sinngemäß für PSV 10.4.

Rückfragen (alle nicht blockierend für diesen Bericht; die ersten drei vor dem Plan):
1. **Messmodus:** R-090 auf FFT beschränken (Vorschlag), oder auch FastScan/Zeit/MultiFrame? (Auswirkung: Reiterliste, Zahl der Properties.)
2. **Messpunkt der Probe-Anregung:** in unserer Oberfläche wählen (`SetSelectedMeasPoints`, Laser fährt und geht an) oder in PSV wählen und nur lesen (`GetSelectedMeasPoints`)? (Auswirkung: Laserschreibrechte und Laserregeln.)
3. **Generator-Schreibrecht:** nur beim Start der Probe-Anregung/Messung vor `GeneratorsOn` (Vorschlag), oder auch Amplitude-Nachstellen bei laufender Ausgabe? (Auswirkung: Wirkungsbereich des Anregungsfensters.)
4. Vibrometer-Reiter: reicht Messbereich und Trackingfilter (Frontend PSV-F-600-3D laut [HB] 7-26), oder alles, was `FilterSettings`/`QuantitySettings` zeigen?
5. Fensterparameter (Hammer, Kraft/Exponential) nur über .set: ausreichend für die Bachelorarbeit? Sonst Anfrage an Polytec.

Vorschlag für KONVENTIONEN.md (Entscheidung beim Nutzer): „Jede neue schreibende COM-Operation hat ein Leserecht zum Zurücklesen derselben Property; Generator-Schreibzugriffe nur im Anregungsfenster (Probe-Anregung/Messung).“

## 10 Quellen

Code: `geraet/com/richtlinie.py` (411–611, 623–656), `geraet/com/whitelist.py` (183, 316, 341–456), `geraet/com/adapter.py` (170–215, 433, 601, 693–790, 813–908), `domaene/parameter.py`, `domaene/eintraege.py:114`, `ablauf/steuerung.py` (1455–1475, 1702–1770), `ablauf/geraetestand.py:55–77`, `sitzung.py:1131–1160`, `skript.py:945–1022`, `gui/editor.py`, `gui/hauptfenster.py:478`, `gui/fassade.py`.
Doku: `Input/literatur/polytec/Handbücher/Software Handbuch PSV.pdf` (Kap. 7.2, 8.1, 8.6, 8.7, 4.1.2), `06_Automatisierung_via_COM .pdf` Folie 6–8, `Schulungsunterlagen/05.1 …pdf` Folie 24, Basic Engine Manual (Textfassung, Dateien unter `polytec-chm-text/basic-engine-manual/`: PSV, POLYPROPERTIESLib, POLYWAVEFORMSLib, POLYDIGITALFILTERSLib, Polytec_IO_VibInterfaces).
Gerätedaten: `in_progress/versuche/erkundung/erkundung_BEOWOLF_2026-11-23_154125/`, `in_progress/versuche/2026-11-23_messrechner/durchgaenge/`, Laborbuch `2026-11-23_messrechner-com-trockenlauf.md`, `2026-12-03_messrechner-skript-bandbreite.md`.
