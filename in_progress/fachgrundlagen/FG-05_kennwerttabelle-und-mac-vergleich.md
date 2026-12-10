<!-- Fachgrundlage FG-05: Kennwerttabelle (R-075) und Schwingformvergleich mit MAC (R-076). Erstellt im Paket FG-R075-R076 von strukturdynamik-experte, Stand 2026-12-09. Status: FREIGEGEBEN (Nutzer, 2026-12-11). -->

# FG-05 – Kennwerttabelle (R-075) und Schwingformvergleich mit MAC (R-076)

> **Status:** Entwurf zur Freigabe. Baut auf FG-02 (2.4, 3.6, 3.9, 9.4), FG-03 (3, 4.1 bis 4.4, 6, 9.2) und FG-04 (Nachtrag 1) auf. Der Mehrmessungsvergleich selbst (R-058) wird nicht neu hergeleitet. FG-05 **erweitert** FG-03 4.4 (Kreuz-MAC-Matrix statt nur MAC je Spitzenpaar) und legt die Modenzuordnung für bis zu drei Messungen fest. Zwei Stellen weichen vom Code bzw. vom Kopf von FG-03 Abschnitt 4 ab und brauchen die Entscheidung des Nutzers (Abschnitt 8, N5 und N7).
>
> Belegkennzeichen wie FG-02/FG-03: **[A]** Herleitung, **[N]** numerisch im Prüfskript (Anhang), **[D]** an der Beispieldatei/dem Code geprüft, **[H]** Herstellerangabe, **[ANN]** Annahme, **[L-m]** Literatur nur als Metadaten bzw. Notiz, nicht selbst gelesen.

## 1 Zweck und Umfang

- **R-075 (Muss):** Tabelle je Mode mit Resonanzfrequenz, Dämpfung (mit Bandgrenzen und Methode, R-055) und Amplitude für bis zu drei Messungen in eigenen Spalten.
- **R-076 (Muss):** Vergleich der Schwingformen zweier Messungen mit dem MAC; Punktzuordnung über das Punktlabel; für zwei Messungen erscheint die MAC-Matrix der gewählten Moden, identische Messungen ergeben auf der Diagonale 1.
- Gegenstand: Definition der Größen, Zuordnungsregeln, Randfälle, Referenzfälle. Nicht Gegenstand: Oberfläche, Export-Format, Schwellen für „gleich/verschieden“ (nicht belegt, 8).

## 2 Konventionen

- Fourier-, Spektrum- und Phasenkonvention wie FG-02 2.1 bis 2.4: Zeitabhängigkeit $e^{+i\omega t}$, positives $\varphi$ heißt „eilt voraus“, Spitzenwerte (nicht Effektivwerte), einseitige Spektren.
- Skalarprodukt komplexer Vektoren **hermitesch**: $\langle a,b\rangle = a^\mathsf{H} b = \sum_i \overline{a_i}\,b_i$, Norm $\lVert a\rVert^2 = a^\mathsf{H}a$.
- **Schwingform** $\phi$: die komplexe Amplitude je Punkt $p$ und Komponente $c$ an der Spitzenlinie der Mode (FG-02 3.6), $\hat v_{pc}$ in m/s (`quelle="cph"`) oder $H_{1,pc}$ in (m/s)/N (`quelle="h1"`). **Es ist eine Betriebsschwingform (ODS) an der Spitze, keine Eigenform** (3.1).
- Index $X\in\{1,2,3\}$ nummeriert die Messungen in der Spaltenreihenfolge; $X=1$ ist die **Bezugsmessung** (A). Moden einer Messung: $s = 0\dots S_X-1$ (Stufe-1-Spitzen, nach Frequenz sortiert).
- MAC, Auto-MAC und Matrixelemente sind dimensionslos (Einheit 1), Frequenzen in Hz, Dämpfung $\zeta$ dimensionslos (Dämpfungsgrad), Amplitude in der Einheit der Spitzenkurve (FG-02 3.9, bei H1 meist (m/s)/N).
- Punktindex 0-basiert, **Label** getrennt geführt (FG-02 2.5). Zuordnung über Label, nie über den Index.

## 3 Herleitung und Festlegungen

### 3.1 Was die Schwingform ist und wann der MAC sie vergleicht [A]

Für die Mobilität zwischen Antwortpunkt $p$ und Bezug $q$ gilt bei Modalzerlegung $Y_{pq}(\omega)=\sum_r \dfrac{i\omega\,\phi^r_p\phi^r_q/m_r}{\omega_r^2-\omega^2+2i\zeta_r\omega_r\omega}$ (Form wie FG-03 3.2). Liegt die Spitzenfrequenz einer schwach gedämpften, gut getrennten Mode $r$ vor, überwiegt ein Summand, und der Vektor über $p$ ist $\propto \phi^r_p$ mit einem Faktor, der nur von $q$, $\omega$ und der Mode abhängt, **nicht vom Punkt $p$**. Daraus folgt:

- Ein globaler komplexer Faktor (Anregungsort, Referenzsensor, Vorzeichen des Referenzkanals) ist für den MAC folgenlos (3.2).
- Bei **nahe beieinander liegenden Moden** (Kennzeichen `nachbarmode`, FG-02 3.9) überlagern sich mehrere Moden; der Vektor hängt dann vom Anregungsort ab, und ein MAC < 1 zwischen zwei Messungen derselben Struktur ist möglich. Der Auto-MAC einer Messung zeigt diese Kopplung (hohe Nebendiagonale).
- „Betriebsschwingform“ (R-052) ist die richtige Bezeichnung; Eigenformen im modalen Sinn liefert erst ein Modenfit (Fachgrundlage nicht vorhanden).

### 3.2 Definition des MAC für komplexe Formen [A], [N]

$$\mathrm{MAC}(a,b)=\frac{\lvert a^\mathsf{H}b\rvert^2}{(a^\mathsf{H}a)(b^\mathsf{H}b)}=\cos^2\Theta\in[0,1],\qquad a,b\in\mathbb C^N\setminus\{0\}.$$

Herleitung der Eigenschaften:

1. **Wertebereich:** Cauchy-Schwarz $\lvert a^\mathsf{H}b\rvert\le\lVert a\rVert\lVert b\rVert$, Gleichheit genau für $b=c\,a$ mit $c\in\mathbb C$. Also MAC $=1$ genau für gleiche Form bis auf einen komplexen Faktor, MAC $=0$ genau für $a^\mathsf{H}b=0$.
2. **Invarianz gegen komplexe Faktoren:** $\mathrm{MAC}(c\,a,d\,b)=\mathrm{MAC}(a,b)$ für $c,d\in\mathbb C\setminus\{0\}$ (Betrag und Phase global). Damit sind skalierte und **global phasenverschobene** Formen gleich (Referenzfall RF-M2).
3. **Unitäre Invarianz:** $\mathrm{MAC}(Ua,Ub)=\mathrm{MAC}(a,b)$ für unitäres $U$, insbesondere für jede Permutation der Freiheitsgrade und jede **gemeinsame** Drehung der Komponenten. Nur die **relative** Drehung von A und B ändert den MAC (3.3).
4. **Nicht invariant** gegen punkt- oder komponentenabhängige Phasen. Beispiel: $a=(1,\dots,1)$, $b$ mit der Phase $i$ auf der Hälfte der Punkte: $\mathrm{MAC}=\tfrac12$ (RF-M4). Das ist gewollt: Die Phasenbeziehung zwischen den Punkten gehört zur Schwingform.
5. **Hermitesch, nicht transponiert.** Die ECSS-Definition (ECSS-E-ST-32-11C 3.2.26, S. 15) schreibt $\{\Phi\}^\mathsf{T}$ und gilt für reelle Formen **[L-m, über Literaturnotiz AW-R1 N2, nicht selbst gegengelesen]**. Für komplexe Vektoren ist die Zählerform $\lvert a^\mathsf{T}b\rvert^2$ **falsch**: $v=(1,i)/\sqrt2$ ergibt $\mathrm{MAC}_\mathsf{T}(v,v)=0$ statt 1 (RF-M5). Die hermitesche Form ist die eigene Verallgemeinerung [A]; eine Quelle für die komplexe Form liegt nicht vor (Rechercheauftrag R1).
6. **Konjugationskonvention (Falle).** $\mathrm{MAC}(v,\bar v)$ ist im Allgemeinen ≠ 1 (für $v=(1,i)/\sqrt2$ gleich 0, RF-M5). Wurden A und B mit **verschiedener** Konjugation ($\mathcal C$, FG-02 2.4, Parameter `konjugieren`) oder verschiedenem Kanalvorzeichen einer Antwortkomponente ($s_c$) ausgewertet, ist der MAC falsch, obwohl die Strukturformen gleich sind. Ein Vorzeichen des **Referenz**kanals wirkt dagegen nur als globaler Faktor und ist folgenlos. Festlegung: 3.4 (Voraussetzungen).
7. **Skalierungsfrei.** MAC = 1 sagt nichts über gleiche Amplituden. Amplituden vergleicht die Kennwerttabelle (3.7), nicht der MAC.
8. **Massenfrei:** Der MAC kennt keine Massenverteilung (ECSS S. 45, „Two orthogonal modes do not always result in a zero MAC value“ **[L-m]**). Für Messformen auf gleichen Punkten ist der MAC ein reiner Vektorwinkel.

Phasenbehandlung: Der MAC verlangt **keine** Normierung der Phase (kein Drehen auf einen Bezugspunkt, keine Reellmachung). Die Drehung auf einen Bezugspunkt (FG-04 Nachtrag 1) ist ein Darstellungsschritt und ändert den MAC nicht (Eigenschaft 2). Es darf **nie komponentenweise** gedreht werden (KONVENTIONEN; sonst Verstoß gegen Eigenschaft 4).

### 3.3 Komponenten (1D und 3D) [A], [D]

- **3D** (Vib X, Y, Z mit gemeinsamer Referenz vorhanden): gestapelter Vektor der Länge $N=3P_\cap$, je Punkt X, Y, Z hintereinander, in das **Geometrie-KS** gedreht (FG-03 4.4, M12). Alle Komponenten gehen mit gleichem Gewicht ein (SI-Einheiten gleich). Die Stapelreihenfolge ist wegen Eigenschaft 3 beliebig, muss aber in A und B gleich sein.
- **Relative Lage B gegen A:** $v_{B\to A}=R^\mathsf{T}v_B$ mit $R$ aus den Passpunkten (FG-03 4.1). Ohne Passpunkte gilt $R=I$ (A und B im selben Geometrie-KS, Voraussetzung). Sind A und B gegeneinander um 10° um z gedreht und wird nicht zurückgedreht, fällt der MAC identischer Formen auf 0,9965 (RF-M8, [N]; FG-03 RF-V2c).
- **Gemischt (eine Messung 3D, die andere nur 1D):** beide Seiten fallen auf die **eine** Komponente des Kanalpaars zurück (Hinweis „MAC aus 1D-Amplituden“, wie Code). Die 1D-Komponente ist die des Kanalpaars, nicht die Z-Komponente des Geometrie-KS; ein 1D-MAC ist für gekippte Flächen nur die Normalenkomponente der Sensorrichtung (FG-03 5).
- **Dominanz:** Der MAC wird von den betragsgroßen Komponenten bestimmt (meist Z/Normalenrichtung); kleine In-Plane-Anteile verändern ihn kaum (RF-V1b: Komponenten mit 10 % bzw. 5 % der Z-Amplitude ergeben 0,9877). Eine komponentenweise Aufschlüsselung ist **nicht** gefordert und nicht Teil dieser Fachgrundlage.
- **Teilweise gültige Komponenten:** Ein Punkt mit einer nicht endlichen Komponente scheidet **als ganzer Punkt** aus (3.4), nie nur die Komponente (sonst Verzerrung der Gewichte; vgl. FG-04 Annahme A-1).

### 3.4 Gemeinsame Punkte über das Label, Ausschlüsse, Mindestanzahl

**Voraussetzungen der Vergleichbarkeit (müssen für A und B gelten):** gleiches Kanalpaar; gleiche Quelle der Amplituden (`cph`/`h1`); gleiche Phasenkonvention ($\mathcal C$ gleich, $s_c$ der Antwortkomponenten gleich); beide mit gültiger Phase (`phase_gueltig`; sonst MAC nicht definiert, NaN mit Hinweis). Ist eine Voraussetzung verletzt, ist der MAC **nicht berechenbar** (NaN mit Hinweis, N6).

**Gemeinsame Punktmenge** für die ganze Matrix eines Messungspaars (X, Y):

$$\mathcal P_{XY}=\big\{\text{Labels in X und Y}\big\}\ \cap\ \{\text{gültig in X und Y (M6)}\}\ \cap\ \{\text{alle Komponenten in allen gewählten Moden beider Messungen endlich}\}.$$

- **Eine** Menge für alle Matrixelemente, damit die Elemente untereinander vergleichbar sind (sonst könnten Diagonale und Nebendiagonale auf verschiedenen Punkten beruhen). Der Auto-MAC einer Messung (Anzeige zur Selbstprüfung) wird in der Matrix **auf derselben Menge** gerechnet; der Auto-MAC über alle gültigen Punkte (bestehender Code) bleibt als eigene Größe.
- Punkte ohne Partner (Label nur in A oder nur in B) und ausgeschlossene Punkte werden **gezählt und ausgegeben**, nicht still verworfen (`n_gemeinsam`, `ohne_partner_a/b`, `n_ausgeschlossen`).
- **Doppelte Labels** in einer Messung: Fehler (Zuordnung nicht eindeutig), keine stille Wahl (wie Code).
- **Ort-Plausibilität (Vorschlag, N8):** Bei Zuordnung über Label ist der Abstand $\lVert Rx_A+t-x_B\rVert$ je Paar bekannt (FG-03 4.1). Liegt er über $d_\mathrm{tol}$, deutet das auf verschiedene Koordinatensysteme oder wiederverwendete Labels hin; Hinweis, kein Ausschluss.
- **Kohärenzmaske:** Der bestehende MAC maskiert Punkte mit $\gamma^2<\gamma^2_\mathrm{min}$ nicht (nur M6-ungültige). Das wird beibehalten (eine Maske je Mode würde die Punktmenge je Matrixelement ändern); die Zahl der Punkte mit $\gamma^2<\gamma^2_\mathrm{min}$ an der Spitzenlinie wäre als Information sinnvoll (Vorschlag, N4).

**Mindestanzahl gemeinsamer Punkte.** Ein belegter Zahlenwert liegt **nicht** vor. Herleitung des Maßstabs [A], [N]: Für zwei zufällige komplexe Vektoren in $\mathbb C^N$ (gleichverteilt auf der Einheitssphäre) ist $\mathbb E[\mathrm{MAC}]=1/N$ (RF-M9). Ein MAC nahe $1/N$ ist also „kein Zusammenhang“, und jede Nebendiagonale unterhalb $1/N$ ist nicht interpretierbar. Folgerungen:

- $N=1$ (ein Punkt, 1D): MAC $=1$ für alle Werte ≠ 0, keine Information → **harte Grenze** $N<2$: NaN, Kennzeichen `zu_wenige_punkte` (zwingend, folgt aus der Definition). **Änderungsvermerk (Nutzerentscheidung 2026-12-10/11):** Die Grenze zählt **gemeinsame Punkte** $\lvert\mathcal P_{XY}\rvert<2$, nicht Freiheitsgrade; sie gilt auch bei 3D (ein Punkt mit X, Y, Z ergibt NaN).
- $m$ Formen können nur dann paarweise orthogonal sein, wenn $N\ge m$ (sonst ist eine verschwindende Auto-MAC-Nebendiagonale nicht erreichbar): bei $N<m$ Hinweis `formen_abhaengig` (zwingend, folgt aus der linearen Algebra).
- **Vorschlag, nicht belegt, einstellbar (N3):** Warnkennzeichen `wenige_punkte`, wenn $1/N>0{,}1$, d. h. $N<10$ (3D: $P_\cap\le3$, 1D: $P_\cap\le9$). **Änderungsvermerk (Nutzerentscheidung 2026-12-10/11):** Die Schwelle zählt **Punkte**: Warnung bei $\lvert\mathcal P_{XY}\rvert<10$ (Standard, einstellbar), auch bei 3D; nur `formen_abhaengig` bleibt auf Freiheitsgraden $N$. Die 0,1 lehnt sich an die Nebendiagonalgrenze „< 10 %“ der Auto-Orthogonalität in ECSS-E-ST-32-11C S. 44 an **[L-m]**; das ist ein anderes (massengewichtetes) Maß, die Übertragung ist eine Annahme.
- Bei 3D ist $N=3P$ nur eine **obere** Schranke der wirksamen Freiheitsgrade, wenn die Fläche überwiegend in einer Richtung schwingt.
- Einen Mindestanteil der gemeinsamen Punkte an den Punkten der Messungen legt diese Fachgrundlage nicht fest (kein Beleg); `n_gemeinsam` und der Anteil werden ausgegeben.

**Einfluss von Rauschen (zur Einordnung) [A], [N].** Für $b=a+n$ mit komplexem Rauschen der Varianz $\sigma^2$ je Eintrag und mittlerer Signalleistung $\bar P=\lVert a\rVert^2/N$ gilt in erster Ordnung $1-\mathrm{MAC}\approx\dfrac{N-1}{N}\,\dfrac{\sigma^2}{\bar P}$, also etwa der Kehrwert des Signal-Rausch-Verhältnisses je Punkt, **unabhängig von $N$** für großes $N$. MAC $=0{,}99$ entspricht damit etwa 20 dB (RF-M10). Gültig für SNR ≳ 20 dB (bei 10 dB 9 % Abweichung).

### 3.5 Kreuz-MAC-Matrix und Auto-MAC [A]

Messungen X und Y mit gewählten Moden. Gewählt wird über die **Zeilen der Kennwerttabelle** (3.6), Auswahlmenge $\mathcal Z_\mathrm{sel}$ (Zeilennummern). Die Matrix ist quadratisch ($\lvert\mathcal Z_\mathrm{sel}\rvert\times\lvert\mathcal Z_\mathrm{sel}\rvert$), Zeile $i$ = Mode der Zeile $i$ in X, Spalte $j$ = Mode der Zeile $j$ in Y, damit liegt **die Diagonale bei gleicher Tabellenzeile**:

$$M^{XY}_{ij}=\mathrm{MAC}\big(\phi^X_i\big|_{\mathcal P_{XY}},\ \phi^Y_j\big|_{\mathcal P_{XY}}\big),\qquad \phi^X_i=\text{Vektor von Zeile } i \text{ in X an der Spitzenlinie } k^X_i .$$

- Hat X oder Y in Zeile $i$ bzw. $j$ **keine** Mode, ist die Zeile bzw. Spalte NaN („–“, Hinweis „Mode fehlt“); die Matrix behält ihre Größe, die Diagonale bleibt eindeutig.
- **Identische Messungen** ($X=Y$, gleiche Auswahl): $M=$ Auto-MAC, symmetrisch, Diagonale $=1$ (A2 aus R-076; RF-M1).
- Linie je Messung: die **eigene** Spitzenlinie der Mode (die Spitze kann sich zwischen den Messungen verschieben), nicht dieselbe Frequenz (FG-03 4.4).
- **Drei Messungen:** Pflicht sind die Matrizen (A,B) und (A,C) gegen die Bezugsmessung; (B,C) ist optional (N6/N1). Jedes Paar hat **seine eigene** Punktmenge $\mathcal P_{XY}$ und gibt $\lvert\mathcal P_{XY}\rvert$ mit aus.
- Keine Schwelle: Polytec nennt im Beispiel „< 0,9 verschieden, > 0,9 ähnlich“ (SM 9-38 über W1 **[H]**); ECSS gibt Zahlen nur als **nicht normative** Beispiele (Tab. 5-3, Fußnote a, S. 49 **[L-m]**, andere Anwendung: Test-Analyse-Korrelation). Es wird nur der Zahlenwert gezeigt.

### 3.6 Modenzuordnung über Frequenznähe, bis zu drei Messungen [A], [N]

Je Messung liegen die Spitzenfrequenzen $f^X_s$ vor (Quelle: 3.7, B-1-Median $f_r$ bzw. Stufe-1-$f_\mathrm{sp}$, in allen Spalten dieselbe Art). Toleranz $\Delta f_\mathrm{tol}$: Voreinstellung $2\Delta f$ wie FG-03 4.2, einstellbar (N1).

**Algorithmus (Zeilenbildung):**

1. Zeilen aus den Spitzen der Bezugsmessung $X=1$; Repräsentant einer Zeile = Frequenz ihrer ersten Mitglieds-Spitze.
2. Für $X=2,3$: **gegenseitig nächste Nachbarn** zwischen den Spitzen von $X$ und den Repräsentanten der bestehenden Zeilen (Gleichstand: kleinerer Index); ein Paar gilt, wenn $\lvert f^X_s-f_\mathrm{rep}\rvert\le\Delta f_\mathrm{tol}$ (Gleichheit zählt als Treffer). Gepaarte Spitzen kommen in die Zeile.
3. **Ungepaarte** Spitzen von $X$ bilden **neue Zeilen** (Repräsentant = eigene Frequenz); spätere Messungen können sich daran anlagern.
4. Zeilen nach Repräsentant aufsteigend sortieren (Gleichstand: kleinere Zeilenzahl zuerst), Zeilennummer 1, 2, …

Eigenschaften:

- **Jede Spitze steht in genau einer Zeile, jede Zeile hat höchstens eine Spitze je Messung** (damit kein Doppelbelegen, RF-K2: zwei Spitzen von B nahe einer A-Spitze ergeben eine Paarung und eine eigene Zeile).
- **Moden nur in einer Messung** erscheinen als Zeile mit Lücken („–“); sie werden nicht verworfen (RF-K1, RF-K3).
- Für zwei Messungen ist die Zuordnung **symmetrisch** in A und B. Für drei Messungen **hängt sie von der Reihenfolge ab**, wenn Ketten entstehen (A–B und B–C je innerhalb der Toleranz, A–C nicht, RF-K5, RF-K6): die Bezugsmessung ist deshalb festgelegt und die Zeilenzuordnung wird in der Ausgabe mit dem Bezug genannt. Dies ist eine Entwurfsentscheidung, keine Messgröße.
- Die Frequenznähe allein ist ein Näherungskriterium: Bei Frequenzverschiebungen größer als $\Delta f_\mathrm{tol}$ (andere Lagerung, Temperatur, Struktur geändert) zerfallen Moden in getrennte Zeilen. Eine Paarung nach höchstem MAC (ECSS 5.8.1.3, S. 48 **[L-m]**) ist die Alternative, hier **nicht** vorgesehen (Nutzervorgabe: Frequenznähe).
- Die Zeilenbildung ist **unabhängig von der Auswahl**; ausgewählt werden fertige Zeilen.

### 3.7 Inhalt der Kennwerttabelle (R-075) [A], [D]

Je Zeile und Messung (eigene Spaltengruppe), jeweils aus dem **unveränderten** Einzelmessungsergebnis (keine Neuberechnung in der Tabelle):

| Spalte | Definition | Einheit |
|---|---|---|
| $f$ | B-1: Median $f_r$ der Zusammenfassung (FG-03 3.5), sonst Stufe-1 $f_\mathrm{sp}$ (FG-02 3.9, Parabel); die Quelle steht in der Spalte | Hz |
| $\zeta$ | B-1: Median von ζ der Zusammenfassung, sonst Stufe 1 $\zeta=B/(2f_\mathrm{sp})$ (−3-dB-Breite); NaN, wenn nicht bestimmt (`ueberlappend`) | 1 |
| Band | B-1: Fitband der Gruppe auf der Achse **dieser** Messung ($f_{k_\mathrm{von}}$ bis $f_{k_\mathrm{bis}}$); Stufe 1: $f_l$, $f_r$ der −3-dB-Kreuzungen. Als `band_u_hz`, `band_o_hz` (R-055) | Hz |
| Methode | `Modenfit` (B-1, Name wie `METHODE_B1`) bzw. `-3dB-Breite` (Stufe 1, wie `METHODE_SPITZEN`) | – |
| Amplitude | Höhe $\hat y=y_k-\tfrac14(y_{k-1}-y_{k+1})\delta$ der Spitze im **Betragsmittel von $\lvert H_1\rvert$** über die gültigen Punkte (FG-02 3.9), Einheit der Spitzenkurve; mit Punktzahl $n$ (Entscheidung B1) | Einheit von $H_1$, z. B. (m/s)/N |
| Kennzeichen | Warnkennzeichen der Spitze und des Fits (`aufloesungsbegrenzt`, `ueberlappend`, `nachbarmode`, `kohaerenz_niedrig`, `modell_passt_nicht`, `unsicher`, …) | – |

Festlegungen:

- **Methode einheitlich je Tabelle (Vorschlag, N2):** Liegt B-1 für die Spitze in **allen** Messungen der Zeile vor, wird $f$ und ζ aus B-1 genommen, sonst für **alle** Messungen aus Stufe 1. Begründung: ζ aus der −3-dB-Breite ist bei Auflösungsgrenze systematisch größer als der Modenfit (FG-02 RF-P3: 0,0066 bei wahrem 0,005, RF-P4: 0,0104 **[N]**, FG-03 RF-F1 trifft 0,005 exakt), ein Spaltenvergleich über verschiedene Methoden wäre also verzerrt. Methode und Band stehen in jeder Zelle (R-055, KONVENTIONEN).
- **Anzeige:** ζ mit 2 signifikanten Stellen, Frequenz mit der angegebenen Zahl Nachkommastellen (KONVENTIONEN); die Kennzeichen unverändert.
- **Amplitudenbias [N]:** Die Höhe $\hat y$ hängt von $B/\Delta f$ und der Rasterlage ab (FG-02 RF-P4: 0,1058 statt 0,1592 (m/s)/N, −34 % bei `aufloesungsbegrenzt`). Amplituden aus Messungen mit **verschiedener** Auflösung oder Punktmenge sind nur bedingt vergleichbar: Hinweis, wenn $\Delta f$ oder die Punktmengen der Spalten verschieden sind.
- Fehlt das Kanalpaar in einer Messung oder die Spitzensuche ergibt für die Zeile keine Spitze, bleibt die Zelle leer („–“).
- Eine Differenzspalte ($\Delta f$, $\Delta\zeta$, `signifikant`) ist **nicht** gefordert; FG-03 4.2 liefert sie für zwei Messungen bereits (Frequenzdifferenz, `signifikant`).

## 4 Ergebnisformeln (Zusammenfassung)

| Größe | Formel | Einheit |
|---|---|---|
| MAC | $\lvert a^\mathsf{H}b\rvert^2/\big((a^\mathsf{H}a)(b^\mathsf{H}b)\big)$ | 1 |
| gemeinsame Punkte | $\mathcal P_{XY}$ nach 3.4 | – |
| Freiheitsgrade | $N=c\,\lvert\mathcal P_{XY}\rvert$, $c\in\{1,3\}$ | – |
| Kreuz-MAC | $M^{XY}_{ij}=\mathrm{MAC}(\phi^X_i,\phi^Y_j)$ auf $\mathcal P_{XY}$ | 1 |
| Zufallsniveau | $\mathbb E[\mathrm{MAC}]=1/N$ | 1 |
| Rauscheinfluss | $1-\mathrm{MAC}\approx\frac{N-1}{N}\,\sigma^2/\bar P$ (SNR ≳ 20 dB) | 1 |
| B zurück in A | $v_{B\to A}=R^\mathsf{T}v_B$ | wie $v$ |
| Zeilenbildung | gegenseitig nächste Nachbarn, $\lvert\Delta f\rvert\le\Delta f_\mathrm{tol}$ | Hz |
| $\zeta$ (−3 dB) / Amplitude | FG-02 3.9 | 1 / [H1] |

**Datenvertrag (Ergänzung zu FG-02/FG-03 Abschnitt 6):**

- Eingabe: bis zu drei Stufe-1-Auswertungen (Bezug zuerst) mit gleichem Kanalpaar; optional B-1-Ergebnisse je Messung; Quelle `cph`/`h1`; $\Delta f_\mathrm{tol}$; optional Passpunkte; Auswahl der Zeilen.
- Ausgabe Tabelle: je Zeile Nummer, Repräsentantenfrequenz; je Zelle (Messung, Zeile): $f$ mit Quelle, ζ, `band_u_hz`, `band_o_hz`, `methode`, Amplitude mit Einheit und Punktzahl, Kennzeichen. Ausgabe MAC: je Paar Matrix, Zeilennummern, $\lvert\mathcal P_{XY}\rvert$, $N$, Listen ohne Partner und ausgeschlossen, Kennzeichen, Hinweise.

## 5 Referenzfälle (Tests)

Raster 9 × 15, $d=0{,}029$ m, Formen $\phi_{mn}$ wie FG-03 9.2 (alle Normen gleich 40; die Formen sind wegen $\sum_{j=1}^{9}\sin(m\pi j/10)\sin(m'\pi j/10)=5\,\delta_{mm'}$ exakt diskret orthogonal). Labels 1 bis 135. Alle Sollwerte im Anhang nachgerechnet **[N]**. $\phi_{11},\phi_{21},\phi_{12}$ heißen Moden 1, 2, 3.

| ID | Eingang | Sollwert | Toleranz, Begründung |
|---|---|---|---|
| RF-M1 | $A=B=(\phi_{11},\phi_{21},\phi_{12})$, gleiche Labels | $M=I_3$; $\lvert\mathcal P\rvert=135$ | atol 1e-12 (Summen aus 135 Termen, Rundung ≈ 1e-15) |
| RF-M2 | B = $((2-3i)\phi_{12},\ e^{0{,}7i}\phi_{11},\ -4\phi_{21})$ gegen A wie RF-M1 | Permutationsmatrix $\begin{pmatrix}0&1&0\\0&0&1\\1&0&0\end{pmatrix}$ | atol 1e-12 |
| RF-M3 | A = $(\phi_{11},\phi_{21})$, B = $(\phi_{11}+0{,}5\phi_{21},\ \phi_{21})$ | $\begin{pmatrix}0{,}8&0\\0{,}2&1\end{pmatrix}$ ($1/1{,}25$ und $0{,}25/1{,}25$) | atol 1e-12 |
| RF-M4 | $a=(1,\dots,1)\in\mathbb C^{40}$; $b$ mit Faktor $i$ auf Einträgen 21 bis 40; zweiter Fall $b=e^{1{,}1i}a$ | 0,5; 1 | atol 1e-12 |
| RF-M5 | $v=(1,i)/\sqrt2$: MAC$(v,v)$; MAC$(v,\bar v)$; zum Vergleich die transponierte Zählerform | 1; 0 (zum Vergleich: die falsche transponierte Zählerform liefert für $(v,v)$ 0, die Implementierung muss 1 liefern) | atol 1e-14; prüft hermitesch statt transponiert und die Konjugationsfalle |
| RF-M6a | A: Labels (10, 20, 30, 40) Werte (1, 2, 3, 4); B: Labels (40, 30, 20, 10) Werte $e^{i\pi/3}(4,3,2,1)$ | Zuordnung über Label: MAC = 1, $\lvert\mathcal P\rvert=4$. Zuordnung über Index (falsch): 0,4444 | atol 1e-12; Label statt Reihenfolge |
| RF-M6b | A Labels (10, 20, 30, 40) Werte (1, 2, 3, 4); B Labels (10, 20, 30, 50) Werte (1, 2, 3, −7) | gemeinsam {10, 20, 30}: MAC = 1, $\lvert\mathcal P\rvert=3$; ohne Partner A: {40}, B: {50} | atol 1e-12, Zählung exakt |
| RF-M6c | A = (1, 1, 1, 1), B = (1, 1, 1, −1), Labels gleich; Fall d) Punkt 4 in B ungültig | c) 0,25; d) 1, $\lvert\mathcal P\rvert=3$ | atol 1e-12; zeigt die Abhängigkeit von der Punktmenge |
| RF-M7a | A mit NaN in Punkt 3 (Label 30), B ohne NaN | Punkt 3 entfällt, $\lvert\mathcal P\rvert=3$, MAC = 1, `n_ausgeschlossen` = 1 | atol 1e-12 |
| RF-M7b | keine gemeinsamen Labels | Matrix NaN, Hinweis „keine zugeordneten Punkte“, $\lvert\mathcal P\rvert=0$ | exakt |
| RF-M7c | Nullvektor; $N=1$ | NaN; NaN mit `zu_wenige_punkte` (rohe Formel liefert 1) | exakt |
| RF-M7d | Mode in Zeile 2 fehlt in A | Zeile 2 der Matrix NaN, übrige Elemente unverändert, Diagonale der vorhandenen Moden eindeutig | exakt |
| RF-M8 | 3D: $a=(0{,}3\phi_{21},0{,}2\phi_{11},\phi_{11})$, $b=(0{,}1\phi_{21},0{,}05i\phi_{11},\phi_{11})$: MAC vor und nach **gemeinsamer** Drehung um z (10°); $a$ gegen $R a$ ohne und mit Rückdrehung $R^\mathsf{T}$ | Differenz ≤ 1e-12 (Wert 0,92734622528); 0,9965074935 bzw. 1 (FG-03 RF-V2c); Referenz RF-V1b = 0,9876543210 | rtol 1e-9 bzw. atol 1e-12 |
| RF-M9 (statistisch) | zufällige komplexe Vektoren $N\in\{3,9,27,135,405\}$, 20 000 Paare, `default_rng(20261209)` | Mittelwert MAC $=1/N$: 0,3333; 0,1111; 0,03704; 0,007407; 0,002469 (beobachtet 0,33333; 0,11043; 0,03690; 0,00737; 0,00248) | rtol 0,03; Standardfehler $\sigma/\sqrt{20000}$ ≤ 0,0017 |
| RF-M10 (statistisch) | $a=\phi_{11}$ ($N=135$), $b=a+n$, Rauschen bei SNR 20 dB und 30 dB, 4000 Wiederholungen, `default_rng(20261209)` | $1-\overline{\mathrm{MAC}}=(N-1)/(N\cdot\mathrm{SNR})$ = 9,93e-3 bzw. 9,93e-4 (beobachtet 9,82e-3; 9,90e-4) | rtol 0,03 bei 20 dB, 0,01 bei 30 dB; bei 10 dB gilt die Näherung nicht (9 % Abweichung) |
| RF-K1 | Frequenzen A (100,0; 150,2; 260,5), B (100,3; 149,9; 261,4; 300,0), C (100,1; 260,0; 300,4) Hz; $\Delta f_\mathrm{tol}=1{,}5$ Hz | Zeilen: 1 {A0, B0, C0}; 2 {A1, B1}; 3 {A2, B2, C1}; 4 {B3, C2}; Repräsentanten 100,0; 150,2; 260,5; 300,0 Hz | exakt |
| RF-K2 | A (100,0), B (100,5; 101,0), Toleranz 1,5 | Zeile 1 {A0, B0}, Zeile 2 {B1}: keine Doppelbelegung | exakt |
| RF-K3 | A ohne Spitzen, B (100,0); B ohne Spitzen, A (100,0) | Zeile {B0} bzw. {A0}, Lücken „–“, keine Ausnahme | exakt |
| RF-K4 | A (100,0), B (101,5) bzw. (101,5001), Toleranz 1,5 | gepaart bzw. zwei Zeilen (Gleichheit zählt) | exakt; Gleitpunktgrenze beachten (Werte exakt darstellbar wählen) |
| RF-K5 | A (100,0), B (101,0), C (102,2), Toleranz 1,5; zweitens Bezug B: (101,0), (100,0), (102,2) | Bezug A: Zeile {A0, B0}, Zeile {C0}; Bezug B: eine Zeile {B0, A0, C0} (Reihenfolgeabhängigkeit der Kette) | exakt; dokumentiert, nicht beseitigt |
| RF-K6 | A (100,0), B (102,0), C (103,4), Toleranz 1,5 | A–B nicht gepaart (2,0 > 1,5); Zeile 1 {A0}, Zeile 2 {B0, C0} | exakt |
| RF-K7 | Zellwerte | jede Zelle stimmt **bitgleich** mit $f$, ζ, Band, Methode und Höhe des Einzelmessungsergebnisses überein; Methodenname je Zelle nicht leer | exakt (keine Neuberechnung) |
| RF-K8 | SDOF A ($f_n$ 100 Hz, ζ 0,005, Δf 1,5625, off 0), B (100 Hz, 0,005, Δf 1,5625, off 0,37) | ζ aus Stufe 1: 0,0065824 (A) und 0,010447 (B, `aufloesungsbegrenzt`); Amplitude 0,15915521 und 0,10583090 (m/s)/N; B-1: beide ζ = 0,005 (FG-03 RF-F1) → Methode einheitlich B-1, Hinweis zur Auflösung | rtol 1e-9; Werte aus FG-02 9.4 und FG-03 RF-F1 **übernommen, hier nicht neu gerechnet** |

## 6 Gültigkeit und Randfälle

**Gültigkeit.** (1) Linearität, Zeitinvarianz, Stationarität der Anregung (FG-02). (2) Der MAC der Spitzenformen beschreibt **Betriebsschwingformen**; er ersetzt keinen Modenvergleich bei dicht liegenden Moden (3.1). (3) A und B im selben Geometrie-KS bzw. mit Passpunkten verbunden. (4) Gleiche Phasenkonvention und Quelle (3.4). (5) Der MAC ist ohne Referenzsignal (keine Phase) nicht definiert. (6) Das Zufallsniveau $1/N$ begrenzt die Aussagekraft bei wenigen Punkten.

| Fall | Verhalten |
|---|---|
| NaN/Inf in einer Komponente eines Punkts | ganzer Punkt entfällt, Zählung ausgegeben |
| alle Punkte entfallen / leere Schnittmenge der Labels | Matrix NaN, Hinweis |
| Nullvektor einer Form | zugehörige Zeile/Spalte NaN |
| $\lvert\mathcal P_{XY}\rvert<2$ (Punkte, auch 3D; Änderungsvermerk 3.4) | NaN, `zu_wenige_punkte` |
| $N<m$ (Freiheitsgrade) bzw. $\lvert\mathcal P_{XY}\rvert<10$ Punkte (Vorschlag, einstellbar) | Hinweis `formen_abhaengig` bzw. Warnkennzeichen `wenige_punkte` |
| Nullvektor einer Form | zugehörige Zeile/Spalte NaN **mit Hinweis** (Code) |
| Mode nur in einer Messung | Zeile mit Lücke; Matrixzeile/-spalte NaN |
| doppelte Labels in einer Messung | `ValueError` mit Labelliste |
| keine Phase (`phase_gueltig` falsch) | MAC NaN, Hinweis |
| verschiedene $\mathcal C$ oder $s_c$ der Antwortkomponenten | MAC NaN, Hinweis (N7) |
| verschiedene Quelle (`cph`/`h1`) | nicht erlaubt: eine Quelle für alle |
| Kanalpaar fehlt in einer Messung | Spalte der Messung leer, Hinweis |
| verschiedene Frequenzachsen | Tabelle und MAC möglich (Spitzenlinie je Messung); FRF-Vergleich entfällt (FG-03 4.3) → Änderung gegenüber Code, N5 |
| 1D und 3D gemischt | 1D-MAC auf dem Kanalpaar, Hinweis |
| Spitze ohne B-1-Ergebnis | Methode −3-dB für **alle** Spalten der Zeile (3.7) |
| gleiche Frequenz zweier Spitzen in einer Messung | nicht möglich (Spitzen sind verschiedene Linien); Gleichstand beim Zuordnen: kleinerer Index |
| mehr als drei Messungen | nicht vorgesehen (R-075/R-076) |

## 7 Beobachtungen am vorhandenen Code (Stand 2026-12-09, **nicht** Teil der Aufgabe; für Umsetzung und Fachabnahme)

Gelesen in `software/src/ldv_automation/auswertung/vergleich.py`; nichts ausgeführt.

1. `mac()` (Z. 85) ist hermitesch (`np.vdot`) und skalierungs-/phaseninvariant: **entspricht 3.2**.
2. Es gibt **keine Kreuz-MAC-Matrix** über gewählte Moden; `vergleiche_messungen` liefert nur `mac` je **Spitzenpaar** (Vektor) und `auto_mac_a/b`. R-076 verlangt die Matrix → neu.
3. **Auto-MAC über alle gültigen Punkte je Messung** (`g_a`, `g_b`), der Kreuz-MAC über die Schnittmenge: Elemente nicht vergleichbar (3.4). Bei R-076 mit identischen Messungen kein Unterschied, bei verschiedenen Punktmengen schon.
4. **MAC nur bei gleichen Frequenzachsen**: Die Berechnung steht im `else`-Zweig von `if not gleich` (Hinweis „kein MAC“). MAC benötigt keine gemeinsame Achse (N5).
5. **Keine Prüfung** von `konjugieren`, `vorzeichen_kanal` und Quelle zwischen A und B (3.2 Nr. 6, 3.4).
6. NaN in einer Komponente macht den **gesamten** MAC NaN (`mac()` Z. 102, `na`/`nb` NaN); ausgeschlossen werden nur M6-ungültige Punkte. Das Verhalten nach 3.4 (Punkt entfällt) ist neu.
7. Zeilenbildung für drei Messungen, Tabelle, Mindestpunktkriterien: nicht vorhanden. $\Delta f_\mathrm{tol}$ nutzt $\Delta f$ von A (`df = a.daten.delta_f_hz`, Z. 1035): bei zwei verschiedenen Auflösungen asymmetrisch (N1).
8. Ort-Plausibilität bei Labelzuordnung: `Zuordnung.abstand_m` existiert, wird aber nicht bewertet.

## 8 Entscheidungen und offene Fragen

**Blockierend (Inhalt der Spalte „Amplitude“):**

- **B1 – Was ist „Amplitude je Mode“ (R-075)?** Optionen: (a) Höhe $\hat y$ der Spitze im Betragsmittel $\lvert H_1\rvert$ aller gültigen Punkte (liegt aus Stufe 1 vor; Einheit (m/s)/N; hängt von Punktmenge und Auflösung ab); (b) $\lvert H_1\rvert$ an einem wählbaren **gemeinsamen** Punkt (z. B. Antriebspunkt; unabhängig von der Punktmenge, aber ein Label muss gewählt werden); (c) betragsgrößter $\lvert\phi\rvert$ über die Punkte; (d) quadratisches Mittel von $\lvert\phi\rvert$ über $\mathcal P_{XY}$. *Empfehlung:* (a) mit Punktzahl und Hinweis bei verschiedenen Punktmengen/Auflösungen, weil ohne neue Rechnung belegbar (FG-02 3.9); (b) als spätere Option. *Auswirkung:* Inhalt der Spalte und die Vergleichbarkeit der Zahlen zwischen den Messungen.

**Nicht blockierend (Annahme bis zur Klärung):**

- **N1 – $\Delta f_\mathrm{tol}$ der Modenzuordnung.** *Annahme:* $2\Delta f$ wie FG-03 4.2, einstellbar; bei verschiedener Auflösung der größere $\Delta f$ (Code nimmt $\Delta f$ von A). Ein relatives Kriterium (z. B. Prozent der Frequenz) ist ohne Beleg nicht festgelegt (ECSS nennt 3 bis 10 % nur als nicht normative Beispiele für Test-Analyse-Korrelation **[L-m]**).
- **N2 – Dämpfungsmethode je Tabelle einheitlich** (3.7) statt je Zelle die beste verfügbare. *Annahme:* einheitlich.
- **N3 – Mindestanzahl gemeinsamer Punkte.** *Annahme:* harte Grenze $N<2$; Warnkennzeichen bei $N<10$ (einstellbar), nicht belegt. Zahlenwert 10 ist eine Entscheidung des Nutzers.
- **N4 – Kohärenzmaske beim MAC.** *Annahme:* keine Maske (wie Code); Zahl der Punkte mit $\gamma^2<\gamma^2_\mathrm{min}$ an der Spitzenlinie als Information.
- **N5 – MAC bei verschiedenen Frequenzachsen zulassen** (ändert den Code und den Kopf von FG-03 Abschnitt 4: „nur Spitzen verglichen“; 4.4 selbst nennt keine Achsenbedingung). *Annahme:* zulassen, weil jede Form an der eigenen Spitzenlinie liegt.
- **N6 – Drei Messungen:** Pflicht (A,B) und (A,C), (B,C) optional; Bezug = erste Spalte. *Annahme:* so.
- **N7 – Verschiedene Phasenkonvention ($\mathcal C$, $s_c$).** *Annahme:* MAC NaN mit Hinweis (fail-closed wie ADR-031); Alternative: Wert mit Warnung. Auswirkung: sonst scheinbar „verschiedene“ Formen.
- **N8 – Ort-Plausibilität bei Labelzuordnung** als Hinweis (3.4). *Annahme:* ja, ohne Ausschluss.

## 9 Quellen

| Quelle | Prüfstand | Verwendet für |
|---|---|---|
| FG-02 (2.4, 3.6, 3.9, 9.4), FG-03 (3, 4.1 bis 4.4, 6, 9.2), FG-04 Nachtrag 1 | Repo | Konventionen, Spitzen, ζ, Zuordnung, Formen, Referenzfälle |
| ECSS-E-ST-32-11C, Modal survey assessment (`ecss2008modalsurvey`): 3.2.26 (S. 15), 3.2.3 (S. 10), 5.7.1 (S. 44/45), 5.8 (S. 47 bis 49) | **über Literaturnotiz** `2026-12-02_AW-R1_auswertungen-industrie-vorschlaege.md` N2 (Volltext dort gelesen), von mir **nicht** gegengelesen; kein PDF in `Input/literatur/` | MAC für reelle Formen, AutoMAC, Hinweis zur Orthogonalität, nicht normative Beispielwerte |
| Polytec SM 9-38 (MAC-Beispiel „0,9“) über W1 | Herstellerangabe, wie FG-03 | Interpretation, keine Schwelle |
| Allemang/Brown 1982 (`allemang1982mac`), Allemang 2003 (`allemang2003mac`) | **metadaten**, nicht gelesen | Ursprung und Missbrauch des MAC: **nicht belegt**, hier nur eigene Herleitung |
| hermitesche Form für komplexe Formen, Zufallsniveau $1/N$, Rauschformel | **Quelle fehlt**, eigene Herleitung [A] und numerische Prüfung [N] | 3.2, 3.4 |

## 10 Offene Punkte

1. B1 (blockierend) und N1 bis N8 (Abschnitt 8).
2. Rechercheauftrag **R1:** Volltext Allemang 2003 (`allemang2003mac`) bzw. Allemang/Brown 1982: komplexe (hermitesche) Form, Verhalten bei komplexen Formen, Missbrauchsfälle, Zufallsniveau; Seitenangaben. Zusätzlich ECSS-E-ST-32-11C 3.2.26 und 5.7.1 gegen das PDF prüfen (Nutzer legt es nach `Input/literatur/`).
3. FG-03 Kopf von Abschnitt 4 und 4.4 nach Entscheidung N5 anpassen (Nachtrag), ebenso 4.4 um die Kreuz-MAC-Matrix ergänzen.
4. Nicht geprüft: Verhalten am Gerät/der Beispieldatei (keine Rechnung an `20261012_ref_Mitte.svd`); die Zahlenwerte sind synthetisch.

## Anhang: Prüfskript

Ausgeführt mit `python3 -I` (nur numpy 2.5.3, Ausgabe oben in Abschnitt 5 eingetragen). Datei im Scratchpad: `/tmp/claude-0/s/873903320685/scratchpad/fg05_pruef.py`.

```python
"""Pruefskript FG-05 (R-075, R-076): Sollwerte nachrechnen. Nur numpy."""
import math
import numpy as np


def mac(a, b):
    a = np.ravel(np.asarray(a, complex)); b = np.ravel(np.asarray(b, complex))
    na = np.vdot(a, a).real; nb = np.vdot(b, b).real
    if not (na > 0 and nb > 0):
        return math.nan
    return abs(np.vdot(a, b)) ** 2 / (na * nb)


def mac_transp(a, b):  # nicht konjugierte Zaehlerform (nur fuer reelle Vektoren richtig)
    a = np.ravel(np.asarray(a, complex)); b = np.ravel(np.asarray(b, complex))
    return abs(a @ b) ** 2 / (np.vdot(a, a).real * np.vdot(b, b).real)


def kreuz_mac(formen_a, formen_b, labels_a, labels_b, gueltig_a=None, gueltig_b=None):
    """Kreuz-MAC auf der gemeinsamen Punktmenge. formen_*: Liste (P, c) komplex je Mode, None = Mode fehlt."""
    la = list(labels_a); lb = list(labels_b)
    ga = np.ones(len(la), bool) if gueltig_a is None else np.asarray(gueltig_a)
    gb = np.ones(len(lb), bool) if gueltig_b is None else np.asarray(gueltig_b)
    ib = {l: j for j, l in enumerate(lb)}
    paare = [(i, ib[l]) for i, l in enumerate(la) if l in ib and ga[i] and gb[ib[l]]]
    # nicht endliche Komponenten in irgendeinem gewaehlten Mode -> Punkt entfaellt
    ok = []
    for i, j in paare:
        fin = all(np.all(np.isfinite(f[i])) for f in formen_a if f is not None) and \
              all(np.all(np.isfinite(f[j])) for f in formen_b if f is not None)
        if fin:
            ok.append((i, j))
    m = np.full((len(formen_a), len(formen_b)), np.nan)
    if not ok:
        return m, 0
    ia = [i for i, _ in ok]; jb = [j for _, j in ok]
    for r, fa in enumerate(formen_a):
        for c, fb in enumerate(formen_b):
            if fa is None or fb is None:
                continue
            m[r, c] = mac(np.asarray(fa)[ia], np.asarray(fb)[jb])
    return m, len(ok)


# ---------- Raster 9 x 15, wie FG-03 9.2 ----------
d = 0.029; Lx = 8 * d; Ly = 14 * d
xs, ys = np.meshgrid(np.arange(9) * d, np.arange(15) * d, indexing="ij")
x = xs.ravel(); y = ys.ravel()
def phi(m, n):
    return np.sin(m * np.pi * (x + d) / (Lx + 2 * d)) * np.sin(n * np.pi * (y + d) / (Ly + 2 * d))
p11, p21, p12 = phi(1, 1), phi(2, 1), phi(1, 2)
lab = np.arange(1, 136)
print("norm gleich:", np.vdot(p11, p11), np.vdot(p21, p21), np.vdot(p12, p12))
f3 = [p11.astype(complex)[:, None], p21.astype(complex)[:, None], p12.astype(complex)[:, None]]

# RF-M1 identische Messungen
m1, n1 = kreuz_mac(f3, f3, lab, lab)
print("RF-M1 N_gem =", n1); print(np.round(m1, 15)); assert np.allclose(m1, np.eye(3), atol=1e-12)

# RF-M2 skaliert, phasenverschoben, permutiert
fb = [(2 - 3j) * f3[2], np.exp(1j * 0.7) * f3[0], -4.0 * f3[1]]
m2, _ = kreuz_mac(f3, fb, lab, lab); print("RF-M2\n", np.round(m2, 12))
P = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]]); assert np.allclose(m2, P, atol=1e-12)

# RF-M3 Mischung
fb = [(p11 + 0.5 * p21).astype(complex)[:, None], p21.astype(complex)[:, None]]
m3, _ = kreuz_mac(f3[:2], fb, lab, lab); print("RF-M3\n", m3)
# analytisch: B1 = p11+0.5p21 -> MAC(p11,B1)=1/1.25=0.8; MAC(p21,B1)=0.25/1.25=0.2; B2=p21
assert np.allclose(m3, [[0.8, 0.0], [0.2, 1.0]], atol=1e-12)

# RF-M4 punktabhaengige Phase: halb 1, halb i -> 1/2 ; globale Phase -> 1
N = 40
a = np.ones(N, complex); b = a.copy(); b[N // 2:] = 1j
print("RF-M4a", mac(a, b), " globale Phase", mac(a, np.exp(1j * 1.1) * a))
assert abs(mac(a, b) - 0.5) < 1e-14

# RF-M5 Hermitesch vs. transponiert; Konjugationskonvention
v = np.array([1, 1j]) / math.sqrt(2)
print("RF-M5 MAC_H(v,v)=", mac(v, v), " MAC_T(v,v)=", mac_transp(v, v), " MAC_H(v, conj v)=", mac(v, np.conj(v)))
assert abs(mac(v, v) - 1) < 1e-15 and abs(mac_transp(v, v)) < 1e-15 and abs(mac(v, np.conj(v))) < 1e-15

# RF-M6 Label-Zuordnung, gemeinsame Punkte
la = [10, 20, 30, 40]; va = np.array([1, 2, 3, 4], complex)[:, None]
lb = [40, 30, 20, 10]; vb = np.exp(1j * math.pi / 3) * np.array([4, 3, 2, 1], complex)[:, None]
m6, n6 = kreuz_mac([va], [vb], la, lb); print("RF-M6a", m6, n6, " ohne Label (Indexreihenfolge):", mac(va, vb))
assert abs(m6[0, 0] - 1) < 1e-14 and abs(mac(va, vb) - 400 / 900) < 1e-14
# B ohne Label 40 und mit Label 50: gemeinsame Menge {10,20,30}
lb2 = [10, 20, 30, 50]; vb2 = np.array([1, 2, 3, -7], complex)[:, None]
m6b, n6b = kreuz_mac([va], [vb2], la, lb2); print("RF-M6b", m6b, n6b)
assert n6b == 3 and abs(m6b[0, 0] - 1) < 1e-14
# alle vier Punkte gemeinsam, B = (1,1,1,-1) vs A = (1,1,1,1): 0.25 ; auf {1,2,3}: 1
m6c, n6c = kreuz_mac([np.ones((4, 1), complex)], [np.array([1, 1, 1, -1], complex)[:, None]], la, la)
m6d, n6d = kreuz_mac([np.ones((4, 1), complex)], [np.array([1, 1, 1, -1], complex)[:, None]], la, la,
                     gueltig_b=[True, True, True, False])
print("RF-M6c", m6c, n6c, " RF-M6d", m6d, n6d); assert abs(m6c[0, 0] - 0.25) < 1e-15 and abs(m6d[0, 0] - 1) < 1e-15

# RF-M7 Randfaelle
fa = [np.array([1, 2, np.nan, 4], complex)[:, None]]
m7a, n7a = kreuz_mac(fa, [np.array([1, 2, 3, 4], complex)[:, None]], la, la)
print("RF-M7a NaN-Punkt entfaellt:", m7a, n7a); assert n7a == 3 and abs(m7a[0, 0] - 1) < 1e-15
m7b, n7b = kreuz_mac([np.ones((4, 1), complex)], [np.ones((4, 1), complex)], la, [1, 2, 3, 4])
print("RF-M7b keine gemeinsamen:", m7b, n7b); assert n7b == 0 and np.isnan(m7b).all()
print("RF-M7c Nullvektor:", mac(np.zeros(4), np.ones(4)))
m7d, _ = kreuz_mac([np.ones((4, 1), complex), None], [np.ones((4, 1), complex), np.ones((4, 1), complex)], la, la)
print("RF-M7d fehlende Mode:\n", m7d)
# N=1 -> immer 1
print("RF-M7e N=1:", mac([1 + 2j], [3 - 1j]))

# ---------- 3D: Rotation beider Formen veraendert MAC nicht ----------
def rotz(g):
    c, s = math.cos(g), math.sin(g); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
va3 = np.stack([0.3 * p21, 0.2 * p11, p11], 1).astype(complex)
vb3 = np.stack([0.1 * p21, 0.05j * p11, p11], 1).astype(complex)
R = rotz(math.radians(10))
print("RF-M8 vor/nach gemeinsamer Drehung:", mac(va3, vb3), mac(va3 @ R.T, vb3 @ R.T))
print("RF-M8 relative Drehung 10 Grad (V2c):", mac(va3, va3 @ R.T), " zurueckgedreht:", mac(va3, (va3 @ R.T) @ R))
# RF-V1b
t = np.stack([0.1 * p21, 0.05j * p11, p11], 1); u = np.stack([0 * p11, 0 * p11, p11], 1)
print("RF-V1b", mac(t, u))

# ---------- Zufallsniveau 1/N ----------
rng = np.random.default_rng(20261209)
for Nd in (3, 9, 27, 135, 405):
    a = rng.standard_normal((20000, Nd)) + 1j * rng.standard_normal((20000, Nd))
    b = rng.standard_normal((20000, Nd)) + 1j * rng.standard_normal((20000, Nd))
    mm = np.abs(np.sum(np.conj(a) * b, 1)) ** 2 / (np.sum(abs(a) ** 2, 1) * np.sum(abs(b) ** 2, 1))
    print(f"RF-M9 N={Nd}: Mittel MAC={mm.mean():.5f}  1/N={1/Nd:.5f}  sd={mm.std():.5f}")

# ---------- Rauschen: 1 - MAC = (N-1)/(N*SNR) ----------
rng = np.random.default_rng(20261209)
Nd = 135; a = p11.astype(complex)
snr = np.mean(abs(a) ** 2) / 1.0
for snr_db in (10, 20, 30):
    s2 = np.mean(abs(a) ** 2) / 10 ** (snr_db / 10)
    w = []
    for _ in range(4000):
        n = math.sqrt(s2 / 2) * (rng.standard_normal(Nd) + 1j * rng.standard_normal(Nd))
        w.append(mac(a, a + n))
    soll = (Nd - 1) / Nd / 10 ** (snr_db / 10)
    print(f"RF-M10 SNR {snr_db} dB: 1-MAC MC={1-np.mean(w):.3e}  Soll (N-1)/(N SNR)={soll:.3e}  Verh={ (1-np.mean(w))/soll:.3f}")

# ---------- Zeilenzuordnung (Modenzuordnung ueber Frequenznaehe) ----------
def zeilen(freqs, tol):
    """freqs: Liste je Messung (Reihenfolge = Spaltenreihenfolge, erste = Bezug) von Frequenzlisten.
    Rueckgabe: Zeilen als Liste von Dict {messung: spitzenindex}, nach Repraesentant sortiert."""
    rows = [{0: s} for s in range(len(freqs[0]))]
    rep = [freqs[0][s] for s in range(len(freqs[0]))]
    for x in range(1, len(freqs)):
        fx = np.asarray(freqs[x], float)
        fr = np.asarray(rep, float)
        belegt = set()
        if fx.size and fr.size:
            nn_x = [int(np.argmin(abs(fr - f))) for f in fx]          # Spitze -> Zeile
            nn_r = [int(np.argmin(abs(fx - r))) for r in fr]          # Zeile -> Spitze
            for s, r in enumerate(nn_x):
                if nn_r[r] == s and abs(fx[s] - fr[r]) <= tol:
                    rows[r][x] = s; belegt.add(s)
        for s in range(fx.size):
            if s not in belegt:
                rows.append({x: s}); rep.append(float(fx[s]))
    order = sorted(range(len(rows)), key=lambda i: (rep[i], i))
    return [rows[i] for i in order], [rep[i] for i in order]

fA = [100.0, 150.2, 260.5]; fB = [100.3, 149.9, 261.4, 300.0]; fC = [100.1, 260.0, 300.4]
r, rep = zeilen([fA, fB, fC], 1.5)
print("RF-K1 Zeilen:", r, rep)
assert r == [{0: 0, 1: 0, 2: 0}, {0: 1, 1: 1}, {0: 2, 1: 2, 2: 1}, {1: 3, 2: 2}]
r, rep = zeilen([[100.0], [100.5, 101.0]], 1.5); print("RF-K2 Doppelbelegung:", r, rep)
assert r == [{0: 0, 1: 0}, {1: 1}]
r, rep = zeilen([[], [100.0]], 1.5); print("RF-K3 Bezug ohne Spitzen:", r)
r, rep = zeilen([[100.0], []], 1.5); print("RF-K3b B ohne Spitzen:", r)
# Grenzfall exakt auf Toleranz und knapp darueber
print("RF-K4 auf Toleranz:", zeilen([[100.0], [101.5]], 1.5)[0], " knapp darueber:", zeilen([[100.0], [101.5001]], 1.5)[0])
# Reihenfolgeabhaengigkeit bei Ketten (Bezug = erste Messung)
r1, _ = zeilen([[100.0], [101.0], [102.2]], 1.5)
r2, _ = zeilen([[101.0], [100.0], [102.2]], 1.5)
print("RF-K5 Bezug A:", r1, " Bezug B:", r2)
assert r1 == [{0: 0, 1: 0}, {2: 0}] and r2 == [{0: 0, 1: 0, 2: 0}]
# Zeilen mit Messung C die A nicht erreicht aber B
r, rep = zeilen([[100.0], [102.0], [103.4]], 1.5); print("RF-K6 Kette:", r, rep)
```
