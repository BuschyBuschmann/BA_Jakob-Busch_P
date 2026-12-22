# 2026-12-22 Ursache der vier roten Darstellungstests

**Art:** Arbeitspaket (Analyse DAR-ROT-1, Umsetzung DAR-ROT-2).

## Befund
- Fehlschläge: `tests/darstellung/test_dar_layout.py::test_ansicht3_layout_kriterien[thesis-10/-19/-0/--1]`, `abs(linie.y1 - kasten_bb.y0)` = 2,762 px bei Soll ≤ 1,389 px.
- Ursache (belegt): Auf dem Entwicklungsrechner ist `MATPLOTLIBRC=/etc/matplotlib` gesetzt; die Datei enthält `text.hinting: no_hinting`. Nur diese Einstellung löst den Fehler aus (Gegenproben: leeres rc, nur Schrift, nur DPI jeweils grün). Der Test rief das Layout im Thesis-Zweig außerhalb des Stil-Kontexts `rc_context(stil.rc())` auf, den die Software beim Zeichnen sonst setzt (Achsenhöhe 152,34 px gegen 160,86 px).
- Einordnung: Umgebungseffekt/Testhygiene, kein Darstellungsfehler (mit Stil-Kontext innerhalb der Toleranz).
- Nicht belegt: Warum die Einstellung am 21.12. noch nicht griff (Hinweis auf `cpython-313`-pyc-Dateien; nur Vermutung).

## Behebung
Nur Testdatei: Layoutlauf unter `rc_context(stil.rc())`, Toleranz unverändert, neuer Regressionsfall `test_ansicht3_layout_unabhaengig_vom_rechner_rc` (`no_hinting` per `monkeypatch`). Kurzlauf `test_dar_layout.py`: 33 bestanden, mit und ohne `MATPLOTLIBRC`; ohne den Fix schlägt der neue Fall fehl.

## Offen
Voller Standardlauf nach dem Fix nicht wiederholt (TODO). `KONVENTIONEN.md` unverändert (Nutzerentscheidung 22.12.).
