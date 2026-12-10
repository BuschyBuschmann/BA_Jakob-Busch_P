# 2026-12-10 – A7 Kleine Befunde 3a (Abgleich-Meldungen, Versionszähler, Nachweis-.set, 2D-Härtung, Status-Regel)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan A7 (`in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md`); R-003b, R-020, R-090 (Nachweis-.set); ADR-039; Befunde aus Laborbuch `2026-11-23_messrechner-com-trockenlauf`, Abschnitt 3a
**Commit:** ce203a5 (A7, letzter Code-Stand, auf den sich dieser Eintrag bezieht; Vorgänger bdf687d ist Dokumentation zu A3)
**Beteiligt:** software-engineer (sonnet) für Umsetzung; reviewer (sonnet) für Review (FREIGABE MIT AUFLAGEN); Nutzer (Entscheidungen zu Versionszähler, Abgleich-Warnung und Nachweis-.set); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Die kleinen Befunde aus dem Messrechner-Termin 23.11. umsetzen, soweit sie ohne Gerät prüfbar sind.
- Nicht Teil von A7: Animation (Ruckeln, Überlappungen, Meldung „langsam“) und Plausibilitätsprüfung (6,3 s am Messrechner). Beide bleiben offen.

## Vorgehen
1. Umsetzung durch software-engineer (sonnet), Commit ce203a5: 22 Dateien, +423/−26 Zeilen.
2. Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN. Die Auflage (MINOR: Fall 10 bei Status PAUSIERT, zugehörige Tests) wurde behoben.
3. Nutzerentscheidungen:
   - **Versionszähler:** Die Anzeige lautet „Wiederholung“ statt „Versuch n“. Verhalten und Dateinamen bleiben unverändert (nie überschreiben).
   - **Abgleich-Warnung:** Warnung zusätzlich im Hinweisband (`Zustandsbild.abgleich_warnung`, auch im Zustand PAUSIERT).
   - **Nachweis-.set:** Neuer Konfigschlüssel `einstellungen_sichern`, Standard `true` (ADR-039).

## Ergebnis
- **Abgleich-Meldungen (R-003b):** Dezimalkomma in Meldungstexten; „nicht bestanden“ und „nicht prüfbar“ statt `nicht_bestanden`/`nicht_pruefbar` (`ablauf/abgleich.py`, `ablauf/steuerung.py`, `gui/anzeige.py`). Die Warnung steht zusätzlich im Hinweisband.
- **Versionszähler:** Der Befund „zählt Fehlversuche mit“ war ein Entwurfsstand aus Paket P2 und kein Fehler. Das Verhalten bleibt; geändert ist nur die Anzeige „Wiederholung“ (`domaene/eintraege.py`).
- **Nachweis-.set:** Ursache: Der Schlüssel `einstellungen_sichern` stand in der Ablaufkonfiguration auf `False`, und es gab keinen Weg, ihn zu setzen (`konfig.py` kannte ihn nicht, die Oberfläche hatte keinen Schalter). Neu: Konfigschlüssel mit Standard `true` in `konfig.py`; `Settings.Save` läuft je Messung nach der Abgleichprüfung, auch im Trockenlauf. Pfad `<nn>_<name>[_v<k>].einstellungen.set`. Am Gerät unbestätigt.
- **2D-Härtung (matplotlibrc):** Die 2D-Ansichten sind gegen fremde matplotlibrc gehärtet (`darstellung/stil.py`: `STANDARD_RC_SCHLUESSEL_2D`; Export im Kontext `stil.rc()`, `darstellung/bild.py`).
- **Status-Regel:** „bestätigt …“ gilt projektweit fail-closed über `ist_status_bestaetigt` (`auswertung/annahmen.py`; Anwendung u. a. in `auswertung/plausibilitaet.py`, `darstellung/animation3d.py`).
- Zusätzlich: Konfigurationstests (`tests/test_konfig.py`), Abgleichtests, Status-Regel-Tests (`tests/auswertung/test_aw_status_regel.py`), 2D-Härtungstests (`tests/darstellung/test_dar_2d_rc_haertung.py`), Dokumentation `software/docs/skript.md` (+13 Zeilen).

## Verifikation
- Standardlauf (Orchestrator): 4410 Tests bestanden, Coverage 95,45 %.
- GUI und Integration offscreen (Orchestrator): 770 Tests bestanden.
- Reviewer-Umgebung: PySide6 fehlte; mypy und Qt-Tests konnten dort nicht laufen. Dort rot: zwei Tests in `test_aw_stufe2` (Beispieldatei) und ein Importtest. Im Vollauf des Orchestrators grün. Die Ursache der Abweichung in der Reviewer-Umgebung ist nicht untersucht.
- Am Gerät ist nichts bestätigt. Insbesondere `Settings.Save` (Nachweis-.set) und die Anzeige der Abgleich-Warnung sind nur gegen Simulator und Tests geprüft.

## Probleme und verworfene Ansätze
- Der Versionszähler-Befund wurde nicht als Fehler behandelt. Das Verhalten entspricht dem Entwurf aus P2; nur die Anzeige wurde nach Nutzerentscheidung geändert.
- Die Nachweis-.set war nicht wegen eines Fehlers im Schreibcode ausgeblieben, sondern wegen des fehlenden Schalters (Standard `False`, kein Konfigurationsweg).

## Offene Punkte
- Animation: flüssiger (M7 ruckelt leicht); Überlappung von Punktnummern, x-Ticks und y-Beschriftung; Meldung „langsam“ bei 20 Bildern/s fehlt. Nicht Teil von A7.
- Plausibilitätsprüfung dauert am Messrechner 6,3 s: Ursache prüfen. Nicht Teil von A7.
- Am Messrechner zu prüfen: `Settings.Save` per COM (PL-090b Prüfpunkt 3.1), Dauer von `Settings.Save` (3.5), Anzeige der Abgleich-Warnung und der Wiederholung.
- Die Standardwerte unterscheiden sich (Ablaufkonfiguration `False`, Messrechner-Konfiguration `true`). Angleichung offen (ADR-039).
- Die Matrix-Zeile R-090 enthält die Nachweis-.set noch nicht; Entscheidung des Orchestrators.
- Der Abschnitt 3 der TODO-Liste (Auswerten-Erweiterung) nennt die 2D-Härtung und Status-Regel noch als offen; Abschnitt 3a ist aktualisiert.

## Thesis-Bezug
- Kapitel 4.2 (Abgleich-Warnung, vorläufig) und Kapitel 4.4/4.5 (2D-Ansichten, Status-Regel, Anzeige; vorläufig) laut `in_progress/kapitel-map.md`. Die Zuordnung wurde in diesem Paket nicht geändert.
- ADR-039 für die Nachweis-.set.
