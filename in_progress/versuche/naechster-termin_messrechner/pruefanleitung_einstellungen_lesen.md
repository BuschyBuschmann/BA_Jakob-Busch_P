# Prüfanleitung PSV-Einstellungen lesen (M0 von PL-090, nur Lesen)

> **Gültig für Version 0.4.0** (angepasst 2026-12-30). Vertiefung zu GT-205. Installation, Variablen (`$PY`, `$ARB`, `$T`, `$S`, `$KON`, `$REF`) und Reihenfolge stehen in `gesamttest_0.4.0.md`, Abschnitt 0; Ergebnisse kommen in `protokoll_gesamttest_0.4.0.md`.

Stand: 2026-12-04. Grundlage: Plan `in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`, Prüfliste V1, V2 (nur lesend), V4 (Filter-ProgID), Fensterparameter aus O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`, Abschnitte 2.2 bis 2.9, 8).

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat** (danach `/laborbuch`). Alle COM-Namen stammen aus dem Handbuch und sind am Gerät unbestätigt; ein Fehlereintrag im Bericht ist ein **Befund, kein Fehler der Anleitung**. Nichts vor Ort korrigieren.

## Was das Skript tut und nicht tut

`software/tools/erkundung/psv_einstellungen_erkunden.py` liest Einstellungs-Properties (Allgemein, Frequenz, Mittelung, Trigger, SE, Front End, alle Kanäle einschließlich Fenster und Filterobjekt, Generator-Properties, beide Vibrometerwege) und die ProgIDs `PolyDigitalFilters.*`/`PolyWaveforms.*` aus der Registry. Es **schreibt keine PSV-Einstellung**, ruft kein `Save`/`Load`/`Start`/`Stop`/`Validate`, erzeugt keine Filter- oder Signalformobjekte, startet PSV nicht und fasst Generator und Laser nicht an. Es legt nur zwei neue Dateien im Ausgabeordner an (nie überschrieben).

## Vorbereitung

1. PSV im **Datenerfassungsmodus**, keine Messung, **kein Einstellungsdialog offen**, Generator aus (Shaker getrennt oder Ausgang aus, reine Vorsicht).
   Prozessname prüfen: `Get-Process | Where-Object { $_.ProcessName -like '*psv*' }` muss PSV zeigen. Das Skript erkennt PSV nur an „psv“ im Prozessnamen; sonst endet es mit Exit 3, ohne etwas zu lesen.
2. PowerShell (Ausgabeordner **nicht** unter `PyCharmProject`; Pfade anpassen):

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$T   = "D:\Messdaten\DAL\BA Jakob Busch\gesamttest_0.4.0"
$SK  = "$T\paket\tools\erkundung\psv_einstellungen_erkunden.py"
$OUT = "$T\ergebnisse\erkundung"
$env:PYTHONUTF8 = 1
```

3. Das Skript liegt im Offline-Paket; seine Prüfsumme ist mit GT-002 geprüft.

## Schritte

| Nr | Befehl / Aktion | Erwartung |
|---|---|---|
| 1 | `& $PY -c "import win32com.client"` | keine Ausgabe |
| 2 | `& $PY $SK --out $OUT` (ca. 1 bis 2 Minuten) | Zeilen `Bericht: ...json`, `Bericht: ...md`, `Status: vollstaendig`, Exit-Code `$LASTEXITCODE` = 0 |
| 3 | PSV ansehen | keine Dialoge, kein Laser-/Spiegelzug, Generator unverändert aus |
| 4 | `.md` öffnen: Abschnitt „ProgIDs (Registry, V4)“ | Liste von `PolyDigitalFilters.*` mit CLSID; leere Liste notieren (Befund) |
| 5 | `.md`: Abschnitte „Kanäle“, „Trigger“, „SE“, „Generator“ | je Property Wert (Enum als Zahl) oder `FEHLER ...`; erwartet u. a. `InputRange` am Vibrometerkanal mit Fehler „unterstützt keinen Eingangsbereich“ |
| 6 | `.md`: `WindowFunction` und `WindowFunctionParams` je Kanal | aktuelle Werte (Standard nach Umstellen der Fensterart wird erst in `pruefanleitung_einstellungen_schreiben.md`, ES10, geprüft, hier nur Ist-Stand) |
| 7 | `.md`: „Inv.“-Zusammenhang: Kanäle mit angehaktem „Inv.“ in PSV notieren, `Unit`/`Calibration` dieser Kanäle ablesen | nur Dokumentation (Ref1 am 2026-11-23: `m/s² / V`, 987,91) |
| 8 | `.md`: „Vibrometer Weg A“ und „Weg B“ vergleichen | je Weg Properties mit Wert oder Fehler; notieren, welcher Weg überhaupt lesbar ist und ob Bereichsnamen erscheinen |
| 9 | Beide Dateien (`.json`, `.md`) durchsehen: Benutzername/Pfade ungeschwärzt? Dann vor dem Upload entfernen | Ordner `in_progress/versuche/` (neuer Unterordner), Rechnername steht im Klartext |
| 10 | Notieren: Hat PSV sich in irgendeiner Weise verändert (Dialog, Anzeige, Generator)? | nein |

## Abbruchkriterien (Strg+C, Bericht trotzdem ablegen)

- PSV zeigt einen Dialog, Fehler oder reagiert nicht mehr.
- Laser schaltet oder Spiegel bewegt sich. Das darf nicht passieren; als Befund melden.
- Der Generator geht an: **sofort Ausgang/Verstärker am Gerät ausschalten**, dann erst Skript abbrechen und melden. Das Skript schaltet nichts ab.
- Das Skript meldet „verweigert“ (`VerweigertError`) oder bricht mit Status `fehler` ab.
- Status `psv_nicht_bereit` (Exit 3): PSV starten und Schritt 2 wiederholen, nichts anderes tun.
- Schritt 2 dauert über 5 Minuten (Hängen eines COM-Aufrufs vermuten): Strg+C versuchen. Unter Windows greift es erst, wenn der hängende Aufruf zurückkehrt; dann wird ein Teilbericht geschrieben (Status `abgebrochen`). Reagiert das Fenster nicht, PowerShell-Fenster schließen oder den Python-Prozess beenden (`Stop-Process -Name python`); **dann gibt es keinen Teilbericht**, Hergang notieren.

Exit-Codes: 0 gelesen, 2 Aufruffehler (z. B. `--out` unter PyCharmProject), 3 PSV nicht bereit, 4 Fehler, 130 Strg+C.

## Was daraus folgt (für M1/M2, nur Auswertung am Schreibtisch)

Verfügbarkeit und Enum-Zahlen je Property (V1), nutzbarer Vibrometerweg lesend (V2, Schreiben: `pruefanleitung_einstellungen_schreiben.md`), Filter-ProgID (V4), Fensterparameter-Ist-Stand. Hardwaretest-Status bis zur Bestätigung durch Jakob: **nicht bestätigt**.
