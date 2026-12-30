# Installation Version 0.3.0 (Skriptschnittstelle, Betriebssperre, Bandbreite als PSV-Stufe) am PSV-Messrechner

> **Überholt durch [gesamttest_0.4.0.md](gesamttest_0.4.0.md) (2026-12-30).** Nur noch als Verlauf aufgehoben; Befehle, Pfade und Nummern hier nicht mehr verwenden.

Stand: 2026-12-02, Paket TV-1, für den Termin 2026-12-03. Ersetzt `installation_0.2.0.md` für diesen
Termin (die alte Datei bleibt als Verlauf stehen). Ergänzt `ablaufplan_2026-12-03.md` Block A.

**Prüfstatus.** Kein Schritt ist am Messrechner getestet. Marker: **[Annahme]** = nicht belegt,
**[offen]** = muss geklärt werden. Hash und SHA-256 des Wheels stehen erst nach dem Bau fest
(Platzhalter unten, der Orchestrator trägt sie ein, siehe `stick/LIESMICH.txt`).

## 1 Was sich gegenüber 0.2.0 (Build cebac63, am 2026-11-23 installiert) ändert

- **Skriptschnittstelle** `ldv_automation.skript` (R-080) mit Betriebssperre `sperre.py` und dem
  Befehl `python -m ldv_automation sperre [--aufheben]`; die Oberfläche zeigt „Gesperrt: Skript läuft …“.
- **Messprotokoll `schema_version` 3** (neue Felder `quelle`, `skript`). Schema 2 (am 2026-11-23
  entstanden) bleibt lesbar; die Prüfung „keine Datei mit Schema 2“ aus `pruefanleitung_abgleich.md`
  entfällt damit (Schema 2 stört nicht).
- **Bandbreite nur als von PSV gemeldete Stufe, Von/Bis mitsetzen** (ADR-031): Prüfanleitung
  `../2026-11-23_messrechner/pruefanleitung_bandbreite.md` ist **vor jeder echten Messung Pflicht**.
- **Keine neuen Abhängigkeiten.** Die Laufzeitpakete sind unverändert (`pyproject.toml` und `uv.lock`
  unterscheiden sich nur in der Versionsnummer; `PINS` im Wheelhouse-Skript unverändert). Das Wheel
  wird wie bisher mit `--no-deps` installiert (PySide6 6.12.0 darf nie hineinkommen, ADR-001).

Erwartete Pakete in der venv (nur kontrollieren, nichts nachinstallieren): `numpy 2.4.6`,
`PySide6_Essentials 6.11.3`, `shiboken6 6.11.3`, `pywin32 312`, `matplotlib 3.11.2`, `olefile 0.47`,
`tzdata 2026.6`.

## 2 Variablen

Die Variablen **in jedem neuen Terminal-Tab neu setzen**. PowerShell im PyCharm-Terminal.
Platzhalter in `<…>` ohne die spitzen Klammern eintragen. Landet das Terminal im Fortsetzungsmodus
(`>>`), mit Strg+C abbrechen und neu eingeben.

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$ARB = "D:\Messdaten\DAL\BA Jakob Busch"
$T   = "$ARB\termin_2026-12-03"
$DL  = "$T\download"
mkdir "$T\daten","$T\daten_skript","$T\vorlagen","$T\download","$T\konfig","$ARB\tools" -ErrorAction SilentlyContinue
& $PY --version      # erwartet Python 3.11.9
```

Die venv wird nicht aktiviert; alle Befehle rufen `& $PY` auf. Messdaten nie unter `PyCharmProject`.

## 3 Wheel installieren

Wheel: `ldv_automation-0.3.0-py3-none-any.whl`, SHA-256: `972b22d20304bfba9d0acaba21a75da21a39678d7fe0a44b029bde14b80507bb` (steht dann in `stick/LIESMICH.txt`),
Git-Hash des Builds: `01a0ef9e15717029bb1bc6bc9a83b0dd6ec4da2c`, `git_dirty` false.

```powershell
Get-FileHash "$DL\ldv_automation-0.3.0-py3-none-any.whl" -Algorithm SHA256     # mit dem Wert oben vergleichen
& $PY -m pip install --upgrade --no-deps "$DL\ldv_automation-0.3.0-py3-none-any.whl"
```

Meldet pip „already satisfied“ oder zeigt N3 einen anderen Hash, nur dann:
`--upgrade --force-reinstall --no-deps` mit demselben Pfad. Stimmt die SHA-256 nicht: nicht
installieren, Datei neu laden (Browser-Download kann abgebrochen sein).

## 4 Weitere Dateien von GitHub holen

Quelle: `https://github.com/BuschyBuschmann/BA_Jakob-Busch_P`, Branch `claude/wizardly-carson-mii3uf`.
Je Datei im Browser öffnen, „Raw“ bzw. „Download raw file“ (das Repository ist **[Annahme]** nur mit
Anmeldung erreichbar; am gemeinsam genutzten Messrechner Passwort **nicht** im Browser speichern,
am Ende abmelden, `ablaufplan_2026-12-03.md` Block F). Alternativ „Code → Download ZIP“ des Branches;
das bringt aber das ganze Repository (auch `Input/`) auf den Rechner **[Vorschlag: einzelne Dateien]**.

| Datei im Repository | Ziel am Messrechner |
|---|---|
| `in_progress/versuche/naechster-termin_messrechner/stick/wheelhouse/ldv_automation-0.3.0-py3-none-any.whl` | `$DL\` |
| `in_progress/versuche/naechster-termin_messrechner/stick/tools/skript_messrechner_trockenlauf.py` | `$ARB\tools\skript_messrechner_trockenlauf.py` |
| `in_progress/versuche/2026-11-23_messrechner/vorlagen/test_5000Hz.set` (oder die Kopie vom 2026-11-23 vom Messrechner) | `$T\vorlagen\test_5000Hz.set` |
| `in_progress/versuche/naechster-termin_messrechner/stick/konfig/T4_eine_messung.warteschlange.json`, `T6_drei_messungen.warteschlange.json` (nur für die echte Messung, Block E) | `$T\konfig\` |

Browser-Downloads landen im Ordner „Downloads“ des Windows-Kontos; von dort in den Zielordner
verschieben (`Move-Item "<Pfad>" "$DL\"`) **[Annahme]**. Prüfsummen:

```powershell
Get-FileHash "$ARB\tools\skript_messrechner_trockenlauf.py" -Algorithm SHA256   # Wert aus stick/LIESMICH.txt
Get-FileHash "$T\vorlagen\test_5000Hz.set" -Algorithm SHA256                     # c6115fd514ae96b1f610e56234b5a9c0a693e8653a69d3a7b96fe39f356605a8
```

Die `.set` darf nicht verändert werden (nur Kopie nutzen, kein Speichern über PSV auf diese Datei).

## 5 Prüfschritte

| Nr | Befehl | Erwartet |
|---|---|---|
| N1 | `& $PY -m pip list` | `ldv-automation 0.3.0`, `matplotlib 3.11.2`, `olefile 0.47`, `tzdata 2026.6`, `numpy 2.4.6`, `PySide6_Essentials 6.11.3`, `shiboken6 6.11.3`, `pywin32 312`; **kein** PySide6 6.12.0 |
| N2 | `& $PY -c "import ldv_automation; print(ldv_automation.__version__)"` | `0.3.0` |
| N3 | `& $PY -c "import json,importlib.resources as r; print(json.loads(r.files('ldv_automation').joinpath('_build_info.json').read_text('utf-8')))"` | `git_hash` = Hash des Builds (`stick/LIESMICH.txt`), `git_dirty` = `False` |
| N4 | `& $PY -c "import win32com.client; print('win32com ok')"` | `win32com ok` |
| N5 | `mkdir "$T\daten\selbsttest" -ErrorAction SilentlyContinue` dann `& $PY -m ldv_automation selbsttest --ordner "$T\daten\selbsttest"` | „Selbsttest bestanden“ |
| N6 | `& $PY -m ldv_automation gui --simulator --messdaten "$T\daten"` | Oberfläche startet (Titel „… SIMULATOR“), Reiter „Messen“ und „Auswerten“ sichtbar; danach schließen |
| N7 | `& $PY -c "from ldv_automation.skript import oeffne; print('skript ok')"` und `& $PY -m ldv_automation sperre` | `skript ok`; „Sperrdatei: …\ldv_automation\betrieb.sperre“ und „Frei.“ |

Schlägt N1 bis N3 fehl: nichts weiter installieren, Meldung sichern; der Stand 0.2.0 bleibt nutzbar
(EP-3 im Ablaufplan). Ergebnisse in `protokoll.md` Abschnitt 4. Weiter mit
`pruefanleitung_bandbreite.md` und `pruefanleitung_skript.md` (Reihenfolge in `ablaufplan_2026-12-03.md`).

## 6 Rückbau

Rückfall auf 0.2.0: das Wheel `ldv_automation-0.2.0-py3-none-any.whl` (Build cebac63, SHA-256
`c193caa70a1ed17bd85d47cfc7f6b9682807c5cee538b80db1156faee687960d`) ist aus `wheelhouse/` entfernt (Entscheidung Nutzer 2026-12-02) und liegt in der Git-Historie des
Repositorys und wird nur mit `--force-reinstall --no-deps`
zurückinstalliert **[Annahme: nur nach Rücksprache]**. Skript und Sperre gibt es dort nicht.

## 7 Offene Punkte

- Wheel-Hash 01a0ef9 und SHA-256 972b22d2… des Wheels sind eingetragen (Build 2026-12-03; die Skript-SHA-256 steht bereits in `stick/LIESMICH.txt`).
- **[offen]** Ob das Repository am Messrechner ohne Anmeldung erreichbar ist (F7 des Ablaufplans); Rückfall: Stick.
- **[Annahme]** Python 3.11.9 und die Pakete aus Abschnitt 1 liegen seit dem 2026-11-23 in der venv.
