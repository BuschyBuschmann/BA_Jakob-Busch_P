# Literaturnotiz: polytec2022psvpresentationen

**Bibliografie:** Polytec GmbH: Software Manual, Presentation (MSA, MSA-3D, PSV/PSV-3D, STAGE, UHF), Version 10.1, Dok.-Nr. 41597-Man-Vib-PSV-Soft10.1-PRES-0422-01en, 2022 (Jahr aus Dokumentnummer). Ablage `Input/literatur/polytec/Handbücher/Software Manual PSV Desktop.pdf`, SHA-256 `1613b79297f4125c3a8bba702b71e4208d438ec7825d08692cfc72905cd521ca`.

**Prüfstand:** volltext teilweise (Herstellerdokumentation). Paket LIT-FG08, 2026-12-28; Seitenangaben gedruckt (PDF-Seite).

## Belegt (für FG-08 4.1)
- **S. 4-2 (PDF 118), Abschn. 4.1.1, Scan status:** „Valid: When scanning, the software gives every scan point the Valid, Optimal or Overrange status.“ „Optimal: … can only occur if Signal Enhancement is active for at least one channel.“
- **S. 3-24 (PDF 60), Ansicht Average Spectrum:** „The average spectrum is calculated from the amplitude spectra of the valid scan points.“ (Verweis auf Abschn. 4.1). Was „valid“ hier genau umfasst, definiert die Stelle nicht.
- **S. 3-37 (PDF 73), Abschn. 3.6.1 Merging Individual Measurements:** „Valid data (Scan status Valid or Optimal) have priority over invalid data (Scan status Not Measured, Overrange, Invalidate, Disabled, Not Reachable or VT Failed).“ Das ist ein **Auswahlkriterium beim Zusammenführen von Einzelmessungen**, keine allgemeine Definition von „gültig“ in der Auswertung.
- **S. 4-7:** Bei manuell gesetztem Status Invalidated zeigt die Software keine Messdaten (ggf. interpolierte), „the averaged spectrum over all scan points is corrected correspondingly“.
- **S. 4-10 (PDF 126), Interpolate status:** Valid-Interpolate-Status für Punkte mit Scan status Valid oder Optimal; Invalid für Not Measured, Overrange, Invalidated, Disabled, Not Reachable, Hidden, VT Failed (S. 4-9: Standard Interpolate Invalid für Overrange, Invalidated, VT Failed).

## Nicht belegt
- Dass **Overrange-Punkte** im gemittelten Spektrum fehlen: keine Stelle nennt das ausdrücklich. FG-08 4.1 gibt das korrekt als Schluss aus 3-24 und 3-37 an; die Stelle 3-37 gilt aber nur für das Zusammenführen.
- Dass „gültig“ im Sinn von Punkt-Status Valid/Optimal der Bitmaske `feld_04` entspricht (Dateiformat): nicht Gegenstand des Handbuchs.

## Grenzen
Version 10.1, englische Fassung des Eintrags `polytec2022psvdesktop`. Herstellerangabe, kein Fachbeleg.
