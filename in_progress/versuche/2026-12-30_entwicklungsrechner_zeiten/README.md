# Zeiten der Animation und der Plausibilitätsprüfung auf dem Entwicklungsrechner (2026-12-30)

Rohdaten zu Tabelle `tab:app-pr-bildzeiten` (Anhang G). **Entwicklungsrechner (Linux-Container, Qt ohne Bildschirm), nicht der Messrechner**; die Werte sagen die Zeiten dort nicht voraus.

- **vorher:** Commit 46ed9b9 (Version 0.3.0, Stand vor der Finalisierung); **nachher:** Commit 47f4519 (Version 0.4.0)
- Datei `Input/20261012_ref_Mitte.svd`, 105 Hz
- `tools/auswertung/animation_messen.py … --frequenz 105 --wiederholungen 60 --dauer 5`, drei Läufe je Fassung nacheinander (Reihenfolge: vorher, nachher, nachher, vorher, vorher, nachher)
- `tools/auswertung/zeiten_messen.py … --wiederholungen 3`, ein Lauf je Fassung

Median der drei Läufe, in Klammern Spanne:

| Größe | vorher | nachher |
|---|---|---|
| Bild voll in ms | 81 (77 bis 83) | 75 (74 bis 97) |
| Bild vereinfacht in ms | 58 (57 bis 69) | 60 (60 bis 76) |
| Folgebild in ms | – | 9 (9 bis 14) |
| Drehschritt voll in ms | 226 (223 bis 246) | 201 (172 bis 216) |
| Mausziehen in ms | 63 (61 bis 65) | 64 (64 bis 72) |
| Phasenregler ziehen in ms | 80 (80 bis 83) | 11 (11 bis 14) |
| Bilder/s bei Soll 5 | 5,2 | 5,0 |
| Bilder/s bei Soll 10 | 9,8 | 9,8 |
| Bilder/s bei Soll 20 | 16,0 (15,8 bis 16,8) | 19,4 (19,2 bis 19,4) |
| Plausibilitätsprüfung in s (ein Lauf) | 4,5 | 0,8 |

Bild voll, vereinfachtes Bild und Mausziehen unterscheiden sich nicht über die Streuung hinaus.
