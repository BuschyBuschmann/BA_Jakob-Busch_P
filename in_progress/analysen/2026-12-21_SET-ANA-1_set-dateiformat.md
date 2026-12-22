# SET-ANA-1: Lässt sich eine PSV-.set-Datei offline lesen?

Analysepaket, read-only (2026-12-21). Kein Code geändert, nichts committet. Die Beispieldatei wurde nur mit `olefile` gelesen (`python3 -I`).

## Kurzantwort

**Nur mit weiteren Daten.** Das Format ist im Repo nirgends dokumentiert. Es gibt genau eine `.set`. Sie ist ein OLE-Verbunddokument mit binären Streams. Einzelne Felder lassen sich über einen Vergleich mit der `.svd`-Beispieldatei plausibel zuordnen, aber nicht belegen. Ein Offline-Leser für die Katalogparameter wäre heute geraten. Empfohlen wird deshalb vorerst der Weg über das Gerät (Abschnitt 5), oder ein Offline-Leser erst nach Lieferung der Vergleichsdateien (Abschnitt 6).

## 1. Vorhandene Quellen (A1)

| Quelle | Pfad | Inhalt zum Format |
|---|---|---|
| Einzige .set im Repo | `in_progress/versuche/2026-11-23_messrechner/vorlagen/test_5000Hz.set` (139 264 Byte) | Beispieldatei. Laut `README.md` im selben Ordner: FFT 5 kHz (0 bis 5 kHz), 400 Linien, Mittelung komplex 3, Rechteckfenster, Generator aus, 153 Punkte. |
| Verwandte .svd | `Input/20261012_ref_Mitte.svd` | Gleiche Containerart, gleiche Stream-Namen `Info/DAQ_Settings_Fft/*`. Das ist ein zweiter Datenpunkt, aber keine .set. |
| SVD-Analyse | `in_progress/analysen/2026-10-29_W2_svd-format.md`, Zeilen 66 bis 76 | Stream-Liste. Für `Fft` "teils gesichert, Rest offen", für `Average`, `Trigger`, `Generators`, `Global`, `FrontEnd`, `SignalEnhancement`, `Vibrometers` "offen", für `Channels` "Namen gesichert, Zahlen offen". |
| O15-Bericht | `in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md` | Behandelt .set nur als Gerätedatei (`Settings.Load`/`Save`, Maske der Gruppen). Zeile 230: "XML-Format undokumentiert" (für Controllereinstellungen). Keine Bytebeschreibung. |
| Polytec-Handbuchauszüge | `in_progress/analysen/polytec-chm-text/` (Basic Engine Manual, File Access) | Grep nach `.set` findet nur COM-Beschreibungen (PolyFile, Access_to_Data), keine Beschreibung der Binärstruktur der Einstellungsdatei. |
| Weitere Treffer | Messrechner-Vorlagen (`pruefanleitung_bandbreite.md`, `README.md`) | Nur Verwendung der Datei, kein Format. |

Eine Formatspezifikation von Polytec liegt nicht vor. Das Format ist also (a) nicht dokumentiert.

## 2. Befund an der Beispieldatei (A2)

- `file`: "Composite Document File V2 Document, Little Endian, Code page 1200, Locale 1031". Also OLE/CFB, kein Text, kein XML, kein INI, nicht gezippt.
- `olefile` öffnet sie fehlerfrei: 75 Streams, Summe der Streamlängen 94 757 Byte.
- Aufbau: je Messmodus ein Storage `Info/DAQ_Settings_<Modus>/` mit den Modi Fft, FastScan, IQ, MultiFrame, Time, ZoomFft. Darin kleine Binärstreams `Average`, `Channels`, `FrontEnd`, `Generators`, `Global`, `SignalEnhancement`, `Trigger`, `Vibrometers`, `VibrometerControllers` und je Modus ein eigener Stream (`Fft`, `Time`, `ZoomFft`, `MultiFrame`, `FastScan`). Dazu `Info/Geometry/*` (Messpunkte), `Info/AlignmentsCamera`, `Info/ScanHead`, `Info/Windows` u. a.
- Der Modus-Wechsel steckt in demselben Container: Die .set enthält die Einstellungen **aller** Modi nebeneinander. Welcher Modus aktiv ist, ist nicht belegt (Kandidat `Info/DAQ_Settings_Fft/Global` oder `Info/HardwareConfig`; nicht geprüft, offen).
- Alle Streams beginnen mit einer Versionszahl als int32 (z. B. `Fft`: 2, `Average`: 1, `Global`: 7). Das Layout hängt also von der PSV-Version ab. Belegt nur als Beobachtung an dieser Datei und an der .svd.

### Zuordnungsversuch am Fft-Stream (zwei Datenpunkte)

Hex `Info/DAQ_Settings_Fft/Fft` (52 Byte):

- `test_5000Hz.set`: `02000000 | 0000000000 6ac840 (double @4 = 12500,0) | 90010000 (int32 @12 = 400) | e8030000 (int32 @16 = 1000) | … | double @28 = 5000,0 | double @36 = 5000,0`
- `20261012_ref_Mitte.svd`: double @4 = 2500, int32 @12 = 1600, int32 @16 = 4000, double @28 = 1000, double @36 = 1000. Das stimmt mit der W2-Tabelle überein (Bandbreite 2500, 1600 Linien, 4000 Abtastwerte).

| Katalogschlüssel | Fundstelle | Status |
|---|---|---|
| `fft.linien` | `Fft` int32 @12 (400 bzw. 1600) | Wert stimmt mit README (400 Linien) und W2 (1600). Zwei Dateien, beide konsistent. Plausibel, aber ohne Gegenprobe mit einer geänderten Einstellung nicht belegt |
| `fft.bandbreite_hz` | `Fft` double @4 (12 500 bzw. 2 500) | **Nicht belegt.** Der README nennt FFT 5 kHz, die Datei enthält 12 500. Möglich ist eine Abtast- oder Gesamtbandbreite, eine Umrechnung ist unbekannt. W2 lies "2500 Hz Bandbreite" für die .svd stehen, ohne Gegenbeleg aus PSV |
| `fft.end_frequenz_hz` oder `fft.start_frequenz_hz` | `Fft` double @28 und @36 (je 5000 bzw. 1000) | **Nicht belegt.** Zwei gleiche Werte; welcher ist "Bis", welcher ein anderes Feld, ist unbekannt. Die Start-Frequenz 0 ist als solche nicht auffindbar |
| `fft.abtastfrequenz_hz`, Überlappung, Fenster | nicht gefunden | nicht belegt. Das Fenster liegt vermutlich in `SignalEnhancement`, `Channels` oder `Global`, nicht geprüft |
| `mittelung.anzahl` | `Average` int32 @12 (3 in .set, 7 in .svd) | Die 3 stimmt mit README (komplex 3). Der svd-Wert 7 ist nicht unabhängig bestätigt. Plausibel, nicht belegt |
| `mittelung.typ` | `Average` int32 @4 (2 in beiden) | **Nicht belegt.** README sagt "komplex", O15 nennt Magnitude/Komplex aus einem anderen Versuch. Die Kodierung 2 = komplex ist nirgends belegt, int32 @8 = 0 unbekannt |
| `trigger.*`, `generator.*`, `kanal.<i>.*`, Fensterparameter | `Trigger` (26 Byte), `Generators` (206 Byte), `Channels` (3436 Byte; enthält UTF-16-Namen wie "Vib 3D" und Zahlenfelder) | **Nicht belegt.** Nur Bytes betrachtet, keine Zuordnung |
| Controllereinstellungen | `VibrometerControllers` (7228 Byte) | W2: Klartext-XML plus Binärteil. Nicht ausgewertet |

Fazit: Keine Zuordnung ist im Sinne des Auftrags (Beleg zitierbar) vollständig gesichert. Die plausiblen Fälle (`fft.linien`, `mittelung.anzahl`) beruhen auf Übereinstimmung mit einem README-Wert je Datei, nicht auf einer Änderungsprobe.

## 3. Risiko falscher Zuordnung

Hoch. Gründe: unbekannte Versionsabhängigkeit der Streams, gleiche Werte in mehreren Feldern (5000/5000), Einheiten und Kodierungen (Typ, Modus, Fenster) ungeklärt, eine einzige .set als Vergleich. Ein Leser würde Zahlen ausgeben, die wie Messeinstellungen aussehen und falsch sein können. Für Parameter, die der Nutzer am Messrechner gegen Sicht prüfen soll, ist ein stiller Falschwert schlimmer als keine Anzeige.

## 4. Bewertung Offline-Leser (A3)

- **Machbarkeit:** nur mit weiteren Daten. Container lesen ist trivial (`olefile` ist schon als Werkzeugabhängigkeit der .svd-Auswertung vorgesehen). Die Feldzuordnung ist ohne Vergleichsdateien nicht seriös.
- **Aufwand:** Container und Rohdump: klein. Zuordnung der Kernfelder (FFT, Mittelung, Fenster, Trigger, Generator) nach Lieferung der Vergleichsdateien: mittel. Kanäle und Controller: mittel bis groß, Formatrisiko bleibt.
- **Alternative:** vorhandener Weg über `lade_set_datei` und `lies_geraete_einstellungen` in `software/src/ldv_automation/sitzung.py` (Zeilen 1960 und 1940). Er liefert die Werte vom Gerät mit der Katalogzuordnung der COM-Eigenschaften, also ohne Raten. Nachteil: Er braucht die PSV-Verbindung und ändert den Gerätezustand (`Settings.Load` mit Maske Acquisition, Alignment, APS, 2D, 3D, ohne Camera und Windows, laut O15 Zeile 180). Das widerspricht der Nutzerwahl "nur Datei lesen" und ist nur mit Gerät möglich.

## 5. Empfehlung

1. Jetzt kein Offline-Leser mit Parameterausgabe auf Basis geratener Offsets.
2. Falls "nur Datei lesen" Pflicht bleibt, einen Lesemodus anbieten, der nur das Belegte ausgibt: Dateityp, Größe, Hash (SHA-256 gegen README abgleichbar), Stream-Liste und Anzahl Messpunkte nur falls belegt. Parameterwerte erst nach Abschnitt 6. Das ist ehrlich, aber für den Nutzerwunsch ("Parameter kurz ausgeben") dünn.
3. Für die Parameteranzeige zunächst den Gerätepfad nutzen oder dem Nutzer offen sagen, dass dies den Gerätezustand ändert (Entscheidung beim Nutzer).
4. Offline-Leser nach Lieferung der Daten aus Abschnitt 6 als eigenes Paket (Fachanalyse mit `strukturdynamik-experte` ist hier nicht nötig, eher Reverse-Engineering durch `software-engineer`).

## 6. Was am Messrechner zu liefern wäre

Zur Belegung genügen **Paare von .set-Dateien, die sich in genau einem Parameter unterscheiden** (jeweils in PSV speichern, Hash notieren, Parameterwerte aus der PSV-Oberfläche notieren):

1. Basis-.set (z. B. die vorhandene `test_5000Hz.set`) plus Kopien mit je einer Änderung: Bandbreite, Linienzahl, "Von"/"Bis"-Frequenz, Mittelungsart (Keine, Amplitude, Komplex, Peak Hold, Zeit), Mittelungsanzahl, Fenster (Rechteck, Hanning, Tapered Hanning), Trigger-Quelle, Flanke, Pegel, Vortrigger, Generator an/aus mit Signalart, Amplitude, Frequenzen, Kanalbereich und Kanalempfindlichkeit, Kopplung, AC/DC.
2. Je Datei eine Notiz mit dem Messmodus (FFT, Zoom-FFT, Zeit, …) und dem PSV-Anzeigewert jedes Parameters.
3. Wenn möglich dieselbe Datei auch nach `Settings.Load` und Zurücklesen per `lies_geraete_einstellungen`, damit die COM-Werte (Einheiten, Anzeigewerte) als Orakel dienen.
4. Ein Hinweis, ob PSV-Version und Firmware identisch zu der Version der Beispieldatei sind (FileVersion-Stream der Datei: int32 2, 3, 2624, 2, 1 beobachtet, Bedeutung unbekannt).

## Offene Fragen

- Ist der aktive Messmodus in der .set ablesbar (welcher Stream)? Nicht untersucht.
- Warum steht im `Fft`-Stream 12 500 statt 5 000 für "0 bis 5 kHz"? Siehe 2. Mit einem Paar (Bandbreite 6 250, 12 500) klärbar.

## Rückmeldung an den Orchestrator

**Paket:** SET-ANA-1 · **Status:** ERLEDIGT (Analyse)

**Was geändert wurde:** nur diese neue Datei `/home/user/BA_Jakob-Busch_P/in_progress/analysen/2026-12-21_SET-ANA-1_set-dateiformat.md`.
**Wie verifiziert:** `file` und `olefile` (read-only) an `test_5000Hz.set` und `Input/20261012_ref_Mitte.svd`, Streams gelistet, `Fft`/`Average` als Bytes ausgelesen und mit README bzw. W2-Bericht verglichen. Keine Tests ausgeführt.
**Akzeptanzkriterien:** A1 ✅ (Pfade und "keine Formatdoku"), A2 ✅ (Unbelegtes markiert), A3 ✅ (Empfehlung, Lieferliste).
**Annahmen:** Der README-Inhalt zur Test-.set (Werte der Einstellungen) ist korrekt; Quelle ist der Nutzer, nicht von mir geprüft.
**Unverifiziert:** Alle Feldzuordnungen (siehe Tabelle), insbesondere Bandbreite 12 500 gegenüber 5 kHz.
**Rückfragen:**
- [blockierend für Offline-Parameteranzeige] Kann der Nutzer die Dateipaare aus Abschnitt 6 am Messrechner erzeugen? Sonst bleibt nur der Gerätepfad (verändert Gerätezustand) oder eine Ausgabe nur der belegten Metadaten.
**Review-Empfehlung:** Review nicht nötig, reine Analyse.
