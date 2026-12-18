# Umfang und Kürzungsvorschlag (TH-UMFANG-1, 2026-12-18)

Nur Vorschläge, nichts gekürzt. Grundlage: `Preambel_main.pdf` (162 Seiten), `BUILD_BERICHT.md`, Inhaltsverzeichnis, `.tex`-Dateien.

## 1. Vorgabe

- SLA-Vorlage (`Input/Templates/LaTeX-Vorlage…/APPENDIX/appendix_content.tex`, Z. 28): Bachelorarbeit **< 50 Seiten ohne Anhang**. Das übernehmen KONVENTIONEN.md (Z. 274) und gliederung.md. KONVENTIONEN.md legt fest, dass bis zur Klärung mit dem Betreuer die SLA-Vorlage Vorrang vor der Richtlinie hat.
- Richtlinie (Wirtschaftswissenschaften, S. 20): Bachelorarbeit **40 Seiten**, Abweichung nach unten maximal 10 %. Zeilenabstand 1,5, 12 pt, Rand 3/2/3/2,5 cm. Die Vorlage setzt dagegen `\linespread{1.05}` (`SETTINGS/layout_set.sty`), die Layoutwerte weichen also ab. Die 50 Seiten gelten für das SLA-Layout, nicht für 1,5-zeilig.
- Was zählt: Textteil (Einleitung, Hauptteil, Schluss) ab Seite 1, arabisch. Titel, Verzeichnisse, Literatur und Anhang stehen nicht im Textteil (Richtlinie S. 19 f.; Vorlage „ohne Anhang"). Ob das Literaturverzeichnis mitzählt, sagt die Vorlage nicht (vermutlich nein).
- Leerseiten: `\cleardoublepage` erzeugt im Hauptteil Leerseiten, nach Stichprobe (Text-Zeilen ≤ 3) auf den PDF-Seiten 2, 4, 6, 8, 12, 16, 20, 26, 54, 122, also rund 10. Sie zählen in den 136 Seiten mit. Mit `\clearpage` (oder `openany`) entfallen sie. Zusätzlich liegen Seitenumbrüche in Kapitel 3 und 4 durch zu große Tabellen („Float too large", 6 Stellen) weit auseinander; das bläht ebenfalls auf.
- Kein Seitenplan, keine Zusage des Betreuers: Frage G4 (gliederung.md Z. 80) und F1 sind offen.

## 2. Ist (bereinigt um Leerseiten, rund)

| Kap. | Seiten laut Verzeichnis | Netto ca. | Hauptblöcke (Seitenstart) |
|---|---|---|---|
| 1 Einleitung | 1–4 | 4 | |
| 2 Stand der Technik | 5–10 | 5 | |
| 3 Methodik | 11–38 | 27 | 3.1 S.11 · 3.2 S.13 · 3.3 S.18 · 3.4 S.22 · 3.5 S.26 |
| 4 Umsetzung | 39–106 | 67 | 4.1 S.39 (8) · 4.2 S.47 (16) · 4.3 S.63 (7) · 4.4 S.70 (19) · 4.5 S.89 (10) · 4.6 S.99 (8) |
| 5 Analyse | 107–130 | 23 | 5.1 S.107 (7) · 5.2 S.114 (3) · 5.3 S.117 (3) · 5.4 S.120 (2) · 5.5 S.122 (9) |
| 6 Schluss | 131–136 | 5 | |
| Summe | 136 | ca. 126 | Soll < 50, Überschuss ca. 76 Seiten |

Kapitel 4 allein (67) überschreitet die ganze Vorgabe. Kapitel 3 (27) enthält Handbuchcharakter (Herleitungen, Anforderungsliste). In Kapitel 4 stehen 30 Tabellen (`Tabelle 4.x`), 8 davon in 4.4.

## 3. Budgetvorschlag (Summe 49)

| Kap. | Ist netto | Budget | Maßnahme in Kürze |
|---|---|---|---|
| 1 | 4 | 3 | straffen (Richtwert Vorlage 1–2, Richtlinie 1–3) |
| 2 | 5 | 4 | Auf die tragenden Quellen kürzen |
| 3 | 27 | 11 | 3.1: 2 · 3.2: 3 · 3.3: 2 · 3.4: 2 · 3.5: 2 |
| 4 | 67 | 20 | 4.1: 3 · 4.2: 4 · 4.3: 2 · 4.4: 5 · 4.5: 3 · 4.6: 3 |
| 5 | 23 | 8 | 5.1: 2 · 5.2: 1 · 5.3: 1 · 5.4: 1 · 5.5: 3 |
| 6 | 5 | 3 | |
| Summe | 131 | 49 | Der Rest (ca. 77 Seiten) wandert in den Anhang oder entfällt |

Hinweis: Die Ist-Spalte summiert 131 statt 126, weil die Kapitelzählung nach Verzeichnis die Leerseiten teils mitzählt; die Größenordnung zählt.

## 4. Vorschläge je Abschnitt, geordnet nach geringstem Informationsverlust

**Stufe 0 (kein Inhaltsverlust, ca. −10 bis −15 Seiten)**
1. `\cleardoublepage` im Hauptteil durch `\clearpage` ersetzen: −10 Seiten.
2. „Float too large"-Tabellen (03_4 Z. 165, 03_5 Z. 149, 04_1 Z. 166, 04_2 Z. 73/419, 04_5 Z. 310) umbrechen (`longtable`) oder in den Anhang legen. Leere Restseiten verschwinden.
3. `[Verweis:…]`, `TODO`, `BELEG FEHLT` bleiben, zählen aber im Seitenumfang kaum.

**Stufe 1 (Auslagern in den Anhang, ca. −35 bis −40 Seiten, Informationsverlust nur im Hauptteil)**
- Anhang A Lastenheft: Anforderungsliste aus 03_4 (Tabellen, ca. 4 Seiten von 4). Im Text bleiben Struktur (Muss/Soll/Kann), 5 bis 8 prägende Anforderungen und Verweis auf den Anhang (R-IDs).
- Anhang B Fachgrundlagen: Herleitungen und Referenzfälle aus 03_2/03_3 (Leckage, Fensterung, Schätzer, Dämpfungsformeln, Tabellen 4.13/4.16 „Herleitung im Anhang"). Im Text nur Ergebnisformel, Annahmen, Gültigkeit.
- Anhang C COM-Schnittstelle: vollständige Methoden-, Enum- und Fehlercodetabellen aus 04_1 (230 Z.) und Parametertabellen 04_2; Hauptteil nur Entwurfsentscheidung und Beispielablauf.
- Anhang D Gerätestand: Geräte-/Registry-Details, Kalibrier- und Konfigurationsparameter aus 04_3/04_6 (Terminprotokolle 2. und 23.11. sind im Text ohnehin als Anhang referenziert).
- Anhang E Prüfanleitungen und Testliste: Testmatrix und Testnamen aus 05_1, Abnahme-/Prüfanleitungen aus 05_3.
- Anhang F GUI: Bedienelemente-Tabellen und Screenshots-Serie aus 04_5 (Hauptteil: 1 Übersicht, Bedienkonzept in einem Absatz).

**Stufe 2 (Zusammenlegen von Doppelungen, ca. −15 Seiten)**
- 03_2 und 03_3: Signalverarbeitung/Betriebsschwingformen: gemeinsame Größen (Fensterung, Spektralschätzung, Einheiten) einmal definieren; 04_4 verweist darauf, statt zu wiederholen.
- 04_3 und 04_4: Datenübernahme und Auswertung teilen sich Datenmodell und Dateiformat. Datenmodell nur in 04_3, 04_4 beschreibt nur Rechenschritte.
- 04_1 und 04_2: Schnittstellenanalyse und Ansteuerung wiederholen Aufbau und Beschränkungen der COM-Schnittstelle; ein Kapitel „COM-Schnittstelle und Ansteuerung" mit gemeinsamem Rahmen.
- 05_3 und 05_1: Erprobung am Messrechner und Verifikation überlappen in Testaufbau und Statusaussagen; 05_3 auf Ergebnisse und offenen Gerätestatus (nur laut Laborbuch bestätigtes) beschränken.
- 03_5 und Kapitel 4: Softwarekonzept (Schichten, Module) und Umsetzungskapitel beschreiben dieselbe Architektur; in 03_5 nur das Konzept (Bild + Begründung), in Kapitel 4 nur Abweichungen und Details.

**Stufe 3 (Streichen, Informationsverlust im Detail, ca. −15 Seiten)**
- Kapitel 2: Doppelung zu 3.1 (LDV-Messprinzip, G2): entweder in 2 oder 3.1.
- 05_5 Bewertung (9 Seiten, kein Datenbezug, nur Rahmen): auf Zielerfüllung gegen Aufgabenstellung straffen (3 Seiten), Zeitvergleich manuell/automatisch ohne Daten entfällt oder wird ein Absatz Ausblick.
- 04_4: Darstellungsvarianten und Diagrammbeispiele (8 Tabellen/Abbildungen) auf 2 bis 3 repräsentative.
- Kapitel 6: Zusammenfassung und Ausblick dopplungsfrei (3 Seiten).

Nicht gekürzt werden sollten: Zielsetzung, Anforderungsüberblick, Architektur, Verifikation mit tatsächlich vorliegenden Ergebnissen, ehrlich benannte Grenzen (5.4).

## 5. Einschätzung zu G4

50 Seiten mit Inhalt sind machbar, wenn Anhang A bis F den Detailtiefgang aufnimmt und Leerseiten/Float-Probleme entfallen (Stufe 0 bis 2 genügen rechnerisch nicht allein: 126 − 10 − 38 − 15 = ca. 63; erst Stufe 3 und straffes Umschreiben erreichen 49). Realistisch ist das nur mit Neufassung von Kapitel 3 und 4, nicht durch bloßes Löschen; das ist erheblicher Aufwand (Kapitel 4 auf ein Drittel). Offene Punkte für den Betreuer (G4/F1):
1. Gilt „< 50 Seiten" für Textteil bei 1,05-fachem Zeilenabstand, ohne Verzeichnisse, ohne Literatur?
2. Darf ein umfangreicher Anhang (Lastenheft, Herleitungen, Schnittstellenreferenz) beigelegt werden, und wird er gelesen oder nur als Beleg gewertet?
3. Ist bei einer Softwarearbeit ein größerer Umfang tolerabel (Richtlinie nennt 40 Seiten und Abweichung nur nach unten)?
