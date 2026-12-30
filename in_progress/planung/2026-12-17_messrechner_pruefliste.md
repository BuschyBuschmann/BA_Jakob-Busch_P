# Messrechner-Prüfliste

> **Überholt seit 2026-12-30** durch `in_progress/versuche/naechster-termin_messrechner/gesamttest_0.4.0.md`. Block J gilt nicht mehr: Die Probe-Anregung ist mit Pflichtgrenze je Start möglich (ADR-059).

**Stand:** 2026-12-17, Block F und Sicherheitsrahmen nachgeführt am 2026-12-21 (nach Sperren-Umbau und A5-3) · **Status:** ungeprüft. Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.
Ergebnisse werden in der Spalte „Ergebnis“ eingetragen und danach per `/laborbuch` festgehalten.

**Zweck:** Eine Reihenfolge für den nächsten Messrechner-Termin. Die Schritte stehen ausschließlich in den
Quelldateien; diese Liste verweist nur darauf und erfindet keine neuen Schritte.

**Abkürzungen für Quellen:**
- **NT** = `in_progress/versuche/naechster-termin_messrechner/`
- **ST** = `software/docs/`
- **LB** = `in_progress/laborbuch/`
- **PL** = `in_progress/planung/`

Alle Pfade sind relativ zum Projektstamm `/home/user/BA_Jakob-Busch_P`.

---

## 1. Sicherheitsrahmen

- **Generator und Anregung:** Für alle Punkte gilt Generator aus (Shaker getrennt oder Verstärker aus).
  Ausnahmen sind allein Block F: die Schritte 5b und 8 (Generator in der `.set` bewusst aktiv, Shaker getrennt,
  Verstärker aus; die Software soll den Scan verweigern) und die Stufe 3 der Anregung im Messweg (FA3, A5-3, ADR-051)
  mit kleinster Amplitude (Quelle: ST `pruefanleitung_skript_messen.md`, Schritte 5b, 8 und Abschnitt „Anregung im Messweg“).
  Die Probe-Anregung (V7, M11) ist im Code weiter gesperrt.
- **`generator_amplitude_max_v`:** Im Repository hat dieser Schlüssel **keinen Wert**. Er steht weder in
  `software/konfig/` noch in einer Messrechner-Konfiguration. Den Eintrag nimmt nur der Nutzer am Messrechner
  vor (TODO.md, O16; ST `skript.md`, Abschnitt 9). Ohne Wert ist die Probe-Anregung gesperrt. Im Messweg
  (A5-3) gilt stattdessen die Pflichtgrenze `anregung_amplitude_max_v` je Freigabe (höchstens 10 V, fest im Code); dieser
  Wert wird mit dem Aufruf übergeben und steht nicht in dieser Liste.
- **Laser und Messpunkt:** Die Software setzt nie einen Messpunkt und schaltet nie einen Laser
  (`SetSelectedMeasPoints` und `SetLaserOn` sind verboten; ST `skript.md`, Abschnitt 9).
- **Keine Prüfung als bestanden melden.** Eine Abweichung vom Soll-Zustand ist ein **Befund**: Meldung
  wörtlich, Rückgabewert (`$LASTEXITCODE` bzw. Exit-Code), Uhrzeit, Ordner und ggf. Foto notieren. Vor Ort nichts ändern.
- **Echte E-Mails (Block H):** Daniel und Florian vorher informieren. Adressen nur in der lokalen Datei
  `benachrichtigung.json` auf dem Messrechner, nicht im Repository und nicht in Protokollen oder Fotos.
- **Installationsart und Git-Hash** vor jedem Lauf mit Messung notieren (Block F). Sie blockieren das Messen nicht; ein unbekannter oder lokal geänderter Stand steht nur als Hinweis im Messprotokoll.
- **Sperrzustand:** Die Betriebssperre (`python -m ldv_automation sperre`) ist nur bei Blöcken mit Skript-Messung relevant.

---

## 2. Reihenfolge im Überblick

| Block | Inhalt | Art | Quelle |
|---|---|---|---|
| A | Vorbereitung und Zustand von PSV | nur prüfen | NT `pruefanleitung_einstellungen_lesen.md`, Vorbereitung |
| B | M0: PSV-Einstellungen lesen | nur lesend | NT `pruefanleitung_einstellungen_lesen.md` |
| C | R-002: Warnung bei mehreren PSV-Prozessen | Startdialog und Prozessliste | ST `skript.md`, Abschnitt 12 |
| D | Skript-Kurzprüfung FL1 bis FL4 | Skript, keine Messung | NT `pruefanleitung_skript_flaky.md` |
| E | R-024: Achsenabgleich nach dem Scan | eine Messung, Generator aus | ST `achsenabgleich.md`, Ablauf G |
| F | R-081: Skript-Messung ohne Person (A5-2) mit Direktstart in MESSEN und Anregung im Messweg (A5-3) | echte Messungen, Generator aus; FA3 mit Anregung | ST `pruefanleitung_skript_messen.md`, Schritte 1 bis 10 (einschließlich 5a, 5b) und Stufen der Anregung im Messweg |
| G | Sichtprüfungen Oberfläche (125 % Schrift, 1366×768) | nur Ansicht | NT, TODO.md, LB, s. unten |
| H | Outlook-Benachrichtigung BN1 bis BN11 | echte Mails, keine PSV | NT `pruefanleitung_benachrichtigung.md` |
| I | Schreibende PSV-Punkte M4b (3.1 bis 3.5) und PL-M7 | schreibt in PSV, nur mit Nutzer | PL `2026-12-09_PL-090b_m4b-zuruecklesen-set.md`, TODO.md |
| J | Gesperrt: V7 (Hardwaretest der Probe) | **nicht ausführen** | LB `2026-12-10_R092-M9-probe-anregung.md` |

---

## Block A: Vorbereitung

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| A1 | PSV installiert und gestartet | NT `pruefanleitung_einstellungen_lesen.md`, Vorbereitung 1 (Prozessname prüfen mit `Get-Process`) | PSV im Datenerfassungsmodus, keine Messung, **kein Einstellungsdialog offen**, Prozessname enthält „psv“ | |
| A2 | — | NT `pruefanleitung_einstellungen_lesen.md`, Vorbereitung 1 | Generator aus (Shaker getrennt oder Ausgang aus) | |
| A3 | Skript-Build installiert | NT `pruefanleitung_skript_flaky.md` (Einleitung): neues Build mit K-FLAKY-Stand, Git-Hash notieren (nur zur Dokumentation) | Git-Hash: ________ | |

---

## Block B: M0, PSV-Einstellungen lesen (nur lesend)

Skript: `software/tools/erkundung/psv_einstellungen_erkunden.py`. Es schreibt keine PSV-Einstellung.
Verweis: NT `pruefanleitung_einstellungen_lesen.md`, Schritte 1 bis 10. Abbruchkriterien dort.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| B1 | A1, A2 | Schritt 1 (`import win32com.client`) | keine Ausgabe | |
| B2 | B1 | Schritt 2 (Skriptlauf, Ausgabeordner **nicht** unter `PyCharmProject`) | `Status: vollstaendig`, Exit-Code 0 | |
| B3 | B2 | Schritt 3 (PSV ansehen) | keine Dialoge, kein Laser- oder Spiegelzug, Generator unverändert aus | |
| B4 | B2 | Schritt 4 (Abschnitt „ProgIDs (Registry, V4)“) | Liste `PolyDigitalFilters.*` mit CLSID; leere Liste ist ein Befund | |
| B5 | B2 | Schritt 5 (Abschnitte Kanäle, Trigger, SE, Generator) | Werte je Property (Enum als Zahl) oder `FEHLER`; erwartet: `InputRange` am Vibrometerkanal mit „unterstützt keinen Eingangsbereich“ | |
| B6 | B2 | Schritt 6 (`WindowFunction`, `WindowFunctionParams` je Kanal) | nur Ist-Stand notieren (Umstellen wird in M7 geprüft) | |
| B7 | B2 | Schritt 7 (Kanäle mit „Inv.“) | nur dokumentieren; Referenz 2026-11-23: Ref1 `m/s² / V`, 987,91 | |
| B8 | B2 | Schritt 8 (Vibrometer Weg A und Weg B) | je Weg Werte oder Fehler; notieren, welcher Weg lesbar ist | |
| B9 | B2 | Schritt 9 (Dateien prüfen) | Benutzername und Pfade vor dem Upload entfernt | |
| B10 | B2 | Schritt 10 | PSV hat sich nicht verändert (Dialog, Anzeige, Generator) | |

---

## Block C: R-002, Warnung bei mehreren PSV-Prozessen

Verweis: ST `skript.md`, Abschnitt 12, „Am Messrechner prüfen“; LB `2026-12-16_b3a-psv-prozesse.md`, Offene Punkte.
**Vorsicht:** Den Startdialog nur bis zur Warnung prüfen. Ob das ohne Durchgangsstart möglich ist, ist aus den
Quellen nicht eindeutig (offen für den Nutzer). Generator aus.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| C1 | A1 | ST `skript.md` 12, Punkt (1): ein PSV-Prozess laufen lassen | im Startdialog **keine** Prozesswarnung; im Messprotokoll genau eine PID | |
| C2 | C1 | ST `skript.md` 12, Punkt (2): zweiten PSV-Prozess starten | Warnung mit beiden PIDs vor dem Start; beide PIDs im Protokoll; Start weiterhin möglich | |
| C3 | C2 | ST `skript.md` 12, Punkt (3): PIDs mit Task-Manager (Details, Spalte PID) vergleichen | Übereinstimmung | |
| C4 | C1 | ST `skript.md` 12, Punkt (4): Bildname prüfen | Bildname `PSV.exe`; sonst `psv_prozessname` anpassen (Befund) | |
| C5 | C1 | LB `2026-12-16_b3a-psv-prozesse.md`, Offene Punkte 5 | `tasklist` mit absolutem Pfad funktioniert am Messrechner; Prozessname trifft zu | |
| C6 | C2 | LB `2026-12-16_b3a-psv-prozesse.md`, Offene Punkte (Sichtprüfung) | Warnzeile im Startdialog bei 125 % Systemschrift lesbar, nicht abgeschnitten | |

---

## Block D: Skript-Kurzprüfung FL1 bis FL4 (ohne Messung)

Verweis: NT `pruefanleitung_skript_flaky.md`. Die Befehle stehen in NT `pruefanleitung_skript.md` (SK14, SK17, SK18, SK16),
die zusätzliche Erwartung steht hier. Prüfung z. B. mit `Select-String` auf `durchgang.ereignisse.jsonl`.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| FL1 | A1 bis A3 | SK14 (`--modus trockenlauf`, Pausenpunkt `bestaetigen`) | Rückgabewert 0; **kein** `befehl_verworfen` in der Ereignisdatei | |
| FL2 | FL1 | SK17 (`--pausenpunkt fragen`), erster Lauf mit ENTER | „ENTER zum Bestaetigen“ erscheint **genau einmal** je Pausenpunkt; kein `befehl_verworfen` | |
| FL3 | FL2 | SK18 (a), (b), (c) (Fehlerprobe) | (b) und (c): je Fehler genau eine `fehlerentscheidung`-Zeile; (a) `ANHALTEN`: keine Entscheidung (nur notieren); überall kein `befehl_verworfen`; danach `sperre` meldet „Frei.“ | |
| FL4 | FL3 | SK16 (`--pausenpunkt anhalten`) | Rückgabewert 1; `Skript_Mitte` zeigt „Angehalten: pausenpunkt …“ | |

Hängt ein Lauf im Wartezustand: Rückgabewert und letzte Zeilen der Ereignisdatei sichern, Lauf mit Strg+C beenden,
danach SK22 oder SK24 (NT `pruefanleitung_skript_flaky.md`). Das ist ein Befund.

---

## Block E: R-024, Achsenabgleich nach dem Scan

Verweis: ST `achsenabgleich.md`, Ablauf G (Schritte 0 bis 5). Voraussetzung: eine normale Messung mit einem Punkt,
Generator aus, Messfreigabe wie sonst. Das Protokoll liegt als `<Basisname>.protokoll.json` neben der Messdatei.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| E0 | Software installiert | Schritt 0 (Simulator) | Meldung „Achse nicht prüfbar: Messdatei nicht lesbar …“ (ohne „Warnung:“); **erwartet, kein Befund** | |
| E1 | Messung mit Standardeinstellung (z. B. 1600 Linien, 1000 Hz) | Schritt 1 | Messung `fertig`; Ereignis `achse_geprueft`; `achsenabgleich.status = "geprueft"`; `soll.linien` und `ist.linien` gleich der PSV-Linienzahl | |
| E2 | E1 | Schritt 2 (Werte ablesen, PowerShell-Befehl aus der Anleitung) | `soll.delta_f_hz` und `ist.delta_f_hz` stimmen bis etwa 1e-6 überein; `delta_f_psv_hz` nur notieren (Einheit offen) | |
| E3 | E1 | Schritt 3 (andere Linienzahl) | wie E1, mit neuer Linienzahl in `soll` und `ist` | |
| E4 | E1 | Schritt 4 (optional, nur lesend: `lese_fft_kopf` auf die Messdatei) | gleiche Linienzahl und Δf wie `achsenabgleich.ist` | |
| E5 | nur bei Startfrequenz ungleich 0 | Schritt 5 (Zoom-FFT) | Status `nicht_pruefbar` mit Hinweis auf die Startfrequenz; Messung trotzdem `fertig` | |

Hinweis: Status `abweichung` ist am Gerät nicht auslösbar und nur im Simulator getestet. Das Verhalten bei einer echten Abweichung ist offen.

---

## Block F: R-081, Skript-Messung ohne Person (A5-2, A5-3)

Verweis: ST `pruefanleitung_skript_messen.md`, Schritte 1 bis 10 einschließlich 5a und 5b sowie Abschnitt „Anregung im Messweg“ (Prüfskript dort im Abschnitt „Prüfskript“). Stand der Software: nach Sperren-Umbau und A5-3, die Re-Reviews zu A5-3 sind abgeschlossen (Freigabe nach der dritten Korrekturrunde); am Gerät ist nichts bestätigt.
Aufruf je Schritt: `& $PY $SK --schritt <name> --messdaten "$T\daten" --set $SET`.

**Vor Schritt 1 (Voraussetzungen, alle aus der Quelle):**
- Freigabe des Aufbaus für einen Scan durch die Verantwortlichen bzw. den Betreuer einholen (Plan Q8, offen).
- Installationsart und Git-Hash notieren. Der Git-Stand blockiert das Messen nicht (ADR-052); bei `git_dirty = true`
  oder unbekanntem Stand steht nur ein Hinweis im Protokoll (`einschraenkungen`).
- Ein Trockenlauf vor der Messung ist im Skript nicht mehr Pflicht (Schritt 5 prüft das Messen ohne vorherigen Trockenlauf).
- Abgleichstatus vorher fotografieren; der Trockenlauf ersetzt den geladenen Abgleich, am Ende Ausgangsstand laden.
- PSV: nur ein Skript, ein Prozess, kein PSV-Dialog offen, Erfassungsmodus, `SuppressMessagesForAutomation` aktiv.

**Achtung:** Die Schritte 5, 5a, 6 und 7 lösen einen **echten Scan** aus (Generator aus). Schritt 7 stoppt ihn über das Zeitlimit.
Die Schritte 1 bis 3, 5b, 8 und 9 prüfen die Verweigerung; fällt sie aus, startet `ScanEx` einen aktiven Generator selbst. Deshalb dort
Shaker getrennt und Verstärker aus. Bleibt der Gerätezustand unklar (`GeraetUnklar`), PSV am Gerät prüfen; die Betriebssperre
bleibt verwaist (`python -m ldv_automation sperre`, Aufheben nur nach Prüfung mit `--aufheben`).
Unbeaufsichtigter Lauf erst, wenn die Schritte 1 bis 7 und 10 bestätigt sind. Die Anregung im Messweg (FA1 bis FA3) läuft nie unbeaufsichtigt, bevor sie bestätigt ist; sie kommt zuletzt, mit getrenntem Shaker beginnend.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| F1 | Freigabe Aufbau eingeholt | Schritt 1: `--schritt ohne-freigabe` | `MessenGesperrt` (Text nennt `freigabe`); **kein Scan**; Betriebsart bleibt TROCKENLAUF | |
| F2 | — | Schritt 2: `--schritt ohne-zeitlimit` | `MessenGesperrt` (`zeitlimit_s`); ohne Scan, ohne Wechsel nach MESSEN | |
| F3 | F1 | Schritt 3: `--schritt ohne-freigabe --start-messen` (Direktstart in MESSEN) | `MessenGesperrt` (Text nennt `freigabe`); **kein Scan**; die Sitzung steht in MESSEN, gemessen wird nicht | |
| F4 | F1 bis F3 | Schritt 4: `--schritt trockenlauf` (freiwillig, keine Pflicht mehr) | Trockenlauf ohne Abweichung; kein Scan; keine Messdatei (Trockenlauf misst nie) | |
| F5 | Generator aus; **ohne** vorherigen Trockenlauf | Schritt 5: `--schritt messen` | Wechsel TROCKENLAUF nach MESSEN unter der Sperre; eine echte Messung; `.svd` und `.protokoll.json` am erwarteten Pfad; Feld `skript_freigabe` mit Git-Hash und `git_dirty` nur als Hinweis, `trockenlauf_durchgang_id = null`; `quelle = "skript"` | |
| F5a | Generator aus | Schritt 5a: `--schritt messen --start-messen` | wie F5, aber ohne Betriebsartwechsel (Sitzung startet in MESSEN) | |
| F5b | Shaker getrennt, Verstärker aus, kleinste Amplitude | Schritt 5b: Generator in der `.set` aktiv, `--schritt messen --start-messen --set <Datei>` | `VERWEIGERT` („Generator nicht gelesen aus“), **kein Scan**; der Direktstart ersetzt die Generatorprüfung nicht | |
| F6 | F5 oder F5a | Schritt 6: `--schritt vorpruefung` | M1 fertig; M2 endet als Fehler `vorpruefung`, `versuch = 1`, `DurchgangFehlgeschlagen`; höchstens der Scan von M1 | |
| F7 | F6 | Schritt 7: `--schritt wiederholgrenze --zeitlimit-s 2` | Fehler `zeitlimit`; zwei Wiederholungen (`versuch` 1, 2, 3); nie ein vierter Versuch. **Zwei gleichwertige Varianten:** (a) wie beschrieben; (b) `ScanEx` blockiert bis Scanende, Ergebnis `GeraetUnklar` (Hänger, keine Wiederholung, Sperre verwaist). Welche Variante eintrat, wörtlich notieren. **Keine gilt als bestanden.** | |
| F8 | Shaker getrennt, Verstärker aus, kleinste Amplitude | Schritt 8: Generator in der `.set` aktiv, `--schritt messen --set <Datei>` | `VERWEIGERT` („Generator nicht gelesen aus“), **kein Scan**; Protokoll mit `aktiv=True` | |
| F9 | Shaker getrennt, Verstärker aus | Schritt 9: `.set` ohne Generator (`Count = 0`), `--schritt messen --set <Datei>` | Erwartet: `VERWEIGERT` mit `aktiv=None, Anzahl=0`, kein Scan. Tatsächliches Verhalten wörtlich notieren (Messen wäre Befund zur Annahme) | |
| F10 | F5 läuft (ein Lauf mit Betriebsartwechsel; bei F5a entfällt der Wechsel) | Schritt 10: während Schritt 5 im zweiten PowerShell-Fenster `python -m ldv_automation sperre` | Zustand „gehalten“ (Skript, Prozess-ID) vor, während und nach dem Wechsel; danach frei; Oberfläche meldet `GeraetBelegt` | |

**Anregung im Messweg (A5-3, ADR-051), drei Stufen, zuletzt:** Vorsicht wie in der Prüfanleitung (Shaker getrennt oder Verstärker aus,
kleine Amplitude, Hand am Nothalt). Die Werte (Amplitude, Offset, Grenze) wählt der Nutzer; hier stehen keine Messrechner-Werte.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| FA1 | F5 bis F10 bestätigt oder bewusst übersprungen; Shaker getrennt | Stufe 1: `--schritt anregung --trockenlauf-anregung` | Ergebnis ohne Scan; im Aufrufprotokoll weder Anregungsfenster noch Generatorschreiben | |
| FA2 | F8 und F9 gelaufen | Stufe 2 (nur lesend): die Schritte 8 und 9 | Die Software liest `Count`, `Active` und `GeneratorsOn` und verweigert den Scan; Lesbarkeit des Offsets nach dem ersten Lauf von FA3 im Protokoll nachsehen (`messanregung.vorlauf.ist.offset_v` nicht `null`) | |
| FA3 | FA1, FA2; zuerst Shaker getrennt/Verstärker aus, dann kleiner Pegel mit Shaker | Stufe 3 (messend): `--schritt anregung --amplitude-v <klein> --offset-v 0.0 --grenze-v <knapp darüber>` | Nur Beobachtungen wörtlich notieren: `Active` geschrieben und zurückgelesen, Offset lesbar, `ScanEx` startet und beendet den Generator, danach `GeneratorsOn = false` und `messanregung.nachlauf.ok`; bei Strg+C oder Zeitlimit Generator aus, sonst Gerät unklar mit Alarm. **Nicht als bestanden melden** | |

Je Schritt mit Scan: PSV-Zustand „gestoppt“ prüfen.

---

## Block G: Sichtprüfungen Oberfläche

Nur Ansicht; keine PSV-Änderung. Bei Remotedesktop-Sitzung zusätzlich Remotedesktop-Urteil (G6).

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| G1 | Build mit A6-2 (Chip, Dialog, Symbole) | Sichtprüfung laut LB `2026-12-11_a6-2-benachrichtigung-gui.md` bei 125 % Systemschrift; Symbole ✉ ⏳ | Chip, Dialog und Symbole sichtbar und lesbar (Detailkriterien in der Laborbucheinstellung nachlesen, Quelle TODO.md Zeile 121) | |
| G2 | Fenster verschieden groß | NT `pruefanleitung_animation.md`, AN-12: Fenster 1100×680 und 1366×768; Skalierung 125 % und 150 % | Kein Element überlappt; Bild bei 1366×768 mindestens 600×320 px; Leiste bricht um, schneidet nicht ab; Texte unverschnitten (UI-36) | |
| G3 | Fenster 1100×680 | NT `pruefanleitung_auswerten_vergleich.md`, B7 (Ansicht 1, 2, 3, 5) | Nichts überlappt oder ist abgeschnitten; kompakte Anzeige unter 1200 px Breite | |
| G4 | Ansicht 5 mit vier Serien | NT `pruefanleitung_auswerten_vergleich.md`, B9: zweimal zwischen 1100×680 und 1366×768 wechseln | Auswahlspalte ohne überflüssigen Bildlauf | |
| G5 | Fenster 1366×768 | NT `pruefanleitung_auswerten_vergleich.md`, E3 | Plotbereich mindestens 600×320 px (UI-36); Tabellen in Ansicht 3 vor dem Plot | |
| G6 | Remotedesktop-Sitzung, Animation (Ansicht 4, Modus „Animation“) | NT `pruefanleitung_animation.md`, M7 (Nutzerurteil; **ID-Konflikt, s. Abschnitt 4**) | Drehen, Phasenregler, Wiedergabe bei 5, 10, 20 Bildern/s, Zoom: Urteil flüssig / ruckelt, aber bedienbar / unbrauchbar je Bildrate. UI-38 bleibt offen, bis Jakob bestätigt | |
| G7 | Lokales KS (B2) aktiv | TODO.md Zeile 154: M12 x/y-Orientierung; Normalen an Randpunkten; Ansichten 1, 2, 4 und 6 mit lokalem KS bei 125 %; Animation und Ansicht 6 mit gefüllter Tabelle. Laborbuch `2026-12-16_b2-lokales-ks-kern` und `2026-12-16_b2-g1-gui-lokales-ks` | x/y-Orientierung plausibel; Normalen an Randpunkten innerhalb ca. 2°; Ansichten ohne Fehl-Darstellung. Keine PSV-Referenz vorhanden | |

---

## Block H: Outlook-Benachrichtigung BN1 bis BN11 (echte Mails)

Verweis: NT `pruefanleitung_benachrichtigung.md`. Kein PSV-Zugriff. **Es gehen echte E-Mails heraus.** Daniel und Florian
vorher informieren. Versand nur mit Jakob. Adressen nur in `$BUCH` (lokale Datei), nie in Ausgaben oder Protokollen.
Variablen `$PY`, `$ARB`, `$BN`, `$BUCH`, `$KONF` nach der Anleitung setzen.

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| BN1 | Outlook geöffnet und angemeldet; kein „neues Outlook“ aktiv | Abschnitt A, BN1 (`import win32com.client, pythoncom`) | „pywin32 ok“; das neue Outlook ist aus (keine COM-Schnittstelle); Version und Typ notiert | |
| BN2 | Adressbuch und Konfiguration angelegt | BN2 (`lade_adressbuch`) | Namen, Standard `('Daniel', 'Florian')` und SHA-256 notiert; **keine** Adresse in der Ausgabe | |
| BN3 | — | BN3 (`& $PY $BN`, ohne `--konfig`) | Attrappe; Rückgabewert 0; **keine** Mail | |
| BN4 | — | BN4 (`--an Niemand`) | Abbruch mit Namen; Rückgabewert 1; **keine** Mail | |
| BN5 | BN1 bis BN4; eigene Adresse im Adressbuch | BN5 (`--an Jakob`) | `outlook  Jakob  uebergeben`; Rückgabewert 0; Eingang Betreff „LDV: Testnachricht“; Ordner und Dauer notieren | |
| BN6 | BN5 bestanden | BN6 (ohne `--an`, Standard Daniel und Florian) | Zwei Zeilen `uebergeben`; Rückgabewert 0; Eingangskontrolle bei Daniel und Florian | |
| BN7 | BN5, BN6 | BN7 (Sicherheitsdialog beobachten) | Ohne Dialog nichts; mit Dialog und ohne Bestätigung nach 30 s `zeitlimit`, Rückgabewert 1, kein Endlosstopp. Wortlaut notieren | |
| BN8 | Outlook beendet (`Get-Process OUTLOOK` leer) | BN8 (`--an Jakob`) | Nichts hängt; Verhalten notieren (Outlook startet oder `fehler`). Danach Outlook wieder starten | |
| BN9 | Neues Outlook nur ansehen, nichts dauerhaft ändern | BN9 (`--an Jakob`) | `fehler (Outlook: …)`, Rückgabewert 1, keine Mail, keine Adresse. Danach klassisches Outlook wieder einstellen | |
| BN10 | BN5 bestanden | BN10 (`--an Jakob --durchgang`) | Testnachricht und drei Zeilen `uebergeben`; Rückgabewert 0; Eingang mit 4 Mails (Test, zwei „Messung fertig“, „Durchgang abgeschlossen“) ohne Pfad, Fehlertext oder Messwert | |
| BN11 | BN10 | BN11 (Lauf mit festem Ordner `bn_test`, `Select-String`-Prüfung) | Erste Suche: **keine** Treffer für die Domain; zweite Suche: `"art": "benachrichtigung"` und `benachrichtigung_zustellung` mit `uebergeben`, Kanal `outlook`; `adressbuch_sha256` gleich BN2 | |

---

## Block I: Schreibende PSV-Punkte (nur mit Nutzer)

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| I1 (M4b 3.1) | Ausgangs-`.set` vorher von Hand sichern; nur mit Nutzer | PL `2026-12-09_PL-090b_m4b-zuruecklesen-set.md`, Abschnitt 3.1: `Settings.Save` per COM bei GESTOPPT, mit und ohne offenem Dialog, Dauer, Dateiinhalt, `SuppressMessagesForAutomation` | **Nicht belegt.** Ergebnis notieren; nicht als bestanden melden | |
| I2 (M4b 3.2) | nur mit Nutzer | PL PL-090b, 3.2: Lesen bei offenem Einstellungsdialog | Verhalten unbekannt; notieren | |
| I3 (M4b 3.3) | nur mit Nutzer | PL PL-090b, 3.3: `Settings.Load` mit Lademaske, auch unvollständige `.set` | Verhalten notieren; Wirkung auf Messpunkte und Abgleich vermerken | |
| I4 (M4b 3.4) | nur mit Nutzer | PL PL-090b, 3.4: Messmodus nach Laden einer `.set` mit anderem Messmodus | Gerät ungeprüft; notieren | |
| I5 (M4b 3.5) | nur mit Nutzer | PL PL-090b, 3.5: Dauer von `Settings.Save` messen (Oberfläche blockiert bis 60 s) | Dauer notieren; über ca. 1 s: Variante B (asynchron) durch den Nutzer entscheiden | |
| I6 (PL-M7) | nur mit Nutzer | TODO.md Zeile 137: M7 Messrechner-Schreiben (PL-090). **Keine Prüfanleitung vorhanden**, Schritte offen (**ID-Konflikt, s. Abschnitt 4**) | Nicht ausführbar ohne Nutzer und ohne Anleitung. Stand bleibt „nicht bestätigt“ | |

Hinweis: TODO.md Zeile 111 vermerkt, dass die Prüfanleitung für M4b noch nicht erstellt ist. Die Punkte I1 bis I5 stammen aus PL-090b, Abschnitt 3.

---

## Block J: Gesperrt (nicht ausführen)

| ID | Voraussetzung | Schritte (Verweis) | Soll-Zustand | Ergebnis (vom Nutzer auszufüllen) |
|---|---|---|---|---|
| J1 (V7) | Entfällt: Probe-Anregung im Code gesperrt (Pflichtwert und Entfall der Laserprüfung beschlossen, nicht umgesetzt) | LB `2026-12-10_R092-M9-probe-anregung.md`, Zeile 49 (Hardwaretest V7 mit kleinster Amplitude, Shaker getrennt, nur mit Nutzer); ST `skript.md`, Abschnitt 9 | **Nicht ausführen.** Hardwaretest der Probe-Anregung nur mit Nutzer | |
| J2 (O16) | Nutzer am Messrechner | `generator_amplitude_max_v` eintragen (Wert nur durch den Nutzer; **kein Wert in dieser Liste oder im Repository**; höchstens 10 V) | Eintrag vorhanden: ja / nein. Die Laserprüfung entfällt laut Entscheidung vom 2026-12-21, die Probe bleibt im Code gesperrt, bis das umgesetzt ist | |

---

## 4. Konflikte und offene Punkte in den Quellen

1. **M7 ist doppelt belegt:** PL-090 Messrechner-Schreiben (TODO.md Zeile 137, PL-090b) und Animation-Nutzerurteil
   (`pruefanleitung_animation.md`). Hier als G6 (Animation) und I6 (PL-M7) geführt. Bitte die ID klären.
2. **M12 ist doppelt belegt:** `ablaufplan.md` (Indiz η im 3D-Abgleich, Sollwert in M13) und TODO.md Zeile 154
   (B2, x/y-Orientierung im lokalen KS). Hier nach TODO.md (G7) geführt.
3. **V7 ist doppelt belegt:** Hardwaretest der Probe-Anregung (`skript.md`, Abschnitt 9; LB R092-M9, M10, A3) und
   V6/V7 in FA-B10 („Auswertung über PSV hinaus“, `ablaufplan.md` Zeile 160). Hier nach der Probe-Bedeutung (J1) geführt.
4. **Fundort der Anleitungen:** Die Prüfanleitungen liegen in NT, nicht in `software/docs/` oder `laborbuch/`.
   Gefunden wurden nur `skript.md` Abschnitt 12 und 13 sowie die beiden Anleitungen in `software/docs/`.
5. **Nicht gefunden:** Eine eigene Prüfanleitung für M4b (TODO.md Zeile 111) und für M7 (PL-090) existiert nicht.
6. **Schritte 5b und 8 in F:** Der Generator ist in der `.set` aktiv, aber am Gerät getrennt bzw. aus. Das ist eine Ausnahme vom Grundsatz „Generator aus“ und
   gilt nur dort; dazu kommt FA3 mit kleinster Amplitude.
7. **Keine Werte eingetragen:** Ein Wert für `generator_amplitude_max_v` steht in keiner Quelle dieser Liste im Repository.
   TODO.md Zeile 147 nennt einen Nutzerwert, dieser ist hier bewusst nicht übernommen.

## 5. Nicht in dieser Liste

- Die übrigen Prüfanleitungen in NT (`pruefanleitung_abgleich.md`, `pruefanleitung_auswerten*.md`, `pruefanleitung_animation.md`
  außer M7, `pruefzettel.md`, `checkliste_montag.md`) sind nicht enthalten. Sie wurden nicht angefordert.
- Die Probe-Anregung ist im Code gesperrt (S-40, S-41 beschlossen, nicht umgesetzt). Laser und Messpunkt setzt die Software nie.
- Keine Ergebnisse, keine Bestätigungen. Alle Felder „Ergebnis“ bleiben leer, bis der Nutzer sie ausfüllt.
