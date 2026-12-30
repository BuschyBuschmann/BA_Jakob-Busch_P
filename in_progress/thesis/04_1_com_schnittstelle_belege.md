# Belegliste zu Abschnitt 4.1 „Analyse der COM-Schnittstelle“ (Rohfassung, KI-Entwurf, Paket TH-4.1, Korrektur TH-4.1-K2, Stand 2026-12-17)

Text: `in_progress/thesis/04_1_com_schnittstelle.tex`. Pfade relativ zu `in_progress/`. LB = `laborbuch/`, FL = `analysen/2026-11-02_PSV-beobachtungen_faktenliste.md`, UE = `analysen/2026-11-02_nach-termin_uebersicht.md`, ER = `versuche/erkundung/erkundung_BEOWOLF_<Datum>/`, MP23 = `versuche/2026-11-23_messrechner/durchgaenge/2026-11-23_163842_trockenlauf/01_D_test.protokoll.json`. Kennzeichen: [Gerät] am Gerät beobachtet bzw. im Laborbuch als bestanden geführt, [Dok] nur Herstellerdokumentation, [Code] gelesen, nicht ausgeführt, [Deutung] Schluss des Autors, nicht geprüft.

**Zur Quellenführung (Korrektur K1):** Analysen, Faktenliste, Erkundungsberichte und Laborbücher stehen nicht mehr als Quellen im Fließtext, sondern hier. Im Text stehen stattdessen „Terminprotokoll/Erkundungsprotokoll/Messprotokoll“ mit Datum und Platzhalter `\xrefoffen{Anhang}`; der Anhang „Protokolle der Messtermine“ ist vom Verfasser anzulegen (Laborbuchauszüge, Erkundungsberichte, Messprotokoll-JSON).

**Meta-Aussagen, aus dem Fließtext entfernt:** „Code nur gelesen / nicht ausgeführt“ (Gutachten Z. 109, 144) gilt für alle [Code]-Belege dieser Datei; der Docstring-Beleg in `adapter.py` (`lies_abgleich`, Z. 909: „Jeder Wert wird einzeln gelesen; ein COM-Fehler bei einem Feld macht nur dieses Feld zu `None`“) wurde am Quelltext gelesen, nicht ausgeführt. Ob die Methode auch für die Felder der Tab. 4.1.4 gilt, ist nicht geprüft (Docstring betrifft den Abgleich; die Textaussage nennt daher die Methode).

**Abweichung ADR-010 gegen Code:** ADR-010 (Entscheidung): „Nur `SuppressMessagesForAutomation`; Events mit konservativer Antwort als Experiment `--ereignisse`“. `software/src/ldv_automation/geraet/com/richtlinie.py` (Z. 30–31): S10 nicht freigegeben, Ereignisbetrieb `--ereignisse` laut Streichliste (Plan P2, Abschnitt 8) „das erste entfallende“. Der Text nennt beides getrennt (ADR sieht Experiment vor, Stand des Codes gibt nicht frei). Klärung durch den Verfasser nötig, ob ADR-010 fortzuschreiben ist.

**Prüfstand CHM (K1, Befund 2):** `polytecbem`/`polytecpfa` gelesen laut `literatur/polytecbem.md`, `polytecpfa.md` (2026-12-17). Zitiert mit Themendatei: Early/Late Binding (`Access_to_Interfaces`, belegt), Cast auf Default-Interface (belegt, nur allgemein), `PSV/AcquisitionInstance` Remarks (belegt), `Opening_and_Closing_Files` (belegt), PFA `Examples` Abschnitt Python (belegt; Dateizugriff, nicht Erfassung). Nicht belegt in den Notizen: `/regserver` (Release Notes liegen nicht vor), konkrete Fälle IApplication5/Exporter/IWaveform, Tabelle der Objektmitglieder, Aussage zu Ereignissen, Late-Binding-Laufzeitverhalten. Dafür bleiben 4 `\belegfehlt` im Text (vorher 13).

**Hinweis:** Die Tabellen 4.1.1 bis 4.1.6 geben den Stand nach K2 wieder; die Änderungen aus K1 (Befund-Nr. G1) und K2 (G2) stehen am Ende.

## 4.1.1 Objektmodell und Ablauf

| Aussage | Beleg |
|---|---|
| PSV per COM fernsteuerbar | `polytec2025com` Folie 2 (volltext; Herstelleraussage) |
| Einstiegsobjekte AcquisitionInstance/PresentationInstance | `polytec2025com` Folie 9 (laut bib-Notiz) |
| Ablauf verbinden, Dateiname, Scan, Warten bis „gestoppt“ | `polytec2025com` Folie 12; Analyse I1 Abschnitt 1 (Ablauf 3) |
| Lokaler Betrieb, DCOM für fremde Rechner mit aufwendigen Sicherheitseinstellungen (Herstellerangabe) | `polytec2025com` Folie 13 |
| Typbibliotheken verteilt (PSV, PolyFile, PolyProperties, …) | I1 Abschnitt 1 „Aufbau“ (BEM-Inhaltsverzeichnis) [Dok]; `\belegfehlt` |
| Tabelle Objekte (Zeilen) | I1 Abschnitt 1 (Zentrale Objekte), I5; [Dok], Mitglieder nicht am Gerät einzeln geprüft |
| Ereignisse nur für Makrosprache gezeigt, Polling Herstellerweg | I1 Abschnitt 2 („Events“); `\belegfehlt` |
| Betreuer: Remotedesktop reicht (B2); „DCOM-Fernsteuerung nicht vorgesehen“ ist Folgerung des Autors, getrennt von der Herstellerangabe (K2, N4) | LB 2026-11-09_betreuertermin-daniel |
| Betreuernotiz zu Python = persönliche Mitteilung | bib-Notiz `polytec2025com` |
| Python-Beispiele (pywin32) nur für File Access | I1 Abschnitt 2 („Belegt“; PFA Examples); `\belegfehlt` |
| pywin32 gewählt; Gründe: auf Messrechner freigegeben (F4), in Polytec-Beispielen genannt, gleiche Basis wie Erkundungsskript; comtypes/pythonnet erfordern nicht freigegebene Installationen; Nachteil Windows-only (K2, N4: kein „deshalb“ aus dem PFA-Beispiel) | ADR-002 |

## 4.1.2 Voraussetzungen am Messrechner

| Aussage | Beleg |
|---|---|
| PSV 10.2/10.3/10.4 parallel, laufend 10.4.0.1 | FL A1; LB 2026-11-02 Ergebnis [Gerät] |
| 2.11.: ProgIDs fehlen, Typbibliothek fehlt; PolyFile.PolyFile und PolyWaveforms registriert | FL A5; LB 2026-11-02; ER 2026-11-02_143255/_150024 [Gerät] |
| Folge: kein Hardwaretest der Software bestanden (2.11.) | LB 2026-11-02 Ergebnis „Nicht erreicht“ |
| Release Notes 10.4: `/regserver` bzw. Reparaturinstallation | FL A6 (Auszug im Chat), LB 2026-11-02; `\belegfehlt` (keine bib-Quelle) |
| Vorbereitung: Zustimmung Betreuer, Frage nach Nutzung älterer Versionen; „nur eine Version“ nur als Frage | `versuche/2026-11-02_prototyp/com_registrierung_psv104.md` |
| 23.11.: 5 von 5 ProgIDs registriert; LocalServer32 = PSV 10.4 `PSV.exe`; 32-Bit-Sicht ohne CLSID-Eintrag; Python 3.11.9 64 Bit | LB 2026-11-23 Schritt A0 und Ergebnis A0; ER 2026-11-23_154125/registry.reg.txt, zusammenfassung.md (P1-1) [Gerät] |
| Datum/Person/Befehl der Registrierung nicht dokumentiert | LB 2026-11-09 „Offene Punkte“; LB 2026-11-23 ohne Eintrag; `\belegfehlt` |
| Fehlermeldung mit Hinweis `/regserver`, Registry nur lesend; Desktop-Hinweis als Verdacht | LB 2026-11-02_k2d-psv-einblicke-code (Ergebnis (1), Nachtrag 2026-11-03); Gerätetest „nicht bestanden, bis Jakob bestätigt“; `\belegfehlt` |
| Zwei Verknüpfungen /Acquisition und /Desktop | FL A3; LB 2026-11-02 „Startmodi“ [Gerät] |
| AcquisitionInstance in Desktop-Versionen nicht verfügbar | I1 Abschnitt 1 (BEM PSV~AcquisitionInstance), FL A4 [Dok]; `\belegfehlt` |
| Desktop-Betrieb am Gerät nicht erprobt | UE Abschnitt 2a Punkt 1 (Prüfzettel); LB 2026-11-23 enthält keinen Desktop-Test; `\belegfehlt` |
| 23.11.: Dialog „keine Messköpfe“, IsRunning False, Abbrechen schließt PSV; nach Anschluss + Neustart Prüfpunkte ok | LB 2026-11-23 Ergebnis (Zeile „Ohne Messköpfe“), Vorgehen 3 bis 6, B1 [Gerät] |
| Zwei PSV-Prozesse zeitweise | FL A10 |
| Erkundungswerkzeug legt Instanz nicht ohne PSV-Prozess an (COM könnte PSV starten) | ER 2026-11-02_161125/zusammenfassung.md (P1-5-verbinden) |
| Adapter: ohne Prozess kein `Dispatch`, Start nur mit Schalter | Code `geraet/com/adapter.py`, Docstring `verbinde` (Z. ca. 541–590) [Code] |

## 4.1.3 Bindung und Schnittstellenversionen

| Aussage | Beleg |
|---|---|
| Polytec empfiehlt Early Binding | I1 Abschnitt 2, I5 Abschnitt 1.5 (BEM „Access to Interfaces“) [Dok]; `\belegfehlt` |
| Late Binding mit eigenen IntEnum; Gründe und Nachteile | ADR-003 (Alternativentabelle) |
| Meldungen: nur `SuppressMessagesForAutomation`, Ereignisse nicht umgesetzt | ADR-010; Code `richtlinie.py` Modultext (S10 nicht freigegeben) [Code] |
| Einstellungsdialog offen: drei Fehlversuche „gesperrt“ | LB 2026-11-23 Test 1 [Gerät] |
| Konstanten nicht gegen Typbibliothek abgeglichen; Prüfpunkt P1-4-typelibs-com ohne Konstanten | Code `konstanten.py` Modultext [Code]; ER 2026-11-23_154125/zusammenfassung.md (P1-4-typelibs-com) |
| Mode 1 / State 0 verträglich mit Enum | ER 2026-11-23 (P1-5-application, P1-6-zustand); I1 Tabelle PTCAcqMode/PTCAcqState; Verträglichkeit als Deutung gekennzeichnet; `\belegfehlt` |
| Cast: IApplication5 ohne Exporter; IWaveform braucht Cast | I5 Abschnitt 1.5 [Dok]; `\belegfehlt` |
| Waveform-Parameter per dynamischem Aufruf nicht lesbar (2.11.) | FL C3; ergebnisse_7b.md (M5) [Gerät]; „Cast ist Ursache“ [Deutung], im Text als Deutung gekennzeichnet |
| Typ/Name der Signalform lesbar (23.11.) | Analyse O15 Tabelle Generator (Gerät GL) |
| `Dispatch` mit ProgID aus Freigabeliste; Erzeugen am Gerät ungeprüft | Analyse O15 (Objekterzeugung, Prüfpunkt V6); Code `anregung_zugriff.py` Modultext [Code]; `\belegfehlt` |
| Ein Geräte-Thread (STA), Objekte verlassen ihn nie | ADR-008 |
| Whitelist-Proxy, Default deny, Protokoll; Fehler mit hresult/excepinfo | ADR-007; Code `whitelist.py` Modultext [Code] |
| Keine Fehlercodes in der Dokumentation | I1 Abschnitt 2 („Meldungen und Fehler“, „gezielt gesucht, nichts gefunden“); `\belegfehlt` |

## 4.1.4 Nicht lesbare und nicht schreibbare Felder

| Aussage | Beleg |
|---|---|
| T1 „Nur lesen“: 318 Zugriffe, keine Verweigerung, im Laborbuch als bestanden geführt; „Programm der Oberfläche“ nicht belegt (K2, N5) | LB 2026-11-23 Tabelle T1 [Gerät] |
| AcqBoardName/GeneratorName: COM-Fehler 0x80004001; Firmwarefelder lesbar | FL B2; ER 2026-11-02_161125 (P1-10-oeffnen); LB 2026-11-23 Zeile „Ohne Messköpfe“ (0x80004001) [Gerät] |
| Eingangsbereich Vibrometerkanal: Meldung „Der Kanal unterstützt keinen Eingangsbereich.“ (Feld `k0.eingangsbereich_v__fehler`); `signalform_typ` = 0 lesbar | MP23; Analyse O15 Abschnitt 2.2 |
| „Inv.“: keine Property gefunden; Zusammenhang Einschätzung | Analyse O15 Abschnitt 2.2 (Suche in Doku), LB 2026-11-23 B3 |
| Ref1 ohne Real/Imag; H1 Ref2&Ref1 nicht über Namen lesbar | FL C6 |
| Adapter liest Felder einzeln, Fehler je Feld | Analyse O15 Abschnitt 2.2 (Verweis auf `adapter.py:864`); Code nicht selbst geprüft, im Text so gekennzeichnet |
| 23.11.: 5600 Hz nicht übernommen (zurückgelesen 5000), 4000 Hz „Ungültiger Wert“, 6250 Hz „Bis“ blieb 5 kHz | LB 2026-11-23 Zeile T2 [Gerät], `versuche/2026-11-23_messrechner/README.md` (Trockenläufe) |
| 3.12.: 38 Stufen, 5600 Hz keine Stufe, 4000 Hz Stufe, 6250 Hz mit Von 0/Bis 6250 bestanden | LB 2026-12-03_messrechner-skript-bandbreite Ergebnis [Gerät] |
| Ablehnung 4000 Hz am 23.11. nicht erklärt | LB 2026-11-23 (keine Ursache genannt); im Text ausdrücklich so geschrieben |
| Zurücklesen jedes Werts, Abweichung = Fehler | KONVENTIONEN (Hardware), ADR-031 |

## 4.1.5 Polytec File Access

| Aussage | Beleg |
|---|---|
| PolyFile.PolyFile registriert, In-Process (32/64 Bit) | FL A5 (Erkundung 143255/150024) [Gerät] |
| File Access arbeitet ohne PSV-COM-Registrierung, wenn Datei nicht in PSV offen | FL C7; LB 2026-11-02 (Erkundung Stufe 1b, 16:11) [Gerät] |
| Sharing Violation bei gleichzeitigem Öffnen | I1 Abschnitt 3 (BEM/PFA „Opening and Closing Files“) [Dok]; `\belegfehlt`; Gerätetest steht aus (UE 2a Punkt 8) |
| Hinweis „Datei in PSV geöffnet?“ | LB 2026-11-02_k2d-psv-einblicke-code (Punkt 6) |
| 23.11.: ohne Messköpfe Datei über COM geöffnet, 2 Domänen, 12 Kanäle, 1600 Werte | LB 2026-11-23 Zeile „Ohne Messköpfe“ (Spalte „Bestätigt“ dort „–“, daher nur als beobachtet formuliert) |
| Eigener Leser Hauptweg, File Access Gegenprobe; Gründe; bitgleich/1e-8 (≤ 5,8·10⁻⁸), 6 Signale im Text (die Ablage nennt „acht Signale“; welche zwei der acht Signale fehlen, ist nirgends benannt und steht deshalb nicht im Thesistext, K2 N2); Format undokumentiert | ADR-020; LB 2026-11-02 (Ergebnis „Eigener Leser gegen PSV bestätigt“) |
| Achsenfehler (Faktor 2,5) | LB 2026-11-02; Verweis `sec:ausw-konventionen` in 04_4 |

## 4.1.6 Bewertung

| Aussage | Beleg |
|---|---|
| Verbinden, Lesen, Setzen/Zurücklesen im Trockenlauf am Gerät beobachtet und bestätigt | LB 2026-11-23 (T1, T2, Test 1 bis 3), LB 2026-12-03 |
| Handbuch Version 10.1, Gerät 10.4.0.1 | bib `polytec2022psvsoftware` (Titel), ER 2026-11-23 |
| Keine echte Messung aus der Software; Scan am Gerät nicht erprobt | LB 2026-11-23 „Nicht durchgeführt“; LB 2026-12-03 („Keine echte Messung“); 04_2 Abschnitt `sec:ansteuerung-stand` |

## Nicht verwendet (bewusst)

- Release Notes, Basic Engine Manual und File-Access-Hilfe als Primärstelle: nicht gegengelesen (Prüfstand), nur über Analysen.
- Plan P2 (Architektur): nicht eigens gelesen; Aussagen nur über die ADR.
- Streichliste / Prototyp-Annahmen M1 bis M15: gehören zu 4.3/4.4.
- Early-Binding-Test oder Eventbetrieb am Gerät: nicht durchgeführt, nicht behauptet.

## Ergänzungen K1 (Befund-Nr. des Gutachtens TH-4.1-G1)

| Nr. | Änderung | Beleg |
|---|---|---|
| 1 | Eingangsbereich: Meldung „Der Kanal unterstützt keinen Eingangsbereich.“ als Feld `k0.eingangsbereich_v__fehler`; `signalform_typ` = 0 gelesen (nur Typ; „Name der Signalform“ im Protokoll nicht gefunden, daher aus dem Text gestrichen) | MP23 (Zeilen ca. 160 und 182–187); gleiche Meldung in weiteren Protokollen unter `durchgaenge/2026-11-23_*` |
| 3 | ADR-003: Alternativentabelle „wie Erkundung, am Montag direkt geprüft“ = zum Entscheidungszeitpunkt (26.10.) vorgesehen; 2.11. Verbindung scheitert an Registrierung (FL A5, LB 2026-11-02); 23.11. am Gerät bestätigt (B1) | ADR-003; LB 2026-11-23 B1 |
| 4 | Folie 12: Acquisition-Objekt einbinden, Pfad definieren, Scan starten, per while warten bis Scan fertig; „Dateiname“/„gestoppt“ gestrichen | `polytec2025com` Folie 12 (pdftotext) |
| 5 | Lauf 16:11: 0 PSV-Prozesse; Aussage „nur wenn Datei nicht in PSV offen“ als Dokumentationsaussage (Sharing Violation) | FL C7; ER 2026-11-02_161125; `polytecpfa` Opening_and_Closing_Files |
| 6 | 318 Zugriffe: „keiner verweigert“ (LB T1); keine Aussage über COM-Fehler; Protokoll der T1-Felder nicht geprüft | LB 2026-11-23 T1 |
| 7 | 3.12.: 4000 Hz, Von 0 / Bis 4000, Ablehnung vom 23.11. trat nicht mehr auf; Ursache offen | LB 2026-12-03 (Tabelle Ergebnisse, Zeile „4000 Hz“) |
| 8 | Golden File: Spalten Vib X/Y/Z, Ref2, H1 Vib X & Ref1, H1 Vib Z & Ref1 = 6 Signale; ADR-020/LB 2026-11-02 sprechen von acht Signalen, welche zwei fehlen, ist dort nicht benannt (nicht geraten; Meta-Satz in K2 aus dem Text entfernt). Ein Messpunkt (Label 132), nach Achsenkorrektur (ADR-020 „nach der Korrektur der Frequenzachse“) | `versuche/2026-11-02_prototyp/golden_punkt1_label132.csv` (Kopfzeile); ergebnisse_7b.md M1, M4, M12 |
| 9 | Tabelle Bewertung: „Cast vermutet“ | Deutung, Gerät ungeprüft |
| 10 | Whitelist, Thread (ADR-007/008), Verbindungslogik, T2-Befund in 4.1 gekürzt, Verweise auf `sec:ansteuerung-com`, `sec:ansteuerung-probe`, `sec:ansteuerung-warteschlange-ablauf`, `sec:ansteuerung-stand` (alle in 04_2 vorhanden). Folie-2-Satz bleibt in 4.1; in 04_2 (Z. 44) in K2 durch Verweis auf `sec:com-objektmodell` ersetzt. ADR-031 deckt nur Bandbreite/Von/Bis, im Text so eingeschränkt | 04_2 Z. 44, 85–87 |
| 11 | Autostart-Begründung: LocalServer32 kann PSV beim Anlegen starten; nicht die zwei Prozesse | ER 2026-11-02_161125 (P1-5) |
| 15 | Drei LocalServer32-Einträge: Psv.AcquisitionInstance, PSV.Application, Psv.PresentationInstance → PSV 10.4 `PSV.exe` | LB 2026-11-23 Vorgehen A0 |
| 16 | „verband sich die Software“ = Erkundungswerkzeug (LB 2026-11-23 Schritte 3–6, B1); Messkopf-Anschluss beim Start als [Deutung] | LB 2026-11-23 |
| – | Fünf frühere `\belegfehlt` zu fehlenden Gerätetests als „Offen“-Sätze umgeformt (Registrierungsdatum, Hinweis-Meldung, Desktop-Betrieb, Konstanten-Abgleich, `PolyWaveforms` per `Dispatch`) | LB 2026-11-09 (offener Punkt), LB 2026-11-02 Code-Paket, UE 2a |
| K2-N1 | Querverweise: 4.3 per `\ref{sec:datenuebernahme}`; Abschnitt „Fehler, Grenzen und Unsicherheiten“ (5.4) hat noch kein Label, bleibt `\xrefoffen`; Anhang nicht angelegt | `04_3_datenuebernahme.tex` Z. 24 |
| K2-N7 | Satz zur Sharing Violation geglättet; Inhalt unverändert | `polytecpfa` Opening_and_Closing_Files |

## Änderungen OPUS-D (2026-12-18)

Sprach- und Formkorrektur ohne neue Aussagen; Details in `analyse_opus/OPUS-D_befunde.md`. Inhaltlich: 4000-Hz-Ablehnung vom 23.11. in 4.1.4 ergänzt (Beleg wie Tabelle 4.1.4, ADR-031 Kontext); „relativ“ bei $H_1 \le 5{,}8\cdot10^{-8}$ (E7b M1); ADR beim ersten Auftreten erklärt (Vorlage `entscheidungen/_vorlage.md`); Desktop-Aussage als Dokumentationsaussage gekennzeichnet.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang E.1 bis E.5, F.1, F.2. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Bandbreitenbefund: Verweis auf 5.4.2; hier bleibt die Folgerung für die Schnittstelle (ADR-031 ohne allgemeine Rücklese-Pflicht).
- ADR-020: Gründe in 4.3.1, Vergleichswerte in 5.2.1, Achsenfehler in 5.4.1.
- T1 mit 318 Zugriffen in 5.3.3 und Anhang G.9.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Verhalten von ScanEx, Late Binding, fehlende Felder | polytecbem (gelesene Themen), Erkundungsprotokolle 2.11. und 23.11.; unverändert gegenüber der Tabelle oben, nur gekürzt |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Wortlaut zur COM-Registrierung: nach Neustart des Rechners (Laborbuch 23.11.2026).
