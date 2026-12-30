# Belegliste zu Abschnitt 4.2 „Ansteuerung und Warteschlange“ (Rohfassung, KI-Entwurf, Paket TH-4.2, Stand 2026-12-17, Hinweis zum Sperren-Umbau und A5-3 am 2026-12-21 ergänzt)

Text: `in_progress/thesis/04_2_ansteuerung_warteschlange.tex`. Pfade relativ zu `in_progress/`. LB = `laborbuch/`, ADR = `entscheidungen/`, NV = `anforderungen/nachverfolgung.md`, LH = `anforderungen/lastenheft.md`. Kennzeichen: [Sim] nur Simulator/COM-Fake, [Gerät] am Gerät bestätigt (Bewertung des Verfassers im Laborbuch), [Entwurf] ADR vom Verfasser noch nicht gesichtet, [Code] Aufzählung im Code gelesen (nichts ausgeführt).
Hinweis: Ein Laborbuch `2026-11-09_pruefdateien-warteschlange` gibt es nicht; vorhanden ist nur `versuche/2026-11-09_pruefdateien-warteschlange/versuchsplan.md`. Laut Laborbuch 2026-11-09 wurde dieser Versuch nicht durchgeführt (Messrechner nicht verfügbar); nicht verwendet.
Korrektur TH-4.2-K1 (2026-12-17): Betriebsarten, Fristen, Laser/Messpunkt, ScanEx, ADR-Kennzeichnung, B3/R-025, Tabelle Gerätestand überarbeitet; Code gelesen, nichts ausgeführt.
Nachführung DOK-A5-3 (2026-12-21): Der Sperren-Umbau (ADR-052: Git-Stand keine Bedingung mehr, Trockenlauf im Skript keine Pflicht, Direktstart in MESSEN) und A5-3 (ADR-051: Anregung im Messweg) überholen den Entwurfsstand ADR-042 bis ADR-044. Der Fließtext wurde im Paket TH-NACHZUG-1 (2026-12-22) an den Stand ADR-051 bis ADR-053 angepasst (siehe Abschnitt „Nachzug TH-NACHZUG-1“ am Ende). Nichts davon ist am Gerät bestätigt; die Reviews zu A5-3 sind abgeschlossen (Freigabe nach drei Korrekturrunden, Laborbuch 2026-12-21_a5-3-anregung-im-messweg).
Korrektur TH-4.2-K2 (2026-12-17, nach Re-Gutachten G2): Spiegel-Aussage im Trockenlauf als Annahme gekennzeichnet (Ladegruppen `richtlinie.py` 84–97); „Handbuch ohne Aussage“ auf die gelesenen Abschnitte begrenzt; N6/R-025 an LH und ADR-040 angeglichen; Prüfanleitung zehn Schritte; Kopfkommentar ADR-016 entfernt, ADR-031 ergänzt; ADR-Status „angenommen“ bei nicht gesichtetem Wortlaut im Kopfkommentar erläutert.

## 4.2.1 Anbindung und Betriebsarten

| Aussage | Beleg |
|---|---|
| COM-Schnittstelle der PSV; gemeinsame Geräteschnittstelle für COM-Adapter und Simulator | LH R-001, R-061; LB U1 (Schnittstelle `Messgeraet`); `polytec2025com` Folie 2 (Prüfstand volltext, Herstelleraussage: PSV per COM fernsteuerbar) |
| Ein COM-Geräte-Thread, Hänger nur per Wächter erkennbar | ADR-008; LB U2 „Probleme“ |
| Betriebsarten-Tabelle, Trockenlauf wirkt auf PSV-Einstellungen, S-Nummern | Code `geraet/com/richtlinie.py` (Kopf-Docstring: S1–S9, S11–S17, S18–S21, S10 nicht freigegeben; `pruefe_*`: `_schreiben` nutzt `schreiben_erlaubt`, `_messen` nutzt `messen_erlaubt`; `NIE_KATALOG` enthält `SetLaserOn`, `SetSelectedMeasPoints`), `geraet/com/adapter.py` (`ComBetriebsart`, `schreiben_erlaubt` = TROCKENLAUF oder MESSEN, `messen_erlaubt` = MESSEN), `anregung_zugriff.py` (Anregung braucht MESSEN) [Code, nicht ausgeführt]; Plan P2 Abschnitt 6 nur als ursprünglicher Entwurf; `\belegfehlt` zu S1–S9 aufgelöst. Ladegruppen (`LADEGRUPPEN`, Z. 84–97): Acquisition, Alignment, APS, 2D- und 3D-Abgleich; ohne Camera und ohne Windows. Ob das Laden den Scanspiegel bewegt, ist nicht belegt (Annahme im Text) |
| MESSEN je Sitzung, Trockenlauf vorausgesetzt, „Zurücksetzen“ | LB U2 Vorgehen 3; LB 2026-11-23 Test 3 [Gerät]; ADR-042 |
| 23.11.: 318 Zugriffe, T1 bestanden; T2 mit Befund (5600 Hz, 4000 Hz, 6250 Hz, „Bis“ bei 5 kHz); Pausenpunkt Test 1 (23.11.); SK17 Pausenpunkt per ENTER (3.12., LB 2026-12-03) | LB 2026-11-23_messrechner-com-trockenlauf [Gerät] |
| Bandbreite nur als PSV-Stufe, Von/Bis mit; 38 Stufen 100 Hz bis 100 kHz; 6250 Hz bestanden | ADR-031; LB 2026-12-03_messrechner-skript-bandbreite [Gerät]; NV R-011 |
| Abgleich lesen/prüfen (B1), Modi, Test 2, R-003c offen | ADR-030; LB 2026-11-09_betreuertermin-daniel (B1); LB 2026-11-23 Test 2 [Gerät]; LH R-003 |

## 4.2.2 Warteschlange und Messablauf

| Aussage | Beleg |
|---|---|
| Messung aus .set plus Parametern; Parameterkatalog (Bandbreite, Linien, Mittelung Anzahl/Typ) | LH R-011; LB U1 Ergebnis |
| Zustände Messung/Pausenpunkt | Code `domaene/eintraege.py` (`MessungZustand`, `PausenpunktZustand`) [Code] |
| Einfügen/Entfernen/Bearbeiten/Umsortieren, auch im Durchgang; atomares Beanspruchen, eingefrorene Kopie; Speichern/Laden | LH R-012 bis R-016, R-021; Docstring `ablauf/steuerung.py` [Code]; NV R-012 bis R-017, R-021 (getestet) |
| Pausenpunkt im zweiten Durchgang nicht spezifiziert | LB U1 „Offene Punkte“ |
| Neun Durchgangszustände, drei Ergebnisse | `ablauf/steuerung.py` `DurchgangZustand`, `DurchgangErgebnis` [Code]; Bedeutung der Zustände aus Namen und Docstring abgeleitet, nicht im Detail gelesen |
| Messablauf M1 bis M12, rel. Toleranz 1e-9, Takt 0,5 s | Plan P2 Abschnitt 3 (Tabelle M1–M12); ADR-039 (M6 Standard an) |
| Fristen 10 s, 5 s, 60 s, 600 s; Takt 0,5 s; rel. Toleranz 1e-9; Wiederholgrenze 2; Pflicht-Zeitlimit; Achstoleranz 1e-6 | Code `konfig.py:139–142`, `ablauf/steuerung.py:305`, `domaene/parameter.py:25`, `ablauf/freigabe.py:32`, `skript.py` (Pflicht-Zeitlimit), `ablauf/achsenabgleich.py:29` (Werte laut Paketauftrag und Stichprobe am Code geprüft); `\belegfehlt` entfernt |
| GERAET_UNKLAR bei langer Aufrufdauer, Sonderfall Scanstart | LB U2 Nachtrag K-U2b |
| Messprotokoll, Schema 2/3/4, Fehlerentscheidung im Ereignisprotokoll | LH R-020, R-023; ADR-032, ADR-036; Docstring `steuerung.py` [Code]; LB U2 |
| Einstellungskatalog statt Editor; 78 Einträge, 9 Reiter; .set optional; nur Fake/Simulator | ADR-034, ADR-036; NV R-090, R-091 [Sim] |

## 4.2.3 Fehlerstrategie und Benachrichtigung

| Aussage | Beleg |
|---|---|
| Kästchen „bei Fehler überspringen“, Verhalten ohne/mit Haken | LH R-019; LB 2026-12-10_A4-fehler-ueberspringen [Sim] |
| Überspringbar: vorpruefung, geraet, zeitlimit, keine_datei; immer anhalten: geraet_unklar, Gerätehänger, geraet_nicht_bereit, verweigert, abweichung, abgleich; Abbruchverhalten unverändert | LB A4 Vorgehen 2, Ergebnis; Code `ablauf/fehlerstrategie.py` `FehlerArt` (Namen) [Code]; Hinweis: „Antwort O1 = N6“ stammt vom Verfasser |
| Offene Fragen (halb geladener Zustand, Vorschlag KONVENTIONEN) | LB A4 „Offene Punkte“ |
| Benachrichtigung: Auslöser, Ereignis, Worker je Kanal, Frist 30 s (unbelegt, 1 bis 300 s), Adressbuch lokal, „an Outlook übergeben“, Probe stumm, Webex zurückgestellt, Outlook am Gerät unbestätigt | ADR-040; LB 2026-12-11_A6-1-benachrichtigung; LB 2026-11-09_betreuertermin-daniel (B3); LH R-025 (N6): „E-Mail … über ein eigenes Mail-Konto des Messrechners, zusätzlich Webex, wenn möglich“; Webex-Zugang O10; Outlook als Umsetzung nur ADR-040 („läuft über das auf dem Messrechner angemeldete Outlook“), dort als Entwurfsentscheidung gewertet, nicht als N6-Vorgabe |

## 4.2.4 Skript-Schnittstelle (R-080)

| Aussage | Beleg |
|---|---|
| Hülle über `Sitzung`, Alternativen, Gleichheitstest, Quelle/Skript im Protokoll, `s.sitzung` nicht unterstützt | ADR-032 |
| Betriebssperre (Dateisperre, pro Benutzer, nur echte PSV, fail-closed, gezieltes Aufheben) | ADR-033 |
| 03.12.: Sperre in beide Richtungen, Trockenlauf aus Skript (Schema 3), Pausenpunkt, Abbruch nach Fehler, verwaiste Sperre, `MessenGesperrt`; Befunde (Verbinden nach Skript, Dezimalpunkt) | LB 2026-12-03_messrechner-skript-bandbreite [Gerät]; NV R-080 |

## 4.2.5 Achsenabgleich (R-024) [Entwurf ADR-049, ADR-050]

| Aussage | Beleg |
|---|---|
| Ablauf, Vergleichsgrößen, Toleranz 1e-6, drei Ergebnisse, nicht blockierend, Simulator immer „nicht prüfbar“, Protokollfeld, Kopf 0,3 ms / Datei 0,18 s | `software/docs/achsenabgleich.md`; LB 2026-12-17_a8-r024-achsenabgleich; ADR-050 |
| Soll nicht aus `SampleResolution` (Einheit unbestätigt) | ADR-050 |
| Toleranz Größenordnung der Achsenprüfung P-06; Annahme ohne Messung | ADR-050 Begründung |
| „Nicht prüfbar“ ohne Präfix „Warnung“ | LB A8 Vorgehen 4 (Nutzerentscheidung) |
| Injektion des Lesers, zwei erlaubte Importe, verworfene Alternativen, Planabweichung „ohne Leser kein Abgleich“ | ADR-049; `achsenabgleich.md` „Bewusste Planabweichung“ |
| Beispieldatei 1600 Linien, Δf 0,625 Hz; 12 Mutationen; Fake-Leser-Tests | LB A8 Ergebnis/Verifikation (laut Umsetzungsbericht) |
| Am Gerät nichts bestätigt; offene Punkte | LB A8; NV R-024 |
| Bezug zu 4.4 (frühere Fehldeutung der Achse) | `\ref{sec:ausw-konventionen}` in `04_4_auswertung_darstellung.tex` |

## 4.2.6 Probe-Anregung (R-092)

| Aussage | Beleg |
|---|---|
| Funktion R-092, erste schreibende Generatoransteuerung, O16 offen | LH R-092; ADR-035 Kontext |
| Fenster, Phasen AUS bis FEHLER, Vorbedingungen, Amplitude nicht nachstellbar in AUSGABE | ADR-035 Entscheidung 1, 2; Code `ablauf/anregung.py` `AnregungsZustand` (Namen) [Code] |
| Grenze ohne Standardwert, Amplitude + |Offset| am Istwert | ADR-035 Entscheidung 3; ADR-037 |
| Phasenwechsel vor `GeneratorsOn=True`, Alternativen A/B/C, Review-Befund, „unbekannt = an“ | ADR-037 |
| Stoppweg, Alarm, Betriebssperre, `git_dirty` (zum Zeitpunkt von ADR-035; `git_dirty` ist seit ADR-052 keine Bedingung mehr, der Probelauf prüft sieben statt acht Bedingungen) | ADR-035 Entscheidung 4 bis 7; ADR-052 |
| Software setzt Laser und Messpunkt nicht (verweigert); Laserprüfung nur als injizierter Haken, ohne ihn gesperrt (Stand 2026-12-21: Entscheidung, dass die Laserprüfung entfällt, noch nicht im Code umgesetzt; die Probe bleibt im Code gesperrt) | Code `geraet/com/richtlinie.py` NIE_KATALOG (`SetLaserOn`, `SetSelectedMeasPoints`), `ablauf/probe.py` Kopf-Docstring [Code]; ADR-035 E6 nur als Plan (Korrektur TH-4.2-K1, Befund 1) |
| S18 bis S21 | LB 2026-12-11_R092-M8 Ziel (mit Korrekturvermerk: S21 nur lesend) |
| `probe_moeglich` sieben Bedingungen (früher acht mit Git-Stand; Nachzug 2026-12-22) | Code `ablauf/probe.py` `probe_moeglich` (sieben Gründe); Sperren-Inventar S-43; ADR-052; früher LB 2026-12-10_R092-M9 |
| M8-Review: 1 BLOCKER, 2 MAJOR behoben; 14 von 14 Mutationen; M9-Mutation `_aufraeumen` unerkannt | LB M8, LB M9 (laut Umsetzungsbericht) |
| Nur Simulator/COM-Fake; Probe im Code gesperrt (Grenze ohne Wert, Laserprüfung nicht eingebunden); Entscheidungen S-40/S-41 vom 2026-12-21 (Pflichtwert bis 10 V, Laserprüfung entfällt) nicht umgesetzt; feste Obergrenze 10 V an allen Stellen | NV R-092; LH R-092; ADR-037 Konsequenzen; ADR-051 Entscheidung „Obergrenze“; `planung/2026-12-21_sperren_entscheidungen.md` (S-40, S-41); `planung/2026-12-21_sperren_inventar.md` Z. 104–105 |

## 4.2.7 Skript-Messung ohne Person (R-081) [Entwurf ADR-042 bis ADR-044]

| Aussage | Beleg |
|---|---|
| Rahmen N6 (je Warteschlange, erste Messung Trockenlauf, 2 Wiederholungen, änderbar, `git_dirty`, jeder darf); Stand nach Umbau: Trockenlauf und `git_dirty` sind im Skript keine Bedingung mehr (ADR-052), auch in der Oberfläche ist der Trockenlauf seit 2026-12-21/22 keine Voraussetzung mehr (GUI-TL-1) | LH R-081; ADR-042 Kontext; ADR-052 |
| Vier Varianten SK-3, Wahl V1 plus Teile V3, V2/V4 verworfen | ADR-042 |
| Freigabe-Objekt (nur True, 500 Zeichen, ein Durchgang, erlischt) | ADR-042 Entscheidung |
| Bedingungen, zweimal geprüft; je Messung Zieldatei, Zeitlimit, Generatorprüfung; Stand nach Umbau: neun Grundbedingungen (vorher zwölf) plus `anregung_gedeckt` (zehn Einträge in `ablauf/freigabe.py`) | ADR-042 Entscheidung; ADR-052; Code `ablauf/freigabe.py` `pruefe_freigabe` [Code] |
| Anregung im Messweg: erklärte Anregung in `SkriptFreigabe` mit Pflichtgrenze (höchstens 10 V), Rücklesen vor dem Scan, Nachlauf auf jedem Austrittspfad; nur Simulator und COM-Fake, Reviews abgeschlossen (Freigabe nach drei Korrekturrunden) | ADR-051; `planung/2026-12-21_skript_funktionsliste.md` Abschnitt 6 [Code] |
| Generatorprüfung vor jedem Scan, Count = 0 verweigert (am Code nicht nachgeprüft) | ADR-044; LB A5 „Ergebnis“ |
| Scan über die Oberfläche startet bei aktivem Funktionsgenerator die Signalausgabe | `polytec2022psvsoftware` S. 8-3 (Abschn. 8.3 Schritt 6; Prüfstand volltext teilweise, DE/EN übereinstimmend); **Übertragung auf COM `ScanEx` nicht belegt** (in den gelesenen Abschnitten des Handbuchs keine Aussage zu COM-Aufrufen; Volltext nur teilweise), im Text als konservative Annahme und `\belegfehlt` |
| Wiederholungen max. 2, nur geraet/zeitlimit/keine_datei, Sicherheitsarten nie, Standardpolitik ABBRECHEN, Aufräumen; UEBERSPRINGEN/ANHALTEN wartet (Nutzer 2026-12-17 so belassen) | ADR-043; LB A5 Vorgehen 4 |
| Grenzen: Versehen statt Absicht, Wiederholzähler-Lücke, Git-Stand unbekannt (Stand nach Umbau: Git-Stand sperrt nicht, nur Hinweis im Protokoll) | ADR-042 Konsequenzen; LB A5 „Ergebnis“ |
| Installationsart offen (seit ADR-052 für die Freischaltung ohne Bedeutung); am 3.12. Wheel 0.3.0, `git_hash` 01a0ef9e, `git_dirty` False; aktueller Messrechner offen | LB A5 „Offene Punkte“; LB 2026-12-03_messrechner-skript-bandbreite (N1–N7) |
| Commits 25f8e34, eee52ca; Prüfanleitung 10 Schritte (Tabelle, `software/docs/pruefanleitung_skript_messen.md` Z. 54–64 mit den Schritten 5a, 5b, dazu der Abschnitt „Anregung im Messweg“; Stand der Anleitung nach Umbau) nicht ausgeführt; C7 offen; zwei Opus-Reviews ohne Blocker/Major | LB A5; `software/docs/pruefanleitung_skript_messen.md`; NV R-081 |
| Planfreigabe nicht gesondert protokolliert | ADR-042 Kopf |

## 4.2.8 Gerätestand

Tabelle im Text aus NV (R-001, R-003/R-003a/b, R-010 bis R-025, R-080, R-081, R-090 bis R-092), Stand 2026-12-17. Zusammenfassung „teilweise“ für R-001/R-010/R-011/R-080 nach den dortigen Vermerken.

## Nicht verwendet / nicht belegt

- Anzahl bestandener Tests (z. B. 5082, 900): als gemeldete, nicht bestätigte Zahlen nicht in den Text übernommen.
- Das Lastenheft-Feld „Stand“ der Zeilen R-001 bis R-024 steht noch auf „offen“; maßgeblich ist die Nachverfolgung (aktueller).

- ADR-042 bis ADR-044, ADR-049, ADR-050: im Text einheitlich als Entwurf (Wortlaut nicht gesichtet; Entscheidungen vom Verfasser getroffen) gekennzeichnet.
- R-080 „Messen gesperrt“ ist durch R-081 überholt; Tabellenzeile angepasst (Messen nur mit Freigabe-Objekt, am Gerät nicht erprobt).

## Änderungen OPUS-D (2026-12-18)

Präsens, Kürzel aus dem Fließtext in `% Beleg:`-Kommentare verschoben (Plan P2, LB U1/U2/2026-12-03, PL-090, SK-3, C7, B1/B3, N6, O1, Pakete A8, M8–M10). Aufrufgrenze: Entscheidung vom 2026-10-27 (LB U2, Nachtrag K-U2b). Reviews A5: „ohne BLOCKER/MAJOR“ nur für A5-R2 (LB 2026-12-17). Modi „warnen“/„verweigern“ (LB 2026-11-23 Test 2). Hinweis der Oberfläche zum Trockenlauf: `gui/anzeige.py` (Betriebsart TROCKENLAUF). Details in `analyse_opus/OPUS-D_befunde.md`.
## Nachzug TH-NACHZUG-1 (2026-12-22): Stand ADR-051 bis ADR-053, Commit 7ad8d28

| Aussage im Text | Beleg |
|---|---|
| Trockenlauf vorab keine Pflicht mehr in Skript und Oberfläche, bleibt freiwillig (Abschnitt Betriebsarten, Rahmen R-081, Stand) | ADR-052 Entscheidung S-06 (Skript und Oberfläche); `planung/2026-12-21_sperren_entscheidungen.md` S-06 |
| Git-Stand sperrt weder Skript noch Probe noch Oberfläche, nur Hinweis im Protokoll (Probe-Abschnitt, Bedingungen, Grenzen, 3.5) | ADR-052 Entscheidung S-04; Sperren-Inventar Z. 94, 100, 117 |
| Zehn Freischaltbedingungen im Skriptweg: Freigabe vorhanden, erste Messung unverändert, Verbindung, Gerät gestoppt, Suppress, Messdaten-Ordner, Betriebssperre, keine Probe, kein Durchgang, `anregung_gedeckt` | `software/docs/skript.md` Abschnitt 13 Schritt 4; Sperren-Inventar S-03 |
| Direktstart in `MESSEN` nur mit `psv=True`, an Skriptbetrieb gebunden, Bedingungen nur beim Start geprüft | ADR-052 Entscheidung S-06; `skript.md` Abschnitt 13 Schritt 3 |
| Anregung im Messweg: `anregung_erlaubt`, Pflichtgrenze ohne Standardwert, höchstens 10 V (fest); `generator.*` je Messung; Grenze Amplitude + Betrag Offset auch am Istwert; Ablauf Load, Fenster, Schreiben von Active/Amplitude/Offset, Rücklesen, `ScanEx`; kein `GeneratorsOn`/`Start(Continuous)`; Nachlauf auf jedem Austrittspfad, sonst `GERAET_UNKLAR` und Alarm; `Active` bleibt `True` | ADR-051 Entscheidung; `skript.md` Abschnitt „Anregung im Messweg“ |
| `ScanEx` startet aktiven Generator und schaltet ihn am Scanende ab: Annahme, am Gerät ungeprüft | ADR-051 Kontext und Konsequenzen; `skript.md` (Annahme [HB] 8-3) |
| Reviews zu A5-3 enden nach drei Korrekturrunden mit Freigabe | LB 2026-12-21_a5-3-anregung-im-messweg „Vorgehen“ |
| `lade_set_datei`: lädt `.set` über das Gerät, liefert per COM gelesene Parameter als Ergebnis (Aufruf gibt nichts selbst aus; `print(r.text())` zeigt sie); Wechsel nur bei bekanntem Zustand „gestoppt“, ohne Durchgang und ohne Probe, sonst Verweigerung; ersetzt Messpunkte und 3D-Abgleich in PSV; aus `NUR_LESEN` Wechsel nach `TROCKENLAUF`, Sitzung bleibt dort; Schreibsperre von `NUR_LESEN` entfällt für die Sitzung; Simulator/Attrappen, am Gerät nicht bestätigt; R-080 | ADR-053; `skript.md` Abschnitt 9b; NV R-080 (Nachtrag 2026-12-21/22) |
| Commits 719bbe2 (Sperren-Umbau, Zwischenstand), 7ad8d28 (A5-3, Trockenlauf-Pflicht in der Oberfläche, `lade_set_datei`) | `git log` |
| Tabelle Gerätestand: Stand 22.12.2026; Zeilen R-080, R-081, R-092 | NV R-080, R-081, R-092 (Nachträge 2026-12-21/22) |
| Installationsart: `\todo` entfernt, weil für die Freischaltung ohne Bedeutung | Sperren-Inventar Z. 100 |
| Nicht geändert: Zusammenfassung „5082 Tests“ (06_schluss, Stand 17.12.); der Text in 4.2 nennt keine Testläufe nach A5-3; Abschnitt 5.1 nennt sie (5232 bestanden, 1 übersprungen, 93,26 % vor NACHB-1; 22.12. Abschnitte, 93 %, vier Darstellungstests rot) | LB 2026-12-21_a5-3 „Verifikation“; TODO.md |


## Nachtrag TH-KORR-1 (M4, 2026-12-22)
- 10 V = Grenze der PSV-Software: Auskunft des Verfassers vom 2026-12-22 („Bei der Software liegt diese bei 10 V und somit für uns auch“; ohne Angabe, woher er sie kennt); ADR-051 nennt sie „Hardwaregrenze der PSV-Software“; Handbuchstelle offen, im Text `\belegfehlt`.
- Messweg freigebbar, Probe gesperrt: Entscheidung des Verfassers; ADR-051, `planung/2026-12-21_sperren_entscheidungen.md` S-41 (Laserprüfung entfällt) und S-42 (Anregung im Messweg). Gegenseite (Fehler erst im Scan, O16 unbeantwortet) offen genannt. Keine Aussage zu Aufsicht oder Personen am Gerät.

## Nachtrag TH-KORR-2 (2026-12-22)
- Messweg/Probe: Unterschied ist der Umsetzungsstand, keine eigene Entscheidung. Messweg nutzbar mit Freigabe und Pflichtgrenze (ADR-051); für die Probe gilt nach S-40/S-41 dieselbe Regel (Pflichtgrenze bis 10 V, Laserprüfung entfällt), nicht umgesetzt (`planung/2026-12-21_sperren_entscheidungen.md`, Sperren-Inventar). O16 = Amplitudengrenzen (Lastenheft O16); Laserregeln sind davon getrennt.
- Zusage „Der Verfasser holt diese Antworten vor der ersten Messung mit Anregung ein“: Nutzerbestätigung 2026-12-22 (Orchestrator-Nachricht zu TH-KORR-2); einmal in 4.2, Absatz „Anregung im Messweg“.
- Verzicht auf Vorprüfung (Git-Sperre, Pflicht-Trockenlauf): ADR-052 Begründung („schnelle, direkte Messbarkeit höher als die zusätzliche Vorprüfung“) und Konsequenzen („keine erzwungene Vorprüfung“); „Fehler zeigen sich erst im Scan“ nach Gutachterhinweis.
- Generatorwarnung Oberfläche: ADR-052 hält Dialog und Warnung fest; Entscheidung S-33 („Bisherige Warnung bleibt“) und Lücke S-49 im Sperren-Inventar; „unbekannt“ mit roter Warnzeile ohne Trockenlauf nach ADR-052.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang E.6 bis E.11, F.2, G.4 bis G.6, I.3. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Absatz „Stand am Gerät“ (4.2.1) und 4.2.8: Vollfassung in 5.3.5 (`sec:erprobung-geraetestand`), Einzelstände in `tab:ansteuerung-stand` (Anhang G.6).
- Regel zur Bandbreite (ADR-031) bleibt hier vollständig, der Befund steht in 5.4.2.
- Einzelheiten vom 3.12. (`schema_version` 3, `quelle` `skript`, verwaiste Sperre nach hartem Beenden) in `tab:erprobung-03-12` (Anhang G.9).
- 4.2.6: die sieben Bedingungen von `probe_moeglich` aus 4.5.4 übernommen. 4.2.7: nur im Simulator geprüfte Punkte und Hinweis zum unbekannten Softwarestand aus 3.5.5 übernommen.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Scanende erst nach nachgewiesenem Anlauf; 10 s Frist, 2 s Beruhigung, beides Annahme | ADR-060; software/src/ldv_automation/ablauf/scan_anlauf.py, konfig.py |
| Grenze 10 V bzw. 3 V des Generators | polytec2022psvhandbuch S. 7-32, Gl. 7.8 und 7.9 |
| Signalausgabe beginnt mit dem Scan bei aktivem Generator | polytec2022psvsoftware S. 8-3; für ScanEx nur Annahme (polytecbem, Thema ScanEx nennt es nicht) |
| Pflichtgrenze je Start, keine Laserprüfung, fünf Bedingungen | ADR-059; ablauf/probe.py; docs/skript.md Abschnitt 10 |
| Abbildung Messablauf | abbildungen/ablauf.py, ablauf_manifest.json |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Bestätigungswort MESSEN gilt nur im Startdialog der Oberfläche (gui/dialoge.py, BESTAETIGUNGSWORT). 4.2.8 (Stand) entfernt, Stand steht in 5.1.6 und Anhang G.

## FINAL-TH-6 (2026-12-30)

Generatorprüfung in der Oberfläche: ADR-061; ablauf/steuerung.py (_uebernimm_set_anregung, _pruefe_generator_vor_scan, _beende_messanregung), fehlerstrategie.py (IMMER_ANHALTEN enthält VERWEIGERT). Der Nachlauf läuft nur bei Messungen mit aktivem Generator.
