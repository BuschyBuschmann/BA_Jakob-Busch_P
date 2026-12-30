# Protokoll Gesamttest Version 0.4.0 am Messrechner

Zum Ausfüllen. Die Nummern (GT, ES) stehen in `gesamttest_0.4.0.md` und `pruefanleitung_einstellungen_schreiben.md`.
Ergebnis je Schritt: **ok** (so beobachtet und bestätigt), **Befund** (Nummer aus Abschnitt 12) oder **nicht durchgeführt** (mit Grund).
Keine E-Mail-Adressen, keine Zugangsdaten eintragen.

## 1 Kopf

| Feld | Eintrag |
|---|---|
| Datum, Beginn, Ende | |
| Anwesende | |
| Prüfling, Lagerung | |
| Raumtemperatur | |
| PSV-Version (GT-203) | |
| Version und Git-Hash der Software (GT-006) | |
| SHA-256 des Wheels (`STAND.txt`) | |
| Python-Version, Umgebung (aktualisiert oder frisch) | |

## 2 Freigaben

| Freigabe | Name | Datum, Uhrzeit | Bemerkung |
|---|---|---|---|
| Scan ohne Anregung, Laserregeln | | | |
| Anregung mit Shaker | | | |
| Weg zum Abschalten des Lasers (vom Betreuer eingetragen) | | | |
| Höchste Amplitude (vom Betreuer festgelegt) | | | Wert: ________ V |
| Verstärkerpegel mit Shaker (vom Betreuer festgelegt) | | | |
| Zulässige Streuung der Wiederholungen (vor GT-709 vereinbart) | | | f: ______ ζ: ______ γ²: ______ |

## 3 Teil 0: Installation

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-001 Datensicherung | | Dateizahl: |
| GT-002 Prüfsummen | | Dateien: ____ falsch: ____ |
| GT-003 Python, Stand vorher | | |
| GT-004 Installation | | |
| GT-005 pip check | | |
| GT-006 Version, Git-Hash | | |
| GT-007 Importe | | |
| GT-008 Selbsttest | | |
| GT-009 Vergleich vorher, nachher | | |
| GT-010 Sperre | | Pfad: |

## 4 Teil 1 und 2: Simulator und Lesen

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-101 Skript | | |
| GT-102 Start der Oberfläche | | Startdauer: ____ s |
| GT-103 Warteschlange bearbeiten | | |
| GT-104 Einfügen während des Laufs, Pausenpunkt | | |
| GT-105 Pause, Abbruch | | |
| GT-106 Lesbarkeit | | |
| GT-201 Ausgangsstand gesichert | | Foto-Nr.: |
| GT-202 Sperre Skript | | |
| GT-203 Verbinden | | PSV-Version: ____ Punkte: ____ |
| GT-204 Einstellungen lesen | | |
| GT-205 Erkundung | | Status: |
| GT-206 Prozessname | | |
| GT-207 Mittelungszahl je Punkt | | Label 288: ____ 162: ____ 310: ____ verschieden: ____ |
| GT-208 Sperrtests SK10 bis SK13, SK21 bis SK24 | | |
| GT-209 Generatorstand lesbar | | Anzahl: ____ GeneratorsOn: ____ Aktiv: ____ Amplitude: ____ V Offset: ____ V alles lesbar: ☐ ja ☐ nein, nicht lesbar: ____ |

## 5 Teil 3: Trockenlauf

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-301 Trockenlauf Skript | | Dauer: |
| GT-302 Protokoll | | Bandbreite: ____ Mittelung: ____ |
| GT-303 Ablehnung 5600 Hz | | Stufen: |
| GT-304 Messsperre | | |
| GT-305 Trockenlauf Oberfläche | | |
| GT-306 Abgleich | | Qualität: ____ η: ____ Einheit in PSV: ____ |
| GT-307 Zwei Prozesse | | |
| GT-308 Fehlerfälle | | |

## 6 Teil 4: Scan ohne Anregung

`kurz_9punkte.set`: Punkte ____ Bandbreite ____ Linien ____ Fenster ____ Mittelung ____ Generator ____

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-401 Scan | | Ordner: |
| GT-403 Frequenzachse | | Status: ____ Δf Soll: ____ Ist: ____ PSV: ____ |
| GT-404 Datei lesen | | |
| GT-405 Skriptmessung | | |
| GT-406 Verweigerungen | | |
| GT-407 Vorprüfung | | |
| GT-408 Wiederholgrenze | | Variante: |
| GT-409 Abbruch | | Sekunden bis Stopp: |

GT-402 Ablesetabelle:

| Zeichen | Ereignis | Lauf 1 | Lauf 2 |
|---|---|---|---|
| (a) | Dauer von `ScanEx` in s | | |
| (b) | Scan nachgewiesen, Uhrzeit | | |
| (c) | Datei erscheint, Uhrzeit und Größe | | |
| (c) | letzte Änderung der Datei | | |
| (d) | PSV „läuft“ von | | |
| (d) | PSV „läuft“ bis | | |
| (e) | Durchgang beendet | | |

**`ScanEx` blockiert:** ☐ ja ☐ nein ☐ unklar  **Folge:** GT-705 bis GT-711 ☐ erlaubt (nur bei „nein“) ☐ entfallen (bei „ja“ und „unklar“); GT-712 immer

## 7 Teil 5: Warteschlange und Zeitvergleich

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-501, GT-502 Drei Messungen | | Ordner: |
| GT-503 Dauern | | ____ s, ____ s, ____ s |
| GT-506 Pausenpunkt im Lauf | | |
| GT-507 Fehlerfall ohne und mit Überspringen | | |

Zeitvergleich (GT-502, GT-504, GT-505), je drei Messungen mit `kurz_9punkte.set`:

| Durchlauf | Weg (Hand, Software) | Beginn | Ende | Gesamtdauer | Bedienzeit | fehlgeschlagen |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |
| 6 | | | | | | |

## 8 Teil 6: Einstellungen

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-601 / ES1 Laden | | Dauer: |
| GT-602 / ES2, ES3 Setzen | | |
| GT-603 / ES4 Speichern | | Dauer: ____ s Größe: ____ |
| GT-604 / ES12 ohne `.set` | | |
| ES5 Dialog offen, schreiben | | |
| ES6, ES7 Dialog offen, lesen | | gelingt: ☐ ja ☐ nein |
| ES8 unvollständige `.set` | | |
| ES9 anderer Messmodus | | |
| ES10 Fenster | | |
| ES11 Trigger, Vibrometer | | |
| GT-606 Ausgangsstand geladen | | |

## 9 Teil 7: Anregung

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-701 Freigabe liegt vor | | |
| GT-702 Verweigerung bei aktivem Generator | | |
| GT-703 Pflichtgrenze | | Amplitude laut PSV: ____ V Offset laut PSV: ____ V |
| GT-704 Probe, Shaker getrennt | | Sekunden bis Generator aus: |
| GT-705 Eingabeprüfung | | |
| GT-706 Messung, Shaker getrennt | | Amplitude Ist: ____ Offset Ist: ____ Nachlauf ok: ____ |
| GT-706a `GeneratorsOn` nach dem Scan | | PSV: ☐ aus ☐ an Software: ☐ nein ☐ ja ☐ unbekannt |
| GT-707 Strg+C | | Sekunden bis Generator aus: |
| GT-707a (1) ohne Grenze, ohne Trockenlauf | | Wortlaut: ____ Scan: ☐ nein ☐ ja Generator in PSV aus: ☐ ja ☐ nein |
| GT-707a (2) Grenze leer, Grenze unter der Amplitude | | Wortlaut: ____ Knopf grau: ☐ ja ☐ nein Generator in PSV aus: ☐ ja ☐ nein |
| GT-707b (1) Oberfläche, Trockenlauf | | Generator in PSV aus: ☐ ja ☐ nein |
| GT-707b (2) Oberfläche, Messung | | Amplitude: ____ Offset: ____ Generator in PSV aus: ☐ ja ☐ nein Nachlauf ok: ____ |
| GT-707b (3) Oberfläche, Abbruch | | Sekunden bis aus: ____ Generator in PSV aus: ☐ ja ☐ nein Nachlauf ok: ____ |
| GT-707b (4) Oberfläche, Zeitlimit | | Sekunden bis aus: ____ Generator in PSV aus: ☐ ja ☐ nein Nachlauf ok: ____ |
| GT-702 und GT-705 bis GT-707b ohne Befund? | | ☐ ja, weiter mit Shaker ☐ nein, GT-708 bis GT-711 entfallen |
| GT-708 Messung mit Shaker | | Kraft: ____ Verstärkerpegel: ____ |
| GT-709 Drei Wiederholungen | | Ordner: ____ Amplitude: ____ Offset laut PSV: ____ V Generator in PSV aus: ☐ ja ☐ nein |
| GT-710 Messung von Hand | | |
| GT-711 T4, T6 | | Generator in PSV aus: nach T4 ☐ ja ☐ nein, nach T6 ☐ ja ☐ nein |
| GT-712 Alles aus | | Uhrzeit: |

Wiederholbarkeit (GT-709, GT-802). Punkt und Kanalpaar: ________ Methode und Band der Dämpfung: ________

| Spitze | Größe | Lauf 1 | Lauf 2 | Lauf 3 | Mittelwert | Std. (ddof = 1) |
|---|---|---|---|---|---|---|
| 1 | f in Hz | | | | | |
| 1 | ζ in % | | | | | |
| 1 | γ² | | | | | |
| 2 | f in Hz | | | | | |
| 2 | ζ in % | | | | | |
| 2 | γ² | | | | | |

## 10 Teil 8: Auswerten

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-801 Ansichten | | Ladezeit: |
| GT-802 Vergleich | | MAC: |
| GT-803 Diagramm | | |
| GT-804 Schwingform, Kohärenzkarte | | x/y im lokalen Koordinatensystem plausibel: |
| GT-805 Animation lokal | | ☐ flüssig ☐ ruckelt, bedienbar ☐ unbrauchbar |
| GT-805 Animation Remotedesktop | | ☐ flüssig ☐ ruckelt, bedienbar ☐ unbrauchbar |
| GT-806 Export, Bild | | |
| GT-807 Bericht | | Dauer: |
| GT-808 Antriebspunkt | | |
| GT-809 Dämpfung PSV gegen Software | | f: ____ ζ PSV: ____ ζ Software: ____ Band: ____ |
| GT-810 Zeit, Speicher | | |
| GT-811 Attrappe | | |
| GT-812 Testnachricht (BN1 bis BN12) | | angekommen: ☐ ja ☐ nein |
| GT-813 Bildrate lokal | | 5: ____ 10: ____ 20: ____ Meldung „langsamer“ bei: ____ |
| GT-813 Bildrate Remotedesktop | | 5: ____ 10: ____ 20: ____ Meldung „langsamer“ bei: ____ |
| GT-814 Beschriftung | | 1100 × 680: ____ 1366 × 768: ____ 125 %: ____ |
| GT-815 Zeiten | | voll: ____ ms vereinfacht: ____ ms Folgebild: ____ ms Drehschritt voll: ____ ms Bilder/s: ____ / ____ / ____ Plausibilität: ____ s |

## 11 Teil 9 und 10: Prüfdateien und Abschluss

| ID | Ergebnis | Beobachtung |
|---|---|---|
| GT-901 R | | `WindowFunction`: ____ Mittelung: ____ |
| GT-902 A (Hanning) | | `WindowFunction`: ____ |
| GT-903 B (Betrag 10) | | Mittelung: |
| GT-904 Overrange | | Punkte: ____ `ScanStatus`: ____ |
| GT-905 ungültig, gesperrt | | `ScanStatus`: |
| GT-906 Meldungen der Auswertung | | |
| GT-1001 Ausgangsstand | | |
| GT-1002 Sperre frei | | |
| GT-1003 Prüfsummen der Rohdaten | | |
| GT-1004 Sicherung | | Dateizahl: |

## 12 Befunde

| Nr. | Schritt | Uhrzeit | Meldung wörtlich, `$LASTEXITCODE` | Ordner, Foto | Folge |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |

## 13 Bestätigung je Teil

| Teil | bestätigt | Befund | nicht durchgeführt | Dauer | Bemerkung |
|---|---|---|---|---|---|
| 0 Installation | ☐ | ☐ | ☐ | | |
| 1 Simulator | ☐ | ☐ | ☐ | | |
| 2 Lesen | ☐ | ☐ | ☐ | | |
| 3 Trockenlauf | ☐ | ☐ | ☐ | | |
| 4 Scan | ☐ | ☐ | ☐ | | |
| 5 Warteschlange | ☐ | ☐ | ☐ | | |
| 6 Einstellungen | ☐ | ☐ | ☐ | | |
| 7 Anregung | ☐ | ☐ | ☐ | | |
| 8 Auswerten | ☐ | ☐ | ☐ | | |
| 9 Prüfdateien | ☐ | ☐ | ☐ | | |

Datum, Unterschrift: ______________________________
