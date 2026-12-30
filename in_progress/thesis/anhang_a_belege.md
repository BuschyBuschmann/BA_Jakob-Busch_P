# Belege zu Anhang A „Bedienungsanleitung“ (Paket FINAL-TH-3, 2026-12-29)

Pfade ohne Zusatz liegen unter `software/src/ldv_automation`, `software/` oder `in_progress/`.

| Aussage | Beleg |
|---|---|
| Installation ohne Internet | versuche/2026-11-02_prototyp/installation_messrechner.md Abschnitt 4; tools/wheelhouse/erzeuge_wheelhouse.py; pyproject.toml (Extra com) |
| Befehle und Optionen | Hilfe von python -m ldv_automation (gui, selbsttest, bericht, sperre), aufgerufen am 2026-12-29 |
| Betriebsarten, Freischaltung | gui/anzeige.py (BETRIEBSART_TOOLTIP, voraussetzung_zeilen), gui/dialoge.py |
| Beschriftungen und Tasten | gui/hauptfenster.py, gui/anzeige_aktionen.py, abbildungen/ui_*.png |
| Anregung, 10 V, Pflichtfeld | docs/skript.md Abschnitt 10; gui/anregungsleiste.py; ADR-059 |
| Skriptbeispiel Trockenlauf | am 2026-12-29 gegen den Simulator ausgeführt: vollstaendig {'fertig': 2} |
| Skriptbeispiel echte Messung | docs/skript.md Abschnitt 13; am Gerät nicht ausgeführt |
| Bericht | ADR-058; Befehl am 2026-12-29 an der Beispieldatei ausgeführt (Entwicklungsrechner) |
| Meldungen und Sperre | sperre.py, ablauf/scan_anlauf.py, ablauf/achsenabgleich.py, docs/skript.md Abschnitte 5 und 7 |

## FINAL-TH-6 (2026-12-30)

Amplitudengrenze im Startdialog: ADR-061, gui/dialoge.py; Zahleneingabe: gui/einstellungen_modell.py (_parse_zahl).

## FINAL-TH-7 (2026-12-30): Animation und Plausibilitätsprüfung in 0.4.0

Amplitudengrenze: gui/anregungsleiste.py grenze_aus_eingabe (auch gui/dialoge.py), Test test_gui_start_generator.py mit „1.234“.
