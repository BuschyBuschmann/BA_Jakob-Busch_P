# 2026-12-28 – REV-INT, Kleinpaket KORR-INT und Thesis auf FG-08-Stand

**Art:** Arbeitspaket (mit Nutzerentscheiden vom 27./28.12.)
**Paket/Bezug:** REV-INT, KORR-INT, THESIS-FG08, THESIS-FG08-K, THESIS-FG08-K2, GUT-FG08, GUT-FG08-2; FG-08, ADR-033, ADR-051
**Commit:** 8ee21c8 (Code- und Dokumentationsstand; die Thesis-Änderungen dieses Eintrags sind noch nicht committet)
**Beteiligt:** reviewer (opus, REV-INT), software-engineer (sonnet, KORR-INT), wissenschaftlicher-autor (sonnet, THESIS-FG08/-K/-K2), thesis-gutachter (opus, GUT-FG08/-2); Modellversionen von der Laufzeit nicht gemeldet. Entscheide: Jakob Busch.

## Ziel
Integrationsreview der drei Software-Bereiche (am 24.12. nicht gestartet), danach die Thesis-Stellen auf den FG-08-Stand bringen.

## Vorgehen
1. 27.12.: REV-INT (read-only). 28.12.: Kleinpaket KORR-INT; Commit 8ee21c8.
2. Thesis-Stellen laut TODO 4c (04_3, 04_4, 03_2, 05_1, 05_5, 06, Anhang C, F, G, Belegdateien) durch den wissenschaftlichen-autor überarbeitet; Gutachten, Korrektur, Re-Gutachten, zweite Korrektur (K2).

## Ergebnis
- REV-INT: FREIGABE MIT AUFLAGEN, kein BLOCKER/MAJOR. Sicherheitskette, Sperre (zwei echte Prozesse), Export Version 3 und `skript.md` ohne Befund; MINOR 1 bis 7, NITPICK 1 und 2.
- Entscheide 27.12.: MINOR 2 (Fensterangabe des Nutzers `fenster_nutzer` nur in `lade_svd` erreichbar) wird nur dokumentiert, nicht durchgereicht; MINOR 3 (Schließdialog in GERAET_UNKLAR nennt verwaiste Sperre und ungespeicherte Warteschlange) wird ergänzt, ändert Design-Brief 3.13 (der Brief liegt nicht im Repo); Kleinpaket KORR-INT beauftragt.
- KORR-INT (8ee21c8): Leser meldet Protokoll mit passender SHA-256 ohne erkannte Fensterangaben; Test Adapterausgabe gegen Leser; Schließdialog; Testreihenfolge; `PaarCache`-Warnung als Fehler in `pyproject.toml`; Docstrings P-01 bis P-13.
- Entscheide 28.12.: MINOR 6 bis 15, 17, 18 des Thesis-Gutachtens im selben Korrekturpaket beheben; Nr. 16 (Exponentialschreibweise `1,02 · 10²` durch `scientific-notation=true`) als eigenes LaTeX-Pflegepaket.
- Thesis: Fensterreihenfolge (Messprotokoll, Beispieldatei per SHA-256, Nutzerangabe, unbekannt), n_d je Punkt (102 Punkte n_d = 7, 33 Punkte 8 bis 25, „plausibel“), γ²-NaN-Regel, M5/M6 je Datei, Teststand 25.12.2026 (5495 bestanden, 1 übersprungen, 935 GUI-markierte nicht ausgeführt).

## Verifikation
- KORR-INT: `ruff`, `ruff format --check`, `mypy --strict` sauber; 1093 Tests in Skript, Ablauf, Protokoll-Leser-Test und `test_gui_anzeige.py` vom Orchestrator selbst bestanden; weitere Teilsuites laut Umsetzer grün (nicht wiederholt).
- Thesis: Gutachten GUT-FG08 NACHARBEIT NÖTIG (1 BLOCKER, 4 MAJOR, 11 MINOR, 2 NITPICK); Re-Gutachten GUT-FG08-2 FREIGABE MIT AUFLAGEN (R1 bis R5); K2 umgesetzt, Build in Kopie 0 Fehler, 0 undefinierte Verweise; PDF-Layout nach K2 nicht gesichtet; kein drittes Gutachten.
- Nichts am Gerät bestätigt.

## Probleme und verworfene Ansätze
- Die Korrekturen K erzeugten zwei neue Sachfehler (R1: falsches Commit-Datum 27. statt 28.12., das der Orchestrator im Auftrag selbst genannt hatte; R2: M6 „allgemein bestätigt“ zu weit, auf einer unscharfen Empfehlung des Gutachters beruhend). Beide in K2 behoben. Mehr als zwei Korrekturrunden wurden nicht erreicht.
- Mein Auftrag an den Autor nannte „5495 nach dem Kleinpaket 27.12.“; der Autor trug keine neue Zahl ein.

## Offene Punkte
- Prüfvermerke `polytec2022psvsoftware`, `polytec2015theory` (Signal Enhancement SM 7-25, TM 13-7, TM Gl. 3.17); `\belegfehlt` in 04_4 bleibt bis dahin.
- Pflegepaket Nr. 16 (Exponentialschreibweise).
- Sichtprüfung des PDF-Layouts nach K2 durch den Verfasser; Anhang C Halbsatz-Ergänzung vom Verfasser zu prüfen.
- Design-Brief 3.13 nachführen (liegt nicht im Repo).
- Stufe-2-Export, FG-08 N1/N3, GUI #11/#13, MINOR A, Messrechner-Prüfliste (siehe TODO 4c).

## Thesis-Bezug
Kapitel 4.3 (Datenübernahme), 4.4 (Auswertung und Darstellung), 5.1, 5.5, 6, Anhang C, F, G.
