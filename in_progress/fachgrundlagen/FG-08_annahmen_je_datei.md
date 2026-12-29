<!-- Fachgrundlage FG-08: Annahmen je Datei (Mittelung, Punktstatus, Fenster, σ im Vergleich). Paket FG-ANN, strukturdynamik-experte, 2026-12-24. -->

> **Status: freigegeben 2026-12-24 (Nutzer)**; die Quellenkorrektur vom 2026-12-28 (Paket FG-08-QUELLEN; betroffen: 1, 2, 3.3, 4.1, 4.2 Spalte „Beleg“, 5.1, 5.3, 7, 10, 11) ist **freigegeben 2026-12-28 (Nutzer)**. Regeln, Zahlen und Referenzfälle sind davon nicht berührt. (Entscheidungen F1 bis F5 in Abschnitt 10). Ergänzt FG-02 (3.3, 3.4, 3.8, 4, 11) und FG-03 (4.2); die dortigen Texte sind unverändert, nötige Nachträge stehen in Abschnitt 8. Nichts wurde für diese Fachgrundlage am Gerät geprüft.
> Kennzeichen: **[Q]** in der Quelle gelesen (Abschnitt 11) · **[D]** aus der Beispieldatei gerechnet · **[G]** am Gerät gelesen (Berichte vom 2026-11-02 und 2026-11-23) · **[A]** eigene Herleitung · **[N]** numerisch nachgerechnet (Anhang) · **[H]** Hypothese · **[V]** Vorschlag, Entscheidung des Nutzers.

# FG-08 – Annahmen je Messdatei

## 1 Zweck

Werte, die an einer einzigen Datei (`20261012_ref_Mitte.svd`, PSV 10.4) bestätigt wurden, gelten im Code still für jede Datei (Review REV-AUSW, Befunde 1 bis 3; dazu der σ-Befund). Dieses Dokument legt fest, welcher Wert je Datei gilt, woher er kommt und wann er offen bleibt. Eigene Datei statt Ergänzung in FG-02, weil die Regeln FG-02 **und** FG-03 betreffen und beide freigegeben sind.

**Kernaussagen**

1. Die Mittelungsart entscheidet, ob ε definiert ist: bei „komplex“ und „Betrag“ ja, bei „aus“, „Zeit“ und „Peak Hold“ nein (NaN).
2. Bei aktivem Signal Enhancement ist die Zahl der gemittelten Blöcke **je Punkt** verschieden. Dass sie im Punktfeld +0x3C steht, ist **plausibel**, aber von keiner Herstellerquelle belegt (3.3). Die eingestellte Anzahl (7) ist dann nur der Mindestwert.
3. `feld_04` ist eine Bitmaske (`PTCScanStatus`). Als gültig verwendet werden nur „Gültig“ und „Optimal“. Das ist eine eigene Regel, gestützt auf Handbuchstellen, aber keine allgemeine Definition von PSV (4.1).
4. Ohne bekanntes Fenster ist der Effektivwert mit $W_\mathrm{RBW}=1$ eine **obere Grenze**, kein bestätigter Wert.
5. σ ohne B-1 kommt je Messung aus dem **eigenen** Δf.

## 2 Konventionen

Unverändert aus FG-02 Abschnitt 2: Zeitabhängigkeit $e^{+i\omega t}$; einseitige Spitzenwertspektren; $\mathrm{AP}_a=\langle|\hat A|^2\rangle$ in $[a]^2$, $\mathrm{CP}_{ab}=\langle\hat A\hat B^*\rangle$ in $[a][b]$ (a Antwort, b Referenz); $H_1=\mathrm{CP}_{ab}/\mathrm{AP}_b$ in $[a]/[b]$; Winkel in rad, Frequenzen in Hz.

| Zeichen | Bedeutung | Einheit |
|---|---|---|
| $n_\mathrm{set}$ | eingestellte Mittelungsanzahl (Stream `Average`, 4. `int32`) | 1 |
| $m_p$ | Mittelungen des Punkts p (Punktfeld +0x3C, `feld_3c`; Zuordnung plausibel, 3.3) | 1 |
| $n_{d,p}$ | in den Formeln verwendete Mittelungsanzahl | 1 |
| $W_c$ | Fensterfaktor $W_\mathrm{RBW}$ des Kanals c | 1 |

## 3 Mittelungsanzahl und Zufallsfehler (Frage 1)

### 3.1 Formeln

Aus FG-02 3.4/3.5, jetzt mit $n_{d,p}$ je Punkt:

$$\varepsilon_{pk}=\frac{\sqrt{1-\gamma^2_{pk}}}{\sqrt{\gamma^2_{pk}}\,\sqrt{2n_{d,p}}}\ [1],\qquad
\sigma_{\varphi,pk}=\varepsilon_{pk}\ [\mathrm{rad}],\qquad
\varepsilon_{\gamma^2,pk}=\frac{\sqrt2\,(1-\gamma^2_{pk})}{\sqrt{\gamma^2_{pk}}\,\sqrt{n_{d,p}}}\ [1],\qquad
w_{pk}=\frac{2n_{d,p}\,\gamma^2_{pk}}{1-\gamma^2_{pk}}\ [1].$$

**Herleitung von ε [A].** Mit $V_b=HR_b+N_b$ (unkorreliertes Rauschen am Ausgang, Varianz $\sigma_N^2$) gilt $\hat H_1-H=\sum_bN_bR_b^*/\sum_b|R_b|^2$. Bei gegebenen $R_b$ ist die komplexe Varianz $\sigma_N^2/\sum_b|R_b|^2$. Bei konstantem $|R|^2=S$ ist das $\sigma_N^2/(n_dS)$. Mit $(1-\gamma^2)/\gamma^2=\sigma_N^2/(|H|^2S)$ entfällt davon die Hälfte auf den Betrag, also $\varepsilon^2=(1-\gamma^2)/(2n_d\gamma^2)$. Die andere Hälfte steht quer dazu und ergibt $\sigma_\varphi=\varepsilon$ (für kleine ε).

**Schwankt die Referenz** komplex-gaußisch (Zufallsanregung), ist $\mathrm E[1/\sum|R_b|^2]=1/(S(n_d-1))$. Der wahre Fehler ist dann um $\sqrt{n_d/(n_d-1)}$ größer: 1,225 bei 3, 1,080 bei 7, 1,054 bei 10. Die Monte-Carlo-Rechnung bestätigt beide Fälle (Abweichung ≤ 1,3 %) [N]. Das erklärt die in FG-02 3.4 beobachteten „bis zu 8 %“ bei $n_d=7$. Die Formel selbst bleibt unverändert.

### 3.2 Regel je Mittelungsart

| Code (`PTCAverageType`) | Art | $n_{d,p}$ | γ², ε, $\sigma_\varphi$, $w$ | Bezeichnung | Begründung |
|---|---|---|---|---|---|
| 2 | komplex | nach 3.3 | nach 3.1 | H1 | [Q] TM 3-5 |
| 1 | Betrag | nach 3.3, **wie komplex** | nach 3.1 | H1 | CP wird immer komplex gemittelt; „The method of averaging has no influence on the signals H1/H2/Coherence“ [Q] TM 6-5, 3-5 |
| 0 | aus | **1**, unabhängig vom Feld „Anzahl“ | alle NaN | **FRF** | Ohne Mittelung ist die Kohärenz immer 1; PSV zeigt FRF statt H1/H2 und keine Kohärenz [Q] TM 3-5 |
| 3 | Zeit | **1** (Spektrum aus **einer** gemittelten Zeitfolge) | alle NaN | FRF | Mittel oder Median vor der FFT [Q] TM 6-1, 6-3; $\gamma^2\equiv1$ algebraisch [A], [N] |
| 4 | Peak Hold | **1** (je Linie stammen alle Kanäle aus **einem** Block) | alle NaN | FRF | Übernommen wird der Block mit dem größten Referenzbetrag [Q] TM 6-7; $\gamma^2\equiv1$ [A], [N] |
| – | nicht lesbar | unbekannt | ε, $\sigma_\varphi$, $w$ NaN; γ² bleibt, außer nach 3.4 | H1 mit Hinweis | keine Vorgabe 7 einsetzen |

**Warum $\gamma^2\equiv1$ bei $n_d=1$ [A]:** Mit nur einem Wertepaar ist $|\hat V\hat R^*|^2/(|\hat V|^2|\hat R|^2)=1$, auch für völlig unabhängige Signale ([N]: Abweichung < 2·10⁻¹⁵). Formal ergäbe das ε = 0, also scheinbar fehlerfreie Daten. Deshalb NaN und nicht 0.

**Nachtrag 2026-12-25, Nutzerentscheid:** γ² = NaN heißt „nicht prüfbar“ (Punkt bewegt, Vermerk) nur bei $n_d=1$; NaN bei $n_d\ne1$ (z. B. AP = 0) ist ein Datenmangel, der Punkt steht (FG-04 A-1).

Zusätze:

- **Zeitmittelung** senkt das Rauschen trotzdem. Wie stark, ist aus den gespeicherten Spektren nicht bestimmbar. PSV bietet sie nur im Messmodus „Time“ an [Q] SM 7-5; in einer FFT-Datei ist Code 3 also nicht zu erwarten und wird gemeldet.
- **Peak Hold:** AP enthält Maxima statt Mittelwerte. Band-`rms` und PSD sind dann keine Effektivwerte und bekommen das Kennzeichen „Peak Hold: kein Effektivwert“ [A]. PSV nennt die Signale auch hier H1/H2/Kohärenz [Q] TM 6-7; unser Name „FRF“ weicht also bewusst ab.
- **Betrag:** Das Antwortspektrum CPH ist $\langle|\hat V|\rangle$ mit zugewiesener Phase [Q] TM 6-5. $|\mathrm{CPH}|^2=\gamma^2\mathrm{AP}$ (FG-02 3.1) gilt dann nicht, und der Ersatz $\mathrm{CP}/\sqrt{\mathrm{AP}_b}$ ist **nicht** das PSV-Spektrum. Ob die Datei CPH so ablegt, ist offen [H].
- **Anzeige:** γ² = NaN heißt „Kohärenz nicht prüfbar“, nicht „γ² unter der Schwelle“. Punkte dürfen deswegen nicht als unsicher markiert werden (FG-02 3.9 K1-7b, FG-03 K2-4).

### 3.3 Mittelungsanzahl je Punkt

PSV verlangt $3\le n_\mathrm{set}\le10000$ [Q] BEM. Ist **Signal Enhancement (SE) aktiv**, kommen je nach Rauschen weitere Mittelungen dazu: „Fast“ keine, „Defaults“ bis 3-fach, „Best“ bis 5-fach [Q] SM 7-25; TM 13-7 nennt „up to five times the manually set averages“ und vergleicht dafür den Rauschpegel **jedes Scanpunkts** mit den vorherigen. Die Zahl ist also eine Punktgröße, höchstens $5\,n_\mathrm{set}$. Blöcke mit Overrange werden nicht mitgemittelt, außer wenn bis dahin nur solche vorliegen [Q] SM 7-6, 7-25.

**Quellenlage zu `feld_3c`:** Belegt sind die Wirkung von SE und die Obergrenze (oben). **Nicht belegt** ist, dass die Zahl in der `.svd` steht und dass +0x3C dieses Feld ist; keines der gelesenen Handbücher beschreibt das Dateiformat. Die Zuordnung ist ein Schluss aus `MeasPoint.AverageCount` und der Datenprüfung, Status **„plausibel“**. Welche SE-Stufe die Beispieldatei nutzt, ist ebenfalls nicht belegt.

**Gründe, dass $m_p$ (`feld_3c`) die Zahl der gemittelten Blöcke ist:**

1. `MeasPoint.AverageCount` ist „the number of averages that contributed to the measurement result at this measurement point“ und kann bei SE von der Einstellung abweichen [Q] BEM (`MeasPoint`, `DataPoint`).
2. `feld_3c` stimmt an 6 Punkten mit `AverageCount` überein, allerdings überall mit dem Wert 7, also ohne Trennschärfe [G]. Im selben Satz ist `feld_08` an diesen 6 Punkten bitgleich mit `MeasPoint.Sigma` [G, D]; das stützt die Zuordnung des Satzaufbaus.
3. Der Wertebereich 7 bis 25 passt zu $n_\mathrm{set}=7$ und höchstens 5-fach [D]; die Zeitstempel zeigen, dass so viele Blöcke **erfasst** wurden (FG-02 11, M5).
4. **Neu, aus den Daten [D, N]:** Aus der Streuung von $H_1$ zwischen Nachbarlinien im Rauschbereich (0,02 < γ̂² < 0,3) folgt die Zahl der **gemittelten** Blöcke:

| `feld_3c` | Punkte | Mittel $m_p$ | Schätzung aus der Streuung (95-%-Bereich, Bootstrap über Punkte) |
|---|---|---|---|
| 7 | 102 | 7,0 | 7,4 [7,0; 7,9] |
| 8–10 | 13 | 8,8 | 10,7 [9,0; 12,3] |
| 11–15 | 13 | 12,5 | 12,3 [10,4; 14,2] |
| 16–25 | 7 | 19,3 | 17,8 [13,4; 22,3] |

Würde PSV immer nur 7 Blöcke mitteln, stünde in jeder Zeile etwa 7 (Kontrollrechnung mit $n=7$: 6,1 bis 7,1). Das ist widerlegt. Das Verfahren ist eine grobe Schätzung (Kontrollrechnung: je nach wahrem γ² bis etwa 25 % Abweichung) und **kein** Ersatz für $m_p$. **Die in FG-02 M5 offene Frage ist damit für die Beispieldatei beantwortet: die zusätzlichen Blöcke werden mitgemittelt** (Datenprüfung [D, N], im Einklang mit TM 13-7; die Zuordnung des Felds bleibt „plausibel“)**.** Offen bleibt die direkte Gegenprobe an einem Punkt mit $m_p\ne7$ (Label 288, Punktindex 72, `feld_3c` = 25).

**Gewichtung bei SE.** PSV gewichtet bei aktivem SE mit 1/Rauschpegel² [Q] S06 Folie 15 (Schulungsunterlage, Herstellerangabe); TM 13-7 sagt nur, dass nach dem Rauschpegel gewichtet wird und rauscharme Messungen mehr zählen. Mit $\sum w_b=1$ und Rauschvarianz $\sigma_b^2$ je Block folgt [A]

$$n_\mathrm{eff}=\frac{\sum_bw_b\sigma_b^2}{\sum_bw_b^2\sigma_b^2}.$$

Für $w_b\propto1/\sigma_b^2$ ist $n_\mathrm{eff}=m_p$ exakt; Formel 3.1 gilt dann mit $n_d=m_p$. Passt das breitbandig geschätzte Gewicht an einer Linie nicht, weicht $n_\mathrm{eff}$ ab (Beispiel RF-A5: 10,8 statt 15) [N]. Die Gewichte stehen nicht in der Datei. Der Hinweis lautet deshalb „SE-Gewichtung nicht berücksichtigt“.

**Regel [V, F1]** für Art 1 und 2, je Punkt:

$$n_{d,p}=\begin{cases}m_p & 1\le m_p\le5\,n_\mathrm{set}\\ n_\mathrm{set} & m_p>5\,n_\mathrm{set}\ \text{(mit Warnung, Feld unplausibel) oder Feld nicht vorhanden}\\ \text{unbekannt (NaN)} & m_p\le0\end{cases}$$

- $m_p<n_\mathrm{set}$ (z. B. abgebrochener Punkt): $m_p$ verwenden und melden.
- $m_p=1$: wie „aus“ (NaN) für diesen Punkt.
- `AverageCount` ist an nicht gemessenen Punkten **−1** [G, COM, 2026-11-23]. `feld_3c` ist im Leser als `uint32` deklariert; −1 erschiene als 4 294 967 295. Es ist als `int32` zu lesen.

### 3.4 Gegenprobe Mittelung (Vorschlag P-12)

Mit $d=\max_{p,k}|\gamma^2_{pk}-1|$ über gültige Punkte (roh, vor dem Ersetzen durch NaN), Grenze $10^{-5}$ wie P-05:

| Mittelungsart laut Datei | $d\le10^{-5}$ | $d>10^{-5}$ |
|---|---|---|
| aus, Zeit, Peak Hold | ok | **fehler**: Datei enthält doch gemittelte Spektren, Mittelungsfeld nicht vertrauenswürdig; $n_d$ unbekannt |
| komplex, Betrag | warnung „γ² überall 1, Mittelung prüfen“ | ok |
| nicht lesbar | wie „aus“ behandeln (γ² NaN, FRF) | $n_d$ unbekannt |

### 3.5 Überlappung

Die Formeln setzen unabhängige Blöcke voraus, also Überlappung 0. Im Leser gibt es dafür kein Feld; am Gerät gelesen wurde 0 [G]. Das Messprotokoll der eigenen Software enthält `ueberlappung_prozent`. Bei bekannter Überlappung > 0 gilt der Hinweis „Blöcke korreliert, ε zu klein“, ohne Zahlenkorrektur.

## 4 Punktstatus `feld_04` (Frage 2)

### 4.1 Belegt

- `MeasPoint.ScanStatus` ist eine Bitmaske; die Werte stehen in `PTCScanStatus` [Q] BEM, identisch in PFA.
- `feld_04` ist dieses Feld: Label 132, 133, 134, 348, 349, 350 haben COM-Wert 3 und Dateiwert 3 [G]; 1 an 18 und 3 an 117 Punkten ergeben die von PSV angezeigten 13,3 % „Gültig“ und 86,7 % „Optimal“ [D, G].
- 3 = Gültig (1) + Optimal (2). „Optimal“ gibt es nur mit SE und heißt: vergleichsweise geringes Rauschen. PSV kann am Scanende zwischen beiden wechseln [Q] SM 8-5, TM 13-7. „Gültig“ ist also **nicht** schlecht, und Optimal ist keine Aussage über die absolute Datenqualität.
- **Was die Handbücher zu „gültig“ sagen.** Eine allgemeine Definition für die Auswertung steht in keiner gelesenen Quelle. Belegt sind vier Einzelstellen:
  - **Zusammenführen von Einzelmessungen** (Abschnitt „Merging Individual Measurements“): „Valid data (Scan status Valid or Optimal) have priority over invalid data (Scan status Not Measured, Overrange, Invalidate, Disabled, Not Reachable or VT Failed)“ [Q] PM 3-37. Das ist ein Auswahlkriterium für diesen Vorgang.
  - **Interpolationsstatus:** „Valid“ für Punkte mit Scanstatus Valid oder Optimal, „Invalid“ für Not Measured, Overrange, Invalidated, Disabled, Not Reachable, Hidden und VT Failed [Q] PM 4-10. Dieselbe Seite umschreibt gültige Daten beim Status „Interpolate Valid“ ausdrücklich: „although valid measurement data is available (i.e. scan status Valid or Optimal)“ [Q] PM 4-10. Das ist der deutlichste Beleg für „gültig = Valid oder Optimal“, steht aber ebenfalls nur im Abschnitt zur Interpolation.
  - **Gemitteltes Spektrum:** „calculated from the amplitude spectra of the valid scan points“ [Q] PM 3-24. Was „valid“ dort umfasst, sagt die Stelle nicht.
  - **Von Hand auf „Ungültig“ gesetzte Punkte:** Das gemittelte Spektrum wird entsprechend korrigiert [Q] PM 4-7; ungültige Punkte werden darin nicht berücksichtigt [Q] S11 Folie 31.
- **Overrange im Mittel über alle Punkte [A]:** Dass PSV Overrange-Punkte dort weglässt, ist **nirgends ausdrücklich belegt**. Es ist ein Schluss aus PM 3-24 zusammen mit der Einteilung in PM 3-37 und 4-10, die für andere Vorgänge gilt. Der Ausschluss in 4.2 ist deshalb eine eigene Regel und kein nachgewiesenes PSV-Verhalten; sie bleibt bestehen (Nutzerentscheid 2026-12-28). Die Beispieldatei enthält keinen Overrange-Punkt, kann den Schluss also nicht prüfen.

**Gültigkeit über die Beispieldatei hinaus:** Die Bitwerte sind dokumentiert und nicht dateiabhängig. Feldposition und Kodierung sind nur für `MeasPoints` Version 7 und nur für die Werte 1 und 3 bestätigt. Wert 0 wurde über COM an nicht gemessenen Punkten gelesen [G], nicht in einer `.svd`. Alle anderen Werte sind in Dateien **nie beobachtet**. „M6 bestätigt“ darf deshalb nur die Deutung des Felds meinen. „Alle Punkte gültig“ ist ein Ergebnis je Datei.

### 4.2 Regel (Ausschluss geht vor)

Eigene Regel [A]. Die Spalte „Beleg“ nennt die Stellen, auf die sie sich stützt; PM 3-37 gilt dabei nur für das Zusammenführen, PM 4-10 nur für den Interpolationsstatus (4.1).

$$\text{gültig}_p=\big(s_p\,\&\,3\ne0\big)\ \wedge\ \big(s_p\,\&\,\lnot(3\,|\,14336)=0\big),\qquad 14336=2048+4096+8192.$$

| Bit | Name | Folge | Beleg |
|---|---|---|---|
| 0 (kein Bit) | nicht gemessen | ausschließen | [A], gestützt auf PM 3-37, 4-10 |
| 1, 2 | Gültig, Optimal | verwenden | [A], gestützt auf PM 3-37, 4-10 |
| 4 | Overrange | ausschließen; Daten vorhanden, Pegel kann trotzdem richtig sein (Reserve 25 % bzw. 100 %) [Q] PM 4-3 | [A], Schluss aus PM 3-24, 3-37, 4-10; PSV-Verhalten im Mittel nicht belegt (4.1) |
| 8, 16, 64, 256 | Ungültig, Gesperrt, Nicht erreichbar, VT fehlgeschlagen | ausschließen | [A], gestützt auf PM 3-37, 4-10; für „Ungültig“ (von Hand gesetzt) [Q] PM 4-7, S11 Folie 31 |
| 128 | Verdeckt | ausschließen | [Q] PM 4-3 (für mindestens einen Strahl nicht erreichbar); in PM 3-37 nicht genannt, in PM 4-10 unter „Invalid“; Entscheidung F5 [V] |
| 32 | ungültige Frames (nur MultiFrame) | ausschließen, **offen** melden | Wirkung auf FFT-Daten nicht dokumentiert [V] |
| 512, 1024 | Interpolieren, Interpolation fehlgeschlagen | ausschließen, **offen** melden | Punkt soll durch Nachbarwerte ersetzt werden; Verhalten im PSV-Mittel für „Interpolate Valid“ nicht belegt [V] |
| 2048, 4096, 8192 | Zuordnungen (nur MPV-Dateien) | Bit ändert die Gültigkeit nicht, **offen** melden | nur Zuordnung, in `.svd` nicht zu erwarten |
| ≥ 16384 | undokumentiert | ausschließen, **offen** melden | fail-closed |
| < 0 | – | Feld nicht deutbar: M6 offen, kein „bestätigt“ | – |

**P-10** nennt immer die Anzahl je Code. `ok` gilt nur, wenn alle Punkte gültig sind **und** kein offenes Bit vorkommt; sonst `hinweis`; kein gültiger Punkt: `fehler`, Punktmittel NaN. Ausgeschlossene Punkte bleiben im Bild und werden gekennzeichnet (KONVENTIONEN).

## 5 Fenster und $W_\mathrm{RBW}$ (Frage 3)

### 5.1 Formel

$$X_\mathrm{RMS}=\sqrt{\frac{\sum_{k\in\mathrm{Band}}\mathrm{AP}_k}{2W_c}}\ [a],\qquad W_c=\frac{N\sum_nw_n^2}{(\sum_nw_n)^2}\ [1],\qquad \mathrm{PSD}_k=\frac{\mathrm{AP}_k}{2W_c\Delta f}\ [a]^2/\mathrm{Hz}.$$

**Quellenlage, je Formel getrennt:**

- **$X_\mathrm{RMS}$ [Q]:** TM Gl. 3.17 (S. 3-8), $\mathrm{RMS}=\sqrt{\sum_n\mathrm{AP}_n/(2W_\mathrm{RBW})}$. Über die gesamte Bandbreite zählt ein Gleichanteil nicht mit (Summe ab n = 1), bei Frequenzbändern zählen nur die Linien innerhalb der Bandgrenzen.
- **PSD [Q]:** TM Gl. 3.14 und 3.15 (S. 3-7), $\mathrm{RBW}=\Delta f\,W_\mathrm{RBW}$ und $\mathrm{PSD}=\mathrm{AP}/(2\,\mathrm{RBW})$.
- **Zahlenwerte $W_\mathrm{RBW}$ [Q]:** TM Tab. 5.1 (S. 5-7).
- **$W_c=N\sum w_n^2/(\sum w_n)^2$ [A]:** eigene Herleitung, **kein Handbuchzitat**. Das Theory Manual nennt $W_\mathrm{RBW}$ nur „Window factor for the resolution bandwidth“ und verweist auf die Tabelle. Eine Fachquelle für die Gleichsetzung mit der äquivalenten Rauschbandbreite steht aus (`harris1978windows`, `brandt2011noise`: nur Metadaten, Volltext auf der Leseliste, Priorität A).

**Herleitung von $W_c$ [A].** Mit $\hat X_k=\frac{2}{\sum w_n}\sum_nw_nx_ne^{-2\pi ikn/N}$ gilt für ein stationäres Zufallssignal mit einseitiger PSD $G$ (breitbandig, in $[a]^2/\mathrm{Hz}$) $\mathrm E[\mathrm{AP}_k]=\frac{4}{(\sum w_n)^2}\sum w_n^2\cdot\frac G2f_s=2\,\frac{N\sum w_n^2}{(\sum w_n)^2}\,\Delta f\,G$ (ausführlich in AW-F1 5.1). Die Summe über das Band ist damit $2W_cX_\mathrm{RMS}^2$. Für einen Sinus mit Amplitude $A$ auf einer Linie liefert Parseval $\sum_k\mathrm{AP}_k=A^2W_c$, also ebenfalls $2W_cX_\mathrm{RMS}^2$. In beiden Fällen steht $W_c$ genau dort, wo Gl. 3.17 $W_\mathrm{RBW}$ setzt. Die Rechnung stimmt mit den Werten aus Tab. 5.1 überein (Tabelle unten); das stützt die Gleichsetzung, ersetzt aber keine Fachquelle.

| Code (`PTCWindowFunction`) | Fenster | $W_c$ laut TM Tab. 5.1 | eigene Rechnung [N] | $X_\mathrm{RMS}$ mit $W=1$ zu groß um |
|---|---|---|---|---|
| 0 | Rechteck | 1,00 | 1 | 0 % |
| 1 | Bartlett | 1,33 | 4/3 | 15,5 % |
| 2 | Blackman-Harris | 2,00 | 2,0044 (4 Terme, −92 dB) | 41,6 % |
| 3 | Exponential | nicht angegeben | $\frac q2\coth\frac q2$, $q=T/\tau$ | – |
| 4 | Flat Top | 3,77 | 3,7702 (5 Terme 1/1,93/1,29/0,388/0,028) | 94,2 % |
| 5 | Force | nicht angegeben | hängt vom Parameter ab | – |
| 6 | Hamming | 1,36 | 1,3628 (0,54/0,46) | 16,7 % |
| 7 | Hanning | 1,50 | 1,5 | 22,5 % |
| 8 | Tapered Hanning | 1,08 **nur für Parameter 10** | 1,0802 (je 10 % Flanke) | 3,9 % |

- Verwendet werden Rechteck 1, Hanning 1,5, Bartlett 4/3 exakt und sonst die Tabellenwerte. Rechteck, Hanning und Bartlett sind damit auch durch die Tabelle gedeckt (1,00; 1,50; 1,33). Welche Koeffizienten PSV für Blackman-Harris und Flat Top nutzt, ist nicht belegt; die Übereinstimmung gilt auf zwei Nachkommastellen.
- **Exponential und Force** sind für ausklingende Signale gedacht und stehen deshalb nicht in der Tabelle [Q] TM 5-7. Für sie gibt es keinen `rms`: NaN mit Hinweis.
- **Gültigkeit:** Die Korrektur mit $W_c$ gilt für Signale, deren Leistung gleichmäßig über den Block verteilt ist. Bei Burst-Anregung mit Hanning hängt das Ergebnis von der Lage im Block ab (FG-V1 Abschnitt 2: Faktor 1,5 bis 3,75 statt 1,5).
- Das Fenster ist eine **Kanaleigenschaft** [Q] BEM. $W_c$ gehört also zum Kanal. Haben Antwort und Referenz verschiedene Fenster, kürzt sich der Fenstereinfluss in $H_1$ nicht: Warnung.
- **Nicht betroffen** von $W_c$ sind H1, γ² und Punktmittel. **Betroffen** ist aber die Gültigkeit von B und ζ: Hanning verbreitert scharfe Spitzen (FG-V1), und der Fit auf transienten Daten ist dafür nicht geprüft (FG-03 3.6). Bei unbekanntem oder anderem Fenster als Rechteck gehört dieser Hinweis an ζ.

### 5.2 Woher das Fenster kommt (Reihenfolge)

1. **Messprotokoll der eigenen Software**, wenn dessen `messdatei_sha256` zur Datei passt: `einstellungen_ist.gruppen.kanaele.k<i>.fensterfunktion` ist der vor der Messung am Gerät gelesene Code [G: Feld in den Protokollen vom 2026-11-23 vorhanden, das waren Trockenläufe ohne Messdatei]. Status „bestätigt (Messprotokoll)“.
2. **Beispieldatei** mit SHA-256 `7ef46262df0055f5a45470ae0fc5e6bde547624cdee6b5dc3838060a452e790b`: Rechteck, „bestätigt am 2026-11-02“. Nur für diese Datei.
3. **Angabe des Nutzers** zur Datei: Status „Angabe des Nutzers“, nicht „bestätigt“.
4. Sonst **unbekannt**.

### 5.3 Regel bei unbekanntem Fenster [V, F2]

Nach Cauchy-Schwarz ist $(\sum w_n)^2\le N\sum w_n^2$, also immer $W_c\ge1$ [A] (mit $W_c$ nach der Herleitung in 5.1). Für alle Fenster der TM Tab. 5.1 folgt $W_\mathrm{RBW}\ge1$ auch unmittelbar aus den Tabellenwerten [Q]. Deshalb gilt

$$X_\mathrm{RMS}\le\sqrt{\tfrac12\textstyle\sum\mathrm{AP}_k},\qquad\text{für die Fenster der Tabelle auch}\quad X_\mathrm{RMS}\ge\sqrt{\tfrac12\textstyle\sum\mathrm{AP}_k/3{,}77}.$$

Vorschlag: Wert mit $W=1$ ausgeben, aber als **„≤ …, Fenster unbekannt“** kennzeichnen (Status M5 `w_rbw`: „Annahme (Fenster nicht aus der Datei lesbar)“). Dasselbe gilt für die PSD. Keine Pflichteingabe beim Öffnen, weil H1, γ² und Formen nicht davon abhängen. Für Zahlen in der Thesis ist die Angabe des Fensters Pflicht.

### 5.4 Gegenprobe mit den Banddaten (Vorschlag P-13)

PSV speichert je Punkt den Bandwert $B_c$ des AP-Signals über die ganze Bandbreite. Definiert wird

$$W_{\mathrm{dat},c}=\frac{\tfrac12\sum_{k}\mathrm{AP}_{c,k}}{B_c}\ [1].$$

An der Beispieldatei ist $W_\mathrm{dat}=1$ auf $6\cdot10^{-8}$ (fünf Kanäle, 135 Punkte) [D]. **Rechnet PSV die Banddaten nach Gl. 3.17, wäre $W_\mathrm{dat}=1{,}5$ bei Hanning** [H]; das ist mit einer Rechteckdatei nicht prüfbar. Daraus folgt:

- $W_\mathrm{dat}$ passt auf 0,5 % zum angenommenen $W_c\ne1$: ok.
- $W_\mathrm{dat}\approx1$ beweist **kein** Rechteckfenster, solange keine Datei mit anderem Fenster vorliegt.
- $W_\mathrm{dat}\ne1$ bei angenommenem Rechteck: warnung „Fenster vermutlich nicht Rechteck“. Der Wert wird nicht automatisch übernommen.
- Folge für den Namen `rms_psv` (FG-02 3.8, ohne $W$): „wie PSV“ ist nur für Rechteck belegt. Bei anderem oder unbekanntem Fenster darf er nicht als PSV-Wert bezeichnet werden.

Die geplante Prüfdatei A (Hanning, Versuchsplan im Ordner `2026-11-09_pruefdateien-warteschlange`) klärt das; sie liegt im Repository nicht vor.

## 6 σ im Vergleich ohne B-1 (Frage 4)

**Bestätigt: σ_A und σ_B je aus dem eigenen Δf.** Die Grenze 0,0508 Δf aus FG-02 3.9 beschreibt den Rasterfehler einer Messung auf **ihrem** Frequenzraster. Also

$$\sigma_A=c\,\Delta f_A,\quad\sigma_B=c\,\Delta f_B\ [\mathrm{Hz}],\quad c=0{,}0508;\qquad \text{signifikant}\iff|f^B-f^A|>2\sqrt{\sigma_A^2+\sigma_B^2}.$$

Der Ausdruck ist symmetrisch in A und B; beim Tausch ändern sich nur die Vorzeichen der Differenzen. Fehlt B-1 nur in einer Messung, wird nur deren σ ersetzt. Der Code nimmt derzeit für beide das Δf von A (`vergleich.py`, `sigma_ohne_b1_hz=… * df`). Bei $\Delta f_A=\Delta f_B$ ändert sich nichts. $\Delta f_\mathrm{tol}$ mit dem größeren Δf (FG-05 N1) ist bereits symmetrisch.

**Zusätzlicher Befund [V, F4]:** c = 0,0508 gilt nur ab $B/\Delta f\ge3$. Darunter ist der größte Rasterfehler laut FG-02 3.9 bis 0,2012 Δf (bei $B/\Delta f=0{,}64$). Für Spitzen mit `aufloesungsbegrenzt` ist σ also bis zum Vierfachen zu klein, und `signifikant` erscheint zu oft. Die gemessene Breite eignet sich nicht zum Nachschlagen, weil sie dort selbst bis 178 % zu groß ist. Vorschlag: bei diesem Kennzeichen oder unbestimmter Breite $c=0{,}5$, derselbe Wert wie die Toleranz in FG-02 Abschnitt 8. Bei gleichem Δf liegt die Grenze dann bei $1{,}41\,\Delta f$, noch unter $\Delta f_\mathrm{tol}=2\Delta f$.

c ist eine Fehlergrenze aus Rechnungen ohne Rauschen, Leckage und Nachbarmoden, keine Standardabweichung.

## 7 Entscheidungstabelle „Annahme und Status je Datei“

Ein Status beginnt nur mit „bestätigt“, wenn er an **dieser** Datei belegt ist (KONVENTIONEN, fail-closed).

| Nr. | Parameter | Quelle je Datei | Status, wenn vorhanden bzw. Prüfung bestanden | sonst |
|---|---|---|---|---|
| M1 | `konjugieren` | Formatregel; P-07 je Datei | „bestätigt (P-07 dieser Datei)“ | „Annahme (nur an Beispieldatei bestätigt)“ |
| M2 | Achse, $k_0$ | Stream `Fft`; Gegenprobe `BandInfo` und P-06 | „bestätigt (Achsdaten der Datei)“ | Widerspruch: `fehler`, nicht nur Konsole; `BandInfo` nicht prüfbar: „Annahme“ |
| M4 | 0-to-peak | Formatregel | nur Beispieldatei „bestätigt am 2026-11-02“ | „Annahme (nur an Beispieldatei bestätigt)“ |
| M5 | Mittelungsart, $n_\mathrm{set}$ | Stream `Average` | „aus Datei gelesen (plausibel)“; mit passendem Messprotokoll „bestätigt (Messprotokoll)“ | „offen (nicht lesbar)“, ε NaN |
| M5 | $n_{d,p}$ | `feld_3c`, 3.3 (Zuordnung nicht durch Herstellerquelle belegt) | „aus Datei gelesen (plausibel)“ bis zur Gegenprobe an Label 288 | $n_\mathrm{set}$ bzw. NaN |
| M5 | $W_c$ | 5.2 | „bestätigt (Messprotokoll)“ bzw. Beispieldatei | „Annahme (Fenster nicht aus der Datei lesbar)“, Wert als „≤“ |
| M6 | Deutung `feld_04` | Bitmaske, `MeasPoints` Version 7 | nur Codes 1 und 3: „bestätigt am 2026-11-02 (Codes 1 und 3)“ | andere dokumentierte Codes: „Annahme (Code laut Doku, in Datei nicht bestätigt)“; offene Bits: „offen“ |
| M6 | Gültigkeit je Punkt | gerechnet nach 4.2 | Ergebnis der Datei, kein Annahmenstatus | – |
| M8 | Vorzeichen $s_c$ | je **Aufbau**, nicht je Datei; P-08 am Antriebspunkt | unverändert offen | „Annahme“ |
| M10 | Bandregel | eigene Rechenregel, dateiunabhängig | „bestätigt am 2026-11-02“ | – |
| M11 | Toleranzen | dateiunabhängig | unverändert | „Annahme“ |
| M12–M15 | FG-03 Abschnitt 11 | unverändert; M12 und M13 je Aufbau | – | „Annahme“ |

Für M1 und M4 sinkt der Status damit bei neuen Dateien, obwohl kein Anlass zu Zweifel besteht. Alternative in F3.

Im Vergleich mehrerer Messungen hat **jede** Messung ihren eigenen Satz. Der Export nennt $n_\mathrm{set}$, Mittelungsart, $n_{d,p}$ (min/max oder Liste), Fenster mit Quelle und die Codes mit Anzahl. Neue Felder erhöhen die `format_version`.

## 8 Nötige Nachträge nach Freigabe

| Stelle | Nachtrag |
|---|---|
| FG-02 3.4 | $n_d$ je Punkt nach 3.3; „bis zu 8 %“ = $\sqrt{n_d/(n_d-1)}$ bei gaußischer Referenz; gelesener Beleg TM 3-5/6-5 statt [H] |
| FG-02 3.8 | `rms_psv` nur bei Rechteck „wie PSV“; unbekanntes Fenster: obere Grenze |
| FG-02 4 | P-10 nach 4.2; neu P-12, P-13 |
| FG-02 11, 12 | M5: $n_d$ bei SE an der Beispieldatei geklärt; M5/M6 Status je Datei |
| FG-03 4.2 | $\sigma_A=c\,\Delta f_A$, $\sigma_B=c\,\Delta f_B$; ggf. c = 0,5 (F4) |

## 9 Referenzfälle

Toleranz: rtol 1e-9 für geschlossene Formeln (nur Rundung), sonst halbe Einheit der letzten angegebenen Stelle (KONVENTIONEN). NaN, Texte und Wahrheitswerte exakt.

| ID | Eingang | Soll | Toleranz |
|---|---|---|---|
| RF-A1 | γ² = 0,9; $n_d$ = 3 / 7 / 10 | ε = 0,1360827635 / 0,0890870806 / 0,0745355992 (σ_φ gleich, rad); $\varepsilon_{\gamma^2}$ = 0,0860662966 / 0,0563436170 / 0,0471404521; w = 54 / 126 / 180 | rtol 1e-9 |
| RF-A2 | Beispieldatei, Vib Z/Ref1, Punktindex 0 (Label 132), Linie bei 167,5 Hz, γ² = 0,9972385527 | $n_d$ = 3: ε = 0,02148292; 7: 0,01406387; 10: 0,01176668. Laut Datei gilt 7 | ±5e-9 |
| RF-A3 | dieselbe Datei, Punktindex 72 (Label 288), 247,5 Hz, γ² = 0,9923451506, `feld_3c` = 25 | mit $m_p$: ε = 0,01242087; mit $n_\mathrm{set}$ = 7: 0,02347323 (Verhältnis $\sqrt{25/7}$ = 1,889822) | ±5e-9 |
| RF-A4 | Art aus, Zeit, Peak Hold; Feld „Anzahl“ = 10; γ² roh = 1 | $n_d$ = 1; γ², ε, σ_φ, w NaN; „FRF“; P-12 ok; Punkte nicht als „unsicher“ markiert. Mit γ² roh = 0,8: P-12 `fehler`, $n_d$ unbekannt | exakt |
| RF-A5 | Gewichte ∝ 1/σ_b² aus 7 Blöcken σ_b² = 1 und 8 Blöcken σ_b² = 4; (a) Rauschen der Linie ebenso, (b) Rauschen der Linie überall gleich | $n_\mathrm{eff}$ = 15 / 10,8 (nur Beleg zu 3.3, kein Softwaretest nötig) | rtol 1e-12 |
| RF-A6 | $n_\mathrm{set}$ = 7, Art komplex, $m_p$ = (7, 25, 35, 36, 5, 1, 0, −1) | $n_{d,p}$ = (7, 25, 35, 7 + Warnung, 5 + Meldung, 1 → NaN, NaN, NaN). Betrag: identisch | exakt |
| RF-A7 | `Average` nicht lesbar, γ² = 0,9 | ε, σ_φ, w NaN; γ² = 0,9 bleibt; „H1“; Hinweis | exakt |
| RF-S1 | Status 0, 1, 2, 3, 4, 5, 7, 8, 9, 11, 16, 17, 64, 128, 129, 256, 512, 513, 1024, 2049, 16385, 33 | gültig nur 1, 2, 3, 2049; als offen gemeldet 33, 512, 513, 1024, 2049, 16385 | exakt |
| RF-S2 | Beispieldatei | 18 × Code 1, 117 × Code 3; 135 von 135 gültig; P-10 ok | exakt |
| RF-S3 | drei Punkte, \|H1\| an einer Linie 1, 2, 9; Status 3, 1, 4 | Betragsmittel 1,5 über 2 Punkte (nicht 4,0); P-10 hinweis „1 × Overrange“ | rtol 1e-12 |
| RF-S4 | alle Punkte Status 0 | P-10 `fehler`, Punktmittel NaN, kein Abbruch | exakt |
| RF-W1 | Sinus A = 1, 100 Hz, N = 4000, $f_s$ = 2500 Hz, Band 90–110 Hz, Hanning (periodisch) | $W$ = 1,5: 0,7071067812; $W$ = 1: 0,8660254038 | rtol 1e-9 |
| RF-W2 | wie W1, Flat Top (Koeffizienten der Tabelle), Rechteck | Flat Top mit $W$ = 3,770164: 0,7071067812, mit 1: 1,3729828841. Rechteck: 0,7071067812 | rtol 1e-9 mit gerechnetem $W$ |
| RF-W3 | Datei ohne bekannte Quelle | $W$ = 1, Status **nicht** „bestätigt …“, `rms` als obere Grenze. Beispieldatei: „bestätigt am 2026-11-02“ | exakt |
| RF-W4 | Protokoll mit passender SHA-256 und Code 7 bzw. mit falscher SHA-256 | $W$ = 1,5, bestätigt / Protokoll ignoriert, unbekannt | exakt |
| RF-W5 | $W_\mathrm{dat}$ der Beispieldatei, 5 Kanäle × 135 Punkte | 1 | atol 1e-6 (float32) |
| RF-V8 | $\Delta f_A$ = 0,625 Hz, $\Delta f_B$ = 1,25 Hz, beide ohne B-1, c = 0,0508 | $\sigma_A$ = 0,03175 Hz, $\sigma_B$ = 0,0635 Hz, σ = 0,0709951583 Hz, Grenze 0,1419903166 Hz | rtol 1e-9 |
| RF-V9 | wie V8, $f^A$ = 100,00 Hz; $f^B$ = 100,12 bzw. 100,15 Hz, jeweils auch A und B vertauscht | 0,12 Hz: nicht signifikant; 0,15 Hz: signifikant, **in beiden Reihenfolgen**. (Bisher: Grenze 0,0898 Hz für A→B, 0,1796 Hz für B→A) | exakt |
| RF-V10 | $\sigma_A$ = 0,02 Hz aus B-1, B ohne B-1 mit $\Delta f_B$ = 1,25 Hz | σ = 0,0665751455 Hz | rtol 1e-9 |
| RF-V11 (nur bei F4 = ja) | wie V8, beide `aufloesungsbegrenzt` | σ = 0,6987712430 Hz | rtol 1e-9 |

## 10 Entscheidungen des Nutzers und offene Punkte

| Nr. | Frage | Empfehlung | Auswirkung |
|---|---|---|---|
| F1 | $n_d$ je Punkt aus `feld_3c` oder überall die eingestellte Anzahl? | **je Punkt**, Status „plausibel“, bis Label 288 per File Access gelesen ist (Soll 25) | bei der Beispieldatei 33 von 135 Punkten; ε dort bis Faktor 1,89 kleiner. Mit $n_\mathrm{set}$ wäre ε dort vorsichtig zu groß |
| F2 | Unbekanntes Fenster: Wert als obere Grenze, oder `rms` sperren, bis das Fenster angegeben ist? | **obere Grenze mit „≤“** | Anzeige und Export der Bandwerte |
| F3 | M1 und M4 bei neuen Dateien: „Annahme“ oder „bestätigt (PSV 10.4, gleiches Dateilayout)“? | **fail-closed** wie Abschnitt 7 | mehr Hinweise in P-11; Zahlen gleich |
| F4 | c = 0,5 statt 0,0508 bei `aufloesungsbegrenzt`? | **ja** | weniger Meldungen `signifikant` bei schmalen Spitzen ohne B-1 |
| F5 | „Verdeckt“ und „Interpolieren“ ausschließen? | **ja**, mit Meldung | nur Dateien mit diesen Codes |

**Am Messrechner zu klären (lesend, nicht blockierend):** (1) `MeasPoint.AverageCount` für Label 288 (Soll 25), 162 (22) und 310 (19) in der Beispieldatei; (2) Prüfdatei A mit Hanning: $W_\mathrm{dat}$ und Fensterfeld; (3) Prüfdatei B mit Betrag 10: Stream `Average`, CPH; (4) eine Datei mit absichtlich ungültig gesetztem und mit gesperrtem Punkt (Kopie, in PSV geändert): Codes in `feld_04` und Wirkung auf das gemittelte Spektrum; (5) eine Datei mit mindestens einem Overrange-Punkt, falls vorhanden (der Status entsteht beim Messen): Code in `feld_04` (erwartet: Bit mit Wert 4 gesetzt) und Vergleich des von PSV gemittelten Spektrums mit dem eigenen Betragsmittel **mit** und **ohne** diesen Punkt. Das prüft den Schluss „Overrange-Punkte fehlen im PSV-Mittel“ (4.1); „Interpolate Points“ dabei ausschalten.

**Nicht belegt:** dass PSV Overrange-Punkte aus dem Mittel über alle Punkte weglässt (4.1); dass die Blockzahl je Punkt in der `.svd` steht und `feld_3c` sie enthält (3.3); Fachquelle für $W_c$ als äquivalente Rauschbandbreite (5.1); ob das Feld „Anzahl“ bei „aus“ erhalten bleibt (unerheblich, da $n_d=1$); SE-Zustand und SE-Stufe in der Datei; Lehrbuchbeleg für 3.1 (`bendat2010random` nur Metadaten; hier hergeleitet und nachgerechnet); Verhalten von PSV 10.4 (Handbücher: Stand 9.1 bzw. 10.1).

## 11 Quellen

Gelesen am 2026-12-24; Fundstellen zu TM, SM, PM und S06 am 2026-12-28 im Paket LIT-FG08 geprüft (Literaturnotizen `in_progress/literatur/<bibkey>.md`). Alle Polytec-Unterlagen sind Herstellerangaben, keine begutachteten Fachquellen.

| Kürzel | Quelle | Stellen |
|---|---|---|
| TM | Polytec Theory Manual, `polytec2015theory` | S. 3-4 bis 3-8 (Gl. 3.14 bis 3.17 als Bild), 5-7 (Tab. 5.1), 6-1 bis 6-7, 13-7. Stand Software 9.1. Belegt nicht: Definition von $W_\mathrm{RBW}$, Gewicht 1/Rauschpegel² |
| SM | Software Manual PSV Acquisition 10.1, `polytec2022psvsoftware` | S. 7-3 bis 7-6, 7-25, 8-4 bis 8-6. Belegt nicht: Blockzahl in der `.svd` |
| PM | Software Manual PSV Presentation 10.1, `polytec2022psvpresentationen` | S. 3-24, 3-37 (nur Zusammenführen), 4-2, 4-3, 4-6, 4-7, 4-10 (Interpolationsstatus). Belegt nicht: Overrange im Mittel über alle Punkte |
| BEM / PFA | Basic Engine Manual `polytecbem`, File Access Reference `polytecpfa` | `PTCScanStatus`, `PTCAverageType`, `PTCWindowFunction`, `AverageAcqPropertiesContainer`, `MeasPoint`, `DataPoint` (Textauszug im Repository) |
| S06 | Schulungsunterlage 06 „Optimale Messeinstellungen“, 05.04.2023, `polytec2023messeinstellungen` | Folie 15 (Gewichtung 1/Rauschpegel² bei aktivem SE) |
| S11 | Schulungsunterlage 11 „PSV Auswertung“, `polytec2023psvauswertung` | Folie 31 |
| – | `harris1978windows`, `brandt2011noise` (äquivalente Rauschbandbreite) | **nicht gelesen**, nur Metadaten; Volltext ausstehend (Leseliste, Priorität A). Hier nicht als Beleg verwendet |
| [G] | `in_progress/versuche/erkundung/erkundung_BEOWOLF_2026-11-02_161125` und `…_2026-11-23_154125` (`bericht.json`); `ergebnisse_7b.md`; Messprotokolle 2026-11-23 | – |

## Anhang: Prüfskript

`fg08_pruefung.py`, gerechnet am 2026-12-24 (NumPy, fester Seed). Ergebnisse stehen in den Tabellen oben.

```python
"""FG-08: Nachrechnung der Sollwerte. Aufruf aus software/:
PYTHONDONTWRITEBYTECODE=1 uv run python <pfad>/fg08_pruefung.py"""
import json, math, sys
import numpy as np
sys.path.insert(0, "src")
from ldv_automation.auswertung.svd_lesen import lese_svd
rng = np.random.default_rng(20261224)
def cn(s): return (rng.standard_normal(s)+1j*rng.standard_normal(s))/math.sqrt(2)
eps = lambda g, n: math.sqrt(1-g)/math.sqrt(g*2*n)
epg = lambda g, n: math.sqrt(2)*(1-g)/math.sqrt(g*n)
gew = lambda g, n: 2*n*g/(1-g)

print("A Formeln: eps, eps_g2, w")
for g in (.9, .99):
    for n in (3, 7, 10): print(f"  g2={g} n={n}: {eps(g,n):.10f} {epg(g,n):.10f} {gew(g,n):.6f}")
print("B MC std|H1|/eps: |R| gaussisch (Soll sqrt(n/(n-1))) und konstant (Soll 1); Phase konstant")
M = 200000
for g in (.9, .99):
    for n in (3, 7, 10, 25):
        o = []
        for konst in (False, True):
            R = np.exp(2j*np.pi*rng.random((M, n))) if konst else cn((M, n))
            H = ((R+cn((M, n))*math.sqrt(1/g-1))*R.conj()).sum(1)/(abs(R)**2).sum(1)
            o += [abs(H).std()/eps(g, n)]
        print(f"  g2={g} n={n}: {o[0]:.3f} ({math.sqrt(n/(n-1)):.3f})  {o[1]:.3f}  Phase {np.angle(H).std()/eps(g,n):.3f}")
print("C gamma^2 ohne jeden Zusammenhang R,V bei: n=1 / Zeitmittel / Peak Hold (je 10 Bloecke)")
R, V = cn((100000, 10)), cn((100000, 10)); z = np.arange(100000); j = abs(R).argmax(1)
g2 = lambda v, r: abs(v*r.conj())**2/(abs(v)**2*abs(r)**2)
for a, b in ((V[:, 0], R[:, 0]), (V.mean(1), R.mean(1)), (V[z, j], R[z, j])): print("  max|g2-1|", abs(g2(a, b)-1).max())
print("D gewichtete Mittelung: n_eff analytisch / MC")
s2 = np.array([1.]*7+[4.]*8)*.01
for nm, w, s in (("w=1/s^2 passt", 1/s2, s2), ("w wie oben, Rauschen dieser Linie gleich", 1/s2, np.full(15, .01)), ("w=1", np.ones(15), s2)):
    w = w/w.sum(); R = np.exp(2j*np.pi*rng.random((M, 15))); H = (w*(R+cn((M, 15))*np.sqrt(s))*R.conj()).sum(1)
    print(f"  {nm}: {(w@s)/((w**2)@s):.4f} / {(w@s)/(2*abs(H).std()**2):.3f}")
print("E W_RBW")
N = 4000; k = np.arange(N)
cw = lambda *a: sum((-1)**i*c*np.cos(2*np.pi*i*k/N) for i, c in enumerate(a))
W = lambda w: N*np.sum(w**2)/np.sum(w)**2
x = k/N; tk = np.ones(N); m1 = x < .1; m2 = x > .9
tk[m1] = .5*(1-np.cos(np.pi*x[m1]/.1)); tk[m2] = .5*(1-np.cos(np.pi*(1-x[m2])/.1))
F = {"Rechteck": np.ones(N), "Hanning": cw(.5, .5), "Hamming": cw(.54, .46), "Blackman-Harris 4T": cw(.35875, .48829, .14128, .01168),
     "Bartlett": 1-abs(2*x-1), "Flat Top 5T": cw(1, 1.93, 1.29, .388, .028), "Tapered Hanning 2x10 %": tk}
for nm, w in F.items(): print(f"  {nm}: W={W(w):.6f} rms(W=1)/rms={math.sqrt(W(w)):.5f}")
for q in (1., 5.): print(f"  Exponential T/tau={q}: {W(np.exp(-(k+.5)/N*q)):.6f}; (q/2)coth(q/2)={(q/2)/math.tanh(q/2):.6f}")
print("F Sinus A=1, 100 Hz, Band 90-110 Hz")
f = np.arange(1, 1601)*.625; b = (f >= 90) & (f <= 110); sig = np.cos(2*np.pi*100*k/2500+.3)
for nm in ("Rechteck", "Hanning", "Flat Top 5T"):
    w = F[nm]; s = np.sum(abs((2/w.sum()*np.fft.rfft(w*sig))[1:1601][b])**2)/2
    print(f"  {nm}: W=1 {math.sqrt(s):.10f}; W richtig {math.sqrt(s/W(w)):.10f}")
print("G sigma ohne B-1, c=0.0508 (und 0.5)")
c = .0508; s = math.hypot(c*.625, c*1.25)
print(f"  sA {c*.625} sB {c*1.25} sigma {s:.10f} Grenze {2*s:.10f}; alt A->B {2*math.sqrt(2)*c*.625:.10f} alt B->A {2*math.sqrt(2)*c*1.25:.10f}")
print(f"  gemischt sA=0.02 (B-1), sB={c*1.25}: {math.hypot(.02, c*1.25):.10f}; c=0.5: {math.hypot(.5*.625, .5*1.25):.10f}")

print("H Beispieldatei"); m = lese_svd("../Input/20261012_ref_Mitte.svd")
S = {q.formel: q.werte for q in (m.signale.values() if isinstance(m.signale, dict) else m.signale)}
K = {"X": "S[3DX[T[0]]]", "Y": "S[3DY[T[1]]]", "Z": "S[3DZ[T[2]]]", "R1": "S[T[3]]", "R2": "S[T[4]]"}
ap = {q: S[f"AVG[AP[{v}]]"] for q, v in K.items()}; cp = {q: S[f"AVG[CP[{K[q]},{K['R1']}]]"] for q in "XYZ"}
n3 = m.punkte.statusfelder["feld_3c"]; st = m.punkte.statusfelder["feld_04"]
print("  Mittelung", m.mittelung, "Status", dict(zip(*map(np.ndarray.tolist, np.unique(st, return_counts=True)))), "feld_3c", dict(zip(*map(np.ndarray.tolist, np.unique(n3, return_counts=True)))))
H = cp["Z"]/ap["R1"]; G = abs(cp["Z"])**2/(ap["Z"]*ap["R1"])
for p in (0, 72):
    l = int(abs(H[p]).argmax()); g = G[p, l]
    print(f"  Punkt {p} Label {m.punkte.label[p]} f={f[l]} Hz g2={g:.10f} feld_3c={n3[p]}:", *(f"n={n}: {eps(g,n):.8f}/{gew(g,n):.3f}" for n in (3, 7, 10, 25)))
for q, key in zip(("X", "Y", "Z", "R1", "R2"), ("S9", "S10", "S11", "S12", "S13")):
    r = ap[q].sum(1)/2/m.baender[key].werte; print(f"  W_dat {q}: {r.min():.9f} ... {r.max():.9f}")
b = json.load(open("../in_progress/versuche/erkundung/erkundung_BEOWOLF_2026-11-02_161125/bericht.json"))
for q in b["pruefpunkte"]:
    w = q.get("werte")
    for s in (w.get("stichprobe", []) if isinstance(w, dict) else []):
        if "Sigma" in s:
            i = s["Index"]-1; print("  COM/Datei Label", s["Label"], "Status", s["ScanStatus"], st[i], "Mittelungen", s["AverageCount"], n3[i], "Sigma bitgleich", bool(np.float32(s["Sigma"]) == np.float32(m.punkte.statusfelder["feld_08"][i])))
print("I Zahl gemittelter Bloecke aus der Linienstreuung (dritte Differenz von H1)")
def stat(C, A, AR, lo, hi):
    g = abs(C)**2/(A*AR); h = C/AR; v = (1-g)*A/AR
    r = h[:, 1:-3]-3*h[:, 2:-2]+3*h[:, 3:-1]-h[:, 4:]; vs = v[:, 1:-3]+9*v[:, 2:-2]+9*v[:, 3:-1]+v[:, 4:]
    q = abs(r)**2/vs; q[~((g[:, 2:-2] > lo) & (g[:, 2:-2] < hi))] = np.nan; return q
gr = {"7": n3 == 7, "8-10": (n3 > 7) & (n3 < 11), "11-15": (n3 > 10) & (n3 < 16), "16-25": n3 > 15}
for lo, hi in ((.02, .3), (.1, .3)):
    Q = np.hstack([stat(cp[q], ap[q], ap["R1"], lo, hi) for q in "XYZ"]); e = lambda i: math.log(2)/np.nanmedian(Q[i])
    for nm, mk in gr.items():
        i = np.flatnonzero(mk); bs = [e(rng.choice(i, i.size)) for _ in range(400)]
        print(f"  Datei {lo}-{hi} feld_3c {nm} (P={i.size}, Mittel {n3[i].mean():.1f}): {e(i):.1f} [{np.quantile(bs,.025):.1f}; {np.quantile(bs,.975):.1f}]")
    for n in (7, 9, 12, 19):
        o = []
        for g in (0., .05, .1, .2):
            C = np.zeros((80, 1600), complex); A = np.zeros((80, 1600))
            for _ in range(n):
                R = np.exp(2j*np.pi*rng.random(C.shape)); X = math.sqrt(g/(1-g))*R+cn(C.shape); C += X*R.conj()/n; A += abs(X)**2/n
            o.append(round(math.log(2)/np.nanmedian(stat(C, A, np.ones_like(A), lo, hi)), 1))
        print(f"  Kontrolle {lo}-{hi} n={n}, wahres g2 0/.05/.1/.2:", o)
```

## Änderungsprotokoll

| Datum | Änderung | Freigabe |
|---|---|---|
| 2026-12-24 | Erstfassung (Paket FG-ANN) | freigegeben 2026-12-24 (Nutzer) |
| 2026-12-25 | Nachtrag 3.2: γ² = NaN nur bei n_d = 1 „nicht prüfbar“; bei n_d ≠ 1 steht der Punkt (Nutzerentscheid) | Nutzerentscheid 2026-12-25 |
| 2026-12-28 | Quellenkorrektur nach den Prüfvermerken LIT-FG08 (Paket FG-08-QUELLEN). 5.1, 5.3: $W_c$-Definition als eigene Herleitung [A], TM nur für Gl. 3.14, 3.15, 3.17 und Tab. 5.1. 1, 4.1, 4.2: PM 3-37 nur als Kriterium beim Zusammenführen, PM 4-10 ergänzt, Ausschlussregel als eigene Regel [A], Overrange im PSV-Mittel nicht belegt. 1, 2, 3.3, 7: Wirkung und Obergrenze von SE belegt, `feld_3c` „plausibel“, Gewichtung aus S06 Folie 15. 10, 11 nachgeführt. Regeln, Zahlen und Referenzfälle unverändert | freigegeben 2026-12-28 (Nutzer) |
| 2026-12-28 | Overrange-Ausschluss (Code 4) bleibt als eigene Regel [A]; 10: Prüfpunkt (5) Overrange im PSV-Mittel ergänzt; 4.1: Wortlaut PM 4-10 ergänzt | Nutzerentscheid 2026-12-28 |
