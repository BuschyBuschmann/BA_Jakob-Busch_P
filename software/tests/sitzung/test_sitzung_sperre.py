"""Sitzung und Betriebssperre (SK-2): Halten beim Verbinden, Freigabe, Anzeige, Kennzeichnung."""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import ldv_automation.sitzung as sitzung_modul
from ldv_automation.ablauf.steuerung import DurchgangErgebnis, DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.eintraege import Messung
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.geraet.simulator import Haenger, Simulator, SimulatorKonfiguration
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Sitzung
from ldv_automation.sperre import (
    ART_OBERFLAECHE,
    ART_SKRIPT,
    Betriebssperre,
    SperreBelegt,
    SperrZustand,
)

GIT = BuildInfo(paket_version="0.1.0", git_hash="c" * 40, git_dirty=False, quelle="test")


class Fabrik:
    """Simulator je Betriebsart; ``konfiguration`` steuert z. B. ein scheiterndes Verbinden."""

    def __init__(self, uhr: Testuhr, **sim: object) -> None:
        self.uhr = uhr
        self.sim = sim
        self.erzeugt: list[Simulator] = []

    def __call__(self, art: Betriebsart) -> Messgeraet:
        geraet = Simulator(self.uhr.monotonic, betriebsart=art.value, **self.sim)  # type: ignore[arg-type]
        self.erzeugt.append(geraet)
        return geraet


def _sitzung(
    tmp_path: Path, art: str = ART_OBERFLAECHE, name: str = "s", **sim: object
) -> tuple[Sitzung, Betriebssperre]:
    uhr = Testuhr()
    wurzel = tmp_path / f"daten_{name}"
    wurzel.mkdir(exist_ok=True)
    sperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", art, "C:/m/test.py")
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr, **sim),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        betriebssperre=sperre,
    )
    s.verarbeite()
    return s, sperre


def _set(tmp_path: Path) -> str:
    pfad = tmp_path / "basis.set"
    pfad.write_bytes(b"SET")
    return str(pfad)


def test_ohne_betriebssperre_gibt_es_kein_sperrbild(tmp_path: Path) -> None:
    uhr = Testuhr()
    s = Sitzung(geraete_fabrik=Fabrik(uhr), uhr=uhr, build_info=GIT)
    assert s.zustandsbild().sperre is None
    assert s.pruefe_sperre() is None
    assert s.gib_sperre_frei() is True
    s.verbinde()
    s.verarbeite()
    assert s.zustandsbild().verbunden


def test_verbinden_nimmt_die_sperre_und_trennen_gibt_sie_frei(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path)
    bild = s.zustandsbild().sperre
    assert bild is not None and bild.zustand == "frei" and not bild.gesperrt
    s.verbinde()
    s.verarbeite()
    assert sperre.haelt and s.zustandsbild().verbunden
    bild = s.zustandsbild().sperre
    assert bild is not None and bild.zustand == "eigene" and not bild.gesperrt
    s.trenne()
    s.verarbeite()
    assert not sperre.haelt
    assert json.loads(sperre.pfad.read_text("utf-8"))["zustand"] == "frei"


def test_zweite_sitzung_wird_abgewiesen_solange_die_erste_verbunden_ist(tmp_path: Path) -> None:
    oberflaeche, _ = _sitzung(tmp_path, ART_OBERFLAECHE, "a")
    skript, _ = _sitzung(tmp_path, ART_SKRIPT, "b")
    oberflaeche.verbinde()
    oberflaeche.verarbeite()
    fremd = skript.pruefe_sperre()
    assert fremd is not None and fremd.zustand == "fremd" and fremd.gesperrt
    assert "Oberfläche ist verbunden" in fremd.text
    with pytest.raises(SperreBelegt) as fehler:
        skript.verbinde()
    assert isinstance(fehler.value, ValueError)  # die Oberfläche fängt ValueError ab
    assert not skript.zustandsbild().verbunden
    skript.verarbeite()
    assert not skript.zustandsbild().verbunden  # nichts wurde an das Gerät gesendet
    oberflaeche.trenne()
    oberflaeche.verarbeite()
    skript.verbinde()
    skript.verarbeite()
    assert skript.zustandsbild().verbunden
    gesperrt = oberflaeche.pruefe_sperre()
    assert gesperrt is not None and gesperrt.zustand == "fremd"
    assert "Skript läuft" in gesperrt.text and "C:/m/test.py" in gesperrt.text


def test_gescheitertes_verbinden_gibt_die_sperre_wieder_frei(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path, konfiguration=SimulatorKonfiguration(psv_laeuft=False))
    s.verbinde()
    s.verarbeite()
    assert not s.zustandsbild().verbunden
    assert not sperre.haelt  # sonst bliebe das Gerät ohne Verbindung für alle gesperrt


def test_sperre_bleibt_ueber_den_betriebsartwechsel_gehalten(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path, ART_SKRIPT)
    s.verbinde()
    s.verarbeite()
    fremder = Betriebssperre(sperre.pfad, ART_OBERFLAECHE)
    with s.sperre_gehalten():
        s.setze_betriebsart(Betriebsart.TROCKENLAUF)
        s.verarbeite()  # Gerät getauscht, kurz keine Verbindung
        assert not s.zustandsbild().verbunden and sperre.haelt
        with pytest.raises(SperreBelegt):
            fremder.halte()  # niemand kann sich dazwischen verbinden
        s.verbinde()
        s.verarbeite()
    assert s.zustandsbild().verbunden and sperre.haelt
    assert s.zustandsbild().betriebsart is Betriebsart.TROCKENLAUF


def test_betriebsartwechsel_ohne_halteblock_gibt_die_sperre_frei(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    s.setze_betriebsart(Betriebsart.TROCKENLAUF)
    s.verarbeite()
    assert not s.zustandsbild().verbunden and not sperre.haelt


def test_messdaten_ordner_wechsel_behaelt_die_sperre_beim_neu_verbinden(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    neu = tmp_path / "anderer_ordner"
    neu.mkdir()
    s.setze_messdaten_wurzel(neu)
    s.verarbeite()
    assert s.zustandsbild().verbunden and sperre.haelt


def test_verbunden_ohne_sperre_wird_nachgeholt(tmp_path: Path) -> None:
    """Fremdweg am Verbinden vorbei (darf nicht vorkommen): Sperre wird nachträglich genommen."""
    s, sperre = _sitzung(tmp_path)
    s.steuerung.verbinde()  # umgeht Sitzung.verbinde
    s.verarbeite()
    assert s.zustandsbild().verbunden and sperre.haelt


def test_verbunden_ohne_sperre_und_sperre_fremd_trennt_die_verbindung(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path)
    fremder = Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py")
    fremder.halte()
    s.steuerung.verbinde()
    s.verarbeite()  # Nachholen scheitert: fail-closed trennen
    s.verarbeite()
    assert not s.zustandsbild().verbunden and not sperre.haelt
    arten = [e.art for e in s.hole_ereignisse()]
    assert "sperre_verloren" in arten


def test_geraet_unklar_haelt_die_sperre_auch_nach_dem_trennen(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path, ART_SKRIPT, drehbuch=[Haenger(vorgang=0, stop_wirkt=False)])
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=_set(tmp_path), zeitlimit_s=1.0))
    s.starte("x")
    s.verarbeite()
    assert s.zustandsbild().durchgang is DurchgangZustand.GERAET_UNKLAR
    assert sperre.haelt
    s.trenne()
    s.verarbeite()
    assert s.zustandsbild().ergebnis is DurchgangErgebnis.GERAET_UNKLAR
    assert sperre.haelt  # PSV-Zustand unklar: fail-closed
    assert s.gib_sperre_frei() is False and sperre.haelt
    # Prozessende simuliert: Dateisperre weg, Inhalt bleibt "gehalten" -> verwaist
    import os

    assert sperre._fd is not None
    os.close(sperre._fd)
    anderer = Betriebssperre(sperre.pfad, ART_OBERFLAECHE)
    assert anderer.pruefe().zustand is SperrZustand.VERWAIST


def test_gib_sperre_frei_gibt_auch_im_verbundenen_zustand_frei(tmp_path: Path) -> None:
    s, sperre = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    assert s.gib_sperre_frei() is True
    assert not sperre.haelt


def test_fremde_sperre_wird_im_zustandsbild_hoechstens_alle_halbe_sekunde_gelesen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s, sperre = _sitzung(tmp_path)
    uhrzeit = [time.monotonic() + 10.0]
    monkeypatch.setattr(sitzung_modul, "time", SimpleNamespace(monotonic=lambda: uhrzeit[0]))
    erstes = s.zustandsbild().sperre
    assert erstes is not None and erstes.zustand == "frei"
    fremder = Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py")
    fremder.halte()
    bild = s.zustandsbild().sperre
    assert bild is not None and bild.zustand == "frei"  # noch im Prüftakt
    uhrzeit[0] += sitzung_modul.SPERRE_PRUEFTAKT_S
    bild = s.zustandsbild().sperre
    assert bild is not None and bild.zustand == "fremd" and bild.gesperrt
    fremder.gib_frei()
    pruef = s.pruefe_sperre()  # sofortige Prüfung
    assert pruef is not None and pruef.zustand == "frei"


# --- Kennzeichnung der Herkunft (R-080, Schema 3) -----------------------------------------------


def _durchgang(tmp_path: Path, **start: object) -> tuple[Sitzung, Path]:
    s, _ = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=_set(tmp_path)))
    s.starte("x", **start)  # type: ignore[arg-type]
    s.verarbeite()
    bild = s.zustandsbild()
    assert bild.ergebnis is DurchgangErgebnis.VOLLSTAENDIG
    assert bild.durchgangsordner is not None
    return s, Path(bild.durchgangsordner)


def _start_ereignis(ordner: Path) -> dict[str, object]:
    zeilen = (ordner / "durchgang.ereignisse.jsonl").read_text("utf-8").splitlines()
    return next(e for e in map(json.loads, zeilen) if e["art"] == "durchgang_start")


def test_start_aus_der_oberflaeche_ist_standard(tmp_path: Path) -> None:
    _, ordner = _durchgang(tmp_path)
    start = _start_ereignis(ordner)
    assert start["quelle"] == "oberflaeche" and start["skript"] is None
    protokoll = json.loads(next(ordner.glob("*.protokoll.json")).read_text("utf-8"))
    assert protokoll["schema_version"] == 4
    assert protokoll["quelle"] == "oberflaeche" and protokoll["skript"] is None


def test_start_aus_dem_skript_traegt_pfad_und_pruefsumme(tmp_path: Path) -> None:
    angabe = {"pfad": "C:/m/skript.py", "sha256": "ab" * 32, "grund": None}
    _, ordner = _durchgang(tmp_path, quelle="skript", skript=angabe)
    start = _start_ereignis(ordner)
    assert start["quelle"] == "skript" and start["skript"] == angabe
    protokoll = json.loads(next(ordner.glob("*.protokoll.json")).read_text("utf-8"))
    assert protokoll["quelle"] == "skript" and protokoll["skript"] == angabe


@pytest.mark.parametrize(
    ("start", "text"),
    [
        ({"quelle": "jemand"}, "unbekannte Quelle"),
        ({"quelle": "skript"}, "Skriptangaben"),
        ({"quelle": "oberflaeche", "skript": {"pfad": "x"}}, "Skriptangaben"),
    ],
)
def test_quelle_und_skript_muessen_zusammenpassen(
    tmp_path: Path, start: dict[str, object], text: str
) -> None:
    s, _ = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=_set(tmp_path)))
    with pytest.raises(ValueError, match=text):
        s.starte("x", **start)  # type: ignore[arg-type]
    assert s.zustandsbild().durchgang is DurchgangZustand.BEREIT


def test_durchgangsauftrag_prueft_quelle_und_skript() -> None:
    from ldv_automation.ablauf.steuerung import DurchgangsAuftrag

    def auftrag(**kw: object) -> DurchgangsAuftrag:
        return DurchgangsAuftrag(
            name="x",
            messdaten_wurzel=Path("/m"),
            betriebsart="simulator",
            trockenlauf=False,
            messfreigabe=False,
            **kw,  # type: ignore[arg-type]
        )

    with pytest.raises(ValueError, match="Quelle"):
        auftrag(quelle="x")
    with pytest.raises(ValueError, match="Skriptangaben"):
        auftrag(quelle="skript")
    assert auftrag().quelle == "oberflaeche"


# --- Sperre nur für die echte PSV (Nutzerentscheidung 2026-12-01) -----------------------------


def _sitzung_psv(tmp_path: Path, name: str = "s") -> tuple[Sitzung, Betriebssperre]:
    """Sitzung, in der nur TROCKENLAUF/NUR_LESEN/MESSEN die Sperre brauchen (wie mit ``--psv``)."""
    uhr = Testuhr()
    wurzel = tmp_path / f"daten_{name}"
    wurzel.mkdir(exist_ok=True)
    sperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        betriebssperre=sperre,
        sperre_pflicht=lambda art: art is not Betriebsart.SIMULATOR,
    )
    s.verarbeite()
    return s, sperre


def test_simulator_nimmt_und_prueft_die_sperre_nicht(tmp_path: Path) -> None:
    s, sperre = _sitzung_psv(tmp_path)
    fremder = Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py")
    fremder.halte()  # ein Skript ist mit der echten PSV verbunden
    bild = s.pruefe_sperre()
    assert bild is not None and bild.zustand == "frei" and not bild.gesperrt
    assert "Simulator" in bild.text
    s.verbinde()
    s.verarbeite()
    assert s.zustandsbild().verbunden and not sperre.haelt


def test_wechsel_vom_simulator_zur_psv_nimmt_die_sperre_oder_lehnt_ab(tmp_path: Path) -> None:
    s, sperre = _sitzung_psv(tmp_path)
    s.verbinde()
    s.verarbeite()
    fremder = Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py")
    fremder.halte()
    with pytest.raises(SperreBelegt):  # Wechsel zur PSV abgelehnt, solange fremd gehalten
        s.setze_betriebsart(Betriebsart.TROCKENLAUF)
    assert s.betriebsart is Betriebsart.SIMULATOR and s.zustandsbild().verbunden
    # verwaist: ebenfalls abgelehnt
    fd = fremder._fd
    assert fd is not None
    import os

    fremder._fd = None
    os.close(fd)
    with pytest.raises(SperreBelegt) as fehler:
        s.setze_betriebsart(Betriebsart.NUR_LESEN)
    assert fehler.value.stand.zustand is SperrZustand.VERWAIST
    Betriebssperre(sperre.pfad, ART_OBERFLAECHE).hebe_verwaiste_auf()
    # frei: Wechsel geht, Verbinden nimmt die Sperre, Rückwechsel gibt sie frei
    s.setze_betriebsart(Betriebsart.TROCKENLAUF)
    s.verarbeite()
    assert not sperre.haelt
    s.verbinde()
    s.verarbeite()
    assert sperre.haelt and s.zustandsbild().verbunden
    s.setze_betriebsart(Betriebsart.SIMULATOR)
    s.verarbeite()
    assert not sperre.haelt


def test_psv_verbinden_scheitert_bei_fremder_sperre_fail_closed(tmp_path: Path) -> None:
    s, sperre = _sitzung_psv(tmp_path)
    s.setze_betriebsart(Betriebsart.TROCKENLAUF)
    s.verarbeite()
    Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py").halte()
    with pytest.raises(SperreBelegt):
        s.verbinde()
    assert not s.zustandsbild().verbunden
    bild = s.pruefe_sperre()
    assert bild is not None and bild.zustand == "fremd" and bild.gesperrt


def test_braucht_sperre_nur_fuer_com_betriebsarten_mit_psv() -> None:
    from ldv_automation.zusammenbau import braucht_sperre

    for art in Betriebsart:
        assert braucht_sperre(False, art) is False  # Simulator-Betrieb: nie
    assert braucht_sperre(True, Betriebsart.SIMULATOR) is False  # auch mit --psv
    for art in (Betriebsart.NUR_LESEN, Betriebsart.TROCKENLAUF, Betriebsart.MESSEN):
        assert braucht_sperre(True, art) is True


def test_m4_verbinde_setzt_den_merker_vor_dem_nehmen_und_raeumt_den_fehlerpfad_auf(
    tmp_path: Path,
) -> None:
    s, sperre = _sitzung(tmp_path)
    fremder = Betriebssperre(sperre.pfad, ART_SKRIPT, "x.py")
    fremder.halte()
    with pytest.raises(SperreBelegt):
        s.verbinde()
    assert s._bs_verbinden_offen is False and not sperre.haelt  # sauber zurückgesetzt
    fremder.gib_frei()
    s.verbinde()
    s.verarbeite()
    assert s._bs_verbinden_offen is False and s.zustandsbild().verbunden and sperre.haelt


def test_nit_merker_bleibt_nach_simulator_verbindung_nicht_haengen(tmp_path: Path) -> None:
    uhr = Testuhr()
    sperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    s = Sitzung(
        geraete_fabrik=Fabrik(uhr),
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        betriebssperre=sperre,
        sperre_pflicht=lambda _art: False,  # Simulator: keine Sperre
    )
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    assert s.zustandsbild().verbunden and s._bs_verbinden_offen is False
    assert not sperre.haelt


def test_sk5_start_ohne_wartende_messung_in_der_sitzung(tmp_path: Path) -> None:
    s, _ = _sitzung(tmp_path)
    s.verbinde()
    s.verarbeite()
    with pytest.raises(ValueError, match="keine wartende Messung"):
        s.starte("x")


def test_zustandsbild_traegt_abgleich_warnung_bis_zum_naechsten_durchgang() -> None:
    """R-003b (A7): Warnung im Zustandsbild, vom Start eines neuen Durchgangs gelöscht."""
    from ldv_automation.ablauf.steuerung import AblaufEreignis

    uhr = Testuhr()
    s = Sitzung(geraete_fabrik=Fabrik(uhr), uhr=uhr, build_info=GIT)
    assert s.zustandsbild().abgleich_warnung is None
    s._bei_ablauf(AblaufEreignis(art="abgleich_warnung", text="Abgleich nicht bestanden: x"))
    assert s.zustandsbild().abgleich_warnung == "Abgleich nicht bestanden: x"
    s._bei_ablauf(AblaufEreignis(art="durchgang_start", text="Start"))
    assert s.zustandsbild().abgleich_warnung is None


# --- KORR-SKRIPT M3: Sperre nach GERAET_UNKLAR überdauert Gerätetausch (Entscheid 2026-12-24) ---


def _unklar(tmp_path: Path, **konfiguration: object) -> tuple[Sitzung, Betriebssperre, Fabrik]:
    """Sitzung mit unklarem Gerät; das nächste Gerät ist fehlerfrei."""
    uhr = Testuhr()
    fabrik = Fabrik(uhr, drehbuch=[Haenger(vorgang=0, stop_wirkt=False)])
    sperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    wurzel = tmp_path / "daten"
    wurzel.mkdir()
    s = Sitzung(
        geraete_fabrik=fabrik,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=wurzel,
        betriebssperre=sperre,
    )
    s.verbinde()
    s.verarbeite()
    s.einfuegen(0, Messung(name="M1", einstellungsdatei=_set(tmp_path), zeitlimit_s=1.0))
    s.starte("x")
    s.verarbeite()
    assert s.zustandsbild().durchgang is DurchgangZustand.GERAET_UNKLAR and sperre.haelt
    fabrik.sim = {"konfiguration": SimulatorKonfiguration(**konfiguration)}  # type: ignore[arg-type]
    return s, sperre, fabrik


def test_sperre_bleibt_nach_betriebsartwechsel_bis_gestoppt_und_aus_gelesen(
    tmp_path: Path,
) -> None:
    s, sperre, _ = _unklar(tmp_path, generatoren_an=False)
    s.setze_betriebsart(Betriebsart.NUR_LESEN)
    s.verarbeite()
    assert not s.steuerung.momentaufnahme().geraet_verloren
    assert sperre.haelt and s.gib_sperre_frei() is False and sperre.haelt
    assert any("Betriebssperre bleibt" in e.text for e in s.hole_ereignisse())
    assert s.zustandsbild().sperre_ungeklaert  # die Oberfläche warnt damit beim Schließen
    s.verbinde()  # liest „gestoppt“ und „Generator aus“
    s.verarbeite()
    assert s.zustandsbild().verbunden and sperre.haelt
    assert not s.zustandsbild().sperre_ungeklaert  # geklärt: nichts mehr zu warnen
    s.trenne()
    s.verarbeite()
    assert not sperre.haelt


@pytest.mark.parametrize("an", [True, None])
def test_sperre_bleibt_wenn_der_generator_nicht_als_aus_gelesen_ist(
    tmp_path: Path, an: bool | None
) -> None:
    s, sperre, fabrik = _unklar(tmp_path, generatoren_an=an)
    s.trenne()
    s.verarbeite()
    s.verbinde()  # tauscht das verlorene Gerät und verbindet neu
    s.verarbeite()
    assert s.zustandsbild().verbunden
    s.trenne()
    s.verarbeite()
    assert sperre.haelt and s.gib_sperre_frei() is False
    # Generator am Gerät abgeschaltet, dann Zurücklesen in derselben Sitzung: jetzt bestätigt
    s.verbinde()
    s.verarbeite()
    fabrik.erzeugt[-1]._modell.werte["generator.signalausgabe_ein"] = False
    s.lies_geraete_einstellungen()
    s.verarbeite()
    s.trenne()
    s.verarbeite()
    assert not sperre.haelt


def test_simulator_bestaetigt_die_echte_psv_nie(tmp_path: Path) -> None:
    """Nach dem Wechsel in den Simulator liest „aus“ nur der Simulator: Sperre bleibt."""
    uhr = Testuhr()
    fabrik = Fabrik(uhr, drehbuch=[Haenger(vorgang=0, stop_wirkt=False)])
    sperre = Betriebssperre(tmp_path / "sperre" / "betrieb.sperre", ART_OBERFLAECHE)
    (tmp_path / "daten").mkdir()
    s = Sitzung(
        geraete_fabrik=fabrik,
        betriebsart=Betriebsart.MESSEN,
        messen_start=True,
        uhr=uhr,
        build_info=GIT,
        messdaten_wurzel=tmp_path / "daten",
        betriebssperre=sperre,
        sperre_pflicht=lambda art: art is not Betriebsart.SIMULATOR,
    )
    s.verbinde()
    s.verarbeite()
    s.steuerung._geraet_unklar(None, "Test: Gerät unklar")
    fabrik.sim = {"konfiguration": SimulatorKonfiguration(generatoren_an=False)}
    s.setze_betriebsart(Betriebsart.SIMULATOR)
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    assert s.zustandsbild().verbunden
    s.trenne()
    s.verarbeite()
    assert sperre.haelt and s.gib_sperre_frei() is False
    # zurück zur echten PSV, dort „gestoppt“ und „aus“ gelesen
    s.setze_betriebsart(Betriebsart.NUR_LESEN)
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    s.trenne()
    s.verarbeite()
    assert not sperre.haelt


# --- KORR-SKRIPT-2 (Re-Review #5, #7, #10) ---


def test_sperre_bleibt_solange_die_psv_nicht_als_gestoppt_gelesen_ist(tmp_path: Path) -> None:
    s, sperre, fabrik = _unklar(tmp_path, generatoren_an=False, fremde_messung=True)
    s.steuerung._generator_unbestaetigt = True
    s.trenne()
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    assert s.zustandsbild().verbunden
    s.trenne()
    s.verarbeite()
    assert sperre.haelt and s.gib_sperre_frei() is False
    assert s.steuerung.generator_unbestaetigt
    fabrik.sim = {"konfiguration": SimulatorKonfiguration(generatoren_an=False)}
    s.setze_betriebsart(Betriebsart.NUR_LESEN)
    s.verarbeite()
    s.verbinde()
    s.verarbeite()
    assert not s.steuerung.generator_unbestaetigt  # zusammen mit dem Merker der Sperre geklärt
    s.trenne()
    s.verarbeite()
    assert not sperre.haelt


def test_sperre_wertet_betriebsart_und_verlust_aus_derselben_momentaufnahme(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ein Tausch zwischen zwei Lesungen darf den Verlust der echten PSV nicht verschlucken."""
    s, _ = _sitzung_psv(tmp_path)
    s.setze_betriebsart(Betriebsart.NUR_LESEN)
    s.verarbeite()
    original = s.steuerung.momentaufnahme

    def dann_getauscht() -> object:
        s.steuerung._betriebsart = Betriebsart.NUR_LESEN.value
        s.steuerung._geraet_verloren = True
        stand = original()
        s.steuerung._betriebsart = Betriebsart.SIMULATOR.value
        return stand

    monkeypatch.setattr(s.steuerung, "momentaufnahme", dann_getauscht)
    s._pflege_sperre()
    assert s._bs_ungeklaert
