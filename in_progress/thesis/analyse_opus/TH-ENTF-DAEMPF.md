# TH-ENTF-DAEMPF: Dämpfungsvergleich mit PSV-Peak-Anpassung entfernt (2026-12-21)

Nutzerentscheidung: Vergleich wird am Messrechner neu geprüft, bis dahin nicht in der BA. Nichts committet.

| Datei | Vorher | Nachher |
|---|---|---|
| 00_kurzfassung.tex Z. 29 | „Die Dämpfung des eigenen Modenfits liegt um einige Prozent über dem Wert der Peak-Anpassung von PSV.“ | „Ein Vergleich der Dämpfung mit der Peak-Anpassung von PSV an weiteren Messungen am Messrechner steht aus.“ |
| 00_abstract_en.tex Z. 24 | „The damping from the package's mode fit lies a few percent above the value of the PSV peak fit.“ | „A comparison of the damping with the PSV peak fit on further measurements at the measurement computer is still outstanding.“ |
| 03_3 Z. 186 | „den Vergleich mit der Peak-Anpassung der Software zeigt Abschnitt~\ref{sec:validierung-psv}.“ | „ein Vergleich mit der Peak-Anpassung der Software steht aus (Abschnitt~\ref{sec:validierung-psv}).“ |
| 05_2 Z. 20 | „Die PSV-Anzeige und die Peak-Anpassung von PSV werden am Messrechner abgelesen;“ | „Die PSV-Anzeige wird am Messrechner abgelesen;“ |
| 05_2 Unterabschnitt „Spitzen und Modenfit“ (Z. 43–49) | ζ +8,8 % / +5,0 %, PSV-Spitzen 160,7/247,7 Hz, Fitfrequenzen, Handbuch V10.1 vs. 10.4, aufloesungsbegrenzt 0,89/1,44, M11 | drei Sätze: Vergleich steht aus (Messrechner); Toleranzen nicht am Gerät geprüft (M11); alle Vergleiche beruhen auf einer Datei und einem Punkt. Label `sec:val-spitzen` bleibt. |
| 05_2 Tabelle, Zeile Spitzen | „nur zwei Spitzen, beide als auflösungsbegrenzt gekennzeichnet; Toleranzen … nicht geprüft“ | „Vergleich mit PSV steht aus; Toleranzen nicht am Gerät geprüft“ |
| 05_2 Tabelle, Zeile Modenfit | „ζ um +8,8 % und +5,0 % über PSV, keine Toleranz festgelegt“ | „Vergleich der Dämpfung mit der Peak-Anpassung von PSV steht aus; keine Toleranz festgelegt“ |
| 05_4 Z. 68–70 | ζ +8,8 %/+5,0 % über PSV, beide Spitzen auflösungsbegrenzt; zwei Spitzen reichen nicht; Ursache Handführung/Auflösungsgrenze nicht entschieden | ein Satz: Vergleich steht aus, wird am Messrechner geprüft (Verweis `sec:val-spitzen`), keine Toleranz (M11). Methodenbeschreibung Handbuch V10.1/10.4 (Z. 67) unverändert. |
| 05_5 Z. 137 (Tabelle Grenzen) | „Dämpfung … um 5–9 % über dem PSV-Wert, beide Spitzen auflösungsbegrenzt; Toleranz … nicht geprüft (M11 …)“ | „Ein Vergleich der Dämpfung … steht aus; eine Toleranz ist nicht festgelegt (Annahme M11 …).“ |
| 06_schluss Z. 45 | „ζ des Modenfits liegt 5 % bis 9 % über dem PSV-Wert, beide Spitzen sind auflösungsbegrenzt“; Stand: „… Toleranz für Spitzen ohne Kennzeichen nicht geprüft“ | „ein Vergleich der Dämpfung mit der Peak-Anpassung von PSV steht aus“; Stand: „… Dämpfungsvergleich offen“ |

Belege-Dateien: Vermerk „Dämpfungsvergleich entfernt 2026-12-21, wird am Messrechner neu geprüft“ in 00_kurzfassung, 03_3, 05_2, 05_4, 05_5, 06 und (nur Vermerk) 04_4.

## Bewusst belassen
- 04_4_auswertung_darstellung.tex Z. 99 (Tabelle M11 „Modenfit gegen Peak-Fit von PSV – offen: keine Toleranz festgelegt (Abschnitt validierung-psv)“) und Z. 250 („Der Vergleich … steht in Abschnitt validierung-psv; eine Toleranz ist dort nicht festgelegt“): Datei nicht im Auftrag genannt; ohne Zahlen. Z. 250 verweist nun auf einen Abschnitt, der den Vergleich nur als offen führt; Vorschlag: „ein Vergleich steht aus“. Belege 04_4 Z. 50, 163 enthalten noch die Zahlen (nur Vermerk).
- 04_4 Z. 173–174, 02_stand_der_technik Z. 87/102/154, 03_3 Z. 126 und Tabellen 88–97: reine Methodenbeschreibung bzw. Referenzfälle, ohne Vergleichszahlen.
- 05_1 Z. 126 (RF-P3, aufloesungsbegrenzt): Referenzfall, kein PSV-Vergleich.
- 05_2 Z. 23 „Deutung der PSV-Größen als Spitzenwerte“, Z. 45-Handbuchhinweis nur in 05_4 Z. 67 erhalten; Z. 76 „Toleranzen für den Modenfit … stehen aus“: bleibt (passt zum offenen Punkt).
- Datenweg-, Band- und H1-Vergleich (Golden File, 5,8e-8, 50,4776/50,48) unverändert.

## Lücken
- Kein leerer Abschnitt; `sec:val-spitzen` bleibt als kurzer offener Punkt. Zitierschlüssel `polytec2022psvhandbuch` entfällt in 05_2 (dort nur noch in 05_4/04_4 zitiert); keine Marker entfernt.
- 03_3 Z. 186 und M11-Tabelle (04_4) hängen weiter an der Annahme M11 „Modenfit gegen Peak-Fit“.
- Nicht kompiliert; nur statisch geprüft (Klammern/Umgebungen ausgeglichen, keine entfernten Labels referenziert).
- Humanizer-Nachpass: ersetzte Sätze sind kurz und sachlich, keine Muster auffällig; keine Skripte.
