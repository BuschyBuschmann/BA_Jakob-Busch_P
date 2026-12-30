# Prüfanleitung: PSV-Prozessprüfung im Hintergrund beim Start (R-002, GUI #11)

Stand: 2026-12-30 (Version 0.4.0). Vertiefung zu GT-206 und GT-307 in
`in_progress/versuche/naechster-termin_messrechner/gesamttest_0.4.0.md`. Grundlage: Plan PLAN-REST Abschnitt 3 (GUI #11), Nutzerentscheide Q-11-1 bis
Q-11-3 vom 2026-12-28; `ldv_automation.psv_prozesse`, `ldv_automation.gui.psv_pruefung`.

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.** Die Prüfung ist im Simulator und
mit Attrappen getestet; am Messrechner ist **nichts** davon bestätigt. Gemessen wurde bisher nur
der Hintergrundweg unter Linux (40 bis 70 ms für einen leeren Auftrag mit `spawn`); die Dauer von
`tasklist` und von `spawn` unter Windows ist **unbekannt**. Eine Abweichung ist ein **Befund**:
Meldung wörtlich, Uhrzeit und Foto notieren, nichts vor Ort ändern; das Ergebnis geht über
`/laborbuch`.

## Was sich ändert (und was nicht)

- Beim Klick auf „Start“ (Messen und Trockenlauf mit echter PSV) zählt die Software die Prozesse
  `PSV.exe` jetzt **in einem Hintergrundprozess**. Die Oberfläche friert dabei nicht ein; in der
  Statuszeile unten steht „Prüfe PSV-Prozesse …“, der Start-Knopf ist gesperrt.
- Danach erscheint der Dialog (Messen: Startdialog mit Bestätigung, Trockenlauf: Rückfrage)
  **mit unverändertem Wortlaut**. Die Prüfung bleibt **nur eine Warnung**; der Start bleibt immer
  möglich. Betriebsart, Freigabe und Betriebssperre sind unberührt.
- Die PIDs im Messprotokoll (`psv_prozesse`) stammen von der Prüfung beim Klick, nicht vom Moment,
  in dem der Dialog bestätigt wird.
- Bei Zeitüberschreitung (Gesamtfrist 8 s) oder Fehler der Prüfung erscheint dieselbe Warnung
  „PSV-Prozessliste nicht lesbar (Grund) …“; es wird nie „0 Prozesse“ behauptet.

## Sicherheitsrahmen

Nur lesend: Die Prüfung ruft ausschließlich `tasklist` auf und greift nicht auf die PSV zu. Für
diese Prüfung ist **kein Generator, kein Scan und keine Anregung** nötig. Im Trockenlauf sendet die
Software wie bisher keine Messung (siehe Trockenlauf-Dialog); „Messen“ nur wählen, wenn ohnehin ein
Messlauf geplant und freigegeben ist, sonst im Messen-Dialog „Abbrechen“ wählen (Schritt 3 zeigt
die Warnung schon vorher).

## Vorbereitung (PowerShell im PyCharm-Terminal)

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
```

Git-Hash und Stand der Installation notieren.

## Schritte

1. **Dauer von `tasklist` allein** (nur lesend), dreimal wiederholen und die Zeiten notieren:
   ```powershell
   Measure-Command { tasklist /FO CSV /NH | Out-Null } | Select-Object TotalMilliseconds
   ```
2. **Dauer des Auftrags samt neuem Python-Prozess** (obere Schätzung, enthält den Start des
   Interpreters), dreimal:
   ```powershell
   Measure-Command { & $PY -c "from ldv_automation.psv_prozesse import pruefe_psv_job, lies_prozessliste as l; print(pruefe_psv_job(l, 'PSV.exe'))" }
   ```
   Die Ausgabe zeigt `ProzessStand(... pids=(...), lesbar=True ...)`. Notieren: Zahl der PIDs und
   ob `lesbar=True`.
3. **Oberfläche, PSV läuft, Betriebsart TROCKENLAUF** (Verbindung wie sonst; Warteschlange mit einer
   Messung): auf „Start“ klicken. Erwartung: Der Dialog erscheint nach kurzer Zeit; während der
   Wartezeit lässt sich das Fenster bewegen (kein Einfrieren), die Statuszeile zeigt „Prüfe
   PSV-Prozesse …“. Wartezeit grob mit der Uhr (Klick bis Dialog) notieren. Im Dialog **Abbrechen**
   wählen (oder den Trockenlauf bewusst ausführen).
4. **Doppelklick:** zweimal schnell auf „Start“ klicken. Erwartung: genau ein Dialog, kein zweiter
   Start. Danach im Dialog „Abbrechen“.
5. **Eine PSV-Instanz** (Normalfall): keine Warnung im Dialog. Zeigt der Dialog eine Warnung
   („Kein Prozess … gefunden“ oder „PSV-Prozessliste nicht lesbar“), den Text wörtlich notieren.
   Eine zweite PSV-Instanz **nicht** extra starten.
6. **Prozessname falsch** (optional, nur lesend wirkend): in der Konfigurationsdatei
   `psv_prozessname` kurz auf einen nicht vorhandenen Namen setzen (z. B. `XPSV.exe`), Oberfläche
   neu starten, Start klicken. Erwartung: Dialog mit „Kein Prozess „XPSV.exe“ gefunden …“, der
   Start bleibt möglich. Danach den Namen **zurücksetzen**.
7. **Fenster schließen während der Prüfung** lässt sich am Gerät kaum treffen (die Prüfung dauert
   in der Regel unter einer Sekunde). Nur notieren, falls es zufällig passiert: Es darf kein Dialog
   mehr erscheinen und nichts starten.

## Zu notieren

Zeiten aus Schritt 1 bis 3, Zahl der PIDs, Text jeder Warnung, Auffälligkeiten (Einfrieren,
doppelter Dialog, falscher Text). Bestätigt ist erst, was Jakob aus diesen Beobachtungen freigibt.
