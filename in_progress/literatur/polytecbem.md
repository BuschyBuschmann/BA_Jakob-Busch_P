# Literaturnotiz: polytecbem

**Bibliografie:** Polytec GmbH, „Basic Engine Manual (Windows-Hilfedatei, CHM)“, ohne Jahr und Version. Original: `Input/literatur/polytec/Windows Hilfedateien/Basic Engine Manual.chm`, SHA-256 `87bddc36752e4374b2565ac13d546a1356eb8f36243a136d2058966ad615c33a` (am 2026-12-17 mit README abgeglichen).

**Prüfstand:** volltext (teilweise). Gelesen 2026-12-17 im Textauszug `in_progress/analysen/polytec-chm-text/basic-engine-manual/`. Der Textauszug ist Herstellerinhalt und nicht zur wörtlichen Übernahme gedacht; zitiert wird die Original-CHM nach Themendatei (keine Seitenzahlen).

## Befunde zu Prüfauftrag LIT-CHM

**(a) Early Binding und Cast**
- Belegt: `_Konzept/Access_to_Interfaces.md`, Abschnitt „Early Binding and Late Binding“: Die Beispiele nutzen Early Binding; bei Early Binding werden Variablen zur Compilezeit ausgewertet, ein nicht freigegebener Member führt zu einem Compilerfehler. Bei Late Binding (Variable als Object oder Variant) erfolgt die Interface-Abfrage durch die Scripting-Laufzeit. Wörtlich: „Nevertheless, we recommend to use early binding in all cases.“
- Belegt: `_Konzept/Using_Object_Variables.md` definiert Early Binding (konkreter Objekttyp) und Late Binding (generischer Typ Object).
- Belegt: `_Konzept/Access_to_Interfaces.md`, Abschnitt „Cast to the Default Interface“: Liefert eine Methode oder Property eine ältere Interface-Version, wird auf das Default-Interface gecastet (VB implizit, C# explizit mit dem Cast-Operator).
- Nicht belegt: ein konkretes Laufzeitverhalten von Late Binding bei fehlendem Member (Fehlercode, Ausnahmetyp).

**(b) AcquisitionInstance im Desktop-Modus**
- Belegt: `PSV/AcquisitionInstance.md`, Abschnitt „Remarks“: „This object is not available for VibSoft and for desktop versions of PSV.“
- Ergänzend im Handbuch (Software Handbuch PSV, Abschnitt 2.5 „Modi in der Software“): „In der Desktop-Version der PSV-Software ist die Datenerfassung nicht verfügbar.“ Dieser Satz steht im Originalhandbuch `Input/literatur/polytec/Handbücher/Software Handbuch PSV.pdf`, nicht im CHM-Auszug.

**(c) Fehlercodes und Sharing Violation**
- Sharing Violation belegt in `_Konzept/Opening_and_Closing_Files.md`: Eine Datei darf nicht gleichzeitig mehrfach geöffnet werden (über Polytec File Access, Scripting von PolyFile oder PSV/VibSoft), „because this results in a sharing violation“. Das steht im Konzept der Basic Engine Manual und ist identisch in der Polytec-File-Access-Hilfe.
- Nicht belegt: numerische Fehlercodes (HRESULT o. Ä.) und eine Fehlerbehandlung für diesen Fall.

**(d) Registrierung mit `/regserver`**
- Nicht belegt im Textauszug dieser CHM (Suche ohne Treffer). Die übrigen Hilfedateien in `Input/literatur/polytec/Windows Hilfedateien/` (Psv_deu.chm, PsvMsa_deu.chm u. a.) liegen nicht als Text vor. Auf dem Rechner ist kein CHM-Extraktor installiert, daher nicht durchsucht.
- Die Release Notes 10.4 liegen nicht im Repo (siehe `leseliste.md`).

**(e) Python-Beispiele**
- In dieser CHM keine Python-Beispiele gefunden (Suche im Textauszug ohne Treffer). Beispiele in VB/WinWrap Basic.

## Kernaussagen mit Fundstelle (für Thesis-Zwecke)
- Early Binding wird vom Hersteller empfohlen (Access_to_Interfaces.md).
- Das Default-Interface ist der vom Hersteller empfohlene Zugriffsweg bei veralteten Interface-Versionen (Access_to_Interfaces.md).
- Die AcquisitionInstance ist nach Herstellerangabe nicht für die Desktop-Version verfügbar (PSV/AcquisitionInstance.md, Remarks).

## Bezug zur Arbeit
Software-Entwurf der COM-Anbindung (Ablauf G): Bindung (Early/Late), Zugriff auf die Datenerfassung nur über die Acquisition-Instanz, Mehrfachöffnung derselben Datei (Sharing Violation).

## Grenzen der Quelle
- Herstellerdokumentation ohne Version, Datum und Seitenzahlen.
- Textauszug nur teilweise gelesen; der übrige Umfang (rund 4 400 Themen) ist nicht geprüft.
- Die Aussagen beziehen sich auf die Hilfe, nicht auf das Laufzeitverhalten der installierten PSV-Version. Am Messrechner nicht getestet.
