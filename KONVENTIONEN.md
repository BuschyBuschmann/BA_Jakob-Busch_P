# Projektkonventionen

Verbindlich für alle Agenten und für den gesamten Code unter `software/`.
Existiert `software/pyproject.toml` noch nicht, ist das Anlegen von Projektgerüst,
Lockfile und Werkzeugkonfiguration das erste Umsetzungspaket.
Abweichung nur auf ausdrücklichen Auftrag des Nutzers.

## Umgebung
- Python 3.11, verwaltet mit `uv`.
- `requires-python = ">=3.11,<3.12"` in `software/pyproject.toml`.
- Das Paket liegt unter `software/`. Alle Befehle werden aus `software/` heraus ausgeführt.
- `uv.lock` wird eingecheckt, damit die Umgebung reproduzierbar ist.

## Standard-Prüfung
Vor jeder Rückmeldung eines Agenten, der Code unter `software/` ändert, müssen alle
Prüfungen fehlerfrei laufen (aus `software/`):

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict .
uv run pytest --cov --cov-fail-under=90
```

- Lint und Format: `ruff`.
- Typprüfung: `mypy --strict`.
- Tests: `pytest` mit Testabdeckung (`pytest-cov`).
- Mindestabdeckung: 90 % (vom Nutzer festgelegt).
- Ausnahmen nur für dünnen Code direkt an der Hardware (COM-Adapter) oder am
  Bildschirm (GUI), der ohne Gerät bzw. Anzeige nicht testbar ist: per
  `# pragma: no cover` bzw. `[tool.coverage] omit`, jeweils mit Begründung als Kommentar an der Stelle (im Code
  bzw. in `pyproject.toml`).
  Logik bleibt voll abgedeckt.
- Nicht ausgeführte Prüfungen werden in der Rückmeldung ausdrücklich benannt.

## Code
- Docstrings im NumPy-Stil.
- SI-Einheiten; die Einheit steht im Namen (z. B. `freq_hz`, `velocity_m_s`) oder im Docstring.
- Winkel in rad, Zeit in s. Abweichende Einheiten werden nur an der Grenze zur COM-Schnittstelle umgerechnet.
- Anzeige von Winkeln in Oberfläche und Abbildungen in Grad (Umrechnung an der Anzeigegrenze);
  positives φ heißt „eilt voraus“ (Zeitabhängigkeit e^{+iωt}) und wird in jeder Phasendarstellung
  mit Subjekt genannt (z. B. „positiv = Vib Z eilt Ref1 voraus“).
- Hintergrundrechnungen der Oberfläche laufen nur über `ldv_automation.hintergrund`
  (spawn-Prozess, nie `QThread`); große NumPy-Felder gehen nur in Teilen (höchstens 4 MiB) über
  die Prozessgrenze; jeder gestartete Auftrag wird bis `fertig()` abgefragt oder abgebrochen,
  beim Schließen ruft die Oberfläche `Ausfuehrer.beende()` (ADR-022).
- Der Sicherheitsgrad von Leserfeldern („gesichert“, „plausibel“, „offen“) wird in der Oberfläche
  unverändert angezeigt; „offen“ ergibt „–“.
- Die `PINS` im Wheelhouse-Skript entsprechen exakt den Laufzeitpaketen in `uv.lock`
  (ein Test erzwingt das).
- Zufall nur über einen übergebenen Seed bzw. `numpy.random.Generator`.
- Qt-Oberfläche: Nach jedem Umbau eines Layouts zur Laufzeit (z. B. `setDirection`,
  Ein-/Ausblenden, Wechsel in die kompakte Darstellung) ruft der Code `updateGeometry()` am
  umgebauten Widget auf, damit das Elternlayout keine veraltete Größe verwendet
  (Nutzerentscheidung 2026-11-18).
- Hintergrundprüfungen der Oberfläche bleiben reine Warnung (nie Sperre); Fehler oder Frist
  ergeben „nicht lesbar“, nie stilles Weiterlaufen. Ihre Ergebnisse werden gegen den Zustand
  beim Klick ausgeführt; hat sich dieser geändert, erscheint kein Startdialog (ADR-055,
  Nutzerentscheidung 2026-12-29).
- Die Oberfläche importiert Sitzungs-nahe Typen nur über `ldv_automation.sitzung` (Re-Export).
- Warnfilter-Ausnahmen in Tests stehen per `pytestmark` am jeweiligen Testmodul, nie
  sitzungsweit in einer `conftest.py`; nach Änderung eines Filters laufen auch die
  `gui`-markierten Module (Nutzerentscheidung 2026-12-29).

## Hardware
- Zugriff auf das Vibrometer (COM) nur über eine abstrakte Schnittstelle.
- Ein Simulator dieser Schnittstelle ist Pflicht, damit alles ohne Vibrometer testbar ist.
- Tests dürfen keine echte Hardware voraussetzen. Tests, die Hardware oder die Oberfläche
  brauchen, werden per `pytest`-Marker gekennzeichnet; standardmäßig laufen nur Simulator-Tests.
- Geheimnisse (Token, Webhook-URL, Passwörter) stehen nie im Repo, in der
  Konfigurationsdatei des Messrechners oder in Protokollen; die Konfigurationsdatei wird
  vollständig ins Messprotokoll übernommen (Nutzerentscheidung 2026-11-09).
- Benachrichtigungen (R-025) blockieren nie: Zustellfehler halten Messung und Durchgang
  nicht an (Nutzerentscheidung 2026-11-09).
- Die Bandbreite einer Messung ist immer eine von PSV gemeldete Stufe (`AvailableBandwidths`);
  Von = 0 und Bis = Bandbreite werden mitgesetzt und nach dem Setzen zurückgelesen; eine
  Abweichung ist ein Fehler (fail-closed nach O1) (ADR-031, Nutzerentscheidung 2026-11-26).

## Messdaten
- Messdaten werden in Dateien gespeichert, zusammen mit der Softwareversion (Git-Hash).
- Jeder an den Messrechner ausgelieferte Stand erhält eine neue Versionsnummer
  (`version` in `software/pyproject.toml`).
- Rohdaten werden nie überschrieben.
- Exporte der Auswertung tragen je Stufe eine eigene Formatkennung
  (`ldv_automation.auswertung.export[.stufeN]`) und nutzen den gemeinsamen Schreibweg
  `schreibe_export` (SHA-256 der Datendatei, Git-Hash, Herkunft der Messdatei). Eine neue Stufe
  ändert das Format einer bestehenden Stufe nicht.
- Jede inhaltliche Änderung an einem Export (auch neue Felder) erhöht dessen `format_version`;
  dasselbe gilt für die `schema_version` des Messprotokolls (Nutzerentscheidung 2026-11-03).
  Solange eine Version noch nicht ausgeliefert ist (nicht auf dem Messrechner und nicht in
  gespeicherten Daten), werden weitere Änderungen unter derselben Version geführt.
- Jede Dämpfungsangabe trägt `zeta`, die Bandgrenzen `band_u_hz` und `band_o_hz` und die
  `methode`, mit der sie bestimmt wurde (R-055). Das gilt für ζ-Angaben und ζ-Differenzen;
  reine Frequenzangaben (z. B. Frequenzdrift in Hz/h) sind keine Dämpfungsangaben.
  Eine ζ-Differenz gilt als belegt, wenn beide Ausgangswerte mit Bandgrenzen und Methode
  daneben stehen (z. B. `daempfung_a`/`daempfung_b` zu `delta_zeta`).
- ζ-Angaben in Beschriftungen, Oberfläche und Abbildungen tragen ebenfalls Methode, Bandgrenzen
  und vorhandene Warnkennzeichen (z. B. „auflösungsbegrenzt“); angezeigt mit 2 signifikanten
  Stellen. Frequenzen werden mit der angegebenen Zahl Nachkommastellen angezeigt.
- Der Status „bestätigt“ einer Annahme gilt nur für die Datei, an der sie belegt wurde (SHA-256
  oder zugehöriges Messprotokoll); siehe FG-08 (Nutzerentscheidung 2026-12-28).
- Auswertungen und Abbildungen einer Messdatei verwenden immer `Geladen.annahmen`; `Annahmen()`
  ohne Dateibezug nur für synthetische Daten (Nutzerentscheidung 2026-12-28).
- Ein Export mit Vergleich verlangt beide Auswertungen und prüft ihre SHA-256, Δf und Annahmen
  gegen den `Vergleich` (ADR-056, Nutzerentscheidung 2026-12-29).

## Verifikation
- Jede Auswertefunktion wird gegen einen analytischen Referenzfall aus
  `in_progress/fachgrundlagen/` getestet.
- Toleranzen (`rtol`/`atol`) werden in Tests immer explizit angegeben und begründet.
- Jeder reviewte Code-Stand wird sofort nach dem Review committet und gepusht, auch wenn das
  Paket (z. B. weitere Korrekturrunden) noch nicht abgeschlossen ist; Laborbuch und
  Nachverfolgung können nachgereicht werden (Schutz vor Verlust bei Containerwechsel,
  Nutzerentscheidung 2026-11-20).
- GUI-Tests laufen mit den matplotlib-Standardwerten (`matplotlib.rcdefaults()` in
  `tests/gui/conftest.py`), unabhängig von einer `matplotlibrc` des Rechners; Pixelgrenzen der
  Oberfläche gelten für den matplotlib-Standard (100 dpi) (Nutzerentscheidung 2026-11-20).
- Figures der Oberfläche werden immer mit `Figure(dpi=FIGURE_DPI)` (100, `gui/plotflaeche.py`)
  angelegt, Export-Figures mit `EXPORT_FIGURE_DPI` (100, `darstellung/bild.py`); PDF-Export mit
  expliziter DPI. Oberfläche und Exporte sind damit unabhängig von `figure.dpi`/`savefig.dpi`
  einer `matplotlibrc` (Nutzerentscheidung 2026-11-20).
- Tests, die PDF-Dateien byteweise vergleichen, setzen `SOURCE_DATE_EPOCH` per `monkeypatch`
  (Nutzerentscheidung 2026-11-20).
- Schriftfamilie und Text-/Achsenfarben in Zeichenfunktionen, Animationsfläche und
  Werkzeugskripten kommen aus dem Stil (`Plotstil.text_rc()`/`schrift_rc()`), nie aus der
  `matplotlibrc` des Rechners. Einheitenlabel der Achsenleiste: feste Breite, Überlängen
  gekürzt mit Tooltip (Nutzerentscheidung 2026-11-21).
- Die Farbe des 3D-Gitters kommt aus `Plotstil.gitter_3d` (App: Token `#E1E3E5`, Thesis:
  `#b0b0b0`), nicht aus `gitter` und nicht aus der `matplotlibrc` (Nutzerentscheidung 2026-11-21).

## Abbildungen
- Abbildungen entstehen nur per Skript aus gespeicherten Daten.
- Thesis-Abbildungen erzeugt `software/tools/auswertung/darstellung_beispiel.py` (ADR-027).
  Ablage unter `in_progress/thesis/abbildungen/<Messdatei>/` als
  `<Messdatei>_<abbildung>.<fmt>` mit `<Messdatei>_manifest.json`; erzeugt wird zuerst
  außerhalb des Repos, dann kopiert und committet (Nutzerentscheidung 2026-11-06).
- Thesis-Abbildungen entstehen nur mit sauberem Git-Stand (`git_dirty = false`); Ausnahmen
  nur mit `--erlaube-dirty` und Kennzeichen im Manifest. Bild-Metadaten tragen Git-Hash und
  SHA-256 der Messdatei, PDFs kein Erstellungsdatum.
- Jede Ausgabe nennt das erzeugende Skript und den Git-Hash der Eingangsdaten.
- Abbildungen mit Mittelwerten nennen Mittelformel (Betragsmittel, quadratisches oder
  arithmetisches Mittel) und Punktzahl im Bild bzw. in der Bildunterschrift
  (Nutzerentscheidung 2026-11-05).
- Phasenlinien in Diagrammen lassen keine Probe weg: An einem Sprung über ±180° werden Randpunkte
  mit NaN eingefügt, die Daten bleiben unverändert (ADR-054, Nutzerentscheidung 2026-12-29).
- Phasenabbildungen kodieren die Phase immer zusätzlich durch einen lesbaren Winkel (Pfeil
  konstanter Länge), nie nur durch Helligkeit oder Farbe; Punkte unter γ²_min und von PSV als
  ungültig markierte Punkte bleiben im Bild und sind gekennzeichnet. Für Phasen nur zyklische,
  wahrnehmungsgleichmäßige Farbskalen (`twilight`), kein `hsv`/`jet` (ADR-025).
- Erstellt werden sie vom `software-engineer` im Umsetzungspaket.

- Zahlenfelder der Oberfläche zeigen Werte einheitlich mit 4 signifikanten Stellen, Beträge
  außerhalb von 0,001 bis 1 000 000 als
  „m·10ⁿ“ und lesen diese Schreibweise sowie „e“-Exponenten
  wieder ein; Eingabe ohne Tausendertrennzeichen und ohne Unterstriche
  (Nutzerentscheidung 2026-11-11).
- Bei kleinem Fenster hat der Plot Vorrang vor Tabellen in derselben Ansicht; die
  Tabellenhöhe bleibt von Hand einstellbar (Nutzerentscheidung 2026-11-11, ersetzt
  „4 Zeilen“ aus T3b-3 für kleine Fenster).

- Relativer Phasenbezug bei 3D-Bezugspunkt: eine gemeinsame Phase einer Komponente des
  Bezugspunkts (Voreinstellung: betragsgrößte) für alle Punkte und Komponenten; nie
  komponentenweise drehen (FG-04 Nachtrag 1, Nutzerentscheidung 2026-11-11).

- Unter 1200 px Breite zeigt die Auswertung eine kompakte Darstellung (kurze Beschriftungen,
  Dateiname nur im Chip) (Nutzerentscheidung 2026-11-14).
- Testtoleranz eines Werts aus einer Fachgrundlage: halbe Einheit der letzten angegebenen
  Stelle (Nutzerentscheidung 2026-11-14).
- Der Abgleich (`Infos.Alignments`) wird je Messung nach dem Laden der `.set` nur lesend
  erhoben und im Feld `abgleich` protokolliert; Prüfgrenzen stehen nur in der
  Konfigurationsdatei, ohne Standardwerte, mit Einheit im Schlüsselnamen (ADR-030,
  Nutzerentscheidung 2026-11-14).
- Eine Annahme (z. B. M8, M12) gilt nur als bestätigt, wenn ihr Status mit „bestätigt“
  beginnt (Groß-/Kleinschreibung egal, Leerraum davor ignoriert); jeder andere Text lässt das
  Kennzeichen stehen (fail-closed, Nutzerentscheidung 2026-11-19).
- Erfundene Gerätewerte in Simulatoren und Testständen nur als ausdrücklich gekennzeichnete
  Platzhalter (Nutzerentscheidung 2026-11-14).

- Animation: Bei der Option Schnelle steht die Skalierung in s, daneben immer die reale
  Überhöhung; in der 3D-Animation gilt der räumliche Punktabstand; der Satz zur Bedeutung
  von θ = 0 gehört zu den Pflichtangaben (FG-04 Nachtrag 2, Nutzerentscheidung 2026-11-15).
- Gespeicherte Standbilder der Animation: Der Stempel nennt θ, f, Überhöhung bzw. Skalierung,
  Blickrichtung und die offenen Annahmen (M8, M12); Dateivorschlag
  `…_ansicht4_animation_theta<Grad>` (Nutzerentscheidung 2026-11-19).
- Doppelte Messpunkte in der 3D-Animation: Punkte mit Abstand ≤ ε = max(1e-8 m, 1e-6·S)
  gelten als doppelt; gezeichnet wird nur der Repräsentant nach FG-04 Nachtrag 3, der
  Hinweis nennt die Anzahl (Nutzerentscheidung 2026-11-18).
- Stempel einer gespeicherten Abbildung aus Ansicht 5: eine Zeile je Messung; die gewählte
  Teilgröße gilt für alle Serien (Nutzerentscheidung 2026-11-18).

## Polytec-Konventionen
Quelle: Analyseberichte I1, I2, I5 und I5-F unter `in_progress/analysen/`.
- „COM“ bezeichnet im Projekt das Component Object Model von Windows. Serielle Ports
  heißen „serielle Schnittstelle“.
- Daten aus Polytec-Schnittstellen (COM, Polytec File Access, Exporte) werden an der
  Adaptergrenze nach `float64` bzw. `complex128` gewandelt.
- Phasen intern in rad. Polytec liefert Betrag/Phase standardmäßig in Grad; im Adapter
  Real/Imag oder Betrag/Phase in rad verwenden bzw. umrechnen.
- Punkt- und Collection-Indizes sind intern 0-basiert. Die Umrechnung von bzw. zu den
  1-basierten Polytec-Indizes erfolgt nur im Adapter; der Originalindex der Messpunkte
  wird mitgeführt.
- Frequenzachse von Polytec-FFT-Daten: **bestätigt** (`20261012_ref_Mitte.svd`, PSV 10.4,
  2026-11-02; Laborbuch 2026-11-02_k-achse-frequenzachse) $f_k = k\,\Delta f$ mit
  $\Delta f = f_s/N = BW/n_\mathrm{FFT} = 1/T$ und $k = k_\mathrm{min} \dots k_\mathrm{max}$;
  im Vollbereich $k = 1 \dots n_\mathrm{FFT}$, DC nicht enthalten. Das Feld `Fft` @4 der
  `.svd` ist die Abtastfrequenz $f_s$, nicht die Bandbreite. Das Satzfeld +0x34 ist keine
  Blockdauer, seine Bedeutung ist offen. Bei eingeschränktem Bereich (Von/Bis) enthält die
  Datei möglicherweise weniger Linien. Die Achse wird deshalb immer gegen die Achsdaten der
  Datei (`XAxis`) oder ein Golden File geprüft. Stützen: Matlab-Beispiel zu Polytec File
  Access (`Input/literatur/polytec/Schulungsunterlagen/11.2 Polytec-File-Access_Matlab.pdf`,
  Folie 8), Software-Handbuch PSV 7-16/7-17.
- Spektren von Polytec sind einseitig und amplitudentreu auf die Spitzenamplitude
  (0-to-peak) skaliert. Real/Imag entsprechen $A\,e^{i\varphi_0}$ bei Zeitabhängigkeit
  $e^{+i\omega t}$, also $A\cos(\omega t + \varphi_0)$. Eine Phase ist nur gültig, wenn die
  Messung eine Referenz oder einen Trigger hatte; sonst kennzeichnet der Adapter sie als
  ungültig.
- Messpunkte führen im Code immer `index` (COM-Index, 1-basiert, nur im Adapter) und
  `label` getrennt. Was die PSV-Oberfläche „Index“ nennt, heißt im Code `label`.
- Messdateien (Rohdaten) werden mit Polytec File Access nur schreibgeschützt geöffnet;
  geschrieben wird ausschließlich in Kopien.
- Service- und Kalibriermethoden des Scankopfs (z. B. `ScanHeadControl.Write…`) werden
  nie aufgerufen. Der Adapter kapselt nur ausdrücklich freigegebene Methoden.
- Vorzeichen: Bei Kanälen je Scankopf (1D) bedeutet positive Geschwindigkeit Bewegung
  in Richtung Scankopf. Bei den 3D-Komponenten X/Y/Z bedeutet positiv Bewegung entlang
  der jeweiligen Achse des Koordinatensystems aus dem 3D-Abgleich (vorläufig, am Gerät
  zu bestätigen).
- Polarität der Referenzkanäle (vorläufig, nach Messung D2 und Datenblatt PCB 288D01 zu
  bestätigen): Sie wird bei jedem neuen Aufbau am Treibpunkt relativ zu den anderen Kanälen
  geprüft (Soll: v/a = −90°, Re{v/F} ≥ 0). `vorzeichen_kanal` beschreibt die Korrektur. Die
  absolute Richtung belegt das Datenblatt.
- Jeder COM-Zugriff, auch in Hilfsskripten, läuft über einen Whitelist-Proxy
  (Default deny): Nur ausdrücklich freigegebene Objekte, Methoden und Properties werden
  weitergereicht. Hilfswerkzeuge liegen unter `software/tools/` und importieren nicht
  aus dem Hauptpaket. **Ausnahme:** Reine Lesewerkzeuge für Polytec File Access (derzeit
  `software/tools/erkundung/einstellungen_lesen.py`, `daten_lesen.py` und, für PSV-Einstellungen
  (nur Lesen, eigene Klasse `Lesend`, Nutzerentscheidung 2026-12-04, Review RV-M0M1),
  `psv_einstellungen_erkunden.py`) dürfen ohne Proxy arbeiten. Voraussetzung ist ein statischer Test, der erzwingt, dass `ReadOnly = True` die
  einzige Zuweisung an ein COM-Objekt ist (Nutzerentscheidung 2026-11-03).
- **Schreibende COM-Operationen** (Nutzerentscheidung 2026-12-04): Jede schreibende Operation
  erhält ein Leserecht für dieselbe Property zum Zurücklesen; ein Test erzwingt das.
  Schreibzugriffe auf den Generator sind nur im Anregungsfenster (Probe-Anregung oder
  Messung) erlaubt, nie im Leerlauf und nie bei laufender Ausgabe. Ohne konfigurierte
  Amplitudengrenze bleibt die Anregung gesperrt.
- **PSD:** Das Paket rechnet die Leistungsdichte als PSD = AP/(2·W_RBW·Δf) in [a]²/Hz nach
  Theory Manual Gl. 3.15; verglichen wird mit der PSD des PSV-Analysators, nicht mit dem
  Signalprozessor-Beispiel im Auswertungshandbuch S. 3-59 (Fachbewertung AW-F1,
  Nutzerentscheidung 2026-12-03).
- **Streuung:** Standardabweichung über mehrere Messungen mit `ddof=1`, über die Punkte einer
  Messung mit `ddof=0`; beide Fälle werden im Code und in der Ausgabe getrennt benannt
  (AW-F1, Nutzerentscheidung 2026-12-03).

## Arbeitsweise bei Terminen vor Ort
- Bei Terminen am Messrechner arbeitet der Orchestrator direkt mit dem Nutzer, damit schnell
  Ergebnisse entstehen (Skripte, Auswertungen, Anleitungen ohne Arbeitsgruppe und ohne Review).
- Danach werden diese Ergebnisse über die Arbeitsgruppe geprüft (Review, Fachprüfung) und
  dokumentiert (Laborbuch), bevor darauf aufgebaut wird.
- Termine am Messrechner folgen einem Ablaufplan mit Entscheidungsbaum und Ersatzplänen.
  Abweichungen werden im Entscheidungsprotokoll festgehalten.
- Messdaten und Skriptausgaben werden nicht unter `PyCharmProject` abgelegt.
- Außerhalb solcher Termine gilt strikt der Ablauf über Aufbereitung, Freigaben und Review.

## Arbeitsweise der Arbeitsgruppe (Aufwand und Modelle)

Nutzerentscheidung 2026-12-03, gilt für alle Sitzungen:

- **Modellwahl:**
  - haiku für leichte Pakete: Laborbuch-Entwürfe, TODO und Nachverfolgung, Anpassung
    von Unterlagen, sprachliches Glätten, Literaturformatierung, Re-Reviews reiner Doku.
  - sonnet für Umsetzung, Korrektur, Code-Review, Rohfassungen und Recherche.
  - opus nur ausnahmsweise: Reviews von sicherheitskritischem Code (Betriebssperre,
    Messfreigabe, Generator/Anregung), sicherheitskritische Konzepte, Fachgrundlagen mit
    Numerik, Probleme, an denen sonnet zweimal gescheitert ist.
- **Re-Review** nur nach BLOCKER- oder MAJOR-Befunden. MINOR-Korrekturen werden ohne
  erneutes Review committet, außer bei sicherheitskritischem Code.
- **Tests:** Während der Arbeit nur gezielte Tests. Der volle Lauf
  (`pytest --cov --cov-fail-under=90`, bei GUI-Änderungen auch die GUI-Tests) einmal vor
  dem Commit, mit den Zahlen genau dieses Laufs.
- **Rückmeldungen** der Agenten höchstens eine Seite; Details nur auf Nachfrage.
- **Arbeitspakete** enthalten nur den nötigen Kontext (Dateien, Entscheidungen), keine
  Vorgeschichte.

## Thesis-Formalien
Quelle: SLA-LaTeX-Vorlage unter `Input/Templates/LaTeX-Vorlage Wissenschaftliche Arbeit/`
(insbesondere `APPENDIX/` und `CHAPTERS_*`), siehe Analysebericht I3. Bis zur Klärung
mit dem Betreuer hat die SLA-Vorlage Vorrang vor
`Input/Templates/Richtlinien_fuer_wissenschaftliches_Arbeiten.pdf` (Wirtschaftswissenschaften).
- **Aufbau:** Titelseite, KI-Erklärung, Kurzfassung (DE), Abstract (EN), Verzeichnisse,
  Kapitel Einleitung · Stand der Technik · Methodik · Umsetzung · Analyse und Auswertung ·
  Schlussfolgerung und Ausblick, Literaturverzeichnis, Anhang.
- **Umfang:** unter 50 Seiten ohne Anhang.
- **Stil:** 3. Person, durchgängig Präsens (auch in der Durchführung), aktiv, Indikativ;
  kurze Sätze, einheitliche Fachbegriffe; Kapitel mit ein bis zwei Sätzen Einleitung und
  Abschluss.
- **Gliederung:** höchstens vierte Ebene; eine neue Ebene nur mit mindestens zwei
  Einträgen; Ergebnisse, Versuchspläne und Gerätedaten in Tabellen statt Aufzählungen.
- **Abkürzungen** beim ersten Auftreten einführen (außer Duden-Abkürzungen).
- **Zahlen** eins bis zwölf ausschreiben, ab 13 in Ziffern.
- **Formeln:** Multiplikationspunkt statt Stern; Differentialoperator und Einheiten
  aufrecht; im Fließtext Schrägstrich statt Bruch; Dezimalkomma.
- **Zitieren** numerisch mit biblatex/biber (`\cite`, `\textcite`).
- **Plots in der Oberfläche (ADR-021):** nie `pyplot`, nur `matplotlib.figure.Figure` mit
  `FigureCanvasQTAgg`. Je Abbildung gibt es eine gemeinsame Zeichenfunktion für Oberfläche und
  Thesis-Abbildung (Nutzerentscheidung 2026-11-03).
- **Abbildungen:** Farbe darf im Graustufendruck keine Information tragen, kein Gelb,
  Rot-Grün-Schwäche beachten; inklusive Bildunterschrift auf A5 lesbar; Achsen
  „Größe [Einheit]“; kein Diagrammtitel.
- **Kurzfassung und Abstract:** je höchstens eine Seite, ohne Formeln und
  Literaturhinweise, etwa fünf Schlagwörter alphabetisch.
- **KI-Erklärung:** Jeder KI-Einsatz, der Text, Abbildungen oder Inhalte der Arbeit
  beeinflusst, wird im Register `in_progress/ki-nutzung.md` geführt.

