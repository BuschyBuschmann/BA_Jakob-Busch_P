"""Ein echter Scan ohne Anregung mit Zeitprotokoll (blockiert ``ScanEx``, wann kommt die Datei).

Gehört zu ``gesamttest_0.4.0.md`` (Schritte GT-401 bis GT-404). Das Skript misst **einmal** mit der
echten PSV, Generator aus. Dabei schreibt es fortlaufend eine CSV mit Uhrzeiten:

* jeder Geräteaufruf der Software (Pfad, Dauer, Fehler) aus dem Aufrufprotokoll des Adapters,
* wann die Software erstmals einen Scan-Zustand von PSV gelesen hat,
* wann die ``.svd`` erscheint und wie ihre Größe wächst.

Es liest das Aufrufprotokoll nur mit; Steuerung und Sicherheitsprüfungen sind dieselben wie bei
jeder Messung aus einem Skript (Freigabe, Generatorprüfung, Zeitlimit, Betriebssperre).

Aufruf (PowerShell)::

    & $PY "$S\\tools\\scan_ablauf_messen.py" --set $SET --messdaten "$T\\daten" --aus "$T\\ablauf.csv"

``--simulator`` spielt nur die Skriptlogik durch. Rückgabe: 0 Messung fertig, 1 sonst, 130 Strg+C.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    Durchgang,
    GeraetBelegt,
    SkriptFehler,
    SkriptFreigabe,
    SkriptSitzung,
    oeffne,
)

TAKT_S = 0.1
BESTAETIGUNG = "JA"


class Mitschrift:
    """Schreibt Zeitstempel und Ereignisse in die CSV und auf den Bildschirm."""

    def __init__(self, pfad: Path) -> None:
        self._datei = pfad.open("x", newline="", encoding="utf-8")
        self._csv = csv.writer(self._datei, delimiter=";")
        self._csv.writerow(["Uhrzeit", "t_s", "Ereignis", "Einzelheit", "Dauer_s"])
        self._start = time.monotonic()

    def notiere(self, ereignis: str, einzelheit: str = "", dauer_s: float | None = None) -> None:
        uhrzeit = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        t = f"{time.monotonic() - self._start:.2f}"
        dauer = "" if dauer_s is None else f"{dauer_s:.3f}"
        self._csv.writerow([uhrzeit, t, ereignis, einzelheit, dauer])
        self._datei.flush()
        if ereignis != "aufruf":
            zusatz = f" (Dauer {dauer} s)" if dauer else ""
            print(f"{uhrzeit}  {ereignis}: {einzelheit}{zusatz}")

    def schliesse(self) -> None:
        self._datei.close()


def beobachte(s: SkriptSitzung, durchgang: Durchgang, m: Mitschrift) -> None:
    """Liest bis zum Ende des Durchgangs Aufrufprotokoll und Dateigröße mit."""
    geraet = s.sitzung.steuerung.geraet_oder_none  # nur lesend: aufrufe() ist thread-sicher
    aufrufe = getattr(geraet, "aufrufe", None)
    mitlesen = callable(aufrufe) and hasattr(geraet, "aufrufe_anzahl")  # nicht im Simulator
    if not mitlesen:
        m.notiere("hinweis", "Gerät führt kein Aufrufprotokoll mit Dauern (Simulator)")
    gesehen = geraet.aufrufe_anzahl() if mitlesen else 0
    scan_ex = angelaufen = False
    groessen: dict[Path, int] = {}
    while True:
        beendet = durchgang.zustand.name in ("BEENDET", "GERAET_UNKLAR") or (
            durchgang.offener_fehler is not None
        )
        neu = aufrufe()[gesehen:] if mitlesen and geraet.aufrufe_anzahl() > gesehen else ()
        gesehen += len(neu)
        for a in neu:
            m.notiere("aufruf", f"{a.pfad} ({a.op}) {a.fehler or ''}".strip(), a.dauer_s)
            if a.pfad.endswith("ScanEx"):
                scan_ex = True
                m.notiere("ScanEx zurückgekehrt", a.fehler or "ohne Fehler", a.dauer_s)
        # Interner Merker des Adapters, nur gelesen: Er wird gelöscht, sobald die Software einen
        # Scan-Zustand gelesen hat oder das Scanende bestätigt ist.
        offen = getattr(getattr(geraet, "_kontext", None), "scan_anlauf_ziel", None)
        if scan_ex and not angelaufen and offen is None:
            angelaufen = True
            m.notiere("Scan nachgewiesen", "Scan-Zustand gelesen oder Scanende bestätigt")
        ordner = durchgang.bild.durchgangsordner
        for datei in sorted(Path(ordner).glob("*.svd")) if ordner else ():
            groesse = datei.stat().st_size
            if groessen.get(datei) != groesse:
                m.notiere(
                    "Datei neu" if datei not in groessen else "Datei gewachsen",
                    f"{datei.name}: {groesse} Byte",
                )
                groessen[datei] = groesse
        if beendet:
            m.notiere("Durchgang", durchgang.zustand.name)
            return
        time.sleep(TAKT_S)


def main(argv: list[str] | None = None) -> int:
    """Einstieg; siehe Modul-Docstring."""
    parser = argparse.ArgumentParser(description="Ein Scan ohne Anregung mit Zeitprotokoll")
    parser.add_argument("--set", dest="set_datei", type=Path, required=True)
    parser.add_argument("--messdaten", type=Path, required=True)
    parser.add_argument("--aus", type=Path, required=True, help="Ziel-CSV (darf nicht existieren)")
    parser.add_argument("--konfig", type=Path, help="Konfigurationsdatei des Messrechners")
    parser.add_argument("--zeitlimit-s", type=float, default=600.0)
    parser.add_argument("--simulator", action="store_true", help="nur Skriptlogik, ohne PSV")
    a = parser.parse_args(argv)
    if not a.set_datei.is_file() or a.aus.exists():
        print(f"Abbruch: {a.set_datei} fehlt oder {a.aus} existiert bereits.", file=sys.stderr)
        return 1
    if not a.simulator:
        print("ECHTER SCAN. Generator aus, Shaker getrennt, Laserregeln beachtet, kein PSV-Dialog?")
        if input(f"Zum Fortfahren {BESTAETIGUNG} eintippen: ").strip() != BESTAETIGUNG:
            print("Abbruch: nicht bestätigt, nichts verbunden.", file=sys.stderr)
            return 1
    a.messdaten.mkdir(parents=True, exist_ok=True)
    gebiet = (
        {"simulator": True} if a.simulator else {"psv": True, "betriebsart": Betriebsart.MESSEN}
    )
    m = Mitschrift(a.aus)
    try:
        with oeffne(messdaten=a.messdaten.resolve(), konfig=a.konfig, **gebiet) as s:
            s.messung("Scanablauf", a.set_datei.resolve(), zeitlimit_s=a.zeitlimit_s)
            freigabe = SkriptFreigabe(aufbau_geprueft=True, bemerkung="Gesamttest 0.4.0, GT-401")
            durchgang = s.starte_messung("scanablauf", freigabe=freigabe)
            m.notiere("Durchgang gestartet")
            beobachte(s, durchgang, m)
            bericht = durchgang.warte(streng=False)
    except KeyboardInterrupt:
        print("Strg+C: Durchgang abgebrochen; PSV am Gerät prüfen.", file=sys.stderr)
        return 130
    except (GeraetBelegt, SkriptFehler, ValueError) as fehler:
        print(f"{type(fehler).__name__}: {fehler}", file=sys.stderr)
        return 1
    finally:
        m.schliesse()
    for p in bericht.lese_messprotokolle():
        print(
            f"Protokoll: Status {p['status']}, Dauer {p['dauer_s']} s, Punkte "
            f"{p['messpunkte_anzahl']}, Fehler {p['fehler']}"
        )
    print(f"Ordner: {bericht.ordner}\nZeitprotokoll: {a.aus}")
    return 0 if bericht.vollstaendig else 1


if __name__ == "__main__":
    sys.exit(main())
