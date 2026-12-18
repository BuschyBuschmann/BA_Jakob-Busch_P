# ADR-042: Freischaltmodell für echte Messungen aus dem Skript (Freigabe-Objekt je Messreihe)

**Datum:** 2026-12-16 · **Status:** angenommen (Rahmen N6: Nutzerentscheidung vom 2026-12-03; Umsetzung A5-1/A5-2 nach Plan A5). Nur im Simulator getestet, am Gerät nicht bestätigt (C7 offen). Eine ausdrückliche Planfreigabe ist im Repo nicht gesondert protokolliert.
**Bezug:** R-081 (Rahmen N6), R-080, O13, SK-3 (`in_progress/analysen/2026-12-01_SK-3_sicherheitskonzept-skript-messen.md`, Varianten V1 bis V4), Plan `in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` (Abschnitt 2), ADR-016, ADR-033, `software/docs/skript.md` Abschnitt 13, Prüfanleitung `software/docs/pruefanleitung_skript_messen.md`, Commit 25f8e34 (A5-1)

## Kontext
R-081 verlangt, dass ein Skript eine echte Messung ohne Startdialog und ohne anwesende Person starten kann (auch über Nacht). Vor A5 war die einzige Sperre `MessenGesperrt` bei echtem Gerät; ein Weg nach `Betriebsart.MESSEN` fehlte im Skript. Die Nutzerentscheidungen N6 (2026-12-03) legen den Rahmen fest: Freigabe je Warteschlange (Messreihe), Trockenlauf nur der ersten Messung, Warteschlange während der Messung änderbar, bei `git_dirty` gesperrt, jeder mit Zugang zum Messrechner darf Skripte nutzen, Verantwortung für den Aufbau beim Prüfling. Gegen Anwesenheit einer Person spricht R-081 selbst.

## Betrachtete Alternativen
Aus SK-3 (Abschnitt 3):

| Alternative | Vorteile | Nachteile |
|---|---|---|
| V1 Freigabe-Objekt im Skript | klein bis mittel im Aufwand, gut bedienbar, schützt gegen Versehen und Verwechslung, dokumentiert Verantwortung | Freigabe hängt am Skript, nicht am Messrechner; kopierte Skripte tragen sie mit; Restrisiko hoch bei fremdem Skript (G8) |
| V2 V1 plus Schalter in der Konfigurationsdatei des Messrechners mit Ablaufdatum | bindet die Erlaubnis an Rechner und Zeitraum, besser gegen fremdes Skript | mittel im Aufwand (neue Schlüssel in `konfig.py`); Gültigkeitsdauer und verantwortliche Person offen (SK-3 F6); widerspricht N6 „jeder mit Zugang darf Skripte nutzen“ |
| V3 verschärfte Freischaltbedingungen nur für den Skriptweg (Trockenlauf aller Messungen, Generator je Messung, Warteschlange gesperrt, `git_dirty` sperrt, Wiederholungen begrenzt) | hohe Schutzwirkung | mittel bis groß; Trockenlauf aller Messungen und gesperrte Warteschlange widersprechen N6 und R-016 |
| V4 einmalige Freischaltung durch eine Person an der Konsole je Sitzung | hoch gegen fremdes Skript und Verwechslung | verlangt eine Person zu Beginn; mit R-081 („ohne dass eine Person `MESSEN` eingibt“) fraglich (SK-3 F5) |

## Entscheidung
V1 mit den Teilen von V3, die N6 zulässt (SK-3 empfahl V2 plus V3, Entwurf, nicht entschieden):
- Pflicht-Freigabe-Objekt `SkriptFreigabe(aufbau_geprueft=True, bemerkung=None)` für `messen(freigabe=...)` gegen die echte PSV; kein Standardwert, nur `True` gültig, `bemerkung` höchstens 500 Zeichen. Ohne Objekt: `MessenGesperrt`, nichts wird gestartet.
- Die Freigabe gilt für **einen** Durchgang und erlischt bei Durchgangsende, beim Laden oder Zurücksetzen der Warteschlange und bei jeder Änderung der ersten Messung.
- **Kein Konfigurationsschalter** (V2 verworfen) und **keine Eingabe an der Konsole** (V4 verworfen).
- Freischaltbedingungen, jede einzeln mit Text, zweimal geprüft (sofort in `Sitzung`, erneut im Geräte-Thread): Verbindung, Gerät gestoppt, `SuppressMessagesForAutomation`, Git-Hash bekannt und `git_dirty is False` (unbekannt sperrt), Messdaten-Ordner geeignet, Betriebssperre gehalten, keine Probe, kein Durchgang, Trockenlauf der unveränderten ersten Messung.
- Je Messung vor dem Scan: Zieldatei neu, Zeitlimit Pflicht (siehe ADR-043), Generatorprüfung (ADR-044).
- Protokoll: optionales Feld `skript_freigabe` (ADR-036-Muster, `schema_version` bleibt 4).

## Begründung
N6 schließt V2 (jeder mit Zugang darf Skripte nutzen), V4 (keine Person) und die Teile von V3 aus, die den Trockenlauf aller Messungen oder eine gesperrte Warteschlange verlangen. Das Freigabe-Objekt ist die kleinste Lösung, die „ohne Objekt keine Messung“ erzwingt und die Verantwortung im Protokoll festhält. Die Zweitprüfung im Geräte-Thread folgt ADR-016 und deckt Änderungen zwischen Prüfung und Start ab. Die `git_dirty`-Sperre folgt N6 (SK-3 Bedingung d).

## Konsequenzen
- Schutz nur gegen Versehen, nicht gegen Absicht: `s.sitzung` oder `Sitzung.starte(messen_bestaetigt=True)` umgehen die Hülle (SK-3 B5); so in `skript.md` Abschnitt 8 dokumentiert.
- Ist der Git-Stand am Messrechner unbekannt, ist jede Skript-Messung gesperrt (gewollt; am Gerät zu prüfen).
- Gerätewechsel TROCKENLAUF nach MESSEN unter gehaltener Sperre sowie Zweitprüfung sind nur am Gerät prüfbar (Prüfanleitung, Gerätetest C7). Bis zur Bestätigung durch den Nutzer nie als bestanden melden.
- Thesis: Sicherheitskonzept der Automatisierung (Kapitelzuordnung nicht in diesem Paket angepasst).
