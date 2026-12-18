# OPUS-A – Befunde Korrektur und Analyse (Kurzfassung, Abstract, Einleitung, Schluss)

Stand: 2026-12-18 · Paket OPUS-A (Überarbeitung, direkt editiert; Backup unter /tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/)
Status: abgeschlossen

## Vorgehen
- Alle vier Dateien und ihre Belegdateien vollständig gelesen; Zahlen, Daten, Anforderungs-IDs und Aussagen gegen die Quellabschnitte 03_4, 04_4, 05_1 bis 05_5 sowie `anforderungen/lastenheft.md` geprüft.
- Alle `\ref`/`\autoref`-Ziele gegen die Labels im Thesis-Verzeichnis geprüft: alle 36 Labels vorhanden (einschließlich `app:lastenheft`, `app:bedienung`, `app:protokolle`).
- KI-Muster: `humanizer_audit.py --mode formal` für die drei deutschen Dateien (Skriptausführung durch das Paket erlaubt), dazu Lektüre nach Pässen 1 bis 3 und 5 (Modus Formal). Skriptbefunde: Kurzfassung „negation_parallelism“ (Muster 8) liegt in einem LaTeX-Kommentar (falsch positiv); Kurzfassung „low_burstiness“/„subject_initial_cluster“ (mittleres Risiko, kein Combing im Modus Formal); Einleitung „stellt … dar“ (Muster 65, zwei Treffer, einer davon „Darstellung“, kein Cluster) und „formal_questions“ (die Leitfrage ist eine echte Inhaltsfrage, beibehalten); Schluss ohne Befund. Eingriffe nur lokal und proportional.
- Unverändert erhalten: alle `\belegfehlt`, `\todo`, `\xrefoffen`, Labels, Zahlen mit Einheiten, Anforderungs-IDs, Kopfkommentare.


## 00_kurzfassung.tex

### Änderungen
| # | Art | Vorher | Nachher | Grund |
|---|---|---|---|---|
| K1 | Inhalt (Präzision) | „An einer vorhandenen Messdatei stimmen … überein (nicht mit der PSV-Anzeige)“ | „An einem Messpunkt einer vorhandenen Messdatei … mit den PSV-Werten einer Vergleichsdatei überein; der Abgleich mit der Anzeige in PSV steht aus.“ | 05_2 Z. 42–46, 75: Vergleich nur an einem Punkt (Label 132); Klammer-Negation durch Aussage ersetzt |
| K2 | Inhalt (Präzision) | „Dämpfung … weicht um einige Prozent von der Peak-Anpassung von PSV ab“ | „… liegt um einige Prozent über dem Wert der Peak-Anpassung von PSV“ | 05_2 Z. 42: +8,8 % und +5,0 %, Richtung belegt; eigener Satz statt Semikolonkette |
| K3 | Inhalt (Präzision) | „Trockenläufe der Warteschlange und die Skriptanbindung bestätigt“ | „Trockenläufe der Warteschlange und der Skriptanbindung“ | 05_3 Z. 124: Skriptanbindung nur im Trockenlauf bestätigt |
| K4 | Terminologie | „bis zur Klärung der Laserregeln und des Amplitudenlimits gesperrt“ | „bleibt gesperrt, bis Amplitudengrenzen und Laserregeln geklärt sind“ | einheitlich mit 05_3 Z. 138 und Kap. 6 („Amplitudengrenzen“) |
| K5 | Stil | „analysiert … lesend am Messrechner und legt die Anforderungen in einem Lastenheft fest“ | „Zunächst analysiert die Arbeit … durch lesenden Zugriff am Messrechner; die Anforderungen hält ein Lastenheft fest.“ | „lesend“ unidiomatisch; Satzanfang variiert (Skriptbefund subject_initial 0,94) |
| K6 | Stil | „Das Paket entsteht in Schichten, die … getestet werden“ | „Das Paket ist in Schichten aufgebaut, die sich … testen lassen“ | „entsteht in Schichten“ schief; gleichlautend mit Kap. 6 |
| K7 | Form | „Mess-Warteschlange“ | „Messwarteschlange“ | Schreibweise des Schlagworts; Komposita ohne Bindestrich |

### Offene Befunde (nicht gelöst)
- Die Kurzfassung führt „COM“ nicht aus. Für eine eigenständig lesbare Kurzfassung ggf. „COM-Schnittstelle (Component Object Model)“ – Entscheidung des Verfassers (Kurzfassung ohne Abkürzungsverzeichnis-Bezug).
- „Peak-Anpassung“ (Kurzfassung, 02, 03_3, 04_4, 05_x) und „Peak-Fit“ (05_2, Kap. 6 nicht betroffen) stehen in der Arbeit nebeneinander; eine Vereinheitlichung betrifft andere Kapitel und ist nicht Teil dieses Pakets.
- „Mess-Warteschlange“ steht weiterhin in `03_4_anforderungen.tex` (nicht geändert, außerhalb des Pakets).
- Die Kurzfassung hat nach den Änderungen 19 Sätze; Seitenlänge (höchstens eine Seite) erst nach Kompilieren prüfbar.


## 00_abstract_en.tex

### Änderungen (inhaltsgleich zu K1–K4 gehalten)
| # | Vorher | Nachher | Grund |
|---|---|---|---|
| A1 | „it fixes the requirements in a requirements specification“ | „it defines the requirements …“ | „fix“ im Sinn von „festlegen“ missverständlich |
| A2 | „layers that are tested without the device“ | „layers that can be tested without the device“ | wie K6 |
| A3 | „For an existing measurement file, its own spectra … (not with the PSV display); the damping of its own mode fit deviates … by a few percent.“ | „At one point of an existing measurement file, the spectra and the transfer function computed by the package agree with the PSV values of a comparison file; a check against the PSV display is still pending. The damping from the package's mode fit lies a few percent above the value of the PSV peak fit.“ | „its own“ bezog sich grammatisch auf die Datei; wie K1, K2 |
| A4 | „the connection to PSV, reading of settings, dry runs of the queue and the script interface are confirmed“ | „connecting to PSV, reading settings, and dry runs of the queue and of the script interface are confirmed“ | wie K3; parallele Reihung |
| A5 | „excitation is blocked until the laser rules and the amplitude limit are clarified“ | „excitation remains disabled until the amplitude limits and the laser rules are clarified“ | wie K4 |
| A6 | „The proof on a real structural test and the comparison of the time effort …“ | „A demonstration in a real structural test and a comparison of the time required for manual and automated measurement series …“ | „proof on“ und „time effort“ sind Germanismen |

### Offene Befunde
- „laser rules“ ist eine wörtliche Übersetzung von „Laserregeln“; was genau gemeint ist (z. B. Laserschutz), ist in den Unterlagen nicht festgehalten, daher nicht präzisiert.
- Englische Fachbegriffe („measurement queue“, „operating deflection shape“, „peak fit“) bleiben ohne Quellenabgleich (siehe Belegdatei).
- Kein Skriptlauf für den englischen Text (Skill ist auf Deutsch ausgelegt); nur Lektüre.


## 01_einleitung.tex

### Änderungen
| # | Art | Vorher | Nachher | Grund |
|---|---|---|---|---|
| E1 | Inhalt (Logik) | „Daraus ergeben sich vier Einschränkungen:“ | „Dieser Ablauf hat vier Einschränkungen:“ | Die vierte Einschränkung (Auswertung nur mit PSV-Funktionen) folgt nicht aus dem manuellen Messablauf; „Daraus“ behauptete eine Ableitung |
| E2 | Terminologie | „ordnet diese Lücken in den Stand der Technik ein“ | „ordnet diese Einschränkungen …“ | gleicher Gegenstand, gleicher Begriff wie in der Aufzählung |
| E3 | Stil/Grammatik | „Grundlagen bereit, soweit sie Auswertung und Fehlerquellen brauchen“ | „Grundlagen bereit, die Auswertung und Fehlerbetrachtung benötigen“ | Bezug von „sie“ mehrdeutig; Fehlerquellen „brauchen“ keine Grundlagen |
| E4 | Form (Querverweise) | „Bedienungsanleitung, Lastenheft und Versuchsprotokolle stehen im Anhang.“ | „Der Anhang enthält die Bedienungsanleitung (Anhang~\ref{app:bedienung}), das Lastenheft (Anhang~\ref{app:lastenheft}) und die Versuchsprotokolle (Anhang~\ref{app:protokolle}).“ | Die Anhänge tragen inzwischen Labels (`projekt/APPENDIX/anhang_a–c.tex`); Belegdatei-Hinweis „nicht per \ref verlinkt“ damit überholt |

### Offene Befunde (nicht gelöst)
- **Abkürzung COM:** Erstes Auftreten im Fließtext der Arbeit ist hier (Z. 46, Leitfrage), ausgeschrieben wird sie erst in Kap. 2 (`02_stand_der_technik.tex` Z. 108) und 04_1. Das Glossar definiert `\newacronym{COM}…`; Empfehlung: im Text `\gls{COM}` verwenden, dann übernimmt das Paket die Erstausschreibung. Nicht geändert, weil die Leitfrage mit `\belegfehlt` markiert ist und die Umstellung auf `\gls` kapitelübergreifend ist.
- **Interne Unterlagen im Fließtext:** „Die Ausschreibung nennt als Ziel …“ (Z. 42) und „nach den Angaben des Verfassers“ (Z. 23) verweisen auf nicht veröffentlichte Unterlagen. Ob die Ausschreibung zitierfähig ist (z. B. als Anhang oder `@misc`), klärt der Verfasser; die Angabe des Verfassers ist bereits mit `\belegfehlt` markiert.
- „bis zum Stand dieser Fassung“ (Z. 77) ist Entwurfssprache; vor Abgabe durch den Endstand ersetzen.
- Die Abgrenzung wiederholt dreimal „… ist nicht Teil der Arbeit“; als Aufzählung im Formalregister vertretbar, daher nicht umgeschrieben (Verfasserentscheidung).
- „Daten in Python … erwünscht“ (Z. 31): wer es wünscht, bleibt offen (laut Exposé der Verfasser bzw. das Institut); nicht ergänzt, da nicht belegt.
- Teilziel-Tabelle Z. 63: die Zuordnung „Abschnitte versuchsaufbau, verifikation-software bis bewertung“ ist plausibel, aber als Gewichtung Vorschlag (siehe Belegdatei).


## 06_schluss.tex

### Änderungen
| # | Art | Vorher | Nachher | Grund |
|---|---|---|---|---|
| S1 | Inhalt (Fehler) | Tab. `tab:ausblick-offen`, UI-38: „die Animation erfüllt die Anforderung an die Reaktionszeit nicht; ein Maßstab für die Zeit fehlt“ | „Animation bei der Sichtprüfung nicht bestanden (Wiedergabe ruckelt leicht, Beschriftungen überlappen); Teil über Remotedesktop offen; Maßstab für die Reaktionszeit fehlt; …“ | UI-38 ist eine Sichtprüfung (05_3 Z. 82, 04_5 Z. 322, 05_5 Z. 129); eine Anforderung an die Reaktionszeit gibt es gerade nicht (05_5 Z. 142 `\belegfehlt`). Alte Fassung widersprach den Quellen |
| S2 | Inhalt (Präzision) | „Ein Kontrollversuch zur Polarität am Impedanzkopf …“ | „Ein Kontrollversuch zur Polarität von Ref1 und Ref2 …“ | 05_4 Z. 79: Ursache offen (Impedanzkopf, Einstellung „Inv.“ oder Verkabelung); die alte Fassung legte sich auf den Impedanzkopf fest |
| S3 | Inhalt (Präzision) | „die Daten gelten nur für einen Prüfling …“ | „Daten liegen nur für einen Prüfling … vor“ | Wortlaut 05_5 Z. 132; „gelten“ verschob die Aussage |
| S4 | Inhalt (Status) | „die Anregung aus dem Skript …, die nach der Festlegung der Grenzen folgt“ | „…; sie ist bis zur Festlegung der Grenzen zurückgestellt.“ | „folgt“ war eine Zusage; belegt ist nur „zurückgestellt“ (Belegdatei, Matrix R-081) |
| S5 | Inhalt (Status) | „sowie die gestufte weitergehende Auswertung bis zur Modalanalyse (R-054)“ (in Satzkette) | „Die gestufte weitergehende Auswertung (R-054) lässt sich bis zur Modalanalyse ausbauen.“ | Matrix führt R-054 als „in Arbeit“ (Plausibilität, Vergleich umgesetzt); keine Aussage „offen“; Satzkette mit drei Relativsätzen aufgelöst |
| S6 | Form (Tempus) | „Der eigene Leser nahm … an“; „hatte ihn nicht erkannt“; „keine echte Messung stattfand“; „erstellen sollte“; „ob das Ziel erreicht wurde“ | „nimmt … an“; „von der Verifikation ohne Gerät nicht erkannt“; „vorliegt“; „erstellen soll“; „ob das Ziel erreicht ist“ | KONVENTIONEN: durchgängig Präsens |
| S7 | Form (Modus) | „Sie würde zugleich … ermöglichen“; „Die Betreuer müssten … festlegen“; „würden die Auswertung absichern“ | „Mit ihr lassen sich auch … durchführen“; „Akzeptanzgrenzen … haben die Betreuer bisher nicht genannt; sie sind vorher festzulegen“; „sichern die Auswertung zusätzlich ab“ | KONVENTIONEN: Indikativ |
| S8 | Form (Überschriften) | `\subsection*{Was wurde gemacht}`, `\subsection*{Wurde das Ziel erreicht}` | `\subsection*{Vorgehen}`, `\subsection*{Zielerreichung}` | Fragen der Vorlage sind Orientierungshilfen (CHAPTERS_CONTENT/06_conclusion.tex), keine Überschriften; Fragezeichen fehlten zudem |
| S9 | Form (interne Unterlage) | „(Zahl laut Laborbuch vom 17.\,12.\,2026)“ | „(Lauf vom 17.\,12.\,2026)“ | keine internen Unterlagen im Text |
| S10 | KI-Muster (Pass 1, Meta-Beteuerung) | „…; ein Ergebnis, das dort nicht belegt ist, steht auch hier nicht.“ | entfernt; Satz endet nach „wieder.“ | Selbstversicherung ohne Inhalt; die Bindung an Kap. 5 bleibt im Satz erhalten |
| S11 | Stil | „Die Erprobung am Messrechner deckt die Frequenzachse als Fehler auf“ | „Bei der Erprobung am Messrechner zeigt sich ein Fehler der Frequenzachse“ | die Achse ist nicht der Fehler, sondern fehlerhaft |
| S12 | Stil | „das das 3D-Laser-Doppler-Vibrometer über PSV … ansteuert“; „lesend am Messrechner“; „ist nicht durchgeführt und hat keine Ergebnisse“ | „das über PSV … das 3D-Laser-Doppler-Vibrometer ansteuert“; „durch lesenden Zugriff“; „ist nicht durchgeführt“ | „das das“, unidiomatisch, Redundanz |
| S13 | Terminologie | „Laserregeln und des Amplitudenlimits“; „Mess-Warteschlange“; „Tabelle~\ref{tab:bew-grenzen}“ | „Amplitudengrenzen und Laserregeln“; „Messwarteschlange“; „\autoref{tab:bew-grenzen}“ | einheitlich mit 05_3 und dem übrigen Kapitel |
| S14 | Struktur | Satz zur Übertragbarkeit (andere Prüflinge/Lagerungen) stand nach dem `\todo` zur Weiterverwendung | vor die Aussage zur Weiterverwendung gestellt | Absatz endet mit dem offenen Punkt und dem `\todo`; kein Wortlaut geändert |

### Offene Befunde (nicht gelöst)
- **Zielerreichung (`\todo`)** bleibt Aufgabe des Verfassers; der Text darunter formuliert bereits eine Bewertung („Als Software ist das Paket funktional vorhanden …“), die nach Festlegung durch den Verfasser zu prüfen ist.
- **„55 gültige Anforderungen“:** „gültig“ wird erst in 03_4 Z. 72 erklärt (ohne Sammelanforderung und gestrichene Anforderung). Für das Schlusskapitel verständlich, ggf. Verweis ergänzen.
- **„an drei Terminen am Messrechner erprobt“:** Am ersten Termin (2.11.) war keine Erprobung gegen PSV möglich (05_3 Z. 52). Aussage formal korrekt, aber leicht überzeichnend; Vorschlag: „an drei Terminen, davon zwei mit Anbindung an PSV“. Nicht geändert (Verfasserentscheidung).
- **Tabelle Hauptergebnisse, Zeile Verifikation:** „kein neuer Lauf für diese Arbeit“ ist missverständlich (der Lauf vom 17.12. gehört zur Arbeit); gemeint ist wohl „kein erneuter Lauf für diese Fassung“. Nicht geändert, weil die Absicht nicht belegt ist.
- **Forschungsbedarf über das Paket hinaus** (Leitfrage der Vorlage) fehlt bewusst (Belegdatei Punkt 4).
- Belegdatei `01_einleitung_belege.md` („Anhangsbezeichnung nicht per \ref verlinkt“) ist durch E4 überholt; `06_schluss_belege.md` nennt die alten Überschriften nicht, keine Anpassung nötig. Belegdateien wurden nicht geändert (außerhalb des Änderungsauftrags).

## KI-Muster: Ergebnis des Nachpasses
- Pass 1 (Artefakte/Evidenz): eine Meta-Beteuerung entfernt (S10); sonst keine Chat-Artefakte, keine Füllformeln.
- Pass 2 (Lexik): keine Werbe- oder Signalwörter („entscheidend“, „maßgeblich“, „nahtlos“ o. ä.) gefunden; Kandidat „stellt … dar“ (Muster 65) verworfen, da Fachbedeutung „anzeigen“.
- Pass 3 (Struktur/Figuren): Negations-Klammer „(nicht mit der PSV-Anzeige)“ in Aussage umgeformt (K1/A3); Ausgleichsfigur „X prüft den Code gegen die Festlegung, nicht die Festlegung gegen das Gerät“ (Kap. 6) beibehalten, weil sie die Kernaussage aus 05_4 wörtlich trägt; Fragen als Überschriften ersetzt (S8).
- Pass 5 (Selbst-Audit, Skriptlauf nach Änderung): Einleitung niedrig (Score 1, unverändert falsch positiv), Schluss niedrig (Score 0), Kurzfassung mittel (Score 3: geringe Satzlängenvarianz 0,34, Subjekt am Satzanfang 0,90 statt 0,94). Für eine Kurzfassung mit gleichförmigen Aussagesätzen typisch; im Modus Formal kein Combing, daher kein weiterer Eingriff.
- Keine neuen Fakten, Zahlen, Quellen oder Ich-Aussagen; alle `\todo`/`\belegfehlt`/`\xrefoffen` unverändert (per Diff gegen Backup geprüft).

## LaTeX-Prüfung
Nicht kompiliert. Statisch: Klammern und `\begin`/`\end` in allen vier Dateien ausgeglichen; alle Verweisziele (inkl. der drei neuen `app:`-Verweise) existieren.

