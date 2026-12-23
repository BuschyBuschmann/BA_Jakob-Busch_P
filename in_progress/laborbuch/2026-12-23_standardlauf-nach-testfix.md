# 2026-12-23 Standardlauf nach dem Testfix

**Art:** Verifikation (Orchestrator). **Stand:** nach Commit d572ef7 und Anhang-C-Arbeiten (nur Thesis-Dateien ungepusht).

## Ergebnis
- Befehl je Abschnitt: `uv run pytest -q -p no:cacheprovider -p pytest_cov --cov --cov-append --cov-fail-under=0 -m "not gui" <Verzeichnisse>`; Abschnitte wegen Container-Neustarts mehrfach wiederholt, unterbrochene Teile vollständig neu ausgeführt.
- Bestanden: Ablauf/Skript/Sitzung/Gerät/Integration 1272; übrige Bereiche 1861 (ein Test übersprungen: Ordnerrechte als root); Auswertung 578; Darstellung 982; `tests/gui` ohne Marker 551. Summe **5244 bestanden, 1 übersprungen** (5245 gesammelt, 900 mit GUI-Marker abgewählt).
- Abdeckung gesamt **93,29 %** (`coverage report --precision=2`).
- `ruff check .`, `ruff format --check .` (382 Dateien), `.venv/bin/mypy --strict .` (375 Dateien): ohne Befund.
- Die vier früher roten Darstellungstests bestehen (Testfix DAR-ROT-2).

## Grenzen
- Tests mit Oberflächen-Marker (rund 900) nicht ausgeführt (Gesamtlauf dieses Markers hängt in der Cloud-Umgebung).
- Kein Gerätetest; die Zahlen belegen nur die Software gegen Simulator, Fake und Referenzfälle.
