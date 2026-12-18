# OPUS-D – Korrektur und Analyse 4.1 bis 4.3 (Inhalt, Stil, Form, KI-Muster)

Stand: 2026-12-18 · Bearbeiter: wissenschaftlicher-autor (Opus) · Paket OPUS-D (Überarbeitung, direkte Bearbeitung der gekennzeichneten Rohfassungen)
Backup der Ausgangsfassungen: `/tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/`
Vergleich vorher/nachher: `diff <backup>/04_x_….tex in_progress/thesis/04_x_….tex`

## Vorgehen

- Jede Datei vollständig gelesen, Belegdatei daneben. Stichproben gegen Primärunterlagen: Herstellerfolien `polytec2025com` (pdftotext, Folien 2, 7, 8, 9, 12, 13), ADR-002, -003, -010, -020, -031, Laborbuch 2026-10-26_u2, 2026-11-09_betreuertermin-daniel, 2026-11-23_messrechner-com-trockenlauf, 2026-12-03_messrechner-skript-bandbreite, 2026-12-10_R092-M9, 2026-12-17_a5, Lastenheft (R-IDs, O1, O16, N6), `ergebnisse_7b.md` (M1), W2 (Jensen, 52 %), `com_registrierung_psv104.md`, Hinweistexte der Oberfläche (`gui/anzeige.py`).
- Querverweise: alle `\ref`-Ziele existieren (04_2, 04_4, 05_2, 03_4, 03_5, 05_3, 05_4 geprüft).
- humanizer-de, Modus Formal, Zweig „Datei editieren“, Pässe 1, 2, 3, 5; Pass 4 (Rhythmus) nicht beauftragt. Skripte ausgeführt (Paket erlaubt das): `humanizer_audit.py`, `german_pattern_lint.py`, `rhythm_lint.py`, `unicode_lint.py`; `spell_lint.py` nicht verfügbar (hunspell fehlt).
- Claim-Lock maschinell geprüft: `\belegfehlt`, `\xrefoffen`, `\cite`-Schlüssel, Labels und Umgebungen je Datei vorher = nachher; keine Zahl entfernt, die nicht in einen LaTeX-Kommentar verschoben wurde; Klammerbilanz 0.

## Übergreifende Änderungen (alle drei Dateien)

| Thema | Regel | Umsetzung |
|---|---|---|
| Tempus | KONVENTIONEN: durchgängig Präsens, auch in der Durchführung | 04_2 und 04_3 standen weitgehend im Präteritum („wurde geprüft“, „umfasste“, „fiel auf“, „dauerte“). Auf historisches Präsens umgestellt wie in 04_1 („Am 23. November 2026 wird … geprüft“). Perfekt bei „bisher … worden“ belassen. |
| Interne Unterlagen im Fließtext | KONVENTIONEN / Korrektur K1 von 4.1 | In 04_2 „Laborbuch U1/U2/2026-12-03“, „Plan P2“, „PL-090“, „SK-3“, „C7“, „B1/B3“, „N6“, „O1“, Paketnamen „A8“, „M8–M10“ durch Klartext ersetzt (Datum, „Architekturentwurf“, „Terminprotokoll 3.12.“); die Kürzel stehen als `% Beleg:`-Kommentar direkt darunter, nichts ist verloren. |
| Kürzel ADR und R-IDs | Abkürzungen beim ersten Auftreten einführen | ADR in 04_1 eingeführt (Architecture Decision Record, mit Inhalt nach `_vorlage.md`), in 04_2 mit Rückverweis auf `sec:com-objektmodell`; R-nnn in der Einleitung von 04_2 erklärt (Verweis auf 3.4 über den vorhandenen `\xrefoffen`). O16 als „offene Frage O16 des Lastenhefts“ eingeführt. |
| Zahlen eins bis zwölf | KONVENTIONEN | „Mittelung 5“ → „fünf Mittelungen“; „Anzahl \num{7}/\num{10}/\num{5}“ im Fließtext → ausgeschrieben. Belassen: Codewerte („Art~2, Anzahl~7“, „Modus~1“), Tabellenzellen, Zahlenreihe der Prüfgruppen (siehe offene Befunde). |
| \num/\si | Einheiten und Zahlen über siunitx | `$10^{-9}$`, `$10^{-6}$` → `\num{e-9}`, `\num{e-6}` (einheitlich mit Tabelle); „in Hz“, „in m“ → `\si{\hertz}`, `\si{\metre}`; `$2{,}5$` → `\num{2,5}`; Multiplikationspunkt in $f_k = k\cdot\Delta f$. |

## 04_1_com_schnittstelle.tex

### Inhaltliche Korrekturen

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| 4.1.4, Bandbreite | „Bei der Bandbreite von 5600 Hz … und bei 6250 Hz bleibt …“; danach „die Ablehnung vom 23. November“ | „…, 4000 Hz lehnt PSV mit der Meldung „Ungültiger Wert“ ab, und bei 6250 Hz …“ | Der Folgesatz bezog sich auf eine Ablehnung, die vorher nicht genannt war (Referenzlücke). Beleg: ADR-031 Kontext, LB 2026-11-23 T2; steht so auch in 04_2. |
| 4.1.4, 3.12. | „Am 3. Dezember 2026 ist 5600 Hz … keine gültige Bandbreite“ | „Die am 3. Dezember 2026 gelesene Stufenliste … umfasst 38 Stufen …; 5600 Hz ist darin keine gültige Bandbreite“ | Der alte Satz las sich, als ändere sich die Gültigkeit am Datum. |
| 4.1.5, Golden File | „H1 weicht um höchstens 5,8e-8 ab“ | „$H_1$ weicht relativ um höchstens 5,8e-8 ab“ | `ergebnisse_7b.md` M1: „rel. ≤ 5,8·10⁻⁸“; 04_3 sagt bereits „relative Abweichung“. Formelzeichen an 04_3 angeglichen. |
| 4.1.5, Achsenfehler | „wie der Fehler … zeigt, bleibt eine Fehldeutung ohne Gegenprobe unbemerkt“ | „der Fehler …, der erst beim Vergleich am 2. November auffällt, zeigt, dass eine Fehldeutung ohne Gegenprobe unbemerkt bleiben kann“ | Überkalibriert (Muster 41): Der Fehler wurde ja durch eine Gegenprobe gefunden. |
| 4.1.2, Desktop | „Der Erfassungsbetrieb ist daher die einzige Betriebsart …“ | „Nach dieser Angabe ist der Erfassungsbetrieb die einzige …“ | Aussage stützt sich nur auf die Dokumentation (Tabelle 4.x führt „Dokumentation“). |
| 4.1.1, Folie 12 | „drei Schritten: bindet ein, definiert, startet und wartet“ (vier Verben) | drei Schritte wie auf Folie 12 (Einbinden; Pfad; Start mit anschließendem Warten) | Folie 12 hat drei Punkte; Zählung und Aufzählung passten nicht zusammen. |
| 4.1.3, Cast | „Dass der Cast die Ursache ist und löst“ | „Dass der fehlende Cast die Ursache ist und ein Cast das Lesen ermöglicht“ | Satz unvollständig. |
| 4.1.5, File Access | „(Erkundungsprotokoll 16:11)“ | „(Erkundungsprotokoll 2.\,11., 16:11)“ | Datum fehlte. |

### Stil und Form

- „Offen ist …“ eröffnete sechs Sätze (Muster 55, wiederholte Satzanfänge). Fünf davon umformuliert, z. B. „Offen ist der Test dieser Meldung am Gerät, …; ein Ergebnis liegt nicht vor.“ → „Am Gerät ist diese Meldung bisher nicht getestet, auch nicht für den Desktop-Betrieb.“
- Doppelte Aussage zu den Konstanten (erster und letzter Satz des Absatzes gleich, Muster 62) zusammengeführt; der Dateiname `konstanten.py` steht jetzt im ersten Satz.
- Definition „Typbibliothek“ vor die erste Verwendung gezogen.
- Komma-Verkettung „…, ist eine Deutung dieser Beobachtung, ob …, ist nicht geprüft“ in zwei Sätze getrennt.
- „unterscheidet man“ → „wird … unterschieden“ (3. Person, unpersönlich).
- Appositionssatz zu `Dispatch` aufgeteilt („…, der … erzeugt, und spiegelt …“ war mehrdeutig); „spiegelt“ → „bildet … nach“.
- „kleine Code-Aufgabe vorgemerkt“ → „als Erweiterung der Software vorgemerkt“ (Projektjargon).
- „Die Folge ist, dass … nicht getestet werden kann; ein Hardwaretest … ist … nicht bestanden“ (doppelt) → ein Satz.

### Offene Befunde 04_1 (nicht geändert)

1. `\xrefoffen{Fehler, Grenzen und Unsicherheiten der Auswertung}` ist auflösbar: `\label{sec:fehler-achse}` (bzw. `sec:fehler-grenzen`) existiert in `05_4_fehler_grenzen.tex`. Nach Auftrag nicht angefasst.
2. ADR-Politik widersprüchlich: 3.5 nennt bewusst keine ADR-Nummern („stehen bewusst nur in der Belegdatei“), 4.1 bis 4.3 nennen sie im Text. Kommentar im Quelltext gesetzt. Entscheidung des Verfassers: ADR als Anhang oder Nummern in die Belegdateien.
3. Weiterhin interne Bezeichner im Fließtext: „Erkundungsschritt B1“, „Prüfpunkt P1-4“, „Analyse des Verfassers“ (I5), Dateinamen `richtlinie.py`, `whitelist.py`, `adapter.py`. Für einen Leser ohne Repo nicht nachvollziehbar, solange der Anhang fehlt.
4. Begriffe für die Zugriffskapselung uneinheitlich über 3.5/4.1/4.2: „Whitelist“, „Whitelist-Kapselung“, „Zugriffsrichtlinie“, „Freigabeliste“, früher „Zugriffsproxy“. Vorschlag: „Whitelist“ (Liste erlaubter Aufrufe) und „Zugriffsrichtlinie“ (Betriebsart-Regeln) und sonst nichts.
5. „Unabhängig davon scheitern … drei Schreibversuche …“ steht im Absatz zur Bindung, passt thematisch eher zu 4.1.4 (Schreiben von Einstellungen).
6. Fünf `\belegfehlt` (CHM-Gegenlesen, Release Notes) unverändert.

## 04_2_ansteuerung_warteschlange.tex

### Inhaltliche Korrekturen

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| A5-Stand, Reviews | „Zwei Opus-Reviews ergaben Freigabe mit Auflagen ohne Blocker und Major-Befunde“ | „Zwei KI-gestützte Reviews ergeben jeweils eine Freigabe mit Auflagen; das abschließende Gesamtreview enthält keine blockierenden oder schwerwiegenden Befunde. Die Befunde sind laut Umsetzungsbericht umgesetzt.“ | Laut LB 2026-12-17 gilt „ohne BLOCKER und MAJOR“ nur für das Gesamtreview A5-R2. Modellname „Opus“ ist ein Prozessartefakt (Muster 24); KI-Einsatz bleibt sichtbar. |
| Abgleich | „wurden beide Modi am Gerät bestätigt“ | „bestätigen sich die Modi „warnen“ und „verweigern““ | Es gibt drei Modi (aus, warnen, verweigern); „beide“ war unklar. LB 2026-11-23 Test 2. |
| Betriebsarten | „Der Plan P2 … kannte nur die Schreibfreigaben S1 bis S9 …“ (vor der Definition der S-Nummern) | „Die Zugriffsrichtlinie nummeriert ihre Freigaben mit S1 bis S21. Der ursprüngliche Architekturentwurf … sieht S1 bis S9 vor …“ | S-Nummern wurden erst in der Tabellenunterschrift erklärt; S21 ist eine lesende Freigabe, daher „Freigaben“ statt „Schreibfreigaben“ (auch in der Unterschrift). |
| Betriebsarten | „Ob das Laden … bewegt, ist nicht belegt: …; das ist eine Annahme. Die Oberfläche weist vor dem Start darauf hin.“ | Hinweis der Oberfläche direkt hinter „Der Trockenlauf ändert die aktuellen PSV-Einstellungen“; „dass der Spiegel beim Laden stillsteht, bleibt damit eine Annahme“ | Laut `gui/anzeige.py` warnt die Oberfläche vor der Änderung der PSV-Einstellungen, nicht vor dem Spiegel; „das“ hatte keinen klaren Bezug. **Deutung der Annahme bitte bestätigen** (Korrektur K2 legt nahe: Annahme = Spiegel bewegt sich nicht). |
| Aufrufgrenze | „(Entscheidung des Verfassers, Laborbuch U2)“ | „(Entscheidung des Verfassers vom 27. Oktober 2026)“ | Die Entscheidung steht im Nachtrag K-U2b vom 2026-10-27, nicht im U2-Eintrag vom 26.10. |
| Messprotokoll | „(R-023; Schema~2). Die Schemata wachsen additiv: Schema~3 …“ | „ab Version~2 des Protokollschemas … Neue Schemaversionen ergänzen nur Felder: Version~3 …“ | „Schema 2“ war nicht eingeführt; „wachsen additiv“ ist Jargon. |
| M11 | „ihr Hashwert wird versucht“ | „zusätzlich wird ihr Hashwert gebildet; scheitert das, gilt die Messung deshalb nicht als fehlerhaft“ | ungrammatisch |
| M7 | „der Zugriffsproxy verweigert den Scan“ | „verweigert der COM-Adapter den Scan“ | Begriff kommt sonst nirgends vor; 3.5 beschreibt die Prüfung im COM-Adapter. |
| Probe, Stand | „Die Sicherheitsschicht (M8), die Probe-Logik (M9) … Review von M8 … in M9 blieb …“ | ohne Paketnummern, Zuordnung im Kommentar | M8/M9/M10 kollidierten mit den Schritten M8 bis M10 des Messablaufs ein Kapitel zuvor. |
| Sonstiges | „Ob der PSV beim Schreiben … selbst einschaltet“ | „Ob PSV den Generator schon beim Schreiben der Parameter einschaltet“ | Objekt fehlte, Genus uneinheitlich. |

### Prozessartefakte und KI-Muster

- `\emph{Hinweis für den Verfasser: …}` stand als Fließtext im Abschnitt Achsenabgleich (Muster 24) → in `\todo{…}` überführt, Wortlaut unverändert.
- Diff-verankertes Schreiben (Muster 52): „blieb gegenüber dem ersten Stand unverändert“ → „bleibt davon unberührt“; „Bis dahin war Messen aus dem Skript gesperrt“ → „Vor der Umsetzung von R-081 lehnt die Skript-Schnittstelle jedes Messen ab“ (mit Verweis); „der Kern sperrte das bisher nicht“ → Präsens mit „vor dieser Änderung“. Die Änderungsgeschichte bleibt dort, wo sie die Entscheidung begründet.
- „Paket A8“ entfernt (Commit 8497183 bleibt als Versionsangabe).
- Jargon erklärt oder ersetzt: „Mutationen, also gezielt eingebaute Fehler“; „rot werden ließ“ → „fehlschlagen lässt“; „Blocker/Major“ → „blockierende/schwerwiegende Befunde“; „Wheel“ → „Installationspaket (Wheel)“; „fail-closed“ in 4.2.6 einmal erläutert.
- Benachrichtigung: ein Satz mit 70 Wörtern und drei Klammerebenen in drei Sätze zerlegt; „Betreuerwunsch B3 … Antwort N6“ → Datum und Klartext. Der Wunsch vom 9.11. kam von einem Betreuer (LB „betreuertermin-daniel“), daher Singular.
- „Ein erfundener Grenzwert hätte … widersprochen“ → „Ein ohne Grundlage festgelegter Standardwert widerspräche …“; „das Strengere, bis O16 anders entscheidet“ als eigener Satz.

### Offene Befunde 04_2 (nicht geändert)

1. `\xrefoffen{3.4 Anforderungen}`, `{3.5 Softwarekonzept}`, `{5.3 Erprobung am Messrechner}`, `{5.4 Fehler, Grenzen …}` sind auflösbar: `sec:anforderungen`, `sec:softwarekonzept`, `sec:erprobung-messrechner`, `sec:fehler-grenzen` existieren. Nach Auftrag unverändert.
2. **Widerspruch Tabelle/Text:** Tabelle „Stand der Anforderungen“ führt „R-012 bis R-017, R-021 … am Gerät: nein“; der Text (Stand am Gerät) und die Zeile R-010 nennen den Pausenpunkt (R-017) im Trockenlauf als am Gerät bestätigt (Test 1, 23.11.; SK17, 3.12.). Abgleich mit der Nachverfolgungsmatrix nötig.
3. Code-Pfade im Fließtext (`geraet/com/richtlinie.py`, `konfig.py`, `ablauf/freigabe.py` …), „Prüfpunkt SK17“, „Laut Umsetzungsbericht“ (zweimal; ehrliche Einschränkung, aber für Leser unbestimmt), „Vorschlag für die Projektkonventionen“, „COM-Fake“ (nirgends erklärt), „Hänger“, „Oberflächen-Button“: Klärung, wie Code und KI-Berichte in der Thesis zitiert werden.
4. Satzlänge: Mittel 22 Wörter, viele Sätze über 40 Wörter (z. B. Bedingungsliste in 4.2.7, Fristenabsatz in 4.2.2). KONVENTIONEN verlangt kurze Sätze; Pass 4 war nicht beauftragt.
5. Überschrift „Einstellungen setzen und \texttt{.set} optional“ ist ein Fragment; Vorschlag „Messeinstellungen und optionale Einstellungsdatei“.
6. Umfang: 4.2 ist mit rund 430 Zeilen der längste Abschnitt; Grenze 50 Seiten beachten (nicht gekürzt, laut Auftrag).
7. Die `\todo`-Stellen zu ADR-042 bis -044, -049, -050 (Wortlaut nicht gesichtet) und zur Installationsart bleiben.

## 04_3_datenuebernahme.tex

### Änderungen

| Stelle | Vorher | Nachher | Grund |
|---|---|---|---|
| 4.3.1 | „Ausschlaggebend sind drei Punkte. Die Auswertung bleibt plattformunabhängig, sie bleibt …“ | „Ausschlaggebend sind die Plattformunabhängigkeit der Auswertung, ihre Testbarkeit ohne Messrechner und ein belegter Gleichstand …“ | Ankündigungssatz vor Trikolon (Muster 33/9); 04_3 hatte drei angekündigte Dreiergruppen. |
| 4.3.3 | „das Quadrat des Betragsspektrums liegt unter dem Autospektrum“ | „… überschreitet das Autospektrum nicht“ | Die Prüfung ist eine ≤-Bedingung (W2: AP/ABS² ≥ 1 mit Toleranz); „unter“ klang nach strikt kleiner. |
| 4.3.3 | „Die Prüfungen … umfassen insgesamt“ direkt nach „Die Bandwerte …“ und vor „Die Prüfungen belegen …“ | „Insgesamt umfassen die Prüfungen …“ | wiederholter Satzanfang (Lint: repeated_openers). |
| 4.3.3 Achsenfehler | „zeigt, dass die Absicherung notwendig war. … war zunächst … gedeutet worden … waren … fiel … blieben“ | Präsens: „Dass die Absicherung notwendig ist, zeigt …; Sie deutet …; … sind …; Der Fehler fällt am 2. November 2026 … auf; … bleiben“ | Tempus, Plusquamperfekt entfällt. |
| 4.3.4 Laden | Präteritum; „sieben Prüfungen waren nicht prüfbar“ | Präsens; „sieben Prüfungen enden mit „nicht prüfbar““; Datum 23.11.2026 ergänzt (aus der Tabelle und der Belegliste) | Tautologie „Prüfungen nicht prüfbar“; Datum stand nur in der Tabelle. |
| 4.3 Einleitung | „wie die Dekodierung abgesichert wurde“; „Er legt fest“ | „abgesichert ist“; „Er legt dar“ | Tempus; ein Abschnitt legt nichts fest. |

### Offene Befunde 04_3 (nicht geändert)

1. Zahlenreihe „(\num{6}, \num{7}, \num{4}, \num{1}, \num{17}, \num{35} und \num{3} je Prüfgruppe)“ in Ziffern belassen: Nach Duden zulässig in Reihen mit Zahlen über zwölf; ausgeschrieben wäre sie schwer lesbar. Entscheidung des Verfassers.
2. „Fachgrundlage“ (zweimal) und „das Skript liegt nicht im Repository“ verweisen auf interne Unterlagen, die zudem KI-gestützt entstanden sind; wie diese in der Thesis benannt werden, ist offen (nicht „des Verfassers“ schreiben).
3. Die beiden `\belegfehlt` (Compound File Binary) unverändert; der `\xrefoffen` ebenso.
4. `\SI{27}{\mega\byte}` (dezimal) neben `\SI{4}{\mebi\byte}` (binär): korrekt, aber `\mebi` braucht siunitx v3 (in der Vorlage prüfen).

## Sprachlicher Nachpass (humanizer-de, Formal) – Messung

| Datei | Preflight vorher | nachher | subject_initial_ratio vorher → nachher | Restbefunde Lint |
|---|---|---|---|---|
| 04_1 | low (abstraction_cluster) | low | 0,883 → 0,845 | abstraction_cluster (Fachwörter „Prozess“: False Positive) |
| 04_2 | low | low | 0,899 → 0,907 | negation_parallelism „kein S6 bis S8, kein S18 bis S20“, „keine Probe, kein laufender Durchgang“ (Tabelle/Bedingungsliste: False Positive) |
| 04_3 | **high** (repeated_openers 2, subject_initial 0,912, abstraction_cluster) | low | 0,912 → 0,906 | abstraction_cluster (False Positive) |

Verworfene Kandidaten: „Erstens/Zweitens/Drittens“ in 4.1.6 und 4.3.2 (tragen echte Gliederung); „Unter 0,9 liegen … Unter 0,5 liegen …“ (bewusste Parallele zweier Schwellen); subjektinitialer Rhythmus in 04_2 (nur mit Pass 4 zu behandeln, nicht beauftragt).

Kurzaudit: Keine Chatbot-Floskeln, keine Werbesprache, kein Marker-Vokabular. Verbleibende Tells: (1) Häufung von Hedge-Sätzen „… ist nicht getestet/nicht belegt“ am Absatzende in 04_2, inhaltlich nötig; (2) lange Listensätze in 04_2; (3) interne Kürzel und Code-Pfade (siehe offene Befunde). Trägt bereits: Belegtreue und saubere Trennung Gerät/Dokumentation/Simulator.

## Vorschläge Verzeichnisse (nicht eingepflegt)

Abkürzungen: ADR (Architecture Decision Record), ProgID (programmatischer Bezeichner), DCOM, OLE, SHA-256, MiB; ggf. „COM-Fake“ als Begriff im Glossar statt Abkürzung.
