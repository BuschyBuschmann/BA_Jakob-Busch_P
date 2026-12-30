# Prüfanleitung Benachrichtigung per Outlook am Messrechner (R-025, Gerätetest C8)

> **Gültig für Version 0.4.0** (angepasst 2026-12-30). Vertiefung zu GT-811 und GT-812. Installation, Variablen (`$PY`, `$ARB`, `$T`, `$S`, `$KON`, `$REF`) und Reihenfolge stehen in `gesamttest_0.4.0.md`, Abschnitt 0; Ergebnisse kommen in `protokoll_gesamttest_0.4.0.md`.

Stand: 2026-12-30 (ursprünglich 2026-12-10, Paket A6-1). Geprüft wird hier das Skript; in der Oberfläche gibt es dafür den
Dialog „Benachrichtigung“ mit „Testnachricht senden“ (Schritt BN12).
Grundlage: `software/docs/skript.md` Abschnitt 11, `software/src/ldv_automation/benachrichtigung/`,
`software/tools/beispiele/skript_benachrichtigung.py`, Gesamtplan Zeile A6 und C8, offene Frage O10
(W1 bis W8).

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat** (danach `/laborbuch`; erst dann
setzt sich der Stand „am Gerät bestätigt“). In der Cloud ist alles mit einer Attrappe und einem
Ersatzmodul für pywin32 getestet; **am Gerät ist nichts davon bestätigt**. Ganz neu am Gerät sind: der Aufruf
von Outlook über COM aus einem Hintergrund-Thread (`CoInitialize`, `Dispatch("Outlook.Application")`,
`CreateItem(0)`, `Send()`), das Verhalten von Outlook bei Sicherheitsdialog, geschlossenem Outlook und
„neuem Outlook“ sowie die Eingangskontrolle bei Daniel und Florian. Eine Abweichung ist ein **Befund,
kein Fehler der Anleitung**: Meldung wörtlich, Rückgabewert (`$LASTEXITCODE`) und Uhrzeit notieren,
nichts vor Ort ändern.

## Sicherheitsrahmen

- **Kein Zugriff auf die PSV.** Das Beispielskript benutzt immer den Simulator (`oeffne` ohne `psv`),
  es gibt keine Betriebssperre und keine Verbindung zum Vibrometer. PSV muss nicht laufen.
- **Es gehen echte E-Mails heraus.** Daniel und Florian vorher informieren („Testnachrichten mit dem
  Betreff `LDV: ...` vom Messrechner, bitte nur Eingang bestätigen“). Der erste Versand geht an eine eigene
  Adresse (BN5), erst danach an Daniel und Florian (BN6). Wenige Nachrichten, keine Schleifen.
- **Adressen gehören nur in die lokale Adressbuchdatei** `benachrichtigung.json` auf dem Messrechner
  (nicht ins Repository, nicht in die Konfiguration, nicht in dieses Protokoll, nicht auf Fotos von
  Bildschirmen). Im Protokoll nur Namen, Kanal und SHA-256 der Datei. Adressen erfindet niemand: Jakob trägt
  die echten ein.
- Der Messdaten-Ordner des Beispielskripts ist temporär (`--messdaten` nur angeben, wenn nötig); das
  Skript schreibt nichts in `$T\daten` oder `$T\daten_skript`.
- Die Nachricht enthält nur Messungsname, Ereignis, Uhrzeit und Durchgangsname. Kommt etwas anderes an
  (Pfad, Fehlertext, Messwert), ist das ein Befund.
- „Übergeben“ heißt nur: an Outlook übergeben. Ob die Nachricht ankommt, zeigt allein die
  Eingangskontrolle beim Empfänger.

## Vorbereitung (PowerShell im PyCharm-Terminal)

Die Variablen **in jedem neuen Terminal-Tab neu setzen**. Platzhalter ohne die spitzen Klammern eintragen.

```powershell
$PY   = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$ARB  = "D:\Messdaten\DAL\BA Jakob Busch"
$T    = "$ARB\gesamttest_0.4.0"
$S    = "$T\paket"
$BN   = "$S\tools\skript_benachrichtigung.py"        # Beispielskript aus dem Offline-Paket
$env:PYTHONUTF8 = 1
$BUCH = "$ARB\benachrichtigung.json"                  # lokale Adressbuchdatei, NICHT im Repository
$KONF = "$ARB\konfig_benachrichtigung.json"           # lokale Konfiguration für diesen Test
```

Lokale Konfiguration `$KONF` (ersetzt den Pfad durch den absoluten Pfad von `$BUCH`; es genügt dieser
Inhalt, andere Schlüssel haben Standardwerte):

```json
{
  "art": "ldv-messrechner-konfig",
  "schema_version": 1,
  "email_kanal": "outlook",
  "benachrichtigung_frist_s": 30,
  "benachrichtigung_datei": "D:\\Messdaten\\DAL\\BA Jakob Busch\\benachrichtigung.json"
}
```

Adressbuch `$BUCH` (Vorlage `$S\konfig\beispiel_benachrichtigung.json`; echte Adressen nur hier
eintragen, optional zusätzlich ein Eintrag „Jakob“ mit der eigenen Adresse für BN5):

```json
{
  "art": "ldv-benachrichtigung",
  "schema_version": 1,
  "adressbuch": {
    "Daniel":  {"outlook": "<Adresse von Daniel>"},
    "Florian": {"outlook": "<Adresse von Florian>"},
    "Jakob":   {"outlook": "<eigene Adresse>"}
  },
  "standard": ["Daniel", "Florian"]
}
```

Das Beispielskript hat die Argumente `--konfig DATEI` (Messrechner-Konfiguration), `--an NAME ...`
(Empfänger aus dem Adressbuch), `--durchgang` (zusätzlich zwei Messungen im Simulator) und
`--messdaten ORDNER`. Hilfe: `& $PY $BN --help`. Rückgabe: 0 alle übergeben, 1 mindestens ein Ergebnis
ungleich `uebergeben` oder Fehler, 2 Gerät belegt.

## A. Voraussetzungen und Trockenprobe (keine Mail)

| Nr | Befehl / Handlung | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| BN1 | Outlook am Messrechner: Version und Typ notieren (klassisches Outlook für Windows; in der Titelleiste kein Schalter „Neues Outlook“ aktiv). Das Konto des Messrechners ist das Standardkonto; Outlook ist geöffnet und angemeldet. Prüfen: `& $PY -c "import win32com.client, pythoncom; print('pywin32 ok')"` | „pywin32 ok“. **Das „neue Outlook“ hat keine COM-Schnittstelle:** ist es aktiv, den Schalter „Neues Outlook“ ausschalten und das klassische Outlook verwenden; ist das nicht möglich, hier abbrechen und als Befund notieren | | |
| BN2 | Adressbuch und Konfiguration anlegen (siehe oben). Prüfung ohne Adressen in der Ausgabe: `& $PY -c "from pathlib import Path; from ldv_automation.benachrichtigung import lade_adressbuch; b = lade_adressbuch(Path(r'$BUCH')); print(b.namen, b.standard, b.sha256)"` | Namen (z. B. `('Daniel', 'Florian', 'Jakob')`), Standard `('Daniel', 'Florian')` und der SHA-256 (**notieren**, kommt in BN10 wieder); **keine** Adresse in der Ausgabe. Eine Fehlermeldung nennt nur Pfad oder JSON-Stelle, nie eine Adresse | | |
| BN3 | `& $PY $BN` danach `$LASTEXITCODE` (ohne `--konfig`: Attrappe, nichts wird gesendet) | „Testnachricht:“, zwei Zeilen `attrappe … uebergeben`, „Durchgang (Simulator) …“, sechs weitere Zeilen `uebergeben`; Rückgabewert 0; **keine** Mail, Outlook wird nicht angesprochen | | |
| BN4 | `& $PY $BN --konfig $KONF --an Niemand` danach `$LASTEXITCODE` | „Abbruch: Unbekannter Empfänger 'Niemand'; bekannt: …“ (nur Namen), Rückgabewert 1; **keine** Mail. Freie Adresseneingabe ist nicht möglich | | |

## B. Testnachricht über Outlook

Vorher: Daniel und Florian informiert ☐; Outlook läuft ☐; Uhrzeit des Messrechners notieren: ________.

| Nr | Befehl / Handlung | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| BN5 | Erst an die eigene Adresse: `& $PY $BN --konfig $KONF --an Jakob` danach `$LASTEXITCODE` (Eintrag „Jakob“ im Adressbuch nötig; sonst BN6 mit nur einem Empfänger beginnen) | Eine Zeile `outlook  Jakob  uebergeben`, Rückgabewert 0, Dauer wenige Sekunden. In der Eingangsbox (Betreff `LDV: Testnachricht`, Text „Ereignis: Testnachricht“, „Uhrzeit: <Datum Uhrzeit> +0100/+0200“, **keine** Zeilen zu Messung oder Durchgang). In „Gesendete Elemente“ am Messrechner: die Mail steht dort. **Notieren:** Absenderkonto, Dauer bis Eingang, Ordner (Posteingang/Spam) | | |
| BN6 | `& $PY $BN --konfig $KONF` (Standard: Daniel und Florian), danach `$LASTEXITCODE` | Zwei Zeilen `uebergeben`, Rückgabewert 0. **Eingangskontrolle bei Daniel und Florian:** Eingang ja/nein, Zeit, Ordner, Inhalt wie BN5. Ausgabe und Beobachtungen hier notieren | | |
| BN7 | Sicherheitsdialog beobachten (BN5 und BN6): Erscheint am Messrechner ein Outlook-Dialog (z. B. „Ein Programm versucht, E-Mail-Nachrichten in Ihrem Namen zu senden“) oder eine andere Abfrage? Wortlaut notieren. Falls ja: einmal **nicht** bestätigen und 40 s warten, dann Ausgabe notieren | Erwartung ohne Dialog: nichts. Bei Dialog ohne Bestätigung: nach der Frist (30 s) Zeile `zeitlimit (keine Antwort nach 30 s, Kanal gilt als hängend)`, Rückgabewert 1, das Skript endet **nicht** unbegrenzt. Läuft unbeaufsichtigt ein Durchgang, würde ein offener Dialog Nachrichten blockieren, nie die Messung; das ist ein **Befund** für den Nachtbetrieb (Maßnahme bespricht Jakob mit den Betreuern) | | |
| BN8 | Outlook beenden (Prozess `OUTLOOK.EXE` ist weg: `Get-Process OUTLOOK`), dann `& $PY $BN --konfig $KONF --an Jakob` | Beobachten: startet COM Outlook selbst (Mail geht heraus, Zeile `uebergeben`) oder `fehler` mit Text? Beides **notieren**; erwartet ist, dass nichts hängt und die Meldung keine Adresse enthält. Danach Outlook wieder starten | | |
| BN9 | Falls das „neue Outlook“ sich aktivieren lässt (nur ansehen, nichts dauerhaft ändern): `& $PY $BN --konfig $KONF --an Jakob` | Zeile `fehler (Outlook: …)` mit bereinigtem Text, Rückgabewert 1, keine Mail, keine Adresse in der Meldung. Danach klassisches Outlook wieder einstellen | | |

## C. Durchgang mit Nachrichten (Simulator, echtes Outlook)

Nur an **einen** Empfänger, damit es nicht viele Mails werden: erwartet sind drei Mails (zwei Messungen und
der Durchgang). Der Durchgang läuft im Simulator, die PSV wird nicht berührt.

| Nr | Befehl / Handlung | Erwartet | Ergebnis / Beobachtung | Jakob bestätigt |
|---|---|---|---|---|
| BN10 | `& $PY $BN --konfig $KONF --an Jakob --durchgang` danach `$LASTEXITCODE` | Ausgabe: Testnachricht `uebergeben`, dann „Durchgang (Simulator)“ und **drei** Zeilen `uebergeben`; Rückgabewert 0. Eingang (4 Mails: Test, „Messung fertig – Platte_Mitte“, „Messung fertig – Platte_Rand“, „Durchgang abgeschlossen“), jede mit Durchgangsname `simulator` und Uhrzeit; **kein** Pfad, kein Fehlertext, kein Messwert | | |
| BN11 | Protokolle prüfen (keine Adresse, nur Namen und SHA): Der Messdaten-Ordner ist temporär und wird nach dem Lauf gelöscht; deshalb den Lauf mit festem Ordner wiederholen: `& $PY $BN --konfig $KONF --an Jakob --durchgang --messdaten "$ARB\bn_test"`. Dann `$D = Get-ChildItem "$ARB\bn_test" -Directory \| Sort-Object LastWriteTime \| Select-Object -Last 1` und `Select-String -Path "$($D.FullName)\*" -Pattern "<Domain der eigenen Adresse, z. B. rwth-aachen.de>"` sowie `Select-String -Path "$($D.FullName)\durchgang.ereignisse.jsonl" -Pattern benachrichtigung` | Erster Befehl: **keine Treffer** (keine Adresse in Messprotokoll oder Ereignisprotokoll). Zweiter: Zeilen mit `"art": "benachrichtigung"` (Anlass, Messungsname, Durchgangsname) und `benachrichtigung_zustellung` (Status `uebergeben`, Empfängername, Kanal `outlook`); im Messprotokoll (`JJJJ-MM-TT_Messergebnis.protokoll.json`, Feld `konfiguration.benachrichtigung`): `kanaele ["outlook"]`, `empfaenger ["Jakob"]`, `adressbuch_sha256` = Wert aus BN2. Die Adressbuchdatei und `$KONF` enthalten die Adresse nur dort, wo sie hingehört (`$BUCH`), nicht in `$KONF` | | |
| BN12 | Oberfläche mit `--simulator --konfig $KONF` starten, den Knopf mit dem Briefsymbol drücken (Dialog „Benachrichtigung“), nur den eigenen Namen wählen, „Testnachricht senden“ | Dialog zeigt nur Namen, keine Adressen; Status „übergeben“; die Mail kommt an | | |

**Bekannte Einschränkungen (Nutzerentscheidung, nicht als Fehler werten):** `GERAET_UNKLAR` während einer
Probe-Anregung außerhalb eines Durchgangs löst keine Nachricht aus. Zustellergebnisse nach Durchgangsende
(`durchgang_fertig`, `durchgang_abgebrochen`, späte Messungsnachrichten) stehen nur im Sitzungsereignis und in
`s.zustellungen()`, nicht im Ereignisprotokoll (BN11 zeigt daher nur die früheren Zustellungen).

## Auswertung und Ergebnis

- Befunde mit Nummer, Meldung, Rückgabewert und Uhrzeit in das Protokoll (GT-812) eintragen, ohne Adressen. Bildschirmfotos
  nur ohne Adressen.
- **Gesamtbild für die Thesis:** Ob Outlook per COM aus einem Hintergrund-Thread Mails übergibt (BN5,
  BN6), ob Sicherheitsdialog oder geschlossenes Outlook den Versand verhindern (BN7, BN8), ob das „neue
  Outlook“ ausfällt (BN9) und ob Protokolle ohne Adressen auskommen (BN11).
- **Offen für den Nachtbetrieb:** Verhalten bei offenem Sicherheitsdialog, Mailgrenzen des Kontos
  (O10, W6/W7: Menge), Webex (W2). Jakob entscheidet je Punkt „bestanden / Befund“. Danach `/laborbuch`;
  erst dann gilt der Stand „am Gerät bestätigt“.
