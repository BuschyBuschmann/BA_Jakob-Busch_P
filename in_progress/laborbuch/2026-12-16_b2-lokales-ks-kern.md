# 2026-12-16 – B2 Lokales Koordinatensystem, Kern (R-070, K1 bis K3)

**Art:** Arbeitspaket
**Paket/Bezug:** Gesamtplan `in_progress/planung/2026-12-10_PL-SW_gesamtplan-software.md` (B2); R-070 (Muss); Fachgrundlage `in_progress/fachgrundlagen/FG-06_lokales-koordinatensystem.md` (vom Nutzer am 2026-12-16 freigegeben, L1 bis L6); Plan `in_progress/planung/2026-12-16_B2_plan-lokales-ks.md` (freigegeben); Design-Brief `in_progress/planung/2026-12-16_B2_design-brief-lokales-ks.md` (Freigabe laut Nutzer 2026-12-16, Datei trägt noch den Status „BRIEF ZUR FREIGABE“); Nachverfolgung `in_progress/anforderungen/nachverfolgung.md` (R-070)
**Commit:** 411e5fe (`B2 R-070: lokales Koordinatensystem, Kern K1-K3 (lokal_ks, ks-Parameter, amplitude_lokal)`; letzter Code-Stand, auf den sich dieser Eintrag bezieht; enthält laut Auftrag auch die Korrektur K-B2)
**Beteiligt:** software-engineer (sonnet) für Umsetzung und Korrektur K-B2; reviewer (sonnet) für Review; strukturdynamik-experte (sonnet) für Fachgrundlage FG-06 und Fachabnahme; Planung (sonnet); ui-designer (sonnet) für den Design-Brief; Nutzer (Entscheidungen, siehe unten); Orchestrator; Dokumentation (Subagent, haiku 5.5)

## Ziel
- Der Nutzer wählt einen Messpunkt p0. Die z-Achse des lokalen Systems ist die Flächennormale der PSV-Geometrie in diesem Punkt; x und y liegen tangential (R-070, Muss).
- Auswertungen (Schwingform, Spektrum, FRF, Animation, Kennwerttabelle) sollen optional im lokalen System rechnen; ohne Angabe bleibt das Verhalten unverändert (`ks=None`).
- Abgrenzung: GUI-Anbindung (G1) und Export sind nicht Teil dieses Eintrags.

## Vorgehen
1. Plan B2 durch software-engineer (sonnet) erstellt, vom Nutzer freigegeben (K1 und K2).
2. Fachgrundlage FG-06 durch strukturdynamik-experte (sonnet), vom Nutzer am 2026-12-16 freigegeben. Festlegungen: ein lokales KS am gewählten Punkt (L1); x' ist die projizierte globale x-Achse, die Normale kommt aus dem Elementnetz (L2, L3); Umfang CPH, H1, CP, Schwingform, Animation, Ellipse, Amplituden je Komponente (L4); Sicherheitsgrad „plausibel“ mit Hinweis „M12 Annahme“ bis zum Gerätetest (L5); Option „Normale umkehren“ (L6).
3. Weitere Nutzerentscheidungen zum Umfang (2026-12-16): die Animation dreht auch die Orte; die Kennwerttabelle nimmt die lokalen Amplituden gleich mit auf; die Schwelle τ = 0,1 für die Tangentialkomponente ist fest; der Export bleibt unverändert.
4. Design-Brief durch ui-designer (sonnet) erstellt, vom Nutzer freigegeben. Festgelegt: Der KS-Punkt ist der in der Punktliste gewählte Punkt; in Ansicht 4 wird der Bezugspunkt mit angebunden. Die Umsetzung in der GUI (G1) läuft noch.
5. Umsetzung durch software-engineer (sonnet), Commit 411e5fe (11 Dateien, 1682 Zeilen eingefügt, 23 entfernt):
   - neu: `software/src/ldv_automation/auswertung/lokal_ks.py` (391 Zeilen), Konstruktion von R aus der Normalen (Vorzeichen über `e_ref`, Ersatzachse y_g bei zu kleiner Tangentialkomponente, Kennzeichen `orientierung_unsicher` und `tangentialachse_ersatz`), Anwendung R·D auf Amplituden, R(r − r_p0) auf Orte
   - geändert: `auswertung/gesamt.py` (`schwingform_aus`), `auswertung/jobs.py`, `auswertung/kennwerte.py` (`erstelle_kennwerttabelle`, lokale Amplituden `amplitude_lokal`), `auswertung/laden.py` (`Geladen.elemente`), `darstellung/animation_daten.py` (`animation_daten`), `darstellung/auswahl.py` (`spektrum_daten`, `frf_daten`)
   - Tests neu: `software/tests/auswertung/test_aw_lokal_ks.py`, `software/tests/auswertung/test_aw_lokal_ks_kennwerte.py`, `software/tests/darstellung/test_dar_lokal_ks.py`
   - ks-Parameter (Default `None`) in `schwingform_aus`, `spektrum_daten`, `frf_daten`, `animation_daten`, `erstelle_kennwerttabelle`; geändert ist außerdem `auswertung/jobs.py` (u. a. `vergleich_job`).
6. Review durch reviewer (sonnet): FREIGABE MIT AUFLAGEN, nur MINOR.
7. Fachabnahme durch strukturdynamik-experte (sonnet) gegen die freigegebene FG-06: alle Punkte erfüllt.
8. Korrektur K-B2 durch software-engineer (sonnet), laut Auftrag umgesetzt: Prüfung der Komponentenreihenfolge, `assert` durch eine explizite Prüfung ersetzt, Feld `n_punkte_lokal`, Selbstprüfung R·Rᵀ = I (Toleranz `DREHUNG_TOL`, Fehler bei Verletzung), Referenzfall-Toleranz 5·10⁻¹¹ (halbe Einheit der letzten Stelle der FG-06-Zahlen). Ein erneuter Review nach K-B2 ist nicht protokolliert.

## Ergebnis
- Der Kern K1 bis K3 ist im Code vorhanden (`lokal_ks.py`, ks-Parameter in den fünf Funktionen, `amplitude_lokal`, `Geladen.elemente`).
- Lineare Antwortkomponenten (CPH, H1, CP) werden transformiert, nichtlineare (AP, √AP, ABS, H2, Hv, γ²) nicht (FG-06 3.3).
- Laufzeit der Transformation laut Umsetzungsbericht gemessen mit timeit: 6,8 bis 33 ms. Ein eigener Rechenjob ist damit nicht nötig (Plan: „vorläufig, zu messen“).
- Nicht geändert: Export (Nutzerentscheidung).

## Verifikation
- Die folgenden Zahlen stammen aus dem Auftrag bzw. dem Umsetzungsbericht. Sie wurden für diesen Eintrag nicht neu ausgeführt.
- Standardlauf: 4835 bestanden, 1 übersprungen.
- GUI-Lauf: 874 bestanden.
- Review: FREIGABE MIT AUFLAGEN (nur MINOR, siehe Schritt 6).
- Fachabnahme gegen FG-06: alle Punkte erfüllt.
- Referenzfälle als Tests: `test_aw_lokal_ks.py`, `test_aw_lokal_ks_kennwerte.py`, `test_dar_lokal_ks.py`.
- Am Gerät ist nichts bestätigt.

## Probleme und verworfene Ansätze
- Keine Angaben zu verworfenen Ansätzen vorliegend außer der Korrektur K-B2 (Schritt 8). Ob K-B2 aus dem Review oder aus der Fachabnahme stammt, ist im Repo nicht protokolliert.

## Offene Punkte
- **Am Messrechner nicht bestätigt:**
  - Orientierung der Achsen x und y am echten Gerät (M12).
  - Qualität der Normalen an Randpunkten: Abweichung bis ca. 2° (M12/M13).
- **Keine PSV-Referenz** für das lokale KS vorhanden. Die Gegenprobe gegen PSV steht aus.
- **RF-L8** ist nur ein Regressionswert, kein unabhängiger Referenzwert.
- **Literaturbeleg** für die Orthonormalbasis (RA-1) fehlt noch.
- **GUI G1** (Punkt aus der Punktliste, Ansicht 4, Statuszeile, Hinweisband) ist nicht umgesetzt.
- **Design-Brief:** Die Datei `2026-12-16_B2_design-brief-lokales-ks.md` trägt noch den Status „BRIEF ZUR FREIGABE“. Die Freigabe des Nutzers vom 2026-12-16 ist im Register festzuhalten, sobald die Datei aktualisiert wird.
- **ADR-Kandidaten** (nicht angelegt, nur hier genannt; Entscheidung durch den Nutzer; Quelle Plan B2, Abschnitt 10):
  - ADR-A: Tangentialachse (Projektion von x_g mit Ersatzachse y_g, τ = 0,1) gegen kürzeste Drehung z_g → n gegen nutzerdefinierte Richtung. Dazu Variante E (ein KS für alle Punkte) gegen P (je Punkt). E/P betrifft die Anzahl der Systeme, die Achsenwahl die Drehung um n; beides sind getrennte Entscheidungen. L1 ist in FG-06 bereits mit E entschieden.
  - ADR-B: Anbindung als optionaler Parameter `ks` (Default `None`) gegen ein transformiertes `Messdaten`-Objekt (dort würden AP, ABS und Kohärenz stillschweigend falsch weitergereicht).
  - ADR-C (klein): Elemente über `Geladen.elemente` statt Normalen aus dem Job; τ als Modulkonstante statt `SchwellenStufe2`; D im `LokalesKs` gespeichert.
- **Nicht umgesetzt:** eigener Rechenjob. Die Laufzeitmessung spricht dagegen, ist aber nur als Vorausmessung dokumentiert.

## Thesis-Bezug
- Kapitel 4.4 (vorläufig): Auswertung und Darstellung, lokales Koordinatensystem.
- Fachgrundlage FG-06 als Grundlage der Methodik; Kapitelzuordnung in `in_progress/kapitel-map.md` (Zeile 4.4) nachgetragen.
