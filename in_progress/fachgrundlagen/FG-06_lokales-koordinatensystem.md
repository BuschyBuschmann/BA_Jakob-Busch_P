<!-- Fachgrundlage FG-06: Lokales Koordinatensystem aus der Flächennormalen (R-070). Erstellt im Paket FG-B2 von strukturdynamik-experte, Stand 2026-12-16. Status: FREIGEGEBEN vom Nutzer am 2026-12-16 (L1 bis L6 wie Voreinstellung entschieden). -->

# FG-06 – Lokales Koordinatensystem aus der Flächennormalen (R-070)

> **Status:** Freigegeben vom Nutzer am 2026-12-16. Entscheidungen zu L1 bis L6: ein lokales KS am gewählten Punkt (L1 = E); x' = projizierte globale x-Achse, Normale aus dem Elementnetz (L2, L3); Umfang CPH/H1/CP, Schwingform, Animation, Ellipse, Amplituden je Komponente (L4); Sicherheitsgrad „plausibel“ mit Hinweis „M12 Annahme“ bis zum Gerätetest (L5); Option „Normale umkehren“ (L6). Die Abschnitte unten nennen die Fragen noch als Entwurf. Baut auf FG-03 (5.1 Normalen, 5.2 Normal-/Tangentialanteil, M12 bis M14), FG-04 (Nachtrag 1) und FG-05 (3.2 MAC) auf und widerspricht keiner von ihnen. FG-03 5.2 zerlegt bereits in Normal- und Tangentialanteil, legt aber **keine** tangentialen Achsen x', y' fest; das tut FG-06. Vier Festlegungen (Abschnitt 8, L1 bis L4) brauchen die Entscheidung des Nutzers; Voreinstellungen sind genannt.
>
> Belegkennzeichen wie FG-02 bis FG-05: **[A]** Herleitung, **[N]** numerisch im Prüfskript (Anhang), **[D]** am Code bzw. an der Beispieldatei geprüft, **[H]** Herstellerangabe, **[ANN]** Annahme.

## 1 Zweck und Umfang

R-070 (Muss, F5/N6, O11 beantwortet): Der Nutzer wählt einen Messpunkt $p_0$. Die z-Achse des lokalen Systems ist die Flächennormale der PSV-Geometrie in diesem Punkt, x und y liegen tangential. Die Auswertungen werden vom Ursprungs-KS in dieses System umgerechnet. Akzeptanz: Die Komponenten x, y, z im lokalen System stimmen an einem Referenzfall mit bekannter Normale mit dem Sollwert überein (Toleranz: Abschnitt 5).

Gegenstand: Konstruktion der Drehmatrix aus der Normalen, Anwendung auf komplexe Amplituden und Orte, Wirkung auf MAC und Kennwerte, Randfälle, Referenzfälle. Nicht Gegenstand: Oberfläche, Export-Format, Auswahl des Punkts in der GUI, Kugel-/Zylinder-Sonderformen (O11: es zählt die Normale aus der Geometrie).

## 2 Konventionen

- Zeitabhängigkeit $e^{+i\omega t}$, Spitzenwerte, positives $\varphi$ = „eilt voraus“, Hermite-Skalarprodukt (FG-02 2.1 bis 2.4, FG-05 2).
- **Ursprungs-KS** (im Code „Geometrie-KS“, Name in der Datei: Komponente „Ursprung“): das Objekt-Koordinatensystem des 3D-Abgleichs, in dem die Punktkoordinaten stehen (M12, Abschnitt 3.1). Achsen $x_g, y_g, z_g$, Rechtssystem. Koordinaten in m.
- Komplexe Amplitude $\hat{\vec v}\in\mathbb C^3$ (Komponenten X, Y, Z im Ursprungs-KS, nach Anwendung von $D$ aus M12): Schnelle in m/s (`cph`) bzw. (m/s)/N (`h1`); ebenso CP. Einheit bleibt bei der Transformation erhalten.
- Normale $\vec n$: reeller Einheitsvektor im Ursprungs-KS, Richtung nach FG-03 5.1 auf die Bezugsrichtung $e_\mathrm{ref}$ ausgerichtet ($\vec n\cdot e_\mathrm{ref}\ge0$; Voreinstellung $e_\mathrm{ref}=+z_g$, M13: zeigt zu den Scanköpfen).
- **Lokales System** $(x',y',z')$: Rechtssystem, $z'=\vec n$. Drehmatrix $R\in\mathbb R^{3\times3}$ **passiv** (Komponententransformation): Zeilen sind die lokalen Basisvektoren im Ursprungs-KS,
$$R=\begin{pmatrix}e_{x'}^\mathsf T\\ e_{y'}^\mathsf T\\ e_{z'}^\mathsf T\end{pmatrix},\qquad \hat{\vec v}\,'=R\,\hat{\vec v}\quad(\text{lokal}\leftarrow\text{Ursprung}),\qquad \hat{\vec v}=R^\mathsf T\hat{\vec v}\,'.$$
- Vorzeichen: positive Komponente $v'_c$ heißt Bewegung entlang $+e_{c'}$ (wie FG-04, am Gerät zu bestätigen). $v'_{z}>0$ (Phase 0) heißt Bewegung in Richtung $+\vec n$, also bei $e_\mathrm{ref}=+z_g$ aus der Fläche heraus zum Scankopf hin **[ANN M13]**.
- Winkel in rad, Anzeige in Grad (KONVENTIONEN).

## 3 Herleitung

### 3.1 Was der Code und die Datei bereitstellen (Befund) [D]

| Baustein | Fundstelle | Befund |
|---|---|---|
| Punktkoordinaten $(P,3)$ in m | `auswertung/svd_lesen.py` `dekodiere_messpunkte` (Satz `xyz`, float32, aus `Info/Geometry/MeasPoints`); `auswertung/daten.py` `Punkte.koordinaten_m` | gelesen, Sicherheitsgrad **plausibel** (`svd_lesen.py` Tabelle `punkte.koordinaten_m`). Bezugssystem: Objekt-KS des 3D-Abgleichs [H, Handbuch PSV S. 6-52] |
| Elemente (Dreiecke/Vierecke, 0-basiert) | `svd_lesen.py` `dekodiere_elemente` (`Info/Geometry/Elements`); Beispieldatei: 112 Vierecke zu 135 Punkten | gelesen, **plausibel** (W2-Analyse). Regelmäßiges Raster, kein freies Dreiecksnetz |
| **Gespeicherte Normalen** | – | **Keine.** Satzlayout `_MESSPUNKT_DTYPE` (64 Byte): label, `feld_04`, `feld_08`, Status, `xyz`, `video_uv`, Fokus (3 Ganzzahlen), `feld_34/38/3c`. `Info/APS_Mixed/MeshObject1/ScanObjects` besteht aus Ganzzahl-Tripeln (1, 3, k) je Punkt, ohne Gleitkommafelder; **nicht vollständig entschlüsselt** (offen). Eine PSV-eigene Normale ist aus der Datei nicht lesbar |
| Punktnormalen aus der Geometrie | `auswertung/bezug3d.py` `element_normalen`, `punkt_normalen` (FG-03 5.1, flächengewichtet, Ausrichtung auf `e_ref`, Hinweise für Punkte ohne Element, Nullsumme, entartet, unsicher) | vorhanden und getestet. Beispieldatei: Punktnormalen 1,2° bis 5,0° gegen $z_g$ geneigt (Median 3,2°) [N, FG-03 7] |
| Zerlegung Normal/Tangential | `bezug3d.zerlege` (FG-03 5.2): $v_n=n\cdot v$, $v_t=v-nv_n$ in **Ursprungs-Komponenten** | vorhanden. Liefert **kein** lokales Dreibein, also keine Komponenten $v'_x,v'_y$ |
| Drehung der Komponenten in das Geometrie-KS | `auswertung/annahmen.py` `AnnahmenStufe2.drehung_komponenten` $D$ (M12, Status „Annahme“, Voreinstellung $I$); angewendet in `bezug3d` als `amplitude @ drehung.T` | vorhanden. M12 ist **nicht am Gerät bestätigt** (nur z-Indiz η ≈ 0,995, FG-03 7) |
| Passpunkt-Drehung (Kabsch) | `auswertung/vergleich.py` `kabsch`, `drehe_nach_a` ($v_{B\to A}=R^\mathsf Tv_B$, FG-03 4.1) | vorhanden, löst **ein anderes Problem** (Lage B gegen A), aber gleiche Rechenform. Nicht wiederverwendbar für R-070 |
| Konstruktion $R$ aus $\vec n$; Anwendung auf Spektren; GUI-Auswahl | – | **fehlt** (Grep nach „lokal“, „Drehmatrix“ in `auswertung/`, `darstellung/`, `gui/`: nur die genannten Treffer) |

**Ursprungs-KS im Code.** Koordinaten und (nach M12) die 3D-Komponenten X/Y/Z liegen im Objekt-KS des 3D-Abgleichs: „Falls ein gültiger 3D-Abgleich vorliegt, werden die Koordinaten in dem Objekt-Koordinatensystem angegeben, das Sie durch den 3D-Abgleich festgelegt haben“ [H, polytec2022psvhandbuch S. 6-52]; beim Zusammenführen der Kanäle zu einem 3D-Signal „findet eine Koordinatentransformation in das Koordinatensystem der Scanpunkte statt“ [H, ebd. S. 9-25; dort für das Einfügen in den Signalprozessor beschrieben, auf die Datei-Rohdaten nur sinngemäß übertragbar]. Der Name „Ursprung“ in `Info/Geometry/Components` ist nur als Text dekodiert; seine Bedeutung ist **offen** (Unsicherheit U3).

### 3.2 Drehmatrix aus der Normalen [A]

**Gesucht:** orthonormale Basis $(e_{x'},e_{y'},e_{z'})$, rechtshändig, mit $e_{z'}=\vec n$. Die Bedingung lässt eine Drehung um $\vec n$ frei; sie muss durch eine Konvention festgelegt werden.

**Festlegung (Voreinstellung L2):** $e_{x'}$ ist die auf die Tangentialebene projizierte globale x-Achse:
$$t=a-(a\cdot\vec n)\,\vec n,\qquad e_{x'}=\frac{t}{\lVert t\rVert},\qquad e_{y'}=\vec n\times e_{x'},\qquad e_{z'}=\vec n,\qquad a=x_g .$$

Nachweis der Rechtshändigkeit: $e_{x'}\times e_{y'}=e_{x'}\times(\vec n\times e_{x'})=\vec n\,(e_{x'}\cdot e_{x'})-e_{x'}\,(e_{x'}\cdot\vec n)=\vec n$ (BAC-CAB mit $e_{x'}\cdot\vec n=0$). Also $\det R=+1$, $RR^\mathsf T=I$, $R\vec n=(0,0,1)^\mathsf T$.

**Eindeutigkeit.** Bei gegebenem $\vec n$ und $a$ ist $R$ eindeutig. Eine natürliche Auszeichnung gibt es sonst nicht: Je zwei rechtshändige Basen $(e_{x'},e_{y'})$ und $(\tilde e_{x'},\tilde e_{y'})$ der Tangentialebene unterscheiden sich um eine Drehung in dieser Ebene, also um eine Drehung um $\vec n$. Eigenschaften der Wahl $a=x_g$:
- Für $\vec n=+z_g$ ist $R=I$ **exakt** (RF-L1): Eine unverkippte Platte ändert nichts.
- Für $\vec n$ in der x–z-Ebene (Neigung um $y_g$) ist $e_{y'}=y_g$, $e_{x'}$ ist die Falllinie (RF-L2).
- $R$ hängt stetig von $\vec n$ ab, solange $\lVert t\rVert$ von 0 entfernt bleibt.

**Singularität und Ersatzachse.** $\lVert t\rVert^2=1-(x_g\cdot\vec n)^2=\sin^2\vartheta_x$ ($\vartheta_x$ = Winkel zwischen $\vec n$ und $x_g$). Bei $\vec n\parallel\pm x_g$ ist $t=0$. Festlegung: ist $\lVert t\rVert<\tau$ ($\tau=0{,}1$, entspricht $\vartheta_x<5{,}74°$), wird $a=y_g$ verwendet (Kennzeichen `tangentialachse_ersatz`). Beweis, dass $y_g$ dann nie ebenfalls ausfällt: $\lVert t_x\rVert^2+\lVert t_y\rVert^2=2-(n_x^2+n_y^2)\ge1$, also $\lVert t_y\rVert^2\ge 1-\tau^2>0{,}99$. Der Wert $\tau=0{,}1$ ist eine **Konvention** ohne Beleg (U1); er wirkt nur auf Flächen, die fast senkrecht zur $x_g$-Achse stehen, und macht dort $R$ unstetig (Sprung um eine Drehung um $\vec n$, Betrag der Komponenten $v'_z$ und $\lvert v'_{x}\rvert^2+\lvert v'_{y}\rvert^2$ bleiben unverändert).

Verworfene Alternative: kürzeste Drehung $z_g\to\vec n$ (Rodrigues). Sie ist ebenfalls eindeutig, aber für $\vec n=-z_g$ singulär und für den Nutzer weniger leicht zu beschreiben (Drehachse $z_g\times\vec n$). Die Konstruktion (3.2) ist **Herleitung ohne Literaturbeleg**; ein Beleg ist nicht bestätigt, Volltext benötigt (RA-1).

### 3.3 Anwendung [A]

**Komplexe Amplituden.** $R$ ist reell, die Transformation wirkt linear auf Real- und Imaginärteil getrennt: $\hat v'=R\hat v$ mit $\hat v=a+ib\Rightarrow\hat v'=Ra+iRb$. Daraus:
- $\lVert\hat v'\rVert=\lVert\hat v\rVert$ (Hermite-Norm), $\sum_c\hat v'^2_c=\hat v^\mathsf T R^\mathsf TR\,\hat v=\sum_c\hat v_c^2$ (komplexe Bilinearform, **nicht** konjugiert). Damit sind $\lvert\hat v\rvert_\mathrm{3D}$, `auslenkung_max`, `auslenkung_min` (FG-02 3.6) und die Bahnellipse (Halbachsen, Drehsinn bezüglich $\vec n$) **invariant**; die Achsrichtung $e_\mathrm{max}$ dreht sich mit ($e'_\mathrm{max}=Re_\mathrm{max}$).
- Eine linear polarisierte Bewegung $\hat v=e^{i\varphi}u$, $u\in\mathbb R^3$, bleibt linear: $\hat v'=e^{i\varphi}Ru$, alle lokalen Phasen sind $\varphi$ oder $\varphi\pm\pi$.
- Die lokale z-Komponente ist $v'_z=\vec n\cdot\hat v$ (FG-03 5.2), $\lvert v'_x\rvert^2+\lvert v'_y\rvert^2=\lVert\hat v_t\rVert^2$ ($=$ `betrag_tangential_psv`) [N, Anhang: Abweichung 9·10⁻¹⁶ gegen `bezug3d.zerlege`].
- **Phase und Betrag einer Komponente ändern sich nicht „mitgedreht“:** Betrag und Phase von $v'_x$ sind $\lvert\sum_jR_{xj}\hat v_j\rvert$ und $\arg\sum_jR_{xj}\hat v_j$. Es muss immer das **komplexe** Spektrum je Linie transformiert werden, nie $\lvert\hat v\rvert$ allein.

**Spektren.** Je Frequenzlinie $k$: $\hat v'_{pk}=R\,\hat v_{pk}$, Feld $(P,3,K)$ mit `einsum`. Transformierbar sind genau die **in der Antwortkomponente linearen** Größen: CP$_{c,\mathrm{ref}}$, CPH$_c$ ($=\mathrm{CP}_c/\sqrt{\mathrm{AP}_\mathrm{ref}}$, Referenzfaktor nicht von $c$ abhängig, FG-02 3.1), H1$_c$ (FG-02). **Nicht** transformierbar (fail-closed, Hinweis statt Zahl): AP und $\sqrt{\mathrm{AP}}$ (bräuchte die $3\times3$-Kreuzspektren der Vib-Komponenten, nicht in der Datei), ABS, $\lvert\cdot\rvert$ aus Betragsmittelung, H2, Hv, Kohärenz $\gamma^2$ der lokalen Komponente, PSV-Banddaten, Punktmittel aus Beträgen. Das Betragsmittel über Punkte ($M^\mathrm{Betrag}$, FG-02) wird **nach** der Transformation neu gebildet; nur das komplexe arithmetische Mittel vertauscht mit $R$ (Variante E).

**Orte.** Freie Vektoren (Schnelle, Auslenkung $\hat d'=R\hat d$) werden nur gedreht. Orte: $r'=R\,(r-r_{p_0})$ mit dem gewählten Punkt als Ursprung; für die Darstellung ohne Verschiebung genügt $r'=Rr$. Einheit m.

**Variante E (Voreinstellung L1) und P.** R-070 spricht von **einem** Messpunkt und einem lokalen System: Variante E nimmt $R=R(\vec n_{p_0})$ für **alle** Punkte. Variante P nimmt je Punkt $R_p=R(\vec n_p)$ (jeder Punkt hat „sein“ lokales System; entspricht der Normal-/Tangentialzerlegung von FG-03 5.2, ergänzt um x', y'). Beispiel Kugel (RF-L4): Radiale Bewegung $\hat v=\vec n_p$ ergibt in P überall $(0,0,1)$, in E am Nachbarpunkt $(0{,}148;0{,}090;0{,}985)$.

### 3.4 Wirkung auf MAC und Kennwerte [A, N]

- **MAC.** Variante E: $R$ gleich für alle Punkte, also wirkt auf den gestapelten Vektor die unitäre Matrix $I_P\otimes R$. Nach FG-05 3.2 (Eigenschaft 3) ist der MAC **invariant**, wenn A und B mit **demselben** $R$ transformiert werden (RF-L6: 0,9871491758 vorher und nachher). Variante P: invariant, wenn je Punkt dieselbe $R_p$ in A und B (ebenfalls erfüllt, RF-L6, bei gleichen Normalen). Werden A und B mit **verschiedenen** $R$ transformiert (z. B. Punkt in A und B verschieden gewählt oder Normalen aus verschiedener Geometrie), ändert sich der MAC; derselbe Vektor ergibt dann 0,507 statt 1 (RF-L6). **Regel:** Der MAC zweier Messungen wird entweder im Ursprungs-KS oder mit einem gemeinsamen $R$ gebildet. Ein MAC über nur eine lokale Komponente (z. B. nur $v'_z$) ist **nicht** invariant und ein anderer Kennwert als der 3D-MAC.
- **Resonanzfrequenz und Dämpfung.** Modale Größen sind Eigenschaft der Struktur, nicht des KS: Bei einer isolierten Mode ist $H(\omega)=\phi\,g(\omega)$ mit festem $\phi\in\mathbb R^3$, also $H'=R\phi\,g(\omega)$: dieselbe Spitzenlinie und dasselbe $\zeta$ in jeder Komponente, nur der Betrag ändert sich um den Faktor $(R\phi)_c/\phi_c$ (RF-L7). Praktische Abweichung: eine lokale Komponente nahe einem Knoten ($(R\phi)_c\approx0$) hat schlechtes Signal-Rausch-Verhältnis, und bei benachbarten Moden verschiebt sich die Spitze je Komponente, weil sich die Linearkombination ändert (FG-03 3.4, Kennzeichen `nachbarmode`). Empfehlung für die Kennwerttabelle (R-075): Frequenz und $\zeta$ werden aus der Betragsgröße $\lvert\hat v\rvert_\mathrm{3D}$ oder je Komponente im Ursprungs-KS gebildet und bleiben so vom KS unabhängig; im lokalen KS kommen nur **Amplituden je Komponente** hinzu (L4).
- **Amplituden** je Komponente: ändern sich wie $(R\hat v)_c$; $\lvert\hat v\rvert_\mathrm{3D}$ nicht.

### 3.5 Wirkung der Unsicherheit der Normalen [A, N]

Ein Winkelfehler $\delta$ der Normalen verfälscht in erster Ordnung die lokalen tangentialen Komponenten um $\delta\cdot\hat v'_z$ (Leckage der Normalenbewegung); $\hat v'_z$ ändert sich um $\delta\cdot\lVert\hat v'_t\rVert$ und $\tfrac12\delta^2\hat v'_z$. Beispiel: $\delta=2°$, $\lvert\hat v'_x\rvert/\lvert\hat v'_z\rvert\approx\sin\delta=3{,}5\%$. In der Beispieldatei hat die reine z-Bewegung wegen der Neigung von 3,1° (Label 296) lokal $v'_{x,y}=(+4{,}6\%;-2{,}9\%)$ von $v_z$ (Betrag $\sin3{,}1°=5{,}4\%$) [N]; die Normalenbewegung dominiert (η ≈ 0,995), die lokalen **tangentialen** Komponenten sind deshalb genau so verlässlich wie die Normale selbst. Alternativer Schätzer (PCA der 9 nächsten Nachbarpunkte) weicht von der Elementnormalen an der Beispieldatei im Median um 0,24°, maximal um 2,2° (Randpunkte) ab [N, nicht Teil der Sollwerte]: der Fehler von $v'_{x,y}$ kann dort bis zu 3,8 % von $\lvert v'_z\rvert$ betragen.

## 4 Ergebnisformeln (Zusammenfassung)

1. $\vec n\leftarrow\vec n/\lVert\vec n\rVert$; $\vec n\leftarrow-\vec n$ falls $\vec n\cdot e_\mathrm{ref}<0$ (FG-03 5.1).
2. $a=x_g$; $t=a-(a\cdot\vec n)\vec n$; falls $\lVert t\rVert<0{,}1$: $a=y_g$ und $t$ neu.
3. $e_{x'}=t/\lVert t\rVert$, $e_{y'}=\vec n\times e_{x'}$, $e_{z'}=\vec n$; $R=[e_{x'};e_{y'};e_{z'}]$ (Zeilen).
4. $\hat v'_{k}=R\,\hat v_k$ je Linie, Einheit unverändert; $r'=R(r-r_{p_0})$ in m.
5. Umkehr: $\hat v=R^\mathsf T\hat v'$. Verkettung mit M12: $\hat v'=R\,D\,\hat v^\mathrm{roh}$ (beide reell, $D$ und $R$ Drehungen).
6. Umkehr der Normalenrichtung: $R\to\mathrm{diag}(1,-1,-1)\,R$ ($v'_x$ gleich, $v'_y,v'_z$ wechseln das Vorzeichen; Beträge und $\eta$ gleich) [N].

## 5 Referenzfälle (Tests)

Skalen: Alle analytischen Fälle rechnen in float64; Rundungsfehler liegen bei $10^{-16}$, Toleranz $10^{-12}$ lässt vier Größenordnungen Reserve (wie FG-03 RF-G1). Zufallsfälle: Seed 20261216, `numpy.random.default_rng`; geprüft werden **Relationen**, nicht die unten genannten Zufallswerte (der Strom von `default_rng` ist über NumPy-Versionen nicht garantiert).

| ID | Eingang | Sollwert | Toleranz |
|---|---|---|---|
| RF-L1 | $\vec n=(0,0,1)$ | $R=I$; $\hat v'=\hat v$ | `array_equal` (exakt: $t=x_g$, Kreuzprodukt ohne Rundung) |
| RF-L2 | Ebene 30° um y geneigt (FG-03 RF-G1): $\vec n=(0{,}5;0;\sqrt3/2)$; $\hat v=(0{,}3+0{,}1i;\,0{,}2i;\,1)$ | $R=\begin{pmatrix}0{,}8660254038&0&-0{,}5\\0&1&0\\0{,}5&0&0{,}8660254038\end{pmatrix}$; $\hat v'=(-0{,}2401923789+0{,}0866025404i;\ 0{,}2i;\ 1{,}0160254038+0{,}05i)$; $\lVert\hat v'\rVert=\lVert\hat v\rVert=1{,}0677078252$; $\sqrt{\lvert v'_x\rvert^2+\lvert v'_y\rvert^2}=0{,}3243337461$ (= FG-03 RF-G1) | atol 5e-11 für die auf 10 Nachkommastellen gerundeten Tabellenwerte |
| RF-L3 | $\vec n=(\sin45°\cos60°;\sin45°\sin60°;\cos45°)=(0{,}3535533906;0{,}6123724357;0{,}7071067812)$ | $e_{x'}=(0{,}9354143467;-0{,}2314550249;-0{,}2672612419)$, $e_{y'}=(0;0{,}7559289460;-0{,}6546536707)$, $e_{z'}=\vec n$; $R\vec n=(0,0,1)$; $\det R=1$. Hin und zurück: $\hat v'=(0{,}1+0{,}2i;\,-0{,}3i;\,1+0{,}5i)\Rightarrow\hat v=R^\mathsf T\hat v'=(0{,}4470948253+0{,}3638595646i;\ 0{,}5892269332+0{,}0331165291i;\ 0{,}6803806570+0{,}4964972434i)$ | atol 5e-11 für die auf 10 Nachkommastellen gerundeten Tabellenwerte; $\lVert RR^\mathsf T-I\rVert_\infty\le10^{-12}$ |
| RF-L4a | Kugelpunkt, $\vartheta=40°,\varphi=25°$, $\vec n=(0{,}5825634161;0{,}2716537823;0{,}7660444431)$ (Kugel: $\vec n$ = Radiusvektor/R); radiales Atmen $\hat v=\vec n_p$ | Variante P: überall $\hat v'=(0,0,1)$. $R_0=\begin{pmatrix}0{,}8127852522&-0{,}1947077103&-0{,}5490619649\\0&0{,}9424930398&-0{,}3342257768\\0{,}5825634161&0{,}2716537823&0{,}7660444431\end{pmatrix}$. Variante E am Punkt $\vartheta=50°,\varphi=25°$: $\hat v'=(0{,}1483283252;\,0{,}0902906282;\,0{,}9848077530)$ ($v'_z=\cos10°$) | atol 5e-11 für die auf 10 Nachkommastellen gerundeten Tabellenwerte |
| RF-L4b | Kugel $R=0{,}5$ m, $\vartheta\in[20°,60°]$, $\varphi\in[0°,90°]$, Raster $h=5°$ (Vierecke wie FG-03 5.1), Innenpunkte | Winkel Netznormale gegen Radialrichtung $\le0{,}3°$ (beobachtet 0,234°; $h=2{,}5°$: 0,066°, also $\propto h^{1{,}8}$, Diskretisierung); radiales Atmen am Mittelpunkt: $\lvert v'_{x,y}\rvert\le\sin0{,}3°=5{,}2\cdot10^{-3}$ (beobachtet $1{,}4\cdot10^{-3}$; $1{,}8\cdot10^{-3}$), $v'_z\ge0{,}99998$ | Winkel $\le0{,}3°$ (Begründung: Diskretisierungsfehler, nicht Rundung); sonst wie links |
| RF-L5a | $\vec n=(1,0,0)$ ($\parallel x_g$, Ersatzachse) | $R=\begin{pmatrix}0&1&0\\0&0&1\\1&0&0\end{pmatrix}$; Kennzeichen `tangentialachse_ersatz` und `orientierung_unsicher` ($\vec n\cdot e_\mathrm{ref}=0$) | atol 1e-15 |
| RF-L5b | $\vec n=(0,1,0)$ | $R=\begin{pmatrix}1&0&0\\0&0&-1\\0&1&0\end{pmatrix}$, kein Ersatz; `orientierung_unsicher` | atol 1e-15 |
| RF-L5c | Schwelle: $\vec n$ um 5° bzw. 6° zur $x_g$-Achse geneigt (in der x–z-Ebene, $e_\mathrm{ref}=+z_g$) | 5°: $\lVert t\rVert=0{,}0872<0{,}1$ → Ersatzachse; 6°: $0{,}1045$ → keine. In beiden Fällen $\lVert RR^\mathsf T-I\rVert_\infty\le10^{-12}$, $\det R=+1$ | wie links |
| RF-L5d | $\vec n=(0,0,-1)$, $e_\mathrm{ref}=+z_g$ | wird auf $(0,0,1)$ ausgerichtet; $R=I$. Mit $e_\mathrm{ref}=-z_g$: $R=\mathrm{diag}(1,-1,-1)$ | exakt |
| RF-L5e | $2\vec n$ aus RF-L2 | gleiches $R$ wie RF-L2; Hinweis „nicht normiert“ (Abweichung $>10^{-6}$) | atol 1e-15 |
| RF-L5f | $\vec n=(0,0,0)$; mit NaN; mit Inf; Form $(2,)$ | `ValueError` | – |
| RF-L5g | $\hat v=(\mathrm{NaN},1,1)$, beliebiges $R$ | **alle drei** lokalen Komponenten NaN (auch bei Nullkoeffizienten, $0\cdot\mathrm{NaN}=\mathrm{NaN}$; entspricht „Punkt scheidet als ganzer Punkt aus“, FG-05 3.3) | – |
| RF-L6 | 30 Punkte, Zufallsformen $\phi,\psi$ (Seed 20261216), $R$ aus $\vartheta=37°,\varphi=110°$ | $\mathrm{MAC}(\phi R^\mathsf T,\psi R^\mathsf T)=\mathrm{MAC}(\phi,\psi)$ (beobachtet 0,9871491758); Variante P mit je Punkt gleichem $R_p$ gleich; verschiedene $R$ für A und B (zweites $R$ aus $\vartheta=20°,\varphi=-40°$): MAC $<1-10^{-3}$ (beobachtet 0,5072625138); $\lvert\hat v\rvert_\mathrm{3D}$, `auslenkung_max/min` je Punkt gleich | Relation rtol 1e-12; Ellipse-Kennwerte rtol 1e-10 (Kürzung bei `auslenkung_min`: beobachtet $2\cdot10^{-14}$) |
| RF-L7 | SDOF-Mobilität $g=i\omega/(\omega_r^2-\omega^2+2i\zeta\omega_r\omega)$, $f_r=100$ Hz, $\zeta=0{,}01$, $u=(0{,}3;0{,}2;1)$, $R$ aus RF-L2-ähnlichem 30°-Fall ($\vartheta=30°,\varphi=0$); Raster 0,05 Hz | Spitzenlinie in **allen** drei Komponenten gleich (Index 400 = 100 Hz), global und lokal; Spitzenverhältnis lokal/$\max\lvert g\rvert$ $=\lvert Ru\rvert=(0{,}2401923789;\,0{,}2;\,1{,}0160254038)$; Halbwertsbreite-$\zeta$ je Komponente gleich | Index exakt; Verhältnis rtol 1e-12 |
| RF-L8 | Beispieldatei `Input/20261012_ref_Mitte.svd`, Punktindex 80 (Label 296) | $\vec n=(-0{,}0458040141;\,0{,}0290315714;\,0{,}9985284974)$, Neigung 3,1086°; $R$ wie im Anhang; $R=\begin{pmatrix}0{,}9989504454&0{,}0013311596&0{,}0457846669\\0&0{,}9995776087&-0{,}0290620736\\-0{,}0458040141&0{,}0290315714&0{,}9985284974\end{pmatrix}$; **kein Sollwert aus PSV** (keine PSV-Referenzausgabe vorhanden). Dient nur als Regressionswert der Kette Datei → Normale → $R$ | rtol 1e-9 (deterministische Rechnung aus den float32-Koordinaten der Datei; nur Plattformrundung) |

## 6 Gültigkeit und Randfälle (fail-closed)

**Voraussetzungen.** (V1) Linearität der Messgröße in der Antwortkomponente: nur CP, CPH, H1 (Abschnitt 3.3). (V2) M12: 3D-Komponenten liegen im selben KS wie die Koordinaten; **nicht am Gerät bestätigt**, nur das z-Indiz liegt vor, die x/y-Orientierung ist ungeprüft. Ergebnis ohne Bestätigung nur mit Hinweis „M12 Annahme“ anzeigen. (V3) Normale aus Netz: Qualität nach 3.5.

| Fall | Verhalten |
|---|---|
| gewählter Punkt ohne Element, Normalensumme 0, entartetes Element (NaN-Normale aus `punkt_normalen`) | `ValueError`/Meldung „kein lokales KS“; **keine** stille Ersatz-Identität; Hinweistext aus `punkt_normalen` mitgeben |
| $\vec n=0$, NaN, Inf, falsche Form | `ValueError` |
| nicht normiert, $\lVert\vec n\rVert\ne1$ | normieren; Hinweis bei Abweichung $>10^{-6}$ |
| $\vec n\cdot e_\mathrm{ref}<0$ | umkehren (FG-03 5.1). Bei $\lvert\vec n\cdot e_\mathrm{ref}\rvert<0{,}1$ Kennzeichen `orientierung_unsicher` (Seite der Normalen nicht belegt); Bei $\vec n\cdot e_\mathrm{ref}=0$ gilt $\mathrm{sign}=+1$ (wie `element_normalen`) |
| Normale zeigt „zur“ oder „von“ der Fläche | Es gibt nur die Aussage „auf $e_\mathrm{ref}$ ausgerichtet“ (Scankopf-Seite, M13 plausibel). Ob das die Außennormale eines Körpers ist, folgt aus der Datei nicht (Knotenreihenfolge nicht belegt). Option „Normale umkehren“ (Abschnitt 4, Formel 6) vorsehen |
| $\lVert t\rVert<0{,}1$ | Ersatzachse $y_g$, Kennzeichen |
| Eingangsfeld mit NaN in einer Komponente | alle drei lokalen Komponenten NaN (RF-L5g) |
| AP, ABS, H2, Hv, $\gamma^2$, Band- und Punktmittelwerte aus Beträgen | nicht transformierbar: Anzeige „–“ mit Hinweis, nie unverändert im lokalen KS ausgeben (Verwechslung wäre ein stiller Fehler) |
| Phase ungültig (`phase_gueltig = False`) | keine Transformation (nur $\sqrt{\mathrm{AP}}$ vorhanden, nicht transformierbar) |
| Sicherheitsgrad | höchstens „plausibel“ (Koordinaten, Elemente plausibel; M12 Annahme); in der Oberfläche unverändert anzeigen (KONVENTIONEN) |
| Gekrümmte Fläche, Raster grob | Normale ist Mittelwert über die angrenzenden Elemente; Randpunkte bis zum halben Winkelschritt geneigt (FG-03 RF-G3) |

## 7 Beobachtungen am vorhandenen Code (nicht Teil der Aufgabe; für Umsetzung und Fachabnahme)

- `bezug3d.zerlege` und R aus Abschnitt 3.2 sind konsistent: $v'_z=v_\mathrm{normal}$ und $\sqrt{\lvert v'_x\rvert^2+\lvert v'_y\rvert^2}=$ `betrag_tangential_psv` (Abweichung $\le9\cdot10^{-16}$ an 135 Zufallsvektoren der Beispielgeometrie). Der Umsetzer kann `punkt_normalen` unverändert nutzen.
- `AnnahmenStufe2.e_ref` (M13) ist die richtige Bezugsrichtung; kein zweiter Parameter nötig.
- Reihenfolge der Transformationen: erst $D$ (M12), dann $R$. $R$ ist im Geometrie-KS definiert.

## 8 Entscheidungen und offene Fragen

| ID | Frage | Voreinstellung | blockierend? |
|---|---|---|---|
| L1 | Ein lokales System für **alle** Punkte (Variante E, Wortlaut R-070) oder je Punkt ein eigenes (Variante P)? | E | nein |
| L2 | Tangentialachse $x'$: Projektion der globalen x-Achse (Voreinstellung), PSV-Konvention, oder vom Nutzer wählbare Richtung? Das PSV-Verhalten ist **nicht belegt** (Handbuch PSV: keine Beschreibung eines lokalen Normalen-KS gefunden; Basic Engine Manual: `PolyMathLib~Transform3DProcessing` beschreibt nur die Transformation zwischen zwei 3D-KS aus ≥ 3 Punktpaaren (CalculateTransformation, Transform3DPoints, TransformationQuality), **keine** Normalenberechnung und **keine** Achsenwahl; Fundstelle: Textfassung `in_progress/analysen/polytec-chm-text/basic-engine-manual/`, Recherche REC-FG06 [H]) | Projektion $x_g$, $\tau=0{,}1$ | nein |
| L3 | Normalenquelle: Elementnormalen der Datei (vorhanden, Voreinstellung); in der .svd ist keine Normale lesbar. PSV-eigene Normalenberechnung [H, REC-FG06, Basic Engine Manual]: `GeometryProcessing~CalculateNormals` und `IMeasurementLocations2.CalculateNormals` mitteln die Normalen der zugehörigen Dreiecke zur Punktnormalen (Gewichtung, Normierung, Ausrichtung nicht beschrieben). Dokumentierte COM-Eigenschaft `POLYFILELib~MeasurementLocation.Normal` (lesen/schreiben, „in the coordinate system of the measurement object“, NaN bei fehlender Information): Herkunft und Ausrichtung nicht beschrieben; ob die .svd sie enthält, nicht belegt. Ergänzt den Befund „nicht lesbar“, relativiert ihn nicht. Abgleich mit der PSV-Anzeige am Gerät empfohlen | Elementnormale (FG-03 5.1) | nein |
| L4 | Welche Auswertungen werden umgerechnet: Spektren (CPH, H1, CP), Schwingform, Animation, Bahnellipse, Amplituden je Komponente (Voreinstellung); Frequenz und $\zeta$ der Kennwerttabelle bleiben aus der Betragsgröße bzw. dem Ursprungs-KS | wie genannt | nein |
| L5 | Darf der Sicherheitsgrad „plausibel“ gelten, solange M12 nur als Annahme vorliegt (x/y am Gerät nicht bestätigt)? | ja, mit Hinweis „M12 Annahme“ | nein; **Hardwaretest** zur Bestätigung (Prüfkörper mit bekannter Neigung, Nutzer) |
| L6 | Option „Normale umkehren“ anbieten? | ja | nein |

Entwurfsentscheidung mit Alternativen (ADR nach Freigabe): Wahl der Tangentialachsen (Projektion $x_g$ gegen kürzeste Drehung gegen nutzerdefiniert) und Variante E gegen P.

## 9 Quellen

- polytec2022psvhandbuch (in `literatur.bib`): Software-Handbuch PSV, Version 10.1, S. 6-52 (Koordinaten im Objekt-KS des 3D-Abgleichs, sonst Scankopfsystem), S. 9-25 (Koordinatentransformation beim Zusammenführen zu 3D-Signalen), S. 5-22 (Objektsystem), S. 4-14 (Scankopfsystem: z entgegen der Strahlrichtung). [H] Seitenzahlen aus dem extrahierten Text des PDF unter `Input/literatur/polytec/Handbücher/Software Handbuch PSV.pdf`; Abbildungen nicht ausgewertet.
- Herleitung eigen [A]: Abschnitt 3.2 bis 3.5.
- Interne Fachgrundlagen: FG-02 (2.1 bis 2.4, 3.1, 3.6), FG-03 (4.1, 5.1 bis 5.3, 7, M12 bis M14), FG-04 Nachtrag 1, FG-05 (3.2, 3.3).
- Rechercheaufträge: **RA-1** Lehrbuch- oder Aufsatzbeleg für die Konstruktion einer Orthonormalbasis aus einer Einheitsnormalen (Kandidat Duff et al. 2017 ist **nicht bestätigt**, nur Suchtreffer, nicht als Beleg zitiert; Status: Herleitung ohne Literaturbeleg, Volltext benötigt). **RA-2** erledigt durch REC-FG06 (Basic Engine Manual, Textfassung `in_progress/analysen/polytec-chm-text/basic-engine-manual/`): Normalenberechnung nur als Dreiecksmittelung beschrieben, keine Achsenwahl dokumentiert.

## 10 Offene Punkte und Unsicherheiten

- **U1** Schwelle $\tau=0{,}1$ der Ersatzachse ist Konvention ohne Beleg.
- **U2** M12 (Komponenten im Geometrie-KS) ist nur für z indiziert; x/y-Orientierung und Vorzeichen am Gerät unbestätigt.
- **U3** Bedeutung der Komponente „Ursprung“ in `Info/Geometry/Components` offen; `APS_Mixed/ScanObjects` nicht entschlüsselt (kann theoretisch Normalen enthalten, die Struktur (1, 3, k) spricht dagegen).
- **U4** PSV-eigene Normale: nur Dreiecksmittelung beschrieben, Gewichtung/Ausrichtung unbekannt; Achsenwahl eines lokalen KS nicht dokumentiert; Abweichung von der Elementnormalen möglich (Größenordnung 0,2° bis 2° gegenüber PCA, an Randpunkten).
- **U5** Zufallswerte in RF-L6 sind nur indikativ.
- Die Zerlegung nutzt zeitgleiche Phasen mehrerer Komponenten. Für Betriebsschwingformen mit verschiedenen Komponenten-Latenzen (Kanalverzögerung der 3D-Köpfe) wurde nichts geprüft.

## Anhang: Prüfskript

Das Skript liegt im Scratchpad (nicht im Repository) und wurde mit Python 3, NumPy 2.5.3 ausgeführt (`python3 -I`); der letzte Block liest die Beispieldatei und importiert read-only aus `software/src`.

```python
"""FG-06 Pruefskript: lokales Koordinatensystem aus der Flaechennormalen (R-070).
Nur numpy. Ausgabe: Sollwerte der Referenzfaelle RF-L1 ... RF-L10."""
import numpy as np

TAU = 0.1          # Schwelle der Ersatzachse
ORTH_TOL = 1e-12   # Selbstpruefung R R^T = I

def lokales_ks(n, e_ref=(0.0, 0.0, 1.0), tau=TAU):
    """R (3,3): v_lokal = R @ v_global; Zeilen = e_x', e_y', e_z' (im Geometrie-KS).
    Rueckgabe: R, n_ausgerichtet, ersatz(bool), unsicher(bool), normiert_hinweis(bool)"""
    n = np.asarray(n, dtype=np.float64)
    if n.shape != (3,) or not np.all(np.isfinite(n)):
        raise ValueError("n muss endlicher 3-Vektor sein")
    L = np.linalg.norm(n)
    if not L > 0:
        raise ValueError("Nullvektor")
    hinweis = abs(L - 1.0) > 1e-6
    n = n / L
    e = np.asarray(e_ref, dtype=np.float64); e = e / np.linalg.norm(e)
    p = n @ e
    if p < 0:
        n = -n
    unsicher = abs(p) < 0.1
    ersatz = False
    for k, a in enumerate((np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))):
        t = a - (a @ n) * n
        lt = np.linalg.norm(t)
        if lt >= tau:
            ersatz = k == 1
            break
    ex = t / lt
    ey = np.cross(n, ex)
    R = np.vstack([ex, ey, n])
    assert np.max(np.abs(R @ R.T - np.eye(3))) <= ORTH_TOL and np.linalg.det(R) > 0
    return R, n, ersatz, unsicher, hinweis

def unit(th, ph):
    return np.array([np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)])

def mac(a, b):
    a = a.ravel(); b = b.ravel()
    return abs(np.vdot(a, b))**2 / (np.vdot(a, a).real * np.vdot(b, b).real)

np.set_printoptions(precision=10, suppress=True, linewidth=140)
print("== RF-L1: n = +z ==")
R, *_ = lokales_ks([0, 0, 1]); print(R, "exakt I:", np.array_equal(R, np.eye(3)))

print("== RF-L2: Ebene 30 Grad um y (RF-G1 aus FG-03) ==")
n = np.array([0.5, 0, np.sqrt(3)/2]); R, *_ = lokales_ks(n); print(R)
v = np.array([0.3+0.1j, 0.2j, 1.0]); vl = R @ v; print("v_lokal", vl)
print("|v_t|", np.sqrt(abs(vl[0])**2+abs(vl[1])**2), " |v_t|^2-Summe Kontrolle 0.3243337461")
print("Normen", np.linalg.norm(v), np.linalg.norm(vl))

print("== RF-L3: n = 45 Grad geneigt, Azimut 60 Grad ==")
n = unit(np.radians(45), np.radians(60)); R, *_ = lokales_ks(n)
print("n", n); print(R); print("R n", R @ n, " det", np.linalg.det(R), " ex.n", R[0] @ n)
print("e_x = Projektion von x_g:", R[0], " ex . y_g Vorzeichen", R[0, 1])
vsoll = np.array([0.1+0.2j, -0.3j, 1.0+0.5j]); vg = R.T @ vsoll
print("v_global", vg, " Rueckweg", R @ vg, " soll", vsoll)
print("Ellipse-Invarianz:", [float(np.sqrt(np.sum(abs(x)**2))) for x in (vg, R@vg)],
      abs(np.sum(vg**2)), abs(np.sum((R@vg)**2)))

print("== RF-L4: Kugelpunkt ==")
th0, ph0 = np.radians(40), np.radians(25); n0 = unit(th0, ph0); R0, *_ = lokales_ks(n0)
print("n0", n0); print(R0)
print("R0 n0", R0 @ n0)
th1 = np.radians(50); n1 = unit(th1, ph0); print("n1.n0", n1 @ n0, np.cos(np.radians(10)))
print("Variante E: R0 n1 =", R0 @ n1, "   Variante P: R1 n1 =", lokales_ks(n1)[0] @ n1)
print("R0 e_theta (Meridian):", R0 @ np.array([np.cos(th0)*np.cos(ph0), np.cos(th0)*np.sin(ph0), -np.sin(th0)]))
# Netz: Kugel R=0.5, theta 20..60, phi 0..90, Schritt h
def kugel_fehler(hgrad):
    h = np.radians(hgrad); R_ = 0.5
    ths = np.arange(np.radians(20), np.radians(60)+1e-9, h); phs = np.arange(0, np.radians(90)+1e-9, h)
    nt, npp = len(ths), len(phs)
    X = np.array([[R_*unit(t, p) for p in phs] for t in ths]).reshape(-1, 3)
    idx = lambda i, j: i*npp + j
    A = np.zeros((len(X), 3))
    for i in range(nt-1):
        for j in range(npp-1):
            q = [idx(i, j), idx(i+1, j), idx(i+1, j+1), idx(i, j+1)]
            p = X[q]; c = np.cross(p[2]-p[0], p[3]-p[1]); c = c*np.sign(c @ [0, 0, 1])
            for k in q: A[k] += 0.5*np.linalg.norm(c) * c/np.linalg.norm(c)
    nP = A/np.linalg.norm(A, axis=1)[:, None]
    err = []
    for i in range(1, nt-1):
        for j in range(1, npp-1):
            nn = X[idx(i, j)]/R_
            err.append(np.degrees(np.arccos(np.clip(nP[idx(i, j)] @ nn, -1, 1))))
    # lokale Komponenten eines radialen Atmens: v = A*n(p) am Mittelpunkt
    ci, cj = nt//2, npp//2; Rl = lokales_ks(nP[idx(ci, cj)])[0]
    vl = Rl @ (1.0*(X[idx(ci, cj)]/R_))
    return max(err), vl, np.degrees(ths[ci]), np.degrees(phs[cj])
for hg in (5.0, 2.5):
    m, vl, tc, pc = kugel_fehler(hg); print(f"h={hg} Grad: max Normalenwinkelfehler innen {m:.6f} Grad; lokal(radial) am Punkt ({tc:.1f},{pc:.1f}): {vl}")

print("== RF-L5: Randfaelle der Tangentialachse ==")
R, n_, ers, uns, hin = lokales_ks([1, 0, 0]); print("n=+x:", R.tolist(), "ersatz", ers, "unsicher", uns)
R, n_, ers, uns, hin = lokales_ks([0, 1, 0]); print("n=+y:", R.tolist(), "ersatz", ers, "unsicher", uns)
R, n_, ers, uns, hin = lokales_ks([0, 0, -1]); print("n=-z, e_ref +z -> ausgerichtet", n_, "R=I:", np.array_equal(R, np.eye(3)))
R, n_, ers, uns, hin = lokales_ks([0, 0, -1], e_ref=(0, 0, -1)); print("n=-z, e_ref -z:", R.tolist())
for ang in (5.0, 6.0):
    n = np.array([np.cos(np.radians(ang)), 0, np.sin(np.radians(ang))])  # Winkel zur x-Achse
    R, n_, ers, uns, hin = lokales_ks(n, e_ref=(0, 0, 1)); print(f"Neigung {ang} Grad von +x: ersatz={ers}, sin={np.sin(np.radians(ang)):.4f}, orth={np.abs(R@R.T-np.eye(3)).max():.1e}")
n = np.array([1, 0.0, 0.0]); R, n_, ers, uns, hin = lokales_ks(n, e_ref=(0, 0, 1)); print("n.e_ref=0 -> unsicher", uns)
print("Spiegelung n -> -n (e_ref +x): ")
Ra = lokales_ks([0.3, 0.2, np.sqrt(1-0.13)])[0]; Rb = lokales_ks([-0.3, -0.2, -np.sqrt(1-0.13)], e_ref=(0, 0, -1))[0]
print(np.round(Rb @ Ra.T, 12))
Rn = lokales_ks([0.3, 0.2, np.sqrt(1-0.13)])[0]
for bad in ([0, 0, 0], [np.nan, 0, 1], [np.inf, 0, 0], [1, 2]):
    try: lokales_ks(bad); print("kein Fehler", bad)
    except ValueError as e: print("ValueError", bad, e)
R2, _, _, _, hin = lokales_ks(2*np.array([0.5, 0, np.sqrt(3)/2])); print("nicht normiert: gleiche R wie L2:", np.allclose(R2, lokales_ks([0.5, 0, np.sqrt(3)/2])[0], atol=1e-15), "Hinweis", hin)
print("NaN-Ausbreitung:", lokales_ks([0.5, 0, np.sqrt(3)/2])[0] @ np.array([np.nan, 1, 1]))

print("== RF-L6: Invarianten und MAC ==")
rng = np.random.default_rng(20261216)
P = 30
phi = rng.normal(size=(P, 3)) + 1j*rng.normal(size=(P, 3))
psi = phi + 0.1*(rng.normal(size=(P, 3)) + 1j*rng.normal(size=(P, 3)))
R = lokales_ks(unit(np.radians(37), np.radians(110)))[0]
print("MAC global", mac(phi, psi), " lokal (gleiches R)", mac(phi@R.T, psi@R.T))
R2 = lokales_ks(unit(np.radians(20), np.radians(-40)))[0]
print("MAC identisch, verschiedene R (A: R, B: R2):", mac(phi@R.T, phi@R2.T), " (soll < 1)")
Rpp = [lokales_ks(unit(np.radians(5+k), np.radians(7*k)))[0] for k in range(P)]
a = np.stack([Rpp[k]@phi[k] for k in range(P)]); b = np.stack([Rpp[k]@psi[k] for k in range(P)])
print("MAC punktweise Variante P (gleiche R_p):", mac(a, b))
def ell(a):
    s = np.sum(abs(a)**2, -1); q = abs(np.sum(a**2, -1)); return np.sqrt(s), np.sqrt((s+q)/2), np.sqrt(np.maximum(0, (s-q)/2))
e1 = ell(phi); e2 = ell(phi@R.T); print("Ellipse-Kennwerte max rel Diff", max(np.max(abs(x-y)/x) for x, y in zip(e1, e2)))
print("Norm je Punkt max rel", np.max(abs(np.linalg.norm(phi, axis=1)-np.linalg.norm(phi@R.T, axis=1))/np.linalg.norm(phi, axis=1)))

print("== RF-L7: einzelne Mode (SDOF) in lokalen Komponenten ==")
f = np.arange(80.0, 120.0+1e-9, 0.05); fr = 100.0; zeta = 0.01; w = 2*np.pi*f; wr = 2*np.pi*fr
g = 1j*w/(wr**2 - w**2 + 2j*zeta*wr*w)   # Mobilitaet (FG-03 3.2), mit phi_p phi_q/m = 1
u = np.array([0.3, 0.2, 1.0]); R = lokales_ks(unit(np.radians(30), 0.0))[0]
H = np.outer(g, u); Hl = H @ R.T
print("Spitze je Komponente (global) Index", np.argmax(abs(H), 0), " lokal", np.argmax(abs(Hl), 0), " Indexsoll", int(round((fr-80)/0.05)))
print("Amplitudenverhaeltnis lokal/global-u:", np.max(abs(Hl), 0)/np.max(abs(g)), " soll R u:", abs(R@u))
print("zeta aus Halbwertsbreite je lokaler Komponente (|H|/sqrt2 an der Spitze):")
for c in range(3):
    a = abs(Hl[:, c]); pk = a.max(); sel = np.where(a >= pk/np.sqrt(2))[0]
    # Halbleistungsbreite Mobilitaet: Df = 2 zeta fr (schwach gedaempft)
    print(c, (f[sel[-1]]-f[sel[0]])/(2*fr), " zeta soll", zeta)

print("== Real: Beispieldatei (nur lesend) ==")
import sys
sys.path.insert(0, "/home/user/BA_Jakob-Busch_P/software/src")
import olefile
from ldv_automation.auswertung import svd_lesen as sl
from ldv_automation.auswertung.bezug3d import element_normalen, punkt_normalen, zerlege
o = olefile.OleFileIO("/home/user/BA_Jakob-Busch_P/Input/20261012_ref_Mitte.svd")
mp = sl.dekodiere_messpunkte(o.openstream("Info/Geometry/MeasPoints").read())
el = sl.dekodiere_elemente(o.openstream("Info/Geometry/Elements").read(), 135)
X = mp.koordinaten_m; nP, h = punkt_normalen(135, element_normalen(X, el))
i = 80
R, n_, ers, uns, hin = lokales_ks(nP[i])
print("Punkt Index", i, "Label", mp.label[i], "x_m", X[i], "n", nP[i]); print(R)
print("Ersatz", ers, "unsicher", uns, " Neigung Grad", np.degrees(np.arccos(nP[i, 2])))
v = np.array([0.0+0.0j, 0.0, 1.0+0.0j]) * 1e-3
vl = R @ v; print("v_glob=(0,0,1) mm/s ->", vl, " Anteil x',y' relativ", abs(vl[:2]).max()/abs(v[2]))
rng = np.random.default_rng(1); V = rng.normal(size=(135, 3)) + 1j*rng.normal(size=(135, 3))
z = zerlege(V, nP); Rall = np.array([lokales_ks(nP[k])[0] for k in range(135)])
Vl = np.einsum("pij,pj->pi", Rall, V)
print("Vergleich zerlege(): v_z' = v_normal max Diff", np.max(abs(Vl[:, 2]-z.v_normal)), " |v_t| max Diff", np.max(abs(np.sqrt(abs(Vl[:, 0])**2+abs(Vl[:, 1])**2)-z.betrag_tangential_psv)))
```

---

**Änderungsnotiz 2026-12-16 (Paket K-B2):** Toleranz zu RF-L2, RF-L3 und RF-L4a von „atol 1e-12“ auf „atol 5e-11 für die auf 10 Nachkommastellen gerundeten Tabellenwerte“ korrigiert. Die Sollwerte sind auf 10 Nachkommastellen gerundet (Rundungsfehler bis 5e-11); 1e-12 wäre gegen sie nicht erfüllbar. Sonst keine inhaltliche Änderung.
