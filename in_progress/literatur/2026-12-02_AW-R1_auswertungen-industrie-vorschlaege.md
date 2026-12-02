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
