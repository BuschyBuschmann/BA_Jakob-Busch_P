# A5-3-PLAN: Anregung im Messweg aus dem Skript (S-42, R-081, O16)

**Stand:** 2026-12-21 · **Art:** Planung (kein Code geändert) · **Status:** PLAN ZUR FREIGABE
**Bezug:** R-081, R-092, O16, ADR-035, ADR-037, ADR-042, ADR-043, ADR-044; `2026-12-21_sperren_entscheidungen.md` (S-40, S-42), `2026-12-16_A5_plan-skript-messung-ohne-person.md`.
**Größe:** groß (Sicherheitspfad, mehr als 5 Dateien). Umsetzung in vier Etappen, Opus-Review nach E3.
**Nicht Teil:** Oberfläche (S-33), Laserregeln (Software setzt Laser und Messpunkt weiter nie, `NIE_KATALOG` unverändert), Probe-Weg (nur die gemeinsame Obergrenze 10 V wirkt dort mit).

---

## 1. Befund (Ist)

| Nr. | Befund | Fundstelle |
|---|---|---|
| B1 | Vor jedem Skript-Scan prüft `_generator_verbietet_scan`: nur gelesen „aus“ (`GeneratorStand.unbedenklich`: `aktiv is False`, `GeneratorsOn` nicht `True`, Anzahl höchstens 1). Das ist die Verweigerung von ADR-044. Sie gilt nur mit `skript_freigabe` und nicht im Trockenlauf. | `ablauf/steuerung.py:2655`, `2932`; `ablauf/geraetestand.py` |
| B2 | `ScanEx` startet einen in der `.set` aktiven Generator selbst ([HB] 8-3). Der Scan braucht daher `Generator.Active = True`; `GeneratorsOn=True` und `Start(Continuous)` gehören zum Probe-Weg und sind für den Scan **nicht** nötig. | ADR-044 Kontext; `ablauf/anregung.py` |
| B3 | Die Anregungsschicht (`Anregung`, `AnregungsZugriff`, Richtlinie S18 bis S21) schreibt Amplitude, Offset, Einschwingzeit, Signalform nur im Anregungsfenster Phase VORBEREITET, mit Grenze, schreibt zurück, vergleicht (`REL_TOL_ZURUECKLESEN`) und prüft Amplitude plus \|Offset\| am Ist-Wert. `Generator.Active` ist in S18 freigegeben (`pruefe_generator_aktiv`), wird aber vom Zugriff nie geschrieben (`GeneratorSoll` hat kein Feld dafür). | `geraet/com/anregung_zugriff.py:172`; `richtlinie.py:742`, `941` |
| B4 | **Der Offset ist lesbar:** `lies_generator()` liefert `offset_v`, `amplitude_v`, `aktiv`, `signalausgabe_ein`, `anzahl`, `signalform` (Probe nutzt es). Nicht lesbar ist er nur im `EinstellungsStand` (Gruppe `generator`: `aktiv`, `amplitude_v`, `anzahl`, `signalform_typ`, `generatoren_an`). Die Aussage „Offset nicht lesbar“ (ADR-044) gilt also nur für den Einstellungsstand; ob der Offset am echten Gerät stabil lesbar ist, ist ungeprüft (Gerätetest). | `geraet/com/adapter.py:1140`, `887`; `ablauf/geraetestand.py` |
| B5 | `generator.*` ist im Katalog, aber `setze_parameter` verweigert Generatorfelder („nur Anregungsfenster“). Eine Messung mit `generator.amplitude_v` in `parameter` scheitert heute also am Gerät. | `geraet/com/einstellungen_zugriff.py:1151` |
| B6 | Reihenfolge je Messung heute: `Settings.Load` → `setze_parameter` → Rücklesen → `lies_einstellungsstand` → Abgleich → Generatorprüfung → optional `Settings.Save` → `ScanEx`. Nach der Generatorprüfung kommt **kein** weiteres `Load`. | `steuerung.py:2618` bis `2675` |
| B7 | Die Grenze `generator_amplitude_max_v` ist `None` (gesperrt) in jeder Repo-Konfiguration; es gibt keine Obergrenze im Code (10 V ist nirgends verankert). | `konfig.py:144`; `steuerung.py:312` |
| B8 | `eigene_messung_aktiv` wird von `ScanEx` gesetzt; solange es gesetzt ist, verweigert S18 jedes Generatorschreiben. Zurückgesetzt wird es durch `stoppe()`, wenn der Zustand nicht mehr Scan ist. `GeneratorsOn=False` ist im Fenster unabhängig davon erlaubt (S19). | `richtlinie.py:392`, `737`, `862`; `adapter.py:1107` |

## 2. Entscheidungen im Plan

### 2.1 Pflichtwert ohne Standardwert: je Freigabe, nicht je Konfiguration (Empfehlung)

- **Variante F (empfohlen): Pflichtangabe je Freigabe.** `SkriptFreigabe(anregung_erlaubt=True, anregung_amplitude_max_v=<V>)`. Der Wert steht im Skript, wird bei jedem Durchgang ausdrücklich eingegeben, kommt ins Protokoll (`skript_freigabe`) und hat nirgends einen Standard. Der Code kennt nur die **Obergrenze** `AMPLITUDE_OBERGRENZE_V = 10.0` (Konstante, nicht konfigurierbar, nicht überschreibbar).
  Begründung: Die Freigabe ist ohnehin die ausdrückliche Erklärung (ADR-042); ein Wert in einer Konfigurationsdatei am Messrechner wäre ein stiller Dauerzustand, den ein späteres Skript ohne Nachdenken erbt, und die „Pflicht, einen Wert einzugeben“ wäre dann nur beim ersten Mal erfüllt. Kein Wert im Repo, kein Standard, keine Abhängigkeit von einer Datei am Messrechner.
- **Variante K:** Pflichtangabe in `generator_amplitude_max_v` der Messrechner-Konfiguration. Vorteil: eine zentrale Stelle für Betreuer. Nachteil: dauerhafte Voreinstellung (quasi Standard), das Skript muss nichts erklären.
- **Zusammenspiel:** Ist `generator_amplitude_max_v` in der Konfiguration trotzdem gesetzt, gilt für den Messweg das Strengere (Minimum aus Freigabe und Konfiguration). Es wird nie ein Wert ergänzt.
- Die heutige Sperre (Grenze `None` = gesperrt) wird im Messweg durch die Pflichtangabe in der Freigabe ersetzt; im Probe-Weg bleibt sie unverändert (dort gilt weiter die Konfiguration).

### 2.2 Wohin mit den Anregungswerten (Skript setzt sie ausdrücklich)

Die Werte stehen **je Messung** in `Messung.parameter` unter den vorhandenen Katalogschlüsseln: `generator.amplitude_v` (Pflicht), `generator.offset_v` (Pflicht, ausdrücklich, auch 0.0), `generator.signalform` und `generator.einschwingzeit_s` (optional). Der Frequenzbereich bleibt `fft.start_frequenz_hz`/`fft.end_frequenz_hz` (gewöhnliche Parameter, schon schreibbar; Anregungsband = Messband wie bei der Probe).
Vorteil: keine neue Domänenklasse, die Werte sind schon Teil von `messung_definition` (Bindung der Freigabe an die erste Messung), Trockenlauf-Bindung und Protokollfeld `parameter`.
Die Steuerung **trennt** die Schlüssel `generator.*` von den übrigen Parametern ab, bevor sie `setze_parameter` aufruft (B5). Weitere `generator.*`-Schlüssel (`aktiv`, `signalausgabe_ein`, `frequenz_hz`, `sweep_*`, `burst_*`, `korrekturdatei_aktiv`) sind im Skript-Messweg **nicht setzbar** (Vorprüfung `VORPRUEFUNG`); `Active=True` setzt die Steuerung selbst (siehe 3.3).

### 2.3 Generator-Aktivierung

Der Scan startet den Generator nur bei `Active=True` (B2). Plan: Die Steuerung schreibt `Active=True` im Fenster und liest zurück (neues Feld `GeneratorSoll.aktiv`; die Richtlinie S18 erlaubt es schon). Das ist am Gerät ungeprüft (Frage F2).

### 2.4 Grenze gilt für Amplitude plus \|Offset\|

Unverändert nach ADR-037: Amplitude plus Betrag des Offsets höchstens Grenze, auch am zurückgelesenen Wert. Bei Offset 0 ist das genau „Amplitude höchstens Grenze“.

## 3. Änderungen je Datei

### E1: Obergrenze und Freigabe-Objekt (rein, ohne Gerät)

1. **`domaene/parameter.py`** (oder `geraet/schnittstelle.py`; vom Umsetzer nach Importrichtung zu wählen, `tests/test_importrichtung.py`): `AMPLITUDE_OBERGRENZE_V: Final = 10.0`, Docstring mit Herkunft (Nutzer, 2026-12-21; Obergrenze der PSV-Software) und „kein Standardwert“.
2. **`ablauf/freigabe.py`, `SkriptFreigabe`:** neue keyword-only Felder
   - `anregung_erlaubt: bool = False` (nur `True`/`False`, `bool` strikt),
   - `anregung_amplitude_max_v: float | None = None`.
   `__post_init__`: `anregung_erlaubt=True` verlangt `anregung_amplitude_max_v` endlich, `> 0`, `<= AMPLITUDE_OBERGRENZE_V` (kein `bool`, kein NaN/Inf), sonst `ValueError` mit Text. `anregung_erlaubt=False` mit Wert ist `ValueError` (Widerspruch). Ohne Erklärung bleibt alles wie heute. `FreigabeNachweis.protokoll()` ergänzt `anregung_erlaubt`, `anregung_amplitude_max_v`.
3. **`ablauf/freigabe.py`, `pruefe_freigabe`/`FreigabeLage`:** neue Bedingung `anregung_gedeckt` (jede wartende Messung mit `generator.*` ist durch die Freigabe gedeckt: Anregung erklärt, Amplitude plus \|Offset\| höchstens Grenze, Pflichtschlüssel vorhanden). Frühe Fehlermeldung in Sitzung und Steuerung; die maßgebliche Prüfung läuft zusätzlich je Scan (Einträge sind während des Durchgangs änderbar).
4. **`konfig.py`, `ablauf/steuerung.py` (`AblaufKonfiguration`):** `generator_amplitude_max_v > AMPLITUDE_OBERGRENZE_V` ist `KonfigFehler` bzw. `ValueError`. Betrifft auch die Probe (gewollt, Obergrenze gilt überall).
5. **Tiefenverteidigung** gegen die Obergrenze: `ablauf/anregung.py` (`_pruefe_vorab`: Grenze > Obergrenze → `AnregungGesperrt`), `geraet/com/anregung_zugriff.py` (`oeffne`: `VerweigertFehler`), Simulator (`oeffne_anregungsfenster`).
   *Verifiziert durch:* Unit-Tests der Konstante und der Konstruktorfälle (11 V, 10.000001 V, 10 V ok, 0, negativ, NaN, Inf, `True`, `None` mit `anregung_erlaubt=True`, Wert ohne Erklärung).

### E2: Schreiben und Rücklesen von `Active`

6. **`geraet/schnittstelle.py`:** `GeneratorSoll.aktiv: bool | None = None`. **`geraet/com/anregung_zugriff.py` `schreibe`:** bei `aktiv is not None` `gen.Active = aktiv` schreiben, im Vergleich `lesung.aktiv == soll.aktiv` erzwingen (`AbweichungFehler` sonst). **`geraet/simulator.py`:** gleiches Verhalten (Schreiben, Rücklesen, Fehlerinjektion wie bei den übrigen Feldern). Richtlinie S18 bleibt unverändert (`pruefe_generator_aktiv` deckt es ab; Test ergänzen).
   *Verifiziert durch:* COM-Fake-Tests: Active wird nur in Phase VORBEREITET und nur mit Grenze geschrieben; Abweichung beim Rücklesen verwirft die Ausgabefreigabe.

### E3: Messweg in der Steuerung

7. **`ablauf/steuerung.py`, Vorprüfung (`_vorpruefung`):** `generator.*` aus `parameter` abtrennen (`_trenne_anregung(m.parameter) -> (rest, AnregungsAuftrag | None)`), Pflichtschlüssel, unzulässige Schlüssel, Werte gegen Katalog und Obergrenze prüfen; **ohne Gerät**. Ohne Skript-Freigabe (Oberfläche) bleibt jede `generator.*`-Messung `VORPRUEFUNG` (heutiges Verhalten, ADR-044/S-33 getrennt).
8. **`_fuehre_messung_aus`, Ablauf je Messung mit Anregung** (neue Methode `_bereite_messanregung(aktiv)`, ersetzt für diese Messung den Aufruf von `_generator_verbietet_scan`; Messungen ohne `generator.*` behalten die Prüfung „nur aus“ unverändert):
   1. Gerät `gestoppt` (besteht schon), Freigabe deckt die Messung (Anregung erklärt, Grenze).
   2. `Settings.Load` und `setze_parameter` des Rests laufen **vor** dem Generator (B6); danach folgt kein `Load` mehr.
   3. `oeffne_anregungsfenster(min(Freigabe-Max, Konfig-Max falls gesetzt))`.
   4. `lies_generator`: Anzahl genau 1, `GeneratorsOn` gelesen `False` (fremde Ausgabe wird nie angefasst), sonst `VERWEIGERT`.
   5. `schreibe_generator(GeneratorSoll(amplitude, offset, signalform, einschwingzeit, aktiv=True))` (schreibt, liest zurück, vergleicht, prüft Amplitude plus \|Offset\| am Ist).
   6. **Frische Rücklesung unmittelbar vor `ScanEx`:** `lies_generator` und `lies_einstellungsstand`; verlangt: Anzahl 1, `Active=True`, `GeneratorsOn=False`, Amplitude und Offset gleich Soll (Toleranz `REL_TOL_ZURUECKLESEN`), Signalform gleich Soll (falls gesetzt), Amplitude plus \|Offset\| höchstens Grenze, Zustand weiter `gestoppt`. Jede Abweichung: `ABWEICHUNG` (bricht den Durchgang ab), Scan startet nicht, Nachlauf (9) läuft.
   7. Optional `Settings.Save` (sichert den Stand mit den Generatorwerten), dann `ScanEx` bei offenem Fenster (Phase bleibt VORBEREITET; es gibt weder `GeneratorsOn=True` noch `Start(Continuous)`).
9. **Nachlauf `_beende_messanregung(aktiv)` auf jedem Austrittspfad** (`_schliesse_messung`, `_messung_fehler`, `_haenger`, `_geraet_unklar`, `_abbrechen`, `_trennen`, `_tausche`, `_behandle_internen_fehler`; Muster `_probe_notstopp`/`_probe_vor_geraetewechsel`): `stoppe()` (setzt `eigene_messung_aktiv` zurück, wenn kein Scan mehr läuft), `lies_generator`; ist `GeneratorsOn` nicht `False`, `schalte_signalausgabe(False)` und Rücklesen; danach Zustand `gestoppt` prüfen und Fenster schließen. Gelingt das Abschalten nicht bestätigt: Fehlerart `GERAET_UNKLAR`, Alarmmeldung (R-025, wie `_probe_alarm`), Gerät unklar, kein weiterer Scan. Ein `ZeitlimitFehler` wird nie verschluckt.
10. **Zeitlimit und Stopp** bleiben wie bisher (Pflicht-`zeitlimit_s` je Messung, `_sende_stop`, `stop_frist_s`, Wächter); das Fenster bleibt bis zum bestätigten Ende offen.
11. **`Generator.Active` bleibt nach der Messung `True`** (kein Zurückschreiben; B8: S18 wäre nach `ScanEx` ohnehin verweigert). Folge: Eine spätere Messung ohne Anregung und ohne `.set` wird von der Prüfung „nur aus“ verweigert (fail-closed). Messungen mit `.set` laden `Active` neu. In `skript.md` dokumentieren (Frage F3).
12. **`protokoll/messprotokoll.py`:** optionales Feld `messanregung` je Messprotokoll (Soll, zurückgelesene Ist-Werte vor dem Scan, Grenze, `HINWEISE` aus `anregung.py`, Ergebnis des Nachlaufs); `schema_version` bleibt 4 (nur zusätzlicher optionaler Schlüssel, wie bei `skript_freigabe`). Der Wert des Offsets steht zusätzlich im Ist-Teil.

### E4: Fassade, Dokumentation, ADR

13. **`skript.py`:** `SkriptFreigabe` exportiert (schon); `messung(... parameter=...)` unverändert; Docstrings und Fehlertexte. Kein neuer Aufruf nötig.
14. **`software/docs/skript.md` Abschnitt 13** (Satz „Anregung aus dem Skript gibt es nicht“ ersetzen), **`software/docs/pruefanleitung_skript_messen.md`** (neue Schritte, 6), `lastenheft.md` R-081/O16, `nachverfolgung.md`, `TODO.md`, Laborbuch, KI-Register (Orchestrator).
15. **ADR-051:** „Anregung im Messweg, Pflichtgrenze je Freigabe, Obergrenze 10 V“ (löst die Verweigerung aus ADR-044 für erklärte Anregung ab; ADR-044 Status ergänzen).

## 4. Fehlerarten und Meldungen (alle ohne Standardwert, alle fail-closed)

| Lage | Art | Meldung (Kern) |
|---|---|---|
| `generator.*` ohne Freigabe-Erklärung | `VERWEIGERT` (früh als Freischaltbedingung `FreigabeAbgelehnt`) | „Messung ‹Name› verlangt Anregung, die Freigabe erklärt sie nicht (anregung_erlaubt=False)“ |
| Amplitude plus \|Offset\| über Freigabe-Grenze oder über 10 V | `VERWEIGERT` | „Amplitude a V plus \|Offset\| o V überschreitet die Grenze g V“ |
| Pflichtwert fehlt (Amplitude oder Offset) | `VORPRUEFUNG` | „generator.offset_v fehlt: ausdrücklich angeben (auch 0.0)“ |
| unzulässiger `generator.*`-Schlüssel | `VORPRUEFUNG` | „im Skript-Messweg nicht setzbar“ |
| mehr als ein Generator, Anzahl nicht lesbar | `VERWEIGERT` | „Anzahl der Generatoren n: genau ein Generator erwartet“ |
| `GeneratorsOn` schon `True` | `VERWEIGERT` | „fremde Ausgabe wird nie angefasst“ |
| Rücklesen weicht ab (auch `Active`, Offset, Signalform) | `ABWEICHUNG` | „Rücklesen ‹Feld›: Soll …, Ist …“ |
| Generator nicht lesbar | `VERWEIGERT` | „nicht lesbar: Scan verweigert (fail-closed)“ |
| Abschalten nach Scan nicht bestätigt | `GERAET_UNKLAR` + Alarm | „Generator gibt möglicherweise noch aus, PSV am Gerät prüfen“ |

## 5. Tests (Simulator und COM-Fake, keine Hardware)

Neue Dateien unter `tests/ablauf/`, `tests/sitzung/`, `tests/skript/`, `tests/geraet_com/`, `tests/integration/`.
- **Positiv:** Messung mit Anregung läuft Ende zu Ende (Reihenfolge der Aufrufe: `Load` → `setze_parameter` → `oeffne_anregungsfenster` → `schreibe_generator` → `lies_generator` → `starte_scan` → Nachlauf), Messprotokoll enthält `messanregung` und Freigabefeld; Messung ohne Anregung unverändert (alte Tests grün); Trockenlauf schreibt keinen Generator (nur reine Prüfung).
- **Negativ:** Freigabe ohne Erklärung; Amplitude 10.5 V bei Grenze 10; Grenze 11 V (Konstruktorfehler); Pflichtwert fehlt (Offset, Amplitude); Amplitude plus Offset über Grenze (z. B. 8 V + 3 V bei 10 V); Generator weicht ab (Simulator liefert anderen Offset/Amplitude zurück); `.set` überschreibt (Simulator ersetzt beim `Load` die Generatorwerte; Test belegt, dass die Reihenfolge Load → Generator die Skriptwerte hält, und umgekehrt Gegenprobe: Load nach Schreiben würde abweichen); `GeneratorsOn` schon `True`; mehr als ein Generator; Generator nicht lesbar; `Active` bleibt nach dem Schreiben `False`.
- **Austrittspfade:** Abbruch, Zeitlimit, Gerätefehler, `ZeitlimitFehler` im Nachlauf, Abschalten wirkungslos (`GeneratorBleibtAn`): Alarm, `GERAET_UNKLAR`; interner Fehler mitten im Scan; Trennen und Gerätetausch mit offenem Fenster.
- **Sicherheitsinvarianten:** `NIE_KATALOG` unverändert (`SetLaserOn`, `SetSelectedMeasPoints` bleiben verweigert); fremde Messung wird nie gestoppt; Generator wird nie außerhalb des Fensters beschrieben; `GeneratorsOn=True` und `Start(Continuous)` werden im Messweg nie aufgerufen.
- **Property-Test (`hypothesis`):** Für beliebige endliche Amplitude und Offset wird nie ein Schreibaufruf mit Amplitude plus \|Offset\| über `min(Freigabe, 10)` abgesetzt.
- Standardprüfung: `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy --strict .`, `uv run pytest --cov --cov-fail-under=90` (aus `software/`).

## 6. Prüfanleitung für den Messrechner (neue Datei bzw. Ergänzung, vom Umsetzer erstellt; nie als bestanden melden)

Vorbedingungen und Vorsicht: Shaker **getrennt** oder Verstärker **aus** (Pegel am Verstärker auf Minimum); erster Lauf mit kleiner Amplitude (z. B. 0.1 V, Wert vom Nutzer gewählt), Freigabegrenze nur knapp darüber; Probeteil oder Dummy-Last statt Prüfling; Hand am Nothalt; PSV-Meldungen für Automation aktiv.
Stufen des Nutzers: (1) **Trockenlauf** (kein Gerätezugriff auf den Generator, prüft Eingaben); (2) **nur lesend** (Betriebsart ohne Schreiben: `lies_generator`, Offset-Lesbarkeit, `Count`); (3) **messend** zuerst mit getrenntem Shaker, dann mit Shaker.
Zu beobachten und zu notieren: ob `Active` per COM schreibbar ist; ob der Offset lesbar und stabil ist; ob `ScanEx` den Generator mit der geschriebenen Amplitude startet und am Scanende abschaltet; ob PSV Werte still begrenzt oder ändert; ob `ScanEx` blockiert; Verhalten bei Abbruch (Stop) und Zeitlimit; Spannung am Ausgang (Oszilloskop/Messgerät) gegen Soll, Verstärkerpegel; ob nach dem Lauf `GeneratorsOn=False` und `Active`-Rest wie erwartet. Ergebnis per `/laborbuch`.

## 7. Risiken

1. **Austrittspfade (hoch):** Das Fenster muss auf jedem Pfad schließen und den Generator als aus bestätigen; ein vergessener Pfad lässt den Generator an. Gegenmaßnahme: ein zentraler Nachlauf, Pfadliste oben, Austrittstests, Opus-Review.
2. **Am Gerät ungeprüft:** `Active` schreibbar, Offset lesbar, `ScanEx` startet und beendet den Generator, PSV begrenzt still, `ScanEx` blockiert. Bei Abweichung: Abbruch mit Meldung; Plan nicht als am Gerät bestätigt melden.
3. **Verstärker und Abschlussimpedanz sind per COM nicht lesbar:** Die Spannung am Prüfling kann von der eingestellten abweichen (Hinweis `HINWEISE`, bleibt).
4. **`Active=True` bleibt nach der Messung** (B8): Folgemessung ohne `.set` und ohne Anregung wird verweigert (fail-closed, aber überraschend).
5. **Signalform** schreiben legt ein neues Signalform-Objekt an (ProgID ungeprüft, O15 V6; die Signalformparameter wie Burst werden nicht gesetzt): ohne ProgID-Konfiguration schlägt die Messung mit Fehlertext fehl; ohne `generator.signalform` gilt die Form der `.set` (im Ist-Protokoll gelesen).
6. **Steuerung.py ist 3468 Zeilen:** Änderung an einer zentralen Stelle, Regressionsrisiko; Mitigation: Messungen ohne Anregung laufen unverändert über denselben Code, die bestehende Testsuite bleibt Pflicht.
7. **Gemeinsame Obergrenze 10 V** ändert das Konfigurationsverhalten (Wert > 10 V wird Fehler); heute hat kein Repo-Eintrag einen Wert.

## 8. Offene Fragen

**Blockierend:** keine.

**Nicht blockierend (Annahme bis zur Klärung):**
- F1: Pflichtangabe je Freigabe (Variante F) statt je Konfiguration (Variante K) — *Annahme: F* (2.1).
- F2: `Generator.Active=True` schreibt die Steuerung selbst (2.3). Alternative: nur prüfen, dass die `.set` `Active=True` liefert, und sonst abbrechen (weniger Schreibzugriff, aber die `.set` bestimmt dann einen Teil der Anregung). *Annahme: Steuerung schreibt.*
- F3: `Active` nach der Messung nicht zurücksetzen (3.E3 Nr. 11). *Annahme: nicht zurücksetzen.*
- F4: Signalform optional (nicht Pflicht), weil die ProgIDs am Gerät ungeprüft sind; Offset und Amplitude Pflicht. *Annahme: so.*
- F5: Grenze bleibt Amplitude plus \|Offset\| (strenger, ADR-037). *Annahme: so.*
- F6: Obergrenze 10 V gilt auch für die Probe-Konfiguration. *Annahme: ja.*
- F7: Reihenfolge Messung-Zeitlimit: Generator läuft nur während `ScanEx`; Wartezeit `generator.einschwingzeit_s` (`SteadyStateTime`) zählt in das Zeitlimit der Messung. *Annahme: ja.*

## 9. Aufwandsklasse und Hinweise für das Review

**Groß**, vier Etappen, jede einzeln lauffähig (E1 rein, E2 klein, E3 Kern, E4 Doku). Modell: Umsetzung stärkeres Modell für E3 (Sicherheitspfad, viele Austrittspfade), E1/E2/E4 normal. Review nach E3, bevorzugt anderes Modell, Schwerpunkte:
1. Jeder Austrittspfad ruft den Nachlauf; kein Pfad lässt Fenster oder Generator offen.
2. Nirgends Standardwert für die Grenze; Obergrenze 10 V an allen Stellen durchgesetzt (Freigabe, Konfig, `Anregung`, Zugriff, Simulator).
3. Reihenfolge `Load` → Parameter → Generator → Rücklesen → `ScanEx` ohne dazwischenliegendes `Load`.
4. Messweg ruft nie `GeneratorsOn=True`, `Start(Continuous)`, `SetLaserOn`, `SetSelectedMeasPoints`; fremde Ausgabe und fremde Messung bleiben unangetastet.
5. Messungen ohne Anregung: Verhalten bitgleich zu heute (ADR-044-Prüfung).
6. Freigabe-Bindung: Änderung von Amplitude oder Offset der ersten Messung entzieht die Freigabe; nachträglich geänderte Folgemessungen werden je Scan erneut geprüft.
7. Text „am Gerät bestätigt“ taucht nirgends auf (Dokumentation, Protokoll).

**Verifikationsstand dieses Plans:** Befunde B1 bis B8 aus dem Quelltext gelesen (nicht ausgeführt); die Aussage zur Lesbarkeit des Offsets (B4) folgt aus der Schnittstelle und dem Probe-Weg, nicht aus einem Gerätetest.
