# Kapitel-Zuordnung

Ordnet Laborbuch-Einträge, Entscheidungen (ADR), Versuche und Fachgrundlagen den
Kapiteln der Thesis zu. Die Gliederung wird mit `/ba-planung` festgelegt und an die
Institutsvorlage angepasst.

Gliederung: `in_progress/planung/gliederung.md` (Entwurf, vom Nutzer am 2026-11-05 freigegeben, Abstimmung mit dem Betreuer offen, Fragen G1–G4).

| Kapitel | Quellen im Repo | Stand |
|---|---|---|
| 1 Einleitung | Exposé 2; Erwartungsmanagement 2 | Material vorhanden |
| 2 Stand der Technik | I1, I2, I5; `literatur.bib` | Recherche zu 2.1 und 2.3 offen |
| 3.1 Messprinzip 3D-LDV (Platz offen, G2) | I2 2.1, 7.1 | Material teilweise |
| 3.2 Signalverarbeitung | FG-02 2–3; I2 3 | Material vorhanden |
| 3.3 Betriebsschwingformen und Dämpfungsschätzung | FG-02 8; FG-03; ADR-025 | Material vorhanden |
| 3.4 Anforderungen | Lastenheft; Nachverfolgung; Laborbuch 2026-11-09_betreuertermin-daniel (Vorgaben B1–B10); Laborbuch 2026-11-23_betreuertermin-daniel-florian (N1, N1a, N2 → R-080, R-081, R-074); Laborbuch 2026-12-04_antworten-daniel-florian (Anregungspegel, Vorher/Nachher, Lagerung) | Material vorhanden |
| 3.5 Softwarekonzept | ADR-001 ff., ADR-021, ADR-022, ADR-024; Laborbuch 2026-11-23_betreuertermin-daniel-florian (Skript-Steuerung R-080/R-081) | Material vorhanden; Konzept Skript-Steuerung offen |
| 4.1 Analyse der COM-Schnittstelle | Laborbuch 2026-11-02_messrechner-erster-termin; Erkundungsberichte; Faktenliste 02.11. (Baustein „Bewertung der PSV-Schnittstelle“); Laborbuch 2026-11-23_messrechner-com-trockenlauf; Erkundung BEOWOLF 2026-11-23 | Material vorhanden |
| 4.2 Ansteuerung und Warteschlange | Lastenheft R-001, R-010–R-024; Prüfanleitung U3; `in_progress/versuche/2026-11-02_prototyp/`; Betreuertermin 09.11. (B1 Alignment, B3 Benachrichtigung); Laborbuch 2026-12-11_A6-1-benachrichtigung (R-025, ADR-040; Oberfläche und C8 offen); Laborbuch 2026-11-23_messrechner-com-trockenlauf; `in_progress/versuche/2026-11-23_messrechner/`; Skript-Steuerung R-080/R-081 (Laborbuch 2026-11-23_betreuertermin-daniel-florian); Laborbuch 2026-12-04_R090-M0-M3-umsetzung (R-090 M0–M3), 2026-12-08_R090-M4-umsetzung (M4), 2026-12-09_R090-M5-M6-umsetzung (M5 = R-091), ADR-034, ADR-035, ADR-036, Analyse O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`), PL-090b | Nur lesen und Trockenlauf am Gerät bestätigt (23.11.); echte Messung offen; R-090 M0–M6 und R-091 nur gegen COM-Fake und Simulator bzw. Attrappen, Zurücklesen/.set wartet auf M4b, am Gerät nichts bestätigt |
| 4.2 Abgleich der Frequenzachse nach dem Scan (R-024) | ADR-049 (Importerlaubnis Achsenleser, Schichtregel), ADR-050 (Soll und Toleranz); Laborbuch 2026-12-17_a8-r024-achsenabgleich; `software/docs/achsenabgleich.md`; Zuordnung vorgeschlagen (ADR-049 zusätzlich zu 3.5) | Umgesetzt (8497183), nur Simulator; am Gerät offen (Prüfanleitung Schritte 0 bis 5) |
| 4.3 Datenübernahme | ADR-020, ADR-023; Laborbuch 2026-11-03_r023-r055; FG-V1 und Prüfdateien R/A/B (Versuch 2026-11-09) | Material vorhanden; Fenster/Mittelung offen |
| 4.4 Auswertung und Darstellung | FG-02, FG-03, FG-05, FG-06, FG-07 (Spektralschätzer, Massenlinie, R-056/R-057, Zuordnung vorgeschlagen; Laborbuch 2026-12-16_b3d-rechenkern-zeitdaten-massenlinie); ADR-021, ADR-024, ADR-025, ADR-027; Laborbuch 2026-11-04/05_auswerten-*, 2026-11-06_abbildungsskript; Betreuertermin 09.11. (B4–B9); Laborbuch 2026-12-04_antworten-daniel-florian (Vergleich von Konfigurationen, O17); Laborbuch 2026-12-16_b2-lokales-ks-kern (R-070, FG-06); Rohfassung `in_progress/thesis/04_4_auswertung_darstellung.tex` (nicht committet, Re-Gutachten FREIGABE MIT AUFLAGEN) | Material vorhanden; lokales KS (R-070): Kern und GUI G1 umgesetzt (c7adfd0), am Gerät nicht bestätigt; R-056/R-057: Rechenkern umgesetzt (f97e147), Leser und GUI offen |
| 4.5 Benutzeroberfläche | Design-Briefs (u. a. `in_progress/design/2026-12-03_UI-K1_design-brief.md`); ADR-001, ADR-026; Laborbuch 2026-12-09_R090-M5-M6-umsetzung (Reiter Einstellungen, M6); Laborbuch 2026-12-10_R092-M10-probe-button (Anregungsleiste, UI-18 bis UI-30, vorläufig) | Material vorhanden; Einstellungsseite nur gegen Attrappen und Simulator; Anregungsleiste nur gegen Simulator, am Gerät nicht bestätigt |
| 4.6 Versuchsaufbau und Durchführung | Laborbuch 2026-11-02; Fotos; `in_progress/versuche/` (Baustein „Versuchsaufbau“) | Datenblatt PCB offen |
| 4.2 Ansteuerung, Sicherheitsschicht Probe-Anregung (R-092, Zuordnung vorgeschlagen) | ADR-035, ADR-036, ADR-037; PL-090 (Pakete M8, M9); Laborbuch 2026-12-11_R092-M8-generator-sicherheit; Laborbuch 2026-12-10_R092-M9-probe-anregung; Analyse O15 (`in_progress/analysen/2026-12-03_O15_psv-einstellungen-com.md`); Lastenheft R-092, O16 | Logik und Skript umgesetzt (M8, M9); nur Simulator und COM-Fake; am Gerät nicht bestätigt; Anregung gesperrt bis O16 und Laserregeln geklärt |
| 4.4 Kennwerte und MAC-Vergleich (R-075, R-076, Zuordnung vorgeschlagen) | FG-05 `in_progress/fachgrundlagen/FG-05_kennwerttabelle-und-mac-vergleich.md`; Laborbuch 2026-12-10_R075-R076-kennwerte-mac; `auswertung/kennwerte.py`, `auswertung/vergleich.py` (`kreuz_mac`) | Funktion umgesetzt, Referenzfälle als Tests; GUI in Ansicht 6 „Vergleich“ (B1, Commit 8fddd61), am Gerät nicht bestätigt; Quellen für hermitesche MAC-Form und 1/N noch zu beschaffen |
| 5.1 Verifikation der Software | Referenzfälle FG-02/FG-03; Testberichte im Laborbuch | Material vorhanden |
| 5.2 Validierung gegen PSV | `ergebnisse_7b.md`; Golden File Label 132 (Baustein „Validierung“); Rohfassung `in_progress/thesis/05_2_validierung_psv_rohfassung.tex` (nicht committet, Re-Gutachten FREIGABE MIT AUFLAGEN) | Material vorhanden; Rohfassung vorhanden, Stand der Auflagen aus dem Re-Gutachten nicht protokolliert |
| 5.3 Erprobung am Messrechner | Laborbuch der Termine; Protokolle; Versuchsplan `in_progress/versuche/2026-11-09_pruefdateien-warteschlange/` (T4–T6, K1–K10); Laborbuch 2026-11-23_messrechner-com-trockenlauf; `in_progress/versuche/2026-11-23_messrechner/` (Trockenläufe, Zeiten, Animation) | Termin 23.11. durchgeführt (T1, T2, Tests 1–3, 7); echte Messungen T4–T6 offen; Anregungspegel und Lagerung: Laborbuch 2026-12-04_antworten-daniel-florian |
| 5.4 Fehler, Grenzen und Unsicherheiten | Bausteine „Fehlschlag Frequenzachse“, „Polaritätsprüfung“, „Grenzen der PSV-Auswertung“; Befunde vom 23.11. (Bandbreite/„Bis“ nicht gesetzt, UI-38 nicht bestanden, COM gesperrt bei offenem PSV-Dialog bzw. ohne Messköpfe; Laborbuch 2026-11-23_messrechner-com-trockenlauf) | teilweise (D2 offen) |
| 5.5 Bewertung | Exposé 3 | Zeitvergleich manuell/automatisch offen |
| 6 Schlussfolgerung und Ausblick | Lastenheft (Kann); R-074 Jupyter-Bericht (Laborbuch 2026-11-23_betreuertermin-daniel-florian), falls nicht umgesetzt | offen |

## Vorgemerkte Thesis-Bausteine (Übersicht 02.11., Abschnitt 2f; zugeordnet in der Tabelle oben)

| Baustein | Quellen im Repo | Stand |
|---|---|---|
| Bewertung der PSV-Schnittstelle (COM-Registrierung bei parallelen Versionen, Start-/Desktop-Modus, Late Binding und Cast, nicht lesbare Felder, File Access ohne Registrierung) | Laborbuch 2026-11-02_messrechner-erster-termin; Erkundungsberichte `in_progress/versuche/erkundung/erkundung_BEOWOLF_2026-11-02_*`; `com_registrierung_psv104.md`; Faktenliste 02.11.; Analyse E-PSV-S (Übersicht 02.11.) | Material vorhanden |
| Validierung des eigenen Datenwegs gegen PSV (Golden File Label 132, bitgleiche Spektren, H1 ≤ 5,8·10⁻⁸) | `ergebnisse_7b.md`; `golden_punkt1_label132.csv`; Test `test_golden_file_label_132`; FG-02 9.9 | Material vorhanden |
| Fehlschlag Frequenzachse (Zirkelschluss W2, Faktor 2,5, Nachweis und Korrektur) | Laborbuch 2026-11-02_k-achse-frequenzachse; Fachanalyse P0b (Übersicht 02.11.); FG-02 2.3; Korrekturvermerke W2/W5-1 | Material vorhanden |
| Grenzen der PSV-Auswertung (Peak-Anpassung handabhängig und an der Auflösungsgrenze ohne Warnung, keine PCA) | `ergebnisse_7b.md` M11; Recherche R-0211 (Handbuch V10.1, Peak-Fit); FG-02 Abschnitt 8 | Material teilweise (M11 an kennzeichenfreien Spitzen folgt) |
| Polaritätsprüfung der Referenzkanäle (P-08, Treibpunkt-Kriterium) | FG-02 4 (P-08); Fachanalysen P0b, E-PSV-F; Ablaufplan nächster Termin D2 | offen (Messung D2) |
| Versuchsaufbau (frei hängendes Blech, Impedanzkopf PCB 288D01, Mini SmartShaker, drei Scanköpfe) | Laborbuch 2026-11-02; Fotos `in_progress/versuche/2026-11-02_prototyp/fotos/` | Material vorhanden (Typschild Shaker, Datenblatt PCB offen) |

## Nachtrag 2026-12-17 (Zuordnung vorgeschlagen, vom Nutzer noch nicht bestätigt)

| Kapitel | Quellen im Repo | Stand |
|---|---|---|
| 3.5 Softwarekonzept, Skript-Freigabe und Sicherheitsschicht | ADR-042 (Freischaltmodell), ADR-043 (Fehlerstrategie unbeaufsichtigt), ADR-044 (Generator-Sperre je Messung); Laborbuch 2026-12-17_a5-skript-messen-ohne-person; `software/docs/skript.md`; Plan `in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` | Umsetzung A5-1 und A5-2 (25f8e34, eee52ca); nur Simulator, am Gerät nicht bestätigt (C7) |
| 4.2 Ansteuerung, Skript-Messung ohne Person (R-081) | `software/docs/pruefanleitung_skript_messen.md`; Nachverfolgung R-081 | Prüfanleitung erstellt, nicht am Gerät ausgeführt |
| 4.4 Auswertung und Darstellung, lokales Koordinatensystem (R-070) | ADR-045 (Tangentialachsen, Variante E), ADR-046 (Anbindung über `ks`-Parameter), FG-06, Laborbuch 2026-12-16_b2-lokales-ks-kern | Kern umgesetzt (411e5fe), Rohfassung 4.4 behandelt R-070; am Gerät nicht bestätigt |
| 4.4 Auswertung und Darstellung, Zeitdaten und Massenlinie (R-056, R-057) | ADR-047 (Randfall L = 0, PSV-Vergleich nur als Zahlen), FG-07, Laborbuch 2026-12-16_b3d-rechenkern-zeitdaten-massenlinie | Rechenkern umgesetzt (f97e147); Leser und GUI offen |
| 4.4 Auswertung und Darstellung, Mehrfachmessungen, Animation, Achsen (R-058, R-059, R-071, R-073) | Rohfassung `in_progress/thesis/04_4_auswertung_darstellung.tex` (Erweiterung TH-4.4b, 2026-12-17), `04_4_auswertung_darstellung_belege.md`; Nachverfolgung R-058, R-059, R-071, R-073 | Im Text behandelt, nicht committet; Gutachten FREIGABE nach Korrektur, N1 bis N4 offen |
| 4.5 Benutzeroberfläche, lokales Koordinatensystem in den Ansichten (R-070) | ADR-048 (GUI lokales KS, G1), Design-Brief `in_progress/planung/2026-12-16_B2_design-brief-lokales-ks.md` | GUI umgesetzt (c7adfd0); nur offscreen geprüft, am Gerät nicht bestätigt |
