<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
---
title: 'Python-Skriptanbindung der PSV: Funktionsliste mit Aufruf und Fundstelle'
---

# Python-Skriptanbindung der PSV: Funktionsliste

**Stand:** 21. Dezember 2026 (nach Sperren-Umbau S-04/S-06 und Paket A5-3, Anregung im Messweg)

Alle Funktionen eines Skripts gehen über ein Sitzungsobjekt `s`, das `oeffne(...)` als `with`-Block liefert (`from ldv_automation.skript import oeffne, SkriptFreigabe`, Betriebsart aus `ldv_automation.sitzung`). Voraussetzungen: PSV läuft im Erfassungsmodus (das Skript startet sie nicht), `SuppressMessagesForAutomation` ist in PSV aktiv, der Messdaten-Ordner existiert, Aufruf mit dem Python der Projektumgebung. Betriebsarten: `Betriebsart.NUR_LESEN` (keine Schreibzugriffe), `Betriebsart.TROCKENLAUF` (Einstellungen setzen, kein Scan), `Betriebsart.MESSEN` (echter Scan; aus dem Skript nur über `messen(freigabe=...)`; seit dem Sperren-Umbau (S-06, ADR-052) darf die Sitzung auch direkt in `MESSEN` starten, nur mit `psv=True`). Ein Trockenlauf der ersten Messung vorher ist keine Pflicht mehr; der Git-Stand sperrt nichts mehr (S-04), er steht nur als Hinweis im Messprotokoll. Ohne `psv=True` läuft alles gegen den Simulator. Fundstellen sind relativ zu `software/src/ldv_automation/`; Zeilennummern gelten für den Stand des Arbeitsbaums vom 21. Dezember 2026 nach Sperren-Umbau und Paket A5-3 (noch nicht committet) und verschieben sich bei weiteren Änderungen. Oberfläche und Skript sind nie gleichzeitig mit der PSV verbunden.

Gerätestatus: **am Gerät bestätigt** sind nur Verbinden, Lesen und Nur lesen (über die Oberfläche am 03.12.), die Trockenläufe (Oberfläche 23.11., Skript 03.12.), die Betriebssperre und die Bandbreite mit Von/Bis. **Simulator getestet** heißt: gegen Simulator oder Attrappe (COM-Fake) der PSV-Schnittstelle getestet, am Gerät nicht bestätigt. Das gilt ausnahmslos für alles Messen aus dem Skript, den Direktstart in `MESSEN` und die Anregung im Messweg: Eine echte Messung (Scan) lief am Gerät noch nie, und kein Gerätetest dazu gilt als bestanden. Die Re-Reviews zu A5-3 sind abgeschlossen (Freigabe nach der dritten Korrekturrunde); am Gerät ist nichts bestätigt.

Der Kurzname für `ziel` ist der Verweis einer Messung (Rückgabe von `s.messung`), ihre UUID oder ein eindeutiger Name.

## 1. Sitzung öffnen und schließen

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Sitzung gegen die echte PSV öffnen (Trockenlauf) | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.TROCKENLAUF) as s:` | `skript.py` → `oeffne` (1818) | am Gerät bestätigt (Trockenlauf aus dem Skript, 03.12.); R-080. Bei `psv=True` ist `betriebsart` Pflicht (sonst `ValueError`). |
| Sitzung gegen die echte PSV direkt in der Betriebsart Messen öffnen (neu, S-06) | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.MESSEN) as s:` | `skript.py` → `oeffne` (1818; `messen_start`, 1921); `sitzung.py` → `Sitzung.__init__` (`messen_start`, 553/555) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt; nur mit `psv=True` (sonst `ValueError`, `skript.py` 1883); gebunden an den Skriptbetrieb (`messen_start` setzt `quelle="skript"` und die Freigabepflicht); gemessen wird trotzdem nur mit `freigabe=`; die Freischaltbedingungen werden erst beim Start des Durchgangs geprüft, nicht beim Öffnen. Oberfläche und Kommandozeile (`__main__.py`, `--betriebsart`) starten weiter nie in `MESSEN` |
| Sitzung gegen die echte PSV nur lesend öffnen | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.NUR_LESEN) as s:` | `skript.py` → `oeffne` (1818) | nur lesend; Nur lesen am Gerät über die Oberfläche bestätigt (03.12.), aus dem Skript nicht eigens |
| Sitzung gegen den Simulator öffnen | `with oeffne(messdaten=Path("D:/Messdaten")) as s:` | `skript.py` → `oeffne` (1818) | umgesetzt (Simulator getestet); ohne Betriebssperre |
| Sitzung mit Konfigurationsdatei des Messrechners öffnen | `with oeffne(messdaten=Path("D:/Messdaten"), konfig=Path("messrechner.json"),`<br>`            psv=True, betriebsart=Betriebsart.TROCKENLAUF) as s:` | `skript.py` → `oeffne` (1818, Parameter `konfig`) | umgesetzt (Simulator getestet); ungültige Datei: `KonfigFehler`; Benachrichtigung und Nachweis-`.set` kommen aus dieser Konfiguration |
| Sitzung schließen (Austritt aus dem `with`) | `# Ende des with-Blocks` | `skript.py` → `SkriptSitzung.__exit__` (927), `_aufraeumen` (942) | am Gerät bestätigt (Trennen, Sperre frei); bricht einen laufenden Durchgang ab, PSV bleibt offen |
| Betriebssperre anzeigen | `python -m ldv_automation sperre` | `__main__.py` → `sperre_befehl` (196) | nur lesend (liest die Sperrdatei, kein COM); Betriebssperre am Gerät bestätigt (R-080) |
| Verwaiste Betriebssperre aufheben | `python -m ldv_automation sperre --aufheben` | `__main__.py` → `sperre_befehl` (196) | nur verwaiste, nie lebende Sperre; vorher PSV prüfen; Betriebssperre am Gerät bestätigt (R-080) |

## 2. Warteschlange

Die Warteschlange liegt nur im Programm. In PSV passiert dabei nichts; die Prüfung gegen die Bandbreitenstufen folgt erst beim Start. Nur wartende Einträge sind änderbar.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Messung anlegen (mit `.set`) | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)` | `skript.py` → `SkriptSitzung.messung` (1408) | Warteschlange nur im Programm; Skript-Trockenlauf am Gerät bestätigt (03.12.); R-080 |
| Messung ohne `.set` anlegen | `m = s.messung("Platte_Mitte")` | `skript.py` → `SkriptSitzung.messung` (1408) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-091); es gilt der aktuelle PSV-Stand |
| Messung mit Dateiname anlegen | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", dateiname="Platte_oben")` | `skript.py` → `SkriptSitzung.messung` (1408, Parameter `dateiname`) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-026); ungültige Namen: `ValueError` |
| Messung mit Parametern anlegen | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", parameter={"fft.linien": 800})` | `skript.py` → `SkriptSitzung.messung` (1408) | Bandbreite als PSV-Stufe mit Von/Bis am Gerät bestätigt (R-011) |
| Pausenpunkt anlegen | `s.pausenpunkt("Sensorkopf umsetzen")` | `skript.py` → `SkriptSitzung.pausenpunkt` (1466) | nur im Programm; Antwort am Pausenpunkt siehe Abschnitt 4 |
| Messparameter ändern (z. B. Mittelung, Linien) | `s.setze_parameter(m, mittelung__anzahl=5)`<br>`s.setze_parameter(m, fft__linien=1600)` | `skript.py` → `SkriptSitzung.setze_parameter` (1472) | Schlüssel mit `__` statt Punkt; Bandbreite mit Von/Bis am Gerät bestätigt (R-011), übrige Parameter Simulator getestet |
| Bandbreite einer Messung setzen | `s.setze_parameter(m, fft__bandbreite_hz=3125.0)` | `skript.py` → `SkriptSitzung.setze_parameter` (1472) | nur eine von der PSV gemeldete Stufe; Von = 0, Bis = Bandbreite; am Gerät bestätigt (R-011) |
| Messparameter zurücknehmen | `s.entferne_parameter(m, "fft.linien", "mittelung.anzahl")` | `skript.py` → `SkriptSitzung.entferne_parameter` (1498) | dann gilt der Wert der `.set`; Simulator getestet |
| Zeitlimit einer Messung setzen | `s.setze_zeitlimit(m, 300.0)` | `skript.py` → `SkriptSitzung.setze_zeitlimit` (1517) | Zeit in s; beim Messen aus dem Skript Pflicht (R-081); Simulator getestet |
| Eintrag entfernen | `s.entferne(m)` | `skript.py` → `SkriptSitzung.entferne` (1522) | nur im Programm; Simulator getestet |
| Eintrag verschieben | `s.verschiebe(m, 0)` | `skript.py` → `SkriptSitzung.verschiebe` (1526) | Position 0-basiert; Simulator getestet |
| Warteschlange ansehen | `for e in s.eintraege(): print(e)` | `skript.py` → `SkriptSitzung.eintraege` (1530) | nur lesend |
| Warteschlange speichern | `s.speichere(Path("D:/Messdaten/serie.warteschlange.json"))` | `skript.py` → `SkriptSitzung.speichere` (1534) | Simulator getestet; `ueberschreiben=True` erlaubt Überschreiben |
| Warteschlange laden | `warnungen = s.lade(Path("D:/Messdaten/serie.warteschlange.json"))` | `skript.py` → `SkriptSitzung.lade` (1538) | ersetzt die aktuelle Warteschlange, gibt Warnungen zurück; Simulator getestet |
| Warteschlange zurücksetzen | `s.zuruecksetzen()` | `skript.py` → `SkriptSitzung.zuruecksetzen` (1542) | alle Einträge wieder wartend (z. B. zwischen Trockenlauf und Messen); Simulator getestet |
| Katalog der änderbaren Parameter | `print(s.parameter)` | `skript.py` → `SkriptSitzung.parameter` (904) | nur lesend; Schlüssel `fft.bandbreite_hz`, `fft.linien`, `mittelung.anzahl`, `mittelung.typ`; die vier Anregungsschlüssel `generator.*` (Abschnitt 6) stehen nicht darin, sondern im `ANREGUNGSKATALOG` |

## 3. Messeinstellungen der PSV (setzen, Katalog, `.set`)

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| PSV-Messeinstellung(en) setzen und zurücklesen | `e = s.setze_einstellungen(fft__bandbreite_hz=3125.0, fft__linien=1600, streng=False)`<br>`if not e.ok: print(e.text())` | `skript.py` → `SkriptSitzung.setze_einstellungen` (1112) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-090); schreibt nur ohne laufenden Durchgang bei Gerätezustand „gestoppt“; Generatorfelder nicht setzbar; Gerätetests M0 und M7 offen |
| Einstellungen als Wörterbuch setzen | `s.setze_einstellungen({"fft.linien": 800, "kanal.2.aktiv": False})` | `skript.py` → `SkriptSitzung.setze_einstellungen` (1112) | wie oben; bei `streng=True` (Standard) Ausnahme `EinstellungenFehlgeschlagen` |
| Katalog der PSV-Einstellungen ansehen | `for k in s.einstellungskatalog: print(k)` | `skript.py` → `SkriptSitzung.einstellungskatalog` (1108); `domaene/einstellungen.py` → `EINSTELLUNGSKATALOG` | nur lesend; 78 Einträge in 9 Reitern (R-090) |
| Einstellungen aus dem Gerät zurücklesen | `s.sitzung.lies_geraete_einstellungen()` | `sitzung.py` → `Sitzung.lies_geraete_einstellungen` (1949), Ergebnis `Sitzung.einstellungs_lesung` (2056) | kein unterstützter Skriptzugriff (nur über `s.sitzung`, Backend der Oberfläche, M4b; `SkriptSitzung` hat dafür keine Methode, die Warnung steht im Docstring von `SkriptSitzung`, `skript.py` 848). Liefert nur die Nummer der Anfrage, das Ergebnis steht danach in `einstellungs_lesung()`; Simulator/Attrappe getestet, am Gerät nicht bestätigt (Gerätetest C3) |
| `.set` laden und Parameter kurz anzeigen | `r = s.lade_set_datei("D:/psv/platte.set")`<br>`print(r.text())` bzw. `print(r.text(voll=True))` | `skript.py` → `SkriptSitzung.lade_set_datei`; Ergebnis `SetLadeErgebnis`, Fehler `SetLadenFehlgeschlagen` (`streng=True`) | umgesetzt (Simulator/Attrappe getestet), **am Gerät nicht bestätigt** (Betriebsartwechsel, `Settings.Load`, Dauer, Generator nach dem Laden; R-080, ADR-053). PSV lädt die Datei, die Werte werden per COM zurückgelesen (nicht aus der Datei). In `NUR_LESEN` wechselt der Aufruf selbst nach `TROCKENLAUF` und die Sitzung bleibt dort (Schreibsperre entfällt); der Gerätezustand muss bekannt GESTOPPT sein, ein unbekannter wird verweigert (fail-closed); kein Wechsel in SIMULATOR/TROCKENLAUF/MESSEN. `streng=False` liefert nur `ok=False` als Ergebnis; ein `SkriptFehler` (Fehler oder Verwerfen im Geräte-Thread beim Warten), `SkriptTimeout` und `ValueError` bleiben Ausnahmen. Ersetzt Messpunkte und 3D-Abgleich; Generator aktiv/unbekannt nur Warnung. Spätere Betriebsartwechsel löschen den Merker „zuletzt geladene .set“ (ADR-036). Details: `skript.md` Abschnitt 9b |
| `.set` laden (Backend, nicht für Skripte) | `s.sitzung.lade_set_datei(Path("D:/psv/platte.set"))` | `sitzung.py` → `Sitzung.lade_set_datei` | kein unterstützter Skriptzugriff, stattdessen `s.lade_set_datei` (Zeile davor); liefert nur die Nummer der Anfrage, umgeht Wechsel und Prüfungen der Hülle |
| `.set` aus PSV speichern | `s.sitzung.speichere_set_datei(Path("D:/psv/stand.set"))` | `sitzung.py` → `Sitzung.speichere_set_datei` (1997) | wie oben, kein unterstützter Skriptzugriff; wartet anders als die beiden anderen auf das Gerät, nur unter dem Messdaten-Ordner, nie überschreibend; `Settings.Save` am Gerät nicht bestätigt (R-091) |
| Nachweis-`.set` je Messung | `# Konfigurationsschlüssel einstellungen_sichern: true` | `ablauf/steuerung.py` (Konfiguration über `konfig.py`) | kein Skriptaufruf, läuft über die Konfiguration; umgesetzt (Simulator getestet), `Settings.Save` am Gerät nicht bestätigt (R-020) |

## 4. Durchgänge starten

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Trockenlauf starten und auf das Ende warten | `bericht = s.trockenlauf(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN), timeout_s=600)` | `skript.py` → `SkriptSitzung.trockenlauf` (1732) | am Gerät bestätigt (Trockenlauf aus dem Skript, 03.12.; R-080); kein Scan; wechselt selbst in Trockenlauf |
| Trockenlauf starten, ohne zu warten | `d = s.starte_trockenlauf()` | `skript.py` → `SkriptSitzung.starte_trockenlauf` (1675) | am Gerät bestätigt (Skript-Trockenlauf); ohne wartende Messung `ValueError`, nichts am Gerät |
| Messung starten und auf das Ende warten | `bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft"))` | `skript.py` → `SkriptSitzung.messen` (1752) | umgesetzt (Simulator/Attrappe getestet), am Gerät nicht bestätigt (R-081, Gerätetest C7); gegen PSV ohne Freigabe `MessenGesperrt`; ohne vorherigen Trockenlauf möglich, auch direkt aus einer in `MESSEN` geöffneten Sitzung (Abschnitt 1); die Steuerung prüft dazu die Bedingungen aus Abschnitt 6 |
| Messung starten, ohne zu warten | `d = s.starte_messung(freigabe=SkriptFreigabe(aufbau_geprueft=True))` | `skript.py` → `SkriptSitzung.starte_messung` (1703) | wie `messen`; Messungen ohne `generator.*` nur bei gelesenem Generator „aus“, Anregung nur nach ausdrücklicher Erklärung in der Freigabe (Abschnitt 6); Laser und Messpunkt setzt die Software nie |
| Politik bei Fehler und Pausenpunkt festlegen | `Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2, pausenpunkt=PausenPolitik.BESTAETIGEN)` | `skript.py` → `Politik` (314), `FehlerPolitik` (289), `PausenPolitik` (304), `STANDARD_POLITIK_MESSEN` (370) | umgesetzt (Simulator getestet; R-019, R-081); `max_wiederholungen` höchstens 2, sonst `ValueError` |

## 5. Eingriffe am Durchgang

`d` ist der `Durchgang`, den `starte_trockenlauf` oder `starte_messung` zurückgibt.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Auf das Ende warten, Pausenpunkte und Fehler nach Politik beantworten | `bericht = d.warte(timeout_s=600)` | `skript.py` → `Durchgang.warte` (630) | Trockenlauf am Gerät bestätigt; wirft `EntscheidungNoetig` bei Politik ANHALTEN |
| Mit Rückrufen warten | `bericht = d.warte(bei_pausenpunkt=lambda a: d.bestaetige(), bei_fehler=lambda a: d.ueberspringe())` | `skript.py` → `Durchgang.warte` (630) | Rückruf läuft je Wartezustand höchstens einmal; Simulator getestet |
| Pausenpunkt bestätigen | `d.bestaetige()` | `skript.py` → `Durchgang.bestaetige` (603) | Simulator getestet; danach folgt die nächste Messung |
| Fehlgeschlagene Messung wiederholen | `d.wiederhole()` | `skript.py` → `Durchgang.wiederhole` (607) | Simulator getestet |
| Fehlgeschlagene Messung überspringen | `d.ueberspringe()` | `skript.py` → `Durchgang.ueberspringe` (611) | Simulator getestet (R-019) |
| Durchgang pausieren und fortsetzen | `d.pausiere()`<br>`d.setze_fort()` | `skript.py` → `Durchgang.pausiere` (591), `Durchgang.setze_fort` (595) | Pause nach der laufenden Messung; Simulator getestet |
| Durchgang abbrechen | `d.brich_ab()` | `skript.py` → `Durchgang.brich_ab` (599) | Stop nur an einem eigenen Scan; im Trockenlauf kein Scan; Strg+C in `warte` bricht ebenfalls ab |
| Zustand abfragen | `print(d.zustand, d.offener_fehler, d.offener_pausenpunkt)`<br>`bild = d.bild` | `skript.py` → `Durchgang.zustand` (569), `offener_fehler` (574), `offener_pausenpunkt` (582), `bild` (564) | nur lesend |

## 6. Messen ohne Person (Freigabe, Direktstart, Anregung im Messweg)

Seit dem Sperren-Umbau (S-04, S-06; ADR-052) und Paket A5-3 (S-42; ADR-051) gilt: Das Skript darf direkt in `MESSEN` starten, ein Trockenlauf der ersten Messung ist keine Pflicht mehr (weder im Skript noch in der Oberfläche, Entscheidung 2026-12-22, GUI-TL-1), und der Git-Stand sperrt nichts (er steht als Hinweis im Messprotokoll). Geblieben sind die Freigabe je Durchgang (`SkriptFreigabe`, Einmalverbrauch), das Pflicht-Zeitlimit je Messung, die Generatorprüfung vor jedem Scan, die Betriebssperre und die Fehlerpolitik. Alles hier ist gegen Simulator und COM-Attrappe getestet und **am Gerät nicht bestätigt**; die Re-Reviews zu A5-3 sind abgeschlossen (Freigabe nach der dritten Korrekturrunde).

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Freigabe für einen Messdurchgang erteilen | `f = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft")`<br>`bericht = s.messen(freigabe=f)` | `ablauf/freigabe.py` → `SkriptFreigabe` (82); Prüfung `skript.py` → `SkriptSitzung._pruefe_messen_erlaubt` (1688) | umgesetzt (Simulator/Attrappe getestet), am Gerät nicht bestätigt (R-081); gilt für **einen** Durchgang (Einmalverbrauch: `sitzung.py` → `Sitzung._verbrauche_skript_freigabe`, 1736); `bemerkung` höchstens 500 Zeichen; nie ohne Entscheidung des Verfassers am Gerät einsetzen |
| Zeitlimit als Pflicht je Messung | `s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)` | `skript.py` → `SkriptSitzung._pruefe_zeitlimits` (1652), aufgerufen von `_starte` (1621) | ohne Zeitlimit `MessenGesperrt` (R-081); am Gerät nicht bestätigt |
| Direkt in `MESSEN` starten und messen (neu, S-06) | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.MESSEN) as s:`<br>`    s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)`<br>`    bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True))` | `skript.py` → `oeffne` (1818; `messen_start`, 1921), `SkriptSitzung._starte` (1606); `sitzung.py` → `Sitzung.__init__` (553/555) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt. Kein Trockenlauf und kein Betriebsartwechsel nötig; ohne `freigabe=` bleibt `MessenGesperrt`. Die Bedingungen (unten) werden nur beim Start des Durchgangs geprüft, ein späterer Gerätezustand wird nicht überwacht |
| Trockenlauf vor dem Messen (freiwillig) | `s.trockenlauf()`<br>`s.zuruecksetzen()`<br>`s.messen(freigabe=f)` | `skript.py` → `SkriptSitzung.trockenlauf` (1732), `zuruecksetzen` (1542) | **keine Pflicht mehr** (S-06); bleibt als Werkzeug, um die Eingaben vorab zu prüfen; Trockenlauf am Gerät bestätigt, das Messen danach nicht |
| Standardpolitik beim Messen | `s.messen(freigabe=f)  # ohne politik: bei Fehler abbrechen` | `skript.py` → `STANDARD_POLITIK_MESSEN` (370) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-081) |
| Freigabe mit erklärter Anregung (neu, A5-3) | `f = SkriptFreigabe(aufbau_geprueft=True,`<br>`                    anregung_erlaubt=True,`<br>`                    anregung_amplitude_max_v=2.0)` | `ablauf/freigabe.py` → `SkriptFreigabe` (82; `__post_init__` 117) | umgesetzt (Simulator/COM-Fake getestet), am Gerät nicht bestätigt. Die Grenze ist Pflicht ohne Standardwert: endlich, größer 0, höchstens 10 V (sonst `ValueError`); ein Wert ohne `anregung_erlaubt=True` ist ebenfalls `ValueError`; ohne Erklärung wird jede Messung mit `generator.*` abgelehnt. Die 2.0 V sind nur ein Beispielwert, kein Vorschlag |
| Feste Obergrenze der Amplitude | `from ldv_automation.domaene.parameter import AMPLITUDE_OBERGRENZE_V  # 10.0` | `domaene/parameter.py` → `AMPLITUDE_OBERGRENZE_V` (31) | Konstante, nicht konfigurierbar; gilt an allen Stellen (`SkriptFreigabe`; `konfig.py` 257, Wert darüber ist `KonfigFehler`; `ablauf/steuerung.py` 346; `ablauf/anregung.py` 428 und 955). Ist `generator_amplitude_max_v` in der Konfiguration gesetzt, gilt das Minimum aus beiden (`ablauf/freigabe.py` → `anregung_grenze_v`, 341) |
| Messung mit Anregung anlegen (neu, A5-3) | `s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0,`<br>`          parameter={"generator.amplitude_v": 1.0, "generator.offset_v": 0.0})`<br>`bericht = s.messen(freigabe=f)` | `skript.py` → `SkriptSitzung.messung` (1408); `domaene/parameter.py` → `ANREGUNGSKATALOG` (329), `trenne_anregung` (397); `ablauf/freigabe.py` → `pruefe_messanregung` (365) | umgesetzt (Simulator/COM-Fake getestet), am Gerät nicht bestätigt. `generator.amplitude_v` und `generator.offset_v` sind Pflicht (Offset ausdrücklich, auch 0.0); `generator.signalform` und `generator.einschwingzeit_s` sind optional; weitere `generator.*`-Schlüssel sind nicht setzbar; der Frequenzbereich geht über `setze_einstellungen` (`fft.*`). Die Schlüssel stehen nicht in `s.parameter`. Amplitude plus Betrag des Offsets höchstens die Grenze. Die Werte überschreiben die der `.set` |
| Ablauf je Messung mit Anregung | `# keine eigene Funktion: läuft in s.messen(freigabe=f) je Messung mit generator.*` | `ablauf/steuerung.py` → `_fuehre_messung_aus` (2598, Aufruf 2721), `_pruefe_messanregung_vorab` (3025), `_bereite_messanregung` (3070); `ablauf/anregung.py` → `Messanregung` (912), `bereite_vor` (986), `pruefe_vor_scan` (1042) | Reihenfolge: `Settings.Load` und übrige Parameter, dann Anregungsfenster öffnen, Generator lesen (genau ein Generator, `GeneratorsOn` als aus gelesen), `Active=True`, Amplitude und Offset schreiben, frisch zurücklesen, `ScanEx`. Weicht das Rücklesen ab: Fehlerart `abweichung`, kein Scan. Die Software ruft nie `GeneratorsOn=True`, nie `Start(Continuous)`, nie Laser oder Messpunkt (diese setzt sie nie, `NIE_KATALOG`). Am Gerät offen u. a.: ob `Active` per COM schreibbar ist, ob der Offset lesbar ist, ob `ScanEx` den Generator startet und beendet |
| Nachlauf der Anregung auf jedem Ausgang | `# automatisch: Stop, Generator aus bestätigen, Fenster schließen` | `ablauf/steuerung.py` → `_beende_messanregung` (3139), `_messanregung_vor_geraetewechsel` (3211), `_unterbrechung_nachlauf` (3220); `ablauf/anregung.py` → `Messanregung.beende` (1093) | auf jedem Austrittspfad (Fehler, Abbruch, Zeitlimit, Strg+C, Ausnahme, Trennen, Gerätetausch); nicht als aus bestätigt, Gerät verloren oder hängend: Gerät unklar (`GeraetUnklar`) und Alarmmeldung, PSV am Gerät prüfen. Trennen und Gerätetausch werden während einer laufenden Messung verworfen (Zustandsprüfung zuerst, `steuerung.py` 2103, 2243). Strg+C im Nachlauf mit nicht bestätigtem Generator endet in Gerät unklar (Stand des Codes; Review der Korrekturrunde steht aus). Nach der Messung bleibt `Generator.Active` auf `True` (ADR-051) |
| Messprotokoll-Feld zur Freigabe lesen | `bericht.lese_messprotokolle()[0]["skript_freigabe"]` | `skript.py` → `DurchgangBericht.lese_messprotokolle` (438) | nur lesend; Feld nur bei echter Messung aus dem Skript; nennt zusätzlich `anregung_erlaubt` und `anregung_amplitude_max_v`; `git_hash` und `git_dirty` stehen dort nur als Hinweis, `trockenlauf_durchgang_id` ist `null`, wenn kein Trockenlauf lief |
| Messprotokoll-Feld zur Anregung lesen (neu) | `bericht.lese_messprotokolle()[0]["messanregung"]` | `skript.py` → `DurchgangBericht.lese_messprotokolle` (438); Schreiben `ablauf/steuerung.py` (3783); Feldbeschreibung `protokoll/messprotokoll.py` (123) | nur lesend; optionales Feld (`schema_version` bleibt 4): `grenze_v`, `obergrenze_v`, `soll`, `hinweise`, `vorlauf` (Rücklesen vor dem Scan), `nachlauf`; fehlt bei Messungen ohne Anregung |
| Git-Stand im Messprotokoll | `bericht.lese_messprotokolle()[0]["einschraenkungen"]` | `ablauf/steuerung.py` (3713 bis 3716) | nur Hinweis, keine Sperre (S-04): bei `git_dirty=True` oder unbekannt steht ein Text in `einschraenkungen`, bei sauberem Stand keiner |

Die Freischaltbedingungen prüfen Sitzung und Steuerung selbst (`ablauf/freigabe.py` → `pruefe_freigabe`, 257; Sitzung: `sitzung.py` → `Sitzung._freigabe_lage`, 1678; Steuerung: `ablauf/steuerung.py` → `_freigabe_lage`, 2921, zweite Prüfung im Geräte-Thread): neun Grundbedingungen (Freigabe vorhanden, erste Messung unverändert, Verbindung, Gerät gestoppt, `SuppressMessagesForAutomation`, Messdaten-Ordner, Betriebssperre gehalten, keine Probe, kein Durchgang; vorher zwölf, entfallen sind `git_hash` bekannt, `git_dirty=False` und Trockenlauf der ersten Messung) plus die Bedingung `anregung_gedeckt` (A5-3; ohne `generator.*` stets erfüllt), zusammen zehn Einträge. Fehlt eine, wirft `ablauf/freigabe.py` → `FreigabeAbgelehnt` (69) mit jeder fehlenden Bedingung. Je Messung gelten außerdem: Zieldatei neu, Pflicht-Zeitlimit und die Generatorprüfung: ohne erklärte Anregung nur gelesenes „aus“ (`ablauf/steuerung.py` → `_generator_verbietet_scan`, 3000), mit Anregung der Ablauf oben. Der Achsenabgleich nach jedem Scan (R-024) läuft automatisch und hat keinen eigenen Skriptaufruf: umgesetzt (Simulator, Fake-Leser getestet), am Gerät nicht bestätigt. Sein Ergebnis steht im Ereignis `achse_*` (über `bei_ereignis`) und im Messprotokollfeld `achsenabgleich` (`ablauf/achsenabgleich.py`).

## 7. Probe-Anregung

Die Probe-Anregung (Generator ein für die Dauer eines Blocks, ohne Messung) ist umgesetzt, aber im Code weiter **gesperrt**, solange `generator_amplitude_max_v` in der Konfiguration keinen Wert hat und keine Laserprüfung eingehängt ist (`ablauf/probe.py` → `probe_moeglich`, 139; sieben Bedingungen, der Git-Stand gehört seit S-04 nicht mehr dazu). Jeder Aufruf, der den Generator einschalten würde, wirft `ProbeGesperrt`, das Gerät bleibt unberührt. Die Entscheidungen zu S-40 (Pflichtwert ohne Standard) und S-41 (Laserprüfung entfällt) sind getroffen, aber noch nicht umgesetzt. Die Anregung im Messweg (Abschnitt 6) ist ein eigener Weg ohne Probe und hängt nicht an dieser Sperre. Hardwaretest (V7) offen.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Messpunkt der Probe wählen | `s.waehle_messpunkt(1)` | `skript.py` → `SkriptSitzung.waehle_messpunkt` (1180) | nur Auswahl der Software, schreibt keinen Messpunkt ins Gerät und schaltet keinen Laser; R-092 |
| Prüfen, ob die Probe möglich ist | `st = s.probe_moeglich()`<br>`print(st.moeglich, st.text)` | `skript.py` → `SkriptSitzung.probe_moeglich` (1195); `ablauf/probe.py` → `ProbeMoeglich` | nur lesend, kein Geräteaufruf; nennt alle Sperrgründe |
| Probe-Anregung für die Dauer eines Blocks | `with s.probe(amplitude_v=0.1, offset_v=0.0) as status:`<br>`    print(status)` | `skript.py` → `SkriptSitzung.probe` (1329) | im Code gesperrt (siehe oben); Ende, Ausnahme und Strg+C stoppen die Probe |
| Probe starten und stoppen ohne `with` | `s.probe_start(0.1, offset_v=0.0)`<br>`s.probe_stopp()` | `skript.py` → `SkriptSitzung.probe_start` (1206), `probe_stopp` (1289) | im Code gesperrt (siehe oben); Stopp ist idempotent |
| Status der Probe lesen | `print(s.probe_status)` | `skript.py` → `SkriptSitzung.probe_status` (1201) | liest die Aussteuerung, nur lesend; Einheit und Kanalreihenfolge am Gerät unbestätigt |

## 8. Benachrichtigung

Eingeschaltet wird sie in der Konfiguration des Messrechners (`email_kanal`, `benachrichtigung_datei`); die Adressen stehen nur in der Adressbuchdatei auf dem Messrechner. Trockenläufe senden nie. Gesamtstatus: umgesetzt (Attrappe getestet), am Gerät nicht bestätigt (R-025, Gerätetest C8); Webex ist zurückgestellt.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Empfänger der Sitzung wählen | `s.benachrichtige_an("Daniel")` | `skript.py` → `SkriptSitzung.benachrichtige_an` (1552) | nur Namen aus dem Adressbuch, sonst `ValueError`; gilt nur für die Sitzung |
| Standardempfänger wieder wählen | `s.benachrichtige_standard()` | `skript.py` → `SkriptSitzung.benachrichtige_standard` (1562) | Standard aus dem Adressbuch |
| Benachrichtigung in der Sitzung ausschalten | `s.benachrichtige_aus()` | `skript.py` → `SkriptSitzung.benachrichtige_aus` (1566) | keine Nachrichten in dieser Sitzung |
| Testnachricht senden | `ergebnisse = s.sende_testnachricht()` | `skript.py` → `SkriptSitzung.sende_testnachricht` (1570) | „übergeben“ heißt nur an Outlook übergeben, nicht zugestellt |
| Zustellergebnisse lesen | `for z in s.zustellungen(): print(z)` | `skript.py` → `SkriptSitzung.zustellungen` (1581) | nur lesend |

## 9. Dateiname

Der Dateiname wird je Messung beim Anlegen gesetzt (R-026): siehe Abschnitt 2, Zeile „Messung mit Dateiname anlegen“. Ohne Angabe gilt `JJJJ-MM-TT_Messergebnis.svd`; vergebene Namen werden nie überschrieben (`_2`, `_3`). Fundstelle der Namensregeln: `domaene/dateiname.py` → `pruefe_dateiname` (21). Status: umgesetzt (Simulator getestet), am Gerät nicht bestätigt (NTFS, Pfadlänge nicht geprüft).

## 10. Auswertung des Durchgangs, Berichte und Protokoll lesen

`bericht` ist der `DurchgangBericht` aus `trockenlauf`, `messen` oder `d.warte`.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Ergebnis des Durchgangs lesen | `print(bericht.ergebnis.value, bericht.vollstaendig)` | `skript.py` → `DurchgangBericht` (407) | nur lesend; `vollstaendig` ist wahr, wenn mindestens eine Messung fertig wurde und nichts fehlschlug oder übersprungen wurde |
| Zusammenfassung und Durchgangsordner lesen | `print(bericht.zusammenfassung)`<br>`print(bericht.ordner)` | `skript.py` → `DurchgangBericht` (407) | nur lesend |
| Messdateien und Messprotokolle auflisten | `print(bericht.messdateien)`<br>`print(bericht.messprotokolle)` | `skript.py` → `DurchgangBericht` (407) | in Messreihenfolge; beim Trockenlauf keine Messdateien |
| Messprotokolle einlesen | `protokolle = bericht.lese_messprotokolle()`<br>`print(protokolle[0]["quelle"])` | `skript.py` → `DurchgangBericht.lese_messprotokolle` (438) | nur lesend; Schema 2, 3 und 4; Trockenlauf-Protokolle am Gerät bestätigt (03.12.) |
| Einzelnes Messprotokoll einlesen | `from ldv_automation.protokoll.messprotokoll import lese_messprotokoll`<br>`p = lese_messprotokoll(Path("…/Platte_Mitte.protokoll.json"))` | `protokoll/messprotokoll.py` → `lese_messprotokoll` (540) | nur lesend |
| Ergebnis des Einstellungsvorgangs lesen | `e = s.setze_einstellungen(fft__linien=800, streng=False)`<br>`print(e.ok, e.text())` | `ablauf/einstellungen.py` → `EinstellungsErgebnis` (121; `ok` 165, `text` 187) | nur lesend; je Feld Soll, vorher, Ist und Status |

## 11. Hilfsfunktionen

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Vorhandene Sitzung für ein Skript einhüllen | `s = an(sitzung, besitzt_threads=False, synchron=True)` | `skript.py` → `an` (1780) | reine Testhilfe, Skripte nehmen `oeffne`; Simulator getestet |
| Pfad und SHA-256 des laufenden Skripts ermitteln | `meta = ermittle_skript()` | `skript.py` → `ermittle_skript` (446) | nur lesend; steht im Messprotokoll (`quelle: "skript"`) |
| Antwort bei Entscheidung nötig | `except EntscheidungNoetig as e: print(e.info.text); e.durchgang.bestaetige()` | `skript.py` → `EntscheidungNoetig` (205), `Anlass` (181) | Ausnahme bei Politik ANHALTEN; weitere Ausnahmen in `skript.py` (`MessenGesperrt` 164, `GeraetBelegt` 168, `DurchgangFehlgeschlagen` 220, `GeraetUnklar` 232, `EinstellungenFehlgeschlagen` 236, `ProbeGesperrt` 251, `SkriptTimeout` 282); `FreigabeAbgelehnt` in `ablauf/freigabe.py` |

## Minimalbeispiel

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

## Beispiel: Messen mit Anregung (Direktstart in MESSEN)

Nur gegen Simulator und COM-Attrappe getestet, am Gerät nicht bestätigt; die Werte (1.0 V, Grenze 2.0 V, 300 s) sind Beispielwerte, keine Vorschläge. Vorsichtsmaßnahmen und Stufen für den Gerätetest stehen in `software/docs/pruefanleitung_skript_messen.md`.

```python
from pathlib import Path
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import oeffne, SkriptFreigabe

freigabe = SkriptFreigabe(
    aufbau_geprueft=True,
    anregung_erlaubt=True,
    anregung_amplitude_max_v=2.0,  # Pflicht, kein Standard, höchstens 10 V
)
with oeffne(messdaten=Path("D:/Messdaten"), psv=True,
            betriebsart=Betriebsart.MESSEN) as s:
    s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0,
              parameter={"generator.amplitude_v": 1.0, "generator.offset_v": 0.0})
    bericht = s.messen(freigabe=freigabe)

print(bericht.lese_messprotokolle()[0]["messanregung"])
```
