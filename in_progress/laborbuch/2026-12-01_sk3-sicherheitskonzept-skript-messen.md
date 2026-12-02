# 2026-12-01 – Sicherheitskonzept für Messungen aus dem Skript (SK-3)

**Art:** Arbeitspaket
**Paket/Bezug:** SK-3; R-081, O13; Laborbuch 2026-11-23_betreuertermin-daniel-florian (N1a)
**Commit:** 6135a5e
**Beteiligt:** Orchestrator; software-engineer (opus); Jakob Busch (Freigabe als Grundlage)

## Ziel
Grundlage für die Entscheidung, was bei einer echten Messung aus dem Skript die Bestätigung durch eine Person ersetzt.

## Vorgehen
Read-only-Analyse des Codes mit Belegen, Probelauf gegen den Simulator, Gefährdungen, Varianten, Fragen an die Betreuer.

## Ergebnis
- Im Kern ist die menschliche Bestätigung nur `messen_bestaetigt=True`; Wort `MESSEN` und Generator-Warnung gibt es nur in der Oberfläche. Probelauf: Skript über `Sitzung` misst nach einem Trockenlauf echt, auch mit unbekanntem Generator, `git_dirty` und ohne neuen Trockenlauf wiederholt.
- Varianten V1 (Freigabe-Objekt), V2 (+ Schalter am Messrechner mit Ablaufdatum), V3 (verschärfte Freischaltung für Skripte), V4 (Freischaltung je Sitzung durch eine Person). Vorschlag: V2 + V3 (a, b, d, e) + Protokoll-Kennzeichnung.
- Fragen F1–F12 an Daniel und Florian.

## Verifikation
Belege mit Datei:Zeile, Probelauf im Simulator; keine Gerätemessung.

## Probleme und verworfene Ansätze
Annahme im Auftrag „Git-Hash sauber“ trifft den Ist-Stand nicht (nur bekannt, nicht sauber).

## Offene Punkte
- Antworten der Betreuer auf F1–F12, danach Entscheidung und ADR.
- Härtung des Kerns gegen versehentliches Messen aus Skripten erst mit R-081 (Nutzerentscheidung 2026-12-01); bis dahin sperrt nur die Skript-Hülle.

## Thesis-Bezug
3.5 Softwarekonzept; 4.2 Ansteuerung; 5.4 Grenzen.
