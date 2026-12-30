# Belegliste zu Kurzfassung und Abstract (Rohfassung, KI-Entwurf, TH-16-R1, 2026-12-18)

Texte: `00_kurzfassung.tex` (DE), `00_abstract_en.tex` (EN, inhaltsgleich; die Vorlage `CHAPTERS_REST/05_abstract.tex` und KONVENTIONEN „Aufbau“ verlangen es). Nichts kompiliert, nur statisch geprüft. Pfade relativ zu `in_progress/`. Keine Formeln, keine Literaturhinweise, fünf Schlagwörter alphabetisch.

| Aussage | Beleg |
|---|---|
| Heutiger Ablauf, Bindung an Messrechner, einzelne Eingabe, Anwesenheit, Auswertung nur nach PSV-Vorgaben | `planung/expose.md` Abschnitt 2 (Motivation; Angaben des Verfassers 2026-10-29) |
| Ziel, Abgrenzung (kein PSV-Ersatz, keine vollständige Modalanalyse, keine weitere Hardware) | `planung/expose.md` Abschnitt 2 (Ziel) |
| Vorgehen (COM-Analyse, Lastenheft, Schichten, Simulator) | `planung/expose.md` (Lösungsweg); `thesis/04_1`, `03_4`, `03_5` |
| Verifikation mit Tests, Simulator, Referenzfällen | `thesis/05_1_verifikation_software.tex` |
| Spektren/H1 stimmen an einer Datei mit PSV überein; Dämpfung des Modenfits um einige Prozent (5 bis 9 %) abweichend | `thesis/05_2_validierung_psv_rohfassung.tex`, `05_5_bewertung.tex` Tab. Grenzen | **[Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft]**
| Am Gerät bestätigt: Verbinden, Lesen, Trockenläufe, Skriptanbindung | `thesis/05_3_erprobung_messrechner.tex` (Gerätestand); Matrix Spalte Stand |
| Keine echte Messung mit Anregung; Anregung im Messweg nur im Simulator getestet, Probe-Anregung im Code gesperrt (Nachzug 2026-12-22); Zeitvergleich/Nachweis offen | `thesis/05_3` (Vorgaben, Gerätestand), `05_5_bewertung.tex`; Matrix R-081, R-092; ADR-051 |

**Als Vorschlag des Verfassers zu prüfen:** Formulierung der Schlussaussage der Kurzfassung („Nachweis … steht aus“) und Wahl der Schlagwörter.
**Lücken:** keine `\belegfehlt`-Stellen (0 in Kurzfassung, 0 im Abstract). Englische Fachbegriffe im Abstract (z. B. „measurement queue“, „operating deflection shape“) sind Übersetzungsvorschläge ohne Quellenabgleich.

## Korrektur TH-16-K1 (2026-12-18, Befunde Gutachten TH-16-G1)

- Kausalaussage „weil die Anregung gesperrt ist“ gestrichen (Kurzfassung und Abstract). Beleg: LB 2026-12-03 nennt nur „nicht möglich an diesem Tag“; ADR-044 erlaubt Skript-Messungen ohne Anregung. Neu: „bisher nicht durchgeführt; Anregung gesperrt bis zur Klärung der Laserregeln und des Amplitudenlimits“ (Sperre: LB 2026-12-17_a5-skript-messen-ohne-person, `thesis/05_3`).
- „stimmen mit PSV überein“ präzisiert: Vergleich gegen die PSV-Werte der Vergleichsdatei, nicht gegen die PSV-Anzeige (Befund G1).
- Abstract: „the own“ zu „its own“.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Aussagen unverändert und mit dem englischen Abstract Satz für Satz abgeglichen (ein Messpunkt einer Datei; Trockenläufe).
