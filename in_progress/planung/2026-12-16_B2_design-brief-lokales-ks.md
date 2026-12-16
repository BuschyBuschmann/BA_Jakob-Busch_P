# Design-Brief B2: Lokales Koordinatensystem im Reiter „Auswerten“ (R-070)

Stand: 2026-12-16 · Status: FREIGEGEBEN vom Nutzer am 2026-12-16 (umgesetzt, Commit c7adfd0) · Erstellt vom `ui-designer`.
Basis: FG-06, Plan `2026-12-16_B2_plan-lokales-ks.md`, Designsystem aus B1 und A6-2. Grunddesign vom Nutzer freigegeben.
Nutzerentscheidungen: ein KS am gewählten Punkt (L1); „Normale umkehren“; Sicherheitsgrad „plausibel“ mit Hinweis „M12 Annahme“ überall sichtbar; Beschriftung x', y', z' mit Tooltip; nicht transformierbare Größen (AP, Kohärenz, H2) zeigen „–“ mit Tooltip; Animation dreht auch Orte; Kennwerttabelle zeigt lokale Amplituden; τ fest; Stufe-2-Export unverändert (nur Bildstempel nennt das KS); Punktwahl = Punkt der Punktliste (Option A); Ansicht 4 wird mit angebunden.

## Nutzerziel und wichtigste Aktionen
Messwerte am gewählten Punkt in Flächenkoordinaten lesen (z' = Flächennormale, x'/y' tangential). Aktionen: KS ein/aus, Normale umkehren, Punkt wechseln, Ergebnis mit Stempel speichern.

## Informationshierarchie und Layout
- Gruppe „Lokales KS“ in Zone AD (260 px), zwischen Kanalpaarwahl und Punktliste (`gui/auswerten_reiter.py`, Aufbau der Auswahlspalte). Sichtbar in den Ansichten 1, 2, 4; ausgeblendet in 3, 5, 6 (Zustand bleibt erhalten, kein KS-Einfluss in 3 und 5).
- Inhalt: Kontrollkästchen „Lokales KS verwenden“; Kontrollkästchen „Normale umkehren“ (nur bei KS an aktiv); Statuszeile in `C_TEXT_GEDAEMPFT`: „KS am Punkt {label} · Sicherheitsgrad plausibel“.
- Der KS-Punkt ist der in der Punktliste gewählte Punkt; in Ansicht 4 der Bezugspunkt (wird bei KS an auf den KS-Punkt gesetzt, wenn er geändert wird, bleibt die Statuszeile maßgeblich). Bei „Mittel“ (kein Punkt): beide Kästchen gesperrt.
- Komponentenkästchen, Achsentitel und Legenden zeigen x', y', z' bei KS an (interne Schlüssel X/Y/Z, „3D“ unverändert). Tooltip: „lokal, z' = Flächennormale am Punkt {label}“.
- Nicht transformierbare Größen (AP, Kohärenz, H2, Leistungsgröße): „–“ bzw. Platzhaltertext im Bildbereich, Tooltip „Im lokalen KS nicht definiert (nicht linear transformierbar)“.
- Animation (Ansicht 4): Orte und Vektoren gedreht (r' = R(r − r_p0)); Achsen- und Blickbeschriftung x', y', z'.
- Ansicht 6: Kennwerttabelle bekommt bei KS an zusätzliche Spalten „Amplitude lokal x' / y' / z'“ und „n lokal“ (aus `amplitude_lokal`, `n_punkte_lokal`); ohne KS „–“. Frequenz/ζ unverändert.

## Visuelle Richtung
Nur vorhandene Tokens (`C_WARN_BG`, `C_WARN_RAND`, `C_TEXT_GEDAEMPFT`), Symbole nur über `tokens.symbol(...)`, keine neuen Farben, Schriften oder Abhängigkeiten. Status nie nur durch Farbe.

## Hinweisband (Priorität, genau ein Band, Zone C)
Das Band zeigt den ranghöchsten Hinweis als Haupttext, weitere als „+ n weitere“ im Tooltip bzw. mit vorhandenem Knopf „Details“. Reihenfolge:
1. Fehler „Kein lokales KS am Punkt {label}: {Grund}“ (Stil `fehler`; Datei ohne Elemente, entartete Normale, ungültige Phase).
2. `orientierung_unsicher`: „Normalenrichtung unsicher; „Normale umkehren“ prüfen.“
3. `tangentialachse_ersatz`: „x' ersatzweise gewählt (Normale nahe der x-Achse).“
4. Hinweise aus `FrfDaten.hinweise` und zu H2/Kohärenz (z. B. „Kohärenz im lokalen KS nicht definiert“).
5. Standardhinweis (solange M12 nicht bestätigt): „Lokales KS: M12 Annahme (Sicherheitsgrad plausibel)“. Er ist dauerhaft sichtbar, auch wenn ein höherer Hinweis das Band belegt: dann zusätzlich in der Statuszeile der Gruppe und im Bildstempel.
Alle Hinweise Stil `warn` außer Fehler; nie Alarm.

## Bildstempel
„Lokales KS am Punkt {label}{; Normale umgekehrt} · M12 Annahme“ (über `baue_stempel`/`animations_stempel_zusatz`). Stufe-2-Export unverändert.

## Gemeinsame Annahmen (Pflicht)
Es gibt genau eine `AnnahmenStufe2`-Instanz (aus `_annahmen_stufe2()` des Reiters); sie geht an `ks_am_punkt` und an alle Darstellungsaufrufe. `animation_daten` übernimmt den M12-Status aus `ks.annahmen`. Hinweisband und Stempel lesen den Status aus `ks.annahmen`, nicht aus einer eigenen Kopie. D wird nur über R·D angewendet (nicht doppelt).

## Modulschnitt
- `gui/ks_zustand.py` (Qt-frei, Muster `achsen_zustand.py`): Zustand (an, umkehren, punkt, `LokalesKs | None`, Fehlertext), Statusfälle, Hinweisliste in Priorität, Komponentenbeschriftung, Stempeltext, Gesperrt-Gründe. Reset bei neuer Datei.
- `gui/ks_gruppe.py`: nur das Widget (zwei Kästchen, Statuszeile), Signal `geaendert`.
- `auswerten_reiter.py`: nur Verdrahtung (Gruppe einsetzen, `ks` in die Aufrufe geben, `_tab_reihenfolge` erweitern).
- Elemente über `Geladen.elemente` (Kern K2); Berechnung `ks_am_punkt` im Hauptprozess.

## Zustände
| Zustand | Anzeige |
|---|---|
| kein Punkt / Mittel | Kästchen gesperrt, Tooltip „Punkt wählen (nicht Mittel)“ |
| Datei ohne Elemente | gesperrt, Tooltip „Datei enthält keine Flächenelemente“ |
| Normale entartet | Kästchen an, Fehlerband, Plot ohne KS-Werte (Platzhalter, kein stiller Rückfall auf Ursprungs-KS) |
| `orientierung_unsicher` / Ersatzachse | Hinweis Priorität 2 / 3 |
| Messung ohne gültige Phase | KS gesperrt bzw. Platzhalter, Hinweis „KS braucht gültige Phase“ |
| Dateiwechsel | KS aus, Umkehr aus |
| Hover/Fokus/Disabled | wie bestehende Kästchen; Disabled mit Tooltip |

## Responsives Verhalten
Mindestfenster 1100 × 680, getestet bei 1366 × 768 und 125 % Schrift: Auswahlspalte scrollt vertikal, Kästchen und Statuszeile brechen um, nichts abgeschnitten.

## Accessibility
- Tab-Reihenfolge: Kanalpaar → „Lokales KS verwenden“ → „Normale umkehren“ → Punktliste → übrige Auswahl (Erweiterung `_tab_reihenfolge`).
- Leertaste schaltet; sichtbarer Fokus; `accessibleName` „Lokales KS verwenden“, „Normale umkehren“, „Status lokales KS“; Alt-Kürzel nur, wenn frei.
- Kontrast ≥ 4,5:1 (vorhandene Tokenpaare), Hinweise mit Text und Symbol.

## UI-Akzeptanzkriterien
- UI-1: In Ansicht 1, 2 und 4 erscheint die Gruppe „Lokales KS“ zwischen Kanalpaarwahl und Punktliste; in 3, 5, 6 ist sie nicht sichtbar.
- UI-2: Bei „Mittel“ oder ohne Punkt sind beide Kästchen gesperrt mit Tooltip „Punkt wählen (nicht Mittel)“.
- UI-3: Datei ohne Elemente: Kästchen gesperrt, Tooltip nennt fehlende Flächenelemente.
- UI-4: KS an: Komponentenkästchen, Achsentitel und Legenden zeigen x', y', z' mit Tooltip „lokal, z' = Flächennormale am Punkt {label}“; KS aus: X, Y, Z wie zuvor (Regressionstest, Bild bitgleich).
- UI-5: „Normale umkehren“ ist nur bei KS an aktiv; Umschalten ändert Vorzeichen von y' und z' (Beträge gleich).
- UI-6: Mit KS an ist „Lokales KS: M12 Annahme (Sicherheitsgrad plausibel)“ in Hinweisband, Statuszeile (Gruppe) und Bildstempel sichtbar, auch wenn ein Hinweis höherer Priorität das Band belegt.
- UI-7: Hinweisband zeigt die Priorität 1 bis 5; `FrfDaten.hinweise` und H2/Kohärenzhinweise erscheinen in Ansicht 2.
- UI-8: AP, Kohärenz, H2 zeigen bei KS an „–“ bzw. Platzhalter mit Tooltip „Im lokalen KS nicht definiert …“.
- UI-9: Entartete Normale: Fehlerband, kein Plot im Ursprungs-KS unter KS-Beschriftung.
- UI-10: `orientierung_unsicher` und Ersatzachse zeigen je einen Hinweis `warn`.
- UI-11: Animation dreht Orte und Vektoren; Achsenbeschriftung x', y', z'.
- UI-12: Ansicht 4 (Standbild, Animation) rechnet mit `ks`; ohne KS bitgleich wie bisher.
- UI-13: Kennwerttabelle in Ansicht 6 zeigt bei KS an Spalten „Amplitude lokal“ und „n lokal“, sonst „–“.
- UI-14: Bildstempel nennt „Lokales KS am Punkt {label}“ (und ggf. „Normale umgekehrt“, „M12 Annahme“); Stufe-2-Export unverändert.
- UI-15: Annahmen: ein `AnnahmenStufe2` für `ks_am_punkt` und alle Ansichten; M12-Status in `animation_daten` stammt aus `ks.annahmen` (Test).
- UI-16: Tab-Reihenfolge wie oben; alle Elemente per Tastatur bedienbar, sichtbarer Fokus, `accessibleName` gesetzt.
- UI-17: Bei 1366 × 768 und 125 % Schrift ist nichts abgeschnitten, Spalte scrollt.
- UI-18: Dateiwechsel setzt KS und Umkehr zurück.
- UI-19: `ks_zustand.py` ist Qt-frei (Importrichtungstest), GUI-Tests (`-m gui`) decken UI-1 bis UI-18 ab.

## Was der Kern noch liefern muss (vor G1)
1. `schwingform_daten` (`darstellung/auswahl.py:906`) hat noch keinen `ks`-Parameter: `ks: LokalesKs | None = None` ergänzen, an `schwingform_aus` durchreichen, M12-Eintrag aus `ks.annahmen`; Default bitgleich.
2. `Geladen.elemente` und `lese_job` (K2) für die Elemente.
3. Kennwerttabelle: Job/`vergleich_job` muss `ks`-Parameter bzw. KS-Eingabe annehmen (pickle-bar: Punkt, Umkehr, Annahmen) und `amplitude_lokal`/`n_punkte_lokal` liefern; `erstelle_kennwerttabelle` hat den Parameter bereits.
4. `spektrum_daten`/`frf_daten`/`animation_daten` mit `ks` sind laut Auftrag fertig; zusätzlich nötig: Hinweistexte (`FrfDaten.hinweise`) als Liste an die GUI.

## Annahmen
Statuszeile statt zusätzlicher Dialoge; Standardhinweis bleibt, bis M12 bestätigt; Ansicht 3 und 5 ohne KS-Einfluss.

## Offene Entscheidungen
Texte der Hinweise (Wortlaut) können vom Nutzer angepasst werden; „+ n weitere“ vs. vorhandenes „Details“ (Annahme: „Details“).

## Nicht enthalten
Mehrere KS, Export-Änderung, τ-Feld, Hardwaretest, Kugel-/Zylinderformen.
