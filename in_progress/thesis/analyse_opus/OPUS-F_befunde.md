# OPUS-F – Befunde Korrektur und Analyse Kapitel 5.1 bis 5.4 (Stand 2026-12-18, laufend ergänzt)

Paket OPUS-F (Überarbeitung, wissenschaftlicher-autor). Dateien unter `in_progress/thesis/`.
Backup der Ausgangsstände: `/tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/`.
Status: abgeschlossen (siehe Ende).

## Methode

- Jede Datei vollständig gelesen; zentrale Aussagen gegen die Primärunterlagen gehalten (LB 2026-11-02_messrechner-erster-termin, 2026-11-02_k-achse-frequenzachse, 2026-11-23_messrechner-com-trockenlauf, 2026-12-03_messrechner-skript-bandbreite, 2026-12-17_a8-r024-achsenabgleich, M8/M9-Einträge; `versuche/2026-11-02_prototyp/ergebnisse_7b.md`; `versuche/2026-11-23_messrechner/messungen/animation_lokal.md`; Nachverfolgung R-001, R-003a/b, R-010, R-011, R-016, R-017, R-023, R-080; `literatur.bib` polytec2022psvhandbuch; Suche `mark.hardware` in `software/tests/`).
- Alle `\ref`/`\autoref` gegen vorhandene `\label` geprüft: alle 20 Ziele existieren (auch `tab:ausw-annahmen`, `sec:com-analyse`, `sec:auswertung-darstellung` in Kapitel 4). Einziger Zitierschlüssel `polytec2022psvhandbuch` (Prüfstand volltext teilweise, S. 9-11 am PDF gegengelesen) – passt.
- humanizer-de Modus Formal: `humanizer_audit.py --mode formal` je Datei (Skripte laut Paket erlaubt). Ergebnis vor der Bearbeitung: 05_1 Risiko low (1 Treffer Konnektordichte, 1 Partikel „ohnehin“ – Inhalt einer Begründung, verworfen); 05_2, 05_3, 05_4 Risiko low, 0 Treffer. Kein Combing, keine Umschreibung des Rhythmus. Manuelle Pässe 1–3 und 5 nach `patterns.md`; Eingriffe nur bei konkreten Mustern.
- Nicht kompiliert; statische Prüfung.

## 05_4_fehler_grenzen.tex

### Änderungen
| # | Art | Vorher | Nachher | Begründung |
|---|---|---|---|---|
| 4-1 | Inhalt/Form | „… \SI{0,625}{\hertz} bis \SI{1000}{\hertz} bei 1600 Linien (Faktor~2,5)“ | „Faktor~2,5“ direkt hinter $\Delta f$-Vergleich | Faktor bezieht sich auf $\Delta f$, nicht auf die Linienzahl |
| 4-2 | Begriff (Muster 60) | „Die Abtastrate der Datei …“ | „Die Abtastfrequenz der Datei …“ | Gleiche Größe hieß im selben Absatz Abtastrate und Abtastfrequenz $f_\mathrm{s}$ |
| 4-3 | Stil (Dopplung) | „Falsch ist die Deutung … als Bandbreite statt als Abtastfrequenz.“ + „Das Feld enthält nach der Prüfung die Abtastfrequenz, nicht die Bandbreite.“ | „Der Leser deutet das zugehörige Feld … als Bandbreite; nach der Prüfung enthält es die Abtastfrequenz.“ | Zwei Sätze mit derselben Aussage zusammengeführt, Inhalt vollständig erhalten |
| 4-4 | Grammatik | „Aus einem Satzfeld … wird die Achse abgeleitet, die zunächst nur als plausibel belegt ist, und dennoch … übernommen.“ | „Die Achse wird aus einem Satzfeld … abgeleitet, ist damit nur als plausibel belegt und wird dennoch … übernommen.“ | Subjektwechsel/Relativsatzbezug war uneindeutig |
| 4-5 | Inhalt (Präzision) | „Dass die Annahme erst am Gerät auffällt“ | „… erst am Messrechner beim Vergleich mit PSV auffällt“ | Entdeckt beim Dateivergleich mit PSV am Messrechner (LB 2026-11-02), nicht in einer Gerätemessung |
| 4-6 | Inhalt | Tabelle „behoben durch Anschluss der Köpfe“ | „… und Neustart des Rechners“ | LB 23.11.: „Abhilfe Neustart nach Anschluss“ |
| 4-7 | Inhalt (nicht stärker als belegt) | „… dass PSV einen nicht zulässigen Wert still durch den bisherigen ersetzt hatte.“ | „… dass PSV den nicht zulässigen Wert \SI{5600}{\hertz} still nicht übernimmt und \SI{5000}{\hertz} zurückmeldet.“ | Beleg sagt „nicht übernommen, zurückgelesen 5000 Hz“; „ersetzt“ deutet einen aktiven Vorgang |
| 4-8 | Tempus | „lag“, „lieferte“, „diente“; „sie sind Fragen an den Betreuer“ | „liegt“, „liefert“, „dient“; „sind offen und als Fragen an den Betreuer gerichtet“ | Präsens laut KONVENTIONEN |
| 4-9 | Inhalt/Konsistenz | „um \SI{+5}{\percent} bis \SI{+9}{\percent}“ | „um \SI{+8,8}{\percent} und \SI{+5,0}{\percent} … (Abschnitt~\ref{sec:val-spitzen})“ | Gleiche Werte wie in 5.2 und `ergebnisse_7b.md`; vorher gerundete Spanne aus dem LB |
| 4-10 | Inhalt | „(Annahme M11 offen)“; „reichen nicht, eine Toleranz festzulegen“ | „(Annahme M11 nur teilweise geprüft)“; „reichen nicht, um …“ | `ergebnisse_7b.md`: M11 „teilweise“; Infinitivkonstruktion |
| 4-11 | Begriff (Muster 60) | „Die Fakes bilden …“ | „Der COM-Fake bildet …“ | 5.1 nennt durchgehend „COM-Fake“ (Singular) |
| 4-12 | Muster 5/62 | „Der Abschnitt zeigt den Stand: Behoben …“ | „Behoben und am Gerät bestätigt sind damit …“ | Meta-Ankündigung vor Schlusssatz entfernt |

### Offene Befunde
- **[mittel] PCA:** Abkürzung nicht eingeführt; Zusammenhang zur Grenze „Auswertung gegenüber PSV“ bleibt im Text unklar. Langform und Bedeutung nicht im Beleg; vom Verfasser zu ergänzen.
- **[mittel] Schlusssatz:** „(3.\,12.)“ steht am Ende der Aufzählung, die COM-Anbindung ist aber am 23.11. bestätigt (Nachverfolgung R-001). Vorschlag: Datum je Punkt oder Datum streichen.
- **[niedrig] Tabellenkopf „Quelle: Laborbuch …“** in Bildunterschrift: interne Unterlage; siehe übergreifender Befund Ü-1.
- **[niedrig]** „Kontrollversuch D2“, „UI-38“: interne Kennungen ohne Einführung im Text (UI-38 in der Tabelle erklärt, D2 nicht).
- **[niedrig]** `\SI{1,600 \pm 0,017}{\second}` setzt siunitx mit Unsicherheitsangabe voraus; beim Kompilieren prüfen.

## 05_3_erprobung_messrechner.tex

Inhaltlich gegen LB 2026-11-02, 2026-11-23, 2026-12-03, `animation_lokal.md` und Nachverfolgung geprüft: alle Zahlen der drei Tabellen (318 Zugriffe, 153 Messpunkte, 1,499/1,527 mm, 38 Stufen, Rückgabewert 1 usw.) stimmen mit den Belegen überein. Nicht bestätigte Punkte (Messen, Anregung, Achsenabgleich nach Scan, Nachweis-.set) bleiben unverändert als nicht bestätigt gekennzeichnet; keine Aussage wurde verstärkt.

### Änderungen
| # | Art | Vorher | Nachher | Begründung |
|---|---|---|---|---|
| 3-1 | Tempus/Füllwort | „was … tatsächlich ausgeführt und bestätigt wurde“ | „welche Prüfungen … am Messrechner laufen und welche davon bestätigt sind“ | Präsens; „tatsächlich“ ohne Funktion |
| 3-2 | Doppelung | „hält das Laborbuch fest: … ist laut Laborbuch richtig montiert“ | „Zum Versuchsaufbau hält das Laborbuch fest: … ist richtig montiert“ | Zuschreibung gilt für den ganzen Satz; doppeltes „Laborbuch“ entfernt, Vorbehalt bleibt |
| 3-3 | Form/Inhalt | „\SI{800}{Linien} … Magnitude-Mittelung über zehn Messungen“ | „\num{800} Linien … Mittelungsart Magnitude mit Anzahl~10“ | „Linien“ ist keine siunitx-Einheit; LB nennt „Mittelung Magnitude 10“ (Mittelungsanzahl), nicht „zehn Messungen“ |
| 3-4 | Inhalt (Eindeutigkeit) | „Die Animation wird … lokal bei \SI{105}{\hertz} gemessen (… \SI{98,0}{\milli\second} vereinfacht)“ | „Für die Animation bei \SI{105}{\hertz} werden … die Zeichenzeiten gemessen (… mit vereinfachten Achsen)“ | 105 Hz ist die animierte Frequenz (`frequenz_hz: 105,000`), nicht eine Messfrequenz |
| 3-5 | Interne Unterlage im Fließtext | „(Versuchsordner, \texttt{animation\_lokal.md})“, „(Prüfanleitung unter \texttt{software/docs/})“ | als LaTeX-Kommentar `% Quelle: …` | Vorgabe: keine internen Unterlagen im Fließtext; Beleg bleibt im Quelltext erhalten |
| 3-6 | Tempus/Muster 8 | „Nicht durchgeführt wurden …“; „Der Versuchsplan … existiert; ein Laborbucheintrag zu einer Durchführung existiert nicht.“ | „Nicht durchgeführt sind …“; „Für den Prüfdateien-Versuch liegt ein Versuchsplan vor; eine Durchführung ist nicht dokumentiert.“ | Präsens; symmetrische „existiert/existiert nicht“-Figur aufgelöst; Aussage gleich |
| 3-7 | Muster 33/62 | „Der Abschnitt schließt: Die Erprobung … bestätigt …“ | „Die Erprobung … bestätigt damit …“ | Meta-Ankündigung entfernt; Abschlusssatz inhaltlich unverändert |

### Offene Befunde
- **[hoch] Widerspruch Nachverfolgung ↔ Laborbuch (R-080):** Die Matrix nennt „Trockenlauf und Nur lesen aus dem Skript“ am Gerät bestätigt; LB 2026-12-03 belegt Nur lesen nur über die Oberfläche (Abschnitt 0). Der Text folgt dem Laborbuch (richtig). Matrix vom Orchestrator korrigieren lassen.
- **[mittel] „Bis zum Stand dieser Rohfassung …“ (Absatz 1):** Entstehungs-Artefakt (Muster 19). Vor Abgabe durch Stichtag ersetzen, z. B. „Bis zum [Datum]“; Datum vom Verfasser.
- **[mittel] Tabellenkopf „Quelle: Laborbuch …“ und „Laborbuch“ im Fließtext:** siehe Ü-1.
- **[niedrig] Interne Kennungen** T1, T2, T4–T6, W1/W2, M7, UI-38 ohne Einführung (UI-38 in der Tabelle erklärt). Vorschlag: Kennungen in Fußnote oder Anhang erklären oder durch Beschreibungen ersetzen.
- **[niedrig]** Tabelle 23.11., Zeile Erkundung: Bewertung „vom Verfasser nicht gesondert bewertet“ korrekt (LB-Spalte „Bestätigt“ leer) – bitte so belassen.
- **[niedrig]** „Trockenlauf“ und „Nur lesen“ werden in Tabelle~\ref{tab:erprobung-termine} verwendet, aber erst danach definiert. Vorschlag: Definition vor die Tabelle ziehen (nicht geändert, weil Umstellung über Gleitumgebung hinweg).

## 05_2_validierung_psv_rohfassung.tex

Inhaltlich gegen `ergebnisse_7b.md` (M1, M4, M10, M11, B-1-Zeile) und LB 2026-11-02 geprüft: 5,8·10⁻⁸, 9,3·10⁻⁷, 50,4776/50,48 mm/s/N, 160,7/247,7 Hz, 160,563/247,669 Hz, +8,8 %/+5,0 % stimmen. Die Aussagen bleiben auf eine Datei und einen Punkt (Label 132) beschränkt; nichts verstärkt.

### Änderungen
| # | Art | Vorher | Nachher | Begründung |
|---|---|---|---|---|
| 2-1 | Begriff (Muster 60) | „Peak-Fit von PSV“ (zweimal) | „Peak-Anpassung von PSV“ | Derselbe PSV-Vorgang hieß in 5.2 und 5.4 abwechselnd Peak-Fit und Peak-Anpassung; „Peak-Anpassung“ ist der Begriff aus Handbuch und Laborbuch |
| 2-2 | Tempus | „wurden am Messrechner abgelesen“ | „werden … abgelesen“ | Präsens |
| 2-3 | Interne Unterlage | „für die der Prüfbericht keinen Ort nennt“; „(Herkunft laut Prüfbericht: …)“; „(…, Fachgrundlage FG-02)“ | „deren Ort nicht dokumentiert ist“; „(Herkunft: …)“; FG-02 als Kommentar `% Beleg float32-Rundung: …` | Keine internen Unterlagen im Fließtext; Aussage und Beleg erhalten |
| 2-4 | Satzbau | „Für Annahme M10 (…), am Messrechner bestätigt, ergibt das Band …“ | „Unter Annahme M10 (…), die am Messrechner bestätigt ist, ergibt …“ | Eingeschobenes Partizip ohne Bezugswort |
| 2-5 | Inhalt | „(Annahme M11 offen)“ | „(Annahme M11 nur teilweise geprüft)“ | `ergebnisse_7b.md`: M11 „teilweise“; jetzt gleich in 5.2 und 5.4 |
| 2-6 | Muster 5 | „Zusammengefasst ist der Datenweg … belegt, die Bandnorm gegen die PSV-Anzeige; …“ | „Belegt sind damit der Datenweg … und die Bandnorm gegen die PSV-Anzeige; …“ | Formelhafte Zusammenfassungs-Eröffnung ersetzt; Inhalt gleich |

### Offene Befunde
- **[mittel] Kennzeichen-Kriterium:** Text und FG-02 nennen $B/\Delta f < 3$ (Werte 0,89 und 1,44); `ergebnisse_7b.md` M11 schreibt „B < Δf“, was für 1,44 nicht zutrifft. Text ist konsistent mit FG-02; den Prüfbericht ggf. korrigieren (nicht Teil dieses Pakets).
- **[mittel] Dateiname:** `05_2_validierung_psv_rohfassung.tex` trägt als einzige Datei des Kapitels „rohfassung“ im Namen; Einbindung in die Hauptdatei prüfen.
- **[niedrig]** `tabularx` wird benutzt (Tabelle `tab:ausw-stand`), steht aber nicht im Kopfkommentar als benötigtes Paket.
- **[niedrig]** Absatz 1 ist mit neun Sätzen sehr dicht (Ort, Rollen, Begriffe, Kürzel). Vorschlag für den Verfasser: Begriffsdefinitionen (Golden File, PSV-Anzeige, Referenzfälle) als kurze Tabelle oder eigenen Absatz.
- **[niedrig]** Auflagen des Re-Gutachtens vom 16.12. weiter nicht im Wortlaut protokolliert (siehe Belegdatei).

## 05_1_verifikation_software.tex

Inhaltlich geprüft: Testläufe, Abdeckungswerte und Mutationsproben gegen die Belegtabelle und die Einträge A8, M8, M9 (Wortlaut stimmt); Gerätetermine gegen LB 23.11. und 03.12.; Nachverfolgung R-016, R-017, R-003a, R-023; RF-F1 gegen FG-03 ($B/\Delta f = 0{,}64$, also wirklich unterhalb des Linienabstands); Fehlen eines `mark.hardware`-Tests per Suche bestätigt. Die Sollwerte der Tabelle `tab:verif-faelle` sind unverändert (nicht einzeln gegen FG-02 nachgerechnet).

### Änderungen
| # | Art | Vorher | Nachher | Begründung |
|---|---|---|---|---|
| 1-1 | Prozessartefakt | „durchläuft vor der Rückmeldung dieselbe Prüfkette“ | „durchläuft dieselbe Prüfkette“ | „Rückmeldung“ ist Agenten-Jargon ohne Bedeutung für den Leser |
| 1-2 | Grammatik | „Die Mindestabdeckung beträgt \SI{90}{\percent}; vom Verfasser festgelegt.“ | „Die Mindestabdeckung legt der Verfasser auf \SI{90}{\percent} fest.“ | Satzfragment nach Semikolon |
| 1-3 | Tempus/Perspektive | „Bei der Durchsicht des Testverzeichnisses fand sich kein Test …“ | „Das Testverzeichnis enthält keinen Test …“ | Präsens; Aussage per Suche bestätigt |
| 1-4 | Interne Unterlage, Tempus | „… liegt (ADR-009). Die Alternative … wurde … verworfen.“ | ADR-009 als Kommentar; „… ist … verworfen.“ | Keine internen Kennungen im Fließtext; Präsens |
| 1-5 | Inhalt (Präzision) | „Achsenabgleich nach jedem Scan … der Fall einer echten Abweichung ist nur dort getestet“ | „nach einem Scan … den Fall einer echten Abweichung prüfen nur Simulatortests“ | LB A8: Abgleich nur nach Scans, die von selbst enden; „dort“ war mehrdeutig |
| 1-6 | Muster 8 | „zeigen, dass die Referenzfälle auch Grenzen … festhalten, statt sie zu verdecken“ | „halten auch Grenzen der Verfahren fest“ | Verneinte Gegenfigur ohne Information |
| 1-7 | Dopplung | „Sie sind in sich stimmig … Der Fehler selbst blieb …, denn die synthetischen Referenzfälle sind in sich stimmig und …“ | „Aus demselben Grund bleibt der Fehler … unentdeckt: Synthetische Referenzfälle zeigen …“ | Gleiche Begründung zweimal; Zuschreibung „(Einschätzung des Verfassers)“ unverändert |
| 1-8 | Tempus | „ein neuer Lauf … fand nicht statt“; „lag“, „liefen“, „galt“, „gab es“, „konnte“, „maß“, „wurden erkannt“, „ließ“, „fiel“, „lief“, „endete“, „übernahm“, „zeigte“, „blieb“, „bestanden“, „bestand“, „verdeckten“, „prüfte“; „mitgemessen wurden“ | jeweils Präsens | KONVENTIONEN: durchgängig Präsens, auch in der Durchführung |
| 1-9 | Zahlen | „1 übersprungen“, „12 von 15“, „Von 12 Mutationen“ | „einer übersprungen“, „zwölf von 15“, „Von zwölf Mutationen“ | eins bis zwölf ausschreiben |
| 1-10 | Begriff (Muster 60, Anglizismus) | „Gate“ (dreimal) neben „Mindestabdeckung“ | durchgehend „Mindestabdeckung“ | Ein Begriff für dieselbe Größe |
| 1-11 | Muster 3 / Grammatik | „Das Laborbuch benennt auch Abweichungen, die der Text nicht glätten soll.“; „das Gate galt damit … \glqq formal nicht erreicht\grqq“ | „… benennt auch Abweichungen von der Mindestabdeckung von \SI{90}{\percent}.“; „… gilt damit … als \glqq formal nicht erreicht\grqq“ | Meta-Kommentar über den eigenen Text entfernt; fehlendes „als“; überlanger Satz in zwei Sätze geteilt |
| 1-12 | Muster 4 | „gilt ebenfalls als nicht aufgeklärt“ (nach „Auch …“); „belegt außerdem“ | „gilt als nicht aufgeklärt“; „belegt auch“ | Doppelte Anschlusswörter |
| 1-13 | **Inhalt (Logikfehler)** | „Ein Simulator mit demselben Verhalten wie das Gerät hätte diesen Befund nicht geliefert; er zeigt den Wert der Gerätetermine …“ | „Ein Simulator bildet nur bekanntes Verhalten nach und hätte diesen Befund nicht geliefert; der Befund zeigt den Wert der Gerätetermine …“ | Ein Simulator mit *demselben* Verhalten hätte den Befund gerade geliefert; „er“ bezog sich grammatisch auf den Simulator. Neue Fassung entspricht 5.4 („bildet … nur so ab, wie es bekannt ist“) |
| 1-14 | Muster 9 / Inhalt | „Die Verifikation stützt sich auf drei Arten von Evidenz, und jede hat eine Grenze.“ | „Jede Art von Evidenz, auf die sich die Verifikation stützt, hat eine Grenze.“ | Der Absatz nennt danach vier Arten (Referenzfälle, Testläufe, Mutationsproben, Prüfung am Gerät); Zählung war falsch |
| 1-15 | Präzisierung | „der Fehler fiel bei der Integrationsprüfung auf“ | „fällt erst bei der Integrationsprüfung auf“ | „erst“ gibt den belegten Ablauf wieder (Einzeltests grün, Befund in der Integration, LB A3) |

### Offene Befunde
- **[hoch] „(Einschätzung des Verfassers)“** zur Frage, warum der Achsenfehler unentdeckt blieb: Die Belegdatei nennt dafür keinen Träger. Falls die Einschätzung nicht vom Verfasser stammt, ist das eine zugeschriebene Meinung (Persona-Lock). Bitte bestätigen oder die Zuschreibung durch einen Beleg ersetzen.
- **[hoch] Prozess- und Agentenbegriffe im Text:** Spalte „Quelle der Zahl“ in `tab:verif-laeufe` (Orchestrator, Reviewer, Re-Review RR-U2b, Umsetzungsbericht), „laut Auftrag“ (M8, M9), „der Reviewer“ (98,03 %), „Paket“, Paketkürzel (M0–M10, A4, A8-1, BW-9, K-ACHSE, U2). Die Herkunftsangabe ist für die Ehrlichkeit wichtig und wurde deshalb nicht gestrichen. Ob und wie die Arbeitsweise mit KI-Agenten in der Thesis benannt wird, entscheiden Verfasser und Betreuer (KI-Erklärung). Vorschlag: Spalte in „Art der Angabe“ umbenennen (z. B. „eigene Ausführung im Paket“, „Prüfbericht“, „Umsetzungsbericht“) und die Rollen einmalig in der Methodik bzw. KI-Erklärung erklären.
- **[mittel] Dichte der Laborbuch-Verweise:** 21 Nennungen von „Laborbuch“/„Eintrag vom“ im Fließtext (05_3: 7, 05_4: 4). Siehe Ü-1.
- **[mittel]** „Für diese Punkte liegen Prüfanleitungen vor (zum Beispiel für den Achsenabgleich)“: belegt nur für den Achsenabgleich (LB A8) und die Skriptanbindung; für „Einheit einzelner COM-Größen“ keine Prüfanleitung gefunden. Vorschlag: „Für einzelne dieser Punkte …“ (nicht geändert, weil Abschwächung eine Inhaltsentscheidung ist).
- **[mittel] „Defense in Depth“:** englischer Fachausdruck ohne Übersetzung; Vorschlag „gestaffelte Absicherung (Defense in Depth)“.
- **[niedrig]** Tabelle `tab:verif-faelle`: Einheiten „m/s“ stehen als Text hinter Formeln (`$…$ m/s`); einheitlich `\si{\meter\per\second}` verwenden.
- **[niedrig]** „Zudem sind zwei Abweichungen zwischen Berichten nicht aufgeklärt“ – die zweite Abweichung (A4 neben M9/M10) folgt erst im übernächsten Satz, danach eine dritte (98,03 %). Zählung für den Leser schwer zu verfolgen; Vorschlag: als kurze Tabelle oder Aufzählung.
- **[niedrig]** Abschnitt 5.1.1 hat nur eine Unterebene (`\subsubsection` „Simulator und COM-Fake“); KONVENTIONEN: neue Ebene nur mit mindestens zwei Einträgen.
- **[niedrig]** Das `\belegfehlt` zur V&V-Definition bleibt offen (Quelle nötig).

## Übergreifende Befunde

- **Ü-1 [mittel] Interne Unterlagen im Fließtext.** Paketvorgabe: keine internen Unterlagen im Fließtext. Umgesetzt für ADR-Nummer, Fachgrundlage FG-02, Prüfbericht, Dateipfade (als LaTeX-Kommentar erhalten). Nicht umgesetzt für „Laborbuch“: 5.1 ist bewusst als Bericht „laut Laborbuch“ aufgebaut, und der Hinweis trägt die Einschränkung der Belege (Angaben nicht neu ermittelt). Eine Umstellung wäre ein Umbau. Vorschlag: Laborbuch bzw. Terminprotokolle als Anhang führen und einmal einführen („Projektprotokoll, Anhang X“), dann im Text darauf verweisen.
- **Ü-2 [ok] Hardware- und PSV-Aussagen.** Keine Aussage ist stärker formuliert als belegt. Messen, Anregung, Achsenabgleich nach Scan, Nachweis-.set, Einheit von COM-Größen bleiben in 5.1, 5.3 und 5.4 übereinstimmend „nicht am Gerät bestätigt“. Der PSV-Vergleich bleibt auf eine Datei und einen Punkt beschränkt.
- **Ü-3 [ok] Konsistenz zwischen den Abschnitten** nach den Änderungen: ζ-Abweichung (+8,8 %/+5,0 %), M11 („nur teilweise geprüft“), „Peak-Anpassung“, „COM-Fake“ jetzt einheitlich in 5.1, 5.2 und 5.4.
- **Ü-4 [niedrig] Doppelungen zwischen 5.1.5, 5.3 und 5.4.** Gerätetermine 23.11./3.12. und Befund 5600/4000/6250 Hz stehen dreimal. 5.1 verweist auf 5.3; eine Kürzung war nicht Auftrag. Vorschlag für den Verfasser: in 5.1.5 nur Zusammenfassung mit Verweis.
- **Ü-5 KI-Muster (Ergebnis).** Skriptbefund durchweg „low“, kein Cluster. Manuell gefundene und behandelte Muster: 3 (Meta-Kommentar), 4 (Anschlusswörter), 5/62 (Zusammenfassungs-/Schlussformeln), 8 (verneinte Gegenfigur, symmetrisches „existiert/existiert nicht“), 9 (falsche Dreierzählung), 19 („Stand dieser Rohfassung“, nur gemeldet), 24 (Prozessartefakte, teils behoben, Rest gemeldet), 60 (Begriffsrotation). Verworfene Kandidaten: „ohnehin“ (Partikel-Treffer des Skripts, gehört zur zitierten Begründung); einleitende Ankündigungssätze der Abschnitte (KONVENTIONEN fordern ein bis zwei Sätze Einleitung); Satzlängen (Rhythmus nicht Teil des Pakets, Werte unauffällig). Nach der Bearbeitung: Audit erneut „low“, 0 Muster-Treffer (05_1: nur „ohnehin“).

## Prüfungen nach der Bearbeitung
- `\belegfehlt`, `\xrefoffen`, `\todo`, `\cite` je Datei gleich viele wie im Backup.
- Geschweifte Klammern und `\begin`/`\end` je Datei ausgeglichen; alle Querverweisziele vorhanden.
- Zahlenabgleich Backup ↔ neu: nur die beabsichtigten Änderungen (ausgeschriebene Zahlen, 5000/5600 Hz aus dem Beleg in 5.4, +8,8/+5,0 % statt +5/+9 %, Quellenkommentare).
- Nicht kompiliert.

Status: abgeschlossen.

## Nachtrag
- 1-16 (05_1, Abschnitt Prüfung gegen das Gerät): „… ein Fehler ist (ADR-031); …“ → „… ein Fehler ist; …“ mit Kommentar `% Entscheidung: ADR-031` (interne Kennung aus dem Fließtext).
- **[mittel] Auflösbare `\xrefoffen`:** 05_1 verweist mit `\xrefoffen{5.4 Fehler, Grenzen und Unsicherheiten}` auf einen Abschnitt, dessen Label existiert (`sec:fehler-achse` bzw. `sec:fehler-grenzen`). Nicht geändert (Markierungen laut Paket unverändert); Ersatz durch `\ref{sec:fehler-achse}` empfohlen.
