# Ablaufplan Messrechner-Termin 2026-12-03 (BEOWOLF)

> **Überholt durch [gesamttest_0.4.0.md](gesamttest_0.4.0.md) (2026-12-30).** Nur noch als Verlauf aufgehoben; Befehle, Pfade und Nummern hier nicht mehr verwenden.

**Status:** Entwurf für Jakob (Paket TV-1, Stand 2026-12-02) · **Rechner:** BEOWOLF (Windows, PSV 10.4) ·
**Software:** ldv-automation 0.3.0 · **Bearbeiter am Rechner:** Jakob (mit dem Orchestrator)

Kurzfassung des Tages. Ausführliche Regeln, Ersatzpläne und Fragen stehen im Hauptplan
[ablaufplan.md](ablaufplan.md) (Grundregeln Abschnitt 1, Ersatzpläne EP-1 bis EP-7); sie gelten
unverändert. Dieser Plan nennt **keine Zeitansätze**, weil für die neuen Punkte keine gemessenen
Dauern vorliegen **[offen]**; die Reihenfolge ist die Priorität (zuerst a bis d, e nur nach deiner
Entscheidung, f immer).

Ein Hardwaretest gilt erst als bestanden, wenn Jakob ihn bestätigt hat (danach `/laborbuch`).
Eine Abweichung ist ein Befund: Meldung wörtlich, Rückgabewert und Uhrzeit notieren, nichts vor Ort
„reparieren“. Keine Registrierungs- oder Admin-Eingriffe am Institutsrechner, Anzeigeeinstellungen
des Rechners nicht ändern, Messdaten nie unter `PyCharmProject`.

## Grundregeln für diesen Termin

1. **Eine echte Messung läuft nur nach deiner eigenen ausdrücklichen Entscheidung** (Zeit,
   Entscheidung, Grund ins Protokoll), und nur aus der **Oberfläche**; aus dem Skript ist Messen
   gesperrt (R-081).
2. **Anregung nur nach deiner Freigabe.** Ohne Freigabe: Generator aus, Shaker getrennt bzw. ohne
   Signalkabel. Die Freigabe mit Name und Uhrzeit ins Protokoll.
3. **Vor jeder echten Messung Pflicht:** die Bandbreiten-Prüfanleitung (Block C), ADR-031.
4. **Nur ein Zugriff auf die PSV:** Oberfläche oder Skript, nie beide (Betriebssperre). Vor dem
   Wechsel den einen sauber beenden. Ein Skript mit Simulator stört die Oberfläche nicht.
5. **Das Terminal vergisst Variablen:** in **jedem neuen Tab** neu setzen (siehe Block A). Platzhalter
   in `<…>` **ohne** spitze Klammern eintragen. Ist das Terminal im `>>`-Fortsetzungsmodus: **Strg+C**,
   dann den Befehl neu eingeben (Lehre vom 2026-11-23).

## Block A: Stand von GitHub holen und 0.3.0 installieren (PyCharm-Terminal, PowerShell)

1. Variablen setzen und Ordner anlegen (`installation_0.3.0.md`, Abschnitt 2):
   ```powershell
   $PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
   $ARB = "D:\Messdaten\DAL\BA Jakob Busch"
   $T   = "$ARB\termin_2026-12-03"
   $DL  = "$T\download"
   $SK  = "$ARB\tools\skript_messrechner_trockenlauf.py"
   mkdir "$T\daten","$T\daten_skript","$T\vorlagen","$T\download","$T\fotos","$T\konfig","$T\upload","$ARB\tools" -ErrorAction SilentlyContinue
   ```
2. Im Browser `https://github.com/BuschyBuschmann/BA_Jakob-Busch_P`, Branch
   `claude/wizardly-carson-mii3uf`: die Dateien aus `installation_0.3.0.md`, Abschnitt 4, einzeln
   laden (Wheel, Messrechner-Skript, `test_5000Hz.set`, bei Bedarf die zwei Warteschlangen-Dateien).
   Beim Anmelden **„Passwort speichern“ ablehnen** **[Vorschlag, am Gemeinschaftsrechner]**.
3. SHA-256 prüfen (`Get-FileHash …`, Sollwerte in `stick/LIESMICH.txt`), dann Wheel installieren
   und die Prüfschritte N1 bis N7 ausführen (`installation_0.3.0.md`, Abschnitte 3 und 5).
   Fehlschlag N1 bis N3: nichts weiter installieren, Meldung sichern, EP-3.

**Weiter:** N1 bis N3 grün. **Ablage:** `protokoll.md` Abschnitt 4 (Hash, SHA-256, `pip list`); dessen Zeilen I1 bis I7 entsprechen
den Schritten N1 bis N7 (I3 = N1, I6 = N3, I4 = N4, I5 = N5, I7 = N6; N2 und N7 haben eigene Zeilen).

## Block B: Aufbau und PSV vorbereiten

1. **Messköpfe angeschlossen und eingeschaltet, bevor PSV startet.** Sonst erscheint „Es wurden keine
   Messköpfe gefunden“, „Abbrechen“ schließt PSV, und COM ist im Erfassungsmodus nicht erreichbar
   (Lehre vom 2026-11-23: dort half nur Anschließen und Neustart).
2. PSV im Erfassungsmodus starten (am 2026-11-23 über „PSV 10.4 Datenerfassung“, `/Acquisition`).
   `Get-Process PSV`: genau **eine** Instanz, PID notieren.
3. **Kein PSV-Dialog offen** (Einstellungsdialog, Meldungsfenster, Messpunkt-Dialoge): Solange einer
   offen ist, sind die Einstellungen gesperrt und der Trockenlauf scheitert („Einstellungen der
   Datenerfassung sind gesperrt …“).
4. Generator aus, Shaker getrennt (Grundregel 2). Foto des Aufbaus und des **Abgleichstatus in PSV**
   (der Trockenlauf ersetzt den geladenen Abgleich durch den der Test-`.set`).
5. Ausgangsstand von PSV für den Rückweg sichern bzw. die Sicherung vom 2026-11-23 bereithalten
   (`sicherung_ausgangsstand_2026-11-23.set`, SHA-256
   `34a86025cfba182dc1989e7ef2446a0ea5f855c0b1d8d8e05b4add0e10293332`; Pfad: im Repository nur als
   „`D:\…\vorlagen\`“ vermerkt, Jakob kennt ihn). Original nicht ändern.

## Block C: Bandbreiten-Prüfanleitung (Pflicht vor jeder echten Messung)

[`../2026-11-23_messrechner/pruefanleitung_bandbreite.md`](../2026-11-23_messrechner/pruefanleitung_bandbreite.md),
Abschnitte 0 bis 3 (Stufenliste lesen, 5600 Hz und 4000 Hz keine Stufe, 6250 Hz mit Mittelung 5
als Trockenlauf; „Bis“ muss auf 6,25 kHz stehen). Oberfläche: `& $PY -m ldv_automation gui --psv
--betriebsart nur_lesen --messdaten "$T\daten"` (bzw. `trockenlauf`, wie die Anleitung es vorgibt).
Test-`.set`: `$T\vorlagen\test_5000Hz.set`. Danach die Oberfläche **schließen**, damit die Sperre
frei ist.

**Weiter:** Abschnitt 0 liefert eine lesbare Stufenliste (sonst sind Block D und E nicht aussagekräftig,
die Software ist dann bewusst gesperrt).

## Block D: Skript-Prüfanleitung

[`pruefanleitung_skript.md`](pruefanleitung_skript.md) (SK1 bis SK24): Installation und Import,
Simulator, NUR_LESEN mit gegenseitiger Sperre, Trockenlauf aus dem Skript, Pausenpunkt,
Fehlerpolitik, Strg+C, `MessenGesperrt`, verwaiste Sperre. Messrechner-Skript: `$SK`. Vor Beginn
die Oberfläche beenden; zwischen den Schritten `& $PY -m ldv_automation sperre` zeigt, wer die PSV
hält. Ergebnisse in `protokoll.md` Abschnitt 10.18.

## Block E: Echte Messung aus der Oberfläche (T4 bis T6), nur nach Jakobs Entscheidung

Nur wenn **du** es entscheidest (Zeit, Entscheidung, Grund ins Protokoll) und Block C ohne Befund
durch ist. Keine Skripte dabei (Sperre). Einordnung und Soll: Versuchsplan
[`../2026-11-09_pruefdateien-warteschlange/versuchsplan.md`](../2026-11-09_pruefdateien-warteschlange/versuchsplan.md)
Abschnitt 5.2 und 6.2, Protokollvorlage
[`../2026-11-09_pruefdateien-warteschlange/protokoll.md`](../2026-11-09_pruefdateien-warteschlange/protokoll.md),
Hauptplan [ablaufplan.md](ablaufplan.md) Zweig D5.

- **Anregung:** Der Versuchsplan verwendet den Generator an (0,02 V) über den Shaker. Das gibt es nur
  mit deiner Freigabe (Name, Uhrzeit ins Protokoll); sonst bleibt der Generator aus, der Shaker
  getrennt, und eine Messung mit „Generator an“ in der `.set` entfällt. Der Startdialog zeigt den
  Generatorzustand (z. B. „aus (übernommen)“); vor „Messung starten“ ablesen.
- **Einstellungsdatei:** Die Warteschlangen-Dateien `stick/konfig/T4_eine_messung.warteschlange.json`
  und `T6_drei_messungen.warteschlange.json` verweisen auf `…\vorlagen\mess_3x3.set` **[Annahme]**.
  Diese Datei (3×3-Raster, 9 Punkte) entsteht nach Versuchsplan Abschnitt 4 aus einer Kopie der
  Einstellungen vom 12.10.; ob sie schon existiert, ist **[offen]**. Die Test-`.set` vom 23.11. hat
  **153 Messpunkte** und ist **nicht** für eine echte Messung gedacht. Pfad nach dem Laden in der
  Oberfläche prüfen und anpassen.
- **Bandbreite der `.set`:** Die Bandbreite aus einer beliebigen `.set` prüft die Software **nicht**. Die
  PSV-Stufenprüfung (ADR-031) greift nur bei einer Parameter-Überschreibung `fft.bandbreite_hz`. Eine
  andere Bandbreite wird deshalb nur als Stufe geändert (Block C/D), nie durch Austausch der `.set`.
- **Ablauf je Versuchsplan 5.2:** Trockenlauf mit genau dieser `.set`, ohne PSV-Neustart; dann „Messen
  freischalten“ (Checkliste, Wort `MESSEN` eintippen); im Startdialog Punktzahl und Generatorzustand
  prüfen; T4 (eine Messung, Zeitlimit 600 s), T5 (Abbruch einer laufenden Messung), T6 (drei
  Messungen mit Pausenpunkt; M3 mit 90 s Zeitlimit muss auslösen). Nach jedem Abbruchkriterium keine
  weiteren Messtests.
- Zieldateien neue Namen, Rohdaten nie überschreiben; Ordner `$T\daten`.

## Block F: Abschluss

1. **PSV-Ausgangsstand zurückladen** (Sicherung aus Block B, Schritt 5; wie Test 7 am 2026-11-23),
   Abgleichstatus mit dem Foto aus Block B vergleichen, kein Dialog offen. Generator aus, Shaker
   getrennt bzw. wie vorgefunden. PSV beim Schließen: „Speichern?“ immer **Nein**.
2. **Sperre frei:** `& $PY -m ldv_automation sperre` zeigt „Frei.“ (sonst PSV prüfen, dann
   `… sperre --aufheben`, siehe SK24).
3. **Daten sichern** nach `$T\upload\` (nur Kopien, Rohdaten bleiben):
   - `$T\daten` und `$T\daten_skript` (Durchgangsordner mit `*.protokoll.json`,
     `durchgang.ereignisse.jsonl`, `durchgang.warteschlange.json`), `$T\fotos`, das ausgefüllte
     `protokoll.md`, Terminalausgaben (Abschnitte 10.18 und Block C kopieren), Inhalt der Sperrdatei
     aus SK9 und SK22.
   - `.svd`-Dateien neuer Messungen nur nach Rücksprache wegen der Größe; prüfen mit
     `Get-ChildItem "$T\daten" -Recurse -File | Measure-Object Length -Sum`.
   - ZIP je Gruppe, z. B. `Compress-Archive -Path "$T\daten_skript" -DestinationPath "$T\upload\daten_skript.zip"`.
4. **Hochladen** wie am 2026-11-23 (dort lud Jakob die Durchgänge als ZIP hoch; der genaue Weg ist im
   Repository nicht dokumentiert **[Annahme: GitHub-Weboberfläche „Add file → Upload files“]**) in einen
   neuen Ordner `in_progress/versuche/2026-12-03_messrechner/` **[Vorschlag]**; Browser-Upload ist je
   Datei auf 25 MB begrenzt **[Wissen, nicht geprüft]**. Alternativ Stick.
5. **Bei GitHub abmelden** („Sign out“), **Passwort nicht im Browser speichern**, ggf. gespeicherte
   Zugangsdaten entfernen; heruntergeladene Dateien liegen nur in `$DL`. Nichts mit Anmeldenamen im
   Pfad hochladen (Pfade vorher prüfen).
6. Danach `/laborbuch` (Hardwaretest- und Versuchseintrag), Befunde und offene Punkte mit dem
   Orchestrator.

## Verweise

- Installation: [installation_0.3.0.md](installation_0.3.0.md); Dateiliste und Prüfsummen: `stick/LIESMICH.txt`
- Prüfanleitungen: [Bandbreite](../2026-11-23_messrechner/pruefanleitung_bandbreite.md),
  [Skript](pruefanleitung_skript.md), [Abgleich](pruefanleitung_abgleich.md) (optional, falls Zeit)
- Protokoll zum Ausfüllen: [protokoll.md](protokoll.md); Checkliste: [checkliste_montag.md](checkliste_montag.md)
- Stand vom 2026-11-23: [Ablage](../2026-11-23_messrechner/README.md), Laborbuch `2026-11-23_messrechner-com-trockenlauf`
