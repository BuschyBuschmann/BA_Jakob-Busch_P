# ADR-048: GUI lokales KS (G1): gemeinsame Stufe-2-Annahmen, KS-Punkt = Punkt der Punktliste, kein stiller Rückfall

**Datum:** 2026-12-16 · **Status:** angenommen (Design-Brief und Entscheidungen K-G1 vom Nutzer 2026-12-16). Nur offscreen getestet, am Gerät und am Bildschirm teilweise nicht geprüft.
**Bezug:** R-070, Design-Brief `in_progress/planung/2026-12-16_B2_design-brief-lokales-ks.md`, Plan `in_progress/planung/2026-12-16_B2_plan-lokales-ks.md` (Abschnitt 9 Frage 1), ADR-046, Laborbuch `2026-12-16_b2-g1-gui-lokales-ks`, Commit c7adfd0

## Kontext
Die Oberfläche soll das lokale KS in den Ansichten 1, 2, 4 und 6 anbieten. Offen waren: woher der KS-Punkt kommt, wie die Annahmen (M12, D) zwischen den Ansichten geteilt werden, was bei ungültigem KS (Punkt ohne Element, entartete Normale, Mittel über Punkte) passiert und wie Ergebnisse gestempelt werden. Vorschläge dazu stehen im Laborbuch als „nicht angelegt, nur zur Entscheidung“.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| KS-Punkt = Punkt der Punktliste (Brief, freigegeben) | keine zweite Punktwahl; konsistent mit Ansichten 1 und 2 | in Ansicht 4 muss der Bezugspunkt angebunden werden |
| Eigenes Auswahlfeld für den KS-Punkt (Plan-Annahme Frage 1) | unabhängig von der Punktliste | zusätzliche Bedienung; Abweichung zwischen Anzeige und KS möglich |
| Ein gemeinsamer, gecachter `AnnahmenStufe2` je Reiter | gleiche Annahmen in allen Ansichten; Cache-Schlüssel eindeutig | Zustand zwischen Ansichten gekoppelt |
| Stiller Rückfall auf das Ursprungs-KS bei ungültigem KS | Ansicht bleibt befüllt | falsche Komponenten würden als lokal erscheinen (FG-06, Plan Abschnitt 6: kein stiller Fallback) |
| KS nach „Mittel“ von selbst wieder einschalten, ohne Anzeige | bequem | unklarer Zustand (zuvor offen) |

## Entscheidung
- Gemeinsame, gecachte `AnnahmenStufe2` je Reiter (Vorschlag des Umsetzers; Nutzer hat Umsetzung und Review akzeptiert).
- KS-Punkt = Punkt der Punktliste; Zurücksetzen bei Dateiwechsel; in Ansicht 4 wird der Bezugspunkt mit angebunden.
- Kein stiller Rückfall auf das Ursprungs-KS: Bei gesperrtem oder fehlerhaftem KS zeigt Ansicht 6 einen Hinweis mit Grund, nicht transformierbare Größen zeigen „–“ und sind deaktiviert (√AP, H2); die √AP-Auswahl wird nach KS-aus wiederhergestellt.
- Zustand bei „Mittel“ (Nutzerentscheidung 2026-12-16): Das KS bleibt intern an und wirkt wieder; die Anzeige lautet „KS pausiert“.
- `VergleichErgebnis.ks` ist ein Stempel; Spalten „Amplitude lokal“ in Ansicht 6 erscheinen nur bei KS-Ergebnis; in Ansicht 4 bleiben die Orte im Ursprungs-KS dargestellt (Hinweis) und die Ebene wird nicht gedreht; `KsBand` sitzt in der Auswahlzone, Details über `QMessageBox`.

## Begründung
Design-Brief mit Nutzerfreigabe, Design-Abnahme (ABGENOMMEN MIT AUFLAGEN) und Review (FREIGABE MIT AUFLAGEN, nur MINOR) vom 2026-12-16; kein stiller Rückfall folgt Plan Abschnitt 6. Zur Anbindung des Kerns siehe ADR-046.

## Konsequenzen
- Offen: M12-Hardwaretest; Sichtprüfung am Messrechner (125 % Schrift, 1366×768); Animation und Ansicht 6 mit gefüllter Tabelle visuell; Fehlerband bei entarteter Normale nur per Test abgedeckt.
- Abweichungen vom Brief (KsBand in Zone AE, deaktivierte statt versteckte Größen, keine Alt-Kürzel) wurden vom ui-designer als akzeptabel bewertet.
- Wie die Aufteilung der Alternativen im Einzelnen abgewogen wurde (insbesondere gemeinsame `AnnahmenStufe2`), ist im Repo nur als Vorschlag im Laborbuch festgehalten; Begründung dort knapp.
