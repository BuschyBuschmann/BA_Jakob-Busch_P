# 2026-12-11 – A6-2 Benachrichtigung in der Oberfläche (R-025: GUI)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (A6); R-025 (Benachrichtigung), Design-Brief `in_progress/planung/2026-12-11_A6-2_design-brief-benachrichtigung.md` (UI-1 bis UI-19, vom Nutzer freigegeben); Vorgänger A6-1 (Laborbuch `2026-12-11_A6-1-benachrichtigung`, ADR-040)
**Commit:** f4cff98 (A6-1, Code-Stand vor A6-2). Ergebnis dieses Pakets: e988006 („feat(A6-2): Benachrichtigung in der GUI …“)
**Beteiligt:** software-engineer (sonnet) für Umsetzung; ui-designer (sonnet) für Design-Brief und Design-Abnahme; reviewer (sonnet) für Code-Review; Nutzer (Entscheidungen, siehe unten); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Benachrichtigung in der Oberfläche bedienbar machen: Statuszeilen-Chip, Dialog zur Empfängerwahl, Zeile im Startdialog „Durchgang starten“, Hinweis bei Zustellfehlern.
- Beim Schließen der Oberfläche offene Nachrichten abschließen (Flush über `Sitzung.schliesse_benachrichtigung()`).
- Nutzerentscheidungen: Standardempfänger dauerhaft speichern; Testnachricht an alle gewählten Empfänger; bei geänderter Adressbuch-Datei nicht schreiben; Programm startet auch ohne gültiges Adressbuch.

## Vorgehen
1. Design-Brief durch ui-designer (sonnet), vom Nutzer freigegeben (UI-1 bis UI-19).
2. Umsetzung durch software-engineer (sonnet), Commit e988006:
   - Chip `btn_benachrichtigung` in der Statuszeile (`gui/anzeige.py`, `gui/stil.py`, `gui/tokens.py`), Symbol und Wort, Volltext als Tooltip. Nicht modaler Dialog `gui/benachrichtigung_dialog.py`.
   - Dialog: Empfängerwahl aus dem lokalen Adressbuch als Kontrollkästchen (nur Namen, keine Adressen), Kanalstatus, Testnachricht an alle gewählten Empfänger, Liste „Letzte Zustellungen“ mit höchstens 20 Einträgen.
   - Zeile „Benachrichtigung: …“ im Startdialog „Durchgang starten“.
   - Hinweisband Fall 11 (Zustellfehler, Stil `warn`, ohne Alarm) bzw. 11b (Standard nicht gespeichert). Rangfolge: hinter 6a, 6b, 10, 7 und 7b.
   - `gui/hauptfenster.py`: `closeEvent` ruft `_schliesse_benachrichtigung()` genau einmal auf, nach dem Abbruchdialog und vor dem Beenden der Ausführer.
   - Backend `benachrichtigung/adressbuch.py`, Funktion `speichere_standard`: ersetzt nur den Wert `standard`, atomar, mit SHA-256-Prüfung (bei geänderter Datei wird nicht geschrieben), Symlink bleibt erhalten, Adressen bleiben unverändert, Fehlertexte enthalten keine Adressen.
   - `__main__.py`: Das Programm startet jetzt auch ohne gültiges Adressbuch. Der Chip zeigt „nicht eingerichtet“. Bisher brach das Programm mit Code 2 ab. Dies ist eine bewusste Verhaltensänderung. Der Skript-Pfad wirft weiterhin laut `AdressbuchFehler`.
3. Code-Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN. Die MINOR-Befunde wurden behoben.
4. Design-Abnahme durch ui-designer (sonnet): ABGENOMMEN MIT AUFLAGEN. Die MINOR-Befunde wurden behoben.
5. Kein Re-Review, da nur MINOR-Befunde vorlagen (laut Orchestrator-Auftrag).

## Ergebnis
- Dateien: `software/src/ldv_automation/` (`benachrichtigung/adressbuch.py`, `benachrichtigung/benachrichtiger.py`, `benachrichtigung/__init__.py`, `gui/anzeige.py`, `gui/benachrichtigung_dialog.py` (neu), `gui/dialoge.py`, `gui/fassade.py`, `gui/hauptfenster.py`, `gui/stil.py`, `gui/tokens.py`, `sitzung.py`, `__main__.py`); Tests unter `software/tests/` (`gui/test_gui_benachrichtigung.py`, `gui/test_benachrichtigung_anzeige.py`, `test_benachrichtigung_standard_speichern.py`, `test_sitzung_benachrichtigung_standard.py`, `test_konfig.py`); `software/docs/skript.md`. Diffstat laut Commit: 20 Dateien, 3228 Zeilen eingefügt, 24 entfernt.
- Standardentscheidung: „Als Standard speichern“ schreibt nur die Namen; ohne diesen Knopf bleibt die Datei `benachrichtigung.json` byte-gleich (Auswahl gilt nur für die Sitzung).
- Umgesetzte Akzeptanzkriterien UI-1 bis UI-19 laut Umsetzungsbericht; Abgleich mit dem Brief durch Design-Abnahme.

## Verifikation
- Standardlauf (laut Umsetzungsbericht): 4682 Tests bestanden, 1 übersprungen (Ordnerrechte als root).
- GUI und Integration offscreen (laut Umsetzungsbericht): 816 Tests bestanden.
- Vorbestehend rot in der Cloud-Umgebung: 6 Subprozesstests `test_importrichtung.py` mit `python -I`. Im regulären Lauf grün (laut Umsetzungsbericht).
- Code-Review FREIGABE MIT AUFLAGEN, Design-Abnahme ABGENOMMEN MIT AUFLAGEN; alle MINOR behoben.
- Nur Simulator bzw. Mail-Attrappe. Am Gerät ist nichts bestätigt.

## Nicht geprüft
- Echter Outlook-Kanal aus der Oberfläche (C8, BN1 bis BN11).
- Darstellung der Symbole ✉ und ⏳ am Messrechner.
- Hardwaretest BN1 bis BN11 (Nutzer).
- 125 % Systemschrift: nur per Test, nicht per Auge geprüft (Sichtprüfung durch den Nutzer).
- Die Wartezeit beim Schließen ist höchstens `frist_s` (Standard 30 s); die Worker-Taktung kann ca. 0,2 s darüber liegen (`benachrichtiger.py`, Zeile 485). Nicht am Gerät gemessen.

## Probleme und verworfene Ansätze
- Keine im Umsetzungsbericht genannt.

## Vorschläge für KONVENTIONEN.md (nicht übernommen, nur zur Entscheidung durch den Nutzer)
- „GUI-Tests mit Zustandsmengen müssen neue bedienbare Statuszeilen-Elemente aufführen.“
- „GUI importiert nur `sitzung`.“

## Offene Punkte
- **Sichtprüfung Nutzer:** Chip, Dialog und Symbole ✉ ⏳ am Messrechner; 125 % Systemschrift.
- **C8:** Outlook-Versand vom Messrechner über Dialog und Skript (BN1 bis BN11). Versand am Gerät nur mit Jakob.
- **W2 (Webex):** Klärung von Bot/Webhook, Empfänger und Geheimnis.
- **Verhaltensänderung zur Entscheidung:** Start ohne gültiges Adressbuch (bisher Abbruch mit Code 2).

## Thesis-Bezug
- Kapitel 4.2 (Ansteuerung und Warteschlange) bzw. Kapitel zur Oberfläche, vorläufig, laut `in_progress/kapitel-map.md`. Grundlage: Betreuertermin vom 09.11. (B3, Benachrichtigung).
- Entscheidungsgrundlage: ADR-040 und Design-Brief A6-2.
