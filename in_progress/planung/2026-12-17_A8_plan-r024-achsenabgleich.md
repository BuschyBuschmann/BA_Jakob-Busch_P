# A8 – Plan R-024: Abgleich der Frequenzachse der Messdatei mit der Einstellung

**Status:** PLAN ZUR FREIGABE · **Stand:** 2026-12-17 · **Typ:** Planung (kein Code geändert)
**Bezug:** R-024 (Muss), R-023 (Protokollfeld `frequenzachse`), R-090, ADR-036, O7 (geschlossen, N6)

## 1. Befund im Bestand (geprüft)

- `_scan_ende` (`ablauf/steuerung.py` ca. Z. 3141) läuft im Geräte-Thread, nachdem der Scan gestoppt ist und die Datei existiert; danach `_schliesse_messung` → `_protokolliere`. Das ist der natürliche Ort „nach jedem Scan“ (auch Wiederholungen).
- **Soll** liegt schon vor: `aktiv.einstellungen_ist` (Stand nach Laden/Setzen, vor dem Scan gelesen) bzw. `frequenzachse_zu_dict(...)` mit `linien_anzahl`, `delta_f_psv_hz` (COM SampleResolution, Einheit am Gerät unbestätigt), `delta_f_berechnet_hz` (= Bandbreite/Linien), `f_max_bandbreite_hz`, inkl. `nicht_lesbar` mit Grund.
- **Ist**: `auswertung/svd_lesen.py` liefert `FftEinstellungen` (`linien`, `delta_f_hz` = fs/N, `bandbreite_hz`) aus dem Stream `Info/DAQ_Settings_Fft/Fft`. Gemessen an `Input/20261012_ref_Mitte.svd` (27 MB): vollständiges `lese_svd` 0,18 s, nur der Fft-Stream 0,3 ms (1600 Linien, Δf 0,625 Hz).
- **Importregel** (`tests/test_importrichtung.py`): `ablauf` darf `auswertung` nicht importieren; `auswertung` importiert nur sich selbst und `protokoll.version`. Direkter Import ist also verboten.
- **Simulator** schreibt keine .svd, sondern Kennung + JSON-Kopf; ein echter Leser scheitert dort (erwartet).
- Protokoll Schema 4: optionale Felder (`psv_prozesse`, `skript_freigabe`, `einstellungen`) werden nur bei Bedarf gesetzt, `lese_messprotokoll` prüft nur `PFLICHTFELDER`; ein weiteres optionales Feld bricht nichts (Schema bleibt 4).
- Meldungsweg vorhanden: `_melde(art, text)` → Ereignisprotokoll des Durchgangs + Sitzung → GUI-Protokollzone (`gui/anzeige.py` `_WARN_ARTEN` ergibt „Warnung: …“). Der bestehende Ablauf-Abgleich (R-003, `ablauf/abgleich.py`, Feld `abgleich`) ist ein anderes Thema (PSV-Alignment) – Namenskollision vermeiden: neu heißt alles „Achse“.
- P-06 (`plausibilitaet.py`) prüft die Datei **gegen sich selbst** (f_k = (k+k0)·Δf, rtol 1e-6) in der Auswertung; es gibt keinen Vergleich gegen die Einstellung. R-024 ergänzt das, ersetzt es nicht.

## 2. Ansatz

Ein kleiner reiner Vergleich (`ablauf/achsenabgleich.py`, ohne I/O, ohne Thread) plus ein injizierter Dateileser. `_scan_ende` ruft nach der Dateiprüfung `_pruefe_achse(aktiv)`; das Ergebnis geht in ein optionales Protokollfeld `achsenabgleich` und in ein Ereignis. Der Abgleich ist **rein informativ**: er ändert nie Messungsstatus, Fehlerstrategie oder Ablauf (fail-soft, jede Ausnahme wird zum Vermerk).

Alternativen: (a) `lese_svd` ganz lesen – 0,18 s, aber unnötig, und es scheitert an jeder Nebenabweichung der Datei; (b) Abgleich nachträglich in der Auswertung – verfehlt „nach jedem Scan“ und „im Protokoll“. Gewählt: nur den Fft-Kopf lesen.

## 3. Schritte (nach Risiko geordnet, je einzeln lauffähig)

1. **Reiner Vergleich** `ablauf/achsenabgleich.py`: `DateiAchse(linien, delta_f_hz, bandbreite_hz)` (Ist) und `vergleiche_achse(soll_dict, ist, rtol) -> AchsenErgebnis` mit Status `geprueft | abweichung | nicht_pruefbar`, je Größe Soll/Ist/Abweichung, Befundtexte. Linienzahl exakt (int), Δf relativ (`math.isclose`, `abs_tol=0`). Δf-Soll: `delta_f_psv_hz`, wenn lesbar, sonst `delta_f_berechnet_hz`; fehlen beide oder die Linienzahl → `nicht_pruefbar` mit Grund. Bandbreite wird nur mitprotokolliert (Info, kein Urteil). *Verifiziert durch:* Unit-Tests mit Referenzfällen (s. 6).
2. **Dateileser in `auswertung`**: neue kleine Funktion `lese_fft_kopf(pfad) -> FftEinstellungen` (öffnet nur den Stream, nutzt `dekodiere_fft_einstellungen`, schließt die Datei). *Verifiziert durch:* Test an `Input/20261012_ref_Mitte.svd` (1600 / 0,625 / 1000; skip, wenn Datei fehlt, wie die vorhandenen Darstellungstests) und an einer synthetischen OLE-Datei bzw. gemocktem Stream; Defekt-/Nichtdatei → `SvdFormatFehler`/`OSError`.
3. **Verdrahtung ohne Importbruch**: `Steuerung(achsenleser: Callable[[Path], DateiAchse] | None = None)`, durchgereicht von `Sitzung`; ein dünner Adapter (Pfad → `lese_fft_kopf` → `DateiAchse`) liegt im Zusammenbau. Dafür braucht `zusammenbau` (und ggf. `__main__`) in `test_importrichtung.py` die Erlaubnis für `auswertung` – **eine Regeländerung, ADR nötig** (siehe Frage F2). `AblaufKonfiguration.achse_rtol` (Default s. F1) statt Magic Number. *Verifiziert durch:* `test_importrichtung.py` grün, Mutationsprobe (Direktimport in `ablauf` muss den Test rot machen).
4. **Aufruf in `_scan_ende`**: nur wenn Datei vorhanden, nicht im Trockenlauf, Status FERTIG (nicht bei Fehler/Abbruch/Zeitlimit, Datei kann unvollständig sein). `try/except Exception` um den Leser (nicht `_aufruf`: keine Geräteoperation, kein Zeitlimit-Hänger-Pfad) → `nicht_pruefbar` mit Klartext. Ereignisse: `achse_geprueft` (Text „Achse geprüft“), `achse_warnung` (Abweichung, mit Soll/Ist), `achse_hinweis` (nicht prüfbar). `achse_warnung` und `achse_hinweis` in `_WARN_ARTEN` (GUI zeigt „Warnung: …“); Sitzungs-Banner (`abgleich_warnung`-Mechanismus) bleibt unberührt. *Verifiziert durch:* Ablauf-Tests mit Simulator + injiziertem Fake-Leser (s. 6).
5. **Protokollfeld** `achsenabgleich` (optional, Schema bleibt 4; Doku in `messprotokoll.py`, Baustein `achsenabgleich_zu_dict`): `status`, `vermerk` („Achse geprüft“ / Warntext / Grund), `soll` {linien, delta_f_hz, quelle}, `ist` {linien, delta_f_hz, bandbreite_hz}, `abweichung_rel`, `toleranz_rel`, `hinweis` (Einheiten am Gerät unbestätigt, Verweis auf `frequenzachse`). Fehlt das Feld (Messung ohne Scan, alte Protokolle), wird nichts erfunden. *Verifiziert durch:* Protokolltests (Schreiben/Lesen, altes Protokoll ohne Feld lesbar, `allow_nan=False` bei NaN-Werten).
6. **Doku**: Nachverfolgungsmatrix R-024 (Umsetzung/Test; Stand „getestet (Simulator), am Gerät offen“), Prüfanleitung für den Messrechner (Ablauf G, nicht als bestanden melden).

## 4. Verhalten in Randfällen (fail-soft, immer ein Vermerk)

| Fall | Ergebnis |
|---|---|
| Soll vollständig, Datei stimmt | `geprueft`, Vermerk „Achse geprüft“ |
| Linienzahl ≠ oder Δf außerhalb Toleranz | `abweichung`, Warnung im Ereignisprotokoll/GUI, Messung bleibt FERTIG |
| Einstellungsstand nicht gelesen / Wert nicht lesbar (`nicht_lesbar`) | `nicht_pruefbar` mit Grund aus `frequenzachse.nicht_lesbar` |
| Datei fehlt, kein .svd (Simulator-Datei), Format-/OSError, Startfrequenz ≠ 0 (Leser lehnt Zoom ab) | `nicht_pruefbar` mit Grund, kein Abbruch |
| kein Leser injiziert | `nicht_pruefbar` („kein Dateileser konfiguriert“) |
| Trockenlauf / Fehler / Abbruch | kein Abgleich, Feld fehlt; Grund steht schon in Status/`messdatei_sha256_grund` |
| Leser wirft unerwartete Ausnahme | `nicht_pruefbar`, Ausnahmetyp + Text im Vermerk; kein Absturz des Geräte-Threads |

## 5. Tests und Referenzfälle

- Unit (`vergleiche_achse`): 1600/0,625 gegen 1600/0,625 → geprüft; Linien 800 vs 1600 → Abweichung; Δf +5e-7 rel. → geprüft, +2e-6 rel. → Abweichung (bei rtol 1e-6); Δf-Soll nur berechnet (PSV-Wert fehlt) → Fallback; beide fehlen/NaN/0/bool → nicht prüfbar; Selbstkonsistenz Beispieldatei: 1000 Hz/1600 = 0,625 = 2500/4000.
- Ablauf (Simulator, Fake-Leser mit Zahlen aus dem Simulatorstand): Übereinstimmung → Vermerk + Ereignis `achse_geprueft`; Abweichung → Warnung, Status FERTIG, Durchgang läuft weiter; Leser wirft → nicht prüfbar, Durchgang unberührt; Trockenlauf/Fehler → kein Feld; Skriptmessung ohne Leser unverändert.
- Protokoll: Schema 4 mit und ohne `achsenabgleich` lesbar, Feldinhalt JSON-sicher.
- **Mutationsproben** (müssen jeweils einen Test rot machen): `isclose` → immer wahr; Soll/Ist vertauscht (Linien vs. Δf); Toleranz 1e-6 → 1e-3; Fallback-Zweig entfernt; Aufruf in `_scan_ende` entfernt; Ausnahmefang entfernt; Aufruf auch bei Fehlerstatus; Direktimport `ablauf` → `auswertung`.
- Nicht in der Cloud prüfbar: reale PSV-Datei eines echten Scans, COM-Werte (`SampleResolution`-Einheit, `Lines`-Semantik, Zoom-FFT) – bleibt „am Gerät offen“; die offene TODO-Zeile (Einheiten SampleResolution/SampleTime) ist Voraussetzung für ein belastbares Δf-Soll aus COM.

## 6. Betroffene Dateien

Neu: `software/src/ldv_automation/ablauf/achsenabgleich.py`, Tests `software/tests/ablauf/test_achsenabgleich.py` (Unit + Ablauf), Leser-Test unter `tests/auswertung/`.
Geändert (klein): `auswertung/svd_lesen.py` (nur `lese_fft_kopf` ergänzen), `ablauf/steuerung.py` (Parameter, `_pruefe_achse`, Aufruf in `_scan_ende`, optionales Feld in `_protokolliere`, kein bestehendes Verhalten geändert), `ablauf/steuerung.py`-Konfiguration `AblaufKonfiguration.achse_rtol`, `protokoll/messprotokoll.py` (Doku, `achsenabgleich_zu_dict`), `sitzung.py` (Durchreichen), `zusammenbau.py`/`__main__.py` (Adapter), `gui/anzeige.py` (`_WARN_ARTEN`), `tests/test_importrichtung.py` (Regel), ADR, Matrix/TODO/Laborbuch.
Aufwand: mittel (ca. 250–350 Zeilen inkl. Tests), 1 Umsetzungspaket genügt; Reviewer-Schwerpunkt: Importregel, Fail-soft, JSON-Sicherheit.

## 7. Risiken

1. Δf-Soll aus COM (`SampleResolution`) ist am Gerät unbestätigt; falsche Einheit würde dauerhaft Fehlwarnungen erzeugen. Minderung: Vorrang der Warnung auf `delta_f_berechnet_hz` bei nicht belegter Einheit, beide Werte im Protokoll (F3).
2. Der Leser öffnet eine Datei, die PSV evtl. noch hält/schreibt (Sperren nach Scanende); Minderung: Gerätezustand ist bereits GESTOPPT, Fehler → „nicht prüfbar“; keine Wiederholschleife. Blockade auf einem Netzlaufwerk wäre möglich (hier lokale Ablage angenommen).
3. Falschnegativ „geprüft“, wenn Soll und Datei beide aus derselben falschen Quelle stammen: Soll ist COM-Stand, Ist ist Dateikopf – unabhängige Quellen, aber nur Linienzahl/Δf, nicht die tatsächlichen Frequenzwerte (dafür P-06 in der Auswertung).
4. Neue Importerlaubnis `zusammenbau → auswertung` weitet die Architekturregel; auf `auswertung/svd_lesen` und den Adapter begrenzen.

## 8. Nicht enthalten

Eingriff in `auswertung/plausibilitaet.py`, PSV-Abgleich (R-003), Prüfung von Bandbreite/Fenster/Mittelung als Urteil, Nachträglicher Scan-Abbruch bei Abweichung, GUI-Banner/Dialog, Skript-API-Erweiterung, Prüfung der Frequenzwerte je Linie, Wiederholung nach Abweichung.

## 9. Offene Fragen an den Nutzer

- **F1 (nicht blockierend) Toleranz Δf.** O7 ist geschlossen („nicht relevant“, keine Zahl vorgegeben). Vorschlag: relativ `1e-6`, in `AblaufKonfiguration` änderbar; Begründung: gleiche Größenordnung wie die vorhandene Achsenprüfung P-06 (`achse_rtol` 1e-6) und weit unter jeder Rasterstufe von PSV; strenger (`REL_TOL_ZURUECKLESEN` 1e-9) risikiert Fehlwarnungen durch Darstellungsrundung der COM-Werte. Annahme bis zur Antwort: 1e-6. Linienzahl immer exakt.
- **F2 (blockierend für Start) Importregel.** Zusammenbau darf `auswertung` importieren, damit der Dateileser injiziert werden kann (ADR). Alternative: eigener minimaler Fft-Kopf-Leser unter `protokoll/` (dupliziert Layout-Wissen aus `svd_lesen`, nicht empfohlen). Empfehlung: Regeländerung mit ADR.
- **F3 (nicht blockierend) Δf-Soll.** Bis die Einheit von `SampleResolution` am Gerät bestätigt ist (offene TODO-Zeile): Soll primär aus Bandbreite/Linien (`delta_f_berechnet_hz`), `delta_f_psv_hz` nur protokolliert? Empfehlung: ja, danach umstellbar.
- **F4 (nicht blockierend) Meldung.** Nur Ereignisprotokoll/Protokollzone und Messprotokoll, kein Dialog/Banner, keine Skript-API-Änderung (Skript sieht es im Messprotokoll). Empfehlung: so.
- **F5 (nicht blockierend) Simulator-Datei.** Im Simulator bleibt der Vermerk „nicht prüfbar (keine .svd)“; ein Simulator-Leser für den JSON-Kopf wäre möglich, ist aber zusätzlicher Code. Empfehlung: nicht umsetzen, Tests mit Fake-Leser.
