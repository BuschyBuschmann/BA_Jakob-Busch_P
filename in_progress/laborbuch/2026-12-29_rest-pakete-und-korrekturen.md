# 2026-12-29 – Pakete #13, Stufe-2-Export, #11, Sammelkorrekturen, Zahlenformat und Literatur-Prüfvermerke

**Art:** Arbeitspaket (mit Nutzerentscheiden vom 28./29.12.)
**Paket/Bezug:** THESIS-ZAHL, LIT-FG08, FG-08-QUELLEN, THESIS-QUELLEN, PLAN-REST (-1 GUI #13, -2 Stufe-2-Export, -3 GUI #11), REV-KORR-INT, REV-REST-1/-2/-3, RE-REV-REST-2/-2b, RE-REV-KORR-INT-2, KORR-REST-2/-2b, KORR-INT-2/-2b; FG-08, ADR-022, ADR-033, ADR-051
**Commit:** 7111235 (alle Änderungen dieses Eintrags sind noch nicht committet)
**Beteiligt:** software-engineer (sonnet), reviewer (opus), strukturdynamik-experte (opus), literatur-rechercheur (sonnet), wissenschaftlicher-autor (sonnet); Modellversionen von der Laufzeit nicht gemeldet. Entscheide: Jakob Busch.

## Ziel
Offene Reste aus REV-INT, Gesamtreview und FG-08 abarbeiten: Zahlenformat der Thesis, Literatur-Prüfvermerke, Quellenlage von FG-08, GUI #13 (Phase ±180° verschwindet), Stufe-2-Export an Annahmen je Datei binden, GUI #11 (PSV-Prozessprüfung im GUI-Thread).

## Vorgehen
1. Entscheide 28.12.: FG-08 N1 (ε = 0 bei Kohärenz überall 1, Warnung P-12) und N3 (FRF-Vergleich ohne Kohärenz bleibt NaN) „so lassen“; zwei KONVENTIONEN-Zeilen zu Annahmen je Datei aufgenommen; Planungspakete für #11/#13 und Stufe 2 freigegeben.
2. Zahlenformat (THESIS-ZAHL, `better_units.sty` `scientific-notation=false`), Literaturvermerke (LIT-FG08), FG-08-Quellenkorrektur (FG-08-QUELLEN) und Thesis-Belege (THESIS-QUELLEN).
3. Planung PLAN-REST durch software-engineer; Nutzerentscheide 28./29.12.: alle drei Pakete umsetzen; Stufe 2: σ je Seite additiv, `vergleich_auswertung` Pflicht, kein `export_stufe2_job`; #11: PIDs vom Klick, Gesamtfrist 8 s, Statuszeile.
4. Umsetzung #13 (PLAN-REST-1), Stufe 2 (PLAN-REST-2), #11 (PLAN-REST-3), je Opus-Review; Korrekturpakete KORR-REST-2 und -2b (Stufe 2), KORR-INT-2 und -2b (Sammelkorrektur aus REV-KORR-INT, REV-REST-1, REV-REST-3).

## Ergebnis
- **FG-08:** Quellenkorrektur freigegeben 28.12.: W_c-Definition als eigene Herleitung [A] (RMS Gl. 3.17 und Tab. 5.1 belegt); S. 3-37 nur Merge-Kriterium, „gültig = Valid oder Optimal“ eigene Regel (PM 4-10 gestützt); Signal-Enhancement-Obergrenze 5× belegt, Speicherort in der `.svd`/`feld_3c` nicht belegt. Overrange-Ausschluss (Code 4) bleibt eigene Regel [A] (Nutzerentscheid); neuer Prüfpunkt 5 in Abschnitt 10.
- **Thesis:** `\belegfehlt` in 04_4 auf die Fachquelle der W_RBW-Formel verengt; Anhang D/F zitiert; Formulierung „von PSV als ungültig markiert“ ersetzt; Belegdateien nachgeführt. Zahlenformat ohne Exponentialschreibweise.
- **Literatur:** Prüfvermerke `polytec2015theory`, `polytec2022psvsoftware`, `polytec2022psvpresentationen`, neu `polytec2023messeinstellungen`. Offen: Volltext `harris1978windows`/`brandt2011noise`.
- **#13:** `phasenlinie_grad` statt `ohne_umbruch`; alle Proben bleiben, an jedem Sprung Randpunkte (±180) und NaN; Beispieldatei Vib Z/Ref1 Punkt 0: 1846 = 1600 + 3·82 Punkte. REV-REST-1: FREIGABE.
- **Stufe 2:** `format_version` 4 (Stufe 1 bleibt 3, bitgleich); `dateiangaben`, `konventionen` mit k0/w_rbw/n_d, `b5.messung_a/b`, σ je Seite mit Quelle und Faktor; Bindung `vergleich_auswertung` über SHA-256, Δf, Annahmen-Fingerabdruck M1–M11 (Werte je Punkt), M12 und `schwellen2`, Kanalpaar, Spitzenzahl. REV-REST-2: FREIGABE MIT AUFLAGEN (T3 fehlte, nicht gemeldet); RE-REV-REST-2: FREIGABE MIT AUFLAGEN; RE-REV-REST-2b: FREIGABE.
- **#11:** PSV-Prozessprüfung im Hintergrund (`gui/psv_pruefung.py`, `hintergrund`-Prozess, Frist 8 s), eine Prüfung statt zwei in der Oberfläche; Dialog bei Zustandswechsel unterdrückt (Nutzerentscheid), Meldung statt Startdialog. REV-REST-3: FREIGABE MIT AUFLAGEN, Auflagen in KORR-INT-2/-2b umgesetzt.
- **Sammelkorrektur:** Leser-Hinweis je Dateikanal (nicht mehr im Leser), Warnfilter nur per `pytestmark`, Gefahr-Markierung „Trotzdem schließen“, `skript.md` (Skript zwei Prüfungen, Oberfläche eine).

## Verifikation
- Vom Orchestrator selbst am 29.12.: `ruff check .`, `ruff format --check .` (407 Dateien), `mypy --strict .` (399 Dateien) sauber; `-m gui` dateiweise über alle 47 Testmodule in `tests/gui`: 944 bestanden, keine Fehler (Module ohne gui-Tests: Exit 5, nichts ausgeführt).
- Reviews (Opus) führten eigene Läufe in Kopien aus (Darstellung 1026, `tests/gui` ohne Marker 568–572, `tests/auswertung`+`tests/tools` 1136–1157, Sitzung/Skript/Ablauf); der Standardlauf aller Teilmengen zusammen nach dem letzten Korrekturstand wurde **nicht** vom Orchestrator wiederholt.
- Nichts am Gerät bestätigt; `tasklist`-Dauer und Windows-`spawn` unbekannt (Prüfanleitung `software/docs/pruefanleitung_psv_prozesspruefung.md`).

## Probleme und verworfene Ansätze
- Umsetzer ließ T3 (Plantest) weg und meldete es nicht (REV-REST-2).
- Entfernung der sitzungsweiten Warnfilter-Ausnahme machte 61 `gui`-markierte Tests rot; erst das Re-Review fand es (Umsetzer hatte die Module nicht laufen lassen) → KORR-INT-2b.
- „Zuerst rot“ bei KORR-INT-2 nur als nachträgliche Mutationsprobe belegt.
- Mein früheres „Design-Brief 3.13 liegt nicht im Repo“ war falsch; der Brief liegt unter `in_progress/planung/plaene/2026-10-26_P3_design-brief.md`, Nachtrag ergänzt.
- Ein Reviewer löschte beim Aufräumen alle `.txt` im Scratchpad-Stammordner (kein Repo-Inhalt).
- Zwei Korrekturrunden je Review erreicht; offene Reste unten.

## Offene Punkte
- RE-REV-REST-2b MINOR 1 (gleiche Werte als `np.float64`/`int` statt `float` ergeben anderen Fingerabdruck → irreführende Abweisung), MINOR 2 (nur ein Feld von `schwellen2` getestet), NITPICK 1 (Docstring „nicht erfasst“ unvollständig), NITPICK 2 (Reihenfolge von n_d ungetestet).
- Gerätetest `pruefanleitung_psv_prozesspruefung.md`; Prüfliste FG-08 Abschnitt 10 inkl. Overrange-Punkt (falls Datei vorhanden).
- Skript reicht sein PSV-Prüfergebnis nicht an `starte()` weiter (zwei Prüfungen; Nutzerentscheid: nur dokumentieren).
- ADR-054 bis ADR-057 und fünf KONVENTIONEN-Zeilen auf Nutzerwunsch am 29.12. angelegt bzw. aufgenommen; Stufe-2-Reste als Kleinpaket KORR-REST-2c beauftragt (Ergebnis siehe Commit).
- Fachquellen Harris/Brandt (Volltext), englischer Abstract, Anhang C, Layout-Rest MINOR A.

## Thesis-Bezug
Kapitel 3.2, 4.3, 4.4 (Auswertung, Darstellung, Phase, Stufe-2-Export), Anhang D und F.
