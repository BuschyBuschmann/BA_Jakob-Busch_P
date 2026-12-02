"""Zusammenbau des Geräts aus der Betriebsart (Kompositionswurzel, SK-2).

Die Abbildung der Sitzungs-Betriebsart auf Simulator bzw. COM-Adapter stand bis SK-1 in
``__main__``; Oberfläche (``python -m ldv_automation gui``) und Skriptschnittstelle
(:mod:`ldv_automation.skript`) benutzen sie gemeinsam, deshalb liegt sie hier (Verhalten
unverändert). Nur dieses Modul, ``__main__`` und ``konfig`` dürfen neben ``sitzung`` auch
``geraet.simulator`` und ``geraet.com`` importieren (Importtest). Die Abbildung ist die einzige
Zuordnung der Sitzungs-Betriebsart zur Betriebsart des Geräts (Entscheidung B9: kein
gemeinsamer Aufzählungstyp in ``geraet/schnittstelle.py``).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from pathlib import Path

from ldv_automation.geraet.com.adapter import ComBetriebsart
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Simulator
from ldv_automation.konfig import STANDARD, MessrechnerKonfig
from ldv_automation.sitzung import Betriebsart, GeraeteFabrik

SIMULATOR_BETRIEBSART: Mapping[Betriebsart, str] = {
    Betriebsart.SIMULATOR: "simulator",
    Betriebsart.NUR_LESEN: "nur_lesen",
    Betriebsart.TROCKENLAUF: "trockenlauf",
    Betriebsart.MESSEN: "messen",
}
"""Sitzungs-Betriebsart -> Betriebsart-Text des Simulators (``simulator.BETRIEBSARTEN``)."""

COM_BETRIEBSART: Mapping[Betriebsart, ComBetriebsart | None] = {
    Betriebsart.SIMULATOR: None,
    Betriebsart.NUR_LESEN: ComBetriebsart.NUR_LESEN,
    Betriebsart.TROCKENLAUF: ComBetriebsart.TROCKENLAUF,
    Betriebsart.MESSEN: ComBetriebsart.MESSEN,
}
"""Sitzungs-Betriebsart -> Betriebsart des COM-Adapters; ``None``: immer Simulator."""


def braucht_sperre(psv: bool, art: Betriebsart) -> bool:
    """Sagt, ob die Verbindung in ``art`` die echte PSV benutzt und die Betriebssperre braucht.

    Parameters
    ----------
    psv : bool
        ``True``: Betriebsarten über COM sprechen die echte PSV an (wie :func:`erzeuge_fabrik`).
    art : Betriebsart
        Betriebsart der Sitzung.

    Returns
    -------
    bool
        ``True`` nur bei ``psv`` und einer Betriebsart mit COM-Adapter (NUR_LESEN, TROCKENLAUF,
        MESSEN); der Simulator (auch die Betriebsart SIMULATOR bei ``psv``) braucht keine Sperre.
    """
    return psv and COM_BETRIEBSART[art] is not None


def erzeuge_fabrik(
    *,
    psv: bool,
    start_psv_erlaubt: bool,
    messdaten_wurzel: Callable[[], Path | None],
    konfig: MessrechnerKonfig = STANDARD,
    monotonic: Callable[[], float] = time.monotonic,
) -> GeraeteFabrik:
    """Gerätefabrik: Simulator oder COM-Adapter je Betriebsart.

    Parameters
    ----------
    psv : bool
        ``False``: jede Betriebsart läuft gegen den Simulator. ``True``: ``SIMULATOR`` gegen
        den Simulator, alle anderen über COM (``PsvComGeraet``, nur unter Windows).
    start_psv_erlaubt : bool
        ``--start-psv`` mit getipptem ``JA``.
    messdaten_wurzel : callable
        Liefert den aktuellen Messdaten-Ordner beim Erzeugen des Geräts (Pflicht für den
        COM-Adapter in TROCKENLAUF und MESSEN; Prüfung im Adapter).
    konfig : MessrechnerKonfig
        Lademaske und Rückfallschalter S4 für den COM-Adapter.
    monotonic : callable
        Zeitquelle des Simulators in s (Standard: ``time.monotonic``; die Skriptschnittstelle
        übergibt die Testuhr, wenn sie mit simulierter Zeit arbeitet).
    """

    def fabrik(art: Betriebsart) -> Messgeraet:
        com_art = COM_BETRIEBSART[art]
        if not psv or com_art is None:
            return Simulator(monotonic, betriebsart=SIMULATOR_BETRIEBSART[art])
        from ldv_automation.geraet.com.adapter import ComKonfiguration, PsvComGeraet
        from ldv_automation.geraet.com.pywin32_bindung import Pywin32Bindung

        wurzel = messdaten_wurzel()
        return PsvComGeraet(
            Pywin32Bindung(),
            ComKonfiguration(
                betriebsart=com_art,
                messdaten_wurzel=str(wurzel) if wurzel is not None else None,
                start_psv_erlaubt=start_psv_erlaubt,
                lademaske=konfig.lademaske,
                validator_rueckfall_direkt=konfig.validator_rueckfall_direkt,
            ),
        )

    return fabrik
