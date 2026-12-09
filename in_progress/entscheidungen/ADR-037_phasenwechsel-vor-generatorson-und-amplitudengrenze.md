# ADR-037: Phasenwechsel vor `GeneratorsOn=True` und Amplitudengrenze ohne Standardwert

**Datum:** 2026-12-11 · **Status:** angenommen (Nutzer, 2026-12-11)
**Bezug:** R-092, ADR-035, Plan PL-090 Paket M8, Laborbuch `2026-12-11_R092-M8-generator-sicherheit`, Commit 6e39cc9

## Kontext
Die Probe-Anregung schaltet den Generator des PSV per COM. Ob `Stop` den Generator abschaltet,
ob `Start` ihn einschaltet und ob `GeneratorsOn` dem F6-Schalter entspricht, ist am Gerät nicht
geprüft. Schlägt das Schreiben von `GeneratorsOn=True` fehl oder bleibt es ohne Rückmeldung,
ist der Zustand des Generators unbekannt. Außerdem ist die zulässige Amplitude (O16) offen.

## Betrachtete Alternativen
| Alternative | Vorteile | Nachteile |
|---|---|---|
| A: Phase erst nach erfolgreichem Schreiben auf AUSGABE | Phase entspricht immer dem bestätigten Zustand | Bei Fehlschlag oder Zeitlimit ist unklar, ob der Generator läuft; der Stoppweg dürfte nicht abschalten, weil das Fenster nicht in AUSGABE steht |
| B: Phase vor dem Schreiben auf AUSGABE, Richtlinie lässt `GeneratorsOn=True` auch in AUSGABE zu (nur mit Grenze und freigegebenen Parametern) | Jeder Fehlerpfad läuft durch den Stoppweg (Abschalten, Zurücklesen, Alarm) | Die Richtlinie ist in AUSGABE etwas weiter als in VORBEREITET; Parameter dort gesperrt |
| C: Amplitudengrenze mit Standardwert | sofort nutzbar | Ein erfundener Grenzwert; widerspricht dem Sicherheitsrahmen |

## Entscheidung
B. Die Phase wechselt vor dem Schreiben von `GeneratorsOn=True` auf AUSGABE; S19 lässt True
in AUSGABE nur mit konfigurierter Amplitudengrenze und `ausgabe_bereit` zu, die Generatorparameter
sind in AUSGABE gesperrt. Die Grenze `generator_amplitude_max_v` hat keinen Standardwert; fehlt
sie oder ist ungültig, bleibt die Anregung gesperrt. Sie gilt am zurückgelesenen Ist-Wert für
Amplitude plus |Offset| (das Strengere, bis O16 anders entscheidet).

## Begründung
Beleg sind der Opus-Review von M8 und die Gegenproben im Simulator: Ein gescheiterter
Schreibaufruf oder ein unterbrochenes Warten ließ den Generator an, ohne dass FEHLER oder Alarm
folgten, solange das Fenster nach dem Fehler geschlossen wurde. Mit B bleibt das Fenster offen,
bis das Abschalten bestätigt ist. Ob der PSV beim Schreiben der Parameter selbst einschaltet,
ist unbelegt (O15 5.2); die Annahme „unbekannt = an“ ist daher die sichere.

## Konsequenzen
- Software: `ablauf/anregung.py` (Zustandsmaschine, Stoppweg), `richtlinie.py` S18–S21, Konfigschlüssel
  `generator_amplitude_max_v` (JSON; Katalogbegriff `generator.amplitude_max_v`).
- Am Gerät offen (nie als bestanden melden): Wirkung von `Stop`/`Start`/`GeneratorsOn`,
  stilles Begrenzen des Offsets, Signalform-ProgIDs; O16 (Amplitude allein oder + Offset) und Laserregeln.
- Thesis: Sicherheitskonzept der Anregung (Zustandsmaschine, fail-closed, Stoppweg).
