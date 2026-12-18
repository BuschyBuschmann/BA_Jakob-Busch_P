# OPUS-C – Korrektur und Analyse (Inhalt, Stil, Form, KI-Muster)

Stand 2026-12-18 · Paket OPUS-C (Überarbeitung) · Agent `wissenschaftlicher-autor` (Opus)
Dateien: `03_4_anforderungen.tex`, `03_5_softwarekonzept.tex`, `04_6_versuchsaufbau.tex`, `05_5_bewertung.tex`
(alle als `% ROHFASSUNG (KI-unterstützt)` gekennzeichnet; Änderungen direkt in den Dateien, Backup unter
`/tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/`).


## Vorgehen

- Jede Datei vollständig gelesen, gegen die Belegdatei `*_belege.md` und stichprobenartig gegen die
  Primärunterlagen geprüft (Lastenheft, Nachverfolgungsmatrix, Laborbuch 2026-11-23 und 2026-12-03,
  `software/tests/test_importrichtung.py`, `05_4`, `04_2`, `04_4`).
- Querverweise und Zitierschlüssel statisch gegen alle `\label` in `thesis/*.tex` und `thesis/projekt/`
  geprüft: alle Verweise der vier Dateien zeigen auf existierende Labels; die Dateien enthalten keine
  Zitierbefehle.
- humanizer-de im Modus Formal: `humanizer_audit.py --file … --mode formal` für alle vier Dateien
  (Skripte vom Paket ausdrücklich erlaubt), danach manuelle Pässe 1, 2, 3 und 5 nach `patterns.md`.

Arbeitsstand: abgeschlossen. Alle Änderungen sind formal oder durch eine genannte Unterlage gedeckt;
`\belegfehlt`, `\xrefoffen`, `\todo` sind je Datei in gleicher Zahl erhalten (geprüft per Zählung gegen das
Backup); Zahlen außer den unten genannten sind unverändert (Token-Vergleich gegen das Backup).

## LaTeX

- Gesamtdokument `projekt/Preambel_main.tex` mit `pdflatex` zweimal übersetzt: 0 Fehler, keine
  `Float too large`- und keine `undefined`-Warnung mehr (vorher: `Float too large … by 19.9pt`, 05_5 Z. 136).
- Behebung: Tabelle `tab:bew-grenzen` (05_5) als `longtable` gesetzt, Inhalt unverändert.
- Durch die Vervollständigung der Importlisten wurde `tab:konzept-schichten` (03_5) zu hoch
  (Zwischenstand: `Float too large … by 62.9pt`); ebenfalls als `longtable` gesetzt, danach warnungsfrei.
- Hinweis: Der Lauf hat die Build-Artefakte unter `projekt/` (PDF, aux, log) neu erzeugt; der Ordner ist untracked.

## 03_4_anforderungen.tex

### Änderungen
| Nr. | Art | Vorher | Nachher | Grund/Beleg |
|---|---|---|---|---|
| 1 | Inhalt | „R-011 bis R-016 & Messung als Einstellungsdatei …; Warteschlange anlegen …“ | „R-010 bis R-016 …“ | Die Muss-Tabelle zählte nur 39 Muss-Kennungen; R-010 (Warteschlange anlegen, läuft automatisch) fehlte, obwohl die Zeile sie inhaltlich beschreibt und Tab. Übersicht zehn Warteschlangen-Muss nennt (LH R-010–R-019). |
| 2 | Inhalt | Quellen 2.11.: „Frequenzachse, Dämpfung, Zeitdaten, Prozesswarnung und Spektrumanzeige“ | „… Zeitdaten, Massenlinie, Prozesswarnung …“ | Widerspruch zur eigenen Änderungstabelle (3.11.: „… Massenlinie“) und LH-Änderungsprotokoll (R-057). |
| 3 | Inhalt/Klarheit | „sechs Vorgaben: …, Vergleich vor lokalem Koordinatensystem, recherchierte Ergänzungen“ | „…, zuerst Vergleich, danach lokales Koordinatensystem, danach recherchierte Ergänzungen“ | Liste ergab nur fünf Glieder für „sechs“; F4/F5/F6 sind Reihenfolgevorgaben (LB 2026-12-03_betreuergespraech-florian). |
| 4 | Stil (Präteritum) | „…; sie wurden mündlich gegeben.“ | „Die Betreuer geben ihre Vorgaben mündlich; sie liegen als Notizen des Verfassers vor.“ | Präsens, Aktiv (KONVENTIONEN). |
| 5 | Logik/Bezug | „… keiner eigenen Anforderung; die Frage … 16. Dezember … Sie stehen in Abschnitt …“ | Verweis auf `sec:erprobung-vorgaben` direkt an „Antworten“ gebunden, Satz zum 16.12. danach | „Sie“ bezog sich grammatisch auf den falschen Satz. |
| 6 | Klarheit | „Aufgeführt sind die 55 gültigen Anforderungen …“ (Tabellensumme 54) | „Das Lastenheft enthält 55 gültige Anforderungen …; Die Tabelle erfasst 54 davon. Die Anforderung … (R-054) …“ | Summe 40+4+10 = 54 widersprach scheinbar „55“; Zahl 54 ist die Tabellensumme. |
| 7 | Stil (Präteritum) | „Eine echte Messung mit Scan wurde … nicht durchgeführt“ | „… steht mit dieser Software noch aus“ | Präsens. |

### Offene inhaltliche Befunde (nicht geändert)
- **CMIF:** „Summen- und Indikatorfunktion CMIF“ übernimmt den Lastenheft-Wortlaut; CMIF steht üblicherweise für *Complex Mode Indicator Function*. Fachlich prüfen lassen (strukturdynamik-experte) und ggf. LH und Text korrigieren.
- **„Entscheidungspunkt nach der Machbarkeitsphase“** (R-054) ist für Leser nicht erklärt; Begriff aus dem Exposé/Planungsunterlagen. Verfasser sollte ihn erläutern oder umschreiben.
- **Terminologie R-023:** 03_4 nennt „Maximalfrequenz“, 04_2 und 05_5 „Bandbreite“ (LH: f_max). Einheitlich festlegen.
- **Abkürzungen** MAC, UFF, CMIF, PSV, H1/H2 erscheinen in Tabellen ohne Einführung in diesem Abschnitt; prüfen, ob sie vorher (Kap. 2/3) und im Abkürzungsverzeichnis eingeführt sind.
- **Quellentabelle 2.11.** nennt „Termin am Messrechner“, die Änderungstabelle führt dieselben Ergänzungen unter 3.11. (Datum der LH-Änderung). Sachlich korrekt, kann aber als Widerspruch gelesen werden; ggf. Fußnote.
- Stand der Soll-/Kann-Tabelle ist der Matrix-Stand vom 2026-12-17 (siehe Belegdatei Punkt 6); vor Abgabe nachziehen.

## 03_5_softwarekonzept.tex

### Änderungen
| Nr. | Art | Vorher | Nachher | Grund/Beleg |
|---|---|---|---|---|
| 1 | Inhalt | Sitzung „importiert nur“: „Domäne, Gerät, Ablauf, Protokoll, Persistenz, Benachrichtigung“ | + „Betriebssperre, Prozesserkennung“ | `test_importrichtung.py` `REGELN[SI]` enthält `sperre`, `psv_prozesse`. Spaltenkopf „importiert nur“ verlangt Vollständigkeit. |
| 2 | Inhalt | Skript: „Sitzung, Ablauf, Domäne, Protokoll, Zusammenbau“ | + „Konfiguration, Betriebssperre, Benachrichtigung“ | `REGELN[SK]` |
| 3 | Inhalt | Zusammenbau: „Sitzung, Gerät, Konfiguration (Ausnahme …)“ | + „Benachrichtigung, Prozesserkennung“ | `REGELN[ZB]` |
| 4 | Form | Tabelle `tab:konzept-schichten` in `table`/`tabularx` | `longtable`, Spaltenbreite 0,43 statt X | Float too large nach Nr. 1–3 |
| 5 | KI-Muster #33 (Signposting) | Fünf Sätze Ankündigung („Er nennt zuerst … dann … Danach folgen … Der Abschnitt endet mit …“) | Ein Satz mit Doppelpunkt-Aufzählung + Verweissatz | KONVENTIONEN: ein bis zwei Sätze Einleitung; Inhalt und Verweise vollständig erhalten. |
| 6 | Inhalt (Widerspruch zu 03_4) | „Die Ablage … ist laut Entscheidung vorläufig, weil die Benennung … noch geklärt werden sollte.“ | „Die Entscheidung zur Ablage ist als vorläufig gekennzeichnet, weil Benennung und Ablage … zu diesem Zeitpunkt … noch zu klären waren; die Benennung ist inzwischen festgelegt (R-026, Abschnitt 3.4.4).“ | LH O5 „Beantwortet (N6)“, R-026; der alte Satz suggerierte einen offenen Punkt. |
| 7 | Stil | „ob die Migration erfolgt ist, ist nicht geprüft“ | „ob das Skript inzwischen migriert ist, bleibt ungeprüft“ | Doppeltes „ist“. |
| 8 | Form | „steht in Abschnitt~\ref{a} und~\ref{b}“ | „Den Ablauf beschreiben die Abschnitte~\ref{a} und~\ref{b}.“ | Plural bei zwei Verweisen. |
| 9 | Inhalt/Logik | „Die Messung aus dem Skript ohne anwesende Person ersetzt die Bestätigung durch eine Person.“ | „Bei der Messung … entfällt die Bestätigung durch eine Person. An ihre Stelle treten die Maßnahmen in Tabelle …“ | Aussage war sachlich schief: Nicht die Messung, sondern die Schutzmaßnahmen ersetzen die Bestätigung (LH O13/R-081). |
| 10 | Stil | „Ist der Git-Stand … unbekannt, ist jede Messung … gesperrt; das ist gewollt …“ | „Bei unbekanntem Git-Stand … sperrt die Software jede Messung …“ | „ist“-Häufung, Aktiv. |

### Offene inhaltliche Befunde (nicht geändert)
- **Interne Unterlagen im Fließtext:** „Nach dem Umsetzungsbericht färbt eine Mutationsprobe …“ (Z. ~123), „Empfehlung der Entwurfsabwägung“ (Z. ~131), „laut Entscheidung vom 5. November 2026“ (Z. ~182). Die Formulierungen tragen den epistemischen Status (berichtet, nicht selbst nachvollzogen) – deshalb nicht gestrichen. Verfasser sollte entscheiden, ob er die Mutationsprobe selbst bestätigt (dann Hedge streichen) oder auf Anhang/ADR verweist.
- **Begründungen ADR-002 … 011** fehlen weiterhin (Belegdatei Punkt 1); der Satz „Der Verfasser hat … die Empfehlung … übernommen und keine eigene Begründung festgehalten“ ist ehrlich, liest sich in einer Thesis aber schwach. Eigene Begründungen nachtragen.
- **Tabelle Schichten:** Die Module `sperre`, `psv_prozesse`, `konfig` haben keine eigene Zeile; Darstellung `Gerät … importiert nur Domäne, Geräteschnittstelle` ist für `geraet` insgesamt (Regel: Domäne, `geraet`) eine Vereinfachung; `darstellung` darf zusätzlich `mpl_toolkits`. Verfasser entscheiden lassen, ob ergänzt wird.
- Humanizer-Audit meldet `abstraction_cluster` (Prozesse/Maßnahmen) und `negation_parallelism` („keine Probe, kein laufender Durchgang“): **verworfen**, beides Fachbegriffe bzw. Bedingungsliste.

## 04_6_versuchsaufbau.tex

### Änderungen
| Nr. | Art | Vorher | Nachher | Grund/Beleg |
|---|---|---|---|---|
| 1 | KI-Muster #24/#3 (Prozessartefakt) | „Aufbau und Parameter sind nur so angegeben, wie sie die Unterlagen des Verfassers belegen; fehlende Angaben sind markiert.“ | als LaTeX-Kommentar erhalten; Einleitung auf zwei Sätze zusammengezogen | Satz beschreibt die Rohfassung, nicht die Arbeit. |
| 2 | Form (interne Unterlagen) | Bildunterschriften „(Quelle: Laborbuch vom …; Versuchsplan …; Stand der Rohfassung)“ in vier Tabellen | Quellenangaben als `%`-Kommentar über `\caption` | KONVENTIONEN/Auftrag: keine internen Unterlagen im Text; Kopfkommentar der Datei behauptete das bereits. |
| 3 | Inhalt (irreführend) | „… im Test-`.set` vom 23.11.2026 ist „Inv.“ bei Ref1 angehakt“ | „…, dort ist Ref1 allerdings als Beschleunigung eingetragen“ | LB 2026-11-23 Z. 31 (B3: „Ref1 Beschleunigung … Inv. angehakt“); Belegdatei: kein Beleg für den Impedanzkopf-Aufbau. |
| 4 | Stil | „welcher Kanal gedreht ist, ist offen“ | „offen ist, welcher Kanal gedreht ist“ | „ist, ist“. |
| 5 | Form | „\SI{48}{\milli\metre} bis \SI{50}{\milli\metre}“ | „\SIrange{48}{50}{\milli\metre}“ | einheitlich mit 03_5. |
| 6 | Stil | „wie die Abweichung … zu bewerten ist, ist eine Frage an die Betreuer“ | „die Bewertung der Abweichung … ist als Frage an die Betreuer offen“ | „ist, ist“. |
| 7 | Form (Zahlen) | „komplex, 7 Mittelungen“; „…, 7)“; „10 Mittelungen“ | „sieben Mittelungen“ (2×); „zehn Mittelungen“ | Zahlen eins–zwölf ausschreiben. „7 bis 25“ in `\belegfehlt` belassen (Marker unverändert). |
| 8 | Form (Formel) | „$\Delta f = f_\mathrm{s}/N = …$“ | „… mit der Zahl $N$ der Abtastwerte je Block …“ | $N$ war nicht definiert. |
| 9 | Stil (Perfekt Passiv) | „Die Frequenzachse der Datei ist erst nach einem Fehler der Software richtig gelesen worden“ | „Die Software liest die Frequenzachse der Datei erst nach der Korrektur eines Fehlers richtig“ | Präsens, Aktiv; Sachverhalt gleich (05_4 `sec:fehler-achse`). |
| 10 | Inhalt | „am 23. November 2026 wird die Software nur gelesen und im Trockenlauf erprobt“ | „… nur im Lesemodus und im Trockenlauf erprobt (…), am 3. Dezember 2026 ohne echte Messung (Abschnitt `sec:erprobung-termin3`)“ | „Software wird gelesen“ war sachlich falsch; der dritte Termin fehlte (LB 2026-12-03_messrechner-skript-bandbreite: „Keine echte Messung“); 05_5 spricht von drei Terminen. |
| 11 | Form (interne Unterlagen) | „Ein Laborbucheintrag zu einer Durchführung der Schritte R bis T6 existiert nicht.“ | „Eine Durchführung der Schritte R bis T6 ist nicht dokumentiert.“ | gleiche Aussage ohne interne Unterlage. |
| 12 | KI-Muster #5/#62 (Schluss-Zusammenfassung) | „Der Abschnitt zeigt damit den Rahmen der Strukturtests: …“ | „Aufbau und Parameter der Strukturtests sind damit … belegt; die Messreihen selbst stehen aus.“ | Meta-Rahmung entfernt, Aussage gleich. |

### Offene inhaltliche Befunde (nicht geändert)
- **Versuchsplan** wird im Fließtext mehrfach genannt („Der Versuchsplan sieht vor …“). Nur zulässig, wenn er im Anhang steht; sonst umformulieren („Geplant ist …“).
- **„(Soll 1,5 mm)“** beim Abgleich: unklar, ob Herstellersoll, Grenzwert oder Annahme; Herkunft im Text nennen.
- **Index 0 mit 1,07·10⁻¹⁰ m** wird nicht kommentiert, obwohl die Bedeutung offen ist (LB 2026-11-23: Frage an Betreuer). Ein Halbsatz „Bedeutung offen“ wäre ehrlicher.
- Formales: `\autoref` und `[t]` hier, `Tabelle~\ref` und `[htbp]` in 03_4/03_5; `\glqq…\grqq` hier, „…“ in 03_x. Vor Abgabe vereinheitlichen.

## 05_5_bewertung.tex

### Änderungen
| Nr. | Art | Vorher | Nachher | Grund/Beleg |
|---|---|---|---|---|
| 1 | Form (Fehler) | `table`/`tabular` „Grenzen des Pakets“ → *Float too large* | `longtable`, Inhalt unverändert | Paketauftrag. |
| 2 | Form (interne Unterlagen) | Caption „Grenzen des Pakets nach Stand der Nachverfolgungsmatrix und der Erprobung (Stand nach …)“ | „Grenzen des Pakets (Stand nach den Abschnitten …)“; Matrix als Kommentar | Belegdatei behauptet bereits „Captions ohne interne Unterlagen“. |
| 3 | KI-Muster #24 (Prozessartefakt) | „liegen bis zum Stand dieser Rohfassung keine Messergebnisse vor“ | „liegen bislang keine Messergebnisse vor“ | Rohfassungsbezug gehört nicht in die Arbeit. |
| 4 | Form (interne Unterlagen) | „nennt die Tagesanalyse vom 2.11.2026 als Vorschlag“ | „ist seit dem ersten Termin am Messrechner am 2. November 2026 vorgeschlagen“ | gleiche Aussage ohne interne Unterlage. |
| 5 | KI-Muster #8 (Negations-Parallelismus, Cluster von vier „X, nicht Y“) | „Das ist ein Nachweis für …, nicht für die Wiederholbarkeit …“ | „Dieser Nachweis betrifft die Auswertung …; über die Wiederholbarkeit … sagt er nichts aus.“ | Abgrenzung inhaltlich erhalten, Muster gebrochen. |
| 6 | KI-Muster #8 | „betrifft deshalb die Ausführung der Reihe, nicht die Einrichtung des Aufbaus“ | „betrifft deshalb nur die Ausführung der Reihe“ | Vorsatz nennt die Einrichtung bereits. |
| 7 | Inhalt/Form | Caption Zeitvergleich mit verschachtelten Klammern und „Erfassung als Vorschlag des Verfassers“ | „Vorgeschlagener Rahmen des Zeitvergleichs …; automatisch erfasste Zeiten stammen aus dem Messprotokoll (R-020, …)“ + Kommentar „vom Verfasser zu bestätigen“ | Laut Belegdatei ist der Rahmen ein Vorschlag der Rohfassung, nicht belegt als Vorschlag des Verfassers; Zuschreibung entfernt. |
| 8 | Stil | „dieselbe Reihe von Parametern“ (neben „Reihen“) | „dieselben Parameter“ | Wortwiederholung. |
| 9 | Form | „\SI{5}{\percent} bis \SI{9}{\percent}“ | „\SIrange{5}{9}{\percent}“ | einheitlich. |
| 10 | Inhalt (missverständlich) | „Eine PCA-Auswertung steht nicht zur Verfügung.“ | „…, weil die Lizenz am Messrechner die Option nicht enthält (Abschnitt `sec:grenzen-psv`).“ | 05_4 Z. 71; ohne Grund las es sich als Mangel der eigenen Software. |
| 11 | Inhalt (Widerspruch) | „Zwei Fragen sind an die Betreuer gerichtet …: Amplitudengrenzen … und Bewertung der Abgleichswerte“ | „… unter anderem die Amplitudengrenzen der Anregung, die Laserregeln, die Prüflingsmasse und die Bewertung der Abgleichswerte (Abschnitte … und `sec:erprobung-vorgaben`)“ | 05_3 Z. 140, 03_4, 04_6 nennen zusätzlich Laserregeln und Prüflingsmasse als unbeantwortet. |

### Offene inhaltliche Befunde (nicht geändert)
- **„… führt eine Reihe ohne Eingabe je Messung aus, wie es Simulator und Trockenlauf zeigen“** (Z. ~111): Am Gerät ist laut LB 2026-11-23 ein Trockenlauf mit wechselnden Bandbreiten belegt; ob dabei eine *Reihe* mehrerer Messungen ohne Eingabe lief, geht aus den gelesenen Stellen nicht hervor. Prüfen oder auf „wie es der Simulator zeigt“ einschränken.
- **Bedingungen des Zeitvergleichs** („Für die Auslegung der Messung gelten folgende Bedingungen …“) sind laut Belegdatei ein Vorschlag, im Text aber als Festlegung formuliert. Verfasser bestätigen lassen oder als Vorschlag kennzeichnen.
- **„Insgesamt ist das Paket als Software verifiziert“**: starke Formulierung; gedeckt nur im Sinne von 5.1 (Tests gegen Simulator). Ggf. „gegen den Simulator verifiziert“.
- **„Messprotokoll je Messversuch“** (Tabelle) vs. „je Messung“ in 03_4 – 04_2 verwendet „Messversuch“ bewusst (auch fehlgeschlagene Versuche). Begriff beim ersten Auftreten erklären.
- **PCA** ist nicht als Abkürzung eingeführt (in keinem Thesis-Abschnitt definiert).
- Die Umfangsgrenze „Ansteuerung weiterer Hardware“ steht nicht in der Abgrenzungsliste von 03_4 (fünf Punkte); Exposé deckt sie. Listen abgleichen.

## Sprachlicher Nachpass (humanizer-de, Modus Formal)

- Skript `humanizer_audit.py` (erlaubt): Risiko vorher 03_4 *medium* (repeated_openers, subject_initial 0,97), übrige *low*; nachher alle *low*. Einzige Skriptbefunde (03_5) als Fachbegriff/Bedingungsliste verworfen.
- Pass 1 (Artefakte): Rohfassungs-/Prozessbezüge im Text (04_6 Einleitung, 05_5 „Stand dieser Rohfassung“, Captions mit Laborbuch/Matrix) entfernt bzw. in Kommentare verschoben.
- Pass 2 (Lexik): Muster #33 Signposting (03_5), „ist … ist“-Häufungen (vier Stellen). Kein KI-Markervokabular, keine Werbesprache gefunden.
- Pass 3 (Struktur): #8 Negations-Parallelismen in 05_5 (Cluster) an zwei von vier Stellen aufgelöst; die übrigen („prüfen die Logik …, nicht das Verhalten des Geräts“, „sie zeigt nicht, dass …“) tragen die zentrale epistemische Abgrenzung und bleiben. #5/#62 Schluss-Zusammenfassungen: Abschlusssätze sind laut KONVENTIONEN Pflicht; nur 04_6 umformuliert.
- Restbefund: hoher Anteil Subjekt-Erstsätze („Die … “) in allen vier Dateien; typisch für Sachprosa, Pass 4 (Rhythmus) nicht beauftragt, daher nicht bearbeitet.
- Insgesamt wirken die Texte wenig „KI-typisch“ im lexikalischen Sinn; auffällig sind eher die Belegnähe-Artefakte (Hedges wie „laut Entscheidung“, „nach dem Umsetzungsbericht“), die der Verfasser beim Überarbeiten in eigene Worte bringen sollte.
