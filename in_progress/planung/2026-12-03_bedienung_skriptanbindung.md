<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
---
title: 'Skriptanbindung am Messrechner: Funktionen und Wirkung in der PSV'
---

**Stand:** 21. Dezember 2026. Gegenüber der Fassung vom 10. Dezember 2026 sind neu: Dateiname je Messung, Benachrichtigung in Skript und Oberfläche, Warnung bei mehreren PSV-Prozessen, das Messen aus dem Skript ohne Person samt Freigabe, der Abgleich der Frequenzachse nach jedem Scan (R-024) und, nach den Entscheidungen zu den Sperren vom 21. Dezember 2026, drei Änderungen: Das Skript darf direkt in der Betriebsart Messen starten, und die Pflicht, die erste Messung vorher im Trockenlauf zu prüfen, entfällt in Skript und Oberfläche (S-06, ADR-052; Oberfläche: Entscheidung 2026-12-22, GUI-TL-1). Der Git-Stand sperrt nichts mehr, er steht nur als Hinweis im Messprotokoll (S-04). Das Skript kann beim Messen den Generator anregen, wenn die Freigabe es ausdrücklich erklärt und eine Amplitudengrenze (Pflicht, ohne Standardwert, höchstens 10 V) nennt (Paket A5-3, S-42, ADR-051). Die Tabelle „Stand je Funktion“, „Messen ohne Person“, „Fehler und Pausenpunkte“, „Häufige Meldungen“, „Protokoll“ und „Geplant“ sind angepasst. Alle neuen Funktionen wurden nur gegen den Simulator oder eine Attrappe getestet; am Gerät ist davon nichts bestätigt, und die Re-Reviews zu A5-3 sind abgeschlossen (Freigabe nach der dritten Korrekturrunde). Sicherheitsrahmen: Laser und Messpunkt setzt die Software nie. Die Probe-Anregung (`with s.probe(...)`) bleibt im Code gesperrt, solange die Konfiguration keine Amplitudengrenze `generator_amplitude_max_v` enthält und keine Laserprüfung eingehängt ist.

# Wozu und Grenzen

Ein Python-Skript legt eine Warteschlange an, ändert Werte einzelner Messungen und startet einen Trockenlauf. Dahinter arbeitet dieselbe Ablaufsteuerung wie in der Oberfläche. Gegen die PSV laufen Nur lesen und Trockenlauf. Echt messen kann das Skript nur mit ausdrücklicher Freigabe (siehe „Messen ohne Person“), wahlweise nach einem Wechsel aus dem Trockenlauf oder mit Direktstart in der Betriebsart Messen; ein Trockenlauf vorher ist freiwillig. Beim Messen kann das Skript den Generator anregen, wenn die Freigabe das erklärt (siehe „Anregung im Messweg“). Beides ist bisher nur im Simulator getestet und am Gerät nicht bestätigt. PSV-Einstellungen setzt das Skript über `setze_einstellungen` (neu, am Gerät noch nicht geprüft). Oberfläche und Skript sind nie gleichzeitig mit der PSV verbunden.

Voraussetzungen: PSV läuft im Erfassungsmodus (das Skript startet sie nicht), `SuppressMessagesForAutomation` ist in PSV aktiv (sonst sind Schreibzugriffe gesperrt), der Messdaten-Ordner existiert. Aufruf mit dem Python der Projektumgebung (`$PY` ist der Pfad zu dessen `python.exe`):

```
& $PY mein_skript.py
```

# Stand je Funktion

Bedeutung der Angaben: **umgesetzt (Simulator getestet)** heißt, die Funktion ist im Code vorhanden und gegen den Simulator oder eine Attrappe der PSV-Schnittstelle getestet, am Gerät aber nicht geprüft. **am Gerät bestätigt** heißt, der Verfasser hat sie am Messrechner bestätigt. **geplant** heißt, sie steht im Gesamtplan Software und ist nicht umgesetzt. **gesperrt bis …** heißt, sie ist umgesetzt, aber bewusst gesperrt, bis die genannte Voraussetzung erfüllt ist. Quellen: Gesamtplan Software, Nachverfolgungsmatrix, Laborbuch und To-do-Liste (Stand 21. Dezember 2026).

| Funktion | Stand | Bemerkung |
|---|---|---|
| Skript: Warteschlange, Trockenlauf, Nur lesen, Betriebssperre (R-080); Bandbreite als PSV-Stufe mit Von/Bis (R-011) | am Gerät bestätigt (03.12.): Trockenlauf aus dem Skript, Betriebssperre, Bandbreite mit Von/Bis | Nur lesen lief am 03.12. über die Oberfläche, nicht aus dem Skript (Nachverfolgungsmatrix R-080). Das Messen aus dem Skript kam danach dazu (R-081 unten) und ist am Gerät nicht bestätigt. |
| Alle PSV-Messeinstellungen im Skript setzen und lesen: `setze_einstellungen`, 78 Einträge in 9 Reitern (R-090) | umgesetzt (Simulator getestet) | Generatorfelder sind nicht setzbar. Gerätetests M0 (nur lesen) und M7 (Schreiben am Messrechner) stehen aus. |
| Reiter „Einstellungen“ in der Oberfläche (R-090, Design-Brief UI-1 bis UI-17) | umgesetzt (Simulator getestet) | Oberflächentests ohne Bildschirm; Design-Abnahme mit Auflagen, Auflagen umgesetzt. Sichtprüfung am Gerät und bei Systemschrift 125 % steht aus. |
| Einstellungen zurücklesen, `.set` laden und speichern (M4b; R-090, R-091) | umgesetzt (Simulator getestet) | Nur gegen Simulator und COM-Attrappe. Gerätetests M4b (Punkte 3.1 bis 3.5, u. a. `Settings.Save` per COM, Lesen bei offenem Einstellungsdialog) stehen aus. Als Skriptaufruf gibt es nur `s.lade_set_datei(pfad)` (ADR-053: lädt über das Gerät, gibt die gelesenen Parameter zurück, wechselt in `NUR_LESEN` selbst nach `TROCKENLAUF`; am Gerät nicht bestätigt). Zurücklesen und Speichern sind keine Skriptaufrufe: `s.sitzung.lies_geraete_einstellungen()` und `s.sitzung.speichere_set_datei(...)` gibt es im Backend, sie sind aber ausdrücklich kein unterstützter Skriptzugriff (siehe „PSV-Einstellungen setzen und lesen“). |
| Komplett neue Einstellungen ohne `.set` (R-091) | umgesetzt (Simulator getestet) | `s.messung(name)` ohne Einstellungsdatei; im Protokoll `quelle: "neu"`. Am Gerät offen. |
| Messprotokoll Schema 4 (Felder `einstellungen`, `anregung`) | umgesetzt (Simulator getestet) | Schema 2 und 3 bleiben lesbar. |
| Generator-Sicherheitszustandsmaschine (M8, R-092) | umgesetzt (Simulator getestet) | Phasen AUS, VORBEREITET, AUSGABE, STOPPEND, FEHLER; gehärteter Stoppweg mit Zurücklesen „Generator aus“. Review mit Korrekturen, Re-Review ohne offene Befunde. |
| Probe-Anregung aus dem Skript: `with s.probe(...)` (M9, R-092) | umgesetzt (Simulator getestet); im Code gesperrt, solange die Konfiguration keine Amplitudengrenze `generator_amplitude_max_v` enthält und keine Laserprüfung eingehängt ist | Hardwaretest V7 (M11) steht aus. Die Probe ist keine Messung und erzeugt keine `.svd`-Datei. Zu Grenze (S-40) und Laserprüfung (S-41) sind Entscheidungen getroffen, aber noch nicht umgesetzt. Die Anregung im Messweg ist ein eigener Weg. |
| Probe-Anregung per Knopf: Anregungsleiste am Rand des Reiters „Einstellungen“ (M10, UI-18 bis UI-30) | umgesetzt (Simulator getestet; Commit c06fbfc, Review und Design-Abnahme erledigt); wie die Probe im Code gesperrt (Grenze und Laserprüfung fehlen); am Gerät unbestätigt | Die Leiste zeigt nur das Ergebnis von `probe_moeglich()` samt Gründen und kann den Start höchstens zusätzlich sperren. Einheit und Kanalreihenfolge der Aussteuerungsanzeige sind am Gerät unbestätigt. |
| Messen aus dem Skript ohne Person (R-081, Pakete A5-1 und A5-2): `messen(freigabe=SkriptFreigabe(...))`, Freigabe gilt für einen Durchgang (Einmalverbrauch), Pflicht-Zeitlimit an jeder wartenden Messung, Standardpolitik, Generatorprüfung vor jedem Scan; seit dem Sperren-Umbau ohne Pflicht-Trockenlauf und ohne Git-Sperre | umgesetzt (Simulator, COM-Attrappe getestet); am Gerät nicht bestätigt, nichts davon als bestanden (Gerätetest C7 offen) | Ohne Freigabe `MessenGesperrt`. Ohne erklärte Anregung wird nur mit Generator aus gemessen; Laser und Messpunkt setzt die Software nie. Prüfanleitung `pruefanleitung_skript_messen.md` (am Gerät nicht ausgeführt) liegt vor. Einsatz am Gerät nie ohne Entscheidung des Verfassers. |
| Direktstart des Skripts in der Betriebsart Messen: `oeffne(psv=True, betriebsart=Betriebsart.MESSEN)` (S-06, ADR-052) | umgesetzt (Simulator getestet); am Gerät nicht bestätigt | Nur mit `psv=True`; gemessen wird trotzdem nur mit `freigabe=`. Ein Trockenlauf der ersten Messung ist keine Pflicht mehr (freiwillig). Oberfläche und Kommandozeile starten weiter nie in Messen. |
| Git-Stand nur als Hinweis (S-04, ADR-052) | umgesetzt (Simulator getestet) | `git_hash` und `git_dirty` (auch unbekannt) sperren nichts mehr, weder im Skript noch in der Oberfläche; sie stehen als Hinweis im Messprotokoll (`einschraenkungen`, `skript_freigabe`). |
| Anregung im Messweg des Skripts (A5-3, S-42, ADR-051): `SkriptFreigabe(anregung_erlaubt=True, anregung_amplitude_max_v=...)` und `generator.*` in den Parametern der Messung | umgesetzt (Simulator, COM-Attrappe getestet); am Gerät nicht bestätigt, Gerätetest offen; Re-Reviews abgeschlossen (Freigabe nach der dritten Korrekturrunde) | Pflichtgrenze ohne Standardwert, feste Obergrenze 10 V, Grenze gilt für Amplitude plus Betrag des Offsets. Siehe „Anregung im Messweg“. Annahmen am Gerät offen: `Active` per COM schreibbar, Offset lesbar, `ScanEx` startet und beendet den Generator. |
| Abgleich der Frequenzachse nach jedem Scan (R-024, Paket A8; Commit 8497183): Linienzahl und Δf der Messdatei gegen die Einstellung | umgesetzt (Simulator, Fake-Leser und Beispieldatei getestet); am Gerät offen | Rein informativ, ändert nie Status oder Ablauf; nur nach einem echten, erfolgreichen Scan, nie im Trockenlauf. Im Simulator entsteht keine `.svd`: dort stets „Achse nicht prüfbar“ (erwartet). Prüfanleitung `software/docs/achsenabgleich.md` (Schritte 0 bis 5, am Gerät nicht ausgeführt); Einheit von `SampleResolution` am Gerät unbestätigt. Siehe „Abgleich der Frequenzachse“. |
| Nachweis-`.set` je Messung (R-020, Paket A7): Konfigurationsschlüssel `einstellungen_sichern` | umgesetzt (Simulator getestet); `Settings.Save` am Gerät unbestätigt | Standard der Messrechner-Konfiguration: an. |
| Fehlerverhalten (R-019): Kästchen „bei Fehler überspringen“, Skript-Politik `UEBERSPRINGEN` | umgesetzt (Simulator getestet) | Review mit Auflagen. Am Gerät nicht bestätigt. |
| Benachrichtigung nach jeder Messung per E-Mail über das angemeldete Outlook (R-025), Skript und Oberfläche | umgesetzt (Attrappe getestet); am Gerät unbestätigt | Auch Fehlerfälle lösen aus. Zustellfehler halten die Messung nie an (Annahme). Der echte Outlook-Versand wird gesondert am Messrechner getestet (Gerätetest C8, Prüfpunkte BN1 bis BN11). |
| Benachrichtigungsdialog und Chip in der Statuszeile | umgesetzt (offscreen getestet); Sichtprüfung und Symbole am Messrechner offen | Review mit Auflagen, Design-Abnahme mit Auflagen, MINOR behoben. |
| Benachrichtigung per Webex (R-025) | geplant, zurückgestellt (W2 offen) | Optional; der E-Mail-Teil läuft unabhängig. |
| Frei wählbarer Dateiname je Messung (R-026) | umgesetzt (Simulator getestet); Sichtprüfung des Feldes bei 125 % Systemschrift offen | Standard `JJJJ-MM-TT_Messergebnis.svd`, nie überschreiben. NTFS und die Pfadlänge `MAX_PATH` sind nicht geprüft. Zeichensatz und Längengrenze von 100 Zeichen hat die Umsetzung gewählt, bestätigt ist das nicht. |
| Warnung bei mehreren PSV-Prozessen (R-002) | umgesetzt (Attrappe getestet); am Gerät unbestätigt | Nur eine Warnung, der Start bleibt möglich. Ob der Prozessname `PSV.exe` am Messrechner stimmt und `tasklist` dort läuft, ist nicht geprüft. |
| Kennwerttabelle über bis zu 3 Messungen (R-075), MAC-Kreuzmatrix (R-076) und lokales Koordinatensystem (R-070) | umgesetzt (Funktion, Oberfläche offscreen getestet); am Gerät unbestätigt | Siehe Dokument „Auswertungen“, Abschnitt 5. |

# Funktionen und Wirkung in der PSV

Quelle der PSV-Angaben: `skript.py`, `sitzung.py`, `ablauf/steuerung.py` und `geraet/com/adapter.py`. Das Skript ruft nie COM direkt auf, alles läuft über die Ablaufsteuerung. Betriebsarten gegen die PSV: Nur lesen (keine Schreibzugriffe), Trockenlauf (Einstellungen setzen, kein Scan), Messen (aus dem Skript nur mit Freigabe, auch bei Direktstart in Messen; am Gerät nicht bestätigt).

## Sitzung

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `oeffne(*, messdaten, simulator=None, psv=False, betriebsart=None, konfig=None, synchron=False)` | baut die Sitzung für ein `with`; `messdaten` ist Pflicht, `psv=True` wählt die echte PSV; bei `psv=True` ist `betriebsart` Pflicht (ohne Angabe `ValueError`), ohne `psv` gilt `SIMULATOR`. `Betriebsart.MESSEN` ist als Start nur mit `psv=True` zulässig (S-06); gemessen wird auch dann nur mit `freigabe=`. Weitere Schlüsselwörter `uhr`, `skript_pfad`, `sperrdatei` sind Testhilfen. Eingebaut sind die Prüfung auf mehrere PSV-Prozesse, die Benachrichtigung nach Konfiguration und der Abgleich der Frequenzachse | nichts, noch keine Verbindung |
| `with ...` (Eintritt) | startet Hintergrund-Threads, verbindet in der Anfangsbetriebsart | mit `betriebsart=SIMULATOR` (Standard nur ohne `psv`) nichts, es verbindet der Simulator. Mit `Betriebsart.NUR_LESEN`, `TROCKENLAUF` oder `MESSEN` (nur `psv=True`; Import: `from ldv_automation.sitzung import Betriebsart`): Sperre nehmen, Prozessprüfung auf PSV, COM-Objekt `AcquisitionInstance`, `GetApplication(False)`, dann nur lesen: Version, Modus, `SuppressMessagesForAutomation`, `Acquisition.State`, Hardware-Infos, `AvailableBandwidths` (Stufenliste). Keine Änderung. |
| `with ...` (Austritt) | bricht einen laufenden Durchgang ab, trennt, gibt die Sperre frei | gibt die COM-Verbindung frei, PSV bleibt offen, es wird nichts gestoppt. Gelingt das nicht, bleibt die Sperre verwaist (siehe Meldungen). |
| `s.parameter` | Katalog der änderbaren Parameter (siehe unten) | nichts |
| `ldv_automation.skript.an(sitzung, ...)` | hüllt eine vorhandene Sitzung ein; reine Testhilfe, Skripte nehmen `oeffne` | nichts |

## Warteschlange (nur im Programm)

Dieser Abschnitt betrifft nur die Warteschlange im Skript. In PSV passiert **nichts**, auch keine Prüfung gegen die Bandbreitenstufen; die folgt erst beim Start.

| Python-Aufruf | Was es tut |
|---|---|
| `s.messung(name, einstellungsdatei=None, *, parameter=None, zeitlimit_s=None, notiz="", dateiname=None, position=None)` | legt eine Messung an, gibt einen Verweis zurück; `einstellungsdatei` ist die in PSV vorbereitete `.set`. Ohne `.set` (R-091) lädt die Messung nichts und startet vom aktuellen PSV-Stand. `dateiname` ist der Dateiname der Messung (R-026, neu, siehe unten). |
| `s.pausenpunkt(text, *, position=None)` | legt einen Pausenpunkt an |
| `s.setze_parameter(ziel, **werte)` | ändert Parameter einer wartenden Messung, übrige bleiben |
| `s.entferne_parameter(ziel, *schluessel)` | nimmt Parameter weg (dann gilt der Wert der `.set`) |
| `s.setze_zeitlimit(ziel, zeitlimit_s)` | Zeitlimit einer Messung in s |
| `s.entferne(ziel)`, `s.verschiebe(ziel, position)` | Eintrag entfernen bzw. verschieben |
| `s.eintraege()` | Warteschlange ansehen |
| `s.speichere(pfad)`, `s.lade(pfad)` | `.warteschlange.json` schreiben bzw. laden (die Oberfläche öffnet sie mit „Laden …“) |
| `s.zuruecksetzen()` | alle Einträge wieder auf wartend (z. B. zwischen Trockenlauf und Messung) |

`ziel` ist der Verweis, die UUID oder ein eindeutiger Name. Nur wartende Einträge sind änderbar.

### Dateiname je Messung (neu, R-026)

Mit `dateiname="Platte_oben"` speichert die Messung als `Platte_oben.svd` (plus `Platte_oben.protokoll.json`) im Durchgangsordner, genau unter diesem Namen und ohne Nummernpräfix. Eine Endung `.svd` wird entfernt. Ohne Angabe gilt `JJJJ-MM-TT_Messergebnis` mit dem Datum des Messstarts; ist der Name vergeben, folgt `_2`, `_3`. Ein gewählter Name, der schon existiert, endet in der Vorprüfung mit Fehler, bevor das Gerät angesprochen wird. Eine Datei wird nie überschrieben. Eine Wiederholung nach einem Fehler hängt `_v2`, `_v3` an. Der Messungsname bleibt ein reiner Anzeigename.

Beim Anlegen mit `ValueError` abgewiesen werden Pfadtrenner, Sonderzeichen außer `_ - . + ( ) ,` und Leerzeichen, ein Punkt am Ende, mehr als 100 Zeichen sowie reservierte Windows-Namen. In der Oberfläche heißt das Feld „Name / Datei“ (Platzhalter „Dateiname (optional)“). **Am Gerät nicht geprüft**, ebenso nicht das Verhalten auf NTFS und die Pfadlänge unter Windows.

## Durchgänge

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `s.starte_trockenlauf(name=None, *, politik=Politik())` | startet nicht blockierend, gibt einen `Durchgang` zurück | wechselt nötigenfalls in Trockenlauf (auch aus einer in Messen geöffneten Sitzung): altes Gerät trennen, neu verbinden (Lesen wie beim Eintritt). Ohne wartende Messung `ValueError`, nichts am Gerät. Dann je Messung der Ablauf unten. |
| `s.trockenlauf(name=None, *, politik, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` | wie oben, wartet bis zum Ende, gibt `DurchgangBericht` zurück | wie oben, kein Scan |
| `s.starte_messung(...)`, `s.messen(...)` | Messung; gegen die PSV nur mit `freigabe=SkriptFreigabe(...)` (siehe „Messen ohne Person“) | ohne Freigabe: `MessenGesperrt`, es wird nichts gestartet und die Betriebsart nicht gewechselt. Mit Freigabe: Wechsel nach MESSEN (entfällt bei Direktstart in MESSEN), echter Scan je Messung (am Gerät nicht bestätigt). Gegen den Simulator keine PSV-Wirkung. |

Ablauf je Messung im Trockenlauf (Steuerung, Adapter):

1. `Acquisition.State` lesen. Nur bei „gestoppt“ geht es weiter, eine fremde Messung wird nicht angefasst.
2. Die `.set` laden: `Settings.Load(pfad, lademaske)`. Das überschreibt die aktuellen Einstellungen in PSV. Entfällt bei einer Messung ohne `.set` (R-091).
3. Nur wenn die Messung Parameter hat: FFT-Werte über `FftAcqPropertiesValidator` setzen, in dieser Reihenfolge `Bandwidth` (nur eine Stufe aus `AvailableBandwidths`), `Lines`, bei gesetzter Bandbreite zusätzlich `StartFrequency = 0` und `EndFrequency = Bandbreite`, dann den Validator zurückschreiben. Mittelung direkt über `AverageProperties.Type` und `.Count`.
4. Die Parameter zurücklesen und mit dem Soll vergleichen, Von und Bis prüfen. Abweichung ist ein Fehler der Messung.
5. Einstellungsstand und Abgleich (`Infos.Alignments`) nur lesen und ins Protokoll schreiben.
6. Kein `ScanFileName`, kein `ScanEx`, kein `Stop`. Die Messung gilt als fertig. Eine Kopie der Einstellungen (`Settings.Save`, Nachweis-`.set`, R-020) entsteht, wenn die Konfiguration `einstellungen_sichern` setzt; im Standard der Messrechner-Konfiguration ist das an (nur der Standardwert der Ablaufsteuerung ohne Konfiguration ist aus). `Settings.Save` ist am Gerät unbestätigt.

Beim echten Messen kommt der Scan dazu (Abschnitt „Messen ohne Person“); nach einem erfolgreich beendeten Scan folgt der Abgleich der Frequenzachse (Abschnitt „Abgleich der Frequenzachse“). Der obige Ablauf gilt für den Trockenlauf. In Nur lesen lehnt der Adapter `Settings.Load` und das Setzen von Parametern ab (Fehler „erlaubt keine Schreibzugriffe“). Ein Trockenlauf aus dem Skript wechselt deshalb selbst in Trockenlauf.

## Eingriffe am Durchgang

| Python-Aufruf | Was es tut | Was in PSV passiert |
|---|---|---|
| `d.warte(*, bei_ereignis, bei_pausenpunkt, bei_fehler, timeout_s, streng=True)` | wartet, beantwortet Pausenpunkte und Fehler nach der Politik, gibt `DurchgangBericht` zurück | nichts selbst; es laufen die Messungen wie oben |
| `d.pausiere()`, `d.setze_fort()` | Pause nach der laufenden Messung, Fortsetzen | nichts |
| `d.bestaetige()` | Pausenpunkt bestätigen | nichts, danach folgt die nächste Messung |
| `d.wiederhole()`, `d.ueberspringe()` | Antwort auf einen Messfehler | Wiederholen: Ablauf der Messung beginnt neu (State, Load, Parameter). Überspringen: nichts. |
| `d.brich_ab()` | Durchgang abbrechen | `Stop` geht nur an einen eigenen Scan. Im Trockenlauf gibt es keinen, also nichts. |
| `d.zustand`, `d.bild`, `d.offener_fehler`, `d.offener_pausenpunkt` | Zustand abfragen | nichts |
| `DurchgangBericht`: `ergebnis`, `ordner`, `zusammenfassung`, `messprotokolle`, `messdateien`, `bild`, `vollstaendig`, `lese_messprotokolle()` | Ergebnis des Durchgangs; `messprotokolle`, `messdateien` und `lese_messprotokolle()` stehen in Messreihenfolge (Startzeit), nicht alphabetisch; `vollstaendig` ist nur wahr, wenn mindestens eine Messung fertig wurde und nichts fehlschlug oder übersprungen wurde | nichts |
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

Zurücklesen der Einstellungen sowie Laden und Speichern einer `.set` gibt es im Backend der Sitzung (M4b) für die Oberfläche (`Sitzung.lies_geraete_einstellungen`, `Sitzung.lade_set_datei`, `Sitzung.speichere_set_datei`); die Skript-Hülle `SkriptSitzung` bietet nur für das Laden einen eigenen Aufruf: `r = s.lade_set_datei("D:/psv/platte.set")` mit `print(r.text())` (ADR-053, R-080; in `NUR_LESEN` wechselt er selbst nach `TROCKENLAUF` und die Sitzung bleibt dort, der Gerätezustand muss bekannt GESTOPPT sein; `skript.md` Abschnitt 9b; am Gerät nicht bestätigt). Für Zurücklesen und Speichern kommt ein Skript nur über `s.sitzung` heran, und das ist laut Docstring von `SkriptSitzung` kein unterstützter Zugriff: Er umgeht die Prüfungen der Hülle und die Kennzeichnung im Protokoll. `lies_geraete_einstellungen` und `lade_set_datei` liefern nur die Nummer der Anfrage, das Ergebnis steht danach in `s.sitzung.einstellungs_lesung()`; `speichere_set_datei` wartet auf das Gerät. In einer Messung lädt das Skript die `.set` selbst über `s.messung(name, einstellungsdatei)`. Gerätetests dazu stehen aus (siehe „Stand je Funktion“).

## Probe-Anregung (R-092, im Code gesperrt)

Die Probe-Anregung schaltet den Generator für die Dauer eines `with`-Blocks ein und liest dabei die Aussteuerung der Vibrometerkanäle. Sie bedient den Generator nur über die Zustandsmaschine AUS, VORBEREITET, AUSGABE, STOPPEND; jeder Austritt endet im gehärteten Stoppweg (Generator aus, Messung stoppen, `GeneratorsOn = False` zurücklesen). **Solange die Konfiguration keine Amplitudengrenze (O16) enthält und keine Laserprüfung eingehängt ist, ist die Probe gesperrt.** Die Anregung im Messweg (Abschnitt „Messen ohne Person“) ist ein eigener Weg und hängt nicht an dieser Sperre. Der Hardwaretest (V7) steht aus.

| Python-Aufruf | Was es tut | Was am Gerät passiert |
|---|---|---|
| `s.waehle_messpunkt(nummer)` | wählt den Messpunkt der Probe (ab 1); nur die Auswahl der Software | nichts. Die Software schreibt keinen Messpunkt ins Gerät und schaltet keinen Laser. |
| `s.probe_moeglich()` | liefert `moeglich` und alle Gründe (`.gruende`, `.text`) | nichts, kein Geräteaufruf |
| `with s.probe(amplitude_v, offset_v=0.0) as status:` | Probe für die Dauer des Blocks; Ende, Ausnahme und Strg+C stoppen sie | Generator ein, danach Stopp mit Zurücklesen „Generator aus“. Gesperrt (`ProbeGesperrt`, Gerät unberührt), solange eine Bedingung unten verletzt ist. |
| `s.probe_start(amplitude_v, *, offset_v=0.0, signalform=None, einschwingzeit_s=None, von_hz=None, bis_hz=None, timeout_s=60.0)`, `s.probe_stopp()` | Start und Stopp ohne `with` (`probe` benutzt beide); dieselben Sperren, Stopp ist idempotent | wie `with s.probe`; gesperrt, solange die Amplitudengrenze fehlt |
| `s.probe_status` | Phase und Aussteuerung live | liest die Aussteuerung (`GetSignalAmplitudes`), nur lesend |

Gesperrt (`ProbeGesperrt`), wenn eines zutrifft: keine Amplitudengrenze konfiguriert (O16 offen); Amplitude plus Betrag des Offsets über der Grenze (die Grenze darf höchstens 10 V betragen); Betriebssperre nicht gehalten; Einstellungen nicht gesetzt; kein Messpunkt; keine Laserprüfung oder Laserprüfung lehnt den Punkt ab (Laserregeln offen); Durchgang aktiv. Der Software-Stand (`git_dirty`) gehört seit dem Sperren-Umbau (S-04) nicht mehr dazu. Die Entscheidungen vom 21. Dezember 2026 zur Grenze ohne Standardwert (S-40) und zum Entfall der Laserprüfung (S-41) sind noch nicht umgesetzt; bis dahin bleibt die Probe im Code gesperrt.

Während der Probe werden Durchgänge, `setze_einstellungen` und das Lesen der Einstellungen abgelehnt. Das Trennen stoppt die Probe zuerst. Scheitert der Stopp, steht die Phase `fehler` (Alarm, die Probe bleibt aktiv); dann in PSV den Generator prüfen. Stirbt der Prozess vor dem Ende des Stoppwegs, kann der Generator weiter ausgeben (am Gerät unbestätigt). Das Messprotokoll trägt das Feld `anregung` im nächsten Messprotokoll derselben Verbindung.

In der Oberfläche liegt die Anregungsleiste am unteren Rand des Reiters „Einstellungen“ (M10, Review und Design-Abnahme erledigt, am Gerät unbestätigt). Laut freigegebenem Design-Brief (UI-18 bis UI-30) ist der Start gesperrt, solange `probe_moeglich()` nicht alle Bedingungen erfüllt; die Leiste listet jede Bedingung mit Häkchen oder Kreuz und dem Grund. Der Start-Knopf trägt den Text „Anregung starten (Laser fährt, Laser an)“. Stopp ist in jedem Zustand bedienbar (auch mit Esc). Ein Tastaturkürzel zum Starten gibt es nicht.

# Messen ohne Person (R-081)

Das Skript kann gegen die echte PSV messen. Das ist die Funktion, bei der der Aufbau am Messrechner und das Skript allein für die Sicherheit sorgen, weil niemand zuschaut. **Es ist nur im Simulator und gegen eine COM-Attrappe getestet. Am Gerät ist nichts bestätigt, und eine echte Messung (Scan) lief am Gerät noch nie.** Die Schritte für den Test am Messrechner stehen in `software/docs/pruefanleitung_skript_messen.md`; bestanden ist ein Schritt erst, wenn der Verfasser ihn bestätigt hat.

Ohne erklärte Anregung wird nur mit **Generator aus** gemessen. Die Anregung im Messweg (nächster Abschnitt) ist nur mit ausdrücklicher Erklärung in der Freigabe möglich. Laser und Messpunkt setzt die Software nie.

Seit dem Sperren-Umbau vom 21. Dezember 2026 (S-04, S-06, ADR-052) gibt es zwei Wege zum Messen, und kein Trockenlauf ist Pflicht:

```python
from ldv_automation.skript import oeffne, SkriptFreigabe

# Weg 1: direkt in der Betriebsart Messen starten (nur mit psv=True)
with oeffne(messdaten=Path("D:/Messdaten"), psv=True,
            betriebsart=Betriebsart.MESSEN) as s:
    s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)  # Zeitlimit ist Pflicht
    bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft"))

# Weg 2: aus dem Trockenlauf wechseln (ein Trockenlauf vorher ist freiwillig)
with oeffne(messdaten=Path("D:/Messdaten"), psv=True,
            betriebsart=Betriebsart.TROCKENLAUF) as s:
    s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)
    bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft"))
```

| Baustein | Was er verlangt oder tut |
|---|---|
| `SkriptFreigabe(aufbau_geprueft=True, bemerkung=None)` | Ausdrückliche Erklärung des Skripts, dass Prüfling, Lagerung, Anregung und Laser geprüft sind. Die Verantwortung trägt, wer das Skript schreibt und startet. `aufbau_geprueft` hat keinen Standardwert, gültig ist nur `True`. Die `bemerkung` (höchstens 500 Zeichen) steht im Protokoll. Es gibt keinen Konfigurationsschalter und keine Abfrage an der Konsole. Die weiteren Felder `anregung_erlaubt` und `anregung_amplitude_max_v` stehen im nächsten Abschnitt. |
| Gültigkeit der Freigabe | Sie gilt für einen Durchgang (Einmalverbrauch). Sie erlischt am Durchgangsende, beim Laden oder Zurücksetzen der Warteschlange und bei jeder Änderung der ersten Messung. Jeder Aufruf von `messen` braucht eine neue. |
| Zeitlimit | Jede wartende Messung braucht `zeitlimit_s`. Das Standard-Zeitlimit zählt hier nicht. Fehlt es, kommt `MessenGesperrt`. Die Steuerung prüft es je Messung noch einmal (auch bei nachträglich geänderten Einträgen) und verweigert sonst den Scan (Abbruch). |
| Trockenlauf | Keine Pflicht mehr. Der Trockenlauf der ersten Messung ist freiwillig und prüft nur die Eingaben vorab; ohne ihn greifen nur die Prüfungen je Messung, und Fehler zeigen sich erst im Scan. |
| Freischaltbedingungen | Neun Grundbedingungen (vorher zwölf): Freigabe vorhanden, erste Messung unverändert, Verbindung, Gerät gestoppt, `SuppressMessagesForAutomation`, Messdaten-Ordner geeignet und beschreibbar, Betriebssperre gehalten, keine Probe, kein Durchgang. Dazu kommt die Bedingung `anregung_gedeckt` (jede wartende Messung mit Anregung ist durch die Freigabe gedeckt; ohne Anregung immer erfüllt), im Code also zehn Einträge. Entfallen sind der bekannte Git-Hash, `git_dirty = False` und der Trockenlauf der ersten Messung. Fehlt eine Bedingung, wirft `FreigabeAbgelehnt` mit jeder fehlenden im Text, und die Freigabe wird entzogen. Die Bedingungen werden nur beim Start des Durchgangs geprüft, auch beim Direktstart in Messen; ein späterer Gerätezustand wird nicht überwacht. |
| Git-Stand | Keine Bedingung mehr. `git_hash` und `git_dirty` (auch unbekannt) stehen nur als Hinweis im Messprotokoll (`einschraenkungen`, Feld `skript_freigabe`). |
| Generatorprüfung | Vor jedem Scan **ohne** erklärte Anregung liest die Steuerung den Generatorstand. Nur „aus“ erlaubt den Scan, weil `ScanEx` einen in der `.set` aktiven Generator selbst starten würde. Aktiv, `GeneratorsOn`, mehr als ein Generator oder nicht lesbar: verweigert, Durchgang abgebrochen. Der Offset des Generators ist im Einstellungsstand nicht lesbar und geht in diese Prüfung nicht ein. Messungen mit erklärter Anregung gehen den Weg im nächsten Abschnitt. |
| Betriebsart | Weg 2: Wechsel von Trockenlauf nach Messen unter der gehaltenen Betriebssperre (erneutes Verbinden). Weg 1: kein Wechsel, die Sitzung ist von Anfang an in Messen und an den Skriptbetrieb gebunden; ohne `freigabe=` bleibt `MessenGesperrt`. Bis zum Start eines Durchgangs ist an der PSV nichts verändert. Die Oberfläche und die Kommandozeile starten weiter nie in Messen. |
| Prüfung an zwei Stellen | Sitzung und Steuerung prüfen unabhängig, die Steuerung im Geräte-Thread kurz vor dem Start ein zweites Mal. Lehnt sie ab, ist die Freigabe trotzdem verbraucht; das Skript erfährt es über `SkriptFehler("Start verworfen: …")` und das Ereignis `befehl_verworfen`. |

**Politik beim Messen.** Ohne eigene `politik` gilt `STANDARD_POLITIK_MESSEN`: bei einem Fehler abbrechen, nie mit belegtem Gerät stehen bleiben; am Pausenpunkt anhalten. `FehlerPolitik.WIEDERHOLEN` ist wählbar, aber höchstens zweimal je Messung (ein größerer Wert wirft schon beim Anlegen der `Politik` einen `ValueError`) und nur bei den Fehlerarten `geraet`, `zeitlimit` und `keine_datei`. Die Sicherheitsarten (`geraet_unklar`, `geraet_nicht_bereit`, `verweigert`, `abweichung`, `abgleich`) werden nie wiederholt, dann bricht der Durchgang ab. Nach der Obergrenze folgt Abbruch, `DurchgangFehlgeschlagen` und eine Benachrichtigung. Bei `UEBERSPRINGEN` und `ANHALTEN` wartet der Durchgang dagegen auf eine Entscheidung (`EntscheidungNoetig`); das Gerät bleibt belegt, bis das Skript `bestaetige()` oder `brich_ab()` wählt oder das `with` verlässt (dann wird der Durchgang abgebrochen). Am Pausenpunkt gilt `ANHALTEN`, solange das Skript nicht selbst bestätigt oder `PausenPolitik.BESTAETIGEN` setzt. Die Wiederholungszählung hängt an der Messung; wer eine Messung entfernt und neu anlegt, beginnt bei null. Bei `geraet_unklar` bleibt die Betriebssperre verwaist; dann zuerst die PSV am Gerät prüfen.

**Probelauf im Simulator.** Mit `freigabe=...` gelten die Standardpolitik und die Zeitlimit-Pflicht auch dort; die Freigabe selbst wird dort nicht gebraucht und nicht verbraucht. So lässt sich dasselbe Skript vorher durchspielen. Die Generatorprüfung und die nachträglichen Änderungen prüft der Simulator nicht; sie greifen nur am echten Gerät. Eine Messung mit Anregung lehnt der Simulator-Probelauf bewusst ab (nur der Trockenlauf prüft die Eingaben).

**Grenzen.** Die Freigabe schützt vor Versehen, nicht vor Absicht. Wer `s.sitzung` anspricht oder den Quelltext ändert, umgeht sie. Ohne Pflicht-Trockenlauf prüft niemand die Eingaben der Messreihe vorab; für alle Messungen greifen nur die Prüfungen je Messung. Ein unbekannter oder lokal geänderter Git-Stand blockiert nichts; wer ein Messprotokoll auswertet, muss den Hinweis selbst lesen. Ob die Laserregeln auch für den Scan selbst gelten, ist offen; deshalb vor dem ersten Test am Gerät die Freigabe des Aufbaus durch die Verantwortlichen einholen.

## Anregung im Messweg (neu, A5-3, S-42, ADR-051)

**Nur im Simulator und gegen eine COM-Attrappe getestet, am Gerät nicht bestätigt; die Re-Reviews zu A5-3 sind abgeschlossen (Freigabe nach der dritten Korrekturrunde).** Das Modell, dass `ScanEx` einen mit `Generator.Active = True` aktiven Generator selbst startet und am Scanende abschaltet (Handbuch, Annahme), ist am Gerät ungeprüft.

```python
freigabe = SkriptFreigabe(
    aufbau_geprueft=True,
    anregung_erlaubt=True,          # ausdrückliche Erklärung, kein Standard
    anregung_amplitude_max_v=2.0,   # Pflichtgrenze in V, kein Standard, höchstens 10 V (Beispielwert)
)
s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0,
          parameter={"generator.amplitude_v": 1.0, "generator.offset_v": 0.0})
bericht = s.messen(freigabe=freigabe)
```

| Baustein | Was er verlangt oder tut |
|---|---|
| `SkriptFreigabe(anregung_erlaubt=True, anregung_amplitude_max_v=<V>)` | Ausdrückliche Erklärung der Anregung. `anregung_amplitude_max_v` ist Pflicht ohne Standardwert: endlich, größer 0 und höchstens 10 V (kein `bool`), sonst `ValueError`. Ein Wert ohne `anregung_erlaubt=True` ist ebenfalls ein `ValueError`. Ohne Erklärung wird jede Messung mit `generator.*` abgelehnt. |
| Feste Obergrenze 10 V | Konstante `AMPLITUDE_OBERGRENZE_V`, nicht konfigurierbar. Ein höherer Wert in der Freigabe oder in `generator_amplitude_max_v` der Konfigurationsdatei ist ein Fehler. Ist die Konfigurationsgrenze gesetzt, gilt das Minimum aus beiden. |
| Parameter der Messung | `generator.amplitude_v` (V, größer 0) und `generator.offset_v` (V, ausdrücklich angeben, auch 0.0) sind Pflicht; `generator.signalform` und `generator.einschwingzeit_s` sind optional. Weitere `generator.*`-Schlüssel sind im Messweg nicht setzbar. Der Frequenzbereich wird über die Einstellungen (`fft.*`) festgelegt. Die vier Schlüssel stehen nicht in `s.parameter`. Die Werte überschreiben die der `.set`, weil das Skript sie nach dem Laden ausdrücklich setzt. |
| Grenze | Amplitude plus Betrag des Offsets höchstens die Grenze, auch am zurückgelesenen Wert. |
| Ablauf je Messung | `.set` laden und übrige Parameter setzen, dann das Anregungsfenster öffnen, den Generator lesen (genau ein Generator, `GeneratorsOn` als aus gelesen), `Active = True` samt Amplitude und Offset schreiben, frisch zurücklesen und erst dann `ScanEx` starten. Weicht das Rücklesen ab, gibt es keinen Scan (Fehlerart `abweichung`). Die Software ruft nie `GeneratorsOn = True`, nie `Start(Continuous)`, nie Laser oder Messpunkt. |
| Nachlauf auf jedem Ausgang | Bei Fehler, Abbruch, Zeitlimit, Strg+C und Ausnahme: `Stop`, Generator als aus bestätigen (nötigenfalls abschalten), Gerät als gestoppt bestätigen, Fenster schließen. Ist das nicht bestätigt, oder hängt bzw. fehlt das Gerät, endet die Messung in Gerät unklar mit Alarmmeldung; dann die PSV am Gerät prüfen. Strg+C im Nachlauf mit nicht bestätigtem Generator endet ebenfalls in Gerät unklar (Stand des Codes; die Korrekturrunde ist noch nicht re-geprüft). Wurde das „aus“ trotz Unterbrechung bestätigt, wird die Unterbrechung nur weitergereicht. |
| Trennen und Gerätetausch | Werden während einer laufenden Messung verworfen (die Zustandsprüfung kommt zuerst); Scan und Anregungsfenster bleiben unberührt. |
| Nach der Messung | `Generator.Active` bleibt `True`. Eine spätere Messung ohne Anregung und ohne `.set` wird von der Generatorprüfung verweigert; eine `.set` setzt die Werte beim Laden zurück. Die Einschwingzeit zählt zum Zeitlimit der Messung. |
| Trockenlauf | Prüft nur die Eingaben (Schlüssel, Pflichtwerte, Wertebereiche); er greift nie auf den Generator zu. |
| Ohne Freigabe | In der Oberfläche und im Simulator-Probelauf ist jede Messung mit `generator.*` eine Vorprüfungsablehnung; die Oberfläche bleibt unverändert (Generatorwarnung im Startdialog, kein Verweigern). |
| Protokoll | Optionales Feld `messanregung` (Soll, Ist vor dem Scan, Grenzen, Hinweise, Nachlauf); `skript_freigabe` nennt zusätzlich `anregung_erlaubt` und `anregung_amplitude_max_v`. |

Verstärker und Abschlussimpedanz sind per COM nicht lesbar; die Spannung am Prüfling kann vom eingestellten Wert abweichen. Am Gerät offen: ob `Active` per COM schreibbar ist, ob der Offset lesbar und stabil ist, ob `ScanEx` den Generator mit der geschriebenen Amplitude startet und am Scanende abschaltet, ob PSV Werte still begrenzt, das Verhalten bei Abbruch und Zeitlimit und die Spannung am Ausgang. Die Prüfanleitung (Abschnitt „Anregung im Messweg“) sieht drei Stufen vor: Trockenlauf, nur lesend, messend; der erste Lauf mit getrenntem Shaker oder Verstärker aus.

# Benachrichtigung (neu, R-025)

Die Software meldet Ereignisse eines Durchgangs per E-Mail an Daniel und Florian über das auf dem Messrechner angemeldete klassische Outlook. Das „neue Outlook“ hat keine COM-Schnittstelle und geht nicht. Webex ist zurückgestellt (W2 offen). **Am Gerät unbestätigt** (Gerätetest C8).

Eingeschaltet wird sie in der Konfiguration des Messrechners: `email_kanal` (`"aus"` als Standard, `"outlook"`, `"attrappe"` nur für Tests), `benachrichtigung_datei` (Pfad der Adressbuchdatei, Pflicht bei eingeschaltetem Kanal) und `benachrichtigung_frist_s` (Frist je Zustellung, Standard 30 s; der Wert ist eine unbelegte Annahme). Die Adressen stehen nur in der Adressbuchdatei `benachrichtigung.json` auf dem Messrechner, nie im Repository, in der Konfiguration oder im Protokoll.

Anlässe, je Ereignis eine Nachricht: Messung fertig, Messung fehlgeschlagen (mit und ohne Überspringen), Messung abgebrochen, Pausenpunkt erreicht, Durchgang abgeschlossen oder abgebrochen, Gerätezustand unklar, Testnachricht. Trockenläufe senden nie. Der Inhalt ist nur Messungsname, Ereignis, Uhrzeit und Durchgangsname, keine Pfade und keine Messdaten.

| Python-Aufruf | Was es tut |
|---|---|
| `s.benachrichtige_an("Daniel")` | wählt Empfänger aus dem Adressbuch (nur Namen, sonst `ValueError`); gilt nur für die Sitzung |
| `s.benachrichtige_standard()` | wieder die Standardempfänger |
| `s.benachrichtige_aus()` | in dieser Sitzung keine Nachrichten |
| `s.sende_testnachricht()` | schickt eine Testnachricht und wartet auf das Ergebnis je Empfänger |
| `s.zustellungen()` | liest die Ergebnisse (`uebergeben`, `fehler`, `zeitlimit`, `verworfen`) |

`uebergeben` heißt nur, dass die Nachricht an Outlook übergeben wurde, nicht dass sie angekommen ist. Zustellfehler halten die Messung nie an. Ein Skript bricht beim Öffnen mit `AdressbuchFehler` ab, wenn das Adressbuch fehlt oder ungültig ist; die Oberfläche startet dann trotzdem und misst ohne Benachrichtigung.

In der Oberfläche gibt es in der Statuszeile einen Chip (Symbol und Wort, Volltext als Tooltip) und einen Dialog zur Empfängerwahl. Der Dialog zeigt die Empfänger aus dem Adressbuch als Kontrollkästchen (nur Namen), den Kanalstatus, eine Testnachricht an alle gewählten Empfänger und die letzten Zustellungen (höchstens 20). „Als Standard speichern“ schreibt nur die Namen; ohne diesen Knopf gilt die Auswahl nur für die Sitzung. Der Startdialog „Durchgang starten“ zeigt eine Zeile zur Benachrichtigung, ein Hinweisband meldet Zustellfehler. Sichtprüfung am Messrechner (Symbole, 125 % Systemschrift) und Outlook-Versand stehen aus.

# Warnung bei mehreren PSV-Prozessen (neu, R-002)

Vor dem Start eines Durchgangs zählt die Software die Prozesse mit dem Bildnamen der PSV (Konfiguration `psv_prozessname`, Standard `PSV.exe`). Laufen mehr als einer, erscheint eine Warnung mit allen Prozess-IDs, und die IDs stehen im Messprotokoll (Feld `psv_prozesse`). Es ist nur eine Warnung, der Start bleibt möglich. Läuft gar keiner mit diesem Namen, kommt ein milder Hinweis, den Prozessnamen zu prüfen. Kann die Liste nicht gelesen werden, steht das so da und nicht „0 Prozesse“. Die Prüfung gilt nur für die echte PSV, im Simulator entfällt sie. Sie liest mit dem Windows-Werkzeug `tasklist` und greift nicht auf die PSV zu. **Am Messrechner nicht bestätigt:** Ob der Prozess dort `PSV.exe` heißt und `tasklist` unter dem erwarteten Pfad läuft, ist offen. Sichtprüfung der Warnzeile bei 125 % Systemschrift steht aus.

# Abgleich der Frequenzachse (neu, R-024)

Nach jedem Scan, der von selbst endet (Messungsstatus `fertig`), liest die Software den FFT-Kopf der Messdatei (`.svd`) und vergleicht ihn mit dem Einstellungsstand, der vor dem Scan gelesen wurde. Die Linienzahl muss exakt übereinstimmen, die Frequenzauflösung Δf relativ innerhalb `achse_rtol` (Standard 1e-6, `AblaufKonfiguration.achse_rtol`; in der Konfigurationsdatei des Messrechners nicht einstellbar). Die Bandbreite der Datei wird nur mitprotokolliert. Der Abgleich ist rein informativ: Er ändert nie den Status einer Messung oder den Ablauf, und jede Ausnahme beim Lesen der Datei wird zu „nicht prüfbar“. Ein eigener Skriptaufruf dafür existiert nicht; er läuft bei jeder Skript-Messung (`messen(freigabe=...)`) und in der Oberfläche automatisch.

| Ergebnis | Meldung (Ereignis) | Bedeutung |
|---|---|---|
| `geprueft` | „Achse geprüft“ (`achse_geprueft`) | Linienzahl und Δf stimmen |
| `abweichung` | „Achse weicht von der Einstellung ab: …“ (`achse_warnung`, in der Oberfläche mit „Warnung:“) | Soll, Datei und relative Abweichung stehen im Text |
| `nicht_pruefbar` | „Achse nicht prüfbar: <Grund>“ (`achse_hinweis`, ohne „Warnung:“) | z. B. Soll oder Datei nicht lesbar, Startfrequenz ungleich 0 (Zoom-FFT) |

Das Skript sieht das Ergebnis über das Ereignis (`bei_ereignis`) und im Messprotokoll im optionalen Feld `achsenabgleich` (`status`, `vermerk`, `soll`, `ist`, `abweichung_rel`, `toleranz_rel`, `hinweis`; `DurchgangBericht.lese_messprotokolle()`). Kein Abgleich (Feld und Ereignisse fehlen) gibt es im Trockenlauf, bei Fehler, Abbruch oder fehlender Messdatei. Im Simulator entsteht keine `.svd`; dort lautet das Ergebnis immer „nicht prüfbar (Messdatei nicht lesbar)“. Das ist erwartet und kein Befund. Als Soll dient Bandbreite durch Linienzahl; der PSV-Wert `SampleResolution` wird nur mitgeschrieben, nicht beurteilt, weil seine Einheit am Gerät unbestätigt ist. **Am Gerät nicht bestätigt:** Prüfanleitung `software/docs/achsenabgleich.md` (Schritte 0 bis 5), insbesondere ob eine echte `.svd` nach dem Scanende lesbar ist und wie sich der Fall „Abweichung“ am echten Gerät verhält.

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
| `FehlerPolitik.UEBERSPRINGEN` | entspricht dem Kästchen „bei Fehler überspringen“ (R-019): gewöhnliche Messfehler auslassen, mit der nächsten weitermachen; Sicherheitsfälle halten weiter an |
| `FehlerPolitik.WIEDERHOLEN` | höchstens `max_wiederholungen` je Messung (1 bis 2, Pflicht; ein größerer Wert wirft `ValueError`), danach Abbruch |
| `STANDARD_POLITIK_MESSEN` | Standard von `messen(freigabe=...)`: bei Fehler abbrechen, am Pausenpunkt anhalten |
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
| `MessenGesperrt` | Messen gegen die PSV ohne `freigabe`, oder eine wartende Messung ohne `zeitlimit_s` | Freigabe übergeben und Zeitlimit setzen, sonst `trockenlauf` verwenden |
| `FreigabeAbgelehnt` | eine Freischaltbedingung fehlt (z. B. keine Verbindung, Gerät nicht gestoppt, Betriebssperre nicht gehalten, Messung mit Anregung nicht durch die Freigabe gedeckt); der Text nennt jede einzeln. Trockenlauf und Git-Stand gehören nicht mehr dazu | Bedingung beheben, mit neuer Freigabe erneut aufrufen |
| `ValueError` bei `SkriptFreigabe(anregung_erlaubt=True, …)` | Pflichtgrenze `anregung_amplitude_max_v` fehlt oder liegt nicht in (0; 10] V, oder ein Wert steht ohne `anregung_erlaubt=True` | Grenze ausdrücklich angeben, höchstens 10 V; es gibt keinen Standardwert |
| Messung mit `generator.*` abgelehnt (Fehlerart `vorpruefung` bzw. `verweigert`; der Text nennt den Grund) | Anregung nicht erklärt, Pflichtwert `generator.offset_v` oder `generator.amplitude_v` fehlt, nicht setzbarer `generator.*`-Schlüssel, Amplitude plus Betrag des Offsets über der Grenze, mehr als ein Generator oder `GeneratorsOn` schon an | Freigabe und Parameter der Messung korrigieren; im Simulator-Probelauf ist Anregung immer abgelehnt |
| Messung endet mit `abweichung` vor dem Scan (Messanregung) | das Zurücklesen von Generator oder Offset weicht vom Soll ab (auch `Active`, Signalform) | PSV am Gerät ansehen, Meldung wörtlich notieren; es wurde nicht gescannt |
| Gerät unklar mit Meldung „Messanregung: … Generator nicht als aus bestätigt“ | der Nachlauf konnte „Generator aus“ nicht bestätigen oder das Gerät hing | **PSV am Gerät prüfen** (Generator und Verstärker), vorher kein weiterer Zugriff; Betriebssperre bleibt verwaist |
| `Entscheidung nötig (Fehler): …` oder `(Pausenpunkt)` (`EntscheidungNoetig`) | Politik ANHALTEN, Durchgang steht | Politik setzen oder über `e.durchgang` entscheiden |
| `Durchgang nicht vollständig (Ergebnis: …)` (`DurchgangFehlgeschlagen`) | Abbruch oder Fehler, kein stiller Erfolg | `e.bericht` und Protokolle ansehen |
| `GeraetUnklar` | Gerätezustand unklar | PSV am Gerät prüfen, vorher kein weiterer Zugriff |
| `Start nicht möglich: keine wartende Messung` | Warteschlange leer, nur Pausenpunkte oder alles abgearbeitet | Messung anlegen oder `s.zuruecksetzen()` |
| `Messdaten-Ordner ungeeignet: Ordner existiert nicht` | Ordner fehlt | Ordner anlegen |
| `EinstellungenFehlgeschlagen` (`status="abgelehnt"` u. a.) | Einstellungen nicht oder nur teilweise gesetzt: Durchgang läuft, Gerät nicht „gestoppt“ oder Ist weicht vom Soll ab | Durchgang abwarten, Messung stoppen, dann neu setzen; `e.ergebnis` ansehen |
| `Achse nicht prüfbar: …` (Ereignis `achse_hinweis`, keine Ausnahme) | Abgleich der Frequenzachse nicht möglich, Messung bleibt gültig | Im Simulator erwartet (keine `.svd`); am Gerät Datei, Startfrequenz und Meldungstext prüfen |
| `Achse weicht von der Einstellung ab: …` (Ereignis `achse_warnung`, keine Ausnahme) | Linienzahl oder Δf der Datei weichen von der Einstellung ab | Meldung wörtlich notieren, Einstellung und Datei prüfen; die Messung wird nicht angehalten |
| `ProbeGesperrt` | Probe-Anregung gesperrt, Gerät unberührt; `e.code` und `e.status` nennen den Grund | Grund aus `s.probe_moeglich().text` beheben. Ohne Amplitudengrenze in der Konfiguration (O16) und ohne Laserprüfung bleibt die Probe gesperrt. |

Nach Ende des Skripts verbindet sich die Oberfläche nicht von selbst. Dort „Verbinden“ drücken.

# Protokoll

Der Durchgangsordner (`bericht.ordner`, unter dem Messdaten-Ordner) enthält je Messung eine `*.protokoll.json`. Ein Skriptlauf trägt dort `quelle: "skript"` und unter `skript` Pfad und `sha256` der Skriptdatei; bei der Oberfläche steht `quelle: "oberflaeche"`. Dieselben Angaben stehen im Ereignis `durchgang_start`.

Das Messprotokoll hat jetzt Schema 4 (Schema 2 und 3 bleiben lesbar). Neu sind das optionale Feld `einstellungen` (zuletzt gesetzte Einstellungen mit Soll und Ist; maßgeblich ist `einstellungen_ist`), `einstellungsdatei` mit `quelle` (`set` oder `neu`; bei einer Messung ohne `.set` ohne Pfad und SHA-256) und `anregung` (Proben der Verbindung). Dazu kommen optional `psv_prozesse` (Prozessname und PIDs, nur echte PSV), `skript_freigabe` (Erklärung, Bemerkung, Git-Hash und -Stand als Hinweis, Durchgang des Trockenlaufs nur falls vorher ein Trockenlauf lief, sonst `null`, Wiederholungsgrenze, `anregung_erlaubt` und `anregung_amplitude_max_v`; nur bei echter Messung aus dem Skript), `messanregung` (A5-3: Soll, Ist vor dem Scan, Grenzen, Hinweise, Nachlauf; nur bei Messungen mit Anregung aus dem Skript) und `achsenabgleich` (Ergebnis des Achsenabgleichs, R-024; nur nach einem erfolgreichen echten Scan). Ein unbekannter oder lokal geänderter Git-Stand erscheint seit S-04 als Text in `einschraenkungen` des Messprotokolls und sperrt nichts. `schema_version` bleibt 4.

# Geplant (Gesamtplan Software, Stand 17. Dezember 2026, Anregung im Messweg nachgeführt am 21. Dezember 2026)

Nichts in diesem Abschnitt ist umgesetzt, solange es nicht in „Stand je Funktion“ so steht. Der Gesamtplan enthält keine Kalenderdaten; Aufwände sind nicht geschätzt. Seit dem 10. Dezember sind die Pakete A3 (Integration), A4 (Fehlerverhalten), A5 (Messen ohne Person), A6 (Benachrichtigung), A7 (kleine Befunde), A8 (R-024 Achsenabgleich) sowie R-002 und R-026 umgesetzt, am 21. Dezember 2026 kamen der Sperren-Umbau (S-04, S-06) und A5-3 (Anregung im Messweg) dazu, alle nur gegen Simulator oder Attrappe. Offen sind:

| Paket | Inhalt | Voraussetzung |
|---|---|---|
| A5-3 Korrekturrunde | Anregung im Messweg ist umgesetzt (Simulator, COM-Attrappe); Re-Reviews abgeschlossen (Freigabe nach der dritten Korrekturrunde). Laser und Messpunkt setzt die Software weiter nie. | Gerätetest C7 |
| S-40, S-41 Probe-Anregung | Entscheidungen getroffen (Pflichtwert ohne Standard bis höchstens 10 V; Laserprüfung der Probe entfällt), noch nicht umgesetzt; bis dahin bleibt die Probe im Code gesperrt | eigenes Paket nach Freigabe |
| S-04 und Trockenlauf in der Oberfläche | Der Git-Stand ist auch in der Oberfläche nur noch Hinweis. Auch der Trockenlauf der ersten Messung ist in der Oberfläche keine Voraussetzung mehr (vier Voraussetzungen; Entscheidung 2026-12-22, GUI-TL-1, ADR-052) | erledigt |
| W2 Webex | Webex als zweiter Benachrichtigungskanal | Klärung durch den Verfasser |
| Gerätetests (nur mit dem Verfasser am Messrechner) | C1 Lesecheck M0 (klärt den Vibrometerweg), C2 Skript-Wettlauf FL1 bis FL4, C3 M4b-Punkte 3.1 bis 3.5, C4 M7 Schreiben am Messrechner, C5 Sichtprüfung der Einstellungsseite, C6 Probe-Anregung am Gerät (M11), C7 echte Messungen einschließlich Messen aus dem Skript (R-081) und Anregung im Messweg (A5-3, drei Stufen: Trockenlauf, nur lesend, messend), C8 Outlook-Versand, Prüfliste Block E (R-024 Achsenabgleich, `achsenabgleich.md`) | C6 erst nach O16 und Laserregeln: kleinste Amplitude, Shaker getrennt. Kein Test gilt als bestanden, bevor der Verfasser ihn bestätigt hat. |
| Abschluss | Gesamtregression, Nachverfolgungsmatrix nachziehen, Thesis-Kapitel, Software-Freeze (Git-Stand im Protokoll) | – |

Offene Entscheidungen von außen:

| Offen | Blockiert | Wer |
|---|---|---|
| O16 Amplitudengrenzen (Amplitude allein oder zusammen mit dem Offset; Wert) | Gerätetest C6 und die Konfigurationsgrenze der Probe. Im Messweg gibt das Skript die Grenze je Freigabe an (Pflicht, ohne Standardwert, höchstens 10 V, Amplitude plus Betrag des Offsets); welche Werte die Betreuer vorgeben, ist weiter offen | Daniel, Florian |
| Laserregeln: konkrete Liste, welche Laserbefehle unter welchen Bedingungen zulässig sind | Laser in der Probe-Anregung (bis dahin gesperrt). Die Software setzt Laser und Messpunkt weiter nie (auch nicht im Messweg); ob die Laserregeln für den Scan selbst gelten, ist offen (Q8; eine Klärung durch die Betreuer ist laut Entscheidung vom 21. Dezember 2026 nicht gewünscht) | Daniel, Florian, Verfasser |
| W2 Webex (Bot oder Webhook, Empfänger, Geheimnis) | Webex-Teil von A6; E-Mail läuft unabhängig | Verfasser |
| Polarität Ref1 („Inv.“) | Fachabnahme der Auswertung | Verfasser |
