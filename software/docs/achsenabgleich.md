# Abgleich der Frequenzachse nach dem Scan (R-024, Paket A8-1)

Stand: 2026-12-17. Grundlage: `in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md`,
Lastenheft R-024 („Nach jedem Scan wird die Frequenzachse der Messdatei mit der Einstellung
abgeglichen; Abweichungen werden gemeldet.“). Nicht zu verwechseln mit dem Abgleich der
PSV-Ausrichtung (R-003, Feld `abgleich`); hier heißt alles „Achse“.

## Verhalten

Nach jedem Scan, der von selbst endet (Status `fertig`), liest die Software den FFT-Kopf der
Messdatei (`Info/DAQ_Settings_Fft/Fft`, nur dieser Stream, Größenordnung 0,3 ms; das vollständige Lesen der Beispieldatei braucht 0,18 s) und vergleicht ihn
mit dem Einstellungsstand, der vor dem Scan gelesen wurde (Protokollfeld `frequenzachse`):

| Größe | Soll | Ist (Datei) | Urteil |
|---|---|---|---|
| Linienzahl | `linien_anzahl` | `linien` | exakt gleich |
| Δf in Hz | `delta_f_berechnet_hz` (= Bandbreite/Linien) | fs/N | relativ, `achse_rtol` (Standard 1e-6) |
| Bandbreite in Hz | (nur Information) | `bandbreite_hz` | kein Urteil |

`delta_f_psv_hz` (COM `SampleResolution`, Einheit am Gerät unbestätigt) steht nur zur Information
im Feld `soll`; solange die Einheit nicht bestätigt ist, wird nicht gegen sie geurteilt.

Der Abgleich ist **rein informativ**: Er ändert nie Messungsstatus, Fehlerstrategie oder Ablauf und
fängt jede Ausnahme des Dateilesers ab. Es gibt drei Ergebnisse:

| Status | Vermerk | Ereignis | GUI-Protokollzone |
|---|---|---|---|
| `geprueft` | „Achse geprüft“ | `achse_geprueft` | Text ohne Präfix |
| `abweichung` | „Achse weicht von der Einstellung ab: …“ mit Soll, Datei, Abweichung | `achse_warnung` | „Warnung: …“ |
| `nicht_pruefbar` | „Achse nicht prüfbar: <Grund>“ (Soll nicht lesbar, Datei nicht lesbar, Startfrequenz ≠ 0, relative Abweichung nicht endlich, …) | `achse_hinweis` | Text ohne Präfix (Nutzerentscheidung: sonst überdeckt die Simulator-Meldung echte Warnungen) |

Kein Abgleich (Feld und Ereignisse fehlen) bei Trockenlauf, Fehler, Abbruch, fehlender Messdatei
und in Tests ohne eingesetzten Dateileser. Im Simulator entsteht keine `.svd`-Datei; dort lautet
das Ergebnis immer „nicht prüfbar (Messdatei nicht lesbar)“. Das ist erwartetes Verhalten.

**Bewusste Planabweichung (A8-R, M1):** Der Plan (§4) sah ohne eingesetzten Leser
(`achsenleser=None`) „nicht prüfbar“ vor. Umgesetzt ist: ohne Leser gibt es keinen Abgleich (kein
Feld, kein Ereignis), damit Tests und Aufrufer ohne Dateizugriff unverändert bleiben. Beide
Einstiege (`__main__.erzeuge_sitzung` für die Oberfläche, `skript.oeffne` für Skripte) setzen den
Leser; `tests/test_zusammenbau_achsenleser.py` sichert das ab.

## Protokollfeld `achsenabgleich` (optional, Schema bleibt 4)

`status`, `vermerk`, `soll` (`linien`, `delta_f_hz`, `quelle`, `delta_f_psv_hz`), `ist` (`linien`,
`delta_f_hz`, `bandbreite_hz`; `null`, wenn die Datei nicht gelesen wurde), `abweichung_rel`
(|Ist − Soll|/Soll für Δf), `toleranz_rel`, `hinweis`. Ältere Protokolle ohne das Feld bleiben lesbar.
Skripte sehen das Ergebnis im Messprotokoll (`DurchgangBericht.lese_messprotokolle()`); die
Skript-API ist unverändert.

## Konfiguration

`AblaufKonfiguration.achse_rtol` (Standard 1e-6, endlich und >= 0). Eine Zeile in der
Konfigurationsdatei des Messrechners gibt es noch nicht.

## Architektur

`ablauf` importiert `auswertung` nicht. Die Kompositionswurzel `zusammenbau.erzeuge_achsenleser()`
setzt den Adapter (Pfad → `auswertung.svd_lesen.lese_fft_kopf` → `DateiAchse`) in die Sitzung ein
(`Sitzung(achsenleser=…)`, `Steuerung(achsenleser=…)`). Der Importtest erlaubt `zusammenbau` genau
`auswertung.svd_lesen` und `ablauf.achsenabgleich`.

## Prüfanleitung für den Messrechner (Ablauf G)

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.** Im Simulator und mit der
Beispieldatei `Input/20261012_ref_Mitte.svd` ist alles automatisiert getestet; an einer echten
PSV-Messung ist nichts bestätigt. Eine Abweichung vom Soll-Zustand ist ein **Befund**: Meldung
wörtlich, Uhrzeit, Ordner notieren, nichts vor Ort ändern; Ergebnis über `/laborbuch`.

Voraussetzung: eine normale Messung mit einem Punkt, Generator aus (Shaker getrennt oder Verstärker
aus), Messfreigabe wie sonst. Das Messprotokoll liegt neben der Messdatei als
`<Basisname>.protokoll.json`.

0. **Simulator:** Jede Messung meldet „Achse nicht prüfbar: Messdatei nicht lesbar …“ (ohne
   „Warnung:“). Das ist erwartet und kein Befund.
1. **Messung mit Standardeinstellung** (z. B. 1600 Linien, 1000 Hz). Soll-Zustand: Messung `fertig`;
   Ereignis `achse_geprueft`, Protokollzone „Messung '…': Achse geprüft“ ohne „Warnung:“; im
   Messprotokoll `achsenabgleich.status = "geprueft"`, `soll.linien` und `ist.linien` gleich der
   in PSV eingestellten Linienzahl.
2. **Werte ablesen:** `achsenabgleich.soll.delta_f_hz`, `achsenabgleich.soll.delta_f_psv_hz`,
   `achsenabgleich.ist.delta_f_hz` und `achsenabgleich.abweichung_rel` notieren und mit dem
   PSV-Dialog vergleichen. Erwartung: `soll.delta_f_hz` und `ist.delta_f_hz` stimmen bis etwa 1e-6
   überein; ob `delta_f_psv_hz` dieselbe Zahl in Hz ist, ist offen und nur zu notieren (klärt die
   Einheit von `SampleResolution`).
   ```powershell
   Get-Content "<Pfad>\<Basisname>.protokoll.json" -Raw | ConvertFrom-Json |
     Select-Object -ExpandProperty achsenabgleich | ConvertTo-Json -Depth 5
   ```
3. **Andere Linienzahl** (z. B. über `fft.linien` in der Messung): Soll-Zustand wie Schritt 1, mit
   der neuen Linienzahl in `soll` und `ist`.
4. **Datei nachlesen (optional, nur lesend):** Mit dem Python des Messrechners
   `from ldv_automation.auswertung.svd_lesen import lese_fft_kopf; print(lese_fft_kopf(r"<Pfad>.svd"))`
   auf der echten Messdatei. Soll-Zustand: gleiche Linienzahl und Δf wie `achsenabgleich.ist`.
5. **Zoom-FFT (nur falls eine Startfrequenz ungleich 0 eingestellt wird):** Soll-Zustand: Status
   `nicht_pruefbar` mit Hinweis auf die Startfrequenz, Messung trotzdem `fertig`.

Nicht am Gerät auslösbar und nur im Simulator getestet: Status `abweichung` (Datei und Einstellung
widersprechen sich). Das Verhalten bei einer echten Abweichung bleibt daher offen.
