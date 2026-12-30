# Messungen aus eigenen Python-Skripten (R-080)

Anleitung für Mitarbeitende mit Python-Kenntnissen (PyCharm oder Konsole). Das Skript steuert
dieselbe Ablaufsteuerung wie die Oberfläche: Warteschlange anlegen, Werte einzelner Messungen
ändern, Trockenlauf und Messung starten. PSV-Einstellungen setzt das Skript nur über `setze_einstellungen` (Abschnitt 9).
Ein lauffähiges Beispiel steht in `tools/beispiele/skript_trockenlauf.py` (Simulator).

## 1. Aufruf und Sitzung

```python
from pathlib import Path
from ldv_automation.skript import oeffne, Politik, PausenPolitik

with oeffne(messdaten=Path("D:/Messdaten")) as s:  # verbindet; Ende: abbrechen, trennen
    m = s.messung("Platte_Mitte", "D:/psv/platte.set", parameter={"fft.linien": 800})
    s.pausenpunkt("Sensorkopf umsetzen")
    s.setze_parameter(m, fft__bandbreite_hz=3125.0)  # Wert ändern, Rest bleibt
    bericht = s.trockenlauf(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
```

`oeffne(*, messdaten, simulator=None, psv=False, betriebsart=None, konfig=None,
synchron=False, uhr=None)`: `messdaten` ist Pflicht (kein stiller Standard; gleiche Regeln wie in der
Oberfläche). Standard ist der Simulator; `psv=True` nutzt die echte PSV über COM (nur Windows mit
pywin32, das Skript startet PSV nie selbst). Bei `psv=True` ist `betriebsart` **Pflicht**
(z. B. `Betriebsart.NUR_LESEN`); ohne Angabe wirft `oeffne` `ValueError`, damit das `with` nicht
unbemerkt im Simulator ohne Betriebssperre startet. `Betriebsart.MESSEN` ist als Startbetriebsart nur mit `psv=True` erlaubt (SPERR-UMB-1); Messen braucht trotzdem `freigabe=`. Ohne `psv` ist der Standard `SIMULATOR`. `konfig` ist die JSON-Konfiguration des Messrechners.
`an(sitzung, ...)` hüllt eine vorhandene `Sitzung` ein und ist (vor allem mit `simulator=True`)
eine **reine Testhilfe**, nicht der normale Einstieg; Skripte benutzen `oeffne(...)`. Auf die
umhüllte Sitzung (`s.sitzung`) greift ein Skript **nicht** zu (siehe Abschnitt 8). Beim Betreten laufen Geräte- und
Wächter-Thread im Hintergrund, das Skript im Hauptthread; `synchron=True` arbeitet ohne Threads
mit simulierter Zeit (Tests).

**Ausgabe umleiten (Windows):** Leitet man die Ausgabe eines eigenen Skripts in eine Datei oder an ein
anderes Programm um (`python skript.py > log.txt`), schreibt Python in der Zeichentabelle des Systems
(meist cp1252). Ein `print` mit einem Zeichen, das es dort nicht gibt (z. B. ✓ oder →), bricht das
Skript mit `UnicodeEncodeError` ab. Deshalb vorher in der PowerShell setzen:

```
$env:PYTHONUTF8=1
python skript.py > log.txt
```

`python -m ldv_automation …` und die Beispiele unter `tools/beispiele/` brechen auch ohne diese
Einstellung nicht ab (nicht darstellbare Zeichen erscheinen als `\u2713`). Der Import von
`ldv_automation` verändert die Ausgabe eines eigenen Skripts nicht.

## 2. Warteschlange und änderbare Parameter

| Aufruf | Wirkung |
|---|---|
| `messung(name, einstellungsdatei=None, *, parameter, zeitlimit_s, notiz, dateiname, position)` | legt eine Messung an, gibt einen Verweis (`MessungRef`) zurück |
| `pausenpunkt(text, *, position)` | legt einen Pausenpunkt an |
| `setze_parameter(ziel, **werte)` | ändert Parameter, führt mit vorhandenen zusammen |
| `entferne_parameter(ziel, *schluessel)`, `setze_zeitlimit(ziel, s)` | nimmt Parameter weg, setzt das Zeitlimit |
| `entferne(ziel)`, `verschiebe(ziel, position)`, `eintraege()` | Struktur ändern, ansehen |
| `speichere(pfad)`, `lade(pfad)`, `zuruecksetzen()` | Datei-Übergabe, erneut ausführen |

**Dateiname (R-026):** `dateiname="Platte_oben"` speichert die Messung als `Platte_oben.svd`
(plus `Platte_oben.protokoll.json`) im Durchgangsordner, genau unter diesem Namen, ohne Nummern-
Präfix; eine Endung `.svd` wird entfernt. Ohne Angabe gilt `JJJJ-MM-TT_Messergebnis` (Datum des
Messstarts), bei vorhandenem Namen `…_2`, `…_3`. Ein gewählter Name, der schon existiert, endet
in der Vorprüfung mit Fehler (nie überschreiben); eine Wiederholung nach Fehler hängt `_v2`,
`_v3` an. Abgewiesen (`ValueError` beim Anlegen): Pfadtrenner, Sonderzeichen außer
`_ - . + ( ) ,` und Leerzeichen, Punkt am Ende, mehr als 100 Zeichen sowie reservierte
Windows-Namen (`CON`, `NUL`, `COM1`, `COM¹` …). Zerlegte Akzente werden nach NFC normalisiert und
akzeptiert. Eine Prüfung der Gesamtpfadlänge (Windows `MAX_PATH`) findet nicht statt.

**Reihenfolge im Bericht:** `bericht.messprotokolle`, `bericht.messdateien` und
`lese_messprotokolle()` liefern die Einträge in Messreihenfolge (Startzeit `zeit_start` aus dem
Protokoll; bei gleicher Zeit nach Dateiname mit Zahlen als Zahlen), nicht alphabetisch. Eine
Wiederholung (`…_v2`) steht an der Stelle ihres Starts.

`ziel` ist der Verweis, die UUID oder der **eindeutige** Name einer Messung (mehrdeutig:
`SkriptFehler`, unbekannt: `KeyError`). Nur wartende Einträge sind änderbar. Änderbare Parameter
(Katalog, `s.parameter`; Schlüssel mit `__` statt `.` als Schlüsselwort oder per `**{...}`):

| Schlüssel | Typ | Bereich |
|---|---|---|
| `fft.bandbreite_hz` | float | > 0 Hz, **nur eine von PSV gemeldete Stufe** (sonst lehnt der Start ab) |
| `fft.linien` | int | 1 … 2147483647 (Grenze des COM-Datentyps, kein Gerätewert; welche Stufen PSV annimmt, zeigt erst das Rücklesen) |
| `mittelung.anzahl` | int | 3 … 10000 |
| `mittelung.typ` | Text | `Off`, `Magnitude`, `Complex`, `Time`, `Peakhold` |

Ungültige Werte werfen `ValueError` mit Schlüssel und Bereich, ebenso Text mit ungültigem Unicode
(einzelne Surrogate) in Name, Notiz, Pfad, Textparametern (z. B. `generator.signalform`) oder
Pausenpunkt; ein ungültiger Durchgangsname (`messen(name)`) wird vor Freigabe und Betriebsartwechsel
abgewiesen. Das Speichern ergibt eine
`.warteschlange.json`, die die Oberfläche mit „Laden …“ öffnet (Variante „Datei-Übergabe“).

## 3. Durchgänge, Rückrufe, Bericht

`starte_trockenlauf(name=None, *, politik)` und `starte_messung(...)` starten **nicht blockierend**
und geben einen `Durchgang` zurück; `trockenlauf(...)` und `messen(...)` starten und warten. Der
Trockenlauf wechselt selbst in die Betriebsart TROCKENLAUF, das Messen in SIMULATOR bzw. gegen die
echte PSV (nur mit Freigabe, Abschnitt 13) in MESSEN (Trockenlauf und Messung nacheinander:
dazwischen `s.zuruecksetzen()`). `lade_set_datei` wechselt aus `NUR_LESEN` ebenfalls nach TROCKENLAUF und bleibt dort (Abschnitt 9b). Ohne **wartende Messung** gibt es keinen
Durchgang: Der Start wirft `ValueError("Start nicht möglich: keine wartende Messung")`, wie in der
Oberfläche (leere Warteschlange, nur Pausenpunkte oder bereits abgearbeitete Einträge).

`Durchgang.warte(*, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` pollt etwa
alle 0,05 s, leert die Ereignisse und liefert einen `DurchgangBericht`: `ergebnis`, `ordner`,
`zusammenfassung`, `messprotokolle`, `messdateien`, `bild`, `vollstaendig` (nur wenn
mindestens eine Messung fertig wurde und nichts fehlschlug oder übersprungen wurde); `lese_messprotokolle()` liest die JSON-Protokolle. Zustand:
`zustand`, `bild`, `offener_fehler`, `offener_pausenpunkt`.

## 4. Politik und Live-Eingriffe

Die Steuerung hält bei jedem Fehler und Pausenpunkt an; die Hülle antwortet wie eine Person.
Ausnahme ist der Haken „bei Fehler überspringen“ (R-019, O1 beantwortet in N6), siehe unten.
`Politik(fehler, max_wiederholungen, pausenpunkt)`:

* Fehler: `ANHALTEN` (Standard, wirft `EntscheidungNoetig`, der Durchgang bleibt stehen),
  `ABBRECHEN`, `UEBERSPRINGEN`, `WIEDERHOLEN`. Wiederholen **nur mit Obergrenze**
  `max_wiederholungen` von 1 bis **2** je Messung, danach Abbruch (N6, R-081). Ein Wert über 2
  wirft schon beim Anlegen der `Politik` `ValueError`, in jeder Betriebsart.
* `fehler=FehlerPolitik.UEBERSPRINGEN` entspricht dem Kästchen „bei Fehler überspringen“ der
  Oberfläche (R-019) und wird beim Start an die Steuerung übergeben (`Sitzung.starte(...,
  bei_fehler_ueberspringen=True)`). Die Steuerung überspringt dann gewöhnliche Messfehler
  (Vorprüfung, Gerätefehler der Messsoftware, Zeitlimit, fehlende Messdatei) selbst: Die Messung
  steht im Messprotokoll mit `fehlerentscheidung: "ueberspringen"` und
  `fehlerstrategie: "UeberspringenBeiFehler (R-019, bei Fehler überspringen: an)"`, die nächste
  startet. **Immer angehalten** bleiben `GERAET_UNKLAR` und Gerätehänger (`GeraetUnklar`) sowie
  Verweigerung, Abweichung, fremde Aktivität am Gerät und Abgleich-Verweigerung: `warte` wirft dort
  `EntscheidungNoetig`, auch mit `UEBERSPRINGEN`. Ohne Haken steht
  `PausierenUndNachfragen (R-019, bei Fehler überspringen: aus)` im Protokoll.
  *Verhaltensänderung:* Früher übersprang `UEBERSPRINGEN` auch diese Sicherheitsfälle.
* Standard von `messen(freigabe=...)` ist `STANDARD_POLITIK_MESSEN` (bei Fehler `ABBRECHEN`, Pausenpunkt
  `ANHALTEN`), siehe Abschnitt 13.
* Pausenpunkt: `ANHALTEN` (Standard) oder `BESTAETIGEN` (das Skript bestätigt selbst und übernimmt
  damit die Verantwortung der Person, z. B. für das Umsetzen des Sensors; nur bewusst einsetzen).
* Die Rückrufe `bei_fehler(anlass)` und `bei_pausenpunkt(anlass)` gehen der Politik vor und
  dürfen `d.wiederhole()`, `d.ueberspringe()`, `d.bestaetige()`, `d.brich_ab()` aufrufen. Weitere
  Live-Eingriffe: `d.pausiere()`, `d.setze_fort()`. Strg+C in `warte` bricht den Durchgang ab.
  Beantwortet ein Rückruf den Pausenpunkt bzw. Fehler selbst, gilt das als Antwort: `warte` wirft
  dann auch bei Politik `ANHALTEN` kein `EntscheidungNoetig`, und derselbe Punkt wird nicht ein
  zweites Mal beantwortet. Antwortet der Rückruf nicht, gilt die Politik.
  Ein Rückruf läuft je Wartezustand höchstens einmal, auch über mehrere `warte`-Aufrufe (nach
  `EntscheidungNoetig` ruft ein erneutes `warte` ihn für denselben Pausenpunkt bzw. Fehler nicht noch
  einmal; die Politik gilt weiter). Antworten außerhalb von `warte` (z. B. `d.bestaetige()` nach
  `d.offener_pausenpunkt`) zählen ebenfalls als Antwort.

## 5. Fehlerklassen (alle unter `SkriptFehler`)

`EntscheidungNoetig(info, durchgang)`; `DurchgangFehlgeschlagen(bericht)` bei `streng` und nicht
`VOLLSTAENDIG` (auch Abbruch, kein stiller Erfolg); `GeraetUnklar` (Unterklasse; PSV am Gerät
prüfen); `SkriptTimeout` (der Durchgang läuft weiter); `MessenGesperrt` (Messen ohne Freigabe oder ohne Zeitlimit); `FreigabeAbgelehnt` (`ValueError`, aus `ldv_automation.skript` importierbar: eine Freischaltbedingung fehlt, jede einzeln im Text); `GeraetBelegt` (Sperre belegt: beim Betreten des `with` und beim Wechsel in eine PSV-Betriebsart).
Fehler der Sitzung und der Domäne (`ValueError`, `KeyError`, `IndexError`, `FileExistsError`) werden
unverändert durchgereicht; es gelten alle Prüfungen von `Sitzung.starte`.

## 6. Kennzeichnung im Protokoll

Messprotokoll `schema_version` **4** und Ereignis `durchgang_start` tragen `quelle`
(`"skript"` bzw. `"oberflaeche"`) und bei Skripten `skript = {pfad, sha256, grund}` (aus
`__main__.__file__` bzw. `sys.argv[0]`; ist beides nicht ermittelbar, stehen `null` und der Grund
darin). Bei einer echten Messung mit Freigabe steht zusätzlich das optionale Feld `skript_freigabe`
(Abschnitt 13; `schema_version` bleibt 4). Protokolle mit `schema_version` 2 und 3 bleiben lesbar (`lese_messprotokoll`). Sonst entsprechen
Ablauf und Protokoll einem Durchgang aus der Oberfläche (Test: `tests/skript`).

## 7. Sperre zwischen Skript und Oberfläche (nur echte PSV)

Skript und Oberfläche laufen als getrennte Prozesse und sind **nie gleichzeitig mit der echten PSV
verbunden**. Solange ein Skript mit der PSV verbunden ist (`psv=True`, Betriebsarten NUR_LESEN,
TROCKENLAUF, MESSEN), zeigt die Oberfläche „Gesperrt: Skript läuft (Prozess-ID, Zeit, Skriptpfad)“ und
deaktiviert Bedienelemente; umgekehrt wirft das Betreten (`with`) `GeraetBelegt`, solange die
Oberfläche mit der PSV verbunden ist. Auch der Wechsel einer Simulator-Betriebsart in eine
PSV-Betriebsart wird dann abgelehnt (`GeraetBelegt`). Eine verwaiste Sperre hebt **nur** der Befehl
unten auf, nicht die Skript-Schnittstelle.

**Gegen den Simulator gibt es keine Sperre:** Skript und Oberfläche nehmen und prüfen sie nicht und
stören sich nicht (auch nicht bei gehaltener PSV-Sperre).

Ort: Benutzerordner (Windows `%LOCALAPPDATA%\ldv_automation`, ein Windows-Konto je Messrechner),
nicht der Messdaten-Ordner. Endet ein Prozess ohne Freigabe (Absturz) oder ist der Gerätezustand beim
Ende unklar, bleibt die Sperre **verwaist** und blockiert die PSV-Verbindung (fail-closed), bis sie
gezielt aufgehoben wird, nachdem die PSV geprüft ist (Befehle unten).

Nach `GERAET_UNKLAR` bleibt die Sperre auch über Gerätetausch und Betriebsartwechsel **im selben
Prozess** gesetzt (Ereignis `sperre_ungeklaert`). Sie wird erst wieder normal freigegeben, wenn an der
echten PSV „gestoppt“ und „Generator aus“ (`GeneratorsOn`) gelesen sind, beim Verbinden oder beim
Zurücklesen der Einstellungen (Ereignis `sperre_geklaert`); nicht lesbar zählt nicht, und ein
Simulator bestätigt nichts (am Gerät nicht bestätigt).

**Ende des `with`:** Abbrechen wartet 15 s plus zweimal `stop_frist_s` (Stop-Phase und Nachlauf). Ist
der Generator noch nicht als aus bestätigt, kommt die Aufrufgrenze (60 s) hinzu, damit ein langsamer
Aufruf zurückkehren und der Nachlauf abschalten kann; das gilt auch, wenn die Anregung erst während
des Wartens beginnt. Vor diesem langen Warten steht ein Hinweis mit der Frist auf `stderr`. Auf das
Ende des Geräte-Threads wartet das Skript dann mindestens noch 5 s plus `stop_frist_s`. Mit den
Standardwerten (`stop_frist_s` 10 s) sind das höchstens 95 s für das Abbrechen und rechnerisch bis
etwa 115 s bis zum Ende der Threads (95 s, 5 s, 15 s), dazu gegebenenfalls die Frist der
Benachrichtigung (`benachrichtigung_frist_s`). Ist zu diesem Zeitpunkt noch nicht nachgewiesen, dass
der Scan angelaufen ist (nächster Absatz), kommt zu beiden Wartezeiten `scan_anlauf_frist_s`
(Standard 10 s) hinzu: höchstens 105 s und rechnerisch bis etwa 135 s.

**Scanstart nachweisen (`scan_anlauf_frist_s`, `scan_ruhe_s`):** Kehrt `ScanEx` zurück und die PSV meldet noch
„gestoppt“, gilt der Scan nicht als beendet. Als gelaufen gilt er erst, wenn die PSV einen aktiven
Zustand gemeldet hat oder die Messdatei da ist und ihre Größe über die Beruhigungszeit `scan_ruhe_s`
nicht ändert (die PSV könnte sie schon beim Start anlegen). Solange behält die Software das Recht auf `Stop` und
gibt den Generator nicht frei. Nach Ablauf der Frist ohne beides sendet sie `Stop` und endet in
`GERAET_UNKLAR`: PSV am Gerät prüfen. Das gilt auch, wenn `ScanEx` mit einem Fehler endet und der
Anlauf ungeklärt bleibt. Beide Schlüssel stehen in der Konfiguration (Zahl): `scan_anlauf_frist_s`
1 bis 600 s, Standard 10 s; `scan_ruhe_s` 0,5 bis 60 s, Standard 2 s; beides **unbelegte Annahmen**.
Ist der Scan nie aktiv zu sehen (`ScanEx` blockiert bis zum Ende), dauert jede Messung um
`scan_ruhe_s` länger; das Zeitlimit der Messung wird dafür um höchstens diese Zeit (plus zwei
Abfragetakte) aufgeschoben, wenn `ScanEx` vor dem Limit zurückgekehrt ist und die Datei seither ruhig ist. Ob `ScanEx` vor dem Anlaufen zurückkehrt, ist **am Gerät
nicht bestätigt**.
Bleibt der Generator unbestätigt, steht auf `stderr` „Der Generator gibt möglicherweise noch aus“:
PSV am Gerät prüfen, Generator dort abschalten. Diese Warnung erscheint auch, wenn ein weiteres Strg+C
das Warten beendet. **Nicht mit Strg+C abkürzen:** Endet der Prozess, bevor der Geräte-Thread
abgeschaltet hat, gibt der Generator möglicherweise weiter aus. Die Warnung entfällt, sobald
„gestoppt“ und „Generator aus“ wie bei der Betriebssperre (oben) an der echten PSV gelesen sind.

**Restrisiko, falls `ScanEx` bis zum Scanende blockiert (am Gerät ungeklärt):** Die Wartezeit rechnet
mit der Aufrufgrenze von 60 s, für `ScanEx` gilt aber das Zeitlimit der Messung (z. B. 300 s).
Blockiert `ScanEx`, kann weder `Stop` noch das Abschalten dazwischen laufen: Der Nachlauf beginnt erst,
wenn `ScanEx` zurückkehrt. Dauert der Scan länger als die Wartezeit, endet das Skript mit den Warnungen
oben, **während der Generator noch läuft**; dann in PSV stoppen und den Generator dort abschalten. Ob
`ScanEx` blockiert, wird vor dem ersten Gerätetest mit Anregung am Gerät geklärt
(`pruefanleitung_skript_messen.md`, „Anregung im Messweg“).

**Abbruch in der Vorbereitung:** Ein Abbruch oder das Ende des Geräte-Threads während der Vorbereitung
(z. B. im langsamen `Settings.Load`) wird vor dem Anregungsfenster und unmittelbar vor `ScanEx`
geprüft: Es startet kein Scan mehr, die Messung steht als `abgebrochen` im Protokoll. Ein noch
wartendes „pause“ oder „fortsetzen“ ist damit überholt und wird ohne Warnung erledigt.

```
python -m ldv_automation sperre              # Zustand anzeigen
python -m ldv_automation sperre --aufheben   # nur eine verwaiste Sperre; nie eine lebende
```

## 8. Grenzen

* **Messen gegen die echte PSV nur mit Freigabe** (`messen(freigabe=SkriptFreigabe(...))`,
  Abschnitt 13); ohne sie `MessenGesperrt`, nichts wird gestartet. Der Simulator braucht keine.
  Aus dem Skript wird ohne erklärte Anregung nur mit **Generator aus** gemessen. Anregung im
  Messweg gibt es nur mit der ausdrücklichen Erklärung in der Freigabe (Abschnitt 13, „Anregung im
  Messweg“, A5-3, ADR-051); Laser und Messpunkt setzt die Software nie.
* **`s.sitzung` ist kein unterstützter Zugriff.** Wer darauf zugreift, umgeht `MessenGesperrt`, die
  Prüfungen der Hülle und die Kennzeichnung `quelle`/`skript` im Protokoll; auch dort verlangt
  `Sitzung` für MESSEN im Skriptbetrieb die Freigabe, aber wer den Quelltext ändert, umgeht sie.
* PSV-Einstellungen nur über `setze_einstellungen` (Abschnitt 9) und `.set` nur über `lade_set_datei` (Abschnitt 9b; wechselt in `NUR_LESEN` nach `TROCKENLAUF`), kein Skriptstart aus der Oberfläche. Der Jupyter-Bericht (Abschnitt 14) entsteht aus einer
  fertigen `.svd`, nicht automatisch nach einer Messung.
* Am Messrechner arbeitet ein Windows-Konto (die Sperre liegt im Benutzerordner). Die Sperre schützt
  vor Versehen, nicht vor absichtlichem Umgehen. Gegen echte Hardware ist das Skript noch nicht
  geprüft (nur Simulator); das echte Messen (Abschnitt 13) ist **am Gerät nicht bestätigt**.

## 9. PSV-Einstellungen setzen (R-090)

```python
with oeffne(messdaten=Path("D:/Messdaten")) as s:
    e = s.setze_einstellungen({"kanal.2.aktiv": False}, fft__bandbreite_hz=3125.0, fft__linien=1600)
    for f in e.felder:  # Soll, Ist, Status je Feld
        print(f.schluessel, f.soll, f.ist, f.status)
    e = s.setze_einstellungen(
        trigger__quelle="External", streng=False
    )  # Ergebnis prüfen statt Ausnahme
    if not e.ok:
        print(e.text())
```

* Schlüssel stehen im Katalog `s.einstellungskatalog` (78 Einträge, alle Reiter; Kanalfelder
  `kanal.<i>.<feld>` mit i ab 1; als Schlüsselwort `__` statt `.`). Enums als Name, Schalter als `bool`.
  Nur Modus FFT.
* **Nicht setzbar** (Ablehnung mit Meldung, nichts wird geschrieben): Anzeigefelder (z. B.
  `fft.aufloesung_hz`, Fensterparameter, Vibrometer außer Messbereich und Trackingfilter) und
  alle Generatorfelder. Es wird kein Generator, kein Laser und kein Scan angesprochen.
* **Sicherheit:** Geschrieben wird nur ohne laufenden Durchgang und nur, wenn das Gerät unmittelbar
  davor im Zustand **gestoppt** gelesen wurde. Sonst `EinstellungenFehlgeschlagen`
  (`status="abgelehnt"`, `ergebnis`), nichts geschrieben. Die Reihenfolge ergibt sich aus dem Katalog.
* **Ergebnis** (`EinstellungsErgebnis`): `status` = `gesetzt` | `abweichung` (z. B. eingerastet,
  PSV rastet Trigger aus) | `teilweise` (Teilzustand, Fehler je Feld) | `fehler` | `abgelehnt`;
  `felder` (Soll, vorher, Ist, Status, Text), `still_geaendert` (nicht angeforderte Felder, die sich
  änderten), `einstellungsstand`. Mit `streng=True` (Standard) wirft alles außer `gesetzt`
  `EinstellungenFehlgeschlagen`; `e.ergebnis` enthält auch den Teilzustand.
* **Protokoll:** Ereignis `einstellungen` und, bis zum Trennen, in jedem folgenden Messprotokoll das
  optionale Feld `einstellungen` (Schema 4). `angewendet` gilt nur für die Messung direkt
  danach, nicht für spätere: die Messung lädt ihre `.set`, die die Werte überschreiben kann;
  maßgeblich ist `einstellungen_ist`. Ein Durchgang ganz ohne `.set`: siehe Abschnitt 9a.
* **Timeout** (`SkriptTimeout`): Der Befehl kann noch in der Warteschlange stehen und später
  schreiben (Katalogprüfung, Gestoppt-Pflicht und Richtlinie gelten weiter). Danach den Zustand
  prüfen (`einstellungs_ergebnis`, Rücklesen), nicht blind wiederholen.
* Gegen die echte PSV ist das Schreiben **am Gerät nicht geprüft**.

### 9a. Messung ohne `.set` (R-091)

```python
with oeffne(messdaten=Path("D:/Messdaten")) as s:
    s.setze_einstellungen(fft__bandbreite_hz=3125.0, fft__linien=1600)
    s.messung("Platte_Mitte")  # keine .set: nichts wird geladen
    s.messung("Platte_Rand", parameter={"fft.linien": 800})
```

* `einstellungsdatei` ist optional (`None`). Die Messung lädt dann nichts; Anfangszustand ist der
  PSV-Stand beim Start (Ergebnis von `setze_einstellungen` bzw. was in PSV eingestellt ist).
  `parameter` wirken wie bisher auf diesen Stand.
* **Protokoll** (Schema 4): `einstellungsdatei` = `{"pfad": null, "sha256": null,
  "quelle": "neu"}` (mit `.set`: `quelle` = `"set"`); den vollständigen Ist-Stand enthält
  `einstellungen_ist`. Messpunkte und Abgleich kommen aus dem PSV-Stand, nicht aus einer `.set`.
  Das Protokollfeld `einstellungen.hinweis` nennt das und steht bei jeder Messung ohne `.set`
  im Protokoll, auch wenn `setze_einstellungen` nie lief (`angewendet` ist dann `null`). Zuvor
  gesetzte Werte bleiben in PSV stehen und gelten für alle folgenden Messungen ohne `.set`
  (anders als bei einer `.set`).
* Im Dialog „Durchgang starten“ sind Messpunkte und Generator solcher Messungen vorab unbekannt.
* Eine gespeicherte Warteschlange darf `"einstellungsdatei": null` enthalten.

### 9b. `.set` laden und Parameter anzeigen (R-090, ADR-053)

```python
r = s.lade_set_datei("D:/psv/platte.set")  # PSV lädt die Datei, die Parameter werden zurückgelesen
print(r.text())  # Kurzfassung: Modus, FFT, Mittelung, Trigger, aktive Kanäle
print(r.text(voll=True))  # alle gelesenen Felder nach Reitern, mit Einheit
```

* **Das Gerät lädt, die Werte kommen vom Gerät.** `Settings.Load` mit der freigegebenen Maske
  (Acquisition, Alignment, APS, 2D, 3D), danach wird der Stand per COM zurückgelesen. Die Ausgabe
  zeigt also COM-Werte (SI), keine aus der Datei gelesenen Werte; das Dateiformat ist nicht
  dokumentiert. Ein nicht lesbares Feld steht als `–` mit Grund da, nie als erfundener Wert.
* **Rückgabe statt Ausgabe:** `SetLadeErgebnis` mit `ok`, `pfad`, `sha256`, `meldung`,
  `geraetezustand`, `werte`, `nicht_lesbar`, `messpunkte`, `generator` (`aus`/`aktiv`/`unbekannt`,
  dazu `generator_amplitude_v`), `hinweise`, `betriebsart_vorher`, `betriebsart_nachher`,
  `gewechselt`. Der Aufruf druckt nichts. `streng=True` (Standard) wirft bei `ok = False`
  `SetLadenFehlgeschlagen` (mit `.ergebnis`); `streng=False` gibt `ok = False` als Ergebnis zurück.
  **Ausnahmen gelten auch bei `streng=False`:** `ValueError` vor dem Wechsel, `SkriptTimeout` und ein
  `SkriptFehler`, wenn der Geräte-Thread beim Warten einen Fehler meldet oder den Befehl verwirft.
  Ein vorher erfolgter Wechsel nach `TROCKENLAUF` bleibt dann bestehen; den Stand mit
  `s.sitzung.einstellungs_lesung()` prüfen.
  Relative Pfade werden absolut aufgelöst; fehlende Datei oder falsche Endung: `ValueError`, vor
  jedem Zugriff aufs Gerät.
* **Betriebsartwechsel (ADR-053):** Laden braucht Schreibzugriff (ab `TROCKENLAUF`). In `NUR_LESEN`
  wechselt der Aufruf **selbst nach `TROCKENLAUF` und die Sitzung bleibt dort** (Zeile
  „Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF (bleibt so)“ in der Ausgabe). Folge: Die
  Schreibsperre von `NUR_LESEN` entfällt für den Rest der Sitzung, ein späteres
  `setze_einstellungen` wird nicht mehr abgelehnt. Scannen bleibt `MESSEN` und der Freigabe
  vorbehalten. In `SIMULATOR`, `TROCKENLAUF` und `MESSEN` gibt es keinen Wechsel, nie einen nach
  `MESSEN`. Die Betriebssperre bleibt über den Wechsel gehalten.
* **Vor dem Wechsel geprüft** (sonst bleibt die Betriebsart unverändert): kein Durchgang, keine
  Probe-Anregung, Gerätezustand nicht unklar, Verbindung vorhanden und der beim Verbinden gemeldete
  Gerätezustand **bekannt und „gestoppt“** (Wechsel nur bei bekanntem Zustand GESTOPPT; ein
  unbekannter Zustand wird verweigert, fail-closed; der Stand kann veraltet sein, im Zweifel neu
  verbinden). Maßgeblich
  bleibt die Prüfung „gestoppt“ im Geräte-Thread unmittelbar vor `Settings.Load`. Scheitert der
  Wechsel, wird die ursprüngliche Betriebsart wiederhergestellt (`ok = False`, nichts geladen); die
  Meldung nennt den tatsächlichen Zustand
  (scheitert auch der Rückfall und steht die Sitzung ohne Gerät in `TROCKENLAUF`, ist `ok = False`
  und `gewechselt = True`; die Ausgabe sagt dann „Laden nicht erfolgreich“ statt „bleibt so“).
* **Generator:** Enthält die `.set` einen aktiven Generator, bleibt das Laden erlaubt (S-33); das
  Ergebnis trägt `generator = "aktiv"` und einen deutlichen Hinweis. „Unbekannt“ (Stand nicht
  lesbar, mehr als ein Generator) wird nie als „aus“ angezeigt. Der Aufruf schaltet nichts ein
  oder aus.
* **Folgen für Messungen:** Die Lademaske **ersetzt Messpunkte und 3D-Abgleich** in PSV. Eine
  Messung mit eigener `.set` lädt weiter ihre Datei und überschreibt den Stand; Messungen **ohne**
  `.set` laufen mit dem zuletzt geladenen Stand (Abschnitt 9a).
* **Warnung (ADR-036):** Jeder spätere Betriebsartwechsel der Sitzung (z. B. `messen()` nach dem
  Laden in `TROCKENLAUF`) löscht den Merker „zuletzt geladene .set“. PSV behält den Stand, das
  Messprotokoll einer Messung ohne eigene `.set` trägt dann aber keinen Hinweis darauf. Nur
  dokumentiert und mit einem Charakterisierungstest festgehalten, nicht behoben.
* **Zeitlimit:** `SET_LADEN_TIMEOUT_S` = 300 s (**unbelegte Annahme**); bei `SkriptTimeout` kann der
  Befehl noch laufen, den Stand mit `s.sitzung.einstellungs_lesung()` prüfen, nicht blind wiederholen.
* **Am Gerät nicht bestätigt:** der Betriebsartwechsel unter der echten PSV, `Settings.Load`, die
  Dauer und der Generatorzustand nach dem Laden. Geprüft ist nur gegen Simulator und Attrappen
  (Prüfzeilen in `pruefanleitung_skript_messen.md`).

## 10. Probe-Anregung (R-092, ADR-035)

Der Generator (Anregung) wird aus dem Skript nur über die Zustandsmaschine der Anregung bedient
(`AUS -> VORBEREITET -> AUSGABE -> STOPPEND -> AUS`), jeder Austritt endet im gehärteten Stoppweg
(Generator aus, Messung stoppen, Fenster schließen, `GeneratorsOn = False` zurücklesen).

```python
with oeffne(messdaten=Path("D:/messdaten"), simulator=True) as s:
    s.setze_einstellungen(fft__linien=800)  # Einstellungen müssen gesetzt sein
    s.waehle_messpunkt(1)  # nur Auswahl der Software, kein Gerätezugriff
    if s.probe_moeglich().moeglich:  # alle Gründe in .gruende / .text
        # Grenzwert für den eigenen Aufbau selbst festlegen (V, größer 0, höchstens 10)
        with s.probe(1.0, offset_v=0.0, amplitude_max_v=GRENZWERT_V) as status:  # V (Spitze)
            ...  # s.probe_status: Aussteuerung live
    # nach dem Block: Generator aus, ``s.probe_status.phase == "beendet"``
```

* **Gesperrt** (`ProbeGesperrt`, Gerät unberührt, `e.code`, `e.status`): keine Amplitudengrenze
  (`amplitude_max_v`, siehe unten), Amplitude plus `|offset|` über der Grenze, Betriebssperre
  nicht gehalten, Einstellungen nicht gesetzt, kein Messpunkt gewählt, Durchgang aktiv.
* **Grenzwert `amplitude_max_v` (S-40):** Pflichtangabe in V bei jedem Start (`probe`,
  `probe_start`), endlich, größer 0, höchstens **10 V** (`AMPLITUDE_OBERGRENZE_V`). Es gibt keinen
  Standardwert und keine Vorbelegung; ohne Angabe ist die Probe gesperrt. Ist in der Konfiguration
  zusätzlich `generator_amplitude_max_v` gesetzt, gilt der **kleinere** der beiden Werte; der
  Konfigurationswert ersetzt die Angabe nicht. Eingabe und wirksame Grenze stehen im Protokoll der
  Probe. In der Oberfläche ist es das leere Pflichtfeld der Anregungsleiste.
* **Laser und Messpunkt stellt der Nutzer in PSV selbst ein (S-41).** Die Software schreibt keinen
  Messpunkt ins Gerät, schaltet keinen Laser (`SetSelectedMeasPoints`/`SetLaserOn` bleiben
  verboten) und **prüft beides nicht**. `waehle_messpunkt` hält nur fest, an welchem Punkt gemessen
  werden soll (Protokoll); ob der Laser wirklich dort steht, muss am Gerät geprüft werden.
* **Echte PSV:** Es gibt keine zusätzliche Skript-Sperre; es gelten nur die Sperren oben
  (Grenzwert, Betriebssperre, Einstellungen, Messpunkt; der Git-Stand sperrt nicht, SPERR-UMB-1).
  Der Hardwaretest (V7) steht aus.
* **Während der Probe** sind Durchgänge, `setze_einstellungen` und Lesen der Einstellungen
  abgelehnt; Trennen und Gerätetausch stoppen sie zuerst und werden verworfen, wenn der Generator
  nicht als aus bestätigt ist. Scheitert der Stopp, steht die Phase `fehler` (Alarm, Probe bleibt
  aktiv); hängt der Aufruf, wird das Gerät als verloren markiert (`ZeitlimitFehler` wird nie
  verschluckt). Kehrte der Aufruf zurück und war nur zu langsam, wird vorher einmal gestoppt und
  abgeschaltet; Alarm und `GERAET_UNKLAR` bleiben, die Meldung nennt aber ein dabei gelesenes „aus“.
  Ein Strg+C in diesem Abschaltversuch ändert daran nichts, das Gerät gilt als verloren.
* **Ungeklärter Start der Probe:** Wurde `Start` gesendet, aber nie ein aktiver Zustand gelesen,
  könnte die Dauermessung noch anlaufen. Das erste Stoppen schaltet ab und meldet einen Alarm (Phase
  `fehler`, das Recht auf `Stop` bleibt): PSV am Gerät prüfen und **erneut stoppen**. Bleibt das Gerät
  dabei gestoppt, gilt der Start als wirkungslos.
* **Strg+C und Threads:** `KeyboardInterrupt` trifft nur den Hauptthread, in dem das Skript läuft.
  `probe()` stößt darauf `probe_stopp` an; der Stoppweg selbst läuft im Geräte-Thread (Daemon).
  Ein zweites Strg+C beendet das Warten, nicht den Stoppweg. Stirbt der Prozess, bevor der Stoppweg
  fertig ist, kann der Generator weiter ausgeben: dann in PSV den Generator prüfen (offen: O15 V7
  Frage 6, am Gerät unbestätigt).
* **Protokoll:** Feld `anregung` = `{"proben": [...], "hinweise": [...]}` (höchstens 50 Proben) im
  **nächsten** Messprotokoll derselben Verbindung (nur dann, Schema 4; sonst `null`).


## 10a. Zähler „Versuch“ und Nachweis-.set (Paket A7)

* **Wiederholung:** `Messung.versuch` zählt jeden Lauf einer Messung (beginnt bei 1; „Wiederholen“ nach
  einem Fehler erhöht ihn). Jeder Lauf schreibt ein eigenes Protokoll und eine eigene Datei mit dem Suffix
  `_v<versuch>`; nichts wird überschrieben, deshalb zählen auch Fehlversuche mit. In Oberfläche und
  Meldungen heißt der zweite Lauf „Wiederholung 1“, der dritte „Wiederholung 2“ usw.
* **Nachweis-.set:** Der Konfigurationsschlüssel `einstellungen_sichern` (Standard `true`) sichert je
  Messung (auch im Trockenlauf) die PSV-Einstellung als `<Dateiname>[_v<k>].einstellungen.set` im
  Durchgangsordner. `false` schaltet das ab. **`Settings.Save` ist am Gerät unbestätigt** (U3 2-4 über
  die Oberfläche am Messrechner noch nicht erfolgreich beobachtet).
* **Abgleich-Warnung (R-003b):** Im Modus `warnen` steht die Warnung zusätzlich im Hinweisband (solange
  der Durchgang läuft und in der Zusammenfassung am Ende).


## 11. Benachrichtigung per E-Mail (R-025, Paket A6)

Die Software meldet Ereignisse eines Durchgangs per E-Mail an Daniel und Florian über das Konto des
Messrechners (Outlook). Webex ist zurückgestellt (W2 offen); ein zweiter Kanal braucht nur das Protokoll
`ldv_automation.benachrichtigung.kanal.Kanal`.

**Einschalten (Konfiguration des Messrechners, Schema bleibt 1):** `email_kanal` (`"aus"` Standard,
`"outlook"`, `"attrappe"`), `benachrichtigung_datei` (absoluter Pfad der Adressbuchdatei, Pflicht bei
`email_kanal` ungleich `"aus"`) und `benachrichtigung_frist_s` (Frist je Zustellung, Standard 30 s,
Bereich 1 bis 300 s, **unbelegte Annahme**). `"outlook"` hängt weder von `psv` noch von der Betriebsart ab;
Outlook wird nie ohne `email_kanal: "outlook"` angesprochen. `"attrappe"` sendet nichts (nur Tests).

**Fehlendes oder ungültiges Adressbuch:** Die Oberfläche startet trotzdem (Warnung auf stderr, Chip
„nicht eingerichtet“, Dialog „Kein gültiges Adressbuch …“) und misst ohne Benachrichtigung. Ein **Skript**
mit `oeffne(...)` bricht dagegen laut mit `AdressbuchFehler` ab (nie stillschweigend ohne Benachrichtigung).

**Standard speichern (Oberfläche):** „Als Standard speichern“ ersetzt nur den Wert von `standard` (atomar,
Symlinks werden aufgelöst und bleiben erhalten; Besitzer und ACLs bleiben nicht erhalten). Hat sich die Datei
seit dem Laden geändert (SHA-256), wird nicht geschrieben. Beim Schließen wartet `schliesse` höchstens
`benachrichtigung_frist_s` plus etwa 0,2 s.

**Adressen** stehen **nur** in der Adressbuchdatei `benachrichtigung.json` auf dem Messrechner, nie im
Repository, nie in der Konfiguration und nie im Protokoll. Aufbau und Platzhalter:
`software/konfig/beispiel_benachrichtigung.json` (Adressen `...@example.invalid`). Jede Zeile
`"Name": {"outlook": "adresse"}`; `"standard"` nennt die Standardempfänger (Daniel, Florian).

**Anlässe** (je Ereignis genau eine Nachricht): Messung fertig, Messung fehlgeschlagen (Durchgang wartet
auf Entscheidung), Messung fehlgeschlagen und übersprungen (R-019), Messung abgebrochen (Durchgang
beendet), Pausenpunkt erreicht, Durchgang abgeschlossen, Durchgang abgebrochen (ohne laufende Messung),
Gerätezustand unklar, Testnachricht. Nach jeder Messung geht eine Nachricht heraus, bei der letzten
zusätzlich eine für den Durchgang. **Trockenläufe senden nie.** Alarme der Probe-Anregung lösen nichts aus.

**Inhalt:** nur Messungsname, Ereignis (fester Kurztext), Uhrzeit (lokal) und Durchgangsname. Keine Pfade,
Messdaten, PSV-Fehlertexte oder Fehlerarten. Namen werden von Steuer- und Zeilenumbruchzeichen befreit
und auf 200 Zeichen gekürzt.

```python
with oeffne(messdaten=Path("D:/Messdaten"), konfig=Path("D:/Messrechner/konfig.json")) as s:
    s.benachrichtige_an("Daniel")  # nur Namen aus dem Adressbuch (sonst ValueError)
    ergebnisse = s.sende_testnachricht()  # wartet auf das Ergebnis je Empfänger
    s.benachrichtige_standard()  # wieder Daniel und Florian (Anfangswert jeder Sitzung)
    s.benachrichtige_aus()  # in dieser Sitzung keine Nachrichten
    for z in s.zustellungen():  # nur lesen
        print(z.empfaenger, z.status.value, z.detail)
```

Die Empfängerwahl gilt nur für die Sitzung und wird nicht gespeichert; es gibt keine freie
Adresseneingabe. Ist `email_kanal` `"aus"`, werfen alle diese Funktionen `ValueError`. Ein Beispielskript
steht in `tools/beispiele/skript_benachrichtigung.py`.

**Ergebnisse:** `uebergeben` heißt nur „an Outlook übergeben“, nicht „zugestellt“. `fehler`, `zeitlimit`
(Frist überschritten) und `verworfen` (Warteschlange voll, Kanal hängt, Sitzung beendet) sind Ergebnisse, nie
Ausnahmen; sie halten die Messung nie an und machen den Durchgang nie zum Fehler. Die Ergebnisse stehen als
Ereignis `benachrichtigung_zustellung` im Ereignisprotokoll des Durchgangs (solange er offen ist) und in
`s.zustellungen()`. Das Messprotokoll nennt nur Kanäle, Empfängernamen und den SHA-256 der Adressbuchdatei.

**Bekannte Einschränkungen:** (1) `GERAET_UNKLAR` während einer Probe-Anregung außerhalb eines Durchgangs löst
bewusst **keine** Nachricht aus (Nutzerentscheidung); nur innerhalb eines Durchgangs wird gemeldet.
(2) Zustellergebnisse nach Durchgangsende stehen nur als Sitzungsereignis und in `s.zustellungen()`, nicht im
Ereignisprotokoll.

**Sicherheit:** Der Versand läuft in eigenen Threads (je Kanal einer) mit Frist und darf den Geräte-Thread,
die Anregung und deren Sicherheitswege nie verzögern. Beim Beenden der Sitzung (`with`-Ende) wartet das
Skript höchstens `benachrichtigung_frist_s` auf ausstehende Nachrichten. Das „neue Outlook“ hat keine
COM-Schnittstelle; am Messrechner muss das klassische Outlook laufen. **Am Gerät unbestätigt** (Gerätetest C8).

## 12. Warnung bei mehreren PSV-Prozessen (R-002, Paket B3a)

Vor dem Start eines Durchgangs zählt die Software die laufenden Prozesse mit dem Bildnamen der PSV. Laufen
**mehr als einer**, warnt sie; die Prozess-IDs (PIDs) stehen im Messprotokoll. Es ist **nur eine Warnung**:
Der Start bleibt immer möglich. Die Zählung gilt nur für die echte PSV (`psv=True` bzw. `--psv`, Betriebsarten
über COM); im Simulator wird nichts geprüft und das Protokollfeld fehlt.

**Konfiguration (Schema bleibt 1):** `psv_prozessname` – Bildname des PSV-Prozesses, Standard `"PSV.exe"`
(so steht er in den Erkundungsberichten des Messrechners). Erlaubt ist nur ein einfacher Dateiname (kein
Pfad, keine Anführungszeichen). Weicht der Name am Messrechner ab, wird er in der Konfigurationsdatei
eingetragen; bei falschem Namen zählt die Software 0 Prozesse (siehe „Hinweis bei 0 Prozessen“). Der Wert steht auch unter `konfiguration.werte` jedes Messprotokolls.

**Erkennung:** Das Windows-Bordmittel `tasklist /FO CSV /NH` wird nur lesend, ohne Shell und mit absolutem Pfad
(`%SystemRoot%\System32\tasklist.exe`, Rückfall `C:\Windows`) aufgerufen (keine neue Abhängigkeit,
kein Zugriff auf die PSV). Ist die Liste nicht lesbar (kein Windows, `tasklist` fehlt,
Zeitgrenze 5 s überschritten, Ausgabe nicht auswertbar), erscheint der Hinweis „PSV-Prozessliste nicht lesbar
(Grund)“ statt einer Behauptung „0 Prozesse“; nichts stürzt ab, nichts wird blockiert.

**Ablauf je Zugang:**

- **Skript** (`starte_messung()`, `starte_trockenlauf()`, `messen()`, `trockenlauf()`): Die Abfrage ist synchron
  (je Prüfung höchstens 5 s, Zeitgrenze von `tasklist`). Das Skript prüft **zweimal**: einmal für die Zeile
  `Warnung (PSV-Prozesse): …` vor dem Start, danach erneut in `Sitzung.starte()`; im ungünstigen Fall dauert das
  2 × 5 s.
- **Oberfläche:** Die Prüfung läuft beim Klick auf „Start“ in einem Hintergrundprozess, das Fenster bleibt
  bedienbar (Statuszeile „Prüfe PSV-Prozesse …“, Start-Knopf gesperrt). Die Gesamtfrist beträgt 8 s
  (`PSV_PRUEFUNG_FRIST_S`); danach gilt die Liste als nicht lesbar, der Start bleibt möglich. Hier wird
  **eine** Prüfung je Start ausgeführt (nicht zwei wie im Skript): Das Ergebnis vom Klick geht in den Startdialog und in das
  Messprotokoll. Hat sich der Zustand (Betriebsart, Warteschlange, Verbindung, Startvorschau, Gerätestand)
  während der Prüfung geändert, erscheint statt des Startdialogs nur die Meldung „Der Zustand hat sich während
  der Prüfung geändert. Bitte den Start erneut auslösen.“; der Start wird nicht ausgeführt.

**Wo die Warnung erscheint:**

- Oberfläche: im Dialog „Durchgang starten: echte Messung“ (Zeile im Warnstil unter der Generatorwarnung) und im
  Trockenlauf-Dialog (Zusatztext); nach dem Start im Hinweisband (zusammen mit einer Abgleichwarnung) und im
  Ereignisprotokoll als „Warnung: …“.
- Skript: Zeile `Warnung (PSV-Prozesse): …` auf stderr **vor** dem Start (bei `starte_messung()`/
  `starte_trockenlauf()` bzw. `messen()`/`trockenlauf()`); das Skript läuft weiter. `Sitzung.zustandsbild().psv_prozess_warnung` und das
  Ereignis `psv_prozesse_warnung` tragen denselben Text.

Beispieltext: „Es laufen 2 PSV-Prozesse (PIDs 8932, 9992). Bei mehreren Prozessen ist nicht gesichert,
welcher die Messung ausführt. Der Start bleibt möglich.“

**Hinweis bei 0 Prozessen (Zusatz auf Wunsch des Nutzers, im Lastenheft R-002 nicht definiert):** Findet die
Software bei lesbarer Liste keinen Prozess mit dem konfigurierten Namen, erscheint ein milder Hinweis über
dieselben Kanäle: „Kein Prozess „PSV.exe“ gefunden. Prozessname in der Konfiguration (psv_prozessname)
prüfen. Der Start bleibt möglich.“ Er ist kein Fehler und blockiert nie; im Simulator erscheint er nicht.
Das Protokollfeld bleibt `lesbar: true`, `pids: []`.

**Messprotokoll:** optionales Feld `psv_prozesse` (`schema_version` bleibt 4; ältere Protokolle bleiben lesbar):
`{"prozessname": "PSV.exe", "pids": [8932, 9992], "lesbar": true, "grund": null}`. Es steht bei jedem Start
mit Prüfung, auch bei einem Prozess oder keinem (`pids` leer). Bei `lesbar: false` sind die `pids` leer und
**nicht** „keine Prozesse“. Es enthalten sind nur der konfigurierte Name und Zahlen, keine Pfade oder
Benutzernamen.

**Am Messrechner prüfen (nicht bestätigt, bis der Nutzer es am Gerät bestätigt hat):** (1) Ein PSV-Prozess
läuft: im Startdialog keine Prozesswarnung, im Protokoll genau eine PID. (2) Zweiten PSV-Prozess starten:
Warnung mit beiden PIDs vor dem Start, beide PIDs im Protokoll, Start weiterhin möglich. (3) Die PIDs mit dem
Task-Manager (Details, Spalte PID) vergleichen. (4) Stimmt der Bildname nicht (z. B. nicht `PSV.exe`),
`psv_prozessname` anpassen.

## 13. Echte Messung aus dem Skript ohne Person (R-081, Paket A5-2, ADR-042 bis ADR-044)

**Am Gerät nicht bestätigt.** Alles hier ist gegen den Simulator getestet; die Windows-Zweige
(Betriebssperre, COM, Wechsel TROCKENLAUF nach MESSEN an der echten PSV) laufen erst im Test am
Messrechner (Prüfanleitung `pruefanleitung_skript_messen.md`, Ergebnis über `/laborbuch`).

```python
from ldv_automation.skript import oeffne, SkriptFreigabe, Politik, FehlerPolitik
from ldv_automation.sitzung import Betriebsart

# MESSEN darf direkt die Startbetriebsart sein (nur psv=True, SPERR-UMB-1); gemessen wird trotzdem nur mit freigabe=
with oeffne(messdaten=Path("D:/Messdaten"), psv=True, betriebsart=Betriebsart.MESSEN) as s:
    s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)  # Zeitlimit ist Pflicht
    # ein Trockenlauf vorher ist möglich (s.trockenlauf()), aber keine Pflicht mehr
    bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft"))
```

**Freigabe.** `SkriptFreigabe(aufbau_geprueft=True, bemerkung=None)` ist die ausdrückliche Erklärung
des Skripts, dass der Aufbau (Prüfling, Lagerung, Anregung, Laser) geprüft ist; die Verantwortung
trägt, wer das Skript schreibt und startet (N6). Es gibt keinen Konfigurationsschalter und keine
Eingabe an der Konsole. `aufbau_geprueft` hat keinen Standardwert und nur `True` ist gültig;
`bemerkung` (höchstens 500 Zeichen) steht im Protokoll, keine Geheimnisse hineinschreiben. Die
Freigabe gilt für **einen** Durchgang und erlischt bei Durchgangsende, beim Laden oder Zurücksetzen
der Warteschlange und bei jeder Änderung der **ersten** Messung. Jeder Aufruf von `messen`
braucht eine neue.

**Ablauf von `messen(freigabe=...)`** (Hülle, Sitzung und Steuerung prüfen unabhängig; die Steuerung
im Geräte-Thread ein zweites Mal, kurz vor dem Start):

1. Ohne Freigabe: `MessenGesperrt`, nichts geschieht (keine Betriebsart, kein Gerätewechsel).
2. Jede wartende Messung braucht `zeitlimit_s` (das Standard-Zeitlimit zählt hier nicht); sonst
   `MessenGesperrt`. Die Steuerung prüft das je Messung noch einmal (auch für nachträglich geänderte
   Einträge) und verweigert den Scan (`verweigert`, Abbruch).
3. Betriebsart: Wechsel TROCKENLAUF nach MESSEN unter der gehaltenen Betriebssperre (erneutes
   Verbinden), nur mit gültiger Freigabe. Startet das Skript **direkt** in MESSEN
   (`oeffne(psv=True, betriebsart=MESSEN)`), findet kein Wechsel statt: die Sitzung ist von Anfang
   an in MESSEN und an den Skriptbetrieb gebunden (nur dort wirkt `messen_start`). Die
   Freischaltbedingungen (Schritt 4) werden dann **nur beim Start** des Durchgangs geprüft, nicht
   vorab beim Öffnen; nach dem Verbinden gibt es keine eigene Prüfung des Gerätezustands. Eine
   Bedingung fehlt: `FreigabeAbgelehnt` mit jeder einzeln im Text, die Freigabe wird entzogen
   (bleibt nie liegen).
4. Freischaltbedingungen (zehn, SPERR-UMB-1 und A5-3): Freigabe vorhanden, erste Messung unverändert,
   Verbindung, Gerät gestoppt, `SuppressMessagesForAutomation`, Messdaten-Ordner geeignet und
   beschreibbar (dieselben Regeln wie in der Sitzung), Betriebssperre gehalten, keine Probe, kein
   Durchgang, und jede wartende Messung mit Anregung ist durch die Freigabe gedeckt
   (`anregung_gedeckt`).
   Der Git-Stand (`git_hash`, `git_dirty`, auch unbekannt) und ein Trockenlauf der ersten Messung
   sind **keine** Bedingungen mehr; der Git-Stand steht als Hinweis im Messprotokoll
   (`git_dirty`, `einschraenkungen`).
5. Vor **jedem** Scan ohne erklärte Anregung liest die Steuerung den Generatorstand: Nur „aus“
   erlaubt den Scan (ADR-044, gelesen nach dem Sichern der Einstellungen, direkt vor `ScanEx`; `ScanEx` startet einen in der `.set` aktiven Generator selbst). Aktiv,
   `GeneratorsOn`, mehr als ein Generator oder nicht lesbar: `verweigert`, Abbruch. Messungen mit
   Anregung gehen den Weg im Abschnitt „Anregung im Messweg“. `generator_amplitude_max_v` hat in
   keiner Konfiguration einen Wert.

### Anregung im Messweg (A5-3, ADR-051)

**Am Gerät nicht bestätigt.** Nur gegen Simulator und COM-Fake geprüft. Das Modell, dass `ScanEx`
einen mit `Generator.Active = True` aktiven Generator selbst startet und am Scanende abschaltet
([HB] 8-3), ist eine Annahme.

```python
freigabe = SkriptFreigabe(
    aufbau_geprueft=True,
    anregung_erlaubt=True,  # ausdrückliche Erklärung, kein Standard
    anregung_amplitude_max_v=2.0,  # Pflichtgrenze in V, kein Standard, höchstens 10 V
)
s.messung(
    "Platte_Mitte",
    "D:/psv/platte.set",
    zeitlimit_s=300.0,
    parameter={"generator.amplitude_v": 1.0, "generator.offset_v": 0.0},
)
bericht = s.messen(freigabe=freigabe)
```

* **Werte** stehen je Messung in `parameter`: `generator.amplitude_v` (V, größer 0, höchstens 10) und
  `generator.offset_v` (V, ausdrücklich, auch 0.0) sind Pflicht; `generator.signalform` und
  `generator.einschwingzeit_s` sind optional. Andere `generator.*`-Schlüssel gibt es im Messweg nicht.
  Den Frequenzbereich legt `setze_einstellungen` (`fft.*`) fest, nicht die Messung.
* **Grenze:** Amplitude plus Betrag des Offsets höchstens `anregung_amplitude_max_v`, auch am
  zurückgelesenen Wert. Feste Obergrenze **10 V** (`AMPLITUDE_OBERGRENZE_V`), nicht änderbar; ein
  Wert darüber (auch in `generator_amplitude_max_v` der Konfiguration) ist ein Fehler. Ist die
  Konfigurationsgrenze gesetzt, gilt das Minimum. Die Grenze hat nirgends einen Standardwert.
* **Ablauf je Messung mit Anregung:** `Settings.Load` und übrige Parameter zuerst, danach Fenster
  öffnen, Generator lesen (genau ein Generator, `GeneratorsOn` als aus gelesen), `Active = True` samt
  Amplitude und Offset schreiben, zurücklesen, Einstellungen sichern (`Settings.Save`), noch einmal
  frisch zurücklesen, `ScanEx`. Die Software ruft nie
  `GeneratorsOn = True`, nie `Start(Continuous)`, nie Laser oder Messpunkt.
* **Nachlauf auf jedem Ausgang** (Fehler, Abbruch, Zeitlimit, Strg+C, Ausnahme): `Stop`, Generator
  als aus bestätigen (nötigenfalls abschalten), Gerät als gestoppt bestätigen, Fenster schließen. Kann
  das nicht bestätigt werden (oder hängt das Gerät): `GERAET_UNKLAR` und Alarmmeldung; PSV am Gerät
  prüfen.
* **Zu langsam oder hängend:** Kehrt ein Geräteaufruf zurück, aber erst nach der Aufrufgrenze (60 s,
  bei `ScanEx` das Zeitlimit der Messung), läuft der Nachlauf genau einmal (`Stop`, Generator aus).
  Danach gilt das Gerät trotzdem als verloren: `GERAET_UNKLAR` und Alarm, auch wenn „aus“ gelesen
  wurde. Kehrt der Aufruf nicht zurück, wird das Gerät nicht mehr angesprochen. Überschreitet ein
  Aufruf im Nachlauf die Grenze, startet keine weitere Messung.
* **Fehler von `ScanEx`:** Der Scan kann trotzdem laufen; deshalb wird `Stop` auch bei Messungen ohne
  Anregung gesendet und auf „gestoppt“ gewartet, bevor der Fehler gemeldet wird. Bleibt dabei
  ungeklärt, ob der Scan angelaufen ist (Abschnitt 7, `scan_anlauf_frist_s`), oder wird „gestoppt“
  nicht bestätigt: `GERAET_UNKLAR`.
* **Trennen und Gerätetausch** werden während einer laufenden Messung verworfen (Zustandsprüfung vor
  dem Nachlauf); Scan und Anregungsfenster bleiben unberührt. Strg+C im synchronen Modus mit nicht
  als aus bestätigtem Generator endet wie im Thread-Betrieb in `GERAET_UNKLAR`, auch wenn das Strg+C
  erst im bereits laufenden Nachlauf eintrifft; das Messprotokoll steht dann auf `fehler`. Wurde das
  „aus“ trotz Unterbrechung bestätigt, ist es kein `GERAET_UNKLAR`.
* **`GeneratorsOn = None` (nicht gelesen)** ist ohne Anregung unbedenklich, weil die Software den
  Generator nie einschaltet und die Messung nicht auf ihm beruht. Im Anregungspfad verlangt die
  Software dagegen ein tatsächlich gelesenes „aus“; `None` gilt dort als nicht bestätigt
  (fail-closed). Der Unterschied ist Absicht.
* **`Generator.Active` bleibt nach der Messung `True`.** Eine spätere Messung **ohne** Anregung und
  **ohne** `.set` wird von der Generatorprüfung verweigert (fail-closed); eine `.set` setzt die
  Generatorwerte beim Laden zurück.
* Die Einschwingzeit zählt zum Zeitlimit der Messung. Der Trockenlauf prüft nur die Eingaben und
  greift nie auf den Generator zu. Ohne Freigabe (Oberfläche, Probelauf im Simulator) ist jede
  Messung mit `generator.*` eine Vorprüfungsablehnung.
* **Protokoll:** optionales Feld `messanregung` (Soll, Ist vor dem Scan, Grenzen, Hinweise,
  Nachlauf); `skript_freigabe` nennt zusätzlich `anregung_erlaubt` und `anregung_amplitude_max_v`.
  Verstärker und Abschlussimpedanz sind per COM nicht lesbar; die Spannung am Prüfling kann
  abweichen.

### Anregung bei Messungen über die Oberfläche

**Am Gerät nicht bestätigt.** In der Betriebsart Messen gelten dieselben Grenzen und derselbe Nachlauf
wie im Skript. Der Unterschied: Die Anregung steht in der `.set`; die Software schreibt sie nicht,
sondern liest sie nur.

* **Startdialog:** Ist der Generator mindestens einer Messung aktiv oder unbekannt, erscheint das leere
  Feld „Amplitudengrenze (V)“ (größer 0, höchstens 10 V, nie vorbelegt). Bekannt ist der Zustand, wenn
  die `.set` in dieser Sitzung schon geladen wurde, z. B. im Trockenlauf; dann nennt der Dialog
  Amplitude und Offset. Bei aktivem Generator ist das Feld Pflicht, und eine Grenze unter Amplitude
  plus Betrag des Offsets sperrt den Start. Bei unbekanntem Zustand heißt leer: keine Anregung
  vorgesehen. `generator_amplitude_max_v` der Konfiguration senkt die Grenze nur.
* **Vor jedem Scan**, auch nach Wiederholen und nach einem Pausenpunkt, liest die Software den
  Generator zurück. Sie scannt nicht (Ergebnis `verweigert`; `abweichung`, wenn die letzte Lesung
  unmittelbar vor `ScanEx` von der ersten abweicht), wenn Amplitude plus Betrag des Offsets über der
  Grenze liegt, ein Wert nicht lesbar ist oder der Generator ohne eingetragene Grenze aktiv ist. „Bei
  Fehler überspringen“ gilt dafür nicht: Der Durchgang hält an. Die Meldung nennt die Ursache und die
  Abhilfe; „Wiederholen“ hilft erst, wenn die Einstellung geändert und in der `.set` gespeichert ist.
  Die gelesenen Rohwerte stehen im Ereignisprotokoll (`generator_rohwerte`).
* **Signalausgabe schon ein:** Ist der Generator aktiv und `GeneratorsOn` vor dem Scan schon ein (oder
  nicht lesbar), wird der Scan verweigert **und** der Nachlauf schaltet die Ausgabe ab, auch wenn
  jemand sie am Gerät eingeschaltet hat; ebenso im Skript mit erklärter Anregung. Die Probe-Anregung
  startet in diesem Fall nur nicht und schaltet eine fremde Ausgabe nicht ab.
* **Danach** (Scanende, Abbruch, Zeitlimit, Fehler, auch nach einer Verweigerung wegen der Grenze)
  läuft der Nachlauf wie im Skript: `Stop`, Generator als aus lesen, nötigenfalls abschalten, sonst
  `GERAET_UNKLAR` und Alarm.
* **Protokoll:** `messanregung` mit `werte_aus = "set"`; das Ereignis `durchgang_start` nennt die
  eingetragene Grenze als `amplitudengrenze_v`.
* Ohne aktiven Generator, im Trockenlauf, im Simulator und in Nur lesen ändert sich nichts. Kann die
  Software den Generatorzustand gar nicht lesen (auch wenn PSV keinen Generator meldet), scannt sie
  nicht.

**Politik (ADR-043).** Ohne `politik` gilt `STANDARD_POLITIK_MESSEN`: bei einem Fehler abbrechen,
nie mit belegtem Gerät stehen bleiben; Pausenpunkt `ANHALTEN` (`EntscheidungNoetig`; das Skript
wählt selbst `bestaetige()`/`brich_ab()` oder setzt `PausenPolitik.BESTAETIGEN`; verlässt das
Skript das `with`, wird der Durchgang abgebrochen). `FehlerPolitik.WIEDERHOLEN` ist wählbar, aber
höchstens zweimal **je Messung** und nur bei `geraet`, `zeitlimit` und `keine_datei`; die
Sicherheitsarten (`geraet_unklar`, `geraet_nicht_bereit`, `verweigert`, `abweichung`, `abgleich`)
werden nie wiederholt: bei `WIEDERHOLEN` und `ABBRECHEN` bricht der Durchgang ab. Bei
`UEBERSPRINGEN` und `ANHALTEN` wartet der Durchgang dagegen auf eine Entscheidung
(`EntscheidungNoetig`, `WARTET_AUF_ENTSCHEIDUNG`); das Gerät bleibt bis dahin belegt, also bis das
Skript `wiederhole()`, `ueberspringe()` oder `brich_ab()` wählt oder das `with` verlässt. Nach der Obergrenze: Abbruch, `DurchgangFehlgeschlagen`, Benachrichtigung (A6),
dann Aufräumen wie sonst (Abbrechen, Messfreigabe entziehen, trennen; bei `geraet_unklar` bleibt die
Sperre verwaist). Die Wiederholungszählung hängt an der Messung; wer eine Messung entfernt und neu
anlegt, beginnt bei null (absichtliches Umgehen, Versehensschutz endet hier).

**Verworfener Start.** Die Sitzung prüft sofort, die Steuerung im Geräte-Thread noch einmal. Lehnt
der Geräte-Thread den Start ab (z. B. weil sich Messdaten-Ordner oder die erste Messung
inzwischen geändert haben), ist die Freigabe **trotzdem verbraucht**. Das Skript erfährt es auf zwei
Wegen: `warte` wirft `SkriptFehler("Start verworfen: ...")` mit dem Zusatz „Die Skript-Freigabe ist
verbraucht“, und das Ereignis `befehl_verworfen` (Text mit Grund) erscheint in `bei_ereignis`.
Danach Ursache beheben und `messen(freigabe=...)` mit neuer Freigabe erneut aufrufen; die
Betriebsart bleibt MESSEN, jeder weitere Start braucht ohnehin eine neue Freigabe.

**Protokoll.** Optionales Feld `skript_freigabe` in jedem Messprotokoll und im Ereignis
`durchgang_start` (`schema_version` bleibt 4): `aufbau_geprueft`, `bemerkung`, `messreihe_sha256`,
`erste_messung_id`, `erteilt`, `git_hash`, `git_dirty`, `trockenlauf_durchgang_id`,
`wiederholungen_max_je_messung`, `durchgang_start`, `anregung_erlaubt`, `anregung_amplitude_max_v`;
dazu `quelle: "skript"` und `skript`. `messreihe_sha256` ist eine Kennung der Messreihe **beim
Erteilen**: SHA-256 über die interne Textdarstellung der Definitionen aller Einträge samt IDs, kein
Hash einer Datei und deshalb nicht mit `sha256sum` nachrechenbar. Die Freigabe ist nur an die erste
Messung gebunden; spätere Änderungen an anderen Einträgen lassen sie gültig und ändern den Wert nicht.

**Probelauf im Simulator.** Mit `freigabe=...` gilt `STANDARD_POLITIK_MESSEN` auch gegen den Simulator;
die Zeitlimit-Pflicht wird nur beim Start geprüft. Der Probelauf prüft weder die Generator-Prüfung
der Steuerung noch nachträgliche Änderungen (beides greift nur mit `skript_freigabe` am echten Gerät).
Die Freigabe selbst wird dort nicht gebraucht und nicht verbraucht (kein
Feld `skript_freigabe`); so lässt sich dasselbe Skript vorher durchspielen.

**Grenzen.** Die Freigabe schützt vor Versehen, nicht vor Absicht (SK-3, B5): `Sitzung.starte` mit
eigener Freigabe oder geänderter Quelltext umgehen sie. Ohne Trockenlauf greifen nur die Prüfungen je
Messung (N6, SPERR-UMB-1). Ein unbekannter oder lokal geänderter Git-Stand blockiert nichts; er steht nur
als Hinweis im Messprotokoll. Ein Start in MESSEN (`oeffne(..., psv=True, betriebsart=MESSEN)`)
ersetzt die Freigabe nicht: ohne `freigabe=` bleibt `MessenGesperrt`.

## 14. Jupyter-Bericht einer Messung (R-074)

Aus einer Messdatei `.svd` entsteht ein Notebook `<Name>_bericht.ipynb` mit Einstellungen,
Annahmen, Spektren, Übertragungsfunktion, Spitzen mit ζ und den Grenzen des Verfahrens,
Schwingformen, Qualitätsmaßen (Abschnitt 15) und Prüfungen. Ausgaben und Bilder sind eingebettet.
Die Messdatei wird nur gelesen, ein vorhandener Bericht nie überschrieben (sonst `_2`, `_3` …).
Dauer für die Beispieldatei (135 Punkte, 1600 Linien): 10 bis 20 s, etwa 700 MiB Arbeitsspeicher.

**Aus dem Skript**, nach dem `with`-Block, also ohne Verbindung zum Gerät:

```python
from ldv_automation.bericht import erzeuge_bericht, erzeuge_berichte

with oeffne(messdaten=Path("D:/Messdaten")) as s:
    ...
    ergebnis = s.messen("Platte")
for e in erzeuge_berichte(ergebnis.ordner):  # je .svd ein Bericht, ohne Unterordner
    print(e.bericht or f"Fehler bei {e.messdatei.name}: {e.fehler}")
```

Eine gescheiterte Datei hält die anderen nicht auf (`fehler` nennt den Grund). Einzeln:
`erzeuge_bericht("D:/Messdaten/platte.svd", formen_max=6)`. Die Dateien des Simulators sind
keine echten `.svd` und ergeben deshalb einen Fehler statt eines Berichts.

**Aus der Konsole** (Rückgabewert 0 = alles geschrieben, 1 = mindestens ein Fehler, 2 = Aufruf falsch):

```
python -m ldv_automation bericht D:\Messdaten\platte.svd [--ziel D:\Berichte\platte.ipynb] [--formen 6]
python -m ldv_automation bericht D:\Messdaten\2026-10-12_Platte
```

**Aus der Oberfläche:** Reiter „Auswerten“, Knopf „Bericht …“ (Strg+B) für die angezeigte Messung.
Der Bericht entsteht in einem eigenen Prozess, die Oberfläche bleibt bedienbar.

**Am Messrechner** ist kein Jupyter nötig: Das Paket führt die Zellen beim Erzeugen selbst aus und
schreibt die Datei. Ansehen lässt sie sich dort nur mit einem Programm, das `.ipynb` anzeigt.

**Auf einem zweiten Rechner:**

* *Nur ansehen:* `.ipynb` mit Jupyter, VS Code oder PyCharm öffnen. Weder `ldv_automation` noch die
  Messdatei sind nötig, alle Ergebnisse stehen in der Datei.
* *Neu ausführen oder ändern:* `ldv_automation` in derselben Version (steht im Kopf des Berichts)
  und `ipykernel` in dieselbe Umgebung installieren, die `.svd` neben das Notebook legen und in
  diesem Ordner „Alle Zellen ausführen“. Gesucht wird erst am ursprünglichen Ort, dann
  neben dem Notebook; die SHA-256 muss stimmen, eine andere oder veränderte Datei wird abgewiesen.

Der Bericht enthält den Pfad der Messdatei. Vor einer Weitergabe außerhalb des Instituts prüfen, ob
Ordner- oder Benutzernamen darin stehen dürfen.

## 15. Qualitäts- und Konsistenzmaße (R-079)

Reine Ausgaben zur Beurteilung durch Fachleute, keine Bewertung und kein Grenzwert:

```python
from ldv_automation.auswertung import werte_aus
from ldv_automation.auswertung.laden import lade_svd
from ldv_automation.auswertung.qualitaet import werte_qualitaet_aus

geladen = lade_svd("D:/Messdaten/platte.svd")
auswertung = werte_aus(geladen.messdaten, annahmen=geladen.annahmen)
q = werte_qualitaet_aus(auswertung, ("Vib Z", "Ref1"))
```

| Feld | Inhalt | Oberfläche |
|---|---|---|
| `kohaerenz`, `kohaerenz_3d` | γ² bzw. kohärenter Leistungsanteil je Punkt an einer Linie | Ansicht 4, Größe „Kohärenz γ²“ |
| `antriebspunkt` | Vorzeichenanteil von Re{Y}, Streuung der Antriebspunkt-FRF über den Scan | Prüfdialog, Zeilen „Wert“ |
| `auto_mac` | AutoMAC der höchsten Spitzen | nur Skript und Bericht |
| `formen` | Phasenkollinearität C und δ je Spitze | nur Skript und Bericht |

Die Bilder zeichnen `zeichne_kohaerenzkarte` und `zeichne_auto_mac` aus
`ldv_automation.darstellung.qualitaet`.
