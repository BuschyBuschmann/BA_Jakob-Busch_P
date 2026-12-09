"""Simulator der Geräteschnittstelle (Plan P2, Abschnitt 5)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.geraet.schnittstelle import (
    Abgleich3D,
    Abgleichsleser,
    AbgleichStand,
    GeneratorSoll,
    GeraeteFehler,
    GeraeteZustand,
    GeraetNichtBereitFehler,
    Messgeraet,
    VerweigertFehler,
    ZeitlimitFehler,
)
from ldv_automation.geraet.simulator import (
    SIMULATOR_ABGLEICH,
    SIMULATOR_KENNUNG,
    AbgleichBeiLaden,
    AbgleichNichtLesbar,
    GeneratorBleibtAn,
    HaengenderAufruf,
    Haenger,
    LangsamerAufruf,
    MeldungBeiPunkt,
    Simulator,
    SimulatorKonfiguration,
)


def _sim(uhr: Testuhr, betriebsart: str = "simulator", **konf: object) -> Simulator:
    sim = Simulator(
        uhr.monotonic,
        betriebsart=betriebsart,
        konfiguration=SimulatorKonfiguration(**konf),  # type: ignore[arg-type]
    )
    sim.verbinde()
    return sim


def _set(tmp_path: Path) -> str:
    pfad = tmp_path / "a.set"
    pfad.write_bytes(b"x")
    return str(pfad)


def test_erfuellt_protocol() -> None:
    assert isinstance(Simulator(Testuhr().monotonic), Messgeraet)


def test_unbekannte_betriebsart_und_drehbuch() -> None:
    with pytest.raises(ValueError, match="Betriebsart"):
        Simulator(Testuhr().monotonic, betriebsart="volle_kraft")
    with pytest.raises(ValueError, match="Vorgang"):
        Simulator(Testuhr().monotonic, drehbuch=[Haenger(vorgang=-1)])


@pytest.mark.parametrize(
    ("feld", "wert"),
    [("punkte_anzahl", 0), ("punktdauer_s", 0.0), ("bandbreiten_hz", ())],
)
def test_konfiguration_prueft(feld: str, wert: object) -> None:
    with pytest.raises(ValueError):
        SimulatorKonfiguration(**{feld: wert})  # type: ignore[arg-type]


def test_verbinden_startet_psv_nie() -> None:
    sim = Simulator(Testuhr().monotonic, konfiguration=SimulatorKonfiguration(psv_laeuft=False))
    with pytest.raises(GeraeteFehler, match="läuft nicht"):
        sim.verbinde()
    with pytest.raises(GeraeteFehler, match="nicht verbunden"):
        sim.zustand()


def test_info_beim_verbinden() -> None:
    sim = Simulator(
        Testuhr().monotonic,
        konfiguration=SimulatorKonfiguration(meldungen_unterdrueckt=False),
    )
    info = sim.verbinde()
    assert info.psv_version == "10.x-SIM"
    assert info.zustand is GeraeteZustand.GESTOPPT
    assert not info.meldungen_unterdrueckt
    assert info.lademaske == ""


def test_einrasten_und_ganzzahlen(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), bandbreiten_hz=(3125.0, 6250.0, 12500.0))
    sim.lade_einstellungen(_set(tmp_path))
    sim.setze_parameter({"fft.bandbreite_hz": 5000.0, "fft.linien": 700, "mittelung.typ": "Off"})
    ist = sim.lies_parameter(["fft.bandbreite_hz", "fft.linien", "mittelung.typ"])
    assert ist == {"fft.bandbreite_hz": 6250.0, "fft.linien": 800, "mittelung.typ": "Off"}
    assert type(ist["fft.linien"]) is int
    with pytest.raises(GeraeteFehler, match="unbekannte"):
        sim.lies_parameter(["gibt.es_nicht"])
    with pytest.raises(GeraeteFehler, match="unbekannter Parameter"):
        sim.setze_parameter({"gibt.es_nicht": 1})


def test_einrasten_bei_gleichem_abstand_nach_oben(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), bandbreiten_hz=(1000.0, 3000.0))
    sim.lade_einstellungen(_set(tmp_path))
    sim.setze_parameter({"fft.bandbreite_hz": 2000.0})
    assert sim.lies_parameter(["fft.bandbreite_hz"]) == {"fft.bandbreite_hz": 3000.0}


def test_ungueltige_mittelung(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    sim.lade_einstellungen(_set(tmp_path))
    with pytest.raises(GeraeteFehler, match="Mittelungsanzahl 2"):
        sim.setze_parameter({"mittelung.anzahl": 2})


def test_validator_fehlt_und_rueckfall(tmp_path: Path) -> None:
    ohne = _sim(Testuhr(), validator_vorhanden=False)
    ohne.lade_einstellungen(_set(tmp_path))
    with pytest.raises(GeraeteFehler, match="Validator fehlt"):
        ohne.setze_parameter({"fft.linien": 800})
    ohne.setze_parameter({"mittelung.anzahl": 4})  # ohne FFT-Parameter kein Validator nötig
    rueck = _sim(Testuhr(), validator_vorhanden=False, rueckfall_direkt=True)
    rueck.lade_einstellungen(_set(tmp_path))
    rueck.setze_parameter({"fft.linien": 800})
    assert rueck.lies_parameter(["fft.linien"]) == {"fft.linien": 800}


def test_unbekannte_einstellungsdatei(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    with pytest.raises(GeraeteFehler, match="unbekannt"):
        sim.lade_einstellungen(str(tmp_path / "fehlt.set"))


@pytest.mark.parametrize("art", ["nur_lesen", "trockenlauf"])
def test_betriebsart_wird_durchgesetzt(tmp_path: Path, art: str) -> None:
    sim = _sim(Testuhr(), betriebsart=art)
    with pytest.raises(VerweigertFehler):
        sim.setze_messfreigabe(True)
    with pytest.raises(VerweigertFehler, match="starte_scan"):
        sim.starte_scan(str(tmp_path / "x.svd"))
    if art == "nur_lesen":
        aufrufe: tuple[Callable[[], None], ...] = (
            lambda: sim.lade_einstellungen(_set(tmp_path)),
            lambda: sim.setze_parameter({"fft.linien": 800}),
            lambda: sim.speichere_einstellungen(str(tmp_path / "e.set")),
        )
        for aufruf in aufrufe:
            with pytest.raises(VerweigertFehler):
                aufruf()
    else:
        sim.lade_einstellungen(_set(tmp_path))
        sim.speichere_einstellungen(str(tmp_path / "e.set"))
        with pytest.raises(VerweigertFehler, match="existiert"):
            sim.speichere_einstellungen(str(tmp_path / "e.set"))
    sim.setze_messfreigabe(False)
    assert sim.stoppe() is False


def test_scan_ablauf_datei_und_zustaende(tmp_path: Path) -> None:
    uhr = Testuhr()
    sim = _sim(uhr, punkte_anzahl=4, punktdauer_s=2.0)
    ziel = str(tmp_path / "m.svd")
    with pytest.raises(VerweigertFehler, match="Messfreigabe"):
        sim.starte_scan(ziel)
    sim.setze_messfreigabe(True)
    with pytest.raises(VerweigertFehler, match="leer"):
        sim.starte_scan("")
    sim.lade_einstellungen(_set(tmp_path))
    sim.starte_scan(ziel)
    assert Path(ziel).read_bytes().startswith(SIMULATOR_KENNUNG)
    assert sim.zustand() is GeraeteZustand.SCANNT
    assert sim.fortschritt() is None
    with pytest.raises(GeraetNichtBereitFehler):
        sim.starte_scan(str(tmp_path / "n.svd"))
    uhr.vorstellen(8.0)
    assert sim.zustand() is GeraeteZustand.GESTOPPT
    assert sim.stoppe() is False  # natürliches Ende: No-op
    with pytest.raises(VerweigertFehler, match="existiert"):
        sim.starte_scan(ziel)


def test_stop_eigener_scan_und_ohne_scan(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    assert sim.stoppe() is False
    sim.setze_messfreigabe(True)
    sim.lade_einstellungen(_set(tmp_path))
    sim.starte_scan(str(tmp_path / "m.svd"))
    assert sim.stoppe() is True
    assert sim.zustand() is GeraeteZustand.GESTOPPT


def test_fremde_messung(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), fremde_messung=True)
    sim.setze_messfreigabe(True)
    assert sim.zustand() is GeraeteZustand.BESCHAEFTIGT
    with pytest.raises(GeraetNichtBereitFehler):
        sim.starte_scan(str(tmp_path / "m.svd"))
    assert sim.stoppe() is False  # fremden Scan nie stoppen
    sim.fremde_messung_beenden()
    assert sim.zustand() is GeraeteZustand.GESTOPPT


def test_fortschritt_und_meldungen(tmp_path: Path) -> None:
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic,
        konfiguration=SimulatorKonfiguration(fortschritt_ereignisse=True),
        drehbuch=[
            MeldungBeiPunkt(vorgang=0, nach_punkten=1, stil=16, text="eins"),
            MeldungBeiPunkt(vorgang=0, nach_punkten=3, stil=48, text="drei"),
        ],
    )
    sim.verbinde()
    sim.setze_messfreigabe(True)
    sim.lade_einstellungen(_set(tmp_path))
    sim.starte_scan(str(tmp_path / "m.svd"))
    uhr.vorstellen(1.5)
    f = sim.fortschritt()
    assert f is not None and (f.punkte_erledigt, f.punkte_gesamt) == (1, 9)
    assert [m.text for m in sim.hole_meldungen()] == ["eins"]
    assert sim.hole_meldungen() == ()
    uhr.vorstellen(5.0)
    assert [m.text for m in sim.hole_meldungen()] == ["drei"]


def test_haengender_aufruf_fuer_waechter(tmp_path: Path) -> None:
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic, drehbuch=[HaengenderAufruf(vorgang=0, methode="lade_einstellungen")]
    )
    sim.verbinde()
    assert sim.haengender_aufruf_seit_s() is None
    fertig = threading.Event()

    def laden() -> None:
        sim.lade_einstellungen(_set(tmp_path))
        fertig.set()

    thread = threading.Thread(target=laden)
    thread.start()
    for _ in range(500):
        if sim.haengender_aufruf_seit_s() is not None:
            break
        threading.Event().wait(0.01)
    uhr.vorstellen(7.0)
    dauer = sim.haengender_aufruf_seit_s()
    assert dauer is not None and dauer == pytest.approx(7.0, rel=1e-12)
    assert not fertig.is_set()
    sim.haenger_loesen()
    thread.join(5.0)
    assert fertig.is_set()
    assert sim.haengender_aufruf_seit_s() is None


def test_haengender_aufruf_mit_zeitlimit(tmp_path: Path) -> None:
    sim = Simulator(
        Testuhr().monotonic,
        drehbuch=[HaengenderAufruf(vorgang=0, methode="lade_einstellungen", max_echtzeit_s=0.01)],
    )
    sim.verbinde()
    with pytest.raises(ZeitlimitFehler):
        sim.lade_einstellungen(_set(tmp_path))


def test_aufrufprotokoll_und_trennen(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    sim.trenne()
    sim.trenne()
    assert sim.aufgerufene_methoden() == ("verbinde", "zustand", "trenne", "trenne")
    assert sim.aufrufe[0] == ("verbinde", ())
    with pytest.raises(GeraeteFehler):
        sim.lies_einstellungsstand()


def test_langsamer_aufruf_braucht_schlafen_und_vorgang_minus_eins() -> None:
    from ldv_automation.geraet.simulator import LangsamerAufruf

    with pytest.raises(ValueError, match="schlafen"):
        Simulator(
            Testuhr().monotonic,
            drehbuch=[LangsamerAufruf(vorgang=0, methode="verbinde", dauer_s=1.0)],
        )
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic,
        drehbuch=[LangsamerAufruf(vorgang=-1, methode="verbinde", dauer_s=7.0)],
        schlafen=uhr.sleep,
    )
    sim.verbinde()
    assert uhr.monotonic() == 7.0  # exakt: eine Vorstellung um 7,0 s
    with pytest.raises(ValueError, match="≥ 0"):
        Simulator(Testuhr().monotonic, drehbuch=[Haenger(vorgang=-1)])


def test_u5_generatorzustand_konfigurierbar() -> None:
    sim = Simulator(
        lambda: 0.0,
        konfiguration=SimulatorKonfiguration(
            generator_aktiv=True, generator_amplitude_v=2.0, generatoren_an=True
        ),
    )
    sim.verbinde()
    stand = sim.lies_einstellungsstand()
    assert stand.generator_aktiv is True and stand.generator_amplitude_v == 2.0
    assert stand.gruppen["generator"] == {
        "aktiv": True,
        "amplitude_v": 2.0,
        "generatoren_an": True,
    }
    standard = Simulator(lambda: 0.0)
    standard.verbinde()
    assert standard.lies_einstellungsstand().gruppen["generator"] == {
        "aktiv": False,
        "amplitude_v": 0.0,
    }


# --- Abgleichstatus (R-003a, Plan P-R003 Schritt 3) -----------------------------------------


def _ungueltig() -> AbgleichStand:
    return AbgleichStand(abgleich_3d=(Abgleich3D(index=0, gueltig=False),), anzahl_3d=1)


def test_abgleich_standard_und_protocol(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    assert isinstance(sim, Abgleichsleser)
    stand = sim.lies_abgleich()
    assert stand is SIMULATOR_ABGLEICH
    assert stand.abgleich_3d[0].gueltig is True and stand.abgleich_2d[0].gueltig is True
    assert "Testdaten" in stand.hinweis  # klar als Platzhalter gekennzeichnet
    assert sim.aufgerufene_methoden()[-1] == "lies_abgleich"


def test_abgleich_aus_konfiguration() -> None:
    sim = _sim(Testuhr(), abgleich=_ungueltig())
    assert sim.lies_abgleich() == _ungueltig()


def test_abgleich_braucht_verbindung_und_ist_in_jeder_betriebsart_lesbar() -> None:
    sim = Simulator(Testuhr().monotonic)
    with pytest.raises(GeraeteFehler, match="nicht verbunden"):
        sim.lies_abgleich()
    for art in ("nur_lesen", "trockenlauf", "messen"):
        assert _sim(Testuhr(), art).lies_abgleich().anzahl_3d == 1


def test_abgleich_wechselt_je_vorgang(tmp_path: Path) -> None:
    sim = Simulator(
        Testuhr().monotonic,
        drehbuch=[AbgleichBeiLaden(vorgang=1, stand=_ungueltig())],
    )
    sim.verbinde()
    sim.lade_einstellungen(_set(tmp_path))  # Vorgang 0
    assert sim.lies_abgleich() is SIMULATOR_ABGLEICH
    sim.lade_einstellungen(_set(tmp_path))  # Vorgang 1: veralteter Abgleich in der .set
    assert sim.lies_abgleich() == _ungueltig()
    sim.lade_einstellungen(_set(tmp_path))  # Vorgang 2: zurück auf die Konfiguration
    assert sim.lies_abgleich() is SIMULATOR_ABGLEICH


def test_abgleich_nicht_lesbar_nur_im_vorgang(tmp_path: Path) -> None:
    sim = Simulator(
        Testuhr().monotonic,
        drehbuch=[AbgleichNichtLesbar(vorgang=1, text="Infos.Alignments weg")],
    )
    sim.verbinde()
    sim.lade_einstellungen(_set(tmp_path))
    assert sim.lies_abgleich().anzahl_3d == 1
    sim.lade_einstellungen(_set(tmp_path))
    with pytest.raises(GeraeteFehler, match="Alignments weg") as fehler:
        sim.lies_abgleich()
    assert fehler.value.methode == "lies_abgleich"


def test_abgleich_haengender_aufruf(tmp_path: Path) -> None:
    sim = Simulator(
        Testuhr().monotonic,
        drehbuch=[HaengenderAufruf(vorgang=0, methode="lies_abgleich", max_echtzeit_s=0.01)],
    )
    sim.verbinde()
    sim.lade_einstellungen(_set(tmp_path))
    with pytest.raises(ZeitlimitFehler):
        sim.lies_abgleich()


def test_abgleich_langsamer_aufruf(tmp_path: Path) -> None:
    uhr = Testuhr()
    sim = Simulator(
        uhr.monotonic,
        drehbuch=[LangsamerAufruf(vorgang=0, methode="lies_abgleich", dauer_s=7.0)],
        schlafen=uhr.sleep,
    )
    sim.verbinde()
    sim.lade_einstellungen(_set(tmp_path))
    vorher = uhr.monotonic()
    sim.lies_abgleich()
    assert uhr.monotonic() - vorher == pytest.approx(7.0, rel=1e-12)


# --- BW-2: Stufen und Von/Bis ---------------------------------------------------------------


def _lade(sim: Simulator, tmp_path: Path) -> None:
    sim.lade_einstellungen(_set(tmp_path))


def _fft(sim: Simulator) -> dict[str, float]:
    gruppe = sim.lies_einstellungsstand().gruppen["fft"]
    return {k: float(v) for k, v in gruppe.items() if k.endswith("_hz") and v is not None}


def test_bw2_verbinde_meldet_stufen() -> None:
    sim = Simulator(
        Testuhr().monotonic, konfiguration=SimulatorKonfiguration(bandbreiten_hz=(1.0, 2.0))
    )
    assert sim.verbinde().bandbreiten_stufen_hz == (1.0, 2.0)


def test_bw2_stufe_setzt_von_bis(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    _lade(sim, tmp_path)
    sim.setze_parameter({"fft.bandbreite_hz": 6250.0})
    fft = _fft(sim)
    assert (fft["bandbreite_hz"], fft["start_frequenz_hz"], fft["end_frequenz_hz"]) == (
        6250.0,
        0.0,
        6250.0,
    )
    # ein neuer Ladevorgang setzt den Anfangszustand zurück
    _lade(sim, tmp_path)
    assert _fft(sim)["end_frequenz_hz"] == 3125.0


def test_bw2_ohne_von_bis_folgt_bleibt_bis(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), von_bis_folgt=False)
    _lade(sim, tmp_path)
    sim.setze_parameter({"fft.bandbreite_hz": 6250.0})
    assert _fft(sim)["end_frequenz_hz"] == 3125.0


def test_bw2_ausserhalb_ignorieren_behaelt_wert_und_bis(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), bandbreite_ausserhalb="ignorieren")
    _lade(sim, tmp_path)
    sim.setze_parameter({"fft.bandbreite_hz": 5600.0})
    fft = _fft(sim)
    assert (fft["bandbreite_hz"], fft["end_frequenz_hz"]) == (3125.0, 3125.0)


def test_bw2_ausserhalb_fehler(tmp_path: Path) -> None:
    sim = _sim(Testuhr(), bandbreite_ausserhalb="fehler")
    _lade(sim, tmp_path)
    with pytest.raises(GeraeteFehler, match="Ungültiger Wert"):
        sim.setze_parameter({"fft.bandbreite_hz": 4000.0})
    assert _fft(sim)["bandbreite_hz"] == 3125.0


def test_bw2_ausserhalb_einrasten_ist_standard(tmp_path: Path) -> None:
    sim = _sim(Testuhr())
    _lade(sim, tmp_path)
    sim.setze_parameter({"fft.bandbreite_hz": 5600.0})
    fft = _fft(sim)
    assert (fft["bandbreite_hz"], fft["end_frequenz_hz"]) == (5000.0, 5000.0)


# --- Anregung (PL-090 M8) -----------------------------------------------------------------------


def _anregungs_sim(**konf: Any) -> Simulator:
    sim = Simulator(
        Testuhr().monotonic,
        konfiguration=SimulatorKonfiguration(generatoren_an=False, **konf),
    )
    sim.verbinde()
    sim.setze_messfreigabe(True)
    return sim


def test_anregung_simulator_ohne_fenster_alles_verweigert() -> None:
    sim = _anregungs_sim()
    aufrufe: tuple[Callable[[], object], ...] = (
        lambda: sim.schreibe_generator(GeneratorSoll(amplitude_v=1.0)),
        lambda: sim.schalte_signalausgabe(True),
        lambda: sim.schalte_signalausgabe(False),
        sim.starte_dauermessung,
    )
    for aufruf in aufrufe:
        with pytest.raises(VerweigertFehler):
            aufruf()
    assert sim.lies_generator().signalausgabe_ein is False


@pytest.mark.parametrize("grenze", [None, 0.0, -1.0, float("nan"), float("inf"), True])
def test_anregung_simulator_oeffnen_ohne_gueltige_grenze_verweigert(grenze: Any) -> None:
    sim = _anregungs_sim()
    with pytest.raises(VerweigertFehler):
        sim.oeffne_anregungsfenster(grenze)
    assert sim.anregung_phase is None


def test_anregung_simulator_grenze_und_freigabe() -> None:
    sim = _anregungs_sim()
    sim.oeffne_anregungsfenster(1.0)
    with pytest.raises(VerweigertFehler):
        sim.schreibe_generator(GeneratorSoll(amplitude_v=0.8, offset_v=0.3))
    with pytest.raises(VerweigertFehler):  # keine Freigabe nach Ablehnung
        sim.schalte_signalausgabe(True)
    sim.schreibe_generator(GeneratorSoll(amplitude_v=0.7, offset_v=0.3))
    sim.schalte_signalausgabe(True)
    assert sim.anregung_phase == "ausgabe"
    with pytest.raises(VerweigertFehler):  # in AUSGABE ist nichts mehr nachstellbar
        sim.schreibe_generator(GeneratorSoll(amplitude_v=0.1))
    sim.schalte_signalausgabe(False)
    sim.schliesse_anregungsfenster()
    assert sim.anregung_phase is None


def test_anregung_simulator_fenster_bleibt_offen_solange_generator_an() -> None:
    sim = _anregungs_sim()
    sim.oeffne_anregungsfenster(1.0)
    sim.schreibe_generator(GeneratorSoll(amplitude_v=0.5))
    sim.schalte_signalausgabe(True)
    with pytest.raises(GeraeteFehler):
        sim.schliesse_anregungsfenster()
    assert sim.anregung_phase == "ausgabe"


def test_anregung_simulator_drehbuch_vorgang_minus_eins_erlaubt() -> None:
    Simulator(Testuhr().monotonic, drehbuch=[GeneratorBleibtAn(vorgang=-1)])
    with pytest.raises(ValueError, match="Vorgang"):
        Simulator(Testuhr().monotonic, drehbuch=[GeneratorBleibtAn(vorgang=-2)])
