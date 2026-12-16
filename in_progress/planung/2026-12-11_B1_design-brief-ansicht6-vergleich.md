# Design-Brief B1: Ansicht 6 „Vergleich“ (R-075 Kennwerttabelle, R-076 MAC-Vergleich)

Stand: 2026-12-11 · Status: vom Nutzer freigegeben (Grunddesign und Brief) · Erstellt vom `ui-designer`.
Basis: `in_progress/fachgrundlagen/FG-05_kennwerttabelle-und-mac-vergleich.md`.
Nutzerentscheidungen: Auswertung in neuer Ansicht 6 (kein eigener Dialog); Berechnung im Hintergrund; kein Export;
Passpunkte/Kanalpaar/Quelle aus vorhandenen Einstellungen (nur Textzeile); Ergebnisse bei Wechsel als „veraltet“ behalten;
Job in `auswertung/jobs.py` statt `sitzung`-Fassade (Architekturkorrektur, freigegeben).

## Nutzerziel

2 bis 3 geladene Messungen wählen, „Berechnen“ starten, Kennwerte je Mode nebeneinander lesen und den MAC je Messungspaar ablesen.
Keine Bewertung: FG-05 legt keine Schwelle fest; der Nutzer entscheidet selbst.

## Layout

Die Ansicht ersetzt die Zonen AD und AE; Dateileiste, Parameterzeile, Ansichtswahl und Fußzeile bleiben.
- **Links** Einstellspalte 340 px, vertikal scrollbar (neuer Token `BREITE_VERGLEICHSSPALTE_PX = 340` in `gui/tokens.py`):
  - Gruppe „Messungen“: Kontrollkästchen je bereiter Messung mit Kurzname; erste gewählte = Bezug („(Bezug)“); „Auch B gegen C“ nur bei genau 3 gewählten; ab 3 gewählten sind die übrigen Kästchen gesperrt (Tooltip „Höchstens drei Messungen“).
  - Gruppe „Parameter“: „Δf_tol als Faktor“ (28 px, Standard 2, daneben „= {x} Hz“ aus `tabelle.df_tol_hz` nach der Berechnung); „MAC-Warnung unter N Punkten“ (ganze Zahl, Standard 10). Beide mit „Vorgabe, nicht belegt, einstellbar“; darunter gedämpft „Ab 2 gemeinsamen Punkten wird ein MAC berechnet“.
  - Textzeile (nur Anzeige): „Kanalpaar: {A} / {R} · Formen aus: cph · Passpunkte: keine“.
  - Knöpfe „Berechnen“ (primär) und „Abbrechen“.
- **Rechts** von oben: Hinweisband (44 px, Text + Symbol, Tokens `C_WARN_*`/`C_FEHLER*`), Fortschrittszeile (30 px), Reiter „Kennwerte“ | „MAC“ (Tabelle im Stil `TabellenBereich`, Zeilen 32 px, Sortieren per Spaltenkopf). „Ergebnis veraltet, neu berechnen“ dezent in `C_TEXT_GEDAEMPFT` über der Tabelle; Ergebnis bleibt sichtbar.
- Keine Diagramme, Ampeln, Urteile, kein Export. Nur Tokens aus `gui/tokens.py`; Symbole nur über `tokens.symbol(...)`.

## Inhalte

- **Kennwerttabelle:** Spalte „Nr“, dann je Messung Gruppe „Name: f [Hz] | ζ | band_u_hz | band_o_hz | Methode | Amplitude | n | Kennzeichen“ (`kennwert_spalten`, `kennwert_zeilen`). Nicht gefundene Mode: „–“ mit Tooltip „Mode nicht gefunden“. Amplitude = Spitzenhöhe im Betragsmittel |H1| mit Einheit.
- **MAC-Reiter:** Kopf „Paar {X} gegen {Y}“ als Auswahl (nur bei >1 Paar aktiv); Matrix 3 Nachkommastellen (`mac_spalten`, `mac_zeilen`), NaN als „–“ mit Grund aus `paar.hinweise` im Tooltip; darunter „{n} gemeinsame Punkte, N = {n_frei} Freiheitsgrade“ und Kennzeichen. Neu in `daten_vergleich.py`: deutsche Texte für `wenige_punkte`, `zu_wenige_punkte`, `formen_abhaengig` (`KENNZEICHEN_TEXT` aus `daten_auswerten` bleibt unverändert, ein Test vergleicht es mit `darstellung.spitzen`).
- **Hinweisband** (genau ein Hinweis, Priorität): 1. Fehler; 2. „MAC nicht berechnet: Phasenkonvention verschieden“ (N7, fail-closed); 3. „Zu wenige gemeinsame Punkte ({n}). MAC nicht berechnet.“ (n < 2); 4. „Nur {n} gemeinsame Punkte (Warngrenze {w}). Der MAC ist wenig aussagekräftig.“ (2 ≤ n < w); 5. „{k} Punkte ohne Partner in A/B (nicht im MAC)“.

## Zustände

| Zustand | Anzeige und Bedienbarkeit |
|---|---|
| leer | „Noch kein Vergleich. Wähle links zwei Messungen und starte „Berechnen“.“; bei < 2 bereiten Messungen „Zum Vergleichen mindestens zwei Messungen öffnen.“ |
| ungültige Eingabe | Fehlertext am Feld, „Berechnen“ gesperrt |
| läuft | Fortschritt + „Berechnung läuft … {s} s“; „Berechnen“ und Parameter gesperrt, „Abbrechen“ aktiv; übrige Oberfläche bedienbar |
| fertig | „Vergleich fertig“ (✔), Tabellen gefüllt |
| Fehler | Fehlerband „Berechnung fehlgeschlagen: {Grund}“, Knopf „Erneut versuchen“ |
| abgebrochen | „Berechnung abgebrochen. Es liegen keine Ergebnisse vor.“; alte Ergebnisse verworfen |
| veraltet | Auswahl/Parameter weichen vom Stempel des Ergebnisses ab: dezenter Hinweis, „Berechnen“ aktiv |

„Berechnen“ gesperrt mit Tooltip „Mindestens zwei Messungen wählen“ (< 2 gewählt) bzw. „Kein Kanalpaar mit Referenz“ (Datei ohne Kanalpaar).

## Responsives Verhalten und Barrierefreiheit

- Mindestbreite 1100 px: Arbeitsfläche ca. 724 px, Tabellen scrollen horizontal, Spalte „Nr“ bleibt sichtbar (feste Spalte: `TabellenBereich` kann das nicht; Lösung z. B. zweite schmale Tabelle, synchron gescrollt). 1366 px mehr Platz. 125 % Schrift: linke Spalte scrollt vertikal, Texte brechen um, nichts abgeschnitten.
- Tab-Reihenfolge: Messungen, Parameter, Berechnen, Abbrechen, Reiter, Tabelle (Erweiterung von `_tab_reihenfolge`); sichtbarer Fokus; Alt-Kürzel &Berechnen, A&bbrechen; `accessibleName` für alle Elemente; Esc bricht einen laufenden Vergleich ab (Kontext `WidgetWithChildrenShortcut`); Kontrast ≥ 4,5:1 (`KONTRAST_MINDEST_TEXT`); Hinweise immer Text + Symbol; Ansichtstaste „Strg+6“ (`AKTIONS_TASTEN["ansicht_6"]`, danach `tasten_konflikte()` prüfen).

## Technische Hinweise und Umsetzungsteil 1 (Backend zuerst)

Architektur: Der Reiter „Auswerten“ importiert direkt `ldv_automation.auswertung.*` und `hintergrund` (`gui/auswerten_reiter.py:71`, `pruef_job` ~Z. 1878 über `self._ausfuehrer.starte`); erlaubt laut `tests/gui/test_gui_einstieg.py::test_ui_28` und `tests/test_importrichtung.py`. `sitzung.py` kennt `auswertung` nicht ⇒ **keine `sitzung`-Fassade**, Job in `auswertung/jobs.py`.

**Teil 1 (Qt-frei, vor der GUI):**
- `auswertung/jobs.py`: `vergleich_job(pfade, namen, shas, paar, df_tol_faktor, warn_n, paare)`; Argumente einfache, pickle-bare Werte (Pfade als Text). Ablauf: validieren; je Messung `_lade_unveraendert` + `werte_aus(daten)`; `KennwertEingang(b1=None)`; `erstelle_kennwerttabelle(..., schwellen2=SchwellenStufe2(df_tol_faktor=…))`; `berechne_mac_matrizen(..., paare=…, passpunkte=None, warn_n=…)` mit Quelle `"cph"`.
- Validierung vor der Rechnung (`ValueError`, GUI sieht `AuftragFehler`): 2 bis 3 Messungen; Faktor endlich ≥ 0; `warn_n` ganze Zahl ≥ 2.
- Rückgabe: neue frozen dataclass `VergleichErgebnis` mit `tabelle`, `mac` und Eingabestempel (Namen, SHA-256, Paar, Faktor, `warn_n`, Paarliste) für den Veraltet-Vergleich; in `__all__`. Der Job rechnet im Prozess neu (GUI hält keine `Auswertung`-Objekte).
- Thread-Sicherheit: kein Thread (`test_gui_einstieg` verbietet `QThread`); Job über `ProzessAusfuehrer.starte` im `spawn`-Prozess; GUI liest Ergebnisse nur im bestehenden `QTimer`-Slot `_abfrage` (GUI-Thread) über `auftrag.fertig()`/`ergebnis()`; Argumente beim Start kopiert; „Abbrechen“ = `auftrag.abbrechen()` (terminate).
- Fortschritt: `hintergrund` hat keinen Fortschrittskanal ⇒ unbestimmte Leiste (`setRange(0, 0)`, wie `balken_laden`/`balken_export`) + „Berechnung läuft … {s} s“ (Sekunden zählt die GUI). Keine erfundenen Teilschritte.
- Tests Teil 1 (`DirektAusfuehrer` oder direkt): 2 bzw. 3 Messungen mit synthetischen Daten (vorhandene Testhilfen unter `tests/auswertung`); Ergebnis stimmt mit direktem Kernaufruf überein; Eingabefehler; geänderte Datei (SHA-256 verschieden); Importrichtung; `jobs.py` bleibt Qt-frei.

**Teil 2 (GUI):**
- Neu: Qt-freies `gui/anzeige_vergleich.py` (Texte, Zustand, Bedienbarkeit, Hinweisauswahl, Veraltet-Vergleich); Widget `gui/vergleich_seite.py` (`VergleichSeite`, Zeilen aus `daten_vergleich`).
- `gui/anzeige_auswerten.py`: `ANSICHT_NAMEN[6] = "Vergleich"`, `FREIGESCHALTETE_ANSICHTEN` um 6; `bedienbarkeit_auswerten` (~Z. 365) iteriert über `ANSICHT_NAMEN` – prüfen.
- `gui/anzeige_aktionen.py`: `AKTIONS_TASTEN["ansicht_6"] = ("Ctrl+6", "Strg+6")`, `tasten_konflikte()` prüfen.
- `gui/auswerten_reiter.py`: `_baue` (~Z. 561): `mitte` (Zonen AD/AE) bekommt `QStackedWidget`, Seite 2 = `VergleichSeite`; `_baue_ansichtswahl`/`_baue_aktionen` laufen über `ANSICHT_NAMEN` (Knopf und Taste 6 entstehen); `_aktiviere_ansicht` (~Z. 2452; `_ad_stapel.setCurrentIndex(nr - 1)` und `_ad_seiten`-Schleife brauchen Sonderbehandlung für 6); Dict in `_zeichne` (~Z. 2678, nur Einträge 1–5) braucht Eintrag/Sonderfall 6, sonst KeyError; `_tab_reihenfolge` (~Z. 1090) um `vergleich.tab_kette()`; `_abfrage` (~Z. 1548) um den Vergleichsauftrag.
- „Bild speichern“ in Ansicht 6 gesperrt (Tooltip „In Ansicht 6 nicht verfügbar“); `bild_vorschlag` und `stempel_ansicht` prüfen. „Daten exportieren“ (Einzelmessung) bleibt unverändert.
- GUI erlaubt bis zu 4 geöffnete Messungen (`MESSUNGEN_MAX = 4`), Vergleich höchstens 3; Auswahl sperrt ab 3 gewählten.
- Keine neue Abhängigkeit; Importrichtung: gui → auswertung/hintergrund/sitzung/domaene.

## Annahmen

MAC-Zeilen = alle Tabellenzeilen (keine Zeilenauswahl; `berechne_mac_matrizen` nimmt standardmäßig alle). `b1=None` (Methode „Stufe 1“, kein B-1-Ergebnis im Reiter). Passpunkte keine, Quelle `"cph"`. Kanalpaar = gemeinsames Kanalpaar des Reiters (`combo_kanalpaar`, aktive Messung); fehlt es, meldet der Kern „Kanalpaar fehlt in Messung …“ und der Text erscheint als Hinweis.

## UI-Akzeptanzkriterien

- UI-1: Die Ansichtswahl zeigt „6 Vergleich“ mit `accessibleName` „Ansicht 6: Vergleich“; „Strg+6“ und Klick schalten um; Ansichten 1–5 verhalten sich unverändert.
- UI-2: Links Messungen, Parameter, Textzeile und Knöpfe (340 px), rechts Hinweisband, Fortschritt und Reiter „Kennwerte“/„MAC“; Kopf, Parameterzeile, Fußzeile bleiben.
- UI-3: Ohne Ergebnis der Leertext „Noch kein Vergleich. …“; bei < 2 bereiten Messungen „Zum Vergleichen mindestens zwei Messungen öffnen.“
- UI-4: Bei < 2 gewählten ist „Berechnen“ gesperrt (Tooltip „Mindestens zwei Messungen wählen“), ab 2 aktiv; erste gewählte trägt „(Bezug)“; ab 3 gewählten sind übrige Kästchen gesperrt.
- UI-5: „Auch B gegen C“ nur bei genau 3 gewählten; aktiviert liefert es ein zusätzliches Paar in der Paarauswahl.
- UI-6: Δf_tol-Faktor und Warn-N tragen „Vorgabe, nicht belegt, einstellbar“; Standard 2 und 10; Δf_tol zeigt „= {x} Hz“.
- UI-7: Faktor nicht endlich oder < 0 sowie nicht ganzzahliges oder < 2 `warn_n` zeigen Fehlertext am Feld, „Berechnen“ gesperrt, Job startet nicht.
- UI-8: Die Textzeile „Kanalpaar … · Formen aus: cph · Passpunkte: keine“ ist nicht editierbar; es gibt in Ansicht 6 keine Passpunkt-Einstellung.
- UI-9: Beim Berechnen laufen Fortschritt und „Berechnung läuft … {s} s“; „Berechnen“ und Parameter gesperrt, „Abbrechen“ aktiv; Oberfläche bleibt bedienbar (Ansicht/Reiter wechseln), kein Einfrieren.
- UI-10: „Abbrechen“ und Esc beenden die Berechnung binnen 1 s; „Berechnung abgebrochen. Es liegen keine Ergebnisse vor.“, Tabellen leer.
- UI-11: Nach Erfolg „Vergleich fertig“ (✔); Kennwerttabelle hat „Nr“ und je Messung die 8 Spalten aus `kennwert_spalten`; nicht gefundene Moden „–“; Sortieren per Spaltenkopf; Zeilenhöhe 32 px.
- UI-12: MAC-Reiter zeigt je Paar die Matrix mit 3 Nachkommastellen; NaN „–“ mit Grund im Tooltip; darunter „{n} gemeinsame Punkte, N = {n_frei} Freiheitsgrade“ und Kennzeichen als deutscher Text, nie roher Schlüssel; bei mehreren Paaren wechselt die Paarauswahl die Matrix.
- UI-13: Hinweisband-Texte erscheinen wörtlich in den Fällen n < 2, n < `warn_n`, Phasenkonvention verschieden, Punkte ohne Partner, jeweils mit Symbol; nie ein „gleich/verschieden“-Urteil, eine Ampel oder Farbcodierung der MAC-Werte.
- UI-14: Ein Jobfehler zeigt das Fehlerband „Berechnung fehlgeschlagen: {Grund}“ und „Erneut versuchen“ (startet denselben Lauf neu); keine halben Ergebnisse bleiben stehen.
- UI-15: Ändern sich nach „Vergleich fertig“ Auswahl oder Parameter, bleibt das Ergebnis sichtbar; dezent „Ergebnis veraltet, neu berechnen“; nach erneutem Berechnen verschwindet der Hinweis.
- UI-16: Tab-Reihenfolge Messungen, Parameter, Berechnen, Abbrechen, Reiter, Tabelle; Fokus sichtbar; `accessibleName` für alle Elemente; Alt-Kürzel funktionieren; Kontrast ≥ 4,5:1.
- UI-17: Bei 1100 und 1366 px Fensterbreite nichts abgeschnitten; bei 1100 px scrollen Tabellen horizontal, Spalte „Nr“ bleibt stehen; bei 125 % Schrift scrollt die linke Spalte, Texte brechen um.
- UI-18: `gui/` importiert aus `auswertung` nur über `jobs` und Datentypen; `tests/gui/test_gui_einstieg.py` (UI-28) und `tests/test_importrichtung.py` bleiben grün; kein `QThread`.
- UI-19: In Ansicht 6 gibt es keinen Export- oder Diagramm-Knopf für den Vergleich; „Bild speichern“ ist gesperrt.

## Nicht enthalten

Export von Kennwerttabelle/MAC; Diagramme; Ampel-/„gleich/verschieden“-/Schwellenurteile; Passpunkt-, Quellen- oder B-1-Einstellung in Ansicht 6; Zeilenauswahl für den MAC; Auto-MAC-Anzeige; Änderung der Mathematik in `kennwerte.py`/`vergleich.py`; Änderung von `hintergrund.py`; echter Fortschritt „Messung 2 von 3“.
