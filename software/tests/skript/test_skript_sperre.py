"""Gegenseitige Sperre Skript <-> Oberfläche auf Skriptseite (SK-2) und der Befehl ``sperre``.

Die Sperre gilt nur für die echte PSV. Diese Tests nutzen ``psv_sync`` (Hülle mit Sperrpflicht in
jeder Betriebsart, Gerät ist ein Simulator); ``oeffne`` gegen den Simulator braucht keine Sperre
(siehe ``test_simulator_*``).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from skript_hilfen import GIT, Fabrik, messdaten, oeffne_sync, psv_sync, set_datei, sperrdatei

from ldv_automation import __main__ as einstieg
from ldv_automation import skript, sperre
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.skript import GeraetBelegt
from ldv_automation.sperre import ART_OBERFLAECHE, ART_SKRIPT, Betriebssperre, SperrZustand


def _oberflaeche(tmp_path: Path) -> tuple[Sitzung, Betriebssperre]:
    uhr = Testuhr()
    bsperre = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=messdaten(tmp_path, "oberflaeche"),
        betriebssperre=bsperre,
    )
    s.verarbeite()
    return s, bsperre


def _hart_beenden(bsperre: Betriebssperre) -> None:
    """Wie ein hart beendeter Prozess: Dateisperre weg, Inhalt bleibt ``gehalten``."""
    fd = bsperre._fd
    assert fd is not None
    bsperre._fd = None
    os.close(fd)


def test_skript_sperrt_die_oberflaeche_bis_zum_ende(tmp_path: Path) -> None:
    oberflaeche, _ = _oberflaeche(tmp_path)
    assert oberflaeche.pruefe_sperre().zustand == "frei"  # type: ignore[union-attr]
    with psv_sync(tmp_path):
        bild = oberflaeche.pruefe_sperre()
        assert bild is not None and bild.zustand == "fremd" and bild.gesperrt
        assert "Skript läuft" in bild.text and str(tmp_path / "mein_skript.py") in bild.text
        assert f"PID {os.getpid()}" in bild.text
        with pytest.raises(ValueError, match="Skript läuft"):
            oberflaeche.verbinde()
    bild = oberflaeche.pruefe_sperre()
    assert bild is not None and bild.zustand == "frei" and not bild.gesperrt  # Freigabe am Ende
    oberflaeche.verbinde()
    oberflaeche.verarbeite()
    assert oberflaeche.zustandsbild().verbunden


def test_verbundene_oberflaeche_sperrt_das_skript(tmp_path: Path) -> None:
    oberflaeche, _ = _oberflaeche(tmp_path)
    oberflaeche.verbinde()
    oberflaeche.verarbeite()
    huelle = psv_sync(tmp_path)
    with pytest.raises(GeraetBelegt) as fehler:
        huelle.__enter__()
    stand = fehler.value.stand
    assert stand.zustand is SperrZustand.FREMD
    assert stand.halter is not None and stand.halter.art == ART_OBERFLAECHE
    assert "Oberfläche ist verbunden" in str(fehler.value) and f"PID {os.getpid()}" in str(
        fehler.value
    )
    assert not huelle.sitzung.zustandsbild().verbunden  # nichts wurde verbunden
    oberflaeche.trenne()
    oberflaeche.verarbeite()
    with psv_sync(tmp_path) as s:  # nach dem Trennen der Oberfläche geht es
        assert s.sitzung.zustandsbild().verbunden


def test_zwei_skripte_gleichzeitig_gibt_es_nicht(tmp_path: Path) -> None:
    with psv_sync(tmp_path), pytest.raises(GeraetBelegt, match="Skript läuft"):
        psv_sync(tmp_path / "zweites", sperrdatei=sperrdatei(tmp_path)).__enter__()
    with psv_sync(tmp_path):  # danach wieder möglich
        pass


def test_verwaiste_sperre_blockiert_bis_sie_gezielt_aufgehoben_wird(tmp_path: Path) -> None:
    abgestuerzt = Betriebssperre(sperrdatei(tmp_path), ART_SKRIPT, "C:/m/abgestuerzt.py")
    abgestuerzt.halte()
    _hart_beenden(abgestuerzt)  # Prozess ohne Freigabe beendet
    huelle = psv_sync(tmp_path)
    with pytest.raises(GeraetBelegt) as fehler:
        huelle.__enter__()
    assert fehler.value.stand.zustand is SperrZustand.VERWAIST
    text = str(fehler.value)
    assert "verwaiste Sperre" in text and "C:/m/abgestuerzt.py" in text
    assert "sperre --aufheben" in text
    # auch die Oberfläche bleibt gesperrt (fail-closed), zeigt aber den Grund
    oberflaeche, _ = _oberflaeche(tmp_path)
    bild = oberflaeche.pruefe_sperre()
    assert bild is not None and bild.zustand == "verwaist" and bild.gesperrt
    with pytest.raises(ValueError, match="verwaiste Sperre"):
        oberflaeche.verbinde()
    # gezielt aufheben (nur über den Befehl, nicht aus der Skript-Schnittstelle)
    assert not hasattr(skript, "hebe_sperre_auf")
    alt = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE).hebe_verwaiste_auf()
    assert alt is not None and alt.skript == "C:/m/abgestuerzt.py"
    with psv_sync(tmp_path) as s:
        assert s.sitzung.zustandsbild().verbunden


def test_lebende_sperre_laesst_sich_nicht_aufheben(tmp_path: Path) -> None:
    with psv_sync(tmp_path), pytest.raises(sperre.SperreBelegt, match="Skript läuft"):
        Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE).hebe_verwaiste_auf()


def test_sperre_liegt_standardmaessig_nicht_im_messdatenordner(tmp_path: Path) -> None:
    s = skript.oeffne(messdaten=messdaten(tmp_path), synchron=True, uhr=Testuhr())
    pfad = s.sitzung._bsperre.pfad  # type: ignore[union-attr]
    assert pfad == sperre.standard_pfad()  # in den Tests auf ein Temp-Verzeichnis umgelenkt
    assert pfad.name == sperre.SPERRDATEI_NAME and tmp_path / "daten" not in pfad.parents


def test_betriebsartwechsel_im_skript_behaelt_die_sperre(tmp_path: Path) -> None:
    fremder = Betriebssperre(sperrdatei(tmp_path), ART_OBERFLAECHE)
    with psv_sync(tmp_path) as s:
        s.messung("M1", set_datei(tmp_path))
        s.trockenlauf()  # SIMULATOR -> TROCKENLAUF: Gerät wird getauscht und neu verbunden
        assert s.sitzung.betriebsart is Betriebsart.TROCKENLAUF
        assert s.sitzung._bsperre is not None and s.sitzung._bsperre.haelt
        assert fremder.pruefe().zustand is SperrZustand.FREMD
    assert fremder.pruefe().zustand is SperrZustand.FREI


# --- python -m ldv_automation sperre ---------------------------------------------------------


def test_befehl_sperre_zeigt_frei_belegt_und_hebt_verwaiste_auf(tmp_path: Path) -> None:
    zeilen: list[str] = []
    assert einstieg.sperre_befehl(False, zeilen.append) == 0
    assert zeilen[-1] == "Frei."
    with psv_sync(tmp_path, sperrdatei=sperre.standard_pfad()):
        assert einstieg.sperre_befehl(False, zeilen.append) == 1
        assert "Skript läuft" in zeilen[-1]
        assert einstieg.sperre_befehl(True, zeilen.append) == 1
        assert zeilen[-1].startswith("Nicht aufgehoben")
    assert einstieg.sperre_befehl(True, zeilen.append) == 0
    assert "nichts aufgehoben" in zeilen[-1]
    verwaist = Betriebssperre(sperre.standard_pfad(), ART_SKRIPT, "C:/x.py")
    verwaist.halte()
    _hart_beenden(verwaist)
    assert einstieg.sperre_befehl(False, zeilen.append) == 1 and "verwaiste" in zeilen[-1]
    assert einstieg.sperre_befehl(True, zeilen.append) == 0
    assert "Verwaiste Sperre aufgehoben" in zeilen[-1] and "C:/x.py" in zeilen[-1]
    assert einstieg.sperre_befehl(False, zeilen.append) == 0


def test_main_unterbefehl_sperre(capsys: pytest.CaptureFixture[str]) -> None:
    assert einstieg.main(["sperre"]) == 0
    assert "Frei." in capsys.readouterr().out
    assert einstieg.main(["sperre", "--aufheben"]) == 0


def test_oberflaechen_sitzung_aus_main_hat_eine_betriebssperre(tmp_path: Path) -> None:
    args = einstieg.baue_parser().parse_args(["gui", "--messdaten", str(messdaten(tmp_path))])
    s = einstieg.erzeuge_sitzung(args)
    bsperre = s._bsperre
    assert bsperre is not None and bsperre.art == ART_OBERFLAECHE
    assert bsperre.pfad == sperre.standard_pfad()


def test_unvollstaendiges_beenden_behaelt_die_sperre_und_warnt(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    huelle = psv_sync(tmp_path)
    huelle.__enter__()
    bsperre = huelle.sitzung._bsperre
    assert bsperre is not None and bsperre.haelt

    def trenne() -> None:
        raise ValueError("Trennen ist im Zustand läuft nicht möglich")

    monkeypatch.setattr(huelle.sitzung, "trenne", trenne)
    huelle.__exit__(None, None, None)
    err = capsys.readouterr().err
    assert "Trennen ist im Zustand läuft nicht möglich" in err
    assert "Beenden unvollständig" in err and "sperre --aufheben" in err
    assert bsperre.haelt  # fail-closed: das Gerät ist evtl. noch verbunden
    huelle.__exit__(None, None, None)  # zweites Beenden ist wirkungslos
    assert capsys.readouterr().err == ""
    fd = bsperre._fd
    assert fd is not None
    bsperre._fd = None
    os.close(fd)  # Prozessende simuliert, damit der Test die Datei nicht festhält


def test_simulator_braucht_keine_sperre_und_stoert_sich_nicht(tmp_path: Path) -> None:
    """Skript gegen den Simulator: keine Sperrdatei, auch nicht bei belegter PSV-Sperre."""
    pfad = sperrdatei(tmp_path)
    psv_halter = Betriebssperre(pfad, ART_OBERFLAECHE)
    psv_halter.halte()  # die Oberfläche ist mit der echten PSV verbunden
    with oeffne_sync(tmp_path) as s:
        assert s.sitzung.zustandsbild().verbunden
        bild = s.sitzung.zustandsbild().sperre
        assert bild is not None and not bild.gesperrt and bild.zustand == "frei"
        assert s.sitzung._bsperre is not None and not s.sitzung._bsperre.haelt
        s.messung("M1", set_datei(tmp_path))
        assert s.trockenlauf().vollstaendig  # Simulator-Betriebsarten ebenso
    assert psv_halter.pruefe().zustand is SperrZustand.EIGENE  # die PSV-Sperre blieb unberührt
    psv_halter.gib_frei()
    oeffne_sync(tmp_path / "zwei", sperrdatei=tmp_path / "andere" / "x.sperre").__enter__()
    assert not (tmp_path / "andere").exists()  # keine Sperrdatei angelegt


def test_gui_sitzung_aus_main_braucht_die_sperre_nur_mit_psv(tmp_path: Path) -> None:
    daten = str(messdaten(tmp_path))
    sim = einstieg.erzeuge_sitzung(einstieg.baue_parser().parse_args(["gui", "--messdaten", daten]))
    psv = einstieg.erzeuge_sitzung(
        einstieg.baue_parser().parse_args(["gui", "--psv", "--messdaten", daten])
    )
    for art in Betriebsart:
        assert sim._sperre_pflicht(art) is False
    assert psv._sperre_pflicht(Betriebsart.SIMULATOR) is False
    assert psv._sperre_pflicht(Betriebsart.TROCKENLAUF) is True
