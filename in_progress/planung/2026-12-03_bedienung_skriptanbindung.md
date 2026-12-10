<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
---
title: 'Skriptanbindung am Messrechner: Funktionen und Wirkung in der PSV'
---

**Stand:** 10. Dezember 2026. Gegenüber der Fassung vom 3. Dezember 2026 sind die Abschnitte „Stand je Funktion“, „PSV-Einstellungen setzen und lesen“, „Probe-Anregung“ und „Geplant“ neu. In den übrigen Abschnitten sind einzelne Stellen angepasst. Die neuen Funktionen zu Einstellungen und Anregung sind nur gegen den Simulator oder eine Attrappe der PSV-Schnittstelle getestet. Am Gerät ist davon noch nichts bestätigt.

# Wozu und Grenzen

Ein Python-Skript legt eine Warteschlange an, ändert Werte einzelner Messungen und startet einen Trockenlauf. Dahinter arbeitet dieselbe Ablaufsteuerung wie in der Oberfläche. Gegen die PSV laufen Nur lesen und Trockenlauf. Echt messen darf das Skript noch nicht, gegen den Simulator geht es. PSV-Einstellungen setzt das Skript über `setze_einstellungen` (neu, am Gerät noch nicht geprüft). Oberfläche und Skript sind nie gleichzeitig mit der PSV verbunden.

Voraussetzungen: PSV läuft im Erfassungsmodus (das Skript startet sie nicht), `SuppressMessagesForAutomation` ist in PSV aktiv (sonst sind Schreibzugriffe gesperrt), der Messdaten-Ordner existiert. Aufruf mit dem Python der Projektumgebung (`$PY` ist der Pfad zu dessen `python.exe`):

```
& $PY mein_skript.py
```

# Stand je Funktion

Bedeutung der Angaben: **umgesetzt (Simulator getestet)** heißt, die Funktion ist im Code vorhanden und gegen den Simulator oder eine Attrappe der PSV-Schnittstelle getestet, am Gerät aber nicht geprüft. **am Gerät bestätigt** heißt, der Verfasser hat sie am Messrechner bestätigt. **geplant** heißt, sie steht im Gesamtplan Software und ist nicht umgesetzt. **gesperrt bis …** heißt, sie ist umgesetzt, aber bewusst gesperrt, bis die genannte Voraussetzung erfüllt ist. Quellen: Gesamtplan Software, Nachverfolgungsmatrix und To-do-Liste (Stand 10. Dezember 2026).

| Funktion | Stand | Bemerkung |
|---|---|---|
| Skript: Warteschlange, Trockenlauf, Nur lesen, Betriebssperre (R-080); Bandbreite als PSV-Stufe mit Von/Bis (R-011) | am Gerät bestätigt (03.12.) | Messen aus dem Skript ist weiterhin gesperrt (siehe R-081 unten). |
| Alle PSV-Messeinstellungen im Skript setzen und lesen: `setze_einstellungen`, 78 Einträge in 9 Reitern (R-090) | umgesetzt (Simulator getestet) | Generatorfelder sind nicht setzbar. Gerätetests M0 (nur lesen) und M7 (Schreiben am Messrechner) stehen aus. |
| Reiter „Einstellungen“ in der Oberfläche (R-090, Design-Brief UI-1 bis UI-17) | umgesetzt (Simulator getestet) | Oberflächentests ohne Bildschirm; Design-Abnahme mit Auflagen, Auflagen umgesetzt. Sichtprüfung am Gerät und bei Systemschrift 125 % steht aus. |
| Einstellungen zurücklesen, `.set` laden und speichern (M4b; R-090, R-091) | umgesetzt (Simulator getestet) | Nur gegen Simulator und COM-Attrappe. Gerätetests M4b (Punkte 3.1 bis 3.5, u. a. `Settings.Save` per COM, Lesen bei offenem Einstellungsdialog) stehen aus. Als eigene Skriptaufrufe ist das nicht enthalten. |
| Komplett neue Einstellungen ohne `.set` (R-091) | umgesetzt (Simulator getestet) | `s.messung(name)` ohne Einstellungsdatei; im Protokoll `quelle: "neu"`. Am Gerät offen. |
| Messprotokoll Schema 4 (Felder `einstellungen`, `anregung`) | umgesetzt (Simulator getestet) | Schema 2 und 3 bleiben lesbar. |
| Generator-Sicherheitszustandsmaschine (M8, R-092) | umgesetzt (Simulator getestet) | Phasen AUS, VORBEREITET, AUSGABE, STOPPEND, FEHLER; gehärteter Stoppweg mit Zurücklesen „Generator aus“. Review mit Korrekturen, Re-Review ohne offene Befunde. |
| Probe-Anregung aus dem Skript: `with s.probe(...)` (M9, R-092) | umgesetzt (Simulator getestet); gesperrt bis Amplitudengrenze (O16) und Laserregeln festgelegt sind | Hardwaretest V7 (M11) steht aus. Die Probe ist keine Messung und erzeugt keine `.svd`-Datei. |
| Probe-Anregung per Knopf: Anregungsleiste am Rand des Reiters „Einstellungen“ (M10, UI-18 bis UI-30) | umgesetzt (Simulator getestet; Commit c06fbfc, Review und Design-Abnahme erledigt); gesperrt bis O16 und Laserregeln; am Gerät unbestätigt | Die Leiste zeigt nur das Ergebnis von `probe_moeglich()` samt Gründen und kann den Start höchstens zusätzlich sperren. Einheit und Kanalreihenfolge der Aussteuerungsanzeige sind am Gerät unbestätigt. |
| Messen aus dem Skript ohne Person (R-081) | gesperrt bis zur Umsetzung nach Sicherheitskonzept SK-3 (geplant) | `MessenGesperrt`. Für den Generator zusätzlich O16. Einsatz am Gerät nie ohne Entscheidung des Verfassers. |
| Fehlerverhalten (R-019): Kästchen „bei Fehler überspringen“ | geplant | Die vorläufige Fehlerstrategie aus dem Prototyp (anhalten und nachfragen) ist umgesetzt. |
| Benachrichtigung nach jeder Messung per E-Mail über das angemeldete Outlook (R-025) | geplant | Pflicht. Auch Fehlerfälle (Fehler wartet auf Entscheidung, PSV reagiert nicht mehr) lösen aus. Zustellfehler halten die Messung nie an (Annahme). Der Versand am Messrechner wird gesondert getestet (Gerätetest C8). |
| Benachrichtigung per Webex (R-025) | geplant, zurückgestellt (W2 offen) | Optional; der E-Mail-Teil läuft unabhängig. Beide Kanäle immer parallel. |
| Empfänger der Benachrichtigung wählbar per Skript und Oberfläche | geplant | Die Nachricht enthält Messungsname, Ereignis und Uhrzeit; externe Dienste sind dafür erlaubt. |
| Warnung bei mehreren PSV-Prozessen (R-002); frei wählbarer Dateiname (R-026) | geplant | R-002: Warnung vor dem Start, PIDs im Messprotokoll. R-026: Standard `JJJJ-MM-TT_Messergebnis.svd`, nie überschreiben. |
| Kennwerttabelle über bis zu 3 Messungen (R-075) und MAC-Kreuzmatrix (R-076) | Funktionen umgesetzt (Referenzfälle als Tests); Oberflächenanbindung geplant | Siehe Dokument „Auswertungen“, Abschnitt 5. |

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
| `s.messung(name, einstellungsdatei=None, *, parameter=None, zeitlimit_s=None, notiz="", position=None)` | legt eine Messung an, gibt einen Verweis zurück; `einstellungsdatei` ist die in PSV vorbereitete `.set`. Ohne `.set` (neu, R-091) lädt die Messung nichts und startet vom aktuellen PSV-Stand. |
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
2. Die `.set` laden: `Settings.Load(pfad, lademaske)`. Das überschreibt die aktuellen Einstellungen in PSV. Entfällt bei einer Messung ohne `.set` (R-091).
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

## PSV-Einstellungen setzen und lesen (neu, R-090, R-091)

Das Skript setzt PSV-Messeinstellungen über `setze_einstellungen`. Die Schlüssel stehen im Katalog `s.einstellungskatalog` (78 Einträge, alle Reiter, nur Modus FFT). Schlüssel mit Punkt schreibt man als Schlüsselwort mit `__` (`fft__linien=800`, `kanal__2__aktiv=False`) oder als Wörterbuch. **Das Schreiben ist am Gerät nicht geprüft.**

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `s.einstellungskatalog` | Katalog der Einstellungen mit Reiter, Einheit, Schreibbarkeit und Grenzen; Kanalfelder `kanal.<i>.<feld>` mit i ab 1 | nichts |
| `s.setze_einstellungen(werte=None, /, *, streng=True, **schluessel)` | setzt die Werte, liest sie zurück und vergleicht Soll und Ist; gibt ein `EinstellungsErgebnis` zurück | schreibt nur ohne laufenden Durchgang und nur, wenn das Gerät unmittelbar davor im Zustand „gestoppt“ gelesen wurde; sonst wird nichts geschrieben (`EinstellungenFehlgeschlagen`). Kein Generator, kein Laser, kein Scan. |
| `s.messung(name)` ohne `.set` | Messung ohne Einstellungsdatei (R-091) | beim Start wird nichts geladen; es gilt der PSV-Stand, auch aus vorherigem `setze_einstellungen` |

Nicht setzbar sind Anzeigefelder (z. B. `fft.aufloesung_hz`, Fensterparameter), Vibrometerfelder außer Messbereich und Trackingfilter sowie alle Generatorfelder; die Ablehnung kommt mit Meldung, geschrieben wird nichts. Das Ergebnis nennt je Feld Soll, vorher, Ist und Status. `status` ist `gesetzt`, `abweichung`, `teilweise`, `fehler` oder `abgelehnt`. Mit `streng=True` (Standard) wirft alles außer `gesetzt` die Ausnahme `EinstellungenFehlgeschlagen`; mit `streng=False` prüft das Skript `e.ok` selbst. Bei `SkriptTimeout` kann der Befehl noch in der Warteschlange stehen: dann den Zustand zurücklesen, nicht blind wiederholen.

```python
with oeffne(messdaten=Path("D:/Messdaten")) as s:
    e = s.setze_einstellungen(
        fft__bandbreite_hz=3125.0, fft__linien=1600, streng=False)
    if not e.ok:
        print(e.text())
    s.messung("Platte_Mitte")  # keine .set: nichts wird geladen
```

Zurücklesen der Einstellungen sowie Laden und Speichern einer `.set` gibt es im Backend der Sitzung (M4b) für die Oberfläche; Gerätetests dazu stehen aus (siehe „Stand je Funktion“).

## Probe-Anregung (neu, R-092, gesperrt)

Die Probe-Anregung schaltet den Generator für die Dauer eines `with`-Blocks ein und liest dabei die Aussteuerung der Vibrometerkanäle. Sie bedient den Generator nur über die Zustandsmaschine AUS, VORBEREITET, AUSGABE, STOPPEND; jeder Austritt endet im gehärteten Stoppweg (Generator aus, Messung stoppen, `GeneratorsOn = False` zurücklesen). **Solange die Amplitudengrenze (O16) und die Laserregeln nicht festgelegt sind, ist jede Anregung gesperrt.** Der Hardwaretest (V7) steht aus.

| Python-Aufruf | Was es tut | Was am Gerät passiert |
|---|---|---|
| `s.waehle_messpunkt(nummer)` | wählt den Messpunkt der Probe (ab 1); nur die Auswahl der Software | nichts. Die Software schreibt keinen Messpunkt ins Gerät und schaltet keinen Laser. |
| `s.probe_moeglich()` | liefert `moeglich` und alle Gründe (`.gruende`, `.text`) | nichts, kein Geräteaufruf |
| `with s.probe(amplitude_v, offset_v=0.0) as status:` | Probe für die Dauer des Blocks; Ende, Ausnahme und Strg+C stoppen sie | Generator ein, danach Stopp mit Zurücklesen „Generator aus“. Gesperrt (`ProbeGesperrt`, Gerät unberührt), solange eine Bedingung unten verletzt ist. |
| `s.probe_status` | Phase und Aussteuerung live | liest die Aussteuerung (`GetSignalAmplitudes`), nur lesend |

Gesperrt (`ProbeGesperrt`), wenn eines zutrifft: keine Amplitudengrenze konfiguriert (O16 offen); Amplitude plus Betrag des Offsets über der Grenze; Software-Stand mit Änderungen oder unbekannt (`git_dirty`); Betriebssperre nicht gehalten; Einstellungen nicht gesetzt; kein Messpunkt; keine Laserprüfung oder Laserprüfung lehnt den Punkt ab (Laserregeln offen); Durchgang aktiv.

Während der Probe werden Durchgänge, `setze_einstellungen` und das Lesen der Einstellungen abgelehnt. Das Trennen stoppt die Probe zuerst. Scheitert der Stopp, steht die Phase `fehler` (Alarm, die Probe bleibt aktiv); dann in PSV den Generator prüfen. Stirbt der Prozess vor dem Ende des Stoppwegs, kann der Generator weiter ausgeben (am Gerät unbestätigt). Das Messprotokoll trägt das Feld `anregung` im nächsten Messprotokoll derselben Verbindung.

In der Oberfläche liegt die Anregungsleiste am unteren Rand des Reiters „Einstellungen“ (M10, Review und Design-Abnahme erledigt, am Gerät unbestätigt). Laut freigegebenem Design-Brief (UI-18 bis UI-30) ist der Start gesperrt, solange `probe_moeglich()` nicht alle Bedingungen erfüllt; die Leiste listet jede Bedingung mit Häkchen oder Kreuz und dem Grund. Der Start-Knopf trägt den Text „Anregung starten (Laser fährt, Laser an)“. Stopp ist in jedem Zustand bedienbar (auch mit Esc). Ein Tastaturkürzel zum Starten gibt es nicht.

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
| `EinstellungenFehlgeschlagen` (`status="abgelehnt"` u. a.) | Einstellungen nicht oder nur teilweise gesetzt: Durchgang läuft, Gerät nicht „gestoppt“ oder Ist weicht vom Soll ab | Durchgang abwarten, Messung stoppen, dann neu setzen; `e.ergebnis` ansehen |
| `ProbeGesperrt` | Probe-Anregung gesperrt, Gerät unberührt; `e.code` und `e.status` nennen den Grund | Grund aus `s.probe_moeglich().text` beheben. Ohne Amplitudengrenze (O16) und Laserregeln bleibt jede Anregung gesperrt. |

Nach Ende des Skripts verbindet sich die Oberfläche nicht von selbst. Dort „Verbinden“ drücken.

# Protokoll

Der Durchgangsordner (`bericht.ordner`, unter dem Messdaten-Ordner) enthält je Messung eine `*.protokoll.json`. Ein Skriptlauf trägt dort `quelle: "skript"` und unter `skript` Pfad und `sha256` der Skriptdatei; bei der Oberfläche steht `quelle: "oberflaeche"`. Dieselben Angaben stehen im Ereignis `durchgang_start`.

Das Messprotokoll hat jetzt Schema 4 (Schema 2 und 3 bleiben lesbar). Neu sind das optionale Feld `einstellungen` (zuletzt gesetzte Einstellungen mit Soll und Ist; maßgeblich ist `einstellungen_ist`), `einstellungsdatei` mit `quelle` (`set` oder `neu`; bei einer Messung ohne `.set` ohne Pfad und SHA-256) und `anregung` (Proben der Verbindung).

# Geplant (Gesamtplan Software, Stand 10. Dezember 2026)

Nichts in diesem Abschnitt ist umgesetzt, solange es nicht in „Stand je Funktion“ so steht. Der Gesamtplan enthält keine Kalenderdaten; Aufwände sind nicht geschätzt.

| Paket | Inhalt | Voraussetzung |
|---|---|---|
| A3 Integration | Fassade, Sperren, Protokoll sowie Einstellungen, Messung ohne `.set`, Probe-Logik und Anregungsleiste zusammen prüfen | M10 abgeschlossen |
| A4 Fehlerverhalten (R-019) | Kästchen „bei Fehler überspringen“, Benachrichtigung bei Fehler | – |
| A5 Skript-Messung ohne Person (R-081) | Umsetzung nach Sicherheitskonzept SK-3 und den Entscheidungen vom 03.12.; Review | Probe-Logik (M9); für den Generator O16; Einsatz am Gerät nie ohne Entscheidung des Verfassers |
| A6 Benachrichtigung (R-025) | Nach jeder Messung eine Nachricht: E-Mail über Outlook (Pflicht), Webex (optional); Empfänger per Skript und Oberfläche wählbar | Outlook-Zugriff am Messrechner (C8); für Webex W2 |
| A7 Kleine Befunde | Abgleich-Meldungen, Animation, Versionszähler, Nachweis-`.set`, matplotlibrc-Härtung, Status-Regel | – |
| R-002, R-026 | Warnung bei mehreren PSV-Prozessen; frei wählbarer Dateiname | – |
| Gerätetests (nur mit dem Verfasser am Messrechner) | C1 Lesecheck M0 (klärt den Vibrometerweg), C2 Skript-Wettlauf FL1 bis FL4, C3 M4b-Punkte 3.1 bis 3.5, C4 M7 Schreiben am Messrechner, C5 Sichtprüfung der Einstellungsseite, C6 Probe-Anregung am Gerät (M11), C7 echte Messungen, C8 Outlook-Versand | C6 erst nach O16 und Laserregeln: kleinste Amplitude, Shaker getrennt. Kein Test gilt als bestanden, bevor der Verfasser ihn bestätigt hat. |
| Abschluss | Gesamtregression, Nachverfolgungsmatrix nachziehen, Thesis-Kapitel, Software-Freeze mit sauberem Git-Stand | – |

Offene Entscheidungen von außen:

| Offen | Blockiert | Wer |
|---|---|---|
| O16 Amplitudengrenzen (Amplitude allein oder zusammen mit dem Offset; Wert) | Freigabe der Anregung, Gerätetest C6, Generator in A5 | Daniel, Florian |
| Laserregeln: konkrete Liste, welche Laserbefehle unter welchen Bedingungen zulässig sind | Laser in der Probe-Anregung (bis dahin gesperrt) | Daniel, Florian, Verfasser |
| W2 Webex (Bot oder Webhook, Empfänger, Geheimnis) | Webex-Teil von A6; E-Mail läuft unabhängig | Verfasser |
| Polarität Ref1 („Inv.“) | Fachabnahme der Auswertung | Verfasser |
