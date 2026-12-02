<!-- Fachanalyse AW-F1: fachliche Bewertung der Auswertungsvorschläge V-A bis V-I aus der Recherche AW-R1. Erstellt von strukturdynamik-experte, Stand 2026-12-02. Kein Code, keine Lastenheft-Änderung. -->

# AW-F1 – Fachliche Bewertung der Auswertungsvorschläge (V-A bis V-I)

**Status:** Fachanalyse zur Entscheidung durch den Nutzer. **Entscheidet nichts.** Alle Einstufungen
Muss/Soll/Kann in Abschnitt 7 sind **Vorschläge**; Lastenheft-Änderungen laufen über `/anforderungs-analyst`.
**Grundlagen:** AW-R1 Teil a (`in_progress/literatur/2026-12-02_AW-R1_psv-auswertungen.md`), AW-R1 Teile b/c
(`…_auswertungen-industrie-vorschlaege.md`), FA-B10 (`in_progress/analysen/2026-11-09_FA-B10_auswertung-ueber-psv-hinaus.md`),
FG-02, FG-03, FG-V1, Polytec-Unterlagen unter `Input/literatur/polytec/` (für diese Analyse an den genannten Stellen
selbst nachgelesen, siehe Abschnitt 11).

## 0 Kennzeichnung

| Kürzel | Bedeutung |
|---|---|
| **[H]** | Herstellerangabe Polytec, Stelle in diesem Paket selbst gelesen (Text bzw. Bildformel) |
| **[D]** | an der Beispieldatei `20261012_ref_Mitte.svd` belegt (über FG-02/FG-03/W2/W3) |
| **[A]** | eigene Herleitung, im Text vollständig |
| **[N]** | numerisch nachgerechnet (Prüfskript im Anhang, Abschnittsnummer S1 … S10) |
| **[E]** | fachliche Einschätzung, nicht belegt |
| **[L-m]** | Literatur mit Prüfstand `metadaten`: Inhalt nicht gelesen, **kein Beleg**, nur Hinweis |

Alle Fachbuch- und Normquellen der Bibliothek haben den Prüfstand `metadaten`. Diese Analyse stützt sich deshalb auf
Herleitungen, Nachrechnungen und gelesene Polytec-Stellen. **Es werden keine Schwellen eingeführt**, die nicht aus einer
gelesenen Quelle stammen. Wo eine Schwelle nötig ist, steht eine offene Frage.

---

## 1 Konventionen

Unverändert aus FG-02 Abschnitt 2 und FG-03 Abschnitt 2, insbesondere:

- Zeitabhängigkeit $e^{+i\omega t}$; Spektren einseitig, Spitzenwert-skaliert:
  $\hat X_k = \frac{2}{\sum_n w_n}\sum_n w_n x_n e^{-i2\pi kn/N}$ in [Einheit von $x$].
- $\mathrm{AP}_a = \langle\lvert\hat A\rvert^2\rangle$ in $[a]^2$ (Spitzenwert²), $\mathrm{CP}_{ab} = \langle\hat A\hat B^{*}\rangle$
  (a = Antwort, b = Referenz), $H_1 = \mathrm{CP}_{ab}/\mathrm{AP}_b$, $\gamma^2 = \lvert\mathrm{CP}_{ab}\rvert^2/(\mathrm{AP}_a\mathrm{AP}_b)$.
- FRF Vib/Ref1 = **Mobilität** in (m/s)/N; Ref2/Ref1 = **Akzeleranz** in (m/s²)/N; Vib/Ref2 in s.
- Vorzeichen je Kanal $s_c$ (M8, offen), Konjugation $\mathcal C$ (Identität bestätigt).
- $\Delta f = BW/n_\mathrm{FFT}$, $W_\mathrm{RBW} = N\sum w_n^2/(\sum w_n)^2$ (Rechteck 1, Hann 1,5) [N S1].
- Frequenz in Hz, Kreisfrequenz in rad/s, Phase in rad, ζ dimensionslos; ζ immer mit `zeta`, `band_u_hz`, `band_o_hz`,
  `methode` (R-055, KONVENTIONEN).
- **Neu in dieser Analyse:** Stichproben-Standardabweichung über **Messungen** mit $n-1$ im Nenner (ddof = 1). Achtung:
  P-09 (FG-02 §4) nutzt über **Punkte** ddof = 0; die beiden Größen sind verschieden und werden getrennt benannt.

---

## 2 Datenlage und was daraus folgt

| Vorhanden je Datei | Nicht vorhanden |
|---|---|
| gemittelte AP, CP, ABS, CPH je Punkt und Kanal; $n_d$ je Punkt (7 bis 25, Signal Enhancement, M5) | Zeitdaten, Einzelblöcke |
| Geometrie (3D), Punktstatus, Zeitstempel je Punkt | zweite Anregungsstelle (keine Reziprozität, kein MIMO) |
| Ref1 = Kraft (Impedanzkopf, 40,31 N/V), Ref2 = Beschleunigung am Kraftangriffspunkt | gesicherte Polarität Ref1/Ref2 (M8) |
| Anregungssignal: nicht aus der Datei gelesen (FA-B10, Faktenliste C3) | Masse und Material des Prüflings |

**Klarstellung zu AW-R1 Teil c, Abschnitt 2:** „H1 und Kohärenz aus gemittelten AP/CP ableitbar … nicht ausdrücklich in
den Dateien geprüft“ ist überholt. Die Definitionen sind die des Theory Manuals (TM S. 3-4/3-5 [H]) und an der
Beispieldatei reproduziert: Beträge von H1 und Punktmittel stimmen mit den PSV-Werten auf ≤ 9,3·10⁻⁷ überein
(FG-02 §3.3, W2 [D]). Der Mittelungstyp (Betrag/komplex) beeinflusst H1, H2 und γ² nicht (TM Abschn. 6.4, S. 6-5,
über FG-V1 §3 [H]). Voraussetzung: $n_d \ge 2$, sonst ist γ² ≡ 1 ohne Aussage (FG-02 §3.3).

**Eigenschaften, die für alle Vorschläge gelten** [A]:

1. **Unabhängig von M8:** Frequenzen $f_r$, Dämpfung ζ, Beträge $\lvert H\rvert$, γ², MAC, FRAC, Pegel in dB und die
   Phasenkollinearität κ. Ein globaler Faktor $s_a s_b = -1$ dreht $H$ um π; alle genannten Größen sind gegen einen
   komplexen Faktor invariant (FG-03 §4.4) bzw. betragsbasiert.
2. **Abhängig von M8:** Vorzeichen der Modalkonstanten $R_r$, $\mathrm{Re}\{Y\}$ am Antriebspunkt, eingeleitete
   Wirkleistung (V-H), Skalierung von Modalmassen (V-F). Zusätzlich: Wird die Polarität zwischen zwei Messungen geändert
   (Hinweis: Kästchen „Inv.“ bei Ref1 in `test_5000Hz.set`, Laborbuch 2026-11-23), dann ändert sich `diff_rel`
   (FG-03 §4.3) zweier sonst gleicher Messungen von 0 auf 2. `frac`, `pegel_db` und MAC bleiben gleich.

---

## 3 Stufe A gegen die Datenlage

### 3.1 V-A Messreihen-Statistik, Wiederholbarkeit, Vorher/Nachher

**Berechenbar: ja**, aus $n$ Dateien mit gleicher Frequenzachse (FG-03 §4: keine Interpolation), gleichem Kanalpaar
und Punktzuordnung nach FG-03 §4.1.

**Kennwerte je Spitzenpaar** (Paarung über alle Messungen nach FG-03 §4.2 gegen eine Bezugsmessung $j = 1$):

| Kennwert | Quelle | Einheit | Bemerkung |
|---|---|---|---|
| $f_{r,j}$ | B-1, Median der Zusammenfassung (FG-03 §3.5, K2-3) | Hz | empfindlichste Größe; nutzt den Fit über viele Linien |
| $\zeta_j$ | B-1 (bzw. −3 dB, FG-02 §3.9) | 1 | stets mit Band und Methode (R-055); bei `aufloesungsbegrenzt` Streuung nur berichten |
| $\lvert R_{r,j}\rvert$ | B-1 | kg⁻¹ (Mobilität) | Spitzenhöhe der Mobilität $= \lvert R\rvert/(2\zeta\omega_r)$ in (m/s)/N [A]; Spitzenhöhe auf dem Linienraster ist auflösungsabhängig und daher nur mit Kennzeichen |
| $\mathrm{MAC}(\phi_1,\phi_j)$ | FG-03 §4.4 | 1 | gegen die Bezugsmessung |
| `frac`, `pegel_db` | FG-03 §4.3 | 1, dB | je Band gegen die Bezugsmessung |

**Statistik über $n$ Messungen** für einen Kennwert $x$ [A]:

$$\bar x = \frac1n\sum_{j=1}^n x_j,\qquad s = \sqrt{\frac{1}{n-1}\sum_{j=1}^n (x_j-\bar x)^2},\qquad
u(\bar x) = \frac{s}{\sqrt n},\qquad \bar x \pm t_{0{,}975;\,n-1}\,\frac{s}{\sqrt n}\ \ \text{(95-%-Intervall, Normalverteilung)} .$$

Ausgabe zusätzlich $n$, Minimum, Maximum, Spannweite. Die Verteilungsannahme (normalverteilt, unabhängig) ist eine
Annahme; die $t$-Verteilung als Werkzeug ist Lehrbuchstoff [L-m: GUM `jcgm2008gum`, nicht gelesen → Rechercheauftrag].

**Mindestzahl Dateien [N S9].** Wie gut $s$ selbst bestimmt ist, folgt aus $\mathrm{Std}(s)/E[s] = \sqrt{1-c_4^2}/c_4$
mit $c_4(n) = \sqrt{2/(n-1)}\,\Gamma(n/2)/\Gamma((n-1)/2)$ (normalverteilte Daten; MC bestätigt):

| $n$ | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 20 |
|---|---|---|---|---|---|---|---|---|
| rel. Streuung von $s$ | 0,756 | 0,523 | 0,422 | 0,363 | 0,323 | 0,272 | 0,239 | 0,163 |
| $t_{0{,}975;\,n-1}$ | 12,706 | 4,303 | 3,182 | 2,776 | 2,571 | 2,365 | 2,262 | 2,093 |
| Halbbreite 95 % in Einheiten von $s$: $t/\sqrt n$ | 8,985 | 2,484 | 1,591 | 1,242 | 1,049 | 0,836 | 0,715 | 0,468 |

Folgerung [A, E]: Bei $n = 2$ gibt es nur eine Differenz; eine Standardabweichung ist formal rechenbar, aber um ±76 %
unsicher. **$n \ge 3$ ist die mathematische Untergrenze für eine sinnvolle Streuungsangabe** (FA-B10 nennt denselben
Wert); erst ab etwa $n = 5$ liegt die Unsicherheit von $s$ unter 40 %. Welche Zahl als Soll für Versuche gilt, ist eine
Frage des Aufwands (eine Messung des Vollrasters dauert etwa 40 min, FG-03 §4.5) → offene Frage F3.

**Vorher/Nachher.** Für zwei Zustände A (vorher) und B (nachher) [A]:

$$\Delta x = x_B - x_A,\qquad u(\Delta x) = s_r\sqrt{\tfrac{1}{n_A}+\tfrac{1}{n_B}} ,$$

mit der Wiederholstandardabweichung $s_r$ aus einer eigenen Wiederholreihe ($n \ge 3$) unter gleichen Bedingungen.
Liegt keine Wiederholreihe vor, bleibt nur die Fit-Standardabweichung aus B-1 (FG-03 §4.2, Kennzeichen `signifikant`
bei $\lvert\Delta f\rvert > 2\sqrt{\sigma_A^2+\sigma_B^2}$); sie enthält Modellfehler und ist konservativ gegenüber
Zufallsfehlern, erfasst aber **nicht** Umbau, Temperatur oder Drift. Die Drift innerhalb einer Messung
(−0,13 Hz bei 603,2 Hz in 40 min, FG-03 §4.5 [D]) liegt in derselben Größenordnung wie σ; eine Wiederholreihe enthält
sie automatisch.

**Bewertung „bestanden“:** nur gegen eine **vom Nutzer gesetzte Toleranz** je Kennwert (z. B. $\lvert\Delta f_r\rvert/f_r$).
Eine Voreinstellung gibt es nicht, weil keine gelesene Quelle eine Zahl liefert (AW-R1 §5 Nr. 2; ECSS-E-ST-10-03C nicht
gelesen). Zusätzlich wird ausgegeben, ob $\Delta x$ größer als $2\,u(\Delta x)$ ist (statistisch auffällig). Beides
getrennt: „außerhalb Toleranz“ ist eine Prüfentscheidung, „auffällig“ eine Messaussage.

**Pooling von Wiederholungen** [A, N S10]: Sollen FRF mehrerer gleicher Messungen zu einer besseren Schätzung
zusammengefasst werden, ist das Blockpooling richtig:
$H_{1,\mathrm{pool}} = \sum_j n_{d,j}\mathrm{CP}_j\,/\,\sum_j n_{d,j}\mathrm{AP}_{b,j}$ (identisch mit H1 aus allen Blöcken;
numerisch auf 10⁻¹⁰ bestätigt). Ein Mittel der Beträge $\lvert H_1\rvert$ ist dafür **nicht** geeignet (Bias durch
Rauschen, keine Phase). Voraussetzung: gleiche Einstellungen, stationäre Bedingungen.

**Grenzen:** gleiche Achse; gleiche Bandgrenzen für ζ (sonst ist eine ζ-Differenz nach KONVENTIONEN nicht belegt);
ζ-Streuung bei `aufloesungsbegrenzt` nur berichten (FG-02 §8); Unabhängigkeit der Messungen ist bei kurz
aufeinanderfolgenden Scans nur näherungsweise gegeben (gemeinsame Temperaturdrift) [E].

### 3.2 V-B Linearitätsprüfung mit mehreren Pegeln

**Berechenbar: ja**, aus $L$ Dateien, die sich nur im Anregungspegel unterscheiden. Es ist rechnerisch ein Sonderfall von
V-A mit dem Pegel als Abszisse.

**Pegelgröße [A].** Nicht die Generatorspannung, sondern die **gemessene Kraft**, weil die Kraft an Resonanzen durch
die Wechselwirkung Shaker–Struktur einbricht und nicht proportional zur Generatorspannung ist [E]. Vorschlag:
Band-Effektivwert der Kraft im Fitband der Spitze nach FG-02 §3.8,
$F_\mathrm{rms} = \sqrt{\sum_{k\in\text{Band}}\mathrm{AP}_{\mathrm{Ref1},k}/(2W_\mathrm{RBW})}$ in N (betragsbasiert, also
**unabhängig von M8**). Alternativ die Antwortamplitude am Antriebspunkt (Ref2) oder an der Spitze; welche Größe die
Betreuer erwarten, ist offen (F2). Beide auszugeben kostet nichts [E].

**Kennwerte je Spitze und Pegel $\ell$:** $f_{r,\ell}$, $\zeta_\ell$ (mit Band und Methode), $\lvert R_{r,\ell}\rvert$,
`pegel_db` und `frac` von $H_1$ gegen den niedrigsten Pegel (FG-03 §4.3). Für ein lineares System gilt
$f_{r,\ell} = f_{r,1}$, $\zeta_\ell = \zeta_1$, `pegel_db` = 0, `frac` = 1 bis auf Zufallsfehler [A].

**Trend über $L$ Pegel** [A]: lineare Regression $f_{r,\ell} = b_0 + b_1 F_\ell$ (bzw. über $\log F_\ell$), Standardfehler
$\sigma_{b_1}$ aus der Streuung um die Gerade mit $L-2$ Freiheitsgraden (analog zur Drift, FG-03 §4.5).

**Mindestzahl Pegel [A]:**
- $L = 2$: nur Differenzen; die Unsicherheit muss von außen kommen (Wiederholreihe nach 3.1 oder B-1-σ).
- $L = 3$: Trend mit **einem** Freiheitsgrad, $t_{0{,}975;1} = 12{,}7$ [N S9]: praktisch nur Sichtprüfung.
- $L \ge 4$ bis 5: Trend mit 2 bis 3 Freiheitsgraden ($t$ = 4,30 bzw. 3,18).
- Unabhängig davon: mindestens ein Pegel wiederholt messen, sonst ist eine Pegelabhängigkeit nicht von der
  Wiederholstreuung zu trennen.
Die „Linearity Plots“ der DLR arbeiten laut Treffer mit mehr als zwei Pegeln (`goege2005linearity` [L-m], nicht gelesen).
Pegelbereich und Stufung: offene Frage F2 (Grenzen von Shaker, Verstärker und LDV-Messbereich).

**Nachweisgrenze je Linie** (aus FA-B10 V2 [N], unverändert): Streuung der Differenz zweier $\lvert H_1\rvert$ bei
$n_d = 7$: 3,8 % (γ² = 0,99) bzw. 12,6 % (γ² = 0,9). $f_r$ aus B-1 ist deutlich empfindlicher.

**Ergänzende Linearitätsprüfungen mit Herstellerbeleg [H]:**
- TM S. 7-3: Bei linearen Systemen sind die FRF für Periodic Chirp und Pseudo Random gleich; bei nichtlinearen Systemen
  erzeugen beide unterschiedliche Verzerrungen, „comparing the results with both excitation signals is a good method to
  check for non-linearity“. Mit unseren Daten machbar: zwei Dateien gleichen Pegels mit verschiedenen Signalen, Vergleich
  über FG-03 §4.3. → Variante V-B2.
- TM S. 7-2: Nichtlinearitäten an Oberwellen im Spektrum erkennbar; HB-A S. 3-15: THD des harmonischen Cursors,
  $\mathrm{THD} = \sqrt{A_2^2+A_3^2+\dots+A_n^2}\,/\,A_1$ (Bildformel gelesen). Mit unseren Daten nur bei **Sinusanregung**
  rechenbar ($A_h = \sqrt{\mathrm{AP}}$ an den Linien $h f_1$, falls $h f_1$ auf Linien liegt). → Variante V-B3, eigene Messung.
- TM S. 7-1: Nichtlinearitäten werden je nach Signal „herausgemittelt“ (Zufallssignale) oder bleiben sichtbar.

**Kohärenz als Linearitätsindikator [A, E]:** nur schwach. Bei **periodischer** Anregung (Pseudo Random, Periodic Chirp)
ist die nichtlineare Verzerrung in jedem Block gleich und damit kohärent zur Anregung; γ² bleibt nahe 1. Bei Zufallsanregung
senkt sie γ². Deshalb hängt die Deutung vom Anregungssignal ab, das für die Beispieldatei nicht bekannt ist (F6).

### 3.3 V-C Qualitäts- und Konsistenzmaße

#### a) Kohärenzkarte auf der Geometrie

**Berechenbar: ja** (γ² je Punkt, Komponente und Linie liegt vor; $n_d \ge 2$).

Kennwerte je Punkt $p$ und Band $[f_u, f_o]$ (Bandregel FG-02 §3.8) [A]:
- Anteil gültiger Linien $q_p = \#\{k \in \text{Band}: \gamma^2_{pk} \ge \gamma^2_\mathrm{min}\}/\#\{k\in\text{Band}\}$ mit
  $\gamma^2_\mathrm{min}$ aus FG-02 §3.5 (0,9, freigegeben, einstellbar);
- Median $\tilde\gamma^2_p$ über das Band;
- bei 3D der **kohärente Leistungsanteil** je Linie (neu, [A, N S4]):
  $$\gamma^2_{\mathrm{3D},pk} = \frac{\sum_{c\in\{X,Y,Z\}}\lvert\mathrm{CPH}_{c,pk}\rvert^2}{\sum_c\mathrm{AP}_{c,pk}}
  = \frac{\sum_c \gamma^2_{c,pk}\,\mathrm{AP}_{c,pk}}{\sum_c\mathrm{AP}_{c,pk}}\in[0,1] .$$
  Herleitung: $\lvert\mathrm{CPH}_c\rvert^2 = \gamma_c^2\,\mathrm{AP}_c$ (FG-02 §3.1). Es ist der Anteil der gesamten
  Antwortleistung, der mit der Referenz kohärent ist, und gewichtet Komponenten mit wenig Bewegung (bei einer Platte die
  Komponenten in der Ebene) automatisch gering. Mit der Betragskonvention von PSV für 3D (FG-02 §3.1) gilt
  $\gamma^2_\mathrm{3D} = \lvert\mathrm{CPH}\rvert_\mathrm{3D}^2/(\sqrt{\mathrm{AP}}_\mathrm{3D})^2$.

**Grenzen:**
- Niedrige Kohärenz an **Knotenlinien und Antiresonanzen** ist physikalisch (wenig Ausgangssignal gegenüber dem
  Ausgangsrauschen), kein Messfehler. Die Karte muss deshalb neben $\lvert H_1\rvert$ gelesen werden; eine Karte an
  einer einzelnen Linie nahe einer Resonanz ist aussagekräftiger als ein Bandmittel [A].
- $\hat\gamma^2$ ist für kleine Werte nach oben verzerrt: bei wahrem γ² = 0 gilt $E[\hat\gamma^2] = 1/n_d$
  (FG-02 §3.4). Da $n_d$ je Punkt 7 bis 25 sein kann (M5), zeigt die Karte in schwachen Bereichen teilweise $n_d$. Das
  95-%-Quantil unter γ² = 0 ist $1-0{,}05^{1/(n_d-1)}$ (0,393 bei $n_d = 7$; 0,117 bei $n_d = 25$) [A].
- Signal Enhancement wählt Blöcke nach dem Signalpegel des Vibrometers aus [H, HB-E S. 7-24 über AW-R1]. Ob das γ²
  verzerrt, ist nicht untersucht [E, offen].
- Kein Schwellwert für „schlechte Anregung“ ohne Quelle; die Karte zeigt, sie entscheidet nicht.

#### b) Antriebspunkt-Plausibilität

**Berechenbar: ja**, aus Ref2/Ref1 (Akzeleranz $A$) und, falls ein Messpunkt am Kraftangriff liegt, aus Vib/Ref2.
Alle Prüfungen setzen voraus: Impedanzkopf exakt am Antriebspunkt und in Kraftrichtung, schwache Dämpfung,
näherungsweise reelle Moden. Herleitungen [A]:

| ID | Prüfung | Soll (bei richtiger Polarität) | Herleitung | M8? |
|---|---|---|---|---|
| D1 | Passivität: $\mathrm{Re}\{Y\} \ge 0$, $Y = A/(i\omega)$ | Anteil nahe 1 | = P-08 (FG-02 §4), Wirkleistung $\tfrac12\lvert\hat F\rvert^2\mathrm{Re}\{Y\} \ge 0$ | **ja**, Test dafür |
| D2 | Massenlinie: zwischen Aufhängungsmoden und erster elastischer Mode $A \approx 1/m_\mathrm{eff}$, reell und **positiv**, $1/m_\mathrm{eff} \ge 1/m$ | $\mathrm{Re}\{A\} > 0$; $\lvert A\rvert \ge 1/m$ | freier starrer Körper: $A = \vec n^\mathsf T\!\left(\tfrac1m\mathbf I + [\vec r]_\times^\mathsf T\mathbf J^{-1}[\vec r]_\times\right)\vec n \ge 1/m$, da der zweite Term positiv semidefinit ist [N S8b: min $A\,m$ = 1,0016 bei 1000 Zufallsfällen] | **ja**, Test dafür, **unabhängig von der Dämpfung** |
| D3 | Wechsel von Resonanz und Antiresonanz in $\lvert A\rvert$ | strikt abwechselnd; nach der Massenlinie zuerst Antiresonanz | Punktrezeptanz $\alpha_{jj} = \sum_r \phi_{jr}^2/(m_r(\omega_r^2-\omega^2))$, alle Residuen ≥ 0 → $\alpha_{jj}$ zwischen zwei Polen monoton in $\omega^2$ → genau eine Nullstelle dazwischen | nein |
| D4 | Vorzeichen der Modalkonstanten aus B-1 am Antriebspunkt | alle $\mathrm{Re}\{R_r\} > 0$ | $R_r = \phi_{jr}^2/m_r > 0$ für reelle Moden (Mobilität, FG-03 §2) | **ja**, je Mode |
| D5 | Vib/Ref2 am Punkt des Kraftangriffs, Komponente in Kraftrichtung | $\lvert H\rvert \approx 1/\omega$, Phase $-\pi/2$ | $\hat v = \hat a/(i\omega)$ (FG-02 §3.7); = KONVENTIONEN „Soll: v/a = −90°“ | Polarität Ref2 relativ zum LDV |

D3 ist am Ketten-Referenzfall geprüft [N S8]: Folge A R A R A R A R; eine Mode mit Knoten am Antriebspunkt
(100,658 Hz) erscheint weder als Resonanz noch stört sie den Wechsel. **Grenzen:** Masse des Impedanzkopfs oberhalb des
Kraftsensors (Massenaufschlag) verschiebt D2; Stinger-Biegesteifigkeit und Momente verletzen die
Einpunkt-Annahme; stark komplexe Moden (nicht proportionale Dämpfung) schwächen D3/D4. Für D2 muss die Lage der
Aufhängungsmoden bekannt sein (Spektrum unterhalb der ersten elastischen Mode; Δf = 0,625 Hz begrenzt die Auflösung dort).
D2 und D4 ergänzen P-08 um zwei **unabhängige** Prüfungen des Vorzeichens; zusammen mit dem Datenblatt PCB 288D01 und der
Bedeutung von „Inv.“ können sie M8 klären helfen. Sie belegen die **Ursache** eines Vorzeichenfehlers nicht.

#### c) AutoMAC

**Bereits festgelegt:** FG-03 §4.4 definiert den Auto-MAC innerhalb einer Messung als Matrix über die Spitzen. AW-R1
führt ihn als „neu gegenüber FA-B10“; gegenüber FG-03 ist er nicht neu. Zu prüfen ist nur, ob er umgesetzt ist (nicht Teil
dieses Pakets).

$$\mathrm{AutoMAC}_{ij} = \mathrm{MAC}(\phi_i,\phi_j) = \frac{\lvert\phi_i^\mathsf H\phi_j\rvert^2}{(\phi_i^\mathsf H\phi_i)(\phi_j^\mathsf H\phi_j)},\qquad
\phi_i = \text{ODS (CPH oder H1) an Spitze } i,\ \text{gestapelt über Punkte und Komponenten.}$$

**Deutung [A, N S5]:** Eigenformen sind bezüglich der **Massenmatrix** orthogonal, nicht bezüglich des einfachen
Skalarprodukts. Nebendiagonalwerte ≠ 0 entstehen deshalb auch bei fehlerfreien Daten, wenn das Raster die Struktur nicht
gleichmäßig abdeckt. Referenzfall gelenkig gelagerte Platte, Formen $\sin(m\pi x)\sin(n\pi y)$:
- Raster 9 × 15 innere Punkte, gleichmäßig über die ganze Platte: Nebendiagonale ≈ 0 (≤ 10⁻³³);
- räumliches Aliasing: Mode (1,1) und (19,1) sind auf diesem Raster **identisch**, MAC = 1;
- Raster nur über $x, y \in [0{,}1;\,0{,}6]$: MAC((1,1),(2,1)) = 0,258680, MAC((1,1),(1,2)) = 0,300640.

Der AutoMAC prüft also, ob die gewählte Punktmenge die Formen **unterscheidet**; er prüft nicht die Messqualität. Der in
ECSS-E-ST-32-11C beschriebene Zweck (laut Treffer: Eignung der Freiheitsgrade für den Test-Analyse-MAC,
`ecss2008modalsurvey` [L-m]) setzt **analytische** Moden voraus und gehört damit zu V-D. ODS an Spitzen sind keine
Eigenformen; Nachbarmoden und Residuen erhöhen die Nebendiagonale zusätzlich. **Keine Schwelle** (das Polytec-Kriterium
0,9 aus HB-A S. 3-59 bezieht sich auf Ähnlichkeit zweier Formen, nicht auf Nebendiagonalen).

#### d) Phasenkollinearität (κ, Bezug zu MPC)

**Berechenbar: ja**, je Schwingform. Definition aus FA-B10 V5a [A], unverändert übernommen: für
$\vec\phi = \vec a + i\vec b$
$$\kappa_\varphi = \frac{\lambda_{\max}(\mathbf G)}{\mathrm{tr}\,\mathbf G},\qquad
\mathbf G = \begin{pmatrix}\vec a\cdot\vec a & \vec a\cdot\vec b\\ \vec a\cdot\vec b & \vec b\cdot\vec b\end{pmatrix},\qquad \kappa_\varphi\in[0{,}5;\,1].$$
Eine auf [0, 1] abgebildete Variante ist $(2\kappa_\varphi-1)^2 = \big((\lambda_1-\lambda_2)/(\lambda_1+\lambda_2)\big)^2$
[A]. Ob diese mit der Literaturgröße MPC übereinstimmt (laut Treffer Teil des CMI = EMAC × MPC, `pappa1993cmi` [L-m];
Varianten mit Mittelwertabzug sind möglich [E]), ist **nicht belegt** → bis zur Klärung nur „Phasenkollinearität κ“
nennen, nicht „MPC“ (Rechercheauftrag RA-2).

**Physikalische Grenzen [A, N S6, S7]:**
- Selbst ohne Messfehler ist die ODS an einer Spitze nicht reell, weil Nachbarmoden beitragen. Referenzfall: gelenkig
  gelagerter Balken, 11 Punkte, Anregung bei $x_j = 0{,}3$, Moden 1 und 2 mit $f_1 = 100$ Hz, $f_2 = 105$ Hz,
  $\zeta_{1,2} = 0{,}01$, Einheitsmodalmassen: κ an $f_1$ = 0,953967; liegt Mode 2 bei 400 Hz, ist κ = 0,999998.
  Ein κ deutlich unter 1 zeigt also zuerst **Nachbarmoden** an, dann erst Messprobleme.
- Drift während des Scans: Die Phase einer Mobilität ändert sich an der Resonanz mit
  $\mathrm d\varphi/\mathrm df = -1/(\zeta f_r)$ [A, N S7: −0,828912 rad/Hz bei 603,2 Hz, ζ = 0,002]. Eine Poldrift von
  0,13 Hz dreht die Phase an der festen Linie um 6,15°. Wirkung auf κ im Beispiel (reelle Form, Drift linear über 135
  Punkte) nur 0,999538 → für κ klein, für Phasenbilder einzelner Punkte merklich.
- Rauschen treibt κ gegen 0,5 (isotrop in der komplexen Ebene) [A]. Linien bzw. Punkte unter $\gamma^2_\mathrm{min}$ maskieren,
  nicht gewichten (FG-02 §3.5).
- κ ist unabhängig von M8 und von einer globalen Phase.
- **Keine Schwelle** ohne Quelle.

#### e) Ausreißerpunkte

PSV bietet eine Ausreißerauswahl mit Herstellerempfehlungen (HB-A S. 4-32 bis 4-34 über AW-R1 a 4.10 [H]). Der Vorschlag
aus FA-B10 V5b (Abweichung von robusten Nachbarschätzungen) bleibt fachlich richtig, hat aber gegenüber PSV den
geringsten Zusatznutzen und Fehlalarme bei grobem Raster [E]. → Kann.

### 3.4 Zusammenfassung Mindestzahlen und Kennwerte

| Vorschlag | Mindestzahl (mathematisch) | Für eine belastbare Aussage [E] | Kennwerte | M8-abhängig |
|---|---|---|---|---|
| V-A Statistik | $n \ge 3$ Dateien | $n \ge 5$ (rel. Unsicherheit von $s$ < 40 %) | $f_r$, ζ (+Band, Methode), $\lvert R\rvert$, MAC, `frac`, `pegel_db` | nein |
| V-A Vorher/Nachher | 1 + 1 Datei | zusätzlich Wiederholreihe $n \ge 3$ für $s_r$ | $\Delta x$, $u(\Delta x)$, Toleranzvergleich | nein |
| V-B Linearität | $L = 2$ Pegel | $L \ge 4$ Pegel und ein wiederholter Pegel | wie V-A über $F_\mathrm{rms}$; Steigung $b_1$ | nein |
| V-C Kohärenzkarte | 1 Datei, $n_d \ge 2$ | – | $q_p$, $\tilde\gamma^2_p$, $\gamma^2_\mathrm{3D}$ | nein |
| V-C Antriebspunkt | 1 Datei mit Ref2/Ref1 | Lage der Aufhängungsmoden bekannt (D2) | D1–D5 | **ja** (D1, D2, D4, D5) |
| V-C AutoMAC | 1 Datei, ≥ 2 Spitzen, gültige Phase | – | Matrix | nein |
| V-C κ | 1 Datei, gültige Phase | – | κ je Spitze | nein |

---

## 4 Kurzbewertung Stufen B und C sowie V-H

| Nr. | Nutzen | Machbarkeit mit unseren Daten | Risiko | Verhältnis zu AN7 | Einschätzung |
|---|---|---|---|---|---|
| **V-D** Test-Analyse-Korrelation | hoch, Hauptzweck von Modalversuchen in der Luft- und Raumfahrt [E] | **bedingt**: FE-Seite fehlt (Modell, Knoten, Formen, Zuordnung); Kreuzorthogonalität braucht Massenmatrix | ODS ≈ Eigenform nur bei getrennten, schwach gedämpften Moden (κ als Prüfgröße); Zuordnung Punkt–Knoten; Kriterien nur aus ungelesenen Normen | vereinbar (kein Identifikationsverfahren) | zurückstellen bis F1 |
| **V-G** UFF-Export | mittel: Brücke zu Fremdsoftware; Mehrwert gegenüber PSV-Export: unsere Korrekturen ($s_c$, Maske, Achse) sind enthalten und protokolliert | ja | UFF-58-Konventionen (Vorzeichen, Einheitenfelder) ohne gelesene Quelle (FG-02 §12 Nr. 3) | vereinbar | Kann |
| **V-F** MDOF als Brücke | hoch für die Validierung von ζ (B-1 und −3 dB sind bei 1–4 Linien je Halbwertsbreite auflösungsbegrenzt, FG-02 §8) | ja für SIMO-FRF; Skalierung hängt an M8 | Eigenbau: großer Aufwand (Ordnungswahl, Polauswahl, Validierung); Fremdbibliothek: Lizenz, Version, Zitierbarkeit offen (FA-B10 R-6) | Eigenbau widerspricht AN7 | siehe unten |
| **V-I** CMIF/Summenfunktion | gering bis mittel (Spitzenzählung) | ja; bei einer Referenz $\sigma_1 = \lVert H\rVert_2 = \sqrt{n_\mathcal P}\,M^\mathrm{quadr}$ [N S3] | gering | vereinbar | Kann (nur Benennung) |
| **V-E** Starrkörper/Lagerung | mittel: Güte der Frei-frei-Näherung, unabhängige Masse | ja (FA-B10 V4 [N]); M8-unabhängig | Kriterium Aufhängungs-/Elastikfrequenz ohne Quelle | vereinbar | Kann, nur berichten, kein Urteil |
| **V-H** Energie/Verlustfaktor | mittel: ζ unabhängig von der Linienauflösung (FA-B10 V3 [N] im Idealfall) | bedingt: Masse, räumliche Abdeckung, **Vorzeichen M8 geht direkt ein** ($\mathrm{Re}\{Y\} < 0$ an der Beispieldatei → η < 0) | Industrienutzung nicht belegt (AW-R1); Gleichverteilungsannahme | vereinbar | zurückstellen bis M8 geklärt und Masse gewogen |

**Gewichtung von V-F (AW-R1 gegen FA-B10).** AW-R1 zeigt, dass MDOF-Identifikation in allen betrachteten kommerziellen
Paketen Kernfunktion ist (Belege nur `metadaten`/Herstellerseiten). Das ist ein Argument für ihre Relevanz in **Stand der
Technik** und **Ausblick**, aber kein Argument gegen den Projektrahmen: Die Priorität einer Anforderung folgt dem Ziel der
Arbeit (Automatisierung, reproduzierbare Auswertung, Abgrenzung zu PSV), nicht der Funktionsliste von Fremdprodukten [E].
Mein Vorschlag trennt zwei Dinge:
1. **MDOF als Funktion des Pakets** (Eigenbau oder fest eingebundene Bibliothek): unverändert Rang 5 bzw. **nicht
   aufnehmen**, solange AN7 gilt.
2. **Einmalige Gegenprobe als Analyse** (nicht als Funktion): an zwei bis drei Spitzen der Beispieldatei mit einer
   externen Implementierung (über V-G oder direkt) die B-1-Werte von $f_r$ und ζ unabhängig prüfen. Nutzen für die Thesis
   hoch (Validierung des auflösungsbegrenzten ζ), Aufwand mittel, kein Code im Paket nötig. Das ist gegenüber FA-B10 eine
   **leichte Aufwertung** und beantwortet zugleich die Frage, ob „keine vollständige Modalanalyse“ eine Gegenprobe
   zulässt (F5).

---

## 5 Klärung: PSD-Konvention und Standardmittelung in PSV

### 5.1 PSD: TM S. 3-7 gegen HB-A S. 3-59

**Belege [H]:**
- TM Abschn. 3.5, S. 3-7, Gl. 3.14 und 3.15 (Bildformeln in diesem Paket gelesen):
  $\mathrm{RBW} = \dfrac{BW}{n_\mathrm{FFT}}\cdot W_\mathrm{RBW}$, $\ \mathrm{PSD} = \dfrac{\mathrm{AP}}{2\cdot\mathrm{RBW}}$;
  Gl. 3.16: $\mathrm{ESD} = \mathrm{PSD}\cdot t_W$. Gl. 3.17 (S. 3-8): $\mathrm{RMS} = \sqrt{\sum_n \mathrm{AP}_n/(2W_\mathrm{RBW})}$.
- HB-A S. 3-59, Signalprozessor-Beispiel „Spektrale Leistungsdichte“: A1 = komplexes Spektrum aus Messung,
  `A2 = abs(A1)^2 / Resolution(A1)`; `Resolution` = Abstand der Frequenzlinien (HB-A S. 3-55).
- HB-A S. 3-29, Tab. 3.1: PSD und ESD sind Signale des Analysators; eine Formel steht dort nicht.

**Herleitung [A].** Für ein stationäres Zufallssignal mit einseitiger PSD $G(f)$ in $[a]^2/\mathrm{Hz}$
($\int_0^\infty G\,\mathrm df$ = quadratischer Mittelwert) und die Skalierung nach Abschnitt 1 gilt bei breitbandigem $G$:
$$E[\mathrm{AP}_k] = \frac{4}{(\sum w_n)^2}\sum_n w_n^2\cdot\frac{G}{2}\,f_s
= 2\,\frac{N\sum w_n^2}{(\sum w_n)^2}\,\frac{f_s}{N}\,G = 2\,W_\mathrm{RBW}\,\Delta f\,G
\quad\Rightarrow\quad G = \frac{\mathrm{AP}}{2\,W_\mathrm{RBW}\,\Delta f} = \frac{\mathrm{AP}}{2\,\mathrm{RBW}} .$$
Der **Faktor 2** kommt aus der Spitzenwertskalierung (Effektivwert² = AP/2), $W_\mathrm{RBW}$ aus der äquivalenten
Rauschbandbreite des Fensters. TM Gl. 3.15 ist also die übliche einseitige, auf Effektivwerte bezogene PSD und
**konsistent** mit TM Gl. 3.17 und FG-02 §3.8: $\sum_k G_k\,\Delta f = \sum_k \mathrm{AP}_k/(2W_\mathrm{RBW}) = \mathrm{RMS}^2$.

**Nachrechnung [N S1]** (weißes Rauschen, $f_s$ = 2500 Hz, $N$ = 4000, 400 Blöcke):
| Fenster | $W_\mathrm{RBW}$ | $\overline{G_\mathrm{TM}}/G$ | $\overline{G_\mathrm{HB\text{-}A}}/G$ | Soll $2W_\mathrm{RBW}$ | Faktor PSD/AP nach TM bei Δf = 0,625 Hz |
|---|---|---|---|---|---|
| Rechteck | 1,0 | 1,0009 | 2,0017 | 2 | 0,8000 Hz⁻¹ |
| Hann | 1,5 | 0,9988 | 2,9963 | 3 | 0,5333 Hz⁻¹ |

Für einen Sinus auf einer Linie gilt $\sum_k \mathrm{AP}_k/(2W_\mathrm{RBW}) = A^2/2$ für beide Fenster (exakt).

**Ergebnis:** Kein Konventionsunterschied „einseitig/zweiseitig“. Das Signalprozessor-Beispiel in HB-A ergibt mit einem
Spitzenwert-Spektrum eine um den Faktor $2W_\mathrm{RBW}$ zu große Dichte (Rechteck +3,01 dB, Hann +4,77 dB) [A, N]. Es
ist ein vereinfachtes Formelbeispiel ohne Effektivwert- und Fensterkorrektur, oder A1 ist dort als
Effektivwertspektrum mit Rechteckfenster gemeint; welches, sagt die Stelle nicht [E]. Maßgeblich für die Analysator-PSD
ist die einzige gelesene Formel, TM Gl. 3.15. **Unsicherheit:** TM gilt für Software 9.1; ob PSV 10.4 unverändert
rechnet, ist am Gerät zu prüfen (Prüfschritt unten).

**Folgen für das Paket:**
1. Falls eine PSD ausgegeben wird: $G_k = \mathrm{AP}_k/(2W_\mathrm{RBW}\Delta f)$ in $[a]^2/\mathrm{Hz}$, z. B.
   $(\mathrm{m/s})^2/\mathrm{Hz}$, Name `psd`, Formel in Beschriftung und Export; $W_\mathrm{RBW}$ als Parameter mit Status
   (FG-02 §3.8, M5).
2. PSD nur für **stationäre Zufallsanregung** sinnvoll; bei transienter Anregung (z. B. Burst) hängt sie von der
   Fensterlänge ab, dafür ESD (TM S. 3-7). Für FRF-basierte Auswertungen (H1, Modenfit, MAC) ist die Skalierung ohne
   Bedeutung, weil sie sich in $\mathrm{CP}/\mathrm{AP}$ kürzt [A].
3. **Vergleich mit PSV:** gegen die Analysator-PSD (erwartet identisch), **nicht** gegen das Signalprozessor-Beispiel
   (Faktor $2W_\mathrm{RBW}$). **Prüfschritt am Messrechner:** an einem Punkt der Beispieldatei AP und PSD von Ref1 im
   Analysator ablesen bzw. exportieren; Soll PSD/AP = 0,8000 Hz⁻¹ (Rechteck, Δf = 0,625 Hz) mit Toleranz nach FG-02 §8
   (rtol 10⁻⁵).
4. Bedarf: Ob eine PSD überhaupt gebraucht wird, ist offen (Anregung bisher vermutlich deterministisch, F6).

### 5.2 Amplitudenbasierte Standardmittelung über alle Punkte (HB-A S. 3-67)

**Belege [H]:** HB-A S. 3-67 (Abschn. 3.7.10.1): „Die Software berechnet bei der Datenerfassung ein gemitteltes Spektrum
über alle Scanpunkte. Die Mittelung erfolgt jedoch nicht komplex, sondern die Amplituden der einzelnen Spektren werden
berechnet und diese Amplituden gemittelt.“ HB-A S. 3-24: Das gemittelte Spektrum wird aus den Amplitudenspektren der
**gültigen** Scanpunkte berechnet. Komplexes Mittel nur per Signalprozessor (`StatMean`, HB-A S. 3-53, 3-67).

**Verhältnis zum Paket:** Das ist bereits in FG-02 §3.2 umgesetzt: $M^\mathrm{Betrag}$ ist PSV-konform (W2 [D],
Abweichung ≤ 9,3·10⁻⁷); für AP mittelt PSV AP arithmetisch (`AVGSEQ[AVG[AP]]`), was $M^\mathrm{quadr}(\sqrt{\mathrm{AP}})$
entspricht; für γ² arithmetisch. **Es entsteht kein Korrekturbedarf an FG-02.**

**Folgen [A, N S3]:**
1. $\lvert\text{komplexes Mittel}\rvert \le M^\mathrm{Betrag} \le M^\mathrm{quadr}$ (Beispiel mit 135 Zufallswerten:
   0,0202 ≤ 1,2674 ≤ 1,4367). Das komplexe Mittel löscht sich an Knotenlinien und bei antisymmetrischen Formen aus; es
   ist kein Ersatz für das PSV-Mittel und muss, falls angeboten, anders heißen.
2. Jedes „gemittelte Spektrum“ im Paket nennt Formel und Punktzahl (KONVENTIONEN, Abbildungen). Vergleiche mit PSV
   immer mit $M^\mathrm{Betrag}$ und **derselben** Menge gültiger Punkte (M6).
3. $M^\mathrm{Betrag}$ hat keine Phase: Spitzen darauf finden ist richtig (FG-02 §3.9), Modenfit, κ und MAC brauchen die
   komplexen Einzelpunkte (FG-03 §3.5).
4. Für V-I: Die Einzelreferenz-CMIF ist $\sqrt{n_\mathcal P}\,M^\mathrm{quadr}(\lvert H_1\rvert)$, also **nicht** das
   PSV-Standardmittel; sie ist im Paket über $M^\mathrm{quadr}$ bereits vorhanden.
5. Für V-A: Mittel über **Messungen** derselben Größe sind etwas anderes als Mittel über **Punkte**. Für Kennwerte
   (Skalare) gilt das arithmetische Mittel (3.1), für FRF das Blockpooling (3.1), nicht das Betragsmittel.

---

## 6 Korrekturliste für FA-B10 (nur Liste; FA-B10 wird hier nicht geändert)

| Nr. | Stelle in FA-B10 | Ist | Soll / Ersatzstelle | Beleg (in diesem Paket gelesen) |
|---|---|---|---|---|
| K-1 | §1, Zeile „Modalanalyse (MDOF)“: „nein, Export an Fremdsoftware [H] SM 7-10“ | SM 7-10/7-11 (= HB-E S. 7-10) sagt nur, dass Mehrfachreferenz-FRF ohne Hauptkomponentenanalyse (Option PCA) nicht in ein Multireferenzverfahren gegeben werden können | „In den gelesenen Unterlagen keine MDOF-Identifikation gefunden; Polytec verweist auf Fremdsoftware“ mit **TM S. 8-3** (FRF exportieren und mit einem Modalanalyse-Paket wie ME’Scope weiter auswerten), **HB-A S. 5-21** (Universal-File-Export „für die Verwendung in einer Modal-Analyse-Software“), **HB-A S. 5-6** (Import von Modalanpassungen aus ME’Scope zum Vergleich), englisch **SM Abschn. 10.2.7**. Als Fund durch Abwesenheit kennzeichnen (CHM-Hilfen nicht gelesen) | Textstellen geprüft |
| K-2 | §1, Zeile MAC: „SM 9-38“ | Fundstelle im englischen Erfassungshandbuch richtig (Text vorhanden) | ergänzen: deutsches Auswertungshandbuch **HB-A S. 3-59** (MAC aus zwei Bändern, Polytec-Kriterium 0,9 als Herstellerangabe). Gleiches gilt für FG-03 §4.4 („SM 9-38 über W1“) | geprüft |
| K-3 | V6 „Nutzen“ und §7 R-3: `ecss2012testing`, `ecss2022testing` für Modellvalidierung/Korrelation | beide Einträge sind **ECSS-E-ST-10-03C** (Testing) bzw. Rev.1 | für MAC, AutoMAC und Kriterien der Modellgüte **ECSS-E-ST-32-11C** `ecss2008modalsurvey` (Modal survey assessment) nennen; 10-03C nur als möglicher Ort für Prüfabläufe (z. B. Resonanzsuche vor/nach Belastung, V1). **Beide ungelesen** [L-m]: keine Inhalte zuschreiben; Rechercheauftrag R-3/R-5 um 32-11C ergänzen | bib-Einträge geprüft |
| K-4 | V8 „ja, aber schon abgedeckt“ und §4 „V8 (schon abgedeckt, nur Benennung)“ | missverständlich: aus PSV-Unterlagen nicht belegbar (AW-R1 §3.1 Nr. 4) | „im **Paket** durch das quadratische Punktmittel abgedeckt: $\sigma_1 = \sqrt{n_\mathcal P}\,M^\mathrm{quadr}$ (FG-02 §3.2, B-9); in PSV keine Modenindikatorfunktion gefunden, PSV-Standardmittel ist $M^\mathrm{Betrag}$ (HB-A S. 3-24, 3-67)“. In V8 fehlt zudem der Faktor $\sqrt{n_\mathcal P}$ zwischen Singulärwert und Mittel | [N S3] |
| K-5 | V1 „Abgrenzung zu PSV“: „keine Statistik über eine Messreihe“ | zu absolut | „keine fertige, reproduzierbare Auswertung“; Signalprozessor (Option SigPro) bietet `FrameUnion` (bis 12 Frames), `StatMean`, `StatStdDev`, `Mean`, `StdDev` (**HB-A S. 3-50 bis 3-53**); Vorbehalt in §1 letzter Absatz bleibt richtig | AW-R1 a 3.4/3.7, Text HB-A S. 3-53 geprüft |
| K-6 | V2 „Quellenbedarf“ und I2 P10 „TM S.41“ | PDF-Seitenzahl | gedruckte Seite **TM S. 7-3** (Periodic Chirp gegen Pseudo Random als Linearitätsprüfung); zusätzlich TM S. 7-1/7-2 und HB-A S. 3-15 (THD-Formel) | geprüft |
| K-7 | V3 „Quellenbedarf“ | nur Methode gesucht | ergänzen: `bies1980power` als Methodenquelle (metadaten); **keine** Belege für Industrienutzung (AW-R1 §3.1 Nr. 6) | – |
| K-8 | V5 (Liste der Qualitätsmaße) | ohne AutoMAC und Kohärenzkarte | Hinweis auf FG-03 §4.4 (Auto-MAC bereits definiert) und auf V-C a) (Kohärenzkarte, $\gamma^2_\mathrm{3D}$) | – |
| K-9 | §0 AN5 / V3 / V7 | M8 „ungeklärt“ | ergänzen: Hinweis „Inv.“ bei Ref1 (Laborbuch 2026-11-23) und die Prüfungen D2/D4 dieser Analyse als zusätzliche Indizien | – |

**Klarstellungen zu AW-R1** (nicht FA-B10, zur Information): (i) AutoMAC ist gegenüber FG-03 §4.4 nicht neu;
(ii) H1/γ² aus AP/CP ist an der Datei geprüft (Abschnitt 2); (iii) die Einstufung von V-C als „aus ODS an Peaks bzw. H1“
gilt für κ und AutoMAC, für die Kohärenzkarte und D1–D5 nicht (sie brauchen keine ODS).

---

## 7 Empfehlung je Vorschlag (VORSCHLAG, Entscheidung durch Nutzer und Betreuer)

| Nr. | Empfehlung | Begründung |
|---|---|---|
| V-A Kern (Kennwerttabelle über $n$ Messungen) | **Muss-Vorschlag** | geringer Aufwand auf B-5; Daten entstehen durch R-010; liefert die empirische Unsicherheit, die B-2 nicht kann; M8-unabhängig |
| V-A Vorher/Nachher-Bewertung | **Soll-Vorschlag** | fachlich klar; Toleranzen nur vom Nutzer (F4) |
| V-B Pegelreihe | **Soll-Vorschlag** | rechnerisch Sonderfall von V-A; eigentlicher Aufwand ist die Messung (F2) |
| V-B2 Signalvergleich (TM S. 7-3) | **Kann-Vorschlag** | Herstellerbeleg vorhanden, Messaufwand eine Datei |
| V-B3 THD bei Sinus | **Kann-Vorschlag** | nur mit Sinusmessung; PSV kann es selbst (HB-A S. 3-15) |
| V-C a Kohärenzkarte inkl. $\gamma^2_\mathrm{3D}$ | **Soll-Vorschlag** | Daten vorhanden, geringer Aufwand, Darstellung ohne Urteil |
| V-C b Antriebspunkt D1–D5 | **Soll-Vorschlag**, D2 und D4 vorrangig | zwei unabhängige Prüfungen zu M8, das mehrere Auswertungen blockiert |
| V-C c AutoMAC | **Soll-Vorschlag** (falls nach FG-03 §4.4 noch nicht umgesetzt) | definiert, geringer Aufwand; ohne Schwelle |
| V-C d Phasenkollinearität κ | **Soll-Vorschlag** | geringer Aufwand; Name „MPC“ erst nach RA-2 |
| V-C e Ausreißer | **Kann-Vorschlag** | PSV bietet Entsprechendes |
| V-D Korrelation mit FE | **zurückstellen** | FE-Daten offen (F1) |
| V-E Starrkörper/Lagerung | **Kann-Vorschlag** | nur berichten, Kriterium ohne Quelle |
| V-F MDOF als Funktion | **verwerfen** im Rahmen AN7 (Ausblick) | Aufwand, Rahmen |
| V-F Gegenprobe als Analyse | **Kann-Vorschlag** (als Analysepaket, nicht Anforderung) | Validierung von ζ für die Thesis (F5) |
| V-G UFF-Export | **Kann-Vorschlag** | B-7 vorhanden; UFF-58-Quelle fehlt |
| V-H Energie/Verlustfaktor | **zurückstellen** | M8, Masse, Abdeckung |
| V-I CMIF | **Kann-Vorschlag** (nur Benennung von $\sqrt{n_\mathcal P}M^\mathrm{quadr}$) | im Paket bereits rechenbar |
| PSD (Abschnitt 5.1) | **Kann-Vorschlag**, nur bei Bedarf | Konvention geklärt |

### 7.1 Entwürfe prüfbarer Akzeptanzkriterien (je aufzunehmendem Punkt)

Toleranzen in Tests: halbe Einheit der letzten angegebenen Stelle des Sollwerts (KONVENTIONEN, Verifikation), sofern
nicht anders genannt.

**V-A**
- AK-A1: Für $n \ge 3$ Messungen mit gleicher Achse gibt die Auswertung je Spitzenpaar $n$, $\bar x$, $s$ (ddof = 1),
  Minimum und Maximum von $f_r$ und ζ aus; jede ζ-Angabe trägt `zeta`, `band_u_hz`, `band_o_hz`, `methode`. (RF-A1)
- AK-A2: Bei $n = 2$ wird nur $\Delta x$ ausgegeben, bei $n = 1$ nichts; die Ausgabe nennt den Grund „n < 3“. (RF-A2)
- AK-A3: Ohne gesetzte Toleranz gibt es kein „bestanden/nicht bestanden“, sondern den Hinweis „keine Toleranz gesetzt“;
  es gibt keine Voreinstellung. (RF-A3)
- AK-A4: Messungen mit abweichender Frequenzachse ($\lvert f_k^A - f_k^B\rvert > 10^{-6}\Delta f$) werden nicht in die
  FRF-Statistik aufgenommen; die Ausgabe nennt die Datei. (RF-A4)
- AK-A5: Gepooltes H1 aus zwei Dateien ist gleich $\sum n_d\mathrm{CP}/\sum n_d\mathrm{AP}_b$. (RF-A5)

**V-B**
- AK-B1: Je Pegel wird $F_\mathrm{rms}$ der Kraft im Fitband der Spitze nach FG-02 §3.8 in N ausgegeben. (RF-B1)
- AK-B2: Für $L \ge 2$ je Spitze $f_{r,\ell}$, $\zeta_\ell$ (mit Band, Methode), `pegel_db`, `frac` gegen den niedrigsten
  Pegel; für $L \ge 3$ zusätzlich $b_1$ und $\sigma_{b_1}$ mit $L-2$ Freiheitsgraden; bei $L < 3$ Hinweis „kein Trend“.
  (RF-B2, RF-B3)

**V-C**
- AK-C1: $\gamma^2_\mathrm{3D}$ nach Abschnitt 3.3 a) je Punkt und Linie; $q_p$ und $\tilde\gamma^2_p$ je Band; Werte im
  Intervall [0, 1]; Punkte mit $n_d < 2$ ergeben NaN mit Hinweis. (RF-C1)
- AK-C2: D1–D5 liefern je Prüfung Zahlenwert und `ok`/`warnung` ohne neue Schwellen außer den freigegebenen von P-08;
  für D2 und D3 wird das Ergebnis mit Status „Annahme M8“ ausgegeben. (RF-C2)
- AK-C3: AutoMAC als symmetrische Matrix mit Diagonale 1, Werte in [0, 1], unverändert unter $\phi \to e^{i\alpha}\phi$
  und $s = -1$. (RF-C3)
- AK-C4: κ in [0,5; 1]; 1 für $\phi_\mathrm{reell}\,e^{i\alpha}$, 0,5 für zwei gleich lange orthogonale Teile. (RF-C4)

**PSD (falls aufgenommen)**
- AK-P1: $G_k = \mathrm{AP}_k/(2W_\mathrm{RBW}\Delta f)$; für AP ≡ 1 und Δf = 0,625 Hz gilt G = 0,8000 Hz⁻¹ (Rechteck) bzw.
  0,5333 Hz⁻¹ (Hann). (RF-P1)

---

## 8 Referenzfälle mit Sollwerten

Alle Werte im Prüfskript nachgerechnet; deterministische Fälle sind exakt rechenbar, die Toleranz ist die halbe Einheit
der letzten Stelle (KONVENTIONEN).

| ID | Eingabe | Sollwert | Toleranz und Begründung |
|---|---|---|---|
| RF-A1 | fünf rauschfreie synthetische Messungen eines Einmassenschwingers (B-1 ist rauschfrei exakt, FG-03 RF-F1) mit $f_r$ = 100,00; 100,02; 99,98; 100,01; 99,99 Hz | $\bar f_r$ = 100,000 Hz, $s$ = 0,0158 Hz (= $\sqrt{0{,}001/4}$) | halbe letzte Stelle; Fit exakt bis auf Rundung |
| RF-A2 | zwei Messungen | nur $\Delta f_r$, Hinweis „n < 3“ | logisch |
| RF-A3 | wie RF-A1 ohne Toleranz | Hinweis „keine Toleranz gesetzt“ | logisch |
| RF-A4 | zweite Datei mit Δf = 1,25 Hz | ausgeschlossen mit Dateiname | logisch |
| RF-A5 | zwei Blocksätze $n_d$ = 7 und 25 (S10) | gepooltes H1 = H1 aller Blöcke | rtol 10⁻¹² (Rundung) |
| RF-B1 | AP_Ref1 ≡ 2 N² auf 13 Linien, Rechteck | $F_\mathrm{rms} = \sqrt{13}$ N = 3,6056 N | halbe letzte Stelle |
| RF-B2 | lineares System, drei Pegel (Kraft × 1, 2, 4), rauschfrei | $\Delta f_r = 0$, `pegel_db` = 0, `frac` = 1, $b_1$ = 0 | atol 10⁻⁹ der jeweiligen Größe (Rundung) |
| RF-B3 | $f_r$ synthetisch 100,0; 99,9; 99,8 Hz bei $F$ = 1, 2, 3 N | $b_1$ = −0,1 Hz/N, $\sigma_{b_1}$ = 0 | halbe letzte Stelle |
| RF-C1 | je Komponente AP = (1; 0,25; 4), γ² = (0,9; 0,5; 0,99) | $\gamma^2_\mathrm{3D}$ = 0,949524 | halbe letzte Stelle [A]: 4,985/5,25 |
| RF-C2 | freie Kette 6 × 0,5 kg, Federn 2·10⁵ N/m, modale Dämpfung 0,005, Anregung Masse 2 (Index 1), Akzeleranz 0,25 … 1000 Hz in 0,25-Hz-Schritten (S8) | $A$(0,25 Hz) = 0,33332 (m/s²)/N, $1/m_\mathrm{ges}$ = 0,33333; Anteil $\mathrm{Re}\{Y\} \ge 0$ = 1 (mit $s = -1$: 0); Folge „ARARARAR“, Resonanzen 52,105; 142,353; 174,346; 194,457 Hz, Mode 100,658 Hz nicht sichtbar (Knoten) | halbe letzte Stelle; Resonanzen auf ±0,25 Hz (Raster) |
| RF-C3 | gelenkig gelagerte Platte, Formen $\sin(m\pi x)\sin(n\pi y)$, Raster 9 × 15 innere Punkte $x_i = i/10$, $y_i = i/16$ | MAC((1,1),(2,1)) ≤ 10⁻¹²; MAC((1,1),(19,1)) = 1,000000; Teilraster $x,y \in [0{,}1; 0{,}6]$ (9 × 15 gleichabständig): MAC((1,1),(2,1)) = 0,258680, MAC((1,1),(1,2)) = 0,300640 | halbe letzte Stelle |
| RF-C4 | (a) reelle Form × $e^{0{,}7i}$; (b) $x + iy$ mit $x\perp y$, $\lVert x\rVert = \lVert y\rVert$; (c) Balken 11 Punkte $x_p = p/12$, Anregung $x_j = 0{,}3$, $f_1$ = 100 Hz, $f_2$ = 105 Hz, ζ = 0,01, ODS bei 100 Hz; (d) wie (c) mit $f_2$ = 400 Hz | κ = 1,000000; 0,500000; 0,953967; 0,999998 | halbe letzte Stelle |
| RF-C5 | Phasensteigung Mobilität, $f_r$ = 603,2 Hz, ζ = 0,002 | $\mathrm d\varphi/\mathrm df$ = −0,828912 rad/Hz | halbe letzte Stelle (nur Dokumentation) |
| RF-P1 | AP ≡ 1, Δf = 0,625 Hz | G = 0,8000 Hz⁻¹ (Rechteck), 0,5333 Hz⁻¹ (Hann) | halbe letzte Stelle |

---

## 9 Gültigkeit und Randfälle

- **Linearität, Zeitinvarianz** innerhalb einer Messung (V-B prüft gerade die erste Annahme; Drift FG-03 §4.5).
- **$n_d = 1$:** γ² ohne Aussage (NaN), Kohärenzkarte und B-2 entfallen.
- **Punkte ohne Phase** (keine Referenz): MAC, AutoMAC, κ, D4 nicht definiert; Hinweis statt Wert.
- **Eng liegende Moden:** Spitzenpaarung und $f_r$-Statistik verlieren Zuordnung (`moden_vertauscht`, FG-03 §3.4); κ sinkt
  physikalisch (RF-C4 c).
- **Auflösung:** ζ bei $B < 3\Delta f$ `aufloesungsbegrenzt`; dessen Streuung über Messungen nur berichten.
- **Unterschiedliche Bandgrenzen** zwischen Messungen: ζ-Differenz nicht belegt (KONVENTIONEN).
- **Polaritätswechsel zwischen Messungen** (M8, „Inv.“): `diff_rel` falsch groß; Vorzeichen in Ausgaben mitführen.
- **Frequenz 0 / DC:** nicht in den Dateien ($k_0 = 1$); D2 braucht Linien zwischen Aufhängungs- und erster
  elastischer Mode.
- **PSD:** nur für stationäre Zufallssignale; Fenster muss bekannt sein ($W_\mathrm{RBW}$, M5).

---

## 10 Offene Fragen an die Betreuer (nummeriert, mit Auswirkung)

| Nr. | Frage | Auswirkung |
|---|---|---|
| F1 | Gibt es für den Prüfling oder ähnliche Platten ein FE-Modell, und in welchem Format (UFF, CSV, Nastran/Abaqus-Ausgabe), mit Massenmatrix? | entscheidet, ob V-D überhaupt sinnvoll ist (sonst zurückstellen) |
| F2 | Pegelplanung für V-B: wie viele Pegel (Vorschlag mathematisch ≥ 3, besser ≥ 4), welcher Bereich (höchste zulässige Generatoramplitude bzw. Kraft, Grenzen von Shaker, Verstärker, LDV-Messbereich), welche Pegelgröße (gemessene Kraft oder Antwortamplitude), ein Pegel wiederholt? | bestimmt Messaufwand und Aussagekraft von V-B |
| F3 | Wie viele Wiederholmessungen je Konfiguration sind zeitlich vertretbar (Vollraster etwa 40 min)? Zählt ein Neuaufbau (Ab- und Anbau) als eigene Wiederholung? | Mindestzahl für V-A; Trennung Wiederholbarkeit/Vergleichbarkeit |
| F4 | Gibt es institutseigene oder normative Toleranzen für Vorher/Nachher (z. B. Frequenzverschiebung, Amplitudenänderung)? Kann das Institut den Volltext von ECSS-E-ST-10-03C Rev.1 und ECSS-E-ST-32-11C bereitstellen? | ohne Toleranz keine Pass/Fail-Voreinstellung |
| F5 | Ist eine einmalige Modalidentifikation mit externer Software als **Gegenprobe** der Dämpfungswerte mit „keine vollständige Modalanalyse“ vereinbar? | Aufnahme der V-F-Gegenprobe |
| F6 | Welches Anregungssignal wird standardmäßig verwendet (Burst Chirp, Periodic Chirp, Pseudo Random, Rauschen)? | Deutung der Kohärenz als Linearitäts- und Qualitätsmaß, Sinn einer PSD, Variante V-B2 |
| F7 | Was bedeutet das Kästchen „Inv.“ bei Ref1, und ist es in den Standard-Setups gesetzt? (Datenblatt PCB 288D01) | Klärung M8; Verwertbarkeit von D1/D2/D4, V-H, Skalierung V-F |
| F8 | Masse und Abmessungen des Prüflings (gewogen) und ob das Raster die ganze Platte abdeckt | D2 (Massenlinie), V-E, V-H; Deutung AutoMAC (Teilraster) |
| F9 | Gibt es eine Institutspraxis zum Verhältnis Aufhängungs- zu erster Elastikfrequenz? | Kriterium für V-E |

---

## 11 Quellen

**In diesem Paket gelesen (Herstellerangaben, kein unabhängiger Fachbeleg):**
- Polytec Theory Manual (Software 9.1, `polytec2015theory`): S. 3-4 bis 3-8 (Gl. 3.14–3.17 als Bild gelesen),
  S. 7-1 bis 7-3, S. 8-3, Tab. 5.1 (S. 5-7).
- Software-Handbuch PSV Auswertung 10.1 (HB-A, `polytec2022psvdesktop`): S. 3-15 (THD, Bildformel), S. 3-24, 3-29,
  3-53, 3-55, 3-59, 3-67, 5-6, 5-21.
- Software Manual PSV 10.1 (SM, `polytec2022psvsoftware`): S. 7-10/7-11, Abschn. 10.2.7, MAC-Beispiel.
- Projektunterlagen: FG-02, FG-03, FG-V1, FA-B10, AW-R1, Laborbuch 2026-11-23, KONVENTIONEN.

**Nur als Hinweis [L-m], Inhalt nicht gelesen:** `ecss2008modalsurvey`, `ecss2012testing`, `ecss2022testing`,
`goege2005linearity`, `pappa1993cmi`, `allemang2003mac`, `shih1988cmif`, `peeters2004polymax`, `bies1980power`,
`ewins2000modal`, `brandt2011noise`, `bendat2010random`, `jcgm2008gum`.

## 12 Offene Punkte und Rechercheaufträge

| Nr. | Auftrag | Für |
|---|---|---|
| RA-1 | Volltext ECSS-E-ST-32-11C und ECSS-E-ST-10-03C Rev.1: Definitionen MAC/AutoMAC, Kriterien Modellgüte, Resonanzsuche vor/nach Belastung (PDF nach `Input/literatur/`) | V-A, V-C c, V-D |
| RA-2 | Volltext `pappa1993cmi`: Definition MPC (mit/ohne Mittelwertabzug), Abgleich mit $(2\kappa-1)^2$ | V-C d |
| RA-3 | Lehrbuchstelle Wechsel Resonanz/Antiresonanz am Antriebspunkt und Massenlinie (z. B. `ewins2000modal`) | V-C b (Herleitung liegt vor, Beleg fehlt) |
| RA-4 | Lehrbuchstelle PSD-Skalierung und äquivalente Rauschbandbreite (`brandt2011noise`, `bendat2010random`) | 5.1 (Herleitung liegt vor) |
| RA-5 | Statistikquelle für $t$-Intervall und Unsicherheit von $s$ (`jcgm2008gum`, Anhang G) | V-A |
| RA-6 | Volltext `goege2005linearity` (Pegelzahl, Darstellung) | V-B |

Weitere offene Punkte: Wirkung von Signal Enhancement auf $\hat\gamma^2$ (nicht untersucht); Gültigkeit von TM 9.1 für
PSV 10.4 (Prüfschritt 5.1 Nr. 3); CHM-Hilfen von PSV nicht gelesen (Funktionen dort könnten Abgrenzungen ändern).

---

## Anhang: Prüfskript

Ausgeführt im Scratchpad mit `python3 -I` (NumPy, ohne SciPy): `pruef_awf1.py` und `s8b.py`. Ausgabe (gekürzt):

```text
S1 Rechteck: W_RBW=1.0000  mean(PSD_TM)/G=1.0009  mean(PSD_HBA)/G=2.0017  Soll 2*W_RBW=2.0000  PSD/AP-Faktor TM=0.8000 1/Hz
   Sinus: sum(AP)/(2W)=0.845000  A^2/2=0.845000
S1 Hann: W_RBW=1.5000  mean(PSD_TM)/G=0.9988  mean(PSD_HBA)/G=2.9963  Soll 2*W_RBW=3.0000  PSD/AP-Faktor TM=0.5333 1/Hz
S3 |komplex|=0.0202 <= Betrag=1.2674 <= quadr=1.4367; sigma1=16.692648  sqrt(P)*M_quadr=16.692648
S4 gamma2 je Komp=[0.9873 0.8179 0.9774]  g2_3D (CPH)=0.977575  (gewichtet)=0.977575
S5a MAC((1,1),(2,1)) volles Raster = 6.842e-35  MAC((1,1),(3,1)) = 1.100e-34
S5b Aliasing MAC((1,1),(19,1)) = 1.000000000000
S5c Teilraster x,y in [0.1,0.6]: MAC((1,1),(2,1)) = 0.258680  MAC((1,1),(1,2)) = 0.300640
S6 kappa(ODS bei f1)=0.953967  (2k-1)^2=0.824343; reell*e^0.7: 1.000000000000
S6b f2 = 400 Hz: kappa=0.999998  (2k-1)^2=0.999990
S7 dphi/df numerisch=-0.828912 rad/Hz  -1/(zeta f_r)=-0.828912
   Drift 0,13 Hz: Phasenaenderung an fester Linie = 6.15 grad, Naeherung 6.17 grad
   kappa mit Drift 0,13 Hz ueber den Scan: 0.999538
S8 Massenlinie: A(0,25 Hz)=0.33332+0.00000j, 1/m_ges=0.33333
   Re(Y) >= 0 Anteil=1.0000; mit s=-1: 0.0000
   Folge: ARARARAR  Eigenfreq: [ 52.1  100.66 142.35 174.35 194.46]
S8b Starrkoerper: min(A*m)=1.001606 (Soll >= 1)
S9 n= 3: c4=0.8862 rel.Std(s)=0.523  t_0,975=4.303  (MC 0.521); n= 5: rel.Std(s)=0.363 (MC 0.363) ...
S10 gepoolt=0.3261824428-0.3601393422j  alle Bloecke=0.3261824428-0.3601393422j
s8b: Phi[1,:] = [0.57735 0.57735 -0. 0.57735 -0.816497 0.57735]  (Mode 100,658 Hz: Knoten am Antriebspunkt)
```

RF-A1 ($s = \sqrt{\sum(x-\bar x)^2/4}$ mit Abweichungen 0; 0,02; −0,02; 0,01; −0,01 → $\sqrt{0{,}001/4}$ = 0,0158 Hz),
RF-B1, RF-B3 und RF-C1 sind von Hand gerechnet (Formel steht in der Tabelle).


### `pruef_awf1.py`

```python
"""AW-F1 Prüfskript: Sollwerte und Herleitungen nachrechnen (NumPy, ohne SciPy)."""
import math
import numpy as np

rng = np.random.default_rng(20261202)


def spec(x, w):
    """Einseitiges Spitzenwert-Spektrum nach FG-02 2.1 (Linien k = 0..N/2)."""
    return 2.0 / w.sum() * np.fft.rfft(w * x, axis=-1)


# ---- S1: PSD-Konvention (TM Gl. 3.14/3.15) gegen HB-A S. 3-59 -------------------------
fs, N = 2500.0, 4000
df = fs / N
n = np.arange(N)
fenster = {"Rechteck": np.ones(N), "Hann": 0.5 - 0.5 * np.cos(2 * np.pi * n / N)}
sigma = 0.7                     # Effektivwert des weissen Rauschens [a]
G_wahr = 2 * sigma**2 / fs      # einseitige PSD [a^2/Hz], Integral 0..fs/2 = sigma^2
nb = 400
for name, w in fenster.items():
    W = N * np.sum(w**2) / np.sum(w) ** 2
    x = rng.normal(scale=sigma, size=(nb, N))
    AP = np.mean(np.abs(spec(x, w)) ** 2, axis=0)[1:1601]   # Linien 1..1600 (bis 1000 Hz)
    psd_tm = AP / (2 * W * df)
    psd_hba = AP / df                                          # |A1|^2 / Resolution(A1)
    print(f"S1 {name}: W_RBW={W:.4f}  mean(PSD_TM)/G={psd_tm.mean()/G_wahr:.4f}  "
          f"mean(PSD_HBA)/G={psd_hba.mean()/G_wahr:.4f}  Soll 2*W_RBW={2*W:.4f}  "
          f"PSD/AP-Faktor TM={1/(2*W*df):.4f} 1/Hz")
    # Sinus auf Linie 160 (100 Hz): Summe AP/(2 W) = A^2/2
    A = 1.3
    xs = A * np.cos(2 * np.pi * 160 * n / N + 0.4)
    APs = np.abs(spec(xs, w)) ** 2
    print(f"   Sinus: sum(AP)/(2W)={APs[1:].sum()/(2*W):.6f}  A^2/2={A*A/2:.6f}")

# ---- S3: Punktmittel und CMIF bei einer Referenz -------------------------------------
H = rng.normal(size=135) + 1j * rng.normal(size=135)
m_kompl = abs(H.mean()); m_betr = np.abs(H).mean(); m_quadr = np.sqrt(np.mean(np.abs(H) ** 2))
s1 = np.linalg.svd(H.reshape(-1, 1), compute_uv=False)[0]
print(f"S3 |komplex|={m_kompl:.4f} <= Betrag={m_betr:.4f} <= quadr={m_quadr:.4f};"
      f" sigma1={s1:.6f}  sqrt(P)*M_quadr={np.sqrt(135)*m_quadr:.6f}")

# ---- S4: kohaerenter Leistungsanteil 3D ---------------------------------------------
nd = 7
Hc = np.array([0.2 + 0.1j, 0.05 - 0.02j, 1.0 + 0.3j])     # X, Y, Z
Nv = np.array([0.03, 0.03, 0.2])                          # Rauschstd je Komponente
Xb = (rng.normal(size=nd) + 1j * rng.normal(size=nd))
Vb = Hc[:, None] * Xb[None, :] + Nv[:, None] * (rng.normal(size=(3, nd)) + 1j * rng.normal(size=(3, nd)))
APb = np.mean(np.abs(Xb) ** 2); APv = np.mean(np.abs(Vb) ** 2, axis=1)
CP = np.mean(Vb * np.conj(Xb)[None, :], axis=1)
g2 = np.abs(CP) ** 2 / (APv * APb)
CPH = CP / np.sqrt(APb)
g2_3d_a = np.sum(np.abs(CPH) ** 2) / np.sum(APv)
g2_3d_b = np.sum(g2 * APv) / np.sum(APv)
print(f"S4 gamma2 je Komp={np.round(g2,4)}  g2_3D (CPH)={g2_3d_a:.6f}  (gewichtet)={g2_3d_b:.6f}")


# ---- S5: AutoMAC, gelenkig gelagerte Platte -----------------------------------------
def mac(a, b):
    return abs(np.vdot(a, b)) ** 2 / (np.vdot(a, a).real * np.vdot(b, b).real)


Nx, Ny = 9, 15


def form(m, k, xs, ys):
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    return (np.sin(m * np.pi * X) * np.sin(k * np.pi * Y)).ravel()


xs = np.arange(1, Nx + 1) / (Nx + 1); ys = np.arange(1, Ny + 1) / (Ny + 1)
print("S5a MAC((1,1),(2,1)) volles Raster =", f"{mac(form(1,1,xs,ys), form(2,1,xs,ys)):.3e}",
      " MAC((1,1),(3,1)) =", f"{mac(form(1,1,xs,ys), form(3,1,xs,ys)):.3e}")
print("S5b Aliasing MAC((1,1),(19,1)) =", f"{mac(form(1,1,xs,ys), form(2*(Nx+1)-1,1,xs,ys)):.12f}")
xt = 0.1 + 0.5 * np.arange(Nx) / (Nx - 1); yt = 0.1 + 0.5 * np.arange(Ny) / (Ny - 1)
print("S5c Teilraster x,y in [0.1,0.6]: MAC((1,1),(2,1)) =", f"{mac(form(1,1,xt,yt), form(2,1,xt,yt)):.6f}",
      " MAC((1,1),(1,2)) =", f"{mac(form(1,1,xt,yt), form(1,2,xt,yt)):.6f}")


# ---- S6: Phasenkollinearitaet kappa und (2 kappa - 1)^2 -----------------------------
def kappa(phi):
    a, b = phi.real, phi.imag
    Gm = np.array([[a @ a, a @ b], [a @ b, b @ b]])
    return np.linalg.eigvalsh(Gm)[-1] / np.trace(Gm)


xp = np.arange(1, 12) / 12.0           # 11 Punkte, Balken gelenkig, L = 1
phi1, phi2 = np.sin(np.pi * xp), np.sin(2 * np.pi * xp)
xj = 0.3                               # Anregungsort
f1, f2, z1, z2 = 100.0, 105.0, 0.01, 0.01


def mob(f, fr, z, phij, phip):
    w, wr = 2 * np.pi * f, 2 * np.pi * fr
    return 1j * w * phij * phip / (wr**2 - w**2 + 2j * z * wr * w)


Y = mob(f1, f1, z1, np.sin(np.pi * xj), phi1) + mob(f1, f2, z2, np.sin(2 * np.pi * xj), phi2)
k = kappa(Y)
print(f"S6 kappa(ODS bei f1)={k:.6f}  (2k-1)^2={(2*k-1)**2:.6f};"
      f" reell*e^0.7: {kappa(phi1*np.exp(0.7j)):.12f}")
# Gegenprobe kappa = max_theta |Re(e^-i th phi)|^2/|phi|^2
th = np.linspace(0, np.pi, 200001)
bf = max(np.sum(np.real(np.exp(-1j * t) * Y) ** 2) for t in th[::200]) / np.sum(np.abs(Y) ** 2)
print(f"   Brute-Force (grob) {bf:.6f}")
Y2 = mob(f1, f1, z1, np.sin(np.pi * xj), phi1) + mob(f1, 400.0, z2, np.sin(2 * np.pi * xj), phi2)
k2 = kappa(Y2)
print(f"S6b f2 = 400 Hz: kappa={k2:.6f}  (2k-1)^2={(2*k2-1)**2:.6f}")

# ---- S7: Phasensteigung an der Resonanz und Drift ----------------------------------
fr, z = 603.2, 0.002
eps = 1e-4
ph = lambda f: np.angle(mob(f, fr, z, 1.0, 1.0))
dphi = (ph(fr + eps) - ph(fr - eps)) / (2 * eps)
print(f"S7 dphi/df numerisch={dphi:.6f} rad/Hz  -1/(zeta f_r)={-1/(z*fr):.6f}")
d = 0.13
print(f"   Drift 0,13 Hz: Phasenaenderung an fester Linie = {np.degrees(ph(fr)-np.angle(mob(fr, fr-d, z, 1, 1))):.2f} grad,"
      f" Naeherung {np.degrees(d/(z*fr)):.2f} grad")
# kappa einer reellen Form, deren Pol linear ueber die Scanreihenfolge driftet
P = 135
phi = np.sin(np.pi * np.linspace(0.05, 0.95, P))
frp = fr - d * np.linspace(0, 1, P)
Yd = np.array([mob(fr, frp[i], z, 1.0, phi[i]) for i in range(P)])
print(f"   kappa mit Drift 0,13 Hz ueber den Scan: {kappa(Yd):.6f}")

# ---- S8: Antriebspunkt (freie Kette), Vorzeichen, Massenlinie, Wechsel Res./Antires.
Nm = 6
m = np.full(Nm, 0.5); kk = np.full(Nm - 1, 2.0e5)
K = np.zeros((Nm, Nm))
for i in range(Nm - 1):
    K[i, i] += kk[i]; K[i + 1, i + 1] += kk[i]; K[i, i + 1] -= kk[i]; K[i + 1, i] -= kk[i]
Mh = np.diag(1 / np.sqrt(m)); lam, U = np.linalg.eigh(Mh @ K @ Mh)
Phi = Mh @ U; wr = np.sqrt(np.clip(lam, 0, None)); zr = 0.005
C = np.diag(m) @ Phi @ np.diag(2 * zr * wr) @ Phi.T @ np.diag(m)
j = 1
f = np.arange(1, 4001) * 0.25
A = np.empty(f.size, complex)
for i, fi in enumerate(f):
    w = 2 * np.pi * fi
    Z = -w**2 * np.diag(m) + 1j * w * C + K
    A[i] = -w**2 * np.linalg.solve(Z, np.eye(Nm)[j])[j]      # Akzeleranz (m/s^2)/N
print(f"S8 Massenlinie: A(0,25 Hz)={A[0]:.5f}, 1/m_ges={1/m.sum():.5f}")
Ymob = A / (1j * 2 * np.pi * f)
print(f"   Re(Y) >= 0 Anteil={np.mean(Ymob.real >= 0):.4f}; mit s=-1: {np.mean((-Ymob).real >= 0):.4f}")
print(f"   Modalkonstanten am Antriebspunkt phi_jr^2 (elastisch) >0: {np.all(Phi[j,1:]**2>0)}")
mag = np.abs(A)
pk = np.where((mag[1:-1] > mag[:-2]) & (mag[1:-1] > mag[2:]))[0] + 1
tl = np.where((mag[1:-1] < mag[:-2]) & (mag[1:-1] < mag[2:]))[0] + 1
ev = sorted([(f[i], "R") for i in pk] + [(f[i], "A") for i in tl])
print("   Folge:", "".join(e[1] for e in ev), " Eigenfreq:", np.round(wr[1:] / 2 / np.pi, 2))

# Starrkoerper: Antriebspunkt-Akzeleranz n.(I/m + [r]x^T J^-1 [r]x) n >= 1/m
mm = 5.0
J = np.diag([0.02, 0.05, 0.06])
def skew(a): return np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
mins = []
for _ in range(1000):
    r = rng.uniform(-0.2, 0.2, 3); nn = rng.normal(size=3); nn /= np.linalg.norm(nn)
    S = skew(r)
    Arb = nn @ (np.eye(3) / mm + S.T @ np.linalg.inv(J) @ S) @ nn
    mins.append(Arb * mm)
print(f"S8b Starrkoerper: min(A*m)={min(mins):.6f} (Soll >= 1)")

# ---- S9: Statistik fuer Mindestzahl -------------------------------------------------
def c4(nn):
    return math.sqrt(2 / (nn - 1)) * math.exp(math.lgamma(nn / 2) - math.lgamma((nn - 1) / 2))


def t_quantil(p, nu):
    # Quantil der t-Verteilung ueber numerische Integration der Dichte und Bisektion
    def cdf(t):
        xx = np.linspace(0, t, 200001)
        c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
        dens = c * (1 + xx**2 / nu) ** (-(nu + 1) / 2)
        return 0.5 + np.trapezoid(dens, xx)
    lo, hi = 0.0, 200.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if cdf(mid) < p else (lo, mid)
    return 0.5 * (lo + hi)


for nn in (2, 3, 4, 5, 6, 8, 10, 20):
    rel_s = math.sqrt(1 - c4(nn) ** 2) / c4(nn)
    t = t_quantil(0.975, nn - 1)
    print(f"S9 n={nn:2d}: c4={c4(nn):.4f} rel.Std(s)={rel_s:.3f}  t_0,975={t:.3f}  t/sqrt(n)={t/math.sqrt(nn):.3f}")
# MC-Gegenprobe rel.Std(s) fuer n=3, 5
for nn in (3, 5):
    s = np.std(rng.normal(size=(200000, nn)), axis=1, ddof=1)
    print(f"   MC n={nn}: rel.Std(s)={s.std()/s.mean():.3f}")

# ---- S10: gepooltes H1 aus zwei Dateien ---------------------------------------------
H0 = 0.3 - 0.4j
def bloecke(nd):
    X = rng.normal(size=nd) + 1j * rng.normal(size=nd)
    V = H0 * X + 0.5 * (rng.normal(size=nd) + 1j * rng.normal(size=nd))
    return X, V
X1, V1 = bloecke(7); X2, V2 = bloecke(25)
cp = lambda V, X: np.mean(V * np.conj(X)); ap = lambda X: np.mean(np.abs(X) ** 2)
pool = (7 * cp(V1, X1) + 25 * cp(V2, X2)) / (7 * ap(X1) + 25 * ap(X2))
alle = cp(np.r_[V1, V2], np.r_[X1, X2]) / ap(np.r_[X1, X2])
print(f"S10 gepoolt={pool:.10f}  alle Bloecke={alle:.10f}")
```

### `s8b.py`

```python
import numpy as np
Nm=6; m=np.full(Nm,0.5); kk=np.full(Nm-1,2.0e5); K=np.zeros((Nm,Nm))
for i in range(Nm-1):
    K[i,i]+=kk[i];K[i+1,i+1]+=kk[i];K[i,i+1]-=kk[i];K[i+1,i]-=kk[i]
Mh=np.diag(1/np.sqrt(m)); lam,U=np.linalg.eigh(Mh@K@Mh); Phi=Mh@U
print(np.round(Phi[1,:],6)); print(np.round(np.sqrt(np.clip(lam,0,None))/2/np.pi,3))
```
