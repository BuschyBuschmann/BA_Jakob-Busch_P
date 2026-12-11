# Design-Brief A6-2: Benachrichtigung in der GUI

Stand: 2026-12-11 · Status: vom Nutzer freigegeben (Grunddesign und Brief) · Erstellt vom `ui-designer`.
Basis: ADR-040, Backend `software/src/ldv_automation/benachrichtigung/`.

## Ziel

Der Nutzer sieht auf einen Blick, wer nach der Messung benachrichtigt wird und ob die Übergabe klappt.
Er wählt Empfänger, sendet eine Testnachricht und speichert die Wahl optional als Standard.
Die Messung wird nie gestört.

## Layout

- **Statuszeile** (`hauptfenster.py`, `statuszeile`): rechts ein Chip `btn_benachrichtigung`
  (`QToolButton`, StrongFocus), öffnet den Dialog. Zustände immer Symbol + Wort:
  `✉ Outlook ✓` (bereit), `!` (letzte Übergabe fehlgeschlagen), `–` (nicht eingerichtet/aus),
  `⏳` (Kanal hängt, `haengende_kanaele`), „✉ keine Benachrichtigung“ (keine Empfänger),
  „✉ aus“ (`benachrichtigung_aktiv` falsch). Unter ca. 1100 px Breite nur „✉“ + Gesamtzustandssymbol;
  Tooltip und `accessibleName` tragen immer den Volltext. Webex nur anzeigen, wenn ein echter Kanal existiert.
- **Dialog „Benachrichtigung“** (neu: `gui/benachrichtigung_dialog.py`, nicht modal, `QDialog`,
  Mindestgröße ca. 560 × 440, Inhalt in `QScrollArea`):
  1. Titel (11 pt), ein Satz Erklärung.
  2. Empfänger: Kontrollkästchen aus den Adressbuch-Namen, Knöpfe „Standard“, „Keine“,
     „Als Standard speichern“. Hinweis: „Ohne Speichern gilt die Wahl nur für diese Sitzung. Adressen werden nie angezeigt.“
  3. Kanäle: je Kanal Symbol + Wort + letzte Übergabe.
  4. „Testnachricht senden“ + Ergebniszeile.
  5. Tabelle „Letzte Zustellungen“ (höchstens 20, neueste oben): Zeit, Kanal, Empfänger, Anlass, Ergebnis.
  6. „Schließen“.
- **Startdialog „Durchgang starten: echte Messung“** (`gui/dialoge.py`): eine Zeile unter den vorhandenen Angaben,
  vor den Knöpfen: „Benachrichtigung: A. Beispiel, B. Beispiel (Outlook)“ bzw. „keine Empfänger gewählt“ bzw. „aus“,
  plus Knopf „ändern …“ (öffnet den Dialog; Startdialog bleibt bedienbar). Blockiert den Start nie.
- **Hinweisband** (`anzeige.py`, `Hinweis`/`BandKnopf`): neuer Fall für Zustellfehler, Stil `warn`, nie Alarm,
  Priorität unter den Messfehlerfällen 1, 4, 5. Text: „Benachrichtigung an Outlook nicht übergeben (A. Beispiel, 14:10).
  Die Messung läuft weiter.“, bei mehreren „N Benachrichtigungen nicht übergeben“. Knöpfe „Details“ (öffnet Dialog), „Verstanden“.

## Wortlaut (verbindlich)

Erfolg „an Outlook übergeben“ (nie „zugestellt“, „gesendet“, „angekommen“); Fehler „nicht übergeben: <Grund>“;
Zeitlimit „nicht übergeben: Zeitlimit“; Queue voll „verworfen“. Dialoghinweis (einmal, klein):
„Übergeben heißt: an Outlook weitergereicht. Ob die Mail ankommt, wird nicht geprüft.“
Kein Adressbuch: „Kein gültiges Adressbuch. Lege `benachrichtigung.json` lokal auf dem Messrechner an (siehe Skript-Dokumentation).“

## Interaktionen

- Empfängerwahl wirkt sofort für die Sitzung über `Sitzung.waehle_empfaenger(*namen)`,
  `waehle_standard_empfaenger()`, `waehle_keine_empfaenger()`.
- „Testnachricht senden“: `Sitzung.sende_testnachricht(warte=False)` an alle gewählten Empfänger; währenddessen
  deaktiviert („wird übergeben …“); ohne Empfänger deaktiviert mit Tooltip „Kein Empfänger gewählt“; nie blockierend
  im GUI-/Geräte-Thread; Ergebnis in Ergebniszeile und Liste (Anlass „Test“).
- „Als Standard speichern“: schreibt nur die aktuell gewählten Namen. Aktiv nur bei Abweichung vom gespeicherten Standard.
  Erfolg: „Standard gespeichert: <Namen>.“ Fehler: Warnhinweis „Standard nicht gespeichert: <Grund ohne Adresse>.
  Die Wahl gilt weiter für diese Sitzung.“ (und gelbes Band); Messung unberührt.
- Aktualisierung über das vorhandene Sitzungsereignis `benachrichtigung_zustellung` bzw. den Zustandsbild-Mechanismus
  (kein Polling-Thread, GUI-Zugriffe nur im GUI-Thread).
- Zustände: Laden („…“), kein/ungültiges Adressbuch (Liste deaktiviert, ohne Adresse), keine Empfänger,
  Kanal bereit/hängt/nicht eingerichtet, Test läuft, Fehler, Benachrichtigung ausgeschaltet
  („Benachrichtigung ist ausgeschaltet“; Wahl/Test deaktiviert).
- Fokus: sichtbarer Fokus überall; Esc schließt den Dialog; Fokus kehrt zum Chip zurück.
  Tab-Reihenfolge: Empfängerkästchen, Standard, Keine, Als Standard speichern, Testnachricht, Tabelle, Schließen.

## Technische Hinweise

- Importrichtung: GUI importiert nur aus `ldv_automation.sitzung` (und GUI-Modulen), nie aus `ldv_automation.benachrichtigung`.
  Fehlende Re-Exporte gehören zur Umsetzung. Qt-freie Anzeigelogik nach `gui/anzeige.py`; Fassade `gui/fassade.py` erhält die nötigen Methoden.
- **Pflicht Schließen:** `HauptFenster.closeEvent` ruft, wenn das Schließen feststeht, genau einmal
  `Sitzung.schliesse_benachrichtigung()` auf (Rückgabe = Anzahl nicht übergebener Nachrichten), wartet höchstens `frist_s`,
  Statuszeile „Benachrichtigungen werden übergeben …“; bei offenen Nachrichten einmalige Meldung „N Benachrichtigungen nicht übergeben“,
  blockiert das Schließen nicht; kein doppelter Flush bei mehrfachem closeEvent.
- Nur vorhandene Tokens aus `gui/tokens.py`, keine neuen Farben/Schriften/Abhängigkeiten; Status nie nur durch Farbe.

## Backend-Umsetzungsaufgabe „Standard speichern“ (zuerst)

1. `benachrichtigung/adressbuch.py`: neue Funktion (z. B. `speichere_standard(pfad, namen)`): Roh-JSON neu lesen, nur Schlüssel
   `standard` ersetzen (Namen gegen `adressbuch` validiert, unbekannt ⇒ `AdressbuchFehler`), `art`, `schema_version`, `adressbuch`
   inhaltlich unverändert, Ergebnis mit `pruefe_adressbuch` prüfen, atomar schreiben (temporäre Datei im selben Ordner, `fsync`, `os.replace`),
   Fehlertexte ohne Adressen. **Nutzerentscheidung:** weicht die SHA-256 der Datei vom Stand beim Laden ab, wird NICHT geschrieben (Fehler/Hinweis).
2. Durchreichen über `Benachrichtiger` und `Sitzung` (z. B. `Sitzung.speichere_standard_empfaenger()`); Fehler als Rückgabe/Ausnahme, die die GUI als Hinweis zeigt;
   nie im Geräte-Thread, kein Eingriff in laufende Messung. Pfad zum Adressbuch ggf. durchreichen (vom Umsetzer zu prüfen).
3. Tests (Pflicht): Adressen inhaltsgleich nach Speichern; Datei byte-gleich bis auf `standard` (bei unveränderter Wahl byte-gleich); atomar
   (Abbruch beim Schreiben lässt Original intakt); unbekannter Name ⇒ Fehler, Datei unverändert; geänderte Datei (SHA) ⇒ Fehler, nicht überschrieben;
   kein Adresstext in Fehlermeldungen; Datei fehlt/nicht schreibbar ⇒ Fehler ohne Ausnahme bis zur Messung.
4. `waehle_*` bleibt sitzungsgebunden und schreibt nie.

## UI-Akzeptanzkriterien

- UI-1: Chip `btn_benachrichtigung` per Tab erreichbar, sichtbarer Fokus, Enter/Leertaste öffnet den Dialog.
- UI-2: Chip zeigt Symbol + Wort für bereit, Übergabe fehlgeschlagen, nicht eingerichtet/aus, hängt, keine Empfänger; Tooltip und `accessibleName` nennen den Volltext.
- UI-3: Bei Statuszeilenbreite 1100 px nur „✉“ + Zustandssymbol; Durchgangsanzeige wird nicht zusätzlich gekürzt.
- UI-4: Dialog zeigt alle Adressbuch-Namen als Kontrollkästchen, vorbelegt mit der Sitzungswahl; nirgends eine E-Mail-Adresse (Dialog, Tooltips, Band, Meldungen, Tabelle).
- UI-5: Kästchenwechsel ruft sofort `waehle_empfaenger`; „Standard“/„Keine“ rufen `waehle_standard_empfaenger`/`waehle_keine_empfaenger`; Chip und Startdialog folgen sofort.
- UI-6: „Testnachricht senden“ an alle gewählten Empfänger, währenddessen deaktiviert, ohne Empfänger deaktiviert mit Tooltip, blockiert die Oberfläche nicht; Ergebnis in Ergebniszeile und Liste (Anlass „Test“).
- UI-7: Liste „Letzte Zustellungen“ höchstens 20 Einträge, neueste oben, mit „an Outlook übergeben“/„nicht übergeben: …“/„verworfen“; „zugestellt“, „gesendet“, „angekommen“ kommen in der Oberfläche nicht vor.
- UI-8: „Als Standard speichern“ nur bei Abweichung vom gespeicherten Standard aktiv; Erfolg „Standard gespeichert: <Namen>“ und Knopf wieder inaktiv; Fehler Warnhinweis ohne Adresse, Sitzungswahl bleibt.
- UI-9: Ohne Klick auf „Als Standard speichern“ bleibt `benachrichtigung.json` byte-gleich.
- UI-10: Nach „Als Standard speichern“ sind `adressbuch`, `art`, `schema_version` inhaltlich unverändert (Backend-Test), atomar; bei Fehlschlag bleibt das Original intakt; bei geänderter Datei (SHA) wird nicht geschrieben.
- UI-11: Dialog „Durchgang starten: echte Messung“ enthält die Zeile „Benachrichtigung: …“ und „ändern …“; Start bleibt unabhängig bedienbar.
- UI-12: Zustellfehler ⇒ Hinweisband-Hinweis Stil `warn` ohne Alarm, mit „Details“ und „Verstanden“, mehrere zusammengefasst; Messfehlerhinweise (Fälle 1, 4, 5) haben Vorrang; Messung wird weder angehalten noch verzögert.
- UI-13: Fehlt das Adressbuch oder ist es ungültig, ist die Empfängerliste deaktiviert, Text „Kein gültiges Adressbuch …“; Oberfläche startet und misst normal.
- UI-14: Beim Schließen wird `Sitzung.schliesse_benachrichtigung()` genau einmal aufgerufen; Wartezeit höchstens `frist_s`; offene Nachrichten werden mit Zahl gemeldet, ohne das Schließen zu verhindern.
- UI-15: Code in `gui/` importiert nichts aus `ldv_automation.benachrichtigung` (Test oder `grep`).
- UI-16: Tab-Reihenfolge wie oben, Esc schließt, Fokus kehrt zum Chip zurück.
- UI-17: Bei 1366 × 768 und 125 % Schrift (Mindestfenster 1100 × 680) im Dialog nichts abgeschnitten (scrollbar); Hauptfenster und Statuszeile bleiben bedienbar.
- UI-18: Nur vorhandene Tokens; Status nie nur durch Farbe.
- UI-19: Bei `benachrichtigung_aktiv` falsch zeigt der Chip „✉ aus“, der Dialog „Benachrichtigung ist ausgeschaltet“, Empfängerwahl/Test deaktiviert.

## Nicht enthalten

Bearbeiten/Anlegen/Anzeigen von Adressen; Webex-Einrichtung; Ton/Popups; Änderung der Nachrichtentexte; Hardwaretest des Outlook-Kanals (BN1–BN11, beim Nutzer).
