# ADR-054: Anzeigeform der Phase im FRF-Diagramm (Randpunkte an Sprüngen)

**Datum:** 2026-12-29 · **Status:** angenommen (Nutzerfreigabe der Umsetzung 28.12./29.12.; ADR-Anlage freigegeben 29.12.)
**Bezug:** GUI #13 (PLAN-REST-1), `darstellung/frf.py`, REV-REST-1; Laborbuch 2026-12-29_rest-pakete-und-korrekturen

## Kontext
Die Phase wird im Bereich ±180° gezeichnet. `ohne_umbruch()` setzte nach jedem Sprung über 180° die erste Probe dahinter auf NaN, damit keine senkrechten Striche entstehen. Dadurch fehlten Proben: Beispieldatei Vib Z/Ref1, Punkt 0: 82 von 1600 Proben, 81 davon bei γ² > 0,9, also echte Durchgänge.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| A Randpunkte `(f*, ±180)`, NaN, `(f*, ∓180)` an jedem Sprung, alle Proben bleiben | kleinster Eingriff, Wertebereich ±180° bleibt, eine Linie, keine Probe geht verloren | Linienarray länger als Frequenzraster (Verbraucher dürfen es nicht als Raster lesen) |
| B `np.unwrap` mit ±360°-Kopien, am Rand abgeschnitten | optisch glatt | mehrere Linienobjekte, `Zeichnung.linien["phase"]` keine einzelne Linie mehr |
| C NaN ohne Randpunkte | kein Probenverlust, einfach | Linie erreicht ±180° nie, optisch unvollständig |
| D entfaltete Phase anzeigen | keine Sprünge | ändert die Fachkonvention, braucht Entscheidung von Nutzer und Fachexperte |

## Entscheidung
Alternative A: neue Funktion `phasenlinie_grad(f_hz, phase_grad)`; `f*` linear über den kürzesten Winkelweg interpoliert, bei Winkelweg 0 die Intervallmitte. Daten (`FrfDaten.phase_rad`, `DiagrammSerie.y`) bleiben unverändert, eingefügt wird nur beim Zeichnen. `ylim` bleibt exakt ±180° (Nutzer: nicht ändern).

## Begründung
Kleinster Eingriff, der den Probenverlust beseitigt und die Konvention (Darstellung in Grad, ±180°) erhält. Review REV-REST-1: FREIGABE; 30 000 Zufallsfälle gegen eine Schleifenimplementierung identisch.

## Konsequenzen
Cursor liest `FrfDaten.phase_rad`, nie die Linienarrays (Test sichert das ab). Die Linie wird bei genau ±180° vom Achsenrahmen halb abgeschnitten. Bestehende Tests, die das Weglassen der Probe festschrieben, wurden umgeschrieben. Thesis: Abbildungsunterschrift zur Phase prüfen, falls Abbildungen neu erzeugt werden.
