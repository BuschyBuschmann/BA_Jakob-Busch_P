<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
---
title: 'Skriptanbindung am Messrechner: Funktionen und Wirkung in der PSV'
---

# Wozu und Grenzen

Ein Python-Skript legt eine Warteschlange an, ändert Werte einzelner Messungen und startet einen Trockenlauf. Dahinter arbeitet dieselbe Ablaufsteuerung wie in der Oberfläche. Gegen die PSV laufen Nur lesen und Trockenlauf. Echt messen darf das Skript noch nicht, gegen den Simulator geht es. Direkte PSV-Einstellungen fehlen. Oberfläche und Skript sind nie gleichzeitig mit der PSV verbunden.

Voraussetzungen: PSV läuft im Erfassungsmodus (das Skript startet sie nicht), `SuppressMessagesForAutomation` ist in PSV aktiv (sonst sind Schreibzugriffe gesperrt), der Messdaten-Ordner existiert. Aufruf mit dem Python der Projektumgebung (`$PY` ist der Pfad zu dessen `python.exe`):

```
& $PY mein_skript.py
```

# Funktionen und Wirkung in der PSV

Quelle der PSV-Angaben: `skript.py`, `sitzung.py`, `ablauf/steuerung.py` und `geraet/com/adapter.py`. Das Skript ruft nie COM direkt auf, alles läuft über die Ablaufsteuerung. Betriebsarten gegen die PSV: Nur lesen (keine Schreibzugriffe), Trockenlauf (Einstellungen setzen, kein Scan), Messen (gesperrt).

## Sitzung

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `oeffne(*, messdaten, simulator=None, psv=False, betriebsart=None, konfig=None, synchron=False)` | baut die Sitzung für ein `with`; `messdaten` ist Pflicht, `psv=True` wählt die echte PSV; bei `psv=True` ist `betriebsart` Pflicht (ohne Angabe `ValueError`), ohne `psv` gilt `SIMULATOR` | nichts, noch keine Verbindung |
| `with ...` (Eintritt) | startet Hintergrund-Threads, verbindet in der Anfangsbetriebsart | mit `betriebsart=SIMULATOR` (Standard nur ohne `psv`) nichts, es verbindet der Simulator. Mit `Betriebsart.NUR_LESEN` oder `TROCKENLAUF` (Import: `from ldv_automation.sitzung import Betriebsart`): Sperre nehmen, Prozessprüfung auf PSV, COM-Objekt `AcquisitionInstance`, `GetApplication(False)`, dann nur lesen: Version, Modus, `SuppressMessagesForAutomation`, `Acquisition.State`, Hardware-Infos, `AvailableBandwidths` (Stufenliste). Keine Änderung. |
| `with ...` (Austritt) | bricht einen laufenden Durchgang ab, trennt, gibt die Sperre frei | gibt die COM-Verbindung frei, PSV bleibt offen, es wird nichts gestoppt. Gelingt das nicht, bleibt die Sperre verwaist (siehe Meldungen). |
| `s.parameter` | Katalog der änderbaren Parameter (siehe unten) | nichts |

## Warteschlange (nur im Programm)

Hier geht es nur um die Warteschlange im Skript. In PSV passiert **nichts**, auch keine Prüfung gegen die Bandbreitenstufen. Die Stufenprüfung folgt erst beim Start.

| Python-Aufruf | Was es tut |
|---|---|
| `s.messung(name, einstellungsdatei, *, parameter=None, zeitlimit_s=None, notiz="", position=None)` | legt eine Messung an, gibt einen Verweis zurück; `einstellungsdatei` ist die in PSV vorbereitete `.set` |
| `s.pausenpunkt(text, *, position=None)` | legt einen Pausenpunkt an |
| `s.setze_parameter(ziel, **werte)` | ändert Parameter einer wartenden Messung, übrige bleiben |
| `s.entferne_parameter(ziel, *schluessel)` | nimmt Parameter weg (dann gilt der Wert der `.set`) |
| `s.setze_zeitlimit(ziel, zeitlimit_s)` | Zeitlimit einer Messung in s |
| `s.entferne(ziel)`, `s.verschiebe(ziel, position)` | Eintrag entfernen bzw. verschieben |
| `s.eintraege()` | Warteschlange ansehen |
| `s.speichere(pfad)`, `s.lade(pfad)` | `.warteschlange.json` schreiben bzw. laden (die Oberfläche öffnet sie mit „Laden …“) |
| `s.zuruecksetzen()` | alle Einträge wieder auf wartend (z. B. zwischen Trockenlauf und Messung) |

`ziel` ist der Verweis, die UUID oder ein eindeutiger Name. Nur wartende Einträge sind änderbar.

## Durchgänge

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `s.starte_trockenlauf(name=None, *, politik=Politik())` | startet nicht blockierend, gibt einen `Durchgang` zurück | wechselt nötigenfalls in Trockenlauf: altes Gerät trennen, neu verbinden (Lesen wie beim Eintritt). Ohne wartende Messung `ValueError`, nichts am Gerät. Dann je Messung der Ablauf unten. |
| `s.trockenlauf(name=None, *, politik, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` | wie oben, wartet bis zum Ende, gibt `DurchgangBericht` zurück | wie oben, kein Scan |
| `s.starte_messung(...)`, `s.messen(...)` | Messung (Betriebsart Simulator) | gegen die PSV: `MessenGesperrt`, es wird nichts gestartet und die Betriebsart nicht gewechselt. Gegen den Simulator keine PSV-Wirkung. |

Ablauf je Messung im Trockenlauf (Steuerung, Adapter):

1. `Acquisition.State` lesen. Nur bei „gestoppt“ geht es weiter, eine fremde Messung wird nicht angefasst.
2. Die `.set` laden: `Settings.Load(pfad, lademaske)`. Das überschreibt die aktuellen Einstellungen in PSV.
3. Nur wenn die Messung Parameter hat: FFT-Werte über `FftAcqPropertiesValidator` setzen, in dieser Reihenfolge `Bandwidth` (nur eine Stufe aus `AvailableBandwidths`), `Lines`, bei gesetzter Bandbreite zusätzlich `StartFrequency = 0` und `EndFrequency = Bandbreite`, dann den Validator zurückschreiben. Mittelung direkt über `AverageProperties.Type` und `.Count`.
4. Die Parameter zurücklesen und mit dem Soll vergleichen, Von und Bis prüfen. Abweichung ist ein Fehler der Messung.
5. Einstellungsstand und Abgleich (`Infos.Alignments`) nur lesen und ins Protokoll schreiben.
6. Kein `ScanFileName`, kein `ScanEx`, kein `Stop`. Die Messung gilt als fertig. Eine Kopie der Einstellungen (`Settings.Save`) entsteht nur, wenn die Konfiguration `einstellungen_sichern` setzt; im Standard ist das aus.

In Nur lesen lehnt der Adapter `Settings.Load` und das Setzen von Parametern ab (Fehler „erlaubt keine Schreibzugriffe“). Ein Trockenlauf aus dem Skript wechselt deshalb selbst in Trockenlauf.

## Eingriffe am Durchgang

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `d.warte(*, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` | wartet, beantwortet Pausenpunkte und Fehler nach der Politik, gibt `DurchgangBericht` zurück | nichts selbst; es laufen die Messungen wie oben |
| `d.pausiere()`, `d.setze_fort()` | Pause nach der laufenden Messung, Fortsetzen | nichts |
| `d.bestaetige()` | Pausenpunkt bestätigen | nichts, danach folgt die nächste Messung |
| `d.wiederhole()`, `d.ueberspringe()` | Antwort auf einen Messfehler | Wiederholen: Ablauf der Messung beginnt neu (State, Load, Parameter). Überspringen: nichts. |
| `d.brich_ab()` | Durchgang abbrechen | `Stop` geht nur an einen eigenen Scan. Im Trockenlauf gibt es keinen, also nichts. |
| `d.zustand`, `d.bild`, `d.offener_fehler`, `d.offener_pausenpunkt` | Zustand abfragen | nichts |
| `Politik(fehler, max_wiederholungen, pausenpunkt)` | legt fest, wie `warte` ohne Person antwortet | nichts |
| `python -m ldv_automation sperre` | zeigt die Betriebssperre | nichts (liest die Sperrdatei im Benutzerordner) |
| `python -m ldv_automation sperre --aufheben` | hebt eine **verwaiste** Sperre auf, nie eine lebende | nichts, es gibt keinen COM-Zugriff. Vorher PSV prüfen. |

# Minimalbeispiel

```python
from pathlib import Path
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import oeffne, Politik, PausenPolitik

with oeffne(messdaten=Path("D:/Messdaten"), psv=True,
            betriebsart=Betriebsart.TROCKENLAUF) as s:
    m = s.messung("Platte_Mitte", "D:/psv/platte.set", parameter={"fft.linien": 800})
    s.pausenpunkt("Sensorkopf umsetzen")
    s.messung("Platte_Rand", "D:/psv/platte.set")
    s.setze_parameter(m, mittelung__anzahl=5)
    bericht = s.trockenlauf(
        politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN),
        timeout_s=600,
    )

print(bericht.ergebnis.value, bericht.vollstaendig)
print(bericht.zusammenfassung)
print(bericht.ordner)
```

Ein lauffähiges Beispiel gegen den Simulator liegt in `software/tools/beispiele/skript_trockenlauf.py`.

# Änderbare Parameter

Schlüssel mit Punkt schreibt man als Schlüsselwort mit `__` (`fft__linien=800`) oder als `**{"fft.linien": 800}`.

| Schlüssel | Typ, Einheit | Gültig |
|---|---|---|
| `fft.bandbreite_hz` | Zahl, Hz | > 0, nur eine von der PSV gemeldete Stufe; Von = 0 und Bis = Bandbreite werden mitgesetzt |
| `fft.linien` | ganze Zahl | ≥ 1 |
| `mittelung.anzahl` | ganze Zahl | 3 bis 10000 |
| `mittelung.typ` | Text | `Off`, `Magnitude`, `Complex`, `Time`, `Peakhold` |

Ungültige Werte werfen `ValueError` mit Schlüssel und Bereich.

# Fehler und Pausenpunkte

Bei jedem Fehler und Pausenpunkt hält der Durchgang an und wirft `EntscheidungNoetig`, solange keine Politik gesetzt ist. Die Politik ersetzt die Person:

| Option | Wirkung |
|---|---|
| `FehlerPolitik.ANHALTEN` (Standard) | `EntscheidungNoetig`, der Durchgang bleibt stehen |
| `FehlerPolitik.ABBRECHEN` | Durchgang abbrechen |
| `FehlerPolitik.UEBERSPRINGEN` | Messung auslassen, mit der nächsten weitermachen |
| `FehlerPolitik.WIEDERHOLEN` | höchstens `max_wiederholungen` je Messung (≥ 1, Pflicht), danach Abbruch |
| `PausenPolitik.ANHALTEN` (Standard) | `EntscheidungNoetig` am Pausenpunkt |
| `PausenPolitik.BESTAETIGEN` | das Skript bestätigt selbst und übernimmt die Verantwortung, z. B. für das Umsetzen des Sensors |

Pausenpunkt per ENTER bestätigen:

```python
d = s.starte_trockenlauf()
while True:
    try:
        bericht = d.warte(timeout_s=600)
        break
    except EntscheidungNoetig as e:
        input(f"{e.info.text}: ENTER zum Fortfahren ")
        d.bestaetige()
```

`EntscheidungNoetig` kommt wie `oeffne` aus `ldv_automation.skript`. Strg+C in `warte` bricht den Durchgang ab.

Rückrufe: `warte(bei_pausenpunkt=..., bei_fehler=...)` ruft sie vor der Politik auf. Antwortet ein Rückruf selbst (`d.bestaetige()`, `d.wiederhole()`, `d.ueberspringe()`, `d.brich_ab()`), gilt das als Antwort: kein `EntscheidungNoetig`, keine zweite Antwort durch die Politik. Antwortet er nicht, gilt die Politik. Ein Rückruf läuft je Wartezustand höchstens einmal, auch über mehrere `warte`-Aufrufe. Antworten außerhalb von `warte` zählen ebenfalls.

# Häufige Meldungen

| Meldung | Bedeutung | Abhilfe |
|---|---|---|
| `Gesperrt: Die Oberfläche ist verbunden – …` (`GeraetBelegt`) | Oberfläche hält die PSV | In der Oberfläche trennen, Skript neu starten |
| `Gesperrt: Skript läuft – …` | ein anderes Skript hält die PSV | Es beenden; die Sperre endet mit ihm |
| `Gesperrt: verwaiste Sperre – …` | Prozess ohne Freigabe beendet (Absturz) | PSV auf bekannten Zustand prüfen, dann `python -m ldv_automation sperre --aufheben` |
| `… Bandbreite … Hz ist keine PSV-Stufe (Stufen: …)` (`ValueError`, „Start nicht möglich“) | Wert ist keine Stufe der PSV | Wert aus der genannten Liste wählen |
| `R-081/O13: nicht freigegeben` (`MessenGesperrt`) | echte Messung aus dem Skript gesperrt | `trockenlauf` verwenden |
| `Entscheidung nötig (Fehler): …` oder `(Pausenpunkt)` (`EntscheidungNoetig`) | Politik ANHALTEN, Durchgang steht | Politik setzen oder über `e.durchgang` entscheiden |
| `Durchgang nicht vollständig (Ergebnis: …)` (`DurchgangFehlgeschlagen`) | Abbruch oder Fehler, kein stiller Erfolg | `e.bericht` und Protokolle ansehen |
| `GeraetUnklar` | Gerätezustand unklar | PSV am Gerät prüfen, vorher kein weiterer Zugriff |
| `Start nicht möglich: keine wartende Messung` | Warteschlange leer, nur Pausenpunkte oder alles abgearbeitet | Messung anlegen oder `s.zuruecksetzen()` |
| `Messdaten-Ordner ungeeignet: Ordner existiert nicht` | Ordner fehlt | Ordner anlegen |

Nach Ende des Skripts verbindet sich die Oberfläche nicht von selbst. Dort „Verbinden“ drücken.

# Protokoll

Der Durchgangsordner (`bericht.ordner`, unter dem Messdaten-Ordner) enthält je Messung eine `*.protokoll.json`. Ein Skriptlauf trägt dort `quelle: "skript"` und unter `skript` Pfad und `sha256` der Skriptdatei; bei der Oberfläche steht `quelle: "oberflaeche"`. Dieselben Angaben stehen im Ereignis `durchgang_start`.
