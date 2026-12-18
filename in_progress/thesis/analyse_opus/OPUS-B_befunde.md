# OPUS-B: Korrektur und Analyse Kapitel 2 und Abschnitte 3.1 bis 3.3

Stand 2026-12-18 · Paket OPUS-B (Überarbeitung) · Bearbeitung: wissenschaftlicher-autor (Opus)
Backup des Ausgangsstands: `/tmp/claude-0/s/873903320685/scratchpad/backup_thesis_2026-12-18/`
(Vergleich: `diff <backup>/<datei>.tex in_progress/thesis/<datei>.tex`)

Status: abgeschlossen

## Vorgehen

- Alle vier `.tex`-Dateien und die vier Belegdateien vollständig gelesen.
- Statische Prüfung: alle `\ref`/`\eqref`-Ziele existieren als Label im Thesis-Ordner; alle
  Zitierschlüssel existieren in `literatur.bib`; Prüfstände der zitierten Schlüssel abgeglichen
  (`metadaten`-Quellen stehen nur als Verweis ohne Inhaltsaussage).
- Formeln nachgerechnet: Doppler-Gleichung und Kosinusfehler (1,5/6,0/13,4 %), Tab. 3.x
  Konditionszahlen (analytisch über DᵀD = diag(1,5 sin²ϑ; 1,5 sin²ϑ; 3 cos²ϑ)), Spektrumsskalierung,
  H1/H2/γ², Rauschmodell, Zufallsfehler (0,089) und 95-%-Quantil (0,393), Momentanvektor
  |u(θ)|², Mobilität |Y|⁻², −3-dB-Wurzeln (Differenz c/m, Produkt k/m), Parabelinterpolation,
  Modellform mit R = 1/m, geometrische Summe bei abgeschnittener Impulsantwort. Keine Rechenfehler gefunden.
- Nach den Eingriffen geprüft: `\belegfehlt`/`\xrefoffen`/`\todo` je Datei identisch (Wortlaut und
  Anzahl: 7/1/0, 4/1/0, 4/0/0, 2/0/0); Zitierschlüssel unverändert (in 02 ist `polytec2025com` jetzt
  zweimal mit Folienangabe statt einmal ohne); alle Zahlen im Fließtext erhalten (entfallen sind nur
  Kennungen wie „I2“, „FG-02“, „Laborbuch 2026-11-02“, die in Kommentare gewandert sind);
  `\begin`/`\end` je Datei ausgeglichen. Nicht kompiliert.
- KI-Muster: `humanizer_audit.py --mode formal` vor und nach den Eingriffen, dazu manueller Durchgang
  mit dem Katalog (Pässe 1, 2, 3, 5). Alle Eingriffe sind im Quelltext mit `% OPUS-B:` kommentiert,
  wo Inhalt aus dem Fließtext in einen Kommentar gewandert ist.

## Skriptbefund (humanizer_audit, Modus formal)

| Datei | vorher | nachher |
|---|---|---|
| 02 | Risiko low, 0 Befunde | low, 0 |
| 03_1 | low, 0 | low, 0 |
| 03_2 | low, 0 | low, 0 |
| 03_3 | low, Konnektordichte Abs. 17 = 2, Gedankenstrich-Cluster (6) | low, nur Gedankenstrich-Cluster |

Der verbliebene „Gedankenstrich-Cluster“ in 03_3 sind Minuszeichen in Formeln (`y_{k-1}-y_{k+1}`,
`\SI{-3}{\decibel}`): Fehlalarm, nicht behandelt. Die Skripte finden keine lexikalischen KI-Marker;
die gefundenen Muster sind strukturell und nur manuell erkennbar (siehe je Datei).

---

## 02_stand_der_technik.tex

### Änderungen

| # | Vorher (Kurzzitat) | Nachher | Grund |
|---|---|---|---|
| 1 | „Zur Vertiefung der Bodenschwingungsversuche … hingewiesen; die Quelle ist nicht ausgewertet und stützt keine Aussage dieser Arbeit.“ | „Zum Standschwingungsversuch in der Luftfahrt (Ground Vibration Test) sei auf \cite{goege2007gvt} verwiesen.“ + Kommentar | Prozessvermerk im Fließtext (Muster 24/19); Fachbegriff: „Standschwingungsversuch“ ist die übliche deutsche Bezeichnung des GVT, **bitte bestätigen** |
| 2 | „… weist der Hersteller hin \cite{polytecaerospace}; ein inhaltlicher Beleg ist das nicht.“ | Satz endet nach dem Zitat; Vermerk als Kommentar | wie 1; Aussage bleibt reiner Verweis |
| 3 | „… hingewiesen; sie sind nicht ausgewertet und stützen keine Aussage dieser Arbeit.“ | „… verwiesen, die in dieser Arbeit nicht ausgewertet sind.“ | Disclaimer gestrafft, bleibt sichtbar, weil 2.4 darauf verweist |
| 4 | Bildunterschrift Tab. PSV: „(Funktionsliste nach Analysebericht I2, …; nicht am Handbuch gegengelesen)“ | „Funktionen der PSV-Software (Version~10.1) mit Bezug zu dieser Arbeit.“ + Kommentar | interne Unterlage in Bildunterschrift (stünde im Tabellenverzeichnis); die Lücke deckt das `\belegfehlt` darunter |
| 5 | „Dabei sind die Objekte … die Einstiegspunkte (Folie~9); der Betrieb erfolgt lokal …, für fremde Rechner nennt die Präsentation DCOM (Distributed COM, Folie~13) \cite{…}.“ | zwei Sätze, Folienangaben im Zitierbefehl `\cite[Folie~9]`, `\cite[Folie~13]` | Folienangaben im Freitext statt im Zitat; Nominalstil „erfolgt“ |
| 6 | „Messdateien liest der Hersteller-Zugang Polytec File Access … beschreibt den Fehler einer Zugriffsverletzung beim gleichzeitigen Öffnen“ | „Zum Lesen von Messdateien stellt der Hersteller Polytec File Access bereit … beschreibt eine Freigabeverletzung (Sharing Violation) beim gleichzeitigen Öffnen einer Datei“ | **inhaltlich**: Die Quelle nennt „Sharing violation“ (Belegdatei); „Zugriffsverletzung“ ist ein anderer Fehler (Access Violation) |
| 7 | „… \cite{starkey2013labscript,weber2021pymodaq}; sie sind hier nur als Hinweis genannt und nicht ausgewertet.“ | „…; ausgewertet sind diese Arbeiten hier nicht.“ | Disclaimer gestrafft (2.4 verweist darauf) |
| 8 | „(Exposé, Abschnitt~\xrefoffen{1.1 Motivation})“ | „(Abschnitt~\xrefoffen{1.1 Motivation})“ + Kommentar „Quelle: Exposé“ | interne Unterlage im Fließtext; Marker unverändert |
| 9 | Ein Satz mit Doppelpunkt, zwei Semikola („… nur Teilbefunde: Die Normen … ; die Herstellerunterlagen …“) | drei Sätze | Satzlänge, Lesbarkeit |
| 10 | „… weil dafür keine begutachtete Quelle gelesen wurde (siehe die Hinweise in Abschnitt~…)“ | „… weil dazu keine begutachtete Quelle ausgewertet ist (siehe die Hinweise in den Abschnitten~…)“ | Präteritum → Präsens (KONVENTIONEN); Plural bei zwei Verweisen |

### Offene inhaltliche Befunde (nicht geändert)

1. **Verweis 1.1:** Das Label `sec:motivation` existiert inzwischen in `01_einleitung.tex`. `\xrefoffen{1.1 Motivation}` kann durch `\ref{sec:motivation}` ersetzt werden (laut Auftrag Marker nicht angefasst).
2. **Prüfstand `polytec2022psvdesktop`:** Der bib-Eintrag führt nur S. 3-13 bis 3-15 als gelesen; zitiert wird Abschn. 3.7.10.1, S. 3-67 (laut Belegdatei K1 per pdftotext bestätigt). bib-Notiz nachziehen (literatur-rechercheur).
3. **Grammatik im Marker** bei Tab. PSV: „Die Funktionsliste und die Aussage … stützen sich … und **ist** … geführt“ → „sind“. Marker laut Auftrag unverändert.
4. **Tab. PSV ohne Quellenangabe:** Nach dem Gegenlesen der Handbuchstellen gehört ein `\cite` (polytec2022psvhandbuch/psvdesktop mit Seiten) in die Bildunterschrift.
5. **Bildunterschrift Tab. Normen:** „Die Normen sind nur teilweise gelesen.“ ist ein Arbeitsvermerk im Tabellenverzeichnis. Vorschlag: in den Fließtext oder als Kommentar; inhaltlich ist die Einschränkung richtig, daher nicht geändert.
6. **Version des Theory Manuals:** Die Aussage zum 3D-Modus (Abschn. 2.2) stützt sich auf Software 9.1 und steht im Präsens für das aktuelle Gerät; ein Hinweis auf die Version fehlt hier (in 3.1 vorhanden).
7. **Abkürzung PSV:** steht für Gerät (Polytec Scanning Vibrometer) und Software; in 3.2 wird sie erneut eingeführt. Einmal einführen, Doppelbedeutung klären.
8. **Tab. Handlungsbedarf:** „als Kann-Anforderung vorgesehen“ ohne Verweis auf `sec:anforderungen`; „Der Betreuer nennt …“ ist eine persönliche Mitteilung ohne Nachweis (Laborbuch-Termin oder Fußnote).
9. **Aussagen „gelesene Klauseln“, „gelesene Literatur“** (Abschn. 2.1, Tab. Bedarf): sachlich korrekte Einschränkungen, aber Arbeitssprache. Vorschlag: „betrachtete Klauseln“, „ausgewertete Literatur“; nicht geändert, da Einschränkung trägt.

---

## 03_1_messprinzip.tex

### Änderungen

| # | Vorher | Nachher | Grund |
|---|---|---|---|
| 1 | „Er stützt sich auf Herstellerunterlagen, weil keine gelesene Fachliteratur zum Prinzip vorliegt.“ | „…, weil zum Messprinzip keine ausgewertete Fachliteratur vorliegt.“ | Arbeitssprache, Begriff an Kap. 2 angeglichen |
| 2 | „Dabei ist $\vec e$ der Einheitsvektor …, sodass eine Bewegung … ein positives $\Delta f$ ergibt, $\lambda$ … und $\theta$ …“ | Aufzählung der Symbole ohne Einschub; neuer Satz „Mit dieser Wahl von $\vec e$ ergibt eine Bewegung zum Vibrometer hin ein positives $\Delta f$.“ | Einschub zerriss die Symbolerklärung |
| 3 | „Ein einfaches Modell macht die Bedingungen sichtbar.“ | „Unter welchen Bedingungen die Umrechnung gelingt, lässt sich an einem linearen Modell zeigen.“ | Ankündigungsschablone, wortgleich gebaut wie in 3.2 („Ein Rauschmodell macht das nachvollziehbar.“) (Muster 33/61) |
| 4 | „Nach der Vorzeichenkonvention des Projekts“ | „… dieser Arbeit“ | interner Begriff „Projekt“ |
| 5 | Bildunterschrift „(…; Nachrechnung, Skript nicht im Repository)“ | „(…; Nachrechnung)“ + Kommentar | Angabe stand doppelt (Text unter der Tabelle nennt sie) und wäre im Tabellenverzeichnis |

### Offene inhaltliche Befunde

1. **Winkel θ:** „Winkel zwischen Geschwindigkeit und Strahlrichtung“, während $\vec e$ vom Messpunkt **zum** Vibrometer zeigt, also gegen die Ausbreitungsrichtung des Strahls. Für ein eindeutiges Vorzeichen: „Winkel zwischen $\vec v$ und $\vec e$“. Gegen Folie 21 prüfen.
2. **Symbolkollision θ:** In 3.3 ist $\theta = \omega t$ der Phasenwinkel der Animation. Ein Symbol umbenennen.
3. **VDD** ist nicht ausgeschrieben; Langform nur aus der Quelle übernehmen (nicht ergänzt, um nichts zu erfinden).
4. **Schreibweise der Achsen:** $x$, $y$, $z$ (Modell) und $X$, $Y$, $Z$ (Messdatei) nebeneinander; falls Absicht, einmal erklären.
5. **Tab. Konditionszahlen ohne Skript:** verstößt gegen die Regel „Abbildungen und Tabellen nur per Skript“ (KONVENTIONEN); Skript ablegen oder Tabelle streichen (Belegdatei Punkt 5).
6. **Belegdatei inkonsistent:** Kopf nennt `\belegfehlt` 3 und `\todo` 1, tatsächlich 4 und 0 (Nachtrag K1 stimmt).
7. **„eigene Rechnung“/„eigene Herleitung“:** Kosinusfehler, Modell $\vec u = \mathbf D\vec v$ und Tabelle stammen aus KI-gestützten Unterlagen (I2, Nachrechnung im Agentenpaket). Ob „eigene“ zutrifft, entscheidet der Verfasser; ggf. im KI-Nutzungsregister führen.

---

## 03_2_signalverarbeitung.tex

### Änderungen

| # | Vorher | Nachher | Grund |
|---|---|---|---|
| 1 | „Gl.~… legt fest, was die gespeicherten Größen bedeuten, und erzeugt die Testdaten.“ | „…; nach ihr entstehen auch die Testdaten.“ | Eine Gleichung „erzeugt“ nichts (falsche Agency, Muster 70) |
| 2 | „Die Linienlage ist an der Beispieldatei am Messrechner bestätigt (Laborbuch 2026-11-02). Tabelle … nennt die Parameter dieser Datei.“ | ein Satz ohne Laborbuchverweis; Verweis im Kommentar | interne Unterlage im Fließtext |
| 3 | „Die Achse wird nie aus Annahmen abgeleitet, sondern … übernommen und gegen sie geprüft.“ | „Das Softwarepaket leitet die Achse nicht aus Annahmen ab, sondern übernimmt sie aus den Achsdaten der Datei und prüft sie gegen diese.“ | Akteur fehlte, Passiv; KONVENTIONEN verlangt aktiv |
| 4 | Bildunterschrift „nach Tabelle~5.1 des Theory Manuals des Herstellers \cite[Tab.~5.1, …]“ | „nach Angaben des Herstellers \cite[Tab.~5.1, S.~5-7]{…}“ | Tab. 5.1 stand doppelt |
| 5 | „Der Effektivwert eines Bandes aus den Linien $k$ des Bandes ist …“ | „Der Effektivwert eines Bandes ist … mit der Summe über die Linien $k$ des Bandes“ | Doppelung „Bandes … des Bandes“ |
| 6 | „Der Leser des Softwarepakets erkennt das verwendete Fenster nicht sicher“ | „Beim Lesen der Messdatei erkennt das Softwarepaket das verwendete Fenster nicht sicher“ | „Leser“ ist im Thesis-Kontext mehrdeutig (Leser der Arbeit); der Fachbegriff „eigener Leser“ wird erst in 4.3 eingeführt |
| 7 | „Ein Rauschmodell macht das nachvollziehbar. … Dann gilt (eigene Herleitung, Fachgrundlage FG-02)“ | „Nachvollziehen lässt sich das an einem Rauschmodell. … Dann gilt (eigene Herleitung)“ + Kommentar „FG-02“ | Schablone wie 3.1; Dokumentkennung im Fließtext |
| 8 | „Entsprechend teilt oder multipliziert man die Mobilität durch $\mathrm i\omega_k$, um …“ | „Entsprechend ergibt die Mobilität geteilt durch $\mathrm i\omega_k$ die Rezeptanz in m/N und multipliziert mit $\mathrm i\omega_k$ die Akzeleranz.“ | Grammatik („multipliziert durch“), „man“ |
| 9 | „Die Formeln stammen aus der Fachgrundlage FG-02, die sich auf Bendat und Piersol stützt.“ | „Die Formeln sind aus der Fachgrundlage dieser Arbeit übernommen, die sich auf Bendat und Piersol stützt.“ + Kommentar | Dokumentkennung |
| 10 | Ein Satz mit Klammer, Semikolon, Doppelpunkt und Semikolon (Monte-Carlo-Prüfung); „treffen sie auf ±6 %“ | vier Sätze; „stimmen die Formeln auf ±6 % mit der Monte-Carlo-Rechnung überein“ | Satzungetüm; „treffen auf“ unidiomatisch |
| 11 | „Für einen Hinweis auf die Messunsicherheit reicht das; für statistische Tests reicht es nicht.“ | „Die Formeln eignen sich damit als Hinweis auf die Messunsicherheit, nicht aber als Grundlage statistischer Tests.“ | Parallelismus mit Pointe (Muster 8/56) |

### Offene inhaltliche Befunde

1. **Gültigkeit $f_s = 2{,}5\cdot BW$:** gilt laut I2 für H-Systeme, für M-Systeme 2,56. Der Text sagt allgemein „bei der PSV-Software“. Auf das verwendete Gerät einschränken (Belegdatei, Hinweis 1). Zusätzlich offen: TM S. 3-3 verlangt eine Zweierpotenz als FFT-Länge, das passt nicht zu N = 4000.
2. **Mehrbuchstabensymbol $BW$** kursiv gesetzt (liest sich als B·W); zudem ist $B$ in 3.3 die Halbwertsbreite. Vorschlag: $B_\mathrm{W}$ oder $f_\mathrm{BW}$, abgestimmt mit dem Symbolverzeichnis.
3. **Kanalnamen Vib, Ref1, Ref2** werden ohne Einführung benutzt; einmal erklären und einheitlich setzen (`\texttt{}`).
4. **Begriffe „Schnelle“ und „Geschwindigkeit“** wechseln zwischen 3.1 (Geschwindigkeit) und 3.2/3.3 (Schnelle); einen Begriff festlegen.
5. **Symbolkollision $A$:** Sinusamplitude (3.2), Spektrum $\hat A$ der Antwort (3.2), Farbwert $A$ der 3D-Anzeige (3.3).
6. **„Fachgrundlage dieser Arbeit“** bleibt als Quelle im Text (3.2 dreimal, 3.3 siebenmal). Für Leser der Thesis ist das ein unbekanntes Dokument. Entscheidung des Verfassers: als Anhang führen und darauf verweisen, oder als „eigene Referenzrechnung“ formulieren. Dabei beachten: Die Fachgrundlagen sind KI-gestützt erstellt (KI-Erklärung).
7. **„ein Skript liegt nicht im Repository“** (3.1, 3.2, 3.3 je mindestens einmal) ist Arbeitssprache. Dauerhaft lösbar nur durch Ablegen der Skripte; bis dahin als `\todo` statt Fließtext erwägen.
8. **Zitat Tab. 6.1** ohne Seitenangabe (Belegdatei Punkt 4).

---

## 03_3_betriebsschwingformen_daempfung.tex

### Änderungen

| # | Vorher | Nachher | Grund |
|---|---|---|---|
| 1 | „Dieser Abschnitt erklärt die Betriebsschwingform, … sowie aus einem parametrischen Anpassungsverfahren mit ihren Grenzen.“ | „Gegenstand dieses Abschnitts sind …, jeweils mit ihren Grenzen.“ | gleichförmige Abschnittsanfänge in 3.1 und 3.3 (Muster 61); Bezug „mit ihren Grenzen“ war mehrdeutig |
| 2 | „Die Spitze der Bahn des Punktes ist also nicht $\sqrt{S_1}$.“ (vor der Ungleichungskette, die Gleichheit bei linearer Bahn zulässt) | Ungleichungskette nach vorn; „Im Allgemeinen ist die Spitze der Bahn des Punktes also kleiner als $\sqrt{S_1}$.“ | **inhaltlich**: alte Fassung widersprach dem Gleichheitsfall; Reihenfolge der Argumentation |
| 3 | „(Gl.~14.1)“ | „(dort Gl.~14.1)“ | sonst als Gleichung der Arbeit lesbar |
| 4 | „…; deshalb setzt die Arbeit $A$ nicht …“ | „…; die Arbeit setzt $A$ daher nicht …“ | „deshalb“ viermal im Abschnitt |
| 5 | „Zur Frequenz und Höhe der Spitze oberhalb der Rasterung passt eine Parabel …“ | „Frequenz und Höhe der Spitze zwischen den Linien schätzt eine Parabel …“ | unklare Formulierung |
| 6 | „dessen Resonanz zufällig zum Raster liegt“ | „dessen Resonanz in zufälliger Lage zum Raster liegt“ | Bedeutung („zufällig“ = beiläufig) |
| 7 | „die Arbeit nennt die Breite deshalb \texttt{breite\_3db\_hz}“ | „im Softwarepaket heißt die Größe zur Abgrenzung \texttt{breite\_3db\_hz}“ | Bezeichner gehört zum Code (`auswertung/spitzen.py`), nicht zur Arbeit |
| 8 | „(eigene Herleitung nach der Fachgrundlage)“ | „(Herleitung nach der Fachgrundlage)“ + Kommentar | in sich widersprüchlich |
| 9 | Ein Satz mit Doppelpunkt und Semikolon (Modenabstand, Linien, Abklingen); „(untere Mode)“, „(obere Mode)“ | drei Sätze; „unterer Mode“, „oberer Mode“; „Weitere Voraussetzungen sind …“ | Satzlänge; Genus: der Mode (Schwingungsform); Konnektorhäufung „außerdem … ferner“ (Skriptbefund) |
| 10 | „Die nichtlinearen Parameter $f_r$ und $\ln\zeta_r$ minimieren die Residuenquadratsumme mit dem Levenberg-Marquardt-Verfahren“ | „… bestimmt das Levenberg-Marquardt-Verfahren, indem es die Residuenquadratsumme minimiert“ | Parameter minimieren nichts (falsche Agency) |
| 11 | „liegt der Ein-Moden-Fit … um +106 % daneben“ | „weicht der Dämpfungsgrad eines Ein-Moden-Fits … um +106 % ab“ | umgangssprachlich; Bezugsgröße fehlte. **Ergänzt aus dem Beleg** FG-03, RF-F3: ζ = 0,020565 statt 0,01 |
| 12 | „Damit sind die Grundlagen der Auswertung gelegt: die Betriebsschwingform, die Spitzensuche und die beiden Verfahren … Welche Anforderungen …, behandelt der nächste Abschnitt.“ | „Aus diesen Grundlagen der Auswertung leitet Abschnitt~\ref{sec:anforderungen} die Anforderungen an das Softwarepaket ab.“ | Zusammenfassung mit Aufzählung am Abschnittsende (Muster 5); Überleitung bleibt, jetzt mit Querverweis |

### Offene inhaltliche Befunde

1. **Symbolkollision $f_r$:** In Gl. `eq:ods-zeta` ist $f_r$ die rechte −3-dB-Frequenz, in Gl. `eq:ods-modell` die Resonanzfrequenz der Mode $r$. Vorschlag: $f_\mathrm{u}$/$f_\mathrm{o}$ für die Kreuzungen. Formeln nicht geändert.
2. **Index $c$ in $H_{1,pc,k^\ast}$** ist nicht definiert (vermutlich Referenzkanal) und kollidiert mit der Dämpfungskonstante $c$ (Belegdatei K1 meldet die Bereinigung von $c$ als erledigt).
3. **$\hat v_{pj} = H_{1,\dots}$:** Das Symbol $\hat v$ (Schnelle) steht auch für eine Mobilität in (m/s)/N; eigenes Symbol oder Hinweis.
4. **$B_\mathrm{fit}$** in der Grenzenliste ist nicht eingeführt.
5. **„Ab $B \ge 3\Delta f$ … höchstens 5,21 %“** ist nur für 3,0 und 6,0 nachgerechnet; für Zwischenwerte ist das eine Extrapolation. Formulierung „für die untersuchten Werte $B/\Delta f \ge 3$“ erwägen.
6. **Schwelle $\rho > 0{,}10$** ist in FG-03 als „Vorschlag, einstellbar“ geführt; der Text stellt sie als feste Regel dar.
7. **Tab. Frequenzgangarten:** uneinheitliche Stellenzahl (2,0002 neben 2,001 und 2,000). Belegt sind 2,00019 und 2,00099; einheitlich auf vier Nachkommastellen oder drei runden.
8. **Modenabstand 3B:** „höchstens 0,5 % (unterer Mode) bzw. +0,5 % (oberer Mode)“ – Vorzeichenangabe nur beim zweiten Wert; klären, ob die untere Mode zu klein oder betragsmäßig abweicht.
9. **„Burst-Anregung“** im Text, Beleg nennt „Burst-Chirp“; ggf. präzisieren.
10. **Doppelte Zahlen mit 4.4** (Diskretisierungstabelle): eine der beiden Stellen sollte auf die andere verweisen (Belegdatei).

---

## Sprachlicher Nachpass (humanizer-de, Modus Formal) – Zusammenfassung

- **Behandelt:** Prozess- und Arbeitsvermerke im Fließtext und in Bildunterschriften (24/52, 19: 02 Nr. 1–4, 7, 8; 03_1 Nr. 5; 03_2 Nr. 2, 7, 9); Ankündigungsschablone in zwei Abschnitten (33/61: 03_1 Nr. 3, 03_2 Nr. 7); gleichförmige Abschnittsanfänge (61: 03_3 Nr. 1); Parallelismus mit Pointe (8/56: 03_2 Nr. 11); falsche Agency (70: 03_2 Nr. 1, 03_3 Nr. 10); Abschnittszusammenfassung (5: 03_3 Nr. 12); Konnektorhäufung (4: 03_3 Nr. 9); Schachtelsätze (02 Nr. 9, 03_2 Nr. 10, 03_3 Nr. 9).
- **Verworfen:** Trikolon der Kapiteleinleitung 2 (bildet die Gliederung ab), „Dieser Abschnitt definiert“ in 3.2 (nach der Änderung in 3.1/3.3 nicht mehr gleichförmig), Minuszeichen-„Gedankenstriche“, Kapiteleinleitung 3 (von KONVENTIONEN verlangt), „Das ist eine Grenze des Verfahrens.“ (kurz, aber sachlich).
- **Restbefunde (nicht behandelt, Pass 4 nicht beauftragt):** mittlere Satzlänge 23 bis 28 Wörter, hoher Anteil subjektinitialer Sätze (0,79 bis 0,89). KONVENTIONEN verlangt kurze Sätze; ein Rhythmus-Durchgang wäre der nächste Schritt.
- Keine neuen Fakten, Zahlen, Quellen oder Ich-Erfahrungen; einzige inhaltliche Ergänzung ist die Bezugsgröße ζ in 03_3 Nr. 11, direkt aus FG-03 RF-F3.
