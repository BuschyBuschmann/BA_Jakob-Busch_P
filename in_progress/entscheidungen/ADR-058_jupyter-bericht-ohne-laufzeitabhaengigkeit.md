# ADR-058: Bericht als Jupyter-Notebook ohne neue Laufzeitabhängigkeit

**Datum:** 2026-12-29 · **Status:** angenommen im Rahmen des vom Nutzer freigegebenen Gesamtplans (R-074 vom Nutzer gewählt); Inhalt dieser ADR vom Nutzer noch nicht gesichtet; Gerätetest offen
**Bezug:** R-074, R-079, R-055; Pakete FINAL-R074-PLAN, FINAL-R074-a, FINAL-SW-2; FG-09

## Kontext
Zu einer Messung soll ohne Handarbeit ein ausführbares Notebook entstehen (Spektren, FRF, Kennwerte, Schwingformen, Annahmen). Der Messrechner wird offline über ein Wheelhouse installiert und hat kein Jupyter.

## Betrachtete Alternativen
| Thema | Gewählt | Alternative und Grund dagegen |
|---|---|---|
| Erzeugung | JSON (nbformat 4.5) mit der Standardbibliothek; `nbformat`, `nbclient`, `ipykernel` nur in der Gruppe `dev` | `nbformat`/`nbclient` zur Laufzeit: vergrößert Lockfile und Wheelhouse |
| Ausgaben | Zellen werden beim Erzeugen ausgeführt, Text und PNG eingebettet | leere Vorlage: am Messrechner ohne Ergebnis |
| Zellinhalt | kurze Aufrufe von Paketfunktionen | ausgeschriebener Rechen- und Zeichencode: Kopien, die veralten |
| Auslösung | Knopf „Bericht …“, Befehl `bericht`, Skriptfunktion | Automatik der Oberfläche nach jeder Messung: rund 15 bis 20 s Rechnung und rund 650 MiB neben der laufenden PSV, zusätzliche Zustandslogik am Messweg |
| Ansehen am Messrechner | Notebook auf einem Rechner mit Jupyter oder VS Code öffnen | zusätzliche HTML-Datei: weiterer ungetesteter Code, später ergänzbar |

## Entscheidung
Das Paket `ldv_automation.bericht` baut, führt aus und schreibt das Notebook. Fremddaten stehen im erzeugten Code nur als `repr()`-Literal. Berichte heißen `<Messdatei>_bericht.ipynb`, liegen neben der Messdatei und werden nie überschrieben (`_2`, `_3` …). Das Paket liegt in der Schichtung über Auswertung und Darstellung; Messweg und Exportformate bleiben unberührt.

## Begründung
Gleicher Zellcode für eingebettete und spätere Ausgaben, keine Änderung an der Offline-Installation, kein Eingriff in den Messweg.

## Konsequenzen
Erneutes Ausführen verlangt dieselbe Paketversion und die Messdatei (SHA-256 wird geprüft). Laufzeit und Speicher am Messrechner sind nicht gemessen. Die Schwingformen sind auf die höchsten Spitzen begrenzt.
