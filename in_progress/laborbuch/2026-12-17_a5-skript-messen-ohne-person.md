# 2026-12-17 – A5: Skript-Messung ohne Person (R-081)

**Art:** Arbeitspaket
**Paket/Bezug:** A5 (R-081), Teilpakete A5-1 (Freigabe und Sicherheitskern), A5-2 (Skriptfassade und Prüfanleitung), A5-K1 (Korrekturen aus dem Opus-Review); ADR-042, ADR-043, ADR-044; Plan `in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md`; Anforderung R-081 (Rahmen N6); offen: O16 (Amplitudengrenze), C7 (Gerätetest)
**Commit:** eee52ca (A5-2); davor 25f8e34 (A5-1). Das Korrekturpaket A5-K1 ist im Git-Stand nicht als eigener Commit ausgewiesen; die Prüfanleitung liegt unverändert im Commit eee52ca. Zuordnung beim Nutzer prüfen.
**Beteiligt:** software-engineer (sonnet 5.5) für A5-1, A5-2 und A5-K1; reviewer (opus) für den Opus-Review A5-1 und den Gesamtreview A5 (A5-R2); Dokumentation (haiku 5.5). Entscheidungen des Nutzers: Umsetzung der Review-Befunde (2026-12-17), Verhalten von UEBERSPRINGEN und ANHALTEN bei Sicherheitsfehlern unverändert belassen.

## Ziel
R-081: Ein Skript soll eine echte Messung ohne anwesende Person starten können, aber nur nach ausdrücklicher Freigabe durch den Nutzer und mit Schutzmaßnahmen gegen Folgefehler am Gerät (belegte Generatoren, Wiederholungsschleifen, Messungen ohne Zeitgrenze). Ausdrücklich nicht Ziel dieses Pakets: Anregung aus dem Skript (A5-3, zurückgestellt) und ein Test am Gerät.

## Vorgehen
1. **A5-1 (Commit 25f8e34):** Freigabe-Objekt je Messreihe (`ablauf/freigabe.py`), Zweitprüfung der Freigabe, Generatorprüfung vor jedem Scan (fail-closed; nur Zustand „aus“ lässt den Scan zu, ADR-044), Wiederholgrenze nach Fehlern (ADR-043). Änderungen u. a. in `sitzung.py`, `ablauf/steuerung.py`, `skript.py`, `protokoll/messprotokoll.py`; Tests in `tests/ablauf/test_ablauf_freigabe.py`, `tests/sitzung/test_sitzung_skript_freigabe.py`, `tests/skript/test_skript_freigabe_huelle.py`. Opus-Review A5-1: FREIGABE MIT AUFLAGEN.
2. **A5-2 (Commit eee52ca):** Skriptfassade `messen(freigabe=...)`; Pflicht-Zeitlimit; `Politik(max_wiederholungen>2)` wird mit `ValueError` abgelehnt; `STANDARD_POLITIK_MESSEN` = ABBRECHEN; Pausen Standard ANHALTEN; Verbrauch der Freigabe bei Ablehnung im Thread dokumentiert. Dazu neu `software/docs/pruefanleitung_skript_messen.md` (Schritte 1 bis 9 für den Messrechner) und Abschnitt zu Freigabe und Politik in `software/docs/skript.md`. Tests in `tests/skript/test_skript_messen_freigabe.py` (neu), `tests/skript/test_skript_politik.py`, `tests/sitzung/test_sitzung_skript_freigabe.py`.
3. **Opus-Review A5 gesamt (A5-R2):** FREIGABE MIT AUFLAGEN; keine BLOCKER und keine MAJOR; 4 MINOR und 2 NITPICK. Alle Befunde betreffen Dokumentation und Prüfanleitung außer NITPICK 5 (eine Codezeile: `try` um `pruefe_messdaten_ordner`). Befunde: (a) Verhalten von UEBERSPRINGEN und ANHALTEN; (b) Probelauf-Abweichung; (c) Installationsart Wheel gegenüber Git-Arbeitsordner bei Schritt 3; (d) Schritt 7 mit zwei Soll-Varianten; (e) `try` um `pruefe_messdaten_ordner`; (f) Schreibweise `aktiv=True`.
4. **Korrekturpaket A5-K1:** Der Nutzer hat am 2026-12-17 alle Befunde zur Umsetzung freigegeben. Umgesetzt laut Auftrag als Doku- und Prüfanleitungskorrektur, die Codezeile (e) als Einzeländerung. Zum Verhalten von UEBERSPRINGEN und ANHALTEN bei Sicherheitsfehlern hat der Nutzer entschieden, es unverändert zu lassen: Die Messung wartet auf eine Entscheidung, das Gerät bleibt belegt (ADR-043).

## Ergebnis
- Umgesetzt im Quelltext (Commits 25f8e34 und eee52ca): Freigabe-Objekt, Generatorprüfung fail-closed, Wiederholgrenze, Skriptfassade mit Pflicht-Zeitlimit und Politik-Validierung, Prüfanleitung.
- Entscheidungen als ADR-042 (Freischaltmodell), ADR-043 (Fehlerstrategie unbeaufsichtigt), ADR-044 (Generator-Sperre je Messung). Die Dateien liegen als Entwürfe unversioniert in `in_progress/entscheidungen/` (Stand 2026-12-17, Nutzer sichtet vor dem Commit).
- Prüfanleitung: `software/docs/pruefanleitung_skript_messen.md`. Sie ist für den Messrechner gedacht und dort **nicht ausgeführt**.
- Bekannte Lücke: Der Wiederholzähler lässt sich durch Entfernen und Neuanlegen einer Messung zurücksetzen.
- Aufbau ohne Generator (`Count = 0`) wird nach Konzept verweigert (`VERWEIGERT`, kein Scan). Das ist in Prüfschritt 9 am Gerät zu bestätigen.

## Verifikation
- Simulator-Vollläufe laut Umsetzungsbericht: Standardlauf 5012 bestanden, 1 übersprungen, Coverage ≥ 90 %; GUI-Lauf 900 bestanden. Diese Zahlen sind gemeldet. In dieser Dokumentation wurden die Tests nicht neu ausgeführt.
- Opus-Reviews: A5-1 FREIGABE MIT AUFLAGEN; A5 gesamt (A5-R2) FREIGABE MIT AUFLAGEN ohne BLOCKER und MAJOR. Alle Befunde sind laut Auftrag umgesetzt (A5-K1).
- **Nicht am Gerät bestätigt.** Alles ist nur im Simulator und gegen den COM-Fake getestet. Die Windows- und COM-Zweige sind in der Cloud nicht prüfbar. Der Gerätetest (C7) ist offen.

## Probleme und verworfene Ansätze
- Vor A5 wiederholte `Durchgang._fehler` bei `WIEDERHOLEN` ohne Unterscheidung der Fehlerart. Das wurde mit ADR-043 begrenzt.
- `ScanEx` startet einen in der `.set` aktiven Generator selbst (ADR-044). Die Sperre lag bisher nur in der Oberfläche; sie wirkt jetzt im Kern vor jedem Scan.
- Die Pausenregel ANHALTEN bei Sicherheitsfehlern bleibt eine bewusste Entscheidung des Nutzers und keine technische Lösung. Ein Gerät kann dadurch belegt bleiben, bis jemand am Messrechner entscheidet.

## Offene Punkte
- **C7 (Gerät):** Prüfanleitung `software/docs/pruefanleitung_skript_messen.md` am Messrechner durch den Nutzer durchführen. Bis dahin gilt A5 nicht als am Gerät bestätigt.
- **Installationsart Messrechner klären:** Git-Arbeitsordner oder Wheel. Bei Wheel stammt `git_dirty` aus `_build_info.json`; Prüfschritt 3 ist dann zu überspringen, weil er einen echten Scan auslösen würde. Die Antwort des Nutzers steht noch aus.
- **A5-3 (Anregung aus dem Skript) zurückgestellt:** Voraussetzung sind die Laserregeln und der Eintrag `generator_amplitude_max_v` (10 V) in der Messrechner-Konfiguration; beides macht der Nutzer am Messrechner.
- **M11 zurückgestellt:** Probe-Anregung am Gerät erst nach O16 und Laserregeln.
- **Verhalten UEBERSPRINGEN und ANHALTEN** bleibt wie beschlossen; eine Änderung bräuchte eine neue Entscheidung des Nutzers.
- **Wiederholzähler-Lücke** und **Windows/COM-Zweige** wie oben.
- Die Entwürfe ADR-042 bis ADR-048, die Funktionsübersichten und die Thesis-Rohfassungen 4.4 und 5.2 sind noch nicht committet und noch nicht vom Nutzer gesichtet.

## Thesis-Bezug
- Abschnitt 3.4 (Anforderungen, R-081 aus den Betreuervorgaben vom 23.11., Laborbuch `2026-11-23_betreuertermin-daniel-florian`).
- Abschnitt 3.5 (Softwarekonzept Skript-Steuerung; ADR-042, ADR-043, ADR-044).
- Abschnitt 4.2 (Ansteuerung, Sicherheitsschicht; Zuordnung vorgeschlagen, siehe `in_progress/kapitel-map.md`).
- Aussage für die Arbeit nur mit dem Stand „im Simulator getestet, am Gerät nicht bestätigt“.
