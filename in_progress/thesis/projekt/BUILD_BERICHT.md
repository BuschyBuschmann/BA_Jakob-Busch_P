# Build-Bericht TH-LATEX-3 (2026-12-18)

**Änderungen:**
- `BIB_AND_GLOSSARY/Input_glossaries.tex`: Abkürzungsverzeichnis um 9 Einträge ergänzt (SLA, LDV, COM, DCOM, FFT, UFF, VDD, ODS, FG); Bedeutungen wörtlich aus dem ersten Auftreten im Text. Symbolverzeichnis um 7 Einträge aus Abschnitt 3.3 ergänzt (k, k_s, c, j, T, S₁, S₂); Einheiten aus den Formeln des Abschnitts abgeleitet, nicht aus einer Quelle.
- Kein Kapiteltext geändert.

**Ergebnis nach `./build.sh` (drei pdflatex-Läufe, biber, makeglossaries):**
- Seiten gesamt: **162** (unverändert). Hauptteil Seite 1–136; Literaturverzeichnis ab Seite 137; Anhang bis Seite 162.
- Kapitelanfänge (Seite): 1 Einleitung 1 · 2 Stand der Technik 5 · 3 Methodik 11 · 4 Umsetzung 41 · 5 Analyse 107 · 6 Schluss 131. Umfang: K1 4, K2 6, K3 30, K4 66, K5 24, K6 6.
- Verzeichnisse: Kurzfassung S. 5–7, Inhaltsverzeichnis S. 9–10, Abkürzungsverzeichnis S. 11, Symbolverzeichnis S. 13–15.
- Fehler (`^!` im Log): **0**.
- Undefinierte Referenzen: **0**; undefinierte Zitate: **0**.
- Overfull-Meldungen im Log des letzten Laufs: **69** (nicht vergleichbar mit der Zählung über drei Läufe in TH-LATEX-2).
- „Float too large“: **1**, `05_5_bewertung.tex` Z. 136, um 19,9 pt. Nur gemeldet, nicht geändert (Tabelle im Kapiteltext, kein Syntaxfehler).
- Biber: „1 characters of junk“ in `literatur/literatur.bib` Z. 282, unverändert (wie TH-LATEX-2).
- Sichtbare Markierungen im PDF (per `pdftotext`): „Verweis:“ **35**, „TODO:“ **11**, „BELEG FEHLT“ **54**.

**Nicht ergänzt (im Text nicht ausgeschrieben, Bedeutung nicht erfunden):** STA („COM-Geräte-Thread (STA)“, Kap. 4.2), CHM („Basic-Engine-Hilfe (CHM)“, Kap. 4.1), AV („Vergleich mehrerer Messungen (AV)“, Kap. 4.4). **Offen:** ADR (etwa 50 Stellen, z. B. „(ADR-003)“) und FG-Kennungen sind Projektkürzel; ADR wird im Text nirgends eingeführt. PDF, SVG, NaN, SI nicht aufgenommen (Standardbegriffe bzw. Befehl).

---

# Build-Bericht TH-LATEX-2 (2026-12-18)

**Änderungen (nur LaTeX-Syntax/Layout, kein Inhalt):**
- `04_2_ansteuerung_warteschlange.tex` Z. 173: „Δf“ → `$\Delta f$`. Unicode-Fehler behoben.
- „Float too large“ behoben: Tabellen in `03_4` (Muss-Anforderungen), `03_5` (Geräteanbindung), `04_1` (Tabelle „Am Gerät beobachtete …“), `04_2` (Betriebsarten, Stand Anforderungen), `04_5` (Prüfstand) als `longtable` mit festen `p{}`-Spaltenbreiten umgesetzt; Caption, Label, Inhalt unverändert.
- „X Columns too narrow“ behoben: Spalten mit `l` (nicht umbrechend) in den betroffenen `tabularx`-Tabellen auf `p{}` umgestellt (`04_1`, `04_2`).

**Ergebnis nach Bauen mit `./build.sh`:**
- Vorher (TH-LATEX-1): 162 Seiten, 1 Fehler (je Lauf), 6 „Float too large“, 2 „X Columns too narrow“, 0 undefinierte Referenzen/Zitate.
- Nachher: **162 Seiten**, 0 Fehler, 0 „Float too large“, 0 „X Columns too narrow“, 0 undefinierte Referenzen/Zitate.
- Overfull-Meldungen (Zählung über den gesamten Log, drei Läufe): vorher 732, nachher 198 (vorwiegend Zeilenbreite in Fließtext, nicht geprüft).
- Verbleibend: Biber-Warnung „1 characters of junk seen at toplevel“, `literatur/literatur.bib` Zeile 282 (vor `@manual{polytec2022psvsoftware`). **Nur gemeldet, nicht geändert** (Inhalt der Literaturdatei).

**Sichtbare Markierungen im PDF** (unverändert): „Verweis:“, „TODO:“, „BELEG FEHLT“ (Platzhalter für offene Belege, keine Layoutfehler).

---

# Build-Bericht TH-LATEX-1 (2026-12-18)

**Hauptdatei:** `Preambel_main.tex` (Kopie der Institutsvorlage, `Input/` unverändert). Bauen mit `./build.sh`
(pdflatex, makeglossaries/makeindex, biber, zwei weitere pdflatex-Läufe). TeX Live 2023 (Ubuntu noble) wurde per apt
installiert; Metafont erzeugt `cmex12` beim ersten Lauf selbst.

## Struktur
- Kapitel-Wrapper `CHAPTERS_CONTENT/01..06_*.tex` (`\chapter` + `\kapitelinput{…}` auf `../NN_*.tex`; fehlt eine Datei, steht `\todo`). Kapiteldateien in `in_progress/thesis/` unverändert.
- Kapitel 1 und 6 sowie die Kurzfassung (`00_kurzfassung.tex`, enthält selbst `\chapter*`) lagen beim Lauf vor und sind eingebunden. Wrapper für 1 und 6 setzen `\chapter`, die Dateien enthalten nur Abschnitte.
- Hilfsbefehle `\todo`, `\belegfehlt`, `\xrefoffen` zentral in `Preambel_main.tex` (rot, fett); `\px` als SI-Einheit in `SETTINGS/better_units.sty`.
- Literatur: `\bibliography{../../literatur/literatur}` (Verweis, keine Kopie, 111 Einträge). In `SETTINGS/biblatex_set.sty`: Feld `note` (interne Prüfvermerke, enthält u. a. ein Zeichen, das biblatex zum Absturz bringt) wird per Sourcemap verworfen; Literaturverzeichnis-Titel „Literaturverzeichnis“.
- Verzeichnisse: `BIB_AND_GLOSSARY/Input_glossaries.tex` = Kopie von `verzeichnis_vorschlag_04_4.tex` (28 Symbole, 5 Abkürzungen), `\glsaddall` druckt alle Einträge. Symbole der Kapitel 3 sind nicht ergänzt (Doppelungen ungeprüft).
- Anhang A–C: `APPENDIX/anhang_{a,b,c}.tex` als Gerüst mit `\xrefoffen`, nichts übernommen.
- Titelblatt: Logo `PICTURES/rwth_sla` fehlt in der Vorlage, Platzhaltertext. `document_info.sty`: Titel/Typ gesetzt; Name, Matrikel, Betreuer, Abgabe, E-Mail bleiben `XXX`. Abstract (englisch) ist `\todo`. Sprache `ngerman`.

## Ergebnis (nach drei Läufen)
- Kompiliert, PDF `Preambel_main.pdf`: **162 Seiten** gesamt.
- Hauptteil (Kapitel 1–6): Seite 1–136 = **136 Seiten** inklusive Leerseiten durch `\cleardoublepage` (Vorgabe: unter 50 ohne Anhang). Ab Seite 137 Literaturverzeichnis, ab 141 Anhang.
- Kapitelanfänge (Seite): 1 Einleitung 1 · 2 Stand der Technik 5 · 3 Methodik 11 · 4 Umsetzung 39 · 5 Analyse 107 · 6 Schluss 131. Umfang ungefähr: K1 4, K2 6, K3 28, K4 68, K5 24, K6 6 (jeweils bis zum nächsten Kapitelstart).
- **Fehler: 1** (ein LaTeX-Fehler, wiederholt je Lauf): Unicode-Zeichen „Δ“ (U+0394) in `../04_2_ansteuerung_warteschlange.tex` Zeile 171 („Δf“); zu ersetzen durch `$\Delta f$`. Nicht behoben.
- Undefinierte Referenzen: 0. Undefinierte Zitate: 0. Biber: 1 Warnung, Zeichen „junk“ in `literatur.bib` um Zeile 282 (vor `@manual{polytec2022psvsoftware`), vermutlich Klammerrest.
- Warnungen in Kapiteldateien: „Float too large“ (Tabellen höher als Seite) in `03_4` Z. 165, `03_5` Z. 149, `04_1` Z. 166 (1221 pt), `04_2` Z. 73 und 419, `04_5` Z. 310; tabularx „X Columns too narrow“ in `04_1`, `04_2`. 242 Overfull-Meldungen.
- Sichtbare Markierungen im PDF: 35 „Verweis:“ (`\xrefoffen`), 12 „TODO:“, 51 „BELEG FEHLT“.

## Neubau nach Opus-Korrektur (2026-12-18)
162 Seiten gesamt, 0 Fehler, 0 undefinierte Verweise/Zitate, 64 Overfull-Warnungen, kein „Float too large“. Marker im PDF: BELEG FEHLT 54, TODO 12. Biber-Warnung (Fremdzeichen `literatur.bib` Z. 282) besteht weiter. Kein Re-Gutachten der geänderten Texte.
