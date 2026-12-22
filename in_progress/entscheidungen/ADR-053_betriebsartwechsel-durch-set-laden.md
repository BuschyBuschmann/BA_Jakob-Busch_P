# ADR-053: Betriebsartwechsel durch `lade_set_datei` (NUR_LESEN nach TROCKENLAUF, Sitzung bleibt dort)

**Datum:** 2026-12-21 · **Status:** angenommen (Nutzerentscheidungen 2026-12-21: automatischer Wechsel; Rückkehr V1; Verlust des Merkers nur dokumentieren). Nur im Simulator und mit Attrappen getestet; am Gerät nicht bestätigt.
**Bezug:** R-090, R-091, ADR-033, ADR-036, ADR-052, S-33, Paket SET-PLAN-1/SET-UMS-1 (`in_progress/planung/2026-12-21_SET-PLAN-1_set-laden-und-anzeigen.md`), `software/docs/skript.md` Abschnitt 9b

## Kontext
Der Nutzer will im Skript eine Einstellungsdatei (`.set`) über das Gerät laden und die Parameter kurz ausgegeben bekommen. Das Laden ändert PSV-Einstellungen, Messpunkte und 3D-Abgleich und ist nur mit Schreibzugriff möglich (Richtlinie S2: ab TROCKENLAUF). Ein Skript kann aber in NUR_LESEN öffnen. Der Wechsel geht innerhalb der geöffneten Sitzung über den vorhandenen Weg von `trockenlauf()` (`_stelle_betriebsart`), die Betriebssperre bleibt dabei gehalten.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| A: in NUR_LESEN ablehnen mit Hinweis (wie `setze_einstellungen`) | NUR_LESEN schützt weiter vor Schreibzugriffen | Skripte scheitern an der Betriebsart |
| B: automatisch nach TROCKENLAUF wechseln und dort bleiben (gewählt, „V1“) | ein Wechsel, wenige COM-Zyklen am Gerät, Merker `_geladene_set` bleibt bis zum nächsten Wechsel, entspricht `trockenlauf()` | Schreibsperre von NUR_LESEN entfällt für den Rest der Sitzung |
| C: wechseln und zurückkehren (V2 immer, V3 nur nach Fehlschlag) | Schreibfenster nur für das Laden | der Rückwechsel löscht `_geladene_set` und den Gerätestand, zweiter Trenn-/Verbindungszyklus an der echten PSV, Verhalten (V3) schwer erklärbar |
| D: Wechsel nur mit ausdrücklichem Parameter | bewusste Entscheidung im Skript | zusätzlicher Parameter, Skripte scheitern ohne ihn |

## Entscheidung
`SkriptSitzung.lade_set_datei` wechselt **nur aus NUR_LESEN** selbst nach TROCKENLAUF und die Sitzung **bleibt danach in TROCKENLAUF** (V1). Es gibt keinen Wechsel in SIMULATOR, TROCKENLAUF und MESSEN, nie einen nach MESSEN. Vor dem Wechsel werden geprüft: kein Durchgang, keine Probe-Anregung, Gerätezustand nicht unklar, Verbindung vorhanden, der beim Verbinden gemeldete Gerätezustand ist bekannt und „gestoppt“ (Wechsel nur bei bekanntem Zustand GESTOPPT; unbekannt wird verweigert, fail-closed); sonst bleibt die Betriebsart unverändert. Scheitert der Wechsel, wird die ursprüngliche Betriebsart wiederhergestellt (die Sitzung bleibt nie ohne Gerät stehen, sonst laute Meldung mit dem tatsächlichen Zustand). Whitelist und `NIE_KATALOG` bleiben unverändert; der Aufruf setzt keinen Laser, keinen Messpunkt und schaltet keinen Generator. Ergebnis und Ausgabe nennen den Wechsel (`gewechselt`, `betriebsart_vorher/nachher`, Hinweiszeile). Der Verlust des Merkers „zuletzt geladene .set“ (ADR-036) bei jedem späteren Betriebsartwechsel wird nur dokumentiert und mit einem Charakterisierungstest festgehalten, nicht behoben.

## Begründung
Nutzer: Skripte sollen nicht an der Betriebsart scheitern; der Wechsel entspricht dem bestehenden Verhalten von `trockenlauf()`. V1 vernichtet keinen Zustand und erzeugt die geringste Zahl an Trenn-/Verbindungszyklen an der echten PSV. Die Betriebssperre (SK-2) bleibt über den Wechsel gehalten, ein anderer Prozess kann nicht dazwischen einsteigen.

## Konsequenzen
- NUR_LESEN schützt nicht mehr vor dem Laden einer `.set`, nur noch vor dem Scan; nach dem Aufruf sind Schreibzugriffe (S2 bis S5, S9) in der Sitzung erlaubt, ein späteres `setze_einstellungen` wird nicht mehr abgelehnt.
- Der Vorabzustand „gestoppt“ stammt vom Verbinden und kann veraltet sein (Sperre eher zu streng, bewusst fail-closed: auch ein unbekannter Zustand verweigert den Wechsel); maßgeblich bleibt die Prüfung im Geräte-Thread vor `Settings.Load`.
- Messungen ohne eigene `.set` laufen mit dem geladenen Stand; nach einem folgenden Betriebsartwechsel fehlt im Messprotokoll der Hinweis darauf (ADR-036), obwohl PSV den Stand behält.
- Am Gerät unbestätigt: Wechsel NUR_LESEN nach TROCKENLAUF unter realer PSV, `Settings.Load`, Dauer (Zeitlimit 300 s ist eine unbelegte Annahme), Generatorzustand nach dem Laden. Prüfzeilen 1, 1a bis 1c, 2 bis 8 in `software/docs/pruefanleitung_skript_messen.md`; nie als bestanden melden, bevor der Nutzer ihn bestätigt.
