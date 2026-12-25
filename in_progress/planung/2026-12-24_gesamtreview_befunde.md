# Gesamtreview der Software, 2026-12-24 (Zusammenfassung der Befunde)

**Status (2026-12-25):** abgeschlossen bis auf: REV-INT (Integrationsblick) nicht gestartet; GUI #11 und #13, GUI-Nitpick „Speichern scheitert, weil Datei existiert“, MINOR A (Farbleiste verdeckt Zeichenerklärung bei kleinen Fenstern), FG-08-Fragen N1 und N3, Stufe-2-Export, n_d-Text in P-11/Oberfläche, M5 (Gerätehypothese, Prüfpunkt vor dem ersten Gerätetest) offen. Korrekturen und Nutzerentscheide: Laborbuch `2026-12-25_gesamtreview-software`. Nichts am Gerät bestätigt.

Stand: HEAD f2109f2. Drei unabhängige Reviews (Modell opus laut Nutzerfreigabe), nur lesend, nichts geändert. Alle Reproduktionen liefen gegen Simulator, COM-Attrappe oder Beispieldatei, **nie am Gerät**. Ergebnis aller drei: NACHARBEIT NÖTIG, kein BLOCKER. Die vollständigen Berichte liegen nur im Sitzungsverlauf; hier die Kurzfassung.

## Skriptanbindung (REV-SKRIPT)
Sicherheitsentscheide eingehalten: Whitelist ohne Umgehung gefunden, Laser/Messpunkt nie gesetzt, Grenze ohne Wert im Repo, zehn Bedingungen, Probe gesperrt, keine Adressen.

| # | Schwere | Kern |
|---|---|---|
| M1 | MAJOR | Zu langsamer, aber zurückgekehrter Geräteaufruf gilt als Hänger, Nachlauf entfällt, Generator bleibt an (berührt K-U2b, Nutzerentscheid) |
| M2 | MAJOR | Nach „Gerät verloren“ im Nachlauf startet die nächste Messung noch einen Scan mit Anregung |
| M3 | MAJOR | Gerätetausch nach GERAET_UNKLAR hebt die Betriebssperre auf (ADR-033) |
| M4 | MAJOR | Ende des `with` wartet nur 20 s; wirkt Stop nicht, bleibt der Generator an |
| M5 | MAJOR (Hypothese) | Meldet State nach ScanEx noch „Stopped“, erlischt das Stop-Recht; nur am Gerät klärbar |
| m1–m7 | MINOR | kein Stop nach fehlgeschlagenem ScanEx ohne Anregung; Settings.Save zwischen Rücklesung und ScanEx; `fft.linien` ohne Obergrenze; ungültiges Unicode im Namen; Warteschlangendatei-Fehlerklassen; drei Sicherungen ohne Mutationstest; Hash-Doku |
| n | NITPICK | fünf Doku-Abweichungen in `skript.md`/Docstring |

## Auswertung (REV-AUSW)
Formeln und Referenzfälle korrekt; Golden-File-Test ist keine Tautologie.

| # | Schwere | Kern |
|---|---|---|
| 1 | MAJOR | Mittelungsanzahl wird aus der Datei gelesen, aber nie an `Annahmen.n_d` übergeben (immer 7); betrifft ε, σ_Phase, Gewicht, Export-Konvention |
| 2 | MAJOR | P-10 meldet für jede Datei „alle Punkte gültig, bestätigt“, `feld_04` wird gelesen, aber nicht ausgewertet |
| 3 | MAJOR | `w_rbw=1` (Rechteck) gilt für jede Datei als „bestätigt“; bei Hann-Fenster +22,5 % im Bandeffektivwert |
| 4–9 | MINOR/NIT | σ ohne B-1 reihenfolgeabhängig; Auto-MAC bei NaN; Widerspruch Linien/Δf nur auf Konsole; Testlücken (drei Mutationen unbemerkt); quadratischer Speicher bei `kleinster_abstand`; fester Text „Δf 0,625 Hz“ |

Hinweis: Betroffene Größen (ε, σ_Phase, Gewicht) werden derzeit weder angezeigt noch exportiert; Frequenz, ζ und MAC sind für n_d ≥ 2 nicht betroffen.

## Oberfläche und Darstellung (REV-GUI)
Startdialog `MESSEN`, Hintergrundjobs, Animation/KS, Export-Überschreibschutz ohne Befund.

| # | Schwere | Kern |
|---|---|---|
| 1 | MAJOR | Gelesener PSV-Stand bleibt nach Trennen/Neuverbinden als „Ist“ stehen |
| 2 | MAJOR | Sackgasse „PSV-Einstellungsdialog offen“: Zurücklesen löst die Sperre nicht (Nutzerentscheid) |
| 3 | MAJOR | Schließen-Dialog: „Speichern“ wirkungslos außerhalb des Reiters „Messen“ |
| 4 | MAJOR | Export/Bild kann bei Messungswechsel während des Dialogs die falsche Messung treffen |
| 5 | MAJOR | Änderung nur am Dateinamen gilt nicht als ungespeichert |
| 6–16 | MINOR/NIT | Schließen im Pausenpunkt ohne Hinweis auf Sperre; Spaltennamen x,y,z im lokalen KS; Zeitlimit auf ganze Sekunden gerundet; `1_000` akzeptiert; irreführender Kopftext nach Zurücklesen; PSV-Prozessprüfung im GUI-Thread; Alarm im Reiter Einstellungen ohne Signal; Phase um ±180° verschwindet; Texte/Docstring |

## Offene Entscheidungen
M1 (Stop nach „zu langsam, aber zurückgekehrt“), M3 (Sperre über Gerätetausch erhalten), GUI #2 (Dialogsperre beim Zurücklesen), GUI #6 (Schließen im Pausenpunkt), n_d je Mittelungsart und `feld_04` (Fachfrage an `strukturdynamik-experte`).

## Nicht geprüft
Echte PSV, Windows-Zweige, Rendering am echten Display, Hoch-DPI, Outlook; mehrere Dateien wurden nur in Teilen gelesen (siehe Berichte). Kein Befund heißt dort keine Freigabe.
