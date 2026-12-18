# ADR-050: Soll-Größe und Toleranz des Achsenabgleichs (Δf aus Bandbreite/Linien, relative Toleranz 1e-6)

**Datum:** 2026-12-17 · **Status:** angenommen (Nutzerentscheidungen 2026-12-17 zu Plan A8-P: Δf-Soll aus Bandbreite/Linien; „Relativ 1e-6, konfigurierbar“). Nur im Simulator getestet; am Gerät offen.
**Bezug:** R-024, O7 (geschlossen, keine beobachtete Abweichung), P-06 (`plausibilitaet.py`, `achse_rtol` 1e-6), Plan `in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md` (Abschnitt 9, F1, F3, F4), Laborbuch `2026-12-17_a8-r024-achsenabgleich`, Commit 8497183, Doku `software/docs/achsenabgleich.md`

## Kontext
Der Abgleich vergleicht nach jedem Scan die Einstellung mit der Messdatei. Für die Einstellung sind zwei Δf-Werte verfügbar: `delta_f_berechnet_hz` (= Bandbreite/Linien aus der Einstellung) und `delta_f_psv_hz` (COM-Eigenschaft `SampleResolution`). Die Einheit von `SampleResolution` ist am Gerät nicht bestätigt (offene TODO-Zeile zu SampleResolution/SampleTime). Außerdem ist eine Toleranz festzulegen. Die Linienzahl wird immer exakt verglichen. O7 ist geschlossen, es gab keine beobachtete Abweichung, die eine Toleranz vorgibt.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Δf-Soll aus Bandbreite/Linien (`delta_f_berechnet_hz`), `delta_f_psv_hz` nur protokolliert (gewählt) | keine ungeklärte Einheit im Urteil; Bandbreite und Linien sind Teil derselben Einstellung | Abhängigkeit von der Bandbreite-Angabe; ein Fehler in der Berechnung würde nicht durch den COM-Wert auffallen |
| Δf-Soll aus COM `SampleResolution` | direkter Gerätewert | Einheit unbestätigt; falsche Einheit würde dauerhaft Fehlwarnungen erzeugen (Plan Risiko 1); verworfen bis zur Bestätigung |
| Relative Toleranz 1e-9 (wie `REL_TOL_ZURUECKLESEN`) | sehr streng | Darstellungsrundung der COM-Werte könnte Fehlwarnungen erzeugen (Plan F1); verworfen |
| Relative Toleranz 1e-6, in `AblaufKonfiguration.achse_rtol` konfigurierbar (gewählt) | gleiche Größenordnung wie die vorhandene Achsenprüfung P-06; weit unter jeder Rasterstufe von PSV | Die Zahl ist eine Annahme ohne Messung am Gerät |

## Entscheidung
- Linienzahl: exakter Vergleich (ganzzahlig).
- Δf-Soll: ausschließlich `delta_f_berechnet_hz` (Bandbreite/Linien). Fehlt er oder ist er nicht lesbar, ist der Status „nicht prüfbar“ mit Grund; `delta_f_psv_hz` wird nur im Feld `soll` protokolliert und nicht zum Urteil herangezogen. (Der Plan A8-P hatte für den Fall fehlender Werte einen Rückfall auf `delta_f_psv_hz` vorgesehen; umgesetzt ist die obige Regel, Stand Commit 8497183.)
- Δf-Vergleich: relativ, `abs(ist − soll) / soll ≤ achse_rtol`, Standard `achse_rtol = 1e-6`, in `AblaufKonfiguration` einstellbar. Eine Zeile in der Konfigurationsdatei des Messrechners gibt es noch nicht.
- Bandbreite wird nur mitprotokolliert, nicht beurteilt.
- Der Abgleich ist informativ und fail-soft: Er ändert nie den Messstatus; eine Abweichung erzeugt eine Warnung, ein nicht prüfbarer Fall einen Vermerk.

## Begründung
Die Entscheidung trennt das Urteil von einer ungeklärten Einheit. Die relative Toleranz 1e-6 liegt in der Größenordnung der vorhandenen Achsenprüfung P-06 (gleiche Konstante, dort `achse_rtol`), damit beide Prüfungen dieselbe Genauigkeit verlangen. Die Zuordnung zu O7 ist geschlossen; eine Messung, die 1e-6 widerlegt, liegt nicht vor. Deshalb bleibt die Zahl eine konfigurierbare Annahme. Die Begründung ist aus Plan A8-P übernommen; Testfälle für die Grenze stehen in `tests/ablauf/test_achsenabgleich.py`.

## Konsequenzen
- Am Gerät ist zu prüfen, ob `achsenabgleich.soll.delta_f_hz` und `ist.delta_f_hz` bis etwa 1e-6 übereinstimmen (Prüfanleitung `software/docs/achsenabgleich.md`, Schritt 2). Ergibt sich eine echte Abweichung, ist die Toleranz neu zu entscheiden.
- Die Einheit von `SampleResolution` bleibt offen; ein Umstellen auf den COM-Wert ist nach Bestätigung möglich (Plan F3).
- Die Toleranz ist in der Thesis als Annahme mit Begründung zu nennen, nicht als gemessene Größe.
