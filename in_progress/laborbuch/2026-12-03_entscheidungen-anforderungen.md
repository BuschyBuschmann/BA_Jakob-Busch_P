# 2026-12-03 – Entscheidungen zu Anforderungen und Sicherheitskonzept

**Art:** Eigene Entscheidung (nach Gespräch mit Florian, gleicher Tag)
**Paket/Bezug:** Laborbuch 2026-12-03_betreuergespraech-florian (F1–F6); SK-3 (R-081, O13, Fragen F1–F12); AW-F1 (F1–F9); Lastenheft O1, O2, O5, O7, O8, O10, O11, O12, O14; R-040, R-072
**Commit:** 09335f6
**Beteiligt:** Jakob Busch

## Ziel
Antworten auf die offenen Fragen aus Lastenheft, Sicherheitskonzept SK-3 und Fachbewertung AW-F1 festhalten.

## Vorgehen
Fragenliste im Chat (41 Fragen), Antworten von Jakob.

## Ergebnis

| Thema | Entscheidung |
|---|---|
| Messeinstellungen (F2) | Alle PSV-Messeinstellungen in Oberfläche und Skript; .set laden **und** komplett neue Einstellungen erstellen |
| Probe-Anregung (F3) | Button startet den Shaker direkt mit den aktuellen Einstellungen am zuvor gewählten Messpunkt (wie PSV-Dauermessung); ausgegraut, bis alle Einstellungen und der Messpunkt gesetzt sind; keine gesonderte Freigabe; Amplitudengrenzen klärt Jakob mit Daniel und Florian |
| Vergleich (F4) | Bis zu 3 Messungen; zusätzlich Kennwerttabelle und Schwingformvergleich (MAC); Vorher/Nachher höchstens als Vergleichsfunktion (Frage an Daniel/Florian) |
| Lokales KOS (F5) | Normale aus der PSV-Geometrie am gewählten Messpunkt; Auswertungen werden vom Ursprungs- ins lokale KOS umgerechnet |
| Skript-Messung ohne Person (R-081) | ganz ohne Person, auch über Nacht; Verantwortung beim Prüfling; Generator per Skript erlaubt (Amplitude offen); alle mit Rechnerzugang dürfen; Freischaltung gilt je Warteschlange (Messreihe); nach Fehler bis zu 2 Wiederholungen; Trockenlauf nur der ersten Messung; Warteschlange während der Messung änderbar; bei lokal veränderter Software (git_dirty) gesperrt |
| Fehlerverhalten (O1) | Kästchen in der Oberfläche: ohne Haken pausieren und benachrichtigen; mit Haken Messung überspringen, nächste starten, benachrichtigen |
| Benachrichtigung (O10) | E-Mail an Daniel und Florian bei fertiger Messung, Abbruch und Fehlern; eigenes Mail-Konto des Rechners; Webex, wenn möglich (Zugang wird geklärt, wenn das Paket ansteht) |
| Visualisierung (R-072, O12) | keine genaue Nachbildung der PSV-Ansichten; Vorrang haben die Messeinstellungen |
| Gestrichen / zurückgestellt | KI-Assistent (R-040) gestrichen; Abgleich vorerst ohne Priorität; FE-Abgleich (V-D) entfällt (kein FE-Modell); Wiederholmessungen und Statistik keine eigene Funktion; Toleranzen O7/O8 nicht relevant (keine Abweichung beobachtet); externe Modalanalyse-Bibliothek als künftiger optionaler Punkt |
| Sonstiges | Standard-Anregung Pseudo Random; Dateinamen selbst gewählt oder `JJJJ-MM-TT_Messergebnis.svd`; Fernzugriff wird genutzt; KONVENTIONEN PSD und ddof aufgenommen |
| Reihenfolge | Messsoftware und Skript fertigstellen, parallel Auswertung; dann E-Mail/Webex; dann Jupyter-Bericht |

## Verifikation
Antworten von Jakob im Chat.

## Probleme und verworfene Ansätze
–

## Offene Punkte
- Bei Daniel/Florian: Anregungspegel (Linearität), Vorher/Nachher-Funktion, Amplitudengrenzen, Laserregeln, Prüflingsmasse, Lagerung.
- Von Jakob: Polarität Ref1 („Inv.“), Praxisbeispiele Exposé, Gliederung, Daten vom 03.12. (Montag), Volltexte Göge, Ewins, Pappa.
- Abgabetermin noch offen.

## Thesis-Bezug
3.4 Anforderungen; 3.5 Softwarekonzept; 6.2 Ausblick (Modalanalyse-Bibliothek, Jupyter).
