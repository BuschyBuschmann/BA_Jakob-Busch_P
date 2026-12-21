<!-- ROHFASSUNG (KI-unterstützt) – vom Verfasser zu überarbeiten -->
---
title: 'Python-Skriptanbindung der PSV: Funktionsliste mit Aufruf und Fundstelle'
---

# Python-Skriptanbindung der PSV: Funktionsliste

**Stand:** 21. Dezember 2026

Alle Funktionen eines Skripts gehen über ein Sitzungsobjekt `s`, das `oeffne(...)` als `with`-Block liefert (`from ldv_automation.skript import oeffne`, Betriebsart aus `ldv_automation.sitzung`). Voraussetzungen: PSV läuft im Erfassungsmodus (das Skript startet sie nicht), `SuppressMessagesForAutomation` ist in PSV aktiv, der Messdaten-Ordner existiert, Aufruf mit dem Python der Projektumgebung. Betriebsarten: `Betriebsart.NUR_LESEN` (keine Schreibzugriffe), `Betriebsart.TROCKENLAUF` (Einstellungen setzen, kein Scan), `Betriebsart.MESSEN` (echter Scan; aus dem Skript nur über `messen(freigabe=...)`, nie als Anfangsbetriebsart). Ohne `psv=True` läuft alles gegen den Simulator. Fundstellen sind relativ zu `software/src/ldv_automation/`; Zeilennummern gelten für den Stand vom 21. Dezember 2026. Oberfläche und Skript sind nie gleichzeitig mit der PSV verbunden.

Gerätestatus: **am Gerät bestätigt** sind nur Verbinden, Lesen und Nur lesen (über die Oberfläche am 03.12.), der Trockenlauf aus dem Skript, die Betriebssperre und die Bandbreite mit Von/Bis. **Simulator getestet** heißt: gegen Simulator oder Attrappe der PSV-Schnittstelle getestet, am Gerät nicht bestätigt.

Der Kurzname für `ziel` ist der Verweis einer Messung (Rückgabe von `s.messung`), ihre UUID oder ein eindeutiger Name.

## 1. Sitzung öffnen und schließen

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Sitzung gegen die echte PSV öffnen (Trockenlauf) | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.TROCKENLAUF) as s:` | `skript.py` → `oeffne` (1812) | am Gerät bestätigt (Trockenlauf aus dem Skript, 03.12.); R-080. Bei `psv=True` ist `betriebsart` Pflicht (sonst `ValueError`). |
| Sitzung gegen die echte PSV nur lesend öffnen | `with oeffne(messdaten=Path("D:/Messdaten"), psv=True,`<br>`            betriebsart=Betriebsart.NUR_LESEN) as s:` | `skript.py` → `oeffne` (1812) | nur lesend; Nur lesen am Gerät über die Oberfläche bestätigt (03.12.), aus dem Skript nicht eigens |
| Sitzung gegen den Simulator öffnen | `with oeffne(messdaten=Path("D:/Messdaten")) as s:` | `skript.py` → `oeffne` (1812) | umgesetzt (Simulator getestet); ohne Betriebssperre |
| Sitzung mit Konfigurationsdatei des Messrechners öffnen | `with oeffne(messdaten=Path("D:/Messdaten"), konfig=Path("messrechner.json"),`<br>`            psv=True, betriebsart=Betriebsart.TROCKENLAUF) as s:` | `skript.py` → `oeffne` (1812, Parameter `konfig`) | umgesetzt (Simulator getestet); ungültige Datei: `KonfigFehler`; Benachrichtigung und Nachweis-`.set` kommen aus dieser Konfiguration |
| Sitzung schließen (Austritt aus dem `with`) | `# Ende des with-Blocks` | `skript.py` → `SkriptSitzung.__exit__` (925), `_aufraeumen` (940) | am Gerät bestätigt (Trennen, Sperre frei); bricht einen laufenden Durchgang ab, PSV bleibt offen |
| Betriebssperre anzeigen | `python -m ldv_automation sperre` | `__main__.py` → `sperre_befehl` (196) | nur lesend (liest die Sperrdatei, kein COM); Betriebssperre am Gerät bestätigt (R-080) |
| Verwaiste Betriebssperre aufheben | `python -m ldv_automation sperre --aufheben` | `__main__.py` → `sperre_befehl` (196) | nur verwaiste, nie lebende Sperre; vorher PSV prüfen; Betriebssperre am Gerät bestätigt (R-080) |

## 2. Warteschlange

Die Warteschlange liegt nur im Programm. In PSV passiert dabei nichts; die Prüfung gegen die Bandbreitenstufen folgt erst beim Start. Nur wartende Einträge sind änderbar.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Messung anlegen (mit `.set`) | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)` | `skript.py` → `SkriptSitzung.messung` (1406) | Warteschlange nur im Programm; Skript-Trockenlauf am Gerät bestätigt (03.12.); R-080 |
| Messung ohne `.set` anlegen | `m = s.messung("Platte_Mitte")` | `skript.py` → `SkriptSitzung.messung` (1406) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-091); es gilt der aktuelle PSV-Stand |
| Messung mit Dateiname anlegen | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", dateiname="Platte_oben")` | `skript.py` → `SkriptSitzung.messung` (1406, Parameter `dateiname`) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-026); ungültige Namen: `ValueError` |
| Messung mit Parametern anlegen | `m = s.messung("Platte_Mitte", "D:/psv/platte.set", parameter={"fft.linien": 800})` | `skript.py` → `SkriptSitzung.messung` (1406) | Bandbreite als PSV-Stufe mit Von/Bis am Gerät bestätigt (R-011) |
| Pausenpunkt anlegen | `s.pausenpunkt("Sensorkopf umsetzen")` | `skript.py` → `SkriptSitzung.pausenpunkt` (1464) | nur im Programm; Antwort am Pausenpunkt siehe Abschnitt 4 |
| Messparameter ändern (z. B. Mittelung, Linien) | `s.setze_parameter(m, mittelung__anzahl=5)`<br>`s.setze_parameter(m, fft__linien=1600)` | `skript.py` → `SkriptSitzung.setze_parameter` (1470) | Schlüssel mit `__` statt Punkt; Bandbreite mit Von/Bis am Gerät bestätigt (R-011), übrige Parameter Simulator getestet |
| Bandbreite einer Messung setzen | `s.setze_parameter(m, fft__bandbreite_hz=3125.0)` | `skript.py` → `SkriptSitzung.setze_parameter` (1470) | nur eine von der PSV gemeldete Stufe; Von = 0, Bis = Bandbreite; am Gerät bestätigt (R-011) |
| Messparameter zurücknehmen | `s.entferne_parameter(m, "fft.linien", "mittelung.anzahl")` | `skript.py` → `SkriptSitzung.entferne_parameter` (1496) | dann gilt der Wert der `.set`; Simulator getestet |
| Zeitlimit einer Messung setzen | `s.setze_zeitlimit(m, 300.0)` | `skript.py` → `SkriptSitzung.setze_zeitlimit` (1515) | Zeit in s; beim Messen aus dem Skript Pflicht (R-081); Simulator getestet |
| Eintrag entfernen | `s.entferne(m)` | `skript.py` → `SkriptSitzung.entferne` (1520) | nur im Programm; Simulator getestet |
| Eintrag verschieben | `s.verschiebe(m, 0)` | `skript.py` → `SkriptSitzung.verschiebe` (1524) | Position 0-basiert; Simulator getestet |
| Warteschlange ansehen | `for e in s.eintraege(): print(e)` | `skript.py` → `SkriptSitzung.eintraege` (1528) | nur lesend |
| Warteschlange speichern | `s.speichere(Path("D:/Messdaten/serie.warteschlange.json"))` | `skript.py` → `SkriptSitzung.speichere` (1532) | Simulator getestet; `ueberschreiben=True` erlaubt Überschreiben |
| Warteschlange laden | `warnungen = s.lade(Path("D:/Messdaten/serie.warteschlange.json"))` | `skript.py` → `SkriptSitzung.lade` (1536) | ersetzt die aktuelle Warteschlange, gibt Warnungen zurück; Simulator getestet |
| Warteschlange zurücksetzen | `s.zuruecksetzen()` | `skript.py` → `SkriptSitzung.zuruecksetzen` (1540) | alle Einträge wieder wartend (z. B. zwischen Trockenlauf und Messen); Simulator getestet |
| Katalog der änderbaren Parameter | `print(s.parameter)` | `skript.py` → `SkriptSitzung.parameter` (902) | nur lesend; Schlüssel `fft.bandbreite_hz`, `fft.linien`, `mittelung.anzahl`, `mittelung.typ` |

## 3. Messeinstellungen der PSV (setzen, Katalog, `.set`)

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| PSV-Messeinstellung(en) setzen und zurücklesen | `e = s.setze_einstellungen(fft__bandbreite_hz=3125.0, fft__linien=1600, streng=False)`<br>`if not e.ok: print(e.text())` | `skript.py` → `SkriptSitzung.setze_einstellungen` (1110) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-090); schreibt nur ohne laufenden Durchgang bei Gerätezustand „gestoppt“; Generatorfelder nicht setzbar; Gerätetests M0 und M7 offen |
| Einstellungen als Wörterbuch setzen | `s.setze_einstellungen({"fft.linien": 800, "kanal.2.aktiv": False})` | `skript.py` → `SkriptSitzung.setze_einstellungen` (1110) | wie oben; bei `streng=True` (Standard) Ausnahme `EinstellungenFehlgeschlagen` |
| Katalog der PSV-Einstellungen ansehen | `for k in s.einstellungskatalog: print(k)` | `skript.py` → `SkriptSitzung.einstellungskatalog` (1106); `domaene/einstellungen.py` → `EINSTELLUNGSKATALOG` | nur lesend; 78 Einträge in 9 Reitern (R-090) |
| Einstellungen aus dem Gerät zurücklesen | `s.sitzung.lies_geraete_einstellungen()` | `sitzung.py` → `Sitzung.lies_geraete_einstellungen` (1940) | kein unterstützter Skriptzugriff (nur über `s.sitzung`, Backend der Oberfläche, M4b); Simulator/Attrappe getestet, am Gerät nicht bestätigt (Gerätetest C3) |
| `.set` in PSV laden | `s.sitzung.lade_set_datei(Path("D:/psv/platte.set"))` | `sitzung.py` → `Sitzung.lade_set_datei` (1960) | wie oben, kein unterstützter Skriptzugriff; in der Messung lädt das Skript die `.set` selbst über `s.messung(name, set)` (Abschnitt 2); R-090, R-091; am Gerät nicht bestätigt |
| `.set` aus PSV speichern | `s.sitzung.speichere_set_datei(Path("D:/psv/stand.set"))` | `sitzung.py` → `Sitzung.speichere_set_datei` (1988) | wie oben; `Settings.Save` am Gerät nicht bestätigt (R-091) |
| Nachweis-`.set` je Messung | `# Konfigurationsschlüssel einstellungen_sichern: true` | `ablauf/steuerung.py` (Konfiguration über `konfig.py`) | kein Skriptaufruf, läuft über die Konfiguration; umgesetzt (Simulator getestet), `Settings.Save` am Gerät nicht bestätigt (R-020) |

## 4. Durchgänge starten

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Trockenlauf starten und auf das Ende warten | `bericht = s.trockenlauf(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN), timeout_s=600)` | `skript.py` → `SkriptSitzung.trockenlauf` (1726) | am Gerät bestätigt (Trockenlauf aus dem Skript, 03.12.; R-080); kein Scan; wechselt selbst in Trockenlauf |
| Trockenlauf starten, ohne zu warten | `d = s.starte_trockenlauf()` | `skript.py` → `SkriptSitzung.starte_trockenlauf` (1670) | am Gerät bestätigt (Skript-Trockenlauf); ohne wartende Messung `ValueError`, nichts am Gerät |
| Messung starten und auf das Ende warten | `bericht = s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft"))` | `skript.py` → `SkriptSitzung.messen` (1746) | umgesetzt (Simulator/Attrappe getestet), am Gerät nicht bestätigt (R-081, Gerätetest C7); gegen PSV ohne Freigabe `MessenGesperrt` |
| Messung starten, ohne zu warten | `d = s.starte_messung(freigabe=SkriptFreigabe(aufbau_geprueft=True))` | `skript.py` → `SkriptSitzung.starte_messung` (1698) | wie `messen`; nur Generator aus, Anregung und Laser aus dem Skript gesperrt |
| Politik bei Fehler und Pausenpunkt festlegen | `Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2, pausenpunkt=PausenPolitik.BESTAETIGEN)` | `skript.py` → `Politik` (312), `FehlerPolitik` (287), `PausenPolitik` (302), `STANDARD_POLITIK_MESSEN` (368) | umgesetzt (Simulator getestet; R-019, R-081); `max_wiederholungen` höchstens 2, sonst `ValueError` |

## 5. Eingriffe am Durchgang

`d` ist der `Durchgang`, den `starte_trockenlauf` oder `starte_messung` zurückgibt.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Auf das Ende warten, Pausenpunkte und Fehler nach Politik beantworten | `bericht = d.warte(timeout_s=600)` | `skript.py` → `Durchgang.warte` (628) | Trockenlauf am Gerät bestätigt; wirft `EntscheidungNoetig` bei Politik ANHALTEN |
| Mit Rückrufen warten | `bericht = d.warte(bei_pausenpunkt=lambda a: d.bestaetige(), bei_fehler=lambda a: d.ueberspringe())` | `skript.py` → `Durchgang.warte` (628) | Rückruf läuft je Wartezustand höchstens einmal; Simulator getestet |
| Pausenpunkt bestätigen | `d.bestaetige()` | `skript.py` → `Durchgang.bestaetige` (601) | Simulator getestet; danach folgt die nächste Messung |
| Fehlgeschlagene Messung wiederholen | `d.wiederhole()` | `skript.py` → `Durchgang.wiederhole` (605) | Simulator getestet |
| Fehlgeschlagene Messung überspringen | `d.ueberspringe()` | `skript.py` → `Durchgang.ueberspringe` (609) | Simulator getestet (R-019) |
| Durchgang pausieren und fortsetzen | `d.pausiere()`<br>`d.setze_fort()` | `skript.py` → `Durchgang.pausiere` (589), `Durchgang.setze_fort` (593) | Pause nach der laufenden Messung; Simulator getestet |
| Durchgang abbrechen | `d.brich_ab()` | `skript.py` → `Durchgang.brich_ab` (597) | Stop nur an einem eigenen Scan; im Trockenlauf kein Scan; Strg+C in `warte` bricht ebenfalls ab |
| Zustand abfragen | `print(d.zustand, d.offener_fehler, d.offener_pausenpunkt)`<br>`bild = d.bild` | `skript.py` → `Durchgang.zustand` (567), `offener_fehler` (572), `offener_pausenpunkt` (580), `bild` (562) | nur lesend |

## 6. Messen ohne Person (Freigabe)

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Freigabe für einen Messdurchgang erteilen | `f = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Aufbau geprüft")`<br>`bericht = s.messen(freigabe=f)` | `ablauf/freigabe.py` → `SkriptFreigabe` (59); Prüfung `skript.py` → `SkriptSitzung._pruefe_messen_erlaubt` (1683) | umgesetzt (Simulator/Attrappe getestet), am Gerät nicht bestätigt (R-081); gilt für einen Durchgang; `bemerkung` höchstens 500 Zeichen; nie ohne Entscheidung des Verfassers am Gerät einsetzen |
| Zeitlimit als Pflicht je Messung | `s.messung("Platte_Mitte", "D:/psv/platte.set", zeitlimit_s=300.0)` | `skript.py` → `SkriptSitzung._pruefe_zeitlimits` (1647), aufgerufen von `starte_messung` (1698) | ohne Zeitlimit `MessenGesperrt` (R-081); am Gerät nicht bestätigt |
| Trockenlauf der ersten Messung vor dem Messen | `s.trockenlauf()`<br>`s.zuruecksetzen()`<br>`s.messen(freigabe=f)` | `skript.py` → `SkriptSitzung.trockenlauf` (1726), `zuruecksetzen` (1540) | Pflicht für die erste Messung (R-081); Trockenlauf am Gerät bestätigt, das Messen danach nicht |
| Standardpolitik beim Messen | `s.messen(freigabe=f)  # ohne politik: bei Fehler abbrechen` | `skript.py` → `STANDARD_POLITIK_MESSEN` (368) | umgesetzt (Simulator getestet), am Gerät nicht bestätigt (R-081) |
| Messprotokoll-Feld zur Freigabe lesen | `bericht.lese_messprotokolle()[0]["skript_freigabe"]` | `skript.py` → `DurchgangBericht.lese_messprotokolle` (436) | nur lesend; Feld nur bei echter Messung aus dem Skript |

Die Freischaltbedingungen (Verbindung, Gerät gestoppt, sauberer Git-Stand, Betriebssperre gehalten, Generator aus u. a.) prüfen Sitzung und Steuerung selbst; fehlt eine, wirft `FreigabeAbgelehnt` mit jeder fehlenden Bedingung. Der Achsenabgleich nach jedem Scan (R-024) läuft automatisch und hat keinen eigenen Skriptaufruf: umgesetzt (Simulator, Fake-Leser getestet), am Gerät nicht bestätigt. Sein Ergebnis steht im Ereignis `achse_*` (über `bei_ereignis`) und im Messprotokollfeld `achsenabgleich` (`ablauf/achsenabgleich.py`).

## 7. Probe-Anregung

Die Probe-Anregung ist umgesetzt, aber **gesperrt bis die Amplitudengrenze (O16) und die Laserregeln festgelegt sind**. Jeder Aufruf, der den Generator einschalten würde, wirft `ProbeGesperrt`, das Gerät bleibt unberührt. Hardwaretest (V7) offen.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Messpunkt der Probe wählen | `s.waehle_messpunkt(1)` | `skript.py` → `SkriptSitzung.waehle_messpunkt` (1178) | nur Auswahl der Software, schreibt keinen Messpunkt ins Gerät und schaltet keinen Laser; R-092 |
| Prüfen, ob die Probe möglich ist | `st = s.probe_moeglich()`<br>`print(st.moeglich, st.text)` | `skript.py` → `SkriptSitzung.probe_moeglich` (1193); `ablauf/probe.py` → `ProbeMoeglich` | nur lesend, kein Geräteaufruf; nennt alle Sperrgründe |
| Probe-Anregung für die Dauer eines Blocks | `with s.probe(amplitude_v=0.1, offset_v=0.0) as status:`<br>`    print(status)` | `skript.py` → `SkriptSitzung.probe` (1327) | gesperrt bis Amplitudengrenze und Laserregeln festgelegt sind; Ende, Ausnahme und Strg+C stoppen die Probe |
| Probe starten und stoppen ohne `with` | `s.probe_start(0.1, offset_v=0.0)`<br>`s.probe_stopp()` | `skript.py` → `SkriptSitzung.probe_start` (1204), `probe_stopp` (1287) | gesperrt bis Amplitudengrenze und Laserregeln festgelegt sind; Stopp ist idempotent |
| Status der Probe lesen | `print(s.probe_status)` | `skript.py` → `SkriptSitzung.probe_status` (1199) | liest die Aussteuerung, nur lesend; Einheit und Kanalreihenfolge am Gerät unbestätigt |

## 8. Benachrichtigung

Eingeschaltet wird sie in der Konfiguration des Messrechners (`email_kanal`, `benachrichtigung_datei`); die Adressen stehen nur in der Adressbuchdatei auf dem Messrechner. Trockenläufe senden nie. Gesamtstatus: umgesetzt (Attrappe getestet), am Gerät nicht bestätigt (R-025, Gerätetest C8); Webex ist zurückgestellt.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Empfänger der Sitzung wählen | `s.benachrichtige_an("Daniel")` | `skript.py` → `SkriptSitzung.benachrichtige_an` (1547) | nur Namen aus dem Adressbuch, sonst `ValueError`; gilt nur für die Sitzung |
| Standardempfänger wieder wählen | `s.benachrichtige_standard()` | `skript.py` → `SkriptSitzung.benachrichtige_standard` (1557) | Standard aus dem Adressbuch |
| Benachrichtigung in der Sitzung ausschalten | `s.benachrichtige_aus()` | `skript.py` → `SkriptSitzung.benachrichtige_aus` (1561) | keine Nachrichten in dieser Sitzung |
| Testnachricht senden | `ergebnisse = s.sende_testnachricht()` | `skript.py` → `SkriptSitzung.sende_testnachricht` (1565) | „übergeben“ heißt nur an Outlook übergeben, nicht zugestellt |
| Zustellergebnisse lesen | `for z in s.zustellungen(): print(z)` | `skript.py` → `SkriptSitzung.zustellungen` (1576) | nur lesend |

## 9. Dateiname

Der Dateiname wird je Messung beim Anlegen gesetzt (R-026): siehe Abschnitt 2, Zeile „Messung mit Dateiname anlegen“. Ohne Angabe gilt `JJJJ-MM-TT_Messergebnis.svd`; vergebene Namen werden nie überschrieben (`_2`, `_3`). Fundstelle der Namensregeln: `domaene/dateiname.py` → `pruefe_dateiname` (21). Status: umgesetzt (Simulator getestet), am Gerät nicht bestätigt (NTFS, Pfadlänge nicht geprüft).

## 10. Auswertung des Durchgangs, Berichte und Protokoll lesen

`bericht` ist der `DurchgangBericht` aus `trockenlauf`, `messen` oder `d.warte`.

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Ergebnis des Durchgangs lesen | `print(bericht.ergebnis.value, bericht.vollstaendig)` | `skript.py` → `DurchgangBericht` (405) | nur lesend; `vollstaendig` ist wahr, wenn mindestens eine Messung fertig wurde und nichts fehlschlug oder übersprungen wurde |
| Zusammenfassung und Durchgangsordner lesen | `print(bericht.zusammenfassung)`<br>`print(bericht.ordner)` | `skript.py` → `DurchgangBericht` (405) | nur lesend |
| Messdateien und Messprotokolle auflisten | `print(bericht.messdateien)`<br>`print(bericht.messprotokolle)` | `skript.py` → `DurchgangBericht` (405) | in Messreihenfolge; beim Trockenlauf keine Messdateien |
| Messprotokolle einlesen | `protokolle = bericht.lese_messprotokolle()`<br>`print(protokolle[0]["quelle"])` | `skript.py` → `DurchgangBericht.lese_messprotokolle` (436) | nur lesend; Schema 2, 3 und 4; Trockenlauf-Protokolle am Gerät bestätigt (03.12.) |
| Einzelnes Messprotokoll einlesen | `from ldv_automation.protokoll.messprotokoll import lese_messprotokoll`<br>`p = lese_messprotokoll(Path("…/Platte_Mitte.protokoll.json"))` | `protokoll/messprotokoll.py` → `lese_messprotokoll` (528) | nur lesend |
| Ergebnis des Einstellungsvorgangs lesen | `e = s.setze_einstellungen(fft__linien=800, streng=False)`<br>`print(e.ok, e.text())` | `ablauf/einstellungen.py` → `EinstellungsErgebnis` (121; `ok` 165, `text` 187) | nur lesend; je Feld Soll, vorher, Ist und Status |

## 11. Hilfsfunktionen

| Funktion | Python-Code zum Aufrufen | Fundstelle im Code | Bemerkung |
|---|---|---|---|
| Vorhandene Sitzung für ein Skript einhüllen | `s = an(sitzung, besitzt_threads=False, synchron=True)` | `skript.py` → `an` (1774) | reine Testhilfe, Skripte nehmen `oeffne`; Simulator getestet |
| Pfad und SHA-256 des laufenden Skripts ermitteln | `meta = ermittle_skript()` | `skript.py` → `ermittle_skript` (444) | nur lesend; steht im Messprotokoll (`quelle: "skript"`) |
| Antwort bei Entscheidung nötig | `except EntscheidungNoetig as e: print(e.info.text); e.durchgang.bestaetige()` | `skript.py` → `EntscheidungNoetig` (203), `Anlass` (179) | Ausnahme bei Politik ANHALTEN; weitere Ausnahmen in `skript.py` (`MessenGesperrt` 162, `GeraetBelegt` 166, `DurchgangFehlgeschlagen` 218, `GeraetUnklar` 230, `EinstellungenFehlgeschlagen` 234, `ProbeGesperrt` 249, `SkriptTimeout` 280); `FreigabeAbgelehnt` in `ablauf/freigabe.py` |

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
