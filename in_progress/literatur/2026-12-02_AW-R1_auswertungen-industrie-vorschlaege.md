# AW-R1 Teile b und c: Auswertungen in Industrie und Luft-/Raumfahrt, Vorschlagsliste für das Paket (Stand 2026-12-02)

**Auftrag:** (b) Welche Auswertungen setzen Unternehmen und Einrichtungen ein, die Strukturtests durchführen oder Software dafür anbieten, und welche Vorteile nennen sie? (c) Daraus eine belegte Vorschlagsliste für das Paket, mit Abgleich gegen PSV (Teil a) und gegen FA-B10 (V1-V12).
**Charakter:** Recherche. Die Priorisierung in Abschnitt 4 ist ein **Vorschlag**, keine Entscheidung; keine Lastenheft-Änderung.

## 0 Wichtige Grenzen (bitte zuerst lesen)

1. **Nur Websuche war erreichbar.** Jeder direkte Abruf (`WebFetch`, `curl`) scheiterte: `ecss.nl`, `elib.dlr.de`, `www.dlr.de`, `community.sw.siemens.com`, `blogs.sw.siemens.com` sind in der Sitzung nicht freigegeben (Host nicht auflösbar bzw. Proxy 403). Alle Aussagen unten aus dem Web stammen deshalb aus **Suchtreffer-Zusammenfassungen**, nicht aus gelesenen Seiten oder PDFs.
2. **Prüfstand der Web-Quellen: `metadaten` bzw. `ungeprüft`.** Beide Stufen erlauben **keine** belegte inhaltliche Aussage in der Thesis. Die Spalte „genannter Vorteil“ unten gibt wieder, was die Zusammenfassung dem Treffer zuschreibt; sie ist ein **Hinweis**, den vor dem Zitieren der Volltext bestätigen muss.
3. **Hersteller-Seiten sind Werbung, kein Wirksamkeitsbeleg.** Gekennzeichnet als `[Herst.]`. Sie belegen höchstens, **dass** eine Auswertung angeboten wird, nicht, dass sie besser ist.
4. **Keine Zahlenschwellen übernommen.** Schwellen für MAC, Kreuzorthogonalität oder Frequenzabweichung tauchten nur in Zusammenfassungen von Projektberichten auf (Abschnitt 6) und sind **nicht zitierfähig**.
5. Teil a (PSV) stützt sich dagegen auf **gelesenen Volltext** der Polytec-Unterlagen; siehe `2026-12-02_AW-R1_psv-auswertungen.md` (Nummern „a 3.9“ usw. verweisen dorthin).

Kennzeichnung: `[Herst.]` Hersteller/Software, `[Norm]` Norm/Handbuch einer Normungsorganisation, `[Anw.]` Anwender/Forschungseinrichtung (Luft- und Raumfahrt), `[Fach]` Fachartikel/Buch, `[PSV]` gelesene Polytec-Unterlage. Der `bibkey` verweist auf `literatur.bib` (alle neuen Einträge `metadaten`).

## 1 Teil b: Wer setzt welche Auswertung ein (Ergebnis der Recherche)

### 1.1 Hersteller und Software für Strukturtests

| Quelle (bibkey) | Typ | Genannte Auswertungen | Genannter Vorteil (Suchtreffer, nicht gelesen) |
|---|---|---|---|
| Siemens Simcenter Testlab: `siemenstestlabvalidation`, `siemenstestlab2506`; vorhanden `siemenstestlabpolytec` | [Herst.] | Stabilisierungsdiagramm mit PolyMAX, Modalsynthese (FRF-Synthese), MAC und Auto-MAC, „MAC Contribution Analysis“, Komplexitätsprüfung, Kohärenz auf der Geometrie, Driving-Point-Prüfung; automatische Polauswahl (Add-in); Modenliste, Auto-MAC, Stabilisierungsdiagramm, FRF-Synthese und Schwingformen in einem Dashboard (Version 2506); Daten scannender Vibrometer laut `siemenstestlabpolytec` über Universal File | Stabilisierungsdiagramm als visuelle Hilfe, welche Moden in den FRF stecken; MAC kann auf unzureichende Messpunktauswahl hinweisen; Contribution Analysis nennt Knoten, die den mittleren MAC senken; Kohärenz auf der Geometrie zeigt Gebiete schlechter Anregung (Kohärenz sinkt mit Abstand vom Erreger). Lokale Moden können im Diagramm schlecht erscheinen, ein schlecht platzierter Erreger schwächt das Diagramm. PolyMAX in Testlab Neo ist tokenpflichtig (Lizenz). Dashboard und „KI-gestützte Modenliste“ sind **Herstellerwerbung** |
| m+p international, m+p Analyzer: `mpanalyzer` | [Herst.] | klassische und operationelle Modalanalyse, ODS, SDOF/MDOF, Polyreference Time Domain, p-LSCF (Polyfreq), Modell-Validierungsmodul, Wizards (MDOF-Wizard für wiederholte/eng liegende Moden); optionale Module: MIMO, Sweep/Stepped Sine, Ground Vibration Testing mit Normal Mode Tuning; Schnittstelle zu FEMtools (FE-Modellabgleich) | genannte Anwendungen: Fehlersuche, Strukturänderungen, FE-Modellvalidierung und -anpassung, Ground Vibration Testing. Funktionsumfang und Lizenzstruktur sind Herstellerangaben |
| HBK BK Connect: `hbkods`, `bkconnectstructural` | [Herst.] | ODS (Zeit, spektral, nicht-stationär), Modal Analysis (Ein- und Mehrfachreferenz), Correlation Analysis (Geometry Alignment, CrossMAC, Kreuzorthogonalität), OMA über PULSE-Module, geometriegeführte Messung (eigene Lizenz) | Trennung in Module je Aufgabe; Zuordnung Aussage zu Seite unsicher (siehe bib-Eintrag) |
| Dewesoft: `dewesoftmodal` | [Herst.] | FRF mit Kohärenz als Qualitätsprüfung, ODS (ohne künstliche Anregung, aber kein Modalmodell), AutoMAC, Stabilisierungsdiagramm, CMIF über Singulärwertzerlegung, FRF-Synthese | Kohärenz: niedrige Werte an Peaks heißen Messung wiederholen; FRF-Synthese vergleicht synthetisierte mit gemessenen FRF; die eingebauten Parametertools des Modal-Test-Moduls gelten laut Schulung nur für leicht gedämpfte, gut getrennte Moden, das Modal-Analysis-Plugin ist eine **separate Lizenz** |
| Polytec (selbst): `polytecfevalidation`, `polytecmimoan`, `polytecaerospace`; gelesen: Teil a | [Herst.] | Abgleich Eigenwerte und Eigenvektoren mit FE-Modell, Curve Fitting vor dem Vergleich (gemessene Moden sind sonst noch gekoppelt), Korrelation über Frequenz, Dämpfung und MAC mit **PolyWave** (Curve Fitting, MAC); Curve Fitting alternativ mit FEMtools; ODS/3D-Daten für FE-Validierung | PSV selbst enthält laut gelesenen Unterlagen **kein** MDOF-Curve-Fitting (a 5.12), sondern verweist an Fremdsoftware; Polytecs eigenes Curve-Fitting-Werkzeug (PolyWave) wird nur als Name in `05.1 PSV_Software_II_Messablauf`, PDF-Seite 25, genannt |
| Vibrant ME’scope: vorhanden `schwarz1999ods` (unsicher), Treffer Tutorial-Texte | [Herst.] | ODS aus FRF am Resonanzpeak, Curve Fitting, Stabilitätsdiagramm | ODS an einer dominanten Mode nähert die Mode Shape an (Treffer-Zusammenfassung, Quelle `schwarz1999ods` unsicher) |

### 1.2 Luft- und Raumfahrt: Normen, Handbücher, Anwender

| Quelle (bibkey) | Typ | Genannte Auswertung | Hinweis |
|---|---|---|---|
| ECSS-E-ST-32-11C „Modal survey assessment“ (31.07.2008): `ecss2008modalsurvey` | [Norm] | definiert MAC, AutoMAC (Sonderfall des MAC, symmetrische Matrix; nützlich, um zu prüfen, ob die gewählte Menge von Freiheitsgraden für MAC zwischen Test und Analyse taugt) und CoMAC; Abschnitt „Criteria for mathematical model quality“ (5.8.2) | **Schwellen und Anforderungen nicht gelesen.** Wichtig: FA-B10 verweist für „Modellvalidierung“ auf `ecss2012testing`/`ecss2022testing`; das sind ECSS-E-ST-10-03C (Testing). Die Norm zur Modalauswertung ist 32-11C; Zuordnung im Experten-Dokument prüfen |
| ECSS-E-HB-32-26A Spacecraft mechanical loads analysis handbook (19.02.2013): `ecss2013loadshb` | [Norm] | Belastungsanalyse (Kontext), Relevanz für Auswertung nur vermutet | nur Existenz belegt |
| DLR (Göge, Sinapius, Füllekrug, Link 2005): `goege2005linearity` | [Fach]/[Anw.] | **Linearity Plots**: Resonanzfrequenz einer Mode über dem Anregungspegel zur Erkennung nichtlinearen Verhaltens | Treffer-Zusammenfassung; Inhalt nicht gelesen |
| DLR GVT, vorhanden `goege2007gvt`, `goege2006overview` | [Anw.] | Ground Vibration Testing großer Flugzeuge, Vergleich Phasenresonanz/Phasentrennung | beide Einträge `metadaten`, unverändert |
| Pappa, Elliott, Schenk 1993: `pappa1993cmi` | [Fach] | Consistent-Mode-Indicator (CMI = EMAC × MPC) als Konsistenzmaß je identifizierter Mode, Wert 0 bis 100 % | Hinweis auf R-7 aus FA-B10; Autorenreihenfolge unsicher |
| Bies, Hamid 1980: `bies1980power` | [Fach] | Power-Injection-Methode für Verlust- und Kopplungsverlustfaktoren | nur Existenz und Zuordnung zur Methode (mehrere unabhängige Zitate); Voraussetzung für V3 in FA-B10 |
| Stanbridge, Ewins 1999: `stanbridge1999sldv` | [Fach] | Modalprüfung mit scannendem LDV, kontinuierliche Abtastung | Treffer nennt weniger Daten und geringeres Speckle-Rauschen gegenüber gestuftem LDV; ergänzt vorhandenes `rothberg2017ldvreview` |
| Allemang, Brown 1998; Shih u. a. 1988: `allemang1998unified`, `shih1988cmif` | [Fach] | einheitliche Matrix-Polynom-Darstellung (LSCE, PTD, ITD, ERA, RFP, PFD, CMIF); Einführung der CMIF | Herkunft der CMIF (V8, R-6b in FA-B10) |

### 1.3 Querschnitt: Welche Auswertung taucht bei wem auf

Die Tabelle zeigt nur, was die Suchtreffer **nennen**; „–“ heißt „im Treffer nicht genannt“, nicht „nicht vorhanden“.

| Auswertung | Siemens | m+p | HBK | Dewesoft | Polytec | Norm/Anwender |
|---|---|---|---|---|---|---|
| FRF + Kohärenz als Qualitätsprüfung | ja | – | – | ja | PSV: ja (a 2.3) | – |
| ODS-Analyse | – | ja | ja | ja | PSV: ja | – |
| MDOF-Identifikation (LSCF/PolyMAX), Stabilisierungsdiagramm | ja | ja (p-LSCF) | ja (Modal Analysis) | ja | PolyWave | `peeters2004polymax` (vorhanden, `metadaten`) |
| FRF-Synthese zur Güte der Anpassung | ja | – | – | ja | – | – |
| MAC / AutoMAC | ja | – | ja (CrossMAC) | ja | PolyWave; PSV a 3.9 | ECSS-32-11C (Definition) |
| Test-Analyse-Korrelation (Frequenz, MAC, Kreuzorthogonalität) | – | ja (FEMtools) | ja | – | ja (Frequenz, Dämpfung, MAC) | ECSS-32-11C; Projektberichte (nicht zitierfähig, Abschnitt 6) |
| Linearitätsprüfung | – | – | – | – | PSV: harmonischer Cursor THD (a 4.5), Zweipegel manuell | DLR (Göge 2005) |
| Phasenresonanz (Normal Mode Tuning) | – | ja (Modul GVT/NMT) | – | – | – | DLR/ONERA (Hinweis, Abschnitt 6) |
| Export als UFF für Fremdsoftware | ja (Testlab liest UFF) | – | – | – | PSV exportiert UFF (a 5.3) | – |

## 2 Teil c: Datenlage unseres Pakets (Annahmen aus dem Auftrag und FA-B10 Abschnitt 0)

- Messdateien (`.svd`): gemittelte Spektren AP, CP, ABS, CPH je Punkt und Kanal, Geometrie, Punktstatus; **keine Zeitdaten, keine Einzelblöcke**.
- Anregung an **einer** Stelle (Shaker, Impedanzkopf: Ref1 Kraft, Ref2 Beschleunigung); Δf = 0,625 Hz, 1600 Linien bis 1000 Hz (FA-B10 AN3).
- Aus AP und CP ist H1 je Punkt ableitbar (CP des Kanals mit Referenz geteilt durch AP der Referenz); die Kohärenz ist aus den gemittelten AP und CP ableitbar. Das ist **eine Folgerung aus den Definitionen** (TM S. 3-4/3-5), nicht ausdrücklich in den Dateien geprüft.
- Reziprozität, Mehrfachanregung (MIMO), Hammerauswertung und Zeitbereichsverfahren sind mit dieser Datenlage **nicht** möglich (FA-B10 V9, V12).

## 3 Vorschlagsliste (Vorschlag, keine Entscheidung)

Machbarkeit: **ja** = aus vorhandenen Daten berechenbar, **bedingt** = braucht zusätzliche Eingaben oder Messungen, **nein** = mit der Datenlage nicht möglich. PSV: ja/teilweise/nein mit Verweis auf Teil a (volltext). Stärke der Belege: **stark** = gelesene Quelle, **mittel** = mehrere unabhängige `metadaten`-Treffer, **schwach** = ein Treffer, Hersteller allein oder keine Quelle.

| Nr. | Name | Kurzbeschreibung | Vorteil/Nutzen für Strukturtests | Quelle(n) | PSV kann es? | Machbarkeit mit unseren Daten | FA-B10 |
|---|---|---|---|---|---|---|---|
| **V-A** | Messreihen-Statistik, Wiederholbarkeit, Vorher/Nachher-Vergleich | Kennwerte (Spitzenfrequenz, ζ, Höhe, MAC) über mehrere Messungen mit Streuung und Pass/Fail gegen vom Nutzer gesetzte Schwellen | Wiederholbarkeit ist Kernaussage jedes Tests; passt zu unbeaufsichtigten Messreihen (R-010) | **keine belastbare Quelle** für Vorher/Nachher-Kriterien gefunden (ECSS-Testing nicht gelesen). Stütze nur indirekt: `goege2005linearity` (Parameteränderung als Prüfgröße), DLR-Bericht 2025 zum automatisierten Tracking von Eigenfrequenz und Dämpfung (Hinweis, Abschnitt 6) | **teilweise**: Koppeln/Animieren mehrerer Messungen (a 2.12, S11 Folie 33-34), kombinierte Datei (S11 Folie 35-36), Signalprozessor mit `FrameUnion`, `StatMean`, `StdDev` (a 3.4, 3.7) erlaubt Handrechnung; kein reproduzierbares Pass/Fail | **ja**, braucht aber mehrere Dateien (n ≥ 3) mit gleicher Frequenzachse | = V1; bestätigt, Quellenlücke R-3 bleibt offen |
| **V-B** | Linearitätsprüfung mit mehreren Anregungspegeln (Linearity Plot) | Resonanzfrequenz, ζ und |H| über dem Pegel auftragen; Abweichung gegen Zufallsunsicherheit | Alle FRF-, Modal- und ζ-Verfahren setzen Linearität voraus; Aufhängung/Fügestellen nichtlinear; in der Flugzeug-GVT üblich | `goege2005linearity` (mittel, `metadaten`: Resonanzfrequenz über Anregungspegel); [PSV] TM S. 7-1 (Linearität wichtig, manche Anregungssignale mitteln Nichtlinearität heraus); Hinweise auf weitere DLR-Arbeiten (Abschnitt 6) | **teilweise**: harmonischer Cursor mit THD bei Sinusanregung (a 4.5); Pegelvergleich manuell im Signalprozessor (Division zweier FRF) | **ja**, wenn mindestens zwei, besser drei oder mehr Pegel gemessen werden (Pegelplanung ist offen, FA-B10 V2) | = V2; bestätigt; **neu:** die DLR-Darstellung arbeitet mit mehr als zwei Pegeln |
| **V-C** | Qualitäts- und Konsistenzmaße für Messdaten und Moden | Kohärenzkarte auf der Geometrie, Antriebspunkt-Plausibilität (Ref2/Ref1), AutoMAC als Prüfung der Messpunktmenge, Phasenkollinearität/Komplexität der Schwingform, Ausreißerpunkte | erkennt schlechte Anregungsgebiete, unzureichende Punktauswahl und unzuverlässige ODS, bevor Ergebnisse interpretiert werden | `ecss2008modalsurvey` (AutoMAC-Zweck laut Treffer, **mittel**); `siemenstestlabvalidation`, `dewesoftmodal` (Kohärenz, AutoMAC; Herst.); `pappa1993cmi` (MPC/CMI, mittel) | **teilweise**: Kohärenz anzeigbar (a 2.3), Ausreißerauswahl (a 4.10), MAC per Formel (a 3.9); AutoMAC, Phasenkollinearität, Kohärenzkarte als Auswertung **nicht** gefunden | **ja** (aus ODS an Peaks bzw. H1; ODS ist nur bei getrennten, schwach gedämpften Moden eine gute Näherung der Eigenform, FA-B10 V6) | = V5; bestätigt; **neu:** AutoMAC als eigener Punkt, Kohärenzkarte, Beleg für MPC (R-7) |
| **V-D** | Test-Analyse-Korrelation (Frequenzabweichung, MAC, Kreuzorthogonalität) | gemessene Eigenfrequenzen und -formen gegen FE-Modell | Zweck vieler Strukturtests ist Modellvalidierung; alle genannten Hersteller bieten Korrelation an | `ecss2008modalsurvey` (MAC-Familie, mittel); `bkconnectstructural`, `mpanalyzer`, `polytecfevalidation` (Herst.); Schwellen nur aus nicht zitierfähigen Berichten (Abschnitt 6) | **teilweise**: Import von UFF/ME’Scope als `usr`-Daten und MAC-Formel (a 5.9, 3.9); kein Abgleich mit externen Modellen, Geometrieimport dient der Messgeometrie | **bedingt**: Messseite ja; **FE-Seite fehlt** (Modell, Knoten, Modenvektoren, Zuordnung Messpunkt/Knoten); Kreuzorthogonalität braucht zusätzlich Massenmatrix | = V6; bestätigt; Blocker FE-Daten unverändert |
| **V-E** | Starrkörperanalyse und Lagerungsgüte (6-FHG-Fit) | Anteil Starrkörperbewegung der gemessenen 3D-Geschwindigkeit, Abstand Aufhängungs- zu erster Elastikfrequenz | beurteilt Frei-frei-Näherung der Aufhängung | **keine belastbare Quelle** für das Kriterium; nur ungeprüfte Hinweise auf eine 10:1-Faustregel und Warnungen vor ihrer Pauschalität (Abschnitt 6) | **nein** in den gelesenen Stellen (Animation ja, Trennung nicht) | **ja** (Geometrie + 3D-Phase); Aussagekraft hängt am Raster | = V4; Kriterium R-4 weiter ohne Quelle |
| **V-F** | Modalparameter-Identifikation als Brücke (UFF-Export, Fremdbibliothek als Gegenprobe) | globale Pole, Schwingformen, Stabilisierungsdiagramm, FRF-Synthese; nicht als Eigenbau | In **allen** betrachteten kommerziellen Paketen Kernfunktion; PSV hat sie nicht (a 5.12) | `peeters2004polymax` (vorhanden); `allemang1998unified`; Hersteller: Siemens, m+p, HBK, Dewesoft | **nein** (Export an Fremdsoftware, a 5.3-5.5, 5.12) | **ja** für SIMO-FRF (eine Referenz); Skalierung hängt am Vorzeichen M8; **Projektrahmen schließt vollständige Modalanalyse aus** (FA-B10 AN7) | = V7; Inhalt bestätigt, **Gewichtung widersprochen** (siehe 3.1) |
| **V-G** | UFF-Export für Fremdsoftware (B-7) | Datensätze 151/164/2411/2412/58 aus der Auswertung | Brücke zu Modalsoftware; Testlab liest laut `siemenstestlabpolytec` UFF scannender Vibrometer | `siemenstestlabpolytec` (metadaten, unverändert); [PSV] a 5.3 (volltext) | **ja** (UFF-Export Standard, a 5.3) | **ja** (H1 je Punkt, Geometrie vorhanden); Konventionen offen (FA-B10 §5/§12) | in FA-B10 als B-7 geführt; bestätigt |
| **V-H** | Energie- und Leistungsgrößen (kinetische Energie, eingeleitete Wirkleistung, Verlustfaktor aus Leistungsbilanz) | Dämpfung aus Leistungsbilanz im Band, unabhängig vom SDOF-Fit | Dämpfung, die nicht an der Linienauflösung hängt | `bies1980power` (nur Methode und Existenz, **schwach**); **keine** Hersteller-/Normquelle gefunden, die diese Auswertung in Testsoftware anbietet | **nein** (Peak-Fit SDOF je Band, a 4.4; Signalprozessor könnte per Formel rechnen) | **bedingt**: Masse extern, Vorzeichen M8, räumliche Abdeckung | = V3; Methode existiert in der Literatur, **Industrienutzung nicht bestätigt** |
| **V-I** | Summen-/Indikatorfunktionen (CMIF, Summenfunktion, komplexes Mittel über alle Punkte) | Mode-Indikator zur Zahl und Lage der Moden | Hilfe zur Ordnungswahl, Erkennung eng liegender Moden | `shih1988cmif` (Herkunft), `dewesoftmodal` (Herst.), `allemang1998unified` | **teilweise**: komplexes Mittel nur per Signalprozessor, Standardmittelung ist amplitudenbasiert (a 3.10, a 4.8); CMIF nicht gefunden | **ja** (aus H1 aller Punkte, eine Referenz → eine Singulärwertlinie) | = V8; „schon abgedeckt“ aus PSV-Unterlagen **nicht belegbar** (siehe 3.1) |

### 3.1 Abgleich mit FA-B10 (V1-V12)

**Bestätigt (mit Beleg aus Teil a oder b):**
- V1, V2, V5, V6: Auswertungsklassen tauchen bei den betrachteten Herstellern auf bzw. sind in DLR-Literatur genannt (V2: `goege2005linearity`; V5: AutoMAC/MPC; V6: Korrelation).
- V12 (OMA, MIMO, Hammer, Reziprozität): bleibt mit Datenlage ausgeschlossen; Hersteller bieten diese Verfahren an, das ändert die Datenlage nicht. PSV selbst kann MIMO mit Option PCA (a 1.9), das ist **keine** Funktion für unsere Einzelanregung.
- FA-B10 §1: Polytec-Aussagen zu Peak-Fit (−3 dB, Q, ζ), harmonischem Cursor mit THD und gedämpfter Sinusanpassung im Zeitsignal, MAC nur als Beispielformel im Signalprozessor sind in HB-A bestätigt (S. 3-13/3-14/3-15, S. 3-59). Zusätzlich dort: ζ gilt nur für kleine Dämpfung (S. 3-14), MAC-Kriterium 0,9 als Herstellerangabe (S. 3-59).

**Neu gegenüber FA-B10:**
- AutoMAC als eigener Prüfpunkt (Hersteller, ECSS-32-11C-Definition laut Treffer).
- Kohärenz auf der Geometrie als Datenqualitätsansicht (Siemens). PSV zeigt Kohärenz als Signal, eine Karte über Punkte ist damit grundsätzlich darstellbar; ob PSV sie fertig bietet, ist aus den gelesenen Stellen offen.
- FRF-Synthese als Gütemaß der Modalanpassung (Siemens, Dewesoft).
- Linearity Plot über **mehrere** Pegel (DLR-Titel), statt nur Zwei-Pegel-Test.
- Standardmittelung in PSV ist amplitudenbasiert, komplexes Mittel nur per Signalprozessor (a 6 Nr. 1); relevant für jedes „gemitteltes Spektrum“ im Paket.

**Widersprochen oder präzisiert:**
1. **FA-B10 §1 „PSV: keine Statistik über eine Messreihe“** gilt nur für fertige Auswertungen. Der Signalprozessor bietet `StatMean`, `StatStdDev`, `FrameUnion` (bis 12 Frames) und `Point` (a 3.4, 3.7); Statistik ist dort also von Hand baubar. FA-B10 enthält denselben Vorbehalt in §1 (letzter Absatz); der Zusatz ist die konkrete Fundstelle.
2. **FA-B10 §1 Zeile „Modalanalyse (MDOF): nein … SM 7-10“:** die Stelle HB-E S. 7-10 sagt, die gemessenen FRF seien nicht ohne Weiteres einem Multi-Referenzverfahren zuzuführen (Option PCA nötig). Sie belegt **nicht**, dass PSV keine MDOF-Identifikation hat. Dafür tragen TM S. 8-3, HB-A S. 5-21 und S11 Folie 37 (Export/Import an Fremdsoftware). Zitierstelle anpassen.
3. **V7-Gewichtung (Rang 5, „nur als Brücke“):** Die betrachteten Herstellerpakete führen MDOF-Identifikation als Kernfunktion (Abschnitt 1.3). Der Inhalt der FA-B10-Bewertung wird nicht widerlegt (Projektrahmen AN7 bleibt). Wenn die Priorisierung nach „wie üblich in der Industrie“ gesehen wird, spricht die Evidenz für **höhere** Relevanz; das ist eine Frage an Nutzer und Betreuer.
4. **V8 „schon abgedeckt“:** In den gelesenen PSV-Stellen steht keine Modenindikatorfunktion (a 5.12, a 3). „Principal Inputs“ der MIMO-Auswertung ist keine CMIF. Aus PSV-Unterlagen ist die Abdeckung daher **nicht belegbar**; falls sie sich auf Funktionen des Pakets bezieht, im Experten-Dokument klarstellen.
5. **Zuordnung ECSS:** FA-B10 V6/§7 nennt `ecss2012testing`, `ecss2022testing` für Korrelation/Abnahmekriterien. Das sind Testing-Standards (ECSS-E-ST-10-03C). Für Modalauswertung ist ECSS-E-ST-32-11C einschlägig (`ecss2008modalsurvey`); welche der Normen die gesuchten Kriterien enthält, ist ungeprüft.
6. **V3 Quellenlage:** Für die Methode gibt es eine zuordenbare Originalquelle (`bies1980power`), für die **Industrienutzung** in Testsoftware nicht. FA-B10 stuft V3 als „einzige Gruppe mit anderer physikalischer Größe“ ein; das Fehlen eines Herstellerbelegs ist ein Hinweis auf geringere Verbreitung, kein Beweis.

## 4 Grobe Priorisierung (Vorschlag)

Kriterien: Stärke der Belege (Abschnitt 3), Datenlage, Aufwand laut FA-B10, Nutzen für Strukturtests, Abstand zu PSV. Die Reihenfolge ist ein Vorschlag für die fachliche Bewertung durch den `strukturdynamik-experte` und die Entscheidung durch den Nutzer.

| Stufe | Punkte | Begründung |
|---|---|---|
| **A (zuerst)** | V-A (Messreihen/Vorher-Nachher), V-B (Linearität mit mehreren Pegeln), V-C (Qualitäts- und Konsistenzmaße) | berechenbar aus vorhandenen Daten (ggf. mehrere Dateien), klar von PSV abgegrenzt (PSV nur von Hand), V-B und V-C haben unabhängige Hinweise (DLR-Titel, ECSS-Definition, Hersteller). V-A hat die schwächste Quelle und bleibt auf Prüfkriterien aus einer Norm angewiesen |
| **B (bedingt)** | V-D (Test-Analyse-Korrelation), V-G (UFF-Export) | V-D braucht FE-Daten (Betreuerfrage offen); V-G ist als B-7 bereits geführt, PSV kann UFF selbst, der Zusatznutzen liegt in der Reproduzierbarkeit |
| **C (nur nach Scope-Entscheidung)** | V-F (MDOF als Brücke), V-I (CMIF/Summenfunktion), V-E (Starrkörper/Lagerung) | V-F steht gegen den Projektrahmen (AN7), obwohl die Industrie es als Kern führt; V-I ist an V-F gekoppelt; V-E hat keine Quelle für das Kriterium |
| **Zurückgestellt** | V-H (Energie/Verlustfaktor) | Industrienutzung nicht belegt, Bedingungen (Masse, Vorzeichen, Abdeckung) offen |

## 5 Lücken (keine belastbare Quelle gefunden oder nicht lesbar)

1. **Zahlenschwellen** für MAC, Kreuzorthogonalität, Frequenzabweichung aus ECSS-E-ST-32-11C bzw. NASA-Standard: nicht gelesen (Host gesperrt). Der Volltext der ECSS-Norm ist öffentlich (laut Treffer auf `ecss.nl`); Nutzer muss das PDF nach `Input/literatur/` legen.
2. **Vorher/Nachher-Kriterien** (Resonanzsuche vor und nach Belastung) in einer Norm: nicht gefunden. FA-B10 R-3 bleibt offen.
3. **Lagerungskriterium** Aufhängungs- zu Elastikfrequenz: nur ungeprüfte Hinweise (Abschnitt 6). FA-B10 R-4 bleibt offen.
4. **Industrienutzung von Leistungsbilanz/Verlustfaktor** (V-H) in Testsoftware: kein Treffer.
5. **Dehnung/Strain Processor** und Wellenzahlanalyse (FA-B10 V11, R-10): nicht recherchiert; in den gelesenen PSV-Stellen nicht dokumentiert.
6. **GVT-Berichte** (DLR, ONERA, NASA) mit konkreter Aufstellung der angewandten Auswertungen: nur Titel und Zusammenfassungen, kein Volltext.
7. **PolyWave**: kein Dokument gefunden, das Funktionsumfang und Lizenz beschreibt (nur Namensnennung in Polytec-Unterlagen und Treffern).
8. **CHM-Hilfen** von PSV (`PsvPres_deu.chm`, `Psv_deu.chm`) nicht gelesen; sie könnten Funktionen enthalten, die in a fehlen.

## 6 Hinweise ohne Quellenstatus (`ungeprüft`, **nicht zitieren**, nur Suchhinweise für Nachrecherche)

Diese Titel stammen aus Suchtreffern, Autoren/Jahre sind nicht bestätigt; kein `literatur.bib`-Eintrag.
- DLR: Göge, Füllekrug, Sinapius, IFASD 2003 (Harmonic Balance, pegelabhängige Modalparameter); Gloth, Sinapius 2004 (Swept-Sine-Linearitätsprüfung); Göge, Journal of Aircraft 2007 (Nichtlinearitätsprüfung in GVT-Strategie); Böswald, Göge, Füllekrug, Govers, ISMA 2006 (Vergleich von Modalverfahren an A380-Daten); DLR-Forschungsbericht DLR-FB-2025-04 (Robin Volkmar, automatisiertes Tracking von Eigenfrequenz und Dämpfung; `elib.dlr.de/213196`); DLR-Technikbeitrag zur HARPYIE-GVT (2022).
- NASA: Konferenz- und Berichtsfassungen auf NTRS (u. a. Nummern 20120014454, 20040139834, 20020062759, 20190001819, 20200000415, 20170009147, 20140010282), die laut Treffer Schwellen wie Kreuzorthogonalität > 0,9 auf der Diagonale, < 0,1 abseits und Frequenzabweichung < 5 % nennen und niedrige Werte auf Sensorplatzierung zurückführen; NASA-STD-5002 Rev. B (Abschnitt 4.9.1, Vortest-Modellprüfung). **Schwellen sind projektspezifisch laut Treffer, nicht übernehmen.** Springer-Kapitel (DOI-Teil `10.1007/978-3-030-12684-1_31`) kritisiert die Kreuzorthogonalität wegen fehlender Maximumseigenschaft.
- Aufhängung: OSTI-Paper `osti.gov/servlets/purl/1266149` (1:10-Verhältnis, Fehler unter etwa 0,5 %; 1:3 über 5 %), Avitabile-Kolumne (`uml.edu/docs/apr06_tcm18-189851.pdf`: Faustregel nicht pauschal gültig), Siemens-Wissensartikel „Pre-Test and Mode Correlation with bungee suspension“.
- Treiber/Skalierung: Siemens-Wissensartikel „Modal Driving Point Survey What’s at Stake“ (Driving-Point-Messung dient auch der Skalierung der Schwingformen und der Bestimmung von Modalmasse und -steifigkeit).
- Polytec: „OM InFocus FE Validation“ (PDF auf polytec.com), RoboVib-InFocus 2011 (VMAP importiert Polytecs Binärformat), Sandia-Bewertung PSV-500-3D (`osti.gov/servlets/purl/1340626`).
- GARTEUR-Gruppe GVT (Test einer Struktur durch 12 Labore; ResearchGate-Treffer).

## Rückmeldung zur fachlichen Bewertung (Empfehlung an den strukturdynamik-experte)

1. Bitte V-B, V-C und V-A (Stufe A) gegen die Datenlage prüfen, insbesondere: Kohärenz und H1 aus gemittelten AP/CP (Gültigkeit der Ableitung, Konvention der Dateien), Pegelplanung für den Linearity Plot, Mindestanzahl Dateien für Statistik.
2. Konvention klären: PSD-Skalierung (a 6 Nr. 2) und amplitudenbasierte Standardmittelung (a 6 Nr. 1).
3. Entscheidung vorbereiten: Gewichtung von V-F (MDOF) gegen AN7; Quelle für Kreuzorthogonalität/MAC-Schwellen erst nach Volltext der ECSS-Norm.

---

# Nachtrag AW-R2 (2026-12-02): Prüfung der zuvor gesperrten Quellen

**Anlass:** Netzfreigabe für `ecss.nl`, `elib.dlr.de`, `dlr.de`, `community.sw.siemens.com`, `blogs.sw.siemens.com` (alle Abrufe gelangen im ersten Versuch). Die Abschnitte 0 bis 6 oben bleiben **unverändert** stehen; wo sie durch diesen Nachtrag überholt sind, ist es hier benannt. Der Haupttext spricht weiter von „Treffer-Zusammenfassungen“ auch dort, wo jetzt gelesen wurde.

## N1 Prüfstand-Änderungen

| bibkey | vorher | jetzt | Grundlage |
|---|---|---|---|
| `ecss2008modalsurvey` | metadaten | **volltext (teilweise)** | PDF von ecss.nl gelesen (Abschnitte siehe bib-Eintrag); MD5 stimmt mit der Prüfsumme der ecss.nl-Seite überein |
| `siemenstestlabvalidation` | metadaten | **volltext (Seitentext)** | Seite vollständig als Text gelesen, Abbildungen nicht |
| `siemenstestlab2506` | metadaten | metadaten, Einleitung gelesen | Titel, Autor (Simone Manzato) und Datum (8.9.2025) bestätigt; Rest nicht gelesen. Der Titel im bib-Eintrag weicht von der Seitenüberschrift ab („Experience AI-assisted modal analysis with Simcenter Testlab 2506“) |
| `goege2005linearity` | metadaten | metadaten (eLib-Katalog und Kurzfassung gelesen) | Autoren, Zeitschrift, Band 40, S. 27-48 bestätigt; kein Volltext im Archiv |
| neu `volkmar2025ama`, `goege2003nonlinear`, `gloth2004swept`, `goege2007fast`, `boeswald2006review` | ungeprüfte Hinweise (Abschnitt 6) | metadaten | eLib-Katalogeinträge und Kurzfassungen gelesen, **kein** Volltext (Archiv stellt keinen bereit; nur für `volkmar2025ama` ist ein 38-MB-PDF abrufbar, nicht gelesen) |
| `ecss2013loadshb` und alle anderen Einträge aus AW-R1 | metadaten | unverändert | nicht erneut geprüft |

Abgerufen, aber **nicht** als Volltext gewertet: DLR-Technikbeitrag zur HARPYIE-GVT (Seite gelesen, siehe N3); Siemens-Blog 2506 (nur Einleitung).

## N2 ECSS-E-ST-32-11C im Volltext: Befunde

Fundstellen mit der **gedruckten Seitenzahl** der Norm; Wörtliches ist als Zitat gekennzeichnet (Original englisch).

**Ausgabe/Revisionsstand.** Änderungsprotokoll (S. 3): „ECSS-E-30-11A First issue 20 September 2005; ECSS-E-30-11B Never issued; ECSS-E-ST-32-11C Second issue 31 July 2008, Editorial changes“. Die ecss.nl-Standardseite führt die Ausgabe als aktiven Standard und nennt keine neuere Revision (daraus folgt nicht, dass keine existiert; europäische Übernahme EN 16603-32-11:2014 weiter nur aus der Suche).

**Definitionen.**
- MAC (3.2.26, S. 15): definiert als \(\mathrm{MAC}=|\{\Phi\}_r^T\{\Phi\}_s|^2 / (\{\Phi\}_r^T\{\Phi\}_r\,\{\Phi\}_s^T\{\Phi\}_s)\); „MAC = 1 indicates perfect correlation“, „MAC = 0 indicates no correlation“.
- AutoMAC (3.2.3, S. 10): „measure of the degree of correlation between two mode shapes of the same mode shape set“; Note 3: „particularly useful for assessing whether a given selection of DOFs is adequate for MAC evaluations employing two different sets of mode shapes (e.g. test and analysis)“. Das bestätigt die Aussage aus AW-R1.
- Kohärenzfunktion (3.2.4, S. 10): \(\gamma^2(\omega)=|S_{xf}|^2/(S_{xx}S_{ff})\) (Bildformel nur teilweise im Text lesbar).

**Linearität und Unversehrtheit (5.4.4, S. 41; Vorgabe mit „shall“).** Messungen zur Prüfung des linearen Verhaltens; Steifigkeits- und Dämpfungsnichtlinearitäten „by measuring the variation of natural frequencies and damping factors versus different input levels“; „Non-linearity curves shall be provided for each normal mode investigated, for both the frequency and damping variation“; Verzerrung der Schwingformen prüfen; „The structural integrity shall be checked by pre-test and post-test frequency response measurements.“ **Es steht dort keine Schwelle.** Das schließt die Lücke 2 (Vorher/Nachher) teilweise: das **Verfahren** steht in der Norm (FRF vor und nach dem Test), das **Kriterium** nicht.

**Messfehler (5.4.5, S. 41):** Wirkung von Messfehlern auf die FRF-Schätzer bewerten, bei Zufallsfehlern mitteln, bei Bias-Fehlern einen gleichwertigen alternativen Schätzer wählen.

**Erfolgskriterien (4.2.6, S. 30/31).** Genauigkeit und Vollständigkeit der Modalparameter „as stated in the test specification“ (Pflicht), nachzuweisen nach 5.4 und 5.7.1. Note 1 (informativ, „usual specifications“): Frequenzgenauigkeit ±0,5 %, Schwingformgenauigkeit ±5 % („to be verified by a modal assurance criterion (MAC) or an orthogonality check“), Vollständigkeit z. B. Summe der effektiven Massen der gemessenen Moden über einem fallspezifisch festzulegenden Anteil. Note 2: Genauigkeit der Schwingformen und Vollständigkeit „cannot be checked without a valid analytical mass matrix“.

**Qualitätsprüfungen (5.7.1, S. 43-45).** Analytische Prüfungen („shall encompass“): Modenindikatorfunktion (MIF), Auto-Orthogonalität, MAC. MIF: „For tuned modes, the MIF values should not be less than 0,9 (Breitbach) and 0,98 (Hunt)“ (S. 43; bezieht sich auf **abgestimmte** Moden aus Phasenresonanz, für unsere Einzelanregung nicht ohne Weiteres anwendbar). Auto-Orthogonalität: „The off-diagonal elements shall be less than 10 %“ (S. 44; massengewichtet, braucht die analytische Massenmatrix, Messformen auf FE-Freiheitsgrade zu übertragen). MAC (S. 45): vergleicht das Formenmuster ohne Massenverteilung; „Two orthogonal modes do not always result in a zero MAC value.“ Visualisierung und Animation der Formen ist Pflicht (5.7.1.6, S. 45). **Hinweis zur Unterscheidung:** In 5.7.1.2 steht „Auto-orthogonality“ (massengewichtet) und „MAC“; der Begriff „AutoMAC“ steht nur in der Definition 3.2.3.

**Test-Analyse-Korrelation (5.8, S. 47-49).** Tabelle 5-2 (S. 47): verbindlich („Mandatory“) sind MAC, Orthogonalität/Kreuzorthogonalität, „Modulus difference“ und „Frequency difference“; weitere (CoMAC, Koordinaten-Orthogonalität, FRAC, RVAC) nicht verbindlich. 5.8.1.3 (S. 48): Reduktion der Analyse-Freiheitsgrade, Modenpaarung nach höchstem MAC bzw. Kreuzorthogonalität mit Eigenfrequenzdifferenzen, Kreuzorthogonalitätsprüfung (Massenmatrix auf die Messfreiheitsgrade reduzieren oder Messformen erweitern). Tabelle 5-3 (S. 49), **Fußnote a: „The quality criteria given are not normative and are given as examples“**: Grundbiegemoden eines Raumfahrzeugs MAC > 0,9 und Eigenfrequenzabweichung < 3 %; Moden mit effektiver Masse > 10 % der Gesamtmasse MAC > 0,85, Abweichung < 5 %; übrige Moden im relevanten Bereich MAC > 0,8, Abweichung < 10 %; Kreuzorthogonalität Diagonale > 0,90, außerhalb der Diagonale < 0,10. Der relevante Frequenzbereich ist im Allgemeinen durch das Trägerraketen-Anregungsspektrum bis 100 Hz bestimmt (Fußnote b). Dämpfung: gemessene Werte als Eingang der Antwortanalyse verwenden. Tabelle 5-4 betrifft reduzierte Modelle, nicht unsere Auswertung.

**Aufhängung (5.3.2.2, S. 36).** Frei-frei-Lagerung: Aufhängung weich gegenüber der Steifigkeit des Prüflings, ohne wesentlichen Einfluss auf Frequenzen und Formen, Starrkörperfrequenzen „much lower than the elastic frequencies of interest“. Note 1 („can be used“): „Define the suspension system such that the highest rigid body mode frequencies are less than 10 % to 20 % of the frequency of the lowest elastic mode“; Starrkörpermoden messen; Einfluss der Aufhängung auf die Dämpfung berücksichtigen. Note 3: bei freier Lagerung lassen sich aus den Starrkörpermoden Masse und Trägheit bestimmen. **Das schließt die Lücke 3** (Lagerungskriterium) mit einer zitierfähigen Quelle: Faustregel 10-20 % (informativ), nicht die ungeprüfte 1:10-Regel aus Abschnitt 6.

**Identifikationsverfahren (5.5, S. 42).** Zwei Klassen: Phasenresonanz (Kraftabstimmung, mehrere Shaker, Sinusanregung) und Phasentrennung (ohne Kraftabstimmung). Unsere Datenlage entspricht Phasentrennung mit einer Referenz.

**Nicht gelesen** (Lücke bleibt): Kapitel 6 (Pre-Test-Analyse) bis Anhänge, Abschnitte 5.1 bis 5.3.1, 5.3.3 bis 5.4.3, 5.6, 5.7.2 bis 5.7.4 (u. a. generalisierte Parameter, effektive Massen). Dort können weitere Kriterien (z. B. zu Kohärenz, Reproduzierbarkeit oder Anzahl Mittelungen) stehen; das Wort „repeatab“ kommt im gelesenen Text nur einmal vor (S. 28, Note 2 im Anschluss an die Verifikation von Konstruktionsänderungen, vermutlich Abschnitt 4.1.6, Zuordnung nicht geprüft: „Poor repeatability can cause difficulties in interpreting the changes that are revealed.“), eine Wiederholbarkeitsschwelle wurde nicht gefunden. Das stützt V-A inhaltlich (Vorher/Nachher-Vergleich), ohne Kriterium.

## N3 DLR- und Siemens-Seiten

- **DLR-eLib `213196`** (`volkmar2025ama`): Dissertation, DLR-FB-2025-4. Kurzfassung: In GVT analysieren mehrere Ingenieure parallel; unterschiedliche Erfahrung führt zu Inkonsistenzen besonders bei den Dämpfungswerten; autonome Modalanalyse (SSI plus LSCF, Clustering, Bayes-Optimierung) und Kalman-Filter-Tracking von Eigenfrequenzen und Dämpfung. **Bestätigt**, dass automatisiertes Tracking eigenes Thema der Luftfahrt-GVT ist (V-A, Reproduzierbarkeit). Methoden sind MDOF-Verfahren (V-F), nicht Teil unserer Datenlage.
- **DLR-eLib `14385`/`14485`** (`goege2003nonlinear`, `goege2005linearity`): Kurzfassungen bestätigen Linearity Plots (Eigenfrequenz über Anregungspegel; Pegelmaß Amplitude an einem Punkt oder Eingangskraft) und die Aussage, dass Modalparameter beim Standardverfahren (Harmonic Balance) vom Anregungspegel abhängen. Gesperrte Hinweise aus AW-R1 Abschnitt 6 zu `gloth2004swept` (Aerospace Sci. Technol. 8(2), 111-120), `goege2007fast` (J. Aircraft 44(2), 399-409) und `boeswald2006review` (ISMA 2006) sind als `metadaten` bestätigt.
- **DLR HARPYIE-Artikel (15.12.2022):** Seite gelesen: GVT eines Motorseglers in Göttingen, Zweck: experimentelle Eigenfrequenzen, Schwingformen und Dämpfungsgrade für den Abgleich des FE-Modells und die Flatterrechnung; Aufhängung mit Bungee-Seilen, um frei-frei zu erreichen und den Einfluss der Randbedingungen auf die Eigenfrequenzen zu vermeiden. Webartikel der Institution, kein Fachartikel; für die Thesis höchstens als Beispiel für die Praxis.
- **Siemens-Validierungsartikel** (`siemenstestlabvalidation`, volltext): bestätigt die Funktionen aus Abschnitt 1.1 im Wortlaut der Seite: Kohärenz als Mittelwert auf der Geometrie („identify areas of the structure that were or were not well excited“); Modalsynthese mit Korrelation (Formähnlichkeit, möglichst nahe 100 %) und Fehler (Amplitudenunterschied, möglichst nahe 0 %); Auto-MAC innerhalb eines Modensatzes (Nebendiagonale „normally … close to zero“; hohe Werte können auf doppelt gewählte Moden oder zu wenige Messorte hinweisen); Komplexitätsprüfung mit MOV, Massensensitivität und Mode Participation. Die Seite nennt **keine Zahlenschwellen** und kein Datum.
- **Siemens-Blog 2506:** nur Einleitung gelesen (Datum 8.9.2025). Die Token-Lizenzaussage bleibt ungeprüft.

## N4 Belegstärke je Vorschlag (aktualisiert; ersetzt die Spalte „Quelle(n)“ nicht, ergänzt sie)

| Nr. | Vorher | Jetzt | Begründung |
|---|---|---|---|
| V-A Messreihen/Vorher-Nachher | schwach, keine Quelle | **mittel** für das Verfahren, **schwach** für Kriterien | ECSS-E-ST-32-11C 5.4.4e (S. 41): Prüfung der Unversehrtheit durch FRF vor und nach dem Test („shall“); `volkmar2025ama` (Reproduzierbarkeit der GVT-Auswertung, Kurzfassung). Keine Schwelle gefunden |
| V-B Linearität mehrere Pegel | mittel | **stark** | ECSS 5.4.4 a-d (S. 41): Nichtlinearitätskurven je Mode für Frequenz **und Dämpfung** über Eingangspegeln als Pflicht; DLR-Kurzfassungen zu Linearity Plots |
| V-C Qualitäts-/Konsistenzmaße | mittel | **mittel bis stark** | ECSS 3.2.3 (AutoMAC), 5.7.1 (MIF, Auto-Orthogonalität, MAC), Siemens-Validierungsartikel (volltext). MPC/CMI (`pappa1993cmi`) weiter `metadaten`. Nicht alle Prüfungen der Norm sind für Einzelanregung ohne FE-Massenmatrix anwendbar (Auto-Orthogonalität, Kreuzorthogonalität, MIF für abgestimmte Moden) |
| V-D Test-Analyse-Korrelation | mittel | **stark** für Verfahren und Beispielwerte | ECSS 5.8 (S. 47-49): verbindliche Techniken, Beispielkriterien (nicht normativ); Blocker FE-Daten unverändert |
| V-E Starrkörper/Lagerung | keine Quelle | **mittel** | ECSS 5.3.2.2 (S. 36): Starrkörperfrequenzen unter 10-20 % der ersten Elastikfrequenz (informative Note) und Starrkörpermoden zur Bestimmung von Masse/Trägheit; DLR-Artikel (Praxisbeispiel Bungee) |
| V-F MDOF als Brücke | mittel | mittel (unverändert) | ECSS 5.5 beschreibt Identifikationsklassen; Hersteller-Evidenz wie in Abschnitt 1.3; Projektrahmen unverändert |
| V-G UFF-Export | mittel | mittel (unverändert) | nicht erneut geprüft |
| V-H Energie/Verlustfaktor | schwach | schwach (unverändert) | keine neue Quelle; ECSS-Tabelle 5-3 verlangt nur, gemessene Dämpfung als Eingang zu verwenden |
| V-I CMIF/Summenfunktion | schwach | schwach bis mittel | ECSS verlangt MIF-Prüfung für abgestimmte Moden (5.7.1.3); CMIF-Herkunft weiter `metadaten` |

## N5 Fortschreibung Abschnitt 5 (Lücken) und 6 (Hinweise)

**Abschnitt 5 (Stand nach AW-R2):**
- Lücke 1 (Zahlenschwellen MAC/Kreuzorthogonalität/Frequenz): **geschlossen für ECSS** (Tabelle 5-3, S. 49, nicht normativ). **Offen** bleibt NASA-Seite (nur ungeprüfte Treffer) und die Frage, welche Schwellen für **unseren** Strukturtest gelten sollen (nach Fußnote a der Norm Beispielwerte für Raumfahrzeug-Modenkorrelation, keine Vorgabe für Flächenstrukturen).
- Lücke 2 (Vorher/Nachher-Kriterien): **Verfahren belegt** (5.4.4e), **Kriterium offen**. Ob Kapitel 6 bis Anhänge oder `ecss2012testing`/`ecss2022testing` (ECSS-E-ST-10-03) eine Schwelle enthalten, ungeprüft.
- Lücke 3 (Lagerungskriterium): **geschlossen für ECSS** (5.3.2.2, S. 36: 10-20 %, informativ). Die Hinweise aus Abschnitt 6 (OSTI, Avitabile) bleiben ungeprüft und sind damit entbehrlich.
- Lücken 4 bis 8 (Leistungsbilanz, Strain, GVT-Berichte, PolyWave, CHM) unverändert.
- Neu: Wiederholbarkeitsschwelle für Messreihen weder in den gelesenen ECSS-Abschnitten noch sonst gefunden.

**Abschnitt 6 (Hinweise):** Die DLR-Einträge (Volkmar, Göge/Füllekrug/Sinapius, Gloth/Sinapius, Göge 2007, Böswald u. a., HARPYIE) sind jetzt `metadaten` bzw. geprüfte Webseite (N1, N3). Die NASA-, OSTI-, Avitabile-, Siemens-KB- (Bungee, Driving Point), Polytec-InFocus-, Sandia- und GARTEUR-Hinweise bleiben `ungeprüft`; die Siemens-KB-Seiten liegen auf dem jetzt freigegebenen Host und könnten nachgeprüft werden.

## N6 Auswirkungen auf den Abgleich mit FA-B10 (Ergänzung, nichts ersetzt)

- **FA-B10 §7 R-3/R-5** (ECSS für Prüfkriterien und Korrelation): die einschlägige Norm ist 32-11C, nicht 10-03; der Inhalt von 10-03 ist weiter ungelesen.
- **V6 „jede Zahlenangabe zu ‚guter Korrelation‘ wäre unbelegt“** (FA-B10): für ECSS-Beispielwerte jetzt belegt, mit der Einschränkung „nicht normativ, Raumfahrzeugmodell“.
- **V4 R-4** (Lagerungskriterium): belegt (S. 36), informativ.
- **V2:** Die Norm verlangt Nichtlinearitätskurven für Frequenz **und Dämpfung** je Mode über mehrere Pegel (5.4.4c); FA-B10 nennt zwei Pegel und ζ-Änderung mit Methode und Band. Die Norm formuliert „different input levels“ ohne Anzahl.
- **V5:** Die Norm trennt Auto-Orthogonalität (massengewichtet, Nebendiagonale < 10 %) von MAC; ein reiner AutoMAC ohne Massenmatrix ist in der Norm nur als Definition (3.2.3) beschrieben, nicht als Prüfpunkt mit Schwelle.
