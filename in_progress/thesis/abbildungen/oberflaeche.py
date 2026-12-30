"""Bildschirmaufnahmen der Oberfläche gegen den Simulator (ohne Bildschirm, Qt „offscreen“).

Aufruf::

    software/.venv/bin/python in_progress/thesis/abbildungen/oberflaeche.py

Drei Aufnahmen: Warteschlange während eines simulierten Durchgangs am Pausenpunkt
(``ui_warteschlange.png``), Reiter „Einstellungen“ mit gelesenem Simulatorstand
(``ui_einstellungen.png``) und Reiter „Auswerten“ mit der Beispieldatei (``ui_auswerten.png``).
Kein Gerät, keine PSV: Die Sitzung läuft in der Betriebsart SIMULATOR.
Konfiguration, Messdaten und die gemerkten Einstellungen des Nutzers bleiben unberührt (alles in
einem temporären Ordner). Das Skript wechselt in diesen Ordner und gibt Einstellungs- und
Messdatei relativ dazu an; sichtbar sind deshalb nur kurze Pfade wie ``vorlagen/platte.set``.

Für den Reiter „Einstellungen“ ist der Simulator so eingestellt, dass jedes Feld einen Wert
liefert: jeder Kanal hat einen Bandpassfilter (ohne Filter gibt es weder Güte noch
Eckfrequenz), und der Eingangsbereich des Vibrometerkanals ist lesbar (``kanalfehler=False``;
im Standard bildet der Simulator den Fehler von PSV nach). Es sind Werte des Simulators.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

from gemeinsam import REPO, schreibe_manifest  # noqa: E402

GROESSE = (1366, 768)
FAKTOR = 2
FILTER = {"typ": "Bandpass", "guete": "Middle", "eckfrequenz_hz": 10.0, "eckfrequenz2_hz": 1000.0}
MESSDATEI = REPO / "Input" / "20261012_ref_Mitte.svd"


def warte(app: object, bedingung: Callable[[], bool], text: str, frist_s: float = 90.0) -> None:
    """Verarbeitet Ereignisse, bis die Bedingung gilt; sonst Abbruch mit Text."""
    ende = time.monotonic() + frist_s
    while not bedingung():
        app.processEvents()  # type: ignore[attr-defined]
        if time.monotonic() > ende:
            raise SystemExit(f"Zeitüberschreitung: {text}")
        time.sleep(0.02)
    for _ in range(20):  # Zeichnen und verzögertes Layout
        app.processEvents()  # type: ignore[attr-defined]
        time.sleep(0.02)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="ldv_bild_") as temp:
        ordner = Path(temp)
        os.environ.update(
            QT_QPA_PLATFORM="offscreen",
            QT_SCALE_FACTOR=str(FAKTOR),
            HOME=temp,
            XDG_CONFIG_HOME=temp,
            LOCALAPPDATA=temp,
        )
        zurueck = Path.cwd()
        os.chdir(ordner)
        try:
            return _aufnahmen(ordner)
        finally:
            os.chdir(zurueck)


def _aufnahmen(ordner: Path) -> int:
    import matplotlib

    matplotlib.rcdefaults()
    from PySide6.QtWidgets import QApplication

    from ldv_automation import zusammenbau
    from ldv_automation.__main__ import baue_parser, erzeuge_sitzung
    from ldv_automation.domaene.eintraege import Messung, Pausenpunkt
    from ldv_automation.geraet.simulator import Simulator, SimulatorKonfiguration
    from ldv_automation.gui.hauptfenster import Hauptfenster
    from ldv_automation.gui.stil import wende_an
    from ldv_automation.hintergrund import ProzessAusfuehrer
    from ldv_automation.sitzung import DurchgangZustand

    messdaten = ordner / "Messdaten"
    messdaten.mkdir()
    einstellungsdatei = Path("vorlagen") / "platte.set"
    einstellungsdatei.parent.mkdir()
    einstellungsdatei.write_bytes(b"Platzhalter fuer die Aufnahme, keine PSV-Datei\n")
    args = baue_parser().parse_args(
        ["gui", "--simulator", "--betriebsart", "simulator", "--messdaten", str(messdaten)]
    )
    simulatoren: list[Simulator] = []

    def simulator(monotonic: Callable[[], float], **angaben: object) -> Simulator:
        sim = Simulator(
            monotonic,
            konfiguration=SimulatorKonfiguration(kanalfehler=False),
            **angaben,  # type: ignore[arg-type]
        )
        simulatoren.append(sim)
        return sim

    zusammenbau.Simulator = simulator  # type: ignore[assignment,misc]
    app = QApplication(["ldv_automation"])
    wende_an(app)
    sitzung = erzeuge_sitzung(args)
    sitzung.starte_threads()
    ausfuehrer = ProzessAusfuehrer()
    fenster = Hauptfenster(sitzung, ausfuehrer=ausfuehrer)
    fenster.resize(*GROESSE)
    fenster.show()
    dateien: list[Path] = []

    def aufnahme(name: str) -> None:
        ziel = HIER / f"ui_{name}.png"
        if not fenster.grab().save(str(ziel)):
            raise SystemExit(f"Aufnahme {ziel.name} nicht geschrieben")
        dateien.append(ziel)

    try:
        warte(app, lambda: sitzung.zustandsbild().verbunden, "Verbindung zum Simulator")
        # 1 Warteschlange: zwei Messungen, Pausenpunkt, zwei Messungen; simulierter Durchgang bis zur Pause
        for i, eintrag in enumerate(
            (
                Messung(name="Platte_Mitte", einstellungsdatei=str(einstellungsdatei)),
                Messung(name="Platte_Mitte_fein", einstellungsdatei=str(einstellungsdatei)),
                Pausenpunkt(text="Anregung an Position 2 umsetzen"),
                Messung(name="Platte_Rand", einstellungsdatei=str(einstellungsdatei)),
                Messung(name="Platte_Rand_fein", einstellungsdatei=str(einstellungsdatei)),
            )
        ):
            sitzung.einfuegen(i, eintrag)
        sitzung.starte("Platte")
        warte(
            app,
            lambda: (
                sitzung.zustandsbild().durchgang is DurchgangZustand.WARTET_AUF_BESTAETIGUNG
            ),
            "Pausenpunkt",
        )
        time.sleep(0.3)
        warte(app, lambda: True, "")
        fenster.tabelle.selectRow(3)  # Editor zeigt die nächste Messung
        warte(app, lambda: True, "")
        aufnahme("warteschlange")
        sitzung.bestaetige()
        warte(
            app,
            lambda: sitzung.zustandsbild().durchgang is DurchgangZustand.BEENDET,
            "Ende des Durchgangs",
        )
        # 2 Einstellungen
        simulatoren[-1].setze_parameter(
            {f"kanal.{k}.filter_{feld}": wert for k in range(1, 5) for feld, wert in FILTER.items()}
        )
        fenster.reiter.setCurrentWidget(fenster.einstellungen_seite)
        warte(app, lambda: True, "")
        seite = fenster.einstellungen_seite
        seite.btn_lesen.click()
        warte(app, lambda: seite._lesen_nr is None, "Einstellungen lesen")  # noqa: SLF001
        liste = seite.liste
        liste.setCurrentRow(
            next(i for i in range(liste.count()) if liste.item(i).text().startswith("Frequenz"))
        )
        warte(app, lambda: True, "")
        aufnahme("einstellungen")
        # 3 Auswerten
        kopie = Path("Messdaten") / MESSDATEI.name  # kurzer Pfad in der Fußzeile
        shutil.copyfile(MESSDATEI, kopie)
        fenster.oeffne_auswertung(str(kopie))
        warte(
            app,
            lambda: (
                fenster.auswerten is not None
                and fenster.auswerten.geladen is not None
                and fenster.auswerten.pruefung is not None
            ),
            "Messdatei laden und prüfen",
        )
        aufnahme("auswerten")
    finally:
        if fenster.auswerten is not None:
            fenster.auswerten.beende()
        ausfuehrer.beende()
        sitzung.trenne()
        sitzung.beende_threads()
    schreibe_manifest(
        "oberflaeche",
        Path(__file__),
        dateien,
        {"fenster_px": list(GROESSE), "skalierung": FAKTOR, "betriebsart": "SIMULATOR", "simulator_filter": FILTER},
        quellen=[MESSDATEI],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
