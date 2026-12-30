# imecpolytec – PolytecController (imec)

**Bibliografie:** Leurquin, Maxime (imec): *PolytecController*. Python-Paket, Version 2.0.0 laut `pyproject.toml`. GitHub `imec-int/PolytecController`, Commit `2119224e0d92273a6f3203a0daf6c78eb919788d` vom 2026-05-06. MIT-Lizenz, Copyright 2025 imec International.
**Prüfstand:** `volltext teilweise` (Paket FINAL-LIT-2, 2026-12-29). Repository geklont und nur gelesen, nichts ausgeführt. Vollständig gelesen: `README.md`, `pyproject.toml`, `polysoft.py`, `polytec_common.py`, `common_postprocessing.py`, `utils.py`, `tests/test_polysoft.py`, `tests/min_working_example.py`. In Auszügen und per Textsuche: `classes.py`, `polyfile.py`, `enumerations.py`, `tests/test_polyfile.py`.
**Art:** Software, graue Literatur, nicht begutachtet; laut README kein Produkt von Polytec.

Pfade ohne Ordner liegen unter `src/PolytecController/`.

## Stand
- 9 Commits, erster am 2025-12-03, letzter am 2026-05-06. Tag `v2.0.0` zeigt auf `b8dec9a` (2025-12-04); der gelesene Stand ist neuer, trägt aber dieselbe Versionsnummer (`pyproject.toml:3`).
- Nicht auf PyPI (vier Namen geprüft, je 404); Installation über Git (README, „Installation instructions“). Python ab 3.10 (`pyproject.toml:5`).
- Zielgeräte laut Modulkopf: „MSA500-MSA600-Vibroflex“, dazu PSV, MSV und VibSoft (`polysoft.py:4-5`). Genannte PSV-Versionen: 10.1 und 10.2 (`README.md:97`), 10.3 und 10.4 als Ausblick (`polysoft.py:111`), 10.3.1 (`polyfile.py:63`, `:76`). Eine Liste geprüfter Versionen fehlt. Ein PSV-500-3D wird in den gelesenen Teilen nicht genannt.

## Funktionen
| Merkmal | Befund | Fundstelle |
|---|---|---|
| Verbindung | `Dispatch("PSV.Application")`, feste Wartezeit 5 s; bei anderem Modus `PSV.AcquisitionInstance` mit `GetApplication(True)` | `polysoft.py:38`, `:46`, `:94-101` |
| Beenden | `with`-Block wartet auf das Scanende und beendet danach PSV (`Quit`) | `polysoft.py:53-55`, `:67-71` |
| Einstellungen | lädt eine `.set` vollständig (`ptcSettingsAll`) und speichert sie; kein Setzen oder Zurücklesen einzelner Messparameter | `polysoft.py:78-86` |
| `.set` bearbeiten | Videokoordinaten vorhandener Scanpunkte ändern, 2D-Laserausrichtung übertragen, jeweils über Polytec File Access | `polyfile.py:332-350`, `:352-374` |
| Scanstart | Zieldatei setzen, `Acquisition.ScanEx(ptcScanAll, ptcScanCapsNone)` als Vorgabe | `polysoft.py:103-108` |
| Warten | fragt jede Sekunde den Zustand ab, bis `Stopped`; kein Zeitlimit, kein Abbruch | `polysoft.py:73-76` |
| Autofokus, Kamerabild | vorhanden | `polysoft.py:154-162`, `:116-123` |
| Generator | keine Steuerung; nur Lesen von Hardwareangaben und des Eigenschaftenobjekts | `classes.py:1265-1267`, `:1331` |
| Warteschlange | keine; je Aufruf ein Scan | `polysoft.py` (ganz gelesen) |
| Protokoll | `log_current_settings` hängt die eingelesenen Angaben nur auf Aufruf als Text an; Listen ab 5 Einträgen erscheinen nur mit Anzahl, Generatoreigenschaften nur als COM-Objekt | `polysoft.py:131-136`; `classes.py:99-109`, `:1331` |
| Fehlerbehandlung | im PSV-Teil keine Ausnahmebehandlung, keine Wiederholung, keine Prüfung der Ergebnisdatei | `polysoft.py:31-162` |
| Datenzugriff | Punktdaten einer `.svd`/`.pvd` über `PolyFile.PolyFile`; „3D Data cannot be read directly“ | `polyfile.py:46`, `:237-322`, `:242` |
| Auswertung | Punktstatus, Koordinaten, Bilder; keine FRF-Schätzung, keine Dämpfung, kein MAC gefunden | `polytec_common.py`; `common_postprocessing.py:7-48` |
| Simulator, Tests | kein Simulator; die Steuerungstests starten PSV selbst, die Dateitests brauchen eigene Messdateien | `tests/test_polysoft.py:136-147`; `tests/test_polyfile.py:18-20` |

`tests/test_polysoft.py:32` ruft `offset_scanpoints` auf; eine solche Methode gibt es im gelesenen Stand nicht.

## Bezug zur Arbeit
Abschnitte 2.3 und 2.4. Das Paket belegt, dass das Laden einer `.set`, der Start eines einzelnen Scans und das Warten auf dessen Ende aus Python öffentlich gelöst sind. Die Arbeit darf das nicht als neu ausgeben.

## Grenzen
Aussage nur für den genannten Commit und nur aus dem Quelltext; am Gerät nicht erprobt. „Nicht vorhanden“ heißt: in den gelesenen Dateien und per Textsuche nicht gefunden. Aus dem fehlenden Funktionsumfang folgt keine Wertung, das Paket verfolgt einen anderen Zweck.

# Suche nach vergleichbaren Paketen und Veröffentlichungen (2026-12-29)

**Websuche (Suchbegriffe):**
1. `python control Polytec PSV scanning vibrometer COM automation "PSV.Application" OR "AcquisitionInstance" github`
2. `automated measurement Polytec PSV-500 scanning laser Doppler vibrometer controlled by MATLAB or Python script PSV Basic Engine macro robot remote control paper`
3. `github polytec vibrometer python package vibsoft psv scan automation win32com`
4. `"Two Python Scripts" "Polytec 3D Scanning Laser Doppler Vibrometer" Sandia 2015 author report number SAND2015`
5. `Rohe SAND2015-7121R Python scripts Polytec 3D vibrometer laser alignment automation macro osti 1213303 1561681 abstract`
6. `automated Polytec PSV scanning vibrometer measurement series controlled by external program COM interface DCOM Python LabVIEW paper unattended scans`
7. `MATLAB actxserver "PSV" Polytec scanning vibrometer remote control start scan automated toolbox thesis`
8. `Roboter 3D-Scanning-Laservibrometer Polytec PSV automatisierte Messung Steuerung Schnittstelle Python Dissertation Modalanalyse RoboVib`
9. `journal article scanning laser Doppler vibrometer Polytec "Visual Basic" macro OR "COM" automated multiple scans synchronised with loading or environmental control, PSV-400 PSV-500 custom software acquisition`

**GitHub-Repositoriensuche:** `polytec`, `vibrometer polytec`, `psv vibrometer`, `scanning laser doppler vibrometer`, `polytec psv`, `vibsoft`, `polytec scan vibrometer` (Name, Beschreibung, README), `PSV.Application polytec` (README), `laser doppler vibrometer control`, `SLDV vibrometer`. Die Suche nach `polytec` allein liefert über 3800 meist fachfremde Treffer; davon ist nur der Anfang gesichtet.

| Treffer | Steuert es PSV? | Prüfung |
|---|---|---|
| `imec-int/PolytecController` | ja, Einzelscan | Quellcode, siehe oben |
| `rohe2015polytecscripts` (Sandia, SAND2015-7121R) | Python-Skripte zum Einrichten von 3D-Messungen (Ausrichten der Laser) | nur Metadaten und Suchauszug; Host nicht freigegeben |
| `smits2022polytecacq` (`Valtuda/polytec_acquisition_control`) | nein; spricht Vibrometer per IP über die Polytec-Bibliothek `polytec.io` an, ohne PSV-Software | Quellcode, `Vibrometer.py:5-12`, `:71-74`, `:202-216`, `:318-331` |
| `mando1967/PvdReader`, `JXNICHOLAS/rock-vib-burial-depth` | nein; lesen Dateien über `PolyFile.PolyFile` | Textsuche im Quellcode |
| `OscarDemeu/polytec-vibrometer-py`, `ifsm/pylotec`, `nakul-s-deshpande/vibrometer`, `PasaOpasen/Wave-animation-from-svd` | nach Beschreibung nein; werten exportierte oder gespeicherte Daten aus | nur Beschreibung, bei `pylotec` auch Textsuche |
| `t-fritzsche/Vibrometer`, `AntoineRiaud/LaserDopplerVibrometer`, `drp3rry/PIMM-LDV-Scanner`, `SemeTUM/RecTube_Exp_SBH`, `ealins/SLDV_IFC_Application_Profile` | kein PSV-Zugriff gefunden | Textsuche nach COM- und PSV-Aufrufen |
| Polytec Automation (Broschüre 52167), RoboVib, Magazinartikel „Automating optical vibration measurement“ | ja, laut Suchauszug: COM/DCOM bzw. Robotik mit PSV-Software | Herstellerwerbung, Host nicht freigegeben, nicht gelesen |

**Ergebnis:** Eine begutachtete Veröffentlichung zur Steuerung einer PSV-Messreihe aus einem eigenen Programm ist mit diesen Begriffen nicht gefunden. Das ist kein Nachweis, dass es keine gibt. Datenbanken wie Scopus oder Web of Science sind nicht durchsucht. RoboVib zeigt, dass der Hersteller automatisierte Messabläufe selbst als Produkt anbietet; der Umfang ist nicht geprüft.
