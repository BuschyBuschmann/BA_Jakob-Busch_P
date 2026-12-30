# ADR-060: Scanende erst nach nachgewiesenem Anlauf

**Datum:** 2026-12-29 · **Status:** angenommen im Rahmen des vom Nutzer freigegebenen Gesamtplans; Inhalt dieser ADR vom Nutzer noch nicht gesichtet; Gerätetest offen
**Bezug:** Prüfpunkt M5; ADR-051; R-001, R-081; Paket FINAL-SW-1; Befund aus dem Schlussreview

## Kontext
Ob `ScanEx` blockiert und was `Acquisition.State` direkt danach meldet, ist nicht belegt. Meldet PSV unmittelbar nach dem Aufruf noch „Stopped“, galt der Scan bisher als beendet, und das Recht, ihn zu stoppen, erlosch. Ein danach anlaufender Scan wäre nicht mehr stoppbar gewesen, auch nicht mit Anregung.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Zustand, Messdatei und Anlauffrist als Kriterium | deckt blockierendes und sofort zurückkehrendes `ScanEx` ab | Frist ist eine Annahme |
| feste Wartezeit nach `ScanEx` | einfach | verzögert jeden Scan, ohne Nachweis |
| COM-Ereignisse | direkte Rückmeldung | am Gerät nicht erprobt, neue Schnittstelle |
| bisheriges Verhalten | keine Änderung | Stopprecht kann bei laufendem Scan erlöschen |

## Entscheidung
Ein Scan gilt erst als beendet, wenn nach dem Start ein aktiver Zustand gemeldet wurde oder die Messdatei vorhanden ist und bei gemeldetem „Stopped“ über eine Beruhigungszeit (`scan_ruhe_s`, 2 s, ebenfalls unbelegte Annahme) ihre Größe nicht mehr ändert. Der Nachweis wird schon vor dem Aufruf von `ScanEx` als offen vermerkt, damit auch ein Fehler oder Abbruch im Aufruf das Stopprecht nicht löscht. Bis dahin bleibt das Stopprecht bestehen. Läuft die Frist `scan_anlauf_frist_s` (Standard 10 s, einstellbar 1 bis 600 s) ohne Nachweis ab, sendet die Software `Stop` und wechselt in `GERAET_UNKLAR`.

## Begründung
Fail-closed für beide denkbaren Verhaltensweisen; ein blockierendes `ScanEx` läuft unverändert schnell.

## Konsequenzen
Die 10 s sind nicht belegt; startet PSV langsamer, wird der Scan gestoppt. Beim ersten Scan am Messrechner ohne Anregung ablesen, wie sich Zustand und Datei verhalten, und die Frist danach festlegen.
