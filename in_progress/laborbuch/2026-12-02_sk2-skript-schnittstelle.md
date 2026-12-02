# 2026-12-02 – Skript-Schnittstelle (R-080) und Betriebssperre

**Art:** Arbeitspaket
**Paket/Bezug:** SK-1 (Plan), SK-2 (Umsetzung), SK-4R (Review), SK-5 (Korrektur), SK-6 (Re-Review); ADR-032, ADR-033; R-080
**Commit:** cebbd42
**Beteiligt:** Orchestrator; software-engineer (sonnet); reviewer (sonnet, auf Wunsch des Nutzers); Jakob Busch (Entscheidungen)

## Ziel
Anwender steuern die Software aus eigenen Python-Skripten (R-080), ohne dass Skript und Oberfläche gleichzeitig auf die PSV zugreifen.

## Vorgehen
1. SK-1 Plan: Hülle über `Sitzung`, Varianten zur Oberfläche, Fehlerpolitik; freigegeben mit Entscheidungen zu Variante, Schema 3 und Wiederholen mit Obergrenze.
2. SK-2 Umsetzung (130c957) inkl. Nachtrag „Sperre nur bei echter PSV, pro Benutzer“.
3. SK-4R Review: Nacharbeit nötig, zwei MAJOR (leerer Durchgang galt als vollständig; fehlender Hinweis zu `s.sitzung`), sechs MINOR, NITPICKs; alle vom Nutzer zur Umsetzung gewählt.
4. SK-5 Korrektur, SK-6 Re-Review: Freigabe (cebbd42).

## Ergebnis
- Modul `ldv_automation.skript` mit `oeffne`, `SkriptSitzung`, `Durchgang`, `Politik`, Bericht und Fehlerklassen; Anleitung `software/docs/skript.md`, Beispiel `software/tools/beispiele/skript_trockenlauf.py`.
- Betriebssperre `sperre.py` (nur bei PSV, pro Benutzer, fail-closed), Anzeige in der Oberfläche, Kommandozeile `python -m ldv_automation sperre [--aufheben]`.
- Messprotokoll Schema 3 mit `quelle` und `skript`; Schema 2 lesbar.
- Messen gegen echte PSV aus Skripten gesperrt (R-081 offen).

## Verifikation
Vom Reviewer selbst ausgeführt (SK-6): ruff, ruff format, mypy --strict ohne Befund; pytest 3279 bestanden, Abdeckung 98,41 %; GUI offscreen 675 bestanden; Selbsttest bestanden; Beispielskript gegen den Simulator vollständig. Gleichheitstest Skript gegen direkten Sitzungsdurchgang. Am Gerät nicht geprüft.

## Probleme und verworfene Ansätze
- Erste Fassung sperrte auch Simulator-Verbindungen; ein offenes Fenster hätte jedes Skript blockiert (geändert nach Entscheidung des Nutzers).
- Review fand stillen Erfolg bei leerem Durchgang und eine kurze Lücke beim Nehmen der Sperre; behoben.
- Umsetzung mehrfach durch Nutzungslimits unterbrochen; Stand blieb erhalten.
- Restlicher NITPICK: doppelte Meldung „Skript läuft – Skript (PID …)“ (kosmetisch, offen).

## Offene Punkte
- Windows-Sperre und Skriptbetrieb am Messrechner prüfen (Prüfanleitung noch zu erstellen).
- Version 0.3.0 beim nächsten Wheel; Termin-Unterlagen (Prüfpunkt „Schema 2“) anpassen.
- R-081 nach Antworten der Betreuer auf F1–F12 (SK-3).

## Thesis-Bezug
3.5 Softwarekonzept; 4.2 Ansteuerung und Warteschlange; 5.1 Verifikation.
