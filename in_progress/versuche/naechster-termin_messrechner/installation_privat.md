# Installation 0.4.0 auf Jakobs privatem Windows-Rechner (nur Auswerten und Simulator)

Stand: 2026-12-30 (ursprünglich 2026-11-19, Paket B-020-23). **Nicht getestet:** Es gibt keinen Windows-Lauf dieser Anleitung;
Marker **[Annahme]** = nicht belegt.

**Vorab klären (mit Daniel):** Ob Institutsmessdaten auf den privaten Rechner dürfen. Bis dahin nur die
Beispieldatei aus dem Repository verwenden; keine PSV-Daten vom Messrechner herüberkopieren.

## Voraussetzungen

- Windows 64 Bit, **Python 3.11.x** (genau 3.11; 3.12 oder neuer wird vom Paket abgelehnt). Quelle:
  python.org (Windows installer 64-bit).
- Das zusammengestellte Offline-Paket (`gesamttest_0.4.0.md`, Abschnitt 0.1), hier `C:\ldv_privat\paket`.
- Kein Internet nötig, kein Administrator nötig **[Annahme]**.

## Installation (PowerShell, offline)

Die venv liegt **außerhalb** von PyCharmProject:

```powershell
$S = "C:\ldv_privat\paket"
py -3.11 -m venv C:\ldv_privat\venv
$PY = "C:\ldv_privat\venv\Scripts\python.exe"
$env:PYTHONUTF8 = 1
& $PY -m pip install --no-index --find-links "$S\wheelhouse" -r "$S\requirements_messrechner.txt"
& $PY -m pip install --no-index --no-deps "$S\wheelhouse\ldv_automation-0.4.0-py3-none-any.whl"
```

Das eigene Wheel immer mit `--no-deps` installieren; die übrigen Versionen legt `requirements_messrechner.txt` fest (ADR-001).
Prüfen wie GT-002 und GT-005 bis GT-008 in `gesamttest_0.4.0.md`.

## Start und Daten

```powershell
& $PY -m ldv_automation gui          # Simulator ist Standard; nie --psv
```

- Nur der Reiter „Auswerten“ und der Simulator; kein Vibrometer, keine COM-Verbindung.
- Daten: eine **Kopie** von `Input/20261012_ref_Mitte.svd` (Repository `BA_Jakob-Busch_P`) in einen
  Ordner außerhalb von PyCharmProject, z. B. `C:\ldv_privat\daten\`. Das Original in `Input/` nie öffnen oder verändern.
- Ausgaben (Export, Bilder, JSON) nur nach `C:\ldv_privat\daten\`, nie nach PyCharmProject oder `Input/`.

## Was zu Hause geht und was nicht

| Zu Hause (Kopie der Beispieldatei) | Nur am Messrechner |
|---|---|
| `pruefanleitung_auswerten.md` W1 bis W10 (Zeiten nur als Hausrechner-Werte notieren, nicht als Messrechner-Befund; W1 braucht `tools\auswertung\` aus dem Paket) | COM-Verbindung, PSV |
| `pruefanleitung_auswerten_vergleich.md` AV: Achsenleiste, mehrere Messungen, Ansicht 5, Bild speichern, Tastatur (V1 bis V4, B, C, D, E mit mehreren Kopien der Beispieldatei) | Abgleich lesen (`pruefanleitung_abgleich.md`), Messen, Warteschlangen mit echter `.set` |
| Animation in Ansicht 4: nur Sichtprüfung (Modus „Standbild/Animation“, Wiedergabe, Drehen, Zoom, Phase, Pflichttexte); Prüfanleitung `pruefanleitung_animation.md` (Block A, AN-1 bis AN-13) | UI-38 (Bedienung über Remotedesktop) und alle Messrechner-Zeiten und -Speicherwerte |

Ergebnisse von zu Hause gelten als Vorprüfung; bestätigt wird weiterhin erst am Messrechner bzw. durch Jakob
im Protokoll. Rückbau: Ordner `C:\ldv_privat\venv` löschen.
