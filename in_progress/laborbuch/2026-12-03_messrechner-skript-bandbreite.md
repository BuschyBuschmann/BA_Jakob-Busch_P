# 2026-12-03 – Messrechner: Installation 0.3.0, Bandbreite und Skriptanbindung

**Art:** Hardwaretest
**Paket/Bezug:** TV-1 bis TV-5; ADR-031, ADR-032, ADR-033; R-011, R-080; Prüfanleitungen `pruefanleitung_bandbreite.md` (2026-11-23_messrechner), `pruefanleitung_skript.md`, Ablaufplan `ablaufplan_2026-12-03.md`
**Commit:** 01a0ef9 (Build des Wheels 0.3.0)
**Beteiligt:** Jakob Busch (am Messrechner BEOWOLF); Orchestrator (Anleitung im Chat)

## Ziel
Version 0.3.0 installieren, die Bandbreiten-Prüfung (Pflicht vor jeder echten Messung) und die Skriptanbindung (R-080) mit Betriebssperre am Gerät prüfen.

## Vorgehen
1. Installation nach `installation_0.3.0.md`: Wheel, Messrechner-Skript und Test-`.set` einzeln von GitHub geladen, Prüfsummen kontrolliert, Wheel mit `--no-deps` installiert, Prüfschritte N1–N7.
2. Bandbreiten-Prüfung: Abschnitt 0 über die Oberfläche (Nur lesen), Abschnitte 1–3 über das Messrechner-Skript im Trockenlauf.
3. Skriptanbindung nach `pruefanleitung_skript.md` (SK8–SK24) mit PSV 10.4, Messköpfe angeschlossen, Generator aus, Shaker getrennt.

## Ergebnis

| Prüfung | Beobachtung | Bewertung (Jakob) |
|---|---|---|
| Installation N1–N7 | 0.2.0 → 0.3.0; `git_hash` 01a0ef9e…, `git_dirty` False; Selbsttest bestanden; Sperrdatei `C:\Users\Messadmin\AppData\Local\ldv_automation\betrieb.sperre`, „Frei.“; Prüfsummen Wheel `972b22d2…07bb`, Skript `593b4b67…e50763`, `.set` `c6115fd5…05a8` stimmen | bestanden |
| Stufenliste (Abschnitt 0) | lesbar, 38 Stufen von 100 Hz bis 100 kHz; 6250 Hz vorhanden, 5600 Hz nicht; 4000 Hz **ist** eine Stufe | bestanden |
| 6250 Hz, Mittelung 5 (Abschnitt 3) | Soll = Ist für `fft.bandbreite_hz` 6250, `fft.start_frequenz_hz` 0, `fft.end_frequenz_hz` 6250, `mittelung.anzahl` 5; `einstellungen_ist`: Abtastfrequenz 15 625 Hz, Auflösung 15,625 Hz, Linien 400. Am 23.11. blieb „Bis“ bei 5000 Hz | bestanden |
| 5600 Hz (Abschnitt 1) | „Start abgelehnt … Bandbreite 5600 Hz ist keine PSV-Stufe (Stufen: …)“, nichts an PSV geschrieben | bestanden |
| 4000 Hz (Abschnitt 2) | Trockenlauf vollständig, Von 0 / Bis 4000 gesetzt; die Ablehnung vom 23.11. trat nicht mehr auf | bestanden |
| SK8–SK13 gegenseitige Sperre | Skript hält Sperre (PID, Zeit, Pfad in der Sperrdatei, Datei trotz Sperre lesbar); Oberfläche verbunden → Skript abgelehnt (Rückgabewert 2); Simulator-Lauf ungestört; nach dem Schließen „Frei.“ | bestanden |
| SK14/SK15 Trockenlauf aus dem Skript | vollständig, 2 fertig; Protokoll `schema_version` 3, `quelle` skript, `skript.sha256` 593b4b67… | bestanden |
| SK17 Pausenpunkt per ENTER | angehalten, nach ENTER vollständig | bestanden |
| SK18c Abbrechen nach Fehler | „DurchgangFehlgeschlagen … abgebrochen“, Rückgabewert 1, keine Warnung, Sperre danach frei | bestanden |
| SK20 Messen aus dem Skript | „MessenGesperrt -> R-081/O13: nicht freigegeben“, PSV startet nichts | bestanden |
| SK21–SK24 verwaiste Sperre | lebende Sperre nicht aufhebbar; nach hartem Beenden „verwaiste Sperre“, PSV-Verbindung abgelehnt (Rückgabewert 2), Simulator läuft; gezielt aufgehoben, danach „Frei.“ | bestanden |

Keine echte Messung (nicht möglich an diesem Tag).

## Verifikation
Terminal-Ausgaben und Screenshots im Chat; jede Bewertung von Jakob bestätigt.

## Probleme und verworfene Ansätze
- Beim Verschieben der Downloads zunächst `$env:Downloads` (existiert nicht) verwendet; korrigiert.
- Versehentliches Einfügen einer kopierten Terminalausgabe ins Terminal; nur Fehlermeldungen, kein Befehl ausgeführt.
- Nach SK11 war die Oberfläche geöffnet, aber nicht verbunden; der erste SK12-Versuch war daher nicht aussagekräftig und wurde mit verbundener Oberfläche wiederholt.

## Offene Punkte
- Befund: Die Oberfläche verbindet sich nach dem Ende eines Skripts nicht selbst mit PSV („Verbinden“ nötig).
- Befund: Stufenliste zeigt Dezimalpunkt statt Komma.
- Befund (Simulator, beim Schreiben der Anleitung): Rückruf `bei_pausenpunkt` mit `bestaetige()` löst `EntscheidungNoetig` aus.
- Befund (Code): `oeffne(..., psv=True)` ohne `betriebsart` verbindet erst beim ersten Durchgang mit PSV.
- PSV-Ausgangsstand nicht zurückgeladen; Daten aus `termin_2026-12-03\daten` und `daten_skript` noch nicht gesichert bzw. hochgeladen.
- R-081 (echte Messung aus dem Skript) weiter gesperrt.

## Thesis-Bezug
4.2 Ansteuerung und Warteschlange; 5.3 Erprobung am Messrechner; 5.4 Fehler und Grenzen.
