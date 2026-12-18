# Paket LIT-K23: Quellenlage für Kapitel 2 und 3 (Stand 2026-12-18)

**Regel:** Seitenangaben und Aussagen nur dort, wo der Volltext gelesen wurde (Prüfstand `volltext`/`volltext teilweise`). Alle anderen Einträge haben Prüfstand `metadaten` und dürfen nur als Existenznachweis oder Literaturhinweis ("zur Vertiefung siehe ...") genannt werden, nicht für Inhaltsaussagen.

**Volltexte unter `Input/literatur/`:** ausschließlich Polytec-Material (Handbücher, Schulungsunterlagen, CHM-Hilfen, COM-Folien) und das STABCOOL-Beispiel. Kein Fachbuch, kein Artikel, keine Norm als PDF vorhanden. Normen ECSS wurden in früheren Paketen von ecss.nl gelesen (ohne Ablage im Repo, Urheberrecht).

**Seitenangaben Polytec:** gedruckte Seitenzahl (Kapitel-Seite), bei Folien die Foliennummer.

**Netzstatus dieser Sitzung:** `ecss.nl` erreichbar; `elib.dlr.de` einzelne Einträge erreichbar, Suchfunktion liefert HTTP 429 (Rate-Limit); NASA-Hosts (`ntrs.nasa.gov` u. a.) laut früherem Paket nicht freigegeben. Neue Normen/Artikel konnte ich deshalb nicht prüfen und habe **keine neuen Einträge** für 2.1 angelegt.

---

## 2.1 Strukturtests und Schwingungsmessungen in der Luft- und Raumfahrt

| bibkey | Prüfstand | Belegbare Aussage |
|---|---|---|
| `ecss2022testing` (ECSS-E-ST-10-03C Rev.1, 31.05.2022) | volltext (teilweise) | Resonanzsuche vor/nach Random-, Sinus-, Transient-/Sinus-Burst-Tests (Gerät: S. 74/75; Element: S. 115 bis 119); Schwellen 5 % Frequenz, 20 % Amplitude (Akustik 40 %) für Moden mit effektiver Masse > 10 %; Definition Resonanzsuche 3.2.24 (S. 18). Details und Wortlaut: `2026-12-03_AW-R3_volltexte.md`. Kapitel 4 und Tabellen zur Anwendung je Modellphilosophie ungelesen. |
| `ecss2008modalsurvey` (ECSS-E-ST-32-11C, 31.07.2008) | volltext (teilweise) | Modal-Survey-Bewertung, MAC/AutoMAC, Unversehrtheitsprüfung per FRF vor/nach Test ohne Schwelle (5.4.4e). Seiten im bib-Eintrag und in `2026-12-02_AW-R2*`/Leseliste. |
| `ecss2012testing` | metadaten | Ausgabe 2012 existiert (Änderungsprotokoll der Rev.1, S. 3); Inhalt nicht gelesen. Für Zitate `ecss2022testing` verwenden. |
| `ecss2013loadshb` (ECSS-E-HB-32-26A) | metadaten | nur Kontext Lastanalyse; Relevanz vermutet. |
| `goege2007gvt` (IMAC XXV, DLR/ONERA) | metadaten | Existenz über elib.dlr.de/48110 erneut bestätigt (2026-12-18). Laut Abstract (nur Kurzfassung gelesen): Frage, ob der klassische GVT im aeroelastischen Prozess seine Rolle behält; DLR/ONERA-Teststrategie. Kein Volltext. |
| `goege2006overview` | metadaten (präzisiert) | elib.dlr.de/44255: Vortrag/Seminar, Alleinautor Göge, 2006, nicht referiert. Als `@misc`-Vortrag zitieren; bib-Note aktualisiert. |
| `peeters2009modern` | metadaten | GVT-Hard-/Software; Inhalt nicht gelesen. |
| `ewins2016exciting`, `brown2007modernera`, `irretier2001history`, `allemang1986survey` | metadaten (z. T. UNSICHER) | historische Einordnung der Modalanalyse; nur Literaturhinweis. |
| `polytecaerospace` (Polytec Application Note) | metadaten | Herstellerseite Luft-/Raumfahrt, graue Literatur, nicht für Inhaltsaussagen. |

**Lücken 2.1:**
- Keine Luftfahrt-Norm oder -Richtlinie zum Ground Vibration Test gefunden (bestehende Lücke, unverändert).
- NASA-Normen/-Handbücher (z. B. zu Vibrationsprüfung von Raumfahrtnutzlasten): Existenz in dieser Sitzung nicht prüfbar (Host nicht freigegeben). Kein Eintrag angelegt, kein Name aus dem Gedächtnis übernommen. Nutzer müsste Titel/Nummer selbst nennen oder NASA-Host freigeben.
- Ein belegter Satz "Standzeit-/Bodenschwingungsversuche werden in der Luftfahrt zur Zulassung (Flatterrechnung, FE-Abgleich) eingesetzt" ist **nur** über die Kurzfassungen von `goege2005linearity` (Harmonic-Balance, Verträglichkeit mit FE-Abgleich/Flatterrechnung, eLib-Abstract) und `goege2007gvt` belegbar, also über Abstracts. Volltext von `goege2007gvt` hätte Priorität A.

---

## 2.2 Laser-Doppler-Vibrometrie, Scanning- und 3D-LDV

| bibkey | Prüfstand | Belegbare Aussage |
|---|---|---|
| `rothberg2017ldvreview` | metadaten | Existenz bestätigt (mehrere Repositorien/ADS); keine inhaltliche Aussage. **Volltext fehlt (A).** |
| `castellini2006ldv` | metadaten | Existenz bestätigt; keine inhaltliche Aussage. Volltext fehlt (B). |
| `rothberg2012framework` | metadaten | Vektormodell der gemessenen Geschwindigkeit; Volltext fehlt (B). |
| `chen2021threesldv` | metadaten | 3D-Messung mit drei Scanning-LDV; Volltext fehlt (B). |
| `stanbridge1999sldv` | metadaten | Modaltest mit Scanning-LDV (Frühliteratur); Volltext fehlt. |
| `yuan2023threed`, `martarelli2006speckle`, `rothberg2006speckle`, `rothberg1989pseudo` | metadaten | Speckle/Pseudo-Vibrationen, kontinuierlich scannende LDV; nur Hinweise. |
| `polytec2015theory` (Theory Manual, Software 9.1) | volltext teilweise | PSV-3D braucht zwingend 3D-Geometrie, weil die Software die Positionen der drei Scanköpfe im Objektsystem kennen muss, um die Strahlrichtungen am Scanpunkt zu berechnen und die in Strahlrichtung gemessenen Komponenten in x/y/z umzurechnen (Abschn. 14.1, S. 14-1). Ein gemeinsames Koordinatensystem erlaubt Kombination von Messungen aus mehreren Positionen (S. 14-1). Winkelkorrektur bei 1D: nimmt ebene Fläche senkrecht zur 0°/0°-Richtung und reine Normalschwingung an (Abschn. 14.5, S. 14-8). Darstellung 3D: Farbcode aus den Komponenten Ax, Ay, Az nach Gl. 14.1 (Bildformel, Wortlaut nicht gelesen), alle Werte positiv, keine Phasenanzeige für 3D-Daten (S. 14-8). Verformte Geometrie nur skaliert und nicht real (S. 14-8). |
| `polytec2022psvhandbuch`, `polytec2022psvsoftware`, `polytec2023qtec3d` | volltext teilweise / metadaten | Software- und Gerätebeschreibung des PSV (QTec-3D); nur an den im bib-Eintrag genannten Stellen gelesen. |
| `polytec2023psvauswertung`, `polytec2021signalprozessor` | volltext (Folien) | Herstellerfolien, graue Literatur. |
| `polytecfevalidation`, `polytecaerospace`, `siemenstestlabpolytec` | metadaten | Herstellerseiten; nur Hinweis auf Einsatzfelder. |

**Lücken 2.2:**
- Für "Stand der Technik Scanning-LDV/3D-LDV" gibt es **keine gelesene begutachtete Quelle**. Rothberg 2017 und Castellini 2006 sind nur über Metadaten bestätigt; Volltext erfordert Bibliothekszugang (RWTH) und muss vom Nutzer als PDF nach `Input/literatur/` gelegt werden.
- Messunsicherheit der 3D-Zerlegung: weiterhin keine gesicherte Quelle (siehe Leseliste Feld 1).

---

## 2.3 Automatisierung von Messabläufen / Fernsteuerung von Messsoftware

| bibkey | Prüfstand | Belegbare Aussage |
|---|---|---|
| `polytec2025com` | volltext (Folien, gelesen 2026-10-29) | Automatisierung der PSV-Software per COM mit Beispiel zur Erstellung einer Messung; Details (Early Binding, Cast, Sharing Violation, Python-Beispiele) in `polytecbem.md`/`polytecpfa.md`. |
| `polytecbem` (Basic Engine Manual) | volltext (teilweise) | Objektmodell der COM-Schnittstelle (Notiz `polytecbem.md`). |
| `polytecpfa` (Polytec File Access, Object Model Reference) | volltext (teilweise) | Lesen von Messdateien über COM (Notiz `polytecpfa.md`). |
| `polytec2021fileaccessmatlab` | volltext (Folien) | Beispiele Matlab/Excel für File Access. |
| `microsoft2025comoverview` | metadaten | Microsoft-Dokumentation zu COM; Existenz geprüft, Wortlaut nicht gelesen. |
| `hammond2000win32` | metadaten | Buch "Python Programming on Win32" (Hammond/Robinson 2000): Python-COM-Anbindung (pywin32); Inhalt nicht gelesen. |
| `imecpolytec` (PolytecController, imec) | metadaten (Software, graue Lit.) | Vorhandene Python-Steuerung für Polytec-Vibrometer; zeigt, dass Vorarbeiten existieren; Funktionsumfang nicht eingesehen. |
| `starkey2013labscript`, `weber2021pymodaq` | metadaten | Skriptgesteuerte Experimentsteuerung in Python (labscript, PyMoDAQ) als Vergleich; Inhalt nicht gelesen. |
| `siemenstestlab2506`, `bkconnectstructural`, `mpanalyzer`, `dewesoftmodal` | metadaten | Hersteller-/Werbematerial zu Modal-Software; nur als Hinweis. |
| `sandve2013tenrules`, `peng2011reproducible`, `wilson2017goodenough` | metadaten | Reproduzierbarkeit/Praxis wissenschaftlichen Rechnens; Inhalt nicht gelesen. |

**Lücken 2.3:**
- Keine gelesene begutachtete Quelle zu "Automatisierung von Strukturtests/Messsoftware per COM". Belegbar sind nur die Herstellerunterlagen (grau). Aussagen zu Wettbewerbs-/Fremdlösungen (z. B. `imecpolytec`) nur mit Vermerk "Funktionsumfang nicht geprüft".

---

## 3.1 Messprinzip (Doppler, Heterodyn-Interferometrie, 3D-Zerlegung)

| bibkey | Prüfstand | Belegbare Aussage (Seite/Folie) |
|---|---|---|
| `polytec2023physgrundlagen` (neu) | volltext (Folien) | Laser monochromatisch, gerichtet, kohärent; Interferenz setzt Kohärenz voraus (Folien 3 bis 4, 28). Frequenzverschiebung des reflektierten Strahls: Bewegung vom Vibrometer weg bzw. hin: Δf = -2v/λ bzw. +2v/λ (Folie 20); allgemein Δf = 2 (v·e)/λ = (2v/λ) cos θ, mit Kosinusfehler als Funktion des Winkels (Folie 21). Superposition zweier Frequenzen erzeugt Schwebung (Folie 26); im Interferometer (Mach-Zehnder) "sieht" der Detektor die Schwebung = Doppler-Shift (Folie 27). Strahlquellen: HeNe 633 nm (u. a. PSV), Er-Faser 1550 nm (u. a. PSV Xtra), Nd:YAG 532 nm (u. a. MSA) (Folie 11). Formeln sind Folienwiedergabe, keine Herleitung. |
| `polytec2015theory` | volltext teilweise | Heterodyn: Sensorkopf mit heterodynem Interferometer erzeugt mittels Bragg-Zelle ein hochfrequentes Trägersignal; digitale Demodulation wandelt es in Quadratursignale I und Q im Basisband; I/Q-Zeiger dreht sich mit der Interferometerphase, Drehsinn = Bewegungsrichtung der Probe; Phasendifferenz Δφ proportional zur Verschiebung Δx (Abschn. 12, S. 12-1, 12-2; Gl. 12.1 bis 12.5 als Bildformeln nicht gelesen). Die Trägerbandbreitenerweiterung (Abschn. 11) betrifft UHF und ist für diese Arbeit nicht relevant. 3D-Zerlegung: Abschn. 14.1 (S. 14-1), siehe 2.2. |
| `rothberg2017ldvreview`, `castellini2006ldv`, `rothberg2012framework`, `rothberg1989pseudo` | metadaten | Fachliteratur zum Prinzip, nicht belegt. Vertiefung nach Volltext. |
| `ewins2000modal` | metadaten | Hinweis auf Messtechnik-Kapitel; nicht belegt. |

**Lücken 3.1:** Es gibt keine gelesene begutachtete Quelle zur Herleitung des Doppler-Effekts oder zur Heterodyn-Interferometrie (Hersteller-Folien reichen als Beleg der Formeln, nicht als Fachquelle). Die Messunsicherheit der Vektorzerlegung (Winkel, Alignment) ist nicht belegt (`rothberg2012framework`, `rohe2020alignment` nur Metadaten). Benötigt: Rothberg 2017 oder Rothberg/Tirabassi 2012 als PDF.

---

## 3.2 Signalverarbeitung, FRF H1/H2, Kohärenz, Fensterung

| bibkey | Prüfstand | Belegbare Aussage (Seite) |
|---|---|---|
| `polytec2015theory` Abschn. 3.2, 3.4, 5 | volltext teilweise | FFT liefert lineares Spektrum; Anzahl Abtastwerte der FFT muss Zweierpotenz sein (3.2, S. 3-3); Skalierung so, dass eine harmonische Schwingung mit Amplitude 1 im Fenster eine Linie mit Amplitude 1 erzeugt (S. 3-3). Leckeffekt, Fensterung (5.1, S. 5-1); Normierung der Fenster und Kennwerte, Rechteck: Ripple 3,92 dB, größte Nebenmaximum-Dämpfung 13,3 dB (Abschn. 5.4, beginnt S. 5-5; genaue Seite der Kennwerte nicht einzeln geprüft); Tabelle 5.1 (S. 5-7, Werte in früheren Paketen gegen FG-V1 geprüft). Kohärenz: Maß für den vom Eingang verursachten Anteil der Ausgangsleistung, 1 = alles, 0 = nichts (3.4, S. 3-4). H1 hängt hauptsächlich vom Rauschen im Eingang (Referenz) ab, H2 hauptsächlich vom Rauschen im Ausgang (Vibrometer); H1 fällt bei Eingangsrauschen kleiner, H2 bei Ausgangsrauschen größer als die wahre FRF aus (S. 3-5). Kohärenz = H1/H2 (S. 3-6), Beispiel Kohärenz 0,99 = relatives Rauschen etwa 0,01 (S. 3-6). Mittelung ändert H1, H2, COH nicht (CP stets komplex gemittelt; 6.4, S. 6-5, früher gelesen). Bei Scanmessungen ist meist das Vibrometerrauschen größer, H1 daher günstiger für ODS (S. 3-6). Ohne Mittelung ist die Kohärenz stets 1 (S. 3-5). Gl. 3.6 bis 3.13 (Bildformeln) nicht gelesen; Formeln müssen aus Bendat/Piersol oder FG-02 stammen. |
| `bendat2010random` | metadaten | Standardwerk Zufallsdaten (Kohärenz, H1/H2, Schätzfehler); Buchkapitel nicht gelesen. **Volltext/Exemplar (A).** |
| `brandt2011noise` | metadaten | Lehrbuch Signalanalyse/Versuchsverfahren; nicht gelesen. (B) |
| `harris1978windows` | metadaten | Fensterfunktionen; Existenz bestätigt, Inhalt nicht gelesen (frei verfügbare PDFs in Suchtreffern nicht eingesehen). |
| `welch1967periodogram` | metadaten | Welch-Verfahren; Inhalt nicht gelesen. |
| `heinzel2002spectrum` | metadaten (graue Lit./Techreport) | Spektraldichte-Schätzung, Fenster; Inhalt nicht gelesen. |
| `pintelon2012system` | metadaten | Frequenzbereichs-Identifikation; nicht gelesen. |
| `scipycoherence`, `mathworkstfestimate`, `pyfrf`, `harris2020numpy`, `virtanen2020scipy` | metadaten | Softwaredokumentation; Umsetzung der Schätzer in SciPy/MATLAB; Versionsangabe nötig, nicht gelesen. |
| `polytec2022psvhandbuch` / `polytec2021signalprozessor` | volltext teilweise/Folien | Anzeige- und Einstellmöglichkeiten im PSV. |

**Lücken 3.2:** Alle Fachbücher (Bendat/Piersol, Brandt, Pintelon) sind nur über Metadaten bestätigt. Formelherleitungen für H1/H2/Kohärenz sind damit nur über die Fachgrundlage `FG-02` (Experte, nicht Literatur) und das Theory Manual (Text ohne Bildformeln) belegt. Für die Thesis wäre Bendat/Piersol, Kap. zu Kohärenz und Übertragungsfunktionsschätzern, als PDF/Scan zu lesen (Priorität A).

---

## 3.3 Betriebsschwingformen, −3-dB-Dämpfungsschätzung

| bibkey | Prüfstand | Belegbare Aussage (Seite) |
|---|---|---|
| `polytec2022psvhandbuch` (deutsch) / `polytec2022psvsoftware` (englisch) | volltext teilweise | Band-Cursor/Peak-Fit: "Dämpfung (-3 dB)" entspricht der vollen Breite der angepassten Kurve bei 3 dB unter dem Maximum; Q-Faktor = f_max/Dämpfung (Gl. 9.1); Dämpfungsgrad ζ = Dämpfung/(2 f_max) (Gl. 9.2), nur für kleine Dämpfungen gültig (S. 9-10/9-11; in der englischen Fassung im Text 2026-12-18 nochmals bestätigt). Das ist die Definition **der PSV-Software**, nicht allgemein. |
| `polytecpfa`/`polytec2022psvdesktop` | volltext teilweise | Peak-Fit im Desktop-Handbuch (gedruckt S. 3-13 bis 3-15, Gl. 3.1/3.2). |
| `polytec2015theory` Abschn. 3.4 | volltext teilweise | H1 für ODS-Darstellung (siehe 3.2). Abschn. 14.5: Darstellung der Schwingung als verformte Geometrie, skaliert (S. 14-8). Definition "Betriebsschwingform" steht im Theory Manual **nicht**; Suche nach "operating deflection" ergab nur den Satz S. 3-6. |
| `ewins2000modal` | metadaten | Standardwerk Modaltest (Peak-Picking, Halbwertsbreite, Kreisanpassung); Seiten nicht eingesehen. **Volltext (A).** |
| `maia1997theoretical`, `heylen1998modal` (UNSICHER), `brincker2015oma` | metadaten | ergänzende Lehrbücher; nicht gelesen. |
| `schwarz1999ods` (UNSICHER), `hbkods` | metadaten | ODS-Einführung/Herstellerartikel; Aussagen nicht gelesen. |
| `allemang1998unified`, `peeters2004polymax`, `reynders2012review` | metadaten | Modalparameterschätzung, nur Ausblick. |

**Lücken 3.3:** Keine gelesene allgemeine Quelle zur Halbwertsbreitenmethode (-3 dB) und ihrer Gültigkeit (Dämpfung klein, Moden getrennt) und zur Definition der Betriebsschwingform (Schwarz/Richardson 1999 UNSICHER, Ewins 2000 nicht gelesen). Die Thesis kann bis dahin nur schreiben "die PSV-Software definiert ... (Polytec 2022, S. 9-11)" und die Näherungsgrenze aus dem Herstellertext ("nur für kleine Dämpfungen") zitieren.

---

## Zusammenfassung Prüfstände (Stand nach LIT-K23)

111 Einträge in `literatur.bib`; 13 beginnen die Note mit `Prüfstand: volltext...` (davon 1 neu). `polytec2015theory` trägt am Notenanfang noch `metadaten`, ist laut Note-Text aber seit R-0211 `volltext teilweise`; der Notenanfang sollte bei Gelegenheit angeglichen werden (nicht geändert, um die Historie der Note zu erhalten). Übrige Einträge `metadaten` bzw. `ungeprüft` (`pcb288d01*`).
Neu: 1 Eintrag (`polytec2023physgrundlagen`). Geändert: `goege2006overview` (Note), `polytec2015theory` (Note). Keine Erfindungen; keine neuen externen Quellen aufgenommen, weil ihre Existenz in dieser Sitzung nicht einsehbar war.
