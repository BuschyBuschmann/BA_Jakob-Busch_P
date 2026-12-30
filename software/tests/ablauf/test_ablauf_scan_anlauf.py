"""Asynchroner ``ScanEx`` (M5): Scanende erst nach nachweislichem Anlauf (Simulator).

Meldet das Gerät unmittelbar nach ``ScanEx`` noch „gestoppt“, darf das kein Scanende sein. Ob sich
die PSV so verhält, ist **unbekannt**; der Simulator bildet beide Varianten ab. Zeiten der Testuhr:
Abfrage alle 0,5 s, Anlauffrist 10 s, Stop-Frist 10 s, Scan 9 Punkte je 1 s.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from ablauf_hilfen import Aufbau, aufbau, messung

from ldv_automation.ablauf.fehlerstrategie import UeberspringenBeiFehler
from ldv_automation.ablauf.scan_anlauf import ScanAnlauf
from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangZustand
from ldv_automation.geraet.schnittstelle import GeraeteZustand
from ldv_automation.geraet.simulator import (
    DrehbuchEreignis,
    KeineDatei,
    SimulatorKonfiguration,
    StartFehler,
    VerzoegerterStart,
)

GESTOPPT = GeraeteZustand.GESTOPPT
ENDZUSTAENDE = (
    DurchgangZustand.BEENDET,
    DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG,
    DurchgangZustand.GERAET_UNKLAR,
)
DAUER_S = SimulatorKonfiguration().punkte_anzahl * SimulatorKonfiguration().punktdauer_s


def _bau(
    tmp_path: Path,
    *drehbuch: DrehbuchEreignis,
    konf: AblaufKonfiguration | None = None,
    messungen: int = 1,
    zeitlimit_s: float = 60.0,
) -> Aufbau:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, f"M{i + 1}", zeitlimit_s=zeitlimit_s) for i in range(messungen)],
        drehbuch=drehbuch,
        konfiguration=konf,
    )
    a.starte()
    return a


def _ende(a: Aufbau) -> DurchgangZustand:
    a.laufe_bis(lambda: a.steuerung.zustand in ENDZUSTAENDE)
    return a.steuerung.zustand


def _bis_scanstart(a: Aufbau) -> None:
    a.laufe_bis(lambda: "starte_scan" in a.sim.aufgerufene_methoden())


def _scan_beginn(a: Aufbau) -> float:
    aktiv = a.steuerung._aktiv
    assert aktiv is not None and aktiv.t_scan_s is not None
    return aktiv.t_scan_s


def _protokoll(a: Aufbau) -> dict[str, object]:
    datei = min(a.ordner().glob("*.protokoll.json"))
    return a.protokoll(datei.name.removesuffix(".protokoll.json"))


def _fehler(a: Aufbau) -> tuple[str, str]:
    fehler = _protokoll(a)["fehler"]
    assert isinstance(fehler, dict)
    return str(fehler["art"]), str(fehler["text"])


@pytest.mark.parametrize("nach_s", [0.6, 3.0, 9.4])
@pytest.mark.parametrize("datei_am_ende", [False, True])
def test_spaet_anlaufender_scan_wird_bis_zum_ende_gemessen(
    tmp_path: Path, nach_s: float, datei_am_ende: bool
) -> None:
    a = _bau(
        tmp_path, VerzoegerterStart(vorgang=0, nach_s=nach_s, datei_erst_am_ende=datei_am_ende)
    )
    _bis_scanstart(a)
    beginn = a.uhr.monotonic() - 0.5  # ``laufe_bis`` stellt nach dem Schritt einen Takt weiter
    assert _ende(a) is DurchgangZustand.BEENDET
    assert _protokoll(a)["status"] == "fertig"
    assert nach_s + DAUER_S <= a.uhr.monotonic() - beginn <= nach_s + DAUER_S + 1.5
    assert "stoppe" not in a.sim.aufgerufene_methoden()


def test_blockierender_scan_endet_nach_der_beruhigungszeit(tmp_path: Path) -> None:
    """``ScanEx`` blockiert bis zum Ende, nie aktiv gesehen: fertig nach 2 s ruhiger Datei."""
    a = _bau(tmp_path)
    starte = a.sim.starte_scan

    def synchron(zieldatei: str) -> None:
        starte(zieldatei)
        a.uhr.vorstellen(DAUER_S)

    a.sim.starte_scan = synchron  # type: ignore[method-assign]
    _bis_scanstart(a)
    beginn = a.uhr.monotonic()
    assert _ende(a) is DurchgangZustand.BEENDET
    assert 1.5 <= a.uhr.monotonic() - beginn <= 3.0
    assert _protokoll(a)["status"] == "fertig"
    assert "stoppe" not in a.sim.aufgerufene_methoden()


def _blockiert(a: Aufbau, dauer_s: float) -> None:
    """``ScanEx`` kehrt erst ``dauer_s`` nach dem Aufruf zurück, der Scan ist dann fertig."""
    starte = a.sim.starte_scan

    def synchron(zieldatei: str) -> None:
        starte(zieldatei)
        a.uhr.vorstellen(dauer_s)

    a.sim.starte_scan = synchron  # type: ignore[method-assign]


def _groesse_ab_scan(
    a: Aufbau, monkeypatch: pytest.MonkeyPatch, groesse_b: Callable[[float], int]
) -> None:
    """Dateigröße als Funktion der Zeit seit dem Aufruf von ``ScanEx`` in s."""
    beginn: list[float] = []
    starte = a.sim.starte_scan

    def merke(zieldatei: str) -> None:
        beginn.append(a.uhr.monotonic())
        starte(zieldatei)

    a.sim.starte_scan = merke  # type: ignore[method-assign]
    monkeypatch.setattr(
        "ldv_automation.ablauf.steuerung.dateigroesse",
        lambda _pfad: groesse_b(a.uhr.monotonic() - beginn[0]) if beginn else None,
    )


@pytest.mark.parametrize("dauer_s", [57.0, 58.5, 59.0, 59.4, 59.5, 59.6, 59.9, 60.0])
def test_beruhigungszeit_zaehlt_nicht_auf_das_zeitlimit(tmp_path: Path, dauer_s: float) -> None:
    """B8: ``ScanEx`` blockiert knapp unter dem Zeitlimit (60 s), Datei vollständig: fertig."""
    a = _bau(tmp_path)
    _blockiert(a, dauer_s)
    assert _ende(a) is DurchgangZustand.BEENDET
    assert _protokoll(a)["status"] == "fertig"
    assert "stoppe" not in a.sim.aufgerufene_methoden()


@pytest.mark.parametrize("dauer_s", [60.1, 120.0])
def test_kehrt_scan_ex_nach_dem_limit_zurueck_bleibt_das_geraet_unklar(
    tmp_path: Path, dauer_s: float
) -> None:
    a = _bau(tmp_path)
    _blockiert(a, dauer_s)
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR


def test_datei_waechst_nach_spaeter_rueckkehr_weiter_kein_aufschub(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FINAL-SW-2-REV M2: Rückkehr bei 59,9 s, die Datei wächst noch: Stop beim ersten Wachsen."""
    a = _bau(tmp_path)
    _blockiert(a, 59.9)
    _groesse_ab_scan(a, monkeypatch, lambda t: 100 + int(10 * t))
    _bis_scanstart(a)
    a.laufe_bis(lambda: "stoppe" in a.sim.aufgerufene_methoden())
    assert 60.0 < a.uhr.monotonic() - _scan_beginn(a) <= 61.5
    _ende(a)
    assert "Zeitlimit 60 s überschritten" in _fehler(a)[1]


@pytest.mark.parametrize("waechst_bis_s", [60.6, 61.2, 1e9])
def test_waechst_die_datei_ueber_das_limit_gilt_das_zeitlimit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, waechst_bis_s: float
) -> None:
    a = _bau(tmp_path)
    stoppe = a.sim.stoppe
    # wie der Adapter bei offenem Anlauf: Stop wird auch bei „gestoppt“ gesendet
    monkeypatch.setattr(a.sim, "stoppe", lambda: stoppe() or True)
    _blockiert(a, 59.0)
    # ruhig bis 60,1 s, danach wächst sie
    _groesse_ab_scan(
        a, monkeypatch, lambda t: 100 if t < 60.1 else 100 + int(10 * min(t, waechst_bis_s))
    )
    _bis_scanstart(a)
    a.laufe_bis(lambda: "stoppe" in a.sim.aufgerufene_methoden())
    nach_s = a.uhr.monotonic() - _scan_beginn(a)
    assert 60.0 < nach_s <= 61.5  # sofort beim ersten Wachsen, nicht erst nach der Ruhezeit
    if waechst_bis_s > 100.0:  # kommt nie zur Ruhe: das Stop-Recht bleibt, Gerät unklar
        assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    else:
        assert _ende(a) is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
        assert _fehler(a)[0] == "zeitlimit"
    assert "Zeitlimit 60 s überschritten" in _fehler(a)[1]


def test_scan_laeuft_in_der_ruhezeit_nach_dem_limit_an_und_wird_gestoppt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=60.9), zeitlimit_s=60.0)
    _blockiert(a, 59.0)
    _groesse_ab_scan(a, monkeypatch, lambda _t: 100)
    assert _ende(a) is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _fehler(a)[0] == "zeitlimit"
    assert "stoppe" in a.sim.aufgerufene_methoden()
    a.uhr.vorstellen(100.0)
    assert a.sim.zustand() is GeraeteZustand.GESTOPPT


@pytest.mark.parametrize("dauer_s", [59.0, 59.9])
def test_aufschub_des_zeitlimits_ist_begrenzt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dauer_s: float
) -> None:
    """Bestätigt das Gerät das Scanende nie, endet die Messung trotzdem am Zeitlimit."""
    a = _bau(tmp_path)
    _blockiert(a, dauer_s)
    monkeypatch.setattr("ldv_automation.ablauf.steuerung.bestaetige_scanende", lambda _g: False)
    _bis_scanstart(a)
    a.laufe_bis(lambda: "stoppe" in a.sim.aufgerufene_methoden())
    assert a.uhr.monotonic() - _scan_beginn(a) <= 60.0 + 2.0 + 1.5


@pytest.mark.parametrize("vor_start", [True, False], ids=["vor_scan_ex", "scan_ex"])
def test_startfehler_nur_vor_scan_ex_laesst_weitermessen(tmp_path: Path, vor_start: bool) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2")],
        drehbuch=(StartFehler(vorgang=0, text="Bus weg", vor_start=vor_start),),
        strategie=UeberspringenBeiFehler(),
    )
    a.starte()
    beginn = a.uhr.monotonic()
    if vor_start:
        assert _ende(a) is DurchgangZustand.BEENDET
        assert "stoppe" not in a.sim.aufgerufene_methoden()
        return
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    assert a.uhr.monotonic() - beginn >= 10.0
    assert a.sim.aufgerufene_methoden().count("stoppe") == 1
    assert a.sim.aufgerufene_methoden().count("starte_scan") == 1
    text = _fehler(a)[1]
    assert "Bus weg" in text and "Scanstart nicht bestätigt" in text and "Stop gesendet" in text


def test_startfehler_und_spaeter_anlauf_wird_gestoppt(tmp_path: Path) -> None:
    a = _bau(
        tmp_path,
        StartFehler(vorgang=0, vor_start=False),
        VerzoegerterStart(vorgang=0, nach_s=4.0),
    )
    assert _ende(a) is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert a.sim.aufgerufene_methoden().count("stoppe") == 2
    a.uhr.vorstellen(100.0)
    assert a.sim.zustand() is GeraeteZustand.GESTOPPT


def test_autofokus_nach_scan_ex_verbraucht_die_anlauffrist_nicht(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=20.0))
    zustand = a.sim.zustand

    def mit_autofokus() -> GeraeteZustand:
        z = zustand()
        scan = a.sim._scan
        fokussiert = scan is not None and scan.anlauf is not None
        return GeraeteZustand.BESCHAEFTIGT if fokussiert else z

    monkeypatch.setattr(a.sim, "zustand", mit_autofokus)
    assert _ende(a) is DurchgangZustand.BEENDET
    assert _protokoll(a)["status"] == "fertig"
    assert "stoppe" not in a.sim.aufgerufene_methoden()


def test_dauerhafter_autofokus_endet_am_zeitlimit_ohne_behaupteten_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=None), zeitlimit_s=30.0)
    zustand = a.sim.zustand
    monkeypatch.setattr(
        a.sim,
        "zustand",
        lambda: zustand() if a.sim._scan is None else GeraeteZustand.BESCHAEFTIGT,
    )
    monkeypatch.setattr(a.sim, "stoppe", lambda: False)  # wie der Adapter: nichts gesendet
    beginn = a.uhr.monotonic()
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    assert a.uhr.monotonic() - beginn >= 30.0
    text = _fehler(a)[1]
    wort = GeraeteZustand.BESCHAEFTIGT.value
    assert wort in text and "nicht gesendet" in text and "greift nicht" not in text
    stopps = [e.text for e in a.ereignisse if e.art == "stop"]
    assert len(stopps) == 1 and "nicht gesendet" in stopps[0] and wort in stopps[0]


# --- Beruhigungszeit der Messdatei -------------------------------------------------------------


class _Lage:
    """Zeit und Dateigröße von Hand für :class:`ScanAnlauf` (Frist 10 s, Ruhe 2 s)."""

    def __init__(self) -> None:
        self.zeit_s = 0.0
        self.groesse: int | None = None
        self.anlauf = ScanAnlauf(lambda: self.groesse, lambda: self.zeit_s, 10.0, 2.0)

    def lies(self, zeit_s: float, groesse: int | None, z: GeraeteZustand | None = GESTOPPT) -> bool:
        self.zeit_s, self.groesse = zeit_s, groesse
        self.anlauf.pruefe_datei()
        self.anlauf.beobachte(z)
        return self.anlauf.beruhigt


def test_ruhe_verlangt_gleiche_groesse_ueber_die_ganze_zeit() -> None:
    x = _Lage()
    assert not x.lies(0.0, 100)
    assert not x.lies(1.9, 100)
    assert not x.lies(2.0, 200)  # gewachsen: von vorn
    assert not x.lies(3.9, 200)
    assert x.lies(4.0, 200)


def test_leere_datei_kommt_nie_zur_ruhe_und_die_frist_laeuft_ab() -> None:
    x = _Lage()
    assert not x.lies(0.0, 0) and not x.lies(9.9, 0) and not x.anlauf.abgelaufen
    assert not x.lies(10.0, 0) and x.anlauf.abgelaufen


def test_anderer_zustand_beginnt_die_ruhe_neu_und_haelt_die_frist_an() -> None:
    x = _Lage()
    x.lies(0.0, 100)
    assert not x.lies(1.5, 100, GeraeteZustand.BESCHAEFTIGT)
    assert not x.lies(50.0, 100, GeraeteZustand.BESCHAEFTIGT) and not x.anlauf.abgelaufen
    assert not x.lies(50.5, 100) and not x.lies(52.0, 100)
    assert x.lies(52.5, 100) and not x.anlauf.abgelaufen


def test_wachsende_datei_verlaengert_die_frist_nur_einmal() -> None:
    x = _Lage()
    x.lies(9.0, None)
    x.lies(9.5, 1)
    assert not x.anlauf.abgelaufen and x.anlauf.fenster_s == 19.5
    for k in range(1, 20):
        x.lies(9.5 + 0.5 * k, 1 + k)
    assert not x.lies(19.5, 99) and x.anlauf.abgelaufen


def test_nicht_lesbarer_zustand_ist_keine_ruhe() -> None:
    x = _Lage()
    x.lies(0.0, 100)
    assert not x.lies(1.0, 100, None) and not x.lies(2.5, 100)


def test_gelaufener_scan_ohne_datei_bleibt_keine_datei_ohne_frist(tmp_path: Path) -> None:
    a = _bau(tmp_path, KeineDatei(vorgang=0))
    _bis_scanstart(a)
    beginn = a.uhr.monotonic()
    assert _ende(a) is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _fehler(a)[0] == "keine_datei"
    assert a.uhr.monotonic() - beginn <= DAUER_S + 1.0


def test_scan_laeuft_nie_an_stop_wird_versucht_und_geraet_unklar(tmp_path: Path) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=None), messungen=2)
    _bis_scanstart(a)
    beginn = a.uhr.monotonic()
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    assert 10.0 <= a.uhr.monotonic() - beginn <= 11.5
    assert a.sim.aufgerufene_methoden().count("stoppe") == 1
    assert a.sim.aufgerufene_methoden().count("starte_scan") == 1  # die zweite Messung nie
    art, text = _fehler(a)
    assert art == "geraet_unklar" and "Scanstart" in text and "10 s" in text


def test_ueberspringen_setzt_nach_ungeklaertem_scanstart_nicht_fort(tmp_path: Path) -> None:
    a = aufbau(
        tmp_path,
        [messung(tmp_path, "M1"), messung(tmp_path, "M2")],
        drehbuch=(VerzoegerterStart(vorgang=0, nach_s=None),),
        strategie=UeberspringenBeiFehler(),
    )
    a.starte()
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    assert a.sim.aufgerufene_methoden().count("starte_scan") == 1


@pytest.mark.parametrize("datei_am_ende", [False, True])
def test_abbruch_vor_dem_anlaufen_stoppt_den_spaet_startenden_scan(
    tmp_path: Path, datei_am_ende: bool
) -> None:
    """Der erste ``Stop`` geht ins Leere; läuft der Scan danach an, folgt ein zweiter."""
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=3.0, datei_erst_am_ende=datei_am_ende))
    _bis_scanstart(a)
    a.steuerung.brich_ab()
    a.steuerung.schritt()
    assert a.steuerung.zustand is DurchgangZustand.ABBRUCH_LAEUFT  # noch nicht beendet
    assert _ende(a) is DurchgangZustand.BEENDET
    assert _protokoll(a)["status"] == "abgebrochen"
    assert a.sim.aufgerufene_methoden().count("stoppe") == 2
    a.uhr.vorstellen(100.0)
    assert a.sim.zustand() is GeraeteZustand.GESTOPPT


def test_abbruch_ohne_anlaufen_ist_nach_der_frist_geraet_unklar(tmp_path: Path) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=None))
    _bis_scanstart(a)
    a.steuerung.brich_ab()
    a.steuerung.schritt()
    assert _ende(a) is DurchgangZustand.GERAET_UNKLAR
    assert "Scanstart" in _fehler(a)[1]


def test_abbruchfrist_enthaelt_die_anlauffrist(tmp_path: Path) -> None:
    konf = AblaufKonfiguration(stop_frist_s=4.0, scan_anlauf_frist_s=7.0)
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=5.0), konf=konf)
    _bis_scanstart(a)
    assert a.steuerung.abbruch_frist_s() == 2 * 4.0 + 7.0
    a.laufe_bis(lambda: a.sim.zustand() is GeraeteZustand.SCANNT)
    a.steuerung.schritt()
    assert a.steuerung.abbruch_frist_s() == 2 * 4.0


def test_zeitlimit_kuerzer_als_die_anlauffrist_bleibt_wirksam(tmp_path: Path) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=6.0), zeitlimit_s=2.0)
    assert _ende(a) is DurchgangZustand.WARTET_AUF_ENTSCHEIDUNG
    assert _fehler(a)[0] == "zeitlimit"
    assert a.sim.aufgerufene_methoden().count("stoppe") == 2


def test_warten_auf_den_anlauf_steht_einmal_im_ereignisprotokoll(tmp_path: Path) -> None:
    a = _bau(tmp_path, VerzoegerterStart(vorgang=0, nach_s=3.0))
    _ende(a)
    hinweise = [e.text for e in a.ereignisse if e.art == "scan_anlauf"]
    assert len(hinweise) == 2 and "noch nicht" in hinweise[0] and "läuft" in hinweise[1]


@pytest.mark.parametrize("wert", [0.0, -1.0, float("nan"), float("inf"), True])
def test_anlauffrist_wird_geprueft(wert: float) -> None:
    with pytest.raises(ValueError, match="scan_anlauf_frist_s"):
        AblaufKonfiguration(scan_anlauf_frist_s=wert)


def test_zeitlimit_steht_mit_dezimalkomma_in_der_meldung(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FINAL-SW-2-REV N2: Meldung mit Komma, der Wert im Protokoll bleibt eine Zahl."""
    a = _bau(tmp_path, zeitlimit_s=12.5)
    _blockiert(a, 10.0)
    _groesse_ab_scan(a, monkeypatch, lambda t: 100 + int(10 * t))
    _ende(a)
    assert "Zeitlimit 12,5 s überschritten" in _fehler(a)[1]
    assert '"zeitlimit_s": 12.5' in min(a.ordner().glob("*.protokoll.json")).read_text("utf-8")


def test_anlauffrist_steht_mit_dezimalkomma_in_der_meldung() -> None:
    uhr = [0.0]
    anlauf = ScanAnlauf(lambda: None, lambda: uhr[0], frist_s=2.5)
    assert "nicht bestätigt nach 2,5 s: Zustand" in anlauf.text
