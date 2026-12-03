<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
<!-- Unterlagen: in_progress/planung/expose.md (Stand 2026-10-28); Anmerkungen der Betreuer (vom Nutzer wörtlich übergeben, 2026-12-02); Input/20260416_Erwartungsmanagement.pdf (Exposé-Vorgaben); Input/Softwarepaket für Luft- und Raumfahrt_Daniel.pdf; Polytec-Schulungsunterlagen 05.1, 05, 06, 07, 10, 01 unter Input/literatur/polytec/Schulungsunterlagen/; Polytec Software Handbuch PSV (Datenerfassung, Version 10.1) und Software Handbuch PSV Desktop (Auswertung) unter Input/literatur/polytec/Handbücher/; Laborbuch 2026-11-02_messrechner-erster-termin, 2026-11-09_betreuertermin-daniel, 2026-11-23_messrechner-com-trockenlauf, 2026-11-23_betreuertermin-daniel-florian; in_progress/anforderungen/lastenheft.md; in_progress/analysen/2026-10-23_I5_com-referenz.md; in_progress/literatur/2026-12-02_AW-R1_psv-auswertungen.md; in_progress/planung/gliederung.md; TODO.md; Stil nach KONVENTIONEN.md (Thesis-Formalien), Kurzfassung ohne Literaturhinweise. -->

<!--
FUNDSTELLEN ZUM MESSABLAUF (je Schritt; nicht Teil des Exposé-Textes)
Kürzel: S05.1 = Input/literatur/polytec/Schulungsunterlagen/05.1 PSV_Software_II_Messablauf.pdf (Folie = PDF-Seite);
S05 = 05 PSV_Software_I_Einrichten.pdf; S06 = 06 PSV_Software_III_Optimale_Messeinstellungen.pdf; S07 = 07 3D_Abgleich_Objektabgleich.pdf;
S10 = 10 Erstellen_des_Messgitters.pdf; S01 = 01 PSV_Aufbau_Varianten_Zubehör.pdf;
HB-E = Handbücher/Software Handbuch PSV.pdf (Datenerfassung, Version 10.1), gedruckte Seite; HB-A = Handbücher/Software Handbuch PSV Desktop.pdf (Auswertung);
LB = in_progress/laborbuch/; LH = in_progress/anforderungen/lastenheft.md; I5 = in_progress/analysen/2026-10-23_I5_com-referenz.md.

Eine Kamera, drei Laser: Anmerkung der Betreuer (Kamera); drei Messköpfe PSV-I-680/690/690 mit Seriennummern: LB 2026-11-23_messrechner-com-trockenlauf (T1); drei Scanköpfe: LB 2026-11-02; Messköpfe im Dreieck: S05.1 Folie 3; "2D-Abgleich aller 3 Köpfe": S05.1 Folie 21. Berührungslose Vollflächenmessung: S01 Folie 3. Messgrößen Vib X/Y/Z: LB 2026-11-02 (Spektren Vib X/Y/Z).
1 Aufbau (Messköpfe positionieren, Kamera/Laser fokussieren, Oberfläche präparieren): S05.1 Folie 3 bis 5.
2 2D-Abgleich (manuell oder automatisch): S05.1 Folie 6 bis 8; S07 Folie 24, 25. 3D-Abgleich (manuell bis PSV 9.5; ab PSV 10.0 automatisierter Abgleichscan mit Abgleichplatte PSV-A-655): S05.1 Folie 9 bis 18; S07 Folie 4 bis 23; S01 Folie 28.
3 Messgitter (Einzelpunkte, Objekte, Geometrieimport): S05.1 Folie 19; S10 Folie 3 bis 13; HB-E Kap. 6 (Scanpunkte definieren).
4 3D-Koordinaten (Geometriescan, Triangulation) und Fokuswerte (Autofokus): S05.1 Folie 20 bis 23.
5 Messeinstellungen (Messmodus, Bandbreite, Linien, Mittelung, Fenster, Trigger, Kanäle, Generator): S05.1 Folie 24; S06 Folie 2 bis 18; HB-E Kap. 7.
6 Dauermessung zur Kontrolle von Aussteuerung, Messbereich, Anregeamplitude: S05.1 Folie 24.
7 Scan: Start über Menü "Datenerfassung > Scan"; Funktionsgenerator startet die Signalausgabe, wenn er aktiv ist; Dialog "Speichern unter" mit Dateiname beim Start; je Messpunkt Laser positionieren, Einschwingzeit abwarten, Einzelmessung, Status zuweisen, speichern: HB-E S. 8-2 und 8-3 (PDF 248, 249); Einschwingzeit der Scannerspiegel: HB-E Kap. 6 (Legende des Live-Videobilds); Scan starten: S05.1 Folie 24; ebenso I5 Abschnitt 2.2 und 3.4.
8 Auswertung (PSV-Auswertesoftware, Signalprozessor, PolyWave, Export): S05.1 Folie 25. Gemitteltes Spektrum aus den Beträgen, nicht komplex: HB-A S. 3-67 (PDF 103).
Warteschlange, Pausenpunkte, Skript-Steuerung, Abgleich lesen und prüfen, Protokoll: LH R-010 bis R-018, R-080, R-003a/b, R-020. Auslösen des Abgleichs (R-003c) laut I5 Abschnitt 2.4 und LH O9 nicht belegt.
Einrichtung und Geometrie bleiben zunächst in PSV: Nutzer 2026-10-29 (expose.md), LH O9 ("zunächst Lesen und Prüfen", Nutzer 2026-11-09).
Dass die Oberfläche keine Warteschlange bietet und keine unbeaufsichtigten Messreihen erlaubt: Angabe des Nutzers (expose.md), nicht durch Unterlagen belegt. Hinweis: S05 Folie 23 nennt Makros, die mehrere Messungen hintereinander ausführen (Basic Engine, HB-A Abschnitt 5.11 laut AW-R1).
-->

<!--
ENTSCHEIDUNGEN UND HINWEISE AUS DEM ALTEN EXPOSÉ (nicht Teil des Exposé-Textes)
- Luft- und Raumfahrtindustrie: allgemein formulieren, keine belegte Kooperation, Airbus nur als Beispiel genannt (Entscheidung des Nutzers 2026-10-29).
- Titel zurückgestellt (Nutzer 2026-10-29).
- Quellen der Kurzfassung: Interview-Antworten des Nutzers 2026-10-29; Aussagen zum Messablauf jetzt nach den Anmerkungen der Betreuer 2026-12-02 und den Polytec-Unterlagen (Fundstellen oben).
- Vorgaben der Betreuer für das Exposé (Erwartungsmanagement S. 2): Titelvorschlag, Kurzfassung als Fließtext (Motivation mit Problem/Beobachtung und praktischer Bedeutung, Ziel, Lösungsweg mit Vorgehen und Theorie), Gliederung, erste Quellensammlung, Zeitplan.
-->

# Exposé, überarbeitete Fassung (Stand 2026-12-02)

> Arbeitsstand. Ersetzt `expose.md` (Stand 2026-10-28) nach den Anmerkungen der Betreuer vom 2026-12-02. Gliederung, Quellensammlung, Zeitplan und offene Fragen sind aus `expose.md` übernommen und nur dort aktualisiert, wo der Stand in Lastenheft, Laborbuch oder Gliederungsentwurf belegt anders ist.

## Rahmen (nicht Teil des Exposé-Textes)
- Betreuung: Daniel Alboldt (SLA) und Florian (SLA, zweiter Betreuer; Nachname noch eintragen).
- Anmeldung: Laut `TODO.md` (Stand 2026-11-23) wartet Jakob auf das Schreiben von Daniel Alboldt für die vorzeitige Anmeldung. Danach stellt er den Antrag beim Prüfungsausschuss.
- Bearbeitungszeit und Abgabetermin hängen vom Ausgang des Antrags ab. Der Zeitplan nennt daher keine Termine (offener Punkt F1).

## 1 Titel
Zurückgestellt (Nutzer, 2026-10-29). Die Vorschläge A bis C aus dem Interview sind nicht ausgewählt.

## 2 Kurzfassung

### Motivation

**Ausgangslage**

Das Institut für Strukturmechanik und Leichtbau (SLA) der RWTH Aachen führt Strukturtests an Luft- und Raumfahrtstrukturen durch. Dafür setzt es ein 3D-Laser-Doppler-Vibrometer (LDV) ein, ein Polytec Scanning Vibrometer (PSV) mit der zugehörigen PSV-Software. Eine Kamera und drei Laser erfassen berührungslos die Schwingung der Struktur an vielen Messpunkten in drei Raumrichtungen.

Vor dem Scan richtet der Anwender die Messung in der PSV-Software ein (Tabelle 1). Er positioniert die Messköpfe und fokussiert Kamera und Laser. Mit dem 2D-Abgleich verknüpft er Videobild und Laserstrahlen, mit dem 3D-Abgleich legt er Koordinatensystem und Kopfpositionen fest. Danach definiert er das Messgitter, meist mit mehreren Messpunkten, und ermittelt deren 3D-Koordinaten und Fokuswerte. Schließlich stellt er die Messeinstellungen ein und aktiviert die Anregung. In einer Dauermessung kontrolliert er die Aussteuerung an kritischen Punkten und passt bei Bedarf Messbereich und Anregungsamplitude an. Auf die einzelnen Messpunkte richtet er die Laser nicht aus. Das übernimmt die PSV-Software während des Scans.

Den Scan startet der Anwender und gibt dabei den Dateinamen ein. Die Anregung beginnt automatisch mit der Messung. Die PSV-Software fährt alle Messpunkte nacheinander an, wartet jeweils die Einschwingzeit ab, führt eine Einzelmessung durch und speichert sie. Anschließend wertet der Anwender die Datei mit den Auswertungen der PSV-Software aus.

**Tabelle 1:** Messablauf am PSV und Beitrag der Arbeit

| Phase | Schritte | Heute | Beitrag der Arbeit |
|---|---|---|---|
| Aufbau | Messköpfe positionieren, Kamera und Laser fokussieren, Oberfläche bei Bedarf präparieren | Anwender, von Hand | – |
| Abgleich | 2D-Abgleich (Videobild und Laserstrahlen), 3D-Abgleich (Koordinatensystem, Kopfpositionen) | PSV-Software, vorab, interaktiv (teils mit automatischen Funktionen) | Abgleich lesen und vor jeder Messung prüfen. Ob sich der Abgleich über COM auslösen lässt, ist offen. |
| Messgitter | Messpunkte als Einzelpunkte, Objekte oder Geometrieimport festlegen | PSV-Software, vorab, interaktiv | Bleibt in der PSV-Software. |
| 3D-Koordinaten und Fokus | Koordinaten der Messpunkte ermitteln, Fokuswerte bestimmen | PSV-Software, vorab | Bleibt zunächst in der PSV-Software. Umfang mit den Betreuern zu klären. |
| Messeinstellungen | Messmodus, Bandbreite, Linien, Mittelung, Fenster, Trigger, Kanäle, Anregung | PSV-Software, vorab, von Hand | Einstellungsdatei laden, einzelne Parameter setzen, Einstellungen protokollieren. |
| Kontrolle | Dauermessung, Aussteuerung prüfen, Messbereich und Anregungsamplitude anpassen | Anwender in der PSV-Software | Bisher nicht vorgesehen. |
| Scan | Start, Dateiname; danach alle Messpunkte nacheinander anfahren, messen und speichern; Anregung startet mit der Messung | Start und Dateiname von Hand, danach automatisch in der PSV-Software | Scan über COM starten, Fortschritt überwachen, Datei am vorgegebenen Pfad speichern. Mehrere Messungen laufen aus einer Warteschlange, Pausenpunkte halten sie an. |
| Auswertung | Spektren, Übertragungsfunktionen, Schwingformen, Export | Auswertungen der PSV-Software | Daten nach Python übernehmen, eigene Auswertungen und Darstellungen. |

**Problemstellung**

Die PSV-Software automatisiert den Scan über alle Messpunkte, nicht aber die Messreihe und nicht die Einrichtung davor. Daraus ergeben sich vier Probleme.

Erstens bindet jede Messung einen Anwender am Messrechner. Er gibt jede Messung einzeln ein und startet sie. Messungen lassen sich nicht automatisch hintereinander ausführen, und die Bedienung ist an die Oberfläche der PSV-Software gebunden. Eine Messreihe mit vielen Messungen und Umbauten am Versuchsaufbau verlangt daher durchgehende Anwesenheit. Unbeaufsichtigte Messreihen sind nicht möglich.

Zweitens liegen viele Schritte vor dem Scan, und der Anwender führt sie von Hand aus. Nach Einschätzung der Betreuer lässt sich ein Teil davon automatisieren. Welche Schritte das sind und wie weit die Schnittstelle dafür reicht, ist noch nicht geklärt.

Drittens müssen Reproduzierbarkeit und Dokumentation gesichert sein: Die Einstellungen und Dateien jeder Messung sollen nachvollziehbar bleiben. Den Dateinamen gibt der Anwender beim Start des Scans von Hand ein.

Viertens erfolgt die Auswertung bisher über die vorgegebenen Auswertungen der PSV-Software. Sie sind nicht für alle Fälle ideal geeignet. So bildet die PSV-Software das gemittelte Spektrum über alle Messpunkte standardmäßig aus den Beträgen der Einzelspektren und nicht komplex. Eine Weiterverarbeitung der Daten in Python ist wünschenswert. Welche individuellen Auswertungen benötigt werden, erarbeitet die Arbeit mit den Betreuern.

**Praktische Bedeutung**

Automatisierte, unbeaufsichtigte Messreihen sind für Strukturtests am Institut wichtig. Dasselbe gilt für die Weiterverwendung der Daten in Forschungsprojekten. Künftig betrifft das auch Messungen für die Luft- und Raumfahrtindustrie. Die Ausschreibung nennt als Ziel, reproduzierbare Strukturtests zu vereinfachen und zu beschleunigen.

### Ziel

Ziel der Arbeit ist ein Softwarepaket in Python, das Strukturtests mit dem LDV automatisiert. Es führt Messungen aus einer Warteschlange automatisch nacheinander aus. Die Warteschlange lässt sich bearbeiten, und Pausenpunkte halten sie für Umbauten am Versuchsaufbau an. Für jede Messung lädt das Paket die in der PSV-Software vorbereitete Einstellungsdatei, ändert bei Bedarf einzelne Parameter, liest den Abgleich und prüft ihn vor dem Start. Zu jeder Messung entsteht ein Messprotokoll, das die Einstellungen und Dateien festhält.

Eine Oberfläche dient vor allem der Verwaltung der Warteschlange und der Auswertungen. Sie ist intuitiver bedienbar als die bisherige Bedienung. Die Funktionen lassen sich auch aus eigenen Python-Skripten aufrufen. Die eigenen Auswertungen in Python umfassen unter anderem den Vergleich mehrerer Messungen und frei wählbare Diagramme. Die Eignung des Pakets wird an einem realen Strukturtest nachgewiesen.

Die Arbeit ersetzt die PSV-Software nicht. Sie greift über die vorhandene Schnittstelle, das Component Object Model (COM), auf sie zu. Einrichtung und Geometrie bleiben zunächst in der PSV-Software, das heißt Aufbau der Messköpfe, Abgleich und Messgitter. Eine vollständige Modalanalyse und die Ansteuerung weiterer Hardware sind nicht Teil der Arbeit.

### Lösungsweg

Die Arbeit geht in vier Schritten vor.

Zuerst analysiert sie die COM-Schnittstelle der PSV-Software, anhand der Dokumentation und anschließend lesend am Messrechner. Dabei gleicht sie auch den heutigen Messablauf mit den Betreuern ab.

Danach legt sie die Anforderungen mit den Betreuern in einem Lastenheft fest und grenzt sie gegeneinander ab. Sie ermittelt, welche Schwächen der bisherigen Bedienung die Oberfläche behebt, welche Einrichtungsschritte sich automatisieren lassen und welche individuellen Auswertungen benötigt werden.

Anschließend entwickelt sie das Softwarepaket iterativ: Architektur, Prototyp mit Warteschlange und Oberfläche, Tests ohne Gerät gegen einen Simulator der Schnittstelle und Reviews.

Zuletzt erprobt sie das Paket am Messrechner und in Strukturtests an einem Prüfling. Sie vergleicht die eigenen Auswertungen mit der Auswertung der PSV-Software und mit analytischen Referenzfällen. Außerdem vergleicht sie den Zeitaufwand: Dieselbe Messreihe läuft einmal manuell und einmal mit dem Softwarepaket.

Als theoretische Grundlagen dienen die Laser-Doppler-Vibrometrie mit Scanning- und 3D-Vibrometern, die Strukturdynamik und der Modaltest, die Signalverarbeitung (schnelle Fourier-Transformation (FFT), Fensterung, Mittelung, Frequenzgangschätzung, Kohärenz) sowie Softwaretechnik und Automatisierung (COM, Architektur, Teststrategie mit Simulator, Reproduzierbarkeit).

## 3 Gliederung
Grundlage ist der Gliederungsentwurf vom 2026-11-05 (`in_progress/planung/gliederung.md`, vom Nutzer als Entwurf freigegeben, Abstimmung mit den Betreuern offen). Er führt die Gliederung aus `expose.md` fort. Höchstens drei Ebenen.

<!-- Änderungen gegenüber expose.md (Stand 2026-10-28), laut gliederung.md: 3.1 Messprinzip neu [offen, Frage G2]; Methodik 3.2 bis 3.5 umnummeriert und 3.3 auf Dämpfungsschätzung eingegrenzt, weil keine vollständige Modalanalyse; 4.3 Datenübernahme als eigener Abschnitt; Benutzeroberfläche von 4.3 nach 4.5; 4.6 Versuchsaufbau; 5.2 Validierung gegen PSV und 5.4 Fehler, Grenzen und Unsicherheiten neu (Frage G3); Bewertung nun 5.5. Fragen G1 bis G4 an die Betreuer offen. Kapitel 2.1 und 2.3: Recherche offen. -->

1 Einleitung
- 1.1 Motivation
- 1.2 Zielsetzung und Abgrenzung
- 1.3 Aufbau der Arbeit

2 Stand der Technik
- 2.1 Strukturtests in der Luft- und Raumfahrt
- 2.2 Laser-Doppler-Vibrometrie in der Strukturdynamik
- 2.3 Automatisierung von Messabläufen über Softwareschnittstellen
- 2.4 Handlungsbedarf

3 Methodik
- 3.1 Messprinzip des 3D-Laser-Doppler-Vibrometers
- 3.2 Signalverarbeitung für Schwingungsmessungen
- 3.3 Betriebsschwingformen und Dämpfungsschätzung
- 3.4 Anforderungen an das Softwarepaket
- 3.5 Softwarekonzept

4 Umsetzung
- 4.1 Analyse der COM-Schnittstelle
- 4.2 Ansteuerung und Mess-Warteschlange
- 4.3 Datenübernahme aus den Messdateien
- 4.4 Auswertung und Darstellung
- 4.5 Benutzeroberfläche
- 4.6 Versuchsaufbau und Durchführung der Strukturtests

5 Analyse und Auswertung der Ergebnisse
- 5.1 Verifikation der Software
- 5.2 Validierung des Datenwegs gegen die PSV-Software
- 5.3 Erprobung am Messrechner
- 5.4 Fehler, Grenzen und Unsicherheiten
- 5.5 Bewertung (Reproduzierbarkeit, Zeitaufwand, Grenzen), einschließlich des Vergleichs derselben Messreihe einmal manuell und einmal mit der Software (Nutzer, 2026-10-29)

6 Schlussfolgerung und Ausblick
- 6.1 Zusammenfassung
- 6.2 Ausblick

Anhang (Vorschlag): Bedienungsanleitung, Lastenheft, Versuchsprotokolle.

## 4 Erste Quellensammlung
- Grundlage: `in_progress/literatur/literatur.bib`, `in_progress/literatur/leseliste.md` (Paket L1).
- Für das Exposé (Nutzer, 2026-10-29): die zwölf empfohlenen Quellen der Leseliste, als vorläufig gekennzeichnet (Existenz über Suchtreffer geprüft, Volltexte noch nicht gelesen).
- Herstellerunterlagen von Polytec liegen im Repository unter `Input/literatur/polytec/` (Schulungsunterlagen, Software-Handbücher PSV 10.1, Theory Manual, Unterlagen zur Automatisierung über COM). Sie sind Herstellerangaben und teilweise gelesen.
- Volltexte Priorität A besorgt der Nutzer (Rothberg 2017, Ewins, Bendat/Piersol, Göge 2007) nach `Input/literatur/`. Stand 2026-12-02: noch nicht abgelegt.
- Ergänzende Recherche (Nutzer): (a) Prüfstands- und Messautomatisierung; (b) wie Strukturtests bisher und in der Vergangenheit durchgeführt wurden (historische Entwicklung, klassische Verfahren). Der Inhalt soll in der Arbeit behandelt werden (passt zu 2.1).

## 5 Zeitplan
Phasen ohne Dauer (Nutzer, 2026-10-29): Die Bearbeitungszeit hängt vom Antrag an den Prüfungsausschuss ab. Die Reihenfolge folgt dem Lösungsweg, die Phasen überlappen teilweise. Die Spalte „Stand“ gibt den belegten Stand am 2026-12-02 an.

| Phase | Inhalt | Meilenstein | Stand 2026-12-02 |
|---|---|---|---|
| 0 Einarbeitung (vor Anmeldung) | Ausschreibung, PSV-System, COM-Dokumentation, Anforderungen, Prototyp Mess-Warteschlange | Exposé mit den Betreuern abgestimmt, dann Anmeldung | Prototyp vorhanden. Exposé wird nach den Anmerkungen der Betreuer überarbeitet (diese Fassung). Anmeldung ausstehend. |
| 1 Analyse der Schnittstelle | Erkundung am Messrechner (ab 2026-11-02), Abgleich mit der Dokumentation | Zugriff aus Python am Gerät nachgewiesen | Am 2026-11-23 am Gerät: Lesezugriff bestanden, Trockenlauf bestanden mit Befund („Bis“ wird nicht gesetzt). Keine echte Messung. |
| 2 Anforderungen und Konzept | Lastenheft mit Daniel und Florian abstimmen, offene Fragen (unter anderem Fehlerverhalten), Festlegung der individuellen Auswertungen | Lastenheft abgestimmt | Lastenheft als Entwurf zur Abstimmung, ergänzt um die Vorgaben vom 2026-11-09 und 2026-11-23 (unter anderem Abgleich, Skript-Steuerung). Fehlerverhalten der Warteschlange offen. |
| 3 Iterative Entwicklung | Ansteuerung, Mess-Warteschlange, Oberfläche, Datenübernahme und Auswertung, Tests gegen Simulator | Softwarestand für Strukturtests | In Arbeit. Hardwaretests der neueren Funktionen (unter anderem Skript-Schnittstelle) offen. |
| 4 Erprobung und Validierung | Strukturtests am Prüfling, Vergleich mit PSV-Auswertung und Referenzfällen, Vergleich des Zeitaufwands manuell und automatisiert | Ergebnisse ausgewertet | Offen. Echte Messungen am Messrechner stehen aus. |
| 5 Ausarbeitung | Thesis nach SLA-Vorlage (laufend begleitet durch das Laborbuch), Erstversion an Daniel | Erstversion spätestens zwei, besser drei Wochen vor der Abgabefrist (Vorgabe Betreuer) | Laborbuch läuft. Gliederungsentwurf liegt vor. |
| 6 Abschluss | Einarbeitung der Korrektur, Abgabe über RWTHOnline, Archivordner, Vortrag (höchstens 20 Minuten plus etwa zehn Minuten Diskussion, Probevortrag möglich) | Abgabe, Vortrag | Offen. |

Laufend: wöchentliche Treffen mit Fortschrittsbericht und kurzem Protokoll (Vorgabe Betreuer).

## Offene Fragen an die Betreuer
Gesammelt aus Interview, Recherche und Lastenheft (nicht Teil des Exposé-Textes; Auswahl durch den Nutzer):
1. Bearbeitungszeit und Abgabetermin nach Entscheidung über den Antrag (F1).
2. Gewichtung der vier Bereiche im Bewertungsraster (F3).
3. Fehlerverhalten der Mess-Warteschlange (Lastenheft O1, wichtig).
4. Welche Einrichtungsschritte vor dem Scan sollen automatisiert werden (Abgleich auslösen, Fokus, 3D-Koordinaten), und wie weit reicht der Auftrag über das Lesen und Prüfen des Abgleichs hinaus (Lastenheft O9, R-003c)?
5. Wie verhält sich die Arbeit zu den Makros der PSV-Software, mit denen sich mehrere Messungen hintereinander ausführen lassen sollen (Abgrenzung)?
6. Welche individuellen Auswertungen werden benötigt? Die Vorgaben vom 2026-11-09 liegen vor (Vergleich, eigene Diagramme, Animation); der Rest ist mit Daniel und Florian zu klären.
7. Gibt es SLA-Hausreferenzen zu Ground Vibration Test, 3D-LDV und Automatisierung von Modaltests? Volltext der DLR-Übersicht (Göge 2006)?
8. Datenblatt des PSV QTec 3D (Messbereiche, Bandbreite, Rauschen) (F8).
9. Bezeichnung „PSV“: Die Polytec-Unterlagen nennen „Polytec Scanning Vibrometer“. Passt diese Langform für den Text?
10. Weiterverwendung der Software am Institut (F18).
11. Sicherheitskonzept für Messungen aus Skripten ohne Bestätigung durch eine Person (Lastenheft O13).
