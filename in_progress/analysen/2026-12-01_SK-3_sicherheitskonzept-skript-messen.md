# SK-3 – Sicherheitskonzept: echte Messung aus dem Skript (R-081, O13)

**Datum:** 2026-12-01 · **Art:** Analyse (read-only, kein Code geändert) · **Stand:** Commit 6135a5e
**Bezug:** R-081 (Muss), R-080, O13, O1, R-025/O10, R-016; ADR-016, ADR-030, ADR-031; K-U2b, K-U5b;
Laborbuch `2026-11-23_betreuertermin-daniel-florian.md` (N1, N1a „ja, unbedingt“)

Zweck: Grundlage für die Entscheidung des Nutzers und das Gespräch mit Daniel und Florian. Alle
Varianten und die Empfehlung sind **Vorschläge**. Es werden keine Grenzwerte festgelegt; wo ein Wert
nötig wäre, steht eine Frage.

---

## 1. Ist-Stand: Was schützt heute eine echte Messung?

Belege aus dem Code (Pfade relativ zu `software/src/ldv_automation/`) und durch einen Probelauf gegen
den Simulator (Abschnitt 1.3).

### 1.1 Schutzschichten

| Nr | Schutz | Wo | Wirkt im Kern (`Sitzung`/`Steuerung`/Adapter) oder nur in der Oberfläche? |
|---|---|---|---|
| S1 | `MESSEN` ist als Anfangsbetriebsart verboten | `sitzung.py:370-371`; `__main__.py:61-62` (`BETRIEBSARTEN_START`) | Kern |
| S2 | Wechsel nach `MESSEN` nur mit allen Freischaltbedingungen: Verbindung, PSV gestoppt, `SuppressMessagesForAutomation` aktiv, Git-Hash bekannt, Messdaten-Wurzel geeignet und beschreibbar, Trockenlauf | `sitzung.py:897-949` (`_voraussetzungen`), `sitzung.py:1058-1075` (`setze_betriebsart`) | Kern |
| S3 | Trockenlauf-Bindung: gilt nur für die **unveränderte erste Messung** der Warteschlange (Name, `.set`, Parameter, Zeitlimit, Notiz, ID); erlischt bei Änderung dieser Messung und beim Laden einer anderen Warteschlange | `sitzung.py:983-1015`, `sitzung.py:799`; gemerkt in `ablauf/steuerung.py:1980-1991` | Kern |
| S4 | Start in `MESSEN` nur mit `messen_bestaetigt=True`, Voraussetzungen erneut geprüft | `sitzung.py:1159-1164`; im Geräte-Thread erneut `ablauf/steuerung.py:1237-1239` (ADR-016) | Kern, **aber nur ein Wahrheitswert** |
| S5 | Startdialog: Tabelle je Messung (Zieldatei, Messpunkte, Generator, Kennzeichen „(übernommen)“), rote Warnzeile bei aktivem oder unbekanntem Generator, Eingabe des Worts `MESSEN` | `gui/dialoge.py:48`, `gui/dialoge.py:190-282`; `gui/anzeige.py:1179-1186`, `1240-1300`; Aufruf `gui/hauptfenster.py:1161-1186` | **nur Oberfläche** |
| S6 | Freischalt-Dialog beim Wechsel nach `MESSEN` | `gui/dialoge.py:141`, `gui/hauptfenster.py:1265-1270` | nur Oberfläche |
| S7 | Schnappschuss-Prüfung: Start wird verworfen, wenn sich Betriebsart oder Warteschlangen-Kennung seit der Bestätigung geändert haben (K-U4) | `sitzung.py:1132-1146` | Kern, aber **optional** (Parameter `erwartete_*` dürfen fehlen) |
| S8 | Messfreigabe des Adapters: `ScanFileName`/`ScanEx` nur in Betriebsart `MESSEN` **und** mit Messfreigabe des Durchgangs; Zieldatei neu, unter der Wurzel, Endung `.svd`; `ScanEx` nur `(ptcScanAll, ptcScanCapsNone)` direkt nach `State == Stopped` | `geraet/com/richtlinie.py:316-345`; `geraet/com/adapter.py:677-690`; gesetzt/entzogen `ablauf/steuerung.py:1284-1293`, `1316-1323` | Kern (Adapter, Whitelist ADR-007) |
| S9 | Generator wird nur **gelesen**, nie geschrieben (in `geraet/com/whitelist.py` keine Generator-Eigenschaft; Lesen `geraet/com/adapter.py:814-860`, `891-908`); Bewertung „unbedenklich“ `ablauf/geraetestand.py:60-77` | Kern liest, **sperrt aber nicht** |
| S10 | Bandbreite nur als PSV-Stufe, Von/Bis gesetzt und zurückgelesen, Abweichung = Fehler, kein Scan (ADR-031) | `sitzung.py:951-973`, `1152-1154`; `ablauf/steuerung.py:1705-1770` | Kern |
| S11 | Abgleich nach dem Laden der `.set` gelesen, protokolliert; Prüfung `aus`/`warnen`/`verweigern` nur über Konfigurationsdatei, ohne Standardgrenzen (ADR-030) | `ablauf/steuerung.py:1573-1622`; `konfig.py:24-31` | Kern; **Voreinstellung `aus`** |
| S12 | Fehlerverhalten (vorläufig, O1): immer anhalten und eine Person fragen (`WARTET_AUF_ENTSCHEIDUNG`) | `ablauf/fehlerstrategie.py:92-106`; `ablauf/steuerung.py:1959-1967` | Kern |
| S13 | Hänger (K-U2b): Geräteaufruf über `aufruf_grenze_s` → `GERAET_UNKLAR`, keine weiteren Geräteaufrufe, nur Trennen/Gerätetausch | `ablauf/steuerung.py:172-193`, `1877-1924`; Grenze aus `konfig.py` | Kern |
| S14 | Messprotokoll je Versuch (auch bei Fehler/Abbruch) mit Betriebsart, Git-Hash, `git_dirty`, Konfiguration; Ereignisprotokoll mit `durchgang_start` inkl. Startangaben (Generator je Messung) | `ablauf/steuerung.py:1260-1274`, `2060`; `protokoll/messprotokoll.py:89` (`schema_version` 2) | Kern |

### 1.2 Befunde, die für R-081 wichtig sind

- **B1 – Die menschliche Bestätigung ist im Kern nur `messen_bestaetigt=True`.** Das Wort `MESSEN`
  prüft allein die Oberfläche (S5). Ein Skript, das heute schon `Sitzung` direkt nutzt, kann nach
  einem Trockenlauf ohne jede Eingabe echt messen (Probelauf 1.3). R-081 ist damit technisch fast
  „offen“; der Schutz, der fehlt, ist der, den S5 und S6 in der Oberfläche leisten.
- **B2 – Generator sperrt nicht im Kern.** Aktiver oder unbekannter Generator erzeugt nur die rote
  Warnzeile im Dialog (S5). Ohne Dialog sieht niemand diese Warnung. `ScanEx` startet einen in der
  `.set` aktiven Generator selbst (`ablauf/geraetestand.py:67-70`, Quelle [HB] 8-3).
- **B3 – Git-Hash muss bekannt, aber nicht sauber sein.** `git_dirty` wird nur angezeigt
  („(mit Änderungen)“) und protokolliert, sperrt aber nicht (`sitzung.py:926-934`). Die Auftragsformulierung
  „Git-Hash sauber“ trifft den Ist-Stand nicht.
- **B4 – Trockenlauf deckt nur die erste Messung ab.** Weitere Messungen dürfen nach dem Trockenlauf
  angehängt oder geändert werden (Nutzerentscheidung zu MINOR-2, R-016), auch mit anderer `.set`.
  `zuruecksetzen()` erhält die Freischaltung (`sitzung.py:1017-1047`); ein Skript kann denselben
  Durchgang beliebig oft wiederholen.
- **B5 – Kapselung ist in Python nur Vereinbarung.** `Sitzung.steuerung` ist öffentlich
  (`sitzung.py:389`); `Steuerung.starte` prüft im Geräte-Thread nur Zustand, Verbindung, Betriebsart und
  `messen_bestaetigt` (`ablauf/steuerung.py:1225-1239`), nicht Trockenlauf oder Git-Hash. Jede Sperre
  im Kern schützt deshalb gegen **Versehen**, nicht gegen absichtliches Umgehen. Fest bleibt nur die
  Adapter-Whitelist (S8), die an der Betriebsart des erzeugten Geräts hängt.
- **B6 – Unbeaufsichtigt hält der Durchgang bei jedem Fehler an** (S12). Ein Skript könnte
  `entscheide(WIEDERHOLEN)` selbst aufrufen; das wäre eine Fehlerstrategie ohne Person, über die O1
  noch nicht entschieden ist.
- **B7 – Benachrichtigung (R-025) ist nicht umgesetzt** (kein Code unter `src/`, Nachverfolgung
  „offen“, O10 offen). Sie ist ohnehin nicht blockierend (KONVENTIONEN, Hardware) und damit nur
  Information, kein Schutz.
- **B8 – Messprotokoll kennt keine Startquelle.** Es gibt kein Feld, das „Start aus Skript“, Skriptpfad
  oder Freigabe vermerkt (Akzeptanzkriterium R-081). Ein neues Feld erhöht `schema_version`
  (KONVENTIONEN, Messdaten), falls 2 schon ausgeliefert ist.

### 1.3 Probelauf (Simulator, ohne Oberfläche)

Skript außerhalb des Repos (Scratchpad), `uv run python -I …`, Simulator mit
`generator_aktiv=True`, `generator_amplitude_v=0.5` (Platzhalter), BuildInfo mit `git_dirty=True`:

1. TROCKENLAUF mit M1 → alle sechs Voraussetzungen `True`.
2. `setze_betriebsart(MESSEN)`, danach M2 angehängt (nie trocken gelaufen).
3. `starte("echt1", messen_bestaetigt=True)` → `VOLLSTAENDIG`, `{'fertig': 1}`; Protokoll
   `01_M2_nach_trockenlauf.protokoll.json`: `betriebsart = messen`, `git_dirty = true`,
   `status = fertig`; Startvorschau für M2: Generator `None` (unbekannt), trotzdem gestartet; kein Feld
   zur Startquelle.
4. `zuruecksetzen()` und erneut `starte(..., messen_bestaetigt=True)` ohne neuen Trockenlauf →
   `VOLLSTAENDIG`.

Ergebnis: B1–B4 und B8 bestätigt. Am echten Gerät wäre der Generator von M2 bei gleicher `.set` als
„AKTIV (übernommen)“ bekannt (K-U5b); auch das sperrt im Kern nicht.

---

## 2. Gefährdungen beim Skript-Start ohne Person

| Nr | Gefährdung | Folge | Heute abgedeckt durch |
|---|---|---|---|
| G1 | Anregung unerwartet aktiv: `.set` mit aktivem Generator, Shaker/Verstärker angeschlossen | Prüfling, Stinger, Impedanzkopf, Shaker belastet; niemand greift ein | nur Warnzeile in der Oberfläche (B2) |
| G2 | Aufbau nicht messbereit (Prüfling umgebaut, Person im Laserbereich, Laserschutz) | Personen- oder Sachgefahr, unbrauchbare Daten | nichts in der Software; Institutsregeln |
| G3 | Falsche `.set` oder Parameter (Tippfehler im Skript, Kopie eines alten Skripts) | falsche Messung, ggf. mit Anregung | Bandbreite (S10), Parameterprüfung; Trockenlauf nur erste Messung (B4) |
| G4 | Skriptfehler/Schleife: wiederholtes Starten, `zuruecksetzen` in Schleife, automatisches „Wiederholen“ | Dauerbetrieb von Laser, Spiegeln, ggf. Shaker; volle Platte | nichts (B4, B6) |
| G5 | Falscher Messdaten-Ordner | Daten am falschen Ort; Rohdaten werden nicht überschrieben (S8) | Ordnerprüfung (S2) |
| G6 | Unbeaufsichtigter Lauf, Fehler oder Hänger | Durchgang steht in `WARTET_AUF_ENTSCHEIDUNG`/`GERAET_UNKLAR`, Gerät ggf. in unklarem Zustand | S12, S13; keine Nachricht (B7) |
| G7 | Wiederholung nach Fehler ohne Ursachenprüfung | gleicher Fehler, ggf. Belastung des Aufbaus | O1 offen |
| G8 | Versehentlich fremdes/altes Skript ausgeführt, anderer Anwender | Messung mit unbekanntem Aufbau | nichts |
| G9 | Betriebsart-Verwechslung: Skript, gedacht für SIMULATOR/TROCKENLAUF, misst echt | ungewollte Messung | S2 nur, wenn Freischaltung fehlt |
| G10 | Software mit lokalen Änderungen (`git_dirty`) misst unbeaufsichtigt | Ergebnis nicht reproduzierbar | nur Kennzeichen (B3) |
| G11 | Skript und Oberfläche gleichzeitig | Doppelsteuerung | offen; hängt an SK-1 (Annahme: Skript nutzt nie die Oberfläche) |

---

## 3. Lösungsvarianten (Vorschläge)

Gemeinsamer Grundsatz aller Varianten: Skript-Messen ist ein **eigener Startweg** im Kern
(`Sitzung`), getrennt vom Weg der Oberfläche. Der Weg der Oberfläche bleibt unverändert (Wort `MESSEN`).

### V1 – Freigabe-Objekt im Skript

Das Skript übergibt beim Start ein Freigabe-Objekt mit Pflichtangaben, z. B. verantwortliche Person,
Erklärung „Aufbau messbereit“, Erklärung zur Anregung (Generator darf ausgeben: ja/nein), und die
Warteschlangen-Kennung, auf die sich die Freigabe bezieht (wie S7, aber Pflicht). Fehlt eine Angabe,
lehnt der Kern ab. Alles wird ins Messprotokoll übernommen.

- Schutzwirkung: gegen Versehen und G9 (ohne Objekt keine Messung); dokumentiert Verantwortung.
  Gegen G2/G8 nur, wenn die Angaben ehrlich sind; kopierte Skripte tragen die alte Freigabe mit.
- Aufwand: klein bis mittel (Datentyp, Prüfung in `Sitzung`, Feld in `DurchgangsAuftrag` und
  Messprotokoll, Tests).
- Bedienbarkeit: gut, eine Zeile im Skript.
- Restrisiko: hoch bei G8 und G1, weil die Freigabe am Skript hängt, nicht am Messrechner.

### V2 – V1 plus Schalter am Messrechner mit Ablaufdatum

Zusätzlich in der Konfigurationsdatei des Messrechners (ADR-014): Skript-Messen erlaubt (Voreinstellung
aus), Gültig-bis-Datum, verantwortliche Person. Ohne gültigen Schalter lehnt der Kern jede
Skript-Messung ab. Die Konfiguration steht ohnehin vollständig im Protokoll (KONVENTIONEN).
Kein Standardwert für die Gültigkeitsdauer (Frage F6).

- Schutzwirkung: G8 und G9 deutlich besser (am fremden Rechner, nach Ablauf oder ohne bewusste
  Einstellung keine Messung); Verantwortung liegt bei der Person, die den Rechner einstellt.
- Aufwand: mittel (neue Schlüssel in `konfig.py` mit strenger Prüfung, Weitergabe über
  `__main__.erzeuge_sitzung`, Tests). Ob `schema_version` der Konfiguration steigt: offen.
- Bedienbarkeit: einmal je Zeitraum einstellen; danach wie V1.
- Restrisiko: während der Gültigkeit wie V1; G1/G2 nur organisatorisch.

### V3 – Verschärfte Freischaltung nur für den Skriptweg

Zusätzliche Kernbedingungen für Skript-Messungen (ersetzen, was S5/S6 in der Oberfläche leisten):
a) Trockenlauf des **gesamten** Durchgangs mit derselben Warteschlangen-Kennung, nicht nur der ersten
   Messung (gegen B4, G3);
b) Generator je Messung gelesen „unbedenklich“ (nach Laden der `.set`, auch „übernommen“ nach
   K-U5b); aktiv oder unbekannt → Ablehnung, außer die Freigabe (V1) erlaubt Anregung ausdrücklich
   (gegen B2, G1);
c) Änderungen der Warteschlange während des Skript-Durchgangs gesperrt oder nur für Einträge, die
   danach erneut trocken laufen (Widerspruch zu R-016, Frage F9);
d) `git_dirty = true` sperrt (Frage F10);
e) Wiederholungen begrenzt: Freischaltung gilt für **einen** Durchgang; danach neuer Trockenlauf
   (gegen G4); automatisches „Wiederholen“ nach Fehler nur nach Entscheidung zu O1 (F7);
f) Abgleich-Prüfung: Ob Skript-Messen `abgleich_pruefung = verweigern` voraussetzen soll, ist offen
   (Grenzwerte gibt es noch nicht, O9).

- Schutzwirkung: hoch gegen G1, G3, G4, G9, G10 – soweit das Gerät die Werte liefert.
- Aufwand: mittel bis groß (je Punkt Kernlogik und Tests; a und b berühren Trockenlauf-Bindung und
  Startvorschau).
- Bedienbarkeit: strenger als die Oberfläche; jedes geänderte Skript braucht einen neuen Trockenlauf.
- Restrisiko: G2 (Aufbau, Personen) bleibt organisatorisch; B5 (absichtliches Umgehen) bleibt.

### V4 – Einmalige Freischaltung durch eine Person am Messrechner je Sitzung

Eine Person schaltet beim Start der Software am Messrechner (Konsole, wie `--start-psv` mit `JA`,
`__main__.py:58-59`, `186-193`) „Skript-Messen in dieser Sitzung“ frei; danach starten Skripte ohne
weitere Eingabe.

- Schutzwirkung: hoch gegen G8, G9; eine Person war zu Beginn am Aufbau.
- Aufwand: klein bis mittel.
- Bedienbarkeit: eine Eingabe je Sitzung.
- Restrisiko: ob das noch „ohne dass eine Person `MESSEN` eingibt“ (R-081) erfüllt, müssen die
  Betreuer sagen (F5). Hilft nicht bei G1/G3 innerhalb der Sitzung.

### Ergänzung zu allen Varianten (keine eigene Schutzwirkung)

- **Protokoll-Kennzeichnung** (Pflicht für das Akzeptanzkriterium R-081): Startquelle `skript`,
  Skriptpfad, SHA-256 des Skripts, Freigabe-Angaben, Startzeit; im Messprotokoll und im Ereignis
  `durchgang_start`. Die Skriptdatei selbst kopiert in den Durchgangsordner (Vorschlag, Nutzer
  entscheidet). Geheimnisse nie ins Protokoll (KONVENTIONEN).
- **Benachrichtigung R-025** bei Start, Fehler, Hänger und Ende einer Skript-Messung: hilfreich bei G6,
  aber nicht blockierend und noch nicht umgesetzt (O10). Kein Ersatz für einen Schutz.

### Übersicht

| Variante | G1 Anregung | G3 falsche .set | G4 Schleife | G8 fremdes Skript | G9 Verwechslung | Aufwand | Bedienung |
|---|---|---|---|---|---|---|---|
| V1 | gering | gering | gering | gering | gut | klein–mittel | gut |
| V2 | gering | gering | gering | gut | gut | mittel | gut |
| V3 | gut (wenn Wert gelesen) | gut | gut | gering | mittel | mittel–groß | streng |
| V4 | gering | gering | gering | gut | gut | klein–mittel | eine Eingabe |

### Empfehlung (Vorschlag, nicht entschieden)

**V2 + V3 (a, b, d, e) + Protokoll-Kennzeichnung.** Begründung: V2 bindet die Erlaubnis an den
Messrechner und an eine Person mit Datum (Ersatz für „jemand war da und wollte es“), V3 ersetzt die
Sicht auf Tabelle und Generator-Warnzeile, die ohne Dialog fehlt. V3c und V3f erst nach Antwort der
Betreuer (F9, O9). V4 als Alternative, falls die Betreuer eine Person zu Beginn verlangen (F1, F5).
Bis zur Klärung von F1–F3: Skript-Messen nur **ohne Anregung** (Generator unbedenklich, Shaker
getrennt), wie die bestehende Regel für den Messrechner.

---

## 4. Andockstelle an die Skript-Schnittstelle (SK-1)

Annahme (aus dem Auftrag): Das Skript nutzt direkt den Kern `Sitzung`, nie die Oberfläche. Namen der
SK-1-Funktionen sind hier nicht festgelegt.

- **Eigener Startweg in `Sitzung`** (z. B. eine eigene Methode oder ein Parameter von `starte`) mit
  Pflicht-Freigabe-Objekt; `messen_bestaetigt=True` allein reicht für den Skriptweg nicht. Der Weg der
  Oberfläche (`gui/hauptfenster.py:1161-1186`) bleibt unverändert.
- **Prüfung an zwei Stellen** wie bei ADR-016: in `Sitzung` sofort mit Grund (`ValueError`, jede fehlende
  Bedingung einzeln, wie `sitzung.py:1069-1072`) und erneut im Geräte-Thread
  (`ablauf/steuerung.py:1225-1239`), damit ein Auftrag zwischen Prüfung und Ausführung nicht veraltet.
- **`DurchgangsAuftrag`** (`ablauf/steuerung.py:243-246`) um Startquelle und Freigabe-Angaben erweitern;
  daraus Messprotokoll und Ereignis `durchgang_start` (`ablauf/steuerung.py:1260-1274`, `2060`).
- **Konfigurationsschalter (V2)** in `konfig.py` (strenge Prüfung wie bestehende Schlüssel),
  Weitergabe in `__main__.erzeuge_sitzung` (`__main__.py:173-220`) an `Sitzung`.
- **Generator-Sperre (V3b)** aus der vorhandenen `StartVorschau.generator_unbedenklich`
  (`sitzung.py:178-181`) – dieselbe Quelle wie die Warnzeile der Oberfläche, nichts Neues am Gerät.
- **Skript-Betriebsart**: Ein Skript, das `MESSEN` wählt, durchläuft dieselbe Freischaltung (S2); ein
  direkter Aufruf von `Sitzung.steuerung` ist nicht Teil der Schnittstelle (B5, Dokumentation in SK-1).
- **Unbeaufsichtigter Fehlerfall**: Bis O1 entschieden ist, endet ein Skript-Durchgang bei Fehler
  bzw. wartet (S12); SK-1 sollte `entscheide()` im Skriptweg nicht als „Wiederholen ohne Person“
  anbieten (Vorschlag, F7).
- SK-1 kann R-080 (Simulator, TROCKENLAUF) unabhängig davon umsetzen; R-081 wartet auf die
  Entscheidung zu O13.

---

## 5. Fragen an Daniel und Florian

| Nr | Frage | Auswirkung |
|---|---|---|
| F1 | Muss bei einer Skript-Messung eine Person im Labor oder erreichbar sein? Ist ein Lauf ohne Anwesenheit (z. B. über Nacht) erlaubt? | Entscheidet zwischen V4 und V2; Pflicht für R-025 |
| F2 | Wer trägt die Verantwortung für den Aufbau (Prüfling, Lagerung, Anregung, Laserschutz) bei einer Messung ohne Aufsicht? Genügt eine namentliche Erklärung im Skript bzw. am Messrechner? | Pflichtangaben in V1/V2 |
| F3 | Darf bei einer Skript-Messung der Generator ausgeben (Shaker angeschlossen)? Wenn ja: unter welchen Bedingungen und bis zu welcher Amplitude, und wer gibt das frei? | V3b; ohne Antwort nur „Generator aus“ |
| F4 | Welche Institutsregeln gelten für unbeaufsichtigten Laserbetrieb und bewegte Scanspiegel? | Organisatorischer Teil, Prüfanleitung |
| F5 | Ist eine einmalige Freischaltung durch eine Person je Sitzung (V4) mit „ohne Eingabe von `MESSEN`“ vereinbar, oder soll der Start ganz ohne Person möglich sein? | Akzeptanzkriterium R-081 |
| F6 | Wer darf Skript-Messen am Messrechner einschalten, und wie lange soll eine Freischaltung gelten? | V2 (Schalter, Gültigkeit) |
| F7 | Darf ein Skript nach einem Fehler selbst wiederholen, überspringen oder abbrechen? Wenn wiederholen: wie oft? (hängt mit O1 zusammen) | Fehlerstrategie im Skriptweg |
| F8 | Muss jede Messung eines Skripts vorher trocken laufen oder, wie in der Oberfläche, nur die erste? | V3a |
| F9 | Dürfen Skripte die Warteschlange während eines echten Durchgangs ändern (R-016)? | V3c |
| F10 | Darf eine Skript-Messung mit lokal geänderter Software (`git_dirty`) laufen? | V3d |
| F11 | Ist eine Benachrichtigung (Webex/E-Mail) bei unbeaufsichtigten Läufen Pflicht? (O10) | Reihenfolge R-025 vor R-081 |
| F12 | Dürfen Skripte anderer Anwender messen? Muss ein Skript vor dem ersten echten Lauf geprüft werden, und von wem? | G8, Freigabe-Angaben |

---

## 6. Prüfung am Messrechner (Skizze, nur nach Freigabe)

Nur nach Entscheidung des Nutzers und mit umgesetzter, reviewter Variante. Shaker/Verstärker getrennt,
solange keine Freigabe der Anregung vorliegt; keine Admin-Eingriffe. Kein Ergebnis gilt als bestanden,
bevor der Nutzer es bestätigt; Festhalten per `/laborbuch`.

1. Vorbereitung: Software-Stand mit Versionsnummer und Git-Hash, PSV gestoppt, `Suppress` aktiv,
   bekannte `.set` aus dem Termin vom 2026-11-23, Messdaten-Ordner, Foto Aufbau.
2. Ablehnungen prüfen (alle ohne Scan, Grund in der Meldung):
   a) Skript-Start ohne Schalter am Messrechner (V2);
   b) mit abgelaufenem Datum;
   c) ohne Freigabe-Objekt bzw. mit fehlender Pflichtangabe;
   d) ohne Trockenlauf bzw. nach Änderung einer Messung;
   e) `.set` mit Generator „aktiv“ oder „unbekannt“ ohne Erlaubnis der Anregung (Shaker getrennt!).
3. Positivfall: ein Trockenlauf aus dem Skript, dann eine echte Messung mit Generator aus. Prüfen:
   Messdatei am vorhergesagten Pfad, Messprotokoll mit Startquelle `skript`, Skriptpfad, SHA-256,
   Freigabe-Angaben; Ereignisprotokoll; Konfiguration im Protokoll.
4. Abbruch aus dem Skript während des Scans; danach PSV gestoppt, Messfreigabe entzogen.
5. Wiederholversuch ohne neuen Trockenlauf → Ablehnung (V3e).
6. Abschluss: PSV sauber, Einstellungen zurückgestellt, Shaker aus; Dateien sichern.

Hänger und Fehler werden am Gerät nicht provoziert (Simulator-Tests decken sie ab).

---

## 7. Annahmen und Grenzen dieser Analyse

- Code-Stand 6135a5e; Zeilenangaben gelten für diesen Stand.
- Probelauf nur gegen den Simulator; Verhalten am echten Gerät (Generator „übernommen“) aus dem Code
  abgeleitet, nicht gemessen.
- Ob `schema_version` 2 des Messprotokolls bereits ausgeliefert ist, wurde nicht geprüft; davon hängt
  ab, ob das neue Feld die Version erhöht.
- Keine Aussagen zu Laserklasse oder Institutsvorschriften; sie sind nicht in den Projektunterlagen.
