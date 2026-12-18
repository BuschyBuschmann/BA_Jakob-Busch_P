# ADR-049: Importerlaubnis für den Achsenleser im Zusammenbau (Injektion des Dateilesers)

**Datum:** 2026-12-17 · **Status:** angenommen (Nutzerentscheidung 2026-12-17: „Ja, erlauben (Empfohlen)“). Nur im Simulator getestet; am Gerät offen.
**Bezug:** R-024, Plan `in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md` (Abschnitte 2, 3 Schritt 3, 7 Risiko 4, F2), Laborbuch `2026-12-17_a8-r024-achsenabgleich`, Commit 8497183, Regel in `software/tests/test_importrichtung.py`, ADR-050 (Soll und Toleranz)

## Kontext
Der Achsenabgleich (R-024) muss nach jedem Scan die Frequenzachse der Messdatei (`.svd`) lesen. Der Lesebaustein dafür existiert in `auswertung/svd_lesen.py` (neu: `lese_fft_kopf`, nur der Stream `Info/DAQ_Settings_Fft/Fft`). Die Ablaufsteuerung (`ablauf`) darf nach der Importregel (`tests/test_importrichtung.py`) `auswertung` nicht importieren; `auswertung` importiert nur sich selbst und `protokoll.version`. Die Regel soll die Schichtung zwischen Messablauf und Auswertung schützen, daher darf sie nicht still aufgeweicht werden. Zugleich soll der Ablauf den Leser nicht fest kennen, damit Tests ohne Dateizugriff laufen.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Injektion: `Steuerung(achsenleser=…)` durchgereicht von `Sitzung`; Adapter in der Kompositionswurzel `zusammenbau` importiert `auswertung.svd_lesen` (eng begrenzt) | `ablauf` bleibt ohne Import von `auswertung`; Leser per Fake ersetzbar; eine einzige Stelle, die beide Schichten kennt | Importregel wird für `zusammenbau` gelockert (ADR nötig, Test angepasst) |
| Eigener minimaler Kopfleser unter `protokoll/` | keine Lockerung der Importregel | dupliziert das Layout-Wissen aus `svd_lesen` (zwei Stellen, die bei einem Format-Update auseinanderlaufen); verworfen |
| Direktimport `ablauf` → `auswertung` | einfach | verletzt die Importregel; die Mutationsprobe „Direktimport“ wäre dann nicht mehr rot; verworfen |
| Vollständiges Lesen mit `lese_svd` (Planungsvariante a) | keine neue Funktion | 0,18 s je Scan statt 0,3 ms für den Kopf; scheitert an jeder Nebenabweichung der Datei; verworfen (Plan Abschnitt 2) |

## Entscheidung
- `zusammenbau` darf genau zwei Module importieren: `ldv_automation.auswertung.svd_lesen` und `ldv_automation.ablauf.achsenabgleich`. Der Adapter (Pfad → `lese_fft_kopf` → `DateiAchse`) liegt in `zusammenbau.erzeuge_achsenleser()`.
- `ablauf` importiert `auswertung` weiterhin nie. Der Leser wird als Aufrufbares von außen injiziert (`Steuerung(achsenleser=…)`, durchgereicht über `Sitzung`).
- Die Erlaubnis ist in `tests/test_importrichtung.py` auf diese zwei Module begrenzt, nicht auf das Paket `auswertung`.

## Begründung
Die Injektion hält die Schichtregel für den Messablauf ein und vermeidet eine zweite Implementierung des FFT-Kopf-Layouts. Die Erlaubnis ist so eng wie möglich gefasst, damit die Regel für den übrigen Zusammenbau gilt. Laut Umsetzungsbericht A8-1 macht die Mutationsprobe „Direktimport `ablauf` → `auswertung`“ den Importregel-Test rot (siehe Laborbuch `2026-12-17_a8-r024-achsenabgleich`).

## Konsequenzen
- Architekturregel in `tests/test_importrichtung.py` geändert (Zusatz für `zusammenbau`); bei weiteren Lockerungen ist wieder eine ADR nötig.
- Fehlt der Leser (`achsenleser=None`, z. B. in Tests), gibt es keinen Abgleich; beide Einstiege (`__main__.erzeuge_sitzung`, `skript.oeffne`) setzen den Leser (`tests/test_zusammenbau_achsenleser.py`).
- Für die Thesis (Kapitel 3.5 bzw. 4.2) ist die Ausnahme als bewusste Abweichung von der Schichtregel zu beschreiben, mit Verweis auf diese ADR. Die Zuordnung ist vorgeschlagen (`in_progress/kapitel-map.md`).
- Offen: Die Architektur ist nur im Simulator geprüft; der Leser an einer echten `.svd` ist am Messrechner nicht bestätigt.
