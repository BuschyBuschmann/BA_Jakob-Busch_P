# Lastenheft – Softwarepaket zur Automatisierung von Strukturtests mit dem PSV

**Stand:** Entwurf vom 2026-10-26 · **Status:** zur Abstimmung mit dem Betreuer

**Quellen (Kürzel):**
- **A**: Ausschreibung (`Input/Softwarepaket für Luft- und Raumfahrt_Daniel.pdf`)
- **E**: Erwartungsmanagement (`in_progress/planung/erwartungsmanagement.md`, Antworten des Nutzers vom 2026-10-23)
- **N**: Entscheidung Nutzer vom 2026-10-26 (Vorstellung zu Schritt 1 und 2, Interview)
- **K**: `KONVENTIONEN.md` (vom Nutzer freigegeben)
- **L**: Laborbuch `2026-11-02_messrechner-erster-termin` und Übersicht `in_progress/analysen/2026-11-02_nach-termin_uebersicht.md` (Abschnitt 2b)
- **N3**: Entscheidung Nutzer vom 2026-11-03 (Lastenheft-Ergänzung)
- **B**: Betreuertermin mit Daniel am 2026-11-09 (Laborbuch `2026-11-09_betreuertermin-daniel`, Vorgaben B1–B10)
- **N4**: Entscheidung Nutzer vom 2026-11-09 (Lesart der Vorgaben B1, B3, B5; Priorität aller Vorgaben: Muss)
- **D**: Nachbesprechung mit Daniel und Florian am 2026-11-23 (Laborbuch `2026-11-23_betreuertermin-daniel-florian`, Vorgaben N1, N1a, N2)
- **N5**: Entscheidung Nutzer vom 2026-11-23 (Priorität der Vorgaben N1, N1a, N2)
- **F**: Gespräch mit Florian am 2026-12-03 (Laborbuch `2026-12-03_betreuergespraech-florian`, Vorgaben F1–F6)
- **N6**: Entscheidungen Nutzer vom 2026-12-03 (Laborbuch `2026-12-03_entscheidungen-anforderungen`)

**Priorität:** Muss (Kern der Arbeit) · Soll (wichtig) · Kann (falls Zeit bleibt).
**Status:** offen · abgestimmt · gestrichen.

Technischer Hintergrund zur Machbarkeit (keine Anforderungsquelle):
`in_progress/analysen/2026-10-23_I5_com-referenz.md`, Abschnitte 3 und 9.1.

---

## 1 Gerätesteuerung über die COM-Schnittstelle

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-001 | Die Software steuert die PSV-Software über die COM-Schnittstelle: Verbindung herstellen, Einstellungen laden bzw. setzen, Scan starten, Fortschritt überwachen, Messdatei speichern. | Muss | A, N | Am Messrechner führt die Software eine Messung mit vorgegebener Einstellung aus; die Messdatei liegt danach am vorgegebenen Pfad. Derselbe Ablauf läuft automatisiert gegen den Simulator (siehe R-061). | offen |
| R-002 | Vor dem Start eines Durchgangs warnt die Software, wenn mehr als ein PSV-Prozess läuft; die Prozess-IDs stehen im Messprotokoll. | Soll | L, N3 | Bei zwei laufenden PSV-Prozessen erscheint vor dem Start eine Warnung und beide PIDs stehen im Protokoll; bei genau einem Prozess erscheint keine Warnung. | offen |
| R-003 | Die Software führt den 2D- und den 3D-Abgleich (Alignment) der PSV über die COM-Schnittstelle aus und schreibt Status und Ergebnis des Abgleichs ins Messprotokoll. | Muss | B (B1), N4 | Am Messrechner wird ein 2D- und ein 3D-Abgleich aus der Software gestartet; das Messprotokoll enthält danach Zeitpunkt, Art und Ergebnis des Abgleichs (welche Ergebniswerte: O9). | aufgeteilt in R-003a bis R-003c (Nutzer, 2026-11-09) |
| R-003a | Die Software liest vor jeder Messung Gültigkeit und Qualität des 3D- und 2D-Abgleichs über COM und schreibt sie ins Messprotokoll; nicht lesbare Werte werden mit Grund als nicht lesbar protokolliert. | Muss | B (B1), N4 | Im Messprotokoll jeder Messung steht der Block `abgleich` mit den gelesenen Werten bzw. „nicht lesbar“ und Grund; am Messrechner stimmen die Werte mit der PSV-Anzeige überein. | offen |
| R-003b | Die Software prüft vor der Messung den Abgleich gegen konfigurierbare Grenzen (Modus aus, warnen oder verweigern). | Muss | B (B1), N4 | Mit Modus „verweigern“ und ungültigem Abgleich startet kein Scan und die Messung endet mit Fehler „Abgleich“; mit „warnen“ erscheint eine Warnung; Grenzwerte: O9. | offen |
| R-003c | Die Software löst den 2D- bzw. 3D-Abgleich in PSV aus. | Kann | B (B1), N4, F (F1) | offen bis zur Klärung mit dem Betreuer (O9); laut Analyse A1-B13 ist ein COM-Aufruf dafür nicht belegt. | zurückgestellt (F1: Abgleich vorerst ohne Priorität, 2026-12-03) |

## 2 Mess-Warteschlange (Schritt 1)

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-010 | Mehrere Messungen lassen sich in einer Warteschlange anlegen und laufen nacheinander automatisch ab. | Muss | N | Eine Warteschlange mit mindestens drei Messungen läuft ohne Eingriff vollständig durch; je Messung entsteht eine Messdatei. | offen |
| R-011 | Eine Messung ist definiert durch eine in PSV vorbereitete Einstellungsdatei als Basis, optional mit einzelnen geänderten Parametern. | Muss | N | Eine Messung nur mit Einstellungsdatei und eine Messung mit Einstellungsdatei plus geändertem Parameter laufen; die geänderten Parameter stehen im Messprotokoll (R-020). Welche Parameter änderbar sind: offene Frage O3. | offen |
| R-012 | Messungen lassen sich in die Warteschlange einfügen (an beliebiger Position). | Muss | N | Nach dem Einfügen steht die Messung an der gewählten Position und wird dort ausgeführt. | offen |
| R-013 | Noch nicht gestartete Messungen lassen sich aus der Warteschlange entfernen. | Muss | N | Eine entfernte Messung wird nicht ausgeführt; die übrigen laufen unverändert. | offen |
| R-014 | Noch nicht gestartete Messungen lassen sich bearbeiten. | Muss | N | Eine geänderte Messung wird mit den geänderten Werten ausgeführt; laufende und abgeschlossene Messungen sind nicht bearbeitbar. | offen |
| R-015 | Die Reihenfolge noch nicht gestarteter Messungen lässt sich ändern. | Muss | N | Nach dem Umsortieren laufen die Messungen in der neuen Reihenfolge. | offen |
| R-016 | Einfügen, Entfernen, Bearbeiten und Umsortieren (R-012 bis R-015) sind auch während eines laufenden Durchgangs möglich, für alle noch nicht gestarteten Messungen. | Muss | N | Während eine Messung läuft, wird eine wartende Messung geändert und eine neue eingefügt; beide Änderungen werden im selben Durchgang wirksam, die laufende Messung bleibt unbeeinflusst. | offen |
| R-017 | Zwischen zwei Messungen lassen sich Pausenpunkte setzen (z. B. für einen Umbau am Versuchsaufbau); die Warteschlange läuft erst nach Bestätigung durch den Nutzer weiter. | Muss | N | Ein Pausenpunkt hält die Warteschlange an; ohne Bestätigung startet keine weitere Messung, nach Bestätigung läuft sie weiter. | offen |
| R-018 | Ein Durchgang lässt sich jederzeit pausieren, fortsetzen und abbrechen. | Muss | N | Pausieren: nach der laufenden Messung startet keine weitere, bis fortgesetzt wird. Abbrechen: der Durchgang endet, der Zustand jeder Messung ist im Protokoll nachvollziehbar. Verhalten der gerade laufenden Messung beim Abbrechen: offene Frage O1. | offen |
| R-019 | Verhalten bei einer fehlgeschlagenen Messung (z. B. Fehlermeldung der PSV-Software, Zeitüberschreitung): Ein Kästchen „bei Fehler überspringen“ in der Oberfläche legt es fest. Ohne Haken wird der Durchgang pausiert und der Nutzer benachrichtigt (R-025); mit Haken wird die Messung übersprungen, die nächste startet, und der Nutzer wird benachrichtigt. | Muss | N, N6 | Ohne Haken: nach einem Fehler startet keine weitere Messung, bis der Nutzer entscheidet, und eine Benachrichtigung geht heraus. Mit Haken: die fehlerhafte Messung steht als übersprungen im Protokoll, die nächste startet, eine Benachrichtigung geht heraus. | offen |

## 2a Steuerung per Python-Skript (Schritt 1)

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-080 | Anwender steuern die Software aus eigenen Python-Skripten über Funktionen: Warteschlange anlegen, Werte einzelner Messungen ändern, Trockenlauf und Messung starten. Direkte PSV-Einstellungen aus dem Skript sind vorerst nicht Teil. | Muss | D (N1), N5 | Ein Skript legt gegen den Simulator eine Warteschlange an, ändert einen Wert einer Messung und startet einen Trockenlauf; Ablauf und Messprotokoll entsprechen einem gleichen Durchgang aus der Oberfläche. Welche Werte änderbar sind: R-011 bzw. O3. | offen |
| R-081 | Eine echte Messung lässt sich aus einem Skript starten, ohne dass eine Person `MESSEN` eingibt. | Muss | D (N1a), N5, N6 | Am Messrechner startet ein Skript eine echte Messung ohne Startdialog und ohne anwesende Person (auch über Nacht); die Messdatei liegt danach am vorgegebenen Pfad, und das Messprotokoll vermerkt den Start aus dem Skript. Rahmen (N6): Freigabe gilt je Warteschlange (Messreihe); Trockenlauf nur der ersten Messung; nach einem Fehler höchstens 2 Wiederholungen; Warteschlange während der Messung änderbar; bei lokal veränderter Software (`git_dirty`) gesperrt; Generator darf aus dem Skript angeregt werden (Amplitudengrenzen: O16); jeder mit Zugang zum Messrechner darf Skripte nutzen; Verantwortung für den Aufbau beim Prüfling. | offen |

## 2b Messeinstellungen und Probe-Anregung (Schritt 1)

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-090 | Alle Messeinstellungen der PSV-Datenerfassung (Reiter Allgemein, Kanäle, Filter, Frequenz, Fenster, Trigger, SE, Vibrometer, Generator) lassen sich in der Oberfläche und im Skript einstellen. | Muss | F (F2), N6 | Zu jeder Einstellung dieser Reiter gibt es ein Feld in der Oberfläche und einen Parameter im Skript; der Wert wird in PSV gesetzt, zurückgelesen und protokolliert. Was per COM schreibbar ist: O15. | offen |
| R-091 | Eine Messung baut auf einer .set-Datei auf oder wird komplett neu eingestellt. | Muss | F (F2), N6 | Eine Messung nur mit eigenen Einstellungen (ohne .set) läuft im Trockenlauf durch; die Einstellungen stehen im Protokoll. | offen |
| R-092 | Probe-Anregung: Eine Funktion startet den Shaker mit den aktuellen Einstellungen am gewählten Messpunkt (wie die PSV-Dauermessung), zeigt Signal und Aussteuerung und lässt sich stoppen; es entsteht keine Messdatei. In der Oberfläche als Button, auch aus dem Skript aufrufbar. | Muss | F (F3), N6 | Der Button ist ausgegraut, solange Einstellungen oder Messpunkt fehlen; danach startet der Generator, nach „Stopp“ ist er aus, und es liegt keine .svd vor; im Skript gleiches Verhalten. Amplitudengrenzen: O16. | Logik, Skript und Anregungsleiste umgesetzt (nur Simulator); Start gesperrt bis O16 und Laserregeln; am Gerät nicht bestätigt |

## 3 Datenhaltung und Dokumentation

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-020 | Zu jeder Messung wird automatisch ein Messprotokoll erstellt: Einstellungen (wie von der PSV-Software übernommen), geänderte Parameter, Version der PSV-Software und des eigenen Pakets, Zeitstempel, Status, Pfad der Messdatei. | Muss | E (U3), N | Nach einem Durchgang existiert zu jeder Messung ein Protokoll mit allen genannten Angaben; ein Protokoll lässt sich einer Messdatei eindeutig zuordnen. | offen |
| R-021 | Eine Warteschlange lässt sich als Datei speichern und später wieder laden. | Soll | N | Eine gespeicherte und neu geladene Warteschlange enthält dieselben Messungen in derselben Reihenfolge mit denselben Einstellungen. | offen |
| R-022 | Die Messdaten werden aus den Messdateien nach Python übernommen. | Muss | A, E (U4) | Spektren einer Messdatei liegen in Python mit Frequenzachse und Einheiten vor und stimmen mit der Anzeige in der PSV-Software überein. | offen |
| R-023 | Das Messprotokoll (R-020) enthält ausdrücklich Δf, f_max, Linienzahl und Blockdauer (SampleTime). | Muss | L, N3 | Die vier Angaben stehen mit Einheit in jedem Protokoll. | offen |
| R-024 | Nach jedem Scan wird die Frequenzachse der Messdatei mit der Einstellung abgeglichen; Abweichungen werden gemeldet. | Muss | L, N3 | Linienzahl und Δf der Datei werden mit der Einstellung verglichen; bei Abweichung steht eine Warnung im Protokoll, bei Übereinstimmung der Vermerk „Achse geprüft“. Toleranz für Δf: offene Frage O7. | offen |
| R-025 | Die Software benachrichtigt den Nutzer, wenn eine Messung fertig ist, ein Durchgang abgeschlossen ist, eine Messung fehlschlägt oder abbricht und wenn ein Pausenpunkt erreicht ist; per E-Mail an Daniel und Florian über ein eigenes Mail-Konto des Messrechners, zusätzlich Webex, wenn möglich. | Muss | B (B3), N4, N6 | In jedem der Fälle geht eine E-Mail mit Messungsname, Ereignis und Uhrzeit heraus; Webex optional (Zugang: O10). | offen |
| R-026 | Der Dateiname einer Messung ist frei wählbar; ohne Angabe gilt `JJJJ-MM-TT_Messergebnis.svd`. | Soll | N6 | Eine Messung ohne Namensangabe speichert unter dem Standardnamen mit Datum; eine benannte unter ihrem Namen; vorhandene Dateien werden nie überschrieben. | offen |

## 4 Oberfläche

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-030 | Eine grafische Oberfläche ermöglicht die Bedienung der Warteschlange (R-010 bis R-018, R-021). | Muss | N, E (U5) | Alle genannten Funktionen sind über die Oberfläche bedienbar, ohne Skript oder Kommandozeile. | offen |
| R-031 | Die Oberfläche zeigt je Messung den Status (wartend, läuft, fertig, Fehler) und den Fortschritt der laufenden Messung. | Muss | N | Statuswechsel einer Messung erscheinen in der Oberfläche; während eines Scans ist der Fortschritt sichtbar. | offen |
| R-032 | Die Auswertungsoberfläche zeigt das Spektrum direkt an, dazu eine Parameterzeile aus den Einstellungen der Datei. | Soll | L, N3 | Nach dem Öffnen einer Messdatei ist ohne weitere Bedienschritte ein Spektrum sichtbar; die Parameterzeile zeigt mindestens Bandbreite, Linien, Δf, Mittelung und Fenster. Gestaltung über Ablauf C. | offen |

## 5 KI-Assistent

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-040 | Ein KI-Assistent kann aus einer Beschreibung in Alltagssprache eine Warteschlange erstellen. | Kann | N | – | gestrichen (N6, 2026-12-03: KI-Assistent wird nicht umgesetzt) |

## 6 Auswertung (Schritt 2)

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-050 | Spektren je Messpunkt (Komponenten x/y/z bzw. 3D) und das gemittelte Spektrum werden dargestellt. | Muss | A, N | Für eine Messdatei werden die Spektren dargestellt; Werte stimmen mit der PSV-Software überein. | offen |
| R-051 | Übertragungsfunktionen (H1/H2) und Kohärenz werden dargestellt, sofern die Messung einen aktiven Referenzkanal hatte. | Muss | A, N | Für eine Messung mit Referenzkanal werden H1, H2 und Kohärenz dargestellt; Werte stimmen mit der PSV-Software überein. Einheit hängt von der Referenz ab (O4). | offen |
| R-052 | Betriebsschwingformen werden bei gewählter Frequenz auf der Messgeometrie dargestellt. | Muss | A, N | Bei gewählter Frequenz wird die Schwingform auf der Geometrie dargestellt; ohne Referenz oder Trigger wird nur der Betrag gezeigt und das kenntlich gemacht. | offen |
| R-053 | Peak-Suche mit Resonanzfrequenz und Dämpfungsschätzung (−3-dB-Breite) sowie Frequenzbänder mit RMS-Werten. | Muss | A, N | Für eine Messdatei werden Peaks mit Frequenz und Dämpfungsschätzung sowie Band-RMS-Werte ausgegeben; Werte stimmen mit der PSV-Software bzw. mit analytischen Referenzfällen überein. | offen |
| R-054 | Weitergehende Auswertung (z. B. Plausibilitätsprüfungen, Vergleich von Messungen, Modalanalyse). | gestuft | E (U6) | Umfang wird am Entscheidungspunkt nach der Machbarkeitsphase festgelegt. | offen; Vergleich von Messungen als Muss in R-058 (B, 2026-11-09); weitere Verfahren nach Recherche B10 |
| R-055 | Jede Dämpfungsangabe nennt die Bandgrenzen und die Methode (z. B. −3-dB-Breite, Modenfit). | Muss | L, N3 | Zu jedem ausgegebenen ζ stehen untere und obere Bandgrenze in Hz und der Name der Methode. | offen |
| R-056 | Gespeicherte Zeitdaten werden gelesen; Spektren und H1 werden unabhängig von PSV berechnet. | Kann | L, N3 | Für eine Messdatei mit Zeitdaten stimmen die eigenen Spektren bzw. H1 mit PSV überein. Abweichungen zu PSV bzw. Waage werden nur ausgegeben, es gibt keine Bestanden-Schwelle (O8 geschlossen, N6; Festlegung Nutzer 2026-12-16 zu FG-07). | Rechenkern umgesetzt (f97e147); Leser für Zeitdaten offen |
| R-057 | Plausibilitätsprüfung: Masse aus der Massenlinie geschätzt und gegen die gewogene Masse gestellt. | Kann | L, N3 | Geschätzte und gewogene Masse (eine Zahl m_w in kg) werden gemeinsam mit ihrer Abweichung, dem Massenband (Pflichtangabe) und der Methode ausgegeben. Abweichungen zu PSV bzw. Waage werden nur ausgegeben, es gibt keine Bestanden-Schwelle (O8 geschlossen, N6; Festlegung Nutzer 2026-12-16 zu FG-07). | Rechenkern umgesetzt (f97e147); Eingabe der gewogenen Masse und Oberfläche offen |
| R-058 | Zwei oder mehr Messungen lassen sich vergleichen; ihre Auswertungen lassen sich nebeneinander darstellen. | Muss | B (B4), F (F4) | Bis zu vier Messdateien sind gleichzeitig geöffnet; dieselbe Ansicht (z. B. Spektrum oder FRF) erscheint für alle nebeneinander bzw. überlagert und eindeutig beschriftet. | offen |
| R-059 | Der Nutzer kann eigene Diagramme zusammenstellen: frei wählbare Größen, Messpunkte und Messungen in einem Diagramm. | Muss | B (B5), N4 | Aus mindestens zwei Messpunkten oder Messungen entsteht ein gemeinsames Diagramm mit gewählter Größe (z. B. \|H1\| oder Kohärenz) und Legende; es lässt sich als Bild speichern. | offen |
| R-070 | Messwerte lassen sich in ein lokales Koordinatensystem transformieren: Der Nutzer wählt einen Messpunkt; die z-Achse ist die Flächennormale aus der PSV-Geometrie in diesem Punkt, x und y liegen tangential; die Auswertungen werden vom Ursprungs- in dieses Koordinatensystem umgerechnet. | Muss | B (B6), F (F5), N6 | An einem gewählten Punkt zeigt die Software die Komponenten x, y, z im lokalen System; an einem Referenzfall mit bekannter Normale stimmen sie mit dem Sollwert überein (Toleranz aus der Fachgrundlage FG-06: atol 5e-11 für die gerundeten Tabellenwerte). Festlegungen 2026-12-16: ein lokales Koordinatensystem am gewählten Punkt, x' = projizierte globale x-Achse, z' = Normale aus dem Elementnetz, Option „Normale umkehren“; Sicherheitsgrad „plausibel“, Hinweis „M12 Annahme“ bis zur Bestätigung am Gerät. | umgesetzt (Kern 411e5fe, GUI c7adfd0), am Gerät nicht bestätigt (M12 Annahme) |
| R-071 | Betriebsschwingformen lassen sich als Animation darstellen. | Muss | B (B7) | Bei gewählter Frequenz zeigt die Software eine animierte Schwingform auf der Messgeometrie; die Phase der Bewegung entspricht der dargestellten Phase. | offen |
| R-072 | Die Visualisierungen der PSV-Software werden in der Software nachgebildet, soweit sinnvoll; keine genaue Nachbildung. Vorrang haben die Messeinstellungen (R-090). | Kann | B (B8), N6 | Umfang wird bei Bedarf festgelegt. | eingeschränkt (N6, 2026-12-03) |
| R-073 | Ausschnitte lassen sich einfach darstellen: Achsenbereiche (Frequenz, Betrag, Phase) und Skalierung (linear/logarithmisch) sind direkt einstellbar. | Muss | B (B9) | In jeder Diagrammansicht lassen sich unterer und oberer Achsenwert eingeben und die Skalierung umschalten; die Einstellung bleibt beim Wechsel des Messpunkts erhalten. | offen |
| R-074 | Die Software erzeugt automatisch einen Bericht als Jupyter-Notebook (vorgesehen gegen Ende der Arbeit). | Kann | D (N2), N5 | Zu einer Messung bzw. einem Durchgang entsteht ohne Handarbeit ein ausführbares Notebook; Inhalte: O14. | offen |
| R-075 | Kennwerttabelle: Resonanzfrequenz, Dämpfung (mit Band und Methode, R-055) und Amplitude je Mode für bis zu drei Messungen nebeneinander. | Muss | F (F4), N6 | Für drei geöffnete Messungen zeigt eine Tabelle je Mode die Kennwerte jeder Messung in eigenen Spalten. | umgesetzt (Ansicht 6, Commit 8fddd61), am Gerät nicht bestätigt |
| R-076 | Schwingformvergleich zwischen Messungen mit MAC; Punktzuordnung über das Punktlabel. | Muss | F (F4), N6 | Für zwei Messungen erscheint die MAC-Matrix der gewählten Moden; identische Messungen ergeben auf der Diagonale 1. | umgesetzt (Ansicht 6, Commit 8fddd61), am Gerät nicht bestätigt |
| R-077 | Gegenprobe der Dämpfung mit einer externen Modalanalyse-Bibliothek. | Kann | N6 | künftiger optionaler Punkt | offen |
| R-078 | Vorher/Nachher-Vergleich: Zwischen zwei Messungen werden Frequenzverschiebung und Amplitudenänderung je Mode ausgegeben, mit den Werten aus ECSS-E-ST-10-03C Rev.1 (Frequenzverschiebung < 5 %, Amplitude < 20 %) als Bezug; kein Bestanden-Urteil. | Kann | Entscheidung Nutzer, 2026-12-16 (O17) | Für zwei geöffnete Messungen erscheinen je Mode Δf in % und Amplitudenverhältnis; die ECSS-Werte stehen als Referenz daneben. | offen |
| R-079 | Qualitäts- und Konsistenzmaße (V-C): Kohärenzkarte über die Punkte, Prüfung der Antriebspunkte, AutoMAC, Phasenkollinearität, jeweils nur ausgegeben. | Kann | Entscheidung Nutzer, 2026-12-16 (V-C, Auswertungsübersicht 2026-12-02) | Für eine Messdatei zeigt die Software mindestens eines der Maße je Punktmenge; Umfang wird mit der Fachgrundlage festgelegt. | offen |
| R-082 | Starrkörperanalyse und Lagerungsgüte (V-E): Anteil Starrkörperbewegung und Abstand zwischen Aufhängungs- und erster Elastikfrequenz werden berichtet, kein Urteil. | Kann | Entscheidung Nutzer, 2026-12-16 (V-E) | Für eine Messdatei werden beide Größen mit Einheit ausgegeben; Grundlage ECSS-E-ST-32-11C 5.3.2.2 (informativ). | offen |
| R-083 | UFF-Export (V-G): Messdaten lassen sich für Fremdsoftware zur Modalanalyse als UFF-Datensätze exportieren. | Kann | Entscheidung Nutzer, 2026-12-16 (V-G) | Eine exportierte UFF-Datei lässt sich in einer Fremdsoftware einlesen; Datensatztypen werden mit der Fachgrundlage festgelegt. | offen |

## 7 Qualität und Rahmen

| ID | Anforderung | Priorität | Quelle | Akzeptanzkriterium | Status |
|---|---|---|---|---|---|
| R-060 | Die Software ist in Python 3.11 umgesetzt. | Muss | N (2026-10-21), K | Projekt läuft mit Python 3.11; `requires-python = ">=3.11,<3.12"`. | offen |
| R-061 | Die Software ist ohne Messgerät testbar (Simulator der COM-Schnittstelle). | Muss | K | Alle Funktionen außer dem Gerätezugriff laufen in automatisierten Tests gegen den Simulator. | offen |
| R-062 | Die Prüfungen aus `KONVENTIONEN.md` sind erfüllt (Stil, Typprüfung, Tests mit mindestens 90 % Abdeckung). | Muss | K | Die Standard-Prüfung läuft fehlerfrei. | offen |

## 8 Nicht Teil der Arbeit

Noch nicht festgelegt; mit dem Betreuer zu klären (Erwartungsmanagement F19).

- Bedienung von einem anderen Rechner über eine eigene Netzsteuerung; Fernbedienung erfolgt über Remotedesktop (B, B2).
- KI-Assistent für Warteschlangen (R-040 gestrichen, N6).
- Statistik über Wiederholmessungen als eigene Funktion; Wiederholungen legt die Fachperson als Warteschlange an (N6).
- Abgleich mit einem FE-Modell (kein Modell vorhanden, N6).
- Summen- und Indikatorfunktion CMIF (V-I): nur als Ausblick in der Thesis benannt (Entscheidung Nutzer, 2026-12-16).

## 9 Offene Fragen

| Nr. | Frage | Auswirkung | Bezug |
|---|---|---|---|
| **O1** | **WICHTIG – mit dem Betreuer abzuklären:** Was soll passieren, wenn eine Messung fehlschlägt (Fehlermeldung von PSV, Zeitüberschreitung)? Pausieren und nachfragen, überspringen, ganz abbrechen oder einstellbar? Was passiert mit der gerade laufenden Messung beim Abbrechen? **Beantwortet (N6, 03.12.):** siehe R-019. | Kern der Ablaufsteuerung und des unbeaufsichtigten Betriebs | R-018, R-019 |
| O2 | Hat der Messrechner Internetzugang, und welcher KI-Dienst darf genutzt werden (Datenschutz, Institutsvorgaben)? **Teilweise beantwortet (L, 02.11.):** Internet vorhanden (Pakete aus dem Internet installiert); zulässiger KI-Dienst offen. **Entfällt (N6):** R-040 gestrichen. | Machbarkeit des KI-Assistenten | R-040 |
| O3 | Welche Parameter sollen je Messung gegenüber der Einstellungsdatei änderbar sein (z. B. Bandbreite, Linien, Mittelung, Anregung)? | Umfang von R-011 und der Oberfläche | R-011 |
| O4 | Wird die Anregungskraft gemessen (Kraftsensor, Impulshammer)? **Beantwortet (L, 02.11.):** ja, Impedanzkopf PCB 288D01, Kraft auf Ref1 (40,31 N/V), Beschleunigung auf Ref2; Polarität offen (M8). | Einheit und Aussagekraft der Übertragungsfunktionen | R-051, Erwartungsmanagement F10 |
| O5 | Wie sollen Messdateien und Protokolle benannt und abgelegt werden? **Teilweise beantwortet (L, K):** Ablage unter `D:\Messdaten\DAL\BA Jakob Busch`, nicht unter `PyCharmProject`; Benennung offen. **Beantwortet (N6):** frei wählbar, Standard `JJJJ-MM-TT_Messergebnis.svd` (R-026). | Datenhaltung, Wiederfinden | R-020 |
| O6 | Darf Python 3.11 mit pywin32 auf dem Messrechner installiert werden? **Beantwortet (L, 02.11.):** ja, Python 3.11.9 und pywin32 312 installiert, I1–I7 bestanden. | Voraussetzung für R-001 am Gerät | Erwartungsmanagement F4 |
| O7 | Mit welcher Toleranz gilt Δf aus der Datei als gleich der Einstellung? **Geschlossen (N6):** keine Abweichung beobachtet, nicht relevant. | Prüfkriterium von R-024 | R-024 |
| O8 | Welche Abweichung ist bei R-056 (Spektren/H1 gegen PSV) und R-057 (Masse) zulässig? **Geschlossen (N6):** nicht relevant. | Prüfkriterien der Kann-Anforderungen | R-056, R-057 |
| O9 | Fragen A1–A6 an den Betreuer zum Abgleich (Umfang lesen/prüfen/auslösen, Methode, Ergebnis- und Grenzwerte, Bewegung ohne Aufsicht, Verhalten bei ungültigem Abgleich, Protokollierung), Wortlaut in `in_progress/analysen/2026-11-09_A1-B13_alignment-benachrichtigung.md`. Laut Analyse ist das Auslösen per COM nicht belegt; geplant werden zunächst Lesen und Prüfen (Nutzer, 2026-11-09). | Akzeptanzkriterium und Ablauf von R-003 | R-003 |
| O10 | Fragen W1–W8 an den Betreuer zur Benachrichtigung (Kanal, Webex Bot/Webhook und Konto, E-Mail-Server, Datenschutz, Netzfreigabe, Menge, Fehlerfälle, Zustellfehler), Wortlaut in `in_progress/analysen/2026-11-09_A1-B13_alignment-benachrichtigung.md`. **Teilweise beantwortet (N6):** E-Mail an Daniel und Florian über eigenes Konto des Rechners; Webex wenn möglich; Zugang wird beim Paket geklärt. | Machbarkeit und Kanal von R-025 | R-025 |
| O11 | Welche Formen für die Transformation (Kugel, Zylinder, Freiform)? Woher kommt die Normale (PSV-Geometrie oder vorgegebene Form)? Welche Toleranz? **Beantwortet (N6):** Normale aus der PSV-Geometrie am gewählten Messpunkt (R-070). | Umfang und Prüfkriterium von R-070 | R-070 |
| O12 | Welche PSV-Visualisierungen genau sollen übernommen werden (z. B. Farbdarstellung auf der Geometrie, Kurvenansichten, Mittelwertansicht, Animation)? **Beantwortet (N6):** keine genaue Nachbildung, Vorrang Messeinstellungen (R-072). | Prüfliste von R-072 | R-072 |
| O13 | Was ersetzt bei einer Messung aus dem Skript die Bestätigung durch eine Person (z. B. gelten die Freischaltbedingungen Verbindung, Git-Hash, Messdaten-Ordner, Trockenlauf vorher; ausdrückliche Freigabe im Skript; Verantwortung für den Aufbau mit Anregung/Shaker)? Mit den Betreuern zu klären; Plan zur Freigabe durch den Nutzer. **Beantwortet (N6, 03.12.):** siehe R-081. | Sicherheitskonzept und Akzeptanzkriterium von R-081 | R-081 |
| O14 | Was soll der Jupyter-Bericht enthalten (z. B. Protokoll, Spektren, Peaks, Animation), und für welche Einheit entsteht er (je Messung oder je Durchgang)? | Umfang von R-074 | R-074 |
| O15 | Welche PSV-Messeinstellungen lassen sich per COM schreiben (Machbarkeitsanalyse)? | Umfang von R-090 | R-090 |
| O16 | Welche Amplitudengrenzen gelten für Probe-Anregung und Skript-Messungen (Daniel/Florian)? | Sicherheit von R-092, R-081 | R-092, R-081 |
| O17 | Soll es einen Vorher/Nachher-Vergleich als Auswertefunktion geben? (ECSS-E-ST-10-03C Rev.1: Frequenzverschiebung < 5 %, Amplitude < 20 %, normativ für Umwelttests) **Beantwortet (Nutzer, 2026-12-16):** ja, als Kann, nur berichten (R-078). | neue Anforderung R-078 | R-058, R-078 |

## Änderungsprotokoll

| Datum | Änderung | Quelle |
|---|---|---|
| 2026-10-26 | Erstfassung (R-001 bis R-062, O1 bis O6) | A, E, N, K |
| 2026-11-03 | R-002, R-023, R-024, R-032, R-055, R-056, R-057 ergänzt; O2, O5 teilweise und O4, O6 beantwortet; O7, O8 neu | L, N3 |
| 2026-11-09 | R-003, R-025, R-058, R-059, R-070–R-073 ergänzt (Muss); R-054 Status ergänzt; Abgrenzung Netzsteuerung; O9–O12 neu | B, N4 |
| 2026-11-09 | R-003 aufgeteilt in R-003a (lesen), R-003b (prüfen), R-003c (auslösen, offen) | N4, Analyse A1-B13 |
| 2026-11-23 | R-080, R-081 (Muss) und R-074 (Kann) ergänzt; O13, O14 neu | D, N5 |
| 2026-12-03 | R-090–R-092, R-075, R-076 (Muss), R-026 (Soll), R-077 (Kann) neu; R-019, R-025, R-058, R-070, R-081 präzisiert; R-003c und R-072 auf Kann; R-040 gestrichen; O1, O5, O11–O13 beantwortet, O2/O7/O8 geschlossen, O10 teilweise; O15–O17 neu; Reihenfolge: Messsoftware und Skript, parallel Auswertung, dann Benachrichtigung, dann Jupyter-Bericht | F, N6 |
| 2026-12-16 | R-078, R-079, R-082, R-083 (Kann) neu (O17, V-C, V-E, V-G); V-I nur Ausblick (Nicht Teil); R-056, R-057 präzisiert (O8 geschlossen, m_w, Band Pflicht, nur ausgeben); R-070 präzisiert (FG-06); Status R-070, R-075, R-076, R-092, R-056, R-057 nachgezogen; O17 beantwortet | Entscheidung Nutzer, FG-06, FG-07 |
| 2026-12-21 | R-058 präzisiert: bis zu vier (statt drei) gleichzeitig geöffnete Messdateien; entspricht dem Stand der Umsetzung (Ansicht 5 bis zu vier Serien; die Vergleichsansicht 6 mit Kennwerten und MAC lässt höchstens drei zu) | Entscheidung Nutzer, 2026-12-21 |
