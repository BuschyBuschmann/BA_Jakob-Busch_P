# Literaturnotiz: polytecpfa

**Bibliografie:** Polytec GmbH, „Polytec File Access – Object Model Reference (Windows-Hilfedatei, CHM)“, ohne Jahr und Version. Original: `Input/literatur/polytec/Windows Hilfedateien/Polytec File Access_Object Model Reference.chm`, SHA-256 `a6333106b9e8ae282e5ff6e94f78e0e81e85dd88104432b5ff81cab04e230fad` (am 2026-12-17 mit README abgeglichen).

**Prüfstand:** volltext (teilweise). Gelesen 2026-12-17 im Textauszug `in_progress/analysen/polytec-chm-text/polytec-file-access/`. Zitiert wird die Original-CHM nach Themendatei (keine Seitenzahlen).

## Befunde zu Prüfauftrag LIT-CHM

**(a) Early Binding und Cast**
- Belegt: `_Konzept/Access_to_Interfaces.md`, Abschnitt „Early Binding and Late Binding“ (gleiche Aussage wie in der Basic Engine Manual): „Nevertheless, we recommend to use early binding in all cases.“
- Belegt: `_Konzept/Access_to_Interfaces.md`, Abschnitt zum Cast auf das Default-Interface: Bei älteren Interface-Versionen wird auf das Default-Interface gecastet (C# explizit).
- Nicht belegt: Laufzeitverhalten von Late Binding bei fehlendem Member.

**(b) AcquisitionInstance im Desktop-Modus**
- Nicht Thema dieser Hilfe. PFA beschreibt den Dateizugriff (PolyFile), nicht die Datenerfassung. Die Aussage steht in der Basic Engine Manual (`PSV/AcquisitionInstance.md`, Remarks), siehe `polytecbem.md`.

**(c) Fehlercodes und Sharing Violation**
- Belegt: `_Konzept/Opening_and_Closing_Files.md`: „You cannot open a file more than once at the same time (by Polytec File Access or by scripting PolyFile or by MPV/PSV/VibSoft) because this results in a sharing violation.“ Ein PolyFile-Objekt öffnet genau eine Datei; das Schließen erfolgt über Close oder durch Löschen des Objekts.
- Nicht belegt: numerische Fehlercodes.

**(d) Registrierung mit `/regserver`**
- Nicht belegt in dieser CHM (Suche im Textauszug ohne Treffer). Release Notes 10.4 liegen nicht im Repo (siehe `leseliste.md`).

**(e) Python-Beispiele**
- Belegt: `_Konzept/Examples.md`, Abschnitt „Python“: Ordner `Examples\Python` der Installation mit `band_average.py` (Min., Max., Mittel- und geometrischer Mittelwert der Frequenzbänder eines Scanfiles) und weiteren Skripten (z. B. `calculate_fft.py`, `Enums.py`, zusammengeführt über `examples`). Installation laut Text mit `pip install -U numpy pywin32 pillow matplotlib`. Die Beispiele greifen auf Dateien zu, nicht auf die Datenerfassung über COM.
- Bewertung: Die Beispiele zeigen Python mit COM-Enums und pywin32 für Dateizugriff. Sie belegen keine Steuerung der PSV-Datenerfassung aus Python.

## Kernaussagen mit Fundstelle
- Mehrfaches Öffnen derselben Datei führt zu einer Sharing Violation (`Opening_and_Closing_Files.md`).
- Early Binding wird vom Hersteller empfohlen (`Access_to_Interfaces.md`).
- Python-Beispiele für Dateizugriff existieren; sie sind nach Herstellerangabe Teil der PFA-Installation (`Examples.md`).

## Grenzen der Quelle
- Herstellerdokumentation ohne Version, Datum und Seitenzahlen. Die Ordnerangabe „Polytec File Access 5.6“ stammt aus Schulungsfolie 11.2, nicht aus der CHM.
- Python-Beispiele nicht ausgeführt. Am Messrechner nicht getestet.
