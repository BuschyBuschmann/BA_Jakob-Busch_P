# ADR-046: Anbindung des lokalen KS als optionaler Parameter `ks` statt transformierter `Messdaten`

**Datum:** 2026-12-16 · **Status:** angenommen (Plan B2 vom Nutzer freigegeben; τ fest und Orte mitdrehen: Nutzerentscheidungen 2026-12-16). Nur gegen Testdaten geprüft, am Gerät nicht bestätigt.
**Bezug:** R-070, FG-06 (Abschnitte 3.3 und 7), Plan `in_progress/planung/2026-12-16_B2_plan-lokales-ks.md` (Abschnitte 1, 2, 3, 10 mit ADR-B und ADR-C), Laborbuch `2026-12-16_b2-lokales-ks-kern`, Commit 411e5fe

## Kontext
Ein lokales KS soll Schwingform, Spektrum, FRF, Animation und Kennwerttabelle beeinflussen. Nur in der Antwortkomponente lineare Größen (CP, CPH, H1) sind transformierbar; AP, √AP, ABS, H2, Hv, Kohärenz, PSV-Banddaten und Punktmittel aus Beträgen sind es nicht (FG-06 3.3). `Messdaten` enthalten keine Elemente; Elemente liegen nur im Leser.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Optionaler Parameter `ks: LokalesKs \| None = None` an `schwingform_aus`, `spektrum_daten`, `frf_daten`, `animation_daten`, `erstelle_kennwerttabelle` | kleinster Eingriff; Default bitgleich zum alten Verhalten; nicht transformierbare Größen lassen sich je Funktion gezielt verweigern | mehrere Funktionen tragen den Parameter |
| Abgeleitetes, transformiertes `Messdaten`-Objekt | ein Eingriffspunkt | AP, ABS und Kohärenz würden stillschweigend falsch weitergereicht (verworfen laut Plan) |
| Normalen je Punkt im `lese_job` liefern | Elemente müssen nicht in den Datenvertrag | größerer Job-Umbau |
| τ in `SchwellenStufe2` | einstellbar | berührt `eintraege()` und Export |

## Entscheidung
- Anbindung über den optionalen Parameter `ks` (Default `None`); nicht transformierbare Größen liefern in der Darstellung einen Fehlerhinweis („–“ in der GUI) statt einer Zahl (fail-closed); Messung ohne gültige Phase mit KS ist ein Fehler.
- Elemente über das neue optionale Feld `Geladen.elemente` (Hash und Export unberührt) statt Normalen aus dem Job.
- τ als benannte Modulkonstante `TANGENTIAL_MIN = 0,1` in `lokal_ks.py`, nicht in `SchwellenStufe2`.
- Die Drehung D der Komponenten (M12) wird im `LokalesKs` gespeichert; angewendet wird R·D (erst D, dann R); bei D = I ist das R.
- Der Export (Stufe 2) bleibt unverändert (Nutzerentscheidung). Die Animation dreht auch die Orte (Nutzerentscheidung 2026-12-16; abweichend von der Plan-Annahme „Orte unverändert“); die Kennwerttabelle nimmt lokale Amplituden gleich mit auf (`amplitude_lokal`).
- Kein eigener Rechenjob (Laufzeit der Transformation laut Umsetzungsbericht 6,8 bis 33 ms).

## Begründung
Plan Abschnitt 10 (ADR-B, ADR-C), FG-06 3.3 (Transformierbarkeit), Laufzeitmessung mit timeit laut Umsetzungsbericht (nur als Vorausmessung dokumentiert, im Repo nicht als eigener Lauf protokolliert).

## Konsequenzen
- Neue Ansichten müssen `ks` ausdrücklich durchreichen; sonst rechnen sie im Ursprungs-KS.
- Datenvertrag wächst um ein optionales Feld.
- Test: `ks=None` bitgleich zum Vorstand (Regression). Laufzeit ist ungemessen am Gerät.
