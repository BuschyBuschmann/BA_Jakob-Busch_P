# Sichtungsliste für Sonntag (Stand 2026-12-17)

Quellen: `TODO.md` (Abschnitt 4a), `git status --short`, `in_progress/kapitel-map.md`, `in_progress/thesis/*_belege.md`, `in_progress/ki-nutzung.md`. Nichts ist committet. Zählung `\belegfehlt` per grep, ohne die `\providecommand`-Definitionszeile.

## 1. Dateiliste ungesichteter, ungecommitteter Stände

Gutachtenstand laut Registern (`ki-nutzung.md`, `TODO.md`). Stand nach den Re-Gutachten vom 2026-12-17.

| Datei | Zweck | Gutachtenstand |
|---|---|---|
| `in_progress/thesis/04_1_com_schnittstelle.tex` und `_belege.md` | Rohfassung 4.1 COM-Schnittstelle | G1 FREIGABE MIT AUFLAGEN (3 MAJOR); Korrekturen K1/K2 erledigt; Re-Gutachten G2: FREIGABE MIT AUFLAGEN (kein MAJOR offen; Auflagen: 4 `\belegfehlt`, Anhang „Protokolle der Messtermine“, Abschnitt 5.4 fehlt). Kein weiteres Gutachten nötig. |
| `in_progress/thesis/04_2_ansteuerung_warteschlange.tex` und `_belege.md` | Rohfassung 4.2 Ansteuerung und Warteschlange | G1 FREIGABE MIT AUFLAGEN; K1, K2 umgesetzt; Re-Gutachten FREIGABE MIT AUFLAGEN, Kleinkorrektur TH-4.2-K2 erledigt (kein weiteres Gutachten). Doppelsatz Z. 44 durch Verweis auf 4.1 ersetzt. |
| `in_progress/thesis/04_3_datenuebernahme.tex` und `_belege.md` | Rohfassung 4.3 Datenübernahme | G1 FREIGABE MIT AUFLAGEN (2 MAJOR); K1, K2, K3 erledigt; Re-Gutachten G2 FREIGABE MIT AUFLAGEN (nur redaktionell, in K3 behoben). Offen: `\belegfehlt` zur CFB-Spezifikation. |
| `in_progress/thesis/04_4_auswertung_darstellung.tex` und `_belege.md` | Rohfassung 4.4 Auswertung und Darstellung | G1 FREIGABE MIT AUFLAGEN; Korrekturen erledigt; Re-Gutachten FREIGABE; N1–N4 umgesetzt. Humanizer-Durchlauf „Formal“ siehe Register. |
| `in_progress/thesis/04_5_benutzeroberflaeche.tex` und `_belege.md` | Rohfassung 4.5 Benutzeroberfläche | G1 FREIGABE MIT AUFLAGEN; K1 umgesetzt; Re-Gutachten FREIGABE (2 Nitpicks offen: UI-38-Wortlaut Z. 320, „Hinweis für den Verfasser“ Z. 261). |
| `in_progress/thesis/05_1_verifikation_software.tex` und `_belege.md` | Rohfassung 5.1 Verifikation der Software | G1 FREIGABE MIT AUFLAGEN (2 MAJOR); Korrektur TH-5.1-K1 erledigt; Re-Gutachten G2 FREIGABE MIT AUFLAGEN (V&V-Quelle fehlt, Aussagen des Verfassers zu bestätigen, Testzahlen-Tabelle zu entscheiden). |
| `in_progress/thesis/05_2_validierung_psv_rohfassung.tex` | Rohfassung 5.2 Validierung gegen PSV | Re-Gutachten FREIGABE MIT AUFLAGEN (16.12., laut Register/TODO); Auflagen noch nicht geprüft; keine `_belege.md`; eine Formulierung („H1 aus Polytec File Access“) wurde in TH-4.3-K1 angepasst. |
| `in_progress/thesis/verzeichnis_vorschlag_04_4.tex` | Verzeichnisvorschlag zu 4.4 | Kein Gutachten. |
| `in_progress/entscheidungen/ADR-042` bis `ADR-050` (untracked) | Entscheidungen zu Freischaltmodell, Fehlerstrategie, Generator-Sperre, lokales KS, Zeitdaten, Importerlaubnis, Achsenabgleich | Kein Gutachten. Inhalt laut TODO noch nicht gesichtet. Anlage freigegeben. |
| `in_progress/planung/2026-12-02_auswertungen_uebersicht.md` und `.docx` (geändert) | Funktionsübersicht Auswertung | Kein Gutachten. |
| `in_progress/planung/2026-12-03_bedienung_skriptanbindung.md` und `.docx` (geändert) | Funktionsübersicht Bedienung und Skriptanbindung | Kein Gutachten. |
| `in_progress/planung/2026-12-17_A8_plan-r024-achsenabgleich.md` (untracked) | Plan R-024 Achsenabgleich | Plan freigegeben (laut Register); Umsetzung im Simulator, Review FREIGABE MIT AUFLAGEN, Korrektur A8-K1. Am Gerät offen. |
| `in_progress/literatur/literatur.bib` (geändert), `leseliste.md` (geändert), `polytecbem.md` und `polytecpfa.md` (untracked) | Literatur und Quellenprüfung | Kein Gutachten. |
| Doku: `TODO.md`, `in_progress/kapitel-map.md`, `in_progress/ki-nutzung.md`, `in_progress/anforderungen/nachverfolgung.md` (geändert) | Pflegestände | Kein Gutachten. |

## 2. Empfohlene Sichtungsreihenfolge

Die Prioritäten folgen dem Stand der Gutachten und der Abhängigkeit (Entscheidungen vor Text). Eine Dauerschätzung entfällt: Aus den `.tex`-Zeilenzahlen lässt sich kein verlässlicher Seitenumfang ableiten.

1. **Hoch:** ADR-042 bis ADR-050. Sie bilden die Grundlage für 4.2, 4.4 und 4.5 und sind noch nicht gelesen.
2. **Hoch:** 05_2 (Re-Gutachten FREIGABE MIT AUFLAGEN laut Register, Auflagen noch ungeprüft).
3. **Hoch:** 04_4 (größter Abschnitt, 639 Zeilen). Offen sind die fehlenden Volltexte; Re-Gutachten FREIGABE.
4. **Mittel:** 04_2 und 04_5 (beide FREIGABE bzw. FREIGABE MIT AUFLAGEN, Korrekturen erledigt).
5. **Mittel:** 05_1 (Testzahlen-Tabelle entscheiden, Verfasseraussagen bestätigen).
6. **Mittel:** 04_1 und 04_3 (Korrekturen erledigt, Re-Gutachten FREIGABE MIT AUFLAGEN).
7. **Niedrig:** Funktionsübersichten (.md und .docx), Plan R-024, Literatur und Doku-Pflegestände, verzeichnis_vorschlag_04_4.tex.

## 3. Offene Nutzerfragen je Datei

Zählung `\belegfehlt` im Text (ohne Definitionszeile): 4.1: 4, 4.2: 1, 4.3: 1, 4.4: 8, 4.5: 3, 5.1: 2, 5.2: 0. Gesamt 19. Die Belegdateien können weitere Lücken enthalten, die nicht als Marker im Text stehen.

- **4.1:** CHM-Themen gegenlesen (TODO 4a). Quelle learn.microsoft.com (MS-CFB) und Volltext ISO/IEC/IEEE 24765 oder Oberkampf/Roy klären (Netzfreigabe oder PDFs).
- **4.2:** Absatz zu R-003/ADR-030 behalten? Gerätestand-Tabelle 4.2.8 nach 5.3 oder 5.4 verschieben? Basic-Engine-Manual-Version bestätigen.
- **4.3:** Prüfdatei-Sollwerte in 4.3 ja oder nein? Fenster und Mittelung sind laut `kapitel-map.md` offen.
- **4.4:** Volltexte fehlen für Bendat/Piersol, Ewins/Maia und Allemang. Zuordnung von MAJOR und MINOR 1 bis 2 in der Belegliste ist nicht protokolliert. Widerspruch in `kapitel-map.md` zu R-075/R-076 („nicht in der Oberfläche“) und Laborbuch 2026-12-16_b1.
- **4.5:** Programmstart ohne gültiges Adressbuch bestätigen. Dateiname-Zeichensatz und Länge 100 bestätigen.
- **5.1:** Testzahlen-Tabelle behalten oder streichen (Gutachter empfiehlt Streichung oder frischen Lauf mit Git-Hash).
- **5.2:** Stand der Re-Gutachten-Auflagen prüfen. Volltexte sind laut TODO nur teilweise belegt. Verweise auf Anhang und Dokumentation sind Platzhalter.
- **Übergreifend (TODO 4a):** `\DeclareSIUnit{\px}{px}` in der Institutsvorlage bestätigen. Wer hat wann `/regserver` ausgeführt? Release Notes PSV 10.4 und Handbuch 10.4 vom Messrechner besorgen.

## 4. Commit-Paket

Nach der Sichtung folgt ein Commit-Paket. Bisher ist nichts committet. Die Sichtung entscheidet, was in das Paket kommt.
