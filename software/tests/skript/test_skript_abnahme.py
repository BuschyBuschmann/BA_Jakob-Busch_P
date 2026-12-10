"""R-080 Abnahme: Ein Skript legt gegen den Simulator eine Warteschlange an, ändert einen Wert und
startet einen Trockenlauf (SK-2)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from skript_hilfen import (
    SKRIPT_INHALT,
    an_sync,
    messdaten,
    oeffne_sync,
    set_datei,
    sperrdatei,
)

from ldv_automation import skript
from ldv_automation.ablauf.steuerung import DurchgangErgebnis, DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.parameter import KATALOG
from ldv_automation.konfig import KonfigFehler, MessrechnerKonfig
from ldv_automation.sitzung import Betriebsart
from ldv_automation.skript import (
    EintragRef,
    MessungRef,
    PausenPolitik,
    PausenpunktRef,
    Politik,
    SkriptFehler,
)

KONFIG_BEISPIEL = (
    Path(skript.__file__).resolve().parents[2] / "konfig" / "beispiel_messrechner.json"
)


def test_r080_skript_legt_warteschlange_an_aendert_wert_und_startet_trockenlauf(
    tmp_path: Path,
) -> None:
    sha = hashlib.sha256(SKRIPT_INHALT.encode("utf-8")).hexdigest()
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        m1 = s.messung("Platte_Mitte", set_datei(tmp_path), parameter={"fft.linien": 800})
        s.pausenpunkt("Sensorkopf umsetzen")
        m2 = s.messung("Platte_Rand", set_datei(tmp_path))
        s.setze_parameter(m1, fft__bandbreite_hz=3125.0)  # Wert einer Messung ändern
        s.setze_parameter("Platte_Rand", **{"mittelung.anzahl": 5})
        assert isinstance(m1, MessungRef) and isinstance(m2, EintragRef)
        bericht = s.trockenlauf(politik=Politik(pausenpunkt=PausenPolitik.BESTAETIGEN))
    assert bericht.ergebnis is DurchgangErgebnis.VOLLSTAENDIG and bericht.vollstaendig
    assert dict(bericht.zusammenfassung) == {"fertig": 2}
    assert bericht.messdateien == ()  # Trockenlauf: keine Messdatei
    assert len(bericht.messprotokolle) == 2 and bericht.ordner is not None
    p1, p2 = bericht.lese_messprotokolle()
    # geänderter Parameter steht im Protokoll (Soll und Ist)
    zeilen = {z["schluessel"]: z for z in p1["geaenderte_parameter"]}  # type: ignore[attr-defined]
    assert zeilen["fft.bandbreite_hz"]["soll"] == 3125.0
    assert zeilen["fft.linien"]["soll"] == 800
    assert {z["schluessel"] for z in p2["geaenderte_parameter"]} == {"mittelung.anzahl"}  # type: ignore[attr-defined]
    for p in (p1, p2):
        assert p["schema_version"] == 4 and p["status"] == "trockenlauf"
        assert p["quelle"] == "skript"
        assert p["skript"] == {
            "pfad": str(tmp_path / "mein_skript.py"),
            "sha256": sha,
            "grund": None,
        }
    assert p1["name"] == "Platte_Mitte" and p2["name"] == "Platte_Rand"


def test_ereignisprotokoll_traegt_quelle_skript(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        s.messung("M1", set_datei(tmp_path))
        bericht = s.trockenlauf()
    assert bericht.ordner is not None
    zeilen = (bericht.ordner / "durchgang.ereignisse.jsonl").read_text("utf-8").splitlines()
    start = next(e for e in map(json.loads, zeilen) if e["art"] == "durchgang_start")
    assert start["quelle"] == "skript"
    assert start["skript"]["pfad"] == str(tmp_path / "mein_skript.py")


def test_trockenlauf_wechselt_die_betriebsart_und_messen_wechselt_zurueck(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:  # Standard: SIMULATOR
        s.messung("M1", set_datei(tmp_path))
        trocken = s.trockenlauf()
        assert s.sitzung.betriebsart is Betriebsart.TROCKENLAUF
        assert trocken.messdateien == ()
        s.zuruecksetzen()
        messung = s.messen()
        assert s.sitzung.zustandsbild().betriebsart is Betriebsart.SIMULATOR
        assert len(messung.messdateien) == 1
        assert messung.lese_messprotokolle()[0]["status"] == "fertig"
        assert messung.lese_messprotokolle()[0]["quelle"] == "skript"


def test_parameter_gueltigkeit_und_zusammenfuehren(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        m = s.messung("M1", set_datei(tmp_path), parameter={"fft.linien": 800})
        s.setze_parameter(m, fft__bandbreite_hz=3125.0)  # führt mit dem vorhandenen Wert zusammen
        assert dict(s.eintraege()[0].parameter) == {"fft.linien": 800, "fft.bandbreite_hz": 3125.0}
        s.setze_parameter(m, **{"fft.linien": 1600})  # Wörterbuch-Schreibweise überschreibt
        assert dict(s.eintraege()[0].parameter) == {"fft.linien": 1600, "fft.bandbreite_hz": 3125.0}
        with pytest.raises(ValueError, match=r"mittelung\.anzahl"):
            s.setze_parameter(m, mittelung__anzahl=2)  # unter dem Katalogminimum 3
        with pytest.raises(ValueError, match="bool"):
            s.setze_parameter(m, fft__linien=True)
        with pytest.raises(ValueError, match="nbekannt"):
            s.setze_parameter(m, nicht__im__katalog=1)
        assert dict(s.eintraege()[0].parameter) == {"fft.linien": 1600, "fft.bandbreite_hz": 3125.0}
        with pytest.raises(ValueError, match="keine Werte"):
            s.setze_parameter(m)
        s.entferne_parameter(m, "fft.bandbreite_hz")
        assert dict(s.eintraege()[0].parameter) == {"fft.linien": 1600}
        with pytest.raises(KeyError, match=r"fft\.bandbreite_hz"):
            s.entferne_parameter(m, "fft.bandbreite_hz")
        with pytest.raises(ValueError, match="keine Schlüssel"):
            s.entferne_parameter(m)
        assert s.parameter is KATALOG and "fft.linien" in s.parameter


def test_namensaufloesung_eindeutig_mehrdeutig_unbekannt(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        a = s.messung("A", set_datei(tmp_path))
        s.messung("Doppelt", set_datei(tmp_path))
        s.messung("Doppelt", set_datei(tmp_path))
        s.setze_parameter("A", fft__linien=800)  # Name
        s.setze_parameter(a.id, fft__linien=801)  # UUID
        s.setze_parameter(a, fft__linien=802)  # Verweis
        assert s.eintraege()[0].parameter["fft.linien"] == 802
        with pytest.raises(SkriptFehler, match="mehrdeutig"):
            s.setze_parameter("Doppelt", fft__linien=800)
        with pytest.raises(KeyError, match="Nicht da"):
            s.setze_parameter("Nicht da", fft__linien=800)
        with pytest.raises(KeyError):
            s.setze_parameter(uuid4(), fft__linien=800)
        with pytest.raises(TypeError, match="Verweis, UUID oder Name"):
            s.setze_parameter(3.5, fft__linien=800)  # type: ignore[arg-type]
        assert isinstance(a.id, UUID)


def test_pausenpunkt_ist_keine_messung_fuer_parameteraenderungen(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        p = s.pausenpunkt("Umsetzen")
        assert isinstance(p, PausenpunktRef) and p.text == "Umsetzen"
        with pytest.raises(SkriptFehler, match="Pausenpunkt"):
            s.setze_parameter(p, fft__linien=800)


def test_zeitlimit_entfernen_verschieben_position(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path) as s:
        a = s.messung("A", set_datei(tmp_path), zeitlimit_s=30, notiz="erste")
        b = s.messung("B", set_datei(tmp_path))
        c = s.messung("C", set_datei(tmp_path), position=0)
        assert [e.name for e in s.eintraege()] == ["C", "A", "B"]
        s.setze_zeitlimit(b, 120.0)
        assert s.eintraege()[2].zeitlimit_s == 120.0
        s.setze_zeitlimit("B", None)
        assert s.eintraege()[2].zeitlimit_s is None
        s.verschiebe(c, 2)
        assert [e.name for e in s.eintraege()] == ["A", "B", "C"]
        s.entferne("B")
        assert [e.name for e in s.eintraege()] == ["A", "C"]
        assert s.eintraege()[0].zeitlimit_s == 30.0 and s.eintraege()[0].notiz == "erste"
        with pytest.raises(IndexError):
            s.messung("D", set_datei(tmp_path), position=99)
        with pytest.raises(ValueError, match="Name"):
            s.messung("  ", set_datei(tmp_path))
        assert a.name == "A"


def test_geaenderte_eintraege_nach_dem_lauf_sind_gesperrt(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path, betriebsart=Betriebsart.TROCKENLAUF) as s:
        m = s.messung("M1", set_datei(tmp_path))
        s.trockenlauf()
        with pytest.raises(ValueError, match="WARTEND"):
            s.setze_parameter(m, fft__linien=800)  # Eintrag ist bereits gelaufen


def test_datei_uebergabe_skript_speichert_oberflaeche_laedt(tmp_path: Path) -> None:
    """Variante C: Die aus dem Skript gespeicherte Datei lädt die Sitzung der Oberfläche."""
    from skript_hilfen import GIT, Fabrik

    from ldv_automation.sitzung import Sitzung

    datei = tmp_path / "ws" / "meine.warteschlange.json"
    datei.parent.mkdir()
    with oeffne_sync(tmp_path) as s:
        s.messung("Platte", set_datei(tmp_path), parameter={"fft.linien": 800}, zeitlimit_s=90)
        s.pausenpunkt("Umsetzen")
        s.speichere(datei)
        with pytest.raises(FileExistsError):
            s.speichere(datei)
        s.speichere(datei, ueberschreiben=True)
        anzeige = [(e.art, e.name or e.text) for e in s.eintraege()]
    uhr = Testuhr()
    oberflaeche = Sitzung(geraete_fabrik=Fabrik(uhr), uhr=uhr, build_info=GIT)
    oberflaeche.verarbeite()
    warnungen = oberflaeche.lade_warteschlange(datei)
    assert warnungen == ()
    bild = oberflaeche.zustandsbild().eintraege
    assert [(e.art, e.name or e.text) for e in bild] == anzeige
    assert dict(bild[0].parameter) == {"fft.linien": 800} and bild[0].zeitlimit_s == 90.0
    # und umgekehrt: das Skript lädt eine Datei
    with oeffne_sync(tmp_path / "zweites") as s2:
        assert s2.lade(datei) == ()
        assert [(e.art, e.name or e.text) for e in s2.eintraege()] == anzeige


def test_oeffne_prueft_die_argumente(tmp_path: Path) -> None:
    daten = messdaten(tmp_path)
    with pytest.raises(ValueError, match="genau eines"):
        skript.oeffne(messdaten=daten, simulator=True, psv=True)
    with pytest.raises(ValueError, match="genau eines"):
        skript.oeffne(messdaten=daten, simulator=False, psv=False)
    with pytest.raises(ValueError, match="Messdaten-Ordner ungeeignet"):
        skript.oeffne(messdaten=tmp_path / "gibt_es_nicht", sperrdatei=sperrdatei(tmp_path))
    with pytest.raises(KonfigFehler):
        skript.oeffne(messdaten=daten, konfig=tmp_path / "fehlt.json")
    with pytest.raises(ValueError, match="MESSEN"):
        skript.oeffne(
            messdaten=daten, betriebsart=Betriebsart.MESSEN, sperrdatei=sperrdatei(tmp_path)
        )
    assert simulator_standard(tmp_path)


def test_oeffne_psv_verlangt_ausdruecklich_eine_betriebsart(tmp_path: Path) -> None:
    daten = messdaten(tmp_path)
    with pytest.raises(ValueError, match="bei psv=True muss betriebsart angegeben werden") as f:
        skript.oeffne(messdaten=daten, psv=True, sperrdatei=sperrdatei(tmp_path))
    assert "NUR_LESEN" in str(f.value)
    with pytest.raises(ValueError, match="betriebsart angegeben"):
        skript.oeffne(messdaten=daten, simulator=False, psv=True, sperrdatei=sperrdatei(tmp_path))
    # ausdrücklich angegeben: erlaubt (auch SIMULATOR, wie bisher)
    for art in (Betriebsart.NUR_LESEN, Betriebsart.TROCKENLAUF, Betriebsart.SIMULATOR):
        s = skript.oeffne(
            messdaten=daten, psv=True, betriebsart=art, sperrdatei=sperrdatei(tmp_path)
        )
        assert s._echtes_geraet and s.sitzung.betriebsart is art
    # Simulator: Standard bleibt SIMULATOR, auch mit simulator=True ausdrücklich
    for kwargs in ({}, {"simulator": True}):
        s = skript.oeffne(messdaten=daten, sperrdatei=sperrdatei(tmp_path), **kwargs)  # type: ignore[arg-type]
        assert not s._echtes_geraet and s.sitzung.betriebsart is Betriebsart.SIMULATOR


def simulator_standard(tmp_path: Path) -> bool:
    """``psv=True`` ohne Angabe von ``simulator`` heißt: nicht der Simulator."""
    s = skript.oeffne(
        messdaten=messdaten(tmp_path),
        psv=True,
        betriebsart=Betriebsart.NUR_LESEN,
        sperrdatei=sperrdatei(tmp_path),
    )
    return s._echtes_geraet


def test_konfiguration_aus_datei_und_objekt(tmp_path: Path) -> None:
    with oeffne_sync(tmp_path, konfig=KONFIG_BEISPIEL, betriebsart=Betriebsart.TROCKENLAUF) as s:
        s.messung("M1", set_datei(tmp_path))
        bericht = s.trockenlauf()
        info = bericht.bild.konfiguration
    assert info is not None and info["pfad"] == str(KONFIG_BEISPIEL)
    protokoll = bericht.lese_messprotokolle()[0]
    assert protokoll["konfiguration"] == info
    with oeffne_sync(tmp_path / "b", konfig=MessrechnerKonfig(standard_zeitlimit_s=123.0)) as s2:
        assert s2.sitzung.zustandsbild().standard_zeitlimit_s == 123.0


def test_ermittle_skript_pfad_pruefsumme_und_gruende(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    datei = tmp_path / "x.py"
    datei.write_text("x = 1\n", encoding="utf-8")
    angabe = skript.ermittle_skript(datei)
    assert angabe == {
        "pfad": str(datei),
        "sha256": hashlib.sha256(b"x = 1\n").hexdigest(),
        "grund": None,
    }
    fehlt = skript.ermittle_skript(tmp_path / "gibt_es_nicht.py")
    assert fehlt["pfad"] == str(tmp_path / "gibt_es_nicht.py")
    assert fehlt["sha256"] is None and "nicht lesbar" in str(fehlt["grund"])
    # ohne Angabe: __main__.__file__, sonst sys.argv[0], sonst null mit Grund
    import sys
    import types

    haupt = types.ModuleType("__main__")
    haupt.__file__ = str(datei)
    monkeypatch.setitem(sys.modules, "__main__", haupt)
    assert skript.ermittle_skript()["pfad"] == str(datei)
    del haupt.__file__
    monkeypatch.setattr(sys, "argv", [str(datei)])
    assert skript.ermittle_skript()["pfad"] == str(datei)
    monkeypatch.setattr(sys, "argv", ["-c"])
    ohne = skript.ermittle_skript()
    assert ohne["pfad"] is None and ohne["sha256"] is None and "interaktive" in str(ohne["grund"])
    monkeypatch.setattr(sys, "argv", [])
    assert skript.ermittle_skript()["pfad"] is None


def test_an_hat_standardmaessig_kein_messen_ausser_beim_simulator(tmp_path: Path) -> None:
    huelle, sitzung, _ = an_sync(tmp_path, simulator=False)
    with pytest.raises(skript.MessenGesperrt):
        huelle.starte_messung()
    huelle2, _, _ = an_sync(tmp_path / "z", simulator=True)
    assert huelle2._echtes_geraet is False
    assert sitzung.zustandsbild().durchgang is DurchgangZustand.BEREIT


def test_warten_auf_einen_zustand_endet_mit_timeout_im_thread_modus(tmp_path: Path) -> None:
    from skript_hilfen import GIT, Fabrik

    from ldv_automation.sitzung import Sitzung

    sitzung = Sitzung(geraete_fabrik=Fabrik(), build_info=GIT)
    huelle = skript.an(sitzung)  # Threads gehören jemand anderem; nichts treibt die Sitzung
    with pytest.raises(skript.SkriptTimeout, match=r"Test: nach 0\.05 s nicht erreicht"):
        huelle._warte_bis(lambda b: False, was="Test", timeout_s=0.05)


def test_com_fabrik_der_huelle_bekommt_den_messdaten_ordner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import ldv_automation.geraet.com.pywin32_bindung as pb
    from ldv_automation.geraet.com.adapter import PsvComGeraet

    class Attrappe:
        pass

    monkeypatch.setattr(pb, "Pywin32Bindung", Attrappe)  # kein pywin32 nötig
    huelle = oeffne_sync(tmp_path, psv=True, betriebsart=Betriebsart.NUR_LESEN)
    geraet = huelle.sitzung._fabrik(Betriebsart.TROCKENLAUF)
    assert isinstance(geraet, PsvComGeraet)
    assert geraet._konf.messdaten_wurzel == str(messdaten(tmp_path))
    assert geraet._konf.start_psv_erlaubt is False  # ein Skript startet PSV nie selbst
