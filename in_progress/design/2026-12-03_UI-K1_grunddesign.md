# Grunddesign: Messeinstellungen (UI-K1)

Status: zur Freigabe. Bezug: R-090, R-091, R-092, O15, O16. Grundlage der Feldliste: `in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`.

**Charakter in einem Satz:** ruhig und werkzeughaft wie die PSV-Messeinstellungen, dicht, formularartig, mit Soll/Ist je Feld; Sicherheit (Anregung) deutlich, aber nicht alarmistisch.
**Farbwelt:** vorhandene Tokens (`gui/tokens.py`): Hintergrund C_BG, Flächen C_FLAECHE, Akzent C_AKZENT #0B5C73 nur für Primäraktion/Fokus, Warnband C_WARN_BG/C_WARN_RAND für Laser/Anregung, Fehler C_FEHLER/C_FEHLER_BG, Gesperrtes C_DEAKTIVIERT_*. Keine neue Farbe.
**Typografie:** Systemschrift des bestehenden Stils (`gui/stil.py`), Reiterbeschriftungen und Feldnamen in Normalgröße, Einheiten gedämpft (C_TEXT_GEDAEMPFT), Zahlen rechtsbündig; keine Zierschrift.
**Layoutprinzip:** Neuer Hauptreiter „Einstellungen“ neben „Messen“ und „Auswerten“ (eigenes Reiter-Widget, nicht der `Editor`; Empfehlung O15 Abschnitt 6). Oben eine Kopfleiste (Quelle, .set, Aktionen), darunter links die neun Reiter, rechts die Formularfläche, unten fest eine Anregungsleiste mit Probe-Anregung und Aussteuerung. Hinweisband (vorhanden) darüber für Meldungen.
**Dichte und Formensprache:** kompakt, 4/8-px-Raster wie vorhanden, Rahmen 1 px C_LINIE, Ecken klein (2-3 px), keine Schatten, keine Karten; Gruppen als Rahmenabschnitte mit Überschrift (wie PSV-Dialog).
**Woran es sich orientiert:** Polytec-PSV-Messeinstellungen (Reiterfolge und Feldnamen wie Handbuch Kap. 7.2, damit Doktoranden nichts umlernen) und dem bestehenden Hauptfenster/Hinweisband.
**Bewusst vermieden:** Assistenten-Schritte, Kartenraster, Verläufe, Icon-only-Knöpfe, versteckte Einstellungen, stilles Korrigieren von Eingaben.

## Skizze

```
+- Messen | Auswerten | [Einstellungen] ---------------------------------------+
| Hinweisband: z. B. "Einstellungsdialog in PSV offen - Schreiben gesperrt"    |
+------------------------------------------------------------------------------+
| Quelle: (o) .set laden  ( ) komplett neu    [ Messung_xy.set  Durchsuchen ]  |
|         [Laden]  [Aus PSV zurücklesen]  [Als .set speichern]   Stand: Soll=Ist|
+------------------+-----------------------------------------------------------+
| Allgemein        |  Frequenz                          Soll      Ist     Status|
| Kanäle           |  Bandbreite        [ 5000 v] Hz    5000      5000     ok   |
| Filter           |  FFT-Linien        [  400 v]        400       400     ok   |
| Frequenz  <      |  Von / Bis         [0] [5000] Hz    0/5000    0/5000  ok   |
| Fenster          |  Überlappung       [   0  ] %       0         0       ok   |
| Trigger          |  Abtastfrequenz / Messzeit / Auflösung  (nur Anzeige)       |
| SE               |  ...                                                       |
| Vibrometer       |                                                            |
| Generator        |                                                            |
+------------------+-----------------------------------------------------------+
| Probe-Anregung  Punkt: [ P12 v ]  Amplitude 0,10 V (Grenze O16: offen)       |
| [ Anregung starten ]  [ Stopp ]   Aussteuerung: Vib |#####-----| 52 %  Laser: aus|
| Gesperrt, weil: Punkt gewählt, Einstellungen übernommen, Grenze O16 fehlt     |
+------------------------------------------------------------------------------+
```

## Reiterstruktur und Feldtypen (Modus FFT)

| Reiter | Feldtypen | Besonderheit |
|---|---|---|
| Allgemein | Auswahl (Mittelungsart), Zahl (Anzahl, mind. 3), 3 Kontrollkästchen | Messmodus nur Anzeige „FFT“ (gesperrt, Grund: Modus fest) |
| Kanäle | Tabelle, eine Zeile je Kanal (9): Aktiv, Ref, Index, Richtung, Bereich, Kopplung, Impedanz, IEPE, Größe, Faktor, Name, Kurzname | Einheit nur lesen; „Inv.“ und „TEDS“ als gesperrte Spalte/Knopf mit Hinweis „nur über .set oder PSV“; Vibrometerkanal: Bereich „vom Gerät nicht unterstützt“ |
| Filter | je Kanal Zeile: Typ (Auswahl), Güte (Auswahl), Eckfrequenz(en) (Zahl) | Ist-Eckfrequenz ohne COM-Weg: Feld entfällt, nicht erfunden |
| Frequenz | Auswahlfelder nur mit Stufen vom Gerät (Bandbreite, Linien), Zahl (Von, Bis, Überlappung) | Abhängigkeitskette Bandbreite, Linien, Von/Bis; Anzeigen: Abtastfrequenz, Messzeit, Auflösung, Verwendet |
| Fenster | je Kanal Auswahl der Funktion | Parameter (Tapered Hanning, Kraft, Exponential) nur Anzeige mit Hinweis „kommen aus .set“ |
| Trigger | Auswahl (Quelle, Flanke, Analogkanal), Zahl (Schwelle, Pretrigger), Kontrollkästchen | Grenzen vom Gerät; Gate/AUX IN gesperrt mit Hinweis |
| SE | je Kanal Aktiv, Auswahl Qualität, Kontrollkästchen Speckle Tracking | |
| Vibrometer | Auswahl Messbereich und Trackingfilter (Namen vom Gerät) | alles übrige nur Anzeige (Hoch-/Tiefpass, Bandbreitenbereich, Overrun, Frontend) |
| Generator | Auswahl Signalform, Zahl je Form (Frequenz, Sweep, Burst, Wartezeit), Amplitude, Offset | „Signal begrenzen“ gesperrt mit Hinweis; schreibbar nur im Anregungsfenster (siehe unten); Standard-Anregung Pseudo Random braucht nur Amplitude, Offset, Von/Bis |

## Zustände eines Feldes (einheitlich, nie nur Farbe)

1. **Bearbeitbar:** weiße Fläche, Rand C_RAND_EINGABE; geänderter, noch nicht übernommener Wert mit Punkt-Symbol und Beschriftung „geändert“.
2. **Soll/Ist:** nach „Übernehmen“ wird zurückgelesen; Spalten Soll, Ist, Status. Gleich: Häkchen „ok“. Gerät hat anders eingerastet: Ist in Warnfarbe plus Text „eingerastet auf 5000“ (kein Fehler). Gerät hat still geändert (Trigger aus, Offset): Text „vom Gerät geändert“.
3. **Nur lesen:** graue Fläche, Schloss-Symbol und Text „nur Anzeige“.
4. **Ausgegraut mit Grund:** gesperrte Felder und Knöpfe zeigen den Grund als Text neben dem Element oder als Zeile „Gesperrt, weil: …“ (nicht nur Tooltip). Beispiele: „per COM nicht schreibbar, Wert kommt aus .set“, „Anregungsfenster geschlossen“.
5. **Nicht verfügbar/Fehler je Feld:** C_FEHLER mit Text der Gerätemeldung in Klartext („Der Kanal unterstützt keinen Eingangsbereich“); Zeile bleibt lesbar, übrige Felder bleiben nutzbar.
6. **Abgelehnt:** Wert außerhalb der Gerätegrenzen oder Stufe: Eingabe wird nicht übernommen, Feld rot mit gültigem Bereich („Stufen: 1250, 2500, 5000 …“).
7. **Gesamtsperre:** PSV-Einstellungsdialog offen oder Messung läuft: Hinweisband, alle Eingaben gesperrt, Lesen weiter möglich.

## Platzierung der Aktionen

- **.set laden / komplett neu (R-091):** Kopfleiste oben, Auswahl „.set laden“ oder „komplett neu“. Bei „.set“: Pfadfeld mit Durchsuchen, „Laden“; danach füllen sich alle Reiter aus dem Rücklesen, Änderungen darauf gelten als „Abweichung von .set“ (Markierung je Feld, Zähler in der Kopfleiste). Bei „komplett neu“: Reiter starten mit dem aktuellen PSV-Stand (Hinweis: Messpunkte und Abgleich stammen aus dem aktuellen PSV-Zustand, nicht aus einer Datei). Umschalten mit ungespeicherten Änderungen fragt nach.
- **Übernehmen/Zurücklesen:** ein „Einstellungen übernehmen“ (Primärknopf, Kopfleiste) schreibt in fester Reihenfolge, liest zurück und füllt Ist/Status. Danach „Stand: alle Soll = Ist“ oder „n Abweichungen“.
- **Probe-Anregung (R-092):** feste Leiste am unteren Rand, in jedem Reiter sichtbar, mit Start, Stopp, Aussteuerung, Punktwahl. Start ist ausgegraut, bis (a) Einstellungen übernommen und Soll = Ist, (b) Messpunkt gewählt, (c) Amplitude gesetzt und gegen die Grenze geprüft. **Solange O16 offen ist, bleibt Start gesperrt**, der Grund steht in der Leiste. Fehlende Bedingungen werden einzeln als Liste mit Häkchen gezeigt.
- **Messpunktwahl:** Auswahlfeld mit den Punkten der geladenen Messung (Label, Nummer). Wählen fährt noch nicht; erst „Anregung starten“ fährt den Laser und schaltet ihn ein. Der Knopf trägt dazu den Zusatz „(Laser fährt, Laser an)“ und die Leiste ein Warnband; Laserregeln sind offen und werden vor Freigabe geklärt (TODO).
- **Start/Stopp:** Start wechselt in den Zustand „läuft“ (Start gesperrt, Stopp aktiv und betont, Statuszeile „Anregung läuft“). Stopp bleibt immer bedienbar, auch bei Fehler; während des Stopps „Stoppe …“ (bis 3 s plus Messzeit), danach Bestätigung „Generator aus (zurückgelesen)“. Wird der Generator nicht als aus bestätigt, erscheint ein roter Alarm mit Text.
- **Signal- und Aussteuerungsanzeige:** Balken je Vibrometerkanal (Top/Left/Right) in Prozent mit Zahl und Text, Schwellenmarke für Übersteuerung (Zahl plus Wort, nicht nur Farbe), optischer Pegel als zweiter Balken; keine Messdatenvisualisierung (Spektrum nicht Teil von K1).
- **Generator-Reiter während Anregung:** Amplitude/Offset nur vor dem Start änderbar (Annahme: kein Nachstellen bei laufender Ausgabe, offene Frage O15-3).

## Annahmen

- Diese Fassung deckt nur Modus FFT; kein Nachbau der PSV-Visualisierung.
- Skriptanbindung (R-090/R-092 im Skript) nur als Bezug: dieselben Feldschlüssel wie in der Oberfläche; kein Entwurf hier.
- Reiter ersetzt den `Editor` nicht sofort; Verhältnis dazu klärt der Brief.

## Offene Punkte für den Brief

1. Amplitudengrenze O16 (Wert, Einheit, Bezug Ausgang vs. Shaker, Abschlussimpedanz).
2. Laserregeln beim Punktwechsel/Start.
3. Reiter „Einstellungen“ als eigener Hauptreiter oder im Reiter „Messen“ eingebettet.
4. Nachstellen der Amplitude bei laufender Ausgabe: ja/nein.
