<!-- Fachgrundlage FG-07: R-056 (Spektren und H1 aus Zeitdaten) und R-057 (Masse aus der Massenlinie). Paket B3d-FG, strukturdynamik-experte, Stand 2026-12-16. -->

> **Status: FREIGEGEBEN vom Nutzer am 2026-12-16** (F2/F5 wie vorgeschlagen: nur berichten, Massenband Pflichtangabe, Flachheit/Phase nur ausgeben; F3: gewogene Masse als eine Zahl m_w in kg; F1 Zeitdaten-.svd: Nutzer weiß es nicht, daher nur Rechenkern, Leser erst nach Datei und Recherche R2). Sollwerte sind im Scratchpad nachgerechnet (Anhang). Nichts ist am Gerät geprüft.
> Kennzeichnung: **[D]** aus Repo-Dokumenten/Daten belegt, **[A]** eigene Herleitung, **[N]** numerisch nachgerechnet, **[ANN]** Annahme, **[F]** offene Frage an den Nutzer, **[R]** Rechercheauftrag, **[L-m]** Literatur nur als Metadaten (kein Beleg).

# FG-07 – Eigene Spektren/H1 aus Zeitdaten (R-056) und Masse aus der Massenlinie (R-057)

## 1 Zweck und Umfang

| Anforderung | Wortlaut (Lastenheft) | Abschnitt |
|---|---|---|
| R-056 (Kann) | Gespeicherte Zeitdaten werden gelesen; Spektren und H1 werden unabhängig von PSV berechnet. Akzeptanz: Spektren bzw. H1 stimmen mit PSV überein. | 3 |
| R-057 (Kann) | Plausibilitätsprüfung: Masse aus der Massenlinie geschätzt und gegen die gewogene Masse gestellt; beide gemeinsam mit der Abweichung ausgegeben. | 4 |

**O8 ist geschlossen** (Lastenheft O8, Laborbuch 2026-12-03_entscheidungen-anforderungen: „Toleranzen O7/O8 nicht relevant (keine Abweichung beobachtet)“) [D]. Es gibt also **keine** vom Nutzer festgelegte Abweichungsgrenze gegen PSV oder gegen die Waage. Diese Fachgrundlage gibt deshalb **Abweichungen aus, ohne Bestanden/Nicht bestanden**; die Toleranzen in Abschnitt 5 gelten nur für Tests gegen analytische Sollwerte. Hinweis: „keine Abweichung beobachtet“ kann sich nicht auf R-057 beziehen, weil im Repo noch kein Wiegeergebnis vorliegt (Protokoll E1 leer) [D, F4].

**Nicht enthalten:** Leser für Zeitdaten aus `.svd` (Format unbelegt, Abschnitt 3.6), Impulsantwort/Zeitbereichsidentifikation, Burst-/Hammerfenster, Welch mit Überlappung ≠ 0, Mehrfachreferenz.

## 2 Konventionen (unverändert aus FG-02, KONVENTIONEN)

- Zeitabhängigkeit $e^{+i\omega t}$; einseitige, auf den Spitzenwert skalierte Spektren; $\mathrm{CP}_{ab}=\langle\hat A\hat B^*\rangle$ (a = Antwort, b = Referenz); Definitionen von AP, CP, H1, H2, γ² nach FG-02 2.1–2.2 und 3.3. Einheiten SI, Winkel rad, Frequenz Hz.
- Frequenzachse $f_k = k\,\Delta f$, $\Delta f = f_s/N = 1/T$, Linien $k=1\dots K$, DC nicht enthalten (FG-02 2.3; Beispieldatei $N=4000$, $f_s=2500$ Hz, $\Delta f=0{,}625$ Hz, $K=1600$) [D].
- **FRF-Definition R-057:** Akzeleranz $H_{aF}(f)=\hat a/\hat F$ in $(\mathrm{m/s^2})/\mathrm{N}$ = H1 des Paares Ref2/Ref1 (Ref2 = Beschleunigung, Ref1 = Kraft am Impedanzkopf, FG-02 3.3 und M8) [D].

## 3 R-056: Spektren und H1 aus Zeitdaten

### 3.1 Eingaben und Block-Spektrum
Zeitdaten je Kanal: $n_d$ Blöcke $x^{(b)}_n$, $n=0\dots N-1$, reell, **bereits in physikalischen Einheiten** (Kalibrierfaktor angewendet, [ANN Z2]), Abtastfrequenz $f_s$, Fenster $w_n$. Block-Spektrum (identisch zu FG-02 2.1):
$$\hat X^{(b)}_k=\frac{2}{\sum_n w_n}\sum_{n=0}^{N-1} w_n\,x^{(b)}_n\,e^{-i2\pi kn/N},\qquad k=1\dots K\ (K<N/2).$$
Ein Sinus $A\cos(2\pi k_0n/N+\varphi)$ auf Linie $k_0$ ergibt $\hat X_{k_0}=A\,e^{i\varphi}$ für Rechteck und (periodisches) Hann-Fenster [N]. Phase positiv = Antwort eilt voraus (KONVENTIONEN).

### 3.2 Gemittelte Größen (Überlappung 0, gleiche Gewichte)
$$\mathrm{AP}_a=\frac1{n_d}\sum_b|\hat A^{(b)}|^2,\quad \mathrm{CP}_{ab}=\frac1{n_d}\sum_b \hat A^{(b)}\hat B^{(b)*},\quad H_1=\frac{\mathrm{CP}_{ab}}{\mathrm{AP}_b},\ H_2=\frac{\mathrm{AP}_a}{\mathrm{CP}_{ab}^*},\ \gamma^2=\frac{|\mathrm{CP}_{ab}|^2}{\mathrm{AP}_a\mathrm{AP}_b}.$$
Folgerungen [A, N]: $|H_1|/|H_2|=\gamma^2$ exakt (Identität, auch endliches $n_d$); $H_1$ ist unbeeinflusst von Rauschen am Ausgang, $H_2$ von Rauschen am Eingang (FG-02 3.3); Verzögerung $y(t)=x(t-\tau)$ gibt $\arg H_1=-\omega\tau$.
Zufallsfehler: FG-02 3.4 gilt unverändert (nur für unabhängige Blöcke, also Überlappung 0, [L-m]).

### 3.3 Vergleich mit PSV (Ausgabe, keine Schwelle)
Für jede Größe $G\in\{\mathrm{AP},\ |\mathrm{CP}|,\ H_1,\ \gamma^2,\dots\}$ gibt die Funktion aus: maximale relative Abweichung $\max_k|G^\mathrm{eig}_k-G^\mathrm{PSV}_k|/\max(|G^\mathrm{PSV}_k|,\,10^{-6}\max_k|G^\mathrm{PSV}_k|)$ (Nenner nach FG-02 §8-Prinzip) und deren Linie, Median, sowie die Einstellungen beider Seiten (Fenster, Mittelung, $n_d$, Signal Enhancement). **Kein Bestehen/Nichtbestehen (O8 geschlossen).** Falls der Nutzer eine Schwelle wünscht: Vorschlag rtol $=10^{-5}$ aus FG-02 §8, aber **nur gültig**, wenn Fenster, Blockzahl, Überlappung und Mittelungsart identisch sind und die PSV-Seite nicht durch Signal Enhancement gewichtet ist [F2].

### 3.4 Was einen exakten Vergleich verhindern kann [ANN/offen]
- `SaveTimeDataForScan` setzt Signal Enhancement auf „Fast“ (I5 4.4 / SWA 7-24/7-25 und 8-15, am PDF geprüft 2026-12-16; SWA 7-34 betrifft Zeit-Einstellungen) [D]. SE mittelt **gewichtet** und mit variabler Blockzahl (Beispieldatei $n_d$ = 7 bis 25, FG-V1). Die gleichgewichtete eigene Mittelung weicht dann systematisch ab. Ob die gespeicherten Blöcke alle SE-Blöcke enthalten, ist **unbelegt**.
- Ob PSV die Zeitdaten vor der FFT filtert/dezimiert, Kanalverzögerung (`SignalDelay`) kompensiert oder Mittelwert abzieht, ist **unbelegt** [R].
- Referenzscan **mit gleicher Einstellung** nötig (Prüfzettel D1: Mini-Scan 3×3 mit Zeitdaten; Ergebnis liegt im Repo nicht vor) [D].

### 3.5 Randfälle
$n_d=1$: $\gamma^2\equiv1$ ohne Aussage → NaN (FG-02 3.3). $\mathrm{AP}_b=0$: $H_1$ = NaN (und $\gamma^2$ = NaN); $\mathrm{CP}=0$ bei $\mathrm{AP}_b>0$: $H_1=0$, $H_2$ = NaN (keine Division durch 0; so verhält sich der Code, getestet in `test_aw_zeitdaten_massenlinie.py`). Blöcke unterschiedlicher Länge, nicht endliche Werte, $K\ge N/2$: Fehler. $f_s$/$N$ passen nicht zur Dateiachse (P-06): Fehler. Nyquist-Linie und DC werden nicht ausgegeben. Überlappung ≠ 0 nicht Teil dieser Fachgrundlage (Blöcke korreliert, ε-Formeln ungültig).

### 3.6 Datenlage
Die Beispieldatei enthält **keine** Zeitdaten [D, FA-B10 AN2]. Ein Leser ist erst entwerfbar, wenn eine `.svd` mit Zeitdaten vorliegt und Format (Block-/Kanalordnung, Skalierung) belegt ist. Der Rechenkern 3.1–3.3 ist davon unabhängig und mit Abschnitt 5 testbar.

## 4 R-057: Masse aus der Massenlinie

### 4.1 Physik [A]
Starrer Körper der Masse $m$ am Antriebspunkt: $\hat F=m\hat a$, also $H_{aF}=1/m$: **reell, positiv, frequenzunabhängig** („Massenlinie“); in der Mobilität $Y=H_{aF}/(i\omega)=1/(i\omega m)$ mit $-90^\circ$. Gemessen wird die Masse, die der Kraftsensor beschleunigt: Platte + plattenseitiger Teil des Kopfes („mass cancellation“) + Schrauben, Folie, anteilige Kabel; Stinger und Shaker nicht [D, Ablaufplan E1; Datenblatt-Beleg [R]].

### 4.2 Schätzer
Gewählt wird ein Band $[f_u,f_o]$ und die Menge $\mathcal K$ der Linien mit $f_k\in[f_u,f_o]$ und $\gamma^2_k\ge\gamma^2_\mathrm{min}$ (0,9, FG-02 3.5):
$$\boxed{\hat m=\Big(\tfrac1L\sum_{k\in\mathcal K}|H_{1,k}|\Big)^{-1}\ [\mathrm{kg}],\qquad L=|\mathcal K|.}$$
Begründung [A, N]: Mittel des Betrags, dann Kehrwert. Das Mittel der Kehrwerte $1/|H|$ ist wegen Jensen verzerrt und von Ausreißern dominiert (Golden File: 6,04 kg gegen 5,46 kg, Zeilenwerte 3,4 bis 11,7 kg). Der Betrag macht $\hat m$ **unabhängig vom Vorzeichen** (M8, Polarität Ref1/Ref2).
Zusatzausgaben: (i) Phase $\arg H_1$ im Band: ≈ 0 ⇒ relative Polarität Ref1/Ref2 wie erwartet, ≈ π ⇒ invertiert (Hinweis zu M8/P-08, kein Eingriff in $\hat m$); (ii) Klammer $[\,1/\overline{|H_2|},\ 1/\overline{|H_1|}\,]$: $H_1$ ist bei Rauschen am Kraftsignal zu klein ($\hat m$ zu groß), $H_2$ zu groß; Verhältnis der beiden Schätzungen $=\overline{\gamma^2}$ (Identität); (iii) Streuung im Band $s=\max|H_1|/\min|H_1|-1$ (Flachheit) und $L$, $\overline{\gamma^2}$; (iv) Zufallsfehler $\varepsilon_m\approx\varepsilon_\mathrm{Linie}/\sqrt L$ nur für Rechteckfenster mit unabhängigen Linien, $\varepsilon_\mathrm{Linie}$ nach FG-02 3.4 (γ² = 0,99, $n_d$ = 7: 2,7 % je Linie, 0,9 % bei $L=9$) [N]; für Hann sind Nachbarlinien korreliert (FG-V1), dann nicht angeben. **Schwellen für Flachheit und Phase werden nicht vorgeschlagen** (kein Beleg), nur ausgegeben [F5].
Alternative über Mobilität $Y=\hat v/\hat F$ (Vib Z/Ref1): $\hat m=(\overline{\omega|Y|})^{-1}$; **nur Plausibilitätsprobe**, da Transferpunkt statt Treibpunkt (Rotation der Platte verfälscht $v_z$) [A, D].

### 4.3 Systematische Fehler (Gültigkeitsband) [A, N]
- **Aufhängung** (Federsteifigkeit gegen Erde, Eigenfrequenz $f_s$ des starren Körpers): $H_{aF}=\frac1m\frac{1}{1-(f_s/f)^2}$, also $\hat m(f)/m=|1-(f_s/f)^2|$ (Unterschätzung). Für Fehler ≤ ε: $f\ge f_s/\sqrt\varepsilon$ (5 %: $f\ge4{,}47\,f_s$; 1 %: $10\,f_s$).
- **Elastische Moden** (frei-frei, Treibpunktmasse $m_1$ lokal, Rest $m_2$, erste Elastikfrequenz $f_\mathrm{el}$): $\hat m(f)/m_\mathrm{ges}=\dfrac{|1-r|}{|1-r\,m_\mathrm{ges}/m_1|}\approx1+r\,\dfrac{m_2}{m_1}$, $r=(f/f_\mathrm{el})^2$ (Überschätzung; wirkt stärker bei kleiner Treibpunktmasse).
- Kombiniert (erste Ordnung): $\hat m/m\approx1-(f_s/f)^2+(f/f_\mathrm{el})^2\,m_2/m_1$.
- **Grenzen aus den Daten:** Antiresonanz von $|Y|$ bei ≈ 10 Hz (Faktor 10 Einbruch) ⇒ Massenlinie nur bis ca. 5 Hz [D, Ablaufplan E1]; $f_s$ des Aufbaus und untere Grenzfrequenz der IEPE-Kanäle (Kraft und Beschleunigung) sind **unbekannt** [R]. Das Band ist deshalb **immer Eingabe** und wird mit dem Ergebnis ausgegeben (analog R-055).
- **Datenlage:** Ref2/Ref1-Kreuzspektrum muss in der Datei als $\mathrm{CP}_{(Ref2,Ref1)}$ vorliegen (Datenvertrag erlaubt es, Test mit synthetischen Daten; in der Beispieldatei **nicht von mir geprüft**; C6: Name per File Access nicht lesbar) [D].
- **Golden File** (Vib Z/Ref1, Label 132, 1,25 bis 6,25 Hz, $L=9$): $\hat m=5{,}46$ kg, Phase −89° bis −100° (massenlinientypisch), Zeilenwerte 3,4 bis 11,7 kg [N]; entspricht der Erwartung 4,5 bis 6,7 kg [D]. Das ist nur Plausibilität, kein Sollwert.

### 4.4 Vergleich mit der gewogenen Masse
Eingabe: $m_\mathrm{w}$ in kg (Summe der plattenseitigen Teile mit Zuordnung, Waagen-Auflösung/Unsicherheit $u_w$ optional). Ausgabe gemeinsam: $\hat m$, $m_\mathrm{w}$, $\Delta m=\hat m-m_\mathrm{w}$ [kg], $\delta=\Delta m/m_\mathrm{w}$ [1], dazu Band, $L$, $\overline{\gamma^2}$, Phase, Klammer, Methode `H1-Massenlinie`. Kein Grenzwert (O8). Fehlt $m_\mathrm{w}$: nur $\hat m$ ausgeben, $\delta$ = „–“. Die Masse ist **je Prüfling Eingabe**, nicht im Code fest [D, Übersicht 2026-12-02].

## 5 Referenzfälle (werden zu Tests; berechnet in `fg07_pruefung.py`, Anhang)

Toleranzen: Werte mit angegebener Stellenzahl ±½ Einheit der letzten Stelle (KONVENTIONEN); sonst wie begründet. Alle Rechnungen float64.

| ID | Aufbau | Sollwert | Toleranz und Begründung |
|---|---|---|---|
| RF-Z1 | $N=4000$, $f_s=2500$ Hz, $x=2{,}5\cos(2\pi\cdot160\,n/N+0{,}7)$ (100 Hz = Linie 160), Rechteck | $\hat X_{160}=2{,}5\,e^{i0{,}7}=1{,}91211+1{,}61054i$; Nachbarlinien 0 | $|\Delta|\le10^{-12}$ (Beob. 8·10⁻¹⁵) |
| RF-Z1h | wie RF-Z1, Hann periodisch | $\hat X_{160}$ gleich; $\hat X_{159}=\hat X_{161}=-\tfrac A2e^{i\varphi}=-0{,}95605-0{,}80527i$; übrige 0 | $10^{-12}$ |
| RF-Z2 | Multisinus (Linien 1…1600, Zufallsamplitude/-phase, Seed 20261216), $n_d=5$ verschiedene Blöcke, $y=$ Antwort eines EMS ($m=5$ kg, $f_n=300$ Hz, $\zeta=0{,}004$) als Akzeleranz, Rechteck | $H_1=H_2=H_\mathrm{EMS}$ je Linie; $\gamma^2=1$; $|H(300\,\mathrm{Hz})|=1/(2\zeta m)=25$, $\arg=\pi/2$ | H: rtol $10^{-6}$ (Beob. 1,4·10⁻⁸; Rundung wächst mit Dynamik der 1600 Töne); $|\gamma^2-1|\le10^{-12}$ |
| RF-Z2v | $y_n=x_{n-3}$ (zirkular), 6 Gaußblöcke | $\arg H_1=-2\pi\cdot3k/N$ (z. B. −0,00471 rad bei $k=1$), $|H_1|=1$ | abs $10^{-12}$ (Beob. 1,5·10⁻¹⁵) |
| RF-Z3 | Parseval: Multisinus Linien 1…1599, Rechteck | $\overline{x^2}=\tfrac12\sum_k|\hat X_k|^2$ | rel $10^{-12}$ (Beob. 3·10⁻¹⁶) |
| RF-Z4 | $y=x_{n-3}+v$, $\sigma_v=\sigma_x$ (γ² = 0,5), $n_d=200$, $N=4000$, Seeds 1,2,3 | Mittel über 1600 Linien: $\mathrm{Re}\,(H_1/H)=1$, $\mathrm{Im}=0$; $\overline{\gamma^2}\approx0{,}5$ (Bias ≈ +0,001 nur Schätzung, nicht belegt); $|H_1|/|H_2|=\gamma^2$ je Linie | Re/Im: ±0,00625 (= 5 ε/√K, ε = 0,05 nach FG-02 3.4; Beob. ≤ 0,0025); $\overline{\gamma^2}$: ±0,01 (Beob. 0,4999 bis 0,5015); Identität rel $10^{-12}$ |
| RM1 | $H_{1}=\pm1/5{,}2$ flach, Band 1,25 bis 6,25 Hz ($L=9$, Linien 2…10) | $\hat m=5{,}2$ kg für beide Vorzeichen; Phase 0° bzw. 180° | $10^{-12}$ |
| RM2 | frei-frei 2 Massen, $m_1=0{,}7$, $m_2=4{,}5$ kg, $f_\mathrm{el}=120$ Hz, Antrieb an $m_1$: $A=\frac{k-m_2\omega^2}{k\,m_\mathrm{ges}-m_1m_2\omega^2}$ | $\hat m(f)/m_\mathrm{ges}$: 1,25 Hz 1,000698; 3,75 Hz 1,006324; 6,25 Hz 1,017797; 20 Hz 1,225; Bandschätzer 1,25 bis 6,25 Hz: 5,23905 kg (+0,751 %); Näherung 1+r·m₂/m₁ weicht bis 6,25 Hz um ≤ 0,04 % ab | exakt geschlossen: $10^{-9}$ (Matrixlösung stimmt auf 1,4·10⁻¹⁴); Band ±5·10⁻⁶ kg |
| RM3 | starre Masse, Aufhängung $f_s=1$ Hz | $\hat m/m=|1-(f_s/f)^2|$: 1,25 Hz 0,36; 2,5 Hz 0,84; 5 Hz 0,96; 6,25 Hz 0,9744; $f_\mathrm{min}/f_s=1/\sqrt\varepsilon$ (4,47; 7,07; 10) | $10^{-12}$ |
| RM4 | wie RM2 plus Aufhängung $f_s=1$ Hz an $m_1$ ($k_s=(2\pi f_s)^2m_\mathrm{ges}$), Matrixlösung | $\hat m/m_\mathrm{ges}$: Linie 1,25 Hz 0,36070; Band 1,25 bis 6,25 Hz 0,7737; Band 5 bis 7,5 Hz ($L=5$) 0,9908; Band 5 bis 10 Hz ($L=9$) 1,0062 | ±5·10⁻⁵ (Matrix-Lösung) |
| RM5 | Zufallsfehler | $\varepsilon_\mathrm{Linie}$ (γ² 0,99; $n_d$ 7) 0,02686; $\varepsilon_m$ ($L=9$) 0,00895; (γ² 0,9, $n_d$ 7) 0,08909 und 0,02970 | rel $10^{-4}$ (Formel) |
| RM6 | Randfälle: $L=0$ (kein Band/kein γ² ≥ γ²_min) → NaN mit Hinweis; $f_u\ge f_o$ oder Band außerhalb der Achse → Fehler; $m_w\le0$ → Fehler; $m_w$ fehlt → nur $\hat m$ | Verhalten, nicht Zahl | – |

## 6 Gültigkeit und Randfälle (Zusammenfassung)
- **Linearität, Zeitinvarianz, Stationarität** (wie FG-02); Leckage bei Rechteckfenster mit nicht bin-zentrierten Anteilen ist in den Referenzfällen ausgeschlossen (RF-Z2 verwendet bin-zentrierte Töne). Reale Signale: Rechteck ist bei zufälliger Anregung zulässig, bei Burst/Chirp Abklingen prüfen (I2 P7).
- **R-057** setzt Treibpunkt-Daten (Ref2, Ref1 am Impedanzkopf), frei hängenden Prüfling, Band zwischen Aufhängungsmode und erster Elastikmode voraus. Nahe Frequenz 0 (Δf = 0,625 Hz, DC fehlt): Linie 1 hat Leckage- und Hochpassfehler [R]. Zwischen $f_s$ und $f_\mathrm{el}$ liegt ein Fenster nur, wenn $f_\mathrm{el}\gg f_s$; sonst „kein gültiges Band“ ausgeben statt zu raten.

## 7 Annahmen

| Nr. | Annahme | Auswirkung bei Fehlannahme |
|---|---|---|
| Z1 | Gleichgewichtete Mittelung, Überlappung 0, Rechteckfenster als Basis (Beispieldatei) | Hann/SE/Überlappung: eigene Werte weichen von PSV ab, ε-Formeln ungültig |
| Z2 | Zeitdaten liegen in physikalischen Einheiten vor | sonst Kalibrierfaktor (40,306 N/V; 97,847 (m/s²)/V, FG-02 M8) im Leser nötig |
| Z3 | Eigene Spektren verwenden alle gespeicherten Blöcke | PSV mit SE verwendet evtl. andere Blockmenge |
| M1 | Kraft und Beschleunigung am selben Punkt/in derselben Richtung (Impedanzkopf) | sonst keine Treibpunktmasse |
| M2 | Gewogene Masse = Plattenseite nach 4.1 | falsche Zuordnung verfälscht $\delta$ systematisch (Kopfmasse) |
| M3 | Betragsschätzer statt Realteilfit | bei Phase ≠ 0/π (Dämpfung, Aufhängung) entscheidet nur der Betrag |

## 8 Offene Fragen an den Nutzer

| Nr. | Frage | Auswirkung / Annahme bis zur Klärung |
|---|---|---|
| F1 [blockierend für Leser R-056] | Gibt es/entsteht eine `.svd` mit Zeitdaten (Prüfzettel D1 `SaveTimeDataForScan`)? Wurde D1 ausgeführt? | Ohne Datei nur Rechenkern (3.1–3.3), kein Leser, kein Vergleich mit PSV |
| F2 | Soll der PSV-Vergleich nur berichten (O8 geschlossen) oder bei identischen Einstellungen eine Schwelle (Vorschlag rtol 10⁻⁵) prüfen? | Annahme: nur berichten |
| F3 [blockierend für R-057-Oberfläche] | Wo wird die gewogene Masse erfasst (Messkonfiguration, Protokoll, Auswertungsparameter) und ist sie je Prüfling eine Zahl oder eine Teileliste mit Unsicherheit? Im Repo ist nichts festgelegt (Daniel/Florian haben „Prüflingsmasse“ am 2026-12-04 nicht beantwortet). | Annahme: eine Zahl $m_w$ in kg, optional $u_w$ |
| F4 | Wurde E1 (Wiegen) ausgeführt, und mit welchem Ergebnis? | Ohne Wert kein Vergleich; Platzhalter nur gekennzeichnet |
| F5 | Frequenzband der Massenlinie: Eingabe ohne Voreinstellung, oder Vorschlag 1,25 bis 5 Hz (Ablaufplan E1/C3, „nur bis ca. 5 Hz“)? Sollen Flachheit/Phase nur ausgegeben oder mit Schwelle gekennzeichnet werden? | Annahme: Band Pflichtangabe, Kennzahlen nur ausgegeben |
| F6 | Ist Ref2/Ref1 als CP in den vorhandenen Dateien vorhanden (Prüfung am Leser)? | sonst nur Mobilitätsweg (Plausibilitätsprobe) |

## 9 Quellen und Rechercheaufträge
Belegt (Repo): FG-02 (2.1–2.3, 3.3, 3.4, §8), FG-V1, FA-B10 V9/V3/V4, Ablaufplan E1/C3/D1, Protokoll 10.13, I5/I5F (TDD, `SaveTimeDataForScan`), Lastenheft, Laborbuch 2026-12-03/-04. Herleitungen 3.1–3.2, 4.1–4.3 eigen [A, N]; **keine Lehrbuchstelle gelesen**.
Rechercheaufträge an `literatur-rechercheur`:
- **[R1]** PCB 288D01 Handbuch/Datenblatt: Massenkorrektur („mass cancellation“), effektive Kopfmasse, untere Grenzfrequenz Kraft/Beschleunigung (Leseliste Prio A, vorhanden).
- **[R2]** Polytec Software Manual PSV (SWA 7-24/7-25 und 8-15 Signal Enhancement; 7-34 Zeit-Einstellungen): Algorithmus (Gewichtung, Blockzahl), Speicherformat, Filter/Dezimierung, Kalibrierung der Zeitdaten.
- **[R3]** Ewins, *Modal Testing* (`ewins2000modal`): Massenlinie/„mass line“, Aufhängung und Starrkörpermoden; Brandt (`brandt2011noise`): Leckage, Mittelung. Gleichungsnummern für 4.1–4.3.
- **[R4]** Bendat/Piersol (`bendat2010random`): Fehlerformeln, H1/H2-Bias (Gleichungsnummern). Suchhinweis aus dem Gedächtnis, **ungeprüft**: ISO 7626-2 (Mobilitätsmessung mit Shaker, Massenlinie als Kalibrierprobe).

## 10 Vorschlag für KONVENTIONEN.md
„Eigene Spektren aus Zeitdaten und die Massenschätzung geben Abweichungen zu PSV bzw. Waage nur aus (O8: keine Toleranz); Band und Methode stehen bei jeder Massenschätzung neben dem Wert.“ (Nutzer entscheidet.)

## 11 Thesis-Bezug
Kapitel Methodik (Spektralschätzung, Gegenprobe zu PSV) und Analyse/Ausblick (R-056 Ausblick laut gliederung.md 6.2; R-057 als Plausibilitätsprüfung der Kraft-/Beschleunigungskalibrierung).

## Anhang: Prüfskript
Datei: `/tmp/claude-0/s/873903320685/scratchpad/fg07_pruefung.py` (Python 3, NumPy; Ausgabe wie in Abschnitt 5 angegeben, Läufe mit `python3 -I`).

```python
"""FG-07 Pruefskript (Scratchpad): Sollwerte R-056 (Zeitdaten) und R-057 (Massenlinie)."""
import csv
import numpy as np

N, FS = 4000, 2500.0
DF = FS / N          # 0,625 Hz
K = 1600             # Linien 1..1600 (BW 1000 Hz)


def spektrum_bloecke(x, w):
    """x: (n_d, N) reell -> (n_d, K) komplex, Linien k=1..K, einseitig, Spitzenwert."""
    X = np.fft.fft(x * w, axis=1)[:, 1:K + 1]
    return 2.0 / w.sum() * X


def ap_cp(xa, xb, w):
    A, B = spektrum_bloecke(xa, w), spektrum_bloecke(xb, w)
    return (np.mean(np.abs(A) ** 2, 0), np.mean(np.abs(B) ** 2, 0), np.mean(A * B.conj(), 0))


def h1h2g(apa, apb, cp):
    return cp / apb, apa / cp.conj(), np.abs(cp) ** 2 / (apa * apb)


n = np.arange(N)
rect = np.ones(N)
hann = 0.5 - 0.5 * np.cos(2 * np.pi * n / N)

print("== RF-Z1 Sinus auf Linie k0=160 (100 Hz), A=2,5 m/s, phi=0,7 rad")
A0, ph, k0 = 2.5, 0.7, 160
x = A0 * np.cos(2 * np.pi * k0 * n / N + ph)
for name, w in (("Rechteck", rect), ("Hann", hann)):
    X = spektrum_bloecke(x[None, :], w)[0]
    print(name, "X[k0]=", X[k0 - 1], "|.|=", abs(X[k0 - 1]), "arg=", np.angle(X[k0 - 1]),
          "k0-1:", X[k0 - 2], "k0+1:", X[k0], "k0+2:", X[k0 + 1],
          "Fehler", abs(X[k0 - 1] - A0 * np.exp(1j * ph)))
print("Frequenz Linie k0:", k0 * DF)

print("== RF-Z2 Multisinus, exaktes lineares System (Akzeleranz EMS), n_d=5, Rechteck")
rng = np.random.default_rng(20261216)
ks = np.arange(1, K + 1)
f = ks * DF
m, fn, zeta = 5.0, 300.0, 0.004
wn = 2 * np.pi * fn
w_ = 2 * np.pi * f
# Mobilitaet Y = i w /(k - m w^2 + i c w) , Akzeleranz H = i w Y  (e^{+iwt}); hier Akzeleranz:
kst, c = m * wn ** 2, 2 * zeta * m * wn
Hs = (-(w_ ** 2)) / (kst - m * w_ ** 2 + 1j * c * w_)
nd = 5
amp = rng.uniform(0.5, 2.0, (nd, K))
phs = rng.uniform(-np.pi, np.pi, (nd, K))
xin = np.zeros((nd, N)); yout = np.zeros((nd, N))
for b in range(nd):
    for kk, a, p, h in zip(ks, amp[b], phs[b], Hs):
        xin[b] += a * np.cos(2 * np.pi * kk * n / N + p)
        yout[b] += a * abs(h) * np.cos(2 * np.pi * kk * n / N + p + np.angle(h))
apa_, apb_, cp_ = ap_cp(yout, xin, rect)
h1, h2, g2 = h1h2g(apa_, apb_, cp_)
print("max rel Fehler H1:", np.max(np.abs(h1 - Hs) / np.abs(Hs)),
      " H2:", np.max(np.abs(h2 - Hs) / np.abs(Hs)), " gamma2 min/max:", g2.min(), g2.max())
kp = int(round(fn / DF)) - 1
print("Linie fn=300 Hz: |H|=", abs(Hs[kp]), " arg=", np.angle(Hs[kp]))
# Verzoegerung: y(t)=x(t-tau) => arg H = -w tau
tau_s = 3  # Abtastwerte
xd = rng.standard_normal((6, N)); yd = np.roll(xd, tau_s, axis=1)
a_, b_, c_ = ap_cp(yd, xd, rect)
h1d = c_ / b_
print("Verzoegerung 3 Abtastwerte: arg H1 Soll", -2 * np.pi * ks[:3] * tau_s / N, "Ist", np.angle(h1d[:3]),
      "max Fehler |H1-e^{-i..}|", np.max(np.abs(h1d - np.exp(-2j * np.pi * ks * tau_s / N))))

print("== RF-Z3 Parseval (Rechteck, bandbegrenzt 1..1599, kein DC)")
amp = rng.uniform(0.5, 2.0, K - 1); phs = rng.uniform(-np.pi, np.pi, K - 1)
xp = sum(a * np.cos(2 * np.pi * kk * n / N + p) for kk, a, p in zip(np.arange(1, K), amp, phs))
Xp = spektrum_bloecke(xp[None, :], rect)[0]
print("mean(x^2)=", np.mean(xp ** 2), " sum|X|^2/2 =", np.sum(np.abs(Xp) ** 2) / 2,
      " rel", abs(np.mean(xp ** 2) - np.sum(np.abs(Xp) ** 2) / 2) / np.mean(xp ** 2))

print("== RF-Z4 Rauschen am Ausgang: y = x(t-3)+v, sigma_v=sigma_x -> gamma2=0,5, H1 = e^{-i..}")
for ndz, seed in ((200, 1), (200, 2), (200, 3)):
    r = np.random.default_rng(seed)
    xr = r.standard_normal((ndz, N)); yr = np.roll(xr, tau_s, axis=1) + r.standard_normal((ndz, N))
    a_, b_, c_ = ap_cp(yr, xr, rect)
    h1r, h2r, g2r = h1h2g(a_, b_, c_)
    Hsoll = np.exp(-2j * np.pi * ks * tau_s / N)
    print("n_d", ndz, "seed", seed, "mean(H1/Hsoll)=", np.mean(h1r / Hsoll), "mean g2=", g2r.mean(),
          "mean|H2/H|", np.mean(np.abs(h2r)), " mean|H1|/|H2| =", np.mean(np.abs(h1r) / np.abs(h2r)), "mean g2", g2r.mean(),
          " std per line rel |H1|", np.std(np.abs(h1r)))
eps = np.sqrt(1 - 0.5) / (np.sqrt(0.5) * np.sqrt(2 * 200))
print("eps Formel FG-02 3.4 pro Linie:", eps, " Mittel ueber 1600 Linien:", eps / np.sqrt(K))
print("Bias gamma2 (n_d=200, g2=0,5): E ~ g2 + (1-g2)^2/n_d?", 0.5 + 0.25 / 200)
print("Identitaet |H1|/|H2| = g2 exakt:", np.max(np.abs(np.abs(h1r) / np.abs(h2r) - g2r)))

print("== RM1 starre Masse")
mm = 5.2
band = (np.arange(2, 11))  # Linien 1,25..6,25 Hz
print("Linien", band * DF, "Anzahl", band.size)
for vz in (+1, -1):
    H = vz * np.full(band.size, 1 / mm, dtype=complex)
    print("Vorzeichen", vz, "m_est", 1 / np.mean(np.abs(H)), "arg", np.angle(H[0], deg=True))

print("== RM2 frei-frei, zwei Massen, Antrieb an m1")
m1, m2, fel = 0.7, 4.5, 120.0
mt = m1 + m2
kk_ = (2 * np.pi * fel) ** 2 * m1 * m2 / mt
def A_ff(fq):
    w = 2 * np.pi * np.asarray(fq)
    return (kk_ - m2 * w ** 2) / (kk_ * mt - m1 * m2 * w ** 2)
fb = band * DF
mest = 1 / np.mean(np.abs(A_ff(fb)))
print("m_tot", mt, "k", kk_, "A(f->0)*m", A_ff(1e-6) * mt)
for fq in (1.25, 3.75, 6.25, 20.0):
    r = (fq / fel) ** 2
    print("f", fq, "m_est(f)/mt exakt", 1 / abs(A_ff(fq)) / mt, " 1. Ordnung 1+r m2/m1", 1 + r * m2 / m1,
          " geschlossen |1-r|/|1-r mt/m1|", abs(1 - r) / abs(1 - r * mt / m1))
print("Band-Schaetzer (Mittel |A|, Kehrwert)", mest, "rel", mest / mt - 1)
# Matrix-Gegenprobe
def A_mat(fq, M, Kmat):
    w = 2 * np.pi * fq
    X = np.linalg.solve(Kmat - w ** 2 * M, np.array([1.0, 0.0]))
    return -(w ** 2) * X[0]
M2 = np.diag([m1, m2]); K2 = kk_ * np.array([[1, -1], [-1, 1]])
print("Matrix vs. geschlossen max", max(abs(A_mat(fq, M2, K2) - A_ff(fq)) for fq in fb))

print("== RM3 starre Masse auf Aufhaengung fs")
fs_ = 1.0
for fq in (1.25, 2.5, 5.0, 6.25):
    print("f", fq, "m_est/m = |1-(fs/f)^2|", abs(1 - (fs_ / fq) ** 2))
for eps_ in (0.05, 0.02, 0.01):
    print("eps", eps_, "f_min/fs = 1/sqrt(eps) =", 1 / np.sqrt(eps_))

print("== RM4 2-FHG mit Aufhaengung an m1 (fs=1 Hz auf m_ges), fel=120")
ks_ = (2 * np.pi * fs_) ** 2 * mt
K3 = K2 + np.diag([ks_, 0.0])
for fq in fb:
    pass
mest3 = 1 / np.mean([abs(A_mat(fq, M2, K3)) for fq in fb])
print("Band 1,25..6,25: m_est/mt", mest3 / mt)
for fq in (1.25, 3.0, 4.5, 6.25):
    a1 = abs(A_mat(fq, M2, K3))
    print("f", fq, "exakt", 1 / a1 / mt, " Naeherung 1-(fs/f)^2+(f/fel)^2 m2/m1 =",
          1 - (fs_ / fq) ** 2 + (fq / fel) ** 2 * m2 / m1)
bandB = np.arange(8, 17) * DF   # 5..10 Hz
print("Band 5..10 Hz:", 1 / np.mean([abs(A_mat(fq, M2, K3)) for fq in bandB]) / mt)
bandC = np.arange(8, 13) * DF   # 5..7,5 Hz
print("Band 5..7,5 Hz:", 1 / np.mean([abs(A_mat(fq, M2, K3)) for fq in bandC]) / mt)

print("== RM5 H2-Klammer und Unsicherheit")
for g in (0.99, 0.9):
    for ndd in (7, 10):
        e = np.sqrt(1 - g) / (np.sqrt(g) * np.sqrt(2 * ndd))
        print("g2", g, "n_d", ndd, "eps_line", e, "eps_m (L=9, unabh.)", e / 3)

print("== Golden-File: Massenlinie aus Vib Z & Ref1 (Transferpunkt, Label 132)")
rows = list(csv.reader(open('/home/user/BA_Jakob-Busch_P/in_progress/versuche/2026-11-02_prototyp/golden_punkt1_label132.csv'), delimiter=';'))
d = np.array(rows[1:], dtype=float)
fq = d[:, 0]; Y = d[:, 11] + 1j * d[:, 12]
for lo, hi in ((1.25, 6.25), (1.25, 5.0), (2.5, 6.25)):
    sel = (fq >= lo - 1e-9) & (fq <= hi + 1e-9)
    mi = 1 / (np.abs(Y[sel]) * 2 * np.pi * fq[sel])
    print(lo, hi, "L", sel.sum(), "m aus Mittel|Y|:", 1 / np.mean(np.abs(Y[sel]) * 2 * np.pi * fq[sel]),
          "Mittel 1/|Y|w:", mi.mean(), "min/max", mi.min(), mi.max(), "arg Y deg", np.degrees(np.angle(Y[sel])).round(0))
```

## Änderungsnotiz
2026-12-16 (Paket K-B3d): Abschnitt 3.5 präzisiert (AP_b = 0 und CP = 0 getrennt behandelt, entspricht dem umgesetzten Verhalten). Keine Sollwerte geändert.
