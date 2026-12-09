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
unbemerkt im Simulator ohne Betriebssperre startet. Ohne `psv` ist der Standard `SIMULATOR`. `konfig` ist die JSON-Konfiguration des Messrechners.
`an(sitzung, ...)` hüllt eine vorhandene `Sitzung` ein und ist (vor allem mit `simulator=True`)
eine **reine Testhilfe**, nicht der normale Einstieg; Skripte benutzen `oeffne(...)`. Auf die
umhüllte Sitzung (`s.sitzung`) greift ein Skript **nicht** zu (siehe Abschnitt 8). Beim Betreten laufen Geräte- und
Wächter-Thread im Hintergrund, das Skript im Hauptthread; `synchron=True` arbeitet ohne Threads
mit simulierter Zeit (Tests).

## 2. Warteschlange und änderbare Parameter

| Aufruf | Wirkung |
|---|---|
| `messung(name, einstellungsdatei=None, *, parameter, zeitlimit_s, notiz, position)` | legt eine Messung an, gibt einen Verweis (`MessungRef`) zurück |
| `pausenpunkt(text, *, position)` | legt einen Pausenpunkt an |
| `setze_parameter(ziel, **werte)` | ändert Parameter, führt mit vorhandenen zusammen |
| `entferne_parameter(ziel, *schluessel)`, `setze_zeitlimit(ziel, s)` | nimmt Parameter weg, setzt das Zeitlimit |
| `entferne(ziel)`, `verschiebe(ziel, position)`, `eintraege()` | Struktur ändern, ansehen |
| `speichere(pfad)`, `lade(pfad)`, `zuruecksetzen()` | Datei-Übergabe, erneut ausführen |

`ziel` ist der Verweis, die UUID oder der **eindeutige** Name einer Messung (mehrdeutig:
`SkriptFehler`, unbekannt: `KeyError`). Nur wartende Einträge sind änderbar. Änderbare Parameter
(Katalog, `s.parameter`; Schlüssel mit `__` statt `.` als Schlüsselwort oder per `**{...}`):

| Schlüssel | Typ | Bereich |
|---|---|---|
| `fft.bandbreite_hz` | float | > 0 Hz, **nur eine von PSV gemeldete Stufe** (sonst lehnt der Start ab) |
| `fft.linien` | int | ≥ 1 |
| `mittelung.anzahl` | int | 3 … 10000 |
| `mittelung.typ` | Text | `Off`, `Magnitude`, `Complex`, `Time`, `Peakhold` |

Ungültige Werte werfen `ValueError` mit Schlüssel und Bereich. Das Speichern ergibt eine
`.warteschlange.json`, die die Oberfläche mit „Laden …“ öffnet (Variante „Datei-Übergabe“).

## 3. Durchgänge, Rückrufe, Bericht

`starte_trockenlauf(name=None, *, politik)` und `starte_messung(...)` starten **nicht blockierend**
und geben einen `Durchgang` zurück; `trockenlauf(...)` und `messen(...)` starten und warten. Der
Trockenlauf wechselt selbst in die Betriebsart TROCKENLAUF, das Messen in SIMULATOR (Trockenlauf
und Messung nacheinander: dazwischen `s.zuruecksetzen()`). Ohne **wartende Messung** gibt es keinen
Durchgang: Der Start wirft `ValueError("Start nicht möglich: keine wartende Messung")`, wie in der
Oberfläche (leere Warteschlange, nur Pausenpunkte oder bereits abgearbeitete Einträge).

`Durchgang.warte(*, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` pollt etwa
alle 0,05 s, leert die Ereignisse und liefert einen `DurchgangBericht`: `ergebnis`, `ordner`,
`zusammenfassung`, `messprotokolle`, `messdateien`, `bild`, `vollstaendig` (nur wenn
mindestens eine Messung fertig wurde und nichts fehlschlug oder übersprungen wurde); `lese_messprotokolle()` liest die JSON-Protokolle. Zustand:
`zustand`, `bild`, `offener_fehler`, `offener_pausenpunkt`.

## 4. Politik und Live-Eingriffe

Die Steuerung hält bei jedem Fehler und Pausenpunkt an; die Hülle antwortet wie eine Person.
`Politik(fehler, max_wiederholungen, pausenpunkt)`:

* Fehler: `ANHALTEN` (Standard, wirft `EntscheidungNoetig`, der Durchgang bleibt stehen),
  `ABBRECHEN`, `UEBERSPRINGEN`, `WIEDERHOLEN`. Wiederholen **nur mit Obergrenze**
  `max_wiederholungen ≥ 1` je Messung, danach Abbruch.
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
prüfen); `SkriptTimeout` (der Durchgang läuft weiter); `MessenGesperrt`; `GeraetBelegt` (Sperre belegt: beim Betreten des `with` und beim Wechsel in eine PSV-Betriebsart).
Fehler der Sitzung und der Domäne (`ValueError`, `KeyError`, `IndexError`, `FileExistsError`) werden
unverändert durchgereicht; es gelten alle Prüfungen von `Sitzung.starte`.

## 6. Kennzeichnung im Protokoll

Messprotokoll `schema_version` **3** und Ereignis `durchgang_start` tragen `quelle`
(`"skript"` bzw. `"oberflaeche"`) und bei Skripten `skript = {pfad, sha256, grund}` (aus
`__main__.__file__` bzw. `sys.argv[0]`; ist beides nicht ermittelbar, stehen `null` und der Grund
darin). Protokolle mit `schema_version` 2 bleiben lesbar (`lese_messprotokoll`). Sonst entsprechen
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
gezielt aufgehoben wird, nachdem die PSV geprüft ist:

```
python -m ldv_automation sperre              # Zustand anzeigen
python -m ldv_automation sperre --aufheben   # nur eine verwaiste Sperre; nie eine lebende
```

## 8. Grenzen

* **Messen gegen die echte PSV ist gesperrt** (`MessenGesperrt("R-081/O13: nicht freigegeben")`,
  nichts wird gestartet); der Simulator ist erlaubt. Freigabekonzept offen (R-081, O13).
* **`s.sitzung` ist kein unterstützter Zugriff.** Wer darauf zugreift, umgeht `MessenGesperrt`, die
  Prüfungen der Hülle und die Kennzeichnung `quelle`/`skript` im Protokoll. Messen gegen die echte
  PSV ist aus Skripten **nicht freigegeben**.
* PSV-Einstellungen nur über `setze_einstellungen` (Abschnitt 9), kein Skriptstart aus der Oberfläche, kein Jupyter-Bericht.
* Am Messrechner arbeitet ein Windows-Konto (die Sperre liegt im Benutzerordner). Die Sperre schützt
  vor Versehen, nicht vor absichtlichem Umgehen. Gegen echte Hardware ist das Skript noch nicht
  geprüft (nur Simulator).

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
  optionale Feld `einstellungen` (Schema bleibt 3). `angewendet` gilt nur für die Messung direkt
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
* **Protokoll** (Schema bleibt 3): `einstellungsdatei` = `{"pfad": null, "sha256": null,
  "quelle": "neu"}` (mit `.set`: `quelle` = `"set"`); den vollständigen Ist-Stand enthält
  `einstellungen_ist`. Messpunkte und Abgleich kommen aus dem PSV-Stand, nicht aus einer `.set`.
  Das Protokollfeld `einstellungen.hinweis` nennt das und steht bei jeder Messung ohne `.set`
  im Protokoll, auch wenn `setze_einstellungen` nie lief (`angewendet` ist dann `null`). Zuvor
  gesetzte Werte bleiben in PSV stehen und gelten für alle folgenden Messungen ohne `.set`
  (anders als bei einer `.set`).
* Im Dialog „Durchgang starten“ sind Messpunkte und Generator solcher Messungen vorab unbekannt.
* Eine gespeicherte Warteschlange darf `"einstellungsdatei": null` enthalten.

