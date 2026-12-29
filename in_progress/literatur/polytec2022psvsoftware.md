# Literaturnotiz: polytec2022psvsoftware

**Bibliografie:** Polytec GmbH: Software Manual, PSV Acquisition (PSV QTec, QTec 3D, PSV-500, PSV-500-3D), Version 10.1, Dok.-Nr. 41585-Man-Vib-PSV-Soft10.1-PSV-ACQ-0422-01en, 2022 (Jahr aus Dokumentnummer). Ablage `Input/literatur/polytec/Handbücher/Software Manual PSV.pdf`, 347 S., SHA-256 `41f4b947c4e7aa6f05e8d311c613e86d13dc2bbaf70c5661f2afc5c0e12a9716`. Deutsche Fassung: `polytec2022psvhandbuch`.

**Prüfstand:** volltext teilweise (Herstellerdokumentation). Paket LIT-FG08, 2026-12-28: Stellen am PDF gelesen. Seitenangaben gedruckt (PDF-Seite). Version 10.1; der Messrechner nutzt 10.4.

## Belegt (für FG-08 3.3 und 4.1)
- **S. 7-25 (PDF 233), Abschn. 7.2.7, „Averaging“ auf der SE-Seite:** „Fast: Averaging is only carried out as often as set on the General page.“ „Defaults: Depending on the optical signal level, averaging is carried out up to three times as often as set.“ „Best: Averaging is carried out up to five times as often as set.“ „Maximum Average Count: The software shows the maximum number of averages depending on the setting for Signal Enhancement (Fast, Standard, Best).“ Im Zeitmodus entspricht die Zahl immer der Angabe auf General. Damit ist die **Wirkung von SE auf die Blockzahl je Punkt** (zusätzliche Mittelungen, abhängig vom optischen Signalpegel, bis zum 1-, 3- oder 5-fachen) belegt, einschließlich der Obergrenze. Das Wort „je Punkt“ steht dort nicht; die Zusammenstellung ergibt sich mit TM 13-7 („noise level of each scan point is compared … additional averages are carried out“).
- **S. 7-25, dort und S. 7-6 (PDF 214):** Spektren mit Status Overrange werden beim Mitteln nicht berücksichtigt; liegen bisher nur Overrange-Spektren vor, werden diese gemittelt, beim ersten Spektrum ohne Overrange wird der Zähler zurückgesetzt und die früheren verworfen. Das betrifft die tatsächliche Zahl gemittelter Blöcke (m_p kann dadurch kleiner als die erfasste Zahl sein).
- **S. 7-24:** Im Zeitmodus mit Zeitmittelung wird bei aktiver SE ein Median-Algorithmus verwendet. SE wird je Kanal aktiviert (für Kanäle mit Dropouts, z. B. Vibrometerkanal).
- **S. 8-5 (PDF 251):** Beim Scannen erhält jeder Punkt den Status Valid, Optimal oder Overrange. „Optimal“ nur bei aktiver SE für mindestens einen Kanal („signal-to-noise ratio is relatively high“); bei aktiver SE können Punkte am Scanende zwischen Valid und Optimal wechseln. **S. 8-6:** Beschreibung von Overrange, Invalidated, Disabled, Not Reachable, Hidden, VT Failed.
- **S. 7-6:** Remeasure-Reihenfolge Not Measured, Invalidated, VT Failed, Overrange, Valid (letzteres nur mit SE in FFT/MultiFrame).

## Nicht belegt
- Dass die Zahl der gemittelten Blöcke je Punkt in der `.svd` gespeichert wird und dass sie im Feld +0x3C (`feld_3c`) steht. Das Handbuch beschreibt kein Dateiformat; die Zuordnung stützt sich auf `MeasPoint.AverageCount` (Basic Engine Manual, `polytecbem`) und die Datenprüfung (FG-08 3.3), nicht auf dieses Handbuch.
- Die Gewichtung der Mittelung (1/Rauschpegel²): im Handbuch nicht genannt (dort nur „Details im Theory Manual“, S. 8-15).
- Welche SE-Stufe die Beispieldatei nutzt. Der Bereich 7 bis 25 bei n_set = 7 liegt unter der Obergrenze 35 (5 × 7); daraus ist die Stufe nicht ableitbar.
- Dass Overrange-Punkte aus dem Mittel über alle Punkte entfallen (steht nicht hier; siehe `polytec2022psvpresentationen`).

## Grenzen
Version 10.1, nicht 10.4. Namensabweichung im Handbuch: S. 7-25 „Defaults“, im Satz zu Maximum Average Count „Standard“; S. 7-6 nennt „Fast … Excellent“. Herstellerangabe.
