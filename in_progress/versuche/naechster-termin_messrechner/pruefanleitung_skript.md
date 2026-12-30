# Prüfanleitung Skriptanbindung am Messrechner (R-080, Sperre R-081, Betriebssperre)

> **Gültig für Version 0.4.0** (angepasst 2026-12-30). Vertiefung zu GT-101, GT-202, GT-208, GT-301 bis GT-304 und GT-308. Installation, Variablen (`$PY`, `$ARB`, `$T`, `$S`, `$KON`, `$REF`) und Reihenfolge stehen in `gesamttest_0.4.0.md`, Abschnitt 0; Ergebnisse kommen in `protokoll_gesamttest_0.4.0.md`.

Stand: 2026-12-30 (ursprünglich 2026-12-02, Paket TV-1; SK18c nach Korrektur TV-2). Grundlage:
`software/docs/skript.md`, `software/src/ldv_automation/skript.py`, `sperre.py`, `__main__.py`;
ADR-032, ADR-033, ADR-031 (Bandbreite nur als PSV-Stufe); Laborbuch `2026-12-02_sk2-skript-schnittstelle`.

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat** (danach `/laborbuch`; erst dann
setzt sich der Stand „am Gerät bestätigt“). Im Simulator ist alles automatisiert getestet; am Gerät
ist **nichts** davon bestätigt. Ganz neu am Gerät sind: der Windows-Zweig der Betriebssperre
(`msvcrt.locking`, unter Linux nie ausgeführt), der Ort der Sperrdatei im Benutzerordner, das
Verbinden mit der PSV aus einem Skript und der Trockenlauf aus dem Skript. Eine Abweichung ist ein
**Befund, kein Fehler der Anleitung**: Meldung wörtlich, Rückgabewert (`$LASTEXITCODE`) und
Uhrzeit notieren, nichts vor Ort ändern.

## Sicherheitsrahmen

- **Dieses Skript misst nie.** Zulässig sind hier nur Simulator, `NUR_LESEN` und `TROCKENLAUF`.
  Echtes Messen aus einem Skript braucht seit 0.4.0 eine ausdrückliche Freigabe (`SkriptFreigabe`, R-081);
  dieses Skript erteilt sie nie, SK20 prüft nur die Verweigerung (`MessenGesperrt`). Echte Skriptmessungen:
  `pruefanleitung_skript_messen.md`. Nie `s.sitzung` benutzen.
- Der Trockenlauf **lädt die Test-`.set` in PSV** und ersetzt dabei den in PSV geladenen Abgleich
  (siehe `pruefanleitung_abgleich.md`, Sicherheitsrahmen). Nur `test_5000Hz.set` verwenden. Vorher den
  Abgleichstatus in PSV fotografieren (Foto-Nr. ins Protokoll); am Ende den PSV-Ausgangsstand
  zurückladen (GT-1001).
- Generator aus, Shaker getrennt bzw. ohne Signal (`gesamttest_0.4.0.md`, Regeln für alle Teile). Keine Anregung.
- PSV läuft im Erfassungsmodus (`/Acquisition`, Messköpfe angeschlossen und eingeschaltet),
  genau eine Instanz (`Get-Process PSV`) und **kein PSV-Dialog offen** (am 2026-11-23 war COM
  gesperrt, solange der Einstellungsdialog offen war: „Einstellungen … gesperrt“).
- Die Sperre gilt **nur für die echte PSV**. Gegen den Simulator gibt es keine Sperre.

## Vorbereitung (PowerShell im PyCharm-Terminal)

Die Variablen **in jedem neuen Terminal-Tab neu setzen** (sie gehen sonst verloren). Platzhalter in
`<…>` ohne die spitzen Klammern eintragen. Landet das Terminal im Fortsetzungsmodus (`>>`), mit
Strg+C abbrechen und den Befehl neu eingeben.

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$ARB = "D:\Messdaten\DAL\BA Jakob Busch"
$T   = "$ARB\gesamttest_0.4.0"
$S   = "$T\paket"
$SK  = "$S\tools\skript_messrechner_trockenlauf.py"
$env:PYTHONUTF8 = 1
```

Benötigte Dateien (im Offline-Paket enthalten):

| Datei | Ort am Messrechner | Prüfsumme |
|---|---|---|
| Messrechner-Skript | `$SK` | `$S\SHA256SUMS.txt`, geprüft mit GT-002 |
| Test-Einstellungsdatei vom 2026-11-23 | `$T\vorlagen\test_5000Hz.set` | `c6115fd514ae96b1f610e56234b5a9c0a693e8653a69d3a7b96fe39f356605a8` |

Das Skript hat Modus, Pfade und Politik als Argumente (Pfade stehen als Konstanten oben im Skript:
Messdaten `$T\daten_skript`, `.set` `$T\vorlagen\test_5000Hz.set`; Oberfläche: `$T\daten`, damit sich
beide nicht mischen). An **jeden** Aufruf mit einem PSV-Modus (`--modus nur-lesen`, `trockenlauf`,
`messen-sperre`) `--konfig $KON` anhängen; ohne sie gelten Standardwerte statt `$KON` (Prozessname, Fristen). Hilfe: `& $PY $SK --help`. Bei den PSV-Modi fragt das Skript vor dem Verbinden
und verlangt die Eingabe von `JA`.

| Argument | Wirkung |
|---|---|
| `--modus simulator` (Standard) / `nur-lesen` / `trockenlauf` / `messen-sperre` | siehe Schritte |
| `--halten` | nach dem Modus verbunden bleiben, bis ENTER gedrückt wird |
| `--pausenpunkt bestaetigen` (Standard) / `anhalten` / `fragen` | Skript bestätigt selbst / Skript hält an und endet / Skript wartet auf ENTER |
| `--fehler anhalten` (Standard) / `ueberspringen` / `abbrechen` | Fehlerpolitik |
| `--fehlerprobe parameter` / `einstellungsdatei` | absichtlicher Fehler (SK14) |
| `--bandbreite-hz <Zahl>` | Bandbreite der ersten Messung (Standard 6250, muss PSV-Stufe sein) |

## A. Installation und Import (kein PSV nötig)

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK1 | `& $PY -c "import ldv_automation; print(ldv_automation.__version__)"` | `0.4.0` | | |
| SK2 | `& $PY -c "from ldv_automation.skript import oeffne, Politik, PausenPolitik, MessenGesperrt, GeraetBelegt; print('skript ok')"` | `skript ok`, keine Fehlermeldung | | |
| SK3 | `& $PY -c "import json,importlib.resources as r; print(json.loads(r.files('ldv_automation').joinpath('_build_info.json').read_text('utf-8')))"` | `git_hash` = Hash in `$S\STAND.txt`, `git_dirty` = `False` | | |
| SK4 | `& $PY -m ldv_automation sperre` danach `$LASTEXITCODE`; dazu `echo $env:LOCALAPPDATA` | Erste Zeile „Sperrdatei: …“ mit einem Pfad **unter `%LOCALAPPDATA%`** (Dateiname `betrieb.sperre` im Ordner `ldv_automation`), **nicht** im Messdaten-Ordner; zweite Zeile „Frei.“; Rückgabewert 0. Notieren, ob die Datei schon existiert (`Test-Path "$env:LOCALAPPDATA\ldv_automation\betrieb.sperre"`) | | |
| SK5 | `Get-FileHash $SK -Algorithm SHA256` und `Get-FileHash "$T\vorlagen\test_5000Hz.set" -Algorithm SHA256` | Skript: Wert aus `$S\SHA256SUMS.txt` (notieren, wird in SK15 gebraucht); `.set`: Wert aus der Tabelle oben | | |

## B. Simulator (PSV nicht nötig)

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK6 | `& $PY $SK` danach `$LASTEXITCODE` | Ausgabe: „Modus: simulator (PSV: nein, Simulator)“, Warteschlange mit drei Einträgen (`Skript_Mitte` mit `mittelung.anzahl` 5 und `fft.bandbreite_hz` 6250.0, ein Pausenpunkt, `Skript_Rand`), „Ergebnis: vollstaendig“, „Zusammenfassung: {'fertig': 2}“, „Vollstaendig: ja“, je Messung „Status trockenlauf, Quelle skript“; Rückgabewert 0. PSV wird nicht berührt. Ordner `$T\daten_skript\<Datum>_<Zeit>_trockenlauf` mit `JJJJ-MM-TT_Messergebnis.protokoll.json` (Skript_Mitte), `JJJJ-MM-TT_Messergebnis_2.protokoll.json` (Skript_Rand), `durchgang.ereignisse.jsonl` | | |
| SK7 | Tab 1: `& $PY -m ldv_automation gui --simulator --messdaten "$T\daten"` (Fenster offen lassen). Tab 2 (Variablen neu setzen): `& $PY $SK` | Skript läuft wie SK6 (Rückgabewert 0); die Oberfläche zeigt **kein** „Gesperrt“ und bleibt bedienbar. Danach Fenster schließen | | |

## C. PSV, nur lesen, gegenseitige Sperre

Vorbedingungen prüfen und ankreuzen: ☐ Messköpfe an, PSV läuft mit `/Acquisition`, eine Instanz
(`Get-Process PSV`, PID notieren) ☐ kein PSV-Dialog offen ☐ Generator aus, Shaker getrennt
☐ Abgleichstatus in PSV fotografiert (Foto-Nr.: ____).

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK8 | Tab 1: `& $PY $SK --modus nur-lesen --halten`, `JA` eintippen. **Prozess-ID aus der Ausgabe notieren** | Hinweis „Verbindung mit der ECHTEN PSV …“, nach `JA`: „Verbunden. Sperre fuer die Oberflaeche gehalten.“, „NUR_LESEN: nichts angelegt, nichts gestartet.“, dann die ENTER-Aufforderung (Skript bleibt verbunden). In PSV: keine Bewegung von Laser oder Spiegel, kein Dialog | | |
| SK9 | Tab 2 (bei laufendem SK8): `& $PY -m ldv_automation sperre`, `$LASTEXITCODE`; dann `Get-Content "$env:LOCALAPPDATA\ldv_automation\betrieb.sperre"` | „Gesperrt: Skript läuft – Skript (PID <wie SK8>, seit …, Pfad = `$SK`) …“, Rückgabewert 1. Die Sperrdatei ist **lesbar**, enthält `"zustand": "gehalten"`, `art` `skript`, die PID und den Skriptpfad (Windows-Zweig `msvcrt`: Lesen trotz Sperre) | | |
| SK10 | Tab 2 (SK8 läuft weiter): `& $PY -m ldv_automation gui --psv --betriebsart nur_lesen --messdaten "$T\daten"` | Die Oberfläche startet, zeigt „Gesperrt: Skript läuft (Prozess-ID, Zeit, Skriptpfad)“ und hat die Bedienelemente deaktiviert; **keine** Verbindung zur PSV. Fenster offen lassen | | |
| SK11 | Tab 1: ENTER drücken (Skript trennt) und `$LASTEXITCODE` ansehen | Skript endet mit Rückgabewert 0 ohne Warnungen. In der Oberfläche (Tab 2) endet die Sperranzeige. Die Oberfläche verbindet sich nicht selbst mit der PSV (automatisches Verbinden gibt es nur im Simulator): „Verbinden“ drücken. Danach ist die Oberfläche mit der PSV verbunden und hält die Sperre | | |
| SK12 | Tab 3 (Variablen neu setzen; Oberfläche aus SK11 ist mit der PSV verbunden): `& $PY $SK --modus nur-lesen`, `JA`; danach `$LASTEXITCODE`. Dann `& $PY $SK` (Simulator) | PSV-Modus: „Abbruch: Gesperrt: Die Oberfläche ist verbunden – Oberfläche (PID …, seit …)“, Rückgabewert 2, nichts an PSV geändert. Simulator-Lauf: wie SK6, Rückgabewert 0 (die Sperre stört den Simulator nicht). Danach die Oberfläche schließen | | |
| SK13 | `& $PY -m ldv_automation sperre` | „Frei.“, Rückgabewert 0 (nach SK8 bis SK12 keine Sperre übrig); PSV ohne Dialog | | |

## D. Trockenlauf aus dem Skript gegen die PSV

Voraussetzung: Die Stufenliste der Bandbreite ist lesbar und **enthält 6250 Hz** (Abschnitt 0 von
`../2026-11-23_messrechner/pruefanleitung_bandbreite.md`, sonst mit SK19 (b) vorab prüfen). Sonst
`--bandbreite-hz` auf eine dort gelistete Stufe setzen (nie eine freie Zahl: ADR-031). Der
Trockenlauf ersetzt den Abgleich in PSV (Foto liegt vor).

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK14 | `& $PY $SK --modus trockenlauf`, `JA`; danach `$LASTEXITCODE` | Warteschlange wie SK6. Der Pausenpunkt wird vom Skript bestätigt (Standard `bestaetigen`). Am Ende „Ergebnis: vollstaendig“, „Zusammenfassung: {'fertig': 2}“, „Vollstaendig: ja“, Status `trockenlauf`, Rückgabewert 0; kein Scan, Laser und Spiegel bewegen sich nicht. In `geaenderte_parameter` von `Skript_Mitte`: `mittelung.anzahl` 5, `fft.bandbreite_hz` 6250, `fft.start_frequenz_hz` 0, `fft.end_frequenz_hz` 6250 (Soll gleich Ist). **Notieren:** was PSV nach dem Lauf anzeigt (Bandbreite, Von, Bis, Mittelung). Danach `& $PY -m ldv_automation sperre` → „Frei.“ | | |
| SK15 | Protokoll prüfen: `$D = Get-ChildItem "$T\daten_skript" -Directory \| Sort-Object LastWriteTime \| Select-Object -Last 1` und `Get-Content (Get-ChildItem $D.FullName -Filter *.protokoll.json \| Sort-Object Name \| Select-Object -First 1).FullName -Raw -Encoding UTF8 \| ConvertFrom-Json \| Select-Object schema_version, quelle, status, skript \| ConvertTo-Json -Depth 5` | `schema_version` **4**, `quelle` `skript`, `status` `trockenlauf`; `skript.pfad` = `$SK` (aufgelöst), `skript.sha256` = Wert aus SK5 (Groß-/Kleinschreibung egal), `skript.grund` leer (`null`). Zusätzlich `Select-String -Path "$($D.FullName)\durchgang.ereignisse.jsonl" -Pattern durchgang_start`: Zeile mit `"quelle": "skript"` und `skript` | | |
| SK16 | `& $PY $SK --modus trockenlauf --pausenpunkt anhalten`, `JA` | Das Skript bestätigt nicht: nach `Skript_Mitte` „Angehalten: pausenpunkt …“ auf der Fehlerausgabe, Rückgabewert 1; PSV ohne Dialog. `& $PY -m ldv_automation sperre` danach: Erwartung (aus dem Code) „Frei.“; zeigt sie „verwaist“, ist das ein Befund (dann SK22) | | |
| SK17 | `& $PY $SK --modus trockenlauf --pausenpunkt fragen`, `JA`; am Pausenpunkt erscheint „Pausenpunkt … ENTER zum Bestaetigen“. Erster Lauf: ENTER drücken. Zweiter Lauf: **Strg+C** statt ENTER | ENTER: Durchgang läuft weiter und endet wie SK14. Strg+C: „Abbruch mit Strg+C: Durchgang abgebrochen und getrennt“, Rückgabewert 130, keine Warnung „Beenden unvollständig“; PSV ohne Hänger und ohne Dialog; `sperre` danach „Frei.“ (sonst Befund, SK22) | | |
| SK18 | Fehlerpolitik: (a) `& $PY $SK --modus trockenlauf --fehlerprobe einstellungsdatei`; (b) mit `--fehler ueberspringen`; (c) mit `--fehler abbrechen` (je `JA`). Die dritte Messung verweist absichtlich auf eine nicht vorhandene `.set` (Fehler „Einstellungsdatei fehlt“, ohne Wirkung am Gerät) | (a) `Skript_Mitte` und `Skript_Rand` fertig, dann „[fehler] Messung 'Skript_Fehlerprobe' …: Einstellungsdatei fehlt“ und „Angehalten: fehler …“, Rückgabewert 1. (b) Zusammenfassung `{'fertig': 2, 'fehler': 1, 'uebersprungen': 1}`, „Vollstaendig: NEIN“, Rückgabewert 1 (kein stiller Erfolg). (c) „Abbruch: DurchgangFehlgeschlagen …“, Rückgabewert 1, **ohne** Warnung beim Beenden (kein „Trennen fehlgeschlagen“, kein „Beenden unvollständig“); der Durchgang ist durch die Politik beendet, das Skript trennt sauber und gibt die Sperre frei. In (a), (b) und (c) `& $PY -m ldv_automation sperre` danach „Frei.“. Zeigt `sperre` nach (c) „verwaist“ oder erscheint eine „Warnung (Skript beenden)“, ist das ein Befund (PSV prüfen, dann SK24) | | |
| SK19 | Bewusst falsche Parameter: (a) `& $PY $SK --fehlerprobe parameter` (Simulator, kein PSV); (b) `& $PY $SK --modus trockenlauf --bandbreite-hz 5600` (`JA`) | (a) „Fehlerprobe Parameter: erwartet abgewiesen -> Parameter 'fft.linien': Wert 0 außerhalb des Bereichs ≥ 1“, danach läuft das Skript normal (Rückgabewert 0). (b) „Abbruch, Start abgelehnt: … Bandbreite 5600 Hz ist keine PSV-Stufe (Stufen: …)“, Rückgabewert 1, **nichts** an PSV geschrieben, kein Protokoll. Die Stufen der Meldung mit der PSV-Liste vergleichen | | |

## E. Messen ist gesperrt

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK20 | `& $PY $SK --modus messen-sperre`, `JA`; danach `$LASTEXITCODE`. Vorher: Generator aus, Shaker getrennt | „OK, erwartet: MessenGesperrt -> Messen gegen die echte PSV braucht freigabe=…“, Rückgabewert 0. In PSV startet **nichts**: kein Scan, Laser und Spiegel unbewegt, Generator aus, kein neuer Durchgangsordner unter `$T\daten_skript`. **Erscheint stattdessen „ACHTUNG: starte_messung wurde NICHT gesperrt“ (Rückgabewert 3):** PSV sofort ansehen, laufende Messung in PSV abbrechen, Befund sichern, nichts weiter testen | | |

## F. Verwaiste Sperre

Nur mit `NUR_LESEN` testen, nie während eines Trockenlaufs.

| Nr | Befehl | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| SK21 | Tab 1: `& $PY $SK --modus nur-lesen --halten`, `JA`, **PID notieren**. Tab 2: `& $PY -m ldv_automation sperre --aufheben`, `$LASTEXITCODE` | Eine **lebende** Sperre wird nie aufgehoben: „Nicht aufgehoben: …“ mit der Halterangabe, Rückgabewert 1; Tab 1 bleibt verbunden | | |
| SK22 | Tab 2: `Stop-Process -Id <PID aus SK21> -Force` (hartes Beenden; die im Skript ausgegebene PID verwenden, nicht im Task-Manager raten). Dann `& $PY -m ldv_automation sperre`, `$LASTEXITCODE` | „Gesperrt: verwaiste Sperre – Skript (PID …) hat die Sperre nicht freigegeben … gezielt aufheben: python -m ldv_automation sperre --aufheben“, Rückgabewert 1 (das Betriebssystem hat die Dateisperre beim Prozessende gelöst, der Inhalt sagt noch „gehalten“). Inhalt ansehen: `Get-Content "$env:LOCALAPPDATA\ldv_automation\betrieb.sperre"` | | |
| SK23 | Mit der verwaisten Sperre: `& $PY $SK --modus nur-lesen`, `JA`. PSV prüfen (läuft, kein Dialog, `Get-Process PSV`) | „Abbruch: Gesperrt: verwaiste Sperre …“, Rückgabewert 2 (fail-closed: auch die Oberfläche würde nicht mit der PSV verbinden). Der Simulator-Lauf `& $PY $SK` funktioniert trotzdem (Rückgabewert 0) | | |
| SK24 | Erst nach der PSV-Prüfung aus SK23 (die verwaiste Sperre stammt aus dem harten Beenden in SK22; nach SK18c bleibt keine zurück): `& $PY -m ldv_automation sperre --aufheben`, danach `& $PY -m ldv_automation sperre` | „Verwaiste Sperre aufgehoben (bisheriger Halter: Skript (PID …))“, Rückgabewert 0; danach „Frei.“. Ein erneuter `--modus nur-lesen`-Lauf (`JA`, ENTER nicht nötig ohne `--halten`) verbindet wieder | | |

## Auswertung und Ergebnis

- Befunde mit Nummer, Meldung, Rückgabewert und Uhrzeit im Protokoll (Abschnitt 4 und 5)
  eintragen. Die Durchgangsordner aus `$T\daten_skript` (Protokolle, `durchgang.ereignisse.jsonl`)
  und die Sperrdatei-Inhalte aus SK9 und SK22 sichern (Teil 10).
- **Gesamtbild für die Thesis:** Ob der Windows-Zweig der Betriebssperre am Gerät trägt (SK9, SK12,
  SK21 bis SK24), ob der Trockenlauf aus dem Skript dieselben Werte setzt wie aus der Oberfläche
  (SK14, SK15) und ob Messen gesperrt bleibt (SK20).
- Abschluss: Jakob entscheidet je Punkt „bestanden / Befund“. Danach `/laborbuch`; erst dann gilt
  der Stand „am Gerät bestätigt“.
