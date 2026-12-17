# Gesamtplan Software bis zur Fertigstellung (Entwurf, Stand 2026-12-10)

Entwurf des Orchestrators zur Freigabe durch Jakob. Quellen: `TODO.md` (3, 3a, 3b),
`in_progress/anforderungen/nachverfolgung.md`, Plan PL-090 und PL-090b. Nichts hier ist
umgesetzt, solange es nicht in der Spalte „Stand“ so steht. Aufwandsangaben: nur wo
bereits in PL-090 geschätzt (unverifiziert), sonst „offen“. Der Abgabetermin ist
nicht bekannt und laut Nutzer (2026-12-10) vorerst irrelevant; der Plan enthält deshalb keine
Kalenderdaten und keinen Thesis-Zeitplan, nur den praktischen Teil (Software).

Modellregeln (KONVENTIONEN, Sitzung 2026-12-04): haiku Dokumentation, sonnet Umsetzung
und Reviews, opus nur Review sicherheitskritischer Pakete (M8, M9, R-081). Re-Review nur
nach BLOCKER/MAJOR. Voller Testlauf nur vor dem Commit.

## 1 Ausgangslage

| Bereich | Stand |
|---|---|
| R-090 Einstellungen | M0–M6, M4b committet (nur Simulator/COM-Fake); M7 am Gerät offen |
| R-091 ohne .set | M5 committet |
| R-092 Probe-Anregung | M8 committet (6e39cc9, Opus-Review mit Korrekturen, Re-Reviews FREIGABE); M9 committet (07073de, 2026-12-10); M10 committet (c06fbfc, 2026-12-10; Anregungsleiste, nur Simulator); Start bleibt gesperrt bis O16 und Laserregeln; M11 offen |
| R-080 Skript | am Gerät bestätigt (03.12.) |
| Auswertung Stufe 1/2, Auswerten-Oberfläche, Animation | umgesetzt, teils am Gerät bestätigt |
| Offen laut Matrix (ohne Umsetzung, Stand 2026-12-17) | Muss: R-081 (R-024 im Simulator umgesetzt, A8, 8497183, am Gerät offen). Kann: R-056, R-057 (Rechenkern erledigt, f97e147; Leser, GUI, Gegenprobe offen), R-072 (eingeschränkt), R-074, R-077. R-070 Kern und GUI (G1) umgesetzt, am Gerät offen. Umgesetzt, am Gerät offen: R-002, R-019, R-025, R-026, R-075, R-076 (siehe Matrix) |

## 2 Pakete

Phase A: Messsoftware, in der Cloud möglich

| Paket | Ergebnis | Agent | Modell | Abhängigkeit | Verifikation |
|---|---|---|---|---|---|
| A0 K-M8 abschließen (erledigt 2026-12-11, 6e39cc9) | BLOCKER/MAJOR/MINOR aus Opus-Review behoben, Commit M8 | software-engineer, reviewer | sonnet, opus (Re-Review) | läuft | Standard- und GUI-Lauf, Mutationsproben |
| A1 M9 Probe-Anregung Logik + Skript (erledigt 2026-12-10, 07073de) | `probe_start`/`probe_stopp`, `probe_moeglich()`, Punktauswahl; Laser gesperrt ohne Regeln; Schema-4-Bump mit Feld `anregung` (ADR-036) | software-engineer, reviewer | sonnet, opus (Review) | A0 | Simulator inkl. Fehlerpfade; Anregung bleibt gesperrt ohne O16 |
| A2 M10 UI Probe-Button (erledigt 2026-12-10, c06fbfc; am Gerät nicht bestätigt) | UI-18–UI-30 aus dem freigegebenen Brief, Einbau in `EinstellungenSeite.unten` | software-engineer, ui-designer | sonnet | A1 | GUI-Tests offscreen, Design-Abnahme |
| A3 Integrationspaket (erledigt 2026-12-10, 2f53f4c; Fix F1 Geräte-Stand nach .set; Review FREIGABE nach K-A3; am Gerät nicht bestätigt) | Fassade, Sperren, Protokoll, M5/M6/M9/M10 zusammen | software-engineer, reviewer | sonnet | A2 | Standard- und GUI-Lauf |
| A4 R-019 Fehlerverhalten (erledigt 2026-12-10, 37ad53c; Review FREIGABE MIT AUFLAGEN; am Gerät nicht bestätigt) | Kästchen „bei Fehler überspringen“ umgesetzt (O1 beantwortet); Benachrichtigung R-025 folgt in A6 | software-engineer | sonnet | – | Simulator |
| A5 R-081 Skript-Messung ohne Person (A5-1 erledigt 2026-12-17, 25f8e34; A5-2 erledigt 2026-12-17, eee52ca; Opus-Review A5-1 und Gesamtreview A5 jeweils FREIGABE MIT AUFLAGEN, keine BLOCKER/MAJOR; Korrekturpaket A5-K1 nach Nutzerfreigabe; A5-3 Anregung aus dem Skript zurückgestellt bis O16 und Laserregeln; am Gerät nicht bestätigt, C7 offen) | Umsetzung nach SK-3 und den Entscheidungen vom 03.12.; Freigabe-Objekt, Generatorprüfung fail-closed, Wiederholgrenze, Skriptfassade mit Pflicht-Zeitlimit, Prüfanleitung `software/docs/pruefanleitung_skript_messen.md` | software-engineer, reviewer | sonnet, opus (Review) | A1, O16 für Generator | Simulator (5012 bestanden, GUI 900 bestanden, laut Umsetzungsbericht); nie ohne Entscheidung des Nutzers am Gerät; Installationsart Messrechner (Wheel oder Git) vor Prüfschritt 3 klären |
| A8 R-024 Abgleich der Frequenzachse nach jedem Scan (erledigt 2026-12-17, 8497183; Umsetzung A8-1 mit Korrektur A8-K1; Review A8-R FREIGABE MIT AUFLAGEN, keine BLOCKER/MAJOR, Restbefunde M1, M3, N1, N2 umgesetzt; informativ und fail-soft; am Gerät nicht bestätigt) | Vergleich Linienzahl (exakt) und Δf (relativ, `achse_rtol` 1e-6, konfigurierbar); Δf-Soll aus Bandbreite/Linien (ADR-050); Importerlaubnis `zusammenbau` für `auswertung.svd_lesen` und `ablauf.achsenabgleich` (ADR-049); Meldung über Ereignisprotokoll, GUI-Protokollzone und Messprotokoll (Feld `achsenabgleich`, Schema 4) | software-engineer, reviewer | sonnet 5.5 (Plan, Umsetzung, Review, Korrektur), haiku 5.5 (Doku) | R-023 (Protokollfeld `frequenzachse`) | Simulator und Fake-Leser (Standardlauf 5082 bestanden, 1 übersprungen; GUI 900 bestanden; laut Umsetzungsbericht); Prüfanleitung `software/docs/achsenabgleich.md` am Gerät offen; COM-Einheit `SampleResolution` offen |
| A6 R-025 Benachrichtigung, R-026 (A6-1 erledigt 2026-12-11, f4cff98, ADR-040; A6-2 erledigt 2026-12-11, e988006, laut Umsetzungsbericht getestet; C8 am Messrechner offen; am Gerät nicht bestätigt) | E-Mail ist Pflicht (über das auf dem Messrechner angemeldete Outlook), Webex nur wenn möglich (W2 wird abgeklärt, Webex-Teil bis dahin zurückgestellt); nach **jeder** Messung eine Nachricht; Fehlerfälle (Fehler wartet auf Entscheidung, PSV reagiert nicht mehr) lösen ebenfalls aus; beide Kanäle immer parallel (kein Fallback nötig); Empfänger per Skript und Oberfläche wählbar; Messungsname, Ereignis, Uhrzeit dürfen über externe Dienste gehen. Zustellfehler halten die Messung nie an (Annahme, vom Nutzer nicht widersprochen). R-026 (Dateiname) in B3c | software-engineer, reviewer | sonnet | Outlook-Zugriff am Messrechner (Gerätetest C8), W2 für Webex | Mail-Attrappe in der Cloud; Versand am Gerät nur mit Jakob |
| A7 Kleine Befunde 3a (erledigt 2026-12-10, ce203a5, Review FREIGABE MIT AUFLAGEN; Rest: Animation und Plausibilitätsprüfung 6,3 s offen; Nachweis-.set nach ADR-039 am Gerät unbestätigt) | Abgleich-Meldungen, Animation, Versionszähler, Nachweis-.set, matplotlibrc-Härtung, Status-Regel | software-engineer, ui-designer | sonnet | – | Standardlauf (4410 Tests, Coverage 95,45 %); GUI offscreen 770 |

Phase B: Auswertung (parallel zu A möglich, getrennte Schreibbereiche)

| Paket | Ergebnis | Agent | Modell | Abhängigkeit | Verifikation |
|---|---|---|---|---|---|
| B0 Lastenheft-Auftrag (erledigt 2026-12-16: O17 → R-078 (Kann), V-C → R-079, V-E → R-082, V-G → R-083 (Kann), V-I nur Ausblick; Status und Präzisierungen R-056/R-057/R-070/R-075/R-076/R-092 nachgezogen) | O17, R-058 präzisiert, Auswertungs-Vorschläge V-C/V-E/V-G/V-I entschieden | `/anforderungs-analyst`, Jakob | – | Jakobs Entscheidungen | Lastenheft |
| B1 R-075 Kennwerttabelle, R-076 MAC (Funktion erledigt, afea7f2; GUI-Anbindung erledigt 2026-12-16, 8fddd61: Ansicht 6 „Vergleich“ mit Hintergrundjob, Design-Brief B1, ADR-041; offen: FG-03-Nachtrag N5, Kopf FG-05, Volltexte; Sichtprüfung 125 % und Test mit zwei echten Messungen am Messrechner offen) | Fachgrundlage, Umsetzung, Fachabnahme (Ablauf E) | strukturdynamik-experte, software-engineer, reviewer | sonnet (opus nur bei Eskalation) | B0 | analytische Referenzfälle als Tests |
| B2 R-070 lokales Koordinatensystem (Kern erledigt 2026-12-16, 411e5fe: K1 bis K3, FG-06 freigegeben, Review FREIGABE MIT AUFLAGEN, Fachabnahme erfüllt, Korrektur K-B2; G1 GUI umgesetzt (Commit c7adfd0, nach freigegebenem Brief; Design-Abnahme mit Auflagen, Review FREIGABE MIT AUFLAGEN, Korrektur K-G1 entschieden und umgesetzt; Laborbuch 2026-12-16_b2-g1-gui-lokales-ks); B2 erledigt; offen: Sichtprüfung am Gerät (M12 x/y, Normalen an Randpunkten, Ansichten 1, 2, 4, 6 bei 125 %), keine PSV-Referenz, RA-1, ADR-Kandidaten; Laborbuch 2026-12-16_b2-lokales-ks-kern) | wie B1; O11 beantwortet (N6): Normale aus der PSV-Geometrie am gewählten Messpunkt | wie B1 | sonnet | B1 | Referenzfälle laut Plan B2, Abschnitt 5 |
| B3a R-002 PSV-Prozesse (erledigt 2026-12-16, 17a1dbb; Laborbuch 2026-12-16_b3a-psv-prozesse; Warnung nur, Start bleibt möglich; Hinweis bei 0 Prozessen als Zusatz; am Gerät nicht bestätigt: Prozessname und `tasklist` am Messrechner) | Warnung bei mehr als einem PSV-Prozess vor dem Start, PIDs im Messprotokoll (Soll) | software-engineer, reviewer | sonnet | – | Test mit Prozess-Attrappe; PSV-Verhalten am Gerät offen |
| B3b R-024 Frequenzachse prüfen | Linienzahl und Δf der Datei gegen die Einstellung, Warnung im Protokoll (Muss); O7 geschlossen (N6, keine Abweichung beobachtet) | software-engineer | sonnet | – | Simulator, Beispieldatei |
| B3c R-026 Dateiname (erledigt 2026-12-11, a8954db; Laborbuch 2026-12-11_b3c-dateiname; Sichtprüfung Feld bei 125 % offen, am Gerät nicht bestätigt) | frei wählbar, Standard `JJJJ-MM-TT_Messergebnis` (Endung `.svd`), bei Kollision `_2`, `_3`, nie überschreiben (Soll); kein Präfix `NN_` | software-engineer, reviewer, ui-designer | sonnet (Umsetzung, Review, Design-Abnahme), haiku (Doku) | – | Simulator |
| B3d R-056/R-057 Kann-Auswertungen (Rechenkern erledigt 2026-12-16, f97e147 inkl. K-B3d; Leser, GUI und Gegenprobe offen; Fachgrundlage FG-07 vom Nutzer freigegeben 2026-12-16: nur berichten, Massenband als Pflichtangabe, m_w als eine Zahl in kg, Flachheit und Phase nur ausgeben; Leser für Zeitdaten-.svd erst nach Klärung, ob die Datei Zeitdaten enthält, und Recherche R2) | Spektren/H1 aus Zeitdaten, Masse aus Massenlinie gegen gewogene Masse; O8 geschlossen (N6, nicht relevant); nächstes Software-Paket: Rechenkern | strukturdynamik-experte, software-engineer | sonnet | Prüflingsmasse (R-057) | Referenzfälle aus FG-07; zurückgestellt bis Muss-Punkte fertig |
| B3e R-072/R-077/R-003c | R-072 eingeschränkt (N6), R-077 Kann, R-003c zurückgestellt (F1) | – | – | – | nicht eingeplant, nur bei freier Kapazität |
| B4 R-074 Jupyter-Bericht (Kann) | Bericht aus Messdaten, Inhalte offen (O14) | software-engineer | sonnet | B1–B3 | Beispieldatei |

Phase C: Gerät (nur mit Jakob, nie als bestanden melden)

| Paket | Inhalt | Bezug |
|---|---|---|
| C1 | M0-Lesecheck (`pruefanleitung_einstellungen_lesen.md`) → ADR-038 Vibrometerweg | R-090 |
| C2 | FL1–FL4 Skript-Race (`pruefanleitung_skript_flaky.md`) | K-FLAKY |
| C3 | M4b-Punkte 3.1–3.5 (`Settings.Save`, Lesen/Laden bei offenem Dialog, Save-Dauer) | R-090/R-091 |
| C4 | M7 Schreiben am Messrechner (Prüfanleitung erstellt der software-engineer vorab) | R-090 |
| C5 | Sichtprüfung Einstellungsseite, Systemschrift 125 % | UI-1–UI-17 |
| C6 | M11 Probe-Anregung am Gerät: erst nach O16 und Laserregeln; kleinste Amplitude, Shaker getrennt | R-092 |
| C7 | echte Messungen T4–T6 u. a. laut `naechster-termin_messrechner/` | R-010, R-081 |
| C8 | Outlook-Versand vom Messrechner testen (Benachrichtigung, kein PSV-Zugriff) | R-025 |

Phase D: Abschluss

| Paket | Inhalt |
|---|---|
| D1 | Gesamtregression (Standard + GUI), Coverage-Gate, offene Matrixzeilen prüfen |
| D2 | Nachverfolgungsmatrix auf „am Gerät bestätigt“ bzw. „dokumentiert“ nachziehen |
| D3 | Thesis-Kapitel aus Software/Laborbuch (Ablauf F): Recherche, Rohfassung, Gutachten (nach Gliederungsfreigabe). Stand 2026-12-16: Rohfassungen 4.4 und 5.2 liegen unter `in_progress/thesis/` (nicht committet) mit Re-Gutachten FREIGABE MIT AUFLAGEN; offene Volltexte für Belege |
| D4 | Software-Freeze, sauberer Git-Hash, Wheel, Abbildungen per Skript neu erzeugen |

## 3 Entscheidungen und Antworten von außen (Blocker für Teile des Plans)

O7, O8 sind laut Lastenheft geschlossen (N6), O11 ist beantwortet (N6) und blockieren
nichts mehr. Offen bleiben:

| Offen | Blockiert | Wer |
|---|---|---|
| O16 Amplitudengrenzen (Amplitude allein oder + Offset; Wert): am 2026-12-10 noch nicht beantwortet | Freigabe der Anregung, C6, Generator in A5 | Daniel/Florian |
| Laserregeln: Nutzer antwortete „für alles was nötig ist“; das ist keine umsetzbare Regel (welche Laserbefehle, welche Bedingungen). Bis zu einer konkreten Liste bleibt der Laser gesperrt | Laser in M9 | Daniel/Florian, Jakob |
| W2 Webex (Bot/Webhook, Empfänger, Geheimnis) wird abgeklärt | Webex-Teil von A6 (E-Mail läuft unabhängig) | Jakob |
| Polarität Ref1 („Inv.“) wird abgeklärt | Fachabnahme der Auswertung | Jakob |

Beantwortet am 2026-12-10: W1 (E-Mail Pflicht, Webex optional), W3 (angemeldetes Outlook),
W4 (externe Dienste erlaubt), W5 (offen, Rückfrage des Nutzers, siehe Chat), W6 (nach jeder
Messung, Fehler zählen), W7 (immer beide Kanäle), W8 (Empfänger per Skript und Oberfläche
wählbar), Prüflingsmasse (variabel, je Prüfling als Eingabe), Abgabetermin (irrelevant).

## 4 Vorschlag für die Urlaubswoche (14.–18.12.)

Ohne Jakob gibt es in der Woche keine Gerätepakete (C) und keine Antworten auf
Rückfragen. Möglich ist nur, was in der Cloud ohne Nutzerentscheidung auskommt und gegen
den Simulator geprüft wird: A0 (heute abschließen), A1, A2, A3, A4, A7 und die
Lastenheft-unabhängigen Teile von B. Bedingungen: M9 bleibt ohne O16 gesperrt; Befunde
mit neuem Scope warten auf Jakob; Commits nur nach grünem Lauf und Review.
Jakob ist in der Urlaubswoche täglich erreichbar (Antworten auf Rückfragen möglich).
Vor dem Urlaub sinnvoll: O16 und eine konkrete Laserregel-Liste klären.

## 5 Risiken und Annahmen

- Alles Gerätenahe ist nur gegen Simulator/COM-Fake belegt; das Gerätverhalten kann
  Pakete ändern (M0, M7, 3.1–3.5).
- Der Gesamtaufwand ist nicht geschätzt; nur PL-090 enthält (unverifizierte) Zahlen.
- Der volle Testlauf dauert zusammen rund 30–45 Minuten (Standard ca. 12, GUI ca. 18–25).
- Bewusst nicht enthalten: Zeitplan und Abgabetermin (laut Nutzer 2026-12-10 vorerst irrelevant, es geht um den praktischen Teil), Thesis-Kapitel D3 vorerst nur als Platzhalter; Auswertung über PSV hinaus (B-10, V1–V7) und Erweiterungen,
  die nicht im Lastenheft stehen.
