# Belege zu Anhang H „Grafische Benutzeroberfläche“ (Paket K1b, Stand 2026-12-22)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_h.tex`. Pfade relativ zu `in_progress/`. Der Inhalt stammt aus den Abschnitten 4.4 und 4.5 (Stand vor K1b) und ist bis auf Überleitungen wörtlich übernommen. Die Belegzeilen stehen weiter in den Belegdateien dieser Abschnitte (Ordner `thesis/`) und sind für diesen Anhang nicht neu geprüft; Abschnittsnummern dort beziehen sich auf den Stand vor K1b.
`\belegfehlt` im Anhang: 2.

| Abschnitt | ausgelagert aus | Tabellen, Abbildungen | Belegdatei | Stelle dort |
|---|---|---|---|---|
| H.1 Schichten und Hauptfenster | 4.5.1, 4.5.2 | – | `04_5_benutzeroberflaeche_belege.md` | gesamte Datei |
| H.2 Reiter „Messen“ | 4.5.2, 4.5.5 | – | `04_5_benutzeroberflaeche_belege.md` | gesamte Datei |
| H.3 Reiter „Einstellungen“ | 4.5.3, 4.5.4 | `fig:ui-einstellungen` (Platzhalter) | `04_5_benutzeroberflaeche_belege.md` | gesamte Datei |
| H.4 Reiter „Auswerten“ | 4.5.6, 4.4.4 bis 4.4.7 | `tab:ausw-kennwerte` | `04_4_auswertung_darstellung_belege.md`, `04_5_benutzeroberflaeche_belege.md` | 4.4.4, 4.4.5, 4.4.5a, 4.4.5b; 4.5 gesamte Datei |
| H.5 Zeichenschicht und Abbildungen | 4.4.8 | `fig:ausw-ansichten` (Platzhalter) | `04_4_auswertung_darstellung_belege.md` | 4.4.6 |
| H.6 Anforderungen der Design-Briefe | 4.5.7 | – | `04_5_benutzeroberflaeche_belege.md` | gesamte Datei |

## Nicht belegt

Bestätigung der Prüfpunkte BN1 bis BN11 am Messrechner; Messung der Kontrastverhältnisse. Dazu zwei `\todo` an den Platzhalterabbildungen.

## Korrektur K3-KORR (2026-12-22)

- Kanalpaar zu 111 Spitzen: Vib X/Ref1 (Plan `planung/plaene/2026-11-03_P-AUSW_umsetzungsplan.md`, Ansicht 3). Nachgerechnet am 2026-12-22 mit `werte_aus` an der Beispieldatei: Vib X/Ref1 111, Vib Z/Ref1 114 (davon 67 `aufloesungsbegrenzt`); kein anderes Paar hat 111. Die Zuordnung der MAC-Matrix 111×111 zu Vib X/Ref1 ist daraus erschlossen, das Laborbuch 2026-12-16_b1 nennt das Paar nicht.
- Überleitungssätze in H.1, H.3.1 und zur Animation: Inhalt aus 4.4 und 4.5 sowie `darstellung/achsen.py` (Docstring).

## Überarbeitung im Paket FINAL-TH-3 (2026-12-29)

Marker sind geschlossen: belegt oder als nüchterne Grenze formuliert. Zeilenangaben in den Abschnitten oben beziehen sich auf den Stand davor.

| Aussage | Beleg |
|---|---|
| Kontraste 4,5:1 und 3:1 | tests/gui/test_gui_anzeige.py (UI-23), test_gui_anzeige_auswerten.py (UI-22) |
| Vier Größen des Editors: Bandbreite, Linien, Anzahl und Typ der Mittelung | docs/skript.md Abschnitt 2; Aufnahme ui_warteschlange.png (frühere Fassung nannte irrtümlich Von und Bis) |
| Kohärenzkarte, Prüfdialog, Bericht | gui/auswerten_reiter.py, gui/pruefdialog.py |

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Aufgenommen: Animation, MAC-Eigenschaften, Kennwertzeilen, Diagramme, zwei Abbildungen (aus 4.4, 4.5). Aufnahme der Einstellungen: Simulator mit Bandpassfilter und lesbarem Eingangsbereich (abbildungen/oberflaeche.py).

## FINAL-TH-5 (2026-12-30)

Sätze gestrichen, die schon in 4.4.5 stehen (MAC-Schwelle, Frequenznähe, gemischte Methoden).

## FINAL-TH-6 (2026-12-30)

Paragraph Startdialog: gui/dialoge.py, gui/anzeige.py.

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Folgebilder: animation_folgebild.py; „langsam“: gui/animationsflaeche.py (LANGSAM_ZEICHENANTEIL 0,9, LANGSAM_PERIODENFAKTOR 1,1); Punktnummern, Achsen: darstellung/animation3d.py (label_schritt, _ticks_anpassen, _titel_anpassen, _entferne_konflikte).
