# ADR-057: Hinweis zur Fensterfunktion je Dateikanal in der Annahmenbildung

**Datum:** 2026-12-29 · **Status:** angenommen (Nutzerentscheide 27.–29.12., ADR-Anlage 29.12.)
**Bezug:** FG-08 (Fensterreihenfolge Messprotokoll, Beispieldatei per SHA-256, `fenster_nutzer`, unbekannt), REV-INT MINOR 1, REV-KORR-INT MINOR 1/2, KORR-INT-2

## Kontext
Der Leser des Messprotokolls (`lies_protokollangaben`) kannte die Dateikanäle nicht und meldete „keine Fensterfunktion“ nur bei völlig fehlenden Codes. Einzeln fehlende oder nicht zuordenbare Kanäle (z. B. „Vib 1“/„Vib 2“, Code 99, `fensterfunktion=None`) blieben stumm; zudem konnte der Hinweistext „Fenster unbekannt“ dem Endergebnis widersprechen, wenn die Beispieldatei-SHA oder `fenster_nutzer` das Fenster danach festlegte.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| Hinweis im Leser (bisher) | zentral beim Lesen | Leser kennt Dateikanäle nicht, Hinweis nur bei Totalausfall |
| Hinweis in `annahmen_aus_messung` je Dateikanal (gewählt) | kennt Kanäle und Endergebnis, nennt die betroffenen Kanäle | Hinweis wandert in `Dateiangaben.hinweise` |

## Entscheidung
Der Leser liefert nur noch Ablehnungsgründe. `annahmen_aus_messung` meldet für jeden Dateikanal, für den das passende Protokoll keinen bekannten Code nennt, den Hinweis „Messprotokoll nennt für diese Dateikanäle keine bekannte Fensterfunktion …: <Kanäle>“; bei verschiedenen Codes „… verschiedene Fensterfunktionen, die Zuordnung ist nicht eindeutig: <Kanäle>“. Der Text bezieht sich nur auf das Protokoll, nicht auf das Endergebnis.

## Begründung
Der Hinweis gehört dorthin, wo Kanäle und Endergebnis bekannt sind. Reviews: alle Fälle nachgerechnet, Mutationen rot, kein Widerspruch im Export.

## Konsequenzen
Der Hinweis erscheint im Annahmensatz und damit im Export (`dateiangaben.hinweise`), nicht mehr mit Dateinamenangabe. `fenster_nutzer` bleibt nur in `lade_svd` erreichbar (Nutzerentscheid 27.12.). Am Gerät ist die tatsächliche Form des Protokolls echter Messungen offen.
