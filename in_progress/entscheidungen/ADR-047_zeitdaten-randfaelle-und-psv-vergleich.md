# ADR-047: Zeitdaten-Massenlinie: Randfall L = 0 liefert NaN, PSV-Vergleich nur als Zahlen ohne Bestanden-Feld

**Datum:** 2026-12-16 · **Status:** angenommen (FG-07 vom Nutzer am 2026-12-16 freigegeben; die Frage F2 trägt dort die Annahme „nur berichten“, eine gesonderte Antwort ist im Repo nicht protokolliert). Nur gegen Referenzfälle getestet; kein Wiegeergebnis, kein PSV-Vergleich mit realen Daten.
**Bezug:** R-056, R-057, FG-07 (`in_progress/fachgrundlagen/FG-07_zeitdaten-spektren-und-massenlinie.md`, Abschnitte RM6, F2), Laborbuch `2026-12-16_b3d-rechenkern-zeitdaten-massenlinie`, Commit f97e147 (inkl. Korrekturpaket K-B3d)

## Kontext
Die Massenlinie m = 1/Mittel|H1| wird im Band mit γ² ≥ 0,9 bestimmt. Ist das Band leer, fehlt eine Datenbasis. Außerdem ist O8 geschlossen („keine Abweichung beobachtet“): Es gibt keine vom Nutzer festgelegte Abweichungsgrenze gegen PSV oder Waage. Das Laborbuch hält fest, dass das Ergebnis „keine Abweichung beobachtet“ sich nicht auf R-057 beziehen kann, weil noch kein Wiegeergebnis vorliegt.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| L = 0 (kein Linienband mit γ² ≥ γ²_min): NaN mit Hinweis | kein erfundener Wert; verfolgbar | Aufrufer muss NaN behandeln |
| L = 0: Fehler (Exception) | eindeutig | Fehler statt auswertbarem Ergebnis; FG-07 sieht hier NaN vor |
| PSV-Vergleich mit Schwelle (Vorschlag rtol 10⁻⁵) bei identischen Einstellungen, Ausgabe bestanden/nicht bestanden | automatische Entscheidung | Schwelle ohne Nutzervorgabe erfunden; O8 gibt keine Grenze vor |
| PSV-Vergleich nur berichten, Abweichungen als Zahlen | folgt O8 | Beurteilung bleibt beim Nutzer |

## Entscheidung
- Randfall RM6: L = 0 liefert NaN mit Hinweis; Frequenzband mit f_u ≥ f_o oder außerhalb der Achse sowie m_w ≤ 0 sind Fehler; fehlt m_w, wird nur m̂ ausgegeben. Weitere NaN-Fälle: n_d = 1 (γ² ≡ 1), AP_b = 0 (H1, γ²), CP = 0 bei AP_b > 0 (H2).
- Der PSV-Vergleich gibt Abweichungen nur als Zahlen aus, **ohne** Bestanden/Nicht bestanden. Die Toleranzen in FG-07 Abschnitt 5 gelten nur für Tests gegen analytische Sollwerte.

## Begründung
FG-07 RM6 und F2; O8 geschlossen, keine Nutzerschwelle (Laborbuch 2026-12-03_entscheidungen-anforderungen). Keine erfundene Toleranz (KONVENTIONEN).

## Konsequenzen
- GUI und Berichte müssen NaN mit Hinweis darstellen; Leser und GUI für R-056/R-057 sind noch offen.
- Eine spätere Nutzerschwelle für den PSV-Vergleich würde diese ADR ändern; bis dahin keine Bewertung „bestanden“.
- Ergebnis R-057 am Gerät und gegen die Waage nicht bestätigt (Versuch E1 leer).
