# ADR-039: Nachweis-.set standardmäßig sichern

**Datum:** 2026-12-10 · **Status:** angenommen (Nutzerentscheidung vom 2026-12-10)
**Bezug:** R-090 (Messeinstellungen), R-020 (Konfiguration, Protokoll), Befund aus dem Messrechner-Termin 23.11.2026 (Laborbuch `2026-11-23_messrechner-com-trockenlauf`, Abschnitt 3a), Paket A7 (Laborbuch `2026-12-10_A7-kleine-befunde`, Commit ce203a5)

## Kontext
Am Messrechner entstand über die Oberfläche keine Nachweis-.set (Befund 23.11.). Ursache: Der Schlüssel `einstellungen_sichern` existierte nur in der Ablaufkonfiguration (`ablauf/steuerung.py`) mit Standard `False`. Die Messrechner-Konfiguration (`konfig.py`) kannte ihn nicht, und die Oberfläche bot keinen Schalter. Der Schlüssel war damit nie setzbar, die Sicherung blieb aus.

Die Nachweis-.set soll den Stand der PSV-Einstellungen je Messung festhalten, damit eine Messung auch ohne Protokollfelder nachvollziehbar bleibt (vgl. ADR-036, Protokoll-Schema 4 mit Einstellungen und Hinweis zur geladenen .set).

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| A: Standard `False` mit Konfigschalter in `konfig.py` | Kein zusätzlicher Geräteaufruf ohne bewusste Wahl | Schalter ist unsichtbar; der Befund (Schlüssel nie setzbar) bleibt im Alltag bestehen |
| B: Standard `False` mit Schalter in der Oberfläche | Sichtbare, bewusste Wahl je Sitzung | Neue Nutzerführung (eigener Brief nötig); Sicherung hängt weiter von einer Entscheidung ab |
| C: Standard `True` mit Konfigschalter (gewählt) | Nachweis ist per Standard vollständig; abschaltbar | Zusätzlicher Geräteschreibaufruf je Messung; `Settings.Save` am Gerät noch unbestätigt |

## Entscheidung
1. Die Nachweis-.set ist standardmäßig aktiv: `einstellungen_sichern = true` in der Messrechner-Konfiguration (`konfig.py`). Der Schlüssel ist abschaltbar.
2. Je Messung wird nach der Abgleichprüfung `Settings.Save` aufgerufen. Das gilt auch im Trockenlauf.
3. Dateiname: `<nn>_<name>[_v<k>].einstellungen.set`. Dateien werden nie überschrieben; der Suffix `_v<k>` kennzeichnet Wiederholungen.
4. Der Schreibaufruf unterliegt der Richtlinie S9.

## Begründung
Der Befund vom 23.11. zeigte, dass die Sicherung ohne Konfigurationsweg faktisch nicht aktiv war. Option C macht die Sicherung zum Normalfall und lässt sich bei Bedarf abschalten. Der Nutzer hat C ausdrücklich gewählt (2026-12-10). Die Kosten (zusätzlicher Geräteaufruf) sind bekannt und werden unten als Prüfpunkte geführt. Es gibt keine Messung, die den Aufruf am Gerät belegt; die Entscheidung stützt sich auf den Befund und die Konfigurationsstruktur, nicht auf einen Gerätetest.

## Konsequenzen
- **Zusätzlicher Geräteaufruf je Messung** (`Settings.Save`). Die Dauer ist nicht gemessen; in PL-090b (Prüfpunkt 3.5) wird eine GUI-Blockade von bis zu 60 s als möglich genannt, unbelegt.
- **`Settings.Save` am Gerät unbestätigt** (Prüfpunkt 3.1 in PL-090b). Prüfung bei der nächsten Gerätesitzung, nicht als bestanden melden, bevor bestätigt.
- Die Standardwerte unterscheiden sich: Ablaufkonfiguration `False` (`ablauf/steuerung.py`), Messrechner-Konfiguration `true` (`konfig.py`). Eine Angleichung ist nicht Teil von A7 und offen.
- Thesis: Die Nachweis-.set gehört in das Kapitel zur Protokollierung der Einstellungen; Zuordnung in `in_progress/kapitel-map.md` bei Bedarf nachziehen.
