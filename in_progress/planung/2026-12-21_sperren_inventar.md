# Inventar der Sperren und Sicherungen (Paket SPERR-INV-1)

**Stand:** 2026-12-21 · Branch `claude/gallant-ptolemy-oauem2` · Art: Analyse, read-only. Nichts wurde geändert oder ausgeführt; alle Aussagen stammen aus Code, Matrix, Laborbuch, ADR und `software/docs/`. Zeilennummern beziehen sich auf den Stand dieses Branches (Pfade relativ zu `software/src/ldv_automation/`).

**Begriffe:** *harte Sperre* = Funktion nicht nutzbar, bis etwas festgelegt, eingetragen oder implementiert wird. *Sicherung* = Prüfung, Begrenzung oder Abbruch im laufenden Betrieb. *Hinweis* = nur Warnung.
**Gerätestatus:** Am Gerät bestätigt ist laut Matrix und Laborbuch nur: Verbinden/Lesen/Nur lesen (GUI, 03.12.), Trockenlauf aus GUI (23.11.) und Skript (03.12.), Betriebssperre (03.12.), Bandbreite mit Von/Bis, Abgleich lesen (R-003a/b). Alles Übrige ist nur Simulator oder COM-Fake getestet. **Eine echte Messung (Scan) lief am Gerät noch nie.**

---

## Frage 1: Welche Wege starten heute eine echte Messung?

| Weg | Aufruf | Voraussetzungen (Code) | Gerätestatus |
|---|---|---|---|
| Skript | `s.messen(freigabe=SkriptFreigabe(aufbau_geprueft=True), ...)` bzw. `s.starte_messung(...)` (`skript.py:1746`, `1698`); die Sitzung muss mit `psv=True`, Startbetriebsart `TROCKENLAUF` oder `NUR_LESEN` geöffnet sein (`oeffne`, `skript.py:1812`; `MESSEN` als Start ist nicht zulässig) | Freigabe-Objekt; an jeder wartenden Messung `zeitlimit_s`; die 12 Bedingungen aus `ablauf/freigabe.py:217` (Verbindung, Gerät gestoppt, Suppress, Git-Hash, `git_dirty=False`, Messdaten-Ordner, Betriebssperre, keine Probe, kein Durchgang, **Trockenlauf der unveränderten ersten Messung in derselben Sitzung**, Freigabe vorhanden, erste Messung unverändert); je Messung Zieldatei neu und Generator gelesen „aus“ | **Nicht am Gerät bestätigt** (C7 offen; Prüfanleitung `software/docs/pruefanleitung_skript_messen.md` nicht ausgeführt). Nur Simulator und COM-Fake. Am Gerät gesehen wurde allein, dass Messen ohne Freigabe `MessenGesperrt` wirft (SK20, 03.12., vor A5). |
| Oberfläche | `python -m ldv_automation gui --psv`, dann Betriebsart „Messen“: Dialog „Messen freischalten“ (`gui/hauptfenster.py:1396`), dann Start mit Dialog „Durchgang starten: echte Messung“, Wort `MESSEN` eintippen (`gui/dialoge.py:49`, `_pruefe` 321) | 6 Voraussetzungen (`sitzung.py:1470`: Verbindung, Gerät gestoppt, Suppress, Git-Hash bekannt, Messdaten-Ordner, Trockenlauf der ersten Messung); Betriebssperre beim Wechsel (`sitzung.py:1802`) | **Nicht am Gerät bestätigt.** Freischalt-Dialog und Startdialog wurden am 23.11. nur bis zum grauen Knopf geprüft und abgebrochen (Test 3). |
| Simulator | beide Wege (`oeffne(...)` ohne `psv`, GUI ohne `--psv`) | keine Freigabe nötig; Zeitlimit- und Politikregeln gelten, wenn `freigabe` angegeben ist (`skript.py:1722`) | nur Simulator |

Fazit zu Frage 1: Es gibt **zwei vollständig implementierte Wege** zur echten Messung (Skript mit Freigabe, GUI mit Eintippen von `MESSEN`). Keiner ist am Gerät bestätigt. Eine Anregung ist in beiden Messwegen **nicht** Teil der Messung: Der Generator darf nur über die `.set` aktiv sein (GUI mit Warnung) oder muss aus sein (Skript, fail-closed).

---

## Inventar

### A. Betriebsart, Skript-Freigabe, Freischaltbedingungen

| Nr | Name/Kurzbeschreibung | Wirkt auf | Art | Aufheben bzw. bei Verletzung | Fundstelle | Begründung | Gerätestatus |
|---|---|---|---|---|---|---|---|
| S-01 | Skript-Messen ohne `SkriptFreigabe` | Skript | Sicherung | Ohne Objekt: `MessenGesperrt`, nichts gestartet, keine Betriebsart gewechselt. Nur `aufbau_geprueft=True` gültig, kein Standardwert | `skript.py:1683` (`_pruefe_messen_erlaubt`), `1620`; `ablauf/freigabe.py:59`, `82` | ADR-042, R-081, N6 | Ablehnung am Gerät gesehen (SK20, 03.12.); Freigabe-Weg nicht |
| S-02 | Freigabe gilt für einen Durchgang und erlischt bei Änderung der ersten Messung, Laden, Zurücksetzen | Skript | Sicherung | `FreigabeAbgelehnt`; Freigabe verworfen | `sitzung.py:1605`, `1644`, `1727` | ADR-042 | nein |
| S-03 | 12 Freischaltbedingungen des Skriptwegs, zweimal geprüft (Sitzung, dann Geräte-Thread) | Skript | Sicherung | `FreigabeAbgelehnt` mit jeder fehlenden Bedingung; im Thread `_verwerfen` | `ablauf/freigabe.py:217`; `sitzung.py:1676`, `1721`; `ablauf/steuerung.py:2366` | ADR-042, ADR-016 | nein |
| S-04 | `git_dirty` muss `False` sein, unbekannt sperrt (Wheel ohne `_build_info.json`, kein Git) | Skript (Messen), Skript und GUI (Probe) | harte Sperre bei unbekanntem Stand, sonst Sicherung | Am Messrechner Installationsart klären (offener Punkt im TODO); bei lokalen Änderungen Commit/sauberer Stand | `ablauf/freigabe.py:217` (`git_sauber`); `ablauf/probe.py:142`; `ablauf/anregung.py:393` | R-081 (N6), ADR-042 | nein; Installationsart offen |
| S-05 | Trockenlauf der ersten Messung in dieser Sitzung, danach unveränderte erste Messung | Skript und GUI | Sicherung | Ohne: Messen nicht freigeschaltet; Änderung der ersten Messung entzieht die Freischaltung dauerhaft | `sitzung.py:1562`, `1572`; `ablauf/steuerung.py:3331` | N6, Plan 6 (MINOR-2) | Trockenlauf selbst bestätigt; Kopplung an MESSEN am Gerät nicht |
| S-06 | `MESSEN` nie als Startbetriebsart (CLI `--betriebsart`, `oeffne`) | GUI und Skript | harte Sperre (Entwurfsentscheidung) | Nur über Freischalt-Dialog (GUI) bzw. `freigabe=` (Skript) | `__main__.py:71`; `skript.py:1812` | Sicherheitskonzept SK-3 | nein |
| S-07 | Einbahnschalter Skriptbetrieb: ab `oeffne` braucht jeder Weg nach MESSEN eine Freigabe und `quelle="skript"` | Skript | Sicherung | `ValueError` | `sitzung.py:1585`, `2150` ff. | ADR-042 | nein |
| S-08 | Messen nur mit ausdrücklicher Bestätigung (`messen_bestaetigt`); GUI: `MESSEN` eintippen | GUI (und Sitzung) | Sicherung | Ohne: `ValueError`, im Thread `_verwerfen` | `sitzung.py:2157`; `ablauf/steuerung.py:2361`; `gui/dialoge.py:321` | Brief 3.9 | Dialog geprüft (23.11., abgebrochen) |
| S-09 | Zeitlimit-Pflicht je Messung bei Skript-Messen (Standardzeitlimit 600 s gilt dort nicht) | Skript | Sicherung | `MessenGesperrt` vor jeder Gerätewirkung; zusätzlich im Thread `VERWEIGERT` | `skript.py:1647`; `ablauf/steuerung.py:2590` | R-081 (keine Person am Gerät) | nein |
| S-10 | Fehlerpolitik Skript-Messen: Standard abbrechen, `WIEDERHOLEN` höchstens 2 je Messung und nur bei `geraet`, `zeitlimit`, `keine_datei`; `IMMER_ANHALTEN` (geraet_unklar, geraet_nicht_bereit, verweigert, abweichung, abgleich) | Skript (Messen); `IMMER_ANHALTEN` auch GUI | Sicherung | Abbruch bzw. Anhalten und Nachfrage; Politik mit mehr als 2 Wiederholungen: `ValueError` | `ablauf/freigabe.py:32`, `314`; `ablauf/fehlerstrategie.py:80`; `skript.py:340`, `368` | ADR-043, N6 | nein. Bekannte Lücke: Wiederholzähler durch Entfernen und Neuanlegen der Messung zurücksetzbar; Anhalten hält das Gerät belegt, bis jemand entscheidet |
| S-11 | Keine Probe-Anregung aktiv und kein Durchgang aktiv beim Start | GUI und Skript | Sicherung | Start verworfen | `ablauf/steuerung.py:2347`; `ablauf/freigabe.py:217` | ADR-035 | nein |

### B. Betriebssperre Skript/Oberfläche und Prozess-Umfeld

| Nr | Name | Wirkt auf | Art | Aufheben / Verletzung | Fundstelle | Begründung | Gerätestatus |
|---|---|---|---|---|---|---|---|
| S-12 | Gegenseitige Betriebssperre (Dateisperre pro Windows-Benutzer): Skript und GUI nie gleichzeitig an der echten PSV; fremde/verwaiste/unklare Sperre verhindert Verbinden (fail-closed) | beides (nur echte PSV; Simulator ohne) | Sicherung | `SperreBelegt`/`GeraetBelegt`; verwaiste Sperre nur `python -m ldv_automation sperre --aufheben`, nie lebend, nicht aus Skripten | `sperre.py:211`, `428`; `sitzung.py:1125`, `1802`; `skript.py:1582` (`_stelle_betriebsart`); `__main__.py:196` | ADR-033, R-080 | **bestätigt (03.12.)**; Windows-Zweig bei Wechsel TROCKENLAUF nach MESSEN nicht |
| S-13 | Betriebssperre muss bei Messen und Probe gehalten sein | beides | Sicherung | Freischaltbedingung `betriebssperre` bzw. Probe-Sperre | `ablauf/freigabe.py:217`; `sitzung.py:1874` | ADR-033 | teilweise (Sperre ja, Messen nein) |
| S-14 | PSV-Prozesse zählen (R-002): mehrere Instanzen oder Liste nicht lesbar | beides | Hinweis | nur Warnung (stderr bzw. Startdialog), blockiert nie | `skript.py:1635`; `sitzung.py:2183`; `gui/dialoge.py:279` | R-002 | Simulator; am Gerät offen |
| S-15 | Messdaten-Ordner geeignet: absolut mit Laufwerk, nicht unter Programm-/Systemordner, nicht Polytec-Ordner, nicht in Git-Repository, beschreibbar | beides | Sicherung | Start nicht möglich | `protokoll/ablage.py:253`; `sitzung.py:2143` | Schutz Produktions-/Repo-Daten | Simulator; Windows-Regeln am Gerät nicht gesondert bestätigt |
| S-16 | Bandbreite muss PSV-Stufe sein (Von/Bis wird mitgesetzt, nach dem Setzen zurückgeprobt) | beides | Sicherung | Start nicht möglich bzw. `ABWEICHUNG` | `sitzung.py:1524`, `2140`; `ablauf/steuerung.py:3008` | R-011, ADR-031 | **bestätigt (Bandbreite mit Von/Bis)** |

### C. Gerätezugriff (Whitelist-Proxy, Adapter, Steuerung je Messung)

| Nr | Name | Wirkt auf | Art | Aufheben / Verletzung | Fundstelle | Begründung | Gerätestatus |
|---|---|---|---|---|---|---|---|
| S-20 | Whitelist-Proxy, Default deny: nur ausdrücklich freigegebene Mitglieder, Argument- und Wertprüfung **vor** dem COM-Zugriff, Aufrufprotokoll, Verweigerungsprotokoll | beides | Sicherung (fail-closed) | `PermissionError`/`VerweigertFehler` | `geraet/com/whitelist.py:361`, `192`; `geraet/com/richtlinie.py:1331` (`PRODUKTIV`) | ADR-007 | Nur lesen und Trockenlauf bestätigt (R-001 T1/T2); Messen und Anregungsfenster nein |
| S-21 | Dauerhaft verbotene Operationen (Testkatalog `NIE_KATALOG`): `SetLaserOn`, `SetSelectedMeasPoints`, `AutoFocusLaser`, `GeometryScan`, `Scan`, andere `ScanEx`-Modi, Service-/Kalibriermethoden, PolyFile, Positioniereinheit, Abgleich ändern, Quit | beides | harte Sperre (Entwurf, kein Konfigurationsschalter) | Aufheben nur durch Codeänderung der Richtlinie mit Plan und Tests | `geraet/com/richtlinie.py:1339` | ADR-007, `skript.md` Abschnitt 9: Software setzt Laser und Messpunkt nie | nein (negativ geprüft nur im COM-Fake) |
| S-22 | Betriebsart `NUR_LESEN`: keine Schreibzugriffe, kein Scan; Schreiben nur in TROCKENLAUF und MESSEN | beides | Sicherung | `VerweigertFehler` | `geraet/com/adapter.py:481`; `geraet/com/richtlinie.py:248`, `354` | ADR-007 | Nur lesen bestätigt |
| S-23 | Scan: `ScanEx(ptcScanAll, None)` nur mit Messfreigabe, `State==Stopped` unmittelbar davor, Zieldatei `.svd` unter der Wurzel und neu, `ScanFileName` zurückgelesen | beides | Sicherung | `VerweigertFehler`, `GeraetNichtBereitFehler`, `AbweichungFehler` | `geraet/com/adapter.py:1050`; `geraet/com/richtlinie.py:362`, `367` | R-001, ADR-007 | **nein** (erster Scan am Gerät steht aus) |
| S-24 | Messfreigabe je Durchgang (setzen beim Start, entziehen am Ende; Entziehen geht immer) | beides | Sicherung | Ohne: Scan verweigert | `geraet/com/adapter.py:716`; `ablauf/steuerung.py:2433`, `2470` | ADR-007 | nein |
| S-25 | `SuppressMessagesForAutomation` aktiv und PSV im Erfassungsmodus für Schreib- und Messbetrieb | beides | Sicherung (Voraussetzung am Gerät) | `VerweigertFehler`; in PSV aktivieren | `geraet/com/adapter.py:481` | Dialoge blockierten sonst die Automatisierung | Zustand am Gerät gesehen (23.11.) |
| S-26 | Gerät muss vor Messung gestoppt sein (fremde Messung nie anfassen); `Stop` nur für eigene Messung | beides | Sicherung | `GERAET_NICHT_BEREIT`; `Stop` fremder Messung verweigert | `ablauf/steuerung.py:2611`; `geraet/com/richtlinie.py:395` | ADR-007 | nein |
| S-27 | Zieldatei nie überschreiben (Protokoll und `.svd`), Nachweis-`.set` nie überschreiben | beides | Sicherung | `VORPRUEFUNG`/`VerweigertFehler` | `ablauf/steuerung.py:2955` (`_vorpruefung`, 2975); `geraet/com/adapter.py:1041` | Datenverlust | Simulator |
| S-28 | Einstellungsdatei: nur `.set`, muss existieren, Lademaske nur ganze freigegebene Gruppen (Acquisition, Alignment, APS, 2D/3D; ohne Camera/Windows) | beides | Sicherung | Whitelist verweigert | `geraet/com/richtlinie.py:203`, `222` | Plan P2 | Laden im Trockenlauf bestätigt (23.11.) |
| S-29 | Einstellungen setzen: Parameterkatalog, Bereiche, Rücklesen und Vergleich; nur FFT, nur Gerät gestoppt, nicht während Messung oder Probe; Generatorfelder weder les- noch schreibbar | beides | Sicherung / harte Sperre für Generatorfelder | `ABWEICHUNG`, `EinstellungenFehlgeschlagen` | `ablauf/einstellungen.py`; `geraet/com/einstellungen_zugriff.py:1151`; `sitzung.py:1845` | R-090, ADR-034 | nein (M7 offen) |
| S-30 | Abgleich-Prüfung vor jeder Messung (R-003b): Modus `aus` (Standard), `warnen`, `verweigern`; Grenzen ohne Standardwert | beides | Hinweis bzw. Sicherung (je Konfiguration) | `verweigern`: Fehlerart `ABGLEICH` (hält an) | `ablauf/steuerung.py:2785`; `konfig.py` | ADR-030 | **bestätigt (warnen/verweigern, 23.11.)** |
| S-31 | Zeitlimit je Messung (Standard 600 s, Skript: Pflicht), Aufrufgrenze `aufruf_grenze_s` 60 s, `stop_frist_s` 10 s, Wächter-Thread, Hänger führt zu `GERAET_UNKLAR` | beides | Sicherung | Stop gesendet, Fehlerart `ZEITLIMIT`/`GERAET_UNKLAR`; Gerät gilt als verloren, Sperre bleibt gesetzt | `ablauf/steuerung.py:3081`, `3129`; `konfig.py:88` | Plan P2, K-U2b | Simulator; ob `ScanEx` blockiert (Variante b in Prüfschritt 7), am Gerät offen |
| S-32 | Generator vor **jedem** Scan frisch gelesen: nur „aus“ erlaubt den Scan (Generator 1 nicht aktiv, `GeneratorsOn` nicht True, höchstens ein Generator, lesbar); sonst `VERWEIGERT`, Abbruch | **nur Skript** | Sicherung | Fehlerart `VERWEIGERT`; **gilt nur, wenn eine Skript-Freigabe vorliegt** | `ablauf/steuerung.py:2655`, `2932` | ADR-044, SK-3 B2; `ScanEx` startet aktiven Generator selbst ([HB] 8-3) | nein (Prüfschritte 8, 9; `Count=0` wird verweigert, am Gerät zu bestätigen) |
| S-33 | Generator-Warnung im Startdialog (aktiv oder unbekannt, je Messung in der Tabelle) | **nur GUI** | Hinweis | Warnzeile, Start bleibt möglich (nur `MESSEN` eintippen) | `gui/anzeige.py:1399`; `gui/dialoge.py:268` | Brief 3.9 | Dialog mit „aus (übernommen)“ gesehen (23.11.) |
| S-34 | `--start-psv` mit getipptem `JA`: PSV wird nie vom Skript gestartet; ohne Freigabe `GetApplication(True, …)` verweigert | beides | harte Sperre (Entwurf) | Nur GUI-Argument mit Eingabe `JA` | `__main__.py:69`; `geraet/com/richtlinie.py:189` | Plan P2, V0 | bestätigt (PSV lief, Verbinden 23.11.) |

### D. Probe-Anregung, Generator, Laser, Messpunkt

| Nr | Name | Wirkt auf | Art | Aufheben / Verletzung | Fundstelle | Begründung | Gerätestatus |
|---|---|---|---|---|---|---|---|
| S-40 | **`generator_amplitude_max_v` ohne Wert**: ohne Grenze ist jede Anregung gesperrt (Whitelist-Fenster, Probe, `probe_moeglich`) | Skript und GUI | **harte Sperre** | Wert eintragen, nur am Messrechner durch den Nutzer (Nutzer nannte 10 V); steht in keiner Repo-Konfiguration (`konfig/beispiel_messrechner.json`: `null`), darf dort nie stehen | `konfig.py:36`, `144`; `ablauf/anregung.py:411`; `ablauf/probe.py:142`; `geraet/com/richtlinie.py:717` | ADR-035, ADR-037, ADR-044, O16 | nein |
| S-41 | **Laserprüfung fehlt**: `probe_laserpruefung` (Haken `punkt_laser_pruefung`) wird in der Produktion nirgends verdrahtet (`__main__.py:171`, `skript.py:1894` übergeben ihn nicht; nur Tests setzen ihn). Ohne Haken ist die Probe immer gesperrt, mit Haken lehnt der Haken Punkte ab | Skript und GUI | **harte Sperre** | Laserregeln festlegen (Nutzer, Betreuer) und Prüffunktion `Callable[[int], str \| None]` implementieren und in beiden Einstiegen übergeben | `ablauf/anregung.py:417`, `476`; `ablauf/probe.py:179`; `sitzung.py:536`; `skript.py:1178` | ADR-035; Laserregeln nicht definiert | nein |
| S-42 | Anregung aus dem Skript im Messweg (A5-3): gibt es nicht; Skript-Messen nur mit Generator aus (S-32) | Skript | harte Sperre (Funktion nicht implementiert) | O16-Wert, Laserregeln, lesbarer Offset, Erklärung im Freigabe-Objekt, eigener Plan | `ablauf/steuerung.py:2655`; ADR-044 | R-081 (Anregung Soll) vs. ADR-044 | nein |
| S-43 | Probe-Voraussetzungen: Einstellungen gesetzt, Messpunkt gewählt, verbunden, Ruhe, `git_dirty=False`, Betriebssperre, Grenze, Laserprüfung | beides | Sicherung (nach Auflösen der harten Sperren) | `ProbeGesperrt` bzw. ausgegrauter Knopf mit Gründen; kein Gerätezugriff | `ablauf/probe.py:142`; `ablauf/anregung.py:393`; `gui/anregungsleiste.py:574` | R-092 | nein |
| S-44 | Anregungsfenster-Zustandsmaschine: Generator nur in Phase `vorbereitet` beschreibbar; `GeneratorsOn=True` nur mit Grenze und `ausgabe_bereit` (geschrieben, zurückgelesen, gleich Soll); Amplitude plus \|Offset\| ≤ Grenze, auch am zurückgelesenen Ist; fremde Ausgabe wird nie abgeschaltet; Stoppweg `Stop`, `GeneratorsOn=False`, Rücklesen; `Start` nur `Continuous` | beides | Sicherung | `AnregungGesperrt`/`AnregungsFehler` (Alarm bei unvollständigem Stopp); Schließen nur mit bestätigtem Stopp | `ablauf/anregung.py:393`, `626`; `geraet/com/richtlinie.py:726`, `838`, `867`; `geraet/com/anregung_zugriff.py` | ADR-035, ADR-037 | nein |
| S-45 | Generator muss vor der Probe als aus gelesen sein; Gerät muss gestoppt sein | beides | Sicherung | `AnregungGesperrt(generator_an / geraet_nicht_bereit)` | `ablauf/anregung.py:476`, `450` | ADR-035 | nein |
| S-46 | Während der Probe: kein Durchgang, kein Einstellungswechsel, Trennen und Gerätetausch stoppen zuerst | beides | Sicherung | Befehl verworfen | `skript.md` Abschnitt 9; `ablauf/steuerung.py:2347` | ADR-035 | nein |
| S-47 | Nicht prüfbare Punkte (50 Ohm/hochohmig, Verstärker, PSV „Signal begrenzen“) | beides | Hinweis | im Protokoll als Hinweis (`HINWEISE`) | `ablauf/anregung.py:84` | O15 2.9 | nicht prüfbar |
| S-48 | Messpunkt/Laser: Software setzt weder Messpunkt noch Laser; `waehle_messpunkt` ist nur Auswahl der Software | beides | harte Sperre (siehe S-21) | siehe S-21 | `skript.py:1178` | `skript.md` Abschnitt 9 | nein |
| S-49 | Generator aktiv in der `.set`: Die `.set` wird mit Gruppe `Acquisition` geladen; deren Generatoreinstellung gelangt ohne Grenzprüfung ins Gerät, `ScanEx` startet sie | **GUI** (Skript: durch S-32 abgefangen) | **Lücke**: nur Hinweis (S-33) | siehe Frage 2 (a) | `geraet/com/richtlinie.py:76`; `ablauf/steuerung.py:2655` (Bedingung `skript_freigabe is not None`) | ADR-044 (Konsequenz) | nein |

---

## Frage 2: Was verhindert heute welchen Weg?

Legende der Ersatzspalte: *Weg* = organisatorisch (nur Konfiguration/Entscheidung), Code = Entwicklung nötig.

### (a) Messung aus der Oberfläche
**Keine harte Sperre** verhindert sie: Mit `--psv`, Trockenlauf der ersten Messung, Wechsel nach MESSEN und Eintippen von `MESSEN` ist die Messung möglich. Was fehlt, ist die **Gerätebestätigung** (kein Scan jemals am Gerät). Offen und entscheidungsrelevant:
- Ein in der `.set` aktiver Generator wird in der GUI **nur gewarnt** (S-33), nicht verweigert (S-32 gilt nur im Skript). Die Amplitudengrenze greift dort nicht, der Offset ist unlesbar. Ersatz-Sicherung: dieselbe fail-closed Generatorprüfung wie im Skript (Code, klein), oder bewusste Entscheidung, dass der Mensch vor Ort verantwortet (dann bleibt der Hinweis).
- `git_dirty` und Betriebssperre gehören nicht zu den 6 GUI-Freischaltbedingungen (Sperre greift beim Betriebsartwechsel, `git_dirty` nicht): Entscheidung, ob die GUI wie das Skript `git_dirty=False` verlangt.
- Zeitlimit-Pflicht und Fehlerpolitik gelten nur im Skript; in der GUI gilt der Standard 600 s und Nachfrage (Person ist da).

### (b) Messung aus dem Skript
Implementiert, **keine harte Sperre**, nur Sicherungen S-01 bis S-11, S-32. Hindernisse bis zum Dauerbetrieb:
1. Gerätetest C7 ist nicht ausgeführt (Nutzer, Messrechner). Bis dahin nicht als funktionsfähig melden.
2. `git_dirty` muss am Messrechner als `False` bekannt sein (Installationsart klären, S-04); sonst ist jede Skript-Messung gesperrt. Organisatorisch.
3. Die Verweigerungsschritte der Prüfanleitung scannen bei Versagen der Verweigerung: Aufbau/Laserfreigabe für einen Scan vorher durch Verantwortliche klären (Plan Q8).

### (c) Messung mit Anregung/Generator
**Harte Sperren:** S-40 (Grenze ohne Wert), S-41 (keine Laserprüfung), S-42 (A5-3 nicht implementiert), S-45 (Probe verlangt Generator „aus“ vor dem Start).
- *Probe aus GUI/Skript:* braucht S-40 (Eintrag 10 V durch den Nutzer am Messrechner, organisatorisch) und S-41 (Laserregeln festlegen, dann Code: Prüffunktion verdrahten). Danach greifen S-43 bis S-46 als Sicherung. Hardwaretest V7/M11 steht aus.
- *Anregung im Messweg (A5-3):* zusätzlich Code: aktiven Generator mit Grenze, zurückgelesener Amplitude (und Offset, Lesbarkeit offen O16) zulassen, ausdrückliche Anregungserklärung im Freigabe-Objekt, Anbindung an die bestehende Zustandsmaschine; der Plan fehlt. Ersatz-Sicherung: S-44 plus aufgeweitetes S-32 („aus, oder aktiv und innerhalb der Grenze“). `ScanEx`-Verhalten mit aktivem Generator ist am Gerät/vom Hersteller zu klären ([HB] 8-3).

### (d) Laser-/Messpunktsteuerung
**Harte Sperre** S-21/S-48 (`SetLaserOn`, `SetSelectedMeasPoints`, `AutoFocusLaser` in `NIE_KATALOG`), dazu S-41 (Laserregeln undefiniert). Vorgabe bleibt: Die Software setzt Laser und Messpunkt nie. Wer Laser oder Messpunkt bewegt (PSV beim Scan, beim `Start(Continuous)`; die Anregungsleiste warnt, der Laser fahre zum Messpunkt), tut es über PSV selbst. Entfallen würde die Sperre nur durch neue Anforderung, Laserregeln, Richtlinien-Änderung, Plan und Test; **nicht empfohlen**, ohne neuen Auftrag.

---

## Empfehlung (keine Umsetzung)

**1. Rein organisatorisch (nur Eintrag/Entscheidung, kein Code):**
- S-40: `generator_amplitude_max_v` in der Messrechner-Konfiguration eintragen (Nutzer, 10 V); nie in Repo-Konfiguration.
- S-04: Installationsart des Messrechners klären (Git-Ordner oder Wheel mit `_build_info.json`), damit `git_dirty=False` bekannt ist.
- C7: Gerätetest Skript-Messen und GUI-Messen am Messrechner durchführen, vorher Laserfreigabe des Aufbaus für einen Scan (Q8) einholen. Ohne diese Bestätigung bleibt der Stand „nicht am Gerät bestätigt“.
- Laserregeln definieren (Nutzer, Betreuer): Voraussetzung für S-41.

**2. Braucht Code (nach Plan und Freigabe):**
- S-41: Laserprüfung als Funktion implementieren und in `__main__.py` und `skript.oeffne` an die `Sitzung` übergeben; erst nach festgelegten Laserregeln.
- S-49/S-33: Generatorprüfung der GUI auf das Niveau des Skripts anheben oder die Entscheidung dokumentieren.
- S-42 (A5-3): Anregung im Messweg, eigener Plan und ADR, erst nach O16-Eintrag, Laserregeln und Klärung des Offset-Lesens.
- Optional, wenn gewünscht: GUI-Freischaltung um `git_dirty=False` ergänzen; Wiederholzähler-Lücke (S-10) schließen.

**3. Bewusst als Sicherung belassen:**
- Gerätesicherheit: S-20 bis S-22 (Whitelist, Default deny, `NIE_KATALOG` für Laser/Messpunkt/Service), S-26 (fremde Messung nie anfassen), S-32 und S-44 (Generator nur aus bzw. nur im Fenster, Grenze, Stoppweg), S-31 (Zeitlimit, Hänger, Wächter), S-12/S-13 (Betriebssperre).
- Datenverlust: S-27 (nie überschreiben), S-15 (Ordnerregeln), S-16 (Bandbreite), S-29 (Rücklesen und Vergleich).
- Personensicherheit: Generator/Shaker (S-32, S-40, S-44, S-47) und Laser (S-21, S-41).
- Verantwortung unbeaufsichtigt: S-01 bis S-03, S-09, S-10 (Freigabe, Zeitlimit, Fehlerpolitik); sie sind die Sicherung, die an die Stelle der Person tritt (N6).
- Die Sperren S-06 (MESSEN nie als Startbetriebsart) und S-34 (`--start-psv` nur mit `JA`) sind Entwurfsentscheidungen; sie könnten entfallen, kosten aber nichts. Empfehlung: lassen.

**Annahmen und Grenzen:** Zeilennummern können sich bei Änderungen verschieben. Wirkung auf Skript vs. GUI aus dem Code abgeleitet, nicht ausgeführt. Ob PSV beim `Start(Continuous)` bzw. `ScanEx` Laser und Spiegel bewegt, ist am Gerät nicht belegt (Q8 offen). Vom Nutzer genannte 10 V sind nirgends eingetragen und nicht übernommen.
