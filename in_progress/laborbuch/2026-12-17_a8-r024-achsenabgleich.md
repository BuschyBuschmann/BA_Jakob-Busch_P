# 2026-12-17 – R-024 Abgleich der Frequenzachse nach jedem Scan (Paket A8)

**Art:** Arbeitspaket
**Paket/Bezug:** A8 (A8-P Planung, A8-1 Umsetzung, A8-R Review, A8-K1 Korrektur), R-024 (Muss), R-023, O7 (geschlossen), ADR-049, ADR-050
**Commit:** 8497183 (R-024: Abgleich der Frequenzachse nach jedem Scan; Code-Stand dieses Eintrags)
**Beteiligt:** Orchestrator (Hauptsession); software-engineer (sonnet 5.5) für Umsetzung und Korrektur; reviewer (sonnet 5.5) für das Review; Subagent Dokumentation (haiku 5.5); Nutzer Jakob (Freigaben und Entscheidungen)

## Ziel
Nach jedem Scan, der von selbst endet, soll die Frequenzachse der Messdatei (`.svd`) mit der Einstellung verglichen werden. Abweichungen sollen gemeldet werden. Der Abgleich ist rein informativ: Er blockiert nie den Ablauf und läuft nur bei einer erfolgreichen echten Messung.

## Vorgehen
1. **A8-P (Planung, sonnet 5.5):** Bestand geprüft (Scan-Ende in `ablauf/steuerung.py`, COM-Soll, Importregel `tests/test_importrichtung.py`, Protokoll Schema 4). Plan `in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md`, vom Nutzer freigegeben. Offene Fragen F1 bis F5 vom Nutzer entschieden (siehe ADR-049 und ADR-050).
2. **A8-1 (Umsetzung, sonnet 5.5):** Vergleich `ablauf/achsenabgleich.py` (neu), Leser `auswertung/svd_lesen.py` (`lese_fft_kopf`), Adapter in `zusammenbau.py`, Injektion in `Steuerung` und `Sitzung`, Aufruf in `_scan_ende` nach der Dateiprüfung, optionales Protokollfeld `achsenabgleich`, Ereignisse `achse_geprueft`, `achse_warnung`, `achse_hinweis`, Dokumentation `software/docs/achsenabgleich.md`.
3. **Mutationsproben (A8-1):** 12 Mutationen ausgeführt; jede ließ mindestens einen Test rot werden. Dabei zeigte sich, dass die Trockenlauf-Guard im Aufruf ein toter Code-Zweig war ; sie wurde entfernt.
4. **A8-R (Review, sonnet 5.5):** Ergebnis FREIGABE MIT AUFLAGEN, keine BLOCKER und keine MAJOR. Nutzerentscheidungen dazu: „Achse nicht prüfbar“ ohne „Warnung:“-Präfix (nur eine echte Abweichung ist Warnung); M1, M3, N1 und N2 ebenfalls umsetzen.
5. **A8-K1 (Korrektur, sonnet 5.5):** Umsetzung der Restbefunde. M1 (Planabweichung „ohne Leser kein Abgleich“ dokumentiert und durch Tests für beide Einstiege abgesichert: `__main__.erzeuge_sitzung` und `skript.oeffne`), M3 (Zahl vereinheitlichen; Nutzerauftrag, Details laut Korrekturbericht), N1 (Endlichkeitsprüfung), N2 (Docstring). Kein Re-Review, da keine BLOCKER oder MAJOR offen waren.
6. **Dokumentation (haiku 5.5):** dieser Eintrag, Nachverfolgung R-024, `kapitel-map.md`, `TODO.md`, Gesamtplan, KI-Register, ADR-049 und ADR-050.

## Ergebnis
- Verhalten im Simulator (getestet): Der Abgleich läuft nach einem Scan mit Status `fertig`. Die Linienzahl wird exakt verglichen, Δf relativ mit `achse_rtol` (Standard 1e-6, `AblaufKonfiguration.achse_rtol`). Bandbreite wird nur mitprotokolliert. Ausgaben: Vermerk „Achse geprüft“ bzw. „Achse weicht von der Einstellung ab: …“ (Warnung) bzw. „Achse nicht prüfbar: <Grund>“.
- Im Simulator entsteht keine `.svd`-Datei. Jede Simulatormessung meldet daher „Achse nicht prüfbar“ (ohne „Warnung:“). Das ist erwartetes Verhalten und kein Befund.
- Beispieldatei `Input/20261012_ref_Mitte.svd`: 1600 Linien, Δf 0,625 Hz (1000 Hz / 1600). Das Lesen des FFT-Kopfs dauert etwa 0,3 ms; das vollständige Lesen der Datei 0,18 s.
- Protokollfeld `achsenabgleich` (optional, Schema bleibt 4): `status`, `vermerk`, `soll`, `ist`, `abweichung_rel`, `toleranz_rel`, `hinweis`. Ältere Protokolle ohne das Feld bleiben lesbar.
- Importregel: `zusammenbau` darf `auswertung.svd_lesen` und `ablauf.achsenabgleich` importieren; `ablauf` importiert `auswertung` weiterhin nicht (ADR-049).
- Standardlauf: 5082 bestanden, 1 übersprungen, Coverage ≥ 90 %. GUI-Lauf: 900 bestanden. Angaben aus den Umsetzungsberichten; nicht am Gerät geprüft.

## Verifikation
- Automatisiert: Unit-Tests für den Vergleich (`tests/ablauf/test_achsenabgleich.py`), Ablauf-Tests mit Simulator und Fake-Leser, Leser-Test an der Beispieldatei (`tests/auswertung/test_aw_fft_kopf.py`, Überspringen, wenn die Datei fehlt), Zusammenbau-Test (`tests/test_zusammenbau_achsenleser.py`), Importregel (`tests/test_importrichtung.py`), GUI-Anzeige (`tests/gui/test_gui_anzeige.py`), Gleichheitstest Skript (`tests/skript/test_skript_gleichheit.py`).
- Mutationsproben: 12 Stück, jeweils mit rotem Test.
- Review und Korrektur: siehe Ablauf oben.
- **Nicht verifiziert:** Keine echte PSV-Messung, kein Test am Messrechner, keine COM-Werte vom Gerät.

## Probleme und verworfene Ansätze
- Ein Planungsstand sah vor, dass ein fehlender Leser als „nicht prüfbar“ gemeldet wird. Umgesetzt ist: ohne eingesetzten Leser gibt es keinen Abgleich (kein Feld, kein Ereignis), damit Tests und Aufrufer ohne Dateizugriff unverändert bleiben (Abweichung von der Planung, im Review als M1 dokumentiert).
- Die Trockenlauf-Guard im Aufruf war toter Code und wurde entfernt.
- Verworfen: eigener Kopfleser unter `protokoll/` (würde das Layout-Wissen aus `svd_lesen` duplizieren) und Direktimport `ablauf` → `auswertung` (verletzt die Importregel). Begründung in ADR-049.
- Verworfen: Δf-Soll aus dem COM-Wert `SampleResolution`, solange deren Einheit am Gerät nicht bestätigt ist (ADR-050).

## Offene Punkte
- **Am Gerät nicht bestätigt.** Prüfanleitung `software/docs/achsenabgleich.md` (Schritte 0 bis 5). Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt.
- Einheit von `SampleResolution` (und `Lines` bei Von/Bis) am Gerät klären. Erst danach ist ein Umstellen des Δf-Solls auf den COM-Wert möglich (ADR-050).
- Der Fall „Status `abweichung` an einer echten Messung“ ist nur im Simulator getestet; das Verhalten am Gerät ist offen.
- Eine echte `.svd` kann nach Scanende noch gesperrt sein. Der Leser meldet dann „nicht prüfbar“; ob das am Gerät vorkommt, ist nicht geprüft.
- Zoom-FFT (Startfrequenz ungleich 0): der Leser lehnt das ab, Status „nicht prüfbar“. Nicht geprüft.
- `achse_rtol` ist nicht in der Konfigurationsdatei des Messrechners einstellbar (Folgepaket, falls nötig).

## Thesis-Bezug
Kapitel 4.2 (Ansteuerung, Abgleich nach dem Scan; Zuordnung vorgeschlagen), Kapitel 3.5 (Schichtregel und bewusste Ausnahme nach ADR-049; Zuordnung vorgeschlagen). Die Thesis-Dateien wurden in diesem Paket nicht geändert.
