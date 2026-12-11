# 2026-12-11 – B3c Dateiname je Messung (R-026)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (B3c); R-026 (Dateiname); Nachverfolgung `in_progress/anforderungen/nachverfolgung.md`
**Commit:** a8954db (`feat(R-026): Dateiname je Messung (gewählt oder JJJJ-MM-TT_Messergebnis[_n]), Feld in Skript und GUI`; letzter Code-Stand, auf den sich dieser Eintrag bezieht)
**Beteiligt:** software-engineer (sonnet) für Umsetzung; reviewer (sonnet) für Review (FREIGABE MIT AUFLAGEN); ui-designer (sonnet) für Design-Abnahme (ABGENOMMEN MIT AUFLAGEN); Nutzer (Entscheidungen zur Namensregel und zur Schreibweise ohne Präfix `NN_`); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Jede Messung erhält einen frei wählbaren Dateinamen (R-026, Soll). Ohne Wahl gilt der Standardname `JJJJ-MM-TT_Messergebnis`.
- Bestehende Dateien werden nie überschrieben.
- Der Messungsname bleibt ein reiner Anzeigename.
- Ein Präfix `NN_` entfällt (Nutzerentscheidung).

## Vorgehen
1. Umsetzung durch software-engineer (sonnet), Commit a8954db. Regeln in `software/src/ldv_automation/domaene/dateiname.py` (neu). Angepasst wurden u. a. `ablauf/steuerung.py`, `protokoll/ablage.py`, `sitzung.py`, `skript.py`, `domaene/eintraege.py`, `persistenz/warteschlangendatei.py`, `gui/editor.py`, `gui/anzeige.py`, `gui/dialoge.py`, `gui/hauptfenster.py` und `software/docs/skript.md`.
2. Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN. Der MINOR-Befund wurde behoben.
3. Design-Abnahme durch ui-designer (sonnet): 1 MAJOR (Platzhalter des Eingabefelds) und 3 MINOR. Alle wurden behoben.

## Ergebnis
- **Dateiname je Messung:** gewählter Name oder Standard `JJJJ-MM-TT_Messergebnis` (Datum der Uhr beim Start). Bei Kollision Zähler `_2`, `_3`. Bei Wiederholung `_v<k>`. Der Zähler gilt je Durchgangsordner.
- **Vorprüfung:** Existiert der gewählte Name bereits, wird die Messung als Fehler in der Vorprüfung abgewiesen, bevor das Gerät angesprochen wird. Eine Datei wird nie überschrieben.
- **Namensregeln** (`domaene/dateiname.py`):
  - Pfadtrenner, `:` und andere Sonderzeichen werden abgewiesen. Erlaubt sind Buchstaben, Ziffern, Leerzeichen und `_ - . + ( ) ,`.
  - Höchstens 100 Zeichen.
  - Reservierte Windows-Namen werden abgewiesen, einschließlich `COM¹²³` und `LPT¹²³`.
  - Eine Endung `.svd` wird entfernt.
  - Der Name wird nach NFC normalisiert.
  - Die Regeln für Zeichensatz und Länge 100 hat der Engineer gewählt. Das ist eine Annahme, keine Nutzervorgabe.
- **Skript:** `messung(..., dateiname=None)`.
- **GUI:** Feld „Name / Datei“ im Editor, Platzhalter „Dateiname (optional)“.
- **Warteschlangendatei:** optionaler Schlüssel `dateiname`, schema_version 1.
- **Protokoll und Dateien:** `messprotokolle` und `messdateien` werden in Messreihenfolge (Startzeit) über `in_messreihenfolge` geliefert.

## Verifikation
- Standardlauf: 4638 Tests bestanden, Coverage 95,57 %.
- GUI und Integration offscreen: 779 Tests bestanden.
- Tests laufen in der Cloud-Umgebung (Simulator). Am Gerät ist nichts bestätigt.
- **Nicht geprüft:**
  - Verhalten auf NTFS.
  - MAX_PATH-Grenze unter Windows (nur dokumentiert, nicht getestet).
  - Rendering und Feldbreite bei 125 % Systemschrift am Bildschirm.

## Probleme und verworfene Ansätze
- Keine Angaben zu verworfenen Ansätzen vorliegend. Die Befunde aus Review und Design-Abnahme sind oben unter „Vorgehen“ aufgeführt.

## Offene Punkte
- **Sichtprüfung durch den Nutzer:** Feld „Name / Datei“ und Startdialog am Bildschirm, bei 125 % Systemschrift. Nicht durch Agenten geprüft.
- **Am Gerät:** Dateinamen-Verhalten bei einer echten Messung auf dem Messrechner ist nicht bestätigt.
- **Vorschlag für KONVENTIONEN.md (nicht übernommen, nur Vorschlag):** Dateinamensregel wie oben (Standardname, Kollisionszähler, keine Überschreibung, Längengrenze 100 Zeichen). Die Datei `KONVENTIONEN.md` wurde nicht angelegt oder geändert. Der Nutzer entscheidet, ob die Regel dauerhaft gelten soll.
- **Annahme ohne Beleg:** Zeichensatz und Längengrenze 100 sind Engineer-Entscheidungen. Der Nutzer hat sie nicht ausdrücklich bestätigt.

## Thesis-Bezug
- Kapitelzuordnung offen (noch nicht in `in_progress/kapitel-map.md` eingetragen).
- Entscheidungsgrundlage: Nutzerentscheidung zur Namensregel ohne Präfix `NN_`. Keine ADR angelegt.
