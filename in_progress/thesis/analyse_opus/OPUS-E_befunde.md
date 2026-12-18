# OPUS-E – Korrektur und Analyse 04_4, 04_5, verzeichnis_vorschlag_04_4 (2026-12-18)

Backup der Ausgangsdateien: `/tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/`
Prüfgrundlage: `KONVENTIONEN.md` (Thesis-Formalien), Beleglisten `04_4_…_belege.md`, `04_5_…_belege.md`,
Stichproben in FG-02, FG-05, ADR-026, ADR-028, Abschnitt 3.3 und `projekt/BIB_AND_GLOSSARY/Input_glossaries.tex`.
humanizer-de (Modus Formal, Pässe 1, 2, 3, 5; Skripte `humanizer_audit.py`, `rhythm_lint.py`, `spell_lint.py` ausgeführt,
`spell_lint` ohne hunspell nicht verfügbar).
LaTeX: Kopie des Projekts im Scratchpad mit `build.sh` kompiliert: 0 Fehler, 0 undefinierte Referenzen/Zitate, 162 Seiten.
Marker-Integrität: `\belegfehlt` (Inhalt per Prüfsumme identisch), `\todo`, `\cite` unverändert; in 04_5 vier neue
`\xrefoffen{Anhang: Entwurfsentscheidungen}` anstelle von ADR-Nummern im Fließtext.

---

## 1. 04_4_auswertung_darstellung.tex

### 1.1 Inhaltliche Korrekturen

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| Zufallsfehler (4.4.2) | „unterschätzen sie $\lvert H_1\rvert$ um bis zu 8 % und die Kohärenz … um bis zu 18 %“ | „unterschätzen sie den Zufallsfehler von $\lvert H_1\rvert$ … und den der Kohärenz …“; „Gl. … und die entsprechende Näherung für die Kohärenz“ | Sachfehler: unterschätzt wird der Fehler, nicht die Größe (FG-02 3.4); „die Formeln“ bezog sich auf eine nicht gezeigte zweite Formel |
| Spitzensuche | „Minima im Fenster von W = 20 Linien“ | „…Minima, die links und rechts der Linie in je einem Fenster von W = 20 Linien gesucht werden“; „mindestens um den Faktor“ | Nur so passt ±12,5 Hz (FG-02 3.9: $[k-W,k)$ und $(k,k+W]$, Bedingung ≥) |
| −3-dB-Breite | „$\omega_2-\omega_1 = c/m = 2\zeta\omega_n$“ ohne Definitionen | Masse $m$, Dämpfung $c$, $\omega_n$, $\omega_1,\omega_2$ als Kreisfrequenzen der Kreuzungen benannt | Symbole undefiniert |
| MAC-Invarianz | „sind die Hälfte der Punkte um i verschoben, ergibt sich 0,5“ | „für $a=(1,\dots,1)$ und ein $b$, das auf der Hälfte der Punkte mit dem Faktor i multipliziert ist (Phasendrehung um 90°)“ | 0,5 gilt nur für gleich große Beträge (FG-05 RF-M4); „verschoben um i“ unpräzise |
| Modenfit | „mindestens $4n+3$ Linien“ | „für eine Gruppe aus $n$ Moden …“ | $n$ undefiniert |
| Lokales KS, Stand | „Animation mit gedrehten Orten“ | „Animation mit lokalem Koordinatensystem“ | Widerspruch zu „Orte in Ansicht 4 bleiben im Ursprungssystem“; Belegliste: „Animation … nicht visuell geprüft“ |
| Lokales KS, Stand | „(Etappe K1 laut Modulbeschreibung)“ | in Kommentar, „Etappen K1 bis K3“ | Belegliste nennt K1 bis K3 |
| Tabelle `tab:ausw-ui-stand` | R-071: „umgesetzt, getestet; Zeiten M1 bis M6 gemessen“ (Spalte Umsetzung) | Spalte Gerät: „Bildzeiten gemessen; …“ | Messung fand am Messrechner statt; „M1 bis M6“ kollidierte mit den Annahmen M1 bis M6 |
| Animation | „Der Nutzer hat … gewählt“; „vom Nutzer freigegeben“ | „Der Verfasser wählt …“; „vom Verfasser freigegeben“ | „Nutzer“ meinte den Verfasser; Software-Anwender heißt jetzt „Anwender“ |
| Animation | „ergeben nur 1,59 µm“ | „ergibt nur …“ | Kongruenz |
| Bildrate | „Ein erster Review fand …“ | „Ein erstes Review findet …“ | Genus wie sonst („das Review“), Tempus |

### 1.2 Symbole (Auftrag: S/T/c angleichen)

- **c:** Im Symbolverzeichnis ist $c$ die Dämpfung, $j\in\{X,Y,Z\}$ der Komponentenindex. 04_4 verwendete $c$ als
  Komponentenindex (3D-Betrag, $\hat v_{pc}$, $\mathrm{AP}_{pc}$, Gl. `eq:schwingform-3d`) und in Gl. `eq:animation-ort`
  sogar $c\in\{x,y,z\}$ klein. Jetzt durchgehend $j\in\{X,Y,Z\}$, $\hat v_{pj}$, $\vec e_j$, $\hat d_{pj}$.
  $c$ als Dämpfung in $c/m$ bleibt (passt zum Verzeichnis).
- **S:** Gl. `eq:schwingform-3d` schrieb die Summen aus; jetzt mit $S_1$, $S_2$ aus Abschnitt 3.3
  (`\ref{sec:ods-schwingform}`), mathematisch gleich. Zugleich `\notag` für die ersten zwei Zeilen (vorher drei
  Gleichungsnummern, nur die letzte mit Label).
- **T:** 04_4 verwendet keine Blockdauer $T$; vorkommend ist nur das Transpositionszeichen $^\mathsf{T}$ (andere Schrift).
  Keine Änderung nötig.
- Zusammengelegt: die doppelte Nennung der Codenamen `auslenkung_max/min` (zwei Sätze) zu einem Satz, Inhalt erhalten.

### 1.3 Stil und Form

- **R-IDs erklärt:** neuer Satz nach der ersten Nennung: „Die Kennungen der Form R-0xx bezeichnen die Anforderungen aus
  Abschnitt~\ref{sec:anforderungen}.“
- **Tempus (Präsens):** „wurde verworfen“ → „Verworfen ist die Alternative …“; „erfolgte/fanden/wurden behoben/war/landeten/galt“
  → Präsens; „Daraus entstanden“ → „entstehen“; „wurden … nicht durchgeführt“ → „entfallen“; „meldete“, „ging … zurück“,
  „wurde … entdeckt“ → Präsens.
- **Interne Unterlagen aus dem Fließtext in Kommentare:** „Prüfbericht zu den Messrechnerprüfungen“ (Caption),
  „Vorgaben B4 und B5“, „Option a“, „RF-L1 bis RF-L8“ → „acht Referenzfälle“, „RF-A1 bis RF-A14“ → „14 Referenzfälle“,
  „laut Prüfanleitung“, „Laut Laborbuch vom 23. November“ → „Beim Termin am Messrechner am 23. November“,
  „(AV)“, „stehen als offene Punkte im Laborbuch“ → „sind als offene Punkte festgehalten“, „Etappe B“ → „zweite Etappe“.
- **Zahlen/Einheiten:** `49 \%` → `\SI{49}{\percent}`; `125~\%` → `\SI{125}{\percent}`; „zwei Prozent“ → `\SI{2}{\percent}`;
  „etwa 0,8 des Punktabstands“ → „etwa das \num{0,8}-Fache“; 0,393, 2,93, 4,98, 5,0/9,9/10,0, 1500 → `\num`;
  „Einheit m“, „m/N“, `\mathrm{m}` → `\si{…}`; „42 bis \SI{52}{ms}“ → `\SIrange`; Tabelle Diskretisierungsfehler mit `\num`
  wie in Tab. 3.3.
- **Satzbau:** „Gl. … erzeugt die Testdaten“ → „mit ihr entstehen die Testdaten“; zwei aufeinanderfolgende „sonst“ aufgelöst
  („Bei gemischten Methoden wäre …“); „Weitere Festlegungen:“ entfernt, Satz geteilt; „Ist der Nenner“ → „Ist der Nenner in
  Gl.~(lokal-ks)“; „Am Messrechner …“ doppelt als Satzanfang zusammengeführt.
- **Einheitliche Absatzmarken:** `\emph{Stand:}` und `\textbf{Stand.}` → `\paragraph{Stand.}`.
- **Form (Overfull):** Tabelle `tab:ausw-ui-stand` ragte 305 pt über den Satzspiegel; jetzt `tabularx` mit X-Spalten.
- KI-Muster: Doppelpunkt-Zeiger („Die Monte-Carlo-Prüfung … zeigt:“, „Ein Referenzfall:“, „Weitere Festlegungen:“) aufgelöst;
  „Der Nutzer“ (Persona-Drift) bereinigt. Lint-Flags „stellt … dar“, „Faktor“, „mal“, Negationsreihen = False Positives
  (wörtliche Bedeutung bzw. Regelaufzählungen).

### 1.4 Offene Befunde (nicht geändert, Entscheidung beim Verfasser)

1. **Widerspruch 114 / 111 Spitzen:** 04_4 „67 von 114 Spitzen“ (FG-03 W5-1), 04_5 und ADR-026 „111 Spitzen“, MAC 111×111.
   Vermutlich andere Einstellung bzw. Datengrundlage; im Text klären oder Bedingung nennen.
2. **Symbolkollision $f_r$:** rechte −3-dB-Kreuzung ($B=f_r-f_l$) und Eigenfrequenz des Modenfits ($f_r$, $\zeta_r$) –
   in 04_4 und schon in 3.3. Vorschlag: Kreuzungen $f_\mathrm{l}$/$f_\mathrm{u}$ o. ä. in beiden Abschnitten.
3. **Symbolkollision $n_P$ / $n_\mathcal P$:** $n_P=20$ (Punkte der Zusammenfassung des Fits) gegenüber $n_\mathcal P$
   (Zahl gültiger Punkte). Umbenennen oder ins Verzeichnis aufnehmen.
4. **$d_\mathrm{max}$ in m/s** neben $\hat d$ (Auslenkung in m) in der Animation: im Text erklärt, bleibt verwechselbar.
5. **$s$ (Überhöhung) und $s_c$ (Vorzeichen), $c$ in $s_c$ (Kanal) und $c$ (Dämpfung):** Kanalindex $c$ kollidiert mit
   dem Verzeichnis; nicht geändert, weil `s_c` im Verzeichnis so geführt ist.
6. Begriffe ohne Einführung: „erste Auswertestufe“/„Stufe 1“ (auch Tab. Kennwerte), „Golden File“, „(R-054, gestuft)“,
   „Phase der Uhr“ für $\theta$.
7. Tabelle Diskretisierungsfehler steht inhaltsgleich in 3.3 (`tab:ods-diskret`) und 4.4 (`tab:ausw-diskretisierung`);
   eine davon durch Verweis ersetzen (nicht gestrichen, da Kürzen ausgeschlossen).
8. `\xrefoffen{3.2 und 3.3}`, `{4.3 …}`, `{5.4 …}`, `{3.x Anforderungen}`: Ziel-Labels existieren inzwischen
   (`sec:signalverarbeitung`, `sec:ods-daempfung`, `sec:anforderungen` u. a.); Marker absichtlich nicht ersetzt.
9. Restliche Overfull-Boxen (≤ 22 pt) durch lange `\texttt`-Namen (`pyqtgraph.opengl`, Zeichenfunktionen).
10. „Die endgültigen Abbildungen entstehen in der Cloud …“: Arbeitsumgebung, für Leser ohne Kontext unklar.
11. UI-38, W3 bis W10 bleiben als Kennungen im Text (Inhalt von W3–W10 nicht belegt beschreibbar).

## 2. 04_5_benutzeroberflaeche.tex

### 2.1 Inhaltliche Korrekturen

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| Ansicht 3 | „Der Brief sah sie in der 260 px breiten Auswahlspalte vor“ (Brief = UI-K1 laut Definition) | „Der Design-Brief der Auswerteansichten sieht sie … vor“ | Falscher Bezug: ADR-026 bezieht sich auf Brief K-AUSW, nicht UI-K1 |
| Lokales KS | Kursiver „Hinweis für den Verfasser … Entwurf des Assistenzsystems …“ im Fließtext | als Kommentar (`% HINWEIS FÜR DEN VERFASSER …`) erhalten | Arbeitsnotiz wäre im PDF sichtbar gewesen |
| Anregungsleiste | „Zwei Befunde der Abnahme prägen den Stand: …“ | Abnahmebefund (MAJOR, behoben) und Amplitudenquelle in getrennten Sätzen | Die Amplitudenquelle ist kein Abnahmebefund |
| Importregeln | „Skript, Zusammenbau und Sperre darf die Oberfläche nicht importieren“ | „Die Pakete `skript`, `zusammenbau` und `sperre` …“ | Paketnamen sonst als Begriffe missverständlich |
| Akteure | „der Umsetzer“, „der Designer“, „der Reviewer“ | „in der Umsetzung“, „die Design-Abnahme“, „im Review“ | Rollen der KI-Arbeitsgruppe; Leser nimmt sonst Personen an (siehe offene Frage 1) |
| Technologie | „fällt … für PySide6“ | „entscheidet sich der Verfasser für PySide6“ | Grammatik |
| Benachrichtigung | „Mail“ | „E-Mail“ | |
| Kopfkommentar | „Einheit Pixel … nicht deklariert“ | Verweis auf `projekt/SETTINGS/better_units.sty` | veraltet laut BUILD_BERICHT |

### 2.2 Stil und Form

- **Interne Kennungen in Kommentare** (Inhalt erhalten): ADR-001/-026/-034/-041/-048 (im Text als
  `Anhang~\xrefoffen{Anhang: Entwurfsentscheidungen}`, Stil wie 04_4), Pakete U4, M4b, M5, M10, G1, Korrekturen K-U4,
  K-M10, K-G1, Commit b552b99, Pfad `in_progress/versuche/…/handtest_U4_gui.md`, Testdatei, Konstanten
  `FENSTER_MIN_*`, „UI-19 des Briefs B2“, „Paket M10, UI-18 bis UI-30“, „Brief A6-2, UI-1 bis UI-19“, O16, V7,
  BN1 bis BN11 (→ „elf Prüfpunkte“), „Prüfpunkte 3.1 bis 3.5 des Plans“ (→ „fünf Prüfpunkte“), Tabellen-IDs in
  `tab:ui-stand` (Zuordnung als Kommentar vor der Tabelle), „Umsetzungsbericht zu K-G1“, „Projektkonventionen“ in der
  `updateGeometry`-Passage, „Laborbuch vom 23. November“ → „Protokoll des Termins vom 23. November“.
- **„Brief“ eindeutig:** UI-K1 als „Design-Brief des Reiters Einstellungen“ eingeführt; übrige Nennungen als „eigener
  Design-Brief“ bzw. „Design-Brief der Ansicht/der Auswerteansichten“; Caption „nach Brief UI-K1“ → „nach dem Design-Brief“.
- **Tempus:** „wurden … nicht erneut geprüft“, „war … ungeprüft“, „ergab“, „war abgeschnitten“, „brach … ab“, „sah … vor“,
  „belegt hatte“, „folgte“, „durchlief“, „fand“, „wurden behoben“, „worden“ → Präsens.
- **Wortwahl:** „aufbohren“ → „erweitern“; „uncommittete“ → „nicht eingecheckte“; „nicht Teil des Pakets“ → „dieser
  Umsetzung“; „Nutzer“ (Software) → „Anwender“ (einheitlich mit 04_4); „7 MINOR“ → „sieben MINOR“; `100\,000` → `\num{100000}`;
  „Strg+6“-Satz präzisiert; „erschienen“ → „erscheinen würden“; „MINOR und NITPICK legt der Verfasser fest“ → „über …
  entscheidet der Verfasser“.
- **KI-Muster:** Themensatz-Floskel „Die Gestaltung sichert eine bewusste Handlung.“ → „Der Start verlangt eine bewusste
  Handlung.“; tautologisch „Der Ablauf hat Befunde zutage gebracht, die erst die Nachprüfung zeigte“ → „Erst diese
  unabhängige Prüfung deckt mehrere Fehler auf“; Doppelpunkt-Zeiger „Ein Qt-spezifischer Fall:“ umformuliert; mechanisches
  „Schließlich“ entfernt; „Dort stehen auch …“ (falscher Rückbezug auf 4.4.7) → „Abschnitt 4.4 beschreibt auch …“;
  überlanger Aufzählungssatz zur Kopfleiste in zwei Sätze geteilt; Satzanfang „Am Gerät“ doppelt aufgelöst.
- Lint-Flags „Strg+1“ (ai_artifact), „Prozess“, Negationsreihen in Tabelle = False Positives.

### 2.3 Offene Befunde

1. **KI-Kennzeichnung (Entscheidung Verfasser/Betreuer):** Review, Design-Abnahme und Umsetzung stammen von KI-Agenten; der
   Text nennt sie jetzt neutral. Ob dies in 4.5 oder nur in der KI-Erklärung offengelegt wird, ist nicht entschieden.
2. „Die Regeln zum Ausführer … stehen in den Projektkonventionen“ und der Vorschlag „GUI importiert nur `sitzung`“: Verweis
   auf ein internes Dokument; die Regeln (Teile ≤ 4 MiB, Abfrage bis `fertig()`, `Ausfuehrer.beende()`) stehen in
   `KONVENTIONEN.md`/ADR-022 und könnten ausgeschrieben werden (nicht ergänzt: keine neuen Inhalte).
3. „Standard sind vier Tabellenzeilen“ (ADR-026, 5.11.) gegenüber `KONVENTIONEN.md` (Nutzerentscheidung 11.11.: Plot hat bei
   kleinem Fenster Vorrang, „ersetzt 4 Zeilen aus T3b-3 für kleine Fenster“): Text möglicherweise überholt.
4. Unklare Begriffe: „Schnappschuss“, „Revision aus der Sitzung“, „Zonen Auswahlspalte und Auswahlzone“, „Zone C“,
   „gecachte Instanz der Annahmen der Stufe 2“, „KS … wirkt wieder“ (wann?).
5. 111 Spitzen (siehe 1.4 Nr. 1).
6. Overfull-Boxen bis 59 pt in Absätzen mit langen `\belegfehlt`-/`\xrefoffen`-Markern; verschwinden mit den Markern.

## 3. verzeichnis_vorschlag_04_4.tex

- **Korrigiert:** `s_c` „Vorzeichen je Kanal $c\in\{+1,-1\}$“ → „Vorzeichen $s_c\in\{+1,-1\}$ des Kanals $c$“ (die Menge
  gehört zu $s_c$, nicht zu $c$).
- **Umsortiert:** $s_c$, $\mathcal C$, $p_\mathrm{min}$, $n_\mathrm{fit}$, $n_\mathcal P$, $M$ standen im Block „Griechische
  Zeichen“ → Block „Lateinische Zeichen“ (Sortierschlüssel waren schon ROMAN).
- **Ergänzt (Bedeutung aus 04_4):** $\hat v$, $\hat d$, $s$ (Überhöhung), $\Delta f_\mathrm{tol}$, $\gamma^2_\mathrm{min}$,
  $\theta$.
- **Kopfkommentar** aktualisiert („noch nicht eingebunden“ war veraltet).
- **Offen:** `projekt/BIB_AND_GLOSSARY/Input_glossaries.tex` ist eine ältere Kopie dieses Vorschlags (plus 3.3-Symbole)
  und nicht angepasst (außerhalb des Auftrags): $s_c$-Korrektur und die sechs neuen Einträge dort nachziehen.
  Weiter fehlen im Verzeichnis u. a. $f_l$, $f_r$ (Kollision), $\zeta_r$, $\hat y$, $\delta$, $W$, $n_\mathrm{min}$,
  $n_\mathrm{max}$, $\sigma_\zeta$, $\alpha$, $d_\mathrm{NN}$, $D_\mathrm{ref}$, $N$, $f_\mathrm{wahl}$, $m$, $\omega$.
