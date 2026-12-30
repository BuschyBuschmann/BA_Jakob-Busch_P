"""M5 mit Anregung: Der Scan läuft erst nach der Rückkehr von ``ScanEx`` an (Simulator).

Gefahr: Meldet PSV zunächst noch „gestoppt“, darf der Nachlauf den Generator nicht für erledigt
halten, bevor der Scan ihn startet. Verhalten der echten PSV **unbekannt**.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from skript_hilfen import set_datei
from test_skript_messanregung import ANREGUNG, FREI, _aufrufe, _generator_aus, _huelle, _sim

from ldv_automation.geraet.schnittstelle import GeraeteFehler, GeraeteZustand
from ldv_automation.geraet.simulator import Simulator, VerzoegerterStart
from ldv_automation.skript import GeraetUnklar, SkriptSitzung


def _messung(s: SkriptSitzung, tmp_path: Path) -> None:
    s.messung("M1", set_datei(tmp_path), parameter=dict(ANREGUNG), zeitlimit_s=60.0)


def _nachlauf(protokoll: dict[str, object]) -> dict[str, object]:
    feld = protokoll["messanregung"]
    assert isinstance(feld, dict) and isinstance(feld["nachlauf"], dict)
    return feld["nachlauf"]


def test_spaet_anlaufender_scan_mit_anregung_misst_und_schaltet_ab(tmp_path: Path) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(VerzoegerterStart(vorgang=0, nach_s=4.0),))
    with huelle as s:
        _messung(s, tmp_path)
        bericht = s.messen(freigabe=FREI)
        sim = _sim(fabrik)
        assert bericht.vollstaendig and _generator_aus(sim) and sim.anregung_phase is None
    nachlauf = _nachlauf(bericht.lese_messprotokolle()[0])
    assert nachlauf["ok"] is True and nachlauf["anlauf_offen"] is False


def test_scan_laeuft_nie_an_mit_anregung_ist_geraet_unklar(tmp_path: Path) -> None:
    huelle, sitzung, fabrik = _huelle(
        tmp_path, drehbuch=(VerzoegerterStart(vorgang=0, nach_s=None),)
    )
    with huelle as s:
        _messung(s, tmp_path)
        with pytest.raises(GeraetUnklar) as info:
            s.messen(freigabe=FREI, streng=False)
        assert sitzung.steuerung.generator_unbestaetigt  # er könnte noch anlaufen
        assert "stoppe" in _aufrufe(fabrik) and _generator_aus(_sim(fabrik))
    protokoll = info.value.bericht.lese_messprotokolle()[0]
    assert _nachlauf(protokoll)["anlauf_offen"] is True and _nachlauf(protokoll)["ok"] is False
    ordner = info.value.bericht.ordner
    assert ordner is not None
    assert "messanregung_alarm" in (ordner / "durchgang.ereignisse.jsonl").read_text("utf-8")


def _erstes_lesen_nach_scan(sim: Simulator, fehler: BaseException, m: pytest.MonkeyPatch) -> None:
    zustand = sim.zustand
    offen = [True]

    def einmal() -> GeraeteZustand:
        if offen[0] and sim._scan is not None:  # erst nach der Rückkehr von starte_scan
            offen[0] = False
            raise fehler
        return zustand()

    m.setattr(sim, "zustand", einmal)


def test_strg_c_vor_dem_anlaufen_stoppt_scan_und_generator_nach_dem_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, sitzung, fabrik = _huelle(
        tmp_path, drehbuch=(VerzoegerterStart(vorgang=0, nach_s=3.0),)
    )
    with huelle as s:
        _messung(s, tmp_path)
        sim = _sim(fabrik)
        _erstes_lesen_nach_scan(sim, KeyboardInterrupt(), monkeypatch)
        with pytest.raises(KeyboardInterrupt):
            s.messen(freigabe=FREI, streng=False)
        assert sim.aufgerufene_methoden().count("stoppe") >= 2
        huelle._uhr.sleep(100.0)
        assert sim.zustand() is GeraeteZustand.GESTOPPT and _generator_aus(sim)
        assert not sitzung.steuerung.generator_unbestaetigt


def test_fehler_vor_dem_anlaufen_wartet_mit_dem_abschalten_auf_den_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle, _, fabrik = _huelle(tmp_path, drehbuch=(VerzoegerterStart(vorgang=0, nach_s=3.0),))
    with huelle as s:
        _messung(s, tmp_path)
        sim = _sim(fabrik)
        _erstes_lesen_nach_scan(sim, GeraeteFehler("Busfehler", methode="zustand"), monkeypatch)
        bericht = s.messen(freigabe=FREI, streng=False)
        huelle._uhr.sleep(100.0)
        assert sim.zustand() is GeraeteZustand.GESTOPPT and _generator_aus(sim)
    fehler = bericht.lese_messprotokolle()[0]["fehler"]
    assert isinstance(fehler, dict) and "Busfehler" in str(fehler["text"])
