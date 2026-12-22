# SET-PLAN-1: Einstellungsdatei (.set) im Skript über das Gerät laden und Parameter kurz ausgeben

**Stand:** 2026-12-21, **Überarbeitung SET-PLAN-2** (Nutzerentscheidung: `lade_set_datei` wechselt in `NUR_LESEN` automatisch nach `TROCKENLAUF`, statt abzulehnen) · **Art:** Planung (kein Code, keine Dokumente geändert) · **Status:** PLAN ZUR FREIGABE (mit einer blockierenden Frage zur Rückkehr, Abschnitt 8)
**Geändert gegenüber SET-PLAN-1:** Abschnitt 3 (Betriebsart, Wechsel statt Ablehnung), Abschnitt 5 (Etappen E1/E3, Tests), Abschnitt 6, Abschnitt 7 (Risiken, Prüfanleitung), Abschnitt 8 (Fragen), neuer Abschnitt 10 (ADR-Entwurf). Übrige Abschnitte unverändert. **Korrektur zu SET-PLAN-1:** Dort stand, ein Wechsel "nähme die Betriebssperre"; das trifft nicht zu (Abschnitt 3.1).
**Bezug:** R-090, R-091, ADR-036 (zuletzt geladene .set), ADR-044, ADR-052, S-33, S-49, SET-ANA-1 (Offline-Leser zurückgestellt).
**Größe:** mittel (eine Datei Code, etwa 120 Zeilen, plus Tests und Doku). Kein Eingriff in `sitzung.py`, `steuerung.py` oder die GUI.

## 1. Befund am Code (selbst geprüft)

- `Sitzung.lade_set_datei(pfad)` (`sitzung.py` 1960) prüft Endung `.set`, Pfad und Datei, verlangt Verbindung und ruhenden Durchgang und liefert nur eine **Anfragenummer**. Im Geräte-Thread (`Steuerung._lade_set`, `ablauf/steuerung.py` 1925) gilt: Ruhe, Gerätezustand `GESTOPPT` unmittelbar vor dem Laden (fail-closed), dann `Settings.Load` mit der freigegebenen Maske, danach `lies_einstellungen` und `_lies_geraete_stand_neu` (Messpunktzahl, Generator). Das Ergebnis steht in `Sitzung.einstellungs_lesung()` (`EinstellungsLesung`: `ok`, `meldung`, `werte`, `nicht_lesbar`, `stufen`, `geraetezustand`). Die Anfragenummer ist dieselbe Zählung wie bei `setze_einstellungen`.
- **Betriebsart:** Die Richtlinie S2 (`geraet/com/richtlinie.py` 204) lehnt `Settings.Load` ab, wenn die Betriebsart keine Schreibzugriffe erlaubt. Der Simulator erlaubt Schreiben nur in `simulator`, `trockenlauf`, `messen` (`geraet/simulator.py` 92). In `NUR_LESEN` führt Laden also zu `Laden verweigert, nichts geladen` (Lesung `ok = False`). Das gilt unabhängig von `GESTOPPT`.
- **Nicht in der Lesung:** Generatorfelder werden von `lies_einstellungen` nicht gelesen (nur im Anregungsfenster lesbar). Den Generator-Zustand nach dem Laden liefert stattdessen `Zustandsbild.geraete_stand` (`messpunkte`, `generator` mit `aktiv`, `generatoren_an`, `anzahl`, `amplitude_v`, `unbedenklich`; bei unlesbarem Stand `UNBEKANNTER_GENERATOR`, Fehlertext in `fehler`). Die Anzeige "Generator aktiv?" kommt im Skript daher aus dem Zustandsbild, nicht aus den Katalogwerten.
- **Nebenwirkungen des Ladens (heute schon so, auch in der GUI):** Messpunkte und 3D-Abgleich in PSV werden ersetzt (Lademaske Acquisition, Alignment, APS, 2D, 3D; `HINWEIS_SET_LADEN`). Bei Erfolg und lesbarem Stand wird `_probe_einstellungen_ok = True` gesetzt, `_geladene_set` (Pfad, SHA-256) gemerkt (ADR-036) und die Probe zurückgesetzt. Nach einer manuellen Ladung gilt für spätere Messungen **ohne** `.set` (R-091) der geladene Stand; das Messprotokoll trägt dann schon den Hinweis `geladen.hinweis()` (`steuerung.py` 3769).
- **Pfad:** Die Richtlinie verlangt einen **absoluten** Pfad (`_pfadtext`); `Sitzung.lade_set_datei` prüft das nicht, ein relativer Pfad würde erst am Proxy scheitern.
- `SkriptSitzung` hat keinen Aufruf dafür; `s.sitzung.lade_set_datei` ist "kein unterstützter Zugriff" (`skript.md` Abschnitt 9 / Funktionsliste Zeilen 59 und 60). Das Warte-Muster liefert `setze_einstellungen` (`skript.py` 1112): Nummer holen, `_warte_bis` auf das Ergebnis mit `anfrage >= nummer`, `EINSTELLUNGEN_TIMEOUT_S` (300 s, unbelegte Annahme), `SkriptTimeout`, `streng` mit Ausnahme.
- **Gerätestatus:** Am Gerät bestätigt sind Verbinden, Lesen, Trockenläufe. `Settings.Load` ist nur im Simulator und mit COM-Attrappe getestet (Prüfliste I3, Gerätetest C3). Das neue Feature ist bis zur Bestätigung "nicht am Gerät bestätigt".

## 2. Zielbild (Frage 1)

Ein unterstützter Skriptaufruf in `SkriptSitzung` (`skript.py`):

```python
r = s.lade_set_datei("D:/psv/platte.set")   # lädt ins Gerät, liest zurück
print(r.text())                              # kurze Ausgabe der Parameter
print(r.text(voll=True))                     # alle gelesenen Felder (optional)
```

**Signatur:** `lade_set_datei(self, pfad: str | Path, *, streng: bool = True) -> SetLadeErgebnis`. Der Name folgt `Sitzung.lade_set_datei` und der Funktionsliste; `lade` ist schon die Warteschlange (`SkriptSitzung.lade`), daher nicht `lade_set`. Der Aufruf **gibt nichts selbst aus** (wie `setze_einstellungen`, dessen `text()` der Aufrufer druckt); ob er trotzdem drucken soll, ist Frage 3 in Abschnitt 8.

**Rückgabe `SetLadeErgebnis`** (frozen dataclass in `skript.py`, neben `EinstellungenFehlgeschlagen`):

| Feld | Inhalt | Quelle |
|---|---|---|
| `ok` | `True` nur, wenn Laden gelang **und** der Stand gelesen wurde | `EinstellungsLesung.ok` |
| `pfad`, `sha256` | geladene Datei (Hash vor dem Laden, wie ADR-036) | Skript-Hülle, `sha256_datei` |
| `meldung` | Klartext bei Fehler oder Hinweis | `EinstellungsLesung.meldung` |
| `geraetezustand` | Gerätezustand zum Lesezeitpunkt | Lesung |
| `werte`, `nicht_lesbar` | gelesene Katalogwerte, nicht lesbare mit Grund | Lesung |
| `messpunkte` | Anzahl Messpunkte nach dem Laden oder `None` | `Zustandsbild.geraete_stand` |
| `generator` | `aus` / `aktiv` / `unbekannt` plus Amplitude, falls gelesen | `Zustandsbild.geraete_stand.generator` |
| `betriebsart_vorher`, `betriebsart_nachher`, `gewechselt` | Betriebsart vor und nach dem Aufruf; `gewechselt = True` nur bei NUR_LESEN nach TROCKENLAUF (SET-PLAN-2) | Hülle |
| `hinweise` | Tupel Klartext: Lademaske ersetzt Messpunkte und Abgleich, Modus ungleich FFT, aktiver Generator, **Betriebsart gewechselt (und bleibt so)** | Lesung und Hülle |
| `text(voll=False)` | Kurzausgabe, siehe unten | Katalog |

**Umfang der Kurzausgabe** (Vorschlag, nur Katalogschlüssel, nur lesbare, Einheit aus dem Katalog; Auswahl ist Frage 2 in Abschnitt 8):

- Kopf: Dateiname, SHA-256 gekürzt, Ergebnis ok/Fehler, Gerätezustand.
- `allgemein.modus`, `fft.bandbreite_hz`, `fft.start_frequenz_hz`, `fft.end_frequenz_hz`, `fft.linien`, `fft.aufloesung_hz`, `fft.abtastfrequenz_hz`, `fft.messzeit_s`, `fft.ueberlappung_prozent`, `mittelung.typ`, `mittelung.anzahl`, `trigger.quelle`, `trigger.flanke`, `trigger.pegel_prozent`, `vibrometer.messbereich`, `vibrometer.trackingfilter`.
- Kanäle: je aktivem Kanal `kanal.<i>.aktiv`, `.name`, `.fensterfunktion`, `.eingangsbereich_v` (nur wenn lesbar).
- Messpunkte (Anzahl) und Generator-Zustand. Ein nicht lesbares Feld erscheint als `–` mit Grund in `nicht_lesbar`, nie als erfundener Wert.
- `text(voll=True)`: alle gelesenen Felder nach Reitern (Katalogreihenfolge, `REIHENFOLGE_REITER`), mit Einheit.

Die Zahlen sind COM-Werte vom Gerät (SI wie am COM-Rand), also nicht aus der Datei geraten (SET-ANA-1). Die Ausgabe sagt dazu: "vom Gerät gelesen nach dem Laden".

## 3. Betriebsart und Sicherungen (Frage 2 des Auftrags)

**Betriebsart (entschieden 2026-12-21: automatischer Wechsel).** Laden ist **nur in SIMULATOR, TROCKENLAUF und MESSEN** möglich, nicht in `NUR_LESEN` (Richtlinie S2). Der Nutzer hat entschieden: `lade_set_datei` **wechselt in `NUR_LESEN` selbst nach `TROCKENLAUF`**, statt abzulehnen. In SIMULATOR, TROCKENLAUF und MESSEN findet **kein** Wechsel statt (nie Eskalation nach MESSEN). Die Richtlinie S2 bleibt als zweite Sperre unverändert. Ein Wechsel ist eine Betriebsentscheidung mit Alternativen: ADR-Entwurf in Abschnitt 10; Rückkehr-Varianten in 3.3.

### 3.1 Wie der Wechsel technisch geht (am Code geprüft, nichts gelaufen)

Der Wechsel geht **innerhalb der geöffneten Sitzung**, ohne dass der Nutzer neu verbindet, und der Mechanismus existiert schon: `SkriptSitzung._stelle_betriebsart(ziel)` (`skript.py` 1587) ruft `with sitzung.sperre_gehalten(): sitzung.setze_betriebsart(ziel)`, wartet auf `b.betriebsart is ziel` (`VERBINDEN_TIMEOUT_S`) und verbindet danach neu. Heute nutzt ihn `starte_trockenlauf` (`skript.md` Z. 77: "Trockenlauf wechselt selbst in die Betriebsart TROCKENLAUF"), auch aus `NUR_LESEN`. `lade_set_datei` ruft denselben Helfer mit Ziel `TROCKENLAUF` auf; kein neuer Wechselweg.

Ablauf und Voraussetzungen:
1. `Sitzung.setze_betriebsart` verlangt Ruhe (`_pruefe_ruhe`: Zustand `BEREIT` oder `BEENDET`; nur `GERAET_UNKLAR` ist als Ausnahme zugelassen, siehe unten) und keine aktive Probe-Anregung (`Steuerung._tausche` verwirft sonst).
2. `Steuerung._tausche` (`ablauf/steuerung.py` 2101): altes Gerät `trenne` (der COM-Adapter gibt nur seine Proxys frei, **PSV bleibt offen, nichts wird gestoppt**, Messfreigabe weg), neues Gerät über die Fabrik im Geräte-Thread (COM-Adapter in TROCKENLAUF), Ereignis `geraet_getauscht` ("Betriebsart trockenlauf").
3. Dabei werden gelöscht: Verbindung, `_geraete_stand`, `_einstellungen_gesetzt`, `_geladene_set`, `_probe_einstellungen_ok`, `_psv_dialog_offen` (das gelesene Wissen `_kenntnis` bleibt mit Herkunft). Das ist unkritisch, weil Laden diese Größen danach neu setzt (Wechsel zuerst, Laden danach). Danach verbindet `_stelle_betriebsart` neu.
4. **Betriebssperre (SK-2, ADR-033):** `braucht_sperre` (`zusammenbau.py` 55) gilt für NUR_LESEN, TROCKENLAUF und MESSEN gleich (nur der Simulator nicht). Der Wechsel NUR_LESEN nach TROCKENLAUF **gibt die Sperre nicht ab und nimmt keine neue**: `sperre_gehalten()` hält sie über Trennen und Neuverbinden (`_bs_halten`), und `setze_betriebsart` prüft nur dann neu, wenn die Sperre nicht gehalten wird. Ein anderer Prozess kann dazwischen nicht einsteigen. (Korrektur zu SET-PLAN-1: dort stand fälschlich, der Wechsel nähme die Betriebssperre.) Im Simulatorbetrieb (`psv=False`) gibt es keine Sperre.
5. **Was sich tatsächlich ändert (Sicherheitswirkung):** Der COM-Adapter erlaubt ab TROCKENLAUF Schreibzugriffe (`schreiben_erlaubt` in `adapter.py` 392: S2 Settings.Load, S3 bis S5, S9), aber weiterhin keinen Scan (`messen_erlaubt` nur in MESSEN). Die Wahl "NUR_LESEN" des Nutzers verliert also ihre Schreibsperre für den Rest der Sitzung, wenn die Sitzung in TROCKENLAUF bleibt (Variante V1, 3.3). Das ist der Kern der Entscheidung.
6. Scheitert die Geräteerzeugung (z. B. Fabrik wirft `GeraeteFehler`/`ValueError`/`OSError`), setzt `_tausche` `_geraet = None`; die Sitzung hat dann **kein Gerät** und meldet `fehler`. Deshalb braucht der Wechsel einen Rückfall (3.2). Ob der TROCKENLAUF-Adapter ohne Messdaten-Ordner erzeugt werden kann, ist am Code nicht erkennbar (der Ordner wird nur in `starte_scan`, also in MESSEN, geprüft); E1 prüft das mit der Attrappe.

### 3.2 Vorprüfungen und Rückfall (Reihenfolge nach Risiko, alles vor dem Wechsel)

Der Wechsel erfolgt erst, wenn Laden realistisch möglich ist; sonst bleibt die Betriebsart unverändert (kein "gewechselt und dann abgelehnt"):
1. Pfad/Datei: `.set`, absolut aufgelöst, existiert (`ValueError` wie bisher, kein Wechsel).
2. Durchgang in Arbeit (auch pausiert) oder aktive Probe-Anregung: `ValueError`, kein Wechsel.
3. `GERAET_UNKLAR` oder Gerät verloren: **kein** Wechsel (fail-closed), auch wenn `setze_betriebsart` das technisch zuließe: Ablehnung "Gerätezustand unklar; PSV am Gerät prüfen".
4. `GESTOPPT`: Wechsel nur bei **bekanntem** Zustand `GESTOPPT`; ein unbekannter Zustand wird verweigert (fail-closed, Umsetzung SET-UMS-1, bewusst strenger als der ursprüngliche Plan „soweit bekannt“). Ursprünglich: Soweit der zuletzt bekannte Gerätezustand in der Momentaufnahme steht und nicht `GESTOPPT` ist, kein Wechsel (E1 prüfte, ob die Momentaufnahme ihn liefert; das ist am Code noch nicht belegt). Maßgeblich bleibt die fail-closed-Prüfung `GESTOPPT` im Geräte-Thread unmittelbar vor `Settings.Load` (`Steuerung._lade_set`). Der Wechsel selbst stoppt nichts und startet nichts.
5. Der Wechsel selbst: `_stelle_betriebsart(TROCKENLAUF)`. **Rückfall:** Scheitert Wechsel oder Neuverbinden (Fehler, `SkriptTimeout`, `GeraetBelegt`), wird einmal versucht, die ursprüngliche Betriebsart wiederherzustellen (`_stelle_betriebsart(vorher)`). Gelingt das nicht, meldet der Aufruf laut: "Wechsel fehlgeschlagen; Sitzung in Betriebsart <x>, Gerät <nicht> verbunden, nichts geladen". `ok = False`, `streng` wirft. Der Rückfall zählt nicht als Erfolg.
6. Danach das normale Laden (Abschnitt 3 unten, unverändert).

### 3.3 Rückkehr nach dem Laden (Varianten)

| Variante | Verhalten | Vorteile | Nachteile |
|---|---|---|---|
| **V1 (Empfehlung):** Betriebsart bleibt TROCKENLAUF | wie `trockenlauf()` heute; Ergebnis und Ausgabe sagen deutlich "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF, bleibt so" | ein Wechsel; `_geladene_set` und Gerätestand bleiben erhalten (ADR-036-Hinweis im Protokoll); kein zweiter Trenn-/Verbindungszyklus an der echten PSV | Schreibsperre von NUR_LESEN entfällt für den Rest der Sitzung (späteres `setze_einstellungen` wird nicht mehr abgelehnt) |
| V2: immer zurück nach NUR_LESEN | zweiter Wechsel nach dem Laden, auch bei Fehler | Schreibfenster nur für das Laden; Betriebsart des Nutzers bleibt | **Der Rückwechsel löscht `_geladene_set`, `_probe_einstellungen_ok` und den Gerätestand** (`_tausche`, Punkt 3): der ADR-036-Hinweis "zuletzt geladene .set" im Messprotokoll geht verloren, obwohl die PSV die Einstellungen behält; zwei Trenn-/Verbindungszyklen an der echten PSV (am Gerät unbestätigt); der Rückwechsel kann selbst scheitern |
| V3: zurück nur, wenn nichts geladen wurde (Fehlschlag) | Erfolg: bleibt TROCKENLAUF; Fehlschlag: zurück nach NUR_LESEN | Fehlversuch hinterlässt keinen Wechsel | Verhalten hängt vom Ergebnis ab, schwer zu erklären; bei "Teilzustand möglich" unklar, was gilt |

Empfehlung V1, weil sie dem bestehenden Verhalten von `trockenlauf()` entspricht, Zustand nicht vernichtet und die geringste Zahl an COM-Zyklen am Gerät erzeugt; der Preis (Schreibsperre fällt) wird durch ausdrückliche Ausgabe und Doku sichtbar gemacht. Blockierende Frage 1 in Abschnitt 8.

**Befund zu ADR-036 (unabhängig von dieser Entscheidung):** `_geladene_set` wird bei **jedem** Geräte-Tausch gelöscht. Schon heute verliert die Sitzung die Erinnerung an eine manuell geladene `.set`, sobald danach ein Betriebsartwechsel stattfindet (z. B. `s.lade_set_datei` in TROCKENLAUF, dann `s.messen()` in MESSEN). Der Protokollhinweis aus SET-PLAN-1 Abschnitt 4 gilt daher nur, wenn zwischen Laden und Durchgang kein Wechsel liegt. Beheben ließe sich das nur in `steuerung.py` (Außerhalb dieses Pakets); hier nur Doku-Warnung und Charakterisierungstest (Frage 2, Abschnitt 8).

**Wirkung auf Freigabe, Nachweis, Warteschlange, Protokoll:**
- `SkriptFreigabe` (`_freigabe_bindung`) ist an Messreihe und Epoche gebunden, **nicht** an die Betriebsart: Ein Wechsel verwirft oder erteilt nichts, `lade_set_datei` verbraucht keine Freigabe. Test.
- Trockenlauf-Nachweis (`_trockenlauf_gueltig`, an die erste Messung gebunden; seit ADR-052 keine Pflicht mehr): vom Wechsel unberührt; ein `.set`-Laden gilt **nicht** als Trockenlauf und erzeugt keinen Nachweis.
- Warteschlange: unberührt; Wechsel nur in `BEREIT`/`BEENDET`, sonst Ablehnung vor dem Wechsel.
- Protokollierung des Wechsels: (a) bestehendes Sitzungsereignis `geraet_getauscht` (Betriebsart steht im Text), (b) neue Felder `betriebsart_vorher`, `betriebsart_nachher`, `gewechselt` im `SetLadeErgebnis`, (c) Klartextzeile in `hinweise` und `text()`. Ein eigenes Ereignis "Wechsel durch .set laden" bräuchte eine Änderung in `sitzung.py` (GUI-TL-1, nicht angefasst). Ob das Durchgangs-Messprotokoll ein Ereignis außerhalb eines Durchgangs enthält, ist nicht geprüft (E1); jeder spätere Durchgang protokolliert seine Betriebsart ohnehin selbst (`betriebsart=art.value`).

**Durchlauf durch Whitelist und Richtlinie.** Kein neuer Gerätezugriff: Es bleibt `Settings.Load(pfad, maske)` über S2 (Maske nur ganze `LADEGRUPPEN`, Pfad absolut, `.set`, existiert) und der Rücklese-Weg. `NIE_KATALOG` und Richtlinie bleiben unangetastet. Neu ist nur die Hülle: Pfad zu absolut auflösen (`Path(pfad).expanduser().resolve()`), damit ein relativer Skriptpfad nicht erst am Proxy scheitert.

**Aktiver Generator in der .set.** Entschieden ist S-33 (Warnung bleibt, keine zusätzliche Bestätigung; S-49 als bewusste Lücke akzeptiert). Konsequent:
- Das Laden bleibt erlaubt, auch wenn die .set einen aktiven Generator enthält. Das Ergebnis bleibt `ok`, aber `generator = aktiv` und ein **Pflicht-Hinweis** in `hinweise` und in der Kurzausgabe (eigene Zeile, deutlich): "Generator in der .set AKTIV. Die Software schaltet ihn nie selbst ein; ein Scan würde ihn aber starten (ScanEx). Skript-Messen ohne erklärte Anregung wird verweigert (S-32); vor dem Messen am Gerät prüfen."
- Generator **unbekannt** (Stand nach dem Laden nicht lesbar) wird wie aktiv behandelt (fail-closed in der Anzeige: "unbekannt, nicht als aus anzeigen").
- Der Aufruf selbst ruft keine Generator-Zustandsmaschine (ADR-035/037/044) auf: kein Schreiben, kein Starten, kein Stoppen. Ob schon das Laden am Gerät den Signalausgang einschaltet, ist unbelegt und am Gerät zu prüfen (Abschnitt 7, Zeile 3).

**Geräte-Thread, Anfragenummer, Wartelogik.** Wie `setze_einstellungen`: `nummer = self.sitzung.lade_set_datei(pfad)`, dann `_warte_bis(lambda b: lesung is not None and lesung.anfrage >= nummer, was=".set laden", timeout_s=...)` und `lesung = self.sitzung.einstellungs_lesung()`. Weil der Zähler mit `setze_einstellungen` geteilt ist, genügt `anfrage >= nummer` (kein Verwechseln mit älterem Ergebnis). Zeitlimit: Vorschlag eigene Konstante `SET_LADEN_TIMEOUT_S` mit dem Wert von `EINSTELLUNGEN_TIMEOUT_S` (300 s), im Docstring als unbelegte Annahme gekennzeichnet; die COM-Aufrufgrenze im Geräte-Thread (`aufruf_grenze_s` 60 s) bleibt die eigentliche Schranke, ein Hänger führt zu `GERAET_UNKLAR` (Lesung `ok = False`).

**Fehlerfälle** (jeweils lauter, nie stiller Erfolg):

| Fall | Verhalten |
|---|---|
| Datei fehlt, Endung falsch, leerer Pfad | `ValueError` aus `Sitzung.lade_set_datei` bleibt (vor jedem Gerätezugriff) |
| Betriebsart `NUR_LESEN` | automatischer Wechsel nach TROCKENLAUF (3.1 bis 3.3), vorher die Vorprüfungen; Wechsel/Neuverbinden scheitert: Rückfall, `ok = False`, bei `streng` Ausnahme |
| `GERAET_UNKLAR`, Gerät verloren, aktive Probe | kein Wechsel, `ValueError`/`ok = False` mit Klartext |
| Durchgang läuft, nicht verbunden | `ValueError` wie bisher |
| Gerät nicht `GESTOPPT`, fremde Messung | Lesung `ok = False` "nichts geladen" (steht in `meldung`) |
| PSV lehnt ab / Einstellungen gesperrt (Dialog offen) | `ok = False`, `meldung` nennt den Grund; Dialogstatus wie in der GUI |
| Teilladung (Fehler beim Laden, Stand danach gelesen) | `ok = False`, `meldung` "Teilzustand möglich"; der gelesene Stand steht trotzdem im Ergebnis (Anzeige "unvollständig, nicht verwenden") |
| Geladen, Stand nicht lesbar | `ok = False`, `meldung` ".set geladen, aber Stand nicht lesbar", Generator "unbekannt" |
| Zeitüberschreitung des Wartens | `SkriptTimeout` mit Hinweis: Befehl kann noch laufen, Stand mit `s.sitzung.einstellungs_lesung()` prüfen, nicht blind wiederholen |
| `streng=True` (Standard) und `ok = False` | Ausnahme `SetLadenFehlgeschlagen(SkriptFehler)` mit `.ergebnis` (wie `EinstellungenFehlgeschlagen`) |

## 4. Verhältnis zur Warteschlange und zur Freigabe (Frage 3)

- **Laden je Messung bleibt unverändert.** Die Messung lädt weiter ihre `.set` aus dem Eintrag beim Start (`s.messung(name, set)`); die manuelle Ladung ändert weder Warteschlange noch Protokollschema noch `SkriptSitzung.messung`. Ein Laden vor einem Durchgang wird von der Messung überschrieben, sofern sie eine `.set` hat.
- **Wichtige Folge, die in die Doku gehört:** Messungen **ohne** `.set` (R-091) laufen mit dem zuletzt geladenen PSV-Stand (Messpunkte, Abgleich, Generator). Das Messprotokoll trägt dafür schon den Hinweis aus ADR-036; der Skriptaufruf macht diesen Weg nutzbar und muss im Handbuch davor warnen.
- **Keine `SkriptFreigabe` nötig.** Begründung: Die Freigabe (R-081, ADR-042) schaltet das **Messen** (Scan, Anregung) frei. Laden ändert Einstellungen, Messpunkte und Abgleich, startet aber keinen Scan und keine Anregung, und wird genauso in der GUI ohne Freigabe angeboten. Die Sicherung ist die bewusste Betriebsartwahl (mindestens TROCKENLAUF, Betriebssperre der echten PSV), `GESTOPPT`-Pflicht und die Richtlinie. Auch **keine Bestätigung** im Aufruf: Die GUI-Sicherheitsabfrage bei Ersetzen ungespeicherter Änderungen entfällt im Skript (keine Person davor); der Hinweis auf ersetzte Messpunkte und Abgleich steht in der Ausgabe. Das ist ein Vorschlag, Frage 4 in Abschnitt 8 (nicht blockierend).
- Läuft ein Durchgang (auch pausiert), lehnt `lade_set_datei` ab, wie `setze_einstellungen`.

## 5. Dateien, Funktionen, Tests, Doku (Frage 4)

**Etappen** (jede einzeln lauffähig, Reihenfolge nach Risiko: zuerst der Teil mit dem größten Unsicherheitsanteil):

| Etappe | Inhalt | Dateien | Verifikation |
|---|---|---|---|
| E1 | **Wechsel zuerst (größte Unsicherheit):** (a) Mit der Attrappen-Fabrik aus `test_skript_sk5.py` (psv-Sperre je Betriebsart) prüfen: NUR_LESEN nach TROCKENLAUF über `_stelle_betriebsart` hält die Betriebssperre durchgehend, Fehler der Fabrik für TROCKENLAUF lässt die Sitzung ohne Gerät (`_geraet = None`), Rückfall nach NUR_LESEN stellt Verbindung her; (b) ob TROCKENLAUF-Adapter ohne Messdaten-Ordner erzeugt wird; (c) ob die Momentaufnahme den Gerätezustand für die GESTOPPT-Vorprüfung liefert; (d) ob ein Ereignis außerhalb eines Durchgangs ins Messprotokoll gelangt; (e) wie der Simulator "Generator aktiv in der .set", `TeilLaden`, `LadeFehler` abbildet (fehlt ein Mittel, kleinste Erweiterung am **Simulator**, nicht am Ablauf, planen und melden) | `geraet/simulator.py` (nur falls nötig), `tests/skript/` | kurze Testläufe, Ergebnis im Bericht; trägt der Wechselweg nicht, zurück in die Planung (Umplanen, P5) |
| E2 | `SetLadeErgebnis` (mit Wechselfeldern), `SetLadenFehlgeschlagen`, Formatierung `text(voll)` als reine Funktionen (kein Gerät) | `software/src/ldv_automation/skript.py` | Unit-Tests der Formatierung gegen handgeschriebene `EinstellungsLesung`-Objekte (Kurz und voll, nicht lesbar als `–`, Einheiten aus dem Katalog, Zeile "Betriebsart gewechselt") |
| E3 | `SkriptSitzung.lade_set_datei`: Pfad absolut, Vorprüfungen (3.2), Wechsel mit Rückfall über `_stelle_betriebsart`, Anfragenummer, Warten, Ergebnisbau, `streng`; Docstring von `SkriptSitzung` (Warnung zu `s.sitzung`) anpassen. Den Wechselteil als kleine eigene Hilfsfunktion kapseln (testbar) | `skript.py` | Simulator-/Attrappen-Tests (unten) |
| E4 | Doku: `software/docs/skript.md` (neuer Unterabschnitt in Abschnitt 9 zu "`.set` laden und anzeigen": Betriebsartwechsel und seine Folge, R-091-Folge, ersetzte Messpunkte, Generator-Zeile; Zeile in der Betriebsartenübersicht), Funktionsliste Zeilen 59 und 60, Prüfanleitung (Abschnitt 7), Nachverfolgung R-090; ADR-053 nach Freigabe | siehe Abschnitt 6 | Durchsicht; Beispiele aus der Doku laufen als Test (Muster `test_skript_*`) |

**Tests** (neue Datei `software/tests/skript/test_skript_set_laden.py`, Simulator, Hilfen `an_sync`/`oeffne_sync`/`set_datei`):
1. Laden in `SIMULATOR`: `ok`, `werte` enthalten `fft.linien` usw., `messpunkte` gesetzt, `sha256` gleich Dateihash, `text()` enthält Einheiten und die Zeile "Messpunkte".
2. **Wechsel:** `NUR_LESEN` (psv-Attrappe mit Betriebssperre wie `test_skript_sk5.py`): `lade_set_datei` wechselt nach TROCKENLAUF, lädt, `gewechselt`, `betriebsart_vorher/nachher`, Hinweis in `text()`; `s.sitzung.betriebsart` ist danach TROCKENLAUF (V1). Aufrufreihenfolge im Protokoll: Wechsel vor `lade_einstellungen`. Die Betriebssperre gilt über den ganzen Wechsel als gehalten (ein fremder `halte()` dazwischen scheitert).
2a. **Kein Wechsel in SIMULATOR, TROCKENLAUF, MESSEN:** `gewechselt = False`, Betriebsart unverändert.
2b. **Kein Wechsel bei laufendem oder pausiertem Durchgang** (`ValueError`, Betriebsart weiter NUR_LESEN, kein `lade_einstellungen`), bei aktiver Probe-Anregung und bei `GERAET_UNKLAR`.
2c. **Wechsel nur bei bekanntem Zustand GESTOPPT; unbekannt verweigert:** Gerätezustand nicht `GESTOPPT` oder unbekannt (laufende fremde Messung im Simulator): kein Wechsel, nichts geladen. Fällt der Zustand erst im Geräte-Thread auf: `ok = False`, "nichts geladen", Verhalten der Betriebsart wie in V1 dokumentiert und getestet.
2d. **Rückfall bei Fehler:** Fabrik wirft für TROCKENLAUF: Betriebsart wieder NUR_LESEN und verbunden, `ok = False`, `streng` wirft, kein `lade_einstellungen`; scheitert auch der Rückfall: laute Meldung mit dem tatsächlichen Zustand, Sperre bleibt (fail-closed) bzw. wird nur bei sauberem Zustand freigegeben (wie `gib_sperre_frei`).
2e. **Freigabe und Nachweis unberührt:** eine erteilte `SkriptFreigabe` und ein gesetzter Trockenlauf-Nachweis gelten nach dem Wechsel unverändert; `lade_set_datei` verbraucht keine Freigabe.
2f. **Charakterisierung `_geladene_set`:** nach `lade_set_datei` ist die Datei (Pfad, SHA-256) gemerkt und bleibt über `trockenlauf()` erhalten; nach einem folgenden Wechsel nach MESSEN ist sie weg (Ist-Verhalten, nur eingefroren, nicht geändert).
3. Datei fehlt / Endung falsch: `ValueError`, kein Geräteaufruf, **kein Wechsel**.
4. `LadeFehler` im Drehbuch: `streng=True` wirft `SetLadenFehlgeschlagen`, `streng=False` liefert `ok = False` mit "Teilzustand".
5. `TeilLaden` mit Modus ungleich FFT: Hinweis in `hinweise`.
6. Generator aktiv nach dem Laden (E1): `generator == aktiv`, Pflicht-Hinweis im `text()`; Stand unlesbar: "unbekannt", nie "aus".
7. Gerät nicht `GESTOPPT` (laufende fremde Messung im Simulator): `ok = False`, "nichts geladen".
8. Zeitüberschreitung: `SkriptTimeout` mit Hinweis "nicht blind wiederholen" (Muster aus `test_skript_einstellungen.py`).
9. Durchgang läuft: `ValueError`.
10. Die Messung lädt unverändert ihre `.set` danach (Regression: bestehende `test_skript_*` laufen weiter).
Abdeckung >= 90 % bleibt (Standard-Prüfung aus `KONVENTIONEN.md`: `uv run ruff check .`, `ruff format --check .`, `mypy --strict .`, `pytest --cov --cov-fail-under=90`).

**Protokoll und Laborbuch.** Kein neues Protokollfeld und keine Schemaänderung nötig (ADR-036 deckt "zuletzt geladen" im Messprotokoll bereits ab). Das Ereignis `einstellungslesung` entsteht ohnehin. Laborbuch: nach der Umsetzung Eintrag nach `_vorlage.md`; Gerätetest nach Bestätigung über `/laborbuch`. **ADR-053 nötig** (Betriebsartwechsel durch `lade_set_datei`, Entwurf Abschnitt 10); Anlage durch den Orchestrator nach Freigabe.

**Aufwand (SET-PLAN-2):** mittel (Code ~170 Zeilen in einer Datei inkl. Wechsel mit Rückfall, ~16 Tests, ADR, Doku). Gegenüber SET-PLAN-1 etwa +50 Zeilen und +6 Tests. Der Wechsel selbst nutzt vorhandene Mechanik. Modellvorschlag für den Orchestrator: normale Implementierung genügt, es gibt keine neue numerische Methode; Review mit anderem Modell wegen Sicherheitsbezug (Ladepfad am Gerät).

## 6. Betroffene Dateien

- Neu/ändern: `/home/user/BA_Jakob-Busch_P/software/src/ldv_automation/skript.py` (Methode, zwei Klassen, Konstante, Docstring `SkriptSitzung`).
- Neu: `/home/user/BA_Jakob-Busch_P/software/tests/skript/test_skript_set_laden.py`.
- Nur falls E1 es nötig macht: `/home/user/BA_Jakob-Busch_P/software/src/ldv_automation/geraet/simulator.py`.
- Neu nach Freigabe (Orchestrator): `/home/user/BA_Jakob-Busch_P/in_progress/entscheidungen/ADR-053_betriebsartwechsel-durch-set-laden.md` (nächste freie Nummer nach ADR-052).
- Doku: `software/docs/skript.md`, `in_progress/planung/2026-12-21_skript_funktionsliste.md` (und `.docx`, falls es wie bisher mitgeführt wird), `software/docs/pruefanleitung_skript_messen.md` oder eigene kurze Prüfanleitung, `in_progress/anforderungen/nachverfolgung.md`, `TODO.md`, Laborbuch, `in_progress/ki-nutzung.md`.
- **Nicht angefasst:** `sitzung.py`, `ablauf/steuerung.py`, `ablauf/einstellungen.py`, `geraet/com/richtlinie.py`, `gui/*`, `domaene/einstellungen.py`.

## 7. Risiken und was am Gerät zu prüfen bleibt (Frage 5)

**Risiken**
- `Settings.Load` am Gerät unbestätigt: Verhalten bei fehlender Maskengruppe, unvollständiger `.set` und offenem Einstellungsdialog ist nur simuliert (I3, C3). Das Feature darf erst nach Gerätetest als bestätigt gelten.
- Messungen ohne `.set` übernehmen den geladenen Stand (Messpunkte, Abgleich, Generator): Verwechslungsgefahr. Gegenmaßnahme: Doku und Hinweis in der Ausgabe, Protokollhinweis besteht.
- Generator aktiv in der .set: nur Warnung (S-33/S-49, vom Nutzer so entschieden); ob das Laden allein den Signalausgang einschaltet, ist unbelegt.
- Kurzausgabe könnte als "Datei-Inhalt" gelesen werden. Gegenmaßnahme: Kopfzeile "vom Gerät nach dem Laden gelesen" (SET-ANA-1: Dateiformat undokumentiert, keine Offline-Werte).
- Die Zeitgrenze 300 s ist eine unbelegte Annahme (Muster von `setze_einstellungen`).
- Überlappung mit `speichere_set_datei`: kein Konflikt (anderer Befehl), aber beide laufen im selben Geräte-Thread nacheinander.
- **Betriebsartwechsel am Gerät (neu):** Der Wechsel trennt den COM-Adapter und baut einen neuen auf (`CoUninitialize`/Neuaufbau, erneutes `GetApplication` an die laufende PSV). Gleicher Weg wie `trockenlauf()` aus NUR_LESEN, aber **am Gerät nicht bestätigt**, dass dieser Wechsel unter realer PSV ohne Nebenwirkung läuft (bestätigt sind Verbinden, Lesen, Trockenläufe; ob mit Wechsel aus NUR_LESEN, ist nicht belegt). Mögliche Auffälligkeiten: Verbindungsaufbau dauert länger, PSV meldet einen Dialog, Wechsel hängt (`SkriptTimeout`/`GERAET_UNKLAR`, Sperre bleibt dann fail-closed gehalten).
- **Schreibsperre fällt (V1):** Nach dem Aufruf sind in der Sitzung Schreibzugriffe (S2 bis S5, S9) erlaubt, obwohl der Nutzer NUR_LESEN gewählt hatte; ein späteres `s.setze_einstellungen(...)` im selben Skript wird nicht mehr abgelehnt. Gegenmaßnahme: Ausgabezeile, Doku, ADR; kein Scan möglich (`ScanEx` bleibt MESSEN und Freigabe vorbehalten).
- **`_geladene_set` geht bei jedem Betriebsartwechsel verloren** (Befund 3.3): kann bei Ladung gefolgt von `messen()` ohne `.set` zu einem Protokoll ohne Hinweis führen, obwohl die PSV den geladenen Stand nutzt (R-091). Nicht Teil dieses Pakets zu beheben.
- **Fehlerfall Fabrik:** Scheitert die Erzeugung des TROCKENLAUF-Geräts, hat die Sitzung kurz kein Gerät; der Rückfall muss das auffangen (Test 2d). Am echten Gerät nicht erprobt.

**Zeilen für die Prüfanleitung** (Gerät, nur durch den Nutzer; nie als bestanden melden, bevor er bestätigt):

| Nr | Schritt | Erwartung |
|---|---|---|
| 1 | Skript in `NUR_LESEN` mit `s.lade_set_datei("...test_5000Hz.set")`, Gerät gestoppt, vorher Messpunktzahl in PSV notieren | Ausgabe nennt "Betriebsart gewechselt NUR_LESEN nach TROCKENLAUF"; `.set` geladen; PSV bleibt offen, kein Dialog, nichts gestartet; Dauer des Wechsels notieren |
| 1a | Während des Skripts die Oberfläche (zweite Instanz) verbinden wollen | Verbinden abgelehnt ("Skript hält das Gerät"): Betriebssperre blieb über den Wechsel gehalten; nach Skriptende ist sie frei |
| 1b | Nach Schritt 1 im selben Skript `s.sitzung.betriebsart` ausgeben (nur Beobachtung) | TROCKENLAUF (V1); Hinweis in der Doku bestätigt |
| 1c | PSV mit laufender eigener Messung (Gerät nicht gestoppt), Skript wie in 1 | Kein Laden; kein Wechsel ("nicht gestoppt ... Stand beim Verbinden", bei unbekanntem Zustand "Gerätezustand nicht bekannt") bzw. "nichts geladen"; die Messung in der PSV läuft unverändert weiter |
| 2 | Skript in `TROCKENLAUF`, Gerät gestoppt, `test_5000Hz.set` laden, `print(r.text())` | Ausgabe stimmt mit der PSV-Anzeige überein (laut README der Vorlage: FFT 5 kHz, 400 Linien, Mittelung komplex 3, Rechteckfenster, Generator aus, 153 Punkte); Abweichungen notieren, nicht deuten |
| 3 | `.set` mit **aktivem** Generator (nur falls der Nutzer eine hat; Ausgang am Verstärker nicht angeschlossen bzw. Verstärker aus) laden | Pflicht-Hinweis "Generator AKTIV"; am Gerät beobachten, ob der Ausgang schon durch das Laden aktiv wird |
| 4 | Einstellungsdialog in PSV offen lassen, laden | Ablehnung "gesperrt" mit Klartext, `ok = False` |
| 5 | Datei nicht vorhanden, Pfad relativ | `ValueError` bzw. aufgelöster Pfad, kein Zugriff auf das Gerät |
| 6 | Messpunkte und 3D-Abgleich in PSV vor und nach dem Laden ansehen | Ersetzt wie im Hinweis (I3, M4b 3.3); Abweichung notieren |
| 7 | Danach `s.messung("test")` **ohne** `.set` und Trockenlauf | Messprotokoll enthält den Hinweis auf die zuletzt geladene Datei (Pfad, SHA-256) |
| 8 | Laden während eine Messung läuft (nur Trockenlauf) | Ablehnung (Durchgang läuft) |

## 8. Offene Fragen an den Nutzer

**Entschieden (Nutzer 2026-12-21):** Automatischer Wechsel NUR_LESEN nach TROCKENLAUF statt Ablehnung; Plan sonst freigegeben mit den Annahmen: Rückgabe statt Selbstdruck, keine Freigabe/Bestätigung, Kurzausgabe wie in Abschnitt 2, kein `lies_einstellungen` ohne Laden, aktiver Generator nur Warnung (S-33).

**Blockierend**
1. **Rückkehr nach dem Laden (3.3).** Soll die Sitzung nach `lade_set_datei` in TROCKENLAUF bleiben (V1, Empfehlung), immer nach NUR_LESEN zurückkehren (V2) oder nur nach einem Fehlschlag zurückkehren (V3)? *Auswirkung:* V1 hebt die Schreibsperre von NUR_LESEN für den Rest der Sitzung auf; V2 hält sie, löscht aber beim Rückwechsel `_geladene_set` und den Gerätestand und macht einen zweiten Trenn-/Verbindungszyklus an der echten PSV. *Annahme ohne Antwort:* V1.

**Nicht blockierend (Annahme bis zur Klärung)**
2. **`_geladene_set` und Betriebsartwechsel (Befund 3.3).** Soll das Verlieren des ADR-036-Hinweises bei einem Betriebsartwechsel zwischen Laden und Messen separat behoben werden (Eingriff in `steuerung.py`, eigenes Paket)? *Annahme:* nein, nur Doku-Warnung und Charakterisierungstest.
3. **Protokollierung des Wechsels.** Reicht Ergebnisfeld, Hinweiszeile in der Ausgabe und das vorhandene Ereignis `geraet_getauscht`, oder soll ein eigenes Sitzungsereignis entstehen (Änderung in `sitzung.py`, nach GUI-TL-1)? *Annahme:* reicht.
4. **Wechsel erst nach GESTOPPT-Vorprüfung.** Wechsel nur bei bekanntem Zustand GESTOPPT; unbekannt wird verweigert (fail-closed, in SET-UMS-1 so umgesetzt); zusätzlich Prüfung im Geräte-Thread.

## 9. Abhängigkeiten zu GUI-TL-1

- GUI-TL-1 arbeitet an `sitzung.py` und der GUI. Dieses Paket **schreibt in keine dieser Dateien**: Es nutzt `Sitzung.lade_set_datei`, `Sitzung.einstellungs_lesung`, `Sitzung.zustandsbild` und `betriebsart` unverändert. Schreibkonflikt damit ausgeschlossen, sofern GUI-TL-1 `skript.py` und `tests/skript/` nicht ändert.
- **Schnittstellenabhängigkeit (nur lesend):** Ändert GUI-TL-1 Signatur oder Verhalten von `lade_set_datei`, `einstellungs_lesung` oder `Zustandsbild.geraete_stand`, muss E3 angepasst werden. Vor Beginn von E3 den Stand von `sitzung.py` prüfen (`git diff`), und die Umsetzung erst starten, wenn GUI-TL-1 abgeschlossen oder bestätigt unabhängig ist.
- **Doku-Konflikt:** `software/docs/skript.md`, die Funktionsliste und weitere Planungsdateien haben im Arbeitsbaum unveröffentlichte Änderungen (`git status`). E4 darf erst nach deren Abschluss bzw. Commit laufen, damit nichts überschrieben wird.
- Es schreibt immer nur ein Agent in dieselben Dateien: E2 bis E4 sequenziell, nach GUI-TL-1.

## 10. ADR-Entwurf (Anlage nach Freigabe durch den Orchestrator)

**ADR-053: Betriebsartwechsel durch `lade_set_datei` (NUR_LESEN nach TROCKENLAUF)** · Datum 2026-12-21 · Status: Entwurf, Nutzerentscheidung "automatisch wechseln" liegt vor, Rückkehr-Variante offen. Bezug: R-090, R-091, ADR-033, ADR-036, ADR-052, S-33.

- **Kontext:** Laden einer `.set` ändert PSV-Einstellungen, Messpunkte und Abgleich und ist nur mit Schreibzugriff möglich (Richtlinie S2: ab TROCKENLAUF). Das Skript kann in NUR_LESEN öffnen.
- **Alternativen:** (A) in NUR_LESEN ablehnen mit Hinweis (Empfehlung des Planers, wie `setze_einstellungen`); (B) automatisch nach TROCKENLAUF wechseln und dort bleiben (gewählt, V1 Empfehlung); (C) wechseln und zurückkehren (V2/V3); (D) Wechsel nur mit ausdrücklichem Parameter (`wechsle_betriebsart=True`).
- **Entscheidung:** Nutzer 2026-12-21: automatischer Wechsel. Rückkehr: offen (Frage 1), Vorschlag V1.
- **Begründung (Nutzer):** Skripte sollen nicht an einer Betriebsart scheitern; der Wechsel entspricht dem bestehenden Verhalten von `trockenlauf()`.
- **Konsequenzen:** NUR_LESEN schützt nicht mehr vor `.set`-Laden (nur noch vor Scan); Schreibsperre fällt für die Restsitzung (V1); Betriebssperre unverändert gehalten; Ergebnis und Ausgabe nennen den Wechsel; `_geladene_set` geht bei späteren Wechseln verloren (Befund); am Gerät unbestätigt; Hardwaretest nie als bestanden melden, bevor der Nutzer ihn bestätigt.

## Rückmeldung an den Orchestrator

**Paket:** SET-PLAN-2 · **Status:** PLAN ZUR FREIGABE (eine blockierende Rückfrage mit Standardannahme V1)

**Was geändert wurde:** nur `/home/user/BA_Jakob-Busch_P/in_progress/planung/2026-12-21_SET-PLAN-1_set-laden-und-anzeigen.md` (Stand SET-PLAN-2 kenntlich gemacht). Kein Code, nichts committet.
**Wie verifiziert:** Code gelesen, keine Tests ausgeführt (Planung): `skript.py` `_stelle_betriebsart`, `_starte`, `oeffne`; `sitzung.py` `setze_betriebsart`, `sperre_gehalten`, `_pflege_sperre`, Freigabe-/Nachweisbindung; `ablauf/steuerung.py` `_tausche`; `zusammenbau.py` `braucht_sperre`, `erzeuge_fabrik`; `geraet/com/adapter.py` (`schreiben_erlaubt`, `trenne`), `richtlinie.py` S2; ADR-052; `skript.md` Z. 77.
**Kernbefunde:** (1) Wechsel geht in der offenen Sitzung über den vorhandenen Helfer `_stelle_betriebsart` (derselbe Weg wie `trockenlauf()`), Voraussetzung Ruhe, keine Probe. (2) Betriebssperre wird dabei weder abgegeben noch neu genommen (`sperre_gehalten`); meine Aussage in SET-PLAN-1 dazu war falsch und ist korrigiert. Die eigentliche Wirkung: Schreibzugriffe S2 bis S5, S9 werden freigeschaltet. (3) Wechsel löscht `_geladene_set`, Gerätestand, `_probe_einstellungen_ok`; ein Rückwechsel (V2) würde den ADR-036-Hinweis zerstören; das gilt schon heute bei jedem Betriebsartwechsel. (4) Freigabe und Trockenlauf-Nachweis hängen nicht an der Betriebsart, bleiben unberührt. (5) Scheitert die Geräteerzeugung, bleibt die Sitzung ohne Gerät; Rückfall nötig und geplant.
**Annahmen:** wie im Auftrag genannt (Rückgabe statt Selbstdruck, keine Freigabe/Bestätigung, Kurzausgabe, kein `lies_einstellungen`, Generator nur Warnung); zusätzlich: kein Wechsel nach MESSEN, kein Wechsel bei `GERAET_UNKLAR`, Vorprüfungen vor dem Wechsel, Wechsel einmal mit Rückfall; Ereignisprotokollierung über vorhandenes `geraet_getauscht` plus Ergebnisfelder; V1 als Rückkehr.
**Sichtbare Verhaltensänderungen und Risiken:** neuer Skriptaufruf mit Betriebsartwechsel (V1: Sitzung bleibt danach in TROCKENLAUF, Schreibsperre entfällt); Risiken in Abschnitt 7.
**Unverifiziert:** Wechsel NUR_LESEN nach TROCKENLAUF an der echten PSV; `Settings.Load` am Gerät; ob der TROCKENLAUF-Adapter ohne Messdaten-Ordner erzeugt wird; ob die Momentaufnahme den Gerätezustand für die Vorprüfung liefert; ob ein Ereignis außerhalb eines Durchgangs ins Messprotokoll gelangt (alles in E1 zu klären). Nichts am Gerät bestätigt.

**Rückfragen:**
- [blockierend] Rückkehr nach dem Laden: V1 bleibt TROCKENLAUF (Empfehlung), V2 immer zurück nach NUR_LESEN, V3 zurück nur bei Fehlschlag? *Auswirkung:* siehe 3.3. *Annahme ohne Antwort:* V1.
- [nicht blockierend] Verlust von `_geladene_set` bei Betriebsartwechsel separat beheben (`steuerung.py`)? *Annahme:* nein, nur Doku und Charakterisierungstest.
- [nicht blockierend] Protokollierung des Wechsels über vorhandene Mittel ausreichend? *Annahme:* ja.
- [nicht blockierend] GESTOPPT-Vorprüfung vor dem Wechsel; unbekannter Zustand verweigert (fail-closed). *Entschieden in SET-UMS-1/NACHB-1.*

**ADR:** ADR-053 Entwurf in Abschnitt 10; Anlage nach Freigabe (Entwurfsentscheidung mit echten Alternativen).
**Vorschlag für KONVENTIONEN.md:** keiner.
**Review-Empfehlung:** nach E3 Review mit Schwerpunkt: Wechsel nur aus NUR_LESEN und nie nach MESSEN, Vorprüfungen vor dem Wechsel, Rückfall (Sitzung nie ohne Gerät stehen lassen), Betriebssperre über den Wechsel gehalten, Generator "unbekannt" nie als "aus", Warte-Logik `anfrage >= nummer`.
**Abhängigkeit:** E3 und E4 erst nach GUI-TL-1 und nach Abschluss der offenen Änderungen an `skript.md` und Funktionsliste.
