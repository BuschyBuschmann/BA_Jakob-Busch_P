# AN-FLAKY: Flaky-Test `test_threads_rueckruf_beantwortet_fehler_selbst_ohne_entscheidung_noetig`

Stand 2026-12-04. Analyse, nichts im Repository geändert. Bezug: R-080, ADR-032, ADR-033.

## Befund (Kurzfassung)

Es ist ein **echter Wettlauf im Produktivcode**, kein bloß zeitabhängiger Test. Die Sleeps im Test
(`_langsam`: 0,15 s) machen ihn nur sichtbar.

## Ursache

1. `Steuerung._wechsle` (`ablauf/steuerung.py:915`) setzt den Zustand (`self._zustand = neu`) und
   meldet erst danach das Ereignis `durchgang_zustand` (`_melde`, schreibt vorher ins
   Ereignisprotokoll auf Platte, danach `Sitzung._neues_ereignis`). Zwischen "Zustand sichtbar"
   und "Ereignis in der Queue" liegt ein Fenster (Dateischreiben, Scheduling unter Last).
2. `Durchgang.warte` (`skript.py:~560`) liest `zustandsbild()` direkt, zählt Wechsel aber nur über
   die Queue (`_zustandswechsel`, `_ziehe_vor`, `skript.py:839`). Sieht `warte` im Fenster
   `WARTET_AUF_ENTSCHEIDUNG`, ist der Zähler noch um 1 zu klein (c-1).
3. Der Rückruf ruft `d.ueberspringe()` -> `_antworte` -> `_ziehe_vor` (findet das Ereignis noch
   nicht) -> senden -> `_gesendet_bei = c-1`; ebenso `_rueckruf_bei = c-1`.
4. Danach trifft das Ereignis ein, der Zähler wird c. Die Steuerung hat den Befehl wegen der
   0,15-s-Verzögerung noch nicht verarbeitet, der Zustand steht weiter auf WARTET.
   `_antwort_ausstehend()` ist jetzt falsch (c-1 != c) und `_rueckruf_bei != c`: **Rückruf läuft
   ein zweites Mal**, `ueberspringe` wird ein zweites Mal gesendet.

## Belege (Zahlen)

- Einzeltest, 4 Kerne, ohne Last: 0 Fehlschläge in 60 Läufen.
- Gleicher Test, 8 CPU-Busyloops parallel: **2 Fehlschläge in 100 Läufen**,
  beide `['M1', 'M1'] == ['M1']` (wie gemeldet).
- Deterministische Reproduktion (Scratchpad `test_det.py`: nur `Steuerung._melde` für das Ereignis
  `nach=wartet_auf_entscheidung` um t Sekunden verzögert, Zustand steht schon):
  t = 0,0 s: Rückruf `['M1']`, grün. t = 0,1 s: **Rückruf `['M1','M1']`**, und das Ereignislog
  enthält "Befehl 'ueberspringen' verworfen: Zustand laeuft". Damit ist der Mechanismus belegt,
  nicht nur vermutet.
- Ein Versuch, den Zähler im Fehlerfall mitzuprotokollieren, wurde wegen Laufzeit abgebrochen;
  für den Mechanismus nicht nötig.

## Auswirkung auf echte Skript-Messungen

- Betroffen sind **Thread-Betrieb** (`synchron=False`, Standard) und beide Pfade `_fehler` und
  `_pausenpunkt` (identischer Aufbau). Synchron-Modus: kein Fenster (`verarbeite` treibt alles
  selbst), nicht betroffen.
- Am Messrechner ist die Zeit zwischen Zustandswechsel und Ereignis klein (Takt `TAKT_S`, Dateischreiben
  einige ms); echte Steuerung verarbeitet Befehle ohne 0,15 s Verzögerung, der zweite Befehl trifft
  meist einen schon weitergelaufenen Durchgang. Das Risiko ist daher klein, aber nicht null.
- Mögliche Folgen: (a) `bei_fehler` bzw. `bei_pausenpunkt` zweimal aufgerufen (doppelte Dialoge,
  Zähler, Logs im Nutzerrückruf); (b) zweiter Befehl wird als `befehl_verworfen` gemeldet
  (harmlos, wie oben belegt); (c) **ungeprüft, nur aus dem Code abgeleitet**: Der zweite Befehl
  könnte einen unmittelbar folgenden nächsten Wartezustand (z. B. zweite fehlgeschlagene Messung)
  treffen und diese Entscheidung fälschlich mitbeantworten. Ebenso gilt die Abfolge für den
  Politikpfad (`skript.py:~640`, setzt `_gesendet_bei` ohne `_ziehe_vor`): `WIEDERHOLEN` könnte
  doppelt gesendet werden. Beides nicht durch einen Lauf belegt.
- Der Test ist also nicht falsch; er hat einen seltenen echten Fehler gefunden.

## Korrekturvorschlag (minimal)

Variante A (empfohlen, `skript.py` allein): Beantwortungsmerker nicht an den Ereigniszähler binden,
sondern an die **Identität des Wartezustands aus dem Bild**, z. B.
`schluessel = (bild.fehler_eintrag_id, <Versuch des Eintrags>)` bzw. `bild.pausenpunkt_id`.
`_rueckruf_bei` und `_gesendet_bei` speichern diesen Schlüssel statt des Zählers; Vergleich mit
dem Schlüssel des aktuellen Bildes. Das Bild wird atomar unter der Sitzungssperre gebaut, daher
kein Fenster. Offen: ob der Eintrag den Versuch (Wiederholung derselben Messung) im Bild
ausweist (`e.versuch` kommt in `_signatur` vor, `sitzung.py:~685`), sonst Schlüssel um die
Revision des Bildes beim Eintritt ergänzen.
Aufwand: klein bis mittel (ca. 20 Zeilen in `Durchgang`, plus zwei Tests: deterministischer
Verzögerungstest wie `test_det.py` für Fehler und Pausenpunkt; Politikpfad).

Variante B (an der Quelle): in `Steuerung._wechsle` Zustand und Ereignis atomar machen (Ereignis
vor Sichtbarwerden). Berührt den Kern (ADR-032/033-Bereich, Sperrenreihenfolge zwischen
Steuerung und Sitzung), Risiko höher. Nicht empfohlen.

Der Test selbst muss nicht geändert werden; der deterministische Verzögerungstest sollte
ergänzt werden, damit die Korrektur ohne Zufall nachweisbar bleibt.

## Annahmen und Grenzen

- Last-Reproduktion: 100 Läufe, kleine Stichprobe (2 Treffer); Rate unter Last etwa 2 %.
- Wirkung am echten Gerät aus Code und Simulator abgeleitet, kein Hardwaretest.
- Scratchpad-Skripte (`loop.sh`, `test_det.py`, `test_trace.py`) liegen unter
  `/tmp/claude-0/s/873903320685/scratchpad/`, nicht im Repository.
