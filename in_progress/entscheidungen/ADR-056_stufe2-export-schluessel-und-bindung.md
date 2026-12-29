# ADR-056: Stufe-2-Export Format 4 – Schlüsselnamen und Bindung an den Vergleich

**Datum:** 2026-12-29 · **Status:** angenommen (Nutzerentscheide 28./29.12., ADR-Anlage 29.12.)
**Bezug:** R-055, FG-08 Abschnitt 6/7, KONVENTIONEN (Messdaten), PLAN-REST-2, KORR-REST-2/-2b/-2c; Reviews REV-REST-2, RE-REV-REST-2, RE-REV-REST-2b

## Kontext
FG-08 verlangt je Messung einen eigenen Annahmensatz. Der Stufe-2-Export (Version 3) hatte keinen Block `dateiangaben`, keine k0/w_rbw/n_d, Messung B ohne Annahmen und eine nicht nachvollziehbare σ-Angabe je Spitzenpaar. Eine falsche Auswertung als B wäre still exportiert worden.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| nur SHA-256 prüfen | einfach | für synthetische Daten ohne Herkunft zu schwach, dieselbe Datei mit anderem Annahmensatz fällt nicht auf |
| gesamte Auswertung im `Vergleich` speichern | vollständig | zu schwer |
| nur Anzeigetext der Annahmen binden | leicht | `gueltig` und `n_d` je Punkt nicht erfasst (RE-REV-REST-2) |
| verschachteltes `sigma`-Objekt je Spitzenpaar | geordneter | späterer Format-Umbau, hier nicht gewählt |
| Fingerabdruck über Annahmen M1–M11 mit Werten je Punkt, M12 und `schwellen2` (gewählt) | erkennt jede abweichende Annahme, die in den Vergleich eingeht | hängt an `repr` der Werte und am Textformat der Annahmenliste |

## Entscheidung
`format_version` 4 (Stufe 1 bleibt 3, bitgleich). Schlüssel: `dateiangaben`, `hinweise`, erweiterte `konventionen` (k0, w_rbw mit Status, n_d_min, n_d_max, n_d_unbekannt); `b5.messung_a/messung_b` (SHA-256, Δf, konventionen, annahmen, dateiangaben, hinweise) und `b5.sha256_a/b`; je Spitzenpaar `sigma_a_hz`, `sigma_b_hz`, `sigma_quelle_a/b` (`b1_fit` | `ohne_b1` | `ohne_b1_aufloesungsbegrenzt`, leer = unbekannt) und `c_df_a/b`. `vergleich_auswertung` ist Pflicht, sobald ein Vergleich übergeben wird. Bindung über SHA-256, Δf, Annahmen-Fingerabdruck M1–M11 (mit Werten je Punkt und Schwellen der Stufe 1), M12 und `schwellen2`, Kanalpaar und Spitzenzahl; `ValueError` vor dem Schreiben, die Messdatei bleibt unverändert. Nicht gebunden: M13–M15 und beschreibende Dateiangaben (Hinweise, `w_dat`, Überlappung, Kohärenzabweichung, Achsprobe, Rohwerte). Kein `export_stufe2_job`.

## Begründung
Ein Export mit Vergleich nennt keine Annahme, mit der der Vergleich nicht gerechnet wurde, soweit sie in den Vergleich eingeht. Reviews: Stufe 1 und Rechenkern gegen HEAD identisch, σ-Zahlen (RF-V8, V10, V11) nachgerechnet.

## Konsequenzen
Ein von Hand gebauter `Vergleich` ohne Bindungsfelder wird abgewiesen. Fingerabdrücke leben nur im Speicher, nicht im Export. Ändert sich das Textformat der Annahmenliste, ändern sich die Fingerabdrücke (nie innerhalb eines Laufs). Thesis: Kapitel 4.4 und Anhang zur Exportstruktur auf Version 4 nachführen.
