"""Start der Oberfläche: ``QApplication``, Stil, Hauptfenster und Threads der Sitzung."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence

from PySide6.QtWidgets import QApplication

from ldv_automation.gui.hauptfenster import Hauptfenster
from ldv_automation.gui.stil import wende_an
from ldv_automation.hintergrund import ProzessAusfuehrer
from ldv_automation.sitzung import DurchgangZustand, Sitzung


def schliesse_sitzung(
    sitzung: Sitzung, ausgabe: Callable[[str], None] = print, timeout_s: float = 5.0
) -> None:
    """Beendet die Sitzung geordnet: trennen, Threads beenden, erst danach die Sperre freigeben.

    Die Betriebssperre (SK-2) darf erst frei werden, wenn die Verbindung zur PSV getrennt und der
    Geräte-Thread beendet ist; sonst könnte ein Skript sich verbinden, während die Oberfläche noch
    mit dem Gerät spricht. Bleibt die Sperre wegen unklaren Gerätezustands gehalten
    (``gib_sperre_frei()`` gibt ``False``), erscheint eine Warnung; sie gilt dann als verwaist.
    """
    ende = time.monotonic() + timeout_s
    try:
        bild = sitzung.zustandsbild()
        if bild.verbunden or bild.durchgang is DurchgangZustand.GERAET_UNKLAR:
            sitzung.trenne()
            while sitzung.zustandsbild().verbunden and time.monotonic() < ende:
                time.sleep(0.02)
    except ValueError as fehler:  # z. B. laufender Durchgang: dann die Sperre behalten
        ausgabe(f"Warnung: Trennen beim Beenden nicht möglich: {fehler}")
        sitzung.beende_threads()
        ausgabe("Warnung: Die Betriebssperre bleibt gesetzt (Verbindung nicht getrennt).")
        return
    threads_ok = sitzung.beende_threads()
    if not threads_ok:
        ausgabe("Warnung: Geräte- oder Wächter-Thread endete nicht rechtzeitig.")
    verbunden = sitzung.zustandsbild().verbunden
    if verbunden or not threads_ok:
        ausgabe("Warnung: Die Betriebssperre bleibt gesetzt (Gerät evtl. noch verbunden).")
        return
    if not sitzung.gib_sperre_frei():
        ausgabe(
            "Warnung: Gerätezustand unklar, die Betriebssperre bleibt gesetzt und gilt danach als "
            "verwaist. PSV am Gerät prüfen, dann 'python -m ldv_automation sperre --aufheben'."
        )


def starte_gui(sitzung: Sitzung, argv: Sequence[str] = ()) -> int:
    """Startet die Oberfläche und blockiert bis zum Schließen des Fensters.

    Die Sitzung startet Geräte- und Wächter-Thread; die Oberfläche selbst startet keinen
    Thread (Brief Abschnitt 4). Beim Ende werden beide Threads beendet.

    Returns
    -------
    int
        Rückgabewert der Qt-Ereignisschleife (0 bei normalem Ende).
    """
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(["ldv_automation", *argv])
    app.setApplicationName("LDV-Warteschlange")
    wende_an(app)
    sitzung.starte_threads()
    ausfuehrer = ProzessAusfuehrer()
    try:
        fenster = Hauptfenster(sitzung, ausfuehrer=ausfuehrer)
        fenster.show()
        return int(app.exec())
    finally:
        ausfuehrer.beende()
        schliesse_sitzung(sitzung)
