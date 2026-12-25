# 2026-12-25 – Gesamtreview der Software (24./25.12.) und Korrekturen

**Art:** Arbeitspaket
**Paket/Bezug:** REV-AUSW, REV-SKRIPT, REV-GUI (REV-INT nicht gestartet); KORR-SKRIPT R1–R3, KORR-AUSW R1–R2, KORR-GUI bis KORR-GUI-4; FG-08; ADR-033, ADR-051; Befundübersicht `in_progress/planung/2026-12-24_gesamtreview_befunde.md`; Anforderungen R-030, R-054, R-055, R-080, R-081
**Commit:** f2109f2 (alle Änderungen dieses Eintrags sind nicht committet; Stand laut `git status`: 86 geänderte und 21 neue Dateien unter `software/` und `in_progress/`)
**Beteiligt:** Nutzer (Entscheide); reviewer (Modell `opus` laut Nutzerfreigabe); strukturdynamik-experte (opus); software-engineer (opus bei Skript und Auswertung, sonnet bei der Oberfläche); Orchestrator. Die Modellversion wurde von der Laufzeit nicht gemeldet.

## Ziel
Auf Wunsch des Nutzers (24.12.) die gesamte Software (Auswertung, Skriptanbindung, Oberfläche) mit Opus unabhängig prüfen, Befunde entscheiden lassen und beheben.

## Vorgehen
1. Geplant waren vier Opus-Reviews. Gelaufen sind drei, nur lesend: REV-AUSW, REV-SKRIPT, REV-GUI. REV-INT (Integrationsblick) wurde nicht gestartet. Reproduktionen liefen gegen Simulator, COM-Attrappe oder Beispieldatei, nie am Gerät. Alle drei Ergebnisse: NACHARBEIT NÖTIG, kein BLOCKER. Kurzfassung der Befunde: `in_progress/planung/2026-12-24_gesamtreview_befunde.md`.
2. Nutzerentscheide (24.12.), jeweils einzeln eingeholt:
   - M1: einmal Stop und Abschalten des Generators, nachdem ein zu langsamer Geräteaufruf zurückgekehrt ist (berührt K-U2b).
   - M3: Merker/Betriebssperre nach `GERAET_UNKLAR` überdauert Gerätetausch und Betriebsartwechsel, bis an der echten PSV „gestoppt“ und „Generator aus“ gelesen sind.
   - GUI #2: Zurücklesen hebt die Dialogsperre „PSV-Einstellungsdialog offen“ auf, nur wenn vollständig erfolgreich.
   - GUI #6: Warndialog beim Schließen im Pausenpunkt. GUI-Befund 5 (Sperre nach `GERAET_UNKLAR` im Ruhezustand): Warnung beim Schließen.
   - F1: Mittelungsanzahl n_d je Punkt aus `feld_3c`. F2: Bandwert bei unbekanntem Fenster als Obergrenze. F4: σ-Faktor 0,5 bei auflösungsbegrenzt.
   - FG-08 am 24.12. freigegeben. Skript-Reste (Befunde #2, #3) beheben. Kleine Punkte (GUI 3, 4, 6, 7, 8; Auswertungs-MINOR 1 bis 4; Docstring- und Warntextreste) im selben Korrekturpaket mitnehmen.
   - γ² = NaN bei n_d = 1: Punkt bewegt, „γ² nicht prüfbar“. NaN bei n_d > 1 (z. B. AP = 0): Punkt bleibt stehen (Nachtrag in FG-08 Abschnitt 3.2, 25.12.).
3. Korrekturpakete: KORR-SKRIPT R1–R3 und KORR-AUSW R1–R2 (software-engineer, opus), KORR-GUI, KORR-GUI-2, -3, -4 (software-engineer, sonnet). Dazu Reviews/Abnahmen: REV-SKRIPT/-2/-3 (reviewer, opus), REV-AUSW/-2/-3 mit Fachabnahme (reviewer und strukturdynamik-experte, opus), REV-GUI-2/-3/-4 (reviewer, opus), FA-GUI-2 (strukturdynamik-experte, opus).

## Ergebnis
- **Skript:** Befunde M1 bis M4 und m1 bis m7 bearbeitet (Einzelheiten und Begründung im Nachtrag von ADR-051 und ADR-033). Unter anderem: einmaliger Abschaltversuch nach zurückgekehrtem Zeitlimit, Abbruch vor dem Scan, Merker über Gerätetausch, Prüfung des Generators unmittelbar vor `ScanEx`. M5 (blockiert `ScanEx`? bleibt das Stop-Recht nach `ScanEx` erhalten?) ist eine Hypothese und bleibt offen.
- **Auswertung:** n_d wird je Punkt aus der Datei übernommen (`auswertung/dateiangaben.py`, `auswertung/annahmen_datei.py`), P-10 und Fenster werden nicht mehr pauschal bestätigt, FG-08 als Grundlage.
- **Oberfläche und Darstellung:** Befunde 1 bis 5 (veralteter PSV-Stand, Sackgasse Einstellungsdialog, Speichern beim Schließen, Export falsche Messung, Dateiname) und kleine Punkte bearbeitet; Warnung beim Schließen bei ungeklärter Sperre; „γ² nicht prüfbar“ in der Darstellung.
- Neue Testdateien (Auswahl): `tests/ablauf/test_ablauf_korr_skript*.py`, `test_ablauf_korr_gui4.py`, `tests/auswertung/test_aw_fg08_*.py`, `test_aw_korr_gui3.py`, `test_aw_korr_gui4.py`, `tests/darstellung/test_dar_g2_nicht_pruefbar.py`, `test_dar_korr_gui3.py`, `test_dar_korr_gui4.py`, `tests/gui/test_gui_*_korr*.py`, `tests/skript/test_skript_korr_skript*.py`.
- Dokumentation angepasst: `software/docs/skript.md`, `software/docs/pruefanleitung_skript_messen.md`.

## Verifikation
- Endstände der Reviews laut Orchestrator-Meldung: Skript FREIGABE MIT AUFLAGEN, Reste in Runde 3 behoben; Auswertung inklusive Fachabnahme FREIGABE; Oberfläche zuletzt FREIGABE MIT AUFLAGEN (MINOR A offen). FA-GUI-2: ABNAHME MIT AUFLAGEN, Auflagen in KORR-GUI-3 umgesetzt.
- Tests nach Abschluss (Lauf 25.12., ohne `-m gui`-Gesamtlauf, Teilmengen): 5495 bestanden, 1 übersprungen (root-Rechte), 935 GUI-markierte abgewählt (nicht ausgeführt); `ruff check`, `ruff format --check` (401 Dateien) und `mypy --strict` (394 Dateien) sauber. Aufteilung: Auswertung/Ablauf/Sitzung/Skript 1840, übrige Pakete 2075, Darstellung 490 + 523, GUI ohne Marker 567. Abdeckung nicht neu gemessen. Hinweis: sechs Testwarnungen in `tests/darstellung` (`PaarCache` ohne Annahmen in `test_dar_achsen_datei.py`, `test_dar_beispielskript.py` u. a.), Testdaten tragen dort noch keine `annahmen`.
- Alles nur Simulator, COM-Attrappe, Beispieldatei und Offscreen-GUI. **Nichts am Gerät bestätigt.** Nicht geprüft: echte PSV, Windows-Zweige, Rendering am echten Display, Hoch-DPI, Outlook.

## Probleme und verworfene Ansätze
- Der GUI-Umsetzer erhielt anfangs unvollständige Wortlaute der Entscheide; Nacharbeit in den Folgepaketen KORR-GUI-2 bis -4.
- Vier Agenten brachen am Limit ab; die Arbeit wurde in neuen Aufrufen fortgesetzt.
- Scratchpad-Kollision: gemeinsam genutzte Hilfsdateien kollidierten zwischen Agenten (Folgen im Einzelnen hier nicht belegt).
- Berichtsfehler: Ein Umsetzungsbericht meldete „18 Mutationen erkannt“. Der Re-Review wies 9 von 16 nach; die Zahl des Berichts war falsch und wurde nicht übernommen.
- Fehlannahme: Die Skript-Korrektur R1 war nur teilweise wirksam; Reste kamen in R2 und R3 (Skript-Reste #2/#3).
- Zwei-Runden-Regel (CLAUDE.md §9): Es gab bei Skript, Auswertung und GUI mehr als zwei Korrekturrunden; ob und wie der Nutzer das einzeln freigab, ist in den mir vorliegenden Fakten nicht belegt.

## Offene Punkte
- REV-INT (Integrationsblick) nicht gestartet.
- GUI #11 (PSV-Prozessprüfung im GUI-Thread), GUI #13 (Phase ±180° verschwindet in `darstellung/frf.py`), GUI-Nitpick „Speichern scheitert, weil Datei existiert → wieder ‚PSV-Dialog offen‘“ (nicht beauftragt/zurückgestellt).
- MINOR A: Farbleiste verdeckt den Text der kombinierten Zeichenerklärung bei 1366×768 bis 40 px, bei 1100×680 bis 90 px (`darstellung/schwingform.py:890–896`).
- FG-08-Fragen N1 (ε bei komplex/Betrag mit γ² überall 1 bleibt 0, P-12-Warnung) und N3 (FRF-Vergleich ohne Kohärenz bleibt NaN); Stufe-2-Export; n_d-Text in P-11/Oberfläche zählt ungültige Punkte mit.
- Messrechner-Prüfliste (nur lesend, Nutzer): `MeasPoint.AverageCount` Label 288 (Soll 25); Prüfdateien mit Hanning und Betrag 10; „blockiert ScanEx?“ und `Acquisition.State` nach `ScanEx`; Lesen bei offenem PSV-Dialog (E1–E4 in `software/docs/pruefanleitung_skript_messen.md`).
- Nachführen: Thesis-Zahlen (Teststand), Rechercheaufträge (`literatur.bib` Schulungsunterlage 06; Prüfvermerke `polytec2015theory`, `polytec2022psvsoftware`, `polytec2022psvpresentationen`), KONVENTIONEN-Vorschläge (Nutzer fragen, nichts geändert).
- Diff vor dem Commit prüfen; nichts committet.

## Thesis-Bezug
Kapitel Implementierung/Skriptanbindung (04_2), Auswertung (04_5 bzw. Fachgrundlagen), Sicherheitsmaßnahmen (03_5), Verifikation/Tests (05_x), Ausblick (06). Aussagen nur als „im Simulator getestet, am Gerät nicht bestätigt“.
