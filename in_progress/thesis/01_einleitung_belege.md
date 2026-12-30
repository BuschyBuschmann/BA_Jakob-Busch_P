# Belegliste zu Kapitel 1 „Einleitung“ (Rohfassung, KI-Entwurf, TH-16-R1, 2026-12-18)

Text: `01_einleitung.tex` (1.1 Motivation, 1.2 Zielsetzung und Abgrenzung, 1.3 Aufbau der Arbeit). Nichts kompiliert, nur statisch geprüft (Klammern, Umgebungen, Querverweise auf vorhandene Labels). Pfade relativ zu `in_progress/`. Keine Zitate (Belege zum Stand der Technik stehen in Kapitel 2).

| Aussage | Beleg |
|---|---|
| LDV und PSV am SLA im Einsatz; heutiger Ablauf (Punkt eingeben, ausrichten, anregen, starten); vier Einschränkungen; Bedeutung für Institut, Forschungsprojekte, Industrie | `planung/expose.md` Abschnitt 2 (Motivation; Nutzer 2026-10-29; „Luftfahrtindustrie“ allgemein, Entscheidung 2026-10-29) |
| Ziel der Ausschreibung: Vereinfachung und Beschleunigung reproduzierbarer Strukturtests; Aufgaben | `Input/Softwarepaket für Luft- und Raumfahrt_Daniel.pdf` |
| Leitfrage | `planung/erwartungsmanagement.md` Abschnitt 1 („Kernfragestellung (Vorschlag)“; Spalte Abgestimmt leer) |
| Teilziele Tabelle 1.1 | `planung/expose.md` (Ziel, Bausteine); Zuordnung der Abschnitte nach `planung/gliederung.md` |
| Abgrenzung (kein PSV-Ersatz, keine Modalanalyse, keine weitere Hardware, KI-Assistent) | `planung/expose.md` (Nicht Teil der Arbeit); Matrix R-040 „gestrichen (N6, 2026-12-03)“; Abschnitt `sec:anf-aenderungen` |
| Keine echte Messung mit Anregung | `thesis/05_3_erprobung_messrechner.tex` (Gerätestand) |
| Aufbau der Arbeit | `planung/gliederung.md`; vorhandene Rohfassungen 02 bis 05 |

**Als Vorschlag des Verfassers zu prüfen:** die Leitfrage (im Erwartungsmanagement nur als Vorschlag, nicht abgestimmt); die Bewertung „vier Einschränkungen“ als Gliederung der Angaben des Verfassers; Gewichtung der Teilziele.
**Lücken:** 1 `\belegfehlt` (Quelle für den heutigen Ablauf; wie in Abschnitt 2.4 nur Angabe des Verfassers). Kein Literaturbeleg zur Bedeutung von Strukturtests; steht in 2.1. Die Anhangsbezeichnung (A bis C) ist nicht per `\ref` verlinkt, weil die Anhänge noch nicht eingebunden sind.
**Hinweis:** Kapitelnummern werden über Abschnitts-Labels angegeben, da die Kapitel selbst kein Label tragen; ein Kapitel-Label (`chap:`) könnte in der Hauptdatei ergänzt werden.

## Korrektur TH-16-K1 (2026-12-18)

- Captions: keine internen Unterlagen mehr als Quelle (Tabelle der Teilziele verweist auf Abschnitt „Aufbau der Arbeit“).
- Teilziel „Eignung an einem realen Strukturtest nachweisen“: in der Tabelle als nicht erreicht gekennzeichnet (Beleg: `thesis/05_3`, `05_5`).
- `\belegfehlt` neu: Leitfrage (nicht mit den Betreuern abgestimmt), Bedeutung unbeaufsichtigter Messreihen/Industrie (nur Exposé). „Heutiger Ablauf … nach Angaben des Verfassers“ war bereits mit `\belegfehlt` markiert.
- „KI-Assistent“ in der Abgrenzung erklärt (Lastenheft R-040: Warteschlange aus Beschreibung in Alltagssprache; gestrichen).

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Heutiger Ablauf: Angabe des Verfassers (Exposé), im Text so benannt; Marker entfernt.
- Bedeutung unbeaufsichtigter Messreihen für Institut und Industrie: ohne Beleg, Aussage gestrichen.
- Leitfrage unverändert; ergänzt ist, wie die Arbeit sie beantwortet und was ohne Messreihe am Gerät offenbleibt (05_5). Nicht mit den Betreuern abgestimmt.
