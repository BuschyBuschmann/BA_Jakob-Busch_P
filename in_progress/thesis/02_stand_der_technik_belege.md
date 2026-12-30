# Belege zu Kapitel 2 „Stand der Technik“ (Rohfassung, KI-Entwurf, Paket TH-23-R1, Stand 2026-12-18)

Text: `in_progress/thesis/02_stand_der_technik.tex` (Abschnitte 2.1 bis 2.4). Pfade relativ zu `in_progress/`. Interne Quellen stehen nur hier, nicht als Zitat im Text. `\belegfehlt` im Text: 7. Nicht kompiliert; nur statisch geprüft (Umgebungen, Klammern, Labels, Zitierschlüssel).

## Aussagen und Belege

| Aussage im Text | Beleg |
|---|---|
| Resonanzsuche vor/nach Tests; Definition 3.2.24 (S. 18); Geräteebene S. 74 f., Elementebene S. 115 bis 119; Schwellen 5 % Frequenz, 20 % (akustisch 40 %) Amplitude, Moden mit effektiver Masse > 10 % | `ecss2022testing` (volltext teilweise); `literatur/2026-12-03_AW-R3_volltexte.md` (Tabelle der Klauseln, Wortlaut) |
| Schwellen sind Umweltqualifikations-Anforderungen, kein Wiederholbarkeitskriterium | AW-R3, Abschnitt „Folgerung“ (Zeile 39 f.) |
| MAC/AutoMAC definiert (3.2.26 S. 15; 3.2.3 S. 10); FRF-Unversehrtheitsprüfung vor/nach Test ohne Schwelle (5.4.4 e) | `ecss2008modalsurvey` (volltext teilweise, Note im bib-Eintrag); `literatur/2026-12-18_kapitel23_quellen.md` Abschnitt 2.1 |
| GVT-Literatur existiert (nur Verweis) | `goege2007gvt` (metadaten, Existenz über elib.dlr.de/48110) |
| 3D-Modus braucht Geometrie wegen der Kopfpositionen; gemeinsames Koordinatensystem erlaubt Kombination (S. 14-1) | `polytec2015theory` Abschn. 14.1 (volltext teilweise); Quellentabelle 2.2 |
| Gemitteltes Spektrum = Betragsmittel der gültigen Punkte | Analysebericht I2 Abschnitt 1 (Pkt. 5) und 3.8 (Verweis dort auf SWP S. 60); `polytec2022psvdesktop` nur an Band-Cursor-Stellen als gelesen geführt, daher `\belegfehlt` bei `tab:sdt-psv` |
| Peak-Anpassung: Dämpfung (−3 dB) = Breite, Q, ζ, nur kleine Dämpfung (S. 9-10/9-11) | `polytec2022psvhandbuch` (am PDF bestätigt) |
| Funktionsliste der PSV-Software (`tab:sdt-psv`) | I2 Abschnitt 4.1 (Handbuchseiten SWA/SWP dort angegeben); nicht am Handbuch gegengelesen |
| COM-Fernsteuerung: Ziel (Folie 2), Scan starten und warten (Folie 12), Objekte (Folie 9), lokal/DCOM (Folie 13), Beispiel C# | `polytec2025com` (volltext, Folien) |
| Objektmodell, Bindung, Schnittstellenzugriff | `polytecbem` (volltext teilweise: Access_to_Interfaces, Using_Object_Variables) |
| File Access über COM, Python-Beispiel, Sharing violation | `polytecpfa` (volltext teilweise: Examples, Opening_and_Closing_Files) |
| Matlab/Excel-Beispiele | `polytec2021fileaccessmatlab` (Folien) |
| Python-Paket PolytecController existiert, Funktionsumfang nicht geprüft | `imecpolytec` (metadaten; nur Existenz) |
| Heutiger Ablauf, Bindung an den Messrechner, Reproduzierbarkeit und Dokumentation als Themen (Handlungsbedarf) | `planung/expose.md` Abschnitt Motivation (Angaben des Nutzers 2026-10-29, „ausdrücklich noch ungenau“); `laborbuch/2026-11-02_messrechner-erster-termin.md` |
| Zuordnung der Lücken zu Abschnitten 4.2, 4.4, 4.5, 5.1 bis 5.4 | `planung/gliederung.md`; Labels der vorhandenen `.tex`-Dateien |

## Nicht belegt / Nutzer muss PDF oder Angabe liefern

1. **Rothberg 2017, Castellini 2006** (und Rothberg/Tirabassi 2012, `rothberg2012framework`): Volltext (RWTH-Bibliothek). Ohne sie bleibt der Stand der Scanning-/3D-LDV unbelegt (Priorität A).
2. **Goege 2007 (GVT)** Volltext oder eine Luftfahrtnorm/-richtlinie zum Ground Vibration Test; Aussage zur Rolle im Zulassungsprozess nur über Abstract.
3. **NASA-Normen/-Handbücher** zur Schwingungsprüfung: Titel und Nummer müssen vom Nutzer genannt oder der Host freigegeben werden; nichts aus dem Gedächtnis übernommen.
4. **Spezifikation PSV QTec 3D** (Kurzbetriebsanleitung, Messlaser, Aufbau) als gelesener Volltext: `polytec2023qtec3d` ist `metadaten`.
5. **Handbuchstellen SWA/SWP** (Funktionsliste, Betragsmittel): Gegenlesen am PDF.
6. **Begutachtete Quelle zur Automatisierung von Strukturtests/Messsoftware per COM**: nicht gefunden; Herstellerunterlagen sind graue Literatur.
7. **Heutiger Ablauf am Institut**: Darstellung in 1.1 und 2.4 muss vom Nutzer bestätigt oder präzisiert werden.

## Hinweise

- Verweise auf 1.1 (`\xrefoffen`) sind offen, weil das Label der Einleitung noch nicht existiert.
- Die Kapitelüberschrift „Stand der Technik“ setzt die Hauptdatei; die Datei beginnt mit der Kapiteleinleitung.
- Umfang: ca. 1 260 Wörter, drei Tabellen, geschätzt 3 bis 4 Seiten.

## Nachträge Korrektur TH-23-K1 (2026-12-18)

- **PDF vom Nutzer benötigt (nicht als Inhaltsbeleg verwendet, nur Vertiefungshinweis im Text):** `rothberg2017ldvreview`, `castellini2006ldv`, `goege2007gvt`. Der Text stützt keine Aussage auf sie.
- `polytecaerospace` (metadaten) steht nur als Hinweis auf Einsatzfelder, ohne inhaltliche Aussage.
- Handlungsbedarf (2.4) ist als Motivation des Verfassers (Exposé) formuliert, nicht als aus der Literatur belegte Lücke. Anbindung an 2.1: ECSS verlangt Resonanzsuche vor/nach Tests (Beleg tragend); Folgerung „Bedarf eines Vergleichs zweier Messungen“ ist Einschätzung des Verfassers; Betreuer nennt Konfigurationsvergleich (sec:ausw-vergleich).
- Gemitteltes Spektrum: `polytec2022psvdesktop`, Abschn. 3.7.10.1, gedruckt S. 3-67 (am PDF per pdftotext bestätigt; Abschn. 3.3 S. 3-24 nennt Amplitudenspektren der gültigen Scanpunkte).
- Versionstrennung: Handbücher PSV (Erfassung/Auswertung) = Software 10.1; Theory Manual = Software 9.1. Tab. 2.2 (Funktionsliste) stützt sich auf I2 und die 10.1-Handbücher, nicht gegengelesen.
- Abkürzungen: PSV, FFT, RMS, UFF, DCOM, MAC (bei Gebrauch eingeführt; Eintrag im Abkürzungsverzeichnis durch Projektdatei).
- `\belegfehlt` im Text: vorher 7, nachher 7 (Zeilen mit `\belegfehlt{` am Zeilenanfang).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- 2.2: Umrechnung in x, y, z und Geometriepflicht vollständig in 3.1 (`sec:mp-3d`), Zitat dorthin übernommen.
- 2.3: Einstiegsobjekte, DCOM, Python-Beispiele und Sharing Violation vollständig in 4.1; hier nur Fernsteuerung per COM, Beispiel eines Scans, File Access, Matlab/Excel. Kein bibkey entfällt.

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Gestrichen, weil nicht gelesen: `goege2007gvt`, `castellini2006ldv`, `polytecaerospace`, `starkey2013labscript`, `weber2021pymodaq`. Nur Verweis ohne Inhaltsaussage: `rothberg2017ldvreview`, `imecpolytec`.
- Flattern, Standschwingungsversuch: `volkmar2025ama` Kurzfassung, `tang2024flutter` S. 1, `boeswald2011solar` S. 5. Keine Aussage, dass eine Vorschrift den Versuch verlangt.
- LDV: `zettel2023ldvdic` S. 1 f. Gerät: `polytec2023qtec3d` S. 2-1, 2-6, 3-2.
- PSV-Funktionen (Tabelle): `polytec2022psvhandbuch`, `polytec2022psvdesktop`, Seiten in der Tabelle.
- Automatisierung: `winter2019a400m` S. 8121 f., `fuchs2024camels` S. 1 f., `rohe2024rattlesnake` S. 3, 41, `rohe2026sdynpy` (Quelltext des Moduls `sdynpy_psv`: COM-Objekt von Polytec File Access, kein Messaufruf).
- Lücke (2.4): eigene Folgerung, auf die ausgewerteten Quellen begrenzt.

## Nachtrag FINAL-TH-2b (2026-12-29)

Ersetzt die Angabe zu `imecpolytec` im Nachtrag FINAL-TH-2.

- PolytecController: `../literatur/imecpolytec.md` (Commit 2119224, Quelltext gelesen, nicht ausgeführt). Verbindung, `.set`, Einzelscan, Warten: `polysoft.py:73-108`; Protokoll nur auf Aufruf: `polysoft.py:131-136`; kein Zeitlimit, keine Warteschlange, keine Generatorsteuerung, kein Simulator: Tabelle der Notiz.
- `rohe2015polytecscripts`: Bericht am 2026-12-30 gelesen (`literatur/volltexte/`; Text S. 1 bis 9, Skript in Anhang B nicht vollständig). COM-Zugriff mit win32com und Liste der Möglichkeiten einschließlich Scanstart: S. 2 f.; Klickskript: S. 3 bis 6; Skript zum 3D-Abgleich: S. 6 bis 8.
- Lücke (2.4) auf die Verbindung der vier Punkte und die ausgewerteten Quellen begrenzt; kein Vorteil im Messbetrieb behauptet. Herstellerprodukte (z. B. RoboVib) nicht untersucht.
- Einleitung, Kurzfassung, Abstract: keine Neuheitsaussage gefunden, nicht geändert.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Tabelle der Ansätze entfernt, Inhalt steht im Text von 2.3. Schlusssatz (COM-Schnittstelle, PSV nicht ersetzt) in 2.4 eingefügt.
