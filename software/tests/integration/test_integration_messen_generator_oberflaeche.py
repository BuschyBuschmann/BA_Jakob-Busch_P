"""Generatorsicherung der Oberfläche in ``MESSEN`` über den COM-Adapter gegen das Fake-COM.

Weg: Sitzung (Quelle Oberfläche) -> Steuerung -> ``PsvComGeraet`` -> Whitelist-Proxy -> Fake. Die
Anregung kommt hier aus der ``.set``. Das Fake ist **kein** Beleg für das Verhalten der PSV; alle
Spannungen sind Testwerte.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fake_psv_com import FakeBindung, FakeComError, FakePsv, Welt, baue_psv

from ldv_automation.ablauf.steuerung import AblaufKonfiguration, DurchgangZustand
from ldv_automation.ablauf.uhr import Testuhr
from ldv_automation.domaene.eintraege import Messung, Pausenpunkt
from ldv_automation.geraet.com.adapter import ComBetriebsart, ComKonfiguration, PsvComGeraet
from ldv_automation.geraet.schnittstelle import Messgeraet
from ldv_automation.protokoll.version import BuildInfo
from ldv_automation.sitzung import Betriebsart, Fehlerentscheidung, Sitzung
from ldv_automation.sperre import ART_OBERFLAECHE, Betriebssperre

SAUBER = BuildInfo(paket_version="0.2.0", git_hash="d" * 40, git_dirty=False, quelle="test")
Z = DurchgangZustand


def _an(amplitude: Any, offset: Any = 0.0, **mehr: Any) -> dict[str, Any]:
    return {"Active": True, "Amplitude": amplitude, "Offset": offset, **mehr}


AUS = {"Active": False, "Amplitude": 0.5, "Offset": 0.0}


class Aufbau:
    """Echte Sitzung in ``MESSEN`` (Quelle Oberfläche), ohne Threads, mit Fake-COM."""

    def __init__(
        self, tmp_path: Path, sets: dict[str, dict[str, Any]], konfig_max: float | None = None
    ) -> None:
        self.tmp = tmp_path
        self.sets = sets
        self.fakes: list[FakePsv] = []
        self.geraete: list[PsvComGeraet] = []
        self.fake_werte: dict[str, Any] = {}
        self.uhr = Testuhr()
        self.wurzel = tmp_path / "daten"
        self.wurzel.mkdir()
        self.s = Sitzung(
            geraete_fabrik=self._geraet,
            uhr=self.uhr,
            build_info=SAUBER,
            messdaten_wurzel=self.wurzel,
            konfiguration=AblaufKonfiguration(
                generator_amplitude_max_v=konfig_max, einstellungen_sichern=True
            ),
            betriebssperre=Betriebssperre(tmp_path / "sperre.json", ART_OBERFLAECHE, "test"),
        )
        self.s.verarbeite()

    def _geraet(self, art: Betriebsart) -> Messgeraet:
        fake = baue_psv(Welt())
        fake.echte_dateien = True
        fake.generator_folgt_scan = True
        fake.generator_je_set = self.sets
        for name, wert in self.fake_werte.items():
            setattr(fake, name, wert)
        geraet = PsvComGeraet(
            FakeBindung(fake),
            ComKonfiguration(
                betriebsart=ComBetriebsart[
                    art.name if art is not Betriebsart.SIMULATOR else "NUR_LESEN"
                ],
                messdaten_wurzel=str(self.wurzel),
                existiert=os.path.lexists,
            ),
        )
        self.fakes.append(fake)
        self.geraete.append(geraet)
        return geraet

    @property
    def fake(self) -> FakePsv:
        return self.fakes[-1]

    def betriebsart(self, art: Betriebsart) -> None:
        if art is Betriebsart.MESSEN and not self.s.zustandsbild().verbunden:
            self.s.verbinde()  # Freischalten braucht eine Verbindung
            self.s.verarbeite()
        if self.s.zustandsbild().betriebsart is art:
            return  # ein erneutes Setzen baute ein neues Gerät
        self.s.setze_betriebsart(art)
        self.s.verarbeite()
        if not self.s.zustandsbild().verbunden:
            self.s.verbinde()
            self.s.verarbeite()

    def messungen(self, *namen: str) -> None:
        for name in namen:
            datei = self.tmp / name
            datei.write_bytes(name.encode())
            self.s.einfuegen(
                len(self.s.zustandsbild().eintraege),
                Messung(name=Path(name).stem, einstellungsdatei=str(datei), zeitlimit_s=60.0),
            )

    def trockenlauf(self) -> None:
        self.betriebsart(Betriebsart.TROCKENLAUF)
        self.s.starte("trocken")
        self.laufe()
        self.s.quittiere()
        self.s.verarbeite()
        self.s.zuruecksetzen()

    def starte(self, grenze: float | None = None, *, ueberspringen: bool = False) -> None:
        self.betriebsart(Betriebsart.MESSEN)
        angabe: dict[str, Any] = {} if grenze is None else {"amplitudengrenze_v": grenze}
        self.s.starte(
            "messen",
            messen_bestaetigt=True,
            bei_fehler_ueberspringen=ueberspringen,
            **angabe,
        )
        self.laufe()

    def bis_scan(self) -> None:
        """Arbeitet schrittweise, bis der Scan läuft (Zustand ``Scan`` im Fake)."""
        for _ in range(100):
            if self.fake.zustand == 3:
                return
            self.s.steuerung.schritt()
        raise AssertionError("Scan läuft nicht")

    def laufe(self, schritte: int = 2000) -> None:
        self.s.verarbeite()
        for _ in range(schritte):
            if self.s.zustandsbild().durchgang not in (
                Z.LAEUFT,
                Z.PAUSE_ANGEFORDERT,
                Z.ABBRUCH_LAEUFT,
            ):
                return
            self.uhr.sleep(0.2)
            self.s.verarbeite()
        raise AssertionError("Durchgang läuft noch")

    def scans(self) -> int:
        return self.fake.welt.ops().count("Acquisition.ScanEx:call")

    def protokolle(self) -> list[dict[str, Any]]:
        """Messprotokolle des letzten Ordners in Reihenfolge des Schreibens."""
        ordner = max(self.wurzel.iterdir(), key=lambda p: p.stat().st_mtime_ns)
        dateien = sorted(ordner.rglob("*.protokoll.json"), key=lambda p: p.stat().st_mtime_ns)
        return [json.loads(p.read_text(encoding="utf-8")) for p in dateien]

    def fehlertext(self) -> str:
        return self.s.zustandsbild().fehlertext or ""

    def ereignisse(self) -> list[dict[str, Any]]:
        (pfad,) = [p for p in self.wurzel.rglob("*.jsonl") if "messen" in str(p.parent)]
        return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]


Bauen = Callable[..., Aufbau]


@pytest.fixture
def baue(tmp_path: Path) -> Bauen:
    return lambda sets, **kw: Aufbau(tmp_path, sets, **kw)


def _nur_abgeschaltet(a: Aufbau) -> None:
    """Die Software hat den Generator nie eingeschaltet und nie beschrieben."""
    log = a.fake.welt.log
    assert not [e for e in log if e[0] == "Generator" and e[2] == "set"]
    assert not [e for e in log if e[:3] == ("Acquisition", "GeneratorsOn", "set") and e[3][0]]
    assert "Acquisition.Start:call" not in a.fake.welt.ops()
    assert a.geraete[-1].verweigerungen() == ()


@pytest.mark.parametrize("trocken", [False, True], ids=["ohne_trockenlauf", "mit_trockenlauf"])
def test_5_v_unter_der_grenze_wird_gemessen_und_der_generator_ist_danach_aus(
    baue: Bauen, trocken: bool
) -> None:
    a = baue({"a.set": _an(5.0, 0.5)})
    a.messungen("a.set")
    if trocken:
        a.trockenlauf()
        assert a.scans() == 0
        (v,) = a.s.zustandsbild().start_vorschau
        assert v.generator is not None
        assert (v.generator.amplitude_v, v.generator.offset_v) == (5.0, 0.5)
    a.starte(6.0)
    assert a.scans() == 1
    (p,) = a.protokolle()
    assert p["status"] == "fertig"
    feld = p["messanregung"]
    assert feld["grenze_v"] == 6.0 and feld["obergrenze_v"] == 10.0
    assert (feld["soll"]["amplitude_v"], feld["soll"]["offset_v"]) == (5.0, 0.5)
    assert feld["werte_aus"] == "set"
    assert feld["vorlauf"]["generator"]["amplitude_v"] == 5.0
    assert feld["nachlauf"]["ok"] is True and feld["nachlauf"]["generator_aus_gelesen"] is True
    assert a.geraete[-1]._kontext.anregung_phase is None
    assert a.s.steuerung.generator_unbestaetigt is False
    _nur_abgeschaltet(a)
    (start,) = [e for e in a.ereignisse() if e.get("art") == "durchgang_start"]
    assert start["amplitudengrenze_v"] == 6.0


@pytest.mark.parametrize("trocken", [False, True], ids=["ohne_trockenlauf", "mit_trockenlauf"])
@pytest.mark.parametrize(
    ("werte", "muster"),
    [
        (_an(12.0), "überschreitet die Grenze"),
        (_an(9.9, -0.2), "überschreitet die Grenze"),
        (_an(None), "Amplitude"),
        (_an(float("nan")), "Amplitude"),
        (_an(5.0, None), "Offset"),
        (_an(-5.0), "ungültig"),
    ],
    ids=["12V", "offset", "unlesbar", "nan", "offset_unlesbar", "negativ"],
)
def test_ueber_grenze_oder_unlesbar_wird_verweigert(
    baue: Bauen, werte: dict[str, Any], muster: str, trocken: bool
) -> None:
    a = baue({"a.set": werte})
    a.messungen("a.set")
    if trocken:
        a.trockenlauf()
        if werte["Amplitude"] in (12.0, 9.9, -5.0):  # bekannt: schon der Start lehnt ab
            with pytest.raises(ValueError, match="Amplitude"):
                a.starte(10.0)
            assert a.scans() == 0
            return
    a.starte(10.0, ueberspringen=True)  # „überspringen“ umgeht die Verweigerung nicht
    assert a.scans() == 0
    assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_ENTSCHEIDUNG
    assert muster in a.fehlertext()
    (p,) = a.protokolle()
    assert p["fehler"]["art"] == "verweigert"
    # danach „Generator aus“ geprüft
    assert p["messanregung"]["nachlauf"]["generator_aus_gelesen"] is True
    _nur_abgeschaltet(a)


def test_amplitude_mit_com_fehler_wird_verweigert(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.fake.welt.fehler[("Generator", "Amplitude")] = FakeComError("nicht lesbar")
    a.starte(10.0)
    assert a.scans() == 0 and "Amplitude" in a.fehlertext()


def test_aktiver_generator_ohne_grenze_wird_vor_dem_scan_verweigert(baue: Bauen) -> None:
    a = baue({"a.set": _an(1.0)})
    a.messungen("a.set")  # unbekannt: Feld darf leer bleiben
    a.starte(None, ueberspringen=True)
    assert a.scans() == 0
    assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_ENTSCHEIDUNG
    text = a.fehlertext()
    assert "Amplitudengrenze" in text and "Scan verweigert" in text and "Skript" not in text


def test_aktiv_unlesbar_wird_auch_mit_grenze_verweigert(baue: Bauen) -> None:
    a = baue({"a.set": {"Active": None, "Amplitude": 1.0, "Offset": 0.0}})
    a.messungen("a.set")
    a.starte(10.0)
    assert a.scans() == 0 and "nicht lesbar" in a.fehlertext()


def test_ohne_aktiven_generator_aendert_sich_nichts(baue: Bauen) -> None:
    a = baue({"a.set": AUS})
    a.messungen("a.set")
    a.starte(None)
    assert a.scans() == 1
    (p,) = a.protokolle()
    assert p["status"] == "fertig" and "messanregung" not in p
    ops = a.fake.welt.ops()
    assert "Acquisition.GeneratorsOn:set" not in ops


def test_trockenlauf_bleibt_mit_12_v_moeglich(baue: Bauen) -> None:
    a = baue({"a.set": _an(12.0)})
    a.messungen("a.set")
    a.trockenlauf()
    assert a.scans() == 0
    assert [p["status"] for p in a.protokolle()] == ["trockenlauf"]


@pytest.mark.parametrize("grenze", [math.nan, math.inf, 10.1, 0.0, -1.0, True, "5"])
def test_ungueltige_grenze_startet_nie(baue: Bauen, grenze: Any) -> None:
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    with pytest.raises(ValueError, match="Amplitudengrenze"):
        a.starte(grenze)
    assert a.scans() == 0 and a.s.zustandsbild().durchgang is Z.BEREIT


def test_grenze_fehlt_bei_bekannt_aktivem_generator(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.trockenlauf()
    with pytest.raises(ValueError, match="Amplitudengrenze fehlt"):
        a.starte(None)


def test_grenze_nur_in_messen(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.TROCKENLAUF)
    with pytest.raises(ValueError, match="nur für MESSEN"):
        a.s.starte("x", amplitudengrenze_v=5.0)


def test_konfiguration_senkt_die_grenze_nur(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)}, konfig_max=4.0)
    a.messungen("a.set")
    assert a.s.zustandsbild().generator_amplitude_max_v == 4.0
    a.starte(8.0)
    assert a.scans() == 0 and "Grenze 4 V" in a.fehlertext()


def test_konfiguration_allein_erlaubt_nichts(baue: Bauen) -> None:
    a = baue({"a.set": _an(1.0)}, konfig_max=4.0)
    a.messungen("a.set")
    a.starte(None)
    assert a.scans() == 0 and "Amplitudengrenze" in a.fehlertext()


def test_jeder_eintrag_wird_geprueft_auch_wiederholung_und_nach_pausenpunkt(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0), "b.set": AUS, "c.set": _an(12.0)})
    a.messungen("a.set", "b.set")
    a.s.einfuegen(2, Pausenpunkt(text="Umbau"))
    a.messungen("c.set")
    a.starte(6.0, ueberspringen=True)
    assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_BESTAETIGUNG and a.scans() == 2
    a.s.bestaetige()
    a.laufe()
    assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_ENTSCHEIDUNG and a.scans() == 2
    a.s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    a.laufe()
    assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_ENTSCHEIDUNG and a.scans() == 2
    a.sets["c.set"] = _an(6.0)  # in PSV gesenkt
    a.s.entscheide(Fehlerentscheidung.WIEDERHOLEN)
    a.laufe()
    assert a.s.zustandsbild().durchgang is Z.BEENDET and a.scans() == 3
    assert a.fake.acq.GeneratorsOn is False


def test_wert_aendert_sich_zwischen_vorbereitung_und_scan(baue: Bauen) -> None:
    """Frisch gelesen direkt vor ``ScanEx``: Die zweite Lesung zählt."""
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    speichern = a.fake.settings._methoden["Save"]

    def save(pfad: str) -> None:
        speichern(pfad)
        assert a.fake.generator is not None
        a.fake.generator._props["Amplitude"] = 12.0

    a.fake.settings._methoden["Save"] = save
    a.starte(6.0)
    assert a.scans() == 0 and "Soll 5 V, gelesen 12 V" in a.fehlertext()


def test_generator_wird_nach_dem_laden_aktiv_ohne_vorbereitung(baue: Bauen) -> None:
    a = baue({"a.set": AUS})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    speichern = a.fake.settings._methoden["Save"]

    def save(pfad: str) -> None:
        speichern(pfad)
        assert a.fake.generator is not None
        a.fake.generator._props["Active"] = True

    a.fake.settings._methoden["Save"] = save
    a.starte(6.0)
    assert a.scans() == 0 and "Scan verweigert" in a.fehlertext()


def test_abbruch_schaltet_ab_und_liest_zurueck(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.fake_werte = {"scan_polls": 100_000}
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.s.starte("messen", messen_bestaetigt=True, amplitudengrenze_v=6.0)
    a.bis_scan()
    assert a.fake.acq.GeneratorsOn is True and a.s.steuerung.generator_unbestaetigt
    a.s.brich_ab()
    a.laufe()
    (p,) = a.protokolle()
    assert p["status"] == "abgebrochen"
    assert p["messanregung"]["nachlauf"]["generator_aus_gelesen"] is True
    assert a.fake.acq.GeneratorsOn is False and not a.s.steuerung.generator_unbestaetigt


def test_zeitlimit_schaltet_ab_und_liest_zurueck(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.fake_werte = {"scan_polls": 100_000}
    a.messungen("a.set")
    a.starte(6.0)
    (p,) = a.protokolle()
    assert p["fehler"]["art"] == "zeitlimit"
    assert p["messanregung"]["nachlauf"]["ok"] is True
    assert a.fake.acq.GeneratorsOn is False


@pytest.mark.parametrize("ausgang", ["ende", "abbruch", "zeitlimit"])
def test_generator_bleibt_an_alarm_und_geraet_unklar(baue: Bauen, ausgang: str) -> None:
    a = baue({"a.set": _an(5.0), "b.set": AUS})
    a.fake_werte = {
        "generator_bleibt_an": True,
        "scan_polls": 2 if ausgang == "ende" else 100_000,
    }
    a.messungen("a.set", "b.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.s.starte(
        "messen", messen_bestaetigt=True, amplitudengrenze_v=6.0, bei_fehler_ueberspringen=True
    )
    if ausgang == "abbruch":
        a.bis_scan()
        a.s.brich_ab()
    a.laufe()
    assert a.s.zustandsbild().durchgang is Z.GERAET_UNKLAR and a.scans() == 1
    assert "Generator nicht als aus bestätigt" in a.fehlertext()
    ereignisse = a.ereignisse()
    assert [e for e in ereignisse if e.get("art") == "messanregung_alarm"]
    p = a.protokolle()[0]
    assert p["status"] != "fertig" and p["messanregung"]["nachlauf"]["ok"] is False


def test_scan_ex_wirft_und_scan_laeuft_trotzdem_an(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.fake_werte = {
        "nach_scan_ex": FakeComError("Scan fehlgeschlagen"),
        "anlauf_polls": 8,
        "scan_polls": 100_000,
    }
    a.messungen("a.set")
    a.starte(6.0)
    assert a.scans() == 1 and a.fake.zustand == 0 and not a.fake.scan_wartet
    assert a.fake.acq.GeneratorsOn is False
    (p,) = a.protokolle()
    assert p["fehler"] is not None and p["messanregung"]["nachlauf"]["stop_gesendet"] is True


def test_scan_laeuft_nie_an_geraet_unklar(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.fake_werte = {"anlauf_polls": None}
    a.messungen("a.set")
    a.starte(6.0)
    assert a.s.zustandsbild().durchgang is Z.GERAET_UNKLAR
    ops = a.fake.welt.ops()
    assert "Acquisition.Stop:call" in ops[ops.index("Acquisition.ScanEx:call") :]


def test_mehrere_generatoren_werden_verweigert(baue: Bauen) -> None:
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.fake.props._props["GeneratorsProperties"]._props["Count"] = 2
    a.starte(6.0)
    assert a.scans() == 0 and "genau ein Generator" in a.fehlertext()


def _rohwerte(a: Aufbau) -> list[dict[str, Any]]:
    return [e["rohwerte"] for e in a.ereignisse() if e.get("art") == "generator_rohwerte"]


@pytest.mark.parametrize(
    ("werte", "grenze", "ursache", "roh"),
    [
        (
            _an(12.5, -0.5),
            10.0,
            "Amplitude 12,5 V plus |Offset| 0,5 V überschreitet die Grenze 10 V",
            12.5,
        ),
        (_an(None), 10.0, "Amplitude des Generators nicht lesbar", None),
        (_an(5.0, None), 10.0, "Offset des Generators nicht lesbar", 5.0),
        ({**AUS, "Active": None}, 10.0, "Generatorzustand (Active) nicht lesbar", 0.5),
        (_an(1.5), None, "Generator aktiv (Amplitude 1,5 V)", 1.5),
    ],
    ids=["ueber_grenze", "amplitude", "offset", "active", "ohne_grenze"],
)
def test_meldung_nennt_ursache_und_abhilfe_rohwerte_nur_im_ereignisprotokoll(
    baue: Bauen, werte: dict[str, Any], grenze: float | None, ursache: str, roh: float | None
) -> None:
    a = baue({"a.set": werte})
    a.messungen("a.set")
    a.starte(grenze)
    text = a.fehlertext()
    assert a.scans() == 0 and ursache in text
    assert "Scan verweigert. " in text and ".set" in text
    for fremd in ("True", "None", "aktiv=", "Anzahl=", "fail-closed", "Skript"):
        assert fremd not in text
    (werte_roh,) = _rohwerte(a)
    assert werte_roh["amplitude_v"] == roh and werte_roh["anzahl"] == 1


def test_offset_im_einstellungsstand_weicht_vom_soll_ab(baue: Bauen) -> None:
    """FINAL-SW-4K 3: Die letzte Prüfung vergleicht auch den Offset des Einstellungsstands."""
    a = baue({"a.set": _an(2.0, 0.5)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    geraet = a.geraete[-1]
    lies = geraet.lies_einstellungsstand

    def lies_falsch() -> Any:
        stand = lies()
        gruppen = {k: dict(v) for k, v in stand.gruppen.items()}
        if "offset_v" in gruppen.get("generator", {}):
            gruppen["generator"]["offset_v"] = 0.75
        return dataclasses.replace(stand, gruppen=gruppen)

    geraet.lies_einstellungsstand = lies_falsch  # type: ignore[method-assign]
    a.starte(6.0)
    assert a.scans() == 0
    assert "Offset geändert: Soll 0,5 V, gelesen 0,75 V" in a.fehlertext()
    (p,) = a.protokolle()
    assert p["fehler"]["art"] == "abweichung"
    assert p["messanregung"]["nachlauf"]["generator_aus_gelesen"] is True


def test_schon_eingeschaltete_ausgabe_wird_verweigert_und_abgeschaltet(baue: Bauen) -> None:
    """Aktiver Generator und ``GeneratorsOn`` schon ein: kein Scan, danach ist er aus."""
    a = baue({"a.set": _an(5.0)})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.fake.acq.GeneratorsOn = True  # am Gerät eingeschaltet
    a.starte(6.0)
    assert a.scans() == 0
    text = a.fehlertext()
    assert "schon ein (GeneratorsOn), wird abgeschaltet" in text
    assert a.fake.acq.GeneratorsOn is False


@pytest.mark.gui
@pytest.mark.parametrize(
    ("volt", "trocken", "eingabe", "scans"),
    [(5.0, True, "6", 1), (5.0, False, "6", 1), (12.0, True, "10", 0), (12.0, False, "10", 0)],
)
def test_ganzer_weg_hauptfenster_bis_com(  # type: ignore[no-untyped-def]
    baue: Bauen, qtbot, monkeypatch, volt: float, trocken: bool, eingabe: str, scans: int
) -> None:
    from ldv_automation.gui.dialoge import DurchgangStartenDialog
    from ldv_automation.gui.hauptfenster import Hauptfenster

    a = baue({"a.set": _an(volt)})
    a.messungen("a.set")
    if trocken:
        a.trockenlauf()
    a.betriebsart(Betriebsart.MESSEN)
    w = Hauptfenster(a.s, takt_ms=None)
    qtbot.addWidget(w)

    def bediene(d: Any) -> int:
        if isinstance(d, DurchgangStartenDialog):
            assert d.ed_grenze.text() == "" and not d.grenze_block.isHidden()
            d.eingabe.setText("MESSEN")
            assert d.btn_starten.isEnabled() is not trocken  # bekannt aktiv: Pflicht
            d.ed_grenze.setText(eingabe)
            assert d.btn_starten.isEnabled() is not (trocken and volt > 10)
            d.btn_starten.click()
        return int(d.result())

    monkeypatch.setattr(w, "_fuehre_aus", bediene)
    w.act_start.trigger()
    qtbot.waitUntil(lambda: w._psv_pruefung is None, timeout=5000)
    a.laufe()
    assert a.scans() == scans
    if scans == 0 and not trocken:
        assert a.s.zustandsbild().durchgang is Z.WARTET_AUF_ENTSCHEIDUNG


def test_psv_ohne_generator_eigenschaften_wird_verweigert(baue: Bauen) -> None:
    """Nicht gelesen ist nie „aus“ (wie im Skriptweg)."""
    a = baue({"a.set": AUS})
    a.messungen("a.set")
    a.betriebsart(Betriebsart.MESSEN)
    a.fake.props._props["HasGeneratorsProperties"] = False
    a.starte(None)
    assert a.scans() == 0 and "PSV meldet keinen Generator" in a.fehlertext()
