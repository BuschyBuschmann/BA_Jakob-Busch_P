<!-- Fachgrundlage FG-09: Qualitäts- und Konsistenzmaße (R-079). Paket FINAL-FG09, strukturdynamik-experte, Stand 2026-12-29. -->

> **Status: Grundlage der Umsetzung.** Der Nutzer hat R-079 am 2026-12-29 zur Umsetzung gewählt und den Gesamtplan ohne weitere Zwischenfragen freigegeben; der Inhalt dieses Dokuments ist vom Nutzer noch nicht gesichtet. Nichts ist am Gerät geprüft.
> Kennzeichen: **[A]** eigene Herleitung · **[N]** numerisch nachgerechnet (Anhang) · **[D]** an `Input/20261012_ref_Mitte.svd` oder am Code geprüft (Stand 46ed9b9) · **[Q-N]** Quelle nur über eine Literaturnotiz im Repo, von mir nicht am Original gelesen · **[L-m]** nur Metadaten, Volltext nicht gelesen, kein Beleg.

# FG-09 – Qualitäts- und Konsistenzmaße (R-079)

## 1 Zweck und Umfang

R-079 (Kann): „Kohärenzkarte über die Punkte, Prüfung der Antriebspunkte, AutoMAC, Phasenkollinearität, jeweils nur ausgegeben.“ Akzeptanz: für eine Messdatei mindestens eines der Maße je Punktmenge; der Umfang wird hier festgelegt.

| Maß | Ergebnis | Neu oder Bündelung |
|---|---|---|
| 1 Kohärenzkarte | $\gamma^2$ je Punkt an der gewählten Linie, wahlweise je Band | 1D-Wert an der Linie vorhanden (`frf.kohaerenz`); **neu:** 3D-Wert, Bandkennwerte, Zusammenfassung |
| 2 Antriebspunkt | Vorzeichenanteil $r$, Einheitlichkeit $u$, Streuung $d_p$ der Antriebspunkt-FRF über den Scan | $r$ ist P-08 (Bündelung); $u$ ist nur eine Umrechnung von $r$; **neu:** $d_p$ |
| 3 AutoMAC | Matrix über die Spitzen **einer** Messung | Rechenkern vorhanden (`vergleich.auto_mac`, bisher nur im Zwei-Messungs-Vergleich); **neu:** Ausgabe für eine Datei, größtes Nebenelement |
| 4 Phasenkollinearität | $C$ und $\delta$ je Schwingform | **neu**, rechenbar mit `vergleich.mac` |

**Kein Maß hat einen Grenzwert oder ein Bestanden-Urteil.** Es liegt keine belegte Schwelle vor.

**Was die Daten sind.** Die Formen sind **Betriebsschwingformen** (Antwort bei einer Frequenz und einer Anregung), keine identifizierten Eigenformen. AutoMAC und $C$ bewerten deshalb die gemessene Antwort an der Linie, nicht die Güte einer Modenidentifikation. Abschnitt 5 zeigt, dass beide Werte bei fehlerfreien Daten allein durch Nachbarmoden weit vom Idealwert abweichen.

## 2 Konventionen und gemeinsame Regeln

- Wie FG-02 Abschnitt 2: Zeitabhängigkeit $e^{+i\omega t}$, einseitige Spitzenwertspektren, $\mathrm{CP}_{ab}=\langle\hat A\hat B^*\rangle$ (a Antwort, b Referenz), $\mathrm{AP}_a=\langle\lvert\hat A\rvert^2\rangle$, $H_1=\mathrm{CP}_{ab}/\mathrm{AP}_b$. SI-Einheiten, Winkel intern in rad, Anzeige in Grad. Alle vier Maße sind dimensionslos bis auf $\delta$ (rad).
- **Schwingform** $\phi$: gestapelter Vektor $\hat v_{pc}$ an der Spitzenlinie $k$ über gültige Punkte p und Komponenten c, Länge $N$ ($3P$ bei 3D, $P$ bei 1D), aus `vergleich.amplituden(...)`; `quelle="cph"` in m/s (Voreinstellung) oder `"h1"` in (m/s)/N. Quelle und 1D/3D mit ausgeben.
- **Gültige Punkte:** `Paardaten.gueltig` (M6, Regel FG-08 4.2). Overrange, „Ungültig“, „Nicht gemessen“ usw. sind damit **ganz** ausgeschlossen; sie zählen in keiner Kennzahl, bleiben aber in der Karte sichtbar und gekennzeichnet. Es gibt kein Overrange-Kennzeichen je Linie.
- **Nicht endliche Werte:** Ein Punkt mit einer nicht endlichen Komponente scheidet als ganzer Punkt aus (FG-05 3.3); Ausnahme $d_p$, siehe 3.2 c. Für die Matrix (Maß 3) gilt eine Punktmenge für alle Formen. Die Zahl der ausgeschlossenen Punkte wird ausgegeben.
- **Gewichte:** alle Punkte gleich, keine Flächen- und keine Kohärenzgewichtung (FG-02 3.5, FG-05 N4). Doppelt gemessene Orte zählen doppelt. In AutoMAC und $C$ geht jeder Freiheitsgrad über $\lvert\hat v\rvert^2$ ein; Punkte nahe Knotenlinien wirken deshalb von selbst kaum.
- **Keine Kohärenzmaske** bei 3 und 4 (sonst wechselt die Punktmenge je Mode); ausgegeben wird die Zahl der Punkte mit $\gamma^2<\gamma^2_\mathrm{min}$ an der Linie. Abweichung vom Bewertungspapier AW-F1 3.3 d), das dort maskieren wollte.

## 3 Definitionen

### 3.1 Kohärenzkarte

**1D** (Kanalpaar a/b): $\gamma^2_{pk}$ = `frf.kohaerenz` (FG-02 3.3), unverändert.

**3D** [A]: kohärenter Anteil der gesamten Antwortleistung des Punkts, $c\in\{X,Y,Z\}$, gemeinsame Referenz b:
$$\gamma^2_{\mathrm{3D},pk}=\frac{\sum_c\lvert\mathrm{CP}_{cb,pk}\rvert^2}{\mathrm{AP}_{b,pk}\sum_c\mathrm{AP}_{c,pk}}=\frac{\sum_c\gamma^2_{cb,pk}\,\mathrm{AP}_{c,pk}}{\sum_c\mathrm{AP}_{c,pk}}\in[0,1].$$
- Leistungsgewichtetes Mittel der drei Einzelkohärenzen, **kein** arithmetisches Mittel. Komponenten ohne Bewegung zählen kaum.
- Unabhängig von einer gemeinsamen Drehung der Komponenten (Zähler: Quadratnorm eines Vektors, Nenner: Spur einer Matrix), also von M12, sowie von Kanalvorzeichen (M8) und Konjugation (M1). Rohfelder `daten.cp`, `daten.ap` genügen.
- Es ist eine eigene Größe, kein PSV-Wert. Nur wenn alle drei Paare zur selben Referenz vorliegen; sonst 1D mit Angabe des Paars. Der 3D-Wert ersetzt den 1D-Wert nicht: Er kann größer oder kleiner sein.

**Karte an der Linie** (Hauptausgabe): $\gamma^2$ an derselben Linie $k^\ast$ wie die Schwingform (`waehle_linie`).

**Bandkennwerte** (wahlweise, Bandregel `band_linien`, FG-02 3.8), je Punkt über die endlichen Linien des Bands: Median $\tilde\gamma^2_p$ und Anteil $q_p=\#\{\gamma^2_{pk}\ge\gamma^2_\mathrm{min}\}/\#\{\gamma^2_{pk}\text{ endlich}\}$ mit $\gamma^2_\mathrm{min}$ = `schwellen.kohaerenz_min` (0,9; einstellbar, bestehende Maske, kein Urteil).

**Zusammenfassung über die gültigen Punkte:** Minimum mit Label, Median, Anzahl mit $\gamma^2<\gamma^2_\mathrm{min}$, Anzahl nicht bestimmbar, Anzahl ungültig.

**Zufallsniveau und Verzerrung** [A, N]. Ist die Antwort nur Gaußsches Rauschen, gilt $E[\hat\gamma^2]=1/n_d$, für 1D **und** 3D. Herleitung: Mit den Blockvektoren $x$ (Referenz) und $y_c$ ist $\sum_c\lvert x^\mathsf Hy_c\rvert^2/(\lVert x\rVert^2\sum_c\lVert y_c\rVert^2)$; für eine von $y$ unabhängige isotrope Richtung ist $E\lvert x^\mathsf Hy_c\rvert^2/\lVert x\rVert^2=\lVert y_c\rVert^2/n_d$. Das 95-%-Quantil $1-0{,}05^{1/(n_d-1)}$ (FG-02 3.4) gilt nur für 1D; bei 3D liegt es tiefer. Mit Signal bleibt $\hat\gamma^2$ nach oben verzerrt, z. B. +0,041 bei wahrem 0,5 und +0,002 bei wahrem 0,9 (je $n_d=7$) [N]. Da $n_d$ je Punkt verschieden sein kann (Beispieldatei 7 bis 25 [D]), $1/n_d$ je Punkt mitführen (NaN bei unbekanntem $n_d$).

**Grenzen.** (i) Niedriges $\gamma^2$ an Knotenlinien und Antiresonanzen ist zu erwarten (wenig Signal gegen Rauschen), kein Beleg für einen Messfehler; Karte immer neben $\lvert\hat v\rvert$ lesen. (ii) $\gamma^2\approx1$ belegt keine richtige Messung: Vorzeichen-, Skalierungs- und in jedem Block gleiche Fehler (periodische Anregung) senken $\gamma^2$ nicht. (iii) Bei Signal Enhancement ist die Mittelung gewichtet; Wirkung auf $1/n_d$ nicht untersucht. (iv) Ein Bandmedian über Resonanzen und Antiresonanzen mischt beide Fälle.

### 3.2 Antriebspunkt

Eingang: Paar Ref2/Ref1 (Beschleunigung/Kraft am Impedanzkopf), $A_{pk}=H_{1,pk}$ in $(\mathrm{m/s^2})/\mathrm N=1/\mathrm{kg}$, $Y=A/(i\omega)$ in (m/s)/N. Konfiguration wie P-08 (`P08_ANTRIEBSPUNKT`). Das Paar ist in der Beispieldatei vorhanden [D]. p nummeriert hier den **Scanpunkt, während dessen gemessen wurde**; der Antriebspunkt selbst ist immer derselbe.

**(a) Vorzeichenanteil $r$ (= P-08, übernommen).** Anteil der Werte $(p,k)$ mit $\mathrm{Re}\{Y_{pk}\}\ge0$ unter $\gamma^2\ge0{,}9$, über alle gültigen Punkte zusammen, `p08_passivitaet(...).wert`. Für ein passives System am selben Punkt in derselben Richtung gilt $\mathrm{Re}\{Y\}\ge0$ [A, FG-02 4].

**(b) Einheitlichkeit $u=\max(r,\,1-r)\in[0{,}5;\,1]$** [A]. Nur eine Umrechnung von $r$, aber unabhängig von der **ungeklärten relativen Polarität** Ref1/Ref2 (M8): Ein Vorzeichenwechsel macht aus $r$ den Wert $1-r$. $u=1$ heißt: Das Vorzeichen von $\mathrm{Re}\{Y\}$ wechselt nie, wie es ein Antriebspunkt verlangt. Es ist eine **notwendige, keine hinreichende** Bedingung. Zufällige Phase ergibt $u\approx0{,}5$. Bei ausschließlicher Ausgabe von $u$ ginge der Hinweis auf die Polarität verloren, deshalb immer $r$ **und** $u$.

**(c) Streuung über den Scan** [A], neu. Die Antriebspunkt-FRF hängt nicht von der Laserposition ab; ein Scan mit $P$ Punkten misst sie $P$-mal. Linienmenge $\mathcal K$ = Linien des Bands, deren arithmetisches Punktmittel von $\gamma^2$ (Ref2/Ref1) $\ge0{,}9$ ist (Regel wie P-09, für alle Punkte gleich):
$$\bar A_k=\frac1P\sum_pA_{pk},\qquad d_p=\sqrt{\frac{\sum_{k\in\mathcal K}\lvert A_{pk}-\bar A_k\rvert^2}{\sum_{k\in\mathcal K}\lvert\bar A_k\rvert^2}}\ \ [1].$$
$d_p$ ist unabhängig von M8, M1 und der Einheit. Daneben der Wert, den allein der Zufallsfehler erwarten lässt (aus FG-02 3.4: Real- und Imaginärteil je $\lvert H\rvert^2(1-\gamma^2)/(2\gamma^2n_d)$):
$$d^\mathrm{zuf}_p=\sqrt{\Big(1-\frac1P\Big)\frac{\sum_{k\in\mathcal K}\lvert\bar A_k\rvert^2\,\dfrac{1-\gamma^2_{pk}}{\gamma^2_{pk}\,n_{d,p}}}{\sum_{k\in\mathcal K}\lvert\bar A_k\rvert^2}} .$$
$d_p$ deutlich über $d^\mathrm{zuf}_p$ heißt: Die Bedingungen am Antriebspunkt haben sich während des Scans geändert oder der Zufallsfehler ist unterschätzt. Die **Ursache** (Frequenzdrift, Ankopplung, Pegel und Nichtlinearität) nennt der Wert nicht. P-09 prüft dagegen nur die Stabilität von $\sqrt{\mathrm{AP}_b}$, also des Referenzpegels.
- $d_p$ wird von den höchsten Resonanzlinien bestimmt. Eine Verschiebung $\delta f$ einer Mode ändert $A$ an der Resonanz um $\lvert\Delta A/A\rvert\approx\delta f/(\zeta f_r)$: 0,13 Hz bei 300 Hz und $\zeta=0{,}004$ ergeben 0,108 [N]. Schon kleine Drift ist also sichtbar.
- Band ist Teil des Ergebnisses; ohne Angabe ganze Achse.
- **Nicht endliche Werte bei $d_p$** *(Präzisierung 2026-12-29, Paket FINAL-FG-KORR)*: Ein Punkt ohne ein einziges endliches Paar $(A_{pk},\gamma^2_{pk})$ im Band scheidet ganz aus (z. B. $n_d=1$). Unter den übrigen Punkten zählt eine **Linie** nur, wenn dort alle Punkte endlich sind; sonst entfällt die Linie, nicht der Punkt (wie P-09). So nutzen alle $d_p$ dieselben Linien, und eine einzelne Lücke entfernt keinen ganzen Messpunkt. Punkt- und Linienzahl werden ausgegeben. Geprüft [D]: ein NaN in der Beispieldatei ergibt 135 Punkte und 1591 statt 1592 Linien.
- **Größenordnung an der Beispieldatei** [D] *(Nachtrag 2026-12-29, Paket FINAL-FG-KORR)*, 135 Punkte; das Maximum gehört nur zusammen mit dem Band zitiert:

| Band | Median $d_p$ | Maximum $d_p$ |
|---|---|---|
| ganze Achse, 0,625 bis 1000 Hz (Voreinstellung) | 0,01935 (1,9 %) | 0,08747 (**8,7 %**), Punkt 132 |
| 60 bis 960 Hz | 0,01940 (1,9 %) | 0,08808 (**8,8 %**), Punkt 132 |

**Bewusst weggelassen**, weil der Datenbestand sie nicht trägt:

| Prüfung (AW-F1 3.3 b) | Grund |
|---|---|
| Massenlinie (D2) | bereits R-057/FG-07 (`schaetze_masse`, Phase und Flachheit); braucht ein vom Nutzer gewähltes Band. Nicht doppeln, höchstens verweisen |
| Wechsel Resonanz/Antiresonanz (D3) | braucht eine Extremwertsuche mit Schwellen; Beispieldatei: 114 Spitzen, viele auflösungsbegrenzt. Ein fehlender Wechsel wäre nicht von einer nicht aufgelösten Antiresonanz zu trennen |
| Vorzeichen der Modalkonstanten (D4) | setzt Modenfit auf Ref2/Ref1 voraus, hängt an M8, prüft an den Resonanzen dieselbe Physik wie $r$ |
| Vib gegen Ref2 am Kraftangriff (D5, Soll v/a = −90°) | Es liegt **kein** Messpunkt auf dem Impedanzkopf vor (Versuch D2 geplant). Der dem Shaker nächste Punkt ist ein Transferpunkt. Erst nach diesem Versuch aufnehmen |
| Aussage, **welcher** Referenzkanal invertiert ist | aus Ref2/Ref1 nicht ableitbar (FG-02 11 M8) |

### 3.3 AutoMAC einer Messung

$$M_{ij}=\frac{\lvert\phi_i^\mathsf H\phi_j\rvert^2}{(\phi_i^\mathsf H\phi_i)(\phi_j^\mathsf H\phi_j)}\in[0,1],\qquad i,j=1\dots S\ \text{(gewählte Stufe-1-Spitzen des Kanalpaars)} .$$
Definition, Invarianzen und hermitesche Form: FG-05 3.2; Definition für reelle Formen: ECSS-E-ST-32-11C 3.2.3, S. 10 [Q-N]. Zusätzlich $M_\mathrm{max}=\max_{i<j}M_{ij}$ mit beiden Frequenzen, $N$, Punktzahl.

- **Zufallsniveau** $1/N$ im Mittel (FG-05 3.4); bei 3D zählt $N=3P$ nur als Obergrenze der wirksamen Freiheitsgrade.
- **Aussage:** Hohe Nebenelemente heißen: Diese Punktmenge und diese Anregung zeigen an beiden Frequenzen fast dieselbe Form. Mögliche Gründe, die der Wert nicht trennt: dieselbe Resonanz zweimal gewählt, eng liegende Moden, zu wenige oder ungünstig verteilte Punkte, gemeinsamer Anteil einer dritten Bewegung.
- **Keine Aussage** über Messqualität oder Orthogonalität der Eigenformen: Diese gilt bezüglich der Massenmatrix, nicht bezüglich des Skalarprodukts (ECSS S. 45 [Q-N]). Die 10-%-Grenze der ECSS (S. 44 [Q-N]) gilt für die massengewichtete Auto-Orthogonalität und wird **nicht** übertragen.
- Die Diagonale ist per Definition 1 und keine Bestätigung.

### 3.4 Phasenkollinearität

$$\boxed{C=\frac{\lvert\phi^\mathsf T\phi\rvert^2}{(\phi^\mathsf H\phi)^2}=\mathrm{MAC}(\phi,\bar\phi)\in[0,1],\qquad \delta=\tfrac12\arccos\sqrt C\in[0,\tfrac\pi4]\ \text{rad}.}$$

Herleitung [A]: Die Zeiger $\hat v_j=a_j+ib_j$ aller $N$ Freiheitsgrade bilden in der komplexen Ebene eine Punktwolke mit Streumatrix $\mathbf G=\begin{pmatrix}a^\mathsf Ta&a^\mathsf Tb\\a^\mathsf Tb&b^\mathsf Tb\end{pmatrix}$, Eigenwerte $\lambda_1\ge\lambda_2$. Es gilt $\lambda_1+\lambda_2=\phi^\mathsf H\phi$ und $(\lambda_1-\lambda_2)^2=(a^\mathsf Ta-b^\mathsf Tb)^2+4(a^\mathsf Tb)^2=\lvert\phi^\mathsf T\phi\rvert^2$, also $C=\big(\frac{\lambda_1-\lambda_2}{\lambda_1+\lambda_2}\big)^2$. $C=1$: alle Zeiger liegen auf einer Geraden (Phasen nur 0 oder $\pi$, stehende Form). $C=0$: keine Vorzugsrichtung (z. B. umlaufende Welle).

**$\delta$, mittlere Phasenabweichung.** Mit den Winkeln $\delta_j$ der Zeiger gegen die Hauptachse ist $\sum\lvert\hat v_j\rvert^2\sin^2\delta_j/\sum\lvert\hat v_j\rvert^2=\lambda_2/(\lambda_1+\lambda_2)=\tfrac12(1-\sqrt C)=\sin^2\delta$. $\delta$ ist also der mit $\lvert\hat v\rvert^2$ gewichtete quadratische Mittelwert über den Sinus. Es ist **dieselbe Information wie $C$** in lesbarer Einheit; ein weiteres Maß wird nicht eingeführt.

- **Invarianzen:** globaler komplexer Faktor (Bezugsphase, M8), Vorzeichen jeder einzelnen Komponente, Konjugation (M1), gemeinsame reelle Drehung der Komponenten (M12) [N].
- **Zufallsniveau:** isotropes komplexes Rauschen ergibt $E[C]=2/(N+1)$ [A: $E\lvert\sum z^2\rvert^2=2N$, $E(\sum\lvert z\rvert^2)^2=N(N+1)$; N]. **Verzerrung:** Rauschen zieht $C$ zum Zufallsniveau, bei hohem $C$ also nach unten; für eine reelle Form mit Signal-Rausch-Verhältnis SNR je Freiheitsgrad gilt $1-C\approx\frac{2(N-1)}{N\,\mathrm{SNR}}$ (gut ab 20 dB; bei 10 dB 15 % zu groß [N]).
- **3D:** elliptische Bahnen einzelner Punkte senken $C$ ebenso wie Phasenunterschiede zwischen Punkten.
- **Bezeichnung:** in der Ausgabe „Phasenkollinearität $C$“, **nicht** „MPC“. Ob die MPC nach Pappa u. a. 1993 (`pappa1993cmi` [L-m]) gleich definiert ist, insbesondere ob dort der Mittelwert der Form abgezogen wird, ist nicht belegt. Gleiches gilt für veröffentlichte Definitionen einer „mean phase deviation“. $C$ hängt mit $\kappa_\varphi$ aus AW-F1 über $\kappa_\varphi=\tfrac12(1+\sqrt C)$ zusammen; $C$ ersetzt $\kappa_\varphi$, weil es den ganzen Bereich [0, 1] nutzt.

**Aussage und Grenze.** Eine reelle Eigenform hätte $C=1$. Für eine Betriebsschwingform ist $C<1$ **normal**: Bei Mode 1 in Resonanz trägt jede Nachbarmode einen um etwa 90° verschobenen Anteil bei. $C$ zeigt, wie weit die gemessene Form eine stehende Form ist, also ob ein einzelnes Bild (Momentaufnahme) sie beschreibt. Es unterscheidet **nicht** zwischen Nachbarmoden, nicht proportionaler Dämpfung, Rauschen und Zeitverzug zwischen Punkten. Hohes $C$ belegt keine isolierte Mode: Fern jeder Resonanz ist die Form schwach gedämpfter Systeme ebenfalls nahezu reell.

### 3.5 Verbindung von AutoMAC und C [A, N]

Zwei Moden mit orthonormalen Formvektoren und gleichem Beimischungsgrad $\varepsilon$: $\phi_1=e_1+i\varepsilon e_2$ (an $f_1$; Mode 2 federnd) und $\phi_2=-i\varepsilon e_1+e_2$ (an $f_2$; Mode 1 träge). Dann $M_{12}=\frac{4\varepsilon^2}{(1+\varepsilon^2)^2}$, $C=\big(\frac{1-\varepsilon^2}{1+\varepsilon^2}\big)^2$, $\delta=\arctan\varepsilon$ und $M_{12}+C=1$. Ein hohes Nebenelement und ein kleines $C$ können also dieselbe Ursache haben und sind keine zwei unabhängigen Befunde.

## 4 Randfälle

| Fall | Kohärenz | Antriebspunkt | AutoMAC | $C$, $\delta$ |
|---|---|---|---|---|
| kein Referenzkanal bzw. `phase_gueltig=False` | „nicht verfügbar“ | „nicht verfügbar“ | NaN | NaN |
| Paar Ref2/Ref1 fehlt | – | „nicht verfügbar“ | – | – |
| $n_d=1$ | NaN, „eine Mittelung: γ² ohne Aussage“ (roh stets 1) | $r,u,d$ „nicht prüfbar“ | berechenbar | berechenbar |
| $n_d$ unbekannt (im Code 0) | γ² ja, $1/n_d$ NaN | $d^\mathrm{zuf}$ NaN, Rest ja | ja | ja |
| $\gamma^2\in(1,1+10^{-5}]$ | auf 1 setzen (P-05) | wie P-05 | – | – |
| Nenner 0 | NaN (3D erst, wenn **alle** $\mathrm{AP}_c=0$ oder $\mathrm{AP}_b=0$) | NaN | Nullvektor: Zeile/Spalte NaN | Nullvektor: NaN |
| weniger als 2 gültige Punkte | Wert je Punkt bleibt | $d$ NaN; $r,u$ bleiben | NaN (auch bei 3D, FG-05 3.4) | NaN (1D wäre stets 1) |
| 2 bis 9 Punkte | – | – | Hinweis `wenige_punkte` | derselbe Hinweis |
| keine Spitze | – | – | leer, „keine Spitze“ | leer |
| eine Spitze | – | – | $[1]$, $M_\mathrm{max}$ = „–“ | ein Wert |
| $\mathcal K$ leer | – | „keine Linie mit ausreichender Kohärenz“ | – | – |

**Achtung Code:** `auto_mac` und `_auto_mac_endlich` prüfen die Mindestzahl von 2 Punkten nicht (nur `kreuz_mac_zugeordnet` tut das); die neue Ausgabe muss sie selbst prüfen. $\sqrt C$ vor `arccos` auf ≤ 1 begrenzen.

## 5 Referenzfälle (werden zu Tests)

Toleranz, wo nicht anders genannt: halbe Einheit der letzten angegebenen Stelle (KONVENTIONEN). „exakt“: atol $10^{-12}$ (Rundung float64, wenige Summanden).

| ID | Eingang | Sollwert | Toleranz |
|---|---|---|---|
| **RF-K1** | $\mathrm{AP}_c=(1,1,8)$, $\gamma^2_c=(0{,}2;0{,}5;0{,}99)$, $\mathrm{AP}_b=2$, $\mathrm{CP}_c=\sqrt{\gamma^2_c\mathrm{AP}_c\mathrm{AP}_b}\,e^{i(0{,}3;\,2;\,-1)}$ | $\gamma^2_\mathrm{3D}=0{,}862$ (arithmetisches Mittel wäre 0,563) | exakt |
| **RF-K2** (Rand) | ein Block ($n_d=1$) | roh 1,0; Ausgabe NaN mit Hinweis | exakt |
| **RF-K2b** | beliebige Blöcke, Komponenten gemeinsam orthogonal gedreht | $\gamma^2_\mathrm{3D}$ unverändert | exakt |
| **RF-K3** | Linien $\gamma^2=(1;0{,}95;0{,}9;0{,}5;\mathrm{NaN})$, $\gamma^2_\mathrm{min}=0{,}9$ | $\tilde\gamma^2=0{,}925$; $q=0{,}75$ (4 endliche Linien) | exakt |
| **RF-K4** (Zufall) | nur Rauschen, $n_d$ = 2; 7; 25; 200 000 Wiederholungen | $E=1/n_d$ für 1D und 3D (MC 3D 0,5003; 0,1428; 0,0401) | Test mit weniger Läufen: 5 Standardfehler |
| **RF-A1** | $A=-\omega^2\sum_r R_r/(\omega_r^2-\omega^2+2i\zeta\omega_r\omega)$, $f_r=(300;600)$ Hz, $\zeta=0{,}004$, $R=(0{,}2;0{,}2)$ kg⁻¹, $f_k=0{,}625k$ Hz, $k=1\dots1600$ | $r=1$, $u=1$; mit $-A$: $r=0$, $u=1$ | exakt |
| **RF-A2** (kein Antriebspunkt) | wie A1, $R=(0{,}2;-0{,}2)$ | $r=718/1600=0{,}44875$; $u=0{,}55125$ | exakt (Zählung) |
| **RF-A3** | $A_p=g_pA$, $g=(1;1;1{,}3)$, $\gamma^2=1$ | $d=(1/11;1/11;2/11)$, $d^\mathrm{zuf}=0$; für $-A$ gleich | exakt |
| **RF-A3b** | $P=2$, $g=(1;e^{0{,}1i})$ | $d_1=d_2=\tan0{,}05=0{,}0500417$ | exakt gegen $\tan$ |
| **RF-A4** (Zufall) | $\gamma^2=0{,}99$, $n_d=7$, $P=135$, $\lvert A\rvert$ konstant | $d^\mathrm{zuf}=0{,}037846$ (MC-Mittel von $d$: 0,03787) | $5\cdot10^{-7}$ |
| **RF-A5** (Rand) | $P=1$; $\mathcal K$ leer | $d$ = NaN; „nicht prüfbar“ | – |
| **RF-M1** | $\sin(\pi x)$, $\sin(2\pi x)$ an $x=(\tfrac14,\tfrac12,\tfrac34)$; dann ohne $x=\tfrac34$ | $M_{12}=0$; $M_{12}=1/3$ (nur Punktauswahl geändert) | exakt |
| **RF-M2** | $(1;0{,}2i)$ und $(-0{,}2i;1)$ | $M_{12}=0{,}16/1{,}0816=0{,}147929$ | $5\cdot10^{-7}$ |
| **RF-M3** | Balken gelenkig, $x=0{,}1\dots0{,}9$ (9 Punkte), Anregung $x_j=0{,}3$, Mobilität aus Moden 1 und 2, Modalmassen 1, $\zeta=0{,}01$, $f_1=100$ Hz, Formen an $f_1$ und $f_2$ | $f_2=105$ Hz: 0,150519; 120 Hz: 0,011800; 400 Hz: 0,000389 | $5\cdot10^{-7}$ |
| **RF-M4** (Rand) | eine Spitze; Nullvektor; ein Punkt | $[1]$, $M_\mathrm{max}$ „–“; NaN; NaN | – |
| **RF-P1** | $\phi=c\,r$, $r$ reell, $c=3e^{0{,}7i}$ | $C=1$, $\delta=0$ | $C$: $10^{-12}$; $\delta$: $10^{-6}$ rad (arccos bei 1 verstärkt Rundung auf $\sqrt{10^{-16}}$-Niveau) |
| **RF-P2** (Rand) | $(1;i)$; $e^{2\pi ij/8}$, $j=0\dots7$ | $C=0$, $\delta=\pi/4$ (45°) | $C$: $10^{-12}$; $\delta$: $10^{-6}$ |
| **RF-P3** | $(1;0{,}2i)$ | $C=(0{,}96/1{,}04)^2=0{,}852071$; $\delta=\arctan0{,}2=0{,}197396$ rad = 11,3099° | letzte Stelle |
| **RF-P4** | gleiche Beträge, Hälfte Phase 0, Hälfte 60° | $C=\cos^2 60°=0{,}25$; $\delta=30°$ | exakt |
| **RF-P5** | Balken aus RF-M3, Form an $f_1$ / an $f_2$ | $f_2=105$ Hz: $C$ = 0,824343 / 0,884191; $\delta$ = 12,3894° / 9,9478°. 400 Hz: 0,999990 / 0,998684 | letzte Stelle |
| **RF-P6** (Rand) | ein Punkt; Nullvektor | Ausgabe NaN (Formel gäbe 1 bzw. 0/0) | – |
| **RF-P7** (Zufall) | isotropes Rauschen, $N$ = 9; 135; 405 | $E[C]=0{,}2$; 0,014706; 0,004926 (MC 0,2008; 0,01477; 0,00493) | 5 Standardfehler |

Alle Fälle sind **fehlerfreie, synthetische** Daten; RF-M3/P5 zeigen, dass schon dort $M_{12}=0{,}15$ und $C=0{,}82$ auftreten.

**Größenordnung an der Beispieldatei** [D, N] (135 gültige Punkte, $n_d$ 7 bis 25, Paar Vib Z/Ref1, 3D, CPH; keine Sollwerte, keine Bewertung):
- Antriebspunkt: $r=3{,}2\cdot10^{-4}$, $u=0{,}9997$, 1592 von 1600 Linien; $d_p$ Median 0,019, Maximum 0,087 (Label 132); $d^\mathrm{zuf}_p$ Median 0,010, Maximum 0,016.
- 114 Spitzen: $C$ von 0,162 (513,75 Hz) bis 0,998, Median 0,905. An der Linie 513,75 Hz ist der Median von $\gamma^2$ zugleich 0,9999 (1D) bzw. 0,996 (3D): **Ein kleines $C$ ist hier keine Folge schlechter Kohärenz.**
- AutoMAC: Median der Nebenelemente 0,021 ($1/N=0{,}0025$); Maximum 0,982 zwischen 105,0 und 142,5 Hz, also zwischen weit getrennten Spitzen. Ursache nicht untersucht.
- An 440,6 Hz liegen 0 Punkte (1D, Vib Z) bzw. 20 Punkte (3D) unter 0,9: Die beiden Kohärenzgrößen sind verschiedene Aussagen und müssen benannt sein.

## 6 Vorschlag für die Ausgabe

Überschrift: „Qualitäts- und Konsistenzmaße (nur Ausgabe, keine Bewertung)“. Neutrale, sequenzielle Farbskala mit fester Achse 0 bis 1 (kein Rot/Grün). Werte, die auf 1 runden, aber kleiner sind, als „> 0,999“ zeigen.

| Element | Beschriftung und Einheit | Pflichtzusatz |
|---|---|---|
| Karte 1 | „Kohärenz γ² [1], Vib Z/Ref1, 603,125 Hz“ bzw. „kohärenter Leistungsanteil γ²₃D [1], Vib X/Y/Z zu Ref1“ | Mittelungen (Spanne $n_d$), Zufallsniveau $1/n_d$; „Median 0,… · Minimum 0,… (Punkt …) · n von P unter 0,9 · n nicht bestimmbar · n ungültig“; Fußtext: „Niedrige Werte an Knotenlinien sind zu erwarten.“ |
| Karte 1, Band | „Median γ² im Band f_u bis f_o“, „Anteil Linien mit γ² ≥ 0,9 [%]“ | Bandgrenzen, Linienzahl |
| Zeilen 2 | „Vorzeichen Re{Y} ≥ 0: … % von n Werten“; „einheitliches Vorzeichen: … %“; „Streuung der Antriebspunkt-FRF über den Scan [%]: Median, Maximum (Punkt …); aus Zufallsfehler erwartet: …“ | „Polarität Ref1/Ref2 ungeklärt (M8)“, solange M8 offen; Paar, Band, Linienzahl; Fußtext: „notwendige, keine hinreichende Bedingung für einen Antriebspunkt“ |
| Matrix 3 | „AutoMAC der Betriebsschwingformen [1]“, Achsen in Hz | Punktzahl, $N$, $1/N$, größtes Nebenelement mit beiden Frequenzen; Fußtext: „keine Eigenformen, ohne Massengewichtung“ |
| Tabelle 4 | je Spitze: f [Hz] · C [1] · δ [°] · Punkte unter γ² 0,9 · Kennzeichen der Spitze (`nachbarmode`, `ueberlappend` …) | Zufallsniveau $2/(N+1)$; Fußtext: „C < 1 entsteht auch bei fehlerfreien Daten durch Nachbarmoden.“ |

Nicht verwenden: „gut“, „schlecht“, „in Ordnung“, „bestanden“, „Eigenform“, „MPC“. Bei vielen Spitzen (Beispieldatei 114) eine Auswahl wie in der Kennwerttabelle anbieten; $M_\mathrm{max}$ bezieht sich auf die gezeigte Auswahl und nennt sie. P-08 behält in den Plausibilitätsprüfungen sein bestehendes Urteil (FG-02 4); in diesem Block erscheint nur der Zahlenwert.

## 7 Gültigkeit und Annahmen

- Lineares, zeitinvariantes System; stationäre bzw. je Block gleiche Anregung; Überlappung 0. Die Zufallsniveaus gelten für unabhängige Gaußsche Blöcke bzw. unabhängige Freiheitsgrade; 3D-Komponenten aus drei Strahlen haben **korreliertes** Rauschen, die Niveaus für $M$ und $C$ sind dann Näherungen (wirksames $N$ kleiner, Niveau höher).
- Zeitlich nacheinander gemessene Punkte: Phasenbezug nur über Ref1; Drift zwischen den Punkten geht in $M$, $C$ und $d_p$ ein.
- **Annahme Q1:** $\gamma^2_\mathrm{min}=0{,}9$ (bestehend) auch für $\gamma^2_\mathrm{3D}$; ändert nur Zählungen. **Q2:** `quelle="cph"`; mit `"h1"` ändern sich $M$ und $C$, wenn der Anregungspegel zwischen Punkten schwankt. **Q3:** $\mathcal K$ über das Punktmittel von $\gamma^2$ statt je Punkt, damit alle $d_p$ dieselben Linien nutzen.

## 8 Quellen

| Quelle | Prüfstand | Verwendet für |
|---|---|---|
| FG-02 (3.3 bis 3.5, 3.8, 4, 11), FG-05 (3.2 bis 3.4), FG-07 (4), FG-08 (4.2), AW-F1 (3.3) | Repo, gelesen | Grundgrößen, MAC, P-08, Gültigkeit, Vorüberlegungen |
| ECSS-E-ST-32-11C (`ecss2008modalsurvey`), S. 10, 44, 45 | [Q-N] über `2026-12-02_AW-R1_auswertungen-industrie-vorschlaege.md` (N2) | AutoMAC-Definition, fehlende Massengewichtung |
| Siemens-Artikel (`siemenstestlabvalidation`) | [Q-N] über dieselbe Notiz (N3), Herstellerangabe | Kohärenz auf der Geometrie und Auto-MAC als übliche Prüfungen, dort ohne Zahlenschwelle |
| Pappa u. a. 1993 (`pappa1993cmi`), Bendat/Piersol (`bendat2010random`), Ewins 2000 (`ewins2000modal`), Allemang 2003 (`allemang2003mac`) | [L-m] | **kein Beleg**, nur Hinweis auf offene Volltexte |
| $\gamma^2_\mathrm{3D}$ und Niveau $1/n_d$, $u$, $d_p$, $d^\mathrm{zuf}_p$, $C$, $\delta$, $2/(N+1)$, 3.5 | **eigene Herleitung** [A], geprüft [N] | 3.1 bis 3.5 |

## 9 Offene Punkte

1. **RA-1:** Volltext Pappa u. a. 1993 (Definition MPC, Mittelwertabzug ja/nein); erst danach Bezug „entspricht MPC“ zulässig.
2. **RA-2:** gelesene Quelle zu Antriebspunkt-Eigenschaften ($\mathrm{Re}\{Y\}\ge0$; Ewins 2000) und zur Verzerrung von $\hat\gamma^2$ (Bendat/Piersol).
3. M8 bleibt offen; nach Versuch D2 (Messpunkt am Impedanzkopf) Prüfung v/a = −90° ergänzen.
4. Wirkung von Signal Enhancement auf $1/n_d$ und $d^\mathrm{zuf}$ nicht untersucht.

## Anhang: Prüfskripte

Ausgeführt am 2026-12-29 mit `software/.venv` (numpy), Ausgaben in Abschnitt 5 übernommen. `koll_ew` rechnet $C$ unabhängig über die Eigenwerte nach.

### fg09_pruef.py – Referenzfälle

```python
"""Pruefskript FG-09: Sollwerte der Referenzfaelle. Nur numpy."""
import numpy as np

rng = np.random.default_rng(20261229)


def mac(a, b):
    a, b = np.ravel(a).astype(complex), np.ravel(b).astype(complex)
    na, nb = np.vdot(a, a).real, np.vdot(b, b).real
    return abs(np.vdot(a, b)) ** 2 / (na * nb) if na > 0 and nb > 0 else np.nan


def koll(phi):  # Phasenkollinearitaet C und effektiver Phasenfehler delta in rad
    c = mac(phi, np.conj(phi))
    return c, 0.5 * np.arccos(min(1.0, np.sqrt(c)))


def koll_ew(phi):  # Gegenrechnung ueber die 2x2-Streumatrix
    z = np.ravel(phi); m = np.vstack([z.real, z.imag]); l = np.linalg.eigvalsh(m @ m.T)
    return ((l[1] - l[0]) / (l[1] + l[0])) ** 2, np.arcsin(np.sqrt(l[0] / l.sum()))


def g3d(cp, ap, apb):  # cp, ap: (..., 3)
    return np.sum(abs(cp) ** 2, -1) / (apb * np.sum(ap, -1))


print("--- 1 Kohaerenz")
ap = np.array([1.0, 1, 8]); g2 = np.array([0.2, 0.5, 0.99]); cp = np.sqrt(g2 * ap * 2.0) * np.exp(1j * np.array([0.3, 2, -1]))
print("RF-K1", g3d(cp, ap, 2.0), "arithm. Mittel", g2.mean())
q, _ = np.linalg.qr(rng.standard_normal((3, 3)))   # RF-K2 gemeinsame Drehung, aus Bloecken
B = rng.standard_normal(7) + 1j * rng.standard_normal(7)
V = np.outer(B, [0.1, 0.2j, 1]) + 0.3 * (rng.standard_normal((7, 3)) + 1j * rng.standard_normal((7, 3)))
f = lambda V: g3d(np.mean(V * B.conj()[:, None], 0), np.mean(abs(V) ** 2, 0), np.mean(abs(B) ** 2))
print("RF-K2 Drehung: Differenz", f(V) - f(V @ q.T), "; ein Block:", g3d(V[0] * B[0].conj(), abs(V[0]) ** 2, abs(B[0]) ** 2))
w = np.array([1.0, 0.95, 0.9, 0.5, np.nan]); e = np.isfinite(w)
print("RF-K3 Median", np.median(w[e]), "q", (w[e] >= 0.9).mean(), "n", e.sum())
R = 200000
for n in (2, 7, 25):
    b = rng.standard_normal((R, n)) + 1j * rng.standard_normal((R, n))
    v = (rng.standard_normal((R, n, 3)) + 1j * rng.standard_normal((R, n, 3))) * np.array([1, .3, 2.0])
    cp_ = np.mean(v * b.conj()[..., None], 1); a_ = np.mean(abs(v) ** 2, 1); pb = np.mean(abs(b) ** 2, 1)
    g1 = abs(cp_[:, 0]) ** 2 / a_[:, 0] / pb; g3 = g3d(cp_, a_, pb)
    print(f"RF-K4 n_d={n}: E1D {g1.mean():.4f} E3D {g3.mean():.4f} Soll {1/n:.4f}; q95 1D {np.quantile(g1,.95):.4f} Soll {1-.05**(1/(n-1)):.4f}, q95 3D {np.quantile(g3,.95):.4f}")
for n in (7, 25):
    for g in (0.5, 0.9):
        b = rng.standard_normal((R, n)) + 1j * rng.standard_normal((R, n))
        v = b * np.sqrt(g) + np.sqrt(1 - g) * (rng.standard_normal((R, n)) + 1j * rng.standard_normal((R, n)))
        h = abs(np.sum(v * b.conj(), 1)) ** 2 / np.sum(abs(v) ** 2, 1) / np.sum(abs(b) ** 2, 1)
        print(f"  Bias n={n} g2={g}: MC {h.mean()-g:+.5f}  (1-g2)^2/n {(1-g)**2/n:+.5f}")

print("--- 2 Antriebspunkt")
fr = np.arange(1, 1601) * 0.625; w_ = 2 * np.pi * fr


def akz(res, fn, z):
    return sum(-w_ ** 2 * r / ((2 * np.pi * f_) ** 2 - w_ ** 2 + 2j * z * 2 * np.pi * f_ * w_) for r, f_ in zip(res, fn))


def r_u(A):
    r = np.mean((A / (1j * w_)).real >= 0); return r, max(r, 1 - r)


A0 = akz([0.2, 0.2], [300.0, 600.0], 0.004)
print("RF-A1 r,u:", r_u(A0), r_u(-A0)); At = akz([0.2, -0.2], [300.0, 600.0], 0.004)
sw = fr[np.flatnonzero(np.diff(np.sign((At / (1j * w_)).real)))]
print("RF-A2 Transfer +,-:", r_u(At), "Anzahl Re>=0", int(np.sum((At / (1j * w_)).real >= 0)), "Wechsel nach", sw, "f*=sqrt(f1 f2)", np.sqrt(300 * 600.))


def streu(A, k=slice(None)):
    m = A.mean(0); return np.sqrt(np.sum(abs(A - m)[:, k] ** 2, 1) / np.sum(abs(m[k]) ** 2))


G = np.array([1, 1, 1.3])[:, None] * A0
print("RF-A3 d:", streu(G), streu(-G), "Soll 1/11, 2/11", 1 / 11, 2 / 11)
print("RF-A3b eine Phase 0.1 rad:", streu(np.array([1, np.exp(0.1j)])[:, None] * A0), "tan(0.05)", np.tan(.05))
P, n, g = 135, 7, 0.99; h0 = np.ones(1600)
x = np.exp(2j * np.pi * rng.random((P, n, 1600))); nn = np.sqrt((1 - g) / g / 2) * (rng.standard_normal((P, n, 1600)) + 1j * rng.standard_normal((P, n, 1600)))
H = np.mean((x + nn) * x.conj(), 1); d = streu(H)
print("RF-A4 d Zufall: MC Mittel", d.mean(), "Soll", np.sqrt((1 - g) / (g * n) * (1 - 1 / P)))
A1 = akz([0.2], [300.0], 0.004); A2 = akz([0.2], [300.13], 0.004); k0 = 479
print("Drift 0.13 Hz: |dH/H| an f_r", abs(A2[k0] / A1[k0] - 1), "1. Ordnung", 0.13 / (0.004 * 300))

print("--- 3 AutoMAC / 4 Kollinearitaet")
x4 = np.array([.25, .5, .75]); s1, s2 = np.sin(np.pi * x4), np.sin(2 * np.pi * x4)
print("RF-M1 3 Punkte", mac(s1, s2), " ohne x=0.75:", mac(s1[:2], s2[:2]))
ep = 0.2; a = np.array([1, 1j * ep]); b = np.array([-1j * ep, 1])
print("RF-M2/P3 eps=0.2: MAC", mac(a, b), "Soll", 4 * ep ** 2 / (1 + ep ** 2) ** 2, "C", koll(a), koll_ew(a), "Soll", ((1 - ep ** 2) / (1 + ep ** 2)) ** 2, np.arctan(ep), np.degrees(np.arctan(ep)))


def ods(f, xj, fm, z, xp):  # gelenkiger Balken, Mobilitaet
    o = 2 * np.pi * f
    return sum(np.sin(r * np.pi * xj) * np.sin(r * np.pi * xp) * 1j * o / ((2 * np.pi * f_) ** 2 - o ** 2 + 2j * z * 2 * np.pi * f_ * o) for r, f_ in zip((1, 2), fm))


xp = np.arange(1, 10) / 10
for f2 in (105.0, 120.0, 400.0):
    v1, v2 = ods(100.0, .3, (100.0, f2), .01, xp), ods(f2, .3, (100.0, f2), .01, xp)
    print(f"RF-M3/P5 f2={f2}: MAC {mac(v1, v2):.6f}  C1 {koll(v1)[0]:.6f} delta1 {np.degrees(koll(v1)[1]):.4f} Grad  C2 {koll(v2)[0]:.6f} delta2 {np.degrees(koll(v2)[1]):.4f}")
r = rng.standard_normal(9)
print("RF-P1 reell*e^(i0.7):", koll(3 * r * np.exp(.7j))); print("RF-P2 (1,i):", koll([1, 1j]), "Laufwelle N=8:", koll(np.exp(2j * np.pi * np.arange(8) / 8))[0])
be = np.pi / 3; p = np.r_[np.ones(5), np.full(5, np.exp(1j * be))]; print("RF-P4 halb 0, halb 60 Grad:", koll(p), koll_ew(p), np.degrees(koll(p)[1]))
print("RF-P6 N=1:", koll([1 + 2j]), " Null:", mac(np.zeros(4), np.zeros(4)))
s = np.array([1, -1, 1]); z3 = rng.standard_normal((5, 3)) + 1j * rng.standard_normal((5, 3))
print("Invarianz (Vorzeichen, Konj, Drehung):", koll(z3)[0], koll(z3 * s)[0], koll(z3.conj())[0], koll(z3 @ q.T)[0])
for N in (2, 9, 135, 405):
    z = rng.standard_normal((40000, N)) + 1j * rng.standard_normal((40000, N))
    c = abs(np.sum(z * z, 1)) ** 2 / np.sum(abs(z) ** 2, 1) ** 2
    print(f"RF-P7 N={N}: MC {c.mean():.5f} Soll 2/(N+1) {2/(N+1):.5f}; delta MC {np.degrees(np.mean(.5*np.arccos(np.sqrt(c)))):.2f}")
N = 135; a = np.sin(np.pi * (np.arange(N) + 1) / (N + 1)); 
for db in (10, 20, 30):
    s2_ = np.mean(a ** 2) / 10 ** (db / 10); z = a + np.sqrt(s2_ / 2) * (rng.standard_normal((20000, N)) + 1j * rng.standard_normal((20000, N)))
    c = abs(np.sum(z * z, 1)) ** 2 / np.sum(abs(z) ** 2, 1) ** 2
    print(f"Rauschen {db} dB: 1-C MC {1-c.mean():.5f}  2(N-1)/(N SNR) {2*(N-1)/N/10**(db/10):.5f}")
```

### datei.py – Größenordnung an der Beispieldatei

Aufruf mit `PYTHONPATH=software/src`.

```python
import numpy as np
from ldv_automation.auswertung import laden, gesamt, vergleich, annahmen as an
from ldv_automation.auswertung.daten import bereite_paar
from ldv_automation.auswertung.frf import berechne_frf
g = laden.lade_svd("/home/user/BA_Jakob-Busch_P/Input/20261012_ref_Mitte.svd")
d = g.messdaten; print(list(d.cp), d.anzahl_punkte, d.anzahl_linien)
aw = gesamt.werte_aus(d, annahmen=g.annahmen)
pa = aw.paare[("Vib Z","Ref1")]; ok = pa.paar.gueltig; sp = pa.spitzen.spitzen; f = d.frequenz_hz
print("gueltig", ok.sum(), "n_d", np.unique(pa.paar.n_d)); amp,_ = vergleich.amplituden(aw, ("Vib Z","Ref1"), an.AnnahmenStufe2())
cp = np.stack([d.cp[(k,"Ref1")] for k in gesamt.KOMPONENTEN_3D],1); ap = np.stack([d.ap[k] for k in gesamt.KOMPONENTEN_3D],1)
g3 = np.sum(abs(cp)**2,1)/(np.sum(ap,1)*d.ap["Ref1"]); g1 = pa.frf.kohaerenz
F=[amp[ok,:,s.k] for s in sp]
mac = vergleich.mac
for s,v in zip(sp,F):
    C=mac(v,v.conj()); print(f"{s.f_k_hz:8.3f} C={C:.5f} delta={np.degrees(.5*np.arccos(min(1,C**.5))):5.2f} g1D med {np.median(g1[ok,s.k]):.4f} min {g1[ok,s.k].min():.3f} n<.9 {np.sum(g1[ok,s.k]<.9)} | g3D med {np.median(g3[ok,s.k]):.4f} min {g3[ok,s.k].min():.3f} n<.9 {np.sum(g3[ok,s.k]<.9)}", s.kennzeichen)
M=vergleich.auto_mac(F); np.set_printoptions(precision=3,suppress=True,linewidth=200); print(M)
pd=bereite_paar(d,"Ref2","Ref1",aw.annahmen); fr=berechne_frf(pd,aw.schwellen); A=fr.h1[ok]; G=fr.kohaerenz[ok]; nd=pd.n_d[ok].astype(float)
K=np.nanmean(G,0)>=.9; Y=(A/(2j*np.pi*f)).real; m=G>=.9; r=(Y[m]>=0).mean(); print("L",K.sum(),"r",r,"u",max(r,1-r))
for name,KK in (("alle",K),("60-960",K&(f>=60)&(f<=960)),("60-250",K&(f>=60)&(f<=250))):
    mu=A.mean(0); w=abs(mu[KK])**2; dd=np.sqrt((abs(A-mu)[:,KK]**2).sum(1)/w.sum()); z=np.sqrt(((w*(1-G[:,KK])/G[:,KK]).sum(1)/nd/w.sum())*(1-1/len(A)))
    print(name,KK.sum(),"d med/max",np.median(dd),dd.max(),"label",d.punkte.label[ok][dd.argmax()],"zufall med/max",np.median(z),z.max(), "staerkste Linie", f[np.flatnonzero(KK)[w.argmax()]], "Anteil", w.max()/w.sum())
S=len(sp); iu=np.triu_indices(S,1); o=M[iu]; j=np.argsort(o)[::-1][:4]
print("S",S,"N",F[0].size,"Paare",o.size,"max",[(round(o[i],4),sp[iu[0][i]].f_k_hz,sp[iu[1][i]].f_k_hz) for i in j],"median",np.median(o),">1/N",np.mean(o>1/F[0].size))
C=np.array([mac(v,v.conj()) for v in F]); print("C min/med/max",C.min(),np.median(C),C.max(), [ (s.f_k_hz) for s in sp if s.k==sp[int(C.argmin())].k])
F1=[v[:,2] for v in F]; C1=np.array([mac(v,v.conj()) for v in F1]); i=int(C.argmin()); print("nur Z an C-min:",C1[i], "Median C nur Z",np.median(C1))
```
