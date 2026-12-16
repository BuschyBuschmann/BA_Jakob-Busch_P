"""A5-1 (R-081): Hülle: Wiederholen umgeht IMMER_ANHALTEN nicht; MESSEN braucht Freigabe.

Alles gegen den Simulator; nichts davon ist am Gerät bestätigt.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from skript_hilfen import an_sync, set_datei

from ldv_automation.ablauf.fehlerstrategie import IMMER_ANHALTEN
from ldv_automation.ablauf.steuerung import DurchgangErgebnis
from ldv_automation.geraet.simulator import StartFehler, TeilLaden
from ldv_automation.sitzung import Betriebsart, FreigabeAbgelehnt
from ldv_automation.skript import (
    Anlass,
    DurchgangFehlgeschlagen,
    FehlerPolitik,
    Politik,
)


def test_wiederholen_laeuft_nicht_an_immer_anhalten_vorbei(tmp_path: Path) -> None:
    """ABWEICHUNG gehört zu ``IMMER_ANHALTEN``: kein zweiter Versuch, sofort Abbruch."""
    huelle, _, fabrik = an_sync(tmp_path, drehbuch=(TeilLaden(vorgang=0),))
    gesehen: list[Anlass] = []
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        with pytest.raises(DurchgangFehlgeschlagen) as fehler:
            s.messen(
                politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2),
                bei_fehler=gesehen.append,
            )
    assert fehler.value.bericht.ergebnis is DurchgangErgebnis.ABGEBROCHEN
    assert [a.fehlerart for a in gesehen] == ["abweichung"]
    assert "abweichung" in {a.value for a in IMMER_ANHALTEN}
    protokolle = fehler.value.bericht.lese_messprotokolle()
    assert [p["versuch"] for p in protokolle] == [1]  # keine Wiederholung
    assert fabrik.erzeugt[0].aufgerufene_methoden().count("lade_einstellungen") == 1


def test_wiederholen_bei_geraetefehler_bleibt_moeglich(tmp_path: Path) -> None:
    """Überspringbare Arten (GERAET) werden wie bisher wiederholt."""
    huelle, _, _ = an_sync(tmp_path, drehbuch=(StartFehler(vorgang=0),))
    gesehen: list[Anlass] = []
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        bericht = s.messen(
            politik=Politik(fehler=FehlerPolitik.WIEDERHOLEN, max_wiederholungen=2),
            bei_fehler=gesehen.append,
        )
    assert bericht.vollstaendig
    assert [a.fehlerart for a in gesehen] == ["geraet"]
    assert [p["versuch"] for p in bericht.lese_messprotokolle()] == [1, 2]


def test_messen_ueber_die_sitzung_der_huelle_braucht_die_freigabe(tmp_path: Path) -> None:
    """Auch der unterstützte Umweg ``s.sitzung`` führt nicht ohne Freigabe nach MESSEN."""
    huelle, sitzung, fabrik = an_sync(tmp_path)
    with huelle as s:
        s.messung("M1", set_datei(tmp_path))
        s.trockenlauf()
        with pytest.raises(FreigabeAbgelehnt, match="Keine gültige Skript-Freigabe"):
            s.sitzung.setze_betriebsart(Betriebsart.MESSEN)
        assert sitzung.betriebsart is not Betriebsart.MESSEN
    assert all(g.betriebsart != "messen" for g in fabrik.erzeugt)
