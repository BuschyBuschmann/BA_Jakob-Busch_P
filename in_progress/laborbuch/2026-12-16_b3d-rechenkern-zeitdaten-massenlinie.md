# 2026-12-16 – B3d Rechenkern Zeitdaten-Spektren und Massenlinie (R-056, R-057)

**Art:** Arbeitspaket
**Paket/Bezug:** B3d · R-056 (Spektren und H1 aus Zeitdaten), R-057 (Masse aus der Massenlinie); Fachgrundlage FG-07 `in_progress/fachgrundlagen/FG-07_zeitdaten-spektren-und-massenlinie.md`
**Commit:** f97e147 (Umsetzung B3d inkl. Korrekturpaket K-B3d)
**Beteiligt:** strukturdynamik-experte (sonnet) für FG-07 und Fachabnahme; software-engineer (sonnet) für Umsetzung und Korrekturpaket K-B3d; reviewer (sonnet) für das Review; Subagent Dokumentation (haiku 5.5) für diesen Eintrag und die Pflegeartefakte

## Ziel
Rechenkern für R-056 und R-057 umsetzen, ohne Zeitdaten-Leser: reine Funktionen auf Arrays. Grundlage ist die vom Nutzer am 2026-12-16 freigegebene Fachgrundlage FG-07.

## Vorgehen
1. Fachgrundlage FG-07 durch den strukturdynamik-experte (sonnet) erstellt, Sollwerte nachgerechnet, vom Nutzer freigegeben. Die Nutzerentscheidungen dazu: Abweichungen zu PSV und Waage nur ausgeben (keine Schwelle, O8 geschlossen); Massenband als Pflichtangabe (Vorschlag 1,25 bis 5 Hz); Flachheit und Phase nur ausgeben; gewogene Masse m_w als eine Zahl in kg.
2. Umsetzung durch den software-engineer (sonnet): `software/src/ldv_automation/auswertung/zeitdaten_spektren.py` (Spektralschätzer AP, CP, H1, H2, γ², gleichgewichtete Mittelung, Überlappung 0, Fenster Rechteck oder Hann; PSV-Vergleich nur als Zahlen, ohne Bestanden-Feld) und `massenlinie.py` (m = 1/Mittel|H1| im Band mit γ² ≥ 0,9; Phase relativ zur Mittelphase; Flachheit; H2-Klammer; ε_m nur für Rechteck mit Blockzahl; Δm und δ nur mit m_w). Tests in `software/tests/auswertung/test_aw_zeitdaten_massenlinie.py`.
3. Review durch den reviewer (sonnet): FREIGABE MIT AUFLAGEN, vier MINOR und Kleinkram.
4. Fachabnahme durch den strukturdynamik-experte (sonnet) gegen FG-07: keine BLOCKER oder MAJOR.
5. Korrekturpaket K-B3d durch den software-engineer (sonnet), vom Nutzer entschieden und umgesetzt: γ²-Prüfung auf [0, 1]; relative Phasenspanne bei Polarität nahe ±π; Benennung `index_max` und `linie_k_max` (0-basiert, dokumentiert); RM2 und RM3 über `schaetze_masse` getestet; `n_linien_band` und `n_ausgeschlossen` ausgewiesen; unbekannter Fensterstring wird abgelehnt; Hinweis, wenn Blockzahl ohne Fenster angegeben ist; Doppel-Backslashes in Docstrings korrigiert; FG-07 Abschnitt 3.5 präzisiert (AP_b = 0 und CP = 0 getrennt behandelt, entspricht dem umgesetzten Verhalten).
6. Dokumentation durch Subagent Dokumentation (haiku 5.5): dieser Eintrag, KI-Register, Nachverfolgungsmatrix, TODO, Gesamtplan, Kapitel-Zuordnung.

## Ergebnis
- Umgesetzt: Rechenkern für R-056 und R-057 in `software/src/ldv_automation/auswertung/zeitdaten_spektren.py` und `massenlinie.py`, Commit f97e147 (1019 Zeilen neu, im Commit).
- Tests: 19 Testfunktionen (`def test_`) in `software/tests/auswertung/test_aw_zeitdaten_massenlinie.py`, laut Auftrag 33 Testfälle (Parametrisierung).
- Massenlinie am Golden File: 5,46 kg. Laut FG-07 nur als Plausibilitätswert, kein Abnahmewert.
- Abweichungen zu PSV und Waage werden nur ausgegeben, es gibt keine Schwelle. Massenband ist Pflichtangabe.
- Nicht umgesetzt: Leser für Zeitdaten aus `.svd`, Anbindung an Sitzung, Skript und GUI, PSV-Gegenprobe, Eingabe von m_w in der GUI (R-057), Prüfung am Gerät und Waage (E1).

## Verifikation
- Standardlauf laut Auftrag des Orchestrators: 4878 bestanden, 1 übersprungen. Keine GUI-Änderung, daher kein GUI-Lauf. Dieser Eintrag hat den Lauf nicht erneut ausgeführt.
- Review (reviewer, sonnet): FREIGABE MIT AUFLAGEN. Die Auflagen wurden mit K-B3d umgesetzt.
- Fachabnahme (strukturdynamik-experte, sonnet) gegen FG-07: keine BLOCKER und keine MAJOR.
- Keine Prüfung mit echten Messdaten. Die Beispieldatei `Input/20261012_ref_Mitte.svd` enthält laut FG-07 3.6 keine Zeitdaten.

## Probleme und verworfene Ansätze
- Die Beispieldatei enthält keine Zeitdaten. Ein Leser ist deshalb nicht entwerfbar. Der Nutzer weiß nicht, ob eine Zeitdaten-`.svd` existiert oder erzeugt werden kann. Vorgehen: Frage an Daniel und Florian, Recherche R2.
- Waage-Unsicherheit u_w wurde bewusst weggelassen; freigegeben ist nur m_w.

## Offene Punkte
- Klären, ob eine Zeitdaten-`.svd` existiert oder erzeugt werden kann (Frage an Daniel und Florian).
- Leser für Zeitdaten erst nach dieser Klärung und nach Recherche R2.
- PSV-Gegenprobe; Signal Enhancement „Fast“ bei SaveTimeDataForScan, SWA 7-24, 7-25, 8-15 (fehlt Zeitdaten-Datei).
- Eingabe der gewogenen Masse in der GUI (R-057).
- Gerät und Waage (E1).
- ADR-Kandidaten, nur im Laborbuch genannt, noch nicht angelegt:
  - L = 0 als NaN mit Hinweis statt als Fehler.
  - PSV-Vergleich nur als Zahlen.

## Thesis-Bezug
Kapitel 4.4 (Auswertung und Darstellung): Spektralschätzer und Massenlinie. Zuordnung vorgeschlagen in `in_progress/kapitel-map.md`, noch nicht vom Nutzer bestätigt.
