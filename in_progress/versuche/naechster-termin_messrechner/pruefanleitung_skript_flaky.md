# Kurzprüfung Skriptanbindung nach Korrektur K-FLAKY (R-080, ADR-032/033, AN-FLAKY)

> **Gültig für Version 0.4.0** (angepasst 2026-12-30). Vertiefung zu GT-308. Die Korrektur K-FLAKY ist in 0.4.0 enthalten. Installation, Variablen (`$PY`, `$ARB`, `$T`, `$S`, `$KON`, `$REF`) und Reihenfolge stehen in `gesamttest_0.4.0.md`, Abschnitt 0; Ergebnisse kommen in `protokoll_gesamttest_0.4.0.md`.

Stand 2026-12-04. Geändert ist nur `skript.py`: Der Beantwortungsmerker von `Durchgang.warte` hängt
jetzt an der Identität des Wartezustands (Messung + Versuch bzw. Pausenpunkt), nicht mehr am
Ereigniszähler. Zuvor konnten `bei_fehler`/`bei_pausenpunkt` im Thread-Betrieb ausnahmsweise
zweimal laufen. Es wird **nicht** gemessen; Sicherheitsrahmen, Vorbereitung und Variablen wie in
`pruefanleitung_skript.md`. Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat
(danach `/laborbuch`). Abweichung: Meldung, Rückgabewert und Uhrzeit notieren, nichts ändern.

Version 0.4.0 installiert (GT-006), dann die vier Punkte
aus `pruefanleitung_skript.md` erneut ausführen. Ausschlaggebend ist jeweils, was **zusätzlich**
zur dortigen Erwartung gilt:

| Nr. | Befehl (siehe Hauptanleitung) | Zusätzliche Erwartung | Ist | OK |
|---|---|---|---|---|
| FL1 | SK14 (`--modus trockenlauf`, Pausenpunkt `bestaetigen`) | Rückgabewert 0; im `durchgang.ereignisse.jsonl` **kein** `befehl_verworfen` | | |
| FL2 | SK17 (`--pausenpunkt fragen`), erster Lauf mit ENTER | „ENTER zum Bestaetigen“ erscheint **genau einmal** je Pausenpunkt; kein `befehl_verworfen` | | |
| FL3 | SK18 (a), (b), (c) (Fehlerprobe) | (b) und (c): je Fehler genau eine `fehlerentscheidung`-Zeile; (a) `ANHALTEN`: keine Entscheidung, eine Zeile nur durch den Aufräum-Abbruch möglich (nicht belegt, nur notieren); in allen: kein `befehl_verworfen`; `sperre` danach „Frei.“ | | |
| FL4 | SK16 (`--pausenpunkt anhalten`) | unverändert: Rückgabewert 1, nach `Skript_Mitte` „Angehalten: pausenpunkt …“ | | |

Prüfen z. B. mit `Select-String -Path "$($D.FullName)\durchgang.ereignisse.jsonl" -Pattern befehl_verworfen`
(Erwartung: keine Treffer) und `-Pattern fehlerentscheidung` (Anzahl = Zahl der Fehler).
Hängt ein Lauf in einem Wartezustand (keine Antwort mehr), ist das ein Befund: Rückgabewert
und letzte Zeilen der Ereignisdatei sichern, Lauf mit Strg+C beenden, danach SK22/SK24.
