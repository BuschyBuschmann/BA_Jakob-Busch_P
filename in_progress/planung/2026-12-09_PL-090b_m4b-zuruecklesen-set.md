# PL-090b: Paket M4b – Zurücklesen, .set laden/speichern und Dialogstatus für die Einstellungsseite (M6)

Stand 2026-12-09, Planungspaket (kein Code geändert). Grundlage: PL-090, ADR-034/036, O15, `KONVENTIONEN.md`, Ist-Code unter `software/src/ldv_automation/`. Ziel: Die Sitzung erfüllt das Protokoll `EinstellungenLeser` (`gui/fassade.py:125`) strukturell, ohne die Oberfläche anzufassen.

## 1 Ist-Stand: was existiert, was fehlt

| Methode des Protokolls | Vorhanden | Fehlt |
|---|---|---|
| `lies_geraete_einstellungen() -> int` | Bausteine in `ablauf/einstellungen.py`: `_stufen`, `lesbare_schluessel`, `_lies_gesamt` (liest alle lesbaren Katalogschlüssel, Fehler je Feld, kein Abbruch); `Messgeraet.lies_parameter`/`lies_geraetestufen` (Adapter, Simulator); Muster Befehl→Geräte-Thread→Ergebnis in `Steuerung.setze_einstellungen` (`steuerung.py:703`, `_einstellungen`:1065) | Eigener Befehl `_Lesen`, Ergebnistyp (Anfrage, ok, meldung, werte, nicht_lesbar, stufen), `Steuerung`/`Sitzung`-Methode, Ablage im `AblaufStand` |
| `einstellungs_lesung()` | – | Typ `EinstellungsLesung` (erfüllt `LesungBild`, `gui/einstellungen_modell.py:95`), Ablage und Ereignis wie `einstellungen_ergebnis` |
| `lade_set_datei(pfad) -> int` | `Messgeraet.lade_einstellungen` (Adapter: GESTOPPT-Pflicht, `Settings.Load(pfad, lademaske)`, S2: nur `.set`, existiert, Maske aus `LADEGRUPPEN`); Simulator inkl. Fehlerinjektion (`LadeFehler`, `TeilLaden`); im Messablauf genutzt (`steuerung.py:1576`) | Befehl `_LadeSet` (Vorbedingungen wie `_einstellungen`, GESTOPPT-Prüfung im Ablauf, Laden, dann Gesamtlesen), Sitzungsmethode |
| `speichere_set_datei(pfad, *, ueberschreiben=False)` | `Messgeraet.speichere_einstellungen` (Adapter `adapter.py:1001`, S9: unter Messdaten-Wurzel, existiert nicht, `.set`, Betriebsart schreibend); Simulator legt Platzhalter an; Nutzung im Ablauf nur bei `einstellungen_sichern` (`steuerung.py:1611`, Standard `False`) | Synchroner Weg Sitzung→Geräte-Thread mit Ergebnis (Protokoll verlangt `None`/`ValueError`), Behandlung von `ueberschreiben` |
| `psv_einstellungsdialog_offen() -> bool \| None` | Simulator kennt `dialog_offen` und wirft `GeraetNichtBereitFehler("Einstellungen gesperrt …")` (`simulator.py:1184`); belegter PSV-Fehlertext am Gerät: „Die Einstellungen der Datenerfassung sind gesperrt und können nicht verändert werden.“ (Protokolle 2026-11-23, T6_Linien) | Kein belegter COM-Weg zum Abfragen des Dialogs; Adapter übersetzt den Text nicht; Zustand wird nirgends gehalten |

Adapter, Whitelist und Richtlinie: alle Leserechte der lesbaren Katalogschlüssel und die Schreibrechte S2/S9/S11–S17 sind aus M2 vorhanden. **Für Lesen, .set laden und .set speichern ist keine neue Whitelist- oder Richtlinienfreigabe nötig** (Beleg in Schritt 1 per Test, nicht vorausgesetzt). Neu im Gerätebereich ist nur ein Fehlertyp für „Einstellungen gesperrt“ (siehe 2.4).

## 2 Entwurf

### 2.1 Lesen (`lies_geraete_einstellungen`)
- Neue Funktion `lies_einstellungen(geraet, *, aufruf, jetzt, anfrage, katalog)` in `ablauf/einstellungen.py` neben `wende_einstellungen_an`, nutzt `_stufen`, `lesbare_schluessel`, `_lies_gesamt` unverändert. Ergebnis `EinstellungsLesung` (frozen dataclass; `anfrage`, `ok`, `meldung`, `werte`, `nicht_lesbar`, `stufen`, `zeit`, `als_dict()` für das Ereignis `einstellungslesung`).
- `ok` heißt: Gerätestufen und Gesamtstand gelesen. Einzelne nicht lesbare Felder (z. B. `InputRange` am Vibrometerkanal) stehen in `nicht_lesbar` mit Grund, `ok` bleibt `True`, wenn der Rest gelesen wurde. Scheitert das Lesen der Stufen oder des gesamten Standes (Gerätefehler), ist `ok = False` mit Meldung. Hänger: `ZeitlimitFehler` wird nicht gefangen (Gerät gilt als verloren, wie bei `_einstellungen`).
- Generatorfelder: `lesbare_schluessel` schließt sie aus (nur im Anregungsfenster lesbar). Sie erscheinen in `nicht_lesbar` bzw. fehlen in `werte`; die Seite zeigt sie als „–“ mit dem Grund `GRUND_GENERATOR` (zu prüfen in Schritt 4 gegen `einstellungen_modell.py`).
- Befehl läuft im Geräte-Thread (ADR-008). Vorbedingungen wie `_einstellungen`: Zustand `BEREIT`/`BEENDET`, kein `_aktiv`, Gerät nicht verloren, verbunden. Sonst Lesung mit `ok = False`, Meldung, kein COM-Zugriff. **Eigene Messung:** kein Lesen (Seite ist dann ohnehin gesperrt; der Messstand steht im Protokoll `einstellungen_ist`). **Fremde Messung/Gerät nicht GESTOPPT:** Lesen bleibt erlaubt (rein lesend, wie `wende_einstellungen_an` den Gesamtstand vorher liest); der Gerätezustand wird nicht verlangt, aber in der Lesung vermerkt. Annahme, siehe 6.
- `Sitzung.lies_geraete_einstellungen()`: `_pruefe_ruhe`, Verbindungsprüfung, wirft `ValueError` wie `setze_geraete_einstellungen` (das Protokoll der Seite fängt `ValueError`, `einstellungen_reiter.py:385`).

### 2.2 .set laden (`lade_set_datei`)
- Befehl `_LadeSet(anfrage, pfad)`: Vorbedingungen wie 2.1 **plus** `zustand() == GESTOPPT` unmittelbar davor (Adapter prüft ebenfalls, `adapter.py:697`; fail-closed, kein Laden bei fremder Messung). Dann `geraet.lade_einstellungen(str(pfad))` über `self._aufruf` (Hänger-Wächter), danach Gesamtlesen wie 2.1; dasselbe Ergebnis `EinstellungsLesung` unter derselben Anfragenummer.
- Pfadprüfung in `Sitzung.lade_set_datei` vor dem Befehl: Endung `.set`, Datei existiert (`ValueError`), damit die Richtlinie nicht erst im Geräte-Thread verweigert. Die Richtlinie (S2) bleibt die maßgebliche Sperre.
- Fehler beim Laden (`GeraeteFehler`): Ergebnis `ok = False` mit Fehlertext; danach wird trotzdem gelesen (Teilzustand möglich, im Simulator über `TeilLaden` nachgestellt), Meldung nennt „Teilzustand möglich“. `VerweigertFehler` (Betriebsart `NUR_LESEN`): `ok = False`, nichts gelesen als Ergebnis des Ladens, Meldung mit Grund.
- **Wirkung auf PSV (wichtig für die Meldung an die Seite):** die Lademaske umfasst Acquisition, Alignment, APS, 2D, 3D, also werden Messpunkte und 3D-Abgleich im PSV ersetzt (Befund Ablaufplan 2026-12-03, Abgleich wird durch den der .set ersetzt). Die Seite fragt schon vor dem Laden (`_verwerfen_bestaetigt`); die Warnung über Messpunkte/Abgleich ist Sache des M6-Textes, wird hier aber in der `meldung` der Lesung als Hinweis mitgegeben (Konstante, ein Satz).
- Modus nach dem Laden ≠ FFT: Lesung bleibt `ok = True`, `meldung` enthält den Hinweis (die Seite zeigt `allgemein.modus` als Anzeigefeld). Der Messablauf prüft den Modus weiterhin selbst (`steuerung.py:1599`).
- Nach dem Laden kennt `Sitzung` die geladene Datei nicht als „Einstellungsdatei der Messung“; Messungen mit eigener `einstellungsdatei` laden ihre Datei wie bisher, Messungen ohne Datei (M5) lesen den PSV-Stand beim Start neu (`_lese_abgleich`). Es ist keine Pflege von `einstellungs_kenntnis` nötig (in Schritt 3 gegen `_merke_einstellungsstand` gegenprüfen).

### 2.3 .set speichern (`speichere_set_datei`)
- Die Seite erwartet eine synchrone Methode, die bei Fehler `ValueError` wirft. Umsetzung: `Sitzung` sendet einen Befehl `_SpeichereSet` mit einem `concurrent.futures.Future` an die Steuerung, wartet mit Frist darauf und gibt Ausnahmen als `ValueError` weiter. Befehlsvorbedingungen: Ruhe (kein Durchgang), verbunden, Gerät nicht verloren, `GESTOPPT` (konservativ, weil `Settings.Save` am Gerät noch nie gelaufen ist, siehe 3.1), dann `geraet.speichere_einstellungen(str(pfad))` über `_aufruf`.
- **Wartefrist:** Konstante in `sitzung.py` (Vorschlag: Wert des vorhandenen Geräte-Zeitlimits der Steuerung wiederverwenden; kein erfundener Neuwert). Bei Überschreitung `ValueError("Speichern: keine Antwort des Geräts …")`; der Befehl kann noch laufen (wie `SkriptTimeout`), Datei danach prüfen, nicht blind wiederholen. **Folge:** Während des Speicherns blockiert die Oberfläche kurz (GUI-Thread wartet). Die Dauer von `Settings.Save` ist unbelegt (3.1). Alternative B (asynchron, `-> int`, Ergebnis über eine kleine Rückmeldung) ändert das Protokoll und den Aufrufer in `einstellungen_reiter.py:483`; nur wählen, wenn M0 zeigt, dass Save länger als etwa eine Sekunde dauert.
- `ueberschreiben`: `True` wird mit `ValueError("Überschreiben nicht unterstützt (Nachweisdateien werden nie überschrieben)")` abgelehnt (Adapter und S9 verweigern ohnehin bei vorhandener Datei; das Protokoll ist eine Erweiterungsstelle). `False`: existierende Datei → `ValueError`.
- **Pfadgrenze:** S9 erlaubt nur Pfade unter der Messdaten-Wurzel (`messdaten_wurzel`, `richtlinie.py:160`). Ein Pfad außerhalb endet als `ValueError` mit Klartext („Pfad liegt nicht unter dem Messdaten-Wurzelordner“). `Sitzung` prüft das vorab mit der Konfiguration der Sitzung (Wurzel setzbar über `setze_messdaten_wurzel`); der Dateidialog der Seite sollte im Wurzelordner starten (kleine M6-Anpassung, nicht Teil von M4b; Hinweis in der Rückmeldung).
- In der Betriebsart `NUR_LESEN` verweigert der Adapter (`_verlange_schreiben`) → `ValueError` mit Grund.

### 2.4 Dialogstatus (`psv_einstellungsdialog_offen`)
- **Belegt ist nur das Symptom:** Bei offenem Einstellungsdialog scheitern schreibende Zugriffe mit dem oben genannten Text (2026-11-23). **Unbelegt, am Messrechner prüfen (M0-Prüfpunkt, kein COM-Name erfunden):** ob Lesen bei offenem Dialog funktioniert; ob es eine abfragbare COM-Eigenschaft für „Dialog offen“ gibt (O15 nennt keine; in der Whitelist ist keine freigegeben); ob die Fehlermeldung bei englischer PSV-Oberfläche anders lautet; welcher HRESULT dazugehört.
- Entwurf ohne COM-Annahme: neuer Fehlertyp `EinstellungenGesperrtFehler(GeraetNichtBereitFehler)` in `geraet/schnittstelle.py` (abwärtskompatibel, bestehende `except` greifen weiter). Der Adapter (`_uebersetze`, `adapter.py:319`) wirft ihn, wenn der COM-Fehlertext die belegte Wendung „Einstellungen der Datenerfassung sind gesperrt“ enthält (als benannte Konstante mit Quellenkommentar, Sprache der PSV-Oberfläche ist deutsch am Messrechner). Der Simulator wirft denselben Typ (statt des heutigen `GeraetNichtBereitFehler` mit Simulator-Text) bei `dialog_offen`; die Fremdmessungs-Sperre bleibt `GeraetNichtBereitFehler`.
- `Steuerung` hält `psv_dialog_offen: bool | None` (`None` = unbekannt/nicht verbunden, `True` = letzter Schreib-/Ladeversuch mit diesem Fehler gescheitert, `False` = letzter Schreib-/Lade-/Lesezugriff gelang). Aktualisiert in `_einstellungen`, `_lesen`, `_lade_set`, zurückgesetzt bei Trennen/Gerätewechsel. `Sitzung.psv_einstellungsdialog_offen()` liefert diesen Wert. Grenze, offen in der Rückmeldung: Er ist **nicht live**; er zeigt den Stand des letzten Zugriffs. Die Seite greift ihn bei jedem Aktualisieren ab (`einstellungen_reiter.py:558`); „Aus PSV zurücklesen“ ist der Weg, ihn zu erneuern (nur wirksam, wenn Lesen bei offenem Dialog nicht ebenfalls scheitert, siehe M0).
- Ein reiner Leseversuch kann einen offenen Dialog nur erkennen, wenn Lesen dann scheitert; sonst bleibt der Wert `False`/`None` bis zum ersten Schreibversuch. Die Seite zeigt dann nach dem Schreibversuch „abgelehnt, Dialog offen“ über das bestehende Schreibergebnis (Status `abgelehnt`).

## 3 Offene, unbelegte Punkte (am Messrechner prüfen, in M0 aufnehmen)

3.1 **`Settings.Save` per COM:** S9 und Adapter sind implementiert und gegen den Simulator getestet; im Prototyp wurde die Abweichung „Save unter der Messdaten-Wurzel“ akzeptiert (Laborbuch 2026-10-26). Ein Lauf am Gerät ist **nicht dokumentiert** (Prüfpunkt P2-3, O15 Abschnitt 4). Das Ausgangs-.set vom 2026-11-23 wurde von Hand in PSV gesichert. Zu prüfen: läuft `Save` bei GESTOPPT, mit/ohne offenem Dialog, Dauer, Dateiinhalt (enthält die Datei Messpunkte und Abgleich?), Verhalten bei `SuppressMessagesForAutomation`.
3.2 **Lesen bei offenem Einstellungsdialog:** unbekannt.
3.3 **`Settings.Load` mit der Lademaske:** Verhalten bei fremder .set und Teilmasken (P2-3); Wirkung auf Messpunkte/Abgleich ist durch den Ablaufplan 2026-12-03 belegt, das Verhalten bei unvollständiger .set nicht.
3.4 **Modus nach Laden einer .set mit anderem Messmodus:** Simulator bildet `TeilLaden` nach; Gerät ungeprüft.
Folgen für den Plan: Bis zur Bestätigung gelten Save und Dialogerkennung als „Simulator-verifiziert, am Gerät nicht bestätigt“ (Lastenheftstand `umgesetzt (Simulator)`, nie `am Gerät bestätigt` vor M7).

## 4 Pakete und Schritte (nach Risiko sortiert)

Ein Umsetzungspaket **M4b** (ein Schreiber, getrennte Bereiche von M6; M6 arbeitet nur an `gui/`, M4b ändert `gui/` nicht). Schritte einzeln lauffähig und testbar:

| # | Schritt | Dateien | Verifikation |
|---|---|---|---|
| 1 | Fehlertyp `EinstellungenGesperrtFehler`; Adapter-Übersetzung; Simulator wirft ihn; Vertragstest für Simulator und COM-Fake mit dem belegten Fehlertext, Test „keine neuen Whitelist-Einträge nötig“ (Lesen aller `lesbar`-Katalogschlüssel und S2/S9 laufen durch Richtlinie ohne Verweigerung) | `geraet/schnittstelle.py`, `geraet/com/adapter.py`, `geraet/simulator.py`, `tests/geraet*`, `tests/geraet_com` | Simulator-Vertragstest; COM-Fake mit Fehlertext aus Protokoll 2026-11-23; bestehende Simulator- und Richtlinientests unverändert grün |
| 2 | `EinstellungsLesung`, `lies_einstellungen`; Tests: Normalfall, nicht lesbare Felder (Kanalfehler im Simulator), Stufen nicht lesbar, Hänger, leere Katalogkanäle (0 Kanäle) | `ablauf/einstellungen.py`, `tests/ablauf` | Gleichheit Werte gegen Simulatorzustand (exakt bei Int/Bool/Enum, `isclose(rel_tol=1e-9)` bei Float wie `gleich()`); Invariante: `werte` ∪ `nicht_lesbar` deckt `lesbare_schluessel` ab |
| 3 | `Steuerung`: Befehle `_Lesen`, `_LadeSet`, `_SpeichereSet`, Ablage `einstellungen_lesung`, `psv_dialog_offen`, Ereignis `einstellungslesung`; Vorbedingungstabelle als Test (Zustände BEREIT/BEENDET/LAEUFT/PAUSIERT/GERAET_UNKLAR, nicht verbunden, Fremdmessung, Dialog offen, NUR_LESEN) | `ablauf/steuerung.py`, `tests/ablauf` | Simulator Ende-zu-Ende; nichts wird bei abgelehntem Befehl am Gerät aufgerufen (Aufrufprotokoll des Simulators) |
| 4 | `Sitzung`: `lies_geraete_einstellungen`, `lade_set_datei`, `speichere_set_datei`, `einstellungs_lesung`, `psv_einstellungsdialog_offen`; `ValueError`-Verträge; Pfadprüfungen | `sitzung.py`, `tests/sitzung` | `isinstance(sitzung, EinstellungenLeser)` (runtime_checkable); Vertragstest gegen die Attrappe der GUI-Tests (`tests/gui/gui_einstellungen_hilfen.py`), ohne Qt; Test, dass `LesungBild`-Felder und Typen der echten `EinstellungsLesung` zur Seite passen (Werte-Schlüssel `kanal.<i>.<feld>` → `einstellungen_modell`) |
| 5 | Skript/Doku nur falls beauftragt: **nicht Teil von M4b** (Skript hat `setze_einstellungen`; Lesen/.set-Befehle im Skript wären neuer Umfang, Rückfrage 6) | – | – |
| 6 | Laufende Standardprüfung (ruff, format, mypy strict, pytest mit Coverage); Prüfanleitung für Messrechner (Ablauf G): Punkte 3.1–3.4, ergänzt in M0/M7, nicht selbst als bestanden melden | `in_progress/versuche/…` (Anleitung) | Nutzer am Gerät |

Zusätzliche Tests: Property-Test (`hypothesis`) nicht nötig; Randfälle: Pfad leer, kein `.set`, Datei fehlt, Datei existiert beim Speichern, `ueberschreiben=True`, Wurzel nicht gesetzt, Lesen ohne Verbindung, zwei Anfragen kurz hintereinander (Nummern monoton, `anfrage ≥ nummer` wie in `skript.py:1020`).

## 5 Zuschnitt, Aufwand, Modell, Review

- **Aufwand:** ca. 2,5 Personentage (Schritt 1: 0,5; 2: 0,5; 3: 1; 4: 0,5). Schätzung, unverifiziert; wächst auf ca. 3,5 T, wenn M0 zeigt, dass Save länger dauert (Variante B mit Protokoll-/GUI-Änderung).
- **Modell:** `sonnet` genügt (vorhandenes Muster `setze_einstellungen`, keine Whitelist-Erweiterung, keine neue Numerik). Eskalation auf `opus` nur bei Threading-Problemen im synchronen `speichere_set_datei` oder wenn M0 die Richtlinie ändern lässt.
- **Parallelität:** M4b und M6 können parallel laufen, wenn M6 die Attrappe aus `gui_einstellungen_hilfen.py` nutzt; Integrationspaket nach beiden (Fassade, `isinstance`, Dialogtext, Dateidialog-Startordner). Schreibbereiche getrennt (`ablauf/`, `sitzung.py`, `geraet/` gegen `gui/`).
- **Review:** `reviewer`, Schwerpunkt Schritt 3 (Vorbedingungen und „nichts am Gerät bei Ablehnung“, fail-closed GESTOPPT beim Laden) und Schritt 1 (Textübersetzung des COM-Fehlers). Keine Fachabnahme nötig (keine Auswertung).
- **Dokumentation nach Abschluss:** Laborbuch, Matrix R-090/R-091 (Zeile `umgesetzt (Simulator)`), KI-Nutzungsregister; ADR nur falls Variante B oder ein neues Dialogprinzip gewählt wird (kein ADR für den Fehlertyp).

## 6 Annahmen und Rückfragen

Annahmen (für M4b): (a) Lesen bei eigener Messung wird abgelehnt, bei fremder Messung erlaubt. (b) `lade_set_datei` braucht GESTOPPT (fail-closed). (c) `ueberschreiben=True` wird abgelehnt. (d) Dialogstatus ist der Stand des letzten Zugriffs, nicht live. (e) Synchroner Weg für `speichere_set_datei` mit begrenzter Wartefrist. (f) `speichere_set_datei` begrenzt auf die Messdaten-Wurzel (S9 unverändert).

Rückfragen (nicht blockierend, Annahme bis zur Klärung wie oben):
1. Soll `speichere_set_datei` Pfade außerhalb der Messdaten-Wurzel ablehnen (S9, Annahme) oder darf S9 für diesen Zweck ein weiteres Ziel bekommen? Letzteres ist eine Sicherheitsentscheidung des Nutzers, kein Plan-Detail.
2. Variante A (synchron, GUI wartet kurz) oder B (asynchron, Protokolländerung)? Entscheidung kann bis nach M0 warten; Annahme A.
3. Darf `lade_set_datei` bei Modus ≠ FFT als Erfolg mit Hinweis gelten (Annahme) oder als Fehlschlag?
4. Dialogstatus nur als Stand des letzten Zugriffs akzeptabel, bis am Messrechner eine Live-Abfrage gefunden ist (Annahme: ja)?
5. M0 vor M4b? Empfehlung: nein, M4b kann gegen den Simulator vorab laufen; Punkte 3.1–3.4 ins nächste Messrechnerprotokoll aufnehmen.
6. Brauchen Skripte `lies_einstellungen`/`lade_set` (nicht Teil von M4b)? Annahme: nein.

Vorschlag für KONVENTIONEN.md: keiner neu (bestehender Vorschlag „kein Schreibrecht ohne Leserecht“ aus PL-090 bleibt offen).
