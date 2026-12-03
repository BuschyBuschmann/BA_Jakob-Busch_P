# AW-R3: Volltext-Prüfung ECSS-E-ST-10-03C (Rev.1), Göge 2005, Pappa 1993, Ewins 2000 (Stand 2026-12-03)

**Auftrag:** (1) ECSS-E-ST-10-03C auf Vorher/Nachher-Prüfungen auswerten, (2) für Göge u. a. 2005, Pappa u. a. 1993 und Ewins 2000 prüfen, ob ein frei und legal zugänglicher Volltext erreichbar ist, (3) Prüfstand in `literatur.bib` nur dort anheben, wo gelesen wurde.
**Einschränkung der Reichweite:** Ich habe nur die vom Nutzer freigegebenen Hosts (`ecss.nl`, `elib.dlr.de`, `dlr.de`, Siemens) abgerufen. `ntrs.nasa.gov` wird vom Proxy abgelehnt; einen Abruf über andere Wege (Dritthosts, Verlagsseiten) habe ich nicht erzwungen, ein entsprechender Sammelversuch wurde vom System zu Recht gestoppt. Ergebnis für Pappa und Ewins ist deshalb „über erlaubte Hosts nicht erreichbar“, **nicht** „nicht frei verfügbar“.
**Ablage von PDFs:** keine. Die ECSS-Datei liegt nur im Arbeitsverzeichnis der Sitzung (Urheberrecht: Copyright 2022 ESA für die Mitglieder von ECSS).

## 1 ECSS-E-ST-10-03C Rev.1 „Space engineering – Testing“

**Prüfstand: volltext (teilweise)**, bib-Eintrag `ecss2022testing` angehoben.
- **Ausgabestand:** Deckblatt „ECSS-E-ST-10-03C Rev.1, 31 May 2022“; Änderungsprotokoll (S. 3): „ECSS-E-10-03A First issue 15 February 2002; ECSS-E-10-03B Never issued; ECSS-E-ST-10-03C Second issue 1 June 2012; ECSS-E-ST-10-03C Rev.1 Second issue, Revision 1, 31 May 2022“. Die ecss.nl-Seite führt Rev.1 (31.05.2022); MD5 der geladenen Datei (7f5fb55d…) stimmt mit der auf der Seite genannten überein. Eine noch neuere Revision wurde auf der Seite nicht genannt (nicht gleichbedeutend mit Nichtexistenz).
- **Gelesen:** Deckblatt, Änderungsprotokoll (S. 3/4), Definitionen 3.2.21 und 3.2.24 (S. 18), Anforderung 5.1 f (S. 43), alle Resonanzsuche-Klauseln der mechanischen Tests (Geräteebene S. 74/75, Elementebene S. 115 bis 119). **Nicht gelesen:** Thermal-, Druck-, EMV-, Solarzellen- und Mikrovibrationsabschnitte, Anhänge, Kapitel 4 (u. a. Toleranzen, Messunsicherheit, Tabelle 4-2).
- **Änderungen gegenüber der Fassung von 2012:** Das Änderungsprotokoll (S. 4) listet 5.5.2.3, 5.5.2.4 und 5.5.2.5 (Geräteebene: Random, Acoustic, Sinusoidal) **nicht** unter den geänderten Anforderungen. Daraus folgt, dass die Resonanzsuche-Klauseln dort vermutlich schon in der Fassung von 2012 standen. Die 2012-Fassung selbst habe ich nicht gelesen, die Folgerung ist unbelegt.

### 1.1 Definitionen (S. 18)

- **Resonanzsuche (3.2.24):** „frequency sweep of low level sinusoidal vibrations to characterise main resonant modes for preparing the higher level runs, and to show possible deficiencies in workmanship, as a consequence of high level runs“. Note: auch „signature test“, „low level sinusoidal vibration test“, „low level sine sweep“, „low level sweep“, „low level test“.
- **Reduzierter Funktionstest, RFT (3.2.21):** „sub-set of the full functional test to verify the integrity of the major functions of the item under test, with a sufficiently high degree of confidence, in a relatively short time“.

### 1.2 Vorher/Nachher-Anforderungen mit Schwellen

Alle Zeilen sind Anforderungen der Norm („shall“, normativ). Kriterien gelten **„for modes with an effective mass greater than 10 %“** (Zitat aus allen Klauseln). Die Anforderungen stehen im Kapitel 5 „Space segment equipment test programme implementation requirements“ (Gerät) bzw. 6 (Element); Tabellen zur Anwendung je Modellphilosophie (Qualifikation, Abnahme, Protoflug) habe ich nicht im Detail geprüft.

| Ebene | Test (Klausel) | Fundstelle | Anforderung wörtlich (englisch) | Schwellen |
|---|---|---|---|---|
| Gerät | Random vibration (5.5.2.3) | S. 74, IDs `ECSS-E-ST-10-03_0750132/0750133` | „In order to evaluate the space segment equipment integrity a resonance search shall be performed before and after the random vibration test.“ | Frequenzverschiebung „less than 5 %“, Amplitudenverschiebung „less than 20 %“ |
| Gerät | Acoustic (5.5.2.4) | S. 75, IDs `0750138/0750139` | „… a low level acoustic run (-8 dB the qualification level) shall be performed before and after the acoustic qualification run by determining resonant frequencies.“ | Frequenz „less than 5 %“, Amplitude „less than 40 %“ |
| Gerät | Sinusoidal vibration (5.5.2.5) | S. 75, IDs `0750142/0750143` | „A resonance search shall be performed before and after the sinusoidal vibration test to determine resonance frequencies to evaluate the space segment equipment integrity.“ | Frequenz „less than 5 %“, Amplitude „less than 20 %“ |
| Element | Transient und Sine burst | S. 115/116, IDs `0750284/0750285` | „A resonance search shall be performed before and after the transient and sine burst tests to determine resonance frequencies to evaluate the product integrity.“ | Frequenz „less than 5 %“, Amplitude „less than 20 %“ |
| Element | Acoustic | S. 116/117, IDs `0750293/0750294` | „… a low level acoustic run shall be performed before and after the acoustic run for determining resonant frequencies.“ Note: „Typical value for the low level acoustic is -8 dB the qualification level.“ | Frequenz „less than 5 %“, Amplitude „less than 40 %“ |
| Element | Random vibration (6.5.2.7) | S. 118, IDs `0750303/0750304` | „… a resonance search shall be performed before and after the random vibration test by determining resonant frequencies.“ | Frequenz „less than 5 %“, Amplitude „less than 20 %“ |
| Element | Sinusoidal vibration (6.5.2.8) | S. 119, IDs `0750312/0750313` | „A resonance search shall be performed before and after the sinusoidal vibration tests to determine resonance frequencies to evaluate the product integrity and to compare the resonance frequency distribution with that of the mathematical model or modal survey.“ | Frequenz „less than 5 %“, Amplitude „less than 20 %“ |

Zusätzliche Stellen:
- **Allgemeine Forderung (5.1 f, S. 43, ID `0750093`):** „RFT shall be performed before and after each environmental test block as well as before and after transportation.“ Note: dieser Test erlaubt, die Integrität des Geräts zu prüfen. Es steht dort **keine** Schwelle; der RFT ist ein Funktionstest, keine Resonanzsuche.
- **Element, Sinusoidal, Notes (informativ, S. 119):** „Any significant shift in resonance frequencies from those analytically determined is an indication of improper assembly or materials defects.“ und „This resonance search can be used to update the Finite Element Model in case of design modification w.r.t. the previously tested model.“

### 1.3 Einordnung für das Paket (Befunde, keine Entscheidung)

1. **Das Kriterium für V-A (Vorher/Nachher) ist damit belegt, wenn auch aus einem anderen Kontext.** Die Beispielwerte (5 % Frequenz, 20 % bzw. 40 % Amplitude, jeweils für Moden mit mehr als 10 % effektiver Masse) stammen aus der Umwelt-Qualifikation von Raumfahrt-Hardware, nicht aus einem Messreihen-Wiederholbarkeitstest. Sie sind in der Norm **Anforderungen** für die dort geprüften Testarten, sie sind **nicht** als allgemeines Wiederholbarkeitskriterium formuliert. Für unser Paket kommen sie nur als zitierfähiges Beispiel für „Resonanzverschiebung vor/nach Belastung“ in Frage; die tatsächliche Toleranz bleibt Sache der Prüfvorschrift des Nutzers.
2. **Anwendbarkeit auf unsere Daten:** Frequenz- und Amplitudenverschiebung einer Spitze lassen sich aus zwei Messdateien berechnen. Die Beschränkung auf Moden mit effektiver Masse > 10 % braucht effektive Massen (Modalmodell mit Massenmatrix) und ist ohne FE-Modell nicht prüfbar. Das ist eine fachliche Folgerung, die der `strukturdynamik-experte` bestätigen sollte.
3. **Bezug zu 32-11C:** ECSS-E-ST-32-11C 5.4.4e verlangt Unversehrtheitsprüfung durch FRF vor und nach dem Test ohne Schwelle (AW-R2). Die Schwellen stehen in 10-03C Rev.1. Querverweis in der Norm 10-03C auf 32-11C habe ich nicht gesucht.
4. Die Norm unterscheidet die Amplitudenschwellen nach Anregungsart (20 % bei Vibration, 40 % bei Akustik). Für Shaker-Messungen am Prüfling wäre 20 % die einschlägige Zeile, falls überhaupt zitiert.

## 2 Göge u. a. 2005 (Linearity Plots)

**Ergebnis:** Ein frei zugänglicher Volltext wurde **nicht gefunden.** Das DLR-Archiv hat nur den Katalogeintrag (`elib.dlr.de/14485`: „Dieses Archiv kann nicht den Volltext zur Verfügung stellen“); die Websuche fand keine Open-Access-Kopie (nur DLR-eLib, eine Aggregatorseite mit Abstract und ein leerer MaRDI-Eintrag). Die Verlagsseite (Elsevier) war nicht abrufbar (Host nicht freigegeben).
**Prüfstand `goege2005linearity`:** `metadaten`, Kurzfassung vollständig gelesen (Autoren, Zeitschrift, Band 40, S. 27-48 bestätigt; kein DOI und keine Heftnummer im Eintrag). **Nicht angehoben.**

**Was die Kurzfassung sagt (englisch, sinngemäß; kein Zitat aus dem Artikel):**
- Linearity Plot: Auftragung der **Resonanzfrequenz einer Mode über dem Anregungspegel**.
- Standardverfahren in GVT sei die Harmonic-Balance-Methode, die das dynamische Verhalten **auf dem Anregungspegel linearisiert**; sie verlangt harmonische Anregung (üblicherweise Phasenresonanzversuch). Die Daten seien dadurch mit Nachverarbeitung (FE-Abgleich, Flatterrechnung) verträglich.
- Der Artikel zeigt gemessene Linearity Plots typischer Nichtlinearitäten (Spiel in Verbindungen, Hydraulik in Steuerflächen, Reibung), analytische Plots für nichtlineare Steifigkeits- und Dämpfungsmodelle und bewertet die Beobachtbarkeit der Art der Nichtlinearität aus den Plots.
- **Pegelzahl:** Die Kurzfassung nennt **keine** Anzahl von Anregungspegeln. Aus ihr lässt sich nicht ableiten, wie viele Pegel für einen Linearity Plot nötig sind. (Auch ECSS-E-ST-32-11C 5.4.4 nennt „different input levels“ ohne Zahl.)

**Weitere freigegebene eLib-Kurzfassungen (gelesen, Prüfstand `metadaten`, neu in `literatur.bib`):**
- `gloth2003swept` (IMAC XXI 2003, `elib.dlr.de/14523`): Linearitätsprüfung aus Swept-Sine-Messungen mit Phasentrennung; Auftragen von Modalparametern wie der Eigenfrequenz über dem Anregungspegel heißt dort „impedance plots“; Anregungspegel bei Swept-Sine aus Kraft oder Anregepunkt bestimmbar.
- `goege2004intl` (IMAC XXII 2004, `elib.dlr.de/14420`): Methode INTL (zeitreihenbasierte Linearity Plots über Force-State-Mapping).
- `fuellekrug2012nonlinearity` (InTech-Buchkapitel 2012, `elib.dlr.de/79465`): ISBN 978-953-51-0816-0; ob der Verlag das Kapitel frei bereitstellt (und unter welcher Lizenz), ist **nicht geprüft**; Hinweis für den Nutzer.

## 3 Pappa, Elliott, Schenk 1993 (Consistent-Mode Indicator)

**Ergebnis:** Über die erlaubten Hosts **kein Volltext erreichbar.** Die Websuche nennt als Vorfassung das NASA Technical Memorandum 107607 (April 1992) und die Konferenzfassung AIAA 1992-2136; NTRS (`ntrs.nasa.gov`) ist in der Sitzung gesperrt. NASA-Berichte sind üblicherweise frei abrufbar, das habe ich nicht an der Seite geprüft. Die gefundene Kopie bei einem Dritthost (typeset.io) habe ich nicht verwendet (Herkunft und Rechtslage unklar).
**Prüfstand `pappa1993cmi`:** `metadaten`, **nicht angehoben** (Notiz um die TM-Nummer aus der Suche ergänzt; TM-Nummer stammt aus nur einem Suchtreffer und ist ungeprüft).

**MPC/MCF-Definition: nicht aus Pappa belegbar.** Als Ersatzbeleg habe ich die gelesene ECSS-E-ST-32-11C geprüft:
- **MCF (Modal Confidence Factor)**, Definition 3.2.27, S. 15: „indicator of computational noise modes in time domain parameter estimation methods“, mit Formel (Projektion einer berechneten Mode auf die massennormierte Mode mit \(e^{-\lambda_r\Delta\tau}\)); Note 2/3: \(\mathrm{MCF}_r\approx 1\) bedeutet physikalische Mode, \(\mathrm{MCF}_r\ll 1\) rechnerische Rauschmode. Das ist die **ECSS-Definition für Zeitbereichsverfahren**, nicht Pappas CMI; Bildformel nur teilweise im Text lesbar.
- **MPC (Modal Phase Collinearity):** In Anhang B der Norm (B.4.5, S. 73, informativ) nur als Name unter den Genauigkeitsindikatoren des ERA genannt („rank of the block data matrix …; modal amplitude coherence; modal phase collinearity“), **ohne Definition**.
- Damit bleibt die Definition von MPC und der Zusammenhang CMI = EMAC × MPC (aus der Suche) **ungeprüft**; FA-B10 R-7 bleibt offen.

## 4 Ewins 2000 (Modal Testing)

**Ergebnis:** Kein legal frei zugänglicher Volltext; es handelt sich um ein urheberrechtlich geschütztes Lehrbuch. Eine Suche nach dem Inhaltsverzeichnis ergab nur Händlerseiten mit lückenhafter Gliederung (Kapitel 1 und Beginn von 2, ein Eintrag „Fourier Analysis“ als Kapitel 5); ein im Treffer gelistetes PDF auf einer Universitätsdomain (Vorwort/Vorspann) habe ich **nicht** geöffnet, weil die Rechtslage unklar ist. Daher **keine Auswertung** der gewünschten Punkte (Antriebspunkt, Massenlinie, Linearitätsprüfung).
**Prüfstand `ewins2000modal`:** `metadaten`, unverändert. Die Katalogangaben (Research Studies Press, Baldock, 2. Aufl. 2000, ISBN 0-86380-218-4, laut Händlerliste 592 Seiten) decken sich mit dem bestehenden bib-Eintrag; Wiley-Angabe und Seitenzahl bleiben, wie im Eintrag vermerkt, unsicher.
**Beschaffung:** Volltext/Kapitel über die RWTH-Bibliothek (siehe 5). Gesucht sind Stellen zu Antriebspunktmessung und -auswertung, Massenlinie (Mass Line, Verhalten unterhalb der ersten Resonanz), Linearitätsprüfung (FRF bei mehreren Pegeln) und Aufhängung/Frei-frei-Lagerung.

## 5 Vom Nutzer als PDF zu beschaffen (Ablage `Input/literatur/`)

| Priorität | Quelle | Bibliografische Angabe | Wofür | Weg |
|---|---|---|---|---|
| A | Göge u. a. 2005 | Göge, D.; Sinapius, M.; Füllekrug, U.; Link, M.: Detection and description of non-linear phenomena in experimental modal analysis via linearity plots. International Journal of Non-Linear Mechanics 40 (2005), S. 27-48 (Elsevier) | Pegelzahl und Auswertung von Linearity Plots (V-B), Dämpfungsvariation | RWTH-Bibliothek (Volltext über RWTH nötig); Autorenanfrage über DLR möglich |
| A | Ewins 2000 | Ewins, D. J.: Modal Testing: Theory, Practice and Application. 2. Aufl., Research Studies Press, Baldock 2000, ISBN 0-86380-218-4 (Ausgabe am Buch prüfen: Wiley-Neuauflage?) | Antriebspunkt, Massenlinie, Linearitätsprüfung, Aufhängung | RWTH-Bibliothek (Buch oder Kapitel-Scan der UB) |
| B | Pappa u. a. 1993 | Pappa, R. S.; Elliott, K. B.; Schenk, A.: Consistent-mode indicator for the eigensystem realization algorithm. Journal of Guidance, Control, and Dynamics 16 (1993), S. 852-858, DOI 10.2514/3.21092; Vorfassung NASA TM 107607 (April 1992, laut Suche, ungeprüft) | MPC/CMI-Definition (FA-B10 R-7) | NASA-Berichtsserver (Host in der Sitzung gesperrt; Nutzer lädt TM herunter) oder RWTH |
| B | ECSS-E-ST-10-03C Rev.1 | siehe Abschnitt 1 | bereits ausgewertet, **kein** Beschaffungsbedarf | – |
| C | Füllekrug 2012 | Füllekrug, U.: Non-linearity in structural dynamics and experimental modal analysis. In: Nonlinearity, Bifurcation and Chaos – Theory and Applications, InTech 2012, ISBN 978-953-51-0816-0 | Überblick zur Nichtlinearität in der Modalprüfung; Lizenz am Verlag prüfen | Verlagsseite (Zugang/Lizenz prüfen) |

## 6 Lücken nach AW-R3

- Pegelzahl für Linearity Plots weder in der Kurzfassung noch in ECSS 32-11C 5.4.4 genannt; Göge 2005 im Volltext nötig.
- MPC-Definition und Bezug zum CMI nicht belegt (Pappa nicht gelesen); ECSS 32-11C definiert nur MCF (Zeitbereich) und nennt MPC ohne Definition.
- Ewins: Antriebspunkt, Massenlinie, Linearitätsprüfung nicht ausgewertet.
- ECSS 10-03C Rev.1: Kapitel 4 (Toleranzen, Messunsicherheit), Qualifikations-/Abnahme-Zuordnung der Resonanzsuche-Klauseln und die 2012-Fassung nicht gelesen. Die Resonanzsuche-Schwellen sind auf Raumfahrt-Hardware und Umwelttests ausgelegt.
- Die Frage, ob eine Querverweisung zwischen 10-03C und 32-11C besteht, offen.

## Rückmeldung an den Orchestrator

**Paket:** AW-R3 · **Status:** ERLEDIGT mit Einschränkung: Pappa und Ewins nicht lesbar (Hosts bzw. Rechtslage), Göge nur Kurzfassung.

**Ergebnis (unter `/home/user/BA_Jakob-Busch_P/in_progress/literatur/`):**
- `2026-12-03_AW-R3_volltexte.md` (diese Datei).
- `literatur.bib`: `ecss2022testing` auf **volltext (teilweise)** angehoben (MD5 der Datei stimmt mit ecss.nl überein); `ecss2012testing`, `goege2005linearity` und `pappa1993cmi` nur in der Notiz ergänzt, Prüfstand `metadaten` unverändert; 3 neue DLR-Einträge mit `metadaten` (`goege2004intl`, `gloth2003swept`, `fuellekrug2012nonlinearity`). 105 Einträge, keine doppelten Schlüssel.
- Kein PDF abgelegt.

**Hauptbefunde zu ECSS-E-ST-10-03C Rev.1 (31.05.2022, gedruckte Seiten):**
- Resonanzsuche vor/nach dem Test ist bei Random, Sinus, Akustik (Geräteebene S. 74/75) und Transient/Sine burst, Akustik, Random, Sinus (Elementebene S. 115 bis 119) verbindlich („shall“).
- Kriterien: Frequenzverschiebung kleiner als 5 %; Amplitudenverschiebung kleiner als 20 % (Random, Sinus, Transient/Sine burst) bzw. 40 % (Akustik); jeweils „for modes with an effective mass greater than 10 %“.
- Definition Resonanzsuche in 3.2.24 (S. 18). RFT vor/nach jedem Umwelttestblock in 5.1 f (S. 43), ohne Schwelle.
- Damit ist das Vorher/Nachher-Kriterium aus V-A zitierfähig belegt, aber nur als Beispiel aus der Umweltqualifikation von Raumfahrt-Hardware, nicht als Wiederholbarkeitskriterium. Die 10-%-Massenbedingung braucht ein Modalmodell mit effektiven Massen.

**Wie verifiziert:** PDF von ecss.nl geladen, per `pdftotext` gelesen, Prüfsumme gegen die Angabe auf der Seite verglichen, Fundstellen mit Seite und Anforderungs-ID. Abgelegt wurde nichts.

**Was der Nutzer als PDF beschaffen muss (Priorität):**
1. A: Göge u. a. 2005, Int. J. Non-Linear Mechanics 40, 27-48 (RWTH).
2. A: Ewins 2000, Modal Testing, 2. Aufl. (RWTH).
3. B: Pappa u. a. 1993, JGCD 16, 852-858 bzw. NASA TM 107607 (Nummer ungeprüft).
4. C: Füllekrug 2012 (InTech), falls das Kapitel frei zugänglich ist.
Genaue Angaben stehen in Abschnitt 5. Eintrag in `leseliste.md` ist angehängt.

**Lücken:** siehe Abschnitt 6.

**Akzeptanzkriterien:**
- ✅ ECSS 10-03C Rev.1: Revisionsstand und Resonanzsuche-Kriterien mit Seite, wörtlich, normativ/informativ gekennzeichnet.
- ⚠️ Göge: Kurzfassung gelesen, Pegelzahl nicht ermittelbar.
- ❌ Pappa (MPC/MCF) und Ewins (Antriebspunkt, Massenlinie, Linearität): kein Volltext, nicht ausgewertet; stattdessen leseliste.
- ✅ Prüfstand nur angehoben, wo gelesen.
- ✅ Schreiben nur unter `in_progress/literatur/`, keine Commits, keine Modellbezeichnungen.

**Rückfragen:**
- [nicht blockierend] Soll `ntrs.nasa.gov` für einen Abruf von NASA TM 107607 freigegeben werden? Annahme bis zur Klärung: Nutzer lädt das PDF selbst.
- [nicht blockierend] Soll ich die 2012-Fassung von 10-03C und Kapitel 4 (Toleranzen) zusätzlich auswerten? Annahme: nicht nötig.

**Empfehlung für den nächsten Schritt:** Die 5-%/20-%-Zeile aus 10-03C Rev.1 dem `strukturdynamik-experte` als zitierfähiges Beispiel für V-A vorlegen, mit dem Vorbehalt „Umwelttest-Qualifikation, effektive Masse > 10 %“. Die Entscheidung, ob und welche Schwellen das Paket übernimmt, trifft der Nutzer.
