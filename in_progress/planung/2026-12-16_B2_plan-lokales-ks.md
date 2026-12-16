<!-- Paket B2-PLAN (software-engineer), Typ Planung, 2026-12-16. Status: PLAN ZUR FREIGABE. Am Repository wurde nichts geändert außer dieser Datei. Grundlage: FG-06 (freigegeben 2026-12-16), Lastenheft R-070, KONVENTIONEN.md, Code-Stand der Auswertung (nur gelesen). -->

# Plan: R-070 Lokales Koordinatensystem am gewählten Punkt (B2)

## 0 Befunde am Code (belegt, nur gelesen)

- `bezug3d.element_normalen`/`punkt_normalen`/`zerlege`/`bahnellipse`/`komponentenbezug` existieren und sind getestet; `komponentenbezug` wird nur von `stufe2.werte_stufe2_aus` (Export) benutzt, **nicht** von der GUI. Die GUI kennt heute keine Normalen.
- `daten.Messdaten`/`Punkte` enthalten **keine Elemente** (nur `index`, `label`, `koordinaten_m`). Elemente liegen im Leser (`svd_lesen.dekodiere_elemente`, `SvdMessung.elemente`, `svd_adapter.elemente_aus_svd_messung`), laufen aber nicht in `Geladen`/`lese_job` (`jobs.py`). Für die GUI müssen sie also zusätzlich geliefert werden.
- `AnnahmenStufe2.drehung_komponenten` (M12, D) wird nur in `bezug3d.komponentenbezug` angewendet. `schwingform_aus` (`gesamt.py:311`), `animation_daten` (`darstellung/animation_daten.py:490`) und `spektrum_daten` (`darstellung/auswahl.py:346`) rechnen mit den Rohkomponenten und geben M12 nur als Statuseintrag weiter. Ein lokales KS muss daher **R·D** anwenden (FG-06 7, Reihenfolge erst D, dann R); bei D = I (Voreinstellung) ist das R.
- `auswerten_reiter._annahmen_stufe2()` liefert fest `AnnahmenStufe2()`; die GUI hat 6 Ansichten (1 Spektrum, 2 FRF, 3 Tabelle, 4 Schwingform/Animation, 5 Diagramm/Serien, 6 Vergleich), `KOMPONENTEN = X, Y, Z, 3D` ist in GUI und Darstellung fest verdrahtet.
- Hintergrundrechnungen: nur `hintergrund.ProzessAusfuehrer` (ADR-022). Importrichtung: `auswertung` Qt-frei (nur NumPy, olefile, `protokoll.version`); `darstellung -> auswertung`; `gui -> auswertung, darstellung, hintergrund`.

## 1 Modulschnitt

**Neu: `software/src/ldv_automation/auswertung/lokal_ks.py`** (Qt-frei, nur NumPy und `.annahmen`, `.bezug3d`, `.daten`):
- `LokalesKs` (frozen dataclass): `drehung` R (3,3, Zeilen = x', y', z' im Geometrie-KS), `normale` (3,), `punkt` (Index), `label`, `umgekehrt`, `tangentialachse_ersatz`, `orientierung_unsicher`, `hinweise`, `annahmen` (M12/M13-Einträge, Sicherheitsgrad „plausibel“, Hinweis „M12 Annahme“ solange Status ≠ bestätigt).
- `konstruiere_ks(normale, *, e_ref, umkehren=False, tangential_min=TANGENTIAL_MIN)`: reine Konstruktion nach FG-06 4 (Schritte 1–3, Umkehr = `diag(1,-1,-1)·R`). `ValueError` bei Form ≠ (3,), NaN/Inf, Nullvektor. `TANGENTIAL_MIN = 0.1` als benannte Modulkonstante (Konvention, U1; kein neues Feld in `SchwellenStufe2`, damit `eintraege()`/Export nicht berührt werden).
- `ks_am_punkt(koordinaten_m, elemente, punkt, *, annahmen2, schwellen2, umkehren)`: nutzt `element_normalen`/`punkt_normalen` **unverändert**; NaN-Normale (ohne Element, Nullsumme, entartet) → `ValueError("kein lokales KS …")` mit Hinweistext, **keine** Ersatz-Identität.
- `drehe_nach_lokal(v, ks, *, d=None)` / `drehe_nach_ursprung`: `(..., 3)` komplex, `einsum`, wirkt auf die letzte Achse, Einheit unverändert, NaN pro Punkt über alle drei Komponenten (RF-L5g). `drehe_orte(x, ks, *, ursprung_m=None)`.
- Bewusst **kein** AP/H2/Hv/γ²-Pfad: nicht transformierbare Größen liefern in der Darstellung `DarstellungsFehler` mit Hinweistext (→ GUI „–“).

**Schnittstelle zu den Ansichten (kleinster Eingriff, Default None = bitgleich wie heute):** optionaler Parameter `ks: LokalesKs | None = None` (+ `d`) an
- `gesamt.schwingform_aus` (Hook an der Stelle, an der `amplitude_3d` (P,3,K) gebaut wird, vor `betriebsschwingform`; ohne gültige Phase und mit `ks` → Fehler, da nur √AP vorhanden) → damit sind **Schwingform, Animation und Bahnellipse** (Invarianz, Achse dreht mit) mit einem Hook abgedeckt;
- `darstellung.auswahl.spektrum_daten` (Ansicht 1: `|CPH|` je lokaler Komponente; Größe „leistung“ → nicht transformierbar; Punktmittel = Betragsmittel **nach** Transformation neu gebildet) und `frf_daten`/`PaarCache` (Ansicht 2: H1 linear transformierbar; Kohärenz je lokaler Komponente nicht → „–“);
- `animation_daten` reicht `ks` an `schwingform_aus` durch und fügt den M12-Eintrag/Hinweise zu `AnimationsDaten.annahmen` hinzu.
Komponentenbeschriftung x', y', z' entsteht nur in der Darstellungsschicht; interne Schlüssel `X/Y/Z` bleiben.

## 2 Datenfluss

Datei → `lese_job` (Stufe A): `Geladen` bekommt ein **optionales** Feld `elemente` (112 Vierecke, klein) → GUI hält es neben `Messdaten` → Nutzer wählt Punkt + Schalter „Lokales KS“ (+ „Normale umkehren“) → GUI-Zustand (Qt-frei, Muster `achsen_zustand.py`) ruft `ks_am_punkt` auf (Hauptprozess) → `LokalesKs` geht als Parameter in die drei Darstellungsfunktionen; Stempel/Cache-Schlüssel der Ansichten erhalten (Punkt, umgekehrt, D) → Neuzeichnen bei Änderung. Hinweise und „M12 Annahme“ erscheinen im Hinweisband/Bildstempel (KONVENTIONEN: Sicherheitsgrad unverändert anzeigen, jede Ausgabe nennt Quelle).

## 3 Rechenjob: nein (vorläufig, zu messen)

R·v kostet O(9·P·K) je Auswertung (P = 135; Schwingform nur eine Linie). Normalen und R für einen Punkt sind Millisekunden. Kein neuer Job, kein Pickle von Feldern. **Verifikation in Etappe K2:** `timeit` von `spektrum_daten` mit KS an der Beispieldatei; Schwelle ≈ 100 ms, darüber → Job über `ProzessAusfuehrer` (dann Teilgrößen ≤ 4 MiB). Ob das in der Praxis reicht, ist **ungemessen**.

## 4 GUI-Eingriffe (nur benannt; ein `ui-designer`-Brief ist empfohlen)

(a) Punktwahl für das KS und Schalter „Lokales KS“ je Ansichtsgruppe 1/2/4 (neue Nutzerführung, Gruppe in der Auswahlspalte AD); (b) Kästchen „Normale umkehren“; (c) Hinweisband (`gui/hinweisband.py`): „M12 Annahme“, `orientierung_unsicher`, `tangentialachse_ersatz`, „kein lokales KS“ (Punkt ohne Element); (d) Komponentenkästchen/Achsen/Legenden x', y', z' (feste `KOMPONENTEN` an mehreren Stellen), „–“ + Tooltip für nicht transformierbare Größen (AP/√AP, Kohärenz, H2/Hv); (e) Bildstempel/Beschriftung nennt KS, Punktlabel, Normalenquelle; (f) `auswerten_reiter.py` hat ~4000 Zeilen: Eingriffe nur über kleine neue Qt-freie Module + minimale Anbindung. Anzeigeformat nach KONVENTIONEN (4 signifikante Stellen, Winkel in Grad).

## 5 Referenzfälle als Tests (`tests/auswertung/test_aw_lokal_ks.py`)

| Test | Prüfung | Toleranz (begründet) |
|---|---|---|
| RF-L1 | R = I exakt, v' = v | `array_equal` (t = x_g, exakt) |
| RF-L2 | R, v', ‖v'‖, ‖v_t‖ (= FG-03 RF-G1) | atol 1e-12 (Rundung ~1e-16) |
| RF-L3 | R·n = (0,0,1), det = 1, Hin/Rück, ‖RRᵀ−I‖ | atol 1e-12 |
| RF-L4a/b | Kugel: Variante E am Nachbarpunkt; Netzfall h = 5° (Winkel ≤ 0,3°, |v'xy| ≤ 5,2e-3, v'z ≥ 0,99998) | 1e-12 bzw. fachliche Schranke (Diskretisierung) |
| RF-L5a–g | Ersatzachse, n = +y, Schwelle 5°/6°, n = −z mit beiden e_ref, nicht normiert (Hinweis), ValueError (Null, NaN, Inf, Form), NaN-Ausbreitung | atol 1e-15 / exakt |
| RF-L6 | MAC-Invarianz (gleiches R, Variante-P-Relation), verschiedene R → MAC < 1−1e-3, Ellipsekennwerte invariant | rtol 1e-12 bzw. 1e-10 (Kürzung `auslenkung_min`) |
| RF-L7 | SDOF: Spitzenindex in allen lokalen Komponenten gleich, Verhältnis = |R·u| | Index exakt, rtol 1e-12 |
| RF-L8 | Beispieldatei Punkt 80: Normale, R | rtol 1e-9 (nur Plattformrundung); gleiche Skip-Konvention wie `test_aw_golden_datei.py` |
| Orakel | `lokal_ks` v'_z = `zerlege().v_normal`, √(|v'x|²+|v'y|²) = `betrag_tangential_psv` an 135 Seed-Vektoren | atol 1e-12 |
| Umkehr | `diag(1,-1,-1)·R`; Beträge, η gleich | exakt/1e-12 |
| Anbindung | Default `ks=None` bitgleich zu Vorstand; Schwingform/Spektrum mit KS = R·(Rohwerte); Ellipse invariant; AP/Kohärenz → Fehler; Messung ohne Phase + KS → Fehler | je begründet |

RF-L4/L6/L7-Zufallsfälle: Seed 20261216, `default_rng`, **Relationen** statt Zahlenwerte (FG-06 5). Standardprüfung aus KONVENTIONEN (ruff, format, mypy --strict, pytest --cov ≥ 90 %, `test_importrichtung.py` bleibt grün).

## 6 Randfälle

Degenerierte Normale (kein Element, Summe 0, entartet) → `ValueError`, GUI zeigt „kein lokales KS“ + Hinweis, **kein** stiller Fallback. x ∥ Normale (‖t‖ < 0,1) → Ersatzachse y_g + Kennzeichen (Sprung von R dort bekannt, Beträge invariant). n·e_ref ≈ 0 → `orientierung_unsicher`. n·e_ref < 0 → umkehren (FG-03 5.1), Nutzer-Umkehr obendrauf. Ungültige Phase → keine Transformation. NaN in einer Komponente → alle drei NaN. Nicht normiert → normieren + Hinweis > 1e-6.

## 7 Paketschnitt (Reihenfolge nach Risiko)

| Paket | Inhalt | Verifikation |
|---|---|---|
| **K1 Kern** | `lokal_ks.py`, Tests RF-L1…L8 + Orakel | Standardprüfung; Qt-freier Import |
| **K2 Anbindung** | `Geladen.elemente`/`lese_job`, `ks` in `schwingform_aus`/`spektrum_daten`/`frf_daten`/`animation_daten`, fail-closed-Größen, Zeitmessung | Anbindungstests, Regression `ks=None`, `timeit` |
| **G0 Brief** | `ui-designer`-Konzept/Brief zu Abschnitt 4 (nach Freigabe durch den Nutzer) | Nutzerfreigabe |
| **G1 GUI** | Zustandsmodul + Anbindung im Reiter „Auswerten“, GUI-Tests (`-m gui`) | GUI-Tests, UI-Kriterien, Design-Abnahme |
| **K3 (optional)** | Amplituden je Komponente in der Kennwerttabelle (`vergleich_job`) | nach Klärung Frage 3 |
K1 und K2 sind einzeln lauffähig (K2 ändert ohne GUI nichts am Verhalten). Hardwaretest M12 (Prüfkörper mit bekannter Neigung) liegt beim Nutzer und wird nie als bestanden gemeldet; Matrix-Stand höchstens „getestet (Datei/Simulator)“.

## 8 Risiken

1. **Elemente fehlen in `Messdaten`**: Datenvertrag wächst um ein optionales Feld (Hash/Export unberührt); Alternative: im `lese_job` sofort Normalen je Punkt liefern. Entscheidung im Plan: `Geladen.elemente`.
2. **M12 nicht bestätigt**: R·D mit D = I unbestätigt; alle Ausgaben tragen „M12 Annahme“. Falsches D verfälscht x'/y' (z' am z-Indiz plausibel).
3. **Normalenfehler** bis ~2° an Randpunkten → tangentiale Komponenten bis ~3,8 % von |v'_z| (FG-06 3.5); Hinweis in der GUI angemessen formulieren.
4. **Phasenbezug (FG-04 Nachtrag 1)**: Pivotkomponente im lokalen KS neu bestimmen? Betrag bleibt gleich, nur die gemeinsame Phase ändert sich (nicht komponentenweise drehen!).
5. **`auswerten_reiter.py`** sehr groß, feste `KOMPONENTEN`: Regressionsrisiko; Abdeckung 90 % mit `# pragma: no cover` nur für reine Qt-Anbindung.
6. Plattformrundung bei RF-L8 (float32-Koordinaten).

## 9 Offene Fragen an den Nutzer

Blockierend: **keine** (FG-06 L1…L6 entschieden).
Nicht blockierend (Annahme bis Klärung):
1. Punktwahl: der „gewählte Messpunkt“ ist der Punkt der vorhandenen Punktliste (Ansichten 1/2) bzw. ein eigenes Feld in Ansicht 4? *Annahme:* eigenes Auswahlfeld, vorbelegt mit dem aktuell gewählten Punkt.
2. Animation/3D: Orte mitdrehen (r' = R(r−r_p0)) oder nur Komponenten/Vektoren in x', y', z' ausgeben, Geometrie und Blick im Ursprungs-KS lassen? *Annahme:* nur Vektoren, Orte unverändert.
3. Kennwerttabelle (Ansicht 6, R-075): lokale Amplituden je Komponente in dieser Etappe? *Annahme:* nein (K3 getrennt); Frequenz/ζ bleiben KS-unabhängig.
4. τ = 0,1 fest (Konvention U1) oder einstellbar? *Annahme:* Modulkonstante.
5. Nennt der Stufe-2-Export das KS? FG-06 nimmt das Format aus; *Annahme:* Export unverändert, nur Bildstempel nennt KS.
6. Pivot der relativen Phase im lokalen KS: betragsgrößte **lokale** Komponente (Annahme) oder die des Ursprungs-KS?
7. Beschriftung: x', y', z' mit Tooltip „lokal, z' = Flächennormale“ OK?

## 10 ADR-Kandidaten

- **ADR-A:** Tangentialachse (Projektion der globalen x-Achse mit Ersatzachse y_g, τ = 0,1) gegen kürzeste Drehung z_g → n (Rodrigues; singulär bei n = −z_g) gegen nutzerdefinierte Richtung; zusammen mit Variante E (ein KS für alle Punkte) gegen P (je Punkt). Bemerkung: E/P betrifft die **Anzahl** der KS, die Achsenwahl die **Drehung um n**; beides sind getrennte Entscheidungen, vom Nutzer als L1/L2 bereits entschieden. Der Vergleich „E gegen P“ in der Auftragsformulierung ist keine Achsenwahl-Alternative.
- **ADR-B:** Anbindung als optionaler Parameter `ks` der Darstellungs-/Auswertefunktionen (Default None) gegen ein abgeleitetes, transformiertes `Messdaten`-Objekt (verworfen: AP/ABS/Kohärenz würden stillschweigend falsch weitergereicht).
- **ADR-C (klein):** Elemente über `Geladen.elemente` statt Normalen aus dem Job; τ als Modulkonstante statt `SchwellenStufe2`.

## 11 Nicht enthalten

Export-Format-Änderung, Kugel-/Zylinder-Sonderformen, PCA-Normalen, PSV-eigene Normalen/COM-Eigenschaft `Normal`, Hardwaretest, Kennwerttabelle (K3 nur nach Klärung), mehrere KS gleichzeitig.
