# Belege zu Anhang G „Prüfanleitungen und Testliste“ (Paket K1b, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_g.tex`. Pfade relativ zu `in_progress/`. Der Inhalt stammt aus den Abschnitten 4.2, 4.4 bis 4.6, 5.1 und 5.3 (Stand vor K1b) und ist bis auf Überleitungen wörtlich übernommen. Die Belegzeilen stehen weiter in den Belegdateien dieser Abschnitte (Ordner `thesis/`) und sind für diesen Anhang nicht neu geprüft; Abschnittsnummern dort beziehen sich auf den Stand vor K1b.
`\belegfehlt` im Anhang: 1.

| Abschnitt | ausgelagert aus | Tabellen, Abbildungen | Belegdatei | Stelle dort |
|---|---|---|---|---|
| G.1 Regeln der Teststrategie | 5.1.1 | Regelliste | `05_1_verifikation_software_belege.md` | 5.1.1 |
| G.2 Referenzfälle und Testmodule | 5.1.2 | `tab:verif-module`, `tab:verif-faelle` | `05_1_verifikation_software_belege.md` | 5.1.2; Hinweise zu `tab:verif-module` |
| G.3 Dokumentierte Testläufe | 5.1.3 | `tab:verif-laeufe` | `05_1_verifikation_software_belege.md` | 5.1.3; Nachtrag TH-KORR-2 |
| G.4 Mutationsproben und Reviews | 5.1.4, 4.2.6, 4.2.7 | Liste der Proben | `05_1_verifikation_software_belege.md`, `04_2_ansteuerung_warteschlange_belege.md` | 5.1.4; 4.2.6, 4.2.7 |
| G.5 Achsenabgleich | 4.2.5 | – | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.5 |
| G.6 Stand der Ansteuerung | 4.2.8 | `tab:ansteuerung-stand` | `04_2_ansteuerung_warteschlange_belege.md` | 4.2.8 |
| G.7 Auswertung, Diagramme und Animation | 4.4.5 bis 4.4.7 | `tab:ausw-ui-stand` | `04_4_auswertung_darstellung_belege.md` | 4.4.5, 4.4.5a, 4.4.5b |
| G.8 Oberfläche | 4.5.3, 4.5.4, 4.5.7, 4.5.8 | `tab:ui-stand` | `04_5_benutzeroberflaeche_belege.md` | gesamte Datei |
| G.9 Ergebnisse der Termine am Messrechner | 5.3.3, 5.3.4 | `tab:erprobung-23-11`, `tab:erprobung-03-12` | `05_3_erprobung_messrechner_belege.md` | gesamte Datei |
| G.10 Schritte der geplanten Strukturtests | 4.6 | `tab:aufbau-ablauf` | `04_6_versuchsaufbau_belege.md` | gesamte Datei |

## Nicht belegt

Messdateien, Protokolle und Auswertung der Schritte R, A, B und T4 bis T6 (nicht durchgeführt).

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- G.9 um `schema_version`, `quelle` und das harte Beenden ergänzt (aus 4.2.4). Bildunterschrift von `tab:ansteuerung-stand` nennt die Ansteuerung statt „dieses Abschnitts“.

## Nachtrag THESIS-FG08 (2026-12-28)

- `tab:verif-laeufe`: neue Zeile „Gesamtreview, Teilmengen“, 25.12.2026, 5495 bestanden; Abdeckung „--“ (laut Laborbuch nicht neu gemessen), Oberfläche „--“ (935 Tests mit Oberflächen-Marker abgewählt, nicht ausgeführt), Quelle „Laborbuch“. Beleg: `in_progress/laborbuch/2026-12-25_gesamtreview-software.md`, Abschnitt „Verifikation“ (5495 bestanden, 1 übersprungen wegen root-Rechten; Aufteilung 1840 / 2075 / 490 + 523 / 567; ruff check, ruff format --check 401 Dateien, mypy --strict 394 Dateien sauber; sechs Testwarnungen in `tests/darstellung`).
- Zählung der Tabelle: neun Zeilen (der Text sagte vorher „sieben“ bzw. in 5.1 „acht“; beides an die Tabelle angeglichen).
- Wer den Lauf am 25.12. ausgeführt hat, nennt das Laborbuch nicht; Quelle daher „Laborbuch“.

## Nachtrag THESIS-FG08-K (2026-12-28, Korrektur nach GUT-FG08)

- Nr. 12: Testwarnungen: Stand 25.12.; Commit 8ee21c8 (28.12.2026) übergibt `annahmen` in `tests/darstellung` (Beleg: `git log -1 --format=%cd 8ee21c8` = Mon Dec 28 2026; `git show --stat 8ee21c8` nennt `test_dar_achsen_datei.py`, `test_dar_beispielskript.py`, `test_dar_datei.py`; Lauf danach nicht verzeichnet). Nr. 13: Bildunterschrift Strich „nicht gemessen oder nicht ausgeführt“.

## Nachtrag THESIS-FG08-K2 (2026-12-28)

- R1: Datum des Commits 8ee21c8 auf 28.12.2026 korrigiert, Beleg `git log`/`git show` (siehe oben). R5: Bildunterschrift „Ein Strich bedeutet: keine Angabe, nicht gemessen oder nicht ausgeführt.“
