# Design-Brief: Messeinstellungen und Probe-Anregung (UI-K1)

Status: zur Freigabe. Basis: freigegebenes Grunddesign `2026-12-03_UI-K1_grunddesign.md` (Skizze, Feldtabelle, Zustände dort; gilt unverändert, hier nur verbindlich ergänzt). Abweichungen vom Grunddesign: keine. Bezug: R-090, R-091, R-092, O15, O16, Pakete M6 und M10 aus `in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`.

**Nutzerziel und wichtigste Aktionen:** Doktorand/Ingenieur am Messrechner (Desktop, Deutsch) stellt die PSV-Erfassungsparameter ein, entweder auf Basis einer .set oder komplett neu, sieht je Feld Soll und Ist nach dem Zurücklesen und prüft kurz per Probe-Anregung die Aussteuerung. Häufigste Abläufe: (1) .set laden, ein bis drei Werte ändern, übernehmen, Stand prüfen; (2) Probe-Anregung starten, Aussteuerung lesen, stoppen.

**Verhältnis zum `Editor`:** `gui/editor.py` bleibt unverändert und für den Messablauf zuständig (4-Schlüssel-Katalog, Reiter „Messen“). Das neue Widget `Einstellungen` (neue Dateien in `gui/`) ersetzt ihn nicht und baut nicht auf ihm auf. Es teilt nur Tokens, `stil.py`, Hinweisband, Dialoge und die Fassade. Keine doppelte Pflege: Ein Feld gehört genau einem der beiden. Die vier Editor-Schlüssel (Bandbreite, Von, Bis, Mittelung) erscheinen im neuen Reiter lesend mit dem Zusatz „im Reiter Messen einzustellen“, solange der Editor sie besitzt (Annahme; Zusammenführung ist ein späteres Paket).

## Informationshierarchie und Layout

Hauptreiter „Einstellungen“ als dritter Reiter hinter „Messen“ und „Auswerten“ (`QTabWidget` in `hauptfenster.py`). Inhalt von oben nach unten:
1. **Hinweisband** (vorhandene Komponente, Höhe 44 px reserviert, ein Hinweis).
2. **Kopfleiste** (Höhe 48 px): Quelle als zwei Optionen „.set laden“ / „komplett neu“; bei „.set“ Pfadfeld (nur Anzeige) + „Durchsuchen …“ + „Laden“; „Aus PSV zurücklesen“; „Als .set speichern“; Primärknopf „Einstellungen übernehmen“; rechts Zustandstext „Stand: alle Soll = Ist“ bzw. „n Abweichungen“ bzw. „n Änderungen nicht übernommen“ und Zähler „n Abweichungen von .set“.
3. **Arbeitsfläche:** links Reiterliste (feste Breite 160 px, senkrechte Liste mit den neun Namen in Reihenfolge Allgemein, Kanäle, Filter, Frequenz, Fenster, Trigger, SE, Vibrometer, Generator; je Eintrag ein Zählpunkt „n geändert“/„Fehler“ als Text), rechts die Formularfläche des gewählten Reiters in `QScrollArea` (vertikal). Gruppen als Rahmenabschnitte mit Überschrift.
4. **Anregungsleiste** (fest unten, nicht scrollend, in jedem Reiter sichtbar, Höhe nach Inhalt, zwei Zeilen).

Reihenfolge nach Gewicht: Quelle und Stand (Kopf) vor Feldern, Felder vor Anregung; die Anregung ist optisch abgesetzt (Linie oben), wird aber nicht größer als die Einstellungen.

## Visuelle Richtung

Nur vorhandene Tokens aus `gui/tokens.py`, keine neuen Farben: Fläche C_FLAECHE, Hintergrund C_BG, Kopfleiste C_LEISTE, Akzent C_AKZENT nur für „Einstellungen übernehmen“, „Anregung starten“ (nicht wenn gesperrt) und Fokus, Warnband C_WARN_BG/C_WARN_RAND für Laser/Anregung, Fehler C_FEHLER/C_FEHLER_BG, Gesperrtes C_DEAKTIVIERT_TEXT/C_DEAKTIVIERT_BG (Kontrast bereits ≥ 4,5:1). Zeilenhöhe Tabellen 32 px (ZEILENHOEHE_TABELLE_PX), Eingaben 28 px, Knöpfe mind. 32 px. Zahlen rechtsbündig, Einheiten gedämpft hinter dem Feld. Zustände nie nur durch Farbe, immer mit Text oder Symbol (`tokens.symbol()` mit ASCII-Rückfall).

## Komponenten und Inhalte

| Komponente | Zweck/Inhalt | Neu/vorhanden |
|---|---|---|
| `EinstellungenSeite` | Container, Kopf, Liste, Fläche, Anregungsleiste | neu |
| `QuelleLeiste` | Quelle .set/neu, Laden, Zurücklesen, Speichern, Übernehmen, Stand | neu |
| `FeldZeile` | Beschriftung, Eingabe (Zahl, Auswahl, Kontrollkästchen), Einheit, Soll, Ist, Status; Zustände siehe unten | neu (datengetrieben aus dem Katalog aus M1) |
| `KanalTabelle` | Zeile je Kanal für Kanäle, Filter, Fenster, SE (je eigene Spalten) | neu auf `QTableWidget` |
| `AnzeigeFeld` | nur lesen mit Schloss und Grundtext | neu |
| `Anregungsleiste` | Punktwahl, Amplitude, Start, Stopp, Bedingungsliste, Aussteuerung | neu |
| `AussteuerungsBalken` | Prozent, Zahl, Schwellenmarke, Text „übersteuert“ | neu (`QProgressBar`-Stil oder eigenes Widget) |
| Hinweisband, Dialoge, Tokens | Meldungen, Rückfragen | vorhanden |

**Reiterinhalte:** wie Tabelle „Reiterstruktur und Feldtypen“ im Grunddesign. Ergänzungen: Auswahlfelder mit Gerätelisten (Bandbreite, Linien, Bereichsnamen) werden vom Gerät gefüllt, eine leere Liste zeigt „Gerät meldet keine Stufen“ und sperrt das Feld. Messmodus: Anzeige „FFT“. Fenster: Art wählbar, Parameter als AnzeigeFeld „kommt aus .set“. Vibrometer: Messbereich und Trackingfilter schreibbar, Rest AnzeigeFeld. Generator: Felder je gewählter Signalform (nur die jeweils zutreffenden sichtbar); Standardform Pseudo Random zeigt nur Amplitude, Offset und den Hinweis „Frequenzband = Von/Bis (Reiter Frequenz)“. „Signal begrenzen“ als AnzeigeFeld „per COM nicht schreibbar“.

## Interaktionen und Zustände

**Ablauf Übernehmen:** Eingabe ändert nur den Soll-Wert im Widget (Markierung „geändert“). „Einstellungen übernehmen“ schreibt in fester Reihenfolge (Fachlogik aus M4, Oberfläche schreibt nie direkt), liest den Gesamtstand zurück, füllt Ist und Status je Feld. Während des Schreibens sind Eingaben gesperrt, Text „Schreibe … (3/9)“. Teilfehler: erfolgreich geschriebene Felder bleiben, fehlerhafte Felder rot mit Klartext, Gesamtzustand „n Fehler, Rest übernommen“.

**Quelle:** „.set laden“ lädt über die Fassade und liest den Stand aus PSV zurück; alle Felder zeigen danach Ist, Soll = Ist, kein „geändert“. Ändert der Nutzer danach ein Feld, trägt es zusätzlich „weicht von .set ab“. „Komplett neu“: Felder zeigen den aktuellen PSV-Stand (Hinweis im Band neutral: „Messpunkte und Abgleich stammen aus dem aktuellen PSV-Zustand, nicht aus einer Datei“). Wechsel der Quelle mit nicht übernommenen Änderungen öffnet einen Dialog „Änderungen verwerfen?“ (Verwerfen / Abbrechen). „Als .set speichern“ nutzt Dateidialog; Erfolg im Hinweisband.

**Feldzustände** (je Feld einer, Reihenfolge der Priorität von oben): Gesamtsperre; Fehler/nicht verfügbar; abgelehnt; gesperrt mit Grund; nur Anzeige; geändert; Soll = Ist; eingerastet; vom Gerät geändert. Texte wie im Grunddesign, Beispiele: „eingerastet auf 5000 Hz“, „vom Gerät geändert: Trigger aus“, „Der Kanal unterstützt keinen Eingangsbereich“, „Stufen: 1250, 2500, 5000 …“.

**Gesamtsperre** (PSV-Einstellungsdialog offen, Messung läuft, Anregung läuft, Gerät nicht verbunden): alle Eingaben und „übernehmen/laden/speichern“ gesperrt, Lesen/Zurücklesen bleibt, Hinweisband mit Grund und Handlung („Einstellungsdialog in PSV schließen, dann ‚Aus PSV zurücklesen‘“). Nicht verbunden: leere Felder mit Text „Kein Gerät verbunden“.

**Laden/leer/Fehler:** Beim Öffnen des Reiters ohne Stand: Felder leer mit Text „Noch nicht gelesen“ und Knopf „Aus PSV zurücklesen“. Lesen läuft: Fortschrittstext, Eingaben gesperrt. Lesefehler: Hinweisband mit Fehler und „Wiederholen“; keine stille Wiederholung.

### Probe-Anregung (R-092)

Anregungsleiste, zwei Zeilen: Zeile 1 Punktwahl (Auswahlfeld mit Label und Nummer, Liste aus der geladenen Messung/PSV), Amplitude (Anzeige des Wertes aus dem Generator-Reiter in V, nicht hier editierbar, Link „im Reiter Generator ändern“), Start, Stopp. Zeile 2 Bedingungsliste mit Häkchen, Aussteuerungsbalken je Vibrometerkanal (Top, Left, Right) und optischer Pegel, Laserzustand (Text „Laser: aus/an“).

**Bedingungen für Start** (alle als Liste mit Häkchen oder Kreuz, Text bei Kreuz = Grund): (1) Gerät verbunden und Zustand gestoppt, (2) Einstellungen übernommen und Soll = Ist (keine nicht übernommenen Änderungen), (3) Messpunkt gewählt, (4) Amplitude gesetzt und gegen die Grenze geprüft (Grenze `generator.amplitude_max_v`; fehlt sie, Kreuz mit Text „Amplitudengrenze nicht festgelegt (O16)“), (5) Laserregeln erfüllt (solange offen: Kreuz „Laserregeln nicht freigegeben“), (6) Build ohne uncommittete Änderungen (`git_dirty` sperrt, Text „Software-Stand mit Änderungen (git_dirty)“, Annahme des Nutzers; bei unbekanntem Stand `None` ebenfalls Kreuz „Software-Stand unbekannt“), (7) keine Betriebssperre durch Skript oder Messung. **Solange (4) oder (5) nicht erfüllt sind, bleibt Start gesperrt;** die Entscheidung trifft ausschließlich die Fachfunktion `probe_moeglich()` (M9), die Oberfläche zeigt ihr Ergebnis samt Gründen und rechnet nichts selbst.

**Ablauf:** Punkt wählen verändert den Laser nicht. Start beschriftet „Anregung starten (Laser fährt, Laser an)“, Warnband über der Leiste. Klick startet; Zustand „Vorbereiten“ (alles gesperrt außer Stopp), dann „Anregung läuft“ (Statuszeile, Start gesperrt, Stopp betont in C_FEHLER-Stil mit Beschriftung „Stopp“). Generator-Reiter und Amplitude sind gesperrt mit Grund „Anregung läuft; zum Ändern stoppen und neu starten“ (kein Nachstellen). Stopp ist immer bedienbar (auch bei Fehler und im Zustand Vorbereiten). Stoppen: Text „Stoppe … (bis zu 3 s plus Messzeit)“, danach Bestätigung „Generator aus (zurückgelesen)“. Nicht bestätigt: roter Alarm im Hinweisband (nicht schließbar bis quittiert) „Generator nicht bestätigt aus – Shaker prüfen“. Fensterschließen oder Reiterwechsel während der Anregung: Reiterwechsel erlaubt, Anregungsleiste bleibt in „Einstellungen“ sichtbar und der Zustand „Anregung läuft“ steht zusätzlich in der Statuszeile; Fensterschließen fragt „Anregung läuft – stoppen und schließen?“ und stoppt zuerst.

**Aussteuerung:** Balken in Prozent mit Zahl, Schwellenmarke, Text „übersteuert“ ab Schwelle (Schwelle kommt vom Gerät bzw. aus der Fachlogik, nicht erfunden; fehlt sie, keine Marke und Text „Schwelle unbekannt“). Aktualisierung höchstens 2/s, ohne Fokus- oder Layoutwechsel. Ausfall der Lesewerte: Balken leer mit „keine Daten“, kein Abbruch der Anregung.

## Responsives Verhalten

Desktop, Mindestgröße wie Hauptfenster (1100 × 680 px, `FENSTER_MIN_*`), Standard 1366 × 768. Reiterliste fix 160 px; Formularfläche nimmt den Rest, Felder wachsen nicht über 480 px Breite, Tabellen füllen die Breite mit horizontaler Scrollleiste, erste Spalte (Kanalname) fixiert sichtbar. Anregungsleiste bricht bei < 1250 px Breite in drei Zeilen (Aussteuerung unter Bedingungen) statt Elemente abzuschneiden. Vertikal scrollt nur die Formularfläche, Kopf und Anregungsleiste bleiben. Textvergrößerung der Systemschrift bis 125 % ohne abgeschnittene Beschriftung. Keine Touch-/Mobilansicht.

## Accessibility

- **Tastatur:** Alle Funktionen per Tab erreichbar, Reihenfolge: Kopfleiste (links nach rechts), Reiterliste (ein Tab-Stopp, Pfeil hoch/runter wechselt Reiter, Reiter wird sofort angezeigt), Formularfläche (zeilenweise, links nach rechts), Anregungsleiste. Tabellen: Pfeiltasten wechseln Zellen, Enter/F2 bearbeitet, Esc verwirft die Zellbearbeitung, Tab verlässt die Tabelle erst am Ende. Strg+Enter = „Einstellungen übernehmen“ (nur wenn nicht gesperrt), Strg+1…9 wählt den Reiter. **Kein** Tastaturkürzel für „Anregung starten“ (bewusste Handlung per Klick oder Leertaste auf fokussiertem Knopf); Esc in der Anregungsleiste löst Stopp aus, solange Anregung läuft.
- **Fokus:** sichtbarer Fokusrahmen 2 px C_AKZENT bei jedem bedienbaren Element; Fokus springt nie automatisch ins Hinweisband; nach „übernehmen“ bleibt der Fokus auf dem Knopf; gesperrte Elemente bleiben fokussierbar (Schreibschutz statt Deaktivierung, damit der Grundtext per Screenreader gelesen wird), außer Start/Übernehmen, die `setEnabled(False)` mit sichtbarem Grundtext in der Nähe nutzen und per `accessibleDescription` den Grund tragen.
- **Semantik:** `accessibleName` je Eingabe = Beschriftung + Einheit; je Kanalzelle Kanalname und Spalte; Statusänderungen („eingerastet“, Fehler) werden als Text in einer `accessibleDescription` des Feldes geführt; Aussteuerungsbalken tragen Wert und „übersteuert“ als Text; Hinweisband meldet bei Fehlern per Alarm-Rolle.
- **Kontrast:** Text ≥ 4,5:1, Rahmen/Fokus ≥ 3:1 (vorhandene Token-Paare, keine neuen). Statusinformation immer Text oder Symbol zusätzlich zur Farbe.
- **Beschriftungen:** deutsche Klartexte, keine Abkürzung ohne PSV-Entsprechung (PSV-Begriffe wie „Ref“, „SE“ bleiben, Tooltip mit Langform).

## Technische Hinweise

- Neue Dateien in `/home/user/BA_Jakob-Busch_P/software/src/ldv_automation/gui/` (Namensvorschlag `einstellungen_reiter.py`, `einstellungen_felder.py`, `anregungsleiste.py`), Einbindung in `hauptfenster.py` (Reiterliste um 478 ff.), Anbindung nur über `gui/fassade.py`; keine COM- oder Whitelist-Logik in der Oberfläche; Generator und Laser nie direkt aus der GUI schreiben (nur über `probe_start/probe_stop` aus M9).
- `editor.py` unverändert. Keine neuen Abhängigkeiten (PySide6 6.11.3 vorhanden). Qt-Regel `updateGeometry()` bei Änderungen sichtbarer Felder (Signalform wechselt Felder).
- Datengetrieben aus dem Katalog von M1; Gerätelisten und Grenzen aus der Fassade, nicht in der GUI erfunden.
- Tests pytest-qt (Marker `gui`) gegen Fassade und Simulator; Simulatorfälle für Einrasten, stilles Ändern, Kanalfehler, „Einstellungen gesperrt“, Generator-Aus-Fehler.
- Paketgrenzen: **M6** = Einstellungsreiter, Quelle, Zustände (UI-1 bis UI-17), **M10** = Anregungsleiste (UI-18 bis UI-30).

## UI-Akzeptanzkriterien

M6:
- UI-1: Im Hauptfenster gibt es einen dritten Reiter „Einstellungen“ hinter „Messen“ und „Auswerten“; der Reiter „Messen“ und der `Editor` verhalten sich unverändert.
- UI-2: Die Reiterliste zeigt in dieser Reihenfolge: Allgemein, Kanäle, Filter, Frequenz, Fenster, Trigger, SE, Vibrometer, Generator; Pfeil hoch/runter wechselt den Reiter, Strg+1…9 ebenfalls.
- UI-3: Die Kopfleiste enthält die Optionen „.set laden“ und „komplett neu“, „Aus PSV zurücklesen“, „Als .set speichern“ und „Einstellungen übernehmen“; „Laden“ und Pfadfeld erscheinen nur bei „.set laden“.
- UI-4: Nach „.set laden“ zeigen alle Felder Soll = Ist und keine Markierung „geändert“; der Zustandstext lautet „Stand: alle Soll = Ist“.
- UI-5: Ändert der Nutzer ein Feld, erscheint am Feld „geändert“ mit Symbol und der Kopftext „1 Änderung nicht übernommen“; bei geladener .set zusätzlich „weicht von .set ab“.
- UI-6: Wechsel der Quelle mit nicht übernommenen Änderungen öffnet einen Dialog mit „Verwerfen“ und „Abbrechen“; „Abbrechen“ ändert nichts.
- UI-7: „Einstellungen übernehmen“ schreibt, liest zurück und zeigt je Feld Soll, Ist und Status; rastet das Gerät einen Wert ein, steht am Feld „eingerastet auf <Wert> <Einheit>“, ändert das Gerät still einen Wert, „vom Gerät geändert“.
- UI-8: Ein Wert außerhalb der Gerätegrenzen oder Stufen wird nicht übernommen; das Feld ist rot mit Text zum gültigen Bereich oder den Stufen; die übrigen Felder bleiben nutzbar.
- UI-9: Bandbreite und Linien bieten nur vom Gerät gemeldete Stufen an; bei leerer Liste ist das Feld gesperrt mit Text „Gerät meldet keine Stufen“.
- UI-10: Fensterparameter, Inv., TEDS, Gate/AUX IN, „Signal begrenzen“ und die Vibrometer-Anzeigen sind Anzeigefelder mit Schloss und sichtbarem Grundtext; sie sind nicht bearbeitbar, aber per Tab fokussierbar.
- UI-11: Ein Feldfehler (z. B. Vibrometerkanal: „Der Kanal unterstützt keinen Eingangsbereich“) wird im Feld in Klartext gezeigt, die übrigen Felder der Zeile und des Reiters bleiben nutzbar.
- UI-12: Bei offenem PSV-Einstellungsdialog, laufender Messung oder Anregung oder fehlender Verbindung sind alle Eingaben und die Knöpfe „übernehmen/laden/speichern“ gesperrt, das Hinweisband nennt Grund und Handlung, „Aus PSV zurücklesen“ bleibt (außer ohne Verbindung) bedienbar.
- UI-13: Ohne gelesenen Stand zeigen die Felder „Noch nicht gelesen“ statt Werten; bei Lesefehler erscheint ein Hinweis mit „Wiederholen“, ohne automatische Wiederholung.
- UI-14: Der Reiter „Kanäle“ zeigt eine Zeile je Kanal (am Gerät 9) mit den Spalten Aktiv, Ref, Index, Richtung, Bereich, Kopplung, Impedanz, IEPE, Größe, Faktor, Einheit (nur Anzeige), Name, Kurzname; die Kanalnamen bleiben beim horizontalen Scrollen sichtbar.
- UI-15: Im Reiter Generator erscheinen nur die zur Signalform gehörenden Felder; für Pseudo Random nur Amplitude, Offset und der Hinweis auf Von/Bis.
- UI-16: Im Reiter Allgemein ist der Messmodus als „FFT“ nur angezeigt (gesperrt mit Grund).
- UI-17: Alle Funktionen sind per Tastatur bedienbar, jedes bedienbare Element zeigt einen sichtbaren Fokusrahmen (2 px, C_AKZENT); die Tab-Reihenfolge entspricht dem Abschnitt Accessibility; Strg+Enter löst „übernehmen“ nur im nicht gesperrten Zustand aus.

M10:
- UI-18: Die Anregungsleiste ist in jedem Reiter von „Einstellungen“ am unteren Rand sichtbar und scrollt nicht mit.
- UI-19: Der Start-Knopf ist gesperrt, solange `probe_moeglich()` nicht alle Bedingungen erfüllt; die Leiste listet jede Bedingung mit Häkchen oder Kreuz und bei Kreuz den Grund im Klartext.
- UI-20: Ohne gesetzte Amplitudengrenze (O16 offen) ist Start gesperrt und die Leiste zeigt „Amplitudengrenze nicht festgelegt (O16)“; ebenso „Laserregeln nicht freigegeben“, solange die Laserregeln offen sind.
- UI-21: Bei `git_dirty = True` oder `None` ist Start gesperrt mit Grund „Software-Stand mit Änderungen“ bzw. „Software-Stand unbekannt“.
- UI-22: Fehlen Messpunkt oder übernommene Einstellungen (Soll ≠ Ist, nicht übernommene Änderungen), ist Start gesperrt mit entsprechendem Grund; die Oberfläche trifft die Entscheidung nicht selbst, sondern zeigt das Ergebnis der Fachfunktion.
- UI-23: Die Auswahl eines Messpunkts bewegt den Laser nicht; der Start-Knopf trägt den Text „Anregung starten (Laser fährt, Laser an)“ und über der Leiste steht ein Warnband.
- UI-24: Während „Vorbereiten“ und „Anregung läuft“ ist Start gesperrt, Stopp aktiv und hervorgehoben; Generator-Reiter und Amplitude sind gesperrt mit Text „Anregung läuft; zum Ändern stoppen und neu starten“.
- UI-25: Stopp ist in jedem Zustand der Anregung bedienbar, auch im Zustand „Vorbereiten“ und nach einem Fehler; Esc in der Leiste löst Stopp aus.
- UI-26: Nach Stopp erscheint „Generator aus (zurückgelesen)“; wird der Generatorzustand nicht als aus bestätigt, erscheint ein nicht schließbarer roter Alarm „Generator nicht bestätigt aus – Shaker prüfen“ bis zur Quittierung.
- UI-27: Je Vibrometerkanal (Top, Left, Right) steht ein Balken mit Prozentzahl als Text; Übersteuerung wird zusätzlich zur Farbe als Text „übersteuert“ gezeigt; fehlen Lesewerte, steht „keine Daten“ und die Anregung läuft weiter.
- UI-28: Die Aussteuerungsanzeige aktualisiert höchstens zweimal pro Sekunde und verschiebt weder Fokus noch Layout.
- UI-29: Fenster schließen während der Anregung fragt „Anregung läuft – stoppen und schließen?“ und stoppt zuerst; Reiterwechsel stoppt nicht, der Zustand „Anregung läuft“ steht in der Statuszeile.
- UI-30: Es gibt kein Tastaturkürzel zum Starten der Anregung; Start ist nur per Klick oder Leertaste/Enter auf dem fokussierten Knopf möglich. Bei 1100 × 680 px sind Kopfleiste, Anregungsleiste und mindestens die Felder des Reiters „Frequenz“ ohne Abschneiden sichtbar; bei < 1250 px bricht die Leiste in drei Zeilen um.

## Annahmen

- Eigener Hauptreiter „Einstellungen“ (bestätigt); Modus FFT; kein Nachstellen der Amplitude bei laufender Ausgabe, Ändern = Stopp und Neustart (bestätigt); Start bleibt gesperrt bis O16 geklärt (bestätigt); `git_dirty` sperrt auch den Button (Annahme des Nutzers).
- Die vier Editor-Schlüssel erscheinen im neuen Reiter lesend (Annahme, siehe oben); eine Zusammenführung mit dem Editor ist nicht Teil von M6/M10.
- Schwelle für „übersteuert“ liefert die Fachlogik/das Gerät; ist keine bekannt, keine Marke.
- Anzeigewerte der Anregungsleiste (Aussteuerung) kommen über `GetSignalAmplitudes` aus M9, Verhalten im Dauerbetrieb am Gerät ungeprüft (V7).

## Offene Entscheidungen

1. Wert und Bezug der Amplitudengrenze O16 (Auswirkung: ohne sie bleibt UI-19/UI-20 dauerhaft „gesperrt“, M11 nicht möglich).
2. Laserregeln (Auswirkung: Bedingung 5 bleibt Kreuz; Text des Start-Knopfes ggf. anpassen).
3. Soll die Zusammenführung mit dem Editor (Bandbreite, Von, Bis, Mittelung nur einmal einstellbar) später folgen? (Auswirkung: doppelte Bedienwege bis dahin.)

## Nicht enthalten

Visualisierung von Messdaten (Spektrum, Live-Signal), Skriptanbindung (nur gleiche Feldschlüssel als Bezug, Entwurf in M4), Messmodi außer FFT, Mobilansicht, Änderungen an `editor.py`, Hardware-Prüfungen am Messrechner, Verschiebung/Nachstellen der Amplitude bei laufender Ausgabe.
