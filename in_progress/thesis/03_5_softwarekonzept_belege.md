# Belege zu 03_5_softwarekonzept.tex (Abschnitt 3.5, Paket TH-3.45-R1)

Stand 2026-12-18. Pfade relativ zu `in_progress/`. ADR = `entscheidungen/`, LH = `anforderungen/lastenheft.md`, NV = `anforderungen/nachverfolgung.md`. Kennzeichen: [Entwurf] = ADR-Wortlaut ist ein Entwurf des Assistenzsystems, vom Verfasser nicht gesichtet (Entscheidung dahinter vom Verfasser getroffen); [Code] = Code nur gelesen, nichts ausgeführt; [Sim] = nur Simulator.

## Belegverweise

| Aussage im Text | Beleg |
|---|---|
| Entwurfsgrundsätze (Tabelle) | KONVENTIONEN.md, Abschnitte Hardware, Messdaten, Code, Verifikation (Abstraktion, Simulator Pflicht, Marker, Rohdaten nie überschreiben, Git-Hash, Benachrichtigung blockiert nie, Hintergrund nur über `hintergrund`); fail-closed: ADR-031, ADR-033, ADR-043, ADR-044 |
| Schichten und erlaubte Importe (Tabelle) | `software/tests/test_importrichtung.py` (Kopf-Docstring und `REGELN`) [Code]; Paketstruktur `software/src/ldv_automation/` [Code]. Zeile Skript/Zusammenbau: `SK`, `ZB`-Regeln |
| pywin32 nur in zwei Modulen | `test_importrichtung.py` `PYWIN32_ERLAUBT` (`geraet/com/pywin32_bindung.py`, `benachrichtigung/outlook.py`) [Code] |
| Ausnahme Achsenleser (Tabelle, vier Alternativen, 0,18 s vs. 0,3 ms, zwei erlaubte Module, Mutationsprobe) | ADR-049 [Entwurf]; Plan A8 Abschnitt 2 (laut ADR); LB 2026-12-17_a8-r024-achsenabgleich; Aussage „nur im Simulator geprüft“: ADR-049 Konsequenzen, NV R-024 |
| COM-Bibliothek | ADR-002 (pywin32; comtypes; pythonnet; Begründung nur „Empfehlung des Architekturplans, vom Nutzer übernommen“) |
| Bindung | ADR-003 |
| Whitelist-Proxy | ADR-007 |
| Nebenläufigkeit | ADR-008 |
| Ebene des Simulators / COM-Fake | ADR-009 |
| Ablage (vorläufig) | ADR-011 (Titel „vorläufig, O5“) |
| Plot-Bibliothek, Zeiten 42–52 ms / ca. 400 ms | ADR-021 (Analyse A-PLOT, Messungen offscreen unter Linux) |
| Ladestrategie, 8–13 s, 2 ms, 20–56 ms, 4 MiB | ADR-022 (Beispieldatei 135 Punkte × 1600 Linien; Windows-Verhalten erst am Messrechner belegbar) |
| Zeichenschicht; Migration eines Werkzeugskripts | ADR-024 (Konsequenzen); ob migriert: nicht geprüft |
| Skript-Schnittstelle, Betriebssperre | ADR-032, ADR-033 (Nutzerentscheidungen 2026-12-01) |
| Freischaltung (Freigabeobjekt, Bedingungen, Alternativen V2/V3/V4) | ADR-042 [Entwurf] |
| Fehlerstrategie (höchstens 2 Wiederholungen, Fehlerarten, Zeitlimit Pflicht, Standard Abbrechen) | ADR-043 [Entwurf] |
| Generator-Sperre | ADR-044 [Entwurf] |
| Schutz nur gegen Versehen; Umgehung über Sitzung | ADR-042 Konsequenzen; ADR-032 Konsequenzen |
| Wirkung am Gerät nicht bestätigt (Gerätewechsel, Zweitprüfung, Aufräumpfad, Direktstart in MESSEN, Anregung im Messweg); Git-Stand sperrt nicht mehr, nur Hinweis im Protokoll (Nachzug 2026-12-22) | ADR-042, ADR-043 Konsequenzen; ADR-051, ADR-052; NV R-081 („nur Simulator; am Gerät offen (C7)“) |
| Skriptmessung mit und ohne Anregung; Anregung nur mit erklärter Freigabe und Pflichtgrenze (höchstens 10 V); Freischaltbedingungen ohne Git-Stand und Trockenlauf (Nachzug 2026-12-22; vorher: gesperrt bis Amplitudengrenzen/Laserregeln) | ADR-051; ADR-052; `software/docs/skript.md` Abschnitt 13; ADR-044 (nur noch für Messungen ohne erklärte Anregung); NV R-081, R-092 |
| Teststrategie, Prüfkette, 90 %, Marker | KONVENTIONEN.md (Standard-Prüfung, Hardware); thesis/05_1 (sec:verif-strategie, sec:verif-simulator) |
| Bestätigt am Gerät: nur Lesen, Trockenlauf, Skriptanbindung ohne Messung | thesis/05_3 (sec:erprobung-geraetestand); NV |

## Entscheidungen mit Alternativen (ADR-Zuordnung)

001 (GUI, nur Verweis auf 4.5) · 002 · 003 · 007 · 008 · 009 · 011 · 021 · 022 · 024 · 032 · 033 · 042 · 043 · 044 · 049. ADR-016 (Betriebsart-Abbildung) wird nur indirekt über den Verweis auf 4.2 berührt.

## Nicht belegt / vom Nutzer zu klären

1. Begründungen zu ADR-002, 003, 007, 008, 009, 011 sind in den ADRs nur als „Empfehlung des Architekturplans, vom Nutzer übernommen“ festgehalten; der Text nennt deshalb nur die Vor- und Nachteile der Abwägung. Der Plan P2 (`planung/plaene/2026-10-26_P2_architektur-prototyp.md`) wurde nicht gelesen; eigene Begründungen des Verfassers sind einzutragen.
2. ADR-042 bis ADR-044 und ADR-049: Wortlaut Entwurf, ungesichtet; `\todo` im Text.
3. Abbildung der Schichten: noch nicht vorhanden (`\todo`); sie müsste per Skript aus den Importregeln erzeugt werden (KONVENTIONEN, Abbildungen).
4. Ob das Werkzeugskript mit eigener Zeichenlogik (ADR-024) migriert wurde: nicht geprüft.
5. Die Zeitangaben zu Plot und Laden stammen aus dem Linux-Container, nicht vom Messrechner.
6. Gliederung nennt „Teststrategie mit Simulator“ in 3.5; Detail in 5.1, hier nur Konzept (Doppelung vermieden durch Verweis).
7. Referenzen nach vorn: `sec:softwarekonzept` und `sec:anforderungen` werden in 3.4 bzw. 04_2/05_1 verwendet; 05_1 und 04_2 enthalten noch `\xrefoffen{3.5 …}` und `\xrefoffen{3.4 Anforderungen}`, die nach dem Einbau durch `\ref{sec:softwarekonzept}`/`\ref{sec:konzept-schichten}` bzw. `\ref{sec:anforderungen}` zu ersetzen sind (nicht geändert, da bestehende Dateien tabu).
8. Quellen zu COM/PSV-Hersteller („Empfehlung des Herstellers“ zu Early Binding, „Beispiele des Herstellers“): nur über ADR-002/003 belegt, nicht über Herstellerdokumente zitiert.

## Korrektur TH-16-K1 (2026-12-18)

- Meta-Formulierungen „Entscheidungsunterlagen“ und „Architekturplan“ im Text umformuliert (Sachverhalt unverändert: Verfasser übernahm jeweils die Empfehlung der Entwurfsabwägung, ADR ohne eigene Begründung; Wortlaut der ADR-042 bis -044, -049 ungesichtet). `\todo` dazu bleibt.
- Kapitelverweis auf Kapitel 4 per `\ref{chap:umsetzung}`.

## Kürzung K1a (2026-12-22)

Nur eindeutige Doppelungen zu Kapitel 4 gekürzt, nichts in den Anhang verschoben:
- `tab:konzept-achsenleser` (Alternativen für den Achsenleser) entfällt; die Alternativen mit Gründen und die Lesezeiten stehen in 4.2.5 (`sec:ansteuerung-achse`), die gewählte Lösung bleibt in 3.5.2 im Text.
- `tab:konzept-sicherheit`, Zeile Freischaltung: Liste der Startbedingungen durch Verweis auf 4.2.7 (`sec:ansteuerung-ohne-person`, zehn Bedingungen) ersetzt.
- Satz zum Werkzeugskript mit eigener Zeichenlogik entfällt; 4.4.8 (`sec:ausw-zeichenschicht`) nennt den Sachverhalt mit Skriptnamen und Stand der Migration.

## Auslagerung (Paket K1b, 2026-12-22)

Teile des Textes stehen jetzt in Anhang I.1 bis I.3. Zuordnung: `anhang_*_belege.md`. Die Belegzeilen oben gelten unverändert für Hauptteil und Anhang.

## Zusammenlegung (Paket K2, 2026-12-22)

Abschnittsnummern nach Stand K2.

- `tab:konzept-sicherheit` entfällt: Festlegungen vollständig in 4.2.7, verworfene Alternativen jetzt in Anhang I.3 (`sec:ent-skript`). Die Tabelle schrieb, Sicherheitsfehler brächen den Durchgang ab; die genauere Fassung in 4.2.7 bleibt (bei „Überspringen“ und „Anhalten“ wartet der Durchgang).
- 3.5.6: Prüfkette, Abdeckung, Marker und Hardwaretest-Regel vollständig in 5.1.1 und 5.1.5; hier bleibt die Folge für die Architektur.
- Importregeln bleiben hier (3.5.2) vollständig.

## Nachtrag FINAL-TH-2 (2026-12-29)

Geht den Angaben oben vor. Alle Marker (`\belegfehlt`, `\todo`, `\xrefoffen`) dieser Datei sind geschlossen. Fundstellen nach `../literatur/2026-12-29_belegliste_final.md`, an den Quellen gegengelesen.

- Schichtentabelle: `software/tests/test_importrichtung.py`, `REGELN`; Zeile Bericht nach `software/src/ldv_automation/bericht/__init__.py`.
- Abbildung `fig:konzept-schichten`: `abbildungen/schichten.py` liest `REGELN`; gezeigt ist die transitive Reduktion ohne Hilfsmodule. Nach jeder Änderung der Regeln neu erzeugen.
- Mutationsprobe Direktimport Ablauf → Auswertung: ADR-049; am 2026-12-29 in einer Kopie wiederholt (`test_importrichtung.py`: unverändert 118 bestanden, mit eingebautem Import 2 fehlgeschlagen).
- Offen außerhalb des Texts: Wortlaut der ADR-042 bis -044 und -049 hat der Verfasser nicht gesichtet.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Tabellen der Entwurfsgrundsätze und der Schichten nach Anhang I (sec:ent-schichten) verschoben; Schichten bericht und ausgabe ergänzt, Beleg REGELN in software/tests/test_importrichtung.py. Alternativen zum Achsenleser nach sec:ent-skript. 3.5.6 in 3.5.5 aufgenommen (Label sec:konzept-tests bleibt).
