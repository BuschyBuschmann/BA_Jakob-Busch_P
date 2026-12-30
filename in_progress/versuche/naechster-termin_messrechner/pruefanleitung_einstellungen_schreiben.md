# Prüfanleitung Einstellungen setzen, zurücklesen und `.set` speichern (R-090, R-091)

Stand: 2026-12-30, Version 0.4.0. Vertiefung zu `gesamttest_0.4.0.md`, Teil 6 (GT-601 bis GT-605). Deckt die früher ohne Anleitung
geführten Punkte „M7 aus PL-090“ und „M4b 3.1 bis 3.5“ ab. Grundlage: `software/docs/skript.md`, Abschnitte 9 bis 9b;
`in_progress/planung/2026-12-09_PL-090b_m4b-zuruecklesen-set.md`, Abschnitt 3.

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.** Das Schreiben ist nur gegen Simulator und nachgebildete PSV getestet.
Wo „Erwartung unbekannt“ steht, ist das Verhalten der PSV nicht belegt: beobachten und wörtlich notieren.

## Vorbedingungen

- GT-201 erledigt: `ausgang.set` von Hand gesichert, Abgleich fotografiert. Laden ersetzt Messpunkte und 3D-Abgleich.
- Generator aus, Shaker getrennt. PSV gestoppt, kein Dialog offen (außer in ES5 und ES6), keine Messung aktiv.
- Variablen aus `gesamttest_0.4.0.md`, Abschnitt 0.2. Oberfläche:
  `& $PY -m ldv_automation gui --psv --betriebsart trockenlauf --messdaten "$T\daten" --konfig $KON`, „Verbinden“, Reiter „Einstellungen“.
- Abbruch: Laser, Spiegel oder Generator reagieren, oder PSV antwortet nicht mehr.

## Schritte

| ID | Früher | Tun | Erwartung | Eintragen |
|---|---|---|---|---|
| ES1 | M7 | „.set laden“, `$TST`, „Laden“ | Werte wie in PSV: 5000 Hz, 400 Linien, Mittelung komplex 3, Rechteck, Generator aus | Dauer in s |
| ES2 | M7 | Linien und Mittelungszahl ändern, „Einstellungen übernehmen“ | je Feld Soll gleich Ist; PSV zeigt dieselben Werte | Felder mit Abweichung |
| ES3 | M7 | Bandbreite auf eine andere Stufe der Liste ändern, übernehmen | Ist wie Soll; „Von“ und „Bis“ in PSV notieren | Bandbreite, Von, Bis |
| ES4 | 3.1, 3.5 | „Als .set speichern“ nach `$T\vorlagen\gespeichert_com.set`, Zeit stoppen; Datei danach in PSV von Hand laden | Datei entsteht; PSV zeigt dieselben Werte, Messpunkte und Abgleich. Die Oberfläche reagiert während des Speicherns nicht (höchstens 60 s) | Dauer in s, Dateigröße |
| ES5 | 3.1 | Einstellungsdialog in PSV **offen** lassen: übernehmen, danach „Als .set speichern“ nach `gespeichert_dialog.set` | Übernehmen wird mit „gesperrt“ abgelehnt, Hinweis „PSV-Einstellungsdialog ist offen“; Speichern: Erwartung unbekannt | Meldungen wörtlich |
| ES6 | 3.2 | Dialog weiter offen: „Aus PSV zurücklesen“ | Annahme der Software: Lesen scheitert. **Gelingt es, ist die Annahme widerlegt**, die Sperre fällt dann zu früh | gelingt ja/nein |
| ES7 | 3.2 | Dialog schließen, „Aus PSV zurücklesen“ | gelingt, Eingaben wieder frei | – |
| ES8 | 3.3 | `.set` ohne 3D-Abgleich oder mit nur einem Messpunkt laden (falls vorhanden oder in PSV schnell anzulegen) | Erwartung unbekannt: bleiben alter Abgleich und alte Punkte stehen oder werden sie gelöscht? | Punktzahl und Abgleich vorher und nachher |
| ES9 | 3.4 | `.set` mit anderem Messmodus laden (z. B. Zeit), danach `$TST` | erste Datei: Hinweis auf den Modus, FFT-Felder nicht änderbar; danach wieder FFT | Modus in PSV, Meldung |
| ES10 | M7 | Fensterart eines Kanals ändern (z. B. Hanning), übernehmen, zurück auf Rechteck | Soll gleich Ist; Werte in PSV notieren | Fensterparameter |
| ES11 | M7 | Trigger und, falls angeboten, Messbereich des Vibrometers ändern, übernehmen, zurücksetzen | Soll gleich Ist oder „abweichung“ mit eingerastetem Wert; nicht lesbare Felder mit Grund | Felder mit Status |
| ES12 | R-091 | „komplett neu“, Werte übernehmen; im Reiter „Messen“ eine Messung **ohne** Einstellungsdatei als Trockenlauf | Protokoll: `einstellungsdatei.quelle` ist `neu`; `einstellungen_ist` zeigt den PSV-Stand | `Zeig "$T\daten" einstellungsdatei` |

Dauert das Speichern in ES4 länger als etwa 1 s, ist das kein Fehler, aber ein Grund, es später im Hintergrund laufen zu lassen.

## Abschluss

`ausgang.set` in PSV von Hand laden und mit dem Foto vergleichen (GT-606). Ergebnisse ins Protokoll, Teil 6; danach `/laborbuch`.
