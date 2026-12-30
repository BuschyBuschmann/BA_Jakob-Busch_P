# Belegliste zu Abschnitt 4.5 „Benutzeroberfläche“ (Rohfassung, KI-Entwurf, Paket TH-4.5, Stand 2026-12-17)

Text: `in_progress/thesis/04_5_benutzeroberflaeche.tex`. Pfade relativ zu `in_progress/`. LB = `laborbuch/`, ADR = `entscheidungen/`, Code = `software/src/ldv_automation/gui/` (nur gelesen, nichts ausgeführt). Kennzeichen: [Code] Abgleich Text und Code durch den Autor; [offen] am Gerät nicht bestätigt.

| Aussage im Text | Beleg |
|---|---|
| PySide6/Qt gewählt, Alternativen NiceGUI und Tkinter, Vor- und Nachteile, 84 MB | ADR-001 (Entscheidung vom 26.10.2026; Größenangaben aus der Entscheidungsvorlage, hier nicht erneut geprüft) |
| Tests mit pytest-qt, Marker `gui`, offscreen | ADR-001 Entscheidung |
| Version 6.11.3 statt 6.12.0, `none_dealloc`, Messreihe (−100 / 0), Regressionstest | ADR-001 Nachtrag 2026-10-27; LB 2026-10-27_u4-gui |
| Windows-Wheel am Messrechner: Prüfung offen | ADR-001 „Offen“; LB u4-gui „Am Messrechner prüfen“ → **BELEG FEHLT** im Text (als offen/ungeprüft formuliert; Folgeeintrag nicht gesichtet) |
| Importrichtungen (gui → sitzung; gui → auswertung/darstellung/hintergrund; keine Importe von skript, zusammenbau, sperre) | `software/tests/test_importrichtung.py` (Kopfkommentar und Regeln) [Code] |
| Vorschlag „GUI importiert nur sitzung“ nicht übernommen | LB 2026-12-10_R092-M10-probe-button, 2026-12-11_a6-2-benachrichtigung-gui („nur zur Entscheidung“) |
| Qt-freie Zustandsmodule, `ks_zustand` lädt weder Qt noch matplotlib (UI-19) | Design-Brief B2 „Modulschnitt“; `tests/test_importrichtung.py` (Test zu UI-19) [Code]; LB 2026-12-16_b2-g1-gui-lokales-ks |
| Hintergrundrechnung nur über `hintergrund`, spawn, nie QThread | `KONVENTIONEN.md` Abschnitt Code (ADR-022); LB b1-ansicht6-vergleich |
| Reiter Messen, Auswerten, Einstellungen; Mindestgröße 1100×680 | `gui/hauptfenster.py` (`addTab`), `gui/tokens.py` (`FENSTER_MIN_*`) [Code]; Brief UI-K1 „Responsives Verhalten“ (Standard 1366×768) |
| Editor, Warteschlange, Startdialog, vorläufige Nummern, Revision der Befehlssperre | LB 2026-10-27_u4-gui (Ergebnis, K-U4, K-U4b) |
| Hinweisband zeigt einen Hinweis, Symbole nur über `tokens.symbol()`, keine neuen Farben | Briefe UI-K1, A6-2, B1, B2 |
| Einstellungskatalog statt Editor-Erweiterung; Editor-Schlüssel nur lesend | ADR-034; Brief UI-K1 „Verhältnis zum Editor“; LB 2026-12-09_R090-M5-M6-umsetzung (Review: Editor-Schlüssel war schreibbar, behoben) |
| Aufbau, Feldzustände, Gesamtsperre, Kanalreiter, Tastaturbedienung | Brief UI-K1 (UI-1 bis UI-17) |
| M5: Messung ohne .set, Quelle `set` / `neu`, Schema 3 unverändert | LB 2026-12-09_R090-M5-M6-umsetzung |
| M6 gegen Attrappen und Simulator | LB 2026-12-09_R090-M5-M6-umsetzung (Ergebnis, Offene Punkte) |
| M4b umgesetzt (Commit b552b99): Zurücklesen, .set laden/speichern, Dialogstatus als Stand des letzten Zugriffs, Speichern synchron bis 60 s; Review FREIGABE MIT AUFLAGEN, 7 MINOR; Prüfpunkte 3.1–3.5 am Gerät offen | LB 2026-12-10_R090-M4b-umsetzung (Ergebnis, Vorgehen, Offene Punkte) |
| Review M6: BLOCKER Rundung, MAJOR Editor-Schlüssel, MAJOR verschluckter Schreibfehler | LB 2026-12-09_R090-M5-M6-umsetzung (Vorgehen 4, 5) |
| Anregungsleiste: Bedingungen, Start gesperrt (Grenze ohne Wert, Laserprüfung nicht eingebunden), Texte, Esc, Alarm, Balken, 2 Hz, Schließen stoppt; Softwarestand keine Bedingung mehr, sieben Bedingungen in `probe_moeglich` (Nachzug 2026-12-22) | Brief UI-K1 (UI-18 bis UI-30); LB 2026-12-10_R092-M10-probe-button; ADR-052; Code `ablauf/probe.py` `probe_moeglich`; Sperren-Inventar S-41, S-43 |
| MAJOR der Abnahme bei 1100 px (K-M10), Amplitude aus `geraete_stand.generator.amplitude_v`, V7 offen | LB 2026-12-10_R092-M10-probe-button (Vorgehen 2, Probleme, Offene Punkte) |
| Dateiname: Standardname, Zähler, `_v<k>`, Vorprüfung, Namensregeln, Länge 100, Annahme des Umsetzers, offene Prüfungen | LB 2026-12-11_b3c-dateiname |
| Benachrichtigung: Chip, Dialog, nur Namen, Standard speichern (nur Namen, SHA-256-Prüfung), Hinweisband warn, Wortlaut „an Outlook übergeben“, Start ohne Adressbuch (Verhaltensänderung), Flush beim Schließen (30 s, 0,2 s) | LB 2026-12-11_a6-2-benachrichtigung-gui; Brief A6-2; ADR-040 nur als Bezug (nicht gesichtet) |
| Outlook-Versand BN1 bis BN11, Symbole am Messrechner, 125 %: offen | LB a6-2-benachrichtigung-gui („Nicht geprüft“, „Offene Punkte“) → **BELEG FEHLT** (Bestätigung) im Text |
| Ansicht 3: Splitter, sieben Spalten, 111 Spitzen, Nachträge (Text in Auswahlspalte, Legende in Auswahlspalte, 4 Zeilen), Achse 203 px / 115 px | ADR-026 (Kontext, Entscheidung, Nachtrag 1 und 2) |
| Ansicht 6: Nutzerentscheidungen, Job in `auswertung/jobs.py` (ADR-041), 340 px, Parameter (2, 10), Zustände, Strg+6, Alt+A, kein Export | LB 2026-12-16_b1-ansicht6-vergleich; Brief B1; ADR-041 nur als Bezug (nicht gelesen) |
| 8,3 s und 111×111 beim manuellen Lauf des Reviewers; kein Gesamtlauf nach letzter Korrektur | LB b1-ansicht6-vergleich (Verifikation) |
| Lokales KS in der GUI: Gruppe, Punkt, gemeinsame Annahmen, kein stiller Rückfall, „KS pausiert“, Ansicht 4 Orte im Ursprungssystem, Abweichungen vom Brief | ADR-048 (Status „angenommen (Design-Brief und Entscheidungen K-G1 vom Nutzer 2026-12-16)“; der Wortlaut ist ein Entwurf des Assistenzsystems, vom Nutzer noch nicht gesichtet; im Text so gekennzeichnet); Brief B2; LB 2026-12-16_b2-g1-gui-lokales-ks |
| 900 GUI-Tests offscreen nach K-G1 (im Text als „laut Umsetzungsbericht“ gekennzeichnet; andere Testzahlen, z. B. 704 GUI-Tests im Stand M4b, werden nicht gemischt) | LB b2-g1-gui-lokales-ks (berichtet, nicht neu ausgeführt) |
| Vorgehen Brief, Umsetzung, Abnahme, Review; `updateGeometry()` | Ablauf Brief, Umsetzung, Abnahme, Review: Design-Briefs (UI-Nummern), Laborbucheinträge der Pakete; ein Konventions- oder ADR-Beleg für den Ablauf als solchen ist nicht gesichtet (Lücke); `updateGeometry()`: `KONVENTIONEN.md` (Nutzerentscheidung 2026-11-18) |
| Kontrastwerte ≥ 4,5:1 / 3:1 | Brief UI-K1 „Accessibility“ (Vorgabe); Messung der Farbpaare **BELEG FEHLT** |
| UI-38: lokale Sichtprüfung nicht bestanden, Remotedesktop-Teil offen; Laborbuch führt UI-38 als Ganzes „nicht bestanden“ | `04_4_auswertung_darstellung.tex` (Absatz „Messung am Messrechner“); LB 2026-11-23_messrechner-com-trockenlauf (Tabelle) |
| Reihenfolge der Reiter Messen, Auswerten, Einstellungen | `gui/hauptfenster.py` addTab-Aufrufe [Code] |

## Nicht verwendet / bewusst ausgelassen
- ADR-049/050 (Achsenabgleich R-024, Protokollzone): gehört zu 4.2; nicht Gegenstand von 4.5, nur im Kopfkommentar als Randverweis.
- Ablauf-Details A5 (Skript ohne Person), Zeitdaten und Massenlinie: nicht Teil der Oberfläche.
- Keine Quellen aus `literatur.bib` zitiert (keine fachliche Literaturaussage nötig).

## LaTeX-Voraussetzung
`\SI{…}{\px}` verlangt `\DeclareSIUnit{\px}{px}` in der Präambel; in `in_progress/thesis/` ist keine Deklaration vorhanden. Nicht in die Vorlage geschrieben.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang G.8, H.1 bis H.4, H.6, I.4. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- Importregeln vollständig in 3.5.2; Bedingungen und Sperrgrund der Probe in 4.2.6 (hier kurz genannt); UI-38 in 5.3.3; Beschreibung der Ansichten in 4.4.

## Korrektur K3-KORR (2026-12-22)

- Reiter „Messen“ am Gerät: Nur lesen (T1), Trockenlauf (T2), Pausenpunkt (Test 1), Freischaltung bis zum Startdialog (Test 3, abgebrochen), LB 2026-11-23; Messen offen. `tab:ui-stand` (Anhang G) entsprechend geändert.

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Aufnahmen gegen den Simulator | abbildungen/oberflaeche.py, oberflaeche_manifest.json |
| Prozessprüfung im Hintergrund, 8 s | ADR-055 |
| Anregungsleiste | gui/anregungsleiste.py, ADR-059 |
| Bericht-Knopf | gui/auswerten_reiter.py |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

4.5.6 und 4.5.7 nach Anhang G (sec:app-pr-ui); Abbildungen ui_auswerten und ui_einstellungen nach Anhang H.

## FINAL-TH-6 (2026-12-30)

Startdialog mit Amplitudengrenze: gui/dialoge.py, gui/anzeige.py (grenze_hinweis, generator_warnung); ADR-061.
