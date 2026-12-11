# ADR-040: Benachrichtigung: Ereignis aus der Steuerung, Worker je Kanal, Adressbuch nur lokal

**Datum:** 2026-12-11 · **Status:** angenommen (Nutzerentscheidung über den freigegebenen Plan A6 vom 2026-12-10/11)
**Bezug:** R-025 (Benachrichtigung), R-026 (Dateiname, offen in B3c), Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (A6), Laborbuch `2026-12-11_A6-1-benachrichtigung`, Commit f4cff98

## Kontext
R-025 verlangt, dass nach jeder Messung eine Nachricht versendet wird und dass Fehlerfälle (Fehler wartet auf Entscheidung, PSV reagiert nicht mehr) ebenfalls auslösen. Der E-Mail-Kanal läuft über das auf dem Messrechner angemeldete Outlook. Webex ist nur möglich, wenn W2 geklärt ist.

Randbedingungen:
- Zustellfehler dürfen die Messung nie anhalten.
- Der Versand über COM (Outlook) ist am Gerät nicht gegen die Steuerung isoliert; die COM-Initialisierung ist für den Geräte-Thread nicht vorgesehen und kann Latenz erzeugen.
- Adressen von Empfängern sind personenbezogen und sollen das Repository nicht verlassen.
- Beide Kanäle sollen immer parallel laufen. Ein Fallback zwischen den Kanälen ist nicht nötig (Gesamtplan A6).

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Direkter Aufruf des Versenders aus dem Geräte-Thread der Steuerung | Einfacher Ablauf, keine Warteschlange | Ein hängender Kanal oder eine langsame COM-Anfrage würde die Messung verzögern oder anhalten; widerspricht „Zustellfehler halten die Messung nie an“ |
| Versand in einem Subprozess je Nachricht | Isolation vom Messprozess | COM-Initialisierung je Aufruf, hohe Latenz (verworfen) |
| Fallback zwischen den Kanälen (Outlook, bei Fehler Webex) | – | Nicht nötig, da beide Kanäle immer parallel laufen (Gesamtplan A6); verworfen |
| Adressen im Repository oder im Messprotokoll | Keine lokale Datei nötig | Adressen wären im Repository bzw. in Messdaten lesbar; verworfen |
| **Gewählt:** Ereignis `benachrichtigung` aus der Steuerung, Sitzung leitet weiter; Worker je Kanal mit Warteschlange (100) und Frist (Standard 30 s, Bereich 1 bis 300 s); Adressen nur in lokaler `benachrichtigung.json` | Messung bleibt unberührt; ein hängender Kanal führt nur zu VERWORFEN; Adressen verlassen den Messrechner nicht | Mehr Code (Threads, Warteschlange, Frist); Zustellergebnisse erscheinen nur im Sitzungsereignis, nicht im Ereignisprotokoll |

## Entscheidung
1. Die Steuerung erzeugt das Ereignis `benachrichtigung`. Die Sitzung leitet es an den Versender weiter. Der Versender ruft die Steuerung nicht direkt auf.
2. Je Kanal gibt es eine Warteschlange (100 Einträge) und einen Worker. Jede Zustellung hat eine Frist (Standard 30 s, Bereich 1 bis 300 s, Wert unbelegt). Ein Versuch läuft in einem Versuchsthread, die Frist wird überwacht. Überschreitet ein Kanal die Frist, wird die Nachricht als VERWORFEN geführt, bis der Kanal wieder antwortet.
3. Der Versand läuft nie im Geräte-Thread. Zustellfehler halten die Messung nie an.
4. Kein Subprozess je Nachricht (verworfen wegen COM-Initialisierung und Latenz).
5. Adressen stehen nur in der lokalen Datei `benachrichtigung.json` auf dem Messrechner (Adressbuch). Das Repository enthält nur Platzhalter unter `example.invalid`. Das Protokoll enthält nur Kanäle, Empfängernamen und SHA-256.
6. Empfänger werden nur aus dem Adressbuch gewählt (Nutzerentscheidung).
7. Kein Fallback zwischen den Kanälen. Beide Kanäle laufen parallel, soweit konfiguriert.

## Begründung
- **Messung hat Vorrang:** R-025 und der Gesamtplan verlangen, dass Zustellfehler die Messung nie anhalten. Warteschlange und Frist im Worker sind die einfachste Form, das ohne Eingriff in den Geräte-Thread zu erreichen.
- **COM-Kosten:** Ein Subprozess je Nachricht würde die COM-Initialisierung und Latenz je Ereignis tragen (Grund der Verwerfung).
- **Datenschutz:** Adressen und Namen von Betreuern gehören nicht ins Repository. Das Protokoll soll Messungen nachvollziehbar machen, ohne Kontaktdaten zu enthalten.
- **Nachweis:** Review (reviewer, sonnet): FREIGABE MIT AUFLAGEN, ohne Befund zu Threading, Mutationsproben und Datenschutz. Tests: 4583 Standard, 777 GUI und Integration offscreen. Alle Ergebnisse nur mit der Mail-Attrappe und am Simulator.

## Konsequenzen
- **Software:** neues Paket `software/src/ldv_automation/benachrichtigung/`. Die Sitzung stellt `schliesse_benachrichtigung` bereit; der Flush beim Schließen der Oberfläche ist Pflicht für A6-2.
- **Gerät:** Der Outlook-Kanal (`OutlookKanal`, win32com, Late Binding) ist am Messrechner UNBESTAETIGT. Gerätetest C8 mit `pruefanleitung_benachrichtigung.md` (BN1 bis BN11) steht aus. Versand am Gerät nur mit Jakob.
- **Zustellergebnisse:** Sie erscheinen nach Durchgangsende nur im Sitzungsereignis bzw. über `s.zustellungen()`. Das Ereignisprotokoll enthält sie nicht. Das ist eine bekannte Einschränkung.
- **Probe und Anregung:** lösen keine Nachricht aus. Auch GERAET_UNKLAR bei einer Probe außerhalb eines Durchgangs bleibt stumm (Nutzerentscheidung, bekannte Einschränkung, dokumentiert in `software/docs/skript.md`).
- **Webex:** zurückgestellt (W2). Die Schnittstelle für einen zweiten Kanal ist belegt; die Attrappe heißt „webex“.
- **Thesis:** Kapitel 4.2 (vorläufig). Die Sprache für den Versand lautet „an Outlook übergeben“, nicht „zugestellt“.
