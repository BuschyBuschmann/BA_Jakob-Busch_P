# Leseliste und erste Quellensammlung (Paket L1, Stand 2026-10-28)

**Prüfstand aller Einträge: `metadaten`** (Existenz über Suchmaschinen-Treffer auf Verlags-, Repositoriums- und Katalogseiten bestätigt; Inhalt **nicht gelesen**). Details je Eintrag im Feld `note` in `literatur.bib`. Keine Aussage aus diesen Quellen darf als belegt zitiert werden, bevor der Volltext gelesen wurde.

**Grenzen der Prüfung:** `api.crossref.org`, `sciencedirect.com`, `researchgate.net` und `repository.lboro.ac.uk` waren in der Cloud-Sitzung nicht erreichbar (Netzfreigabe fehlt). DOI-Auflösung und Verlagsseiten wurden daher nicht direkt abgerufen. Autorenlisten von NumPy/SciPy sind gekürzt. Zugangsangaben („frei“) stammen aus Suchtreffern, RWTH-Zugang wurde nicht getestet.

**Zugang:** *frei* = laut Suchtreffer ohne Lizenz abrufbar; *RWTH* = voraussichtlich über UB/Netz (nicht getestet); *Bibliothek* = Buch (UB RWTH oder Fachbibliothek, Verfügbarkeit nicht geprüft); *Repo* = liegt unter `Input/literatur/`.
**Priorität Volltext:** A = vor Exposé-Abgabe sinnvoll, B = für Grundlagenkapitel, C = optional.

## Feld 1: Laser-Doppler-Vibrometrie, Scanning- und 3D-LDV

| Kürzel (`bibkey`) | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| rothberg2017ldvreview | Rothberg et al. 2017, Optics and Lasers in Engineering 99, 11-22 | Review-Artikel | Überblick Prinzip, Scanning-LDV, Anwendungen; Grundlagenkapitel LDV, Exposé-Stand der Technik | RWTH; Manuskriptkopien in Hochschul-Repositorien laut Suche | benötigt (A) |
| castellini2006ldv | Castellini, Martarelli, Tomasini 2006, MSSP 20, 1265-1285 | Artikel | Entwicklung und Grenzen von LDV-Systemen (inkl. Scanning); Grundlagenkapitel | RWTH | benötigt (B) |
| rothberg2012framework | Rothberg, Tirabassi 2012, MSSP 26, 141-166 | Artikel | Vektormodell der gemessenen Geschwindigkeit inkl. Strahlorientierung; Messunsicherheit der 3D-Zerlegung (Relevanz vermutet) | RWTH | benötigt (B) |
| chen2021threesldv | Chen, Zhu 2021, J. Sound Vib. 498, 115950 | Artikel | 3D-Messung mit drei Scanning-LDV (Polytec PSV-500-3D) im Vergleich zu Punktscan; aktuelle Primärliteratur | RWTH | benötigt (B) |
| polytec2015theory | Polytec Theory Manual (41088) | Herstellerdok. | Gerätekonventionen, 3D-Triangulation | Repo | im Repo (kein Nachbeschaffen) |
| (ohne Eintrag) | Martarelli, Revel, Santolini 2001, MSSP 15(3), ab S. 581, „Automated modal analysis by scanning laser vibrometry: problems and uncertainties associated with the scanning system calibration“ | Artikel | Unsicherheit der Scanner-Kalibrierung und Wirkung auf Modalparameter | RWTH | **nicht in .bib**: Band/Heft/Seitenende/DOI nicht bestätigt (nur Abstract in Indexseiten, Metadaten dort teils fehlerhaft). Prüfen im Katalog; benötigt (C) |

Lücke: Zu Messunsicherheit und Fehlerfortpflanzung speziell von 3D-Scanning-LDV wurde **keine** gesicherte Quelle gefunden (siehe unten, Lücken).

## Feld 2: Experimentelle Modalanalyse und Strukturtests (inkl. Luft- und Raumfahrt)

| Kürzel | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| ewins2000modal | Ewins, *Modal Testing: Theory, Practice and Application*, 2. Aufl. (Research Studies Press, 2000; Wiley-Angabe 2009 widersprüchlich) | Fachbuch (Standardwerk) | Grundlage Modaltest, FRF, SDOF/MDOF; Exposé und Grundlagen | Bibliothek | benötigt (A); Ausgabe/Verlag am Exemplar prüfen |
| maia1997theoretical | Maia, Silva (Hrsg.), *Theoretical and Experimental Modal Analysis* (Research Studies Press, 1997) | Fachbuch | Theorie und Versuch der Modalanalyse | Bibliothek | benötigt (B) |
| (ohne Eintrag) | Heylen, Lammens, Sas, *Modal Analysis Theory and Testing* (KU Leuven) | Fachbuch | Standardlehrbuch, MAC | Bibliothek | **nicht in .bib**: Jahr (1998/2002?) und ISBN nicht bestätigt. UB-Katalog prüfen; (B) |
| allemang2003mac | Allemang 2003, Sound and Vibration 37(8), „The Modal Assurance Criterion - Twenty Years of Use and Abuse“ | Zeitschriftenartikel | MAC als Vergleichsmaß für Moden (Reproduzierbarkeit) | frei (laut BibBase-Eintrag ein PDF-Link auf sandv.com, nicht geprüft) | benötigt (B) |
| goege2007gvt | Göge et al. 2007, IMAC XXV, „Ground vibration testing of large aircraft - state-of-the-art and future perspectives“ | Konferenzbeitrag | Ground Vibration Test in der Luftfahrt; Kontext Strukturtests | RWTH/SEM-Proceedings oder DLR anfragen (kein Volltext im DLR-Eintrag) | benötigt (A) |
| ecss2012testing / ecss2022testing | ECSS-E-ST-10-03C (Ausgabe 1.6.2012) und Rev.1 (31.5.2022), „Space engineering - Testing“ | Norm (Raumfahrt) | Rahmen für mechanische Prüfungen (u. a. Schwingprüfungen) in der Raumfahrt; welche Ausgabe gilt, ist festzulegen | frei (ecss.nl) | benötigt (B); gelesen werden muss, welche Abschnitte Modal Survey/Sinus betreffen |

Hinweis: Eine Luftfahrt-Norm zum GVT wurde nicht ermittelt (Lücke).

## Feld 3: Signalverarbeitung (FFT, Fenster, Mittelung, H1/H2, Kohärenz)

| Kürzel | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| bendat2010random | Bendat, Piersol, *Random Data*, 4. Aufl. (Wiley, 2010) | Fachbuch (Standardwerk) | H1/H2-Schätzer, Kohärenz, Schätzfehler; Grundlagenkapitel | Bibliothek | benötigt (A) |
| brandt2011noise | Brandt, *Noise and Vibration Analysis*, 1. Aufl. (Wiley, 2011) | Fachbuch | Praxisnahe Darstellung FFT, Fenster, Mittelung, FRF-Schätzung | Bibliothek | benötigt (B) |
| harris1978windows | Harris 1978, Proc. IEEE 66(1), 51-83 | Artikel (Primärliteratur) | Fensterfunktionen, Leckage, Kennwerte (ENBW, Scalloping) | RWTH | benötigt (B) |
| welch1967periodogram | Welch 1967, IEEE Trans. Audio Electroacoust. 15(2), 70-73 | Artikel (Primärliteratur) | Gemittelte Periodogramme (Basis scipy.signal.welch) | RWTH | benötigt (B) |
| heinzel2002spectrum | Heinzel, Rüdiger, Schilling 2002, Technischer Bericht (AEI Hannover) | Techn. Bericht (graue Lit.) | Fenster-Liste, ENBW, Skalierung Spektrum vs. Spektraldichte | frei (Kopien Fermilab/LIGO DCC) | benötigt (B); als Technischer Bericht kennzeichnen |
| pintelon2012system | Pintelon, Schoukens, *System Identification: A Frequency Domain Approach*, 2. Aufl. (2012) | Fachbuch | Nichtparametrische FRF-Schätzung, Anregungssignale | Bibliothek | benötigt (C) |
| polytec2022psvsoftware | Polytec Software Manual PSV 10.1 (41585, EN; DE: 41584) | Herstellerdok. | Skalierung, Mittelung, H1/H2 in PSV | Repo | im Repo |

## Feld 4: Automatisierung, Reproduzierbarkeit, Python in der Messtechnik

| Kürzel | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| harris2020numpy | Harris et al. 2020, Nature 585, 357-362 | Artikel (Referenzpublikation) | Zitat für NumPy | frei (Open Access) | benötigt (C); Zitat reicht, kein inhaltliches Lesen nötig |
| virtanen2020scipy | Virtanen et al. 2020, Nature Methods 17, 261-272 | Artikel (Referenzpublikation) | Zitat für SciPy (`scipy.signal`) | frei (Open Access) | wie oben (C) |
| hunter2007matplotlib | Hunter 2007, Comput. Sci. Eng. 9(3), 90-95 | Artikel (Referenzpublikation) | Zitat für Matplotlib (Abbildungen) | RWTH | (C) |
| wilson2017goodenough | Wilson et al. 2017, PLOS Comput. Biol. 13(6), e1005510 | Artikel | Reproduzierbarkeit von Software und Daten (Versionierung, Datenhaltung); stützt Git-Hash-/Rohdaten-Konvention | frei (Open Access) | benötigt (B) |
| jcgm2008gum | JCGM 100:2008 (GUM) | Leitfaden/Norm | Messunsicherheit, Wiederholbarkeit, Reproduzierbarkeit (Begriffe) | frei (BIPM) | benötigt (B) |
| iso2011laservibrometer | ISO 16063-41:2011 | Norm | Kalibrierung rectilinearer Laservibrometer; Abgrenzung (3D-Scanning-System wird nicht direkt erfasst, Anwendbarkeit prüfen) | Nautos/RWTH (kostenpflichtig bei ISO) | benötigt (C) |

Lücke: Zu **Prüfstandsautomatisierung** (automatisierte Messabläufe, Mess-Warteschlangen) und **Python in der Messtechnik** (z. B. Instrumentensteuerung) wurde keine belastbare, begutachtete Quelle gefunden und geprüft. Python-Pakete zur experimentellen Modalanalyse (z. B. pyEMA, Hinweis aus Suche: PyPI/Read-the-Docs, **kein** Fachartikel gefunden) werden nicht aufgenommen; nur als Hinweis (Software-/Paketdokumentation, keine Fachliteratur).

## Feld 5: Software-Grundlagen und Herstellerdokumentation

| Kürzel | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| microsoft2025comoverview | Microsoft Learn, „COM Technical Overview“ | Herstellerdokumentation | Definition COM als binärer Interoperabilitätsstandard; Begriffsabgrenzung zur seriellen Schnittstelle | frei (online) | benötigt (B) (Seite nicht abgerufen) |
| hammond2000win32 | Hammond, Robinson, *Python Programming on Win32* (O'Reilly, 2000) | Fachbuch (alt) | COM-Client in Python mit pywin32; Prinzip, nicht aktuelle API | Bibliothek / O'Reilly Learning | benötigt (C) |
| polytec2025com | Polytec, „Automatisierung der PSV-Soft / VibSoft via COM“ (Folien, 12/2025) | Herstellerfolien | Einstieg COM-Steuerung PSV-Software; C#-Beispiel; Python-Hinweis des Betreuers (persönliche Mitteilung) | Repo | im Repo |
| polytec2022psvsoftware | Polytec Software Manual PSV Acquisition 10.1 | Herstellerdok. | Software und Parameter | Repo | im Repo |
| polytec2023qtec3d | Polytec Kurzbetriebsanleitung PSV QTec-3D | Herstellerdok. | Systemaufbau, Betriebsbedingungen | Repo | im Repo |
| (ohne Eintrag) | Polytec „Basic Engine Manual“ (CHM) und „Polytec File Access Object Model Reference“ | Herstellerdok. | COM-Objektmodell, Datenzugriff | Repo (`Input/literatur/polytec/Windows Hilfedateien/`; Textauszug `in_progress/analysen/polytec-chm-text/`) | **nicht in .bib**: Titel-/Versionsangaben nicht von mir geprüft (CHM nicht gelesen). Bei Aufnahme Versionsnummer aus der Hilfe notieren |
| (nicht aufnehmen) | `Input/literatur/Example_Library_STABCOOL` | Institutscode | Vorbild/Gegenbeispiel (siehe Analysebericht I1) | Repo | Kein zitierfähiger Fachbeleg; nur als Software des Instituts erwähnbar, Rückfrage Autor/Lizenz an Betreuer |

## Feld 6: Vorhandene Startliteratur im Repo (Sichtung)

- `Input/literatur/polytec/` (Handbücher, Hilfen, Schulungsfolien) und `06_Automatisierung_via_COM`: als Herstellerquelle aufgenommen (siehe Feld 5). Meine Prüfung beschränkt sich auf **Titelseiten und PDF-Metadaten** von Theory Manual, Software Manual PSV (EN/DE), Kurzbetriebsanleitung QTec-3D und COM-Folien.
- Schulungsunterlagen (17 Foliensätze), PSV-Desktop-Handbücher, Einpunkt-Vibrometer-Handbücher: **nicht** gesichtet und nicht aufgenommen. Falls zitiert, Dokumentnummer und Datum von der Titelseite übernehmen.
- Analysebericht I2 (`in_progress/analysen/2026-10-23_I2_messtechnik-fachgrundlagen.md`, Abschnitt 7.3) listet Rechercheaufträge R1-R12. Stand Abdeckung durch diese Sammlung: R1 ✅ (Bendat/Piersol, Brandt, Pintelon/Schoukens; Hv-Schätzer nicht konkret belegt), R2 ✅ (Harris, Welch, Heinzel; Oppenheim/Schafer nicht geprüft), R3 teilweise (Ewins, Maia/Silva, Allemang; Heylen nur Hinweis; LSCF/PolyMAX/Richardson-Formenti nicht recherchiert), R4 teilweise (Rothberg 2017, Castellini 2006; Drain 1980 und Speckle/Pseudovibration nicht recherchiert), R5 Lücke, R6 teilweise (ECSS, Göge), R7 ✅ (GUM, ISO 16063-41), R8 nicht bearbeitet (Schroeder 1970), R9 nicht bearbeitet, R10 nicht bearbeitet (Blevins), R11 nicht bearbeitet (UFF; Polytec File Access liegt als CHM vor), R12 offen (siehe Volltext benötigt).

## Für das Exposé empfohlen (12 Quellen)

Auswahl nach Relevanz fürs Exposé (Stand der Technik, Methodik); alle derzeit nur `metadaten`. Vor dem Zitieren der Aussagen Volltext lesen.

1. rothberg2017ldvreview (LDV-Überblick)
2. chen2021threesldv (aktuelle 3D-Scanning-LDV, Primärliteratur)
3. ewins2000modal (Modaltest-Standardwerk)
4. goege2007gvt (Strukturtests Luftfahrt, GVT)
5. ecss2022testing bzw. ecss2012testing (Raumfahrt-Prüfnorm, Ausgabe festlegen)
6. bendat2010random (Spektralschätzung, H1/H2, Kohärenz)
7. harris1978windows (Fenster)
8. welch1967periodogram (gemittelte Spektren)
9. wilson2017goodenough (Reproduzierbarkeit der Software)
10. jcgm2008gum (Messunsicherheit/Wiederholbarkeit)
11. polytec2022psvsoftware (Hersteller, Mess- und Auswerteparameter PSV 10.1)
12. polytec2025com (Hersteller, COM-Steuerung; mit Kennzeichnung als Herstellerfolie)

Ergänzend nicht gezählt: harris2020numpy, virtanen2020scipy, hunter2007matplotlib als Referenzzitate für verwendete Software.

## Volltext benötigt (PDF nach `Input/literatur/`)

| Priorität | bibkey | Grund |
|---|---|---|
| A | rothberg2017ldvreview | Grundlage LDV-Prinzip, vor Aussagen im Exposé lesen |
| A | ewins2000modal | Standardwerk Modaltest; Ausgabe (RSP 2000 vs. Wiley 2009) klären |
| A | bendat2010random | H1/H2, Kohärenz, Schätzfehler |
| A | goege2007gvt | GVT-Praxis Luftfahrt; kein freier Volltext gefunden |
| B | castellini2006ldv, rothberg2012framework, chen2021threesldv | LDV-Stand der Technik, 3D-Zerlegung und Unsicherheit |
| B | harris1978windows, welch1967periodogram, heinzel2002spectrum, brandt2011noise | Fenster/Spektralschätzung |
| B | allemang2003mac, maia1997theoretical | Modalanalyse, MAC |
| B | ecss2012testing / ecss2022testing | Normauszug, welche Prüfarten (Sinus, Modal Survey) abgedeckt sind |
| B | jcgm2008gum, wilson2017goodenough | Unsicherheit und Reproduzierbarkeit |
| B | microsoft2025comoverview | COM-Begriff, Seite nicht abgerufen |
| C | iso2011laservibrometer, pintelon2012system, hammond2000win32, hunter2007matplotlib, harris2020numpy, virtanen2020scipy | ergänzend / Referenzzitate |
| Spezifikation | Polytec: technische Spezifikation PSV QTec 3D (Messbereiche, Bandbreite, Rauschen) | R12 aus Bericht I2; im Input nicht vorhanden, von mir nicht gefunden (nur PSV-500-3D-Produktseite auf polytec.com) |

## Lücken (keine belastbare Quelle gefunden)

1. Messunsicherheit/Fehlerfortpflanzung speziell für 3D-Scanning-LDV (nur Hinweise: Rothberg/Tirabassi 2012; Rohe/Witt, Sandia, Strahlausrichtung per Photogrammetrie, Quelle nicht verifiziert; Martarelli et al. 2001 nicht abschließend geprüft).
2. Prüfstandsautomatisierung / Messwarteschlange / Python-Instrumentensteuerung als begutachtete Quelle.
3. Luftfahrt-Norm oder Richtlinie zum Ground Vibration Test (außer Konferenzbeitrag Göge et al.).
4. Polytec-Spezifikation PSV QTec 3D (Verfügbarkeit beim Betreuer/Polytec erfragen).
5. Direkter Abruf der Verlagsseiten/DOI-Auflösung nicht möglich; DOI bei Castellini 2006, Rothberg/Tirabassi 2012, Chen/Zhu 2021 offen.

---

# Ergänzung Paket L2 (Stand 2026-10-29)

Prüfstand weiterhin **`metadaten`** (Websuche; Verlags-/Katalogseiten nicht direkt abrufbar, siehe Grenzen oben). Neu in `literatur.bib`: 10 Einträge (38 insgesamt).

## Feld A: Automatisierung von Mess- und Prüfabläufen

| Kürzel (`bibkey`) | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| starkey2013labscript | Starkey et al. 2013, Rev. Sci. Instrum. 84(8), 085111 | Artikel | Skriptgesteuerte Experimentautomatisierung in Python (Atomphysik; Prinzipbeispiel, nicht Strukturdynamik) | RWTH; arXiv 1303.0080 frei | benötigt (B) |
| weber2021pymodaq | Weber 2021, Rev. Sci. Instrum. 92(4), 045104 | Artikel | Modulare Messdatenerfassung/Instrumentensteuerung in Python; vergleichbare Architektur (Plugins je Gerät) | RWTH; HAL-Kopie hal-03331919 | benötigt (B) |
| sandve2013tenrules | Sandve et al. 2013, PLOS Comput. Biol. 9(10), e1003285 | Artikel | Reproduzierbarkeit der Auswertung (Skripte, Versionen, Seeds, Rohdaten) | frei (Open Access) | benötigt (B) |
| peng2011reproducible | Peng 2011, Science 334, 1226-1227 | Perspektive-Artikel | Reproduzierbarkeit als Mindeststandard | RWTH | benötigt (C) |
| wilson2017goodenough (aus L1) | siehe Feld 4 oben | Artikel | wie oben | frei | siehe oben |
| (ohne Eintrag) | Steinbauer, „Mechatronic modal hammer“ (Prag, PDF im ZČU-Repositorium dspace5old.zcu.cz/…/Steinbauer.pdf) | Konferenz-/Hochschulbeitrag (vermutet) | Automatischer Modalhammer mit 3D-LDV, 17 h Dauerbetrieb; Automatisierung des Anregungsteils | frei (laut Suche) | **nicht in .bib**: Jahr, Venue, Affiliation (CTU Prag laut Kopfzeile) unbestätigt; (B) |
| (ohne Eintrag) | Titel „Application of a 3D Scanning Laser Doppler Vibrometer on the Automatization of Modal Testing of Turbine Blades“ | unklar (vermutl. Konferenz) | Fast deckungsgleich mit dem Thema (3D-SLDV und Automatisierung, wenige Zeilen Skript für Hammerfolge) | ResearchGate-Eintrag (nicht abrufbar) | **nicht in .bib**: Autoren/Venue/Jahr nicht ermittelt (Suchtreffer ohne Metadaten); im Katalog der UB suchen; (A) |
| (ohne Eintrag) | Martarelli, Revel, Santolini 2001, MSSP 15(3), ab S. 581 | Artikel | Automatisierte Modalanalyse mit SLDV; Scanner-Kalibrierung | RWTH | siehe Feld 1; (C) |
| (nur Hinweis, graue Lit.) | Polytec: RoboVib (3D-SLDV + Industrieroboter), RotoVib, Scalable Automatic Modal Hammer SAM; PSV-Software mit „Open interface“/Polytec File Access und Visual-Basic-Makros | Herstellerwerbung/Produktseiten | Kommerzielle Referenz für automatisierte Modaltests; Marketingaussagen, nicht als Fachbeleg | frei (polytec.com) | nicht zitierfähig als Fachquelle; höchstens mit Vermerk |
| (nur Hinweis, graue Lit.) | PyVISA, PyMeasure, pyEMA, ladisk/sdypy (Python) | Software-/Paketdokumentation | Beispiele für Instrumentensteuerung bzw. Modalanalyse in Python | frei (readthedocs/PyPI) | **keine** begutachtete Publikation gefunden; nur als Softwarehinweis mit Version |

**Einschätzung:** Für „Automatisierte Schwingungs-/Modaltests“ fand ich **keine** begutachtete Übersichtsarbeit; belastbar sind bisher nur Python-Messsteuerung (Starkey, Weber) und Reproduzierbarkeit (Sandve, Peng, Wilson). Das Turbinenschaufel-Paper und Steinbauer müssen erst beschafft/identifiziert werden.

**Empfehlung Exposé (Feld A, 4 Quellen):** weber2021pymodaq, starkey2013labscript, sandve2013tenrules, wilson2017goodenough (Python-Messsteuerung und Reproduzierbarkeit). Die thematisch nächste Quelle (Automatisierung Modaltest mit 3D-SLDV) erst nach Identifikation aufnehmen.

## Feld B: Strukturtests früher und heute (Luft- und Raumfahrt), Kapitel 2.1

| Kürzel | Quelle | Typ | Relevanz / Kapitel | Zugang | Volltext |
|---|---|---|---|---|---|
| ewins2000modal (aus L1) | Ewins, *Modal Testing*, 2. Aufl. | Fachbuch | Standardwerk; Entwicklung von Phasenresonanz- zu FRF-Verfahren | Bibliothek | benötigt (A) |
| irretier2001history | Irretier 2001, „History and development of experimental modal analysis“ (Journal-Angabe unsicher) | Übersichtsartikel | Historische Entwicklung der EMA (inkl. früher Verfahren) | Kasseler Portal/Bibliothek | benötigt (A); Venue klären |
| brown2007modernera | Brown, Allemang, „The modern era of experimental modal analysis: one historical perspective“ (Sound and Vibration, ca. 2007, unsicher) | Übersichtsartikel | Entwicklung von Analogtechnik zu FFT-Analysatoren, MIMO; moderne EMA seit 1970ern | Zeitschrift (sandv.com) / Scribd-Kopie nicht verwenden | benötigt (A); Quellenangaben am Original klären |
| allemang1986survey | Allemang, Brown 1986, IJAEMA 1(1), 37-44 | Übersichtsartikel | Einteilung der Verfahren (u. a. Forced-Normal-Mode, d. h. Phasenresonanz, und FRF-basierte Verfahren) | VT-Archiv (Abstract-Seite); Volltext nicht geprüft | benötigt (B) |
| ewins2016exciting | Ewins 2016, Meccanica 51, 3241-3258 | Übersichtsartikel (Positionspapier) | Rolle des Versuchs vs. Berechnung, aktuelle Herausforderungen (Nichtlinearität, Fügestellen) | frei (Open Access) | benötigt (B) |
| goege2006overview | Göge 2006, „Ground Vibration Testing of Large Aircraft - An Overview of DLR Activities“ | Konferenz-/Vortragsbeitrag | Phasenresonanz vs. Phasentrennung beim GVT (Airbus A380) | DLR elib: kein Volltext; Autor/DLR anfragen | benötigt (A); Venue klären |
| goege2007gvt (aus L1) | Göge et al. 2007, IMAC XXV | Konferenzbeitrag | GVT-Stand der Technik, Verkürzung durch Kombination der Verfahren | siehe L1 | benötigt (A) |
| peeters2009modern | Peeters, Debille, Climent 2008/2009, SAE 2008-01-2270 / SAE Int. J. Aerosp. 1(1) | Artikel | Moderne GVT-Hard-/Software, Kanalzahlen >1000, kurze Testzeiten | SAE (kostenpflichtig; RWTH prüfen) | benötigt (B) |
| rothberg2017ldvreview, castellini2006ldv (aus L1) | siehe Feld 1 | Review/Artikel | Übergang von Kontaktsensorik zur berührungslosen Messung mit LDV | siehe L1 | siehe L1 |
| allemang2003mac (aus L1) | siehe Feld 2 | Artikel | Kennzahl für Modenvergleich, historische Entwicklung (20 Jahre MAC) | siehe L1 | siehe L1 |

**Inhaltlich aus den Suchtreffern nur als Hinweis (nicht belegt, Volltext nötig):** Phasenresonanzverfahren = Anregung zur Isolierung einzelner Moden, zeitaufwändig, aber für zertifizierungsrelevante Moden eingesetzt; Phasentrennungsverfahren = breitbandige FRF-Auswertung, Standard bei großen Luft- und Raumfahrtstrukturen, spart Zeit; kombiniert beim A350 XWB. Quellen der Zusammenfassungen: DLR-elib-Abstracts (Göge 2006, 2007), ONERA-Folien „GVT Ground Vibration Testing Methods“ (graue Literatur, nicht aufgenommen).

**Empfehlung Exposé (Feld B, 4 Quellen):** ewins2000modal (bereits in L1), irretier2001history oder brown2007modernera (nach Klärung der Angaben), goege2006overview bzw. goege2007gvt, ewins2016exciting. Hinweis: Für „Stimmgabel“/frühe Verfahren (Resonanzprüfung vor den FFT-Analysatoren) habe ich **keine** eigene verifizierte Quelle; sie steht höchstens in den Historienartikeln (Irretier, Brown/Allemang) und ist dort zu lesen.

## Lücken (L2)

1. Keine begutachtete Quelle zu automatisierten Modaltests mit LDV (Turbinenschaufel-Paper und Steinbauer nicht identifiziert).
2. Keine verifizierte Quelle zu historischer Kontaktsensorik/Beschleunigungsaufnehmer und zur Einführung der LDV im Modaltest (außer Rothberg 2017 und Historienartikel).
3. Angaben zu Irretier (Zeitschrift/Band) und Brown/Allemang (Zeitschrift/Jahr/Seiten) sowie Göge 2006 (Venue) unbestätigt.
4. Keine GVT-Norm/Richtlinie gefunden (wie L1).
5. Vornamen bei Peeters/Debille/Climent unbestätigt.

## Volltext benötigt (L2, Ergänzung)

| Priorität | bibkey | Grund |
|---|---|---|
| A | irretier2001history, brown2007modernera | Historische Entwicklung der Modalprüfung (Kapitel 2.1); Metadaten erst am Original klärbar |
| A | goege2006overview | Phasenresonanz vs. Phasentrennung beim GVT; Venue/Volltext über Betreuer bzw. DLR |
| A | (Turbinenschaufel-Paper 3D-SLDV und Automatisierung, Titel siehe oben) | thematisch nächste Quelle zum Paket; erst Bibliografie klären |
| B | ewins2016exciting, allemang1986survey, peeters2009modern | Entwicklung und moderne GVT |
| B | weber2021pymodaq, starkey2013labscript, sandve2013tenrules | Python-Messsteuerung, Reproduzierbarkeit |
| C | peng2011reproducible | ergänzend |

---

# W1 Auswertung (Paket W1, Stand 2026-10-29)

Bericht: `in_progress/analysen/2026-10-29_W1_auswertung-heute.md`. Neu in `literatur.bib`: 15 Einträge (53 insgesamt). Prüfstand: Polytec-Dokumente im Repo `volltext` (nur Text, teilweise), alle übrigen neuen Einträge `metadaten` (nur Suchtreffer bzw. GitHub-Seite), keine inhaltlich gelesen. polytec.com, readthedocs.io und community.sw.siemens.com waren in der Cloud-Sitzung nicht abrufbar.

| Kürzel | Quelle | Typ | Relevanz | Zugang | Volltext |
|---|---|---|---|---|---|
| polytec2022psvhandbuch, polytec2022psvdesktop | Polytec Software-Handbücher PSV 10.1 (DE) | Herstellerdok. | PSV-Auswerteablauf, Band-Cursor, Export | Repo | im Repo; Auswertung-Handbuch (41596) nur teilweise gelesen |
| polytec2023psvauswertung, polytec2021signalprozessor, polytec2021fileaccessmatlab | Schulungsfolien 11, 11.1, 11.2 | Herstellerfolien (graue Lit.) | Auswerteablauf, Band-RMS-Rechenweg, PFA-Matlab | Repo | im Repo |
| polytecbem, polytecpfa | CHM: Basic Engine Manual, PFA Object Model Reference | Herstellerdok. | Datenzugriff, PeakFit/SignalProcessing | Repo | im Repo; Version/Jahr fehlen in der CHM |
| schwarz1999ods | Schwarz, Richardson 1999, Introduction to Operating Deflection Shapes | Konferenzvortrag (graue Lit.) | ODS vs. Mode Shape | Issuu-Kopie, Herkunft unklar | benötigt (B); Metadaten am Original klären |
| imecpolytec | GitHub imec-int/PolytecController | Software | Einzelscan und Dateizugriff für PSV aus Python (2.3/2.4) | frei (MIT) | Quellcode ausgewertet 2026-12-29, siehe `imecpolytec.md` |
| pyuff, sdypyema | pyuff, pyEMA/sdypy-EMA | Software | UFF lesen, Modalanalyse in Python | frei (PyPI) | Dokumentation der festgelegten Version lesen (B) |
| scipycoherence, mathworksmodalfit, mathworkstfestimate | SciPy- und MathWorks-Dokumentation | Softwaredok. | Kohärenz, H1/H2, Modalfit | frei | Seitentext der verwendeten Version lesen (B) |
| siemenstestlabpolytec | Siemens KB-Artikel Testlab und Polytec | Herstellerangabe | Testlab-Anbindung scannender Vibrometer | frei | Original lesen (C) |

**Volltext benötigt (W1):** polytec.com-Seiten (PSV-Software, Polytec Update/File Access, Release Notes PFA, Lizenzbedingungen) als PDF/Screenshots (Priorität A für die .svd/PFA-Frage); Theory Manual Gleichungsseiten sind als Bild vorhanden und müssen visuell gelesen werden (B); bestehende Prioritäten A (bendat2010random, ewins2000modal) tragen H1/H2 und Halbwertsmethode.

**Lücken (W1):** siehe Bericht Abschnitt 6.

---

# Ergänzung Paket R-0211 (Stand 2026-11-02)

Neu/geändert in `literatur.bib`: neu `polytec2022psvpresentationen`, `pcb288d01manual`, `pcb288d01datasheet`; Notiz erweitert bei `polytec2015theory` und `polytec2022psvsoftware`. In der Cloud-Sitzung waren pcb.com, polytec.com, nbn.at und manualedistruzioni.it nicht abrufbar; zu PCB und zur Vibrometer-Bandbreite liegen nur Suchtreffer vor.

## Volltext benötigt (R-0211)

| Priorität | Quelle (vollständige Angabe) | Grund | Ablage |
|---|---|---|---|
| A (Prio 1) | PCB Piezotronics, Inc.: Installation and Operating Manual, Model 288D01 Impedance Head (Titel/Revision unbestätigt). Fundstelle: https://www.pcb.com/contentstore/docs/pcb_corporate/vibration/products/manuals/tld288d01.pdf (Suchtreffer, nicht geöffnet) | Positivrichtung von Kraft- und Beschleunigungsausgang relativ zur Montagerichtung, Massenkorrektur; Eintrag `pcb288d01manual` (ungeprüft) | `Input/literatur/pcb/` |
| A | PCB 288D01: Datenblatt/Specification Sheet samt Installation Drawing (Abbildung der Montageseite, Lage der Masse oberhalb des Kraftelements, nominale Empfindlichkeiten). Fundstellen: https://www.pcb.com/products?m=288d01, Eintrag `pcb288d01datasheet` (ungeprüft) | Nominale Empfindlichkeiten, Polarität, effektive Masse | `Input/literatur/pcb/` |
| A | Kalibrierzertifikat des am Messrechner verwendeten 288D01-Exemplars, falls vorhanden (kein Katalogeintrag, Gerätedokument) | Tatsächliche Empfindlichkeiten, Seriennummer, ggf. Polaritäts-/Massenangabe | `Input/literatur/pcb/` |
| A | Polytec: PSV-Software-Handbuch bzw. Software Manual Version 10.4 (Acquisition und Presentation, de/en) vom Messrechner | Vorliegende Handbücher sind 10.1; Aussagen zu Peak-Fit, SE und Vibrometerseite gegen 10.4 abgleichen | `Input/literatur/polytec/Handbuecher/` |
| A | Polytec: Theory Manual zu PSV 10.x (liegt nur als Stand 9.1 vor) | SE-Beschreibung (Kap. 13.6) und Peak-Fit-Hinweise gegen aktuelle Version prüfen; Hinweis: Hilfe auf dem Messrechner (Help-Menü der PSV-Software) | `Input/literatur/polytec/Handbuecher/` |
| A | Polytec: Betriebsanleitung/Datenblatt Front-End PSV-F-600-3D (bzw. das am Messrechner installierte Front-End laut Softwareanzeige) mit Spezifikation des Geschwindigkeitsdecoders (Frequenzgang je Messbereich/Bandbreite, Amplitudentoleranz, Filter) | Frage 3 (Amplitudengang bei Bandbreite 1 kHz, 50 mm/s): in keinem Repo-Dokument beantwortet | `Input/literatur/polytec/Handbuecher/`; Beschaffung über Betreuer/Polytec |
| B | Polytec: Technische Daten PSV QTec 3D (siehe Lücke 4 der ersten Liste) | Wie oben; Websuche lieferte nur Datenblätter der VibroScan-Reihe (nicht dasselbe Produkt, nicht übernommen) | `Input/literatur/polytec/` |

## Lücken (R-0211)

1. Positivrichtung/Polarität des 288D01 (Kraft und Beschleunigung): keine geprüfte Quelle, nur Suchtreffer.
2. Fitalgorithmus des PSV-Peak-Fit (Fitparameter, Gewichtung, Fenster): in keinem vorliegenden Polytec-Dokument beschrieben.
3. Amplitudengang/Filter des Geschwindigkeitsdecoders bei "Bandbreite 1 kHz": nicht gefunden.
4. Exakte Zahl der zusätzlichen SE-Mittelungen je Punkt (Rechenregel): nur die Obergrenzen Faktor 3 (Standard) und 5 (Best) bzw. "bis zu fünffach" belegt.

---

# Ergänzung Paket R-B10 (Stand 2026-11-09): Auswertungsverfahren über die PSV-Standardauswertung hinaus

Neu in `literatur.bib`: 24 Einträge (insgesamt 80 Zeilen mit `@`); geändert: `sdypyema` und `pyuff` (PyPI-Metadaten ergänzt). Prüfstand der neuen Fachquellen: `metadaten`; Python-Pakete: Metadaten direkt von PyPI. Zuordnung Quelle → Verfahren und Verlässlichkeit: `in_progress/literatur/2026-11-09_R-B10_auswertungsverfahren.md`. Cloud-Sitzung ohne Zugriff auf doi.org, crossref, sciencedirect, sandia.gov, osti.gov, readthedocs, github.com.

## Volltext benötigt (R-B10)

| Priorität | bibkey / Angabe | Grund | Zugang |
|---|---|---|---|
| A | peeters2004polymax: Peeters, Van der Auweraer, Guillaume, Leuridan, "The PolyMAX frequency-domain method: a new standard for modal parameter estimation?", Shock and Vibration 11(3-4), 395-409, 2004, DOI 10.1155/2004/523692 | Referenz für PolyMAX/LSCF; Formeln nur nach Lesen übernehmen | Open Access laut DOAJ-Listung (Download über DOI) |
| A | ewins2000modal (siehe L1) | Identifikationsverfahren, MAC, ggf. Linearitätsprüfung; Ausgabe klären | Bibliothek |
| A | rohe2020alignment: Rohe, Witt (Sandia), "Fast computation of laser vibrometer alignment using photogrammetric techniques", 2020 (OSTI 1642948 laut Suchtreffer) | Einzige gefundene Quelle zur Ausrichtung der Laserköpfe und deren Unsicherheit bei 3D-SLDV (B1); Venue/Autorennamen offen | OSTI (frei laut Treffer), sandia.gov/osti.gov bitte als PDF bereitstellen |
| B | allemang1982mac; lieven1988comac; heylen1996frac (Angaben siehe .bib) | Originale für MAC, COMAC, FRAC; Formeln und Randbedingungen | IMAC-Proceedings (SEM) über UB; FRAC: Proceedings Swansea 1996 (TIB-Katalog), evtl. Fernleihe |
| B | kerschen2006nonlinear (MSSP 20(3), 505-592, DOI 10.1016/j.ymssp.2005.04.008) | Nichtlinearitätsprüfung/-erkennung | RWTH; Open-Access-Kopie auf HAL (hal-01863233) laut Treffer |
| B | yuan2023threed (Measurement 214, 112759) | Koordinatensysteme bei 3D-Messung auf gekrümmter Fläche; Kopie par.nsf.gov/servlets/purl/10451721 laut Treffer | RWTH; NSF-Repositorium |
| B | friswell1995fem; mottershead1993updating | FE-Abgleich, Parameterwahl, Metriken | Bibliothek bzw. RWTH |
| B | rothberg1989pseudo; rothberg2006speckle | Speckle/Pseudovibration, Plausibilität von Rohdaten | Loughborough-Repositorium (Manuskript frei laut Treffer) bzw. RWTH |
| B | pintelon2007uncertainty (MSSP 21, 2359-2373, 2007) | Unsicherheit von Modalparametern | RWTH |
| B | sauer2010closing (Polytec/ANSYS-Konferenzbeitrag, 2010) | FE-getriebene Messpunkte, Alignment; Herstellerbezug | PDF auf polytec.com (Treffer), bitte als PDF bereitstellen |
| B | Dokumentation der festgelegten Version von sdypy-EMA, pyuff, pyFRF, sdypy-view (readthedocs.io) | Algorithmus (LSCF?), Parameter, Lizenz; heute nicht abrufbar | Als PDF/Screenshot, oder readthedocs.io/github.com für die Cloud-Sitzung freigeben |
| B | Polytec-Handbuchabschnitte (im Repo) zu Darstellung, Animation, Koordinatensystemen, Alignment (PSV 10.x) | B6-B8: Vorbild der PSV-Visualisierung; nur gezielt zu lesen | Repo (`Input/literatur/polytec/`), Auswertungspaket nötig |
| C | richardson1982rfp; guillaume2003polyreference; peeters1999ssi; reynders2012review; reynders2012automated; brincker2015oma; heylen1998modal; iso2019mobility5 | Ergänzend / Ursprung der Verfahren; teils Angaben unsicher | IMAC-Proceedings, RWTH, Nautos (ISO) |

## Unsichere Angaben (am Original klären)

- richardson1982rfp: zweiter Autor, Jahr (Patent nennt 1992, IMAC I war 1982).
- guillaume2003polyreference: Seiten 183-192 und Autoren nur aus Sekundärquellen.
- heylen1998modal: Auflage/Jahr, keine ISBN gefunden.
- martarelli2006speckle: Autoren/Band/Seiten/DOI nur über Wikipedia belegt.
- pintelon2007uncertainty: DOI nur aus Folgezitat, Heft offen.
- rohe2020alignment: Venue, Vornamen, Zuordnung OSTI-Nummer.
- peeters1999ssi: Band/Heft.

## Lücken (R-B10)

Siehe Abschnitt 3 der Notiz `2026-11-09_R-B10_auswertungsverfahren.md` (u. a. Herleitung Flächennormale/lokales KOS, Unsicherheit der 3D-Zerlegung, aerospace-spezifische Auswerterichtlinie, Algorithmus von sdypy-EMA).

## Volltext benötigt (AW-R1, 2026-12-02)

Alle neuen Einträge in `literatur.bib` haben den Prüfstand `metadaten` (Websuche; direkter Abruf der Seiten war in der Cloud-Sitzung nicht möglich). Beschaffung: PDF nach `Input/literatur/` legen.

| Priorität | bibkey / Angabe | Grund | Zugang |
|---|---|---|---|
| A (teilweise gelesen, AW-R2) | ecss2008modalsurvey: ECSS-E-ST-32-11C, "Space engineering -- Modal survey assessment", 31. Juli 2008 (EN 16603-32-11:2014 ist die europäische Übernahme) | Definitionen MAC/AutoMAC/CoMAC, Kriterien für Modellqualität und Korrelation (Abschnitt 5.8.2 laut Treffer); Quelle für Schwellen und Vorher/Nachher-Kriterien (FA-B10 R-3, R-5). Prüfen, ob eine neuere Revision gilt | ecss.nl (laut Treffer frei, Host in der Sitzung nicht freigegeben) |
| A | goege2005linearity: Göge, Sinapius, Füllekrug, Link, "Detection and description of non-linear phenomena in experimental modal analysis via linearity plots", Int. J. Non-Linear Mechanics 40, 27-48, 2005 | Linearitätsprüfung über mehrere Pegel (V-B) | RWTH (Elsevier) bzw. DLR-eLib |
| B | pappa1993cmi: Pappa, Elliott, Schenk, "Consistent-mode indicator for the eigensystem realization algorithm", J. Guidance, Control, Dynamics 16, 852-858, 1993, DOI 10.2514/3.21092 | MPC/CMI für Konsistenzmaße (V-C, FA-B10 R-7); NASA-NTRS-Fassung laut Treffer frei | NTRS bzw. RWTH |
| B | allemang1998unified (J. Sound Vib. 211(3), 301-322, DOI 10.1006/jsvi.1997.1321); shih1988cmif (MSSP 2(4), 367-377) | CMIF und Einordnung der Identifikationsverfahren (V-I, FA-B10 R-6b) | RWTH |
| B | stanbridge1999sldv (MSSP 13(2), 255-270, DOI 10.1006/mssp.1998.1209) | Modalprüfung mit scannendem LDV, Hintergrund zur Messmethode | RWTH |
| B | bies1980power (J. Sound Vib. 70(2), 187-204) | Methode für V-H (nur falls Energie-/Verlustfaktor-Auswertung weiterverfolgt wird) | RWTH (ScienceDirect) |
| C | ecss2013loadshb (ECSS-E-HB-32-26A, 19.02.2013) | nur Kontext, Relevanz vermutet | ecss.nl |
| C | Hersteller-Seiten (`siemenstestlabvalidation`, `siemenstestlab2506`, `mpanalyzer`, `dewesoftmodal`, `hbkods`, `bkconnectstructural`, `polytecfevalidation`, `polytecmimoan`, `polytecaerospace`) | Seiten als PDF/Screenshot sichern, falls sie in der Thesis zitiert werden sollen (Herstellerangaben, kein Fachbeleg); die Hosts sind in der Cloud-Sitzung nicht freigegeben | Nutzer |

## Lücken (AW-R1)

Siehe Abschnitt 5 der Notiz `2026-12-02_AW-R1_auswertungen-industrie-vorschlaege.md` (Schwellen aus ECSS/NASA nicht gelesen, Vorher/Nachher-Kriterien, Lagerungskriterium, Industrienutzung von Leistungsbilanz, Strain, GVT-Berichte, PolyWave, CHM-Hilfen). Ungeprüfte Suchhinweise stehen in Abschnitt 6 derselben Notiz.

## Nachtrag AW-R2 (2026-12-02)

- **ecss2008modalsurvey** ist im Volltext gelesen (Abschnitte siehe bib-Eintrag); die PDF-Datei wurde wegen des ESA-Urheberrechts **nicht** im Repo abgelegt. Noch zu lesen (Priorität B): Kapitel 6 (Pre-Test-Analyse) bis Anhänge, Abschnitte 5.6 und 5.7.2 bis 5.7.4. Wer die Norm zitiert, sollte das PDF selbst von ecss.nl laden (MD5 2055fc2b13a3b373421eea24921a1d48 der Ausgabe vom 31.07.2008).
- **goege2005linearity**, **goege2003nonlinear**, **gloth2004swept**, **goege2007fast**, **boeswald2006review**, **volkmar2025ama**: nur Katalogeintrag und Kurzfassung gelesen; Volltext für `goege2005linearity` (Priorität A) und `goege2003nonlinear` (B) weiter benötigt; `volkmar2025ama` hat ein frei abrufbares PDF auf elib.dlr.de (Priorität C, 138 Seiten).
- **siemenstestlabvalidation** ist als Seitentext gelesen (Herstellerangabe).
- Offen aus AW-R1: ECSS-E-ST-10-03C (`ecss2012testing`, `ecss2022testing`) auf Vorher/Nachher-Kriterien prüfen (Priorität B).

## Nachtrag AW-R3 (2026-12-03): Beschaffung durch den Nutzer

Details und Begründung: `2026-12-03_AW-R3_volltexte.md`. Ein frei und legal zugänglicher Volltext war über die freigegebenen Hosts nicht erreichbar.

| Priorität | bibkey | Vermerk | Genaue Angabe |
|---|---|---|---|
| A | goege2005linearity | **Volltext über RWTH-Bibliothek nötig (Nutzer)**; nur Kurzfassung gelesen (DLR-eLib 14485), Pegelzahl der Linearity Plots dort nicht genannt | Göge, D.; Sinapius, M.; Füllekrug, U.; Link, M.: Detection and description of non-linear phenomena in experimental modal analysis via linearity plots. International Journal of Non-Linear Mechanics 40 (2005), S. 27-48 |
| A | ewins2000modal | **Volltext/Kapitel über RWTH-Bibliothek nötig (Nutzer)**; gesucht: Antriebspunkt, Massenlinie, Linearitätsprüfung, Aufhängung | Ewins, D. J.: Modal Testing: Theory, Practice and Application. 2. Aufl., Research Studies Press, Baldock 2000, ISBN 0-86380-218-4 (Ausgabe am Buch prüfen) |
| B | pappa1993cmi | **Volltext nötig (Nutzer)**; NASA-Berichtsserver in der Sitzung gesperrt, Vorfassung laut Suche NASA TM 107607 (April 1992, ungeprüft); gesucht: Definition MPC und CMI | Pappa, R. S.; Elliott, K. B.; Schenk, A.: Consistent-mode indicator for the eigensystem realization algorithm. J. Guidance, Control, and Dynamics 16 (1993), S. 852-858, DOI 10.2514/3.21092 |
| C | fuellekrug2012nonlinearity | Volltext nötig, Zugang/Lizenz am Verlag prüfen | Füllekrug, U.: Non-linearity in structural dynamics and experimental modal analysis. In: Nonlinearity, Bifurcation and Chaos - Theory and Applications, InTech 2012, ISBN 978-953-51-0816-0 |
| erledigt | ecss2022testing | ECSS-E-ST-10-03C Rev.1 (31.05.2022) im Volltext (teilweise) gelesen, kein weiterer Bedarf; Kapitel 4 (Toleranzen) und 2012-Fassung ungelesen | – |

## Paket R-MAC (2026-12-09): komplexe MAC-Form, Missbrauch, Zufallsniveau

Hintergrund: FG-05 Abschnitt 3.2 (hermitesche Form), 3.4 (Voraussetzungen), 3.4 (Zufallsniveau 1/N), Abschnitt 8 Quellenlage. Ergebnis der Websuche: **keine verifizierte Quelle** für die komplexe (hermitesche) MAC-Form und für das Zufallsniveau 1/N gefunden. Die Quellenlage in FG-05 („keine Quelle für die komplexe Form“) bleibt bestehen.

| Prio | bibkey | Quelle | Status | Konkrete Fragen an den Volltext |
|---|---|---|---|---|
| A | allemang1982mac | Allemang, R. J.; Brown, D. L.: A correlation coefficient for modal vector analysis. Proc. 1st IMAC, Orlando 1982, S. 110-116 (kein DOI) | Existenz nur über Sekundärzitate (SEM-/Riverpublishers-Literaturlisten); Volltext nicht gefunden | Gilt die Definition für komplexe Vektoren, mit Betragsquadrat und konjugiertem Transponieren? Auf welcher Seite steht die Definition (S. ?)? Wird Zufallsniveau oder Schwellenwert genannt (S. ?)? Wird die Konjugation erläutert (S. ?)? |
| A | allemang2003mac | Allemang, R. J.: The Modal Assurance Criterion – Twenty Years of Use and Abuse. Sound and Vibration 37(8), S. 14-23 (Endseite widersprüchlich: 14-21 laut einer Quelle) | Existenz über BibBase und Literaturlisten; Volltext nicht erreichbar (sandv.com nicht freigegeben) | Seitenbereich am gedruckten Heft prüfen (14-21 oder 14-23)? Abschnitt zu Missbrauch (Schwellenwerte, Vergleich ungleicher Frequenzachsen, Gewichtung, Vergleich komplexer Formen): welche Seiten? Angabe zum Zufallsniveau, falls vorhanden (S. ?)? Wörtliche Definition des MAC für komplexe Formen (S. ?)? |
| A | ecss2008modalsurvey | ECSS-E-ST-32-11C, 31.07.2008 (Space engineering – Modal survey assessment). Offizielle PDF unter ecss.nl (URL im Bib-Eintrag). Die Datei ist urheberrechtlich geschützt und liegt nicht im Repo. | Volltext benötigt zum Gegenlesen. Hinweis: Der Bib-Eintrag führt 3.2.26 (S. 15) und 5.7.1 (S. 43-45) als gelesen (AW-R2). FG-05 stützt sich dagegen nur auf die Literaturnotiz AW-R1 und nennt die Stellen als nicht selbst gegengelesen. Ob der Eintrag stimmt, ist ohne PDF nicht prüfbar. | Wortlaut von 3.2.26 (MAC; reelle oder komplexe Formen, Transponierte oder hermitesche Schreibweise?) (S. 15). Wortlaut 5.7.1 (S. 43-45): Angaben zu Orthogonalität, Massenfreiheit und Schwellen; keine Zahlenwerte als normativ übernehmen. |

**Bitte an den Nutzer:** Die Datei der ECSS-Norm (Ausgabe 31.07.2008, MD5 2055fc2b13a3b373421eea24921a1d48 laut Bib-Eintrag) in `Input/literatur/` legen. Die Quellen Allemang 1982 und Allemang 2003 über die Bibliothek (UB RWTH, Fachbibliothek oder SEM-Proceedings-Archiv) beschaffen und als PDF in `Input/literatur/` ablegen.

**Zusätzlich gefunden, nicht eingetragen:** Pastor, Binda, Harčarik 2012, Procedia Engineering 48, S. 543-548, DOI 10.1016/j.proeng.2012.09.551 (Katalogeintrag CVTISR, `pastor2012mac`, Prüfstand metadaten, DOI nicht per doi.org aufgelöst). Übersichtsartikel, Behandlung der komplexen Form unbekannt. Priorität C, nur wenn die Volltexte von Allemang nicht reichen.

**Lead ohne Eintrag:** ONERA-Konferenzbeitrag zur MAC-Erweiterung auf komplexe Moden (Hermitesche Form). Autoren, Titel und Jahr nicht bestätigt; über Websuche nur als Treffer gesehen. Nicht in `literatur.bib` übernommen. Erst beschaffen, dann prüfen.

Lücken (R-MAC):
- Komplexe (hermitesche) MAC-Form: keine verifizierte Primärquelle. Sicherster Weg: Allemang 1982/2003 im Volltext prüfen, sonst Lehrbuch (Ewins 2000 oder Heylen/Lammens/Sas) über die Bibliothek.
- Zufallsniveau E[MAC]=1/N für komplexe Vektoren: keine Quelle gefunden. Die Herleitung in FG-05 (RF-M9) bleibt eigene Herleitung [A].
- Missbrauchsfälle: nur über Allemang 2003 (Titel und Sekundärnennungen) belegt; Inhalt nicht gelesen.
- Netzfreigaben fehlen für doi.org und www.sandv.com. Ohne Freigabe sind DOI-Auflösung und Originalprüfung nicht möglich.

## Nachtrag REC-FG06 (Fachgrundlage FG-06, lokales Koordinatensystem)

| Kürzel | Quelle | Status | Relevanz / Grund | Volltext |
|---|---|---|---|---|
| (kein bibkey, unbestätigt) | Duff, Burgess, Christensen, Hery, Kensler, Liani, Villemin 2017, „Building an Orthonormal Basis, Revisited“, Journal of Computer Graphics Techniques (JCGT), Vol. 6, No. 1 | **ungeprüft**: Existenz nur über Suchtreffer bestätigt (Pixar-Seite und Zitierungen in Suchtreffern), Seiten, DOI und Journal-Seite nicht abgerufen. Nicht zitierfähig, bis über eine verlässliche Stelle (JCGT-Seite, Bibliothekskatalog) bestätigt | Orthonormalbasis aus Einheitsnormaler (RA-1 der FG-06) | benötigt (A), Priorität wegen Beleg der Konstruktion |
| (kein bibkey) | Polytec „Basic Engine Manual“ (CHM, SHA-256 87bddc36…c33a) | Textauszug vorhanden (`in_progress/analysen/polytec-chm-text/`), Version nur als „mindestens PSV 10.4“ belegt | COM-Objekte `GeometryProcessing`, `MeasurementLocation.Normal`, `IMeasurementLocations2.CalculateNormals` (RA-2) | im Repo |

## Nachtrag T-4.4-R (2026-12-16, Quellenlücken Abschnitt 4.4 und FG-07)

Netz: doi.org, sandv.com, pcb.com, jcgt.org, graphics.pixar.com, osti.gov, crossref nicht erreichbar (403/Namensauflösung); nur Websuche. Daher keine neuen Volltexte.

| Kürzel | Status | Grund / Prio | Ablage |
|---|---|---|---|
| allemang2003mac | Volltext benötigt (A) | hermitesche MAC-Form, Zufallsniveau 1/N, Missbrauchsfälle; einzige direkte Quelle. Sound and Vibration 37(8); Seiten ungeklärt (14-21/14-23) | Input/literatur/ |
| allemang1982mac | Volltext benötigt (B) | Ersteinführung MAC; IMAC I 1982, S. 110-116 (nur Sekundärzitate); über SEM-Proceedings/Bibliothek | Input/literatur/ |
| bendat2010random | Volltext benötigt (A) | Zufallsfehlerformeln Spektralschätzer, H1/H2-Bias, Gleichungsnummern (Bibliothek; Kapitel zu statistischen Fehlern) | Input/literatur/ |
| ewins2000modal | Volltext benötigt (A) | Kurvenanpassung, Mehr-Moden-Fit, Massenlinie; Gleichungsnummern; Ausgabe am Exemplar prüfen | Input/literatur/ |
| maia1997theoretical | Volltext benötigt (B) | Kurvenanpassung (MDOF), Kapitelautor je Kapitel klären | Input/literatur/ |
| brandt2011noise | Volltext benötigt (B) | Leckage, Mittelung, Gleichungsnummern | Input/literatur/ |
| hughes1999orthonormal | Volltext benötigt (B) | RA-1 FG-06: Konstruktion; Kopie laut Autor nicht mehr auffindbar, über Bibliothek (Taylor and Francis, JGT) | Input/literatur/ |
| duff2017orthonormal | Volltext benötigt (A) | RA-1 FG-06: frei laut Pixar-Seite (graphics.pixar.com/library/OrthonormalB/paper.pdf), Host für Agent gesperrt; Nutzer lädt PDF | Input/literatur/ |
| frisvad2012orthonormal | optional (C) | Vorläufer von Duff et al. | Input/literatur/ |
| pcb288d01manual | Volltext benötigt (A) | Massenkorrektur, Kopfmasse, Grenzfrequenzen (FG-07 R1); pcb.com gesperrt; PDF-URL siehe .bib, Nutzer lädt | Input/literatur/ |
| ISO 7626-2 | ungeprüft, nicht in .bib | nur Suchhinweis aus FG-07 R4; in diesem Paket nicht verifiziert | Katalogprüfung offen |
| Ewins/Brandt Gleichungsnummern | offen | nur am Volltext möglich | -- |


## Nachtrag LIT-CHM (2026-12-17): Quellenprüfung Polytec-Hilfedateien

**Volltext benötigt** (Ablage: `Input/literatur/`):

| Priorität | Quelle | Grund | Bezug |
|---|---|---|---|
| B | Polytec „Release Notes“ PSV 10.4 (im Software Handbuch PSV wird auf die Release Notes auf dem Polytec-USB-Stick verwiesen) | Angabe zu `/regserver` (COM-Registrierung) und zur Version 10.4 konnte nicht belegt werden. Kein Eintrag in literatur.bib, da das Dokument nicht vorliegt. | Ablauf G, Installation und COM-Anbindung |
| B | Polytec Software Manual / Handbuch PSV 10.4 (Acquisition, vom Messrechner) | Siehe Zeile „Volltext benötigt (R-0211)“ oben; für Versionsabgleich der COM-Angaben | Ablauf G |

**Lücken (LIT-CHM):**
- `/regserver`: in den vorliegenden Texten (Handbücher PDF, Textauszug von Basic Engine Manual und PFA) nicht gefunden. Die übrigen CHM-Dateien (Psv_deu.chm, PsvMsa_deu.chm, PsvPres_deu.chm, PsvStage_deu.chm, PsvUhf_deu.chm, PsvVibroScan_deu.chm, PsvMsa100_3D_deu.chm) liegen nicht als Text vor und sind mit den verfügbaren Werkzeugen nicht durchsucht (kein CHM-Extraktor installiert). Nachholbar mit `extract_chmLib` oder vergleichbarem Werkzeug.
- Early Binding, Cast, Sharing Violation und Python-Beispiele sind belegt (siehe `polytecbem.md`, `polytecpfa.md`). Numerische Fehlercodes sind nicht belegt.

---

# Ergänzung Paket LIT-TM (Stand 2026-12-17)

**Nicht in `literatur.bib` aufgenommen (nur Suchtreffer, Existenz nicht eingesehen):**

| Priorität | Quelle | Grund | Status |
|---|---|---|---|
| B | Microsoft, [MS-CFB] Compound File Binary File Format, Microsoft Open Specifications (learn.microsoft.com/openspecs/windows_protocols/ms-cfb) | Dateiformat der .svd-Dateien (OLE-Container); Quelle für Header-Aufbau und Signatur | ungeprüft: learn.microsoft.com im Netz nicht auflösbar; Revision unbekannt |
| B | ISO/IEC/IEEE 24765:2017 (Systems and software engineering vocabulary, SEVOCAB) | Begriffsdefinition Verifikation/Validierung | Bestätigt nur Existenz/Ausgabe über IEEE- und NASA-Treffer; Wortlaut der Definitionen nicht eingesehen |
| B | Oberkampf, W. L.; Roy, C. J.: Verification and Validation in Scientific Computing, Cambridge University Press 2010, ISBN 978-0-521-11360-1 | Lehrbuch V&V für numerische Simulation; Definitionen und Seitenzahl noch zu prüfen | Verlagsfrontmatter als Suchtreffer; Kapitel/Seite nicht eingesehen |

---

# Ergänzung Paket LIT-K23 (Stand 2026-12-18): Volltext-Wünsche für Kapitel 2 und 3

Neu in `literatur.bib`: `polytec2023physgrundlagen` (Polytec Schulungsunterlage 02, im Repo, gelesen). Keine neuen externen Quellen: ihre Existenz war in dieser Sitzung nicht einsehbar (NASA-Hosts nicht freigegeben, `elib.dlr.de`-Suche mit HTTP 429).

| Priorität | bibkey | Grund (Abschnitt) | Hinweis |
|---|---|---|---|
| A | rothberg2017ldvreview | 2.2 und 3.1: einzige begutachtete Übersicht zu Scanning-/3D-LDV im Bestand; derzeit nur Metadaten | Rothberg, S. J. et al.: An international review of laser Doppler vibrometry: making light work of vibration measurement, Optics and Lasers in Engineering 99 (2017), S. 11-22; Zugang RWTH |
| A | bendat2010random | 3.2: H1/H2, Kohärenz, Schätzfehler als Fachquelle statt Herstellertext | Bendat, Piersol: Random Data, 4. Aufl., Wiley 2010 (Kap. zu Übertragungsfunktions- und Kohärenzschätzern); Bibliothek |
| A | ewins2000modal | 3.3: Halbwertsbreite/-3-dB-Dämpfung, Peak-Picking, Gültigkeit | Ewins: Modal Testing, 2. Aufl. 2000; Ausgabe am Exemplar prüfen |
| A | goege2007gvt | 2.1: Rolle des GVT im aeroelastischen Prozess (nur Abstract bekannt) | IMAC XXV 2007; Volltext nicht öffentlich; Anfrage beim DLR/Betreuer |
| B | castellini2006ldv, rothberg2012framework | 2.2/3.1: Entwicklung/Grenzen der LDV; Vektormodell und Unsicherheit der 3D-Zerlegung | RWTH |
| B | brandt2011noise | 3.2: Fensterung, Mittelung, Leckeffekt als Lehrbuch | Bibliothek |
| B | schwarz1999ods (UNSICHER) oder anderes Standardwerk zu Betriebsschwingformen | 3.3: Definition der Betriebsschwingform | Existenz/Autoren am Original prüfen; sonst Ersatz nennen lassen |
| B | NASA-Norm(en) zu Schwingprüfung (Titel/Nummer vom Nutzer) | 2.1: gewünschter Normenvergleich ECSS/NASA | Nutzer nennt Titel oder gibt NASA-Host frei; ohne Nennung kein Eintrag |
| C | Luftfahrt-Richtlinie GVT | 2.1: bestehende Lücke | Hinweis vom Betreuer erbeten |

# Nachtrag Paket LIT-FG08 (Stand 2026-12-28): Prüfvermerke zu FG-08

Neu in `literatur.bib`: `polytec2023messeinstellungen` (Schulungsunterlage 06, im Repo, gelesen). Prüfstand angehoben bzw. präzisiert: `polytec2015theory`, `polytec2022psvsoftware`, `polytec2022psvpresentationen` (jeweils volltext teilweise; Notizen `polytec2015theory.md`, `polytec2022psvsoftware.md`, `polytec2022psvpresentationen.md`, `polytec2023messeinstellungen.md`).

## Volltext benötigt (LIT-FG08)

| Priorität | bibkey / Angabe | Grund | Ablage |
|---|---|---|---|
| A | harris1978windows (Harris, F. J.: On the Use of Windows for Harmonic Analysis with the Discrete Fourier Transform. Proc. IEEE 66(1), 1978, S. 51-83) oder brandt2011noise | Das Theory Manual nennt W_RBW nur „Window factor“ (Tab. 5.1) und definiert es nicht. Die Gleichsetzung W = N·Σw²/(Σw)² (äquivalente Rauschbandbreite) braucht eine Fachquelle, sonst bleibt sie in FG-08 5.1 als eigene Herleitung gekennzeichnet. | `Input/literatur/` |
| B | Polytec Theory Manual zu PSV 10.x (liegt nur als Stand 9.1 vor), ggf. Hilfe im Help-Menü der Messrechner-Software 10.4 | Ob Gl. 3.17, Tab. 5.1 und die SE-Beschreibung (S. 13-7) in 10.4 unverändert gelten; Gewichtungsformel 1/Rauschpegel² steht nur in der Schulungsunterlage | `Input/literatur/polytec/Handbuecher/` |
| B | Polytec Software Manual PSV 10.4 (Messrechner) | Stufenbezeichnungen der SE (7-25: „Defaults“, „Standard“, „Best“, 7-6 „Fast … Excellent“) und Seitenzahlen für 10.4 | wie oben |
| C | Polytec Dokumentation des `.svd`-Formats (Punktfeld +0x3C, `feld_04`) | Keine der gelesenen Handbuchstellen beschreibt das Dateiformat; die Zuordnung `feld_3c` = Blockzahl stützt sich nur auf `MeasPoint.AverageCount` (BEM) und Datenprüfung. Vermutlich nicht öffentlich; Anfrage beim Hersteller nur über den Nutzer | – |

## Lücken (LIT-FG08)
- Keine belastbare Quelle, die ausdrücklich sagt, dass Overrange-Punkte aus dem Mittel über alle Punkte entfallen (`polytec2022psvpresentationen`, 3-24 und 3-37 reichen nur für Schlussfolgerung).
- Keine Quelle für die Koeffizienten von Blackman-Harris und Flat Top in PSV.

# Nachtrag Paket FINAL-LIT (Stand 2026-12-29)

Vollständige Zuordnung: `2026-12-29_belegliste_final.md`. Entschärft durch frei gelesene Quellen: `goege2007gvt` (Rolle des GVT jetzt über `volkmar2025ama`, `tang2024flutter` belegt), `duff2017orthonormal`/`frisvad2012orthonormal` (jetzt `pharr2023pbrt`), Lehrbuch zu Verifikation und Validierung (jetzt `ecss2023glossary`). [MS-CFB] hat jetzt den Eintrag `microsoft2024mscfb` (metadaten).

| Priorität | bibkey / Angabe | Grund | Beschaffung |
|---|---|---|---|
| A | bendat2010random | Zufallsfehler von Phase und Kohärenz, Herleitung H1/H2 | Bibliothek |
| A | rothberg2017ldvreview | begutachtete Übersicht zu Heterodyn- und Scanning-LDV | RWTH-Zugang |
| A | rothberg2012framework, rohe2020alignment | Unsicherheit der 3D-Zerlegung | RWTH-Zugang |
| B | harris1978windows oder brandt2011noise | Primärbeleg der Rauschbandbreite | RWTH-Zugang, Bibliothek |
| B | allemang2003mac | hermitesche MAC-Form als Primärbeleg | RWTH-Zugang |
| B | ewins2000modal | Definition der Betriebsschwingform, Dämpfung | Bibliothek |
| B | PCB 288D01 Datenblatt, Kalibrierscheine von Impedanzkopf und Vibrometer | Vorzeichen, Empfindlichkeit, Unsicherheit | Institut, Hersteller |
| B | Polytec Release Notes PSV 10.4 | `/regserver` | Messrechner bzw. USB-Stick |
| C | nasa2014hdbk7008, faa2024ac25629 | frei im Netz, aber Host in der Sitzung nicht freigegeben | selbst herunterladen nach `Input/literatur/` |

**Ohne Quelle geblieben:** Zufallsniveau 1/N des MAC; Zuordnung der VDD-Demodulation zum PSV QTec 3D; Verhalten von `ScanEx` bei aktivem Generator.

# Nachtrag Paket FINAL-LIT-2 (Stand 2026-12-29)

| Priorität | bibkey / Angabe | Grund | Beschaffung |
|---|---|---|---|
| A | rohe2015polytecscripts (SAND2015-7121R, OSTI 1213303) | Python-Skripte zum Einrichten von 3D-Messungen mit Polytec; berührt die Lücke in 2.4 unmittelbar | **erledigt 2026-12-30:** gelesen, `literatur/volltexte/` |
| B | Polytec, Broschüre „Automation“ (OM_PB_Automation_E_52167) und RoboVib (OM_PB_RoboVib_E_52214) | Umfang der Automatisierung, die der Hersteller selbst anbietet | frei auf polytec.com, Host nicht freigegeben |

## Nachtrag 2026-12-30: Versuch, Volltexte zu laden

Freigegeben und geprüft: OSTI (Rohe 2015 geladen); Wiley, IRIS Univpm und Loughborough (Browser-Prüfung gegen automatische Zugriffe, nicht umgangen); sandv.com (Zertifikat abgelaufen, nicht geladen).
Von Hand zu laden und nach `Input/literatur/` zu legen: Rothberg 2017, Peeters 2004 (Open Access), Allemang 2003, Allemang/Brown 1998 und 1982, Bendat/Piersol, Ewins, Harris 1978, Brandt.
