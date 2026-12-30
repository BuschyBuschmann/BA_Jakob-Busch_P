# Prüfanleitung: echte Messung aus dem Skript ohne Person (R-081, Paket A5-2)

Stand: 2026-12-25 (KORR-SKRIPT, KORR-SKRIPT-2, KORR-SKRIPT-3). Grundlage: `software/docs/skript.md` Abschnitt 13,
`in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` (Abschnitt 8),
`analysen/2026-12-01_SK-3_sicherheitskonzept-skript-messen.md`; ADR-042 bis ADR-044 (angenommen).

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.** Im Simulator ist alles
automatisiert getestet; am Gerät ist **nichts** davon bestätigt. Neu am Gerät: der Wechsel
TROCKENLAUF nach MESSEN unter der Betriebssperre aus dem Skript, das Lesen des Generatorstands vor dem
Scan, die Zweitprüfung im Geräte-Thread. Eine Abweichung ist ein **Befund**: Meldung wörtlich,
Uhrzeit, Ordner und Foto notieren, nichts vor Ort ändern. Die Reihenfolge aller Tests am Messrechner steht in
`in_progress/versuche/naechster-termin_messrechner/gesamttest_0.4.0.md` (hier GT-405 bis GT-408 und GT-702 bis
GT-708). Das Ergebnis geht über `/laborbuch`
(Gerätetest C7); erst danach setzt sich der Stand „am Gerät bestätigt“.

## Sicherheitsrahmen

- **Schritte 1 bis 10: nur mit Generator aus.** Shaker getrennt oder Verstärker aus (Regeln in
  `gesamttest_0.4.0.md`). Die Anregung im Messweg (A5-3, ADR-051) prüft erst der eigene Abschnitt „Anregung
  im Messweg“ weiter unten, **zuletzt** und mit besonderer Vorsicht; Laser und Messpunkt setzt die
  Software nie.
  Ob die Laserregeln für den Scan selbst gelten, ist offen (Plan Q8): **vor Schritt 1** die
  Freigabe des Aufbaus für einen Scan durch die Verantwortlichen bzw. den Betreuer einholen, denn
  die Verweigerungsschritte (1 bis 3, 8, 9) scannen, falls die Verweigerung versagt.
- Die Schritte 5, 5a, 6 und 7 lösen (bei Versagen der Verweigerung auch 1 bis 3, 8 und 9) einen **echten Scan** aus (Generator aus). Schritt 7 stoppt ihn
  absichtlich über das Zeitlimit. Die Schritte 8 und 9 prüfen die Verweigerung; fiele sie aus,
  startete `ScanEx` einen aktiven Generator selbst, deshalb dort Shaker getrennt und Verstärker aus; bleibt der Gerätezustand unklar (`GeraetUnklar`), PSV am Gerät prüfen, die
  Betriebssperre bleibt verwaist (`python -m ldv_automation sperre`, erst nach Prüfung `--aufheben`).
- **Während eines Durchgangs nichts von Hand an der PSV starten** (kein Scan, keine Einzel- oder
  Dauermessung, kein Generator). Solange ein eigener Scanstart nicht nachgewiesen ist, kann die
  Software einen von Hand gestarteten Scan nicht vom eigenen unterscheiden: Sie hielte ihn für den
  eigenen und könnte ihn stoppen. Stoppen und Generator abschalten ist von Hand jederzeit erlaubt.
- Nur ein Skript, ein Prozess, **kein PSV-Dialog offen**, PSV im Erfassungsmodus, genau eine
  Instanz, `SuppressMessagesForAutomation` aktiv, Oberfläche nicht mit der PSV verbunden.
- Der Trockenlauf **lädt die Test-`.set`** und ersetzt den geladenen Abgleich (siehe
  `pruefanleitung_abgleich.md`); Abgleichstatus vorher fotografieren, am Ende Ausgangsstand laden.
- Git-Hash und Stand der Installation vorher notieren; sie blockieren das Messen nicht (SPERR-UMB-1),
  stehen aber als Hinweis im Messprotokoll.

## Vorbereitung (PowerShell im PyCharm-Terminal)

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$ARB = "D:\Messdaten\DAL\BA Jakob Busch"
$T   = "$ARB\gesamttest_0.4.0"
$SK  = "$T\paket\tools\skript_messen_pruefung.py"
$SET = "$T\vorlagen\kurz_9punkte.set"      # Generator in der .set AUS, siehe Gesamttest, Teil 4
$KON = "$T\konfig\messrechner.json"
$env:PYTHONUTF8 = 1
```

Das Skript (unten) liegt im Offline-Paket als `$SK`; Aufruf immer
`& $PY $SK --schritt <name> --messdaten "$T\daten_skript" --set $SET --konfig $KON`.
Ohne `--konfig` gelten die Standardwerte der Software; geänderte Fristen in `$KON` (`scan_anlauf_frist_s`,
`scan_ruhe_s`) wirken dann **nicht**. Die erste Zeile `IST: Konfiguration=…` nennt die wirksame Datei. Der Schalter `--simulator` spielt die
Skriptlogik ohne PSV durch (kein Ersatz für den Gerätetest). `--zeitlimit-s` setzt das Zeitlimit
je Messung (Standard 300 s).

## Schritte (Soll-Zustände; nichts davon ist bestätigt)

| Nr. | Schritt | Soll |
|---|---|---|
| 1 | `--schritt ohne-freigabe` | `MessenGesperrt` (Text nennt `freigabe`); **kein Scan**, Betriebsart bleibt TROCKENLAUF, in PSV keine Änderung am Gerätezustand |
| 2 | `--schritt ohne-zeitlimit` | `MessenGesperrt` mit Text zu `zeitlimit_s`; ohne Scan, ohne Wechsel nach MESSEN |
| 3 | `--schritt ohne-freigabe --start-messen` (direkter Start in MESSEN, SPERR-UMB-1) | `MessenGesperrt` (Text nennt `freigabe`); **kein Scan**, die Sitzung steht in MESSEN, aber gemessen wird nicht |
| 4 | `--schritt trockenlauf` | Trockenlauf ohne Abweichung, Betriebsart TROCKENLAUF, kein Scan; die Messdatei fehlt im Ordner (Trockenlauf misst nie) |
| 5 | `--schritt messen` (Generator aus), ohne vorherigen Trockenlauf | Wechsel nach MESSEN unter der Sperre (PSV trennt und verbindet neu), eine echte Messung, Betriebsart im Protokoll `messen`, `.svd` und `.protokoll.json` am erwarteten Pfad, Feld `skript_freigabe` im Protokoll (Bemerkung, Git-Hash, `git_dirty` als Hinweis, `trockenlauf_durchgang_id = null`, `wiederholungen_max_je_messung = 2`), `quelle = "skript"`; ein unbekannter oder lokal geänderter Git-Stand blockiert nichts; nur bei `git_dirty = true` oder unbekannt (`null`) steht ein Hinweis in `einschraenkungen`, bei sauberem Stand (`false`) kein Hinweis; E-Mail nur, wenn die Benachrichtigung eingerichtet ist |
| 5a | `--schritt messen --start-messen` (direkter Start in MESSEN, Generator aus) | wie Schritt 5, aber ohne Betriebsartwechsel: die Sitzung startet bereits in MESSEN |
| 5b | Generator in der `.set` **aktiv** (Shaker getrennt, Verstärker aus, kleinste Amplitude), `--schritt messen --start-messen --set <Datei>` (direkter Start in MESSEN, SPERR-UMB-1) | wie Schritt 8: `VERWEIGERT` (sinngemäß „Der Generator ist aktiv (Amplitude …) … Scan verweigert“), **kein Scan**; der Direktstart ersetzt die Generatorprüfung nicht (die Bedingungen werden beim Start des Durchgangs geprüft, nicht beim Öffnen) |
| 6 | `--schritt vorpruefung` | M1 fertig; M2 (Einstellungsdatei fehlt) endet als Fehler `vorpruefung` **ohne** zweiten Versuch (`versuch = 1`), Durchgang abgebrochen, `DurchgangFehlgeschlagen`; es gibt höchstens den Scan von M1 |
| 7 | `--schritt wiederholgrenze --zeitlimit-s 2` (Zeitlimit deutlich kürzer als der Scan) | Fehler `zeitlimit`, **zwei** Wiederholungen (`versuch` 1, 2, 3), danach Abbruch, nie ein vierter Versuch, `DurchgangFehlgeschlagen`; je Versuch wird der Scan gestoppt. **Zwei gleichwertige Soll-Varianten, keine gilt als bestanden:** (a) wie beschrieben, `ZEITLIMIT` dreimal; (b) blockiert `ScanEx` bis zum Scanende (unbestätigt, `geraet/schnittstelle.py:33`), endet der Schritt als zu langsamer Aufruf: einmal `Stop` versucht, dann `GeraetUnklar` (`GERAET_UNKLAR`), keine Wiederholung, die Betriebssperre bleibt verwaist (siehe Sicherheitsrahmen: PSV prüfen, `sperre --aufheben` erst danach). Welche Variante eintrat, wörtlich notieren |
| 8 | Generator in der `.set` **aktiv** (Shaker getrennt, Verstärker aus, kleinste Amplitude), `--schritt messen --set <Datei>` | `VERWEIGERT` (sinngemäß „Der Generator ist aktiv (Amplitude …) … Scan verweigert“), **kein Scan**, Durchgang abgebrochen; die Rohwerte (`aktiv=True`) stehen im Ereignisprotokoll |
| 9 | Aufbau/`.set` **ohne** Generator (`Count = 0`), `--schritt messen --set <Datei>` | Erwartet (fail-closed): `VERWEIGERT` (sinngemäß „PSV meldet keinen Generator …“), kein Scan. Was tatsächlich passiert, wörtlich notieren: Misst er, ist das ein Befund zur Annahme; wird verweigert, ist Messen am Aufbau ohne Generator aus dem Skript gesperrt (Entscheidung für spätere Pakete) |
| 10 | Wechsel unter der Sperre prüfen: während Schritt 5 in einem zweiten PowerShell-Fenster `python -m ldv_automation sperre` | Zustand „gehalten“ (Skript, Prozess-ID) vor, während und nach dem Wechsel; nach dem Ende frei; die Oberfläche lässt sich währenddessen nicht mit der PSV verbinden (`GeraetBelegt`) |

Unbeaufsichtigter Lauf (Nacht) erst, wenn die Schritte 1 bis 7 und 10 bestätigt sind. Die Anregung im
Messweg ist davon getrennt und läuft nie unbeaufsichtigt, bevor der folgende Abschnitt bestätigt ist.

## Anregung im Messweg (A5-3, ADR-051): Gerätetest in drei Stufen

**Nichts davon ist bestätigt; nie als bestanden melden, bevor Jakob es bestätigt hat.** Die Annahmen
(`Generator.Active` per COM schreibbar, Offset lesbar, `ScanEx` startet den aktiven Generator mit der
geschriebenen Amplitude und beendet ihn am Scanende, PSV begrenzt Werte nicht still) sind nur im
Simulator nachgebildet.

**Vorsicht vor jedem Lauf:**

- Shaker **getrennt** oder Verstärker **aus** (Pegel am Verstärker auf Minimum); der erste Lauf mit
  der Amplitude, die der Betreuer festgelegt hat, `anregung_amplitude_max_v` auf seinen Höchstwert.
- Probeteil oder Dummy-Last statt Prüfling; Hand am Nothalt; PSV-Meldungen für Automation aktiv.
- Die feste Obergrenze ist 10 V; ein Wert darüber lehnt die Software ab (nicht auf dem Gerät prüfen).
- Strg+C und die Zeitlimit-Stufe erst mit getrenntem Shaker.
- **Vor dem ersten Gerätetest mit Anregung klären: Blockiert `ScanEx` bis zum Scanende?** (Offen,
  unbestätigt.) Prüfen mit Generator aus, Shaker getrennt: Schritt 7 (Variante a: blockiert nicht,
  Variante b: blockiert); Ergebnis und Dauer notieren. Blockiert `ScanEx`, gilt für diesen Aufruf das
  Zeitlimit der Messung (Standard 300 s) statt der Aufrufgrenze von 60 s: Das Skript kann nach Strg+C
  enden, **während der Generator noch läuft**, und abgeschaltet wird erst, wenn `ScanEx` zurückkehrt.
  Dann Stufe 3 nicht beginnen und den Befund zuerst besprechen.

**Zuerst ein Scan ohne Anregung (Pflicht vor der ersten Messung mit Anregung):**

Generator aus, Shaker getrennt, `--schritt messen` (wie Schritt 5) mit einem kurzen Scan, der
trotzdem deutlich länger als 10 s dauert. Zu klären ist die **Reihenfolge** von drei Ereignissen,
jeweils mit Uhrzeit auf die Sekunde notieren:

| Ereignis | Ablesen |
|---|---|
| (a) `ScanEx` kehrt zurück | Aufrufprotokoll: Beginn und Dauer des Aufrufs `ScanEx` |
| (b) `.svd` erscheint, erste Größe, letzte Änderung | Explorer bzw. PowerShell im Zielordner, z. B. `while ($true) { Get-Date -f HH:mm:ss.f; gci *.svd \| select Name,Length; sleep -m 500 }` |
| (c) Zustand wechselt von „gestoppt“ auf „läuft“ und zurück | Anzeige in PSV; bei nicht nachgewiesenem Start meldet das Skript „Scan noch nicht nachgewiesen“ |

Auswertung (alle Zeiten der Software sind **unbelegte Annahmen**):

- Dauert (a) so lange wie der Scan, blockiert `ScanEx`. Die Software wartet dann zusätzlich
  `scan_ruhe_s` (Standard 2 s), bis die Datei unverändert bleibt, und meldet erst danach „fertig“.
- Kehrt (a) sofort zurück und liegt (c) später, muss der Abstand kleiner als `scan_anlauf_frist_s`
  (Standard 10 s) sein. Gezählt wird nur, solange PSV „gestoppt“ meldet; Autofokus und
  Weglängenabgleich zählen nicht.
- Erscheint (b) **vor** (c), muss der Abstand kleiner als `scan_ruhe_s` sein, sonst gälte der Scan zu
  früh als fertig. Reicht eine der Zeiten nicht, in der Konfiguration erhöhen (`scan_ruhe_s` 0,5 bis
  60 s) und den Schritt wiederholen.
- Meldet das Skript „fertig“, während PSV noch scannt, oder `GERAET_UNKLAR` trotz normalem Scan:
  **nicht mit Anregung weitermachen**, Befund melden.

**Stufen:**

1. **Trockenlauf:** `--schritt anregung --trockenlauf-anregung`: prüft nur die Eingaben; die Software
   greift nicht auf den Generator zu. Soll: Ergebnis ohne Scan, im Aufrufprotokoll weder
   Anregungsfenster noch Generatorschreiben.
2. **Nur lesend:** die Schritte 8 und 9 oben (Generator aktiv bzw. nicht vorhanden): die Software
   liest `Count`, `Active` und `GeneratorsOn` und verweigert den Scan. Nach dem ersten Lauf der
   Stufe 3 im Protokoll nachsehen, ob der **Offset** vor dem Scan lesbar und stabil ist
   (`messanregung.vorlauf.ist.offset_v` gleich dem Soll, nicht `null`).
3. **Messend:** zuerst mit getrenntem Shaker/Verstärker aus, dann mit angeschlossenem Shaker und
   der vom Betreuer festgelegten Amplitude: `--schritt anregung --amplitude-v $AMP --offset-v 0 --grenze-v $GRENZE`
   (immer alle drei angeben; die Vorgaben des Prüfskripts stammen nicht vom Betreuer).

**Zu beobachten und zu notieren** (wörtlich, mit Uhrzeit und Foto der PSV):

- Ob `Active` per COM geschrieben wird und zurückgelesen den Soll hat (`messanregung.vorlauf.ist.aktiv`).
- Ob der Offset lesbar und stabil ist; ob PSV Werte still begrenzt oder ändert (Rücklesen weicht ab).
- Ob `ScanEx` den Generator mit der geschriebenen Amplitude startet und am Scanende abschaltet; ob
  `ScanEx` blockiert.
- **`Acquisition.State` direkt nach `ScanEx` am Gerät lesen und notieren** (nicht bestätigt: Meldet
  PSV kurz nach `ScanEx` noch „gestoppt“, wartet die Software bis `scan_anlauf_frist_s`, Standard
  10 s, auf einen aktiven Zustand oder eine Messdatei, die `scan_ruhe_s`, Standard 2 s, gleich groß
  bleibt; taucht die Datei auf, beginnt die Frist einmal neu; bleibt der Nachweis aus: `Stop` und
  `GERAET_UNKLAR`. Dasselbe gilt, wenn `ScanEx` selbst einen Fehler meldet). Notieren, ob die Frist reicht. **Ablesen:** Das Prüfskript gibt den Wert nicht aus, und das
  Aufrufprotokoll nennt nur Zugriff und Dauer, nicht den gelesenen Wert. Am Messrechner mit dem
  `$T\paket\tools\scan_ablauf_messen.py` lesen (GT-401; schreibt jeden Aufruf, den Startnachweis und die
  Dateigröße mit Uhrzeit in eine CSV). Wert und Zeit bis zum ersten „läuft“ notieren, zuerst mit Generator aus
  (Schritt 5); im Protokoll nachsehen, ob die Messung verdächtig kurz „fertig“ oder `keine_datei` ist.
- Verhalten bei **Abbruch** (Strg+C) und **Zeitlimit** (kurzes `--zeitlimit-s`): der Generator ist
  danach aus (`messanregung.nachlauf.ok = true`, `generator_aus_gelesen = true`), PSV „gestoppt“.
  Strg+C nur **einmal** drücken und das Ende abwarten; auf `stderr` steht ein Hinweis mit der Frist
  (höchstens 95 s mit den Standardwerten; 105 s, solange der Scanstart nicht nachgewiesen ist, und bis 115 s, wenn die Messdatei schon da ist, der Scan aber nicht). Das ist nur die erste Wartephase: Danach wartet das Skript
  noch auf das Ende der Threads (5 s, dann mindestens 15 s), rechnerisch insgesamt bis etwa 115 s
  (135 s bzw. 155 s),
  dazu gegebenenfalls die Frist der Benachrichtigung. Bleibt der Generator unbestätigt oder blockiert
  `ScanEx` länger, in PSV stoppen und den Generator dort abschalten. Trifft Strg+C noch die Vorbereitung, startet kein Scan
  (Status `abgebrochen`, keine `.svd`).
- Spannung am Ausgang (Oszilloskop oder Messgerät) gegen Soll; Verstärkerpegel; ob die Spannung am
  Prüfling vom eingestellten Wert abweicht (Verstärker und Abschlussimpedanz sind per COM nicht
  lesbar).
- Nach dem Lauf: `GeneratorsOn = false`, `Generator.Active` bleibt `true` (Folge F3); eine
  anschließende Messung ohne Anregung und ohne `.set` wird verweigert, mit `.set` nicht.
- Bei `GERAET_UNKLAR` oder Alarmmeldung: PSV am Gerät prüfen, Betriebssperre verwaist
  (`sperre --aufheben` erst nach der Prüfung).
- Ende des Skripts bei laufender Anregung (nur mit getrenntem Shaker): Das `with` endet erst nach dem
  Nachlauf; steht auf `stderr` „Der Generator gibt möglicherweise noch aus“, Generator in PSV
  abschalten. Dauer und Meldung notieren.

Der Probelauf mit `--simulator` lehnt eine Messung mit Anregung bewusst ab (Vorprüfung: Anregung nur
im Messweg mit Freigabe gegen die echte PSV); nur `--trockenlauf-anregung` läuft dort.

Ergebnis über `/laborbuch` (Hardwaretest).

Zu notieren je Schritt: Meldung wörtlich, Rückgabe (`$LASTEXITCODE`), Durchgangsordner, Foto der PSV,
Uhrzeit, Git-Hash der Software. Nach jedem Schritt mit Scan: PSV-Zustand „gestoppt“ prüfen.

## `.set` laden und Parameter anzeigen (SET-UMS-1, ADR-053): Gerätetest

**Nicht am Gerät bestätigt.** Alle Zeilen unten sind offen; das Ergebnis trägt der Nutzer über
`/laborbuch` ein, nichts gilt vorher als bestanden. Geprüft ist nur gegen Simulator und Attrappen.
Ein Skript mit `with oeffne(messdaten=..., psv=True, betriebsart=Betriebsart.NUR_LESEN) as s:` und
`r = s.lade_set_datei("<Pfad>.set")`, danach `print(r.text())`. Gerät gestoppt; vor dem Lauf
Messpunktzahl und 3D-Abgleich in PSV notieren. Unbedingt notieren: Meldung wörtlich, Dauer, Foto der PSV.

| Nr | Schritt | Erwartung |
|---|---|---|
| 1 | Skript in `NUR_LESEN`, `test_5000Hz.set` laden | Ausgabe nennt „Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF (bleibt so)“; `.set` geladen; PSV bleibt offen, kein Dialog, nichts gestartet; Dauer des Wechsels notieren |
| 1a | Während des Skripts die Oberfläche (zweite Instanz) mit der PSV verbinden wollen | Verbinden abgelehnt („Skript hält das Gerät“): die Betriebssperre blieb über den Wechsel gehalten; nach Skriptende frei |
| 1b | Nach Schritt 1 `print(s.sitzung.betriebsart)` (nur Beobachtung) | `trockenlauf` (die Sitzung bleibt dort, Doku bestätigt) |
| 1c | In PSV läuft eine eigene Messung (Gerät nicht gestoppt), Skript wie in 1 | Kein Wechsel, nichts geladen (`SetLadenFehlgeschlagen`, Text „nicht gestoppt“); die Messung in PSV läuft unverändert weiter. Beachten: der Gerätezustand für die Vorprüfung ist der Stand beim Verbinden; ein unbekannter Zustand verweigert den Wechsel ebenfalls (fail-closed) |
| 2 | Skript in `TROCKENLAUF`, Gerät gestoppt, `test_5000Hz.set` laden, `print(r.text())` | Ausgabe stimmt mit der PSV-Anzeige überein (laut README der Vorlage: FFT 5 kHz, 400 Linien, Mittelung komplex 3, Rechteckfenster, Generator aus, 153 Punkte); Abweichungen notieren, nicht deuten |
| 3 | `.set` mit **aktivem** Generator laden (nur falls vorhanden; Ausgang am Verstärker nicht angeschlossen bzw. Verstärker aus) | Hinweis „Generator in der .set AKTIV“; am Gerät beobachten, ob der Ausgang schon durch das Laden aktiv wird |
| 4 | Einstellungsdialog in PSV offen lassen, laden | Ablehnung „gesperrt“ mit Klartext, `ok = False` |
| 5 | Datei nicht vorhanden bzw. Pfad relativ | `ValueError` bzw. aufgelöster Pfad; kein Zugriff aufs Gerät, kein Wechsel |
| 6 | Messpunkte und 3D-Abgleich in PSV vor und nach dem Laden ansehen | Ersetzt wie im Hinweis (Lademaske); Abweichung notieren |
| 7 | Danach `s.messung("test")` **ohne** `.set` und Trockenlauf | Der Trockenlauf wechselt nicht (Sitzung steht schon in TROCKENLAUF); das Protokoll trägt den Hinweis auf die zuletzt geladene Datei (Pfad, SHA-256). Folgt dagegen ein Wechsel (z. B. `messen()`), fehlt der Hinweis (bekannte Lücke, ADR-036/053): notieren |
| 8 | Laden, während ein Durchgang läuft (nur Trockenlauf) | Ablehnung (Durchgang läuft), kein Laden |

Offen am Gerät: Wechsel NUR_LESEN nach TROCKENLAUF unter realer PSV (Trennen/Neuverbinden, Dauer,
Dialoge), `Settings.Load` mit der Maske, Dauer gegen die Annahme von 300 s, Generatorzustand nach
dem Laden.

## Oberfläche, Reiter „Einstellungen“: Dialogsperre aufheben (KORR-GUI-2): Annahme am Gerät prüfen

**Nicht am Gerät bestätigt.** Die Oberfläche hebt die Sperre „PSV-Einstellungsdialog ist offen“ auf,
sobald „Aus PSV zurücklesen“ **vollständig** gelingt. Das beruht auf der **Annahme**, dass PSV das
Lesen der Einstellungen bei offenem Dialog verweigert; belegt ist das nicht (die Sitzung kennt keine
abfragbare Eigenschaft „Dialog offen“, der Simulator liest auch bei offenem Dialog). Das Ergebnis
trägt der Nutzer über `/laborbuch` ein.

| Nr | Schritt | Erwartung |
|---|---|---|
| E1 | In PSV den Einstellungsdialog offen lassen, in der Oberfläche eine Änderung „Übernehmen“ | Ablehnung mit „gesperrt“; Hinweis „PSV-Einstellungsdialog ist offen“, Eingaben gesperrt |
| E2 | Bei **offenem** Dialog „Aus PSV zurücklesen“ | **Prüfen:** scheitert das Lesen (Annahme) oder gelingt es? Meldung wörtlich notieren. Gelingt es bei offenem Dialog, fällt die Sperre fälschlich: Annahme widerlegt, Rückmeldung an den Entwickler |
| E3 | Dialog in PSV schließen, erneut „Aus PSV zurücklesen“ | Lesen gelingt, die Sperre fällt, Eingaben wieder frei |
| E4 | Lesen gelingt, aber einzelne Felder melden „Einstellungen … gesperrt“ | Die Sperre bleibt bestehen (Teilfehler gilt nicht als erfolgreiches Zurücklesen); Felder notieren |

## Prüfskript `skript_messen_pruefung.py`

```python
"""Prüfskript A5-2 (R-081): echte Messung aus dem Skript, ein Schritt je Aufruf.

Gibt zu jedem Schritt Zeilen ``SOLL:`` (was erwartet wird) und ``IST:`` (was geschah) aus.
Bewertet nichts selbst; die Person vergleicht und notiert im Protokoll.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ldv_automation.konfig import STANDARD, lade_konfig
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    FreigabeAbgelehnt,
    MessenGesperrt,
    Politik,
    SkriptFehler,
    SkriptFreigabe,
    SkriptSitzung,
    oeffne,
)

SCHRITTE = (
    "ohne-freigabe",
    "ohne-zeitlimit",
    "trockenlauf",
    "messen",
    "vorpruefung",
    "wiederholgrenze",
    "anregung",
)
FREIGABE = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Pruefanleitung A5-2, Aufbau geprueft")


def _bereit(s: SkriptSitzung, set_datei: Path, zeitlimit_s: float | None) -> None:
    """Eine Messung (kein Trockenlauf nötig, SPERR-UMB-1)."""
    s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)


def _bericht(bericht) -> None:  # type: ignore[no-untyped-def]
    print(f"IST: Ergebnis={bericht.ergebnis}, Ordner={bericht.ordner}")
    print(f"IST: Betriebsart im Zustandsbild={bericht.bild.betriebsart.value}")
    for p in bericht.lese_messprotokolle():
        fehler = p.get("fehler")
        print(
            f"IST: {p.get('name')} versuch={p.get('versuch')} status={p.get('status')} "
            f"fehler={fehler} skript_freigabe={'ja' if 'skript_freigabe' in p else 'nein'}"
        )


def schritt(name: str, s: SkriptSitzung, set_datei: Path, zeitlimit_s: float) -> None:
    if name == "ohne-freigabe":
        print("SOLL: MessenGesperrt, kein Scan, keine Betriebsart MESSEN")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            s.messen()
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "ohne-zeitlimit":
        print("SOLL: MessenGesperrt (zeitlimit_s fehlt), kein Scan")
        _bereit(s, set_datei, None)
        try:
            s.messen(freigabe=FREIGABE)
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "trockenlauf":
        print("SOLL: Trockenlauf ohne Abweichung, Betriebsart TROCKENLAUF, kein Scan")
        s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)
        _bericht(s.trockenlauf())
    elif name == "messen":
        print("SOLL: eine echte Messung, Betriebsart MESSEN, Datei und Protokoll am erwarteten")
        print("SOLL: Pfad, Protokollfeld skript_freigabe vorhanden (Generator aus)")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            _bericht(s.messen(freigabe=FREIGABE))
        except (FreigabeAbgelehnt, DurchgangFehlgeschlagen, SkriptFehler) as fehler:
            print(f"IST: {type(fehler).__name__}: {fehler}")
            if isinstance(fehler, DurchgangFehlgeschlagen):
                _bericht(fehler.bericht)
    elif name in ("vorpruefung", "wiederholgrenze"):
        if name == "vorpruefung":
            print("SOLL: M1 fertig; M2 (Einstellungsdatei fehlt) endet als Fehler vorpruefung")
            print("SOLL: ohne Wiederholung (versuch=1), Durchgang abgebrochen")
            _bereit(s, set_datei, zeitlimit_s)
            s.messung("M2", set_datei.with_name("gibt_es_nicht.set"), zeitlimit_s=zeitlimit_s)
        else:
            print("SOLL: Zeitlimit kuerzer als der Scan: Fehler zeitlimit, 2 Wiederholungen")
            print("SOLL: (versuch=1,2,3), danach Abbruch, nie ein vierter Versuch")
            _bereit(s, set_datei, zeitlimit_s)
        politik = Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2)
        try:
            _bericht(s.messen(freigabe=FREIGABE, politik=politik))
        except DurchgangFehlgeschlagen as fehler:
            print(f"IST: DurchgangFehlgeschlagen: {fehler}")
            _bericht(fehler.bericht)


def _anregung(s: SkriptSitzung, a: argparse.Namespace) -> None:
    """Messung mit Anregung (A5-3, ADR-051); nie ohne die Vorsichtsmaßnahmen der Prüfanleitung."""
    print("SOLL: Anregung nur mit erklärter Freigabe, Grenze g, Amplitude + |Offset| <= g,")
    print("SOLL: nach der Messung Generator aus bestaetigt (messanregung.nachlauf.ok)")
    freigabe = SkriptFreigabe(
        aufbau_geprueft=True,
        bemerkung="Pruefanleitung A5-3, Aufbau geprueft",
        anregung_erlaubt=True,
        anregung_amplitude_max_v=a.grenze_v,
    )
    s.messung(
        "M1",
        a.set_datei,
        zeitlimit_s=a.zeitlimit_s,
        parameter={"generator.amplitude_v": a.amplitude_v, "generator.offset_v": a.offset_v},
    )
    try:
        if a.trockenlauf_anregung:
            _bericht(s.trockenlauf())
        else:
            _bericht(s.messen(freigabe=freigabe))
    except (FreigabeAbgelehnt, DurchgangFehlgeschlagen, SkriptFehler) as fehler:
        print(f"IST: {type(fehler).__name__}: {fehler}")
        if isinstance(fehler, DurchgangFehlgeschlagen):
            _bericht(fehler.bericht)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schritt", required=True, choices=SCHRITTE)
    p.add_argument("--messdaten", type=Path, required=True)
    p.add_argument("--set", dest="set_datei", type=Path, required=True)
    p.add_argument("--konfig", type=Path, help="Konfigurationsdatei des Messrechners (Fristen)")
    p.add_argument("--zeitlimit-s", type=float, default=300.0)
    p.add_argument("--amplitude-v", type=float, default=0.1, help="Schritt anregung (V)")
    p.add_argument("--offset-v", type=float, default=0.0, help="Schritt anregung (V)")
    p.add_argument("--grenze-v", type=float, default=0.2, help="Pflichtgrenze, höchstens 10 V")
    p.add_argument("--trockenlauf-anregung", action="store_true", help="nur Eingaben prüfen")
    p.add_argument("--start-messen", action="store_true", help="direkt in der Betriebsart MESSEN")
    p.add_argument("--simulator", action="store_true", help="Probelauf ohne PSV (nur Skriptlogik)")
    a = p.parse_args()
    kwargs: dict[str, object] = (
        {"simulator": True}
        if a.simulator
        else {
            "psv": True,
            "betriebsart": Betriebsart.MESSEN if a.start_messen else Betriebsart.TROCKENLAUF,
        }
    )
    konfig = lade_konfig(a.konfig) if a.konfig else STANDARD
    print(
        f"IST: Konfiguration={a.konfig or 'Standardwerte'} "
        f"scan_anlauf_frist_s={konfig.scan_anlauf_frist_s} scan_ruhe_s={konfig.scan_ruhe_s}"
    )
    with oeffne(messdaten=a.messdaten, konfig=konfig, **kwargs) as s:  # type: ignore[arg-type]
        if a.schritt == "anregung":
            _anregung(s, a)
        else:
            schritt(a.schritt, s, a.set_datei, a.zeitlimit_s)


if __name__ == "__main__":
    main()
```
