# Installation und Gesamttest der Version 0.4.0 am Messrechner

Stand: 2026-12-30, Paket FINAL-AUSL. Diese Anleitung ersetzt alle früheren Installationsanleitungen, Ablaufpläne und
Checklisten in diesem Ordner. Du brauchst dazu nur das Offline-Paket und `protokoll_gesamttest_0.4.0.md` zum Ausfüllen.
Die übrigen Prüfanleitungen sind Vertiefungen; wo du sie brauchst, steht es beim Schritt. Alle genannten Dateien liegen im Paket
unter `anleitung\`. (Im Repository liegen sie in diesem Ordner, in `software/docs/` sowie als
`2026-11-02_prototyp/anleitung_test_set.md` und `2026-11-09_pruefdateien-warteschlange/versuchsplan.md` unter `in_progress/versuche/`.)

**Kein Punkt gilt als bestanden, bevor du ihn bestätigt hast.** Im Simulator und gegen eine nachgebildete PSV ist die
Software automatisch getestet. An der echten PSV sind nur Verbinden, Lesen und Trockenläufe erprobt (23.11. und 3.12.);
ein Scan, das Setzen von Einstellungen über die Oberfläche und jede Anregung sind dort noch nie gelaufen.
„Muss erscheinen“ ist deshalb das erwartete Verhalten, kein Messergebnis.

## Inhalt und Zeitbedarf

Die Zeiten sind **Schätzungen**, nicht gemessen. Trage die tatsächliche Dauer im Protokoll ein.

| Teil | Inhalt | Risiko | Schätzung | Braucht |
|---|---|---|---|---|
| 0 | Installation und Prüfung | keins | 30 min | Offline-Paket |
| 1 | Simulator | keins | 30 min | – |
| 2 | nur lesen | gering | 45 min | PSV, Messköpfe an |
| 3 | Trockenlauf | ändert PSV-Einstellungen und Abgleich | 45 min | Ausgangsstand gesichert |
| 4 | ein Scan ohne Anregung | Laser und Spiegel bewegen sich | 45 min | **Freigabe Scan** |
| 5 | Warteschlange, Wiederholung, Zeitvergleich | wie Teil 4 | 90 min | Teil 4 ohne Befund |
| 6 | Einstellungen setzen, zurücklesen, `.set` | schreibt in PSV | 60 min | Ausgangsstand gesichert |
| 7 | Anregung | **Shaker bewegt sich** | 120 min | **Freigabe Anregung, Amplitude vom Betreuer** |
| 8 | Auswerten, Bericht, Benachrichtigung | keins | 120 min | Messdateien |
| 9 | Prüfdateien für Fragen der Auswertung | wie Teil 7 | 90 min | **Freigabe Anregung** |
| 10 | Abschluss und Sicherung | keins | 30 min | Datenträger |

Das sind zusammen etwa anderthalb Tage. **Wenn die Zeit knapp ist**, sind diese Schritte für die Thesis am wichtigsten:
Teil 0, GT-201 bis GT-203, GT-205, GT-209, GT-301, Teil 4, GT-501 bis GT-506, GT-601, GT-602, GT-701, GT-702, GT-705 bis GT-709 (mit GT-706a, GT-707a und GT-707b), GT-712, GT-801, GT-802, GT-805, GT-807, GT-813 und Teil 10.
Von GT-703 brauchst du dabei nur das Anlegen der Dateien mit Offset 0 V, nicht die Probe.

---

## Sicherheit: vor dem ersten Schritt lesen

### Not-Aus-Weg (in dieser Reihenfolge)

1. **Shaker: Verstärker aus** bzw. Shaker vom Verstärker trennen. Das stoppt den **Shaker** immer, auch wenn Software oder PSV hängen.
   Laser und Spiegel laufen dabei weiter.
2. **Laser: Abschalten auf dem Weg, den der Betreuer hier einträgt** (vor Teil 4 ausfüllen): ______________________________
   Bei Gefahr durch den Strahl ist das der erste Schritt.
3. **In PSV die Messung stoppen und den Generator ausschalten.** Von Hand stoppen darfst du jederzeit.
4. Erst danach die Software: in der Oberfläche „Abbrechen …“ (F8), in der Anregungsleiste „Stopp“, im Skript **einmal** Strg+C.
   Nach Strg+C warten, nicht noch einmal drücken und das Fenster nicht schließen (bis zu 155 s).

Verlasse dich bei Gefahr nie auf Schritt 4. Blockiert der Scan-Aufruf der PSV bis zum Scanende (das klärt GT-402), wirkt
ein Abbruch in der Software erst, wenn der Scan zu Ende ist.

### Freigaben, die du vorher brauchst

| Freigabe | Von wem | Für | Erhalten (Datum, Name) |
|---|---|---|---|
| Scan mit diesem Aufbau, Laserregeln | Betreuer bzw. Verantwortliche | Teil 4, 5, 7, 9 | im Protokoll |
| Anregung mit Shaker | Betreuer | Teil 7, 9 | im Protokoll |
| Höchste Amplitude in V | **vom Betreuer festgelegt** | GT-702 bis GT-712, Teil 9 | im Protokoll |

Für die Amplitude steht hier absichtlich kein Wert. Ohne Wert vom Betreuer entfallen Teil 7 und Teil 9.

### Regeln für alle Teile

- **Generator aus und Shaker getrennt** (oder Verstärker aus) in den Teilen 1 bis 6.
- Laser und Messpunkt stellt die Software nie. Das machst du in PSV; die Software prüft es auch nicht.
- Während die Software misst, **nichts von Hand in PSV starten**. Sie könnte deinen Scan für ihren eigenen halten. Stoppen ist immer erlaubt.
- **Kein PSV-Dialog offen**, wenn die Software etwas in PSV schreibt oder startet (am 23.11. war PSV sonst „gesperrt“).
- Genau eine PSV-Instanz und nur ein Programm an der PSV: Oberfläche **oder** Skript.
- Messdaten nie unter `PyCharmProject` ablegen, Rohdateien nie überschreiben, zum Auswerten Kopien verwenden.
- Eine Abweichung ist ein **Befund**: Meldung wörtlich, Uhrzeit, Ordner, `$LASTEXITCODE` und Foto notieren. Vor Ort nichts am Code ändern.

### Wann du abbrichst

| Beobachtung | Dann |
|---|---|
| Laser, Spiegel oder Shaker bewegen sich in Teil 1 bis 3 | Not-Aus-Weg, keine weiteren Tests an der PSV, Befund |
| Der Generator ist an, obwohl er aus sein soll | Not-Aus-Weg, Befund, erst nach Klärung weiter |
| „Generator nicht bestätigt aus“ oder „Der Generator gibt möglicherweise noch aus“ | Verstärker aus, Generator in PSV prüfen, keine weitere Anregung |
| `GERAET_UNKLAR` bzw. „Gerätezustand unklar“ | PSV ansehen und stoppen, dann `sperre` prüfen (GT-010); keine Anregung, bis die Ursache klar ist |
| Die Software meldet „fertig“, während PSV noch scannt | keine weiteren Messungen mit der Software, Befund |
| PSV reagiert nicht mehr | Verstärker aus, Betreuer holen, PSV nicht über die Software neu starten |

---

## Teil 0: Installation

### 0.1 Vorbereitung am eigenen Rechner (mit Internet, einmalig)

Voraussetzung: das Repository als Klon oder ZIP und Python ab 3.11. Das Skript kopiert alles, ergänzt das 77 MB große
PySide6-Wheel und prüft jede Prüfsumme. Der Zielordner muss leer sein und außerhalb des Repositorys liegen:

```powershell
cd <Ordner des Repositorys>
python in_progress/versuche/naechster-termin_messrechner/stick_bauen.py zusammenstellen --ziel E:/ldv_0.4.0
```

Am Ende muss „Paket vollständig: … Dateien, … MB“ stehen (rund 120 MB). Bei „FEHLER“ das Paket nicht verwenden.
Zusätzlich mitnehmen: `Input/20261012_ref_Mitte.svd` (27 MB, falls am Messrechner keine Kopie mehr liegt), die schriftliche
Freigabe mit der Amplitude, einen leeren Datenträger zum Sichern und das Protokoll.

### 0.2 Kopieren und Variablen setzen

Kopiere `E:\ldv_0.4.0` vollständig nach `D:\Messdaten\DAL\BA Jakob Busch\gesamttest_0.4.0\paket`. Öffne PowerShell
(PyCharm-Terminal) und füge diesen Block ein. **Er ist in jedem neuen Tab wieder nötig.** Steht `>>` in der Zeile, Strg+C drücken und neu eingeben.

```powershell
$ARB = "D:\Messdaten\DAL\BA Jakob Busch"
$PY  = "$ARB\PyCharmProject\.venv\Scripts\python.exe"
$T   = "$ARB\gesamttest_0.4.0"
$S   = "$T\paket"
$SK  = "$S\tools\skript_messrechner_trockenlauf.py"
$SM  = "$S\tools\skript_messen_pruefung.py"
$TST = "$T\vorlagen\test_5000Hz.set"
$SET = "$T\vorlagen\kurz_9punkte.set"
$KON = "$T\konfig\messrechner.json"
$REF = "$T\daten_kopien\20261012_ref_Mitte.svd"
$env:PYTHONUTF8 = 1
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
function Letzter($ordner) { (Get-ChildItem $ordner -Directory | Sort-Object LastWriteTime | Select-Object -Last 1).FullName }
function Protokolle($ordner) { Get-ChildItem (Letzter $ordner) -Filter *.protokoll.json | Sort-Object Name | ForEach-Object { Get-Content $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json } }
function Uebersicht($ordner) { Letzter $ordner; Protokolle $ordner | Select-Object name, versuch, status, schema_version, quelle, git_hash, dauer_s, messpunkte_anzahl, messdatei | Format-List }
function Zeig($ordner, $feld) { Protokolle $ordner | ForEach-Object { "--- " + $_.name; $_.$feld | ConvertTo-Json -Depth 6 } }
```

Die Funktionen lesen immer den **neuesten** Durchgangsordner unter `$ordner`: `Uebersicht` zeigt die Kopfdaten seiner Messprotokolle, `Zeig` ein einzelnes Feld. Einmalig die Ordner anlegen:

```powershell
mkdir "$T\daten","$T\daten_skript","$T\daten_sim","$T\daten_kopien","$T\vorlagen","$T\konfig","$T\ergebnisse","$T\bilder" -Force | Out-Null
Copy-Item "$S\vorlagen\test_5000Hz.set" $TST
Copy-Item "$S\konfig\beispiel_messrechner.json" $KON
```

Lege eine Kopie der Beispieldatei als `$REF` ab. Lange Ausgaben speicherst du, indem du `| Tee-Object "$T\ergebnisse\GT-xxx.txt"` anhängst
(nicht bei Befehlen, die eine Eingabe wie `JA` verlangen; dort die Ausgabe markieren und kopieren). Die Skripte aus dem Paket immer von
`$S` starten; dort nichts ändern, sonst stimmen die Prüfsummen nicht mehr.

### 0.3 Installieren und prüfen

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-001 | Die Ordner vom 23.11. und 3.12. (`$ARB\daten…`, `$ARB\termin_2026-12-03`) auf den Datenträger kopieren | Kopie vollständig (gleiche Dateizahl) | Dateizahl, Ziel | nicht installieren, bevor die Daten gesichert sind |
| GT-002 | Prüfsummen prüfen: Block A | „0 falsch“ | Zahl der Dateien | Paket neu kopieren, nichts installieren |
| GT-003 | `& $PY --version`, danach `& $PY -m pip freeze` in `$T\ergebnisse\pip_vorher.txt` schreiben (Block B) | `Python 3.11.9`; in der Datei steht `ldv-automation` mit 0.3.0 | Version | andere Python-Version: Weg „Frisch“ (0.4) |
| GT-004 | Oberfläche und Skripte schließen, dann Block C ausführen | `Successfully installed ldv-automation-0.4.0` | – | „No matching distribution“: Pfad `$S` prüfen; sonst 0.4 |
| GT-005 | `& $PY -m pip check` | `No broken requirements found.` | Ausgabe | Block D, dann wiederholen |
| GT-006 | Version und Commit: Block E | `0.4.0`, `git_dirty: False`, Git-Hash **gleich** `$S\STAND.txt` | Git-Hash | Block C mit `--force-reinstall` statt `--upgrade` |
| GT-007 | `& $PY -c "import PySide6.QtCore, numpy, matplotlib, win32com.client; print('ok')"` | `ok` | – | Block D |
| GT-008 | `& $PY -m ldv_automation selbsttest --ordner "$T\daten_sim" --konfig $KON` | letzte Zeile „Selbsttest bestanden“, `$LASTEXITCODE` 0 (etwa 40 s) | – | Ausgabe sichern, nicht weiter |
| GT-009 | `& $PY -m pip freeze` nach `$T\ergebnisse\pip_nachher.txt` und mit `pip_vorher.txt` vergleichen | nur `ldv-automation` hat sich geändert | Unterschiede | notieren |
| GT-010 | `& $PY -m ldv_automation sperre` | Pfad unter `%LOCALAPPDATA%`, dann „Frei.“ | Pfad | „verwaist“: PSV ansehen (kein Scan, Generator aus), dann `sperre --aufheben` |

**Block A: Prüfsummen**

```powershell
$falsch = 0; $zahl = 0
foreach ($z in Get-Content "$S\SHA256SUMS.txt" -Encoding UTF8) {
  $soll, $name = $z -split '  ', 2; $zahl++
  if ((Get-FileHash (Join-Path $S $name) -Algorithm SHA256).Hash -ne $soll) { $falsch++; "FALSCH: $name" }
}
"$zahl Dateien, $falsch falsch"
```

**Block B: Stand vorher**

```powershell
& $PY -m pip freeze | Out-File "$T\ergebnisse\pip_vorher.txt" -Encoding utf8
```

**Block C: Aktualisierung 0.3.0 auf 0.4.0 (Normalfall).** 0.4.0 hat keine neuen Laufzeitpakete.

```powershell
& $PY -m pip install --no-index --no-deps --upgrade "$S\wheelhouse\ldv_automation-0.4.0-py3-none-any.whl"
```

**Block D: Laufzeitpakete aus dem Paket nachinstallieren** (nur wenn GT-005 oder GT-007 fehlschlägt; pip prüft dabei die Prüfsummen)

```powershell
& $PY -m pip install --no-index --find-links "$S\wheelhouse" -r "$S\requirements_messrechner.txt"
```

**Block E: Version und Commit**

```powershell
& $PY -c "import ldv_automation as l; from ldv_automation.protokoll.version import ermittle_build_info as e; i=e(); print(l.__version__, 'git_hash:', i.git_hash, 'git_dirty:', i.git_dirty)"
Get-Content "$S\STAND.txt" -Encoding UTF8
```

### 0.4 Frisch installieren (nur wenn die vorhandene Umgebung unbrauchbar ist)

Die alte Umgebung bleibt unberührt. Danach zeigt `$PY` auf die neue; **ändere die Zeile auch in deinem Variablenblock.**

```powershell
& $PY -m venv "$T\venv"            # oder: py -3.11 -m venv "$T\venv"
$PY = "$T\venv\Scripts\python.exe"
& $PY -m pip install --no-index --find-links "$S\wheelhouse" -r "$S\requirements_messrechner.txt"
& $PY -m pip install --no-index --no-deps "$S\wheelhouse\ldv_automation-0.4.0-py3-none-any.whl"
```

Danach GT-005 bis GT-010.

### 0.5 Zurück auf 0.3.0

Nur wenn 0.4.0 nicht benutzbar ist. Das Wheel liegt vermutlich noch in `$ARB\termin_2026-12-03\download`:

```powershell
& $PY -m pip install --no-index --no-deps --force-reinstall "$ARB\termin_2026-12-03\download\ldv_automation-0.3.0-py3-none-any.whl"
```

0.3.0 lehnt die neue Konfigurationsdatei ab, weil sie unbekannte Schlüssel enthält; verwende dann die alte. Den Grund für den Rückweg notieren.

---

## Teil 1: Simulator (PSV nicht nötig)

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-101 | `& $PY $SK`, danach `$LASTEXITCODE` | „Ergebnis: vollstaendig“, „Zusammenfassung: {'fertig': 2}“, Rückgabewert 0 | – | Ausgabe sichern, nicht weiter |
| GT-102 | `& $PY -m ldv_automation gui --simulator --messdaten "$T\daten_sim" --konfig $KON` | Fenster mit den Reitern „Messen“, „Auswerten“ und „Einstellungen“, Betriebsart SIMULATOR | Startdauer | Meldung wörtlich |
| GT-103 | Im Reiter „Messen“ zwei Messungen anlegen (Strg+N, als Einstellungsdatei `$TST`), dazwischen ein Pausenpunkt (Strg+Umschalt+N). Mit ▲▼ umsortieren, speichern (Strg+S), eine Messung entfernen, Datei wieder laden (Strg+O) | Reihenfolge und Einträge wie gespeichert | – | Schritt und Meldung |
| GT-104 | Start (F5). Während die erste Messung läuft, eine dritte Messung einfügen. Am Pausenpunkt mit F7 bestätigen | Durchgang hält am Pausenpunkt und läuft erst nach F7 weiter; auch die dritte Messung wird fertig | – | wie oben |
| GT-105 | Neuer Durchgang: Pausieren (F6), fortsetzen, dann „Abbrechen …“ (F8) und im Dialog bestätigen | Pause wirkt nach der laufenden Messung, Abbruch beendet den Durchgang | – | wie oben |
| GT-106 | Lesbarkeit bei 125 % Skalierung und kleinem Fenster (1366×768) in allen drei Reitern | nichts abgeschnitten oder überlappt | Foto bei Mangel | nur notieren |

---

## Teil 2: Nur lesen am Gerät

Vorbereitung: Messköpfe einschalten, **danach** PSV im Erfassungsmodus starten, kein Dialog offen, Generator aus, Shaker getrennt.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-201 | In PSV von Hand: Abgleichstatus fotografieren und die aktuellen Einstellungen als `$T\vorlagen\ausgang.set` speichern | Datei vorhanden | Foto-Nr. | ohne diese Sicherung kein Teil 3 |
| GT-202 | `& $PY $SK --modus nur-lesen --halten --konfig $KON`, `JA` eintippen. In einem zweiten Tab (Variablen setzen): `& $PY -m ldv_automation sperre`. Danach im ersten Tab ENTER | „Verbunden.“; im zweiten Tab „Gesperrt: Skript läuft …“ mit derselben Prozess-ID; am Gerät bewegt sich nichts | PID | GT-010, Meldung wörtlich |
| GT-203 | `& $PY -m ldv_automation gui --psv --betriebsart nur_lesen --messdaten "$T\daten" --konfig $KON`, dann „Verbinden“ und „Gerät …“ | NUR LESEN; Dialog zeigt PSV-Version, Zahl der Messpunkte, Generator aus | Version, Punktzahl | Meldung wörtlich |
| GT-204 | Im Reiter „Einstellungen“ „Aus PSV zurücklesen“ und Bandbreite, Linien, Mittelung, Fenster mit der Anzeige in PSV vergleichen | gleiche Werte; nicht lesbare Felder stehen als „–“ mit Grund | abweichende Felder | Foto von beiden Anzeigen |
| GT-205 | Oberfläche schließen. `& $PY "$S\tools\erkundung\psv_einstellungen_erkunden.py" --out "$T\ergebnisse\erkundung"` (1 bis 2 min) | „Status: vollstaendig“, `$LASTEXITCODE` 0, in PSV ändert sich nichts | Status | Vertiefung und Abbruchkriterien: `pruefanleitung_einstellungen_lesen.md` |
| GT-206 | Prozessname: `Get-Process PSV` | genau ein Prozess `PSV` | PID | anderer Name: in `$KON` den Schlüssel `psv_prozessname` anpassen, **mit** `.exe` (Standard `PSV.exe`; `Get-Process` zeigt den Namen ohne Endung) |
| GT-207 | Mittelungszahl je Punkt der Beispieldatei (PSV muss sie nicht geöffnet haben): `& $PY "$S\tools\punkte_lesen.py" $REF "$T\ergebnisse\punkte_ref.csv" --label 288 162 310` | Erwartet aus dem eigenen Leser: Label 288: 25, 162: 22, 310: 19; „verschieden 0“ | drei Zahlen, letzte Zeile | Zahlen notieren; ein Unterschied widerlegt eine Annahme der Auswertung |
| GT-208 | Restliche Sperrtests: `pruefanleitung_skript.md`, SK10 bis SK13 und SK21 bis SK24 | wie dort | je SK-Nummer | wie dort |
| GT-209 | **Generatorstand lesbar?** Vor Teil 3 und vor der ersten Messung. Wie GT-203 verbinden, „Gerät …“: Zeile „Generator“ ablesen. Danach im Reiter „Einstellungen“ „Aus PSV zurücklesen“: Felder des Generators mit Offset ablesen. Im Bericht aus GT-205 den Abschnitt „Generator“ ansehen (dort steht die Anzahl; „Gerät …“ nennt sie nur bei mehr als einem, den Offset nur bei aktivem Generator) | genau **ein** Generator; `GeneratorsOn`: nein, Aktiv: nein, Amplitude und Offset als Zahl in V, gleich wie in PSV; nirgends „unbekannt“, „–“ oder `FEHLER` | Anzahl, GeneratorsOn, Aktiv, Amplitude, Offset, je „lesbar: ja/nein“ | Siehe Kasten unter der Tabelle |

**Warum GT-209 vorab nötig ist:** Die Software misst nur, wenn sie den Generator lesen kann:

- Ist „Aktiv“ (`Active`) oder `GeneratorsOn` nicht lesbar oder meldet PSV nicht genau einen Generator, **verweigert sie jede Messung, über die
  Oberfläche und aus dem Skript, auch ohne Anregung**.
- Ist nur Amplitude oder Offset nicht lesbar, verweigert sie jede Messung **mit** Anregung (Teil 7).
- Mögliche Texte vor „Scan verweigert. …“: „Generatorzustand (Active) nicht lesbar“, „Signalausgabe (GeneratorsOn) nicht lesbar“, „Signalausgabe schon
  ein (GeneratorsOn)“, „PSV meldet keinen Generator …“, „PSV meldet … Generatoren, zulässig ist genau einer“, „Amplitude und Offset des Generators nicht lesbar“.

Das ist Absicht. Ist etwas nicht lesbar oder gibt es nicht genau einen Generator: Werte und Meldung wörtlich notieren, den Ordner `$T\ergebnisse\erkundung`
sichern und melden. **Nicht umgehen**, also nichts an Code oder Prüfung ändern. Teil 3 und Teil 8 sind trotzdem möglich. Betrifft es den ersten Punkt, entfallen Teil 4, 5 und 7
bis zur Rückmeldung, beim zweiten nur Teil 7.

---

## Teil 3: Trockenlauf (ändert Einstellungen, misst nicht)

Ein Trockenlauf lädt die `.set` in PSV. **Dabei ersetzt PSV die Messpunkte und den 3D-Abgleich.** Voraussetzung ist GT-201.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-301 | `& $PY $SK --modus trockenlauf --konfig $KON`, `JA` | „Ergebnis: vollstaendig“, 2 fertig, Rückgabewert 0; kein Scan, Laser und Spiegel still | Dauer | Abbruchregeln |
| GT-302 | `Uebersicht "$T\daten_skript"`, dann `Zeig "$T\daten_skript" geaenderte_parameter` | `schema_version` 4, `status` `trockenlauf`, `quelle` `skript`, `git_hash` wie GT-006; Bandbreite 6250, Mittelung 5 | abweichende Werte | Protokolldatei sichern |
| GT-303 | `& $PY $SK --modus trockenlauf --bandbreite-hz 5600 --konfig $KON`, `JA` | Ablehnung „… 5600 Hz ist keine PSV-Stufe (Stufen: …)“, Rückgabewert 1 | Stufenliste | Meldung wörtlich |
| GT-304 | `& $PY $SK --modus messen-sperre --konfig $KON`, `JA` | „OK, erwartet: MessenGesperrt“, Rückgabewert 0, kein Scan | – | „NICHT gesperrt“: sofort in PSV stoppen, Ende der Tests |
| GT-305 | Oberfläche mit `--psv --betriebsart trockenlauf` wie GT-203 starten, verbinden, eine Messung mit `$TST` anlegen, Start (F5) und „Trockenlauf starten“ | Durchgang endet fertig, keine `.svd` | – | Meldung wörtlich |
| GT-306 | Abgleich im Protokoll: `Zeig "$T\daten" abgleich`. Werte mit PSV vergleichen | Feld vorhanden; Werte in m und rad | Qualität, Einheit in PSV | Vertiefung: `pruefanleitung_abgleich.md` (AB1 bis AB11) |
| GT-307 | PSV-Prozesse beim Start: Im Startdialog aus GT-305 auf Warnungen achten. Laufen **zufällig** zwei PSV-Instanzen, den Text notieren; eine zweite nicht extra starten | bei einer Instanz keine Warnung; bei zwei Warnung mit beiden PIDs, Start bleibt möglich | PIDs, Text | Vertiefung: `pruefanleitung_psv_prozesspruefung.md` |
| GT-308 | Fehlerfälle und Abbruch aus dem Skript: `pruefanleitung_skript.md`, SK16 bis SK19; dazu `pruefanleitung_skript_flaky.md` | wie dort | je Nummer | wie dort |

Für Durchgänge aus der Oberfläche steht statt `$T\daten_skript` der Ordner `$T\daten`.

---

## Teil 4: Ein Scan ohne Anregung

Ab hier bewegt sich der Laser. **Nur mit Freigabe für den Scan.** Generator aus, Shaker getrennt oder Verstärker aus.

Lege zuerst in PSV von Hand die Einstellungsdatei `$SET` (`kurz_9punkte.set`) an: Messmodus FFT, 9 Messpunkte (3×3) auf
dem Prüfling, gültiger Abgleich, **Generator aus**, Bandbreite 1000 Hz, 1600 Linien, Fenster Rechteck, Mittelung komplex 3. Damit
dauert der Scan mindestens 43 s (9 Punkte · 3 Mittelungen · 1,6 s), also deutlich länger als die Wartefristen der Software.
Allgemeine Hinweise zum Anlegen: `anleitung_test_set.md`.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-401 | Oberfläche schließen. Ein Scan mit Zeitprotokoll: Block G, `JA` eintippen. Eine Person beobachtet PSV und notiert die Uhrzeit, zu der der Scan beginnt und endet | Scan läuft über 9 Punkte; am Ende Status `fertig`, Rückgabewert 0; `.svd`, `.protokoll.json` und `.einstellungen.set` im Ordner | Ordner, Dauer, Uhrzeiten | Abbruchregeln; CSV sichern |
| GT-402 | Ablesetabelle unten ausfüllen | – | (a) bis (e) | – |
| GT-403 | Frequenzachse: `Zeig "$T\daten" achsenabgleich` | `status` `geprueft`; `soll.linien` und `ist.linien` je 1600; beide `delta_f_hz` 0,625 | `delta_f_psv_hz` | Vertiefung: `achsenabgleich.md`, Ablauf G |
| GT-404 | Messdatei in der Software öffnen (Reiter „Auswerten“, Strg+Umschalt+O) | lädt ohne Formatfehler, 9 Punkte. Ohne Anregung enthält sie nur Rauschen | Meldungen des Prüfdialogs | `.svd` sichern (wichtigster Befund für den Leser) |
| GT-405 | Skriptmessung mit Freigabe: `& $PY $SM --schritt messen --messdaten "$T\daten_skript" --set $SET --konfig $KON` | erste Zeile nennt `$KON` und beide Fristen; Zeilen `IST: Ergebnis=…VOLLSTAENDIG`, `skript_freigabe=ja` | Ordner | Zeilen SOLL und IST notieren |
| GT-406 | Verweigerungen: dieselbe Zeile (auch hier `--konfig $KON`) mit `--schritt ohne-freigabe`, dann `--schritt ohne-zeitlimit` | je `IST: MessenGesperrt: …`, **kein** Scan | Wortlaut | Scan läuft an: in PSV stoppen, Ende der Tests |
| GT-407 | dieselbe Zeile mit `--schritt vorpruefung` und `--konfig $KON` | M1 fertig; M2 endet als Fehler `vorpruefung`, `versuch=1` | – | notieren |
| GT-408 | dieselbe Zeile mit `--schritt wiederholgrenze --zeitlimit-s 2` und `--konfig $KON` | entweder drei Versuche mit Fehler `zeitlimit` oder „Gerätezustand unklar“ (wenn der Aufruf blockiert) | welche Variante | PSV prüfen, danach GT-010 |
| GT-409 | Oberfläche: starten wie GT-305, verbinden, Betriebsart auf MESSEN stellen und im Dialog „Messen freischalten“ „Freischalten“ drücken. Eine Messung mit `$SET`, Start (F5), `MESSEN` eintippen, „Messung starten“. Nach etwa 15 s „Abbrechen …“ (F8) und bestätigen | Scan stoppt, Durchgang abgebrochen, PSV steht auf „gestoppt“ | Sekunden zwischen Bestätigen und Stopp | Scan läuft weiter: in PSV stoppen |

**Block G: Scan mit Zeitprotokoll**

```powershell
& $PY "$S\tools\scan_ablauf_messen.py" --set $SET --messdaten "$T\daten" --konfig $KON --aus "$T\ergebnisse\scan_ablauf_1.csv"
```

**Ablesetabelle zu GT-402** (aus der Bildschirmausgabe bzw. der CSV, Spalte `Uhrzeit`)

| Zeichen | Ereignis | Quelle | Wert |
|---|---|---|---|
| (a) | Dauer des Aufrufs `ScanEx` in s | Zeile „ScanEx zurückgekehrt … (Dauer …)“ | |
| (b) | Uhrzeit, zu der die Software den Scan nachgewiesen hat | Zeile „Scan nachgewiesen“ | |
| (c) | Datei erscheint: Uhrzeit und erste Größe; letzte Änderung | Zeilen „Datei neu“, „Datei gewachsen“ | |
| (d) | PSV zeigt „läuft“ von … bis … | Beobachtung | |
| (e) | Durchgang beendet | Zeile „Durchgang: BEENDET“ | |

| Ergebnis | Bedeutung | Folge |
|---|---|---|
| (a) ist kurz (unter etwa 1 s) | `ScanEx` kehrt sofort zurück | Abbruch und Zeitlimit wirken während des Scans; weiter mit Teil 5 |
| (a) ist länger als etwa 1 s, bis hin zur Dauer des Scans, **oder du bist unsicher** | `ScanEx` **blockiert** oder es ist unklar; beides wird gleich behandelt | Teil 5 und 6 sind möglich. **Keine Anregung durch die Software: GT-705 bis GT-711 entfallen**, bis das besprochen ist (GT-712 „alles aus“ machst du immer): Die Software kann den Generator dann während des Scans nicht abschalten |
| zwischen Rückkehr und (d) liegen mehr als 10 s | Frist `scan_anlauf_frist_s` zu kurz | Befund; Schlüssel in `$KON` erhöhen, GT-401 mit neuer CSV wiederholen. Der Wert wirkt nur in Aufrufen mit `--konfig $KON` (Oberfläche neu starten) |
| (c) liegt vor (d), Abstand über 2 s | `scan_ruhe_s` zu kurz | wie oben |
| (e) liegt vor dem Ende von (d) | Software meldet zu früh „fertig“ | keine weiteren Messungen mit der Software |

---

## Teil 5: Warteschlange, Wiederholung und Zeitvergleich (ohne Anregung)

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-501 | Oberfläche wie in GT-409 in die Betriebsart MESSEN bringen. `$S\konfig\GT5_wiederholung_3x.warteschlange.json` laden (Strg+O) | drei Messungen „Wiederholung 1“ bis „3“, Einstellungsdatei `$SET` | – | Pfad in der Messung anpassen |
| GT-502 | Uhrzeit notieren, Start (F5), `MESSEN`, „Messung starten“. Danach **nichts** an PSV anfassen | drei Messungen fertig; Dateien `…_Messergebnis.svd`, `…_2.svd`, `…_3.svd` im selben Ordner | Start, Ende, Bedienzeit, Fehler | Protokolle sichern |
| GT-503 | `Uebersicht "$T\daten"` | dreimal `fertig`, je 9 Punkte | drei Dauern | – |
| GT-504 | Dieselbe Reihe von Hand in PSV: `$SET` laden, Scan starten, Datei als `hand_1.svd` speichern und protokollieren, dreimal hintereinander | drei Dateien | Start, Ende, Bedienzeit, Fehler | – |
| GT-505 | GT-502 und GT-504 noch zweimal wiederholen, dabei die Reihenfolge wechseln (Hand zuerst, Software danach) | je drei Werte | Zeitvergleichstabelle im Protokoll | bei Zeitmangel mindestens einmal |
| GT-506 | Verschachtelt: Durchgang starten und währenddessen einen Pausenpunkt vor die letzte Messung setzen, am Pausenpunkt F7 | hält an und läuft nach F7 weiter | – | Meldung wörtlich |
| GT-507 | Fehlerfall: Messung 2 auf eine nicht vorhandene `.set` umstellen, einmal ohne und einmal mit Kästchen „bei Fehler überspringen“ | ohne: Durchgang wartet auf deine Entscheidung; mit: Messung 3 läuft trotzdem | – | Meldung wörtlich |

„Gesamtdauer“ ist die Zeit vom ersten Handgriff bis zur letzten fertigen Datei samt Protokoll. „Bedienzeit“ ist nur die Zeit, in der du
etwas tun musstest. Ohne Anregung enthalten die Dateien Rauschen; Frequenz und Dämpfung vergleichst du deshalb erst mit GT-709.

---

## Teil 6: Einstellungen setzen, zurücklesen, `.set`

Ausführliche Schritte mit allen Fällen: `pruefanleitung_einstellungen_schreiben.md` (ES1 bis ES12). Generator aus, Shaker getrennt.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-601 | Reiter „Einstellungen“ (Betriebsart Trockenlauf, verbunden): „.set laden“, `$TST`, „Laden“ | Werte wie in PSV: 5000 Hz, 400 Linien, Mittelung 3, Generator aus | Dauer | Meldung wörtlich |
| GT-602 | Linien und Mittelung ändern, „Einstellungen übernehmen“ (Strg+Enter), mit PSV vergleichen | je Feld Soll und Ist gleich; PSV zeigt die neuen Werte | abweichende Felder | Foto PSV |
| GT-603 | „Als .set speichern“ nach `$T\vorlagen\gespeichert_com.set`, Dauer stoppen; Datei in PSV von Hand laden | Datei vorhanden; PSV zeigt dieselben Werte, Messpunkte und Abgleich | Dauer in s, Dateigröße | Meldung wörtlich |
| GT-604 | „komplett neu“: Werte ohne `.set` setzen, übernehmen, dann eine Messung **ohne** Einstellungsdatei als Trockenlauf | Protokoll: `einstellungsdatei.quelle` ist `neu` | – | notieren |
| GT-605 | Übrige Fälle ES5 bis ES12 (offener Dialog, anderer Messmodus, Fenster, Trigger, Vibrometer) | wie dort | je ES-Nummer | wie dort |
| GT-606 | `ausgang.set` von Hand in PSV laden | Ausgangsstand wie Foto aus GT-201 | – | Betreuer informieren |

---

## Teil 7: Anregung

**Nur mit schriftlicher Freigabe des Betreuers, nur mit seiner Amplitude und nicht allein.** Nie unbeaufsichtigt.
Vor jedem Schritt: Verstärkerpegel auf Minimum, eine Hand am Schalter des Verstärkers, Laser und Messpunkt in PSV selbst eingestellt.

Setze die Werte des Betreuers einmal. Die Grenze gilt für Amplitude plus Betrag des Offsets:

```powershell
$GRENZE = <vom Betreuer festgelegt, in V, Dezimalpunkt>
$AMP    = <vom Betreuer festgelegt, höchstens $GRENZE>
```

**Der Offset ist in allen Dateien dieses Teils 0 V.** Lies ihn in PSV ab, bevor du eine Datei speicherst.

**Achtung:** Bei einer Messung über eine `.set` mit aktivem Generator gibt der Generator die Amplitude und den Offset **aus der `.set`** aus.
Vergleiche beide im Startdialog mit `$AMP` und 0 V. Das Feld „Amplitudengrenze (V)“ ist immer leer; bei aktivem Generator ist es Pflicht
(höchstens 10 V): Trage `$GRENZE` ein. Vor **jedem** Scan liest die Software Amplitude und Offset aus PSV zurück und misst nicht, wenn
Amplitude plus Betrag des Offsets über der Grenze liegt oder ein Wert nicht lesbar ist. Nach jeder Messung prüft sie, ob der Generator aus ist.
Diese Prüfung ist am Gerät noch nicht bestätigt. **Lies deshalb nach jedem Ende selbst in PSV ab, ob der Generator aus ist.**
Die Meldungen in der Tabelle sind sinngemäß angegeben; notiere den Wortlaut.
Fehlt das Feld, mit „Abbrechen“ beenden und melden: Dann ist nicht der vorgesehene Softwarestand installiert.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-701 | Freigabe, Amplitude und Name im Protokoll eintragen | – | ja | sonst Teil 7 und 9 streichen |
| GT-702 | **Shaker getrennt.** Kopie von `$SET` mit aktivem Generator als `$T\vorlagen\generator_an.set` in PSV anlegen (kleinste Amplitude). `& $PY $SM --schritt messen --start-messen --messdaten "$T\daten_skript" --set "$T\vorlagen\generator_an.set" --konfig $KON` | `VERWEIGERT` („Generator aktiv (Amplitude …), Messung ohne Anregung: Scan verweigert. …“), kein Scan | Wortlaut | Scan läuft: Not-Aus-Weg, Teil 7 beenden |
| GT-703 | **Shaker getrennt.** In PSV Amplitude `$AMP`, **Offset 0 V** und Signalform einstellen, beide Werte in PSV ablesen, Generator aus, als `$T\vorlagen\probe.set` speichern. In der Oberfläche (Trockenlauf, verbunden) Reiter „Einstellungen“: diese Datei laden, in der Anregungsleiste den Messpunkt wählen, denselben Punkt in PSV anfahren, Laser an. Dann „Amplitudengrenze:“ leer lassen, dann mit `$GRENZE` füllen | leer: „Anregung starten“ gesperrt mit Grund; gefüllt: alle Bedingungen mit Häkchen | offene Bedingungen, Amplitude und Offset laut PSV | Offset nicht 0 V: nicht starten, in PSV korrigieren; sonst Meldung wörtlich |
| GT-704 | **Shaker getrennt.** Angezeigte Amplitude mit `$AMP` vergleichen, dann „Anregung starten“, 10 s laufen lassen, „Stopp“ | Signal in PSV; Aussteuerung sichtbar; danach „Generator aus (zurückgelesen)“ | Sekunden bis aus, angezeigte Aussteuerung | „Generator nicht bestätigt aus“: Not-Aus-Weg |
| GT-705 | **Shaker getrennt.** Nur Eingaben prüfen: Block H mit `--trockenlauf-anregung` | kein Scan, Generator bleibt aus | – | Not-Aus-Weg |
| GT-706 | **Shaker getrennt.** Block H | Scan über 9 Punkte, danach Generator aus; im Protokoll `messanregung.nachlauf.ok` = `True` | Ist-Amplitude, Ist-Offset aus dem Protokoll | Not-Aus-Weg |
| GT-706a | **Shaker getrennt.** Fällt `GeneratorsOn` nach einem Scan von selbst auf „aus“? Von Hand in PSV `generator_an.set` (GT-702) laden und einen Scan starten. Nach dem Scanende in PSV **nichts** anfassen: Generatoranzeige in PSV ablesen, dann Oberfläche in NUR LESEN verbinden (GT-203) und „Gerät …“ öffnen. Danach Generator in PSV von Hand aus | – (offene Frage, beide Antworten sind ein Ergebnis) | PSV: Generator nach Scanende an/aus; Software: `GeneratorsOn` ja/nein/unbekannt | „unbekannt“: Befund wie GT-209, GT-707a bis GT-711 entfallen |
| GT-707 | **Shaker getrennt.** Block H, nach etwa 15 s **einmal** Strg+C | Scan stoppt, Generator aus, Skript endet | Sekunden bis Generator aus | Not-Aus-Weg |
| GT-707a | **Shaker getrennt. Verweigerung über die Oberfläche.** `$T\vorlagen\mess_3x3.set` in PSV anlegen: wie `$SET`, Mittelung komplex 7, Generator mit `$AMP` und **Offset 0 V** aktiv; danach in PSV Generator aus. Oberfläche **neu starten** (GT-305), verbinden, eine Messung mit dieser Datei anlegen, Betriebsart MESSEN. **(1)** Ohne Trockenlauf Start (F5), „Amplitudengrenze (V)“ leer lassen, `MESSEN`, „Messung starten“. **(2)** Durchgang abbrechen, Warteschlange zurücksetzen, **Betriebsart auf TROCKENLAUF stellen** und Start (F5), wieder zurücksetzen, Betriebsart MESSEN, Start (F5): Feld leer lassen; dann eine Grenze **unter** `$AMP` eintragen (z. B. die Hälfte) und `MESSEN` eintippen; danach „Abbrechen“ | (1) Startdialog zeigt „unbekannt“; **kein Scan**, Meldung „Generator aktiv (Amplitude …), keine Amplitudengrenze: Scan verweigert. Mit Grenze neu starten oder Generator in .set abschalten“. (2) Generator AKTIV mit `$AMP` und 0 V; „Messung starten“ bleibt grau, Grund neben dem Feld: leer „Amplitudengrenze fehlt (Generator aktiv in Nr …)“, zu klein „Nr …: Amplitude … plus \|Offset\| … liegt über der Grenze …“. Generator **in PSV** nach (1) und (2) aus | Wortlaut (1) und (2), „Generator in PSV aus: ja/nein“ | Scan läuft oder Knopf wird frei: Not-Aus-Weg, **GT-707b bis GT-711 entfallen**, Befund |
| GT-707b | **Shaker getrennt. Erste Messung über die Oberfläche mit aktivem Generator**, Datei wie GT-707a, nacheinander: **(1)** **Betriebsart auf TROCKENLAUF stellen**, Start (F5). **(2)** Warteschlange zurücksetzen, Betriebsart MESSEN, Start (F5); im Startdialog Amplitude und Offset vergleichen, `$GRENZE` eintragen, `MESSEN`, ganz durchlaufen lassen. **(3)** dieselbe Messung noch einmal, nach etwa 15 s „Abbrechen …“ (F8) und bestätigen. **(4)** noch einmal mit dem Zeitlimit 30 s im Editor der Messung. **Nach jedem Ende von Hand in PSV ablesen, ob der Generator aus ist**; die Anzeige der Software genügt nicht. **Nach jedem der Läufe (2), (3) und (4)** `Zeig "$T\daten" messanregung` aufrufen (zeigt nur den neuesten Durchgang) | (1) kein Scan, Generator bleibt aus. (2) Startdialog: Generator AKTIV, `$AMP`, 0 V, 9 Punkte; Messung fertig; im Protokoll `werte_aus` = `set`, `nachlauf.ok` = `True`. (3) Scan stoppt, Durchgang abgebrochen, `nachlauf.ok` = `True`. (4) Fehler „Zeitlimit“, Scan stoppt, `nachlauf.ok` = `True`. Generator **in PSV** nach (1) bis (4) aus | je Lauf „Generator in PSV aus: ja/nein“, Sekunden bis aus | „Generator nicht als aus bestätigt“, Generator in PSV noch an, falsche Werte, eine Verweigerung (z. B. „Amplitude … plus \|Offset\| … überschreitet die Grenze …“) oder unklare Meldung: Generator in PSV aus, **GT-708 bis GT-711 entfallen**, Befund |
| GT-708 | **Nur wenn GT-702 und GT-705 bis GT-707b ohne Befund sind.** Shaker anschließen, Verstärker auf den mit dem Betreuer vereinbarten Pegel. Block H | wie GT-706; Kraft- und Schwingsignal vorhanden, kein Übersteuern | Kraftsignal, Pegel, Foto | Not-Aus-Weg |
| GT-709 | **Wiederholmessung:** `mess_3x3.set` aus GT-707a; Amplitude `$AMP` und **Offset 0 V** in PSV noch einmal ablesen. GT-501 mit dieser Datei für alle drei Messungen. **Zuerst Betriebsart auf TROCKENLAUF stellen** und Start (F5) (erst danach kennt der Startdialog Generator und Punktzahl), dann Warteschlange zurücksetzen, Betriebsart MESSEN und Start. Spalte „Generator“ (AKTIV) sowie Amplitude (`$AMP`) und Offset (0 V) in der Zeile unter der Tabelle vergleichen, `$GRENZE` eintragen, dann `MESSEN` | Warnung „Generator ist aktiv …“, 9 Punkte; drei Messungen fertig; Generator danach **in PSV** aus | drei Dateien, angezeigte Amplitude, Offset, „Generator in PSV aus: ja/nein“ | Startdialog zeigt „unbekannt“, eine andere Amplitude oder einen anderen Offset: „Abbrechen“; sonst Not-Aus-Weg |
| GT-710 | GT-709 mit angeregter Reihe von Hand in PSV vergleichen (eine Messung genügt) | – | Datei `hand_anregung.svd` | – |
| GT-711 | Reihe des Versuchsplans: `$S\konfig\T4_eine_messung…`, dann `T6_drei_messungen…` laden; Pfad der `.set` auf `$T\vorlagen\mess_3x3.set` ändern; im Startdialog jeweils `$GRENZE` eintragen | T4: fertig. T6: Messung 3 bricht am Zeitlimit 90 s ab, Generator danach **in PSV** aus | „Generator in PSV aus: ja/nein“ nach T4 und T6 | Vertiefung: `versuchsplan_pruefdateien.md` |
| GT-712 | **Immer ausführen, auch wenn vorher Schritte entfallen sind.** Verstärker aus, Generator in PSV aus, `sperre` prüfen (GT-010) | „Frei.“ | Uhrzeit | – |

**Block H: Messung mit Anregung aus dem Skript** (`--grenze-v` und `--amplitude-v` immer angeben; ohne sie gelten Vorgaben des Prüfskripts, die nicht vom Betreuer stammen)

```powershell
& $PY $SM --schritt anregung --messdaten "$T\daten_skript" --set $SET --zeitlimit-s 300 --amplitude-v $AMP --offset-v 0 --grenze-v $GRENZE --konfig $KON
Zeig "$T\daten_skript" messanregung
```

Für GT-705 `--trockenlauf-anregung` anhängen. Was bei Abweichungen zu beobachten ist, steht in `pruefanleitung_skript_messen.md`, Abschnitt „Anregung im Messweg“.

---

## Teil 8: Auswerten, Bericht, Export, Benachrichtigung

Verwende Kopien in `$T\daten_kopien`: `$REF` und die drei Dateien aus GT-709 (ohne Teil 7 die aus GT-502). PSV kann geschlossen sein.

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-801 | Oberfläche im Simulator starten (GT-102), Reiter „Auswerten“, `$REF` öffnen. Ansichten mit Strg+1 bis Strg+6 | jede Ansicht zeichnet; unten steht das Prüfergebnis | Ladezeit | Meldung wörtlich |
| GT-802 | Die drei Wiederholungen öffnen („Messung hinzufügen …“), Ansicht 6 „Vergleich“ | Kennwerte je Messung und MAC | Frequenz und Dämpfung je Spitze und Messung; Kohärenz bei derselben Frequenz aus Ansicht 2 (Cursorzeile) | – |
| GT-803 | Ansicht 5: zwei Messungen in einem Diagramm; Achsenbereiche eintippen | Kurven mit Legende; Bereich wirkt nach Enter | – | Vertiefung: `pruefanleitung_auswerten_vergleich.md` |
| GT-804 | Ansicht 4: Schwingform bei einer Spitze, dann Größe „Kohärenz γ²“ | Form bzw. Karte über die Punkte | Foto | – |
| GT-805 | Ansicht 4: „Animation“, abspielen, drehen; auch in der Remotedesktop-Sitzung | bewegt sich | dein Urteil: flüssig, ruckelt aber bedienbar, unbrauchbar | Vertiefung: `pruefanleitung_animation.md` (AN-1 bis AN-13, M1 bis M7) |
| GT-806 | „Daten exportieren …“ (Strg+E) und „Bild speichern …“ (Strg+Umschalt+S) nach `$T\ergebnisse` | `.npz` und `.json` bzw. Bilddatei; Stempel mit Git-Hash | – | Vertiefung: `pruefanleitung_auswerten.md` (W1 bis W10) |
| GT-807 | „Bericht …“ (Strg+B), danach `& $PY -m ldv_automation bericht $REF --ziel "$T\ergebnisse\ref_bericht.ipynb"` | je eine Datei `…_bericht.ipynb`; Rückgabewert 0; Oberfläche bleibt bedienbar | Dauer | Meldung wörtlich |
| GT-808 | Prüfdialog: Zeilen zum Antriebspunkt | Zeilen „Wert“ ohne Ampel | Werte | – |
| GT-809 | Dämpfung gegen die Peak-Anpassung von PSV an einer Spitze vergleichen | beide Werte notiert | f, ζ aus PSV und Software, Bandgrenzen | – |
| GT-810 | Zeit und Speicher: Block I | läuft durch, drei Dateien | – | notieren |
| GT-811 | Benachrichtigung ohne Mail: `& $PY "$S\tools\skript_benachrichtigung.py"` | Zeilen „attrappe … uebergeben“ | – | – |
| GT-812 | Echte Testnachricht **an dich selbst**: Adressbuch lokal anlegen nach `pruefanleitung_benachrichtigung.md`, dann BN1 bis BN12 | Mail kommt an, ohne Pfade und Messwerte | nur ja oder nein, **keine Adressen** | wie dort |

**Neu geprüft wegen der Befunde vom 23.11.** (Version 0.2.0: Animation ruckelte, „langsam“ wurde nicht gemeldet, Beschriftungen überdeckten sich)

| ID | Tun | Muss erscheinen | Eintragen | Bei Abweichung |
|---|---|---|---|---|
| GT-813 | Animation wie in GT-805, Bildrate nacheinander 5, 10 und 20, je 10 s abspielen; auch in der Remotedesktop-Sitzung | flüssig **oder** nach spätestens etwa 3 s die Meldung „Wiedergabe langsamer als eingestellt“ | je Bildrate: flüssig, Meldung ja/nein | ruckelt **ohne** Meldung: Befund |
| GT-814 | Animation bei Fenster 1100 × 680 und 1366 × 768, einmal mit Windows-Skalierung 125 %; Knöpfe xy, xz, yz, Iso; „Punktlabels“ ein, dann mit dem Mausrad vergrößern | keine Zahl und kein Achsentitel überdeckt eine andere Beschriftung; keine Punktnummer liegt auf einem Marker. Ist es zu eng, fehlen Nummern („Punktlabels wegen Dichte ausgeblendet“) oder Achsenzahlen; vergrößert erscheinen die Nummern | Foto je Größe | Foto, Ansicht und Zoom notieren |
| GT-815 | Zahlen aus Block I mit der Tabelle unter Block I vergleichen | – | neue Werte | über dem Wert vom 23.11.: Befund |

**Block I: Zeit und Speicher**

```powershell
& $PY "$S\tools\auswertung\zeiten_messen.py" $REF --json "$T\ergebnisse\zeiten.json"
& $PY "$S\tools\auswertung\speicher_messen.py" $REF --wiederholen 4 --json "$T\ergebnisse\speicher.json"
& $PY "$S\tools\auswertung\animation_messen.py" $REF --json "$T\ergebnisse\animation_lokal.json" --tabelle "$T\ergebnisse\animation_lokal.md"
```

Vergleichswerte zu GT-815. Die Spalte „Container“ stammt von einem anderen Rechner ohne sichtbares Fenster (Linux, 4 Kerne) und ist **kein** Sollwert.

| Größe (Median) | Messrechner 23.11. (0.2.0) | Container (0.4.0) | Messrechner neu |
|---|---|---|---|
| Bild voll | 126 ms | 77 ms | |
| Bild mit vereinfachten Achsen | 98 ms | 61 ms | |
| Folgebild der Wiedergabe (nur Winkel neu) | gab es nicht | 10 ms | |
| Drehschritt voll | 277 ms | 158 ms | |
| Wiedergabe bei Soll 5, 10, 20 Bildern/s | 5,0 / 9,9 / 10,0 | 4,8 / 9,8 / 19,2 | |
| Phasenregler ziehen | 128 ms | 12 ms | |
| Plausibilitätsprüfung | 6,3 s | 0,9 s | |

---

## Teil 9: Prüfdateien für offene Fragen der Auswertung

Alle Dateien entstehen **direkt in PSV**, mit Anregung und Amplitude wie in Teil 7, kurz hintereinander und bei unverändertem Aufbau.
Grundlage ist `mess_3x3.set`. Von jeder Datei eine Kopie nach `$T\daten_kopien` legen und dort Block J ausführen.

| ID | Datei | Einstellung | Erwartet (Block J und Reiter „Auswerten“) |
|---|---|---|---|
| GT-901 | `pruef_R.svd` | unverändert: Rechteck, komplex 7 | `WindowFunction` 7, Mittelung komplex, 7 |
| GT-902 | `pruef_A.svd` | nur Fenster aller Kanäle auf Hanning, danach zurück | anderer Wert von `WindowFunction`; Gesamtleistung Ref1 A/R etwa 1,5 |
| GT-903 | `pruef_B.svd` | nur Mittelung auf Betrag, Anzahl 10, danach zurück | Mittelungstyp Betrag (`Type` 1), Anzahl 10 |
| GT-904 | `pruef_overrange.svd` | nur wenn sie sich ohne höhere Amplitude ergibt, z. B. kleinerer Messbereich am Kanal; „Interpolate Points“ aus | mindestens ein Punkt mit Overrange; `ScanStatus` in der CSV |
| GT-905 | `pruef_ungueltig.svd` | **Kopie** von R: einen Punkt in PSV als ungültig, einen als gesperrt markieren und speichern | Codes in der CSV |

GT-906: Alle fünf Dateien im Reiter „Auswerten“ öffnen und die Meldungen des Prüfdialogs notieren.
Die Amplitude wird für GT-904 **nicht** erhöht. Den Vergleich der gemittelten Spektren mit und ohne Overrange-Punkt rechnest du nicht vor Ort; dafür reichen die Dateien.

**Block J: Einstellungen und Punkte einer Kopie lesen**

```powershell
$K = "$T\daten_kopien\pruef_R.svd"; $N = [IO.Path]::GetFileNameWithoutExtension($K)
& $PY "$S\tools\erkundung\einstellungen_lesen.py" $K | Out-File "$T\ergebnisse\$N.einstellungen.txt" -Encoding utf8
& $PY "$S\tools\punkte_lesen.py" $K "$T\ergebnisse\$N.punkte.csv"
```

---

## Teil 10: Abschluss

| ID | Tun | Muss erscheinen |
|---|---|---|
| GT-1001 | Verstärker aus, Generator aus, `ausgang.set` in PSV laden, Abgleich mit dem Foto aus GT-201 vergleichen | Ausgangsstand |
| GT-1002 | `& $PY -m ldv_automation sperre` | „Frei.“ |
| GT-1003 | Prüfsummen der Rohdaten: Block K | Datei `rohdaten_sha256.csv` |
| GT-1004 | `$T` ohne `paket` und `venv` auf den Datenträger kopieren und die Dateizahl vergleichen | vollständig |
| GT-1005 | Protokoll abschließen: je Teil „bestätigt“, „Befund“ oder „nicht durchgeführt“ | unterschrieben |

**Block K**

```powershell
Get-ChildItem "$T\daten","$T\daten_skript","$T\daten_kopien" -Recurse -Filter *.svd | Get-FileHash -Algorithm SHA256 |
  Select-Object Hash, Path | Export-Csv "$T\ergebnisse\rohdaten_sha256.csv" -Delimiter ";" -NoTypeInformation -Encoding utf8
```

### Was danach ins Repository gehört

Neuer Ordner `in_progress/versuche/JJJJ-MM-TT_gesamttest/`:

- [ ] ausgefülltes `protokoll_gesamttest_0.4.0.md` und `STAND.txt`
- [ ] `ergebnisse/` vollständig (vorher `erkundung` auf Benutzer- und Rechnernamen prüfen)
- [ ] je Durchgang: `*.protokoll.json`, `durchgang.ereignisse.jsonl`, `durchgang.warteschlange.json`
- [ ] die verwendeten `.set`-Dateien aus `vorlagen/`
- [ ] Fotos aus `bilder/` ohne Personen und ohne E-Mail-Adressen
- [ ] kleine `.svd` aus GT-401, GT-709 und Teil 9. **Dateien über 50 MB nicht**; deren Prüfsumme steht in `rohdaten_sha256.csv`
- [ ] **nicht**: `benachrichtigung.json`, eine Konfiguration mit Adresspfad, `paket/`, `venv/`

Danach `/laborbuch` aufrufen. Erst dadurch erhalten Anforderungen den Stand „am Gerät bestätigt“.

---

## Zuordnung zu Anforderungen und Thesis

| Schritte | Anforderungen | Stelle in der Thesis |
|---|---|---|
| Teil 0 | R-060 | Tabelle `tab:erprobung-termine` (5.3), neue Zeile „0.4.0“ |
| Teil 1 | R-012 bis R-018, R-021, R-030, R-031, R-061 | 5.3 |
| GT-201 bis GT-206, GT-209, GT-307 | R-001, R-002, R-090 (Lesen) | `tab:ansteuerung-stand` (Anhang G) |
| GT-207, Teil 9 | R-022, R-050, R-051, R-053 | `tab:bew-grenzen`, Zeile „Messdatei“; FG-08, Abschnitt 10 |
| Teil 3 | R-003a, R-003b, R-011, R-020, R-023, R-080 | `tab:bew-repro` (5.5) |
| GT-401 bis GT-404 | R-001, R-020, R-022, R-024 | `tab:bew-repro`; `tab:bew-grenzen`, Zeile „Messen am Gerät“ |
| GT-405 bis GT-408 | R-081 | `tab:bew-grenzen`, Zeile „Messen am Gerät“ |
| GT-409, Teil 5 | R-010, R-016 bis R-019, R-021, R-026, R-031 | `tab:bew-repro`, `tab:bew-grenzen`, Zeile „Wiederholbarkeit, Zeitaufwand“ |
| Teil 6 | R-090, R-091 | `tab:bew-grenzen`, Zeile „Einstellungen von PSV“ |
| GT-702 bis GT-704 | R-092 | `tab:bew-grenzen`, Zeile „Anregung und Laser“ |
| GT-705 bis GT-711 (mit GT-706a, GT-707a, GT-707b) | R-010, R-081 | wie oben; Wiederholbarkeit aus GT-709 |
| GT-801 bis GT-806, GT-813 bis GT-815 | R-032, R-050 bis R-055, R-058, R-059, R-070 bis R-073, R-075, R-076 | `tab:bew-grenzen`, Zeilen „Auswertung“ und „Oberfläche und Bericht“ |
| GT-807, GT-808 | R-074, R-079 | `tab:bew-grenzen`, Zeile „Oberfläche und Bericht“ |
| GT-811, GT-812 | R-025 | `tab:ansteuerung-stand` |

**Wiederholbarkeit** (aus GT-709): je Spitze Frequenz, Dämpfung und Kohärenz der drei Läufe; Mittelwert und Standardabweichung mit `ddof = 1`. Eine
zulässige Streuung steht nirgends fest; sie ist vorher mit dem Betreuer zu vereinbaren (Feld im Protokoll).

## Frühere Bezeichnungen

Einige Kürzel waren in älteren Unterlagen doppelt vergeben. Es gelten die Nummern dieser Anleitung:

| Früher | Gemeint war | Jetzt |
|---|---|---|
| M5 | Blockiert `ScanEx`? | GT-401, GT-402 |
| M5 (Messskript) | Zeit für die Animationsdaten | GT-810 |
| M7 (PL-090) | Einstellungen schreiben und zurücklesen | GT-601 bis GT-605 |
| M7 (Animation) | Urteil über Remotedesktop | GT-805 |
| M4b 3.1 bis 3.5 | `.set` speichern und laden per COM | GT-603, GT-605 |
| M12 (Koordinatensystem) | Richtung von x und y im lokalen System | GT-804, Beobachtung im Protokoll |
| M12 (Abgleich) | Bedeutung des Werts η im 3D-Abgleich | GT-306 |
| V7 (Probe) | Probe-Anregung am Gerät | GT-703, GT-704 |
| V7 (Theorie, FA-B10) | kein Gerätetest | entfällt hier |
| Prüfliste F1 bis F10, FA1 bis FA3 | Skriptmessung und Anregung | GT-405 bis GT-408, GT-702, GT-705 bis GT-708 |
| Prüfliste Block J („gesperrt“) | überholt, die Probe ist mit Pflichtgrenze möglich | GT-703, GT-704 |
