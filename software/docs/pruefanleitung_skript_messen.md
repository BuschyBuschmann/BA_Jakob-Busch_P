# Prüfanleitung: echte Messung aus dem Skript ohne Person (R-081, Paket A5-2)

Stand: 2026-12-16. Grundlage: `software/docs/skript.md` Abschnitt 13,
`in_progress/planung/2026-12-16_A5_plan-skript-messung-ohne-person.md` (Abschnitt 8),
`analysen/2026-12-01_SK-3_sicherheitskonzept-skript-messen.md`; ADR-042 bis ADR-044 (Kandidaten).

**Kein Punkt gilt als bestanden, bevor Jakob ihn bestätigt hat.** Im Simulator ist alles
automatisiert getestet; am Gerät ist **nichts** davon bestätigt. Neu am Gerät: der Wechsel
TROCKENLAUF nach MESSEN unter der Betriebssperre aus dem Skript, das Lesen des Generatorstands vor dem
Scan, die Zweitprüfung im Geräte-Thread. Eine Abweichung ist ein **Befund**: Meldung wörtlich,
Uhrzeit, Ordner und Foto notieren, nichts vor Ort ändern. Das Ergebnis geht über `/laborbuch`
(Gerätetest C7); erst danach setzt sich der Stand „am Gerät bestätigt“.

## Sicherheitsrahmen

- **Nur mit Generator aus.** Shaker getrennt oder Verstärker aus (Grundregel 2 des Ablaufplans).
  Anregung aus dem Skript gibt es nicht (A5-3, nach den Laserregeln); Laser und Probe bleiben gesperrt.
  Ob die Laserregeln für den Scan selbst gelten, ist offen (Plan Q8): **vor Schritt 1** die
  Freigabe des Aufbaus für einen Scan durch die Verantwortlichen bzw. den Betreuer einholen, denn
  die Verweigerungsschritte (1 bis 3, 8, 9) scannen, falls die Verweigerung versagt.
- Installationsart klären (Voraussetzung, vorab notieren): Git-Arbeitsordner oder Paket/Wheel. Nur
  bei einem Git-Arbeitsordner Schritt 3 ausführen. Bei einem Wheel stammt `git_dirty` aus
  `_build_info.json`; Schritt 3 ließe sich dann nicht auslösen und würde einen echten Scan
  starten. Dann Schritt 3 überspringen und als „übersprungen (Wheel)“ vermerken.
- Die Schritte 5, 6 und 7 lösen (bei Versagen der Verweigerung auch 1 bis 3, 8 und 9) einen **echten Scan** aus (Generator aus). Schritt 7 stoppt ihn
  absichtlich über das Zeitlimit. Die Schritte 8 und 9 prüfen die Verweigerung; fiele sie aus,
  startete `ScanEx` einen aktiven Generator selbst, deshalb dort Shaker getrennt und Verstärker aus; bleibt der Gerätezustand unklar (`GeraetUnklar`), PSV am Gerät prüfen, die
  Betriebssperre bleibt verwaist (`python -m ldv_automation sperre`, erst nach Prüfung `--aufheben`).
- Nur ein Skript, ein Prozess, **kein PSV-Dialog offen**, PSV im Erfassungsmodus, genau eine
  Instanz, `SuppressMessagesForAutomation` aktiv, Oberfläche nicht mit der PSV verbunden.
- Der Trockenlauf **lädt die Test-`.set`** und ersetzt den geladenen Abgleich (siehe
  `pruefanleitung_abgleich.md`); Abgleichstatus vorher fotografieren, am Ende Ausgangsstand laden.
- Sauberer Git-Stand mit Version am Messrechner: ohne bekannten Git-Hash und `git_dirty = false` ist
  Messen aus dem Skript gesperrt (gewollt). Hash und Stand vorher mit der Installation notieren.

## Vorbereitung (PowerShell im PyCharm-Terminal)

```powershell
$PY  = "D:\Messdaten\DAL\BA Jakob Busch\PyCharmProject\.venv\Scripts\python.exe"
$ARB = "D:\Messdaten\DAL\BA Jakob Busch"
$T   = "$ARB\skript_messen"
$SK  = "$T\skript_messen_pruefung.py"
$SET = "$T\vorlagen\test_5000Hz.set"      # Generator in der .set AUS
mkdir "$T\daten","$T\vorlagen" -ErrorAction SilentlyContinue
```

Das Skript (unten) als `$SK` speichern; Aufruf immer
`& $PY $SK --schritt <name> --messdaten "$T\daten" --set $SET`. Der Schalter `--simulator` spielt die
Skriptlogik ohne PSV durch (kein Ersatz für den Gerätetest). `--zeitlimit-s` setzt das Zeitlimit
je Messung (Standard 300 s).

## Schritte (Soll-Zustände; nichts davon ist bestätigt)

| Nr. | Schritt | Soll |
|---|---|---|
| 1 | `--schritt ohne-freigabe` | `MessenGesperrt` (Text nennt `freigabe`); **kein Scan**, Betriebsart bleibt TROCKENLAUF, in PSV keine Änderung am Gerätezustand |
| 2 | `--schritt ohne-trockenlauf`, danach `--schritt ohne-zeitlimit` | `FreigabeAbgelehnt` mit dem Text zum Trockenlauf; `MessenGesperrt` mit Text zu `zeitlimit_s`; beide ohne Scan, ohne Wechsel nach MESSEN |
| 3 | Nur bei Git-Arbeitsordner (sonst überspringen, vermerken): Software verändern (eine leere Datei `dirty_test.txt` im Repository-Ordner anlegen), `--schritt messen`, Datei wieder löschen | `FreigabeAbgelehnt: ... git_dirty = true ...`, **kein Scan**; nach dem Löschen steht `git status` wieder sauber |
| 4 | `--schritt trockenlauf` | Trockenlauf ohne Abweichung, Betriebsart TROCKENLAUF, kein Scan; die Messdatei fehlt im Ordner (Trockenlauf misst nie) |
| 5 | `--schritt messen` (Generator aus) | Wechsel TROCKENLAUF nach MESSEN unter der Sperre (PSV trennt und verbindet neu), eine echte Messung, Betriebsart im Protokoll `messen`, `.svd` und `.protokoll.json` am erwarteten Pfad, Feld `skript_freigabe` im Protokoll (Bemerkung, Git-Hash, `git_dirty = false`, `trockenlauf_durchgang_id`, `wiederholungen_max_je_messung = 2`), `quelle = "skript"`; E-Mail nur, wenn die Benachrichtigung eingerichtet ist |
| 6 | `--schritt vorpruefung` | M1 fertig; M2 (Einstellungsdatei fehlt) endet als Fehler `vorpruefung` **ohne** zweiten Versuch (`versuch = 1`), Durchgang abgebrochen, `DurchgangFehlgeschlagen`; es gibt höchstens den Scan von M1 |
| 7 | `--schritt wiederholgrenze --zeitlimit-s 2` (Zeitlimit deutlich kürzer als der Scan) | Fehler `zeitlimit`, **zwei** Wiederholungen (`versuch` 1, 2, 3), danach Abbruch, nie ein vierter Versuch, `DurchgangFehlgeschlagen`; je Versuch wird der Scan gestoppt. **Zwei gleichwertige Soll-Varianten, keine gilt als bestanden:** (a) wie beschrieben, `ZEITLIMIT` dreimal; (b) blockiert `ScanEx` bis zum Scanende (unbestätigt, `geraet/schnittstelle.py:33`), endet der Schritt als Hänger: `GeraetUnklar` (`GERAET_UNKLAR`), keine Wiederholung, die Betriebssperre bleibt verwaist (siehe Sicherheitsrahmen: PSV prüfen, `sperre --aufheben` erst danach). Welche Variante eintrat, wörtlich notieren |
| 8 | Generator in der `.set` **aktiv** (Shaker getrennt, Verstärker aus, kleinste Amplitude), `--schritt messen --set <Datei>` | `VERWEIGERT` (Text „Generator nicht gelesen aus“), **kein Scan**, Durchgang abgebrochen; das Protokoll hat `aktiv=True` im Text |
| 9 | Aufbau/`.set` **ohne** Generator (`Count = 0`), `--schritt messen --set <Datei>` | Erwartet (fail-closed): `VERWEIGERT` mit `aktiv=None, Anzahl=0`, kein Scan. Was tatsächlich passiert, wörtlich notieren: Misst er, ist das ein Befund zur Annahme; wird verweigert, ist Messen am Aufbau ohne Generator aus dem Skript gesperrt (Entscheidung für spätere Pakete) |
| 10 | Wechsel unter der Sperre prüfen: während Schritt 5 in einem zweiten PowerShell-Fenster `python -m ldv_automation sperre` | Zustand „gehalten“ (Skript, Prozess-ID) vor, während und nach dem Wechsel; nach dem Ende frei; die Oberfläche lässt sich währenddessen nicht mit der PSV verbinden (`GeraetBelegt`) |

Unbeaufsichtigter Lauf (Nacht) erst, wenn die Schritte 1 bis 7 und 10 bestätigt sind.

Zu notieren je Schritt: Meldung wörtlich, Rückgabe (`$LASTEXITCODE`), Durchgangsordner, Foto der PSV,
Uhrzeit, Git-Hash der Software. Nach jedem Schritt mit Scan: PSV-Zustand „gestoppt“ prüfen.

## Prüfskript `skript_messen_pruefung.py`

```python
"""Prüfskript A5-2 (R-081): echte Messung aus dem Skript, ein Schritt je Aufruf.

Gibt zu jedem Schritt Zeilen ``SOLL:`` (was erwartet wird) und ``IST:`` (was geschah) aus.
Bewertet nichts selbst; die Person vergleicht und notiert im Protokoll.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    FreigabeAbgelehnt,
    MessenGesperrt,
    Politik,
    SkriptFehler,
    SkriptFreigabe,
    SkriptSitzung,
    oeffne,
)

SCHRITTE = (
    "ohne-freigabe",
    "ohne-trockenlauf",
    "ohne-zeitlimit",
    "trockenlauf",
    "messen",
    "vorpruefung",
    "wiederholgrenze",
)
FREIGABE = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Pruefanleitung A5-2, Aufbau geprueft")


def _bereit(s: SkriptSitzung, set_datei: Path, zeitlimit_s: float | None) -> None:
    """Eine Messung, Trockenlauf gelaufen, Messung wartet wieder."""
    s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)
    s.trockenlauf()
    s.zuruecksetzen()


def _bericht(bericht) -> None:  # type: ignore[no-untyped-def]
    print(f"IST: Ergebnis={bericht.ergebnis}, Ordner={bericht.ordner}")
    print(f"IST: Betriebsart im Zustandsbild={bericht.bild.betriebsart.value}")
    for p in bericht.lese_messprotokolle():
        fehler = p.get("fehler")
        print(
            f"IST: {p.get('name')} versuch={p.get('versuch')} status={p.get('status')} "
            f"fehler={fehler} skript_freigabe={'ja' if 'skript_freigabe' in p else 'nein'}"
        )


def schritt(name: str, s: SkriptSitzung, set_datei: Path, zeitlimit_s: float) -> None:
    if name == "ohne-freigabe":
        print("SOLL: MessenGesperrt, kein Scan, keine Betriebsart MESSEN")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            s.messen()
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "ohne-trockenlauf":
        print("SOLL: FreigabeAbgelehnt (Trockenlauf fehlt), kein Scan")
        s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)
        try:
            s.messen(freigabe=FREIGABE)
        except FreigabeAbgelehnt as fehler:
            print(f"IST: FreigabeAbgelehnt: {fehler}")
    elif name == "ohne-zeitlimit":
        print("SOLL: MessenGesperrt (zeitlimit_s fehlt), kein Scan")
        _bereit(s, set_datei, None)
        try:
            s.messen(freigabe=FREIGABE)
        except MessenGesperrt as fehler:
            print(f"IST: MessenGesperrt: {fehler}")
    elif name == "trockenlauf":
        print("SOLL: Trockenlauf ohne Abweichung, Betriebsart TROCKENLAUF, kein Scan")
        s.messung("M1", set_datei, zeitlimit_s=zeitlimit_s)
        _bericht(s.trockenlauf())
    elif name == "messen":
        print("SOLL: eine echte Messung, Betriebsart MESSEN, Datei und Protokoll am erwarteten")
        print("SOLL: Pfad, Protokollfeld skript_freigabe vorhanden (Generator aus)")
        _bereit(s, set_datei, zeitlimit_s)
        try:
            _bericht(s.messen(freigabe=FREIGABE))
        except (FreigabeAbgelehnt, DurchgangFehlgeschlagen, SkriptFehler) as fehler:
            print(f"IST: {type(fehler).__name__}: {fehler}")
            if isinstance(fehler, DurchgangFehlgeschlagen):
                _bericht(fehler.bericht)
    elif name in ("vorpruefung", "wiederholgrenze"):
        if name == "vorpruefung":
            print("SOLL: M1 fertig; M2 (Einstellungsdatei fehlt) endet als Fehler vorpruefung")
            print("SOLL: ohne Wiederholung (versuch=1), Durchgang abgebrochen")
            _bereit(s, set_datei, zeitlimit_s)
            s.messung("M2", set_datei.with_name("gibt_es_nicht.set"), zeitlimit_s=zeitlimit_s)
        else:
            print("SOLL: Zeitlimit kuerzer als der Scan: Fehler zeitlimit, 2 Wiederholungen")
            print("SOLL: (versuch=1,2,3), danach Abbruch, nie ein vierter Versuch")
            _bereit(s, set_datei, zeitlimit_s)
        politik = Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2)
        try:
            _bericht(s.messen(freigabe=FREIGABE, politik=politik))
        except DurchgangFehlgeschlagen as fehler:
            print(f"IST: DurchgangFehlgeschlagen: {fehler}")
            _bericht(fehler.bericht)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schritt", required=True, choices=SCHRITTE)
    p.add_argument("--messdaten", type=Path, required=True)
    p.add_argument("--set", dest="set_datei", type=Path, required=True)
    p.add_argument("--zeitlimit-s", type=float, default=300.0)
    p.add_argument("--simulator", action="store_true", help="Probelauf ohne PSV (nur Skriptlogik)")
    a = p.parse_args()
    kwargs: dict[str, object] = (
        {"simulator": True}
        if a.simulator
        else {"psv": True, "betriebsart": Betriebsart.TROCKENLAUF}
    )
    with oeffne(messdaten=a.messdaten, **kwargs) as s:  # type: ignore[arg-type]
        schritt(a.schritt, s, a.set_datei, a.zeitlimit_s)


if __name__ == "__main__":
    main()
```
