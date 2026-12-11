# 2026-12-11 – A6-1 Benachrichtigung (R-025: Logik, Skript, Outlook-Kanal, Attrappe)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (A6); R-025 (Benachrichtigung), R-026 (Dateiname, offen in B3c); ADR-040; Pruefanleitung `in_progress/versuche/naechster-termin_messrechner/pruefanleitung_benachrichtigung.md` (BN1 bis BN11)
**Commit:** f4cff98 (A6-1: „Benachrichtigung nach R-025 (Logik, Skript, Outlook-Kanal, Attrappe)“; letzter Code-Stand, auf den sich dieser Eintrag bezieht)
**Beteiligt:** software-engineer (sonnet) für Umsetzung; reviewer (sonnet) für Review (FREIGABE MIT AUFLAGEN); Nutzer (Entscheidungen zu Probe-Ereignis, Adressauswahl und Versand am Gerät); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Nach R-025 eine Benachrichtigung auslösen, wenn in der Steuerung etwas Relevantes passiert: nach jeder Messung, bei einem Fehler, der auf eine Entscheidung wartet, bei einem übersprungenen oder abgebrochenen Fehler, am Pausenpunkt, bei Ende oder Abbruch eines Durchgangs und bei einem unklaren Gerätezustand im Durchgang.
- Zustellfehler dürfen die Messung nie anhalten.
- Adressen nur lokal auf dem Messrechner, im Protokoll nur Kanäle, Empfängernamen und Prüfsummen.
- Die Oberfläche (A6-2) und der Webex-Kanal (W2) sind nicht Teil dieses Pakets.

## Vorgehen
1. Umsetzung durch software-engineer (sonnet), Commit f4cff98. Neues Paket `software/src/ldv_automation/benachrichtigung/` (Stdlib-only) mit den Modulen `modell.py`, `kanal.py` (inkl. Mail-Attrappe), `benachrichtigung.py` (Versender), `adressbuch.py` und `outlook.py` (OutlookKanal über win32com mit Late Binding).
2. Ereignis `benachrichtigung` aus der Steuerung (`ablauf/steuerung.py`); die Sitzung leitet es an den Versender weiter. Ergänzt wurden u. a. `sitzung.py`, `skript.py`, `konfig.py`, `zusammenbau.py`, `__main__.py`.
3. Skript: `benachrichtige_an`, `benachrichtige_standard`, `benachrichtige_aus`, `sende_testnachricht`, `zustellungen` (Dokumentation in `software/docs/skript.md`, Beispiel `tools/beispiele/skript_benachrichtigung.py`).
4. Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN. Threading, Mutationsproben und Datenschutz ohne Befund. Die MINOR-Befunde zur Dokumentation wurden eingearbeitet.

## Ergebnis
- **Versand asynchron:** Je Kanal eine Warteschlange (100 Einträge) und ein Worker. Jede Zustellung hat eine Frist (Standard 30 s, Bereich 1 bis 300 s). Ein hängender Kanal führt dazu, dass Nachrichten verworfen werden (Status VERWORFEN), bis der Kanal wieder antwortet. Der Versand läuft nie im Geräte-Thread.
- **Auslöser:** Nach jeder Messung; Fehler, der auf eine Entscheidung wartet, übersprungen oder abgebrochen; Pausenpunkt; Durchgang fertig oder abgebrochen; Gerät unklar im Durchgang.
- **Trockenlauf:** sendet nichts.
- **Probe und Anregung:** lösen nichts aus. Nutzerentscheidung: auch GERAET_UNKLAR bei einer Probe außerhalb eines Durchgangs bleibt stumm. Das ist eine bekannte Einschränkung und in `software/docs/skript.md` dokumentiert.
- **Adressen:** nur in der lokalen Datei `benachrichtigung.json` auf dem Messrechner (Adressbuch mit Standardeinträgen Daniel und Florian). Das Repository enthält nur Platzhalter unter `example.invalid`. Auswahl von Empfängern nur aus dem Adressbuch (Nutzerentscheidung).
- **Protokoll:** nur Kanäle, Empfängernamen und SHA-256 (keine Adressen).
- **Konfiguration (Schema 1):** `email_kanal` mit Werten `aus`, `outlook` oder `attrappe` (Standard `aus`), `benachrichtigung_frist_s`, `benachrichtigung_datei`. Beispiel in `software/konfig/beispiel_benachrichtigung.json`.
- **Wortwahl:** „an Outlook übergeben“. Eine Übergabe an Outlook ist keine bestätigte Zustellung.
- **Zustellergebnisse:** stehen nach Durchgangsende nur im Sitzungsereignis bzw. über `s.zustellungen()`, nicht im Ereignisprotokoll.
- **Webex:** zurückgestellt (W2). Die Schnittstelle für einen zweiten Kanal ist belegt; die Attrappe heißt „webex“.
- **OutlookKanal:** am Gerät UNBESTAETIGT. Der Gerätetest C8 mit der Prüfanleitung BN1 bis BN11 steht aus.

## Verifikation
- Standardlauf: 4583 Tests bestanden, Coverage 95,54 %.
- GUI und Integration offscreen: 777 Tests bestanden.
- Der Kanal wurde in der Cloud nur gegen die Mail-Attrappe getestet. Ein Versand über Outlook wurde nicht ausgeführt.
- Am Gerät ist nichts bestätigt.

## Probleme und verworfene Ansätze
- Direkter Aufruf des Versenders aus der Steuerung: verworfen. Der Versand hätte im Geräte-Thread laufen müssen, und ein hängender Kanal hätte die Messung beeinflusst (ADR-040).
- Versand als Subprozess: verworfen wegen der COM-Initialisierung und der Latenz (ADR-040).
- Fallback zwischen den Kanälen: nicht nötig, da beide Kanäle immer parallel laufen (Gesamtplan A6).

## Offene Punkte
- **A6-2:** Oberfläche für die Benachrichtigung auf Basis des Konzepts des ui-designer. Pflichtpunkt: Flush der offenen Nachrichten beim Schließen der Oberfläche über `Sitzung.schliesse_benachrichtigung`.
- **C8:** Outlook-Versand vom Messrechner testen (BN1 bis BN11). Versand am Gerät nur mit Jakob.
- **W2 (Webex):** Klärung von Bot/Webhook, Empfänger und Geheimnis.
- **Annahme ohne Beleg:** Standardfrist von 30 s. Der Wert ist nicht durch Messung am Gerät belegt.
- **B3c (R-026):** Dateiname, eigenes Paket (siehe `TODO.md`).

## Thesis-Bezug
- Kapitel 4.2 (Ansteuerung und Warteschlange), vorläufig, laut `in_progress/kapitel-map.md`. Der Betreuertermin vom 09.11. (B3, Benachrichtigung) ist die fachliche Grundlage.
- Entscheidungsgrundlage: ADR-040.
