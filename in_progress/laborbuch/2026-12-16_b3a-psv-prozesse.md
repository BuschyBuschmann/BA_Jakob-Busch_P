# 2026-12-16 – B3a PSV-Prozessprüfung (R-002)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (B3a); R-002 (Soll); Nachverfolgung `in_progress/anforderungen/nachverfolgung.md`
**Commit:** 17a1dbb (`B3a: PSV-Prozessprüfung (R-002), FG-06 lokales Koordinatensystem, Funktionsübersichten überarbeitet`; letzter Code-Stand, auf den sich dieser Eintrag bezieht). Der Commit enthält neben B3a auch Änderungen an FG-06 und an den Funktionsübersichten (`2026-12-02_auswertungen_uebersicht`, `2026-12-03_bedienung_skriptanbindung`); diese gehören nicht zu B3a.
**Beteiligt:** software-engineer (sonnet) für Umsetzung; reviewer (sonnet) für Review; Nutzer (Entscheidungen zu tasklist, Prozessname, Warnung und Hinweis bei 0 Prozessen); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Vor dem Start eines Durchgangs warnt die Software, wenn mehr als ein PSV-Prozess läuft; die Prozess-IDs (PIDs) stehen im Messprotokoll (R-002, Soll).
- Bei genau einem Prozess erscheint keine Warnung (Lastenheft R-002).
- Nutzerentscheidungen: Erkennung mit Windows-Bordmitteln ohne neue Bibliothek; Prozessname konfigurierbar; Warnung nur als Hinweis, der Start bleibt möglich; milder Hinweis bei 0 Prozessen als Zusatz zum Lastenheft.

## Vorgehen
1. Umsetzung durch software-engineer (sonnet), Commit 17a1dbb:
   - neu: `software/src/ldv_automation/psv_prozesse.py` (197 Zeilen)
   - geändert: `sitzung.py` (Warnung im Zustandsbild, Ereignis `psv_prozesse_warnung`), `gui/anzeige.py` (Warnzeile im Warnstil im Startdialog und im Trockenlauf-Dialog, Hinweisband), `skript.py` (Warnung auf stderr vor dem Start), `konfig.py` (Schlüssel `psv_prozessname`, Standard `PSV.exe`), `protokoll/messprotokoll.py` (optionales Feld `psv_prozesse`), `software/docs/skript.md` (neuer Abschnitt 12)
   - Erkennung: `tasklist /FO CSV /NH` nur lesend, ohne Shell, mit absolutem Pfad (`%SystemRoot%\System32\tasklist.exe`, Rückfall `C:\Windows`)
   - Tests neu: `software/tests/test_psv_prozesse.py`, `tests/sitzung/test_sitzung_psv_prozesse.py`, `tests/skript/test_skript_psv_prozesse.py`, `tests/gui/test_gui_psv_prozesse.py`; geändert: `tests/gui/test_gui_anzeige.py`, `tests/gui/gui_hilfen.py`, `tests/test_konfig.py`
2. Review durch reviewer (sonnet) zu 17a1dbb. Der Review lief, und Korrekturen K-B3a wurden laut Auftrag umgesetzt. Ein Commit zu K-B3a ist im Repo nicht zu finden (`git log`), ebenso kein Review-Dokument. Das Ergebnis (Befunde, Abschluss) ist daher nicht protokolliert und muss nachgetragen werden. Berichtigt am 2026-12-16: Der frühere Hinweis „Review nicht protokolliert“ bleibt nur für Befunde und Ergebnis gültig, nicht für die Tatsache des Reviews.
3. Dokumentation: Laborbuch (dieser Eintrag), KI-Register, Nachverfolgung R-002, `TODO.md`, Gesamtplan.

## Ergebnis
- **Zählung:** Laufen mehr als ein Prozess mit dem Bildnamen `psv_prozessname`, erscheint die Warnung mit allen PIDs. Beispieltext (aus `software/docs/skript.md`, Abschnitt 12): „Es laufen 2 PSV-Prozesse (PIDs 8932, 9992). Bei mehreren Prozessen ist nicht gesichert, welcher die Messung ausführt. Der Start bleibt möglich.“
- **Gilt nur für die echte PSV** (`psv=True` bzw. `--psv`). Im Simulator wird nichts geprüft; das Protokollfeld fehlt.
- **Hinweis bei 0 Prozessen** (Zusatz auf Wunsch des Nutzers, im Lastenheft R-002 nicht definiert): „Kein Prozess „PSV.exe“ gefunden. Prozessname in der Konfiguration (psv_prozessname) prüfen. Der Start bleibt möglich.“ Kein Fehler, blockiert nie.
- **Nicht lesbare Liste** (kein Windows, `tasklist` fehlt, Zeitgrenze 5 s, Ausgabe nicht auswertbar): Hinweis „PSV-Prozessliste nicht lesbar (Grund)“ statt der Behauptung „0 Prozesse“; nichts stürzt ab, nichts wird blockiert.
- **Messprotokoll:** optionales Feld `psv_prozesse` in Schema 4 (`schema_version` bleibt 4; ältere Protokolle bleiben lesbar), z. B. `{"prozessname": "PSV.exe", "pids": [8932, 9992], "lesbar": true, "grund": null}`. Enthalten sind nur der konfigurierte Name und Zahlen, keine Pfade oder Benutzernamen.
- **Konfiguration:** `psv_prozessname` (Standard `"PSV.exe"`), nur einfacher Dateiname, kein Pfad und keine Anführungszeichen. Schema der Konfiguration bleibt 1.
- **Verifikation durch Testläufe (laut Angabe des Orchestrators, im Repo nicht protokolliert):** Vollläufe 4780 bestanden, 1 übersprungen; GUI 874 bestanden. Diese Läufe wurden für diesen Eintrag nicht neu ausgeführt.

## Verifikation
- Tests in der Cloud-Umgebung gegen Attrappen und Simulator. Keine Prüfung am Messrechner.
- Testzahlen siehe oben (Angabe des Orchestrators).
- Review-Ergebnis: offen, siehe Vorgehen Punkt 2.

## Probleme und verworfene Ansätze
- Keine Angaben zu verworfenen Ansätzen vorliegend.

## Offene Punkte
- **Am Messrechner (nicht bestätigt, nicht als bestanden gemeldet):**
  1. Ein PSV-Prozess läuft: keine Prozesswarnung im Startdialog, genau eine PID im Protokoll.
  2. Zweiten PSV-Prozess starten: Warnung mit beiden PIDs vor dem Start, beide PIDs im Protokoll, Start weiterhin möglich.
  3. Die PIDs mit dem Task-Manager (Details, Spalte PID) vergleichen.
  4. Stimmt der Bildname nicht (z. B. nicht `PSV.exe`), `psv_prozessname` anpassen.
  5. Ob `tasklist` unter dem absoluten Pfad am Messrechner funktioniert, und ob der Prozessname `PSV.exe` dort tatsächlich zutrifft: beides nicht geprüft (vgl. Erkundungsberichte, Prozessname laut Dokumentation).
- Sichtprüfung der Warnzeile im Startdialog bei 125 % Systemschrift: nicht durchgeführt.
- Prüfanleitung für den Messrechner: offen (in `software/docs/skript.md`, Abschnitt 12, nur als Prüfschritte beschrieben).

## Thesis-Bezug
- Anforderung R-002 (Lastenheft, Soll). Kapitelzuordnung offen; `in_progress/kapitel-map.md` noch nicht aktualisiert.
