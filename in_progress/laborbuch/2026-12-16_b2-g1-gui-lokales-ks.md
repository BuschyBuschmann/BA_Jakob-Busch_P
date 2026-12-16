# 2026-12-16 – B2 G1 GUI lokales Koordinatensystem (R-070, Oberfläche)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (B2, G1); R-070 (Muss); Design-Brief `in_progress/planung/2026-12-16_B2_design-brief-lokales-ks.md` (vom Nutzer freigegeben, Status im Brief nachgetragen); Fachgrundlage `in_progress/fachgrundlagen/FG-06_lokales-koordinatensystem.md`; Vorgängereintrag `in_progress/laborbuch/2026-12-16_b2-lokales-ks-kern.md`
**Commit:** c7adfd0 (`B2 G1: GUI lokales KS (Gruppe, Hinweisband, Ansicht 1/2/4/6), Kern-Nachtrag schwingform_daten`; letzter Code-Stand, auf den sich dieser Eintrag bezieht)
**Beteiligt:** software-engineer (sonnet) für Umsetzung G1 und Korrektur K-G1; ui-designer (sonnet) für Design-Abnahme; reviewer (sonnet) für Review; Nutzer (Entscheidungen, siehe unten); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Der Nutzer kann im Reiter „Auswerten“ das lokale Koordinatensystem (KS) am gewählten Punkt der Punktliste einschalten. Gruppe „Lokales KS“ in der Auswahlspalte für Ansichten 1, 2 und 4; Ansicht 6 zeigt die Spalte „Amplitude lokal“ in der Kennwerttabelle. In Ansicht 4 bleiben die Orte im Ursprungs-KS (Hinweis).
- Dauerhafter Hinweis, dass Werte im lokalen KS mit Annahme M12 stehen (Sicherheitsgrad „plausibel“).
- Keine neuen Farben, keine neuen Dialoge (Brief); Abweichungen siehe unten.
- Abgrenzung: keine Änderung am Export; Kern K1 bis K3 unverändert, außer dem Nachtrag `schwingform_daten` mit `ks`.

## Vorgehen
1. Design-Brief durch ui-designer (sonnet) erstellt; Grunddesign und Brief vom Nutzer freigegeben (2026-12-16). Festgelegt u. a.: KS-Punkt = Punkt der Punktliste; Gruppe „Lokales KS“ mit Kästchen „Lokales KS verwenden“ und „Normale umkehren“ plus Statuszeile; Komponenten x', y', z'; nicht transformierbare Größen zeigen „–“.
2. Umsetzung G1 durch software-engineer (sonnet), Commit c7adfd0 (25 Dateien, 1673 Zeilen eingefügt, 66 entfernt). Neu: `software/src/ldv_automation/gui/ks_zustand.py` (Zustand des KS, Qt-frei), `software/src/ldv_automation/gui/ks_gruppe.py` (Gruppe in der Auswahlspalte). Verdrahtung in `gui/auswerten_reiter.py`; `schwingform_daten` mit Parameter `ks`; `VergleichErgebnis.ks` als Stempel; Spalten in Ansicht 6 (`gui/daten_vergleich.py`, `gui/tabellen_auswerten.py`, `gui/vergleich_seite.py`, `gui/anzeige_vergleich.py`); Hinweisband `KsBand` in der Auswahlzone.
3. Design-Abnahme durch ui-designer (sonnet): ABGENOMMEN MIT AUFLAGEN.
4. Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN, nur MINOR.
5. Korrektur K-G1 durch software-engineer (sonnet), nach Entscheidung des Nutzers umgesetzt (siehe „Entscheidungen des Nutzers“ unten). Vollläufe danach neu gestartet.

### Entscheidungen des Nutzers in diesem Paket (2026-12-16)
- Zustand bei „Mittel“: Das KS bleibt intern an und wirkt wieder; die Anzeige lautet „KS pausiert“ (Entscheidung „KS bleibt an und wirkt wieder“; zuvor war offen, ob sich das KS nach der Punktwahl von selbst wieder einschaltet).
- Hinweis in Ansicht 6 bei gesperrtem oder fehlerhaftem KS (Grund wird genannt); H1-Hinweis in Ansicht 2 bei erzwungenem H1; √AP-Auswahl wird nach KS-aus wiederhergestellt.
- Kleinkram: Legendentitel in Ansicht 1 ohne KS-Text (KS-Teil nur im Bildstempel); Tooltip für die Sortierung der Spalte „Amplitude lokal“; Statuszeile nennt „Normale umgekehrt“; Hinweis in Ansicht 4 „Orte bleiben im Ursprungs-KS“; mypy-Fehler im Test behoben; Test für UI-19 im Importrichtungstest.
- Bestätigt: gelockerte Scroll-Assertion in Ansicht 4 (Test); `QSizePolicy.Ignored` für `btn_serie_aus_ansicht` in `gui/auswahl_diagramm.py` (Ansicht 5), damit die Taste nicht breiter als die Spalte wird.

### Abweichungen vom Brief (vom ui-designer als akzeptabel bewertet)
- `KsBand` sitzt in der Auswahlzone AE statt in Zone C.
- Details zu Fehlern erscheinen über `QMessageBox`.
- Spalten in Ansicht 6 erscheinen nur bei KS-Ergebnis; „Amplitude lokal“ ist eine Spalte.
- √AP und H2 sind im KS deaktiviert statt versteckt.
- Keine Alt-Kürzel.
- Ebene in Ansicht 4 wird nicht gedreht.

## Ergebnis
- G1 ist im Code vorhanden (Commit c7adfd0). Die Umsetzung folgt dem freigegebenen Brief bis auf die oben genannten Abweichungen.
- Die Testzahlen gelten nach den Korrekturen (als vom Auftrag berichtet, hier nicht neu ausgeführt): Standardlauf 4856 bestanden, 1 übersprungen; GUI-Lauf 900 bestanden.
- Neue Tests: `software/tests/gui/test_gui_lokales_ks.py`, `software/tests/gui/test_ks_zustand.py`, `software/tests/darstellung/test_dar_ks_nachtrag.py`, Erweiterung `software/tests/gui/gui_ausw_hilfen.py`, `software/tests/test_importrichtung.py` (UI-19).

## Verifikation
- Design-Abnahme (ui-designer): ABGENOMMEN MIT AUFLAGEN; Auflagen durch K-G1 erledigt bzw. vom Nutzer bestätigt (siehe oben).
- Review (reviewer): FREIGABE MIT AUFLAGEN, nur MINOR; MINOR durch K-G1 erledigt bzw. vom Nutzer entschieden.
- Vollläufe nach den Korrekturen: grün (Standard und GUI, siehe Ergebnis).
- Nur getestet, nicht am Bildschirm geprüft: Fehlerband bei entarteter Normale (nur per Test).

## Nicht geprüft
- **Am Gerät nicht bestätigt:** M12 x/y-Orientierung.
- **Keine Sichtprüfung mit echtem Display:** 125 % Schrift und 1366×768 wurden nur offscreen gerendert und geprüft.
- **Nicht visuell geprüft:** Animation (Orte gedreht) und Ansicht 6 mit gefüllter Tabelle.
- **Fehlerband bei entarteter Normale:** nur per Test abgedeckt.

## Probleme und verworfene Ansätze
- Offen war das Verhalten bei „Mittel“ (KS schaltet sich nach der Punktwahl selbst wieder ein). Entscheidung des Nutzers: KS bleibt an und wirkt wieder (siehe oben).
- Weitere Probleme sind im Repo nicht protokolliert.

## Vorschläge für ADRs (nicht angelegt, nur zur Entscheidung durch den Nutzer)
- Gemeinsame, gecachte Stufe-2-Annahmen pro Reiter (AnnahmenStufe2).
- KS-Punkt = Punkt der Punktliste; Reset bei Dateiwechsel.
- Kein stiller Rückfall auf das Ursprungs-KS.
- `VergleichErgebnis.ks` als Stempel.
- KS-Gruppe lässt die Spalte in Ansicht 4 scrollen.

## Offene Punkte
- **Am Messrechner (Hardware):** M12-Hardwaretest, x/y-Orientierung am echten Gerät.
- **Sichtprüfung am Messrechner (125 %, 1366×768):** Ansicht 1, 2, 4 und 6 mit lokalem KS.
- **Animation und Ansicht 6 mit gefüllter Tabelle** visuell prüfen.
- **Fehlerband bei entarteter Normale** an realen Daten prüfen.
- **ADR-Vorschläge** entscheiden (siehe oben).
- **Aus Eintrag `2026-12-16_b2-lokales-ks-kern` weiter offen:** Literaturbeleg RA-1, keine PSV-Referenz für das lokale KS.

## Thesis-Bezug
- Kapitel 4.4 (vorläufig): Auswertung und Darstellung, lokales Koordinatensystem in der Oberfläche.
