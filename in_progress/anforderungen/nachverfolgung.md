# Nachverfolgungsmatrix

Anforderung → Umsetzung → Test → Nachweis → Thesis-Kapitel. Wird nach jedem
abgeschlossenen Paket vom Orchestrator aktualisiert (CLAUDE.md, Abschnitt 12).
Stand: offen · in Arbeit · umgesetzt · getestet · am Gerät bestätigt · dokumentiert.

| ID | Umsetzung (Modul/Commit) | Test | Nachweis | Thesis-Kapitel | Stand |
|---|---|---|---|---|---|
| R-001 | `geraet/com/adapter.py` (U3) | `tests/geraet_com/*` (gegen COM-Fake) | Laborbuch 2026-10-26_u3, 2026-11-02_messrechner-erster-termin, 2026-11-02_k2d-psv-einblicke-code (Registrierungs-/Desktop-Hinweis); Prüfanleitung U3 | – | am Gerät bestätigt (T1 Nur lesen, T2 Trockenlauf mit Befund Bandbreite/„Bis“, 23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-002 | – | – | – | – | offen |
| R-003 | aufgeteilt in R-003a bis R-003c | – | – | – | – |
| R-003a | `geraet/com/adapter.py` `lies_abgleich`, `geraet/simulator.py`, `protokoll/messprotokoll.py` Feld `abgleich` (ADR-030) | `test_geraet_com_adapter.py`, `test_ablauf_abgleich_steuerung.py`, `test_protokoll_module.py` | Laborbuch 2026-11-13_abgleich-lesen-pruefen | 4.1/4.2 | am Gerät bestätigt (Abgleich gelesen, 23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-003b | `ablauf/abgleich.py`, `ablauf/steuerung.py`, `konfig.py` (ADR-030) | `test_ablauf_abgleich.py`, `test_ablauf_abgleich_steuerung.py`, `test_konfig.py` | Laborbuch 2026-11-13_abgleich-lesen-pruefen | 4.2 | am Gerät bestätigt (warnen/verweigern mit Testgrenze, 23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-003c | – | – | – | – | offen |
| R-010 | `ablauf/steuerung.py` (U2) | `test_u2_1_*` | Laborbuch 2026-10-26_u2 | – | Warteschlange/Pausenpunkt im Trockenlauf am Gerät bestätigt; Messen offen (23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-011 | `domaene/eintraege.py`, `domaene/parameter.py` (U1); Bandbreite nur als PSV-Stufe, Von/Bis mitgesetzt (`geraet/com/adapter.py`, `ablauf/steuerung.py`, `sitzung.py`, `gui/editor.py`, ADR-031) | `tests/domaene/test_domaene_parameter.py`, `test_domaene_eintraege.py`, `test_*_bandbreite.py` | Laborbuch 2026-10-26_u1, 2026-11-26_bandbreite-psv-stufen | – | umgesetzt; Bandbreite als PSV-Stufe mit Von/Bis am Gerät bestätigt (03.12.; Laborbuch 2026-12-03_messrechner-skript-bandbreite) |
| R-012 | `domaene/warteschlange.py` (U1) | `test_u1_1_*` | Laborbuch 2026-10-26_u1 | – | getestet (Domäne) |
| R-013 | `domaene/warteschlange.py` (U1) | `test_u1_2_*` | Laborbuch 2026-10-26_u1 | – | getestet (Domäne) |
| R-014 | `domaene/warteschlange.py` (U1) | `test_u1_2_*`, `test_u1_3_*` | Laborbuch 2026-10-26_u1 | – | getestet (Domäne) |
| R-015 | `domaene/warteschlange.py` (U1) | `test_u1_2_*` | Laborbuch 2026-10-26_u1 | – | getestet (Domäne) |
| R-016 | `domaene/warteschlange.py` (U1), `ablauf/steuerung.py` (U2) | `test_u2_2_*`, Mehr-Thread-Test U1 | Laborbuch 2026-10-26_u1, _u2 | – | getestet (Simulator) |
| R-017 | `ablauf/steuerung.py` (U2) | `test_u2_3_*` | Laborbuch 2026-10-26_u2 | – | getestet (Simulator) |
| R-018 | `ablauf/steuerung.py` (U2) | `test_u2_4_*` | Laborbuch 2026-10-26_u2 | – | getestet (Simulator) |
| R-019 | `ablauf/fehlerstrategie.py` (U2, vorläufig) | `test_u2_5_*`, `test_u2_6_*` | Laborbuch 2026-10-26_u2 | – | vorläufig umgesetzt (O1 offen) |
| R-020 | `protokoll/messprotokoll.py` (U2), Konfiguration und Build-Info (U5) | `test_u2_10_*`, `tests/test_konfig.py`, `test_build_info.py` | Laborbuch 2026-10-26_u2, 2026-10-27_u5, 2026-11-02_k2d-psv-einblicke-code (SignalDelay, Dateizeit im Export) | – | getestet (Simulator) |
| R-021 | `persistenz/warteschlangendatei.py` (U1) | `test_u1_4_*`, `test_u1_5_*` | Laborbuch 2026-10-26_u1 | – | getestet (ohne GUI) |
| R-022 | `software/tools/svd_analyse/svd_lesen.py` (W2, Prototyp) | `tests/tools/svd_analyse/*` (72 Plausibilitätsprüfungen an der Beispieldatei) | Laborbuch 2026-10-29_w2, 2026-11-02_messrechner-erster-termin; Golden File `golden_punkt1_label132.csv` | – | gegen PSV geprüft (Werte bitgleich), Frequenzachse korrigiert (K-ACHSE, bbb539a), Golden-File-Test |
| R-023 | `protokoll/messprotokoll.py` (`frequenzachse`, schema 2), `ablauf/steuerung.py` | `tests/protokoll/test_protokoll_module.py`, `tests/ablauf/test_ablauf_akzeptanz.py` | Laborbuch 2026-11-03_r023-r055 | – | getestet (Simulator), am Gerät offen |
| R-024 | – | – | – | – | offen |
| R-025 | – | – | – | – | offen |
| R-026 | – | – | – | – | offen |
| R-030 | `gui/` (U4) | `tests/gui/*` (gui-Marker), Handtest-Checkliste U4 | Laborbuch 2026-10-27_u4 | – | teilweise am Gerät bestätigt (Nur lesen, Trockenlauf, Freischaltung/Startdialog; 23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-031 | `sitzung.py` (U2), `gui/anzeige.py`, `gui/tabelle.py` (U4) | `test_u2_12_*`, UI-7/UI-8 | Laborbuch 2026-10-26_u2, 2026-10-27_u4 | – | getestet (Simulator) |
| R-032 | `gui/auswerten_reiter.py` u. a. (T3a/T3b), `auswertung/laden.py` (`Dateieinstellungen`), Mittelung im Leser | `test_aw_laden*.py`, `test_svd_lesen.py` | Laborbuch 2026-11-03_auswerten-t1 bis 2026-11-05_auswerten-t5 | – | getestet (Simulator/Datei, offscreen, T1–T5); Fenster nicht lesbar, Mittelung plausibel; am Messrechner offen (Prüfanleitung) |
| R-040 | – | – | – | – | gestrichen (N6, 2026-12-03) |
| R-050 | `auswertung/spektren.py`, `mittel.py` (W5-1) | RF-S, RF-B, Golden File (Punktmittel 35/35) | Laborbuch 2026-10-30_w5 | – | getestet (Datei; PSV-Anzeige offen) |
| R-051 | `auswertung/frf.py` (W5-1) | RF-H, RF-U, RF-G, Bandnorm H1 | Laborbuch 2026-10-30_w5 | – | getestet (Datei; PSV-Anzeige offen) |
| R-052 | `auswertung/schwingform.py` (W5-1); Thesis-Abbildungen `tools/auswertung/darstellung_beispiel.py` (ADR-027) | RF-3D, RF-W; `test_dar_beispielskript.py`, `test_dar_datei.py` | Laborbuch 2026-10-30_w5, 2026-11-06_abbildungsskript | – | getestet (Phasenbezug M1/M8 offen) |
| R-053 | `auswertung/spitzen.py`, `baender.py` (W5-1); Dämpfung zusätzlich per Modenfit `auswertung/modenfit.py` (W5-2) | RF-P, RF-M, RF-K, Golden File (Bänder 22/22); RF-F1–F9 | Laborbuch 2026-10-30_w5, 2026-10-30_w5-auswertung-stufe2, 2026-11-02_k-achse-frequenzachse | – | getestet (Datei, Achse korrigiert); PSV-Fit-Vergleich teilweise (M11) |
| R-054 | Plausibilität P-01–P-11 (W5-1); Vergleich von Messungen und Drift `auswertung/vergleich.py`, 3D-Bezug `auswertung/bezug3d.py` (W5-2) | RF-V1–V7, RF-G1–G5 | Laborbuch 2026-10-30_w5-auswertung-stufe2 | – | in Arbeit (Umfang am Entscheidungspunkt; B-5 nur synthetisch, zweite Messung Mo 02.11.) |
| R-055 | `auswertung/export.py` (Stufe 1), `auswertung/stufe2.py` (B-1), `daempfung` | `test_aw_export_werkzeuge.py`, `test_aw_stufe2.py` | Laborbuch 2026-11-03_r023-r055 | – | getestet (Datei) |
| R-056 | – | – | – | – | offen |
| R-057 | – | – | – | – | offen |
| R-058 | `gui/messungen.py`, `messungsleiste.py`, `serien.py`, `auswahl_diagramm.py`, `darstellung/serien_daten.py`, `diagramm.py` (ADR-028) | `test_gui_messungen.py`, `test_gui_ansicht_5.py`, `test_gui_ausw2_korrektur*.py`, `test_dar_diagramm.py`, `test_messungen_logik.py`, `test_serien_logik.py` | Laborbuch 2026-11-14_auswerten-etappe-b-vergleich | 4.4/4.5 | getestet (offscreen); UI-38 am Gerät offen |
| R-059 | `gui/serien.py`, `auswahl_diagramm.py`, `auswerten_reiter.py`, `darstellung/diagramm.py`, `bild.py` (ADR-028) | `test_gui_diagramm.py`, `test_serien_logik.py`, `test_gui_ansicht_5.py`, `test_dar_bild.py` | Laborbuch 2026-11-18_auswerten-etappe-c-diagramme | 4.4/4.5 | getestet (offscreen); UI-38 am Gerät offen |
| R-070 | – | – | – | – | offen |
| R-071 | `auswertung/animation.py`, `darstellung/animation_daten.py`, `animation3d.py`, `gui/animation_steuerung.py`, `gui/animationsflaeche.py`, `gui/animation_anzeige.py`, `gui/animation_tasten.py`, Ansicht 4, `gui/animation_tabelle.py`, Standbild speichern, `tools/auswertung/animation_messen.py` (ADR-029) | `test_aw_animation.py`, `test_dar_animation_*.py`, `test_animation_steuerung.py`, `test_gui_animationsflaeche.py`, `test_gui_animation.py`, `test_animation_anzeige.py` | Laborbuch 2026-11-12_animation-rechenkern, 2026-11-18_animation-daten-zeichnung, 2026-11-18_animation-flaeche-an6, 2026-11-19_animation-ansicht4-an7, 2026-11-19_animation-an8-an9, 2026-11-20_animation-label-zoom-tempo, 2026-11-21_haertung-matplotlibrc | 4.4 | M1–M7 gemessen; UI-38 nicht bestanden (23.11.; Laborbuch 2026-11-23_messrechner-com-trockenlauf) |
| R-072 | – | – | – | – | offen |
| R-073 | `darstellung/achsen.py`, `gui/achsen_zustand.py`, `gui/achsenleiste.py`, `plotflaeche.py` (ADR-028) | `test_dar_achsen*.py`, `test_dar_regression_achsen.py`, `test_gui_achsen.py`, `test_achsen_zustand.py` | Laborbuch 2026-11-11_auswerten-etappe-a-achsen | 4.4/4.5 | getestet (offscreen); UI-38 am Gerät offen |
| R-074 | – | – | – | – | offen |
| R-075 | – | – | – | – | offen |
| R-076 | – | – | – | – | offen |
| R-077 | – | – | – | – | offen |
| R-080 | `skript.py`, `sperre.py`, `zusammenbau.py`, `sitzung.py` (quelle/skript), Messprotokoll Schema 3 (ADR-032, ADR-033) | `tests/skript/*`, `test_sperre.py`, `sitzung/test_sitzung_sperre.py`, `protokoll/test_protokoll_schema3.py`, `gui/test_gui_sperre.py`, Gleichheitstest | Laborbuch 2026-12-02_sk2-skript-schnittstelle | 3.5, 4.2 | am Gerät bestätigt: Trockenlauf und Nur lesen aus dem Skript, Betriebssperre (03.12.; Laborbuch 2026-12-03_messrechner-skript-bandbreite); Messen aus dem Skript gesperrt (R-081) |
| R-081 | Andockstelle `skript._pruefe_messen_erlaubt` (gesperrt) | `MessenGesperrt`-Tests | SK-3 Sicherheitskonzept (Analyse 2026-12-01) | – | offen (Entscheidung nach F1–F12) |
| R-090 | M0 `tools/erkundung/psv_einstellungen_erkunden.py` (nur lesend, aa728c7); M1 `domaene/einstellungen.py` (78 Einträge, 9 Reiter, aa728c7); M2 `geraet/com/einstellungen_zugriff.py`, `richtlinie.py` (S11–S17), Whitelist ohne Generator (905cbd3); M3 `geraet/simulator.py` erweitert (905cbd3); M4 `ablauf/einstellungen.py` (neu), `ablauf/steuerung.py`, `skript.py`, `sitzung.py`, Protokollfeld `einstellungen` (6df53ff). Offen: M5–M7 (Plan PL-090, `in_progress/planung/2026-12-03_PL-090_plan-messeinstellungen.md`) | `tests/domaene/test_domaene_einstellungen.py`, `tests/erkundung/test_psv_einstellungen_erkunden.py`, `tests/geraet_com/test_geraet_com_einstellungen.py`, `tests/geraet/test_geraet_vertrag.py`, `tests/geraet/test_geraet_simulator_einstellungen.py` (nur gegen COM-Fake und Simulator); `tests/ablauf/test_ablauf_einstellungen.py`, `tests/skript/test_skript_einstellungen.py`, `tests/protokoll/test_protokoll_einstellungen.py` (M4) | Laborbuch 2026-12-04_R090-M0-M3-umsetzung; Laborbuch 2026-12-08_R090-M4-umsetzung; Analyse O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`); Brief UI-K1; ADR-034 | – | in Arbeit (M0–M4 umgesetzt, Simulator; Oberfläche M6 offen; am Gerät nichts bestätigt) |
| R-091 | – (Plan PL-090, Paket M5; ADR-036); Grundlage M4 (6df53ff) vorhanden, M5 offen | – (laut Plan: Trockenlauf ohne .set, Protokoll-Schema-Test) | ADR-036; Laborbuch 2026-12-04_R090-analyse-konzept-plan | – | offen (Plan freigegeben; Umsetzung ausstehend) |
| R-092 | – (Plan PL-090, Pakete M8–M10; ADR-035) | – (laut Plan: Simulator-Tests inkl. Fehlerpfade) | ADR-035; Laborbuch 2026-12-04_R090-analyse-konzept-plan | – | offen (Plan freigegeben; Amplitudengrenzen O16 offen) |
| R-060 | `pyproject.toml` (`requires-python >=3.11,<3.12`) | gesamte Testsuite unter Python 3.11 | Laborbuch 2026-10-27_u4 | – | umgesetzt |
| R-061 | `geraet/simulator.py` (U2), COM-Fake (U3) | gesamte Testsuite | Laborbuch 2026-10-26_u2, _u3 | – | umgesetzt |
| R-062 | Standard-Prüfung aus KONVENTIONEN | ruff, mypy --strict, pytest ≥ 90 % (97,95 %) | Laborbuch 2026-10-27_u5 | – | umgesetzt |
