# Belege zu Anhang C „Versuchsprotokolle“ (Paket TH-ANH-C, Stand 2026-12-23)

Text: `in_progress/thesis/projekt/APPENDIX/anhang_c.tex`. Pfade relativ zu `in_progress/`. Quelle sind nur die drei Laborbücher der Termine am Messrechner; Rohdaten, Erkundungsberichte und Terminprotokolle unter `versuche/` wurden **nicht** gelesen oder übernommen. Betreuertermine ohne Gerät (9.11., 23.11. nachmittags, 3.12., 4.12.) sind nicht aufgenommen (Verweise darauf zeigen auf `tab:anf-quellen`).
`\belegfehlt` im Anhang: 0. `\todo` im Anhang: 1 (Kennzeichnung Rohfassung am Anfang).

Laborbuchdateien (Zeilen = Zeilen der Datei):
- L1 = `laborbuch/2026-11-02_messrechner-erster-termin.md`
- L2 = `laborbuch/2026-11-23_messrechner-com-trockenlauf.md`
- L3 = `laborbuch/2026-12-03_messrechner-skript-bandbreite.md`

| Abschnitt / Absatz im Anhang | Beleg |
|---|---|
| Einleitung: drei Termine, keine echte Messung | L2 Z. 8–9 („keine echte Messung“); L3 Z. 32 („Keine echte Messung“); L1 Z. 27 (Messungen nicht erreicht) |
| Einleitung: Gerätestand | Keine eigene Liste mehr; Verweis auf `05_3_erprobung_messrechner.tex`, Abschnitt „Gerätestand der Anforderungen“ (`sec:erprobung-geraetestand`). Echte Messung auch aus dem Skript nicht erprobt, nur ihre Ablehnung (SK20): L3 Z. 29, Z. 32. Nicht erprobt (Anregung, Probe-Anregung, `lade_set_datei` mit Betriebsartwechsel, fremde `.set`): Abwesenheit in L1–L3 (L2 Z. 55: Anregung D1–D3 nicht durchgeführt); Stand `anhang_g.tex` G.9 („offen nur `Settings.Load` mit Lademaske bei fremder `.set`“). `Settings.Load` lief in den Trockenläufen vom 23.11. mit (Ereignisprotokoll `versuche/2026-11-23_messrechner/durchgaenge/2026-11-23_161429_trockenlauf/durchgang.ereignisse.jsonl`: „gelesen nach Laden von …/test_5000Hz.set“); im Anhang nicht als eigener bestandener Test ausgegeben, da das Laborbuch dazu keine Bewertung führt |
| Kürzelliste | FG-02/FG-03, M1–M15, I1–I7, N1–N7, Stufen: L1 Z. 9, 19, 24; L2 Z. 12–17; Annahmen: `anhang_f.tex` `tab:ausw-annahmen`. AM1–AM7 = Laborbuch „Animation M1–M7“ (L2 Z. 15, 37–38), im Anhang umbenannt wegen Kollision mit den Annahmen M1–M15; Laborbuchbezeichnung im Anhang genannt, keine fremden Verweise betroffen (Suche in Kapiteln und Anhängen). W1/W2: L2 Z. 39; W3–W10, X1, B5, AV: L2 Z. 55 (nicht durchgeführt); Inhalte aus `versuche/naechster-termin_messrechner/pruefanleitung_auswerten.md` (W-Tabelle), `pruefzettel.md` (X1 Desktop-Modus, B5 `PolyMath.PeakFit` per COM, AV-Anleitung) – nicht aus dem Laborbuch, W10 dort nicht eingesehen („Darstellung und Bedienung“ ist eine Zusammenfassung von W3–W9); O13: `anforderungen/lastenheft.md` Z. 155; D1–D3: L2 Z. 55; SK8–SK24: L3 Z. 11 |
| C.1 Art, Zeit, Ziel | L1 Z. 3, 9 |
| C.1 Aufbau und Softwarestand | L1 Z. 5 (Wheel 530af41, `git_dirty: false`), Z. 12 (venv, Internet), Z. 20 (PSV 10.2/10.3/10.4, laufend 10.4.0.1), Z. 26 (Blech, Impedanzkopf, Referenzfaktoren, Shaker) |
| C.1 Vorgehen | L1 Z. 12–16 |
| C.1 Ergebnisse: Installation I1–I7 | L1 Z. 19 |
| C.1 COM nicht registriert, Release Notes | L1 Z. 20 (Lizenzangabe im Laborbuch nicht übernommen); Release Notes liegen nicht vor, Verweis auf Anhang F (`\belegfehlt` dort) |
| C.1 Startmodi | L1 Z. 21 (`/Acquisition`, `/Desktop`); der Zusatz `/german` in Anhang F steht nicht im Laborbuch |
| C.1 Frequenzachse falsch | L1 Z. 22 |
| C.1 Leser gegen PSV | L1 Z. 23 |
| C.1 Annahmen M1–M15 | L1 Z. 24 |
| C.1 Peak-Anpassung | gestrichen (siehe „Nicht übernommen“) |
| C.1 Nicht erreicht | L1 Z. 27 |
| C.1 Abweichungen und offene Punkte | L1 Z. 34–38 (Probleme), Z. 44–45 (Offene Punkte) |
| C.2 Art, Ziel, Aufbau | L2 Z. 3, 5, 8–9; Z. 13 (Wheel, venv, zweite venv) |
| C.2 Vorgehen | L2 Z. 11–19 |
| Tab. C.1, Zeile A0 / A1 | L2 Z. 25–26 |
| Tab. C.1, B1 / B2, T0 / ohne Messköpfe | L2 Z. 27–29 |
| Tab. C.1, T1 | L2 Z. 30 |
| Tab. C.1, B3 | L2 Z. 31 |
| Tab. C.1, T2 | L2 Z. 32 |
| Tab. C.1, Test 1 bis 3, Test 7 | L2 Z. 33–36; Index 0 (1,07·10⁻¹⁰ m): L2 Z. 34; Vermerk „Stand des Termins“ bei Test 3: Muster `anhang_g.tex` Test 3 (ADR-052) |
| Tab. C.1, Spalte Bewertung | „bestätigt“ = Laborbuch „Bestätigt: ja“, „ohne Angabe“ = „–“ (L2 Z. 23–39); Gegenprüfung C gegen G.9, 4.1, 5.3: C ist laborbuchtreu |
| Tab. C.1, Animation M1–M6, M7 | L2 Z. 37–38 |
| Tab. C.1, W1/W2 | L2 Z. 39 |
| C.2 Abweichungen | L2 Z. 46–50 |
| C.2 Offene Punkte | L2 Z. 52–56 |
| C.3 Art, Ziel, Aufbau | L3 Z. 3, 5, 8–9, 11–14 |
| Tab. C.2 (alle Zeilen) | L3 Z. 20–30; SK20 mit Vermerk „Stand des Termins“ (R-081 im Code seither mit Freigabe, `anhang_g.tex` Z. 187) |
| „Eine echte Messung war an diesem Tag nicht möglich“ | L3 Z. 32 |
| C.3 Abweichungen | L3 Z. 37–40 |
| C.3 Offene Punkte | L3 Z. 42–48 |

## Stichprobe (Kriterium C-2)

1. „T1: 318 Zugriffe, keine Verweigerung; Köpfe PSV-I-680/690/690; Generator aus, Amplitude 1 V; bestanden“ → L2 Z. 30.
2. „T2: 5600 Hz still nicht übernommen (zurückgelesen 5000 Hz); 4000 Hz ‚Ungültiger Wert‘ (HRESULT −2147352567); 6250 Hz mit Mittelung 5 fertig, ‚Bis‘ blieb 5 kHz; bestanden mit Befund“ → L2 Z. 32.
3. „4000 Hz: Trockenlauf vollständig, Von 0 / Bis 4000 gesetzt; Ablehnung vom 23.11. trat nicht mehr auf; bestanden“ → L3 Z. 24.

## Wörtlich übernommene Bewertungen

„bestanden“ steht nur dort, wo das Laborbuch es führt (L2: T1, Test 1–3, Test 7, W1/W2; T2 „bestanden mit Befund“; Animation M7 „UI-38 nicht bestanden“; L3: alle Zeilen). Die Laborbuchangabe „Bestätigt: ja“ (A0, A1, B3) steht im Anhang als „bestätigt“; „–“ als „ohne Angabe“. Für L1 führt das Laborbuch kein „bestanden“ außer I1–I7; „Kein Hardwaretest der Software am Gerät bestanden“ steht dort in Z. 27.

## Nicht übernommen (Auswahl, Kürzung für den Umfang)

**Gestrichen am 2026-12-23 (TH-ANH-C-KORR):** PSV-Peak-Anpassung an Label 132 (160,7 Hz mit ζ 1,319·10⁻³ bzw. 1,242·10⁻³; 247,7 Hz mit ζ 1,321·10⁻³), eigener Fit mit ζ um 5 bis 9 % höher und „beide Spitzen sind auflösungsbegrenzt“ (L1 Z. 25). Grund: Der Dämpfungsvergleich ist am 21.12. bis zur Gegenprobe am Messrechner aus der Arbeit entfernt (`thesis/analyse_opus/TH-ENTF-DAEMPF.md`); die Aussage „auflösungsbegrenzt“ trägt ohne den Vergleich nicht und ist im Laborbuch Ergebnis der Nachrechnung (P0b), keine Beobachtung des Termins.

L1: Lizenz und Optionen, Fotos, Erkenntnis des Nutzers (Z. 41), Vermutung zum Vorzeichenbefund (Z. 40). L2: 3D-Abgleich Index 0 und 2D-Abgleich in der Tabelle (Offene Punkte nennen Index 0 und 2), SHA-256-Werte, Kopfdaten der Köpfe (Seriennummern, Firmware), Messwerte der Animation außer Bildzeiten und Bildraten (Phasenregler, Datenzeiten, max-Werte). L3: Pfad der Sperrdatei, Prüfsummen.

## Lücken

- Rohdaten, Erkundungsberichte, Fotos und Screenshots der Termine sind nicht eingebunden (Abbildungen nur per Skript, siehe KONVENTIONEN); Fotos des Aufbaus vom 2.11. sind vorhanden (`versuche/2026-11-02_prototyp/fotos/`; L1 Schritt 4), aber nicht ausgewählt und nicht eingebunden; der Anhang nennt sie in einem Satz (`\xrefoffen` in `04_6_versuchsaufbau.tex` bleibt Sache des Verfassers).
- Nicht im Laborbuch: Wer oder wann die COM-Registrierung zwischen 2.11. und 23.11. durchgeführt hat (siehe `04_1_com_schnittstelle.tex`).
- Daten des 3.12. (`termin_2026-12-03\daten`, `daten_skript`) waren laut Laborbuch (L3 Z. 47) noch nicht gesichert; der Verfasser sollte das ergänzen oder streichen.

## Nachtrag FINAL-TH-1 (2026-12-29)

Geht den Angaben oben vor.

- `\todo` am Anfang gestrichen, `\todo` und `\belegfehlt` im Anhang jetzt 0. Die Prüfung der Protokolle durch den Verfasser ist weiter offen.
- Rechnername, `git_dirty`, Git-Hash der Selbsttests und Repository-Stand gestrichen (stehen in L1 bis L3); Build-Kennungen der installierten Pakete bleiben.
- Ergebnistabellen aus Anhang G entfallen; `sec:app-pr-termine`, `tab:erprobung-23-11` und `tab:erprobung-03-12` sind Zweitlabels in diesem Anhang.
- Kürzel O13, X1, B5, AV gestrichen und im Text ausgeschrieben, UI-38 ergänzt.

## FINAL-TH-4 (2026-12-30): Korrektur nach Re-Gutachten

Hinweis zum Stand der Annahmen M7, M3 und M9 ergänzt.
