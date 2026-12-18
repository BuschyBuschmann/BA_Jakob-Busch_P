# ADR-043: Fehlerstrategie bei unbeaufsichtigter Skript-Messung

**Datum:** 2026-12-16 · **Status:** angenommen (Rahmen N6 „nach einem Fehler höchstens 2 Wiederholungen“; Nutzer hat am 2026-12-17 das Verhalten von `UEBERSPRINGEN` und `ANHALTEN` bei Sicherheitsfehlern so belassen). Nur im Simulator getestet, am Gerät nicht bestätigt.
**Bezug:** R-081, R-019, R-025, ADR-040, ADR-042, Plan `in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` (Abschnitt 1 Befund 5, Abschnitt 4), `software/docs/skript.md` Abschnitt 13 (Politik), Commit 25f8e34 (A5-1) und Arbeitsstand A5-2

## Kontext
Ohne Person im Labor darf ein Fehler die Messung nicht mit belegtem Gerät stehen lassen. Vor A5 wiederholte `Durchgang._fehler` bei `WIEDERHOLEN` ohne Unterscheidung der Fehlerart. Die Steuerung hält `GERAET_UNKLAR`, `GERAET_NICHT_BEREIT`, `VERWEIGERT`, `ABWEICHUNG` und `ABGLEICH` aus Sicherheitsgründen immer an (`IMMER_ANHALTEN`); eine Skript-Wiederholung lief daran vorbei (Plan Befund 5). N6 begrenzt die Wiederholungen nach einem Fehler auf höchstens 2.

## Betrachtete Alternativen
Belegt sind im Plan und in SK-3 nur die folgenden Gesichtspunkte; weitere Alternativen sind im Repo nicht protokolliert.

| Alternative | Vorteile | Nachteile |
|---|---|---|
| Wiederholen ohne Unterscheidung der Fehlerart (Stand vor A5) | einfach | umgeht `IMMER_ANHALTEN`; Sicherheitsfehler könnten wiederholt werden |
| Unbegrenzte Wiederholung oder `zuruecksetzen()` in einer Schleife | robust gegen Zufallsfehler | Schleife am Gerät (SK-3 G4), nie ohne neue Freigabe; widerspricht N6 |
| Wiederholen höchstens 2-mal je Messung, nur bei überspringbaren Arten; sonst Abbruch | folgt N6; Sicherheitsarten bleiben unwiederholbar | Verhaltensänderung im Skript; Zählung hängt an der Messung (Entfernen und Neuanlegen setzt sie zurück) |
| Standard „Anhalten“ (Durchgang bleibt stehen) | Person kann entscheiden | ohne Person bleibt das Gerät belegt; deshalb als Standard für Messen verworfen |

## Entscheidung
- Wiederholungen: harte Obergrenze 2 **je Messung** (Konstante; Wert über 2 wirft `ValueError`), nur bei den Fehlerarten `GERAET`, `ZEITLIMIT`, `KEINE_DATEI`. Die Sicherheitsarten (`geraet_unklar`, `geraet_nicht_bereit`, `verweigert`, `abweichung`, `abgleich`) werden nie wiederholt; bei `WIEDERHOLEN` und `ABBRECHEN` bricht der Durchgang ab.
- Standard `STANDARD_POLITIK_MESSEN`: bei Fehler `ABBRECHEN`, Pausenpunkt `ANHALTEN`.
- Zeitlimit je Messung ist Pflicht (das Standard-Zeitlimit zählt nicht).
- Bei `UEBERSPRINGEN` und `ANHALTEN` lässt ein Sicherheitsfehler den Durchgang auf eine Entscheidung warten (`EntscheidungNoetig`, `WARTET_AUF_ENTSCHEIDUNG`); das Gerät bleibt bis dahin belegt, bis das Skript `bestaetige()`/`brich_ab()` wählt oder das `with` verlässt. Der Nutzer hat dies am 2026-12-17 so belassen.
- Nach erschöpften Wiederholungen: Abbruch, `DurchgangFehlgeschlagen`, Benachrichtigung (A6, blockiert nie), dann Aufräumen (Abbrechen, Messfreigabe entziehen, trennen; bei `geraet_unklar` bleibt die Sperre verwaist).

## Begründung
Keine Person bedeutet: nie stehen bleiben mit belegtem Gerät (Plan Abschnitt 4), aber auch nie Sicherheitsfehler übergehen. Die Begrenzung auf überspringbare Arten schließt Plan-Befund 5; die Grenze 2 folgt wörtlich N6. Das Verhalten bei `UEBERSPRINGEN`/`ANHALTEN` wurde vom Nutzer ausdrücklich bestätigt.

## Konsequenzen
- Verhaltensänderung im Skript: `WIEDERHOLEN` und `UEBERSPRINGEN` verhalten sich bei Sicherheitsfehlern anders als zuvor (in `skript.md` vermerkt).
- Benachrichtigung ist keine Schutzschicht (Plan Risiko 7).
- Wirkung des Aufräumpfads am Gerät (Messfreigabe entziehen, verwaiste Sperre) nur im Simulator getestet; Prüfung im Gerätetest C7 (Wiederholgrenze mit harmlosem Vorprüfungsfehler).
